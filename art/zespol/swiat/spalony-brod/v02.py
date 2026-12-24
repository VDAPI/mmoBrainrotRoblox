"""Spalony Brod v02: the burnt bridge built for the game's own ground (teren_gry.json: the terrain in the art's
frame, taken with tools/world_audit.luau; render only).

There the river is a ten-stud channel (y -10..3, its water at z 1) in a flat ash valley at z 1.7-2.8, the canyon's
walls close in from the west (x < -8) and only the two pads at (0, +-52) are high (z 7). So: the ramps end on those
pads, everything beside the bridge stands on z 2, the forest abutment carries the toll tower (37 high, its timber
storey burnt and leaning, the old road through its arch), the wastes' one the corner that is left of its twin. The
road and the ford (x 14..42) stay open.

    /tmp/bpyenv/bin/python v02.py --ver v02 [--no-render] [--samples 20] [--shots 1234]

Runs the Burnt Ruins' build.py (its store, masonry kit, export and lights) in this file's namespace."""
import json
import os

_here = os.path.dirname(os.path.abspath(__file__))
_file, __file__ = __file__, os.path.join(_here, '..', 'spalone-ruiny', 'build.py')
_src = open(__file__).read().rstrip()
assert _src.endswith('main()')
exec(compile(_src[:-len('main()')], __file__, 'exec'), globals())
__file__, HERE = _file, _here
REF, PREFIX = 'world_burnt_ford_01', 'brod_'
PAL.update({'ogien': '#FFB35C', 'brod': '#6E6C68', 'brod2': '#5C5A57', 'bazalt': '#3E3A3A', 'bazalt2': '#2F2B2C'})
EMIT['ogien'] = 1.8
ALLPAL.update(PAL)
CTX.update({'c_gr': '#8A7560', 'c_gr2': '#7A6756', 'c_wat': '#2A5A5C'})
ALLPAL.update(CTX)
DK = 12.45                       # the deck's top, the abutments' and ramps' heads
PAD = 7.0                        # the pads under the ramps' ends
GD = 2.2                         # the ground beside the bridge
LAMPS = []


def vcrack(y, s, pts, w=0.16):
    """A glowing crack on a face at y looking to s (-1/1): pts (x, z) from the top down, a sooty rim round it."""
    for m, e, off in (('sadza', 0.28, 0.05), ('zar', 0.0, 0.1)):
        for k in range(len(pts) - 1):
            (x0, z0), (x1, z1) = pts[k], pts[k + 1]
            q = [(x0 - w - e, y + s * off, z0), (x1 - w - e, y + s * off, z1), (x1 + w + e, y + s * off, z1), (x0 + w + e, y + s * off, z0)]
            face(m, q if s < 0 else q[::-1])


def charred(a, b_, t, w=None, ember=False, m='wegiel', tip=1.6):
    """A burnt timber from a to b, its end at b eaten to a point; `ember` leaves it glowing."""
    a, b_ = Vector(a), Vector(b_)
    w = w or t
    d = b_ - a
    q = d.to_track_quat('Z', 'Y')
    M = Matrix.Translation(a) @ q.to_matrix().to_4x4()
    L = d.length
    pts = [(sx * w / 2, sy * t / 2, z) for sx in (-1, 1) for sy in (-1, 1) for z in (0, L - tip)] + [(w * 0.25, t * 0.2, L), (-w * 0.1, -t * 0.3, L - tip * 0.3)]
    hull(m, pts, M)
    if ember:
        hull('zar', [(sx * w * 0.53, sy * t * 0.53, L - tip - z) for sx in (-1, 1) for sy in (-1, 1) for z in (0.0, 0.3)], M)


def lamp_post(x, y, z, seed):
    """A squat stone pillar with a lamp under a little roof (no arm, nothing hangs)."""
    k_ = 0.72
    X, Y, Z = x, y, z
    x, y, z = 0.0, 0.0, 0.0
    with place((X, Y, Z)), scaled(k_):
        _lamp(x, y, z)
    solid_at(X - 0.7, X + 0.7, Y - 0.7, Y + 0.7, -1, Z + 4.8)
    light((X, Y, Z + 5.6 * k_), 260, (1.0, 0.72, 0.4))
    LAMPS.append((X, Y, Z + 5.6 * k_))


