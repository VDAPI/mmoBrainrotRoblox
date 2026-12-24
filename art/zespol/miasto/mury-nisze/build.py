"""miasto.mury-nisze (R28): three pieces that break up the terraces' bare retaining walls.

    python3 build.py   -> city_retain_niche_01.glb, city_retain_banner_01.glb, city_cliff_rock_01.glb, budzet.txt

Stone, moss and helpers from ../mur-oporowy (city_retain_*) and ../mur/kit.py.
Axes: 1 unit = 1 stud, Z up, flat back on y = 0 (against the wall's face), the front looks to -Y, z 0 = the ground;
the niche and the rock go on 1.5 under it. Meshes `mni_|mba_|mro_<colour>__<Roblox material>`, one per colour.
"""
import bpy, math, os, random, sys
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'mur'))
import kit                 # noqa: E402

kit.MATS.update({
    'fuga': ('3F3D3A', 'Slate', 0.97), 'k_dark': ('5E5C59', 'Slate', 0.95), 'k_mid': ('817E79', 'Slate', 0.93),
    'k_light': ('8E8B85', 'Slate', 0.92), 'mech_c': ('36522E', 'Grass', 1.0), 'woda': ('17585F', 'SmoothPlastic', 0.12),
    'ogien': ('FFB35C', 'Neon', 0.5), 'granat': ('1E2A44', 'Fabric', 0.95), 'zloto': ('C9A050', 'SmoothPlastic', 0.4),
    'skala': ('5C6168', 'Slate', 0.96), 'skala_c': ('4E545B', 'Slate', 0.97), 'szczelina': ('2B2F35', 'Slate', 1.0),
})
kit.NEON_STRENGTH = 4.0
LIMIT = {'city_retain_niche_01': (1800, 7), 'city_retain_banner_01': (500, 4), 'city_cliff_rock_01': (1200, 4)}


# ---------------------------------------------------------------- solids
def tilted(pts):
    """Newell normal of a polygon."""
    n = Vector((0, 0, 0))
    for a, b in zip(pts, pts[1:] + pts[:1]):
        n += Vector(((a[1] - b[1]) * (a[2] + b[2]), (a[2] - b[2]) * (a[0] + b[0]), (a[0] - b[0]) * (a[1] + b[1])))
    return n


def away(g, key, pts, c):
    """Polygon turned to look away from the point c."""
    pts = [Vector(p) for p in pts]
    m = sum(pts, Vector()) / len(pts)
    g.poly(key, pts if tilted(pts).dot(m - Vector(c)) >= 0 else pts[::-1])


def loft(g, key, rings, cap0=False, cap1=True, keys=None):
    """Closed rings of equal counts, one after another."""
    n = len(rings[0])
    for j, (r, s) in enumerate(zip(rings, rings[1:])):
        c = sum((Vector(p) for p in r + s), Vector()) / (2 * n)
        for i in range(n):
            k = (i + 1) % n
            q = [r[i], r[k], s[k], s[i]]
            away(g, keys[j] if keys else key, q, c)
    mid = [sum((Vector(p) for p in r), Vector()) / n for r in rings]
    if cap0:
        away(g, key, rings[0], mid[1])
    if cap1:
        away(g, keys[-1] if keys else key, rings[-1], mid[-2])


def block(g, key, x0, x1, y, z0, z1, back, rng, m=0.1, j=0.035, drop=(), ext='brtl'):
    """A hewn stone let into the wall: uneven worn face at y, bevelled edges back to `back` (> y)."""
    q = lambda: rng.uniform(0, j)
    o = [(x0 + q(), z0 + q()), (x1 - q(), z0 + q()), (x1 - q(), z1 - q()), (x0 + q(), z1 - q())]
    s = [(1, 1), (-1, 1), (-1, -1), (1, -1)]
    f = [(p[0] + a * (m + q()), y + rng.uniform(-j, j), p[1] + b * (m + q())) for p, (a, b) in zip(o, s)]
    g.poly(key, f)
    for i, side in enumerate('brtl'):
        if side in drop:
            continue
        k = (i + 1) % 4
        e = [(p[0], y + m, p[1]) for p in (o[i], o[k])]
        g.poly(key, [e[0], e[1], f[k], f[i]])
        if side in ext and back > y + m + 0.02:
            g.poly(key, [(o[i][0], back, o[i][1]), (o[k][0], back, o[k][1]), e[1], e[0]])


def solid(g, key, x0, x1, y0, y1, z0, z1, skip='b', t=0.0):
    """Plain box; `t` draws its top in on three sides (never the back)."""
    b = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)]
    u = [(x0 + t, y0 + t, z1), (x1 - t, y0 + t, z1), (x1 - t, y1, z1), (x0 + t, y1, z1)]
    kit.hexa(g, key, b, u, [{'b': 'b', 't': 't', 'k': 's2', 'l': 's3', 'r': 's1'}[c] for c in skip])


