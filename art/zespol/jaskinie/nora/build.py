"""Wolfden Hollow (duskwood_den), team models v02: python3 build.py view.json [name,name]
1 unit = 1 stud, Z up, front = -Y (to the room), origin = floor. One mesh per colour: <glb>_<part>__<Roblox material>.
The `vault_*` models are made for one hall from the exported ceiling (view.json: tools/maps/caveview.luau): they stand at
the hall's centre with rot 0 and their Z is the game's y. Change of the terrain = export, build and place again."""
import json, math, os, random, sys
import bpy, bmesh
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '../../miasto/okna'))
from odwroc import closed  # noqa: E402
from sprawdz_belki import judge, pieces  # noqa: E402
pi = math.pi
D = json.load(open(sys.argv[1])); half, st, FL, CE = D['half'], D['step'], D['floor'], D['ceiling']
ROOM = {r['i']: r for r in D['rooms']}
# colour: hex, Roblox material, glow (Neon), alpha
C = {
    'bark': ('#5A4534', 'Wood'), 'bark_d': ('#382B20', 'Wood'), 'bark_l': ('#6E5740', 'Wood'),
    'rock': ('#4C566A', 'Slate'), 'rock_d': ('#2A3040', 'Basalt'), 'rock_l': ('#66728A', 'Slate'),
    'rock_b': ('#443C35', 'Slate'), 'rock_bd': ('#2C2722', 'Basalt'),
    'wolf': ('#3E393C', 'Wood'), 'wolf_l': ('#8890A6', 'Wood'), 'wolf_d': ('#262429', 'Wood'),
    'moon': ('#54648A', 'Slate'), 'moon_g': ('#8FA9DE', 'Neon', .78), 'moon_s': ('#6480B8', 'Neon', .6), 'beam': ('#8FAEE8', 'Neon', .8, .13),
    'fur': ('#5B4838', 'Fabric'), 'fur_d': ('#3A2E27', 'Fabric'), 'fur_l': ('#85705A', 'Fabric'),
    'bone': ('#847B66', 'Limestone'), 'bone_l': ('#9C927A', 'Limestone'), 'bone_d': ('#564D40', 'Limestone'), 'pelt': ('#6E5C46', 'Fabric'), 'bark_x': ('#241A14', 'Wood'), 'hole': ('#0D0C10', 'SmoothPlastic'),
    'plank': ('#5D4630', 'WoodPlanks'), 'iron': ('#2B2D33', 'Metal'), 'canvas': ('#9A8D74', 'Fabric'), 'canvas_d': ('#4B4A48', 'Fabric'),
    'fire': ('#F0621C', 'Neon', 1.5), 'fire_l': ('#FFB347', 'Neon', 1.7), 'lamp': ('#FFB35C', 'Neon', 2.0),
    'comb': ('#A86A1E', 'SmoothPlastic'), 'honey': ('#F0982A', 'Neon', 1.5), 'honey_d': ('#C06F14', 'Neon', 1.0),
    'cap': ('#46505C', 'Sand'), 'stem': ('#77736A', 'Fabric'), 'gill': ('#7FDCE6', 'Neon', 1.7),
    'fern': ('#3F6650', 'Fabric'), 'moss': ('#3C5238', 'Grass'),
    'water': ('#385964', 'Ice'), 'water_l': ('#446670', 'Ice'), 'water_s': ('#52747E', 'Ice'), 'fall': ('#567A86', 'Ice'), 'fall2': ('#567A86', 'Ice'), 'foam': ('#78909A', 'Sand'),
    'leaf': ('#5E4A30', 'Fabric'),
    'coat': ('#58565C', 'Fabric'), 'coat_l': ('#777477', 'Fabric'), 'coat_d': ('#302E33', 'Fabric'), 'eye': ('#FFB23E', 'Neon', 1.2), 'dark': ('#100E12', 'Slate'), 'print': ('#2B211A', 'Mud'),
    'bear': ('#5A412D', 'Fabric'), 'bear_l': ('#745840', 'Fabric'), 'bear_d': ('#2E2118', 'Fabric'), 'mossy': ('#4C6140', 'Grass'),
}
G = {}
NOW = ['']
# close colours share one mesh: model -> {colour: the colour it is drawn with}
_bark = {'bark_l': 'bark'}
MERGE = {
    'camp': {'bark_d': 'bark', 'bark_l': 'bark', 'plank': 'bark', 'fur_d': 'fur', 'fur_l': 'fur', 'canvas_d': 'fur', 'rock_l': 'rock', 'hole': 'iron', 'lamp': 'fire_l'},
    'nest': {'fur_l': 'fur', 'fur_d': 'fur', 'honey_d': 'honey', 'hole': 'bark_x', 'bone': 'pelt'}, 'taproot': {'honey_d': 'honey', 'hole': 'bark_d'},
    'comblet': {'honey_d': 'honey', 'hole': 'comb', 'bark_l': 'bark', 'bark_d': 'bark'}, 'bed': {'bark_l': 'bark', 'bark_d': 'bark', 'hole': 'fur_d', 'fur_l': 'fur'},
    'antlers': {'fur_l': 'fur', 'hole': 'fur_d'}, 'door': {'rock': 'bark_d'}, 'ferns': {'rock': 'moss'}, 'phase_01': _bark, 'phase_02': _bark, 'phase_03': _bark,
    'spring': {'rock': 'rock_b', 'rock_d': 'rock_bd'}, 'fungi_01': {'bark_l': 'stem', 'bark_d': 'bark', 'moss': 'bark'}, 'fungi_02': {'moss': 'stem'},
    'packden': {'bark_l': 'bark', 'rock_l': 'rock', 'hole': 'dark', 'rock_d': 'rock', 'moss': 'rock'}, 'oldbear': {'fern': 'mossy', 'moss': 'mossy', 'honey_d': 'honey', 'hole': 'bear_d', 'bark_l': 'bark', 'leaf': 'bear_l'},
    'litter': {'bone': 'fur_l', 'bark_l': 'leaf'}, 'moonstone': {'bark_l': 'bark'}, 'beast': {}, 'wagon': {'bark_d': 'iron', 'hole': 'iron'},
}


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


def carve(m, inner, pts, cuts, M=None):
    """a convex body with ellipsoids (centre, radii) cut out of it; the walls of the hollows in the colour `inner`"""
    def obj(points):
        b = bmesh.new()
        for p in points:
            b.verts.new(p)
        r = bmesh.ops.convex_hull(b, input=b.verts); bmesh.ops.delete(b, geom=list(set(r['geom_interior'] + r['geom_unused'])), context='VERTS')
        bmesh.ops.recalc_face_normals(b, faces=b.faces); me = bpy.data.meshes.new('t'); b.to_mesh(me); b.free(); o = bpy.data.objects.new('t', me); bpy.context.scene.collection.objects.link(o); return o
    o = obj(pts); L = []
    for c, r in cuts:
        q = obj([(c[0] + math.cos(a) * math.sin(b) * r[0], c[1] + math.sin(a) * math.sin(b) * r[1], c[2] + math.cos(b) * r[2]) for b in (.25, .9, pi / 2, pi - .9, pi - .25) for a in [k * pi / 4 for k in range(8)]])
        d = o.modifiers.new('b', 'BOOLEAN'); d.operation = 'DIFFERENCE'; d.solver = 'EXACT'; d.object = q; L.append(q)
    bpy.context.view_layer.update(); me = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    V = [v.co.copy() for v in me.vertices]; ins = lambda p: any(sum(((p[i] - c[i]) / r[i]) ** 2 for i in range(3)) < 1.04 for c, r in cuts)
    A, B = [], []
    for f in me.polygons:
        (B if all(ins(V[i]) for i in f.vertices) and ins(f.center) else A).append(tuple(f.vertices))
    for t, F in ((m, A), (inner, B)):
        use = sorted({i for f in F for i in f}); n = {v: i for i, v in enumerate(use)}; add(t, [V[i] for i in use], [tuple(n[i] for i in f) for f in F], False, M)
    for q in [o] + L:
        bpy.data.objects.remove(q)


def log(m, a, b, r, seed, n=6, inner='bark_l'):
    """a snapped trunk from a to b, slightly bent, its far end torn into splinters"""
    q = random.Random(seed); a, b = Vector(a), Vector(b); d = b - a; L = d.length; t = d / L; e = t.orthogonal().normalized(); w = t.cross(e)
    tube(m, [a, a + d * .5 + e * q.uniform(-.5, .5), b], [r * .9, r * 1.08, r * .82], n)
    for k in range(4):
        g = 2 * pi * k / 4 + q.uniform(-.4, .4); o = (e * math.cos(g) + w * math.sin(g)) * r * .45
        c = b + o - t * .2; h = q.uniform(.7, 1.9); z = (t + o * .16).normalized()
        add(inner, [c + (e * math.cos(g + j) + w * math.sin(g + j)) * r * .5 for j in (0, 2.1, 4.2)] + [c + z * h], [(0, 1, 3), (1, 2, 3), (2, 0, 3)])


def skull(c, s=1, rz=0, M=None):
    q = at(*c, rz=rz, s=s); q = M @ q if M else q
    ball('bone', (0, 0, .75), (.62, .72, .62), 6, 3, q)
    box('bone', (0, -.45, .28), (.6, .5, .4), q)
    for x in (-.24, .24):
        box('hole', (x, -.66, .72), (.24, .16, .26), q)


def bones(c, n, seed, r=2.5, M=None):
    q = random.Random(seed)
    for _ in range(n):
        a, d, t = q.uniform(0, 6.3), q.uniform(0, r), q.uniform(0, 6.3); L = q.uniform(.7, 1.5)
        x, y = c[0] + math.cos(a) * d, c[1] + math.sin(a) * d
        tube('bone', [(x - math.cos(t) * L, y - math.sin(t) * L, c[2] + .16), (x + math.cos(t) * L, y + math.sin(t) * L, c[2] + .2)], .15, 4, M=M)


def fern(c, s, seed, n=7, m='fern', M=None):
    q = random.Random(seed)
    for k in range(n):
        a = 2 * pi * k / n + q.uniform(-.3, .3); L = s * q.uniform(.8, 1.2); w = s * .17
        d = Vector((math.cos(a), math.sin(a), 0)); e = Vector((-d.y, d.x, 0)); b = Vector(c)
        pts = [b, b + d * L * .45 + Vector((0, 0, L * .62)), b + d * L + Vector((0, 0, L * .45))]
        vs = [pts[0], pts[1] + e * w, pts[1] + Vector((0, 0, .08 * s)), pts[1] - e * w, pts[2]]
        add(m, vs, [(0, 1, 2), (0, 2, 3), (1, 4, 2), (2, 4, 3), (2, 1, 0), (3, 2, 0), (2, 4, 1), (3, 4, 2)], False, M)


def flame(c, s=1, green=False, M=None, seed=0):
    """six ragged tongues of different height, three short bright ones between them low in the fire"""
    a, b = ('gfire', 'gfire_l') if green else ('fire', 'fire_l'); q = random.Random(seed)
    hs = (2.9, 1.5, 2.2, 1.15, 2.5, 1.7) if s > .7 else (2.8, 1.5, 2.1)
    for k, h in enumerate(hs):
        t = 2 * pi * k / len(hs) + q.uniform(-.25, .25); d = .5 * s; h *= q.uniform(.88, 1.12) * s; r = (.26 + .06 * h / s) * s; u, v = math.cos(t), math.sin(t); w = q.choice((-1, 1)) * .2 * s
        tube(a, [(c[0] + u * d * e + w * f * -v, c[1] + v * d * e + w * f * u, c[2] + h * g) for e, f, g in ((.8, 0, 0), (1.3, .4, .22), (1.05, 1.3, .52), (.8, .2, .78), (.95, -1.1, 1))],
             [r * .8, r * 1.15, r * .8, r * .4, .01], 4, False, M)
    for k in range(3 if s > .7 else 0):
        t = 2 * pi * k / 3 - pi / 2 + q.uniform(-.2, .2); u, v = math.cos(t), math.sin(t); h = q.uniform(1, 1.6) * s
        tube(b, [(c[0] + u * d * s, c[1] + v * d * s, c[2] + h * g) for d, g in ((.6, 0), (.92, .28), (.74, .62), (.86, 1))], [.16 * s, .26 * s, .15 * s, .01], 4, False, M)


def campfire(c, s=1, green=False, seed=0, M=None):
    for k in range(8):
        a = 2 * pi * k / 8
        rock('rock_l' if k % 2 else 'rock', (c[0] + math.cos(a) * 1.9 * s, c[1] + math.sin(a) * 1.9 * s, c[2] + .2), (.62 * s, .55 * s, .5 * s), seed + k, 8, M=M)
    for k in range(4):
        a = pi * k / 4 + .3; d = 1.3 * s
        tube('bark_d', [(c[0] - math.cos(a) * d, c[1] - math.sin(a) * d, c[2] + .2), (c[0] + math.cos(a) * d * .4, c[1] + math.sin(a) * d * .4, c[2] + 1.1 * s)], .24 * s, 5, M=M)
    flame((c[0], c[1], c[2] + .4), s, green, M, seed)



# ------------------------------------------------------------------------------------------------------------ roots
def spline(P, k=4):
    P = [Vector(p) for p in P]; Q = [P[0] * 2 - P[1]] + P + [P[-1] * 2 - P[-2]]; out = []
    for i in range(1, len(Q) - 2):
        a, b, c, d = Q[i - 1:i + 3]
        for j in range(k):
            t = j / k
            out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return out + [P[-1]]


def root(m, P, rad, seed=0, n=8, k=3, strands=1, sm='bark_d', M=None, wob=.13, sn=4):
    """a gnarled root along P: knots in the radius, thinner strands twisting round it"""
    q = random.Random(seed); W = spline(P, k); N = len(W); rad = rad if isinstance(rad, (list, tuple)) else [rad, rad]
    R = []
    for i in range(N):
        t = i / (N - 1) * (len(rad) - 1); a = min(int(t), len(rad) - 2); R.append((rad[a] + (rad[a + 1] - rad[a]) * (t - a)) * (1 + q.uniform(-wob, wob)))
    up = None; fr = []
    for i, p in enumerate(W):
        t = (W[min(i + 1, N - 1)] - W[max(i - 1, 0)]).normalized(); up = up or t.orthogonal().normalized()
        u = (up - t * up.dot(t)).normalized(); up = u; fr.append((u, t.cross(u)))
    if n < 6:  # a thin one: plain
        tube(m, W, R, n, M=M); return W
    # fibres twisting along the root: a broad worn back in one of two tones, dark furrows between them
    K = (5 if n > 6 else 4) - (strands == 0); tw = q.choice((-1, 1)) * q.uniform(.1, .2); ph = q.uniform(0, 6.3); wide = [q.uniform(.44, .72) for _ in range(K)]; high = [q.uniform(.9, 1.14) for _ in range(K)]
    tones = (m, 'bark_l', m, 'bark_l', 'bark') if m != 'bark_d' else ('bark_d', 'bark', 'bark_d', 'bark', 'bark_d')
    if m == 'bark_l':
        tones = ('bark_l', 'bark', 'bark_l', 'bark', 'bark_l')
    on = lambda i, a, h: W[i] + (fr[i][0] * math.cos(a) + fr[i][1] * math.sin(a)) * R[i] * h
    lift = lambda i, j: high[j] * (1 + .1 * math.sin(i * .9 + j * 2.1))
    an = lambda i, j, e: ph + tw * i + 2 * pi * (j + e) / K
    for j in range(K):
        l = (j + 1) % K; w = wide[j]
        A = [v for i in range(N) for v in (on(i, an(i, j, 0), lift(i, j)), on(i, an(i, j, w), lift(i, j)))]
        add(tones[j], A, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(N - 1)], True, M)
        B = [v for i in range(N) for v in (on(i, an(i, j, w), lift(i, j)), on(i, an(i, j, (w + 1) / 2), .7), on(i, an(i, j, 1), lift(i, l)))]
        add('bark_d', B, [(3 * i + e, 3 * i + 1 + e, 3 * i + 4 + e, 3 * i + 3 + e) for i in range(N - 1) for e in (0, 1)], False, M)
    for i in (0, N - 1):
        if R[i] > .5:
            c = [on(i, an(i, j, e), lift(i, j)) for j in range(K) for e in (0, wide[j])]; add('bark_d', c, [tuple(range(2 * K))[::1 if i else -1]], False, M)
    return W


