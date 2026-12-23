"""miasto.zejscia (R19): the ways down between the terraces. Two versions of five models each and their mix, v3.

    python3 build.py [v1|v2|v3]  -> <v>_schody, _balustrada_krolewska, _balustrada_zachodnia, _slup, _nawierzchnia .glb
                                 and budzet_<v>.txt (verify.py checks them, scene.py renders)

v1  worn steps between full stone parapets, ball lanterns on the posts, stone bowls of herbs; the ramps get stout
    stone balusters and a street of setts with hollow wheel tracks.
v2  steps with a kerb stone and setts behind it between stone troughs that climb in tiers, clipped hedges and lavender
    in them, iron fire baskets on the posts; the ramps get a low wall with a hedge and flags with cleats across.
v3  the stairs and posts of v2 with the balustrades and paving of v1; a threshold for the ramps' feet (_prog).

Axes: 1 unit = 1 stud, Z up. Stairs: pivot = middle of the first riser's foot, up towards +Y; the steps are the
generator's (Structures.ramps: 23 of 28 / 23 by 9 / 23). Balustrades: along X, up towards +X, z 0 = the paving at the
middle, both faces finished (one model serves both sides of a ramp). Paving: up towards +Y, laid flat, top at z 0.
Meshes `zej_<material>__<Roblox>`.
"""
import bpy, bmesh, math, os, random, sys
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'mur'))
import kit                 # noqa: E402

# the stone of miasto/mur v2 and miasto/mur-oporowy v3
kit.MATS.update({
    'k_dark': ('5E5C59', 'Slate', 0.95), 'k_mid': ('817E79', 'Slate', 0.93), 'k_light': ('8E8B85', 'Slate', 0.92),
    'zaciek_c': ('625E58', 'Slate', 0.97), 'mech_c': ('36522E', 'Grass', 1.0), 'ziemia': ('352B22', 'Ground', 1.0),
    'mech_d': ('2E4627', 'Grass', 1.0), 'ziele': ('566A49', 'Grass', 1.0), 'lawenda': ('6A5E82', 'SmoothPlastic', 0.95),
    'zywoplot': ('2C4530', 'Grass', 1.0), 'zywoplot_l': ('46663F', 'Grass', 1.0),
})
NS, RUN, RISE, W = 23, 28.0, 9.0, 6.0          # steps, length, climb, half width
T, R, K = RUN / NS, RISE / NS, RISE / RUN
LIMIT = {'schody': 3500, 'balustrada_krolewska': 350, 'balustrada_zachodnia': 350, 'slup': 400, 'nawierzchnia': 500, 'prog': 120}
HEDGE = {k: kit.MATS[k] for k in ('zywoplot', 'zywoplot_l')}
ROYAL = 9.833              # v3: posts every 20 2/3 on the Royal Ramp, two balustrades between them, 0.5 off the posts' axes
SLOPE = {'krolewska': 9 / 66, 'zachodnia': 9 / 50}
GAP = 0.09
LIGHTS = []                # the flames' and lanterns' middles of the last model (scene.py)


# ---------------------------------------------------------------- 2D polygons
def area(p):
    return sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(p, p[1:] + p[:1])) / 2


def clean(p, d=1e-4):
    out = []
    for q in p:
        if not out or math.dist(q, out[-1]) > d:
            out.append(q)
    if len(out) > 1 and math.dist(out[0], out[-1]) <= d:
        out.pop()
    return out if len(out) >= 3 and abs(area(out)) > 1e-4 else []


def half(p, a, b):
    """Convex p, the part left of the line a -> b."""
    dx, dz = b[0] - a[0], b[1] - a[1]
    f = lambda q: dx * (q[1] - a[1]) - dz * (q[0] - a[0])
    out = []
    for q, r in zip(p, p[1:] + p[:1]):
        u, v = f(q), f(r)
        if u >= 0:
            out.append(q)
        if (u >= 0) != (v >= 0):
            t = u / (u - v)
            out.append((q[0] + (r[0] - q[0]) * t, q[1] + (r[1] - q[1]) * t))
    return clean(out)


def rect(a, b, c, d):
    return [(a, c), (b, c), (b, d), (a, d)]


def cuts(rng, a, b, n, j=0.22):
    return [a] + [a + (b - a) * (i + rng.uniform(-j, j)) / n for i in range(1, n)] + [b]


# ---------------------------------------------------------------- faces along Y (the stairs' sides)
def side(g, key, x, nx, pts, off=0.0):
    """Outline (y, z) on the plane x that looks towards nx (+1 / -1); off: a number or f(y, z)."""
    if len(pts) < 3:
        return
    p = pts if (area(pts) > 0) == (nx > 0) else pts[::-1]
    d = off if callable(off) else (lambda y, z: off)
    g.poly(key, [(x + nx * d(y, z), y, z) for y, z in p])


class Face:
    """Coursed stones on a side face, kept for the damp stains laid over them."""
    def __init__(self, g, rng, x, nx):
        self.g, self.rng, self.x, self.nx, self.st = g, rng, x, nx, []

    def stones(self, courses, y0, y1, w, lines, dark=0.3, light=0.8, damp=None, holes=()):
        """courses: z boundaries; w: mean stone length; lines: (a, b) the stones stay left of; damp: z below which
        they are dark; holes: (y0, y1) hidden behind a pier."""
        r, prev = self.rng, []
        for za, zb in zip(courses, courses[1:]):
            n = max(2, round((y1 - y0) / w * r.uniform(0.9, 1.1)))
            for _ in range(40):
                c = cuts(r, y0, y1, n, 0.27)
                if all(abs(a - b) > 0.3 for a in c[1:-1] for b in prev):
                    break
            prev = c
            last = None
            for a, b in zip(c, c[1:]):
                q = lambda: r.uniform(0, 0.05)
                p = [(a + GAP / 2 + q(), za + GAP / 2 + q()), (b - GAP / 2 - q(), za + GAP / 2 + q()), (b - GAP / 2 - q(), zb - GAP / 2 - q()), (a + GAP / 2 + q(), zb - GAP / 2 - q())]
                if any(h0 <= a and b <= h1 for h0, h1 in holes):
                    continue
                for la, lb in lines:
                    p = half(p, la, lb) if p else p
                if not p or area(p) < 0.03:
                    continue
                t = r.random()
                key = 'k_dark' if t < dark else 'k_light' if t > light else 'k_mid'
                if key == last and r.random() < 0.6:
                    key = 'k_mid' if key != 'k_mid' else 'k_dark'
                if damp is not None and zb < damp + 0.4:
                    key = 'k_dark'
                last = key
                o, ty, tz = r.uniform(0.07, 0.12), r.uniform(-0.03, 0.03) / max(1, b - a), r.uniform(-0.02, 0.03)
                cy, cz = (a + b) / 2, (za + zb) / 2
                f = lambda y, z, o=o, ty=ty, tz=tz, cy=cy, cz=cz: o + ty * (y - cy) + tz * (z - cz)
                side(self.g, key, self.x, self.nx, p, f)
                if key != 'k_dark':
                    self.st.append((p, f))

    def stain(self, y, z, ln, w=0.9, m=1):
        """Damp running down to one side in a blunt uneven end, cut at the joints."""
        r = self.rng
        j = lambda a: a + r.uniform(-0.04, 0.04)
        head = K * w / ln * m            # the head follows the coping's slope
        for p in ([(-0.45, -0.45 * head), (0.45, 0.45 * head), (0.47, j(-0.4)), (0.31, j(-0.72)), (0.24, -1.0), (0.06, j(-0.93)), (0.0, j(-0.6)), (-0.27, j(-0.5)), (-0.4, -0.2)],):
            q = [(y + m * a * w, z + b * ln) for a, b in p]
            q = q if area(q) > 0 else q[::-1]
            for st, f in self.st:
                s = q
                for a, b in zip(st, st[1:] + st[:1]):
                    s = half(s, a, b) if s else s
                if s and area(s) > 0.03:
                    side(self.g, 'zaciek_c', self.x, self.nx, s, lambda y, z, f=f: f(y, z) + 0.02)


# ---------------------------------------------------------------- shared parts
def newell(p):
    """Normal of a polygon that may be concave."""
    n = Vector((0, 0, 0))
    for a, b in zip(p, p[1:] + p[:1]):
        n += Vector(a).cross(Vector(b))
    return n


def ring(cx, cy, hx, hy):
    return [(cx - hx, cy - hy), (cx + hx, cy - hy), (cx + hx, cy + hy), (cx - hx, cy + hy)]


