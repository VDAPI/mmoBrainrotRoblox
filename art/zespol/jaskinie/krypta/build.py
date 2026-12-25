"""Crypt of the Forgotten (duskwood_cave), team models v02: python3 build.py [name,name]
1 unit = 1 stud, Z up, front = -Y (to the room), origin = floor in the middle of the foot. One mesh per colour:
cave_crypt_<name>_<part>__<Roblox material>. The sign of the forgotten house: a crown of three tines over a lozenge."""
import math, os, random, sys
import bpy, bmesh
from mathutils import Vector, Matrix
HERE = os.path.dirname(os.path.abspath(__file__))
pi = math.pi
# colour: hex, Roblox material, glow (Neon), alpha
C = {
    'stone': ('#5F6C74', 'Slate'), 'pale': ('#93A1A4', 'Limestone'), 'dark': ('#39444B', 'Slate'), 'void': ('#0E1519', 'SmoothPlastic'),
    'bone': ('#B9B4A0', 'Limestone'), 'iron': ('#23292E', 'Metal'), 'bronze': ('#8A6236', 'Metal'),
    'cloth': ('#1F4A50', 'Fabric'), 'wood': ('#3A3230', 'Wood'), 'wax': ('#CDBD98', 'SmoothPlastic'),
    'flame': ('#FFA845', 'Neon', 1.15), 'soul': ('#3FD8C8', 'Neon', 1.3), 'wisp': ('#A8FFF0', 'Neon', 1.6),
    'ghost': ('#7FE8DC', 'Neon', 1.0),
    'skullbone': ('#968E78', 'Limestone'), 'underbone': ('#5F5849', 'Limestone'), 'pit': ('#15171A', 'Slate'), 'gilt': ('#8A5E2C', 'Metal'), 'gilt_d': ('#543517', 'Metal'),
    'oldwood': ('#251F1C', 'Wood'), 'dyed': ('#27403F', 'Fabric'), 'leather': ('#4B3227', 'Fabric'),
    'rim': ('#4C5960', 'Slate'), 'day': ('#9FCBD4', 'Neon', .85), 'veil': ('#46D6C6', 'Neon', .9, .2), 'beam': ('#A9DDE6', 'Neon', .5, .02),
}
G = {}


# close colours share one mesh (at most 8 to a model): model -> {colour: the colour it is drawn with}
MERGE = {
    'archive': {'wax': 'pale', 'bone': 'pale', 'iron': 'dark', 'void': 'dark', 'wood': 'oldwood'},
    'library': {'pale': 'bone', 'dark': 'oldwood', 'stone': 'oldwood', 'wood': 'oldwood', 'void': 'oldwood'}, 'crownskull': {'iron': 'dark', 'stone': 'dark'}, 'column': {'dark': 'stone'}, 'gateway': {'void': 'dark'}, 'gallery': {'void': 'dark'},
    'loculi': {'void': 'dark', 'bone': 'pale'}, 'ossarch': {'void': 'dark', 'pale': 'bone'}, 'skullwall': {'void': 'dark', 'pale': 'bone'},
    'bier': {'void': 'stone', 'dark': 'stone', 'pale': 'bone'}, 'armory': {'void': 'dark', 'iron': 'bronze'},
    'mourner': {'iron': 'dark'}, 'banner': {'iron': 'cloth'}, 'candles': {'dark': 'stone'}, 'arcade': {'pale': 'stone'}, 'bay': {'void': 'dark'}, 'kingbay': {'void': 'dark'},
}
# the same part in other colours: model -> {part: a colour of its own}. After the second screenshots: bone and wax near a lamp burn out to white
TINT = {
    'archive': {'oldwood': ('#4A3729', 'Wood'), 'leather': ('#5E3A28', 'Fabric'), 'dyed': ('#2F5450', 'Fabric'), 'dark': ('#1C2226', 'Slate'), 'pale': ('#8F8A78', 'Limestone'), 'flame': ('#FF8A2C', 'Neon', 1.15)},
    'chandelier': {'bone': ('#7D725C', 'Limestone'), 'underbone': ('#544B3C', 'Limestone'), 'wax': ('#9C7443', 'Sand'), 'flame': ('#FF8A2C', 'Neon', 1.15)},
    'brazier': {'flame': ('#FF8A2C', 'Neon', 1.15)}, 'soulshrine': {'wax': ('#9C7443', 'Sand'), 'flame': ('#FF8A2C', 'Neon', 1.15)},
    'pavement': {'pale': ('#77848A', 'Limestone'), 'stone': ('#66737A', 'Slate'), 'dark': ('#525F66', 'Slate')},
}
NOW = ['']
SH = [None]  # an extra move of everything drawn (rows of the same thing in one model)


def add(m, vs, fs, smooth=False, M=None):
    m = MERGE.get(NOW[0], {}).get(m, m)
    V, F = G.setdefault(m, ([], []))
    if SH[0]:
        M = SH[0] @ M if M else SH[0]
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




def BVH(pts):
    """the hull of mirrored points, to lay things on its face"""
    from mathutils.bvhtree import BVHTree
    b = bmesh.new()
    for x, y, z in pts:
        for k in (-1, 1):
            b.verts.new((k * x, y, z))
    bmesh.ops.convex_hull(b, input=b.verts); return BVHTree.FromBMesh(b)


def both(m, V, F, smooth=False, M=None):
    """a sheet seen from both sides (its back has its own corners)"""
    add(m, V, F, smooth, M); add(m, V, [tuple(reversed(f)) for f in F], smooth, M)


def rock(m, c, s, seed, n=12, M=None):
    r = random.Random(seed); pts = []
    for i in range(n):
        z = 1 - 2 * (i + .5) / n; a = i * 2.4 + r.uniform(-.4, .4); q = math.sqrt(1 - z * z); k = r.uniform(.8, 1.12)
        pts.append((c[0] + q * math.cos(a) * s[0] * k, c[1] + q * math.sin(a) * s[1] * k, c[2] + z * s[2] * k))
    hull(m, pts, M)