def cellat(x, z):
    i, j = int(round((x + half) / st)), int(round((z + half) / st))
    return (FL[j][i], CE[j][i]) if 0 <= i < len(FL) and 0 <= j < len(FL) and FL[j][i] is not False else None


def ceil_at(x, z, cap=70):
    q = [c[1] for dx in (-3, 0, 3) for dz in (-3, 0, 3) if (c := cellat(x + dx, z + dz)) and c[1] < 200]
    return min(max(q), cap) if q else None


FEET = {}
RIBS = []  # the paths of the great roots of the hall being built


def rib(room, start, bearing, r=3, seed=0, foot=None, top=None, post=None):
    """one root of the vault: from `start` (offset from the hall's centre) along the ceiling, down before the wall and
    into the floor in three toes; always outside the core below 15 studs"""
    R = ROOM[room]; q = random.Random(seed); a = math.radians(bearing); core = R['core'] or R['r'] * .62
    d = 0
    while (c := cellat(R['x'] + math.cos(a) * d, R['z'] + math.sin(a) * d)) and c[1] - c[0] > 9:
        d += 1
    f = foot or max(core + r + 3.4, min(core + 9, d - 3))
    F = Vector((math.cos(a) * f, math.sin(a) * f)); S = Vector(start); side = Vector((-math.sin(a), math.cos(a)))
    P = [post + Vector((0, 1, -5)), post] if post else []; n = max(3, int((F - S).length / 15)); amp = q.choice((-1, 1)) * q.uniform(3, 6)
    if post:
        pass  # it grows out of another root
    elif top is not None:
        P.append((S.x, -S.y, top))
    else:  # a thin tip deep in the rock: it comes out of the vault swelling, never cut
        b = S - (F - S).normalized() * 9; P.append((b.x, -b.y, (ceil_at(R['x'] + b.x, R['z'] + b.y) or ceil_at(R['x'] + S.x, R['z'] + S.y)) + r * 2.6))
    for i in range(1 if post else 0, n):
        t = (i + (.45 if top is not None else 0)) / n * .93; p = S + (F - S) * t + side * amp * math.sin(t * pi * 2) * (1 - t * .5)
        c = ceil_at(R['x'] + p.x, R['z'] + p.y)
        if c is None:
            continue
        P.append((p.x, -p.y, c + r * .8 if i == 0 and top is None else c - r * (.25 + .5 * (i % 2)) + q.uniform(-.5, .8)))  # the end is in the rock
    fl = cellat(R['x'] + F.x, R['z'] + F.y)[0]; c = min(P[-1][2], (ceil_at(R['x'] + F.x, R['z'] + F.y) or 30)); inn = F * ((f - 1.2) / f)
    H = max(16.5, c - fl) * .62 + fl
    P += [(inn.x, -inn.y, max(H, fl + 15)), (F.x + side.x * amp * .3, -(F.y + side.y * amp * .3), fl + 7.5), (F.x, -F.y, fl + .8)]
    W = root('bark', P, [r * (.3 if top is None and not post else .7), r * .85, r, r * .95, r * .85, r * 1.0], seed, 7, 2, int(r > 3.3 and room == 2)); RIBS.append((W, r))
    o = F.normalized()
    for k, (u, v) in enumerate(((-6.4, 1.5), (6.4, 1.8), (1.0, 6.0))):  # toes along the wall and into it
        e = F + side * u * r / 3 + o * v; b = F + (e - F) * .45
        tube('bark' if k < 2 else 'bark_d', spline([(F.x, -F.y, fl + 4.6), (b.x, -b.y, fl + 2.1), (e.x, -e.y, fl - 1.8)], 2), [r * .62, r * .6, r * .5, r * .42, r * .2], 5, caps=False)
    FEET.setdefault(room, []).append([round(R['x'] + F.x, 1), round(R['z'] + F.y, 1), round(r * 1.1, 1)])
    return W


def twigs(room, spots, seed):
    """bunches of thin roots out of the ceiling (x, z from the centre): a knot deep in the rock, five bent strands with
    swollen heads and forked tips; the lowest tip stays 14.5 over the floor"""
    q = random.Random(seed); R = ROOM[room]
    for x, z in spots:
        p, r = min(((p, r) for W, r in RIBS for p in W if p.z - (cellat(R['x'] + p.x, R['z'] - p.y) or (99,))[0] > 21), key=lambda v: math.hypot(v[0].x - x, v[0].y + z)); x, z = p.x, -p.y; base = p.z - r * .55
        cs = [ceil_at(R['x'] + x + i, R['z'] + z + j) for i in (-2, 0, 2) for j in (-2, 0, 2)]; cs = [c for c in cs if c]
        if not cs:
            continue
        rock('bark_d', (x, -z, base + .6), (3.0, 2.6, 2.2), seed * 9 + int(x), 11)
        for k in range(4):
            g = 2 * pi * k / 4 + q.uniform(-.4, .4); a, b = x + math.cos(g) * 1.9, z + math.sin(g) * 1.7; c = base; f = cellat(R['x'] + a, R['z'] + b)
            if not f:
                continue
            L = min((13, 6.5, 10, 5, 8.5)[k] * q.uniform(.85, 1.15), c - f[0] - 14.8)
            if L < 2.5:
                continue
            ph, am = q.uniform(0, 6), .1 * L; P = []
            for t in (0, .3, .45, .62, .8, 1):  # .36 = the skin of the ceiling
                u = max(0, (t - .3) / .7); P.append(Vector((a + math.cos(g) * u * L * .16 + math.sin(ph + u * 5) * am * u, -b - math.sin(g) * u * L * .16 + math.cos(ph + u * 4) * am * u, c + 1.6 * (1 - t / .3) if t < .3 else c + .3 - u * L)))
            w = .75 + .05 * L; tube('bark_d' if k % 2 else 'bark', P, [w * h for h in (1, 1.05, .8, .5, .32, .03)], 4, caps=False)
            for i, e in ((3, 1), (4, -1)):
                p = P[i]; v = Vector((math.cos(g + e * 1.3), -math.sin(g + e * 1.3), 0)); h = min(L * .3, p.z - f[0] - 14.6)
                if h > .6:
                    tube('bark_d' if k % 2 else 'bark', [p + Vector((0, 0, .3)), p + v * h * .4 - Vector((0, 0, h * .35)), p + v * h * .5 - Vector((0, 0, h))], [w * .3, w * .2, .02], 3, caps=False)


def crown(room, x, z, rx, rz, deep, seed, arms=6):
    """the underside of a stump in the vault: folds of root running together, so the great roots start in wood"""
    q = random.Random(seed); R = ROOM[room]; c = max(ceil_at(R['x'] + x + i, R['z'] + z + j) or 0 for i in (-6, 0, 6) for j in (-6, 0, 6))
    e = lambda a, r, h: (x + math.cos(a) * rx * r, -z + math.sin(a) * rz * r, c + h)
    lathe('bark_d', [(1.1, 4), (.95, 0), (.62, -deep * .5), (.3, -deep * .8), (.02, -deep * .9)], 10, at(x, -z, c, s=(rx, rz, 1)), wob=.1, seed=seed)
    for k in range(arms):
        a = 2 * pi * k / arms + q.uniform(-.15, .15); t = q.uniform(.25, .7) * q.choice((-1, 1)); h = q.uniform(.85, 1.25)
        root('bark' if k % 3 else 'bark_l', [e(a + t * .05, 1.25, 3), e(a + t * .5, .66, -deep * .55), e(a + t, .34, -deep * .9), e(a + t * 1.5, .16, -deep * 1.12 - h * 2), e(a + t * 1.8, .22, -deep * 1.12 - h * 4.5)], [1.2, 2.1, 1.5, .7, .05], seed + k, 6, 2)


def vault_threshold():
    for k, (s, b, r) in enumerate((((4, 0), 60, 2.6), ((4, 0), 125, 2.8), ((4, 0), 205, 2.6), ((4, 0), 262, 2.8))):
        rib(1, s, b, r, 60 + k, foot=39, top=31)
    twigs(1, ((14, 12), (-16, -14), (20, -22)), 4)


def vault_feeding():
    for k, (s, b, r) in enumerate((((10, -20), 82, 2.8), ((-10, -20), 122, 3.2), ((-10, -20), 186, 3.0), ((-10, -20), 222, 3.4), ((10, -20), 286, 3.0), ((10, -20), 344, 3.2))):
        rib(2, s, b, r, 20 + k, top=44)
    crown(2, 0, -20, 15, 9, 5.5, 26)
    twigs(2, ((-27, -30), (22, 18), (30, -30)), 5)


def vault_bear():
    """the foot of the dead oak breaks through the vault: a hanging bole and its great roots down the walls"""
    c = ceil_at(ROOM[3]['x'], ROOM[3]['z'])
    lathe('bark', [(16, c + 5), (13.5, c - .5), (10, c - 3), (6.8, c - 5.4), (4.2, c - 7), (2.2, c - 8.4), (.1, c - 9.6)], 12, wob=.12, seed=4)
    for k in range(9):  # the folds of the bole
        a = 2 * pi * k / 9; e = lambda r, w=0: (math.cos(a + w) * r, math.sin(a + w) * r)
        tube('bark_d' if k % 2 else 'bark_l', spline([(*e(14.5), c + 3), (*e(10.4, .1), c - 3), (*e(6, .3), c - 6), (*e(2.4 + k % 3, .7), c - 9.4 - k % 3), (*e(3.5 + k % 3, .9), c - 11.4 - k % 4 * .8)], 2), [2, 2, 1.8, 1.6, 1.4, 1.1, .8, .5, .1], 4, caps=False)
    for k, (b, r) in ((k, v) for k, v in enumerate(((46, 3.4), (72, 3.0), (103, 3.6), (133, 3.2), None, (241, 3.4), (296, 3.6), (351, 3.4))) if v):  # none at 182: the old bear lies there (R09)
        a = math.radians(b); rib(3, (math.cos(a) * 8, math.sin(a) * 8), b, r, 40 + k, top=c - 3)
    twigs(3, ((28, 22), (-26, 14), (38, -14)), 6)


HOLE = (244.35 - 180.77, -132.3 + 94.905)  # the hole in the vault of the Moon Chamber, from the hall's centre


def vault_moon():
    hx, hz = HOLE; R = ROOM[4]
    for k, (b, r) in enumerate(((352, 3.4), (28, 3.0), (84, 3.2), (112, 3.0), (184, 3.2), (232, 3.4), (276, 3.6), (302, 3.4))):
        a = math.radians(b); t = math.atan2(math.sin(a) * 60 - hz, math.cos(a) * 60 - hx)
        c = math.atan2(-hz, -hx); u = (t - c + pi) % (2 * pi) - pi  # keep the view of the wolf free: no root before the hole
        t = c + math.copysign(max(abs(u), 1.25 + .12 * (k % 3)), u); s = (hx + math.cos(t) * 25, hz + math.sin(t) * 25)
        W = rib(4, s, b, r, 80 + k, post=first[7].copy() if b in (84, 112) else None); first = W if k == 0 else first  # two branch off the post by the wolf
    twigs(4, ((-20, 22), (-32, -20)), 7)


def vault_wet():
    for k, (b, r) in enumerate(((8, 2.6), (47, 2.8), (74, 2.8), (174, 2.6), (206, 2.4), (252, 2.6), (318, 2.8))):
        a = math.radians(b); rib(5, (math.cos(a) * 14, math.sin(a) * 14), b, r, 120 + k)
    crown(5, 0, 0, 15, 14, 5, 126)
    twigs(5, ((22, 24), (-26, 14), (4, -26)), 8)


def door():
    """a passage grown over with roots: 23 studs clear, 15 high"""
    for s in (-1, 1):
        root('bark', [(s * 17, 1, -3), (s * 14.4, 0, 3), (s * 13.6, -.5, 9), (s * 11, 0, 15.5), (s * 4, 0, 18.6), (-s * 5, 1.4, 19), (-s * 13, 3, 21)], [2.4, 1.9, 1.7, 1.7, 1.5, 1.2, .8], 5 + s, 6, 2, 1)
        root('bark_d', [(s * 20, 2, -3), (s * 17.5, 1.5, 6), (s * 15.5, 1, 14), (s * 9, 2, 20), (0, 3.5, 23)], [1.8, 1.5, 1.4, 1.2, .9], 9 + s, 5, 2, 0)
        tube('bark', spline([(s * 14.4, -.2, 4), (s * 14.2, -3.6, 1.4), (s * 15.6, -6.6, -1.4)], 2), [1.2, 1.1, .9, .6, .2], 6)
        rock('rock', (s * 18.5, .5, .8), (3, 2.6, 3), 11 + s, 11)
    for k in range(7):
        x = -8 + k * 2.7
        tube('bark_l', [(x, 0, 19), (x + .4, -.3, 17.2), (x + (k % 3 - 1), -.4, 15 + k % 2)], [.4, .28, .04], 4)


# ------------------------------------------------------------------------------------------------------ Moon Chamber
def crescent(m, c, r, M, phase=.62, n=9, full=False):
    """a flat crescent (or a full disc) in the XZ plane of M, facing -Y"""
    if full:
        add(m, [c] + [(c[0] + math.cos(2 * pi * k / 14) * r, c[1], c[2] + math.sin(2 * pi * k / 14) * r) for k in range(14)], [(0, 1 + k, 1 + (k + 1) % 14) for k in range(14)], False, M); return
    vs = []
    for k in range(n + 1):
        a = -pi / 2 + pi * k / n; z = math.sin(a) * r; x = math.cos(a) * r
        vs += [(c[0] - x, c[1], c[2] + z), (c[0] - x * (1 - phase), c[1], c[2] + z)]
    add(m, vs, [(2 * k, 2 * k + 1, 2 * k + 3, 2 * k + 2) for k in range(n)], False, M)


