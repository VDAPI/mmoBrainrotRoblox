"""miasto.mury-nisze (R28) v4: a fountain niche, a banner and the castle rock's two modules.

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
    'skala': ('6B6A67', 'Slate', 0.96), 'jasna': ('7F7A72', 'Slate', 0.94), 'ciemna': ('5E5C59', 'Slate', 1.0),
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


def cull(g, limit=0.55, rays=1500, seed=3, keep=lambda pts: False):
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
        if keep(pts):
            continue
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
    loft(g, 'k_light', [sec(-0.6, hz + 0.1, 0.62, 0.8), sec(-1.5, hz + 0.24, 0.72, 0.62), sec(-1.78, hz + 0.02, 0.62, 0.54),
                        sec(-2.3, hz - 0.6, 0.52, 0.44, 0.74, 0.74), sec(-2.56, hz - 0.84, 0.54, 0.38, 0.68, 0.7)])
    for s in (-1, 1):
        # brow ridge and the eye under it, a nostril
        on = lambda x, v, d=0.0: (s * x, -1.84 - 0.52 * v - 0.85 * d, hz + 0.54 - 0.82 * v + 0.53 * d)      # the front plane
        lid = [on(0.1, 0.12, -0.02), on(0.52, -0.04, -0.02), on(0.5, 0.46, -0.02), on(0.16, 0.5, -0.02)]          # a full stone eye, no socket
        for a, b in zip(lid, lid[1:] + lid[:1]):
            away(g, 'k_mid', [a, b, on(0.34, 0.24, 0.17)], (0, -1.0, hz))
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


# The face is one displaced sheet: depth(x, z) = how far the rock stands before y 0. A few upright masses, parted by
# faults, all cut from the same beds: a mass keeps its arris from the ground to the parapet, a bed steps in or out of it
# and tilts a little, a fault shifts the beds up or down. Meshed fine, then collapsed to broad facets.
# mass: (left fault, right fault, depth added, beds shifted up, arris at 0..1 of its width, top)
# beds: (top z, depth, height of its broken upper edge); steps: {(mass, bed): depth added}
# z 2 = the ground; the foot stays within 3.6, a head may climb over the parapet (17.6).
FOOT, SKIRT = 3.6, 1.5
SEAM = [(-1.5, 2.55), (1.2, 1.3), (4.6, 0.35), (7.4, 1.0), (10.4, -0.1), (13.6, 0.45), (16.4, -0.9), (17.7, -1.77), (20.0, -1.77)]
SEAM_D = [(-1.5, 2.7), (4.2, 2.6), (4.8, 2.1), (10.0, 1.9), (10.6, 1.6), (16.4, 1.5), (17.3, 1.82), (20.0, 1.82)]         # one ragged edge for all ends
ROCKS = {
    1: dict(seed=5, dip=0.05, tris=612,
            masses=[(-20, -7.6, -0.1, 0.0, 0.62, 18.6), (-7.6, 0.6, 0.35, 0.7, 0.42, 18.6), (0.6, 4.4, -0.45, -0.5, 0.5, 18.6), (4.4, 20, 0.2, 0.3, 0.2, 18.6)],
            beds=[(4.4, 3.2, 0.5), (8.2, 2.75, 0.6), (9.3, 2.45, 0.15), (13.4, 2.5, 0.7), (14.4, 1.95, 0.15), (30, 2.1, 0.5)],
            steps={(0, 1): -0.5, (0, 2): -0.3, (1, 0): 0.2, (1, 3): -0.35, (1, 4): -0.3, (2, 0): 0.4, (2, 1): -0.25, (3, 1): 0.1, (3, 2): 0.2, (3, 3): -0.7, (3, 4): -0.3, (0, 5): 0.1, (1, 5): 0.05, (3, 5): -0.15},
            heads=[(-6.6, -1.4, 19.4, 2.65), (6.2, 8.6, 18.9, 2.4)],
            cracks=[(-3.6, 1.5, 5.2, 0.35), (8.2, 4.0, 8.4, 0.4), (-2.2, 9.6, 14.0, 0.3)],
            moss=[(-11.4, -8.9, 4.0), (0.9, 4.2, 4.0), (5.1, 9.6, 9.3)],
            boulders=[(-10.6, -3.1, 1.5, 1.7, 'skala', 0.3), (-8.8, -3.75, 0.7, 0.75, 'skala', 1.0), (1.6, -3.1, 1.6, 1.8, 'skala', -0.35),
                      (9.4, -3.2, 1.3, 1.5, 'skala', 0.2)]),
    2: dict(seed=12, dip=-0.04,
            masses=[(-20, -9.0, 0.1, 0.4, 0.75, 18.6), (-9.0, -4.0, -0.4, -0.4, 0.5, 18.6), (-4.0, 6.0, 0.35, 0.3, 0.66, 18.6), (6.0, 20, -0.05, -0.6, 0.35, 18.6)],
            beds=[(3.0, 3.2, 0.4), (3.9, 2.8, 0.15), (6.5, 2.85, 0.6), (11.4, 2.35, 0.7), (12.6, 2.3, 0.15), (30, 2.05, 0.5)],
            steps={(0, 3): -0.3, (1, 0): 0.4, (1, 1): 0.5, (1, 2): -0.4, (1, 3): 0.2, (2, 0): 0.1, (2, 1): 0.1, (2, 3): -0.5, (2, 4): -0.55, (3, 1): -0.3, (3, 2): -0.75, (3, 3): 0.1, (0, 5): -0.1, (2, 5): -0.1},
            heads=[(-11.2, -8.9, 18.8, 2.4), (0.6, 5.2, 19.5, 2.65)],
            cracks=[(-0.6, 2.4, 6.2, 0.4), (2.6, 7.4, 11.2, 0.35), (9.4, 5.2, 9.6, 0.4), (-11.0, 1.5, 6.0, 0.3)],
            moss=[(-8.6, -4.5, 4.2), (0.2, 5.0, 6.8)],
            boulders=[(-6.8, -3.1, 1.6, 2.0, 'skala', -0.3), (-5.0, -3.75, 0.7, 0.8, 'skala', 0.5), (5.8, -3.15, 1.4, 1.6, 'skala', 0.2),
                      (10.6, -3.4, 1.0, 1.1, 'skala', 0.3)]),
}


def face(spec, r):
    """The rock's depth as a function of numpy arrays (x, z)."""
    import numpy as np
    U = r.uniform
    plan, faults = {}, []
    for i, (x0, x1, add, up, a, top) in enumerate(spec['masses']):
        lo, hi = max(x0, -13), min(x1, 13)
        w, inner = hi - lo, [a] + ([a * 0.45] if a * (hi - lo) > 4 else []) + ([a + (1 - a) * 0.55] if (1 - a) * (hi - lo) > 4 else [])
        for j, (zt, d, e) in enumerate(spec['beds']):                       # the bed's plan: its arris, broken ends, tilted planes
            p = [(lo + w * f + U(-0.55, 0.55), (0 if f == a else -0.22) + U(-0.2, 0.12)) for f in sorted(inner)]
            p = [(lo, U(-0.95, -0.6))] + [(lo + U(0.5, 1.2), U(-0.5, -0.2))] + p + [(hi - U(0.5, 1.2), U(-0.5, -0.2))] + [(hi, U(-0.95, -0.6))]
            p.sort()
            plan[i, j] = (*zip(*p), d + add + spec['steps'].get((i, j), 0), U(0.015, 0.09), U(-0.03, 0.03), U(-0.35, 0.35))
        if i:
            faults.append((x0, U(0, 6), U(0.25, 0.4), U(-0.05, 0.05)))

    def depth(x, z):
        zz = np.maximum(z, SKIRT)
        which = np.zeros(x.shape, int)
        crack = np.zeros(x.shape)
        for x0, ph, w, lean in faults:
            m = x0 + 0.45 * np.interp(zz, [1, 4.5, 6, 9.5, 11, 14.5, 16, 20], [math.sin(ph + 2.1 * k) for k in range(8)]) + lean * (zz - 9)
            which += x > m
            crack = np.maximum(crack, 1.0 * np.clip(1 - np.abs(x - m) / w, 0, 1))
        for cx, a, b, w in spec['cracks']:                                   # shorter ones, through a bed or two
            m = cx + 0.3 * np.interp(zz, [a, (a + b) / 2, b], [-1, 0.6, -0.3])
            e = np.clip(np.minimum(zz - a, b - zz) / 0.8, 0, 1)
            crack = np.maximum(crack, 0.7 * e * np.clip(1 - np.abs(x - m) / w, 0, 1))
        out = np.full(x.shape, 0.5)
        for i, (x0, x1, add, up, a, top) in enumerate(spec['masses']):
            low = np.full(x.shape, -9.0)
            for j, (zt, d, e) in enumerate(spec['beds']):
                px, pd, base, batter, tilt, wob = plan[i, j]
                t = zt + up + spec['dip'] * (x - (max(x0, -13) + min(x1, 13)) / 2) + wob * np.sin(x * 0.8 + i * 2 + j)
                f = base + np.interp(x, px, pd) - batter * (zz - np.maximum(low, 2)) + tilt * (zz - zt)
                if e > 0.2 and j < len(spec['beds']) - 1:
                    f = np.minimum(f, f - 0.75 * (zz - (t - e * (0.7 + 0.5 * np.sin(x * 1.3 + j * 2)))))
                if j == len(spec['beds']) - 1:                               # a column's head goes up to the parapet, not back from it
                    head = base + np.interp(x, px, pd) - batter * (17.3 - low) + tilt * (17.3 - zt)
                    f = f + np.maximum(1.9 + 0.12 * np.sin(x * 1.1 + i) - head, 0) * np.clip((zz - low) / np.maximum(16.4 - low, 0.5), 0, 1)
                out = np.where((which == i) & (zz > low) & (zz <= t), f, out)
                low = t
        out = np.where(z > 17.8, np.minimum(out, 1.2), out)                  # only the heads climb over the parapet
        for x0, x1, zt, d in spec['heads']:                                  # a boss of the rock that climbs over the parapet
            m = x0 + (x1 - x0) * 0.4
            f = np.minimum(d - 0.10 * np.maximum(m - x, 0) - 0.22 * np.maximum(x - m, 0), d + 0.05 - 0.05 * (zz - 15))
            f = np.minimum(f, d - 0.1 - 1.1 * (0.7 - np.minimum(x - x0 + 0.12 * (zz - 16), x1 - x - 0.18 * (zz - 16))))
            f = np.minimum(f, d + 1.6 * (zt - 0.75 - zz - 0.12 * np.abs(x - m)))
            f = np.minimum(f, d - 1.2 * (13.9 + 0.25 * (x - m) - zz))
            out = np.maximum(out, f)
        out = np.maximum(out - crack, np.minimum(out, 0.8))
        u = x - np.interp(z, *zip(*SEAM))                                    # both ends run down into the same cleft
        out = np.minimum(out, np.interp(zz, *zip(*SEAM_D)) + 1.1 * np.maximum(12 - np.abs(u), 0))
        out = np.maximum(out, 1.82 - 0.5 * np.maximum(17.3 - z, 0))         # every column and cleft closes up under the parapet
        return np.where(z > 17.8, np.where(out < 1.9, np.minimum(out, 1.2), out), np.minimum(out, FOOT))
    return depth


