"""Ice Grotto (frostpeak_grotto), team models v01: python3 build.py [name,name]
1 unit = 1 stud, Z up, front = -Y (to the room), origin = floor. One mesh per colour: <glb>_<part>__<Roblox material>.
The helpers (add .. spline, export) come from ../nora/build.py. `icicles_*`: origin = the ceiling. `ropes`: made for the
Chimney (rot 0, at the shaft's middle). Ice is opaque: a deep body, a bright skin on its edges, Neon only in the depth."""
import math, os, random, sys
import bpy, bmesh
from mathutils import Vector, Matrix
from mathutils.geometry import tessellate_polygon
HERE = os.path.dirname(os.path.abspath(__file__))
pi = math.pi
# colour: hex, Roblox material, glow (Neon), alpha
C = {
    'abyss': ('#123B58', 'Ice'), 'ice_d': ('#24658A', 'Ice'), 'ice': ('#4296B4', 'Ice'), 'ice_l': ('#84C3DA', 'Ice'),
    'glow': ('#19AFC6', 'Neon', 1.15), 'glow_h': ('#4FE0E6', 'Neon', 1.25), 'glow_m': ('#1A8CA6', 'Neon', 1.0), 'glow_d': ('#125F80', 'Neon', .8), 'shade': ('#0B2638', 'SmoothPlastic'),
    'snow': ('#D3E0EC', 'Snow'), 'print': ('#8FA4BC', 'Snow'), 'rock': ('#43506A', 'Slate'), 'rock_d': ('#262F42', 'Basalt'),
    'bone': ('#D6CDB6', 'SmoothPlastic'), 'tusk': ('#E3D3AE', 'SmoothPlastic'), 'tusk_d': ('#A88C62', 'SmoothPlastic'), 'hole': ('#0C1119', 'SmoothPlastic'),
    'fur': ('#6E5644', 'Fabric'), 'fur_d': ('#453630', 'Fabric'), 'fur_l': ('#C9BFB0', 'Fabric'), 'fur_g': ('#727A88', 'Fabric'),
    'wood': ('#6A4E36', 'Wood'), 'wood_d': ('#40312A', 'Wood'), 'rope': ('#A58B60', 'Fabric'), 'canvas': ('#B9652E', 'Fabric'), 'canvas_d': ('#7C4326', 'Fabric'),
    'iron': ('#4A4E58', 'Metal'), 'gold': ('#C8963C', 'Metal'), 'lamp': ('#FFB35C', 'Neon', 1.9), 'fire': ('#FF8A32', 'Neon', 1.5),
    'fish': ('#7E94A0', 'SmoothPlastic'), 'fish_d': ('#0F3048', 'SmoothPlastic'), 'feather': ('#565D78', 'Fabric'), 'feather_l': ('#C6C4CC', 'Fabric'), 'egg': ('#CFE3DC', 'SmoothPlastic'),
    'sky': ('#B9D9F2', 'Neon', .95), 'water': ('#0E4257', 'Glass'),
}
G = {}
NOW = ['']
MERGE = {'fall_great': {'abyss': 'ice_d'}, 'fall_left': {'abyss': 'ice_d'}, 'fall_right': {'abyss': 'ice_d'},  # close colours share one mesh: model -> {colour: the colour it is drawn with}
    'door': {'abyss': 'ice_d', 'snow': 'ice_l'}, 'curtain': {'abyss': 'ice_d', 'snow': 'ice_l'}, 'column': {'snow': 'ice_l', 'abyss': 'ice_d'}, 'shards': {'abyss': 'ice_d'},
    'arch': {'abyss': 'ice_d'}, 'camp': {'wood_d': 'wood', 'fur_d': 'fur', 'rope': 'fur_l', 'rock': 'iron', 'lamp': 'fire', 'canvas_d': 'canvas'}, 'fangs': {'abyss': 'ice_d'},
    'icehole': {'wood_d': 'wood', 'crate': 'wood', 'rope': 'fur', 'fur_l': 'fur', 'fish_d': 'iron', 'ice_d': 'ice'}, 'needles': {'wood_d': 'wood', 'egg': 'feather_l', 'iron': 'rock_d', 'feather_l': 'feather_l', 'ice': 'ice_l'},
    'crag': {'wood_d': 'wood', 'egg': 'feather_l', 'ice': 'ice_l', 'feather': 'rock_d'}, 'bivouac': {'wood_d': 'wood', 'fur': 'canvas_d', 'fur_l': 'rope', 'iron': 'rock_d'},
    'throne': { 'rock': 'abyss', 'gold': 'tusk_d', 'tusk_d': 'tusk_d'}, 'mammoth': {}, 'bones': {'hole': 'tusk_d'}, 'furbed': {'fur_d': 'fur'},
    'packden': {'fur_d': 'fur', 'fur_g': 'fur', 'wood_d': 'fur'}, 'burrow': {'fur_d': 'fur_g'},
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


def log(m, a, b, r, seed, n=6, inner='bark_l'):
    """a snapped trunk from a to b, slightly bent, its far end torn into splinters"""
    q = random.Random(seed); a, b = Vector(a), Vector(b); d = b - a; L = d.length; t = d / L; e = t.orthogonal().normalized(); w = t.cross(e)
    tube(m, [a, a + d * .5 + e * q.uniform(-.5, .5), b], [r * .9, r * 1.08, r * .82], n)
    for k in range(4):
        g = 2 * pi * k / 4 + q.uniform(-.4, .4); o = (e * math.cos(g) + w * math.sin(g)) * r * .45
        c = b + o - t * .2; h = q.uniform(.7, 1.9); z = (t + o * .16).normalized()
        add(inner, [c + (e * math.cos(g + j) + w * math.sin(g + j)) * r * .5 for j in (0, 2.1, 4.2)] + [c + z * h], [(0, 1, 3), (1, 2, 3), (2, 0, 3)])


def bones_(c, n, seed, r=2.5, M=None):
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
        T = at(*c, *t); V = []; ks = 8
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


# ---------------------------------------------------------------------------------------------------------------- ice
def cut(pts, M=None, body='ice_d', edge='ice_l', w=.22, snow=None):
    """a block of ice: the convex hull of pts with bright chamfers; `snow` = snow lies on its faces that look up"""
    b = bmesh.new()
    for p in pts:
        b.verts.new(p)
    r = bmesh.ops.convex_hull(b, input=b.verts); bmesh.ops.delete(b, geom=list(set(r['geom_interior'] + r['geom_unused'])), context='VERTS')
    bmesh.ops.dissolve_limit(b, angle_limit=.12, verts=b.verts, edges=b.edges)
    old = [(f.normal.copy(), f.calc_center_median()) for f in b.faces]
    bmesh.ops.bevel(b, geom=list(b.edges), offset=w, segments=1, affect='EDGES', profile=.5, clamp_overlap=True)
    b.normal_update(); b.verts.index_update(); A = {}
    for f in b.faces:
        own = any(f.normal.dot(n) > .9995 and abs((f.calc_center_median() - c).dot(n)) < .02 for n, c in old)
        k = f.normal.z * .75 - f.normal.x * .45 - f.normal.y * .25
        A.setdefault((snow if snow and f.normal.z > .72 else (('ice' if k > .42 else 'abyss' if k < -.28 else 'ice_d') if body == 'facet' else body)) if own else edge if f.normal.z > .3 or body != 'facet' else 'ice', []).append([v.index for v in f.verts])
    V = [v.co.copy() for v in b.verts]
    for m, F in A.items():
        use = sorted({i for f in F for i in f}); n = {v: i for i, v in enumerate(use)}; add(m, [V[i] for i in use], [[n[i] for i in f] for f in F], False, M)
    b.free()


def shard(c, r, h, lean, seed, body='facet', snow='snow', n=5, w=.2, z0=-3, k=.72):
    """a broken piece of the glacier standing on the ground: a swollen waist, a slanting torn head; lean = (x, y) of its head"""
    q = random.Random(seed); body = 'facet'; ph = q.uniform(0, 6); P = []; t = q.uniform(0, 6.3); w = min(w, .2) * (1 if r > 1.6 else .7)
    A = [ph + 2 * pi * (j + q.uniform(-.3, .3)) / n for j in range(n)]
    for f, g in ((None, 1), (q.uniform(.3, .5), 1.1), (1, k)):
        for a in A:
            e = r * g * q.uniform(.78, 1.14); u = 0 if f is None else f
            z = z0 if f is None else h * f * q.uniform(.75, 1.2) if f < 1 else h + math.cos(a - t) * r * q.uniform(.3, .8) - (h * q.uniform(.05, .3) if q.random() < .3 else 0)
            P.append((c[0] + lean[0] * u + math.cos(a) * e, c[1] + lean[1] * u + math.sin(a) * e, c[2] + z))
    cut(P, None, body, 'ice_l', w, snow)


def icicle(p, L, r, m='ice', n=5, bend=(0, 0)):
    """hangs from p (its root goes 1.2 r up into what holds it), swollen rings, a sharp tip"""
    x, y, z = p; ph = (x * 7 + y * 3) % 6; vs = []; T = ((-1.2 * r / L, 1.25), (0, 1.1), (.22, .74), (.5, .5), (.74, .28), (1, .0))
    for t, k in T[:-1]:
        vs += [(x + bend[0] * t * t + math.cos(ph + 2 * pi * j / n) * r * k, y + bend[1] * t * t + math.sin(ph + 2 * pi * j / n) * r * k, z - t * L) for j in range(n)]
    vs.append((x + bend[0], y + bend[1], z - L)); k = len(T) - 1
    add(m, vs, [(i * n + j, (i + 1) * n + j, (i + 1) * n + (j + 1) % n, i * n + (j + 1) % n) for i in range(k - 1) for j in range(n)] + [((k - 1) * n + j, k * n, (k - 1) * n + (j + 1) % n) for j in range(n)], True)


def smooth(t):
    t = max(0, min(1, t)); return t * t * (3 - 2 * t)


def skirt(m, x, w, z, L, y0, out, q, teeth=5):
    """drapery of ice: runs over a ledge at height z, stands `out` studs before y0 and ends in a torn hem of icicles"""
    n = teeth * 2; vs = []; ph = q.uniform(0, 6); H = [q.uniform(.45, 1.0) * (1 if i % 2 else .18) * (1 - .45 * abs(i / n * 2 - 1) ** 2) for i in range(n + 1)]
    for r, (dz, o) in enumerate(((4.2, -1.3), (1.4, .3), (-.4, .92), (-1.7, 1.0), (None, .93))):
        for i in range(n + 1):
            u = i / n * 2 - 1; k = math.sqrt(max(0, 1 - .8 * u * u)); fold = .32 * (1 if i % 2 else -1) * (r > 0); zz = z + (dz if dz is not None else -1.7 - L * H[i]) + (1.3 * math.sin(u * 2.6 + ph) - .35 * u * u + .4 * math.sin(i * 2.1 + ph) * (r == 0)) * (r < 4)
            vs.append((x + u * w / 2 * (.9 + .1 * (r > 1)), y0 - out * o * k - fold * k + (1 - k) * 1.2, zz))
    c = n + 1; add(m, vs, [(r * c + i, (r + 1) * c + i, (r + 1) * c + i + 1, r * c + i + 1) for r in range(4) for i in range(n)], True)
    add(m, [(X, Y + .35, Z) for X, Y, Z in vs[2 * c:]], [(r * c + i, r * c + i + 1, (r + 1) * c + i + 1, (r + 1) * c + i) for r in range(2) for i in range(n)], True)


def fall(W, H, seed, tiers, streams, dense=1.0):
    """a frozen waterfall, W wide at the foot and H high: a glowing depth, round streams frozen one over another, torn
    drapery over the ledges, mounds and broken blocks at the foot. tiers = [(height, step out)]"""
    q = random.Random(seed); D0 = 3.4

    def front(x, z):  # how far the ice stands out at (x, z)
        u = x / (W / 2); d = D0 * math.sqrt(max(0, 1 - (u * .92) ** 2)) + .8 * math.sin(x * .55 + seed)
        for k, (h, s) in enumerate(tiers):
            d += s * smooth((h + 2.6 * math.sin(x * .24 + k * 2 + seed) - z) / 2.6 + .5)
        return -d
    # the depth: it glows low and in the middle, the dark streams close it at the sides and at the top
    sheet('glow', lambda u, v: ((u - .5) * W * .84 * (1 - .22 * v), front((u - .5) * W * .8, H * .8 * v - 2) + 1.5, H * .8 * v - 2), 12, 7, off=.5)
    # the streams: (centre, half width, count, how high, colour, radius)
    for c, hw, n, zt, m, r0 in streams:
        for i in range(n):
            u = (i + .5) / n * 2 - 1; x0 = (c + u * hw + q.uniform(-.3, .3) * hw / n) * W / 2; r = r0 * q.uniform(.65, 1.3); ph = q.uniform(0, 6)
            top = H * zt + q.uniform(-1, 1); P = []; R = []; N = 7
            for k in range(N + 1):
                t = k / N; z = top + (-2.5 - top) * t; x = x0 * (.8 + .24 * t) + .5 * math.sin(ph + t * 5)
                P.append((x, front(x, z) + (0 if m == 'ice_l' else .8) + (3 if k == 0 else 0), z)); R.append(r * (.62 if m == 'ice_d' and abs(x) < W * .3 and t > .32 and i % 3 else 1) * (.7 + .5 * t) * (1 + .16 * math.sin(ph * 3 + k * 2.2)))
            tube(m, P, R, 6 if r0 > 1 else 5, caps=False)
    # light in the seams between the streams
    for i in range(max(3, int(W / 7))):
        x0 = ((i + .5) / max(3, int(W / 7)) * 2 - 1) * W * .36 + q.uniform(-1.4, 1.4); a, b = q.uniform(1, 5), H * q.uniform(.45, .78); ph = q.uniform(0, 6)
        tube('glow_h' if i % 2 else 'glow', [(x0 * (1.02 - .2 * t) + .5 * math.sin(ph + t * 5), front(x0, a + (b - a) * t) + .15, a + (b - a) * t) for t in (0, .2, .4, .6, .8, 1)], [.1, .62, .8, .62, .42, .05], 5, caps=False)
    # the ledges: torn drapery, no two on one line
    for k, (h, s) in enumerate(tiers):
        x = -W * .47
        while x < W * .47:
            w = q.uniform(4.5, 11); X = x + w / 2; z = h + 2.6 * math.sin(X * .24 + k * 2 + seed) + q.uniform(-1.6, 1.6)
            if q.random() < .93:
                skirt(('ice', 'ice_l', 'ice', 'ice_l', 'ice_d')[q.randrange(5)], X, w * 1.25, z, q.uniform(4.5, 10) * (.8 + .06 * w), front(X, z - 2.4) + 1.1, q.uniform(1.6, 2.6), q, max(3, int(w / 1.5)))
            x += w * q.uniform(.72, 1.05)
    # the foot: the ice runs out over the lake in broad lobes; broken blocks, snow
    for i in range(max(3, int(W / 8))):
        x = q.uniform(-.5, .5) * W; r = q.uniform(2.4, 5); y = front(x * .8, 0) + .8
        lathe(('ice', 'ice_l', 'ice_d')[i % 3], [(r * 1.5, -1.5), (r * 1.4, .25), (r * 1.0, .9), (r * .62, 1.7 + r * .2), (r * .2, 2.2 + r * .5)], 9, at(x, y, 0, s=(1, .75, 1)), wob=.12, seed=i + seed)
    for i in range(max(5, int(W / 5))):
        s = -1 if i % 2 else 1; side = i < 4; x = s * (W * .5 + q.uniform(-2, 2.4)) if side else q.uniform(-.5, .5) * W; y = front(0, 0) * (.75 if side else 1) - q.uniform(-1.4, 1.6)
        shard((x, y, 0), q.uniform(1.6, 3.0) if side else q.uniform(.9, 1.8), q.uniform(2.5, 9) if side else q.uniform(.8, 2.2), (q.uniform(-1.4, 1.4), q.uniform(-1, .6)), seed * 10 + i, 'ice' if side else 'ice_d', w=.13)


def fall_great():
    fall(50, 48, 3, [(35, 2.0), (22, 2.6), (9, 2.6)], [(0, .98, 15, 1.0, 'ice_d', 2.1), (-.6, .24, 5, 1.0, 'ice', 1.3), (.08, .2, 5, 1.0, 'ice', 1.35), (.72, .17, 4, 1.0, 'ice', 1.2),
                                                        (-.62, .13, 3, .99, 'ice_l', .6), (.1, .12, 3, .99, 'ice_l', .66), (.72, .08, 2, .99, 'ice_l', .6)])


def fall_left():
    fall(30, 46, 11, [(32, 2.0), (17, 2.6)], [(0, .98, 9, 1.0, 'ice_d', 2.0), (-.4, .3, 4, 1.0, 'ice', 1.2), (.55, .22, 3, 1.0, 'ice', 1.1), (-.35, .14, 3, .99, 'ice_l', .62), (.6, .1, 2, .99, 'ice_l', .55)])


def fall_right():
    fall(23, 44, 23, [(33, 1.6), (22, 1.8), (9, 2.2)], [(0, .98, 7, 1.0, 'ice_d', 1.9), (.2, .35, 4, 1.0, 'ice', 1.15), (.15, .2, 3, .99, 'ice_l', .6), (-.6, .1, 1, .99, 'ice_l', .55)])


def arch():
    """a bridge of ice over the hall: 122 between its feet, its crown 37 high; icicles under it, snow on its back"""
    q = random.Random(8); N = 26; m = 9; X, F, T = [], [], []; ring_ = []
    for i in range(N + 1):
        t = pi * i / N; c, s = math.cos(t), max(0, math.sin(t)); x = -61 * math.copysign(abs(c) ** .8, c); z = -6 + 46 * s ** .72; r = (3.0 + 6.0 * abs(c) ** 1.9) * q.uniform(.86, 1.16)
        ring_.append((Vector((x + 1.4 * math.sin(i * 1.7), 3.4 * math.sin(t * 2) + 1.2 * math.sin(i * 2.3), z + 1.3 * math.sin(i * 1.1 + 1) * s)), r))
    vs = []
    for i, (p, r) in enumerate(ring_):
        d = (ring_[min(i + 1, N)][0] - ring_[max(i - 1, 0)][0]).normalized(); e = Vector((0, 1, 0)); u = d.cross(e).normalized(); u = u if u.z > 0 or abs(u.z) < .2 else -u
        if i == 0 or i == N:
            u = Vector((d.z if i else -d.z, 0, abs(d.x)))
        for j in range(m):
            a = 2 * pi * j / m; k = q.uniform(.76, 1.2); vs.append(p + e * math.cos(a) * r * 1.05 * k + u * math.sin(a) * r * .8 * k)
    fa = [(i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j) for i in range(N) for j in range(m)]
    for i in range(N):  # snow on the flat back, bright shoulders, a deep belly
        for j in range(m):
            f = fa[i * m + j]; hi = abs(i + .5 - N / 2) < N * .36
            k = 'snow' if j in (1, 2) and hi else 'ice_l' if j in (0, 3) else 'ice' if j in (4, 8) else 'ice_d'
            add(k, [vs[v] for v in f], [(0, 1, 2, 3)])
    for i in (1, 2, 3, N - 3, N - 2, N - 1):  # the feet: old drips run down into the ground, both sides
        p, r = ring_[i + (1 if i < 9 else -1)]; o = -1 if i < 9 else 1
        for k, yy in enumerate((-1.02, 1.02, -.8)):
            x = p.x - o * (i % 3 - 1) * 1.2 + q.uniform(-1, 1); z = p.z + q.uniform(-2, 2); y = p.y + yy * r; w = q.uniform(.7, 1.3)
            tube(('ice', 'ice_l', 'ice')[k], [(x - o * 1.4, y - yy * 1.2, z + 2), (x, y, z - 1), (x + o * .8, y + yy * .5, z * .55), (x + o * 1.4, y + yy * 1.2, z * .2 + .6), (x + o * 1.6, y + yy * 2.2, -3)], [w * .5, w * .8, w, w * 1.2, w * 1.7], 5, caps=False)
    for i in range(5, N - 4, 2):  # drifts on its back
        p, r = ring_[i]; rock('snow', (p.x + q.uniform(-1, 1), p.y + q.uniform(-.8, .8), p.z + r * .66), (q.uniform(2.6, 4.4), r * .8, .9), 60 + i, 11)
    for i in range(3, N - 2):
        p, r = ring_[i]
        if q.random() < .6:
            skirt(q.choice(('ice_l', 'ice')), p.x, q.uniform(5, 9), p.z - r * .5, q.uniform(4, 8), p.y - r * .55, 1.0, q, 4)
        for j in range(q.choice((1, 2, 3, 3, 4))):
            x = p.x + q.uniform(-2.2, 2.2); L = q.uniform(1.6, 5.2) + (4.5 if q.random() < .22 else 0); icicle((x, p.y + q.uniform(-.7, .7) * r, p.z - r * .6), L, .28 + L * .075, 'ice_l' if q.random() < .55 else 'ice', 5)
    for s, p in ((-1, ring_[2][0]), (1, ring_[-3][0])):  # broken blocks at the feet
        for k in range(4):
            shard((p.x + s * 6 + q.uniform(-2, 4) * s, -1 + q.uniform(-1, 1.6), 0), q.uniform(1.6, 2.8), q.uniform(2, 8), (q.uniform(-1, 1), q.uniform(-1, 1)), 90 + k + s * 9)


def icicles(v):
    q = random.Random(40 + v); W = (9, 6)[v]
    lathe('ice_d', [(W * 1.15, 3), (W * .95, .2), (W * .62, -1.2), (W * .25, -2.0), (.1, -2.2)], 10, wob=.12, seed=v)
    for k in range((19, 11)[v]):
        a = k * 2.4; d = W * .84 * math.sqrt((k + .4) / (19, 11)[v]); L = ((17, 13)[v] * (1 - (d / W) ** 1.3 * .72)) * q.uniform(.55, 1.05); z = -2.0 + 2.6 * (d / W) ** 2
        icicle((math.cos(a) * d, math.sin(a) * d, z), L, .45 + L * .085, ('ice', 'ice_l', 'ice')[k % 3], 5 if L > 9 else 4)


def column():
    """a pillar grown together of ice that dripped for a thousand years: 40 high (scaled to the ceiling)"""
    q = random.Random(5)
    lathe('ice_d', [(6.2, -4), (5.6, 1), (4.0, 4), (3.1, 9), (2.5, 16), (2.3, 22), (2.8, 28), (3.8, 33), (5.6, 37), (7.6, 42)], 11, wob=.1, seed=3)
    for k in range(9):
        a = 2 * pi * k / 9 + q.uniform(-.2, .2); e = lambda r: (math.cos(a + r * .02) * r, math.sin(a + r * .02) * r); m = 'ice_l' if k % 3 == 0 else 'ice'; w = q.uniform(.7, 1.15)
        tube(m, [(*e(7.4), 41), (*e(4.9), 36), (*e(3.3), 29), (*e(2.5), 21), (*e(2.9), 13), (*e(3.8), 6), (*e(5.6), 1.4), (*e(7.2), -3)], [w * v for v in (1.5, 1.3, 1, .75, .85, 1.1, 1.4, 1.7)], 4, caps=False)
    for k in range(6):
        a = 2 * pi * k / 8 + .3; d = q.uniform(4.2, 6.6); icicle((math.cos(a) * d, math.sin(a) * d, 36), q.uniform(5, 13), q.uniform(.6, 1.1), 'ice_l' if k % 2 else 'ice')
    for x, w, z, y in ((-4.6, 6.4, 33, -3.0), (4.8, 6, 34.2, -2.8), (0, 7, 35.4, -5.2), (.6, 5, 24, -1.8)):
        skirt('ice_l' if x > 0 else 'ice', x, w, z, 6.5, y + .6, 1.6, q, 3)
    for k in range(3):
        a = -pi / 2 + (k - 1) * 1.2; shard((math.cos(a) * 6.4, math.sin(a) * 6.4, 0), q.uniform(1.4, 2.2), q.uniform(2, 5), (math.cos(a) * .8, math.sin(a) * .8), 60 + k)


def curtain():
    """a small frozen fall on a plain wall: 26 wide, 34 high (scaled to the ceiling), no light in it"""
    q = random.Random(44); f = lambda x, z: -2.2 * math.sqrt(max(0, 1 - (x / 14) ** 2)) - 2.4 * smooth((14 - z) / 6) - 1.2 * smooth((25 - z) / 5)
    for i in range(9):
        x = -11.4 + i * 2.85 + q.uniform(-.5, .5); m = ('ice_d', 'ice', 'ice_d', 'ice_d', 'ice_l')[i % 5]; r = (.8 if m == 'ice_l' else 1.35) * q.uniform(.85, 1.3); tall = 36 - .055 * x * x + q.uniform(-1, 1); ph = q.uniform(0, 6)
        tube(m, [(x * (.8 + .22 * t) + .5 * math.sin(ph + t * 5), f(x, tall * (1 - t)) + (3 if t == 0 else .6), tall * (1 - t) - 3 * t) for t in (0, .12, .3, .5, .7, .88, 1)], [r * v for v in (.8, .8, .9, 1, 1.15, 1.3, 1.6)], 4, caps=False)
    for x, w, z in ((-7, 8, 27), (3, 9, 29), (9, 6, 22), (-9.4, 6, 15), (-1, 8, 16.5), (6.4, 8, 11.6), (-4.6, 7, 7)):
        skirt(('ice', 'ice_l')[int(x * 7) % 2], x, w, z, 6.5, f(x, z - 2.4) + .8, 1.7, q, 3)
    for x, r, h in ((-12, 2.2, 6), (11.6, 2.4, 8), (4, 1.4, 2.4)):
        shard((x, -3.4 if abs(x) > 9 else -6, 0), r, h, (.4, -.4), int(400 + x))


def serac(v):
    """walls of the glacier broken into standing blocks, their edges bright, snow on their heads"""
    B = ([((-10, 1, 0), 4.6, 15, (-1, 0)), ((-3, 3, 0), 5.4, 25, (.6, 1)), ((5.5, 2, 0), 5.0, 19, (1.4, .6)), ((12, 3, 0), 4.0, 11, (1, 0)), ((-7, -3.6, 0), 2.8, 7.5, (-.6, -.8)), ((1.6, -3.4, 0), 3.2, 10, (.2, -.8)), ((8.6, -3.6, 0), 2.4, 5, (.9, -.6))],
         [((-7, 2, 0), 4.6, 12, (-1.6, .4)), ((.5, 3, 0), 5.6, 17, (-.4, .6)), ((8.6, 2, 0), 4.4, 27, (1.6, .8)), ((-2.6, -3.6, 0), 2.6, 6, (-.6, -.6)), ((5, -3.2, 0), 3.0, 11, (.8, -.5)), ((13.4, 0, 0), 3.0, 14, (2, 0))],
         [((-13, 2, 0), 4.0, 8, (-1, .4)), ((-6.4, 2, 0), 4.6, 13, (-.8, .4)), ((1.4, 3, 0), 4.8, 9, (.4, .6)), ((8, 2, 0), 4.4, 14, (.6, .4)), ((14.6, 2.4, 0), 3.4, 7, (1.4, 0)), ((-1.6, -2.6, 0), 2.6, 4, (0, -.6)), ((10, -2.8, 0), 2.2, 3.4, (.4, -.5))])[v - 1]
    for k, (c, r, h, l) in enumerate(B):
        shard(c, r, h, l, v * 100 + k, ('ice_d', 'abyss', 'ice')[(k * 2 + v) % 3], n=5 + k % 2, w=.3, z0=-6)


def floe(v):
    """lies flat on the lake: a window into the deep ice, bright cracks of different width; v 1: a giant fish under it"""
    q = random.Random(70 + v); R = (15, 11, 7)[v]; n = 24; P = []; f0 = q.uniform(0, 6)
    for k in range(n):
        a = 2 * pi * k / n; r = R * (.86 + .16 * math.sin(2 * a + f0) + .1 * math.sin(5 * a + f0 * 2) + q.uniform(-.05, .05)); P.append((math.cos(a) * r * 1.25, math.sin(a) * r * .85))
    add('ice_d', [(x, y, .05) for x, y in P], [tuple(range(n))]); add('abyss', [(x * .62 + .6, y * .58, .08) for x, y in P], [tuple(range(n))])
    if v == 1:  # the shadow of an old pike in the depth
        O = [(8, 0), (7.4, .55), (5.6, 1.0), (3, 1.3), (0, 1.35), (-2.6, 1.05), (-3.4, 1.9), (-4.6, 1.75), (-5, .7), (-6.4, .5), (-8.6, 1.9), (-8, .1), (-8.7, -1.7), (-6.4, -.4), (-4, -.75), (-4.8, -1.9), (-3.2, -1.6), (-2, -1.15), (1.6, -1.3), (2.2, -2.3), (3.4, -1.25), (5.6, -.9), (7.4, -.4)]
        O = [Vector((x * 1.05, y * 1.15 + .03 * x * x - 1, .1)) for x, y in O]; add('shade', O, [t for t in tessellate_polygon([O])])
    for k in range((5, 5, 3)[v]):  # cracks: from a rim into the middle, forked, thin to nothing
        a = 2 * pi * k / 5 + q.uniform(-.4, .4); p = Vector((math.cos(a) * R * .95, math.sin(a) * R * .66)); d = -p.normalized(); w = q.uniform(.12, .38)
        for j in range(q.choice((3, 4, 5))):
            g = q.uniform(-.65, .65); e = Vector((d.x * math.cos(g) - d.y * math.sin(g), d.x * math.sin(g) + d.y * math.cos(g))); z = p + e * q.uniform(2, 5); s = Vector((-e.y, e.x)); w2 = w * q.uniform(.45, .85)
            add('ice_l', [(*(p - s * w), .12), (*(p + s * w), .12), (*(z + s * w2), .12), (*(z - s * w2), .12)], [(0, 3, 2, 1)])
            if j == 1:
                f = p + (e + s * q.choice((-1, 1))).normalized() * q.uniform(2, 4); add('ice_l', [(*(p - s * w * .5), .12), (*(p + s * w * .5), .12), (*f, .12)], [(0, 1, 2), (2, 1, 0)])
            p, w = z, w2


def shards():
    q = random.Random(12)
    for k in range(5):
        a, d = k * 2.4, 1 + 2.6 * math.sqrt(k); shard((math.cos(a) * d * 1.3, math.sin(a) * d * .8, 0), q.uniform(.6, 1.5), q.uniform(.5, 2.6), (q.uniform(-.8, .8), q.uniform(-.6, .6)), 300 + k, 'facet', None, 5, .14, -1.5)


# -------------------------------------------------------------------------------------------------- furs, wood, lights
def tuft(m, p, d, L, w, M=None):
    p, d = Vector(p), Vector(d).normalized(); e = d.cross(Vector((0, 0, 1))); e = e.normalized() if e.length > .1 else Vector((1, 0, 0)); f = e.cross(d)
    add(m, [p - e * w, p + e * w, p + f * w * .8, p + d * L], [(0, 1, 3), (1, 2, 3), (2, 0, 3)], False, M)


def shag(c, R, h, seed, ms=('fur', 'fur_d', 'fur_l'), M=None, rows=3, L=2.2, arc=(0, 2 * pi)):
    """a heap of furs: a low dome, tufts combed outwards and down over it; R = (x, y) radii"""
    q = random.Random(seed); x, y, z = c; base = at(x, y, z, s=(R[0], R[1], h))
    ball(ms[0], (0, 0, 0), (.96, .96, .96), 9, 3, M @ base if M else base)
    for r in range(rows):
        k = 1 - r / rows * .8; n = max(5, int(2.6 * (R[0] + R[1]) * k / L * .9)); hh = z + h * math.sqrt(max(0, 1 - (k * .95) ** 2)); m = ms[(r + seed) % len(ms)]
        for i in range(n):
            a = arc[0] + (arc[1] - arc[0]) * (i + (r % 2) / 2 + q.uniform(-.2, .2)) / n; tuft(m if q.random() < .75 else ms[(r + 1 + seed) % len(ms)], (x + math.cos(a) * R[0] * k * .92, y + math.sin(a) * R[1] * k * .92, hh), (math.cos(a), math.sin(a), -.25 - .5 * k + q.uniform(-.15, .25)), L * q.uniform(.75, 1.25), L * .36, M)


def hide(m, M, w, l, seed, edge=.16):
    """a stretched pelt in the XY plane of M, l long along Y, its rim torn"""
    q = random.Random(seed); O = [(0, 1), (.28, .84), (.62, 1.02), (.78, .8), (.58, .5), (.62, 0), (.6, -.42), (.86, -.78), (.7, -1.0), (.34, -.8), (.1, -.95), (0, -1.25)]
    O += [(-x, y) for x, y in O[-2:0:-1]]; V = [(x * w / 2 * q.uniform(1 - edge, 1 + edge), y * l / 2 * q.uniform(1 - edge / 2, 1 + edge / 2), q.uniform(-.1, .1)) for x, y in O]; n = len(V)
    add(m, V + [(0, 0, .22), (0, 0, -.12)], [(i, (i + 1) % n, n) for i in range(n)] + [((i + 1) % n, i, n + 1) for i in range(n)], False, M)


def lantern(p, s=1, M=None):
    q = at(*p, s=s); q = M @ q if M else q
    cyl('iron', (0, 0, 0), .62, .22, 6, M=q); cyl('lamp', (0, 0, .24), .42, .95, 6, .34, M=q); cyl('iron', (0, 0, 1.2), .62, .5, 6, .12, M=q)
    for k in range(3):
        a = 2 * pi * k / 3; tube('iron', [(math.cos(a) * .55, math.sin(a) * .55, .1), (math.cos(a) * .5, math.sin(a) * .5, 1.3)], .07, 3, False, q, False)
    tube('iron', [(-.3, 0, 1.6), (-.25, 0, 2.05), (.25, 0, 2.05), (.3, 0, 1.6)], .06, 3, False, q, False)


def crate(M, s=2.2):
    box('wood', (0, 0, s / 2), (s, s, s), M)
    for z in (.14, .86):
        box('wood_d', (0, 0, s * z), (s * 1.06, s * 1.06, s * .13), M)


def fish(M, s=1, m='fish'):
    O = [(1.5, 0, .02), (.7, .42, .3), (-.3, .4, .28), (-1.1, .12, .1)]; vs = []
    for x, y, z in O:
        vs += [(x * s, y * s, .05), (x * s, 0, (z + .1) * s), (x * s, -y * s, .05)]
    vs += [(-1.8 * s, .5 * s, .08), (-1.8 * s, -.5 * s, .08)]
    add(m, vs, [(i * 3 + j, i * 3 + 3 + j, i * 3 + 4 + j, i * 3 + 1 + j) for i in range(3) for j in range(2)] + [(9, 12, 10), (10, 13, 11), (10, 12, 13)], False, M)


def camp():
    """the trappers' camp: an ochre tent, its lantern still burning, the loaded sledge, snow shoes, hides on a stretcher"""
    q = random.Random(3); T = at(3.5, 3, 0, rz=8)
    for s in (-1, 1):  # the tent: open to the front, the cloth sags between the poles
        sheet('canvas', lambda u, v, s=s: (s * (5.6 * v + .25 * math.sin(u * 8)), -5.4 + 10.8 * u - (.7 if v > .9 else 0), 8.2 - 8.4 * v - .7 * math.sin(v * pi) - .35 * math.sin(u * pi)), 5, 4, off=.12, M=T)
        tube('wood_d', [(s * 5.9, -5.7, -1), (-s * .9, -5.9, 9.6)], .26, 5, M=T)
        sheet('canvas_d', lambda u, v, s=s: (s * (.3 + 5.0 * v), -5.5 + 1.5 * u * v, 7.6 - 7.4 * v * (1 - .1 * u)), 3, 4, off=.1, M=T)  # the flaps, turned back
        tube('rope', [(s * 5.2, -4.6, 1.2), (s * 8.2, -6.6, -.6)], .1, 3, M=T, caps=False)
    tube('wood_d', [(0, -6.2, 8.5), (0, 5.6, 8.3)], .24, 5, M=T); add('canvas_d', [(-5.6, 5, 0), (5.6, 5, 0), (0, 5.2, 8.1)], [(0, 1, 2), (2, 1, 0)], False, T)
    shag((0, 1, .2), (3.6, 4.4), .9, 4, ('fur', 'fur_l', 'fur_d'), T, 2)
    lantern((1.0, -4.2, .1), 1.5, T); tube('iron', [(0, -5.6, 8.3), (0, -5.7, 6.9)], .07, 3, M=T); lantern((0, -5.7, 4.2), 1.25, T)
    S = at(-9.6, -1.6, 0, rz=-24)  # the sledge
    for s in (-1, 1):
        tube('wood', spline([(s * 1.9, 5.4, .3), (s * 1.9, -3, .3), (s * 1.9, -5.8, .9), (s * 1.7, -7.2, 2.9), (s * 1.5, -6.6, 4.1)], 2), .26, 5, M=S)
        for y in (-3, .6, 4.2):
            tube('wood_d', [(s * 1.9, y, .3), (s * 1.6, y, 1.6)], .2, 4, M=S)
        tube('wood', [(s * 1.6, 4.6, 1.6), (s * 1.7, 6.2, 5.2)], .22, 4, M=S)
    tube('wood', [(-1.7, 6.2, 5.2), (1.7, 6.2, 5.2)], .24, 4, M=S); tube('wood', [(-1.6, -6.7, 4.1), (1.6, -6.7, 4.1)], .22, 4, M=S)
    for k in range(5):
        box('wood', (-1.6 + k * .8, .2, 1.75), (.62, 9.6, .22), S)
    crate(S @ at(-.5, 2.8, 1.9, rz=6), 2.4); crate(S @ at(.4, -.4, 1.9, rz=-9), 2.0); shag((0, -3, 2.2), (1.5, 1.4), 1.3, 5, ('fur_l', 'fur', 'fur'), S, 2, 1.3)
    for y in (2.8, -.4):
        tube('rope', [(-1.8, y, 1.7), (-1.4, y, 4.2), (.4, y, 4.6), (1.5, y, 4.0), (1.8, y, 1.7)], .11, 3, M=S, caps=False)
    H = at(12.2, 1.2, 0, rz=-24, rx=-12)  # the stretcher with a hide
    for s in (-1, 1):
        tube('wood', [(s * 2.7, 0, -1.5), (s * 2.4, 0, 8)], .24, 5, M=H); tube('wood', [(-3.1, 0, 4.2 + s * 3.0), (3.1, 0, 4.2 + s * 3.0)], .2, 4, M=H)
    hide('fur_l', H @ at(0, -.1, 4.2, rx=90), 4.3, 5.0, 4)
    for x, z in ((-1.6, 6.2), (1.6, 6.2), (-1.5, 1.9), (1.5, 1.9)):
        tube('rope', [(x, -.1, z), (x * 1.55, 0, z * 1.02)], .07, 3, M=H, caps=False)
    F = at(-2.6, -7.2, 0)  # the fire in a ring of stones
    for k in range(7):
        a = 2 * pi * k / 7; rock('rock', (math.cos(a) * 1.7, math.sin(a) * 1.7, .2), (.72, .6, .6), k, 9, M=F)
    for k in range(4):
        a = k * 1.6 + .3; tube('wood_d', [(math.cos(a) * 1.3, math.sin(a) * 1.3, .2), (-math.cos(a) * .3, -math.sin(a) * .3, 1.1)], .24, 4, M=F)
    for k in range(6):
        a = k * 1.05; tuft('fire', (math.cos(a) * .55, math.sin(a) * .55, .35), (-math.cos(a) * .22, -math.sin(a) * .22, 1), q.uniform(1.4, 2.8), .42, F)
    for k, (x, rz) in enumerate(((8.6, 12), (10.2, -10))):  # snow shoes stuck in the snow
        M = at(x, -4.6 + k, 2.6, rz=rz, rx=80); O = [(math.cos(a) * 1.0, math.sin(a) * 2.6 - (.7 if math.sin(a) < -.9 else 0), 0) for a in [2 * pi * j / 10 for j in range(11)]]; tube('wood', O, .15, 4, M=M, caps=False)
        for j in (-1.2, 0, 1.2):
            tube('rope', [(-.9, j, 0), (.9, j, 0)], .07, 3, M=M, caps=False)
        tube('rope', [(0, -2.4, 0), (0, 2.4, 0)], .07, 3, M=M, caps=False)
    crate(at(-1.6, 6.4, 0, rz=20), 2.8); crate(at(-4.6, 7.2, 0, rz=-8), 2.2)


def fangs():
    """the Mouth of Icicles: the way out between long teeth of ice, 26 wide and 17 high in the middle"""
    q = random.Random(17)
    for s in (-1, 1):
        for k, (x, r, h) in enumerate(((16.6, 3.2, 21), (21, 3.6, 25), (14.8, 1.9, 7.5), (19.4, 2.2, 5))):
            shard((s * x, (1.5, 3, -2.4, -4)[k], 0), r, h, (s * (-1.8, .6, .4, 1)[k], .4), 700 + k + s * 5, ('ice_d', 'abyss', 'ice', 'ice')[k], w=.26, z0=-6)
    for k in range(27):
        x = -19.5 + k * 1.5; u = abs(x) / 19.5; L = (3.2 + 8.5 * u ** 1.7) * q.uniform(.7, 1.15) * (1.25 if k % 4 == 1 else .85); icicle((x, 1.2 * math.sin(k * 2.1), 24.5 + 1.2 * math.cos(k * 1.3)), L, .5 + L * .09, 'ice_l' if k % 3 == 1 else 'ice')
    for k in range(9):
        x = -18 + k * 4.5; ball('ice_d' if k % 2 else 'ice', (x, 1.4, 26.2), (3.2, 3.6, 2.6), 8, 4)


def door():
    """the mouth of a passage: leaning blocks of ice at both sides, a fringe of icicles over it; 23 clear, 14 high"""
    q = random.Random(27)
    for s in (-1, 1):
        shard((s * 18.2, 1, 0), 3.2, 19, (-s * 1.6, 0), 800 + s, 'ice_d', w=.26, z0=-5); shard((s * 22.4, 2, 0), 3.8, 23, (-s * 1.6, 0), 810 + s, 'abyss', w=.26, z0=-5); shard((s * 18.4, -4, 0), 1.9, 6, (s * 1, -.5), 820 + s, 'ice', w=.16)
    for k in range(13):
        x = -15 + k * 2.5; u = abs(x) / 15; z = 20.4 + 1.4 * (1 - u * u); L = min(z - 18.0, 3.6 * q.uniform(.7, 1.3)) if u < .8 else 6; icicle((x, q.uniform(-1, 1), z), L, .42 + L * .1, 'ice_l' if k % 2 else 'ice')
    tube('ice_d', spline([(-20, .6, 17), (-10, 0, 21), (0, .4, 22.6), (10, 0, 21), (20, .6, 17)], 3), [2.4, 2.1, 1.9, 2.2, 1.7, 2.0, 1.8, 2.2, 1.9, 2.0, 1.8, 2.2, 2.4], 7)


def icehole():
    """fishing on the lake: chopped blocks round the hole (one with a fish in it), a stool, a rod, a catch, a warm lantern"""
    q = random.Random(9); R = 5.0
    for k in range(11):
        a = 2 * pi * k / 11 + q.uniform(-.1, .1); s = q.uniform(.8, 1.35)
        if k in (8, 9):
            continue
        M = at(math.cos(a) * R, math.sin(a) * R, .2, rz=math.degrees(a) + q.uniform(-18, 18), rx=q.uniform(-10, 10), ry=q.uniform(-12, 12)); cut([(x * .95 * s, y * 1.3 * s, z * s) for x in (-1, 1) for y in (-1, 1) for z in (-.5, 1.1)], M, 'ice' if k % 3 else 'ice_d', 'ice_l', .13, 'snow' if k % 2 else None)
    B = at(-8.4, 2.2, 0, rz=-14); cut([(x * 2.6, y * 1.5, z) for x in (-1, 1) for y in (-1, 1) for z in (-1, 3.6)], B, 'ice', 'ice_l', .2, 'snow')  # the block with a frozen fish
    add('fish_d', [B @ Vector((x * 1.35, -1.54, 1.75 + z * 1.35)) for x, z in ((1.45, 0), (.9, .42), (0, .6), (-.7, .3), (-1.35, .62), (-1.2, 0), (-1.35, -.55), (-.7, -.25), (0, -.5), (.9, -.36))], [tuple(range(9, -1, -1))])
    for M, s in ((at(-7, -3.4, .1, rz=30), 1.2), (at(-5.4, -4.6, .1, rz=80), 1.0), (at(-8.4, -5.0, .1, rz=-20), 1.35)):
        fish(M, s)
    S = at(6.2, -4.6, 0, rz=40); cyl('wood', (0, 0, 1.7), 1.25, .4, 8, M=S); shag((0, 0, 2.1), (1.15, 1.15), .3, 3, ('fur', 'fur_l'), S, 1, .8)
    for k in range(3):
        a = 2 * pi * k / 3; tube('wood_d', [(math.cos(a) * 1.2, math.sin(a) * 1.2, -.3), (math.cos(a) * .5, math.sin(a) * .5, 1.8)], .17, 4, M=S)
    tube('wood', [(7.6, -2.4, -.6), (5.6, -1.5, 3.4), (2.2, -.4, 6.0), (.9, 0, 5.8)], [.2, .16, .1, .05], 4); tube('rope', [(.9, 0, 5.8), (.6, .2, -.8)], .04, 3, caps=False)
    lantern((8.6, -5.4, 0), 1.7); crate(at(9.8, -1.8, 0, rz=24), 2.4); tube('wood_d', [(3.4, 6.2, 0), (4.6, 6.6, 6.2)], .18, 4); tube('iron', [(3.5, 6.23, .4), (3.2, 6.1, -1.4)], [.3, .05], 4)


# ------------------------------------------------------------------------------------------------ the Harpies' Chimney
def nest(M, R, seed, eggs=3):
    q = random.Random(seed)
    for k in range(int(9 * R ** .8)):
        a = k * 2.4 + q.uniform(-.3, .3); r = R * q.uniform(.78, 1.05); z = q.uniform(0, R * .42); L = R * q.uniform(.42, .85); t = a + pi / 2 + q.uniform(-.5, .5); c = Vector((math.cos(a) * r, math.sin(a) * r, z)); d = Vector((math.cos(t), math.sin(t), q.uniform(-.25, .35)))
        tube('wood' if k % 3 else 'wood_d', [c - d * L, c + d * L * .2 + Vector((0, 0, .1 * R)), c + d * L], [.2, .19, .04], 4, False, M, False)
    lathe('wood_d', [(R * .95, -.1 * R), (R * .98, .18 * R), (R * .6, .2 * R), (.1, .06 * R)], 9, M)
    for k in range(eggs):
        a = 2 * pi * k / max(1, eggs) + .6; ball('egg', (math.cos(a) * R * .3, math.sin(a) * R * .3, R * .3), (R * .2, R * .2, R * .28), 8, 5, M)
    for k in range(int(R * 2)):
        a = q.uniform(0, 6.3); p = Vector((math.cos(a) * R, math.sin(a) * R, R * .25)); d = Vector((math.cos(a), math.sin(a), q.uniform(-.2, .9))).normalized(); e = Vector((-math.sin(a), math.cos(a), 0)) * R * .1; L = R * q.uniform(.5, .8); m = 'feather' if k % 2 else 'feather_l'
        add(m, [p, p + d * L * .5 + e, p + d * L, p + d * L * .5 - e], [(0, 1, 2, 3), (3, 2, 1, 0)], False, M)


def stack(c, h, r0, r1, seed, z0=-13):
    """a stack of dark rock tapering up, split along its height, snow and icicles on its ledges -> the top's centre"""
    q = random.Random(seed); x, y = c; r = lambda z: r1 + (r0 - r1) * (1 - max(0, min(1, z / h))) ** 1.5 + (r0 * .22 if z < 0 else 0); z = z0; k = 0
    lean = q.uniform(-1.2, 1.2)
    while z < h - 1:
        th = min(q.uniform(7, 11), h - z); th = h - z if h - z - th < 3 else th
        if z < 0:
            th = 2.5 - z
        for j in range(3):  # three pillars side by side make the shaft of it
            a = 2 * pi * j / 3 + k * .9 + seed; e = r((z + th) if z > 0 else 0) * .5; ra = r(z) * .62; rb = r(z + th) * .6;
            if z < 0:  # the foot: wide and in one line down to the ground
                e, ra, rb = r0 * .62, r0 * .9, r0 * .8
            top = z + th - (q.uniform(.8, 3) if j and z + th < h else 0); P = []
            for f, g, zz in ((0, ra, z - 1.5), (.5, (ra + rb) / 2 * 1.08, z + th * .45), (1, rb, top)):
                for i in range(6):
                    b = 2 * pi * i / 6 + j + seed; m = g * q.uniform(.86, 1.14); P.append((x + lean * max(0, z + th * f) / h + math.cos(a) * e + math.cos(b) * m, y + math.sin(a) * e + math.sin(b) * m, zz + (q.uniform(-.7, .7) if f == .5 else 0)))
            hull('rock' if (j + k) % 3 else 'rock_d', P)
            if z + th > 2:
                rock('snow', (x + lean * (z + th) / h + math.cos(a) * e, y + math.sin(a) * e, top), (rb * .86, rb * .8, .55), seed * 30 + k * 3 + j, 10)
                for i in range(3):
                    b = -pi / 2 + q.uniform(-1.4, 1.4); L = q.uniform(1.5, 4.6); icicle((x + lean * (z + th) / h + math.cos(a) * e + math.cos(b) * rb * .95, y + math.sin(a) * e + math.sin(b) * rb * .95, top + .1), L, .24 + L * .06, 'ice_l' if i else 'ice', 4)
        z += th; k += 1
    return x + lean, y, h


def needles():
    """three stacks under the shaft with the harpies' nests on their heads: 39, 25 and 14 over the ledge's foot"""
    for c, h, r0, r1, R, s in (((1.5, 3), 28, 8.0, 3.6, 6.4, 1), ((-10.4, .6), 13.5, 5.4, 3.0, 5.0, 2), ((10.4, -1.4), 5, 5.0, 3.4, 4.2, 3)):
        x, y, z = stack(c, h, r0, r1, s); nest(at(x, y, z + .6, rz=s * 40), R, s, 3 if s < 3 else 2)
    for k, (a, b, c) in enumerate((((-3.4, 0, 21), (-4.6, -3.6, 12), (-4.0, -4.6, 3)), ((4.0, .4, 18), (5.2, -3.6, 9), (4.6, -5.8, -2)))):  # the climbers' torn ropes
        tube('rope', spline([a, b, c], 3), .16, 4); tube('iron', [Vector(a) + Vector((0, .8, .3)), Vector(a) - Vector((0, .5, 0))], .16, 4)


def crag():
    """a buttress with a nest on its shoulder; 16 wide, 20 high"""
    q = random.Random(2)
    for k, (c, s) in enumerate((((-4, 3, 3), (6, 5, 8)), ((4, 3, 2), (6, 5, 7)), ((0, 4, 9), (6.4, 5, 6)), ((-1, 1.4, 5), (4.4, 4, 5)), ((-6, 4, 12), (4, 4, 8)))):
        rock('rock' if k % 2 else 'rock_d', c, s, 900 + k, 14)
    rock('snow', (.6, 2, 14.4), (5.4, 4, 1.0), 9, 12); rock('snow', (5.4, 1.4, 8.6), (3.4, 3.2, .8), 10, 11); nest(at(1, 1.2, 14.9), 4.4, 6, 2)
    for k in range(9):
        x = q.uniform(-6, 6); L = q.uniform(2, 5); icicle((x, -2.6 + abs(x) * .3, 10 - abs(x) * .5), L, .3 + L * .06, 'ice_l' if k % 2 else 'ice', 4)


def bivouac():
    """the climbers' hanging camp on a crag: an ochre tent on a shelf of poles 16 up, a lantern, a torn rope ladder"""
    q = random.Random(4)
    for k, (c, s) in enumerate((((-5, 5, 4), (7, 5, 10)), ((5, 5, 3), (7, 5, 9)), ((0, 6, 14), (8, 5, 9)), ((-3, 5.6, 25), (6, 4.6, 8)), ((4.4, 6, 23), (5, 4, 7)), ((-8.6, 5, 0), (4, 4, 6)))):
        rock('rock' if k % 2 else 'rock_d', c, s, 950 + k, 15)
    rock('snow', (-2, 4.6, 32.4), (4.6, 3.6, .9), 4, 11); rock('snow', (6, 3.8, 11.6), (3.4, 2.6, .8), 5, 11)
    z = 16; y0 = -4.6
    for x in (-5.4, 5.4):
        tube('wood_d', [(x, 3, z), (x, -7.4, z)], .3, 5); tube('rope', [(x, -7, z), (x * .5, 2.6, z + 13)], .13, 4); tube('rope', [(x, 0, z), (x * .5, 2.6, z + 13)], .11, 3); tube('wood', [(x * .9, 2.6, z - 6), (x, -5.6, z - .2)], .24, 4)
    for k in range(9):
        box('wood', (0, -7.1 + k * 1.05, z + .3), (11.6 + q.uniform(-.5, .5), .86, .24))
    for s in (-1, 1):
        sheet('canvas', lambda u, v, s=s: (-4.9 + 9.8 * u, -2.7 + s * 3.2 * v, z + 6.6 - 6.2 * v - .5 * math.sin(v * pi) - .4 * math.sin(u * pi)), 5, 3, off=.12)
    add('canvas_d', [(4.6, -5.7, z + .5), (4.6, .3, z + .5), (4.6, -2.7, z + 6.4)], [(0, 1, 2), (2, 1, 0)]); sheet('canvas_d', lambda u, v: (-4.9 - 1.6 * u * v, -2.7 - 3.1 * v, z + 6.4 - 5.9 * v), 2, 3, off=.1)
    tube('wood_d', [(-5.6, -2.7, z + 6.7), (5.4, -2.7, z + 6.6)], .18, 4); shag((-3.6, -2.7, z + .5), (1.6, 2.2), .6, 7, ('fur_l', 'fur'), None, 1, 1.2)
    lantern((-5.4, -7.0, z - 2.7), 1.6); tube('rope', [(-5.4, -7.0, z + .2), (-5.4, -7.0, z - .1)], .08, 3); lantern((2.2, -6.8, z + .4), 1.2)
    for s in (-.9, .9):  # the ladder, torn
        tube('rope', spline([(2.8 + s, -7.4, z), (2.9 + s, -7.5, z - 5), (3.2 + s * .8, -7.2, 7.4 + s)], 3), .12, 4)
    for k in range(6):
        box('wood', (2.9 + .06 * k, -7.45, z - 1.2 - k * 1.25), (2.2, .26, .24), None, (0, (0, 4, -3, 2, 14, -22)[k], 0))


def shaft():
    """round the hole of the Chimney (origin: its middle, z = the rim of the vault): broken ice hangs into the shaft, the
    pale sky at its top (no drawn rays: the light on the snow and the falling flakes make them)"""
    q = random.Random(6); R = 16.5; n = 15
    for k in range(n):
        a = 2 * pi * (k + q.uniform(-.2, .2)) / n; d = R + q.uniform(-.6, 1.8); L = q.uniform(3, 9); w = q.uniform(2.6, 4.0)
        P = [(math.cos(a) * (d + j * 3.6) - math.sin(a) * i * w, math.sin(a) * (d + j * 3.6) + math.cos(a) * i * w, 30) for i in (-1, 1) for j in (0, 1)] + [(math.cos(a) * (d + .6 + j * 2) - math.sin(a) * i * w * .5, math.sin(a) * (d + .6 + j * 2) + math.cos(a) * i * w * .5, -L + i * 1.2) for i in (-1, 1) for j in (0, 1)]
        cut(P, None, ('ice_d', 'ice', 'ice_l')[k % 3], 'ice_l', .24)
        icicle((math.cos(a + .2) * (d + .8), math.sin(a + .2) * (d + .8), -1), q.uniform(4, 9), .8, 'ice_l')
    add('sky', [(math.cos(2 * pi * j / 14) * 22, math.sin(2 * pi * j / 14) * 22, 29) for j in range(14)], [tuple(range(13, -1, -1))])


# --------------------------------------------------------------------------------------------------- the Yeti King's Den
def tuskcurve(P, r, M=None, m='tusk'):
    W = spline(P, 4); n = len(W); tube(m, W, [r * (1 - .9 * (i / (n - 1)) ** 1.6) for i in range(n)], 8, M=M)
    for i, f in ((1, 1.12), (3, 1.08)):
        tube('tusk_d', [W[i], W[i].lerp(W[i + 1], .6)], r * f * (1 - .9 * (i / (n - 1)) ** 1.6), 8, False, M)


def helm(M, s=1.0):
    lathe('iron', [(.95 * s, 0), (1.0 * s, .7 * s), (.72 * s, 1.35 * s), (.1, 1.75 * s)], 8, M); box('iron', (0, -.95 * s, .1 * s), (.3 * s, .2 * s, 1.0 * s), M); lathe('gold', [(1.0 * s, .02), (1.09 * s, .05), (1.09 * s, .3 * s), (1.0 * s, .34 * s)], 8, M)


def throne():
    """the seat of the Yeti King: blocks of ice under furs, four mammoth tusks round it, a crown of broken ice behind,
    lit from its depth; stolen lanterns and helms on the steps. 34 wide, 31 high"""
    q = random.Random(1)
    slab = lambda x0, x1, y0, y1, z0, z1, m='ice', sn=None, j=.35: cut([(x + q.uniform(-j, j), y + q.uniform(-j, j), z + (q.uniform(-j, j) * .4 if z > 0 else 0)) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)], None, m, 'ice_l', .26, sn)
    slab(-13.5, 13, -9, 8, -5, 1.9, 'ice_d', 'snow'); slab(-10, 10.4, -6, 8, 0, 3.8, 'ice', 'snow'); slab(-7.4, 7.2, -3.2, 8, 0, 6.4, 'ice_d')
    slab(-9.4, -5.6, -2.6, 6, 3, 10.6, 'ice'); slab(5.6, 9.4, -2.8, 6, 3, 10.2, 'ice')
    for k, (x, r, h, l) in enumerate(((0, 4.6, 29, 0), (-7, 4.0, 23.5, -2.6), (7.2, 4.0, 25, 2.4), (-13, 3.4, 16, -3.4), (13.4, 3.4, 14.5, 3.2))):
        shard((x, 7.4 + abs(x) * .12, 0), r, h, (l, .8), 500 + k, ('ice_d', 'abyss', 'abyss', 'ice_d', 'ice_d')[k], w=.32, z0=-5, k=.6)
    for x0, x1, z0, z1 in ((-4.0, -3.3, 9, 22), (3.4, 4.2, 8, 23.5), (-10.4, -9.6, 5, 15), (10.2, 11, 5, 13)):  # light in the clefts of the back
        sheet('glow', lambda u, v: (x0 + (x1 - x0) * u + .2 * math.sin(v * 7 + x0), 5.2 + abs(x0) * .1, z0 + (z1 - z0) * v), 1, 5, off=.2)
    for s in (-1, 1):
        tuskcurve([(s * 10, -1, 0), (s * 14.4, -4.6, 5), (s * 17.0, -6, 13), (s * 15.4, -4.6, 22), (s * 9.6, -2, 28.5)], 1.75); tuskcurve([(s * 8.6, -5.4, 1), (s * 11.6, -9.4, 3.6), (s * 13, -11.4, 8.6), (s * 11, -11, 13.6)], 1.15)
        rock('rock', (s * 11, -1, .4), (3.4, 3, 2.6), 20 + s, 12); rock('snow', (s * 11, -1.2, 2.6), (2.6, 2.4, .8), 30 + s, 10)
    for k, (x, y, z, rx, m, w, l, sd) in enumerate(((0, 2.7, 13, 82, 'fur', 9.4, 13, 1), (.4, -3.6, 5.3, 34, 'fur_d', 11, 11, 2), (-.8, -8.0, 2.3, 22, 'fur_g', 9, 8, 3))):
        hide(m, at(x, y, z, rz=(4, -7, 9)[k], rx=rx), w, l, sd, .1)
    shag((0, 0, 6.5), (6.2, 3.6), 1.2, 6, ('fur_l', 'fur', 'fur_l'), None, 3, 2.0)
    for s in (-1, 1):
        shag((s * 7.5, .4, 10.4), (2.1, 3.4), .8, 7 + s, ('fur', 'fur_d'), None, 2, 1.5)
    for p, s in (((-6.8, -5.4, 3.8), 1.5), ((-9.6, -7.2, 1.9), 1.9), ((8.6, -4.8, 3.8), 1.3), ((6.6, -8.0, 1.9), 1.7), ((11.6, -6.8, 1.9), 1.4)):
        lantern(p, s)
    for x, y, z, a, t in ((-12.4, -5, 1.9, 20, 0), (9.0, -7.6, 2.1, -30, 60), (-7.4, -8.0, 2.0, 50, -50)):
        helm(at(x, y, z, rz=a, rx=t), 1.15)
    for k, (x, y, z, rz, rx) in enumerate(((13.4, -5.8, 3.2, -30, 62), (-14.6, -6.8, 1.4, 26, 66))):  # two shields leaning
        M = at(x, y, z, rz=rz, rx=rx); lathe('gold', [(2.0, 0), (2.25, .1), (2.2, .3), (1.9, .32)], 12, M); lathe('iron', [(1.95, .05), (1.9, .28), (.7, .5), (.6, .85), (.05, 1.0)], 12, M)


