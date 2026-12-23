"""miasto.skala-zamkowa (R22, prefix skz): modules of the castle rock that stand in for `kind = "cliff"`.

    python3 build.py [v1|v2|v3]   -> <v>_a.glb, <v>_b.glb (v3 also <v>_c.glb), <v>_naroznik.glb, <v>.glb (side by side), budzet_<v>.txt

v1  bare rock: tall split slabs, dipping ledges with moss and grass; `b` has a spring running down a crack.
v2  the rock shored up with old masonry: `a` a relieving arch with the rock left bare under it, `b` a patched lower
    wall between two piers with roots coming over it; the corner is a quoined pier on a rock foot.
v3  the pick of both: `a` the arch, `b` the roots, `c` bare rock in large planes; a fourth stone tone darkens the foot,
    the undersides of the ledges and the streaks under the parapet.

Axes: 1 unit = 1 stud, Z up, X along the run, the seen face to -Y, the earth behind (+Y, flat at YB). z 0 = the lower
edge of the plan's piece (`bottom` 12), H = 20.5 = its `top`; the ground outside is at z 2, the terrace behind at z 18.
The wall line's face is y = -YF; nothing stands more than 3 before it. Modules are 12 long and butt without overlap:
both ends of every module carry one half of the same rock rib (SEAM), so any order of a and b closes.
"""
import bpy, bmesh, math, os, random, sys
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'mur'))
import kit                 # noqa: E402

kit.MATS.update({
    'ciemna': ('524E48', 'Slate', 0.97), 'srednia': ('706B64', 'Slate', 0.95), 'jasna': ('8F8980', 'Slate', 0.93),
    'mech': ('3F6136', 'Grass', 1.0), 'bluszcz': ('36522E', 'Grass', 1.0), 'woda': ('6F919B', 'SmoothPlastic', 0.5),
    'korzen': ('3E2E22', 'Wood', 0.95), 
})
H, L, X = 20.5, 12.0, 6.0
YF = YB = 1.5
FOOT = -1.5
RIM = 17.6                # the masonry parapet starts here (the terrace behind is at 18)
LIMIT = 700
G = 2.0                   # the ground outside
DIP = 0.13                # the beds of the rock fall towards -X


# the rock across every module's end, from below: (reference z, depth, tone); its beds cross the end at SEAM_Z
SEAM = [(1.0, 2.15, 'srednia'), (6.5, 1.55, 'jasna'), (12.0, 1.85, 'srednia'), (16.5, 0.85, 'srednia')]
SEAM_Z = (3.7, 9.4, 14.3)


def ends(e, tilts):
    """The tree of the half blocks at the end e (-1 left, 1 right)."""
    t = ('S', 3, tilts[3])
    for i in (2, 1, 0):
        t = ('h', e * X, SEAM_Z[i], ('S', i, tilts[i]), t)
    return t


