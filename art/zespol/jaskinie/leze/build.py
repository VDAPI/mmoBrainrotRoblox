"""Wyvern Lair (ashen_lair), team models v03: python3 build.py view.json [name,name]
1 unit = 1 stud, Z up, front = -Y (to the room), origin = floor. One mesh per colour: <glb>_<part>__<Roblox material>.
The helpers (add .. spline, export) come from ../nora/build.py; `dragon_*`, `queennest` share one origin: the middle of the
lava ring. `sky_*` are made for one hole from the exported ceiling (view.json: tools/maps/caveview.luau): rot 0, Z = the game's y."""
import json, math, os, random, sys
import bpy, bmesh
from mathutils import Vector, Matrix
import numpy as np
from mathutils.bvhtree import BVHTree
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '../../miasto/okna'))
from odwroc import closed  # noqa: E402
from sprawdz_belki import judge, pieces  # noqa: E402
pi = math.pi
D = json.load(open(sys.argv[1])); half, st, FL, CE = D['half'], D['step'], D['floor'], D['ceiling']
# colour: hex, Roblox material, glow (Neon), alpha
C = {
    'bas': ('#55565E', 'Basalt'), 'bas_d': ('#34343B', 'Basalt'), 'dust': ('#756B5C', 'Slate'), 'ash': ('#77706C', 'Slate'),
    'bone': ('#C2B79E', 'SmoothPlastic'), 'bone_d': ('#857865', 'SmoothPlastic'), 'hole': ('#141114', 'SmoothPlastic'),
    'hide': ('#5E4A3C', 'Fabric'), 'hide_l': ('#93725A', 'Fabric'),
    'char': ('#40342D', 'Wood'), 'char_l': ('#84664A', 'Wood'), 'plank': ('#4B3B2F', 'WoodPlanks'),
    'iron': ('#55575E', 'Metal'), 'shield': ('#2A2523', 'Wood'), 'brass': ('#8C7040', 'Metal'), 'cloth': ('#6E614E', 'Fabric'), 'sack': ('#8A7654', 'Fabric'), 'dune': ('#FFD28B', 'Sand'),  # the game dims it to the ground's own #A98B5C (Logic/CaveModels.tone)
    'sand': ('#C2A06A', 'Sand'), 'egg': ('#FF8A28', 'Neon', 1.5), 'egg_m': ('#E2581A', 'Neon', .9), 'eggshell': ('#2B2A30', 'Basalt'), 'eggshell_d': ('#17171B', 'Slate'), 'pale': ('#CDBFA4', 'SmoothPlastic'), 'pale_d': ('#8F7C60', 'SmoothPlastic'),
    'crust': ('#564F4D', 'Slate'), 'bas_m': ('#514C4A', 'Basalt'), 'lip': ('#67605A', 'Slate'), 'crack': ('#2A1C15', 'Basalt'), 'stone': ('#242329', 'Slate'), 'stone_d': ('#121115', 'Slate'), 'crust_d': ('#38302E', 'Basalt'), 'ember': ('#8E2409', 'Neon', .5), 'stone_w': ('#1A191D', 'Slate'),
    'scale': ('#4A504C', 'SmoothPlastic'), 'burnt': ('#25201F', 'Wood'), 'petal': ('#8B8A88', 'Slate'), 'soot': ('#3B3B40', 'Metal'), 'web': ('#3D3835', 'Fabric'), 'shell': ('#A3957B', 'Limestone'),
    'moult': ('#857563', 'Fabric'), 'hollow': ('#7A6B59', 'Fabric'),
    'beam': ('#FFDDA2', 'Neon', 1.0, .006), 'sky': ('#EBD5A8', 'Neon', .95), 'sky_d': ('#7D7266', 'Basalt'), 'fall': ('#D8B478', 'Sand'),
}
G = {}
NEST = (272.7, -218.7, -60, -6)  # game x, z, turn and y of the dragon's origin


def ground(x, y, liquid=False):
    """the floor of the cave under (x, y) of the dragon's model, in its own Z; liquid: is it lava"""
    a = math.radians(NEST[2]); c, s_ = math.cos(a), math.sin(a)
    i, j = int(round((NEST[0] + x * c - y * s_ + half) / st)), int(round((NEST[1] - x * s_ - y * c + half) / st))
    return bool(D['liquid'][j][i]) if liquid else (FL[j][i] or 0) - NEST[3]


NOW = ['']
# fewer meshes: a model's colour -> another one it has already
MERGE = {'wagon': {'char': 'burnt', 'cloth': 'burnt'}, 'queennest': {'hide': 'eggshell_d', 'char': 'burnt', 'char_l': 'char', 'iron': 'eggshell', 'shield': 'eggshell'},
         'roost': {'bone': 'shell', 'pale': 'shell', 'pale_d': 'dust'}, 'fallen': {'hide_l': 'web', 'bone_d': 'bone', 'hole': 'web'},
         'brood': {'egg_m': 'egg', 'eggshell_d': 'bas_d', 'eggshell': 'bas_d'}, 'stash': {'iron': 'soot', 'brass': 'soot', 'char': 'shield', 'plank': 'char', 'hole': 'shield'},
         'perch': {'dust': 'bas', 'pale': 'shell', 'pale_d': 'shell', 'bone': 'shell'}, 'moult': {'bone': 'shell'},
         'redoubt': {'bas_d': 'bas', 'char': 'burnt', 'shield': 'burnt'}, 'ballista': {'cloth': 'char', 'plank': 'char_l'}}


def add(m, vs, fs, smooth=False, M=None):
    m = MERGE.get(NOW[0], {}).get(m, m)
    V, F = G.setdefault(m, ([], []))
    o = len(V)
    V.extend((M @ Vector(v) if M else Vector(v)) for v in vs)
    F.extend((tuple(i + o for i in f), smooth) for f in fs)


def at(x=0, y=0, z=0, rz=0, rx=0, ry=0, s=1):
    M = Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(rz), 4, 'Z') @ Matrix.Rotation(math.radians(rx), 4, 'X') \
        @ Matrix.Rotation(math.radians(ry), 4, 'Y')
    return M @ (Matrix.Diagonal((*s, 1)) if isinstance(s, tuple) else Matrix.Scale(s, 4))


def hull(m, pts, M=None):
    b = bmesh.new()
    for p in pts:
        b.verts.new(p)
    r = bmesh.ops.convex_hull(b, input=b.verts)
    bmesh.ops.delete(b, geom=list(set(r['geom_interior'] + r['geom_unused'])), context='VERTS')
    b.verts.index_update()
    add(m, [v.co.copy() for v in b.verts], [[v.index for v in f.verts] for f in b.faces], False, M)
    b.free()
def rock(m, c, s, seed, n=13, moss=None, M=None):
    r = random.Random(seed); pts = []
    for i in range(n):
        z = 1 - 2 * (i + 0.5) / n; a = i * 2.4 + r.uniform(-.4, .4); q = math.sqrt(1 - z * z); k = r.uniform(.8, 1.12)
        pts.append((c[0] + q * math.cos(a) * s[0] * k, c[1] + q * math.sin(a) * s[1] * k, c[2] + z * s[2] * k))
    hull(m, pts, M)
    if moss:  # a cushion on the top
        hull(moss, [(c[0] + math.cos(a) * s[0] * r.uniform(.45, .7), c[1] + math.sin(a) * s[1] * r.uniform(.45, .7), c[2] + s[2] * h)
                    for a in [k * pi / 3.5 for k in range(7)] for h in (.62, .9)] + [(c[0], c[1], c[2] + s[2] * 1.12)], M)


def box(m, c, s, M=None, rot=(0, 0, 0)):
    q = at(*c, rz=rot[2], rx=rot[0], ry=rot[1])
    q = M @ q if M else q
    x, y, z = (v / 2 for v in s)
    add(m, [(-x, -y, -z), (x, -y, -z), (x, y, -z), (-x, y, -z), (-x, -y, z), (x, -y, z), (x, y, z), (-x, y, z)],
        [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], False, q)


def tube(m, path, rad, n=6, smooth=True, M=None, caps=True):
    """swept tube; rad = number or list"""
    P = [Vector(p) for p in path]; k = len(P)
    rad = rad if isinstance(rad, (list, tuple)) else [rad] * k
    vs, fs = [], []
    up = None
    for i, p in enumerate(P):
        t = (P[min(i + 1, k - 1)] - P[max(i - 1, 0)]).normalized()
        if up is None:
            up = t.orthogonal().normalized()
        u = (up - t * up.dot(t)); u = u.normalized() if u.length > 1e-4 else t.orthogonal().normalized(); up = u
        w = t.cross(u)
        for j in range(n):
            a = 2 * pi * j / n
            vs.append(p + (u * math.cos(a) + w * math.sin(a)) * rad[i])
    for i in range(k - 1):
        for j in range(n):
            a, b = i * n + j, i * n + (j + 1) % n
            fs.append((a, b, b + n, a + n))
    if caps:
        fs += [tuple(reversed(range(n))), tuple(range((k - 1) * n, k * n))]
    add(m, vs, fs, smooth, M)


def lathe(m, prof, n=12, M=None, smooth=True, wob=0, seed=0):
    """profile [(r, z)] round Z"""
    r = random.Random(seed); ph = r.uniform(0, 6); vs, fs = [], []
    for (rr, z) in prof:
        for j in range(n):
            a = 2 * pi * j / n; k = 1 + wob * (math.sin(3 * a + ph) + .6 * math.sin(5 * a + ph * 2))
            vs.append((math.cos(a) * rr * k, math.sin(a) * rr * k, z))
    for i in range(len(prof) - 1):
        for j in range(n):
            a, b = i * n + j, i * n + (j + 1) % n
            fs.append((a, b, b + n, a + n))
    add(m, vs, fs, smooth, M)


def ball(m, c, s, n=8, k=5, M=None, smooth=True, rz=0, rx=0):
    q = at(*c, rz=rz, rx=rx, s=s if isinstance(s, tuple) else (s, s, s))
    lathe(m, [(math.cos(a), math.sin(a)) for a in [-pi / 2 * .98 + pi * .98 * i / k for i in range(k + 1)]], n, M @ q if M else q, smooth)


def cyl(m, c, r, h, n=10, r2=None, M=None, rot=(0, 0, 0), smooth=False):
    q = at(*c, rz=rot[2], rx=rot[0], ry=rot[1]); q = M @ q if M else q
    r2 = r if r2 is None else r2
    vs = [(math.cos(2 * pi * j / n) * rr, math.sin(2 * pi * j / n) * rr, z) for rr, z in ((r, 0), (r2, h)) for j in range(n)]
    add(m, vs, [(j, (j + 1) % n, n + (j + 1) % n, n + j) for j in range(n)] + [tuple(reversed(range(n))), tuple(range(n, 2 * n))], smooth, q)


def sheet(m, P, nu, nv, both=True, smooth=True, M=None, off=0.06):
    vs = [Vector(P(i / nu, j / nv)) for j in range(nv + 1) for i in range(nu + 1)]
    fs = [(j * (nu + 1) + i, j * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i) for j in range(nv) for i in range(nu)]
    add(m, vs, fs, smooth, M)
    if both:
        nrm = (vs[1] - vs[0]).cross(vs[nu + 1] - vs[0]); nrm = nrm.normalized() * off if nrm.length > 1e-6 else Vector((0, off, 0))
        add(m, [v - nrm for v in vs], [tuple(reversed(f)) for f in fs], smooth, M)


def top(x, y):
    """the highest surface built so far over (x, y) of the model: nothing placed on it hangs free"""
    best = None
    for V, F in G.values():
        for f, _ in F:
            for k in range(1, len(f) - 1):
                a, b, c = V[f[0]], V[f[k]], V[f[k + 1]]; d = (b.y - c.y) * (a.x - c.x) + (c.x - b.x) * (a.y - c.y)
                if abs(d) < 1e-9:
                    continue
                u = ((b.y - c.y) * (x - c.x) + (c.x - b.x) * (y - c.y)) / d; v = ((c.y - a.y) * (x - c.x) + (a.x - c.x) * (y - c.y)) / d
                if u >= 0 and v >= 0 and u + v <= 1:
                    z = u * a.z + v * b.z + (1 - u - v) * c.z; best = z if best is None else max(best, z)
    return best


def log(m, a, b, r, seed, n=6, inner='bark_l'):
    """a snapped trunk from a to b, slightly bent, its far end torn into splinters"""
    q = random.Random(seed); a, b = Vector(a), Vector(b); d = b - a; L = d.length; t = d / L; e = t.orthogonal().normalized(); w = t.cross(e)
    tube(m, [a, a + d * .5 + e * q.uniform(-.5, .5), b], [r * .9, r * 1.08, r * .82], n)
    for k in range(4):
        g = 2 * pi * k / 4 + q.uniform(-.4, .4); o = (e * math.cos(g) + w * math.sin(g)) * r * .45
        c = b + o - t * .2; h = q.uniform(.7, 1.9); z = (t + o * .16).normalized()
        add(inner, [c + (e * math.cos(g + j) + w * math.sin(g + j)) * r * .5 for j in (0, 2.1, 4.2)] + [c + z * h], [(0, 1, 3), (1, 2, 3), (2, 0, 3)])


def bones(c, n, seed, r=2.5, M=None):
    q = random.Random(seed)
    for _ in range(n):
        a, d, t = q.uniform(0, 6.3), q.uniform(0, r), q.uniform(0, 6.3); L = q.uniform(.7, 1.5)
        x, y = c[0] + math.cos(a) * d, c[1] + math.sin(a) * d
        tube('bone', [(x - math.cos(t) * L, y - math.sin(t) * L, c[2] + .16), (x + math.cos(t) * L, y + math.sin(t) * L, c[2] + .2)], .15, 4, M=M)


def spline(P, k=4):
    P = [Vector(p) for p in P]; Q = [P[0] * 2 - P[1]] + P + [P[-1] * 2 - P[-2]]; out = []
    for i in range(1, len(Q) - 2):
        a, b, c, d = Q[i - 1:i + 3]
        for j in range(k):
            t = j / k
            out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return out + [P[-1]]


# ----------------------------------------------------------------------------------------------------------- basalt
def hexcol(x, y, r, z0, z1, q, cap='dust', m='bas', cuts=2, lean=(0, 0), base=None):
    """one column of basalt: 6 sides, joints where the blocks slipped a little, a chamfered dusty head"""
    zs = [z0] + sorted(z0 + (z1 - z0) * q.uniform(.3, .92) for _ in range(cuts)) + [z1]; H = max(1, abs(z1 - z0)); ph = q.uniform(-.1, .1)
    zs[0] = z0 if base is None else base  # deep in the ground: slopes and ledges
    for i in range(len(zs) - 1):
        a, b = zs[i], zs[i + 1]; dx, dy, k = q.uniform(-.1, .1) * r, q.uniform(-.1, .1) * r, r * q.uniform(.93, 1.05); vs = []
        for z in (a, b):
            t = (z - z0) / H * (1 if z1 > z0 else -1)
            vs += [(x + dx + lean[0] * t + math.cos(ph + pi / 3 * j) * k, y + dy + lean[1] * t + math.sin(ph + pi / 3 * j) * k, z) for j in range(6)]
        last = i == len(zs) - 2; F = [(j, (j + 1) % 6, 6 + (j + 1) % 6, 6 + j) for j in range(6)]
        if z1 < z0:
            F = [f[::-1] for f in F]
        add(m, vs, F)
        c = [Vector(v) for v in vs[6:]]; mid = sum(c, Vector()) / 6; d = 1 if z1 > z0 else -1
        if last:
            tilt = q.uniform(-.18, .18); t = [mid + (v - mid) * .78 + Vector((0, 0, d * r * .16 + (v.x - mid.x) * tilt)) for v in c]
            F = [(j, (j + 1) % 6, 6 + (j + 1) % 6, 6 + j) for j in range(6)] + [tuple(range(6, 12))]
            add(cap, c + t, F if d > 0 else [f[::-1] for f in F])
        else:
            add(m, c, [tuple(range(6)) if d > 0 else tuple(reversed(range(6)))])


def organ(fn, w, d, r, seed, cap='dust', z0=-3, dark=.22):
    """hexagonal lattice w x d; fn(x, y) = height or None; the back is +Y"""
    q = random.Random(seed); dx, dy = r * 1.5, r * math.sqrt(3); n = 0
    for i in range(int(-w / 2 / dx) - 1, int(w / 2 / dx) + 2):
        for j in range(int(-d / 2 / dy) - 1, int(d / 2 / dy) + 2):
            x, y = i * dx, j * dy + (dy / 2 if i % 2 else 0)
            h = fn(x, y, q)
            if h is None or h < z0 + .8:
                continue
            hexcol(x, y, r * .985, z0, h, q, cap, 'bas_d' if q.random() < dark else 'bas', 0 if h < 13 else 1, base=-13); n += 1
    return n


def organ_01():  # the great organ: 36 wide, pipes rising to the middle and to the back, 34 high
    def f(x, y, q):
        if abs(x) > 18 or y > 5 or y < -5 + abs(x) * .2:
            return None
        return max(2, (35 - abs(x + 3) * 1.25) * (.5 + .5 * (y + 5) / 10) - (7 if y < -2.4 else 0) + q.uniform(-4, 3.5))
    organ(f, 38, 12, 1.85, 11)


def organ_02():  # a leaning crescent, high on the left
    def f(x, y, q):
        b = 3.6 - (x / 13) ** 2 * 3
        if abs(x) > 14 or y > b + 2.6 or y < b - 5.4:
            return None
        return max(1.5, 29 - (x + 14) * .92 - (b + 2.6 - y) * 1.5 + q.uniform(-2.6, 2.6))
    organ(f, 30, 14, 1.7, 23)


def organ_03():  # a causeway of low steps
    def f(x, y, q):
        k = (x / 14) ** 2 + ((y - 3) / 8) ** 2
        return None if k > 1 or y > 5 else max(.6, 8.6 * (1 - k) + q.uniform(-1.2, 1.2) + (y + 5) * .22)
    organ(f, 30, 16, 1.85, 35, dark=.12)


def organ_04():  # a curtain of columns, one row deep, 46 wide: the plain walls
    q = random.Random(47); r = 2.25
    for i in range(-6, 7):
        x = i * r * 1.72; h = 17 + 6 * math.sin(i * .9 + .6) + q.uniform(-3, 3) - abs(i) * .5
        hexcol(x, (i % 2) * 1.7 + (x / 23) ** 2 * -2.2, r, -3, h, q, 'dust', 'bas_d' if i % 4 == 1 else 'bas', 1 if i % 2 else 0, base=-13)