def cull(g, free=lambda n, m: True, rays=1500, seed=3):
    """Drops the faces nobody can see: from points all over a face no ray gets out. `free` limits the ways out."""
    v, f, own = [], [], []
    for key, (vs, fs) in g.d.items():
        for i, p in enumerate(fs):
            own.append((key, i))
            f.append([len(v) + k for k in range(len(p))])
            v += [vs[k] for k in p]
    tree = BVHTree.FromPolygons(v, f)
    rng = random.Random(seed)
    dead = {}
    for (key, i), p in zip(own, f):
        pts = [v[k] for k in p]
        n = tilted(pts).normalized()
        m = sum(pts, Vector()) / len(pts)
        seen = False
        for _ in range(rays):
            w = [rng.expovariate(1) ** 1.6 + 1e-4 for _ in pts]
            o = sum((q * a for q, a in zip(pts, w)), Vector()) / sum(w) + n * 0.004
            d = Vector([rng.gauss(0, 1) for _ in range(3)]).normalized()
            if d.dot(n) < 0:
                d = -d
            if d.z < -0.35 or d.y > 0.55:      # nobody looks from under the ground or out of the wall
                continue
            if tree.ray_cast(o, d)[0] is None:
                seen = True
                break
        if not seen:
            dead.setdefault(key, set()).add(i)
    for key, ii in dead.items():
        g.d[key] = (g.d[key][0], [p for i, p in enumerate(g.d[key][1]) if i not in ii])


