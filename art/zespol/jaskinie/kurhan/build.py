"""Cultist Barrow (duskwood_barrow), team models v02: python3 build.py [name,name]
1 unit = 1 stud, Z up, front = -Y (to the room), origin = floor (hanging models: the ceiling). One mesh per colour:
<glb>_<part>__<Roblox material>."""
import math, os, random, sys
import bpy, bmesh
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '../../miasto/okna'))
from odwroc import closed  # noqa: E402
from sprawdz_belki import judge, pieces  # noqa: E402
pi = math.pi
# colour: hex, Roblox material, glow (Neon), alpha
C = {
    'stone': ('#6C707C', 'Slate'), 'stone_d': ('#41434F', 'Slate'), 'stone_l': ('#8D919C', 'Slate'), 'gap': ('#1D1C25', 'Slate'),
    'king': ('#848895', 'Slate'), 'king_d': ('#565965', 'Slate'), 'king_l': ('#A3A7B1', 'Slate'), 'void': ('#09080D', 'SmoothPlastic'),
    'root': ('#3A3530', 'Wood'), 'root_l': ('#4A443C', 'Wood'), 'wet': ('#33363F', 'Slate'), 'earth': ('#3E342F', 'Ground'),
    'vein': ('#8438E8', 'Neon', 1.3),
    'cloth': ('#35254F', 'Fabric'), 'cloth_l': ('#54407A', 'Fabric'), 'robe': ('#292331', 'Fabric'), 'shroud': ('#A49C90', 'Fabric'),
    'wood': ('#46342A', 'Wood'), 'wood_l': ('#6B4F3A', 'WoodPlanks'), 'iron': ('#26262D', 'Metal'), 'bronze': ('#80633C', 'Metal'),
    'bone': ('#C9C0A6', 'SmoothPlastic'), 'hole': ('#141119', 'SmoothPlastic'), 'wax': ('#D8CDB0', 'SmoothPlastic'),
    'warm': ('#FFB35C', 'Neon', 2.0), 'warm_l': ('#FFD08A', 'Neon', 2.0), 'paper': ('#C8B994', 'SmoothPlastic'),
    'clay': ('#5E4A44', 'Slate'), 'clay_d': ('#453A38', 'Slate'), 'feather': ('#1B1A24', 'SmoothPlastic'),
    'coin': ('#C9A45C', 'Metal'), 'frost': ('#B9D4E4', 'Ice', 0, .55), 'crest': ('#C9D2DA', 'Metal'),
    # after the game's screenshots: the statues' cloth in three tones a step apart, old bone, the underside of a capstone
    'kingr_f': ('#9A9CA3', 'Slate'),  # faces and crowns: the palest stone of a king, his hood the darkest
    'kingr': ('#555863', 'Slate'), 'kingr_d': ('#373944', 'Slate'), 'kingr_l': ('#696C76', 'Slate'),
    # the great head: a paler, warmer stone than any other in the barrow
    'kingh': ('#CABBA0', 'Limestone'), 'kingh_d': ('#7A6D59', 'Limestone'), 'kingh_l': ('#EBDFC4', 'Limestone'),
    'bone_o': ('#7C7464', 'Limestone'), 'bone_k': ('#352F27', 'Limestone'), 'under': ('#292A34', 'Slate'), 'rope': ('#4F453B', 'Wood'),
    # the game shows Neon three times as bright, and '#8A35F0' burnt out to flat pink: the signs and all violet flames start low
    # in red (the flames' glow here = what the game shows, 3 x the colour)
    'sign': ('#4C3E9C', 'Neon', 1.3), 'fire_d': ('#3E3089', 'Neon', 11.9), 'fire_m': ('#5C48B8', 'Neon', 6.3), 'fire_l': ('#9A90E2', 'Neon', 3.95),
    'forged': ('#292832', 'Slate'), 'hoop': ('#41424E', 'Metal'), 'cage': ('#4B443F', 'Metal'),
    'turf': ('#464C31', 'Grass'),  # the sods over the way out and the mossy roots in them
    'fungus': ('#A8C45E', 'Neon', 1.4), 'reed': ('#5C5538', 'Fabric'), 'egg': ('#CFCBB4', 'SmoothPlastic'),
}
G = {}
MERGE = {}  # model -> {colour: the colour it is drawn with}, so that no model has more than 8 meshes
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
    a, b = ('warm', 'warm_l') if warm else ('fire_m', 'fire_l'); q = random.Random(seed)
    hs = (2.9, 1.5, 2.3, 1.2, 2.6, 1.7) if s > .7 else (2.8, 1.5, 2.1)
    for k, h in enumerate(hs):
        t = 2 * pi * k / len(hs) + q.uniform(-.25, .25); d = .5 * s; h *= q.uniform(.88, 1.12) * s; r = (.26 + .06 * h / s) * s; u, v = math.cos(t), math.sin(t); w = q.choice((-1, 1)) * .2 * s
        P = [(c[0] + u * d * e + w * f * -v, c[1] + v * d * e + w * f * u, c[2] + h * g) for e, f, g in ((.8, 0, 0), (1.3, .4, .22), (1.05, 1.3, .52), (.8, .2, .78), (.95, -1.1, 1))]
        R = [r * .8, r * 1.15, r * .8, r * .4, .01]
        for m, i, j in ((a, 0, 5),) if warm else ((a, 0, 3), ('fire_d', 2, 5)):  # a violet tongue darkens to its tip
            tube(m, P[i:j], R[i:j], 4, False, M, **({} if warm else {'caps': False}))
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


def mark(kind, M, m='sign', r=.14):
    """the barrow's own signs, no script: crown, eye, claw (about 2.4 wide, facing -Y)"""
    def line(p, close=False, k=1):
        p = [(x, 0, z) for x, z in p]; tube(m, p + p[:1] if close else p, r * k, 4, False, M)
    if kind == 'crown':
        line([(-1.1, -.7), (-1.25, .6), (-.62, 0), (0, 1.0), (.62, 0), (1.25, .6), (1.1, -.7)], True)
    elif kind == 'eye':
        n = 8
        for g in (-1, 1):
            line([(-1.4 + 2.8 * i / n, g * .75 * math.sin(pi * i / n)) for i in range(n + 1)])
        ball(m, (0, 0, 0), (.32, .16, .5), 6, 3, M)
    else:
        for k in (-1, 0, 1):
            tube(m, [(k * .7 + .3, 0, 1.1 - abs(k) * .2), (k * .7, 0, .1), (k * .7 - .5, 0, -1.1 + abs(k) * .3)], [r * .5, r * 1.6, .02], 4, False, M)


def fungus(c, n, seed, r=1.6, s=1, M=None):
    """small pale caps, the only light of the ghouls' own"""
    q = random.Random(seed)
    for k in range(n):
        a = k * 2.4; d = r * math.sqrt(k / n); x, y = c[0] + math.cos(a) * d, c[1] + math.sin(a) * d * .7; h = q.uniform(.5, 1.3) * s; w = q.uniform(.28, .55) * s
        tube('bone', [(x, y, c[2] - .5), (x + .05, y, c[2] + h)], [.13 * s, .09 * s], 4, False, M)
        lathe('fungus', [(w, 0), (w * .8, w * .45), (.02, w * .75)], 6, (M @ at(x + .05, y, c[2] + h - .05, rx=q.uniform(-14, 14))) if M else at(x + .05, y, c[2] + h - .05, rx=q.uniform(-14, 14)), False)
        add('bone', [(x + .05 + math.cos(2 * pi * j / 6) * w, y + math.sin(2 * pi * j / 6) * w, c[2] + h - .05) for j in range(6)], [(5, 4, 3, 2, 1, 0)], False, M)


def bend(R):
    """wraps the model round a hall of radius R: its sides come towards the room (-Y)"""
    for V, _ in G.values():
        for v in V:
            v.y -= v.x * v.x / (2 * R)


def cut(m, co, no, to=None, cap=True):
    """cuts what lies beyond a plane off the mesh m; it is lost, or repainted with the colour `to`"""
    if m not in G:
        return
    V, F = G[m]; b = bmesh.new(); vs = [b.verts.new(v) for v in V]; sm = {}
    for f, k in F:
        try:
            b.faces.new([vs[i] for i in f]).smooth = k
        except ValueError:
            pass
    r = bmesh.ops.bisect_plane(b, geom=b.verts[:] + b.edges[:] + b.faces[:], dist=1e-4, plane_co=co, plane_no=no, clear_outer=to is None)
    if to is None and cap:
        bmesh.ops.holes_fill(b, edges=[e for e in r['geom_cut'] if isinstance(e, bmesh.types.BMEdge) and e.is_valid and e.is_boundary])
    far = lambda f: (f.calc_center_median() - Vector(co)).dot(Vector(no)) > 0
    del G[m]
    for f in b.faces:
        add(to if to and far(f) else m, [v.co.copy() for v in f.verts], [tuple(range(len(f.verts)))], f.smooth)
    b.free()


def candles(c, n, seed, spread=1.2, M=None, h=1.1, glow='warm'):
    q = random.Random(seed)
    for k in range(n):
        a = k * 2.4; d = spread * math.sqrt(k / max(1, n)); x, y = c[0] + math.cos(a) * d, c[1] + math.sin(a) * d * .8; L = h * q.uniform(.55, 1.25); r = q.uniform(.16, .24)
        cyl('wax', (x, y, c[2]), r * 1.15, L, 6, r, M)
        tube(glow, [(x, y, c[2] + L), (x + .03, y, c[2] + L + .24), (x, y, c[2] + L + .62)], [.07, .15, .01], 4, False, M)


def urn(c, s=1, seed=0, m='clay', M=None, lid=True, n=None):
    k = seed % 3
    prof = [[(.45, 0), (.95, .55), (1.05, 1.2), (.62, 1.9), (.5, 2.2), (.72, 2.45)], [(.5, 0), (.75, .4), (.95, 1.5), (.8, 2.3), (.45, 2.55), (.6, 2.8)], [(.6, 0), (1.15, .5), (1.2, .95), (.75, 1.5), (.8, 1.7)]][k]
    q = at(*c, s=s, rz=seed * 40); q = M @ q if M else q
    n = n or (6 if NOW[0] == 'niches' else 8); lathe(m, prof, n, q); z = prof[-1][1]; r = prof[-1][0]
    if lid:
        lathe('stone_l' if k else m, [(r * 1.1, z), (r * .9, z + .25), (.18, z + .4), (.02, z + .7)], n, q)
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
    f = lambda t: 0 if t < .8 else -(math.floor((t - .8) / .1) + 1) * 1.05
    courses(30, 27, f, 11); back(29, 26, 2.2, -2)
    for x, w, R, z in ((7.4, -1.6, .55, 2), (11.8, 1.3, .4, 8), (2.4, 1.0, .34, 11)):  # roots over its top, close on the face, side by side: they never cross
        p = curve([(x, 6, 30), (x, -2.4, 27.6), (x + w * .3, -2.5, 24.6), (x + w, -1.3, 20.6), (x + w * .1, -.35, 17.4), (x - w * .5, -.4, 13.5), (x + w * .4, -.4, (13.5 + z) / 2), (x, -.3, z)], 1); m = len(p)
        tube('root', p, [R * (1.2 - 1.05 * i / m) for i in range(m)], 4, False)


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


def gate():
    """two standing stones and a capstone of fitted blocks over a way: clear 24.5 x 21.7; the capstone is thin along the way (3.4) and
    dark underneath, so that the camera behind the player sees the hall and not the stone"""
    r = random.Random(8)
    for s in (-1, 1):
        megalith('stone', 24.4, 6.2, 5, r, at(s * 15.4, 0, 0, rz=s * 5), -s * .5)
        megalith('stone_d', 11.5, 4, 3.6, r, at(s * 19.6, -.8, 0, rz=s * 24), s * .7)
        stone('stone_l', (s * 14.2, -3.4, .2), (2.4, 2, 1.2), r)
    x = -19.4
    for k, w in enumerate((8.2, 6.4, 7.6, 5.6, 6.6, 5.2)):  # blocks side by side, every one with its own dark sole
        up = 1.1 * math.sin(pi * (x + w / 2 + 19.4) / 39) + r.uniform(-.18, .18); q = at(x + w / 2, r.uniform(-.3, .3), 21.8 + up, ry=r.uniform(-1.5, 1.5)); h = 4.4 + r.uniform(-.3, .5)
        hull('stone_d' if k % 2 else 'stone', [(sx * (w / 2 - .12), sy * 1.7, z) for sx in (-1, 1) for sy in (-1, 1) for z in (.55, h - .5)] + [(sx * (w / 2 - .5), sy * 1.2, h) for sx in (-1, 1) for sy in (-1, 1)], q)
        hull('under', [(sx * (w / 2 - .12), sy * 1.7, .6) for sx in (-1, 1) for sy in (-1, 1)] + [(sx * (w / 2 - .75), sy * 1.05, 0) for sx in (-1, 1) for sy in (-1, 1)], q); x += w
    stone('stone_d', (-6, .3, 28.6), (10, 2.8, 2), r, rot=(0, -2, 3)); stone('stone', (4.6, .2, 28.8), (9.6, 2.6, 2), r, rot=(0, 2, -2))