def roost():
    """a ledge of basalt that grows out of the wall, a great nest on it, 24 wide; origin = the top of the ledge, the back in
    the rock. Its columns are broken off in steps: long ones by the wall, short ones under the front"""
    q = random.Random(41); r = 2.7; dx, dy = r * 1.5, r * 1.732
    for i in range(-5, 6):
        for j in range(-4, 4):
            x, y = i * dx, j * dy + (dy / 2 if i % 2 else 0); k = math.hypot(x / 1.12, y)
            if y > 11.5 or k > 12.4 and not (y > 2 and abs(x) < 15):
                continue
            t = q.uniform(-.5, .3) if k < 9.6 else q.uniform(-7, -1.5) if y < 3 else q.uniform(1, 9.5)
            root = y > -7.6 and k < 10.4; lo = -34 if y > 5 or root else t - max(3.4, (y + 12.4) * 1.45 + q.uniform(-2, 3.4) - abs(x) * .2)
            m = 'bas_d' if q.random() < .3 else 'bas'; n = len(G.get(m, ([],))[0]); hexcol(x, y, r * .985, lo, t, q, 'dust', m, 1 if y > 5 or root else 0)
            if y <= 5 and not root:  # the broken end, seen from below
                V = [G[m][0][n + v] - Vector((0, 0, q.uniform(0, 1.3))) for v in range(6)]; add('bas_d', [G[m][0][n + v].copy() for v in range(6)] + V, [(v, (v + 1) % 6, 6 + (v + 1) % 6, 6 + v)[::-1] for v in range(6)] + [tuple(reversed(range(6, 12)))])
    done = {k: len(v[0]) for k, v in G.items()}
    ringnest(9.0, ((.95, 8, 1.0, .1, 1.1), (1.0, 7, .54, 1.6, 2.6), (1.04, 10, .45, .8, 3.8)), 21)
    ball('char', (0, 0, .2), (8, 8, 1.4), 10, 3)
    for k, (x, y, z_, t) in enumerate(((-2.6, 1.0, 2.9, 12), (2.6, 1.2, 2.6, -14), (.2, -3.0, 2.5, 20))):
        egg((x, y, 1.0), z_, t, k * 80, 0, k == 2, 40 + k)
    for a in (.5, 2.6, 4.0, 5.5):
        c = Vector((math.cos(a), math.sin(a), 0)); tube('bone', [c * 7.6 + Vector((0, 0, 1)), c * 10.6 + Vector((0, 0, 4)), c * 10.8 + Vector((0, 0, 7.2))], [.45, .5, .05], 5)
    for k, v in G.items():  # the nest a little into the ledge, nearer to its front
        for i in range(done.get(k, 0), len(v[0])):
            v[0][i] += Vector((0, -1.6, -.2))


def hang():
    """a cluster of broken columns hanging out of the ceiling, long in the middle, every one well clear of the rock (few and
    thick: thin ones showed as stepped patches on the walls); every column split in three down its length, the thirds
    broken off at their own heights: no broad flat undersides; origin = the lowest ceiling over it, the roots 9 higher"""
    q = random.Random(5); r = 2.15
    for i in range(-4, 5):
        for j in range(-2, 3):
            x, y = i * r * 1.5, j * r * 1.732 + (r * .866 if i % 2 else 0); k = math.hypot((x + 1.5) / 13, y / 6.2)
            if k < 1:
                L = 3.2 + 14.5 * (1 - k) ** 1.1 * q.uniform(.75, 1.2) + q.uniform(-1, 1.4); dark = q.random() < .3; o = q.randint(0, 1)
                cut = [q.uniform(0, .5), q.uniform(1.2, 2.3), q.uniform(2.8, 4.4)]; q.shuffle(cut)
                P = [(x + math.cos(pi / 3 * a) * r * .985, y + math.sin(pi / 3 * a) * r * .985) for a in range(6)]
                for t in range(3):  # a third of the hexagon: a rhombus at the axis, its broken end leans outwards
                    R = [(x, y)] + [P[(o + 2 * t + a) % 6] for a in (0, 1, 2)]; z = -max(1.6, L - cut[t]); lean = q.uniform(.25, .95)
                    V = [(*v, 9) for v in R] + [(*v, z + lean * (0, .6, 1, .4)[a]) for a, v in enumerate(R)]
                    add('bas_d' if dark or q.random() < .15 else 'bas', V, [(a, a + 4, (a + 1) % 4 + 4, (a + 1) % 4) for a in range(4)]); add('bas_d' if q.random() < .5 else 'bas', V[4:], [(3, 2, 1, 0)])


def arch():
    """the mouth of a passage: whole columns at its sides, up into the rock, stumps before them; the way between them free
    (R06: the broken ones over it stuck out of the sloping walls as stepped patches)"""
    q = random.Random(9); r = 1.95; dx, dy = r * 1.5, r * 1.732
    for i in range(-7, 8):
        for j in (-1, 0, 1):
            x, y = i * dx, j * dy + (dy / 2 if i % 2 else 0); a = abs(x)
            if a > 12.8:  # whole, or a stump in front of them
                front = j == -1 or (j == 1 and i % 2 == 0)
                h = 36 if not front else q.uniform(7, 21) - (a < 15) * 3
                hexcol(x, y, r * .985, -3, h, q, m='bas_d' if q.random() < .25 else 'bas', cuts=1, base=-9)


def gate():
    """the way out: the ribs of a dead wyvern bowed over the portal, its spine under the ceiling; free 24 x 20; origin = the portal"""
    V = along([(0, 13, 25.5), (0, 6, 24.4), (0, 0, 23.6), (0, -5, 23.2), (.4, -9, 21.6)], 2.4)
    for i, (p, t, f) in enumerate(V):
        u, w = vertebra(p, t, 1.5 - .3 * f, 2.2, 1.0, wing=.8)
        if i in (3, 5, 7):
            k = {3: 1.12, 5: 1.06, 7: 1.0}[i]
            for e in (-1, 1):
                P = [p + Vector((e * .8, 0, -.2)), Vector((e * 7.4 * k, p.y - .4, p.z - 1.2)), Vector((e * 12.6 * k, p.y - 1, 17.5)), Vector((e * 14.4 * k, p.y - 1.6, 9.5)), Vector((e * 13.4 * k, p.y - 2.2, 2.4)), Vector((e * 12.8 * k, p.y - 2.6, -3.5))]
                P = spline(P, 2); tube('bone' if i != 5 else 'bone_d', P, [(.62 + .42 * math.sin(pi * min(1, .12 + j / (len(P) - 1)))) * (1.1 if j == 0 else 1) for j in range(len(P))], 6)
    q = random.Random(18)  # the feet stand in broken columns and boulders; nothing inside |x| 12
    for e in (-1, 1):
        for x, y, r, h in ((15.8, .4, 1.5, 3.9), (15.2, -2.6, 1.3, 2.3), (17.4, -4.4, 1.5, 3.1), (15.6, -9.4, 1.4, 2.6)):
            hexcol(e * x, y + q.uniform(-.5, .5), r, -1, h + q.uniform(-.4, .5), q, cuts=0, base=-5)
        for x, y, r, h in ((14.2, 1.7, 1.5, 1.9), (13.9, -6.6, 1.4, 1.7), (14.6, -10.6, 1.7, 1.5), (18.4, -1.6, 1.9, 1.9), (17.6, -7.4, 1.6, 1.3)):
            rock('bas', (e * x, y, h * .3), (r, r * 1.2, h), int(x * 10) + e, 10)


def causeway():  # the heads of columns level with the floor, worn flat: the ground at the foot of the walls; 24 x 12
    q = random.Random(31); r = 1.9
    for i in range(-5, 6):
        for j in range(-3, 4):
            x, y = i * r * 1.53, j * r * 1.77 + (r * .885 if i % 2 else 0); k = math.hypot(x / 13.5, y / 6.6)
            if k < 1 and q.random() > k * .45:
                R_ = r * q.uniform(.9, .99); z = q.uniform(.12, .44)
                O = [(math.cos(pi / 3 * n) * R_, math.sin(pi / 3 * n) * R_) for n in range(6)]
                vs = [(x + a, y + b, -2.5) for a, b in O] + [(x + a, y + b, z - .16) for a, b in O] + [(x + a * .86, y + b * .86, z) for a, b in O]
                m = 'ash' if q.random() < .3 else 'bas'
                add('bas_d' if m == 'bas' and q.random() < .3 else 'bas', vs[:12], [(n, (n + 1) % 6, 6 + (n + 1) % 6, 6 + n) for n in range(6)])
                add(m, vs[6:], [(n, (n + 1) % 6, 6 + (n + 1) % 6, 6 + n) for n in range(6)] + [tuple(range(6, 12))])


def spire(x, y, h, r, lean, seed, n=9, buds=0, cracks=2, step=2.8, flute=0, hide=None):
    """a natural mineral chimney: one irregular spire with flutes down its sides, a swollen foot, a ragged mouth; the pale
    mineral runs down from the mouth in tongues of different length. flute: every other edge sinks by this share, the edges break at each ring; hide(normal):
    faces against the rock, left out. -> its surface (BVHTree)"""
    p = random.Random(seed); k = max(4, round(h / step)); W = [p.uniform(-.17, .17) for _ in range(n)]; ph = p.uniform(0, 6); rings = []; cx = cy = 0
    drip = [p.choice((.04, .07, .12, .2, .32)) * p.uniform(.7, 1.2) for _ in range(n)]
    for i in range(k + 1):
        t = i / k; z = -4 if i == 0 else h * (t + (p.uniform(-.25, .25) / k if i < k else 0)); cx += p.uniform(-.07, .07) * r * (i > 0); cy += p.uniform(-.05, .05) * r * (i > 0)
        R_ = r * (.25 + .75 * (1 - t) ** 1.35 + .22 * (1 - t) ** 7) * (1 + .1 * math.sin(i * 1.9 + ph) + p.uniform(-.06, .06)); W = [w * .86 + p.uniform(-.06, .06) for w in W]; E = [w + (p.uniform(.02, .1) if j % 2 else -flute * p.uniform(.55, 1.25)) for j, w in enumerate(W)] if flute else W
        rings.append([Vector((x + cx + lean[0] * t * t + math.cos(2 * pi * j / n + .12 * math.sin(i + ph)) * R_ * (1 + E[j]), y + cy + lean[1] * t * t + math.sin(2 * pi * j / n + .12 * math.sin(i + ph)) * R_ * (1 + E[j]),
                              z + (p.uniform(-.9, 1.3) * min(1, r / 5) if i == k else p.uniform(-.35, .35) * (1.35 if flute else 1) * h / k * (i > 0)))) for j in range(n)])
    V, F = [], []
    for i in range(k):
        for j in range(n):
            e = (j + 1) % n; q = [rings[i][j], rings[i][e], rings[i + 1][e], rings[i + 1][j]]; o = len(V); V += q; F += [(o, o + 1, o + 2), (o, o + 2, o + 3)]
            if not (hide and hide((q[1] - q[0]).cross(q[3] - q[0]).normalized())):
                add('lip' if (i + .5) / k > 1 - drip[j] else 'bas_m', q, [(0, 1, 2), (0, 2, 3)])
    T = rings[-1]; c = sum(T, Vector()) / n; I = [v.lerp(c, .3) - Vector((0, 0, .15)) for v in T]  # a thick lip round the dark mouth
    add('lip', T + I, [(j, (j + 1) % n, n + (j + 1) % n, n + j) for j in range(n)]); add('crack', I + [c - Vector((0, 0, r * .4))], [(j, (j + 1) % n, n) for j in range(n)])
    tree = BVHTree.FromPolygons(V, F)
    for c_ in range(cracks):  # narrow cracks that wander down between the flutes, thin out at both ends
        a = 2 * pi * (c_ + p.uniform(.1, .8)) / cracks + pi; z0, z1 = h * p.uniform(.02, .3), h * p.uniform(.5, .85); m = 6
        strip('crack', tree, (x, y), [(a + p.uniform(-.16, .16) + .25 * (z0 + (z1 - z0) * i / m) / h, z0 + (z1 - z0) * i / m, r * .055 * math.sin(pi * (i + .15) / (m + .3)) + .02) for i in range(m + 1)], .06)
    for _ in range(buds):  # small side mouths grown out of the flank
        a, z = -pi / 2 + p.uniform(-1.5, 1.5), h * p.uniform(.25, .62); hit = onto(tree, (x, y), a, z)
        if hit:
            o = hit[0] - Vector((math.cos(a), math.sin(a), 0)) * r * .1; d = Vector((math.cos(a) * .75, math.sin(a) * .75, 1)).normalized(); u = d.orthogonal().normalized(); w = d.cross(u); g = r * p.uniform(.2, .28)
            Q = [[o + d * L * g + (u * math.cos(2 * pi * j / 5) + w * math.sin(2 * pi * j / 5)) * g * f * p.uniform(.85, 1.15) for j in range(5)] for L, f in ((-.8, 1.5), (1.1, .95), (2.7, .6))]
            for i in (0, 1):
                add('lip' if i else 'bas_m', Q[i] + Q[i + 1], [(j, (j + 1) % 5, 5 + (j + 1) % 5, 5 + j) for j in range(5)])
            add('crack', Q[2], [tuple(range(5))])
    return tree


def onto(tree, c, a, z):
    """the point of a spire's surface at the angle a and height z round its foot c"""
    d = Vector((math.cos(a), math.sin(a), 0)); h = tree.ray_cast(Vector((c[0], c[1], z)) + d * 40, -d); return (h[0], h[1]) if h[0] else None


def strip(m, tree, c, path, off):
    """a ribbon on a spire: path = [(angle, z, half width)]"""
    P = [(q[0] + Vector((math.cos(a), math.sin(a), .1)) * off, Vector((-math.sin(a), math.cos(a), 0)) * w) for a, z, w in path if (q := onto(tree, c, a, z))]
    add(m, [v for p_, w in P for v in (p_ - w, p_ + w)], [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(P) - 1)])


def chimney(v):
    """fumaroles. 2 = the great one, 42 high: a thin run of lava comes out of its flank and winds down into the pool at its
    foot (the game's own: centre (1.1, -11.5), 5.3 x 6.1), clinker along the run and round the pool. The steam is an emitter"""
    if v == 1:
        for k, (x, y, h, r, l, b) in enumerate(((0, 1, 25, 5.2, (1.6, 0), 2), (-6.4, -.6, 19, 3.6, (-1.4, 0), 1), (6.2, 0, 14.5, 3.3, (1.6, 0), 0), (2.6, -4.8, 6, 2.2, (0, 0), 0))):
            spire(x, y, h, r, l, 60 + k, 13 if h > 15 else 10 if h > 10 else 7, b, 3 if h > 20 else 2, 2.7 if h > 20 else 2.8, .24 if h > 10 else 0)
        return
    for k, (x, y, h, r, l, b) in enumerate(((0, 4, 42, 8.6, (1.8, 0), 3), (-11.4, 3, 27, 5.2, (-1.6, 0), 2), (11.2, 2.4, 20.5, 4.8, (1.6, 0), 1), (-14.6, -3, 9, 2.9, (0, 0), 0), (13.4, -4.2, 7, 2.6, (0, 0), 0))):
        t = spire(x, y, h, r, l, 20 + k, 12 if not k else 9 if h > 9 else 7, b, 3 if h > 9 else 1, hide={0: lambda v: v.y > .3 and v.x > -.3, 2: lambda v: v.y > .3, 4: lambda v: v.y > .3}.get(k)); great = t if not k else great
    q = random.Random(4); run = []; AX = (.34, .3, .19, .13, .15, .02, -.1, -.13, -.04, -.06, .05, .08); WI = (.7, 1.1, .85, 1.2, .95, 1.4, 1.1, 1.05, 1.55, 1.3, 1.8, 2.2)
    for i in range(12):  # out of a dark mouth in the flank, down the front in steps: as wide at the top as below, not a flame
        run.append((-pi / 2 + AX[i], 17.5 * (1 - i / 11) + .1, WI[i]))
    strip('ember', great, (0, 4), [(a, z, w) for a, z, w in run], .12)
    for lo, hi in ((1, 3), (4, 7), (8, 11)):  # bright only where the skin is torn
        strip('egg', great, (0, 4), [(a + (.02 if i % 2 else -.03), z + (.5 if i == lo else -.5 if i == hi else 0), w * (.2 if i in (lo, hi) else .64)) for i, (a, z, w) in enumerate(run) if lo <= i <= hi], .24)
    for i, (a, z, w) in enumerate(run):  # its banks: clinker, uneven, closer on one side; plates that bridge it
        for e in (-1, 1):
            hit = onto(great, (0, 4), a + e * (w * .9 + .5) / 6.5, z)
            if hit and (i + e) % 4:
                s_ = q.uniform(.5, .85) + i * .035; rock('crack' if q.random() < .6 else 'bas_m', hit[0] + Vector((0, .1, 0)), (s_, s_ * .8, s_ * q.uniform(.9, 1.6)), i * 3 + e, 7)
        if i in (0, 3, 7):
            hit = onto(great, (0, 4), a, z + (.5 if i == 0 else .3)); rock('crack', hit[0], (w * 1.25, .5, .75 if i == 0 else .4), i, 7)
    PX, PY = 1.1, -11.5
    ring_ = lambda k_, z, n=13, j_=.12: [Vector((PX + math.cos(2 * pi * i / n) * 5.5 * k_ * q.uniform(1 - j_, 1 + j_), PY + math.sin(2 * pi * i / n) * 6.2 * k_ * q.uniform(1 - j_, 1 + j_), z)) for i in range(n)]
    add('ember', ring_(1.04, .15, j_=.03), [tuple(range(13))])  # a skin of dull red over the pool, bright where it is torn
    M_ = [(.8, -7.6, 1.5, 2.6, .1), (-.6, -11.2, 2.0, 1.5, .5), (2.9, -12.6, 1.7, 1.2, -.4), (.3, -15.2, 2.3, .8, .2)]
    for x, y, a, b_, t in M_:
        add('egg', [Vector((x + math.cos(g + t) * a * (f := q.uniform(.6, 1.15)), y + math.sin(g + t) * b_ * f, .27)) for g in [2 * pi * i / 8 for i in range(8)]], [tuple(range(8))])
    for i in range(9):  # the rim: broken plates of crust over its round edge, low, some fallen in
        a = 2 * pi * i / 9 + q.uniform(-.12, .12); k_ = q.uniform(.9, 1.08); s_ = q.uniform(1.2, 2.2)
        if abs(a - pi / 2) > .5:
            rock('crack' if i % 3 else 'bas_m', (PX + math.cos(a) * 5.7 * k_, PY + math.sin(a) * 6.4 * k_, .55), (s_, s_ * q.uniform(.7, 1), q.uniform(.45, .8)), 90 + i, 7)
    for x, y, s_ in ((-1.6, -9.0, .8), (3.3, -9.8, .9), (1.2, -13.6, .7)):
        rock('crack', (x, y, .2), (s_, s_ * .7, .3), int(y * 9), 7)


