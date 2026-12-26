"""Spalony Brod v03: the burnt bridge as the pass's landmark (few large dark forms), the ford a wide floor of rock.

In the art's studs (the game: x 1.3), the ground from the game (teren_v03.json, render only): the river y -10..5 with its
water at z 1, the valley at z 1.5-3, the canyon's wall west of x -8, the two pads (0, +-52) at z 7 under the ramps' ends.
The old road (x 0) climbs a ramp, passes the forest tower's pointed arch and runs out on the burnt half of a great
timber arch that still hangs over the river; across the water the twin tower, split by the fire, with the stump of the
other half. Beside it, on the game's own way (x 16..41), three rows of broad rock shelves over a submerged sill, a
pair of lamp pylons on either bank. Everything with collision keeps 16 (20.8 in the game) off the way's axis but
the ford's own floor.

    /tmp/bpyenv/bin/python v03.py --ver v03 [--no-render] [--samples 20] [--shots 1234]

Runs v02.py (and through it the Burnt Ruins' build.py) without its last line, for the store, the kit and the export.
COLL holds the collision, written by the same calls that build the pieces (tools/kit/world_models.py reads it)."""
import json
import os

_here3 = os.path.dirname(os.path.abspath(__file__))
_file3, __file__ = __file__, os.path.join(_here3, 'v02.py')
_src3 = open(__file__).read().rstrip()
assert _src3.endswith('main()')
exec(compile(_src3[:-len('main()')], __file__, 'exec'), globals())
__file__, HERE = _file3, _here3
PAL.update({'wegiel': '#1B1512', 'wegiel2': '#2B211B', 'bazalt': '#2D2929', 'bazalt2': '#221F20', 'kamien2': '#3B3634',
            'kamien3': '#5F5851', 'popiol': '#8D8780', 'brod': '#8E8880', 'brod2': '#57524E', 'sadza': '#171415', 'gont': '#241E1C'})
ALLPAL.update(PAL)
COLL = []
AX, AY0, AY1 = 9.0, 34.5, 44.0      # the towers: half width; from the river's face to the ramp's
OP = 4.2                            # half the arch's opening
SPRING, CROWN, WALL = 20.0, 27.0, 36.0


def cbox(x, y, z, yaw=None):
    COLL.append(('box', tuple(sorted(x)), tuple(sorted(y)), tuple(z), yaw))


def cramp(x, y, z, base):
    COLL.append(('ramp', tuple(sorted(x)), tuple(y), tuple(z), base))


def ccyl(x, y, r, z):
    COLL.append(('cyl', (x, y), r, tuple(z)))


def cbeam(a, b_, half, n):
    """A slanting timber's collision: n short steps along it."""
    a, b_ = Vector(a), Vector(b_)
    for j in range(n):
        p, q = a.lerp(b_, j / n), a.lerp(b_, (j + 1) / n)
        x, y, z = (sorted((p[i], q[i])) for i in range(3))
        cbox((x[0] - half, x[1] + half), (y[0], y[1]), (round(z[0] - half, 2), round(z[1] + half * 0.7, 2)))


# ---------------------------------------------------------------- pieces
def torn(a, b_, t, w=None, ember=True, tip=2.4, m='wegiel', seed=0):
    """A burnt timber from a to b, torn off at b: splinters round a heart that still glows."""
    a, b_ = Vector(a), Vector(b_)
    w = w or t
    d = b_ - a
    M = Matrix.Translation(a) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4()
    L, rr = d.length, random.Random(seed)
    tip = min(tip, L * 0.6)
    hw, ht = w / 2, t / 2
    hull(m, [(sx * hw, sy * ht, z) for sx in (-1, 1) for sy in (-1, 1) for z in (0, L - tip)], M)
    for sx, sy, k in ((-1, -1, 1.0), (1, 1, rr.uniform(0.6, 0.85)), (1, -1, rr.uniform(0.25, 0.5)), (-1, 1, rr.uniform(0.3, 0.6))):
        hull(m, [(sx * hw * u, sy * ht * v, L - tip - 0.05) for u in (0.12, 1) for v in (0.12, 1)] + [(sx * hw * 0.8, sy * ht * 0.75, L - tip + tip * k)], M)
    if ember:
        hull('zar', [(sx * hw * 0.62, sy * ht * 0.62, L - tip - 0.1) for sx in (-1, 1) for sy in (-1, 1)] + [(sx * hw * 0.2, sy * ht * 0.2, L - tip * 0.45) for sx in (-1, 1) for sy in (-1, 1)], M)


def crack(axis, at, s, pts, w=0.2):
    """A glowing crack standing out of a wall: on the face x = at or y = at that looks to s; pts (u, z) from the top."""
    P = (lambda u, z, d: (u, at + s * d, z)) if axis == 'y' else (lambda u, z, d: (at + s * d, u, z))
    n = len(pts)
    for m, e, off in (('sadza', 0.34, 0.46), ('zar', 0.0, 0.62)):
        for k in range(n - 1):
            (u0, z0), (u1, z1) = pts[k], pts[k + 1]
            w0, w1 = w * (1 - 0.75 * k / (n - 1)) + e, w * (1 - 0.75 * (k + 1) / (n - 1)) + e
            hull(m, [P(u + q * ww, z, d) for u, z, ww in ((u0, z0, w0), (u1, z1, w1)) for q in (-1, 1) for d in (-0.2, off)])
        (u, z), sg = pts[1], (1 if pts[1][0] > pts[0][0] else -1)      # one thin branch running out to a point
        hull(m, [P(u, z + q * (w * 0.55 + e), d) for q in (-1, 1) for d in (-0.2, off - 0.02)] + [P(u + sg * (1.3 + e), z - 1.1 - e, d) for d in (-0.2, off - 0.02)])


