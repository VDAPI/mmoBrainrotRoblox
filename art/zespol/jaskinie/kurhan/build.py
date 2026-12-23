"""Cultist Barrow (duskwood_barrow), team models v01: python3 build.py [name,name]
1 unit = 1 stud, Z up, front = -Y (to the room), origin = floor (hanging models: the ceiling). One mesh per colour:
<glb>_<part>__<Roblox material>."""
import math, os, random, sys
import bpy, bmesh
from mathutils import Vector, Matrix
HERE = os.path.dirname(os.path.abspath(__file__))
pi = math.pi
# colour: hex, Roblox material, glow (Neon), alpha
C = {
    'stone': ('#6C707C', 'Slate'), 'stone_d': ('#41434F', 'Slate'), 'stone_l': ('#8D919C', 'Slate'), 'gap': ('#1D1C25', 'Slate'),
    'king': ('#848895', 'Slate'), 'king_d': ('#565965', 'Slate'), 'king_l': ('#A3A7B1', 'Slate'), 'void': ('#121019', 'SmoothPlastic'),
    'root': ('#3D2E2B', 'Wood'), 'root_l': ('#5A4238', 'Wood'), 'earth': ('#3E342F', 'Ground'),
    'violet': ('#8A35F0', 'Neon', 1.35), 'violet_l': ('#C08CFF', 'Neon', 1.3), 'vein': ('#8438E8', 'Neon', 1.3),
    'cloth': ('#35254F', 'Fabric'), 'cloth_l': ('#54407A', 'Fabric'), 'robe': ('#292331', 'Fabric'), 'shroud': ('#A49C90', 'Fabric'),
    'wood': ('#46342A', 'Wood'), 'wood_l': ('#6B4F3A', 'WoodPlanks'), 'iron': ('#26262D', 'Metal'), 'bronze': ('#80633C', 'Metal'),
    'bone': ('#C9C0A6', 'SmoothPlastic'), 'hole': ('#141119', 'SmoothPlastic'), 'wax': ('#D8CDB0', 'SmoothPlastic'),
    'warm': ('#FFB35C', 'Neon', 2.0), 'warm_l': ('#FFD08A', 'Neon', 2.0), 'paper': ('#C8B994', 'SmoothPlastic'),
    'clay': ('#805848', 'Slate'), 'clay_d': ('#533E3C', 'Slate'), 'feather': ('#1B1A24', 'SmoothPlastic'),
    'coin': ('#C9A45C', 'Metal'), 'frost': ('#B9D4E4', 'Ice', 0, .55), 'crest': ('#C9D2DA', 'Metal'),
    'fungus': ('#A8C45E', 'Neon', 1.4), 'reed': ('#5C5538', 'Fabric'), 'egg': ('#CFCBB4', 'SmoothPlastic'),
}
G = {}
MERGE = {}  # model -> {colour: the colour it is drawn with}, so that no model has more than 7 meshes
NOW = ['']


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


def flame(c, s=1, warm=False, M=None, seed=0):
    """ragged tongues of different height, short bright ones low between them"""
    a, b = ('warm', 'warm_l') if warm else ('violet', 'violet_l'); q = random.Random(seed)
    hs = (2.9, 1.5, 2.3, 1.2, 2.6, 1.7) if s > .7 else (2.8, 1.5, 2.1)
    for k, h in enumerate(hs):
        t = 2 * pi * k / len(hs) + q.uniform(-.25, .25); d = .5 * s; h *= q.uniform(.88, 1.12) * s; r = (.26 + .06 * h / s) * s; u, v = math.cos(t), math.sin(t); w = q.choice((-1, 1)) * .2 * s
        tube(a, [(c[0] + u * d * e + w * f * -v, c[1] + v * d * e + w * f * u, c[2] + h * g) for e, f, g in ((.8, 0, 0), (1.3, .4, .22), (1.05, 1.3, .52), (.8, .2, .78), (.95, -1.1, 1))],
             [r * .8, r * 1.15, r * .8, r * .4, .01], 4, False, M)
    for k in range(3 if s > .7 else 0):
        t = 2 * pi * k / 3 - pi / 2 + q.uniform(-.2, .2); u, v = math.cos(t), math.sin(t); h = q.uniform(1, 1.6) * s
        tube(b, [(c[0] + u * d * s, c[1] + v * d * s, c[2] + h * g) for d, g in ((.6, 0), (1.0, .28), (.8, .62), (.86, 1))], [.16 * s, .26 * s, .15 * s, .01], 4, False, M)


def stone(m, c, s, r, M=None, j=.12, rot=(0, 0, 0), cut=.0):
    """a rough dressed stone: a box with moved corners; `cut` narrows its top"""
    q = at(*c, rz=rot[2], rx=rot[0], ry=rot[1]); q = M @ q if M else q; x, y, z = (v / 2 for v in s); jj = [min(j * 2.2, v * .35) for v in (x, y, z)]
    vs = [(sx * x * (1 - cut * (sz > 0)) + r.uniform(-1, 1) * jj[0], sy * y * (1 - cut * (sz > 0)) + r.uniform(-1, 1) * jj[1], sz * z + r.uniform(-1, 1) * jj[2])
          for sz in (-1, 1) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    add(m, vs, [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], False, q)


def megalith(m, H, w, d, r, M=None, lean=0):
    """a standing stone: a widened foot under the floor, a worn, uneven top"""
    pts = [(sx * w * .56, sy * d * .56, -3) for sx in (-1, 1) for sy in (-1, 1)]
    for h, k in ((.3, .54), (.72, .5), (.93, .4)):
        pts += [(sx * w * k * r.uniform(.86, 1.08) + lean * h, sy * d * k * r.uniform(.85, 1.08), H * h * r.uniform(.96, 1.04)) for sx in (-1, 1) for sy in (-1, 1)]
    pts += [(r.uniform(-.2, .25) * w + lean, 0, H), (r.uniform(-.3, 0) * w + lean, d * .2, H * .985)]
    hull(m, pts, M)


def mark(kind, M, m='violet', r=.14):
    """the barrow's own signs, no script: crown, eye, moon, claw (about 2.4 wide, facing -Y)"""
    def line(p, close=False, k=1):
        p = [(x, 0, z) for x, z in p]; tube(m, p + p[:1] if close else p, r * k, 4, False, M)
    if kind == 'crown':
        line([(-1.1, -.7), (-1.25, .6), (-.62, 0), (0, 1.0), (.62, 0), (1.25, .6), (1.1, -.7)], True)
    elif kind == 'eye':
        n = 8
        for g in (-1, 1):
            line([(-1.4 + 2.8 * i / n, g * .75 * math.sin(pi * i / n)) for i in range(n + 1)])
        ball(m, (0, 0, 0), (.32, .16, .5), 6, 3, M)
    elif kind == 'moon':
        O = [(math.cos(a), math.sin(a)) for a in [math.radians(50 + 260 * i / 9) for i in range(10)]]; I = [(.34 + .74 * math.cos(a), .74 * math.sin(a)) for a in [math.radians(77 + 206 * i / 9) for i in range(10)]]
        vs = [(x * 1.2, y, z * 1.2) for y in (-.12, .12) for x, z in O + I]; n = 10
        add(m, vs, [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)] + [(20 + n + i, 20 + n + i + 1, 20 + i + 1, 20 + i) for i in range(n - 1)], False, M)
    else:
        for k in (-1, 0, 1):
            tube(m, [(k * .7 + .3, 0, 1.1 - abs(k) * .2), (k * .7, 0, .1), (k * .7 - .5, 0, -1.1 + abs(k) * .3)], [r * .5, r * 1.6, .02], 4, False, M)


def candles(c, n, seed, spread=1.2, M=None, h=1.1, glow='warm'):
    q = random.Random(seed)
    for k in range(n):
        a = k * 2.4; d = spread * math.sqrt(k / max(1, n)); x, y = c[0] + math.cos(a) * d, c[1] + math.sin(a) * d * .8; L = h * q.uniform(.55, 1.25); r = q.uniform(.16, .24)
        cyl('wax', (x, y, c[2]), r * 1.15, L, 6, r, M)
        tube(glow, [(x, y, c[2] + L), (x + .03, y, c[2] + L + .24), (x, y, c[2] + L + .62)], [.07, .15, .01], 4, False, M)


def urn(c, s=1, seed=0, m='clay', M=None, lid=True):
    k = seed % 3
    prof = [[(.45, 0), (.95, .55), (1.05, 1.2), (.62, 1.9), (.5, 2.2), (.72, 2.45)], [(.5, 0), (.75, .4), (.95, 1.5), (.8, 2.3), (.45, 2.55), (.6, 2.8)], [(.6, 0), (1.15, .5), (1.2, .95), (.75, 1.5), (.8, 1.7)]][k]
    q = at(*c, s=s, rz=seed * 40); q = M @ q if M else q
    lathe(m, prof, 8, q); z = prof[-1][1]; r = prof[-1][0]
    if lid:
        lathe('stone_l' if k else m, [(r * 1.1, z), (r * .9, z + .25), (.18, z + .4), (.22, z + .65), (.02, z + .7)], 8, q)
    else:
        lathe('hole', [(r * .85, z - .05), (.02, z - .08)], 8, q)


