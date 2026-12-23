"""miasto.pola-uprawy (R24 no. 1, prefix upr): standing grain, young grain, stook, round bale, ploughed furrows.

    python3 build.py [v1|v2|v3]   -> <v>_<model>.glb, <v>.glb (side by side), budzet_<v>.txt

v1  the grain is one mass: ridged, faceted top, pleated long sides, tufts of ears along the ridges.
v2  the grain is five separate rows, each a steep mound of stalks with ears bursting out of its crest, gaps between.
v3  the five rows of v2 with twice as many narrow, one-faced ears leaning one way in bunches (needs MeshPart.DoubleSided);
    young grain, bale and furrows go back to v1, the stook to v2, all retuned.

1 unit = 1 stud, Z up. Field modules lie along X (20 long, 11.5 wide), pivot = middle of the module on the ground.
Every module's two short ends have the same y-symmetric profile, so A, B and either of them turned by 180 degrees meet
without a gap. Roblox draws front faces only: blades are two-faced, bodies closed at the ends.
"""
import bpy, bmesh, math, os, random, sys
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
COL = {     # key -> colour, Roblox material; lan / klosy are recoloured per crop by the game (Farmland.CROPS c / top)
    'lan': ('#C49C48', 'Grass'), 'klosy': ('#DDB860', 'Grass'), 'zielen': ('#6A8E3E', 'Grass'), 'zielen_jasna': ('#7FA24C', 'Grass'),
    'sloma': ('#B08F4A', 'Grass'), 'sloma_jasna': ('#CFAF66', 'Grass'), 'bela': ('#A38C4C', 'Grass'), 'bela_jasna': ('#C0A862', 'Grass'),
    'ziemia': ('#5A4532', 'Ground'),
}
LIMIT = {'zboze_a': (260, 2), 'zboze_b': (260, 2), 'mlode': (200, 2), 'mendel': (60, 2), 'bela': (70, 2), 'bruzdy': (120, 1)}
COL3 = {'lan': '#9E7D3A', 'zielen': '#5F8038', 'sloma': '#9A7A3C', 'bela_jasna': '#C9B26C', 'ziemia': '#54422F'}     # v3 recolours
LIMIT3 = {'zboze_a': (320, 2), 'zboze_b': (320, 2)}
ORDER = list(LIMIT)
L, W = 20.0, 11.5


def srgb(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)


