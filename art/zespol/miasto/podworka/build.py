"""City yards set (miasto.podworka, R23): fences, cart, woodpile, haystack, plain signpost. Prefix `pod`.

v1  weathered split rails, half-split planks, woven wattle; a shaft cart on spoked wheels with sacks; a stack of
    split billets; a stack round a pole; a board on one post with two braces under a small shingle roof.
v2  thick unbarked poles: two heavy logs a span, a palisade of stakes, coarse wattle under a brushwood coping; a
    cart with flared split-board sides on solid plank wheels; long logs between stakes with an axe; hay under a four-post roof (brog); a
    board in a forked trunk.
v3  the mix the critic chose: log fence and forked signpost of v2, the rest of v1, in one wood palette (every fence and
    post #564A3E), a stouter end post, the broken plank only in the _b picket span.

Drop-in for the slots `prop:fence*`, `prop:cart`, `prop:haystack`, `prop:woodpile` (Data/Kit, TownGen/Parts) and for
Prefabs.signpost: same boxes, axes and pivots (WPISY.md). Blender Z up, front -Y, 1 unit = 1 stud. Meshes
`pod_<thing>_<part>__<Roblox material>`, one colour a mesh, no textures.

python3 build.py v1|v2|v3                -> <v>_<thing>.glb, <v>.glb (all side by side) + counts and boxes
python3 build.py v1|v2|v3 render 1|2|3   -> <v>_N.png (env PCT, SAMPLES, CAM=x,y,z,tx,ty,tz,lens, OUT)
python3 build.py v1|v2|v3 karta          -> <v>_karta.jpg
"""
import bpy, bmesh, math, os, random, sys
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
VER = sys.argv[1] if len(sys.argv) > 1 else 'v1'
V2, V3 = VER == 'v2', VER == 'v3'       # in v3 kit() switches V2 on for the pieces taken from v2
pi, cos, sin = math.pi, math.cos, math.sin
V = Vector
bpy.ops.wm.read_factory_settings(use_empty=True)


