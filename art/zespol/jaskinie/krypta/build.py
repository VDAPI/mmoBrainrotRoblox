"""Crypt of the Forgotten (duskwood_cave), team models v01: python3 build.py [name,name]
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
    'veil': ('#46D6C6', 'Neon', .9, .2), 'beam': ('#A9DDE6', 'Neon', .5, .035),
}
G = {}


# close colours share one mesh (at most 8 to a model): model -> {colour: the colour it is drawn with}
MERGE = {
    'library': {'pale': 'bone', 'dark': 'wood', 'stone': 'wood'}, 'column': {'dark': 'stone'}, 'gateway': {'void': 'dark'}, 'gallery': {'void': 'dark'},
    'loculi': {'void': 'dark', 'bone': 'pale'}, 'ossarch': {'void': 'dark', 'pale': 'bone'}, 'skullwall': {'void': 'dark', 'pale': 'bone'},
    'oculus': {'pale': 'stone'}, 'mourner_02': {'void': 'dark'}, 'bier': {'void': 'dark', 'pale': 'bone'}, 'armory': {'void': 'dark'}, 'cortege': {'void': 'dark'},
}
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


def arch(m, r0, r1, z, y0, y1, n=9, x=0, M=None, k=1.0, key=None):
    """a half ring of wedge stones with thin joints; k = height over half width; key = the key stone's colour"""
    for i in range(n):
        a, b = pi * i / n, pi * (i + 1) / n; g = .012; a += g; b -= g; mid = i == n // 2
        R, r, f = r1 + (.8 if mid else 0), r0, y0 - (.35 if mid else .12 * (i % 2))
        plate(key if mid and key else m, [(x + math.cos(t) * q, z + math.sin(t) * q * k) for t, q in ((a, r), (a, R), (b, R), (b, r))], f, y1, M)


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


def crown(m, c, r, h, n=7, M=None, ry=None, w=.3):
    """a ring with tines; closed blocks, no thin sheets"""
    ry = ry or r; q = at(*c); q = M @ q if M else q
    P = lambda a, z, k: (math.cos(a) * r * k, math.sin(a) * ry * k, z)
    k = 1 - w / r; N = n * 2
    V = [P(2 * pi * j / N, z, e) for z, e in ((0, 1), (h * .42, 1.05), (h * .42, k * 1.05), (0, k)) for j in range(N)]
    add(m, V, [(i * N + j, i * N + (j + 1) % N, (i + 1) % 4 * N + (j + 1) % N, (i + 1) % 4 * N + j) for i in range(4) for j in range(N)], False, q)
    for j in range(n):
        a = 2 * pi * j / n - pi / 2; d = pi / n * .62; H = h * (1 if j % 2 == 0 else .78)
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
        a = -3 * pi / 4 + pi / 2 * i; cyl(m, (math.cos(a) * r * .92, math.sin(a) * r * .92, r * 1.2), r * .42, h - r * 3.6, 6, None, q)
    lathe('pale', [(r * 1.15, h - r * 2.6), (r * 1.4, h - r * 2.35), (r * 1.15, h - r * 2.1), (r * 1.3, h - r * 1.7), (r * 2.0, h - r * .7)], n, q, False)
    slab('dark', (0, 0, h - r * .72), (r * 4.2, r * 4.2, r * .72), q, .1)


def column():
    """a pier of the hall, 34 high (scaled to the vault), a band with the sign and an iron ring"""
    shaft(0, 0, 0, 2.3, 34); lathe('dark', [(2.6, 14.4), (3.7, 14.6), (3.7, 16.4), (2.6, 16.6)], 8, None, False)
    for k in range(4):
        M = at(rz=90 * k); hull('pale', [(-.9, -3.5, 14.9), (.9, -3.5, 14.9), (0, -3.5, 16.6), (-.9, -3.95, 14.9), (.9, -3.95, 14.9), (0, -3.95, 16.6)], M)


def rib():
    """a transverse rib of a barrel vault, half span 45, crown 40 (the game's vault: h x (.52 + .48 sqrt(1 - t2))), with its wall piers"""
    n = 14; Z = lambda t: 40 * (.52 + .48 * math.sqrt(max(0, 1 - t * t)))
    P = [-.955 + 1.91 * i / n for i in range(n + 1)]
    for m, w, d0, d1 in (('stone', 1.5, -1.5, 2.2), ('pale', .8, 2.1, 3.0)):
        V = [(t * 45, y, Z(t) - d) for t in P for y, d in ((-w, d0), (w, d0), (w, d1), (-w, d1))]
        add(m, V, [(i * 4 + k, i * 4 + (k + 1) % 4, i * 4 + 4 + (k + 1) % 4, i * 4 + 4 + k) for i in range(n) for k in range(4)] + [(0, 1, 2, 3), (n * 4 + 3, n * 4 + 2, n * 4 + 1, n * 4)], False)
    for k in (-1, 1):
        x = k * 43.6; h = Z(.955) - 1
        slab('stone', (x, 0, -1), (4.6, 5.4, 4.2)); box('stone', (x, 0, h / 2), (2.8, 3.4, h)); slab('pale', (x, 0, h - 2.4), (4.4, 4.8, 1.2)); box('pale', (x, 0, 3.6), (3.4, 4.2, .8))
    hull('pale', [(-2, -2, 38), (2, -2, 38), (-2, 2, 38), (2, 2, 38), (0, 0, 35.2), (-1.4, 0, 36), (1.4, 0, 36)])