def seam():
    """a buttress of basalt that the heat splits: whole columns grown out of the wall, 30 wide, 27 high; narrow jagged cracks with
    embers run up some of them, on the faces seen from the middle and from the door. Heads in the rock's own colour"""
    q = random.Random(71); r = 2.3; dx, dy = r * 1.5, r * 1.732
    hot = {(-3, -1): ((-150, 5), (-90, 7)), (0, -1): ((-90, 12), (-150, 6)), (3, -1): ((-150, 9), (-90, 6)), (-1, -1): ((-150, 8),)}
    for i in range(-4, 5):
        for j in range(-2, 3):
            x, y = i * dx, j * dy + (dy / 2 if i % 2 else 0); k = math.hypot(x / 15.5, (y - 6) / 11.5)
            if k > 1 or y > (7 if abs(x) < 9 else 4.5):
                continue
            h = 27 * (1 - k ** 2.2 * .72) - abs(x) * .25 + q.uniform(-3, 2.5); H = hot.get((i, j), ()); m = 'bas_d' if H or q.random() < .2 else 'bas'
            h = max([h] + [z + 2 for _, z in H]); hexcol(x, y, r * .985, -3, h, q, m, m, 1 if h > 14 and not H else 0, base=-13)
            for deg, top_ in H:
                a = math.radians(deg); d, e = Vector((math.cos(a), math.sin(a), 0)), Vector((-math.sin(a), math.cos(a), 0)); n = max(4, int(top_ / 2)); P = []; u = q.uniform(-.4, .4)
                for c in range(n + 1):
                    u = max(-.65, min(.65, u + q.choice((-1, 1)) * q.uniform(.15, .55))); P.append((Vector((x, y, -1 + (top_ + 1) * c / n + q.uniform(-.4, .4))) + e * u, (.42 * (1 - c / n) ** .7 + .05) * q.uniform(.75, 1.2)))
                for part, w, off, last in (('ember', 1, .915, n), ('egg_m', .4, .945, max(2, int(n * .5)))):  # clear of the slips of hexcol
                    V = [v + d * r * off + e * w_ * w * s_ * (.1 if c == last else 1) for c, (v, w_) in enumerate(P[:last + 1]) for s_ in (-1, 1)]; add(part, V, [(2 * c, 2 * c + 1, 2 * c + 3, 2 * c + 2) for c in range(last)])
                c = q.randint(1, n - 2); v, w_ = P[c]; g = q.choice((-1, 1)); add('ember', [t + d * r * .91 for t in (v, v + Vector((0, 0, .8)), v + e * g * (1.0 - u * g * .3) + Vector((0, 0, 1.7)))], [(0, 1, 2) if g < 0 else (0, 2, 1)])
    # broken rock at its right foot: the game's streak of silver ore (CaveDress `OreVeins`, by the node at (14, -12.8)) sits in it
    hull('bas_d', [(16.6 + a, -8.6 + b, c) for a, b, c in ((-2.0, -1.7, -2), (.6, -2.6, -2), (3.4, -1.6, -2), (3.4, 2, -2), (-2.4, 2, -2), (-2.0, -1.5, 2.2), (.4, -2.4, 1.9), (2.6, -1.5, 1.6), (-2.9, -.8, 6.4), (-1.2, -.7, 7.1), (1.6, 0, 4.6), (2.4, 2, 3.8), (-2, 2, 6.6))])
    hull('bas', [(20.3 + a, -8.2 + b, c) for a, b, c in ((-1.8, -1.4, -2), (1.5, -1.6, -2), (2, 1.2, -2), (-1.6, 1.6, -2), (-1.5, -1, 1.8), (1.1, -1.2, 1.2), (1.4, 1, 1.9), (-1, 1.2, 2.7))])


def hang_02():
    """columns that grow down out of the vault (the Chimneys): one block of thick whole columns, longest in the middle, the outer
    ones in the rock; every end broken off on the slant in the column's own colour; origin = the lowest ceiling, roots 9 higher"""
    q = random.Random(15); r = 2.5
    for i in range(-3, 4):
        for j in range(-1, 2):
            x, y = i * r * 1.5, j * r * 1.732 + (r * .866 if i % 2 else 0); k = math.hypot((x + 1) / 13, (y - .8) / 7.2)
            if k < 1:
                z = -(8.6 * (1 - k ** 1.7) + q.uniform(-.7, .9)); m = 'bas_d' if q.random() < .2 else 'bas'; g = q.uniform(0, 6.3); O = [(math.cos(pi / 3 * a), math.sin(pi / 3 * a)) for a in range(6)]
                V = [(x + a * r * .985, y + b * r * .985, 9) for a, b in O] + [(x + a * r * .985, y + b * r * .985, z + 1.3 * math.cos(pi / 3 * n - g)) for n, (a, b) in enumerate(O)] \
                    + [(x + a * r * .8 - math.cos(g) * .3, y + b * r * .8 - math.sin(g) * .3, z - .5 + 1.2 * math.cos(pi / 3 * n - g)) for n, (a, b) in enumerate(O)]
                add(m, V, [(6 * c + n, 6 * c + 6 + n, 6 * c + 6 + (n + 1) % 6, 6 * c + (n + 1) % 6) for c in (0, 1) for n in range(6)] + [tuple(reversed(range(12, 18)))])


# ------------------------------------------------------------------------------------------------------------ bones
def along(P, step):
    """points every `step` studs along the smooth line through P -> [(point, tangent, 0..1)]"""
    W = spline(P, 10); D = [0]
    for a, b in zip(W, W[1:]):
        D.append(D[-1] + (b - a).length)
    n = max(2, int(D[-1] / step)); out = []; k = 0
    for i in range(n + 1):
        s = D[-1] * i / n
        while k < len(D) - 2 and D[k + 1] < s:
            k += 1
        t = (s - D[k]) / max(1e-6, D[k + 1] - D[k]); out.append([W[k].lerp(W[k + 1], t), None, i / n])
    for i, o in enumerate(out):
        o[1] = (out[min(i + 1, n)][0] - out[max(i - 1, 0)][0]).normalized()
    return out


def vertebra(p, t, s, L, spike=1.0, up=Vector((0, 0, 1)), wing=1.0, back=.85, m='bone'):
    """a waisted drum, the blade on its back leaning to the tail, two side stubs"""
    u = (up - t * up.dot(t)).normalized(); w = t.cross(u)
    vs = [p + t * (e * L * .46) + (u * math.cos(pi / 3 * j) + w * math.sin(pi / 3 * j)) * s * k for e, k in ((-1, .74), (0, .56), (1, .74)) for j in range(6)]
    add(m, vs, [(i * 6 + j, i * 6 + (j + 1) % 6, i * 6 + 6 + (j + 1) % 6, i * 6 + 6 + j) for i in range(2) for j in range(6)] + [tuple(reversed(range(6))), tuple(range(12, 18))], True)
    if spike:
        a = p + u * s * .3; b = p + u * s * (.7 + spike) - t * L * back; h = w * s * .17
        add(m, [a - t * L * .34 - h, a + t * L * .34 - h, a + t * L * .34 + h, a - t * L * .34 + h, b - t * L * .26, b + t * L * .16],
            [(0, 1, 5, 4), (2, 3, 4, 5), (1, 2, 5), (3, 0, 4)])
    if wing:
        for e in (-1, 1):
            a = p + w * e * s * .4; b = p + w * e * s * (1 + .5 * wing) + u * s * .15; add(m, [a + t * L * .22 + u * s * .2, a - t * L * .22 + u * s * .2, a - u * s * .22, b], [(0, 1, 3), (1, 2, 3), (2, 0, 3), (0, 2, 1)])
    return u, w


def longbone(a, b, r, bend=None, m='bone', n=6, k=1.6):
    """a limb bone: a slim shaft with swollen heads"""
    a, b = Vector(a), Vector(b); c = (a + b) / 2 + Vector(bend or (0, 0, 0)); d = (b - a)
    P = [a - d * .015, a + d * .05, a + (c - a) * .36, c, b + (c - b) * .36, b - d * .05, b + d * .015]
    tube(m, P, [r * .8 * k * .7, r * k, r * .92, r * .8, r * .9, r * k * .92, r * k * .6], n)


def loft(S, n=10):
    """sections [(y, half width, bottom, top, squareness, x)] -> vertices, faces of a closed body along Y"""
    V, F = [], []
    for y, w, lo, hi, e, *x in S:
        for j in range(n):
            a = 2 * pi * (j + .5) / n; c, s = math.cos(a), math.sin(a); f = lambda v: math.copysign(abs(v) ** e, v)
            V.append(((x[0] if x else 0) + f(c) * w, y, (lo + hi) / 2 + f(s) * (hi - lo) / 2))
    for i in range(len(S) - 1):
        F += [(i * n + j, (i + 1) * n + j, (i + 1) * n + (j + 1) % n, i * n + (j + 1) % n) for j in range(n)]
    return V, F + [tuple(range(n)), tuple(reversed(range((len(S) - 1) * n, len(S) * n)))]


def carve(m, inner, body, cuts, M=None):
    """the mesh `body` with ellipsoids (centre, radii, turn) cut out; the walls of the hollows in the colour `inner`"""
    def obj(V, F):
        b = bmesh.new(); vs = [b.verts.new(v) for v in V]
        for f in F:
            b.faces.new([vs[i] for i in f])
        bmesh.ops.triangulate(b, faces=[f for f in b.faces if len(f.verts) > 4]); bmesh.ops.recalc_face_normals(b, faces=b.faces); me = bpy.data.meshes.new('t'); b.to_mesh(me); b.free()
        o = bpy.data.objects.new('t', me); bpy.context.scene.collection.objects.link(o); return o
    o = obj(*body); L = []; I = []
    for c, r, t in cuts:
        T = at(*c, *t); V = []; ks = 11
        for b in (.45, 1.1, pi - 1.1, pi - .45):
            V += [T @ Vector((math.cos(a) * math.sin(b) * r[0], math.sin(a) * math.sin(b) * r[1], math.cos(b) * r[2])) for a in [2 * pi * k / ks for k in range(ks)]]
        F = [(i * ks + j, i * ks + (j + 1) % ks, (i + 1) * ks + (j + 1) % ks, (i + 1) * ks + j) for i in range(3) for j in range(ks)] + [tuple(range(ks)), tuple(range(3 * ks, 4 * ks))]
        q = obj(V, F); d = o.modifiers.new('b', 'BOOLEAN'); d.operation = 'DIFFERENCE'; d.solver = 'EXACT'; d.object = q; L.append(q); I.append((T.inverted(), r))
    bpy.context.view_layer.update(); me = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    V = [v.co.copy() for v in me.vertices]
    ins = lambda p: any(sum(((T @ p)[i] / r[i]) ** 2 for i in range(3)) < 1.03 for T, r in I)
    A, B = [], []
    for f in me.polygons:
        (B if ins(f.center) and all(ins(V[i]) for i in f.vertices) else A).append(tuple(f.vertices))
    for t, F in ((m, A), (inner, B)):
        use = sorted({i for f in F for i in f}); n = {v: i for i, v in enumerate(use)}; add(t, [V[i] for i in use], [tuple(n[i] for i in f) for f in F], False, M)
    for q in [o] + L:
        bpy.data.objects.remove(q)


def tooth(p, d, L, r, M=None, m='bone'):
    p, d = Vector(p), Vector(d).normalized(); c = Vector((0, 1, 0))
    tube(m, [p - d * L * .15, p + d * L * .5 + c * L * .05, p + d * L + c * L * .22], [r, r * .66, .02], 5, False, M, caps=False)


def dragonskull(M, gape=16, horn=1.0):
    """an old dragon's skull, 17 long, looks to -Y; origin = under the joint of the jaw"""
    S = [(5.4, 2.2, 2.8, 6.0, .8), (3.4, 3.3, 1.8, 7.2, .72), (.8, 3.7, 1.5, 7.6, .7), (-1.8, 3.2, 1.7, 7.0, .7), (-4.2, 2.3, 1.9, 5.5, .72), (-7.6, 1.8, 2.0, 4.5, .75), (-11.4, 1.6, 1.9, 4.2, .75), (-14.6, 1.75, 1.7, 4.5, .75), (-16.4, 1.35, 1.7, 3.9, .85), (-17.2, .7, 1.9, 3.0, .9)]
    cuts = [((s * 3.4, -1.2, 4.7), (1.8, 1.75, 1.45), (0, 0, s * 8)) for s in (-1, 1)] + [((s * 4.0, 2.6, 4.2), (1.6, 1.3, 1.6), (0, 0, 0)) for s in (-1, 1)] \
        + [((s * 2.0, -6.6, 3.5), (.95, 2.0, .7), (0, 0, s * 8)) for s in (-1, 1)] + [((s * 1.4, -15.2, 4.0), (.55, .95, .6), (0, 0, s * 25)) for s in (-1, 1)]
    carve('bone', 'hole', loft(S), cuts, M)
    for s in (-1, 1):
        # the ring of the eye: an even arch, its two ends low (no frown); the ridge along the snout; the cheek bone
        tube('bone', [(s * 2.6, -3.7, 4.3), (s * 3.0, -2.7, 5.9), (s * 3.45, -1.0, 6.5), (s * 3.75, .7, 5.9), (s * 3.95, 1.3, 4.4)], [.3, .5, .56, .5, .3], 6, M=M)
        tube('bone', [(s * .8, -13.6, 4.15), (s * .95, -8.4, 4.55), (s * 1.0, -4.4, 5.6), (s * 1.3, -.4, 7.0)], [.2, .4, .5, .3], 5, M=M)
        tube('bone', [(s * 2.0, -5.6, 2.4), (s * 3.4, -1.8, 2.7), (s * 4.2, 1.6, 2.4), (s * 3.6, 4.8, 2.7)], [.45, .72, .8, .6], 6, M=M)
        # horns: a great one swept back and up, two small under it
        tube('bone_d', spline([(s * 2.5, 3.4, 6.5), (s * 4.2, 7.6, 8.6), (s * 5.6, 12.6, 9.4 + horn), (s * 5.4, 17.4, 13 + horn * 2)], 3), [1.25, 1.2, 1.15, 1.05, .95, .85, .7, .52, .34, .04], 7, M=M)
        tube('bone_d', [(s * 3.7, 3.4, 4.8), (s * 5.6, 5.8, 5.0), (s * 6.7, 8.8, 6.0)], [.75, .55, .04], 6, M=M)
        tube('bone_d', [(s * 4.2, 2.6, 3.0), (s * 5.8, 4.4, 2.5), (s * 6.8, 6.6, 2.7)], [.6, .42, .04], 5, M=M)
        for y, L, r, x in ((-16.2, 1.5, .3, .9), (-14.9, 2.8, .46, 1.45), (-12.9, 1.2, .3, 1.5), (-11.4, 1.7, .34, 1.45), (-9.8, 1.0, .28, 1.5), (-8.2, 1.4, .32, 1.6), (-6.4, .9, .27, 1.8)):
            tooth((s * x, y, 2.15), (s * .1, .25, -1), L, r, M)
    # the lower jaw, open
    J = (M or Matrix()) @ at(0, 3.2, 1.7, rx=gape)
    for s in (-1, 1):
        tube('bone', [(s * 3.7, 0, .6), (s * 3.5, -1.6, -.9), (s * 2.7, -5.4, -1.2), (s * 1.8, -12, -.8), (s * 1.0, -18, -.5), (0, -19.2, -.2)], [.75, 1.1, .95, .75, .75, .8], 6, M=J)
        tube('bone', [(s * 3.7, .4, -.6), (s * 3.9, .2, 2.2)], [.9, .5], 5, M=J)
        for y, L, r, x in ((-18.2, 2.3, .4, .9), (-16, 1.1, .27, 1.3), (-14, 1.5, .32, 1.55), (-11.8, .9, .26, 1.8), (-9.6, 1.2, .28, 2.1)):
            tooth((s * x, y, -.5), (s * .1, 0, 1), L, r, J)


def ribpair(p, t, u, w, R, H, r, ground, seed, sides=(-1, 1), open_=1.0, m='bone', broken=0, curl=.62, n=7, deep=1.6):
    """two ribs from the vertebra at p, bowed outwards, their ends under the ground; curl: how far they come back in"""
    q = random.Random(seed)
    for e in sides:
        W = Vector((w.x, w.y, 0)).normalized() * e; tb = Vector((t.x, t.y, 0)).normalized()
        P = []; lo = ground - deep
        for i in range(n + 1):
            a = i / n; h = p.z + math.sin(a * pi) * .5 - (p.z - lo) * (a ** 1.5); o = math.sin(min(1, a * (1.28 if curl < .7 else 1.1)) * pi * curl) * R * open_
            P.append(Vector((p.x, p.y, 0)) + W * o - tb * a * a * H + Vector((0, 0, h)) + tb * q.uniform(-.15, .15))
        k = n + 1 - (q.randint(2, 3) if q.random() < broken else 0)
        F = (1.25, 1.1, 1, .95, .95, .88, .75, .5); rad = [r * F[min(7, round(i * 7 / n))] for i in range(n + 1)][:k]
        tube(m, P[:k], rad, 5, True, caps=k <= n)


DG = 3.0  # height of the floor round the ring over the model's origin (the ring itself is lower)
# from the tip of the tail (on the sand before the nest) round the left of the lava, up over the back wall to the shoulders
SPINE = [(0, -22.4, -.3), (-8.6, -19.9, -.25), (-16.2, -15.2, .25), (-22.6, -9, 1.4), (-26.4, .5, 3.4), (-26.6, 10.5, 9), (-23, 19, 15.5), (-14, 25.2, 21), (-1, 27, 24.2), (13, 24.5, 24), (25, 17, 22), (30.5, 8, 22)]