def blocks(x0, x1, y0, y1, z0, z1, seed, faces, share=0.42, course=2.3, wide=3.4):
    """Big hewn blocks standing out of a wall's faces ('x-', 'x+', 'y-', 'y+')."""
    rr = random.Random(seed)
    for f in faces:
        u0, u1 = (y0, y1) if f[0] == 'x' else (x0, x1)
        n, m_ = max(1, round((z1 - z0) / course)), max(1, round((u1 - u0) / wide))
        h, w = (z1 - z0) / n, (u1 - u0) / m_
        for k in range(n):
            for i in range(m_):
                if rr.random() > share:
                    continue
                shift = (k % 2) * w * 0.3
                a, b_ = u0 + i * w + shift + 0.12, min(u1 - 0.1, u0 + (i + 1) * w + shift - 0.12)
                if b_ - a < 1.0:
                    continue
                e = rr.uniform(0.18, 0.4)
                m = ('kamien2', 'bazalt2', 'kamien2', 'kamien3')[rr.randrange(4)]
                za, zb = z0 + k * h + 0.12, z0 + (k + 1) * h - 0.12
                if f[0] == 'x':
                    q = x0 if f[1] == '-' else x1
                    xa, xb = (q - e, q + 0.3) if f[1] == '-' else (q - 0.3, q + e)
                    boxr(m, xa, xb, a, b_, za, zb)
                else:
                    q = y0 if f[1] == '-' else y1
                    ya, yb = (q - e, q + 0.3) if f[1] == '-' else (q - 0.3, q + e)
                    boxr(m, a, b_, ya, yb, za, zb)


def ash(x0, x1, y0, y1, z, h=0.7, e=0.0):
    """Ash lying on a ledge: a flat heap, its foot let into the stone."""
    hull('popiol', [(x, y, z - 0.15) for x in (x0 - e, x1 + e) for y in (y0 - e, y1 + e)]
         + [(x, y, z + h) for x in (x0 + (x1 - x0) * 0.22, x1 - (x1 - x0) * 0.2) for y in (y0 + (y1 - y0) * 0.25, y1 - (y1 - y0) * 0.25)])


# ---------------------------------------------------------------- the towers
def abutment3(s, seed):
    """The abutment with its spread foot and the ramp from the pad (z 7) to the deck."""
    global G
    G = 'przyczolki'
    y0, y1 = sorted((s * AY0, s * AY1))
    boxr('bazalt', -AX - 0.5, AX + 0.5, y0 - 0.5, y1 - 0.02, -2.0, DK - 0.7)
    hull('bazalt2', [(sx * (AX + 0.5 + e), (y0 - 0.5 - e) if sy < 0 else (y1 + e * 0.3), z) for sx in (-1, 1) for sy in (-1, 1) for e, z in ((1.7, -2.0), (0.02, 5.6))] if s > 0 else
         [(sx * (AX + 0.5 + e), (y1 + 0.5 + e) if sy > 0 else (y0 - e * 0.3), z) for sx in (-1, 1) for sy in (-1, 1) for e, z in ((1.7, -2.0), (0.02, 5.6))])
    blocks(-AX - 0.5, AX + 0.5, y0 - (0.5 if s > 0 else 0), y1 + (0.5 if s < 0 else 0), 5.4, DK - 0.9, seed, ('x+', 'y-' if s > 0 else 'y+'), 0.45)
    boxr('kamien2', -AX - 0.9, AX + 0.9, y0 - (0.9 if s > 0 else -0.06), y1 + (0.9 if s < 0 else -0.06), DK - 0.8, DK)
    face_ = -1 if s > 0 else 1
    cbox((-AX - 0.9, AX + 0.9), (s * (AY0 - 0.9), s * (AY1 + 0.4)), (-3.0, DK))
    cbox((-AX - 1.4, AX + 1.4), (s * (AY0 - 1.4), s * (AY1 + 0.4)), (-3.0, 2.6))
    # the ramp: three broad courses of slabs a row on a dark bed between two cheek walls
    ye, zr = s * 55.0, lambda y: DK + (PAD - DK) * (abs(y) - AY1) / 11.0
    hull('bazalt', [(sx * 7.2, y, z) for sx in (-1, 1) for y, z in ((s * AY1, -2.0), (s * AY1, DK - 0.35), (ye, -2.0), (ye, PAD - 0.35))])
    rr = random.Random(seed)
    for k in range(5):
        ya, yb = s * (AY1 + 11.0 * k / 5 + 0.08), s * (AY1 + 11.0 * (k + 1) / 5 - 0.08)
        xs = [-5.9, rr.uniform(-2.8, -1.4), rr.uniform(1.2, 2.8), 5.9]
        for a, b_ in zip(xs, xs[1:]):
            hull(('bruk', 'kamien2', 'bruk2')[rr.randrange(3)], [(x, y, zr(y) + dz) for x in (a + 0.08, b_ - 0.08) for y in (ya, yb) for dz in (-0.5, 0.0)])
    cramp((-7.2, 7.2), (ye, s * AY1), (PAD, DK), -3.0)
    for sx in (-1, 1):
        a, b_ = sorted((sx * 5.9, sx * 7.7))
        hull('kamien2', [(x, y, z) for x in (a, b_) for y, z in ((s * AY1, DK - 3.0), (s * AY1, DK + 2.4), (s * 53.6, 4.0), (s * 53.6, zr(53.6) + 2.4))])
        hull('popiol', [(x, y, zr(y) + 2.4 + dz) for x in (a + 0.25, b_ - 0.25) for y in (s * (AY1 + 0.6), s * 53.0) for dz in (-0.2, 0.22)])
        for k in range(5):       # the cheek's collision in five steps
            y_a, y_b = AY1 + 9.6 * k / 5, AY1 + 9.6 * (k + 1) / 5
            cbox((a, b_), (s * y_a, s * y_b), (0.0, zr((y_a + y_b) / 2) + 2.5))
        c, y = (a + b_) / 2, s * 54.6
        hull('kamien2', [(c + ax * r, y + ay * r, z) for ax in (-1, 1) for ay in (-1, 1) for r, z in ((1.5, 2.0), (1.3, PAD + 4.6))])
        hull('kamien3', [(c + ax * r, y + ay * r, z) for ax in (-1, 1) for ay in (-1, 1) for r, z in ((1.65, PAD + 4.4), (1.65, PAD + 5.2), (0.3, PAD + 6.6))])
        cbox((c - 1.65, c + 1.65), (y - 1.65, y + 1.65), (0.0, PAD + 5.8))