def hexcol(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(((x + .055) / 1.055) ** 2.4 if x > .04045 else x / 12.92 for x in c) + (1.0,)


#       key: (mesh part, Roblox material, colour, roughness)
MT = {
    'zer': ('zerdzie', 'Wood', '#665847', .92), 'des': ('deski', 'WoodPlanks', '#6B5D4C', .92),
    'wik': ('wiklina', 'Wood', '#5E4E38', .95), 'slu': ('slupek', 'Wood', '#574B3F', .92),
    'kor': ('kora', 'Wood', '#4A3F35', .95), 'bel': ('belki', 'Wood', '#3B2C20', .9),
    'cie': ('ciecie', 'Wood', '#7F6A4A', .9), 'dac': ('gont', 'RoofShingles', '#463A33', .95),
    'zel': ('zelazo', 'Metal', '#2A2A2E', .55), 'wor': ('worki', 'Fabric', '#857658', .97),
    'sia': ('siano', 'Fabric', '#857244', .98), 'sic': ('siano_ciemne', 'Fabric', '#6C5A36', .98),
    'str': ('strzecha', 'Fabric', '#6F5D42', .98), 'kam': ('kamien', 'Slate', '#67625A', .95),
    'tra': ('trawa', 'Grass', '#4C6A3C', 1), 'mch': ('mech', 'Grass', '#4A5A34', 1),
}
if V3:      # one wood for all fences, posts and bark; sawn boards (cart, sign, woodpile lid) lighter; shafts, wheels, beams dark
    for k in ('kor', 'slu', 'wik'):
        MT[k] = (MT[k][0], 'Wood', '#564A3E', MT[k][3])
    MT['plo'] = ('deski', 'Wood', '#564A3E', .92)       # the picket span: its post must match, and it has one wood mesh
    MT['des'] = ('deski', 'WoodPlanks', '#74654F', .92)
_m = {}


def material(k):
    if k not in _m:
        m = _m[k] = bpy.data.materials.new('pod_' + MT[k][0])
        m.use_nodes = True
        b = m.node_tree.nodes['Principled BSDF']
        b.inputs['Base Color'].default_value = hexcol(MT[k][2])
        b.inputs['Roughness'].default_value = MT[k][3]
        b.inputs['Metallic'].default_value = .5 if k == 'zel' else 0
        if os.environ.get('BACK'):      # debug: faces Roblox would not draw glow magenta
            nt = m.node_tree
            g, x, e = (nt.nodes.new(n) for n in ('ShaderNodeNewGeometry', 'ShaderNodeMixShader', 'ShaderNodeEmission'))
            e.inputs[0].default_value = (1, 0, 1, 1)
            nt.links.new(g.outputs['Backfacing'], x.inputs[0])
            nt.links.new(b.outputs[0], x.inputs[1])
            nt.links.new(e.outputs[0], x.inputs[2])
            nt.links.new(x.outputs[0], nt.nodes['Material Output'].inputs[0])
    return _m[k]


class Thing:
    def __init__(self, name, seed, alias=None):
        self.name, self.bm, self.M, self.alias = name, {}, None, alias or {}
        self.r = random.Random(seed)

    def u(self, a, b):
        return self.r.uniform(a, b)

    def poly(self, k, pts):
        k = self.alias.get(k, k)
        bm = self.bm.setdefault(k, bmesh.new())
        bm.faces.new([bm.verts.new(self.M @ V(p) if self.M else V(p)) for p in pts])

    def poly_to(self, k, pts, out):
        """A face turned towards `out`."""
        a, b, c = (V(p) for p in pts[:3])
        self.poly(k, pts if (b - a).cross(c - a).dot(V(out)) > 0 else pts[::-1])

    def tube(self, k, path, rad, n, a0=0.0, caps=(0, 1), flat=1.0, wob=0.0, cap=None, slant=0.0, side=None):
        """Pole through `path` with radii `rad` (0 = a point), n sides; flat squashes across `side`; slant tilts the
        end cut; cap = another material for the end faces."""
        P = [V(p) for p in path]
        rings = []
        for i, p in enumerate(P):
            d = ((P[i + 1] - p) if i == 0 else (p - P[i - 1]) if i == len(P) - 1 else (P[i + 1] - P[i - 1])).normalized()
            ref = V(side) if side else (V((0, 0, 1)) if abs(d.z) < .8 else V((1, 0, 0)))
            a = (ref - d * ref.dot(d)).normalized()
            b = d.cross(a)
            if rad[i] <= 0:
                rings.append([p])
                continue
            ring = []
            for j in range(n):
                t = a0 + 2 * pi * j / n
                r = rad[i] * (1 + self.u(-wob, wob))
                q = p + a * (cos(t) * r) + b * (sin(t) * r * flat)
                if slant and i == len(P) - 1:
                    q += d * (cos(t - 1) * slant)
                ring.append(q)
            rings.append(ring)
        for A, B in zip(rings, rings[1:]):
            for j in range(n):
                q = (j + 1) % n
                if len(B) == 1:
                    self.poly(k, (A[j], A[q], B[0]))
                elif len(A) == 1:
                    self.poly(k, (A[0], B[q], B[j]))
                else:
                    self.poly(k, (A[j], A[q], B[q], B[j]))
        if caps[0] and len(rings[0]) > 1:
            self.poly(cap or k, rings[0][::-1])
        if caps[1] and len(rings[-1]) > 1:
            self.poly(cap or k, rings[-1])

    def hexa(self, k, lo, hi, drop=''):
        """Eight corners: lo and hi are quads, both counter-clockwise seen from above (hi over lo)."""
        lo, hi = [V(p) for p in lo], [V(p) for p in hi]
        if 'b' not in drop:
            self.poly(k, lo[::-1])
        if 't' not in drop:
            self.poly(k, hi)
        for i in range(4):
            if str(i) not in drop:
                n = (i + 1) % 4
                self.poly(k, (lo[i], lo[n], hi[n], hi[i]))

    def box(self, k, c, s, rot=(0, 0, 0), drop='', j=0.0):
        M = Matrix.Translation(c) @ Matrix.Rotation(rot[2], 4, 'Z') @ Matrix.Rotation(rot[1], 4, 'Y') @ Matrix.Rotation(rot[0], 4, 'X')
        q = lambda x, y, z: M @ V((x * s[0] / 2 + self.u(-j, j), y * s[1] / 2 + self.u(-j, j), z * s[2] / 2 + self.u(-j, j)))
        self.hexa(k, [q(-1, -1, -1), q(1, -1, -1), q(1, 1, -1), q(-1, 1, -1)],
                  [q(-1, -1, 1), q(1, -1, 1), q(1, 1, 1), q(-1, 1, 1)], drop)

    def blade(self, p, h, lean, w=.15, k='tra', both=True):
        p = V(p)
        a = self.u(0, pi)
        s = V((cos(a), sin(a), 0)) * w / 2
        t = p + V((lean[0], lean[1], h))
        self.poly(k, (p - s, p + s, t))
        if both:
            self.poly(k, (p + s, p - s, t))

    def tuft(self, p, n, h=.6, spread=.16, w=.15):
        a0 = self.u(0, 6)
        for i in range(n):
            a = a0 + 2 * pi * i / n
            hh = h * self.u(.7, 1.15)
            self.blade((p[0] + cos(a) * spread, p[1] + sin(a) * spread, p[2] - .12), hh + .12,
                       (cos(a) * hh * .4, sin(a) * hh * .4), w)

    def rock(self, k, c, s, j=.12):
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1)
        q = self.u(0, 6)
        for v in bm.verts:
            v.co *= 1 + self.u(-j, j)
            x, y = v.co.x * s[0], v.co.y * s[1]
            v.co = V((x * cos(q) - y * sin(q), x * sin(q) + y * cos(q), max(-.35, v.co.z) * s[2])) + V(c)
        bm.normal_update()
        for f in bm.faces:
            if f.normal.z > -.6:
                self.poly(k, [v.co.copy() for v in f.verts])
        bm.free()

    def bounds(self):
        P = [v.co for b in self.bm.values() for v in b.verts]
        return [min(p[i] for p in P) for i in range(3)], [max(p[i] for p in P) for i in range(3)]

    def fit(self, lo, hi):
        """Moves and (a few per cent) scales the whole thing onto the slot's box (None = leave this axis)."""
        a, b = self.bounds()
        for i in range(3):
            if lo[i] is None:
                continue
            s = (hi[i] - lo[i]) / (b[i] - a[i])
            if not .85 < s < 1.18:
                print('  !! fit', self.name, 'xyz'[i], round(s, 3))
            for m in self.bm.values():
                for v in m.verts:
                    v.co[i] = lo[i] + (v.co[i] - a[i]) * s
        return self

    def centre(self, ax, at=0.0):
        a, b = self.bounds()
        for m in self.bm.values():
            for v in m.verts:
                v.co[ax] += at - (a[ax] + b[ax]) / 2
        return self

    def meshes(self):
        out = []
        for k, bm in self.bm.items():
            nm = 'pod_%s_%s__%s' % (self.name, MT[k][0], MT[k][1])
            me = bpy.data.meshes.get(nm)
            if not me:
                me = bpy.data.meshes.new(nm)
                b = bm.copy()
                bmesh.ops.triangulate(b, faces=b.faces)
                b.to_mesh(me)
                b.free()
                me.materials.append(material(k))
            out.append(me)
        return out

    def place(self, M=Matrix()):
        root = bpy.data.objects.new('pod_' + self.name, None)
        bpy.context.scene.collection.objects.link(root)
        for me in self.meshes():
            o = bpy.data.objects.new(me.name, me)
            bpy.context.scene.collection.objects.link(o)
            o.parent = root
        root.matrix_world = M
        return root


# ------------------------------------------------------------------------------------------------ fences
def snap(t, post):
    """Flat ends of a span: the post's side (its first `post` vertices of the wood) at -2.7, the rails' ends at 2.7, so a
    rail always meets the next span's post."""
    k = 'zer' if 'zer' in t.bm else next(iter(t.bm))
    for i, v in enumerate(t.bm[k].verts):
        if i < post and v.co.x < PX - .06:
            v.co.x = -2.7
    for kk, m in t.bm.items():
        for v in m.verts:
            v.co.x = max(-2.7, v.co.x)
            if v.co.x > 2.5 and kk != 'tra':
                v.co.x = 2.7
    return t


# A span is built 5.4 long (x -2.7 .. 2.7) like the slot's old models; the game squeezes or stretches it to the real
# distance of two posts (4 .. 8). z = 0 is the ground, the foot stands at -1, the top at 2.8.
PX = -2.5