def courses(W, H, yf, seed, skip=None, m=('stone', 'stone', 'stone_l', 'stone_d'), hs=(1.7, 2.7), ls=(2.8, 5.4), depth=2.4, z0=-2.5):
    """a dry-stone face W wide: rows of long stones; yf(t) = its front at height t (0..1); skip(x, z) leaves a hole"""
    r = random.Random(seed); z = z0
    while z < H - .5:
        h = r.uniform(*hs); x = -W / 2 + r.uniform(-.9, .9); t = max(0, z / H)
        while x < W / 2 - .6:
            L = min(r.uniform(*ls), W / 2 + .8 - x); cx = x + L / 2; x += L
            if L < .8 or (skip and skip(cx, z + h / 2)):
                continue
            stone(r.choice(m), (cx, yf(t) + depth / 2 + r.uniform(-.28, .28), z + h / 2), (L - .12, depth, h - .08), r, rot=(0, r.uniform(-1.6, 1.6), 0))
        z += h


def back(W, H, y, top=0):
    add('gap', [(-W / 2, y, -3), (W / 2, y, -3), (W / 2, y + top, H), (-W / 2, y + top, H)], [(0, 1, 2, 3)])


def wall():
    """dry-stone wall 30 x 27, its upper courses step out into the hall (corbelling); a root breaks through"""
    f = lambda t: 0 if t < .58 else -(math.floor((t - .58) / .1) + 1) * 1.05
    courses(30, 27, f, 11); back(29, 26, 2.2, -2)
    for x0, seed in ((7, 1),):
        r = random.Random(seed)
        for k in range(3):
            x = x0 + k * 1.1; p = [(x + 1.5, .8, 27), (x, -4.2, 22 - k), (x - r.uniform(-1, 2), -2.3, 15 - k * 2), (x - r.uniform(-2, 3), -.7, 8 + k * 2), (x - r.uniform(-1, 3), -.6, 3 + 3 * k)]
            tube('root', p, [.6 - .1 * k, .62 - .1 * k, .42, .26, .05], 5)


def niches():
    """burial wall 30 x 22: three rows of niches with urns and skulls, slabs between them, corbelled top"""
    r = random.Random(5); rows = (0, 6.2, 12.4); W = 30
    for i, z in enumerate(rows):
        n = 4 if i % 2 == 0 else 3
        for k in range(5):  # shelf slabs
            stone('stone_l' if (k + i) % 3 == 0 else 'stone', (-W / 2 + W * (k + .5) / 5, .4 - .25 * i, z + .3), (W / 5 - .1, 4.6, 1.1), r)
        gapw = W / n
        for k in range(n + 1):  # piers
            x = -W / 2 + k * gapw; zz = z + .85
            while zz < z + 5.7:
                h = r.uniform(1.0, 1.5); stone(r.choice(('stone', 'stone_d', 'stone')), (x, 1.2 - .25 * i, zz + h / 2), (2.7 + r.uniform(-.4, .5), 3.2, h - .06), r); zz += h
        for k in range(n):
            x = -W / 2 + (k + .5) * gapw; f = (k * 2 + i * 3) % 5
            if f == 0:
                skull((x - .9, .2, z + .9), 1.15, 8); skull((x + 1, .5, z + .9), 1.0, -14)
            elif f == 4:
                urn((x + .6, .4, z + .9), 1.3, k + i, 'clay_d', lid=False)
            else:
                urn((x - .8, .3, z + .9), 1.45, k + i * 2, 'clay' if f % 2 else 'clay_d')
                if f != 2:
                    urn((x + 1.3, .6, z + .9), 1.0, k + i + 1, 'clay_d')
    for i, (z, y) in enumerate(((18.9, -.4), (20.3, -1.4), (21.7, -2.4))):
        x = -W / 2
        while x < W / 2 - 1:
            L = min(r.uniform(3.4, 6), W / 2 - x + .5); stone(r.choice(('stone', 'stone_l', 'stone_d')), (x + L / 2, y + 1.8, z), (L - .1, 4, 1.35), r); x += L
    back(29, 21, 3)


def pier():
    """a corbelled pier 6 x 5, 34 high: crossed courses, the top steps out over the hall"""
    r = random.Random(3); z = -2.5; k = 0
    while z < 34:
        h = r.uniform(1.5, 2.3); t = max(0, (z - 18) / 16); g = math.floor(t * 7) / 7; w = 5.6 + g * 5; f = -2.6 - g * 8; b = 2.8
        if z < 1.5:
            w += 1.6; f -= .8
        d = b - f
        if k % 2:
            for s in (-1, 1):
                stone(r.choice(('stone', 'stone_l')), (s * w / 4, (f + b) / 2, z + h / 2), (w / 2 - .08, d, h - .08), r)
        else:
            for s in (-1, 1):
                stone(r.choice(('stone', 'stone_d')), (0, (f + b) / 2 + s * d / 4, z + h / 2), (w * .96, d / 2 - .08, h - .08), r)
        z += h; k += 1
    mark('crown', at(0, -2.95, 9.5, s=1.15), 'gap', .16)


def gate():
    """two standing stones and a capstone over a way: clear 24.5 x 16.5"""
    r = random.Random(8)
    for s in (-1, 1):
        megalith('stone' if s < 0 else 'stone_d', 18.4, 6.2, 5, r, at(s * 15.4, 0, 0, rz=s * 5), -s * .5)
        megalith('stone_d' if s < 0 else 'stone', 9.5, 4, 3.6, r, at(s * 19.6, -.8, 0, rz=s * 24), s * .7)
        stone('stone_l', (s * 14.2, -3.4, .2), (2.4, 2, 1.2), r)
    hull('stone_l', [(x, y, z) for x, z in ((-20, 17.6), (-18.6, 21.6), (-6, 23.4), (7, 23.2), (18.2, 22), (20.2, 18), (10, 17.3), (-10, 17.4)) for y in (-3.1, 3.1)])
    stone('stone', (-3, .6, 24.1), (15, 4.6, 2.2), r, rot=(0, -2, 3))
    mark('crown', at(0, -3.2, 20.2, s=1.5), 'gap', .16)


def menhirs(alt=False):
    """three great standing stones; the cult has painted one of them"""
    r = random.Random(14 if alt else 12)
    L = ((-7.4, 1.6, 16, 5.6, 14, 'stone_d', 1.2), (.2, .4, 24, 7.2, -4, 'stone', -.8), (8, 1.8, 13.5, 5, -18, 'stone_l', 1.0)) if not alt else ((-6, .8, 21, 6.4, 10, 'stone', .9), (2.6, 1.8, 14.5, 5.4, -8, 'stone_d', -1.6), (8.8, 1.4, 9, 4.6, -22, 'stone_l', 1.6))
    for x, y, H, w, rz, m, l in L:
        megalith(m, H, w, w * .62, r, at(x, y, 0, rz=rz), l)
    x, y, H, w, rz = L[0 if alt else 1][:5]
    mark('claw' if alt else 'eye', at(x, y, H * .52, rz=rz) @ at(L[0 if alt else 1][6] * .5, -w * .36, 0, s=1.5), 'violet', .15)
    for k in range(7):
        a = r.uniform(3.4, 6.0); d = r.uniform(6, 9.5); rock('stone_d' if k % 2 else 'stone', (math.cos(a) * d * 1.25, 1 + math.sin(a) * d * .45, .1), (r.uniform(.7, 1.5), r.uniform(.6, 1.2), r.uniform(.5, 1)), 40 + k, 9)
    if not alt:
        candles((-3.6, -3.2, .1), 6, 4, 1.4, h=1.0, glow='violet_l')


def curve(p, n=3):
    """a smooth line through the points (Catmull-Rom)"""
    p = [Vector(v) for v in p]; o = []
    for i in range(len(p) - 1):
        a, b, c, d = p[max(0, i - 1)], p[i], p[i + 1], p[min(len(p) - 1, i + 2)]
        o += [.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3) for t in [k / n for k in range(n)]]
    return o + [p[-1]]


