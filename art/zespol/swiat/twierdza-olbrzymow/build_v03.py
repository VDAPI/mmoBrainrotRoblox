"""Twierdza Lodowych Olbrzymow v03 (swiat.twierdza-olbrzymow): v02 made raw. The layout, the walks, the plazas, the gate's
king and both files' origin are v02's; what changed:

- the masonry is cyclopean: courses that run crooked, joints that lean, blocks from the size of a hut to the size of a cart,
  one in ten standing out as a ledge with snow on it, breaches stopped with whole trunks;
- no battlements and no crowns of ice on the towers: a ring of standing stones of unequal height and a pair of tusks on each
  (the Ice Hold next door has the regular towers and the ice); a beacon burns between the stones on the keep;
- three pairs of ribs of a great beast stand over the giants' stair and the upper court and lead to the skull and the hearth;
- the Elite's place (73, -25) is a champion's seat: a floor of wedge stones, a giant's chair with a ram's skull at the
  tower's foot, a hearth in the terrace wall, two fires, shields; an axe of 50 studs leans on the terrace across the court.

    /tmp/bpyenv/bin/python build_v03.py [--no-render] [--samples 24] [--shots 1234] [--pct 50] [--scratch DIR] [--ter m.csv]
"""
import os

_p2 = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'build_v02.py')
_s2 = open(_p2, encoding='utf-8').read()
exec(compile(_s2[:_s2.rindex('\nmain()')], _p2, 'exec'), globals())

VER = arg('--ver', 'v03')
EX, EY, ER = 73.0, -25.0, 18.0          # the Elite's circle
AXE = ((-77.0, -20.0, -1.0), (-70.5, 5.4, 47.0))
RIBS = ((32.0, -8.0, UP + 2.6, 1.10), (31.0, 26.0, UP - 0.6, 1.0), (33.0, 40.0, UP - 0.6, 0.86))


def drop(g):
    """Forget a group v02 has just built, to build it anew."""
    for b in BM.pop(g).values():
        b.free()


# ---------------------------------------------------------------- the raw masonry
def face(hw0, hw1, y0, y1, z0, z1, nc, blk, seed, p=1.3, hole=None, ms=KAM, cx=0.0, c=0.8, snow=0.10):
    """v02's face with crooked courses: the lines between them tilt, the joints lean, the sizes run from hut to cart."""
    rr = random.Random(seed * 7 + 1)
    hs = [rr.uniform(0.72, 1.28) * (1.45 - 0.75 * k / max(1, nc - 1)) for k in range(nc)]
    tot = sum(hs)
    lines, z = [z0], z0
    for h in hs:
        z += h / tot * (z1 - z0)
        lines.append(z)
    lines[-1] = z1
    amp = [0.0] + [min(1.5, 0.13 * (z1 - z0) / nc) for _ in range(nc - 1)] + [0.0]
    ph = [rr.uniform(0, 6.28) for _ in lines]
    fr = [rr.uniform(1.6, 3.4) for _ in lines]

    def line(k, u):
        return lines[k] + amp[k] * math.sin(fr[k] * u + ph[k])
    for k in range(nc):
        zm = (lines[k] + lines[k + 1]) / 2
        t = (zm - z0) / (z1 - z0)
        hw = hw0 + (hw1 - hw0) * t
        n = max(1, round(2 * hw / blk * rr.uniform(0.85, 1.15)))
        off = 0.5 if k % 2 else 0.0
        cuts = [(-1.0, 0.0)]
        if n > 1:
            cuts += [(max(-0.93, min(0.93, -1 + 2 * (i + off + rr.uniform(-0.24, 0.24)) / n)), rr.uniform(-1.3, 1.3) / hw) for i in range(0 if off else 1, n)]
        cuts += [(1.0, 0.0)]
        cuts = [q for i, q in enumerate(cuts) if i in (0, len(cuts) - 1) or (q[0] - cuts[0][0]) * hw > 2.6 and (1 - q[0]) * hw > 2.6]
        for (ua, la), (ub, lb) in zip(cuts, cuts[1:]):
            segs = [(ua, la, ub, lb)]
            if hole:
                o = hole(zm) / hw
                if o > 0:
                    segs = [q for q in ((ua, la, min(ub, -o), lb if ub < -o else 0.0), (max(ua, o), la if ua > o else 0.0, ub, lb)) if q[2] - q[0] > 0.02]
            for a, sa, b, sb in segs:
                led = rr.random() < snow and (b - a) * hw > 3 and k < nc - 1
                pp = p * (rr.uniform(1.7, 2.1) if led else rr.uniform(0.35, 1.45))
                m = ms[rr.randrange(len(ms))]

                def P(u, zz, d, dx=0.0):
                    q = (zz - z0) / (z1 - z0)
                    return (cx + u * (hw0 + (hw1 - hw0) * q) + dx, y0 + (y1 - y0) * q - d, zz)
                g = 0.14
                C = [(a - sa, line(k, a) + g, 1, 1), (b - sb, line(k, b) + g, -1, 1), (b + sb, line(k + 1, b) - g, -1, -1), (a + sa, line(k + 1, a) - g, 1, -1)]
                B = [P(u, zz, 0, e * g) for u, zz, e, _ in C]
                w, hh = (b - a) * hw, lines[k + 1] - lines[k]
                F = []
                for u, zz, e, f in C:
                    F.append(P(u, zz + f * min(c * rr.uniform(0.5, 1.7), hh * 0.3), pp + rr.uniform(-0.3, 0.35) * min(1.6, p), e * min(c * rr.uniform(0.5, 1.8), w * 0.3)))
                poly(m, F)
                for e in range(4):
                    f = (e + 1) % 4
                    poly(m, [B[e], B[f], F[f], F[e]])
                if led:
                    (x3, y3, z3), (x2, y2, z2) = F[3], F[2]
                    hull('snieg', [(x3 - 0.4, y3 - 0.35, z3 - 0.2), (x2 + 0.4, y2 - 0.35, z2 - 0.2), (x3, y3 + pp, z3 + 0.2), (x2, y2 + pp, z2 + 0.2),
                                   (x3 + 0.9, y3 + 0.5, z3 + 0.8), (x2 - 0.9, y2 + 0.5, z2 + 0.8), (x3 + 0.6, y3 + pp, z3 + 1.5), (x2 - 0.6, y2 + pp, z2 + 1.5)])


