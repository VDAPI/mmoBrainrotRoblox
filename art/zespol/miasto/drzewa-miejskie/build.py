"""miasto.drzewa-miejskie (R21): low-poly town trees and bushes, prefix drz_, 1 unit = 1 stud, front -Y, pivot = foot.
  python3 build.py [v1 v2 v3]        vN_*.glb and their lines in budzet.txt (default: v3)
v1: crowns of big faceted clumps on visible limbs. v2: crowns of flat ragged pads in layers (willow: torn curtains).
v3: v1 with a two-stemmed birch and an S-shaped oak b from v2, tone by clump, flat bushes, blossom in clusters.
Every clump is closed and star-shaped; its faces hidden inside another clump are dropped, so the budget goes to the outside."""
import bpy, bmesh, math, os, random, sys
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
COL = {
    'kora': '#4B3A35', 'kora_jasna': '#BDB6A6', 'kora_plamy': '#2E2A28',
    'dab_jasny': '#5E7D43', 'dab_sredni': '#456537', 'dab_ciemny': '#2E4729',
    'wierzba_jasna': '#7F8E4E', 'wierzba_srednia': '#5F7440', 'wierzba_ciemna': '#405331',
    'brzoza_jasna': '#81914F', 'brzoza_ciemna': '#566F3A',
    'jablon_jasna': '#5A7E43', 'jablon_ciemna': '#3A5A30', 'jablka': '#A8402F',
    'krzak_jasny': '#58743F', 'krzak_ciemny': '#37512E', 'krzak_kwitnacy': '#48653A', 'kwiaty': '#B98E98',
}
COL3 = {    # v3: the tones lie further apart, the pink a tone duller
    'dab_jasny': '#6C8A49', 'dab_sredni': '#476638', 'dab_ciemny': '#2A4227',
    'wierzba_jasna': '#879352', 'wierzba_srednia': '#62763F', 'wierzba_ciemna': '#3B4E2E',
    'brzoza_jasna': '#889653', 'brzoza_ciemna': '#526B38',
    'jablon_jasna': '#688A4A', 'jablon_ciemna': '#365530',
    'krzak_jasny': '#667F47', 'krzak_ciemny': '#344D2D', 'kwiaty': '#98727D',
}
OAK = ('dab_jasny', 'dab_sredni', 'dab_ciemny')
WIL = ('wierzba_jasna', 'wierzba_srednia', 'wierzba_ciemna')
BIR = ('brzoza_jasna', 'brzoza_ciemna', 'brzoza_ciemna')
APP = ('jablon_jasna', 'jablon_ciemna', 'jablon_ciemna')
BSH = ('krzak_jasny', 'krzak_ciemny', 'krzak_ciemny')
FLO = ('krzak_kwitnacy',) * 3


def srgb(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)


def V(*a):
    return Vector(a)