def sheet(depth, tris):
    """The face as triangles [(a, b, c)], collapsed from a fine grid to about `tris`."""
    import bmesh, numpy as np
    u, z = np.meshgrid(np.linspace(-12.0, 12.0, 162), np.linspace(-1.5, 20.0, 145))
    z = np.where(np.arange(145)[:, None] == 128, 17.5, z)
    x = u + np.interp(z, *zip(*SEAM))
    d = depth(x, z)
    m = bmesh.new()
    vs = [[m.verts.new((x[j, i], -d[j, i], z[j, i])) for i in range(u.shape[1])] for j in range(u.shape[0])]
    for j in range(u.shape[0] - 1):
        for i in range(u.shape[1] - 1):
            q = d[j:j + 2, i:i + 2]
            if z[j + 1, i] > 17.75 and q.max() < 1.35:                      # the parapet stands before it
                continue
            m.faces.new((vs[j][i], vs[j][i + 1], vs[j + 1][i + 1], vs[j + 1][i]))
    bmesh.ops.triangulate(m, faces=m.faces)
    bmesh.ops.delete(m, geom=[v for v in m.verts if not v.link_faces], context='VERTS')
    n = len(m.faces)
    me = bpy.data.meshes.new('sheet')
    m.to_mesh(me)
    o = bpy.data.objects.new('sheet', me)
    bpy.context.scene.collection.objects.link(o)
    mod = o.modifiers.new('d', 'DECIMATE')
    mod.ratio = tris / n
    ev = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    once = {}
    for p in ev.polygons:
        for e in p.edge_keys:
            once[e] = once.get(e, 0) + 1
    for k in {k for e, c in once.items() if c == 1 for k in e}:             # the collapse pulls the open ends in: back onto the seam
        q = ev.vertices[k].co
        off = q.x - float(np.interp(q.z, *zip(*SEAM)))
        if abs(off) > 10.8 and -1.4 < q.z < 17.72:
            ev.vertices[k].co = (q.x - off + math.copysign(12, off), -float(np.interp(q.z, *zip(*SEAM_D))), q.z)
    out = [[ev.vertices[k].co.copy() for k in p.vertices] for p in ev.polygons]
    bpy.data.objects.remove(o)
    return out