def slab(m, c, s, M=None, b=.25, rot=(0, 0, 0)):
    """a block with its upper edges cut; c = the middle of its foot"""
    x, y, z = s[0] / 2, s[1] / 2, s[2]; q = at(*c, rz=rot[2], rx=rot[0], ry=rot[1]); q = M @ q if M else q
    P = [(i * x, j * y, h) for h in (0, z - b) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))] + [(i * (x - b), j * (y - b), z) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    F = [(3, 2, 1, 0), (8, 9, 10, 11)] + [(k * 4 + i, k * 4 + (i + 1) % 4, k * 4 + 4 + (i + 1) % 4, k * 4 + 4 + i) for k in (0, 1) for i in range(4)]
    add(m, P, F, False, q)


def plate(m, pts, y0, y1, M=None):
    """a flat outline (x, z), counter-clockwise from the front, extruded from y0 (front) to y1"""
    n = len(pts); V = [(x, y0, z) for x, z in pts] + [(x, y1, z) for x, z in pts]
    add(m, V, [tuple(range(n)), tuple(reversed(range(n, 2 * n)))] + [((i + 1) % n, i, n + i, n + (i + 1) % n) for i in range(n)], False, M)


def arch(m, r0, r1, z, y0, y1, n=9, x=0, M=None, k=1.0, key=None, core=0):
    """a half ring of wedge stones with thin joints; k = height over half width; key = the key stone's colour; core: a whole ring stands
    this far behind the stones' faces, so that nobody sees through the joints, and the back is laid like the front"""
    if core:
        for i in range(n):
            a, b = pi * i / n, pi * (i + 1) / n
            plate(m, [(x + math.cos(t) * q, z + math.sin(t) * q * k) for t, q in ((a, r0 + core), (a, r1 - core), (b, r1 - core), (b, r0 + core))], y0 + core, y1 - core, M)
    for i in range(n):
        a, b = pi * i / n, pi * (i + 1) / n; g = .006 if core else .012; a += g; b -= g; mid = i == n // 2
        R, r, f = r1 + (.8 if mid else 0), r0, y0 - (.35 if mid else .12 * (i % 2))
        plate(key if mid and key else m, [(x + math.cos(t) * q, z + math.sin(t) * q * k) for t, q in ((a, r), (a, R), (b, R), (b, r))], f, y1 + ((.35 if mid else .12 * (i % 2)) if core else 0), M)


def recess(x, z0, w, h, y, M=None, m='void', n=6):
    """the dark inside of an arched niche: a flat panel (its frame stands before it)"""
    r = w / 2
    plate(m, [(x - r, z0), (x + r, z0)] + [(x + r * math.cos(pi * i / n), z0 + h - r + r * math.sin(pi * i / n)) for i in range(n + 1)], y, y + .3, M)


def loft(m, rings, n=12, M=None, smooth=True, caps=True, fold=0, ph=0):
    """(z, cx, cy, rx, ry[, depth of the folds]) rings"""
    V = []
    for q in rings:
        z, cx, cy, rx, ry = q[:5]; f = q[5] if len(q) > 5 else 0
        for j in range(n):
            a = 2 * pi * j / n; k = 1 + (f if j % 2 else -f)
            V.append((cx + math.cos(a) * rx * k, cy + math.sin(a) * ry * k, z))
    F = [(i * n + j, i * n + (j + 1) % n, i * n + n + (j + 1) % n, i * n + n + j) for i in range(len(rings) - 1) for j in range(n)]
    if caps:
        F += [tuple(reversed(range(n))), tuple(range((len(rings) - 1) * n, len(rings) * n))]
    add(m, V, F, smooth, M)


def crown(m, c, r, h, n=7, M=None, ry=None, w=.3, gone=()):
    """a ring with tines; closed blocks, no thin sheets"""
    ry = ry or r; q = at(*c); q = M @ q if M else q
    P = lambda a, z, k: (math.cos(a) * r * k, math.sin(a) * ry * k, z)
    k = 1 - w / r; N = n * 2
    V = [P(2 * pi * j / N, z, e) for z, e in ((0, 1), (h * .42, 1.05), (h * .42, k * 1.05), (0, k)) for j in range(N)]
    add(m, V, [(i * N + j, i * N + (j + 1) % N, (i + 1) % 4 * N + (j + 1) % N, (i + 1) % 4 * N + j) for i in range(4) for j in range(N)], False, q)
    for j in range(n):
        a = 2 * pi * j / n - pi / 2; d = pi / n * .62; H = h * (1 if j % 2 == 0 else .78)
        if j in gone:  # broken off: a jagged stump
            hull(m, [P(a - d, h * .4, 1.05), P(a + d, h * .4, 1.05), P(a - d, h * .4, k), P(a + d, h * .4, k), P(a - d * .8, h * .62, 1.05), P(a + d * .5, h * .47, 1.0), P(a - d * .6, h * .55, k)], q); continue
        hull(m, [P(a - d, h * .4, 1.05), P(a + d, h * .4, 1.05), P(a - d, h * .4, k), P(a + d, h * .4, k), P(a, H, 1.16), P(a, H, 1.06)], q)


def sign(m, c, s, y0, y1, M=None):
    """the house: a crown of three tines over a long lozenge (drawn in x, z round c)"""
    f = lambda pts: [(c[0] + x * s, c[1] + z * s) for x, z in pts]
    plate(m, f([(-.95, .15), (.95, .15), (1.25, 1.45), (.5, .8), (0, 1.75), (-.5, .8), (-1.25, 1.45)]), y0, y1, M)
    plate(m, f([(0, -1.75), (.62, -.85), (0, -.1), (-.62, -.85)]), y0, y1, M)


def skull(c, s=1, rz=0, M=None, eye='void', m='bone', lite=False):
    """~36 triangles, looks to -Y; lite: set in a wall, without its back"""
    q = at(*c, rz=rz, s=s); q = M @ q if M else q
    hull(m, [(-.62, .1, 1.05), (.62, .1, 1.05), (-.4, -.45, 1.42), (.4, -.45, 1.42), (0, .45, 1.5), (-.58, -.5, .8), (.58, -.5, .8), (-.36, -.62, .42), (.36, -.62, .42), (0, .5, .6), (0, 0, 1.62)] if not lite else
         [(-.62, .1, 1.0), (.62, .1, 1.0), (-.4, -.45, 1.45), (.4, -.45, 1.45), (-.58, -.5, .8), (.58, -.5, .8), (-.34, -.62, .42), (.34, -.62, .42)], q)
    hull(m, [(-.3, -.6, .5), (.3, -.6, .5), (-.24, -.56, 0), (.24, -.56, 0), (-.25, .1, .4), (.25, .1, .4)][:6 if not lite else 5], q)
    add(eye, [(-.1, -.66, .5), (.1, -.66, .5), (0, -.64, .7)], [(0, 1, 2)], False, q)
    for k in (-1, 1):
        add(eye, [(k * .13, -.68, .8), (k * .38, -.65, .76), (k * .42, -.63, .98), (k * .17, -.63, 1.04)], [(0, 1, 2, 3) if k > 0 else (3, 2, 1, 0)], False, q)


def candle(c, h, r=.28, M=None):
    cyl('wax', c, r, h, 6, r * .85, M)
    q = at(c[0], c[1], c[2] + h); q = M @ q if M else q
    hull('flame', [(.2, 0, .3), (-.1, .17, .3), (-.1, -.17, .3), (0, 0, .02), (.03, 0, 1)], q)


def candles(c, n, r, seed, hs=(.6, 2.2), M=None, k=1):
    q = random.Random(seed)
    for i in range(n):
        a = i * 2.4; d = r * math.sqrt((i + .3) / n); candle((c[0] + math.cos(a) * d, c[1] + math.sin(a) * d, c[2]), q.uniform(*hs) * (1.15 - .6 * d / max(r, .1)), .3 * k, M)


# ------------------------------------------------------------------------------------------------- architecture
def shaft(x, y, z, r, h, m='stone', M=None, n=8, thin=4):
    """a pier of four bundled shafts with a moulded foot and a wide capital"""
    q = at(x, y, z); q = M @ q if M else q; b = r * 1.75
    slab('dark', (0, 0, -1), (b * 2.1, b * 2.1, 1 + r * .9), q, .3); lathe('pale', [(b * .95, r * .85), (b, r * 1.15), (r * 1.2, r * 1.6)], n, q, False)
    cyl(m, (0, 0, r * 1.2), r * 1.08, h - r * 3.4, n, r, q)
    for i in range(thin):
        a = -3 * pi / 4 + pi / 2 * i; cyl(m, (math.cos(a) * r * .92, math.sin(a) * r * .92, r * 1.2), r * .42, h - r * 3.6, 5, None, q)
    lathe('pale', [(r * 1.15, h - r * 2.6), (r * 1.4, h - r * 2.35), (r * 1.15, h - r * 2.1), (r * 1.3, h - r * 1.7), (r * 2.0, h - r * .7)] if n > 6 else [(r * 1.1, h - r * 2.3), (r * 1.3, h - r * 1.7), (r * 2.0, h - r * .7)], n, q, False)
    slab('dark', (0, 0, h - r * .72), (r * 4.2, r * 4.2, r * .72), q, .1)


def column():
    """a pier of the hall, 34 high (scaled to the vault), a band with the sign and an iron ring"""
    shaft(0, 0, 0, 2.3, 34); lathe('dark', [(2.6, 14.4), (3.7, 14.6), (3.7, 16.4), (2.6, 16.6)], 8, None, False)
    for k in range(4):
        M = at(rz=90 * k); hull('pale', [(-.9, -3.5, 14.9), (.9, -3.5, 14.9), (0, -3.5, 16.6), (-.9, -3.95, 14.9), (.9, -3.95, 14.9), (0, -3.95, 16.6)], M)


def arcade():
    """a low arch between two piers of the hall (31 apart), over the guards: spring 27, top 37.4"""
    arch('stone', 11.5, 13.3, 27.4, -1.7, 1.7, 7, k=.58)
    for k in (-1, 1):
        P = [(k * 13.3 * math.cos(t), 27.4 + .58 * 13.3 * math.sin(t)) for t in (.0, .35, .7, 1.05, pi / 2)] + [(0, 37), (k * 13.6, 37)]
        plate('stone', P if k > 0 else P[::-1], -1.2, 1.2); hull('stone', [(k * x, y, z) for x, z in ((11.3, 27.6), (14, 27.6), (13.4, 24.6), (14, 24.4)) for y in (-1.8, 1.8)])
    box('pale', (0, 0, 37), (28.4, 3.6, .9))


def bay():
    """a tall bay for a bare wall, 22 wide, 38 high: two wall piers, a deep niche with an old king of the house, 19 high, one hand on his shield"""
    slab('dark', (0, .4, -1), (23, 7.4, 2.6), b=.3); box('dark', (0, 3.2, 17), (20, 1.4, 34)); recess(0, 3, 12, 27, 2.3, n=8)
    for k in (-1, 1):
        shaft(k * 9, -.6, 1.4, 1.5, 32.6, n=6, thin=2); box('stone', (k * 6.7, .6, 12.6), (1.7, 4, 23)); slab('pale', (k * 6.6, .2, 23.4), (2.4, 4.8, .9), b=.1)
    arch('stone', 5.8, 7.6, 24.2, -1.8, 2.5, 7)
    for k in (-1, 1):
        P = [(k * 7.4 * math.cos(t), 24.2 + 7.4 * math.sin(t)) for t in (0, .5, 1.05, pi / 2)] + [(0, 34), (k * 8.4, 34)]; plate('stone', P if k > 0 else P[::-1], -.9, 2.4)
    slab('dark', (0, -.6, 34), (23, 6.4, 1.3)); slab('pale', (0, -.8, 35.2), (24, 7.2, 1)); hull('stone', [(x, y, z) for x, z in ((-7, 36), (7, 36), (-3, 38.4), (3, 38.4)) for y in (-2.6, 2)])
    slab('stone', (0, -.6, 1), (9, 5.4, 4.4), b=.35); slab('pale', (0, -.6, 5.2), (9.6, 6, .8), b=.2); M = at(0, -.2, 5.9, s=1.16); oldking(M)


def oldking(M):
    """a king of the house on his feet, 16.4 high, one hand on his shield"""
    loft('stone', [(0, 0, 0, 3.0, 2.2, .1), (4, 0, 0, 2.5, 1.8, .09), (8, 0, .1, 2.1, 1.5, .05), (10.6, 0, .1, 2.7, 1.6, .02), (12.4, 0, .1, 2.6, 1.4), (13.2, 0, .1, 1.1, 1)], 14, M, smooth=False)
    shield(M @ at(-3.3, -1.7, -.2, rx=-6, rz=-16, s=.72)); hull('pale', [(a, b, c) for a, b, c in ((-2.9, .9, 12.4), (2.9, .9, 12.4), (-2.4, -1.3, 12), (2.4, -1.3, 12), (0, -1.9, 11), (-1.3, .4, 13.4), (1.3, .4, 13.4))], M)
    tube('stone', [(-2.5, 0, 12), (-3.5, -.4, 10.6), (-3.3, -1.9, 9.6)], [1.0, .95, .6], 7, M=M); tube('stone', [(2.5, 0, 12), (3.3, -.3, 9.8), (1.5, -2.1, 8.7)], [1.0, .95, .6], 7, M=M); H = M @ at(0, 0, 13, rx=12)
    loft('stone', [(-.2, 0, 0, .95, .95), (1, 0, -.1, 1.15, 1.2), (2.1, 0, 0, 1.1, 1.15), (2.9, 0, .1, .7, .8)], 8, H); hull('pale', [(-.85, -1.0, 1.0), (.85, -1.0, 1.0), (0, -1.0, -2.0), (0, -1.6, .2), (0, -.4, .4)], H)
    hull('pale', [(-.25, -1.2, 1.9), (.25, -1.2, 1.9), (0, -1.65, 1.1), (0, -1, 1)], H); [hull('void', [(k * .25, -1.2, 1.75), (k * .85, -1.0, 1.7), (k * .5, -1.24, 1.5), (k * .5, -1.2, 1.95), (k * .5, -.8, 1.7)], H) for k in (-1, 1)]
    crown('pale', (0, 0, 2.2), 1.3, 1.9, 7, H, 1.35, .28)


def kingbay():
    """the first king of the house: the great shrine of the Family Crypt, 38 wide, 46 high; paired shafts on both sides, a deep arched
    niche, the king 28 high on his plinth, candles at his feet; its flanks run 13 studs back into the rock"""
    slab('dark', (0, 1, -1), (38, 18, 2.4), b=.35); slab('stone', (0, 1.4, 1.2), (34.4, 14.6, 1.4), b=.3); box('dark', (0, 9, 20), (33, 8, 40)); recess(0, 3, 21, 35.6, 4.7, n=10)
    for k in (-1, 1):
        for x, y in ((12.7, -3.4), (16.4, -2.2)):
            shaft(k * x, y, 2.4, 1.6, 34.4, n=8 if x < 14 else 6, thin=2)
        for i in range(6):  # the pier behind the shafts and the jamb, in courses of two tones
            slab('stone' if i % 2 else 'dark', (k * (14.2 + .2 * (i % 2)), 2.6, 2.4 + i * 5.75), (7.2 + .4 * (i % 2), 6, 5.7), b=.16)
    arch('stone', 10.6, 13.2, 25.8, -2, 5, 11, key='pale', core=.09); arch('dark', 9.3, 10.6, 25.8, 1, 5, 9)
    for k in (-1, 1):
        P = [(k * 13 * math.cos(t), 25.8 + 13 * math.sin(t)) for t in (.45, .75, 1.05, 1.3, pi / 2)] + [(0, 39.4), (k * 17.4, 39.4), (k * 17.4, 31.4)]; plate('stone', P if k > 0 else P[::-1], -.7, 6)
        sign('pale', (k * 14.4, 36.2), 1.15, -1.2, -.5)
    slab('dark', (0, 3, 37), (37.4, 15.6, 1.5)); slab('pale', (0, 3, 38.5), (39.4, 17.4, 1.2), b=.35); slab('dark', (0, 3, 39.7), (35.6, 14, 1.2))
    plate('stone', [(-15, 40.9), (15, 40.9), (9.4, 44.4), (0, 46.4), (-9.4, 44.4)], -3, 6); sign('pale', (0, 42.9), 1.5, -3.7, -2.9)
    slab('dark', (0, -.4, 2.5), (15.4, 8.8, 1.3), b=.3); slab('stone', (0, -.2, 3.7), (12.8, 7.6, 3.6), b=.4); slab('pale', (0, -.2, 7.3), (13.8, 8.4, .9), b=.25); sign('pale', (0, 5.4), .9, -4.3, -3.9)
    oldking(at(0, 0, 8.1, s=1.72))
    for x, y, z, n, r in ((-6.4, -6.2, 1.3, 7, 1.9), (6.6, -6.1, 1.3, 5, 1.5), (-9.6, -4.3, 2.5, 3, .8)):
        candles((x, y, z), n, r, int(x * 3 + 60), (1.6, 4.2), k=1.5)


def rib():
    """a transverse rib of a barrel vault, half span 45, crown 40 (the game's vault: h x (.52 + .48 sqrt(1 - t2))), with its wall piers"""
    n = 12; Z = lambda t: 40 * (.52 + .48 * math.sqrt(max(0, 1 - t * t)))
    P = [-.955 + 1.91 * i / n for i in range(n + 1)]
    for m, w, d0, d1 in (('stone', 1.5, -1.5, 2.2), ('pale', .8, 2.1, 3.0)):
        V = [(t * 45, y, Z(t) - d) for t in P for y, d in ((-w, d0), (w, d0), (w, d1), (-w, d1))]
        add(m, V, [(i * 4 + k, i * 4 + (k + 1) % 4, i * 4 + 4 + (k + 1) % 4, i * 4 + 4 + k) for i in range(n) for k in range(4)] + [(0, 1, 2, 3), (n * 4 + 3, n * 4 + 2, n * 4 + 1, n * 4)], False)
    for k in (-1, 1):
        x = k * 43.6; h = Z(.955) - 1
        slab('stone', (x, 0, -1), (4.6, 5.4, 4.2)); box('stone', (x, 0, h / 2), (2.8, 3.4, h)); slab('pale', (x, 0, h - 2.4), (4.4, 4.8, 1.2)); box('pale', (x, 0, 3.6), (3.4, 4.2, .8))
    hull('pale', [(-2, -2, 38), (2, -2, 38), (-2, 2, 38), (2, 2, 38), (0, 0, 35.2), (-1.4, 0, 36), (1.4, 0, 36)])


def rib2():
    """the rib of a room whose walls stay in sight: it runs 4 studs into the vault and springs from a haunch on a wall pier (a square
    pier with a round shaft before it, a moulded foot, a wide capital); half span 45, crown 40"""
    n = 12; Z = lambda t: 40 * (.52 + .48 * math.sqrt(max(0, 1 - t * t)))
    P = [-.955 + 1.91 * i / n for i in range(n + 1)]
    for m, w, d0, d1 in (('stone', 1.7, -4, 2.2), ('pale', .9, 2.1, 3.0)):
        V = [(t * 45, y, Z(t) - d) for t in P for y, d in ((-w, d0), (w, d0), (w, d1), (-w, d1))]
        add(m, V, [(i * 4 + k, i * 4 + (k + 1) % 4, i * 4 + 4 + (k + 1) % 4, i * 4 + 4 + k) for i in range(n) for k in range(4)] + [(0, 1, 2, 3), (n * 4 + 3, n * 4 + 2, n * 4 + 1, n * 4)], False)
    for k in (-1, 1):
        slab('dark', (k * 42, 0, -1), (5.6, 6.2, 3.4), b=.35); slab('stone', (k * 42.2, 0, 2.4), (4.8, 5.2, 1.3), b=.4)
        box('stone', (k * 42.5, 0, 11.4), (3.6, 3.9, 19)); q = at(k * 40.9, 0, 0)
        cyl('stone', (0, 0, 3.6), 1.45, 15.6, 8, 1.3, q); lathe('pale', [(1.9, 3.6), (2.0, 4.0), (1.45, 4.7)], 8, q, False)
        lathe('pale', [(1.32, 17.4), (1.65, 17.7), (1.65, 18.1), (1.3, 18.4), (1.45, 19.1), (2.5, 20.8)], 8, q, False)
        slab('pale', (k * 41.8, 0, 20.7), (6.2, 6.2, 1.2), b=.25)
        o = [(38.9, 21.8), (45, 21.8), (45, 24.5), (41, 27.6), (35.4, 30.6), (34.2, 30.2), (36.6, 27.6), (38.2, 24.6)]  # the haunch
        plate('stone', [(k * x, z) for x, z in (o if k > 0 else o[::-1])], -1.7, 1.7)
    hull('stone', [(-2, -2.2, 39), (2, -2.2, 39), (-2, 2.2, 39), (2, 2.2, 39), (0, 0, 35), (-1.5, 0, 36), (1.5, 0, 36)])


def columns():
    """three piers of the antechamber, 35 apart, in one model"""
    NOW[0] = 'column'
    for i in (-1, 0, 1):
        SH[0] = at(i * 35); column()
    SH[0] = None


def aisle(broken=False):
    """half a side of the hall: three piers 31 apart, the two arches between them, a guard under each (the second one broken), the
    wall in two storeys behind them"""
    NOW[0] = 'gallery'; SH[0] = at(0, 12.5, 0, s=(1.1, 1, 1.08)); gallery()
    for i in (-1, 0, 1):
        NOW[0] = 'column'; SH[0] = at(i * 31, s=(1, 1, 1.07)); column()
    for k in (-1, 1):
        NOW[0] = 'arcade'; SH[0] = at(k * 15.5); arcade(); NOW[0] = 'knight'; knight(broken and k < 0)
    SH[0] = None


def gateway():
    """a royal doorway round a corridor (clear 21 x 22): wedge stones, piers, a cornice, the sign, two urns"""
    arch('stone', 10.4, 13.2, 11.5, -3, 2.5, 11, core=.09)
    for k in (-1, 1):
        box('stone', (k * 11.95, -.2, 5.3), (2.6, 5.2, 12.8))  # behind the joints of the jamb
        for i in range(4):  # the jambs in blocks
            slab('stone' if i % 2 else 'dark', (k * (11.9 + .15 * (i % 2)), -.2, -1 + i * 3.12), (3 + .3 * (i % 2), 5.6, 3.05), b=.15)
        shaft(k * 16.6, -1.6, 0, 1.25, 25.2, n=6, thin=2); recess(k * 14.3, 3, 1.2, 14, -.6)
        q = at(k * 16.6, -1.6, 29.6); lathe('pale', [(.8, .2), (1.5, 1.8), (1.3, 2.6), (.7, 3), (.9, 3.4), (.05, 4.3)], 6, q)
    plate('stone', [(-13.4, 11.5), (-13, 14)] + [(math.cos(pi - pi * i / 8) * 13, 11.5 + math.sin(pi - pi * i / 8) * 13) for i in range(1, 4)] + [(-5, 25.2), (-15, 25.2), (-15, 11.5)], -.9, 2.4)
    plate('stone', [(13.4, 11.5), (15, 11.5), (15, 25.2), (5, 25.2)] + [(math.cos(pi * i / 8) * 13, 11.5 + math.sin(pi * i / 8) * 13) for i in (3, 2, 1)] + [(13, 14)], -.9, 2.4)
    slab('dark', (0, -.6, 25.2), (38, 6.4, 1.4)); slab('pale', (0, -.6, 26.6), (39.6, 7.4, 1.1)); slab('dark', (0, -1, 27.7), (36.4, 6.6, 1.7))
    plate('stone', [(-8, 29.4), (8, 29.4), (5.4, 34.6), (0, 36.4), (-5.4, 34.6)], -3.8, 2.2); sign('pale', (0, 32), 1.6, -4.4, -3.6)


def balustrade(x0, x1, y, z, M=None):
    n = max(2, int((x1 - x0) / 3.0)); box('pale', ((x0 + x1) / 2, y, z + 3.3), (x1 - x0, 1, .6), M); box('stone', ((x0 + x1) / 2, y, z + .2), (x1 - x0, .9, .4), M)
    for i in range(n):
        cyl('stone', (x0 + (x1 - x0) * (i + .5) / n, y, z + .4), .55, 2.7, 4, .32, M)


def gallery():
    """a wall in two storeys, 36 wide, 29 high: three deep arches with urns, over them a walk with a balustrade and a colonnade"""
    box('dark', (0, 0, 7), (36, 1.2, 16)); box('void', (0, -.1, 21.5), (36, 1, 14))
    for i in range(3):
        x = -11.6 + 11.6 * i; recess(x, 1.2, 7.4, 10.6, -.95); arch('pale', 3.7, 4.7, 8.1, -4.6, -.5, 5, x)
        slab('stone', (x, -3, 0), (4.4, 3, 2.6)); lathe('pale', [(.7, 2.6), (1.7, 5), (1.4, 6.4), (.05, 8.0)], 6, at(x, -3, 0))
        plate('stone', [(x - 5.8, 8.1)] + [(x + math.cos(pi - pi * j / 6) * 4.6, 8.1 + math.sin(pi - pi * j / 6) * 4.6) for j in range(4)] + [(x, 13.6), (x - 5.8, 13.6)], -4, -.5)
        plate('stone', [(x + 5.8, 13.6), (x, 13.6)] + [(x + math.cos(pi / 2 - pi * j / 6) * 4.6, 8.1 + math.sin(pi / 2 - pi * j / 6) * 4.6) for j in range(4)] + [(x + 5.8, 8.1)], -4, -.5)
    for i in range(4):
        x = -17.4 + 11.6 * i; slab('stone', (x, -2.6, -1), (2.4, 5, 9.6)); slab('pale', (x, -2.6, 7.4), (3, 5.6, .9)); box('stone', (x, -5, 5.7), (1.3, 1, 13.4))
        cyl('stone', (x, -4.4, 14.4), .9, 9.2, 6); slab('pale', (x, -4.4, 23), (2.6, 2.6, 1))
    slab('dark', (0, -2.9, 12.6), (37, 6.2, 1.0)); slab('pale', (0, -3.1, 13.5), (37.6, 7, .9))
    for i in range(3):
        x = -11.6 + 11.6 * i; balustrade(x - 4.8, x + 4.8, -5.4, 14.3); arch('stone', 4.7, 5.8, 23.6, -5, -3.6, 3, x, k=.62)
    slab('dark', (0, -2.6, 26.7), (37, 6, 1.2)); slab('pale', (0, -2.8, 27.8), (37.6, 7, 1))


def loculi():
    """a wall of the family: three by four arched places, most shut with carved slabs, some with urns or a skull (28 wide, 19 high)"""
    slab('dark', (0, .4, -1), (29.4, 4.4, 2.4)); box('dark', (0, 1.4, 9), (28, 1.6, 18)); q = random.Random(4)
    for r in range(3):
        z = 1.6 + r * 5.5
        slab('pale', (0, -.3, z - .5), (29, 4, .55), b=.12)
        for c in range(4):
            x = -10.5 + 7 * c; k = (r * 4 + c * 7) % 5
            arch('stone', 2.55, 3.2, z + 2.3, -1.5, 1.2, 3, x)
            if k in (0, 2, 3):
                recess(x, z, 5, 4.75, -.5, m='stone', n=4); 
                if k == 0:
                    sign('pale', (x, z + 2.3), .9, -.8, -.4)
                elif k == 2:  # a ring to pull the slab
                    hull('pale', [(x + .8 * math.cos(pi / 3 * j), -.52, z + 2.2 + .8 * math.sin(pi / 3 * j)) for j in range(6)] + [(x, -.95, z + 2.2)])
                else:  # a cracked slab
                    plate('dark', [(x - .5, z + .3), (x - .2, z + .3), (x + .5, z + 2.1), (x - .1, z + 3), (x + .3, z + 4.4), (x - .4, z + 3), (x + .2, z + 2.1)], -.62, -.45)
            else:
                recess(x, z, 5.1, 4.8, .4, n=4)
                if k == 1:
                    skull((x - .9, -.5, z), 1.35, 12); skull((x + 1.1, -.2, z), 1.2, -16)
                else:
                    lathe('pale', [(.6, 0), (1.25, 1.5), (1.05, 2.4), (.55, 2.7), (.8, 3), (.05, 3.7)], 6, at(x, -.4, z))
        for c in range(5):
            box('dark', (-14 + 7 * c, .3, z + 2.3), (1.15, 2.6, 4.8))
    slab('stone', (0, -.2, 18), (29.6, 4.6, 1.2)); slab('pale', (0, -.4, 19.1), (30.4, 5.2, .8))


# ----------------------------------------------------------------------------------------------------- statues
def knight(broken=False):
    """the sleeping guard, 30 high: a giant in plate leaning with both hands on his tall shield; soul light in the visor.
    broken: only the legs are left, the shield and the helm lie by the plinth"""
    slab('dark', (0, 0, -1), (15, 12.4, 2.6), b=.4); slab('stone', (0, 0, 1.6), (13, 10.6, 2.2), b=.5); slab('pale', (0, 0, 3.7), (13.8, 11.4, .7)); M = at(0, .8, 4.4)
    for k in (-1, 1):  # sabatons, greaves, knee cops
        hull('stone', [(k * 2.5 + a, b, c) for a, b, c in ((-1.3, 1.5, 0), (1.3, 1.5, 0), (-1.45, -1.6, 0), (1.45, -1.6, 0), (0, -3.6, 0), (-.7, -3, .5), (.7, -3, .5), (-1.1, -.7, 1.9), (1.1, -.7, 1.9), (0, 1.5, 1.9))], M)
        loft('stone', [(1.2, k * 2.5, .2, 1.1, 1.2), (3.2, k * 2.45, .2, 1.6, 1.75), (5.2, k * 2.3, .1, 1.3, 1.4), (6.2, k * 2.25, -.1, 1.6, 1.7), (9.5, k * 2.0, .2, 1.95, 2.0)], 7, M)
        hull('pale', [(k * 2.25 + a, b, c) for a, b, c in ((-1.3, -1.2, 6), (1.3, -1.2, 6), (0, -2.6, 5.9), (0, -1.6, 7.6), (0, -1.5, 4.6))], M)
    if broken:
        hull('stone', [(-3, -1.6, 9), (3, -1.5, 9), (-3.4, 1.8, 9), (3.2, 1.8, 9), (-3.4, -1.2, 12.6), (-.6, -.6, 11), (3, 0, 10.2), (-2.8, 1.8, 12.4), (1.8, 1.4, 11.2)], M)
        shield(at(8.2, -5.6, .2, rx=-76, rz=24)); helm(at(-7.6, -6.4, .4, rz=35, rx=18, ry=62, s=1.0)); [rock('stone', (x, y, .3), (s, s * .8, s * .7), i) for i, (x, y, s) in enumerate(((-3.5, -8, 1.5), (3.4, -7.4, 1.1), (9, -1, 1.7), (-9.4, -2, 1.9)))]
        return
    loft('stone', [(7.4, 0, .3, 4.7, 3.2, .05), (10.2, 0, .3, 4.1, 2.8, .05), (13, 0, .3, 3.1, 2.1, .02)], 12, M, smooth=False)  # the skirt of plates
    plate('pale', [(-1.5, 6.4), (0, 5.4), (1.5, 6.4), (1.3, 12.6), (-1.3, 12.6)], -3.2, -2.5, M @ at(rx=-3)); lathe('pale', [(3.15, 12.6), (3.4, 12.9), (3.4, 13.6), (3.1, 13.9)], 12, M @ at(0, .3, 0, s=(1.02, .72, 1)), False)
    loft('stone', [(13.5, 0, .3, 3.0, 2.1), (15.6, 0, .1, 3.7, 2.7), (18, 0, 0, 4.3, 2.9), (20, 0, .3, 3.7, 2.3), (21, 0, .3, 2.0, 1.6)], 10, M)
    hull('pale', [(-2.6, -2.4, 18.6), (2.6, -2.4, 18.6), (0, -3.5, 17.6), (-1.7, -2.5, 15.4), (1.7, -2.5, 15.4), (-2, -1.6, 19.8), (2, -1.6, 19.8)], M)  # breast plate
    for k in (-1, 1):
        for r, z, m in ((2.75, 18.7, 'stone'), (2.3, 19.9, 'pale'), (1.6, 21.0, 'stone')):  # three lames of the pauldron
            loft(m, [(z - 1.7, k * 4.6, .1, r * 1.1, r * 1.12), (z - .7, k * 4.55, .1, r * 1.03, r * 1.06), (z + .35, k * 4.4, .1, r * .55, r * .6)], 6, M @ at(0, 0, 0, ry=-k * 8), smooth=False)
        tube('stone', [(k * 5, 0, 18), (k * 5.7, -1.4, 13.9)], [1.25, 1.1], 6, M=M); rock('pale', (k * 5.75, -1.5, 13.7), (1.35, 1.45, 1.35), 3, 9, M)
        tube('stone', [(k * 5.6, -1.7, 13.6), (k * 3.4, -4.4, 13.5), (k * 1.7, -5.3, 13.6)], [1.05, 1.0, .95], 6, M=M); tube('pale', [(k * 3.7, -4.1, 13.45), (k * 2.3, -5.1, 13.6)], [1.5, 1.1], 6, M=M)
        hull('stone', [(k * a, b, c) for a, b, c in ((2.4, -4.6, 14.4), (2.4, -6.3, 14.2), (.1, -4.8, 14.5), (.1, -6.5, 14.2), (2.2, -6.5, 12.7), (.2, -6.7, 12.8), (2.2, -4.7, 13.2), (.3, -4.7, 13.2))], M)  # the hands on the rim
    shield(M @ at(0, -5.5, 0, rx=3)); helm(M @ at(0, -.2, 20.5, rx=9))
    n = 8; W = lambda u, v: ((u - .5) * (5.6 + 5.4 * v) , 1.9 + 1.5 * v ** 1.4 + .45 * math.cos(u * pi * n) * (.3 + v) - 1.4 * abs(u - .5) * 2, 20 - 20 * v)
    sheet('dark', W, n, 3, True, False, M, .3)


def shield(M):
    """a tall shield 8.4 x 13, foot at z 0"""
    o = [(0, 0), (2.4, 2.6), (3.9, 6.6), (4.2, 11.6), (2.2, 12.6), (0, 13), (-2.2, 12.6), (-4.2, 11.6), (-3.9, 6.6), (-2.4, 2.6)]
    for m, s, y0, y1 in (('pale', 1, -.1, .5), ('dark', .86, -.5, 0)):
        c = (0, 6.8); P = [((x - c[0]) * s, (z - c[1]) * s + c[1]) for x, z in o]; n = len(P)
        V = [(x, y0 + .11 * abs(x) * abs(x) * .5, z) for x, z in P] + [(x, y1 + .055 * x * x, z) for x, z in P] + [(0, y0 - .5, c[1] + 1)]
        add(m, V, [(i, (i + 1) % n, 2 * n) for i in range(n)] + [((i + 1) % n, i, n + i, n + (i + 1) % n) for i in range(n)] + [tuple(reversed(range(n, 2 * n)))], False, M)
    sign('pale', (0, 7.4), 1.75, -1.35, -.4, M)


def helm(M, eye='soul'):
    """a closed helm, 4.6 high, with one slit, and the crown"""
    loft('stone', [(-.6, 0, .2, 2.3, 2.0), (.5, 0, .1, 1.75, 1.75), (1.4, 0, -.1, 1.95, 2.2), (3.0, 0, -.1, 2.0, 2.3), (4.3, 0, .05, 1.65, 1.8), (5.1, 0, .1, .5, .6)], 10, M, smooth=False)
    hull('pale', [(-1.75, -1.35, 2.3), (1.75, -1.35, 2.3), (0, -2.95, 2.0), (-1.3, -1.5, .5), (1.3, -1.5, .5), (0, -2.5, .1)], M)
    for k in (-1, 1):
        # the light lies in the slit between brow and face plate and ends before the side of the helm
        hull(eye, [(k * x, y + d, z) for x, y, z in ((.1, -2.46, 2.45), (.1, -2.46, 2.85), (1.12, -2.06, 2.6), (1.12, -2.06, 2.92)) for d in (0, .5)], M)
    hull('stone', [(-1.95, -1.4, 3.1), (1.95, -1.4, 3.1), (0, -2.75, 2.95), (-1.8, -1.2, 3.8), (1.8, -1.2, 3.8), (0, -2.3, 3.7)], M)
    crown('pale', (0, 0, 3.5), 2.15, 2.5, 7, M, 2.35, .4)


def mourner(kind=1, M=None, base=True, look=0, lamp=True):
    """a hooded stone figure, 15 high, its round hood bowed; 1: holds a lantern (warm), 2: an urn on the hip, 0: a bearer, arms up at its
    shoulders, its face turned by `look` degrees, the rim of the hood pale"""
    M = M or at()
    if base:
        slab('dark', (0, 0, -1), (7, 6.4, 2.2), M, .35); slab('pale', (0, 0, 1.2), (6, 5.4, .6), M); M = M @ at(0, 0, 1.7)
    loft('stone', [(0, 0, .2, 2.75, 2.3, .09), (3.4, 0, .1, 2.25, 1.9, .08), (7, 0, .1, 1.85, 1.6, .05), (9.4, 0, .15, 2.2, 1.6, .02), (10.8, 0, .2, 1.4, 1.25)], 14, M, smooth=False)
    H = M @ at(0, .05, 10.5, rz=look, rx=22 if kind == 2 else 14)
    loft('stone', [(-.8, 0, .3, 1.75, 1.6), (.5, 0, .15, 1.8, 1.75), (1.6, 0, .2, 1.65, 1.7), (2.5, 0, .4, 1.15, 1.25), (2.95, 0, .6, .45, .5)], 9, H, smooth=False)
    # in the hood: its shaded lining and a bowed face, brow and cheeks, the ridge of the nose, the chin on the breast
    hull('dark', [(-1.1, -1.72, -.6), (1.1, -1.72, -.6), (-1.15, -1.8, .7), (1.15, -1.8, .7), (0, -1.9, 1.9), (0, -.6, 1)], H)
    hull('stone', [(-.62, -2.05, 1.0), (.62, -2.05, 1.0), (-.66, -1.95, .1), (.66, -1.95, .1), (-.3, -2.12, -.8), (.3, -2.12, -.8), (0, -1.6, 1.7)], H)
    hull('stone', [(-.24, -2.05, .15), (.24, -2.05, .15), (0, -2.62, .1), (0, -2.1, 1.0)], H)
    tube('pale' if kind == 0 else 'stone', [(math.cos(a) * 1.3, -1.72 - .2 * math.sin(a), .55 + math.sin(a) * 1.55) for a in (-.75, 0, .7, pi / 2, pi - .7, pi, pi + .75)], .46, 3, False, H)
    for k in (-1, 1):
        if kind == 0:
            tube('stone', [(k * 1.9, 0, 9.3), (k * 3.0, -.4, 8.0), (k * 2.6, -.8, 10.9)], [1, .95, .55], 6, M=M)
        elif kind == 2:  # one arm round the urn on the hip, the other hangs with a wide sleeve
            tube('stone', [(k * 1.9, 0, 9.3), (k * 2.9, -.3, 6.9), (2.4, -2.3, 5.9) if k > 0 else (-2.7, -1.0, 4.6)], [.95, 1.05, .7 if k > 0 else 1.0], 7, M=M)
        else:  # wide sleeves meeting before the chest
            tube('stone', [(k * 1.9, 0, 9.3), (k * 2.3, -1.2, 7), (k * .7, -2.5, 6.6)], [.95, 1.1, .75], 7, M=M); hull('pale', [(k * 1.2, -2.2, 7.1), (k * 1.6, -2.4, 4.9), (k * 1.0, -1.6, 6.4), (k * .3, -2.8, 6.8), (k * .9, -2.7, 6)], M)
    if kind == 1 and lamp:
        q = M @ at(0, -3.2, 3.4); lathe('iron', [(.9, 0), (1.05, .25), (.9, .3)], 6, q, False); cyl('flame', (0, 0, .3), .62, 1.7, 6, .7, q); lathe('iron', [(1.05, 2.0), (.95, 2.3), (.1, 3.1)], 6, q, False)
        for i in range(6):
            a = 2 * pi * i / 6; tube('iron', [(math.cos(a) * .88, math.sin(a) * .88, .2), (math.cos(a) * .88, math.sin(a) * .88, 2.1)], .09, 3, False, q, False)
    if kind == 2:
        lathe('pale', [(.45, -.2), (1.25, 1.1), (1.1, 2.0), (.5, 2.4), (.8, 2.7), (.6, 2.75)], 8, M @ at(2.5, -1.5, 3.9, rx=8, ry=12)); hull('pale', [(-2.9, -1.4, 4.4), (-2.3, -1.5, 4.4), (-2.6, -.8, 4.5), (-2.6, -1.4, 3.3), (-2.4, -1, 3.5)], M)


def king(M, m='pale'):
    """a sleeping king on his back, head at +y, 11 long, laid on z 0"""
    q = M @ at(0, -5.2, 0, rx=0) @ Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, -1, 0, 0), (0, 0, 0, 1))) @ at(rx=0)
    # q: z runs to the head, -y goes up
    for k in (-1, 1):
        hull(m, [(k * a, b, c) for a, b, c in ((.15, -.1, .5), (1.05, -.1, .5), (.3, -1.7, -.1), (.95, -1.8, 0), (.2, -.2, -.5), (.95, -.2, -.5), (.6, -1.2, .6))], q)
    loft(m, [(0, 0, -.55, 1.25, .6, .1), (.7, 0, -.7, 1.45, .8, .1), (3.2, 0, -.75, 1.35, .85, .08), (5.8, 0, -.8, 1.45, .95, .04), (7.4, 0, -.75, 1.75, .95), (8.4, 0, -.6, .75, .65)], 12, q, smooth=False)
    hull('stone', [(-1.9, -.1, 8.2), (1.9, -.1, 8.2), (-1.9, -.1, 10.9), (1.9, -.1, 10.9), (-1.6, -.75, 8.6), (1.6, -.75, 8.6), (-1.6, -.75, 10.6), (1.6, -.75, 10.6)], q)
    loft(m, [(8.3, 0, -1.25, .7, .65), (9.1, 0, -1.4, .85, .8), (9.9, 0, -1.35, .8, .8), (10.4, 0, -1.2, .4, .5)], 8, q); hull(m, [(-.55, -1.9, 8.8), (.55, -1.9, 8.8), (0, -1.5, 7.2), (0, -2.1, 8.4), (0, -1, 8.4)], q)  # beard
    crown(m, (0, -1.3, 9.75), .98, 1.5, 7, q, .98, .22)
    for k in (-1, 1):
        tube(m, [(k * 1.7, -.9, 7), (k * 1.75, -1.4, 5.3), (k * .3, -1.95, 5.5)], [.5, .48, .36], 6, M=q)
    hull(m, [(-.7, -1.8, 5.9), (.7, -1.8, 5.9), (0, -2.35, 5.5), (-.6, -1.8, 5.0), (.6, -1.8, 5.0)], q)  # folded hands