class Tree:
    def __init__(self, seed):
        self.rng = random.Random(seed)
        self.f = {}         # colour key -> triangles
        self.clumps = []    # (centre, triangles, tones, bias, hollow)

    def tri(self, key, a, b, c):
        self.f.setdefault(key, []).append((Vector(a), Vector(b), Vector(c)))

    def quad(self, key, a, b, c, d):
        self.tri(key, a, b, c)
        self.tri(key, a, c, d)

    # --- wood
    def trunk(self, key, rings, n=8, roots=(2.1, 1.0), a0=0.0, depth=0.5, cap=False):
        """rings: [(x, y, z, r)] from the ground up; below the first one a star of roots that dives into the ground."""
        r = self.rng
        A = [a0 + 2 * math.pi * k / n for k in range(n)]
        self.rings = rings
        x, y, z, _ = rings[0]
        L = [[V(x + rr * math.cos(a), y + rr * math.sin(a), -depth) for a, rr in ((a, roots[k % 2] * r.uniform(0.85, 1.15)) for k, a in enumerate(A))]]
        for i, (x, y, z, rad) in enumerate(rings):
            L.append([V(x + rad * (1 + 0.1 * (-1) ** k * (i == 0)) * math.cos(a + 0.16 * i), y + rad * math.sin(a + 0.16 * i), z) for k, a in enumerate(A)])
        for p, q in zip(L, L[1:]):
            for k in range(n):
                self.quad(key, p[k], p[(k + 1) % n], q[(k + 1) % n], q[k])
        if cap:
            for k in range(n):
                self.tri(key, L[-1][k], L[-1][(k + 1) % n], V(x, y, z + rad * 0.5))
        return L[1:]

    def axis(self, z):
        """point on the trunk's axis at height z"""
        for p, q in zip(self.rings, self.rings[1:]):
            if z <= q[2]:
                f = max(0, (z - p[2]) / (q[2] - p[2]))
                return (p[0] + (q[0] - p[0]) * f, p[1] + (q[1] - p[1]) * f, z)

    def limb(self, key, pts, n=4):
        """pts: [((x, y, z), r)]; open ends: both sit in other pieces. r = 0 ends in a point."""
        P = [Vector(p) for p, _ in pts]
        rings = []
        for i, (p, r) in enumerate(pts):
            d = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()
            u = d.cross(V(0, 0, 1) if abs(d.z) < 0.95 else V(0, 1, 0)).normalized()
            w = d.cross(u)
            rings.append([P[i] + (u * math.cos(a) + w * math.sin(a)) * r for a in (2 * math.pi * k / n + 0.4 for k in range(n))])
        for i, (p, q) in enumerate(zip(rings, rings[1:])):
            for k in range(n):
                a, b = p[k], p[(k + 1) % n]
                if pts[i + 1][1] == 0:
                    self.tri(key, a, b, P[i + 1])
                else:
                    self.quad(key, a, b, q[(k + 1) % n], q[k])
        return rings

    # --- leaves
    def blob(self, c, s, tones, bias=0.0, under=0.72, n=8, jit=0.15, tilt=0.0, lean=0.0, foot=0.0):
        """Rounded clump of 6 n big facets: three staggered jittered rings and two poles."""
        r = self.rng
        R = Matrix.Rotation(lean, 3, 'Z') @ Matrix.Rotation(tilt, 3, 'Y')
        c, ph, J = Vector(c), r.uniform(0, 6.28), lambda: r.uniform(1 - jit, 1 + jit)
        def at(el, a, k):
            z = math.sin(el)
            return c + R @ V(k * s[0] * math.cos(el) * math.cos(a), k * s[1] * math.cos(el) * math.sin(a), k * s[2] * z * (under if z < 0 else 1))
        L = [[at(math.radians(el + r.uniform(-7, 7)), ph + 2 * math.pi * (k + 0.5 * (i % 2) + r.uniform(-0.17, 0.17)) / n, J() * (1.04 if i == 1 else 1)) for k in range(n)]
             for i, el in enumerate((-38, 4, 47))]
        if foot:        # uneven lower edge: every other corner of the lowest ring lifted
            for k in range(n):
                L[0][k].z += foot * (r.uniform(0.6, 1.1) if k % 2 else r.uniform(-0.3, 0.2))
        lo, hi = at(-1.571, 0, 0.95), at(1.45, r.uniform(0, 6), J())
        T = []
        for k in range(n):
            m = (k + 1) % n
            T += [(L[0][m], L[0][k], lo), (L[2][k], L[2][m], hi)]
            T += [(L[0][k], L[0][m], L[1][k]), (L[0][m], L[1][m], L[1][k])]
            T += [(L[1][k], L[1][m], L[2][m]), (L[1][k], L[2][m], L[2][k])]
        self.clumps.append((c, T, tones, bias))

    def pad(self, c, r0, h, tones, n=11, tilt=0.0, lean=0.0, sy=1.0, bias=0.0, ragged=0.24, belly=0.45):
        """Flat ragged clump: a toothed rim, a raised shoulder and top, a shallow dark belly."""
        r = self.rng
        R = Matrix.Rotation(lean, 3, 'Z') @ Matrix.Rotation(tilt, 3, 'Y')
        c = Vector(c)
        ph = r.uniform(0, 6.28)
        rim, sh = [], []
        for k in range(n):
            a = ph + 2 * math.pi * (k + r.uniform(-0.2, 0.2)) / n
            q = r0 * (1 - ragged * (k % 2) + r.uniform(-0.1, 0.08))
            rim.append(c + R @ V(q * math.cos(a), q * sy * math.sin(a), r.uniform(-0.22, 0.04) * h - (0.12 * h if k % 2 == 0 else -0.08 * h)))
            q = r0 * r.uniform(0.58, 0.7)
            sh.append(c + R @ V(q * math.cos(a + 0.12), q * sy * math.sin(a + 0.12), h * r.uniform(0.66, 0.86)))
        top = c + R @ V(r.uniform(-0.15, 0.15) * r0, r.uniform(-0.15, 0.15) * r0, h)
        bot = c + R @ V(0, 0, -belly * h)
        T = []
        for k in range(n):
            m = (k + 1) % n
            T += [(rim[k], rim[m], sh[m]), (rim[k], sh[m], sh[k]), (sh[k], sh[m], top), (rim[m], rim[k], bot)]
        self.clumps.append((c + R @ V(0, 0, 0.12 * h), T, tones, bias))

    def curtain(self, c, a0, a1, r, z, tones, cols=3, jag=2.1):
        """Hanging sheet of willow twigs round (c), from angle a0 to a1: (radius, height) rows `r`, `z` top to bottom;
        folded like cloth, its lower edge torn, a dark back inside it."""
        g = self.rng
        f = g.choice((0, 1))
        P, Q = [], []
        for i in range(3):
            p, q = [], []
            for k in range(cols + 1):
                a = (a0 + a1) / 2 + (a1 - a0) * ((k + g.uniform(-0.12, 0.12) * (0 < k < cols)) / cols - 0.5) * (1, 1, 0.8)[i]
                e = 0.88 if k in (0, cols) else 1.0      # the sheet curls in at its sides
                fold = 1 + (0.06 if (k + f) % 2 else -0.05) * (i > 0)
                zz = z[i] + g.uniform(-0.2, 0.2) * (i > 0) + (jag * g.uniform(0.7, 1.2) * ((k + f) % 2 == 0) if i == 2 else 0)
                p.append(V(c[0] + r[i] * e * fold * math.cos(a), c[1] + r[i] * e * fold * math.sin(a), zz))
                d = r[i] * e - 0.75
                q.append(V(c[0] + d * math.cos(a), c[1] + d * math.sin(a), zz - 0.3))
            P.append(p)
            Q.append(q)
        for i in range(2):
            for k in range(cols):
                self.quad(tones[0] if (k + f) % 2 else tones[1], P[i + 1][k], P[i + 1][k + 1], P[i][k + 1], P[i][k])
                lo, hi = (Q[1], Q[0]) if i == 0 else (P[2], Q[1])
                self.quad(tones[2], lo[k + 1], lo[k], hi[k], hi[k + 1])
        for k, s in ((0, 1), (cols, -1)):
            for t in ((P[0][k], Q[0][k], Q[1][k]), (P[0][k], Q[1][k], P[1][k]), (P[1][k], Q[1][k], P[2][k])):
                self.tri(tones[2], *(t if s > 0 else t[::-1]))

    def cascade(self, pts, tones, turn=0.0, blunt=0.0):
        """Hanging lock of leaves: pts [((x, y, z), half width, thickness)], ends in a point; a ridge outside, flat back."""
        P = [Vector(p) for p, _, _ in pts]
        start = {k: len(v) for k, v in self.f.items()}
        out = Matrix.Rotation(turn, 3, 'Z') @ V(P[-1].x - P[0].x, P[-1].y - P[0].y, 0).normalized()
        side = V(-out.y, out.x, 0)
        rings = []
        for i, (p, w, t) in enumerate(pts[:-1]):
            d = (P[i + 1] - P[max(i - 1, 0)]).normalized()
            nrm = side.cross(d).normalized()
            if nrm.dot(out + V(0, 0, 0.7)) < 0:
                nrm = -nrm
            j = self.rng.uniform(-0.3, 0.3)
            rings.append([P[i] - side * w, P[i] + side * w, P[i] + nrm * t + side * (w * j)])
        for f in (rings[0], rings[0][::-1]):
            if (f[1] - f[0]).cross(f[2] - f[0]).dot(P[1] - P[0]) < 0:
                self.tri(tones[2], *f)
        for i, r in enumerate(rings):
            last = i + 1 == len(rings)
            nx = P[-1] if last else sum(rings[i + 1], V(0, 0, 0)) / 3
            ref = (sum(r, V(0, 0, 0)) / 3 + nx) / 2
            if last and blunt:      # torn end: a short slanted edge instead of a point
                e = [P[-1] - side * blunt, P[-1] + side * blunt]
                e[self.rng.randrange(2)].z += blunt * self.rng.uniform(0.9, 1.6)
                for key, f in ((tones[2], (r[0], r[1], e[1])), (tones[2], (r[0], e[1], e[0])), (tones[(1 + i) % 2], (r[1], r[2], e[1])),
                               (tones[i % 2], (r[2], r[0], e[0])), (tones[i % 2], (r[2], e[0], e[1]))):
                    n = (f[1] - f[0]).cross(f[2] - f[0])
                    self.tri(key, *(f if n.dot(sum(f, V(0, 0, 0)) / 3 - ref) > 0 else f[::-1]))
                continue
            for k in range(3):
                a, b = r[k], r[(k + 1) % 3]
                key = tones[2] if k == 0 else tones[(k + i) % 2]
                q = None if last else rings[i + 1]
                for f in ([(a, b, P[-1])] if last else [(a, b, q[(k + 1) % 3]), (a, q[(k + 1) % 3], q[k])]):
                    n = (f[1] - f[0]).cross(f[2] - f[0])
                    self.tri(key, *(f if n.dot(sum(f, V(0, 0, 0)) / 3 - ref) > 0 else f[::-1]))

        if blunt:       # closed piece: let bmesh turn every face outwards (long twisted quads fool the test above)
            new = [(k, i) for k in self.f for i in range(start.get(k, 0), len(self.f[k]))]
            bm = bmesh.new()
            vs = {}

            def vert(v):
                k = tuple(round(x, 4) for x in v)
                if k not in vs:
                    vs[k] = bm.verts.new(v)
                return vs[k]
            fs = [bm.faces.new([vert(v) for v in self.f[k][i]]) for k, i in new]
            assert all(len(e.link_faces) == 2 for e in bm.edges)
            bmesh.ops.recalc_face_normals(bm, faces=fs)
            for (k, i), f in zip(new, fs):
                self.f[k][i] = tuple(v.co.copy() for v in f.verts)
            bm.free()

    def fruit(self, key, p, r, h=None):
        p, h = Vector(p), h or r
        E = [p + V(r * math.cos(a), r * math.sin(a), 0) for a in (0.3, 0.3 + 2.094, 0.3 + 4.188)]
        for k in range(3):
            self.tri(key, E[k], E[(k + 1) % 3], p + V(0, 0, h))
            self.tri(key, E[(k + 1) % 3], E[k], p - V(0, 0, r))

    def surface(self, rnd, zmin, zmax, up=-0.2):
        """Random point and normal on the visible leaves."""
        while True:
            c, T, _, _ = rnd.choice(self.clumps)
            a, b, d = rnd.choice(T)
            m = (a + b + d) / 3
            n = (b - a).cross(d - a).normalized()
            if zmin < m.z < zmax and n.z > up and not any(o[0] is not c and self.inside(o, m) for o in self.clumps):
                return m, n

    @staticmethod
    def inside(cl, p, eps=0.03):
        c, T = cl[0], cl[1]
        d = p - c
        if d.length < 1e-4:
            return True
        vs, fs = [], []
        for t in T:
            fs.append(tuple(range(len(vs), len(vs) + 3)))
            vs += t
        bvh = getattr(Tree, '_c', {}).get(id(T)) or BVHTree.FromPolygons(vs, fs)
        Tree._c = {**getattr(Tree, '_c', {}), id(T): bvh}
        hit = bvh.ray_cast(c, d.normalized())
        return hit[3] is not None and hit[3] > d.length + eps

    def finish(self, ground=None):
        for i, (c, T, tones, bias) in enumerate(self.clumps):
            for f in T:
                m = sum(f, V(0, 0, 0)) / 3
                pts = [m] + [m * 0.06 + v * 0.94 for v in f] + [(f[k] + f[(k + 1) % 3]) / 2 * 0.94 + m * 0.06 for k in range(3)]
                if ground is not None and all(v.z < ground for v in f):
                    continue
                if all(any(j != i and self.inside(o, p) for j, o in enumerate(self.clumps)) for p in pts):
                    continue
                nz = (f[1] - f[0]).cross(f[2] - f[0]).normalized().z + bias + self.rng.uniform(-0.13, 0.13)
                self.tri(tones[0] if nz > 0.42 else tones[2] if nz < -0.22 else tones[1], *f)
        self.clumps = []
        return self

    def build(self, name):
        root = bpy.data.objects.new('drz_' + name, None)
        bpy.context.scene.collection.objects.link(root)
        out = []
        for key, T in self.f.items():
            bm = bmesh.new()
            for t in T:
                bm.faces.new([bm.verts.new(v) for v in t])
            bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
            me = bpy.data.meshes.new(f'drz_{name}_{key}__' + ('Wood' if key.startswith('kora') else 'SmoothPlastic'))
            bm.to_mesh(me)
            bm.free()
            m = bpy.data.materials.get(key)
            if not m:
                m = bpy.data.materials.new(key)
                m.use_nodes = True
                p = m.node_tree.nodes['Principled BSDF']
                p.inputs['Base Color'].default_value = (*srgb(COL[key]), 1)
                p.inputs['Roughness'].default_value = 1.0
                p.inputs['Specular IOR Level'].default_value = 0.0     # leaves without a sheen
                m.use_backface_culling = True
            me.materials.append(m)
            o = bpy.data.objects.new(me.name, me)
            o.parent = root
            bpy.context.scene.collection.objects.link(o)
            out.append(o)
        return root, out