def menhirs(alt=False):
    """three great standing stones; the cult has painted one of them"""
    r = random.Random(14 if alt else 12)
    L = ((-7.4, 1.6, 16, 5.6, 14, 'stone_d', 1.2), (.2, .4, 24, 7.2, -4, 'stone', -.8), (8, 1.8, 13.5, 5, -18, 'stone_l', 1.0)) if not alt else ((-6, .8, 21, 6.4, 10, 'stone', .9), (2.6, 1.8, 14.5, 5.4, -8, 'stone_d', -1.6), (8.8, 1.4, 9, 4.6, -22, 'stone_l', 1.6))
    for x, y, H, w, rz, m, l in L:
        megalith(m, H, w, w * .62, r, at(x, y, 0, rz=rz), l)
    x, y, H, w, rz = L[0 if alt else 1][:5]
    mark('claw' if alt else 'eye', at(x, y, H * .52, rz=rz) @ at(L[0 if alt else 1][6] * .5, -w * .36, 0, s=1.4), 'sign', .1)
    for k in range(7):
        a = r.uniform(3.4, 6.0); d = r.uniform(6, 9.5); rock('stone_d' if k % 2 else 'stone', (math.cos(a) * d * 1.25, 1 + math.sin(a) * d * .45, .1), (r.uniform(.7, 1.5), r.uniform(.6, 1.2), r.uniform(.5, 1)), 40 + k, 9)
    if not alt:
        candles((-3.6, -3.2, .1), 6, 4, 1.4, h=1.0, glow='fire_l')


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
        a = 2 * pi * (k + .5) / n - pi / 2; w = R * math.sin(pi / n) * 1.7; H = h * (r.uniform(.3, .62) if k in broken else r.uniform(.85, 1.08))
        q = at(math.cos(a) * R * 1.03, math.sin(a) * R * 1.03, z, rz=math.degrees(a) + 90); q = M @ q if M else q; y = t * .5
        top = [(-.5 * w * .52, H * .8), (0, H), (.5 * w * .52, H * .76)] if k not in broken else [(-.5 * w * .8, H * .7), (.1 * w, H), (.5 * w * .7, H * .5)]
        hull(m, [(x, yy, zz) for x, zz in [(-.5 * w, 0), (.5 * w, 0)] + top for yy in (-y, y)], q)


def ring_crown(M):
    """the low crown of every king: a broad plain band and five equal short points, all of them over the front half, where the hall sees them"""
    lathe('king_f', [(1.85, 3.35), (2.35, 3.35), (2.35, 4.6), (1.75, 4.6)], 10, M, False)
    for k in range(5):
        a = math.radians(41 * (k - 2)); q = M @ at(math.sin(a) * 2.1, -math.cos(a) * 2.1, 4.55, rz=math.degrees(a))
        hull('king_f', [(-.62, -.24, 0), (.62, -.24, 0), (.62, .24, 0), (-.62, .24, 0), (0, 0, 1.15)], q)


def calm_face(M):
    """a king's stone face in his hood (3 wide, chin at 0, front -Y): brows, closed eyes, a long nose, moustache and a long plaited beard"""
    hull('king_f', [(sx * w, y, z) for w, y, z in ((1.2, -1.5, 3.7), (1.62, -1.35, 2.3), (1.45, -1.4, 1.0), (.75, -1.5, -.2), (.75, -2.3, 3.6), (.95, -2.35, 1.35), (.45, -2.4, .2)) for sx in (-1, 1)], M)
    hull('king_f', [(-.17, -2.3, 2.75), (.17, -2.3, 2.75), (0, -2.62, 2.7), (-.42, -2.3, 1.3), (.42, -2.3, 1.3), (-.2, -3.05, 1.36), (.2, -3.05, 1.36)], M)
    for s in (-1, 1):
        ball('king_d', (s * .74, -2.2, 2.16), (.5, .2, .31), 6, 3, M, False, rz=s * 14)  # the socket, in it the lid of a closed eye
        ball('king_f', (s * .74, -2.32, 2.26), (.44, .22, .27), 6, 3, M, False, rz=s * 14)
        tube('king_f', [(s * .1, -2.5, 2.66), (s * .75, -2.62, 2.92), (s * 1.42, -1.95, 2.55)], [.17, .27, .1], 5, False, M)
        tube('king', [(s * .04, -2.75, 1.02), (s * .7, -2.75, .72), (s * 1.25, -2.4, -.15), (s * 1.15, -2.45, -.9)], [.24, .3, .22, .05], 5, False, M)  # moustache
    for k, (x, L, m) in enumerate(((-1.05, 1.5, 'king_d'), (1.05, 1.5, 'king_d'), (-.55, 2.7, 'king'), (.55, 2.7, 'king'), (0, 3.7, 'king_l'))):
        y = -2.05 - .3 * (k > 1) - .2 * (k > 3); tube(m, [(x * 1.1, y, .75), (x * 1.02, y - .35, -L * .35), (x * .6, y - .55, -L)], [.42, .44, .07], 5, False, M)