def chest(L=13, W=6, H=4.2, M=None):
    M = M or at()
    slab('dark', (0, 0, -1), (W + 2, L + 2, 1.8), M, .3); slab('stone', (0, 0, .8), (W, L, H), M, .1); slab('pale', (0, 0, H + .6), (W + 1.1, L + 1.1, .9), M, .35)
    for k in (-1, 1):
        for i in range(4):
            y = -L / 2 + L * (i + .5) / 4; recess(0, 1.5, L / 4 - 1, H - 1.4, -.1, M @ at(k * W / 2, y, 0, rz=90 * k), 'dark', 4)
    for y, r in ((-L / 2, 0), (L / 2, 180)):
        q = M @ at(0, y, 0, rz=r); recess(0, 1.5, W * .7, H - 1.0, -.1, q, 'dark', 4); sign('pale', (0, 3), .8, -.35, -.05, q)


def tomb():
    """a sarcophagus with its sleeping king, 14 long; its foot to the front"""
    chest(); king(at(0, 0, 5.7))


def canopy():
    """the founder: a dais, four piers, a stone canopy with the great crown; his tomb lies along the hall and the bed leans to it, so the
    sleeping king is seen from the side; candles at his head only (31 wide, 30 high)"""
    for i, (w, d) in enumerate(((31, 25), (27.6, 21.4), (24.4, 18))):
        slab(('dark', 'stone', 'dark')[i], (0, 0, -1 + i * 1.0 + (0 if i else -.4)), (w, d, 1.95 + (0 if i else .4)), b=.2)
    X = 10.8; chest(14.4, 6.4, 3.4, at(0, 0, 2.6, rz=90)); B = at(0, 0, 8.1, rx=17)
    hull('stone', [(x, y, z) for x in (-7.1, 7.1) for y, z in ((-2.9, 7), (2.9, 7), (-2.7, 7.4), (2.7, 9.0))]); slab('pale', (0, 0, -.1), (13.8, 5.2, .5), B, .15); king(B @ at(0, 0, .4, rz=90, s=1.2))
    for x in (-1, 1):
        for y in (-1, 1):
            shaft(x * X, y * 7.4, 2.6, 1.05, 14.6)
    for y in (-7.4, 7.4):
        arch('stone', 8.8, 10.4, 16.2, y - 1.1, y + 1.1, 9, k=.55)
    for x in (-1, 1):
        arch('stone', 5.4, 7, 16.2, -1.1, 1.1, 7, M=at(x * X, 0, 0, rz=90), k=.72)
        for y in (-1, 1):
            slab('stone', (x * X, y * 7.4, 17), (3.2, 3.2, 5.4), b=.1); hull('pale', [(x * X + a, y * 7.4 + b, 22.2) for a in (-1.3, 1.3) for b in (-1.3, 1.3)] + [(x * X, y * 7.4, 27.4)])
    slab('dark', (0, 0, 22), (26.4, 19.6, 1.2)); slab('pale', (0, 0, 23.1), (27.2, 20.4, .8))
    n = 8; lathe('stone', [(8.4, 23.8), (7.4, 25), (4.2, 26.3), (3.9, 27.2)], n, at(rz=22.5, s=(1.25, 1, 1)), False); crown('pale', (0, 0, 26.6), 4.6, 5, 7, None, 4.6, .7)
    for x, y, z, k in ((-12.4, -11.2, .9, 7), (-8.8, -11.4, .9, 4), (-9.4, -9.6, 1.9, 5)):
        candles((x, y, z), k, 1.6, int(x * 7 + 90), (1.4, 3.6), k=1.35)