# ---------------------------------------------------------------- 1. the niche fountain
def niche():
    g, r = kit.Geo('mni'), random.Random(28)
    tone = lambda *k: r.choice(k)
    HW, R, ZS, Y = 3.8, 2.35, 6.9, -1.5     # half the body, the opening's radius, its springing, the body's face
    N = 10
    arc = lambda rr, k, n=N: (rr * math.cos(math.pi * k / n), ZS + rr * math.sin(math.pi * k / n))
    # core: the piers, the spandrels over the arch, the recess
    for s in (-1, 1):
        a, b = sorted((s * R, s * HW))
        solid(g, 'fuga', a, b, Y + 0.03, 0, -1.5, ZS, 'bkt')
    for k in range(N):
        p, q = arc(R, k), arc(R, k + 1)
        g.poly('fuga', [(p[0], Y + 0.1, p[1]), (p[0], Y + 0.1, 10.6), (q[0], Y + 0.1, 10.6), (q[0], Y + 0.1, q[1])][::-1])
        g.poly(tone('k_dark', 'k_dark', 'k_mid'), [(p[0], Y - 0.2, p[1]), (q[0], Y - 0.2, q[1]), (q[0], -0.3, q[1]), (p[0], -0.3, p[1])][::-1])
    for s in (-1, 1):
        a, b = sorted((s * R, s * HW))
        solid(g, 'fuga', a, b, Y + 0.03, 0, ZS, 10.6, 'bkt')
    g.poly('fuga', [(R, -0.3, 1.0), (R, -0.3, ZS)] and [(-R, -0.3, 1.0), (R, -0.3, 1.0)] + [(arc(R, k)[0], -0.3, arc(R, k)[1]) for k in range(N + 1)])
    # recess: dark damp courses on its back
    zs = [2.4, 3.75, 5.1, 6.4, 7.7, 9.25]
    for i, (a, b) in enumerate(zip(zs, zs[1:])):
        w = R if b <= ZS else math.sqrt(max(0, R * R - (b - ZS) ** 2))
        w0 = R if a <= ZS else math.sqrt(R * R - (a - ZS) ** 2)
        cuts = [-1.0] + [[-0.35, 0.3], [0.05], [-0.4, 0.4], [-0.1], [0.0]][i] + [1.0]
        for u, v in zip(cuts, cuts[1:]):
            d = -0.3 - r.uniform(0.05, 0.11)
            g.poly('k_dark' if r.random() < 0.72 else 'k_mid', [(u * w0 + 0.04, d, a + 0.05), (v * w0 - 0.04, d, a + 0.05), (v * w - 0.04, d, b - 0.04), (u * w + 0.04, d, b - 0.04)])
    # piers: bonded quoins, a dark plinth under them
    cs = [1.0, 2.3, 3.55, 4.75, 5.9, 6.9]
    for s in (-1, 1):
        a, b = sorted((s * (R - 0.12), s * (HW + 0.22)))
        block(g, 'k_dark', a, b, Y - 0.32, -1.5, 0.98, 0, r, 0.16, drop='b')
        last = None
        for i, (z0, z1) in enumerate(zip(cs, cs[1:])):
            key = r.choice([k for k in ('k_mid', 'k_mid', 'k_light', 'k_dark') if k != last])
            last = key
            y = Y - r.uniform(0.0, 0.1)
            a, b = sorted((s * R, s * HW))
            if i % 2 and i < 4:                   # two stones in the course
                c = s * (R + 0.85)
                for p, q, k in ((s * R, c - s * 0.03, key), (c + s * 0.03, s * HW, 'k_dark' if key != 'k_dark' else 'k_mid')):
                    p, q = sorted((p, q))
                    block(g, k, p, q, y, z0 + 0.015, z1 - 0.015, -0.3, r, 0.08, ext='rl')
            else:
                block(g, key, a, b, y, z0 + 0.015, z1 - 0.015, -0.3, r, 0.08, ext='rl')
        a, b = sorted((s * (R - 0.16), s * (HW + 0.14)))      # impost under the arch
        block(g, 'k_light', a, b, Y - 0.28, ZS, ZS + 0.5, 0, r, 0.09, 0.02)
        # spandrel: stones between the ring and the outer edge
        for z0, z1, k in ((ZS + 0.52, ZS + 1.75, 'k_mid'), (ZS + 1.78, ZS + 2.75, 'k_dark'), (ZS + 2.78, 10.6, 'k_mid')):
            zz = z0 - ZS
            c = math.sqrt(max(0.0, 3.0 ** 2 - zz * zz)) if zz < 3 else 0.0
            a, b = sorted((s * max(c - 0.25, 0.9), s * HW))
            block(g, k, a, b, Y - r.uniform(0, 0.06), z0, z1, -0.3, r)
    # the ring of voussoirs, a taller keystone up to the cornice
    M = 9
    for k in range(M):
        t0, t1, key = k + 0.02, k + 0.98, ('k_mid', 'k_light', 'k_dark', 'k_mid')[k % 4]
        st = k == M // 2
        ro, y = (3.7, Y - 0.62) if st else (3.05 + r.uniform(-0.04, 0.06), Y - 0.3 - r.uniform(0, 0.07))
        o = [arc(R - (0.12 if st else 0), t0, M), arc(R - (0.12 if st else 0), t1, M), arc(ro, t1, M), arc(ro, t0, M)]
        if st:
            key = 'k_light'
            o = [(0.42, ZS + R - 0.16), (-0.42, ZS + R - 0.16), (-0.66, 10.62), (0.66, 10.62)]
        c = (sum(p[0] for p in o) / 4, sum(p[1] for p in o) / 4)
        f = [(p[0] + (c[0] - p[0]) * 0.12, y, p[1] + (c[1] - p[1]) * 0.12) for p in o]
        b = [(p[0], y + 0.09, p[1]) for p in o]
        w = [(p[0], Y + 0.12, p[1]) for p in o]
        cc = (c[0], Y + 0.5, c[1])
        away(g, key, f, cc)
        for i in range(4):
            j = (i + 1) % 4
            away(g, key, [b[i], b[j], f[j], f[i]], cc)
            if st or i in (0, 2):
                away(g, key, [w[i], w[j], b[j], b[i]], cc)
    # cornice: bed moulding, slabs with a slanted lip, a low gable of two raking slabs
    solid(g, 'k_dark', -HW - 0.05, HW + 0.05, Y - 0.22, 0, 10.6, 10.95, 'k')
    xs = [-4.25, -1.6, 1.35, 4.25]
    for a, b, k in zip(xs, xs[1:], ('k_mid', 'k_light', 'k_mid')):
        block(g, k, a + (0.03 if a > -4 else 0), b - (0.03 if b < 4 else 0), Y - 0.7 - r.uniform(0, 0.06), 10.95, 11.5, 0, r, 0.12, 0.03)
    yt = Y - 0.12
    g.poly('fuga', [(-3.7, yt, 11.45), (3.7, yt, 11.45), (0, yt, 12.8)])
    for a, b, k in ((-2.9, -1.02, 'k_dark'), (-0.95, 0.9, 'k_mid'), (0.97, 2.9, 'k_dark')):
        top = lambda x: 12.72 - abs(x) * 0.36
        p = [(a, 11.5), (b, 11.5), (b, top(b))] + ([(0, top(0))] if a < 0 < b else []) + [(a, top(a))]
        g.poly(k, [(x, yt - 0.08, z) for x, z in p])
    for s in (-1, 1):                         # raking slabs, each cut once
        for u0, u1, k in ((0.0, 0.5, 'k_light'), (0.515, 1.0, 'k_mid')):
            P = lambda u, d, y: (s * (4.1 * u) , y, 12.5 - 1.14 * u + d)
            y0 = Y - 0.55 - (0.06 if u0 else 0)
            sec = lambda u: [P(u, 0, y0 + 0.08), P(u, 0.42, y0), P(u, 0.5, y0 + 0.12), P(u, 0.5, 0), P(u, 0, 0)]
            loft(g, k, [sec(u0), sec(u1)], cap0=bool(u0))
    # the basin: a half round of dressed stones with a thick lip, water from the niche to its edge
    CY, K = -1.5, 9
    ang = lambda k: math.pi + math.pi * k / K
    pt = lambda rr, k, z: (rr * math.cos(ang(k)), CY + rr * math.sin(ang(k)), z)
    for k in range(K):
        g.poly('fuga', [pt(2.5, k, -0.5), pt(2.5, k + 1, -0.5), pt(2.5, k + 1, 2.6), pt(2.5, k, 2.6)])
    segs = [(0, 1.45), (1.45, 3.1), (3.1, 4.4), (4.4, 5.95), (5.95, 7.4), (7.4, 9)]
    foot = [(0, 2), (2, 3.6), (3.6, 5.5), (5.5, 7.1), (7.1, 9)]

    def ring(a, b, key, prof, e=0.03, inner=False):
        """Stone of the round from a to b (corners of the K-gon kept), prof = (radius, z) from the bottom up."""
        ks = [a + e] + [k for k in range(K + 1) if a + e + 0.2 < k < b - e - 0.2] + [b - e]
        for u, v in zip(ks, ks[1:]):
            f = lambda k: 1 / math.cos((k - math.floor(k) - 0.5) * math.pi / K) * math.cos(math.pi / K / 2)
            for (r0, z0), (r1, z1) in zip(prof, prof[1:]):
                g.poly(key, [pt(r0 * f(u + 1e-6), u, z0), pt(r0 * f(v - 1e-6), v, z0), pt(r1 * f(v - 1e-6), v, z1), pt(r1 * f(u + 1e-6), u, z1)])
        for k, sg in ((ks[0], 1), (ks[-1], -1)):
            q = [pt(rr, k, z) for rr, z in prof] + [pt(min(p[0] for p in prof) - 0.12, k, z) for z in (prof[-1][1], prof[0][1])]
            if 0.1 < k < K - 0.1:
                away(g, key, q, pt(sum(p[0] for p in prof) / len(prof), k + sg * 0.3, (prof[0][1] + prof[-1][1]) / 2))
    for a, b in foot:
        ring(a, b, 'k_dark', [(2.9, -1.5), (2.84, 0.55), (2.6, 0.8)])
    for i, (a, b) in enumerate(segs):
        ring(a, b, ('k_mid', 'k_dark', 'k_mid', 'k_light', 'k_mid', 'k_dark')[i], [(2.58, 0.8), (2.62, 2.32)])
    for i, (a, b) in enumerate([(0, 1.9), (1.9, 3.4), (3.4, 5.2), (5.2, 7.2), (7.2, 9)]):
        ring(a, b, ('k_mid', 'k_light', 'k_mid', 'k_dark', 'k_mid')[i], [(2.6, 2.28), (2.95, 2.46), (2.97, 2.86), (2.86, 2.95), (2.4, 2.95), (2.36, 2.6)], 0.025)
    g.poly('woda', [pt(2.42, k, 2.72) for k in range(K + 1)] + [(R, -0.3, 2.72), (-R, -0.3, 2.72)])
    # the ram: skull, muzzle, horns curled at its sides, on a round stone set in the recess
    hz = 5.75
    for a in range(1):
        c = [(1.3 * math.cos(2 * math.pi * i / 8 + 0.39), 1.3 * math.sin(2 * math.pi * i / 8 + 0.39) + hz) for i in range(8)]
        loft(g, 'k_mid', [[(x, -0.3, z) for x, z in c], [(x, -0.62, z) for x, z in c], [(x * 0.9, -0.72, hz + (z - hz) * 0.9) for x, z in c]])
    sec = lambda y, w, t, b, br: [(-w, y, hz + (t + b) / 2 + br), (-w * 0.55, y, hz + t), (w * 0.55, y, hz + t), (w, y, hz + (t + b) / 2 + br), (w * 0.62, y, hz + b), (-w * 0.62, y, hz + b)]
    loft(g, 'k_light', [sec(-0.6, 0.62, 0.95, -0.6, 0.15), sec(-1.35, 0.66, 0.98, -0.5, 0.2), sec(-1.75, 0.5, 0.62, -0.62, 0.05),
                        sec(-2.3, 0.34, 0.12, -0.86, -0.05), sec(-2.5, 0.27, -0.1, -0.82, -0.05)])
    g.poly('fuga', [(-0.16, -2.53, hz - 0.72), (0.16, -2.53, hz - 0.72), (0.2, -2.53, hz - 0.45), (-0.2, -2.53, hz - 0.45)])
    for s in (-1, 1):
        e = [(s * 0.53, -1.8, hz + 0.34), (s * 0.60, -1.62, hz + 0.22), (s * 0.62, -1.5, hz + 0.4), (s * 0.52, -1.66, hz + 0.56)]
        away(g, 'fuga', [(x + s * 0.04, y - 0.03, z) for x, y, z in e], (0, -1.2, hz + 0.3))
        rings = []
        for k in range(10):                    # horn: out of the brow, back, down and forward again
            t = k / 9
            a = math.radians(75 - 415 * t)
            rr = 0.8 * (1 - 0.6 * t)
            c = Vector((s * (0.38 + 0.98 * t ** 0.75), -1.22 - rr * math.cos(a) * -1 * 0.9, hz + 0.12 + rr * math.sin(a)))
            w = 0.4 * (1 - 0.78 * t) * min(1, 0.6 + 2.5 * t)
            d = Vector((0, 0.9 * math.cos(a), math.sin(a)))
            rings.append([tuple(c + d * w), tuple(c + Vector((s * w * 0.95, 0, 0))), tuple(c - d * w), tuple(c - Vector((s * w * 0.95, 0, 0)))])
        loft(g, 'k_mid', rings)
    # the jet into the basin
    jet = [(-2.42, hz - 0.6, 0.15), (-2.75, hz - 0.85, 0.14), (-2.98, hz - 1.6, 0.12), (-3.08, 2.7, 0.17)]
    loft(g, 'woda', [[(-w, y, z), (0, y - w, z), (w, y, z), (0, y + w, z)] for y, z, w in jet], cap1=False)
    # fire bowls on their posts at the sides, a low wing wall ties each to the body
    for s in (-1, 1):
        a, b = sorted((s * 3.85, s * 5.95))
        block(g, 'k_dark', a, b, -1.3, -1.5, 1.05, 0, r, 0.12, drop='b')
        block(g, 'k_mid', a, b, -1.18, 1.08, 2.3, 0, r, 0.1)
        block(g, 'k_light', a, b, -1.38, 2.33, 2.75, 0, r, 0.12)
        cx, cy = s * 5.02, -2.15
        sq = lambda h, z: [(cx - h, cy - h, z), (cx + h, cy - h, z), (cx + h, cy + h, z), (cx - h, cy + h, z)]
        loft(g, 'k_dark', [sq(0.96, -1.5), sq(0.94, 0.75), sq(0.74, 1.0)])
        loft(g, 'fuga', [sq(0.66, 0.9), sq(0.64, 3.8)], cap1=False)
        for z0, z1, k in ((1.02, 2.4, tone('k_mid', 'k_light')), (2.45, 3.62, 'k_mid' if s > 0 else 'k_dark')):
            h = 0.72 + r.uniform(-0.01, 0.02)
            loft(g, k, [sq(h, z0), sq(h - 0.02, z1 - 0.09), sq(h - 0.07, z1)], cap0=True)
        loft(g, 'k_light', [sq(0.74, 3.62), sq(0.93, 3.8), sq(0.93, 4.02), sq(0.8, 4.12)], cap0=True)
        oc = lambda h, z, n=8: [(cx + h * math.cos(2 * math.pi * (i + 0.5) / n), cy + h * math.sin(2 * math.pi * (i + 0.5) / n), z) for i in range(n)]
        loft(g, 'k_mid', [oc(0.5, 4.1), oc(0.52, 4.3), oc(0.9, 4.75), oc(0.98, 5.15), oc(0.8, 5.17)], cap1=False, keys=['k_dark', 'k_mid', 'k_light', 'k_dark'])
        g.poly('fuga', oc(0.84, 5.05))
        for dx, dy, h, w, lx in ((0, 0.05, 1.75, 0.42, 0.12), (-0.42, -0.12, 1.1, 0.3, -0.1), (0.42, -0.1, 1.25, 0.3, 0.12)):
            tri = lambda rr, z, ox=0, n=4: [(cx + dx + ox + rr * math.cos(2 * math.pi * i / n + dx), cy + dy + rr * math.sin(2 * math.pi * i / n + dx), z) for i in range(n)]
            b0, b1 = tri(w * 0.75, 4.95), tri(w, 4.95 + h * 0.34, lx * 0.3)
            loft(g, 'ogien', [b0, b1], cap1=False)
            tip = (cx + dx + lx, cy + dy, 5.0 + h)
            m = (cx + dx, cy + dy, 5.0 + h * 0.3)
            for i in range(4):
                away(g, 'ogien', [b1[i], b1[(i + 1) % 4], tip], m)
    # moss: at the basin's foot, on the wings, a corner of the cornice, under the lip where the water runs over
    for a, b, z in ((0.5, 1.9, 0.62), (5.6, 7.7, 0.62)):
        n = 5
        for i in range(n):
            u, v = a + (b - a) * i / n, a + (b - a) * (i + 1) / n
            h = lambda k: 0.62 + 0.36 * math.sin(math.pi * (k - a) / (b - a)) * (0.8 + 0.2 * math.sin(k * 9))
            g.poly('mech_c', [pt(2.93, u, z - 0.35 * math.sin(math.pi * (u - a) / (b - a))), pt(2.93, v, z - 0.35 * math.sin(math.pi * (v - a) / (b - a))), pt(2.7, v, h(v) + 0.12), pt(2.7, u, h(u) + 0.12)])
    flat = lambda key, y, pts: g.poly(key, pts and [(x, y, z) for x, z in pts])
    for p in ([(-0.62, 2.7), (-0.2, 2.7), (-0.28, 3.3), (-0.12, 3.9), (-0.3, 4.6), (-0.42, 4.6), (-0.5, 3.5)],
              ):      # algae where the jet splashes
        flat('mech_c', -0.44, p)
    for x0, x1, z, y in ((4.0, 5.2, 2.76, -1.3), (-5.9, -4.3, 2.76, -1.3), (-4.1, -2.3, 11.51, -2.1), (2.6, 3.9, 11.51, -2.1)):
        a = [(x0, y + 0.55), (x0 + 0.25, y), (x1 - 0.4, y - 0.03), (x1, y + 0.4), (x1 - 0.2, y + 0.9), (x0 + 0.2, y + 1.0)]
        g.poly('mech_c', [(x, yy, z + 0.02) for x, yy in a])
        g.poly('mech_c', [(x0 + 0.25, y - 0.12, z - 0.12), (x0 + 0.6, y - 0.16, z - 0.42), (x0 + 0.8, y - 0.14, z - 0.2), (x1 - 0.4, y - 0.14, z - 0.14), (x1 - 0.4, y - 0.03, z + 0.02), (x0 + 0.25, y, z + 0.02)])
    cull(g)
    return g


