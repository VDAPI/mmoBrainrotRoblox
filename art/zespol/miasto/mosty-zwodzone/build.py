"""Mosty zwodzone (miasto.mosty-zwodzone, R21): the drawbridges before the 5 city gates (Logic/TownGen/Outside
`drawbridge`). One source for both versions and both widths (Blender 5.3 bpy).

v1  the whole crossing is a lowered timber leaf between a stone abutment on the road side and two piers at the gate.
v3  v1 after the critic (owner's round R21): older stone and wood, mud in flat patches at the road, low kerb stones.
v2  a fixed stone bridge: one arch, a pier with pointed cutwaters and two capped pylons, only the last span is a leaf.

Kinds: `brama` (14 wide: east, north, west, south) and `furtka` (8 wide: southeast, the Rabbit Postern).
Axes: 1 unit = 1 stud, Z up, front (the road, out of the city) = -Y, town = +Y; pivot = the bridge's middle (the
generator's Drawbridge `at`), z 0 = the walked top of the planks (today's deck top). Gate models (brama-kupiecka,
furtka) stand at y = +13 with their floor `step` under z 0. Meshes `zwo_<material>__<RobloxMaterial>`.

    python3 build.py --version 1|2|3 [--kind brama|furtka] [--no-glb]        (render.py draws the scenes)
"""
import bpy, math, os, random, sys
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
MATDEF = {  # colours of the gates (brama-kupiecka v3 WPISY)
    'kamien': ('Slate', '#837B6E', 0.92), 'kamien_ciemny': ('Slate', '#6F6D69', 0.93),
    'kamien_cokol': ('Slate', '#575148', 0.96), 'bruk': ('Cobblestone', '#6A655C', 0.95),
    'bloto': ('Ground', '#51463A', 1.0), 'deski': ('WoodPlanks', '#46352A', 0.9),
    'deski_wytarte': ('WoodPlanks', '#675342', 0.88), 'belki': ('Wood', '#3B2A1F', 0.88),
    'zelazo': ('Metal', '#3A3B40', 0.5), 'latarnia': ('Neon', '#FFB35C', 0.4), 'mech': ('Grass', '#3F5B33', 1.0)}
GEO = {}
SEED = {1: 217, 2: 230, 3: 217}
V3 = [False]
V3_COLOR = {'deski_wytarte': '#574638', 'bloto': '#5A4D3E'}

# hw: half the walked width; hinge: the leaf's town end; ramp: its foot in the passage and its drop; face: the gate's
# front face; anchor: the chain's upper end on it; pier: (x0, x1, y front, top) carrying the gate's lantern posts;
# wing: (x1, y front, top) the footing under the gate's wings; low: how deep the stone goes
KIND = {
    'brama': dict(hw=7.0, hinge=3.85, ramp=(11.6, -1.6), ramp_hw=6.15, anchor=(7.95, 3.5, 12.2),
                  pier=(7.15, 10.4, -0.4, -0.55), wing=(19.7, 3.0, -0.55), low=-18.5),
    'furtka': dict(hw=4.0, hinge=6.6, ramp=(13.8, -2.5), ramp_hw=4.0, anchor=(6.7, 8.0, 9.0),
                   pier=(4.15, 9.4, 3.2, -2.28), wing=(15.7, 6.2, -2.28), low=-9.8)}


def srgb(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)


def poly(m, pts, out):
    pts = [Vector(p) for p in pts]
    n = Vector()
    for a, b in zip(pts, pts[1:] + pts[:1]):
        n += Vector(((a.y - b.y) * (a.z + b.z), (a.z - b.z) * (a.x + b.x), (a.x - b.x) * (a.y + b.y)))
    if n.dot(Vector(out)) < 0:
        pts.reverse()
    g = GEO.setdefault(m, [[], []])
    k = len(g[0])
    g[0].extend(pts)
    g[1].append(list(range(k, k + len(pts))))


AX = {'-x': (0, 0), '+x': (0, 1), '-y': (1, 0), '+y': (1, 1), '-z': (2, 0), '+z': (2, 1)}


