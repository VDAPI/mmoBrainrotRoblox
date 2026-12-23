"""miasto.cmentarz (R18): the old graveyard by the cathedral (city.cemetery, 72 x 40), three versions, one GLB per piece.

    python3 build.py export [v1|v2]                  -> v1_*.glb, v2_*.glb, budzet.txt
    python3 build.py render v1 <shots> [samples] [pct] -> v1_<shot>.png (Cycles, scene.py)

v1  "Pod okiem kruka": shingled lych gate, ashlar wall with a slate saddle, a crypt with an hourglass in its gable, five
    graves, a raven keeping watch.
v2  "Ogród pamięci": rose-grown stone arch, wall with urn niches on its inner face, an open columbarium hall in the
    crypt's place, garden graves, a resting stag.
v3  v1 with v2's niched wall: older, dirtier stone, streaks instead of moss, a round-arched crypt with its door open on
    candlelight, at most six meshes per grave, lights on three of the five.

The owner wants no cross and no sign of faith: joints of neighbouring courses never line up (checked in seam()), bars
end AT their rails instead of passing them, windows have no glazing bars, niches of two rows stand staggered.

Axes: 1 unit = 1 stud, Z up, front = -Y (GLB +Z = the game's +Z), pivot = middle of the foot on the ground (z 0); the
pieces reach a little under it. Meshes `cme_<material>__<Roblox>`, one per material.
"""
import bpy, bmesh, sys, os, math, random
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from kit import *          # noqa: E402,F401,F403
import kit                 # noqa: E402

# the town wall v2's stone, plus the graveyard's own
kit.MATS.update({
    'k_cokol': ('403E3B', 'Slate', 0.97),
    'k_light': ('8E8B85', 'Slate', 0.9),
    'k_mid': ('817E79', 'Slate', 0.9),
    'zacieki': ('686560', 'Slate', 0.97),
    'otwor': ('12110F', 'Slate', 1.0),
    'gont': ('46362B', 'WoodPlanks', 0.9),
    'gont2': ('584534', 'WoodPlanks', 0.92),
    'dach2': ('424A58', 'Slate', 0.85),
    'posag': ('4C525B', 'Slate', 0.8),
    'posag2': ('5F666F', 'Slate', 0.8),
    'jelen': ('8C857A', 'Slate', 0.85),
    'jelen2': ('6E685F', 'Slate', 0.88),
    'ziemia': ('4E4234', 'Ground', 1.0),
    'trawa': ('46603A', 'Grass', 1.0),
    'kwiat': ('A8483F', 'SmoothPlastic', 0.9),
    'kwiat2': ('D9CDB2', 'SmoothPlastic', 0.9),
    'kwiat3': ('7C6B9E', 'SmoothPlastic', 0.9),
})
ALIAS = {'mech2': 'trawa', 'listwy': 'dach', 'deski2': 'drewno2'}
LIGHTS = []
STONE3 = {      # v3: the same stone, older and dirtier; k_cokol is the streaks' colour too (no extra mesh)
    'k_cokol': ('3A3732', 'Slate', 0.97), 'k_dark': ('504D47', 'Slate', 0.95), 'k_mid': ('6F6B63', 'Slate', 0.93), 'k_light': ('827D72', 'Slate', 0.93),
    'fuga': ('35332F', 'Slate', 0.97), 'blask': ('9A5520', 'Neon', 0.8),
}
SWAP = {}       # material merges of the piece being built (v3 graves)


class Geo(kit.Geo):
    def poly(self, key, pts):
        key = ALIAS.get(key, key)
        super().poly(SWAP.get(key, key), pts)


def light(g, p, r=1.0):
    LIGHTS.append((tuple(g.M @ Vector(p)), r))


# ---------------------------------------------------------------- shapes
def faces(g, key, fs):
    """Closed (or nearly) shell: all faces share one winding, flipped together when it looks inward."""
    n = [Vector(p) for f in fs for p in f]
    c = sum(n, Vector()) / len(n)
    v = 0.0
    for f in fs:
        for i in range(1, len(f) - 1):
            v += (Vector(f[0]) - c).dot((Vector(f[i]) - c).cross(Vector(f[i + 1]) - c))
    for f in fs:
        g.poly(key, f if v > 0 else f[::-1])


def loft(g, key, rings, cap0=True, cap1=True):
    """Skin over rings of equal length; a ring may be one point (tip)."""
    fs = []
    for a, b in zip(rings, rings[1:]):
        n = max(len(a), len(b))
        for i in range(n):
            j = (i + 1) % n
            if len(a) == 1:
                fs.append([a[0], b[j], b[i]])
            elif len(b) == 1:
                fs.append([a[i], a[j], b[0]])
            else:
                fs.append([a[i], a[j], b[j], b[i]])
    if cap0 and len(rings[0]) > 2:
        fs.append(rings[0][::-1])
    if cap1 and len(rings[-1]) > 2:
        fs.append(list(rings[-1]))
    faces(g, key, fs)


def spine(g, key, pts, n=8, cap0=True, cap1=True, up=(0, 0, 1)):
    """Skin along a path of (point, half width, half height); rings stand across the path."""
    P = [Vector(p[0]) for p in pts]
    rings = []
    for i, (p, a, b) in enumerate(pts):
        t = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()
        s = t.cross(Vector(up))
        s = s.normalized() if s.length > 1e-3 else Vector((1, 0, 0))
        w = s.cross(t)
        rings.append([P[i]] if a == 0 else
                     [P[i] + s * (a * math.cos(2 * math.pi * k / n + math.pi / n)) + w * (b * math.sin(2 * math.pi * k / n + math.pi / n)) for k in range(n)])
    loft(g, key, rings, cap0, cap1)


def lathe(g, key, c, prof, n=8, a0=None, cap0=False, cap1=True):
    a0 = math.pi / n if a0 is None else a0
    loft(g, key, [[(c[0], c[1], z)] if r == 0 else [(x, y, z) for x, y in circle(c[0], c[1], r, n, a0)] for r, z in prof], cap0, cap1)


def slab(g, key, outline, y0, y1, ch=0.0, back=True):
    """Upright plate: (x, z) outline, front at y0 (-Y) with a chamfer, back at y1."""
    cx, cz = centroid(outline)
    ins = [(x + (cx - x) * ch / max(abs(x - cx), 0.3) if abs(x - cx) > 0.05 else x, z - ch if z > cz else z) for x, z in outline]
    rings = [[(x, y1, z) for x, z in outline], [(x, y0 + ch, z) for x, z in outline]]
    if ch:
        rings.append([(x, y0, z) for x, z in ins])
    loft(g, key, rings, back, True)


def flat_xz(g, key, pts, y):
    face_poly(g, key, (0.0, y), (1.0, 0.0), pts)


def arch(hw, zs, zt, n=6, p=1.0):
    """Points of an arch from right springing to left (p < 1: flatter)."""
    return [(hw * math.cos(math.pi * i / n), zs + (zt - zs) * math.sin(math.pi * i / n) ** p) for i in range(n + 1)]


def lancet(hw, zs, zt, n=3):
    r = [(hw * (1 - (i / n) ** 1.6), zs + (zt - zs) * math.sin(i / n * math.pi / 2) ** 0.95) for i in range(n + 1)]
    return r + [(-x, z) for x, z in r[-2::-1]]


# ---------------------------------------------------------------- masonry
def block(g, key, o, u, s0, s1, z0, z1, off, ch=0.06, e0=None, e1=None, bottom=False, rng=None, lite=False):
    """Chamfered stone on a face (lite: face and top only, for sides nobody studies). e0 / e1: None = chamfered side, 0 = runs on (no side), 1 = wraps a square corner."""
    n = (u[1], -u[0])
    P = lambda s, z, d: (o[0] + u[0] * s + n[0] * d, o[1] + u[1] * s + n[1] * d, z)
    j = (lambda: rng.uniform(-0.025, 0.025)) if rng else (lambda: 0.0)
    a = [s0 + ch + j(), s0 + ch + j()] if e0 is None else [s0 - off * e0] * 2
    b = [s1 - ch + j(), s1 - ch + j()] if e1 is None else [s1 + off * e1] * 2
    zl, zr = (z1 - ch, z1 - ch)
    f = [P(a[0], z0 + ch, off), P(b[0], z0 + ch, off), P(b[1], zr, off), P(a[1], zl, off)]
    g.poly(key, f)
    g.poly(key, [f[3], f[2], P(s1, z1, 0), P(s0, z1, 0)])
    if lite:
        return
    if e0 is None:
        g.poly(key, [P(s0, z0, 0), f[0], f[3], P(s0, z1, 0)])
    if e1 is None:
        g.poly(key, [f[1], P(s1, z0, 0), P(s1, z1, 0), f[2]])
    if bottom:
        g.poly(key, [P(s0, z0, 0), P(s1, z0, 0), f[1], f[0]])


JOINTS = []      # (face id, course, joint positions) for the check that no joint runs through