def mammoth():
    """a wall of ice, 44 wide and 32 high, lit from behind; a mammoth has slept in it since the first winter"""
    q = random.Random(21); L = lambda m, O, y, sx=1.0, sz=1.0, cx=0, cz=0: (lambda V: add(m, V, [t for t in tessellate_polygon([V])]))([Vector(((x - cx) * sx + cx, y, (z - cz) * sz + cz)) for x, z in O])
    G0 = [(-18, -2), (-18.4, 9), (-15.6, 19), (-9.4, 25.6), (-1, 28.4), (8, 26.6), (14.6, 21), (18, 11), (18, -2)]
    L('glow_d', G0, 2.4)
    W = lambda k, sx, sz, cx, cz: [(cx + math.cos(a) * sx * (1 + .07 * math.sin(3 * a + k) + .05 * math.sin(7 * a + k * 2)), cz + math.sin(a) * sz * (1 + .07 * math.sin(4 * a + k))) for a in [2 * pi * j / 22 for j in range(22)]]
    L('glow_m', W(1, 18.4, 14.6, .8, 12.4), 2.2); L('glow', W(2, 16.6, 12.8, 1.2, 12.6), 2.0); L('glow_h', W(3, 13.6, 9.4, 1.4, 14.2), 1.8)
    B = [(-9.7, 13.2), (-8.9, 15.6), (-7.5, 16.9), (-6.0, 16.6), (-4.7, 14.8), (-3.4, 15.3), (-1.4, 16.4), (.8, 16.1), (4, 14.2), (7.4, 12), (10, 9.4), (11.2, 6.4), (12.3, 4.0), (12.4, 2.8), (11.7, 3.2), (11.0, 4.4), (11.1, 2), (11.4, 0), (8.2, 0), (7.9, 2.6), (7.2, 4.0), (6.2, 2.9), (5.4, 3.9), (4.2, 2.6), (3.2, 3.7), (2.0, 2.7), (1.2, 3.4),
         (1.0, 0), (-2.4, 0), (-2.5, 3.0), (-3.4, 5.2), (-4.4, 4.6), (-5.2, 6.8), (-6.4, 7.4), (-7.0, 5.4), (-7.2, 3.2), (-8.0, 1.9), (-9.4, 1.5), (-10.4, 2.4), (-10.0, 3.2), (-9.2, 2.9), (-8.9, 4.6), (-9.3, 7.4), (-10.1, 10)]
    f = lambda O: [(x * 1.04 - 1.4, z * 1.08 + 3.6) for x, z in O]
    L('abyss', f([(-5.8, 6), (-5.0, 1.2), (-5.2, .2), (-2.6, .2), (-1.0, 6)]), 1.62); L('abyss', f([(4.2, 5), (4.6, .3), (7.4, .3), (7.6, 5)]), 1.62)  # the far legs
    L('shade', f(B), 1.5)
    tk = lambda P, w: [(x, z) for x, z in P] + [(x + (.0 if i in (0, len(P) - 1) else w[0]), z + w[1] * (1 - i / (len(P) - 1))) for i, (x, z) in reversed(list(enumerate(P)))][1:]
    L('tusk_d', f(tk([(-8.4, 7.4), (-9.6, 5.2), (-11.8, 3.9), (-14.2, 4.6), (-15.6, 7.2), (-15.2, 9.8)], (.75, 1.25))), 1.35); L('tusk_d', f([(x + 1.0, z + 1.6) for x, z in tk([(-8.4, 7.4), (-9.6, 5.8), (-11.6, 4.8), (-13.4, 5.6), (-14.2, 7.6)], (.6, 1.0))]), 1.42)
    L('abyss', f([(-6.6, 13.8), (-5.4, 14.4), (-4.3, 13), (-4.6, 10.6), (-5.6, 9.6), (-6.5, 11)]), 1.4)
    for x, z, h, t in ((12.2, 3.2, 1.0, 1), (14.0, 2.9, .92, -1), (15.7, 3.4, 1.06, 1)):  # the three lost trappers, their lantern at their feet (secret W24)
        O = [(-.95, 0), (-1.05, 2.4), (-1.3, 2.6), (-1.35, 4.1), (-.8, 4.7), (-.62, 5.1), (-.72, 6.0), (-.2, 6.6), (.45, 6.4), (.66, 5.7), (.5, 5.0), (.95, 4.6), (1.15, 3.2), (.85, 2.5), (.9, 0), (.18, 0), (.1, 1.9), (-.12, 1.9), (-.2, 0)]
        L('shade', [(x + a * t * h * .8, z + b * h) for a, b in (O if t > 0 else O[::-1])], 1.45)
    ball('lamp', (13.1, 1.35, 3.7), (.42, .3, .55), 6, 4)
    for k, (P, w) in enumerate((([(-17, 22), (-11.4, 18.4), (-9.6, 13.4), (-11.6, 9.4)], .32), ([(16.6, 24), (12, 19), (12.8, 14), (9.6, 10.6)], .36), ([(12, 19), (6.4, 20.6), (2.4, 25)], .2), ([(17, 4), (13.8, 6.4), (14.6, 9)], .24))):  # cracks in the face
        for i in range(len(P) - 1):
            a, b = Vector(P[i]), Vector(P[i + 1]); e = (b - a).normalized(); s = Vector((-e.y, e.x)); u, v = w * (1 - i / len(P)), w * (1 - (i + 1) / len(P)) * .9; add('ice_l', [(p.x, .9, p.y) for p in (a - s * u, a + s * u, b + s * v, b - s * v)], [(0, 3, 2, 1), (0, 1, 2, 3)])
    for k, (x, r, h, lx, y) in enumerate(((-20.4, 4.4, 27, 2.6, 2), (20.4, 4.6, 24, -1.8, 2), (-24, 3.6, 17, -.6, 1), (25, 3.8, 15, 1, 1), (-17.6, 2.4, 9, -.6, -2.4), (20, 2.6, 7.6, .8, -2.6), (-12, 1.8, 3.4, -.4, -2.2), (11.6, 1.7, 2.8, .4, -2.4), (2.2, 1.3, 1.8, 0, -2.0))):
        shard((x, y, 0), r, h, (lx, .3), 600 + k, ('ice_d', 'ice', 'abyss', 'ice_d')[k % 4], w=.3, z0=-6)
    for k in range(9):  # the lintel: thick ice bent over the window
        t = pi * (k + .5) / 9; x, z = -19.4 * math.cos(t), 11 + 19.6 * math.sin(t); shardless = [(x + i * 4.2, y, z + j * 3.4 + (1.6 if y > 0 else 0)) for i in (-1, 1) for j in (-1, 1) for y in (-.8, 5)]
        if z > 17:
            cut([(a + q.uniform(-.6, .6), b, c + q.uniform(-.6, .6)) for a, b, c in shardless], None, ('ice_d', 'ice')[k % 2], 'ice_l', .3)
    for k in range(6):
        x = -13 + k * 5.0; skirt(('ice_l', 'ice')[k % 2], x, 6.4, 27.6 - .034 * x * x - 1, q.uniform(2.6, 5), -.6, 1.2, q, 4)