def plot_zerdzie(b):
    t = Thing('plot_zerdzie_' + 'ab'[b], 11 + b)
    if not V2:
        # split rails (three-sided, bowed) through a crooked post
        top = 2.8 if not b else 2.45
        t.tube('zer', [(PX, 0, -1), (PX, .03, .9), (PX + .05, -.07, top)], [.25, .22, .18], 5, 0, slant=.1)
        post = 45
        rows = ((2.12, 2.3, 2.04), (1.3, 1.16, 1.36), (.5, .62, .42)) if not b else ((2.2, 1.98, 2.1), (1.2, 1.36, 1.22))
        for i, (z0, z1, z2) in enumerate(rows):
            s = -1 if i % 2 else 1
            t.tube('zer', [(-2.62, .02 * s, z0), (t.u(-.4, .5), .07 * s, z1), (2.7, 0, z2)], [.17, .19, .13], 3, t.u(0, 2),
                   caps=(0, 1), flat=.72)
        if b:       # a broken third rail: its end lies in the grass; a thin stake props the span
            t.tube('zer', [(-2.6, .02, .72), (-.1, -.16, .02)], [.15, .11], 3, .5, flat=.75)
            t.tube('zer', [(.75, .17, -1), (.7, .2, 2.8)], [.12, .09], 3, .2, slant=.06)
        for x, y, n, h in ((PX + .1, -.22, 4, .75), (-.7, .1, 2, .5), (1.6, -.05, 2, .62)):
            t.tuft((x, y, 0), n, h, .13)
    else:
        # two heavy unbarked logs, tapering against each other, on a thick stake
        top = 2.8 if not b else 2.6
        t.tube('kor', [(PX, 0, -1), (PX + .02, 0, top - .3), (PX + .05, 0, top)], [.32, .27, .1], 5, 0)
        post = 45
        rows = ((2.0, 2.12, 1.98, .19, .24), (.95, .86, .98, .27, .2)) if not b else ((1.92, 1.8, 1.96, .24, .17), (.82, .96, .86, .2, .26))
        for i, (z0, z1, z2, r0, r1) in enumerate(rows):
            t.tube('kor', [(-2.62, 0, z0), (.2, .06 * (1 if i else -1), z1), (2.7, 0, z2)], [r0, (r0 + r1) / 2 + .02, r1], 5, t.u(0, 1), wob=.06)
        for x, y, n, h in ((PX + .1, -.3, 4, .8), (.5, .08, 3, .55), (1.9, -.1, 3, .6)):
            t.tuft((x, y, 0), n, h, .15, .17)
    return snap(t, post).fit((-2.7, None, -1), (2.7, None, 2.8)).centre(1)


def plot_deski(b):
    t = Thing('plot_deski_' + 'ab'[b], 21 + b, V3 and {'des': 'plo'})
    if not V2:
        # half-split planks (flat front, ridge behind) on two rails
        t.tube('des', [(PX, .06, -1), (PX, .04, 2.72)], [.32, .29] if V3 else [.27, .24], 4, pi / 4, slant=.08)
        post = 20
        for z in (.72, 1.86):
            t.tube('des', [(-2.6, .15, z + t.u(-.05, .05)), (2.7, .15, z + t.u(-.05, .05))], [.17, .15], 3, 0, caps=(0, 0), flat=.8)
        tops = (2.35, 2.62, 2.2, 2.8, 2.48, 1.5, 2.55) if not b else (2.5, 2.14, 2.7, 2.42, 2.8, 2.3, 2.6)
        if V3:      # the short plank stays whole in _a; only _b has a snapped one
            tops = (2.35, 2.62, 2.2, 2.8, 2.48, 2.0, 2.55) if not b else (2.5, 2.14, 2.7, 2.42, 1.45, 2.3, 2.6)
        x = -2.06
        for i, h in enumerate(tops):
            w = t.u(.5, .63)
            xc, l = x + w / 2, t.u(-.035, .035) * (2.4 if i == 3 else 1)
            sl = t.u(.08, .2) * (1 if i % 2 else -1) * ((2.2 if V3 else 1.5) if h < 1.6 else 1)
            f = lambda q, z: (xc + q * w / 2 + l * z, -.05, z)
            a, c, d, e = f(-1, -.45), f(1, -.45), f(1, h + sl), f(-1, h - sl)
            m0, m1 = (xc, .13, -.45), (xc + l * h, .12, h - .1)
            t.poly('des', (a, c, d, e))
            t.poly('des', (c, m0, m1, d))
            t.poly('des', (m0, a, e, m1))
            t.poly('des', (e, d, m1))
            x += w + t.u(.05, .13)
        for x, y, n, h in ((PX + .15, -.25, 3, .7), (-.4, -.2, 2, .5), (1.9, -.2, 3, .65)):
            t.tuft((x, y, 0), n, h, .12)
    else:
        # palisade: thick unbarked stakes, pointed, one lashing pole behind
        tops = (2.8, 2.3, 2.55, 2.1, 2.62, 2.36) if not b else (2.7, 2.42, 2.06, 2.8, 2.28, 2.5)
        for i, h in enumerate(tops):
            r = .37 if not i else t.u(.3, .36)
            x = -2.33 + i * .895 + (t.u(-.04, .04) if i else 0)
            y, l = t.u(-.05, .05), (t.u(-.09, .09) if i else 0)
            t.tube('kor', [(x, y, -1 if not i else -.5), (x + l, y, h - .5), (x + l * 1.2, y, h)], [r, r * .88, 0], 4, t.u(.3, 1.2) if i else pi / 4)
        post = 28
        t.tube('kor', [(-2.5, .32, 1.62), (2.7, .3, 1.7)], [.13, .11], 3, .3, caps=(0, 0))
        for x, y, n, h in ((-1.85, -.3, 3, .8), (.7, -.3, 3, .6)):
            t.tuft((x, y, 0), n, h, .2, .18)
    return snap(t, post).fit((-2.7, None, -1), (2.7, None, 2.8)).centre(1)