def cap(x0, x1, y0, y1, z, h=1.4, o=0.5, m='snieg', seed=0):
    """Snow lying on a flat top: a heap, its crest off the middle."""
    rr = random.Random(seed + int(x0 * 3 + y0 * 7))
    w, d = x1 - x0, y1 - y0
    a, b = rr.uniform(0.2, 0.36), rr.uniform(0.2, 0.36)
    hull(m, [(x, y, z - 0.35) for x in (x0 - o, x1 + o) for y in (y0 - o, y1 + o)] + [(x, y, z + h * 0.35) for x in (x0 - o * 0.4, x1 + o * 0.4) for y in (y0 - o * 0.4, y1 + o * 0.4)] +
         [(x0 + w * u, y0 + d * v, z + h * q) for u, v, q in ((a, b, 1.1), (1 - b, a, 0.9), (1 - a, 1 - b, 1.15), (b, 1 - a, 0.95))])


def menhir(x, y, w, d, h, rz, seed, z=0.0, lean=(0, 0), m=None, snow=True):
    """A standing stone nobody has dressed: broad at the foot, a shoulder, a slanted broken top with snow on it."""
    rr = random.Random(seed)
    with place((x, y, z), rz=rz, rx=lean[0], ry=lean[1]):
        s, t = rr.choice((-1, 1)), rr.uniform(0.12, 0.3)
        lo_ = [(sx * w / 2, sy * d / 2, -1.2) for sx in (-1, 1) for sy in (-1, 1)]
        mi = [(sx * w * rr.uniform(0.44, 0.55), sy * d * rr.uniform(0.45, 0.56), h * rr.uniform(0.42, 0.6)) for sx in (-1, 1) for sy in (-1, 1)]
        up = [(sx * w * rr.uniform(0.26, 0.38), sy * d * rr.uniform(0.28, 0.38), h * (1 - (t if sx == s else 0)) + rr.uniform(-0.03, 0.03) * h) for sx in (-1, 1) for sy in (-1, 1)]
        hull(m or ('kam', 'kam2', 'kam', 'kam3')[seed % 4], lo_ + mi + up)
        if snow:
            hull('snieg', [(px * 1.16, py * 1.18, pz - 0.35) for px, py, pz in up] + [(px * 0.6, py * 0.55, pz + 1.3) for px, py, pz in up])


def merlon(x, y, z, w, d, h, seed):
    """No battlements: a stone set on end, each of its own height."""
    rr = random.Random(seed * 13 + 5)
    menhir(x, y, w * rr.uniform(0.86, 1.08), d, h * rr.choice((0.62, 0.9, 1.05, 1.3)), rr.uniform(-0.12, 0.12), seed, z=z, lean=(rr.uniform(-0.02, 0.07), rr.uniform(-0.06, 0.06)))


def slit(z0, z1, w, y):
    """A giants' window: two uprights and a lintel of raw stone, fire light behind."""
    w *= 1.25
    hull('kam3', [(x, y - d, z) for x, z in ((-w - 0.8, z0 - 0.8), (w + 0.8, z0 - 0.8), (w + 0.4, z1), (-w - 0.4, z1)) for d in (-1, 1.9)])
    poly('okno', [(-w, y - 2.0, z0), (w, y - 2.0, z0), (w * 0.8, y - 2.0, z1 - 0.6), (-w * 0.7, y - 2.0, z1 - 1.4)])
    for s in (-1, 1):
        hull('kam2', [(s * q, y - e, z) for e in (-0.8, 2.9) for q, z in ((w * 0.98, z0 - 1), (w + 2.2, z0 - 1), (w + 1.7, z1 - 0.4), (w * 0.8, z1 - 0.4))])
    hull('kam', [(sx * (w + 2.9) + 0.2, y - e, z + 0.35 * sx) for sx in (-1, 1) for e in (-0.8, 3.5) for z in (z1 - 0.7, z1 + 2.4)])
    cap(-w - 2.6, w + 2.8, y - 3.3, y, z1 + 2.5, 1.0, 0.1)
    cap(-w - 1.8, w + 1.8, y - 3.0, y, z0 - 1.6, 0.9, 0.2)


STONES = (8.6, 19.0, 12.5, 23.0, 9.5, 16.0, 21.0, 13.0)          # the ring on a tower's head, from its -Y side round


def stone_ring(r, z, w, k, seed, n=8, out=0.10):
    for i in range(n):
        with place((0, 0, 0), rz=2 * math.pi * i / n):
            menhir(0, -r, w * (1.12 if i == 0 else 0.95 if i % 2 else 0.82), 5.0, STONES[i % 8] * k, 0.0, seed + i, z=z, lean=(out if i else 0.0, 0.05 * ((i % 3) - 1)))