def furbed():
    """a yeti's bed, 13 wide: a hollow of trodden furs with a rolled rim"""
    q = random.Random(2)
    for k in range(9):
        a = 2 * pi * k / 9; shag((math.cos(a) * 4.8, math.sin(a) * 3.8, .3), (2.1, 1.8), 1.6, 40 + k, (('fur', 'fur_d'), ('fur_l', 'fur'), ('fur_d', 'fur'))[k % 3], None, 2, 1.7)
    hide('fur_l', at(0, 0, .7, rz=20), 7.4, 6.4, 1); hide('fur', at(2.4, -5.6, .3, rz=70), 5, 6.4, 2)


def bones():
    """clean old bones on the snow: a ribcage, an ibex skull, long bones"""
    q = random.Random(5); W = spline([(-4.6, 1.4, .5), (-2, .6, 1.2), (1.6, .8, 1.0), (4.4, 2.2, .3)], 3); tube('bone', W, .28, 5)
    for k in range(6):
        p = W[1 + k * 1] if k < 9 else W[-1]; h = 2.5 * math.sin((k + 1.5) / 8 * pi)
        for s in (-1, 1):
            tube('bone', [p, p + Vector((.1, s * h * .8, h * .55)), p + Vector((.3, s * h * .95, -.2)), p + Vector((.4, s * h * .5, -p.z - .5))], [.17, .18, .14, .06], 4, caps=False)
    M = at(-1.4, -3.4, .1, rz=-30); ball('bone', (0, .4, .8), (.75, .9, .7), 7, 4, M); box('bone', (0, -.8, .5), (.75, 1.6, .6), M)
    for s in (-1, 1):
        box('hole', (s * .5, -.2, .85), (.3, .34, .32), M); tube('tusk_d', spline([(s * .4, .7, 1.3), (s * 1.0, 1.4, 2.8), (s * 1.7, 3.0, 3.0), (s * 2.0, 4.0, 1.8)], 2), [.32, .3, .26, .22, .16, .1, .02], 5, M=M)
    bones_((3, -2.4, .05), 6, 8, 2.4)