def pointed(k, n):
    """The arch's inner line, k 0..n from the right springing over the crown to the left one."""
    t = k / n * 2
    u, sg = (t, 1) if t <= 1 else (2 - t, -1)
    a = u * math.radians(66.0)
    r = OP / (1 - math.cos(math.radians(66.0)))
    return sg * (OP - r * (1 - math.cos(a))), SPRING + (CROWN - SPRING) * math.sin(a) / math.sin(math.radians(66.0))


def arch3(y0, y1, keep, top):
    """The pointed barrel between the legs, its ring of lighter stones on both faces."""
    n = 10
    for k in range(n):
        if not keep(k):
            continue
        (xa, za), (xb, zb) = pointed(k, n), pointed(k + 1, n)
        hull('bazalt', [(x, y, z) for y in (y0, y1) for x, z in ((xa, za), (xb, zb), (xa, top), (xb, top))])
        for y, s in ((y0, -1), (y1, 1)):
            hull('kamien3' if k % 2 else 'kamien2', [(x * f, y + s * d, z + g) for x, z in ((xa, za), (xb, zb)) for f, g in ((0.96, -0.08), (1.24, 1.0)) for d in (-0.1, 0.45)])
        cbox((xa, xb), (y0, y1), (min(za, zb), top))


def forest_tower():
    """The tower that stands: two legs, the pointed arch, a closed storey, over it the burnt gallery and the bones of a
    steep roof, 60 studs over the valley."""
    global G
    G = 'wieza'
    y0, y1 = -AY1, -AY0
    for sx in (-1, 1):
        x0, x1 = sorted((sx * OP, sx * AX))
        boxr('bazalt', x0, x1, y0, y1, DK - 0.3, CROWN + 0.6)
        blocks(x0, x1, y0, y1, DK + 0.3, CROWN - 0.2, 20 + sx, ('x+' if sx > 0 else 'x-', 'y-', 'y+'), 0.45, wide=2.6)
        cbox((x0, x1), (y0, y1), (DK, CROWN + 0.6))
        hull('bazalt2', [(sx * x, y, z) for x, z in ((AX - 0.1, DK - 0.2), (AX + 1.0, DK - 0.2), (AX - 0.1, DK + 5.0)) for y in (y0 + 0.6, y1 - 0.6)])
    arch3(y0, y1, lambda k: True, CROWN + 0.6)
    boxr('kamien2', -AX - 0.7, AX + 0.7, y0 - 0.7, y1 + 0.7, CROWN + 0.5, CROWN + 1.4)      # the string course
    for sx in (-1, 1):
        ash(sx * AX - 0.65, sx * AX + 0.65, y0 + 0.5, y1 - 0.5, CROWN + 1.4, 0.35)
    boxr('bazalt', -AX + 0.4, AX - 0.4, y0 + 0.4, y1 - 0.4, CROWN + 1.3, WALL)
    blocks(-AX + 0.4, AX - 0.4, y0 + 0.4, y1 - 0.4, CROWN + 1.6, WALL - 0.3, 31, ('x+', 'y-', 'y+', 'x-'), 0.4)
    cbox((-AX, AX), (y0, y1), (CROWN + 0.5, WALL + 0.8))
    for x in (-5.2, 0.0, 5.2):      # the storey's lights: tall slots, the fire's glow deep in them
        for y, s in ((y0 + 0.4, -1), (y1 - 0.4, 1)):
            hull('kamien3', [(x + a * 1.15, y + s * d, z) for a in (-1, 1) for d in (-0.2, 0.52) for z in (29.6, 33.6)] + [(x, y + s * d, 35.0) for d in (-0.2, 0.52)])
            hull('sadza', [(x + a * 0.68, y + s * d, z) for a in (-1, 1) for d in (-0.2, 0.64) for z in (30.1, 33.3)] + [(x, y + s * d, 34.3) for d in (-0.2, 0.64)])
            if x != 0 or s > 0:
                hull('zar', [(x + a * 0.36, y + s * d, z) for a in (-1, 1) for d in (-0.2, 0.76) for z in (30.1, 30.9)] + [(x + 0.1, y + s * d, 32.2) for d in (-0.2, 0.76)])
    # the gallery: joists out over the walls, a floor, leaning posts, half its boards
    zf = WALL + 0.1
    for k in range(5):
        x = -8.0 + 4.0 * k
        beam('wegiel', (x, y0 - 2.2, zf + 0.6), (x, y1 + 2.2, zf + 0.6), 1.2)
    boxr('wegiel2', -AX - 1.0, AX + 1.0, y0 - 1.5, y1 + 1.5, zf + 1.1, zf + 1.6)
    zf += 1.6
    cbox((-AX - 1.0, AX + 1.0), (y0 - 1.5, y1 + 1.5), (WALL + 0.1, zf))
    for x in (-9.0, 9.4):       # its boarded sides
        cbox((x - 0.45, x + 0.45), (y0 - 1.3, y1 + 1.3), (zf, zf + 3.6))
    cbox((-9.4, 9.8), (y0 - 1.3, y0 - 0.5), (zf, zf + 3.2))
    cbox((-9.4, -2.6), (y1 + 0.5, y1 + 1.3), (zf, zf + 3.0))
    lx, H = 0.7, 7.4
    ya, yb = y0 - 0.9, y1 + 0.9
    for i, x in enumerate((-9.2, -3.1, 3.1, 9.2)):
        for y in (ya, yb):
            if y == yb and i == 2:
                torn((x, y, zf - 0.1), (x + 0.4, y, zf + 4.6), 1.1, seed=i)
            else:
                beam('wegiel', (x, y, zf - 0.1), (x + lx, y, zf + H), 1.15)
    beam('wegiel', (-10.0 + lx, ya, zf + H + 0.4), (10.2 + lx, ya, zf + H + 0.4), 1.2)
    beam('wegiel', (-10.0 + lx, yb, zf + H + 0.4), (-1.6 + lx, yb, zf + H + 0.4), 1.2)
    for x in (-9.2, 9.2):
        beam('wegiel', (x + lx, ya - 1.0, zf + H + 0.5), (x + lx, yb + 1.0, zf + H + 0.5), 1.1)
    P = lambda x, y, z, dx=0.0, dy=0.0: (x + lx * z / H + dx, y + dy, zf + z)
    for xa, xb, y, ha, hb in ((-9.2, -3.1, ya, 4.4, 3.8), (-3.1, 3.1, ya, 3.8, 2.2), (3.1, 9.2, ya, 3.0, 5.2), (-9.2, -3.1, yb, 4.2, 2.4)):
        hull('wegiel2', [P(x, y, z, d) if False else P(x, y, z, 0, d) for x, h in ((xa + 0.5, ha), (xb - 0.5, hb)) for z in (0.0, h) for d in (-0.3, 0.3)])
    for x, h0, h1 in ((-9.2, 4.4, 4.0), (9.2, 5.0, 2.6)):
        hull('wegiel2', [P(x, y, z, d) for y, h in ((ya + 0.5, h0), (yb - 0.5, h1)) for z in (0.0, h) for d in (-0.3, 0.3)])
    # the roof: steep pairs of rafters under a ridge; the west side keeps its shingles, the river's end is gone
    zr, top = zf + H + 0.9, zf + H + 15.6
    for k, y in enumerate((ya - 0.4, ya + 3.4, ya + 7.2, yb + 0.4)):
        apex = (lx, y, top)
        for sx in (-1, 1):
            foot = (lx + sx * 10.4, y, zr - 0.4)
            if sx > 0 and k == 2:
                a, b_ = Vector(foot), Vector(apex)
                torn(a, a.lerp(b_, 0.42), 0.95, seed=40 + k)
            elif sx > 0 and k == 3:
                a, b_ = Vector(foot), Vector(apex)
                torn(a, a.lerp(b_, 0.7), 0.95, seed=40 + k)
            else:
                beam('wegiel', foot, (lx + sx * 0.2, y, top + 0.2), 0.95)
    beam('wegiel', (lx, ya - 2.2, top - 0.2), (lx, yb + 0.6, top - 0.2), 1.0)
    torn((lx, yb + 0.5, top - 0.2), (lx, yb + 3.4, top - 0.5), 0.9, seed=47)
    sl = lambda f, y, o: (lx - 10.4 * (1 - f) - o * 0.82, y, zr - 0.4 + (top - zr + 0.4) * f + o * 0.57)
    for ys, f0, f1, g1 in (((ya - 1.2, ya + 3.6), 0.0, 0.97, 0.9), ((ya + 3.6, ya + 7.4), 0.0, 0.9, 0.62), ((ya + 7.4, yb + 1.0), 0.0, 0.5, 0.22)):
        hull('gont', [sl(f, y, o) for y, fs in ((ys[0], (f0, f1)), (ys[1], (f0, g1))) for f in fs for o in (0.45, 1.0)])
    for f, yy in ((0.3, (ya - 0.8, yb + 0.6)), (0.6, (ya - 0.8, ya + 6.6))):
        beam('wegiel2', sl(f, yy[0], 1.0), sl(f, yy[1], 1.0), 0.6)
    ash(-8.0, -1.5, ya + 1.2, ya + 5.5, zf, 0.6)
    light((0, (y0 + y1) / 2, DK + 5.0), 260)
    # the fire's cracks in the river's face and by the road
    crack('y', y1, 1, [(6.6, 25.5), (7.4, 22.6), (6.0, 20.0), (7.0, 17.4), (6.2, 15.2)], 0.3)
    crack('x', AX, 1, [(-38.6, 24.6), (-39.8, 21.8), (-38.4, 19.2), (-39.4, 16.6)], 0.26)