def frustum(g, key, cx, cy, h0, h1, z0, z1, top=False):
    kit.prism(g, key, ring(cx, cy, *h0), z0, z1, caps=(False, top), prof_top=ring(cx, cy, *h1))


def pier(g, rng, cx, cy, h, zs, damp=0):
    """Square stone pier: one block a course over a whole mortar core; h = half width. zs: course boundaries."""
    frustum(g, 'fuga', cx, cy, (h - 0.07, h - 0.07), (h - 0.07, h - 0.07), zs[0], zs[-1])
    last = None
    for i, (a, b) in enumerate(zip(zs, zs[1:])):
        key = 'k_dark' if i < damp else rng.choice([k for k in ('k_mid', 'k_mid', 'k_light', 'k_dark') if k != last])
        last = key
        e, f = rng.uniform(-0.03, 0.02), rng.uniform(-0.03, 0.02)
        frustum(g, key, cx + rng.uniform(-0.015, 0.015), cy, (h + e, h + f), (h + e - 0.02, h + f - 0.02), a + (GAP / 2 if i else 0), b - (GAP / 2 if i < len(zs) - 2 else 0))


def ball(g, key, c, z, r, n=8, m=5):
    P = lambda i, j: (c[0] + r * math.sin(math.pi * j / m) * math.cos(2 * math.pi * i / n), c[1] + r * math.sin(math.pi * j / m) * math.sin(2 * math.pi * i / n), z - r * math.cos(math.pi * j / m))
    for j in range(m):
        for i in range(n):
            q = [P(i, j), P(i + 1, j), P(i + 1, j + 1), P(i, j + 1)]
            g.poly(key, [q[0], q[2], q[3]] if j == 0 else [q[0], q[1], q[2]] if j == m - 1 else q)


def slab_cap(g, cx, cy, h, z, key='k_light', top=0.42, t=0.3, neck=0.69):
    """Moulded cap of a pier: a hollow under a slab of half width h, a weathered top."""
    frustum(g, 'k_dark', cx, cy, (neck, neck), (h, h), z, z + 0.22)
    frustum(g, key, cx, cy, (h, h), (h, h), z + 0.22, z + 0.22 + t)
    frustum(g, key, cx, cy, (h, h), (top, top), z + 0.22 + t, z + 0.47 + t, top=True)
    return z + 0.47 + t


def flame(g, cx, cy, z, h, r, lean, n=6, mid=True, a0=0.0):
    """A tongue of fire: a round belly low down, drawn out to a tip that curls over towards lean."""
    L = Vector((lean[0], lean[1]))
    prof = [(0.0, 0.66, 0.0), (0.24, 1.0, 0.0), (0.5, 0.78, 0.1), (0.77, 0.36, 0.5)] if mid else [(0.0, 0.66, 0.0), (0.32, 1.0, 0.15), (0.68, 0.55, 0.45)]
    rings = [[(cx + L.x * o + r * q * math.cos(a0 + 2 * math.pi * i / n), cy + L.y * o + r * q * math.sin(a0 + 2 * math.pi * i / n), z + h * t) for i in range(n)] for t, q, o in prof]
    for a, b in zip(rings, rings[1:]):
        for i in range(n):
            j = (i + 1) % n
            g.poly('ogien', [a[i], a[j], b[j], b[i]])
    for i in range(n):
        g.poly('ogien', [rings[-1][i], rings[-1][(i + 1) % n], (cx + L.x, cy + L.y, z + h)])


def post(g, rng, cx, cy, z0, deep=0.6, fire=False, base=True, v3=False):
    """The lantern post: 1.8 square, about 6 high. fire: an iron fire basket (v2) instead of the ball."""
    h = 0.7
    if base:
        frustum(g, 'k_dark', cx, cy, (0.9, 0.9), (0.9, 0.9), z0 - deep, z0 + 0.5)
        frustum(g, 'k_dark', cx, cy, (0.9, 0.9), (h, h), z0 + 0.5, z0 + 0.78)
    top = 3.35 if fire else 3.7
    zs = [z0 + 0.7, z0 + 1.75, z0 + (2.55 if fire else 2.75), z0 + top]
    pier(g, rng, cx, cy, h, zs)
    z = slab_cap(g, cx, cy, 0.9, z0 + top)
    c = (cx, cy)
    C = lambda r, a=0.0, n=8: kit.circle(cx, cy, r, n, a)
    if not fire:
        kit.prism(g, 'metal', C(0.24, n=6), z - 0.08, z + 0.42, caps=(False, False), prof_top=C(0.55, n=6))
        zb = z + 0.72
        ball(g, 'ogien', c, zb, 0.64)
        for k in range(3):          # leaves of the iron cup, up to the ball's middle
            a = 2 * math.pi * k / 3 + 0.5
            u, t = (math.cos(a), math.sin(a)), (-math.sin(a), math.cos(a))
            p = lambda r, s, zz: (cx + u[0] * r + t[0] * s, cy + u[1] * r + t[1] * s, zz)
            A, B, D, E_ = p(0.6, -0.17, z + 0.26), p(0.6, 0.17, z + 0.26), p(0.7, 0, zb + 0.16), p(0.46, 0, z + 0.3)
            for f in ((A, B, D), (B, E_, D), (E_, A, D)):
                g.poly('metal', list(f))
        kit.prism(g, 'metal', C(0.46), zb + 0.42, zb + 0.5, caps=(True, False), prof_top=C(0.5))
        kit.cone(g, 'metal', c, 0.5, zb + 0.5, zb + 0.82)
        kit.cone(g, 'metal', c, 0.1, zb + 0.74, zb + 1.12, n=4)
        LIGHTS.append((cx, cy, zb))
    else:
        kit.prism(g, 'metal', C(0.3, n=6), z - 0.08, z + 0.16, caps=(False, True), prof_top=C(0.2, n=6))
        kit.prism(g, 'metal', C(0.13, n=6), z + 0.1, z + 0.5, caps=(False, False), prof_top=C(0.2, n=6))
        kit.prism(g, 'metal', C(0.2, n=6), z + 0.45, z + 0.8, caps=(True, False), prof_top=C(0.55, n=6))
        kit.prism(g, 'metal', C(0.54, n=6), z + 0.75, z + 0.78)
        for k in range(6):          # the basket's staves: upright, no hoop across them
            a = 2 * math.pi * k / 6
            u = (math.cos(a), math.sin(a))
            kit.obox(g, 'metal', (cx + u[0] * 0.56, cy + u[1] * 0.56), (-u[1], u[0]), 0.09, 0.035, z + 0.66, z + 1.3, skip=('b',), top_scale=0.45)
        if v3:                      # one tongue in the middle, three stout ones leaning out over the rim
            flame(g, cx, cy, z + 0.75, 1.2, 0.38, (0.17, -0.1), n=5)
            for a, hh, q in ((0.35, 0.86, 0.3), (2.5, 0.74, 0.28), (4.5, 0.8, 0.3)):
                u = (math.cos(a), math.sin(a))
                flame(g, cx + u[0] * 0.23, cy + u[1] * 0.23, z + 0.75, hh, q, (u[0] * 0.3, u[1] * 0.3), n=4, mid=False, a0=a)
            LIGHTS.append((cx, cy, z + 1.4))
            return z
        for dx, dy, hh, r in ((0, 0, 1.5, 0.42), (0.2, 0.14, 1.0, 0.26), (-0.18, 0.12, 1.15, 0.26), (0.02, -0.24, 0.85, 0.24)):
            kit.cone(g, 'ogien', (cx + dx, cy + dy), r, z + 0.75, z + 0.75 + hh, n=5, a0=dx * 9)
        LIGHTS.append((cx, cy, z + 1.4))
    return z


def spike(g, key, x, y, z0, z1, r, lean=(0.0, 0.0), n=3, a0=0.0):
    """A thin closed bud: widest at a third of its height."""
    zm = z0 + (z1 - z0) * 0.38
    m = [(x + lean[0] * 0.38 + r * math.cos(a0 + 2 * math.pi * i / n), y + lean[1] * 0.38 + r * math.sin(a0 + 2 * math.pi * i / n), zm) for i in range(n)]
    for i in range(n):
        a, b = m[i], m[(i + 1) % n]
        g.poly(key, [a, b, (x + lean[0], y + lean[1], z1)])
        g.poly(key, [b, a, (x, y, z0)])