class Geo:
    SOFT = 0.8

    def __init__(self, seed):
        self.r = random.Random(seed)
        self.f = {}

    def tri(self, key, a, b, c, out=None, soft=0.0):
        """`out`: a direction the face must look towards; `soft`: how far its normal turns up (0..1): grass is lit
        by the sky, not by the side its blade happens to face"""
        a, b, c = Vector(a), Vector(b), Vector(c)
        if out is not None and (b - a).cross(c - a).dot(Vector(out)) < 0:
            b, c = c, b
        n = (b - a).cross(c - a).normalized().lerp(Vector((0, 0, 1)), soft).normalized()
        self.f.setdefault(key, []).append((a, b, c, n))

    def blade(self, key, p, w, h, yaw, lean):
        """Two-faced tuft: foot w wide round p, tip h above it, pushed by lean (x, y) (2 triangles)."""
        p = Vector(p)
        s = Vector((math.cos(yaw), math.sin(yaw), 0)) * w / 2
        a, b, t = p - s, p + s, p + Vector((lean[0], lean[1], h))
        d = (b - a).cross(t - a).normalized() * 0.012       # the two faces a hair apart
        self.tri(key, a + d, b + d, t + d, None, self.SOFT), self.tri(key, b - d, a - d, t - d, None, self.SOFT)

    def zip(self, key, A, B, out, soft=0.0):
        """Triangles between two lines of points that both run along x (len A + len B - 2)."""
        i = j = 0
        while i < len(A) - 1 or j < len(B) - 1:
            if j == len(B) - 1 or (i < len(A) - 1 and A[i + 1][0] <= B[j + 1][0] + 1e-6):
                self.tri(key, A[i], A[i + 1], B[j], out, soft)
                i += 1
            else:
                self.tri(key, A[i], B[j + 1], B[j], out, soft)
                j += 1

    def line(self, y, z, xs, jy, jz):
        """Points along the module; the two ends stay on the exact profile."""
        r = self.r
        return [Vector((x, y, z)) if abs(x) > L / 2 - 1e-6 else Vector((x, y + r.uniform(-jy, jy), z + r.uniform(-jz, jz))) for x in xs]

    def spread(self, n, off=0.0, j=0.12):
        """x of n points strictly inside the module"""
        s = L / n
        return [-L / 2 + s * (k + 0.5 + off + self.r.uniform(-j, j)) for k in range(n)]

    def ring(self, key, P, Q, out=None):
        """Closed band between two rings of the same count, facing away from the axis of P (2 n triangles)."""
        n = len(P)
        c = sum(P, Vector()) / n
        for k in range(n):
            m = (k + 1) % n
            o = out or (P[k] + P[m] + Q[k] + Q[m]) / 4 - (c + sum(Q, Vector()) / n) / 2
            self.tri(key, P[k], P[m], Q[m], o), self.tri(key, P[k], Q[m], Q[k], o)

    def fan(self, key, P, out):
        for k in range(1, len(P) - 1):
            self.tri(key, P[0], P[k], P[k + 1], out)

    def build(self, name):
        root = bpy.data.objects.new('upr_' + name, None)
        bpy.context.scene.collection.objects.link(root)
        out = []
        for key, T in self.f.items():
            hexc, mat = COL[key]
            bm = bmesh.new()
            for t in T:
                bm.faces.new([bm.verts.new(v) for v in t[:3]])
            me = bpy.data.meshes.new(f'upr_{name}_{key}__{mat}')
            bm.to_mesh(me)
            bm.free()
            me.normals_split_custom_set([t[3] for t in T for _ in range(3)])
            m = bpy.data.materials.get('upr_' + key)
            if not m:
                m = bpy.data.materials.new('upr_' + key)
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


# ---------------------------------------------------------------- v1: one mass
def v1_zboze(seed):
    """A low body (stalks) with folded combs of ears standing on it and tall tufts closing the long sides."""
    g = Geo(seed)
    r = g.r
    e = L / 2
    wave = lambda x, a=r.uniform(0, 6.28): 0.2 * math.sin(math.pi * x / e * 2 + a) * (1 - (x / e) ** 4)     # 0 at the ends
    lines = []
    for y, n, z in ((-5.2, 3, 1.15), (-2.6, 2, 1.5), (0, 3, 1.42), (2.6, 2, 1.5), (5.2, 3, 1.15)):
        P = g.line(y, z, [-e] + g.spread(n, 0, 0.16) + [e], 0.25, 0.06)
        for p in P:
            p.z += wave(p.x)
        lines.append(P)
    for A, B in zip(lines, lines[1:]):
        g.zip('lan', A, B, (0, 0, 1), 0.5)
    for i, s in ((0, -1), (4, 1)):
        g.zip('lan', lines[i], [Vector((-e, s * 5.0, -1)), Vector((e, s * 5.0, -1))], (0, s, 0), 0.2)
    for k, s in ((0, -1), (-1, 1)):
        g.fan('lan', [Vector((s * e, 5.0, -1)), Vector((s * e, -5.0, -1))] + [q[k] for q in lines], (s, 0, 0))
    left = (LIMIT['zboze_a'][0] - sum(map(len, g.f.values()))) // 2
    side = 14
    for s in (-1, 1):
        for k, x in enumerate(g.spread(side, 0, 0.2)):
            h = r.uniform(2.35, 2.75)
            g.blade('klosy' if k % 3 else 'lan', (x, s * r.uniform(5.1, 5.4), -0.35), r.uniform(1.9, 2.3), h, (0.3 if k % 2 else -0.3) + r.uniform(-0.15, 0.15),
                    (r.uniform(0.2, 0.8), s * r.uniform(-0.1, 0.35)))
    left -= 2 * side
    rows = (-3.9, -1.95, 0, 1.95, 3.9)
    for i, y in enumerate(rows):
        n = left // (len(rows) - i)
        left -= n
        for k, x in enumerate(g.spread(n, 0.25 if i % 2 else -0.25, 0.14)):
            top = 2.4 + wave(x) + r.uniform(-0.14, 0.14) - (0.12 if abs(y) > 3 else 0)
            yaw = (0.5 if k % 2 else -0.5) + r.uniform(-0.2, 0.2)
            w = r.uniform(0.05, 0.5)        # the wind bends every ear a little towards +X
            g.blade('klosy', (x, y + r.uniform(-0.2, 0.2), 0.75), r.uniform(1.9, 2.3), top - 0.75, yaw, (w, w * math.tan(yaw) * 0.8 + r.uniform(-0.1, 0.1)))
    return g


