"""Twierdza Lodowych Olbrzymow v02 (swiat.twierdza-olbrzymow): the ice giants' FORTRESS (v01 was one roofless hall).

A horseshoe of colossal curtain walls (black stone, blue ice; the walk at 48 studs) with its back to the mountain. The
gatehouse is the head of a giant king: glowing eyes, bone horns, a crown of ice and a frozen beard hanging round a gateway
56 high whose doors (48) stand half open. Inside: the outer court (the monsters' plaza, radius 37) with the giants' forge
and the mammoths' pen; a giant stair with a players' ramp up to the upper court (24); ramps on to the wall walks (48);
the keep in three storeys (stone to 144, its ice crown over 160) with a glacier broken through it and frozen falls
down to the outer court; the throne hall of v01 inside its first storey.

Units: 1 Blender unit = 1 stud, Z up (the GLB is Y up). Origin = on the way in, at the outer court's level, 136 inside
the gate's face; the way in comes from -Y. Walls, towers, banners, bowls and fires are repeated: objects of one group share one mesh.
Two files with this one origin, each with its own 1-stud marker cube: v02_a.glb (gate, walls, outer court;
world_giants_hold_01__ref) and v02_b.glb (keep, upper court; world_giants_hold_keep_01__ref).

The helpers (hull, limb, rock, blade, fire, throne(), hearth(), table() ...) are v01's: build.py is read without its last call.

    /tmp/bpyenv/bin/python build_v02.py [--no-render] [--samples 24] [--shots 1234] [--pct 50] [--scratch DIR] [--ter m.csv]
"""
import os

_src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'build.py'), encoding='utf-8').read()
_src = _src.replace("('fill', 0.55", "('fill', 0.95").replace('(60, 0, 48)', '(62, 0, -42)').replace('ortho_scale = 215.0', 'ortho_scale = 340.0')
exec(compile(_src[:_src.rindex('\nmain()')], 'build.py', 'exec'), globals())

VER = arg('--ver', 'v02')
TER = arg('--ter', '')                  # csv of the game's terrain (Logic/RegionTerrain, 8-stud grid), render only
PAL.update({'kam': '#50576A', 'kam2': '#687086', 'kam3': '#2F3440', 'plyta': '#6C7486', 'plyta2': '#7C8496', 'lod_g': '#2E9BE6',
            'baner': '#6E2438', 'znak': '#D9C9A0', 'okno': '#FFB050', 'zimny': '#66D4FF', 'lod3': '#3F86B4'})
CTX.update({'c_rock': '#4A5264', 'c_rock2': '#3D4557', 'c_mam': '#54443A', 'c_mam2': '#6A584A'})
EMIT.update({'okno': 1.6, 'zimny': 2.4, 'lod_g': 0.9})
ALLPAL.update(PAL)
ALLPAL.update(CTX)
# few materials: everything borrowed from v01 falls onto these
REMAP = {'megalit': 'kam', 'megalit2': 'kam2', 'megalit3': 'kam3', 'skala': 'kam', 'skala2': 'kam2', 'skala3': 'kam3', 'runa': 'lod2',
         'kora2': 'kora', 'drewno2': 'drewno', 'metal2': 'metal', 'futro2': 'futro', 'piana': 'snieg', 'zupa': 'drewno', 'ser': 'sloj', 'chleb': 'sloj',
         'pioro': 'plyta2', 'jajo': 'kosc', 'lina': 'sloj', 'igly2': 'igly', 'udeptany': 'snieg2', 'oczodol': 'kam3', 'wegiel': 'kam3', 'kosc2': 'kosc'}
INST = {}                               # group -> [(part, matrix)]
PART = {}                               # single groups -> part ('a' when missing)
KAM = ('kam', 'kam2', 'kam', 'kam3', 'kam', 'kam2', 'kam', 'kam', 'kam3', 'kam2', 'kam', 'kam2', 'kam', 'kam3', 'kam', 'kam2', 'lod3')      # now and then a block of blue ice
COLD = (0.40, 0.80, 1.0)
WALK, UP = 48.0, 24.0                   # the wall walk, the upper court


def inst(g, c, rz=0.0, part='a', s=(1, 1, 1)):
    INST.setdefault(g, []).append((part, mtx(c, (0, 0, rz)) @ Matrix.Diagonal((*s, 1))))


def lamp(p, w, col=FIRE):
    LIGHTS.append((tuple(XF @ Vector(p)), w, col))


# ---------------------------------------------------------------- big masonry
def face(hw0, hw1, y0, y1, z0, z1, nc, blk, seed, p=1.3, hole=None, ms=KAM, cx=0.0, c=0.8):
    """A wall face looking to -Y laid in `nc` courses of huge cushion-shaped blocks about `blk` long: half width hw0 at z0
    to hw1 at z1, its plane y0 to y1 (the batter); `hole(z)` = the half width kept open."""
    rr = random.Random(seed)
    hs = [rr.uniform(0.85, 1.15) * (1.18 - 0.3 * k / max(1, nc - 1)) for k in range(nc)]
    tot = sum(hs)
    z = z0
    for k, h in enumerate(hs):
        za, zb = z, z + h / tot * (z1 - z0)
        z = zb
        t = ((za + zb) / 2 - z0) / (z1 - z0)
        hw = hw0 + (hw1 - hw0) * t
        n = max(1, round(2 * hw / blk))
        cuts = [-1.0]
        if n > 1:
            off = 0.5 if k % 2 else 0.0
            cuts += [max(-0.94, min(0.94, -1 + 2 * (i + off + rr.uniform(-0.13, 0.13)) / n)) for i in range(0 if off else 1, n)]
        cuts += [1.0]
        for i in range(len(cuts) - 1):
            segs = [(cuts[i], cuts[i + 1])]
            if hole:
                o = hole((za + zb) / 2) / hw
                if o > 0:
                    segs = [q for q in ((cuts[i], min(cuts[i + 1], -o)), (max(cuts[i], o), cuts[i + 1])) if q[1] - q[0] > 0.02]
            for ua, ub in segs:
                pp = p * rr.uniform(0.45, 1.35)
                m = ms[rr.randrange(len(ms))]

                def P(u, zz, d, dx=0.0):
                    q = (zz - z0) / (z1 - z0)
                    return (cx + u * (hw0 + (hw1 - hw0) * q) + dx, y0 + (y1 - y0) * q - d, zz)
                g = 0.12
                a, b = za + g, zb - g
                B = [P(ua, a, 0, g), P(ub, a, 0, -g), P(ub, b, 0, -g), P(ua, b, 0, g)]
                cc = min(c, (ub - ua) * hw * 0.3)
                j = [rr.uniform(-0.15, 0.25) for _ in range(4)]
                F = [P(ua, a + c, pp + j[0], cc), P(ub, a + c, pp + j[1], -cc), P(ub, b - c, pp + j[2], -cc), P(ua, b - c, pp + j[3], cc)]
                poly(m, F)
                for e in range(4):
                    f = (e + 1) % 4
                    poly(m, [B[e], B[f], F[f], F[e]])


def slab(m, x0, x1, y0, y1, z0, z1, ins=0.0, j=0.0, seed=0):
    """A block whose top is drawn in by `ins`."""
    rr = random.Random(seed)
    hull(m, [(x, y, z0) for x in (x0, x1) for y in (y0, y1)] + [(x, y, z1 + rr.uniform(-j, j)) for x in (x0 + ins, x1 - ins) for y in (y0 + ins, y1 - ins)])


def cap(x0, x1, y0, y1, z, h=1.4, o=0.5, m='snieg', seed=0):
    """A thick cushion of snow on a flat top."""
    rr = random.Random(seed + int(x0 * 3 + y0 * 7))
    hull(m, [(x, y, z - 0.4) for x in (x0 - o, x1 + o) for y in (y0 - o, y1 + o)] +
         [(x + (0.9 if x == x0 else -0.9), y + (0.9 if y == y0 else -0.9), z + h * rr.uniform(0.7, 1.2)) for x in (x0, x1) for y in (y0, y1)])


def merlon(x, y, z, w, d, h, seed):
    """A battlement for giants: a tooth of stone leaning out, snow on top."""
    rr = random.Random(seed)
    t = rr.uniform(-0.6, 0.6)
    hull('kam' if seed % 3 else 'kam2', [(x + sx * w / 2, y + sy * d / 2, z) for sx in (-1, 1) for sy in (-1, 1)] +
         [(x + sx * w * 0.40 + t * 0.4, y - 0.5 + sy * d * 0.36, z + h + sx * t) for sx in (-1, 1) for sy in (-1, 1)])
    hull('snieg', [(x + sx * w * 0.45 + t * 0.4, y - 0.5 + sy * d * 0.44, z + h - 0.4 + sx * t) for sx in (-1, 1) for sy in (-1, 1)] +
         [(x + sx * w * 0.26 + t * 0.4, y - 0.5 + sy * d * 0.2, z + h + 1.5 + sx * t) for sx in (-1, 1) for sy in (-1, 1)])


def octo(m, r0, r1, z0, z1, n=8):
    a = 1 / math.cos(math.pi / n)
    hull(m, [(r * a * math.cos(2 * math.pi * (i + 0.5) / n), r * a * math.sin(2 * math.pi * (i + 0.5) / n), z) for i in range(n) for r, z in ((r0, z0), (r1, z1))])


def slit(z0, z1, w, y):
    """A tall lit window of the giants: a dark deep frame, warm light in it."""
    hull('kam3', [(x, y - d, z) for x, z in ((-w - 1.3, z0 - 1.3), (w + 1.3, z0 - 1.3), (w + 1.1, z1), (-w - 1.1, z1), (0, z1 + 2.6)) for d in (-1, 1.9)])
    poly('okno', [(-w, y - 2.0, z0), (w, y - 2.0, z0), (w * 0.9, y - 2.0, z1 - 0.6), (0, y - 2.0, z1 + 1.0), (-w * 0.9, y - 2.0, z1 - 0.6)])
    cap(-w - 1.2, w + 1.2, y - 2.6, y, z0 - 1.6, 0.9, 0.2)


