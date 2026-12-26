"""Twierdza Lodowych Olbrzymow v03 (swiat.twierdza-olbrzymow): v02 made raw. The layout, the walks, the plazas, the gate's
king and both files' origin are v02's; what changed:

- the masonry is cyclopean: courses that run crooked, joints that lean, blocks from the size of a hut to the size of a cart,
  one in ten standing out as a ledge with snow on it, breaches stopped with whole trunks;
- no battlements and no crowns of ice on the towers: a ring of standing stones of unequal height and a pair of tusks on each
  (the Ice Hold next door has the regular towers and the ice); a beacon burns between the stones on the keep;
- three pairs of ribs of a great beast stand over the giants' stair and the upper court and lead to the skull and the hearth;
- the pen is boulders, trunks lashed to tusks and a hurdle of a gate; along the lower court's edges a split shield, a sledge,
  bones, fallen stones, a trodden path; ice in the masonry is pale and swollen, the frozen falls have a foot;
- the Elite's place (73, -25) is a champion's seat: a floor of wedge stones, a giant's chair with a ram's skull at the
  tower's foot, a hearth in the terrace wall, two fires, shields, the king's
  likeness carved on the ramp's wall between two torches; an axe of 53 studs lies on the terrace's edge across the court.
- the towers' galleries lie 0.25 over the walls' walks (they were in one plane); sprawdz_plaszczyzny.py looks for such faces;
- the pen's side of the lower court is lived in: a second fire, hay, a manger, drifts at the walls' feet, trails in the snow.

    /tmp/bpyenv/bin/python build_v03.py [--no-render] [--samples 24] [--shots 1234] [--pct 50] [--scratch DIR] [--ter m.csv]
"""
import os

_p2 = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'build_v02.py')
_s2 = open(_p2, encoding='utf-8').read()
# (surfaces that lay 0.05 apart, moved from each other: the prints on the plaza, a table's planks, a bowl's soup, snow on rock)
for _a, _b in (("y, 0.16), rz=a)", "y, 0.175), rz=a)"),
               ("exec(compile(_src[", "_src = _src.replace('TY + 15.6, 7.6, 7.95)', 'TY + 15.6, 7.6, 8.1)').replace('TY + 4.6, 16.45), 2.1, 0.3', 'TY + 4.6, 16.55), 2.1, 0.3').replace('p[2] - 0.55) for p in top]', 'p[2] - 0.35) for p in top]').replace('cy, 0), 9.0, 1.1, 14', 'cy, 0), 9.0, 0.96, 14')\nexec(compile(_src[")):
    assert _a in _s2, _a
    _s2 = _s2.replace(_a, _b)
exec(compile(_s2[:_s2.rindex('\nmain()')], _p2, 'exec'), globals())

VER = arg('--ver', 'v03')
EX, EY, ER = 73.0, -25.0, 18.0          # the Elite's circle
GALLERY = WALK + 0.25                   # the towers' galleries lie a doorstep over the walls' walks that run in under them
AXE = ((-77.0, -17.5, -1.0), (-70.0, 8.8, 45.0))          # (its haft lies on the terrace's edge: y -1.8, z 24.1)
PAL.update({'futro': '#74675E', 'slad': '#A3AEC2'})
ALLPAL.update(PAL)
EMIT.update({'zar': 0.65, 'ogien': 0.75, 'ogien2': 0.9})    # (render only: a flame keeps its colour under the exposure)
RIBS = ((32.0, -8.0, UP + 2.6, 1.10), (31.0, 26.0, UP - 0.6, 1.0), (33.0, 40.0, UP - 0.6, 0.86))


def drop(g):
    """Forget a group v02 has just built, to build it anew."""
    for b in BM.pop(g).values():
        b.free()