def gateway():
    """a royal doorway round a corridor (clear 21 x 22): wedge stones, piers, a cornice, the sign, two urns"""
    arch('stone', 10.4, 13.2, 11.5, -3, 2.5, 11, key='pale')
    for k in (-1, 1):
        for i in range(4):  # the jambs in blocks
            slab('stone' if i % 2 else 'dark', (k * (11.9 + .15 * (i % 2)), -.2, -1 + i * 3.12), (3 + .3 * (i % 2), 5.6, 3.05), b=.15)
        shaft(k * 16.6, -1.6, 0, 1.25, 25.2, n=6, thin=2); recess(k * 14.3, 3, 1.2, 14, -.6)
        q = at(k * 16.6, -1.6, 29.6); lathe('pale', [(.8, .2), (1.5, 1.8), (1.3, 2.6), (.7, 3), (.9, 3.4), (.05, 4.3)], 6, q)
    plate('stone', [(-13.4, 11.5), (-13, 14)] + [(math.cos(pi - pi * i / 8) * 13, 11.5 + math.sin(pi - pi * i / 8) * 13) for i in range(1, 4)] + [(-5, 25.2), (-15, 25.2), (-15, 11.5)], -.9, 2.4)
    plate('stone', [(13.4, 11.5), (15, 11.5), (15, 25.2), (5, 25.2)] + [(math.cos(pi * i / 8) * 13, 11.5 + math.sin(pi * i / 8) * 13) for i in (3, 2, 1)] + [(13, 14)], -.9, 2.4)
    slab('dark', (0, -.6, 25.2), (38, 6.4, 1.4)); slab('pale', (0, -.6, 26.6), (39.6, 7.4, 1.1)); slab('dark', (0, -1, 27.7), (36.4, 6.6, 1.7))
    plate('stone', [(-8, 29.4), (8, 29.4), (5.4, 34.6), (0, 36.4), (-5.4, 34.6)], -3.8, 2.2); sign('pale', (0, 32), 1.6, -4.4, -3.6)


def balustrade(x0, x1, y, z, M=None):
    n = max(2, int((x1 - x0) / 2.3)); box('pale', ((x0 + x1) / 2, y, z + 3.3), (x1 - x0, 1, .6), M); box('stone', ((x0 + x1) / 2, y, z + .2), (x1 - x0, .9, .4), M)
    for i in range(n):
        cyl('stone', (x0 + (x1 - x0) * (i + .5) / n, y, z + .4), .45, 2.7, 4, .28, M)