def P(a, r, z, c=(0, 0)):
    a = math.radians(a)
    return (c[0] + r * math.cos(a), c[1] + r * math.sin(a), z)


# ---------------------------------------------------------------- v1: faceted clumps
def v1_dab_a():
    """broad old oak: short thick trunk, five limbs that rise and spread, low wide crown with gaps that show wood"""
    t = Tree(11)
    t.trunk('kora', [(0, 0, 0.9, 0.98), (0.22, 0.1, 2.5, 0.78), (0.05, 0.15, 4.2, 0.86), (0, 0.1, 5.0, 0.55)], 7, (1.95, 1.0), cap=True)
    for a, r, z in ((15, 3.5, 7.2), (92, 3.0, 8.2), (168, 3.6, 7.0), (232, 3.0, 7.6), (300, 2.8, 8.4)):
        t.limb('kora', [(P(a, 0.25, 3.5), 0.42), (P(a, r * 0.5, 5.3), 0.32), (P(a, r * 0.92, z), 0.18)], 3)
    for a, r, z, s, h in ((15, 3.5, 7.7, 2.5, 2.1), (168, 3.6, 7.3, 2.4, 1.95), (232, 3.2, 8.3, 2.5, 2.1), (300, 2.9, 8.9, 2.4, 2.0), (92, 3.0, 8.9, 2.6, 2.2)):
        t.blob(P(a, r, z), (s, s, h), OAK)
    t.blob((-1.0, 0.5, 10.6), (2.7, 2.6, 2.2), OAK, bias=0.08)
    t.blob((1.5, 0.2, 10.4), (2.1, 2.2, 1.8), OAK, bias=0.08)
    return t.finish()


