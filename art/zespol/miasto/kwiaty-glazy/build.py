"""miasto.kwiaty-glazy (R23 no. 2, prefix kwi): meadow clumps, the pond's boulders, reeds and lilies.

    python3 build.py [v1|v2|v3]   -> <v>_<model>.glb, <v>.glb (side by side), budzet_<v>.txt

v1  low full clumps, rounded split boulders, bulrush, white lilies.
v2  tall sparse stems over a few bent leaves, tilted slabs, plumed reed, yellow pond lilies.
v3  the mix after the critic: v1's low clumps, bulrush and lilies, v2's lupins (lower) and slabs, all touched up;
    collide.py fits the boulders' collision boxes.

1 unit = 1 stud, Z up, front -Y. Clumps: z 0 = the ground, stems start 0.15 under it. Boulders, reeds and lilies:
z 0 = the water level (the wet band stays on it at any scale). Every blade and flower is a closed or two-faced piece:
Roblox draws front faces only.
"""
import bpy, bmesh, math, os, random, sys
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
COL = {
    'lisc': ('#5E7A40', 'SmoothPlastic'), 'lisc_ciemny': ('#486237', 'SmoothPlastic'), 'trawa': ('#74854A', 'SmoothPlastic'),
    'bialy': ('#CBC5B4', 'SmoothPlastic'), 'zolty': ('#C29E3E', 'SmoothPlastic'), 'fiolet': ('#75639B', 'SmoothPlastic'),
    'mak': ('#8E4238', 'SmoothPlastic'), 'klos': ('#B39C60', 'SmoothPlastic'),
    'kamien': ('#757068', 'Slate'), 'jasny': ('#8C867D', 'Slate'), 'mokry': ('#3F3D39', 'Slate'), 'porost': ('#7E8258', 'Grass'),
    'trzcina': ('#74803F', 'SmoothPlastic'), 'trzcina_ciemna': ('#4F6236', 'SmoothPlastic'), 'palka': ('#4E3526', 'SmoothPlastic'),
    'pioropusz': ('#8E7A5C', 'SmoothPlastic'), 'lilia_lisc': ('#4C6B3B', 'SmoothPlastic'), 'lilia_ciemna': ('#365030', 'SmoothPlastic'),
}
LIMIT = {'biale': (60, 2), 'zolte': (60, 2), 'fiolet': (60, 2), 'maki': (60, 2), 'klosy': (60, 2),
         'glaz_a': (250, 4), 'glaz_b': (250, 4), 'glaz_c': (250, 4), 'trzciny': (120, 3), 'lilie': (120, 3)}
COL_V3 = {'mak': ('#7A3E36', 'SmoothPlastic'), 'porost': ('#6B6E4B', 'Grass')}
VER = 'v1'
UP = Vector((0, 0, 1))


def srgb(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)


def pol(a, r, z=0.0, c=(0, 0)):
    a = math.radians(a)
    return Vector((c[0] + r * math.cos(a), c[1] + r * math.sin(a), z))