def gallery():
    """a wall in two storeys, 36 wide, 29 high: three deep arches with urns, over them a walk with a balustrade and a colonnade"""
    box('dark', (0, 0, 7), (36, 1.2, 16)); box('void', (0, -.1, 21.5), (36, 1, 14))
    for i in range(3):
        x = -11.6 + 11.6 * i; recess(x, 1.2, 7.4, 10.6, -.95); arch('pale', 3.7, 4.7, 8.1, -4.6, -.5, 5, x)
        slab('stone', (x, -3, 0), (4.4, 3, 2.6)); lathe('pale', [(.6, 2.6), (.9, 3), (1.7, 5), (1.45, 6.3), (.8, 6.9), (.05, 8.2)], 6, at(x, -3, 0))
        plate('stone', [(x - 5.8, 8.1)] + [(x + math.cos(pi - pi * j / 6) * 4.6, 8.1 + math.sin(pi - pi * j / 6) * 4.6) for j in range(4)] + [(x, 13.6), (x - 5.8, 13.6)], -4, -.5)
        plate('stone', [(x + 5.8, 13.6), (x, 13.6)] + [(x + math.cos(pi / 2 - pi * j / 6) * 4.6, 8.1 + math.sin(pi / 2 - pi * j / 6) * 4.6) for j in range(4)] + [(x + 5.8, 8.1)], -4, -.5)
    for i in range(4):
        x = -17.4 + 11.6 * i; slab('stone', (x, -2.6, -1), (2.4, 5, 9.6)); slab('pale', (x, -2.6, 7.4), (3, 5.6, .9)); box('stone', (x, -5, 5.7), (1.3, 1, 13.4))
        cyl('stone', (x, -4.4, 14.4), .9, 9.2, 6); slab('pale', (x, -4.4, 23), (2.6, 2.6, 1))
    slab('dark', (0, -2.9, 12.6), (37, 6.2, 1.0)); slab('pale', (0, -3.1, 13.5), (37.6, 7, .9))
    for i in range(3):
        x = -11.6 + 11.6 * i; balustrade(x - 4.8, x + 4.8, -5.4, 14.3); arch('stone', 4.7, 5.8, 23.6, -5, -3.6, 5, x, k=.62)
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
                recess(x, z, 5, 4.75, -.5, m='stone', n=4); sign('pale', (x, z + 2.3), .72 if k else .95, -.8, -.4)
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
    loft('stone', [(7.4, 0, .3, 4.7, 3.2, .05), (10.2, 0, .3, 4.1, 2.8, .05), (13, 0, .3, 3.1, 2.1, .02)], 14, M, smooth=False)  # the skirt of plates
    plate('pale', [(-1.5, 6.4), (0, 5.4), (1.5, 6.4), (1.3, 12.6), (-1.3, 12.6)], -3.2, -2.5, M @ at(rx=-3)); lathe('pale', [(3.15, 12.6), (3.4, 12.9), (3.4, 13.6), (3.1, 13.9)], 12, M @ at(0, .3, 0, s=(1.02, .72, 1)), False)
    loft('stone', [(13.5, 0, .3, 3.0, 2.1), (15.6, 0, .1, 3.7, 2.7), (18, 0, 0, 4.3, 2.9), (20, 0, .3, 3.7, 2.3), (21, 0, .3, 2.0, 1.6)], 10, M)
    hull('pale', [(-2.6, -2.4, 18.6), (2.6, -2.4, 18.6), (0, -3.5, 17.6), (-1.7, -2.5, 15.4), (1.7, -2.5, 15.4), (-2, -1.6, 19.8), (2, -1.6, 19.8)], M)  # breast plate
    for k in (-1, 1):
        for r, z, m in ((2.75, 18.7, 'stone'), (2.3, 19.9, 'pale'), (1.6, 21.0, 'stone')):  # three lames of the pauldron
            loft(m, [(z - 1.7, k * 4.6, .1, r * 1.1, r * 1.12), (z - .7, k * 4.55, .1, r * 1.03, r * 1.06), (z + .35, k * 4.4, .1, r * .55, r * .6)], 8, M @ at(0, 0, 0, ry=-k * 8), smooth=False)
        tube('stone', [(k * 5, 0, 18), (k * 5.7, -1.4, 13.9)], [1.25, 1.1], 8, M=M); rock('pale', (k * 5.75, -1.5, 13.7), (1.35, 1.45, 1.35), 3, 14, M)
        tube('stone', [(k * 5.6, -1.7, 13.6), (k * 3.4, -4.4, 13.5), (k * 1.7, -5.3, 13.6)], [1.05, 1.0, .95], 8, M=M); tube('pale', [(k * 3.7, -4.1, 13.45), (k * 2.3, -5.1, 13.6)], [1.5, 1.1], 8, M=M)
        hull('stone', [(k * a, b, c) for a, b, c in ((2.4, -4.6, 14.4), (2.4, -6.3, 14.2), (.1, -4.8, 14.5), (.1, -6.5, 14.2), (2.2, -6.5, 12.7), (.2, -6.7, 12.8), (2.2, -4.7, 13.2), (.3, -4.7, 13.2))], M)  # the hands on the rim
    shield(M @ at(0, -5.5, 0, rx=3)); helm(M @ at(0, -.2, 20.4, rx=-13))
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


def helm(M):
    """a closed helm, 4.6 high, with one slit, and the crown"""
    loft('stone', [(-.6, 0, .2, 2.3, 2.0), (.5, 0, .1, 1.75, 1.75), (1.4, 0, -.1, 1.95, 2.2), (3.0, 0, -.1, 2.0, 2.3), (4.3, 0, .05, 1.65, 1.8), (5.1, 0, .1, .5, .6)], 10, M, smooth=False)
    hull('pale', [(-1.75, -1.35, 2.3), (1.75, -1.35, 2.3), (0, -2.95, 2.0), (-1.3, -1.5, .5), (1.3, -1.5, .5), (0, -2.5, .1)], M)
    for k in (-1, 1):
        plate('soul', sorted([(k * .12, 2.42), (k * 1.55, 2.62), (k * 1.6, 3.0), (k * .12, 2.8)], key=lambda p: math.atan2(p[1] - 2.7, p[0] - k * .8)), -2.5, -1.2, M)
    hull('stone', [(-1.95, -1.4, 3.1), (1.95, -1.4, 3.1), (0, -2.75, 2.95), (-1.8, -1.2, 3.8), (1.8, -1.2, 3.8), (0, -2.3, 3.7)], M)
    crown('pale', (0, 0, 3.5), 2.15, 2.5, 7, M, 2.35, .4)