def ice_crown(z, r, seed, n=9, h=22.0, big=1.0):
    """Shards of blue ice broken out of a tower's top, the tallest in the middle, leaning out at the rim."""
    rr = random.Random(seed)
    for k in range(n):
        a = 2 * math.pi * k / n + rr.uniform(-0.2, 0.2)
        L = h * rr.uniform(0.5, 0.82)
        blade(('lod2', 'lod3', 'lod')[k % 3], (r * 0.62 * math.cos(a), r * 0.62 * math.sin(a), z - 1.5), (0.42 * math.cos(a), 0.42 * math.sin(a), 1), L, 3.0 * big, 1.9 * big, (math.cos(a), math.sin(a), 0))
    for k in range(3):
        a = 2.1 * k + 0.6
        blade(('lod3', 'lod_g', 'lod2')[k], (2.6 * big * math.cos(a), 2.6 * big * math.sin(a), z - 1.5), (0.12 * math.cos(a), 0.12 * math.sin(a), 1), h * (1.0 if k == 0 else 0.84), 3.6 * big, 2.7 * big, (math.cos(a), math.sin(a), 0))


def tower(rb, rt, h, seed, ledge=None, nc=7, blk=10.0, win=((-1, 0.55),), head=9.0, crown=26.0, zb=0.0):
    """An eight-sided tower: flared foot, courses of blocks, a head on corbels, giants' battlements, a crown of ice."""
    ap = lambda z: rb + (rt - rb) * (z - zb) / (h - zb)
    octo('kam3', rb - 0.2, rt - 0.2, zb - 3, h)
    t = math.tan(math.pi / 8)
    for i in range(8):
        with place((0, 0, 0), rz=i * math.pi / 4):
            face(rb * t, rt * t, -rb, -rt, zb, h, nc, blk, seed + i, p=1.1)
            slab('kam', -rb * t - 1.0, rb * t + 1.0, -rb - 2.6, -rb + 2, zb - 3, zb + 5.5, 0.9)
            for q, zz in win:
                if q == i or (q == -1 and i in (0, 4)):
                    slit(h * zz, h * zz + 13, 1.5, -ap(h * zz + 6))
    octo('kam', rt - 0.5, rt + 3.4, h - 4.5, h)
    octo('kam2', rt + 3.4, rt + 3.4, h, h + 3.5)
    octo('snieg', rt + 1.6, rt - 1.0, h + 3.4, h + 4.6)
    for i in range(8):
        with place((0, 0, 0), rz=i * math.pi / 4):
            merlon(0, -rt - 1.2, h + 3.3, (rt + 3.4) * t * 1.35, 4.4, head + (2.5 if i % 2 else 0), seed + i)
            icerow((-rt * t, -rt - 2.6, h - 1.2), (rt * t, -rt - 2.6, h - 1.2), 3, 4.0, 10.0, seed + 30 + i, 0.85)
    if crown:
        ice_crown(h + 4, rt, seed + 60, 7, crown, rt / 15)
    if ledge:
        z, w = ledge                    # a gallery round the inner side (+Y), the wall walk goes round on it
        r0, r1 = ap(z) - 1, ap(z) + w
        A = [math.radians(a) for a in range(-22, 203, 25)]
        for a, b in zip(A, A[1:]):
            ring = [(r * math.cos(q), r * math.sin(q)) for r, q in ((r0, a), (r1, a), (r1, b), (r0, b))]
            hull('kam2', [(x, y, zz) for x, y in ring for zz in (z - 2.6, z)])
        for a in A[1:-1:2]:
            with place((0, 0, 0), rz=a):
                hull('kam3', [(x, y, zz) for y in (-1.8, 1.8) for x, zz in ((r0, z - 2.4), (r1 - 1.0, z - 2.4), (r0, z - 15))])


# ---------------------------------------------------------------- the curtain walls
def wall_modules():
    """Two pieces of 30 studs (the outer side -Y), repeated round the ring: one with a buttress, one with ice."""
    for v, nm in ((0, 'mur_a'), (1, 'mur_b')):
        group(nm)
        hull('kam3', [(sx * 15, y, z) for sx in (-1, 1) for y, z in ((-8.8, -3), (6.3, -3), (-6.0, WALK - 0.1), (6.3, WALK - 0.1))])
        face(15, 15, -9.0, -6.2, 0, WALK, 5, 10.5, 700 + v, p=1.4)
        slab('kam', -15, 15, -11.8, -6, -3, 5.0, 0.0, 0, 1)
        with place((0, 0, 0), rz=math.pi):
            face(15, 15, -6.5, -6.5, 0, WALK - 1.6, 4, 12, 710 + v, p=0.8)
        slab('plyta', -15, 15, -6, 7.8, WALK - 1.6, WALK)
        poly('snieg2', [(-15, -3.6, WALK + 0.05), (15, -3.6, WALK + 0.05), (15, 1.2, WALK + 0.05), (3, 3.4, WALK + 0.05), (-15, 2.0, WALK + 0.05)])
        slab('kam', -15, 15, -9.4, -4.0, WALK - 3.0, WALK + 4.5)
        cap(-15, 15, -8.9, -4.4, WALK + 4.5, 0.9, 0.0)
        for i, x in enumerate((-7.6, 7.6)):
            merlon(x, -6.9, WALK + 4.4, 8.8, 5.0, 9.5 + 1.5 * ((i + v) % 2), 720 + v * 3 + i)
        icerow((-14, -9.0, WALK - 2.8), (14, -9.0, WALK - 2.8), 8, 4.0, 11.0, 730 + v, 0.9)
        if v == 0:
            hull('kam', [(sx * w, y, z) for sx in (-1, 1) for w, y, z in ((6.2, -17.5, -3), (6.2, -8, -3), (5.2, -14.6, 18), (4.4, -9.5, 39), (4.4, -7, 39), (4.8, -11.8, 30))])
            hull('snieg', [(sx * w, y, z) for sx in (-1, 1) for w, y, z in ((4.6, -9.7, 39), (5.0, -12.0, 30.3), (4.6, -7.2, 40), (4.2, -8.0, 41), (4.8, -10.8, 32.6))])
        else:
            for k, (x, L, w) in enumerate(((-9, 25, 4.0), (-3.5, 37, 4.6), (2.5, 29, 4.0), (7.5, 18, 3.4))):
                blade(('lod3', 'lod2', 'lod3', 'lod2')[k], (x, -10.4, -2), ((x + 2) * 0.012, -0.05, 1), L, w, 2.6, (0, 1, 0))
        hull('snieg', [(-15, -20, -0.6), (15, -19, -0.6), (-15, -9, -0.6), (15, -9, -0.6), (-15, -11.6, 4.4), (15, -11.6, 3.4), (0, -12, 6.4), (-15, -9, 4), (15, -9, 3)])


def curtain(a, b, ra, rb, n, flip=0):
    """`n` wall pieces between two towers' centres a and b (their radii hidden inside the towers), a -> b with the outside
    on the right of the walk's direction."""
    a, b = Vector((*a, 0)), Vector((*b, 0))
    d = (b - a).normalized()
    p, q = a + d * ra, b - d * rb
    L = (q - p).length / n
    yaw = math.atan2(d.y, d.x)
    for i in range(n):
        inst('mur_b' if (i + flip) % 2 else 'mur_a', p + d * L * (i + 0.5), yaw, 'a', (L / 30, 1, 1))


GT = (43.0, -120.0)                     # the gate towers
C1, C2 = (-117.0, -100.0), (117.0, -102.0)      # front corners (the game's east, west)
E1, W1 = (-127.0, -12.0), (124.0, -14.0)
E2, W2 = (-119.0, 92.0), (117.0, 88.0)


def walls():
    wall_modules()
    group('baszta')
    tower(18.5, 15.0, 84, 800, ledge=(WALK, 9.0), win=((0, 0.60),), crown=27)
    for (x, y), rz in ((C1, -0.75), (C2, 0.75), (E1, -math.pi / 2), (W1, math.pi / 2), (E2, -math.pi * 0.62), (W2, math.pi * 0.62)):
        inst('baszta', (x, y, 0), rz)
    curtain(C1, (-GT[0], GT[1]), 15, 17, 2)
    curtain((GT[0], GT[1]), C2, 17, 15, 2, 1)
    curtain(E1, C1, 14, 14, 2, 1)
    curtain(C2, W1, 14, 14, 2)
    curtain(E2, E1, 14, 14, 3)
    curtain(W1, W2, 14, 14, 3, 1)


# ---------------------------------------------------------------- the gatehouse: the giant king's head
GY = -136.0                             # the gatehouse's face


def gate_hole(z):
    return 17.0 if z < 43 else max(0.0, 17.0 - (z - 43) * 0.62) if z < 57 else 0.0