def tracks():
    """prints of a yeti across the snow, flat: a broad sole and four toes"""
    for k in range(6):
        s = 1 if k % 2 else -1; M = at(s * 2.0 + .5 * math.sin(k), -13 + k * 5.4, 0, rz=s * -9 + 5 * math.sin(k)); O = [(math.cos(a) * (1.1 + .25 * math.sin(a)), math.sin(a) * 1.8, .1) for a in [2 * pi * j / 9 for j in range(9)]]; add('print', O, [tuple(range(9))], False, M)
        for t in range(4):
            x = -1.05 + t * .7; add('print', [(x + math.cos(a) * .32, 2.25 + (.28 if t in (1, 2) else 0) + math.sin(a) * .42, .1) for a in [2 * pi * j / 6 for j in range(6)]], [tuple(range(6))], False, M)


# ------------------------------------------------------------------------------------------------------- the Wolf Den
def bank(P, cuts, seed):
    """a bank of old ice with burrows melted into it; cuts = [(centre, radii)]"""
    b = bmesh.new()
    for p in P:
        b.verts.new(p)
    r = bmesh.ops.convex_hull(b, input=b.verts); bmesh.ops.delete(b, geom=list(set(r['geom_interior'] + r['geom_unused'])), context='VERTS'); b.verts.index_update()
    body = ([v.co.copy() for v in b.verts], [[v.index for v in f.verts] for f in b.faces]); b.free(); carve('ice_d', 'abyss', body, [(c, r, (0, 0, 0)) for c, r in cuts])