def v1_dab_b():
    """taller oak: a leaning trunk that forks low, the crown in storeys, the lowest arm out to the left"""
    t = Tree(23)
    t.trunk('kora', [(0, 0, 1.0, 0.85), (0.35, 0, 3.2, 0.68), (0.75, 0.1, 5.6, 0.6), (0.6, 0.1, 9.6, 0.34)], 8, (1.7, 0.85))
    t.limb('kora', [((0.2, 0, 2.6), 0.5), ((-1.5, -0.3, 4.5), 0.38), ((-2.4, -0.5, 6.9), 0.24)], 5)
    t.limb('kora', [((0.7, 0, 5.2), 0.36), ((2.2, 0.6, 6.7), 0.26), ((2.7, 0.8, 8.8), 0.16)])
    t.blob((-2.7, -0.6, 7.2), (2.3, 2.2, 1.8), OAK)
    t.blob((-1.3, 0.6, 8.9), (2.0, 2.0, 1.7), OAK)
    t.blob((2.7, 0.8, 8.8), (2.25, 2.2, 1.9), OAK)
    t.blob((1.0, -1.4, 9.9), (2.3, 2.2, 1.9), OAK)
    t.blob((-0.2, 1.3, 11.0), (2.3, 2.2, 2.0), OAK)
    t.blob((0.8, 0.1, 12.5), (2.1, 2.1, 1.9), OAK, bias=0.08)
    return t.finish()


def v1_wierzba():
    """willow leaning to the water (-Y): a low uneven crown of three clumps, locks of twigs of different length under
    each, open to the trunk on one side"""
    t = Tree(37)
    t.trunk('kora', [(0, 0.3, 0.9, 0.95), (0.25, 0, 2.8, 0.75), (0.1, -0.6, 4.9, 0.78), (0, -1.0, 7.4, 0.4)], 7, (1.9, 0.95))
    t.limb('kora', [((0.1, -0.4, 3.9), 0.38), ((1.7, -1.0, 6.2), 0.28), ((2.1, -1.2, 9.2), 0.16)])
    t.limb('kora', [((0, -0.4, 4.1), 0.38), ((-1.6, 0.2, 6.0), 0.28), ((-2.1, 0.3, 8.3), 0.16)])
    t.blob((-2.0, 0.2, 8.5), (2.6, 2.4, 1.8), WIL, bias=0.08, under=0.55)
    t.blob((1.5, -1.2, 9.6), (2.8, 2.6, 2.0), WIL, bias=0.08, under=0.55)
    t.blob((0.3, -2.9, 8.2), (2.1, 1.8, 1.5), WIL, bias=0.08, under=0.55)
    R = t.rng
    A, B, C = (0.3, -2.9), (1.5, -1.2), (-2.0, 0.2)     # the three clumps of the crown
    for (x, y), a, r, z0, z1, w in (
            (A, -128, 2.0, 8.4, 2.4, 0.8), (A, -100, 2.2, 8.4, 0.5, 0.95), (A, -72, 1.9, 8.4, 3.1, 0.75), (A, -48, 2.3, 8.3, 1.2, 0.85),
            (B, -30, 2.9, 9.4, 3.0, 0.85), (B, -2, 3.0, 9.6, 0.9, 0.95), (B, 28, 2.8, 9.6, 3.9, 0.85), (B, 58, 2.8, 9.6, 1.7, 0.9), (B, 98, 2.4, 9.5, 3.2, 0.9),
            (C, 72, 2.2, 8.4, 1.9, 0.85), (C, 104, 2.5, 8.4, 3.4, 0.8), (C, 134, 2.6, 8.4, 0.9, 0.9), (C, 162, 2.6, 8.5, 3.0, 0.8), (C, 190, 2.7, 8.5, 1.2, 0.95), (C, 220, 2.6, 8.4, 2.9, 0.8), (C, 246, 2.2, 8.3, 0.8, 0.85)):
        q = lambda f, z: P(a, r * f, z, (x, y))
        zm = z0 + (z1 - z0) * R.uniform(0.36, 0.5)
        t.cascade([(q(0.6, z0 + 0.35), w * 0.9, 0.45), (q(1.07, zm), w, 0.6), (q(1.02 + R.uniform(-.08, .08), z1), 0, 0)], WIL, R.uniform(-0.4, 0.4))
    return t.finish()


def spots(t, rings, n, seed):
    """dark scars lying flat on a pale stem (its rings of points): each a pair of triangles wrapped round one edge"""
    r = random.Random(seed)
    m = len(rings[0])
    lo, hi = min(v.z for v in rings[0]) + 0.3, rings[-1][0].z
    for i in range(n):
        z, k = lo + (hi - lo) * (i + r.uniform(0.1, 0.9)) / n, (i * 2 + r.randrange(2)) % m
        for p, q in zip(rings, rings[1:]):
            def at(k, z):
                a, b = p[k % m], q[k % m]
                return a + (b - a) * ((z - a.z) / (b.z - a.z))
            if not p[k].z <= z < q[k].z:
                continue
            h, f = r.uniform(0.13, 0.25), r.uniform(0.55, 1.0)
            for s in (-1, 1):
                a, b = at(k, z - h), at(k, z + h)
                e = a.lerp(b, 0.5).lerp(at(k + s, z), f)
                T = (a, e, b) if s > 0 else (a, b, e)
                nn = (T[1] - T[0]).cross(T[2] - T[0]).normalized() * 0.025
                t.tri('kora_plamy', *(v + nn for v in T))


def v1_brzoza():
    """birch: slim pale trunk with dark scars and a dark foot, narrow crown of upright clumps climbing round it"""
    t = Tree(51)
    rings = [(0, 0, 0.8, 0.5), (0.18, 0, 3.4, 0.42), (0.1, 0.1, 6.4, 0.36), (-0.12, 0.05, 9.5, 0.27), (-0.1, 0, 12, 0.16)]
    L = t.trunk('kora_jasna', rings, 6, (0.95, 0.55))
    spots(t, L[:4], 14, 5)
    for a, z in ((200, 5.4), (20, 6.6), (110, 7.4)):
        t.limb('kora_jasna', [(t.axis(z - 1.2), 0.17), (P(a, 1.4, z + 1.6), 0.09)], 3)
    for a, r, z, s, h in ((200, 1.6, 6.9, 1.5, 1.7), (20, 1.6, 8.1, 1.55, 1.8), (110, 1.25, 9.4, 1.5, 1.9), (290, 1.2, 9.7, 1.5, 1.9), (200, 1.0, 10.6, 1.35, 1.7)):
        t.blob(P(a, r, z), (s * 1.08, s * 0.95, h * 0.95), BIR, under=0.9, n=7, tilt=0.35, lean=math.radians(a), jit=0.17)
    t.blob((0.0, 0, 12.4), (1.35, 1.35, 2.0), BIR, under=0.9, n=7, bias=0.08)
    return t.finish()