def moonstone():
    """a crag 46 wide: the great moonstone in its mouth, roots of the oak round it; the wolf stands on its top (z 19)"""
    for i, (c, s) in enumerate((((-15, 1, 4), (8.5, 8, 10)), ((-23, 5, 2), (7, 7, 8)), ((15.5, 1, 3.6), (8.6, 8, 10)), ((24, 5, 1.4), (7.5, 7, 6.5)), ((0, 9, 7), (19, 8, 11)),
                                ((-7, 4, 16), (10, 7, 3.6)), ((7.5, 4.6, 15.6), (10, 7, 3.4)), ((-10, -7.5, -.4), (4.6, 4, 3)), ((11, -8, -.6), (5, 4, 3)))):
        rock('rock', c, s, 30 + i, 16)
    for i, (c, s) in enumerate((((-11, 5, 11.5), (8, 7, 4.5)), ((12, 5, 11), (8, 7, 4.5)), ((0, 2.6, 7), (10, 5, 9)), ((-18, -5, .6), (4, 3.4, 3.4)), ((19, -5.4, .2), (4.4, 3.6, 3)))):
        rock('rock_d', c, s, 50 + i, 14)
    for i, (c, s) in enumerate((((-15, .5, 13.2), (6.4, 6, 1.6)), ((16, .6, 12.6), (6.4, 6, 1.5)), ((-1, 4, 18.3), (12, 6, 1.2)), ((25, 4, 7.4), (5, 5, 1.2)), ((-24, 4, 9.6), (4.6, 5, 1.2)))):
        rock('rock_l', c, s, 70 + i, 12)
    # the stone: a smooth ball; a crescent lies on it like a shell of light, three craters worn in the light
    o = Vector((0, -5.4, 7.6)); R0 = 7.6; ph = random.Random(3)
    lathe('moon', [(R0 * math.cos(a), R0 * math.sin(a)) for a in [-pi / 2 * .99 + pi * .99 * i / 12 for i in range(13)]], 24, at(*o))
    tilt = math.radians(-24); ct, sn = math.cos(tilt), math.sin(tilt)

    def on(x, z, up):  # a point of the picture (x right, z up) on the ball's front
        x, z = x * ct - z * sn, x * sn + z * ct; y = -math.sqrt(max(0, R0 * R0 - x * x - z * z)); return o + Vector((x, y, z)) * (1 + up / R0)
    vs, fs, n, T = [], [], 26, (0, .015, .25, .5, .75, .985, 1); w = len(T) - 1
    for i in range(n + 1):
        a = -pi / 2 + pi * i / n; z, x = math.sin(a) * 6.9, math.cos(a) * 6.9
        for j in range(w + 1):
            t = T[j]; vs.append(on(-x * (1 - .3 * t) + .1, z, -.25 if j in (0, w) or i in (0, n) else .14))
    fs = [(i * (w + 1) + j, i * (w + 1) + j + 1, (i + 1) * (w + 1) + j + 1, (i + 1) * (w + 1) + j) for i in range(n) for j in range(w)]
    add('moon_g', vs, [tuple(reversed(f)) for f in fs], True)
    n = Vector((.56, -.74, .37)).normalized(); u = Vector((0, 0, 1)).cross(n).normalized(); w = n.cross(u)  # the snuffed frost mark (secret W22) on the dark side: one icicle under a bent arc
    S = lambda a, b, h=.05: o + (n + (u * a + w * b) / R0).normalized() * (R0 + h)
    tube('rock_d', [S(1.75 * math.cos(a), 1.5 * math.sin(a)) for a in [math.radians(-12 + 27 * k) for k in range(8)]], [.06, .13, .17, .17, .17, .16, .12, .05], 4)
    hull('rock_d', [S(-.5, 1.45, h) for h in (-.1, .14)] + [S(.42, 1.5, h) for h in (-.1, .14)] + [S(-.2, .2, .1), S(.24, .3, .1), S(.02, -1.05, .02)])
    for k, P in enumerate(([(-21, 6, 13), (-16.4, -4, 11.4), (-12.4, -10, 6.4), (-11.4, -12, 1), (-14, -14, -2)], [(22, 6, 12), (17, -4, 11.6), (12.6, -9, 7.6), (12, -12.4, 2.4), (15, -14, -2)])):
        root('bark', P, [1.9, 1.7, 1.4, .8], 90 + k, 6, 3, 1)
    for x, y, h, r in ((-12.5, -10, 5.5, 1.1), (-14.8, -9, 3.4, .8), (14.6, -10.4, 6.4, 1.2), (17, -9.4, 3.8, .8), (13, -12, 2.6, .6), (-23.5, -2.5, 6, 1)):  # shards
        hull('moon', [(x + math.cos(t) * r, y + math.sin(t) * r, z) for t in [k * pi / 2.5 for k in range(5)] for z in (-1, h * .7)] + [(x + r * .3, y, h)])


def tuft(m, p, d, L, w):
    p, d = Vector(p), Vector(d).normalized(); tube(m, [p - d * w * .4, p + d * L * .4, p + d * L], [w * .85, w * 1.05, .02], 3, False, caps=False)


def wolf():
    """a howling wolf grown of roots, 26 long, 28 high: side to the hall, head to the moon"""
    W = 'wolf'; sq = Matrix.Diagonal((1, .82, 1, 1))
    tube(W, spline([(12, 0, 11.4), (8.4, 0, 12), (3, 0, 12), (-2, 0, 13.2), (-6, 0, 15), (-8.4, 0, 18), (-9.4, 0, 21), (-10.4, 0, 23.6)], 2),
         [1.4, 2.8, 3.4, 3.1, 2.9, 3.2, 3.9, 4.6, 4.9, 4.7, 4.2, 3.6, 3.1, 2.6, 2.2], 10, M=sq)
    # the head thrown back: skull, muzzle, open jaw, ears laid back
    hull(W, [(-8.6, y, 24.2) for y in (-1.7, 1.7)] + [(-8.8, y, 26.6) for y in (-1.2, 1.2)] + [(-11.2, y, 28.2) for y in (-1.4, 1.4)] + [(-12.8, y, 26) for y in (-1.6, 1.6)] + [(-12, y, 23) for y in (-1.5, 1.5)] + [(-10, 0, 22)])
    up = Vector((-.62, 0, .78)); X = lambda t, h, y: tuple(Vector((-11.6, y, 26.4)) + up * t + Vector((.78, 0, .62)) * h)  # t along the muzzle, h over it
    hull(W, [X(t, h, s * y) for s in (-1, 1) for t, h, y in ((-1, 1.7, 1.3), (-1, .1, 1.5), (3, 1.35, 1), (6.9, 1.0, .72), (7.1, -.25, .74), (3, -.1, 1.05))])
    J = lambda t, h, y: tuple(Vector((-12.2, y, 25)) + Vector((-.8, 0, .6)) * t + Vector((.6, 0, .8)) * h)  # the lower jaw
    hull(W, [J(t, h, s * y) for s in (-1, 1) for t, h, y in ((-1.4, .8, 1.3), (-1.2, -1, 1.2), (3, -.9, .85), (5.2, -.5, .55), (5.4, .35, .58), (2, .7, .95))])
    ball('wolf_d', X(7.2, .7, 0), (.75, .7, .6), 6, 4)
    hull('hole', [X(0, 0, y) for y in (-.9, .9)] + [X(3.8, -.2, y) for y in (-.6, .6)] + [J(3.4, .5, y) for y in (-.6, .6)])
    for s in (-1, 1):
        hull(W, [(-8.6, s * .5, 26.2), (-10.6, s * 1, 27.6), (-9.2, s * 2, 26.2), (-9.4, s * 1.1, 25.8), (-5.6, s * 2.3, 30.2)])
        hull('moon_g', [X(.4, 1.1, s * 1.42), X(1.9, 1.2, s * 1.3), X(1.2, .72, s * 1.44), X(1.2, 1.5, s * 1.25)])
        for t in (6.3, 4.6):
            tuft('bone', X(t, 0, s * .5), (-.78, 0, -.62), 1.15, .26)
        for t in (4.8, 3.4):
            tuft('bone', J(t, .3, s * .4), (.48, 0, .88), 1.05, .24)
    for s, dx in ((-1, 0), (1, 1.6)):  # legs run out into roots over the crag
        y = s * 2.1
        tube(W, spline([(-5.4 + dx, y, 14), (-6 + dx, y * 1.1, 9.4), (-5.2 + dx, y * 1.1, 5), (-6.4 + dx, y * 1.1, 1)], 2), [2.9, 2.8, 2.3, 1.9, 1.7, 1.4, 1.7], 7)
        tube(W, spline([(9.4 - dx * 1.6, y * .9, 12), (6.2 - dx * 1.6, y * 1.2, 7.6), (11.4 - dx * 1.6, y * 1.1, 4.8), (9.8 - dx * 1.6, y * 1.1, 1)], 2), [3.2, 3.5, 3.0, 2.1, 1.5, 1.35, 1.6], 7)
        for bx in (-6.4 + dx, 9.2 - dx * 1.6):
            for k, a in enumerate((2.5, 3.3, 4.3 if s < 0 else 1.6, .2)):
                L = 3.4 + k % 2 * 1.6; e = (math.cos(a) * L, math.sin(a) * L)
                tube('wolf_l' if k % 2 else W, [(bx, y * 1.1, 1.6), (bx + e[0] * .5, y * 1.1 + e[1] * .5, .8), (bx + e[0], y * 1.1 + e[1], -1)], [.95, .6, .15], 5)
    tube(W, spline([(11.6, 0, 11.8), (15, 0, 10), (17, 0, 6), (19.8, 0, 2.6)], 2), [1.2, 1.8, 2.2, 2.4, 2.0, 1.2, .05], 7)
    # the twisted strands of the root over the body
    q = random.Random(12)
    for k in range(9):
        s = -1 if k < 7 else 1; h = -.9 + (k % 7) * .32; ph = q.uniform(-.2, .2); P = []
        for x, z, r in ((11, 11.6, 2.8), (7, 12, 3.3), (2.5, 12.1, 3.0), (-2, 13.3, 3.8), (-5.8, 15, 4.7), (-8.2, 18, 4.3), (-9.4, 21, 3)):
            a = h + ph + .25 * math.sin(x * .5 + k); P.append((x, s * math.cos(a) * r * .84, z + math.sin(a) * r))
        tube('wolf_l' if k % 2 else 'wolf_d', spline(P, 2), [.2, .4, .5, .42, .5, .45, .5, .5, .45, .4, .35, .3, .1], 4)
    for k in range(26):  # the mane down the neck and the back, the bristle of the chest
        t = q.random(); side = q.uniform(-1.1, 1.1); c = Vector((-9.6 + 4.6 * t, 0, 22 - 7 * t)); w = 2.7 + 1.7 * t; o = Vector((.84 * math.cos(side), .84 * math.sin(side), .5 * math.cos(side)))
        tuft('wolf_l' if k % 3 == 0 else 'wolf_d', c + o * w * .92, (.75, side * .5, -.35), q.uniform(2, 3.4), .95)
    for k in range(12):
        t = k / 11; tuft('wolf_d' if k % 2 else 'wolf_l', (-11 - .8 * math.sin(t * pi), q.uniform(-1.6, 1.6), 21.4 - t * 7), (-.45, q.uniform(-.3, .3), -.9), q.uniform(2, 3.2), .75)
    for k in range(7):
        tuft('wolf_d', (14 + k * .8, q.uniform(-1, 1), 10.4 - k * 1.1), (.5, q.uniform(-.4, .4), -.6), 2.6, .7)


def beam():
    """the shaft of moonlight through the hole (z 58) to the stone: three thin cones, motes"""
    for r0, r1, dx in ((12.6, 15, 0), (8.6, 10, 1.5), (4.4, 5.4, -1)):
        n = 28; vs = [(math.cos(2 * pi * j / n) * r + dx * t, math.sin(2 * pi * j / n) * r * .9 + t * 0, z) for r, z, t in ((r1, 2, 1), (r0, 88, 0)) for j in range(n)]
        add('beam', vs, [(j, (j + 1) % n, n + (j + 1) % n, n + j) for j in range(n)], True)
    q = random.Random(2)
    for _ in range(26):
        a, d, z = q.uniform(0, 6.3), q.uniform(3, 12), q.uniform(16, 50); w = q.uniform(.12, .26); x, y = math.cos(a) * d, math.sin(a) * d
        hull('moon_g', [(x, y, z + w * 1.6), (x, y, z - w * 1.6), (x + w, y, z), (x - w, y, z), (x, y + w, z), (x, y - w, z)])


def phase(v):
    """a low split boulder, 12 wide and 7-8 high, with a phase of the moon worn into its larger half: thin, half, nearly full"""
    q = random.Random(v + 4); big, small = (
        ([(-5.6, -2.5), (-6.1, 1.4), (-4.4, 5.2), (-1.4, 7.1), (1.5, 6.2), (2.2, -2.5)], [(2.7, -2.5), (2.1, 4.9), (4.0, 4.5), (5.8, 1.4), (5.4, -2.5)]),
        ([(-3.4, -2.5), (-2.4, 4.6), (.8, 6.6), (4.2, 5.2), (6.4, 1.6), (5.8, -2.5)], [(-3.9, -2.5), (-3.0, 4.0), (-5.0, 3.4), (-6.6, .6), (-6, -2.5)]),
        ([(-6.4, -2.5), (-6.0, 2.6), (-3.2, 6.6), (.2, 7.9), (2.6, 5.0), (3.4, -2.5)], [(3.9, -2.5), (3.2, 4.2), (4.8, 3.0), (6.4, .2), (6, -2.5)]))[v]
    f = lambda z: -2.2 + z * .24  # the face leans back
    for P, M in ((big, at(ry=(-3, 4, -5)[v])), (small, at((.5, -.5, .6)[v], .3, -.5, ry=(9, -10, 12)[v], rz=(-6, 7, -9)[v]))):
        c = sum(p[0] for p in P) / len(P)
        hull('rock', [(x, f(z), z) for x, z in P] + [(c + (x - c) * 1.1 + q.uniform(-.3, .3), f(z) + 2.2, z * .96) for x, z in P] + [(c + (x - c) * .8, f(z) + 5.2, z * .72) for x, z in P], M)
    c, r = ((-1.7, 2.9), (1.5, 2.7), (-1.6, 3.6))[v], (2.3, 2.3, 2.6)[v]; M = at(ry=(-3, 4, -5)[v]) @ at(c[0], f(c[1]), c[1], rx=-13.5)
    crescent('moon_s', (0, -.1, 0), r, M @ at(ry=(28, -18, 12)[v]), (.42, 1.0, 1.55)[v], 12)
    for s, z in ((-1, -.4), (1, -.2)):
        rock('rock_d', (s * 6, -1.4, z), (2, 1.5, 1.4), v * 3 + s + 5, 9)
    root('bark', [(-7, 2.4, -1), (-5.6, -2.6, .8), (-.6, -3, .5), (4.6, -2.6, 1.6), (6.6, .6, 2.6)], [.8, .75, .65, .5, .2], v, 5, 2, 0)


def antlers():
    """a heap of shed antlers and furs the werewolves drag to the stone"""
    rock('fur_d', (0, .5, -.1), (6, 3.6, 1.6), 3, 13); rock('fur', (-2, -.4, .7), (3.2, 2.4, 1.1), 5, 12); rock('fur_l', (2.4, .4, .7), (2.8, 2, 1), 6, 12)
    q = random.Random(5)
    for k in range(5):
        M = at(-3.8 + k * 1.9, q.uniform(-1, 1.6), .7, rz=q.uniform(-70, 70), rx=q.uniform(-30, 20), ry=q.uniform(-40, 40), s=q.uniform(.9, 1.35))
        tube('bone', spline([(0, 0, 0), (.6, 0, 2), (2.2, 0, 3.6), (2.6, 0, 5.8)], 2), [.36, .33, .3, .27, .22, .16, .03], 4, M=M)
        for z, x, e in ((1.4, .4, (-1.2, 2.8)), (2.9, 1.5, (.4, 5)), (3.8, 2.3, (4.2, 4.6))):
            tube('bone', [(x, 0, z), ((x + e[0]) / 2 + .1, .2, (z + e[1]) / 2 - .2), (e[0], .3, e[1])], [.24, .19, .02], 3, M=M)
    skull((-6, -1.6, 0), 1.2, 20); skull((5.6, -2, 0), 1, -30)


# --------------------------------------------------------------------------------------------------------- Great Den
def comb(c, w, h, seed, M=None, cells=True):
    """a hanging tongue of honeycomb, facing -Y: a waxen slab, cells full of honey, drops at the hem"""
    q = random.Random(seed); M2 = at(*c); M2 = M @ M2 if M else M2
    prof = lambda t: w * (1 - .1 * t) * math.sqrt(max(0, 1 - max(0, (t - .45) / .55) ** 2))
    zs = [k / 6 for k in range(7)]
    vs = [(sx * max(prof(t), .15), y, -t * h) for t in zs for sx, y in ((-1, 0), (-.8, -.7), (.8, -.7), (1, 0), (.8, .5), (-.8, .5))]
    add('comb', vs, [(i * 6 + j, i * 6 + (j + 1) % 6, i * 6 + 6 + (j + 1) % 6, i * 6 + 6 + j) for i in range(6) for j in range(6)] + [tuple(range(36, 42))], False, M2)
    a = max(.62, w / 5); row = 0; z = -a * 1.2
    while cells and -z < h * .93:
        n = int(prof(-z / h) * .84 / (a * .9)); off = (row % 2) * a * .9
        for k in range(-n, n + 1):
            x = k * a * 1.8 + off
            if abs(x) + a * .7 > prof(-z / h) * .86:
                continue
            m = 'honey' if q.random() < .6 else ('honey_d' if q.random() < .6 else 'hole')
            add(m, [(x + math.cos(pi / 6 + j * pi / 3) * a * .82, -.76, z + math.sin(pi / 6 + j * pi / 3) * a * .82) for j in range(6)], [(0, 1, 2, 3, 4, 5)], False, M2)
        row += 1; z -= a * 1.56
    for k in range(2):
        x = q.uniform(-.4, .4) * w; L = q.uniform(1, 2.6); z0 = -h * .92
        tube('honey', [(x, -.35, z0 + .6), (x, -.35, z0 - L * .7), (x, -.35, z0 - L), (x, -.35, z0 - L - .35)], [.34, .09, .3, .03], 5, M=M2)