def crown(R, z, h, m, r, M=None, n=9, broken=(), t=1.6):
    """a stone crown: a band and thick points; `broken` points are stumps"""
    lathe(m, [(R * .98, z - .16 * h), (R * 1.1, z - .1 * h), (R * 1.1, z + .2 * h), (R * .98, z + .24 * h)], n * 2, M, False)
    for k in range(n):
        a = 2 * pi * (k + .5) / n - pi / 2; w = R * math.sin(pi / n) * 1.7; H = h * (r.uniform(.28, .5) if k in broken else r.uniform(.85, 1.08))
        q = at(math.cos(a) * R * 1.03, math.sin(a) * R * 1.03, z, rz=math.degrees(a) + 90); q = M @ q if M else q; y = t * .5
        top = [(-.5 * w * .52, H * .8), (0, H), (.5 * w * .52, H * .76)] if k not in broken else [(-.5 * w * .8, H * .7), (.1 * w, H), (.5 * w * .7, H * .5)]
        hull(m, [(x, yy, zz) for x, zz in [(-.5 * w, 0), (.5 * w, 0)] + top for yy in (-y, y)], q)


def king(pose='shield'):
    """a faceless king of the barrow, 23 high: long stiff robe, mantle, crown, a smooth hollow instead of a face"""
    r = random.Random(21); n = 14
    def body(prof, m, wob=0, ph=0):
        vs, fs = [], []
        for hx, hy, z, fold in prof:
            for j in range(n):
                a = 2 * pi * j / n; k = 1 + (fold if j % 2 else -fold); vs.append((math.cos(a) * hx * k, math.sin(a) * hy * k, z))
        for i in range(len(prof) - 1):
            for j in range(n):
                a, b = i * n + j, i * n + (j + 1) % n; fs.append((a, b, b + n, a + n))
        add(m, vs, fs)
    if pose != 'throne':
        body([(4.4, 3.8, -3, 0), (4.6, 4.0, .9, 0), (4.1, 3.5, 1.2, 0)], 'king_d'); body([(3.7, 3.1, .8, .09), (3.2, 2.7, 6, .07), (2.9, 2.3, 11.5, .03), (3.4, 2.2, 15.2, 0), (2.7, 1.8, 17, 0), (1.1, 1.1, 17.9, 0)], 'king')
        body([(4.3, 3.2, 1.6, .06), (3.9, 2.9, 8, .05), (4.0, 2.7, 14.4, .02), (3.0, 2.2, 17, 0), (1.3, 1.5, 18.1, 0)], 'king_d')  # mantle, open in front:
        hull('king', [(x, y, z) for x, y, z in ((-2.3, -3.9, 1.4), (2.3, -3.9, 1.4), (-2.0, -3.3, 9), (2.0, -3.3, 9), (-1.7, -3.0, 14.6), (1.7, -3.0, 14.6), (-2, -1, 1.4), (2, -1, 1.4), (-1.6, -1, 14.8), (1.6, -1, 14.8))])
        for k in (-1, 0, 1):
            tube('king_l', [(k * 1.1, -4.0, 1.6), (k * .95, -3.45, 8.5)], [.24, .14], 4, False)
        F = at(0, 0, 0); hz = 17.6
    else:
        F = at(0, 1.2, 2.2); hz = 17.6
        for s in (-1, 1):  # throne: arms, back, step
            stone('king_d', (s * 4.6, -1.2, 4.6), (1.8, 7.4, 7), r); stone('king_l', (s * 4.6, -1.4, 8.5), (2.4, 8.2, 1.1), r)
        stone('king_d', (0, 4, 10), (12.4, 3, 26), r, cut=.12); stone('king_l', (0, 3.8, 23.4), (9, 3.4, 1.8), r); stone('king_d', (0, -3, 0), (13, 11, 3), r); stone('king_d', (0, -.2, 4.4), (8, 7, 6.6), r)
        hull('king', [(x, y, z) for x in (-3.4, 3.4) for y, z in ((-5.6, 1.4), (-5.2, 8.6), (-4.2, 9.6), (2.4, 9.8), (2.4, 5), (-4.6, 1.4))])  # lap and shins under the robe
        for k in (-2, -1, 0, 1, 2):
            tube('king_l', [(k * 1.3, -5.7, 1.6), (k * 1.2, -5.35, 8.4), (k * 1.0, -4.1, 9.5)], [.26, .2, .1], 4, False)
        body([(3.1, 2.2, 7, 0), (2.9, 2.2, 9.5, 0), (3.6, 2.3, 13.6, 0), (2.8, 1.9, 16.4, 0), (1.1, 1.1, 17.4, 0)], 'king'); hz = 16.9; F = at(0, 0, 0)
        for x in (-1, 1):
            tube('king', [(x * 3.3, 0, 14.2), (x * 4.4, -.8, 10.6), (x * 4.5, -4.2, 9.6)], [1.25, 1.05, .8], 6, False); ball('king_l', (x * 4.5, -4.9, 9.5), (.9, 1.0, .6), 6, 3, smooth=False)
        body([(3.9, 2.6, 11.4, .04), (3.9, 2.6, 13.8, .02), (2.9, 2.2, 16.4, 0), (1.3, 1.5, 17.3, 0)], 'king_d')
    # head: hood, hollow face, crown, beard-less chin
    H = F @ at(0, -.3, hz)
    lathe('king_d', [(1.3, -.4), (2.0, .7), (2.15, 2.4), (1.9, 3.9), (.9, 4.7), (.02, 4.9)], 10, H, False)
    ball('king_l', (0, -1.0, 2.15), (1.4, 1.35, 1.95), 16, 10, H)  # a smooth stone mask, no face at all
    crown(1.85, 3.7, 2.7, 'king_l', r, H, 7, (4,), .55)
    if pose == 'bowl':  # both hands carry a bowl with a violet flame
        for x in (-1, 1):
            tube('king', [(x * 3.3, -.4, 14.6), (x * 3.9, -2.2, 11.4), (x * 1.9, -5.0, 11.8)], [1.3, 1.1, .75], 6, False); ball('king_l', (x * 1.6, -5.3, 11.9), (.8, .8, .6), 6, 3, smooth=False)
        lathe('king_d', [(.6, 11.6), (1.9, 12.1), (2.5, 13.2), (2.2, 13.2), (.02, 12.7)], 12, at(0, -5.6, 0), False); flame((0, -5.6, 12.8), 1.25, seed=5)
    elif pose == 'shield':  # hands on a tall round-topped shield
        for x in (-1, 1):
            tube('king', [(x * 3.3, -.4, 14.6), (x * 3.8, -2.4, 11.6), (x * 1.1, -4.6, 11.4)], [1.3, 1.1, .75], 6, False); ball('king_l', (x * .85, -4.9, 11.5), (.85, .8, .6), 6, 3, smooth=False)
        P = [(-2.5, 9.4), (-1.9, 10.7), (0, 11.2), (1.9, 10.7), (2.5, 9.4), (2.2, 4), (0, 1.0), (-2.2, 4)]
        hull('king_d', [(x, y, z) for x, z in P for y in (-5.4, -4.5)]); hull('king_l', [(x * .84, y, 6.4 + (z - 6.4) * .86) for x, z in P for y in (-5.6, -5.2)]); mark('moon', at(0, -5.75, 7, s=1.1), 'gap')


# ------------------------------------------------------------------------------------------- the forgotten king's head
def gauss(x, s):
    return math.exp(-(x / s) ** 2)


def face(a, h):
    """surface of the giant head: a = angle from the front (radians), h = 0 chin .. 1 crown band; returns a point"""
    zz = h * 27; k = [(0, .74), (.14, .9), (.4, 1.0), (.72, 1.03), (1, .98)]
    w = next(p[1] + (q[1] - p[1]) * (h - p[0]) / (q[0] - p[0]) for p, q in zip(k, k[1:]) if h <= q[0] + 1e-9)
    X = math.sin(a) * w; f = .0; ax = abs(X)
    if math.cos(a) > 0:
        f += 3.1 * gauss(X, .62) * gauss(h - .32, .5) - 1.2                                     # the middle of the face comes forward
        nt = min(1, max(0, (.71 - h) / .29))                                                        # nose
        if .415 < h < .73:
            f += (1.3 + 3.9 * nt) * max(0, 1 - (ax / (.085 + .115 * nt)) ** 2) ** .6
        f += 1.7 * gauss(h - .735 - .035 * ax, .045) * (1 / (1 + math.exp((ax - .74) * 14)))       # brow
        f -= 2.3 * gauss((ax - .37), .17) * gauss(h - .615, .075)                                   # sockets
        f += 1.7 * max(0, 1 - ((ax - .37) / .2) ** 2 - ((h - .605) / .055) ** 2) ** .5              # lids
        f += 1.3 * gauss(ax - .52, .17) * gauss(h - .47, .08)                                       # cheekbones
        f -= 1.0 * gauss(ax - .5, .16) * gauss(h - .28, .1)                                         # hollow cheeks
        f += 1.5 * gauss(X, .27) * (gauss(h - .335, .024) + 1.15 * gauss(h - .262, .028))           # lips
        f -= .8 * gauss(X, .3) * gauss(h - .298, .012)
        f += 1.7 * gauss(X, .3) * gauss(h - .12, .08)                                               # chin
    r = 1 + f / 12.5
    return Vector((math.sin(a) * w * 13 * (1 + (r - 1) * .12), -math.cos(a) * w * 12 - f * max(0, math.cos(a)), zz))