def split_tower():
    """The twin across the river, split by the fire: the west leg a tooth 47 high with half the arch hanging from it, the
    road's leg down to a stump, burnt posts over both."""
    global G
    G = 'blizniak'
    y0, y1 = AY0, AY1
    # the west leg: three masses, each broken off lower towards the road
    boxr('bazalt', -AX, -OP, y0, y1, DK - 0.3, CROWN + 0.6)
    cbox((-AX, -OP), (y0, y1), (DK, CROWN + 0.6))
    blocks(-AX, -OP, y0, y1, DK + 0.3, CROWN, 61, ('x-', 'y-', 'y+'), 0.45, wide=2.6)
    arch3(y0, y1, lambda k: k >= 6, CROWN + 0.6)
    hull('bazalt', [(x, y, z) for y in (y0, y1) for x, z in ((-AX, CROWN + 0.4), (-1.4, CROWN + 0.4), (-AX, WALL + 1.0), (-4.4, WALL - 1.6), (-2.6, CROWN + 3.2))])
    hull('bazalt', [(x, y, z) for x, y, z in ((-AX, y0 + 0.3, WALL - 1), (-AX, y1 - 0.2, WALL - 1), (-4.9, y0 + 0.3, WALL - 2), (-4.9, y1 - 0.2, WALL - 2),
                                              (-AX, y0 + 0.3, 41.0), (-AX, y1 - 0.2, 47.0), (-6.2, y1 - 0.2, 42.6), (-6.4, y0 + 0.3, 38.4))])
    boxr('kamien2', -AX - 0.6, -2.2, y0 - 0.5, y1 + 0.5, CROWN + 0.6, CROWN + 1.5)
    blocks(-AX, -4.9, y0, y1, CROWN + 1.8, WALL - 2.0, 66, ('y-', 'y+', 'x-'), 0.5, wide=2.2)
    cbox((-AX, -3.6), (y0, y1), (CROWN + 0.6, WALL - 0.4))
    cbox((-AX, -5.6), (y0, y1), (WALL - 0.4, 42.0))
    # the road's leg
    hull('bazalt', [(x, y, z) for x, y, z in ((OP, y0, DK - 0.3), (AX, y0, DK - 0.3), (OP, y1, DK - 0.3), (AX, y1, DK - 0.3),
                                              (OP, y0, 18.6), (AX, y0, 22.4), (OP, y1, 20.4), (AX, y1, 25.6))])
    blocks(OP, AX, y0, y1, DK + 0.3, 18.4, 71, ('x+', 'y-', 'y+'), 0.5, wide=2.6)
    cbox((OP, 6.6), (y0, y1), (DK, 20.4))
    cbox((6.6, AX), (y0, y1), (DK, 22.8))
    ash(OP + 0.6, AX - 0.8, y0 + 1.0, y0 + 5.2, 20.0, 1.3)
    # what is left of its timber storey: three great posts and a rail, black against the sky
    torn((-7.6, y1 - 1.0, 40.0), (-7.0, y1 - 1.4, 55.0), 1.3, tip=3.4, seed=81)
    torn((-6.6, y0 + 1.4, 36.0), (-5.6, y0 + 1.0, 47.6), 1.2, tip=3.0, seed=82)
    torn((7.4, y1 - 1.6, 21.0), (8.4, y1 - 2.0, 35.0), 1.3, tip=3.4, seed=83)
    torn((5.4, y1 - 1.6, 18.0), (5.0, y1 - 1.6, 27.4), 1.1, tip=2.6, seed=84)
    torn((8.1, y1 - 1.8, 29.0), (3.2, y1 - 1.7, 25.0), 0.9, tip=2.0, seed=85)
    crack('y', y0, -1, [(-6.4, 33.4), (-5.4, 30.8), (-6.8, 28.6), (-5.6, 25.4), (-6.8, 22.4), (-6.0, 19.0), (-6.8, 16.0)], 0.4)
    crack('y', y0 - 0.5, -1, [(3.4, 11.0), (4.6, 9.0), (3.2, 7.2), (4.2, 5.4)], 0.32)
    crack('x', AX, 1, [(38.0, 21.0), (39.6, 18.8), (38.2, 16.6), (39.0, 14.4)], 0.3)
    crack('y', y1, 1, [(6.2, 19.0), (7.2, 17.0), (6.0, 14.8)], 0.26)