def bx(m, x0, x1, y0, y1, z0, z1, skip='', tilt=None):
    """Box by extents; `skip` names the faces left out; `tilt(p)` moves its corners."""
    lo, hi = (min(x0, x1), min(y0, y1), min(z0, z1)), (max(x0, x1), max(y0, y1), max(z0, z1))
    for k, (a, s) in AX.items():
        if k in skip:
            continue
        b, c = [i for i in range(3) if i != a]
        pts = []
        for u, v in ((0, 0), (1, 0), (1, 1), (0, 1)):
            p = [0, 0, 0]
            p[a], p[b], p[c] = (lo, hi)[s][a], (lo, hi)[u][b], (lo, hi)[v][c]
            pts.append(tilt(p) if tilt else p)
        n = [0, 0, 0]
        n[a] = 1 if s else -1
        poly(m, pts, n)


def frustum(m, c, r0, r1, z0, z1, top=True, segs=4, a0=math.pi / 4):
    P = lambda r, i, z: (c[0] + r * math.cos(a0 + 2 * math.pi * i / segs),
                         c[1] + r * math.sin(a0 + 2 * math.pi * i / segs), z)
    for i in range(segs):
        am = a0 + 2 * math.pi * (i + .5) / segs
        q = [P(r0, i, z0), P(r0, i + 1, z0), P(r1, i + 1, z1), P(r1, i, z1)]
        poly(m, q[:3] if r1 < 1e-3 else q, (math.cos(am), math.sin(am), 0.3 if r0 >= r1 else -0.3))
    if top and r1 > 1e-3:
        poly(m, [P(r1, i, z1) for i in range(segs)], (0, 0, 1))


def link(m, c, t, s, L, W, r, hexa=True):
    """One chain link: a ring in the plane of t (along) and s (across), a triangular section."""
    n = t.cross(s).normalized()
    if hexa:
        ring = [(-.5, 0), (-.3, .5), (.3, .5), (.5, 0), (.3, -.5), (-.3, -.5)]
    else:
        ring = [(-.5, -.5), (-.5, .5), (.5, .5), (.5, -.5)]
    sec = []
    for u, v in ring:
        p = c + t * (u * L) + s * (v * W)
        d = (t * (u * L) + s * (v * W)).normalized()
        sec.append((p + d * r * .7, p - d * r * .7 + n * r, p - d * r * .7 - n * r, p))
    for A, B in zip(sec, sec[1:] + sec[:1]):
        mid = (A[3] + B[3]) / 2
        for i in range(3):
            j = (i + 1) % 3
            q = [A[i], A[j], B[j], B[i]]
            poly(m, q, sum(q, Vector()) / 4 - mid)


def chain(p0, p1, pitch=1.6, sag=0.45):
    p0, p1 = Vector(p0), Vector(p1)
    n = round((p1 - p0).length / pitch)
    P = lambda f: p0.lerp(p1, f) - Vector((0, 0, sag * 4 * f * (1 - f)))
    for i in range(n):
        a, b = P(i / n), P((i + 1) / n)
        t = (b - a).normalized()
        side = t.cross(Vector((1, 0, 0))).normalized()
        s = side if i % 2 == 0 else t.cross(side).normalized()
        link('zelazo', (a + b) / 2, t, s, (b - a).length + .5, .84, .16, i % 2 == 0)


STONE = ('kamien', 'kamien', 'kamien', 'kamien_ciemny', 'kamien_ciemny', 'kamien_cokol', 'kamien_cokol')


def courses(rng, F, a0, a1, zt, zb, out, size=(2.7, 1.75), hole=None, wet=-7.5):
    """Coursed blocks proud of a solid core. F(a, z, d) -> point; a along the wall, d out of it."""
    z, k = zt, 0
    up = (0, 0, 1)
    while z > zb + .3:
        h = size[1] * rng.uniform(.88, 1.12) * (1 + min(1.1, max(0, -z - 5) * .3))
        z0 = max(zb, z - h)
        n = max(1, round((a1 - a0) / size[0] / (1 if z > -5 else 1.35)))
        cuts = [a0] + sorted(a0 + (a1 - a0) * (i + (.5 if k % 2 else 0) * .7 + rng.uniform(-.13, .13)) / n
                             for i in range(1, n)) + [a1]
        for u0, u1 in zip(cuts, cuts[1:]):
            spans = [(u0, u1)]
            if hole:
                spans = hole(u0, u1, z0, z)
            for s0, s1 in spans:
                if s1 - s0 < .35:
                    continue
                d = rng.uniform(.1, .26)
                m = rng.choice(STONE if (z + z0) / 2 > wet else ('kamien_cokol', 'kamien_ciemny', 'kamien_cokol'))
                e, g = .06, .07
                q = [F(s0 + e, z0 + g, d), F(s1 - e, z0 + g, d), F(s1 - e, z - g, d), F(s0 + e, z - g, d)]
                poly(m, q, out)
                if z > -4.5:                                       # lower tops are never seen
                    poly(m, [q[3], q[2], F(s1 - e, z - g, 0), F(s0 + e, z - g, 0)], up)
        z, k = z0, k + 1