def on_face(path, off):
    out = []
    for a, h in path:
        a = math.radians(a); p = face(a, h); e = .03; n = (face(a + e, h) - face(a - e, h)).cross(face(a, min(1, h + e)) - face(a, max(0, h - e))).normalized()
        out.append(p + n * off if n.dot(Vector((math.sin(a), -math.cos(a), 0))) > 0 else p - n * off)
    return out


def dense(path, n=5, seed=0, amp=0):
    q = random.Random(seed); o = []
    for p, r in zip(path, path[1:]):
        o += [(p[0] + (r[0] - p[0]) * i / n + q.uniform(-amp, amp) * 60, p[1] + (r[1] - p[1]) * i / n + q.uniform(-amp, amp)) for i in range(n)]
    return o + [path[-1]]


def head():
    """the drowned head of the forgotten king, 31 wide, 40 high: eyes closed, a broken crown, a tree's root over it with
    glowing veins; the beard goes down into the black water"""
    r = random.Random(77); na, nh = 40, 38
    A = [math.radians(-128 + 256 * i / na) for i in range(na + 1)]; Hs = [j / nh for j in range(nh + 1)]
    vs = [face(a, h) for h in Hs for a in A]
    add('king', vs, [(j * (na + 1) + i, j * (na + 1) + i + 1, (j + 1) * (na + 1) + i + 1, (j + 1) * (na + 1) + i) for j in range(nh) for i in range(na)], False)
    # the slits of the closed eyes glow, brows of long stones
    for s in (-1, 1):
        lid = [(s * d, .578 - .011 * math.sin((d - 9) / 25 * pi)) for d in range(10, 35, 3)]
        tube('vein', on_face(lid, .28), [.05] + [.2] * (len(lid) - 2) + [.05], 4, False)
        b = curve(on_face([(s * 7, .742), (s * 16, .772), (s * 27, .782), (s * 38, .762), (s * 46, .725)], .25), 3)
        tube('king_l', b, [.55 + .75 * math.sin(.35 + 2.4 * i / len(b)) for i in range(len(b) - 1)] + [.2], 6, False)
    # moustache: two carved strands to a side, over the beard
    for s in (-1, 1):
        for k in range(2):
            p = curve([(s * 1.0, -16.6 + k * .4, 10.9 - k * 1.1), (s * (4.6 + k * .2), -16.4, 10.3 - k * 1.5), (s * (8.4 + k * .4), -13.9, 7.2 - k * 1.2), (s * (10.6 + k), -11.6, 2.5), (s * (10.4 + k), -10.8, -5)])
            tube('king_l' if k == 0 else 'king_d', p, [.6 + .85 * math.sin(min(1, i / 6) * pi / 2) for i in range(len(p) - 1)] + [.5], 7, True)
    for k in range(11):
        t = (k - 5) / 5; x = t * 11; y = -12.6 + 5 * t * t; z0 = 6.8 - 0 * t + 4.5 * t * t; w = 1.55
        tube(('king', 'king_l', 'king_d')[k % 3], [(x * .8, y + 1.6, z0), (x * .92, y - .6, z0 - 3), (x * .95 + r.uniform(-.5, .5), y - .9, z0 - 7), (x * .9, y, -6)], [w * .7, w * 1.15, w, .5], 5, False)
    # hair: long slabs down from the crown at the temples
    for s in (-1, 1):
        for k in range(5):
            a = math.radians(66 + k * 15); x, y = math.sin(a) * 14.2 * s, -math.cos(a) * 13; hh = 27 - k * .4
            tube(('king_d', 'king_l', 'king')[k % 3], [(x * .97, y, hh), (x * 1.05, y * 1.03 - .5, 18), (x * 1.06 + s * (k % 2) * .7, y * 1.02 - .6, 8), (x * .98, y, -5)], [1.7, 2.1, 1.9, .9], 5, False)
    # crown, partly broken, tilted a little like the ground sank under it
    crown(13.3, 26.6, 12.5, 'king_l', r, at(0, 0, 0), 11, (3, 6), 2.6)
    lathe('king_d', [(13.2, 26.2), (12.6, 29), (9, 31.6), (0.05, 32.5)], 16, None, False)
    for k in range(11):  # bosses on the band
        a = 2 * pi * k / 11 - pi / 2; ball('king_d', (math.cos(a) * 14.7, math.sin(a) * 14.7, 27.3), (1.0, 1.0, 1.0), 6, 3, smooth=False)
    # the crack from the crown to the eye and the root that came through it
    crack = dense([(22, 1.0), (30, .92), (36, .85), (50, .76), (47, .66), (55, .56), (47, .47), (52, .36)], 3, 4, .006); P = on_face(crack, .12)
    tube('gap', P, [.85 - .6 * i / len(P) for i in range(len(P))], 4, False); tube('vein', on_face(crack, .5), [.24 - .15 * i / len(P) for i in range(len(P))], 4, False)
    roots = [([(8, 50, 3), (14, 44, 1), (17, 36, -9), (12.5, 30, -12.5)], [(44, .97), (52, .8), (50, .64), (62, .45), (55, .24), (64, .02)], 2.6), ([(-7, 50, 6), (-15, 42, 2), (-16.5, 34, -7), (-15, 28, -9)], [(-56, .98), (-66, .8), (-58, .62), (-71, .42), (-60, .2), (-70, .0)], 2.3),
             ([(2, 50, 8), (3, 42, 2), (-3, 37, -10), (-6, 30, -14.2)], [(-22, .99), (-17, .88), (-25, .79), (-42, .7), (-50, .6)], 1.7), ([(12, 48, 6), (22, 38, 4), (23, 26, 0), (18, 18, -2)], [(84, .6), (74, .42), (86, .2), (76, 0)], 1.9)]
    for k, (free, surf, R) in enumerate(roots):
        p = [Vector((x, y, z)) for x, z, y in free] + on_face(dense(surf, 2, k, .004), R * .45); p = curve(p, 2); m = len(p)
        rad = [R * (1.25 - .85 * i / m) for i in range(m)]; tube('root', p, rad, 7, True)
        q = random.Random(k + 30)  # side roots and a glowing vein winding along
        for j in range(9, m - 2, 4):
            d = Vector((q.choice((-1, 1)) * q.uniform(1.6, 3.2), -.4, -q.uniform(1.6, 3.4))); a = p[j]; tube('root', [a, a + d * .6 + Vector((0, -.3, 0)), a + d * 1.3], [rad[j] * .5, rad[j] * .3, .05], 5, False)
        v = [p[i] + Vector((math.sin(i * .55 + k) * rad[i] * .72, -rad[i] * .8, 0)) for i in range(2, m)]; tube('vein', v, [.27 * (1 - .7 * i / len(v)) + .05 for i in range(len(v))], 4, False)
    for k in range(9):  # stones round it in the water
        a = pi + pi * k / 8 + .1; x, y = math.cos(a) * r.uniform(17, 23), math.sin(a) * r.uniform(14, 18) + 2; rock('king_d', (x, y, -1.4), (r.uniform(1.6, 3.4), r.uniform(1.4, 2.6), r.uniform(1.6, 3.2)), 400 + k, 11)


def altar():
    """stone table with a bronze bowl of violet fire, a low step, two candle steps (18 wide)"""
    r = random.Random(4)
    for s, L in (((18, 9, 1.4), 0), ((14, 6.8, 1.4), 1.0)):
        for k in (-1, 0, 1):
            stone('stone_d' if L else 'stone', (k * s[0] / 3, 0, L), (s[0] / 3 - .08, s[1], s[2]), r)
    for x in (-3.4, 3.4):
        stone('stone', (x, .3, 3.2), (2.2, 3.8, 3.4), r)
    stone('stone_l', (0, .3, 5.4), (11.5, 5.2, 1.2), r); mark('crown', at(0, -2.5, 3.3, s=.9), 'gap')
    lathe('bronze', [(1.0, 6), (.7, 6.5), (1.9, 7.2), (2.4, 8.2), (2.1, 8.2), (.02, 7.6)], 12, at(0, .3, 0), False); flame((0, .3, 7.8), .85, seed=2)
    sheet('cloth', lambda u, v: (-5 + 2.6 * u + .1 * math.sin(v * 5), [-2.4, -2.72, -2.8, -2.75, -2.7][int(round(v * 4))], [6.08, 6.0, 5, 4, 3.1 - .5 * (u == .5)][int(round(v * 4))]), 2, 4, smooth=False); 
    hull('robe', [(x, y, z) for x in (2.7, 4.5) for y, z in ((-1.4, 6.05), (.2, 6.05), (-1.3, 6.5), (.1, 6.5))]); box('paper', (3.6, -.6, 6.4), (1.6, 1.3, .3))
    for x, n in ((-7.6, 6), (7.7, 7)):
        candles((x, -1.8, .7), n, n, 1.3, h=1.5)