def _lamp(x, y, z):
    hull('kamien2', [(x + sx * r, y + sy * r, zz) for sx in (-1, 1) for sy in (-1, 1) for r, zz in ((1.15, z - 1.0), (0.95, z + 0.9))])
    hull('kamien', [(x + sx * r, y + sy * r, zz) for sx in (-1, 1) for sy in (-1, 1) for r, zz in ((0.75, z + 0.9), (0.62, z + 4.6))])
    boxr('kamien3', x - 0.95, x + 0.95, y - 0.95, y + 0.95, z + 4.6, z + 5.0)
    boxr('ogien', x - 0.45, x + 0.45, y - 0.45, y + 0.45, z + 5.0, z + 6.1)
    for sx in (-1, 1):
        for sy in (-1, 1):
            boxr('metal', x + sx * 0.6 - 0.1, x + sx * 0.6 + 0.1, y + sy * 0.6 - 0.1, y + sy * 0.6 + 0.1, z + 5.0, z + 6.2)
    hull('metal', [(x + sx * 0.95, y + sy * 0.95, z + 6.2) for sx in (-1, 1) for sy in (-1, 1)] + [(x, y, z + 7.2)])


def solid_at(x0, x1, y0, y1, z0, z1):
    SOLID.append((Matrix.Identity(4), x0, x1, y0, y1, z0, z1))


# ---------------------------------------------------------------- piers and abutments
def pier2(yc, seed, inner, broken):
    """A pier across the river: 14 x 6, cutwaters up and down the stream, scorched towards the fallen span."""
    global G
    G = 'filary'
    T, top = 3.0, 10.8
    rr = random.Random(seed)
    tops = (top, top, 7.4 if broken else top, top) if inner < 0 else (top, 8.6 if broken else top, top, top)
    if broken and inner < 0:
        tops = (top, 8.2, top, top)
    with place((0, yc, 0)):
        tower_sides(-7, 7, -T, T, -2.6, top, seed, stones=5, burn=0.12, char=5.5, rec=False)
        hull('kamien2', [(sx * (7 + e), sy * (T + e), z) for sx in (-1, 1) for sy in (-1, 1) for e, z in ((0.9, -2.6), (0.0, 3.6))])
        for sx, L in ((-1, 3.6), (1, 3.4)):
            hull('kamien', [(sx * 6.9, sy * (T + 0.1), z) for sy in (-1, 1) for z in (-2.6, 6.2)] + [(sx * (7 + L), 0, z) for z in (-2.6, 6.2)])
            hull('kamien3', [(sx * 6.9, sy * (T + 0.45), z) for sy in (-1, 1) for z in (6.2, 6.8)] + [(sx * (7.4 + L), 0, z) for z in (6.2, 6.8)]
                 + [(sx * 7.0, 0, 8.4)])
        # the seat: big blocks, some gone on the burnt side
        x = -7.4
        while x < 7.3:
            x1 = min(7.4, x + rr.uniform(2.2, 3.2))
            for sy in (-1, 1):
                if broken and sy == inner and (x > 1.5 or rr.random() < 0.3):
                    continue
                ya, yb = sorted((0, sy * (T + 0.4)))
                boxr(('osmal', 'sadza', 'kamien2')[rr.randrange(3)], x + 0.05, x1 - 0.05, ya, yb, top, top + rr.uniform(0.7, 0.95))
            x = x1
        s = inner
        vcrack(s * T, s, [(-4.4, 9.6), (-3.8, 8.0), (-4.7, 6.6), (-3.9, 4.8), (-4.2, 3.4)], 0.2)
        vcrack(s * T, s, [(-3.8, 8.0), (-2.6, 7.0), (-2.2, 5.9)], 0.12)
        vcrack(s * T, s, [(2.4, 9.9), (3.2, 8.3), (2.5, 6.7), (3.5, 5.2)], 0.18)
        vcrack(-s * T, -s, [(4.8, 9.8), (4.2, 8.2), (5.0, 7.0)], 0.13)
        for k in range(4):
            box('zar' if k % 2 else 'wegiel', (-5 + k * 3.0, s * rr.uniform(0.6, 1.8), top + 0.95), (0.9, 0.7, 0.4), (0, 0, k))
        light((-3.8, s * (T + 1.0), 7.0), 90)
        light((3.0, s * (T + 1.0), 7.0), 70)
    solid_at(-10.4, 10.2, yc - 3.2, yc + 3.2, -3, 11.6)
    heap((8.6, yc + inner * 4.4, 1.6), 2.4, seed + 5, 7)