# ---------------------------------------------------------------- the piers and the great arch
def pier3(yc, seed, whole):
    global G
    G = 'filary'
    top = 10.9 if whole else 8.2
    T = 3.2
    hull('bazalt', [(sx * 7.6, yc + sy * T, z) for sx in (-1, 1) for sy in (-1, 1) for z in (-3.0, top if whole or sx < 0 else top - 2.4)])
    hull('bazalt2', [(sx * (7.6 + e), yc + sy * (T + e), z) for sx in (-1, 1) for sy in (-1, 1) for e, z in ((1.0, -3.0), (0.02, 3.4))])
    for sx in (-1, 1):       # the cutwaters, sharp against the stream, their stepped ash-grey heads
        h = 7.6 if whole or sx < 0 else 5.0
        hull('kamien2', [(sx * 7.3, yc + sy * (T + 0.25), z) for sy in (-1, 1) for z in (-3.0, h)] + [(sx * 12.0, yc, z) for z in (-3.0, h)])
        hull('popiol', [(sx * 7.4, yc + sy * (T - 0.3), z) for sy in (-1, 1) for z in (h - 0.1, h + 0.5)] + [(sx * 11.0, yc, h - 0.1), (sx * 7.4, yc, h + 1.7)])
        for u0, u1, v, up in ((7.0, 8.6, 2.6, 1.2), (8.6, 10.0, 1.8, 0.5), (10.0, 11.5, 0.9, 0.1)):
            cbox((sx * u0, sx * u1), (yc - v, yc + v), (-3.0, h + up))
    blocks(-7.6, 7.6, yc - T, yc + T, 3.4, (top if whole else top - 2.6) - 0.3, seed, ('y-', 'y+'), 0.5)
    if whole:
        boxr('kamien2', -8.0, 8.0, yc - T - 0.4, yc + T + 0.4, top - 0.1, top + 0.8)
        cbox((-8.0, 8.0), (yc - T - 0.3, yc + T + 0.3), (-3.0, top + 0.8))
    else:
        ash(-7.0, 2.4, yc - T + 0.5, yc + T - 0.5, top - 0.75, 1.0)
        cbox((-7.7, 2.4), (yc - T - 0.4, yc + T + 0.4), (-3.0, top - 0.3))
        cbox((2.4, 5.0), (yc - T - 0.4, yc + T + 0.4), (-3.0, top - 1.5))
        cbox((5.0, 7.7), (yc - T - 0.4, yc + T + 0.4), (-3.0, top - 2.1))
    s = 1 if whole else -1
    crack('y', yc + s * T, s, [(-3.6, top - 0.5), (-2.4, 6.6), (-4.0, 5.0), (-3.2, 3.6)] if not whole else [(-3.6, 10.2), (-2.4, 8.2), (-4.0, 6.0), (-3.0, 4.0)], 0.34)
    crack('y', yc + s * T, s, [(4.6, top - 2.4), (5.4, 4.6), (4.4, 3.4)], 0.26)


ARC = lambda y: 14.6 + 23.0 * (1 - (y / 35.5) ** 2)
RX = 7.3


def arch_beams(sx, y0, y1, n):
    """The great arch's chord on side sx from y0 to y1 in n straight timbers, collision in short steps under it."""
    x = sx * RX
    ys = [y0 + (y1 - y0) * k / n for k in range(n + 1)]
    for a, b_ in zip(ys, ys[1:]):
        d = (Vector((x, b_, ARC(b_))) - Vector((x, a, ARC(a)))).normalized() * 0.35
        beam('wegiel', Vector((x, a, ARC(a))) - d, Vector((x, b_, ARC(b_))) + d, 1.9, 1.5)
        for j in range(3):
            q0, q1 = a + (b_ - a) * j / 3, a + (b_ - a) * (j + 1) / 3
            za, zb = sorted((ARC(q0), ARC(q1)))
            cbox((x - 0.75, x + 0.75), (q0, q1), (za - 0.8, zb + 0.8))
    return ys