def dragon_body():
    """the pre-dragon curled round the nest: the tail on the sand before it, the vault of the ribs behind, the shoulders on
    the right"""
    V = along(SPINE, 2.75); n = len(V); near = lambda x, y: min(range(n), key=lambda i: math.hypot(V[i][0].x - x, V[i][0].y - y))
    hip, sho = near(-24.5, 16.5), near(24, 18)
    for i, (p, t, f) in enumerate(V):
        s = .5 + 2.15 * min(1, i / 15) ** .9 - max(0, i - sho + 1) * .06; g = (i - hip) / (sho - hip)  # 0 at the hips, 1 at the shoulders
        u, w = vertebra(p, t, s, 2.5, .28 + .3 * i / hip if i < hip * .55 else .75 + .7 * math.sin(max(0, min(1, g * .8 + .2)) * pi) + .12 * (i % 3), wing=.9 if i > 5 else .4)
        if .1 < g < 1 and (i - hip) % 2 == 0:
            b = math.sin(min(1, g * .92 + .08) * pi); ribpair(p - u * s * .3, t, u, w, 6.4 + 5.4 * b, 2.8, .9, ground(p.x, p.y), i, curl=.86, n=9)
    p, t, _ = V[0]; hull('bone_d', [p + Vector(v) for v in ((0, 0, -.6), (3.4, .1, 0), (2.0, 1.6, .3), (2.6, -1.3, .3), (5.4, -.7, .1), (0, 0, .5))])  # the blade on the tail
    q = random.Random(6)  # broken ribs on the sand
    for x, y, a, L in ((-28.5, -9.5, 65, 4.2), (24.5, 8.5, 100, 3.6), (-30.5, 4.5, 112, 4.8)):
        c, s_ = math.cos(math.radians(a)), math.sin(math.radians(a)); P = [Vector((x + c * L * k - s_ * 1.5 * (1 - k * k), y + s_ * L * k + c * 1.5 * (1 - k * k), 0)) for k in (-1, -.5, 0, .5, 1)]
        tube('bone', [v + Vector((0, 0, ground(v.x, v.y) + h)) for v, h in zip(P, (.35, .7, .8, .5, -.7))], [.85, .88, .8, .68, .45], 6)
    p = V[hip][0]  # the hips and the hind legs, folded on the left
    for e, a in ((-1, (-7.5, 3, -2)), (1, (4, -4.0, -2))):
        h = p + Vector((e * 1.6, 0, -1)); k = h + Vector(a) + Vector((0, 0, -3)); hull('bone', [h + Vector(v) for v in ((-2, -1, 1.6), (2, 1, 1.8), (1.6, -1.8, -1.6), (-1.8, 1.8, -1.4), (0, 0, 2.6))])
        f = k + Vector((e * -1.5, 5 * -e, -5)); f.z = ground(f.x, f.y) + .5; longbone(h, k, 1.0, (0, 0, .6)); longbone(k, f, .75)
        for j in (-1, 0, 1):
            tube('bone', [f, f + Vector((j * 1.4 - e, -2, .3)), f + Vector((j * 2 - e, -4, -.7))], [.55, .45, .04], 5)
    p = V[sho][0]  # the shoulder blades and the front leg on the right: it holds the ring's edge
    for e in (-1, 1):
        d = Vector((e * 3.4, e * -1.5, 0)); hull('bone', [p + d + Vector(v) for v in ((0, 2.6, 1.6), (0, -1.4, 2.2), (e * .9, -2.4, -3), (e * .5, 1.2, -4.2), (e * -.4, 0, 0))])
    h = p + Vector((-3.6, -.6, -3.4)); k = Vector((h.x - 1.2, h.y + 3.4, 9.5)); f = Vector((h.x - 1.6, h.y - 5.0, 0)); f.z = ground(f.x, f.y) + .7; longbone(h, k, 1.05); longbone(k, f, .8, (0, .8, 0))
    for j in range(4):
        a = -2.3 + j * .5; tube('bone', [f, f + Vector((math.cos(a) * 1.9, math.sin(a) * 1.9, .4)), f + Vector((math.cos(a) * 4.0, math.sin(a) * 4.0, -1.0))], [.6, .5, .04], 5)


HEAD = (29, -6.4, 10.4)


def dragon_head():
    """the neck comes down from the shoulders, the skull lies on a stump of basalt right of the nest and looks at the way in"""
    q = random.Random(3)
    for i in range(-3, 4):
        for j in range(-3, 4):
            x, y = i * 2.55, j * 2.95 + (1.47 if i % 2 else 0); k = math.hypot(x, y * .9)
            if k < 7.6:
                hexcol(28 + x, -5.4 + y, 1.68, -3, (10.6 if k < 4.6 else q.uniform(4, 9.6)) + q.uniform(-.5, .3), q)
    # the neck: big vertebrae in one arch, the last ones go straight into the back of the skull
    M = at(*HEAD, rz=-52, rx=3, s=1.22); occ = lambda y, z: M @ Vector((0, y, z))
    V = along([(30.5, 8, 22), (34, 6.4, 24.6), (38.4, 4.8, 25), (41.2, 3.4, 21.8), occ(10.4, 5.4), occ(7.4, 4.9), occ(5.6, 4.6)], 2.5); n = len(V) - 1
    for i, (p, t, f) in enumerate(V[1:], 1):
        vertebra(p, t, 2.3 if i < n else 2.0, 2.45, .95 if i < n - 1 else .45, wing=.8)
    ball('bone', occ(5.6, 4.6), (2.2, 2.2, 2.0), 8, 4, rz=-52)
    dragonskull(at(*HEAD, rz=-52, rx=3, s=1.22), gape=13)


def wing(P, web, M=None, seed=0):
    """an arm of a wing: shoulder, elbow, wrist, tips of the fingers; `web` = pairs of fingers with a rest of the skin"""
    q = random.Random(seed); sh, el, wr = (Vector(P[k]) for k in ('s', 'e', 'w')); tips = [Vector(p) for p in P['t']]
    longbone(sh, el, 1.15, P.get('b', (0, 0, 1))); longbone(el, wr, .9, (0, 0, .8 * P.get('arch', 1))); ball('bone', wr, 1.25, 7, 4)
    F = []
    for k, tp in enumerate(tips):
        d = tp - wr; K = P.get('arch', 1); mid = wr + d * .5 + Vector((0, 0, (3.4 - k * .5) * K)); F.append(spline([wr, wr + d * .25 + Vector((0, 0, (2.4 - k * .3) * K)), mid, tp], 3)); n = len(F[-1])
        tube('bone', F[-1], [(.62 - .46 * i / (n - 1)) * (1.45 if i % 3 == 0 and i else 1) for i in range(n)], 5)
    tube('bone_d', [wr, wr + Vector((1.6, -1.6, 2.4)), wr + Vector((1.2, -3.4, 3.4))], [.55, .4, .04], 5)
    F.append(spline([wr, (wr + el) / 2 + Vector((0, 0, -2)), el], 4) if len(P['t']) < 9 else F[-1])
    for a, b, lo, hi in web:  # the skin: hangs between two fingers, its edge torn
        A, B = F[a], F[b]; nu, nv = 5, 6; edge = [q.uniform(.72, 1) if i in (0, nu) else q.uniform(.45, .95) for i in range(nu + 1)]
        def S(u, v):
            i = int(round(u * nu)); g = lo + (hi - lo) * v * edge[i]; x = lambda L: L[0].lerp(L[0], 0) if g <= 0 else L[min(len(L) - 2, int(g * (len(L) - 1)))].lerp(L[min(len(L) - 1, int(g * (len(L) - 1)) + 1)], g * (len(L) - 1) % 1)
            p = x(A).lerp(x(B), u); return p + Vector((0, 0, -1)) * math.sin(u * pi) * (1.2 + 2 * v) * P.get('sag', 1) + Vector((0, .35, 0))
        sheet('hide_l', S, nu, nv, off=.12)


def dragon_wing_01():  # the far wing: stands on the back wall, its fingers fan out over the nest
    wing({'s': (22, 18, 22), 'e': (20, 21, 32), 'w': (7, 18, 40), 't': [(-33, 12, 37), (-34, 14, 25), (-24, 24, 19), (-8, 27, 21)]}, [(0, 1, .06, .9), (1, 2, .05, .75), (2, 3, .05, .95)], seed=4)


def dragon_wing_02():  # the near wing: fallen, the arm leans on the shoulder, the fingers lie spread on the ground on the right
    g = lambda x, y, z: (x, y, ground(x, y) + z)
    wing({'s': (30.5, 11, 19), 'e': g(38.5, 15, 1.2), 'w': g(41.5, 1.5, 1.6), 't': [g(42, -25, -.5), g(36, -28, -.5), g(30, -24.5, -.5)], 'b': (.6, .8, 1.0), 'arch': .42, 'sag': .1}, [(0, 1, .08, .8), (1, 2, .1, .66)], seed=8)


# ----------------------------------------------------------------------------------------------------- eggs and nests
def egg(c, s, tilt=0, rz=0, glow=0, broken=False, seed=0):
    """an egg; glow: of dark rock, with embers in its cracks, else pale; the empty one is a broken bowl; s = half height"""
    M = at(*c, rz=rz, rx=tilt, s=s); q = random.Random(seed); lit = glow > 0
    def f(a, b, k=1.0):  # turn, height -pi/2 .. pi/2
        z = math.sin(b); r = math.cos(b) * .76 * (1 - .17 * z) * k; return (math.cos(a) * r, math.sin(a) * r, 1 + z * (1.1 if z > 0 else .95) * k)
    if not lit:
        n = 9; B = [-1.45, -.8, -.25, .25] + ([] if broken else [.8, 1.25, 1.5]); vs = [f(2 * pi * j / n, b + (q.uniform(-.2, .3) if broken and i == 3 else 0)) for i, b in enumerate(B) for j in range(n)]
        F = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(len(B) - 1) for j in range(n)]
        add('pale', vs, F, not broken, M)
        if broken:
            add('pale_d', [(v[0] * .95, v[1] * .95, v[2]) for v in vs], [g[::-1] for g in F], False, M)
        return
    # plates of dark rock (the cells of a jittered ball) with embers between them: wide gaps low, closed at the top
    b = bmesh.new(); bmesh.ops.create_icosphere(b, subdivisions=2, radius=1)
    for v in b.verts:
        v.co = (v.co + Vector((q.uniform(-.2, .2), q.uniform(-.2, .2), q.uniform(-.2, .2)))).normalized()
    b.verts.ensure_lookup_table(); g = lambda c, k: f(math.atan2(c.y, c.x), math.asin(max(-1, min(1, c.normalized().z))), k)
    for lo, hi, m in ((-1.2, -.42, 'eggshell_d'), (-.42, .2, 'egg'), (.2, .75, 'egg_m'), (.75, 1.5, 'eggshell_d')):
        lathe(m, [(math.hypot(*f(0, lo + (hi - lo) * i / 2, .95)[:2]), f(0, lo + (hi - lo) * i / 2, .95)[2]) for i in range(3)], 9, M)
    for v in b.verts:
        if v.co.z < -.5:
            continue
        C_ = [fc.calc_center_median().normalized() for fc in v.link_faces]; u = v.co.orthogonal().normalized(); w = v.co.cross(u); C_.sort(key=lambda c: math.atan2(c.dot(w), c.dot(u))); n = len(C_)
        gap = max(.015, .17 - .12 * (v.co.z + .4)) * q.uniform(.35, 1.5); k = q.uniform(1.03, 1.1); O = [c.lerp(v.co, gap * q.uniform(.6, 1.4)) for c in C_]
        vs = [g(c, .93) for c in O] + [g(c.lerp(v.co, .16), k + .02) for c in O]
        add('eggshell' if q.random() < .68 else 'eggshell_d', vs, [(i + j * n, (i + 1) % n + j * n, (i + 1) % n + (j + 1) * n, i + (j + 1) * n) for j in range(1) for i in range(n)] + [tuple(range(n, 2 * n))], False, M)
    b.free()


def ringnest(R, rows, seed, H=3.2, logs='char', n=5, wide=1.0):
    """trunks and boughs laid round and round, ends sticking out"""
    q = random.Random(seed)
    for r_, k, rad, z0, z1 in rows:
        for i in range(k):
            a = 2 * pi * i / k + q.uniform(-.15, .15); L = q.uniform(.75, 1.25) * R * .62; o = q.uniform(-.45, .25); rr = R * r_ * q.uniform(.94, 1.07)
            c = Vector((math.cos(a) * rr * wide, math.sin(a) * rr, q.uniform(z0, z1))); t = Vector((-math.sin(a + o) * wide, math.cos(a + o), q.uniform(-.1, .28)))
            m = logs if q.random() < .7 else 'char_l'; e = Vector((math.cos(a), math.sin(a), 0)) * -.18 * L
            if rad > .55:
                log(m, c - t * L, c + t * L, rad * q.uniform(.8, 1.15), seed * 7 + i, 5, 'char_l')
            else:
                tube(m, [c - t * L + e, c, c + t * L + e], [rad * .8, rad, rad * .25], 4, caps=False)


def shield(M, r=1.9, kind=0, seed=0):
    """a round or a pointed shield; its boss and a plain band, no device"""
    if kind == 0:
        lathe('shield', [(r, 0), (r * .96, .16), (r * .5, .34), (r * .3, .4)], 10, M); lathe('iron', [(r * 1.04, -.04), (r * 1.02, .22), (r * .88, .24)], 10, M); lathe('iron', [(r * .32, .36), (r * .24, .66), (.03, .8)], 8, M)
        lathe('char', [(r * .98, .02), (.05, .06)][::-1], 10, M)
    else:
        O = [(-r * .82, r), (0, r * 1.16), (r * .82, r), (r * .84, -.1 * r), (r * .5, -r * .9), (0, -r * 1.45), (-r * .5, -r * .9), (-r * .84, -.1 * r)]; n = len(O)
        add('shield', [(x * .9, y * .9, .2) for x, y in O] + [(0, 0, .5)], [((i + 1) % n, i, n) for i in range(n)], False, M)
        add('iron', [(x, y, 0) for x, y in O] + [(x * .9, y * .9, .22) for x, y in O], [(i, n + i, n + (i + 1) % n, (i + 1) % n) for i in range(n)], False, M)
        add('char', [(x, y, 0) for x, y in O], [tuple(range(n)), tuple(reversed(range(n)))], False, M)


def helm(M, s=1.0):
    M = M @ Matrix.Scale(s, 4); lathe('iron', [(.72, 0), (.78, .5), (.62, 1.05), (.3, 1.4), (.02, 1.5)], 8, M); lathe('brass', [(.86, .02), (.82, .22)], 8, M); box('hole', (0, -.74, .42), (.9, .14, .2), M); box('brass', (0, -.8, .5), (.18, .14, .7), M)


def queennest():
    """the queen's nest on the island: a wall of charred trunks, shields and ribs, five stone eggs with embers in their cracks"""
    ringnest(10.2, ((1.0, 11, .95, -.2, .8), (.96, 10, .8, 1.4, 2.4), (1.02, 9, .62, 3.0, 4.0), (1.05, 13, .3, 1.5, 4.8)), 5)
    q = random.Random(12)
    for k, a in enumerate((-105, -62, -22, 205, 238)):  # shields caught in the wall, turned out
        t = math.radians(a); shield(at(math.cos(t) * 11, math.sin(t) * 11, 2.4 + q.uniform(-.7, 1.2), rz=a + 90, rx=68 + q.uniform(-14, 10)) @ Matrix.Rotation(q.uniform(-.7, .7), 4, 'Z'), q.uniform(1.7, 2.2), k % 3 == 1, k)
    for k in range(9):  # great ribs in the wall, points up and out; none before the eggs
        if k in (6, 7):
            continue
        a = 2 * pi * k / 9 + .2; c = Vector((math.cos(a), math.sin(a), 0)); tube('bone', [c * 9.4 + Vector((0, 0, .5)), c * 12 + Vector((0, 0, 4)), c * 12.2 + Vector((0, 0, 7.4)), c * 10.6 + Vector((0, 0, 9.6 + (k % 3)))], [.42, .5, .36, .04], 5)
    ball('char', (0, 0, .4), (9, 9, 1.5), 12, 3); ball('hide', (0, 0, 1.8), (8.4, 8.2, 2.0), 11, 3)
    for k, (x, y, s, t, z) in enumerate(((.2, 2.2, 6.3, 4, 2.4), (-5.9, -1.0, 4.7, 10, 2.4), (5.6, -1.2, 5.0, -8, 2.4), (-.7, -4.9, 3.9, 14, 2.4), (-4.6, 6.0, 4.6, 6, 2.4))):
        egg((x, y, z), s, t, k * 57, 1, seed=k)


def slag():
    """low clinker and boulders along the very edge of the lava round the nest (the edge is read from the map): it hides the
    steps of the sand and the lava, never the lava itself"""
    q = random.Random(90); E = []
    a = math.radians(NEST[2]); c, s_ = math.cos(a), math.sin(a)
    for j in range(1, len(FL) - 1):
        for i in range(1, len(FL) - 1):
            if D['liquid'][j][i]:
                for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    if not D['liquid'][j + dj][i + di] and FL[j + dj][i + di] is not False:
                        gx, gy = -half + (i + di * .8) * st - NEST[0], half - (j + dj * .8) * st + NEST[1]
                        x, y = gx * c + gy * s_, -gx * s_ + gy * c
                        if math.hypot(x, y) < 30:
                            E.append((math.atan2(y, x), x, y))
    used = []
    for a, x, y in sorted(E):
        r = math.hypot(x, y); inner = r < 16
        if any(math.hypot(x - u, y - v) < (2.4 if inner else 2.3) for u, v in used):
            continue
        used.append((x, y)); z = ground(x * (1.06 if not inner else .94), y * (1.06 if not inner else .94)); front = y < -4
        big = not inner and not front and q.random() < .3; l, w, h = q.uniform(1.6, 2.3), q.uniform(.7, 1.0), q.uniform(.6, .95) * (2.4 if big else 1)
        if inner:
            if q.random() < .06:
                continue
            l, w, h = q.uniform(1.2, 2.5), q.uniform(.8, 1.3), q.uniform(.4, .9)
        elif front:
            l *= q.uniform(.6, 1.25)
        t = a + pi / 2 + q.uniform(-.35, .35); M = at(x, y, z - .1, rz=math.degrees(t))
        rock('crust' if q.random() < .6 else 'bas_d', (0, 0, 0), (l, w, h), len(used), 8, M=M)
    n = 60; O = []  # a thin apron of sand over the stepped edge between the sand and the rock, before the nest
    for k in range(n + 1):
        b = math.radians(-200 + 200 * k / n); r = 21
        while r < 40 and D['floorMat'][int(round((half + NEST[1] - (math.cos(b) * r * s_ + math.sin(b) * r * c)) / st))][int(round((NEST[0] + math.cos(b) * r * c - math.sin(b) * r * s_ + half) / st))] == 'Sand':
            r += .5
        O.append(r)
    vs = []
    for k in range(n + 1):
        b = math.radians(-200 + 200 * k / n); w = O[max(0, k - 4):k + 5]; r = sum(w) / len(w) + 2.4 + .7 * math.sin(k * .9) + .4 * math.sin(k * 2.3)
        for d, h in ((-5.2, -.35), (-2.2, .22), (-.6, .2), (0, -.3)):
            x, y = math.cos(b) * (r + d), math.sin(b) * (r + d); vs.append((x, y, ground(x, y) + h))
    add('sand', vs, [(k * 4 + j, k * 4 + j + 1, k * 4 + j + 5, k * 4 + j + 4) for k in range(n) for j in range(3)], True)