def nest():
    """the bears' nest: a bowl of torn trunks 34 wide before a hollow bole 26 high, its heart full of glowing combs"""
    # the hollow bole: a broken shell of thick staves
    q = random.Random(8); n = 11
    for k in range(n):
        a = math.radians(-26 + 232 * k / (n - 1)); x, y = math.cos(a) * 12.5, 9 + math.sin(a) * 7; h = 25 + q.uniform(-3, 3) - (4 if k in (0, n - 1) else 0)
        root('bark', [(x * 1.28, y - 1, -3), (x * 1.04, y, 4), (x, y, 12), (x * .92, y, 19), (x * 1.06, y + .6, h)], [3.4, 2.9, 2.7, 2.6, 2.2], 200 + k, 6, 2, 0)
    N, K = 15, 7  # the hollow behind the combs: folds of dark bark, closed over the head
    def wall(u, v):
        a = math.radians(-14 + 208 * u); g = 1 + .1 * math.sin(u * 31 + v * 2.2) + .05 * math.sin(u * 13 - v * 7); d = g * (1 if v < .72 else 1 - (v - .72) * 2.2); return (math.cos(a) * 11.4 * d, 8.6 + math.sin(a) * 6.2 * d, -2 + 28 * v + 1.2 * math.sin(u * 17))
    vs = [wall(i / N, j / K) for j in range(K + 1) for i in range(N + 1)]
    add('bark_x', vs, [(j * (N + 1) + i, (j + 1) * (N + 1) + i, (j + 1) * (N + 1) + i + 1, j * (N + 1) + i + 1) for j in range(K) for i in range(N)], False)
    add('bark_x', vs, [(j * (N + 1) + i + 1, (j + 1) * (N + 1) + i + 1, (j + 1) * (N + 1) + i, j * (N + 1) + i) for j in range(K) for i in range(N)], False)
    for s in (-1, 1):  # the brow over the mouth
        root('bark', [(s * 15, 5, 14), (s * 11, 3.4, 20), (s * 4, 3.4, 24), (-s * 5, 4.6, 26)], [2.2, 2.2, 1.9, 1.2], 230 + s, 7, 2, 1)
    for i, (x, y, z, w, h) in enumerate(((0, 6, 23.5, 3.8, 15.5), (-5.8, 7, 22.5, 2.7, 12.5), (5.8, 7, 22.5, 2.8, 11), (-9, 8, 20, 1.9, 8.5), (9.2, 8, 20, 2, 9.5))):
        comb((x, y, z), w, h, i + 2)
    # honey over the lip into the nest
    for x, z in ((-3, 5.6), (1.8, 6.4), (5, 5)):
        rock('honey_d', (x * 1.5, 3.4, 2.2), (2.2, 1.4, .7), int(z * 10), 11)
    # the bowl: five courses of snapped trunks, lower only in the middle, flaring outwards
    for lay in range(5):
        m = 7 if lay % 2 else 6
        for k in range(m):
            t = (k + .5) / m; a = math.radians(184 + 172 * t); off = abs(math.degrees(a) - 270)
            if lay > 2 and off < (15 if lay == 3 else 29):
                continue
            rx, ry = 14.4 + lay * .55, 8.6 + lay * .42; r = q.uniform(.95, 1.25); L = q.uniform(4.6, 6.2)
            c = Vector((math.cos(a) * rx, 3 + math.sin(a) * ry, .5 + lay * 1.85 - (.5 if off < 30 else 0))); d = Vector((-math.sin(a), math.cos(a) * .62, q.uniform(-.13, .13))).normalized() * (1 if q.random() < .5 else -1)
            log(('bark', 'bark_l', 'bark_d')[(k + lay * 2) % 3], c - d * L, c + d * L, r, 500 + lay * 9 + k, 6, 'bark_l' if (k + lay * 2) % 3 != 1 else 'bark')
    for i, (a, b, r) in enumerate((((-9, -3.4, 3.2), (-22.6, -6.6, 10.6), 1.15), ((-12, 2, 5), (-23.4, 1.4, 15.4), 1.0), ((9, -3.6, 3), (21.6, -7, 11.8), 1.2), ((12, 1.6, 5.2), (24, 1, 13.6), .95), ((13, -2.6, 6), (18.4, -8.4, 15), .8), ((-11, -4, 5.4), (-16.4, -9.2, 13), .75))):
        log(('bark_l', 'bark_d', 'bark')[i % 3], a, b, r, 560 + i, 6, 'bark_l' if i % 3 else 'bark'); a, b = Vector(a), Vector(b); p = a + (b - a) * .68  # a snapped branch
        tube('bark_d', [p, p + Vector((.8 * (1 if a.x > 0 else -1), -.4, 1.9)), p + Vector((1.6 * (1 if a.x > 0 else -1), -.9, 2.8))], [r * .42, r * .3, .05], 4)
    for i, (c, s, m) in enumerate((((0, 1.4, 1.6), (12.6, 7.4, 2.2), 'fur_d'), ((-5, .6, 3.2), (5.8, 4, 1.4), 'fur'), ((5.4, 1.2, 3.2), (5.6, 4.2, 1.4), 'fur'))):
        rock(m, c, s, 300 + i, 15)
    # a pale pelt thrown over the lip: from the bed, over the trunks, down the front with a ragged hem
    def pelt(x0, wide, pts, seed, n=8):
        g = random.Random(seed); P = spline(pts, 2); K = len(P) - 1; hem = [g.uniform(-.2, .9) for i in range(n + 1)]
        def f(u, v, up=0, grow=1):
            k = min(K, int(round(v * K))); p = P[k]; e = (1, .92, .86, .82, .8, .82, .88, 1.0, 1.02, .94, .84, .74)[min(11, int(v * 11.99))]  # legs before and behind, a narrow waist
            return Vector((x0 + (u - .5) * wide * e * grow * (1 + .12 * math.sin(v * 9 + u * 5)) + 1.3 * math.sin(v * 3.2 + seed), p.y - .5 * math.sin(u * 13 + v * 4) - up, p.z + .42 * math.sin(u * 11 + seed + v * 3) + up * .6 - (hem[int(round(u * n))] * grow if v > .99 else 0)))
        sheet('pelt', f, n, K, off=.25)
        for k in range(int(wide * 3)):  # the fringe: hem and flanks
            if k % 2:
                u = g.random(); c = f(u, 1); d = Vector(((u - .5) * .8, -.12, -1))
            else:
                u = g.choice((0, 1)); c = f(u, g.uniform(.45, .98)); d = Vector((u * 2 - 1, -.2, -.9))
            tuft('pelt', c, d, g.uniform(.4, 1.0), g.uniform(.4, .65))
        for k in range(int(wide * 1.6)):  # locks lying on the pelt
            c = f(g.uniform(.12, .88), g.uniform(.45, .92), .12); tuft('pelt', c, (g.uniform(-.25, .25), -.16, -1), g.uniform(.8, 1.5), g.uniform(.3, .45))
    pelt(-3.4, 6.6, [(0, 1.6, 4.6), (0, -2.6, 4.9), (0, -5.4, 6.9), (0, -8.2, 6.6), (0, -9.0, 4.2), (0, -9.2, 1.9)], 3)
    pelt(8.8, 5.4, [(0, 1.4, 7.2), (0, -1.6, 9.8), (0, -4.6, 10.2), (0, -7.6, 9), (0, -8.4, 6.6)], 6, 6)
    skull((-11, -7.6, 0), 1.3, 20); bones((9, -8, -.2), 4, 3, 2)


def taproot():
    """bark and buttress roots round the taproot (the rock pillar of the terrain), 34 high; combs under its arm"""
    for k in range(11):
        a = 2 * pi * k / 11; e = lambda r, w=0: (math.cos(a + w) * r, math.sin(a + w) * r)
        if math.sin(a) < -.1:  # the hall's side: free floor, the roots start over the head
            root('bark', [(*e(5, .1), 15), (*e(6.2), 19), (*e(8.4, -.1), 28), (*e(13, -.2), 38)], [1.4, 2.2, 2.4, 2.2], 400 + k, 6, 2, 0); continue
        root('bark', [(*e(12.5 if k % 2 else 10.4, .22), -2.5), (*e(9.4, .16), 2), (*e(7.6, .06), 9), (*e(7.2), 18), (*e(8.6, -.1), 27), (*e(13, -.2), 38)], [1.2, 2.2, 2.6, 2.5, 2.4, 2.2], 400 + k, 6, 2, 0)
    comb((1.8, -8.6, 24), 2.4, 8, 9); comb((-3.4, -8, 23), 1.7, 5.4, 10)


def comblet():
    """two small combs on a stub of root: the scent that leads the bears on"""
    root('bark', [(-7, 5, 15.5), (-3, 0, 14.6), (2, -1, 14), (5.5, .4, 14.6), (8.6, 3, 17), (9.6, 5, 20)], [1.6, 1.5, 1.3, 1, .6, .15], 6, 7, 2, 1)
    comb((-1.2, -.6, 14), 1.7, 5.6, 21); comb((2.4, -.2, 13.8), 1.2, 3.8, 22)


def bed():
    """a lair of branches and furs, 15 x 10"""
    q = random.Random(6)
    for k in range(18):
        a = 2 * pi * k / 18; d = Vector((-math.sin(a), math.cos(a) * .68, 0)) * q.uniform(2, 3.4); c = Vector((math.cos(a) * 6.6, math.sin(a) * 4.4, .4 + k % 3 * .55))
        tube(('bark', 'bark_d', 'bark_l')[k % 3], [c - d, c + Vector((0, 0, .3)), c + d + Vector((0, 0, q.uniform(-.3, .9)))], [.42, .4, .12], 5)
    rock('fur_d', (0, 0, .4), (6.2, 4, 1.2), 2, 15); rock('fur', (-1.6, .3, 1.1), (3.4, 2.6, .8), 3, 12); rock('fur_l', (2.4, -.6, 1), (2.6, 1.8, .8), 4, 12)
    skull((6.8, -3.8, 0), 1, -25); bones((-6, -4.4, 0), 3, 2, 1.4)


# ------------------------------------------------------------------------------------------------------ Feeding Pit
def blade(P, w, d, seed, cracks=2):
    """a rib: a curved blade w wide along the spine and d thick: pale worn back, darker edges, dark hollow inside, torn ends, cracks"""
    q = random.Random(seed); P = [Vector(p) for p in P]; N = len(P); V = []
    for i, p in enumerate(P):
        t = (P[min(i + 1, N - 1)] - P[max(i - 1, 0)]).normalized(); u = (Vector((1, 0, 0)) - t * t.x).normalized(); o = t.cross(u)
        if o.y * (p.y - .5) < 0:
            o = -o
        e = i / (N - 1); k = w * (.72 + .5 * math.sin(pi * min(1, e * 1.15)) - .35 * e) * q.uniform(.9, 1.1); h = d * (1.1 - .45 * e)
        V.append([p - u * k * .5 + o * h * .1, p - u * k * .2 + o * h * .5, p + u * k * .26 + o * h * .46, p + u * k * .5 + o * h * .05, p + u * k * .3 - o * h * .5, p - u * k * .3 - o * h * .5])
    side = 1 if P[-1].y > .5 else -1
    for m, js in (('bone_l', (1,)), ('bone', (0, 2)), ('bone_d', (3, 4, 5))):
        add(m, [v for r in V for v in r], [(6 * i + j, 6 * i + (j + 1) % 6, 6 * i + 6 + (j + 1) % 6, 6 * i + 6 + j)[::side] for i in range(N - 1) for j in js], False)
    for r, g in ((V[0], -1), (V[-1], 1)):  # splinters at the ends
        t = (P[1] - P[0]).normalized() * -1 if g < 0 else (P[-1] - P[-2]).normalized()
        add('bone_d', r, [tuple(range(6)), tuple(range(5, -1, -1))]); add('bone', [r[1], r[2], r[4], (r[1] + r[4]) / 2 + t * q.uniform(.5, 1.1)], [(0, 1, 3), (1, 2, 3), (2, 0, 3), (0, 3, 1), (1, 3, 2), (2, 3, 0)])
    for _ in range(cracks):  # a crack runs across the back
        i = q.randrange(1, N - 1); a, b = V[i][1], V[i][2]; t = (P[i + 1] - P[i]) * q.uniform(.1, .6); o = ((a + b) / 2 - P[i]).normalized() * .05; f = (P[i + 1] - P[i]).normalized() * .2; u = (b - a) * .15
        add('bone_d', [a - u + t + o, a + (b - a) * .45 + t + f * 2.4 + o, b + u + t - f + o, a + (b - a) * .5 + t + f * .6 + o], [(0, 1, 2, 3), (3, 2, 1, 0)])