def cortege():
    """the stone cortege: six hooded bearers carry a sleeping king on their shoulders under a great crown on four posts (37 wide, 28 high)"""
    slab('dark', (0, 0, -1), (37, 19, 2.2), b=.4); slab('stone', (0, 0, 1.2), (34.6, 16.8, 1.2), b=.4); slab('pale', (0, 0, 2.4), (35.2, 17.4, .5))
    for i in range(3):
        for k in (-1, 1):
            mourner(0, at(-11.2 + 11.2 * i, k * 5.7, 2.8, rz=90 - (34, 26, 40)[i] * (k < 0), rx=(4, 2, 5)[i], s=.98), False, -(26, 34, 18)[i] if k < 0 else 0)
    for k in (-1, 1):  # the poles on the inner shoulders
        box('dark', (0, k * 3.4, 12.9), (33, 1.2, 1.3)); [slab('pale', (x * 16.6, k * 3.4, 11.9), (1.2, 1.9, 2)) for x in (-1, 1)]
    q = at(0, 0, 13.5, rz=90); slab('stone', (0, 0, 0), (7.6, 21, 1.1), q); slab('pale', (0, 0, 1), (6.8, 19.6, .8), q); king(q @ at(0, 0, 1.7, s=1.55))
    n = 16; Z = lambda i: 15.3 - (.7, .4, 1.0, .5)[i % 4]  # the pall's torn hem, above the poles
    for k in (-1, 1):
        V = [(-10 + 20 * i / n, k * 3.95, 15.5) for i in range(n + 1)] + [(-10 + 20 * i / n, k * (4.1 + .2 * (i % 2)), Z(i)) for i in range(n + 1)]
        both('cloth', V, [(i, i + 1, n + 2 + i, n + 1 + i) for i in range(n)])
        for x in (-1, 1):
            cyl('stone', (x * 8.6, k * 3, 14.4), .5, 7.6, 6)
        box('stone', (0, k * 3, 22), (18.4, 1.1, .9))
    for x in (-1, 1):
        box('stone', (x * 8.6, 0, 22), (1.1, 6, .9))
    crown('pale', (0, 0, 22.4), 6.2, 5.8, 7, None, 4.2, .7)
    for x in (-13.6, 13.6):
        candles((x, -7.6, 2.9), 4, 1.1, int(x + 40), (1.2, 2.6), k=1.2)