def plot_wiklina(b):
    """Rods woven round the posts and a stake between them: every course passes them on the other side than the last."""
    t = Thing('plot_wiklina_' + 'ab'[b], 31 + b)
    kk, post = 'kor' if V2 else 'wik', 20
    t.tube(kk, [(PX, 0, -1), (PX + .02, 0, (2.8, 2.6)[b])], [.32, .28] if V3 else [.26, .23] if not V2 else [.3, .26], 4, pi / 4, slant=.09)
    t.tube(kk, [(.12, 0, -.4), (.16, .02, ((2.5, 2.8) if not V2 else (2.62, 2.8))[b])], [.18, .14], 3, .4, slant=.07)
    rows, z0, step, h, a, w = (7, -.1, .315, .4, .17, .085) if not V2 else (4, -.1, .46, .58, .21, .12)
    xs = (-2.7, .12, 2.7)
    for r in range(rows):       # a course is a wedge: wide below, closed on top
        o = [a * (1 if (r + j) % 2 else -1) for j in range(3)]
        dz = [0 if j != 1 else t.u(-.06, .06) for j in range(3)]
        p = [V((x, o[j], z0 + r * step + dz[j])) for j, x in enumerate(xs)]
        q = [V((x, o[j] * .8, z0 + r * step + dz[j] + h)) for j, x in enumerate(xs)]
        th = V((0, w, 0))
        for j in range(2):
            t.poly(kk, (p[j] - th, p[j + 1] - th, q[j + 1], q[j]))
            t.poly(kk, (p[j + 1] + th, p[j] + th, q[j], q[j + 1]))
    if V2:      # the coping: a bundle of brushwood
        zt = z0 + rows * step + .22
        t.tube(kk, [(-2.7, 0, zt), (.1, .03, zt + .14), (2.7, 0, zt)], [.25, .3, .25], 5, .5, caps=(0, 0))
        t.tuft((PX + .2, -.36, 0), 3, .8, .16, .18)
        t.tuft((1.2, -.34, 0), 3, .6, .16, .18)
    else:       # rod ends sticking out, grass
        for x, z, e in ((.7, 1.75, .5), (-1.6, 1.1, .45)):
            t.poly(kk, ((x - .3, -.3, z - .07), (x + e, -.42, z + .1), (x - .3, -.28, z + .07)))
        for x, n in ((PX + .25, 3), (1.5, 3)):
            t.tuft((x, -.32, 0), n, .72, .16, .17)
    return snap(t, post).fit((-2.7, None, -1), (2.7, None, 2.8)).centre(1)


def slupek():
    t = Thing('slupek', 41)
    if not V2:
        t.tube('slu', [(0, 0, -1), (.03, .02, 1.0), (-.02, -.06, 2.7)], [.31, .29, .26] if V3 else [.25, .23, .18], 5, .3, slant=.1)
    else:
        t.tube('kor', [(0, 0, -1), (.02, 0, 2.45), (.05, 0, 2.8)], [.33, .27, .1], 5, .2)
        t.tube('kor', [(.1, -.1, 1.7), (.2, -.36, 2.1)], [.09, .06], 3)
    return t.fit((None, None, -1), (None, None, 2.8)).centre(0).centre(1)


# ------------------------------------------------------------------------------------------------ cart
# Slot: x +-2.05, y -4.95 (shaft tips) .. 2.85 (tail), axle at y 0.6, wheels 2.8 across at x +-1.85.
AX = (.6, 1.4)


def wheel(t, sx, spokes=7, seg=10):
    x, w = sx * 1.88, .15
    a0 = t.u(0, 1)
    P = lambda dx, r, i: (x + dx * w, AX[0] + cos(a0 + 2 * pi * i / seg) * r, AX[1] + sin(a0 + 2 * pi * i / seg) * r)
    for i in range(seg):
        n = i + 1
        t.poly_to('zel', (P(-1, 1.4, i), P(1, 1.4, i), P(1, 1.4, n), P(-1, 1.4, n)), V(P(0, 1.4, i)) - V((x, *AX)))
        for d in (-1, 1):
            t.poly_to('bel', (P(d, 1.4, i), P(d, 1.13, i), P(d, 1.13, n), P(d, 1.4, n)), (d, 0, 0))
        t.poly_to('bel', (P(-1, 1.13, i), P(1, 1.13, i), P(1, 1.13, n), P(-1, 1.13, n)), V((x, *AX)) - V(P(0, 1.4, i)))
    for i in range(spokes):
        a = a0 + 2 * pi * (i + .3) / spokes
        d = V((0, cos(a), sin(a)))
        t.tube('bel', [V((x, *AX)) + d * .16, V((x, *AX)) + d * 1.15], [.1, .075], 3, 0, caps=(0, 0))
    t.tube('bel', [(x - .2 * sx, *AX), (x + .17 * sx, *AX)], [.27, .2], 5, caps=(0, 1))


def disc(t, sx):
    """Solid wheel of three planks, an iron-shod rim, two battens."""
    x, w = sx * 1.88, .14
    edge = lambda y: .02 + 1.38 * math.sqrt(max(0, 1 - (y / 1.4) ** 2))
    for y0, y1, off in ((-1.4, -.47, 0), (-.5, .52, .045), (.49, 1.4, 0)):       # upright planks, the middle one proud
        up = [(y, edge(y)) for y in [y0 + (y1 - y0) * q for q in ((0, .3, .65, 1) if y0 < -1 else (0, .5, 1) if off else (0, .35, .7, 1))]]
        ring = [(y, z) for y, z in up] + [(y, -z) for y, z in up[::-1]]
        P = lambda d, q: V((x + d * (w + off), AX[0] + q[0] * cos(.3) - q[1] * sin(.3), AX[1] + q[0] * sin(.3) + q[1] * cos(.3)))
        for d in (-1, 1):
            t.poly_to('des', [P(d, q) for q in ring], (d, 0, 0))
        mid = P(0, ((y0 + y1) / 2, 0))
        for q0, q1 in zip(ring, ring[1:] + ring[:1]):
            if q0[0] != q1[0]:
                t.poly_to('kor', (P(-1, q0), P(1, q0), P(1, q1), P(-1, q1)), P(0, q0) + P(0, q1) - mid * 2)
    for z in (-.62, .55):
        t.box('bel', (x + sx * .22, AX[0] - z * sin(.3), AX[1] + z * cos(.3)), (.12, 1.9, .24), rot=(.3, 0, 0), drop='3' if sx > 0 else '1')
    t.tube('bel', [(x - .2 * sx, *AX), (x + .3 * sx, *AX)], [.3, .2], 6, caps=(0, 1))


def sack(t, c, s, lean=0.0, a=0.0):
    M = Matrix.Translation(c) @ Matrix.Rotation(a, 4, 'Z') @ Matrix.Rotation(lean, 4, 'X')
    keep, t.M = t.M, (t.M @ M if t.M else M)
    t.tube('wor', [(0, 0, 0), (0, 0, s * .5), (.03, 0, s * .97), (.05, 0, s * 1.2)],
           [s * .36, s * .43, s * .12, s * .2], 6, t.u(0, 1), flat=.8, wob=.07, side=(1, 0, 0), caps=(lean > 1, 1))
    t.M = keep