def herbs(g, rng, cx, cy, z, rx, ry, n=7, tall=1.2, mound=True):
    """A cushion of sage with lavender standing out of it."""
    if mound:
        m = 7
        pts = [(cx + rx * rng.uniform(0.88, 1.12) * math.cos(2 * math.pi * i / m), cy + ry * rng.uniform(0.88, 1.12) * math.sin(2 * math.pi * i / m), z + rng.uniform(0.12, 0.3)) for i in range(m)]
        lo = [(cx + rx * 0.7 * math.cos(2 * math.pi * i / m), cy + ry * 0.7 * math.sin(2 * math.pi * i / m), z - 0.1) for i in range(m)]
        t = (cx + rng.uniform(-0.1, 0.1), cy + rng.uniform(-0.1, 0.1), z + tall * 0.45)
        for i in range(m):
            j = (i + 1) % m
            g.poly('ziele', [pts[i], pts[j], t])
            g.poly('mech_c', [lo[i], lo[j], pts[j], pts[i]])
    for i in range(n):
        a = 2 * math.pi * (i + rng.uniform(-0.3, 0.3)) / n
        q = rng.uniform(0.25, 0.85)
        x, y = cx + rx * q * math.cos(a), cy + ry * q * math.sin(a)
        ln = (0.35 * q * math.cos(a), 0.35 * q * math.sin(a))
        spike(g, 'lawenda' if i % 3 != 2 else 'ziele', x, y, z + 0.05, z + tall * rng.uniform(0.75, 1.1), rng.uniform(0.11, 0.16), ln, a0=a)


def moss_flat(g, rng, x, y, z, w, d, sx):
    """Moss in the corner of a step against the parapet: grows from the wall (at x, inwards by sx) along the riser."""
    j = lambda a: a * rng.uniform(0.7, 1.2)
    p = [(x, y), (x + sx * j(w), y), (x + sx * j(w * 0.6), y - j(d * 0.45)), (x + sx * j(w * 0.3), y - j(d * 0.6)), (x, y - j(d))]
    if area(p) < 0:
        p = p[::-1]
    g.poly('mech_c', [(a, b, z) for a, b in p])