def mourner(kind=1, M=None, base=True):
    """a hooded stone figure, 15 high; 1: holds a lantern (warm), 2: holds an urn, 0: a bearer, arms up at its shoulders"""
    M = M or at()
    if base:
        slab('dark', (0, 0, -1), (7, 6.4, 2.2), M, .35); slab('pale', (0, 0, 1.2), (6, 5.4, .6), M); M = M @ at(0, 0, 1.7)
    loft('stone', [(0, 0, .2, 2.75, 2.3, .09), (3.4, 0, .1, 2.25, 1.9, .08), (7, 0, .1, 1.85, 1.6, .05), (9.4, 0, .15, 2.2, 1.6, .02), (10.8, 0, .2, 1.4, 1.25)], 14, M, smooth=False)
    H = M @ at(0, -.15, 10.4, rx=-14)
    loft('stone', [(-.6, 0, .35, 1.7, 1.6), (.9, 0, .15, 1.55, 1.65), (2.3, 0, .1, 1.2, 1.35), (3.3, 0, .5, .35, .5)], 9, H, smooth=False)
    hull('void', [(-.85, -1.4, .1), (.85, -1.4, .1), (-.8, -1.55, 1.5), (.8, -1.55, 1.5), (0, -1.5, 2.2), (0, -.6, 1)], H)
    for a, b in (((-1.35, -1.1, -.3), (-1.1, -1.55, 1.7)), ((-1.1, -1.55, 1.7), (0, -1.75, 2.7)), ((1.35, -1.1, -.3), (1.1, -1.55, 1.7)), ((1.1, -1.55, 1.7), (0, -1.75, 2.7))):
        tube('stone', [a, b], .42, 4, False, H)
    for k in (-1, 1):
        if kind == 0:
            tube('stone', [(k * 1.9, 0, 9.3), (k * 3.0, -.4, 8.0), (k * 2.6, -.8, 10.9)], [1, .95, .55], 6, M=M)
        else:  # wide sleeves meeting before the chest
            tube('stone', [(k * 1.9, 0, 9.3), (k * 2.3, -1.2, 7), (k * .7, -2.5, 6.6)], [.95, 1.1, .75], 7, M=M); hull('pale', [(k * 1.2, -2.2, 7.1), (k * 1.6, -2.4, 4.9), (k * 1.0, -1.6, 6.4), (k * .3, -2.8, 6.8), (k * .9, -2.7, 6)], M)
    if kind == 1:
        q = M @ at(0, -3.2, 3.4); lathe('iron', [(.9, 0), (1.05, .25), (.9, .3)], 6, q, False); cyl('flame', (0, 0, .3), .62, 1.7, 6, .7, q); lathe('iron', [(1.05, 2.0), (.95, 2.3), (.1, 3.1)], 6, q, False)
        for i in range(6):
            a = 2 * pi * i / 6; tube('iron', [(math.cos(a) * .88, math.sin(a) * .88, .2), (math.cos(a) * .88, math.sin(a) * .88, 2.1)], .09, 3, False, q, False)
    if kind == 2:
        lathe('pale', [(.5, 0), (1.2, 1.2), (1.0, 2.0), (.5, 2.3), (.75, 2.6), (.05, 3.2)], 8, M @ at(0, -2.8, 5.8))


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
    """the founder: a dais, four piers, a stone canopy with the great crown, under it his tomb; candles on the steps (26 wide, 30 high)"""
    for i, (w, d) in enumerate(((27, 25), (23.4, 21.4), (20, 18))):
        slab(('dark', 'stone', 'dark')[i], (0, 0, -1 + i * 1.0 + (0 if i else -.4)), (w, d, 1.95 + (0 if i else .4)), b=.2)
    chest(13.6, 6.4, 4.4, at(0, 0, 2.6)); king(at(0, 0, 8.6, s=1.18))
    for x in (-1, 1):
        for y in (-1, 1):
            shaft(x * 8.6, y * 7.4, 2.6, 1.05, 14.6)
    for y, r in ((-7.4, 0), (7.4, 0)):
        arch('stone', 6.6, 8.2, 16.2, y - 1.1, y + 1.1, 9, key='pale', k=.72)
    for x in (-1, 1):
        arch('stone', 5.4, 7, 16.2, -1.1, 1.1, 7, M=at(x * 8.6, 0, 0, rz=90), key='pale', k=.72)
    for x in (-1, 1):
        for y in (-1, 1):
            slab('stone', (x * 8.6, y * 7.4, 17), (3.2, 3.2, 5.4), b=.1); hull('pale', [(x * 8.6 + a, y * 7.4 + b, 22.2) for a in (-1.3, 1.3) for b in (-1.3, 1.3)] + [(x * 8.6, y * 7.4, 27.4)])
    slab('dark', (0, 0, 22), (22, 19.6, 1.2)); slab('pale', (0, 0, 23.1), (22.8, 20.4, .8))
    n = 8; lathe('stone', [(8.4, 23.8), (7.4, 25), (4.2, 26.3), (3.9, 27.2)], n, at(rz=22.5, s=(1.12, 1, 1)), False); crown('pale', (0, 0, 26.6), 4.6, 5, 7, None, 4.6, .7)
    for x, y, k in ((-10.4, -11.2, 7), (10.2, -11.4, 5), (-4.6, -9.6, 3), (5, -9.4, 4)):
        candles((x, y, 1 if abs(y) < 10.8 else .0), k, 1.7, int(x * 7 + 90), (1.4, 3.4), k=1.35)