def tower(rb, rt, h, seed, ledge=None, nc=7, blk=10.0, win=((-1, 0.55),), head=9.0, crown=26.0, zb=0.0, broken=False):
    """v02's eight sides under a head of standing stones: no battlements, no ice; a pair of tusks leaning out."""
    ap = lambda z: rb + (rt - rb) * (z - zb) / (h - zb)
    octo('kam3', rb - 0.2, rt - 0.2, zb - 3, h)
    t = math.tan(math.pi / 8)
    for i in range(8):
        with place((0, 0, 0), rz=i * math.pi / 4):
            face(rb * t, rt * t, -rb, -rt, zb, h, nc, blk, seed + i, p=1.2)
            slab('kam', -rb * t - 1.0, rb * t + 1.0, -rb - 2.6, -rb + 2, zb - 3, zb + 5.5, 0.9, 0.5, seed + i)
            for q, zz in win:
                if q == i or (q == -1 and i in (0, 4)):
                    slit(h * zz, h * zz + 13, 1.5, -ap(h * zz + 6))
    octo('kam', rt - 0.5, rt + 3.2, h - 4.5, h)
    octo('kam3', rt + 3.2, rt + 2.6, h, h + 3.5)
    octo('snieg', rt + 1.4, rt - 1.0, h + 3.4, h + 4.8)
    stone_ring(rt + 0.3, h + 3.3, (rt + 3.2) * t * 1.75, head / 9.5, seed)
    for i in (1, 3, 6):
        with place((0, 0, 0), rz=i * math.pi / 4):
            icerow((-rt * t, -rt - 2.4, h - 1.2), (rt * t, -rt - 2.4, h - 1.2), 4, 4.0, 11.0, seed + 30 + i, 0.95)
    for s in (-1, 1):
        q = rt / 15
        with place((0, 0, 0), rz=s * 0.42):
            curve_bone([(0, -rt - 1.5, h - 3), (s * 1.0, -rt - 8.0 * q, h - 1), (s * 1.6, -rt - 12.5 * q, h + 5), (s * 1.0, -rt - 13.5 * q, h + 12), (-s * 0.6, -rt - 11 * q, h + 18.5)], 1.9 * q, 0.3)
    if broken:                          # a breach low in the shaft, stopped with trunks
        with place((0, 0, 0), rz=math.pi / 4):
            stopgap(-1.0, 9.0, h * 0.38, h * 0.38 + 15, -ap(h * 0.4 + 6), seed + 90)
    if ledge:
        z, w = ledge
        r0, r1 = ap(z) - 1, ap(z) + w
        A = [math.radians(a) for a in range(-22, 203, 25)]
        for a, b in zip(A, A[1:]):
            ring = [(r * math.cos(q), r * math.sin(q)) for r, q in ((r0, a), (r1, a), (r1, b), (r0, b))]
            hull('kam2', [(x, y, zz) for x, y in ring for zz in (z - 2.6, z)])
        for a in A[1:-1:2]:
            with place((0, 0, 0), rz=a):
                hull('kam3', [(x, y, zz) for y in (-1.8, 1.8) for x, zz in ((r0, z - 2.4), (r1 - 1.0, z - 2.4), (r0, z - 15))])


def stopgap(cx, w, z0, z1, y, seed):
    """A breach in a wall stopped with whole trunks, two iron bands round them, snow on their heads."""
    rr = random.Random(seed)
    n = 4
    hull('kam3', [(cx + sx * (w / 2 + 0.6), y - e, z) for sx in (-1, 1) for e in (-1, 1.9) for z in (z0 - 0.4, z1 - 1.6)])
    for i in range(n):
        x = cx - w / 2 + w * (i + 0.5) / n
        top = z1 + rr.uniform(-1.5, 2.5)
        limb('drewno' if i % 2 else 'kora', (x, y - 2.0, z0 - rr.uniform(0.4, 1.6)), (x + rr.uniform(-0.3, 0.3), y - 2.0, top), w / n * 0.56, w / n * 0.48, 6)
        rock('snieg', (x, y - 2.0, top), (w / n * 0.5, w / n * 0.5, 0.7), seed + i, 7, flat=0.2)
    for z in (z0 + 2.2, z1 - 4.4):
        boxr('metal', cx - w / 2 - 1.0, cx + w / 2 + 1.0, y - 2.0 - w / n * 0.62, y - 0.5, z, z + 1.5)


def ice_crown(z, r, seed, n=9, h=22.0, big=1.0):
    """The keep's head: a crown of leaning stones as tall as houses with the hold's beacon burning in it."""
    for i in range(7):
        with place((0, 0, 0), rz=2 * math.pi * i / 7 + 0.2):
            menhir(0, -r * 0.62, 10.5 - i % 3, 6.0, (27, 19, 30, 23, 32, 17, 25)[i], 0, seed + i, z=z - 1, lean=(0.16, 0.05 * (i % 3 - 1)))
    octo('metal', 6.2, 8.0, z - 1, z + 6.5, 8)
    octo('zar', 7.2, 6.0, z + 6.4, z + 7.2, 8)
    fire((0, 0, z + 6.6), 6.6, 30.0, seed + 40, 8)


def buttress(x, y, rz, w, d, z0, z1, seed):
    with place((x, y, 0), rz=rz):
        zm = z0 + (z1 - z0) * 0.5
        hull('kam', [(sx * a, b, z) for sx in (-1, 1) for a, b, z in ((w, -d, z0), (w, 2, z0), (w * 0.94, -d * 0.86, zm), (w * 0.9, 2, zm))])
        hull('kam2', [(sx * a, b, z) for sx in (-1, 1) for a, b, z in ((w * 0.8, -d * 0.52, zm - 1), (w * 0.8, 2, zm - 1), (w * 0.66, -d * 0.3, z1), (w * 0.66, 2, z1))])
        cap(-w * 0.9, w * 0.9, -d * 0.84, -d * 0.45, zm, 1.6, 0.2, seed=int(x))
        cap(-w * 0.62, w * 0.62, -d * 0.28, 1.6, z1, 1.5, 0.3, seed=int(x))