def fallen():
    """a wyvern that died on its ledge ages ago: the backbone over the broken columns, the ribs, the neck and the skull hanging
    down on the left, one wing spread up the wall; 44 wide, 36 high"""
    def f(x, y, q):
        k = math.hypot(x / 12.5, (y - 2) / 6.6)
        return None if k > 1.08 or y > 5 else (14.5 - k * 3 if k < .72 else 9.5 - k * 4) + q.uniform(-2.2, 1.2) + max(0, y) * .3
    organ(f, 30, 18, 2.5, 63, dark=.3)
    V = along([(16, -.5, 6.5), (12.5, -.6, 12.5), (7, -.4, 17), (0, -.6, 18.8), (-6.5, -1.6, 18.2), (-11, -3.4, 15.6), (-13.4, -5.4, 11), (-14.6, -6.4, 7.2)], 2.5); n = len(V) - 1
    for i, (p, t, g) in enumerate(V):
        s = .75 + .75 * math.sin(pi * min(1, .1 + g)); u, w = vertebra(p, t, s, 2.35, 1.0 if .2 < g < .7 else .5, wing=.7)
        if .24 < g < .62 and i % 2 == 0:
            b = math.sin((g - .16) / .54 * pi); ribpair(p - u * .5, t, u, w, 3.8 + 2 * b, 1.5, .5, 8.5, i + 5, curl=.8, n=4, deep=.4)
    M = at(-15.2, -7.2, 5.6, rz=-24, rx=34, s=1.05)
    B, F = loft([(2.6, 1.5, .6, 3.2, .8), (.6, 2.3, -.2, 3.9, .75), (-1.6, 2.0, -.2, 3.3, .75), (-4.8, 1.2, 0, 2.0, .8), (-8.4, 1.15, .1, 1.9, .8), (-9.8, .6, .3, 1.2, .9)], 8); add('bone', B, F, False, M)
    for e in (-1, 1):
        tube('bone', [(e * 1.3, 1.4, 3.0), (e * 2.4, 5.0, 4.0), (e * 2.6, 9, 6.4)], [.75, .55, .04], 6, M=M); ball('hole', (e * 1.75, -1.2, 2.3), (.55, .95, .7), 7, 4, M)
        tube('bone', [(e * 1.7, 1.2, -.4), (e * 1.4, -4, -1.6), (e * .4, -8.8, -1.5)], [.6, .5, .4], 5, M=M)
        for k in range(3):
            tooth((e * (1.05 + .1 * k), -8.2 + k * 2.2, .3), (0, .1, -1), 1.5 - .3 * k, .28, M)
    wing({'s': (1, 1.6, 18.6), 'e': (8, 1.0, 24), 'w': (3.5, -1.5, 32.5), 't': [(18.5, -12, 27.5), (23, -11, 19.5), (19.5, -7.5, 11.5)], 'arch': .8}, [(0, 1, .06, .8), (1, 2, .05, .62)], seed=4)
    longbone((-3, -1, 17.6), (-6.4, -5.6, 10.6), .75); longbone((-6.4, -5.6, 10.6), (-5.4, -6.4, 2.4), .55)
    for j in (-1, 0, 1):
        tube('bone', [(-5.4, -6.4, 2.4), (-5.4 + j * 1.6, -7.8, .3), (-5.4 + j * 3.4, -9.2 - (j == 0) * 1.6, .2)], [.45, .34, .05], 5)


def brood():
    """a clutch outside the queen's nest: three stone eggs with embers in their cracks on a knoll of basalt, old ribs round
    them; 20 wide, 11 high"""
    q = random.Random(15); rock('bas', (0, 2.4, .2), (9.6, 6, 3.2), 3, 16); rock('bas', (-7.6, -.6, -.2), (3.8, 3.2, 2.4), 6, 11); rock('bas_d', (7.4, -.4, -.2), (4.2, 3.2, 2.7), 9, 11); rock('bas_d', (1, -4.6, -.4), (3.2, 1.8, 1.5), 8, 10)
    for x, y, h in ((-9.4, 5, 10.5), (-6.6, 6.6, 13), (-3.4, 7.2, 9.5), (6, 6.8, 12), (9, 5.2, 8), (10.8, 2.6, 4.6)):
        hexcol(x, y, 1.75, -3, h, q, 'bas_d', cuts=1, base=-8)
    for k, (x, y, z, s, t) in enumerate(((-.6, 1.4, 2.2, 4.4, 5), (-5.6, -.2, 1.4, 3.1, 14), (5.2, -.6, 1.6, 3.3, -13))):
        egg((x, y, z), s, t, k * 50, 5, seed=70 + k)
    for a, L in ((-2.7, 1.0), (-2.05, .8), (-.95, .9), (-.35, 1.1)):
        c = Vector((math.cos(a), math.sin(a) * .8, 0)); tube('bone', [c * 7.4 + Vector((0, 0, -.6)), c * 10 + Vector((0, 0, 4.2 * L)), c * 8.6 + Vector((0, 0, 8.4 * L))], [.62, .56, .05], 6)


def sandnest():
    """a crater of sand with a clutch of eggs, half buried; shells round it"""
    q = random.Random(8); n = 16; pr = ((9, -1.2), (7.2, .7), (5.4, 1.9), (4.4, 1.5), (3.2, .5), (.05, .2)); vs = []
    for r, z in pr:
        vs += [(math.cos(2 * pi * j / n) * r * (1 + .1 * math.sin(3 * j) + q.uniform(-.04, .04)), math.sin(2 * pi * j / n) * r * .85 * (1 + .08 * math.sin(2 * j + 1)), z * (1 + q.uniform(-.2, .2)) + (.8 if 0 < r < 8 and 2 < j < 7 else 0)) for j in range(n)]
    add('sand', vs, [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(5) for j in range(n)], True)
    for k, (x, y, s, t, b) in enumerate(((-1.1, .5, 2.0, 14, 0), (1.5, .8, 1.8, -12, 0), (.3, -1.4, 1.7, 24, 0), (4.4, -4.6, 1.6, 74, 1), (-5.6, -3.8, 1.4, -60, 1))):
        egg((x, y, -.4 if k < 3 else .3), s, t, k * 73, 0, bool(b), 50 + k)
    for k in range(5):
        a = k * 1.3; tube('bone', [(math.cos(a) * 5, math.sin(a) * 4.4, .8), (math.cos(a) * 6.4, math.sin(a) * 5.6, 3), (math.cos(a) * 6.2, math.sin(a) * 5.4, 4.6)], [.3, .28, .03], 5)


def sentinel():
    """a wyvern the ash turned to stone: it sits on a tower of columns 20 high under the hole, the wings half open; 56 wide"""
    q = random.Random(77)
    def f(x, y, q):
        k = math.hypot(x, y)
        return None if k > 9.2 or y > 4.4 or y < -7.6 else 20 + q.uniform(-.6, .3) if k < 4.6 else q.uniform(9, 18) if k < 7.4 else q.uniform(1.5, 7)
    organ(f, 20, 20, 1.75, 71)
    T = lambda P, R_, n=8, m='stone': tube(m, spline(P, 3), [R_[min(len(R_) - 2, int(i / 3))] + (R_[min(len(R_) - 1, int(i / 3) + 1)] - R_[min(len(R_) - 2, int(i / 3))]) * (i % 3) / 3 if i < 3 * (len(P) - 1) else R_[-1] for i in range(3 * (len(P) - 1) + 1)], n, False)
    # tail (down over the front of the tower), body, neck
    T([(0, 2, 25.4), (3.6, 3.4, 23.4), (7.4, .8, 19.6), (8.8, -4.0, 15.6), (6.2, -8.0, 12.2), (1.4, -9.2, 9.8), (-3.4, -9.2, 8.0)], [2.6, 2.2, 1.6, 1.25, .9, .6, .12], 7)
    T([(0, 4, 24.4), (0, 1.8, 26.4), (0, -1.4, 29), (0, -3.6, 31.6), (0, -4.2, 34.6), (-.4, -6, 37.4), (-1.2, -9, 38.4), (-2.2, -11.6, 37.2)], [1.6, 3.2, 3.7, 2.7, 1.7, 1.3, 1.15, 1.25], 9)
    M = at(-2.4, -11.4, 36.4, rz=-24, rx=24, s=.62)
    V, F = loft([(2.2, 1.7, 0, 3.4, .8), (.4, 2.4, -.4, 3.9, .75), (-1.8, 2.0, -.2, 3.2, .75), (-4.6, 1.2, 0, 2.0, .8), (-7.4, 1.1, .1, 1.8, .8), (-8.6, .6, .3, 1.2, .9)], 8); add('stone', V, F, False, M)
    V, F = loft([(1.4, 1.5, -1.4, 0, .8), (-2, 1.3, -1.5, -.6, .8), (-7.8, .7, -1.2, -.6, .9)], 8); add('stone', V, F, False, M @ at(0, 0, 0, rx=12))
    for s in (-1, 1):
        tube('stone_d', [(s * 1.3, 1.4, 3.0), (s * 2.2, 4.6, 4.2), (s * 2.4, 8, 6.2)], [.75, .55, .04], 6, M=M); tube('stone_d', [(s * 1.9, 1.2, 1.2), (s * 3, 3.4, 1.4), (s * 3.6, 5.2, 2.2)], [.5, .36, .04], 5, M=M)
        tube('stone', [(s * .8, -4.6, 2.0), (s * 1.6, -2.4, 3.2), (s * 1.8, .4, 3.9)], [.2, .5, .3], 5, M=M)
        box('hole', (s * 1.75, -1.7, 2.35), (.5, .9, .5), M)
        # legs: thigh, shank, toes over the edge
        T([(s * 1.6, 2, 26), (s * 4.2, -1, 25), (s * 3.6, 1.2, 22), (s * 3.4, -1.4, 20.6)], [2.2, 1.5, .95, .7], 7)
        for j in (-1, 0, 1):
            tube('stone_d', [(s * 3.4, -1.4, 20.6), (s * 3.4 + j * 1.2, -4.0, 20.8), (s * 3.4 + j * 1.5, -5.6, 19)], [.6, .5, .05], 5)
    for k in range(11):  # the crest from the neck to the tail
        P = [(0, 4.8, 27.2), (0, 3, 29.2), (0, 1.8, 31.6), (0, .2, 33.6), (0, -1.6, 35.6), (-.2, -3.6, 38), (-.8, -6.6, 40), (1.6, 7.8, 24.4), (4.4, 9.8, 22), (8, 9.6, 18.6), (11, 5, 15.6)][k]; c = Vector(P); d = Vector((0, 2.0, 1.3)) if k < 7 else Vector((.8, 1.2, 1.2))
        hull('stone_d', [c + Vector((0, -1.2, -.9)), c + Vector((.28, .2, -1)), c + Vector((-.28, .2, -1)), c + Vector((0, 1, -1.4)), c + d])
    for s in (-1, 1):  # the wings, the left one higher
        u = 1 if s < 0 else .82; W = lambda x, y, z: Vector((s * x, y, 28 + (z - 28) * u if z > 28 else z))
        sh, el, wr = W(2.4, .6, 31), W(9, 4, 36.4), W(14.5, 1, 45)
        tube('stone', [sh, (sh + el) / 2 + Vector((0, 0, .4)), el], [1.7, 1.2, 1.0], 7, False); tube('stone', [el, (el + wr) / 2 + Vector((s * .3, 0, 0)), wr], [1.0, .8, .75], 6, False)
        tube('stone_d', [wr, wr + Vector((s * .3, -1.8, 2.2)), wr + Vector((s * -.2, -3.6, 2.4))], [.55, .42, .04], 5)
        F = []
        for tp, h in ((W(31, 6, 37), 3.6), (W(28.5, 8, 26), 3), (W(20, 9, 18.5), 1.6), (W(10, 7.5, 20), .6)):
            d = tp - wr; F.append(spline([wr, wr + d * .3 + Vector((0, 0, h * .8)), wr + d * .65 + Vector((0, 0, h * .7)), tp], 3)); tube('stone', F[-1], [.62 - .055 * i for i in range(len(F[-1]))], 5, False)
        B = spline([el, W(6, 4, 31), W(3.4, 4.6, 27.6), W(3, 5.4, 24)], 3)
        for a, b in ((0, 1), (1, 2), (2, 3), (3, 4)):
            A_, B_ = F[a], (F + [B])[b]; nu, nv = 4, 5
            def S(u_, v_):
                g = .02 + .98 * v_ * (1 - .16 * math.sin(u_ * pi)) * (len(A_) - 1); i = min(len(A_) - 2, int(g)); return A_[i].lerp(A_[i + 1], g - i).lerp(B_[i].lerp(B_[i + 1], g - i), u_) + Vector((0, 1.3 * math.sin(u_ * pi) * v_, 0))
            sheet('stone_w', S, nu, nv, off=.16, smooth=False)
    for k in range(9):  # crumbs of the crust at the foot
        a = k * .8; rock('stone', (math.cos(a) * 10, math.sin(a) * 9, .2), (q.uniform(.6, 1.5), q.uniform(.6, 1.2), q.uniform(.5, 1)), k, 9)


def ribs():
    """the ribs of a buried giant, 40 long: they rise out of the dune, the back is under the sand on the right"""
    V = along([(-35.5, -1, -3), (-32.5, -.4, 2.5), (-28, .4, 8.4), (-22, 1, 13.4), (-14, 2, 18.5), (-3, 2.5, 21.5), (8, 2, 19), (17, 1, 12), (23, 0, 4), (27, -1, -2)], 3.1)
    for i, (p, t, f) in enumerate(V):
        u, w = vertebra(p, t, 2.1 - .8 * max(0, f - .6), 2.6, 1.3, wing=.8)
        if .2 < f < .87 and i % 2 == 1:
            g = math.sin((f - .16) / .74 * pi); ribpair(p - u * .7, t, u, w, 5.4 + 4 * g, 2.6, .72, 0, i + 90, curl=.74, n=8, deep=2.6)
    for x, y, sx, sy, sz in ((-4, -1, 27, 9, 2.6), (14, 1, 14, 9, 4.6), (-20, 2, 10, 8, 3.4), (-30, -2, 7, 7, 5.2), (0, -7.4, 25, 3.4, 2.7), (16, -4, 8, 5, 3.6)):
        ball('dune', (x, y + 1, -1), (sx, sy, sz), 12, 3)


def sandfall():
    """sand pouring from the hole: a thin stream that opens at its foot, the cone it built; 34 high"""
    q = random.Random(2); n = 9
    for x, y, r, k in ((0, 0, .85, 0), (1.5, .7, .4, 1), (-1.3, .5, .32, 2)):
        P = [(x + math.sin(z * .2 + k) * .25, y, z) for z in (38, 28, 18, 11, 6.8)]; tube('fall', P, [r * .9, r, r * 1.1, r * 1.4, r * 2.2], 7, caps=False)
    prof = ((13, -1.4), (10, .6), (6.4, 3.4), (3.2, 6.0), (1.4, 7.1), (.05, 7.3)); m = 16
    vs = [(math.cos(2 * pi * j / m) * r * (1 + .07 * math.sin(3 * j + i)), math.sin(2 * pi * j / m) * r * (1 + .07 * math.cos(2 * j)), z + q.uniform(-.15, .15)) for i, (r, z) in enumerate(prof) for j in range(m)]
    add('sand', vs, [(i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j) for i in range(5) for j in range(m)], True)


def drawn(x, z):
    """height of the floor as the game draws it: between the heights at the middles of the 4-stud cells"""
    u, v = (x - 2) / 4, (z - 2) / 4; a, b = math.floor(u), math.floor(v); s = n = 0
    for i, j, w in ((a, b, (1 - u + a) * (1 - v + b)), (a + 1, b, (u - a) * (1 - v + b)), (a, b + 1, (1 - u + a) * (v - b)), (a + 1, b + 1, (u - a) * (v - b))):
        k = lambda q: int(round((4 * q + 2 + half) / st)); h = FL[k(j)][k(i)]
        if h is not False:
            s += h * w; n += w
    return s / n if n else 0


FISSURE = (-165, -212)  # game x, z of the fissure's origin


def fissure():
    """the Larder's glowing crack, laid on the floor the game draws (origin FISSURE, rot 0, y 0; the line of the `crack` in
    CaveShapes): a crooked thread of lava in three tones, at most 0.3 over the ground, narrow and wide by turns, under
    broken plates of black crust"""
    q = random.Random(8); ox, oz = FISSURE
    main = spline([Vector(v) for v in ((-167.4, -195.5, 0), (-166.3, -200, 0), (-167.0, -205, 0), (-165.6, -210, 0), (-165.9, -215, 0), (-163.9, -220, 0), (-163.0, -225, 0), (-160.2, -230.5, 0))], 3)
    side = spline([Vector(v) for v in ((-166.8, -203, 0), (-164.2, -205.2, 0), (-162.6, -208.8, 0))], 3)
    P = lambda v, h: (v.x - ox, oz - v.y, drawn(v.x, v.y) + h)
    for L, big in ((main, 1.0), (side, .55)):
        n = len(L); N = [Vector((-(L[min(k + 1, n - 1)] - L[max(k - 1, 0)]).y, (L[min(k + 1, n - 1)] - L[max(k - 1, 0)]).x, 0)).normalized() for k in range(n)]
        W = [big * (.12 + .88 * min(1, k / 3, (n - 1 - k) / 4) if L is main else 1 - .85 * k / (n - 1)) * q.uniform(.7, 1.3) for k in range(n)]
        rows = [[P(L[k] + N[k] * W[k] * u, h) for u, h in ((-1.75, 0), (-.95, .1), (-.4, .16), (.4, .16), (.95, .1), (1.75, 0))] for k in range(n)]
        for k in range(n - 1):
            for i, m in enumerate(('ember', 'egg_m', 'egg', 'egg_m', 'ember')):
                add('egg_m' if m == 'egg' and q.random() < .3 else m, [rows[k][i], rows[k + 1][i], rows[k + 1][i + 1], rows[k][i + 1]], [(3, 2, 1, 0)])
        for e in (-1, 1):  # the crust: plates broken along the edge, each its own size, a second row outside
            k = 0.0 if L is main else 1.5
            while k < n - 1.2:
                l = q.uniform(1.0, 1.9); i = min(n - 1, int(k + l / 2)); d = W[i] * 1.05
                for row, (a0, a1) in enumerate(((d, d + q.uniform(1.1, 1.9)), (0, q.uniform(.9, 2.0)))):
                    if row:
                        if L is not main or q.random() < .8:
                            continue
                        a0 = d + 1.75; a1 = a0 + a1
                    A, B = (Vector(L[int(t)]).lerp(L[min(n - 1, int(t) + 1)], t % 1) for t in (min(n - 1, k + .06), min(n - 1, k + l - .08))); M_ = N[i] * e; T = (B - A) * .16
                    ring = [A + M_ * a0 + T * q.uniform(0, 1), (A + B) / 2 + M_ * (a0 - q.uniform(0, .3)), B + M_ * a0 - T * q.uniform(0, 1), B + M_ * (a1 * q.uniform(.75, 1)) - T, (A + B) / 2 + M_ * a1 * 1.06, A + M_ * (a1 * q.uniform(.7, 1)) + T]
                    top_ = [Vector(P(v, (.52 if j < 3 else .3) * (1 if row == 0 else .62) * q.uniform(.75, 1.15))) for j, v in enumerate(ring)]; low = [Vector(P(v, -.5)) for v in ring]; f = [(j, (j + 1) % 6, 6 + (j + 1) % 6, 6 + j) for j in range(6)] + [tuple(range(6, 12))]
                    add('stone' if q.random() < .6 or row else 'crust_d', low + top_, [t[::-1] for t in f] if (ring[2] - ring[0]).cross(ring[4] - ring[0]).z > 0 else f)
                k += l
    for i in (3, 6, 9, 12, 15, 18):  # plates that bridge the lava
        c = main[i]; d = (main[i + 1] - main[i]).normalized(); w = Vector((-d.y, d.x, 0)); v = [c + d * q.uniform(.45, .8) * u + w * q.uniform(1.4, 1.9) * t for u, t in ((-1, -1), (-.8, 0), (-1, 1), (1, 1), (.7, 0), (1, -1))]
        hull('crust_d' if i % 3 else 'stone', [P(k, .46 * q.uniform(.8, 1.1)) for k in v] + [P(k, -.4) for k in v])