def abutment2(s, seed):
    """The abutment (y 34..44 on side s) and the ramp down to the pad (y 54, z 7)."""
    global G
    G = 'przyczolki'
    y0, y1, ye = sorted((s * 34.0, s * 44.0))[0], sorted((s * 34.0, s * 44.0))[1], s * 55.0
    tower_sides(-8, 8, y0, y1, -1.0, DK - 0.3, seed, stones=6, burn=0.08 if s < 0 else 0.25, char=3.0 if s < 0 else 7.0, rec=False)
    hull('kamien2', [(sx * (8 + e), (y0 + y1) / 2 + sy * (5 + e), z) for sx in (-1, 1) for sy in (-1, 1) for e, z in ((1.1, -1.5), (0.0, 4.6))])
    ledge('kamien2', -8, 8, y0, y1, DK - 0.9, 0.25, 0.9)
    hull('kamien', [(sx * 7.4, s * 43.8, z) for sx in (-1, 1) for z in (-1.0, DK)] + [(sx * 7.0, ye, z) for sx in (-1, 1) for z in (-1.0, PAD - 0.2)])
    rr = random.Random(seed)
    n = 8
    for k in range(n):
        f0, f1 = k / n, (k + 1) / n
        ya, yb = s * (44.0 + 11.4 * f0 + 0.06), s * (44.0 + 11.4 * f1 - 0.06)
        za, zb = DK + (PAD - DK) * f0, DK + (PAD - DK) * f1
        x = -5.7
        while x < 5.6:
            x1 = min(5.7, x + rr.uniform(2.4, 3.8))
            m = ('bruk', 'bruk2', 'kamien2', 'osmal' if s > 0 else 'bruk')[rr.randrange(4)]
            hull(m, [(xx, yy, zz + dz) for xx in (x + 0.06, x1 - 0.06) for yy, zz in ((ya, za), (yb, zb)) for dz in (-0.5, 0.16)])
            x = x1
    for sx in (-1, 1):
        a, b_ = sorted((sx * 5.9, sx * 7.5))
        cut = 1.0 if s < 0 or sx < 0 else 0.45
        zt = lambda f: DK + (PAD - DK) * f + 2.6
        ys = [s * (44.0 + 11.0 * f) for f in (1 - cut, 1.0)]
        hull('kamien' if s < 0 else 'kamien2', [(x, y, z) for x in (a, b_) for y, f in zip(ys, (1 - cut, 1.0)) for z in (zt(f) - 4.2, zt(f))])
        beam('kamien3' if s < 0 else 'osmal', ((a + b_) / 2, ys[0], zt(1 - cut) + 0.2), ((a + b_) / 2, ys[1], zt(1.0) + 0.2), 0.5, 2.0)
        boxr('kamien', a - 0.25, b_ + 0.25, ye - 1.0, ye + 1.0, PAD - 1.5, PAD + 4.0)
        hull('kamien3', [((a + b_) / 2 + ax * 1.35, ye + ay * 1.35, z) for ax in (-1, 1) for ay in (-1, 1) for z in (PAD + 4.0, PAD + 4.4)]
             + [((a + b_) / 2, ye, PAD + 5.4)])
    if s > 0:
        heap((9.6, 42.0, GD - 0.3), 2.8, seed + 3, 8)