def rock(kind):
    """A 24-stud module of the castle rock: one bedded, cracked mass, a dressed parapet over all its length."""
    import numpy as np
    spec = ROCKS[kind]
    g, r = kit.Geo('mro'), random.Random(spec['seed'])
    kit.MATS['mech'] = ('304A2A', 'Grass', 1.0)
    U, GROUND = r.uniform, 2.0
    depth = face(spec, r)
    tri = sheet(depth, spec.get('tris', 624))
    at = lambda x, z: float(depth(np.array([x]), np.array([z]))[0])
    ox, oz = [a.ravel() for a in np.meshgrid(np.linspace(-1.3, 1.3, 7), np.linspace(-1.0, 1.0, 5))]
    for t in tri:
        n, c = tilted(t).normalized(), sum(t, Vector()) / 3
        near = float(np.quantile(depth(c.x + ox, c.z + oz), 0.8))
        deep = near + c.y                                                    # how far it lies behind the rock round it
        if deep > 0.45 and n.z < 0.3 or n.z < -0.3 or c.z < GROUND + 0.85 + 0.35 * math.sin(c.x * 1.3) + 0.2 * math.sin(c.x * 3.1):
            key = 'ciemna'
        elif n.z > 0.22 or n.z > 0.02 and deep < 0.12 and c.z > 12.0:
            key = 'jasna'
        else:
            key = 'skala'
        g.poly(key, t)
    tree = BVHTree.FromPolygons([p for t in tri for p in t], [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(len(tri))])
    # moss: a cushion on each real shelf, thick in places, tucked under the bed above and rolled over the lip
    for x0, x1, zs in spec['moss']:
        n = max(4, round((x1 - x0) / 0.75))
        rows = []
        for k in range(n + 1):
            x = x0 + (x1 - x0) * (k + (U(-0.25, 0.25) if 0 < k < n else 0)) / n
            z = np.linspace(zs - 1.3, zs + 1.5, 57)
            d = depth(np.full(57, x), z)
            i = int(np.argmin(d[6:] - d[:-6])) + 3                           # the step itself
            lip, back, zl = float(d[max(i - 5, 0)]), float(d[min(i + 5, 56)]), float(z[i])
            fat = (0.0 if k in (0, n) else U(0.2, 0.4))
            if lip - back < 0.5:
                rows.append(None)
                continue
            top = lambda y: next((h.z for h in [tree.ray_cast(Vector((x, -y, zl + 1.0)), Vector((0, 0, -1)))[0]] if h and h.z < zl + 0.3), zl)
            drop = 0.25 if k in (0, n) else (0.6, 1.25, 0.85)[k % 3] * U(0.85, 1.15)
            if abs(zl - zs) > 0.8:
                rows.append(None)
                continue
            m = lip - 0.3 * (lip - back)
            zt = top(m)

            def skin(zq, off):                                               # a point laid on the rock's front at the height zq
                hit = tree.ray_cast(Vector((x, -6, zq)), Vector((0, 1, 0)))[0]
                return (x, (hit.y if hit else -lip) - off, zq)
            rows.append([(x, -back + 0.12, top(back + 0.12) + 0.1 + fat * 0.7), (x, -m, zt + 0.05 + fat * 0.8),
                         skin(zt - 0.2, 0.08 + fat * 0.35), skin(zt - 0.2 - drop * 0.55, 0.07 + fat * 0.2), skin(zt - 0.2 - drop, -0.04)])
        for p, q in zip(rows, rows[1:]):
            if p and q:
                for a in range(4):
                    away(g, 'mech', [p[a], q[a], q[a + 1]], (p[a][0], 0.5, zs - 1.5))
                    away(g, 'mech', [p[a], q[a + 1], p[a + 1]], (p[a][0], 0.5, zs - 1.5))

    def boulder(x, y, s, h, key, a=0.0):
        b = Hull(-s, s, -s * 0.8, s * 0.8, -0.9, h)
        for t in (35, 140, 215, 320):
            t = math.radians(t + U(-18, 18))
            b.cut((s * 0.8 * math.cos(t), s * 0.66 * math.sin(t), h * 0.45), (math.cos(t), math.sin(t), U(0.25, 0.6)))
        b.cut((0, 0, h * 0.94), (U(-0.35, 0.35), U(-0.5, -0.1), 1))
        ca, sa = math.cos(a), math.sin(a)
        out = [[Vector((x + p.x * ca - p.y * sa, y + p.x * sa + p.y * ca, p.z + GROUND)) for p in q] for q in b.f if tilted(q).normalized().z > -0.9]
        far = min(p.y for q in out for p in q)
        for q in out:
            g.poly('jasna' if tilted(q).normalized().z > 0.75 else key, [p + Vector((0, max(0, -4.5 - far), 0)) for p in q])
    for b in spec['boulders']:
        boulder(*b)

    # the parapet, as on the old modules: two courses of ashlar and a coping, flat to z 20.5, its foot let down behind the rock
    def cuts(n, a=-12.0, b=12.0):
        w = (b - a) / n
        return [a] + [a + w * (i + U(-0.17, 0.17)) for i in range(1, n)] + [b]
    tone = lambda: 'skala' if r.random() < 0.3 else 'jasna'
    for back in (0, 1):
        m = kit.Geo('mro')
        y = -1.5 + 0.02 * back
        for z0, z1, n in ((17.25, 18.8, 6 - back), (18.86, 19.95, 7 - back)):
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
    mine = {tuple(tuple(round(c, 4) for c in p) for p in t) for t in tri if max(p.z for p in t) < 17.6}
    cull(g, limit=1.1, keep=lambda pts: tuple(tuple(round(c, 4) for c in p) for p in pts) in mine)      # the sheet stays whole
    for s in (-1, 1):                                                        # behind the ragged ends: the cleft's own bed, equal on every module
        lv = [(z, float(np.interp(z, *zip(*SEAM)))) for z in sorted({q[0] for q in SEAM + SEAM_D} - {20.0})]
        for (z0, x0), (z1, x1) in zip(lv, lv[1:]):
            y0, y1 = [0.12 - float(np.interp(z, *zip(*SEAM_D))) for z in (z0, z1)]
            q = [(x0 + s * 12, y0, z0), (x1 + s * 12, y1, z1), (x1 + s * 9.9, -0.5, z1), (x0 + s * 9.9, -0.5, z0)]
            away(g, 'ciemna', q, (x0 + s * 11, 5, z0))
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