# ------------------------------------------------------------------------------------------- the well of souls
def soulwell():
    """the well (curb 9.5 across the middle) in its apse: souls rise in a turning column up the shaft (46 high)"""
    n = 12
    for i in range(n):  # the curb: carved blocks with thick lids
        a = 2 * pi * i / n; q = at(math.cos(a) * 9.6, math.sin(a) * 9.6, 0, rz=math.degrees(a) + 90)
        slab('stone', (0, 0, -3.4), (4.9, 2.6, 6), q, .1); slab('pale', (0, 0, 2.5), (5.4, 3.4, .9), q, .25)
        if i % 3 == 0:
            for y, r in ((-1.3, 0),):
                sign('pale', (0, 0), .8, y - .3, y + .1, q)
    lathe('void', [(8.6, 2), (8.2, -2.2), (.1, -2.2)], 16, None, False); lathe('soul', [(7.8, -.9), (5, -.5), (.1, .3)], 16, None, True)
    for k in range(8):  # ribbons of souls: wide at the well, narrowing, turning up the shaft
        ph = 2 * pi * k / 8 + .3 * (k % 3); H = (43, 27, 36, 22, 41, 31, 18, 34)[k]; w = (1.0, .6, .8, .5, 1.1, .55, .6, .7)[k]; N = 24; tw = 1.15 + .09 * ((k * 3) % 5); V = []
        for i in range(N + 1):
            t = i / N; z = H * t; a = ph + tw * 2 * pi * z / 40; r = 7.2 - 3.6 * math.sin(min(1, z / 30) * pi / 2) + .6 * math.sin(z * .4 + k) + (k % 2) * .9
            W = w * math.sin(pi * min(1, .06 + t * .94)) ** .7
            for d in (-1, 1):
                V.append((math.cos(a) * (r + d * .3 * W), math.sin(a) * (r + d * .3 * W), .5 + z + d * W))
        both('soul' if k in (0, 3, 6) else 'veil', V, [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(N)], True)
    r = random.Random(3)
    for i in range(15):  # single souls: a head and a tail behind it on the same turn
        t = (i + .6) / 15; a = i * 2.4 + 1; d = 7.4 - 3 * t + r.uniform(-.6, 1.2); z = 2 + 38 * t; s = r.uniform(.35, .6)
        P = [(math.cos(a - .19 * j) * (d + .1 * j), math.sin(a - .19 * j) * (d + .1 * j), z - .75 * j * s) for j in range(10)]
        tube('ghost', P, [s * .55, s, s * .85, s * .68, s * .52, s * .4, s * .3, s * .2, s * .12, .02], 5)
    lathe('veil', [(4.4, 0), (3.2, 8), (2.2, 20), (1.8, 32), (2.4, 44)], 12, None, True)


def wellarch():
    """a great arch before the apse, high enough for the whole turning column: two piers, wedge stones (clear 25 x 27)"""
    arch('stone', 13, 16, 12.6, -2, 2, 13, key='pale', k=1.1)
    for k in (-1, 1):
        for i in range(4):
            slab('stone' if i % 2 else 'dark', (k * 14.8, 0, -1 + i * 3.4), (4 + .3 * (i % 2), 5, 3.35), b=.15)
        slab('pale', (k * 14.8, 0, 12.2), (5.2, 6, .9))


def weepers():
    """the back wall of the shrine: three sleeping stone faces weep: threads of soul light run from their closed eyes into a trough (27 wide, 19 high)"""
    slab('dark', (0, .4, -1), (28, 5, 2.4)); box('dark', (0, 1.6, 8.5), (26.6, 1.6, 17)); slab('stone', (0, -2.2, 1), (26, 3.4, 2.2), b=.2); slab('pale', (0, -3.4, 2.9), (26.4, 1.1, .7), b=.12); box('ghost', (0, -2.2, 3.15), (25, 1.8, .2))
    for i, (x, h, t) in enumerate(((-8.8, 0, -5), (0, 1.9, 0), (8.8, 0, 6))):
        M = at(x, 0, 6 + h, ry=t)
        arch('stone', 3.7, 4.7, 5 + 6 + h - 1, -1.7, 1, 7, x); [box('stone', (x + k * 4.2, -.4, (12 + h) / 2 + 1), (1.0, 2.4, 6 + h)) for k in (-1, 1)]; recess(x, 3, 7.4, 10.7 + h, .3)
        L = lambda m, P: hull(m, [(k * a, b, c) for a, b, c in P for k in (-1, 1)], M)
        L('pale', [(2.4, .5, 5.8), (2.75, .5, 3), (2.0, .5, -.8), (1.6, -1.2, 6.4), (2.1, -1.5, 4.4), (1.9, -1.4, 2.2), (.7, -1.6, -1.6), (.8, -2.1, 5.4), (1.0, -1.7, .6)])  # the head
        L('stone', [(.5, -2.5, 4.9), (2.2, -1.7, 4.8), (.5, -2.4, 4.4), (2.3, -1.5, 4.2), (1.3, -2.3, 5.2)])  # the brow
        hull('pale', [(-.35, -2.2, 4.9), (.35, -2.2, 4.9), (-.7, -2.2, 2.4), (.7, -2.2, 2.4), (0, -3.0, 2.5), (0, -1.5, 3)], M)
        for k in (-1, 1):
            hull('pale', [(k * a, b, c) for a, b, c in ((.75, -2.0, 3.6), (1.95, -1.6, 3.6), (1.3, -2.35, 3.7), (.8, -1.8, 4.2), (1.9, -1.5, 4.2), (1.3, -1.8, 3.1))], M); hull('void', [(k * a, b, c) for a, b, c in ((.7, -2.12, 3.42), (2.0, -1.72, 3.42), (1.35, -2.42, 3.5), (1.35, -2.36, 3.25), (1.35, -1.6, 3.3))], M)
        hull('void', [(-.75, -1.75, 1.05), (.75, -1.75, 1.05), (0, -2.05, 1.2), (0, -2.05, .95), (0, -1, 1)], M); box('stone', (x, .75, 13.6 + h), (9.6, .7, 3.6))
        for k in (-1, 1):  # the tears: from the closed eyes over the cheeks into the trough
            q = [M @ Vector((k * (1.35 + d), y, z)) - Vector((0, 0, 0)) for d, y, z in ((0, -2.4, 3.35), (.1, -1.85, 2.0), (.0, -1.75, .3))]; e = q[-1]
            tube('ghost', q + [Vector((e.x - k * .1, -2.1, e.z - 1.2)), Vector((e.x - k * .1, -2.2, 3.1))], [.1, .17, .2, .16, .3], 5)
    slab('stone', (-8.8, -.2, 15.3), (10, 4, 1)); slab('stone', (8.8, -.2, 15.3), (10, 4, 1)); slab('pale', (0, -.3, 16.4), (10.6, 4.6, 1.3))


def soulshrine():
    """the main thing of the Well of Souls on the axis of the west door, 79 wide, 35 high: three weeping faces in their apse, before them a
    sleeping king on his tomb, two hooded mourners a step forward and turned to the way in; origin = the middle of the tomb"""
    slab('dark', (0, 3, -1), (50, 17, 1.9), b=.3); slab('stone', (0, 5, .9), (45, 12, 1.1), b=.3)
    SH[0] = at(0, 13.6, 2.2, s=(1.7, 1.55, 1.66)); weepers()
    SH[0] = at(0, .4, 2.4, rz=90, s=1.5); tomb()
    for k in (-1, 1):
        SH[0] = at(k * 34, -8.6, .3, rz=k * -26, s=2.05); mourner(2 if k > 0 else 1, lamp=False)
    SH[0] = None
    for k, n in ((-1, 7), (1, 5)):
        candles((k * 15.2, -2.2, 2.0), n, 2.2, 31 + k, (1.8, 4.6), k=1.7)


# ------------------------------------------------------------------------------------------------- the ossuary
def skullwall():
    """a wall of bones, 25 wide, 23 high: rows of skulls and of long bones' heads between stone piers, in the middle a crowned skull in a niche"""
    slab('dark', (0, .6, -1), (27, 5, 2.6)); box('dark', (0, 1.4, 11), (25, 2, 21)); r = random.Random(9)
    for k in (-1, 1):
        slab('stone', (k * 12.4, -.2, 0), (2.6, 3.8, 20.6), b=.15); slab('pale', (k * 12.4, -.3, 18.6), (3.4, 4.6, 1)); slab('pale', (k * 12.4, -.3, 1.4), (3.4, 4.6, .9))
    slab('stone', (0, 0, 20.4), (27.6, 4.6, 1.2)); slab('pale', (0, -.2, 21.5), (28.6, 5.4, .9))
    z = 1.7
    for row in range(8):
        if row % 2 == 0:
            for i in range(10):
                x = -9.9 + 2.2 * i
                if abs(x) < 4 and 4 < z < 15.5: continue
                skull((x, -.1 + r.uniform(-.1, .1), z), 1.62, r.uniform(-7, 7), lite=True)
            z += 2.6
        else:
            for i in range(12):
                x = -10.2 + 1.85 * i
                if abs(x) < 4.1 and 4 < z < 15.5: continue
                for dx, dz in ((-.42, .75), (.42, .75)) if i % 2 else ((0, .45), (0, 1.15)):
                    hull('bone', [(x + dx + .4 * math.cos(2 * pi * j / 4), -.35, z + dz + .4 * math.sin(2 * pi * j / 4)) for j in range(4)] + [(x + dx, -.75, z + dz)])
            z += 1.75
    recess(0, 4.6, 7, 10.4, -.1); arch('pale', 3.5, 4.4, 11.4, -1.6, .5, 7); [slab('stone', (k * 3.95, -.6, 4.4), (1, 2, 7), b=.05) for k in (-1, 1)]; slab('pale', (0, -.8, 3.7), (9.4, 3, .9))
    skull((0, -.7, 5.2), 3.3, 0, eye='soul'); crown('stone', (0, -.6, 10), 2.0, 2.6, 7, None, 1.8, .4)


def skullwalls():
    """two walls of bones side by side (one model: half the meshes)"""
    for k in (-1, 1):
        SH[0] = at(k * 13.6); skullwall()
    SH[0] = None