def brazier():
    """a bronze bowl of violet fire on three legs, 8.5 high"""
    for k in range(3):
        a = 2 * pi * k / 3 + .5; tube('iron', [(math.cos(a) * 2.1, math.sin(a) * 2.1, -1.5), (math.cos(a) * 1.0, math.sin(a) * 1.0, 3), (math.cos(a) * 1.7, math.sin(a) * 1.7, 6.2)], [.3, .24, .28], 5, False)
    lathe('iron', [(1.15, 2.7), (1.3, 3), (1.15, 3.3)], 9, None, False); lathe('bronze', [(.5, 4.6), (1.7, 5.2), (2.2, 6.4), (1.9, 6.4), (.02, 5.8)], 10, None, False); flame((0, 0, 6), 1.05, seed=9)


def bowl():
    """a great bronze bowl of violet fire on three chains (origin = the floor under it; the bowl from 17 up to 21)"""
    lathe('bronze', [(.4, 16.6), (1.4, 17.2), (4, 18), (5.6, 20), (6.1, 20.8), (5.4, 20.8), (.02, 19)], 14, None, False); lathe('iron', [(6.0, 20.2), (6.6, 20.5), (6.6, 21.1), (6.0, 21.3)], 14, None, False)
    for k in range(10):
        a = 2 * pi * k / 10; hull('iron', [(math.cos(a) * 6.2 + d * -math.sin(a), math.sin(a) * 6.2 + d * math.cos(a), z) for d, z in ((-.7, 21), (.7, 21), (0, 22.8))] + [(math.cos(a) * 5.9, math.sin(a) * 5.9, 21)])
    for k in range(3):
        a = 2 * pi * k / 3 + .4; p, e = Vector((math.cos(a) * 6.2, math.sin(a) * 6.2, 21)), Vector((math.cos(a) * 1.4, math.sin(a) * 1.4, 54)); n = 24
        for i in range(n):
            c = p + (e - p) * (i + .5) / n; w = .42; d = (e - p).normalized() * .85; u = Vector((-math.sin(a), math.cos(a), 0)) if i % 2 else Vector((math.cos(a), math.sin(a), .1))
            tube('iron', [c - d, c + u * w, c + d, c - u * w, c - d], .13, 3, False, caps=False)
    flame((0, 0, 19.2), 2.6, seed=3); flame((1.6, .8, 19.4), 1.6, seed=6)


def book(c, s, rz, m, M=None, open_=False):
    q = at(*c, rz=rz); q = M @ q if M else q
    if open_:
        for k in (-1, 1):
            box(m, (k * .85 * s, 0, .1), (1.7 * s, 2.2 * s, .12), q); box('paper', (k * .8 * s, 0, .26), (1.5 * s, 2 * s, .24), q, (0, k * 5, 0))
    else:
        box(m, (0, 0, .28 * s), (1.6 * s, 2.1 * s, .56 * s), q); box('paper', (.08 * s, -.06, .28 * s), (1.55 * s, 2.1 * s, .38 * s), q)


def scribe():
    """the cult's reading place: a canopy on ropes to the wall, long table with books and candles, book shelves, stools (30 x 11)"""
    r = random.Random(6)
    for k in range(5):  # table
        box('wood_l', (0, -2.6 + (k - 2) * .92, 3.5), (12.6 + (k % 2) * .5, .86, .36))
    for x in (-5, 5):
        box('wood', (x, -2.6, 1.6), (.8, 3.4, 3.6)); box('wood', (x, -2.6, 3.1), (1, 4.2, .5))
    book((-1.2, -3, 3.7), 1.1, 6, 'cloth_l', open_=True)
    for x, y, z, rz, m in ((-4.8, -2, 3.7, 14, 'cloth'), (-4.6, -2, 4.3, -10, 'clay'), (-4.7, -2.1, 4.9, 30, 'cloth_l'), (3.1, -1.6, 3.7, -20, 'clay'), (3.0, -1.7, 4.3, 8, 'cloth')):
        book((x, y, z), 1.05, rz, m)
    tube('paper', [(4.4, -3.9, 3.95), (6, -3.2, 3.95)], .24, 6); skull((1.9, -3.6, 3.7), .8, 20); candles((5.2, -1.8, 3.7), 6, 3, .8); candles((-2.9, -1.3, 3.7), 3, 8, .5, h=1.4)
    for x, s in ((-11, 1), (11.2, -1)):  # shelves
        q = at(x, 1.6, 0, rz=s * 14)
        for sx in (-3.3, 3.3):
            box('wood', (sx, 0, 6), (.5, 2.4, 13.6), q)
        box('wood', (0, 1.1, 6), (6.8, .3, 13), q)
        for i, z in enumerate((.6, 3.8, 7, 10.2, 12.6)):
            box('wood_l', (0, 0, z), (6.6, 2.5, .4), q); xx = -2.8
            while xx < 2.6 and i < 4:
                w = r.uniform(.4, .75); h = r.uniform(1.7, 2.5)
                if r.random() < .78:
                    box(r.choice(('cloth', 'cloth_l', 'clay', 'robe')), (xx + w / 2, -.2, z + .2 + h / 2), (w - .05, 1.6, h), q, (0, r.choice((0, 0, 0, 8)), 0))
                xx += w
        candles((s * 1.5, 0, 12.8), 3, 5, .6, q)
    # canopy: cloth hung on two poles before the wall
    for x in (-8, 8):
        tube('wood', [(x, -5.6, -2), (x * 1.01, -5.5, 14.2)], [.42, .32], 6, False); tube('robe', [(x * 1.01, -5.5, 14), (x * 1.5, 1.5, 17.5)], .12, 4, False)
    def P(u, v):
        x = (u - .5) * 16.2; return x, -5.7 + 9.5 * v, 13.9 - 1.6 * math.sin(u * pi) ** 1.0 * (1 - .4 * v) + 3.2 * v + .25 * math.sin(u * 12)
    sheet('cloth', P, 8, 4, smooth=False, off=.15)
    sheet('cloth_l', lambda u, v: ((u - .5) * 16.2, -5.75 - .05 * v, P(u, 0)[2] - v * (1.1 + 1.1 * (int(round(u * 12)) % 2))), 12, 1, smooth=False)
    for x, y, rz in ((-2, -5.9, 10), (3.4, -5.8, -20)):
        q = at(x, y, 0, rz=rz); cyl('wood_l', (0, 0, 1.7), 1.05, .35, 8, M=q)
        for k in range(3):
            a = 2 * pi * k / 3; tube('wood', [(math.cos(a) * 1.1, math.sin(a) * 1.1, -1), (math.cos(a) * .6, math.sin(a) * .6, 1.8)], .16, 4, False, q)


def raven(c, s=1, rz=0, M=None):
    q = at(*c, rz=rz, s=s); q = M @ q if M else q
    hull('feather', [(0, -.75, 1.3), (-.42, -.2, 1.25), (.42, -.2, 1.25), (-.4, .4, .7), (.4, .4, .7), (0, -.4, .45), (0, .2, .35), (0, .5, 1.05)], q)
    hull('feather', [(-.3, .4, .8), (.3, .4, .8), (-.22, 1.7, .25), (.22, 1.7, .25), (0, 1.0, .75)], q); hull('feather', [(math.cos(a) * .32, -.75 + math.sin(a) * .34, z) for a in (0, 1.57, 3.14, 4.7) for z in (1.35, 1.75)] + [(0, -.72, 1.95)], q)
    hull('iron', [(-.12, -1.0, 1.55), (.12, -1.0, 1.55), (0, -1.0, 1.75), (0, -1.6, 1.42)], q)


def cage(c, R, H, seed, M=None, bird=True):
    q = at(*c, rz=seed * 17); q = M @ q if M else q; n = 10
    cyl('wood', (0, 0, 0), R * 1.05, .35, 10, M=q)
    for k in range(n):
        a = 2 * pi * k / n; u, v = math.cos(a), math.sin(a); tube('iron', [(u * R, v * R, .3), (u * R, v * R, H * .68), (u * R * .7, v * R * .7, H * .9), (0, 0, H)], .09, 3, False, q, caps=False)
    for z in (H * .34, H * .68):
        tube('iron', [(math.cos(a) * R, math.sin(a) * R, z) for a in [2 * pi * i / n for i in range(n + 1)]], .11, 3, False, q, caps=False)
    if bird:
        box('wood', (0, 0, H * .22), (.2, R * 1.8, .2), q); raven((0, 0, H * .2), R * .48, 200 + seed * 50, q)