def beast():
    """the clean skeleton of an ancient beast along the wall: skull with tusks, 40 long, ribs 15 high; old and cracked"""
    q = random.Random(9); S = spline([(-15.6, 1.6, 6.4), (-12.4, .8, 9.6), (-8, 0, 13), (-2, .4, 15), (5, .6, 14.6), (12, .8, 11.4), (18, 0, 6.4), (23, -1, 2)], 3); N = len(S)
    tube('bone_d', S, [.8] * (N - 6) + [.5, .4, .3, .25, .15, .08], 4, False)  # what is left between the vertebrae
    for i in range(N - 1):
        p, t = S[i], (S[i + 1] - S[i]); L = t.length; t = t / L; f = 1 if i < N - 7 else max(.28, (N - 1 - i) / 7); up = (Vector((0, 0, 1)) - t * t.z).normalized(); e = Vector((0, 1, 0)); c = p + t * L * .5 + up * q.uniform(-.15, .15)
        hull('bone', [c + t * a * L * .41 + (up * math.cos(g) + e * math.sin(g)) * 1.12 * f * k for a, k in ((-1, 1.08), (1, .88)) for g in [2 * pi * j / 6 for j in range(6)]])
        h = (2.9 if 3 < i < 13 else 2.1) * f * (q.choice((.35, .5)) if i in (5, 10, 14) else q.uniform(.85, 1.1)); b = c + up * .8 * f; l = t * .72 * f; v = e * .26 * f; tip = b + (up * .9 + t * .45) * h
        add('bone', [b - l - v, b + l - v, b + l + v, b - l + v, tip - l * .7, tip + l * .5], [(0, 1, 5, 4), (2, 3, 4, 5), (1, 2, 5), (3, 0, 4)]); add('bone_l', [tip - l * .7 - v * .7, tip + l * .5 - v * .7, tip + l * .5 + v * .7, tip - l * .7 + v * .7, tip + up * .3], [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)])
    for k in range(7):
        p = S[6 + int(k * 1.45)]; w = 6.6 - abs(k - 2.5) * .75
        for s in (-1, 1):
            zf = p.z + 1.6; P = spline([p + Vector((0, s * .7, -.2)), p + Vector((.4, s * w * .75, -zf * .1)), p + Vector((1 + k * .2, s * w, -zf * .5)), p + Vector((1.4 + k * .3, s * w * .55, -zf))], 3)
            wd = 1.75 - abs(k - 3) * .12
            if (k, s) in ((4, -1), (6, 1)):  # snapped short
                blade(P[:5], wd, .95, 70 + k); continue
            if (k, s) in ((1, -1), (5, -1), (2, 1)):  # a piece has fallen out
                g = 5 if k != 5 else 4; blade(P[:g], wd, .95, 80 + k, 1); blade([v + Vector((.35, 0, 0)) for v in P[g + 1:]], wd * .9, .85, 90 + k, 1); continue
            blade(P, wd, .95, 60 + k * 2 + (s > 0))
    for c, a in (((3.4, -7.6, .35), .5), ((10.4, -6.6, .35), -.9)):  # the fallen pieces on the ground
        d = Vector((math.cos(a), math.sin(a), 0)) * 2.4; c = Vector(c); blade([c - d, c + Vector((0, 0, .5)), c + d], 1.1, .6, int(c.x), 1)
    # the skull of a giant bear, seen half from the side: a long wedge of a muzzle, deep sockets, jaws ajar with fangs
    M = at(-18, .4, .9, rz=-46, ry=-3); sy = lambda P: [(s * x, y, z) for s in (-1, 1) for x, y, z in P]
    carve('bone', 'hole', sy(((1.6, 5.4, 2.4), (3.0, 3.6, 2.2), (3.1, 3.4, 5.4), (1.4, 5.8, 6.2), (.6, 3.4, 9.2), (2.0, 1.4, 8.7), (2.7, .1, 7.5), (1.7, -1.7, 7.4), (2.0, -2.8, 5.6), (2.5, -2.6, 3.0), (2.9, .6, 2.2))),
          [((s * 3.0, -1.0, 5.2), (1.7, 1.55, 1.75)) for s in (-1, 1)], M)
    hull('bone', sy(((1.6, -2.2, 5.5), (2.3, -2.0, 2.7), (.8, -10.2, 4.5), (1.4, -11.0, 2.4), (1.55, -9.4, 2.3), (.8, -5.6, 4.9))), M)  # the muzzle
    hull('bone_l', sy(((.4, 5.4, 7.6), (.25, 3.4, 9.75), (1.0, -1.5, 7.55), (.9, 1.2, 8.9), (.3, 0, 9.2))), M)  # the dome of the brow and its crest
    hull('bone_l', sy(((.9, -1.7, 7.2), (.75, -3.6, 5.5), (.45, -9.6, 4.7), (.7, -4, 5.0), (1.2, -1.6, 5.6))), M)  # the worn back of the nose, a clear step under the brow
    hull('hole', sy(((.12, -9.6, 4.85), (.62, -10.5, 4.35), (.55, -11.1, 3.3), (.5, -10.2, 3.3))), M)  # one nose opening, cut slanting
    hull('bone', sy(((.35, 3.6, .4), (2.2, 3.4, 1.7), (2.4, 2.2, .1), (1.2, -9.8, -.35), (1.0, -10.1, .6), (1.7, -4, -.6), (1.9, -3.4, .7))), M)  # the lower jaw, its tip dropped
    for s in (-1, 1):
        hull('bone', [(s * x, y, z) for x, y, z in ((2.1, 3.6, .3), (2.8, 3.6, .3), (2.1, 1.4, .3), (2.8, 1.4, .3), (2.5, 3.6, 3.2), (3.0, 3.4, 3.2), (2.5, 2.2, 3.2), (3.0, 2.2, 3.2))], M)  # the jaw joins the skull
        tube('bone_l', spline([(s * 2.35, -3.0, 3.6), (s * 3.35, -1.2, 2.95), (s * 3.75, 1.2, 3.1), (s * 3.0, 3.7, 3.7)], 2), [.32, .5, .56, .52, .46, .4, .3], 5, M=M)  # the cheekbone, close to the skull
        tube('bone_l', [(s * 1.35, -10.1, 2.9), (s * 1.65, -10.7, 1.2), (s * 1.5, -10.3, -.9)], [.62, .48, .03], 5, M=M, caps=False); tube('bone_l', [(s * 1.0, -9.4, .2), (s * 1.3, -9.8, 1.6), (s * 1.25, -9.3, 2.9)], [.46, .34, .03], 5, M=M, caps=False)  # fangs
        for k in range(5):
            x = 1.55 + k * .16; y = -8.2 + k * 1.35; tuft('bone_l', M @ Vector((s * x, y, 2.55)), M.to_3x3() @ Vector((0, 0, -1)), .95 + k * .1, .42)
            if k < 4:
                tuft('bone_l', M @ Vector((s * (x - .15), y + .7, .5)), M.to_3x3() @ Vector((0, 0, 1)), .75, .36)
    for X in ([(-2.0, .4, 7.9), (-1.7, 1.3, 8.75), (-1.45, .9, 8.65), (-1.0, 2.2, 9.1), (-.9, 1.8, 9.1), (-1.3, .4, 8.4), (-1.65, .8, 8.45)],):  # a crack over the brow
        add('bone_d', [M @ (Vector(v) + Vector((0, -.25, .12))) for v in X], [tuple(range(7)), tuple(range(6, -1, -1))])
    for i, (c, s) in enumerate((((4, 6, -.6), (16, 5, 2.6)), ((-15, 3, -.8), (8, 5, 1.8)))):
        rock('leaf', c, s, 20 + i, 14)
    bones((8, -5.4, .1), 7, 5, 3); skull((14, -5, 0), 1.2, 15)


def wheel(M, r=2.9, broken=False):
    n = 12; a0 = 3 if broken else 0
    P = [(math.cos(2 * pi * k / n) * r, 0, math.sin(2 * pi * k / n) * r) for k in range(a0, n + 1)]
    tube('bark_l', P, .34, 4, False, M=M); tube('iron', [(x * 1.1, y, z * 1.1) for x, y, z in P], .14, 3, False, M=M)
    cyl('plank', (0, .5, 0), .7, 1, 8, M=M, rot=(90, 0, 0))
    for k in range(7):
        a = 2 * pi * k / 7 + .2
        if not broken or a > 1.6:
            tube('plank', [(0, 0, 0), (math.cos(a) * r, 0, math.sin(a) * r)], .19, 4, False, M=M)


def wagon():
    """the hunters' wagon dragged into the den: on its side against the wall, canvas torn by claws, 20 wide"""
    M = at(1, 2.5, 3.4, rz=9, rx=24, ry=-8)
    for k in range(6):
        box('plank', (0, -2.7 + k * 1.1, 0), (14 - (k * 7 % 4) * .7, 1, .36), M)
    for y in (-3.4, 3.4):
        for k in range(3):
            if (y, k) != (-3.4, 2):
                box('plank' if k % 2 else 'bark_l', (-.3 * k, y, .7 + k * 1.05), (14 - k * (2.2 if y < 0 else .4), .34, .94), M)
        for x in (-6, 0, 6):
            box('bark_d', (x, y * 1.07, 1.4), (.6, .4, 3.4), M)
    for k in range(3):
        box('plank', (-7, 0, .7 + k * 1.05), (.34, 6.8, .94), M)
    for x in (-4.6, 4.6):
        tube('bark_d', [(x, -4.8, -.9), (x, 4.8, -.9)], .4, 6, M=M)
    wheel(M @ at(-4.6, -4.4, -.9, ry=20)); wheel(M @ at(-4.6, 4.4, -.9)); wheel(M @ at(4.6, 4.4, -.9)); wheel(at(10.8, -3.4, 2.4, rz=-24, rx=-22), 2.9, True)
    H = [-5.6, -1.9, 1.9, 5.6]  # hoops and what is left of the canvas
    for i, x in enumerate(H):
        A = [(x + (i == 3) * a * .5, math.cos(pi * a / 8) * 3.5, 2.6 + math.sin(pi * a / 8) * 4.8) for a in range(9 if i != 3 else 6)][::1]
        tube('bark_l', A, .2, 4, M=M)
    tear = [0, .8, .15, 1.1, .3, .9, .1, .7, 0]
    sheet('canvas', lambda u, v: (-5.8 + 8.2 * u + (tear[int(round(v * 8))] * 1.5 if u > .9 else 0), math.cos(pi * (.12 + .88 * (1 - v))) * -3.6, 2.7 + math.sin(pi * (.12 + .88 * (1 - v))) * 5 - .5 * math.sin(u * pi * 2.4) ** 2), 6, 8, smooth=False, M=M, off=.12)
    for k in range(3):  # three slashes of claws
        add('hole', [(-3.8 + k * 1.3, -2.55, 6.5), (-3.3 + k * 1.3, -2.55, 6.5), (-2.9 + k * 1.3, -3.75, 4), (-3.2 + k * 1.3, -3.75, 4)], [(0, 1, 2, 3), (3, 2, 1, 0)], False, M @ at(0, -.32, .2))
    tube('bark_l', [(7, 0, 2.6), (12.8, -3.4, .7), (15.4, -5, .4)], [.4, .34, .3], 6)
    for c, s, r in (((-8.6, -5.8, 1.1), 2.4, 20), ((-11.4, -3.6, 1.2), 2.6, -12)):
        Q = at(*c, rz=r); box('plank', (0, 0, 0), (s, s, s), Q)
        for z in (-1, 1):
            box('bark_d', (0, 0, z * s * .43), (s * 1.08, s * 1.08, s * .16), Q)
    cyl('bark_l', (5, -6.4, 1.1), 1.1, 3, 9, rot=(0, 90, 28)); 
    for t in (.5, 2.4):
        a = math.radians(28); tube('iron', [(5 + math.cos(a) * t - math.sin(a) * math.cos(j) * 1.16, -6.4 + math.sin(a) * t + math.cos(a) * math.cos(j) * 1.16, 1.1 + math.sin(j) * 1.16) for j in [k * pi / 5 for k in range(11)]], .12, 4, False)


def claws():
    """a boulder raked by great claws"""
    pts = [(x * k, y * 2.6 * k + z * .16, z) for z, k in ((-3, 5.6), (5, 5), (10.4, 3.4)) for x in (-1, 1) for y in (-.5, .5)]; pts = [(x, y, z) for x, y, z in pts]
    hull('rock', [(p[0], (-1.8 if i % 2 == 0 else 3) + p[2] * .2, p[2]) for i, p in enumerate(pts)] + [(.8, 1.6, 12.6), (-2, 1.8, 12)])
    rock('rock_d', (-5, -.6, 0), (2.6, 2, 2), 3, 11); rock('rock_d', (4.8, -1.4, -.4), (3.2, 2.4, 2), 4, 11)
    for k in range(4):  # gouges on the face (it leans back by .2)
        x = -2.7 + k * 1.75; z0, z1 = 9.4 - abs(k - 1.4) * .7, 2.4 + abs(k - 1.7) * .7; f = lambda z, e: -1.8 + z * .2 - e
        for m, w, e in (('rock_l', .56, .05), ('hole', .34, .1)):
            P = [(x + 1.0 - 1.9 * t + .3 * math.sin(t * 3), z0 + (z1 - z0) * t, w * math.sin(pi * (.12 + .86 * t)) ** .7) for t in (0, .25, .5, .75, 1)]
            add(m, [v for a, z, q in P for v in ((a - q, f(z, e), z), (a + q, f(z, e), z))], [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(4)])


def wallroots():
    """a fan of roots over the slope between wall and vault, 34 wide, 27 high; origin on the wall's line"""
    q = random.Random(17); f = lambda z: 4 - .055 * z * z * .55 - .28 * z
    for k in range(6):
        x0 = -4.5 + k * 1.9; x1 = -17 + k * 6.6 + q.uniform(-1.5, 1.5); P = [(x0 * 1.7, f(27) - 3.5, 34.5)]  # the thin end, far in the rock
        for t in (0, .2, .45, .72, 1):
            z = 27 - t * 30; P.append((x0 + (x1 - x0) * t ** 1.25 + q.uniform(-1, 1), f(max(z, 0)) + q.uniform(-.8, .5), z))
        W = root('bark' if k % 2 == 0 else 'bark_d', P, [.2, 1.25, 1.55, 1.4, 1.1, .75], 700 + k, 6, 2, 1 - k % 2, wob=.18)
        p = W[5]; e = -1 if k < 3 else 1; z = p.z - 9
        tube('bark_l' if k % 2 else 'bark', [p, (p.x + e * 3.4, f(p.z - 4) - .2, p.z - 4), (p.x + e * 5, f(z), z), (p.x + e * 8, f(max(z - 6, 0)) + 1.4, z - 6)], [.9, .75, .5, .06], 4)
        p = W[7]; k % 2 or tube('bark_l', [p, (p.x - e * 1.6, p.y - 1.5, p.z - 2.6), (p.x - e * 1.1, p.y - 1.1, p.z - 6), (p.x - e * 2.4, p.y - .6, p.z - 8.6)], [.5, .34, .2, .02], 3, caps=False)  # a hair root


def floorroots():
    """flat: backs of roots showing through the trodden floor (at most .45 high), 60 x 44"""
    q = random.Random(23)
    for k in range(6):
        a = 2 * pi * k / 6 + q.uniform(-.3, .3); P = []
        for t in range(6):
            d = 4 + t * 5; b = a + .22 * math.sin(t * 1.3 + k * 2); P.append((math.cos(b) * d, math.sin(b) * d * .74, -.95 if t in (0, 5) else -.42 + .08 * (t % 2)))
        tube('bark' if k % 2 else 'bark_d', spline(P, 2), [.8, .8, .8, .8, .78, .75, .72, .7, .66, .6, .5], 5, caps=False)
        p = Vector(P[3]); b = a + .6 * (-1) ** k
        tube('bark_d' if k % 2 else 'bark', [p, p + Vector((math.cos(b) * 4, math.sin(b) * 3, .06)), p + Vector((math.cos(b) * 8, math.sin(b) * 6, -.5))], [.7, .6, .3], 6)


def litter():
    """flat: dead leaves, twigs and small bones (never higher than .45)"""
    q = random.Random(14)
    for k in range(40):
        a, d = q.uniform(0, 6.3), 11 * math.sqrt(q.random()); x, y = math.cos(a) * d, math.sin(a) * d * .7; t = q.uniform(0, 6.3); w = q.uniform(.22, .45)
        add('leaf' if k % 3 else 'fur_l', [(x + math.cos(t) * w * 1.6, y + math.sin(t) * w * 1.6, .16), (x - math.sin(t) * w, y + math.cos(t) * w, .3), (x - math.cos(t) * w * 1.6, y - math.sin(t) * w * 1.6, .14), (x + math.sin(t) * w, y - math.cos(t) * w, .22)], [(0, 1, 2, 3)])
    for k in range(9):
        a, d, t = q.uniform(0, 6.3), q.uniform(2, 11), q.uniform(0, 6.3); L = q.uniform(1, 2.6); x, y = math.cos(a) * d, math.sin(a) * d * .7
        tube('bone' if k < 3 else 'bark_l', [(x - math.cos(t) * L, y - math.sin(t) * L, .12), (x + math.cos(t) * L, y + math.sin(t) * L, .2)], [.17, .1], 4)


# ----------------------------------------------------------------------------------------------- threshold, Wet Den
def lantern_at(p, s=1.0):
    x, y, z = p
    tube('iron', [(x, y, z + 1.5 * s), (x, y, z + .4 * s)], .06, 3); cyl('iron', (x, y, z + .1 * s), .62 * s, .5 * s, 6, .2 * s); cyl('lamp', (x, y, z - 1.2 * s), .42 * s, 1.3 * s, 6); cyl('iron', (x, y, z - 1.45 * s), .58 * s, .26 * s, 6)
    for k in range(6):
        a = pi * k / 3; tube('iron', [(x + math.cos(a) * .5 * s, y + math.sin(a) * .5 * s, z - 1.3 * s), (x + math.cos(a) * .5 * s, y + math.sin(a) * .5 * s, z + .1 * s)], .06 * s, 3)


