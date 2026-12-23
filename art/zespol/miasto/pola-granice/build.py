"""miasto.pola-granice (R24): field bounds and the scarecrow, prefix gra_, 1 unit = 1 stud, front -Y, pivot = middle of the foot.
  python3 build.py [v1 v2 v3]     vN_<model>.glb + budzet.txt
Hedge and wall modules run along x with a pitch of 24; their ends (x = -12 and 12) are the same, point-symmetric cross-section
closed by a bulge that sits inside the neighbour, so any variant joins any other, turned round as well."""
import bpy, bmesh, math, os, random, sys
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
# colour key: (hex, Roblox material)
COL = {
    'lisc_jasny': ('#667F47', 'SmoothPlastic'), 'lisc_ciemny': ('#344D2D', 'SmoothPlastic'), 'owoce': ('#A33A2C', 'SmoothPlastic'),
    'witka_jasna': ('#8A9656', 'SmoothPlastic'), 'witka_ciemna': ('#566B3A', 'SmoothPlastic'), 'plecionka': ('#5B4634', 'Wood'),
    'kamien_jasny': ('#8B8880', 'Slate'), 'kamien_ciemny': ('#5F5D58', 'Slate'), 'mech': ('#4F6236', 'Grass'),
    'lupek_jasny': ('#737A80', 'Slate'), 'lupek_ciemny': ('#474D54', 'Slate'),
    'drewno': ('#5A4632', 'Wood'), 'drewno_ciemne': ('#3B2E24', 'Wood'), 'drewno_jasne': ('#75604A', 'Wood'),
    'plaszcz': ('#4F5A63', 'Fabric'), 'plaszcz_br': ('#654736', 'Fabric'), 'sloma': ('#C9A85C', 'Grass'),
    'worek': ('#B8A070', 'Fabric'), 'ciemne': ('#2B2624', 'Fabric'),
}
# v3: what differs from the key above
COL3 = {
    'lisc_jasny': ('#5F7743', 'SmoothPlastic'), 'lisc_ciemny': ('#2E4429', 'SmoothPlastic'), 'owoce': ('#A33A2C', 'SmoothPlastic'),
    'kamien_jasny': ('#837F74', 'Slate'), 'kamien_ciemny': ('#55524B', 'Slate'), 'mech': ('#4A5A34', 'Grass'), 'stopien': ('#8A8578', 'Slate'),
    'drewno_jasne': ('#6A5642', 'Wood'), 'sloma': ('#B0904C', 'Grass'),
}
PITCH = 24
V = lambda *a: Vector(a)


def srgb(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)