# ---------------------------------------------------------------- the curtain walls
def wall_modules():
    for v, nm in ((0, 'mur_a'), (1, 'mur_b')):
        group(nm)
        hull('kam3', [(sx * 15, y, z) for sx in (-1, 1) for y, z in ((-8.8, -3), (6.3, -3), (-6.0, WALK - 0.1), (6.3, WALK - 0.1))])
        face(15, 15, -9.0, -6.2, 0, WALK, 5, 10.5, 700 + v, p=1.6, snow=0.16)
        slab('kam', -15, 15, -11.8, -6, -3, 5.0, 0.0, 0, 1)
        with place((0, 0, 0), rz=math.pi):
            face(15, 15, -6.5, -6.5, 0, WALK - 1.6, 4, 11, 710 + v, p=0.9, snow=0.0)
        slab('plyta', -15, 15, -6, 7.8, WALK - 1.6, WALK)
        poly('snieg2', [(-15, -3.6, WALK + 0.12), (15, -3.6, WALK + 0.12), (15, 1.2, WALK + 0.12), (3, 3.4, WALK + 0.12), (-15, 2.0, WALK + 0.12)])
        slab('kam', -15, 15, -9.4, -4.0, WALK - 3.0, WALK + 4.5)
        for i, x in enumerate((-11.0, -3.2, 5.2, 12.2)):
            menhir(x, -6.9, (7.4, 7.0, 8.4, 5.2)[i], 4.6, ((13, 7.5, 16, 10), (8, 15, 6.5, 11))[v][i], 0.05 * (i - 1), 720 + v * 5 + i, z=WALK + 4.4, lean=(0.04, 0.05 * (i % 3 - 1)))
        icerow((-14, -9.0, WALK - 2.8), (14, -9.0, WALK - 2.8), 7, 4.0, 11.0, 730 + v, 0.9)
        if v == 0:
            hull('kam', [(sx * w, y, z) for sx in (-1, 1) for w, y, z in ((6.4, -17.5, -3), (6.4, -8, -3), (5.6, -15.0, 18), (5.4, -8, 18))])
            hull('kam2', [(sx * w - 0.6, y, z) for sx in (-1, 1) for w, y, z in ((4.8, -13.4, 17), (4.8, -8, 17), (4.0, -10.6, 34), (4.0, -7, 34))])
            cap(-5.4, 5.4, -14.8, -12.8, 18.0, 1.4, 0.2)
            cap(-4.4, 3.2, -10.4, -7.4, 34.0, 1.6, 0.3)
        else:
            stopgap(6.2, 9.0, 20, 36, -7.7, 740)
            for k, (x, L, w) in enumerate(((-9.5, 24, 4.0), (-4.5, 33, 4.4), (0.5, 18, 3.4))):
                blade(('lod3', 'lod2', 'lod3')[k], (x, -10.4, -2), ((x + 4) * 0.02, -0.05, 1), L, w, 2.6, (0, 1, 0))
        hull('snieg', [(-15, -20, -0.6), (15, -19, -0.6), (-15, -9, -0.6), (15, -9, -0.6), (-15, -11.6, 4.4), (15, -11.6, 3.4), (0, -12, 6.4), (-15, -9, 4), (15, -9, 3)])


TOWERS = ((C1, -0.75, 0), (C2, 0.75, 1), (E1, -math.pi / 2, 1), (W1, math.pi / 2, 0), (E2, -math.pi * 0.62, 0), (W2, math.pi * 0.62, 1))
NEST = (0.0, -15.6, 84 + 3.3 + 8.8)      # on the ring's low broad stone, in the tower's own frame


def walls():
    wall_modules()
    for v, nm in ((0, 'baszta'), (1, 'baszta_b')):
        group(nm)
        tower(18.5, 15.0, 84, 800 + 20 * v, ledge=(WALK, 9.0), win=((0, 0.60),), broken=v == 1, nc=6, blk=11)
    for (x, y), rz, v in TOWERS:
        inst('baszta_b' if v else 'baszta', (x, y, 0), rz)
    curtain(C1, (-GT[0], GT[1]), 15, 17, 2)
    curtain((GT[0], GT[1]), C2, 17, 15, 2, 1)
    curtain(E1, C1, 14, 14, 2, 1)
    curtain(C2, W1, 14, 14, 2)
    curtain(E2, E1, 14, 14, 3)
    curtain(W1, W2, 14, 14, 3, 1)


_gate = gate


def gate():
    _gate()
    group('brama_glowa')                # the frown: no dark slot between the brows
    hull('kam', [(sx * 1.7, GY - 1 + y, z) for sx in (-1, 1) for y, z in ((-8, 84), (-17.6, 86), (-15.8, 92.5), (-8, 97.5), (-13.6, 97.4))])
    # the doors anew: fewer studs, planks of whole trunks, frost at the foot
    drop('brama_wrota')
    group('brama_wrota')
    for s, ang in ((-1, math.radians(60)), (1, math.radians(82))):
        with place((s * 17.0, GY + 9, 0), rz=s * -ang if s > 0 else ang):
            for k in range(5):
                a, b = -s * (0.2 + 3.3 * k), -s * (3.3 * (k + 1))
                slab('drewno' if (k + (s > 0)) % 2 else 'kora', *sorted((a, b)), -1.5, 1.5, 0.6, 48 + (0.6, 2.4, -0.8, 3.0, 0.9)[k], 0.25)
            for z in (7, 23.5, 40):
                boxr('metal', *sorted((0.3 * s, -s * 16.6)), -2.05, 2.05, z, z + 3.4)
                for k in range(0, 5, 2):
                    for d in (-1, 1):
                        with place((-s * (1.9 + 3.3 * k), d * 1.9, z + 1.7), rz=0 if d < 0 else math.pi):
                            hull('metal', [(x, 0, q) for x, q in ((-1, -1), (1, -1), (1, 1), (-1, 1))] + [(0, -1.3, 0)])
            for k in range(6):
                a0, a1 = 2 * math.pi * k / 6, 2 * math.pi * (k + 1) / 6
                for d in (-1, 1):
                    limb('metal', (-s * 13.4 + 2.7 * math.cos(a0), d * 2.4, 17 + 2.7 * math.sin(a0)), (-s * 13.4 + 2.7 * math.cos(a1), d * 2.4, 17 + 2.7 * math.sin(a1)), 0.55, 0.55, 4)


def flags(name, cells, z, seed, ms=('plyta', 'plyta2')):
    """Worn giant flagstones, no two alike, a few split."""
    group(name)
    rr = random.Random(seed)
    for x0, x1, y0, y1 in cells:
        zz = z + rr.uniform(-0.06, 0.06)
        j = lambda: rr.uniform(0.2, 1.3)
        q = [(x0 + j(), y0 + j()), ((x0 + x1) / 2, y0 + 0.3), (x1 - j(), y0 + j()), (x1 - 0.3, (y0 + y1) / 2), (x1 - j(), y1 - j()), (x0 + j(), y1 - j())]
        lo_ = [(x, y, zz - 0.7) for x, y in q]
        up = [((x0 + x1) / 2 + (x - (x0 + x1) / 2) * 0.96, (y0 + y1) / 2 + (y - (y0 + y1) / 2) * 0.96, zz) for x, y in q]
        poly(ms[rr.randrange(2)], up)
        strip('kam3', lo_, up)


_court, _forge, _terrace, _keep, _dress = court, forge, terrace, keep, dress