def moss_edge(g, rng, P, a, b, tongue=0.3, n=6):
    """Moss along a weathered edge from a to b: P(l, t, d) = the point at l, t down the slope (0..1), d hanging below its
    lower edge. Ragged, with a tongue or two over the edge."""
    ls = [a + (b - a) * i / n for i in range(n + 1)]
    lo = [0.35] + [rng.choice((0.45, 0.65, 1.0, 1.0)) * rng.uniform(0.85, 1.0) for _ in range(n - 1)] + [0.3]
    j = [l + (rng.uniform(-0.3, 0.3) * (b - a) / n if 0 < i < n else 0) for i, l in enumerate(ls)]
    g.poly('mech_c', [P(l, 0.06 + 0.1 * (i % 2), 0) for i, l in enumerate(ls)][::-1] + [P(l, t, 0) for l, t in zip(j, lo)])
    for i in rng.sample(range(1, n - 1), n // 3):
        p, q = j[i], j[i + 1]
        g.poly('mech_c', [P(p, 0.93, 0), P(p + (q - p) * rng.uniform(0.25, 0.7), 1.0, tongue * rng.uniform(0.6, 1.2)), P(q, 0.93, 0)])


def wear(x):
    """How deep the feet have hollowed the front edge at x: two trodden lanes, the edges nearly whole."""
    return 0.075 * math.exp(-((abs(x) - 1.7) / 1.5) ** 2) + 0.01


# ---------------------------------------------------------------- stairs
XI, XO = 6.27, 7.53            # the parapets' core: inner and outer face
C0 = 3.2                       # the coping's top over z = K y
TOP_Y = 29.2
ZG = -1.5                      # foot of the outer walls


def apart(rng, a, b, ns, j, prev, gap=0.3):
    """cuts() whose joints keep at least gap from every joint in prev."""
    best = (-1, None)
    for _ in range(4000):
        c = cuts(rng, a, b, rng.choice(ns), j)
        d = min([abs(x - y) for x in c[1:-1] for y in prev] + [9])
        best = max(best, (d, c))
        if d >= gap + 0.02:
            break
    assert best[0] >= gap, best
    return best[1]


def steps(g, rng, setts, v3=False):
    sill = cuts(rng, -6.0, 6.0, 4, 0.2) if v3 else []
    below = sill[1:-1]          # the joints of the row in front
    for k in range(1, NS + 1):
        y0, y1, z = (k - 1) * T, k * T, k * R
        g.poly('fuga', [(-6.25, y0 + 0.07, z - R - 0.1), (6.25, y0 + 0.07, z - R - 0.1), (6.25, y0 + 0.07, z - 0.09), (-6.25, y0 + 0.07, z - 0.09)])
        g.poly('fuga', [(-6.25, y0 + 0.07, z - 0.09), (6.25, y0 + 0.07, z - 0.09), (6.25, y1 + 0.07, z - 0.05), (-6.25, y1 + 0.07, z - 0.05)])
        band = k in (1, 12, NS)
        c = cuts(rng, -6.2, 6.2, rng.choice((3, 4)) if setts else rng.choice((4, 4, 5)), 0.2)
        if v3:
            c = apart(rng, -6.2, 6.2, (3, 4), 0.3, below)
            kerb = c[1:-1]
        yb = y0 + 0.5 if setts else y1 + 0.04
        last = None
        for i, (a, b) in enumerate(zip(c, c[1:])):
            m = abs(a + b) / 2
            t = rng.random() + (0.22 if m < 3 else -0.2)
            key = 'k_light' if t > 0.92 else 'k_dark' if t < 0.3 else 'k_mid'
            if band:
                key = 'k_light' if i % 2 else 'k_mid'
            elif key == last:
                key = {'k_mid': 'k_dark' if m > 3 else 'k_light', 'k_dark': 'k_mid', 'k_light': 'k_mid'}[key]
            last = key
            a, b = a + 0.03, b - 0.03
            wa, wb, j = z - wear(a), z - wear(b), rng.uniform(-0.012, 0.008)
            f = rng.uniform(-0.03, 0.02)
            g.poly(key, [(a, y0 + f, z - R - 0.03), (b, y0 + f, z - R - 0.03), (b, y0 + f, wb - 0.08), (a, y0 + f, wa - 0.08)])
            g.poly(key, [(a, y0 + f, wa - 0.08), (b, y0 + f, wb - 0.08), (b, y0 + f + 0.1, wb + j), (a, y0 + f + 0.1, wa + j)])
            zb = z + j * 0.5 if not setts else z - 0.01
            g.poly(key, [(a, y0 + f + 0.1, wa + j), (b, y0 + f + 0.1, wb + j), (b, yb, zb), (a, yb, zb)])
        if setts:
            c = cuts(rng, -6.2, 6.2, 6, 0.25)
            if v3:
                c = apart(rng, -6.2, 6.2, (5,), 0.35, kerb)
                below = kerb + c[1:-1]
            for a, b in zip(c, c[1:]):
                j = rng.uniform(-0.035, 0.0)
                g.poly(rng.choice(('k_dark', 'k_dark', 'k_mid')), [(a + 0.035, yb + 0.06, z + j - 0.01), (b - 0.035, yb + 0.06, z + j - 0.01), (b - 0.035, y1 + 0.04, z + j), (a + 0.035, y1 + 0.04, z + j)])
    # thresholds: a worn sill at the foot, a row of flags at the head
    if v3:                      # the sill between the posts, flush with their feet: each slab with its own front
        g.poly('fuga', [(-6.1, -0.7, -0.01), (6.1, -0.7, -0.01), (6.1, 0.1, -0.01), (-6.1, 0.1, -0.01)])
        for i, (a, b) in enumerate(zip(sill, sill[1:])):
            a, b = a + (0.03 if i else -0.1), b - (0.03 if i < 3 else -0.1)
            key = ('k_mid', 'k_light', 'k_mid', 'k_light')[i]
            g.poly(key, [(a, -0.74, 0.04), (b, -0.74, 0.04), (b, 0.06, 0.04), (a, 0.06, 0.04)])
            g.poly(key, [(a, -0.74, -0.3), (b, -0.74, -0.3), (b, -0.74, 0.04), (a, -0.74, 0.04)])
    for y0, y1, z, n in ((RUN, TOP_Y, RISE, 5),) if v3 else ((-1.15, 0.0, 0.03, 4), (RUN, TOP_Y, RISE, 5)):
        g.poly('fuga', [(-6.2, y0, z - 0.04), (6.2, y0, z - 0.04), (6.2, y1 + 0.05, z - 0.04), (-6.2, y1 + 0.05, z - 0.04)])
        c = cuts(rng, -6.2, 6.2, n, 0.2)
        for i, (a, b) in enumerate(zip(c, c[1:])):
            g.poly(('k_dark', 'k_mid')[i % 2], [(a + 0.03, y0 + 0.03, z), (b - 0.03, y0 + 0.03, z), (b - 0.03, y1 - 0.02, z), (a + 0.03, y1 - 0.02, z)])
    if not v3:
        g.poly('k_dark', [(-6.2, -1.15, -0.3), (6.2, -1.15, -0.3), (6.2, -1.15, 0.03), (-6.2, -1.15, 0.03)])
        for s in (-1, 1):
            q = [(s * 6.2, -1.15, -0.3), (s * 6.2, 0.0, -0.3), (s * 6.2, 0.0, 0.03), (s * 6.2, -1.15, 0.03)]
            g.poly('k_dark', q if s > 0 else q[::-1])
    for k, s, w, d in ((2, 1, 1.0, 0.8), (3, 1, 0.5, 0.4), (5, -1, 0.8, 0.9), (6, -1, 1.3, 0.6), (9, 1, 0.6, 0.7), (10, -1, 0.5, 0.5), (13, -1, 1.1, 0.9), (14, -1, 0.5, 0.6), (15, 1, 1.4, 0.7), (18, 1, 0.7, 0.9), (20, -1, 0.9, 0.6), (21, 1, 0.5, 0.4)):
        moss_flat(g, rng, s * 6.16, k * T + 0.02, k * R + 0.012, w, d, -s)


def core(g, s, line_top):
    """The parapet's and the cheek's whole mortar core on side s, up to line_top(y) (a list of (y, z))."""
    for (ya, za), (yb, zb) in zip(line_top, line_top[1:]):
        if yb - ya < 1e-6:
            continue
        side(g, 'fuga', s * XO, s, [(ya, ZG), (yb, ZG), (yb, zb), (ya, za)])
        lo = lambda y: K * max(y, 0) - 0.4
        side(g, 'fuga', s * XI, -s, [(ya, lo(ya)), (yb, lo(yb)), (yb, zb), (ya, za)])


COURSES = [0.0, 1.35, 2.6, 3.95, 5.2, 6.5, 7.75, 9.0, 10.2, 11.5]


def plinth(g, rng, s, y1=23.8):
    """Dark plinth along the outer foot with a sloped top."""
    c = cuts(rng, 1.0, y1, 8, 0.2)
    for i, (a, b) in enumerate(zip(c, c[1:])):
        o = 0.3 + rng.uniform(-0.03, 0.04)
        z = 0.75 + rng.uniform(-0.04, 0.04)
        a, b = a + (0.04 if i else 0), b - 0.04
        side(g, 'k_dark', s * XO, s, rect(a, b, ZG, z), o)
        q = [(s * (XO + o), a, z), (s * (XO + o), b, z), (s * XO, b, z + 0.3), (s * XO, a, z + 0.3)]
        g.poly('k_dark', q if s > 0 else q[::-1])
        for y, on in ((a, i == 0), (b, i == len(c) - 2)):          # the row's ends, seen past the post
            if on:
                q = [(s * XO, y, ZG), (s * (XO + o), y, ZG), (s * (XO + o), y, z), (s * XO, y, z + 0.3)]
                g.poly('k_dark', q if (s > 0) == (y == a) else q[::-1])


def plinth_moss(g, rng, s, a, b):
    m = kit.Geo('m')            # wound for s > 0, mirrored for the other side
    moss_edge(m, rng, lambda l, t, d: (XO + 0.02 + 0.36 * t, l, 1.1 - 0.3 * t - d), a, b)
    for v, fs in m.d.values():
        for f in fs:
            p = [(s * v[i].x, v[i].y, v[i].z) for i in f]
            n = newell(p)
            g.poly('mech_c', p if n.x * s > 0 else p[::-1])


def coping(g, rng, s, y0, y1, n, top, xi=6.02, xo=7.78, t=0.42):
    """Coping slabs along a line top(y): rounded edges, uneven joints over a mortar bed."""
    P = lambda x, y, d: (s * x, y, top(y) + d)
    Q = lambda key, pts: g.poly(key, pts if s > 0 else pts[::-1])
    e = 0.045
    prof = [(xi, -t), (xi, -0.12), (xi + 0.17, 0.0), (xo - 0.17, 0.0), (xo, -0.12), (xo, -t)]
    def shell(key, a, b, d, ins):
        pr = [(min(max(x, xi + ins), xo - ins), dz - (ins if dz > -t else 0)) for x, dz in prof]
        for (x0, d0), (x1, d1) in zip(pr, pr[1:]):
            Q(key, [P(x0, a, d0 + d), P(x1, a, d1 + d), P(x1, b, d1 + d), P(x0, b, d0 + d)])
        if not ins:
            Q('k_dark', [P(xo, a, -t + d), P(xo - 0.32, a, -t - 0.1), P(xo - 0.32, b, -t - 0.1), P(xo, b, -t + d)])
            Q('k_dark', [P(xi + 0.32, a, -t - 0.1), P(xi, a, -t + d), P(xi, b, -t + d), P(xi + 0.32, b, -t - 0.1)])
    shell('fuga', y0, y1, 0, e)
    c = cuts(rng, y0, y1, n, 0.16)
    last = None
    for i, (a, b) in enumerate(zip(c, c[1:])):
        key = rng.choice([k for k in ('k_mid', 'k_light', 'k_mid', 'k_dark') if k != last])
        last = key
        d = rng.uniform(-0.03, 0.03)
        shell(key, a + (0.03 if i else 0), b - (0.03 if i < n - 1 else 0), d, 0)
        for y, on in ((a, i == 0), (b, i == n - 1)):          # the runs' ends stand out past the posts' shafts
            if on:
                side_ = [P(x, y, dz + d) for x, dz in prof]
                Q(key, side_[::-1] if y == a else side_)


def bowl(g, rng, cx, cy, z, tall=1.35):
    """Stone bowl of herbs on a pier."""
    C = lambda r: kit.circle(cx, cy, r, 8, 0.39)
    kit.prism(g, 'k_dark', C(0.5), z - 0.1, z + 0.18, caps=(False, False), prof_top=C(0.36))
    kit.prism(g, 'k_mid', C(0.36), z + 0.18, z + 0.7, caps=(False, False), prof_top=C(0.82))
    kit.prism(g, 'k_light', C(0.88), z + 0.7, z + 0.9, caps=(True, False))
    kit.prism(g, 'ziemia', C(0.88), z + 0.88, z + 0.9)
    herbs(g, rng, cx, cy, z + 0.9, 0.78, 0.78, n=8, tall=tall)


def trough(g, rng, cx, cy, hx, hy, z0, h, tall=1.2, n=7):
    """A free stone trough of herbs standing on the ground."""
    frustum(g, 'k_dark', cx, cy, (hx, hy), (hx - 0.03, hy - 0.03), z0 - 0.3, z0 + 0.35)
    frustum(g, 'k_mid', cx, cy, (hx - 0.06, hy - 0.06), (hx, hy), z0 + 0.35, z0 + h - 0.2)
    kit.box(g, 'k_light', cx - hx - 0.08, cx + hx + 0.08, cy - hy - 0.08, cy + hy + 0.08, z0 + h - 0.2, z0 + h, skip=('+z',))
    kit.prism(g, 'ziemia', ring(cx, cy, hx + 0.08, hy + 0.08), z0 + h - 0.02, z0 + h)
    herbs(g, rng, cx, cy, z0 + h, hx * 0.98, hy * 0.98, n=n, tall=tall)


def ivy(g, rng, s, tongues, top, x=XO):
    """Ivy over the coping's outer edge down the cheek: ragged tongues (y, length, drift) and leaves standing off."""
    Q = lambda key, pts: side(g, key, s * x, s, [(a, b) for a, b, _ in pts], lambda y, z, m={(round(a, 4), round(b, 4)): c for a, b, c in pts}: m[(round(y, 4), round(z, 4))])
    for i, (y, ln, dr) in enumerate(tongues):
        w, zt = rng.uniform(0.32, 0.46), top(y)
        a = [(y - w, zt - 0.5 - K * w, 0.33), (y + w, zt - 0.5 + K * w, 0.33), (y + w * 0.8, zt + 0.02 + K * w * 0.8, 0.29), (y - w * 0.8, zt + 0.02 - K * w * 0.8, 0.29)]
        m = [(y - w * 0.6 + dr * 0.4, zt - ln * 0.55, 0.22), (y + w * 0.7 + dr * 0.4, zt - ln * 0.48, 0.24)]
        Q('mech_c', a)
        Q('mech_c', [m[0], m[1], a[1], a[0]])
        Q('mech_c', [(y + dr, zt - ln, 0.18), m[1], m[0]])
        for q in range(8):
            t = (q + rng.uniform(0.1, 0.9)) / 8
            py, pz, r = y + dr * t + rng.uniform(-1, 1) * w * (1.2 - 0.6 * t), zt - ln * t, rng.uniform(0.22, 0.36)
            Q('ziele' if rng.random() < 0.35 else 'mech_c', [(py, pz - r, 0.42), (py + r * 0.8, pz, 0.36), (py, pz + r * 0.6, 0.32), (py - r * 0.8, pz + 0.02, 0.44)])


def stairs_v1():
    g, rng = kit.Geo('zej'), random.Random(1907)
    LIGHTS.clear()
    steps(g, rng, False)
    top = lambda y: K * y + C0
    ends, mid = (0.2, 28.3), 14.0
    for s in (-1, 1):
        core(g, s, [(0.0, top(0) - 0.5), (28.6, top(28.6) - 0.5)])
        f = Face(g, rng, s * XO, s)
        under, foot = ((TOP_Y, top(TOP_Y) - 0.42), (0, top(0) - 0.42)), ((0, 0.7), (30, 0.7))
        f.stones(COURSES, 0.8, 27.7, 2.5, [under, foot], damp=0.5, holes=((13.3, 14.7), (24.6, 27.5)))
        i = Face(g, rng, s * XI, -s)
        i.stones(COURSES, 0.8, 27.7, 2.1, [under, ((0, R + 0.35), (30, R + 0.35 + K * 30))], dark=0.24, holes=((13.3, 14.7),))
        plinth(g, rng, s)
        for a, b in ((0.72, 13.3), (14.7, 27.7)):
            coping(g, rng, s, a, b, 6, top)
            c = cuts(rng, a, b, 4, 0.2)          # skirting stones over the step noses
            for p, q in zip(c, c[1:]):
                h = lambda y, d: K * y + R + d
                o, t = 0.15 + rng.uniform(-0.015, 0.02), 0.42 + rng.uniform(-0.04, 0.04)
                side(g, 'k_dark', s * XI, -s, [(p + 0.04, h(p, -0.85)), (q - 0.04, h(q, -0.85)), (q - 0.04, h(q, t)), (p + 0.04, h(p, t))], o)
                v = [(s * (XI - o), p + 0.04, h(p, t)), (s * (XI - o), q - 0.04, h(q, t)), (s * XI, q - 0.04, h(q, t + 0.1)), (s * XI, p + 0.04, h(p, t + 0.1))]
                g.poly('k_dark', v if s < 0 else v[::-1])
        # posts at both ends, a pier with a bowl of herbs half way
        post(g, rng, s * 6.9, ends[0], 0.0, 1.5)
        post(g, rng, s * 6.9, ends[1], RISE, 0.6)
        kit.box(g, 'k_dark', s * 6.9 - 0.62, s * 6.9 + 0.62, 27.5, 29.1, ZG, RISE, skip=('-z', '+z', '-x' if s > 0 else '+x'))
        frustum(g, 'k_dark', s * 6.9, mid, (0.9 + 0.1, 0.9), (0.98, 0.88), ZG, 0.95)
        pier(g, rng, s * 6.9, mid, 0.8, [0.9, 2.1, 3.3, 4.6, 5.9, 7.1, 8.05], damp=1)
        z = slab_cap(g, s * 6.9, mid, 0.9, 8.05, top=0.55, t=0.25, neck=0.79)
        bowl(g, rng, s * 6.9, mid, z)
        trough(g, rng, s * 6.95, -1.75, 0.78, 0.78, 0.0, 1.15, tall=1.25, n=6)
        for y, ln, w, m in (((4.6, 2.6, 0.9, 1), (11.2, 3.6, 1.1, -1), (19.6, 4.4, 1.0, 1)) if s > 0 else ((8.0, 2.3, 1.2, -1), (17.2, 4.2, 0.9, 1), (21.6, 2.8, 1.1, 1))):
            f.stain(y, top(y) - 0.45, ln, w, m)
        for a, b in ((5.3, 9.0), (18.2, 20.6)) if s > 0 else ((15.4, 18.4), (3.0, 4.6)):
            plinth_moss(g, rng, s, a, b)
    ivy(g, rng, 1, ((16.4, 2.9, 0.5), (17.5, 4.3, -0.4), (18.7, 2.2, 0.3)), top)
    ivy(g, rng, -1, ((9.8, 2.5, -0.4), (11.0, 3.4, 0.3)), top)
    return g


def hedge(g, rng, P, L0, L1, n, w, z0, z1, tufts, ends=(True, True), fixed=False, flat=False):
    """Clipped hedge from L0 to L1: P(l, across, z) -> 3D point (across to the right of l)."""
    prof = [(-w, z0), (-w * 1.08, z0 + (z1 - z0) * 0.55), (-w * 0.72, z1), (w * 0.72, z1), (w * 1.08, z0 + (z1 - z0) * 0.55), (w, z0)]
    rows = []
    for i in range(n + 1):
        l, j = L0 + (L1 - L0) * i / n, 0.12
        if fixed and i in (0, 1, n - 1, n):          # both ends alike as far as they may run into a post or a neighbour
            l, j = {0: L0, 1: L0 + 0.9, n - 1: L1 - 0.9, n: L1}[i], 0.0
        rows.append([(l + (rng.uniform(-j, j) if 0 < i < n else 0), a + rng.uniform(-j, j) * (0.35 if flat and z == z1 else 0.8), z + (rng.uniform(-j, j) if z > z0 and not (flat and z == z1) else 0)) for a, z in prof])
    flip = (Vector(P(1, 0, 0)) - Vector(P(0, 0, 0))).cross(Vector(P(0, 1, 0)) - Vector(P(0, 0, 0))).z > 0
    wind = lambda p: p[::-1] if flip else p
    for a, b in zip(rows, rows[1:]):
        for i in range(5):
            key = 'zywoplot_l' if i == 2 or (i in (1, 3) and rng.random() < 0.4 and not (fixed and (a is rows[0] or b is rows[-1]))) else 'zywoplot'
            g.poly(key, wind([P(*a[i]), P(*a[i + 1]), P(*b[i + 1]), P(*b[i])]))
    if ends[0]:
        g.poly('zywoplot', wind([P(*q) for q in rows[0]][::-1]))
    if ends[1]:
        g.poly('zywoplot', wind([P(*q) for q in rows[-1]]))
    for q in range(tufts):          # leaves standing a little off the clipped faces, one side and the other in turn
        m = 1.0 if fixed else 0.2
        l = L0 + m + (L1 - L0 - 2 * m) * (q + rng.uniform(0.1, 0.9)) / tufts
        s = 1 if q % 2 else -1
        r, an = rng.uniform(0.09, 0.2), rng.uniform(-0.9, 0.9)
        ca, sa = math.cos(an) * r, math.sin(an) * r
        key = 'zywoplot_l' if rng.random() < 0.75 else 'zywoplot'
        t = rng.random()
        if t < 0.45:                # over the shoulder, on the top
            f = lambda u, v, o: P(l + u * ca - v * sa, s * (w * 0.55 + u * sa + v * ca), z1 + (0.03 + 0.3 * o if flat else 0.07 + o))
        else:
            t = 0.12 + 0.8 * rng.random()
            zc = z0 + (z1 - z0) * t
            ac = w * (1 + 0.08 * t / 0.55 if t < 0.55 else 1.08 - 0.36 * (t - 0.55) / 0.45)
            f = lambda u, v, o: P(l + u * ca - v * sa, s * (ac + 0.06 + o - (0.25 * (u * sa + v * ca) if t > 0.55 else 0)), zc + u * sa + v * ca)
        p = [f(0, -1.2, 0.1), f(0.75, 0.0, 0.02), f(0, 0.9, 0.0), f(-0.75, 0.0, 0.05)]
        nn = (Vector(p[1]) - Vector(p[0])).cross(Vector(p[3]) - Vector(p[0]))
        out = Vector(P(l, s * 1.0, z1 + 0.5)) - Vector(P(l, 0, z1))
        g.poly(key, p if nn.dot(out) > 0 else p[::-1])


def stairs_v2(v3=False):
    g, rng = kit.Geo('zej'), random.Random(3907 if v3 else 2907)
    LIGHTS.clear()
    steps(g, rng, True, v3)
    N, ya, yb = 5, 0.58 if v3 else 0.75, 27.7          # v3: the first trough runs into the post
    dl = (yb - ya) / N
    tiers = [(ya + dl * i, ya + dl * (i + 1), K * (ya + dl * (i + 1)) + R + 0.95) for i in range(N)]
    for s in (-1, 1):
        line = [(0.0, tiers[0][2] - 0.35)]
        for a, b, z in tiers:
            line += [(a, z - 0.35), (b, z - 0.35)]
        line += [(28.6, tiers[-1][2] - 0.35)]
        core(g, s, line)
        f, i = Face(g, rng, s * XO, s), Face(g, rng, s * XI, -s)
        for t, (a, b, z) in enumerate(tiers):
            if t < 4:
                zs = [0.0] + [q for q in COURSES[1:] if q < z - 1.0]
                f.stones(zs + [z - 0.3], a, b, 2.5, [((0, 0.7), (30, 0.7))], damp=0.5)
            else:
                f.stones([8.6, z - 0.3], a, b, 2.5, [])
            lo = ((0, R - 0.2), (30, R - 0.2 + K * 30))
            zb = K * a + R
            i.stones([z - 0.3 - 1.25 * q for q in range(3, -1, -1)], a, b, 2.0, [lo], dark=0.45, light=0.9)
            # the trough's rim: a slab frame, earth, the planting
            zt = z + rng.uniform(-0.02, 0.02)
            y0, y1 = a - 0.2 if t else a, b
            m = a + dl * rng.uniform(0.4, 0.6)
            for p, q, key in ((y0, m, 'k_light' if t % 2 else 'k_mid'), (m, y1, 'k_mid' if t % 2 else 'k_light')):
                x0, x1 = sorted((s * 6.03, s * 7.77))
                kit.box(g, key, x0, x1, p, q, z - 0.32, zt, skip=('+y', '-z') if p == y0 else ('-y', '-z', '+y'))
                ku, kv = sorted((s * 6.03, s * (XI + 0.05))), sorted((s * (XO - 0.05), s * 7.77))
                for u, v in (ku, kv):
                    g.poly('k_dark', [(u, q, z - 0.32), (v, q, z - 0.32), (v, p, z - 0.32), (u, p, z - 0.32)])
            ea, eb = (a + (0.3 if t else 0.1), b - (0.2 if t < N - 1 else 0)) if v3 else (a + 0.3, b - 0.2)
            g.poly('ziemia', [(s * 6.9 - 0.56, ea, z + 0.03), (s * 6.9 + 0.56, ea, z + 0.03), (s * 6.9 + 0.56, eb, z + 0.03), (s * 6.9 - 0.56, eb, z + 0.03)])
            if t:                    # the step up from the tier below: a face across the trough
                zp = tiers[t - 1][2]
                g.poly('fuga', [(s * 6.9 - 0.63, a - 0.02, zp - 0.4), (s * 6.9 + 0.63, a - 0.02, zp - 0.4), (s * 6.9 + 0.63, a - 0.02, z - 0.32), (s * 6.9 - 0.63, a - 0.02, z - 0.32)])
                g.poly('k_dark' if t % 2 else 'k_mid', [(s * 6.9 - 0.72, a - 0.11, zp - 0.3), (s * 6.9 + 0.72, a - 0.11, zp - 0.3), (s * 6.9 + 0.72, a - 0.11, z - 0.3), (s * 6.9 - 0.72, a - 0.11, z - 0.3)])
                for u, sg in ((s * 6.9 - 0.72, -1), (s * 6.9 + 0.72, 1)):
                    q = [(u, a - 0.11, zp - 0.3), (u, a + 0.1, zp - 0.3), (u, a + 0.1, z - 0.3), (u, a - 0.11, z - 0.3)]
                    g.poly('k_dark' if t % 2 else 'k_mid', q if sg > 0 else q[::-1])
            if (t + (s > 0)) % 5 == 2:
                for c in range(3):
                    herbs(g, rng, s * 6.9, a + 0.95 + c * 1.62, z, 0.55, 0.85, n=5, tall=rng.uniform(1.1, 1.4))
            elif v3:
                hedge(g, rng, lambda l, ac, zz: (s * 6.9 + ac, l, zz), a + (0.3 if t else 0.39), b - (0.22 if t < N - 1 else 0.07), 3, 0.57, z, z + 1.22, 4, flat=True)
            else:
                hedge(g, rng, lambda l, ac, zz: (s * 6.9 + ac, l, zz), a + 0.3, b - 0.22, 4, 0.55, z, z + 1.25 + rng.uniform(-0.08, 0.08), 13)
        plinth(g, rng, s)
        post(g, rng, s * 6.9, 0.1, 0.0, 1.5, fire=True, v3=v3)
        post(g, rng, s * 6.9, 28.3, RISE, 0.6, fire=True, v3=v3)
        kit.box(g, 'k_dark', s * 6.9 - 0.62, s * 6.9 + 0.62, 27.4, 29.1, ZG, RISE, skip=('-z', '+z', '-x' if s > 0 else '+x'))
        for y, z, ln, w, m in (((4.4, tiers[0][2], 2.2, 1.0, 1), (15.4, tiers[2][2], 4.4, 1.2, -1), (20.2, tiers[3][2], 3.4, 0.9, 1)) if s > 0 else ((9.6, tiers[1][2], 3.6, 1.1, -1), (18.6, tiers[3][2], 5.0, 1.1, 1))):
            f.stain(y, z - 0.32, ln, w, m)
        for a, b in ((10.4, 14.0), (3.0, 4.8)) if s > 0 else ((5.0, 8.4), (19.0, 21.2)):
            plinth_moss(g, rng, s, a, b)
    return g


def moss_side(g, rng, P, a, b, s, n=4):
    m = kit.Geo('m')
    moss_edge(m, rng, P, a, b, n=n)
    for v, fs in m.d.values():
        for f in fs:
            p = [tuple(v[i]) for i in f]
            n = newell(p)
            g.poly('mech_c', p if n.y * s > 0 else p[::-1])


# ---------------------------------------------------------------- the ramps' balustrades (length 10, sheared)
def sheared(k):
    g = kit.Geo('zej')
    g.push(Matrix(((1, 0, 0, 0), (0, 1, 0, 0), (k, 0, 1, 0), (0, 0, 0, 1))))
    return g


def rail(g, rng, prof, c, keys, jit, inset):
    """A course of slabs along X with the profile (y, z) from its lower -y corner over the top to the lower +y one;
    the end slabs run out without a joint, level, in keys[0]; mortar core under the joints."""
    def shell(key, a, b, d, pr):
        for (y0, z0), (y1, z1) in zip(pr, pr[1:]):
            g.poly(key, [(a, y1, z1 + d), (a, y0, z0 + d), (b, y0, z0 + d), (b, y1, z1 + d)])
    core_ = [(math.copysign(max(abs(y) - inset, 0.05), y), z - (inset if i not in (0, len(prof) - 1) else 0)) for i, (y, z) in enumerate(prof)]
    shell('fuga', c[0], c[-1], 0, core_)
    n = len(c) - 1
    for i, (a, b) in enumerate(zip(c, c[1:])):
        e = i in (0, n - 1)
        shell(keys[0] if e else keys[1 + i % (len(keys) - 1)], a + (0.03 if i else 0), b - (0.03 if i < n - 1 else 0), 0 if e else rng.uniform(-jit, jit), prof)
    for s, x in ((-1, c[0]), (1, c[-1])):
        q = [(x, y, z) for y, z in prof]
        g.poly(keys[0], q[::-1] if s > 0 else q)


def balustrade_v1(k, L=10.0, v3=False):
    g, rng = sheared(k), random.Random(77)
    e = L / 2
    base = [(-0.72, -0.5), (-0.72, 0.42), (-0.52, 0.62), (0.52, 0.62), (0.72, 0.42), (0.72, -0.5)]
    cop = [(-0.5, 2.42), (-0.74, 2.56), (-0.74, 2.84), (-0.56, 3.0), (0.56, 3.0), (0.74, 2.84), (0.74, 2.56), (0.5, 2.42)]
    rail(g, rng, base, [-e, 0.45, e], ['k_dark', 'k_dark'], 0.02, 0.05)
    rail(g, rng, cop, [-e, -2.1, 1.2, e], ['k_mid', 'k_light'], 0.02, 0.05)
    g.poly('k_dark', [(-e, 0.5, 2.42), (e, 0.5, 2.42), (e, -0.5, 2.42), (-e, -0.5, 2.42)])      # the rail's underside
    n = 7
    for i in range(n):          # stout upright balusters, square, bellied; the pitch runs on over the joints
        x = -e + L * (i + 0.5) / n
        key = ('k_mid', 'k_light', 'k_mid', 'k_dark', 'k_mid', 'k_light', 'k_mid')[i]
        zs = [(0.55, 0.4), (0.95, 0.22), (1.4, 0.33), (2.12, 0.2), (2.46, 0.4)]
        for (z0, r0), (z1, r1) in zip(zs, zs[1:]):
            frustum(g, key, x, 0, (r0, r0), (r1, r1), z0, z1)
    if v3:                      # small cushions of moss where a baluster meets the base, over its weathered edge
        fall = lambda y: 0.62 - max(0.0, abs(y) - 0.52)
        for i, dx, s, w in ((1, 0.36, 1, 0.34), (4, -0.38, 1, 0.27), (3, 0.36, -1, 0.32)):
            x = -e + L * (i + 0.5) / n + dx
            p = []
            for q in range(6):
                a = 2 * math.pi * q / 6 + 0.3
                m = w * rng.uniform(0.8, 1.15)
                y = 0.42 + 0.72 * m * math.sin(a)
                p.append((x + 1.15 * m * math.cos(a), s * y, fall(y) - 0.015))
            t = (x - 0.1 * dx, s * 0.4, 0.62 + 0.62 * w)
            for q in range(6):
                f = [p[q], p[(q + 1) % 6], t]
                g.poly('mech_d', f if s > 0 else f[::-1])
        return g
    for a, b, s in ((-3.4, -1.2, 1), (0.1, 2.3, -1)):      # moss on the base's weathered edge
        moss_side(g, rng, lambda l, t, d: (l, s * (0.55 + 0.2 * t), 0.64 - 0.2 * t - d), a, b, s)
    return g


def balustrade_v2(k):
    g, rng = sheared(k), random.Random(78)
    H = 1.35
    for s in (-1, 1):           # two courses of stone on each face over a whole core
        q = [(-5, s * 0.6, -0.5), (5, s * 0.6, -0.5), (5, s * 0.6, H), (-5, s * 0.6, H)]
        g.poly('fuga', q if s < 0 else q[::-1])
        for zz, (za, zb) in enumerate(((-0.5, 0.45), (0.45, H))):
            c = [-5] + [a + rng.uniform(-0.3, 0.3) for a in ((-2.6, 0.3, 2.9), (-3.4, -1.2, 1.4, 3.3))[zz]] + [5]
            n = len(c) - 1
            for i, (a, b) in enumerate(zip(c, c[1:])):
                e = i in (0, n - 1)
                key = 'k_dark' if zz == 0 else 'k_mid' if e else rng.choice(('k_light', 'k_dark', 'zaciek_c'))
                o = 0.7 if e else 0.7 + rng.uniform(-0.03, 0.03)
                a, b = a + (0.04 if i else 0), b - (0.04 if i < n - 1 else 0)
                q = [(a, s * o, za + (0.04 if zz else 0)), (b, s * o, za + (0.04 if zz else 0)), (b, s * o, zb - 0.03), (a, s * o, zb - 0.03)]
                g.poly(key, q if s < 0 else q[::-1])
        x = s * 5
        for key, za, zb in (('k_dark', -0.5, 0.42), ('k_mid', 0.42, H)):
            q = [(x, -0.7, za), (x, 0.7, za), (x, 0.7, zb), (x, -0.7, zb)]
            g.poly(key, q if s > 0 else q[::-1])
    rim = [(-0.66, H - 0.06), (-0.82, H + 0.02), (-0.82, H + 0.24), (-0.7, H + 0.34), (0.7, H + 0.34), (0.82, H + 0.24), (0.82, H + 0.02), (0.66, H - 0.06)]
    rail(g, rng, rim, [-5, -1.4, 2.0, 5], ['k_mid', 'k_light'], 0.015, 0.05)
    hedge(g, rng, lambda l, a, z: (l, a, z), -5, 5, 6, 0.6, H + 0.33, 2.92, 60, fixed=True)
    for a, b, s in ((-3.3, -1.0, 1), (1.2, 3.4, -1)):      # moss under the hedge, over the rim's edge
        moss_side(g, rng, lambda l, t, d: (l, s * (0.72 + 0.125 * t), H + 0.37 - 0.1 * t - d), a, b, s)
    return g


# ---------------------------------------------------------------- the ramps' paving, 18 x 11
def paving(v):
    g, rng = kit.Geo('zej'), random.Random(55 if v == 'v1' else 56)
    X, Y = 9.0, 5.5
    xg, xc = 7.1, 8.05           # gutter from xg to xc, kerb from xc to X
    base = -0.13
    q4 = lambda key, x0, x1, y0, y1, z: g.poly(key, [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)])
    q4('fuga', -X, X, -Y, Y, base - 0.09)
    for s in (-1, 1):
        q = [(s * X, -Y, -0.4), (s * X, Y, -0.4), (s * X, Y, -0.02), (s * X, -Y, -0.02)]
        g.poly('k_dark', q if s > 0 else q[::-1])
        q = [(-X, s * Y, -0.4), (X, s * Y, -0.4), (X, s * Y, base - 0.09), (-X, s * Y, base - 0.09)]
        g.poly('fuga', q if s < 0 else q[::-1])
        c = [-Y] + [y + rng.uniform(-0.25, 0.25) for y in (-3.4, -1.1, 1.2, 3.4)] + [Y]
        for i, (a, b) in enumerate(zip(c, c[1:])):       # kerb
            e = i in (0, 4)
            z = 0.0 if e else rng.uniform(-0.03, 0.0)
            key = 'k_mid' if e else rng.choice(('k_mid', 'k_light', 'k_dark'))
            a, b = a + (0.03 if i else 0), b - (0.03 if i < 4 else 0)
            for (x0, z0), (x1, z1) in (((xc, base - 0.1), (xc + 0.06, z - 0.08)), ((xc + 0.06, z - 0.08), (xc + 0.16, z)), ((xc + 0.16, z), (X, z))):
                p = [(s * x0, a, z0), (s * x1, a, z1), (s * x1, b, z1), (s * x0, b, z0)]
                g.poly(key, p if s > 0 else p[::-1])
        c = [-Y] + [y + rng.uniform(-0.3, 0.3) for y in (-2.0, 1.8)] + [Y]
        for i, (a, b) in enumerate(zip(c, c[1:])):       # gutter: a hollow of two slopes
            a, b = a + (0.03 if i else 0), b - (0.03 if i < 2 else 0)
            for (x0, z0), (x1, z1) in (((xg, base + 0.02), (xg + 0.5, base - 0.07)), ((xg + 0.5, base - 0.07), (xc, base + 0.0))):
                p = [(s * x0, a, z0), (s * x1, a, z1), (s * x1, b, z1), (s * x0, b, z0)]
                g.poly('k_dark' if i != 1 else 'zaciek_c', p if s > 0 else p[::-1])
    crown = lambda x: -0.03 - 0.09 * (abs(x) / xg) ** 2
    def row(y0, y1, n, shift, end, tones, amp=0.02, rut=0.05):
        w = 2 * xg / n
        c = [-xg] + [-xg + w * (i + shift + rng.uniform(-0.16, 0.16)) for i in range(1 if shift <= 0 else 0, n + 1) if 0.35 * w < w * (i + shift) < 2 * xg - 0.35 * w] + [xg]
        last = None
        for a, b in zip(c, c[1:]):
            m = (a + b) / 2
            lane = math.exp(-((abs(m) - 2.7) / 0.7) ** 2)
            t = rng.random() + 0.25 * lane - (0.25 if abs(m) > 5.6 else 0)
            key = tones[0] if t < 0.3 else tones[2] if t > 0.86 else tones[1]
            if key == last and rng.random() < 0.5:
                key = tones[1] if key != tones[1] else tones[0]
            last = key
            d = -rut * lane + (0 if end else rng.uniform(-amp, amp))
            tx, ty = (0, 0) if end else (rng.uniform(-0.012, 0.012), rng.uniform(-0.012, 0.012))
            h = lambda x, sx, sy: min(-0.004, crown(x) + d + sx * tx + sy * ty)
            j = lambda: rng.uniform(0.0, 0.04)
            g.poly(key, [(a + 0.045 + j(), y0 + 0.045, h(a, -1, -1)), (b - 0.045 - j(), y0 + 0.045 + (0 if end else j()), h(b, 1, -1)), (b - 0.045 - j(), y1 - 0.045, h(b, 1, 1)), (a + 0.045 + j(), y1 - 0.045 - (0 if end else j()), h(a, -1, 1))])
    if v == 'v1':                # running courses of setts, hollow and paler along the wheels' tracks
        n = 12
        for r in range(n):
            y0, y1 = -Y + 2 * Y * r / n, -Y + 2 * Y * (r + 1) / n
            row(y0, y1, 11, 0.0 if r % 2 == 0 else 0.5, r in (0, n - 1), ('k_dark', 'k_mid', 'k_light'))
        spots = ((-6.4, -2.2, 0.9), (6.2, 3.0, 1.1), (-1.2, 3.9, 0.5), (6.5, -4.0, 0.7), (-6.3, 2.6, 0.6))
    else:                        # flags between raised cleats for hooves and wheels, four to a piece
        bay = 2 * Y / 4
        for r in range(4):
            y0 = -Y + bay * r
            yr = y0 + bay / 2
            row(y0, yr - 0.24, 6, 0.0, r == 0, ('k_dark', 'k_mid', 'k_mid'), 0.018, 0.03)
            row(yr + 0.24, y0 + bay, 6, 0.5, r == 3, ('k_dark', 'k_mid', 'k_light'), 0.018, 0.03)
            c = cuts(rng, -xg + 0.12, xg - 0.12, 4, 0.2)
            for i, (a, b) in enumerate(zip(c, c[1:])):
                z = lambda x: min(-0.002, crown(x) + 0.075)
                a, b = a + 0.04, b - 0.04
                key = ('k_light', 'k_mid')[(i + r) % 2]
                y = (yr - 0.24, yr - 0.13, yr + 0.13, yr + 0.24)
                g.poly(key, [(a, y[0], base - 0.05), (b, y[0], base - 0.05), (b, y[1], z(b)), (a, y[1], z(a))])
                g.poly(key, [(a, y[1], z(a)), (b, y[1], z(b)), (b, y[2], z(b)), (a, y[2], z(a))])
                g.poly(key, [(a, y[2], z(a)), (b, y[2], z(b)), (b, y[3], base - 0.05), (a, y[3], base - 0.05)])
        spots = ((-6.5, -2.9, 0.8), (6.4, 2.0, 1.0), (6.6, -4.2, 0.6), (-6.6, 3.6, 0.7))
    for x, y, r in spots:        # moss in the joints: it lies lower than the stones
        p = []
        for i in range(7):
            a = 2 * math.pi * i / 7
            q = r * rng.uniform(0.45, 1.0)
            p.append((max(-7.05, min(7.05, x + 1.5 * q * math.cos(a))), max(-5.4, min(5.4, y + 1.7 * q * math.sin(a)))))
        g.poly('mech_c', [(a, b, base - 0.055) for a, b in p])
    return g