def ossarch():
    """a doorway of the ossuary: piers and a round arch laid with skulls (clear 21 x 21)"""
    for k in (-1, 1):
        slab('dark', (k * 13, 0, -1), (5.4, 5.4, 2.6)); slab('stone', (k * 13, .3, 1), (4.2, 3.8, 11), b=.1); slab('pale', (k * 13, 0, 11.6), (5.4, 5, 1))
        slab('dark', (k * 13, -1.4, 3), (2.6, 1.2, 7), b=.1)  # a plain sunk panel (a column of skulls and the chandelier made a cross)
    arch('stone', 10.6, 12.2, 12, -1.2, 2.2, 11); arch('dark', 14.4, 15.4, 12, -1.6, 2.2, 9, key='pale')
    n = 15
    for i in range(n):
        a = pi * (i + .5) / n; skull((math.cos(a) * 13.3, -.7, 12 + math.sin(a) * 13.3 - .9), 1.55 if i != n // 2 else 2.3, 0, lite=True)


def chandelier():
    """hangs high over the ossuary, clear of the alcove behind it: three rings of old bones and skulls with candles, a chain sunk in the
    vault (22 wide, z 20..39.5); skulls and knuckles in one tone, the long bones in a darker one"""
    for r, z, n in ((9.4, 22.4, 11), (6.2, 25.7, 7), (3.2, 28.5, 5)):
        P = [(math.cos(2 * pi * j / 18) * r, math.sin(2 * pi * j / 18) * r, z) for j in range(19)]
        tube('iron', P, .36, 4, False, caps=False)
        for i in range(n):
            a = 2 * pi * i / n; q = at(math.cos(a) * r, math.sin(a) * r, z, rz=math.degrees(a) + 90)
            skull((0, 0, -2.0), 1.1, 0, q); candle((0, 0, .4), (1.5, 1.1, 1.8)[i % 3], .34, q)
            b = a + pi / n; m = lambda d, h: (math.cos(b) * d, math.sin(b) * d, z + h)
            tube('underbone', [m(r - 1.2, .1), m(r + .2, .35), m(r + 1.4, .2)], [.34, .24, .34], 5); [ball('bone', m(r + 1.6, .2 + e), .42, 4, 2) for e in (-.24, .24)]
    for i in range(6):
        a = 2 * pi * i / 6; c, s = math.cos(a), math.sin(a); tube('iron', [(c * 9.4, s * 9.4, 22.4), (c * 6.2, s * 6.2, 25.7), (c * 3.2, s * 3.2, 28.5), (0, 0, 31.6)], .16, 3, False)
    tube('iron', [(0, 0, 31.2), (0, 0, 39.5)], .3, 5); lathe('iron', [(.4, 32.6), (1.7, 33.6), (2.2, 37)], 7, None, False)


# ----------------------------------------------------------------------------------- barracks, sanctum, small things
def armory():
    """the dead garrison's wall, 43 wide, 24 high, for the apse opposite the way in: the giant shield of the house under an arch, racks of
    spears with bronze heads, helms on a shelf, shields leaning before them"""
    slab('dark', (0, .6, -1), (43, 5, 2.4)); box('dark', (0, 1.8, 11), (41, 1.4, 21)); arch('stone', 8, 9.8, 11.6, -1.8, 1, 9, core=.12); recess(0, 1.4, 16, 18.2, .3, m='stone')
    for i in range(4):  # the courses of the wall behind the great shield
        box('dark', (0, .2, 5 + 3.6 * i), (15 - (0, 0, 1.6, 6)[i], .3, .22))
    for k in (-1, 1):
        slab('stone', (k * 8.9, -.3, 1), (1.9, 3, 10.7), b=.1); slab('pale', (k * 8.9, -.4, 10.9), (2.6, 3.8, .8), b=.12); slab('stone', (k * 20, -.4, 0), (2.8, 4.4, 21.4), b=.15); slab('pale', (k * 20, -.5, 13), (3.4, 5, .9), b=.12)
        c = k * 14.3
        plate('dark', [(c - 4.3, 13.4), (c + 4.3, 13.4), (c + 4.3, 19.4), (c + 3, 20.4), (c - 3, 20.4), (c - 4.3, 19.4)], .5, 1.3)
        box('wood', (c, -1.0, 7.4), (8.6, .6, .6)); box('wood', (c, -1.4, 2.2), (8.6, 2.0, .8)); slab('pale', (c, -.8, 12.9), (8.9, 3.6, .7), b=.12)
        for i in range(6):  # spears upright in the rack
            x = c - 3.5 + 1.4 * i; h = 9.4 + (.0, .7, .2, .9, .1, .6)[i]; tube('wood', [(x, -1.9, 2.2), (x, -1.5, h)], .19, 4, False)
            hull('iron', [(x - .5, -1.5, h + .4), (x + .5, -1.5, h + .4), (x, -1.5, h + 2.5), (x, -1.75, h + .5), (x, -1.25, h + .5), (x, -1.5, h - .4)])
        for i in range(3):
            helm(at(c - 2.9 + 2.9 * i, -.9, 13.9, s=.6, rz=(9, -4, -12)[i]), 'void')
        shield(at(k * 7.7, -4.2, .4, rx=-15, rz=k * 10, s=.72)); shield(at(k * 17.6, -3.9, .4, rx=-13, rz=k * -8, s=.6))
    shield(at(0, -1.4, 1.9, s=1.24)); slab('stone', (0, 0, 21.2), (43, 5, 1.3)); slab('pale', (0, -.2, 22.4), (43.8, 5.6, .9))


def biers():
    """three beds of the garrison in a row, 9 apart"""
    for i in (-1, 0, 1):
        SH[0] = at(i * 9, (0, .8, -.5)[i], 0, rz=(2, -1, -3)[i]); bier(i != 1)
    SH[0] = None


def bier(armed=True):
    """a stone bed of the garrison with a skeleton at rest, shield at his feet (11 long, foot to the front)"""
    slab('dark', (0, 0, -1), (6.4, 12.4, 2), b=.3); slab('stone', (0, 0, 1), (5, 11, 2)); slab('pale', (0, 0, 3), (5.8, 11.8, .6)); skull((0, 4.2, 3.7), 1.1, 0, at(0, 0, 0))
    z = 3.95; tube('bone', [(0, 3.4, z), (0, -.4, z)], .2, 4)
    for i in range(4):
        y = 2.8 - i * .62; w = .95 - .1 * i; tube('bone', [(-w, y, z - .3), (-w * .7, y, z + .2), (0, y, z + .35), (w * .7, y, z + .2), (w, y, z - .3)], .12, 3, False)
    hull('bone', [(-.9, -.2, z), (.9, -.2, z), (-.5, -1, z), (.5, -1, z), (0, -.5, z + .45)])
    for k in (-1, 1):
        tube('bone', [(k * .5, -.8, z), (k * .62, -2.8, z + .2), (k * .6, -4.8, z)], [.2, .16, .16], 4); tube('bone', [(k * 1.35, 2.9, z), (k * 1.5, 1.2, z), (k * .4, .4, z + .5)], .14, 4)
    if armed:
        shield(at(0, -6.9, .2, rx=-9, s=.42))


def nets(f, lo, hi, st):
    """surface nets of a distance field (numpy): one corner a cell, a quad for every crossed edge, faces outside"""
    import numpy as np
    ax = [np.arange(a, b + st, st) for a, b in zip(lo, hi)]; X = np.meshgrid(*ax, indexing='ij'); D = f(*X); I = D < 0
    n = [k - 1 for k in D.shape]; acc = np.zeros((*n, 3)); cnt = np.zeros(n)
    S = lambda A, d: A[d[0]:A.shape[0] - 1 + d[0], d[1]:A.shape[1] - 1 + d[1], d[2]:A.shape[2] - 1 + d[2]]
    for a in range(3):
        b, c = [k for k in range(3) if k != a]
        for u in (0, 1):
            for v in (0, 1):
                d0 = [0, 0, 0]; d0[b], d0[c] = u, v; d1 = list(d0); d1[a] = 1; p, q = S(D, d0), S(D, d1); on = (p < 0) != (q < 0)
                t = np.where(on, p / np.where(p == q, 1, p - q), 0)
                for k in range(3):
                    acc[..., k] += np.where(on, S(X[k], d0) + (t * st if k == a else 0), 0)
                cnt += on
    idx = np.full(n, -1); on = cnt > 0; idx[on] = np.arange(on.sum()); V = (acc[on] / cnt[on][:, None]); F = []
    for a in range(3):
        b, c = (a + 1) % 3, (a + 2) % 3; e = [0, 0, 0]; e[a] = 1
        A = np.take(I, range(0, I.shape[a] - 1), a); B = np.take(I, range(1, I.shape[a]), a)
        for g in np.argwhere(A != B):
            if min(g[b], g[c]) < 1 or g[b] >= n[b] or g[c] >= n[c]: continue
            q = []
            for u, v in ((-1, -1), (0, -1), (0, 0), (-1, 0)):
                h = list(g); h[b] += u; h[c] += v; q.append(int(idx[tuple(h)]))
            F.append(q if A[tuple(g)] else q[::-1])
    return V, F


def skullfield(X, Y, Z):
    """(the whole skull, the skull with its hollows) as distance fields; it looks to -Y, no lower jaw, z 2.6 .. 22"""
    import numpy as np
    A = np.abs(X); L = lambda x, y, z: np.sqrt(x * x + y * y + z * z)
    E = lambda x, y, z, c, r: (L((x - c[0]) / r[0], (y - c[1]) / r[1], (z - c[2]) / r[2]) - 1) * min(r)

    def cap(x, y, z, p, q, r0, r1):
        d = [b - a for a, b in zip(p, q)]; t = np.clip(((x - p[0]) * d[0] + (y - p[1]) * d[1] + (z - p[2]) * d[2]) / sum(k * k for k in d), 0, 1)
        return L(x - p[0] - t * d[0], y - p[1] - t * d[1], z - p[2] - t * d[2]) - (r0 + (r1 - r0) * t)

    def su(a, b, k):
        h = np.clip(.5 + .5 * (b - a) / k, 0, 1); return b + (a - b) * h - k * h * (1 - h)
    cut = lambda a, b, k: -su(-a, b, k)
    d = E(X, Y, Z, (0, 2.2, 14), (8.5, 9.4, 8.2)); d = su(d, E(X, Y, Z, (0, -3.6, 15.4), (6.2, 4, 4.4)), 2.4)
    d = su(d, E(X, Y, Z, (0, -3.4, 6.2), (4.3, 3.9, 4.3)), 2.0)  # the upper jaw
    d = su(d, cap(A, Y, Z, (1.2, -6.9, 13.3), (6.6, -4.6, 13.2), 1.25, 1.35), .9)  # the brow
    d = su(d, cap(A, Y, Z, (2.6, -6.2, 7.7), (7.0, -3.2, 8.7), 1.25, 1.45), .9); d = su(d, cap(A, Y, Z, (7.0, -3.2, 8.7), (8.3, 3.5, 9.8), 1.3, .9), .6)
    d = su(d, cap(A, Y, Z, (6.9, -3.6, 9.2), (7.1, -3.6, 12.6), 1.1, 1.1), .6); d = su(d, cap(X, Y, Z, (0, -6.8, 12.8), (0, -8.3, 9.7), 1.0, .8), .7)
    whole = d
    e = E(A, Y, Z, (3.85, -7.0, 10.75), (2.55, 6.4, 2.05)); d = cut(d, su(e, E(A, Y, Z, (5.0, -6.6, 10.2), (1.9, 5, 1.6)), .5), .35)  # the sockets
    d = cut(d, su(E(A, Y, Z, (.85, -7.6, 6.9), (.95, 4.4, 1.5)), E(X, Y, Z, (0, -7.6, 8.5), (.75, 4, 1.4)), .5), .25)  # the nose
    d = cut(d, E(A, Y, Z, (9.6, -2.2, 12.4), (2.0, 4.4, 3.4)), .8); d = cut(d, E(A, Y, Z, (6.6, -4.4, 5.0), (2.6, 4.2, 2.3)), .7)  # temples, under the cheeks
    r = E(X, Y, Z, (-3.9, -5.6, 17.2), (2.7, 5, 1.9)); d = np.maximum(d, -np.maximum(r, -(whole + .55)))  # the outer layer flaked off
    d = np.maximum(d, -np.maximum(E(X, Y, Z, (-4.4, -5.6, 17.4), (1.4, 5, 1.0)), -(whole + 2.6)))  # and a hole through the inner one

    def crack(P, w, deep):
        k = 1e9
        for (a, b), (c, e) in zip(P, P[1:]):
            t = np.clip(((X - a) * (c - a) + (Z - b) * (e - b)) / ((c - a) ** 2 + (e - b) ** 2), 0, 1); k = np.minimum(k, np.hypot(X - a - t * (c - a), Z - b - t * (e - b)))
        return np.maximum(np.maximum(k - w, -(whole + deep)), Y - 1)
    for P, w, q in (([(4.6, 21), (3.6, 18.9), (4.4, 17.6), (2.9, 16.2), (3.3, 14.6), (2.6, 13)], .3, 1.3), ([(2.9, 16.2), (1.2, 15.6), (.4, 16.3)], .24, .9), ([(4.4, 17.6), (6.2, 16.6), (6.6, 15.2)], .24, .9),
                    ([(-4.2, 15.6), (-3.4, 14.4), (-4.4, 13.0)], .24, .9), ([(-5.6, 9.0), (-4.6, 7.4), (-4.9, 6.2)], .24, .8)):
        d = np.maximum(d, -crack(P, w, q))
    return whole, np.maximum(d, Y - 7.5)


def greatcrown(M, rx=9.1, ry=9.9, n=9, gone=(1, 6)):
    """a heavy old crown: a hoop 1.7 thick with a rolled lip above and below, a stud under every tine; the tines are ridged leaves with a
    ball on the tip, two of them broken off; two tones of old gold"""
    P = lambda a, z, k: (math.cos(a) * (rx + k), math.sin(a) * (ry + k), z)
    N = 26

    def hoop(m, prof):
        L = len(prof); V = [P(2 * pi * j / N, z, k) for k, z in prof for j in range(N)]
        add(m, V, [(i * N + j, i * N + (j + 1) % N, (i + 1) % L * N + (j + 1) % N, (i + 1) % L * N + j) for i in range(L) for j in range(N)], False, M)
    hoop('gilt_d', ((.1, .5), (.1, 3.3), (-1.6, 3.3), (-1.6, .5))); hoop('gilt', ((.85, .25), (.55, .95), (-1.4, .95), (-1.4, 0), (.45, -.25))); hoop('gilt', ((.85, 3.35), (.45, 3.8), (-1.5, 3.8), (-1.5, 2.9), (.55, 2.75)))
    for j in range(n):
        a = 2 * pi * (j + .0) / n - pi / 2; d = pi / n * .7; h = 9.4 if j % 2 == 0 else 7.6; b = j in gone
        f = lambda m, Q: hull(m, [P(a + u * d, z, k) for u, z, k in Q], M)
        if b:  # a jagged stump
            f('gilt_d', ((-1, 3.6, .1), (1, 3.6, .1), (-1, 3.6, -1.3), (1, 3.6, -1.3), (-.8, 5.4, 0), (.3, 4.4, .1), (.9, 4.9, -.4), (-.6, 5, -1.1)))
        else:
            f('gilt_d', ((-1, 3.6, .1), (1, 3.6, .1), (-1, 3.6, -1.3), (1, 3.6, -1.3), (-1.12, 4.9, .2), (1.12, 4.9, .2), (-1.0, 4.9, -1), (1.0, 4.9, -1), (0, h, .5), (0, h, -.3)))
            f('gilt', ((-.62, 3.8, .2), (.62, 3.8, .2), (-.7, 5, .3), (.7, 5, .3), (0, 4.2, 1.15), (0, 5.2, 1.25), (0, h - 1.2, .8)))
            ball('gilt', P(a, h + .35, .2), .72, 6, 4, M)
        ball('gilt', P(a, 1.9, .2), (.8, .8, .62), 5, 2, M, False)


def crownskull():
    """the crowned skull of the sanctum, 22 wide, 27 high, standing free on its step: carved in depth (field -> mesh): sockets 6 studs
    deep, the outer layer flaked off over the left brow, cracks; three tones: bone, the layer under it, the dark inside; a tarnished
    crown with two tines broken"""
    import numpy as np
    st = .36; V, F = nets(lambda x, y, z: skullfield(x, y, z)[1], (-11, -10.5, 1), (11, 9, 23.5), st)
    me = bpy.data.meshes.new('s'); me.from_pydata([tuple(v) for v in V], [], F); o = bpy.data.objects.new('s', me); bpy.context.scene.collection.objects.link(o)
    n = sum(len(f) - 2 for f in F); d = o.modifiers.new('d', 'DECIMATE'); d.ratio = 2300 / n; d.use_collapse_triangulate = True
    ev = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); W = [v.co.copy() for v in ev.vertices]; T = [tuple(p.vertices) for p in ev.polygons]
    bpy.data.objects.remove(o)
    mid = np.array([sum((W[i] for i in t), Vector()) / 3 for t in T]); deep = -skullfield(*mid.T)[0]
    M = at(0, .6, .2, rx=-4, s=1.1); part = {}
    for t, q in zip(T, deep):
        if W[t[0]].y > 7.3 and W[t[1]].y > 7.3 and W[t[2]].y > 7.3: continue  # its flat back
        part.setdefault('pit' if q > 1.9 else 'underbone' if q > .3 else 'skullbone', []).append(t)
    for m, L in part.items():
        ids = sorted({i for t in L for i in t}); at_ = {i: k for k, i in enumerate(ids)}
        add(m, [W[i] for i in ids], [tuple(at_[i] for i in t) for t in L], True, M)
    for i in range(10):  # the upper teeth on their arc, worn, two missing
        a = math.radians(-68 + 136 * i / 9); h = (.5, .75, .9, 0, 1.0, 1.1, .85, .95, 0, .5)[i]
        if h: slab('skullbone', (math.sin(a) * 3.7, -3.3 - math.cos(a) * 3.3, 3.0 - h), (.86, .8, h + 1.2), M, .14, (0, 0, math.degrees(a)))
    greatcrown(M @ at(0, 2.2, 17.3, rx=3))
    slab('dark', (0, .8, -1), (23, 15, 2.2), b=.5); slab('dark', (0, .4, 1.1), (15, 11, 1.4), b=.4)
    # the hollow it is set in: black behind, a rough lip of rock a stud or two before it all round, so that a shadow frames the bone
    lathe('pit', [(17.5, 0), (15.5, 5), (9, 9.5), (.1, 11)], 14, at(0, 2, 14.5, rx=-90, s=(1, 1.08, 1)), False)
    r = random.Random(21)
    for i in range(13):
        a = math.radians(-24 + 228 * i / 12); q = r.uniform(4.2, 5.4)
        rock('dark' if i % 3 else 'rim', (math.cos(a) * 16.8, r.uniform(-1.6, .6), 14 + math.sin(a) * 17.6), (q, 5.2, q * .95), 40 + i, 9)
    for i, (x, y, q) in enumerate(((-8.6, -4.6, 1.5), (-6.2, -5.9, .9), (7.4, -5.2, 1.2), (9.2, -2.6, 1.8), (-9.6, -1.2, 1.9))):
        rock('dark', (x, y, 1.4), (q, q * .8, q * .8), i, 9)