def backdrop():
    """black columns along the back of the Queen's niche, from wall to wall behind the skeleton (origin of the dragon): two
    tones darker than the rock, so that the bones stand out"""
    q = random.Random(77); a = math.radians(NEST[2]); c, s_ = math.cos(a), math.sin(a); b = 2
    def reach(t, ok):
        d = 24
        while d < 54:
            x, y = math.cos(t) * d, math.sin(t) * d; i, j = int(round((NEST[0] + x * c - y * s_ + half) / st)), int(round((NEST[1] - x * s_ - y * c + half) / st))
            if FL[j][i] is False or not ok(FL[j][i], CE[j][i]):
                break
            d += .5
        return d
    while b < 146:  # before the drawn wall (it steps in up to 6 before the plan's), leaning in with the vault
        far = max(0, min(1, (40 - b) / 10)) * 5  # the skull and its horns stand out to 44 here
        t = math.radians(b); r = q.uniform(2.1, 3.1); k = q.uniform(.4, 1.8); d0 = max(29.5, min(42.5 + far, reach(t, lambda f, e: f < 0 and e > 8)) - k); d1 = max(29, min(d0, 37.5 + far * 1.8 - k, reach(t, lambda f, e: e > 19) - k - .6)); b += math.degrees(r * 1.66 / d0)
        hexcol(math.cos(t) * d0, math.sin(t) * d0, r, 0, 27 + 4 * math.sin(b * .09) + q.uniform(-4, 4), q, 'stone', 'stone' if q.random() < .7 else 'stone_d', 0, (math.cos(t) * (d1 - d0), math.sin(t) * (d1 - d0)), -3)


def shaft():
    """daylight from a hole: three faint leaning rays, much wider at the ground, each with a soft edge (a cone in a cone);
    50 high, for a hole of radius 10. The light itself is a lamp: a bright patch on the ground"""
    for x, y, a, b, u, v in ((-3.6, 1.5, 2.2, 6.4, -6.5, 2.2), (3.0, 2.6, 2.6, 7.4, 4.6, 4.0), (1.2, -3.6, 1.6, 5.0, .4, -5.4)):
        for k in (1, .66):
            n = 12; vs = [(cx + math.cos(2 * pi * j / n) * r * k, cy + math.sin(2 * pi * j / n) * r * k, z) for cx, cy, r, z in ((u, v, b, 0), (x, y, a, 50)) for j in range(n)]
            add('beam', vs, [(j, (j + 1) % n, n + (j + 1) % n, n + j) for j in range(n)], True)


HOLES = {'sky_nest': (272.7, -218.7, 16.2), 'sky_roosts': (234.9, -18.9, 18.9), 'sky_sands': (17.55, 156.6, 13.5), 'sky_larder': (-129.6, -278.1, 6.75)}


def sky(name):
    """the lit shaft over a hole of the ceiling: its walls start just over the rock's edge, so only the hole shows them"""
    cx, cz, r = HOLES[name]; n = 20; lo = []
    for j in range(n):
        a = 2 * pi * j / n; q = [CE[int(round((cz - math.sin(a) * d + half) / st))][int(round((cx + math.cos(a) * d + half) / st))] for d in (r, r + 1.5, r + 3, r + 5)]
        q = [v for v in q if v is not False and v is not None and v < 150]; lo.append(max(q[:2]) + .5 if q else None)
    known = [v for v in lo if v is not None]; lo = [v if v is not None else min(known) for v in lo]; top_ = max(known) + 16; P = []
    for f, k in ((0, max(1.16, 1 + 2.8 / r)), (.4, max(1.1, 1 + 2 / r)), (1, .9)):  # the walls stand behind the rim's columns
        P += [(math.cos(2 * pi * j / n) * r * k, math.sin(2 * pi * j / n) * r * k, lo[j] + (top_ - lo[j]) * f) for j in range(n)]
    q = lambda i: [((j + 1) % n + i * n, j + i * n, j + (i + 1) * n, (j + 1) % n + (i + 1) * n) for j in range(n)]
    Q = random.Random(int(r * 10)); w = 2.1 if r > 10 else 1.5; m = int(2 * pi * r / (w * 1.62))  # the rim: columns broken off all round the hole
    for i in range(m):
        a = 2 * pi * i / m
        if name == 'sky_larder':  # from the room it only showed as steps in the niche's vault
            break
        z = max(lo[int(a / 2 / pi * n) % n], lo[(int(a / 2 / pi * n) + 1) % n]); d = r + 1.2 + Q.uniform(-.5, .5)
        hexcol(math.cos(a) * d, math.sin(a) * d, w, z + 9, z - (Q.uniform(2.2, 8.5) if name == 'sky_nest' else Q.uniform(.6, max(3, 1.6 + r * .16))), Q, 'bas', 'bas_d' if Q.random() < .3 else 'bas', 0)
    add('sky_d', P, q(0)); add('sky', P, q(1) + [tuple(reversed(range(2 * n, 3 * n)))])


# ------------------------------------------------------------------------------------------------- what they dragged in
def beastbones(P, s, step, ribs_, seed, ground=0, R=2.2):
    V = along(P, step)
    for i, (p, t, f) in enumerate(V):
        u, w = vertebra(p, t, s, step * .9, .9, wing=.6)
        if ribs_[0] < f < ribs_[1]:
            ribpair(p - u * s * .2, t, u, w, R, .5, s * .27, ground, seed + i, broken=.15, curl=.78, n=6)
    return V


def oxskull(M):
    S = [(1.0, .55, .5, 1.5, .8), (.2, .8, .3, 1.7, .75), (-.7, .7, .3, 1.5, .8), (-1.9, .42, .2, 1.0, .8), (-2.7, .4, .1, .75, .8)]
    carve('bone', 'hole', loft(S, 8), [((e * .8, -.45, 1.05), (.36, .36, .3), (0, 0, 0)) for e in (-1, 1)], M)
    for e in (-1, 1):
        tube('bone_d', [(e * .5, .5, 1.4), (e * 1.6, .6, 1.5), (e * 2.4, .1, 2.0), (e * 2.6, -.5, 2.9)], [.3, .28, .18, .02], 6, M=M)


def carcass():
    """two oxen the wyverns brought: clean bones, one upright in the ash, one on its side; 22 wide"""
    V = beastbones([(-9.5, 1, 1.0), (-8, 1, 4.6), (-4, 1.2, 6.6), (0, 1, 6.2), (3.4, .4, 6.0), (5.6, -.6, 4.4), (6.8, -1.8, 2.8)], .9, 1.2, (.38, .8), 100, 0, 2.3)
    oxskull(at(7.6, -4.4, .1, rz=-12, rx=5, s=1.9))
    for x, y in ((-7.2, -.4), (-6.8, 2.8), (2.8, -1.6), (3.4, 2.4)):
        longbone((x * .92, y * .7 + .3, 5.0), (x + .8, y, 2.6), .36); longbone((x + .8, y, 2.6), (x, y - .4, -1.2), .27)
    M = at(7, 4.2, .2, rz=-30)
    for k in range(6):
        P = [M @ Vector((k * .95 - 3, 0, .9)), M @ Vector((k * .95 - 3, -1.4, 3.2 + (k % 2) * .4)), M @ Vector((k * .95 - 2.6, -3.2, 3.6)), M @ Vector((k * .95 - 2.2, -4.6, 2.2))]; tube('bone', P, [.28, .26, .22, .1], 5)
    tube('bone', [M @ Vector((-4, 0, .7)), M @ Vector((0, .2, 1.0)), M @ Vector((4, 0, .7))], [.5, .6, .4], 6)
    oxskull(at(-10.5, -4.6, .1, rz=38, rx=-5, s=1.45))
    bones((-1, -4, .1), 7, 9, 4)


def wheel(M, r=2.2, broken=False):
    n = 10 if not broken else 6
    for m, a, b in (('char', r, r * .8), ('iron', r * 1.05, r * 1.0)):
        N = 14; J = range(N if not broken else 9); vs = []; F = []
        for j in range(N + 1):
            t = 2 * pi * j / N; vs += [(math.cos(t) * q, y, math.sin(t) * q) for q, y in ((a, -.2), (a, .2), (b, .2), (b, -.2))]
        for j in J:
            F += [(j * 4 + i, j * 4 + (i + 1) % 4, j * 4 + 4 + (i + 1) % 4, j * 4 + 4 + i) for i in range(4)]
        add(m, vs, F, False, M)
    for j in range(5 if broken else 9):
        t = 2 * pi * j / 9 + .2; tube('char_l', [(0, 0, 0), (math.cos(t) * r * .9, 0, math.sin(t) * r * .9)], .16, 4, False, M, caps=False)
    cyl('char', (0, .5, 0), .5, 1, 7, M=M, rot=(90, 0, 0))


def wagon():
    """a burnt wagon jammed between broken columns, its tail near the ground and its load spilled out under it; 34 wide, 20
    high. Low stumps before it, tall columns at both ends and behind"""
    q = random.Random(31); M = at(.4, -.6, 7.4, rz=12, ry=-17, rx=9, s=1.5); I = M.inverted(); N = M.to_3x3() @ Vector((0, 0, 1))
    under = lambda x, y: (M @ Vector((0, 0, -1.0))).z - (N.x * (x - .4) + N.y * (y + .6)) / N.z
    for i in range(-5, 6):
        for j in range(-2, 4):
            x, y = i * 3.0, j * 3.45 + (1.72 if i % 2 else 0); k = math.hypot((x - .5) / 1.35, y - 1.5); l = I @ Vector((x, y, under(x, y)))
            if k > 10.6 or y < -4.4 and not 4 < abs(x) < 13:
                continue
            if abs(l.x) < 7.7 and abs(l.y) < 4.4:  # under it: the ones it lies on, by the back and at the right
                h = under(x, y) + (.1 if y > 1 or x > 6 else -q.uniform(2.6, 4.6))
                if h < .8 or y < -1 and x < 5:
                    continue
            elif y > 3:  # behind it, over its sides
                h = 13.5 + abs(x) * .28 + q.uniform(-3, 3)
            elif x > 9:  # the jaws at its ends
                h = 15.5 - max(0, -y) * 1.7 + q.uniform(-1.5, 1)
            elif x < -9:
                h = 11.5 - max(0, -y) * 1.6 + q.uniform(-1.5, 1)
            else:
                h = 6.2 if x > 0 else 2.2
            hexcol(x, y, 1.95, -3, h, q, cuts=1 if h > 11 else 0, base=-6)
    for k in range(6):  # floor boards, one gone, ends burnt short
        if k != 3:
            box('plank', (q.uniform(-.5, .5), -2.5 + k, 0), (13 + q.uniform(-2, .6), .9, .28), M)
    for y in (-3.1, 3.1):
        for k in range(3):
            L = q.uniform(6, 12.4); box('plank' if k else 'char', (-6.4 + L / 2, y, .7 + k * .95), (L, .26, .85), M, (0, q.uniform(-2, 2), 0))
        for x in (-6, -2, 2.4, 6):
            box('char', (x, y * 1.06, 1.3), (.4, .34, 3.4 + q.uniform(-.8, .8)), M)
    for x in (-3.8, 4.2):
        box('char', (x, 0, -.6), (.7, 8, .7), M)
    wheel(M @ at(-3.8, -4.2, -.8), 2.4); wheel(M @ at(4.2, 4.2, -.8), 2.4); wheel(M @ at(-3.8, 4.2, -.8), 2.4)
    wheel(at(9.6, -9.0, 1.6, rz=30, rx=-66), 3.4, True)
    # Brokk's chest with the dwarven sign, fallen out at the foot of the columns (secret W23)
    Q = at(-9.6, -9.2, 0, rz=-18, s=1.2); box('char_l', (0, 0, .7), (3, 2, 2.5), Q); box('iron', (0, 0, 2.05), (3.15, 2.1, .3), Q)
    for x in (-1.25, 1.25):
        box('iron', (x, 0, .95), (.3, 2.14, 1.9), Q)
    cyl('iron', (0, -1.0, 1.05), .62, .1, 8, M=Q, rot=(90, 0, 0)); hull('brass', [Q @ Vector((x, y, 1.05 + z)) for y, k in ((-1.1, 1), (-1.19, .8)) for x, z in ((-.42 * k, -.26), (.42 * k, -.26), (.08 * k, .34 * k), (-.1 * k, .34 * k))])  # the clan's mark: a mountain, stamped
    hull('cloth', [Q @ Vector(v) for v in ((-1.2, 1.4, 2.3), (2.6, 1.6, 2.2), (2.8, -.4, 2.1), (-.2, -.5, 2.35), (3.4, 1.2, .1), (3.6, -.6, .1))])
    # the load: casks, a crate and sacks that slid out over the tail
    barrel(at(-4.4, -7.4, 1.5, rz=62, rx=84, s=1.25)); barrel(at(3.0, -8.6, 0, s=1.2)); box('char_l', (-.6, -4.2, 1.2), (3.4, 2.8, 2.6), rot=(0, 9, 24)); box('char_l', (5.6, -6.6, 1.1), (2.6, 2.6, 2.4), rot=(0, 0, -20))
    for x, y, z, rz, s_ in ((-1.3, -8.0, .8, 20, 1.0), (.9, -6.2, .9, -50, 1.05), (-6.6, -5.0, 1.0, 80, 1.1), (-6.0, -5.4, 2.4, 30, .95), (.2, -10.0, .7, -15, .9)):
        ball('sack', (x, y, z), (1.9 * s_, 1.25 * s_, 1.0 * s_), 7, 3, rz=rz)
    tube('char', [M @ Vector((6.4, 0, 0)), M @ Vector((8.4, .2, .3)), M @ Vector((10.6, 0, 0))], [.42, .36, .2], 5)
    P = [[M @ Vector((x, y, z)) for y, z in ((-3.1, 2.6), (-3.2, 5.4), (0, 6.6), (3.2, 5.4), (3.1, 2.6))] for x in (-5, -1, 3)]
    for a in P[:2]:
        tube('char', spline(a, 2), .2, 4)
    n = 6; sheet('cloth', lambda u, v: P[0][0].lerp(P[0][1], 0) if False else (lambda S, t: S[min(3, int(t * 4))].lerp(S[min(3, int(t * 4)) + 1], t * 4 - min(3, int(t * 4))))([a.lerp(b, u * (.75 + .25 * math.sin(v * 9))) + Vector((0, 0, -.5 * math.sin(u * pi))) for a, b in zip(P[0], P[1])], .16 + .72 * v), 4, 8)


def strap(m, P, w, up=(0, 0, 1), th=.1):
    """a flat belt along P, w wide"""
    P = [Vector(p) for p in P]; n = len(P); vs = []
    for i, p in enumerate(P):
        t = (P[min(i + 1, n - 1)] - P[max(i - 1, 0)]).normalized(); s_ = t.cross(Vector(up)); s_ = s_.normalized() if s_.length > .1 else Vector((1, 0, 0)); u = s_.cross(t).normalized()
        vs += [p + s_ * w / 2, p - s_ * w / 2, p - s_ * w / 2 + u * th, p + s_ * w / 2 + u * th]
    add(m, vs, [(i * 4 + j, i * 4 + (j + 1) % 4, i * 4 + 4 + (j + 1) % 4, i * 4 + 4 + j) for i in range(n - 1) for j in range(4)] + [(3, 2, 1, 0), tuple(range(4 * n - 4, 4 * n))])


def harness():
    """a harness of the cult for a wyvern, folded flat on a crate, its belts hanging over the edge; a second one on a slab of
    rock; hafts leaning on the crate (secret W23)"""
    def one(M, L, drop):
        T = lambda *v: M @ Vector(v)
        for x in (-1.0, 1.0):  # the shoulder belts, over the front edge
            strap('char', [T(x * .8, L * .46, .04), T(x * 1.1, 0, .06), T(x * .95, -L * .5, .05), T(x * .95, -L * .5 - .16, -.12), T(x * .98, -L * .5 - .2, -drop)], .42)
            box('iron', (x * .97, -L * .5 - .2, -drop * .55), (.6, .16, .5), M); box('char', (x * .97, -L * .5 - .27, -drop * .55), (.32, .12, .24), M)
        for y in (.26, -.2):  # the cross belts
            strap('char', [T(-2.1, y * L, .0), T(-1.2, y * L + .1, .14), T(0, y * L - .06, .12), T(1.2, y * L + .1, .14), T(2.1, y * L + .05, .0)], .5)
            box('iron', (.0, y * L, .2), (.66, .62, .12), M)
        hull('iron', [T(x, y, z) for x, y, z in ((-.8, .5, .1), (.8, .5, .1), (.62, -.55, .1), (-.62, -.55, .1), (-.5, .3, .32), (.5, .3, .32), (0, -.35, .34))])
        hull('petal', [T(x, y - .02, z) for x, y, z in ((0, .3, .3), (.14, .02, .3), (0, -.24, .3), (-.14, .02, .3), (0, .02, .4))])  # the grey petal, dull
    box('plank', (-.6, .6, .6), (5.0, 3.4, 3.6)); box('char', (-.6, .6, 2.45), (5.2, 3.6, .22))
    for x in (-2.6, 1.4):
        box('iron', (x, .6, .7), (.3, 3.56, 3.62))
    one(at(-.6, .6, 2.56, rz=4), 3.4, 1.5)
    hull('bas', [(4.2 + x, .4 + y, z) for x, y, z in ((-1.6, -1.5, -2), (1.9, -1.4, -2), (2.0, 1.7, -2), (-1.4, 1.8, -2), (-1.3, -1.2, 1.1), (1.7, -1.1, 1.0), (1.6, 1.5, 1.3), (-1.1, 1.5, 1.3))])
    one(at(4.3, .55, 1.25, rz=-9, rx=4, s=.72), 3.4, 1.2)
    for k in range(3):
        tube('char', [(-3.6 - k * .35, -.6 + k * .5, -1), (-3.1 - k * .1, .9 + k * .45, 5.2 + k * .3)], .13, 4)