def camp():
    """the hunters' camp, left in a hurry: a lean-to of canvas, a fire burning down, packs, an open trap, 24 wide"""
    for x in (-10, 4):
        root('bark_l', [(x, 5, -2), (x + .4, 3.4, 4), (x - .2, 1.6, 9.2)], [.5, .42, .36], int(x) + 20, 6, 2, 0); tube('bark_l', [(x + .4, 7.4, -1), (x, 1.8, 8.8)], .3, 5)
    tube('bark_l', [(-10.7, 1.7, 9), (-3, 1.7, 8.8), (4.7, 1.7, 9.2)], .34, 6)
    tear = [.2, .9, .3, 1.2, .5, 1.0, .25, .8, .3]; Y = ((1.15, 8.55), (1.2, 9.3), (1.75, 9.62), (2.6, 9.0), (4.2, 6.9), (6.4, 3.8), (8.8, .3))  # the canvas lies over the beam and hides it
    sheet('canvas', lambda u, v: (-11.2 + 16.4 * u, (P := Y[int(round(v * 6))])[0], P[1] - .5 * math.sin(u * pi * 3) ** 2 * math.sin(v * pi) * (v > .3) - (tear[int(round(u * 8))] if v < .01 else 0)), 8, 6, smooth=False, off=.14)
    for k in range(4):
        x = -2.4 + k * 1.2; add('hole', [(x, 3.1 - .2, 7.9), (x + .4, 3.1 - .2, 7.9), (x + 1.2, 5.6 - .3, 4.4), (x + .95, 5.6 - .3, 4.4)], [(0, 3, 2, 1), (0, 1, 2, 3)])
    rock('fur', (-6.4, 3.4, .2), (3.6, 1.7, .7), 3, 13); tube('canvas_d', [(-9.6, 2.4, .8), (-9.6, 4.6, .8)], .75, 8); rock('fur_d', (.8, 4.4, .2), (2.8, 1.5, .6), 5, 12)
    campfire((-2.6, -4, 0), 1.15, seed=3)
    for p in ([(-8, -4.6, .6), (-6.6, -7.6, .6)], [(1.6, -7, .6), (3.6, -4.2, .6)]):
        tube('bark', p, .7, 7)
    tube('iron', [(-5, 1.7, 9), (-5, 1.45, 8.3), (-5, 1.75, 8.05), (-5, 1.7, 7.7)], .1, 4); lantern_at((-5, 1.7, 6.3), 1.1)
    # packs, a crossbow lying on a crate, the open trap
    rock('canvas_d', (7.4, 2, 1.2), (1.6, 1.2, 1.8), 6, 12); rock('fur_d', (9.4, 3, 1), (1.4, 1.2, 1.5), 7, 12); tube('fur_l', [(6.2, 1.9, 3), (8.6, 2.1, 3)], .5, 7)
    box('plank', (8, -1.6, 1.1), (3, 2.2, 2.2)); box('bark', (8, -1.6, 2.2), (3.2, 2.4, .3)); box('bark', (8, -1.6, .2), (3.2, 2.4, .3))
    Q = at(8.1, -1.7, 2.52, rz=62)  # flat, its bow bent back like a sickle
    box('bark_l', (0, -.3, 0), (.42, 3.4, .32), Q); box('bark_l', (0, 1.5, -.02), (.62, .9, .4), Q); tube('iron', [(-1.7, -.5, .05), (-1.25, -1.35, .08), (-.5, -1.8, .1), (.5, -1.8, .1), (1.25, -1.35, .08), (1.7, -.5, .05)], [.06, .13, .17, .17, .13, .06], 4, M=Q)
    tube('canvas', [(-1.7, -.5, .1), (0, .25, .2), (1.7, -.5, .1)], .04, 3, M=Q)
    for s in (-1, 1):
        P = [(-3.2 + math.cos(a) * 1.7, -8.3 + math.sin(a) * 1.7, .34) for a in [s * (pi * k / 6) for k in range(7)]]; tube('iron', P, .16, 4)
        for p in P[1:-1]:
            tuft('iron', p, (0, 0, 1), .8, .16)
    cyl('iron', (-3.2, -8.3, .1), .8, .2, 8)


def fungi(v=1):
    """pale mushrooms and shelves of bracket fungus on a rotten trunk"""
    q = random.Random(30 + v)
    if v == 1:
        root('bark', [(-10, 2, 1.2), (-3, 1, 2.4), (4, .6, 2.2), (11, 2.4, .8)], [2.2, 2.6, 2.3, 1.7], 3, 7, 2, 1); H = ((-5.6, -2.2, 9.5, 2.9), (-2.6, -3.4, 6.2, 2.0), (2.6, -2.6, 13, 3.6), (5.8, -3.6, 7.4, 2.3), (.2, 3.4, 16.5, 4.2), (-8.6, -1.6, 4.6, 1.5), (8.4, -1, 4.4, 1.5))
        T = spline([(-10, 2, 1.2), (-3, 1, 2.4), (4, .6, 2.2), (11, 2.4, .8)], 3)
        for k in range(4):  # shelves on the flank of the trunk, half sunk in it
            p = T[1 + k]; w = 2.2; r = q.uniform(1.2, 1.8); M = at(p.x + q.uniform(-.5, .5), p.y - w * .8, p.z + q.uniform(-.2, .9))
            lathe('cap', [(.05, .34), (r * .7, .28), (r, .0)], 9, M); lathe('gill', [(r * .97, -.02), (.05, -.3)], 9, M)
    else:
        H = ((0, 0, 8, 2.6), (2.6, -1.4, 5, 1.8), (-2.6, -.8, 5.8, 2.0), (-1, -2.6, 3, 1.1), (3.6, .8, 3.4, 1.3))
    for k, (x, y, h, r) in enumerate(H):
        a = q.uniform(0, 6.3); dx, dy = math.cos(a) * h * .09, math.sin(a) * h * .09; s = r * .16 + .12
        tube('stem', spline([(x, y, -1), (x - dx, y - dy, h * .4), (x + dx, y + dy, h)], 2), [s * 1.9, s * 1.4, s * 1.1, s, s * .9], 6, caps=False)
        M = at(x + dx, y + dy, h, rx=dy * 8, ry=dx * 8); tall = 1.25 if k % 3 else .8  # bells and wide hats
        N = 10; g = lambda j, e: 1 + .07 * math.sin(3 * j * .63 + k) + e * (.09 if j % 2 else -.05); ring_ = lambda f, z, e=0: [(math.cos(2 * pi * j / N) * r * f * g(j, e), math.sin(2 * pi * j / N) * r * f * g(j, e), z) for j in range(N)]
        strip = [(j, (j + 1) % N, N + (j + 1) % N, N + j) for j in range(N)]
        add('stem', ring_(1, -.42 * r * tall) + ring_(.84, -.02 * r, 1), strip, False, M)  # the pale rim, torn upwards
        add('cap', ring_(.84, -.02 * r, 1) + ring_(.45, .3 * r) + [(0, 0, .44 * r)], strip + [(N + j, N + (j + 1) % N, 2 * N) for j in range(N)], False, M)
        for j in range(4 if r > 1.7 else 2):  # warts
            g_ = 2.4 * j + k; d = r * (.3 + .13 * j); w = r * .1; hull('stem', [(math.cos(g_) * d + a_, math.sin(g_) * d + b_, .39 * r - .11 * r * j + c_) for a_, b_, c_ in ((w, 0, -w), (-w, w, -w), (-w, -w, -w), (0, 0, w * .9))], M)
        lathe('gill', [(r * .16, -.2 * r), (r * .7, -.36 * r * tall), (r * .985, -.42 * r * tall)], 11, M, wob=.05, seed=k)
        for j in range(7 if r > 1.7 else 5):  # the blades: seen from below and as a bright fringe under the rim
            g = 2 * pi * j / (7 if r > 1.7 else 5) + .2; e, f = math.cos(g), math.sin(g); z0 = -.42 * r * tall; B = [(e * r * .2, f * r * .2, -.22 * r), (e * r * .93, f * r * .93, z0 + .05), (e * r * .8, f * r * .8, z0 - .17 * r), (e * r * .24, f * r * .24, -.52 * r)]
            add('gill', B, [(0, 1, 2, 3), (3, 2, 1, 0)], False, M)
    for k in range(3 if v == 1 else 0):
        rock('moss', (-6 + k * 5 if v == 1 else k * 2 - 2, -2.4 - k % 2, -.2), (3, 1.8, .8), 40 + k, 10)


def ferns():
    for k, (x, y, s) in enumerate(((0, 0, 4.6), (-4.6, -.6, 3.4), (4.2, -1.4, 3.8), (1.4, -3.6, 2.6))):
        fern((x, y, 0), s, 60 + k, 9)
    rock('moss', (0, -.4, -.3), (6.4, 3, .9), 4, 14); rock('rock', (-3, 2, .4), (2.6, 2, 2.2), 5, 12, 'moss')


def spring():
    """the spring: one stream runs over three steps of wet rock into the pool, under an arch of the oak's roots that stands out of the wall; 40 wide, 21 high"""
    q = random.Random(77)
    for i, (c, s) in enumerate((((-15, 4, 4), (7, 6, 10)), ((15, 4, 3.6), (7.4, 6, 9)), ((-20, 1, 0), (5, 4, 4.4)), ((20.4, 1, 0), (5, 4, 4)), ((-7.6, 4.4, 12), (5.4, 4, 4)), ((7.6, 4.6, 11.6), (5.2, 4, 4)), ((0, 7.5, 15), (9, 4, 3.4)))):
        rock('rock', c, s, 500 + i, 15, 'moss' if i in (0, 1, 2, 3) else None)
    # the stream: ONE sheet from the upper shelf over three steps into the pool, (y, z, half width) down its middle. The
    # strips are columns of the same surface in three close tones that swell, wander and run out to nothing, so the water
    # has no gaps; its edges are uneven and bend back into the rock. Faces look to the room (-y) and up: one side only
    L = [(5.5, 14.9, 3.1), (1, 14.8, 3.5), (-.9, 14.6, 3.7), (-1.7, 13.7, 3.75), (-1.5, 11.6, 3.7), (-1.6, 9.6, 4.0), (-3.4, 9.2, 4.5), (-4.9, 9.0, 4.8), (-5.8, 8.1, 4.85), (-5.5, 6.6, 4.8),
         (-5.6, 5.1, 5.1), (-7.3, 4.8, 5.6), (-8.7, 4.6, 5.9), (-9.6, 3.7, 5.95), (-9.4, 2.4, 6.1), (-9.9, 1.2, 6.6)]
    TONE = ('water', 'water_l', 'water', 'water_s', 'water_l', 'water', 'water_l', 'water_s', 'water', 'water_l', 'water'); K = len(TONE); N = len(L); PH = [q.uniform(0, 6.3) for _ in range(K)]
    WID = [1.5 if m == 'water' else 1.0 if m == 'water_l' else .6 for m in TONE]

    def on(i, u, up=0):
        """the point of the surface in row i (may be broken) at u -1 .. 1 across"""
        i = min(max(i, 0), N - 1); k = min(int(i), N - 2); t = i - k; y, z, w = (L[k][e] + (L[k + 1][e] - L[k][e]) * t for e in range(3)); ty, tz = L[k + 1][0] - L[k][0], L[k + 1][1] - L[k][1]; n = math.hypot(ty, tz)
        x = .45 * math.sin(i * .55 + .6) + u * w + (.34 * math.sin(i * .9 + (1 if u > 0 else 4)) + .12 * math.sin(i * 2.1 + 2 * u)) * abs(u) ** 3
        o = up + .55 * (1 - u * u) + .17 * math.sin(u * 13 + .35 * i) - 1.7 * max(0, abs(u) - .82) / .18; s_ = .6 * math.sin(u * 2.6 + 1) if 0 < i < N - 1 else 0
        return (x, y + s_ * min(1, i / 2) + o * tz / n, z - o * ty / n + (.25 * math.sin(u * 4 + i) if 1 < i < N - 2 else 0))
    cut = []
    for i in range(N):
        g = [w * max(.05 if m != 'water' else .5, 1 + (.95 if m != 'water' else .3) * math.sin(i * .5 + f)) for w, m, f in zip(WID, TONE, PH)]; c = [0]
        for v in g:
            c.append(c[-1] + v / sum(g) * 2)
        cut.append([v - 1 for v in c])
    for k, m in enumerate(TONE):
        n = 3 if k in (0, K - 1) else 2 if m == 'water' else 1
        vs = [on(i, cut[i][k] + (cut[i][k + 1] - cut[i][k]) * e / n) for i in range(N) for e in range(n + 1)]
        fs = [(i * (n + 1) + e, (i + 1) * (n + 1) + e, (i + 1) * (n + 1) + e + 1, i * (n + 1) + e + 1) for i in range(N - 1) for e in range(n)]
        for f in fs:
            A = [Vector(vs[e]) for e in f]; nr = (A[2] - A[0]).cross(A[3] - A[1]); assert nr.length < 1e-3 or nr.y < 0 or nr.z > 0, 'the water looks into the rock'
        add(m, vs, fs, True)
    for i, n, g0 in ((5.4, 4, .5), (10.4, 5, .55), (15, 10, 1.0)):  # foam: broken heaps where it lands on a step, a softer bank at the foot
        for k in range(n):
            u = -.84 + 1.68 * (k + q.uniform(.1, .9)) / n; x, y, z = on(i, u, .1); g = g0 * q.choice((.45, .7, 1.0, 1.35))
            ball('foam', (x, y - (q.uniform(.1, 1.7) if i == 15 else .2), 1.55 if i == 15 else z), (g * q.uniform(.9, 1.7), g, g * (q.uniform(.28, .62) if i == 15 else .3)), 7, 4, rz=q.uniform(-25, 25))
    # two narrow threads that move: the game lays its beam over the whole width of a `waterfall` mesh, so it stays under 1
    for m, i0, i1, u in (('fall', 2.6, 5.4, -.3), ('fall2', 7.6, 10.2, .28)):
        tube(m, [on(i0 + (i1 - i0) * e / 4, u, .12) for e in range(5)], [.1, .26, .3, .26, .12], 4)
    # the banks: boulders of different size, darker and browner than the water, they stand a little before it and cover its edges
    for k, (x, y, z, sx, sy, sz) in enumerate(((-5.7, 1.0, 13.2, 2.9, 3.4, 2.6), (6.1, 1.4, 12.6, 3.0, 3.4, 3.1), (-6.4, -2.4, 8.7, 2.8, 3.0, 3.4), (6.7, -2.6, 8.8, 2.7, 3.0, 2.9), (10.6, -1.2, 7.6, 2.9, 3.4, 3.8), (-10.7, -1.4, 7.4, 2.9, 3.6, 4.2),
                                               (-7.6, -6.6, 4.0, 2.6, 3.0, 3.1), (7.9, -6.4, 4.4, 2.5, 3.2, 3.5), (-11.8, -5.0, 2.8, 2.9, 3.0, 3.1), (12.0, -5.2, 2.6, 3.0, 3.0, 3.4), (-7.9, -9.3, 1.6, 1.7, 1.6, 1.4), (8.4, -9.4, 1.5, 1.5, 1.5, 1.2),
                                               (2.4, -8.6, 4.9, .8, .9, .7), (-2.4, -4.8, 9.2, .7, .8, .65))):
        rock('rock_d' if k % 3 == 0 or k > 11 else 'rock', (x, y, z), (sx, sy, sz), 700 + k, 13)
    for y, z0, z1, w in ((.9, 7.4, 13.2, 6.4), (-3.2, 3.2, 7.4, 8.6), (-7.0, -1, 3.0, 9.4)):  # the bed: dark rock behind the stream, one block to a step
        hull('rock_d', [(e * w * k, v, z) for e in (-1, 1) for v, z, k in ((y, z1, .94), (y - .3, z0, 1), (y + 4.6, z1, 1), (y + 4.6, z0, 1))])
    for k, (x, y, r) in enumerate(((-5.2, -12.0, 1.3), (-.8, -12.6, 1.9), (3.9, -12.2, 1.4), (7.4, -12.6, .7), (-8.3, -12.8, .6), (-2.6, -14.3, .8), (2.4, -14.4, .6))):
        g = [q.uniform(.45, 1.1) for _ in range(9)]; t = q.uniform(-.3, .3)  # ragged patches of foam drifting off on the pool, flat
        V = [(x, y, 1.72)] + [(x + math.cos(a) * r * v * 1.35, y + math.sin(a) * r * v * .55 + math.cos(a) * r * t * .6, 1.6) for v, a in ((v, 2 * pi * i / 9) for i, v in enumerate(g))]; add('foam', V, [(0, 1 + i, 1 + (i + 1) % 9) for i in range(9)])
    for x, y, s in ((-12.6, -8.2, 1.7), (12.4, -8.4, 2.1)):  # wet stones at the foot
        rock('rock_d', (x, y, 1.2), (s, s * .8, s * .75), int(x * 5) + 640, 11)
    tube('bark', spline([(11.4, -8.9, 2.9), (12.6, -9.2, 2.8), (13.8, -9.1, 3.4), (14.4, -8.9, 4.5)], 2), [.75, .62, .5, .4, .28, .16, .1], 7)  # the lost hunting horn (secret W22)
    # the arch: out of the rock on both sides (y > 8 is in the wall), 9 before the wall, over the water
    for k, (P, r) in enumerate((([(-22, 12, 24), (-19, 5, 21), (-15.6, -4, 18.4), (-13.6, -9.6, 11), (-14.6, -10.4, 4), (-17, -12, -4)], [.4, 2, 2.5, 2.2, 2.3, 1.2]),
                                ([(22, 12, 23), (19, 5, 20), (15.4, -4, 18), (14.4, -9.4, 11), (16, -10.2, 4), (18.4, -12, -4)], [.4, 2, 2.4, 2.1, 2.2, 1.2]),
                                ([(-25, 13, 22), (-17, 0, 17.6), (-9, -7.4, 17.4), (0, -9, 19.4), (8, -7.6, 16.8), (14, -3, 19), (22, 9, 24)], [.4, 1.7, 2.1, 1.7, 2, 1.7, .4]),
                                ([(-27, 7, 15), (-20, -2, 10), (-19.4, -7, 3), (-23, -9, -4)], [.4, 1.7, 1.6, .8]), ([(27, 7, 14), (20.4, -2, 9), (20.6, -7, 2), (24, -9, -4)], [.4, 1.7, 1.6, .8]))):
        root('bark' if k != 2 else 'bark_l', P, r, 540 + k, 7 if k < 3 else 6, 2)
    for k, (x, L) in enumerate(((-9.6, 4.4), (-6.4, 6.4), (-3, 3.2), (3.4, 3.6), (6.8, 5.6), (10, 4))):  # hair roots over the brow of the fall
        z = 17.2 + (1.4 if abs(x) < 5 else 0); y = -8.4 + abs(x) * .06; e = q.uniform(-.8, .8)
        tube('bark_d' if k % 2 else 'bark', [(x, y + .8, z + .6), (x + e * .3, y - .5, z - L * .35), (x - e * .4, y - .2, z - L * .7), (x + e, y - .5, z - L)], [.5, .36, .22, .02], 4, caps=False)
    for x, y, s in ((-16.4, 1, 3), (16.6, 1.4, 3), (-21, -1, 2.4), (21.4, -.6, 2.6)):
        fern((x, y, top(x, y) - .3), s, int(x) + 80, 7)