def woz():
    t = Thing('woz', 51, V2 and {'bel': 'kor', 'zel': 'kor'})
    for s in (-1, 1):
        (disc if V2 else wheel)(t, s)
    t.tube('bel', [(-1.75, *AX), (1.75, *AX)], [.14, .14], 3, pi / 4, caps=(0, 0))
    # the body tips about the axle until the shafts lie on the ground
    piv = Matrix.Translation((0, *AX))
    t.M = piv @ Matrix.Rotation(math.radians(13.2), 4, 'X') @ piv.inverted()
    y0, y1, z = -2.05, 2.75, 1.62
    for s in (-1, 1):
        if not V2:
            t.tube('bel', [(s * 1.02, y1 - .1, z - .02), (s * 1.0, y0 - .2, z - .02), (s * .82, -5.05, z - .14)], [.15, .15, .1], 4, pi / 4)
        else:
            t.tube('kor', [(s * 1.0, y1 - .1, z), (s * 1.02, y0 - .3, z), (s * .74, -5.05, z - .1)], [.17, .17, .1], 5, .2)
    k = 'des' if not V2 else 'bel'
    x = -1.3
    for i in range(4):
        w = (.62, .7, .6, .68)[i]
        t.box('des', (x + w / 2, (y0 + y1) / 2 + t.u(-.05, .05), z + .17), (w - .03, y1 - y0, .13), drop=('b1', 'b13', 'b13', 'b3')[i])
        x += w
    if not V2:
        for s in (-1, 1):
            for i, zz in enumerate((.52, 1.05)):
                t.box('des', (s * 1.36, (y0 + y1) / 2 + t.u(-.1, .1), z + zz), (.12, y1 - y0 + t.u(-.2, .15), .42), rot=(t.u(-.02, .02), s * .08, 0), drop='' if i else 'b')
            for y in (y0 + .3, .35, y1 - .3):
                t.tube('bel', [(s * 1.44, y, z - .1), (s * 1.6, y + t.u(-.05, .05), z + 1.5 + t.u(-.1, .12))], [.13, .1], 4, pi / 4)
        for y, h in ((y0 + .02, .5), (y1 - .02, .75)):
            t.box('des', (0, y, z + .22 + h / 2), (2.66, .12, h), drop='b')
        t.tube('bel', [(-1, y0 - .7, z), (1, y0 - .7, z)], [.11, .11], 3, caps=(0, 0))
        sack(t, (-.55, 1.75, z + .22), 1.35, -.12, .3)
        sack(t, (.62, 1.35, z + .22), 1.2, .1, 2)
        sack(t, (-.15, -.75, z + .3), 1.3, 1.25, 1.1)
    else:
        # flared wicker sides woven round stakes, a hay load
        for s in (-1, 1):
            ys = [y0 + (y1 - y0) * q for q in (0, .25, .5, .75, 1)]
            for y in ys[::2]:
                t.tube('kor', [(s * 1.28, y, z - .05), (s * 1.62, y, z + 1.5 + t.u(-.08, .12))], [.11, .08], 3, t.u(0, 1))
            for r in range(3):
                q = lambda j, up: V((s * (1.34 + .1 * (r + up) + (.11 if (r + j) % 2 and not up else -.04)), ys[j], z + .22 + r * .4 + up * .46))
                th = V((s * .1, 0, 0))
                for j in range(4):
                    t.poly_to('wik', (q(j, 0) + th, q(j + 1, 0) + th, q(j + 1, 1), q(j, 1)), (s, 0, 0))
                    t.poly_to('wik', (q(j, 0) - th, q(j + 1, 0) - th, q(j + 1, 1), q(j, 1)), (-s, 0, 0))
        for y, h in ((y0, .55), (y1, .62)):
            t.box('des', (0, y, z + .22 + h / 2), (2.7, .12, h), j=.02)
        gx, gy = (-1.38, -.7, .1, .75, 1.38), [y0 + .1 + (y1 - y0 - .2) * i / 5 for i in range(6)]
        H = {(i, j): z + (.55 if i in (0, 4) or j in (0, 5) else 1.25 + .35 * sin(j * 1.9 + i) + t.u(-.1, .1)) for i in range(5) for j in range(6)}
        for i in range(4):
            for j in range(5):
                a, b, c, d = ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))
                t.poly('sia', [(gx[p], gy[q], H[p, q]) for p, q in (a, b, c, d)])
        for i in range(12):
            y, s = t.u(y0 + .4, y1 - .3), t.r.choice((-1, 1))
            t.blade((s * t.u(1.0, 1.3), y, z + 1.05), t.u(-.1, .35), (s * t.u(.3, .6), t.u(-.3, .3)), .2, 'sia')
    t.M = None
    for x, y in ((1.95, 1.2),):
        t.tuft((x, y, 0), 3, .55, .2, .16)
    return seat(t)


def seat(t):
    a, b = t.bounds()
    for m in t.bm.values():
        for v in m.verts:
            v.co.y = -4.95 + (v.co.y - a[1]) * 7.8 / (b[1] - a[1])
            v.co.z -= a[2]
    return t.centre(0)