class Geo:
    def __init__(self, seed):
        self.r = random.Random(seed)
        self.f = {}
        self.rocks = []

    def tri(self, key, *p):
        self.f.setdefault(key, []).append(tuple(Vector(v) for v in p))

    # ---- plants
    def spike(self, key, base, tip, w, flat=0.5):
        """Three-sided blade from base to tip, its broad side outwards (3 triangles)."""
        base, tip = Vector(base), Vector(tip)
        d = Vector((tip.x - base.x, tip.y - base.y, 0))
        d = d.normalized() if d.length > 0.02 else pol(self.r.uniform(0, 360), 1)
        s = Vector((-d.y, d.x, 0))
        P = [base - d * w * flat, base + d * w * flat - s * w, base + d * w * flat + s * w]
        for k in range(3):
            self.tri(key, P[k], P[(k + 1) % 3], tip)

    def lance(self, key, a, m, b, w):
        """Bent leaf a - m - b, widest at m, seen from both sides (4 triangles)."""
        a, m, b = map(Vector, (a, m, b))
        s = (b - a).cross(UP)
        s = (s.normalized() if s.length > 0.01 else Vector((1, 0, 0))) * w
        l, r = m - s, m + s
        for t in ((a, r, l), (l, r, b)):
            self.tri(key, *t), self.tri(key, *t[::-1])

    def spindle(self, key, a, b, w, n=3, at=0.4, turn=0.0):
        """Closed spindle a - b, widest at `at` (2 n triangles)."""
        a, b = Vector(a), Vector(b)
        d = (b - a).normalized()
        u = d.cross(UP if abs(d.z) < 0.9 else Vector((0, 1, 0))).normalized()
        v = d.cross(u)
        c = a.lerp(b, at)
        R = [c + (u * math.cos(t) + v * math.sin(t)) * w for t in (turn + 2 * math.pi * k / n for k in range(n))]
        for k in range(n):
            p, q = R[k], R[(k + 1) % n]
            self.tri(key, a, q, p), self.tri(key, p, q, b)

    def frame(self, tilt, yaw):
        return Matrix.Rotation(math.radians(yaw), 3, 'Z') @ Matrix.Rotation(math.radians(tilt), 3, 'Y')

    def daisy(self, key, c, r0, tilt, yaw, n=5, h=0.22, fill=0.78):
        """n petals, each widest at its outer edge, gaps between them, falling away from the heart (n triangles)."""
        M, c = self.frame(tilt, yaw), Vector(c)
        ph = self.r.uniform(0, 6.28)
        q = lambda a, r1, z: c + M @ Vector((r1 * math.cos(a), r1 * math.sin(a), z))
        for k in range(n):
            a, w = ph + 2 * math.pi * (k + self.r.uniform(-0.06, 0.06)) / n, math.pi / n * fill
            o = r0 * self.r.uniform(0.88, 1.1)
            self.tri(key, q(a + math.pi, r0 * 0.12, r0 * h), q(a - w, o, self.r.uniform(-0.03, 0.03)), q(a + w, o, self.r.uniform(-0.03, 0.03)))

    def cup(self, key, c, r0, h, tilt, yaw, n=5):
        """Poppy: an open bowl with a sunk lid (2 n - 2 triangles)."""
        M, c = self.frame(tilt, yaw), Vector(c)
        ph = self.r.uniform(0, 6.28)
        R = [c + M @ Vector((r0 * math.cos(a), r0 * math.sin(a), h * self.r.uniform(0.75, 1.2))) for a in (ph + 2 * math.pi * k / n for k in range(n))]
        for k in range(n):
            self.tri(key, c, R[(k + 1) % n], R[k])
        for k in range(1, n - 1):
            self.tri(key, R[0], R[k], R[k + 1])

    def bowl(self, key, c, r0, h, tilt, yaw, n=5):
        """Poppy: a round bowl, 3-sided at its foot, n petals at the rim, a sunk lid (2 n + 1 triangles)."""
        M, c = self.frame(tilt, yaw), Vector(c)
        ph = self.r.uniform(0, 6.28)
        at = lambda a, q, z: c + M @ Vector((q * math.cos(a), q * math.sin(a), z))
        A = [2 * math.pi * k / n for k in range(n)]
        B = [2 * math.pi * k / 3 for k in range(3)]
        R = [at(ph + a, r0 * self.r.uniform(0.92, 1.08), h * self.r.uniform(0.82, 1.12)) for a in A]
        F = [at(ph + b, r0 * 0.6, h * 0.22) for b in B]
        i = j = 0
        while i < n or j < 3:       # stitch the two rings
            if j == 3 or (i < n and (i + 1) / n <= (j + 1) / 3 + 1e-6):
                self.tri(key, F[j % 3], R[(i + 1) % n], R[i % n])
                i += 1
            else:
                self.tri(key, F[j % 3], F[(j + 1) % 3], R[i % n])
                j += 1
        for k in range(1, n - 1):
            self.tri(key, R[0], R[k], R[k + 1])

    def cattail(self, key, a, b, w):
        a, b = Vector(a), Vector(b)
        P = [[p + pol(120 * k + 20, w) for k in range(3)] for p in (a, b)]
        for k in range(3):
            m = (k + 1) % 3
            self.tri(key, P[0][k], P[0][m], P[1][m]), self.tri(key, P[0][k], P[1][m], P[1][k])
            self.tri(key, P[1][k], P[1][m], b + (b - a).normalized() * w)

    def pad(self, key, c, r0, yaw, n=8, z=0.05, notch=24):
        c = Vector((c[0], c[1], 0))
        A = [math.radians(yaw + notch + (360 - 2 * notch) * k / (n - 1)) for k in range(n)]
        R = [c + Vector((r0 * math.cos(a), r0 * math.sin(a), 0)) * self.r.uniform(0.92, 1.07) + UP * (z - 0.02) for a in A]
        m = c + pol(yaw, r0 * 0.16) + UP * (z + 0.07)
        for k in range(n - 1):
            self.tri(key, m, R[k], R[k + 1])

    def lily(self, key, c, r0, n=6, heart=None):
        """Pointed petals, two-faced, round a small heart."""
        c = Vector(c)
        ph = self.r.uniform(0, 60)
        for k in range(n):
            a = ph + 360 * k / n
            low, up = (k % 2 == 0), (0.28 if k % 2 == 0 else 0.7)
            w = 38 if low else 30
            t = (c + pol(a - w, r0 * 0.45), c + pol(a + w, r0 * 0.45), c + pol(a, r0 * (1.05 if low else 0.8), r0 * up))
            self.tri(key, *t), self.tri(key, *t[::-1])
        if heart:
            self.spike(heart, c, c + UP * r0 * 0.4, r0 * 0.2, 1)

    # ---- stone
    def rock(self, c, size, cuts, yaw=0.0, tilt=(0, 0), wet=0.4, lean=(0.03, 0.02), slope=None, tones=('kamien', 'kamien')):
        """A block with its corners knocked off by planes (nx, ny, nz, share of the half size kept) in the block's
        frame; everything under the tilted waterline `wet` takes the wet tone."""
        r = self.r
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=2.0)
        for v in bm.verts:      # no two sides parallel
            v.co += Vector([r.uniform(-0.09, 0.09) for _ in range(3)])
        bmesh.ops.convex_hull(bm, input=bm.verts)

        def cut(n, k, clear=True):
            n = Vector(n).normalized()
            g = bm.verts[:] + bm.edges[:] + bm.faces[:]
            q = bmesh.ops.bisect_plane(bm, geom=g, plane_co=n * k, plane_no=n, clear_outer=clear, dist=1e-4)
            if clear:
                e = [x for x in q['geom_cut'] if isinstance(x, bmesh.types.BMEdge)]
                if e:
                    bmesh.ops.holes_fill(bm, edges=e, sides=0)
        for *n, k in cuts:
            cut(n, k)
        M = Matrix.Translation(Vector(c)) @ Matrix.Rotation(math.radians(yaw), 4, 'Z') @ Matrix.Rotation(math.radians(tilt[0]), 4, 'X') @ Matrix.Rotation(math.radians(tilt[1]), 4, 'Y') @ Matrix.Diagonal((*(s / 2 for s in size), 1))
        bmesh.ops.transform(bm, matrix=M, verts=bm.verts)
        P = []
        for v in bm.verts:
            if all((v.co - q).length > 0.14 for q in P):
                P.append(v.co.copy())
        bm.free()
        bm = bmesh.new()
        for q in P:
            bm.verts.new(q)
        bmesh.ops.convex_hull(bm, input=bm.verts[:])
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
        bmesh.ops.dissolve_limit(bm, angle_limit=0.12, verts=bm.verts[:], edges=bm.edges[:])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        assert all(len(e.link_faces) == 2 for e in bm.edges)
        solid = [(f.normal.copy(), f.calc_center_median().copy()) for f in bm.faces]
        n = Vector((*lean, 1)).normalized()
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=Vector((c[0], c[1], wet)), plane_no=n, dist=1e-3)
        faces = []
        for f in bm.faces:
            below = (f.calc_center_median() - Vector((c[0], c[1], wet))).dot(n) < 0
            faces.append((below, f.normal.copy(), [v.co.copy() for v in f.verts]))
        bm.free()
        self.rocks.append((solid, faces, tones))

    def lichen(self, i, face, at, r0, n=6, key='porost'):
        """Ragged patch on the face-th most upward dry facet of rock i, `at` in its plane."""
        dry = sorted((f for f in self.rocks[i][1] if not f[0]), key=lambda f: -f[1].z)
        _, nrm, P = dry[face]
        rough, low = 0.15, 0.62
        if VER == 'v3':     # rounder patches, on the tops only
            n, rough, low = n + 2, 0.1, 0.82
            assert nrm.z > 0.8, nrm
        c = sum(P, Vector()) / len(P)
        u = nrm.cross(Vector((0, 1, 0))).normalized()
        v = nrm.cross(u)
        c = c + u * at[0] + v * at[1]
        ph, R = self.r.uniform(0, 6), []
        for k in range(n):
            a = ph + 2 * math.pi * k / n
            d = u * math.cos(a) + v * math.sin(a)
            q = r0 * (1.0 if k % 2 else low) * self.r.uniform(1 - rough, 1 + rough)
            for p, w in zip(P, P[1:] + P[:1]):      # stay on the facet
                o = (w - p).cross(nrm)
                if d.dot(o) > 1e-6:
                    q = min(q, max(0.02, (p - c).dot(o) / d.dot(o) * 0.97))
            R.append(c + d * q + nrm * 0.025)
        for k in range(1, n - 1):
            self.tri(key, R[0], R[k], R[k + 1])
            a, b, d = self.f[key][-1]
            if (b - a).cross(d - a).dot(nrm) < 0:
                self.f[key][-1] = (a, d, b)

    def finish(self):
        for i, (_, faces, tones) in enumerate(self.rocks):
            for below, n, P in faces:
                if n.z < -0.6 and max(p.z for p in P) < -1:          # the underside in the mud
                    continue
                m = sum(P, Vector()) / len(P)
                if any(j != i and all((p * 0.96 + m * 0.04 - q).dot(o) < -0.01 for p in P + [m] for o, q in s[0]) for j, s in enumerate(self.rocks)):
                    continue
                key = 'mokry' if below else tones[1] if n.z > 0.55 else tones[0]
                for k in range(1, len(P) - 1):
                    self.tri(key, P[0], P[k], P[k + 1])
        return self

    def build(self, name):
        root = bpy.data.objects.new('kwi_' + name, None)
        bpy.context.scene.collection.objects.link(root)
        out = []
        for key, T in self.f.items():
            hexc, mat = (COL_V3 if VER == 'v3' else {}).get(key) or COL[key]
            bm = bmesh.new()
            for t in T:
                bm.faces.new([bm.verts.new(v) for v in t])
            me = bpy.data.meshes.new(f'kwi_{name}_{key}__{mat}')
            bm.to_mesh(me)
            bm.free()
            m = bpy.data.materials.get('kwi_' + key)
            if not m:
                m = bpy.data.materials.new('kwi_' + key)
                m.use_nodes = True
                p = m.node_tree.nodes['Principled BSDF']
                p.inputs['Base Color'].default_value = (*srgb(hexc), 1)
                p.inputs['Roughness'].default_value = 0.6 if key == 'mokry' else 1.0
                p.inputs['Specular IOR Level'].default_value = 0.4 if key == 'mokry' else 0.0
                m.use_backface_culling = True
            me.materials.append(m)
            o = bpy.data.objects.new(me.name, me)
            o.parent = root
            bpy.context.scene.collection.objects.link(o)
            out.append(o)
        return root, out