# ---------------------------------------------------------------- lighter helpers (what they saved went into the court)
def tube(m, pts, R, n):
    """One skin along a bent line, no hidden joints; the last ring may be a point."""
    P = [Vector(p) for p in pts]
    b = bmesh.new()
    D = [(P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized() for i in range(len(P))]
    u = D[0].orthogonal().normalized()
    rings = []
    for p, d, r in zip(P, D, R):
        u = (u - d * u.dot(d)).normalized()
        w = d.cross(u)
        rings.append([b.verts.new(p + (u * math.cos(a) + w * math.sin(a)) * r) for a in [2 * math.pi * (k + 0.5) / n for k in range(n)]] if r > 0.02 else [b.verts.new(p)])
    b.faces.new(rings[0])
    for A, B in zip(rings, rings[1:]):
        for k in range(n):
            q = (k + 1) % n
            b.faces.new((A[k], A[q], B[q], B[k]) if len(B) > 1 else (A[k], A[q], B[0]))
    if len(rings[-1]) > 1:
        b.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    merge(b, m)


def tusk(pts, r, m='kosc'):
    n = len(pts) - 1
    tube(m, pts, [r * (1 - (i / n) ** 1.6) for i in range(n)] + [0.0], 6)


def curve_bone(pts, r0, r1, m='kosc'):
    n = len(pts) - 1
    tube(m, pts, [r0 + (r1 - r0) * i / n for i in range(n + 1)], 5)


def icicle(p, ln, r=0.3, m='lod', n=3, rot=0.3):
    q = [(p[0] + r * math.cos(2 * math.pi * k / n + rot), p[1] + r * math.sin(2 * math.pi * k / n + rot), p[2]) for k in range(n)]
    for k in range(n):
        poly(m, [q[(k + 1) % n], q[k], (p[0], p[1], p[2] - ln)])


def tankard(c, s, seed, rot=(0, 0, 0), foam=True):
    with place(c, rz=rot[2], rx=rot[0], ry=rot[1]):
        with scaled(s):
            cyl('drewno', (0, 0, 0), 1.75, 4.2, 8, 1.45)
            for z, r in ((0.7, 1.86), (3.3, 1.68)):
                cyl('metal', (0, 0, z), r, 0.5, 8)
            if foam:
                rock('piana', (0.1, 0.1, 4.2), (1.45, 1.35, 0.7), seed, 10, flat=0.2)
            else:
                cyl('oczodol', (0, 0, 4.1), 1.16, 0.16, 8)
            tube('drewno', [(1.5, 0, 0.9), (2.7, 0, 1.2), (2.7, 0, 3.0), (1.4, 0, 3.4)], [0.36] * 4, 4)


# ---------------------------------------------------------------- the raw masonry
def ice_block(B, F, w, h, drip, seed):
    """Ice that filled a hole in the masonry: pale, swollen, no two faces alike, icicles growing out of its lower edge."""
    rr = random.Random(seed)
    F = [Vector(p) for p in F]
    B = [Vector(p) for p in B]
    n = (F[1] - F[0]).cross(F[3] - F[0]).normalized()
    M = [F[e].lerp(F[(e + 1) % 4], rr.uniform(0.35, 0.65)) + n * rr.uniform(0.2, 0.9) for e in range(4)]
    c = (F[0] + F[1] + F[2] + F[3]) / 4 + (F[1] - F[0]) * rr.uniform(-0.18, 0.18) + (F[3] - F[0]) * rr.uniform(-0.15, 0.2) + n * rr.uniform(0.9, 1.9)
    for e in range(4):
        f = (e + 1) % 4
        poly(('lod', 'lod2', 'lod', 'lod2')[(e + seed) % 4], [F[e], M[e], c])
        poly(('lod2', 'lod', 'lod2', 'lod2')[(e + seed) % 4], [M[e], F[f], c])
        poly('lod2', [B[e], M[e], F[e]])
        poly('lod2', [B[e], B[f], M[e]])
        poly('lod2', [B[f], F[f], M[e]])
    if drip:
        for t in ((0.2, 0.45, 0.8) if w > 6 else (0.3, 0.7)):
            p = F[0].lerp(F[1], t + rr.uniform(-0.08, 0.08)) + n * 0.1
            r = rr.uniform(0.45, 0.85)
            icicle((p.x, p.y, p.z + 0.9), min(h * 0.9, rr.uniform(2.5, 6.5)), r, 'lod' if t < 0.4 else 'lod2', 4, rr.uniform(0, 1))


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
                if m == 'lod3' and (k * 5 + round(a * 7) + seed) % 5 > 2:
                    m = 'kam2'          # (fewer of them)
                if m == 'lod3':
                    ice_block(B, F, w, hh, k > 0 and zz > 8, seed + k * 31 + int(a * 50))
                else:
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
    octo('kam3', rb - 0.2, rt - 0.2, zb - 3, h - 1.0)          # (its top under the head's, not in one plane with it)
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
                # a console of three stones under the gallery, each let into the wall and shorter than the one it bears
                for q, (za, zb, u, w) in enumerate(((z - 5.6, z - 2.5, 0.92, 2.5), (z - 9.4, z - 5.7, 0.62, 2.1), (z - 13.6, z - 9.5, 0.34, 1.7))):
                    x1 = r0 + (r1 - r0) * u
                    hull(('kam2', 'kam', 'kam2')[q], [(x, y, zz) for y in (-w, w) for x, zz in ((r0 - 0.4, za), (r0 - 0.4, zb), (x1, zb), (x1 - 0.3, zb - 1.5), (r0 + (x1 - r0) * 0.45, za))])


def stopgap(cx, w, z0, z1, y, seed):
    """A breach in a wall stopped with whole trunks, two iron bands round them, snow on their heads."""
    rr = random.Random(seed)
    n = 4
    hull('kam3', [(cx + sx * (w / 2 + 0.6), y - e, z) for sx in (-1, 1) for e in (-1, 1.9) for z in (z0 - 0.4, z1 - 1.6)])
    for i in range(n):
        x = cx - w / 2 + w * (i + 0.5) / n
        top = z1 + rr.uniform(-1.5, 2.5)
        limb('drewno' if i % 2 else 'kora', (x, y - 2.0 - i % 2 * 0.12, z0 - rr.uniform(0.4, 1.6)), (x + rr.uniform(-0.3, 0.3), y - 2.0 - i % 2 * 0.12, top), w / n * 0.56, w / n * 0.48, 6)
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
        tower(18.5, 15.0, 84, 800 + 20 * v, ledge=(GALLERY, 9.0), win=((0, 0.60),), broken=v == 1, nc=6, blk=11)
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
    flat = globals()['poly']

    def fire_not_panel(m, pts):         # the furnace's mouth: a bank of coals with flames on it, black behind
        if m == 'zar' and len(pts) == 5:
            hull('zar', [(x, y, z) for x, y, z in ((-4.8, -8.0, 0.4), (4.8, -8.0, 0.4), (-4.6, -9.8, 0.4), (4.6, -9.8, 0.4), (-3.6, -8.2, 3.0), (3.2, -8.2, 3.6), (0.4, -8.4, 4.4))])
            for k, (x, h, r) in enumerate(((-3.0, 5.4, 1.2), (-0.8, 8.0, 1.5), (1.6, 6.6, 1.3), (3.4, 4.2, 1.0))):
                hull('ogien' if k % 2 else 'ogien2', [(x + r * math.cos(j * 1.257), -9.0 + 0.7 * r * math.sin(j * 1.257), 2.4 + h * 0.2) for j in range(5)] + [(x, -9.0, 1.8), (x + 0.3 - k * 0.2, -8.9, 2.4 + h)])
            for k in range(3):
                rock('kam3', (-3.2 + 3.1 * k, -9.7, 1.6), (1.3, 0.9, 1.0), 1790 + k, 8)
        else:
            flat(m, pts)
    globals()['poly'] = fire_not_panel
    _forge()
    globals()['poly'] = flat
    drop('zbrojownia')


# ---------------------------------------------------------------- the stair, the ramp, the ribs
def drift_wedge(x0, x1, yb, yf, z, h, seed):
    """Snow blown into the corner of a step: high at the back, running out to nothing."""
    rr = random.Random(seed)
    xm = x0 + (x1 - x0) * rr.uniform(0.35, 0.65)
    hull('snieg', [(x0, yb, z - 0.2), (x1, yb, z - 0.2), (x0 + (xm - x0) * 0.5, yb, z + h * 0.7), (xm, yb, z + h), (x1 - (x1 - xm) * 0.5, yb, z + h * 0.55),
                   (xm - (xm - x0) * 0.6, yf + 0.8, z - 0.2), (xm + (x1 - xm) * 0.5, yf, z - 0.2), (xm, (yb + yf) / 2, z + h * 0.55)])


def terrace():
    plain = globals()['face']           # (the hearth is let into the wall there: its blocks up to 15 left out)
    globals()['face'] = lambda *a, **k: plain(*a, **(dict(k, hole=lambda z: 9.0 if z < 15 else 0.0) if a[8] == 971 else k))
    _terrace()
    globals()['face'] = plain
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
            hull(('kam2', 'kam', 'plyta')[(i + k) % 3], [(x, yy, zz) for x in (a + 0.16, b - 0.16) for yy, zz in ((yf, zl), (yb, zl), (yb, z if k < 3 else z - 0.14), (yf - 0.1, z - w))] +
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
PENX, PENY, PENA, PENB = -84.0, -54.0, 25.0, 30.0


def pen_at(k, q=1.0):
    a = 2 * math.pi * k / 17
    return PENX + PENA * q * math.cos(a), PENY + PENB * q * math.sin(a)


def pen_stone(x, y, w, d, h, rz, seed, lean):
    """A boulder rolled here and set up by hand: broad, crooked, leaning, snow on its shoulder."""
    rr = random.Random(seed)
    with place((x, y, 0), rz=rz, rx=lean[0], ry=lean[1]):
        P = []
        for z, q in ((-2.0, 1.0), (h * rr.uniform(0.22, 0.36), 1.08), (h * rr.uniform(0.6, 0.76), 0.86), (h, 0.46)):
            P.append([(sx * a * w / 2 * q * rr.uniform(0.86, 1.1) + (rr.uniform(-0.08, 0.08) * w if z == h else 0), sy * b * d / 2 * q * rr.uniform(0.86, 1.12), z + (rr.uniform(-0.09, 0.05) * h if z > 0 else 0))
                      for sx, sy, a, b in ((-1, -1, 0.7, 1), (1, -1, 0.7, 1), (1, 0, 1, 0.2), (1, 1, 0.7, 1), (-1, 1, 0.7, 1), (-1, 0, 1, 0.2))])
        hull(('kam2', 'plyta2')[seed % 2], sum(P, []))
        hull('snieg', [(x * 1.15, y * 1.2, z - 0.25) for x, y, z in P[3]] + [(x * 0.55, y * 0.55, z + 1.3) for x, y, z in P[3][::2]] + [(x * 0.8, y * 0.9, z + 0.45) for x, y, z in P[2][:2]])


def pen_rail(a, b, seed):
    """Three trunks from boulder to boulder, lashed to a tusk driven into the ground between them."""
    rr = random.Random(seed)
    a, b = Vector((*a, 0)), Vector((*b, 0))
    d = (b - a).normalized()
    n = Vector((d.y, -d.x, 0))          # outwards
    M = [a.lerp(b, t) for t in (0.30, 0.68)]
    for i, m in enumerate(M):
        e = d * (-1 if i == 0 else 1)
        tusk([m + n * u + e * v + Vector((0, 0, z)) for u, v, z in ((-0.4, 0, -1.5), (0.2, 0.6, 4.5), (0.3, 2.0, 9.5), (-0.6, 4.4, 13.5), (-2.0, 7.4, 15.5))], 1.35)
    for k, z in enumerate((3.0, 7.0, 11.0)):
        p = a - d * rr.uniform(-0.6, 1.6) - n * 1.5 + Vector((0, 0, z + rr.uniform(-1.0, 1.0)))
        q = b + d * rr.uniform(-0.6, 1.6) - n * 1.5 + Vector((0, 0, z + rr.uniform(-1.0, 1.0)))
        limb('drewno' if (k + seed) % 2 else 'kora', p, q, 0.95, 0.7, 5)
        limb('sloj', p - d * 0.12, p + d * 0.1, 0.8, 0.8, 5)
        m = M[k % 2] + d * (-1 if k % 2 == 0 else 1) * (0.4, 1.1, 2.4)[k]
        c = p.lerp(q, (m - a).dot(d) / (b - a).length)
        limb('sloj', c + n * 0.75 + Vector((0, 0, -0.8)), c + n * 0.75 + Vector((0, 0, 0.8)), 1.95, 1.95, 5)
    limb('snieg', p + Vector((0, 0, 0.75)) + d * 2, q + Vector((0, 0, 0.6)) - d * 2, 0.55, 0.45, 5)


def straw(x, y, r, seed, h=0.55):
    """Trodden straw: a low ragged heap with stalks sticking out."""
    rr = random.Random(seed)
    q = []
    for k in range(9):
        t = 2 * math.pi * k / 9
        e = r * (rr.uniform(0.85, 1.2) if k % 2 else rr.uniform(0.5, 0.75))
        q.append((x + e * math.cos(t), y + e * 0.8 * math.sin(t), 0.12))
    top = [(x + (u - x) * 0.6, y + (v - y) * 0.6, h * rr.uniform(0.7, 1.2)) for u, v, _ in q]
    strip('sloj', q, top)
    poly('sloj', top)
    for k in range(3):
        t = rr.uniform(0, 6.28)
        p = Vector((x + r * 0.6 * math.cos(t), y + r * 0.5 * math.sin(t), h * 0.6))
        limb('sloj', p, p + Vector((2.4 * math.cos(t), 2.4 * math.sin(t), 0.7)), 0.22, 0.0, 3)


def pen():
    """The mammoths' pen: boulders leaning every way, trunks lashed to tusks between them, a hurdle of a gate standing open,
    hay, a trough, trodden straw and snow."""
    group('zagroda')
    rz = lambda k: math.atan2(PENA * math.cos(2 * math.pi * k / 17), -PENB * math.sin(2 * math.pi * k / 17))
    for i, k in enumerate((2.0, 3.1, 5.0, 7.0, 8.1, 10.0, 12.0, 13.1, 15.0)):
        x, y = pen_at(k)
        pen_stone(x, y, (11.0, 9.0, 12.0, 10.0, 11.5, 12.5, 10.0, 9.0, 11.0)[i], (6.6, 5.6, 7.0, 6.0, 6.6, 7.4, 6.2, 5.4, 6.6)[i], (13.5, 9.0, 16.0, 11.0, 15.0, 12.0, 16.5, 9.5, 13.0)[i], rz(k), 930 + i,
                  ((0.14, -0.10, 0.16, -0.12, 0.10, -0.16, 0.14, 0.12, -0.12)[i], (0.10, -0.14, 0.06, 0.13, -0.08, 0.10, -0.12, 0.14, -0.10)[i]))
    for i, (k, j) in enumerate(((3.45, 4.5), (5.5, 6.55), (8.55, 9.45), (10.55, 11.5), (13.45, 14.5))):
        pen_rail(pen_at(k), pen_at(j), 945 + i)
    for s in (-1, 1):                   # the way in: v02's two pairs of tusks, now wedged with stones and lashed
        for e in (0, 1):
            x, y = PENX + PENA - 3.0 + e * 5, PENY + s * (14.5 - e * 1.4)
            tusk([(x, y, -1), (x + 0.6, y + s * 1.8, 6), (x + 0.6, y + s * 1.0, 13), (x, y - s * 2.6, 19), (x - 0.4, y - s * 7.4, 22.5)], 1.7)
            rock(('kam', 'kam2')[e], (x + 0.4, y + s * 2.0, 0.6), (2.6, 2.2, 2.2), 960 + e + s, 9, flat=0.3)
    # the gate: a hurdle of trunks swung out on its post
    a, d = Vector((-56.6, -72.0, 0)), Vector((0.46, -0.89, 0)).normalized()
    limb('kora', a + Vector((0, 0, -1.5)), a + Vector((0.4, -0.3, 17.0)), 1.5, 1.25, 7)
    with place((a.x + 0.4, a.y - 0.3, 0)):
        octo('metal', 1.4, 2.5, 16.4, 19.0, 6)
        octo('zar', 2.1, 1.7, 18.9, 19.5, 6)
        fire((0, 0, 19.2), 2.1, 8.0, 966, 5)
    LIGHTS.append(((a.x + 2.0, a.y + 1.0, 24.0), 7000, FIRE))
    n = Vector((-d.y, d.x, 0))
    for k, (z, L) in enumerate(((2.6, 13.4), (6.2, 14.4), (9.6, 13.0), (13.0, 14.0))):
        limb('drewno' if k % 2 else 'kora', a + d * -1.2 + Vector((0, 0, z + 0.4)) + n * 1.7, a + d * L + Vector((0, 0, z - 0.5)) + n * 1.7, 0.85, 0.7, 6)
        if k in (0, 2, 3):
            limb('sloj', a + Vector((0, 0, z - 0.6)) + n * 0.6, a + Vector((0, 0, z + 0.9)) + n * 0.6, 2.3, 2.3, 7)
    for u, v in ((3.4, 4.2), (8.4, 7.8), (12.4, 12.0)):
        limb('drewno', a + d * u + Vector((0, 0, 1.4)) + n * 2.9, a + d * v + Vector((0, 0, 14.6)) + n * 2.9, 0.75, 0.6, 5)
    limb('kora', a + d * 1.4 + Vector((0, 0, 2.0)) + n * 3.6, a + d * 12.0 + Vector((0, 0, 12.6)) + n * 3.6, 0.7, 0.6, 5)
    # hay, a trough, trodden straw
    for k, (x, y, r, h) in enumerate(((-96, -72, 8, 8), (-90, -76, 6, 5))):
        blob('sloj', (x, y, h * 0.2), (r, r * 0.9, h), 950 + k, 16)
        blob('snieg', (x - 1, y - 1, h * 0.8), (r * 0.6, r * 0.5, h * 0.42), 955 + k, 10)
    slab('kora', -104, -98, -58, -38, 0, 4.4)
    slab('lod2', -103.2, -98.8, -57.2, -38.8, 4.0, 4.7)
    for k, (x, y, r) in enumerate(((-84, -67, 6.5), (-93, -53, 5.6), (-77, -61, 4.6), (-79, -41, 5.4), (-93, -38, 4.0), (-68, -47, 4.2), (-57, -61, 3.2), (-70, -63, 3.6))):
        straw(x, y, r, 970 + k)


# ---------------------------------------------------------------- the lower court's edges
def trodden(pts, w, z, seed, m='slad'):
    """A strip of trodden snow with ragged sides."""
    rr = random.Random(seed)
    P = [Vector((*p, 0)) for p in pts]
    R = []
    for i, p in enumerate(P):
        d = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()
        n = Vector((-d.y, d.x, 0))
        e = 0.45 if i in (0, len(P) - 1) else 1.0
        R.append([(p + n * s * w / 2 * e * rr.uniform(0.75, 1.2)).to_tuple()[:2] + (z,) for s in (1, -1)])
    for (a, b), (c, d) in zip(R, R[1:]):
        poly(m, [b, d, c, a])


def broken_shield(x, y, rz, r, seed):
    """A giant's round shield split across, both halves fallen in the snow."""
    rr = random.Random(seed)
    jag = [rr.uniform(-0.9, 0.9) for _ in range(5)]
    for h, (px, py, pz, tilt, turn) in ((1, (0, 0.6, 1.2, -0.38, 0.0)), (-1, (0.8, -2.4, 0.6, -1.36, 0.22))):
        with place((x, y, 0), rz=rz):
            with place((px, py, pz), rx=tilt, rz=turn):
                for i in range(5):
                    u0, u1 = (-0.92 + 0.37 * i) * r, (-0.92 + 0.37 * (i + 1)) * r - 0.18
                    e = [math.sqrt(max(0.05, 0.88 - (u / r) ** 2)) * r for u in (u0, u1)]
                    j = jag[i], jag[i] + rr.uniform(-0.8, 0.8)
                    if min(e) < 1.6:
                        continue
                    hull('drewno' if i % 2 else 'kora', [(u, b, v) for u, q, g in zip((u0, u1), e, j) for v in (h * 0.35 + g, h * q) for b in (-0.7, 0.3)])
                A = [math.pi * k / 6 * h for k in range(7)]
                for p, q in zip(A, A[1:]):
                    limb('metal', (r * math.cos(p), 0, r * math.sin(p)), (r * math.cos(q), 0, r * math.sin(q)), 0.75, 0.75, 5)
                if h > 0:
                    hull('metal', [(0.3 * r * math.cos(a), -0.6, 0.5 + 0.3 * r * math.sin(a)) for a in [k * 1.047 for k in range(6)]] + [(0.1 * r * math.cos(a), -2.0, 0.5 + 0.1 * r * math.sin(a)) for a in [k * 1.571 for k in range(4)]])
    with place((x, y, 0), rz=rz):
        for k, (u, v, a, b, c) in enumerate(((-6.5, 1.8, 4.2, 3.0, 2.4), (5.6, 2.6, 4.6, 3.2, 2.8), (-1.0, 5.4, 6.0, 2.6, 3.0), (3.6, -7.6, 3.6, 2.4, 1.2))):
            rock('snieg', (u, v, -0.1), (a, b, c), seed + k, 11, flat=0.1)


def sledge(x, y, rz):
    """The giants' sledge on two tusks, half a load of logs on it, its rope dropped."""
    with place((x, y, 0), rz=rz):
        for s in (-1, 1):
            tusk([(-8.0, s * 3.4, 0.9), (0, s * 3.6, 0.6), (5.6, s * 3.6, 0.9), (9.2, s * 3.3, 3.0), (10.8, s * 2.8, 6.2), (10.4, s * 2.4, 8.6)], 1.0)
            for u in (-6.0, 0.0, 5.0):
                limb('kora', (u, s * 3.5, 0.8), (u, s * 3.2, 3.6), 0.6, 0.55, 5)
        for k in range(5):
            u = -7.4 + 2.9 * k
            slab('drewno' if k % 2 else 'kora', u, u + 2.5, -4.6 - k % 2 * 0.4, 4.7, 3.4, 4.3, 0.15)
        for k, (v, z, r, L) in enumerate(((-2.6, 5.6, 1.35, 6.6), (0.2, 5.7, 1.45, 7.6), (2.8, 5.5, 1.25, 6.0), (-1.1, 8.0, 1.3, 6.8))):
            limb('kora' if k % 2 else 'drewno', (-L, v, z), (L * 0.75, v + 0.3, z), r, r * 0.88, 7)
            limb('sloj', (L * 0.75, v + 0.3, z), (L * 0.75 + 0.15, v + 0.3, z), r * 0.72, r * 0.72, 7)
        hull('snieg', [(u, v, z) for u, v, z in ((-6.4, -3.4, 7.0), (3.6, -3.2, 7.0), (-6.4, 3.4, 6.7), (3.4, 3.4, 6.7), (-5.0, -0.8, 9.8), (2.0, -1.0, 9.7), (-4.0, 2.4, 7.9))])
        for u in (-4.2, 2.0):
            hull('sloj', [(u + e, v, z) for e in (-0.3, 0.3) for v, z in ((-4.7, 4.2), (4.6, 4.2), (4.3, 7.2), (-4.1, 7.4), (-1.2, 10.1), (0.2, 10.0))])
        P = [(9.6, 0, 1.0), (12.2, 2.4, 0.35), (10.6, 6.0, 0.35), (6.4, 7.4, 0.35)]
        for p, q in zip(P, P[1:]):
            limb('sloj', p, q, 0.38, 0.38, 4)
        for s in (-1, 1):
            rock('snieg', (-3 * s, s * 5.4, 0), (5.5, 2.0, 1.4), 1830 + s, 10, flat=0.1)


def bone_pile(x, y, rz):
    """What the hold has eaten in a hundred winters: old clean bones half under the snow, a great skull on top."""
    with place((x, y, 0), rz=rz):
        rock('snieg', (0, 0, -0.4), (10.0, 7.4, 3.4), 1840, 15, flat=0.05)
        with place((-0.6, -2.0, 4.0), rz=0.25, rx=-0.35):
            ram_skull(3.4, 0.9)
        for k, (p, q, r) in enumerate((((-8.0, -4.6, 0.7), (-1.0, -6.4, 1.6), 0.9), ((3.0, -6.0, 0.8), (9.0, -2.4, 1.4), 0.85), ((-7.4, -0.6, 2.4), (-3.4, 3.4, 4.0), 0.8), ((3.4, -1.0, 3.0), (7.4, 3.4, 2.0), 0.95), ((1.0, -7.4, 0.6), (5.4, -8.8, 0.6), 0.6))):
            bone(p, q, r)
        curve_bone([(-1.0, 4.4, 6.9), (3.4, 4.6, 7.4), (7.4, 4.6, 6.6), (11.4, 4.4, 4.0), (14.6, 4.0, 1.0)], 0.95, 0.5)     # a rib cage on its side
        for k in range(4):
            u = 0.4 + 2.7 * k
            for e in (-1, 1):
                h = 7.0 - 0.8 * k
                curve_bone([(u, 4.6 + e * 0.6, h), (u + 0.5, 4.6 + e * (3.6 - 0.3 * k), h * 0.86), (u + 0.6, 4.6 + e * (4.6 - 0.4 * k), h * 0.42), (u + 0.2, 4.6 + e * (3.6 - 0.3 * k), 0.0)], 0.55, 0.3)


def fallen_block(x, y, rz, seed, k=1.0):
    """A stone of the wall that came down: on its corner in the snow it threw up, its broken pieces by it."""
    rr = random.Random(seed)
    with place((x, y, 0), rz=rz):
        with scaled(k):
            with place((0, 0, 2.4), rx=0.34, ry=0.22):
                hull('kam2', [(sx * 6.4 * rr.uniform(0.88, 1.05), sy * 3.8 * rr.uniform(0.86, 1.06), sz * 3.6 * rr.uniform(0.86, 1.06)) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)] + [(-6.9, 0, 0), (6.8, 0.4, 0.3), (0, -4.6, 0.2)])
                hull('snieg', [(sx * 5.6, sy * 3.2, 3.2) for sx in (-1, 1) for sy in (-1, 1)] + [(-3.0, -0.6, 4.9), (2.4, 0.8, 4.7)])
            for i, (u, v, r, m) in enumerate(((8.8, -3.0, 2.3, 'kam'), (7.0, 4.4, 1.7, 'kam3'), (-8.4, -3.4, 1.8, 'kam'), (11.6, 0.6, 1.2, 'kam2'))):
                rock(m, (u, v, 0.5), (r * 1.25, r, r), seed + i, 9, flat=0.4)
            for i, (u, v, a, b, c) in enumerate(((-3.6, -5.2, 5.6, 2.4, 2.0), (4.0, -5.4, 4.4, 2.2, 1.6), (0.6, 5.4, 7.0, 2.6, 2.6))):
                rock('snieg', (u, v, -0.1), (a, b, c), seed + 5 + i, 11, flat=0.1)


SHIELD, SLEDGE, BONES, BLOCKS = (-65.0, -91.0, 1.15), (-50.0, -30.0, 3.22), (80.0, -92.0, 0.5), ((62.5, -99.0, 0.5, 1850, 1.0), (-84.0, -94.0, -0.4, 1860, 0.85))


HAY = (-49.8, -69.8, 4.9, 6.2)          # x, y, radius, height
TROUGH = (-80.0, -36.5, 0.22)
PEN_FIRE = 2.0                          # the boulder of the pen that bears an iron pan
# snow blown against the walls' feet: (x, y) on the wall's inner face, the way it faces, half width, how far out, height
DRIFTS = ((-113.0, -72.0, 0.113, 9.0, 8.0, 4.6), (-116.0, -42.0, 0.113, 8.0, 6.5, 3.6), (-77.0, -103.6, 1.307, 8.5, 8.0, 4.2), (-90.5, -2.0, -math.pi / 2, 6.5, 6.0, 3.4), (-45.6, -111.4, 1.307, 5.5, 6.0, 3.0))


def bank(x, y, face_, hw, out, h, seed):
    """A drift against a wall: high at the stone, two crests, running out to nothing over the court."""
    rr = random.Random(seed)
    with place((x, y, 0), rz=face_ + math.pi / 2):
        for u0, u1, k in ((-hw, hw * 0.35, 1.0), (-hw * 0.2, hw, 0.72)):
            m = u0 + (u1 - u0) * rr.uniform(0.4, 0.6)
            q = (u1 - u0) / 2
            hull('snieg', [(u0, 1.5, -0.3), (u1, 1.5, -0.3), (u0 + q * 0.3, 1.5, h * k * 0.55), (m, 1.5, h * k), (u1 - q * 0.3, 1.5, h * k * 0.6),
                           (u0 + q * 0.2, -out * 0.55 * k, -0.3), (m - q * 0.3, -out * k, -0.3), (m + q * 0.45, -out * 0.9 * k, -0.3), (u1 - q * 0.1, -out * 0.4 * k, -0.3), (m + q * 0.1, -out * 0.42 * k, h * k * 0.6)])


def steps_in_snow(pts, stride, size, z, m='slad', gap=2.2):
    """A trail of a giant's boots: broad at the toes, left and right by turns."""
    P = [Vector((*p, 0)) for p in pts]
    n, left = 0, stride * 0.5
    for a, b in zip(P, P[1:]):
        d = (b - a).normalized()
        w = Vector((-d.y, d.x, 0))
        while left < (b - a).length:
            c = a + d * left + w * (gap if n % 2 else -gap)
            poly(m, [tuple((c + d * u * size + w * v * size).to_tuple()[:2]) + (z,) for u, v in ((-1.9, -0.8), (-0.2, -0.75), (1.0, -1.15), (1.9, -0.6), (1.9, 0.6), (1.0, 1.1), (-0.2, 0.75), (-1.9, 0.8))])
            n, left = n + 1, left + stride
        left -= (b - a).length


def court_west():
    """The pen's side of the lower court lived in: a second fire, hay by the gate, a manger, drifts at the walls' feet, trails."""
    group('brzegi2')
    PART['brzegi2'] = 'b'
    # an iron pan on the pen's boulder by the way in
    x, y = pen_at(PEN_FIRE)
    with place((x, y, 0)):
        octo('metal', 1.7, 3.1, 12.4, 16.2, 6)
        octo('zar', 2.6, 2.1, 16.1, 16.8, 6)
        fire((0, 0, 16.4), 2.5, 9.0, 1960, 5)
    LIGHTS.append(((x + 4.0, y - 3.0, 22.0), 7000, FIRE))
    # the hay: a heap somebody has eaten into, snow on its shoulder, wisps round it
    x, y, r, h = HAY
    rr = random.Random(1964)
    for u, v, q, t, n in ((0, 0, 1.0, 1.0, 11), (3.0, 2.4, 0.6, 0.5, 8)):          # sheaves leaning together, their ends ragged
        for k in range(n):
            a0 = 2 * math.pi * k / n + rr.uniform(-0.12, 0.12)
            d, w = Vector((math.cos(a0), math.sin(a0), 0)), Vector((-math.sin(a0), math.cos(a0), 0)) * r * q * 3.6 / n
            c = Vector((x + u, y + v, 0))
            f, g = r * q * rr.uniform(0.86, 1.14), h * t * rr.uniform(0.86, 1.08)
            hull(('sloj', 'sloj', 'kosc')[(k * 2 + n) % 3] if k % 4 == 1 else 'sloj', [c + d * f - w + Vector((0, 0, -0.2)), c + d * f * 1.12 + w * 0.7 + Vector((0, 0, -0.2)), c + d * f * 0.8 - w * 0.9 + Vector((0, 0, g * 0.5)), c + d * f * 0.72 + w * 0.8 + Vector((0, 0, g * 0.62)),
                          c + d * f * 0.12 - w * 0.3 + Vector((0, 0, g)), c + d * f * 0.1 + w * 0.3 + Vector((0, 0, g * 0.96)), c + Vector((0, 0, -0.2))])
    blob('snieg', (x - 0.9, y - 0.7, h * 0.84), (r * 0.5, r * 0.44, h * 0.26), 1963, 10)
    for k in range(6):
        a = 1.05 * k + 0.4
        p = Vector((x + r * 0.7 * math.cos(a), y + r * 0.7 * math.sin(a), h * (0.3 + 0.1 * (k % 3))))
        limb('sloj', p, p + Vector((3.0 * math.cos(a), 3.0 * math.sin(a), rr.uniform(-0.6, 1.4))), 0.3, 0.0, 3)
    # the manger: half a hollowed trunk on two stones, hay in it
    with place((TROUGH[0], TROUGH[1], 0), rz=TROUGH[2]):
        for u in (-5.0, 5.0):
            hull('kam2', [(u + a, b, z) for a in (-1.1, 1.1) for b, z in ((-2.7, -0.5), (2.7, -0.5), (-2.3, 2.0), (2.3, 2.0))])
        for s in (-1, 1):
            hull('kora', [(u, s * v, z) for u in (-8.2, 8.2) for v, z in ((0.0, 1.4), (0.0, 2.4), (1.9, 1.7), (3.0, 4.6), (2.3, 4.7))])
            hull('drewno', [(s * u, v, z) for u in (7.0, 7.9) for v, z in ((-1.7, 1.9), (1.7, 1.9), (-2.6, 4.4), (2.6, 4.4))])
        hull('sloj', [(u, v, z) for u, v, z in ((-6.9, -2.2, 3.7), (-6.9, 2.2, 3.7), (6.9, -2.2, 3.7), (6.9, 2.2, 3.7), (-4.2, 0.3, 5.7), (0.4, -0.5, 5.0), (4.4, 0.4, 5.9), (-6.6, 0, 2.6), (6.6, 0, 2.6))])
        for u, v in ((-3.6, -2.8), (1.4, 2.7), (4.8, -2.7)):
            limb('sloj', (u, v * 0.7, 4.4), (u + 0.5, v * 1.5, 3.0), 0.35, 0.0, 3)
    straw(HAY[0] + 5.4, HAY[1] + 6.0, 2.6, 1966, 0.4)
    for k, d in enumerate(DRIFTS):
        bank(*d, 1970 + k)
    # the sledge's two runners from the gate, a giant's way to the pen and one to the split shield
    for e in (-3.5, 3.5):
        trodden([(-39.0, -31.0 + e), (-32.0, -35.0 + e), (-25.0 + e * 0.5, -46.0 + e * 0.6), (-20.5 + e, -62.0), (-19.0 + e, -80.0), (-20.0 + e, -98.0), (-19.0 + e, -106.0)], 0.95, 0.28, 1980 + int(e > 0))
    steps_in_snow([(-30.0, -104.0), (-37.0, -88.0), (-40.0, -76.0), (-41.0, -62.0)], 7.4, 1.35, 0.29)
    steps_in_snow([(-33.0, -100.0), (-50.0, -95.0), (-57.0, -84.0)], 7.4, 1.35, 0.29)
    steps_in_snow([(-43.0, -51.0), (-40.0, -42.0), (-41.0, -22.0)], 7.0, 1.2, 0.29)


def court_edges():
    """Things of giants along the lower court's edges: nothing within 45 of the plaza's middle."""
    group('brzegi')
    PART['brzegi'] = 'b'
    broken_shield(*SHIELD, 7.6, 1820)
    sledge(*SLEDGE)
    bone_pile(*BONES)
    for b in BLOCKS:
        fallen_block(*b)
    trodden([(-40.5, -61.0), (-46.0, -58.4), (-52.0, -56.6), (-58.0, -54.6), (-65.0, -53.0), (-72.0, -53.6), (-80.0, -51.0), (-88.0, -52.4)], 9.5, 0.28, 1870)
    trodden([(-72.0, -57.8), (-79.0, -62.0), (-86.0, -63.0)], 6.5, 0.31, 1871)
    for k in range(7):                  # broad round prints: a mammoth's, going in
        x, y = -43.0 - 5.4 * k, -59.6 + 1.0 * k + (2.0 if k % 2 else -1.4)
        poly('plyta2', [(x + 1.5 * math.cos(j * 0.898), y + 1.3 * math.sin(j * 0.898), 0.37) for j in range(7)])


def ice_foot(x0, x1, y0, y1, z, seed, n, big=1.0):
    """The frozen foot of the falls: water that froze as it ran, in lumps over one another, snow blown against its edge."""
    rr = random.Random(seed)
    for i in range(n):
        t = (i + rr.uniform(0.2, 0.8)) / n
        a, b = rr.uniform(2.4, 5.0) * big, rr.uniform(1.8, 3.4) * big
        f = rr.random()
        rock(('lod', 'lod2', 'lod', 'lod2', 'lod3')[i % 5], (x0 + (x1 - x0) * t, y1 + (y0 - y1) * f, z + 0.2), (a, b, (4.6 - 3.0 * f) * big * rr.uniform(0.7, 1.15)), seed + i, 11, flat=0.15)
    for i in range(6):                  # stumps where it dripped
        t = (i + rr.uniform(0.1, 0.9)) / 6
        x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * rr.uniform(0.3, 0.8)
        limb('lod' if i % 2 else 'lod2', (x, y, z - 0.5), (x + rr.uniform(-0.4, 0.4), y + 0.3, z + rr.uniform(3.0, 6.0) * big), rr.uniform(0.9, 1.5) * big, 0.15, 6)
    for i in range(7):                  # the snow's edge
        t = i / 6
        rock('snieg', (x0 + (x1 - x0) * t, y0 - 0.8 + 2.4 * (2 * t - 1) ** 2, z - 0.1), (rr.uniform(3.0, 5.0), rr.uniform(1.4, 2.4), rr.uniform(0.9, 1.7)), seed + 30 + i, 11, flat=0.1)


_glacier = glacier


def glacier():
    _glacier()
    group('stopy_lodu')
    PART['stopy_lodu'] = 'b'
    ice_foot(-67.0, -38.5, -19.0, -10.5, 0.0, 1880, 14)
    ice_foot(-57.0, -24.0, 40.5, 46.5, UP + 0.4, 1930, 11, 0.85)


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
            tube('kosc', pts, [q * k ** 0.5 for q in R[:len(pts)]], 6)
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


def shell(m, U, L):
    """A sheet with thickness: the grid U of points on top, L under it, closed round the rim."""
    b = bmesh.new()
    n, k = len(U), len(U[0])
    A, B = ([[b.verts.new(p) for p in row] for row in g] for g in (U, L))
    for i in range(n - 1):
        for j in range(k - 1):
            b.faces.new((A[i][j], A[i][j + 1], A[i + 1][j + 1], A[i + 1][j]))
            b.faces.new((B[i][j], B[i + 1][j], B[i + 1][j + 1], B[i][j + 1]))
    rim = [(0, j) for j in range(k)] + [(i, k - 1) for i in range(1, n)] + [(n - 1, j) for j in range(k - 2, -1, -1)] + [(i, 0) for i in range(n - 2, 0, -1)]
    for (i, j), (u, v) in zip(rim, rim[1:] + rim[:1]):
        b.faces.new((A[i][j], B[i][j], B[u][v], A[u][v]))
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    merge(b, m)


def hide(cols, rows, m='futro', th=0.6, seed=1, hem=None):
    """A hide lying on what is under it: `cols` across (a point and the way out of the surface there), `rows` = how far along
    -Y and how far down; its fur in low waves, its rim thin."""
    rr = random.Random(seed)
    U, L = [], []
    for i, (dy, dz) in enumerate(rows):
        u, l = [], []
        for j, (p, n) in enumerate(cols):
            rim = i in (0, len(rows) - 1) or j in (0, len(cols) - 1)
            q = Vector(p) + Vector((0, dy, dz * (hem[j] if hem and dz < -0.5 else 1))) + Vector((rr.uniform(-0.25, 0.25), rr.uniform(-0.4, 0.4) if rim else 0, 0))
            n = (Vector(n) + (Vector((0, -1.2, -0.4)) if dz < -0.5 else Vector((0, 0, 0)))).normalized()
            l.append(q - n * 0.25)
            u.append(q + n * ((0.16 if rim else th) + rr.uniform(-0.12, 0.16)))
        U.append(u)
        L.append(l)
    shell(m, U, L)
    return U


def pelt():
    """The hide of a great beast thrown over the seat and the arm by it: flat on the block, a hand's breadth hanging over its
    front edge, up the arm's inner side, across it and down outside; long hair at the hems. No head, no legs, no claws."""
    rr = random.Random(1740)

    def lock(p, d, n, ln, w, m):        # a lock of hair: broad at its root, bent, lying on the hide
        s_ = d.cross(n).normalized() * w
        hull(m, [p + s_, p - s_, p + n * 0.42, p + d * ln * 0.55 + s_ * 0.7 + n * 0.25, p + d * ln * 0.55 - s_ * 0.6 + n * 0.2, p + d * ln + s_ * 0.3])
    up_ = (0, 0, 1)
    U = hide([((x, 0, 11.05), up_) for x in (-6.8, -4.2, -1.4, 1.4, 4.2, 6.75)], ((0.2, 0.12), (-3.0, 0.0), (-5.9, -0.2), (-6.55, -1.4), (-6.75, -3.0)), seed=1741, hem=(1.1, 1.5, 1.2, 1.45, 1.05, 1.3), th=0.34)
    A = hide([((-5.6, 0, 11.5), up_), ((-6.7, 0, 12.0), (0.8, 0, 0.6)), ((-6.85, 0, 14.6), (1, 0, 0)), ((-7.3, 0, 15.9), (0.6, 0, 0.8)), ((-9.0, 0, 15.8), up_),
              ((-10.7, 0, 15.3), (-0.7, 0, 0.7)), ((-11.2, 0, 12.8), (-1, 0, 0.1)), ((-11.5, 0, 10.2), (-1, 0, 0.1))], ((-1.7, 0.1), (-3.8, 0.0), (-7.2, 0.0), (-7.75, -1.9)), seed=1743, hem=(0.6, 0.9, 1.1, 0.9, 1.3, 1.0, 0.8, 0.7), th=0.34)
    dn, fr = Vector((0, -0.1, -1)).normalized(), Vector((0, -1, 0))
    for j in range(8):                  # the hem over the seat's front: broad soft locks all combed one way
        t = j / 7 * 5
        k = min(4, int(t))
        p = U[4][k].lerp(U[4][k + 1], t - k)
        lock(p + Vector((0, 0.05, 0.75)), (dn + Vector((rr.uniform(-0.3, 0.3), 0, 0))).normalized(), fr, rr.uniform(0.9, 1.6), rr.uniform(0.95, 1.3), 'futro')
    for j, k in enumerate((1, 2, 3, 4, 5, 6)):                # along the arm's front edge
        p = A[3][k].lerp(A[3][k + 1], 0.4)
        lock(p + Vector((0, 0.2, 0.15)), (dn + Vector((-0.35 + rr.uniform(-0.15, 0.15), 0, 0))).normalized(), fr, rr.uniform(1.2, 1.9), 0.85, 'futro')
    for j in range(4):                  # and down its outer side
        p = A[0][7].lerp(A[3][7], (j + 0.4) / 4)
        lock(p + Vector((0.05, 0, 0.5)), Vector((-0.06, rr.uniform(-0.2, 0.2), -1)).normalized(), Vector((-1, 0, 0)), rr.uniform(1.4, 2.6), 0.75, 'kora' if j == 2 else 'futro')


def ram_skull(s, horn=1.0):
    """An old clean skull of a great ram, looking to -Y."""
    hull('kosc', [(x * s, y * s, z * s) for x in (-0.58, 0.58) for y in (-0.30, 0.45) for z in (0.05, 0.85)] + [(0, 0.05 * s, 1.08 * s)])
    hull('kosc', [(x * s, y * s, z * s) for x, z in ((-0.46, 0.55), (0.46, 0.55), (-0.26, -0.95), (0.26, -0.95), (-0.34, 0.1), (0.34, 0.1)) for y in (-0.55, -0.05)])
    for sx in (-1, 1):
        hull('kam3', [(sx * a * s, y * s, b * s) for a, b in ((0.20, 0.38), (0.48, 0.46), (0.44, 0.70), (0.22, 0.60)) for y in (-0.60, -0.3)])
        curve_bone([(sx * u * s * horn, v * s, w * s) for u, v, w in ((0.45, 0.0, 0.80), (1.15, -0.10, 1.25), (1.85, -0.25, 0.95), (2.05, -0.40, 0.25), (1.65, -0.60, -0.25))], 0.30 * s, 0.07 * s)


def wall_torch(u, z, seed):
    """An iron basket on a bent arm: a torch for a giant's hand, high over a player's head."""
    hull('metal', [(u + x, y, z + q) for x in (-0.9, 0.9) for y in (0.4, -1.7) for q in (-4.4, -0.6)])
    limb('metal', (u, -1.4, z - 3.2), (u, -3.9, z - 0.4), 0.5, 0.6, 5)
    with place((u, -3.9, 0)):
        octo('metal', 1.1, 2.0, z - 0.6, z + 1.6, 6)
        octo('zar', 1.7, 1.4, z + 1.5, z + 2.0, 6)
        fire((0, 0, z + 1.7), 1.7, 6.6, seed, 5)


REL = -25.5                             # the carving's middle along the ramp's wall


def ramp_wall():
    """What the champion looks at from the seat, and what is seen first on the way in: the king's likeness carved on a great
    slab let into the ramp's wall, two torches by it, a ram's skull on the wall by the way in."""
    group('plyta_krola')
    PART['plyta_krola'] = 'b'
    with place((52.0, REL, 0), rz=math.pi / 2):
        hull('kam3', [(x, y, z) for x, z in ((-8.3, 0.8), (8.2, 1.2), (8.5, 12.0), (6.2, 14.4), (-3.0, 14.7), (-8.0, 13.6)) for y in (0.4, -1.5)] +
             [(x * 0.95, -1.8, 7.6 + (z - 7.6) * 0.95) for x, z in ((-8.3, 0.8), (8.2, 1.2), (8.5, 12.0), (6.2, 14.4), (-3.0, 14.7), (-8.0, 13.6))])
        # the king's face as one carving in shallow steps, each stone grown out of the one behind it, as on the gate's head
        def step(m, pts, y0, y1, q=0.86):
            cx, cz = sum(x for x, _ in pts) / len(pts), sum(z for _, z in pts) / len(pts)
            hull(m, [(x, y0, z) for x, z in pts] + [(cx + (x - cx) * q, y1, cz + (z - cz) * q) for x, z in pts])
        step('kam2', [(s * x, z) for s in (-1, 1) for x, z in ((3.9, 12.0), (4.5, 9.6), (4.2, 6.6), (3.2, 4.0))], -1.5, -2.6, 0.95)          # the head
        for s in (-1, 1):
            step('plyta', [(s * x, z) for x, z in ((1.0, 7.2), (3.6, 7.7), (4.4, 7.0), (4.0, 5.0), (2.2, 4.6), (0.8, 5.4))], -2.3, -3.3, 0.74)   # a cheek
            step('zimny', [(s * x, z) for x, z in ((1.0, 7.5), (1.2, 8.6), (3.5, 9.4), (3.3, 8.0))], -2.3, -2.85, 0.9)                          # an eye, deep under
            hull('plyta', [(s * x, y, z) for x, y, z in ((-0.2, -2.3, 8.3), (-0.2, -2.3, 10.4), (4.7, -2.0, 9.3), (4.6, -2.0, 11.2), (1.4, -2.3, 8.3),
                                                         (-0.2, -4.0, 8.7), (-0.2, -3.5, 10.0), (4.2, -3.3, 9.6), (4.0, -2.9, 10.8), (1.5, -4.0, 8.7))])   # the brow
            tube('kosc', [(s * 4.0, -2.1, 10.6), (s * 5.5, -2.5, 10.2), (s * 6.8, -2.6, 11.0), (s * 7.4, -2.4, 12.4), (s * 7.1, -2.2, 13.9)], [1.15, 1.05, 0.85, 0.5, 0.0], 6)
            limb('metal', (s * 4.5, -2.2, 10.5), (s * 5.2, -2.4, 10.3), 1.35, 1.3, 6)
        hull('plyta2', [(sx * x, y, z) for sx in (-1, 1) for x, y, z in ((0.6, -2.3, 9.6), (0.5, -3.9, 9.3), (1.4, -2.3, 5.6), (1.2, -3.7, 5.7), (0.5, -4.7, 6.0))])     # the nose
        # the beard: seven locks of ice side by side, one edge between two, under a moustache in two halves
        X = (-4.5, -3.4, -2.2, -0.8, 0.8, 2.2, 3.4, 4.5)
        for k, (a, b) in enumerate(zip(X, X[1:])):
            zb, xm = (2.6, 1.5, 1.0, 0.5, 0.8, 1.7, 2.4)[k], (a + b) / 2
            hull(('lod2', 'lod')[k % 2], [(x, y, z) for x in (a, b) for y, z in ((-1.5, 6.0 - abs(xm) * 0.2), (-1.5, 3.2), (-2.6, 5.4), (-2.4, 3.2))] + [(xm, -3.6, 5.2), (xm, -3.3, 3.0), (xm * 0.92, -2.0, zb), (xm * 0.92, -1.6, zb)])
        for s in (-1, 1):
            step('lod', [(s * x, z) for x, z in ((-0.1, 5.9), (1.4, 5.7), (3.0, 5.0), (3.7, 3.9), (1.7, 4.5), (-0.1, 5.0))], -2.9, -4.0, 0.8)
        # the crown: a band round the brow, its teeth of ice foot to foot
        step('metal', [(-4.4, 11.4), (4.4, 11.4), (4.2, 12.7), (-4.2, 12.7)], -1.6, -3.2, 0.97)
        for k in range(5):
            x, h = -3.3 + 1.65 * k, (13.9, 14.5, 15.4, 14.6, 13.8)[k]
            hull('lod2' if k % 2 else 'lod', [(x + u, y, 12.5) for u in (-0.8, 0.8) for y in (-1.6, -2.7)] + [(x, -1.9, h)])
        cap(-7.4, 5.8, -1.7, 0.2, 14.2, 0.9, 0.1)
        drift_wedge(-9.5, -1.0, -0.6, -4.4, 0.15, 1.7, 1771)
        for k, u in enumerate((-10.0, 9.4)):
            wall_torch(u, 11.2 + 1.2 * k, 1772 + k)
        with place((-18.4, -3.2, 6.6), rz=-0.6, rx=0.12):         # (turned to those who come in)
            ram_skull(2.7)
        hull('metal', [(-18.2 + x, y, z) for x in (-0.6, 0.6) for y in (0.2, -1.8) for z in (6.4, 8.0)])
    LIGHTS.append(((57.5, REL - 10, 15.0), 2600, FIRE))
    LIGHTS.append(((57.5, REL + 9.4, 16.0), 2600, FIRE))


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
        pelt()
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
    with place((HEARTH, 1.0, 0)):
        # a sooty back of raw blocks, a floor of ash, the jambs and the hood standing five studs out before it
        hull('kam3', [(sx * a, y, z) for sx in (-1, 1) for a, y, z in ((9, -1.6, -1), (9, 1, -1), (8, -1.6, 14), (8, 1, 14))])
        face(7.8, 7.2, -1.5, -1.5, 0.4, 13.0, 3, 5.0, 1760, p=0.7, ms=('kam3', 'kam3', 'kam'), snow=0.0)
        hull('kam3', [(sx * a, y, z) for sx in (-1, 1) for a, y, z in ((8.2, -7.0, -1), (8.2, -1, -1), (7.8, -6.6, 0.7), (7.8, -1, 0.7))])
        for k in range(9):              # the bed of embers: lumps, some gone dark
            rock(('zar', 'kam3', 'zar', 'ogien', 'zar', 'kam3', 'zar', 'ogien', 'zar')[k], (-5.4 + 1.35 * k, -3.6 - (k * 7 % 3) * 0.7, 0.8), (1.5, 1.2, 0.9 + 0.2 * (k % 3)), 1762 + k, 8, flat=0.3)
        for p, q, r in (((-7.0, -4.9, 1.3), (1.6, -3.6, 2.3), 0.95), ((6.8, -5.0, 1.2), (-1.4, -3.2, 3.0), 0.9), ((-3.8, -6.0, 1.2), (4.4, -5.4, 1.5), 1.0), ((-4.6, -2.6, 1.6), (1.2, -3.8, 4.4), 0.8)):
            limb('kora', p, q, r, r * 0.86, 6)
            d = (Vector(q) - Vector(p)).normalized()
            limb('zar', Vector(q) - d * 0.05, Vector(q) + d * 0.18, r * 0.7, r * 0.6, 6)
        for k, (x, y, h, r) in enumerate(((-4.6, -3.0, 5.6, 1.3), (-2.2, -2.9, 8.6, 1.5), (0.6, -3.0, 10.4, 1.6), (3.0, -2.9, 7.6, 1.4), (5.0, -3.1, 4.8, 1.1), (-1.0, -4.6, 5.0, 1.0), (2.2, -4.5, 4.2, 0.9))):
            t = (-0.5, 0.4, -0.3, 0.5, -0.4, 0.3, -0.2)[k]
            hull('ogien2' if k > 4 else 'ogien', [(x + r * math.cos(j * 1.257), y + r * 0.6 * math.sin(j * 1.257), 1.4 + h * 0.24) for j in range(5)] + [(x, y, 0.9), (x + t, y, 1.2 + h * 0.62), (x + t * 2.6, y - 0.1, 1.2 + h)])
        for sx in (-1, 1):
            hull('kam2' if sx > 0 else 'kam', [(sx * a, y, z) for a, y, z in ((7.6, -6.6, -1), (12.8, -6.2, -1), (7.6, 1, -1), (12.8, 1, -1), (7.8, -6.3, 6.2), (12.4, -5.9, 6.4), (7.8, 1, 6.2), (12.4, 1, 6.4))])
            hull('kam' if sx > 0 else 'kam2', [(sx * a, y, z) for a, y, z in ((7.2, -6.2, 6.4), (12.0, -5.9, 6.6), (7.2, 1, 6.4), (12.0, 1, 6.6), (7.0, -5.8, 12.6), (11.4, -5.6, 12.6), (7.0, 1, 12.6), (11.4, 1, 12.6))])
        hull('kam', [(x, y, z) for x, z in ((-13.4, 12.7), (13.0, 12.6), (12.4, 17.4), (-12.6, 18.2)) for y in (-6.8, 1)])
        cap(-12.2, 12.0, -6.6, -2.2, 17.8, 1.3, 0.1)
        hull('kam3', [(sx * a, y, z) for sx in (-1, 1) for a, y, z in ((8.4, -5.4, 17), (8.4, 1, 17), (5.6, -4.2, UP + 3.4), (5.6, -0.8, UP + 3.4))])
        cap(-5.6, 5.6, -4.2, -0.8, UP + 3.4, 1.2, 0.2)
        LIGHTS.append(((HEARTH, -3.4, 5.0), 700, FIRE))
    LIGHTS.append(((HEARTH, -12.0, 8.0), 4500, FIRE))
    group('tarcze')
    PART['tarcze'] = 'b'
    shield(-7.6, 8.2, 8.0, 54.4, 1)
    ramp_wall()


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
    # where it lies: the terrace's edge broken under its weight, the cracks, the snow pushed off to both sides and down
    e = a.lerp(b, (-1.8 - a.y) / (b.y - a.y))
    for s, q in ((-1, 1.0), (1, 0.8)):
        hull('kam', [(e.x + s * u, y, z) for u, y, z in ((1.5, -2.7, 22.4), (4.6 * q, -2.5, 22.6), (1.4, -2.9, 24.3), (3.8 * q, -2.7, 24.7), (1.6, 0.6, 24.0), (4.4 * q, 0.8, 24.0), (1.9, 0.0, 25.4), (3.2 * q, -0.4, 25.5))])
        hull('snieg', [(e.x + s * u, y, z) for u, y, z in ((2.0, -1.6, 24.2), (6.6, -1.4, 24.0), (1.5, 4.0, 24.0), (6.4, 3.4, 24.0), (3.0, 0.4, 26.9), (4.8, 1.4, 26.2), (2.4, 2.6, 25.8))])
        x, z = e.x + s * 1.2, 23.9
        for u, w in ((1.5, -0.7), (2.2, -0.5), (2.6, 0.5)):               # a crack running off through the edge stone
            hull('kam3', [(x + p, y, z + r) for p, r in ((0, 0.2), (0, -0.2), (s * u, w + 0.16), (s * u, w - 0.16)) for y in (-1.5, -1.92)])
            x, z = x + s * u, z + w
    hull('kam3', [(e.x + u, y, z) for u in (-1.6, 1.6) for y in (-2.4, 0.5) for z in (22.2, 24.0)])
    for k, (u, y, r) in enumerate(((-3.4, -6.6, 1.7), (1.6, -5.6, 1.3), (4.4, -7.8, 1.0), (-0.6, -8.6, 0.9))):
        rock('kam2' if k % 2 else 'kam', (e.x + u, y, 0.4), (r * 1.3, r, r), 1805 + k, 8, flat=0.4)
    rock('snieg', (e.x + 2.6, -6.0, 0.2), (5.0, 3.0, 1.7), 1810, 10, flat=0.1)


_rune = rune


def rune(cx, y, z, k, s=1.0, m='runa'):
    """v01's zigzag at the foot of the throne's back looked like a letter: a giant's hand there, a pad and four finger tips."""
    if k % 4 != 2:
        return _rune(cx, y, z, k, s, m)
    hull(m, [(cx + x * s, y + d, z + q * s) for d in (0, 0.34) for x, q in ((-0.7, -0.9), (0.6, -0.95), (0.95, -0.1), (0.5, 0.3), (-0.55, 0.32), (-0.95, -0.15))])
    for x, q in ((-1.25, 0.55), (-0.45, 1.05), (0.45, 1.08), (1.25, 0.6)):
        cyl(m, (cx + x * s, y + 0.17, z + q * s), 0.32 * s, 0.34, 6, rot=(math.pi / 2, 0, 0))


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
    court_edges()
    court_west()


SHOTS = [
    ((-196.0, -374.0, 22.0), (-8.0, -30.0, 70.0), 30, 'PERSP'),      # (1) the approach
    ((6.0, -104.0, 9.0), (-1.0, 10.0, 40.0), 18, 'PERSP'),         # (2) the plaza: stair, ribs, hearth
    ((56.0, -30.0, 10.5), (100.0, -23.5, 14.0), 18, 'PERSP'),       # (3) the Elite's place: the champion's seat
    ((-70.0, -330.0, 400.0), (6.0, -8.0, 30.0), 33, 'PERSP'),     # (4) from above
    ((4.0, -232.0, 8.4), (0.0, -136.0, 58.0), 19, 'PERSP'),        # (5) the way in
    ((92.0, -34.0, 8.0), (52.0, -8.0, 9.0), 19, 'PERSP'),          # (6) the Elite's place back to the hearth and the ramp
    ((0.0, -80.0, 10.0), (-85.0, -20.0, 22.0), 20, 'PERSP'),       # (7) the pen, the great axe
    ((0.0, 8.0, UP + 10.0), (0.0, 100.0, UP + 26.0), 19, 'PERSP'),  # (8) the upper court, the throne hall
    ((-150.0, -300.0, 14.0), (-85.0, -110.0, 26.0), 40, 'PERSP'),   # (9) the wall near
    ((0.0, 0.0, 700.0), (0.0, 0.0, 0.0), 0, 'ORTHO'),              # (10) top-down (check only)
    ((54.0, -66.0, 9.0), (66.0, -18.0, 12.0), 19, 'PERSP'),        # (11) into the Elite's place from the plaza (check only)
    ((-90.0, -20.0, 30.0), (-72.5, -1.0, 23.0), 30, 'PERSP'),      # (12) the axe on the terrace's edge (check only)
    ((4.0, -84.0, 12.0), (74.0, -88.0, 5.0), 26, 'PERSP'),        # (13) the forge's side of the lower court (check only)
    ((20.0, -88.0, 14.0), (-62.0, -44.0, 5.0), 30, 'PERSP'),       # (14) the pen's gate, the path, the sledge (check only)
    ((-24.0, -58.0, 10.0), (-52.0, -14.0, 7.0), 24, 'PERSP'),      # (15) the falls' foot, the sledge (check only)
    ((-18.0, -84.0, 10.0), (-72.0, -93.0, 2.0), 26, 'PERSP'),      # (16) the split shield (check only)
]

_remap = remap
RAYS = [Vector((math.cos(2.4 * i) * math.sqrt(1 - z * z), math.sin(2.4 * i) * math.sqrt(1 - z * z), z)) for i, z in enumerate([-0.95 + 1.9 * k / 15 for k in range(16)])]


def buried(items):
    """Drop the faces of one group that lie wholly inside its other solids: from every point of them each ray meets a back."""
    from mathutils.bvhtree import BVHTree
    V, F = [], []
    for b in items.values():
        b.normal_update()
        for f in b.faces:
            v0 = len(V)
            V += [v.co.copy() for v in f.verts]
            F += [(v0, v0 + k, v0 + k + 1) for k in range(1, len(f.verts) - 1)]
    tree = BVHTree.FromPolygons(V, F)
    n = 0
    for b in items.values():
        out = []
        for f in b.faces:
            c, nr = f.calc_center_median(), f.normal
            P = [c] + [c.lerp(v.co, t) for v in f.verts for t in (0.5, 0.97)] + [c.lerp((f.verts[i - 1].co + v.co) / 2, 0.97) for i, v in enumerate(f.verts)]

            def shut(p):
                for d in RAYS:
                    if d.dot(nr) < 0.05:
                        continue
                    q, k, _, _ = tree.ray_cast(p, d)
                    if q is None or k.dot(d) <= 0:
                        return False
                return True
            if all(shut(p + nr * 0.02) for p in P):
                out.append(f)
        n += sum(len(f.verts) - 2 for f in out)
        bmesh.ops.delete(b, geom=out, context='FACES')
    for m in [m for m, b in items.items() if len(b.faces) == 0]:
        items.pop(m).free()
    return n


def remap():
    """Fewer materials, then away with the undersides nobody can see: under the court's ground, under the upper court's floor."""
    _remap()
    n = 0
    for g, items in BM.items():
        if g in ('gniazdo', 'ogien_cieply', 'ogien_zimny', 'sztandar', 'misa'):         # (set at a height)
            continue
        for b in items.values():
            b.normal_update()
            out = []
            for f in b.faces:
                if f.normal.z > -0.5:
                    continue
                zz = [v.co.z for v in f.verts]
                up = PART.get(g) == 'b' and min(v.co.y for v in f.verts) > 1.7 and max(abs(v.co.x) for v in f.verts) < 120
                if max(zz) < -0.03 or up and max(zz) < UP - 0.03 and min(zz) > UP - 5:
                    out.append(f)
            n += sum(len(f.verts) - 2 for f in out)
            bmesh.ops.delete(b, geom=out, context='FACES')
    print('UNDERSIDES', n, 'BURIED', sum(buried(items) for g, items in BM.items() if g != 'turnie'))


_cs = context_scene


def context_scene():
    real = globals()['giant']
    # (two of the giants of v02's pictures stood before the cameras)
    globals()['giant'] = lambda x, y, *a, **k: None if (x, y) in ((4, -176), (27, -56), (64, -52)) else real(x, y, *a, **k)
    _cs()
    globals()['giant'] = real
    giant(24, -176, 0, -0.3)
    figure(3.0, -90, 0, 0.0)
    figure(66, -28, 0.3, -1.3)
    figure(80, -18, 0.3, 0.6)
    figure(-3, -200, 0, 0.0)


if '--pick' in argv:                    # check renders: --pick 11,12 --shots 12 (saved under their place in the list)
    SHOTS = [SHOTS[int(k) - 1] for k in arg('--pick').split(',')]
main()