def book(m, x, y, z, w, h, d=1.7, t=0):
    """a book on its shelf: spine, top, sides; leaning by t degrees"""
    q = at(x, y, z, ry=t); a = w / 2
    add(m, [(-a, 0, 0), (a, 0, 0), (a, 0, h), (-a, 0, h), (-a, d, 0), (a, d, 0), (a, d, h), (-a, d, h)], [(0, 1, 2, 3), (3, 2, 6, 7), (1, 5, 6, 2), (4, 0, 3, 7)], False, q)


def library():
    """the necromancer's shelves, 26 wide, 17.6 high, of old black wood: six shelves of small worn books, scrolls, dark jars, three
    skulls; a desk with an open book and candles"""
    r = random.Random(6); box('wood', (0, 1.7, 8.4), (26, .6, 17))
    for x in (-13, -4.4, 4.4, 13):
        box('wood', (x, .1, 8.4), (.9, 3.8, 17)); box('wood', (x, -1.85, 8.4), (.5, .3, 17.2))
    for i in range(7):
        box('wood', (0, .1, .4 + 2.78 * i), (26.4 + .5 * (i in (0, 6)), 3.8 + .6 * (i in (0, 6)), .42 + .2 * (i in (0, 6))))
    for i in range(6):
        z = .62 + 2.78 * i
        for c in range(3):
            x = -12.4 + 8.8 * c; e = x + 7.8; k = (i * 5 + c * 2) % 7
            if k == 2:
                skull((x + 1.1, -.5, z), .95, 12); x += 2.2
            elif k == 5:  # jars of dark clay
                for a, h in ((.8, 1.7), (2.2, 1.3)):
                    lathe('leather', [(.4, 0), (.62, h * .45), (.5, h * .8), (.3, h * .86), (.42, h)], 6, at(x + a, -.5, z))
                x += 3.1
            elif k == 3:  # rolled leaves
                for a, b in ((.4, .3), (1.1, .3), (.75, .85)):
                    cyl('bone', (x + a, -1.2, z + b), .32, 2.0, 5, None, None, (-90, 0, 0))
                x += 1.9
            stop = e - r.choice((0, 1.4, 2.6))
            while x < stop:
                w = r.uniform(.34, .66); h = r.uniform(1.35, 2.05); m = r.choice(('dyed', 'leather', 'leather', 'dark', 'dark')); g = r.random()
                if g < .07 and x + 1.9 < stop:  # a pile
                    for j in range(3):
                        box(('leather', 'dyed', 'dark')[j], (x + .95, -.2, z + .2 + .4 * j), (1.7 - .2 * j, 1.8, .36), rot=(0, 0, r.uniform(-9, 9)))
                    x += 2.0; continue
                if g < .14:
                    x += .5; book(m, x, -1.0, z, w, h, t=-14); x += w * .6 + .1; continue
                book(m, x + w / 2, -1.25 + r.uniform(0, .5), z, w * .93, h); x += w
    D = at(20.5, 4.4, 0, rz=-24); slab('dark', (0, -8, -1), (10, 5, 4.4), D); slab('wood', (0, -8, 3.4), (11.4, 6, .7), D)
    for k in (-1, 1):
        q = D @ at(0, -8.2, 4.2, ry=-k * 9); box('bone', (k * 1.1, 0, .2), (2.1, 2.8, .3), q)
    candles((-4.2, -7.4, 4.1), 5, .9, 5, (.8, 2.0), D, .95); skull((4.2, -7.4, 4.1), 1.0, -20, D)


def ledgers(x0, x1, y, z, h, r):
    """a shelf of tall ledgers with gaps, some lean, some lie on a pile"""
    x = x0; stop = x1 - r.choice((0, .8, 2.4))
    while x < stop - .5:
        g = r.random()
        if g < .12 and x + 2.4 < stop:
            for j in range(3):
                box(('leather', 'dyed', 'oldwood')[j], (x + 1.15, y - .1, z + .3 + .58 * j), (2.2 - .25 * j, 2, .54), rot=(0, 0, r.uniform(-8, 8)))
            x += 2.5; continue
        w = r.uniform(.6, 1.05); H = h * r.uniform(.66, .92); m = r.choice(('leather', 'leather', 'dyed', 'dyed', 'oldwood'))
        if g < .24:
            book(m, x + .75, y, z, w, H, t=-13); x += w + .75; continue
        book(m, x + w / 2, y + r.uniform(-.15, .25), z, w * .93, H); x += w
        if g > .82:
            box('pale', (x - w / 2, y - .98 + .1, z + H * .62), (w * .7, .5, .5))  # a label with a name


def scrolls(x0, x1, y, z0, rows, cols, dx, dz, r):
    """square pigeon holes with rolled lists of names"""
    for i in range(cols + 1):
        box('oldwood', (x0 + dx * i, y + .5, z0 + rows * dz / 2), (.34, 3, rows * dz))
    for j in range(rows + 1):
        box('oldwood', ((x0 + x1) / 2, y + .4, z0 + dz * j), (x1 - x0 + .3, 3.2, .34))
    for i in range(cols):
        for j in range(rows):
            n = r.choice((0, 1, 3, 3, 4, 4)); cx, cz = x0 + dx * (i + .5), z0 + dz * j + .17
            for a, b in ((-.62, .5), (.55, .46), (0, 1.36), (.95, 1.3))[:n]:
                cyl('pale' if r.random() < .72 else 'leather', (cx + a, y - 1.0 + r.uniform(-.35, .3), cz + b), r.uniform(.4, .52), 2, 6, None, None, (-90, 0, 0))


def archive():
    """the archive of names (room 8): a wall in two storeys, 42 wide, 25 high. Below pigeon holes with rolled lists, over them a
    gallery with tall ledgers behind a balustrade, a ladder up to it; in the middle the scribe's stand with the open book of the
    house between two candlesticks"""
    r = random.Random(21); slab('dark', (0, -3, -1), (43.4, 9, 1.9), b=.3); box('dark', (0, .9, 12.4), (41, 1, 24))
    for x in (-20.2, -7.1, 7.1, 20.2):  # stone piers in courses, up to the cornice; brackets under the gallery
        for i in range(4):
            slab('stone', (x + .1 * (i % 2), -1.6 - .12 * (i % 2), .9 + 2.8 * i), (2.5, 4.4, 2.74), b=.14)
        slab('stone', (x, -1.2, 13), (2, 3, 9.4), b=.1); slab('pale', (x, -1.5, 21.6), (2.7, 4, .8), b=.1)
        hull('stone', [(x + a, b, c) for a in (-.8, .8) for b, c in ((-3.6, 8.6), (-3.6, 11.9), (-6.6, 11.9), (-6.4, 11))])
    for k in (-1, 1):
        scrolls(k * 13.65 - 5.2, k * 13.65 + 5.2, -1.4, 1.1, 4, 4, 2.6, 2.6, r)
    # the middle bay below: an arched press with the oldest books
    arch('stone', 4.6, 5.9, 6.4, -3.4, .4, 7, key='pale'); box('oldwood', (0, -.7, 4.7), (9.4, 2.6, .4)); box('oldwood', (0, -.7, 7.7), (8.8, 2.6, .4))
    ledgers(-4.4, 4.4, -1.1, 1, 3.7, r); ledgers(-4.4, 4.4, -1.1, 4.9, 2.9, r); ledgers(-3.4, 3.4, -1.1, 7.9, 2.4, r)
    # the gallery
    slab('stone', (0, -3, 11.8), (43, 7.6, .7), b=.12); slab('pale', (0, -3.2, 12.5), (43.8, 8.2, .55), b=.15)
    for a, b in ((-20.6, 10.6), (15.4, 20.6)):  # open where the ladder comes up
        box('oldwood', ((a + b) / 2, -6.4, 16.1), (b - a, .8, .55)); n = round((b - a) / 2.6)
        for i in range(n + 1):
            post = i in (0, n); cyl('oldwood', (a + (b - a) * i / n, -6.4, 13), .42 if post else .3, 3.9 if post else 3, 5 if post else 4, .36 if post else .22)
    for x, w in ((-13.65, 10.6), (0, 11.6), (13.65, 10.6)):
        for z in (17.2, 21.5):
            box('oldwood', (x, -.6, z), (w, 2.8, .42))
        ledgers(x - w / 2, x + w / 2, -1.1, 13.05, 4.0, r); ledgers(x - w / 2, x + w / 2, -1.1, 17.4, 4.0, r)
    slab('stone', (0, -1.6, 22.4), (43, 5.2, 1.2), b=.15); slab('pale', (0, -1.8, 23.6), (44, 6, .8), b=.2)
    plate('stone', [(-6.2, 21.2), (6.2, 21.2), (6.2, 24.4), (3.4, 25.6), (-3.4, 25.6), (-6.2, 24.4)], -5.3, -1); sign('pale', (0, 23.3), 1.15, -5.8, -5.2)
    # the ladder
    for k in (-1, 1):
        tube('oldwood', [(13 + k * 1.5, -10.6, 0), (13 + k * 1.25, -6.6, 17.2)], .34, 4, False)
    for i in range(9):
        t = (i + 1) / 11; box('oldwood', (13, -10.6 + 4 * t, 17.2 * t), (3, .36, .4))
    # the scribe's stand, two candlesticks, what does not fit on the shelves
    slab('dark', (0, -7.6, -.6), (12.6, 5, 1.1), b=.3); slab('stone', (0, -6.4, .5), (4.4, 3, .9), b=.25); slab('stone', (0, -6.4, 1.4), (2.6, 2, 3.6), b=.1)
    T = at(0, -6.5, 5.3, rx=20); box('oldwood', (0, 0, .2), (8.4, 5, .6), T); box('oldwood', (0, -2.4, .7), (8.4, .4, .6), T)
    for k in (-1, 1):
        box('leather', (k * 1.6, -.1, .62), (3.4, 4.2, .2), T); hull('pale', [(k * a, b, c) for b in (-2, 1.8) for a, c in ((0, .7), (3, .7), (0, .95), (.9, 1.35), (3, .98))], T)
        for j in range(4):  # lines of names
            box('dark', (k * 1.85, -1.3 + .75 * j, 1.19), (1.7, .16, .1), T)
        q = (k * 5.3, -7.4); lathe('dark', [(1.3, .5), (1.1, .9), (.3, 1.3), (.26, 3.8), (.55, 4.1), (.26, 4.4), (.26, 6), (1.5, 6.4), (1.5, 6.75), (.1, 6.75)], 7, at(q[0], q[1], 0), False)
        for a, b, h in ((0, 0, 2.3), (-.95, .2, 1.4), (.9, -.3, 1.7)):
            candle((q[0] + a, q[1] + b, 6.7), h, .4)
    for x, y, s, n in ((-9.4, -7.6, 1.5, 5), (18.2, -8.2, 1.3, 3)):
        for j in range(n):
            box(('leather', 'dyed', 'oldwood')[j % 3], (x + r.uniform(-.2, .2), y, 1.0 + .85 * j * s / 1.4), (3.2 * s / 1.4, 2.3 * s / 1.4, .8 * s / 1.4), rot=(0, 0, r.uniform(-22, 22)))
    for x, y, a in ((-17.4, -8.6, 24), (-15.2, -9.2, -38), (-16.6, -10.1, 74)):
        cyl('pale', (x, y, 1.0 if y > -7.5 else .5), .48, 3, 6, None, None, (-90, 0, a))