# ---------------------------------------------------------------- the toll tower
def toll_tower():
    """On the forest abutment: a stone storey with the old road's arch through it, over it the timber storey the fire
    left leaning to the river, and the bones of its roof."""
    global G
    G = 'wieza'
    x0, x1, y0, y1 = -7.6, 7.6, -44.0, -34.6
    cy = (y0 + y1) / 2
    H = 11.0
    for y, rz, k in ((y0 + 0.7, 0.0, 0), (y1 - 0.7, math.pi, 1)):        # the two gate walls
        with place((0, y, DK), rz=rz):
            wall(-7.6, 7.6, H, 1.4, ((-3.4, 3.4, 0.0, 5.0, 3.0), (-6.4, -5.8, 3.0, 6.2), (5.8, 6.4, 3.0, 6.2)), 'kamien', 50 + k, z0=0.0,
                 jag=0.0, burn=0.1 + 0.15 * k, stones=5, char=4.0, plume=3.4, rec=False)
            for q in range(9):      # its arch stones
                a0, a1 = math.pi * q / 9 + 0.02, math.pi * (q + 1) / 9 - 0.02
                hull('kamien3' if q % 2 else 'zimny2', [(r * math.cos(a), yy, 5.0 + (r - 0.4) * math.sin(a)) for a in (a0, a1) for r in (3.4, 4.35) for yy in (-0.9, -0.6)])
    for x, rz, k in ((x0 + 0.7, -math.pi / 2, 0), (x1 - 0.7, math.pi / 2, 1)):
        with place((x, cy, DK), rz=rz):
            wall(-3.3, 3.3, H, 1.4, ((-0.35, 0.35, 3.0, 6.4),), 'kamien', 53 + k, z0=0.0, jag=0.0, burn=0.14, stones=3, char=4.0, rec=False)
    for sx, sy in ((1, -1), (1, 1), (-1, -1)):
        quoins(sx * 7.6, y0 if sy < 0 else y1, sx, sy, DK + H - 0.5, DK + 0.6, step=4.0, w=1.8)
    boxr('bruk', -3.5, 3.5, y0 + 0.1, y1 - 0.1, DK - 0.1, DK + 0.1)
    zf = DK + H
    ledge('kamien2', x0, x1, y0, y1, zf, 0.3, 0.6)
    # the timber storey: joists out over the walls, then posts, rails and burnt panels, all leaning the same way
    zf += 0.6
    for k in range(6):
        x = -6.9 + k * 2.76
        charred((x, y0 - 0.9, zf + 0.35), (x, y1 + 1.7, zf + 0.35), 0.6, 0.6, tip=0.8)
    boxr('deski', x0, x1, y0 + 0.2, y1 - 0.2, zf + 0.6, zf + 0.85)
    zf += 0.85
    HT, lx, ly = 7.0, 0.35, 1.1
    a, b_ = y0 - 0.6, y1 + 0.9
    tall = {}
    for k, x in enumerate((-7.4, -4.4, -1.5, 1.5, 4.4, 7.4)):
        for y, hs in ((a, (1, 1, 1, 1, 1, 1)), (b_, (1, 1, 0.55, 0.3, 0.5, 1))):
            h = HT * hs[k]
            if hs[k] == 1:
                beam('wegiel' if k % 2 else 'belki', (x, y, zf), (x + lx, y + ly, zf + HT), 0.7)
            else:
                charred((x, y, zf), (x + lx * hs[k], y + ly * hs[k], zf + h), 0.65, ember=k == 3)
            tall[(k, y)] = hs[k]
    ym = (a + b_) / 2
    for x in (-7.4, 7.4):
        beam('wegiel', (x, ym, zf), (x + lx, ym + ly, zf + HT), 0.7)
    P = lambda x, y, f: (x + lx * f, y + ly * f, zf + HT * f)
    beam('belki', P(-8.0, a, 0.02), P(8.0, a, 0.02), 0.7)
    beam('belki', P(-8.0, b_, 0.02), P(8.0, b_, 0.02), 0.7)
    beam('wegiel', P(-8.0, a, 1.03), P(8.0, a, 1.03), 0.8)
    beam('wegiel', P(-8.0, b_, 1.03), P(-3.9, b_, 1.03), 0.8)
    for x in (-7.4, 7.4):
        beam('wegiel', P(x, a - 0.4, 1.03), P(x, b_ + 0.4, 1.03), 0.75)
        beam('belki', P(x, a, 0.45), P(x, b_, 0.45), 0.45)
        for (u0, u1, f0, f1) in ((a, ym, 0.45, 0.45), (ym, b_, 0.4, 0.2)):
            hull('tynk_o' if x < 0 else 'tynk2', [(p[0] + dx, p[1], p[2]) for u, f in ((u0 + 0.35, f0), (u1 - 0.35, f1)) for ff in (0.03, f) for p in (P(x, u, ff),) for dx in (-0.15, 0.15)])
    beam('belki', P(-7.4, a, 0.45), P(7.4, a, 0.45), 0.45)
    for k, (f0, f1, m) in enumerate(((0.45, 0.45, 'tynk2'), (0.45, 0.45, 'tynk_o'), (0.45, 0.2, 'tynk_o'), (0.0, 0.0, ''), (0.45, 0.45, 'tynk2'))):
        if m:
            xs = (-7.4, -4.4, -1.5, 1.5, 4.4, 7.4)
            hull(m, [(p[0], p[1] + dy, p[2]) for x, f in ((xs[k] + 0.35, f0), (xs[k + 1] - 0.35, f1)) for ff in (0.03, f) for p in (P(x, a, ff),) for dy in (-0.15, 0.15)])
    # the roof: king posts, the ridge along x, the rafters of its forest slope with boards left on them
    zr = zf + HT + 0.2
    yr = ym + ly
    for x in (-6.9 + lx, 6.9 + lx):
        beam('wegiel', (x, yr, zr), (x, yr + 0.3, zr + 7.0), 0.6)
    charred((-7.6 + lx, yr + 0.3, zr + 7.1), (7.5 + lx, yr + 0.3, zr + 7.1), 0.7, tip=0.5)
    roof_side(-6.9 + lx, 6.9 + lx, (yr + 0.2, zr + 7.0), (a + ly - 0.1, zr + 0.4), 7, 61, patches=((0, 2, 0.3, 1.1), (1, 4, 0.62, 1.1), (4, 5, 0.0, 0.4), (3, 6, 0.8, 1.1)))
    for k in range(2):
        x = -6.9 + lx + k * 2.3
        beam('wegiel', (x, yr + 0.4, zr + 7.0), (x, b_ + ly + 0.7, zr - 0.1), 0.5, 0.42)
    # banners' place: a painted toll board over the arch, scorched (planks, no writing)
    boxr('deski', -2.4, 2.4, y0 - 0.32, y0 - 0.02, DK + 8.7, DK + 10.2)
    boxr('osmal', 0.9, 2.45, y0 - 0.36, y0 - 0.02, DK + 8.65, DK + 10.25)
    light((0, cy, DK + 4.0), 160)
    ember_heap((5.2, y1 + 2.4, DK + 0.1), 0.9, 63, 4)