def gate():
    group('brama_baszta')
    tower(20.5, 17.0, 92, 820, win=((0, 0.70),), nc=8, crown=24, head=10)
    for s in (-1, 1):
        inst('brama_baszta', (s * GT[0], GT[1], 0))
    group('brama')
    Y1 = GY + 30
    for s in (-1, 1):
        slab('kam3', *sorted((s * 17.4, s * 27)), GY + 0.6, Y1 - 0.6, -3, 100)
        for y in (GY, Y1):              # jambs of two huge stones each
            pass
        # the passage's side walls
        with place((s * 17.3, (GY + Y1) / 2, 0), rz=-s * math.pi / 2):
            face(14.4, 14.4, 0, 0, 0, 45, 4, 12, 840 + s, p=0.5)
    slab('kam3', -17.5, 17.5, GY + 0.6, Y1 - 0.6, 58, 100)
    for s in (-1, 1):                   # the corbelled shoulders of the opening
        hull('kam3', [(s * x, y, z) for y in (GY + 0.7, Y1 - 0.7) for x, z in ((17.5, 43), (17.5, 59), (8.4, 58.4), (8.4, 57))])
    face(27, 27, GY, GY, 0, 100, 10, 12, 841, p=1.4, hole=gate_hole)
    with place((0, Y1, 0), rz=math.pi):
        face(27, 27, 0, 0, 0, 100, 9, 13, 842, p=1.1, hole=gate_hole)
    for y, d in ((GY, -1), (Y1, 1)):    # quoins of the opening
        for s in (-1, 1):
            z = 0
            for k, h in enumerate((13, 11, 10, 9)):
                w = 7.0 if k % 2 else 5.4
                slab('kam2', *sorted((s * 16.6, s * (16.6 + w))), *sorted((y + d * 2.6, y - d * 1)), z + 0.15, z + h - 0.15, 0.5)
                z += h
            hull('kam2', [(s * x, y + d * e, z) for e in (-1, 2.8) for x, z in ((16.6, 43.2), (22.5, 43.2), (22.5, 50), (12.4, 50.4))])
            hull('kam', [(s * x, y + d * e, z) for e in (-1, 3.0) for x, z in ((12.2, 50.6), (22.5, 50.2), (21, 58), (7.4, 58.2))])
        hull('kam2', [(s * x, y + d * e, z) for e in (-1, 3.8) for s in (-1, 1) for x, z in ((7.2, 56.6), (9.6, 65), (0, 54.6))])
    slab('kam', -27, 27, GY - 2.2, Y1 + 2.2, 100, 104)
    cap(-26, 26, GY - 1.8, Y1 + 1.8, 104, 1.2, 0)
    with place((0, Y1, 0), rz=math.pi):
        for i, x in enumerate((-20, -7, 7, 20)):
            merlon(x, 0, 104, 9, 5, 9 + i % 2 * 2, 850 + i)
        slit(70, 84, 1.8, 0)
    poly('snieg2', [(-17, GY - 1, 0.12), (17, GY - 1, 0.12), (17, Y1 + 1, 0.12), (-17, Y1 + 1, 0.12)])

    # the head over the gateway, looking down the road
    group('brama_glowa')
    F = GY - 1.0
    with place((0, F, 0)):
        def sym(m, pts, both=True):
            if both:
                hull(m, [(s * x, y, z) for s in (-1, 1) for x, y, z in pts])
            else:
                for s in (-1, 1):
                    hull(m, [(s * x, y, z) for x, y, z in pts])
        # the skull's mass, temples and cheeks
        sym('kam', [(23, 2, 62), (23, 2, 100), (20, -6, 66), (20.5, -7, 96), (12, -9, 64), (12, -10, 97)])
        sym('kam2', [(9, -8, 69), (20.5, -4, 70), (21.5, -5, 79), (17, -13.5, 79), (8, -13, 78), (11, -12.5, 72)], False)      # cheekbones
        # the sockets, the burning eyes under a heavy frowning brow
        sym('kam3', [(4.6, -9.0, 80), (17.5, -9.0, 81), (17.5, -9.0, 89), (4.6, -9.0, 87), (4.6, -11.2, 80), (17, -10.8, 81), (17, -10.8, 88), (4.6, -11.4, 87)], False)
        sym('zimny', [(6.2, -11.2, 81.8), (15.4, -10.8, 83.6), (15.0, -10.8, 86.8), (6.4, -11.4, 85.6), (10.6, -13.4, 82.4), (10.6, -13.2, 86.0)], False)
        sym('kam2', [(1.0, -10, 84.6), (1.0, -19, 85.4), (8, -20, 86.6), (19.5, -14, 91.4), (22.5, -6, 92.4), (22, -6, 97.5), (18, -14, 97), (8, -17.5, 95), (1, -17, 93)], False)
        sym('snieg', [(2, -16.6, 93), (8, -17.9, 94.6), (18, -14.2, 96.6), (21.6, -7, 97.1), (17, -9.5, 98.8), (8, -11.5, 98), (2, -10.5, 96)], False)
        # the nose: one broken ridge
        hull('kam2', [(-2.6, -9, 90), (2.6, -9, 90), (-2.2, -17, 88), (2.2, -17, 88), (-3.4, -21.5, 74), (3.4, -21.5, 74), (-5.8, -12, 71), (5.8, -12, 71), (-4.6, -17, 71), (4.6, -17, 71), (0.8, -20.4, 82)])
        # the moustache and the beard of ice: long fangs framing the gateway
        for s in (-1, 1):
            for k, (x0, z0, x1, z1, w, y) in enumerate((
                    (2.6, 71, 6.5, 47.5, 3.0, -15), (6.4, 72, 11.5, 41, 3.6, -15.5), (10.8, 72.5, 16.8, 33, 4.0, -14.5), (15.0, 73, 21.0, 25, 4.2, -13),
                    (19.0, 74, 24.6, 34, 3.8, -10.5), (22.5, 78, 27.6, 46, 3.4, -7.5), (4.4, 66, 8.4, 50, 2.6, -19), (12.6, 68, 18.8, 41, 3.0, -18), (17.4, 70, 22.6, 48, 2.6, -16))):
                d = Vector((s * (x1 - x0), 1.0 if k < 6 else 0.5, z1 - z0))
                blade(('lod2', 'lod3', 'lod', 'lod2', 'lod3', 'lod2', 'lod', 'lod2', 'lod')[k], (s * x0, y, z0), d, d.length, w, 2.6, (0, 1, 0))
        blade('lod', (0, -16, 68), (0, 0.05, -1), 17, 2.8, 2.4, (0, 1, 0))
        # the band of black iron and the crown of ice
        sym('metal', [(23.6, 1, 97.5), (21.4, -10, 97.5), (9, -14.6, 97.5), (23.6, 1, 105), (21.4, -10, 105), (9, -14.8, 105)])
        for k in range(5):
            x = (-15.5, -8, 0, 8, 15.5)[k]
            cyl('okno' if k % 2 == 0 else 'lod_g', (x, -12.6 + abs(x) * 0.13 - 1.6, 101.2), 1.9, 1.6, 6, 1.2, (math.pi / 2, 0, 0))
        for k in range(9):
            x = (k - 4) * 5.0
            L = (15, 21, 18, 27, 38, 28, 17, 22, 14)[k]
            blade(('lod2', 'lod3', 'lod', 'lod2', 'lod_g', 'lod3', 'lod2', 'lod', 'lod3')[k], (x, -8.5 + abs(x) * 0.16, 103), (x * 0.014, -0.06, 1), L, 3.6, 2.4, (0, 1, 0))
    group('brama_rogi')
    for s in (-1, 1):
        tusk([(s * 21, F - 3, 95), (s * 31, F - 11, 93), (s * 40, F - 19, 98), (s * 45.5, F - 24, 110), (s * 45, F - 25, 124), (s * 39.5, F - 23, 137)], 5.6)
        for q in ((22.6, -4.2, 94.7), (27.2, -8, 93.8)):
            limb('metal', (s * q[0], F + q[1], q[2]), (s * (q[0] + 2.4), F + q[1] - 1.9, q[2] - 0.5), 6.3, 6.3, 7)
    # the doors: whole trunks squared, iron bands, half open
    group('brama_wrota')
    for s, ang in ((-1, math.radians(60)), (1, math.radians(82))):
        with place((s * 17.0, GY + 9, 0), rz=s * -ang if s > 0 else ang):
            for k in range(5):
                a, b = -s * (0.2 + 3.3 * k), -s * (3.3 * (k + 1))
                slab('drewno' if (k + (s > 0)) % 2 else 'kora', *sorted((a, b)), -1.5, 1.5, 0.6, 48 + (0.6, 1.4, 0.2, 1.8, 0.9)[k], 0.25)
            for z in (7, 23.5, 40):
                boxr('metal', *sorted((0, -s * 16.4)), -2.05, 2.05, z, z + 3.4)
                for k in range(5):
                    for d in (-1, 1):
                        cyl('metal', (-s * (1.9 + 3.3 * k), d * 2.0, z + 1.7), 0.8, 0.8, 5, 0.3, (d * -math.pi / 2 * -1 if d < 0 else -math.pi / 2, 0, 0))
            for k in range(8):          # the ring to pull
                a0, a1 = 2 * math.pi * k / 8, 2 * math.pi * (k + 1) / 8
                for d in (-1, 1):
                    limb('metal', (-s * 13.4 + 2.5 * math.cos(a0), d * 2.4, 17 + 2.5 * math.sin(a0)), (-s * 13.4 + 2.5 * math.cos(a1), d * 2.4, 17 + 2.5 * math.sin(a1)), 0.5, 0.5, 4)


def bowls():
    """A fire bowl on a stone stand taller than three players; its flames apart, warm or cold."""
    group('misa')
    octo('kam3', 5.6, 4.6, -2, 3.0, 6)
    octo('kam', 3.8, 2.8, 3.0, 13, 6)
    octo('kam2', 3.0, 5.2, 13, 15.4, 6)
    octo('metal', 4.2, 7.4, 15.4, 19.4, 8)
    octo('metal', 7.8, 7.8, 19.2, 20.6, 8)
    for k in range(4):
        with place((0, 0, 0), rz=k * math.pi / 2 + math.pi / 4):
            hull('metal', [(x, y, z) for y in (-0.9, 0.9) for x, z in ((6.8, 18.4), (8.8, 19.4), (9.0, 22.6), (7.8, 20.6))])
    group('ogien_cieply')
    octo('zar', 6.6, 5.4, 20.4, 21.4, 8)
    fire((0, 0, 20.8), 6.0, 15.0, 861, 8)
    group('ogien_zimny')
    octo('lod_g', 6.6, 5.4, 20.4, 21.4, 8)
    rr = random.Random(7)
    for k in range(8):
        a = 2 * math.pi * k / 8
        q = 0 if k == 0 else 3.6
        blade('zimny', (q * math.cos(a), q * math.sin(a), 20.6), (0.1 * math.cos(a), 0.1 * math.sin(a), 1), 14 if k == 0 else rr.uniform(6, 10), 1.9, 1.4, (math.cos(a), math.sin(a), 0))