def threshold():
    """The foot of a ramp (v3): a sill that meets the paving's end, chutes that lead the gutters out over it and a corner
    stone at each side up to the balustrade's post. Pivot: middle of the ramp's lower end on the ground; up towards +Y."""
    g, rng = kit.Geo('zej'), random.Random(91)
    K_, xs, xo = SLOPE['krolewska'], 8.1, 10.4
    c = [-xs, -7.0] + [x + rng.uniform(-0.3, 0.3) for x in (-3.6, 0.1, 3.5)] + [7.0, xs]
    q = lambda key, y0, z0, y1, z1, a, b: g.poly(key, [(a, y0, z0), (b, y0, z0), (b, y1, z1), (a, y1, z1)])
    q('fuga', -0.92, -0.02, 0.3, 0.04, -xs, xs)
    q('fuga', -0.92, -0.4, -0.92, -0.02, -xs, xs)
    for i, (a, b) in enumerate(zip(c, c[1:])):
        end = i in (0, len(c) - 2)
        key = 'k_dark' if end else ('k_mid', 'k_light', 'k_mid', 'k_dark')[i - 1]
        a, b = a + 0.03, b - 0.03
        d = rng.uniform(-0.01, 0.01)
        f = -1.0 + rng.uniform(-0.03, 0.03)
        q(key, f, -0.4, f, 0.0, a, b)
        q(key, f, 0.0, f + 0.1, 0.055 + d, a, b)
        if end:                 # the gutter's chute: a shallow dish sinking under the paving's gutter
            m = (a + b) / 2
            for u, v, zu, zv in ((a, m, 0.0, -0.03), (m, b, -0.03, 0.0)):
                g.poly(key, [(u, f + 0.1, 0.055 + d), (v, f + 0.1, 0.055 + d), (v, 0.15, 0.1 + zv), (u, 0.15, 0.1 + zu)])
                g.poly(key, [(u, 0.15, 0.1 + zu), (v, 0.15, 0.1 + zv), (v, 1.0, 0.0), (u, 1.0, 0.0)])
        else:
            q(key, f + 0.1, 0.055 + d, 0.02, 0.105, a, b)
            q(key, 0.02, 0.105, 0.2, 0.06, a, b)
    for s in (-1, 1):           # corner stones: closed towards the street, the ramp's axis and the outer side
        a, b = (xs, xo) if s > 0 else (-xo, -xs)
        kit.prism(g, 'k_dark', rect_ccw(a, b, -1.12, 1.35), -0.4, 0.3, caps=(False, False))
        t = 0.1
        kit.prism(g, 'k_mid', rect_ccw(a, b, -1.12, 1.35), 0.3, 0.42, caps=(False, True), prof_top=rect_ccw(a + t, b - t, -1.12 + t, 1.35))
    return g