def v1_jablon_b():
    """apple tree b: two stems from one root, an open crown of three masses at different heights, a few apples"""
    t = Tree(67)
    t.trunk('kora', [(0, 0, 0.6, 0.62), (0.05, 0, 1.6, 0.56), (0.05, 0, 2.2, 0.35)], 7, (1.3, 0.65), cap=True)
    t.limb('kora', [((0, 0, 1.2), 0.42), ((-1.1, 0.1, 2.9), 0.32), ((-1.6, 0.2, 5.6), 0.18)], 5)
    t.limb('kora', [((0, 0, 1.2), 0.4), ((1.0, -0.2, 3.0), 0.3), ((2.0, -0.4, 5.0), 0.16)], 5)
    t.limb('kora', [((0.6, -0.1, 2.4), 0.24), ((0.5, 1.1, 5.4), 0.14)], 3)
    t.blob((-1.7, 0.1, 6.0), (2.05, 1.95, 1.75), APP)
    t.blob((2.0, -0.5, 5.3), (1.9, 1.85, 1.55), APP)
    t.blob((0.5, 1.2, 5.7), (1.9, 1.8, 1.6), APP)
    t.blob((0.2, -0.1, 7.1), (1.8, 1.7, 1.45), APP, bias=0.1)
    r = random.Random(4)
    pick = []
    while len(pick) < 9:
        m, n = t.surface(r, 4.0, 7.2, -0.6)
        if n.z < 0.5 and all((m - q).length > 1.3 for q in pick):
            pick.append(m)
            t.fruit('jablka', m + n * 0.1, 0.24)
    return t.finish()


def v1_krzak_a():
    t = Tree(71)
    t.blob((-0.45, 0.1, 1.35), (1.6, 1.5, 1.6), BSH, under=1.0, jit=0.11, n=8)
    t.blob((1.05, -0.45, 0.95), (1.1, 1.05, 1.05), BSH, under=1.0, jit=0.11, n=7)
    t.blob((0.5, 0.95, 0.9), (1.1, 1.0, 1.15), BSH, under=1.0, jit=0.11, n=7)
    return t.finish(ground=0.12)


def flower(t, m, n, s, a):
    """open five-petal rosette reduced to a flat three-sided pyramid"""
    u = n.orthogonal().normalized()
    w = n.cross(u)
    E = [m + n * 0.02 + (u * math.cos(a + k * 2.094) + w * math.sin(a + k * 2.094)) * s for k in range(3)]
    for k in range(3):
        t.tri('kwiaty', E[k], E[(k + 1) % 3], m + n * s * 0.75)


def bloom(t, n, seed, lo, hi, gap, size):
    r = random.Random(seed)
    pick, tries = [], 0
    while len(pick) < n and tries < 4000:
        tries += 1
        m, nn = t.surface(r, lo, hi, 0.0)
        if all((m - q).length > gap for q in pick):
            pick.append(m)
            flower(t, m, nn, size * r.uniform(0.85, 1.15), r.uniform(0, 6))


def v1_krzak_b():
    t = Tree(83)
    t.blob((-0.3, 0, 1.25), (1.45, 1.35, 1.45), FLO, under=1.0, n=8)
    t.blob((0.95, -0.2, 0.85), (1.0, 1.05, 1.0), FLO, under=1.0, jit=0.11, n=6)
    bloom(t, 13, 3, 0.55, 3, 0.62, 0.27)
    return t.finish(ground=0.12)


# ---------------------------------------------------------------- v2: flat ragged pads in layers
def v2_dab_a():
    t = Tree(111)
    t.trunk('kora', [(0, 0, 0.9, 0.98), (0.3, 0, 2.6, 0.76), (0, 0.1, 4.6, 0.74), (-0.35, 0.1, 7.6, 0.45), (-0.2, 0, 9.8, 0.2)], 7, (1.95, 1.0))
    pads = ((200, 3.4, 6.0, 2.9, 1.5), (20, 3.4, 7.0, 2.9, 1.5), (285, 2.5, 8.2, 2.7, 1.4), (110, 2.4, 8.9, 2.8, 1.4))
    for a, r, z, s, h in pads:
        t.limb('kora', [(t.axis(z - 2.7), 0.36), (P(a, r * 0.55, z - 1.0), 0.25), (P(a, r, z - 0.1), 0.13)])
        t.pad(P(a, r, z), s, h, OAK, tilt=0.13, lean=math.radians(a))
    t.pad((-0.2, 0, 10.3), 3.1, 1.9, OAK, bias=0.05)
    return t.finish()


def v2_dab_b():
    """wind-shaped: the pads step up to one side"""
    t = Tree(123)
    t.trunk('kora', [(0, 0, 1.0, 0.85), (-0.5, 0, 3.0, 0.66), (-0.2, 0, 5.4, 0.58), (0.7, 0, 8.2, 0.42), (1.2, 0, 11.2, 0.2)], 7, (1.7, 0.85))
    for a, r, z, s, h, c in ((180, 2.8, 5.8, 2.6, 1.5, (-0.3, 0)), (-20, 2.7, 7.4, 2.75, 1.6, (0.3, 0)), (150, 2.0, 8.7, 2.7, 1.6, (0.7, 0)), (-75, 1.6, 10.3, 2.6, 1.5, (1.0, 0))):
        t.limb('kora', [(t.axis(z - 2.2), 0.32), (P(a, r * 0.55, z - 0.8, c), 0.22), (P(a, r, z - 0.1, c), 0.12)])
        t.pad(P(a, r, z, c), s, h, OAK, tilt=0.12, lean=math.radians(a))
    t.pad((1.0, 0.3, 11.9), 2.5, 2.0, OAK, bias=0.05)
    return t.finish()