def court():
    keep_rock = globals()['rock']

    def rock_(m, c, s, seed, *a, **k):
        if seed != 906:                 # the drift where the champion's seat stands now
            keep_rock(m, c, s, seed, *a, **k)
    globals()['rock'] = rock_
    _court()
    globals()['rock'] = keep_rock




def forge():
    _forge()
    drop('zbrojownia')


# ---------------------------------------------------------------- the stair, the ramp, the ribs
def drift_wedge(x0, x1, yb, yf, z, h, seed):
    """Snow blown into the corner of a step: high at the back, running out to nothing."""
    rr = random.Random(seed)
    xm = x0 + (x1 - x0) * rr.uniform(0.35, 0.65)
    hull('snieg', [(x0, yb, z - 0.2), (x1, yb, z - 0.2), (x0 + (xm - x0) * 0.5, yb, z + h * 0.7), (xm, yb, z + h), (x1 - (x1 - xm) * 0.5, yb, z + h * 0.55),
                   (xm - (xm - x0) * 0.6, yf + 0.8, z - 0.2), (xm + (x1 - xm) * 0.5, yf, z - 0.2), (xm, (yb + yf) / 2, z + h * 0.55)])


def terrace():
    _terrace()
    drop('schody')
    group('schody')
    rr = random.Random(12)
    for k in range(4):
        z = 6.0 * (k + 1)
        y = -28 + 7 * k
        xs = [-28] + sorted(rr.uniform(-3, 3) + c for c in ((-15, 1, 15) if k % 2 else (-10, 9))) + [28]
        for i, (a, b) in enumerate(zip(xs, xs[1:])):
            yf, yb, zl = y + rr.uniform(-1.0, 0.7), y + (7.6 if k < 3 else 9), -1.0 if k == 0 else z - 7
            w = rr.uniform(0.6, 2.2)
            hull(('kam2', 'kam', 'plyta')[(i + k) % 3], [(x, yy, zz) for x in (a + 0.16, b - 0.16) for yy, zz in ((yf, zl), (yb, zl), (yb, z), (yf - 0.1, z - w))] +
                 [(a + rr.uniform(0.5, 2.0), yf + w, z), (b - rr.uniform(0.5, 2.0), yf + w * 0.8, z), (a + rr.uniform(0.4, 1.6), yf + rr.uniform(0.2, 0.9), zl + 0.2 if k else -1), (b - 0.16, yf - 0.5, z - 3.2)])
        for a, b, h in (((-28, -15, 2.6), (12, 28, 2.2)), ((-28, -20, 2.2), (-6, 5, 1.2), (21, 28, 2.8)), ((-28, -12, 2.4), (17, 28, 2.0)), ((-28, -19, 1.6), (20, 28, 1.8)))[k]:
            if k < 3:
                drift_wedge(a, b, y + 7.4, y + 2.0, z, h, 60 + k * 5 + int(b))
    for s in (-1, 1):
        x = s * 32
        slab('kam3', x - 4, x + 4, -33, 4, -2, UP + 2.4, 0.0)
        with place((x, -33, 0)):
            face(4, 4, 0, 0, 0, UP + 2.6, 3, 8, 985 + s, p=1.0)
        for e in (-1, 1):
            with place((x + e * 4, -14.5, 0), rz=e * math.pi / 2):
                face(18.5, 18.5, 0, 0, 0, UP + 2.6, 3, 11, 1500 + s * 3 + e, p=0.8)
        slab('kam2', x - 4.8, x + 4.8, -33.9, 4.4, UP + 1.6, UP + 3, 0.3)
        cap(x - 4.2, x + 4.2, -18, 3.6, UP + 3, 1.6, 0)
    # the players' ramp: the way itself as it was, its outer side a broken wall of blocks towards the champion's yard
    drop('rampa')
    group('rampa')
    hull('kam3', [(x, y, z) for x in (36, 49) for y, z in ((-54, -1), (1, -1), (1, UP - 0.5), (-54, -0.4))])
    hull('snieg2', [(x, y, z) for x in (36.6, 48.4) for y, z in ((-55, 0.05), (1, UP - 0.6), (1, UP + 0.05), (-55, -0.4))])
    for k in range(5):
        y = -46 + 10.4 * k
        z = (y + 55) / 56 * UP
        top = z + 6.5
        slab('kam3', 48.6, 52.2, y - 5.1, y + 5.1, -1, top - 0.4, 0.2)
        with place((52.0, y, 0), rz=math.pi / 2):
            face(5.1, 4.9, 0, 0, 0, top, max(2, round(top / 7.5)), 7, 990 + k, p=0.8, snow=0.0)
        with place((48.7, y, 0), rz=-math.pi / 2):
            face(5.0, 4.8, 0, 0, z - 2.0, top, 1, 6, 1510 + k, p=0.35, snow=0.0)
        cap(48.4, 52.8, y - 4.7, y + 4.6, top - 0.1, 1.5, 0.2)
        if k != 3:                      # a stone thrown on top, or what is left of one
            menhir(50.4, y + (1.6, -1.2, 0.8, 0, -1.4)[k], (5.4, 7.6, 6.2, 0, 7.0)[k], 3.6, (3.4, 6.4, 4.0, 0, 7.5)[k], math.pi / 2 + 0.1, 1520 + k, z=top)


PART['zagroda'] = 'b'                   # (the first file's triangles)


