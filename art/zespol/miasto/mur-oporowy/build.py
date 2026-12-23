"""miasto.mur-oporowy (R18): pieces of the terraces' retaining walls, kit slots `retain:*`.

    python3 build.py [v1|v2|v3]   -> <v>_<niski|sredni|wysoki>_<22|9>.glb and budzet_<v>.txt (scene.py renders)

v1  the town wall's coursed ashlar (art miasto/mur): battered piers on the middle and tall wall, a blind arch on the
    long tall one, weep holes with damp stains, ivy from under the coping.
v2  rubble between chains of dressed stone: brick patches, timber lacing beams with the ties' heads, a set-back, and an
    arcade of brick relieving arches along the tall wall.
v3  v1 with ragged stains beside the weep holes, moss along the plinth's joint, fewer holes on the tall wall, a middle
    wall good up to 14 studs, and corner posts `v3_naroznik_<height>.glb`.

Axes: 1 unit = 1 stud, Z up, X along the wall, the seen face looks to -Y, the earth is behind (+Y: no faces but the
coping's lip). z 0 = the piece's lower edge, coping top = H exactly, footing down to -1.5. Body y -1.25..1.25.

Joints: neighbours run 1.2 studs into each other, so at both ends of every model of one height the stones run out
without a joint, with one tone and one relief per course (END_*), and nothing else comes near them. The ends are closed
with dressed stone, seen at corners. Meshes `opo_<material>__<Roblox>`, at most 8 a model.
"""
import bpy, bmesh, math, os, random, sys
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'mur'))
import kit                 # noqa: E402

# the stone of miasto/mur v2 (owner 100)
kit.MATS.update({
    'k_dark': ('5E5C59', 'Slate', 0.95), 'k_mid': ('817E79', 'Slate', 0.93), 'k_light': ('8E8B85', 'Slate', 0.92),
    'zacieki': ('6C6964', 'Slate', 0.97), 'otwor': ('0B0B0B', 'Slate', 1.0), 'k_lata': ('6F665A', 'Slate', 0.95),
    'mech2': ('466238', 'Grass', 1.0), 'mech_c': ('36522E', 'Grass', 1.0), 'zaciek_c': ('625E58', 'Slate', 0.97), 'cegla': ('62443A', 'Brick', 0.95),
})
YF = YB = 1.25            # the face is at y = -YF, the back (in the earth) at YB
HS = {'niski': 8.0, 'sredni': 12.0, 'wysoki': 18.0}
LIMIT = {('niski', 22): 450, ('sredni', 22): 650, ('wysoki', 22): 900, ('niski', 9): 225, ('sredni', 9): 325, ('wysoki', 9): 450}
POST = {'niski': 120, 'sredni': 160, 'wysoki': 220}      # the corner posts' triangles (v3)
END_OFF = 0.16
PER = 20.9                 # distance between the middles of neighbouring long pieces, in model studs
GAP = 0.1


# ---------------------------------------------------------------- 2D polygons (x, z)
def area(p):
    return sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(p, p[1:] + p[:1])) / 2


def half(p, a, b, inside=True, inset=0.0):
    """Convex p cut by the line a -> b: the part left of it (inside) or right of it, `inset` off the line."""
    dx, dz = b[0] - a[0], b[1] - a[1]
    l = math.hypot(dx, dz)
    if l < 1e-9:
        return p
    s = 1 if inside else -1
    f = lambda q: s * (dx * (q[1] - a[1]) - dz * (q[0] - a[0])) / l - inset
    out = []
    for q, r in zip(p, p[1:] + p[:1]):
        u, v = f(q), f(r)
        if u >= 0:
            out.append(q)
        if (u >= 0) != (v >= 0):
            t = u / (u - v)
            out.append((q[0] + (r[0] - q[0]) * t, q[1] + (r[1] - q[1]) * t))
    return clean(out)


def clean(p, d=1e-4):
    out = []
    for q in p:
        if not out or math.dist(q, out[-1]) > d:
            out.append(q)
    if len(out) > 1 and math.dist(out[0], out[-1]) <= d:
        out.pop()
    return out if len(out) >= 3 and abs(area(out)) > 1e-4 else []


def minus(p, hole, inset=0.0):
    """Convex p minus the convex CCW hole: convex pieces."""
    out = []
    rest = p
    for a, b in zip(hole, hole[1:] + hole[:1]):
        if not rest:
            break
        q = half(rest, a, b, False, inset)
        if q and abs(area(q)) > 0.015:
            out.append(q)
        rest = half(rest, a, b, True, -inset)
    return out if rest else [p]


def rect(x0, x1, z0, z1):
    return [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]