def v2_wierzba():
    """folded torn curtains hung at different heights round a leaning trunk, gaps between them down to the trunk"""
    t = Tree(137)
    t.trunk('kora', [(0, 0.4, 0.9, 0.95), (-0.3, 0.1, 2.8, 0.75), (0, -0.5, 5.2, 0.7), (0.3, -0.8, 8.6, 0.35)], 7, (1.9, 0.95))
    c = (0.2, -0.7)
    for a0, a1, r, z in ((-146, -108, (2.0, 4.3, 4.5), (8.9, 7.1, 0.5)), (-106, -72, (2.0, 3.8, 4.0), (9.0, 7.7, 2.6)), (-66, -34, (2.0, 4.6, 4.9), (9.2, 7.6, 0.9)),
                         (-28, 6, (2.0, 4.3, 4.6), (9.3, 8.0, 3.2)), (22, 58, (1.9, 4.2, 4.5), (9.1, 7.5, 1.4)), (70, 104, (1.9, 3.8, 4.0), (8.9, 7.4, 3.0)),
                         (108, 146, (1.9, 4.2, 4.5), (8.7, 7.0, 0.9)), (162, 198, (1.9, 4.6, 4.9), (8.7, 6.9, 1.8))):
        t.curtain(c, math.radians(a0), math.radians(a1), r, z, WIL)
    for a, z in ((-30, 8.3), (95, 7.9), (195, 7.6)):
        t.limb('kora', [(t.axis(z - 3.4), 0.3), (P(a, 2.4, z, c), 0.15)], 3)
    t.pad((-0.4, -0.7, 8.9), 3.1, 1.9, WIL, n=10, bias=0.05)
    t.pad((0.9, -0.9, 10.3), 2.0, 1.5, WIL, n=9, bias=0.05)
    return t.finish()


def v2_brzoza():
    """two stems from one foot, a slim crown of small flat pads one over another"""
    t = Tree(151)
    A = [(0, 0, 0.8, 0.46), (0.3, 0, 3.4, 0.38), (0.55, 0, 7.0, 0.32), (0.4, 0, 12.6, 0.13)]
    A = t.trunk('kora_jasna', A, 6, (0.95, 0.55))
    B = [((0, 0.1, 0.3), 0.4), ((-0.95, 0.3, 3.4), 0.31), ((-1.35, 0.4, 9.2), 0.14)]
    B = t.limb('kora_jasna', B, 5)
    spots(t, A, 12, 7)
    spots(t, B, 9, 9)
    for x, y, z, s, h, a in ((-1.9, 0.3, 6.5, 1.9, 1.35, 180), (1.6, -0.2, 7.2, 2.0, 1.4, 0), (-1.2, 0.5, 8.5, 1.95, 1.4, 130), (0.9, -0.7, 9.3, 1.9, 1.4, -60), (-0.1, 0.3, 10.7, 1.8, 1.4, 160), (0.4, 0, 12.3, 1.45, 2.0, 0)):
        t.pad((x, y, z), s, h, BIR, n=8, tilt=0.16 if z < 12 else 0, lean=math.radians(a), belly=0.5)
    return t.finish()


def v2_jablon_b():
    t = Tree(167)
    t.trunk('kora', [(0, 0, 0.6, 0.62), (0.3, 0, 1.8, 0.5), (0.0, 0, 3.4, 0.44), (-0.4, 0, 5.4, 0.25)], 7, (1.3, 0.65))
    for a, r, z, s, h, c in ((5, 2.1, 4.5, 2.1, 1.2, (0, 0)), (175, 1.9, 5.3, 2.1, 1.2, (0, 0)), (265, 1.2, 6.3, 2.1, 1.2, (0, 0))):
        t.limb('kora', [(t.axis(z - 2.1), 0.28), (P(a, r * 0.6, z - 0.7, c), 0.2), (P(a, r, z, c), 0.1)])
        t.pad(P(a, r, z, c), s, h, APP, n=9, tilt=0.12, lean=math.radians(a))
    t.pad((-0.3, 0.5, 7.2), 2.0, 1.4, APP, n=9, bias=0.05)
    r = random.Random(8)
    for a, d, z in ((-40, 1.6, 4.3), (30, 1.7, 4.3), (-10, 1.9, 4.2)):
        t.fruit('jablka', P(a, d * 0.95, z - 0.33, (2.0, 0.1)), 0.24)
    for a, d, z in ((200, 1.7, 5.1), (250, 1.6, 5.1), (140, 1.6, 5.1)):
        t.fruit('jablka', P(a, d * 0.95, z - 0.33, (-1.9, 0.1)), 0.24)
    for a, d, z in ((-60, 1.6, 6.1), (-120, 1.6, 6.1)):
        t.fruit('jablka', P(a, d, z - 0.33, (-0.1, -1.2)), 0.24)
    return t.finish()


def v2_krzak_a():
    """two low pads and a cap"""
    t = Tree(171)
    t.pad((-0.35, 0, 0.5), 1.75, 1.15, BSH, n=10, ragged=0.18)
    t.pad((1.05, -0.5, 0.4), 1.25, 0.9, BSH, n=8, ragged=0.18)
    t.pad((-0.2, 0.2, 1.65), 1.45, 1.2, BSH, n=9, ragged=0.18, tilt=0.12)
    return t.finish(ground=0.05)


def v2_krzak_b():
    """a wide pad and a smaller one on it, spikes of blossom standing up like lilac"""
    t = Tree(183)
    t.pad((0, 0, 0.4), 1.8, 1.15, FLO, n=9, ragged=0.22)
    t.pad((0.15, 0, 1.3), 1.25, 0.8, FLO, n=8, ragged=0.22)
    r = random.Random(5)
    for k in range(8):
        a, d = (48 * k + r.uniform(-10, 10), 1.3 if k % 2 else 0.75)
        t.fruit('kwiaty', P(a, d, 1.6 if k % 2 else 2.15), 0.24, 0.62)
    return t.finish(ground=0.05)


# ---------------------------------------------------------------- v3: v1 repaired, birch and oak b stems from v2
UP, MID, LOW = 0.42, 0.0, -0.42      # bias that makes a whole clump light, middle or dark


def v3_dab_a():
    t = Tree(11)
    t.trunk('kora', [(0, 0, 0.9, 0.98), (0.22, 0.1, 2.5, 0.78), (0.05, 0.15, 4.2, 0.86), (0, 0.1, 5.0, 0.55)], 7, (1.95, 1.0), cap=True)
    for a, r, z in ((15, 3.5, 7.2), (92, 3.0, 8.2), (168, 3.6, 7.0), (232, 3.0, 7.6), (300, 2.8, 8.4)):
        t.limb('kora', [(P(a, 0.25, 3.5), 0.42), (P(a, r * 0.5, 5.3), 0.32), (P(a, r * 0.92, z), 0.18)], 3)
    for a, r, z, s, h, b in ((15, 3.5, 7.7, 2.5, 2.1, MID), (168, 3.6, 7.3, 2.4, 1.95, MID), (232, 3.2, 8.3, 2.5, 2.1, LOW), (300, 2.9, 8.9, 2.4, 2.0, UP), (92, 3.0, 8.9, 2.6, 2.2, LOW)):
        t.blob(P(a, r, z), (s, s, h), OAK, bias=b)
    t.blob((-1.0, 0.5, 10.6), (2.7, 2.6, 2.2), OAK, bias=UP)
    t.blob((1.5, 0.2, 10.4), (2.1, 2.2, 1.8), OAK, bias=MID)
    return t.finish()


