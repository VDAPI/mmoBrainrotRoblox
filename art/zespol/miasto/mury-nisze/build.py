"""miasto.mury-nisze (R28) v2: a fountain niche, a banner and the castle rock's two modules.

    python3 build.py   -> city_retain_niche_01.glb, city_retain_banner_01.glb, city_cliff_rock_01.glb,
                          city_cliff_rock_02.glb, budzet.txt

Stone, moss and helpers from ../mur-oporowy (city_retain_*) and ../mur/kit.py.
Axes: 1 unit = 1 stud, Z up, flat back on y = 0 (against the wall's face), the front looks to -Y, z 0 = the ground;
the niche goes on 1.5 under it.
The rock stands in the axes of ../skala-zamkowa (y 0 = the run's line, the ground at z 2, the terrace behind at z 18). Meshes `mni_|mba_|mro_<colour>__<Roblox material>`, one per colour.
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
    'brud': ('262734', 'Fabric', 1.0),
    'skala': ('6B6A67', 'Slate', 0.96), 'jasna': ('7F7A72', 'Slate', 0.94), 'ciemna': ('474644', 'Slate', 1.0),
})
kit.NEON_STRENGTH = 0.7
LIMIT = {'city_retain_niche_01': (1800, 7), 'city_retain_banner_01': (500, 4), 'city_cliff_rock_01': (1200, 4),
         'city_cliff_rock_02': (1200, 4)}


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


def cull(g, limit=0.55, rays=1500, seed=3):
    """Drops the faces nobody can see: from points all over a face no ray gets out. `limit`: how far back (+Y) a look may go."""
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
            if d.z < -0.35 or d.y > limit:     # nobody looks from under the ground or out of the wall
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
    # the ram: a long wedge of a face under a heavy brow, big horns curled flat beside it, on a dark round stone
    hz = 6.2
    c = [(1.35 * math.cos(2 * math.pi * i / 8 + 0.39), 1.35 * math.sin(2 * math.pi * i / 8 + 0.39) + hz) for i in range(8)]
    loft(g, 'k_dark', [[(x, -0.4, z) for x, z in c], [(x, -0.7, z) for x, z in c]])

    def sec(y, z, w, h, t=0.6, b=0.6):
        """Six-sided section leaning with the face: (y, z) its middle, w half its width, h half its height."""
        return [(-w, y, z), (-w * t, y - 0.06, z + h), (w * t, y - 0.06, z + h), (w, y, z), (w * b, y + 0.12, z - h), (-w * b, y + 0.12, z - h)]
    loft(g, 'k_light', [sec(-0.6, hz + 0.1, 0.62, 0.8), sec(-1.5, hz + 0.24, 0.72, 0.62), sec(-1.78, hz + 0.02, 0.56, 0.52),
                        sec(-2.3, hz - 0.62, 0.36, 0.34, 0.7, 0.7), sec(-2.5, hz - 0.86, 0.4, 0.3, 0.6, 0.6)])
    for s in (-1, 1):
        # brow ridge and the dark eye under it, a nostril
        on = lambda x, v, d=0.0: (s * x, -1.84 - 0.52 * v - 0.85 * d, hz + 0.54 - 0.82 * v + 0.53 * d)      # the front plane
        away(g, 'fuga', [on(0.09, 0.2, 0.03), on(0.4, 0.0, 0.03), on(0.375, 0.5, 0.03), on(0.18, 0.58, 0.03)], (0, -1.0, hz))
        ridge = lambda x, v: [on(x, v), on(x, v + 0.04, 0.2), on(x, v - 0.3)]
        loft(g, 'k_light', [ridge(0.04, 0.24), ridge(0.6, -0.12)], cap0=True)
        away(g, 'fuga', [(s * 0.08, -2.6, hz - 0.8), (s * 0.24, -2.58, hz - 0.72), (s * 0.24, -2.57, hz - 0.88)], (0, -2.0, hz - 0.8))
        rings, K1 = [], 9
        for k in range(K1 + 1):                # horn: up off the brow, out, down, and in again beside the cheek
            t = k / K1
            a = math.radians(128 - 455 * t)
            rr = 0.86 * (1 - 0.68 * t)
            cx = 1.08 - 0.02 * t
            c = Vector((s * (cx + rr * math.cos(a)), -1.25 - 0.75 * t, hz + 0.22 + rr * 1.05 * math.sin(a)))
            w = 0.36 * (1 - 0.74 * t)
            d = Vector((s * math.cos(a), 0, math.sin(a)))
            rings.append([tuple(c + d * w), tuple(c + Vector((0, -w * 1.1, 0))), tuple(c - d * w), tuple(c + Vector((0, w * 1.1, 0)))])
        loft(g, 'k_mid', rings)
    # the jet out of its mouth into the basin
    jet = [(-2.42, hz - 1.02, 0.15), (-2.72, hz - 1.2, 0.14), (-2.95, hz - 1.95, 0.12), (-3.05, 2.7, 0.17)]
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
        for dx, dy, h, w, lx in (((-0.08, 0.05, 2.35, 0.44, 0.16), (-0.46, -0.14, 0.85, 0.27, -0.12), (0.4, -0.12, 1.45, 0.32, 0.16)) if s < 0 else
                                 ((0.12, 0.05, 1.85, 0.42, -0.2), (-0.4, -0.1, 1.3, 0.32, -0.02), (0.5, -0.14, 0.7, 0.25, 0.1))):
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
    for x0, x1, z, y in ((4.0, 5.2, 2.76, -1.3), (-5.9, -4.3, 2.76, -1.3), (-4.1, -2.3, 11.51, -2.1), (2.6, 3.9, 11.51, -2.1)):
        a = [(x0, y + 0.55), (x0 + 0.25, y), (x1 - 0.4, y - 0.03), (x1, y + 0.4), (x1 - 0.2, y + 0.9), (x0 + 0.2, y + 1.0)]
        g.poly('mech_c', [(x, yy, z + 0.02) for x, yy in a])
        g.poly('mech_c', [(x0 + 0.25, y - 0.12, z - 0.12), (x0 + 0.6, y - 0.16, z - 0.42), (x0 + 0.8, y - 0.14, z - 0.2), (x1 - 0.4, y - 0.14, z - 0.14), (x1 - 0.4, y - 0.03, z + 0.02), (x0 + 0.25, y, z + 0.02)])
    cull(g)
    return g


# ---------------------------------------------------------------- 2. the banner
def banner():
    g, r = kit.Geo('mba'), random.Random(11)
    W, TOP, LOW, CUT = 2.5, 10.3, 0.5, 1.5
    B = 0.27                                    # gold hem
    xs = [-W, -W + B, -1.72, -1.15, -0.58, 0.0, 0.62, 1.2, 1.74, W - B, W]
    fold = [0.03, -0.13, 0.17, -0.12, 0.15, -0.14, 0.16, -0.11, 0.17, -0.13, 0.04]     # four ridges, > 0 = to the street
    bot = lambda x: LOW + CUT * (1 - abs(x) / W)          # swallowtail
    dirt = [0.9, 0.9, 1.25, 1.0, 1.35, 1.05, 0.8, 1.2, 1.45, 1.1, 1.1]                # how high the street's mud climbs

    def P(i, z, back=0.0):
        """Deep folds from the rod down, the lower fifth swung out from the wall."""
        x, q = xs[i], max(0.0, (4.2 - z) / 4.2)
        return (x * (1 + 0.03 * q) + 0.05 * math.sin(z * 0.9) * q, -0.88 - fold[i] * (0.9 + 0.35 * q) - 0.42 * q ** 1.6 + back, z)
    n = len(xs)
    rows = [lambda i: bot(xs[i]), lambda i: bot(xs[i]) + B * 1.15, lambda i: bot(xs[i]) + B * 1.15 + dirt[i], lambda i: 4.2, lambda i: TOP]
    for i in range(n - 1):
        hem = i in (0, n - 2)
        for j in range(4):
            q = [(i, rows[j](i)), (i + 1, rows[j](i + 1)), (i + 1, rows[j + 1](i + 1)), (i, rows[j + 1](i))]
            g.poly('zloto' if j == 0 or hem else 'brud' if j == 1 else 'granat', [P(a, z) for a, z in q])
        for a, b in ((0, 1), (1, 2), (2, 3), (3, 4)):
            q = [(i, rows[a](i)), (i + 1, rows[a](i + 1)), (i + 1, rows[b](i + 1)), (i, rows[b](i))]
            g.poly('granat', [P(k, z, 0.035) for k, z in q][::-1])
    # the gilt rod across the corbels, a knob at each end, the cloth's loops over it
    RY, RZ = -0.88, 10.62
    octo = lambda x, h, m=6: [(x, RY + h * math.cos(2 * math.pi * k / m), RZ + h * math.sin(2 * math.pi * k / m)) for k in range(m)]
    loft(g, 'zloto', [octo(-3.3, 0.12), octo(3.3, 0.12)], cap1=False)
    for s in (-1, 1):
        loft(g, 'zloto', [octo(s * 3.2, 0.14), octo(s * 3.36, 0.24), octo(s * 3.6, 0.08)], cap0=True)
    for x in (-2.12, -1.06, 0.0, 1.06, 2.12):
        a, b = x - 0.2, x + 0.2
        pr = [(RY - 0.17, TOP - 0.12), (RY - 0.2, RZ + 0.08), (RY, RZ + 0.2), (RY + 0.2, RZ + 0.08), (RY + 0.17, TOP - 0.12)]
        for (y0, z0), (y1, z1) in zip(pr, pr[1:]):
            g.poly('granat', [(a, y0, z0), (b, y0, z0), (b, y1, z1), (a, y1, z1)])
    # the town's key: the bow up, the bits to one side
    y, zc, m = -1.13, 7.35, 12
    c = lambda rr, k: (rr * math.cos(2 * math.pi * k / m), zc + rr * math.sin(2 * math.pi * k / m))
    for k in range(m):
        a, b, d, e = c(0.52, k), c(0.95, k), c(0.95, k + 1), c(0.52, k + 1)
        g.poly('zloto', [(p[0], y, p[1]) for p in (a, b, d, e)])
        away(g, 'zloto', [(b[0], y, b[1]), (d[0], y, d[1]), (d[0], y + 0.2, d[1]), (b[0], y + 0.2, b[1])], (0, y + 0.1, zc))
    for x0, x1, z0, z1 in ((-0.2, 0.2, 3.35, 6.45), (0.2, 1.0, 3.35, 3.85), (0.2, 0.8, 4.2, 4.65)):
        solid(g, 'zloto', x0, x1, y, y + 0.22, z0, z1, 'kt' if x0 < 0 else 'kl')
    # the stone lintel the cloth hangs from: a lipped cornice over a bed course, a corbel at each side
    cut = [-3.35, -1.2, 1.05, 3.35]
    for a, b, k in zip(cut, cut[1:], ('k_mid', 'k_mid', 'k_mid')):
        block(g, k, a + (0.03 if a > -3 else 0), b - (0.03 if b < 3 else 0), -1.2 - r.uniform(0, 0.05), 11.62, 12.25, 0, r, 0.13, 0.03)
    solid(g, 'k_mid', -3.12, 3.12, -0.62, 0, 11.12, 11.68, 'kt')
    for s in (-1, 1):
        sec = lambda x: [(x, 0, 9.75), (x, -0.34, 9.8), (x, -0.62, 10.35), (x, -1.08, 10.6), (x, -1.08, 11.14), (x, 0, 11.14)]
        loft(g, 'k_mid', [sec(s * 2.62), sec(s * 3.12)], cap0=True)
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


RAKE = -0.2                  # both ends of a module lean alike (dx per stud up), so neighbours lock into each other
# A block: (left joint, right joint, front y, bed under it, bed over it, tone, strikes (left, right corner), brow, mossy).
# Joints are x at z 10, beds z at x 0 (they climb to the right with the module's dip).
ROCKS = {
    1: dict(seed=5, dip=11, blocks=[
        # front: a broad shelf left of the middle, the pillar right of it, a low step at the end
        (-12.3, -7.6, -4.3, -9, 9.6, 'skala', (0.5, 1.9), 1.3, 0), (-7.6, 3.3, -5.2, -9, 6.6, 'skala', (1.5, 0.5), 0, 1),
        (3.3, 8.3, -5.5, -9, 9.0, 'skala', (1.1, 1.7), 0, 0), (3.3, 8.3, -4.2, 9.0, 13.4, 'skala', (1.0, 1.9), 1.0, 0),
        (8.3, 12.3, -4.3, -9, 4.0, 'jasna', (0.3, 1.2), 0, 1),
        # middle bed
        (-12.3, -4.1, -3.2, 6.0, 13.6, 'skala', (0.4, 1.8), 1.2, 0), (-4.1, 4.0, -4.0, 6.0, 11.6, 'skala', (1.6, 0.3), 0, 1),
        (7.6, 12.3, -3.2, 3.0, 11.0, 'skala', (0.3, 1.3), 1.0, 0),
        # the top bed, up to the parapet
        (-12.3, -7.2, -2.1, 12.0, 30, 'skala', (0.3, 0.9), 0, 0), (-7.2, 2.6, -2.9, 10.5, 30, 'jasna', (1.6, 0.9), 0, 0),
        (2.6, 8.0, -2.1, 10.5, 30, 'skala', (0.4, 0.3), 0, 0), (8.0, 12.3, -2.9, 10.0, 30, 'skala', (1.4, 0.4), 0, 0)],
        boulders=[(-10.6, -4.4, 1.35, 1.9, 'jasna', 0.3), (-8.6, -5.1, 0.7, 0.8, 'skala', 1.0), (2.4, -5.2, 1.35, 1.9, 'skala', -0.35),
                  (4.4, -5.75, 0.6, 0.7, 'jasna', 0.4), (9.6, -4.5, 1.5, 2.4, 'skala', 0.2), (11.2, -4.9, 0.7, 0.8, 'jasna', 0.8)]),
    2: dict(seed=12, dip=14, blocks=[
        # front: a stout pillar at the left, a high broad shelf right of the middle, a long low step under it
        (-12.3, -9.0, -4.0, -9, 7.4, 'skala', (0.3, 0.5), 0, 1), (-9.0, -3.2, -5.5, -9, 10.2, 'skala', (1.9, 1.2), 0, 0),
        (-9.0, -3.2, -4.2, 10.2, 15.4, 'skala', (1.8, 1.4), 1.2, 0),
        (-3.2, 1.2, -4.2, -9, 4.6, 'jasna', (0.4, 1.4), 0, 1), (1.2, 12.3, -5.1, -9, 3.9, 'skala', (1.8, 0.5), 0, 0),
        (-3.2, 7.6, -4.0, 3.9, 9.8, 'skala', (0.8, 2.0), 0, 1), (7.6, 12.3, -3.7, 3.9, 6.2, 'skala', (0.4, 0.6), 0, 1),
        # middle and top beds
        (7.0, 12.3, -2.9, 6.0, 11.0, 'skala', (1.4, 0.4), 1.0, 0),
        (-12.3, -8.4, -2.9, 7.0, 15.6, 'skala', (0.3, 0.4), 1.0, 0), (-3.9, 2.0, -3.0, 9.5, 30, 'jasna', (0.4, 1.7), 0, 0),
        (2.0, 12.3, -2.2, 9.5, 30, 'skala', (0.5, 0.3), 0, 0), (-12.3, -3.9, -2.1, 14.0, 30, 'skala', (0.3, 0.3), 0, 0)],
        boulders=[(-2.4, -4.6, 1.5, 2.4, 'skala', -0.3), (-0.6, -5.0, 0.8, 0.9, 'jasna', 0.5), (-10.4, -4.5, 1.1, 1.5, 'skala', 0.2),
                  (7.4, -5.2, 1.3, 1.6, 'jasna', 0.3), (9.0, -5.6, 0.6, 0.6, 'skala', -0.5)]),
}


def rock(kind):
    """A 24-stud module of the castle rock: dipping beds that step back upwards, a dressed parapet over all its length."""
    spec = ROCKS[kind]
    g, r = kit.Geo('mro'), random.Random(spec['seed'])
    kit.MATS['mech'] = ('3B5B33', 'Grass', 1.0)
    U, T = r.uniform, math.tan(math.radians(spec['dip']))
    RIM, GAP, GROUND = 17.62, 0.05, 2.0

    def emit(h, key):
        for q in h.f:
            n = tilted(q).normalized()
            if n.y > 0.8 or min(p.z for p in q) < -1.4 and n.z < -0.9:
                continue
            g.poly(key, q)
    # the core: dark rock behind every joint
    A = [(-2.6, -1.5), (-2.4, 6.0), (-1.5, 9.0), (-1.35, 17.6)]
    for (y0, z0), (y1, z1) in zip(A, A[1:]):
        g.poly('ciemna', [(-12, y0, z0), (12, y0, z0), (12, y1, z1), (-12, y1, z1)])
    shelves = []
    for x0, x1, yf, b0, b1, key, (l, rr), brow, mossy in spec['blocks']:
        h = Hull(-20, 20, yf, -1.0, -1.5, RIM)
        w = x1 - x0
        k = lambda x: RAKE * (1 if abs(x) > 12 else 1 + 0.55 * math.sin(round(x) * 2.3))           # inner joints rake unevenly
        h.cut((x0 + GAP, 0, 10), (-1, 0, k(x0))).cut((x1 - GAP, 0, 10), (1, 0, -k(x1)))
        if b0 > -5:
            h.cut((0, 0, b0 + GAP), (T, 0, -1))
        if b1 < 25:
            h.cut((0, yf, b1 - GAP), (-T, -0.05, 1))
        z0, z1 = max(-1.5, b0 + T * (x0 + x1) / 2), min(RIM, b1 + T * (x0 + x1) / 2)
        H, xm, zm = z1 - z0, (x0 + x1) / 2, (z0 + z1) / 2
        lean = 0.02 if z1 >= RIM else 0.1
        side = lambda x: x + k(x) * (zm - 10)
        h.cut((xm, yf, max(z0, GROUND)), (U(-0.04, 0.04), -1, lean))
        if w > 7.5:                             # a broad front breaks into two or three planes
            c = xm + w * U(-0.12, 0.12)
            h.cut((c, yf + 0.02, max(z0, GROUND)), (-0.07 if z1 >= RIM else -0.17, -1, lean + 0.02)).cut((c + 0.8, yf + 0.02, max(z0, GROUND)), (0.09 if z1 >= RIM else 0.2, -1, lean + 0.03))
        h.cut((side(x0) + l, yf, zm), (-1, -U(0.75, 1.1) * max(1, l), k(x0) + U(-0.02, 0.05)))
        h.cut((side(x1) - rr, yf, zm), (1, -U(0.75, 1.1) * max(1, rr), -k(x1) + U(-0.02, 0.05)))
        if brow:
            h.cut((xm + w * U(-0.1, 0.2), yf + 0.2, z1 - brow), (U(-0.3, 0.1), -1, U(0.7, 1.0)))
        elif z1 >= RIM:
            h.cut((xm, yf + 0.35, RIM - 0.1), (U(-0.1, 0.1), -1, 0.9))
        else:
            h.cut((xm, yf + 0.22, z1 - 0.05), (-T, -1, 1.0))
        if mossy:
            shelves.append(h)
        emit(h, key)
    for h in shelves:
        top = max((q for q in h.f if tilted(q).normalized().z > 0.9), key=lambda q: tilted(q).length, default=None)
        if not top:
            continue
        up = Vector((0, 0, 0.09))
        g.poly('mech', [p + up for p in top])
        for a, b in zip(top, top[1:] + top[:1]):
            e = b - a
            if e.length < 0.5 or a.y > -2.6 and b.y > -2.6 or abs(e.y) > abs(e.x) * 1.5:
                continue
            out = Vector((e.y, -e.x, 0)).normalized()
            n = max(2, round(e.length / 0.55))
            deep, o = (0.5, 0.62, 0.3, 0.2, 0.42, 0.34, 0.2), r.randrange(7)          # blunt tongues, no pennants
            u = [0.0] + [(k + U(-0.3, 0.3)) / n for k in range(1, n)] + [1.0]
            lo = [a + e * t + out * (0.1 + 0.4 * d) - Vector((0, 0, d)) for t, d in
                  ((t, U(0.2, 0.35) if k in (0, n) else deep[(k + o) % 7] * U(0.85, 1.15)) for k, t in enumerate(u))]
            for k in range(n):
                g.poly('mech', [a + e * u[k] + up, lo[k], lo[k + 1], a + e * u[k + 1] + up])

    def boulder(x, y, s, h, key, a=0.0):
        b = Hull(-s, s, -s * 0.8, s * 0.8, -0.9, h)
        for t in (35, 140, 215, 320):
            t = math.radians(t + U(-18, 18))
            b.cut((s * 0.8 * math.cos(t), s * 0.66 * math.sin(t), h * 0.45), (math.cos(t), math.sin(t), U(0.25, 0.6)))
        b.cut((0, 0, h * 0.94), (U(-0.35, 0.35), U(-0.5, -0.1), 1))
        ca, sa = math.cos(a), math.sin(a)
        for q in b.f:
            if tilted(q).normalized().z > -0.9:
                g.poly(key, [Vector((x + p.x * ca - p.y * sa, y + p.x * sa + p.y * ca, p.z + GROUND)) for p in q])
    for b in spec['boulders']:
        boulder(*b)

    # the parapet, as on the old modules: two courses of ashlar and a coping, flat from z 17.6 to 20.5
    def cuts(n, a=-12.0, b=12.0):
        w = (b - a) / n
        return [a] + [a + w * (i + U(-0.17, 0.17)) for i in range(1, n)] + [b]
    tone = lambda: 'skala' if r.random() < 0.3 else 'jasna'
    for back in (0, 1):
        m = kit.Geo('mro')
        y = -1.5 + 0.02 * back
        for z0, z1, n in ((17.6, 18.8, 6 - back), (18.86, 19.95, 7 - back)):
            for a, b in zip((cc := cuts(n)), cc[1:]):
                block(m, tone(), a + 0.03, b - 0.03, y - U(0.08, 0.16), z0, z1, -1.4, r, 0.07, 0.03, drop='b' if z0 < 18 else 't', ext='')
        m.poly('ciemna', [(-12, y, 17.5), (12, y, 17.5), (12, y, 19.97), (-12, y, 19.97)])
        for key, (vs, fs) in m.d.items():
            for q in fs:
                g.poly(key, [(-vs[i][0], -vs[i][1], vs[i][2]) if back else vs[i] for i in q])
    cc = cuts(7)
    for i, (a, b) in enumerate(zip(cc, cc[1:])):
        a, b = a + (0.025 if i else 0), b - (0.025 if i < 6 else 0)
        y0, y1, t = -1.84 - U(0, 0.05), 1.72, 20.5 - (U(0, 0.05) if 0 < i < 6 else 0)
        sec = lambda x: [(x, y0, 19.95), (x, y0, t - 0.14), (x, y0 + 0.16, t), (x, y1 - 0.14, t), (x, y1, t - 0.14), (x, y1, 19.95)]
        loft(g, tone(), [sec(a), sec(b)], cap0=bool(i), cap1=i < 6)
    cull(g, limit=1.1)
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
    out = [save('city_retain_niche_01', niche()), save('city_retain_banner_01', banner()), save('city_cliff_rock_01', rock(1)), save('city_cliff_rock_02', rock(2))]
    open(os.path.join(HERE, 'budzet.txt'), 'w').write('\n'.join(out) + '\n')