def cages():
    """raven cages on a stand of old blocks; one bird sits free on the top (14 wide)"""
    r = random.Random(2)
    stone('stone', (-3.4, .6, 1.2), (5.4, 4.6, 5), r); stone('stone_d', (2.6, .8, .2), (6, 4.6, 3), r); stone('stone_l', (6.6, -.2, -.4), (3, 3.4, 2.4), r)
    cage((-3.4, .4, 3.7), 2.0, 6.4, 1); cage((2.6, .6, 1.7), 2.3, 7.4, 2); cage((6.9, -.6, .8), 1.4, 4.2, 4, bird=False); cage((-6.8, -2.0, -.1), 1.7, 5.2, 3)
    raven((-5.4, -.6, 3.75), 1.25, 30); raven((2.6, .6, 9.0), 1.25, -24)
    for k in range(6):
        a = r.uniform(0, 6.2); x, y = r.uniform(-6, 8), r.uniform(-4, -2); hull('feather', [(x, y, .12), (x + math.cos(a) * .9, y + math.sin(a) * .9, .16), (x + math.cos(a + .5) * .5, y + math.sin(a + .5) * .5, .2), (x + .1, y, .2)])


def drape():
    """a long cult cloth hung from iron spikes in the wall, torn hem, crown over an eye (11 x 20)"""
    r = random.Random(9); W = 10; top = 22; hem = [r.uniform(0, 2.6) for _ in range(9)]
    def P(u, v):
        s = .5 + .5 * math.cos(u * 4 * pi); return (u - .5) * W * (1 - .1 * v), -1.1 - .45 * math.sin(u * 9 + 1) * (.3 + v) - .8 * v, top - 1.5 * (1 - s) * (1 - v) - v * (17.6 - hem[int(round(u * 8))])
    sheet('cloth', P, 8, 6, smooth=False, off=.12)
    for u in (.08, .92):  # borders
        sheet('cloth_l', lambda a, b: Vector(P(u + (a - .5) * .1, b * .95)) + Vector((0, -.14, 0)), 1, 6, both=False, smooth=False)
    for k in range(3):
        x = (k - 1) * W * .5; tube('iron', [(x, 3, top + .8), (x, -1.4, top + .2), (x, -1.9, top + 1)], [.28, .22, .05], 5, False)
    mark('crown', at(0, -2.55, 15.2, s=1.7), 'violet', .14); mark('eye', at(0, -2.75, 11.6, s=1.7), 'violet', .13)


def boat():
    """a grave boat with a crowd of candles and an urn, on black water (origin = the water) 13 long"""
    n = 10; L = 6.6
    def rib(t, k):  # t -1..1 along, k side -1..1
        w = 2.2 * (1 - abs(t) ** 2.4); z = 1.2 + 1.9 * abs(t) ** 2.6; return (t * L, k * w, z)
    for s in (-1, 1):
        A = [rib(-1 + 2 * i / n, s) for i in range(n + 1)]; B = [(x * .96, y * .82, .35) for x, y, z in A]; K = [(x * .86, y * .3, -.7) for x, y, z in A]
        for P, Q, m in ((A, B, 'wood_l'), (B, K, 'wood')):
            f = [(i, i + 1, n + 2 + i, n + 1 + i) for i in range(n)]; add(m, P + Q, f); add(m, [(x * .985, y * .93, z) for x, y, z in P + Q], [tuple(reversed(q)) for q in f])
        tube('wood', A, .2, 4, False)
    hull('wood', [(x * .8, y * .6, .3) for x, y, z in [rib(-1 + 2 * i / n, s) for i in range(n + 1) for s in (-1, 1)]] + [(0, 0, .1)])
    for t in (-.42, .42):
        box('wood_l', (t * L, 0, 1.15), (.9, 3.9, .22))
    for s in (-1, 1):
        tube('wood', [(s * L, 0, 3), (s * (L + .5), 0, 4.1), (s * (L + .1), 0, 5)], [.32, .26, .1], 5, False)
    urn((0, 0, .4), 1.0, 1, 'clay'); candles((-3.2, 0, .4), 7, 4, 1.3, h=1.7); candles((3.1, 0, .4), 7, 7, 1.3, h=1.6)


def tomb():
    """a low sarcophagus of a barrow king: open a hand's width, lid with a carved sleeping shape, urns by its head (15 x 9)"""
    r = random.Random(13)
    stone('stone_d', (0, 0, -.6), (14.6, 8.4, 2.6), r)
    for k in (-1, 0, 1):
        for s in (-1, 1):
            stone('stone', (k * 3.9, s * 2.4, 2.2), (3.8, 1.0, 3.2), r)
    for s in (-1, 1):
        stone('stone', (s * 5.8, 0, 2.2), (1, 5.6, 3.2), r)
    box('hole', (0, 0, 3.2), (11, 4.4, .3)); q = at(.4, .7, 4.25, rz=7)
    stone('king_l', (0, 0, 0), (13, 5.8, 1), r, q); hull('king', [(x, y, z) for x, y, z in ((-3, -1.3, .4), (-3, 1.3, .4), (5, -.8, .4), (5, .8, .4), (-2.6, -.7, 1.6), (-2.6, .7, 1.6), (4.8, -.3, 1.1), (4.8, .3, 1.1))], q)
    ball('king', (-4.3, 0, .9), (1.0, .85, .75), 8, 4, q, False); crown(.95, 0, 1.1, 'king_l', r, q @ at(-5.0, 0, .9, ry=-90), 5, (), .3)
    urn((-6.2, -3.2, .7), 1.1, 0, 'clay'); urn((5.8, -3.1, .7), .9, 1, 'clay_d'); candles((3.2, -3.3, .7), 5, 2, .9, h=.9, glow='violet_l')


def coffin():
    """secret W22: the queen's empty coffin leaning on a stone under frost, its lid on the floor with the house's crest (a thorn through a ring)"""
    r = random.Random(7); stone('stone_d', (0, 2.4, 1.6), (5, 3, 6), r); q = at(0, 0, .2, rx=-20)
    P = [(-1.1, 0), (-1.7, 5.6), (-1.0, 7.4), (1.0, 7.4), (1.7, 5.6), (1.1, 0)]
    hull('stone', [(x * 1.12, y, z * 1.03 - .1) for x, z in P for y in (.1, 1.4)], q); hull('hole', [(x * .9, y, z * .94 + .2) for x, z in P for y in (-.02, .3)], q); hull('frost', [(x * 1.04, y, z) for x, z in P for y in (-.32, -.06)], q)
    q = at(5.2, -.8, .3, rz=28, rx=-86); hull('stone', [(x * 1.12, y, z - 3.7) for x, z in P for y in (-.3, .25)], q)
    tube('crest', [(math.cos(a) * .85, -.36, math.sin(a) * .85) for a in [2 * pi * i / 10 for i in range(11)]], .11, 4, False, q); tube('crest', [(-.9, -.4, -1.3), (.1, -.4, .1), (.8, -.4, 1.5)], [.2, .14, .02], 4, False, q)


def ribs():
    """the skeleton of an old beast sunk in the ghouls' earth: a rib cage of 7 pairs, spine, long skull (36 x 14, 19 high)"""
    r = random.Random(31); n = 8
    S = lambda t: Vector((-16 + 30 * t, 4.5, 12.5 + 5.5 * math.sin(t * pi) - 3 * t))
    tube('bone', [S(i / 12) for i in range(13)], [.7] * 13, 6, False)
    for i in range(13):
        p = S(i / 12); hull('bone', [(p.x + a, p.y + b, p.z + c) for a, b, c in ((-.8, -1, -.5), (.8, -1, -.5), (-.8, 1, -.5), (.8, 1, -.5), (-.5, 0, 1), (.5, 0, 1), (.3, 0, 2.4 - .1 * abs(i - 5)))])
    for i in range(n):
        t = .1 + .75 * i / (n - 1); p = S(t); k = math.sin(.35 + t * 2.4); w = 7.2 * k + 1
        for s in (-1, 1):
            if (i, s) in ((2, -1), (6, -1)):  # broken off
                tube('bone', [p, p + Vector((0, s * w * .8, .3)), p + Vector((.4, s * w * 1.12, -3))], [.62, .55, .3], 5, False); continue
            tube('bone', [p, p + Vector((0, s * w * .75, .6)), p + Vector((.5, s * w * 1.2, -4.5 * k)), Vector((p.x + 1.2, p.y + s * w * 1.05, p.z * .35)), Vector((p.x + 1.8, p.y + s * w * .62, -1.5))], [.62, .66, .6, .46, .2], 5, False)
    # skull lying before it
    q = at(13.5, -5.2, .3, rz=-24, s=2.5)
    hull('bone', [(x, y, z) for x, y, z in ((-1.5, 1.6, .2), (1.5, 1.6, .2), (-1.7, 1.2, 2.6), (1.7, 1.2, 2.6), (-1, 2.4, 2.8), (1, 2.4, 2.8), (-.9, -.6, 2.4), (.9, -.6, 2.4), (-1.1, -.4, .5), (1.1, -.4, .5))], q)
    hull('bone', [(-.95, -.3, 2.2), (.95, -.3, 2.2), (-.95, -.2, .7), (.95, -.2, .7), (-.6, -4, 1.0), (.6, -4, 1.0), (-.5, -4.1, .5), (.5, -4.1, .5)], q)
    for s in (-1, 1):
        ball('hole', (s * 1.0, -.42, 1.95), (.5, .3, .42), 6, 3, q, False); ball('hole', (s * .3, -3.9, 1.0), (.16, .3, .16), 5, 2, q, False); tube('bone', [(s * 1.4, 1.6, 2.5), (s * 2.6, 2.2, 3.4), (s * 3.2, 1.2, 4.6)], [.42, .32, .03], 5, False, q)
        for k in range(5):
            tube('bone', [(s * (.92 - .07 * k), -.6 - k * .75, .7), (s * (.95 - .07 * k), -.7 - k * .75, .0)], [.17, .03], 4, False, q)
    for k in range(6):
        rock('earth', (-16 + k * 6.4, 3 + r.uniform(-1.5, 3), -.9), (4.6, 3.6, r.uniform(1.6, 2.6)), 60 + k, 12)
    bones((1, -6, 0), 7, 3, 4); skull((-5, -5.6, 0), 1.1, 30); skull((-3.4, -6.4, 0), .95, -20)