def v3_dab_b():
    """the S-shaped trunk of v2 under the faceted storeys of v1"""
    t = Tree(23)
    t.trunk('kora', [(0, 0, 1.0, 0.85), (-0.55, 0, 3.0, 0.68), (-0.3, 0, 5.2, 0.6), (0.65, 0.1, 7.8, 0.46), (0.9, 0.1, 10.4, 0.28)], 7, (1.7, 0.85))
    t.limb('kora', [((-0.4, 0, 3.6), 0.42), ((-1.9, -0.3, 5.0), 0.33), ((-2.9, -0.5, 6.9), 0.2)], 5)
    t.limb('kora', [((0.1, 0, 5.9), 0.36), ((1.9, 0.6, 7.0), 0.26), ((2.9, 0.8, 8.8), 0.16)])
    t.blob((-3.0, -0.6, 7.2), (2.25, 2.2, 1.75), OAK, bias=MID)
    t.blob((-1.3, 0.8, 9.0), (2.0, 2.0, 1.7), OAK, bias=LOW)
    t.blob((3.0, 0.8, 8.8), (2.25, 2.2, 1.85), OAK, bias=LOW)
    t.blob((1.1, -1.4, 9.9), (2.3, 2.2, 1.9), OAK, bias=MID)
    t.blob((-0.2, 1.2, 11.0), (2.3, 2.2, 2.0), OAK, bias=MID)
    t.blob((0.9, 0.0, 12.4), (2.15, 2.1, 1.8), OAK, bias=UP)
    return t.finish()


def v3_wierzba():
    """v1 with locks that stop 1.6 studs or more above the ground and end in a short torn edge"""
    t = Tree(37)
    t.trunk('kora', [(0, 0.3, 0.9, 0.95), (0.25, 0, 2.8, 0.75), (0.1, -0.6, 4.9, 0.78), (0, -1.0, 7.4, 0.4)], 7, (1.9, 0.95))
    t.limb('kora', [((0.1, -0.4, 3.9), 0.38), ((1.7, -1.0, 6.2), 0.28), ((2.1, -1.2, 9.2), 0.16)])
    t.limb('kora', [((0, -0.4, 4.1), 0.38), ((-1.6, 0.2, 6.0), 0.28), ((-2.1, 0.3, 8.3), 0.16)])
    t.blob((-2.0, 0.2, 8.5), (2.6, 2.4, 1.8), WIL, bias=MID, under=0.55)
    t.blob((1.5, -1.2, 9.6), (2.8, 2.6, 2.0), WIL, bias=UP, under=0.55)
    t.blob((0.3, -2.9, 8.2), (2.1, 1.8, 1.5), WIL, bias=0.2, under=0.55)
    R = t.rng
    A, B, C = (0.3, -2.9), (1.5, -1.2), (-2.0, 0.2)
    dark = (WIL[1], WIL[2], WIL[2])
    for i, ((x, y), a, r, z0, z1, w) in enumerate((
            (A, -128, 2.0, 8.4, 3.0, 0.8), (A, -100, 2.2, 8.4, 1.6, 0.95), (A, -72, 1.9, 8.4, 3.7, 0.75), (A, -48, 2.3, 8.3, 2.2, 0.85),
            (B, -30, 2.9, 9.4, 3.6, 0.85), (B, -2, 3.0, 9.6, 1.8, 0.95), (B, 28, 2.8, 9.6, 4.3, 0.85), (B, 58, 2.8, 9.6, 2.5, 0.9), (B, 98, 2.4, 9.5, 3.7, 0.9),
            (C, 72, 2.2, 8.4, 2.6, 0.85), (C, 104, 2.5, 8.4, 3.9, 0.8), (C, 134, 2.6, 8.4, 1.8, 0.9), (C, 162, 2.6, 8.5, 3.6, 0.8), (C, 190, 2.7, 8.5, 2.0, 0.95), (C, 220, 2.6, 8.4, 3.5, 0.8), (C, 246, 2.2, 8.3, 1.7, 0.85))):
        q = lambda f, z: P(a, r * f, z, (x, y))
        zm = z0 + (z1 - z0) * R.uniform(0.42, 0.56)
        t.cascade([(q(0.6, z0 + 0.35), w * 0.9, 0.45), (q(1.07, zm), w, 0.6), (q(1.02 + R.uniform(-.08, .08), z1), 0, 0)], dark if i % 3 == 2 else WIL, R.uniform(-0.4, 0.4), blunt=0.3 * w)
    return t.finish()


def v3_brzoza():
    """the two stems of v2; crown wide in the middle, closed by a low broad cap"""
    t = Tree(151)
    A = t.trunk('kora_jasna', [(0, 0, 0.8, 0.46), (0.3, 0, 3.4, 0.38), (0.6, 0, 7.0, 0.32), (0.5, 0, 11.4, 0.15)], 6, (0.95, 0.55))
    B = t.limb('kora_jasna', [((0, 0.1, 0.3), 0.4), ((-0.95, 0.3, 3.4), 0.31), ((-1.45, 0.4, 9.2), 0.14)], 5)
    spots(t, A, 12, 7)
    spots(t, B, 9, 9)
    for x, y, z, s, h, a, b in ((-2.0, 0.3, 6.5, 1.75, 1.5, 180, LOW), (1.9, -0.2, 7.3, 1.9, 1.6, 0, MID), (-1.7, 0.5, 8.7, 2.05, 1.7, 150, UP), (1.4, -0.7, 9.4, 2.1, 1.7, -40, LOW)):
        t.pad((x, y, z), s, h, BIR, n=8, tilt=0.16, lean=math.radians(a), belly=0.6, ragged=0.16, bias=b)
    t.pad((-0.1, 0.1, 11.0), 2.35, 1.7, BIR, n=9, tilt=0.1, lean=2.6, belly=0.55, ragged=0.18, bias=UP)
    return t.finish()