# ---------------------------------------------------------------- v1: low full clumps
def ring(g, key, n, r0, r1, h0, h1, w, a0=0.0):
    """n blades round the clump, leaning out"""
    for k in range(n):
        a = a0 + 360 * k / n + g.r.uniform(-14, 14)
        g.spike(key, pol(a, r0 * g.r.uniform(0.6, 1.2), -0.15), pol(a + g.r.uniform(-15, 15), r1 * g.r.uniform(0.75, 1.15), g.r.uniform(h0, h1)), w)


def v1_flowers(seed, key, heads, r0):
    g = Geo(seed)
    for a, r, z in heads:
        g.spike('lisc', pol(a, r * 0.35, -0.15), pol(a, r, z + 0.02), 0.055, 1)
        g.daisy(key, pol(a, r, z), r0 * g.r.uniform(0.85, 1.12), g.r.uniform(1, 9), a)
    ring(g, 'lisc', 6, 0.25, 0.85, 0.6, 0.95, 0.15, 20)
    return g


def v1_biale():
    return v1_flowers(3, 'bialy', ((20, 0.6, 1.0), (95, 0.45, 1.33), (165, 0.7, 0.9), (235, 0.55, 1.2), (310, 0.62, 0.8)), 0.29)


def v1_zolte():
    return v1_flowers(8, 'zolty', ((0, 0.3, 1.3), (70, 0.72, 0.85), (150, 0.55, 1.12), (215, 0.75, 0.75), (290, 0.6, 1.02)), 0.26)