def great_arch():
    """The forest half of the bridge: two timber arches with their hangers, the deck between them; it breaks off over
    the river. Of the other half: stumps on the split tower, one arch lying from its pier down to the ash."""
    global G
    G = 'luk'
    end = -1.5
    for sx in (-1, 1):
        x = sx * RX
        last = end + (0.0 if sx > 0 else -4.0)
        ys = arch_beams(sx, -34.6, last, 6)
        a = Vector((x, last, ARC(last)))
        t = Vector((0, 1, ARC(last + 1) - ARC(last))).normalized()
        torn(a - t * 0.4, a + t * (6.4 if sx > 0 else 4.4), 1.9, 1.5, tip=4.0, seed=100 + sx)
        # the hangers and the slanting braces between them (all leaning one way: no crossed timbers)
        for k, y in enumerate(ys[1:]):
            beam('wegiel', (x, y, DK - 1.4), (x, y, ARC(y) - 0.5), 0.95)
            cbox((x - 0.48, x + 0.48), (y - 0.48, y + 0.48), (DK, ARC(y) - 0.4))
        for a_, b_ in zip(ys[1:-1], ys[2:]):
            beam('wegiel2', (x, a_ + 0.2, DK + 4.2), (x, b_ - 0.2, ARC(b_) - 1.6), 0.7)
        # the rail
        beam('wegiel2', (x, -34.6, DK + 3.4), (x, ys[-1] + 0.3, DK + 3.4), 0.8)
        beam('wegiel2', (x, -34.6, DK + 1.7), (x, ys[-2], DK + 1.7), 0.55)
        cbox((x - 0.4, x + 0.4), (-34.6, ys[-1] + 0.5), (DK, DK + 3.8))
        # the stringer under it
        beam('wegiel', (x, -34.6, DK - 1.15), (x, end - 1.0, DK - 1.15), 1.5, 1.2)
        torn((x, end - 1.2, DK - 1.15), (x, end + (5.6 if sx > 0 else 2.6), DK - 1.5), 1.5, 1.2, tip=3.0, seed=110 + sx)
    for x in (-2.6, 2.6):
        beam('wegiel', (x, -34.6, DK - 1.1), (x, -4.0, DK - 1.1), 1.2, 1.0)
        torn((x, -4.2, DK - 1.1), (x, 1.6 + x * 0.6, DK - 1.4), 1.2, 1.0, tip=2.6, seed=120 + int(x))
    # overhead ties: only where the arch is high (a gate's lintel over the deck, nothing hangs)
    for y in (-22.0, -11.0):
        beam('wegiel2', (-RX, y, ARC(y) - 0.2), (RX, y, ARC(y) - 0.2), 0.9)
    rr = random.Random(9)
    y, k = -33.5, 0
    while y < -0.6:
        w = rr.uniform(2.3, 2.8)
        k += 1
        f = (y + 34) / 34
        a, b_ = -6.7, 6.7
        if y + w > -2.5:
            a, b_ = -6.7, 2.4
        m = 'drewno' if f < 0.3 and k % 2 else 'wegiel2' if f < 0.7 else ('wegiel', 'wegiel2')[k % 2]
        boxr(m, a + rr.uniform(-0.1, 0.1), b_ + rr.uniform(-0.1, 0.1), y, y + w - 0.14, DK - 0.42, DK)
        if b_ < 6:
            cbox((-6.9, b_), (y, y + w - 0.14), (DK - 1.6, DK))
        else:
            whole = y + w
        y += w
    cbox((-6.9, 6.9), (-34.6, whole - 0.14), (DK - 1.6, DK))
    for sx in (-1, 1):       # great knee braces off the abutment and the pier
        beam('wegiel', (sx * 6.0, -34.0, 4.2), (sx * 6.0, -26.6, 10.8), 1.2)
        beam('wegiel', (sx * 6.0, -15.0, 4.2), (sx * 6.0, -21.0, 10.8), 1.2)
        beam('wegiel', (sx * 6.0, -9.0, 4.2), (sx * 6.0, -3.4, 10.8), 1.2)
        for ya, yb in ((-34.0, -26.6), (-15.0, -21.0), (-9.0, -3.4)):
            cbeam((sx * 6.0, ya, 4.2), (sx * 6.0, yb, 10.8), 0.6, 4)
    # the wastes' half: the arches' stumps, three stringers, a few boards
    for sx, y in ((-1, 21.0), (1, 27.5)):
        x = sx * RX
        n = 2 if sx < 0 else 1
        ys = arch_beams(sx, 34.8, y, n)
        a = Vector((x, y, ARC(y)))
        t = Vector((0, -1, ARC(y - 1) - ARC(y))).normalized()
        torn(a - t * 0.4, a + t * 4.6, 1.9, 1.5, tip=3.2, seed=130 + sx)
        beam('wegiel', (x, y + 0.4, DK - 1.4), (x, y + 0.4, ARC(y) - 0.4), 0.95)
        cbox((x - 0.48, x + 0.48), (y - 0.1, y + 0.9), (DK, ARC(y) - 0.4))
        torn((x, 34.8, DK - 1.15), (x, y - 3.4, DK - 1.3), 1.5, 1.2, tip=2.6, seed=140 + sx)
        beam('wegiel', (sx * 6.0, 34.2, 4.2), (sx * 6.0, 28.4, 10.8), 1.2)
        cbeam((sx * 6.0, 34.2, 4.2), (sx * 6.0, 28.4, 10.8), 0.6, 4)
    torn((-2.4, 34.8, DK - 1.1), (-2.4, 23.0, DK - 1.2), 1.2, 1.0, seed=151)
    torn((2.6, 34.8, DK - 1.1), (2.6, 27.0, DK - 1.2), 1.2, 1.0, seed=152)
    for k, (y, a, b_) in enumerate(((32.2, -6.7, 6.7), (29.72, -6.7, 6.5), (27.2, -6.8, 3.4), (24.7, -6.6, -1.6))):
        boxr('wegiel2' if k % 2 else 'wegiel', a, b_, y, min(y + 2.35, 33.5), DK - 0.42, DK)
    cbox((-6.9, 6.9), (29.7, 34.6), (DK - 1.6, DK))
    cbox((-6.9, 3.4), (27.2, 29.7), (DK - 1.6, DK))
    cbox((-6.9, -1.6), (24.7, 27.2), (DK - 1.6, DK))