def king(pose='shield', broken=False, dais=False):
    """a king of the barrow, 23 high: long stiff robe, mantle, crown, a calm bearded face in the hood; `broken`: one shoulder
    is gone, the whole figure leans"""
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
    def pleat(prof, k, wide, thin):
        """cloth round the figure in k folds: a wide face falls away from every crest, a thin one in the shade climbs to the next"""
        vs = []
        for hx, hy, z, f in prof:
            for j in range(2 * k):
                a = 2 * pi * (j // 2 + .7 * (j % 2)) / k + .06 * math.sin(z * .5 + j); g = 1 - f if j % 2 else 1 + f; vs.append((math.cos(a) * hx * g, math.sin(a) * hy * g, z))
        for i in range(len(prof) - 1):
            for j in range(2 * k):
                a, b = i * 2 * k + j, i * 2 * k + (j + 1) % (2 * k); add(thin if j % 2 else wide, [vs[a], vs[b], vs[b + 2 * k], vs[a + 2 * k]], [(0, 1, 2, 3)])
    def panel(rows, k, wide, thin, deep=.42):
        """hanging folds of a front: rows (half width, y, z) from the top down"""
        for (w0, y0, z0), (w1, y1, z1) in zip(rows, rows[1:]):
            X = lambda j, w: -w + 2 * w * (j // 2 + .66 * (j % 2)) / k
            for j in range(2 * k):
                p, q = (deep * (j % 2), deep * ((j + 1) % 2)); add(thin if j % 2 else wide, [(X(j, w1), y1 + p, z1), (X(j + 1, w1), y1 + q, z1), (X(j + 1, w0), y0 + q * .7, z0), (X(j, w0), y0 + p * .7, z0)], [(0, 1, 2, 3)])
    def sleeve(p, rad):
        """an arm in a wide sleeve: two hanging folds under it, a light cuff"""
        tube('king', p, rad, 6, False); a, b, c = [Vector(v) for v in p]; R = rad[1]
        for t, m, L in ((0, 'king_d', 2.6), (.5, 'king', 3.3), (1, 'king_d', 2.3)):
            e = b + (c - b) * t * .8; hull(m, [e + Vector(v) for v in ((-.34, 0, 0), (.34, 0, 0), (0, -.45, -R * .3), (0, .5, -R * .3), (-.2, .1, -R - L * .6), (.2, .1, -R - L * .6), (0, 0, -R - L))])
        d = (c - b).normalized(); tube('king_l', [c - d * .7, c + d * .1], [rad[2] * 1.28, rad[2] * 1.34], 6, False)
    if pose != 'throne':
        body([(4.4, 3.8, -3, 0), (4.6, 4.0, .9, 0), (4.1, 3.5, 1.2, 0)], 'king_d')
        pleat([(4.5, 3.5, 1.0, .1), (4.0, 3.0, 7.5, .085), (4.1, 2.8, 13.6, .06), (3.7, 2.5, 15.8, .045), (2.7, 2.1, 17.2, .03), (1.3, 1.5, 18.1, 0)], 11, 'king', 'king_d')  # the mantle, open in front:
        panel([(1.5, -2.95, 15.6), (1.8, -3.3, 10.5), (2.1, -3.75, 5), (2.5, -4.15, 1.2)], 5, 'king_l', 'king')
        for x in (-1, 1):  # its two hems and the collar
            tube('king', [(x * 1.65, -2.7, 16.2), (x * 2.0, -3.35, 10.5), (x * 2.7, -4.0, 1.3)], [.42, .4, .5], 4, False)
        tube('king_l', [(-2.9, -1.2, 16.6), (-1.5, -2.75, 15.6), (0, -3.25, 14.9), (1.5, -2.75, 15.6), (2.9, -1.2, 16.6)], [.3, .42, .5, .42, .3], 5, False); ball('king_d', (0, -3.65, 14.8), (.62, .3, .7), 6, 3, smooth=False)
        F = at(0, 0, 0); hz = 17.6
    else:
        F = at(0, 1.2, 2.2); hz = 17.6
        for s in (-1, 1):  # throne: arms, back, step
            stone('king_d', (s * 4.6, -1.2, 4.6), (1.8, 7.4, 7), r); stone('king_l', (s * 4.6, -1.4, 8.5), (2.4, 8.2, 1.1), r)
        stone('king_d', (0, 4, 10), (12.4, 3, 26), r, cut=.12); stone('king_d', (0, 3.9, 23.4), (12, 3.6, 1.8), r); stone('king_d', (0, -3, 0), (13, 11, 3), r); stone('king_d', (0, -.2, 4.4), (8, 7, 6.6), r)
        hull('king', [(x, y, z) for x in (-3.4, 3.4) for y, z in ((-5.6, 1.4), (-5.2, 8.6), (-4.2, 9.6), (2.4, 9.8), (2.4, 5), (-4.6, 1.4))])  # lap and shins under the robe
        panel([(3.1, -4.35, 9.9), (3.35, -5.5, 8.7), (3.5, -5.9, 5), (3.8, -6.2, 1.2)], 7, 'king_l', 'king', .5)
        body([(3.1, 2.2, 7, 0), (2.9, 2.2, 9.5, 0), (3.2, 2.1, 12, 0)], 'king_d'); hz = 16.9; F = at(0, 0, 0)
        for x in (-1, 1):
            sleeve([(x * 3.3, 0, 14.2), (x * 4.4, -.8, 10.6), (x * 4.5, -4.2, 9.6)], [1.25, 1.05, .8]); ball('king_l', (x * 4.5, -4.9, 9.5), (.9, 1.0, .6), 6, 3, smooth=False)
        pleat([(4.0, 2.75, 8.8, .09), (3.9, 2.65, 13.4, .06), (2.9, 2.2, 16.2, .04), (1.3, 1.5, 17.3, 0)], 10, 'king', 'king_d')
        panel([(1.3, -2.55, 14.9), (1.6, -3.0, 9.8)], 4, 'king_l', 'king', .35)
    if broken:  # the left shoulder and arm split off
        for m in list(G):
            cut(m, (-1.9, 0, 14.2), (-.86, .1, .5))
    # head: hood, the face in it, crown
    H = F @ at(0, -.3, hz) @ (at(.2, 0, .1, rx=9, ry=8) if broken else Matrix.Identity(4)); P = [(1.3, -.4), (2.0, .7), (2.15, 2.4), (1.9, 3.9), (.9, 4.7), (.02, 4.9)]; n = 10
    add('king_d', [(math.cos(2 * pi * j / n) * q, max(-.9, math.sin(2 * pi * j / n) * q), z) for q, z in P for j in range(n)], [(i * n + j, i * n + (j + 1) % n, i * n + n + (j + 1) % n, i * n + n + j) for i in range(len(P) - 1) for j in range(n)], False, H)
    n = 12; O = lambda a, b, y: [(math.cos(2 * pi * j / n) * a, y, 1.8 + math.sin(2 * pi * j / n) * b) for j in range(n)]; ringf = [(i * n + j, i * n + (j + 1) % n, i * n + n + (j + 1) % n, i * n + n + j) for i in range(2) for j in range(n)]
    add('king_d', O(1.95, 2.2, -.7) + O(1.86, 2.1, -1.95) + O(1.5, 1.8, -1.75), ringf, False, H); calm_face(H)
    ring_crown(H)
    if pose == 'bowl':  # both hands hold a bowl at his belt, its violet flame ends under the beard
        for x in (-1, 1):
            sleeve([(x * 3.3, -.4, 14.6), (x * 4.3, -1.9, 10.6), (x * 1.9, -5.0, 8.6)], [1.3, 1.1, .75]); ball('king_l', (x * 1.6, -5.3, 8.7), (.8, .8, .6), 6, 3, smooth=False)
        lathe('king_d', [(.6, 8.4), (1.9, 8.9), (2.5, 10), (2.2, 10), (.02, 9.5)], 10, at(0, -5.6, 0), False); flame((0, -5.6, 9.6), .95, seed=5)
    elif pose == 'shield':  # a great shield before him, a hand on each of its corners
        for x in (-1, 1):
            if broken and x < 0:
                continue
            sleeve([(x * 3.3, -.3, 14.6), (x * 4.5, -1.6, 11.6), (x * 3.0, -4.4, 10.3)], [1.35, 1.15, .8]); ball('king_l', (x * 2.75, -4.9, 10.0), (.95, .95, .75), 6, 3, smooth=False)
        P = [(-3.7, 7.6), (-3.1, 9.4), (0, 10.2), (3.1, 9.4), (3.7, 7.6), (3.2, 2.2), (0, -1.6), (-3.2, 2.2)]
        hull('king_d', [(x, y, z) for x, z in P for y in (-5.5, -4.4)]); hull('king', [(x * .85, y, 5 + (z - 5) * .87) for x, z in P for y in (-5.75, -5.2)]); hull('king_l', [(x * .4, y, 5.4 + (z - 5) * .42) for x, z in P for y in (-6.0, -5.6)])
        ball('king_d', (0, -6.0, 5.4), (.75, .45, .85), 8, 4, smooth=False)
    if dais:  # the lord of the chamber: all of him 4 higher, on two steps of fitted stones with the candles of the dead on them
        for V, _ in G.values():
            for v in V:
                v.z += 4.2
        for z, w, f, k in ((-1.2, 23, -10.2, 6), (1.9, 18.5, -8.9, 5)):
            for i in range(k):
                L = w / k; stone('king' if (i + k) % 3 else 'king_l', (-w / 2 + L * (i + .5), (f + 5.6) / 2 + r.uniform(-.15, .15), z + 1.5), (L - .12, 5.6 - f, 3.05 + r.uniform(-.12, .12)), r)
        for x, y, z, n_, s_ in ((-7.0, -7.2, 3.4, 9, 1.2), (7.0, -7.1, 3.4, 9, 1.2), (-10.3, -8.4, .3, 7, .8), (10.3, -8.6, .3, 8, .8)):
            candles((x, y, z), n_, int(x * 10), s_, h=1.5)
        for s in (-1, 1):  # a plain post at each corner of the throne
            tube('king', [(s * 7.4, 4.0, 2), (s * 7.4, 4.0, 14), (s * 7.5, 3.9, 24)], [1.3, 1.15, .5], 6, False)
    if broken:
        M = at(0, 0, 0, ry=11, rx=5)
        for V, _ in G.values():
            for v in V:
                v.xyz = M @ v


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
            nose = (1.3 + 3.9 * nt) * max(0, 1 - (ax / (.085 + .115 * nt)) ** 2) ** .6
            f += min(nose, 2.9 + 40 * (h - .435) - 11 * X) if h < .5 else nose                       # its tip is broken off
        f += 2.3 * gauss(h - .705 - .09 * ax, .045) * (1 / (1 + math.exp((ax - .74) * 14)))       # brow
        f -= 4.6 * gauss((ax - .37), .19) * gauss(h - .61, .08)                                    # sockets
        f += 1.9 * max(0, 1 - ((ax - .37) / .2) ** 2 - ((h - .605) / .055) ** 2) ** .5              # lids
        f += 1.3 * gauss(ax - .52, .17) * gauss(h - .47, .08)                                       # cheekbones
        f -= 1.0 * gauss(ax - .5, .16) * gauss(h - .28, .1)                                         # hollow cheeks
        f += 1.5 * gauss(X, .27) * (gauss(h - .335, .024) + 1.15 * gauss(h - .262, .028))           # lips
        f -= .8 * gauss(X, .3) * gauss(h - .298, .012)
        if ((X + .56) / .17) ** 2 + ((h - .43 - .25 * (X + .56)) / .075) ** 2 < 1:
            f -= 1.5                                                                                # a piece of the cheek is gone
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
    for s in (-1, 1):  # old dark stone in the sockets, round the lids
        n = 18; g = [on_face([(s * math.degrees(math.asin(cx + math.cos(2 * pi * k / n) * a)), ch + math.sin(2 * pi * k / n) * b) for k in range(n)], .22) for cx, ch, a, b in ((.375, .595, .185, .046), (.378, .609, .225, .066), (.382, .622, .262, .086))]
        add('king_d', sum(g, []), [f if s > 0 else f[::-1] for i in (0, 1) for k in range(n) for f in [(i * n + k, i * n + n + k, i * n + n + (k + 1) % n, i * n + (k + 1) % n)]], False)
    # the slits of the closed eyes glow, brows of long stones
    for s in (-1, 1):
        lid = [(s * d, .578 - .011 * math.sin((d - 9) / 25 * pi)) for d in range(10, 35, 3)]
        tube('vein', on_face(lid, .28), [.05] + [.2] * (len(lid) - 2) + [.05], 4, False)
        b = curve(on_face([(s * 6, .7), (s * 15, .742), (s * 26, .776), (s * 38, .772), (s * 46, .74)], .25), 3)
        tube('king_l', b, [.55 + .75 * math.sin(.35 + 2.4 * i / len(b)) for i in range(len(b) - 1)] + [.2], 6, False)
    # moustache: two carved strands to a side, over the beard
    for s in (-1, 1):
        for k in range(2):
            p = curve([(s * .8, -16.8 + k * .4, 10.9 - k * 1.0), (s * (3.2 + k * .2), -16.5, 9.6 - k * 1.3), (s * (5.4 + k * .4), -15.4, 6.6 - k * 1.1), (s * (6.6 + k * .8), -14.4, 2), (s * (6.3 + k * .8), -13.6, -5)])
            tube('king_l' if k == 0 else 'king_d', p, [.55 + .62 * math.sin(min(1, i / 6) * pi / 2) for i in range(len(p) - 1)] + [.5], 7, True)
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
    for path, w in (([(-6, .92), (-13, .85), (-9, .79), (-17, .73)], .5), ([(-24, .53), (-38, .47), (-33, .39), (-47, .31), (-41, .2)], .62), ([(13, .43), (21, .38), (17, .33), (28, .27), (24, .18)], .45), ([(-44, .7), (-55, .64), (-49, .55)], .42)):
        P = on_face(dense(path, 3, int(w * 100), .004), -.12 * w); tube('gap', P, [w * (1 - .8 * i / len(P)) for i in range(len(P))], 4, False)
    roots = [([(7, 63, 6), (10, 52, 4), (14, 44, 1), (17, 36, -9), (12.5, 30, -12.5)], [(44, .97), (52, .8), (50, .64), (62, .45), (55, .24), (64, .02)], 2.6), ([(-6, 63, 8), (-9, 52, 5), (-15, 42, 2), (-16.5, 34, -7), (-15, 28, -9)], [(-56, .98), (-66, .8), (-58, .62), (-71, .42), (-60, .2), (-70, .0)], 2.3),
             ([(1, 63, 9), (3, 52, 8), (3, 42, 2), (-3, 37, -10), (-6, 30, -14.2)], [(-22, .99), (-17, .88), (-25, .79), (-42, .7), (-50, .6)], 1.7), ([(10, 63, 10), (14, 50, 7), (17.4, 38, 2), (17, 28, -3), (17.8, 19, -4.4), (16.6, 10, -4.8), (17.8, 2, -5.6), (17, -6, -6)], [], 1.8)]
    for k, (free, surf, R) in enumerate(roots):
        p = [Vector((x, y, z)) for x, z, y in free] + (on_face(dense(surf, 2, k, .004), R * .45) if surf else []); p = curve(p, 2); m = len(p)
        rad = [R * (1.25 - .85 * i / m) for i in range(m)]; tube('root', p, rad, 7, True)
        q = random.Random(k + 30)  # side roots and a glowing vein winding along
        for j in range(9, m - 2, 4):
            d = Vector((q.choice((-1, 1)) * q.uniform(1.6, 3.2), -.4, -q.uniform(1.6, 3.4))); a = p[j]; tube('root', [a, a + d * .6 + Vector((0, -.3, 0)), a + d * 1.3], [rad[j] * .5, rad[j] * .3, .05], 5, False)
        v = []
        for i in range(1, m):  # it lies on the root's skin, on the side the hall sees
            t = (p[min(i + 1, m - 1)] - p[i - 1]).normalized(); u = Vector((0, -1, 0)) - t * -t.y; u.normalize(); w = t.cross(u); g = .75 * math.sin(i * .5 + k); v.append(p[i] + (u * math.cos(g) + w * math.sin(g)) * rad[i] * .93)
        tube('vein', v, [.3 * (1 - .7 * i / len(v)) + .06 for i in range(len(v))], 4, False)
    for m in ('kingh', 'kingh_l', 'kingh_d'):  # the dark band the water left
        cut(m, (0, 0, 7.8), (.03, 0, -1), 'wet')
    for k in range(10):  # dark wet slabs of the apse behind it, so that the pale stone stands clear of them
        a = math.radians(-8 + 196 * k / 9); x, y = math.cos(a) * 24, 1 + math.sin(a) * 21
        megalith('wet', r.uniform(41, 49), 9.6, 3.4, r, at(x, y, 0, rz=math.degrees(a) + 90 + r.uniform(-5, 5)), r.uniform(-.8, .8))
    for k in range(9):  # stones round it in the water
        a = pi + pi * k / 8 + .1; x, y = math.cos(a) * r.uniform(17, 23), math.sin(a) * r.uniform(14, 18) + 2; rock('king_d', (x, y, -1.4), (r.uniform(1.6, 3.4), r.uniform(1.4, 2.6), r.uniform(1.6, 3.2)), 400 + k, 11)


def altar():
    """stone table with a bronze bowl of violet fire at one end (never before the great head's mouth), a low step, candles on the floor by one end; nothing else on the table (18 wide)"""
    r = random.Random(4)
    for s, L in (((18, 9, 1.4), 0), ((14, 6.8, 1.4), 1.0)):
        for k in (-1, 0, 1):
            stone('stone_d' if L else 'stone', (k * s[0] / 3, 0, L), (s[0] / 3 - .08, s[1], s[2]), r)
    for x in (-3.4, 3.4):
        stone('stone', (x, .3, 3.2), (2.2, 3.8, 3.4), r)
    stone('stone_l', (0, .3, 5.4), (11.5, 5.2, 1.2), r); mark('crown', at(0, -2.5, 3.3, s=.9), 'gap')
    lathe('bronze', [(1.0, 6), (.7, 6.5), (1.9, 7.2), (2.4, 8.2), (2.1, 8.2), (.02, 7.6)], 10, at(3.8, .3, 0), False); flame((3.8, .3, 7.8), .85, seed=2)
    candles((-7.6, -1.8, .7), 7, 7, 1.3, h=1.5); candles((-9.8, -4.2, 0), 4, 3, .9, h=1.2)


def brazier():
    """a bronze bowl of violet fire on three legs, 8.5 high"""
    for k in range(3):
        a = 2 * pi * k / 3 + .5; tube('iron', [(math.cos(a) * 2.1, math.sin(a) * 2.1, -1.5), (math.cos(a) * 1.0, math.sin(a) * 1.0, 3), (math.cos(a) * 1.7, math.sin(a) * 1.7, 6.2)], [.3, .24, .28], 5, False)
    lathe('iron', [(1.15, 2.7), (1.3, 3), (1.15, 3.3)], 9, None, False); lathe('bronze', [(.5, 4.6), (1.7, 5.2), (2.2, 6.4), (1.9, 6.4), (.02, 5.8)], 10, None, False); flame((0, 0, 6), 1.05, seed=9)


def fire3(c, s, seed):
    """a flame of three tones, pale at the foot, dark at the tips: seven leaning tongues, the middle one highest and pale
    almost to its tip (the camera stands lower than the bowl, its rim hides the feet)"""
    q = random.Random(seed)
    for k in range(7):
        t = 2 * pi * k / 6 + q.uniform(-.2, .2); u, v = math.cos(t), math.sin(t); far = 0 if k == 6 else 1; h = s * (3.3 if k == 6 else (1.7, 2.5)[k % 2] * q.uniform(.9, 1.1)); w = q.choice((-1, 1)) * .3 * s
        P = [(c[0] + u * d * far * s - v * w * e, c[1] + v * d * far * s + u * w * e, c[2] + h * g) for d, e, g in ((.7, 0, 0), (1.05, .3, .2), (.95, 1, .48), (.6, .3, .74), (.72, -.8, 1))]
        R = [x * s * (1.25 if k == 6 else 1) for x in (.42, .5, .36, .2, .01)]
        for m, i, j in (('fire_l', 0, 4), ('fire_m', 3, 5)) if k == 6 else (('fire_l', 0, 3), ('fire_m', 2, 4), ('fire_d', 3, 5)):
            tube(m, P[i:j], R[i:j], 5, False, caps=False)


def bowl():
    """a great forged bowl of violet fire on three chains (origin = the floor under it; the bowl from 15 up to 21): dark hammered
    sides in steps, three hoops, nine straps down to a boss"""
    q = random.Random(5); n = 18; prof = [(1.1, 16.3), (2.5, 16.8), (4.1, 17.8), (4.5, 18.5), (5.5, 19.5), (5.9, 20.8), (5.2, 20.8), (.02, 19.4)]; vs = []
    for i, (r, z) in enumerate(prof):
        for j in range(n):
            a = 2 * pi * (j + .5 * (i % 2)) / n; k = 1 + (q.uniform(-.035, .035) if 0 < i < 5 else 0); vs.append((math.cos(a) * r * k, math.sin(a) * r * k, z + (q.uniform(-.12, .12) if 0 < i < 5 else 0)))
    fs = []
    for i in range(len(prof) - 1):
        for j in range(n):
            a, b, c, d = i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j
            fs += [(a, b, d), (b, c, d)] if i % 2 == 0 else [(a, b, c), (a, c, d)]
    add('forged', vs, fs)
    for r, z, h, t in ((2.55, 16.5, .55, .35), (4.45, 17.8, .7, .4), (5.85, 20.1, 1.15, .6)):  # hoops
        lathe('hoop', [(r - .3, z), (r + t, z + .12), (r + t, z + h - .12), (r - .3, z + h)], n, None, False)
    lathe('hoop', [(.02, 14.7), (.55, 15.1), (.6, 15.6), (.4, 15.9), (1.3, 16.2), (1.3, 16.6)], 9, None, False)  # the boss under it
    for k in range(9):
        a = 2 * pi * k / 9; u, v = math.cos(a), math.sin(a)
        tube('hoop', [(u * r, v * r, z) for r, z in ((1.2, 16.25), (2.75, 16.75), (4.45, 17.85), (5.72, 19.4), (6.1, 20.4))], .27, 4, False, caps=False)
    for k in range(3):
        a = 2 * pi * k / 3 + .4; p, e = Vector((math.cos(a) * 6.2, math.sin(a) * 6.2, 21)), Vector((math.cos(a) * 1.4, math.sin(a) * 1.4, 54)); n = 15
        for i in range(n):
            c = p + (e - p) * (i + .5) / n; w = .5; d = (e - p).normalized() * 1.3; u = Vector((-math.sin(a), math.cos(a), 0)) if i % 2 else Vector((math.cos(a), math.sin(a), .1))
            tube('iron', [c - d, c + u * w, c + d, c - u * w, c - d], .13, 3, False, caps=False)
    fire3((0, 0, 20.1), 2.4, 3)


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
    """raven cages standing on the ground beside a low block; one bird sits free on it (14 wide)"""
    r = random.Random(2)
    stone('stone', (6.6, .8, .5), (3.6, 3.4, 3), r); stone('stone_d', (-6.4, 1.4, -.1), (3, 2.6, 1.6), r)
    cage((-3.2, .5, -.05), 2.1, 6.0, 1); cage((2.0, .7, -.05), 2.4, 7.0, 2); cage((4.6, -2.2, -.05), 1.4, 3.8, 4, bird=False); cage((-6.0, -2.0, -.05), 1.7, 4.6, 3)
    raven((6.5, .5, 1.95), 1.25, 30); raven((2.0, .7, 6.9), 1.25, -24)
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
    mark('crown', at(0, -2.55, 15.2, s=1.7), 'sign', .14); mark('eye', at(0, -2.75, 11.6, s=1.7), 'sign', .13)


def boat(lit=True):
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
    urn((0, 0, .4), 1.0 if lit else 1.3, 1, 'clay')
    if lit:
        candles((-3.2, 0, .4), 7, 4, 1.3, h=1.7); candles((3.1, 0, .4), 7, 7, 1.3, h=1.6)
    else:  # nobody lights this one any more: urns under a rotten cover
        urn((-2.4, .2, .4), 1.0, 2, 'clay'); hull('robe', [(x, y, z) for x, z in ((1.6, .8), (4.8, 1.2)) for y in (-1.5, 1.5)] + [(2.2, 0, 2.3), (4.2, .2, 2.1), (3.2, -.5, 2.4)])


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
    urn((-6.2, -3.2, .7), 1.1, 0, 'clay'); urn((5.8, -3.1, .7), .9, 1, 'clay_d'); candles((3.2, -3.3, .7), 5, 2, .9, h=.9, glow='fire_l')


def coffin():
    """secret W22: the queen's empty coffin leaning on a stone under frost, its lid on the floor with the house's crest (a thorn through a ring)"""
    r = random.Random(7); stone('stone_d', (0, 2.4, 1.6), (5, 3, 6), r); q = at(0, 0, .2, rx=-20)
    P = [(-1.1, 0), (-1.7, 5.6), (-1.0, 7.4), (1.0, 7.4), (1.7, 5.6), (1.1, 0)]
    hull('stone', [(x * 1.12, y, z * 1.03 - .1) for x, z in P for y in (.1, 1.4)], q); hull('hole', [(x * .9, y, z * .94 + .2) for x, z in P for y in (-.02, .3)], q); hull('frost', [(x * 1.04, y, z) for x, z in P for y in (-.32, -.06)], q)
    q = at(5.2, -.8, .3, rz=28, rx=-86); hull('stone', [(x * 1.12, y, z - 3.7) for x, z in P for y in (-.3, .25)], q)
    tube('crest', [(math.cos(a) * .85, -.36, math.sin(a) * .85) for a in [2 * pi * i / 10 for i in range(11)]], .11, 4, False, q); tube('crest', [(-.9, -.4, -1.3), (.1, -.4, .1), (.8, -.4, 1.5)], [.2, .14, .02], 4, False, q)


def beast(M):
    """the long skull of an old beast: round brain-case, tapering muzzle, cheek arches, jaw, fangs, two horns (front -Y)"""
    ball('bone', (0, 1.0, 1.75), (1.45, 1.55, 1.2), 10, 6, M, False)
    S = [(1.0, 1.25, 1.05, 1.6), (-.3, 1.12, .95, 1.55), (-1.5, .78, .74, 1.3), (-2.8, .66, .56, 1.08), (-3.8, .6, .5, .95), (-4.3, .34, .26, .85)]; n = 8
    vs = [(math.cos(a) * w, y, z + math.sin(a) * h) for y, w, h, z in S for a in [2 * pi * (i + .5) / n for i in range(n)]]
    add('bone', vs, [(k * n + i, k * n + (i + 1) % n, k * n + n + (i + 1) % n, k * n + n + i) for k in range(len(S) - 1) for i in range(n)] + [tuple(range((len(S) - 1) * n, len(S) * n))], False, M)
    for s in (-1, 1):
        ball('hole', (s * .92, -.35, 1.95), (.42, .5, .4), 7, 4, M, False); ball('hole', (s * .26, -4.12, 1.05), (.17, .3, .17), 5, 3, M, False)
        tube('bone', [(s * .5, -1.2, 2.05), (s * 1.0, -.55, 2.5), (s * 1.42, .3, 2.35)], [.16, .3, .2], 5, False, M)  # brow
        tube('bone', [(s * .8, -1.4, 1.05), (s * 1.6, -.4, 1.0), (s * 1.85, .7, 1.1), (s * 1.3, 1.6, 1.4)], [.2, .27, .24, .2], 5, False, M)  # cheek arch
        tube('bone', [(s * 1.45, 1.5, 1.2), (s * 1.4, 1.0, .1), (s * .95, -1.4, -.05), (s * .4, -3.9, .1)], [.25, .36, .3, .22], 5, False, M)  # jaw
        tube('bone', curve([(s * 1.0, 1.5, 2.5), (s * 2.2, 2.0, 3.2), (s * 3.0, 1.5, 4.2), (s * 3.0, .5, 5.0)], 2), [.48, .46, .42, .34, .26, .16, .03], 6, False, M)
        for k in range(6):
            y = -.9 - k * .56; L = .62 if k in (4, 5) else .4; x = s * (.86 - .055 * k); tube('bone', [(x, y, .95), (x * 1.02, y - .06, .95 - L)], [.16, .02], 4, False, M)
            if k % 2:
                tube('bone', [(s * (.93 - .1 * k), y - .2, .05), (s * (.93 - .1 * k), y - .22, .5)], [.12, .02], 4, False, M)


def ribs():
    """the whole skeleton of an old beast sunk in the ghouls' earth: tail, spine, 8 pairs of ribs, neck, skull (46 x 18, 19 high)"""
    r = random.Random(31); n = 8
    S = lambda t: Vector((-16 + 29 * t, 1.5 - (-16 + 29 * t) ** 2 / 110, 12.5 + 5.0 * math.sin(t * pi) - 2.5 * t))
    L = [Vector((-28, -4.5, -.8)), Vector((-24.5, -4, 2.6)), Vector((-20.5, -2.6, 7.6))] + [S(i / 12) for i in range(13)] + [Vector((15.6, -2.4, 7.6)), Vector((17.6, -4.0, 5.4))]
    m = len(L); L = curve(L, 2); R = [(.32 + .5 * min(1, i / 8)) for i in range(len(L))]; tube('bone', L, R, 6, False)
    for i in range(1, len(L) - 1):  # vertebrae with their spikes, square to the spine
        k = R[i] / .8 * (1 if i % 2 == 0 else .72); d = (L[i + 1] - L[i - 1]).normalized(); q = Matrix.Translation(L[i]) @ Matrix.Rotation(-math.atan2(d.z, math.hypot(d.x, d.y)), 4, 'Y')
        hull('bone', [(x * k, y * k, z * k) for x, y, z in ((-.62, -1.05, -.6), (.62, -1.05, -.6), (-.62, 1.05, -.6), (.62, 1.05, -.6), (-.5, 0, 1), (.5, 0, 1), (-.35, 0, 2.5 if i % 2 == 0 else 1.5))], q)
    q = random.Random(5)
    def rib(path, w, th, tip=.38):
        """a rib as a blade: wide along the beast (w), thinner across (th), worn uneven, a dark split down its outer face"""
        p = curve(path, 3); m = len(p); vs = []; K = [q.uniform(.9, 1.1) for _ in p]
        for i, c in enumerate(p):
            d = (p[min(i + 1, m - 1)] - p[max(i - 1, 0)]).normalized(); u = Vector((1, 0, 0)); u = (u - d * d.x).normalized(); v = d.cross(u); g = K[i] * (1 - (1 - tip) * (i / (m - 1)) ** 2)
            vs += [c + u * math.cos(a) * w * g + v * math.sin(a) * th * g * (1.25 if abs(math.sin(a)) > .9 else 1) for a in (0, .8, 1.57, 2.34, 3.14, 3.94, 4.71, 5.5)]
        add('bone', vs, [(i * 8 + j, i * 8 + (j + 1) % 8, i * 8 + 8 + (j + 1) % 8, i * 8 + 8 + j) for i in range(m - 1) for j in range(8)] + [tuple(range(7, -1, -1)), tuple(range(m * 8 - 8, m * 8))])
        return p
    for i in range(n):
        t = .05 + .82 * i / (n - 1); p = S(t); k = math.sin(.4 + t * 2.3); w = 6.6 * k + 1; B = .54 + .12 * k; f = 1 - .5 * t
        for s in (-1, 1):
            if (i, s) in ((2, -1), (5, -1), (4, 1)):  # snapped: the stump on its vertebra, the rest on the ground below it
                rib([p, p + Vector((.05, s * w * .5, .5)), p + Vector((.2, s * w * .86, -.7)), p + Vector((.4, s * w * 1.0, -2.6))], B, .5, .2)
                rib([(p.x - 3.0, p.y + s * (w + .2), .3), (p.x - .4, p.y + s * (w + 1.8), .9), (p.x + 3.0, p.y + s * (w + .9), .3)], B * .9, .42); continue
            P = [p, p + Vector((-.5, s * w * .7, .6)), p + Vector((-2.0 * f, s * w * 1.15, -3.8 * k)), Vector((p.x - 3.6 * f, p.y + s * w * 1.08, p.z * .36)), Vector((p.x - 2.6 * f, p.y + s * w * .66, -1.4))]
            if (i + (s > 0)) % 3 == 1:  # broken through: a gap of a hand, the lower half slipped
                c = P[2] + (P[3] - P[2]) * .3; rib(P[:3] + [c], B, .52, .8); o = Vector((.55, -s * .5, -.9)); rib([c + o, (c + P[3]) / 2 + o, P[3] + o * .5, P[4]], B * .92, .48, .5)
                tube('hole', [c + Vector((-B * .6, s * .3, .35)), c + Vector((.1, s * .5, -.25)), c + Vector((B * .7, s * .3, .2))], [.1, .2, .06], 4, False)
            else:
                rib(P, B, .54)
            for g, L in ((.18, .5), (.62, .34)):  # splits along the outer face
                a, b = P[2] + (P[3] - P[2]) * g, P[2] + (P[3] - P[2]) * min(1, g + L); o = Vector((q.uniform(-.3, .3), s * .62, .1)); tube('hole', [a + o, (a + b) / 2 + o + Vector((q.uniform(-.25, .25), s * .12, 0)), b + o * .9], [.03, .17, .03], 3, False)
    M = at(19.4, -6.4, .5, rz=35, rx=3, s=2.35); beast(M)
    for p in ([(.5, .2, 2.9), (.25, -.6, 2.62), (.5, -1.2, 2.2), (.2, -2.0, 1.92)], [(-.6, 1.6, 2.86), (-.9, .7, 2.76), (-.55, .1, 2.72)], [(.62, -2.4, 1.5), (.7, -3.1, 1.2)]):  # cracks of the brain-case and the muzzle
        tube('hole', p, [.03] + [.075] * (len(p) - 2) + [.02], 4, False, M)
    for x, y, a, b, c in ((-23, 1, 6, 5, 2.2), (-13, -4.5, 6.4, 4.4, 1.5), (-3, 5, 8, 5, 2.4), (8, -3, 6.5, 4.6, 1.5), (18, 3, 7, 5.5, 3.2), (24, -3, 4, 4, 1.8)):
        rock('earth', (x, y, -.9), (a, b, c), int(60 + x), 13)
    bones((-1, -7.4, 0), 6, 3, 3); fungus((-14, -7.6, .3), 9, 3, 1.9, 1.2); fungus((11.4, -6.2, .4), 7, 8, 1.5, 1.05); fungus((23.4, 2, 2), 6, 5, 1.6, 1.3)


def burrow():
    """where the ghouls dug in: a dry-stone wall 38 wide with a burst hole in the middle, spilled stones, a broken coffin,
    roots down the face of the wall, old coins"""
    r = random.Random(17); inside = lambda x, z, k=1: (x / (6.0 * k)) ** 2 + ((z - 3.9) / (7.0 * k)) ** 2 < 1
    courses(38, 19, lambda t: 1.0, 23, lambda x, z: inside(x, z) or z > 17.8 - abs(x) * .1 + 1.6 * math.sin(x * .7))
    for x, z, rz in ((-6.6, 8.4, 28), (6.7, 8.0, -34), (-7, 2, 6), (7.1, 1.6, -5), (0, 11.4, 3)):  # stones leaning into the breach
        stone('stone_l' if rz == 3 else 'stone', (x, .5, z), (5.4 if rz == 3 else 2.6, 3, 2.2), r, rot=(0, rz, 0))
    lathe('earth', [(6.4, 1.4), (5.6, 2.6), (4.6, 5), (3.8, 9)], 13, at(0, 0, 3.9, rx=-90, s=(1, 1.12, 1)), False, .07, 3); cyl('hole', (0, 9.1, 3.9), 4.6, .5, 10, rot=(90, 0, 0))
    for k in range(17):
        a = r.uniform(-1, 1); x = a * 9; y = -r.uniform(1.2, 6) + abs(a) * 2; s = r.uniform(.8, 1.9); stone('earth', (x, y, s * .1), (s * 1.7, s * 1.1, s), r, rot=(r.uniform(-30, 30), r.uniform(-25, 25), r.uniform(0, 180)))
    rock('earth', (0, -.6, -1), (7.4, 4.4, 1.9), 71, 15)
    q = at(10.4, -3.0, .8, rz=34, rx=12)  # a wooden coffin, broken open
    for s in (-1, 1):
        box('wood', (s * 1.25, 0, .6), (.24, 6.6, 1.5), q)
    box('wood', (0, 0, -.1), (2.6, 6.8, .24), q); box('wood', (0, 3.3, .6), (2.5, .24, 1.5), q); box('wood', (.9, -.9, 1.6), (2.5, 5.6, .24), q, (0, 24, 16))
    for x, w, L, R in ((-15.5, 1.6, 16, .6), (-12.6, -1.5, 11, .42), (-9.4, .9, 14, .5), (9.2, -.8, 12, .46), (12.4, 1.8, 15.5, .62), (15.6, -1.4, 9.5, .4)):  # they come out over the wall and lie on its face
        p = curve([(x + .4, 5, 19.5), (x, 1.2, 18.8), (x - .1, .25, 16.6), (x + w * .8, .45, 17 - L * .4), (x + w * .1, .4, 17 - L * .72), (x + w, .5, 17 - L)], 2); m = len(p)
        tube('root', p, [R * (1.15 - 1.0 * i / m) for i in range(m)], 5, False)
        for j, g in ((4, 1), (6, -1)):
            a = p[j]; tube('root', [a, a + Vector((g * 1.0, .05, -1.3)), a + Vector((g * 1.3, .1, -3.2))], [R * .5, R * .34, .04], 4, False)
    bones((3.4, -5.2, 0), 6, 9, 2.2); skull((-8.2, -3.4, .1), 1.05, 15); skull((-10.6, -2.2, .1), 1.25, 24)
    for k in range(6):
        cyl('coin', (4.6 + math.cos(k * 1.3) * 1.2, -6 + math.sin(k * 1.3) * .8, .1), .34, .08, 7, rot=(k * 9 - 20, 8, 0))
    bend(56)


def hoard():
    """the ghouls' bed: a heap of earth, bones and coffin boards with a hollow in the middle, skulls on its rim, pale fungi (22 x 10, 7 high)"""
    r = random.Random(63)
    for x, y, z, a, b, c in ((-7.5, 1, .2, 4.6, 4.2, 3.0), (7.6, .8, 0, 4.8, 4.2, 3.4), (0, 3.6, .6, 8, 4, 4.4), (-3.6, 4, 2, 4, 3.6, 4.6), (0, -.6, -1, 6.4, 4, 1.6)):
        rock('earth', (x, y, z), (a, b, c), int(90 + x * 2), 15)
    for x, y, z, rx, ry, rz, L in ((-9, 1.6, 3.2, 24, -26, 12, 8.5), (-5.4, 3, 5, 14, -14, -8, 9), (8.6, 2, 3.4, 20, 30, 0, 9), (4.4, 3.2, 5, 12, 18, 6, 8), (.2, 3.4, 5.4, 16, 4, 0, 7)):
        box('wood', (x, y, z), (1.7, .28, L), None, (-rx, ry, rz))
    for k in range(26):  # bones pushed into the heap
        a = r.uniform(-1, 1); x = a * 10; y = -1.5 + r.uniform(-1, 1) * 2 + abs(a) * .8; z = .4 + max(0, abs(a) - .3) * 3.6 * r.uniform(.4, 1.1); L = r.uniform(1.1, 2.2); t = r.uniform(0, 6.3); u = r.uniform(-.5, .7)
        d = Vector((math.cos(t) * L, math.sin(t) * L * .6, u * L)); c = Vector((x, y, z)); tube('bone', [c - d, c - d * .7, c + d * .7, c + d], [.34, .19, .19, .34], 5, False)
    for x, y, z, s, rz in ((-8.4, -2.4, 2.4, 1.6, 24), (-6.0, -2.8, 1.0, 1.35, -12), (7.6, -2.6, 2.6, 1.6, -22), (9.6, -1.6, 1.4, 1.4, 12), (4.8, -3, .5, 1.3, 30), (-2.6, .2, 4.5, 1.5, -8), (2.4, .4, 4.3, 1.35, 16)):
        skull((x, y, z), s, rz)
    fungus((-10.6, -1.6, .8), 8, 4, 1.8, 1.4); fungus((10.4, -3, .2), 7, 9, 1.6, 1.2); fungus((0, 1.2, 4.7), 6, 2, 1.2, 1.1)
    bend(50)


def rootwall():
    """great roots of the dead forest that broke in through the vault and run down the wall into the floor (20 wide, 27 high)"""
    r = random.Random(83)
    for k, (x, R, w) in enumerate(((-7.5, 1.1, 2.4), (-4.2, 1.7, -2.2), (-.6, 1.2, 2.6), (2.4, 2.0, 1.6), (6.4, 1.2, -2.4), (8.6, .8, 1.4))):
        p = curve([(x * .5, 6, 29), (x * .62, 2.6, 25), (x * .8, .6, 19), (x + w, .2, 12.5), (x + w * .1, -.4, 6.5), (x * 1.2 + w * .5, -1.8, 1.8), (x * 1.5 + w, -4.6 - (k % 2) * .8, -1.4)], 2); m = len(p)
        tube('root' if k % 2 else 'root_l', p, [R * (1.05 - .42 * i / m) for i in range(m)], 6, False)
        for j in range(3, m - 2, 3):
            a = p[j]; g = r.choice((-1, 1)); q = R * .4; tube('root', [a, a + Vector((g * 1.7, -.2, -1.6)), a + Vector((g * 2.3, .3, -4.2))], [q, q * .7, .04], 5, False)


def roots():
    """a clump of roots out of the vault (origin = the ceiling, its bole 9 up in the rock): one thick bole, seven long roots grown
    together at it, four more that crawl off along the ceiling and go back into it (18 wide, 21 long)"""
    r = random.Random(19)
    lathe('root', [(5.4, 9), (4.4, 4), (3.2, 1.2), (2.2, -1), (1.1, -3.4), (.02, -5)], 9, at(0, 0, 0, s=(1.15, .9, 1)), False, .12, 7)
    for k, L in enumerate((21, 13.5, 17.5, 10.5, 19, 12, 15.5)):  # down the bole's side, out a little, then straight down
        a = 2 * pi * k / 7 + r.uniform(-.2, .2); c, d = math.cos(a) * 1.15, math.sin(a) * .9; R = .5 + .045 * L; w = r.uniform(-1.3, 1.3); o = 3.6 + r.uniform(0, 1.9)
        p = curve([(c * 2.9, d * 2.9, 2.5), (c * 2.5, d * 2.5, -1.4), (c * 2.9, d * 2.9, -L * .3), (c * o + w * .4, d * o, -L * .52), (c * o - w * .6, d * o + w * .5, -L * .77), (c * (o + .4) + w * .5, d * o, -L)], 2); m = len(p)
        tube('root', p, [max(.05, R * (1.3 - 1.27 * (i / (m - 1)) ** .8)) for i in range(m)], 5, False)
        if k % 2 == 0:  # a branch from its middle
            q = p[5]; g = -1 if k % 4 else 1; tube('root', [q, q + Vector((g * 1.1, .4, -1.8)), q + Vector((g * 1.5, .2, -4.6)), q + Vector((g * 1.1, .5, -7.2))], [R * .55, R * .42, R * .26, .03], 4, False)
    for a, D in ((.5, 9), (2.3, 8), (3.7, 9.5), (5.3, 8)):
        c, d = math.cos(a), math.sin(a); tube('root', curve([(c * 1.6, d * 1.6, 1.5), (c * 3.6, d * 3.6, .3), (c * 6 + d, d * 6 - c, .5), (c * D, d * D, 2.6), (c * (D + 2), d * (D + 2), 6)], 1), [1.25, 1.1, .85, .6, .4], 5, False)


def charms():
    """bone charms on five cords, 8 wide: teeth, small bones, two great claws; they hang from a loop of root: two boles, thick at the top,
    come straight down out of the ceiling (the origin, 14 up in the rock) and meet"""
    r = random.Random(23)
    p = curve([(-6.6, .5, 14), (-6.1, .3, 5), (-5.3, .2, .2), (-3.2, .1, -1.7), (.2, -.2, -2.2), (3.6, .1, -1.6), (5.6, -.1, .6), (6.3, .1, 5), (6.9, .3, 14)], 1); m = len(p) - 1
    tube('rope', p, [.72 + 1.0 * abs(2 * i / m - 1) ** 1.6 for i in range(m + 1)], 6, False)
    for x, w in ((-6, -1), (6.2, 1)):  # fingers of the boles spread along the ceiling
        for u, v in ((w * 3.4, .8), (w * .6, 3), (w * .9, -3)):
            tube('rope', [(x, .2, 1.1), (x + u * .5, .2 + v * .5, 2.3), (x + u, .2 + v, 4.2)], [.6, .5, .3], 4, False, caps=False)
    for x, w in ((-4.4, -1), (2.2, 1)):
        tube('rope', [(x, 0, -1.4), (x + w * 1.4, -.6, -2.6), (x + w * 2.0, -.4, -4.6)], [.36, .24, .03], 4, False)
    for k, (x, y, L) in enumerate(((-3.6, .4, 9), (-1.6, -.8, 13), (.6, .7, 7.6), (2.4, -.5, 11), (4.2, .5, 8.4))):
        tube('bone', [(x, y * .4, -1.4), (x + .1, y, -L * .5), (x, y, -L)], .17, 4, False); ball('rope', (x, y * .2, -1.9), (.36, .95, .85), 5, 3, smooth=False)
        for i in range(int((L - 2.4) / 2.0)):
            z = -L + i * 2.0; kind = (i + k) % 3
            if i == 0 and k in (1, 3):
                tube('bone', curve([(x, y, z + .5), (x + .2, y, z - .6), (x + .16, y, z - 1.9), (x - .2, y, z - 3.3)], 2), [.3, .52, .58, .5, .36, .2, .02], 6, False)  # a great claw
            elif kind == 0:
                g = (-1) ** (i + k); tube('bone', [(x, y, z + .55), (x + g * .42, y - .1, z + .1), (x + g * .5, y - .1, z - 1.0)], [.16, .3, .02], 5, False)  # one tooth, to the left or to the right: never a pair, an arrow or a bar across the cord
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
            am = (a0 + a1) / 2; x, y = math.cos(am) * R0, math.sin(am) * R0; h -= .34 * max(0, min(1, (-y - 4) / 7)) * (abs(x) < 11)  # the cave floor sinks a little towards the crypt
            hull(m[k % 2], [(math.cos(a) * R, math.sin(a) * R, z) for a in (a0, a1) for R in (R0 + o, R1 + o) for z in (-.8, h)])
    cyl('stone', (0, 0, -.8), 4.9, 1.0, 14); mark('crown', at(.1, 0, .2, rz=-90, rx=-90, s=2.3), 'sign', .07)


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


def rib_arch(h, R, K=1 / math.cos(pi / 8), end=1.5, shaft=False):
    """one corbelled rib of a vault (Logic/CaveTerrain `corbel`: middle h, apothem R): stones under every step of the drawn
    ceiling along a corner of the octagon (K = 1: straight across a hall), from the wall up to the middle (front = the middle);
    shaft: a half-pillar of stacked stones carries the foot from the floor (no rib ends in the air)"""
    r = random.Random(47); d = 0; k = 0
    H = lambda d: h * .55 + math.floor(h * .45 * min(1, d / R) / 4 + .5) * 4
    z = H(.2) - 3.2
    for i, f in enumerate((5.2, 4.6, 4.1, 3.7) if shaft else (5.2, 4.0, 2.8, 1.7)):  # the corbel under its foot: four steps, 4 deep in the wall
        stone('stone_l' if i % 2 else 'stone', (0, (4 - f * K) / 2, z - i * 2.1 - 1.05), (5.6 - i * .55, 4 + f * K, 2.05), r)
    if shaft:
        top = z - 8.35; n = 8; q = random.Random(61)
        for i in range(n):
            g = (i + .5) / n; w = 4.1 + .7 * (i % 2) + (1.3 if i == 0 else 0); f = 3.5 + .3 * (i % 2) + (.8 if i == 0 else 0); a, b = -1.5 + (top + 1.5) * i / n, -1.5 + (top + 1.5) * (i + 1) / n
            stone('stone', (0, (3 - f) / 2, (a + b) / 2), (w, 3 + f, b - a - .1), q)
    while d < R - end:
        L = r.uniform(3.4, 4.6); w = 5.6 - d * .03; z = H(d + .2); up = H(d + L + .4) - z
        stone('stone' if k % 3 else 'stone_d', (0, -(d + L / 2) * K, z - .9 + r.uniform(-.2, .2)), (w + r.uniform(-.5, .5), L * K - .12, 5), r)
        if up > 1:  # the riser of the step
            stone('stone', (0, -(d + L + .6) * K, z + up / 2 - .6), (w + .8, 3.2, up + 3.6), r, cut=.06)
        d += L; k += 1


# ------------------------------------------------------------------------------------ R09: the other side of the rooms
def ladder(a, b, w=1.1, m='wood', n=6):
    """two poles and rungs that stay between them"""
    a, b = Vector(a), Vector(b); u = (b - a).cross(Vector((0, 1, 0))); u = u.normalized() if u.length > .1 else Vector((1, 0, 0)); u = Vector((1, 0, 0)) if abs(u.x) > .7 else u
    for e in (-1, 1):
        tube(m, [a + u * w * e, b + u * w * e], .2, 4, False)
    for k in range(n):
        c = a.lerp(b, (k + .6) / n); tube(m, [c - u * w, c + u * w], .14, 4, False, caps=False)


def pot(c, s, M=None, full=True):
    """a clay pot of the cult's paint: it glows by itself"""
    q = at(*c, s=s); q = M @ q if M else q
    lathe('wood', [(.62, 0), (.95, .5), (1.0, 1.1), (.82, 1.5), (.95, 1.75), (.74, 1.75), (.7, 1.45)], 6, q, False)
    if full:
        cyl('sign', (0, 0, 1.36), .74, .1, 6, M=q)


def sign_slab():
    """where the cult paints its signs: a raw slab stood up by the way in, 18 wide and 28 high; the eye is done, half of the crown is
    still chalk; the painters' trestle with a ladder and pots of glowing paint, chips and wedges round its foot"""
    r = random.Random(77); tilt = lambda z: -2.4 + z * .055
    O = [(-8.8, -3), (-9.4, 6), (-9.0, 15), (-8.2, 22.5), (-5.2, 26.6), (-1.0, 28.4), (3.6, 27.2), (7.4, 23.4), (8.9, 16), (9.3, 7), (8.6, -3)]
    hull('stone', [(x * .93, tilt(z), z * .985) for x, z in O] + [(x, tilt(z) + 1.0, z) for x, z in O] + [(x * .9, tilt(z) + 4.6, z * .97) for x, z in O])
    M = at(0, tilt(12.2) - .1, 12.2, rx=-3.1, s=3.0); n = 10  # the eye, its paint still running
    for g in (-1, 1):
        tube('sign', [M @ Vector((-1.75 + 3.5 * i / n, 0, g * .98 * math.sin(pi * i / n))) for i in range(n + 1)], .34, 4, False)
    ball('sign', (0, 0, 0), (.42, .12, .7), 7, 3, M, False)
    C_ = [(-1.55, -.8), (-1.75, .75), (-.85, .05), (0, 1.25), (.85, .05), (1.75, .75), (1.55, -.8)]; M = at(0, tilt(20.4) - .1, 20.4, rx=-3.1, s=3.0)
    P = [M @ Vector((x, 0, z)) for x, z in C_]
    tube('sign', P[:4] + [P[3].lerp(P[4], .35)], .33, 4, False); tube('sign', [P[0], P[0].lerp(P[6], .42)], .33, 4, False)
    tube('chalk', [P[3].lerp(P[4], .35)] + P[4:] + [P[0].lerp(P[6], .42)], .2, 4, False, caps=False)
    for x, z, L in ((-3.6, 9.7, 2.6), (-1.0, 9.3, 1.5), (2.7, 9.9, 3.3), (-4.6, 17.6, 2.2), (-2.4, 17.7, 1.3)):
        tube('sign', [(x, tilt(z) - .06, z), (x + .05, tilt(z - L * .6) - .06, z - L * .6), (x, tilt(z - L) - .1, z - L)], [.16, .1, .19], 4, False)
    for k in range(9):  # chips of the slab, wedges under it
        a = r.uniform(3.3, 6.1); d = r.uniform(5, 9.6); s = r.uniform(.5, 1.25); rock('stone', (math.cos(a) * d * 1.15, math.sin(a) * d * .7 - 1.4, .05), (s * 1.2, s, s * .6), 300 + k, 8)
    for x in (-7.4, 7.6):
        rock('stone', (x, -2.6, .3), (2.6, 1.9, 1.7), int(x) + 330, 10)


def trestle():
    """the painters' deck before `sign_slab` (same origin): splayed legs, nothing over the deck, a ladder, pots of glowing paint"""
    r = random.Random(78)
    # the deck
    D = 7.4
    for k in range(4):
        box('wood_l', (r.uniform(-.3, .3), -7.6 + k * 1.16, D), (15.4 + (k % 2) * .7, 1.08, .42), rot=(0, 0, r.uniform(-1, 1)))
    for x in (-6.2, 0, 6.2):
        box('wood', (x, -5.9, D - .5), (.7, 4.7, .6))
        for y, e in ((-7.7, -1.1), (-4.3, .6)):
            tube('wood', [(x + (.5 if x < 0 else -.5), y, D - .4), (x + (-.4 if x < 0 else .4), y + e * .8, -1)], .36, 4, False)
    ladder((9.8, -9.6, -.6), (7.0, -7.2, 9.0), 1.05)
    pot((-5.6, -6.5, D + .2), 1.25); pot((-3.3, -5.4, D + .2), .95); pot((4.6, -6.4, D + .2), 1.1)
    tube('wood', [(-1.7, -7.0, D + .35), (1.6, -6.2, D + .5)], .13, 4, False); ball('sign', (1.9, -6.13, D + .5), (.5, .26, .26), 5, 3)
    for x, z in ((-5.9, 5.6), (4.8, 5.9)):  # paint over the edge of the deck
        tube('sign', [(x, -8.2, D + .22), (x, -8.24, D - .3), (x + .05, -8.22, z)], [.24, .16, .12], 4, False)
    pot((-10.8, -4.4, -.1), 1.9); pot((-8.7, -6.8, -.1), 1.3, None, False)


def sledge():
    """the next slab on its way to the painters: it lies on a sledge over round logs, ropes on it, levers and wedges, a lantern (24 long)"""
    r = random.Random(79); q = at(0, 0, 3.0, ry=9, rz=0)
    hull('stone', [(x, y * w, z) for x, w, h in ((-11.8, 1.3, 2.4), (-9.2, 3.1, 3.5), (-2, 3.9, 4.5), (5.4, 4.1, 4.1), (9.6, 3.4, 3.5), (10.9, 2.3, 2.8)) for y, z in ((-.9, .1), (.9, .1), (-1, h * .5), (1, h * .45), (-.62, h), (.7, h * .94))], q)
    for y in (-2.7, 2.7):
        tube('wood_l', [q @ Vector(v) for v in ((-12.6, y, .7), (-11, y, -.35), (10.8, y, -.35))], .55, 5, False)
    for x, h in ((-8.6, .95), (-3.4, 1.05), (2.2, 1.0), (7.6, 1.15)):
        tube('wood', [(x, -5.2 + r.uniform(-.4, .4), h - .1), (x + r.uniform(-.4, .4), 5.0, h - .1)], 1.0, 7, False)
    for x, k, h in ((-5.4, .87, 4.2), (4.6, 1, 4.35)):  # ropes round the slab
        P = [(x, -4.1 * k, -.2), (x + .1, -4.2 * k, 2.0), (x, -2.6 * k, h), (x - .1, 2.9 * k, h - .2), (x, 4.2 * k, 1.8), (x, 4.0 * k, -.2)]; tube('rope', [q @ Vector(v) for v in P], .24, 5, False)
    tube('rope', [(-12.4, -2.7, 4.2), (-14.6, -3.4, .9), (-17.4, -2.6, .25), (-18.6, -4.4, .22), (-16.4, -5.6, .25), (-14.8, -4.6, .3)], .24, 5, False)
    tube('wood', [(9.0, -8.4, 5.6), (7.6, -3.6, 1.6), (7.2, -2.2, .7)], [.26, .34, .3], 5, False); rock('stone', (7.8, -4.8, .2), (1.4, 1.1, 1.2), 341, 9)
    rock('stone', (-12.4, 3.6, .2), (2.2, 1.8, 1.6), 343, 10); rock('stone', (12.2, 1.6, .1), (1.9, 2.2, 1.8), 344, 10)
    L = q @ at(-1.0, -1.0, 4.35); cyl('warm', (0, 0, .35), .6, 1.4, 6, .52, L); cyl('wood', (0, 0, 0), .9, .35, 6, .75, L); cyl('wood', (0, 0, 1.75), .9, .65, 6, .14, L)
    for k in range(3):
        a = 2 * pi * k / 3 + .4; box('wood', (math.cos(a) * .7, math.sin(a) * .7, 1.05), (.14, .14, 1.4), L)
    tube('wood', [L @ Vector((math.cos(a) * .6, 0, 2.35 + math.sin(a) * .6)) for a in [pi * i / 5 for i in range(6)]], .08, 4, False)
    M = q @ at(2.4, -.8, 4.3, rz=24); tube('wood_l', [M @ Vector(v) for v in ((-1.4, 0, .2), (1.4, 0, .2))], .2, 5, False); box('wood', (1.4, 0, .4), (.8, 1.5, .8), M)  # a mallet


def crag(m, rings, seed, n=9, jit=.05, sq=3.2):
    """a great worn stone from its level outlines [(z, x, y, half width, half depth, tilt)]: rounded squares, uneven; `tilt` lifts its +x side"""
    r = random.Random(seed); pts = []
    for k, (z, x, y, w, d, t) in enumerate(rings):
        for j in range(n):
            a = 2 * pi * (j + .5 * (k % 2)) / n; c, s = math.cos(a), math.sin(a); q = (abs(c) ** sq + abs(s) ** sq) ** (-1 / sq) * r.uniform(1 - jit * 2, 1)
            pts.append((x + c * q * w, y + s * q * d, z + t * c + r.uniform(-1, 1) * jit * 3))
    hull(m, pts); return pts


def exitgate():
    """The way out (R10), in the exit portal's frame: the barrow's own old entrance, a dolmen grown into the rock. Two pairs of great stones
    (clear 22.6 x 18.9: the portal, 16 wide, 18 high, from y -12.7 to 8.3, stands in it), one capstone over them, sods on it, roots down the
    stones, the cult's crown and eye on the face of the left one. Nothing hangs in the opening."""
    # the left stone: its face (y = F(z)) is dressed flat for the sign
    F = lambda z: -8.6 + z * .06
    r = random.Random(101)
    L = [(-20.9, -3), (-20.6, 5), (-20.2, 12), (-19.2, 17.2), (-17.4, 19.6), (-13.0, 19.8), (-11.9, 16.5), (-11.35, 9), (-11.3, 3), (-11.5, -3)]
    hull('stone', [(-15.9 + (x + 15.9) * .86, F(z), .4 + z * .96) for x, z in L] + [(x, F(z) + 1.5 + r.uniform(-.2, .3), z) for x, z in L] + [(-15.9 + (x + 15.9) * .95, 1.4, z) for x, z in L[::2]])
    # the right one leans out, cracked: its fallen half lies at its foot
    crag('stone', [(-3, 16.2, -3.4, 4.7, 4.9, 0), (4, 16.1, -3.5, 4.7, 5.0, 0), (10.5, 16.3, -3.3, 4.7, 4.7, .3), (16, 16.4, -3.1, 4.3, 4.3, .4), (20, 16.6, -3, 3.3, 3.4, .5)], 7, 9)
    # the pair behind them, into the rock
    for s in (-1, 1):
        crag('stone', [(-3, s * 15.8, 6.6, 4.2, 5, 0), (11, s * 15.9, 6.8, 4.3, 5, 0), (20, s * 15.8, 7, 3.6, 4.4, 0)], 20 + s, 6)
    # the capstone: thicker at its left, a worn lip over the way
    crag('stone', [(19.0, -.4, .4, 18.8, 8.2, .1), (20.6, -.6, 0, 22.2, 10.4, .2), (23.4, -.9, 0, 22.6, 10.6, -.5), (25.8, -1.8, .8, 19.6, 9.0, -1.0), (27.0, -3.4, 1.6, 13.5, 6.4, -.7)], 33, 13, .045, 3.6)
    # packed between the gate and the rock: lower stones, half in it, and boulders
    crag('stone', [(-3, -23.8, 5.2, 4.6, 5.0, 0), (8, -23.6, 5.6, 4.4, 4.8, .3), (13.6, -23.2, 6.4, 3.2, 3.6, .8)], 51, 7)
    crag('stone', [(-3, 24.2, 4.8, 4.6, 5.0, 0), (6, 24.2, 5.2, 4.6, 4.9, -.3), (11, 23.6, 6.0, 3.4, 3.8, -.8)], 52, 7)
    for i, (x, y, z, a, b, c) in enumerate(((29.0, 4.6, 1.2, 3.4, 4.2, 3.6), (-28.6, 5.0, .8, 3.0, 4.0, 2.8), (20.6, -6.8, .9, 3.3, 2.4, 2.3), (13.6, -9.6, .1, 1.2, 1.0, .7))):
        rock('stone', (x, y, z), (a, b, c), 60 + i, 11 if i < 3 else 8)
    # the sods: a thick mat over the capstone back into the rock, its worn edge lies on the front of the stone in tongues of uneven length
    tree = BVHTree.FromPolygons([Vector(v) for v in G['stone'][0]], [f for f, _ in G['stone'][1]])
    q = random.Random(80); vs = []
    lip = ((-22.0, 23.6), (-19.6, 21.4), (-15.4, 24.2), (-11.6, 25.0), (-8.2, 22.7), (-4.2, 24.6), (.8, 25.6), (5.0, 23.8), (9.4, 24.9), (13.4, 22.8), (17.4, 21.2), (21.4, 22.4))
    for k, (x, z) in enumerate(lip):
        hit = tree.ray_cast(Vector((max(-21.2, min(20.2, x)), -40, z)), Vector((0, 1, 0)))[0]; y = hit.y if hit else -4
        vs += [(x, y + .4, z), (x, y - .8, z + .8), (x * .99, min(y, -6) - q.uniform(1.0, 1.7), 26.4 - abs(x) * .06 + q.uniform(-.4, .6)), (x * .94, -5 + q.uniform(-1, 1), 29.3 - abs(x) * .1 + q.uniform(-.5, .6)), (x * .92, 11, 31.2 - abs(x) * .1)]
    n = 5; add('turf', vs, [(a, a + n, a + n + 1, a + 1) for k in range(len(lip) - 1) for a in range(k * n, k * n + n - 1)] + [tuple(range(n)), tuple(len(vs) - 1 - e for e in range(n))])
    for x, y, z, w, d, h in ((-19.6, -6.4, -.1, 4.4, 3.4, 1.5), (27.6, .6, -.1, 3.6, 3.0, 1.3)):
        hull('turf', [(x + math.cos(a) * w * k * q.uniform(.85, 1.08), y + math.sin(a) * d * k * q.uniform(.85, 1.08), z + h * v) for k, v in ((1, -.4), (.6, .75)) for a in [2 * pi * j / 7 for j in range(7)]])
    # roots out of the sods, pressed to the stones and forking; none over the opening
    for R, W in ((.95, ((19.2, 25.0), (18.0, 21.2), (18.7, 16.6), (16.9, 12.0), (17.5, 7.0), (15.6, 2.6), (15.0, -.6))), (.6, ((17.4, 13.4), (14.9, 10.4), (14.3, 6.2), (13.0, 2.0), (12.9, -.6))),
                 (.5, ((17.2, 8.6), (19.0, 5.2), (19.3, 1.4), (20.6, -.6))), (.62, ((-19.4, 23.6), (-18.7, 18.6), (-20.4, 14.6), (-19.8, 10.4), (-21.3, 5.2), (-20.4, .4)))):
        P = []
        for x, z in W:
            hit = tree.ray_cast(Vector((x, -40, max(z, .2))), Vector((0, 1, 0)))[0]; P.append((x, (hit.y if hit else -2) - R * .1, z))
        P = curve(P, 1); m = len(P) - 1; tube('turf', P, [R * (1.1 - .72 * i / m) for i in range(m + 1)], 5 if R > .9 else 4, False, caps=False)
    # the sign, as on the banners: strokes with a ridge, open at the stone
    def stroke(P, w=.4, close=False):
        P = [Vector((x, z)) for x, z in P]; n = len(P); vs = []
        for i, p in enumerate(P):
            a = P[(i - 1) % n] if close or i else p; b = P[(i + 1) % n] if close or i < n - 1 else p; u, v = (p - a), (b - p); u = u.normalized() if u.length else v.normalized(); v = v.normalized() if v.length else u
            t = (u + v).normalized(); k = w / max(.45, t.dot(u)); q = Vector((-t.y, t.x)) * k
            for d, o in ((q, -.02), (Vector((0, 0)), -.3), (-q, -.02)):
                e = p + d; vs.append((e.x, F(e.y / .96 - .4) + o, e.y))
        add('sign', vs, [(i * 3 + j, i * 3 + j + 1, (i + 1) % n * 3 + j + 1, (i + 1) % n * 3 + j) for i in range(n if close else n - 1) for j in (0, 1)])
    X, Z = -15.9, 8.4; n = 7
    stroke([(X - 3.4 + 6.8 * i / n, Z + 2.0 * math.sin(pi * i / n)) for i in range(n)] + [(X + 3.4 - 6.8 * i / n, Z - 2.0 * math.sin(pi * i / n)) for i in range(n)], .36, True)
    vs = [(X + a, F((Z + b) / .96 - .4) + o, Z + b) for a, b, o in ((0, 1.25, -.02), (-.72, 0, -.02), (0, -1.25, -.02), (.72, 0, -.02), (0, 0, -.35))]
    add('sign', vs, [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)])
    Z = 14.4; stroke([(X + a * 1.72, Z + b * 1.72) for a, b in ((-1.45, -.95), (-1.7, .75), (-.8, -.05), (0, 1.2), (.8, -.05), (1.7, .75), (1.45, -.95))], .36, True)


def finger(p, L, A, R, side=0, stump=False, seed=0):
    """a stone finger from p: three joints, A = how far each leans out to the hall (deg from upright); R its radius"""
    q = random.Random(seed); c = Vector(p); P, W = [c - Vector((0, 0, 1.6))], [R * 1.02]
    for i, (a, k) in enumerate(zip(A, (.42, .32, .26))):
        if stump and i == 2:
            break
        d = Vector((math.sin(math.radians(side)), -math.sin(math.radians(a)), math.cos(math.radians(a)))).normalized() * L * k
        P += [c + d * .12, c + d * .5, c + d * .9]; W += [R * (1.1 - .1 * i), R * (.96 - .1 * i), R * (1.04 - .1 * i)]; c = c + d
    if not stump:
        P.append(c + d * .06); W.append(R * .42)
    tube('kingh', P, W, 8, False)
    for i in (3, 6) if not stump else (3,):  # the dark crease of a joint, inside the bend
        a, b = P[i], P[i + 1]; m = (a + b) / 2; t = (b - a).normalized(); n = Vector((1, 0, 0)).cross(t); n = n if n.y < 0 else -n; w = W[i] * 1.02
        tube('kingh_d', [m + Vector((math.sin(g) * w, 0, 0)) + n * math.cos(g) * w for g in (-.9, -.45, 0, .45, .9)], .13, 4, False)
    return P, W


def hand():
    """the forgotten king is longer than his hall: across from his head the cult has dug his hand out of the far wall. A great open
    hand of the head's pale stone, its fingers bent, one of them broken off and laid on logs; the burst dry-stone wall round it, a digging
    trestle with a ladder and a lantern (46 wide, 32 high)"""
    r = random.Random(88)
    edge = lambda z: 11.8 + 2.0 * math.sin(z * .55) - z * .06
    courses(43, 21, lambda t: 3.2, 89, lambda x, z: abs(x + .6) < edge(z) or z > 21.5 - 2.4 * abs(math.sin(x * .31)) - (3 if abs(x) < 15 else 0), hs=(2.1, 3.0), ls=(3.4, 6.2), depth=3.2)
    O = [(-14, -2), (-13.6, 9), (-14.6, 17), (-11, 25), (-4, 30.5), (4, 31.5), (11, 27), (14.2, 18), (13.4, 8), (14, -2)]
    hull('gap', [(x, 5.0, z) for x, z in O] + [(x * .96, 6.4, z) for x, z in O])
    T = at(0, 0, 0, ry=5); o = {k: len(v[0]) for k, v in G.items()}
    # the palm: rings from the wrist up, a hollow in front
    n = 14; S = [(-3, .4, 5.6, 3.7, 2.4), (3.4, .2, 5.1, 3.4, 2.2), (6.6, 0, 5.6, 3.5, 2.1), (10, -.3, 7.0, 3.4, 1.9), (14, -.1, 7.9, 3.1, 1.7), (18, .1, 8.0, 2.7, 1.5), (20, .1, 7.2, 1.9, 1.5)]; vs = []
    for z, x, a, b, y in S:
        for j in range(n):
            t = 2 * pi * j / n; c, s = math.cos(t), math.sin(t); k = (abs(c) ** 2.6 + abs(s) ** 2.6) ** (-1 / 2.6); py = y + s * k * b
            if s < -.75 and 8 < z < 17:
                py += 1.0
            vs.append((x + c * k * a, py, z))
    add('kingh', vs, [(i * n + j, i * n + (j + 1) % n, i * n + n + (j + 1) % n, i * n + n + j) for i in range(len(S) - 1) for j in range(n)] + [tuple(range((len(S) - 1) * n, len(S) * n))])
    ball('kingh', (-4.3, -.1, 9.6), (3.3, 2.0, 4.8), 8, 5, None, False, rz=0); ball('kingh', (4.9, .1, 9.4), (2.6, 1.7, 5.0), 8, 5, None, False)
    for x in (-5.8, -1.9, 2.1, 5.9):  # the pads under the fingers
        ball('kingh', (x, -.6, 17.6), (2.05, 1.3, 1.7), 7, 4, None, False)
    F = [finger((-5.9, 1.2, 19), 11.5, (14, 38, 66), 1.85, -7, seed=1), finger((-1.9, 1.2, 19.6), 13.4, (5, 24, 48), 1.95, -1, seed=2), finger((2.1, 1.2, 19.4), 12.4, (12, 30, 0), 1.9, 4, True, 3), finger((6.0, 1.3, 18.4), 10.4, (16, 40, 70), 1.65, 9, seed=4)]
    rock('kingh_d', F[2][0][-1], (1.7, 1.7, .7), 5, 9)  # the break
    tube('kingh', [(-5.4, .4, 7.4), (-8.6, -1.0, 11.2), (-11.2, -1.9, 14.0), (-12.4, -2.5, 16.2), (-13.0, -3.1, 19.2), (-12.6, -3.7, 21.6)], [2.6, 2.4, 2.15, 1.75, 1.85, .8], 8, False)
    for p in ([(-6.6, -1.7, 15.0), (-2.6, -1.0, 13.6), (1.8, -.9, 13.9), (4.6, -1.0, 14.8)], [(-6.0, -2.0, 13.2), (-1.4, -1.0, 11.8), (1.2, -1.2, 8.6), (1.6, -1.5, 5.6)]):  # the lines of the hand
        tube('kingh_d', p, [.04, .26, .24, .04], 4, False)
    R_ = at(-2.0, .2, 23.4, rx=14, ry=1); lathe('kingh_d', [(1.95, -.75), (2.4, -.7), (2.4, .7), (1.95, .75)], 10, R_, False)  # his ring
    hull('kingh_d', [(math.cos(a) * w, y, math.sin(a) * w * .92) for a in [pi * (i + .5) / 4 for i in range(8)] for y, w in ((-1.9, 1.75), (-2.6, 1.45))], R_); mark('crown', R_ @ at(0, -2.64, -.1, s=.66), 'vein', .17)
    # the violet of his veins, up the wrist as in the head
    for p, w in (([(3.4, -1.4, -.4), (2.8, -1.7, 3.0), (3.9, -1.8, 5.6), (3.0, -1.8, 8.6), (4.6, -1.5, 11.8), (4.0, -1.0, 15.0), (5.8, -1.5, 18.4)], .27), ([(-3.4, -1.3, -.4), (-2.6, -1.6, 3.2), (-4.2, -2.1, 7.6), (-6.4, -2.0, 10.4), (-9.4, -3.2, 13.2)], .24)):
        tube('vein', p, [w] * (len(p) - 1) + [.04], 4, False)
    for p in ([(-7.0, -1.9, 9.0), (-5.6, -2.05, 9.9), (-4.8, -2.2, 8.6), (-3.4, -2.0, 8.9)], [(6.6, -1.2, 11.4), (5.4, -1.75, 10.6), (5.0, -1.7, 9.0)], [(-2.6, -1.6, 5.0), (-1.2, -1.75, 4.2), (.4, -1.75, 4.8), (1.4, -1.7, 3.8)]):  # cracks
        tube('kingh_d', p, [.03] + [.2] * (len(p) - 2) + [.03], 4, False)
    for k, v in G.items():
        if k in ('kingh', 'kingh_d', 'vein'):
            for i in range(o.get(k, 0), len(v[0])):
                v[0][i] = T @ v[0][i]
    # the broken finger on two logs, a rope round it
    P = [Vector(p) for p in ((-20.4, .2, 2.7), (-18.4, -.5, 2.8), (-15.2, -1.5, 2.9), (-12.6, -2.2, 2.6))]; tube('kingh', P, [1.75, 1.6, 1.75, .7], 8, False); rock('kingh_d', (-20.5, .25, 2.7), (.6, 1.5, 1.5), 6, 9)
    # rubble at the wrist
    for x, y, a, b, c in ((-8.6, -.6, 3.6, 2.4, 3.2), (-4.6, -2.0, 2.8, 1.6, 1.7), (7.4, -.4, 3.8, 2.4, 3.8), (3.4, -2.2, 2.6, 1.4, 1.5), (-12.0, 1.6, 3, 2.2, 3.4), (11.4, 1.8, 3, 2, 4.2)):
        rock('stone', (x, y, .1), (a, b, c), int(x * 7) + 400, 10)
    for k in range(6):
        x = r.uniform(-11, 9); s = r.uniform(.7, 1.3); stone('stone', (x, -r.uniform(2.2, 3.4), .2), (s * 1.8, s * 1.2, s), r, rot=(r.uniform(-20, 20), r.uniform(-20, 20), r.uniform(0, 180)))


def digging():
    """the diggers' deck beside `hand` (same origin): legs, a ladder, a lantern, a basket of rubble; the candles at the wrist"""
    r = random.Random(90)
    # the diggers' trestle at his little finger
    D = 13.2
    for k in range(5):
        box('wood', (16.6 + r.uniform(-.25, .25), -3.0 + k * 1.22, D), (9.4 + (k % 2) * .5, 1.12, .44), rot=(0, 0, r.uniform(-1, 1)))
    for x, e in ((12.8, 1), (20.4, -1)):
        box('wood', (x, -.6, D - .55), (.8, 5.6, .7))
        for y in (-2.6, 1.6):
            tube('wood', [(x + e * .3, y, D - .4), (x - e * .5, y - .3, -1)], .44, 5, False)
        tube('wood', [(x + e * .1, -2.7, D - 1), (x - e * .3, 1.4, 2.2)], .26, 4, False)
    ladder((15.0, -3.4, -.4), (17.4, -3.0, 15.4), 1.15, n=9)
    L = at(19.0, -1.6, D + .2, s=1.25); cyl('warm', (0, 0, .35), .55, 1.35, 6, .5, L); cyl('wood', (0, 0, 0), .8, .35, 6, .7, L); cyl('wood', (0, 0, 1.7), .8, .6, 6, .12, L)
    for k in range(3):
        a = 2 * pi * k / 3 + .4; box('wood', (math.cos(a) * .64, math.sin(a) * .64, 1), (.13, .13, 1.4), L)
    lathe('wood', [(1.0, 0), (1.35, 1.5), (1.15, 1.5), (.9, .4)], 8, at(13.6, -1.8, D + .2), False); rock('wood', (13.6, -1.8, D + 1.5), (1.0, 1.0, .7), 9, 8)  # a basket of rubble
    # the logs under the broken finger
    for x, y in ((-19, -.3), (-15.4, -1.4)):
        tube('wood', [(x - .7, y - 2.6, .55), (x + .7, y + 2.6, .55)], .75, 6, False)
    candles((-14.2, -3.0, 0), 6, 12, 1.2, h=1.2); candles((10.4, -3.0, .1), 5, 15, 1.0, h=1.0)


MERGE.update({
    'wall': {'gap': 'stone_d'}, 'niches': {'bone': 'stone_l', 'hole': 'gap', 'clay_d': 'clay', 'stone_d': 'stone'}, 'menhirs': {'wax': 'stone', 'fire_l': 'sign', 'stone_l': 'stone'}, 'menhirs_02': {'stone_l': 'stone'},
    'rib_02': {'stone_d': 'stone', 'stone_l': 'stone'}, 'rib_03': {'stone_d': 'stone', 'stone_l': 'stone'}, 'rib_04': {'stone_d': 'stone', 'stone_l': 'stone'}, 'rib_06': {'stone_d': 'stone', 'stone_l': 'stone'},
    'drape': {'iron': 'cloth_l'}, 'hoard': {'hole': 'earth'}, 'rootwall': {'root_l': 'root'}, 'boat_02': {'stone_l': 'wood_l', 'clay': 'wood_l'}, **{f'king_0{k}': {'king': 'kingr', 'king_d': 'kingr_d', 'king_l': 'kingr_l', 'king_f': 'kingr_l'} for k in (1, 3, 4)},
    'king_02': {'king': 'kingr_l', 'king_d': 'kingr_d', 'king_l': 'kingr_f', 'king_f': 'kingr_f'},
    'king_05': {'king': 'kingr', 'king_d': 'kingr_d', 'king_l': 'kingr_l', 'king_f': 'kingr_f', 'warm_l': 'warm'},
    'head': {'king': 'kingh', 'king_d': 'kingh_d', 'king_l': 'kingh_l'},
    'ribs': {'bone': 'bone_o', 'hole': 'bone_k'},
    'altar': {'paper': 'wax', 'robe': 'cloth', 'warm_l': 'warm', 'gap': 'stone_d', 'stone_l': 'stone'}, 'brazier': {},
    'scribe': {'warm_l': 'warm', 'clay': 'cloth_l', 'robe': 'cloth', 'bone': 'paper', 'wax': 'paper', 'hole': 'cloth'},
    'cages': {'stone_l': 'stone', 'stone_d': 'stone', 'iron': 'cage'}, 'boat': {'warm_l': 'warm', 'clay': 'wood_l'}, 'tomb': {'king_l': 'kingr', 'king': 'kingr', 'clay_d': 'clay', 'stone_l': 'kingr', 'wax': 'kingr', 'hole': 'stone_d'},
    'coffin': {'stone_d': 'stone'}, 'burrow': {'wood': 'root', 'stone_d': 'stone', 'stone_l': 'stone', 'bone': 'bone_o'}, 'urns': {'clay_d': 'clay', 'stone_l': 'stone', 'bone': 'stone'}, 'reeds': {}, 'offering': {'warm_l': 'warm', 'stone_l': 'stone'},
    'lantern': {'shroud': 'wood_l', 'wood': 'wood_l'}, 'charms': {'bronze': 'bone'}, 'pier': {'stone_l': 'stone'}, 'gate': {'stone_l': 'stone'},
    'sign_slab': {'chalk': 'kingr_f'}, 'sledge': {'rope': 'wood_l'}, 'hand': {'gap': 'stone_d', 'stone_l': 'stone'}, 'trestle': {'wood_l': 'wood'}, 'digging': {'warm_l': 'warm', 'wax': 'wood_l'},
})
MODELS = {'wall': wall, 'niches': niches, 'pier': pier, 'rib_02': lambda: rib_arch(51.7, 67.5), 'rib_03': lambda: rib_arch(42.3, 62.1, 1, 0), 'rib_04': lambda: rib_arch(61.1, 59.4, shaft=True), 'rib_06': lambda: rib_arch(49.35, 60.75, shaft=True), 'gate': gate, 'menhirs': menhirs, 'menhirs_02': lambda: menhirs(True), 'king_01': king, 'king_02': lambda: king('bowl'),
          'king_03': lambda: king('throne'), 'king_04': lambda: king('shield', True), 'king_05': lambda: king('throne', dais=True), 'boat_02': lambda: boat(False), 'hoard': hoard, 'rootwall': rootwall, 'head': head, 'altar': altar, 'brazier': brazier, 'bowl': bowl, 'scribe': scribe, 'cages': cages, 'drape': drape, 'boat': boat, 'tomb': tomb, 'coffin': coffin,
          'ribs': ribs, 'burrow': burrow, 'roots': roots, 'charms': charms, 'floor': floor, 'urns': urns, 'lantern': lantern, 'reeds': reeds, 'offering': offering, 'sign_slab': sign_slab, 'sledge': sledge, 'hand': hand, 'trestle': trestle, 'digging': digging, 'exitgate': exitgate}


def lin(h):
    v = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return [c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4 for c in v]


# packed solids: what no eye can reach between their parts is left out (R09, as in ../leze/build.py)
NO_CULL = {'head', 'king_04'}; AIR = {'charms', 'roots', 'bowl', 'drape'}  # AIR: seen from below


def turn_out():
    """the closed bodies that came inside out the right way round, as cave_models.py does it: once a body is open it cannot tell"""
    for m, (v, f) in G.items():
        if m in ('hole',):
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
    low = -1e9 if NOW[0] in AIR else -1.5  # what lies deeper is in the ground
    lid = [] if NOW[0] in AIR else [tuple(range(len(V), len(V) + 4))]  # the ground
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
    pre = f'cave_barrow_{name}' if name[-1].isdigit() else f'cave_barrow_{name}_01'
    bpy.ops.wm.read_factory_settings(use_empty=True); G.clear(); NOW[0] = name; MODELS[name](); total = 0
    if name not in NO_CULL:
        turn_out(); cull()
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