def bowl(x, y, z, cold=False, part='a', w=9000):
    inst('misa', (x, y, z), 0.3, part)
    inst('ogien_zimny' if cold else 'ogien_cieply', (x, y, z), x * 0.7, part)
    LIGHTS.append(((x, y - 3 if y < 0 else y, z + 30), w, COLD if cold else FIRE))


def banner_module():
    """A giants' banner 14 x 46 hung flat on a wall, its beam at the origin; the sign: the mountain, the eye of ice, teeth."""
    group('sztandar')
    limb('kora', (-9, -1.6, 0), (9, -1.6, 0), 1.1, 1.0, 6)
    for s in (-1, 1):
        rock('metal', (s * 9.4, -1.6, 0), (1.5, 1.5, 1.5), 9, 8)
        boxr('metal', s * 6.4 - 0.7, s * 6.4 + 0.7, -2.0, 0.4, -1.6, 1.4)
    xs = (-7, -3.6, 0, 3.6, 7)
    ys = (-1.4, -2.9, -1.7, -3.0, -1.5)
    lo = (-44, -39.5, -48, -40.5, -45)
    for i in range(4):
        a, b = i, i + 1
        P = [(xs[a], ys[a], -0.6), (xs[a] * 0.97, ys[a] * 1.25, lo[a]), (xs[b] * 0.97, ys[b] * 1.25, lo[b]), (xs[b], ys[b], -0.6)]
        poly('baner', P)
        poly('baner', [(x, y + 0.25, z) for x, y, z in reversed(P)])

    def y(x):
        for i in range(4):
            if xs[i] <= x <= xs[i + 1]:
                t = (x - xs[i]) / (xs[i + 1] - xs[i])
                return ys[i] + (ys[i + 1] - ys[i]) * t
        return ys[0]

    def stroke(a, b, w):
        (x0, z0), (x1, z1) = a, b
        d = Vector((x1 - x0, z1 - z0)).normalized()
        n = Vector((-d.y, d.x)) * w / 2
        k = max(1, int(abs(x1 - x0) / 1.8))
        for i in range(k):
            u, v = i / k, (i + 1) / k
            q = [(x0 + (x1 - x0) * t + e * n.x, z0 + (z1 - z0) * t + e * n.y) for t, e in ((u, -1), (v, -1), (v, 1), (u, 1))]
            pp = [(px, y(px) * (1 + 0.25 * -pz / 45) - 0.4, pz) for px, pz in q]
            c = (Vector(pp[1]) - Vector(pp[0])).cross(Vector(pp[2]) - Vector(pp[0]))
            poly('znak', pp if c.y < 0 else pp[::-1])
    stroke((-5.4, -23), (0, -11), 1.5)
    stroke((0, -11), (5.4, -23), 1.5)
    stroke((-3.0, -23), (0, -17), 1.2)
    stroke((0, -17), (3.0, -23), 1.2)
    for x, z in ((-3.6, -28), (0, -30), (3.6, -28)):
        stroke((x, z), (x, z - 3.4), 1.9)
    stroke((-6.4, -4.5), (6.4, -4.5), 0.9)
    stroke((-6.2, -35), (6.2, -35), 0.9)


# ---------------------------------------------------------------- the outer court
def flags(name, cells, z, seed, ms=('plyta', 'plyta2')):
    """Worn giant flagstones: cells = (x0, x1, y0, y1)."""
    group(name)
    rr = random.Random(seed)
    for i, (x0, x1, y0, y1) in enumerate(cells):
        g = 0.35
        zz = z + rr.uniform(-0.06, 0.06)
        c = rr.uniform(0.8, 2.2)
        q = [(x0 + g + c, y0 + g), (x1 - g, y0 + g), (x1 - g, y1 - g - c), (x1 - g - c, y1 - g), (x0 + g, y1 - g), (x0 + g, y0 + g + c)]
        lo_ = [(x + (0.3 if x < (x0 + x1) / 2 else -0.3) * -1, y, zz - 0.7) for x, y in q]
        up = [(x, y, zz) for x, y in q]
        poly(ms[rr.randrange(2)], up)
        strip(ms[0], lo_, up)


def disc(m, cx, cy, r, z, n, seed, j=0.06):
    rr = random.Random(seed)
    poly(m, [(cx + r * rr.uniform(1 - j, 1 + j) * math.cos(2 * math.pi * i / n), cy + r * rr.uniform(1 - j, 1 + j) * math.sin(2 * math.pi * i / n), z) for i in range(n)])


PX, PY, PR = 0.0, -66.0, 37.0


def court():
    rr = random.Random(31)
    cells = []
    y = -172.0
    while y < -30:
        h = rr.uniform(9, 12)
        x = -11.0 + rr.uniform(-1, 1)
        while x < 12:
            w = rr.uniform(8, 13)
            if rr.random() < 0.86:
                cells.append((x, min(x + w, 17), y, y + h))
            x += w
        y += h
    flags('bruk', cells, 0.28, 33)
    group('plac')
    disc('snieg2', PX, PY, PR + 3, 0.10, 22, 34)
    for k in range(9):          # giants' footprints from the gate to the forge and the pen
        t = k / 8
        x, y, a = (6 + 46 * t, -112 + 40 * t, -0.95) if k % 2 else (-8 - 38 * t, -108 + 44 * t, 0.85)
        with place((x + (2.5 if k % 4 < 2 else -2.5), y, 0.16), rz=a):
            poly('plyta2', [(-1.6, -3.6, 0), (1.4, -3.8, 0), (2.3, 1.0, 0), (1.9, 3.6, 0), (-1.5, 3.9, 0), (-2.1, 1.0, 0)])
    for x, y, a, b, h, sd in ((-98, -96, 15, 10, 7, 1), (95, -98, 16, 10, 7, 2), (-60, -104, 14, 6, 4, 3), (62, -104, 13, 6, 4, 4), (-104, -8, 10, 9, 6, 5), (96, -8, 10, 8, 6, 6)):
        rock('snieg', (x, y, -0.5), (a, b, h), 900 + sd, 14, flat=0.05)


def forge():
    """The giants' forge under the west wall: a furnace with a chimney of 62, an anvil, a quench trough of ice, arms on the wall."""
    group('kuznia')
    X, Y = 88.0, -62.0
    slab('kam3', X - 22, X + 14, Y - 19, Y + 19, -2, 2.0, 0.8)
    with place((X + 3, Y + 4, 2), rz=-math.pi / 2):          # the furnace looks to -X (the plaza)
        slab('kam3', -11, 11, -8, 9, 0, 26, 1.6)
        face(11, 9.6, -8, -6.6, 0, 26, 4, 7, 911, p=1.0, hole=lambda z: 5.2 if z < 13 else 0.0)
        for s in (-1, 1):
            with place((0, 0.5, 0), rz=s * math.pi / 2):
                face(8.5, 7.2, -11, -9.4, 0, 26, 4, 8, 912 + s, p=0.9)
        hull('kam3', [(x, y, z) for x, z in ((-5.4, 0), (5.4, 0), (5.4, 9), (0, 14), (-5.4, 9)) for y in (-8.2, -7.0)])
        poly('zar', [(-4.6, -8.4, 1.5), (4.6, -8.4, 1.5), (4.6, -8.4, 8.6), (0, -8.4, 12.8), (-4.6, -8.4, 8.6)])
        for k in range(5):
            rock('zar' if k % 2 else 'ogien', (-3.6 + 1.8 * k, -9.4, 1.4), (1.5, 1.4, 1.5), 915 + k, 8)
        for s in (-1, 1):
            slab('kam2', *sorted((s * 5, s * 8.4)), -11, -7, 0, 12, 0.5)
        hull('kam2', [(x, y, z) for y in (-11.4, -7) for x, z in ((-9, 11.6), (9, 11.6), (7.4, 16.4), (-7.4, 16.4))])
        cap(-7, 7, -11, -7.4, 16.4, 1.1, 0)
        with place((0, 2, 26)):
            octo('kam', 7.2, 4.6, 0, 34, 6)
            for z in (9, 21):
                octo('metal', 7.0 - z * 0.077 + 0.4, 6.9 - z * 0.077 + 0.3, z, z + 2, 6)
            octo('kam2', 5.8, 5.8, 34, 37, 6)
            octo('zar', 4.4, 3.0, 36.8, 37.6, 6)
    LIGHTS.append(((X - 14, Y + 4, 12), 9000, FIRE))
    group('kowadlo')
    with place((X - 15.5, Y - 9, 2), rz=0.25):
        trunk((0, 0, -1), (0, 0, 5.5), 4.0, 3.8, 921, stubs=0, n=9)
        hull('metal', [(x, y, z) for x, y, z in ((-3.4, -2.2, 5.5), (3.4, -2.2, 5.5), (3.4, 2.2, 5.5), (-3.4, 2.2, 5.5), (-2.4, -1.5, 7.4), (2.4, -1.5, 7.4), (2.4, 1.5, 7.4), (-2.4, 1.5, 7.4))])
        hull('metal', [(x, y, z) for x, y, z in ((-6.4, -2.2, 10), (5.4, -2.4, 10), (5.4, 2.4, 10), (-6.4, 2.2, 10), (-2.4, -1.5, 7.2), (2.6, -1.5, 7.2), (2.6, 1.5, 7.2), (-2.4, 1.5, 7.2), (-10.6, 0, 9.6))])
        hull('okno', [(x, y, z) for x in (-2, 4) for y in (-0.8, 0.8) for z in (10, 11.2)])
        # the hammer: its head on the ground, the haft on the anvil's edge
        limb('drewno', (7.5, -6, 2.6), (4.8, 3.4, 20), 0.75, 0.6, 7)
        box('kam2', (7.6, -6.4, 2.4), (9, 5, 4.8), (0.25, 0, 0.2))
    group('koryto')
    with place((X - 13, Y + 13, 2), rz=0.1):
        slab('kora', -8, 8, -3.4, 3.4, 0, 5.4)
        slab('lod2', -7, 7, -2.6, 2.6, 5.0, 5.7)
        blade('lod', (3, 0, 5), (0.3, 0, 1), 5, 1.4, 1)
    # axes and spears along the curtain, their heads up
    group('zbrojownia')
    for k in range(3):
        y = Y + 34 - k * 8.5
        a, b = Vector((X + 14, y, 0)), Vector((X + 23.0, y, 33 + k * 2))
        d = (b - a).normalized()
        limb('drewno', a, b, 0.9, 0.75, 6)
        c, f = a.lerp(b, 0.9), Vector((0, 1, 0))
        n = d.cross(f)
        if k == 1:
            hull('kam2', [c + d * v + f * u + n * w for v, u, w in ((0, -1.8, 0.8), (0, 1.8, 0.8), (0, -1.8, -0.8), (0, 1.8, -0.8), (3, -2.8, 0), (3, 2.8, 0), (13, 0, 0))])
            limb('sloj', c - d * 1.6, c + d * 0.8, 1.4, 1.4, 6)
        else:
            for s in ((1,) if k else (1,)):
                hull('metal', [c + d * v + f * (s * u) + n * w for v, u, w in ((-2, -1.4, 0.9), (2, -1.4, 0.9), (-2, -1.4, -0.9), (2, -1.4, -0.9), (-6, 7, 0), (-2.6, 9, 0), (2.6, 9, 0), (6, 7, 0))])