def mouth(x, y, z, w, h, seed, ms=('fur', 'fur_l', 'fur_d')):
    """the lip of a burrow: furs trodden out over the sill, a broken brow of ice with icicles over it"""
    q = random.Random(seed); shag((x, y + 1.4, z), (w * .92, 3.0), .9, seed, ms, None, 2, 1.8, (pi * .98, pi * 2.02))
    tuft_ = max(3, int(w * 1.1))
    for k in range(tuft_):
        u = (k + .5) / tuft_ * 2 - 1; zz = z + .5 + h * 1.95 * math.sqrt(max(0, 1 - (u * .92) ** 2)); L = q.uniform(.5, 1) * h * .62 * (.45 + .55 * abs(u)); icicle((x + u * w * .96, y - .35, zz + .5), L, .26 + L * .11, 'ice_l' if k % 2 else 'ice')
    P = [(x - math.cos(t) * w * 1.08, y + .5 + .4 * math.sin(t * 3), z + .4 + math.sin(t) ** .8 * h * 2.02) for t in [pi * k / 7 for k in range(8)]]; tube('ice', P, [w * f * q.uniform(.8, 1.2) for f in (.2, .17, .14, .13, .15, .13, .17, .2)], 6)


def packden():
    """the pack's great burrow: a bank of old ice, 46 wide, with four mouths lined with fur on two floors, a frozen
    stream falls between them; in the biggest the torch of some hunter still burns"""
    q = random.Random(14); H = [((-12.6, -4.6, 3.6), (7.6, 9, 5.9)), ((9.6, -4.6, 1.6), (4.2, 7, 2.9)), ((14.6, -2.2, 10.6), (4.6, 7, 3.4)), ((18.6, -4, .8), (2.7, 6, 2.2))]
    P = [(-25, 4, -5), (-22, -3.6, -5), (-14, -6.4, -5), (0, -6.8, -5), (13, -6.4, -5), (21, -4, -5), (25, 4, -5), (-24, 8, -5), (24, 8, -5), (-21.6, -2.4, 9), (-13, -5.0, 9), (0, -5.2, 10), (12, -4.8, 9), (19.6, -2.6, 9), (-19.6, 1, 17), (-10, -2.4, 20), (0, -2.0, 21.5), (11, -2.2, 17), (18.6, 1, 15), (-19, 9, 19), (-4, 9, 25), (18, 9, 17)]
    bank(P, H, 1); q2 = [(-6.3, 0), (-6.0, 0), (-3.9, 0), (-3.7, 0), (-2.2, 0)]
    for k, ((x, y, z), (a, b, c)) in enumerate(H):
        mouth(x, (-6.0, -5.7, -3.8, -4.4)[k], z - c * .62, a, c * .84, 60 + k, (('fur', 'fur_l', 'fur_d'), ('fur_g', 'fur_l'), ('fur', 'fur_g'), ('fur_g', 'fur_d'))[k])
    for k, (x, w, z, m) in enumerate(((-1.4, 1.2, 20, 'ice'), (.6, 1.5, 20.6, 'ice_l'), (2.8, 1.3, 20.2, 'ice'), (4.8, .9, 18.6, 'ice_l'), (-3, .7, 18, 'ice_l'))):  # the stream
        yy = lambda zz: -7.3 + max(0, zz - 9) * .26; tube(m, [(x * .8, yy(z) + 2, z + .6)] + [(x * (.85 + .4 * (1 - t)) + .4 * math.sin(k + t * 6), yy(z * t) - .1 * (1 - t), z * t) for t in (.92, .75, .55, .35, .15, -.1)], [w * v for v in (.7, .8, .9, 1.1, 1.0, 1.3, 1.6)], 6, caps=False)
    for x, w, z, y in ((-17, 9, 17.6, -.8), (-9, 8.4, 19.4, -2.4), (8.6, 8, 17.4, -2.2), (16, 8, 15.6, -.6), (-21, 7, 11, -2.2), (5.6, 6, 9.4, -5.4)):
        skirt(('ice', 'ice_l')[int(x) % 2], x, w, z, 4.6, y, 1.5, q, 5)
    for x, w, z in ((0, 7, 12), (3.6, 6, 6.6), (-2, 5, 5.4)):
        skirt('ice_l' if z > 6 else 'ice', x, w, z, 5, -7.3 + max(0, z - 9) * .26 + .4, 1.5, q, 4)
    lathe('ice_l', [(5.4, -.6), (5.2, .15), (3.2, .8), (.1, 1.4)], 10, at(.8, -7.4, 0, s=(1, .8, 1)), wob=.12)
    for k, (x, y, r, h, l) in enumerate(((-25, 2, 3.2, 13, -1.4), (24.6, 2, 3.4, 11, 1.4), (-21, -5.4, 1.8, 4, -.6), (20.4, -6, 2, 5, .8), (5.6, -8, 1.3, 2.2, .3))):
        shard((x, y, 0), r, h, (l, -.3), 640 + k, ('ice_d', 'ice')[k % 2], w=.22)
    rock('snow', (0, 2, 22.4), (12, 5, 1.6), 3, 14); rock('snow', (-15, 2, 18.4), (6, 4, 1.4), 4, 12); rock('snow', (13, 2, 17.6), (6, 4, 1.4), 5, 12)
    tube('wood_d', [(-10.8, -7.6, .9), (-13.4, -5.2, 1.5)], .26, 5)  # the torch, dropped
    for k in range(5):
        tuft('fire', (-13.4 + .3 * math.cos(k * 1.3), -5.1 + .3 * math.sin(k * 1.3), 1.4), (.2 * math.cos(k * 1.3) - .15, .2 * math.sin(k * 1.3), 1), 1.2 + .4 * (k % 3), .3)