def rect_ccw(a, b, c, d):
    return [(a, c), (b, c), (b, d), (a, d)]


def lone_post(v):
    LIGHTS.clear()
    g = kit.Geo('zej')
    post(g, random.Random(31 if v == 'v1' else 32), 0, 0, 0, 0.6, fire=v != 'v1', v3=v == 'v3')
    return g


MODELS = {
    'v1': {'schody': stairs_v1, 'balustrada_krolewska': lambda: balustrade_v1(SLOPE['krolewska']), 'balustrada_zachodnia': lambda: balustrade_v1(SLOPE['zachodnia']), 'slup': lambda: lone_post('v1'), 'nawierzchnia': lambda: paving('v1')},
    'v2': {'schody': stairs_v2, 'balustrada_krolewska': lambda: balustrade_v2(SLOPE['krolewska']), 'balustrada_zachodnia': lambda: balustrade_v2(SLOPE['zachodnia']), 'slup': lambda: lone_post('v2'), 'nawierzchnia': lambda: paving('v2')},
    # the owner's mix: stairs and posts of v2, balustrades and paving of v1
    'v3': {'schody': lambda: stairs_v2(True), 'balustrada_krolewska': lambda: balustrade_v1(SLOPE['krolewska'], ROYAL, True), 'balustrada_zachodnia': lambda: balustrade_v1(SLOPE['zachodnia'], 10.0, True), 'slup': lambda: lone_post('v3'), 'nawierzchnia': lambda: paving('v1'), 'prog': threshold},
}
HEDGE3 = {'zywoplot': ('3C5D40', 'Grass', 1.0), 'zywoplot_l': ('5E8554', 'Grass', 1.0)}      # a tone lighter in v3