def masonry(g, o, u, courses, rng, span, tones=(None, None), ext=(1, 1), holes=(), b=(1.3, 2.3), off=0.1, gap=0.06, ch=0.05, fid=None, lite=False):
    """Stones on a face; span(za, zb) -> (s0, s1). Joints keep 0.4 off those of the course below."""
    prev = []
    wrap = min((len(t) for t in tones if t), default=99)      # courses above it (gables) have no corner stones
    for ci, (za, zb) in enumerate(zip(courses, courses[1:])):
        sp = span(za, zb)
        if not sp or sp[1] - sp[0] < 0.5:
            continue
        a, e = sp
        n = max(1, round((e - a) / rng.uniform(*b)))
        for tr in range(80):
            m = max(1, n + (tr // 20) * (1 if tr % 2 else -1))
            ws = [rng.uniform(0.75, 1.3) for _ in range(m)]
            t = (e - a) / sum(ws)
            xs = [a]
            for w in ws:
                xs.append(xs[-1] + w * t)
            xs[-1] = e
            if all(abs(x - p) > 0.4 for x in xs[1:-1] for p in prev):
                break
        else:
            raise SystemExit(f'joints line up on {fid} course {ci}')
        prev = xs[1:-1]
        JOINTS.append((fid, ci, prev))
        hs = [(h[0], h[1]) for h in holes if h[2] < zb - 0.05 and h[3] > za + 0.05]
        for k in range(m):
            parts = [(xs[k], xs[k + 1])]
            for ha, hb in hs:
                nxt = []
                for p, q in parts:
                    if hb <= p or ha >= q:
                        nxt.append((p, q))
                        continue
                    if ha - p > 0.25:
                        nxt.append((p, ha))
                    if q - hb > 0.25:
                        nxt.append((hb, q))
                parts = nxt
            for p, q in parts:
                f, l = p == a and ci < wrap, q == e and ci < wrap
                key = shade(rng, za, courses[0], courses[-1])
                if f and tones[0]:
                    key = tones[0][ci]
                if l and tones[1]:
                    key = tones[1][ci]
                e0, e1 = (ext[0] if f else None), (ext[1] if l else None)
                oo = off if (f and ext[0] is not None) or (l and ext[1] is not None) else off + rng.uniform(-0.02, 0.05)
                block(g, key, o, u, p + (gap / 2 if e0 is None else 0), q - (gap / 2 if e1 is None else 0),
                      za + gap / 2, zb - gap / 2, oo, 0.03 if lite else ch, e0, e1, rng=rng, lite=lite)


def pillar(g, rng, x0, x1, y0, y1, zs, wet=None):
    """Square pier: each course two stones, split across X or Y in turn; no joint runs on into the next course.
    wet (a generator): the course under the cap is soaked dark and runs out in tongues that lie on the stones below."""
    box(g, 'fuga', x0 + 0.07, x1 - 0.07, y0 + 0.07, y1 - 0.07, zs[0], zs[-1], skip=('-z', '+z'))
    last = len(zs) - 2
    for i, (a, b) in enumerate(zip(zs, zs[1:])):
        d = rng.uniform(-0.03, 0.03)
        a, b = a + 0.035, b - 0.035
        if i % 2:
            xm = x0 + (x1 - x0) * rng.uniform(0.36, 0.44)
            cells = ((x0 - d, xm - 0.03, y0 - d, y1 + d, ('+x',)), (xm + 0.03, x1 + d, y0 - d, y1 + d, ('-x',)))
        else:
            ym = y0 + (y1 - y0) * rng.uniform(0.4, 0.6)
            cells = ((x0 - d, x1 + d, y0 - d, ym - 0.03, ('+y',)), (x0 - d, x1 + d, ym + 0.03, y1 + d, ('-y',)))
        for c in cells:
            ch = 0.05
            key = shade(rng, a, zs[0], zs[-1])
            if wet and i >= last - 2:
                key = 'k_dark' if i == last else ('k_mid' if key == 'k_dark' else key)
            hexa(g, key,
                 [(c[0], c[2], a), (c[1], c[2], a), (c[1], c[3], a), (c[0], c[3], a)],
                 [(c[0] + ch * ('-x' not in c[4]), c[2] + ch * ('-y' not in c[4]), b), (c[1] - ch * ('+x' not in c[4]), c[2] + ch * ('-y' not in c[4]), b),
                  (c[1] - ch * ('+x' not in c[4]), c[3] - ch * ('+y' not in c[4]), b), (c[0] + ch * ('-x' not in c[4]), c[3] - ch * ('+y' not in c[4]), b)],
                 skip=('b',) + tuple({'-y': 's0', '+x': 's1', '+y': 's2', '-x': 's3'}[s] for s in c[4]))
        if wet and last - 2 <= i < last:
            h = b - a
            for (ox, oy), u, hw in ((((x0 + x1) / 2, y0 - d), (1, 0), (x1 - x0) / 2), ((x1 + d, (y0 + y1) / 2), (0, 1), (y1 - y0) / 2),
                                    (((x0 + x1) / 2, y1 + d), (-1, 0), (x1 - x0) / 2), ((x0 - d, (y0 + y1) / 2), (0, -1), (y1 - y0) / 2)):
                spots = ((-0.5, 0.95), (0.45, wet.uniform(0.5, 0.75))) if i == last - 1 else ((-0.5, wet.uniform(0.4, 0.8)),)
                for t, l in spots if wet.random() < 0.6 else [(-t, l) for t, l in spots][::-1]:
                    w, m = hw * (0.34 if i == last - 1 else 0.2) * wet.uniform(0.85, 1.15), wet.uniform(0.5, 0.75)
                    k = wet.uniform(-0.05, 0.05)
                    P = lambda q, z: (ox + u[0] * q - u[1] * (0.05 * (z - a) / h - 0.014), oy + u[1] * q + u[0] * (0.05 * (z - a) / h - 0.014), z)
                    zb = b - h * l
                    g.poly('k_dark', [P(hw * t - w * m + k, zb + 0.06), P(hw * t + w * m * 0.8 + k, zb), P(hw * t + w, b), P(hw * t - w, b)])


def shingles(g, rng, P, rows, cols, k1, k2, lip=0.13, drop=0.07):
    """Overlapping shingles: P(t, r) -> point, t along the eave 0..1, r from the eave 0 to the ridge 1. Every tile's
    lower edge stands off by `lip` and hangs a little unevenly."""
    A, B, C = Vector(P(0.5, 0)), Vector(P(0.6, 0)), Vector(P(0.5, 1))
    nn = (B - A).cross(C - A).normalized()
    if nn.z < 0:
        nn = -nn
    L = (C - A).length
    for r in range(rows):
        cuts = [0.0] + [(c + (0.5 if r % 2 else 0.0) + rng.uniform(-0.15, 0.15)) / cols for c in range(1, cols)] + [1.0]
        for c in range(cols):
            t0, t1 = cuts[c], cuts[c + 1]
            d = rng.uniform(0, drop) / L * (1 if r else 0)
            a0, a1 = Vector(P(t0, r / rows - d)), Vector(P(t1, r / rows - d))
            b0, b1 = Vector(P(t0, (r + 1) / rows)), Vector(P(t1, (r + 1) / rows))
            q = [a0 + nn * lip, a1 + nn * lip, b1, b0]
            if (q[1] - q[0]).cross(q[3] - q[0]).dot(nn) < 0:
                q = q[::-1]
            k = k2 if rng.random() < 0.3 else k1
            g.poly(k, [tuple(v) for v in q])
            e = [a0 - nn * 0.02, a1 - nn * 0.02, a1 + nn * lip, a0 + nn * lip]
            dn = (A - C)
            if (e[1] - e[0]).cross(e[3] - e[0]).dot(dn) < 0:
                e = e[::-1]
            g.poly('otwor' if k1.startswith('dach') and False else k1, [tuple(v) for v in e])


# ---------------------------------------------------------------- green, flowers, light
def mound(g, rng, key, c, hx, hy, h, n=9):
    ring = lambda s, z, j=0.0: [(c[0] + hx * s * math.copysign(abs(math.cos(a)) ** 0.75, math.cos(a)) * rng.uniform(1 - j, 1), c[1] + hy * s * math.copysign(abs(math.sin(a)) ** 0.75, math.sin(a)) * rng.uniform(1 - j, 1), z)
                                for a in (2 * math.pi * (k + 0.5) / n for k in range(n))]
    loft(g, key, [ring(1, -0.12, 0.05), ring(0.74, h * 0.8, 0.08), [(c[0], c[1], h)]], cap0=False)


def leaf(g, key, p, d, w, up=0.25):
    """Two-sided pointed leaf from p along d."""
    d = Vector(d)
    p = Vector(p)
    s = d.cross(Vector((0, 0, 1))).normalized() * w
    m = p + d * 0.45 + Vector((0, 0, up * d.length))
    q = [tuple(p), tuple(m + s), tuple(p + d), tuple(m - s)]
    g.poly(key, q)
    g.poly(key, q[::-1])


def blossom(g, key, p, r, tilt=(0, 0), n=5, a0=0.0):
    """Five-petalled flower: a shallow cup seen from above and the side (never four petals)."""
    c = Vector(p)
    ring = [c + Vector((r * math.cos(a0 + 2 * math.pi * i / n), r * math.sin(a0 + 2 * math.pi * i / n),
                        tilt[0] * r * math.cos(a0 + 2 * math.pi * i / n) + tilt[1] * r * math.sin(a0 + 2 * math.pi * i / n))) for i in range(n)]
    for i in range(n):
        j = (i + 1) % n
        g.poly(key, [tuple(ring[i]), tuple(ring[j]), tuple(c + Vector((0, 0, r * 0.75)))])


def posy(g, rng, key, c, z, r=0.42, k=3, lk='mech', br=0.17):
    """Low tuft of leaves with k blossoms on it."""
    lathe(g, lk, c, [(r, z - 0.08), (r * 0.55, z + 0.24), (0, z + 0.34)], n=5, a0=rng.uniform(0, 1.2))
    for i in range(k):
        a = 2 * math.pi * i / k + rng.uniform(-0.4, 0.4)
        rr = r * 0.55
        blossom(g, key, (c[0] + rr * math.cos(a), c[1] + rr * math.sin(a), z + 0.24 + rng.uniform(0, 0.1)), br * rng.uniform(0.9, 1.15),
                (-0.5 * math.cos(a), -0.5 * math.sin(a)), a0=rng.uniform(0, 1.2))


def candle(g, c, z, s=1.0, n=5):
    """Grave light: iron foot, glowing glass, domed iron lid."""
    lathe(g, 'metal', c, [(0.2 * s, z), (0.17 * s, z + 0.1 * s)], n, cap1=False)
    lathe(g, 'ogien', c, [(0.14 * s, z + 0.1 * s), (0.17 * s, z + 0.42 * s)], n, cap1=False)
    lathe(g, 'metal', c, [(0.22 * s, z + 0.42 * s), (0, z + 0.62 * s)], n, cap0=True)
    light(g, (c[0], c[1], z + 0.9 * s), 0.12)


def lantern(g, c, z, s=1.0):
    """Six-sided lantern standing on its foot: posts at the corners only, no bars across the glass."""
    lathe(g, 'metal', c, [(0.5 * s, z), (0.42 * s, z + 0.18 * s)], 6)
    lathe(g, 'ogien', c, [(0.27 * s, z + 0.18 * s), (0.36 * s, z + 1.1 * s)], 6, cap1=False)
    for x, y in circle(0, 0, 1, 6, math.pi / 6):
        a, b = 0.32 * s, 0.42 * s
        w = 0.035 * s
        t = (-y * w, x * w)
        q = [(c[0] + x * a - t[0], c[1] + y * a - t[1], z + 0.18 * s), (c[0] + x * a + t[0], c[1] + y * a + t[1], z + 0.18 * s),
             (c[0] + x * b + t[0], c[1] + y * b + t[1], z + 1.1 * s), (c[0] + x * b - t[0], c[1] + y * b - t[1], z + 1.1 * s)]
        g.poly('metal', q)
    lathe(g, 'metal', c, [(0.56 * s, z + 1.1 * s), (0.24 * s, z + 1.5 * s), (0, z + 1.75 * s)], 6, cap0=True)
    light(g, (c[0], c[1], z + 0.65 * s), 1.0)


def moss(g, rng, o, u, s, z, w, h, off):
    n = 6
    pts = [(s - w, z), (s + w, z)] + [(s + w * math.cos(math.pi * k / n) * rng.uniform(0.75, 1), z + h * math.sin(math.pi * k / n) * rng.uniform(0.55, 1.1)) for k in range(1, n)]
    face_poly(g, 'mech', o, u, pts, off)


def damp(g, rng, o, u, s0, s1, z, h, off, n=3, key='k_dark'):
    """Dark run-off under a cap or a coping: one stain, wide at the top, running out in n blunt tongues of uneven
    length (3n - 1 triangles). Its tone is the dark stone's, so it fades out where it meets a dark stone."""
    w = (s1 - s0) / n
    pts = [(s1, z), (s0, z)]
    for k in range(n):
        a = s0 + w * k
        l = h * (rng.uniform(0.4, 0.6) if k % 2 else rng.uniform(0.8, 1.0))
        c = a + w * rng.uniform(0.42, 0.58)
        t = w * rng.uniform(0.18, 0.3)
        pts += [(c - t, z - l * rng.uniform(0.85, 0.95)), (c + t * 0.8, z - l)]
        if k < n - 1:
            pts.append((a + w * rng.uniform(0.95, 1.05), z - h * rng.uniform(0.12, 0.3)))
    face_poly(g, key, o, u, pts, off)


def low_moss(g, rng, o, u, s0, s1, z, h, off):
    """Low ragged moss along a foot: a few uneven humps, never a half disc."""
    top = [(s0 + (s1 - s0) * t, z + h * k) for t, k in ((0.12, 0.55), (0.3, 0.3), (0.52, 1.0), (0.7, 0.4), (0.86, 0.6))]
    face_poly(g, 'mech', o, u, [(s0, z), (s1, z)] + top[::-1], off)


def half_lathe(g, key, c, prof, n=3, a0=-10, a1=190):
    """The front half (+Y) of a turned shape standing in a niche: its back is never seen."""
    P = lambda r, z, k: (c[0] + r * math.cos(math.radians(a0 + (a1 - a0) * k / n)), c[1] + r * math.sin(math.radians(a0 + (a1 - a0) * k / n)), z)
    for (r, z), (r2, z2) in zip(prof, prof[1:]):
        for k in range(n):
            q = [P(r, z, k), P(r, z, k + 1), P(r2, z2, k + 1), P(r2, z2, k)]
            g.poly(key, q if r2 else q[:3])


def creeper(g, rng, o, u, mats, off, leaves=20, key='mech', flower=None, nf=0):
    """Ragged mats of leaves on a face, loose leaves (and roses) standing off them."""
    n = (u[1], -u[0])
    P = lambda s, z, d: Vector((o[0] + u[0] * s + n[0] * d, o[1] + u[1] * s + n[1] * d, z))
    for i, (cs, cz, w, h) in enumerate(mats):
        pts = []
        for k in range(9):
            a = 2 * math.pi * k / 9 + 0.2
            rr = rng.uniform(0.9, 1.12) if k % 2 else rng.uniform(0.6, 0.75)
            pts.append((cs + math.cos(a) * w * rr, cz + math.sin(a) * h * rr))
        face_poly(g, key, o, u, pts, off + 0.03 * (i % 2))
    for i in range(leaves + nf):
        cs, cz, w, h = mats[i % len(mats)]
        a, r = rng.uniform(0, 6.28), rng.uniform(0.35, 1.05)
        s, z = cs + math.cos(a) * w * r, cz + math.sin(a) * h * r
        if i < leaves:
            k = rng.uniform(0.16, 0.28)
            q = [P(s, z - k * 1.2, off + 0.16), P(s + k, z, off + 0.07), P(s, z + k * 0.7, off + 0.02), P(s - k, z, off + 0.07)]
            g.poly(key if i % 3 else 'trawa', [tuple(p) for p in q])
        else:
            c = P(s, z, off + 0.1)
            ring = [c + Vector((u[0], u[1], 0)) * (0.2 * math.cos(t)) + Vector((0, 0, 0.2 * math.sin(t))) for t in (2 * math.pi * k / 5 + a for k in range(5))]
            for k in range(5):
                g.poly(flower, [tuple(ring[k]), tuple(ring[(k + 1) % 5]), tuple(c + Vector((n[0], n[1], 0.05)) * 0.13)])


# ---------------------------------------------------------------- wall
WL, WT = 5.0, 0.5            # half length, half thickness of the core
W_COURSES = [0.42, 1.18, 1.95]
W_END = (((1.2, 0.8), 'k_mid'), ((0.7, 1.5), 'k_light'))     # half blocks at the left / right end, tone (both ends alike)


def wall_face(g, rng, side, cuts, lite=False, flat=False):
    o, u = ((0.0, side * WT), (1.0, 0.0) if side < 0 else (-1.0, 0.0))
    face_poly(g, 'fuga', o, u, [(-WL, 0.35), (WL, 0.35), (WL, 1.97), (-WL, 1.97)])
    q = [(-WL, side * (WT + 0.26), -0.6), (WL, side * (WT + 0.26), -0.6), (WL, side * (WT + 0.18), 0.3), (-WL, side * (WT + 0.18), 0.3)]
    t = [q[3], q[2], (WL, side * WT, 0.42), (-WL, side * WT, 0.42)]
    for f in (q, t):
        g.poly('k_cokol', f if side < 0 else f[::-1])
    for ci in range(2):
        (wl, wr), key = W_END[ci]
        xs = [-WL, -WL + wl] + cuts[ci] + [WL - wr, WL]
        JOINTS.append((f'mur{side}', ci, xs[1:-1]))
        for k in range(len(xs) - 1):
            a, b = xs[k], xs[k + 1]
            end0, end1 = k == 0, k == len(xs) - 2
            kk = key if end0 or end1 else shade(rng, W_COURSES[ci], 0, 2.5)
            m = lambda v, e, s: v if e else v + s * 0.03
            s0, s1 = m(a, end0, 1), m(b, end1, -1)
            if side > 0:
                s0, s1, e0, e1 = -s1, -s0, end1, end0
            else:
                e0, e1 = end0, end1
            block(g, kk, o, u, s0, s1, W_COURSES[ci] + 0.03, W_COURSES[ci + 1] - 0.03, 0.1 if end0 or end1 or flat else rng.uniform(0.08, 0.14),
                  0.05, 0 if e0 else None, 0 if e1 else None, rng=rng, lite=lite and not end0 and not end1)


def coping(g, joints, key='dach', key2='dach2', w=0.84, lo=1.95, mid=2.1, hi=2.6):
    """Slate saddle: the end slabs are the ridge of the next piece, the inner ones have settled a little."""
    xs = [-WL] + joints + [WL]
    prof = lambda d: [(-w + d, mid - d), (0, hi - d), (w - d, mid - d)]
    g.poly('k_dark', [(-WL, -w, lo), (-WL, w, lo), (WL, w, lo), (WL, -w, lo)])
    for i, (a, b) in enumerate(zip(xs, xs[1:])):
        end = i in (0, len(xs) - 2)
        d = 0.0 if end else 0.05
        p = prof(d)
        k = key if end or i % 2 else key2
        for f in ([(a, p[0][0], lo), (b, p[0][0], lo), (b, *p[0]), (a, *p[0])], [(a, *p[0]), (b, *p[0]), (b, *p[1]), (a, *p[1])],
                  [(a, *p[1]), (b, *p[1]), (b, *p[2]), (a, *p[2])], [(a, *p[2]), (b, *p[2]), (b, p[2][0], lo), (a, p[2][0], lo)]):
            g.poly(k, f)
        for x, s in ((a, -1), (b, 1)):
            if end and abs(x) < WL:
                f = [(x, p[0][0], lo), (x, *p[0]), (x, *p[1]), (x, *p[2]), (x, p[2][0], lo)]
                g.poly('fuga', f if s < 0 else f[::-1])


def wall_ends(g):
    for s in (-1, 1):
        x = s * WL
        a = WT + 0.1
        f = [(x, -WT - 0.26, -0.6), (x, WT + 0.26, -0.6), (x, WT + 0.18, 0.3), (x, a, 0.42), (x, a, 1.95), (x, -a, 1.95), (x, -a, 0.42), (x, -WT - 0.18, 0.3)]
        g.poly('k_dark', f if s > 0 else f[::-1])


def mur_v1():
    g, rng = Geo('cme'), random.Random(181)
    wall_face(g, rng, -1, [[-1.5, 1.4], [-2.6, 0.1, 2.0]])
    wall_face(g, rng, 1, [[-1.1, 1.8], [-2.3, 0.5]])
    coping(g, [-2.1, 0.4, 2.7])
    wall_ends(g)
    moss(g, rng, (0, -WT), (1, 0), -2.2, 0.36, 0.9, 0.5, 0.17)
    moss(g, rng, (0, WT), (-1, 0), -1.6, 0.36, 1.1, 0.45, 0.17)
    return g


def naroznik_v1():
    """Corner post (not in the brief): takes two wall ends at a right angle."""
    g, rng = Geo('cme'), random.Random(182)
    box(g, 'k_cokol', -1.0, 1.0, -1.0, 1.0, -0.6, 0.4, skip=('-z',))
    pillar(g, rng, -0.85, 0.85, -0.85, 0.85, [0.4, 1.15, 2.0, 2.75])
    lathe(g, 'dach', (0, 0), [(1.5, 2.72), (1.5, 2.88), (0, 3.7)], 4, cap0=True)
    return g


# ---------------------------------------------------------------- gate
def grille(g, hinge, ang, w, h0, h1, n=6, flip=1):
    """One open leaf: upright bars only, each ending at the foot plate and at the sloping head rail."""
    g.push(Matrix.Translation((*hinge, 0)) @ Matrix.Rotation(ang, 4, 'Z'))
    top = lambda x: h0 + (h1 - h0) * math.sin(math.pi / 2 * x / w)
    t = 0.07
    box(g, 'metal', 0, w, -t, t, 0.35, 1.15)
    for x0, x1 in ((0, 0.2), (w - 0.18, w)):
        hexa(g, 'metal', [(x0, -t, 1.15), (x1, -t, 1.15), (x1, t, 1.15), (x0, t, 1.15)], [(x0, -t, top(x0)), (x1, -t, top(x1)), (x1, t, top(x1)), (x0, t, top(x0))], skip=('b', 't'))
    for k in range(1, n):
        x = 0.2 + (w - 0.38) * k / n
        prism(g, 'metal', circle(x, 0, 0.055, 3, k), 1.15, top(x), caps=(False, False))
    m = 4
    for k in range(m):
        a, b = w * k / m, w * (k + 1) / m
        hexa(g, 'metal', [(a, -t - 0.03, top(a) - 0.05), (b, -t - 0.03, top(b) - 0.05), (b, t + 0.03, top(b) - 0.05), (a, t + 0.03, top(a) - 0.05)],
             [(a, -t - 0.03, top(a) + 0.13), (b, -t - 0.03, top(b) + 0.13), (b, t + 0.03, top(b) + 0.13), (a, t + 0.03, top(a) + 0.13)],
             skip=(('s1',) if k < m - 1 else ()) + (('s3',) if k else ()))
    g.pop()


PX0, PX1 = 3.2, 6.4


def gate_piers(g, rng, top, old=False):
    for s in (-1, 1):
        x0, x1 = sorted((s * PX0, s * PX1))
        hexa(g, 'k_cokol', [(x0 - 0.12, -1.42, -0.6), (x1 + 0.12, -1.42, -0.6), (x1 + 0.12, 1.42, -0.6), (x0 - 0.12, 1.42, -0.6)],
             [(x0 - 0.05, -1.32, 0.9), (x1 + 0.05, -1.32, 0.9), (x1 + 0.05, 1.32, 0.9), (x0 - 0.05, 1.32, 0.9)], skip=('b',))
        pillar(g, rng, x0 + 0.06, x1 - 0.06, -1.15, 1.15, [0.9, 2.05, 3.1, 4.25, 5.3, 6.4, top], random.Random(30 + s) if old else None)
        c = (x0 + 0.0, x1 - 0.0)
        hexa(g, 'k_light', [(c[0] - 0.02, -1.25, top), (c[1] + 0.02, -1.25, top), (c[1] + 0.02, 1.25, top), (c[0] - 0.02, 1.25, top)],
             [(c[0] - 0.12, -1.4, top + 0.25), (c[1] + 0.12, -1.4, top + 0.25), (c[1] + 0.12, 1.4, top + 0.25), (c[0] - 0.12, 1.4, top + 0.25)], skip=())
        if not old:
            moss(g, rng, ((x0 + x1) / 2, -1.15), (1, 0), -0.5 * s, 0.88, 0.8, 0.7, 0.05)


def brama_v1(old=False):
    g, rng = Geo('cme'), random.Random(183)
    LIGHTS.clear()
    top = 7.3
    gate_piers(g, rng, top, old)
    zc = top + 0.25
    ty = 1.0 if old else 1.9       # v3: the ties end inside the plates, no beam end crosses a post
    # timber frame on the piers' inner halves: four posts, plates along the wall, knee braces
    for sx in (-1, 1):
        for sy in (-1, 1):
            obox(g, 'drewno', (sx * 3.85, sy * 0.8), (1, 0), 0.24, 0.24, zc, 9.3, skip=('b', 't'), top_scale=0.94)
            q = [(sx * 3.62, 8.15), (sx * 3.62, 8.6), (sx * 2.75, 9.32), (sx * 2.2, 9.32)]
            loft(g, 'drewno2', [[(x, sy * 0.8 + d, z) for x, z in q] for d in (-0.13, 0.13)])
        box(g, 'drewno', sx * 3.85 - 0.2, sx * 3.85 + 0.2, -ty, ty, 9.22, 9.62)      # tie under the gable
    for sy in (-1, 1):
        box(g, 'drewno', -4.55, 4.55, sy * 0.8 - 0.26, sy * 0.8 + 0.26, 9.3, 9.75, skip=())
    # shingled saddle roof, its ridge sagging with age
    ze, zr, hy, hx = 9.3, 13.1, 2.75, 5.0
    sag = lambda t: -0.34 * math.sin(math.pi * t) + 0.12
    for sy in (-1, 1):
        def P(t, r, sy=sy):
            kick = 0.35 * (1 - r) ** 3
            return (-hx + 2 * hx * t, sy * hy * (1 - r) + sy * kick * 0.5, ze + (zr - ze) * r + kick * 0.7 + sag(t) * r)
        shingles(g, rng, P, 6, 7 if old else 8, 'gont', 'gont2', lip=0.14, drop=0.16)
        n = 5
        for k in range(n):      # boarded underside
            q = [P(k / n, 0), P(k / n, 1), P((k + 1) / n, 1), P((k + 1) / n, 0)]
            q = [(x, y, z - 0.26) for x, y, z in q]
            g.poly('deski', q if sy < 0 else q[::-1])
        a, b = P(0, 0), P(1, 0)       # eaves board, closes the tiles over the boarding
        q = [(a[0], a[1], a[2] - 0.27), (b[0], b[1], b[2] - 0.27), (b[0], b[1], b[2] + 0.03), (a[0], a[1], a[2] + 0.03)]
        g.poly('drewno', q if sy < 0 else q[::-1])
        for sx in (-1, 1):      # barge boards, crossing nothing: they stop at the ridge
            t = 0 if sx < 0 else 1
            a, b = Vector(P(t, -0.03)), Vector(P(t, 1.0))
            x = sx * (hx + 0.02)
            q = [(x, a.y, a.z - 0.35), (x, a.y, a.z + 0.16), (x, 0, b.z + 0.2), (x, 0, b.z - 0.42)]
            loft(g, 'drewno', [q, [(p[0] - sx * 0.16, p[1], p[2]) for p in q]])
    for k in range(5):          # ridge board
        t0, t1 = k / 5, (k + 1) / 5
        a, b = -hx + 2 * hx * t0, -hx + 2 * hx * t1
        za, zb = zr + sag(t0), zr + sag(t1)
        for sy in (-1, 1):
            q = [(a, sy * 0.34, za - 0.18), (b, sy * 0.34, zb - 0.18), (b, 0, zb + 0.27), (a, 0, za + 0.27)]
            g.poly('drewno', q if sy < 0 else q[::-1])
    for sx in (-1, 1):          # gable ends of upright boards behind the barge boards
        x = sx * 4.35
        for y0, y1, k in ((-1.85, -0.95, 'deski2'), (-0.9, 0.0, 'deski'), (0.05, 0.9, 'deski2'), (0.95, 1.85, 'deski')):
            zz = lambda y: ze + (zr - ze) * (1 - abs(y) / hy) - 0.12
            q = [(x, y0, 9.6), (x, y1, 9.6), (x, y1, zz(y1)), (x, y0, zz(y0))]
            g.poly(k, q if sx > 0 else q[::-1])
        lantern(g, (sx * 5.75, 0), zc, 1.25)
        grille(g, (sx * 3.12, 1.05), math.radians(90 - sx * 16), 2.9, 5.6, 6.7)
    return g


# ---------------------------------------------------------------- crypt
def hourglass(g, c, y, s=1.0):
    """Hourglass standing in a round niche: two bulbs, sand, a plate above and below, two side posts."""
    x, z = c
    lathe2 = lambda key, prof, n=6: lathe(g, key, (x, y), [(r * s, z + h * s) for r, h in prof], 7, cap0=True)
    lathe2('k_light', [(0.52, -0.92), (0.52, -0.74)], 8)
    lathe2('k_light', [(0.52, 0.74), (0.52, 0.92)], 8)
    lathe2('k_light', [(0.4, -0.74), (0.34, -0.3), (0.07, 0), (0.34, 0.3), (0.4, 0.74)], 8)
    for sx in (-1, 1):
        box(g, 'k_dark', x + sx * 0.46 * s - 0.05, x + sx * 0.46 * s + 0.05, y - 0.05, y + 0.05, z - 0.74 * s, z + 0.74 * s, skip=('-z', '+z', '+y'))
    # the sand: gilded, low in the upper bulb, a heap in the lower
    lathe2('zloto', [(0.42, -0.72), (0.38, -0.42), (0.0, -0.2)], 8)


def krypta_v1(old=False):
    g, rng = Geo('cme'), random.Random(184)
    LIGHTS.clear()
    HX, Y0, Y1, Z0, ZE = 3.7, -3.0, 4.3, 0.7, 6.0
    ridge = 11.6
    slope = (ridge - ZE) / (HX + 0.55)
    yf = Y0
    # plinth with a sloped top, steps
    for ring in ([(-HX - 0.5, Y0 - 0.45), (HX + 0.5, Y0 - 0.45), (HX + 0.5, Y1 + 0.5), (-HX - 0.5, Y1 + 0.5)],):
        prism(g, 'k_cokol', ring, -0.6, 0.55, caps=(False, False))
        prism(g, 'k_cokol', ring, 0.55, Z0 + 0.05, caps=(False, False), prof_top=[(-HX - 0.1, Y0 - 0.08), (HX + 0.1, Y0 - 0.08), (HX + 0.1, Y1 + 0.1), (-HX - 0.1, Y1 + 0.1)])
    for i, (w, y, z) in enumerate(((2.7, -5.0, 0.25), (2.3, -4.35, 0.5), (1.9, -3.75, 0.72))):
        box(g, 'k_light' if i % 2 else 'k_mid', -w, w, y, Y0 + 0.1, -0.6 if i == 0 else z - 0.3, z, skip=('+y', '-z'))
    # core
    gz = lambda x: ZE + (HX + 0.55 - abs(x)) * slope
    for s in (-1, 1):
        q = [(s * HX, Y0, 0.6), (s * HX, Y1, 0.6), (s * HX, Y1, ZE + 0.4), (s * HX, Y0, ZE + 0.4)]
        g.poly('fuga', q if s > 0 else q[::-1])
    back = [(-HX, 0.6), (HX, 0.6), (HX, gz(HX)), (0, gz(0) - 0.1), (-HX, gz(HX))]
    face_poly(g, 'fuga', (0, Y1), (-1, 0), back)
    # front core with the portal's hole
    ZS = 4.3 if old else 4.0       # v3: round arches, so that it does not read as a chapel
    OP = arch(1.45, ZS, 5.75, 8) if old else lancet(1.45, 4.0, 5.9, 4)
    lift = 0.55      # the front gable stands over the roof
    edge = lambda z: min(HX, (ridge + lift - z) / slope)
    for i in range(len(OP) // 2):
        (xa, za), (xb, zb) = OP[i], OP[i + 1]
        for s in (-1, 1):
            flat_xz(g, 'fuga', [(s * xa, za), (s * HX, za), (s * HX, zb), (s * xb, zb)], Y0)
    for s in (-1, 1):
        flat_xz(g, 'fuga', [(s * 1.45, 0.7), (s * HX, 0.7), (s * HX, ZS), (s * 1.45, ZS)], Y0)
    zt = OP[len(OP) // 2][1]
    zk = ridge + lift - HX * slope
    flat_xz(g, 'fuga', [(-HX, zt), (HX, zt), (HX, 5.97), (-HX, 5.97)], Y0)
    flat_xz(g, 'k_dark', [(-HX, 5.97), (HX, 5.97), (HX, zk), (0, ridge + lift), (-HX, zk)], Y0)
    # stones: the corner stones wrap with one tone per course
    cs = [0.75, 1.75, 2.8, 3.8, 4.9, 6.0]
    n = len(cs) - 1
    tone = [[rng.choice(('k_mid', 'k_light', 'k_mid', 'k_dark')) for _ in range(n)] for _ in range(4)]
    L = Y1 - Y0
    WX = (1.75, L - 1.75)
    for s in (-1, 1):
        o, u = ((s * HX, Y0), (0, 1)) if s > 0 else ((s * HX, Y1), (0, -1))
        t = (tone[1], tone[2]) if s > 0 else (tone[3], tone[0])
        masonry(g, o, u, cs, rng, lambda a, b: (0, L), t, holes=[(w - 0.72, w + 0.72, 1.8, 5.05) for w in WX], b=(1.6, 2.6), fid=f'krypta bok{s}', lite=True)
        for w in WX:       # lancets: warm light, a stone frame, no bars
            inn, out = (arch(0.45, 4.1, 4.55, 6), arch(0.77, 4.1, 4.87, 6)) if old else (lancet(0.4, 3.9, 4.75, 2), lancet(0.72, 3.9, 5.2, 2))
            inn, out = [(inn[0][0], 2.2)] + inn + [(inn[-1][0], 2.2)], [(out[0][0], 2.0)] + out + [(out[-1][0], 2.0)]
            oo = (o[0] + u[0] * w, o[1] + u[1] * w)
            face_poly(g, 'ogien', oo, u, inn, 0.02)
            for a, b, c, d in zip(inn, inn[1:], out[1:], out):
                face_poly(g, 'k_light', oo, u, [a, b, c, d], 0.2)
                P3 = lambda p, f: (oo[0] + u[0] * p[0] + u[1] * f, oo[1] + u[1] * p[0] - u[0] * f, p[1])
                for p, q in ((b, a), (d, c)):
                    q4 = [P3(p, 0.0), P3(q, 0.0), P3(q, 0.2), P3(p, 0.2)]
                    g.poly('k_dark', q4)
            nn = (u[1], -u[0])
            obox(g, 'k_mid', (oo[0] + nn[0] * 0.15, oo[1] + nn[1] * 0.15), u, 0.85, 0.22, 1.85, 2.2, skip=())
            light(g, (oo[0] + nn[0] * 1.0, oo[1] + nn[1], 3.2), 0.5)
        # mid buttress between the lancets
        c = (s * (HX + 0.4), (Y0 + Y1) / 2)
        obox(g, 'k_dark', c, (0, 1), 0.55, 0.5, 0.0, 3.4, skip=('b', 't'))
        for a, b, kk in ((0.62, 1.7, 'k_mid'), (1.76, 2.6, 'k_light'), (2.66, 3.4, 'k_mid')):
            obox(g, kk, c, (0, 1), 0.6, 0.56, a, b, skip=('b',))
        q = [(s * (HX + 1.02), 3.4), (s * HX, 3.4), (s * HX, 4.4)]
        loft(g, 'k_light', [[(x, c[1] + d * 0.66, z) for x, z in q] for d in (-1, 1)])
    masonry(g, (HX, Y1), (-1, 0), cs + [7.0, 8.0, 9.0, 10.0], rng,
            lambda a, b: (0, 2 * HX) if b <= 6.05 else (HX - (gz(0) - b) / slope + 0.1, HX + (gz(0) - b) / slope - 0.1), (tone[2], tone[3]), b=(1.8, 2.7), fid='krypta tyl', lite=True)
    gcs = cs + [7.0, 7.9, 8.8, 9.7, 10.7]
    masonry(g, (-HX, Y0), (1, 0), gcs, rng,
            lambda a, b: (0, 2 * HX) if b <= 6.05 else (HX - (ridge + lift - b) / slope + 0.05, HX + (ridge + lift - b) / slope - 0.05), (tone[0], tone[1]),
            holes=[(HX - 1.95, HX + 1.95, 0.6, 4.9), (HX - 1.35, HX + 1.35, 4.9, 6.0), (HX - 1.35, HX + 1.35, 7.0, 9.75)], b=(1.4, 2.1), fid='krypta przod')
    # portal: jambs and voussoirs of pale stone, set forward
    OI, OO = [(1.45, 0.72)] + OP + [(-1.45, 0.72)], None
    outer = arch(2.0, ZS, 6.35, 8) if old else lancet(2.0, 4.0, 6.6, 4)
    OO = [(2.0, 0.72)] + outer + [(-2.0, 0.72)]
    m = len(OI)
    for i in range(m - 1):
        a, b, c, d = OI[i], OI[i + 1], OO[i + 1], OO[i]
        parts = 2 if i in (0, m - 2) else 1
        for k in range(parts):
            le = lambda p, q, t: (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t)
            t0, t1 = k / parts + 0.012, (k + 1) / parts - 0.012
            pts = [le(a, b, t0), le(a, b, t1), le(d, c, t1), le(d, c, t0)]
            key = ('k_light', 'k_mid')[(i + k) % 2]
            loft(g, key, [[(x, Y0 + 0.02, z) for x, z in pts], [(x, Y0 - 0.3, z) for x, z in pts]], cap0=False)
        # reveal into the wall
        q = [(a[0], Y0, a[1]), (b[0], Y0, b[1]), (b[0], Y0 + 0.7, b[1]), (a[0], Y0 + 0.7, a[1])]
        g.poly('k_dark', q)
    # the dark inside, a light burning at its back
    yb = Y0 + 2.9
    dark = [(-1.45, 0.72), (1.45, 0.72)] + OP[0:] 
    face_poly(g, 'blask' if old else 'otwor', (0, yb), (1, 0), OI)
    for i in range(m - 1):
        a, b = OI[i], OI[i + 1]
        g.poly('blask' if old and i >= m - 4 else 'otwor', [(a[0], Y0 + 0.7, a[1]), (b[0], Y0 + 0.7, b[1]), (b[0], yb, b[1]), (a[0], yb, a[1])])
    g.poly('k_dark', [(-1.45, Y0 - 0.3, 0.73), (1.45, Y0 - 0.3, 0.73), (1.45, yb, 0.73), (-1.45, yb, 0.73)])
    if old:         # v3 mirrored: the door hangs on the right, its gap open to whoever comes up the path from the raven
        g.push(Matrix.Scale(-1, 4, (1, 0, 0)))
    if old:         # candles on a ledge in the gap of the door, the wall behind and beside them lit
        box(g, 'k_dark', 0.25, 1.4, yb - 0.75, yb - 0.05, 0.73, 1.75, skip=('-z', '+y', '+x'))
        for x, y, h, w in ((0.55, 0.35, 0.55, 0.13), (0.88, 0.5, 0.85, 0.15), (1.19, 0.32, 0.4, 0.13)):
            c = (x, yb - y)
            lathe(g, 'kwiat2', c, [(w, 1.75), (w * 0.9, 1.75 + h)], 3)
            lathe(g, 'ogien', c, [(0.05, 1.75 + h), (0.12, 1.95 + h), (0, 2.3 + h)], 3, cap1=False)
        light(g, (0.88, yb - 1.0, 2.9), 0.2)
    else:
        candle(g, (0.8, yb - 0.5), 0.73, 1.4)
    # door leaf, ajar inwards: upright boards, iron only as studs
    g.push(Matrix.Translation((-1.42, Y0 + 0.62, 0)) @ Matrix.Rotation(math.radians(45 if old else 26), 4, 'Z'))
    half = [(x + 1.42, z) for x, z in OP]
    ztop = lambda x: max(ZS, min((za + (zb - za) * (x - xa) / (xb - xa)) for (xb, zb), (xa, za) in zip(half, half[1:]) if xa - 1e-6 <= x <= xb + 1e-6))
    bx = [0.0, 0.52, 1.0, 1.42, 1.88, 2.36, 2.8]
    for k in range(6):
        a, b = bx[k] + 0.02, bx[k + 1] - 0.02
        d = 0.03 * (k % 2)
        q = [(a, 0.78), (b, 0.78), (b, ztop(b) - 0.06), (a, ztop(a) - 0.06)]
        loft(g, 'deski' if k % 2 else 'drewno', [[(x, 0.1, z) for x, z in q], [(x, -0.08 - d, z) for x, z in q]])
    lathe(g, 'metal', (2.45, -0.2), [(0.0, 2.75), (0.13, 2.88), (0.0, 3.02)], 6)
    g.pop()
    if old:
        g.pop()
    # gable: round niche with the hourglass
    zc = 8.35
    ci = circle(0, zc, 1.02, 10, math.pi / 10)
    co = circle(0, zc, 1.36, 10, math.pi / 10)
    face_poly(g, 'otwor', (0, Y0), (1, 0), ci, 0.02)
    for i in range(10):
        j = (i + 1) % 10
        loft(g, 'k_light' if i % 2 else 'k_mid', [[(p[0], Y0, p[1]) for p in (ci[i], ci[j], co[j], co[i])],
                                                 [(p[0], Y0 - 0.24, p[1]) for p in (ci[i], ci[j], co[j], co[i])]], cap0=False)
    hourglass(g, (0, zc), Y0 - 0.05, 0.92)
    # front gable's coping: raking slabs, kneelers, a round knob at the top (no spike)
    for s in (-1, 1):
        a, b = Vector((s * (HX + 0.35), 0, zk - 0.35 * slope)), Vector((0, 0, ridge + lift))
        for k in range(4):
            p, q = a.lerp(b, k / 4 + 0.006), a.lerp(b, (k + 1) / 4 - (0.006 if k < 3 else 0))
            nn = Vector((s * slope, 0, 1)).normalized()
            quad = [p, q, q + nn * 0.3, p + nn * 0.3]
            if k == 3:
                quad[2] = Vector((0, 0, ridge + lift + 0.3 / nn.z))
            loft(g, 'k_light' if k % 2 else 'k_mid', [[(v.x, Y0 - 0.32, v.z) for v in quad], [(v.x, Y0 + 0.75, v.z) for v in quad]])
        zb = zk - 0.35 * slope
        q = [(s * x, z) for x, z in ((HX - 0.25, zb - 0.75), (HX + 0.62, zb - 0.75), (HX + 0.62, zb + 0.08), (HX + 0.35, zb + 0.08), (HX, zk + 0.06), (HX - 0.25, zk + 0.06))]
        loft(g, 'k_light', [[(x, y, z) for x, z in q] for y in (Y0 - 0.3, Y0 + 0.75)])
    q = [(-HX, zk), (0, ridge + lift), (HX, zk), (HX, ZE), (-HX, ZE)]
    face_poly(g, 'k_dark', (0, Y0 + 0.7), (-1, 0), [(-x, z) for x, z in q])
    zt = ridge + lift + 0.3
    lathe(g, 'k_mid', (0, Y0 + 0.2), [(0.34, zt - 0.1), (0.24, zt + 0.3), (0.42, zt + 0.62), (0.36, zt + 0.95), (0, zt + 1.12)], 6)
    # slate roof
    ya, yb2 = Y0 + 0.65, Y1 + 0.45
    for s in (-1, 1):
        def P(t, r, s=s):
            kick = 0.3 * (1 - r) ** 3
            return (s * ((HX + 0.65) * (1 - r) + kick * 0.5), ya + (yb2 - ya) * t, ZE - 0.1 + (ridge - ZE + 0.1) * r + kick * 0.5 - 0.12 * math.sin(math.pi * t) * r)
        shingles(g, rng, P, 6, 7, 'dach', 'dach2', lip=0.12, drop=0.1)
        e = [P(0, 0), P(1, 0)]
        q = [(e[0][0], ya, e[0][2] - 0.01), (e[1][0], yb2, e[1][2] - 0.01), (s * HX, yb2, ZE + 0.3), (s * HX, ya, ZE + 0.3)]
        g.poly('drewno', q if s < 0 else q[::-1])
        for p, d in ((e[0], 1), (e[1], -1)):     # the eaves box closed at both ends
            q = [(p[0], p[1], p[2] - 0.01), (s * HX, p[1], ZE + 0.3), (s * HX, p[1], ZE + 0.95)]
            g.poly('drewno', q if s * d < 0 else q[::-1])
        # verge at the back
        a, b = P(1, 0), P(1, 1)
        q = [(a[0], yb2 + 0.03, a[2] - 0.3), (a[0], yb2 + 0.03, a[2] + 0.12), (0, yb2 + 0.03, b[2] + 0.12), (0, yb2 + 0.03, b[2] - 0.4)]
        loft(g, 'drewno', [q, [(x, y - 0.5, z) for x, y, z in q]])
    for k in range(4):
        a, b = ya + (yb2 - ya) * k / 4, ya + (yb2 - ya) * (k + 1) / 4
        z = lambda y: ridge - 0.12 * math.sin(math.pi * (y - ya) / (yb2 - ya))
        for s in (-1, 1):
            q = [(s * 0.4, a, z(a) - 0.25), (s * 0.4, b, z(b) - 0.25), (0, b, z(b) + 0.22), (0, a, z(a) + 0.22)]
            g.poly('dach', q if s > 0 else q[::-1])
    # lantern on its own stone post beside the steps, a grave light and flowers on the other side
    c = (3.45, -4.1)
    prism(g, 'k_dark', circle(*c, 0.62, 6), -0.4, 0.45)
    prism(g, 'k_mid', circle(*c, 0.42, 6), 0.45, 2.3, caps=(False, False), prof_top=circle(*c, 0.34, 6))
    prism(g, 'k_light', circle(*c, 0.52, 6), 2.3, 2.55, caps=(True, True))
    lantern(g, c, 2.55, 1.0)
    for x, y, k in ((-3.35, -4.25, 'kwiat2'), (-4.0, -3.95, 'kwiat')):
        posy(g, rng, k, (x, y), 0.05, 0.5, 3, br=0.2)
    if old:
        creeper(g, rng, (HX, Y1), (-1, 0), [(5.9, 2.0, 1.5, 1.5), (5.4, 3.7, 1.1, 1.3), (6.3, 5.0, 0.85, 1.0)], 0.2, leaves=3)
        creeper(g, rng, (-HX, Y1), (0, -1), [(0.6, 1.7, 0.7, 1.1), (0.45, 3.2, 0.5, 0.9)], 0.2, leaves=2)
        low_moss(g, rng, (-HX, Y0), (1, 0), 0.1, 1.6, 0.78, 0.3, 0.17)
        damp(g, rng, (-HX, Y0), (1, 0), 0.2, 0.95, 5.93, 2.7, 0.112, 1)
        damp(g, rng, (-HX, Y0), (1, 0), 6.4, 7.15, 5.93, 1.6, 0.112, 1)
        for s in (-1, 1):
            damp(g, rng, (s * HX, (Y0 + Y1) / 2), (0, s), -3.4, -2.75, 5.93, 1.9, 0.112, 1)
        return g
    candle(g, (-2.35, -4.0), 0.25, 1.1)
    creeper(g, rng, (HX, Y1), (-1, 0), [(5.9, 2.0, 1.5, 1.5), (5.4, 3.7, 1.1, 1.3), (6.3, 5.0, 0.85, 1.0)], 0.2, leaves=15)
    creeper(g, rng, (-HX, Y1), (0, -1), [(0.6, 1.7, 0.7, 1.1), (0.45, 3.2, 0.5, 0.9)], 0.2, leaves=6)
    moss(g, rng, (-HX, Y0), (1, 0), 0.9, 0.78, 0.8, 0.7, 0.17)
    return g


# ---------------------------------------------------------------- graves (stone at +Y, mound toward -Y)
def tilt(g, y, back, side):
    g.push(Matrix.Translation((0, y, 0)) @ Matrix.Rotation(math.radians(side), 4, 'Y') @ Matrix.Rotation(math.radians(-back), 4, 'X'))


def rounded(hw, zs, zt, z0=-0.35, n=6):
    return [(-hw, z0), (hw, z0)] + arch(hw, zs, zt, n)


def wreath(g, key, c, y, r0, r1, n=9):
    a, b = circle(c[0], c[1], r0, n), circle(c[0], c[1], r1, n)
    for i in range(n):
        j = (i + 1) % n
        m0, m1 = ((a[i][0] + b[i][0]) / 2, (a[i][1] + b[i][1]) / 2), ((a[j][0] + b[j][0]) / 2, (a[j][1] + b[j][1]) / 2)
        P = lambda p, d: (p[0], y - d, p[1])
        g.poly(key, [P(a[i], 0), P(m0, 0.07), P(m1, 0.07), P(a[j], 0)])
        g.poly(key, [P(m0, 0.07), P(b[i], 0), P(b[j], 0), P(m1, 0.07)])


def grob_v1_a():
    """Round-headed slab with a wreath."""
    g, rng = Geo('cme'), random.Random(1)
    mound(g, rng, 'trawa', (0, -0.45), 0.95, 1.4, 0.4)
    box(g, 'k_dark', -1.0, 1.0, 0.95, 1.75, -0.3, 0.3, skip=('-z',))
    tilt(g, 1.35, 4, 2.5)
    slab(g, 'k_mid', rounded(0.82, 1.75, 2.62, 0.2), -0.24, 0.24, 0.07)
    flat_xz(g, 'k_dark', rounded(0.6, 1.72, 2.36, 0.62, 6), -0.25)
    wreath(g, 'k_light', (0, 1.6), -0.255, 0.24, 0.46)
    g.pop()
    posy(g, rng, 'kwiat', (-0.35, 0.25), 0.33, 0.42)
    posy(g, rng, 'kwiat2', (0.3, -0.5), 0.36, 0.36)
    candle(g, (0.5, 0.45), 0.22, 1.1)
    return g


def grob_v1_b():
    """Broken column, its top lying on the mound."""
    g, rng = Geo('cme'), random.Random(2)
    mound(g, rng, 'ziemia', (0, -0.6), 0.95, 1.2, 0.36)
    box(g, 'k_dark', -0.85, 0.85, 0.3, 1.75, -0.3, 0.32, skip=('-z',))
    box(g, 'k_mid', -0.65, 0.65, 0.45, 1.6, 0.32, 0.62, skip=('-z',))
    c = (0, 1.02)
    lathe(g, 'k_light', c, [(0.58, 0.62), (0.58, 0.74), (0.46, 0.86)], 8, cap1=False)
    r0, tops = circle(*c, 0.45, 8), (2.62, 2.45, 2.2, 2.05, 2.15, 2.4, 2.72, 2.84)
    rt = [(x, y, z) for (x, y), z in zip(circle(*c, 0.41, 8), tops)]
    loft(g, 'k_mid', [[(x, y, 0.86) for x, y in r0], rt], False, False)
    m = (0.05, 1.02, 2.25)
    for i in range(8):
        g.poly('k_light', [rt[i], rt[(i + 1) % 8], m])
    g.push(Matrix.Translation((0.2, -0.45, 0.62)) @ Matrix.Rotation(math.radians(38), 4, 'Z') @ Matrix.Rotation(math.radians(94), 4, 'Y'))
    lathe(g, 'k_mid', (0, 0), [(0.4, -0.55), (0.4, 0.45)], 7, cap0=True, cap1=False)
    lathe(g, 'k_light', (0, 0), [(0.4, 0.45), (0.55, 0.55), (0.55, 0.75)], 7, cap1=True)
    g.pop()
    posy(g, rng, 'kwiat3', (-0.5, -0.05), 0.28, 0.4)
    posy(g, rng, 'kwiat3', (-0.35, -1.2), 0.28, 0.36, 3)
    leaf(g, 'mech', (-0.3, 0.6, 1.5), (0.35, -0.1, -0.55), 0.14, 0)
    return g


def boulder(g, rng, key, c, prof, n=9, front=None, squash=0.7):
    """Rough rock; `front`: its -Y side is dressed flat at that y (for a carving)."""
    j = [rng.uniform(0.88, 1.1) for _ in range(n)]
    rings = []
    for r, z in prof:
        if r == 0:
            rings.append([(c[0], c[1], z)])
            continue
        ring = []
        for k in range(n):
            a = 2 * math.pi * k / n + 0.35
            x, y = c[0] + r * j[k] * math.cos(a), c[1] + r * j[(k + 3) % n] * squash * math.sin(a)
            ring.append((x, max(y, front) if front is not None else y, z + rng.uniform(-0.05, 0.05)))
        rings.append(ring)
    loft(g, key, rings, cap0=False)


SPRUCE = [(-0.1, 0.62), (0.1, 0.62), (0.1, 0.86), (0.6, 0.8), (0.3, 1.24), (0.48, 1.22), (0.23, 1.64), (0.36, 1.62), (0, 2.36),
          (-0.36, 1.62), (-0.23, 1.64), (-0.48, 1.22), (-0.3, 1.24), (-0.6, 0.8), (-0.1, 0.86)]


def spruce3(g, key, y):
    """An old leaning spruce: three separate tiers of drooping, torn boughs on a trunk with roots (no Christmas tree)."""
    P = lambda pts: flat_xz(g, key, [(x + 0.05 * (z - 1.4), z) for x, z in pts], y)
    Q = lambda pts: flat_xz(g, key, [(x + 0.05 * (z - 1.4), z) for x, z in pts], y + 0.015)      # trunk, behind the boughs
    Q([(-0.26, 0.4), (-0.02, 0.52), (0.22, 0.38), (0.07, 0.84), (-0.07, 0.84)])
    for z0, a, b, h in ((0.78, 0.6, 0.5, 0.5), (1.33, 0.38, 0.47, 0.42), (1.8, 0.3, 0.23, 0.64)):
        P([(-0.06, z0 + h), (-a * 0.5, z0 + h * 0.36), (-a, z0 - 0.07), (-a * 0.5, z0 + 0.05), (-0.12, z0 - 0.02), (b * 0.45, z0 + 0.06),
           (b, z0 - 0.02), (b * 0.55, z0 + h * 0.36), (0.05, z0 + h)])
    for z in (1.2, 1.68):
        Q([(-0.05, z), (0.05, z), (0.05, z + 0.2), (-0.05, z + 0.2)])


def grob_v3_c():
    """Boulder with an old spruce cut into its dressed face, a tone darker than the rock."""
    g, rng = Geo('cme'), random.Random(3)
    mound(g, rng, 'trawa', (0, -0.55), 0.95, 1.3, 0.38)
    boulder(g, rng, 'k_mid', (0, 1.25), [(1.02, -0.3), (1.08, 0.7), (1.0, 1.7), (0.74, 2.5), (0, 2.78)], 10, front=0.82)
    spruce3(g, 'k_dark', 0.79)
    posy(g, rng, 'kwiat2', (0.45, 0.35), 0.28, 0.42)
    posy(g, rng, 'kwiat2', (-0.3, -0.7), 0.32, 0.36, 2)
    candle(g, (-0.5, 0.35), 0.2, 1.1)
    return g


def grob_v1_c():
    """Boulder with a spruce (jagged, so that it never reads as a face from afar) carved into its dressed face."""
    g, rng = Geo('cme'), random.Random(3)
    mound(g, rng, 'trawa', (0, -0.55), 0.95, 1.3, 0.38)
    boulder(g, rng, 'k_dark', (0, 1.25), [(1.02, -0.3), (1.08, 0.7), (1.0, 1.7), (0.74, 2.5), (0, 2.78)], 10, front=0.82)
    flat_xz(g, 'k_mid', SPRUCE, 0.79)
    posy(g, rng, 'kwiat2', (0.45, 0.35), 0.28, 0.42)
    posy(g, rng, 'kwiat', (-0.3, -0.7), 0.32, 0.36)
    candle(g, (-0.5, 0.35), 0.2, 1.1)
    leaf(g, 'mech', (-0.75, 0.9, 0.05), (-0.1, -0.35, 0.7), 0.12, 0)
    leaf(g, 'mech', (0.8, 0.85, 0.05), (0.15, -0.3, 0.6), 0.12, 0)
    return g


def bowl(g, c, z, s=1.0, key='k_light', fire=True, n=8):
    lathe(g, key, c, [(0.28 * s, z), (0.18 * s, z + 0.14 * s), (0.5 * s, z + 0.42 * s), (0.5 * s, z + 0.52 * s), (0.38 * s, z + 0.52 * s)], n, cap1=False)
    lathe(g, 'ziemia' if not fire else 'metal', c, [(0.39 * s, z + 0.515 * s), (0, z + 0.55 * s)], n)
    if fire:
        lathe(g, 'ogien', c, [(0.2 * s, z + 0.45 * s), (0.17 * s, z + 0.62 * s), (0, z + 0.95 * s)], 5)
        light(g, (c[0], c[1], z + 1.1 * s), 0.2)


def grob_v1_d():
    """Lying slab, a burning bowl at its head."""
    g, rng = Geo('cme'), random.Random(4)
    mound(g, rng, 'ziemia', (0, 0), 1.0, 1.8, 0.16, 8)
    hexa(g, 'k_dark', [(-0.82, -1.5, -0.2), (0.82, -1.5, -0.2), (0.82, 1.6, -0.2), (-0.82, 1.6, -0.2)],
         [(-0.78, -1.45, 0.3), (0.78, -1.45, 0.3), (0.78, 1.55, 0.55), (-0.78, 1.55, 0.55)], skip=('b',))
    sl = lambda y, d: 0.32 + (y + 1.5) * 0.083 + d
    w = 0.9
    a = [(-w, -1.6), (w, -1.6), (w, 0.72), (-w, 0.72)]
    f = lambda k, d: [(x * k, -0.44 + (y + 0.44) * k, sl(-0.44 + (y + 0.44) * k, d)) for x, y in a]
    loft(g, 'k_mid', [f(1, 0), f(1, 0.17), f(0.94, 0.23)])
    q = f(0.76, 0.24)
    g.poly('k_dark', q)
    # a carved sprig on the slab: leaves in a row, no stem crossing them
    for i, y in enumerate((-1.2, -0.75, -0.3, 0.12)):
        s = 1 if i % 2 else -1
        g.poly('k_light', [(0, y - 0.18, sl(y - 0.18, 0.26)), (s * 0.34, y - 0.02, sl(y, 0.26)), (s * 0.4, y + 0.26, sl(y + 0.26, 0.26)), (s * 0.06, y + 0.12, sl(y + 0.12, 0.26))][::s])
    box(g, 'k_dark', -0.62, 0.62, 0.8, 1.7, 0.3, 0.95, skip=('-z',))
    box(g, 'k_light', -0.72, 0.72, 0.72, 1.78, 0.95, 1.12)
    bowl(g, (0, 1.25), 1.12, 1.15, n=7)
    posy(g, rng, 'kwiat', (-0.72, -1.55), 0.12, 0.36)
    posy(g, rng, 'kwiat2', (0.78, -1.3), 0.1, 0.32, 2)
    return g


def stela3(g, zt=2.55, hw=0.46):
    """v3: a hood instead of a flat little roof: steep, its eaves low on both sides and the ends flaring from ridge to
    eave, so that from the side it is a tapering cap and never the bar of a T."""
    slab(g, 'drewno2', [(-hw, -0.3), (hw, -0.3), (hw * 0.93, zt - 0.5), (0, zt + 0.32), (-hw * 0.93, zt - 0.5)], -0.13, 0.22, 0.04)
    for s in (-1, 1):
        e, m, t = (0.8, zt - 1.2), (0.5, zt - 0.5), (0, zt + 0.42)
        rings = []
        for (x, z), d, k in ((e, 0.2, 0.09), (m, 0.12, 0.13), (t, 0.06, 0.17)):
            rings.append([(s * x, -0.13 - d, z), (s * x, 0.22 + d, z), (s * (x + (k if x else 0)), 0.22 + d, z + k), (s * (x + (k if x else 0)), -0.13 - d, z + k)])
        loft(g, 'gont', rings, True, False)


def stela(g, rng, zt=2.55, hw=0.46):
    """One upright board under a little steep roof. The roof sits on the very top: nothing passes the board."""
    q = [(-hw, -0.3), (hw, -0.3), (hw * 0.93, zt - 0.3), (0, zt + 0.35), (-hw * 0.93, zt - 0.3)]
    slab(g, 'drewno2', q, -0.13, 0.22, 0.04)
    for s in (-1, 1):
        a, b = (s * 0.74, zt - 0.58), (0, zt + 0.44)
        q = [a, b, (0, b[1] + 0.17), (s * 0.8, a[1] + 0.07)]
        loft(g, 'gont', [[(x, y, z) for x, z in q] for y in (-0.34, 0.4)])


def grob_v1_e(old=False):
    """Wooden stela with a roof, a leaf carved into it (v3: no light, a hood)."""
    g, rng = Geo('cme'), random.Random(5)
    mound(g, rng, 'ziemia', (0, -0.35), 0.92, 1.45, 0.42)
    tilt(g, 1.35, 3, -3)
    stela3(g) if old else stela(g, rng)
    leafp = [(0, 0.95), (0.2, 1.25), (0.24, 1.5), (0.13, 1.75), (0, 1.98), (-0.13, 1.75), (-0.24, 1.5), (-0.2, 1.25)]
    flat_xz(g, 'deski', leafp, -0.14)
    for s in (-1, 1) if not old else ():
        flat_xz(g, 'gont', [(s * 0.05, 1.12), (s * 0.14, 1.32), (s * 0.15, 1.5), (s * 0.05, 1.75)], -0.15)
    g.pop()
    for x, r in ((-0.52, 0.34), (0.5, 0.38), (0.0, 0.3)):
        boulder(g, rng, 'k_dark', (x, 1.1 - abs(x) * 0.2), [(r, -0.15), (r * 0.8, 0.22), (0, 0.34)], 5, squash=0.8)
    if old:
        leaf(g, 'mech', (0.4, 0.55, 0.2), (0.15, -0.3, 0.5), 0.12, 0)
    else:
        candle(g, (0.35, 0.45), 0.3, 1.2)
    posy(g, rng, 'kwiat2', (-0.4, 0.2), 0.34, 0.42)
    posy(g, rng, 'kwiat3', (0.15, -0.75), 0.36, 0.38)
    return g


# ---------------------------------------------------------------- the watchers
def plinth(g, rng, key='k_mid', r=1.75, h=3.0):
    """Eight-sided stepped plinth with grave lights and flowers round its foot."""
    lathe(g, 'k_cokol', (0, 0), [(r + 1.35, -0.4), (r + 1.3, 0.35)], 8)
    lathe(g, 'k_dark', (0, 0), [(r + 0.65, 0.35), (r + 0.6, 0.75)], 8)
    lathe(g, 'fuga', (0, 0), [(r - 0.06, 0.75), (r - 0.06, h)], 8, cap1=False)
    ring = circle(0, 0, r / math.cos(math.pi / 8) * 0.96, 8, math.pi / 8)
    for i in range(8):
        a, b = ring[i], ring[(i + 1) % 8]
        W = math.dist(a, b)
        u = norm2((b[0] - a[0], b[1] - a[1]))
        # lower stones wrap the corners and meet in mid face, upper ones meet at the corners: no joint runs through
        m, e = W * (0.6 if i % 2 else 0.4), math.tan(math.pi / 8)
        tn = lambda q: (key, 'k_light', key, 'k_dark', 'k_light', key, 'k_light', 'k_dark')[q % 8]
        block(g, tn(i), a, u, 0, m - 0.03, 0.78, 1.75, 0.08, 0.05, e, None)
        block(g, tn(i + 1), a, u, m + 0.03, W, 0.78, 1.75, 0.08, 0.05, None, e)
        block(g, (key, 'k_light')[i % 2], a, u, 0.03, W - 0.03, 1.82, h - 0.03, 0.08, 0.05)
    lathe(g, 'k_light', (0, 0), [(r, h), (r + 0.3, h + 0.2), (r + 0.3, h + 0.42), (r + 0.1, h + 0.55)], 8, cap0=True)
    for a, k in ((-1.2, 'kwiat2'), (-2.0, 'kwiat'), (0.5, 'kwiat'), (2.5, 'kwiat2')):
        posy(g, rng, k, ((r + 0.98) * math.cos(a), (r + 0.98) * math.sin(a)), 0.35, 0.36, 3)
    for a, s in ((-1.75, 1.2), (-1.5, 0.9), (0.15, 1.1), (1.7, 1.2), (3.3, 1.0)):
        candle(g, ((r + 0.95) * math.cos(a), (r + 0.95) * math.sin(a)), 0.35, s)
    return h + 0.55


def aniol_v1():
    """A raven keeping watch on a rock, head turned to the side."""
    g, rng = Geo('cme'), random.Random(186)
    LIGHTS.clear()
    z = plinth(g, rng)
    boulder(g, rng, 'k_dark', (0, 0.1), [(1.62, z - 0.1), (1.5, z + 0.5), (1.0, z + 1.0), (0, z + 1.05)], 9, squash=0.9)
    g.push(Matrix.Translation((0, 0.15, z + 0.95)) @ Matrix.Scale(1.12, 4))
    # body from tail to neck
    S = lambda y, zz, a, b, x=0.0: ((x, y, zz), a, b)
    spine(g, 'posag', [S(2.75, 0.18, 0.5, 0.05), S(1.75, 0.72, 0.46, 0.14), S(1.15, 1.1, 0.55, 0.4), S(0.45, 1.6, 0.86, 0.78), S(-0.25, 2.2, 0.98, 0.92),
                       S(-0.68, 2.85, 0.84, 0.8), S(-0.82, 3.4, 0.6, 0.6, 0.02), S(-0.9, 3.8, 0.5, 0.52, 0.05)], 10, up=(0, 0.6, 0.8))
    # ruffled throat, head and beak turned a little to its left
    g.push(Matrix.Translation((0.05, -0.92, 3.95)) @ Matrix.Rotation(math.radians(34), 4, 'Z') @ Matrix.Rotation(math.radians(10), 4, 'X'))
    spine(g, 'posag', [S(0.62, -0.05, 0.3, 0.3), S(0.3, 0.12, 0.52, 0.5), S(-0.12, 0.16, 0.54, 0.5), S(-0.5, 0.08, 0.38, 0.36), S(-0.72, 0.02, 0.24, 0.25)], 8)
    spine(g, 'posag2', [S(-0.55, 0.08, 0.26, 0.24), S(-1.0, 0.06, 0.17, 0.2), S(-1.45, -0.06, 0.08, 0.12), ((0, -1.7, -0.24), 0, 0)], 6)
    for s in (-1, 1):
        q = [(s * 0.5, -0.34, 0.28), (s * 0.545, -0.2, 0.38), (s * 0.53, -0.06, 0.28), (s * 0.545, -0.2, 0.18)]
        loft(g, 'metal', [q, [(s * 0.56, -0.2, 0.28)]], cap0=False)
        # brow
        q = [(s * 0.36, -0.52, 0.42), (s * 0.52, 0.02, 0.5), (s * 0.56, -0.05, 0.42), (s * 0.44, -0.5, 0.34)]
        loft(g, 'posag2', [q, [(p[0] * 0.8, p[1], p[2] + 0.03) for p in q]])
    g.pop()
    for k, (x, y, zz) in enumerate(((0.32, -1.5, 3.32), (-0.05, -1.58, 3.12), (-0.38, -1.42, 3.28), (0.14, -1.52, 2.86), (-0.22, -1.5, 2.8))):
        loft(g, 'posag2', [[(x - 0.17, y + 0.24, zz + 0.3), (x, y + 0.02, zz + 0.34), (x + 0.17, y + 0.24, zz + 0.3)], [(x, y + 0.02, zz - 0.3)]], cap0=False)
    # folded wings: coverts over two rows of long feathers, their tips over the tail
    for s in (-1, 1):
        spine(g, 'posag', [((s * 0.72, -0.72, 2.95), 0.12, 0.3), ((s * 0.98, -0.3, 2.45), 0.2, 0.62), ((s * 0.98, 0.35, 1.85), 0.2, 0.62), ((s * 0.78, 1.1, 1.3), 0.14, 0.42), ((s * 0.42, 2.2, 0.75), 0, 0)], 8, up=(0, 0.6, 0.8))
        for r, (n, ln, y0, z0, off, key) in enumerate(((5, 1.75, 0.55, 1.12, 1.03, 'posag2'), (5, 1.0, -0.15, 1.95, 1.19, 'posag2'))):
            for k in range(n):
                t = k / (n - 1)
                y, zz = y0 + t * 0.42 - (0.1 if r else 0), z0 + t * 0.75
                x = s * (off - (0.1 if r == 0 else 0.06) * abs(t - 0.4))
                d = Vector((-s * (0.32 if r == 0 else 0.1), 1.0, -0.62 + t * 0.06)).normalized() * ln * (0.85 + 0.3 * t)
                w = Vector((0, 0.45, 0.8)) * 0.17
                p = Vector((x, y, zz))
                q = [p - w, p + d * 0.75 - w, p + d, p + d * 0.75 + w, p + w]
                e = Vector((s * 0.07, 0, 0))
                loft(g, key, [[tuple(v) for v in q], [tuple(v + e) for v in q]])
        # thigh, foot and three claws on the rock
        spine(g, 'posag', [((s * 0.42, 0.2, 1.35), 0.34, 0.36), ((s * 0.44, -0.02, 0.75), 0.22, 0.24), ((s * 0.44, -0.05, 0.1), 0.11, 0.11)], 6, up=(0, 1, 0))
        for a in (-28, 2, 32):
            r = math.radians(a - 90)
            dx, dy = math.cos(r), math.sin(r)
            spine(g, 'posag2', [((s * 0.44, -0.05, 0.12), 0.11, 0.1), ((s * 0.44 + dx * 0.42, -0.05 + dy * 0.42, 0.14), 0.09, 0.09), ((s * 0.44 + dx * 0.78, -0.05 + dy * 0.78, -0.08), 0, 0)], 4)
    g.pop()
    return g


def tube(g, key, pts, r0, r1, n=5):
    m = len(pts) - 1
    spine(g, key, [(p, 0 if i == m and r1 == 0 else r0 + (r1 - r0) * i / m, 0 if i == m and r1 == 0 else r0 + (r1 - r0) * i / m) for i, p in enumerate(pts)], n, cap0=False, up=(0.2, 0.9, 0.3))


def aniol_v2():
    """A stag resting on a mossy rock, its head raised."""
    g, rng = Geo('cme'), random.Random(286)
    LIGHTS.clear()
    lathe(g, 'k_cokol', (0, 0), [(3.35, -0.4), (3.3, 0.35)], 10)
    boulder(g, rng, 'k_dark', (0, 0.2), [(2.75, 0.3), (2.85, 1.1), (2.55, 1.9), (0, 2.1)], 11, squash=0.86)
    boulder(g, rng, 'mech', (0.4, 0.5), [(2.35, 1.86), (1.9, 2.13), (0, 2.22)], 10, squash=0.75)
    creeper(g, rng, (0, -2.28), (1, 0), [(-1.3, 1.0, 0.7, 0.55), (1.1, 0.75, 0.8, 0.5)], 0.15, leaves=8)
    g.push(Matrix.Translation((0, 0.25, 2.05)) @ Matrix.Rotation(math.radians(-62), 4, 'Z') @ Matrix.Scale(1.05, 4))
    # facing -Y before the turn; lies on its chest, legs folded
    S = lambda y, zz, a, b, x=0.0: ((x, y, zz), a, b)
    spine(g, 'jelen', [S(2.35, 0.75, 0.28, 0.3), S(2.05, 0.8, 0.72, 0.7), S(1.4, 0.88, 0.95, 0.88), S(0.5, 0.92, 0.88, 0.84), S(-0.5, 0.98, 0.86, 0.9), S(-1.25, 1.12, 0.76, 0.86), S(-1.7, 1.3, 0.45, 0.55)], 10)
    spine(g, 'jelen', [((0, -0.85, 1.35), 0.6, 0.72), ((0, -1.4, 2.0), 0.46, 0.62), ((0.02, -1.75, 2.75), 0.36, 0.46), ((0.05, -1.95, 3.35), 0.32, 0.38)], 8, up=(0, 0.6, 0.8))
    spine(g, 'jelen2', [((0, -1.55, 0.9), 0.3, 0.3), ((0, -1.88, 1.6), 0.34, 0.3), ((0.02, -2.0, 2.3), 0.27, 0.2), ((0.03, -2.02, 2.9), 0, 0)], 6, up=(0, 0.6, 0.8))   # mane
    # tail
    spine(g, 'jelen2', [((0, 2.45, 1.05), 0.16, 0.14), ((0, 2.75, 0.8), 0.14, 0.1), ((0, 2.85, 0.45), 0, 0)], 5)
    for s in (-1, 1):
        # hind leg: haunch, hock, cannon lying forward
        spine(g, 'jelen', [((s * 0.72, 1.75, 0.95), 0.3, 0.52), ((s * 0.98, 1.1, 0.62), 0.3, 0.5), ((s * 1.06, 0.5, 0.35), 0.2, 0.26)], 7)
        spine(g, 'jelen2', [((s * 1.1, 1.9, 0.18), 0.12, 0.13), ((s * 1.18, 0.9, 0.14), 0.11, 0.12), ((s * 1.18, 0.05, 0.12), 0.13, 0.13), ((s * 1.18, -0.25, 0.08), 0.13, 0.08)], 5)
        # fore leg: shoulder, knee, folded under; the left one stretched out
        spine(g, 'jelen', [((s * 0.6, -0.75, 1.15), 0.26, 0.5), ((s * 0.74, -1.15, 0.62), 0.22, 0.34), ((s * 0.7, -1.7, 0.3), 0.17, 0.2)], 7)
        if s < 0:
            spine(g, 'jelen2', [((-0.7, -1.6, 0.26), 0.15, 0.15), ((-0.72, -2.4, 0.16), 0.11, 0.12), ((-0.74, -3.0, 0.1), 0.14, 0.12), ((-0.74, -3.3, 0.03), 0.12, 0.05)], 5)
        else:
            spine(g, 'jelen2', [((0.7, -1.75, 0.25), 0.16, 0.16), ((0.82, -1.1, 0.12), 0.11, 0.12), ((0.86, -0.55, 0.1), 0.12, 0.1)], 5)
    # head, turned toward the path
    g.push(Matrix.Translation((0.05, -2.0, 3.5)) @ Matrix.Rotation(math.radians(38), 4, 'Z'))
    spine(g, 'jelen', [S(0.4, 0.05, 0.24, 0.28), S(0.05, 0.1, 0.36, 0.36), S(-0.35, 0.02, 0.32, 0.31), S(-0.8, -0.16, 0.2, 0.2), S(-1.15, -0.28, 0.17, 0.16), S(-1.25, -0.31, 0.1, 0.09)], 8)
    spine(g, 'jelen2', [S(-1.12, -0.2, 0.12, 0.08), S(-1.3, -0.27, 0.09, 0.07)], 5)
    for s in (-1, 1):
        q = [(s * 0.3, -0.42, 0.12), (s * 0.35, -0.3, 0.2), (s * 0.355, -0.16, 0.13), (s * 0.35, -0.3, 0.07)]
        loft(g, 'metal', [q, [(s * 0.38, -0.3, 0.13)]], cap0=False)
        spine(g, 'jelen', [((s * 0.3, 0.12, 0.3), 0.08, 0.06), ((s * 0.62, 0.22, 0.42), 0.16, 0.06), ((s * 0.98, 0.3, 0.48), 0, 0)], 5)    # ear
        # antler: one sweeping beam, tines on its front only
        B = [(s * 0.16, 0.05, 0.4), (s * 0.42, 0.28, 0.95), (s * 0.95, 0.45, 1.5), (s * 1.2, 0.3, 2.15), (s * 1.05, 0.0, 2.75)]
        tube(g, 'jelen2', B, 0.11, 0.05, 5)
        for a, d in ((B[0], (s * 0.12, -0.55, 0.42)), (B[1], (s * 0.28, -0.62, 0.35)), (B[2], (s * 0.3, -0.6, 0.45)), (B[3], (s * 0.42, 0.18, 0.62)), (B[3], (s * 0.05, -0.62, 0.4))):
            a = Vector(a)
            d = Vector(d)
            tube(g, 'jelen2', [tuple(a), tuple(a + d * 0.55), tuple(a + d + Vector((0, 0, 0.16)))], 0.075, 0, 4)
    g.pop()
    g.pop()
    for a, k in ((-1.0, 'kwiat2'), (-2.2, 'kwiat3'), (-2.6, 'kwiat3'), (-0.55, 'kwiat'), (0.6, 'kwiat3'), (1.9, 'kwiat2'), (3.0, 'kwiat')):
        posy(g, rng, k, (2.95 * math.cos(a), 2.95 * math.sin(a)), 0.33, 0.42, 3, br=0.19)
    for a, s in ((-1.75, 1.2), (-1.4, 0.95), (1.3, 1.1), (-0.1, 1.0)):
        candle(g, (3.0 * math.cos(a), 3.0 * math.sin(a)), 0.35, s)
    return g


# ---------------------------------------------------------------- v2 pieces
def urn(g, c, z, s=1.0, key='k_light', n=6):
    lathe(g, key, c, [(0.17 * s, z), (0.3 * s, z + 0.48 * s), (0.15 * s, z + 0.74 * s), (0.2 * s, z + 0.82 * s), (0, z + 0.98 * s)], n)


def niche(g, o, u, s, z0, hw, zs, zt, depth, n=4, key='otwor', side='k_dark'):
    """Recess behind a face: back and reveal. Returns its outline (the face must leave it open)."""
    nn = (u[1], -u[0])
    pts = [(s + hw, z0)] + [(s + x, z) for x, z in arch(hw, zs, zt, n)] + [(s - hw, z0)]
    P = lambda p, d: (o[0] + u[0] * p[0] - nn[0] * d, o[1] + u[1] * p[0] - nn[1] * d, p[1])
    face_poly(g, key, o, u, pts, -depth)
    m = len(pts)
    for i in range(m):
        a, b = pts[i], pts[(i + 1) % m]
        g.poly(side, [P(a, 0), P(b, 0), P(b, depth), P(a, depth)])
    return pts


def pierced(g, key, o, u, s0, s1, z0, z1, niches):
    """Face with arched holes (outlines from niche(), left to right, one row)."""
    x = s0
    for pts in niches:
        a, b = min(p[0] for p in pts), max(p[0] for p in pts)
        lo = min(p[1] for p in pts)
        face_poly(g, key, o, u, [(x, z0), (a, z0), (a, z1), (x, z1)])
        if lo > z0 + 1e-3:
            face_poly(g, key, o, u, [(a, z0), (b, z0), (b, lo), (a, lo)])
        up = pts[1:-1]
        for p, q in zip(up, up[1:]):
            face_poly(g, key, o, u, [q, p, (p[0], z1), (q[0], z1)])
        x = b
    face_poly(g, key, o, u, [(x, z0), (s1, z0), (s1, z1), (x, z1)])


def mur_v2():
    """Outside (-Y) the same stones as v1; inside (+Y) three urn niches in smooth ashlar."""
    g, rng = Geo('cme'), random.Random(281)
    wall_face(g, rng, -1, [[-1.3, 1.5], [-2.2, 0.4]], True)
    wall_face_in(g, rng)
    coping(g, [-2.1, 2.4])
    wall_ends(g)
    return g


def wall_face_in(g, rng, half=False):
    o, u = (0.0, WT), (-1.0, 0.0)
    f = [(-WL, WT + 0.26, -0.6), (WL, WT + 0.26, -0.6), (WL, WT + 0.18, 0.3), (-WL, WT + 0.18, 0.3)]
    t = [f[3], f[2], (WL, WT, 0.42), (-WL, WT, 0.42)]
    for q in (f, t):
        g.poly('k_cokol', q[::-1])
    # the end stones are v1's (both ends alike), smooth ashlar with the niches between them
    for ci in range(2):
        key = W_END[ci][1]
        for a, b, e0, e1 in ((-WL, -3.53, True, False), (3.53, WL, False, True)):
            block(g, key, o, u, -b, -a, W_COURSES[ci] + 0.03, W_COURSES[ci + 1] - 0.03, 0.1, 0.05, 0 if e1 else None, 0 if e0 else None, lite=True)
    face_poly(g, 'fuga', o, u, [(-WL, 0.42), (-3.2, 0.42), (-3.2, 1.97), (-WL, 1.97)])
    face_poly(g, 'fuga', o, u, [(3.2, 0.42), (WL, 0.42), (WL, 1.97), (3.2, 1.97)])
    oo = (0.0, WT + 0.07)
    ns = [niche(g, oo, u, s, 0.62, 0.5, 1.2, 1.7, 0.5, 3) for s in (-2.1, 0.0, 2.1)]
    pierced(g, 'k_mid', oo, u, -3.47, 3.47, 0.42, 1.95, ns)
    for s in (-1, 1):
        q = [(s * 3.47, WT, 0.42), (s * 3.47, WT + 0.07, 0.42), (s * 3.47, WT + 0.07, 1.95), (s * 3.47, WT, 1.95)]
        g.poly('k_mid', q[::-1] if s > 0 else q)
    for x, k in ((-2.1, 'k_light'), (2.1, 'k_dark')):
        prof = [(0.15, 0.62), (0.31, 1.14), (0, 1.5)]
        half_lathe(g, k, (x, WT - 0.17), prof) if half else lathe(g, k, (x, WT - 0.17), prof, 5)
    prof = [(0.15, 0.62), (0.18, 0.95), (0, 1.14)]
    half_lathe(g, 'ogien', (0, WT - 0.15), prof) if half else lathe(g, 'ogien', (0, WT - 0.15), prof, 4)
    light(g, (0, WT + 0.4, 1.1), 0.25)


def naroznik_v2():
    g, rng = Geo('cme'), random.Random(282)
    box(g, 'k_cokol', -1.0, 1.0, -1.0, 1.0, -0.6, 0.4, skip=('-z',))
    pillar(g, rng, -0.85, 0.85, -0.85, 0.85, [0.4, 1.2, 1.95, 2.6])
    lathe(g, 'k_light', (0, 0), [(1.4, 2.6), (1.45, 2.85)], 4, cap0=True)
    lathe(g, 'k_mid', (0, 0), [(0.5, 2.85), (0.35, 3.0), (0.75, 3.4), (0.78, 3.55)], 7)
    posy(g, rng, 'kwiat3', (0, 0), 3.6, 0.72, 4, br=0.24)
    return g


def brama_v2():
    """Stone arch between the piers under a curved shingle saddle, climbing roses on one side."""
    g, rng = Geo('cme'), random.Random(283)
    LIGHTS.clear()
    top = 6.7
    gate_piers(g, rng, top)
    zc = top + 0.25
    hw, zs, zt, n = 3.2, zc, 9.35, 10
    inn = arch(hw, zs, zt, n, 0.72)
    hy = 0.95
    ex = lambda p, d: (p[0] * (1 + d / 4.3), p[1] + d * (0.35 + 0.65 * math.sin(math.pi * max(0.0, min(1.0, (hw - p[0]) / (2 * hw))))))
    r1 = [ex(p, 1.05) for p in inn]
    r2 = [ex(p, 1.75) for p in inn]
    r1[0], r1[-1] = (4.55, zs), (-4.55, zs)
    r2[0], r2[-1] = (4.75, zs + 0.62), (-4.75, zs + 0.62)
    for i in range(n):
        a, b, c, d = inn[i], inn[i + 1], r1[i + 1], r1[i]
        key = 'k_light' if i % 2 else 'k_mid'
        for s in (-1, 1):
            m = lambda p, q, t: (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t)
            q = [m(a, b, 0.02), m(a, b, 0.98), m(d, c, 0.98), m(d, c, 0.02)]
            f = [(x, s * (hy + 0.06), z) for x, z in q]
            face_poly(g, key, (0, s * (hy + 0.06)), (1, 0) if s < 0 else (-1, 0), q if s < 0 else [(-x, z) for x, z in q])
            q2 = [d, c, r2[i + 1], r2[i]]
            face_poly(g, 'k_dark', (0, s * hy), (1, 0) if s < 0 else (-1, 0), q2 if s < 0 else [(-x, z) for x, z in q2])
            face_poly(g, 'fuga', (0, s * hy), (1, 0) if s < 0 else (-1, 0), [a, b, c, d] if s < 0 else [(-x, z) for x, z in (a, b, c, d)])
        g.poly('k_mid', [(a[0], hy + 0.06, a[1]), (b[0], hy + 0.06, b[1]), (b[0], -hy - 0.06, b[1]), (a[0], -hy - 0.06, a[1])][::-1])
    for s in (-1, 1):       # the shoulders' ends
        q = [(s * 4.55, -hy, zs), (s * 4.55, hy, zs), (s * 4.75, hy, zs + 0.62), (s * 4.75, -hy, zs + 0.62)]
        g.poly('k_dark', q if s > 0 else q[::-1])
    # curved saddle of shingles
    path = [Vector((p[0], 0, p[1])) for p in r2]
    path[0], path[-1] = Vector((5.15, 0, zs + 0.42)), Vector((-5.15, 0, zs + 0.42))
    def at(t):
        f = t * n
        i = min(int(f), n - 1)
        return path[i].lerp(path[i + 1], f - i)
    for s in (-1, 1):
        def P(t, r, s=s):
            p = at(t)
            up = 1.45 * r
            return (p.x * (1 + 0.04 * r), s * 1.6 * (1 - r), p.z - 0.12 + up)
        rows = 3
        for r in range(rows):
            off = 0.5 if r % 2 else 0.0
            cuts = [0.0] + [(k + off + rng.uniform(-0.1, 0.1)) / 10 for k in range(1, 10)] + [1.0]
            for t0, t1 in zip(cuts, cuts[1:]):
                a0, a1, b0, b1 = (Vector(P(t, q)) for t, q in ((t0, r / rows - 0.04 * (r > 0)), (t1, r / rows - 0.04 * (r > 0)), (t0, (r + 1) / rows), (t1, (r + 1) / rows)))
                nn = Vector((0, s * 0.67, 0.74)) * 0.13
                q = [a0 + nn, a1 + nn, b1, b0]
                e = [a0, a1, a1 + nn, a0 + nn]
                k = 'gont2' if rng.random() < 0.3 else 'gont'
                g.poly(k, [tuple(v) for v in (q if s > 0 else q[::-1])])
                g.poly('gont', [tuple(v) for v in (e if s > 0 else e[::-1])])
        for i in range(n):
            a, b = P(i / n, 0), P((i + 1) / n, 0)
            q = [a, b, (b[0], 0, b[2]), (a[0], 0, a[2])]
            g.poly('deski', q[::-1] if s > 0 else q)
    for i in range(n):          # ridge
        a, b = P(i / n, 1), P((i + 1) / n, 1)
        for s in (-1, 1):
            q = [(a[0], s * 0.26, a[2] - 0.12), (b[0], s * 0.26, b[2] - 0.12), (b[0], 0, b[2] + 0.2), (a[0], 0, a[2] + 0.2)]
            g.poly('drewno', q if s > 0 else q[::-1])
    for t in (0, 1):
        a, b, c = P(t, 0), P(t, 1), P(t, 0)
        a, b = (a[0] + (0.03 if t == 0 else -0.03), 0, a[2] - 0.02), (b[0] + (0.03 if t == 0 else -0.03), 0, b[2] + 0.2)
        q = [(a[0], -1.74, a[2]), (a[0], 1.74, a[2]), b]
        g.poly('drewno', q if t == 0 else q[::-1])
    for s in (-1, 1):
        lantern(g, (s * 5.82, 0), zc, 1.2)
        grille(g, (s * 3.12, 1.05), math.radians(90 - s * 16), 2.9, 5.0, 5.9)
    creeper(g, rng, (0, -1.15), (1, 0), [(-5.4, 1.4, 0.9, 1.4), (-4.9, 3.3, 0.8, 1.2), (-5.3, 5.0, 0.75, 1.1), (-4.2, 6.3, 0.75, 0.6)], 0.14, leaves=16, flower='kwiat', nf=9)
    creeper(g, rng, (0, -hy), (1, 0), [(-3.5, 8.0, 0.8, 0.6)], 0.12, leaves=5, flower='kwiat', nf=3)
    return g


def kolumbarium_v2():
    """In the crypt's place: an open hall over a wall of urns, a bowl of fire before it, beds of flowers."""
    g, rng = Geo('cme'), random.Random(284)
    LIGHTS.clear()
    HX, YB, YF, ZE = 4.0, 4.2, 0.2, 6.6
    box(g, 'k_cokol', -4.5, 4.5, -0.35, 5.0, -0.6, 0.5, skip=('-z',))
    box(g, 'k_mid', -3.0, 3.0, -1.1, -0.35, -0.6, 0.25, skip=('-z', '+y'))
    # floor flags, staggered
    for r, (y0, y1) in enumerate(((-0.25, 1.0), (1.05, 2.3), (2.35, 3.6))):
        xs = [-3.7, -1.9, 0.2, 1.9, 3.7] if r % 2 else [-3.7, -2.6, -0.8, 1.1, 2.7, 3.7]
        for k, (a, b) in enumerate(zip(xs, xs[1:])):
            g.poly(('k_mid', 'k_light', 'k_dark')[(k + r) % 3], [(a, y0, 0.52), (b - 0.05, y0, 0.52), (b - 0.05, y1, 0.52), (a, y1, 0.52)])
    # back wall (its inner face at y 3.6) with two staggered rows of niches
    yi = 3.6
    o, u = (0.0, yi), (1.0, 0.0)
    rows = ((1.25, 2.55, 3.2, (-2.5, -0.85, 0.85, 2.5)), (3.75, 5.0, 5.65, (-1.68, 0.0, 1.68)))
    bands = ((0.5, 3.45), (3.45, 6.7))
    first = True
    for (z0, zs, zt, xs), (b0, b1) in zip(rows, bands):
        ns = [niche(g, o, u, x, z0, 0.58, zs, zt, 0.75, 4) for x in xs]
        pierced(g, 'k_mid', o, u, -HX + 0.55, HX - 0.55, b0, b1, ns)
        for i, x in enumerate(xs):       # pale frames and sills, urns, lights
            a, b = [(x + 0.58, z0)] + [(x + p, z) for p, z in arch(0.58, zs, zt, 4)] + [(x - 0.58, z0)], [(x + 0.74, z0)] + [(x + p, z) for p, z in arch(0.74, zs, zt + 0.17, 4)] + [(x - 0.74, z0)]
            for k in range(len(a) - 1):
                flat_xz(g, 'k_light', [a[k], a[k + 1], b[k + 1], b[k]], yi - 0.04)
            box(g, 'k_light', x - 0.8, x + 0.8, yi - 0.22, yi + 0.02, z0 - 0.2, z0, skip=('+y',))
            y = yi + 0.36
            if (i + len(xs)) % 3 == 1:
                candle(g, (x - 0.02, y - 0.05), z0, 1.7)
                light(g, (x, yi - 0.5, z0 + 0.8), 0.45)
            else:
                urn(g, (x, y), z0, 1.35, ('k_light', 'k_mid')[i % 2], 6)
                if i % 2 == 0:
                    lathe(g, 'ogien', (x + 0.36, y - 0.28), [(0.1, z0), (0.11, z0 + 0.25), (0, z0 + 0.38)], 4)
    # outer stones: back and both sides, side gables
    ridge, ym = 10.6, 2.2
    slope = (ridge - ZE) / (YB + 0.35 - ym)
    cs = [0.5, 1.6, 2.65, 3.7, 4.75, 5.8, 6.6]
    tone = [[rng.choice(('k_mid', 'k_light', 'k_mid', 'k_dark')) for _ in range(len(cs) - 1)] for _ in range(4)]
    face_poly(g, 'fuga', (HX, YB + 0.2), (-1, 0), [(0, 0.4), (2 * HX, 0.4), (2 * HX, 6.9), (0, 6.9)])
    masonry(g, (HX, YB + 0.2), (-1, 0), cs, rng, lambda a, b: (0, 2 * HX), (tone[1], tone[2]), b=(1.8, 2.7), fid='kolumb tyl', lite=True)
    y0, y1 = 0.6, YB + 0.2
    for s in (-1, 1):
        o2, u2 = ((s * HX, y0), (0, 1)) if s > 0 else ((s * HX, y1), (0, -1))
        W = y1 - y0
        gab = lambda z: (ridge - z) / slope
        cm = (ym - y0) if s > 0 else (y1 - ym)
        face_poly(g, 'fuga', o2, u2, [(0, 0.4), (W, 0.4), (W, 7.0), (cm, ridge - 0.1), (0, 7.0)])
        masonry(g, o2, u2, cs + [7.6, 8.6, 9.6], rng, lambda a, b, cm=cm: (0, W) if b < 6.65 else (max(0, cm - gab(b) + 0.15), min(W, cm + gab(b) - 0.15)),
                ((tone[0], tone[1]) if s > 0 else (tone[2], tone[3])), b=(1.5, 2.4), fid=f'kolumb bok{s}', lite=True)
        # inner face and front end of the side wall
        xi = s * (HX - 0.55)
        q = [(xi, y0, 0.5), (xi, yi, 0.5), (xi, yi, 7.0), (xi, ym, ridge - 0.2), (xi, y0, 7.0)]
        g.poly('k_dark', q if s < 0 else q[::-1])
        face_poly(g, 'fuga', (0, y0), (1, 0), [(xi, 0.5), (s * HX, 0.5), (s * HX, 7.0), (xi, 7.0)])
        for i, (za, zb) in enumerate(zip(cs, cs[1:])):
            t = tone[0][i] if s > 0 else tone[3][i]
            a, b = sorted((xi, s * HX))
            block(g, t, (a, y0), (1, 0), 0.0, b - a, za + 0.03, zb - 0.03, 0.1, 0.05, None if s > 0 else 1, 1 if s > 0 else None)
        # round columns in front, on square bases
        c = (s * 2.05, 0.35)
        box(g, 'k_dark', c[0] - 0.62, c[0] + 0.62, c[1] - 0.62, c[1] + 0.62, 0.5, 0.95, skip=('-z',))
        lathe(g, 'k_light', c, [(0.56, 0.95), (0.56, 1.1), (0.43, 1.25), (0.4, 3.4), (0.36, 5.35), (0.6, 5.75)], 8, cap1=False)
        box(g, 'k_mid', c[0] - 0.66, c[0] + 0.66, c[1] - 0.6, c[1] + 0.6, 5.75, 6.05)
    box(g, 'drewno', -4.45, 4.45, 0.02, 0.68, 6.05, 6.6)
    for x in (-3.3, -1.1, 1.1, 3.3):          # rafter feet on the beam
        box(g, 'drewno2', x - 0.17, x + 0.17, -0.55, 0.6, 6.6, 6.95, skip=('+y',))
    # slate saddle roof along X
    for s in (-1, 1):
        def P(t, r, s=s):
            kick = 0.3 * (1 - r) ** 3
            return (-4.5 + 9.0 * t, ym + s * ((3.05 if s < 0 else 2.75) * (1 - r) + kick * 0.4), ZE - 0.1 + (ridge - ZE + 0.1) * r + kick * 0.6 - 0.15 * math.sin(math.pi * t) * r)
        shingles(g, rng, P, 6, 7, 'dach', 'dach2', lip=0.12, drop=0.1)
        q = [P(0, 0), P(0, 1), P(1, 1), P(1, 0)]
        q = [(x, y, z - 0.28) for x, y, z in q]
        g.poly('deski', q if s < 0 else q[::-1])
        a, b = P(0, 0), P(1, 0)       # eaves board, closes the tiles over the boarding
        q = [(a[0], a[1], a[2] - 0.29), (b[0], b[1], b[2] - 0.29), (b[0], b[1], b[2] + 0.03), (a[0], a[1], a[2] + 0.03)]
        g.poly('drewno', q if s < 0 else q[::-1])
        for t in (0, 1):
            a, b = P(t, 0), P(t, 1)
            x = a[0] + (0.03 if t else -0.03)
            q = [(x, a[1], a[2] - 0.32), (x, a[1], a[2] + 0.14), (x, ym, b[2] + 0.14), (x, ym, b[2] - 0.45)]
            loft(g, 'drewno', [q, [(p[0] + (0.0 if not t else 0.0) + (0.16 if t == 0 else -0.16), p[1], p[2]) for p in q]])
    for k in range(4):
        zf = lambda t: ridge - 0.15 * math.sin(math.pi * t)
        a, b = k / 4, (k + 1) / 4
        for s in (-1, 1):
            q = [(-4.5 + 9 * a, ym + s * 0.42, zf(a) - 0.27), (-4.5 + 9 * b, ym + s * 0.42, zf(b) - 0.27), (-4.5 + 9 * b, ym, zf(b) + 0.22), (-4.5 + 9 * a, ym, zf(a) + 0.22)]
            g.poly('dach', q if s < 0 else q[::-1])
    # fore court: beds of flowers with stone edging, bowl of fire, two benches inside
    for s in (-1, 1):
        a, b = sorted((s * 2.7, s * 4.4))
        box(g, 'k_dark', a, b, -4.7, -1.2, -0.4, 0.5, skip=('-z', '+z'))
        ring = [(a, -4.7), (b, -4.7), (b, -1.2), (a, -1.2)]
        inn = [(a + 0.22, -4.48), (b - 0.22, -4.48), (b - 0.22, -1.42), (a + 0.22, -1.42)]
        for i in range(4):
            j = (i + 1) % 4
            g.poly('k_light', [(*ring[i], 0.5), (*ring[j], 0.5), (*inn[j], 0.5), (*inn[i], 0.5)])
        g.poly('ziemia', [(*p, 0.49) for p in inn])
        for i in range(4):
            y = -4.05 + i * 0.74
            posy(g, rng, ('kwiat', 'kwiat2', 'kwiat3')[i % 3], ((a + b) / 2 + rng.uniform(-0.25, 0.25), y), 0.42, 0.58, 3, br=0.23)
        box(g, 'k_mid', *sorted((s * 3.4, s * 2.75)), 1.3, 3.1, 0.95, 1.15)
        box(g, 'k_dark', *sorted((s * 3.35, s * 2.9)), 1.6, 2.8, 0.5, 0.95, skip=('-z', '+z'))
    lathe(g, 'k_dark', (0, -3.1), [(1.05, -0.4), (1.0, 0.3)], 8)
    lathe(g, 'k_mid', (0, -3.1), [(0.55, 0.3), (0.4, 1.0), (0.5, 1.2)], 8, cap1=False)
    bowl(g, (0, -3.1), 1.15, 2.0, 'k_light', n=7)
    light(g, (0, -3.1, 3.4), 1.0)
    light(g, (0, 1.6, 4.4), 1.2)
    creeper(g, rng, (HX, y0), (0, 1), [(3.0, 1.7, 0.9, 1.1), (3.2, 3.4, 0.7, 1.0)], 0.2, leaves=6, flower='kwiat', nf=5)
    creeper(g, rng, (HX, YB + 0.2), (-1, 0), [(1.5, 1.8, 1.4, 1.2), (1.2, 3.5, 1.0, 1.2)], 0.2, leaves=8)
    return g


def grob_v2_a():
    """Oval stone on a foot, ringed with flowers."""
    g, rng = Geo('cme'), random.Random(21)
    mound(g, rng, 'trawa', (0, -0.45), 0.95, 1.35, 0.3)
    box(g, 'k_dark', -0.75, 0.75, 1.0, 1.7, -0.3, 0.42, skip=('-z',))
    tilt(g, 1.35, 5, -2)
    ov = [(0.74 * math.cos(2 * math.pi * k / 11 - math.pi / 2), 1.42 + 1.08 * math.sin(2 * math.pi * k / 11 - math.pi / 2)) for k in range(11)]
    slab(g, 'k_mid', ov, -0.2, 0.2, 0.07)
    flat_xz(g, 'k_dark', [(x * 0.76, 1.42 + (z - 1.42) * 0.8) for x, z in ov], -0.21)
    for s, z in ((1, 1.15), (-1, 1.5)):       # two carved leaves in a row, no stem
        flat_xz(g, 'k_light', [(-s * 0.08, z - 0.12), (s * 0.24, z + 0.02), (s * 0.34, z + 0.32), (s * 0.02, z + 0.2)], -0.22)
    g.pop()
    # wreath laid on the stone's foot: a ring of greenery with roses
    c = (0, 0.42)
    n = 5
    for k in range(n):
        a = 2 * math.pi * k / n + 0.3
        p = (c[0] + 0.45 * math.cos(a), c[1] + 0.32 * math.sin(a), 0.42 + 0.2 * math.sin(a))
        d = (-0.5 * math.sin(a), 0.36 * math.cos(a), 0.22 * math.cos(a))
        leaf(g, 'mech', p, d, 0.16, 0.12)
        blossom(g, 'kwiat' if k % 2 else 'kwiat2', (p[0], p[1], p[2] + 0.06), 0.15, a0=k)
    posy(g, rng, 'kwiat3', (0.35, -0.85), 0.2, 0.42, 2, br=0.2)
    posy(g, rng, 'kwiat3', (-0.4, -0.55), 0.24, 0.4, 1, br=0.24)
    candle(g, (-0.3, -1.25), 0.12, 1.1)
    return g


def grob_v2_b():
    """Stone tree stump with one cut bough low on its side, a rose growing from it."""
    g, rng = Geo('cme'), random.Random(22)
    mound(g, rng, 'trawa', (0, -0.55), 0.95, 1.25, 0.32)
    c = (0, 1.15)
    n = 9
    fl = [1.35, 0.95, 1.3, 1.0, 1.4, 0.95, 1.25, 1.05, 1.2]
    R = lambda r, z, f=0.0, dz=None: [(c[0] + r * (1 + (fl[k] - 1) * f) * math.cos(2 * math.pi * k / n), c[1] + r * (0.62 if f else 0.95) * (1 + (fl[k] - 1) * f) * math.sin(2 * math.pi * k / n), z + (dz[k] if dz else 0)) for k in range(n)]
    dz = [0.0, 0.1, 0.25, 0.38, 0.42, 0.34, 0.18, 0.05, -0.05]
    loft(g, 'k_mid', [R(0.78, -0.25, 1.0), R(0.6, 0.4, 0.6), R(0.5, 1.2), R(0.47, 2.15, 0, dz)], False, False)
    top = R(0.47, 2.15, 0, dz)
    g.poly('k_light', top)
    spine(g, 'k_mid', [((0.32, 1.05, 1.1), 0.2, 0.2), ((0.78, 0.95, 1.5), 0.17, 0.17)], 5, cap0=False, cap1=False)
    spine(g, 'k_light', [((0.77, 0.952, 1.49), 0.17, 0.17), ((0.785, 0.95, 1.505), 0.17, 0.17)], 5, cap0=False)
    creeper(g, rng, (0, 0.67), (1, 0), [(-0.18, 1.25, 0.24, 0.55)], 0.06, leaves=3, flower='kwiat', nf=3)
    posy(g, rng, 'kwiat', (0.4, 0.1), 0.24, 0.42, 2, br=0.2)
    posy(g, rng, 'kwiat2', (-0.35, -0.75), 0.26, 0.42, 2, br=0.2)
    candle(g, (0.42, -0.65), 0.18, 1.1)
    return g


def grob_v2_c():
    """Boulder with a small arched niche and a light in it, fern leaves round its foot."""
    g, rng = Geo('cme'), random.Random(23)
    mound(g, rng, 'trawa', (0, -0.6), 0.95, 1.2, 0.3)
    boulder(g, rng, 'k_dark', (0, 1.15), [(1.0, -0.3), (1.08, 0.6), (0.96, 1.45), (0.62, 2.1), (0, 2.3)], 10, front=0.66)
    # the niche stands a little proud of the dressed face
    y = 0.62
    a, b = [(0.3, 0.72)] + arch(0.3, 1.1, 1.42, 4) + [(-0.3, 0.72)], [(0.48, 0.58)] + arch(0.48, 1.1, 1.62, 4) + [(-0.48, 0.58)]
    flat_xz(g, 'otwor', a, y - 0.01)
    m = len(a)
    for k in range(m):
        j = (k + 1) % m
        flat_xz(g, 'k_light', [a[k], a[j], b[j], b[k]], y - 0.16)
        for (p, q), f in (((a[k], a[j]), 1), ((b[k], b[j]), -1)):
            q4 = [(p[0], y - 0.16, p[1]), (q[0], y - 0.16, q[1]), (q[0], y + 0.05, q[1]), (p[0], y + 0.05, p[1])]
            g.poly('k_light', q4[::f])
    lathe(g, 'ogien', (0, y - 0.1), [(0.1, 0.72), (0.12, 0.95), (0, 1.12)], 5)
    light(g, (0, y - 0.45, 1.0), 0.15)
    for x, s in ((-0.8, 0.8), (0.85, 0.75)):
        for d in ((-0.3, -0.35), (0.25, -0.4)):
            leaf(g, 'mech', (x, 0.55, 0.0), (d[0] * s, d[1] * s, 0.75 * s), 0.13, 0.1)
    posy(g, rng, 'kwiat3', (0.35, -0.2), 0.26, 0.42, 2, br=0.2)
    posy(g, rng, 'kwiat2', (-0.35, -0.9), 0.25, 0.42, 2, br=0.2)
    return g


def grob_v2_d():
    """Raised bed: a stone kerb full of flowers, a low bowl at its head."""
    g, rng = Geo('cme'), random.Random(24)
    a, b = [(-0.95, -1.75), (0.95, -1.75), (0.95, 0.8), (-0.95, 0.8)], [(-0.72, -1.52), (0.72, -1.52), (0.72, 0.6), (-0.72, 0.6)]
    prism(g, 'k_mid', a, -0.2, 0.42, caps=(False, False))
    for i in range(4):
        j = (i + 1) % 4
        g.poly('k_light', [(*a[i], 0.42), (*a[j], 0.42), (*b[j], 0.42), (*b[i], 0.42)])
    g.poly('ziemia', [(*p, 0.41) for p in b])
    box(g, 'k_dark', -0.85, 0.85, 0.8, 1.75, -0.2, 0.95, skip=('-z',))
    box(g, 'k_light', -0.95, 0.95, 0.72, 1.8, 0.95, 1.1, skip=())
    bowl(g, (0, 1.28), 1.1, 1.05, 'k_mid', n=6)
    for i, (x, y) in enumerate(((-0.33, -1.1), (0.33, -0.7), (-0.33, -0.25), (0.3, 0.2))):
        posy(g, rng, ('kwiat3', 'kwiat2', 'kwiat', 'kwiat3', 'kwiat2')[i], (x, y), 0.4, 0.46, 3 - i // 2, br=0.21)
    return g


def grob_v2_e():
    """Wooden stela overgrown by a climbing rose, a border of field stones."""
    g, rng = Geo('cme'), random.Random(25)
    mound(g, rng, 'trawa', (0, -0.4), 0.8, 1.3, 0.34, 9)
    tilt(g, 1.35, 3, 2.5)
    stela(g, rng, 2.35, 0.5)
    creeper(g, rng, (0, -0.13), (1, 0), [(-0.18, 0.75, 0.32, 0.6), (0.14, 1.45, 0.26, 0.4)], 0.05, leaves=5, flower='kwiat', nf=5)
    g.pop()
    for k in range(3):
        a = math.pi * (1.12 + 0.38 * k)
        boulder(g, rng, 'k_dark' if k % 2 else 'k_mid', (0.8 * math.cos(a), -0.35 + 1.25 * math.sin(a)), [(0.22, -0.1), (0.18, 0.2), (0, 0.27)], 4, squash=0.9)
    posy(g, rng, 'kwiat2', (0.3, 0.1), 0.3, 0.42)
    candle(g, (-0.3, -0.35), 0.28, 1.15)
    return g


# ---------------------------------------------------------------- v3 pieces
def mur_v3():
    """v2's wall (urn niches on +Y) with run-off under the coping on both faces."""
    g, rng = Geo('cme'), random.Random(281)
    wall_face(g, rng, -1, [[-1.3, 1.5], [-0.35]], True, True)
    wall_face_in(g, rng, True)
    coping(g, [-2.1, 2.4])
    wall_ends(g)
    r2 = random.Random(3)
    for a, b, h in ((-3.9, -3.1, 1.2), (-0.7, 0.3, 0.8), (2.3, 3.0, 1.3)):
        damp(g, r2, (0, -WT), (1, 0), a, b, 1.9, h, 0.112, 1)
    for a, b, h in ((-4.5, -3.8, 1.2), (-1.35, -0.75, 1.25), (0.7, 1.4, 0.95), (3.7, 4.3, 0.8)):
        damp(g, r2, (0, WT), (-1, 0), a, b, 1.9, h, 0.112 if abs(a) > 3.5 else 0.082, 1)
    return g


def naroznik_v3():
    """Corner post: the wall's own courses, a stone cap under a slate pyramid, streaks below the cap."""
    g, rng = Geo('cme'), random.Random(182)
    hexa(g, 'k_cokol', [(-1, -1, -0.6), (1, -1, -0.6), (1, 1, -0.6), (-1, 1, -0.6)], [(-0.92, -0.92, 0.42), (0.92, -0.92, 0.42), (0.92, 0.92, 0.42), (-0.92, 0.92, 0.42)], skip=('b',))
    pillar(g, rng, -0.85, 0.85, -0.85, 0.85, [0.42, 1.18, 1.95, 2.72], random.Random(33))
    lathe(g, 'k_light', (0, 0), [(1.3, 2.7), (1.42, 2.9)], 4, cap0=True)
    lathe(g, 'dach', (0, 0), [(1.5, 2.9), (1.5, 3.02), (0, 3.75)], 4, cap0=True)
    return g


def swapped(fn, *args, **swap):
    def make():
        SWAP.clear()
        SWAP.update(swap)
        try:
            return fn(*args)
        finally:
            SWAP.clear()
    return make


PIECES = {
    'v1': [('brama', brama_v1, 1200), ('mur', mur_v1, 250), ('naroznik', naroznik_v1, 250), ('krypta', krypta_v1, 2200), ('grob_a', grob_v1_a, 220), ('grob_b', grob_v1_b, 220),
           ('grob_c', grob_v1_c, 220), ('grob_d', grob_v1_d, 220), ('grob_e', grob_v1_e, 220), ('aniol', aniol_v1, 1500)],
    'v2': [('brama', brama_v2, 1200), ('mur', mur_v2, 250), ('naroznik', naroznik_v2, 250), ('kolumbarium', kolumbarium_v2, 2200), ('grob_a', grob_v2_a, 220), ('grob_b', grob_v2_b, 220),
           ('grob_c', grob_v2_c, 220), ('grob_d', grob_v2_d, 220), ('grob_e', grob_v2_e, 220), ('aniol', aniol_v2, 1500)],
    'v3': [('brama', lambda: brama_v1(True), 1200), ('mur', mur_v3, 250), ('naroznik', naroznik_v3, 250), ('krypta', lambda: krypta_v1(True), 2200),
           ('grob_a', swapped(grob_v1_a, k_light='k_mid', mech='trawa', kwiat2='kwiat'), 220), ('grob_b', grob_v1_b, 220),
           ('grob_c', swapped(grob_v3_c, mech='trawa'), 220), ('grob_d', swapped(grob_v1_d, k_light='k_mid', metal='k_dark', kwiat2='kwiat'), 220),
           ('grob_e', swapped(grob_v1_e, True, deski='gont', kwiat3='kwiat2'), 220), ('aniol', aniol_v1, 1500)],
}


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    kit._matcache.clear()


def seam(objs):
    """The wall's two end sections are the same outline in the same materials (the next piece meets it without a step)."""
    def sec(x):
        return {(o.name.split('.')[0], round(v.co.y, 3), round(v.co.z, 3)) for o in objs for v in o.data.vertices if abs(v.co.x - x) < 1e-4}
    a, b = sec(-WL), sec(WL)
    assert a == b and a, ('wall ends differ', sorted(a ^ b))
    return len(a)


def export(ver):
    lines, bad = [], []
    base = dict(kit.MATS)
    if ver == 'v3':
        kit.MATS.update(STONE3)
    for name, fn, lim in PIECES[ver]:
        reset()
        JOINTS.clear()
        LIGHTS.clear()
        coll = bpy.data.collections.new('c')
        bpy.context.scene.collection.children.link(coll)
        g = fn()
        objs = g.build(coll)
        for o in objs:
            bm = bmesh.new()
            bm.from_mesh(o.data)
            bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0005)
            bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=0.0005)
            bmesh.ops.triangulate(bm, faces=bm.faces)
            bm.to_mesh(o.data)
            bm.free()
            o.select_set(True)
        bpy.context.view_layer.objects.active = objs[0]
        near = [abs(p - q) for (f, c, a) in JOINTS for (f2, c2, b) in JOINTS if f == f2 and c2 == c + 1 for p in a for q in b]
        if near and min(near) < 0.25:
            bad.append(f'{ver}_{name}: joints of two courses only {min(near):.2f} apart')
        extra = f', end sections equal ({seam(objs)} points)' if name == 'mur' else ''
        path = os.path.join(HERE, f'{ver}_{name}.glb')
        bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True, export_yup=True, export_apply=True, export_materials='EXPORT')
        tris = sum(len(o.data.polygons) for o in objs)
        ext = [(min(v.co[i] for o in objs for v in o.data.vertices), max(v.co[i] for o in objs for v in o.data.vertices)) for i in range(3)]
        lines.append(f'{ver}_{name}: {tris} tris (limit {lim}), {len(objs)} meshes, box ' + ' '.join(f'{n} {p:.2f}..{q:.2f}' for n, (p, q) in zip('xyz', ext)) + extra)
        if tris > lim:
            bad.append(f'{ver}_{name}: {tris} > {lim}')
        if ver == 'v3' and name.startswith('grob') and len(objs) > 6:
            bad.append(f'{ver}_{name}: {len(objs)} meshes > 6')
    kit.MATS.clear()
    kit.MATS.update(base)
    print('\n'.join(lines))
    print('BAD', bad)
    return lines


if __name__ == '__main__':
    args = sys.argv[1:]
    if args[0] == 'export':
        out = []
        for v in (args[1:] or ['v1', 'v2', 'v3']):
            out += export(v)
        if len(args) == 1:
            with open(os.path.join(HERE, 'budzet.txt'), 'w') as f:
                f.write('\n'.join(out) + '\n')
    else:
        import scene
        scene.render(sys.modules[__name__], args[1], args[2].split(','), int(args[3]) if len(args) > 3 else 24, int(args[4]) if len(args) > 4 else 100)