def v1_mlode(shift=0.12, wide=(1.2, 1.45), high=(1.2, 1.42), strew=0.0):
    """Five rows of tufts, each two crossed two-faced leaves falling apart."""
    g = Geo(31)
    r = g.r
    for y in (-4.7, -2.35, 0, 2.35, 4.7):
        for k, x in enumerate(g.spread(10, 0, shift)):
            a = r.uniform(-0.5, 0.5)
            yy = y + (r.uniform(-strew, strew) if strew else 0)
            for s, key in ((-1, 'zielen'), (1, 'zielen_jasna')):
                q = Vector((math.cos(a), math.sin(a), 0)) * s
                g.blade(key, Vector((x, yy, -0.3)) + q * 0.18, r.uniform(*wide), r.uniform(*high) + (0.3 if shift > 0.12 else 0), a + s * 0.45, (q.x * r.uniform(0.25, 0.5), q.y * 0.6 + r.uniform(-0.15, 0.15)))
    return g


def pol(a, q, z, c=(0, 0)):
    return Vector((c[0] + q * math.cos(a), c[1] + q * math.sin(a), z))


def v1_mendel():
    """Five sheaves leaning on each other: a pleated skirt pinched at the binding, a ragged crown of ears above it."""
    g = Geo(5)
    r = g.r
    n = 5
    A = [2 * math.pi * k / n + 0.3 + r.uniform(-0.12, 0.12) for k in range(n)]
    low, neck, crown = [], [], []
    for a in A:
        b = a + math.pi / n
        low += [pol(a, r.uniform(0.95, 1.12), -0.3), pol(b, 0.5, -0.3)]
        neck += [pol(a, 0.46, 1.6 + r.uniform(-0.1, 0.1)), pol(b, 0.2, 1.72)]
        crown += [pol(a, r.uniform(0.66, 0.88), r.uniform(2.2, 2.5)), pol(b, 0.3, 2.0)]
    g.ring('sloma', low, neck)
    g.ring('sloma_jasna', neck, crown)
    c = Vector((0.04, 0.02, 2.4))
    for k in range(10):
        g.tri('sloma_jasna', crown[k], crown[(k + 1) % 10], c, (0, 0, 1), 0.4)
    for a in A:             # loose ears over the crown
        g.blade('sloma_jasna', pol(a + 0.4, 0.34, 2.0), 0.55, r.uniform(0.55, 0.72), a + 1.57, pol(a, 0.16, 0)[:2])
    return g