def export(v):
    lines = []
    kit.MATS.update(HEDGE3 if v == 'v3' else HEDGE)
    for name, fn in MODELS[v].items():
        bpy.ops.wm.read_factory_settings(use_empty=True)
        kit._matcache.clear()
        coll = bpy.data.collections.new('zej')
        bpy.context.scene.collection.children.link(coll)
        objs = fn().build(coll)
        for o in objs:
            bm = bmesh.new()
            bm.from_mesh(o.data)
            bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0005)
            bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=0.0005)
            bm.to_mesh(o.data)
            bm.free()
            o.select_set(True)
        bpy.context.view_layer.objects.active = objs[0]
        path = os.path.join(HERE, f'{v}_{name}.glb')
        bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True, export_yup=True, export_apply=True, export_materials='EXPORT')
        tris = sum(len(p.vertices) - 2 for o in objs for p in o.data.polygons)
        ext = [(min(q.co[i] for o in objs for q in o.data.vertices), max(q.co[i] for o in objs for q in o.data.vertices)) for i in range(3)]
        lines.append(f'{v}_{name}: {tris} tris (limit {LIMIT[name]}{"" if tris <= LIMIT[name] else " OVER"}), {len(objs)} meshes, box ' + ' '.join(f'{n} {p:.3f}..{q:.3f}' for n, (p, q) in zip('xyz', ext)))
        print('  ', {o.name: sum(len(p.vertices) - 2 for p in o.data.polygons) for o in objs})
    print('\n'.join(lines))
    with open(os.path.join(HERE, f'budzet_{v}.txt'), 'w') as f:
        f.write('\n'.join(lines) + '\n')


if __name__ == '__main__':
    for v in sys.argv[1:] or ['v1', 'v2', 'v3']:
        export(v)