class M:
    def __init__(self, seed):
        self.r = random.Random(seed)
        self.f = {}
        self.clumps = []    # (centre, triangles)

    def tri(self, key, a, b, c, out=None):
        """out: a point the face looks away from"""
        a, b, c = Vector(a), Vector(b), Vector(c)
        n = (b - a).cross(c - a)
        if n.length < 1e-6:
            return
        if out is not None and n.dot((a + b + c) / 3 - Vector(out)) < 0:
            b, c = c, b
        self.f.setdefault(key, []).append((a, b, c))

    def poly(self, key, P, out, start=0):
        P = P[start:] + P[:start]
        for i in range(1, len(P) - 1):
            self.tri(key, P[0], P[i], P[i + 1], out)

    def fan(self, key, P, c, out, skip=()):
        for i in range(len(P)):
            if i not in skip:
                self.tri(key, P[i], P[(i + 1) % len(P)], c, out)

    def loft(self, key, rings, out=None, top=None, bot=None, keys=None):
        """rings of equal length, bottom up; faces look away from the axis"""
        for i, (p, q) in enumerate(zip(rings, rings[1:])):
            c = sum(p + q, V(0, 0, 0)) / (2 * len(p))
            n = len(p)
            for k in range(n):
                m = (k + 1) % n
                kk = keys(i, k) if keys else key
                self.tri(kk, p[k], p[m], q[m], c)
                self.tri(kk, p[k], q[m], q[k], c)
        c0, c1 = (sum(r, V(0, 0, 0)) / len(r) for r in (rings[0], rings[-1]))
        if top is not None:
            self.fan(key, rings[-1], Vector(top) if top is not True else c1, c0)
        if bot is not None:
            self.fan(key, rings[0], Vector(bot) if bot is not True else c0, c1)

    def limb(self, key, pts, n=5, a0=0.4, caps=(False, False), flat=1.0):
        P = [Vector(p) for p, _ in pts]
        rings = []
        u = None
        for i, (p, r) in enumerate(pts):
            d = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()
            if u is None:
                u = d.cross(V(0, 1, 0) if abs(d.y) < 0.9 else V(1, 0, 0)).normalized()
            u = (u - d * u.dot(d)).normalized()
            w = d.cross(u)
            rings.append([P[i] + (u * math.cos(a) + w * flat * math.sin(a)) * r for a in (2 * math.pi * k / n + a0 for k in range(n))])
        self.loft(key, rings, bot=True if caps[0] else None, top=True if caps[1] else None)
        return rings

    def box(self, key, c, s, yaw=0.0, tilt=0.0, jit=0.0, top=1.0, bottom=False, roll=0.0, topkey=None):
        """rough block: lying on z of c, its top smaller"""
        R = Matrix.Rotation(yaw, 3, 'Z') @ Matrix.Rotation(tilt, 3, 'Y') @ Matrix.Rotation(roll, 3, 'X')
        J = lambda: self.r.uniform(-jit, jit)
        rings = [[Vector(c) + R @ V(x * s[0] / 2 * k + J(), y * s[1] / 2 * k + J(), z + (J() * 0.5 if z else 0)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for z, k in ((0, 1), (s[2], top))]
        self.loft(key, rings)
        cc = sum(rings[0] + rings[1], V(0, 0, 0)) / 8
        self.poly(topkey or key, rings[1], cc)
        if bottom:
            self.poly(key, rings[0], cc)
        return rings

    # --- clumps of leaves
    def bush(self, c, rx, ry, h, n=6, lean=(0, 0), sym=False, low=0.34, high=0.76, jit=0.17, shoulder=0.68):
        """c = (x, y) on the ground; three rings and a tip, open below z = -0.8"""
        r, L = self.r, []
        ph = r.uniform(0, 6.28)
        for i, (z, k) in enumerate(((-0.8, 0.72), (low * h, 1.0), (high * h, shoulder))):
            q = []
            for j in range(n):
                if sym and j >= n // 2:
                    p = q[j - n // 2]
                    q.append(V(-p.x, -p.y, p.z))
                    continue
                a, e = ph + 2 * math.pi * (j + 0.5 * (i % 2) + r.uniform(-0.18, 0.18)) / n, k * r.uniform(1 - jit, 1 + jit)
                q.append(V(e * rx * math.cos(a), e * ry * math.sin(a), z + (r.uniform(-0.16, 0.16) * h if i else 0)))
            L.append(q)
        top = V(0 if sym else r.uniform(-0.25, 0.25) * rx, 0, h)
        T = []
        for i in range(2):
            for k in range(n):
                m = (k + 1) % n
                if i == 0:
                    T += [(L[0][k], L[0][m], L[1][k]), (L[0][m], L[1][m], L[1][k])]
                else:
                    T += [(L[1][k], L[1][m], L[2][m]), (L[1][k], L[2][m], L[2][k])]
        T += [(L[2][k], L[2][(k + 1) % n], top) for k in range(n)]
        o = V(c[0], c[1], 0)
        s = lambda v: o + v + V(lean[0], lean[1], 0) * max(0, v.z / h)
        T = [tuple(s(v) for v in t) for t in T]
        self.clumps.append((o + V(lean[0] * 0.4, lean[1] * 0.4, h * 0.4), T))

    @staticmethod
    def inside(cl, p, eps=0.03):
        """inside a clump; the skins are open below the ground, so count crossings upwards"""
        _, T, bvh = cl
        o, k = p.copy(), 0
        if bvh.find_nearest(p)[3] < abs(eps) and eps > 0:
            return False
        while k < 9:
            h = bvh.ray_cast(o, V(0.013, 0.007, 1))
            if h[0] is None:
                break
            o, k = h[0] + V(0, 0, 1e-3), k + 1
        return k % 2 == 1

    def leaves(self, light, dark, split=0.38, berries=None):
        """drop faces hidden in other clumps, tone the rest; berries: [(clump index, count)]"""
        C = []
        for c, T in self.clumps:
            vs, fs = [], []
            for t in T:
                fs.append(tuple(range(len(vs), len(vs) + 3)))
                vs += t
            C.append((c, T, BVHTree.FromPolygons(vs, fs)))
        vis = []
        for i, (c, T, _) in enumerate(C):
            for f in T:
                m = sum(f, V(0, 0, 0)) / 3
                pts = [m] + [m * 0.08 + v * 0.92 for v in f] + [(f[k] + f[(k + 1) % 3]) / 2 * 0.92 + m * 0.08 for k in range(3)]
                if all(p.z < -0.3 or any(j != i and self.inside(o, p) for j, o in enumerate(C)) for p in pts):
                    continue
                n = (f[1] - f[0]).cross(f[2] - f[0]).normalized()
                self.tri(light if n.z + self.r.uniform(-0.15, 0.15) + 0.12 * (m.z > 2) > split else dark, *f)
                vis.append((i, f, n))
        for i, cnt in berries or ():
            cand = [(f, n) for j, f, n in vis if j == i and n.z > -0.05 and max(v.z for v in f) > 0.9]
            got = []
            for _ in range(600):
                if len(got) == cnt:
                    break
                f, n = self.r.choice(cand)
                a, b = sorted((self.r.random(), self.r.random()))
                p = f[0] * a + f[1] * (b - a) + f[2] * (1 - b)
                if p.z > 0.8 and all((p - q).length > 0.62 for q in got) and not any(j != i and self.inside(o, p + n * 0.1) for j, o in enumerate(C)):
                    got.append(p)
                    u = n.orthogonal().normalized()
                    w, t, s = n.cross(u), self.r.uniform(0, 6), self.r.uniform(0.17, 0.25)
                    E = [p - n * 0.03 + (u * math.cos(t + k * 2.094) + w * math.sin(t + k * 2.094)) * s for k in range(3)]
                    for k in range(3):
                        self.tri('owoce', E[k], E[(k + 1) % 3], p + n * s * 0.95, p - n)

    def sprigs(self, n, seed, zmax=3.8):
        """v3: leafy wedges that stick out of the hedge, so that its edge is ragged"""
        r = random.Random(seed)
        T = [f for k in ('lisc_jasny', 'lisc_ciemny') for f in self.f[k]]
        bvh = BVHTree.FromPolygons([p for f in T for p in f], [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(len(T))])
        for i in range(n):
            x = -11.2 + 22.4 * (i + r.uniform(0.25, 0.75)) / n
            a = math.radians((10, -38, 58, -6, 34, -62)[i % 6] + r.uniform(-7, 7))
            o = V(0, math.sin(a), math.cos(a))
            p = bvh.ray_cast(V(x, 0, 1.2) + o * 9, -o)[0]
            d = (o + V(r.choice((-1, 1)) * r.uniform(0.35, 0.9), 0, 0.35)).normalized()
            l, w = ((0.9, 0.62), (0.78, 0.5), (0.86, 0.56))[i % 3]
            l = min(l, max(0.45, (zmax - p.z) / max(d.z, 0.2)))
            u = d.cross(V(0, 0, 1) if abs(d.z) < 0.8 else V(0, 1, 0)).normalized()
            v, t = d.cross(u), r.uniform(0, 6)
            b = p - d * 0.28
            E = [b + (u * math.cos(t + k * 2.094) + v * math.sin(t + k * 2.094)) * w for k in range(3)]
            tip = p + d * l
            for k in range(3):
                q = (E[k], E[(k + 1) % 3], tip)
                m = sum(q, V(0, 0, 0)) / 3 - b
                self.tri('lisc_jasny' if (q[1] - q[0]).cross(q[2] - q[0]).normalized().dot(m.normalized()) * m.z > 0.12 else 'lisc_ciemny', *q, b)

    def haws(self, at, seed):
        """v3: bunches of three berries; at: [(x, angle from the vertical)]"""
        r = random.Random(seed)
        T = [f for k in ('lisc_jasny', 'lisc_ciemny') for f in self.f[k]]
        bvh = BVHTree.FromPolygons([p for f in T for p in f], [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(len(T))])
        for x, a in at:
            a = math.radians(a)
            o = V(0, math.sin(a), math.cos(a))
            e = V(0, math.cos(a), -math.sin(a))
            t = r.uniform(0, 6)
            for k in range(3):
                h = bvh.ray_cast(V(x, 0, 1.4) + V(1, 0, 0) * 0.32 * math.cos(t + k * 2.094) + e * 0.32 * math.sin(t + k * 2.094) + o * 9, -o)
                p, n, s = h[0], h[1] if h[1].dot(o) > 0 else -h[1], r.uniform(0.17, 0.24)
                u = n.orthogonal().normalized()
                w, q = n.cross(u), r.uniform(0, 6)
                E = [p - n * 0.02 + (u * math.cos(q + j * 2.094) + w * math.sin(q + j * 2.094)) * s for j in range(3)]
                for j in range(3):
                    self.tri('owoce', E[j], E[(j + 1) % 3], p + n * s * 1.25, p - n)

    def build(self, name, ver='v1'):
        root = bpy.data.objects.new('gra_' + name, None)
        bpy.context.scene.collection.objects.link(root)
        out = []
        for key, T in self.f.items():
            hexc, rbx = (COL3 if ver == 'v3' else {}).get(key) or COL[key]
            bm = bmesh.new()
            for t in T:
                bm.faces.new([bm.verts.new(v) for v in t])
            bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
            me = bpy.data.meshes.new(f'gra_{name}_{key}__{rbx}')
            bm.to_mesh(me)
            bm.free()
            m = bpy.data.materials.get(key) or bpy.data.materials.new(key)
            m.use_nodes = True
            p = m.node_tree.nodes['Principled BSDF']
            p.inputs['Base Color'].default_value = (*srgb(hexc), 1)
            p.inputs['Roughness'].default_value = 1.0
            p.inputs['Specular IOR Level'].default_value = 0.0
            m.use_backface_culling = True
            me.materials.append(m)
            o = bpy.data.objects.new(me.name, me)
            o.parent = root
            bpy.context.scene.collection.objects.link(o)
            out.append(o)
        return root, out


# ---------------------------------------------------------------- v1: wild hawthorn hedge, fieldstone wall
def hedge1(seed, heights, shrubs, berries=None, up=(1.0, 1.14), down=(0.8, 0.95), ridge=None):
    """heights: of the bank from seam to seam; its skin is one lumpy surface, so there is no gap to look through.
    shrubs: bushes that stand out of it; berries: how many on which shrub (0 = the bank)"""
    t, r = M(seed), random.Random(seed)
    n = len(heights)
    # half section: (share of the width, share of the height); the first and the last lie in the ground
    SEC = ((-0.86, None), (-1.0, 0.36), (-0.62, 0.8), (0.04, 1.0), (0.62, 0.8), (1.0, 0.36), (0.86, None))
    G = []
    for i, h in enumerate(heights):
        x = -PITCH / 2 + PITCH * i / (n - 1)
        e = i in (0, n - 1)
        row = []
        for k, (w, z) in enumerate(SEC):
            if e:
                row.append(V(x, (0 if k == 3 else w) * (0.8 if ridge and k in (2, 4) else 1.15), -0.8 if z is None else z * 2.5))
                continue
            wide = (0.78 + 0.17 * h) * (r.uniform(1.04, 1.2) if (i + k) % 2 else r.uniform(0.78, 0.92))
            row.append(V(x + r.uniform(-0.42, 0.42) * (z is not None), w * wide + (r.uniform(-0.4, 0.4) if k == 3 else 0),
                         -0.8 if z is None else z * h * (r.uniform(*up) if (i + k) % 2 else r.uniform(*down))))
            if ridge and z == 1.0:
                row[-1].z = min(max(row[-1].z, ridge[0]), ridge[1])
        G.append(row)
    T = []
    for i in range(n - 1):
        for k in range(6):
            a, b, c, d = G[i][k], G[i + 1][k], G[i + 1][k + 1], G[i][k + 1]
            T += [(a, b, c), (a, c, d)] if (i + k) % 2 else [(a, b, d), (b, c, d)]
    for s, row in ((-1, G[0]), (1, G[-1])):
        tip = V(s * (PITCH / 2 + 0.8), 0, 1.1)
        T += [(row[k], row[k + 1], tip) if s < 0 else (row[k + 1], row[k], tip) for k in range(6)]
    t.clumps.append((None, T))
    for x, y, rx, ry, h, m, lx in shrubs:
        t.bush((x, y), rx, ry, h, m, lean=(lx, 0))
    t.leaves('lisc_jasny', 'lisc_ciemny', berries=berries)
    return t


def v1_zywoplot_a():
    return hedge1(21, (2.5, 2.9, 2.3, 2.0, 2.7, 3.0, 2.2, 1.8, 2.4, 2.9, 2.3, 2.5), ((-4.0, 0.1, 1.7, 1.35, 4.1, 6, -0.5), (4.4, -0.1, 1.5, 1.3, 3.6, 5, 0.5)), ((1, 7), (0, 3)))


def v1_zywoplot_b():
    return hedge1(37, (2.5, 2.0, 2.6, 3.0, 2.4, 1.8, 2.2, 2.8, 2.3, 2.0, 2.8, 2.5), ((-6.0, 0.05, 1.35, 1.1, 4.0, 5, 0.4), (4.6, 0.1, 1.7, 1.35, 4.3, 6, 0.4)), ((2, 6), (0, 3)))


def v3_zywoplot_a():
    t = hedge1(21, (2.5, 2.4, 2.75, 2.2, 2.6, 2.1, 2.8, 2.3, 2.7, 2.5), ((-4.1, 0.1, 1.5, 1.3, 3.8, 5, -0.6), (5.0, -0.1, 1.3, 1.2, 3.4, 5, 0.6)), up=(1.1, 1.3), down=(0.7, 0.85), ridge=(1.6, 3.5))
    t.haws(((-4.7, -48), (5.3, 40), (0.9, -40)), 5)
    t.sprigs(26, 4)
    return t


def v3_zywoplot_b():
    t = hedge1(37, (2.5, 2.7, 2.2, 2.6, 2.3, 2.75, 2.1, 2.6, 2.3, 2.5), ((-6.4, 0.05, 1.3, 1.15, 3.6, 5, 0.6), (3.6, 0.1, 1.5, 1.3, 3.8, 5, 0.5)), up=(1.1, 1.3), down=(0.7, 0.85), ridge=(1.6, 3.5))
    t.haws(((-6.2, 42), (4.0, -46), (8.6, -40)), 6)
    t.sprigs(25, 9)
    return t


ENDW = ((0.86, -0.8), (0.76, 0.95), (0.62, 1.32))       # half width, height of the wall's end section


def wall1(seed, base, caps, moss, debris, v3=False):
    """base: joints of the lower course; caps: (joint x, top height) from the left; the joints are drawn in, every stone bulges.
    One closed skin: no gap can open between stones."""
    t, r = M(seed), random.Random(seed)
    H = PITCH / 2
    J1, J2 = [-H, *base, H], [-H, *(c[0] for c in caps[1:]), H]
    tones = ('kamien_jasny', 'kamien_ciemny')
    # crossings of the middle line, both sides
    xs = sorted(set(J1) | set(J2))
    mid = {}
    for s in (-1, 1):
        for x in xs:
            e = abs(x) == H
            mid[s, x] = V(x, s * (ENDW[1][0] if e else r.uniform(0.7, 0.84)), ENDW[1][1] if e else 0.95 + r.uniform(-0.17, 0.17))
        bot = {x: V(x + (0 if abs(x) == H else r.uniform(-0.25, 0.25)), s * ENDW[0][0], -0.8) for x in J1}
        for i, (a, b) in enumerate(zip(J1, J1[1:])):
            P = [bot[a], bot[b]] + [mid[s, x] for x in reversed(xs) if a <= x <= b]
            c = V((a + b) / 2 + r.uniform(-0.15, 0.15) * (b - a), s * r.uniform(1.04, 1.2), r.uniform(0.35, 0.6))
            t.fan('kamien_ciemny' if v3 else tones[(i * 5 // 3 + (s > 0) + seed) % 2], P, c, V(c.x, 0, 0.2))
    # through stones on top
    jt = {}
    for x in J2:
        e = abs(x) == H
        z = ENDW[2][1] if e else r.uniform(1.12, 1.36)
        jt[x] = [V(x, s * (ENDW[2][0] if e else r.uniform(0.6, 0.72)), z) for s in (-1, 1)]
    for i, (a, b) in enumerate(zip(J2, J2[1:])):
        h, key = caps[i][1], 'kamien_jasny' if v3 else tones[(i + i // 3 + seed) % 2]
        w = min(0.42, (b - a) * 0.17)
        top = {(e, s): V((a if e < 0 else b) - e * w * r.uniform(0.6, 1.3), s * r.uniform(0.62, 0.84), h + r.uniform(-0.13, 0.13)) for e in (-1, 1) for s in (-1, 1)}
        c = V((a + b) / 2, 0, 1.15)
        for k, s in enumerate((-1, 1)):
            t.poly(key, [mid[s, x] for x in xs if a <= x <= b] + [jt[b][k], top[1, s], top[-1, s], jt[a][k]], c, start=-2)
        for e, x in ((-1, a), (1, b)):
            t.poly(key, [jt[x][0], top[e, -1], top[e, 1], jt[x][1]], c)
        if v3 and i in moss:        # an uneven patch on a part of the top
            A, B, C, D = (top[k] for k in ((-1, -1), (1, -1), (1, 1), (-1, 1)))
            if moss[i] < 0:
                A, B, C, D = C, D, A, B
            e, f = A.lerp(B, abs(moss[i])), D.lerp(C, r.uniform(0.2, 0.35))
            g = (A + B + C + D) / 4 + (B - A) * r.uniform(0.08, 0.16) + (D - A) * 0.14
            for kk, P in (('mech', [g, f, D, A, e]), (key, [g, e, B, C, f])):
                t.poly(kk, P, c - V(0, 0, 1))
            continue
        t.poly('mech' if i in moss else key, [top[-1, -1], top[1, -1], top[1, 1], top[-1, 1]], c - V(0, 0, 1), start=i % 2)
    for s in (-1, 1):
        x = s * H
        P = [V(x, -y, z) for y, z in ENDW] + [V(x, y, z) for y, z in reversed(ENDW)]
        t.fan('kamien_ciemny', P, V(x + s * 0.35, 0, 0.6), V(0, 0, 0.5), skip=(5,))
    for x, y, a, b, h, yaw, k in debris:
        t.box(tones[k], (x, y, -0.35), (a, b, h + 0.35), yaw, r.uniform(-0.12, 0.12), 0.12, 0.66)
    return t


def v1_murek_a():
    return wall1(3, (-9.6, -6.6, -4.4, -1.4, 1.5, 4.1, 6.3, 9.4), ((-12, 1.85), (-8.3, 2.05), (-5.6, 1.75), (-2.7, 1.95), (0.4, 1.5), (3.0, 1.62), (5.4, 2.0), (8.2, 1.8)), (1, 4, 7),
                 ((1.7, -1.75, 1.35, 1.0, 0.72, 0.5, 0), (3.6, -1.6, 0.85, 0.75, 0.45, 1.2, 1)))


def v1_murek_b():
    return wall1(8, (-8.9, -6.4, -3.2, -0.4, 2.2, 5.4, 7.8, 9.9), ((-12, 1.8), (-10.0, 1.95), (-7.6, 1.7), (-4.6, 2.05), (-1.9, 1.8), (1.0, 1.9), (3.9, 2.1), (6.9, 1.65)), (2, 5),
                 ((-6.2, 1.7, 1.25, 1.0, 0.65, 0.9, 1), (6.6, -1.7, 1.0, 0.85, 0.5, 0.2, 0)))


def v3_murek_a():
    return wall1(3, (-8.6, -6.3, -4.5, -2.7, 1.0, 4.4, 6.1, 9.0), ((-12, 1.85), (-9.5, 2.1), (-5.8, 1.72), (-4.5, 2.0), (-1.2, 1.55), (1.0, 1.5), (2.3, 1.95), (6.1, 1.75), (8.3, 2.05)), {1: 0.6, 3: -0.5, 7: 0.7},
                 ((2.7, -1.75, 1.35, 1.0, 0.72, 0.5, 0), (4.4, -1.6, 0.85, 0.75, 0.45, 1.2, 1)), True)


def v3_murek_b():
    return wall1(8, (-9.0, -7.1, -5.4, -2.2, 1.9, 3.4, 5.3, 8.5), ((-12, 1.8), (-8.4, 2.1), (-7.1, 1.75), (-4.0, 1.8), (-0.3, 1.65), (1.2, 1.95), (3.4, 2.15), (7.1, 1.7), (8.5, 1.9)), {2: -0.65, 6: 0.55, 8: -0.5},
                 ((-6.2, 1.7, 1.25, 1.0, 0.65, 0.9, 1), (6.6, -1.7, 1.0, 0.85, 0.5, 0.2, 0)), True)


def v3_przelaz():
    return v1_przelaz('stopien', 'stopien', 3.4)


def v3_furtka():
    return v1_furtka(True)


def v1_przelaz(low='kamien_ciemny', high='kamien_jasny', top=4.22):
    """stile laid over a wall: a low and a high step on each side, a flat stone over the top, a worn post to hold on to"""
    t = M(5)
    for s in (-1, 1):
        t.box(low, (0.05 * s, s * 2.2, -0.6), (2.5, 1.15, 1.25), 0.06 * s, 0, 0.09, 0.9)
        t.box(high, (0.0, s * 1.3, -0.6), (2.2, 1.1, 1.95), -0.05 * s, 0, 0.08, 0.9)
    t.box(high, (0, 0, 0.6), (2.55, 1.95, 1.5), 0.04, 0.02, 0.08, 0.93)
    t.box('kamien_ciemny', (-1.55, 0.1, -0.8), (0.85, 1.5, 3.05), 0.1, 0.04, 0.09, 0.72)
    P = [((1.62, 0.1, -0.8), 0.36), ((1.6, 0.05, 1.8), 0.33), ((1.7, 0.02, top - 0.22), 0.29), ((1.72, 0.02, top), 0.16)]
    t.limb('drewno', P, 6, caps=(False, True))
    return t


def posts(t, key, W, h, z0=-0.9):
    for s, dh in ((-1, 0.35), (1, 0)):
        t.limb(key, [((s * W, 0, z0), 0.4), ((s * W + 0.04, 0, 1.6), 0.36), ((s * W - 0.05 * s, 0.03, h + dh), 0.31), ((s * W - 0.05 * s, 0.05, h + dh + 0.24), 0.14)], 5, caps=(False, True))


def v1_furtka(flush=False):
    """gate of round poles: four rails between two upright bars, no brace, ajar"""
    t = M(6)
    posts(t, 'drewno', 3.0, 3.75)
    R = Matrix.Rotation(math.radians(-16), 3, 'Z')      # ajar round the left post
    O = V(-2.55, -0.05, 0)
    q = lambda x, z, y=0: tuple(O + R @ V(x, y, 0) + V(0, 0, z))
    for x, h in ((0.2, 3.45), (4.75, 3.2)):
        t.limb('drewno_ciemne', [(q(x, 0.35), 0.2), (q(x + 0.03, h), 0.17)], 4, caps=(True, True))
    for z, dz, a in ((0.75, 0.06, 0.15), (1.42, -0.05, 0.14), (2.12, 0.07, 0.155), (2.85, -0.04, 0.14)):
        if flush:       # rails end inside the uprights and lie in their plane
            t.limb('drewno_jasne', [(q(0.2, z), a + 0.02), (q(2.5, z + dz), a), (q(4.76, z - dz * 0.4), a * 0.9)], 4, a0=0.78)
            continue
        t.limb('drewno_jasne', [(q(-0.05, z), a + 0.02), (q(2.5, z + dz, 0.05), a), (q(5.0, z - dz * 0.4), a * 0.85)], 4, a0=0.78, caps=(True, True))
    return t


# ---------------------------------------------------------------- scarecrow
def ring(c, rx, ry, n, a0=0.0, z=None, jz=None):
    return [V(c[0] + rx * math.cos(a0 + 2 * math.pi * k / n), c[1] + ry * math.sin(a0 + 2 * math.pi * k / n), c[2] + (jz(k) if jz else 0)) for k in range(n)]


def straw(t, p, d, l, w):
    d = Vector(d).normalized()
    u = d.orthogonal().normalized()
    v = d.cross(u)
    E = [Vector(p) + (u * math.cos(a) + v * math.sin(a)) * w for a in (0.3, 2.4, 4.5)]
    for k in range(3):
        t.tri('sloma', E[k], E[(k + 1) % 3], Vector(p) + d * l, Vector(p) - d * 0.1)


def crow(t, p, yaw, s=1.0):
    """facing +X at yaw 0, feet at p: a hunched body, a wedge tail, a heavy bill"""
    k = 'ciemne'
    R = Matrix.Rotation(yaw, 3, 'Z')
    q = lambda x, y, z: Vector(p) + R @ V(x, y, z) * s
    g = [(-0.4, 0.3, 0.12), (-0.08, 0.42, 0.27), (0.2, 0.62, 0.22), (0.3, 0.86, 0.19), (0.36, 1.02, 0.11)]
    t.limb(k, [(tuple(q(x, 0, z)), r * s) for x, z, r in g], 6, caps=(True, True))
    A = [q(-0.25, -0.12, 0.42), q(-0.25, 0.12, 0.42), q(-0.25, 0, 0.24)]
    B = [q(-1.0, -0.16, 0.1), q(-1.0, 0.16, 0.1), q(-0.95, 0, 0.03)]
    t.loft(k, [A, B], top=True)
    t.fan(k, [q(0.44, -0.08, 0.84), q(0.44, 0.08, 0.84), q(0.42, 0, 0.98)], q(0.86, 0, 0.82), q(0.2, 0, 0.88))
    for y in (-0.1, 0.1):
        t.limb('drewno', [(tuple(q(0.0, y, -0.15)), 0.035), (tuple(q(0.0, y, 0.3)), 0.035)], 3)


def scarecrow(ver):
    """A stuffed figure standing on a thick straw skirt that reaches the ground, leaning on a post behind it: one arm hangs, the other
    is bent with the hand on the belly. Nothing lies level across the post; the hat slopes; the skirt keeps it on its feet."""
    t = M(41 if ver != 2 else 43)
    r = t.r
    coat = 'plaszcz' if ver != 2 else 'plaszcz_br'
    m = 1 if ver != 2 else -1
    lean = math.tan(math.radians(10))
    X = lambda x, z: m * x + m * lean * z        # sideways lean
    Y = lambda y, z: y + 0.22 - 0.05 * z         # a little forward
    P = lambda x, y, z: V(X(x, z), Y(y, z), z)
    # post: upright, behind the figure, its top under the shoulders
    t.limb('drewno', [((m * 0.25, 1.05, -0.9), 0.27), ((m * 0.55, 0.95, 2.4), 0.25), ((m * 0.72, 0.72, 4.55), 0.22)], 5, caps=(False, True))
    n = 9
    rg = lambda z, rx, ry, a0=0.0, jz=None, x=0, y=0: [V(X(x + rx * math.cos(a), z), Y(y + ry * math.sin(a), z), z + (jz(k) if jz else 0)) for k, a in enumerate(a0 + 2 * math.pi * k / n for k in range(n))]
    # straw skirt to the ground, spread at the foot
    t.loft('sloma', [rg(-0.5, 1.5, 1.35, jz=lambda k: 0), rg(0.25, 1.42, 1.25, 0.2), rg(2.3, 0.85, 0.72, 0.0)], top=True)
    for k in range(9):
        a = 2 * math.pi * (k + 0.3) / 9
        straw(t, P(1.27 * math.cos(a), 1.12 * math.sin(a), 0.75), (m * math.cos(a) * 0.9, math.sin(a) * 0.9, -1), r.uniform(0.75, 1.05), 0.16)
    # coat: torn hem, waist, chest, sloping shoulders
    hem = lambda k: (0.35 if k % 2 else -0.25) + r.uniform(-0.12, 0.12)
    R = [rg(1.75, 1.32, 1.12, 0.0, hem), rg(2.75, 0.86, 0.7, 0.1), rg(3.8, 1.08, 0.74, 0.0), rg(4.4, 0.86, 0.56, 0.1), rg(4.75, 0.34, 0.3, 0.0)]
    t.loft(coat, R, bot=P(0, 0, 2.2))
    if ver == 3:        # the belt stops short of the post on both sides, or the two would read as a cross
        lo, hi = rg(2.62, 0.93, 0.77, 0.1), rg(2.86, 0.93, 0.78, 0.1)
        px, gap = 0.57, 0.25 + 0.34
        cc = P(0, 0, 2.74)
        for i in range(n):
            j = (i + 1) % n
            a, b = (0.0, 1.0), None
            if min(lo[i].y, lo[j].y) > cc.y:
                x0, x1 = lo[i].x, lo[j].x           # x falls with the angle at the back
                c0, c1 = sorted((min(max((px + g - x0) / (x1 - x0), 0), 1) for g in (gap, -gap)))
                a, b = (0.0, c0), (c1, 1.0)
            for s in (a, b):
                if s and s[1] - s[0] > 0.02:
                    t.poly('ciemne', [lo[i].lerp(lo[j], s[0]), lo[i].lerp(lo[j], s[1]), hi[i].lerp(hi[j], s[1]), hi[i].lerp(hi[j], s[0])], cc)
    else:
        t.loft('ciemne', [rg(2.62, 0.92, 0.76, 0.1), rg(2.86, 0.92, 0.77, 0.1)])      # rope belt
    # arms
    h1 = [(P(0.5, 0, 4.5), 0.14), (P(0.86, 0, 4.12), 0.37), (P(1.18, -0.05, 3.25), 0.38), (P(1.18, -0.2, 2.35), 0.44)]
    t.limb(coat, [(tuple(p), q) for p, q in h1], 5, caps=(False, True))
    e = P(-1.5, -0.2, 3.1)
    h2 = [(P(-0.5, 0, 4.5), 0.14), (P(-0.9, 0, 4.1), 0.37), (e, 0.4), (P(-0.78, -0.92, 2.95), 0.4)]
    t.limb(coat, [(tuple(p), q) for p, q in h2], 5, caps=(False, True))
    for x, d in ((-0.12, (-0.25, -0.1, -1)), (0.05, (0.1, -0.3, -1)), (0.12, (0.35, 0.1, -1))):
        straw(t, P(1.18 + x, -0.2, 2.45), (m * d[0], d[1], d[2]), 0.62, 0.14)
    for dz, d in ((0.12, (1, -0.35, 0.15)), (-0.02, (1, -0.45, -0.2)), (-0.12, (1, -0.2, -0.5))):
        straw(t, P(-0.85, -0.92, 2.95 + dz), (m * d[0], d[1], d[2]), 0.65, 0.14)
    # collar of straw
    for a in (200, 255, 300, 340, 40, 110):
        a = math.radians(a)
        straw(t, P(0.22 * math.cos(a), 0.2 * math.sin(a), 4.72), (m * math.cos(a), math.sin(a), 0.05), 0.55, 0.13)
    # head: a stuffed sack, tipped towards the hanging arm
    hx, hz = X(0.05, 4.8), 5.28
    hy = Y(-0.08, 4.8)
    k = 7
    T = Matrix.Rotation(m * math.radians(9), 3, 'Y')
    hd = lambda x, y, z: V(hx, hy, hz) + T @ V(x, y, z)
    L = [[hd(rx * math.cos(a0 + 2 * math.pi * i / k), rx * 0.95 * math.sin(a0 + 2 * math.pi * i / k), z) for i in range(k)] for z, rx, a0 in ((-0.62, 0.3, 0), (-0.22, 0.68, 0.45), (0.28, 0.66, 0.0), (0.62, 0.4, 0.45))]
    t.loft('worek', L)
    bv = BVHTree.FromPolygons([v for f in t.f['worek'] for v in f], [(i, i + 1, i + 2) for i in range(0, 3 * len(t.f['worek']), 3)])

    def on(x, z, off=0.025):
        o = hd(x, -3, z)
        d = (T @ V(0, 1, 0))
        h = bv.ray_cast(o, d)
        return h[0] + h[1] * off
    seam = 'drewno' if ver == 3 else 'ciemne'
    # two odd buttons and a seam of short parallel stitches running down one cheek
    for x, z, s in ((-0.22, 0.02, 0.12), (0.24, 0.09, 0.07)) if ver == 3 else ((-0.22, 0.02, 0.1), (0.24, 0.09, 0.075)):
        Q = [on(x + s * math.cos(a), z + s * math.sin(a), 0.035) for a in (0.78, 2.35, 3.93, 5.5)]
        t.poly(seam, Q, V(hx, hy + 0.3, hz))
    for i in range(3 if ver == 3 else 4):
        x, z = 0.34 - 0.085 * i, -0.1 - 0.1 * i
        Q = [on(x - 0.085, z - 0.035), on(x + 0.085, z + 0.0), on(x + 0.08, z + 0.045), on(x - 0.085, z + 0.012)]
        t.poly(seam, Q, V(hx, hy + 0.3, hz))
    # patches
    bc = BVHTree.FromPolygons([v for f in t.f[coat] for v in f], [(i, i + 1, i + 2) for i in range(0, 3 * len(t.f[coat]), 3)])

    def patch(x, z, w, h, a):
        Q = []
        for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            px, pz = sx * w * math.cos(a) - sz * h * math.sin(a), sx * w * math.sin(a) + sz * h * math.cos(a)
            hh = bc.ray_cast(V(x + px, -4, z + pz), V(0, 1, 0))
            Q.append(hh[0] - V(0, 0.05, 0))
        t.poly('worek', Q, V(x, 0.5, z))
    patch(X(0.42, 3.6), 3.6, 0.24, 0.27, 0.2)
    # hat
    hk = 'ciemne' if ver == 1 else 'sloma'
    B = Matrix.Rotation(m * math.radians(15), 3, 'Y') @ Matrix.Rotation(math.radians(7), 3, 'X')
    H = V(hx + m * 0.08, hy, hz + 0.36)
    ht = lambda x, y, z: H + B @ V(m * x, y, z)
    k = 9
    R1 = 1.2 if ver == 1 else 1.42
    rim = [ht(R1 * w * math.cos(a), R1 * w * math.sin(a), z) for a, w, z in ((2 * math.pi * i / k, r.uniform(0.9, 1.08), r.uniform(-0.13, 0.1)) for i in range(k))]
    c = lambda rr, z, ox=0, oy=0: [ht(ox + rr * math.cos(2 * math.pi * i / k), oy + rr * math.sin(2 * math.pi * i / k), z) for i in range(k)]
    a, b = c(0.72, 0.16), c(0.5, 0.72, -0.08, 0.04)
    for i in range(k):
        j = (i + 1) % k
        t.tri(hk, rim[i], rim[j], a[j], ht(0, 0, -3))
        t.tri(hk, rim[i], a[j], a[i], ht(0, 0, -3))
        t.tri(hk, rim[i], rim[j], ht(0, 0, 0.02), ht(0, 0, 3))
    if ver == 1:
        t.loft(hk, [a, b], top=ht(-0.42, 0.1, 1.02))
    else:
        t.loft(hk, [a, b], top=ht(-0.05, 0, 0.72))
    # crow on the high shoulder (bent arm side)
    if ver != 2:
        crow(t, P(-0.8, 0.0, 4.42), math.radians(205), 1.1)
    else:
        crow(t, P(-0.8, 0.0, 4.42), math.radians(-25), 1.1)
    for T in t.f.values():      # 6.3 studs to the hat's top
        T[:] = [tuple(v * 0.95 for v in f) for f in T]
    return t


def v1_strach():
    return scarecrow(1)


def v3_strach():
    return scarecrow(3)


def v2_strach():
    return scarecrow(2)


# ---------------------------------------------------------------- v2: living willow fence, slate wall
def hedge2(seed, tall):
    """a band of woven willow rods; above it the same rods left to grow: one closed leafy skin drawn up into leaning tips"""
    t, r = M(seed), random.Random(seed)
    H, N = PITCH / 2, 5
    st = PITCH / N
    Z = (-0.7, 0.55, 1.5)
    xs = [-H + i * st for i in range(N + 1)]
    F = {}
    for s in (-1, 1):
        G = F[s] = []
        for i, x in enumerate(xs):
            e = i in (0, N)
            G.append([V(x + (0 if e else r.uniform(-0.4, 0.4)), s * 0.34 + (0 if e else 0.3 * (-1) ** (i + j)), z + (0 if e else r.uniform(-0.12, 0.12))) for j, z in enumerate(Z)])
        for i in range(N):
            for j in range(2):
                t.poly('plecionka', [G[i][j], G[i + 1][j], G[i + 1][j + 1], G[i][j + 1]], V((xs[i] + xs[i + 1]) / 2, -s * 5, Z[j]), start=(i + j) % 2)
    for i, s in ((0, -1), (N, 1)):
        a, b = F[-1][i], F[1][i]
        t.fan('plecionka', [a[0], a[1], a[2], b[2], b[1], b[0]], V(s * 12.3, 0, 0.5), V(0, 0, 0.5), skip=(5,))
    # leaves: columns alternate between tips and notches; a bundle of rods is one tip with its two flanks
    n = 2 * len(tall)
    X = [-H] + [-H + PITCH * (k + r.uniform(-0.38, 0.38)) / n for k in range(1, n)] + [H]
    top, L = [], {-1: [], 1: []}
    for k, x in enumerate(X):
        e, tip = k in (0, n), k % 2 == 1
        top.append(V(x, 0, 2.35) if e else V(x + r.uniform(-1.0, 1.0) * tip, r.uniform(-0.45, 0.45) * tip, tall[k // 2] if tip else r.uniform(1.95, 2.9)))
        for s in (-1, 1):
            w = 1.0 if e else (r.uniform(1.2, 1.45) if tip else r.uniform(0.7, 0.9))
            L[s].append((V(x, s * (0.45 if e else 0.5 + 0.12 * tip), 1.15 if e else (r.uniform(0.75, 1.0) if tip else r.uniform(1.2, 1.4))), V(x, s * w, 1.85 if e else r.uniform(1.65, 2.2))))
    for s in (-1, 1):
        for k in range(n):
            (a, m), (b, q) = L[s][k], L[s][k + 1]
            o = V((X[k] + X[k + 1]) / 2, 0, 1.6)
            light = (k + (s > 0)) % 2 == 0
            t.poly('witka_ciemna', [a, b, q, m], o, start=k % 2)
            P = [m, q, top[k + 1], top[k]]
            t.poly('witka_jasna' if light else 'witka_ciemna', P, o - V(0, 0, 0.5), start=(k + 1) % 2)
    for k, s in ((0, -1), (n, 1)):
        (a, m), (b, q) = L[-1][k], L[1][k]
        t.fan('witka_ciemna', [a, m, top[k], q, b], V(s * 12.7, 0, 1.6), V(0, 0, 1.6), skip=(4,))
    # single rods that shot up
    for k in range(3):
        c = 2 * r.randrange(1, len(tall)) if k else 4
        p = top[c] - V(0, 0, 0.5)
        for a, u in ((V(-0.34, -0.2, 0), 0), (V(0.34, -0.1, 0), 1), (V(0, 0.36, 0), 2)):
            b = (V(0.34, -0.1, 0), V(0, 0.36, 0), V(-0.34, -0.2, 0))[u]
            t.tri('witka_jasna', p + a, p + b, p + V(0.35 * (-1) ** k, 0.1, 1.75), p)
    return t


def v2_zywoplot_a():
    return hedge2(12, (3.2, 4.0, 2.8, 3.4, 4.2, 3.5, 2.7, 3.8, 3.1))


def v2_zywoplot_b():
    return hedge2(19, (3.7, 2.8, 3.3, 4.1, 3.6, 2.7, 3.2, 4.0, 3.0))


def wall2(seed, moss, gone, upright):
    """slate: thin courses that step in and out over each other, big flat slabs on top; gone: a slab slid off; upright: slates set on edge there"""
    t, r = M(seed), random.Random(seed)
    H = PITCH / 2
    Z = (-0.8, 0.3, 0.7, 1.05, 1.42)
    tones = ('lupek_jasny', 'lupek_ciemny')
    W = (0.92, 0.82, 0.86, 0.74)
    prof = [V(0, 0, 0)]
    prof = [p for j in range(4) for p in (V(0, W[j], Z[j]), V(0, W[j], Z[j + 1]))]
    for s in (-1, 1):
        for j in range(4):
            m = 3 + (j in (1, 2))
            cuts = [-H] + [-H + 24 * (k + r.uniform(-0.25, 0.25) + (0.2 if j % 2 else -0.15)) / m for k in range(1, m)] + [H]
            y = [W[j]] + [W[j] + r.uniform(-0.1, 0.13) for _ in range(m - 1)] + [W[j]]
            for i, (a, b) in enumerate(zip(cuts, cuts[1:])):
                key = tones[(i + j + (s > 0)) % 2]
                P = [V(a, s * y[i], Z[j]), V(b, s * y[i + 1], Z[j]), V(b, s * y[i + 1], Z[j + 1]), V(a, s * y[i], Z[j + 1])]
                t.poly(key, P, V((a + b) / 2, 0, Z[j]))
                t.poly('mech' if (s, i, j) in moss else key, [P[3], P[2], V(b, s * 0.5, Z[j + 1]), V(a, s * 0.5, Z[j + 1])], V(a, 0, -9))
    t.poly('lupek_ciemny', [V(-H, -0.5, Z[4]), V(H, -0.5, Z[4]), V(H, 0.5, Z[4]), V(-H, 0.5, Z[4])], V(0, 0, 0))
    # top slabs
    n = 7
    cuts = [-H] + [-H + 24 * (k + r.uniform(-0.25, 0.25)) / n for k in range(1, n)] + [H]
    for i, (a, b) in enumerate(zip(cuts, cuts[1:])):
        if i == gone:
            continue
        e0, e1 = i == 0, i == n - 1
        key = tones[(i + seed) % 2]
        a, b = a - (0 if e0 else 0.1), b + (0 if e1 else 0.1)
        dz, tl, tr = (i % 2) * 0.07, 0 if e0 else r.uniform(-0.06, 0.13), 0 if e1 else r.uniform(-0.06, 0.13)
        jy = lambda e: 1.0 if e else r.uniform(0.92, 1.14)
        lo = [V(a, -jy(e0), 1.38), V(b, -jy(e1), 1.38), V(b, jy(e1), 1.38), V(a, jy(e0), 1.38)]
        hi = [p + V((0 if (e0 and k in (0, 3)) or (e1 and k in (1, 2)) else (0.1 if k in (0, 3) else -0.1)), 0.06 if p.y < 0 else -0.06, 0.36 + (dz if not ((e0 and k in (0, 3)) or (e1 and k in (1, 2))) else 0) + (tl if k in (0, 3) else tr)) for k, p in enumerate(lo)]
        cc = V((a + b) / 2, 0, 1.5)
        t.loft(key, [lo, hi])
        t.poly('mech' if (0, i) in moss else key, hi, cc - V(0, 0, 1), start=i % 2)
        t.poly(key, lo, cc + V(0, 0, 1))        # the overhang from below
    if gone is not None:        # slates set on edge where the slab is missing
        a, b = cuts[gone] + 0.25, cuts[gone + 1] - 0.25
        for k in range(upright):
            x = a + (b - a) * (k + 0.5) / upright
            t.box(tones[k % 2], (x, r.uniform(-0.08, 0.08), 1.3), (0.42, 1.5, r.uniform(0.55, 0.8)), r.uniform(-0.1, 0.1), 0.42, 0.05, 0.86)
    for s in (-1, 1):
        o = V(s * H, 0, 0)
        P = [o + V(0, -p.y, p.z) for p in prof] + [o + p for p in reversed(prof)]
        t.fan('lupek_ciemny', P, o + V(s * 0.3, 0, 0.4), V(0, 0, 0.4), skip=(len(P) - 1,))
    return t


def slab(t, key, x, y, z, a, b, h, yaw, tilt):
    t.box(key, (x, y, z), (a, b, h), yaw, tilt, 0.08, 0.92)


def v2_murek_a():
    t = wall2(4, {(-1, 1, 0), (1, 2, 2), (0, 1), (0, 5)}, 3, 3)
    slab(t, 'lupek_jasny', 1.2, -1.75, -0.2, 2.6, 1.3, 0.45, 0.35, 0.12)
    return t


def v2_murek_b():
    t = wall2(9, {(1, 1, 0), (-1, 2, 2), (0, 5)}, 1, 3)
    slab(t, 'lupek_ciemny', -6.6, 1.75, -0.2, 2.4, 1.2, 0.42, -0.5, -0.1)
    return t


def v2_przelaz():
    """stile of long slates pushed through the wall like shelves, standing slates on both sides of the way, a post"""
    t = M(15)
    for s in (-1, 1):
        t.box('lupek_ciemny', (0.35, s * 1.95, -0.5), (2.1, 1.3, 1.1), 0.07 * s, 0, 0.07, 0.95)
    t.box('lupek_jasny', (-0.05, 0, 0.88), (2.3, 3.3, 0.42), 0.05, 0.02, 0.07, 0.96, bottom=True)
    t.box('lupek_ciemny', (0.1, 0, 1.3), (2.5, 1.9, 0.5), -0.04, 0, 0.06, 0.95)
    t.box('lupek_jasny', (0.05, 0, 1.8), (2.7, 1.75, 0.32), 0.05, -0.02, 0.06, 0.95, bottom=True)
    t.box('lupek_ciemny', (-1.72, 0, -0.8), (0.5, 1.9, 3.35), 0.06, -0.07, 0.09, 0.7)
    t.box('lupek_jasny', (1.75, 0.05, -0.8), (0.45, 1.7, 3.1), -0.05, 0.06, 0.09, 0.72)
    t.limb('drewno', [((2.25, 0.1, -0.8), 0.32), ((2.2, 0.08, 1.8), 0.29), ((2.32, 0.02, 4.1), 0.25), ((2.33, 0.02, 4.3), 0.13)], 6, caps=(False, True))
    return t


def v2_furtka():
    """woven gate: a panel of withies between two bars, its upper edge sagging"""
    t = M(16)
    posts(t, 'drewno', 3.0, 3.6)
    R = Matrix.Rotation(math.radians(-14), 3, 'Z')
    O = V(-2.5, -0.05, 0)
    q = lambda x, y, z: O + R @ V(x, y, 0) + V(0, 0, z)
    for x, h in ((0.1, 3.35), (4.8, 3.1)):
        t.limb('drewno', [(tuple(q(x, 0, 0.25)), 0.2), (tuple(q(x, 0, h)), 0.17)], 4, caps=(True, True))
    X, Zs = (0.1, 1.3, 2.45, 3.6, 4.8), (0.45, 1.05, 1.65, 2.2, 2.75)
    for s in (-1, 1):
        g = [[q(x, s * 0.09 + 0.16 * (-1) ** (i + j) * (0 < i < 4), z + (0.12 * abs(x - 2.45) / 2.4 if j == 4 else 0)) for j, z in enumerate(Zs)] for i, x in enumerate(X)]
        for i in range(4):
            for j in range(4):
                P = [g[i][j], g[i + 1][j], g[i + 1][j + 1], g[i][j + 1]]
                t.poly('plecionka' if j % 2 else 'drewno_jasne', P, q(X[i] + 0.6, -s * 5, Zs[j]), start=(i + j) % 2)
        if s < 0:
            f = g
    for i in range(4):
        t.poly('drewno_jasne', [f[i][4], f[i + 1][4], g[i + 1][4], g[i][4]], q(X[i], 0, -9))
        t.poly('plecionka', [f[i][0], f[i + 1][0], g[i + 1][0], g[i][0]], q(X[i], 0, 9))
    return t


NAMES = ('zywoplot_a', 'zywoplot_b', 'murek_a', 'murek_b', 'strach', 'przelaz', 'furtka')
LIMIT = {'zyw': (220, 3), 'mur': (260, 3), 'str': (500, 5), 'prz': (200, 3), 'fur': (200, 3)}
LIMIT3 = {'zyw': (260, 3)}      # raised by the critic for v3


def main(vers):
    txt = os.path.join(HERE, 'budzet.txt')
    rows = [l for l in open(txt).read().splitlines()[1:] if l[:2] not in vers] if os.path.exists(txt) else []
    for ver in vers:
        for nm in NAMES:
            bpy.ops.wm.read_factory_settings(use_empty=True)
            _, obs = globals()[f'{ver}_{nm}']().build(nm, ver)
            n = sum(len(o.data.polygons) for o in obs)
            pts = [v.co for o in obs for v in o.data.vertices]
            lo, hi = ([f(p[i] for p in pts) for i in range(3)] for f in (min, max))
            lim = (LIMIT3 if ver == 'v3' else {}).get(nm[:3]) or LIMIT[nm[:3]]
            rows.append(f'{ver} {nm:11} {n:4}/{lim[0]} tris {len(obs)}/{lim[1]} siatki   x {lo[0]:6.2f}..{hi[0]:5.2f}  y {lo[1]:5.2f}..{hi[1]:4.2f}  z {lo[2]:5.2f}..{hi[2]:4.2f}' + ('' if n <= lim[0] and len(obs) <= lim[1] else '  PONAD LIMIT'))
            bpy.ops.export_scene.gltf(filepath=os.path.join(HERE, f'{ver}_{nm}.glb'), export_format='GLB', export_yup=True, export_apply=True)
    rows.sort()
    open(txt, 'w').write('\n'.join(['wersja model tris/limit siatki/limit pudlo (Blender, study)'] + rows) + '\n')
    print('\n'.join(rows))


if __name__ == '__main__':
    main(sys.argv[1:] or ('v1', 'v2', 'v3'))