def v1_fiolet():
    """meadow sage: three short thick spikes of two whorls"""
    g = Geo(5)
    for a, r, z, h in ((15, 0.4, 0.55, 0.95), (140, 0.5, 0.4, 0.8), (255, 0.55, 0.45, 0.68)):
        p = pol(a, r, z)
        g.spike('lisc', pol(a, r * 0.4, -0.15), p + UP * 0.12, 0.07, 1)
        for t0, t1, w in ((0, 0.66, 0.2), (0.4, 1.05, 0.14)):
            g.spindle('fiolet', p + UP * h * t0, p + pol(a, 0.12 * t1, h * t1), w, at=0.3, turn=a + 80 * t0)
    ring(g, 'lisc', 5, 0.25, 0.95, 0.5, 0.85, 0.17, 65)
    return g


def v1_maki():
    g = Geo(12)
    for a, r, z, s in ((35, 0.5, 1.02, 0.31), (130, 0.62, 0.72, 0.28), (215, 0.38, 1.12, 0.33), (310, 0.7, 0.66, 0.27)):
        g.spike('lisc', pol(a, r * 0.3, -0.15), pol(a, r, z + 0.05), 0.055, 1)
        g.cup('mak', pol(a, r, z), s, 0.3, g.r.uniform(4, 13), a)
    ring(g, 'lisc', 5, 0.25, 0.9, 0.5, 0.85, 0.16, 80)
    return g


def v1_klosy():
    g = Geo(21)
    for a, r, z in ((30, 0.45, 1.0), (100, 0.62, 0.78), (165, 0.3, 1.12), (235, 0.6, 0.9), (310, 0.66, 0.84)):
        g.spike('trawa', pol(a, r * 0.3, -0.15), pol(a, r, z), 0.05, 1)
        g.spindle('klos', pol(a, r * 0.95, z - 0.12), pol(a, r + 0.2, z + 0.42), 0.062, at=0.35)
    ring(g, 'trawa', 5, 0.25, 0.95, 0.6, 1.0, 0.16, 0)
    return g


CH = [(1, 0.2, 0.55, 1.05), (-0.8, 0.5, 0.7, 1.0), (0.1, -1, 0.6, 1.02), (0.3, 1, 0.5, 1.02), (1, -1, 0.1, 1.12), (-1, -0.8, 0.2, 1.1), (-0.9, 1, 0, 1.15), (0.9, 1, -0.1, 1.18)]


def reeds(g, at, n, tail, h, key='trzcina'):
    for k in range(n):
        a = 360 * k / n + g.r.uniform(-20, 20)
        p = pol(a, 0.22, -2.2, at)
        g.spike(key, p, pol(a, g.r.uniform(0.4, 0.95), h * g.r.uniform(0.6, 1), at), 0.19)
    for k in range(tail):
        p = pol(130 * k + 40, 0.18 + 0.2 * k, 0, at)
        t = h * (1.1 - 0.16 * k)
        g.spike(key, p - UP * 2.2, p + UP * t, 0.05, 1)
        g.cattail('mokry', p + UP * (t - 0.75), p + UP * (t - 0.15), 0.1)