def far_stump():
    """The twin's last corner on the wastes' abutment: two walls stepping down from 20 studs, a spring of its arch."""
    global G
    G = 'przyczolki'
    with place((0, 39.4, DK)):
        with place((0, 3.9, 0)):
            wall(-7.6, 7.6, prof(13.5, 4.0, 6.6, -7.6, 7.6, 0.6, 1.0), 1.4, ((-3.4, 3.4, 0.0, 30.0),), 'kamien', 71, z0=0.0, jag=0.6, burn=0.3, char=5.0, rec=False, stones=3)
        with place((-6.9, 0, 0), rz=-math.pi / 2):
            wall(-3.4, 4.0, prof(12.6, 8.0, 3.4, -3.4, 4.0, 0.5, 1.0), 1.4, ((-0.4, 0.4, 3.0, 6.0),), 'kamien', 72, z0=0.0, jag=0.6, burn=0.3, char=5.0, rec=False)
        with place((6.9, 0, 0), rz=math.pi / 2):
            wall(-4.0, 3.4, prof(1.2, 3.0, 6.6, -4.0, 3.4, 0.5), 1.4, (), 'kamien', 73, z0=0.0, jag=0.5, burn=0.35, rec=False)
        for k, (x, h) in enumerate(((-6.0, 6.0), (-4.6, 3.4))):
            stub((x, 3.9, 11.0 - k * 3.4), h, 0.32, (0.2, 0), 1.2, 'wegiel', 74 + k)
        heap((5.0, 0.4, 0.0), 1.9, 76, 6)
    vcrack(34.0, -1, [(-2.6, 10.6), (-1.8, 9.0), (-2.7, 7.4), (-2.0, 5.6)], 0.17)
    vcrack(34.0, -1, [(3.6, 10.4), (4.3, 9.0), (3.8, 7.8)], 0.13)
    light((-2.2, 32.6, 8.0), 70)