def ribs():
    """The ribs of a great beast, old and clean, three pairs over the way to the throne hall; one of them broken off."""
    group('zebra')
    PART['zebra'] = 'b'
    for i, (x, y, z, k) in enumerate(RIBS):
        for s in (-1, 1):
            pts = [(s * x, y, z), (s * (x + 5.5 * k), y - 1, z + 17 * k), (s * (x + 5.0 * k), y - 2.5, z + 34 * k), (s * (x - 3 * k), y - 4.5, z + 49 * k), (s * (x - 15 * k), y - 6, z + 58 * k), (s * (x - 23 * k), y - 6.5, z + 59.5 * k)]
            R = [3.4, 3.3, 3.0, 2.5, 1.7, 0.0]
            if (i, s) == (1, -1):
                pts = pts[:3]
                pts[2] = (pts[2][0], pts[2][1], pts[2][2] - 6)
            for q in range(len(pts) - 1):
                limb('kosc', pts[q], pts[q + 1], R[q] * k ** 0.5, R[q + 1] * k ** 0.5, 6)
            if len(pts) == 3:           # its broken end
                c = Vector(pts[2])
                for e in range(3):
                    a = 2.1 * e
                    limb('kosc', c + Vector((1.5 * math.cos(a), 1.5 * math.sin(a), -1.5)), c + Vector((1.9 * math.cos(a), 1.9 * math.sin(a), 3.4 - e)), 1.5, 0.0, 4)
            else:                       # snow along its back
                hull('snieg', [Vector(pts[3]) + Vector((s * 0.6, d, 1.9 * k)) for d in (-1.5, 1.5)] + [Vector(pts[4]) + Vector((s * 0.8, d, 1.2 * k)) for d in (-1.1, 1.1)] +
                     [Vector(pts[3]).lerp(Vector(pts[4]), t) + Vector((s * 0.5, 0, 3.3 * k)) for t in (0.2, 0.8)])
            for e in range(4):          # stones wedged round its foot
                a = 1.57 * e + 0.5
                rock(('kam', 'kam2', 'snieg', 'kam3')[e], (s * x + 3.0 * math.cos(a), y + 3.0 * math.sin(a), z + 0.6), (2.4, 2.1, 2.2), 1600 + i * 9 + e + (s > 0) * 4, 9, flat=0.3)


# ---------------------------------------------------------------- the champion's place
def low_fire(x, y, h=7.0, seed=1):
    """A fire of the yard: a pile of stones, an iron pan, flames as tall as a player and a half."""
    with place((x, y, 0), rz=seed):
        octo('kam3', 3.7, 3.1, -1.5, h * 0.55, 6)
        octo('kam2', 3.4, 2.6, h * 0.5, h, 6)
        octo('metal', 3.0, 4.6, h - 0.3, h + 2.0, 8)
        octo('zar', 4.0, 3.2, h + 1.9, h + 2.6, 8)
        fire((0, 0, h + 2.1), 3.6, 9.5, 1700 + seed, 6)


SEAT = (104.0, EY)
PANS = ((90.5, -40.0), (94.0, -8.5))
HEARTH = 72.0


def shield(y, z, r, x, seed):
    """A giant's round shield of planks leaning on the ramp's wall, its face to the yard (+X)."""
    with place((x, y, z), rz=math.pi / 2, rx=-0.10):
        n = 12
        ring = [(r * math.cos(2 * math.pi * k / n), r * math.sin(2 * math.pi * k / n)) for k in range(n)]
        hull('metal', [(a, b, c) for a, c in ring for b in (-0.55, 0.45)])
        for i in range(5):
            u0, u1 = (-0.9 + 0.36 * i) * r, (-0.9 + 0.36 * (i + 1)) * r - 0.15
            e = [math.sqrt(max(0.05, 0.84 - (u / r) ** 2)) * r for u in (u0, u1)]
            hull('drewno' if i % 2 else 'kora', [(u, b, sg * q) for u, q in zip((u0, u1), e) for sg in (-1, 1) for b in (-1.0, 0)])
        hull('metal', [(0.3 * r * math.cos(a), -0.9, 0.3 * r * math.sin(a)) for a in [k * 1.047 for k in range(6)]] + [(0.12 * r * math.cos(a), -2.2, 0.12 * r * math.sin(a)) for a in [k * 1.571 for k in range(4)]])