# ---------------------------------------------------------------- the piece
class Wall:
    def __init__(self, size, L, seed, alias):
        self.H, self.L, self.X = HS[size], L, L / 2.0
        self.g = kit.Geo('opo')
        self.rng = random.Random(seed)
        self.alias = alias
        self.stones = []           # (outline, plane) of the face stones, for the stains
        self.wet = []              # (x0, x1, z0, z1) of the weep holes and their stains: flat, pale stones there

    def poly(self, key, pts):
        self.g.poly(self.alias.get(key, key), pts)

    def face(self, key, pts, off, tilt=(0.0, 0.0), c=None):
        """Outline (x, z) on the face, `off` in front of it, tilted about its middle."""
        if len(pts) < 3:
            return None
        if area(pts) < 0:
            pts = pts[::-1]
        c = c or (sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts))
        d = lambda p: off + tilt[0] * (p[0] - c[0]) + tilt[1] * (p[1] - c[1])
        self.poly(key, [(x, -YF - d((x, z)), z) for x, z in pts])
        return d

    def tone(self, z, dark=0.27, light=0.76):
        r = self.rng.random() - 0.3 * max(0.0, 0.4 - z / self.H)
        return 'k_dark' if r < dark else 'k_light' if r > light else 'k_mid'

    def stone(self, key, pts, base, proud=False, stain=True):
        """A face stone: a slightly tilted plate over the mortar; a proud one also shows its bevelled edges."""
        r = self.rng
        w = max(p[0] for p in pts) - min(p[0] for p in pts)
        if stain and any(min(p[0] for p in pts) < x1 and max(p[0] for p in pts) > x0 and min(p[1] for p in pts) < z1 and max(p[1] for p in pts) > z0 for x0, x1, z0, z1 in self.wet):
            proud, key, wet = False, 'k_mid' if key == 'k_dark' else key, True
        else:
            wet = False
        tilt = (0.0, 0.0) if wet else (r.uniform(-0.05, 0.05) / max(w, 1), r.uniform(-0.035, 0.045))
        if not proud:
            d = self.face(key, pts, base + (0.09 if wet else r.uniform(0.07, 0.13)), tilt)
        else:
            c = (sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts))
            top = [(p[0] + math.copysign(min(0.13, abs(c[0] - p[0]) * 0.5), c[0] - p[0]),
                    p[1] + math.copysign(min(0.11, abs(c[1] - p[1]) * 0.5), c[1] - p[1])) for p in pts]
            d = self.face(key, top, base + r.uniform(0.2, 0.27), tilt, c)
            for a, b, a2, b2 in zip(pts, pts[1:] + pts[:1], top, top[1:] + top[:1]):
                self.poly(key, [(a[0], -YF - base - 0.02, a[1]), (b[0], -YF - base - 0.02, b[1]), (b2[0], -YF - d(b2), b2[1]), (a2[0], -YF - d(a2), a2[1])])
            pts = top
        if stain and key not in ('k_dark', 'cegla'):
            self.stones.append((pts if area(pts) > 0 else pts[::-1], d))

    def rough(self, x0, x1, z0, z1, j=0.05, chip=0.25):
        """A hewn block's outline: uneven corners, now and then one knocked off."""
        r = self.rng
        q = lambda: r.uniform(0, j)
        p = [(x0 + q(), z0 + q()), (x1 - q(), z0 + q()), (x1 - q(), z1 - q()), (x0 + q(), z1 - q())]
        if r.random() < chip:
            i = r.randrange(4)
            a, b, c = p[i - 1], p[i], p[(i + 1) % 4]
            cut = lambda o, l: (b[0] + (o[0] - b[0]) * min(0.4, l / math.dist(o, b)), b[1] + (o[1] - b[1]) * min(0.4, l / math.dist(o, b)))
            p[i:i + 1] = [cut(a, r.uniform(0.2, 0.4)), cut(c, r.uniform(0.2, 0.4))]
        return p

    # ---- body
    def body(self, tiers, holes=()):
        """tiers: (z0, z1, depth) of the face from the footing up, a weathered slope over every step back. Mortar core
        (whole, but for the arches' `holes` (outline, recess)), closed ends."""
        X = self.X
        prof = []
        for i, (z0, z1, d) in enumerate(tiers):
            quads = [rect(-X + 0.06, X - 0.06, z0, z1)]
            for hole, _ in holes:
                quads = [q for p in quads for q in minus(p, hole)]
            for q in quads:
                self.face('fuga', q, d)
            prof += [(-YF - d, z0), (-YF - d, z1)]
        prof += [(YB, tiers[-1][1]), (YB, tiers[0][0])]
        for s in (-1, 1):
            q = [(s * (X - 0.06), y, z) for y, z in prof]
            self.poly('fuga', q if s < 0 else q[::-1])
        for hole, rec in holes:
            self.face('fuga', hole, -rec)
            for a, b in zip(hole, hole[1:] + hole[:1]):
                f = -YF - (0.0 if a[1] == b[1] else 0.21)
                q = [(a[0], f, a[1]), (a[0], -YF + rec, a[1]), (b[0], -YF + rec, b[1]), (b[0], f, b[1])]
                self.poly('k_dark', q[::-1])

    def end(self, key, z0, z1, d, w0, w1):
        """The course's two end stones (widths w0 left, w1 right), with their side on the wall's end."""
        X, y = self.X, -YF - d - END_OFF
        z0, z1 = z0 + GAP / 2, z1 - GAP / 2
        for s, w in ((-1, w0), (1, w1)):
            a, b = sorted((s * X, s * (X - w + GAP / 2)))
            p = rect(a, b, z0, z1)
            self.face(key, p, d + END_OFF)
            if key != 'k_dark':
                self.stones.append((p, lambda q, o=d + END_OFF: o))
            q = [(s * X, y, z0), (s * X, YB, z0), (s * X, YB, z1), (s * X, y, z1)]
            self.poly(key, q if s > 0 else q[::-1])

    def ledge(self, z, d0, d1, h, key='k_dark', n=1):
        """Weathered slope from depth d0 at z up to d1 at z + h, whole along the wall."""
        X = self.X
        self.poly(key, [(-X, -YF - d0, z), (X, -YF - d0, z), (X, -YF - d1, z + h), (-X, -YF - d1, z + h)])
        for s in (-1, 1):
            q = [(s * X, -YF - d0, z), (s * X, -YF - d1, z), (s * X, -YF - d1, z + h)]
            self.poly(key, q if s > 0 else q[::-1])

    def footing(self, d=0.62, n=5, pf=0.4):
        """Rough footing under z 0 (seen only where the ground falls away)."""
        X = self.X
        self.face('fuga', rect(-X, X, -1.5, -0.1), d)
        self.poly('fuga', [(-X, -YF - d, -0.1), (X, -YF - d, -0.1), (X, -YF - 0.3, 0.2), (-X, -YF - 0.3, 0.2)])
        xs = [-X + 1.6 + (2 * X - 3.2) * i / n for i in range(n + 1)]
        for a, b in zip(xs, xs[1:]):
            self.stone('k_dark', self.rough(a + 0.05, b - 0.05, -1.4, -0.2, 0.2, 0), d - 0.02, stain=False)
        for s in (-1, 1):
            q = [(s * X, -YF - d, -1.5), (s * X, YB, -1.5), (s * X, YB, 0.0), (s * X, -YF - pf, 0.0), (s * X, -YF - pf, -0.1 + 0.3 * (d - pf) / (d - 0.3)), (s * X, -YF - d, -0.1)]
            self.poly('fuga', q if s > 0 else q[::-1])

    def plinth(self, z0, z1, d, n, tones=('k_dark', 'k_dark', 'zacieki')):
        """Dark plinth of big blocks, each with its sloped top."""
        X, r = self.X, self.rng
        xs = [-X] + [-X + 2 * X * (i + (r.uniform(-0.18, 0.18))) / n for i in range(1, n)] + [X]
        for i, (a, b) in enumerate(zip(xs, xs[1:])):
            e0, e1 = 0 if i == 0 else GAP / 2, 0 if i == n - 1 else GAP / 2
            key = 'k_dark' if i in (0, n - 1) else r.choice(tones)
            o = d + (0.1 if i in (0, n - 1) else r.uniform(0.05, 0.15))
            a, b = a + e0, b - e1
            self.face(key, rect(a, b, z0, z1), o)
            self.poly(key, [(a, -YF - o, z1), (b, -YF - o, z1), (b, -YF, z1 + 0.42), (a, -YF, z1 + 0.42)])
        for s in (-1, 1):
            q = [(s * X, -YF - d - 0.1, z0), (s * X, YB, z0), (s * X, YB, z1 + 0.42), (s * X, -YF, z1 + 0.42), (s * X, -YF - d - 0.1, z1)]
            self.poly('k_dark', q if s > 0 else q[::-1])

    def coping(self, n, d=0.0):
        """Coping slabs: top at H, a lip of 0.3, a hollow under it back to the face."""
        X, H, r = self.X, self.H, self.rng
        z0, y0 = H - 0.5, -YF - 0.32
        yb = 1.55
        self.poly('fuga', [(-X, y0 + 0.035, H - 0.09), (X, y0 + 0.035, H - 0.09), (X, yb, H - 0.09), (-X, yb, H - 0.09)])
        self.poly('fuga', [(-X, y0 + 0.035, z0 - 0.1), (X, y0 + 0.035, z0 - 0.1), (X, y0 + 0.035, H - 0.09), (-X, y0 + 0.035, H - 0.09)])
        self.poly('k_dark', [(-X, -YF, H - 1.0), (X, -YF, H - 1.0), (X, y0 + 0.035, z0), (-X, y0 + 0.035, z0)])
        self.poly('k_dark', [(X, yb, z0), (-X, yb, z0), (-X, yb, H), (X, yb, H)])
        xs = [-X] + [-X + 2 * X * (i + r.uniform(-0.16, 0.16)) / n for i in range(1, n)] + [X]
        for i, (a, b) in enumerate(zip(xs, xs[1:])):
            end = i in (0, n - 1)
            key = 'k_mid' if end else r.choice(('k_mid', 'k_light', 'k_light', 'k_dark') if 'k_light' not in self.alias else ('k_mid', 'k_mid', 'k_dark'))
            y = y0 - (0.03 if end else r.uniform(0.0, 0.07))
            a, b = a + (0 if i == 0 else 0.05), b - (0 if i == n - 1 else 0.05)
            f0, f1 = (0, 0) if end else (r.uniform(-0.05, 0.05), r.uniform(-0.05, 0.05))
            self.poly(key, [(a, y, z0 + f0), (b, y, z0 + f1), (b, y + 0.05, H - 0.07), (a, y + 0.05, H - 0.07)])
            self.poly(key, [(a, y + 0.05, H - 0.07), (b, y + 0.05, H - 0.07), (b, y + 0.2, H), (a, y + 0.2, H)])
            self.poly(key, [(a, y + 0.2, H), (b, y + 0.2, H), (b, yb, H), (a, yb, H)])
            self.poly('k_dark', [(a, -YF - 0.05, z0 - 0.12), (b, -YF - 0.05, z0 - 0.12), (b, y, z0 + f1), (a, y, z0 + f0)])
        for s in (-1, 1):
            q = [(s * X, -YF, H - 1.0), (s * X, yb, H - 1.0), (s * X, yb, H), (s * X, y0 + 0.17, H), (s * X, y0 + 0.02, H - 0.07), (s * X, y0 - 0.03, z0)]
            self.poly('k_mid', q if s > 0 else q[::-1])

    # ---- weathering
    def on_stone(self, pts, key='zacieki', lift=0.022, least=0.05):
        if area(pts) < 0:
            pts = pts[::-1]
        for st, d in self.stones:
            q = pts
            for a, b in zip(st, st[1:] + st[:1]):
                q = half(q, a, b) if q else q
            if q and area(q) > least:
                self.poly(key, [(x, -YF - d((x, z)) - lift, z) for x, z in q])

    def stain(self, x, z, length, w=0.8):
        r = self.rng
        j = lambda a: a + r.uniform(-0.06, 0.06)
        m = r.choice((-1, 1))
        pts = [(-0.42, 0), (0.42, 0), (j(0.47), -j(0.5)), (j(0.3), -j(0.84)), (0.02, -1.0), (j(-0.3), -j(0.8)), (j(-0.47), -j(0.42))]
        self.on_stone([(x + m * a * w, z + b * length) for a, b in pts])

    def weep(self, x, z, d=0.0, w=0.32, h=0.62, run=2.2):
        """Weep hole: a dark slot over a worn spout stone, damp under it."""
        self.face('otwor', rect(x - w, x + w, z, z + h), d + 0.13)
        y0, y1, a = -YF - d, -YF - d - 0.5, w + 0.03
        k = 'k_dark'
        z0, zt = z - 0.34, z + 0.02
        self.poly(k, [(x - a, y1, z0 + 0.1), (x + a, y1, z0 + 0.1), (x + a, y1 + 0.04, zt - 0.08), (x - a, y1 + 0.04, zt - 0.08)])
        self.poly(k, [(x - a, y1 + 0.04, zt - 0.08), (x + a, y1 + 0.04, zt - 0.08), (x + a, y0, zt), (x - a, y0, zt)])
        for s in (-1, 1):
            q = [(x + s * a, y1, z0 + 0.1), (x + s * a, y0, z0 - 0.1), (x + s * a, y0, zt), (x + s * a, y1 + 0.04, zt - 0.08)]
            self.poly(k, q if s > 0 else q[::-1])
        self.poly(k, [(x + a, y1, z0 + 0.1), (x - a, y1, z0 + 0.1), (x - a, y0, z0 - 0.1), (x + a, y0, z0 - 0.1)])
        self.stain(x + 0.05, z0 - 0.02, run, 0.85)

    def moss(self, x, z, w, h, off, key='mech', n=7):
        r = self.rng
        pts = [(x + math.cos(2 * math.pi * i / n) * w * r.uniform(0.7, 1.0), z + max(-0.03, math.sin(2 * math.pi * i / n)) * h * r.uniform(0.5, 1.0)) for i in range(n)]
        self.face(key, clean(pts), off)

    def moss_ledge(self, x, w, z, d0, d1, h, key='mech'):
        """Moss lying on a sloped ledge and hanging a little over its edge."""
        r, y0, y1 = self.rng, -YF - d0 - 0.03, -YF - d1 - 0.03
        a, b = x - w, x + w
        m = x + r.uniform(-0.3, 0.3) * w
        self.poly(key, [(a, y0, z + 0.03), (b - 0.1, y0, z + 0.03), (b, (y0 + y1) / 2, z + h * 0.5), (m + w * 0.4, y1, z + h + 0.02), (m - w * 0.5, y1, z + h + 0.02)])
        self.poly(key, [(a, y0, z + 0.03), (a + w * 0.45, y0 - 0.02, z - r.uniform(0.2, 0.45)), (m, y0 - 0.02, z - 0.1), (m + w * 0.3, y0 - 0.02, z - r.uniform(0.25, 0.5)), (b - 0.1, y0, z + 0.03)])

    def ivy(self, x, tongues, leaves, d=0.0, size=0.36, w=0.5, lean=()):
        """Ivy from the coping's top edge: ragged hanging tongues (dx, length), loose turned leaves standing off them."""
        r, H = self.rng, self.H
        lip = -YF - 0.42
        runs = []
        for i, (dx, ln) in enumerate(tongues):
            cx, ww = x + dx, w * r.uniform(0.85, 1.2)
            z0, z1, z2 = H - 0.03, H - 0.6, H - ln
            za, zb = z1 + (z2 - z1) * r.uniform(0.25, 0.4), z1 + (z2 - z1) * r.uniform(0.6, 0.75)
            sa, sb, sc = (r.uniform(-0.4, 0.4) for _ in range(3))
            if lean:                          # lean: how far each tongue drifts aside on its way down
                sa, sb, sc = 0.4 * sa + 0.3 * lean[i], 0.4 * sb + 0.65 * lean[i], 0.4 * sc + lean[i]
            k = 'mech' if i % 2 else 'mech2'
            y0, y1, y2 = lip - 0.02 * i, -YF - d - 0.26 - 0.025 * i, -YF - d - 0.22 - 0.025 * i
            self.poly(k, [(cx - ww, y0, z1), (cx + ww, y0, z1), (cx + ww * 0.8, y0, z0), (cx - ww * 0.85, y0, z0)])
            self.poly(k, [(cx - ww * 0.55 + sa, y1, za), (cx + ww * 0.75 + sa, y1, za - 0.25), (cx + ww, y0, z1), (cx - ww, y0, z1)])
            self.poly(k, [(cx + sc, y2, z2), (cx + ww * 0.5 + sb, y2, zb), (cx + ww * 0.75 + sa, y1, za - 0.25), (cx - ww * 0.55 + sa, y1, za), (cx - ww * 0.55 + sb, y2, zb + 0.2)])
            runs.append((((z0, 0), (z1, 0), (za, sa), (zb, sb), (z2, sc)), cx, ww, y2, i))
        n = sum(t[0][0][0] - t[0][-1][0] + 1 for t in runs)
        for pts, cx, ww, yb, i in runs:
            z0, z2 = pts[0][0], pts[-1][0]
            k = max(2, round(leaves * (z0 - z2 + 1) / n))
            for q in range(k):
                t = (q + r.uniform(0.2, 0.8)) / k
                z = z0 - 0.3 - (z0 - z2 - 0.25) * t
                for (za, sa), (zb, sb) in zip(pts, pts[1:]):
                    if zb <= z:
                        break
                px = cx + sb + (sa - sb) * (z - zb) / (za - zb) + (1 if q % 2 else -1) * ww * (1 - 0.45 * t) * r.uniform(0.35, 1.25)
                s = size * r.uniform(0.65, 1.3)
                y = (lip if z > H - 0.75 else yb) - 0.09
                an = r.uniform(-0.8, 0.8)
                ca, sn = math.cos(an) * s, math.sin(an) * s
                e = lambda u, v: (px + u * ca - v * sn, min(z + u * sn + v * ca, H - 0.02))
                p = [e(0, -1.15), e(0.85, 0.05), e(0, 0.6), e(-0.85, 0.05)]
                ys = [y - r.uniform(0.08, 0.24), y - 0.02, y + 0.05, y - r.uniform(0.0, 0.12)]
                self.poly('mech2' if r.random() < 0.45 else 'mech', [(a, yy, b) for (a, b), yy in zip(p, ys)])