# --------------------------------------------------------------------------- the pack's den, the old bear (R09)
def sculpt(caps, cell, tris, paint, M=None, k=.9):
    """one skin over limbs [(a, b, radius at a, radius at b)] that flow into each other: the field on a grid, its surface,
    thinned to `tris`; paint(centre, normal) names the colour of a face"""
    A = np.array([c[0] for c in caps], float); B = np.array([c[1] for c in caps], float); ra = np.array([c[2] for c in caps], float); rb = np.array([c[3] for c in caps], float)
    R = np.maximum(ra, rb)[:, None]; lo = np.minimum(A - R, B - R).min(0) - 2 * cell; n = np.ceil((np.maximum(A + R, B + R).max(0) + 2 * cell - lo) / cell).astype(int) + 1
    P = np.stack(np.meshgrid(*[lo[i] + cell * np.arange(n[i]) for i in range(3)], indexing='ij'), -1); acc = np.zeros(P.shape[:3])
    for a, b, r0, r1 in zip(A, B, ra, rb):
        d = b - a; t = np.clip(((P - a) @ d) / max(d @ d, 1e-9), 0, 1); acc += np.exp(-np.clip((np.linalg.norm(P - a - t[..., None] * d, axis=-1) - r0 - t * (r1 - r0)) / k, -40, 40))
    F = -k * np.log(acc); S = F < 0; cnt = np.zeros(tuple(n - 1)); pos = np.zeros((*(n - 1), 3)); I = lambda ax, v, o: tuple(slice(None) if i != ax else (slice(None, -1) if v == 0 else slice(1, None)) for i in range(o))
    for ax in range(3):  # where the surface cuts the edges of a cell; a cell's point is their middle
        f0, f1 = F[I(ax, 0, 3)], F[I(ax, 1, 3)]; cut = (f0 < 0) != (f1 < 0); t = np.where(cut, f0 / np.where(cut, f0 - f1, 1), 0); q = P[I(ax, 0, 3)].copy(); q[..., ax] += t * cell; o = [i for i in range(3) if i != ax]
        for u in (0, 1):
            for v in (0, 1):
                sl = [slice(None)] * 3; sl[o[0]] = slice(u, n[o[0]] - 1 + u); sl[o[1]] = slice(v, n[o[1]] - 1 + v); cnt += cut[tuple(sl)]; pos += np.where(cut[tuple(sl)][..., None], q[tuple(sl)], 0)
    ids = -np.ones(cnt.shape, int); on = cnt > 0; ids[on] = np.arange(on.sum()); V = pos[on] / cnt[on][:, None]; faces = []
    for ax in range(3):
        o1, o2 = (ax + 1) % 3, (ax + 2) % 3; s0, s1 = S[I(ax, 0, 3)], S[I(ax, 1, 3)]
        for g in np.argwhere(s0 != s1):
            if g[o1] < 1 or g[o2] < 1:
                continue
            q = []
            for u, v in ((1, 1), (0, 1), (0, 0), (1, 0)):
                h = g.copy(); h[o1] -= u; h[o2] -= v; q.append(int(ids[tuple(h)]))
            faces.append(q if s0[tuple(g)] else q[::-1])
    me = bpy.data.meshes.new('t'); me.from_pydata([tuple(v) for v in V], [], faces); o = bpy.data.objects.new('t', me); bpy.context.scene.collection.objects.link(o)
    d = o.modifiers.new('d', 'DECIMATE'); d.ratio = tris / (2 * len(faces)); d.use_collapse_triangulate = True; bpy.context.view_layer.update()
    e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); W = [v.co.copy() for v in e.vertices]; by = {}
    for f in e.polygons:
        by.setdefault(paint(f.center, f.normal), []).append(tuple(f.vertices))
    for m, L in by.items():
        use = sorted({i for f in L for i in f}); at_ = {v: i for i, v in enumerate(use)}; add(m, [W[i] for i in use], [tuple(at_[i] for i in f) for f in L], False, M)
    T = BVHTree.FromPolygons(W, [tuple(f.vertices) for f in e.polygons]); bpy.data.objects.remove(o); return T


def locks(T, spots, M=None):
    """locks of fur lying on a sculpted skin: [(where from, where to, colour, length, width)], a ridge of three faces each"""
    for a, b, m, L, w in spots:
        p, n, _, _ = T.find_nearest(Vector(a))
        if p is None:
            continue
        d = Vector(b); d = (d - n * d.dot(n)).normalized(); s = n.cross(d); e = p + d * L + n * w * .35; q = p + n * w * .5 + d * L * .3
        add(m, [p - s * w - n * .1, p + s * w - n * .1, q, e], [(0, 2, 3), (2, 1, 3), (0, 1, 2)], False, M)


def packden():
    """the pack's den: a slab of rock on boulders, the dead oak's roots over it, the dark hole under it with two of the pack
    looking out; on the slab the grey wolf that watches the way in. 46 wide, 23 high; origin on the wall's line"""
    q = random.Random(41)
    # the hole and its rocks
    add('dark', [(-13, 2, -1), (12, 2, -1), (11, 1, 9.6), (-12, 1, 9.6)], [(0, 1, 2, 3)]); hull('dark', [(x, y, z) for x in (-13, 13) for y, z in ((-4.6, 8.3), (4, 7.2), (4, 10.2), (-4, 9.4))])
    for i, (c, s, m) in enumerate((((-15.4, 1, 3.4), (5.6, 7.4, 7.8), 'rock'), ((-21.6, 3, 1.4), (5, 6, 5.6), 'rock'), ((15.6, .6, 3.6), (5.8, 7.4, 7.6), 'rock'), ((22, 3, 1.2), (5.4, 6, 5.2), 'rock'),
                                   ((-11.2, -5.8, .2), (3, 2.6, 2.5), 'rock_d'), ((10.6, -6, .4), (2.6, 2.4, 2.9), 'rock_d'), ((-23, -3.4, 0), (3, 2.6, 2.1), 'rock_d'))):
        rock(m, c, s, 820 + i, 15)
    hull('rock', [(-17.6, -5.6, 8.4), (-6, -8.4, 8.6), (6, -8.8, 8.9), (16.8, -6.2, 8.2), (18, 5, 8.6), (-18, 5, 8.8), (-16.4, -4.4, 11.0), (-5, -6.9, 11.3), (7, -7.2, 11.2), (15.4, -4.8, 10.6), (16, 6, 12.4), (-16, 6, 12.8), (0, 7, 13)])
    for i, (c, s) in enumerate((((13.6, 3, 12), (5, 4.6, 3.2)), ((-14.6, 4, 12.4), (4.6, 4, 3.0)))):
        rock('rock_d', c, s, 840 + i, 13)
    # the roots: out of the vault, over the slab, down both sides of the mouth
    for k, (P, r) in enumerate((([(-20, 11, 27), (-17.4, 3, 19), (-17.6, -5.4, 11.6), (-13, -8.4, 6.4), (-13.6, -9, 2), (-17, -11.4, -1.6)], [.5, 2.0, 2.2, 1.9, 1.8, .7]),
                                ([(23, 11, 27), (20.6, 3, 20), (21, -4.6, 13), (19, -7.6, 7), (20.4, -9.4, 2), (24, -12.4, -1.6)], [.5, 1.9, 2.1, 1.9, 1.7, .7]),
                                ([(-26, 9, 22), (-23.4, 0, 13), (-24, -4, 6), (-26, -6.6, -1.6)], [.5, 1.6, 1.6, .7]), ([(-16.8, -4, 12.4), (-11, -8.6, 10.6), (-7.6, -9.8, 6.6), (-9, -10.6, 2.4), (-6.4, -13, -1.4)], [1.6, 1.4, 1.2, 1.0, .5]),
                                ([(19, -3, 13), (15, -8.0, 11.2), (12.4, -9.4, 9), (11.6, -9.4, 5.4)], [1.4, 1.1, .8, .05]))):
        root('bark', P, r, 850 + k, 6, 2)
    for x, L in ((-3.4, 1.8), (6.4, 2.6), (9.2, 3.6)):  # hair roots at the corners of the mouth
        tube('bark_d', [(x, -8.4, 9.2), (x + .5, -8.8, 8.4 - L * .4), (x + q.uniform(-.8, .8), -8.6, 8.4 - L)], [.42, .26, .03], 3, caps=False)
    for x, y, z, s, a in ((-1.6, -4.4, -1.5, 1.16, 26), (6.2, -3.2, -1.7, 1.0, -24)):  # two of the pack in the hole: brow, long muzzle, ears up, eyes
        H = at(x, y, z, rz=a, s=s)
        hull('coat_d', [(e * w, y_, z_) for e in (-1, 1) for w, y_, z_ in ((1.05, -.2, 5.5), (1.75, .5, 4.6), (1.5, .3, 3.0), (1.6, 3, 4.8), (1.8, 3.4, 0), (1.0, .8, 1.2))], H)
        hull('coat', [(e * w, y_, z_) for e in (-1, 1) for w, y_, z_ in ((.7, -.2, 4.5), (.95, .2, 2.7), (.52, -3.1, 3.55), (.5, -3.3, 2.65))], H)
        for e in (-1, 1):
            hull('coat_d', [(e * .45, .5, 5.2), (e * 1.75, .6, 4.6), (e * 1.1, 1.6, 5.0), (e * 1.5, .7, 7.5)], H)
            hull('eye', [(e * .72, -.4, 4.5), (e * 1.35, .02, 4.95), (e * 1.5, .16, 4.6), (e * 1.1, -.2, 4.3), (e * 1.1, .7, 4.6)], H)
        ball('hole', (0, -3.2, 3.4), (.4, .34, .34), 5, 3, H)
        for e in (-1, 1):
            hull('coat', [(e * 1.45 + a * w, b, c) for a in (-1, 1) for w, b, c in ((.45, -3.1, 1.2), (.4, -2.8, 1.75), (.6, -1.6, 2.15), (.6, .6, 2.6), (.6, .6, 1.2))], H)
    # the watcher: lies on the slab, its head up, turned to the way in
    S = at(-1.0, -1.2, 11.2, s=1.06); h = Vector((5.8, -3.2, 9.7)); f = Vector((.7, -.7, -.1)).normalized(); u = Vector((0, 0, 1)); u = (u - f * u.dot(f)).normalized(); r = f.cross(u); X = lambda a, b, c: tuple(h + f * a + r * b + u * c)
    B = [((-8, .4, 3.0), (-2, .6, 3.4), 3.3, 2.7), ((-2, .6, 3.4), (4, -.6, 3.9), 2.7, 3.2), ((4.6, -1, 4.4), (5.6, -2.4, 8.4), 3.0, 1.9), (X(-.6, 0, .1), X(1, 0, -.1), 1.95, 1.75), (X(1.6, 0, -.5), X(4.6, 0, -.8), 1.42, .92),
         ((2.8, -2.8, 2), (2.2, -8.0, .9), 1.35, .95), ((6.6, -2.6, 2), (7.2, -7.6, .9), 1.35, .95), ((-8.2, -2.2, 2.4), (-6, -3.4, 1.8), 2.5, 1.9), ((-6.6, -5.2, .8), (-2.6, -6.4, .7), 1.0, .85),
         ((-11, .6, 2), (-14, -2.4, 1.2), 1.2, 1.5), ((-14, -2.4, 1.2), (-12.6, -7, .7), 1.5, .5)]
    def coat(c, n):
        g = math.sin(c.x * 1.7 + c.z) * .5 + math.sin(c.y * 2.3 + c.x * .6) * .4; d = (c - h).dot(f)
        if (c - h).length < 5 and d > -1.6:
            return 'coat_l' if (c - h).dot(u) < -.7 or d > 3.4 and n.z < .3 else 'coat'
        return 'coat_l' if n.y < -.55 and c.x > 2 and c.z > 3 or c.z < 1.5 and c.y < -5 else 'coat_d' if n.z > .55 + g * .3 and c.z > 4 else 'coat'
    T = sculpt(B, .55, 900, coat, S, .55)
    for e in (-1, 1):
        hull('coat', [X(-.7, e * .45, 1.4), X(-.2, e * 1.75, .9), X(-1.7, e * 1.2, 1.0), X(-.7, e * 1.65, 4.1)], S); hull('coat_d', [X(-.38, e * .75, 1.75), X(-.08, e * 1.6, 1.3), X(-.52, e * 1.55, 3.4), X(-.7, e * 1.2, 1.8)], S)
        p, n, _, _ = T.find_nearest(Vector(X(2.4, e * 1.25, .75))); w = (Vector(X(1, 0, -.35)) - h).normalized(); w = (w - n * w.dot(n)).normalized(); v = n.cross(w)
        hull('hole', [p + w * a + v * b + n * c for a, b, c in ((-1.0, 0, .06), (.95, 0, .06), (-.2, -.36, .08), (-.1, .34, .08), (0, 0, -.3))], S); hull('eye', [p + w * a + v * b + n * c for a, b, c in ((-.62, 0, .13), (.55, 0, .13), (-.1, -.23, .17), (0, .2, .17), (0, 0, -.2))], S)
    ball('hole', X(5.45, 0, -.45), (.55, .5, .46), 6, 4, S)
    L = []
    for k in range(64):  # the mane, the back, the tail
        t = q.random(); g = q.uniform(-1.5, 1.5); a = Vector((6.4, -1.5, 9.6)).lerp(Vector((1.5, .4, 7.5)), t); a += Vector((math.sin(g) * 3.4, -abs(math.cos(g)) * 1.6 if k % 2 else 0, -abs(math.sin(g)) * 2.4)); L.append((a, (-.75, .1, -.7), ('coat_l', 'coat', 'coat_d')[k % 3], q.uniform(1.6, 2.8), q.uniform(.4, .65)))
    for k in range(26):
        L.append(((q.uniform(2.2, 7.4), -5, q.uniform(3.6, 8)), (q.uniform(-.2, .2), -.1, -1), ('coat_l', 'coat_l', 'coat')[k % 3], q.uniform(1.4, 2.3), q.uniform(.4, .6)))
    for k in range(34):
        L.append(((q.uniform(-10, 1), q.uniform(-4, 1), q.uniform(3, 8)), (-1, -.1, -.3), ('coat_d', 'coat')[k % 2], q.uniform(1.3, 2.2), q.uniform(.35, .55)))
    for k in range(14):
        L.append(((-12.4 - q.uniform(0, 3), q.uniform(-7, 0), q.uniform(0, 3)), (0, -1, -.2), ('coat', 'coat_l')[k % 2], q.uniform(1.4, 2.4), .5))
    locks(T, L, S)
    # what the pack has gnawed: bones and one great shed antler before the hole
    bones((-6, -11, 0), 4, 5, 2.6); bones((9, -11.4, 0), 3, 8, 2); skull((-9.4, -9.6, 0), 1.25, 24)
    Q = at(4.6, -12.2, .5, rz=16, ry=74, s=1.25); tube('bone', spline([(0, 0, -1), (.6, 0, 2), (2.2, 0, 3.8), (2.6, 0, 6.4)], 2), [.5, .46, .4, .36, .3, .2, .04], 4, M=Q)
    for z, x, e in ((1.2, .4, (-1.4, 2.8)), (2.9, 1.5, (.2, 5.2)), (4, 2.3, (4.4, 5))):
        tube('bone', [(x, 0, z), ((x + e[0]) / 2 + .1, .2, (z + e[1]) / 2 - .2), (e[0], .3, e[1])], [.3, .24, .03], 3, M=Q)