def barrel(M, m='plank', open_=False):
    lathe(m, [(.05, 0), (1.05, 0), (1.35, .8), (1.42, 1.5), (1.35, 2.2), (1.05, 3), (.05, 3)], 9, M)
    for z, r in ((.45, 1.24), (2.55, 1.24)):
        lathe('iron', [(r * 1.0, z - .16), (r * 1.06, z - .14), (r * 1.06, z + .14), (r, z + .16)], 9, M)


def stash():
    """the wyverns' heap: shields, helms, a chest, a split barrel; 18 wide, 7 high"""
    q = random.Random(44); rock('bas', (0, 2.6, .2), (7, 4, 3.6), 3, 15); rock('bas_d', (-5.4, 1, 0), (3.6, 3.2, 2.2), 6, 12); rock('bas_d', (4.6, .2, -.2), (3.2, 2.6, 2.2), 9, 11)
    for k, (x, y, z, rz, rx, r, t) in enumerate(((-2.2, -2.2, 2.0, -10, 64, 1.7, 0), (.9, -2.0, 2.1, 12, 60, 1.5, 1), (-5.4, -2.6, 1.3, -24, 58, 1.35, 1), (5.4, -2.7, 1.3, 24, 60, 1.4, 0), (.6, -4.0, .35, 40, 8, 1.35, 0), (-.6, -.3, 3.7, 4, 42, 1.25, 0), (3.9, -4.6, .3, 130, 5, 1.1, 1), (3.0, -.9, 2.8, 20, 48, 1.15, 0))):
        shield(at(x, y, z, rz=rz, rx=rx) @ Matrix.Rotation(q.uniform(-.3, .3), 4, 'Z'), r, t)
    for x, y, z, a, t in ((-3.6, -4.4, .2, 20, 0), (-2.2, -5.4, .3, -40, 70), (6.6, -4.0, .2, -30, 0), (1.6, .4, 3.9, 10, -20)):
        helm(at(x, y, z, rz=a, rx=t), 1.15)
    barrel(at(-8.6, -2.6, 1.2, rz=30, rx=82)); barrel(at(9.0, 1.2, 0))
    M = at(8.4, -3.4, 0, rz=-22); box('plank', (0, 0, .9), (3.4, 2.1, 1.8), M); box('plank', (0, .95, 2.5), (3.4, .5, 2.0), M, (-14, 0, 0))
    for x in (-1.2, 1.2):
        box('iron', (x, 0, .92), (.34, 2.2, 1.9), M)


def ballista():
    """a wyvern hunters' ballista, scorched and broken: one arm snapped, the bolt still aimed at the way in; 13 long"""
    q = random.Random(7)
    for x in (-2.3, 2.3):
        box('char', (x, .4, 1.4), (.8, 9, .8)); tube('char', [(x, 3.6, 1.4), (x * .55, 2.4, 5.6)], .42, 5); tube('char', [(x, -3.2, 1.4), (x * .55, -1.6, 5.4)], .46, 5)
    for y in (-3.4, .6, 4.2):
        box('char_l', (0, y, 1.5), (5.4, .7, .6))
    for x, y in ((-3.3, -2.6), (-3.3, 3.4), (3.3, 3.4)):
        wheel(at(x, y, 1.7, rz=90), 1.8)
    M = at(0, .6, 6.0, rx=-16)
    box('plank', (0, 0, 0), (1.5, 13, .9), M); box('char', (0, 0, .62), (.5, 12.4, .4), M); box('iron', (0, -5.4, 0), (1.8, .8, 1.3), M); box('iron', (0, 1, 0), (1.8, .5, 1.2), M)
    for x in (-1.6, 1.6):
        box('iron', (x, -5.0, .4), (1.1, 1.5, 2.6), M); cyl('cloth', (x, -5.0, -.5), .62, 1.8, 7, M=M)
    tube('char_l', [M @ Vector(v) for v in ((1.8, -5.0, .5), (4.6, -4.4, .7), (6.8, -2.6, .7), (7.8, -.4, .6))], [.55, .5, .36, .2], 5)
    log('char_l', M @ Vector((-1.8, -5, .5)), M @ Vector((-4.0, -4.6, .6)), .5, 3, 5, 'char_l')
    tube('cloth', [M @ Vector(v) for v in ((7.8, -.4, .6), (.2, 4.4, .9), (-2.2, 3.2, -.4), (-3.4, 1.4, -4.4))], .09, 4)
    tube('iron', [M @ Vector((0, 4.6, 1.0)), M @ Vector((0, -7.6, 1.0))], .2, 5); hull('iron', [M @ Vector(v) for v in ((0, -10.4, 1), (-.62, -7.8, 1), (.62, -7.8, 1), (0, -7.6, 1.3), (0, -7.6, .7))])
    wheel(at(4.6, -4.6, .5, rx=80, rz=20), 1.8, True)
    for k in range(3):
        tube('iron', [(-5.4 + k * .7, -1 + k, .3), (-6.2 + k * .5, 6 + k * .4, .4)], .17, 5)
    barrel(at(-6.6, -3.6, 0, rz=10))


def litter():  # flat: bones, scales and burnt boughs on the floor
    q = random.Random(1); bones((-2, 1, 0), 6, 3, 2.6)
    for k in range(8):
        a, d, t = q.uniform(0, 6.3), q.uniform(1, 7), q.uniform(0, 6.3); x, y = math.cos(a) * d, math.sin(a) * d; L = q.uniform(1, 2.2)
        tube('char', [(x - math.cos(t) * L, y - math.sin(t) * L, .12), (x, y, .24), (x + math.cos(t) * L, y + math.sin(t) * L, .12)], [.2, .22, .06], 4, caps=False)
    for k in range(5):
        a, d = q.uniform(0, 6.3), q.uniform(1, 5); onescale(at(math.cos(a) * d, math.sin(a) * d, .14, rz=q.uniform(0, 360), rx=q.uniform(-8, 8)), q.uniform(.5, .9))


def onescale(M, s):
    O = [(0, -1.3), (.72, -.6), (.8, .3), (.45, .95), (0, 1.1), (-.45, .95), (-.8, .3), (-.72, -.6)]
    add('scale', [(x * s, y * s, 0) for x, y in O] + [(0, .1 * s, .26 * s)], [(i, (i + 1) % 8, 8) for i in range(8)] + [tuple(reversed(range(8)))], False, M)


def scales():  # shed scales as big as shields, stuck in the ground and leaning
    for k, (x, y, z, rz, rx, s) in enumerate(((0, 0, 1.6, 8, 72, 2.2), (-3, -.8, 1.0, -24, 64, 1.7), (2.8, -1, .9, 30, 60, 1.6), (.8, -2.8, .3, 50, 10, 1.7), (-2, -3.4, .25, 160, 6, 1.3), (4.6, .4, .8, 60, 70, 1.3))):
        onescale(at(x, y, z, rz=rz, rx=rx), s)