def burrow():
    """where the ghouls dug in: a burst dry-stone wall round an earth hole, spilled stones, broken coffins, roots, old coins (28 x 12)"""
    r = random.Random(17); inside = lambda x, z, k=1: (x / (7.4 * k)) ** 2 + ((z - 4.5) / (8.2 * k)) ** 2 < 1
    courses(28, 18, lambda t: 1.2, 23, lambda x, z: inside(x, z) or z > 17.5 - abs(x) * .16 + 2 * math.sin(x * .8))
    lathe('earth', [(9.4, 0), (8.2, 1.6), (5.6, 4.4), (4.4, 9)], 13, at(0, 1.6, 4.4, rx=-90, s=(1, 1.1, 1)), False, .06, 3); ball('hole', (0, 8.6, 4.2), (5.4, 1.2, 5.6), 10, 4, smooth=False)
    for k in range(19):
        a = r.uniform(-1, 1); x = a * 11; y = -r.uniform(1.5, 7.5) + abs(a) * 2; s = r.uniform(.8, 1.9); stone(r.choice(('stone', 'stone_d')), (x, y, s * .22), (s * 1.7, s * 1.1, s), r, rot=(r.uniform(-30, 30), r.uniform(-25, 25), r.uniform(0, 180)))
    rock('earth', (0, -1, -1), (8.4, 4.8, 2.1), 71, 15); rock('earth', (-9, -.5, -1), (5, 3.4, 2.6), 72, 13)
    for x, y, rz, rx in ((9.4, -3.2, 34, 12), (-7.6, -4.4, -52, -8)):  # wooden coffins, broken open
        q = at(x, y, .8, rz=rz, rx=rx)
        for s in (-1, 1):
            box('wood', (s * 1.25, 0, .6), (.24, 6.6, 1.5), q)
        box('wood', (0, 0, -.1), (2.6, 6.8, .24), q); box('wood', (0, 3.3, .6), (2.5, .24, 1.5), q); box('wood', (.9, -.9, 1.6), (2.5, 5.6, .24), q, (0, 24, 16))
    for k in range(5):
        x = -6 + k * 3; tube('root', [(x, 2.4, 14 - abs(x) * .3), (x + .5, -.4, 11.6), (x + r.uniform(-1.4, 1.4), -1.2, 8.4 - k % 2 * 1.5), (x + r.uniform(-1, 1), -1.0, 6)], [.55, .45, .25, .04], 5, False)
    bones((3.4, -5.6, 0), 6, 9, 2.4); skull((-2.6, -5.4, .2), 1.15, 15)
    for k in range(6):
        cyl('coin', (4.6 + math.cos(k * 1.3) * 1.2, -7 + math.sin(k * 1.3) * .8, .1), .34, .08, 7, rot=(k * 9 - 20, 8, 0))


def roots():
    """earth and roots hanging from the vault (origin = the ceiling) 20 wide, 13 long"""
    r = random.Random(19)
    for k in range(5):
        a = k * 1.3; rock('earth', (math.cos(a) * 5.2, math.sin(a) * 3, .4), (4.4, 3.4, 1.7), 90 + k, 11)
    for k in range(13):
        a = k * 2.4; d = 1.9 * math.sqrt(k); x, y = math.cos(a) * d * 1.3, math.sin(a) * d * .7; L = r.uniform(4, 13) * (1 - .035 * d); R = .3 + .06 * L; w = r.uniform(-1.8, 1.8)
        tube('root' if k % 3 else 'root_l', [(x * .8, y * .8, 2), (x, y, -L * .2), (x + w, y + w * .5, -L * .5), (x + w * .3, y - w * .4, -L * .8), (x + w * .9, y, -L)], [R, R * .85, R * .55, R * .3, .03], 5, False)


def charms():
    """bone charms on five cords (origin = the ceiling), 8 wide: teeth, small bones, a moon of bone"""
    r = random.Random(23)
    for k, (x, y, L) in enumerate(((-3.6, .4, 9), (-1.6, -.8, 13), (.6, .7, 7.6), (2.4, -.5, 11), (4.2, .5, 8.4))):
        tube('robe', [(x, y, 2), (x + .1, y, -L * .5), (x, y, -L)], .08, 3, False, caps=False)
        for i in range(int(L / 2.2)):
            z = -L + i * 2.0; kind = (i + k) % 3
            if i == 0 and k in (1, 3):
                mark('moon', at(x, y, z - .9, s=.95), 'bone')
            elif kind == 0:
                [tube('bone', [(x + g * .12, y, z + .5), (x + g * .5, y, z - .1), (x + g * .42, y, z - .8)], [.1, .2, .02], 5, False) for g in (-1, 1)]  # a pair of teeth, never a bar across the cord
            elif kind == 1:
                tube('bone', [(x, y, z + .5), (x + .15, y, z), (x - .1, y, z - .8)], [.24, .2, .02], 5, False)
            else:
                ball('bronze', (x, y, z), (.26, .26, .3), 6, 3, smooth=False)


def floor():
    """round paving of the rite circle, radius 17: three rings of worn slabs and the crown sign (flat)"""
    r = random.Random(29)
    for R0, R1, n, m in ((13.4, 17, 26, ('stone_d', 'stone')), (9.4, 13.1, 18, ('stone', 'stone_l')), (5.2, 9.1, 12, ('stone_d', 'stone'))):
        for k in range(n):
            if r.random() < .08:
                continue
            a0, a1 = 2 * pi * (k + .03) / n, 2 * pi * (k + .97) / n; h = r.uniform(.16, .3); o = r.uniform(-.2, .2)
            am = (a0 + a1) / 2; x, y = math.cos(am) * R0, math.sin(am) * R0; h -= .4 * max(0, min(1, (-y - 4) / 7)) * (abs(x) < 13)  # the cave floor sinks a little towards the crypt
            hull(m[k % 2], [(math.cos(a) * R, math.sin(a) * R, z) for a in (a0, a1) for R in (R0 + o, R1 + o) for z in (-.8, h)])
    cyl('stone', (0, 0, -.8), 4.9, 1.0, 14); mark('crown', at(0, .1, .2, rx=-90, s=2.3), 'violet', .07)


def urns():
    """a group of grave urns, a slab and a skull (9 wide)"""
    r = random.Random(37); stone('stone', (1, 1.6, .5), (8, 3, 2.4), r)
    for x, y, z, s, k, m in ((-2.4, -.6, -.1, 1.9, 0, 'clay'), (.6, -1.2, -.1, 1.4, 1, 'clay_d'), (3, -.7, -.1, 1.6, 2, 'clay'), (-.8, 1.5, 1.7, 1.5, 1, 'clay'), (2.6, 1.7, 1.7, 1.3, 0, 'clay_d'), (-4.2, .8, -.1, 1.2, 2, 'clay_d')):
        urn((x, y, z), s, k, m, lid=k != 2)
    skull((4.6, -.9, 0), 1.0, -20)