# ---------------------------------------------------------------- 2. the banner
def banner():
    g, r = kit.Geo('mba'), random.Random(11)
    W, TOP, CUT = 2.5, 11.25, 1.5
    B = 0.27                                    # gold hem
    xs = [-W, -W + B, -1.75, -1.25, -0.62, 0.0, 0.62, 1.25, 1.75, W - B, W]
    fold = [0.1, -0.05, 0.27, -0.04, 0.05, 0.08, 0.05, -0.06, 0.24, -0.02, 0.13]       # > 0 = towards the street
    bot = lambda x: CUT * (1 - abs(x) / W)      # swallowtail: the tips at z 0, the notch at CUT

    def P(i, t):
        """t 1 at the lintel .. 0 at the lower edge; the folds open downwards, the cloth leans to the wall."""
        x = xs[i]
        z = bot(x) + (TOP - bot(x)) * t
        amp = 0.35 + 1.15 * (1 - t)
        sway = 0.07 * math.sin((1 - t) * 4.2) * (1 - t)
        return (x + sway, -0.5 - fold[i] * amp - 0.05 * math.sin(t * 5.0 + 0.6), z)
    n = len(xs)
    ts = [0.0, None, 0.3, 0.62, 1.0]
    for i in range(n - 1):
        hem = i in (0, n - 2)
        for j in range(4):
            tt = lambda k, j=j: (B * 1.15 / (TOP - bot(xs[k]))) if ts[j] is None else ts[j]
            tu = lambda k, j=j: (B * 1.15 / (TOP - bot(xs[k]))) if ts[j + 1] is None else ts[j + 1]
            g.poly('zloto' if hem or j == 0 else 'granat', [P(i, tt(i)), P(i + 1, tt(i + 1)), P(i + 1, tu(i + 1)), P(i, tu(i))])
    for i, s in ((0, -1), (n - 1, 1)):          # the edges turned back to the wall: no slit behind the cloth
        for a, b in ((0.0, 0.3), (0.3, 0.62), (0.62, 1.0)):
            p, q = P(i, a), P(i, b)
            f = [p, q, (q[0] - s * 0.04, -0.16, q[2]), (p[0] - s * 0.04, -0.16, p[2])]
            away(g, 'zloto', f, (0, -0.3, p[2]))
    for i in range(n - 1):
        p, q = P(i, 0), P(i + 1, 0)
        away(g, 'granat', [p, q, (q[0], -0.16, q[2] + 0.05), (p[0], -0.16, p[2] + 0.05)], (0, -0.4, 6))
    # the town's key: the bow up, the bits to one side
    y, zc, m = -0.78, 7.55, 12
    c = lambda rr, k: (rr * math.cos(2 * math.pi * k / m), zc + rr * math.sin(2 * math.pi * k / m))
    for k in range(m):
        a, b, d, e = c(0.52, k), c(0.95, k), c(0.95, k + 1), c(0.52, k + 1)
        g.poly('zloto', [(p[0], y, p[1]) for p in (a, b, d, e)])
        away(g, 'zloto', [(b[0], y, b[1]), (d[0], y, d[1]), (d[0], y + 0.2, d[1]), (b[0], y + 0.2, b[1])], (0, y + 0.1, zc))
    for x0, x1, z0, z1 in ((-0.2, 0.2, 3.35, 6.65), (0.2, 1.0, 3.35, 3.85), (0.2, 0.8, 4.2, 4.65)):
        solid(g, 'zloto', x0, x1, y, y + 0.22, z0, z1, 'kt' if x0 < 0 else 'kl')
    # the stone lintel the cloth hangs from: a lipped cornice over a bed course, a corbel at each side
    cut = [-3.35, -1.2, 1.05, 3.35]
    for a, b, k in zip(cut, cut[1:], ('k_mid', 'k_mid', 'k_mid')):
        block(g, k, a + (0.03 if a > -3 else 0), b - (0.03 if b < 3 else 0), -1.2 - r.uniform(0, 0.05), 11.62, 12.25, 0, r, 0.13, 0.03)
    solid(g, 'k_dark', -3.12, 3.12, -0.95, 0, 11.12, 11.68, 'kt')
    for s in (-1, 1):
        sec = lambda x: [(x, 0, 9.75), (x, -0.32, 9.85), (x, -0.5, 10.45), (x, -0.88, 10.8), (x, -0.88, 11.14), (x, 0, 11.14)]
        loft(g, 'k_mid', [sec(s * 2.62), sec(s * 3.12)], cap0=True)
    for a, b, d in ((-2.6, -1.5, 0.5), (1.9, 2.9, 0.4)):           # soot and damp: darker tongues on the lip
        g.poly('k_dark', [(a, -1.1, 12.262), (b, -1.1, 12.262), (b - 0.2, -1.1 + d, 12.262), (a + 0.3, -1.1 + d, 12.262)])
    cull(g)
    return g