def pen():
    """The mammoths' pen: a ring of leaning slabs, its way in between two pairs of tusks, a trough and a heap of hay."""
    group('zagroda')
    X, Y, RX, RY = -84.0, -54.0, 25.0, 30.0
    for k in range(17):
        a = 2 * math.pi * k / 17
        if k in (0, 16, 1):
            continue
        h = 12.5 + (k * 5 % 4) * 1.6
        mega(X + RX * math.cos(a), Y + RY * math.sin(a), 9.6, 4.2, h, math.atan2(RX * math.cos(a), -RY * math.sin(a)) * 1 + 0.0, 930 + k, top=0.05, z=-1.5)
    for s in (-1, 1):
        for e in (0, 1):
            x, y = X + RX - 3.0 + e * 5, Y + s * (14.5 - e * 1.4)
            tusk([(x, y, -1), (x + 0.6, y + s * 1.8, 6), (x + 0.6, y + s * 1.0, 13), (x, y - s * 2.6, 19), (x - 0.4, y - s * 7.4, 22.5)], 1.7)
    for k, (x, y, r, h) in enumerate(((-96, -72, 8, 8), (-90, -76, 6, 5))):
        blob('sloj', (x, y, h * 0.2), (r, r * 0.9, h), 950 + k, 14)
        blob('snieg', (x, y, h * 0.75), (r * 0.62, r * 0.56, h * 0.5), 955 + k, 10)
    slab('kora', -104, -98, -58, -38, 0, 4.4)
    slab('lod2', -103.2, -98.8, -57.2, -38.8, 4.0, 4.7)


def shards():
    """A drift of ice broken against the walls' feet."""
    group('kry')
    rr = random.Random(66)
    for k in range(9):
        a = 2 * math.pi * k / 9
        q = 0 if k == 0 else rr.uniform(6, 11)
        L = 38 if k == 0 else rr.uniform(12, 27)
        blade(('lod_g', 'lod2', 'lod3', 'lod')[k % 4], (q * math.cos(a), q * math.sin(a) * 0.7, -2), (0.34 * math.cos(a), 0.3 * math.sin(a) - 0.08, 1), L, 4.6 if k == 0 else 3.4, 3.4 if k == 0 else 2.4, (math.cos(a + 0.6), math.sin(a + 0.6), 0))
    for k in range(5):
        a = 1.3 * k
        rock('snieg' if k % 2 else 'kam', (12 * math.cos(a), 8 * math.sin(a), 0), (5, 4, 3.4), 960 + k, 11, flat=0.2)
    for x, y, rz, s in ((-80, -132, 0.2, 1.0), (84, -134, 2.4, 1.05), (-146, -58, 1.4, 1.15), (138, -60, 4.0, 1.0), (-147, 40, 0.9, 1.25)):
        inst('kry', (x, y, 0), rz, 'a', (s, s, s))


# ---------------------------------------------------------------- the terrace, the stair, the ramps
def terrace():
    group('taras')
    PART['taras'] = 'b'
    for s in (-1, 1):
        x0, x1 = 28.0, 119.0
        c, hw = s * (x0 + x1) / 2, (x1 - x0) / 2
        with place((c, 0, 0)):
            slab('kam3', -hw, hw, 0.4, 8, -2, UP - 0.1)
            face(hw, hw, -1.6, 0, 0, UP - 1.8, 3, 13, 970 + s, p=1.3)
            slab('kam2', -hw, hw, -1.8, 5, UP - 2, UP + 0.1)
        for k in range(6):          # low teeth along the edge
            x = s * (57 + 11.5 * k)
            if s > 0 or k > 1:
                merlon(x, 1.4, UP, 7.0, 4.2, 5.4 + k % 2, 980 + k)
    poly('snieg', [(-121, 1.6, UP), (121, 1.6, UP), (121, 150, UP), (-121, 150, UP)])
    # the giant stair
    group('schody')
    PART['schody'] = 'b'
    rr = random.Random(12)
    for k in range(4):
        z = 6.0 * (k + 1)
        y = -28 + 7 * k
        xs = [-28] + sorted(rr.uniform(-1.5, 1.5) + c for c in ((-14, 0, 14) if k % 2 else (-8, 9))) + [28]
        for a, b in zip(xs, xs[1:]):
            slab(('kam2', 'plyta')[rr.randrange(2)], a + 0.15, b - 0.15, y, y + (7.6 if k < 3 else 9), -1.0 if k == 0 else z - 7, z, 0.0)
        for a, b in ((-28, -23), (22, 28), (-4, 3)):
            if (k + int(a)) % 3:
                cap(a, b, y + 4.4, y + 7.2, z, 1.6, 0)
    for s in (-1, 1):
        x = s * 32
        slab('kam', x - 4, x + 4, -33, 4, -2, UP + 3, 0.0)
        with place((x, -33, 0)):
            face(4, 4, 0, 0, 0, UP + 3, 3, 8, 985 + s, p=1.0)
        cap(x - 4, x + 4, -20, 3.6, UP + 3, 1.2, 0)
        bowl(x, -27, UP + 3, cold=True, part='b', w=12000)
    # the players' ramp beside it
    group('rampa')
    PART['rampa'] = 'b'
    hull('kam3', [(x, y, z) for x in (36, 49) for y, z in ((-54, -1), (1, -1), (1, UP - 0.5), (-54, -0.4))])
    hull('snieg2', [(x, y, z) for x in (36.6, 48.4) for y, z in ((-55, 0.05), (1, UP - 0.6), (1, UP + 0.05), (-55, -0.4))])
    for k in range(5):
        y = -46 + 10.4 * k
        z = (y + 55) / 56 * UP
        slab('kam' if k % 2 else 'kam2', 48.6, 53, y - 4.4, y + 4.4, -1, z + 6.5, 0.5, 0.4, 990 + k)
        cap(49.2, 52.4, y - 3.6, y + 3.6, z + 6.4, 0.9, 0)
    # ramps from the upper court on to the wall walks
    group('rampy_murow')
    PART['rampy_murow'] = 'b'
    for s, xo in ((-1, 118.0), (1, 113.8)):
        xi = xo - 11
        X = lambda x: s * x
        hull('kam3', [(X(x), y, z) for x in (xi, xo + 2) for y, z in ((57, UP - 1), (6, UP - 1), (6, WALK - 0.5), (57, UP - 0.4))])
        hull('kam3', [(X(x), y, z) for x in (xi, xo + 2) for y in (-8, 6.2) for z in (-1, WALK - 0.4)])
        hull('snieg2', [(X(x), y, z) for x in (xi + 0.4, xo + 1.8) for y, z in ((59, UP + 0.05), (6, WALK - 0.8), (6, WALK + 0.05), (59, UP - 0.5))])
        slab('plyta', *sorted((X(xi), X(xo + 3))), -8.4, 6, WALK - 1.4, WALK + 0.06)
        with place((X(xi), -1, 0), rz=-s * math.pi / 2):
            face(7, 7, 0, 0, UP * 0, WALK - 1.5, 5, 8, 995 + s, p=0.7)
        for k in range(4):
            y = 47 - 11.5 * k
            z = UP + (59 - y) / 53 * (WALK - UP)
            slab('kam' if k % 2 else 'kam2', *sorted((X(xi - 3), X(xi + 0.4))), y - 4.6, y + 4.6, UP - 1, z + 4.5, 0.4, 0.3, 40 + k)
            cap(*sorted((X(xi - 2.6), X(xi))), y - 4, y + 4, z + 4.4, 0.8, 0)


def upper_court():
    rr = random.Random(77)
    cells = []
    for i, r0 in enumerate((0, 9.5, 19)):
        pass
    y = 6.0
    while y < 50:
        h = rr.uniform(8, 11)
        x = -27 + rr.uniform(-2, 2)
        while x < 26:
            w = rr.uniform(9, 14)
            if rr.random() < 0.9:
                cells.append((x, x + w, y, min(y + h, 51)))
            x += w
        y += h
    flags('bruk_gorny', cells, UP + 0.26, 78)
    PART['bruk_gorny'] = 'b'
    # the giants' table, benches, tankards of v01, now by the west side
    with place((74 - TX, 30 - TY, UP)):
        table()
    for g in ('stol', 'lawy', 'kufle'):
        PART[g] = 'b'


# ---------------------------------------------------------------- the keep
KY = 54.0                               # its front


def keep_hole(z):
    z -= UP
    return 14.0 if z < 38 else max(0.0, 14 - (z - 38) * 0.6) if z < 52 else 0.0