# ---------------------------------------------------------------- the spans
def spans():
    global G
    G = 'przesla'
    rr = random.Random(11)
    zc, t = 11.65, 1.1
    # the forest span: whole from the tower, black towards the river, its last planks gone
    for k, x in enumerate((-5.2, -2.6, 0.0, 2.6, 5.2)):
        beam('belki', (x, -34.4, zc), (x, -24.0, zc), t, 0.85)
        charred((x, -24.05, zc), (x + rr.uniform(-0.2, 0.2), (-7.6, -5.2, -8.2, -6.0, -8.0)[k], zc - 0.15 * (k % 2)), t, 0.85, ember=k in (1, 3), tip=2.0)
    y, k = -34.0, 0
    while y < -10.6:
        w = rr.uniform(1.3, 1.6)
        f = (y + 34) / 23.4
        k += 1
        if f > 0.62 and rr.random() < 0.3:
            y += w + 0.12
            continue
        m = ('deski', 'drewno')[k % 2] if f < 0.36 else 'wegiel2' if f < 0.62 else 'wegiel'
        a, b_ = -6.5 + rr.uniform(-0.15, 0.2), 6.5 + rr.uniform(-0.2, 0.15)
        if f > 0.6:
            if rr.random() < 0.5:
                b_ -= rr.uniform(0.8, 3.6)
            else:
                a += rr.uniform(0.8, 3.6)
        box(m, ((a + b_) / 2, y + w / 2, DK - 0.12), (b_ - a, w, 0.3), (0, 0, rr.uniform(-0.02, 0.02)), bottom=True)
        y += w + 0.12
    for sx in (-1, 1):
        for x in (sx * 5.2,):       # knee braces from the abutment and the pier
            beam('drewno', (x, -34.2, 5.4), (x, -29.6, 11.1), 0.7)
            beam('wegiel', (x, -14.8, 5.4), (x, -19.4, 11.1), 0.7)
        px = [(-32.8, 4.0), (-28.6, 4.0), (-24.4, 4.0), (-20.2, 2.8), (-16.0, 1.9), (-12.4, 1.3)]
        for k, (y, h) in enumerate(px):
            if h == 4.0:
                boxr('drewno' if k < 2 else 'belki', sx * 6.2 - 0.4, sx * 6.2 + 0.4, y - 0.4, y + 0.4, DK, DK + h)
            else:
                stub((sx * 5.2, y, DK - 0.4), h + 0.4, 0.38, (0, rr.uniform(-0.2, 0.2)), 0.9, 'wegiel', k + sx)
                if k == 4:
                    boxr('zar', sx * 5.2 - 0.42, sx * 5.2 + 0.42, y - 0.42, y + 0.42, DK + h - 1.2, DK + h - 0.95)
        beam('drewno', (sx * 6.2, -33.8, DK + 3.6), (sx * 6.2, -24.4, DK + 3.6), 0.5)
        charred((sx * 6.2, -24.4, DK + 3.6), (sx * 6.2, -21.6, DK + 3.2), 0.5, ember=sx > 0, tip=1.0)
        beam('drewno', (sx * 6.2, -33.8, DK + 1.8), (sx * 6.2, -24.4, DK + 1.8), 0.35)
    # the fallen span: two stringers lean from the piers into the river, the rest lies in it, washed one way
    charred((-3.4, -8.6, 11.2), (-1.2, 2.6, -0.6), 1.05, 0.9, tip=0.8)
    charred((4.4, 8.7, 10.0), (6.0, -2.4, -0.6), 1.05, 0.9, tip=0.8)
    for k, (x0, y0, z0, x1, y1, z1) in enumerate(((-7.0, -5.4, 0.7, 3.4, -4.2, 1.5), (-5.4, -3.2, 1.0, 5.0, -2.2, 0.9), (-6.4, -1.0, 0.9, 2.4, 0.2, 1.7),
                                                  (0.6, -6.2, 0.9, 9.6, -5.0, 1.2), (1.2, 0.8, 1.1, 9.0, 1.4, 0.9))):
        charred((x0, y0, z0), (x1, y1, z1), 0.95, 0.85 if k % 2 else 1.3, m='wegiel' if k % 2 else 'wegiel2')
    for k in range(5):
        box('wegiel2' if k % 2 else 'drewno', (-4 + k * 2.4, -3.4 + (k % 3) * 1.3, 1.42 + 0.03 * k), (4.6, 1.3, 0.3), (0.06 * (k % 3 - 1), 0.05, 0.12 * (k % 3)))
    # the wastes' span: three black stringers left on the pier and the abutment, one broken down to the ash
    for k, (x, y) in enumerate(((-5.2, 9.0), (-2.6, 7.4), (0.2, 8.4))):
        charred((x, 34.6, zc), (x + 0.1, y, zc - 0.1), t, 0.85, ember=k == 1, tip=2.2)
    charred((5.2, 34.6, zc), (5.2, 27.6, zc - 0.1), t, 0.85, ember=True, tip=2.0)
    charred((2.7, 34.4, zc - 0.1), (3.4, 21.5, 1.8), t, 0.85, tip=1.0)
    for k, (y, a, b_) in enumerate(((33.2, -6.3, 5.8), (31.6, -6.2, 4.4), (30.0, -6.4, 1.2), (27.0, -6.0, 0.9), (22.4, -5.9, -1.6), (17.6, -6.1, 0.8), (16.0, -5.8, 0.6))):
        boxr('wegiel' if k % 3 else 'wegiel2', a, b_, y - 0.7, y + 0.7, DK - 0.36, DK + 0.02)
    beam('wegiel', (-5.2, 33.8, 5.6), (-5.2, 29.4, 11.1), 0.7)
    beam('wegiel', (-5.2, 14.8, 5.6), (-5.2, 19.2, 11.1), 0.7)
    for y, h in ((32.8, 3.4), (28.0, 1.8), (17.0, 1.4)):
        stub((-5.2, y, DK - 0.4), h + 0.4, 0.38, (0, 0.1), 1.0, 'wegiel', int(y))


# ---------------------------------------------------------------- the ford and the banks
def ford2():
    global G
    G = 'brod'
    rr = random.Random(5)
    for k, (x, y, r) in enumerate(((23.6, -10.4, 3.4), (26.2, -4.6, 3.7), (24.0, 1.4, 3.5), (26.8, 6.4, 3.0))):
        top = (1.75, 1.6, 1.7, 1.85)[k]
        pts = []
        a0 = rr.uniform(0, 6)
        for i in range(8):
            a = a0 + 2 * math.pi * i / 8 + rr.uniform(-0.15, 0.15)
            for f, z in ((0.92, top), (1.05, top - 0.45), (1.2, -1.8)):
                q = r * f * rr.uniform(0.94, 1.0)
                pts.append((x + q * math.cos(a), y + q * math.sin(a), z))
        hull('brod' if k % 2 else 'brod2', pts)
        SOLID.append(('cyl', x, y, r * 0.95, -1.5, top))
    for k in range(9):
        x = rr.uniform(10, 36)
        if 20 < x < 30:
            x += 10 if x > 25 else -9
        rock('brod2' if k % 2 else 'bazalt', (x, -4 + rr.uniform(-4.5, 5.5), -0.1), (rr.uniform(0.9, 1.8), rr.uniform(0.8, 1.4), rr.uniform(1.3, 1.7)), 560 + k, 9)
    # the rope along the ford's upstream side, on four posts standing in the bed and the banks
    P = [(18.8, -14.0, 1.7), (20.0, -5.6, -0.6), (18.6, 2.6, 0.2), (20.4, 10.6, 1.5)]
    tops = []
    for k, (x, y, z) in enumerate(P):
        boxr('drewno' if k < 2 else 'wegiel2', x - 0.32, x + 0.32, y - 0.32, y + 0.32, z - 1.0, 4.9)
        boxr('belki', x - 0.42, x + 0.42, y - 0.42, y + 0.42, 4.9, 5.2)
        tops.append(Vector((x, y, 4.5)))
    for a, b_ in zip(tops, tops[1:]):
        prev = a
        for j in range(1, 5):
            p = a.lerp(b_, j / 4) - Vector((0, 0, 0.8 * math.sin(math.pi * j / 4)))
            beam('lina', prev, p, 0.18)
            prev = p
    lamp_post(16.4, -17.0, 1.6, 1)
    lamp_post(16.8, 14.2, 1.7, 2)