def fallen():
    """The fallen half: one arch's crown lies from the broken pier down to the ash on the road's side, two stringers and a
    slab of the deck in the river."""
    global G
    G = 'runiete'
    A = [Vector(p) for p in ((5.6, 10.6, 9.4), (6.4, 16.4, 10.6), (6.9, 22.4, 7.6), (7.1, 27.4, 1.2))]
    for a, b_ in zip(A, A[1:]):
        d = (b_ - a).normalized() * 0.35
        beam('wegiel', a - d, b_ + d, 1.9, 1.5)
    torn(A[0], A[0] + Vector((-2.2, -5.0, -1.2)), 1.9, 1.5, tip=3.2, seed=161)
    cbeam(A[0], A[0] + Vector((-1.7, -3.8, -0.9)), 0.7, 5)
    for p, q in ((A[1], (6.6, 16.9, 0.8)), (A[2], (6.3, 21.4, 0.8))):
        beam('wegiel', p, q, 1.0)
        cbox((min(p[0], q[0]) - 0.5, max(p[0], q[0]) + 0.5), (min(p[1], q[1]) - 0.6, max(p[1], q[1]) + 0.6), (0.0, p[2]))
    for a, b_ in zip(A, A[1:]):
        for j in range(4):
            p, q = a.lerp(b_, j / 4), a.lerp(b_, (j + 1) / 4)
            cbox((min(p.x, q.x) - 0.7, max(p.x, q.x) + 0.7), (min(p.y, q.y), max(p.y, q.y)), (round(max(0.0, min(p.z, q.z) - 0.9), 2), round(max(p.z, q.z) + 0.8, 2)))
    # in the river, under the gap
    for k, (a, b_, em) in enumerate((((-5.6, 9.2, 8.6), (-3.0, -4.0, -0.6), False), ((3.2, 9.4, 6.2), (6.4, -3.4, -0.4), False))):
        beam('wegiel', a, b_, 1.4, 1.2)
        cbeam(a, b_, 0.55, 14)
    hull('wegiel2', [(x, y, z + dz) for x, y, z in ((-5.4, -4.4, 0.3), (4.6, -6.0, 0.4), (5.6, -0.6, 2.2), (-4.4, 1.0, 2.0)) for dz in (-1.4, -0.6)])
    cbox((-5.0, 5.2), (-5.4, -2.7), (-1.6, 0.4))
    cbox((-4.8, 5.4), (-2.7, 0.4), (-1.6, 1.2))


# ---------------------------------------------------------------- the ford
SLABS = [  # middle x, y, half x, half y, turn, top
    (20.6, -6.2, 5.0, 3.3, 4.0, 1.66), (32.4, -6.0, 6.0, 3.4, -3.0, 1.6),
    (25.8, 1.0, 6.2, 3.3, -2.0, 1.7), (37.4, 1.2, 4.6, 3.2, 4.0, 1.62),
    (20.4, 8.0, 5.2, 3.2, -4.0, 1.72), (32.2, 8.2, 6.0, 3.2, 2.0, 1.78)]
SILL = (14.6, 42.4, -9.6, 11.6, 0.62)     # the submerged sill they lie on


def ford3():
    global G
    G = 'brod'
    x0, x1, y0, y1, z = SILL
    hull('brod2', [(x, y, zz) for x, y in ((x0, y0 + 2), (x0 + 1.6, y0), (x1 - 1.6, y0), (x1, y0 + 2), (x1, y1 - 2), (x1 - 1.6, y1), (x0 + 1.6, y1), (x0, y1 - 2)) for zz in (-2.4, z)])
    cbox((x0, x1), (y0, y1), (-2.4, z))
    rr = random.Random(12)
    for x, y, hx, hy, rz, top in SLABS:
        with place((x, y, 0), rz=math.radians(rz)):
            c = [rr.uniform(0.4, 0.9) for _ in range(8)]
            P = [(-hx + c[0], -hy), (hx - c[1], -hy), (hx, -hy + c[2]), (hx, hy - c[3]), (hx - c[4], hy), (-hx + c[5], hy), (-hx, hy - c[6]), (-hx, -hy + c[7])]
            hull('kamien2', [(u * 1.03, v * 1.04, zz) for u, v in P for zz in (z - 0.4, top - 0.34)])
            hull('brod', [(u, v, top - 0.4) for u, v in P] + [(u * 0.965, v * 0.94, top) for u, v in P])
        cbox((x - hx * 1.02, x + hx * 1.02), (y - hy * 1.03, y + hy * 1.03), (0.0, top), rz)
    # the pylons that show the ford from both banks: dark basalt, a broad lamp under a cap
    for x, y, zg in ((12.3, -19.6, 1.7), (48.0, -14.4, 1.6), (10.2, 18.6, 1.6), (46.2, 16.4, 1.5)):
        pylon(x, y, zg)


def pylon(x, y, z):
    sq = lambda r, zz: [(x + a * r, y + b * r, zz) for a in (-1, 1) for b in (-1, 1)]
    hull('bazalt2', sq(1.7, z - 1.2) + sq(1.45, z + 1.0))
    hull('bazalt', sq(1.15, z + 0.9) + sq(0.85, z + 6.6))
    hull('kamien3', sq(1.35, z + 6.5) + sq(1.35, z + 7.1))
    hull('ogien', sq(0.72, z + 7.0) + sq(0.72, z + 8.7))
    for a in (-1, 1):
        for b in (-1, 1):
            boxr('metal', x + a * 0.95 - 0.17, x + a * 0.95 + 0.17, y + b * 0.95 - 0.17, y + b * 0.95 + 0.17, z + 7.0, z + 8.8)
    hull('bazalt2', sq(1.6, z + 8.7) + sq(1.6, z + 9.1) + [(x, y, z + 11.0)])
    cbox((x - 1.5, x + 1.5), (y - 1.5, y + 1.5), (0.0, z + 1.0))
    cbox((x - 1.05, x + 1.05), (y - 1.05, y + 1.05), (0.0, z + 9.1))
    light((x, y, z + 7.8), 420, (1.0, 0.72, 0.4))
    LAMPS.append((x, y, z + 7.8))