def v1_bela(deep=0.21):
    """Round bale lying on its side (axis X, 2.3 long, 2.7 across), pressed flat below; the ends are rolled layers."""
    g = Geo(9)
    r = g.r
    n = 9
    prof = [(a, 1.35 + r.uniform(-0.05, 0.03)) for a in (2 * math.pi * k / n - math.pi / 2 + math.pi / n for k in range(n))]

    def ring(x, q, dy=0.0, dz=0.0):
        return [Vector((x + r.uniform(-0.04, 0.04), q * R * math.cos(a) + dy, max(1.25 + q * R * math.sin(a) + dz, -0.06))) for a, R in prof]
    a, b = ring(-1.13, 1), ring(1.13, 1)
    g.ring('bela', a, b)
    for s, P in ((-1, a), (1, b)):
        Q = ring(s * (1.13 - deep), 0.6, 0.08 * s, -0.05)
        g.ring('bela_jasna', P, Q, (s, 0, 0))
        g.fan('bela', Q, (s, 0, 0))
    return g


def v1_bruzdy(lo=-1.0, hi=0.9, top=0.46, jz=0.14):
    """Five slices turned to one side, broken along their length."""
    g = Geo(12)
    r = g.r
    e = L / 2
    for y in (-4.6, -2.3, 0, 2.3, 4.6):
        for_end = lambda q, z: [Vector((-e, y + q, z)), Vector((e, y + q, z))]
        xs = lambda n: [-e] + g.spread(n, 0, 0.2) + [e]
        a, c, t = g.line(y + lo, -0.4, xs(3), 0.15, 0), g.line(y + hi, -0.4, xs(3), 0.15, 0), g.line(y + 0.15, top, xs(6), 0.3, jz)
        g.zip('ziemia', a, t, (0, -1, 1)), g.zip('ziemia', t, c, (0, 1, 1))
        for k, s in ((0, -1), (-1, 1)):
            g.tri('ziemia', a[k], t[k], c[k], (s, 0, 0))
    return g


V1 = {'zboze_a': lambda: v1_zboze(3), 'zboze_b': lambda: v1_zboze(17), 'mlode': v1_mlode, 'mendel': v1_mendel, 'bela': v1_bela, 'bruzdy': v1_bruzdy}


# ---------------------------------------------------------------- v2: rows of clumps
def row(g, key, y, n, foot, low, top, j):
    """A closed straight mound along the module, its crest bent n times ((n + 1 + 1) * 2 + 2 triangles)."""
    r, e = g.r, L / 2
    crest = g.line(y, top, [-e] + g.spread(n) + [e], j, j * 0.5)
    for s in (-1, 1):
        g.zip(key, crest, [Vector((-e, y + s * foot, low)), Vector((e, y + s * foot, low))], (0, s, 0.3), 0.25)
    for k, s in ((0, -1), (-1, 1)):
        g.tri(key, crest[k], Vector((s * e, y - foot, low)), Vector((s * e, y + foot, low)), (s, 0, 0))


ROWS = (-4.6, -2.3, 0, 2.3, 4.6)


def v2_zboze(seed):
    """Five separate rows: a steep mound of stalks, two files of ears bursting out of its crest, a gap to walk in."""
    g = Geo(seed)
    r = g.r
    for y in ROWS:
        row(g, 'lan', y, 2, 0.85, -1, 1.75, 0.2)
    left = (LIMIT['zboze_a'][0] - sum(map(len, g.f.values()))) // 2
    for i, y in enumerate(ROWS):
        n = left // (len(ROWS) - i)
        left -= n
        for k, x in enumerate(g.spread(n, 0, 0.18)):
            s = 1 if k % 2 else -1
            low = 0.75 if k % 4 < 2 else 1.05       # a deep tuft down the flank, a high one on the crest
            if y * s > 4:                   # the module's long side: ragged down to the ground
                low = 0.1
            top = r.uniform(2.05, 2.3) if low < 1 else r.uniform(2.3, 2.6)
            g.blade('klosy', (x, y + s * (0.45 if low < 1 else 0.2), low), r.uniform(1.5, 1.9), top - low, s * r.uniform(0.15, 0.6),
                    (r.uniform(0.0, 0.5), s * r.uniform(0.1, 0.4)))
    return g