def banks():
    """What stands beside the bridge, all on the valley's floor: the toll's burnt wagon and barrier on the forest side,
    basalt and ash on the wastes' side."""
    global G
    G = 'brzegi'
    # the burnt wagon by the tower's foot, down on its axle, the wheel it lost against it
    with place((11.4, -27.6, 2.2), rz=1.45):
        for k in range(5):
            boxr('drewno' if k % 2 else 'wegiel2', -3.6 + 0.3 * (k % 2), 3.4 - 0.9 * (k % 3), -1.75 + k * 0.72, -1.1 + k * 0.72, 1.45, 1.7)
        beam('belki', (-3.4, -1.3, 1.25), (4.6, -1.3, 1.25), 0.45)
        beam('belki', (-3.4, 1.3, 1.25), (3.6, 1.3, 1.25), 0.45)
        for x in (-2.4, 2.2):
            beam('wegiel', (x, -2.2, 1.2), (x, 2.2, 1.2), 0.4)
        wheel((-2.4, -2.3, 1.25), 1.5, (math.pi / 2, 0, 0), 'drewno', 6, 0)
        wheel((-2.4, 2.3, 1.25), 1.5, (math.pi / 2, 0, 0), 'wegiel', 6, 3)
        wheel((2.2, -2.3, 1.25), 1.5, (math.pi / 2, 0, 0), 'drewno', 6, 0)
        wheel((2.8, 3.1, 1.2), 1.5, (math.pi / 2 - 0.35, 0, 0.1), 'wegiel2', 6, 0)
        for x, h in ((-3.3, 2.6), (-1.0, 1.5), (1.2, 2.2)):
            stub((x, 1.6, 1.7), h, 0.2, (0, 0.1), 0.6, 'wegiel', int(x * 9))
        crate((-1.4, -0.2, 2.35), 1.3, 0.3)
        sack((0.8, -0.4, 1.6), 0.75, (0, 0, 0), 4)
    solid_at(9.4, 13.2, -31.4, -23.8, 1, 4.4)
    # the barrier: a broken toll bar resting on its two stone feet, along the road's edge
    for y, h in ((-46.0, 2.6), (-37.6, 2.6)):
        z = 2.6
        hull('kamien', [(10.8 + sx * r, y + sy * r, zz) for sx in (-1, 1) for sy in (-1, 1) for r, zz in ((0.9, z - 1.2), (0.65, z + h))])
        solid_at(10.0, 11.6, y - 0.8, y + 0.8, 1, z + h)
    charred((10.8, -47.2, 5.45), (10.8, -36.4, 5.45), 0.55, ember=False, m='drewno', tip=1.0)
    for k in range(3):
        boxr('plotno2', 10.48, 11.12, -45.0 + k * 2.6, -44.0 + k * 2.6, 5.13, 5.77)
    crate((9.6, -34.0, 3.05), 1.5, 0.3)
    crate((9.7, -36.0, 2.95), 1.3, 0.9)
    # the milestone at the fork, tipped but standing
    hull('kamien3', [(11.4 + sx * 0.9 + dz * 0.12, -52.0 + sy * 0.6, 2.2 + dz) for sx in (-1, 1) for sy in (-1, 1) for dz in (0, 4.0)] + [(11.95, -52.0, 7.3)])
    boxr('kamien2', 10.0, 12.8, -53.2, -50.8, 1.4, 3.8)
    solid_at(10.2, 12.6, -53.0, -51.0, 1, 6.4)
    # the wastes' side: basalt teeth, ash in their lee, a dead tree
    for k, (x, y, a, h) in enumerate(((11.2, 26.6, 1.9, 6.4), (12.6, 29.2, 1.5, 4.0), (9.6, 29.4, 1.6, 4.8), (12.2, 47.0, 2.0, 7.4), (10.2, 49.6, 1.5, 4.6))):
        with place((x, y, 0.4), rz=k * 1.3, rx=0.08 * (k % 3 - 1), ry=0.1):
            cyl('bazalt' if k % 2 else 'bazalt2', (0, 0, 0), a, h, 6, a * 0.78)
        solid_at(x - a, x + a, y - a, y + a, 0, h)
    x, y = 11.6, 37.6
    limb('wegiel', (x, y, 1.2), (x + 0.5, y + 0.6, 7.4), 0.8, 0.5, 6)
    limb('wegiel', (x + 0.45, y + 0.55, 6.8), (x - 0.6, y + 2.2, 11.6), 0.5, 0.06, 5)
    limb('wegiel2', (x + 0.45, y + 0.55, 6.6), (x + 2.8, y - 0.8, 9.8), 0.42, 0.05, 5)
    limb('wegiel2', (x + 0.3, y + 0.4, 5.0), (x - 1.6, y - 1.6, 7.6), 0.32, 0.05, 4)
    solid_at(x - 0.8, x + 0.8, y - 0.8, y + 0.8, 0, 7)
    for k, (x, y, r, n) in enumerate(((12.4, -10.6, 2.0, 6), (12.0, 18.6, 2.4, 7), (10.6, -21.0, 1.8, 5), (11.4, 6.4, 1.6, 5))):
        heap((x, y, 1.6 if abs(y) < 14 else 1.9), r, 90 + k, n)
    for k, (x, y, n) in enumerate(((8.6, 24.0, 5), (10.8, 33.0, 5), (-2.0, 23.0, 6))):
        ember_heap((x, y, 1.9 if x > 0 else 2.4), 1.2, 96 + k, 4)
    light((-2.0, 23.0, 4.0), 110)
    beam_heap((0.5, 25.4, 2.3), 0.3, 99, 4, 7.0)
    beam_heap((2.0, -24.6, 2.35), 1.3, 98, 3, 5.5)