class Wall3(Wall):
    """v3's weathering."""
    def stain(self, x, z, length, w=0.8, m=1):
        """A damp patch running out in blunt tongues of unlike lengths, none on its axis. m mirrors it."""
        r = self.rng
        j = lambda a: a + r.uniform(-0.035, 0.035)
        l0, l1, l2 = j(-0.68), j(-1.0), j(-0.52)
        c = [(-0.5, j(-0.13)), (-0.27, -0.3), (j(-0.13), -0.36), (0.03, -0.43), (0.2, j(-0.37)), (0.5, j(-0.24))]      # the tongues grow out of these: nothing overlaps
        for p in ([(-0.36, 0), (0.33, 0), *c[::-1]],
                  [c[0], c[1], (-0.33, l0), (-0.45, l0 + 0.07)],
                  [c[2], c[3], (-0.02, l2), (-0.1, l2 + 0.03)],
                  [c[4], c[5], (0.44, l1 + 0.12), (0.36, l1), (0.23, l1 + 0.05)]):
            self.on_stone([(x + m * a * w, z + b * length) for a, b in p], least=0.02)

    def weep(self, x, z, d=0.0, w=0.34, h=0.56, run=2.2, m=1):
        """The spout is narrower than the hole and the damp runs beside its axis: no cross, no sword."""
        self.face('otwor', rect(x - w, x + w, z, z + h), d + 0.13)
        y0, y1, a = -YF - d, -YF - d - 0.42, w - 0.05
        z0, zt = z - 0.26, z + 0.03
        self.poly('k_dark', [(x - a, y1, z0 + 0.06), (x + a, y1, z0 + 0.06), (x + a, y0, zt), (x - a, y0, zt)])
        for s in (-1, 1):
            q = [(x + s * a, y1, z0 + 0.06), (x + s * a, y0, z0 - 0.1), (x + s * a, y0, zt)]
            self.poly('k_dark', q if s > 0 else q[::-1])
        self.poly('k_dark', [(x + a, y1, z0 + 0.06), (x - a, y1, z0 + 0.06), (x - a, y0, z0 - 0.1), (x + a, y0, z0 - 0.1)])
        if run:
            self.stain(x + 0.3 * m, z0 + 0.1, run, 0.85, m)

    def moss(self, x, z, w, h, off, key='mech2', n=0):
        """A low cushion along a sill."""
        r = self.rng
        self.face(key, [(x - w, z), (x + w, z), (x + w * 0.55, z + h * r.uniform(0.3, 0.5)), (x + w * 0.1, z + h * r.uniform(0.2, 0.3)), (x - w * 0.5, z + h)], off)

    def moss_ledge(self, x, w, z, d0, d1, h, key='mech2'):
        """Moss in the joint over the plinth: a long low strip, its lower edge ragged, one drip over the lip."""
        r, m = self.rng, self.rng.choice((-1, 1))
        on = lambda u, t: (x + m * u * w, -YF - (d0 + (d1 - d0) * t) - 0.03, z + 0.03 + h * t)
        lo = [(-1, 0.8), (-0.76, 0.4), (-0.5, 0.52), (-0.34, 0), (-0.1, 0), (0.06, 0.5), (0.36, 0.25), (0.58, 0.58), (0.83, 0.3), (1, 0.85)]
        lo = [(u + (r.uniform(-0.05, 0.05) if abs(u) < 1 else 0), t * r.uniform(0.8, 1.15) if t else 0) for u, t in lo]
        p = [on(u, min(t, 0.95)) for u, t in lo] + [on(1, 1), on(-1, 1)]
        self.poly(key, p[::m])
        a, b = p[3], p[4]
        q = [a, (a[0] * 0.65 + b[0] * 0.35, a[1] + 0.01, a[2] - r.uniform(0.2, 0.36)), b]
        self.poly(key, q[::m])


# ---------------------------------------------------------------- v1: coursed ashlar
V1 = {      # courses from the plinth's ledge to the coping; the ends' tones; blocks between the ends (long, short)
    'niski': dict(cs=[1.45, 2.95, 4.35, 5.75, 7.1], keys=['k_dark', 'k_mid', 'k_mid', 'k_light'], n=(7, 2), plinth=(6, 3), cop=(7, 3)),
    'sredni': dict(cs=[1.6, 3.35, 5.0, 6.55, 8.15, 9.65, 11.1], keys=['k_dark', 'k_mid', 'k_mid', 'k_light', 'k_mid', 'k_mid'], n=(7, 2), plinth=(6, 3), cop=(7, 3)),
    'wysoki': dict(cs=[1.9, 3.9, 5.75, 7.6, 9.4, 11.2, 13.4, 15.3, 17.1], keys=['k_dark', 'k_mid', 'k_mid', 'k_light', 'k_mid', 'k_mid', 'k_light', 'k_mid'], n=(7, 2), plinth=(6, 3), cop=(7, 3)),
}
CORD = (11.2, 11.75)       # the tall wall's string course