def pawprints():
    """flat: the trail of the pack in the trodden mud, 44 long (x), prints 2.4 to 3.2 across, walking to +x"""
    q = random.Random(52)
    def spot(x, y, a, rx, ry):
        c, s = math.cos(a), math.sin(a); add('print', [(x + c * math.cos(t) * rx - s * math.sin(t) * ry, y + s * math.cos(t) * rx + c * math.sin(t) * ry, .13) for t in [2 * pi * k / 6 for k in range(6)]], [tuple(range(6))])
    for k in range(12):
        s = q.uniform(1.0, 1.3); x = -21 + k * 3.8; y = (1.7 if k % 2 else -1.7) + 2.2 * math.sin(k * .5) + q.uniform(-.3, .3); a = .28 * math.cos(k * .5) + q.uniform(-.12, .12); c, d = math.cos(a), math.sin(a); W = lambda u, v: (x + (c * u - d * v) * s, y + (d * u + c * v) * s)
        spot(*W(-.35, 0), a, .82 * s, .98 * s)
        for u, v in ((.75, -1.0), (1.35, -.4), (1.35, .4), (.75, 1.0)):
            spot(*W(u, v), a + v * .25, .46 * s, .3 * s)


def oldbear():
    """the old bear, asleep so long that moss and fern grow on its back: head on its paws, a robbed comb before its nose,
    under the snapped trunk that roofs its lair. 46 wide, 26 high; origin on the wall's line, the bear before it"""
    q = random.Random(61)
    # the roof: a snapped oak leans from the left foot of the wall over the back into the rock on the right
    A, Z = (-21.5, -3, -1.5), (25, 9, 27); W = root('bark', [A, (-14.6, .2, 10), (-3, -.8, 18.6), (10, -2.4, 21.6), (17.6, 1, 23.4), Z], [5.0, 4.7, 4.3, 3.9, 3.5, 3.0], 903, 8, 3)
    for k, (P, r) in enumerate((([(-13, -1, 10.6), (-16, -6.6, 8.2), (-17.4, -9, 3), (-20, -11, -1.6)], [1.7, 1.4, 1.1, .5]), ([(13, -2, 21), (19, -4.4, 17.6), (22.4, -4.4, 9), (20.8, -4, 3), (22.6, -6.6, -1.6)], [1.6, 1.6, 1.5, 1.3, .5]),
                                ([(1, -2, 20), (2.6, -5.2, 23), (7.6, -6.4, 26.4)], [1.5, 1.1, .1]), ([(-7, -.6, 16), (-9.8, -3.2, 19.6), (-15.4, -3.4, 22)], [1.4, 1.0, .1]))):
        root('bark' if k % 2 == 0 else 'bark_d', P, r, 910 + k, 6, 2)
    for k in range(9):  # moss on the trunk
        p = W[2 + k]; hull('moss', [(p.x + math.cos(t) * 2.6, p.y - .6 + math.sin(t) * 2.4, p.z + 3.4 - .5 * (t % 2)) for t in range(6)] + [(p.x, p.y - .4, p.z + 5 - k * .12)])
    # the bear
    h = Vector((13.8, -6.8, 5.5)); f = Vector((.12, -.97, -.2)).normalized(); u = Vector((0, 0, 1)); u = (u - f * u.dot(f)).normalized(); r = f.cross(u); X = lambda a, b, c: tuple(h + f * a + r * b + u * c)
    B = [((-10, 1.4, 5.6), (-2, 1, 6.6), 6.6, 6.4), ((-2, 1, 6.6), (5.6, .2, 7.6), 6.4, 6.3), ((6, -.8, 7.4), (11.4, -4.6, 6), 5.4, 4.0), (X(-.8, 0, .2), X(.9, 0, 0), 3.7, 3.2), (X(2, 0, -.8), X(5.2, 0, -1.2), 2.1, 1.6),
         ((8, -3.6, 3), (9.2, -10.6, 1.7), 2.9, 2.0), ((9.2, -10.6, 1.6), (13.6, -13.2, 1.5), 2.0, 1.75), ((16.6, -3, 3), (20.4, -8.6, 1.7), 2.8, 2.0), ((20.4, -8.6, 1.6), (18.2, -12.4, 1.5), 1.9, 1.7),
         ((-9.6, -4, 4), (-5.6, -6.4, 3.2), 4.6, 3.6), ((-7.4, -8.6, 1.6), (-1.6, -10.4, 1.5), 1.9, 1.7), ((-16.6, 1.6, 5), (-17.8, .8, 4.6), 1.6, 1.2)]
    def coat(c, n):
        g = math.sin(c.x * 1.1) * .5 + math.sin(c.y * 1.9 + c.x * .7) * .5; v = c - h; d = v.dot(f)
        if v.length < 6.6 and d > 1.9 and v.dot(u) < 1.5:
            return 'bear_l'
        if n.z > .66 + g * .16 and c.x < 7.4 and c.z > 9:
            return 'mossy'
        return 'bear_d' if c.z < 2.6 + g or (n.z < -.1 and c.z < 7) else 'bear'
    T = sculpt(B, .85, 1500, coat, None, .8)
    on = lambda P, o=.1: [p + n * o for q_ in P for p, n, _, _ in [T.find_nearest(Vector(q_))]]
    for e in (-1, 1):
        ball('bear', X(-.7, e * 3.0, 3.1), (1.5, .85, 1.5), 7, 4, rz=e * 14); ball('bear_l', X(-.05, e * 2.95, 3.1), (.9, .55, .9), 6, 3, rz=e * 14)
        tube('hole', spline(on([X(3.4, e * 1.05, 1.1), X(3.2, e * 1.6, .7), X(2.8, e * 2.15, .75), X(2.4, e * 2.6, 1.15)]), 2), [.08, .2, .26, .26, .2, .14, .05], 4)  # the shut eye
        tube('hole', on([X(6.7, 0, -1.7), X(6.2, e * 1.0, -2.0), X(5, e * 1.6, -2.0), X(3.6, e * 2.0, -1.7)], .05), [.16, .15, .13, .04], 4)
    ball('hole', X(6.7, 0, -.55), (1.05, .7, .72), 7, 4)
    for (x, y), a in (((13.8, -13.4), -30), ((18, -12.8), -115), ((-1.4, -10.6), -20)):  # claws
        for k in range(4):
            t = math.radians(a + (k - 1.5) * 24); d = Vector((math.cos(t), math.sin(t), 0)); p = Vector((x, y, 1.5)) + d * 1.45; tube('bone_d', [p, p + d * .9 + Vector((0, 0, .05)), p + d * 1.7 - Vector((0, 0, .85))], [.3, .24, .03], 3, caps=False)
    L = []
    for k in range(120):
        a = Vector((q.uniform(-17, 12), q.uniform(-9, -1), q.uniform(2, 14))); L.append((a, (-.8, -.25, -.75), ('bear', 'bear_d', 'bear', 'bear_l')[k % 4], q.uniform(1.8, 3.4), q.uniform(.5, .85)))
    for k in range(30):  # the ruff behind the cheeks
        t = q.uniform(-2.4, 2.4); L.append((X(-3.4, math.sin(t) * 5, math.cos(t) * 5), tuple(-f * .8 - u * .5), ('bear', 'bear_l', 'bear_d')[k % 3], q.uniform(1.8, 2.8), q.uniform(.5, .8)))
    locks(T, L)
    for x, y, s in ((-9, -1, 2.8), (-1.4, .6, 3.4), (4.4, 1.2, 2.4)):
        fern((x, y, top(x, y) - .3), s, int(x) + 90, 7)
    # the bed of branches, leaves heaped against the flank, the comb it robbed
    for k in range(16):
        a = math.radians(196 + 148 * (k + .5) / 16); c = Vector((1.5 + math.cos(a) * 19.5, -1 + math.sin(a) * 14, .5 + k % 3 * .5)); d = Vector((-math.sin(a), math.cos(a) * .62, 0)) * q.uniform(2.6, 4.2)
        tube(('bark', 'bark_d')[k % 2], [c - d, c + Vector((0, 0, .4)), c + d + Vector((0, 0, q.uniform(-.3, 1.2)))], [.55, .5, .14], 5)
    for i, (x, y, s) in enumerate(((-15.4, -8.6, 2.8), (4, -11, 2.6), (21, -7, 2.2))):
        rock('leaf', (x, y, 0), (s * 1.5, s, s * .55), 930 + i, 11)
    comb((7.6, -15.2, 1.4), 1.9, 5.4, 33, at(7.6, -15.2, 1.4, rx=-74, rz=16) @ at(-7.6, 15.2, -1.4))


MODELS = {k: globals()[k] for k in 'vault_threshold vault_feeding vault_bear vault_moon vault_wet door moonstone wolf beam antlers nest taproot comblet bed wallroots floorroots beast wagon claws litter camp ferns spring packden pawprints oldbear'.split()}
MODELS |= {'phase_01': lambda: phase(0), 'phase_02': lambda: phase(1), 'phase_03': lambda: phase(2), 'fungi_01': lambda: fungi(1), 'fungi_02': lambda: fungi(2)}


def lin(h):
    v = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return [c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4 for c in v]


def turn_out():
    """the closed bodies that came inside out the right way round, as cave_models.py does it: once a body is open it cannot tell"""
    for m, (v, f) in G.items():
        if m in ('hole', 'beam'):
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


def cull(room=None):
    """drops the faces no player can see (R09). A model: hardly any ray from the face gets out. The roots of a hall's vault
    (room): no free line to any of the places of the hall between floor + 3 and + 20; the ceiling counts 2.5 deeper than it is"""
    V, F, W = [], [], []
    for m, (v, f) in G.items():
        o = len(V); V += v
        for k, (g, _) in enumerate(f):
            F.append(tuple(i + o for i in g)); W.append((m, k))
    gone = {}; V2, F2 = list(V), list(F)
    if room:
        R = ROOM[room]; n = int(R['r'] * 1.5 / 4); ids = {}
        for i in range(-n, n + 1):
            for j in range(-n, n + 1):
                x, z = i * 4, j * 4; c = ceil_at(R['x'] + x, R['z'] + z, 999)
                if c:
                    ids[i, j] = len(V2); V2.append(Vector((x, -z, c + 2.5)))
        F2 += [(ids[i, j], ids[i + 1, j], ids[i + 1, j + 1], ids[i, j + 1]) for i, j in ids if all(k in ids for k in ((i + 1, j), (i + 1, j + 1), (i, j + 1)))]
        eyes = []
        for i in range(-9, 10):
            for j in range(-9, 10):
                x, z = i * 9 + (j % 2) * 4, j * 9; c = cellat(R['x'] + x, R['z'] + z)
                if c and math.hypot(x, z) < R['r'] * 1.3:
                    eyes += [Vector((x, -z, c[0] + h)) for h in (3, 10, 20) if c[0] + h < c[1] - 2]
        random.Random(1).shuffle(eyes)
    else:
        F2.append(tuple(range(len(V2), len(V2) + 4))); V2 += [Vector((x, y, -1.5)) for x, y in ((-70, -70), (70, -70), (70, 70), (-70, 70))]
        ball_ = [Vector((math.sqrt(1 - z * z) * math.cos(i * 2.39996), math.sqrt(1 - z * z) * math.sin(i * 2.39996), z)) for i in range(90) for z in [1 - 2 * (i + .5) / 90]]
    tree = BVHTree.FromPolygons(V2, F2)
    for g, (m, k) in zip(F, W):
        P = [V[i] for i in g]; c = sum(P, Vector()) / len(P); nor = Vector()
        for i in range(1, len(P) - 1):
            nor += (P[i] - P[0]).cross(P[i + 1] - P[0])
        if nor.length < 1e-6:
            continue
        nor.normalize(); S = [c] + [c.lerp(p, .94) for p in P]
        if room:
            seen = any((e - p).dot(nor) * s_ > .05 and tree.ray_cast(p + nor * .02 * s_, (e - p).normalized(), (e - p).length)[0] is None for p in S for s_ in (1, -1) for e in eyes)
        else:
            S += [c.lerp((p + P[i - 1]) / 2, t) for i, p in enumerate(P) for t in (.5, .9)]
            seen = any(sum(tree.ray_cast(p + nor * .02 * e, d)[0] is None for d in ball_ if d.dot(nor) * e > .08) > .5 for e in (1, -1) for p in S if p.z > -1.5)
        if not seen:
            gone.setdefault(m, set()).add(k)
    for m, ks in gone.items():
        v, f = G[m]; f = [x for k, x in enumerate(f) if k not in ks]; used = sorted({i for g, _ in f for i in g}); at_ = {i: j for j, i in enumerate(used)}
        G[m] = ([v[i] for i in used], [(tuple(at_[i] for i in g), s_) for g, s_ in f])


NO_CULL = {'beam', 'litter', 'pawprints', 'floorroots'}
VAULTS = {'vault_threshold': 1, 'vault_feeding': 2, 'vault_bear': 3, 'vault_moon': 4, 'vault_wet': 5}


def export(name):
    pre = f'cave_den_{name}' if name[-1].isdigit() else f'cave_den_{name}_01'
    bpy.ops.wm.read_factory_settings(use_empty=True); G.clear(); RIBS.clear(); NOW[0] = name; MODELS[name](); total = big = 0
    if name not in NO_CULL:
        turn_out(); cull(VAULTS.get(name))
    lo, hi = Vector((1e9,) * 3), Vector((-1e9,) * 3)
    for m, (V, F) in G.items():
        d = C[m]; me = bpy.data.meshes.new(pre); me.from_pydata(V, [], [f for f, _ in F])
        me.polygons.foreach_set('use_smooth', [s for _, s in F]); me.validate(); me.update()
        mt = bpy.data.materials.new(m); mt.use_nodes = True; p = mt.node_tree.nodes['Principled BSDF']; col = (*lin(d[0]), 1)
        p.inputs['Base Color'].default_value = col; p.inputs['Roughness'].default_value = .35 if m == 'water' else .9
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
if len(FEET) == 5:  # where the great roots stand (game x, z, radius): invisible posts for the collision, place.json `posts`
    json.dump({f'vault_{n}': FEET[i + 1] for i, n in enumerate(('threshold', 'feeding', 'bear', 'moon', 'wet'))}, open(os.path.join(HERE, 'feet.json'), 'w'))