# ------------------------------------------------------------------------------------------------ woodpile, hay
def drewno():
    """Slot: 3.2 high, 2.9 deep, stretched along X from 4.4."""
    t = Thing('drewno', 61)
    if not V2:
        # split billets across the pile, their cut ends to both sides, between stakes, under three slabs of bark
        t.box('kor', (0, 0, 1.15), (3.7, 1.7, 2.3), drop='b')
        z = .06
        for r in range(4):
            n = 5 if r % 2 == 0 else 4
            x, h = -2.0 + (0 if n == 5 else .32), .62
            while x < 1.72:
                w = t.u(.62, .84)
                split = t.r.random() < .45
                for s in (-1, 1):
                    y1 = s * t.u(1.08, 1.32)
                    m = 4 if split else 5
                    a0 = t.u(0, 6)
                    ring = []
                    for i in range(m):
                        a = a0 + 2 * pi * i / m
                        ring.append((x + w / 2 + cos(a) * w * .52 * t.u(.9, 1.1), z + h / 2 + sin(a) * h * .56 * t.u(.9, 1.08)))
                    for i in range(m):
                        (ax, az), (bx, bz) = ring[i], ring[(i + 1) % m]
                        t.poly_to('kor', ((ax, 0, az), (bx, 0, bz), (bx, y1, bz), (ax, y1, az)),
                                  ((ax + bx) / 2 - x - w / 2, 0, (az + bz) / 2 - z - h / 2))
                    t.poly_to('cie', [(px, y1, pz) for px, pz in ring], (0, s, 0))
                x += w * .98
            z += h * .94
        for s in (-1, 1):
            for y in (-.75, .75):
                t.tube('bel', [(s * 2.02, y, 0), (s * 2.12, y + t.u(-.06, .06), 2.95 + t.u(-.15, .1))], [.13, .09], 4, t.u(0, 1))
        for i, (y, zz) in enumerate(((-.95, 2.6), (0, 2.78), (.95, 2.6))):
            t.box('des', (t.u(-.05, .05), y, zz), (4.35, 1.08, .13), rot=((.3, .02, -.3)[i], t.u(-.02, .02), t.u(-.02, .02)), j=.03)
    else:
        # long unbarked logs held by stakes, an axe left in the top one, a few split billets thrown on
        for n, zc in ((4, .4), (3, 1.06), (2, 1.72)):
            for i in range(n):
                y, r = (i - (n - 1) / 2) * .7, t.u(.35, .41)
                l, m = t.u(1.95, 2.15) - (4 - n) * .1, t.u(-.06, .06)
                t.tube('kor', [(-l + m, y, zc), (0, y + t.u(-.05, .05), zc + .03), (l + m, y, zc)], [r, r * .97, r * .9], 7, t.u(0, 1), caps=(1, 1), wob=.06, cap='cie')
        for x in (-1.25, 1.3):
            for s in (-1, 1):
                t.tube('bel', [(x, s * 1.4, 0), (x, s * 1.38, 1.9 + t.u(-.1, .3))], [.12, .09], 4, t.u(0, 1), slant=.06)
        for x, y, z, a in ((-.95, -.05, 2.3, .5), (-1.2, .2, 2.62, 1.9), (-.55, .3, 2.3, -.4)):
            t.tube('cie', [(x - cos(a) * .5, y - sin(a) * .5, z), (x + cos(a) * .5, y + sin(a) * .5, z + .04)], [.23, .21], 3, t.u(0, 2), caps=(1, 1))
        t.tube('bel', [(.62, -.33, 2.2), (1.55, -.42, 3.02)], [.06, .07], 4)
        q = Matrix.Translation((.66, -.34, 2.2)) @ Matrix.Rotation(-.72, 4, 'Y')
        t.hexa('zel', [q @ V(p) for p in ((-.12, -.07, -.3), (.24, -.02, -.34), (.24, .02, -.34), (-.12, .07, -.3))],
               [q @ V(p) for p in ((-.12, -.07, .14), (.12, -.06, .14), (.12, .06, .14), (-.12, .07, .14))])
    lo, hi = t.bounds()
    return t.fit((-2.2, None, 0), (2.2, None, 3.2)).centre(1)


def tufts(t, prof, n, z0, z1, k='sia', L=(.7, 1.3), w=.12):
    """Straws hanging on a turned body, lifted off it: pointed strips down the slope."""
    for i in range(n):
        a = 2 * pi * (i * .618034 + t.u(-.03, .03))
        z = t.u(z0, z1)
        rr = lambda q: next((r0 + (r1 - r0) * (q - a0) / (a1 - a0) for (r0, a0), (r1, a1) in zip(prof, prof[1:]) if a0 <= q <= a1), prof[0][0])
        l = t.u(*L)
        d, s = V((cos(a), sin(a), 0)), V((-sin(a), cos(a), 0))
        top = d * (rr(z) - .02) + V((0, 0, z))
        zb = max(.05, z - l)
        bot = d * (rr(zb) + t.u(.1, .22)) + V((0, 0, zb)) + s * t.u(-.15, .15)
        ww = w * t.u(.7, 1.3)
        mid = top.lerp(bot, .45) + d * .1
        t.poly_to(k, (top, mid - s * ww, bot, mid + s * ww), d + V((0, 0, .3)))