def ashlar(w, cs, keys, n, proud, holes=(), skip=(), belts=()):
    """Coursed stones. holes: convex outlines kept free (an arch); skip: (x0, x1, z top) hidden behind a pier."""
    r = w.rng
    prev = []
    for ci, (za, zb) in enumerate(zip(cs, cs[1:])):
        if ci in belts:
            za = CORD[1]
        w0, w1 = ((2.35, 1.75), (1.75, 2.35))[ci % 2]
        w.end(keys[ci], za, zb, 0.0, w0, w1)
        a, b = -w.X + w0, w.X - w1
        m = n
        for _ in range(60):
            m = n + r.choice((-1, 0, 0, 1)) if n > 3 else n
            ws = [r.uniform(0.75, 1.35) for _ in range(m)]
            t = (b - a) / sum(ws)
            xs = [a]
            for q in ws:
                xs.append(xs[-1] + q * t)
            if all(abs(x - p) > 0.42 for x in xs for p in prev):
                break
        prev = xs
        last = None
        for x0, x1 in zip(xs, xs[1:]):
            if any(s0 - 0.05 <= x0 and x1 <= s1 + 0.05 and zb <= zt for s0, s1, zt in skip):
                continue
            for s0, s1, zt in skip:          # what the pier hides is not built
                if zb <= zt:
                    if x0 < s0 < x1:
                        x1 = s0 + 0.12
                    elif x0 < s1 < x1:
                        x0 = s1 - 0.12
            key = w.tone(za)
            if key == last:
                key = w.tone(za)
            last = key
            pts = w.rough(x0 + GAP / 2, x1 - GAP / 2, za + GAP / 2, zb - GAP / 2)
            pieces = [pts]
            for h in holes:
                pieces = [q for p in pieces for q in minus(p, h)]
            if len(pieces) == 1 and pieces[0] is pts:
                w.stone(key, pts, 0.0, proud=r.random() < proud)
            else:                            # one stone in convex pieces: one plane
                for q in pieces:
                    w.face(key, q, 0.1)
                    if key != 'k_dark':
                        w.stones.append((q if area(q) > 0 else q[::-1], lambda p: 0.1))


def pier(w, xc, cs, top, hw=1.15, d0=1.12, d1=0.72):
    """Battered pier: its stones course with the wall, a weathered stone slope dying into the face at `top`."""
    r = w.rng
    zs = [-1.5, 0.05] + [z for z in cs if z < top - 1.4]
    sh = zs[-1]
    y = lambda z: -YF - d0 + (d0 - d1) * (max(z, 0) / sh)
    m = 0.07
    w.poly('fuga', [(xc - hw + m, y(0) + m, -1.5), (xc + hw - m, y(0) + m, -1.5), (xc + hw - m, y(sh) + m, sh), (xc - hw + m, y(sh) + m, sh)])
    for s in (-1, 1):
        q = [(xc + s * (hw - m), y(0) + m, -1.5), (xc + s * (hw - m), -YF, -1.5), (xc + s * (hw - m), -YF, sh), (xc + s * (hw - m), y(sh) + m, sh)]
        w.poly('fuga', q if s > 0 else q[::-1])
    for i, (za, zb) in enumerate(zip(zs, zs[1:])):
        a, b = za + GAP / 2, zb - GAP / 2
        keys = [r.choice(('k_dark', 'k_mid', 'k_mid', 'k_light')) if i > 1 else 'k_dark' for _ in range(2)]
        cut = None if i % 2 else xc + r.choice((-1, 1)) * hw * r.uniform(0.1, 0.35)
        if i == 0:
            cut = None
        if cut is None:
            keys[1] = keys[0]
            w.poly(keys[0], [(xc - hw, y(a), a), (xc + hw, y(a), a), (xc + hw, y(b), b), (xc - hw, y(b), b)])
        else:
            for x0, x1, k in ((xc - hw, cut - GAP / 2, keys[0]), (cut + GAP / 2, xc + hw, keys[1])):
                w.poly(k, [(x0, y(a), a), (x1, y(a), a), (x1, y(b), b), (x0, y(b), b)])
        for s, k in ((-1, keys[0]), (1, keys[1])):
            q = [(xc + s * hw, y(a), a), (xc + s * hw, -YF, a), (xc + s * hw, -YF, b), (xc + s * hw, y(b), b)]
            w.poly(k, q if s > 0 else q[::-1])
    e, yo, zl = hw + 0.12, y(sh) - 0.13, sh + 0.28
    # cap: a slab lip and the slope
    w.poly('k_light', [(xc - e, yo, sh), (xc + e, yo, sh), (xc + e, yo, zl), (xc - e, yo, zl)])
    zm, ym = (zl + top) / 2, (yo - YF) / 2 - 0.02
    w.poly('k_light', [(xc - e, yo, zl), (xc + e, yo, zl), (xc + e, ym, zm), (xc - e, ym, zm)])
    w.poly('k_mid', [(xc - e, ym - 0.05, zm - 0.02), (xc + e, ym - 0.05, zm - 0.02), (xc + e, -YF - 0.05, top), (xc - e, -YF - 0.05, top)])
    w.poly('k_dark', [(xc + e, yo, sh), (xc - e, yo, sh), (xc - e, -YF, sh), (xc + e, -YF, sh)])
    for s in (-1, 1):
        q = [(xc + s * e, yo, sh), (xc + s * e, -YF, sh), (xc + s * e, -YF, top), (xc + s * e, yo, zl)]
        w.poly('k_mid', q if s > 0 else q[::-1])


def arch_line(xc, z0, zs, r, n, rise=1.0):
    """Arch outline CCW: foot at z0, springing at zs, n segments."""
    return [(xc - r, z0), (xc + r, z0)] + [(xc + r * math.cos(math.pi * k / n), zs + r * rise * math.sin(math.pi * k / n)) for k in range(n + 1)]