def greatdoor():
    """the shut leaves of the Crypt's own door, stands behind `gateway` in room 1 (clear 21 x 22): two leaves of coffered stone"""
    P = lambda k: [(k * .12, 0), (k * 10.6, 0), (k * 10.6, 11.5)] + [(k * 10.6 * math.cos(t), 11.5 + 10.6 * math.sin(t)) for t in (.4, .8, 1.2)] + [(k * .12, 22.1)]
    for k in (-1, 1):
        plate('dark', P(k) if k > 0 else P(k)[::-1], .9, 2)
        for z, h in ((1, 4.2), (6.4, 4.2), (11.8, 3.8)):
            for x in (2.9, 7.4):
                slab('dark', (k * x, .95, z), (3.7, 1.1, h), b=.3)
        slab('dark', (k * 3, .95, 16.6), (3.9, 1.1, 2.6), b=.3)


def cull(parts):
    """what stands at a wall: the faces nobody in the room can see are left out (backs, bottoms, books' sides). parts: [bmesh]"""
    from mathutils.bvhtree import BVHTree
    V, F = [], []
    for b in parts:
        o = len(V); b.verts.index_update(); V += [v.co.copy() for v in b.verts]; F += [[v.index + o for v in f.verts] for f in b.faces]
    tree = BVHTree.FromPolygons(V, F)
    eyes = [Vector((x, y, z)) for y, xs in ((-14, (-26, -13, 0, 13, 26)), (-30, (-45, -20, 0, 20, 45)), (-60, (-60, -25, 25, 60))) for x in xs for z in (2, 10, 22)] + [Vector((x, -8, z)) for x in (-24, -10, 4, 17, 25) for z in (4, 16, 24)]
    for b in parts:
        gone = []
        for f in b.faces:
            c, n = f.calc_center_median(), f.normal; pts = [c + n * .01] + [c.lerp(v.co, .86) + n * .01 for v in f.verts]
            if not any(n.dot(e - p) > 0 and tree.ray_cast(p, (e - p).normalized(), (e - p).length)[0] is None for e in eyes for p in pts):
                gone.append(f)
        bmesh.ops.delete(b, geom=gone, context='FACES')


CULL = {'archive', 'library', 'loculi', 'gallery', 'kingbay', 'armory'}


def candlesgroup():
    """grave candles on two low steps, melted together (5 wide)"""
    slab('dark', (0, .4, -.6), (5.6, 4, 1.4)); slab('stone', (0, .9, .8), (4, 2.6, .9)); candles((0, .9, 1.7), 6, 1.1, 4, (1.2, 2.8), k=1.2); candles((-1.9, -.9, .8), 3, .7, 8, (.7, 1.5)); candles((1.9, -.8, .8), 3, .6, 9, (.7, 1.7))


def brazier():
    """an iron bowl on three legs, 7 high, warm fire (the garrison's last)"""
    lathe('iron', [(.4, 4), (2.2, 5), (2.7, 6.2), (2.3, 6.2), (.2, 5.4)], 9, None, False); lathe('iron', [(1.4, 2.4), (1.6, 2.7), (1.4, 2.7)], 8, None, False)
    for i in range(3):
        a = 2 * pi * i / 3 - pi / 2; c, s = math.cos(a), math.sin(a); tube('iron', [(c * 2.6, s * 2.6, -.8), (c * 1.4, s * 1.4, 2.6), (c * 2.2, s * 2.2, 6.6)], [.3, .24, .16], 5)
        for j, h in enumerate((3.0, 2.0)):
            b = a + j * pi / 3; c, s = math.cos(b), math.sin(b); tube('flame', [(c * .9, s * .9, 5.8), (c * 1.35, s * 1.35, 6.6), (c * .8 - s * .3, s * .8 + c * .3, 5.8 + h * .75), (c * .5, s * .5, 5.8 + h * 1.25)], [.55, .7, .35, .02], 5, False)


def banner():
    """a torn pall of the house, 7 wide, 15 long, from z 16 up to its iron rod at 31.5 and two chains to 39"""
    tube('iron', [(-4.6, 0, 31.4), (4.6, 0, 31.4)], .26, 5); [tube('iron', [(k * 3.8, 0, 31.4), (k * 3.8, 0, 39)], .1, 3, False) for k in (-1, 1)]
    cut = (1.2, .2, 2.6, .6, 3.4, .9, 2.0, 0, 1.6)
    sheet('cloth', lambda u, v: ((u - .5) * 7.4, .35 * math.sin(u * 13) * (.3 + v), 31.3 - v * (15.3 - cut[int(round(u * 8))])), 8, 4, True, False)
    sign('pale', (0, 25.4), 1.7, -.55, -.35); sign('pale', (0, 25.4), 1.7, .45, .65)


def oculus():
    """a broken shaft in the vault for the terrain's chimney (the vault at z 48, falling by .09 a stud from the front to the back): a ragged
    rim of vault stones flush with the ceiling, a dark well over them, a torn patch of daylight in its middle; the thin cold beam under it"""
    r = random.Random(8); n = 13; Z = lambda y: 48.05 - .09 * y
    for i in range(n):
        a, b = 2 * pi * i / n + .02, 2 * pi * (i + 1) / n - .02 - (.12 if i in (3, 9) else 0); q = r.uniform(5.2, 6.9); R1 = r.uniform(8.6, 10.6); d = r.uniform(.15, .6)
        hull('stone', [(math.cos(t) * k, math.sin(t) * k, Z(math.sin(t) * k) + z) for t in (a, b) for k, z in ((q, 1.2 - d), (R1, -d * .6), (q + .5, -d), (q, 1.5), (R1, 2.2))])
    lathe('void', [(7.4, 48.6), (6.9, 51.6), (.1, 52)], 11, None, False, .05, 2); lathe('day', [(3.1, 51.2), (.1, 51.3)], 9, None, False, .2, 4)
    lathe('beam', [(5.4, 47.6), (11.5, .2)], 20, None, True); lathe('beam', [(2.8, 47.8), (6.6, .2)], 16, None, True)


def floorstrip2():
    """two lengths of the paving in one model"""
    for k in (-1, 1):
        SH[0] = at(0, k * 17); floorstrip()
    SH[0] = None


def floorstrip():
    """old paving of the procession way, 34 long, 15 wide, 0.3 high"""
    r = random.Random(2)
    for i in range(8):
        y = -17 + 4.25 * (i + .5)
        for k in (-1, 1):
            box('pale', (k * 7, y, -.35), (1, 4.05, 1.3))
        n = 3 if i % 2 else 2; w = 12.6 / n
        for j in range(n):
            if r.random() < .12: continue
            box('stone' if (i + j) % 3 else 'dark', (-6.3 + w * (j + .5), y + .0, -.4 + r.uniform(-.04, .04)), (w - .22, 4.05, 1.3), rot=(0, 0, r.uniform(-1, 1)))


def pavement():
    """the worn floor of the drill hall, 46 by 60, 0.3 high: flags in three close tones, whole in the middle, broken off and thinned out
    towards the edges"""
    r = random.Random(14); y = -30
    while y < 29:
        h = r.uniform(4.4, 6.2); x = -23 + r.uniform(-2, 1)
        while x < 22:
            w = r.uniform(4.6, 8.8); cx, cy = x + w / 2, y + h / 2; e = max(abs(cx) / 23, abs(cy) / 30, math.hypot(cx / 27, cy / 35)); x += w
            if e > .72 and r.random() < (e - .66) * 2.1: continue
            z = .24 + r.uniform(-.1, .06); g = .14; q = r.uniform(.3, 1.1) if r.random() < .45 else .1
            P = [(-w / 2 + g, -h / 2 + g), (w / 2 - g - q, -h / 2 + g), (w / 2 - g, -h / 2 + g + q), (w / 2 - g, h / 2 - g), (-w / 2 + g, h / 2 - g)]
            M = at(cx, cy, 0, rz=r.uniform(-1.4, 1.4)); k = len(P); t = r.random()
            add('stone' if t < .5 else 'dark' if t < .78 else 'pale', [(a * f, b * f, c) for c, f in ((-.7, 1), (z - .09, 1), (z, .95)) for a, b in P],
                [(i + j * k, (i + 1) % k + j * k, (i + 1) % k + (j + 1) * k, i + (j + 1) * k) for j in range(2) for i in range(k)] + [tuple(range(2 * k, 3 * k))], False, M)
        y += h


def roundel():
    """the seal of the house in the floor, 34 across, 0.35 high: a ring, the crown over the lozenge"""
    n = 28
    for r0, r1, m, z in ((15.2, 17, 'pale', .32), (12.6, 15, 'dark', .26)):
        for i in range(n):
            a, b = 2 * pi * i / n + .012, 2 * pi * (i + 1) / n - .012
            V = [(math.cos(t) * r, math.sin(t) * r, h) for h in (-.6, z) for t, r in ((a, r0), (a, r1), (b, r1), (b, r0))]
            add(m, V, [(4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], False)
    sign('pale', (0, 0), 6.2, -.3, .36, Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, 1, 0, 0), (0, 0, 0, 1))))


def nameless():
    """the empty place (secret W22): a taller niche than all, bare inside, its name chiselled off to a blank scar (14 wide, 17 high)"""
    slab('dark', (0, .4, -1), (14.6, 5, 2.4)); recess(0, 1.4, 8, 12.4, .2); arch('pale', 4, 5.2, 9.8, -1.6, 1, 7); box('dark', (0, 1.6, 8), (13, 1.4, 16))
    for k in (-1, 1):
        slab('stone', (k * 5.6, -.2, 1), (2.8, 3.2, 14.4), b=.12)
    slab('stone', (0, 0, 15.2), (14.6, 4, 1)); slab('pale', (0, -.2, 16.1), (15.4, 4.6, .8)); slab('pale', (0, -1.6, 1.2), (8.6, 1.6, 2.2), b=.1)
    rock('stone', (-.4, -2.3, 2.3), (6.6, .5, 1.3), 5, 16)  # the name is gone: one broad scar, no strokes that could be read


def spearhead():
    """a cracked bronze spearhead on the bottom of the well (secret W22, a false trail)"""
    hull('bronze', [(-.55, 0, .1), (.55, 0, .1), (0, -1.7, .12), (0, .3, .32), (0, -.1, 0)]); tube('bronze', [(0, .2, .15), (.1, 1.2, .15)], [.22, .3], 5); hull('bronze', [(.5, .6, .05), (1.1, .4, .05), (.8, 1.2, .2)])


MODELS = {
    'aisle': aisle, 'aisle_02': lambda: aisle(True), 'columns': columns, 'bay': bay, 'kingbay': kingbay, 'rib': rib, 'rib_02': rib2, 'gateway': gateway, 'gallery': gallery, 'loculi': loculi, 'knight': knight,
    'mourner': mourner, 'mourner_02': lambda: mourner(2), 'tomb': tomb, 'canopy': canopy, 'cortege': cortege, 'soulwell': soulwell, 'wellarch': wellarch, 'soulshrine': soulshrine,
    'skullwall': skullwalls, 'ossarch': ossarch, 'chandelier': chandelier, 'armory': armory, 'bier': biers, 'crownskull': crownskull, 'library': library, 'archive': archive, 'greatdoor': greatdoor,
    'candles': candlesgroup, 'brazier': brazier, 'banner': banner, 'oculus': oculus, 'floorstrip': floorstrip, 'floorstrip_02': floorstrip2, 'roundel': roundel, 'pavement': pavement, 'nameless': nameless, 'spearhead': spearhead,
}


def lin(h):
    v = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return [c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4 for c in v]


def export(name):
    pre = 'cave_crypt_' + (name if name[-1].isdigit() else name + '_01')
    bpy.ops.wm.read_factory_settings(use_empty=True); G.clear(); NOW[0] = name; MODELS[name](); total = big = 0
    lo, hi = Vector((1e9,) * 3), Vector((-1e9,) * 3)
    if name in CULL:
        parts = []
        for m, (V, F) in G.items():
            me = bpy.data.meshes.new('t'); me.from_pydata(V, [], [f for f, _ in F]); me.polygons.foreach_set('use_smooth', [s for _, s in F])
            b = bmesh.new(); b.from_mesh(me); bmesh.ops.recalc_face_normals(b, faces=b.faces); parts.append(b)
        cull(parts)
        for m, b in zip(list(G), parts):
            b.verts.index_update(); G[m] = ([v.co.copy() for v in b.verts if v.link_faces], []); ids = {v.index: i for i, v in enumerate(v for v in b.verts if v.link_faces)}
            G[m][1].extend((tuple(ids[v.index] for v in f.verts), f.smooth) for f in b.faces); b.free()
    for m, (V, F) in G.items():
        d = TINT.get(name, {}).get(m) or C[m]; me = bpy.data.meshes.new(pre); me.from_pydata(V, [], [f for f, _ in F])
        me.polygons.foreach_set('use_smooth', [s for _, s in F]); me.update()
        if m not in ('veil', 'beam', 'cloth') and name not in CULL:  # (culled: turned already) closed parts: normals outside
            b = bmesh.new(); b.from_mesh(me)
            if (name != 'soulwell' or m != 'soul') and m not in ('skullbone', 'underbone', 'pit'):
                bmesh.ops.recalc_face_normals(b, faces=b.faces)
            b.to_mesh(me); b.free()
        mt = bpy.data.materials.new(m); mt.use_nodes = True; p = mt.node_tree.nodes['Principled BSDF']; col = (*lin(d[0]), 1)
        p.inputs['Base Color'].default_value = col; p.inputs['Roughness'].default_value = .5 if m in ('iron', 'bronze') else .9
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