def lantern(x, y, z, h=3.4):
    """Stone post with a lantern standing on it."""
    bx('kamien_cokol', x - .93, x + .93, y - .95, y + .93, z - 2.7, z + .5, '-z')
    if V3[0]:                                                                             # damp and soot low on the shaft
        bx('kamien_cokol', x - .6, x + .6, y - .6, y + .6, z + .5, z + 1.55, '-z')
        bx('kamien_ciemny', x - .54, x + .54, y - .54, y + .54, z + 1.55, z + h, '-z+z')
    else:
        bx('kamien_ciemny', x - .55, x + .55, y - .55, y + .55, z + .5, z + h, '-z+z')
    bx('kamien', x - .78, x + .78, y - .78, y + .78, z + h, z + h + .35)
    t = z + h + .35
    frustum('latarnia', (x, y), .42, .62, t + .08, t + 1.25, top=False)
    for a in range(4):
        an = math.pi / 4 + a * math.pi / 2
        c, s = math.cos(an), math.sin(an)
        p0, p1 = Vector((x + .47 * c, y + .47 * s, t)), Vector((x + .68 * c, y + .68 * s, t + 1.3))
        w = Vector((-s, c, 0)) * .1
        o = Vector((c, s, 0)) * .09
        poly('zelazo', [p0 - w, p0 + o, p1 + o, p1 - w], (c + s, s - c, 0))
        poly('zelazo', [p0 + w, p0 + o, p1 + o, p1 + w], (c - s, s + c, 0))
    frustum('zelazo', (x, y), .98, 0, t + 1.28, t + 2.05)
    poly('zelazo', [(x + .7 * a, y + .7 * b, t + 1.28) for a, b in ((1, 1), (-1, 1), (-1, -1), (1, -1))], (0, 0, -1))


def tuft(rng, x, y, z, s=1.0):
    for _ in range(3):
        a = rng.uniform(0, 6.28)
        d, e = Vector((math.cos(a), math.sin(a), 0)), Vector((-math.sin(a), math.cos(a), 0))
        b = Vector((x, y, z)) + e * rng.uniform(-.2, .2)
        q = [b - d * .16 * s, b + d * .16 * s, b + e * .3 * s + Vector((0, 0, rng.uniform(.6, 1.0) * s))]
        poly('mech', q, e)
        poly('mech', q, -e)


def patch(rng, m, x, y, z, rx, ry, n=6):
    a0 = rng.uniform(0, 1)
    poly(m, [(x + rx * rng.uniform(.65, 1.1) * math.cos(a0 + i * 6.283 / n),
              y + ry * rng.uniform(.65, 1.1) * math.sin(a0 + i * 6.283 / n), z) for i in range(n)], (0, 0, 1))