def v1_glaz_a():
    """a round boulder split in two, its lower half slid out, reeds in the lee"""
    g = Geo(4)
    g.rock((-0.75, 0.2, -2.2), (4.3, 4.3, 8.4), CH + [(-0.2, -0.3, 1, 0.92)], 10, (4, -5), 0.42)
    g.rock((1.75, -0.35, -2.7), (2.9, 3.6, 7.4), [(1, 0.1, 0.45, 0.95), (0.2, -1, 0.5, 0.95), (0.4, 1, 0.4, 1.0), (1, -1, 0.2, 1.1), (-0.3, 0.1, 1, 0.95), (1, 1, 0, 1.12)], -14, (3, 9), 0.36, (-0.03, 0.03))
    g.rock((-1.9, -2.2, -2.5), (2.0, 1.7, 6.6), [(1, 0, 0.6, 0.95), (-1, 0.2, 0.5, 0.95), (0, -1, 0.5, 0.95), (1, -1, 0, 1.1)], 35, (6, 0), 0.4)
    g.lichen(0, 0, (0.15, -0.1), 1.0)
    g.lichen(0, 2, (0.0, 0.1), 0.7, 5)
    g.lichen(1, 0, (0.1, 0.1), 0.6, 5)
    reeds(g, (1.5, -2.5), 6, 2, 2.9)
    return g


def v1_glaz_b():
    """a tall leaning stone, the rock's crumbled shoulder beside it"""
    g = Geo(9)
    g.rock((0.2, 0.3, -1.6), (4.5, 3.7, 9.4), CH[:3] + [(0.9, 0.1, 1, 0.74), (-0.55, -0.25, 1, 0.86), (0.2, -0.8, 1, 1.0), (-1, 0.5, 0.25, 0.98), (1, -1, 0.1, 1.08), (-1, -0.8, 0.2, 1.08), (-0.9, 1, 0, 1.15), (0.9, 1, -0.1, 1.18)], -20, (-6, 9), 0.45, (0.04, 0.02), tones=('kamien', 'jasny'))
    g.rock((1.95, -0.9, -2.55), (3.0, 2.8, 7.0), CH[:6], 25, (5, -6), 0.36, tones=('kamien', 'jasny'))
    g.rock((-1.9, -1.35, -2.6), (2.2, 2.1, 6.6), CH[:5], 60, (0, 5), 0.32, tones=('kamien', 'jasny'))
    g.rock((-1.2, 1.3, -2.2), (3.0, 2.2, 7.6), CH[:6] + [(-0.5, 0.2, 1, 0.9)], 15, (6, -4), 0.4, tones=('kamien', 'jasny'))
    g.lichen(0, 0, (-0.2, 0.1), 0.85)
    g.lichen(1, 0, (0, 0), 0.7, 5)
    g.lichen(3, 0, (0, 0), 0.6, 5)
    g.lichen(0, 3, (0, 0.2), 0.7, 5)
    return g


def v1_glaz_c():
    """low washed stones in a row, reeds between"""
    g = Geo(17)
    g.rock((-1.8, 0.1, -2.5), (3.9, 3.5, 7.4), CH[:6] + [(0.2, 0.1, 1, 0.95)], 15, (3, -4), 0.36)
    g.rock((1.25, 0.5, -2.45), (3.3, 2.9, 7.4), CH[:6] + [(-0.3, -0.1, 1, 0.93)], -30, (-4, 5), 0.42)
    g.rock((0.6, -1.75, -2.65), (2.1, 1.8, 6.6), CH[:4], 50, (4, 0), 0.3)
    g.lichen(0, 0, (0.1, 0), 0.85)
    g.lichen(1, 0, (-0.1, 0.1), 0.8)
    reeds(g, (-0.55, -1.75), 4, 0, 2.3)
    reeds(g, (2.9, -0.7), 5, 1, 2.9)
    return g


def v1_trzciny():
    """bulrush: a broad clump of blades with brown heads"""
    g = Geo(31)
    for k in range(20):
        a = 137.5 * k
        q = 0.28 * math.sqrt(k)
        h = g.r.uniform(2.3, 3.6) * (1 - 0.13 * q)
        g.spike('trzcina' if k % 3 else 'trzcina_ciemna', pol(a, q, -2.2), pol(a + g.r.uniform(-20, 20), q + g.r.uniform(0.2, 0.95), h), 0.21)
    for i, (a, q, h) in enumerate(((20, 0.3, 4.1), (110, 0.75, 3.5), (190, 0.5, 3.8), (255, 0.95, 3.2), (320, 0.85, 3.6))):
        t = pol(a, q + 0.2, h)
        b = pol(a, q, -2.2)
        g.spike('trzcina_ciemna', b, t, 0.055, 1)
        d = (t - b).normalized()
        if VER == 'v3':
            g.cattail('palka', t - d * (0.775 if i in (1, 3) else 1.0), t - d * 0.25, 0.1)
        else:
            g.cattail('palka', t - d * 1.0, t - d * 0.25, 0.125)
    return g