def lantern():
    """a grave robber's lantern on a block, pack, spade and coil of rope left behind (7 wide)"""
    r = random.Random(41); stone('stone', (0, .4, .6), (3.4, 2.8, 2.8), r)
    q = at(-.3, 0, 2); cyl('warm', (0, 0, .35), .55, 1.35, 6, .5, q); cyl('iron', (0, 0, 0), .8, .35, 6, .7, q); cyl('iron', (0, 0, 1.7), .8, .6, 6, .12, q)
    for k in range(3):
        a = 2 * pi * k / 3 + .4; box('iron', (math.cos(a) * .6, math.sin(a) * .6, 1), (.12, .12, 1.4), q)
    tube('iron', [(math.cos(a) * .55, 0, 2.3 + math.sin(a) * .55) for a in [pi * i / 6 for i in range(7)]], .06, 3, False, q)
    rock('wood_l', (2.7, -.2, .9), (1.2, .95, 1.3), 5, 12); tube('shroud', [(1.6, -.1, 2.5), (3.9, -.1, 2.5)], .5, 7, False); box('wood', (2.7, -1.1, 1), (1.1, .4, .8))
    tube('wood', [(-3.4, -1.6, .2), (-1.6, .6, 4.6)], .15, 5, False); hull('iron', [(-1.9, .2, 4.2), (-1.2, .7, 4.3), (-1.7, .3, 6), (-.9, .9, 6.1), (-1.0, 1.0, 6.8)])


def offering():
    """candles left at a king's feet: a long low slab, a step, urns and a crowd of small warm flames (11 wide)"""
    r = random.Random(53)
    for k in (-1, 0, 1):
        stone('stone', (k * 3.6, 0, .4), (3.5, 3.4, 2), r); stone('stone_d', (k * 3.0, 1.3, 1.6), (2.9, 1.9, 2.6), r)
    for x, y, z, n, s in ((-3.6, -.7, 1.4, 8, 1.3), (.3, -.9, 1.4, 6, 1.1), (3.7, -.6, 1.4, 8, 1.3), (-2, 1.3, 2.9, 5, .8), (2.6, 1.3, 2.9, 5, .8), (-6.6, -1.2, 0, 5, 1), (6.4, -1.6, 0, 4, .9)):
        candles((x, y, z), n, int(x * 10), s, h=1.3)
    urn((.3, 1.2, 2.8), 1.1, 0, 'clay')


def reeds():
    """a snakes' nest: rotten reeds with eggs at the water's edge, a shed skin (8 wide)"""
    r = random.Random(43); lathe('reed', [(3.4, -.6), (3.1, .5), (2.1, 1.0), (1.4, .5), (.05, .35)], 12, None, False, .08, 4)
    for k in range(22):
        a = r.uniform(0, 6.3); R = r.uniform(1.8, 3.2); t = a + r.uniform(1, 2); p = Vector((math.cos(a) * R, math.sin(a) * R, .75)); d = Vector((math.cos(t), math.sin(t), 0)) * 1.4; tube('reed', [p - d, p + Vector((0, 0, .3)), p + d], .12, 3, False)
    for k in range(6):
        a = k * 1.05; ball('egg', (math.cos(a) * .85 * (k > 0), math.sin(a) * .85 * (k > 0), .95), (.5, .5, .68), 7, 4)
    for k in range(9):
        a = 2.2 + k * .22; x, y = math.cos(a) * 3.9, math.sin(a) * 3.3; tube('reed', [(x, y, -1), (x * 1.03, y * 1.05, 2.4), (x * 1.15, y * 1.2, r.uniform(4, 6.4))], [.13, .1, .02], 3, False)


def rib_arch(h, R, K=1 / math.cos(pi / 8), end=6):
    """one corbelled rib of a vault (Logic/CaveTerrain `corbel`: middle h, apothem R): stones under every step of the drawn
    ceiling along a corner of the octagon (K = 1: straight across a hall), from the wall up to the middle (front = the middle)"""
    r = random.Random(47); d = 0; k = 0
    H = lambda d: h * .55 + math.floor(h * .45 * min(1, d / R) / 4 + .5) * 4
    while d < R - end:
        L = r.uniform(3.4, 4.6); w = 5.6 - d * .03; z = H(d + .2); up = H(d + L + .4) - z
        stone('stone' if k % 3 else 'stone_d', (0, -(d + L / 2) * K, z - .9 + r.uniform(-.2, .2)), (w + r.uniform(-.5, .5), L * K - .12, 5), r)
        if up > 1:  # the riser of the step
            stone('stone', (0, -(d + L + .6) * K, z + up / 2 - .6), (w + .8, 3.2, up + 3.6), r, cut=.06)
        d += L; k += 1


MERGE.update({
    'wall': {'gap': 'stone_d'}, 'niches': {'bone': 'stone_l', 'hole': 'gap', 'clay_d': 'clay'}, 'king_01': {}, 'king_02': {}, 'king_03': {}, 'menhirs': {'wax': 'stone_l', 'violet_l': 'violet'},
    'altar': {'paper': 'wax', 'robe': 'cloth', 'warm_l': 'warm', 'gap': 'stone_d', 'violet_l': 'violet', 'stone_l': 'stone'}, 'brazier': {},
    'scribe': {'warm_l': 'warm', 'clay': 'cloth_l', 'robe': 'cloth', 'bone': 'paper', 'wax': 'paper', 'hole': 'cloth'},
    'cages': {'stone_l': 'stone', 'stone_d': 'stone'}, 'boat': {'warm_l': 'warm', 'clay': 'wood_l'}, 'tomb': {'king_l': 'king', 'clay_d': 'clay', 'stone_l': 'king', 'wax': 'king', 'hole': 'stone_d'},
    'coffin': {'stone_d': 'stone'}, 'burrow': {'bone': 'bone', 'stone_d': 'stone'}, 'urns': {'clay_d': 'clay', 'stone_l': 'stone', 'bone': 'stone'}, 'reeds': {}, 'offering': {'warm_l': 'warm', 'stone_l': 'stone'},
    'lantern': {'shroud': 'wood_l', 'wood': 'wood_l'}, 'charms': {'bronze': 'bone'}, 'pier': {'stone_d': 'stone'}, 'gate': {'stone_d': 'stone'},
})
MODELS = {'wall': wall, 'niches': niches, 'pier': pier, 'rib_02': lambda: rib_arch(51.7, 67.5), 'rib_03': lambda: rib_arch(42.3, 62.1, 1, 0), 'rib_04': lambda: rib_arch(61.1, 59.4), 'rib_06': lambda: rib_arch(49.35, 60.75), 'gate': gate, 'menhirs': menhirs, 'menhirs_02': lambda: menhirs(True), 'king_01': king, 'king_02': lambda: king('bowl'),
          'king_03': lambda: king('throne'), 'head': head, 'altar': altar, 'brazier': brazier, 'bowl': bowl, 'scribe': scribe, 'cages': cages, 'drape': drape, 'boat': boat, 'tomb': tomb, 'coffin': coffin,
          'ribs': ribs, 'burrow': burrow, 'roots': roots, 'charms': charms, 'floor': floor, 'urns': urns, 'lantern': lantern, 'reeds': reeds, 'offering': offering}


def lin(h):
    v = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return [c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4 for c in v]


def export(name):
    pre = f'cave_barrow_{name}' if name[-1].isdigit() else f'cave_barrow_{name}_01'
    bpy.ops.wm.read_factory_settings(use_empty=True); G.clear(); NOW[0] = name; MODELS[name](); total = 0
    lo, hi = Vector((1e9,) * 3), Vector((-1e9,) * 3); big = 0
    for m, (V, F) in G.items():
        d = C[m]; me = bpy.data.meshes.new(pre); me.from_pydata(V, [], [f for f, _ in F]); me.validate()
        me.polygons.foreach_set('use_smooth', [F[i][1] if i < len(F) else False for i in range(len(me.polygons))]); 
        if any(s for _, s in F):  # one-sided pieces keep their winding, closed smooth ones are recalculated by the exporter
            me.update()
        mt = bpy.data.materials.new(m); mt.use_nodes = True; p = mt.node_tree.nodes['Principled BSDF']; col = (*lin(d[0]), 1)
        p.inputs['Base Color'].default_value = col; p.inputs['Roughness'].default_value = .35 if m in ('bronze', 'iron') else .9
        if len(d) > 2 and d[2]:
            p.inputs['Emission Color'].default_value = col; p.inputs['Emission Strength'].default_value = d[2]
        if len(d) > 3:
            p.inputs['Alpha'].default_value = d[3]; mt.surface_render_method = 'BLENDED'
        me.materials.append(mt)
        n = sum(len(f.vertices) - 2 for f in me.polygons); total += n; big = max(big, n)
        for v in V:
            lo = Vector(map(min, lo, v)); hi = Vector(map(max, hi, v))
        bpy.context.scene.collection.objects.link(bpy.data.objects.new(f'{pre}_{m}__{d[1]}', me))
    bpy.ops.export_scene.gltf(filepath=os.path.join(HERE, pre + '.glb'), export_format='GLB', export_yup=True, export_texcoords=False)
    print(f'MODEL {name}: {total} tris, {len(G)} parts, biggest {big}, {[round(v, 1) for v in lo]} .. {[round(v, 1) for v in hi]}')


for name in (sys.argv[1].split(',') if len(sys.argv) > 1 else MODELS):
    export(name)