def leaf(rng, hw, y0, y1, straps):
    """The lowered leaf: uneven planks across, worn in the middle, on beams, with curbs, iron straps and studs."""
    n = round((y1 - y0) / .98)
    ys = [y0] + [y0 + (y1 - y0) * (i + rng.uniform(-.14, .14)) / n for i in range(1, n)] + [y1]
    for k, (a, b) in enumerate(zip(ys, ys[1:])):
        g, z = .05, -rng.uniform(0, .05)
        e0, e1 = hw - rng.uniform(0, .3), hw - rng.uniform(0, .3)
        w0, w1 = hw * rng.uniform(.42, .62), hw * rng.uniform(.42, .62)
        new = V3[0] and {n // 3: 'deski', n - 3: 'belki'}.get(k)                             # two planks put in later
        if new:
            e0, e1 = (e0, hw - 1.15) if new == 'deski' else (hw - 1.2, e1)
        for m, u0, u1, dz in ([(new, -e0, e1, 0)] if new else
                              [('deski', -e0, -w0, 0), ('deski_wytarte', -w0, w1, -.04), ('deski', w1, e1, 0)]):
            poly(m, [(u0, a + g, z + (0 if u0 == -e0 else dz)), (u1, a + g, z + (0 if u1 == e1 else dz)),
                     (u1, b - g, z + (0 if u1 == e1 else dz)), (u0, b - g, z + (0 if u0 == -e0 else dz))], (0, 0, 1))
        for y, s in ((a + g, -1), (b - g, 1)):
            if (s < 0 and a == y0) or (s > 0 and b == y1):
                poly('deski', [(-e0, y, z), (e1, y, z), (e1, y, -.5), (-e0, y, -.5)], (0, s, 0))
        for x, s in ((-e0, -1), (e1, 1)):
            poly('deski', [(x, a + g, z), (x, b - g, z), (x, b - g, -.5), (x, a + g, -.5)], (s, 0, 0))
    bx('belki', -hw + .35, hw - .35, y0 + .1, y1 - .1, -.5, -.3, '+z-x+x-y+y')          # the planks' underside
    bx('belki', -hw + .3, hw - .3, y0 + .06, y1 - .06, -.32, -.3, '-z-x+x-y+y')          # dark between the planks
    for i in range(4):
        x = (-1 + 2 * i / 3) * (hw - .75)
        bx('belki', x - .4, x + .4, y0 + .15, y1 - .1, -1.35, -.5, '+z+y')
    for s in (-1, 1):
        bx('belki', s * (hw - .55), s * (hw + .02), y0 - .12, y1 - .2, -.06, .62, '-z',
           tilt=lambda p: (p[0], p[1], p[2] + (.07 * math.sin(p[1] * 1.7 + s) if p[2] > .3 else 0)))
        bx('zelazo', s * (hw - .62), s * (hw + .1), y0 + .15, y0 + .75, -.45, .74, '-z')  # the shoe the chain holds
        bx('zelazo', s * (hw - .62), s * (hw + .1), y1 - 1.5, y1 - 1.1, -.45, .74, '-z')
        x = s * straps
        bx('zelazo', x - .2, x + .2, y0 - .05, y1 - .3, -.3, .045, '-z+y')
        ns = 3 if y1 - y0 > 6 else 2
        for k in range(ns):
            frustum('zelazo', (x, y0 + .5 + (y1 - y0 - 1.6) * k / (ns - 1)), .17, 0, .045, .15)


def ramp(rng, K, y0):
    y1, drop = K['ramp']
    w = K['ramp_hw']
    n = 7
    Z = lambda y: drop * (y - y0) / (y1 - y0)
    for i in range(n):
        a, b = y0 + (y1 - y0) * i / n, y0 + (y1 - y0) * (i + 1) / n - .07
        e = w - rng.uniform(0, .25)
        m = 'deski' if i % 3 == 1 else 'deski_wytarte'
        poly(m, [(-e, a, Z(a)), (e, a, Z(a)), (e, b, Z(b) + .03), (-e, b, Z(b) + .03)], (0, 0, 1))
        poly('deski', [(-e, b, Z(b) + .03), (e, b, Z(b) + .03), (e, b, Z(b) - .3), (-e, b, Z(b) - .3)], (0, 1, 0))
    for s in (-1, 1):
        poly('belki', [(s * (w - .2), y0, -.02), (s * (w - .2), y1, drop), (s * (w - .2), y1, drop - .6),
                       (s * (w - .2), y0, drop - .6)], (s, 0, 0))


def town_side(rng, K):
    """Two piers at the gate (its lantern posts stand on them), the pit wall between them, footings under the gate."""
    hw, low = K['hw'], K['low']
    x0, x1, yf, top = K['pier']
    wx, wy, wt = K['wing']
    yb = wy + 5
    pit = K['hinge'] - .1
    bx('kamien_cokol', -x0 - .1, x0 + .1, pit, yb, low, -1.62 if hw > 5 else -.5, '-z-x+x+y')
    if hw < 5:                                                                            # the postern's stone landing
        bx('kamien_ciemny', -hw - .25, hw + .25, pit + .05, 8.45, -2.4, -.5, '-z+z')
        for i in range(3):
            u0, u1 = (-1 + 2 * i / 3) * (hw + .3) + .04, (-1 + 2 * (i + 1) / 3) * (hw + .3) - .04
            bx(('kamien', 'kamien_ciemny', 'kamien')[i], u0, u1, pit + .1, 8.5, -.5, -rng.uniform(0, .03), '-z')
    courses(rng, lambda a, z, d: Vector((a, pit - d, z)), -x0, x0, -1.7, low + 6, (0, -1, 0), size=(4.6, 2.5))
    for s in (-1, 1):
        bx('kamien_cokol', s * x0, s * x1, yf, yb, low, top - .3, '-z+y')
        bx('kamien', s * (x0 - .12), s * (x1 + .3), yf - .3, yf + 2.35, top - .3, top, '-z')
        courses(rng, lambda a, z, d: Vector((s * a, yf - d, z)), x0, x1, top - .3, low, (0, -1, 0), size=(1.7, 1.75))
        courses(rng, lambda a, z, d: Vector((s * (x0 - d), a, z)), yf, pit, top - .3, max(low + 3, -8.8), (-s, 0, 0),
                size=(2.2, 1.75))
        courses(rng, lambda a, z, d: Vector((s * (x1 + d), a, z)), yf, wy, top - .3, max(low + 3, -8.8), (s, 0, 0),
                size=(2.2, 1.75))
        bx('kamien_cokol', s * x1, s * wx, wy, yb, low, wt, '-z+y' + ('-x' if s > 0 else '+x'))
        courses(rng, lambda a, z, d: Vector((s * a, wy - d, z)), x1, wx, wt, low + 3, (0, -1, 0), size=(3.3, 2.0))
        # the chain's plate and ring on the gate's face
        ax, ay, az = K['anchor']
        bx('zelazo', s * ax - .5, s * ax + .5, ay + .05, ay + .75, az - .7, az + .5, '-z+y')
        bx('zelazo', s * ax - .13, s * ax + .13, ay - .32, ay + .05, az - .3, az + .1, '+y')
        patch(rng, 'mech', s * (x0 + x1) / 2, yf + .35, top + .03, 1.0, .45, 4)
        tuft(rng, s * (x1 - .3), yf + 1.5, top, .9)
        patch(rng, 'mech', s * (x1 + wx) / 2, wy + .5, wt + .03, 2.0, .45, 4)


def road_side(rng, K, y1, V, mud):
    """The road's abutment (its walked top to y1), the parapets with the two lanterns and the sloped apron."""
    hw = K['hw']
    y0, ye = -11.0, -15.2
    out = hw + 1.55
    low = K['low'] + (6 if hw > 5 else 2)
    # the walked slabs, uneven joints, the middle worn
    ny = max(3, round((y1 - y0) / 1.75))
    bx('kamien_cokol', -hw - .1, hw + .1, y0, y1, -.8, -.07, '-z-x+x-y+y')
    slab = [i for i in ('kamien_cokol', 'kamien', 'kamien_cokol', 'kamien_ciemny') for _ in range(3)]
    if V3[0]:
        slab = [slab[i] for i in (0, 3, 9, 6, 1, 4, 10, 7, 2, 5, 11, 8)]        # half of them dark, mixed
    q = 0
    for j in range(ny):
        a, b = y0 + (y1 - y0) * j / ny, y0 + (y1 - y0) * (j + 1) / ny
        nx = (4 if hw > 5 else 3) - j % 2
        c = [-hw] + [-hw + 2 * hw * (i + rng.uniform(-.12, .12)) / nx for i in range(1, nx)] + [hw]
        for u0, u1 in zip(c, c[1:]):
            m = V if abs(u0 + u1) < hw * .8 else rng.choice(('kamien_ciemny', V))
            z = -rng.uniform(0, .04)
            if V3[0]:
                m, q = slab[q % len(slab)], q + 1
            poly(m, [(u0 + .06, a + .06, z), (u1 - .06, a + .06, z), (u1 - .06, b - .06, z), (u0 + .06, b - .06, z)],
                 (0, 0, 1))
    # the apron: slabs sinking into the road
    Z = lambda y: -1.15 * (y - y0) / (ye - y0)
    yl = [y0, y0 - 1.5, y0 - 3.0, ye]
    for j, (a, b) in enumerate(zip(yl, yl[1:])):
        nx = 3 - j % 2
        for i in range(nx):
            u0, u1 = -hw + 2 * hw * i / nx, -hw + 2 * hw * (i + 1) / nx
            e = 0 if j < 2 else rng.uniform(-.5, .3)
            m = V if (i + j) % 2 else 'kamien_ciemny'
            if V3[0]:
                m = (('kamien_ciemny', 'kamien', 'kamien_cokol'), ('kamien', 'kamien_ciemny'),
                     ('kamien_cokol', 'kamien_ciemny', 'kamien_cokol'))[j][i]
            poly(m, [(u0 + .07, a - .06, Z(a)), (u1 - .07, a - .06, Z(a)),
                 (u1 - .07, b + e, Z(b + e)), (u0 + .07, b + e, Z(b + e))], (0, 0, 1))
    poly('kamien_cokol', [(-hw, y0, -.1), (hw, y0, -.1), (hw, ye + .3, -1.18), (-hw, ye + .3, -1.18)], (0, 0, 1))
    for s in (-1, 1):
        # the parapet: solid core, blocks on both sides, uneven coping
        bx('kamien_cokol', s * hw, s * out, ye + 1.2, y1, low if V != 'bruk' else -1.6, 1.0, '-z+z')
        # its end towards the road drops to a kerb stone
        kt, kd, km = (-.02, .2, 'kamien_cokol') if V3[0] else (.35, .5, 'kamien_ciemny')
        bx(km, s * (hw + .1), s * (out - .1), ye - .5, ye + 1.2, -1.8, kt, '-z',
           tilt=lambda p: (p[0], p[1], p[2] - (kd if p[1] < ye and p[2] > -1 else 0)))
        courses(rng, lambda a, z, d: Vector((s * (hw - d * .4), a, z)), ye + 1.2, y1, 1.0, -.1, (-s, 0, 0),
                size=(2.6, 1.0))
        c = [ye + 2.9] + [ye + 2.9 + (y1 + .1 - ye - 2.9) * (i + rng.uniform(-.1, .1)) / 3 for i in (1, 2)] + [y1 + .1]
        for a, b in zip(c, c[1:]):
            h = 1.32 + rng.uniform(-.06, .06)
            m = rng.choice(('kamien', 'kamien', 'kamien_ciemny'))
            if V3[0]:
                m = {0: 'kamien_ciemny', 1: 'kamien', 2: 'kamien_cokol'}[(c.index(a) + (s > 0)) % 3]
            bx(m, s * (hw - .22), s * (out + .22), a + .04, b - .04,
               1.0, h, '')
        lantern(s * (hw + .78), ye + 2.05, 1.0, 2.9)
        tuft(rng, s * (hw - .35), y0 - 1.6, Z(y0 - 1.6) - .05)
        tuft(rng, s * (out + .3), ye + 3.4, -1.1, 1.4)
        if mud:
            tuft(rng, s * (hw - .3), y1 - 1.1, -.08, .8)
    if V3[0]:                                                                              # mud carried in from the road
        for x, y, rx, ry, a0 in ((-hw * .45, -13.5, 1.9, 1.25, .3), (hw * .16, -13.9, 1.3, .95, 1.1),
                                 (hw * .6, -13.4, 1.5, 1.2, .7)):
            P = []
            for i in range(9):
                t, q = a0 + i * 6.283 / 9, rng.uniform(.72, 1.08)
                P.append([x + rx * q * math.cos(t), min(-12.0, y + ry * q * math.sin(t))])
            poly('bloto', [(u, v, Z(v) + .035) for u, v in P], (0, 0, 1))
    elif mud:                                                                              # wheel ruts dragged in from the road
        for x, ends in ((-hw * .4, (y1 + .1, ye + 1.2)), (hw * .42, (y0 + 2.6, ye + .6))):
            yt, yb = ends
            w = [(yb, .75), ((yb + y0) / 2, .42), (y0, .55), ((y0 + yt) / 2, .3), (yt, .05)]
            L = [(x - q * rng.uniform(.8, 1.2) + .1 * math.sin(y), y, min(0, Z(y)) + .05) for y, q in w]
            R = [(x + q * rng.uniform(.8, 1.2) + .1 * math.sin(y), y, min(0, Z(y)) + .05) for y, q in w]
            for i in range(4):
                poly('bloto', [L[i], R[i], R[i + 1], L[i + 1]], (0, 0, 1))
    return low, out


def build(ver, kind):
    GEO.clear()
    V3[0] = ver == 3
    K = KIND[kind]
    rng = random.Random(SEED[ver] + len(kind))
    hw = K['hw']
    town_side(rng, K)
    ramp(rng, K, K['hinge'] if hw > 5 else 8.5)
    if ver != 2:
        ya = -5.6
        low, out = road_side(rng, K, ya, 'kamien', True)
        bx('kamien_cokol', -out, out, ya - 2.0, ya, low, -.1, '-z-y+z')
        courses(rng, lambda a, z, d: Vector((a, ya + d, z)), -out, out, -.75, low, (0, 1, 0), size=(3.1, 1.9))
        for s in (-1, 1):
            courses(rng, lambda a, z, d: Vector((s * (out + d), a, z)), ya - 5.2, ya, 1.0, low + 5, (s, 0, 0),
                    size=(2.6, 1.7))
        bx('belki', -hw + .1, hw - .1, ya - .02, ya + .5, -.95, -.52, '-z-y')              # the sill the leaf rests on
        y0 = ya + .08
    else:
        y0 = stone_span(rng, K, kind)
    leaf(rng, hw, y0, K['hinge'], hw * .72)
    for s in (-1, 1):
        ax, ay, az = K['anchor']
        chain((s * (hw - .1), y0 + .45, .8), (s * ax, ay - .3, az - .15), 1.8 if ver == 2 else 1.6)


def stone_span(rng, K, kind):
    hw = K['hw']
    yp0, yp1 = (-3.0, -1.2) if kind == 'brama' else (-2.0, -.2)                          # the pier
    y1 = yp1 + .1
    low, out = road_side(rng, K, y1, 'bruk', False)
    low = K['low'] + 3
    a0, a1 = yp0 - 5.6, yp0                                                                # the arch's feet
    cy, R, zs = (a0 + a1) / 2, (a1 - a0) / 2, -4.3
    N = 7
    arc = [(cy - R * math.cos(math.pi * i / N), zs + R * .98 * math.sin(math.pi * i / N)) for i in range(N + 1)]
    crown = zs + R * .98

    def hole(u0, u1, z0, z1):
        """Cuts a block by the voussoir ring (r + 0.85) and the opening."""
        ro = R + .62
        zc = max(z0 + .4 * (z1 - z0), zs)
        if zc <= zs:
            l, r = cy - R, cy + R
        else:
            q = ro * ro - (zc - zs) ** 2
            if q <= 0:
                return [(u0, u1)]
            l, r = cy - math.sqrt(q), cy + math.sqrt(q)
        res = []
        if u0 < l:
            res.append((u0, min(u1, l)))
        if u1 > r:
            res.append((max(u0, r), u1))
        return res

    for s in (-1, 1):
        X = s * out
        # the spandrel wall round the arch
        poly('kamien_cokol', [(X, -14.0, -1.6), (X, -14.0, low), (X, a0, low)] + [(X, y, z) for y, z in arc]
             + [(X, a1, low), (X, y1, low), (X, y1, 1.0), (X, -14.0, 1.0)], (s, 0, 0))
        courses(rng, lambda a, z, d: Vector((s * (out + d), a, z)), -12.2, yp0, .95, -5.5, (s, 0, 0),
                size=(2.4, 1.6), hole=hole)
        for i in range(N):                                                                 # the voussoirs
            t0, t1 = math.pi * i / N + .008, math.pi * (i + 1) / N - .008
            r1 = R + (.95 if i != N // 2 else 1.2)
            P = lambda t, r, d: (s * (out + d), cy - r * math.cos(t), zs + r * .98 * math.sin(t))
            m = ('kamien', 'kamien_ciemny')[i % 2]
            q = [P(t0, R - .06, .32), P(t1, R - .06, .32), P(t1, r1, .32), P(t0, r1, .32)]
            poly(m, q, (s, 0, 0))
            poly(m, [q[3], q[2], P(t1, r1, 0), P(t0, r1, 0)], (0, -math.cos((t0 + t1) / 2), math.sin((t0 + t1) / 2)))
        # the pointed cutwater of the pier, up to a refuge with a capped pylon
        ym, tip = (yp0 + yp1) / 2, out + 1.9
        hy = (yp1 - yp0) / 2 + .35
        z, k = -.6, 0
        while z > low:
            h = 1.9 * (1 + max(0, -z - 7) * .12)
            z0, d = max(low, z - h), rng.uniform(-.07, .07)
            m = rng.choice(('kamien', 'kamien_ciemny')) if z > -7 else ('kamien_ciemny', 'kamien_cokol')[k % 2]
            for sy in (-1, 1):
                A, B = (X, ym + sy * (hy + d)), (s * (tip + d), ym)
                poly(m, [(*A, z0), (*B, z0), (*B, z), (*A, z)], (s * .5, sy, 0))
            poly(m, [(X, ym - hy - d, z), (s * (tip + d), ym, z), (X, ym + hy + d, z)], (0, 0, 1))
            z, k = z0, k + 1
        px, r = s * (hw + .95), .98
        bx('kamien_cokol', px - r - .2, px + r + .2, ym - r - .2, ym + r + .2, -.7, 1.0, '-z')
        for i in range(2):
            q = r - .06 * i + rng.uniform(-.05, .05)
            bx(('kamien', 'kamien_ciemny', 'kamien')[i], px - q, px + q, ym - q, ym + q, 1.0 + 2.32 * i + .04,
               1.0 + 2.32 * (i + 1) - .04, '-z')
        bx('kamien_ciemny', px - 1.25, px + 1.25, ym - 1.25, ym + 1.25, 5.65, 6.05, '')
        frustum('kamien_cokol', (px, ym), 1.62, 0, 6.05, 8.3)
        patch(rng, 'mech', s * (out + .75), ym, -.56, .5, .5, 4)
    for i in range(N):                                                                     # the vault
        (ya, za), (yb, zb) = arc[i], arc[i + 1]
        poly(('kamien_ciemny', 'kamien_cokol')[i % 2], [(-out, ya, za), (out, ya, za), (out, yb, zb), (-out, yb, zb)],
             (0, cy - (ya + yb) / 2, zs - (za + zb) / 2))
    # the arch's road foot stands in the bank, only the pier's face shows
    poly('kamien_cokol', [(-out, a1, zs), (out, a1, zs), (out, a1, low), (-out, a1, low)], (0, -1, 0))
    bx('kamien_cokol', -out, out, yp0, y1, low, -.1, '-z-y-x+x+z')                         # the pier's town face
    courses(rng, lambda a, z, d: Vector((a, y1 + d, z)), -out, out, -.75, low + 2.5, (0, 1, 0), size=(4.4, 2.3))
    bx('belki', -hw + .1, hw - .1, y1 - .02, y1 + .45, -.95, -.52, '-z-y')
    return y1 + .08


def emit(prefix='zwo'):
    obs = []
    for m, (vs, fs) in sorted(GEO.items()):
        rbx, hexc, rough = MATDEF[m]
        hexc = V3_COLOR.get(m, hexc) if V3[0] else hexc
        mt = bpy.data.materials.get(m) or bpy.data.materials.new(m)
        mt.use_nodes = True
        p = mt.node_tree.nodes['Principled BSDF']
        p.inputs['Base Color'].default_value = (*srgb(hexc), 1)
        p.inputs['Roughness'].default_value = rough
        p.inputs['Metallic'].default_value = .6 if m == 'zelazo' else 0
        if rbx == 'Neon':
            p.inputs['Emission Color'].default_value = (*srgb('#FFA94A'), 1)
            p.inputs['Emission Strength'].default_value = 4
        me = bpy.data.meshes.new(f'{prefix}_{m}__{rbx}')
        me.from_pydata(vs, [], fs)
        me.materials.append(mt)
        ob = bpy.data.objects.new(me.name, me)
        bpy.context.scene.collection.objects.link(ob)
        obs.append(ob)
    return obs


def stats(obs):
    P = [v.co for o in obs for v in o.data.vertices]
    T = {o.name: sum(len(f.vertices) - 2 for f in o.data.polygons) for o in obs}
    return sum(T.values()), T, [(round(min(p[i] for p in P), 2), round(max(p[i] for p in P), 2)) for i in range(3)]


if __name__ == '__main__':
    A = sys.argv
    ver = int(A[A.index('--version') + 1])
    for kind in ([A[A.index('--kind') + 1]] if '--kind' in A else ['brama', 'furtka']):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        build(ver, kind)
        obs = emit()
        n, t, box = stats(obs)
        print(f'v{ver} {kind}: {n} tris, {len(obs)} meshes, box {box}\n   {t}')
        if '--no-glb' not in A:
            f = os.path.join(HERE, f'v{ver}{"_furtka" if kind == "furtka" else ""}.glb')
            bpy.ops.export_scene.gltf(filepath=f, export_format='GLB', export_yup=True)