def v1_lilie():
    g = Geo(41)
    for i, (x, y, r, w) in enumerate(((0, 0, 0.85, 40), (1.5, 0.35, 0.7, 200), (0.55, 1.35, 0.62, 120), (-1.45, 0.55, 0.72, 300), (-0.95, -1.15, 0.66, 80), (0.85, -1.25, 0.75, 250), (2.35, -0.85, 0.5, 10), (-2.3, -0.5, 0.48, 160), (-0.75, 1.85, 0.45, 220))):
        g.pad('lilia_ciemna' if i % 3 == 1 else 'lilia_lisc', (x, y), r, w, z=0.05 + 0.012 * i)
    g.lily('bialy', (0.72, 0.42, 0.12), 0.55)
    g.lily('bialy', (-1.0, -0.2, 0.12), 0.47)
    g.lily('bialy', (1.6, -0.75, 0.12), 0.4)
    return g


# ---------------------------------------------------------------- v2: tall sparse stems, tilted slabs
def leaves(g, key, n, r1, h, w, a0=0.0):
    """a loose rosette of bent leaves lying outwards"""
    for k in range(n):
        a = a0 + 360 * k / n + g.r.uniform(-18, 18)
        q = r1 * g.r.uniform(0.75, 1.2)
        g.lance(key, pol(a, 0.05, -0.12), pol(a, q * 0.55, h * g.r.uniform(0.8, 1.2)), pol(a + g.r.uniform(-12, 12), q, h * g.r.uniform(0.25, 0.75)), w * g.r.uniform(0.85, 1.15))


def v2_flowers(seed, key, heads, r0, n):
    g = Geo(seed)
    for a, r, z in heads:
        g.spike('lisc', pol(a, r * 0.2, -0.15), pol(a, r, z + 0.02), 0.045, 1)
        g.daisy(key, pol(a, r, z), r0 * g.r.uniform(0.8, 1.15), g.r.uniform(1, 9), a, n=n, h=0.2, fill=0.72)
    leaves(g, 'lisc', 6, 0.8, 0.42, 0.13, 15)
    return g


def v2_biale():
    return v2_flowers(6, 'bialy', ((25, 0.55, 1.5), (140, 0.4, 2.05), (215, 0.7, 1.2), (320, 0.45, 1.75)), 0.31, 6)


def v2_zolte():
    return v2_flowers(14, 'zolty', ((60, 0.5, 1.8), (175, 0.65, 1.3), (250, 0.3, 2.1), (345, 0.7, 1.5)), 0.3, 5)


def v2_fiolet():
    """lupins: three tall spires of whorls"""
    g = Geo(15)
    for a, r, z, h in ((20, 0.4, 0.85, 1.25), (150, 0.5, 0.6, 1.0), (265, 0.55, 0.7, 0.8)):
        p = pol(a, r, z)
        g.spike('lisc', pol(a, r * 0.4, -0.15), p + UP * 0.15, 0.06, 1)
        for t0, t1, w in ((0, 0.62, 0.2), (0.45, 1.05, 0.13)):
            g.spindle('fiolet', p + UP * h * t0, p + pol(a, 0.08 * t1, h * t1), w, at=0.28, turn=a + 60 * t0)
    leaves(g, 'lisc', 3, 0.95, 0.5, 0.17, 80)
    return g


def v2_maki():
    g = Geo(23)
    for a, r, z, s in ((40, 0.45, 1.75, 0.34), (165, 0.55, 1.35, 0.3), (285, 0.6, 1.55, 0.32)):
        g.spike('lisc', pol(a, r * 0.2, -0.15), pol(a, r, z + 0.05), 0.045, 1)
        g.cup('mak', pol(a, r, z), s, 0.32, g.r.uniform(4, 12), a)
    g.spike('lisc', pol(100, 0.1, -0.15), pol(100, 0.35, 1.15), 0.045, 1)      # a nodding bud
    g.spindle('lisc', pol(100, 0.33, 1.2), pol(100, 0.52, 0.9), 0.085)
    leaves(g, 'lisc', 4, 0.85, 0.45, 0.14, 10)
    return g


def v2_klosy():
    """oat grass: thin stalks, nodding ears"""
    g = Geo(27)
    for a, r, z in ((15, 0.45, 1.55), (95, 0.55, 1.3), (170, 0.35, 1.8), (240, 0.5, 1.45), (310, 0.6, 1.65)):
        g.spike('trawa', pol(a, r * 0.25, -0.15), pol(a, r, z + 0.05), 0.045, 1)
        g.lance('klos', pol(a, r - 0.02, z - 0.02), pol(a, r + 0.22, z + 0.14), pol(a + 10, r + 0.6, z - 0.12), 0.085)
    leaves(g, 'trawa', 6, 0.9, 0.75, 0.085, 40)
    return g


SLAB = [(1, 0.25, 0.3, 1.0), (-1, 0.4, 0.2, 1.02), (0.15, -1, 0.35, 0.98), (1, -1, 0, 1.08), (-1, 1, 0.1, 1.12)]