# ---------------------------------------------------------------- 3. the rock
class Hull:
    """Convex solid as a list of outward polygons, worked by cutting planes."""
    def __init__(self, x0, x1, y0, y1, z0, z1):
        v = [Vector((x, y, z)) for z in (z0, z1) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
        self.f = [[v[i] for i in q] for q in ((3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7))]

    def cut(self, p, n):
        """Takes away what lies on n's side of the plane through p."""
        p, n = Vector(p), Vector(n).normalized()
        out, rim = [], []
        for q in self.f:
            o = []
            for a, b in zip(q, q[1:] + q[:1]):
                u, v = (a - p).dot(n), (b - p).dot(n)
                if u <= 1e-6:
                    o.append(a)
                if (u <= 1e-6) != (v <= 1e-6):
                    c = a + (b - a) * (u / (u - v))
                    o.append(c)
                    rim.append(c)
                elif abs(u) <= 1e-6:
                    rim.append(a)
            o = [a for i, a in enumerate(o) if (a - o[i - 1]).length > 1e-4]
            if len(o) >= 3:
                out.append(o)
        if len(rim) >= 3:
            c = sum(rim, Vector()) / len(rim)
            e = n.orthogonal().normalized()
            w = n.cross(e)
            rim.sort(key=lambda q: math.atan2((q - c).dot(w), (q - c).dot(e)))
            o = [a for i, a in enumerate(rim) if (a - rim[i - 1]).length > 1e-3]
            if len(o) >= 3:
                out.append(o)
        self.f = out
        return self

    def copy(self):
        h = Hull(0, 1, 0, 1, 0, 1)
        h.f = [list(q) for q in self.f]
        return h


def rock():
    g, r = kit.Geo('mro'), random.Random(5)
    U = r.uniform

    def emit(h, key, low=None):
        for q in h.f:
            n = tilted(q).normalized()
            if n.y > 0.8 and max(p.y for p in q) > -1.2 or n.z < -0.9 and min(p.z for p in q) < -0.9:
                continue
            g.poly(key, q)

    def crag(x0, x1, yf, z0, z1, key, back=0.0, lean=0.1, l=1.0, rr=1.0, brk=0.5, slope=0.12):
        """One heavy block: front at yf, leaning back `lean` a stud, its corners struck off (l, rr: how much), its brow
        broken, a flat top sloping to the street."""
        h, w, H = Hull(x0, x1, yf, back, z0, z1), x1 - x0, z1 - z0
        h.cut(((x0 + x1) / 2, yf, z0 + 0.1), (U(-0.05, 0.05), -1, lean))
        h.cut((x0 + 0.24 * w * l, yf, z0 + H * 0.4), (-1, -U(0.75, 1.1), U(0.02, 0.16)))
        h.cut((x1 - 0.2 * w * rr, yf, z0 + H * 0.5), (1, -U(0.7, 1.15), U(-0.02, 0.18)))
        h.cut((x0 + w * U(0.55, 0.7), yf + lean * H, z1 - H * U(0.12, 0.2)), (U(0.12, 0.4), -1, U(0.55, 0.9)))
        h.cut(((x0 + x1) / 2, yf + 1.0, z1 - 0.02), (U(-0.08, 0.08), -slope, 1))
        if brk:
            h.cut((x0 + w * U(0.05, 0.2), yf + lean * H + 0.3, z1 - H * U(0.05, 0.16)), (-1, -0.45, U(0.7, 1.2)))
        return h
    S, C, D = 'skala', 'skala_c', 'szczelina'
    # core: whole behind every crack, dark up front, its sloped top rock like the rest
    A = [(-2.0, -1.5), (-2.0, 7.0), (-0.9, 12.7), (0.0, 12.7)]
    for (y0, z0), (y1, z1), k in zip(A, A[1:], (D, C, C)):
        g.poly(k, [(-12, y0, z0), (12, y0, z0), (12, y1, z1), (-12, y1, z1)])
    for x in (-12, 12):
        away(g, C, [(x, y, z) for y, z in A] + [(x, 0, -1.5)], (0, -1, 5))
    g.poly(C, [(12, 0, -1.5), (-12, 0, -1.5), (-12, 0, 12.7), (12, 0, 12.7)])

    def face(h, x, y, z, *cuts):
        """Shallow chisel cuts: the big fronts break into a few planes."""
        for dx, dz, n in cuts:
            h.cut((x + dx, y, z + dz), n)
        return h

    def halves(h, x, z, n, gap=0.2):
        n = Vector(n).normalized()
        return h.copy().cut(Vector((x, 0, z)) - n * gap / 2, n), h.copy().cut(Vector((x, 0, z)) + n * gap / 2, -n)
    def plug(h, y, z):
        """A dark back wall behind a split slab: no sky through its fissure."""
        for q in h.copy().cut((0, y, 0), (0, -1, 0)).cut((0, 0, z), (0, -0.2, 1)).f:
            n = tilted(q).normalized()
            if n.y < -0.9 or n.z > 0.5 and max(p.z for p in q) > 5:
                g.poly(D, q)
    # back row: broad slabs up to the ragged crest; the ends run 0.35 past the joint into the neighbour
    h = crag(-12.35, -7.3, -2.7, -1.5, 13.7, C, lean=0.05, l=0.6, rr=0.8, slope=0.25)
    emit(face(h, -9.6, -2.6, 9, (0.4, 0, (0.22, -1, 0.02))), C)
    h = crag(-7.15, -1.9, -2.75, -1.5, 15.0, S, lean=0.045, l=0.9, rr=0.7, slope=0.12)
    plug(h, -1.0, 14.1)
    for i, q in enumerate(halves(face(h, -4.6, -2.5, 9, (-0.5, 1, (-0.25, -1, 0.05))), -3.5, 10, (1, 0.1, 0.16), 0.24)):
        emit(q.cut((-2.5, -2, 13.7), (0.45, -0.5, 1)) if i else q, S)
    emit(crag(-1.8, 1.5, -3.0, -1.5, 13.3, C, lean=0.06, slope=0.3), C)
    h = crag(1.6, 8.0, -2.9, -1.5, 14.6, S, lean=0.05, l=0.7, rr=0.9, slope=0.16)
    plug(h, -1.0, 13.7)
    for i, q in enumerate(halves(face(h, 5.0, -2.7, 10, (0.5, 0, (0.2, -1, 0.08))), 4.0, 11, (1, 0.05, -0.2), 0.22)):
        emit(q if i else q.cut((2.8, -2, 13.5), (-0.4, -0.4, 1)), S)
    h = crag(8.15, 12.35, -3.1, -1.5, 13.9, C, lean=0.06, l=0.9, rr=0.6, slope=0.3)
    plug(h, -2.05, 10.4)
    for i, q in enumerate(halves(h, 10, 9.6, (0.12, -0.25, 1), 0.16)):       # a bedding joint, the upper half set back
        emit(q.cut((10.2, -2.35, 11), (0.1, -1, 0.12)) if i else q, C)
    # front row: heavy buttresses of unlike height and depth; the two broadest carry the mossy shelves
    hs = []
    h = crag(-12.3, -9.9, -3.9, -1.5, 9.4, S, lean=0.08, slope=0.7)
    emit(h, S)
    h = crag(-9.7, -3.1, -5.1, -1.5, 6.7, S, lean=0.09, l=0.8, rr=0.7, brk=0, slope=0.05)
    face(h, -6.6, -4.95, 1, (-0.6, 0, (-0.2, -1, 0.1)), (0.9, 0, (0.3, -1, 0.14)))
    p, q = halves(h, -5.3, 4, (1, -0.1, 0.12), 0.2)
    q.cut((-4, -4.55, 3), (0.15, -1, 0.1)).cut((-4, -4, 5.7), (0.05, -0.12, 1))
    hs += [p, q]
    emit(p, S)
    emit(q, S)
    h = crag(-2.9, 1.75, -4.4, -1.5, 11.4, C, lean=0.09, l=0.9, rr=0.9, slope=0.5)
    face(h, -0.6, -4.3, 3, (0.3, 0, (0.28, -1, 0.08)))
    for i, q in enumerate(halves(h, -0.6, 7.2, (-0.16, -0.2, 1), 0.16)):
        emit(q.cut((-0.6, -3.35, 9), (-0.15, -1, 0.1)) if i else q, C)
    h = crag(1.95, 7.6, -4.7, -1.5, 9.0, S, lean=0.08, l=0.8, rr=0.8, brk=0, slope=0.06)
    face(h, 4.8, -4.6, 2, (0.8, 0, (0.24, -1, 0.1)))
    p, q = halves(h, 3.75, 5, (1, -0.1, -0.1), 0.2)
    p.cut((3, -4.2, 4), (-0.15, -1, 0.1)).cut((3, -4, 7.5), (0, -0.12, 1))
    hs += [p, q]
    emit(p, C)
    emit(q, S)
    h = crag(7.8, 12.3, -4.2, -1.5, 5.4, C, lean=0.08, l=0.9, rr=0.9, slope=0.45)
    emit(face(h, 10, -4.1, 2, (-0.5, 0, (-0.24, -1, 0.1))), C)
    # moss on the shelves: the top's own outline laid over it, ragged tongues over its edge
    for h in hs:
        top = max((q for q in h.f if tilted(q).normalized().z > 0.9), key=lambda q: tilted(q).length, default=None)
        if not top:
            continue
        g.poly('mech', [p + Vector((0, 0, 0.09)) for p in top])
        for a, b in zip(top, top[1:] + top[:1]):
            e = b - a
            if e.length < 0.5 or a.y > -2.4 and b.y > -2.4:
                continue
            out = Vector((e.y, -e.x, 0)).normalized()
            n = max(2, round(e.length / 0.42))
            deep, o = (0.95, 1.15, 0.45, 0.3, 0.7, 0.55, 0.25), r.randrange(7)          # blunt tongues, no pennants
            u = [0.0] + [(k + U(-0.3, 0.3)) / n for k in range(1, n)] + [1.0]
            up = Vector((0, 0, 0.09))
            lo = [a + e * t + out * 0.13 - Vector((0, 0, U(0.3, 0.5) if k in (0, n) else deep[(k + o) % 7] * U(0.85, 1.15))) for k, t in enumerate(u)]
            for k in range(n):
                g.poly('mech', [a + e * u[k] + up, lo[k], lo[k + 1], a + e * u[k + 1] + up])
    # scree: boulders sunk in the ground at the foot, big ones by the walls, small ones out
    def boulder(x, y, s, h, key, a=0.0):
        b = Hull(-s, s, -s * 0.8, s * 0.8, -0.9, h)
        for t in (35, 140, 215, 320):
            t = math.radians(t + U(-18, 18))
            b.cut((s * 0.8 * math.cos(t), s * 0.66 * math.sin(t), h * 0.45), (math.cos(t), math.sin(t), U(0.25, 0.6)))
        b.cut((0, 0, h * 0.94), (U(-0.35, 0.35), U(-0.5, -0.1), 1))
        ca, sa = math.cos(a), math.sin(a)
        b.f = [[Vector((x + p.x * ca - p.y * sa, y + p.x * sa + p.y * ca, p.z)) for p in q] for q in b.f]
        emit(b, key)
    for x, y, s, h, k, a in ((-10.3, -4.4, 1.5, 2.2, C, 0.3), (-8.7, -5.2, 0.75, 0.9, S, 1.0), (-3.2, -4.75, 1.45, 2.5, S, -0.35), (-1.5, -5.1, 1.0, 1.2, C, 0.5), (-4.6, -5.35, 0.55, 0.6, C, 0.2),
                             (0.0, -5.35, 0.55, 0.55, S, 0.2), (2.0, -4.6, 1.5, 2.1, C, 0.15), (3.7, -5.2, 0.7, 0.8, S, -0.5), (7.9, -4.7, 1.5, 2.4, S, -0.2), (9.6, -5.0, 0.95, 1.1, C, 0.7), (11.2, -5.0, 0.6, 0.6, S, 0.1)):
        boulder(x, y, s, h, k, a)
    cull(g)
    return g


# ---------------------------------------------------------------- export
def save(name, g):
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    obs = g.build(bpy.context.scene.collection)
    tris = sum(len(p.vertices) - 2 for o in obs for p in o.data.polygons)
    co = [v.co for o in obs for v in o.data.vertices if True]
    used = [o.data.vertices[i].co for o in obs for p in o.data.polygons for i in p.vertices]
    lo, hi = [[f(c[i] for c in used) for i in range(3)] for f in (min, max)]
    import bmesh
    for o in obs:                                # drop the vertices the culled faces left
        b = bmesh.new()
        b.from_mesh(o.data)
        bmesh.ops.delete(b, geom=[v for v in b.verts if not v.link_faces], context='VERTS')
        b.to_mesh(o.data)
        b.free()
    bpy.ops.export_scene.gltf(filepath=os.path.join(HERE, name + '.glb'), export_format='GLB', export_yup=True)
    lt, lm = LIMIT[name]
    ok = tris <= lt and len(obs) <= lm
    line = (f'{name}: {tris}/{lt} tris, {len(obs)}/{lm} meshes, box x {lo[0]:.2f}..{hi[0]:.2f} y {lo[1]:.2f}..{hi[1]:.2f} '
            f'z {lo[2]:.2f}..{hi[2]:.2f} {"ok" if ok else "OVER"} | ' + ', '.join(f'{o.name} {sum(len(p.vertices) - 2 for p in o.data.polygons)}' for o in obs))
    print(line)
    return line


if __name__ == '__main__':
    bpy.ops.wm.read_factory_settings(use_empty=True)
    out = [save('city_retain_niche_01', niche()), save('city_retain_banner_01', banner()), save('city_cliff_rock_01', rock())]
    open(os.path.join(HERE, 'budzet.txt'), 'w').write('\n'.join(out) + '\n')