class Piece:
    def __init__(self, seed):
        self.g = kit.Geo('skz')
        self.r = random.Random(seed)
        self.keep = set()          # faces never culled
        self.tris = []             # (key, 3 points, group)

    def tri(self, key, a, b, c, soft=False):
        a, b, c = Vector(a), Vector(b), Vector(c)
        if (b - a).cross(c - a).length > 1e-4:
            self.tris.append((key, (a, b, c), soft))

    def poly(self, key, pts, soft=False):
        for i in range(1, len(pts) - 1):
            self.tri(key, pts[0], pts[i], pts[i + 1], soft)

    def quad(self, key, a, b, c, d, soft=False):
        """Quad a b c d split along the shorter diagonal."""
        a, b, c, d = map(Vector, (a, b, c, d))
        if (a - c).length <= (b - d).length:
            self.tri(key, a, b, c, soft), self.tri(key, a, c, d, soft)
        else:
            self.tri(key, a, b, d, soft), self.tri(key, b, c, d, soft)

    def leaf(self, poly, edge):
        """Called before each block of the crag is made (poly None: after the last)."""

    # ---- rock
    def crag(self, tree, z0, z1, x0=-X, x1=X, place=None, moss=0.75, chip=1.0):
        """The rock face as one mass split along its joints: a tree of cuts, each running from one older cut to another
        as cracks do, whose leaves are blocks with their own plane, worn upper edge and deep sides.
        ('v', x at z 0, x at z 18, left, right); ('h', x, z, lower, upper[, slope]); a leaf is (depth before the wall,
        side tilt, fold, tone) or ('S', i, tilt): the i-th block of SEAM, cut in two by the module's end."""
        r = self.r
        place = place or (lambda x, d, z: (x, -1.2 - d, z))
        cells = []

        def cut(poly, a, b):
            """The part of poly left of the line a -> b."""
            f = lambda p: (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])
            out = []
            for p, w in zip(poly, poly[1:] + poly[:1]):
                u, v = f(p), f(w)
                if u >= 0:
                    out.append(p)
                if (u >= 0) != (v >= 0):
                    t = u / (u - v)
                    out.append((p[0] + (w[0] - p[0]) * t, p[1] + (w[1] - p[1]) * t))
            return out

        def walk(t, poly):
            if t[0] == 'v':
                p, q = (t[1], 0.0), (t[2], 18.0)
                walk(t[3], cut(poly, p, q)), walk(t[4], cut(poly, q, p))
            elif t[0] == 'h':
                sl = t[5] if len(t) > 5 else DIP
                p, q = (t[1], t[2]), (t[1] + 1, t[2] + sl)
                walk(t[3], cut(poly, q, p)), walk(t[4], cut(poly, p, q))
            else:
                cells.append((poly, t))
        walk(tree, [(x0, z0), (x1, z0), (x1, z1), (x0, z1)])
        for i, (poly, leaf) in enumerate(cells):
            edge = leaf[0] == 'S'
            if len(poly) < 3:
                print('  empty leaf', leaf)
                continue
            sx, sz = (sum(p[k] for p in poly) / len(poly) for k in (0, 1))
            if edge:
                (sz, d, key), tilt, fold = SEAM[leaf[1]], leaf[2], 0
            else:
                d, tilt, fold, key = leaf
            on = lambda p: 0 if abs(p[0] - x0) < 1e-6 else 1 if abs(p[0] - x1) < 1e-6 else None
            pts = []                          # short edges go, never a point of the cut
            for p in poly:
                if pts and math.dist(p, pts[-1]) < 0.15 and on(p) is None:
                    continue
                if pts and math.dist(p, pts[-1]) < 0.15 and on(pts[-1]) is None:
                    pts.pop()
                pts.append(p)
            if len(pts) > 3 and math.dist(pts[0], pts[-1]) < 0.15:
                if on(pts[-1]) is None:
                    pts.pop()
                elif on(pts[0]) is None:
                    pts.pop(0)
            if len(pts) < 3:
                continue
            self.leaf(pts, edge)
            n = len(pts)
            nrm, ins = [], []                 # outward normals and how far each side leans in to the front
            for p, w in zip(pts, pts[1:] + pts[:1]):
                l = math.dist(p, w)
                nn = ((w[1] - p[1]) / l, -(w[0] - p[0]) / l)
                nrm.append(nn)
                ins.append(0.0 if on(p) is not None and on(p) == on(w) else (0.03 + 0.45 * max(0, nn[1]) + 0.3 * max(0, -nn[1])) if edge else
                           0.02 + r.choice((0, 0, 0.05, 0.22)) * chip + (0.25 + r.uniform(0, 0.55)) * max(0, nn[1]) + r.uniform(0.15, 0.6) * max(0, -nn[1]))
            front = []
            for k, p in enumerate(pts):
                (ax, az), (bx, bz) = nrm[k - 1], nrm[k]
                det = ax * bz - az * bx
                da, db = ins[k - 1], ins[k]
                if abs(det) < 0.25:
                    q = (p[0] - bx * db, p[1] - bz * db)
                else:
                    q = (p[0] + (-da * bz + db * az) / det, p[1] + (-db * ax + da * bx) / det)
                dd = d + tilt * (q[0] - (sx if not edge else (x0 if sx < 0 else x1))) - 0.035 * (q[1] - sz)
                if not edge:
                    dd += r.uniform(-0.12, 0.12)
                if q[1] > z1 - 0.75 and not edge:       # the broken upper rim, over or under the first course
                    q = (q[0], z1 - r.uniform(0.1, 1.5))
                front.append((q[0], min(max(dd, 0.15), 2.93), q[1]))
            # the worn edges: an inner outline on the block's plane, the outer one falling back to the joints
            cx, cz = sum(q[0] for q in front) / n, sum(q[2] for q in front) / n
            inner, outer = [], []
            for k, q in enumerate(front):
                rx, rz = cx - q[0], cz - q[2]
                if on(pts[k]) is not None:
                    e, drop = 0.38, 0.3
                    inner.append((q[0], q[1], q[2] + math.copysign(e, rz)))
                else:
                    e, drop = (0.4, 0.3) if edge else (r.uniform(0.2, 0.75), r.choice((0.12, 0.3, 0.5)))
                    if not edge and r.random() < 0.3:
                        e, drop = 0.03, 0.0
                    ex = min(e, abs(rx) * 0.55)
                    ez = min(e * r.uniform(0.6, 1.7) if not edge else e, abs(rz) * 0.5)
                    inner.append((q[0] + math.copysign(ex, rx), q[1], q[2] + math.copysign(ez, rz)))
                outer.append((q[0], max(0.1, q[1] - drop * min(1, q[1])), q[2]))
            light = {'jasna': 'jasna', 'srednia': 'jasna', 'ciemna': 'srednia', 'dolna': 'srednia'}[key]
            dark = {'jasna': 'srednia', 'srednia': 'ciemna', 'ciemna': 'ciemna', 'dolna': 'ciemna'}[key]
            for k in range(n):
                j = (k + 1) % n
                if on(pts[k]) is not None and on(pts[k]) == on(pts[j]):
                    continue
                a, b, c, e = outer[k], outer[j], inner[j], inner[k]
                self.quad(light if nrm[k][1] > 0.5 else dark if nrm[k][0] > 0.4 or nrm[k][1] < -0.5 else key, place(*a), place(*b), place(*c), place(*e))
            cutside = [(k, (k + 1) % n) for k in range(n) if on(pts[k]) is not None and on(pts[k]) == on(pts[(k + 1) % n])]
            base = [place(p[0], -0.1, p[1]) for p in pts]
            rim = [place(*q) for q in outer]
            for k, j in cutside:                      # the module's end, closed
                self.poly('ciemna', [base[k], base[j], rim[j], place(*inner[j]), place(*inner[k]), rim[k]], True)
            front = inner
            ft = [place(q[0], q[1], q[2]) for q in front]
            for k in range(n):
                j = (k + 1) % n
                if on(pts[k]) is not None and on(pts[k]) == on(pts[j]):
                    continue
                up = nrm[k][1]
                tone = ('mech' if r.random() < moss else 'jasna') if up > 0.72 and front[k][1] > 0.6 else 'ciemna' if nrm[k][0] > 0.3 or up < -0.3 else 'srednia'
                self.quad(tone, base[k], base[j], rim[j], rim[k])
            if fold:                          # the face breaks along a crack from its lower to its upper edge
                xs = [q[0] for q in front]
                xm = sx + fold * 0.35 * (max(xs) - min(xs))
                cut = []
                for k in range(n):
                    j = (k + 1) % n
                    p, w = front[k], front[j]
                    if (p[0] - xm) * (w[0] - xm) < 0:
                        t = (xm - p[0]) / (w[0] - p[0])
                        z = p[2] + (w[2] - p[2]) * t
                        dd = p[1] + (w[1] - p[1]) * t + abs(fold) * 0.55
                        cut.append((k, (xm + 0.12 * (z - sz) * 0.5, min(dd, 2.95), z)))
                if len(cut) == 2:
                    (i0, p0), (i1, p1) = cut
                    A = front[i0 + 1:i1 + 1]
                    B = front[i1 + 1:] + front[:i0 + 1]
                    p0, p1 = place(*p0), place(*p1)
                    side = [[p0] + [place(*q) for q in A] + [p1], [p1] + [place(*q) for q in B] + [p0]]
                    left = 1 if sum(q[0] for q in A) / len(A) > xm else 0
                    for h, half in enumerate(side):
                        self.fan(key if h == left else dark, half)
                    # the lips of the fold
                    for (k, _), p in ((cut[0], p0), (cut[1], p1)):
                        j = (k + 1) % n
                        self.tri('srednia', ft[k], ft[j], p)
                    continue
            self.fan(key, ft)
        self.leaf(None, False)

    def fan(self, key, p):
        """Polygon p, triangles cut off its sharpest corners first (no slivers)."""
        p = [Vector(q) for q in p]
        while len(p) > 3:
            best = min(range(len(p)), key=lambda i: (p[i - 1] - p[(i + 1) % len(p)]).length)
            self.tri(key, p[best - 1], p[best], p[(best + 1) % len(p)])
            p.pop(best)
        self.tri(key, *p)

    def block(self, x, y, z, sx, sy, sz, key, top=None):
        """Fallen block with a sloped, chipped top."""
        r = self.r
        j = lambda s: r.uniform(-0.2, 0.2) * s
        b = [Vector((x + a * sx + j(sx), max(y + c * sy + j(sy), -YF - 2.96), z)) for a, c in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        t = [Vector((x + a * sx * 0.68 + j(sx), max(y + c * sy * 0.55 + j(sy), -YF - 2.9), z + sz * r.uniform(0.6, 1.15))) for a, c in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        for i in (0, 1, 3):
            k = (i + 1) % 4
            self.quad(key if i != 1 else 'ciemna', b[i], b[k], t[k], t[i])
        self.quad(top or key, *t)

    def back(self):
        self.poly('ciemna', [(-X, -YF + 0.2, FOOT), (X, -YF + 0.2, FOOT), (X, -YF + 0.2, RIM + 0.6), (-X, -YF + 0.2, RIM + 0.6)], True)

    # ---- masonry
    def course(self, x0, x1, z0, z1, y, n, keys, gap=0.09, proud=0.1, front=True):
        """One course of dressed blocks on the plane y (front: seen from -Y)."""
        r = self.r
        w = (x1 - x0) / n
        xs = [x0] + [x0 + w * (i + r.uniform(-0.22, 0.22)) for i in range(1, n)] + [x1]
        for i, (a, b) in enumerate(zip(xs, xs[1:])):
            a += 0 if i == 0 else gap / 2
            b -= 0 if i == n - 1 else gap / 2
            o = y - proud - (0 if i in (0, n - 1) else r.uniform(0, 0.09)) if front else y + proud
            p = [(a, o, z0 + gap / 2), (b, o, z0 + gap / 2), (b, o, z1 - gap / 2), (a, o, z1 - gap / 2)]
            if front and n > 2 and 0 < i < n - 1 and r.random() < 0.5:       # a knocked off corner
                c = r.uniform(0.2, 0.4)
                p = [p[0], p[1], (b, o, z1 - gap / 2 - c), (b - c * 1.2, o, z1 - gap / 2), p[3]]
            key = 'srednia' if i in (0, n - 1) else r.choice(keys)
            self.poly(key, p if front else p[::-1])

    def parapet(self, n=5, nb=4):
        """Two courses and the coping of the terrace walls (mur-oporowy) over the rock, seen from both sides."""
        z1, z2 = 18.9, H - 0.55
        self.poly('ciemna', [(-X, -YF, RIM), (X, -YF, RIM), (X, -YF, z2), (-X, -YF, z2)], True)
        self.poly('ciemna', [(X, YB - 0.1, RIM), (-X, YB - 0.1, RIM), (-X, YB - 0.1, z2), (X, YB - 0.1, z2)], True)
        self.course(-X, X, RIM, z1, -YF, n, ('jasna', 'srednia', 'srednia'))
        self.course(-X, X, z1, z2, -YF, n - 1, ('jasna', 'srednia', 'jasna'))
        self.course(-X, X, RIM, z2, YB - 0.1, 3, ('jasna', 'srednia'), front=False, proud=0.05)
        self.coping(-X, X, -YF - 0.36, YB + 0.05, nb)

    def coping(self, x0, x1, y0, y1, n):
        r, z0 = self.r, H - 0.55
        self.poly('ciemna', [(x0, y0 + 0.04, H - 0.07), (x1, y0 + 0.04, H - 0.07), (x1, y1, H - 0.07), (x0, y1, H - 0.07)], True)
        self.poly('ciemna', [(x0, y0 + 0.04, z0), (x1, y0 + 0.04, z0), (x1, y0 + 0.04, H - 0.07), (x0, y0 + 0.04, H - 0.07)], True)
        self.poly('ciemna', [(x0, -YF, z0 - 0.2), (x1, -YF, z0 - 0.2), (x1, y0, z0), (x0, y0, z0)], True)
        self.poly('srednia', [(x1, y1, z0), (x0, y1, z0), (x0, y1, H), (x1, y1, H)], True)
        xs = [x0] + [x0 + (x1 - x0) * (i + r.uniform(-0.17, 0.17)) / n for i in range(1, n)] + [x1]
        for i, (a, b) in enumerate(zip(xs, xs[1:])):
            e = i in (0, n - 1)
            key = 'jasna' if e else r.choice(('jasna', 'srednia', 'jasna'))
            a, b = a + (0 if i == 0 else 0.05), b - (0 if i == n - 1 else 0.05)
            y = y0 - (0 if e else r.uniform(0, 0.08))
            self.poly(key, [(a, y, z0), (b, y, z0), (b, y + 0.06, H - 0.1), (a, y + 0.06, H - 0.1)], True)
            self.poly(key, [(a, y + 0.06, H - 0.1), (b, y + 0.06, H - 0.1), (b, y + 0.2, H), (a, y + 0.2, H)], True)
            self.poly(key, [(a, y + 0.2, H), (b, y + 0.2, H), (b, y1, H), (a, y1, H)], True)

    # ---- what grows on it (laid on the finished stone by rays)
    def ready(self):
        """Drops the stone nobody can see and makes the ray tree."""
        n = len(self.tris)
        tree = BVHTree.FromPolygons([p for _, t, _ in self.tris for p in t], [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(n)])
        dirs = [Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
                for a in (math.radians(d) for d in (-80, -62, -45, -28, -12, 0, 12, 28, 45, 62, 80)) for e in (math.radians(d) for d in (-50, -30, -10, 8, 30, 60, 80))]
        if getattr(self, 'round', False):
            dirs += [Vector((s, y, z)).normalized() for s in (-1, 1) for y in (-0.2, 0, 0.3) for z in (-0.6, 0, 0.6)]
        out = []
        for key, t, keep in self.tris:
            nrm = (t[1] - t[0]).cross(t[2] - t[0]).normalized()
            seen = keep or nrm.y > 0.9
            if not seen:
                for u, v in ((0.33, 0.33), (0.08, 0.08), (0.84, 0.08), (0.08, 0.84), (0.46, 0.46), (0.46, 0.08), (0.08, 0.46), (0.6, 0.2), (0.2, 0.6), (0.2, 0.2)):
                    p = t[0] + (t[1] - t[0]) * u + (t[2] - t[0]) * v
                    if p.z < 1.2:             # under the ground outside
                        continue
                    for d in dirs:
                        if d.dot(nrm) > 0.02 and tree.ray_cast(p + nrm * 0.02, d, 30)[0] is None:
                            seen = True
                            break
                    if seen:
                        break
            if seen:
                out.append((key, t, keep))
        self.tris = out
        self.tree = tree

    def skin(self, x, z):
        """y of the stone's face at (x, z)."""
        p = self.tree.ray_cast(Vector((x, -8, z)), Vector((0, 1, 0)))[0]
        return p.y if p else -YF

    def ledge(self, x, y):
        """Height of the ledge under (x, y); None on a steep face."""
        p, n = self.tree.ray_cast(Vector((x, y, RIM - 0.2)), Vector((0, 0, -1)))[:2]
        return p.z if p and n.z > 0.6 else None

    def tuft(self, x, y, z, s=1.0, n=4, key='mech'):
        """Tuft of long grass."""
        r = self.r
        for i in range(n):
            a = (i / max(1, n - 1) - 0.5) * 1.8 + r.uniform(-0.2, 0.2)
            h, w = s * r.uniform(0.75, 1.25), 0.13 * s
            bx = x + a * 0.3 * s
            self.tri(key, (bx - w, y, z - 0.15), (bx + w, y, z - 0.15), (bx + a * 0.55 * s, y - 0.25 * s, z + h * math.cos(a * 0.7)))

    def beard(self, x0, x1, z, drop, n=4, key='mech'):
        """Ragged moss over the edge of the ledge nearest to z; nothing where the face has no ledge there."""
        r = self.r
        rim = []
        for i in range(n + 1):
            x = x0 + (x1 - x0) * i / n
            zs = [z + 1.6 - 0.1 * k for k in range(33)]
            ys = [self.skin(x, h) for h in zs]
            jump, k = max((ys[k] - ys[k + 4], k) for k in range(29))
            rim.append((x, zs[k + 2] + 0.05) if jump > 0.35 else None)
        P = lambda x, h: (x, min(self.skin(x, h), self.skin(x, h - 0.2)) - 0.05, h)
        for a, b in zip(rim, rim[1:]):
            if a and b and abs(a[1] - b[1]) < 0.7:
                m = (a[0] + b[0]) / 2 + r.uniform(-0.1, 0.1)
                self.tri(key, P(*a), P(m, (a[1] + b[1]) / 2 - drop * r.uniform(0.5, 1.2)), P(*b))

    def ivy(self, x, runs, leaves, size=0.42, key='bluszcz', key2='mech'):
        """Ivy from over the coping: runs (dx, length, drift) of turned leaves over a thin mat, denser at the top."""
        r = self.r
        lip = -YF - 0.46
        tot = sum(n for _, n, _ in runs)
        def at(px, z):
            return lip - 0.04 if z > H - 0.75 else min(self.skin(px, z), -YF - 0.1)
        for dx, ln, drift in runs:
            w = 0.62
            zs = [H - 0.02, H - 0.7, H - 0.7 - (ln - 0.7) * 0.45, H - ln]
            row = []
            for i, z in enumerate(zs):
                t = i / 3
                cx = x + dx + drift * t * t
                ww = 0.4 * (1 - 0.95 * t * t) * r.uniform(0.75, 1.15)
                y = lip - 0.03 if i < 2 else min(self.skin(cx, z), self.skin(cx, z - 0.4)) - 0.16
                row.append((cx - ww, cx + ww, y, z))
            for (a, b, y0, z0), (c, d, y1, z1) in zip(row, row[1:]):
                self.quad(key, (c, y1, z1), (d, y1, z1), (b, y0, z0), (a, y0, z0))
            k = max(3, round(leaves * ln / tot))
            for q in range(k):
                t = (q + r.uniform(0.1, 0.9)) / k
                z = H - 0.15 - (ln - 0.1) * t
                px = x + dx + drift * t * t + (1 if q % 2 else -1) * w * (1.15 - 0.75 * t) * r.uniform(0.3, 1.2)
                s = size * r.uniform(0.7, 1.35)
                y = at(px, z) - 0.24
                an = r.uniform(-0.7, 0.7)
                c, n = math.cos(an) * s, math.sin(an) * s
                p = lambda u, v: (px + u * c - v * n, y - 0.12 * r.random(), z + u * n + v * c)
                self.quad(key2 if r.random() < 0.45 else key, p(0, -1.05), p(0.72, 0.1), p(0, 0.75), p(-0.72, 0.1))

    def ribbon(self, key, pts, off=0.07, probe=0.0):
        """Strip laid down the face: pts (x, z, half width) from the top."""
        row = []
        for x, z, w in pts:
            q = max(w, probe)
            y = min(self.skin(x - q, z), self.skin(x, z), self.skin(x + q, z)) - off
            row.append((x, y, z, w))
        for (a, y0, z0, w0), (b, y1, z1, w1) in zip(row, row[1:]):
            self.quad(key, (b - w1, y1, z1), (b + w1, y1, z1), (a + w0, y0, z0), (a - w0, y0, z0))

    def spring(self):
        """Water out of the crack under the upper beds, over the step, into a wet hollow at the foot."""
        z = max((self.ledge(x, -2.9) or 0) for x in (-0.7, -0.4, 0.0))
        top = [(-0.62, 12.9), (-0.2, 12.95), (-0.12, 12.2), (-0.7, 12.1)]
        self.poly('ciemna', [(x, self.skin(-0.4, 12.0) - 0.05, h) for x, h in top[::-1]])
        run = [(-0.42, 12.5, 0.13), (-0.5, 11.2, 0.26), (-0.3, 9.4, 0.18), (-0.47, 7.4, 0.29), (-0.37, 5.6, 0.22), (-0.42, z + 0.05, 0.32)]
        self.ribbon('ciemna', [(x, h, 0.46) for x, h, _ in run], 0.04)       # wet stone
        self.ribbon('woda', run, 0.1, 0.46)
        y = min(self.skin(x, z - 1.2) for x in (-0.8, -0.4, 0.0)) - 0.08
        self.poly('woda', [(-0.7, y, z + 0.06), (-0.12, y, z + 0.06), (-0.05, -1.7, z + 0.12), (-0.8, -1.7, z + 0.12)])
        self.poly('woda', [(-0.6, y - 0.1, G - 0.1), (-0.02, y - 0.1, G - 0.1), (-0.12, y, z + 0.06), (-0.7, y, z + 0.06)])
        f = max(y - 0.75, -YF - 2.95)                          # the puddle at the foot
        self.poly('woda', [(-1.15, y + 0.2, G + 0.12), (-0.95, f + 0.2, G + 0.12), (-0.25, f, G + 0.12), (0.4, f + 0.25, G + 0.12), (0.6, y + 0.2, G + 0.12)])
        for x, sx in ((-1.45, 0.45), (0.8, 0.4)):              # stones round it
            self.block(x, y - 0.1, G - 0.7, sx, 0.4, 1.15, 'ciemna', 'mech')

    def build(self, coll):
        for key, t, _ in self.tris:
            self.g.poly(key, [tuple(p) for p in t])
        return self.g.build(coll)


C, M, J = 'ciemna', 'srednia', 'jasna'


# ---------------------------------------------------------------- v1: bare rock
def grass(p, spots, zmax=17.3):
    for x, y, s, n in spots:
        z = p.ledge(x, y)
        if z is not None and 2.5 < z < zmax:
            p.tuft(x, y, z, s, n)


def foot(p, xs, key='mech'):
    """Grass where the rock meets the ground."""
    for x, s in xs:
        p.tuft(x, p.skin(x, G + 0.1) - 0.12, G - 0.1, s, 4, key)


def v1_a():
    p = Piece(11)
    p.back()
    hero = ('h', -1.5, 12.4, ('v', -2.3, -1.4, (2.5, 0.3, 0, J), ('h', -1, 3.4, (2.2, -0.2, 0, C), (2.8, -0.4, 0, M), -0.35)),
            ('v', -2.8, -2.0, (1.0, 0.1, 0, M), ('h', -1, 16.3, (1.7, -0.2, 0.5, J), (0.9, 0, 0, M), -0.1)), 0.32)
    right = ('h', 2, 5.4, ('v', 2.0, 2.6, (1.7, 0.1, 0, C), (2.7, -0.2, -0.5, J)),
             ('v', 2.1, 1.3, ('h', 1, 10.5, (0.9, 0, 0, C), (0.45, 0, 0, C)), ('h', 3, 11.6, (1.7, 0.15, 0.6, M), ('v', -0.6, 3.3, (1.1, 0.2, 0, J), (0.7, -0.2, 0, M)), -0.12)), 0.3)
    p.crag(('v', -4.5, -3.9, ends(-1, (0.1, 0.12, 0.05, 0.0)), ('v', 4.9, 4.2, ('v', -0.2, 0.95, hero, right), ends(1, (-0.1, -0.05, -0.1, 0.05)))), FOOT, 19.0)
    p.block(0.6, -3.4, 0.8, 1.15, 0.8, 2.6, M, 'mech')
    p.block(2.2, -3.8, 0.8, 0.6, 0.5, 1.5, C)
    p.parapet()
    p.ready()
    p.beard(-3.4, -0.9, 12.3, 1.3, 3)
    p.beard(2.6, 4.2, 5.0, 0.8, 2)
    grass(p, [(-3.0, -3.2, 1.2, 5), (-0.9, -2.9, 0.9, 4), (3.2, -3.1, 1.1, 4), (3.0, -2.2, 0.9, 4), (0.5, -3.3, 0.8, 4), (-5.2, -2.9, 0.8, 3), (5.2, -2.6, 0.8, 3)])
    foot(p, [(-3.4, 1.0), (-1.9, 0.8), (3.5, 1.1), (5.0, 0.8)])
    p.ivy(2.7, [(-0.7, 3.4, -0.3), (0.3, 7.0, 0.5), (1.2, 4.4, 0.2)], 34)
    p.ivy(-4.4, [(-0.2, 2.6, 0.1), (0.7, 3.9, 0.3)], 13)
    return p


def v1_b():
    p = Piece(29)
    p.back()
    left = ('h', -3, 6.6, ('v', -2.5, -3.2, (2.2, 0.1, 0, M), (2.45, -0.25, 0, J)),
            ('h', -3, 14.4, ('v', -2.5, -3.1, (1.4, 0.1, 0, M), (1.0, -0.1, 0, C)), (1.7, 0.1, 0.5, J), -0.06), -0.2)
    chimney = ('h', -0.5, 4.2, (2.3, 0, 0, M), ('h', -0.5, 13.0, (0.35, 0, 0, C), (1.3, 0, 0, M), 0.2), 0.0)
    right = ('h', 2.5, 9.8, ('v', 1.9, 2.9, ('h', 1.5, 3.2, (2.5, 0, 0, M), (2.3, 0.35, 0, M), 0.4), (2.75, -0.3, 0, J)),
             ('v', 3.3, 2.3, ('h', 2, 15.6, (1.8, 0.2, 0, J), (0.9, 0, 0, M), 0.3), (1.1, -0.3, 0, C)), 0.3)
    p.crag(('v', -4.4, -5.0, ends(-1, (0.05, 0.1, 0.0, 0.05)), ('v', 4.1, 4.8, ('v', -1.4, -1.0, left, ('v', 0.55, 0.15, chimney, right)), ends(1, (-0.05, -0.1, -0.15, 0.0)))), FOOT, 19.0)
    p.block(-3.0, -3.7, 0.8, 1.0, 0.7, 2.1, M, 'mech')
    p.parapet(5, 4)
    p.ready()
    p.spring()
    p.beard(-4.0, -1.8, 6.5, 1.2, 3)
    p.beard(1.6, 3.6, 9.7, 1.3, 3)
    grass(p, [(-3.4, -3.0, 1.1, 4), (-2.1, -2.8, 0.9, 4), (1.7, -3.0, 1.0, 4), (3.1, -3.3, 1.1, 5), (5.2, -2.9, 0.8, 3), (-3.0, -3.5, 0.8, 3)])
    foot(p, [(-4.6, 1.0), (2.2, 0.8), (3.9, 1.1)])
    p.ivy(4.2, [(-0.6, 4.2, -0.2), (0.4, 7.2, 0.3)], 26, key='mech')
    p.ivy(-3.3, [(0, 3.0, 0.3)], 9, key='mech')
    return p


def post(p, z0, half=1.85, n=2):
    """The square pier of the parapet over a corner, its coping as on the terrace walls' post."""
    r, z1 = p.r, H - 0.55
    hs = [z0 + (z1 - z0) * i / n for i in range(n + 1)]
    side = lambda i, u, h, z: [(u, -h, z), (h, u, z), (-u, h, z), (-h, -u, z)][i]
    for i in range(4):
        p.poly(C, [side(i, -half, half, z0), side(i, half, half, z0), side(i, half, half, z1), side(i, -half, half, z1)], True)
        for k, (a, b) in enumerate(zip(hs, hs[1:])):
            cut = (0.35 if (k + i) % 2 else -0.4) * half
            o = half + 0.11
            for u0, u1, key in ((-o, cut - 0.05, r.choice((J, M))), (cut + 0.05, o, r.choice((M, J, M)))):
                p.poly(key, [side(i, u0, o, a + 0.05), side(i, u1, o, a + 0.05), side(i, u1, o, b - 0.05), side(i, u0, o, b - 0.05)], True)
        o, q = half + 0.42, half + 0.24
        p.poly(J, [side(i, -o, o, z1), side(i, o, o, z1), side(i, o, o, H - 0.1), side(i, -o, o, H - 0.1)], True)
        p.poly(J, [side(i, -o, o, H - 0.1), side(i, o, o, H - 0.1), side(i, q, q, H + 0.08), side(i, -q, q, H + 0.08)], True)
        p.poly(C, [side(i, -half, half, z1 - 0.2), side(i, half, half, z1 - 0.2), side(i, o, o, z1), side(i, -o, o, z1)], True)
    q = half + 0.24
    p.poly(J, [(-q, -q, H + 0.08), (q, -q, H + 0.08), (q, q, H + 0.08), (-q, q, H + 0.08)], True)


def around(r0=1.2, turn=5.2):
    """Wraps the face round a corner: s in -8..8, the front half a circle about the axis, then straight back."""
    q = turn / 2 * 1.0
    def place(s, d, z):
        a = s / q * math.pi / 2
        rr = r0 + d
        if abs(a) <= math.pi / 2:
            return (rr * math.sin(a), -rr * math.cos(a), z)
        back = (abs(s) - q) * 1.0
        return (math.copysign(rr, s), min(back, YB), z)
    return place


def v1_n():
    p = Piece(47)
    p.round = True
    w = 5.2 / 2 + 1.5
    west = ('h', -2.5, 8.6, ('v', -2.5, -2.7, (1.5, 0, 0, C), (2.2, 0, 0, M)), ('h', -2.5, 14.2, (1.6, 0, 0, J), (1.2, 0, 0, M), 0.2), -0.15)
    mid = ('h', 0, 4.4, ('v', 0.5, 0.3, (2.95, 0, 0, M), (2.6, 0, 0, C)), ('h', 0, 13.6, ('v', 0.1, 0.55, (2.6, 0, 0, J), (2.45, 0, 0, M)), (1.75, 0, 0.5, J), 0.35), 0.3)
    east = ('h', 2.5, 10.6, ('v', 2.9, 2.5, ('h', 2, 2.6, (2.6, 0, 0, M), (2.0, 0, 0, J), -0.2), (1.8, 0, 0, C)), ('h', 2.5, 15.4, (1.5, 0, 0, M), (1.1, 0, 0, C)), -0.2)
    p.crag(('v', -1.3, -1.0, west, ('v', 1.5, 1.1, mid, east)), FOOT, 18.2, -w, w, around())
    ring = [around()(-w + 2 * w * i / 8, 0.6, 17.6) for i in range(9)]
    p.poly('mech', [(0, 0.5, 18.4)] + ring, True)
    p.poly(C, [(2.7, YB, FOOT), (-2.7, YB, FOOT), (-2.5, YB, 18.0), (2.5, YB, 18.0)], True)
    p.block(1.4, -3.7, 0.8, 0.9, 0.6, 2.2, M, 'mech')
    post(p, RIM - 0.2)
    p.ready()
    p.beard(-0.9, 0.9, 13.5, 1.0, 3)
    grass(p, [(-0.5, -3.5, 1.0, 4), (0.7, -3.4, 1.1, 5), (2.3, -2.2, 0.9, 4), (-2.1, -2.0, 0.9, 4), (0.2, -3.0, 0.9, 4), (1.6, -3.4, 0.8, 3)])
    foot(p, [(-1.9, 1.0), (0.4, 0.8)])
    for x, ln in ((-1.3, 3.0), (0.6, 5.2)):
        p.ivy(x, [(0, ln, 0.3)], 9)
    return p


# ---------------------------------------------------------------- v2: the rock shored up with old masonry
def arch(p, xc, half, zs, w, y, n, closed=False):
    """Relieving arch: two quoined jambs from the ground to zs, a ring of n wedge stones of width w; front plane y."""
    r = p.r
    back = -1.0
    for s in (-1, 1):
        x_in, x_out = xc + s * half, xc + s * (half + w)
        zz = [FOOT, 1.9, 3.7, 5.3, zs]
        for i, (a, b) in enumerate(zip(zz, zz[1:])):
            o = y - (0.28 if i == 0 else 0.0) - r.uniform(0, 0.07)
            out = x_out + s * (0.45 if i % 2 else 0.0) + s * (0.15 if i == 0 else 0)
            key = C if i == 0 else r.choice((J, M, M))
            g = 0.03 if closed else 0.045
            f = lambda xa, xb, ya, yb: [(xa, ya, a + g), (xb, yb, a + g), (xb, yb, b - g), (xa, ya, b - g)]
            lo, hi = sorted((x_in, out))
            p.poly(key, f(lo, hi, o, o))
            g = 0.0
            p.poly(M if s < 0 else C, f(hi, hi, o, back))
            p.poly(C if s < 0 else M, f(lo, lo, back, o))
            p.poly(key, [(lo, o, b - g), (hi, o, b - g), (hi, back, b - g), (lo, back, b - g)])
            if closed:                       # every stone a shut box: no way through at the joints
                p.poly(C, [(lo, back, a + 0.03), (hi, back, a + 0.03), (hi, o, a + 0.03), (lo, o, a + 0.03)])
            elif i % 2:
                u, v = sorted((x_out, out))
                p.poly(C, [(u, back, a), (v, back, a), (v, o, a), (u, o, a)])
        lo, hi = sorted((x_in + s * 0.06, x_out - s * 0.06))
        p.poly(C, [(lo, y + 0.14, FOOT), (hi, y + 0.14, FOOT), (hi, y + 0.14, zs), (lo, y + 0.14, zs)], True)
    P = lambda a, rr, yy: (xc - rr * math.cos(a), yy, zs + rr * math.sin(a) * 1.08)
    aa = [math.pi * i / n for i in range(n + 1)]
    over = 0.0 if closed else 0.1
    for i, (a, b) in enumerate(zip(aa, aa[1:])):
        kk = i == n // 2
        ro = half + w + (0.4 if kk else r.uniform(-0.18, 0.14))
        o = y - (0.22 if kk else r.uniform(0, 0.09))
        e = 0.05 / half
        key = J if kk else (M, J, M)[i % 3] if i % 4 else C
        q0, q1, q2, q3 = P(a + e, half, o), P(b - e, half, o), P(b - e * 0.7, ro, o), P(a + e * 0.7, ro, o)
        p.poly(key, [q0, q1, q2, q3])
        p.poly(C, [P(a, half, o), P(a, half, back), P(b, half, back), P(b, half, o)])
        p.poly(M, [P(a, ro, o), P(b, ro, o), P(b, ro, back), P(a, ro, back)])
        p.poly(C, [P(a, half, y + 0.14), P(b, half, y + 0.14), P(b, half + w - over, y + 0.14), P(a, half + w - over, y + 0.14)])


def v2_a():
    p = Piece(83)
    p.back()
    zs, half, w = 6.7, 3.0, 1.25
    # the rock left bare under the arch, and the beds it carries
    under = ('h', 0, 5.0, ('v', -0.9, -0.2, (1.3, 0.1, 0, M), (0.9, -0.1, 0.5, J)),
             ('v', 0.6, 1.3, ('h', -1, 8.4, (0.55, 0.1, 0, C), (0.95, 0, 0, M), 0.2), (0.4, 0, 0, M)), 0.35)
    over = ('v', -2.3, -1.7, ('h', -3, 13.0, (1.9, 0.1, 0, M), (1.3, 0.1, 0.5, J), 0.3),
            ('v', 2.2, 1.6, ('h', 0, 14.6, (2.0, 0, 0, C), (1.6, 0, 0.5, J), -0.1), ('h', 3, 12.6, (2.0, -0.1, 0, J), (1.1, -0.1, 0, M), -0.25)))
    p.crag(('v', -4.6, -4.3, ends(-1, (0.1, 0.12, 0.05, 0.0)), ('v', 4.6, 4.3, ('h', 0, 10.6, under, over, 0.0), ends(1, (-0.1, -0.05, -0.1, 0.05)))), FOOT, 19.0)
    arch(p, 0.0, half, zs, w, -3.75, 11)
    p.block(-1.2, -2.9, 0.8, 1.1, 0.7, 2.7, M, 'mech')
    p.block(0.9, -3.0, 0.8, 0.8, 0.6, 1.9, J)
    p.block(1.9, -2.6, 0.8, 0.6, 0.6, 2.6, C, 'mech')
    p.parapet()
    p.ready()
    p.beard(-2.2, 0.4, 4.9, 0.9, 3)
    p.tuft(-3.6, -3.5, 6.75, 0.8, 3)
    grass(p, [(-0.4, -3.3, 1.0, 4), (1.2, -3.4, 1.0, 4), (-2.6, -3.4, 0.9, 4), (5.2, -2.9, 0.9, 3), (-5.2, -2.9, 0.9, 3), (3.2, -2.8, 0.9, 3), (0.8, -2.2, 0.8, 3)])
    foot(p, [(-3.4, 0.9), (3.9, 0.8)])
    p.ivy(-3.4, [(-0.7, 4.0, -0.2), (0.3, 8.0, 0.3), (1.2, 5.0, 0.5)], 24)
    p.ivy(3.6, [(0, 3.4, 0.3)], 7)
    return p


def buttress(p, x, w, z1, d0, d1, courses, cap=1.7):
    """Battered buttress: depth d0 (at the ground) to d1 (under its sloped cap) before the wall line, 2w wide."""
    r = p.r
    zz = [FOOT] + [z1 * (i + (r.uniform(-0.1, 0.1) if i < courses else 0)) / courses for i in range(1, courses + 1)]
    Y = lambda z: -YF - (d0 + (d1 - d0) * max(0, z) / z1)
    for i, (a, b) in enumerate(zip(zz, zz[1:])):
        g, e = 0.045, 0.2 if i == 0 else 0.0
        ya, yb = Y(a) - e, Y(b) - e
        lo, hi = x - w - e, x + w + e
        cut = [] if i == 0 else [x + w * (0.3 if i % 2 else -0.35) + r.uniform(-0.1, 0.1)]
        xs = [lo, *cut, hi]
        for k, (u, v) in enumerate(zip(xs, xs[1:])):
            key = C if i == 0 else r.choice((J, M, M, J))
            u, v = u + (g if k else 0), v - (g if k < len(xs) - 2 else 0)
            p.poly(key, [(u, ya, a + g), (v, ya, a + g), (v, yb, b - g), (u, yb, b - g)])
        g = 0.0
        p.poly(M, [(lo, -1.0, a + g), (lo, ya, a + g), (lo, yb, b - g), (lo, -1.0, b - g)])
        p.poly(C, [(hi, ya, a + g), (hi, -1.0, a + g), (hi, -1.0, b - g), (hi, yb, b - g)])
        if i == 0:
            p.poly(C, [(lo, yb, b - g), (hi, yb, b - g), (hi, -1.0, b - g + 0.1), (lo, -1.0, b - g + 0.1)])
    p.poly(C, [(x - w, Y(0) + 0.08, 0), (x + w, Y(0) + 0.08, 0), (x + w, Y(z1) + 0.08, z1), (x - w, Y(z1) + 0.08, z1)], True)
    if not cap:
        return
    lo, hi, y = x - w - 0.18, x + w + 0.18, Y(z1) - 0.2
    p.poly(C, [(lo, -YF, z1), (hi, -YF, z1), (hi, y, z1), (lo, y, z1)])
    p.poly(J, [(lo, y, z1), (hi, y, z1), (hi, y, z1 + 0.35), (lo, y, z1 + 0.35)])
    p.poly(J, [(lo, y, z1 + 0.35), (hi, y, z1 + 0.35), (hi, -YF, z1 + cap), (lo, -YF, z1 + cap)])
    for q, k in ((lo, M), (hi, C)):
        t = [(q, y, z1), (q, -YF + 0.4, z1), (q, -YF + 0.4, z1 + cap), (q, -YF, z1 + cap), (q, y, z1 + 0.35)]
        p.poly(k, t if q == hi else t[::-1])


def root(p, pts, w0, w1, key='korzen'):
    """Root draped down the face through pts (x, z): a flat-bellied, three sided strand thinning to its tip."""
    row = []
    for i, (x, z) in enumerate(pts):
        w = w0 + (w1 - w0) * i / (len(pts) - 1) if i else w0 * 0.7
        y = min(*(p.skin(x + dx, z + dz) for dx in (-0.15, 0.15) for dz in (-0.7, -0.3, 0, 0.3)), -YF - 0.05) if i else p.skin(x, z) + 0.1
        y = y if z < H - 0.6 else -YF - 0.4
        nx, nz = 1.0, 0.0
        if 0 < i < len(pts) - 1 or len(pts) > 1:
            a, b = pts[max(0, i - 1)], pts[min(len(pts) - 1, i + 1)]
            l = math.dist(a, b)
            nx, nz = -(b[1] - a[1]) / l, (b[0] - a[0]) / l
        row.append(((x - nx * w, y + 0.12, z - nz * w), (x, y - w * 1.1, z), (x + nx * w, y + 0.12, z + nz * w)))
    for a, b in zip(row, row[1:]):
        p.quad(key, b[0], b[1], a[1], a[0]), p.quad(key, b[1], b[2], a[2], a[1])


def v2_b():
    p = Piece(131)
    p.back()
    mid = ('v', -1.0, 0.1, ('h', -1, 13.6, ('v', -2.6, -2.9, (1.4, 0, 0, C), (1.75, 0.1, 0, J)), (1.2, 0.1, 0.5, M), 0.3),
           ('h', 1, 11.4, (1.2, 0, 0, C), ('v', 2.9, 2.2, (1.9, 0.1, 0.5, J), (1.2, -0.1, 0, M)), 0.35))
    wall = (0.5, 0, 0, C)
    p.crag(('v', -4.6, -4.4, ends(-1, (0.05, 0.1, 0.0, 0.05)), ('v', 4.5, 4.7, ('h', 0, 6.6, wall, mid, 0.1), ends(1, (-0.05, -0.1, -0.15, 0.0)))), FOOT, 19.0)
    # the patch between the buttresses, its top as the masons left it
    y = -3.0
    tops = {-2.4: 7.6, -0.7: 8.9, 0.9: 7.4}
    zz = [FOOT, 1.9, 3.6, 5.2, 6.7, 8.0]
    for i, (a, b) in enumerate(zip(zz, zz[1:])):
        x0, x1, n = ((-2.6, 2.6, 3), (-2.6, 2.6, 4), (-2.6, 2.6, 3), (-2.6, 2.6, 4), (-2.6, 0.6, 2))[i]
        p.course(x0, x1, a, b, y - (0.16 if i == 0 else 0), n, (C, C, M) if i == 0 else (J, M, M))
        t = y - 0.12
        p.poly(('mech', J)[i == 3], [(x0, t, b - 0.03), (x1, t, b - 0.03), (x1, -1.4, b + 0.12), (x0, -1.4, b + 0.12)])
        if i == 4:
            p.poly(C, [(x1, t, a), (x1, -1.4, a), (x1, -1.4, b), (x1, t, b)])
        p.poly(C, [(x0, y, a), (x1, y, a), (x1, y, b), (x0, y, b)])
    buttress(p, -3.35, 1.0, 12.6, 2.75, 1.5, 7)
    buttress(p, 3.3, 1.1, 9.0, 2.75, 1.7, 5)
    p.parapet(5, 4)
    p.ready()
    root(p, [(-0.7, 17.75), (-1.1, 16.2), (-0.4, 13.8), (-0.8, 11.2), (0.1, 8.6), (-0.2, 6.2), (0.3, 4.1)], 0.5, 0.08)
    root(p, [(-0.4, 14.0), (0.9, 12.4), (0.8, 10.2), (1.7, 8.2), (1.5, 6.0)], 0.27, 0.06)
    root(p, [(-1.0, 16.6), (-2.0, 14.9), (-1.7, 12.4), (-2.1, 10.2), (-1.7, 8.7)], 0.27, 0.06)
    root(p, [(1.0, 17.75), (1.7, 16.0), (1.6, 13.4), (2.4, 11.6)], 0.32, 0.07)
    root(p, [(-0.8, 11.0), (-1.4, 9.4), (-1.2, 7.2)], 0.2, 0.05)
    p.beard(-2.2, 0.4, 7.9, 0.9, 3)
    grass(p, [(-0.9, -2.7, 1.0, 4), (1.6, -2.7, 1.1, 5), (-3.3, -2.6, 0.8, 3), (3.6, -2.6, 0.8, 3), (5.2, -2.9, 0.9, 3), (-5.2, -2.9, 0.9, 3)], 15)
    foot(p, [(-2.0, 1.0), (1.4, 0.9), (4.8, 1.0)])
    p.ivy(4.4, [(-0.5, 5.4, -0.2), (0.4, 3.2, 0.1)], 18, key='mech')
    p.ivy(-4.6, [(0, 3.0, 0.2)], 8, key='mech')
    return p


def v2_n():
    p = Piece(211)
    p.round = True
    r = p.r
    # a battered pier with bonded quoins on a foot of rock
    zz = [3.6, 5.4, 7.3, 9.0, 10.9, 12.6, 14.4, 16.2]
    top = zz[-1]
    f = lambda z: (top - z) / (top - 2.0)
    HW = lambda z: 2.0 + 0.55 * f(z)
    FY = lambda z: -3.2 - 0.9 * f(z)
    g = 0.045
    for i, (a, b) in enumerate(zip(zz, zz[1:])):
        o = 0.1
        A, B, ya, yb = HW(a) + o, HW(b) + o, FY(a) - o, FY(b) - o
        long = 0.42 if i % 2 else 0.12
        cuts = [-1, -long, long + 0.1, 1]
        for u, v, key in zip(cuts, cuts[1:], (r.choice((J, M)), r.choice((M, C, M)), r.choice((M, J)))):
            j0, j1 = g if u > -1 else 0, g if v < 1 else 0
            p.poly(key, [(u * A + j0, ya, a + g), (v * A - j1, ya, a + g), (v * B - j1, yb, b - g), (u * B + j0, yb, b - g)])
        m = -0.4 if i % 2 else -1.5
        for s in (-1, 1):
            for y0a, y0b, y1, key in ((ya, yb, m - g, r.choice((J, M)) if s < 0 else M), (m + g, m + g, YB, C if s > 0 else M)):
                q = [(s * A, y0a, a + g), (s * A, y1, a + g), (s * B, y1, b - g), (s * B, y0b, b - g)]
                p.poly(key, q if s > 0 else q[::-1])
    a, b = zz[0], top
    ring = lambda z: [(x * (HW(z) + 0.06), y, z) for x, y in ((-1, YB), (-1, FY(z)), (1, FY(z)), (1, YB))]
    ra, rb = ring(a), ring(b)
    for i in range(3):
        p.poly(C, [ra[i], ra[i + 1], rb[i + 1], rb[i]], True)
    p.poly(C, [ra[0], ra[3], ra[2], ra[1]], True)
    # the weathered cap up to the parapet's post
    zc = RIM - 0.1
    lo = [(-2.3, YB, top), (-2.3, -3.5, top), (2.3, -3.5, top), (2.3, YB, top)]
    li = [(x, y, top + 0.35) for x, y, _ in lo]
    up = [(-1.8, YB, zc), (-1.8, -1.8, zc), (1.8, -1.8, zc), (1.8, YB, zc)]
    for i in range(3):
        k = (M, J, M)[i]
        p.poly(k, [lo[i], lo[i + 1], li[i + 1], li[i]]), p.poly(k, [li[i], li[i + 1], up[i + 1], up[i]])
    p.poly(C, [lo[0], lo[3], lo[2], lo[1]])
    p.poly(C, [(2.6, YB, FOOT), (-2.6, YB, FOOT), (-1.9, YB, 18.0), (1.9, YB, 18.0)], True)
    w = 5.2 / 2 + 1.5
    p.crag(('v', -1.5, -1.2, ('h', -2.5, 3.6, (2.3, 0, 0, M), (1.8, 0, 0, J), 0.15),
            ('v', 1.7, 1.3, ('h', 0, 4.6, (2.95, 0, 0.5, J), (2.45, 0, 0, C), -0.2), ('h', 2.5, 3.4, (2.6, 0, 0, M), (2.1, 0, 0, M), -0.25))), FOOT, 7.4, -w, w, around())
    p.block(-1.5, -3.7, 0.8, 0.9, 0.6, 2.0, M, 'mech')
    post(p, RIM - 0.2)
    p.ready()
    grass(p, [(-1.0, -3.4, 1.1, 4), (0.4, -3.5, 1.0, 4), (1.8, -3.0, 1.0, 4), (-2.5, -2.4, 0.9, 4), (2.9, -1.6, 0.9, 4), (-1.5, -3.8, 0.8, 3)])
    foot(p, [(-0.4, 1.0), (1.9, 0.8)])
    p.ivy(0.9, [(-0.4, 3.6, -0.3), (0.4, 7.4, 0.4)], 24)
    return p


# ---------------------------------------------------------------- v3: arch, roots and bare rock in turn
D = 'dolna'
TONES = ({'ciemna': ('524E48', 'Slate', 0.97), 'srednia': ('706B64', 'Slate', 0.95), 'jasna': ('8F8980', 'Slate', 0.93),
          'mech': ('3F6136', 'Grass', 1.0), 'korzen': ('3E2E22', 'Wood', 0.95)},
         {'ciemna': ('46423D', 'Slate', 0.97), 'dolna': ('615D56', 'Slate', 0.96), 'srednia': ('757068', 'Slate', 0.95),
          'jasna': ('8C867D', 'Slate', 0.93), 'mech': ('3B5B33', 'Grass', 1.0), 'korzen': ('392F28', 'Ground', 0.95)})
DOWN = {J: M, M: D}
WET = G + 3.6             # up to here the stone is one tone (about 16%) darker


class Piece3(Piece):
    """Four stone tones and one green. Every key carries the height its darker foot ends at, one per block of rock, so
    the line steps at the joints; the faces are cut there after the hidden ones are gone. soil: the joints and the
    roots share one brown mesh (module b, else it would have six)."""
    soil = False
    cut = None

    def leaf(self, poly, edge):
        self.cut = None
        if poly:
            lo, hi = min(q[1] for q in poly), max(q[1] for q in poly)
            z, sl = (WET, 0.0) if edge else (WET + self.r.uniform(-0.7, 0.9), self.r.choice((-1, 1)) * self.r.uniform(0.08, 0.3))
            if hi < WET + 1.6:
                z, sl = 99.0, 0.0
            elif lo > WET - 1.0:
                z, sl = -99.0, 0.0
            self.cut = (z, sl)

    def tri(self, key, a, b, c, soft=False):
        if key in DOWN:
            key = (key, self.cut or (WET, None))
        if key == 'mech':                    # what grows stays inside the module's box
            lim = 9 if getattr(self, 'round', False) else X - 0.02
            a, b, c = (Vector((max(-lim, min(lim, q[0])), max(q[1], -4.45), q[2])) for q in (a, b, c))
        super().tri('korzen' if key == C and self.soil else key, a, b, c, soft)

    def ready(self):
        super().ready()
        out = []
        for key, t, keep in self.tris:
            if isinstance(key, str):
                out.append((key, t, keep))
                continue
            tone, (z, sl) = key
            if sl is None:                   # masonry: by whole stones
                out.append((DOWN[tone] if min(p.z for p in t) < z - 0.9 and max(p.z for p in t) < z + 1 else tone, t, keep))
                continue
            f = [p.z - z - sl * p.x for p in t]
            if max(f) < 0.35 or min(f) > -0.35:
                out.append((DOWN[tone] if max(f) < 0.35 else tone, t, keep))
                continue
            for s, k in ((1, tone), (-1, DOWN[tone])):
                q = []
                for p, w, u, v in zip(t, t[1:] + t[:1], f, f[1:] + f[:1]):
                    if u * s >= 0:
                        q.append(p)
                    if u * v < 0:
                        q.append(p + (w - p) * (u / (u - v)))
                out += [(k, (q[0], q[i], q[i + 1]), keep) for i in range(1, len(q) - 1)]
        self.tris = out

    def streaks(self, n, avoid=(), tops=(16.9, 16.5, 16.1, 15.7, 15.3)):
        """n dark runs from under the parapet down flat stretches of the rock, clear of the ivy (avoid: x ranges)."""
        found = []
        for i in range(-52, 53, 2):
            x = i / 10
            if any(a < x < b for a, b in avoid):
                continue
            for top in tops:
                for ln in (6.5, 5.5, 4.5, 3.6, 2.8, 2.1):
                    ok = True
                    for u in (-0.32, 0.32):
                        ys = [self.skin(x + u, top - ln * k / 8) for k in range(9)]
                        ok = ok and ys[0] < -YF - 0.2 and all(abs(y - ys[0] - (ys[8] - ys[0]) * k / 8) < 0.07 for k, y in enumerate(ys))
                    if ok:
                        found.append((ln - (17 - top) * 1.2 + self.r.uniform(0, 0.8), x, top, ln))
                        break
        done = []
        for _, x, top, ln in sorted(found, reverse=True):
            if len(done) < n and all(abs(x - o) > 1.5 for o in done):
                done.append(x)
                row, z = [], top                  # its head goes up to the edge it runs from
                while z < min(top + 1.2, RIM - 0.05) and abs(self.skin(x, z + 0.1) - self.skin(x, z)) < 0.12:
                    z += 0.1
                if z > top + 0.15:
                    row.append([(q, self.skin(q, z) - 0.05, z) for q in (x - 0.36, x + 0.36)])
                for t, w in ((0, 0.27), (0.4, 0.17), (1, 0.04)):
                    z, cx = top - ln * t, x + self.r.uniform(-0.06, 0.06)
                    row.append([(q, self.skin(q, z) - 0.05, z) for q in (cx - w, cx + w)])
                for a, b in zip(row, row[1:]):
                    self.quad(D, b[0], b[1], a[1], a[0])
        if len(done) < n:
            print('  only', len(done), 'streaks')

    def crack(self, pts, w=0.13):
        """Shallow crack: a dark sliver on the face through pts (x, z), from the slab's edge to nothing."""
        n = len(pts) - 1
        row = [[(x + s * w * (1 - 0.92 * i / n), self.skin(x + s * w, z) - 0.04, z) for s in (-1, 1)] for i, (x, z) in enumerate(pts)]
        for a, b in zip(row, row[1:]):
            a, b = (a, b) if a[0][2] > b[0][2] else (b, a)
            self.quad(C, b[0], b[1], a[1], a[0])

    def boulder(self, x, y, sx, sy, sz, key):
        """Rounded boulder half sunk in the ground: two rings and a small sloped crown."""
        r, n = self.r, 6
        an = [math.tau * (i + r.uniform(-0.2, 0.2)) / n for i in range(n)]
        rings = [[Vector((x + math.cos(a) * sx * k * r.uniform(0.9, 1.08), max(y + math.sin(a) * sy * k * r.uniform(0.9, 1.08), -YF - 2.95), z + (0 if j == 0 else r.uniform(-0.12, 0.12) * sz)))
                  for a in an] for j, (k, z) in enumerate(((1.0, G - 0.4), (1.05, G + sz * 0.45), (0.66, G + sz)))]
        for a, b in zip(rings, rings[1:]):
            for i in range(n):
                j = (i + 1) % n
                self.quad(key if b is rings[1] else {D: M, M: J}[key], a[i], a[j], b[j], b[i])
        self.fan({D: M, M: J}[key], rings[2])


def v3_a():
    p = Piece3(83)
    p.back()
    zs, half, w = 6.7, 3.0, 1.25
    under = (0.35, 0.05, 0.9, C)            # one dark wall of rock
    over = ('v', -2.3, -1.7, ('h', -3, 13.0, (1.9, 0.1, 0, M), (1.3, 0.1, 0.5, J), 0.3),
            ('v', 2.2, 1.6, ('h', 0, 14.6, (2.0, 0, 0, D), (1.6, 0, 0.5, J), -0.1), ('h', 3, 12.6, (2.0, -0.1, 0, J), (1.1, -0.1, 0, M), -0.25)))
    p.crag(('v', -4.6, -4.3, ends(-1, (0.1, 0.12, 0.05, 0.0)), ('v', 4.6, 4.3, ('h', 0, 10.6, under, over, 0.0), ends(1, (-0.1, -0.05, -0.1, 0.05)))), FOOT, 19.0)
    arch(p, 0.0, half, zs, w, -3.75, 11, True)
    p.boulder(-1.3, -2.8, 1.5, 1.0, 2.2, M)
    p.boulder(1.45, -3.0, 1.05, 0.8, 1.35, D)
    p.parapet()
    p.ready()
    p.tuft(-3.6, -3.5, 6.75, 0.8, 3)
    grass(p, [(5.2, -2.9, 0.9, 3), (-5.2, -2.9, 0.9, 3), (3.2, -2.8, 0.9, 3), (-3.0, -3.0, 0.9, 3)])
    foot(p, [(-3.4, 0.9), (3.9, 0.8), (0.3, 0.7)])
    p.crack([(1.3, 9.2), (0.9, 7.4), (1.25, 5.6), (1.0, 4.4)], 0.12)
    p.streaks(3, [(-4.6, -1.9), (3.1, 4.2)])
    p.ivy(-3.4, [(-0.7, 4.0, -0.2), (0.3, 7.0, 0.3), (1.2, 4.6, 0.5)], 24, key='mech')
    p.ivy(3.6, [(0, 3.4, 0.3)], 7, key='mech')
    return p


def liana(p, pts, w0, w1, seg):
    """Root hugging the face: a smooth curve through pts (x, z), its edges sunk in the stone, its ridge proud; it hangs
    straight where the stone steps back under it."""
    q = [pts[0], *pts, pts[-1]]
    line = []
    n = len(pts) - 1
    for i in range(seg + 1):
        u = i / seg * n
        k = min(int(u), n - 1)
        t = u - k
        a, b, c, d = q[k:k + 4]
        line.append(tuple(0.5 * (2 * b[m] + (c[m] - a[m]) * t + (2 * a[m] - 5 * b[m] + 4 * c[m] - d[m]) * t * t + (3 * b[m] - a[m] - 3 * c[m] + d[m]) * t ** 3) for m in (0, 1)))
    W = [w0 + (w1 - w0) * (i / seg) ** 1.3 for i in range(seg + 1)]
    # the face under the strand, eased so that it neither kinks nor dives into a joint
    y = [min(p.skin(x + dx * w, z + dz) for dx in (-0.8, 0, 0.8) for dz in (-0.45, 0, 0.45)) for (x, z), w in zip(line, W)]
    for _ in range(2):
        y = [min(y[i], (y[max(0, i - 1)] + y[min(seg, i + 1)]) / 2) for i in range(seg + 1)]
    y[0] += w0 * 0.9                          # out of the crack
    row = []
    for i, ((x, z), w) in enumerate(zip(line, W)):
        a, b = line[max(0, i - 1)], line[min(seg, i + 1)]
        l = math.dist(a, b)
        nx, nz = -(b[1] - a[1]) / l, (b[0] - a[0]) / l
        e = [min(max(p.skin(x + s * nx * w, z + s * nz * w), y[i]), y[i] + 0.7) + 0.08 for s in (-1, 1)]
        row.append(((x - nx * w, e[0], z - nz * w), (x - 0.15 * nx * w, y[i] - w * 0.95, z), (x + nx * w, e[1], z + nz * w)))
    for a, b in zip(row, row[1:]):
        p.quad('korzen', b[0], b[1], a[1], a[0]), p.quad('korzen', b[1], b[2], a[2], a[1])


def v3_b():
    p = Piece3(131)
    p.soil = True
    p.back()
    mid = ('v', -1.0, 0.1, ('h', -1, 13.6, ('v', -2.6, -2.9, (1.4, 0, 0, D), (1.55, 0.1, 0, J)), (1.2, 0.1, 0.5, M), 0.3),
           ('h', 1, 11.4, (1.2, 0, 0, D), ('v', 2.9, 2.2, (1.9, 0.1, 0.5, J), (1.2, -0.1, 0, M)), 0.35))
    p.crag(('v', -4.6, -4.4, ends(-1, (0.05, 0.1, 0.0, 0.05)), ('v', 4.5, 4.7, ('h', 0, 6.6, (0.5, 0, 0, C), mid, 0.1), ends(1, (-0.05, -0.1, -0.15, 0.0)))), FOOT, 19.0)
    y = -3.0
    zz = [FOOT, 1.9, 3.6, 5.2, 6.7, 8.0]
    for i, (a, b) in enumerate(zip(zz, zz[1:])):
        x0, x1, n = ((-2.6, 2.6, 3), (-2.6, 2.6, 4), (-2.6, 2.6, 3), (-2.6, 2.6, 4), (-2.6, 0.6, 2))[i]
        p.course(x0, x1, a, b, y - (0.16 if i == 0 else 0), n, (D, D, M) if i == 0 else (J, M, M))
        t = y - 0.12
        if i > 2:
            p.poly(('mech', J)[i == 3], [(x0, t, b - 0.05), (x1, t, b - 0.05), (x1, -1.4, b + 0.12), (x0, -1.4, b + 0.12)])
        if i == 4:
            p.poly(D, [(x1, t, a), (x1, -1.4, a), (x1, -1.4, b), (x1, t, b)])
        p.poly(C, [(x0, y - (0.16 if i == 0 else 0), a), (x1, y - (0.16 if i == 0 else 0), a), (x1, y, b), (x0, y, b)], True)
    # the left buttress has lost its cap and half of its top course
    buttress(p, -3.35, 1.0, 9.0, 2.75, 1.85, 5, 0)
    yt, x0, x1, xm = -YF - 1.88, -4.35, -2.35, -3.25
    top = [(x0, yt, 10.3), (-3.75, yt, 10.42), (xm, yt, 9.95), (xm, -1.2, 10.35), (x0, -1.2, 10.7)]
    p.poly(M, [(x0, yt, 9.0), (xm, yt, 9.0), top[2], top[1], top[0]])
    p.poly(C, [(xm, yt, 9.0), (xm, -1.2, 9.0), top[3], top[2]])
    p.poly(M, [(x0, -1.2, 9.0), (x0, yt, 9.0), top[0], top[4]])
    p.poly(J, top[-1:] + top[:-1])
    p.poly('mech', [(xm, yt, 9.0), (x1, yt, 8.95), (x1, -1.2, 9.2), (xm, -1.2, 9.2)])
    buttress(p, 3.3, 1.1, 8.0, 2.75, 1.75, 5)
    p.parapet(5, 4)
    p.ready()
    # the main root down the open joint of the rock (x = -1 + 1.1 z / 18), its fork, and one from the next joint
    liana(p, [(0.05, 17.3), (-0.3, 15.2), (-0.1, 12.8), (-0.75, 10.4), (-0.3, 7.8), (0.35, 6.2), (0.1, 4.3)], 0.44, 0.1, 11)
    liana(p, [(-0.2, 13.2), (-1.0, 11.4), (-1.25, 9.6), (-1.95, 7.6), (-1.8, 6.0)], 0.28, 0.08, 7)
    liana(p, [(2.4, 16.7), (2.55, 14.8), (2.1, 12.6), (2.2, 10.6), (1.65, 8.2)], 0.34, 0.08, 7)
    p.beard(-2.4, -1.2, 7.9, 0.8, 2)
    grass(p, [(-2.1, -2.7, 0.9, 3), (1.6, -2.7, 1.1, 5), (-2.7, -2.6, 0.8, 3), (3.6, -2.6, 0.8, 3), (5.2, -2.9, 0.9, 3), (-5.2, -2.9, 0.9, 3)], 15)
    foot(p, [(-2.0, 1.0), (1.4, 0.9)])
    p.streaks(3, [(-5.6, -3.9), (-0.6, 0.6), (1.9, 2.9), (3.4, 5.6)])
    p.ivy(4.4, [(-0.5, 5.4, -0.2), (0.4, 3.2, 0.1)], 18, key='mech')
    p.ivy(-4.6, [(0, 3.0, 0.2)], 8, key='mech')
    return p


def v3_c():
    p = Piece3(11)
    p.back()
    left = ('h', -1.5, 12.3, (2.45, 0.08, 0.3, J), (1.45, 0.05, 0, M), 0.22)
    right = ('h', 2.5, 5.6, (2.75, -0.1, 0, M), (1.75, 0.02, 0.35, J), -0.28)
    p.crag(('v', -4.75, -4.35, ends(-1, (0.1, 0.12, 0.05, 0.0)), ('v', 4.75, 4.5, ('v', 1.15, 0.2, left, right), ends(1, (-0.1, -0.05, -0.1, 0.05)))), FOOT, 19.0, chip=0.3)
    p.boulder(1.0, -3.6, 1.0, 0.75, 1.5, M)
    p.parapet()
    p.ready()
    p.crack([(-2.9, 11.45), (-2.5, 10.2), (-2.75, 9.0), (-2.2, 7.0), (-2.35, 5.8)], 0.15)
    p.crack([(3.3, 5.75), (3.0, 7.4), (3.3, 8.6), (3.0, 10.4)][::1], 0.13)
    p.beard(2.0, 4.2, 5.6, 0.8, 2)
    grass(p, [(-3.0, -3.0, 1.2, 5), (-0.7, -3.0, 0.9, 4), (3.2, -3.1, 1.1, 4), (1.9, -3.1, 0.9, 4), (-5.2, -2.9, 0.8, 3), (5.2, -2.6, 0.8, 3)])
    foot(p, [(-3.4, 1.0), (-0.9, 0.8), (3.5, 1.1), (5.0, 0.8)])
    p.streaks(3, [(1.4, 4.4), (-5.6, -3.2)])
    p.ivy(2.7, [(-0.7, 3.4, -0.3), (0.3, 6.6, 0.5), (1.2, 4.4, 0.2)], 32, key='mech')
    p.ivy(-4.4, [(-0.2, 2.6, 0.1), (0.7, 3.9, 0.3)], 13, key='mech')
    return p


def v3_n():
    p = Piece3(211)
    p.round = True
    r = p.r
    # a battered pier with bonded quoins, down into the ground on a splayed plinth
    zz = [3.7, 5.4, 7.3, 9.0, 10.9, 12.6, 14.4, 16.2]
    top = zz[-1]
    f = lambda z: (top - max(z, 2.0)) / (top - 2.0)
    HW = lambda z: 2.0 + 0.55 * f(z)
    FY = lambda z: -3.15 - 0.7 * f(z)
    g, o = 0.045, 0.1

    def skirt(a, b, e, key, c=0.0, splits=(-1, 1)):
        """One course round the front and both sides, e proud at its foot and c at its head."""
        A, B, ya, yb = HW(a) + e, HW(b) + c, FY(a) - e, FY(b) - c
        for k, (u, v) in enumerate(zip(splits, splits[1:])):
            j0, j1 = g if u > -1 else 0, g if v < 1 else 0
            p.poly(key(k), [(u * A + j0, ya, a), (v * A - j1, ya, a), (v * B - j1, yb, b), (u * B + j0, yb, b)])
        for s in (-1, 1):
            q = [(s * A, ya, a), (s * A, YB, a), (s * B, YB, b), (s * B, yb, b)]
            p.poly(key(2 if s > 0 else 0), q if s > 0 else q[::-1])
    skirt(FOOT, 3.3, 0.33, lambda k: (D, M, D)[k], 0.33, (-1, -0.3, 0.42, 1))
    skirt(3.3, 3.74, 0.33, lambda k: J, 0.08)
    for i, (a, b) in enumerate(zip(zz, zz[1:])):
        A, B, ya, yb = HW(a) + o, HW(b) + o, FY(a) - o, FY(b) - o
        long = 0.42 if i % 2 else 0.12
        cuts = [-1, -long, long + 0.1, 1]
        for u, v, key in zip(cuts, cuts[1:], (r.choice((J, M)), r.choice((M, D, M)), r.choice((M, J)))):
            j0, j1 = g if u > -1 else 0, g if v < 1 else 0
            p.poly(key, [(u * A + j0, ya, a + g), (v * A - j1, ya, a + g), (v * B - j1, yb, b - g), (u * B + j0, yb, b - g)])
        m = -0.4 if i % 2 else -1.5
        for s in (-1, 1):
            for y0a, y0b, y1, key in ((ya, yb, m - g, r.choice((J, M)) if s < 0 else M), (m + g, m + g, YB, D if s > 0 else M)):
                q = [(s * A, y0a, a + g), (s * A, y1, a + g), (s * B, y1, b - g), (s * B, y0b, b - g)]
                p.poly(key, q if s > 0 else q[::-1])
    ring = lambda z: [(x * (HW(z) + 0.07), y, z) for x, y in ((-1, YB), (-1, FY(z) - 0.07), (1, FY(z) - 0.07), (1, YB))]
    ra, rb, rf = ring(3.3), ring(top), [(x, y, FOOT) for x, y, _ in ring(3.3)]
    for i in range(3):
        p.poly(C, [ra[i], ra[i + 1], rb[i + 1], rb[i]], True)
    hw, fy = HW(2.0) + 0.27, FY(2.0) - 0.27
    p.poly(C, [(-hw, fy, FOOT), (hw, fy, FOOT), (hw, FY(3.3) - 0.27, 3.3), (-hw, FY(3.3) - 0.27, 3.3)], True)
    zc = RIM - 0.1
    lo = [(-2.3, YB, top), (-2.3, -3.5, top), (2.3, -3.5, top), (2.3, YB, top)]
    li = [(x, y, top + 0.35) for x, y, _ in lo]
    up = [(-1.8, YB, zc), (-1.8, -1.8, zc), (1.8, -1.8, zc), (1.8, YB, zc)]
    for i in range(3):
        k = (M, J, M)[i]
        p.poly(k, [lo[i], lo[i + 1], li[i + 1], li[i]]), p.poly(k, [li[i], li[i + 1], up[i + 1], up[i]])
    p.poly(C, [lo[0], lo[3], lo[2], lo[1]], True)
    p.poly(C, [(2.6, YB, FOOT), (-2.6, YB, FOOT), (-1.9, YB, 18.0), (1.9, YB, 18.0)], True)
    p.boulder(-2.75, -2.9, 1.0, 0.95, 1.5, M)
    p.boulder(3.0, -1.7, 0.75, 1.0, 1.1, D)
    post(p, RIM - 0.2)
    p.ready()
    foot(p, [(-1.2, 0.9), (0.4, 1.0), (1.9, 0.8)])
    p.tuft(-1.5, -3.2, top + 0.4, 0.9, 4)
    p.streaks(2, [(-3, -1.5), (0, 1.5)], (16.05,))
    p.ivy(0.9, [(-0.4, 3.6, -0.3), (0.4, 7.4, 0.4)], 24, key='mech')
    return p


MAKE = {'v1': {'a': v1_a, 'b': v1_b, 'naroznik': v1_n}, 'v2': {'a': v2_a, 'b': v2_b, 'naroznik': v2_n},
        'v3': {'a': v3_a, 'b': v3_b, 'c': v3_c, 'naroznik': v3_n}}


def export(v):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    lines, every = [], []
    kit.MATS.update(TONES[v == 'v3'])
    for name, make in MAKE[v].items():
        kit._matcache.clear()
        coll = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(coll)
        objs = make().build(coll)
        for o in objs:
            bm = bmesh.new()
            bm.from_mesh(o.data)
            bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0005)
            bm.to_mesh(o.data)
            bm.free()
        bpy.ops.object.select_all(action='DESELECT')
        for o in objs:
            o.select_set(True)
        bpy.context.view_layer.objects.active = objs[0]
        bpy.ops.export_scene.gltf(filepath=os.path.join(HERE, f'{v}_{name}.glb'), export_format='GLB', use_selection=True, export_yup=True)
        tris = sum(len(q.vertices) - 2 for o in objs for q in o.data.polygons)
        vs = [q.co for o in objs for q in o.data.vertices]
        ext = [(min(q[i] for q in vs), max(q[i] for q in vs)) for i in range(3)]
        bad = (' TRIS' if tris > LIMIT else '') + (' MESHES' if len(objs) > 5 else '') + (' FRONT' if ext[1][0] < -4.501 else '')
        if name != 'naroznik' and abs(ext[0][0] + X) + abs(ext[0][1] - X) > 0.002:
            bad += ' LEN'
        lines.append(f'{v}_{name}: {tris} tris (limit {LIMIT}), {len(objs)} meshes, box ' + ' '.join(f'{n} {a:.3f}..{b:.3f}' for n, (a, b) in zip('xyz', ext)) + (' !!' + bad if bad else ''))
        print(lines[-1], {o.name.split('__')[0][4:]: len(o.data.polygons) for o in objs})
        for o in objs:
            o.name = f'{name}_{o.name}'.split('.')[0]
            every.append((o, {'a': -11, 'b': 3, 'c': 17, 'naroznik': 28 if v == 'v3' else 14}[name]))
    bpy.ops.object.select_all(action='DESELECT')
    for o, x in every:
        o.location.x = x
        o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=os.path.join(HERE, f'{v}.glb'), export_format='GLB', use_selection=True, export_yup=True)
    open(os.path.join(HERE, f'budzet_{v}.txt'), 'w').write('\n'.join(lines) + '\n')


if __name__ == '__main__':
    for v in sys.argv[1:] or list(MAKE):
        export(v)