def v3_jablon_b():
    t = Tree(67)
    t.trunk('kora', [(0, 0, 0.6, 0.62), (0.05, 0, 1.6, 0.56), (0.05, 0, 2.2, 0.35)], 7, (1.3, 0.65), cap=True)
    t.limb('kora', [((0, 0, 1.2), 0.42), ((-1.1, 0.1, 2.9), 0.32), ((-1.6, 0.2, 5.6), 0.18)], 5)
    t.limb('kora', [((0, 0, 1.2), 0.4), ((1.0, -0.2, 3.0), 0.3), ((2.0, -0.4, 5.0), 0.16)], 5)
    t.limb('kora', [((0.6, -0.1, 2.4), 0.24), ((0.5, 1.1, 5.4), 0.14)], 3)
    t.blob((-1.7, 0.1, 6.0), (2.05, 1.95, 1.75), APP, bias=MID)
    t.blob((2.0, -0.5, 5.3), (1.9, 1.85, 1.55), APP, bias=0.25)
    t.blob((0.5, 1.2, 5.7), (1.9, 1.8, 1.6), APP, bias=LOW)
    t.blob((0.2, -0.1, 7.1), (1.8, 1.7, 1.45), APP, bias=UP)
    r, pick = random.Random(4), []
    while len(pick) < 6:        # six apples half sunk into the undersides
        m, n = t.surface(r, 4.0, 6.2, -0.9)
        if -0.85 < n.z < -0.25 and all((m - q).length > 1.5 for q in pick):
            pick.append(m)
            t.fruit('jablka', m + n * 0.05, 0.27)
    return t.finish()


def v3_krzak_a():
    """a low heap of four unequal lobes on an uneven foot"""
    t = Tree(71)
    for x, y, z, sx, sy, sz, n, b in ((-0.45, 0.2, 1.15, 1.6, 1.4, 1.35, 7, UP), (1.05, -0.35, 0.8, 1.2, 1.05, 0.9, 5, LOW), (0.65, 0.95, 0.8, 1.15, 1.0, 1.05, 5, MID), (-1.3, -0.65, 0.62, 0.95, 0.85, 0.72, 4, LOW)):
        t.blob((x, y, z), (sx, sy, sz), BSH, bias=b, under=0.9, jit=0.2, n=n, foot=0.3)
    return t.finish(ground=0.1)


def petals(t, n, seed, lo):
    """n clusters of blossom, spread all round: each hugs a corner of the bush, 2 or 3 flat folded petals lying on its faces"""
    r = random.Random(seed)
    F = [(c, f) for c in t.clumps for f in c[1]]
    hid = lambda c, p: any(o is not c and Tree.inside(o, p) for o in t.clumps)
    cand = []
    for v in {tuple(round(x, 4) for x in v): v for _, f in F for v in f}.values():
        fs = []
        for c, f in F:
            k = next((k for k in range(3) if (f[k] - v).length < 1e-4), None)
            if k is None:
                continue
            d, nn = ((f[(k + 1) % 3] + f[(k + 2) % 3]) / 2 - v).normalized(), (f[1] - f[0]).cross(f[2] - f[0]).normalized()
            if nn.z > -0.05 and not hid(c, v) and not hid(c, v + d * 0.6):
                fs.append((d, nn))
        if v.z > lo and len(fs) >= 3:
            cand.append((v, fs))
    out = [max(cand, key=lambda q: q[0].z - q[0].y)]        # the first at the top front, the others as far apart as they go
    while len(out) < n:
        out.append(max(cand, key=lambda q: min((q[0] - o[0]).length for o in out)))
    for i, (v, fs) in enumerate(out):
        ax = sum((nn for _, nn in fs), V(0, 0, 0)).normalized()
        u = ax.orthogonal().normalized()
        fs.sort(key=lambda q: math.atan2(q[0].dot(ax.cross(u)), q[0].dot(u)))
        m = 2 if i in (2, 4) else 3
        for j in range(m):
            d, nn = fs[(j * len(fs)) // m]
            s, w = r.uniform(0.55, 0.7), nn.cross(d)
            a, b = v + nn * 0.05 - d * 0.04, v + nn * 0.08 + d * s
            q, e = (v + d * s * 0.62 + w * s * 0.42 * k + nn * 0.02 for k in (1, -1))
            for f in ((a, e, b), (a, b, q)):
                t.tri('kwiaty', *(f if (f[1] - f[0]).cross(f[2] - f[0]).dot(nn) > 0 else f[::-1]))


def v3_krzak_b():
    t = Tree(83)
    for x, y, z, sx, sy, sz, n in ((-0.35, 0.1, 1.05, 1.5, 1.3, 1.22, 7), (0.95, -0.25, 0.72, 1.1, 1.05, 0.88, 6), (0.35, 0.9, 0.62, 1.0, 0.85, 0.8, 5)):
        t.blob((x, y, z), (sx, sy, sz), FLO, under=0.9, jit=0.2, n=n, foot=0.28)
    petals(t, 5, 3, 0.7)
    return t.finish(ground=0.1)


NAMES = ('dab_a', 'dab_b', 'wierzba', 'brzoza', 'jablon_b', 'krzak_a', 'krzak_b')


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def export(vers, names=NAMES):
    txt = os.path.join(HERE, 'budzet.txt')
    old = [l for l in open(txt).read().splitlines()[1:] if l[:2] not in vers] if os.path.exists(txt) else []
    rows = ['wersja model        tris siatki   szer. x gleb. x wys. (nad ziemia)   pod ziemia  srodek pudelka (x, y)']
    rows += old
    base = dict(COL)
    for ver in vers:
        COL.update(base, **(COL3 if ver == 'v3' else {}))
        for nm in names:
            reset()
            t = globals()[f'{ver}_{nm}']()
            root, obs = t.build(nm)
            bpy.context.view_layer.update()
            n = sum(len(o.data.polygons) for o in obs)
            pts = [v.co for o in obs for v in o.data.vertices]
            lo, hi = ([f(p[i] for p in pts) for i in range(3)] for f in (min, max))
            lim = (120, 2) if 'krzak' in nm else (450, 4)
            rows.append(f'{ver}     {nm:9} {n:7} {len(obs):6}   {hi[0]-lo[0]:5.2f} x {hi[1]-lo[1]:5.2f} x {hi[2]:5.2f}   {-lo[2]:5.2f}   ({(lo[0]+hi[0])/2:5.2f}, {(lo[1]+hi[1])/2:5.2f})' + ('' if n <= lim[0] and len(obs) <= lim[1] else '  PONAD LIMIT'))
            bpy.ops.export_scene.gltf(filepath=os.path.join(HERE, f'{ver}_{nm}.glb'), export_format='GLB', export_yup=True, export_apply=True)
    open(txt, 'w').write('\n'.join(rows) + '\n')
    print('\n'.join(rows))


if __name__ == '__main__':
    export(sys.argv[1:] or ('v3',))