def burrow():
    """a single burrow under a hump of ice, 17 wide"""
    bank([(-9, 3, -4), (-7, -4, -4), (0, -5.4, -4), (7, -4, -4), (9, 3, -4), (-6, -2.6, 6), (0, -3.4, 8), (6, -2.4, 6.4), (-7, 6, 8), (7, 6, 8), (0, 6, 11)], [((0, -3.4, 2.0), (4.4, 7, 3.6))], 2)
    mouth(0, -5.6, .5, 4.5, 2.9, 5, ('fur_g', 'fur_l', 'fur_d')); shard((-8.6, -1.4, 0), 1.8, 6, (-.8, 0), 31, 'ice', w=.18); shard((8.4, 0, 0), 2.2, 8.5, (.9, 0), 32, 'ice_d', w=.18); rock('snow', (0, 1.4, 9.2), (5.4, 3.6, 1.1), 7, 12)


MODELS = {k: globals()[k] for k in 'fall_great fall_left fall_right arch column curtain shards'.split()}
MODELS |= {f'icicles_0{v + 1}': (lambda v=v: icicles(v)) for v in (0, 1)} | {f'serac_0{v}': (lambda v=v: serac(v)) for v in (1, 2, 3)} | {f'floe_0{v + 1}': (lambda v=v: floe(v)) for v in (0, 1, 2)}
MODELS |= {k: globals()[k] for k in 'camp fangs door icehole needles crag bivouac shaft throne mammoth furbed bones tracks packden burrow'.split()}


def lin(h):
    v = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return [c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4 for c in v]


ROUGH = {'Ice': .3, 'Glass': .1, 'Metal': .45, 'Snow': 1}


def export(name):
    pre = f'cave_grotto_{name}' if name[-1].isdigit() else f'cave_grotto_{name}_01'
    bpy.ops.wm.read_factory_settings(use_empty=True); G.clear(); NOW[0] = name; MODELS[name](); total = big = 0
    lo, hi = Vector((1e9,) * 3), Vector((-1e9,) * 3)
    for m, (V, F) in G.items():
        d = C[m]; me = bpy.data.meshes.new(pre); me.from_pydata(V, [], [f for f, _ in F])
        me.polygons.foreach_set('use_smooth', [s for _, s in F]); me.validate(); me.update()
        mt = bpy.data.materials.new(m); mt.use_nodes = True; p = mt.node_tree.nodes['Principled BSDF']; col = (*lin(d[0]), 1)
        p.inputs['Base Color'].default_value = col; p.inputs['Roughness'].default_value = ROUGH.get(d[1], .9)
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


for name in (sys.argv[1].split(',') if len(sys.argv) > 1 else MODELS):
    export(name)