def v2_glaz_a():
    """two leaning slabs, split off one another along the bedding"""
    g = Geo(6)
    t = ('kamien', 'jasny')
    g.rock((0.4, 0.5, -1.0), (2.6, 4.7, 8.6), SLAB + [(0.1, 0.35, 1, 0.92)], 14, (4, 20), 0.44, tones=t)
    g.rock((-1.45, -0.1, -1.9), (2.0, 3.9, 7.8), SLAB + [(0.2, -0.4, 1, 0.93)], 6, (-4, 22), 0.4, tones=t)
    g.rock((2.4, -1.1, -2.6), (2.2, 2.6, 6.8), SLAB, 40, (3, 14), 0.34, tones=t)
    g.lichen(0, 0, (0, 0.2), 0.8)
    g.lichen(1, 0, (0, 0), 0.7, 5)
    return g


def v2_glaz_b():
    """a stack: a broad ledge with a tilted slab on it, reeds in front"""
    g = Geo(13)
    g.rock((0.1, 0.4, -2.55), (6.2, 4.0, 7.0), SLAB + [(-1, -0.6, 0.1, 1.05)], -8, (3, 5), 0.42)
    g.rock((-0.5, 0.75, 1.25), (4.1, 2.9, 1.7), SLAB + [(-0.6, -1, 0, 1.0)], -26, (-5, 11), 0.4)
    g.rock((-2.6, -1.6, -2.7), (2.0, 1.8, 6.6), SLAB[:4], 30, (0, 8), 0.34)
    g.lichen(1, 0, (0.5, 0.1), 0.85)
    g.lichen(0, 0, (1.7, -0.2), 0.6, 5)
    reeds(g, (1.5, -2.5), 5, 1, 2.7)
    return g


def v2_glaz_c():
    """flat ledges stepping into the water"""
    g = Geo(19)
    g.rock((-1.3, 0.7, -2.55), (4.2, 3.4, 7.4), SLAB + [(-0.2, 0.2, 1, 0.93)], 10, (4, 8), 0.42)
    g.rock((1.4, 0.1, -2.8), (3.6, 3.0, 7.2), SLAB, -12, (3, 9), 0.36)
    g.rock((0.1, -1.8, -2.95), (2.7, 1.9, 6.8), SLAB[:4], 5, (4, 6), 0.32)
    g.lichen(0, 0, (0.2, 0.1), 0.9)
    g.lichen(1, 0, (0, 0), 0.7, 5)
    reeds(g, (-2.6, -1.5), 5, 1, 2.6)
    return g


def v2_trzciny():
    """common reed: tall stalks with leaves on them, drooping plumes to one side"""
    g = Geo(35)
    for k, (a, q, h) in enumerate(((10, 0.2, 5.0), (80, 0.7, 4.3), (140, 0.5, 4.7), (200, 0.85, 3.9), (255, 0.45, 4.5), (310, 0.9, 4.1), (340, 1.25, 3.5))):
        b, t = pol(a, q, -2.2), pol(a, q + 0.25, h)
        g.spike('trzcina_ciemna', b, t, 0.07, 1)
        w = pol(-25 + g.r.uniform(-25, 25), 1)
        g.spindle('pioropusz', t - UP * 0.35, t + w * 0.5 + UP * 0.5, 0.13, at=0.5)
        for j in range(2):
            m = b.lerp(t, 0.42 + 0.22 * j + g.r.uniform(-0.05, 0.05))
            d = pol(a + 180 * j + g.r.uniform(-60, 60), 1)
            g.lance('trzcina', m, m + d * 0.5 + UP * 0.62, m + d * 1.15 + UP * 0.38, 0.12)
    return g


def v2_lilie():
    """yellow pond lily: big floating leaves, some raised, buds on stalks, arrowhead beside"""
    g = Geo(45)
    for i, (x, y, r, w) in enumerate(((0, 0.1, 1.05, 60), (1.75, 0.6, 0.85, 190), (-1.5, 0.9, 0.8, 330), (0.6, -1.5, 0.8, 100), (-1.2, -1.15, 0.6, 20), (0.3, 1.75, 0.6, 260))):
        g.pad('lilia_ciemna' if i % 2 else 'lilia_lisc', (x, y), r, w, n=9, z=0.05 + 0.015 * i)
    for x, y, z, s in ((0.95, 1.25, 0.6, 0.26), (-0.55, 1.05, 0.75, 0.24), (-0.4, -0.95, 0.5, 0.22)):
        g.spike('lilia_ciemna', (x, y, -0.3), (x, y, z), 0.05, 1)
        g.cup('zolty', (x, y, z - 0.05), s, s * 1.1, 8, 40)
    for a, h in ((10, 1.25), (95, 0.95), (215, 1.1)):        # arrowhead
        c = pol(a, 0.25, 0, (2.3, -0.75))
        g.spike('lilia_ciemna', c - UP * 0.4, c + UP * h * 0.75, 0.05, 1)
        g.lance('lilia_lisc', c + pol(a, -0.12, h * 0.62), c + pol(a, 0.08, h * 0.86), c + pol(a, 0.4, h * 1.25), 0.21)
    return g