def voussoirs(w, xc, foot, zs, ri, ro, n, keys, off, rise=1.0, jamb=None, m=0.045):
    pt = lambda rr, k: (xc + rr * math.cos(math.pi * k / n), zs + (rr * rise + (rr - ri) * (1 - rise)) * math.sin(math.pi * k / n))
    for k in range(n):
        key = keys[k % len(keys)]
        q = [pt(ri, k + m), pt(ro, k + m), pt(ro, k + 1 - m), pt(ri, k + 1 - m)]
        w.face(key, q, off + (0.05 if k == n // 2 else w.rng.uniform(-0.015, 0.015)))
    ks = list(range(0, n, 2)) + [n]              # mortar behind the ring's joints: no light through them
    for a, b in zip(ks, ks[1:]):
        w.face('fuga', [pt(ri + 0.1, a), pt(ro - 0.05, a), pt(ro - 0.05, b), pt(ri + 0.1, b)], off - 0.08)
    for s in (-1, 1):
        x0, x1 = sorted((xc + s * ri, xc + s * (ro - 0.05)))
        w.face('fuga', rect(x0, x1, foot, zs), off - 0.05)
    if jamb:
        for s in (-1, 1):
            zz = jamb
            for i, (a, b) in enumerate(zip(zz, zz[1:])):
                ww = ro - ri + (0.35 if i % 2 else 0.0)
                x0, x1 = sorted((xc + s * ri, xc + s * (ri + ww)))
                w.face(keys[(i + (s > 0)) % len(keys)], rect(x0, x1, a + 0.05, b - 0.05), off)


def make_v1(size, L, v3=False):
    c = V1[size]
    long = L > 12
    k = 0 if long else 1
    w = (Wall3 if v3 else Wall)(size, L, {'niski': 311, 'sredni': 322, 'wysoki': 338}[size] + (0 if long else 7),
                                {'k_cokol': 'fuga', **({'mech2': 'mech_c', 'zacieki': 'zaciek_c'} if v3 else {})})
    H, cs = w.H, c['cs']
    z1 = cs[0] - 0.42
    holes, arch = [], None
    if size == 'wysoki' and long:
        xc, z0, zs, ri, ro, n = 0.0, cs[0], 6.0, 2.65, 3.5, 9
        arch = (xc, zs, ri, ro, n)
        holes = [(arch_line(xc, z0, zs, ri, n), 0.55)]
    w.footing(n=5 if long else 2)
    w.body([(-0.1, cs[0], 0.0), (cs[0], H - 0.9, 0.0)] if holes else [(-0.1, H - 0.9, 0.0)], holes)
    w.plinth(0.0, z1, 0.3, c['plinth'][k])
    w.wet = (WET3 if v3 else WET1)[size, k]
    piers = []
    if size != 'niski':
        piers = [-PER / 4, PER / 4] if long else ([0.0] if size == 'wysoki' else [])
    top = {'niski': 0, 'sredni': 9.65, 'wysoki': 10.95}[size]
    skip = [(x - 1.15, x + 1.15, top - 1.4) for x in piers]
    proud = {('niski', 0): 0.42, ('sredni', 0): 0.3, ('wysoki', 0): 0.24, ('niski', 1): 0.3, ('sredni', 1): 0.5, ('wysoki', 1): 0.3}[size, k]
    ashlar(w, cs, c['keys'], c['n'][k], proud, [arch_line(arch[0], cs[0], arch[1], (arch[2] + arch[3]) / 2, arch[4])] if arch else (),
           skip, belts=(5,) if size == 'wysoki' else ())
    if size == 'wysoki':                     # string course, whole along the wall
        X, (a, b) = w.X, CORD
        w.face('k_mid', rect(-X, X, a + 0.05, b - 0.12), 0.34)
        w.poly('k_light', [(-X, -YF - 0.34, b - 0.12), (X, -YF - 0.34, b - 0.12), (X, -YF, b + 0.1), (-X, -YF, b + 0.1)])
        w.poly('k_dark', [(-X, -YF, a - 0.2), (X, -YF, a - 0.2), (X, -YF - 0.34, a + 0.05), (-X, -YF - 0.34, a + 0.05)])
        for s in (-1, 1):
            q = [(s * X, -YF, a - 0.2), (s * X, YB, a - 0.2), (s * X, YB, b + 0.1), (s * X, -YF, b + 0.1), (s * X, -YF - 0.34, b - 0.12), (s * X, -YF - 0.34, a + 0.05)]
            w.poly('k_mid', q if s > 0 else q[::-1])
    for x in piers:
        pier(w, x, cs, top, d0=0.98 if v3 and size == 'sredni' else 1.12)     # v3's middle wall is scaled up to 1.17
    if arch:
        xc, zs, ri, ro, n = arch
        # the arch's infill: darker stones laid deeper
        hole = arch_line(xc, cs[0], zs, ri, n)
        rows = [cs[0], 3.35, 4.75, 6.05, 7.3, zs + ri]
        for i, (a, b) in enumerate(zip(rows, rows[1:])):
            cuts = [-ri] + [ri * q for q in ((-0.42, 0.3), (-0.1, 0.55), (-0.5, 0.2), (-0.15, 0.45), (0.1,))[i]] + [ri]
            for p, q in zip(cuts, cuts[1:]):
                s = rect(xc + p + 0.05, xc + q - 0.05, a + 0.05, b - 0.05)
                for u, v in zip(hole, hole[1:] + hole[:1]):
                    s = half(s, u, v, True, 0.03) if s else s
                if s:
                    key = w.rng.choice(('k_dark', 'k_dark', 'zacieki', 'k_mid'))
                    w.face(key, s, -0.55 + w.rng.uniform(0.05, 0.12), (0, w.rng.uniform(-0.03, 0.03)))
        voussoirs(w, xc, cs[0], zs, ri, ro, n, ('k_mid', 'k_light', 'k_dark', 'k_light'), 0.24, jamb=[cs[0], 3.4, 4.7, zs])
        w.moss(xc - 1.2, cs[0] + 0.02, 1.2, 0.6, -0.36)
    w.coping(c['cop'][k])
    (DRESS3 if v3 else DRESS1)[size, k](w, z1)
    return w


ML = (0.45, 0.02, 0.42)    # the plinth's ledge: depths, rise
WET1 = {
    ('niski', 0): [(-5.6, -4.8, 1.5, 3.7), (4.8, 5.6, 1.5, 3.7)], ('niski', 1): [(-1.5, -0.9, 1.5, 3.7)],
    ('sredni', 0): [(-0.4, 0.4, 1.6, 4.2), (-8.0, -7.4, 8.2, 11.0)], ('sredni', 1): [(-1.3, -0.5, 2.5, 5.8)],
    ('wysoki', 0): [(-8.1, -7.3, 7.5, 13.2), (-0.4, 0.4, 11.8, 13.2), (7.3, 8.1, 7.5, 13.2)], ('wysoki', 1): [(1.6, 2.3, 8.0, 13.2)],
}
DRESS1 = {
    ('niski', 0): lambda w, z: (w.weep(-5.2, 3.15, run=1.5), w.weep(5.2, 3.15, run=1.2),
                               w.moss_ledge(-2.6, 1.1, z, *ML), w.moss_ledge(7.6, 0.8, z, *ML, 'mech2'),
                               w.ivy(1.2, [(-1.5, 1.7), (-0.7, 4.4), (0.2, 2.3), (1.0, 3.3), (1.8, 1.5)], 24)),
    ('niski', 1): lambda w, z: (w.weep(-1.2, 3.15, run=1.4), w.moss_ledge(0.9, 0.8, z, *ML), w.ivy(1.3, [(-0.6, 2.0), (0.2, 3.6), (0.9, 1.6)], 12)),
    ('sredni', 0): lambda w, z: (w.weep(0.0, 3.6, run=1.7), w.stain(-7.7, w.H - 1.0, 3.0, 0.7),
                                w.moss_ledge(-2.4, 1.1, z, *ML), w.moss_ledge(7.7, 0.8, z, *ML, 'mech2'),
                                w.ivy(-1.9, [(-1.5, 2.0), (-0.7, 6.2), (0.2, 3.1), (1.0, 4.4), (1.8, 1.6)], 30)),
    ('sredni', 1): lambda w, z: (w.weep(-0.9, 5.15, run=2.4), w.moss_ledge(-0.8, 1.0, z, *ML), w.ivy(1.1, [(-0.9, 2.0), (0.0, 5.0), (0.8, 2.9), (1.5, 1.5)], 18)),
    ('wysoki', 0): lambda w, z: ([(w.weep(x, 12.3, run=0.1), w.stain(x + 0.1, CORD[0] - 0.25, l, 0.95)) for x, l in ((-7.7, 3.3), (0.0, 0.9), (7.7, 2.6))],
                                w.moss_ledge(3.6, 0.9, z, *ML), w.moss_ledge(-7.8, 0.9, z, *ML, 'mech2'),
                                w.ivy(4.0, [(-2.0, 1.9), (-1.2, 6.0), (-0.3, 3.4), (0.6, 8.8), (1.5, 4.6), (2.3, 2.0)], 48, d=0.12, size=0.42, w=0.56)),
    ('wysoki', 1): lambda w, z: (w.weep(1.95, 12.3, run=0.1), w.stain(2.0, CORD[0] - 0.25, 2.8, 0.9),
                                w.moss_ledge(-1.9, 0.7, z, *ML), w.ivy(-1.3, [(-1.2, 2.2), (-0.3, 6.6), (0.5, 3.6), (1.3, 1.8)], 24, d=0.12, size=0.42, w=0.54)),
}

WET3 = {
    ('niski', 0): [(-5.5, -4.4, 1.5, 3.7), (5.5, 6.6, 1.5, 3.7)], ('niski', 1): [(-1.9, -0.8, 1.5, 3.7)],
    ('sredni', 0): [(0.4, 1.7, 1.6, 4.2), (-8.4, -7.3, 8.2, 11.0)], ('sredni', 1): [(-1.6, -0.4, 2.5, 5.8)],
    ('wysoki', 0): [(-8.0, -6.6, 7.5, 13.2), (7.2, 8.6, 7.5, 13.2)], ('wysoki', 1): [(1.3, 2.4, 3.8, 6.7)],
}
DRESS3 = {
    ('niski', 0): lambda w, z: (w.weep(-5.1, 3.15, run=1.5), w.weep(6.2, 3.15, run=1.1, m=-1),
                               w.moss_ledge(-2.4, 2.1, z, *ML), w.moss_ledge(7.9, 1.5, z, *ML),
                               w.ivy(1.2, [(-1.5, 1.7), (-0.7, 4.4), (0.2, 2.3), (1.0, 3.3), (1.8, 1.5)], 20)),
    ('niski', 1): lambda w, z: (w.weep(-1.2, 3.15, run=1.4, m=-1), w.moss_ledge(1.0, 1.6, z, *ML), w.ivy(1.3, [(-0.6, 2.0), (0.2, 3.6), (0.9, 1.6)], 7)),
    ('sredni', 0): lambda w, z: (w.weep(0.9, 3.6, run=1.8), w.stain(-7.8, w.H - 1.0, 2.9, 0.8),
                                w.moss_ledge(-1.9, 2.1, z, *ML), w.moss_ledge(8.0, 1.6, z, *ML),
                                w.ivy(-2.7, [(-0.8, 1.6), (-0.15, 3.2), (0.5, 5.7), (1.15, 3.0), (1.9, 1.3)], 24, lean=(-0.2, 0.1, 1.2, 0.9, 0.3)),
                                w.ivy(2.4, [(0.0, 1.7)], 5, size=0.32, w=0.42, lean=(0.5,))),
    ('sredni', 1): lambda w, z: (w.weep(-0.8, 5.15, run=2.4, m=-1), w.moss_ledge(-0.7, 2.0, z, *ML), w.ivy(1.1, [(-0.9, 2.0), (0.0, 5.0), (0.8, 2.9), (1.5, 1.5)], 18)),
    # the string course: two holes far apart, on their own side of the arch
    ('wysoki', 0): lambda w, z: (w.weep(-7.5, 12.2, run=0), w.stain(-7.2, CORD[0] - 0.12, 3.3, 0.95), w.weep(8.1, 12.2, run=0),
                                w.stain(7.8, CORD[0] - 0.12, 2.2, 0.95, -1),
                                w.moss_ledge(2.9, 1.7, z, *ML), w.moss_ledge(-8.0, 1.5, z, *ML),
                                w.ivy(4.0, [(-2.0, 1.9), (-1.2, 6.0), (-0.3, 3.4), (0.6, 8.8), (1.5, 4.6), (2.3, 2.0)], 48, d=0.12, size=0.42, w=0.56)),
    ('wysoki', 1): lambda w, z: (w.weep(1.75, 5.9, run=2.0),
                                w.moss_ledge(-2.2, 1.0, z, *ML), w.ivy(-1.05, [(-1.2, 2.2), (-0.3, 6.6), (0.5, 3.6), (1.3, 1.8)], 24, d=0.12, size=0.42, w=0.54)),
}


# ---------------------------------------------------------------- v3: the corner post
def make_post(size):
    """Post over the joint of two pieces at 90 degrees, its axis on the point where their axes cross. The faces -Y and
    +X carry bonded quoins (a convex corner: walls towards -X and +Y); the other two show only slivers."""
    w = Wall3(size, 3.0, {'niski': 71, 'sredni': 72, 'wysoki': 73}[size], {'mech2': 'mech_c'})
    H, r, g = w.H, w.rng, w.poly
    cs, belt = V1[size]['cs'], size == 'wysoki'
    top = H - 0.5

    def side(key, i, u0, u1, h0, z0, h1, z1, chip=0):
        """Quad on side i (0 -Y, 1 +X, 2 +Y, 3 -X), u along it to the right seen from outside, h off the axis.
        chip: its lower or upper corner knocked off, at u0 (-1) or u1 (1); never on the post's own edge."""
        c, s = ((1, 0), (0, 1), (-1, 0), (0, -1))[i]
        P = lambda u, h, z: (u * c + h * s, u * s - h * c, z)
        k0, k1 = (h1 / h0, h1 / h0) if u0 == -h0 and u1 == h0 else (1, 1)
        p = [P(u0, h0, z0), P(u1, h0, z0), P(u1 * k1, h1, z1), P(u0 * k0, h1, z1)]
        if chip:
            q, e, up = u0 if chip < 0 else u1, r.uniform(0.18, 0.4), r.random() < 0.5
            v, zz, dz = q - chip * e, z1 if up else z0, r.uniform(0.15, 0.3) * (-1 if up else 1)
            j = (2 if up else 1) if chip > 0 else (3 if up else 0)
            cut = [P(v, h0, zz), P(q, h0, zz + dz)]
            p[j:j + 1] = cut if j in (1, 3) else cut[::-1]
        g(key, p)
    ring = lambda key, h0, z0, h1, z1, ii=(0, 1, 2, 3): [side(key, i, -h0, h0, h0, z0, h1, z1) for i in ii]
    zp = cs[0] - 0.42
    ring('k_dark', 1.72, -1.5, 1.7, zp)
    ring('k_dark', 1.7, zp, 1.47, zp + 0.42)
    ring('fuga', 1.47, cs[0] - 0.05, 1.47, top)
    last = 'k_dark'
    for i, (a, b) in enumerate(zip(cs, cs[1:])):
        if i == len(cs) - 2:
            b = top - 0.06
        if belt and i == 5:
            a = CORD[1] + 0.1
        a, b, h = a + GAP / 2, b - GAP / 2, 1.51 + r.uniform(0, 0.045)
        quoin = r.choice([k for k in ('k_mid', 'k_light', 'k_mid', 'k_dark') if k != last])
        rest = [r.choice([k for k in ('k_mid', 'k_dark', 'k_light') if k != quoin]) for _ in range(2)]
        last = quoin
        l0, l1 = (2.05, 1.15) if i % 2 else (1.15, 2.05)
        l0, l1 = l0 + r.uniform(-0.1, 0.1), l1 + r.uniform(-0.1, 0.1)
        side(quoin, 0, h - l0, h, h, a, h, b, -1 if i % 2 else 0)
        side(quoin, 1, -h, -h + l1, h, a, h, b, 0 if i % 2 else 1)
        side(rest[0], 0, -h, h - l0 - GAP, h, a, h, b, 0 if i % 2 else 1)
        side(rest[1], 1, -h + l1 + GAP, h, h, a, h, b, -1 if i % 2 else 0)
        side(rest[1], 2, -h, h, h, a, h, b)
        side(rest[0], 3, -h, h, h, a, h, b)
    if belt:                                  # the string course runs round it
        a, b = CORD
        ring('k_dark', 1.47, a - 0.15, 1.67, a + 0.04)
        ring('k_mid', 1.67, a + 0.04, 1.67, b - 0.1)
        ring('k_light', 1.67, b - 0.1, 1.47, b + 0.13)
    ring('k_dark', 1.47, top - 0.14, 1.72, top)
    ring('k_mid', 1.72, top, 1.70, H - 0.04)
    ring('k_light', 1.70, H - 0.04, 1.5, H + 0.08)
    g('k_light', [(-1.5, -1.5, H + 0.08), (1.5, -1.5, H + 0.08), (1.5, 1.5, H + 0.08), (-1.5, 1.5, H + 0.08)])
    w.moss_ledge(0.35, 1.15, zp, 0.45, 0.22, 0.42)
    return w


# ---------------------------------------------------------------- v2: rubble, brick and timber between stone chains
def rubble(w, x0, x1, z0, z1, d, cell, holes=(), within=None, warm=0.24, inset=0.05):
    """Broken stone: Voronoi cells of a jittered lattice, so every joint is a three-way one."""
    r = w.rng
    box = rect(x0, x1, z0, z1)

    def cell_of(s, seeds, gap):
        p = [(x0 - 3, z0 - 3), (x1 + 3, z0 - 3), (x1 + 3, z1 + 3), (x0 - 3, z1 + 3)]
        for t in sorted(seeds, key=lambda q: math.dist(q, s))[1:14]:
            mid = ((s[0] + t[0]) / 2, (s[1] + t[1]) / 2)
            v = (-(t[1] - s[1]), t[0] - s[0])
            p = half(p, mid, (mid[0] + v[0], mid[1] + v[1]), True, gap) if p else p
        for a, b in zip(box, box[1:] + box[:1]):
            p = half(p, a, b, True, 0.03 if gap else 0.0) if p else p
        return p

    def lattice():
        rows = max(2 if z1 - z0 > 2.2 else 1, round((z1 - z0) / (cell * 0.8)))
        hz, out = (z1 - z0) / rows, []
        for j in range(rows):
            cols = max(1, round((x1 - x0) / (cell * r.uniform(1.05, 1.35))))
            hx = (x1 - x0) / cols
            for i in range(-1, cols + 1):
                out.append((x0 + (i + (0.25 if j % 2 else 0.75) + r.uniform(-0.3, 0.3)) * hx, z0 + (j + 0.5 + r.uniform(-0.27, 0.27)) * hz))
        out = [s for s in out if x0 < s[0] < x1 and z0 < s[1] < z1]
        for _ in range(1):                    # evened out: no slivers
            nxt = []
            for s in out:
                p = cell_of(s, out, 0.0)
                nxt.append((0.35 * s[0] + 0.65 * sum(q[0] for q in p) / len(p), 0.35 * s[1] + 0.65 * sum(q[1] for q in p) / len(p)) if p else s)
            out = nxt
        return out

    def shortest(seeds):
        """The shortest joint between two stones: a very short one reads as four joints meeting in an X."""
        m = 9.0
        for s in seeds:
            p = cell_of(s, seeds, 0.0)
            for a, b in zip(p, p[1:] + p[:1]):
                if any(abs(a[i] - v) < 1e-3 and abs(b[i] - v) < 1e-3 for i, v in ((0, x0), (0, x1), (1, z0), (1, z1))):
                    continue
                m = min(m, math.dist(a, b))
        return m
    seeds = max((lattice() for _ in range(60)), key=lambda q: min(shortest(q), 0.45))      # no more: the evenest one is a honeycomb
    print('   rubble', len(seeds), 'stones, shortest joint', round(shortest(seeds), 2))
    last = None
    for s in seeds:
        p = cell_of(s, seeds, inset)
        for a, b in zip(within, within[1:] + within[:1]) if within else ():
            p = half(p, a, b, True, 0.03) if p else p
        if not p or area(p) < 0.18:
            continue
        i = 0                                 # short edges closed: fewer triangles, blunter stones
        while len(p) > 4 and i < len(p):
            if math.dist(p[i], p[(i + 1) % len(p)]) < 0.3:
                p.pop(i)
            else:
                i += 1
        for _ in range(3):
            q = r.random()
            key = 'k_lata' if q < warm else 'k_dark' if q < warm + 0.27 + 0.2 * max(0, 0.4 - z0 / w.H) else 'k_mid'
            if key != last:
                break
        last = key
        ps = [p]
        for h in holes:
            ps = [q for u in ps for q in minus(u, h, 0.04)]
        if len(ps) == 1:
            w.stone(key, ps[0], d, proud=False)
        else:
            for q in ps:
                if abs(area(q)) > 0.08:
                    w.face(key, q, d + 0.1)


def bricks(w, x, z, hw, hh, d, bw=1.12, bh=0.5):
    """Brick patch: whole stretchers in bond, so its edge is toothed; it lies over the rubble round it."""
    r = w.rng
    n = round(2 * hh / bh)
    for j in range(n):
        t = abs((j + 0.5) / n * 2 - 1)
        m = max(2, round(2 * hw * (1.0 - 0.45 * t * t) / bw))
        m += (m + round(2 * hw / bw)) % 2         # the same parity: the bond holds, every other course shifts
        x0 = x - m * bw / 2 + (bw / 2 if j % 2 else 0) - bw / 4
        for i in range(m):
            z0 = z - hh + j * bh
            w.face('k_lata' if r.random() < 0.13 else 'cegla', rect(x0 + i * bw + 0.045, x0 + (i + 1) * bw - 0.045, z0 + 0.045, z0 + bh - 0.045),
                   d + r.uniform(0.15, 0.21), (0, r.uniform(-0.06, 0.06)))


def patch_hole(x, z, hw, hh):
    """What the patch covers for sure: the rubble leaves it free."""
    return [(x - hw * 0.45, z - hh + 0.06), (x + hw * 0.45, z - hh + 0.06), (x + hw * 0.72, z), (x + hw * 0.45, z + hh - 0.06), (x - hw * 0.45, z + hh - 0.06), (x - hw * 0.72, z)]


def beam(w, x0, x1, z, d, heads, h=0.56):
    """Lacing beam bedded in the wall between the chains (never touching them) and the ties' heads on it."""
    y = -YF - d - 0.24
    r = w.rng
    for a, b in ((x0, x1),):
        s0, s1 = r.uniform(-0.06, 0.06), r.uniform(-0.06, 0.06)
        w.poly('drewno', [(a, y, z + s0), (b, y, z + s1), (b, y, z + h + s1), (a, y, z + h + s0)])
        w.poly('drewno', [(a, y, z + h + s0), (b, y, z + h + s1), (b, -YF - d, z + h + s1 + 0.05), (a, -YF - d, z + h + s0 + 0.05)])
        w.poly('drewno', [(b, y, z + s1), (b, -YF - d, z + s1), (b, -YF - d, z + h + s1), (b, y, z + h + s1)])
        w.poly('drewno', [(a, -YF - d, z + s0), (a, y, z + s0), (a, y, z + h + s0), (a, -YF - d, z + h + s0)])
        if z > 6:                             # seen from below
            w.poly('drewno', [(b, y, z + s1), (a, y, z + s0), (a, -YF - d, z + s0), (b, -YF - d, z + s1)])
    for x in heads:
        a, o = 0.36, y - 0.3
        z0, z1 = z - 0.12, z + h + 0.12
        if z > 6:
            w.poly('drewno', [(x + a, o, z0), (x - a, o, z0), (x - a, -YF - d, z0), (x + a, -YF - d, z0)])
        for q in ([(x - a, o, z0), (x + a, o, z0), (x + a, o, z1), (x - a, o, z1)],
                  [(x - a, o, z1), (x + a, o, z1), (x + a, -YF - d, z1 + 0.04), (x - a, -YF - d, z1 + 0.04)],
                  [(x + a, o, z0), (x + a, -YF - d, z0), (x + a, -YF - d, z1), (x + a, o, z1)],
                  [(x - a, -YF - d, z0), (x - a, o, z0), (x - a, o, z1), (x - a, -YF - d, z1)]):
            w.poly('drewno', q)


V2 = {      # chain courses per tier (z0, z1, depth, tones), beams, coping, plinth
    'niski': dict(tiers=[(1.5, 7.1, 0.0, 4)], cell=1.75, plinth=(6, 3), cop=(7, 3)),
    'sredni': dict(tiers=[(1.6, 5.9, 0.42, 3), (6.35, 11.1, 0.0, 3)], cell=1.95, plinth=(6, 3), cop=(7, 3)),
    'wysoki': dict(tiers=[(1.8, 10.3, 0.5, 5), (10.85, 17.1, 0.0, 4)], cell=2.45, plinth=(6, 3), cop=(7, 3)),
}


def make_v2(size, L):
    c = V2[size]
    long = L > 12
    k = 0 if long else 1
    w = Wall(size, L, {'niski': 511, 'sredni': 523, 'wysoki': 537}[size] + (0 if long else 7),
             {'k_cokol': 'fuga', 'k_light': 'k_mid', 'zacieki': 'k_dark', 'mech2': 'mech'})
    H, X, r = w.H, w.X, w.rng
    CH = (1.9, 1.45)          # chain stones, long and short in turn
    ft = c['tiers'][0]
    dp = ft[2]
    z1 = ft[0] - 0.42
    holes, arches = [], []
    w.wet = WET2.get((size, k), [])
    if size == 'wysoki':
        for xc in ((-PER / 4, PER / 4) if long else (0.0,)):
            ri = 3.0 if long else 2.0
            arches.append((xc, 5.6 if long else 6.4, ri, ri + 0.95, 11 if long else 9))
    # the core tier by tier
    low = [(-0.1, ft[0], dp), (ft[0], ft[1], dp)]
    up = [(t[0] - 0.45, t[1] + 0.2, t[2]) for t in c['tiers'][1:]]
    tiers = low + up
    tiers[-1] = (tiers[-1][0], H - 0.9, tiers[-1][2])
    w.footing(d=dp + 0.4, pf=dp + 0.3, n=5 if long else 2)
    w.body2(tiers, [(arch_line(a[0], ft[0], a[1], a[2], a[4], 0.9), 0.05) for a in arches])
    w.plinth2(0.0, z1, dp + 0.2, c['plinth'][k], dp)
    for i, (a, b, d, n) in enumerate(c['tiers']):
        zs = [a + (b - a) * j / n for j in range(n + 1)]
        for j, (p, q) in enumerate(zip(zs, zs[1:])):
            w0, w1 = CH if j % 2 else CH[::-1]
            w.end(('k_dark', 'k_mid')[(i + j) % 2] if i == 0 and j == 0 else ('k_mid', 'k_mid', 'k_dark')[(j + i) % 3], p, q, d, w0, w1)
            # the rubble runs up to the short stones; the long ones stand over it
        lo, hi = -X + CH[1] + 0.03, X - CH[1] - 0.03
        yield_holes = [arch_line(e[0], a - 1, e[1], (e[2] + e[3]) / 2, e[4], 0.93) for e in arches] if i == 0 else []
        lifts = LIFTS[size, k][i]
        zz = [a] + [v for l in lifts for v in (l[0] - 0.03, l[0] + 0.62)] + [b]
        for u, v in zip(zz[::2], zz[1::2]):
            pats = [p for p in PATCH[size, k] if p[0] == i and u <= p[2] - p[4] and p[2] + p[4] <= v + 0.01]
            hulls = [patch_hole(*p[1:]) for p in pats]
            rubble(w, lo, hi, u, v, d, c['cell'], yield_holes + hulls)
            for p in pats:
                w.face('fuga', patch_hole(p[1], p[2], p[3] * 1.12, p[4] + 0.05), d + 0.135)
                bricks(w, *p[1:], d)
        for z, heads, x0, x1 in lifts:
            beam(w, x0, x1, z, d, heads)
            for s0, s1 in ((lo, x0), (x1, hi)):          # stones beside the beam's ends
                if s1 - s0 > 0.3:
                    w.stone('k_mid' if r.random() < 0.6 else 'k_lata', w.rough(s0 + 0.04, s1 - 0.05, z + 0.02, z + 0.57), d + 0.02)
        if i + 1 < len(c['tiers']):                       # weathered slabs over the set-back
            d2, zt = c['tiers'][i + 1][2], c['tiers'][i + 1][0]
            w.offset_slabs(b, zt, d, d2, 6 if long else 3)
    for xc, zs, ri, ro, n in arches:
        hole = arch_line(xc, ft[0], zs, ri, n, 0.9)
        rubble(w, xc - ri, xc + ri, ft[0], zs + ri * 0.9, dp - 0.47, 1.95, within=hole)
        voussoirs(w, xc, ft[0], zs, ri, ro, n, ('cegla',), dp + 0.2, rise=0.9)
        for s in (-1, 1):                                 # the arch's stone feet
            zz = [ft[0], (ft[0] + zs) / 2, zs]
            for i, (a, b) in enumerate(zip(zz, zz[1:])):
                x0, x1 = sorted((xc + s * ri, xc + s * (ro + (0.3 if i == 0 else 0))))
                w.face(('k_mid', 'k_dark')[(i + (s > 0)) % 2], rect(x0, x1, a + 0.05, b - 0.05), dp + 0.2)
    w.coping(c['cop'][k])
    EXTRA[size, k](w, z1, dp)
    return w


# tier -> [(z, heads, x0, x1)] of the lacing beams
_h = lambda *v: list(v)
LIFTS = {
    ('niski', 0): [[(5.1, _h(-6.9, -2.3, 2.3, 6.9), -8.3, 8.3)]],
    ('niski', 1): [[(5.1, _h(-1.3, 1.3), -2.3, 2.3)]],
    ('sredni', 0): [[], [(9.72, _h(-6.9, -2.3, 2.3, 6.9), -8.3, 8.3)]],
    ('sredni', 1): [[], [(9.72, _h(-1.3, 1.3), -2.3, 2.3)]],
    ('wysoki', 0): [[], [(13.6, _h(-6.9, -2.3, 2.3, 6.9), -8.3, 8.3)]],
    ('wysoki', 1): [[], [(13.6, _h(-1.3, 1.3), -2.3, 2.3)]],
}
# (tier, x, z, half width, half height) of the brick patches
PATCH = {
    ('niski', 0): [(0, 5.2, 2.95, 1.7, 1.25)],
    ('niski', 1): [],
    ('sredni', 0): [(0, -4.8, 3.7, 2.0, 1.5), (1, 5.4, 8.1, 1.7, 1.0)],
    ('sredni', 1): [(0, 0.4, 3.4, 1.3, 1.25)],
    ('wysoki', 0): [(1, -4.8, 15.7, 1.9, 1.25)],
    ('wysoki', 1): [],
}
EXTRA = {
    ('niski', 0): lambda w, z1, d: (w.weep(-4.4, 3.2, run=1.4), w.moss_ledge(-1.2, 1.1, z1, d + 0.35, 0.02, 0.42),
                                    w.ivy(0.6, [(-1.2, 1.7), (-0.4, 4.4), (0.5, 2.3), (1.2, 3.1)], 17)),
    ('niski', 1): lambda w, z1, d: (w.weep(1.2, 3.2, run=1.4), w.ivy(-0.9, [(-0.5, 2.9), (0.4, 1.7)], 6)),
    ('sredni', 0): lambda w, z1, d: (w.weep(1.4, 3.7, d, run=1.7), w.moss_ledge(3.6, 1.2, z1, d + 0.35, d + 0.02, 0.42), w.moss_ledge(-7.0, 1.2, 5.95, 0.55, 0.02, 0.45),
                                     w.ivy(-1.1, [(-1.4, 1.9), (-0.6, 5.2), (0.3, 2.8), (1.1, 3.9), (1.8, 1.5)], 24)),
    ('sredni', 1): lambda w, z1, d: (w.moss_ledge(1.0, 0.9, 5.95, 0.55, 0.02, 0.45), w.ivy(-0.9, [(-0.8, 2.2), (0.1, 4.7), (0.9, 1.7)], 12)),
    ('wysoki', 0): lambda w, z1, d: (w.weep(-0.3, 12.2, run=1.0), w.moss_ledge(-6.4, 1.3, 10.35, 0.62, 0.02, 0.5), w.moss_ledge(1.6, 1.0, z1, d + 0.35, d + 0.02, 0.42),
                                     w.ivy(4.3, [(-1.7, 2.0), (-0.9, 5.4), (0.0, 3.0), (0.8, 6.7), (1.7, 2.6)], 27, size=0.42, w=0.56)),
    ('wysoki', 1): lambda w, z1, d: (w.moss_ledge(-1.2, 1.0, 10.35, 0.62, 0.02, 0.5), w.ivy(1.0, [(-0.9, 2.2), (0.0, 5.6), (0.8, 3.0)], 15, size=0.42, w=0.56)),
}
WET2 = {('niski', 0): [(-4.8, -4.0, 1.5, 3.7)], ('niski', 1): [(0.8, 1.6, 1.5, 3.7)], ('sredni', 0): [(1.0, 1.8, 1.7, 4.2)], ('wysoki', 0): [(-0.7, 0.1, 11, 12.8)]}


def body2(self, tiers, holes):
    """Like body, with every tier's own depth for its holes."""
    X = self.X
    prof = []
    for z0, z1, d in tiers:
        quads = [rect(-X + 0.06, X - 0.06, z0, z1)]
        for hole, _ in holes:
            quads = [q for p in quads for q in minus(p, hole)]
        for q in quads:
            self.face('fuga', q, d)
    zt = tiers[-1][1]
    dl = tiers[0][2]
    zs = tiers[1][1] if len(tiers) > 2 else zt
    prof = [(-YF - dl, tiers[0][0]), (-YF - dl, zs)] + ([(-YF, zs + 0.4)] if len(tiers) > 2 else []) + [(-YF, zt), (YB, zt), (YB, tiers[0][0])]
    for s in (-1, 1):
        q = [(s * (X - 0.06), y, z) for y, z in clean2(prof)]
        self.poly('fuga', q if s < 0 else q[::-1])
    for hole, rec in holes:
        self.face('fuga', hole, dl - 0.45 - rec + 0.05)
        for a, b in zip(hole, hole[1:] + hole[:1]):
            f = -YF - dl - (0.0 if a[1] == b[1] else 0.17)
            q = [(a[0], f, a[1]), (a[0], -YF - dl + 0.45, a[1]), (b[0], -YF - dl + 0.45, b[1]), (b[0], f, b[1])]
            self.poly('k_dark' if a[0] == b[0] or a[1] == b[1] else 'cegla', q[::-1])


def clean2(p):
    return [q for i, q in enumerate(p) if q != p[i - 1]]


def plinth2(self, z0, z1, d, n, back):
    """The plinth before a thicker tier: its slope ends on that tier's face."""
    global YF
    old = YF
    YF = old + back
    self.plinth(z0, z1, d - back, n)
    YF = old
    # the ends' depth is the wall's, not the shifted one (hidden in the earth)


def offset_slabs(self, z0, z1, d0, d1, n):
    X, r = self.X, self.rng
    xs = [-X] + [-X + 2 * X * (i + r.uniform(-0.16, 0.16)) / n for i in range(1, n)] + [X]
    self.poly('fuga', [(-X, -YF - d0 - 0.05, z0), (X, -YF - d0 - 0.05, z0), (X, -YF - d1, z1 - 0.05), (-X, -YF - d1, z1 - 0.05)])
    for i, (a, b) in enumerate(zip(xs, xs[1:])):
        e = i in (0, n - 1)
        a, b = a + (0 if i == 0 else 0.05), b - (0 if i == n - 1 else 0.05)
        key = 'k_mid' if e else r.choice(('k_mid', 'k_dark', 'k_mid'))
        o = d0 + (0.2 if e else r.uniform(0.17, 0.25))
        self.poly(key, [(a, -YF - o, z0), (b, -YF - o, z0), (b, -YF - o, z0 + 0.12), (a, -YF - o, z0 + 0.12)])
        self.poly(key, [(a, -YF - o, z0 + 0.12), (b, -YF - o, z0 + 0.12), (b, -YF - d1, z1), (a, -YF - d1, z1)])
    self.poly('k_dark', [(X, -YF - d0 - 0.2, z0), (-X, -YF - d0 - 0.2, z0), (-X, -YF - d0, z0), (X, -YF - d0, z0)])
    for s in (-1, 1):
        q = [(s * X, -YF - d0 - 0.2, z0), (s * X, YB, z0), (s * X, YB, z1), (s * X, -YF - d1, z1), (s * X, -YF - d0 - 0.2, z0 + 0.12)]
        self.poly('k_mid', q if s > 0 else q[::-1])


Wall.body2, Wall.plinth2, Wall.offset_slabs = body2, plinth2, offset_slabs
MAKE = {'v1': make_v1, 'v2': make_v2, 'v3': lambda size, L: make_v1(size, L, True) if L else make_post(size)}


def export(v):
    lines = []
    for (size, L), lim in [*LIMIT.items(), *([((s, 0), n) for s, n in POST.items()] if v == 'v3' else [])]:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        kit._matcache.clear()
        coll = bpy.data.collections.new('opo')
        bpy.context.scene.collection.children.link(coll)
        objs = MAKE[v](size, L).g.build(coll)
        for o in objs:
            bm = bmesh.new()
            bm.from_mesh(o.data)
            bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0005)
            bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=0.0005)
            bm.to_mesh(o.data)
            bm.free()
        for o in objs:
            o.select_set(True)
        bpy.context.view_layer.objects.active = objs[0]
        name = f'{v}_{size}_{L}' if L else f'{v}_naroznik_{size}'
        bpy.ops.export_scene.gltf(filepath=os.path.join(HERE, name + '.glb'), export_format='GLB', use_selection=True,
                                  export_yup=True, export_apply=True, export_materials='EXPORT')
        tris = sum(len(p.vertices) - 2 for o in objs for p in o.data.polygons)
        ext = [(min(q.co[i] for o in objs for q in o.data.vertices), max(q.co[i] for o in objs for q in o.data.vertices)) for i in range(3)]
        flag = ''.join((' TRIS' if tris > lim else '', ' MESHES' if len(objs) > 8 else '', ' FRONT' if ext[1][0] < -2.451 else '',
                        ' TOP' if abs(ext[2][1] - HS[size] - (0 if L else 0.08)) > 1e-3 else '', ' FOOT' if abs(ext[2][0] + 1.5) > 1e-3 else '',
                        ' LEN' if abs(ext[0][0] + L / 2) + abs(ext[0][1] - L / 2) > 1e-3 and L else ''))
        lines.append(f'{name}: {tris} tris (limit {lim}), {len(objs)} meshes, box ' + ' '.join(f'{n} {a:.3f}..{b:.3f}' for n, (a, b) in zip('xyz', ext)) + (' !!' + flag if flag else ''))
        print(lines[-1], {o.name.split('__')[0][4:]: sum(len(p.vertices) - 2 for p in o.data.polygons) for o in objs})
    with open(os.path.join(HERE, f'budzet_{v}.txt'), 'w') as f:
        f.write('\n'.join(lines) + '\n')


if __name__ == '__main__':
    for v in sys.argv[1:] or ['v1', 'v2', 'v3']:
        export(v)