def cortege():
    """the stone cortege: six hooded bearers carry a sleeping king on their shoulders under a great crown on four posts (37 wide, 28 high)"""
    slab('dark', (0, 0, -1), (37, 19, 2.2), b=.4); slab('stone', (0, 0, 1.2), (34.6, 16.8, 1.2), b=.4); slab('pale', (0, 0, 2.4), (35.2, 17.4, .5))
    for i in range(3):
        for k in (-1, 1):
            mourner(0, at(-11.2 + 11.2 * i, k * 5.4, 2.8, rz=90 + (4 if i == 1 else -3), s=.96), False)
    for k in (-1, 1):  # the poles on the inner shoulders
        box('dark', (0, k * 3.4, 12.9), (33, 1.2, 1.3)); [slab('pale', (x * 16.6, k * 3.4, 11.9), (1.2, 1.9, 2)) for x in (-1, 1)]
    q = at(0, 0, 13.5, rz=90); slab('stone', (0, 0, 0), (7.6, 21, 1.1), q); slab('pale', (0, 0, 1), (6.8, 19.6, .8), q); king(q @ at(0, 0, 1.7, s=1.55))
    n = 16; Z = lambda i: 14.9 - (1.5, .7, 2.3, .9)[i % 4]  # the pall's torn hem, over the hoods
    for k in (-1, 1):
        V = [(-10 + 20 * i / n, k * 3.95, 14.9) for i in range(n + 1)] + [(-10 + 20 * i / n, k * (4.1 + .2 * (i % 2)), Z(i)) for i in range(n + 1)]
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
        t = (i + .6) / 15; a = i * 2.4 + 1; d = 7.4 - 3 * t + r.uniform(-.6, 1.2); z = 2 + 38 * t; s = r.uniform(.5, .85)
        P = [(math.cos(a - .17 * j) * (d + .1 * j), math.sin(a - .17 * j) * (d + .1 * j), z - .55 * j * s) for j in range(6)]
        tube('wisp', P, [s * .55, s, s * .8, s * .5, s * .28, .03], 6)
    lathe('veil', [(4.4, 0), (3.2, 8), (2.2, 20), (1.8, 32), (2.4, 44)], 12, None, True)


def wellarch():
    """a great arch before the apse: two piers with hooded figures bowing to the well, wedge stones, the sign (clear 25 x 23)"""
    arch('stone', 13, 16, 11, -2, 2, 13, key='pale', k=.86)
    for k in (-1, 1):
        for i in range(4):
            slab('stone' if i % 2 else 'dark', (k * 14.8, 0, -1 + i * 3), (4 + .3 * (i % 2), 5, 2.95), b=.15)
        slab('pale', (k * 14.8, 0, 10.6), (5.2, 6, .9))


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