# ---------------------------------------------------------------- v3: the mix
def v3_fiolet():
    """v2's lupins, as low as v1's clumps, on thicker stems"""
    g = Geo(15)
    for a, r, z, h in ((20, 0.4, 0.52, 1.02), (150, 0.5, 0.4, 0.84), (265, 0.55, 0.45, 0.66)):
        p = pol(a, r, z)
        g.spike('lisc', pol(a, r * 0.4, -0.15), p + UP * 0.2, 0.08, 1)
        for t0, t1, w in ((0, 0.62, 0.18), (0.45, 1.05, 0.12)):
            g.spindle('fiolet', p + UP * h * t0, p + pol(a, 0.08 * t1, h * t1), w, at=0.28, turn=a + 60 * t0)
    leaves(g, 'lisc', 3, 0.95, 0.5, 0.17, 80)
    g.spike('lisc', pol(200, 0.2, -0.15), pol(205, 0.75, 0.75), 0.15)
    return g


def v3_maki():
    """v1's poppies with narrower, deeper bowls"""
    g = Geo(12)
    for a, r, z, s in ((35, 0.5, 0.95, 0.28), (130, 0.62, 0.65, 0.25), (215, 0.38, 1.06, 0.3), (310, 0.7, 0.6, 0.245)):
        g.spike('lisc', pol(a, r * 0.3, -0.15), pol(a, r, z + 0.16), 0.055, 1)
        g.bowl('mak', pol(a, r, z), s, 0.42, g.r.uniform(4, 13), a, 4)
    ring(g, 'lisc', 4, 0.25, 0.9, 0.5, 0.85, 0.16, 80)
    return g


def v3_glaz_a():
    """v2's leaning slabs, the big one's top edge broken off aslant, a step of 0.4 beside it"""
    g = Geo(6)
    t = ('kamien', 'jasny')
    g.rock((0.4, 0.5, -0.45), (2.6, 4.7, 9.0), SLAB + [(-0.25, 0.1, 1, 0.88), (0.05, -0.4, 1, 0.87)], 14, (4, 20), 0.44, tones=t)
    g.rock((-1.45, -0.1, -1.9), (2.0, 3.9, 7.8), SLAB + [(0.2, -0.4, 1, 0.93)], 6, (-4, 22), 0.4, tones=t)
    g.rock((2.4, -1.1, -2.6), (2.2, 2.6, 6.8), SLAB, 40, (3, 14), 0.34, tones=t)
    g.lichen(0, 0, (0, 0.2), 0.8)
    g.lichen(1, 0, (0, 0), 0.7, 5)
    return g


v3_glaz_b, v3_glaz_c = v2_glaz_b, v2_glaz_c


V2 = {k[3:]: f for k, f in list(globals().items()) if k.startswith('v2_') and k != 'v2_flowers'}
V1 = {k[3:]: f for k, f in list(globals().items()) if k.startswith('v1_') and k != 'v1_flowers'}
V3 = {**V1, **{k[3:]: f for k, f in list(globals().items()) if k.startswith('v3_')}}
ORDER = ['biale', 'zolte', 'fiolet', 'maki', 'klosy', 'glaz_a', 'glaz_b', 'glaz_c', 'trzciny', 'lilie']


def main(v):
    global VER
    VER = v
    models = {'v1': V1, 'v2': V2, 'v3': V3}[v]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    lines, roots, bad, x = [], [], 0, 0.0
    for n in ORDER:
        root, obs = models[n]().finish().build(n)
        P = [p.co for o in obs for p in o.data.vertices]
        lo, hi = ([f(p[k] for p in P) for k in range(3)] for f in (min, max))
        tris = sum(len(o.data.polygons) for o in obs)
        over = tris > LIMIT[n][0] or len(obs) > LIMIT[n][1]
        bad += over
        H = hi[2] - lo[2]
        lines.append(f'{v}_{n}: {tris} tris, {len(obs)} meshes, x {lo[0]:.2f}..{hi[0]:.2f}, y {lo[1]:.2f}..{hi[1]:.2f}, z {lo[2]:.2f}..{hi[2]:.2f}, box {H:.3f}, '
                     f'sink {-lo[2] / H:.3f}, anchor {{ {-(lo[0] + hi[0]) / 2:.2f}, {(lo[1] + hi[1]) / 2:.2f} }}' + (' OVER' if over else ''))
        bpy.ops.object.select_all(action='DESELECT')
        for o in [root] + obs:
            o.select_set(True)
        bpy.ops.export_scene.gltf(filepath=os.path.join(HERE, f'{v}_{n}.glb'), use_selection=True, export_yup=True, export_apply=True)
        roots.append((root, x - lo[0]))
        x += hi[0] - lo[0] + 1.0
    for r, dx in roots:
        r.location.x = dx
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.export_scene.gltf(filepath=os.path.join(HERE, f'{v}.glb'), use_selection=True, export_yup=True, export_apply=True)
    open(os.path.join(HERE, f'budzet_{v}.txt'), 'w').write('\n'.join(lines) + '\n')
    print('\n'.join(lines))
    print('OVER' if bad else 'ok')


if __name__ == '__main__':
    for v in sys.argv[1:] or ['v1']:
        main(v)