def champion():
    rr = random.Random(91)
    # the floor: a ring of wedge stones round a dark round stone with the hold's sign
    group('krag')
    PART['krag'] = 'b'
    n = 15
    for k in range(n):
        a0, a1 = 2 * math.pi * k / n + 0.02, 2 * math.pi * (k + 1) / n - 0.02
        r0, r1 = 10.6, rr.uniform(16.2, 17.6)
        q = [(r0 * math.cos(a0), r0 * math.sin(a0)), (r1 * math.cos(a0), r1 * math.sin(a0)), (r1 * 1.01 * math.cos((a0 + a1) / 2), r1 * 1.01 * math.sin((a0 + a1) / 2)), (r1 * math.cos(a1), r1 * math.sin(a1)), (r0 * math.cos(a1), r0 * math.sin(a1))]
        z = 0.30 + rr.uniform(-0.04, 0.05)
        up = [(EX + u, EY + v, z) for u, v in q]
        poly(('plyta', 'kam2', 'plyta2', 'kam')[k * 3 % 4], up)
        strip('kam3', [(x + (x - EX) * 0.012, y + (y - EY) * 0.012, -0.5) for x, y, _ in up], up)
    disc_ = [(EX + 10.0 * math.cos(2 * math.pi * k / 20), EY + 10.0 * math.sin(2 * math.pi * k / 20), 0.34) for k in range(20)]
    poly('kam3', disc_)
    strip('kam3', [(x, y, -0.5) for x, y, _ in disc_], disc_)
    with place((EX, EY, 0.44), rz=-math.pi / 2):        # the mountain, the three teeth: looking to the seat
        def stroke(a, b, w, h=0.0):
            (x0, y0), (x1, y1) = a, b
            d = Vector((x1 - x0, y1 - y0)).normalized() * w / 2
            P = [(x0 + d.y, y0 - d.x, h), (x1 + d.y, y1 - d.x, h), (x1 - d.y, y1 + d.x, h), (x0 - d.y, y0 + d.x, h)]
            poly('plyta2', P)
        for u, v, w in ((6.2, 5.2, 1.5), (3.2, 1.6, 1.2)):
            stroke((-u, -1.6), (0, v), w)
            stroke((0, v), (u, -1.6), w, 0.06)
        for x in (-3.4, 0, 3.4):
            stroke((x, -3.4), (x, -6.4), 1.5)
    # the seat: a dais, a block with furs, a back of three stones, tusks, a ram's skull over it
    group('stolec')
    PART['stolec'] = 'b'
    with place((SEAT[0], SEAT[1], 0), rz=-math.pi / 2):
        hull('kam3', [(sx * a, y, z) for sx in (-1, 1) for a, y, z in ((12.6, -11.0, -1), (12.6, 6, -1), (11.9, -10.2, 2.6), (12.1, 6, 3.0))])
        for sx, w in ((-1, 6.5), (1, 5.0)):
            drift_wedge(sx * 9.5 - w / 2, sx * 9.5 + w / 2, -5.6, -10.4, 2.7, 2.0, 1720 + sx)
        hull('kam2', [(sx * a, y, z) for sx in (-1, 1) for a, y, z in ((7.6, -5.4, 2), (7.8, 4, 2), (7.0, -5.8, 10.6), (7.2, 4, 11.2), (7.4, -6.2, 7))])
        for sx, w, h in ((-1, 7.6, 25), (1, 7.0, 29)):
            menhir(sx * 7.4, 3.6, w, 5.2, h, 0.04 * sx, 1730 + sx, z=1.5, lean=(-0.03, 0.05 * sx), m='kam')
        menhir(0, 2.8, 9.6, 5.0, 35, 0.0, 1734, z=1.5, lean=(-0.03, 0.0), m='kam2')
        for sx in (-1, 1):              # arms
            hull('kam', [(sx * a, y, z) for a, y, z in ((6.8, -6.8, 2), (11.4, -6.4, 2), (6.9, 3, 2), (11.4, 3, 2), (7.0, -7.2, 15.2), (10.6, -6.6, 14.6), (7.0, 3, 16.6), (10.8, 3, 16.0))])
            cap(*sorted((sx * 7.2, sx * 10.6)), -1.5, 2.8, 15.8, 1.0, 0.1)
            tusk([(sx * 11.6, -1.0, 1), (sx * 14.6, -3.4, 9), (sx * 15.6, -5.0, 18), (sx * 14.0, -6.0, 27), (sx * 10.6, -6.4, 33)], 1.7)
        hull('futro', [(x, y, z) for x in (-6.2, 5.8) for y, z in ((-6.6, 10.6), (3, 11.0), (-6.2, 12.0), (3, 12.4))])
        hull('futro', [(x, y, z) for x, z in ((-5.8, 11.6), (5.6, 11.6), (-4.8, 5.4), (4.2, 5.0), (-0.4, 4.0)) for y in (-7.5, -6.0)])
        for k in range(8):
            x = -5.4 + 1.5 * k
            limb('kora' if k % 2 else 'futro', (x, -7.0, 8.0), (x * 1.05, -7.7, 3.4 + (k * 5 % 3) * 0.8), 1.0, 0.0, 4)
        # the skull lies against the back's top, its horns round the stones
        with place((0, -0.6, 24.5), rx=0.30):
            s = 4.4
            hull('kosc', [(x * s, y * s, z * s) for x in (-0.58, 0.58) for y in (-0.30, 0.45) for z in (0.05, 0.85)] + [(0, 0.05 * s, 1.08 * s)])
            hull('kosc', [(x * s, y * s, z * s) for x, z in ((-0.46, 0.55), (0.46, 0.55), (-0.26, -0.95), (0.26, -0.95), (-0.34, 0.1), (0.34, 0.1)) for y in (-0.55, -0.05)])
            for sx in (-1, 1):
                hull('kam3', [(sx * a * s, y * s, b * s) for a, b in ((0.20, 0.38), (0.48, 0.46), (0.44, 0.70), (0.22, 0.60)) for y in (-0.60, -0.3)])
                curve_bone([(sx * u * s, v * s, w * s) for u, v, w in ((0.45, 0.0, 0.80), (1.15, -0.10, 1.25), (1.85, -0.25, 0.95), (2.05, -0.40, 0.25), (1.65, -0.60, -0.25), (1.25, -0.72, 0.0))], 0.30 * s, 0.07 * s)
    for i, (x, y) in enumerate(PANS):
        low_fire(x, y, 7.0, i + 1)
    LIGHTS.append(((92.0, -36.0, 17.0), 6000, FIRE))
    LIGHTS.append(((90.0, -10.0, 17.0), 6000, FIRE))
    # the hearth in the terrace wall: jambs, a lintel, a hood, a fire a player could stand in
    group('kominek')
    PART['kominek'] = 'b'
    with place((HEARTH, -1.2, 0)):
        hull('kam3', [(sx * a, y, z) for sx in (-1, 1) for a, y, z in ((9, -2.7, -1), (9, 1, -1), (8, -2.7, 14), (8, 1, 14))])
        poly('zar', [(-7.6, -2.9, 0.4), (7.6, -2.9, 0.4), (7.2, -2.9, 6.6), (3.0, -2.9, 10.6), (-3.4, -2.9, 9.6), (-7.2, -2.9, 6.0)])
        for k in range(7):
            x = -6.0 + 2.0 * k
            hh = (4.5, 7.5, 6.0, 10.5, 7.0, 8.5, 5.0)[k]
            hull('ogien2' if k in (1, 3, 5) else 'ogien', [(x + u, v, w) for u, v, w in ((-1.3, -3.1, 1.2), (1.3, -3.1, 1.2), (0, -4.1, 1.6), (-1.1, -3.1, hh * 0.45), (1.0, -3.1, hh * 0.45), (0, -3.9, hh * 0.4), (0.4, -3.2, hh))])
        for k in range(3):
            limb('kora', (-6.6 + 4.2 * k, -3.6, 0.7), (-2.0 + 4.2 * k, -3.7, 1.1), 0.8, 0.7, 6)
        for sx in (-1, 1):
            hull('kam2' if sx > 0 else 'kam', [(sx * a, y, z) for a, y, z in ((7.6, -4.2, -1), (12.8, -4.0, -1), (7.6, 1, -1), (12.8, 1, -1), (7.8, -4.0, 6.2), (12.4, -3.8, 6.4), (7.8, 1, 6.2), (12.4, 1, 6.4))])
            hull('kam' if sx > 0 else 'kam2', [(sx * a, y, z) for a, y, z in ((7.2, -3.9, 6.4), (12.0, -3.8, 6.6), (7.2, 1, 6.4), (12.0, 1, 6.6), (7.0, -3.6, 12.6), (11.4, -3.5, 12.6), (7.0, 1, 12.6), (11.4, 1, 12.6))])
        hull('kam', [(x, y, z) for x, z in ((-13.4, 12.7), (13.0, 12.6), (12.4, 17.4), (-12.6, 18.2)) for y in (-4.3, 1)])
        cap(-12.2, 12.0, -4.2, -1.6, 17.8, 1.3, 0.1)
        hull('kam3', [(sx * a, y, z) for sx in (-1, 1) for a, y, z in ((8.4, -3.2, 17), (8.4, 1, 17), (5.6, -2.0, UP + 3.4), (5.6, 1.4, UP + 3.4))])
        cap(-5.6, 5.6, -2.0, 1.4, UP + 3.4, 1.2, 0.2)
    LIGHTS.append(((HEARTH, -10.0, 8.0), 6500, FIRE))
    group('tarcze')
    PART['tarcze'] = 'b'
    shield(-7.6, 8.2, 8.0, 54.4, 1)


