"""Shared pieces of the two rock camps (turnie-wywern v02, skaly-harpii v02): woven nests, speckled eggs, half-buried
skeletons, claw marks, scorch, cracks drawn on a surface. Everything is drawn into the caller's bmeshes: `Kit(bm)`,
bm(material) -> the open bmesh of that material (the build.py files' own `bm`)."""
import math
import random

from mathutils import Euler, Matrix, Vector

# the egg's outline: height share -> radius share (widest under the middle, the narrow end up)
EGG = [(0.0, 0.0), (0.05, 0.40), (0.17, 0.76), (0.38, 1.0), (0.58, 0.94), (0.77, 0.70), (0.92, 0.36), (1.0, 0.0)]


def egg_r(zf):
    for (z0, r0), (z1, r1) in zip(EGG, EGG[1:]):
        if z0 <= zf <= z1:
            return r0 + (r1 - r0) * (zf - z0) / (z1 - z0)
    return 0.0


class Kit:
    def __init__(self, bm):
        self.bm = bm

    def face(self, m, pts):
        b = self.bm(m)
        try:
            b.faces.new([b.verts.new(Vector(p)) for p in pts])
        except ValueError:
            pass

    def loft(self, m, rings, top=None, bottom=False):
        """bands between closed rings of equal length (counter-clockwise from above, bottom first), closed by a cap"""
        b = self.bm(m)
        vs = [[b.verts.new(Vector(p)) for p in r] for r in rings]
        n = len(vs[0])
        for lo, hi in zip(vs, vs[1:]):
            for k in range(n):
                b.faces.new([lo[k], lo[(k + 1) % n], hi[(k + 1) % n], hi[k]])
        if top:
            self.face(top, rings[-1])
        if bottom:
            self.face(m, list(reversed(rings[0])))

    def tube(self, m, pts, radii, n=3, m_end=None, end=0):
        """a tapering bent stick; the last `end` stretches in `m_end` (a charred tip)"""
        pts = [Vector(p) for p in pts]
        rings = []
        u = None
        for i, p in enumerate(pts):
            d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
            if u is None:
                u = d.cross(Vector((0, 0, 1)) if abs(d.z) < 0.9 else Vector((1, 0, 0)))
            u = (u - d * u.dot(d)).normalized()
            v = d.cross(u)
            rings.append([p + (u * math.cos(2 * math.pi * k / n) + v * math.sin(2 * math.pi * k / n)) * max(radii[i], 0.015)
                          for k in range(n)])
        for i, (ra, rb) in enumerate(zip(rings, rings[1:])):
            b = self.bm(m_end if m_end and i >= len(rings) - 1 - end else m)
            va, vb = [b.verts.new(p) for p in ra], [b.verts.new(p) for p in rb]
            for k in range(n):
                b.faces.new([va[k], va[(k + 1) % n], vb[(k + 1) % n], vb[k]])
        self.face(m, list(reversed(rings[0])))
        if radii[-1] > 0.03:
            self.face(m_end or m, rings[-1])

    # ------------------------------------------------------------------------------------------ eggs
    def egg(self, c, h, seed, lie=0.0, yaw=0.0, kind='whole', mats=('jajo', 'jajo_l', 'jajo_w', 'zar'), seg=10, spots=16,
            wide=0.37):
        """A giant speckled egg lying at the slant `lie` (0 upright, 1.3 on its side), its lowest point at c. kind: whole /
        hatching (a glowing jagged crack) / hatched (an open shell with a jagged rim, dark inside, shards round it)."""
        rr = random.Random(seed)
        shell, dark, inner, glow = mats
        r = h * wide
        T = Euler((lie, 0, 0)).to_matrix()
        R = Euler((0, 0, yaw)).to_matrix() @ T
        low = min((R @ Vector((r * q * math.cos(a), r * q * math.sin(a), h * z))).z
                  for z, q in EGG for a in [k * 0.4 for k in range(16)])
        O = Vector(c) - Vector((0, 0, low))

        def at(zf, a, out=0.0, k=1.0):
            zf = min(max(zf, 0.0), 1.0)
            q = r * egg_r(zf) * k
            s = (egg_r(min(1, zf + 0.04)) - egg_r(max(0, zf - 0.04))) * r / (h * 0.08)
            nrm = Vector((math.cos(a), math.sin(a), -s)).normalized()
            return O + R @ (Vector((q * math.cos(a), q * math.sin(a), h * zf)) + nrm * out)
        A = [2 * math.pi * k / seg for k in range(seg)]
        zs = [z for z, _ in EGG[1:-1]]
        if kind != 'hatched':
            self.loft(shell, [[at(z, a) for a in A] for z in zs])
            for k in range(seg):
                self.face(shell, [at(0, 0), at(zs[0], A[(k + 1) % seg]), at(zs[0], A[k])])
                self.face(shell, [at(1, 0), at(zs[-1], A[k]), at(zs[-1], A[(k + 1) % seg])])
        else:
            rim = [rr.uniform(0.50, 0.60) if k % 2 else rr.uniform(0.63, 0.76) for k in range(seg)]
            rings = [[at(z, a) for a in A] for z in zs[:3]] + [[at(rim[k], A[k]) for k in range(seg)]]
            self.loft(shell, rings)
            for k in range(seg):
                self.face(shell, [at(0, 0), at(zs[0], A[(k + 1) % seg]), at(zs[0], A[k])])
            # the thickness of the shell, then the dark hollow
            rin = [at(rim[k] - 0.01, A[k], 0, 0.86) for k in range(seg)]
            self.loft(shell, [rings[-1], rin])
            deep = [at(0.2, a, 0, 0.8) for a in A]
            self.loft(inner, [rin, deep], top=inner)
            for k in range(5):
                a = rr.uniform(0, 6.28)
                d = r * rr.uniform(1.15, 1.9)
                p = Vector((c[0] + d * math.cos(a), c[1] + d * math.sin(a), c[2] + 0.1))
                w = r * rr.uniform(0.25, 0.42)
                q = [p + Vector((w * math.cos(t), w * math.sin(t) * 0.8, 0)) for t in (a, a + 2.0, a + 4.1)]
                self.face(shell, q + [])
                top_ = p + Vector((0, 0, w * 0.5))
                for i in range(3):
                    self.face(shell, [q[i], q[(i + 1) % 3], top_])
        # speckles: many small blotches, denser to the blunt end, never two of a size side by side
        zmax = 0.86 if kind != 'hatched' else 0.46
        ga = rr.uniform(0, 6.28)
        for k in range(spots):
            zf = 0.14 + (zmax - 0.14) * ((k + 0.5) / spots) ** 0.9
            a0 = ga + k * 2.399 + rr.uniform(-0.25, 0.25)
            big = k % 5 == 0
            s = h * (rr.uniform(0.036, 0.055) if big else rr.uniform(0.016, 0.03))
            n = 6 if big else 4
            pts = []
            for i in range(n):
                t = 2 * math.pi * i / n + rr.uniform(-0.3, 0.3)
                q = s * rr.uniform(0.65, 1.2)
                pts.append(at(zf + q * math.sin(t) / h, a0 + q * math.cos(t) / max(0.25 * r, r * egg_r(zf)), 0.05))
            if big:
                mid = at(zf, a0, 0.075)
                for i in range(n):
                    self.face(dark, [mid, pts[i], pts[(i + 1) % n]])
            else:
                self.face(dark, pts)
        if kind == 'hatching':
            a0 = -math.pi / 2 + rr.uniform(-0.4, 0.4)
            line = [(0.88 - 0.075 * k, a0 + (0.17 if k % 2 else -0.17) + rr.uniform(-0.05, 0.05)) for k in range(8)]
            for i, ((z0, b0), (z1, b1)) in enumerate(zip(line, line[1:])):
                w = 0.05 * (1 - abs(i - 3) / 6)
                self.face(glow, [at(z0, b0 - w, 0.08), at(z1, b1 - w, 0.08), at(z1, b1 + w, 0.08), at(z0, b0 + w, 0.08)])
        return O + R @ Vector((0, 0, h * 0.5))

    # ------------------------------------------------------------------------------------------ woven nest
    def weave(self, c, r, wall, seed, mats, strands=6, th=0.3, cell=2.3, flare=0.10, arcs=2):
        """The nest's wall: withies woven in and out of the ring's stakes (every strand on the other side of a stake
        than the one below), each in `arcs` lengths whose ends spring out of the wall."""
        rr = random.Random(seed)
        x, y, z = c
        n = max(8, 2 * round(math.pi * r / cell))
        for s in range(strands):
            t = s / max(1, strands - 1)
            rad = r * (0.90 + flare * math.sin(math.pi * (0.25 + 0.55 * t)))
            zz = z + 0.25 + wall * t
            a0 = rr.randrange(n)
            for q in range(arcs):
                k0, k1 = n * q // arcs, n * (q + 1) // arcs
                pts, radii = [], []
                m = rr.choice(mats)
                f = rr.uniform(0.8, 1.2)
                for k in range(k0 - 1, k1 + 2):
                    i = (a0 + k) % n
                    a = 2 * math.pi * (i + rr.uniform(-0.12, 0.12)) / n
                    side = 1 if (i + s) % 2 else -1
                    end = k in (k0 - 1, k1 + 1)
                    d = rad + side * th * 0.8 + (rr.uniform(0.5, 1.1) if end else 0)
                    pts.append((x + d * math.cos(a), y + d * math.sin(a),
                                zz + rr.uniform(-0.16, 0.16) + (rr.uniform(0.1, 0.9) if end else 0)))
                    radii.append(th * f * (0.35 if end else rr.uniform(0.85, 1.1)))
                self.tube(m, pts, radii, 3)
        return n

    def lining(self, m, m2, c, r, seed, up=0.5, blades=10):
        """a dished bed of straw: high at the wall, stalks lying over it"""
        rr = random.Random(seed)
        x, y, z = c
        n = 10
        a = [2 * math.pi * k / n for k in range(n)]
        rim = [Vector((x + r * 0.9 * math.cos(t), y + r * 0.9 * math.sin(t), z + up + rr.uniform(0.25, 0.7))) for t in a]
        mid = [Vector((x + r * 0.55 * math.cos(t), y + r * 0.55 * math.sin(t), z + up)) for t in a]
        self.loft(m, [rim, mid], top=m)
        for k in range(blades):
            t = rr.uniform(0, 6.28)
            d = r * rr.uniform(0.1, 0.6)
            p = Vector((x + d * math.cos(t), y + d * math.sin(t), z + up + 0.05))
            q = rr.uniform(0, 6.28)
            v = Vector((math.cos(q), math.sin(q), 0)) * rr.uniform(0.7, 1.5)
            w = Vector((-v.y, v.x, 0)) * 0.09
            self.face(m2, [p - v, p + w + Vector((0, 0, 0.1)), p + v, p - w + Vector((0, 0, 0.1))])

    # ------------------------------------------------------------------------------------------ bones
    def ribs(self, c, yaw, L, H, seed, mats=('kosc', 'kosc2', 'wegiel'), pairs=7, broken=(3,), char=True):
        """A great skeleton half sunk on its back: the spine's knuckles in the ground, the ribs standing and closing over
        it, scorched at the tips; one or two ribs broken off and lying beside it. Local +X: towards the head."""
        rr = random.Random(seed)
        R = Euler((0, 0, yaw)).to_matrix()
        C = Vector(c)

        def P(u, v, w):
            return C + R @ Vector((u, v, w))
        for i in range(pairs + 3):
            u = -L / 2 - 1.0 + (L + 2.4) * i / (pairs + 2)
            s = 0.75 if 1 < i < pairs + 1 else 0.5
            ring = [P(u + dx * s, dy * s * 1.1, dz * s) for dx, dy, dz in
                    ((-0.7, -0.8, -0.6), (0.7, -0.8, -0.6), (0.7, 0.8, -0.6), (-0.7, 0.8, -0.6))]
            hi = [P(u + dx * s, dy * s, 0.55 * s + 0.15) for dx, dy in ((-0.45, -0.4), (0.45, -0.4), (0.45, 0.4), (-0.45, 0.4))]
            self.loft(mats[1], [ring, hi], top=mats[1])
        for i in range(pairs):
            t = (i + 0.5) / pairs
            u = -L / 2 + L * t
            k = 0.62 + 0.38 * math.sin(math.pi * (0.15 + 0.75 * t))
            h, w = H * k, H * 0.52 * k
            for side in (-1, 1):
                cutoff = side == 1 and i in broken
                pts = [P(u, side * 0.3, 0.1), P(u - 0.15, side * w * 0.72, h * 0.16), P(u - 0.35, side * w, h * 0.46),
                       P(u - 0.6, side * w * 0.86, h * 0.78), P(u - 0.95, side * w * 0.42, h * rr.uniform(0.96, 1.04))]
                rad = [0.34 * k, 0.33 * k, 0.29 * k, 0.21 * k, 0.07]
                if cutoff:
                    pts, rad = pts[:3], rad[:2] + [0.2]
                    a = P(u, side * (w + 1.8), 0.2)
                    self.tube(mats[0], [a, a + R @ Vector((1.6, 0.9, 0.45)), a + R @ Vector((3.0, 0.9, 0.05))], [0.24, 0.2, 0.07], 4)
                self.tube(mats[0], pts, rad, 4, mats[2] if char and not cutoff and rr.random() < 0.7 else None, 1)

    def drake_skull(self, c, yaw, s, mats=('kosc', 'kosc2', 'oczodol', 'rog'), pitch=0.0):
        """A long-jawed horned skull of a great lizard, its jaw on the ground: brow ridges, deep-set eye hollows at the
        sides, a nose ridge, teeth down the snout, back-swept horns. Local -Y: the snout."""
        M = Matrix.Translation(Vector(c)) @ Euler((pitch, 0, yaw)).to_matrix().to_4x4()

        def P(x, y, z):
            return M @ Vector((x * s, y * s, z * s))

        def sec(y, w, z0, z1, top):
            return [P(-w, y, z0), P(-w * 0.55, y, z0 - 0.02), P(w * 0.55, y, z0 - 0.02), P(w, y, z0),
                    P(w * 0.95, y, z1), P(top, y, z1 + 0.22), P(-top, y, z1 + 0.22), P(-w * 0.95, y, z1)]
        skull = [sec(1.25, 0.62, 0.55, 1.05, 0.25), sec(0.75, 0.98, 0.42, 1.25, 0.4), sec(0.05, 0.92, 0.42, 1.3, 0.42),
                 sec(-0.55, 0.62, 0.45, 0.98, 0.25), sec(-1.6, 0.5, 0.42, 0.74, 0.2), sec(-2.35, 0.42, 0.42, 0.66, 0.2),
                 sec(-2.7, 0.2, 0.46, 0.56, 0.1)]
        self.loft(mats[0], skull, top=mats[0], bottom=True)
        jaw = [sec(0.95, 0.8, 0.0, 0.22, 0.4), sec(-0.6, 0.55, 0.0, 0.12, 0.3), sec(-2.3, 0.36, 0.0, 0.1, 0.2)]
        self.loft(mats[1], jaw, top=mats[1], bottom=True)
        for sx in (-1, 1):
            e = [P(sx * 0.99, 0.02, 0.72), P(sx * 0.80, -0.48, 0.70), P(sx * 0.76, -0.50, 0.98), P(sx * 0.95, -0.02, 1.18)]
            self.face(mats[2], e if sx < 0 else list(reversed(e)))
            self.face(mats[2], list(reversed(e)) if sx < 0 else e)
            self.tube(mats[1], [P(sx * 0.95, 0.35, 1.32), P(sx * 0.86, -0.15, 1.36), P(sx * 0.55, -0.72, 1.12)],
                      [0.16 * s, 0.17 * s, 0.05 * s], 4)
            self.tube(mats[3], [P(sx * 0.6, 0.9, 1.2), P(sx * 0.95, 1.6, 1.5), P(sx * 1.1, 2.35, 1.45), P(sx * 1.0, 3.0, 1.15)],
                      [0.26 * s, 0.2 * s, 0.13 * s, 0.0], 5)
            for k in range(5):
                y = -0.75 - k * 0.38
                w = 0.52 - 0.03 * k
                q = [P(sx * (w - 0.1), y - 0.09, 0.44), P(sx * (w - 0.1), y + 0.09, 0.44), P(sx * w, y, 0.44)]
                tip = P(sx * (w - 0.03), y, 0.1 if k % 2 else 0.02)
                for i in range(3):
                    self.face(mats[1], [q[i], q[(i + 1) % 3], tip])
                    self.face(mats[1], [q[(i + 1) % 3], q[i], tip])

    # ------------------------------------------------------------------------------------------ marks
    def scorch(self, c, r, seed, m, m2=None, stretch=1.0, yaw=0.0):
        """a burnt patch with a ragged rim, its rim under the ground, its middle a little over it"""
        rr = random.Random(seed)
        n = 13
        rim, mid = [], []
        for k in range(n):
            a = 2 * math.pi * k / n
            q = r * (1.0 + 0.16 * math.sin(3 * a + seed) + 0.1 * math.sin(5 * a + 2 * seed)) * rr.uniform(0.9, 1.12)
            for out, f, dz in ((rim, 1.0, -0.12), (mid, 0.6, 0.13)):
                u, v = q * f * math.cos(a) * stretch, q * f * math.sin(a)
                out.append(Vector((c[0] + u * math.cos(yaw) - v * math.sin(yaw), c[1] + u * math.sin(yaw) + v * math.cos(yaw), c[2] + dz)))
        self.loft(m, [rim, mid], top=m)
        if m2:
            self.face(m2, [Vector((c[0], c[1], c[2] + 0.17)) + (p - Vector((c[0], c[1], p.z))) * rr.uniform(0.45, 0.8) for p in mid])

    def claws(self, c, yaw, L, seed, m, m2, n=3, gap=1.0):
        """parallel gouges of a great claw, a little bent and fanning out: long dark furrows with the paler thrown-out
        ground along one side, all flat to the ground"""
        rr = random.Random(seed)
        R = Euler((0, 0, yaw)).to_matrix()
        C = Vector(c)
        bend = rr.choice((-1, 1)) * L * 0.07
        for k in range(n):
            v0 = (k - (n - 1) / 2) * gap
            l0 = L * (1.0 - 0.16 * abs(k - (n - 1) / 2)) * rr.uniform(0.92, 1.05)
            mid = []
            for t, w in ((0.0, 0.0), (0.18, 0.15), (0.5, 0.21), (0.8, 0.12), (1.0, 0.0)):
                mid.append((Vector((l0 * (t - 0.5), v0 * (0.75 + 0.6 * t) + bend * 4 * t * (1 - t), 0)), w))
            for mat, dv, f, z in ((m2, 0.2, 1.5, 0.07), (m, 0.0, 1.0, 0.12)):
                q = [p + Vector((0, dv - w * f, z)) for p, w in mid] + [p + Vector((0, dv + w * f, z)) for p, w in mid[-2:0:-1]]
                self.face(mat, [C + R @ p for p in q])

    def goat_skull(self, c, yaw, s, mats=('kosc', 'kosc2', 'oczodol', 'rog')):
        """A ram's skull lying on its teeth: a high brow, a long narrow muzzle, eye hollows at the sides, horns curled back
        and round. Local -Y: the muzzle."""
        M = Matrix.Translation(Vector(c)) @ Euler((0, 0, yaw)).to_matrix().to_4x4()

        def P(x, y, z):
            return M @ Vector((x * s, y * s, z * s))

        def sec(y, w, z0, z1, top):
            return [P(-w * 0.7, y, z0), P(w * 0.7, y, z0), P(w, y, (z0 + z1) * 0.5), P(w * 0.8, y, z1), P(top, y, z1 + 0.13),
                    P(-top, y, z1 + 0.13), P(-w * 0.8, y, z1), P(-w, y, (z0 + z1) * 0.5)]
        self.loft(mats[0], [sec(0.55, 0.30, 0.25, 0.70, 0.12), sec(0.30, 0.50, 0.12, 0.98, 0.22), sec(-0.12, 0.52, 0.06, 1.02, 0.24),
                            sec(-0.50, 0.36, 0.03, 0.74, 0.16), sec(-1.05, 0.24, 0.02, 0.48, 0.10), sec(-1.45, 0.17, 0.05, 0.30, 0.06)],
                  top=mats[0], bottom=True)
        for sx in (-1, 1):
            e = [P(sx * 0.55, 0.02, 0.55), P(sx * 0.49, -0.27, 0.50), P(sx * 0.42, -0.33, 0.72), P(sx * 0.46, -0.05, 0.84)]
            self.face(mats[2], e)
            self.face(mats[2], list(reversed(e)))
            n = [P(sx * 0.13, -1.30, 0.38), P(sx * 0.17, -1.12, 0.47), P(sx * 0.05, -1.10, 0.54)]
            self.face(mats[2], n)
            self.face(mats[2], list(reversed(n)))
            pts = [(0.26, 0.20, 0.95), (0.55, 0.50, 1.22), (0.92, 0.80, 1.10), (1.16, 0.80, 0.70), (1.20, 0.45, 0.40), (1.12, 0.05, 0.42),
                   (1.18, -0.12, 0.62)]
            self.tube(mats[3], [P(sx * x, y, z) for x, y, z in pts], [r * s for r in (0.21, 0.21, 0.19, 0.16, 0.12, 0.07, 0.01)], 5)

    def fissure(self, m, tree, start, into, down, length, seed, w=0.22, steps=6, wob=0.45, lift=0.06):
        """a dark crack drawn down a rock face: a zigzag strip laid on the mesh `tree` (BVHTree), pinching out below.
        `into`: towards the rock, `down`: along the face."""
        rr = random.Random(seed)
        into, down = Vector(into).normalized(), Vector(down).normalized()
        side = into.cross(down).normalized()
        p = Vector(start)
        prev = None
        for k in range(steps + 1):
            hit, nrm = tree.ray_cast(p - into * 6, into, 14)[:2]
            if hit is None:
                break
            if nrm.dot(into) > 0:
                nrm = -nrm
            ww = w * (1 - 0.8 * k / steps) * rr.uniform(0.75, 1.2)
            q = (hit + nrm * lift - side * ww, hit + nrm * lift + side * ww)
            if prev and (q[0] - prev[0]).length < length / steps * 2.5:
                f = [prev[0], prev[1], q[1], q[0]]
                if (f[1] - f[0]).cross(f[3] - f[0]).dot(nrm) < 0:
                    f.reverse()
                self.face(m, f)
            prev = q
            p = p + down * (length / steps) + side * rr.uniform(-wob, wob)