def v2_mlode():
    """Five low closed rows with leaves fanning out of them."""
    g = Geo(8)
    r = g.r
    for y in ROWS:
        row(g, 'zielen', y, 1, 0.6, -0.3, 0.55, 0.1)
    for y in ROWS:
        for k, x in enumerate(g.spread(16, 0, 0.18)):
            s = 1 if k % 2 else -1
            top = r.uniform(0.8, 1.1)
            g.blade('zielen_jasna' if k % 3 else 'zielen', (x, y + s * 0.3, 0.0), r.uniform(1.2, 1.6), top, s * r.uniform(0.1, 0.5), (r.uniform(-0.1, 0.4), s * r.uniform(0.15, 0.5)))
    return g


def v2_mendel(foot=(0.46, 0.86), cap=1.0, brim=(1.42, 1.78)):
    """Four sheaves set up as a tent and a fifth spread over them as a cap."""
    g = Geo(4)
    r = g.r
    for sx in (-1, 1):
        for sy in (-1, 1):
            f, t = Vector((sx * foot[0], sy * foot[1], -0.3)), Vector((sx * 0.2, sy * 0.3, 1.8))
            u = Vector((r.uniform(-0.1, 0.1), 0, 0))
            P = [f + u + Vector((0.45 * a, 0.45 * b, 0)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            Q = [t + Vector((0.2 * a, 0.16 * b, 0)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            c = (f + t) / 2
            for k in range(4):
                m = (k + 1) % 4
                q = (P[k] + P[m] + Q[k] + Q[m]) / 4 - c
                g.tri('sloma', P[k], P[m], Q[m], q), g.tri('sloma', P[k], Q[m], Q[k], q)
    top = Vector((0.05, 0, 2.5))
    R = [pol(2 * math.pi * k / 12 + r.uniform(-0.08, 0.08), 1, 0) for k in range(12)]
    R = [Vector((p.x * cap * (0.95 if k % 2 else 0.72), p.y * cap * (1.12 if k % 2 else 0.86), (brim[0] if k % 2 else brim[1]) + r.uniform(-0.1, 0.08))) for k, p in enumerate(R)]
    for k in range(12):
        g.tri('sloma_jasna', R[k], R[(k + 1) % 12], top, (0, 0, 1), 0.2)
    g.fan('sloma_jasna', R[1::2], (0, 0, -1))
    A, B = ([pol(2.1 * k + 0.4, q, z, (0.05, 0)) for k in range(3)] for q, z in ((0.12, 2.3), (0.3, 2.7)))     # the cap's tied top
    g.ring('sloma_jasna', A, B), g.fan('sloma_jasna', B, (0, 0, 1))
    return g


def v2_bela():
    """Bulging bale with a belt of twine-pressed straw round its middle and flat ends."""
    g = Geo(6)
    r = g.r
    prof = [(2 * math.pi * k / 8 + math.pi / 8, 1.38 + r.uniform(-0.05, 0.03)) for k in range(8)]
    ring = lambda x, q: [Vector((x + r.uniform(-0.05, 0.05), q * R * math.cos(a), max(1.2 + q * R * math.sin(a), -0.08))) for a, R in prof]
    a, b, c, d = ring(-1.12, 0.86), ring(-0.42, 1.0), ring(0.42, 1.0), ring(1.12, 0.86)
    g.ring('bela', a, b), g.ring('bela_jasna', b, c), g.ring('bela', c, d)
    g.fan('bela_jasna', a, (-1, 0, 0)), g.fan('bela_jasna', d, (1, 0, 0))
    return g


def v2_bruzdy():
    """Five rows of broken slices, each lying a little across its neighbour."""
    g = Geo(21)
    r = g.r
    for y in (-4.6, -2.3, 0, 2.3, 4.6):
        cut = [-L / 2] + [-L / 2 + L * (k + r.uniform(-0.2, 0.2)) / 4 for k in (1, 2, 3)] + [L / 2]
        for x0, x1 in zip(cut, cut[1:]):
            t = r.uniform(-0.16, 0.16)
            A, B = ([Vector((x + s * 0.12 + dx, y + q + t * s, z)) for q, z, dx in ((-1.05, -0.4, 0), (r.uniform(0.1, 0.4), r.uniform(0.34, 0.6), s * r.uniform(-0.5, 0.1)), (0.85, -0.4, 0))] for x, s in ((x0, -1), (x1, 1)))
            for i, o in ((0, (0, -1, 1)), (1, (0, 1, 1))):
                g.tri('ziemia', A[i], A[i + 1], B[i], o), g.tri('ziemia', A[i + 1], B[i + 1], B[i], o)
            g.tri('ziemia', *A, (-1, 0, 0)), g.tri('ziemia', *B, (1, 0, 0))
    return g


V2 = {'zboze_a': lambda: v2_zboze(3), 'zboze_b': lambda: v2_zboze(17), 'mlode': v2_mlode, 'mendel': v2_mendel, 'bela': v2_bela, 'bruzdy': v2_bruzdy}


# ---------------------------------------------------------------- v3: dense rows of narrow one-faced ears
def v3_zboze(seed):
    """v2's rows, slimmer and crooked; on each 43 stalks swelling into an ear, in bunches."""
    g = Geo(seed)
    r = g.r
    foot, top = 1.15, 1.0
    for i, y in enumerate(ROWS):
        e = L / 2
        n0 = sum(map(len, g.f.values()))
        crest = [Vector((-e, y, top))] + [Vector((x, y + s * r.uniform(0.2, 0.3), top + r.uniform(-0.18, 0.12)))
                                          for x, s in zip(g.spread(3, 0, 0.2), (1, -1, 1) if (i + seed) % 2 else (-1, 1, -1))] + [Vector((e, y, top))]
        for s in (-1, 1):
            g.zip('lan', crest, [Vector((-e, y + s * foot, -1)), Vector((e, y + s * foot, -1))], (0, s, 0.3), 0.25)
        for k, s in ((0, -1), (-1, 1)):
            g.tri('lan', crest[k], Vector((s * e, y - foot, -1)), Vector((s * e, y + foot, -1)), (s, 0, 0))

        def at(x):          # crest at x
            for a, b in zip(crest, crest[1:]):
                if x <= b.x + 1e-6:
                    return a.lerp(b, (x - a.x) / (b.x - a.x))
            return crest[-1]
        left = LIMIT3['zboze_a'][0] // 5 - (sum(map(len, g.f.values())) - n0)
        ears = 9
        soft = 0.45             # a two-sided face's back gets the turned normal: straight-up ones would be black behind
        n = left - ears         # a full ear takes 2 triangles; half an ear (foot, one bulging shoulder, tip) takes 1
        bunch = [r.uniform(-0.25, 0.2) for _ in range(n // 3 + 2)]
        for k, x in enumerate(g.spread(n, 0, 0.28)):
            x += (1 - k % 3) * 0.14         # bunches of three draw together
            s = 1 if k % 2 else -1
            rim = abs(y) > 4
            if rim and k % 4 < 2:           # the module's long sides get three quarters of their row's ears
                s = 1 if y > 0 else -1
            side = y * s > 4
            c = at(x)
            low = r.uniform(-0.3, 0.15) if side else r.uniform(0.05, 0.55)
            y0 = c.y + s * (foot * (top - low) / (top + 1) - 0.02)
            tip = min(2.75, max(2.0, 2.4 + bunch[k // 3] + r.uniform(-0.2, 0.2)))
            yaw = (0.5 if (k // 2) % 2 else -0.4) + r.uniform(-0.25, 0.25)
            u = Vector((math.cos(yaw), math.sin(yaw), 0))
            P = Vector((x, y0, low))
            T = Vector((x + r.uniform(0.25, 0.5), c.y + s * r.uniform(0.05, 0.25) + 0.08, tip))
            m = P.lerp(T, 1 - r.uniform(0.55, 0.75) / (tip - low)) - Vector((0.04, 0, 0))     # where the ear begins
            if (k * ears) // n != ((k + 1) * ears) // n:
                w = r.uniform(0.48, 0.62)
                A, B = m - u * w / 2 - Vector((0, 0, r.uniform(0, 0.12))), m + u * w / 2 + Vector((0, 0, r.uniform(0, 0.12)))
                g.tri('klosy', P, B, A, (0, s, 0.2), soft), g.tri('klosy', A, B, T, (0, s, 0.2), soft)
            elif k % 3 == 0:        # a leafy stalk, broad at the foot: covers the mound's flank
                q = u * (r.uniform(0.42, 0.5) if side else r.uniform(0.3, 0.36))
                g.tri('klosy' if k % 2 else 'lan', P - q, P + q, T - Vector((0, 0, 0.1)), (0, s, 0.2), soft)
            else:
                q = 1 if r.random() < 0.5 else -1
                g.tri('klosy', P - u * q * 0.15, m + u * q * r.uniform(0.4, 0.54), T, (0, s, 0.2), soft)
    return g


V3 = {'zboze_a': lambda: v3_zboze(3), 'zboze_b': lambda: v3_zboze(18), 'mlode': lambda: v1_mlode(0.25, (1.5, 1.7), (0.6, 1.1), 0.25),
      'mendel': lambda: v2_mendel((0.40, 0.68), 0.8, (1.65, 1.78)), 'bela': lambda: v1_bela(0.3), 'bruzdy': lambda: v1_bruzdy(-1.6, 1.5, 0.5, 0.08)}


def main(v):
    models = {'v1': V1, 'v2': V2, 'v3': V3}[v]
    if v == 'v3':
        LIMIT.update(LIMIT3)
        COL.update({k: (c, COL[k][1]) for k, c in COL3.items()})
    bpy.ops.wm.read_factory_settings(use_empty=True)
    lines, roots, bad, x = [], [], 0, 0.0
    for n in ORDER:
        root, obs = models[n]().build(n)
        P = [p.co for o in obs for p in o.data.vertices]
        lo, hi = ([f(p[k] for p in P) for k in range(3)] for f in (min, max))
        tris = sum(len(o.data.polygons) for o in obs)
        assert all(q.area > 1e-4 for o in obs for q in o.data.polygons)
        over = tris > LIMIT[n][0] or len(obs) > LIMIT[n][1]
        bad += over
        lines.append(f'{v}_{n}: {tris} tris / {LIMIT[n][0]}, {len(obs)} meshes / {LIMIT[n][1]}, x {lo[0]:.2f}..{hi[0]:.2f}, y {lo[1]:.2f}..{hi[1]:.2f}, z {lo[2]:.2f}..{hi[2]:.2f}, box {hi[0]-lo[0]:.3f} x {hi[1]-lo[1]:.3f} x {hi[2]-lo[2]:.3f}, box centre {(lo[0]+hi[0])/2:.3f} {(lo[1]+hi[1])/2:.3f} {(lo[2]+hi[2])/2:.3f}' + (' OVER' if over else ''))
        bpy.ops.object.select_all(action='DESELECT')
        for o in [root] + obs:
            o.select_set(True)
        bpy.ops.export_scene.gltf(filepath=os.path.join(HERE, f'{v}_{n}.glb'), use_selection=True, export_yup=True, export_apply=True)
        roots.append((root, x - lo[0]))
        x += hi[0] - lo[0] + 2.0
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