# ------------------------------------------------------------------------------------ R09: the other side of the rooms
def slab(m, x0, x1, y0, y1, z0, z1, seed, n=11, over=1.0):
    """a bed of rock with a broken edge: x0..x1, y0 (front)..y1; over: how much wider its top is than its foot"""
    q = random.Random(seed); cx, cy, rx, ry = (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2, (y1 - y0) / 2; P = []
    for k in range(n):
        a = 2 * pi * k / n + q.uniform(-.13, .13); c, s_ = math.cos(a), math.sin(a); f = 1 / max(abs(c), abs(s_)) ** .72 * q.uniform(.86, 1.02)
        P += [(cx + c * rx * f / over * q.uniform(.94, 1), cy + s_ * ry * f / over, z0), (cx + c * rx * f, cy + s_ * ry * f, z1 - (z1 - z0) * q.uniform(.12, .38)), (cx + c * rx * f * .93, cy + s_ * ry * f * .93, z1 + q.uniform(-.35, .25))]
    hull(m, P)


def relief():
    """the rock built so far: rel(point, direction) -> the point hit or None"""
    V, F = [], []
    for v, f in G.values():
        o = len(V); V += v; F += [tuple(i + o for i in g) for g, _ in f]
    t = BVHTree.FromPolygons(V, F); return lambda p, d: t.ray_cast(Vector(p), Vector(d))[0]


def pane(m, A, B, nu, end, f=lambda u, v: Vector()):
    """thin skin between two paths of as many points, its free edge in a bow (`end`: how deep); one-sided: Fabric is
    drawn from both sides, so its front must only look out (to -Y or up)"""
    n = len(A) - 1; vs = []
    for j in range(n + 1):
        for i in range(nu + 1):
            u = i / nu; g = j * (1 - end * math.sin(u * pi)) * .97; k = min(n - 1, int(g)); vs.append(A[k].lerp(A[k + 1], g - k).lerp(B[k].lerp(B[k + 1], g - k), u) + f(u, g / n))
    F = [(j * (nu + 1) + i, j * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i) for j in range(n) for i in range(nu)]
    look = sum(((vs[b] - vs[a]).cross(vs[d] - vs[a]).dot(Vector((0, -1, .8))) for a, b, _, d in F)); add(m, vs, F if look > 0 else [f_[::-1] for f_ in F], True)


def perch():
    """where a wyvern of the Chimneys sleeps: a crag of rock beds grown out of the wall, a nest on it, thick columns behind it
    black from its breath, a wing of its shed skin fallen over the edge, claw marks under the nest; 44 wide, 32 high"""
    q = random.Random(91)
    slab('bas', -21, 20, -5.5, 9, -5, 4.2, 1, 13, 1.0); slab('bas_d', -18, 17.5, -4.2, 9, 3.4, 8.2, 2, 12, 1.08); slab('bas', -15, 15.5, -6.2, 9, 7.6, 12, 3, 12, 1.12)
    slab('bas', -21, -9.5, -2.6, 9, 3, 20.5, 4, 9, .94); slab('bas_d', -20, -12, -1.4, 8, 19.6, 23, 5, 8, 1.06)
    slab('bas_d', 11, 21, -1.0, 9, 3, 15, 6, 9, .92); slab('bas', 13.5, 22.5, -3.4, 7, -4, 7.6, 7, 8, .92)
    for x, y, a, b in ((-15, -8, 3.2, 1.8), (6.4, -8.4, 2.6, 1.5), (18, -7.4, 3.0, 2.0)):
        rock('bas', (x, y, .2), (a, b, a * .55), int(x) + 40, 10)
    rel = relief()
    # the back: whole columns, each a body of its own; the soot is their colour, only right behind the nest
    for k, h in enumerate((0, 17.5, 19.2, 22.6, 20.8, 24.2, 21.6, 18.4, 24.5, 19)):
        x = -11.5 + k * 3.45; soot = 2 <= k <= 7
        h and hexcol(x, (1.5 if k in (1, 8, 9) else 2.7) + (k % 2) * 1.0 + q.uniform(-.3, .3), 2.25, 11, h, q, 'bas_d' if soot else 'dust', 'bas_d' if soot else 'bas', 1 if k in (1, 3, 6) else 0, base=8)
    # the shed wing: laid out flat, then bent over the edge: from its wrist on the ledge the skin runs to the edge, hangs down
    # half a stud off the rock and ends on the ground
    def fall(x):
        x = max(-13.4, min(1.5, x)); P = []; y = 2.4
        while (h := rel((x, y, 14.5), (0, 0, -1))) and h.z > 10.5 and y > -9:
            P.append(Vector((0, y, h.z + .6))); y -= .6
        y, z = P[-1].y - .45, P[-1].z - .35
        while z > .4:
            h = rel((x, -14, z), (0, 1, 0)); y = min(y, h.y - .55 if h else y); P.append(Vector((0, y, z))); z -= .6
        return P + [Vector((0, y - .6 * k, .3)) for k in range(1, 9)]
    def on(P, s_):
        for a, b in zip(P, P[1:]):
            d = (b - a).length
            if s_ <= d:
                return a.lerp(b, s_ / d)
            s_ -= d
        return P[-1]
    F = []; W = -8.6
    for x, end, L, bend in ((-14.0, -15.4, 13.6, .3), (-11.4, -12.6, 22.8, -.6), (-8.6, -7.0, 19.4, .7), (-2.2, -.6, 13.2, .4)):
        n = 9; f = []
        for i in range(n + 1):
            t = i / n; s_ = 2.6 + (L - 2.6) * t; e = min(1, (s_ - 2.6) / 6.2); X = W + (x - W) * e ** .8 + (end - x) * t * t + bend * math.sin(t * pi) * 1.3
            p = on(fall(X), s_); f.append(Vector((X, p.y, p.z)))
        F.append(f); tube('bone', [p + Vector((0, -.12, .1)) for p in f], [.6 - .42 * i / n + (.16 if i in (3, 6) else 0) for i in range(n + 1)], 4, caps=False)
    for a, (end, deep) in enumerate(((.16, .8), (.12, -.8), (.15, 1.5))):  # folds: one in, one out
        pane('moult', F[a], F[a + 1], 4 if a == 2 else 2, end, lambda u, v, deep=deep: Vector((0, -.4 * (deep > 1) * min(1, v * 3) - abs(deep) * (abs(math.sin(u * 2 * pi)) if deep > 1 else math.sin(u * pi) * (1 if deep < 0 else .2)) * min(1, v * 1.6), .5 * math.sin(u * pi) * (v < .45))))
    c = F[0][0].lerp(F[3][0], .5) + Vector((0, 0, .5)); tube('bone', [c, c + Vector((-3.4, 1.0, 2.0)), c + Vector((-5.2, .4, 5.4)), c + Vector((-5.4, .8, 6.2))], [.75, .6, .62, .8], 5)
    tube('bone', [c, c + Vector((.8, -1.4, 2.0)), c + Vector((.5, -3.0, 2.4))], [.6, .42, .04], 5)
    # the nest: boughs laid round, ends out
    for r_, k, rad, z0, z1 in ((1.0, 8, .72, 12.1, 12.7), (.97, 9, .5, 13.0, 13.9), (1.05, 9, .32, 13.8, 15.2)):
        for i in range(k):
            a = 2 * pi * i / k + q.uniform(-.16, .16); L = q.uniform(3.8, 5.6); o = q.uniform(-.4, .3); c = Vector((5.4 + math.cos(a) * 8.6 * r_, -.6 + math.sin(a) * 5.2 * r_, q.uniform(z0, z1))); t = Vector((-math.sin(a + o) * 1.25, math.cos(a + o) * .8, q.uniform(-.08, .24))); e = Vector((math.cos(a), math.sin(a), 0)) * -.7
            tube('char_l' if q.random() < .34 else 'burnt', [c - t * L + e, c, c + t * L + e], [rad * .8, rad, rad * .22], 4, False, caps=rad > .6)
    ball('burnt', (5.4, -.6, 12.3), (8, 4.8, 1.5), 9, 3)
    for k, (x, y, s_, t) in enumerate(((1.8, -.6, 2.9, 10), (6.0, .4, 3.3, -6), (9.8, -.9, 2.6, 16))):
        egg((x, y, 13.0), s_, t, k * 80, 0, k == 2, 60 + k)
    for x, y, e in ((-2.8, -3.2, -1), (13.4, -3.0, 1), (14.4, 1.6, 1)):
        tube('bone', [(x, y, 12.2), (x + e * 1.9, y - .5, 15.4), (x + e * 1.7, y - .3, 18.6)], [.5, .5, .05], 5)
    for k in range(3):  # claw marks on the front of the ledge
        x = 8.4 + k * 1.9; add('burnt', [(x + a, -6.5 + b, z) for a, b, z in ((-.12, -.25, 11.6), (.5, -.25, 11.2), (.2, .45, 6.4))], [(0, 2, 1)])


def moult():
    """a wyvern's shed skin, hung over the rock it scratched it off at: an empty papery hide open along the back, thick lips
    curled out of the split, pale and creased inside; its tail hangs down the left side of the rock to a thin end on the
    ground, the neck comes down in front, the mask lies on its chin; one wing a folded bundle in the middle of the rock, the
    other collapsed on the right down to the ground; 43 wide, 27 high"""
    slab('bas', -14.5, 14, -5.4, 8, -5, 6, 11, 12, .97); slab('bas', -15.6, 12.6, -5, 8, 5.2, 11, 12, 11, 1.03); slab('bas', -13.4, 10, -4.8, 8, 10.2, 15.8, 13, 11, 1.05)
    slab('bas', -10.8, 8, -2.4, 9, 14.6, 20.5, 14, 9, .9)
    rock('bas', (-9.4, -6.0, 0), (2.6, 2, 2.0), 4, 10); rock('bas', (13, -5.6, 0), (2.8, 2.2, 1.7), 5, 10)
    q = random.Random(17); rel = relief()
    # the hide: (point, half width, half height, way out of the rock, half the gap of the split in degrees)
    K = [((-23.4, -10.6, .35), .16, .12, (0, 0, 1), 0), ((-20.4, -11.6, .5), .45, .3, (0, -.2, 1), 0), ((-17.6, -9.8, .9), .75, .5, (-.2, -.4, 1), 0), ((-16.0, -8.2, 4.8), .95, .55, (-.6, -1, .3), 0),
         ((-14.6, -7.0, 10.0), 1.2, .7, (-.6, -1, .3), 0), ((-12.2, -6.0, 15.4), 1.45, .85, (-.6, -1, .5), 0), ((-9.4, -5.0, 19.8), 1.8, 1.0, (-.6, -1, .7), 0), ((-5.8, -4.4, 22.0), 2.2, 1.2, (-.1, -.9, 1), 0), ((-3.0, -4.6, 19.6), 2.8, 1.5, (.1, -1, .5), 12),
         ((-.4, -5.8, 15.6), 3.9, 2.0, (.25, -1, .7), 34), ((3.2, -7.0, 11.4), 4.1, 2.1, (.25, -1, .5), 38), ((5.4, -8.4, 7.2), 3.0, 1.6, (.3, -1, .5), 24), ((4.6, -10.2, 3.6), 1.9, 1.2, (.2, -1, .9), 0),
         ((1.4, -11.6, 1.5), 1.5, 1.05, (0, -.5, 1), 0), ((-2.6, -11.9, 1.2), 1.45, 1.05, (0, -.3, 1), 0)]
    P = spline([k[0] for k in K], 2); N = len(P); val = lambda i, c: (K[i // 2][c] if i % 2 == 0 else (Vector(K[i // 2][c]) + Vector(K[i // 2 + 1][c])) / 2 if c == 3 else (K[i // 2][c] + K[i // 2 + 1][c]) / 2)
    vs, inn, lips, ns = [], [], ([], []), 9
    for i, p in enumerate(P):
        t = (P[min(i + 1, N - 1)] - P[max(i - 1, 0)]).normalized(); o = Vector(val(i, 3)); o = (o - t * o.dot(t)).normalized(); w = t.cross(o); a_, b_ = val(i, 1) * (1.09 if i % 2 else .9), val(i, 2) * (1.05 if i % 2 else .9); g = math.radians(val(i, 4) + (q.uniform(-6, 6) if val(i, 4) else 0))
        ring_ = []
        for j in range(ns):  # from one edge of the split round under the belly to the other edge
            a = g + (2 * pi - 2 * g) * j / (ns - 1); ring_.append(p + w * math.sin(a) * a_ + o * math.cos(a) * b_)
        vs += ring_
        if g > .01:
            for e, l in ((0, lips[0]), (ns - 1, lips[1])):
                l.append((ring_[e] + w * (.25 if e == 0 else -.25) + o * .2, .62 * min(1, a_ / 3) * q.uniform(.8, 1.15)))
        k = .1 if i % 2 else -.32  # creases across, like a paper bag
        inn += [p + w * a_ * e * .8 + o * b_ * (h + k) for e, h in ((-1, .2), (-.45, -.4), (.45, -.4), (1, .2))]
        if 3 < i < N - 1 and i % 2 == 0:  # the crest: on one lip, then the other
            c = vs[-ns + (0 if i % 4 else ns - 1)]; z = .55 + a_ * .32; add('bone', [c - t * z * .5 + w * .2, c - t * z * .5 - w * .2, c + t * z * .5, c + o * z + t * z * .4], [(0, 1, 3), (1, 2, 3), (2, 0, 3), (0, 2, 1)])
    add('moult', vs, [(i * ns + j, i * ns + j + 1, i * ns + ns + j + 1, i * ns + ns + j) for i in range(N - 1) for j in range(ns - 1)], False)
    open_ = [i for i in range(N) if val(max(0, i - 1), 4) + val(min(N - 1, i + 1), 4) > 0]; add('hollow', inn, [(i * 4 + j, i * 4 + j + 1, i * 4 + 5 + j, i * 4 + 4 + j) for i in open_[:-1] for j in range(3)], False)
    for l in lips:
        tube('bone', [p for p, _ in l], [.12] + [r for _, r in l[1:-1]] + [.12], 4, True, caps=False)
    p = P[0]; add('moult', [p + Vector(v) for v in ((1.2, -.2, .1), (-1.0, -1.5, .1), (-3.6, 1.0, 0), (-.6, 1.5, .1))], [(0, 2, 1), (0, 3, 2)])  # the blade at the end of the tail
    M = at(-3.6, -12.0, .1, rz=-68, ry=9, s=1.08)  # the head: an empty mask on its chin, turned away from the body
    V, F = loft([(1.8, 1.4, .2, 2.2, .8), (-.4, 2.4, 0, 3.1, .75), (-2.6, 1.9, 0, 2.6, .75), (-5.2, 1.2, .1, 1.8, .8), (-7.4, .7, .2, 1.3, .9)], 8); add('moult', V, F, False, M)
    for e in (-1, 1):
        tube('bone', [M @ Vector(v) for v in ((e * 1.4, .4, 2.5), (e * 2.7, 3.6, 3.7), (e * 2.7, 6.6, 6.0))], [.6, .42, .04], 5)
        add('bas_d', [M @ Vector((e * x, y, z)) for x, y, z in ((2.02, -2.9, 1.7), (2.2, -1.9, 1.3), (2.36, -1.0, 1.9), (1.75, -1.9, 2.72))], [(0, 1, 2, 3) if e > 0 else (3, 2, 1, 0)])
    # the wings: each finger laid on what is under it
    def lay(p, gap=.4):
        h = rel((p.x, p.y, 40), (0, 0, -1)); f = rel((p.x, -30, p.z), (0, 1, 0)); z = max(.25, p.z)
        if f and p.y > f.y - gap:  # in the rock: out through its front or its top, whichever is nearer
            if h and h.z - z < p.y - f.y + gap:
                z = h.z + gap
            else:
                return Vector((p.x, f.y - gap, z))
        return Vector((p.x, p.y, z))
    def wing_(W, tips, ends, arch, r=.55, k=3):
        F = [[lay(p) for p in spline([W, Vector(W).lerp(Vector(t), .5) + Vector(o), t], k)] for t, o in zip(tips, arch)]
        for f in F:
            tube('bone', f, [r * (1.1 - .4 * i / k) for i in range(2 * k + 1)], 4, caps=False)
        for a, (e, d) in enumerate(ends):
            pane('moult', F[a], F[a + 1], 3, e, lambda u, v: Vector((0, -d * math.sin(u * pi) * v, d * .5 * math.sin(u * pi) * v)))
    W = (-6.6, -5.6, 13.6)  # left: folded, the fingers almost together, hung down the middle of the rock
    wing_(W, ((-11.4, -6.8, 5.0), (-9.6, -7.8, 2.6), (-6.4, -8.0, 4.0), (-3.4, -7.4, 6.4)), ((.2, .7), (.12, -.5), (.24, .8)), ((-1.0, -.8, .8), (-.4, -1.2, .4), (.2, -1.2, .2), (.8, -.8, 0)), k=2)
    tube('bone', [(-.2, -7.0, 12.4), (-3.4, -6.2, 14.6), W], [.8, .6, .65], 5); tube('bone', [W, (-7.8, -6.6, 15.2), (-7.6, -8.0, 15.6)], [.5, .36, .04], 4)
    W = (11.0, -6.6, 9.6)  # right: fallen open, down the steps and out over the ground
    wing_(W, ((20.6, -5.2, .4), (20.0, -10.4, .3), (14.6, -13.6, .3), (8.6, -12.6, .4)), ((.24, .6), (.36, -.9), (.3, .7)), ((.6, 0, 1.6), (.8, -.8, .6), (.4, -1.4, -.8), (-.6, -1.2, -.6)))
    tube('bone', [(5.6, -7.6, 11.8), (8.4, -7.4, 12.2), W], [.8, .6, .65], 5); tube('bone', [W, (12.4, -8.0, 10.8), (12.2, -9.4, 10.6)], [.5, .36, .04], 4)


def redoubt():
    """the wyvern hunters' last stand: a burnt breastwork of logs, stakes and rubble, their second ballista smashed on it, a
    slab of rock with the marks of four great claws, one lantern still lit; 36 wide, 24 high"""
    q = random.Random(57); Y = lambda z: -2.6 + (z + 3) * .13
    hull('bas', [(x, Y(z), z) for x, z in ((-19, -3), (-3.6, -3), (-3.4, 9), (-5.2, 19), (-9.4, 25.5), (-14.6, 24), (-18.8, 16))] + [(x, 6, z) for x, z in ((-17, -3), (-3, -3), (-4, 14), (-9, 22), (-16.6, 16))])
    slab('bas', -22, -12, .4, 9, -4, 18.5, 31, 8, .8); slab('bas', -8, 2, 1.6, 9, -4, 16, 32, 8, .84); rock('bas', (-19, -3.4, 0), (3, 2.4, 3.4), 33, 11)
    for k in range(4):  # the marks: from the upper right down to the left, a little bent, deep in the middle; one bright edge
        x0, z0, z1 = -6.6 - k * 2.5, 18.6 + (.8, 1.6, 1.2, -1.6)[k], (4.4, 2.8, 3.4, 6.2)[k]; n = 6; L, R_ = [], []
        for i in range(n + 1):
            t = i / n; x = x0 - 3.2 * t + 1.5 * math.sin(t * pi); z = z0 + (z1 - z0) * t; w = .82 * math.sin(pi * min(1, .1 + t * .86)) + .03; L.append((x - w, z)); R_.append((x + w, z))
        P = lambda x, z, o: (max(-17.9, x), Y(z) - o, z)
        add('burnt', [P(*v, .1) for a in zip(L, R_) for v in a], [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2)[::-1] for i in range(n)])
        add('dust', [v for (x, z), i in zip(R_, range(n + 1)) for v in (P(x - .05, z, .1), P(x + .14 + .1 * (i % 2), z, .3), P(x + .32 + .16 * (i % 2), z, .02))], [(3 * i + j, 3 * i + j + 1, 3 * i + j + 4, 3 * i + j + 3)[::-1] for i in range(n) for j in (0, 1)])
    # the breastwork
    for x, y, a, b, h in ((-15, -4.6, 3.4, 2.2, 2.2), (-1.4, .2, 4.2, 3, 3.6), (5.4, 1.2, 4.6, 3.2, 3.2), (12.4, .8, 4.6, 3.2, 3.8), (17.4, 1.4, 3, 2.8, 2.6), (8.8, -3.4, 2.4, 1.6, 1.4)):
        rock('bas', (x, y, .2), (a, b, h), int(x * 3) + 70, 11)
    for x0, x1, y, z, r in ((-4, 9.5, -2.7, 1.2, .85), (-2.4, 6.0, -1.9, 2.8, .75), (8.2, 19, -2.2, 1.3, .85), (10.8, 18.4, -1.5, 2.9, .7)):
        log('burnt' if z < 2 else 'char_l', (x0, y, z), (x1, y + q.uniform(-.8, .8), z + q.uniform(-.5, .7)), r, int(x0 * 9), 5, 'char_l')
    for k, x in enumerate((-3.0, -.4, 2.2, 4.6, 8.4, 11.0, 13.6, 16.4)):
        h = (11.6, 10.0, 12.6, 5.6, 13.0, 10.8, 6.4, 11.8)[k]; dx = q.uniform(-.8, .8); m = 'char_l' if k in (1, 6) else 'burnt'
        tube(m, [(x, .6, -1), (x + dx * .6, -1.6 - h * .3, h * .72), (x + dx, -2.2 - h * .42, h)], [.86, .76, .05 if k not in (3, 6) else .56], 5, False)
    # the second ballista: thrown on its side over the logs, its stock snapped, one arm of the bow up
    M = at(10, 1.4, 7.6, rz=24, ry=-24, rx=14, s=1.2)
    box('char_l', (-2.6, 0, 0), (8.6, 1.7, 1.3), M); box('char_l', (5.6, -.2, -1.4), (5.6, 1.6, 1.2), M, (0, 28, 9)); box('burnt', (-1.6, 0, .85), (6.4, .6, .5), M)
    box('iron', (-6.2, 0, .1), (1.1, 2.2, 1.9), M)
    for e in (-1, 1):
        box('iron', (-5.6, e * 1.9, .4), (1.7, 1.3, 3), M)
    tube('char_l', [M @ Vector(v) for v in ((-5.6, 2.2, .4), (-6.0, 5.2, .6), (-4.4, 8.2, .7), (-2.0, 10, .7))], [.7, .62, .46, .24], 5, False); log('char_l', M @ Vector((-5.6, -2.2, .4)), M @ Vector((-6.2, -4.6, .7)), .62, 5, 5, 'char_l')
    for e in (-1, 1):
        tube('burnt', [M @ Vector((1.2, e * .7, -.3)), M @ Vector((2.6, e * 2.8, -5.0))], .45, 4, False)
    wheel(at(3.6, -5.2, 2.3, rz=16, rx=-22), 2.5, True)
    shield(at(-1.6, -5.4, 1.9, rz=-14, rx=66), 1.9, 1); shield(at(15.6, -5.2, 1.7, rz=18, rx=62), 1.7, 1)
    for k in range(3):
        tube('iron', [(11 + k * .7, -6 - k * .5, .3), (5.6 + k * .8, -7.4 - k * .3, .3)], .17, 4)
    # the lantern on a bent hook of iron
    T = Matrix.Translation((8.6, -1.0, 1.4)); tube('burnt', [(-2.0, -4.4, -3), (-1.8, -4.6, 5.4), (-2.3, -4.5, 11)], [.42, .36, .3], 5, False, T)
    tube('iron', [(-2.25, -4.5, 9.8), (-2.1, -5.4, 11.6), (-1.8, -7.0, 12), (-1.7, -7.9, 11.1), (-1.7, -7.7, 10.4)], .16, 4, M=T)
    L = T @ at(-1.7, -7.7, 7.6); lathe('iron', [(.05, 2.9), (.5, 2.7), (1.15, 2.0), (1.0, 1.95)][::-1], 6, L, False); lathe('egg', [(.72, .3), (.82, 1.2), (.7, 2.0)], 6, L, False); lathe('iron', [(.05, -.1), (.95, 0), (1.0, .3), (.7, .34)], 6, L, False)
    for k in range(6):
        a = k * pi / 3; box('iron', (math.cos(a) * .88, math.sin(a) * .88, 1.15), (.12, .12, 1.8), L)


NAMES = 'organ_01 organ_02 organ_03 organ_04 roost fallen brood hang hang_02 seam arch causeway gate dragon_body dragon_head dragon_wing_01 dragon_wing_02 queennest slag sandnest sentinel ribs sandfall fissure backdrop shaft carcass wagon stash harness ballista litter scales perch moult redoubt'
MODELS = {k: globals()[k] for k in NAMES.split()} | {'chimney_01': lambda: chimney(1), 'chimney_02': lambda: chimney(2)} | {k: (lambda k=k: sky(k)) for k in HOLES}


def lin(h):
    v = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return [c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4 for c in v]


# these are packed solids: what no eye can reach between their parts is left out (R09)
NO_CULL = {'fissure', 'shaft', 'slag', 'backdrop', 'sandfall', 'dragon_wing_01', 'dragon_wing_02'}; AIR = {'roost', 'hang', 'hang_02', 'gate', 'sentinel'}  # AIR: seen from below


def turn_out():
    """the closed bodies that came inside out the right way round, as cave_models.py does it: once a body is open it cannot tell"""
    for m, (v, f) in G.items():
        if m in ('hole', 'crack', 'sky', 'sky_d', 'beam'):
            continue
        T, of_ = [], {}
        for k, (g, _) in enumerate(f):
            for i in range(1, len(g) - 1):
                T.append((g[0], g[i], g[i + 1])); of_[T[-1]] = k
        P = np.array([tuple(x) for x in v]); bad = set()
        for t in pieces(P, np.array(T)):
            if closed(P, t) and judge(P, t) < 0:
                bad.update(of_[tuple(x)] for x in t.tolist())
        G[m] = (v, [(tuple(reversed(g)), s_) if k in bad else (g, s_) for k, (g, s_) in enumerate(f)])


def cull():
    """drops the faces from which (from any of their corners, their middle) hardly any ray gets out of the model"""
    V, F, W = [], [], []
    for m, (v, f) in G.items():
        o = len(V); V += v
        for k, (g, _) in enumerate(f):
            F.append(tuple(i + o for i in g)); W.append((m, k))
    low = -1e9 if NOW[0] in AIR else -1.5  # what lies deeper is in the ground; under a hanging model there is none
    lid = [] if NOW[0] in AIR or NOW[0].startswith('dragon') else [tuple(range(len(V), len(V) + 4))]  # the ground
    tree = BVHTree.FromPolygons(V + [Vector((x, y, -1.5)) for x, y in ((-70, -70), (70, -70), (70, 70), (-70, 70))], F + lid); gone = {}; n = 90
    ball_ = [Vector((math.sqrt(1 - z * z) * math.cos(i * 2.39996), math.sqrt(1 - z * z) * math.sin(i * 2.39996), z)) for i in range(n) for z in [1 - 2 * (i + .5) / n]]
    for g, (m, k) in zip(F, W):
        P = [V[i] for i in g]; c = sum(P, Vector()) / len(P); nor = Vector()
        for i in range(1, len(P) - 1):
            nor += (P[i] - P[0]).cross(P[i + 1] - P[0])
        if nor.length < 1e-6:
            continue
        nor.normalize()
        S = [c] + [c.lerp(p, .96) for p in P] + [c.lerp((p + P[i - 1]) / 2, .9) for i, p in enumerate(P)] + [c.lerp((p + P[i - 1]) / 2, .5) for i, p in enumerate(P)]
        # both sides: a body may still be inside out here (cave_models.py turns it)
        if all(sum(tree.ray_cast(p + nor * .02 * e, d)[0] is None for d in ball_ if d.dot(nor) * e > .08) <= .5 for e in (1, -1) for p in S if p.z > low) and max(V[i].z for i in g) > low:
            gone.setdefault(m, set()).add(k)
    for m, ks in gone.items():
        v, f = G[m]; f = [x for k, x in enumerate(f) if k not in ks]; used = sorted({i for g, _ in f for i in g}); at_ = {i: j for j, i in enumerate(used)}
        G[m] = ([v[i] for i in used], [(tuple(at_[i] for i in g), s_) for g, s_ in f])


def export(name):
    pre = f'cave_lair_{name}' if name[-1].isdigit() else f'cave_lair_{name}_01'
    bpy.ops.wm.read_factory_settings(use_empty=True); G.clear(); NOW[0] = name; MODELS[name]()
    if name not in NO_CULL and name not in HOLES:
        turn_out(); cull()
    total = big = 0
    lo, hi = Vector((1e9,) * 3), Vector((-1e9,) * 3)
    for m, (V, F) in G.items():
        d = C[m]; me = bpy.data.meshes.new(pre); me.from_pydata(V, [], [f for f, _ in F])
        me.polygons.foreach_set('use_smooth', [s for _, s in F]); me.validate(); me.update()
        mt = bpy.data.materials.new(m); mt.use_nodes = True; p = mt.node_tree.nodes['Principled BSDF']; col = (*lin(d[0]), 1)
        p.inputs['Base Color'].default_value = col; p.inputs['Roughness'].default_value = .45 if m in ('scale', 'iron') else .9
        if len(d) > 2 and d[2]:
            p.inputs['Emission Color'].default_value = col; p.inputs['Emission Strength'].default_value = d[2]
        if len(d) > 3:
            p.inputs['Alpha'].default_value = d[3]; mt.surface_render_method = 'BLENDED'
        me.materials.append(mt); n = sum(len(f.vertices) - 2 for f in me.polygons); total += n; big = max(big, n)
        for v in V:
            lo = Vector(map(min, lo, v)); hi = Vector(map(max, hi, v))
        bpy.context.scene.collection.objects.link(bpy.data.objects.new(f'{pre}_{m}__{d[1]}', me))
    bpy.ops.export_scene.gltf(filepath=os.path.join(HERE, pre + '.glb'), export_format='GLB', export_yup=True, export_texcoords=False)
    print(f'MODEL {name}: {total} tris, {len(G)} parts, biggest {big}, {[round(v, 1) for v in lo]} .. {[round(v, 1) for v in hi]}')


for name in (sys.argv[2].split(',') if len(sys.argv) > 2 else MODELS):
    export(name)