def ossarch():
    """a doorway of the ossuary: piers and a round arch laid with skulls (clear 21 x 21)"""
    for k in (-1, 1):
        slab('dark', (k * 13, 0, -1), (5.4, 5.4, 2.6)); slab('stone', (k * 13, .3, 1), (4.2, 3.8, 11), b=.1); slab('pale', (k * 13, 0, 11.6), (5.4, 5, 1))
        for i in range(5):
            skull((k * 13 + (-1) ** i * .8, -1.5, 1.7 + i * 2), 1.5, 8 * (-1) ** i, lite=True)
    arch('stone', 10.6, 12.2, 12, -1.2, 2.2, 13); arch('dark', 14.4, 15.4, 12, -1.6, 2.2, 13, key='pale')
    n = 15
    for i in range(n):
        a = pi * (i + .5) / n; skull((math.cos(a) * 13.3, -.7, 12 + math.sin(a) * 13.3 - .9), 1.55 if i != n // 2 else 2.3, 0, lite=True)


def chandelier():
    """hangs over the ossuary: three rings of bones and skulls with candles, chains to the vault (24 wide, z 15.5..35)"""
    for r, z, n in ((11.5, 17.6, 12), (7.4, 22, 8), (3.6, 26, 5)):
        P = [(math.cos(2 * pi * j / 24) * r, math.sin(2 * pi * j / 24) * r, z) for j in range(25)]
        tube('iron', P, .4, 4, False, caps=False)
        for i in range(n):
            a = 2 * pi * i / n; q = at(math.cos(a) * r, math.sin(a) * r, z, rz=math.degrees(a) + 90)
            skull((0, 0, -2.2), 1.25, 0, q); candle((0, 0, .2), 1.5, .34, q)
            b = a + pi / n; m = lambda d, h: (math.cos(b) * d, math.sin(b) * d, z + h)
            tube('bone', [m(r - 1.5, .3), m(r + 1.7, .5)], [.3, .3], 5); [ball('bone', m(r + 1.8, .5 + e), .45, 4, 2) for e in (-.25, .25)]
    for i in range(6):
        a = 2 * pi * i / 6; c, s = math.cos(a), math.sin(a); tube('iron', [(c * 11.5, s * 11.5, 17.6), (c * 7.4, s * 7.4, 22), (c * 3.6, s * 3.6, 26), (0, 0, 31)], .16, 3, False)
    tube('iron', [(0, 0, 21), (0, 0, 37)], .3, 5); skull((0, -.1, 19), 2.2)


# ----------------------------------------------------------------------------------- barracks, sanctum, small things
def armory():
    """the dead garrison's wall, 36 wide, 24 high: a giant shield of the house under an arch, racks of spears, shields, helms on a shelf"""
    slab('dark', (0, .6, -1), (37, 5, 2.4)); box('dark', (0, 1.6, 11), (35, 1.6, 21)); arch('stone', 8, 9.8, 11.6, -1.8, 1, 9, key='pale'); recess(0, 1.4, 16, 18.2, .3)
    for k in (-1, 1):
        slab('stone', (k * 8.9, -.3, 1), (1.9, 3, 10.7), b=.1); slab('stone', (k * 17, -.2, 0), (2.6, 4, 21.4), b=.15)
        box('wood', (k * 13, -1.2, 8.6), (6, .5, .5)); box('wood', (k * 13, -1.4, 2.4), (6, 1.6, .6)); slab('pale', (k * 13, -.6, 13), (6.2, 3, .6), b=.1)
        for i in range(4):  # spears upright in the rack
            x = k * 13 - 2.1 + 1.4 * i; h = 11.6 + .5 * (i % 2); tube('wood', [(x, -1.7, 1.4), (x, -1.2, h)], .16, 4, False); hull('iron', [(x - .42, -1.2, h + .3), (x + .42, -1.2, h + .3), (x, -1.2, h + 2), (x, -1.4, h + .4), (x, -1, h + .4), (x, -1.2, h - .3)])
        for i in range(2):
            helm(at(k * 13 - 1.6 + 3.2 * i, -.7, 13.9, s=.62, rz=(-1) ** i * 9))
        shield(at(k * 5.2, -3.4, .6, rx=-14, rz=k * 12, s=.62))
    shield(at(0, -1.2, 2, s=1.2)); slab('stone', (0, 0, 21.2), (37, 4.8, 1.3)); slab('pale', (0, -.2, 22.4), (37.8, 5.4, .9))


def bier():
    """a stone bed of the garrison with a skeleton at rest, shield at his feet (11 long, foot to the front)"""
    slab('dark', (0, 0, -1), (6.4, 12.4, 2), b=.3); slab('stone', (0, 0, 1), (5, 11, 2)); slab('pale', (0, 0, 3), (5.8, 11.8, .6)); skull((0, 4.2, 3.7), 1.1, 0, at(0, 0, 0))
    z = 3.95; tube('bone', [(0, 3.4, z), (0, -.4, z)], .2, 4)
    for i in range(4):
        y = 2.8 - i * .62; w = .95 - .1 * i; tube('bone', [(-w, y, z - .3), (-w * .7, y, z + .2), (0, y, z + .35), (w * .7, y, z + .2), (w, y, z - .3)], .12, 3, False)
    hull('bone', [(-.9, -.2, z), (.9, -.2, z), (-.5, -1, z), (.5, -1, z), (0, -.5, z + .45)])
    for k in (-1, 1):
        tube('bone', [(k * .5, -.8, z), (k * .62, -2.8, z + .2), (k * .6, -4.8, z)], [.2, .16, .16], 4); tube('bone', [(k * 1.35, 2.9, z), (k * 1.5, 1.2, z), (k * .4, .4, z + .5)], .14, 4)
    shield(at(0, -6.9, .2, rx=-9, s=.42))


def crownskull():
    """the crowned skull, 24 wide, 27 high, breaking out of the wall under an arch: cold fire in its eyes, a bowl of it between the teeth"""
    slab('dark', (0, 1, -1), (30, 9, 2.6), b=.4); box('dark', (0, 4.4, 13), (27, 2, 25))
    L = lambda m, P, M=None: hull(m, [(k * x, y, z) for x, y, z in P for k in (-1, 1)], M)
    L('bone', [(0, 5, 21), (4, 4, 21.4), (7.6, 4, 18), (8.4, 4, 13), (3.4, -.6, 21), (6.4, -1.2, 18), (7, -2.2, 14.8), (3, -3.4, 18.4), (3.4, -4.2, 15.4), (6, 2, 9)])
    for k in (-1, 1):  # brows, cheeks
        hull('bone', [(k * x, y, z) for x, y, z in ((.8, -5, 15.6), (4, -5.2, 16.8), (7.4, -3, 16), (7.6, -1.6, 14.4), (4, -4.6, 15), (.9, -4.4, 14.4), (4, -2, 17.6))])
        hull('bone', [(k * x, y, z) for x, y, z in ((2.6, -5, 9.6), (6.6, -3.6, 10.6), (7.8, -1, 12), (7, -2.6, 8.6), (3, -4.6, 7.6), (5.4, 0, 9), (3.2, -3, 10.6))])
        hull('void', [(k * x, y, z) for x, y, z in ((1.4, -3.6, 14.8), (6.2, -2.8, 14.9), (6.5, -2.4, 11.4), (1.6, -3.4, 11), (4, 0, 13), (4, -3.9, 10.4))])
        hull('soul', [(k * x, y, z) for x, y, z in ((2.6, -4.2, 12), (5, -3.8, 12.1), (3.9, -4.5, 11.2), (3.5, -4.2, 13.4), (4.6, -3.7, 14.3), (3.8, -3.2, 12.4))])
        hull('void', [(k * x, y, z) for x, y, z in ((.15, -5.5, 12), (.25, -5.3, 9.3), (1.3, -5.1, 9.2), (.6, -4, 11))])
    hull('bone', [(x, y, z) for x, y, z in ((-.7, -5, 14.8), (.7, -5, 14.8), (-1.5, -4.9, 9.2), (1.5, -4.9, 9.2), (0, -5.2, 12.2), (-1.4, -2, 12), (1.4, -2, 12))])
    L('bone', [(3.6, -4.6, 9), (3.2, -5, 7.4), (4.8, -1, 9), (4.2, -1, 7.2)]); L('void', [(3.2, -4, 7.6), (3, -4, 4), (4, 1, 7.6), (4, 1, 4)])
    L('bone', [(5.8, -.6, 7.8), (5.4, -2.6, 3.6), (3.6, -5.2, 3.8), (2.6, -5.4, .6), (4.6, -2, .4), (5, 1, 3)] + [(5.8, 1, 7)] if 0 else [(3.6, -5.2, 3.9), (2.8, -5.6, .4), (5.6, -2, 3.9), (4.8, -1.6, .2), (5.4, 1, 3.6)])
    for k in (-1, 1):
        hull('bone', [(k * x, y, z) for x, y, z in ((5.2, -1.6, 9), (6.2, -.6, 9), (4.6, -2.4, 3.4), (5.8, -1, 3.4), (6, 1.4, 9), (5.6, 1.4, 3.4))])
    for i in range(8):
        x = -2.9 + .83 * i; y = -4.75 + .05 * x * x
        slab('bone', (x, y, 5.9), (.72, .7, 1.7), b=.08); 
        if i not in (2, 5): slab('bone', (x, y - .1, 3.6), (.72, .7, 1.5 if i % 2 else 1.2), b=.08)
    crown('pale', (0, 1.8, 19.4), 8.2, 8.4, 9, None, 6.8, 1.2)
    for x in (-1, 1):  # bowls of cold fire on the step
        lathe('iron', [(.9, 1.4), (.5, 3.2), (1.9, 4.6), (2.1, 5.2), (1.7, 5.2), (.1, 4.6)], 8, at(x * 11.6, -3, 0), False)
        for i, (a, h) in enumerate(((0, 3.6), (2, 2.6), (4.2, 2.2))):
            tube('soul', [(x * 11.6 + math.cos(a) * .6, -3 + math.sin(a) * .6, 4.8), (x * 11.6 + math.cos(a) * .95, -3 + math.sin(a) * .95, 5 + h * .4), (x * 11.6 + math.cos(a + 1) * .4, -3 + math.sin(a + 1) * .4, 5 + h)], [.55, .75, .03], 5, False)


def library():
    """the necromancer's shelves, 26 wide, 17 high: books, jars of soul light, skulls; a desk with an open book and candles"""
    r = random.Random(6); box('wood', (0, 1.6, 8), (26, .8, 17)); 
    for x in (-13, -4.4, 4.4, 13):
        box('wood', (x, .2, 8), (.8, 3.6, 17))
    for z in (.4, 4.4, 8.4, 12.4, 16.6):
        box('wood', (0, .1, z), (26.4, 3.8, .5))
    for i, z in enumerate((.7, 4.7, 8.7, 12.7)):
        for c in range(3):
            x = -12.4 + 8.8 * c; e = x + 7.8; k = (i * 3 + c) % 4
            if k == 1:
                skull((x + 1.6, -.4, z), 1.3, 10); cyl('soul', (x + 4, -.2, z), .8, 2, 7); cyl('iron', (x + 4, -.2, z + 2), .9, .4, 7); cyl('soul', (x + 6.2, 0, z), .6, 1.4, 7); cyl('iron', (x + 6.2, 0, z + 1.4), .7, .3, 7)
            else:
                while x < e - (2.4 if k == 2 else .6):
                    w = r.uniform(.45, .95); h = r.uniform(2.1, 3.2); box(r.choice(('cloth', 'cloth', 'wood', 'dark')), (x + w / 2, -.3 + r.uniform(-.2, .1), z + h / 2), (w * .92, 2.3, h)); x += w
                if k == 2:
                    lathe('pale', [(.5, 0), (.9, 1), (.6, 1.9), (.8, 2.3)], 7, at(e - 1.2, -.3, z))
    D = at(20.5, 4.4, 0, rz=-24); slab('dark', (0, -8, -1), (10, 5, 4.4), D); slab('wood', (0, -8, 3.4), (11.4, 6, .7), D)
    for k in (-1, 1):
        q = D @ at(0, -8.2, 4.2, ry=-k * 9); box('bone', (k * 1.6, 0, .25), (3.1, 3.8, .4), q)
    candles((-4.4, -7.4, 4.1), 6, 1.1, 5, (.9, 2.4), D, 1.2); skull((4.4, -7.6, 4.1), 1.3, -20, D)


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
    """a carved ring in the vault (z 47..50) and the cold shaft of light under it"""
    lathe('stone', [(8, 51), (9.6, 49.2), (9.6, 47.6), (8.4, 46.8), (7, 47.2), (7, 51)], 16, None, False); lathe('pale', [(9.9, 48.8), (10.2, 48.4), (9.9, 48)], 16, None, False)
    cyl('wisp', (0, 0, 49.4), 7.1, .3, 16); lathe('beam', [(6.8, 49.2), (12.5, .2)], 20, None, True); lathe('beam', [(4, 49.2), (7.5, .2)], 16, None, True)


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
    """the empty place (secret W22): a taller niche than all, bare inside, its name chiselled off but for the last strokes (14 wide, 17 high)"""
    slab('dark', (0, .4, -1), (14.6, 5, 2.4)); recess(0, 1.4, 8, 12.4, .2); arch('pale', 4, 5.2, 9.8, -1.6, 1, 7); box('dark', (0, 1.6, 8), (13, 1.4, 16))
    for k in (-1, 1):
        slab('stone', (k * 5.6, -.2, 1), (2.8, 3.2, 14.4), b=.12)
    slab('stone', (0, 0, 15.2), (14.6, 4, 1)); slab('pale', (0, -.2, 16.1), (15.4, 4.6, .8)); slab('pale', (0, -1.6, 1.2), (8.6, 1.6, 2.2), b=.1); r = random.Random(1)
    for i in range(9):
        rock('stone', (-3.6 + i * .62, -2.42, 2.3 + r.uniform(-.2, .2)), (.42, .14, .42), i, 8)
    for i, (x, h) in enumerate(((2.35, .9), (2.8, .7), (3.2, .9), (3.65, .6))):
        box('void', (x, -2.42, 2.3), (.13, .12, h), rot=(0, 0 if i % 2 else 14, 0))


def spearhead():
    """a cracked bronze spearhead on the bottom of the well (secret W22, a false trail)"""
    hull('bronze', [(-.55, 0, .1), (.55, 0, .1), (0, -1.7, .12), (0, .3, .32), (0, -.1, 0)]); tube('bronze', [(0, .2, .15), (.1, 1.2, .15)], [.22, .3], 5); hull('bronze', [(.5, .6, .05), (1.1, .4, .05), (.8, 1.2, .2)])


MODELS = {
    'column': column, 'rib': rib, 'gateway': gateway, 'gallery': gallery, 'loculi': loculi, 'knight': knight, 'knight_02': lambda: knight(True),
    'mourner': mourner, 'mourner_02': lambda: mourner(2), 'tomb': tomb, 'canopy': canopy, 'cortege': cortege, 'soulwell': soulwell, 'wellarch': wellarch,
    'skullwall': skullwall, 'ossarch': ossarch, 'chandelier': chandelier, 'armory': armory, 'bier': bier, 'crownskull': crownskull, 'library': library,
    'candles': candlesgroup, 'brazier': brazier, 'banner': banner, 'oculus': oculus, 'floorstrip': floorstrip, 'roundel': roundel, 'nameless': nameless, 'spearhead': spearhead,
}


def lin(h):
    v = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return [c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4 for c in v]


def export(name):
    pre = 'cave_crypt_' + (name if name[-1].isdigit() else name + '_01')
    bpy.ops.wm.read_factory_settings(use_empty=True); G.clear(); NOW[0] = name; MODELS[name](); total = big = 0
    lo, hi = Vector((1e9,) * 3), Vector((-1e9,) * 3)
    for m, (V, F) in G.items():
        d = C[m]; me = bpy.data.meshes.new(pre); me.from_pydata(V, [], [f for f, _ in F])
        me.polygons.foreach_set('use_smooth', [s for _, s in F]); me.update()
        if m not in ('veil', 'beam', 'cloth'):  # closed parts: normals outside
            b = bmesh.new(); b.from_mesh(me)
            if name != 'soulwell' or m != 'soul':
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