def great_axe():
    """An axe of 50 studs leaning on the terrace: left where its owner went in."""
    group('wielki_topor')
    PART['wielki_topor'] = 'b'
    a, b = Vector(AXE[0]), Vector(AXE[1])
    d = (b - a).normalized()
    limb('drewno', a, a.lerp(b, 0.5), 1.7, 1.5, 8)
    limb('kora', a.lerp(b, 0.5), b, 1.5, 1.4, 8)
    for t in (0.10, 0.16, 0.22, 0.28):
        lash(a.lerp(b, t), 1.9, d, 1.5, 8)
    c = a.lerp(b, 0.86)
    out = Vector((-1, 0, 0))
    out = (out - d * out.dot(d)).normalized()
    f = d.cross(out)

    def pts(L):
        return [c + out * u + d * v + f * w * e for u, v, w in L for e in (-1, 1)]
    hull('kam3', pts(((-4.4, -3.0, 2.2), (-4.4, 3.0, 2.2), (2.4, -3.8, 2.6), (2.4, 3.8, 2.6))))
    hull('metal', pts(((2.0, -3.4, 1.9), (2.0, 3.4, 1.9), (9.0, -8.6, 0.7), (10.0, 7.6, 0.7), (11.0, -3.0, 0.7), (11.2, 2.4, 0.7))))
    hull('plyta2', pts(((8.6, -8.2, 0.75), (9.6, 7.2, 0.75), (10.6, -9.8, 0.05), (13.4, -4.0, 0.05), (13.8, 2.0, 0.05), (12.2, 9.0, 0.05))))
    limb('kam3', c - out * 4.2, c - out * 10.0, 2.2, 0.0, 5)
    for v in (-1.9, 1.9):
        hull('sloj', pts(((-2.2, v - 0.6, 2.9), (2.0, v - 0.6, 2.9), (-2.2, v + 0.6, 2.9), (2.0, v + 0.6, 2.9))))
    rock('snieg', a + Vector((0.4, -0.2, 0.6)), (4.6, 4.0, 2.0), 1801, 11, flat=0.1)


def keep():
    _keep()
    group('palenisko')                  # a fire that is seen from the plaza
    fire((3.5, 82.0, UP + 1.0), 5.2, 19.0, 1810, 7)
    LIGHTS.append(((4, 100, 205), 20000, FIRE))


def dress():
    _dress()
    INST['sztandar'] = [q for q in INST['sztandar'] if abs(q[1].translation.x - 71) > 1]     # the hearth stands there now
    INST['gniazdo'] = []
    for (x, y), rz, v in TOWERS:
        if (x, y) in (C1, W1, E2):
            p = mtx((x, y, 0), (0, 0, rz)) @ Vector(NEST)
            inst('gniazdo', p, x * 0.3, 'b')
    inst('gniazdo', (44, 78, 94.4), 1.0, 'b')
    inst('gniazdo', (30, 84, 140.2), 2.0, 'b')
    for (x, y), rz, v in TOWERS[:2]:    # the front corners' beacons
        inst('ogien_cieply', (x, y, 84 + 4.6 - 20.6), x, 'a')
    ribs()
    champion()
    great_axe()


SHOTS = [
    ((-196.0, -374.0, 22.0), (-8.0, -30.0, 70.0), 30, 'PERSP'),      # (1) the approach
    ((6.0, -104.0, 9.0), (-1.0, 10.0, 40.0), 18, 'PERSP'),         # (2) the plaza: stair, ribs, hearth
    ((56.0, -30.0, 10.5), (100.0, -23.5, 14.0), 18, 'PERSP'),       # (3) the Elite's place: the champion's seat
    ((-70.0, -330.0, 400.0), (6.0, -8.0, 30.0), 33, 'PERSP'),     # (4) from above
    ((4.0, -232.0, 8.4), (0.0, -136.0, 58.0), 19, 'PERSP'),        # (5) the way in
    ((92.0, -34.0, 8.0), (52.0, -8.0, 9.0), 19, 'PERSP'),          # (6) the Elite's place back to the hearth and the ramp
    ((0.0, -80.0, 10.0), (-85.0, -20.0, 22.0), 20, 'PERSP'),       # (7) the pen, the great axe
    ((0.0, 8.0, UP + 10.0), (0.0, 100.0, UP + 26.0), 19, 'PERSP'),  # (8) the upper court, the throne hall
    ((-150.0, -300.0, 14.0), (-85.0, -110.0, 26.0), 40, 'PERSP'),   # (A) the wall near
    ((0.0, 0.0, 700.0), (0.0, 0.0, 0.0), 0, 'ORTHO'),              # (9) top-down (check only)
]

_cs = context_scene


def context_scene():
    real = globals()['giant']
    # (two of the giants of v02's pictures stood before the cameras)
    globals()['giant'] = lambda x, y, *a, **k: None if (x, y) in ((4, -176), (27, -56)) else real(x, y, *a, **k)
    _cs()
    globals()['giant'] = real
    giant(24, -176, 0, -0.3)
    figure(3.0, -90, 0, 0.0)
    figure(66, -28, 0.3, -1.3)
    figure(80, -18, 0.3, 0.6)
    figure(-3, -200, 0, 0.0)


main()