def model_v02():
    pier2(-12.0, 81, 1, False)
    pier2(12.0, 83, -1, True)
    abutment2(-1, 85)
    abutment2(1, 87)
    toll_tower()
    far_stump()
    spans()
    ford2()
    banks()


SHOTS = [
    ((39.0, -80.0, 11.0), (6.0, -24.0, 18.0), 21, 'PERSP'),       # (1) the road's view from the forest
    ((33.0, -20.0, 8.0), (2.0, 4.0, 8.5), 20, 'PERSP'),           # (2) at the ford
    ((31.0, 46.0, 9.0), (2.0, -14.0, 12.0), 21, 'PERSP'),         # (3) from the wastes
    ((66.0, -56.0, 58.0), (6.0, -2.0, 2.0), 27, 'PERSP'),         # (4) from above
]


def context_v02():
    global G
    G = 'ctx'
    d = json.load(open(os.path.join(HERE, 'teren_gry.json')))
    rows, X, Y = d['rows'], d['x'], d['y']
    ny, nx = len(rows), len(rows[0])
    H = lambda i, j: rows[min(max(j, 0), ny - 1)][min(max(i, 0), nx - 1)]
    ii = [-60, -20] + list(range(0, nx, 2)) + [nx + 20, nx + 60, nx + 200]
    jj = [-200, -40] + list(range(0, ny, 2)) + [ny + 40, ny + 200]
    for a, a1 in zip(ii, ii[1:]):
        for b_, b1 in zip(jj, jj[1:]):
            face('c_gr' if b_ > 60 else 'c_gr2', [(X + i, Y + j, H(i, j)) for i, j in ((a, b_), (a1, b_), (a1, b1), (a, b1))])
    face('c_wat', [(-60, -40, 1.0), (300, -40, 1.0), (300, 40, 1.0), (-60, 40, 1.0)])
    VX, VY = 330.0, 1250.0
    cyl('c_volc', (VX, VY, -10), 420, 330, 12, 70)
    cyl('c_lava', (VX, VY, 318), 66, 4, 12, 58)
    rr = random.Random(3)
    for k in range(9):
        cyl('c_far' if k % 2 else 'c_far2', (-700 + k * 260, 1000 + rr.uniform(-100, 100), -5), rr.uniform(140, 200), rr.uniform(70, 150), 6, 0.0, (0, 0, k))
    for x, y in ((29.0, -56.0), (26.2, -4.6), (27.0, 30.0)):
        z = H(round(x - X), round(y - Y))
        with place((x, y, max(z, 1.6) if abs(y) < 8 else z)):
            for w, h, dz in ((2, 2, 1), (3.2, 2, 3), (1.4, 1.2, 4.6)):
                box('c_red', (0, 0, dz), (w, 1.1, h))


main()