def stog():
    """Slot: 2.3 r across (yaw random); built at r = 2, so 4.6 across."""
    t = Thing('stog', 71, V2 and {'sic': 'str', 'des': 'kor'})
    if not V2:
        prof = [(1.72, 0), (2.02, .55), (2.12, 1.2), (1.95, 1.95), (1.55, 2.75), (1.0, 3.55), (.42, 4.2), (.14, 4.5)]
        t.tube('sia', [(.05 * sin(z * 2), .05 * cos(z * 1.4), z) for r, z in prof], [r for r, z in prof], 13, caps=(0, 1), wob=.05, side=(1, 0, 0))
        tufts(t, prof, 44, .7, 3.9)
        tufts(t, prof, 26, .5, 3.6, 'sic', w=.1)
        t.tube('sic', [(0, 0, 4.1), (.03, 0, 4.38), (.05, 0, 4.62)], [.5, .3, .2], 7, caps=(0, 1), wob=.1, side=(1, 0, 0))
        t.tube('bel', [(.05, 0, 4.3), (.1, .04, 5.35)], [.12, .08], 5, slant=.06)
        # brushwood under the stack, a wooden fork leaning on it
        for i in range(9):
            a = i * .7 + t.u(-.1, .1)
            t.tube('bel', [(cos(a) * 1.5, sin(a) * 1.5, .1), (cos(a + .12) * 2.18, sin(a + .12) * 2.18, .1 + t.u(-.05, .08))], [.09, .05], 3, caps=(0, 1))
        a = -1.9
        d, s = V((cos(a), sin(a), 0)), V((-sin(a), cos(a), 0))
        foot, neck = d * 2.27 + V((0, 0, .02)), d * 1.98 + s * .5 + V((0, 0, 2.6))
        t.tube('bel', [foot, neck], [.06, .055], 4)
        up = (neck - foot).normalized()
        for q in (-1, 0, 1):
            t.tube('bel', [neck, neck + s * .17 * q + up * .3, neck + s * .2 * q + up * .85 - d * .12], [.05, .045, .02], 3, caps=(0, 0))
        for i in range(7):
            a = i * .9 + .2
            t.tuft((cos(a) * 2.05, sin(a) * 2.05, 0), 2, .5, .1, .16)
    else:
        # brog: hay under a straw roof that slides on four poles
        for sx in (-1, 1):
            for sy in (-1, 1):
                t.tube('kor', [(sx * 1.85, sy * 1.85, 0), (sx * 1.83, sy * 1.86, 3), (sx * 1.8, sy * 1.82, 6.0 + t.u(-.35, .3))], [.19, .16, .11], 5, t.u(0, 1), slant=.07)
        prof = [(1.62, .3), (1.86, .9), (1.94, 1.7), (1.8, 2.5), (1.35, 3.3), (.6, 4.2)]
        t.tube('sia', [(0, 0, z) for r, z in prof], [r for r, z in prof], 12, pi / 12, caps=(0, 0), wob=.05, side=(1, 0, 0))
        tufts(t, prof, 46, .8, 2.8)
        tufts(t, prof, 18, .8, 2.7, 'sic', w=.1)
        t.box('des', (0, 0, .22), (3.6, 3.6, .2), drop='b')
        for s in (-1, 1):
            t.tube('kor', [(-1.86, s * 1.62, 3.62), (1.86, s * 1.6, 3.68)], [.12, .1], 4, .5, caps=(1, 1))
            t.tube('kor', [(s * 1.62, -1.86, 3.82), (s * 1.6, 1.86, 3.78)], [.12, .1], 4, .5, caps=(1, 1))
        # the roof: two thick courses of straw, ragged eaves, a tied top
        for (r0, z0), (r1, z1), jag in (((2.3, 3.6), (1.35, 4.75), 1), ((1.55, 4.55), (.18, 6.05), 1)):
            n = 16
            sq = lambda a, r: V((cos(a), sin(a), 0)) * r * (1 / max(abs(cos(a)), abs(sin(a)))) ** .55
            for i in range(n):
                a, b = 2 * pi * (i + .5) / n, 2 * pi * (i + 1.5) / n
                j0, j1 = (.13 if i % 2 else -.08), (.13 if (i + 1) % 2 else -.08)
                lo0, lo1 = sq(a, r0) + V((0, 0, z0 - j0)), sq(b, r0) + V((0, 0, z0 - j1))
                hi0, hi1 = sq(a, r1) + V((0, 0, z1)), sq(b, r1) + V((0, 0, z1))
                t.poly('str', (lo0, lo1, hi1, hi0))
                t.poly('str', (lo1, lo0, lo0 * .3 + V((0, 0, lo0.z * .7 + .7)), lo1 * .3 + V((0, 0, lo1.z * .7 + .7))))
        t.tube('sic', [(0, 0, 5.75), (0, 0, 6.12), (.04, 0, 6.5)], [.34, .16, .3], 6, wob=.12, side=(1, 0, 0))
        for i in range(8):
            a = i * .785 + .3
            t.tuft((cos(a) * 2.0, sin(a) * 2.0, 0), 2, .5, .1, .16)
    a, b = t.bounds()
    s = 4.6 / max(b[0] - a[0], b[1] - a[1])
    for m in t.bm.values():
        for v in m.verts:
            v.co *= s
            v.co.z -= a[2] * s
    return t.centre(0).centre(1)


# ------------------------------------------------------------------------------------------------ signpost
# Prefabs.signpost writes the names on an unseen board 7 x 2.6, its middle 6 over the ground, in the plane y = 0: the
# planks stay within +-0.1 of it for |x| < 3.4, z 4.7 .. 7.3, on both faces. Height 8.46 like the old model.
def drogowskaz():
    t = Thing('drogowskaz', 81, V2 and {'bel': 'kor'})
    cuts = (4.7, 5.52, 6.42, 7.3) if not V2 else (4.7, 5.98, 7.3)
    for i, (z0, z1) in enumerate(zip(cuts, cuts[1:])):
        e0, e1 = 3.5 + t.u(-.04, .06), 3.5 + t.u(-.04, .06)
        dz = .025 if i else 0
        ys = .1
        P = lambda x, y, z: (x, y, z)
        a, b = t.u(-.02, .02), t.u(-.02, .02)
        t.hexa('des', [P(-e0, -ys, z0 + dz + a), P(e1, -ys, z0 + dz + b), P(e1, ys, z0 + dz + b), P(-e0, ys, z0 + dz + a)],
               [P(-e0 + a, -ys, z1), P(e1 + b, -ys, z1), P(e1 + b, ys, z1), P(-e0 + a, ys, z1)])
    if not V2:
        t.box('bel', (0, 0, 6.0), (6.6, .06, 2.5), drop='bt13')
        t.tube('bel', [(0, 0, 0), (.07, .03, 2.2), (0, 0, 4.5)], [.44, .37, .38], 7, .3, caps=(0, 1), wob=.05)
        t.box('bel', (0, 0, 4.55), (7.7, .44, .32), j=.02)          # the saddle beam on the post
        for s in (-1, 1):
            t.tube('bel', [(s * .2, 0, 2.75), (s * 2.2, 0, 4.5)], [.19, .17], 4, pi / 4, caps=(0, 0))
            t.box('bel', (s * 3.62, 0, 6.05), (.3, .36, 3.0), j=.015)
        t.box('bel', (0, 0, 7.46), (7.7, .36, .24), drop='b')
        for s in (-1, 1):           # shingles: two courses of uneven boards a side
            for r in range(2):
                x = -4.1
                n = 5 if r else 6
                for i in range(n):
                    w = 8.2 / n
                    j = t.u(-.05, .05)
                    y0, z0, y1, z1 = .72 - r * .32 + j, 7.72 + r * .42 - j * .6, .3 - r * .3, 8.12 + r * .28
                    q = lambda xx, yy, zz: (xx, s * yy, zz)
                    a, b = x, x + w
                    t.poly_to('dac', (q(a, y0, z0), q(b, y0, z0), q(b, y1, z1), q(a, y1, z1)), (0, s, 1))
                    t.poly_to('dac', (q(a, y0, z0), q(b, y0, z0), q(b, y0 - .02, z0 - .11), q(a, y0 - .02, z0 - .11)), (0, s, -.1))
                    x += w
            for z, up in ((0, -1), (.05, 1)):       # the boarding under the shingles
                t.poly_to('dac', ((-4.08, s * .6, 7.66 + z), (4.08, s * .6, 7.66 + z), (4.08, 0, 8.16 + z), (-4.08, 0, 8.16 + z)), (0, 0, up))
            for e in (-1, 1):
                t.poly_to('dac', ((e * 4.08, 0, 8.36), (e * 4.08, s * .66, 7.68), (e * 4.08, 0, 7.6)), (e, 0, 0))
        t.tube('dac', [(-4.18, 0, 8.35), (0, .02, 8.33), (4.18, 0, 8.36)], [.13, .13, .13], 4, 0)
        for x, y, s in ((-.5, -.3, .4), (.52, -.2, .36), (.1, .5, .42), (-.35, .42, .28)):
            t.rock('kam', (x, y, .12), (s, s * .85, s * .75))
    else:
        # a forked trunk: the board lies in the fork, a halved log for its cap, a cairn at the foot
        t.box('bel', (0, 0, 6.0), (6.6, .06, 2.5), drop='bt13')
        t.tube('kor', [(0, 0, 0), (-.08, 0, 1.6), (.02, 0, 3.0)], [.56, .45, .5], 7, .3, caps=(0, 0), wob=.07)
        for s, p, r in ((-1, [(0, 0, 2.7), (-.95, 0, 3.75), (-1.9, 0, 4.58)], (.42, .31, .25)), (1, [(0, 0, 2.65), (1.1, 0, 3.55), (2.3, 0, 4.58)], (.4, .28, .22))):
            t.tube('kor', p, r, 6, .2, caps=(0, 1), wob=.05)
        t.tube('kor', [(.4, -.05, 1.75), (.72, -.2, 2.15)], [.14, .1], 5, cap='cie')
        t.tube('kor', [(-3.8, 0, 4.5), (0, 0, 4.42), (3.85, 0, 4.52)], [.2, .25, .19], 6, wob=.06, cap='cie')
        for s in (-1, 1):
            t.tube('kor', [(s * 3.62, 0, 4.4), (s * 3.66, 0, 6.0), (s * 3.6, 0, 7.7)], [.2, .18, .17], 5, t.u(0, 1), caps=(0, 0))
        # the halved log
        R = [(-4.2, .58), (-1.4, .63), (1.5, .6), (4.2, .5)]
        arc = [(1.0, 0), (.78, .55), (.05, .92), (-.8, .56), (-1.0, 0)]
        g = [[V((x, c * r, 7.5 + h * r * 1.45 + .04 * sin(x))) for c, h in arc] for x, r in R]
        for A, B in zip(g, g[1:]):
            for j in range(4):
                t.poly_to('kor', (A[j], B[j], B[j + 1], A[j + 1]), (0, arc[j][0] + arc[j + 1][0], arc[j][1] + arc[j + 1][1]))
            t.poly_to('kor', (A[0], B[0], B[4], A[4]), (0, 0, -1))
        t.poly_to('cie', g[0], (-1, 0, 0))
        t.poly_to('cie', g[-1], (1, 0, 0))
        for i in range(8):
            a = i * .785 + t.u(-.15, .15)
            s = t.u(.4, .56)
            t.rock('kam', (cos(a) * .72, sin(a) * .66, .16), (s, s * .8, s * .75))
    # the board stays exactly in the middle of the box (the game's pivot): both sides cut to the same reach
    lim = (4.2, 1.0) if V2 else (4.18, .72)
    for m in t.bm.values():
        for v in m.verts:
            for i in (0, 1):
                v.co[i] = max(-lim[i], min(lim[i], v.co[i]))
    a, b = t.bounds()
    assert abs(a[1] + b[1]) < .02 and abs(a[0] + b[0]) < .02, (a, b)
    return t.fit((None, None, 0), (None, None, 8.46))