def storey(name, hx0, hx1, y0, y1, z0, z1, bat, nc, blk, seed, hole=None, ms=KAM, back=True):
    """One storey of the keep: four faces of blocks with a batter (its core is built apart)."""
    cy, hy = (y0 + y1) / 2, (y1 - y0) / 2
    face(hx0, hx1, y0, y0 + bat, z0, z1, nc, blk, seed, p=1.7, hole=hole, ms=ms, c=1.0)
    for s in (-1, 1):
        with place((0, cy, 0), rz=s * math.pi / 2):
            face(hy, hy - bat, -hx0, -hx1, z0, z1, nc, blk * 1.3, seed + 5 + s, p=1.5, ms=ms, c=1.0)
    if back:
        with place((0, 0, 0), rz=math.pi):
            face(hx0, hx1, -y1, -y1 + bat, z0, z1, max(2, nc // 2), blk * 2, seed + 9, p=1.0, ms=ms)


def buttress(x, y, rz, w, d, z0, z1, seed):
    with place((x, y, 0), rz=rz):
        hull('kam', [(sx * a, b, z) for sx in (-1, 1) for a, b, z in ((w, -d, z0), (w, 2, z0), (w * 0.92, -d * 0.9, z0 + (z1 - z0) * 0.45), (w * 0.74, -d * 0.28, z1), (w * 0.74, 2, z1))])
        hull('snieg', [(sx * a, b, z) for sx in (-1, 1) for a, b, z in ((w * 0.95, -d * 0.93, z0 + (z1 - z0) * 0.45), (w * 0.78, -d * 0.32, z1), (w * 0.6, -d * 0.1, z1 + 1.8), (w * 0.8, -d * 0.66, z0 + (z1 - z0) * 0.62 + 2.4))])


def keep():
    T1, T2, T3 = 90.0, 136.0, 172.0
    # the first storey round the throne hall (an open doorway 28 x 50)
    group('donjon_1')
    storey('donjon_1', 57, 53, KY, 146, UP, T1, 4.0, 5, 14, 1000, hole=keep_hole)
    group('donjon_rdzen')
    for s in (-1, 1):
        hull('kam3', [(s * x, y, z) for x, y0, z in ((56.8, KY + 0.3, UP - 1), (52.8, KY + 4.3, T1), (31, KY + 0.3, UP - 1), (31, KY + 4.3, T1)) for y in (y0, 145.7 - (y0 - KY))])
        hull('kam3', [(s * x, y, z) for x, z in ((14, UP - 1), (14, UP + 38.5), (31.5, UP - 1), (31.5, T1)) for y in (KY + 0.4 + (4 if z > 60 else 0), KY + 10)] + [(s * 14, KY + 3.4, UP + 38.5), (s * 5.6, KY + 4.0, UP + 52), (s * 5.6, KY + 10, UP + 52), (s * 5.6, KY + 10, T1), (s * 5.6, KY + 4.3, T1)])
        with place((s * 30.9, 98, UP), rz=-s * math.pi / 2):        # the hall's inner side walls
            face(34, 34, 0, 0, 0, 56, 4, 15, 1020 + s, p=0.7, ms=('kam', 'kam2'))
    hull('kam3', [(s * 6, y, z) for s in (-1, 1) for y in (KY + 4, KY + 10) for z in (UP + 51, T1)])
    slab('kam3', -31.5, 31.5, 131, 145.4, UP - 1, T1)
    with place((0, 130.8, UP)):
        face(31, 31, 0, 0, 0, 56, 4, 15, 1024, p=0.7, ms=('kam', 'kam2'))
    slab('kam3', -53, 53, KY + 4.3, 141.7, UP + 56, T1)
    # doorway quoins and the great lintel under the skull
    for s in (-1, 1):
        z = UP
        for k, h in enumerate((14, 12, 12)):
            w = 8.5 if k % 2 else 6.5
            slab('kam2', *sorted((s * 13.6, s * (13.6 + w))), KY - 3.0, KY + 3, z + 0.15, z + h - 0.15, 0.6)
            z += h
        hull('kam2', [(s * x, y, zz) for y in (KY - 3.2, KY + 5) for x, zz in ((13.6, UP + 38.2), (22, UP + 38.2), (21, UP + 47), (8.4, UP + 47))])
    hull('kam', [(s * x, y, z) for s in (-1, 1) for y in (KY - 4.2, KY + 5) for x, z in ((9, UP + 47), (22, UP + 47.2), (19, UP + 56), (0, UP + 58))])
    # the hall's floor, fur-dark carpet of trodden snow to the throne
    cells = [(-30 + 15 * i, -15 + 15 * i, 60 + 14 * j, 74 + 14 * j) for i in range(4) for j in range(5)]
    flags('posadzka', cells, UP + 0.3, 1030)
    # storeys two and three, their broken shoulders, galleries with battlements
    group('donjon_2')
    slab('kam2', -54.5, 54.5, KY + 2.4, 143.4, T1, T1 + 3.2)
    slab('snieg', -52, 52, KY + 5, 141, T1 + 3, T1 + 4.0, 0.6)
    for i, x in enumerate((-26, -9, 9, 26)):
        merlon(x, KY + 4.6, T1 + 3, 10, 5, 9.5 + i % 2 * 2, 1040 + i)
    for s in (-1, 1):
        with place((0, 98, 0), rz=s * math.pi / 2):
            for i, x in enumerate((-24, -6, 12, 30)):
                merlon(x, -52.4, T1 + 3, 10, 5, 9 + i % 2 * 2, 1050 + i)
    hull('kam3', [(sx * x, y, z) for sx in (-1, 1) for x, ya, yb, z in ((39.7, 66.3, 141, T1), (36.7, 69.3, 138, T2)) for y in (ya, yb)])
    storey('donjon_2', 40, 37, 66, 141.4, T1 + 3, T2, 3.0, 3, 13, 1060)
    slab('kam2', -39.4, 39.4, 66.6, 141, T2, T2 + 3)
    slab('snieg', -37, 37, 69, 139, T2 + 2.9, T2 + 3.9, 0.6)
    for i, x in enumerate((-31, -11, 11, 31)):
        merlon(x, 68.6, T2 + 3, 9.4, 4.8, 8.5 + i % 2 * 2, 1070 + i)
    for s in (-1, 1):
        with place((0, 104, 0), rz=s * math.pi / 2):
            for i, x in enumerate((-26, -8, 10, 28)):
                merlon(x, -37.4, T2 + 3, 9.4, 4.8, 8 + i % 2 * 2, 1080 + i)
    group('donjon_3')
    with place((4, 106, 0)):
        tower(23, 17.5, T3, 1090, nc=4, blk=13, win=((0, 0.87),), head=10, crown=0, zb=T2 + 3)
        ice_crown(T3 + 4, 19, 1095, 10, 34, 1.5)
    for s in (-1, 1):
        for x, z in (((32.5, UP + 36), (46.5, UP + 36)) if s > 0 else ((-49, UP + 38),)):
            with place((x, KY + 2.4, 0)):
                slit(z, z + 15, 1.7, 0)
    for x in (-22, 0, 22):
        with place((x, 67.2, 0)):
            slit(T1 + 11, T1 + 24, 1.8, 0)
    group('donjon_przypory')
    for x, w, d, z1 in ((27.5, 4.6, 11, 80), (-19.5, 3.2, 8, 74)):
        buttress(x, KY + 1, 0, w, d, UP, z1, 1)
    for y in (76, 100, 124):
        for s in (-1, 1):
            buttress(s * 55, y, s * math.pi / 2, 5.5, 12, UP, 78, 2)
    # two corner turrets of unequal height
    group('donjon_wiezyczki')
    for x, y, h, sd, c in ((56, 60, 120, 1100, 26), (-54, 122, 146, 1110, 30)):
        with place((x, y, 0)):
            tower(13.5, 11.5, h, sd, nc=6, blk=11, win=((0, 0.60), (0, 0.8)) if x > 0 else ((0, 0.86), (7, 0.8)), head=7.5, crown=c, zb=UP)
    for g in ('donjon_1', 'donjon_2', 'donjon_3', 'donjon_rdzen', 'donjon_przypory', 'donjon_wiezyczki', 'posadzka'):
        PART[g] = 'b'
    # the hearth, the cauldron, the throne and the axe of v01
    with place((-HX, 58.0, UP)):
        k0 = len(LIGHTS)
        hearth()
        LIGHTS[k0 + 1] = (tuple(XF @ Vector(LIGHTS[k0 + 1][0])), LIGHTS[k0 + 1][1], FIRE)
        throne()
    for g in ('palenisko', 'kociol', 'tron', 'topor'):
        PART[g] = 'b'
    LIGHTS.append(((0, 98, UP + 40), 14000, FIRE))
    LIGHTS.append(((0, 50, UP + 16), 7000, FIRE))
    skull_door()


def skull_door():
    """The mammoth's old skull over the keep's doorway (v01's)."""
    group('czaszka')
    PART['czaszka'] = 'b'
    with place((0, KY - 5.6, UP + 50), rx=0.12):
        for s in (-1, 1):
            blob('kosc', (s * 3.0, 1.0, 14.6), (4.0, 4.0, 4.4), 335 + s, 16)
        hull('kosc', [(s * x, y, z) for s in (-1, 1) for x, y, z in ((6.6, -0.6, 11.0), (6.4, 3.0, 11.0), (5.4, -2.0, 14.0), (7.4, -1.0, 7.6), (6.8, 3.0, 6.4), (4.4, -3.0, 6.0), (4.2, -3.2, 10.6), (2.0, -2.4, 16.0))])
        hull('kosc', [(s * x, y, z) for s in (-1, 1) for x, y, z in ((4.4, -3.4, 8.0), (4.2, 1.0, 8.0), (3.6, -4.6, 0.0), (3.8, 0.5, 0.0), (4.4, -5.0, -4.6), (4.4, -1.0, -4.6), (1.2, -4.6, -3.0))])
        hull('oczodol', [(x, y, z) for x, z in ((-2.5, 9.6), (2.5, 9.6), (-3.0, 8.0), (3.0, 8.0), (-1.1, 5.2), (1.1, 5.2)) for y in (-4.25, -2.0)])
        for s in (-1, 1):
            hull('oczodol', [(s * x, y, z) for x, y, z in ((5.0, -3.0, 5.0), (6.6, -2.0, 5.4), (6.6, -2.0, 7.2), (5.0, -3.3, 7.0), (5.6, -0.5, 6.0))])
            limb('kosc', (s * 2.9, -2.6, 0.6), (s * 3.9, -3.8, -6.2), 1.9, 2.15, 8)
            tusk([(s * 3.8, -3.6, -5.0), (s * 6.6, -6.0, -11.5), (s * 11.4, -8.6, -15.6), (s * 17.0, -10.4, -15.2), (s * 21.4, -11.0, -10.4), (s * 23.0, -10.6, -4.0), (s * 21.8, -9.8, 1.6)], 1.85)


def falls(x0, x1, y, zt, zb, seed, n, out=5.0, foot=1.0):
    """Frozen falls: thick columns of ice side by side, stepping out towards the foot, a glowing core between them."""
    rr = random.Random(seed)
    w = (x1 - x0) / n
    for layer in range(3):
        for i in range(n):
            x = x0 + w * (i + 0.5 + (0.5 if layer == 1 else 0)) + rr.uniform(-0.2, 0.2) * w
            if x > x1:
                continue
            top = zt - (0, 0.10, 0.34)[layer] * (zt - zb) * rr.uniform(0.6, 1.4)
            yy = y - (0, 0.35, 0.75)[layer] * out
            bot = zb if layer or rr.random() < 0.8 else zb + rr.uniform(0.05, 0.2) * (zt - zb)
            r = w * rr.uniform(0.62, 0.85)
            m = ('lod_g' if i % 2 else 'lod3', 'lod2' if i % 3 else 'lod3', 'lod' if i % 2 else 'lod2')[layer]
            pts = []
            for k in range(6):
                a = 2 * math.pi * k / 6
                c, s = math.cos(a), math.sin(a)
                pts += [(x + r * 0.62 * c, yy + r * 0.5 * s + 1.0, top + rr.uniform(-1, 1)), (x + r * c, yy + r * 0.8 * s, bot + (top - bot) * 0.55), (x + r * 1.12 * foot * c, yy + r * 1.0 * s - 1.2, bot)]
            hull(m, pts)


def glacier():
    """The glacier that broke through the keep's east shoulder: a head of ice in the second storey, the falls down the
    first, a frozen stream over the upper court, the lower falls into the outer court."""
    rr = random.Random(55)
    group('lodowiec')
    for k, (x, y, z, sx, sy, sz) in enumerate(((-41, 80, 98, 19, 17, 20), (-47, 100, 92, 18, 20, 16), (-33, 72, 108, 11, 9, 16), (-52, 72, 86, 11, 12, 10), (-27, 88, 130, 13, 14, 14), (-40, 104, 112, 13, 15, 14))):
        rock(('lod3', 'lod2', 'lod', 'lod2', 'lod3', 'lod2')[k], (x, y, z + 7), (sx, sy, sz), 1200 + k, 16)
    for k, (x, y, z, d, L, w) in enumerate(((-36, 74, 112, (-0.25, -0.42, 1), 34, 6.0), (-46, 78, 100, (-0.65, -0.3, 1), 34, 5.4), (-24, 78, 130, (0.1, -0.35, 1), 26, 5.0), (-52, 92, 98, (-0.9, 0.05, 1), 30, 5.0),
                                            (-42, 66, 96, (-0.3, -0.9, 0.7), 22, 4.6), (-30, 66, 104, (0.25, -0.9, 0.6), 18, 4.2), (-34, 92, 132, (-0.35, 0, 1), 28, 5.0))):
        blade(('lod_g', 'lod2', 'lod3', 'lod', 'lod2', 'lod', 'lod2')[k], (x, y, z + 8), d, L * 1.1, w, w * 0.62, (d[1], -d[0], 0.1))
    rock('snieg', (-40, 86, 130), (14, 14, 7), 1210, 13, flat=0.2)
    group('lodospad_gorny')
    falls(-55, -23, KY + 1.5, 106, UP, 1220, 7, 9, 1.15)
    group('lod_strumien')
    q = [(-57, 48), (-24, 47), (-30, 26), (-34, 12), (-36, -1), (-66, -1), (-64, 14), (-60, 30)]
    hull('lod3', [(x, y, z) for x, y in q for z in (UP - 0.6,)] + [((x + 47) * 0.9 - 47, (y - 24) * 0.94 + 24, UP + 1.0) for x, y in q])
    for k in range(7):
        rock('lod' if k % 2 else 'lod2', (-46 + rr.uniform(-9, 9), 5 + 6 * k, UP + 0.8), (4.4, 3.4, 1.0), 1230 + k, 9)
    group('lodospad_dolny')
    falls(-65, -38, -2.5, UP + 1.5, 0, 1240, 6, 6, 1.2)
    rock('lod3', (-51, -14, 0), (17, 9, 1.2), 1245, 14)
    # ice through the west shoulder too: a few great shards
    group('lod_zachod')
    for k, (x, y, z, d, L, w) in enumerate(((50, 96, 82, (0.8, -0.2, 0.7), 26, 5), (38, 78, 104, (0.7, -0.5, 0.8), 20, 4.2), (54, 112, 70, (1, 0.1, 0.45), 24, 4.6))):
        blade(('lod2', 'lod_g', 'lod3')[k], (x, y, z), d, L, w, w * 0.6, (0, 1, 0))
    LIGHTS.append(((-40, 40, 62), 16000, BLUE))
    LIGHTS.append(((-50, -18, 16), 5000, BLUE))
    LIGHTS.append(((-36, 56, 136), 9000, BLUE))
    for g in ('lodowiec', 'lodospad_gorny', 'lod_strumien', 'lodospad_dolny', 'lod_zachod'):
        PART[g] = 'b'


def dress():
    # bowls: warm at the gate and in the outer court, cold on the stair (terrace())
    bowl(-31, -166, 0, w=16000)
    bowl(31, -166, 0, w=16000)
    bowl(-46, -96, 0, w=11000)
    bowl(50, -98, 0, w=11000)
    bowl(-20, 45, UP, part='b')
    bowl(20, 45, UP, part='b')
    # banners: the gate towers, the keep, the inner side of the gatehouse
    for x in (-43, 43):
        inst('sztandar', (x, GT[1] - 20.0, 58), 0, 'a', (1.05, 1, 1.0))
    for x in (-22.5, 22.5):
        inst('sztandar', (x, GY + 32, 88), math.pi, 'a', (0.62, 1, 0.8))
    inst('sztandar', (39.5, KY + 0.6, 57), 0, 'b', (0.9, 1, 0.68))
    inst('sztandar', (11, 64.6, 134), 0, 'b', (0.66, 1, 0.68))
    inst('sztandar', (-11, 64.6, 134), 0, 'b', (0.66, 1, 0.68))
    for s in (-1, 1):
        inst('sztandar', (s * 71, -2.6, 23), 0, 'b', (0.7, 1, 0.42)) if s > 0 else None
    # harpies' nests on the towers' rims and the keep's shoulder
    group('gniazdo')
    nest((0, 0, 0), 5.0, 1300)
    for x, y, z, part in ((C1[0] + 9, C1[1] - 9, 98.5, 'a'), (W1[0] - 3, W1[1] - 13, 98.5, 'a'), (-GT[0] - 13, GT[1] + 5, 107.5, 'a'), (E2[0] + 12, E2[1] - 4, 98.5, 'a'), (44, 72, 94.5, 'b'), (27, 74, 140.6, 'b')):
        inst('gniazdo', (x, y, z), x * 0.3, part)


def back_crags():
    """Shoulders of rock where the walls run into the mountain."""
    group('turnie')
    for x, y, rx, ry, h, sd in ((-122, 124, 24, 20, 92, 1), (-96, 140, 22, 16, 70, 2), (122, 120, 24, 20, 84, 3), (94, 140, 24, 16, 74, 4)):
        crag(x, y, rx, ry, h, 1400 + sd, (3, 5), 4, z=-2)


def build_scene():
    bowls()
    banner_module()
    walls()
    gate()
    court()
    forge()
    pen()
    shards()
    terrace()
    upper_court()
    keep()
    glacier()
    dress()
    back_crags()


# ---------------------------------------------------------------- the render's surroundings (not in the GLB)
def mammoth(x, y, yaw, s=1.0):
    with place((x, y, 0), rz=yaw):
        with scaled(s):
            for sx in (-1, 1):
                for sy in (-1, 1):
                    limb('c_mam', (sx * 2.6, sy * 4.2, 0), (sx * 2.4, sy * 4.0, 7), 1.5, 1.9, 7)
            blob('c_mam', (0, 0.5, 9), (4.6, 7.6, 4.6), 3, 18)
            blob('c_mam2', (0, -3.6, 12.6), (3.6, 4.0, 3.4), 4, 14)
            blob('c_mam', (0, -8.6, 11.6), (2.8, 3.0, 3.6), 5, 14)
            limb('c_mam2', (0, -10.6, 10), (0, -12, 3), 1.2, 0.6, 6)
            for sx in (-1, 1):
                curve_bone([(sx * 1.6, -10, 9), (sx * 3, -13.4, 5.6), (sx * 3.4, -16.4, 6), (sx * 2.2, -18, 9)], 0.6, 0.1)


BASE = 33.0
OX, OZ = 262.0, 150.0                   # the origin in the map frostpeak; game x = OX - bx, z = OZ + by


def inside(x, y):
    return abs(x) < 122 and -150 < y < 118


def terrain():
    rows = [[float(v) - BASE for v in ln.split(',')] for ln in open(TER)]
    b = {m: BM['ctx'].setdefault(m, bmesh.new()) for m in ('c_snow', 'c_rock', 'c_rock2', 'c_road')}
    X = [OX - (-420 + 8 * i) for i in range(len(rows[0]))]
    Y = [(-600 + 8 * j) - OZ for j in range(len(rows))]
    H = [[(-0.05 if inside(X[i], Y[j]) and rows[j][i] < 6 else rows[j][i]) for i in range(len(X))] for j in range(len(Y))]
    road = [(OX - x, z - OZ) for x, z in ((-200, 0), (0, 0), (260, -40), (500, 0), (720, 0))]
    road2 = [(OX - x, z - OZ) for x, z in ((260, -40), (300, -720))]
    road3 = [(0, -190), (0, -170)]

    def dist(px, py, pl):
        d = 1e9
        for (ax, ay), (bx, by) in zip(pl, pl[1:]):
            t = max(0, min(1, ((px - ax) * (bx - ax) + (py - ay) * (by - ay)) / ((bx - ax) ** 2 + (by - ay) ** 2)))
            d = min(d, math.hypot(px - ax - t * (bx - ax), py - ay - t * (by - ay)))
        return d
    for j in range(len(Y) - 1):
        for i in range(len(X) - 1):
            q = [(X[i], Y[j], H[j][i]), (X[i + 1], Y[j], H[j][i + 1]), (X[i + 1], Y[j + 1], H[j + 1][i + 1]), (X[i], Y[j + 1], H[j + 1][i])]
            zz = [p[2] for p in q]
            sl = (max(zz) - min(zz)) / 8
            cx, cy = X[i] - 4, Y[j] + 4
            m = 'c_snow'
            if sl > 0.9 and max(zz) > 8:
                m = 'c_rock' if (int(sum(zz) / 36)) % 3 else 'c_rock2'
            elif sl > 0.85 and max(zz) > 12:
                m = 'c_rock2' if (i * 7 + j * 3) % 3 == 0 else 'c_snow'
            for tri in ((0, 1, 2), (0, 2, 3)):
                f = b[m].faces.new([b[m].verts.new(q[k]) for k in tri])
                if f.normal.z < 0 or True:
                    f.normal_update()
                    if f.normal.z < 0:
                        f.normal_flip()

    def ribbon_(pl, w, dz):
        for (ax, ay), (bx, by) in zip(pl, pl[1:]):
            L = math.hypot(bx - ax, by - ay)
            n = max(1, int(L / 10))
            nx, ny = -(by - ay) / L, (bx - ax) / L
            pts = []
            for k in range(n + 1):
                x, y = ax + (bx - ax) * k / n, ay + (by - ay) * k / n
                i, j = (X[0] - x) / 8, (y - Y[0]) / 8
                if not (0 <= i < len(X) - 2 and 0 <= j < len(Y) - 2):
                    continue
                i0, j0 = int(i), int(j)
                h = max(H[j0 + a][i0 + c] for a in (0, 1) for c in (0, 1)) + dz
                pts.append((x, y, h))
            for p, q in zip(pts, pts[1:]):
                with place((0, 0, 0)):
                    poly('c_road', [(p[0] - nx * w, p[1] - ny * w, p[2]), (q[0] - nx * w, q[1] - ny * w, q[2]), (q[0] + nx * w, q[1] + ny * w, q[2]), (p[0] + nx * w, p[1] + ny * w, p[2])][::-1 if ny * (q[0] - p[0]) - nx * (q[1] - p[1]) < 0 else 1])
    ribbon_(road, 7, 0.25)
    ribbon_(road2, 4.5, 0.3)
    ribbon_(road3, 9, 0.35)


def context_scene():
    group('ctx')
    rr = random.Random(5)
    BM.setdefault('ctx', {})
    if TER:
        terrain()
    for k in range(26):
        a = 2 * math.pi * k / 26 + rr.uniform(-0.1, 0.1)
        d = rr.uniform(1100, 1500)
        x, y = d * math.cos(a), d * math.sin(a)
        h = rr.uniform(170, 360)
        q = h * rr.uniform(0.8, 1.1)
        cyl('c_far' if k % 2 else 'c_far2', (x, y, -16), q, h + 11, 6, 0.0, (0, 0, 0.3 * k))
        cyl('c_farsnow', (x, y, h * 0.6 - 5), q * 0.4 * 1.03, h * 0.4 + 1, 6, 0.0, (0, 0, 0.3 * k))
        for e in (-1, 1):
            u, v, t = x + e * q * 0.7 * -math.sin(a), y + e * q * 0.7 * math.cos(a), rr.uniform(0.45, 0.75)
            cyl('c_far' if k % 2 else 'c_far2', (u, v, -16), q * t, h * t + 11, 5, 0.0, (0, 0, 0.5 * k))
            cyl('c_farsnow', (u, v, h * t * 0.66 - 5), q * t * 0.355, h * t * 0.34 + 1, 5, 0.0, (0, 0, 0.5 * k))
    cyl('c_snow', (0, 0, -12), 1700, 1, 24)
    # players
    figure(-112, -268, 0, -0.5)
    figure(5, -205, 0, 0.1)
    figure(-9, -40, 0, 0.1)
    figure(43, -26, 12.7, 0.2)
    figure(4, 26, UP, 0.2)
    figure(112, 2, WALK, 0.6)
    # the giants, a mammoth, harpies
    giant(4, -176, 0, -0.3)
    giant(27, -56, 0, -0.35)
    giant(-14, 36, UP, 0.1)
    giant(64, -52, 0, -1.2)
    giant(-72, -106, WALK, 0.2, club=False)
    mammoth(-86, -50, 1.2, 1.15)
    for x, y, z, a in ((C1[0] + 9, C1[1] - 9, 100, 0.4), (-GT[0] - 13, GT[1] + 5, 109, 0.3), (44, 72, 96, 0)):
        harpy(x, y, z, a, 1.6)


SHOTS = [
    ((-196.0, -374.0, 22.0), (-8.0, -30.0, 70.0), 30, 'PERSP'),      # (1) the approach: the road from the tundra
    ((9.0, -101.0, 5.4), (-6.0, 10.0, 62.0), 18, 'PERSP'),         # (2) player's eye inside the gate, up to the keep
    ((-235.0, -355.0, 330.0), (4.0, 10.0, 52.0), 32, 'PERSP'),     # (3) from above
    ((0.0, 52.0, UP + 9.0), (0.0, 112.0, UP + 21.0), 19, 'PERSP'),  # (4) the throne hall from its doorway
    ((0.0, 0.0, 700.0), (0.0, 0.0, 0.0), 0, 'ORTHO'),              # (5) top-down (check only)
    ((4.0, -232.0, 5.4), (0.0, -136.0, 62.0), 20, 'PERSP'),        # (6) under the gate
    ((10.0, -96.0, 26.0), (-100.0, -45.0, 8.0), 22, 'PERSP'),       # (7) forge
    ((-420.0, -150.0, 60.0), (0.0, 70.0, 60.0), 28, 'PERSP'),      # (8) from the temple's side: the mountain behind
    ((20.0, -100.0, 22.0), (90.0, -50.0, 16.0), 22, 'PERSP'),        # (9) table, wall ramp
]


def remap():
    for g, items in BM.items():
        for m in list(items):
            t = REMAP.get(m)
            if t:
                src = items.pop(m)
                dst = items.setdefault(t, bmesh.new())
                mp = {v: dst.verts.new(v.co) for v in src.verts}
                for f in src.faces:
                    dst.faces.new([mp[v] for v in f.verts])
                src.free()


def main():
    global REF
    bpy.ops.wm.read_factory_settings(use_empty=True)
    build_scene()
    remap()
    sc = bpy.context.scene
    model = bpy.data.collections.new('twierdza_olbrzymow')
    sc.collection.children.link(model)
    parts = {'a': [], 'b': []}
    used = {}
    meshes = 0
    for g in sorted(BM):
        o = build_group(g, BM[g], model)
        meshes += 1
        t = tris([o])
        assert t < 5000, (g, t)
        if g in INST:
            org = Matrix.Translation(o.location)
            for i, (part, M) in enumerate(INST[g]):
                c = o if i == 0 else o.copy()
                if i:
                    model.objects.link(c)
                c.matrix_world = M @ org
                c.name = '%s%s_%d' % (PREFIX, g, i + 1)
                parts[part].append(c)
        else:
            parts[PART.get(g, 'a')].append(o)
        for m in o.data.materials:
            used.setdefault(m.name, 0)
        print('  %-22s %6d tris  x%d %d mats' % (g, t, len(INST.get(g, [1])), len(o.data.materials)))
    BM.clear()
    bpy.context.view_layer.update()
    everything = parts['a'] + parts['b']
    for nm, objs in (('A', parts['a']), ('B', parts['b']), ('ALL', everything)):
        vs = [(o.matrix_world @ v.co) for o in objs for v in o.data.vertices]
        print(nm, 'TRIS', tris(objs), 'OBJECTS', len(objs), 'BBOX', [round(min(v[i] for v in vs), 1) for i in range(3)], [round(max(v[i] for v in vs), 1) for i in range(3)])
    print('MESHES', meshes, 'MATERIALS', len(used), sorted(used))
    print('LIGHTS', len(LIGHTS), [(tuple(round(c, 1) for c in p), w) for p, w, _ in LIGHTS])
    if '--scratch' not in argv:
        for part, ref in (('a', 'world_giants_hold_01'), ('b', 'world_giants_hold_keep_01')):
            REF = ref
            r = marker(model)
            bpy.ops.object.select_all(action='DESELECT')
            for o in parts[part] + [r]:
                o.select_set(True)
            bpy.context.view_layer.objects.active = parts[part][0]
            glb = os.path.join(HERE, '%s_%s.glb' % (VER, part))
            bpy.ops.export_scene.gltf(filepath=glb, use_selection=True, export_yup=True, export_apply=False, export_format='GLB', export_materials='EXPORT')
            print('GLB', glb, os.path.getsize(glb))
    if RENDER:
        context_scene()
        ctxc = bpy.data.collections.new('scena')
        sc.collection.children.link(ctxc)
        build_group('ctx', BM['ctx'], ctxc)
        render_all()


main()