# ---------------------------------------------------------------- the banks: few and large
def columns(x, y, z, seed, items):
    """A stand of six-sided basalt columns: (dx, dy, radius, height)."""
    rr = random.Random(seed)
    for k, (dx, dy, r, h) in enumerate(items):
        with place((x + dx, y + dy, z - 1.6), rz=rr.uniform(0, 1), rx=rr.uniform(-0.05, 0.05), ry=rr.uniform(-0.05, 0.05)):
            cyl('bazalt2' if k % 2 else 'bazalt', (0, 0, 0), r, h + 1.6, 6, r * 0.9)
            cyl('popiol', (0, 0, h + 1.5), r * 0.78, 0.4, 6, r * 0.45)
        ccyl(round(x + dx, 2), round(y + dy, 2), round(r * 0.93, 2), (0.0, round(z + h, 2)))


def tree(x, y, z, s, seed):
    rr = random.Random(seed)
    top = Vector((x + 0.9 * s, y + 0.6 * s, z + 8.0 * s))
    limb('wegiel', (x, y, z - 1.2), top, 1.15 * s, 0.62 * s, 6)
    limb('wegiel', top - Vector((0, 0, 0.4)), top + Vector((-1.4, 1.0, 7.0)) * s, 0.6 * s, 0.06, 5)
    limb('wegiel', top - Vector((0.1, 0, 1.6)) * s, top + Vector((3.6, -0.8, 4.0)) * s, 0.5 * s, 0.05, 5)
    limb('wegiel2', Vector((x, y, z)).lerp(top, 0.55), Vector((x, y, z)).lerp(top, 0.55) + Vector((-3.4, -1.0, 3.6)) * s, 0.42 * s, 0.05, 5)
    ccyl(x + 0.3, y + 0.2, round(1.0 * s, 2), (0.0, round(z + 7.5 * s, 2)))


def banks3():
    global G
    G = 'brzegi'
    columns(12.6, -28.6, 1.9, 1, ((0, 0, 1.9, 7.6), (-2.9, 1.0, 1.7, 5.2), (-0.6, -3.0, 1.6, 4.0)))
    columns(50.2, -25.6, 2.1, 2, ((0, 0, 2.1, 9.4), (3.2, -1.2, 1.8, 6.2), (1.0, 3.2, 1.7, 4.4)))
    columns(10.3, 47.6, 2.0, 3, ((0, 0, 1.8, 6.6), (-1.0, 3.0, 1.5, 4.2)))
    tree(47.6, 27.0, 1.8, 1.35, 5)
    # the last coals of the fallen timbers, close under the bridge
    for k, (x, y, z) in enumerate(((9.6, 24.8, 1.9), (-1.4, 27.6, 2.1), (5.2, -27.2, 2.2))):
        for j in range(3):
            a = k + j * 2.1
            rock('zar' if j == 0 else 'wegiel', (x + 1.0 * math.cos(a), y + 1.0 * math.sin(a), z + 0.1), (0.9, 0.75, 0.7), 300 + k * 7 + j, 8)
        light((x, y, z + 1.2), 60)


def model_v02():
    abutment3(-1, 85)
    abutment3(1, 87)
    forest_tower()
    split_tower()
    pier3(-12.0, 81, True)
    pier3(12.0, 83, False)
    great_arch()
    fallen()
    ford3()
    banks3()


SHOTS = [
    ((17.0, -112.0, 12.0), (14.0, -30.0, 24.0), 19, 'PERSP'),     # (1) the road's view from the forest
    ((41.0, -34.0, 10.0), (6.0, 6.0, 15.0), 18, 'PERSP'),         # (2) at the ford
    ((50.0, 96.0, 12.0), (12.0, 10.0, 20.0), 19, 'PERSP'),        # (3) from the wastes
    ((86.0, -64.0, 70.0), (8.0, -2.0, 10.0), 26, 'PERSP'),        # (4) from above
]


def context_v02():
    global G
    G = 'ctx'
    d = json.load(open(os.path.join(HERE, 'teren_v03.json')))
    rows, X, Y, st = d['rows'], d['x'], d['y'], d['step']
    for j in range(len(rows) - 1):
        for i in range(len(rows[0]) - 1):
            q = [(X + (i + a) * st, Y + (j + b) * st, rows[j + b][i + a]) for a, b in ((0, 0), (1, 0), (1, 1), (0, 1))]
            hi, lo = max(p[2] for p in q), min(p[2] for p in q)
            face('c_rock' if hi - lo > 2.2 else 'c_gr' if hi < 9 else 'c_gr2', q)
    face('c_wat', [(-24, -12, 1.0), (84, -12, 1.0), (84, 8, 1.0), (-24, 8, 1.0)])
    H = lambda x, y: rows[round((y - Y) / st)][round((x - X) / st)]
    for x, y in ((24.0, -90.0), (31.0, -40.0), (25.8, 1.0), (31.0, 46.0)):
        with place((x, y, 1.7 if abs(y) < 8 else H(x, y)), rz=0.3), scaled(1 / 1.3):
            for w, h, dz in ((2, 2, 1), (3.2, 2, 3), (1.4, 1.2, 4.6)):
                box('c_red', (0, 0, dz), (w, 1.1, h))


CTX.update({'c_gr': '#7C7773', 'c_gr2': '#5A5450', 'c_rock': '#4A4543', 'c_wat': '#2A5A5C'})
ALLPAL.update(CTX)


main()