#            thing: (maker, triangles, meshes, name of the import)
SET = [
    (lambda: plot_zerdzie(0), 90, 2, 'city_fencerail_%s'), (lambda: plot_zerdzie(1), 90, 2, 'city_fencerail_%sb'),
    (lambda: plot_deski(0), 90, 2, 'city_fencepicket_%s'), (lambda: plot_deski(1), 90, 2, 'city_fencepicket_%sb'),
    (lambda: plot_wiklina(0), 90, 2, 'city_fencewattle_%s'), (lambda: plot_wiklina(1), 90, 2, 'city_fencewattle_%sb'),
    (slupek, 30, 1, 'city_fencepost_%s'), (woz, 600, 5, 'city_cart_%s'), (drewno, 600, 5, 'city_woodpile_%s'),
    (stog, 600, 5, 'city_haystack_%s'), (drogowskaz, 400, 4, 'city_signpost_%s'),
]


def kit():
    global V2
    out = {}
    for mk, tl, ml, nm in SET:
        if V3:
            V2 = 'fencerail' in nm or 'signpost' in nm
        t = mk()
        me = t.meshes()
        t.tris, t.nm = sum(len(m.polygons) for m in me), len(me)
        t.out = nm % {'v1': '02', 'v2': '03', 'v3': '04'}[VER]
        a, b = t.bounds()
        print('%-16s %4d/%d tris %d/%d meshes  %s .. %s%s' % (
            t.name, t.tris, tl, t.nm, ml, tuple(round(v, 2) for v in a), tuple(round(v, 2) for v in b),
            '   !! OVER' if t.tris > tl or t.nm > ml else ''))
        out[t.name] = t
    return out


def export(path, roots):
    bpy.ops.object.select_all(action='DESELECT')
    for r in roots:
        for o in [r] + list(r.children):
            o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True, export_yup=True, export_apply=False)


def main():
    K = kit()
    roots, x = [], 0
    for n, t in K.items():
        r = t.place()
        r.name = t.out
        export(os.path.join(HERE, '%s_%s.glb' % (VER, n)), [r])
        roots.append((r, t))
    for r, t in roots:
        a, b = t.bounds()
        r.location = (x - a[0], 0, 0)
        x += b[0] - a[0] + 1.5
    export(os.path.join(HERE, VER + '.glb'), [r for r, _ in roots])


if __name__ == '__main__':
    cmd = sys.argv[2] if len(sys.argv) > 2 else ''
    if cmd == 'render':
        exec(open(os.path.join(HERE, 'scena.py')).read())
    elif cmd == 'karta':
        from PIL import Image
        im = Image.new('RGB', (1280, 1080), '#1A2236')
        for i, (w, h, x, y) in enumerate(((1280, 720, 0, 0), (636, 354, 0, 726), (636, 354, 644, 726))):
            p = Image.open(os.path.join(HERE, '%s_%d.png' % (VER, i + 1))).convert('RGB')
            s = max(w / p.width, h / p.height)
            p = p.resize((round(p.width * s), round(p.height * s)), Image.LANCZOS)
            l, t = (p.width - w) // 2, (p.height - h) // 2
            im.paste(p.crop((l, t, l + w, t + h)), (x, y))
        im.save(os.path.join(HERE, VER + '_karta.jpg'), quality=90)
    else:
        main()
