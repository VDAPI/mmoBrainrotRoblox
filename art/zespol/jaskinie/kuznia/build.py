"""Forge of the Deep (ashen_cave), team models: python3 build.py [name,name]
1 unit = 1 stud, Z up, front = -Y (to the room), origin = floor in the middle of the foot. One mesh per colour:
cave_forge_<name>_<part>__<Roblox material>. The sign of the old smiths: an anvil under a drop of metal."""
import math, os, random, sys
import bpy, bmesh
from mathutils import Vector, Matrix
HERE = os.path.dirname(os.path.abspath(__file__))
pi = math.pi
# colour: hex, Roblox material, glow (Neon)
C = {
    'stone': ('#676D77', 'Slate'), 'pale': ('#868B92', 'Slate'), 'hewn': ('#43474F', 'Slate'), 'back': ('#565C67', 'Slate'), 'dark': ('#3E424B', 'Basalt'), 'soot': ('#24262B', 'Basalt'), 'void': ('#14161B', 'SmoothPlastic'),
    'brass': ('#86673A', 'Metal'), 'brass_d': ('#54412A', 'CorrodedMetal'), 'iron': ('#2B2E35', 'Metal'), 'steel': ('#747B87', 'Metal'), 'wood': ('#6A5240', 'Wood'),
    'bowl': ('#3A2E20', 'Metal'), 'bowl_d': ('#282219', 'Metal'),  # the braziers' brass: it stands under its own lamp, lighter it burns out
    'timber': ('#A58560', 'Wood'),
    'rune': ('#6FB8FF', 'Neon', .5),  # only the print of the spearhead on the First Smith's anvil (W23)
    # (the preview shows every glow twice as strong: exposure + 1; .5 here = the plain colour there and in the game's Neon)
    'ember': ('#F0601A', 'Neon', .5), 'hot': ('#FF8A2E', 'Neon', .5), 'heat': ('#FFB866', 'Neon', .58), 'melt': ('#E5A233', 'Neon', .5), 'crust': ('#C4691B', 'Neon', .5),  # heat: the game turns it nearly white; melt: yellow metal (red under .9, so Util/CaveModels leaves it alone)
}
MERGE = {  # close colours share one mesh: model -> {colour: the colour it is drawn with}
    'atlant': {'void': 'dark'}, 'kneeler': {'void': 'dark', 'iron': 'dark'}, 'face': {'void': 'dark'}, 'pier': {'dark': 'stone'}, 'pillar': {'stone': 'dark', 'brass_d': 'dark'}, 'gateway': {'dark': 'stone'},
    'brazier': {'iron': 'dark', 'ember': 'hot', 'brass': 'bowl', 'brass_d': 'bowl_d'}, 'colossus': {'void': 'dark'}, 'ruin': {'iron': 'dark'}, 'cleft': {'stone': 'dark', 'hot': 'ember'}, 'hearth': {'iron': 'dark', 'steel': 'stone', 'hot': 'ember'}, 'armor': {'wood': 'dark', 'void': 'dark', 'stone': 'back'},
    'shieldwall': {'dark': 'stone', 'iron': 'stone'}, 'runner': {}, 'moulds': {'dark': 'stone', 'steel': 'stone', 'ember': 'hot'}, 'ingots': {'wood': 'steel'}, 'golem': {'void': 'soot', 'iron': 'soot', 'dark': 'soot', 'stone': 'hewn', 'ember': 'hot'}, 'mould': {'iron': 'dark', 'ember': 'hot'},
    'furnace': {'iron': 'dark', 'ember': 'hot'}, 'bossframe': {'stone': 'dark'}, 'doors': {'dark': 'iron'}, 'bellows': {'iron': 'brass'}, 
    'atlantb': {'void': 'dark', 'pale': 'stone'}, 'vaultb': {}, 'gatewayb': {'dark': 'stone'}, 'armorb': {'wood': 'dark', 'void': 'dark', 'stone': 'back'}, 'armorx': {'wood': 'dark', 'void': 'dark', 'stone': 'back'},
    'gantry': {'iron': 'dark', 'stone': 'dark'}, 'armcart': {'iron': 'dark', 'brass': 'timber', 'stone': 'hewn'}, 'castfloor': {'brass': 'iron', 'dark': 'iron'}, 'heartcore': {'ember': 'hot'},
    'firstanvil': {'stone': 'dark'}, 'tiltpot': {'stone': 'dark', 'ember': 'hot', 'void': 'dark', 'brass_d': 'brass'}, 'basin': {'dark': 'stone'}, 'hammers': {'wood': 'brass'},
}
G = {}
NOW = ['']
SH = [None]  # an extra move of everything drawn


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


def crag(m, c, s, seed, M=None, rot=(0, 0, 0), j=.13, b=.2):
    """a rough hewn plate of basalt: a box with every corner moved and cut, no two alike; c = its middle"""
    r = random.Random(seed); q = at(*c, rz=rot[2], rx=rot[0], ry=rot[1]); P = []
    for i in (-1, 1):
        for k in (-1, 1):
            for l in (-1, 1):
                v = [d * a * (.5 - r.uniform(0, j)) for d, a in zip((i, k, l), s)]
                for e in range(3):
                    if r.random() < .8:
                        w = list(v); w[e] -= (i, k, l)[e] * s[e] * r.uniform(.4, 1) * b; P.append(w)
    hull(m, P, M @ q if M else q)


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

def limb(m, path, rad, n=7, M=None):
    tube(m, path, rad, n, False, M)


def hoop(m, r, z0, z1, n, M=None, t=.5, r1=None, sx=1, sy=1):
    """a closed band round Z; r at z0, r1 at z1, t thick"""
    r1 = r if r1 is None else r1
    lathe(m, [(r - .2, z0), (r + t, z0), (r1 + t, z1), (r1 - .2, z1)], n, (M or at()) @ Matrix.Diagonal((sx, sy, 1, 1)), False)


def chain(m, a, b, sag=0, size=1.6, M=None, w=.32):
    """links from a to b, every second turned; sag studs in the middle"""
    a, b = Vector(a), Vector(b); L = (b - a).length + sag * .9; n = max(2, round(L / (size * 1.35)))
    P = lambda t: a.lerp(b, t) - Vector((0, 0, 4 * sag * t * (1 - t)))
    for i in range(n):
        p, q = P(i / n), P((i + 1) / n); c = (p + q) / 2; R = (q - p).to_track_quat('Z', 'Y').to_matrix().to_4x4()
        T = Matrix.Translation(c) @ R @ at(rz=90 * (i % 2)); h, k = (q - p).length / 2 + size * .22, size * .42
        o = [(-k, -h * .55), (0, -h), (k, -h * .55), (k, h * .55), (0, h), (-k, h * .55)]; V = []
        for x, z in o:
            f = 1 - w / max(.01, math.hypot(x, z)) * 1.5
            V += [(x, -w, z), (x, w, z), (x * f, w, z * f), (x * f, -w, z * f)]
        F = [(j * 4 + e, (j + 1) % 6 * 4 + e, (j + 1) % 6 * 4 + (e + 1) % 4, j * 4 + (e + 1) % 4) for j in range(6) for e in range(4)]
        add(m, V, F, False, M @ T if M else T)


def sign(m, c, s, y0, y1, M=None, drop='brass'):
    """the smiths' sign: an anvil and over it a drop of metal (drawn in x, z round c)"""
    f = lambda pts: [(c[0] + x * s, c[1] + z * s) for x, z in pts]
    for pts in ([(-1.7, .3), (-.7, -.3), (1.05, -.3), (1.05, .3)], [(-.5, -.3), (-.28, -.75), (.42, -.75), (.64, -.3)][::1], [(-.8, -1.25), (.95, -1.25), (.42, -.75), (-.28, -.75)]):
        if pts[0][1] > pts[1][1] and pts[0][0] == -.5:
            pts = [(-.28, -.75), (.42, -.75), (.64, -.3), (-.5, -.3)]
        plate(m, f(pts), y0, y1, M)
    plate(drop, f([(.1, .62), (.5, 1.0), (.1, 1.85), (-.3, 1.0)]), y0 - .02, y1, M)


def band(r, z, h, n, M=None, t=.42, r1=None, k=8):
    """an old band of brass: a dark, pitted strap between two rims worn bright, with rivets"""
    r1 = r if r1 is None else r1; e = h * .2
    hoop('brass_d', r, z + e * .5, z + h - e * .5, n, M, t * .7, r1); hoop('brass', r, z, z + e, n, M, t, r); hoop('brass', r1, z + h - e, z + h, n, M, t, r1)
    rivets('brass', (r + r1) / 2 * math.cos(pi / n) + t * .7, z + h / 2, k, M, h * .16)


def rivets(m, r, z, n, M=None, s=.28):
    for i in range(n):
        a = 2 * pi * (i + .5) / n; q = at(math.cos(a) * r, math.sin(a) * r, z, rz=math.degrees(a)); box(m, (0, 0, 0), (s * 1.6, s * 2, s * 2), M @ q if M else q, (45, 0, 0))


def coals(c, rx, ry, n, seed, M=None, s=1.0, hot=.5):
    """a heap of glowing lumps with dark ones on it"""
    r = random.Random(seed); hull('ember', [(c[0] + math.cos(a) * rx, c[1] + math.sin(a) * ry, c[2]) for a in [i * pi / 4 for i in range(8)]] + [(c[0], c[1], c[2] + s * 1.1), (c[0] + rx * .4, c[1], c[2] + s * .9), (c[0] - rx * .45, c[1] + .2, c[2] + s * .8)], M)
    for i in range(n):
        a = i * 2.4; d = math.sqrt((i + .5) / n) * .85; k = s * r.uniform(.45, .8)
        rock('hot' if r.random() < hot else 'dark', (c[0] + math.cos(a) * rx * d, c[1] + math.sin(a) * ry * d, c[2] + s * (1.05 - .8 * d)), (k, k, k * .8), i + seed, 7, M)


def ingot(m, c, L=3.2, w=1.4, h=.9, M=None, rz=0):
    x, y = L / 2, w / 2; q = at(*c, rz=rz); q = M @ q if M else q
    add(m, [(-x, -y, 0), (x, -y, 0), (x, y, 0), (-x, y, 0), (-x + .3, -y + .3, h), (x - .3, -y + .3, h), (x - .3, y - .3, h), (-x + .3, y - .3, h)],
        [(4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], False, q)


# ------------------------------------------------------------------------------------------------------- the giants
def giant_head(H, beard=True):
    """an old smith's head, bowed: an iron cap with a ridge and cheek plates, heavy brows, shut eyes, a broad braided beard; neck at z 0, ~4.6 high"""
    loft('stone', [(-.4, 0, .5, 1.3, 1.35), (.7, 0, .05, 1.42, 1.65), (1.9, 0, -.05, 1.62, 1.9), (3.0, 0, .1, 1.55, 1.8)], 9, H, smooth=False)
    loft('dark', [(2.6, 0, .12, 1.8, 2.05), (3.4, 0, .2, 1.72, 1.95), (4.2, 0, .35, 1.2, 1.4), (4.6, 0, .45, .4, .5)], 9, H, smooth=False)
    hull('brass', [(x, y, z) for x in (-.22, .22) for y, z in ((-2.05, 2.7), (-1.8, 3.7), (-.9, 4.75), (.6, 5.0), (1.9, 4.2), (2.3, 2.8), (0, 3.4))], H)  # the ridge
    lathe('brass', [(1.75, 2.5), (1.98, 2.52), (1.95, 2.98), (1.72, 3.0)], 9, H @ at(0, .12, 0, s=(1, 1.13, 1)), False)
    for k in (-1, 1):
        hull('dark', [(k * a, b, c) for a, b, c in ((1.55, -1.0, 2.6), (1.7, .5, 2.6), (1.5, -1.25, 1.2), (1.6, .4, 1.0), (1.35, -1.1, .1), (1.9, -.6, 1.8), (1.75, -.4, .5))], H)  # the cheek plate
        hull('stone', [(k * a, b, c) for a, b, c in ((.1, -2.15, 2.4), (1.35, -1.72, 2.5), (.08, -2.5, 2.0), (1.35, -1.95, 1.95), (.2, -1.5, 1.85), (1.3, -1.2, 1.95))], H)  # brow
        hull('void', [(k * a, b, c) for a, b, c in ((.34, -2.02, 1.86), (1.15, -1.72, 1.86), (.45, -2.0, 1.62), (1.05, -1.75, 1.62), (.7, -1.3, 1.7))], H)  # the shade under it
        hull('stone', [(k * a, b, c) for a, b, c in ((.34, -2.08, 1.7), (1.14, -1.84, 1.7), (.42, -2.14, 1.45), (1.06, -1.9, 1.45), (.75, -1.95, 1.3), (.7, -1.3, 1.5))], H)  # the shut lid
        hull('stone', [(k * a, b, c) for a, b, c in ((.35, -2.08, 1.25), (1.35, -1.6, 1.4), (.55, -2.1, .75), (1.3, -1.5, .7), (.7, -1.2, 1), (.95, -2.05, 1.1))], H)  # cheek
    hull('stone', [(-.24, -2.0, 2.3), (.24, -2.0, 2.3), (-.52, -2.25, 1.02), (.52, -2.25, 1.02), (0, -3.0, 1.12), (0, -2.62, 1.95), (0, -1.9, 1)], H)
    if beard:
        hull('pale', [(-1.5, -1.4, 1.0), (1.5, -1.4, 1.0), (-1.2, -2.05, .65), (1.2, -2.05, .65), (-1.55, -1.2, -.2), (1.55, -1.2, -.2), (-.9, -2.2, -.6), (.9, -2.2, -.6), (0, -2.35, .5), (-1.1, -.9, -1.0), (1.1, -.9, -1.0)], H)
        for k in (-1, 1):  # the moustache
            limb('pale', [(k * .12, -2.6, .78), (k * .7, -2.6, .55), (k * 1.25, -2.25, -.1), (k * 1.5, -1.95, -.95)], [.3, .42, .34, .08], 5, H)
        for x, l, y in ((-1.2, 1.7, -1.75), (-.62, 2.7, -2.1), (0, 3.4, -2.25), (.62, 2.7, -2.1), (1.2, 1.7, -1.75)):  # locks and braids in brass rings
            limb('pale', [(x * .8, y + .15, .2), (x, y - .15, -.6 - l * .3), (x * 1.06, y - .05, -.6 - l)], [.4, .46, .1], 5, H)
            if abs(x) != 1.2: hoop('brass', .3, -.8 - l * .52, -.45 - l * .52, 5, H @ at(x * 1.03, y - .12, 0), .26)


def hand(M, k):
    """a fist round an edge: palm at the origin, fingers over the front"""
    hull('stone', [(a, b, c) for a in (-1.15, 1.15) for b, c in ((-.7, -1.0), (.9, -1.0), (-.9, .5), (1.0, .6))], M)
    for i in range(4):
        x = -.95 + .63 * i; tube('stone', [(x, -.7, -.2), (x, -1.25, .9), (x, -1.1, 1.7 + .15 * (i in (1, 2)))], [.36, .36, .28], 4, False, M)
    tube('stone', [(k * 1.0, -.6, -.6), (k * 1.55, -1.0, .4), (k * 1.3, -1.1, 1.1)], [.42, .38, .3], 4, False, M)


def torso(Q):
    loft('stone', [(12, 0, .2, 3.3, 2.3), (14.4, 0, .1, 3.2, 2.2), (17.2, 0, -.2, 4.3, 2.8), (19.6, 0, -.4, 5.0, 3.0), (21.2, 0, -.2, 4.3, 2.5), (22.4, 0, -.5, 2.3, 1.9)], 11, Q, smooth=False)
    for k in (-1, 1):
        hull('stone', [(k * a, b, c) for a, b, c in ((.25, -3.0, 20.3), (3.9, -2.4, 20.6), (.25, -3.6, 18.6), (3.4, -3.3, 18.5), (4.5, -1.8, 19), (.4, -2.5, 17.5), (3.0, -2.6, 17.3), (1.8, -3.75, 19.2))], Q)  # breast
        hull('stone', [(k * a, b, c) for a, b, c in ((1.0, .4, 23.0), (1.2, -1.4, 22.4), (4.6, -.8, 21.8), (4.8, .8, 21.8), (3.6, -1.9, 20.9), (3.4, 1.8, 20.8), (1.0, 1.6, 21.6))], Q)  # the neck's slope
        hull('stone', [(k * a, b, c) for a, b, c in ((3.0, -2.2, 17.2), (4.5, -1.3, 18.2), (4.6, 1.0, 18.4), (3.1, -1.9, 14.6), (3.6, .4, 14.4), (4.0, -1.6, 16.4))], Q)  # flank
        tube('brass', [(k * 3.2, 2.2, 20.8), (k * 3.25, .2, 22.6), (k * 2.9, -2.3, 21.3), (k * 2.3, -3.8, 19.0)], .4, 4, False, Q); ball('brass', (k * 2.3, -3.8, 18.7), .55, 6, 3, Q, False)  # the straps of the apron
    hull('dark', [(x, y, z) for x, y, z in ((-2.6, -3.6, 18.9), (2.6, -3.6, 18.9), (-3.0, -3.3, 15.5), (3.0, -3.3, 15.5), (-3.3, -2.5, 13.2), (3.3, -2.5, 13.2), (-2.2, -2.2, 19.0), (2.2, -2.2, 19.0), (0, -4.2, 17.8), (0, -4.0, 15.6))], Q)
    tube('brass', [(-2.6, -3.65, 18.9), (0, -4.25, 18.4), (2.6, -3.65, 18.9)], .22, 4, False, Q); sign('brass', (0, 16.6), .95, -4.35, -3.4, Q)
    lathe('brass', [(3.5, 12.5), (3.95, 12.7), (3.95, 13.9), (3.5, 14.1)], 11, Q @ at(0, .1, 0, s=(1, .78, 1)), False)
    hull('brass', [(x, -3.7 + abs(x) * .1 - (abs(z - 13.3) < .5) * .3, z) for x, z in ((-1.1, 12.8), (1.1, 12.8), (-1.1, 13.8), (1.1, 13.8), (0, 12.3), (0, 14.3))] + [(0, -2.6, 13.3)], Q)


def folds(P, n, z, wave=.32, M=None, m='dark'):
    """the leather skirt: a pleated sheet, thick, between the rows of corner points P = top left, top right, bottom left, bottom right"""
    a, b, c, d = map(Vector, P); V = []
    for q in (0, .5):
        for j in range(z + 1):
            for i in range(n + 1):
                u, v = i / n, j / z; p = a.lerp(b, u).lerp(c.lerp(d, u), v); bow = 1 - (2 * u - 1) ** 2
                V.append(p + Vector((0, q - bow * (.5 + .7 * v) - wave * v * (1 if i % 2 else -1), -.35 * v * (1 if i % 2 else 0))))
    w = n + 1; N = w * (z + 1); g = lambda i, j: j * w + i
    F = [(g(i, j), g(i, j + 1), g(i + 1, j + 1), g(i + 1, j)) for j in range(z) for i in range(n)]; F += [tuple(N + k for k in reversed(f)) for f in F]
    F += [(g(i, z), N + g(i, z), N + g(i + 1, z), g(i + 1, z)) for i in range(n)] + [(g(0, j), N + g(0, j), N + g(0, j + 1), g(0, j + 1)) for j in range(z)] + [(g(n, j), g(n, j + 1), N + g(n, j + 1), N + g(n, j)) for j in range(z)]
    add(m, V, F, False, M); return [V[g(i, z)] for i in range(n + 1)]


def legs(Q):
    for k, d in ((-1, 0), (1, -.9)):
        hull('dark', [(k * 3.2 + a, b + d, c) for a, b, c in ((-1.5, 1.9, 0), (1.5, 1.9, 0), (-1.7, -1.9, 0), (1.7, -1.9, 0), (-.9, -3.6, 0), (.9, -3.6, 0), (-.8, -3.3, .9), (.8, -3.3, .9), (-1.3, -1.0, 2.2), (1.3, -1.0, 2.2), (-1.2, 1.7, 2.2), (1.2, 1.7, 2.2))], Q)
        limb('stone', [(k * 3.2, .3 + d, 1.6), (k * 3.35, .5 + d, 4.0), (k * 3.3, -.3 + d, 6.4), (k * 2.9, -.1 + d * .4, 9.2), (k * 2.1, .2, 12.2)], [1.45, 1.95, 1.6, 2.3, 2.3], 7, Q)
        hoop('brass', 1.55, 1.9, 2.8, 7, Q @ at(k * 3.2, .35 + d, 0), .4)
        hull('stone', [(k * 3.3 + a, b + d, c) for a, b, c in ((-1.1, -1.4, 7.3), (1.1, -1.4, 7.3), (-1.2, -1.5, 5.7), (1.2, -1.5, 5.7), (0, -2.35, 6.5))], Q)
    E = folds([(-3.3, -2.5, 13.1), (3.3, -2.5, 13.1), (-4.0, -3.0, 5.0), (3.9, -3.7, 4.6)], 8, 3, .3, Q); tube('brass', [p + Vector((0, -.1, .1)) for p in E], .22, 4, False, Q)
    for k in (-1, 1):  # breeches gathered over the knee, a pouch and a small hammer at the belt
        limb('stone', [(k * 3.4, 1.4, 5.0), (k * 4.7, .4, 6.6), (k * 4.5, -.4, 9.2), (k * 3.2, .8, 12.4)], [.9, 1.1, 1.2, 1.0], 6, Q)
    limb('brass', [(4.4, -1.4, 13.0), (4.9, -1.9, 8.6)], .3, 5, Q); hull('dark', [(4.4 + a, -1.5 + b, 12.4 + c) for a in (-.8, .8) for b in (-1.5, 1.5) for c in (-.75, .75)], Q)


def arm_up(Q, k):
    """an arm bent up: the hand holds the edge of the block over the shoulder"""
    ball('stone', (k * 5.0, -.3, 20.5), (2.3, 2.35, 2.2), 9, 5, Q, False); ball('stone', (k * 7.0, -1.5, 19.3), (1.7, 1.5, 1.35), 7, 4, Q, False)
    tube('dark', [(k * 7.2, .9, 17.4), (k * 6.1, -1.0, 17.3), (k * 5.6, -2.0, 18.6)], .16, 3, False, Q)
    limb('stone', [(k * 5.2, -.2, 20.2), (k * 6.9, -.8, 18.9), (k * 8.5, -1.3, 17.3), (k * 8.75, -1.6, 17.6)], [1.9, 2.15, 1.6, 1.35], 7, Q)
    limb('stone', [(k * 8.7, -1.3, 17.0), (k * 8.7, -1.7, 19.2), (k * 7.9, -2.0, 21.4), (k * 7.0, -2.3, 23.7)], [1.35, 1.95, 1.55, 1.0], 8, Q)
    limb('brass', [(k * 8.65, -1.72, 19.4), (k * 7.95, -2.0, 21.5), (k * 7.3, -2.25, 23.0)], [2.0, 1.72, 1.35], 7, Q); hand(Q @ at(k * 6.9, -2.6, 24.4), -k)


def atlant(old=True):
    """a giant smith carrying the vault on his shoulders, 33.5 high to the top of his block (16 x 13 at the foot)"""
    slab('dark', (0, 0, -3), (16, 13, 4.6), b=.5); slab('stone', (0, 0, 1.6), (14.4, 11.6, 2.1), b=.5); box('brass', (0, 0, 1.75), (14.9, 12.1, .5)); Q = at(0, 1.2, 3.7)
    legs(Q); torso(Q); arm_up(Q, 1); (arm_up if old else arm_hip)(Q, -1)
    limb('stone', [(0, -.6, 21.6), (0, -2.0, 22.6), (0, -2.6, 23.2)], [1.9, 1.55, 1.4], 7, Q); giant_head(Q @ at(0 if old else -.5, -2.7, 22.0, rx=24 if old else 17, rz=0 if old else -20, s=1.12), old)
    slab('stone', (0, 1.0, 24.6), (16.4, 7.0, 3.6), Q, .3); slab('dark', (0, 1.0, 28.2), (18, 8.4, 1.6), Q, .3); box('brass', (0, 1.0, 26.6), (16.8, 7.4, .8), Q)


def arm_hip(Q, k):
    """an arm that rests: the fist on the hip, the elbow out; the shoulder alone bears the block"""
    ball('stone', (k * 5.0, -.3, 20.9), (2.4, 2.4, 2.5), 9, 5, Q, False); hull('stone', [(k * a, b, c) for a, b, c in ((2.8, -1.6, 21.5), (6.2, -1.6, 22.0), (2.8, 1.8, 21.5), (6.2, 1.8, 22.0), (3.4, -1.0, 24.9), (6.0, -1.0, 24.9), (3.4, 1.6, 24.9), (6.0, 1.6, 24.9))], Q)
    limb('stone', [(k * 5.4, -.2, 20.4), (k * 7.2, .3, 18.4), (k * 8.7, .4, 15.6), (k * 8.6, .1, 14.4)], [2.0, 2.15, 1.7, 1.35], 7, Q)
    limb('stone', [(k * 8.8, .3, 14.9), (k * 7.8, -1.2, 14.0), (k * 6.0, -2.7, 13.3), (k * 4.6, -3.2, 13.0)], [1.5, 1.9, 1.5, 1.0], 8, Q); limb('brass', [(k * 7.4, -1.6, 13.85), (k * 5.6, -2.85, 13.2)], [1.98, 1.55], 7, Q)
    hull('stone', [(k * 4.0 + a, -3.4 + b, 12.8 + c) for a in (-1.2, 1.2) for b, c in ((-1.3, -1.0), (1.2, -1.2), (-1.2, .9), (1.2, 1.1))], Q)
    for i in range(4): tube('stone', [(k * (4.7 - .55 * i), -3.6, 13.4 - .1 * i), (k * (4.5 - .55 * i), -5.0, 13.1 - .1 * i), (k * (4.4 - .5 * i), -4.7, 12.0)], [.36, .38, .3], 4, False, Q)


def atlantb():
    """the second giant: younger, without a beard, one arm at the hip; the corner of his plinth has broken off and lies by his foot"""
    atlant(False); crag('stone', (6.4, -7.0, .7), (4.2, 2.8, 2.4), 3, None, (12, 20, 30)); crag('dark', (3.4, -7.6, .2), (2.4, 2.0, 1.5), 5, None, (0, 10, 60))


def kneeler():
    """a giant smith of the old forge on one knee, chained by Azgor: an iron collar, chains to rings in the floor; 21 high"""
    slab('dark', (0, 0, -3), (17, 16, 4.4), b=.5); box('brass', (0, 0, .7), (17.3, 16.3, .4)); Q = at(0, 2.2, -5.2, rx=8); F = at(0, 0, 1.4)
    torso(Q)
    limb('stone', [(2.3, 1.6, 7.0), (3.4, -3.2, 7.6), (3.4, -4.4, 7.0), (3.4, -3.8, 3.6), (3.3, -3.4, 1.0)], [2.3, 2.1, 1.7, 1.75, 1.4], 7, F)  # the raised knee
    limb('stone', [(-2.3, 1.6, 7.0), (-3.4, -1.2, 3.0), (-3.4, -1.8, 1.4), (-3.3, 2.4, 1.2), (-3.2, 6.4, 1.2)], [2.3, 2.2, 1.6, 1.8, 1.2], 7, F)
    for p, r in (((3.3, -4.2, 0), 0), ((-3.2, 6.4, .2), 180)):
        hull('dark', [(p[0] + a, p[1] + b * (1 if r == 0 else -.6), p[2] + c) for a, b, c in ((-1.5, 1.9, 0), (1.5, 1.9, 0), (-1.6, -1.6, 0), (1.6, -1.6, 0), (0, -3.4, 0), (-1.2, -.8, 2.1), (1.2, -.8, 2.1), (0, 1.8, 2.1))], F)
    n = [(-3.0, -2.2, 8.6), (3.0, -3.0, 8.8), (2.0, -5.6, 6.4), (.6, -4.6, 1.4), (-2.6, -4.0, .8), (-4.6, -3.0, 3.0)]; add('dark', n + [(-.6, -5.0, 5)], [(i, (i + 1) % 6, 6) for i in range(6)] + [((i + 1) % 6, i, 6) for i in range(6)], False, F)
    ball('stone', (4.9, -.2, 20.4), (2.15, 2.2, 2.1), 7, 4, Q, False); ball('stone', (-4.9, -.2, 20.4), (2.15, 2.2, 2.1), 7, 4, Q, False)
    limb('stone', [(5.2, .4, 13.6), (6.2, -.9, 10.8), (5.6, -2.6, 9.6), (4.6, -5.0, 9.4), (3.6, -6.4, 9.2)], [1.9, 2.0, 1.5, 1.6, 1.0], 7, F); limb('brass', [(5.0, -4.0, 9.5), (4.0, -5.8, 9.3)], [1.85, 1.35], 7, F)
    hull('stone', [(3.4 + a, -7 + b, 9.0 + c) for a, b, c in ((-1.2, .6, .9), (1, .6, .9), (-1.2, -.9, .7), (.9, -.9, .7), (-1, -1.3, -1.2), (.8, -1.3, -1.2), (0, .4, -.8))], F)
    limb('stone', [(-5.2, .4, 13.6), (-6.7, -.8, 10.4), (-6.8, -1.8, 9.0), (-6.4, -4.0, 5.0), (-6.0, -5.2, 2.0)], [1.9, 2.0, 1.5, 1.6, 1.0], 7, F); limb('iron', [(-6.45, -3.7, 5.6), (-6.15, -4.8, 3.2)], [1.95, 1.5], 7, F)
    hull('stone', [(-5.9 + a, -5.6 + b, .1 + c) for a, b, c in ((-1.2, .9, 1.9), (1.2, .9, 1.9), (-1.4, -.9, 1.5), (1.4, -.9, 1.5), (-1.3, -1.6, 0), (1.3, -1.6, 0), (-1.2, 1, 0), (1.2, 1, 0))], F)
    limb('stone', [(0, -.5, 21.4), (0, -2.0, 22.4), (0, -2.6, 22.8)], [1.9, 1.6, 1.4], 7, Q); giant_head(Q @ at(0, -2.8, 21.6, rx=30, s=1.12))
    lathe('iron', [(2.4, -.5), (2.9, -.4), (2.9, .5), (2.4, .6)], 9, Q @ at(0, -1.2, 21.9, rx=38), False)
    for k in (-1, 1):
        chain('iron', (k * 2.7, -3.0, 16.2), (k * 8.0, -8.2, 1.4), 1.2, 1.7, w=.28); hull('iron', [(k * 8.2 + a, -8.4 + b, c) for a, b, c in ((-1, -1, -1), (1, -1, -1), (-1, 1, -1), (1, 1, -1), (-.6, -.6, 1.6), (.6, -.6, 1.6), (.6, .6, 1.6), (-.6, .6, 1.6))])


# ------------------------------------------------------------------------------------------------------ the building
RI, HH = 83.7, 56.4  # the Great Forge: inradius and height; other halls scale the model


def vault(band=True):
    """what the giants carry: a ring of beams at 33.5-37.2 on the eight corners (80 from the middle), eight ribs under the dome, the crown
    ring round the smoke hole with a brass cage. Drawn for the Great Forge, scaled to the other halls"""
    B = [at(rz=45 * i) for i in range(8)]; zz = lambda q: HH * (1 - .4 * (q * math.cos(pi / 8) / RI) ** 2)
    for i, M in enumerate(B):
        h = 80 * math.sin(pi / 8); y = -80 * math.cos(pi / 8)
        for m, w, z0, z1 in (('dark', 4.4, 33.5, 35.2), ('stone', 5.4, 35.2, 37.0)):
            box(m, (0, y, (z0 + z1) / 2), (2 * h, w, z1 - z0), M)
        for x in (-14.5, 14.5):  # straps of brass round the pale beam: nothing of them hangs under it
            box('brass', (x, y + .15, 36.1), (3.4, 5.7, 2.1), M); [box('brass', (x + e, y + 3.05, 36.1), (.6, .4, .6), M, (0, 45, 0)) for e in (-.95, .95)]
        if i % 4 == 0:  # the sign of the smiths twice in a hall: over the way in and opposite
            plate('brass', [(-5, 33.2), (5, 33.2), (6.2, 36.2), (3.2, 39.4), (-3.2, 39.4), (-6.2, 36.2)], -2.4, 2.6, M @ at(0, y, 0) @ at(rz=180)); sign('dark', (0, 35.7), 1.5, -2.8, -2.0, M @ at(0, y, 0, rz=180), 'dark')
        R = M @ at(rz=22.5); P = [80, 70, 58, 45, 32, 20, 11]  # the rib
        for m, w, a, b in (('stone', 1.7, -1.6, 2.4), ('brass', .75, 2.3, 3.1))[:1 + band]:
            V = [(x, -q, zz(q) - d) for q in P for x, d in ((-w, a), (w, a), (w, b), (-w, b))]; n = len(P) - 1
            add(m, V, [(j * 4 + e, j * 4 + (e + 1) % 4, j * 4 + 4 + (e + 1) % 4, j * 4 + 4 + e) for j in range(n) for e in range(4)] + [(3, 2, 1, 0), tuple(range(n * 4, n * 4 + 4))], False, R)
        hull('stone', [(x, -q, z) for x in (-1.9, 1.9) for q, z in ((82, 36.8), (76, 36.8), (82, 41), (68, zz(68) - 2), (66, zz(66) - 1))], R)
        hull('stone', [(x * f, -q, z) for x in (-1, 1) for f, q, z in ((4.4, 77, 33.3), (4.4, 84, 33.3), (6.6, 76.4, 36.2), (6.6, 84, 36.2), (4.6, 76.0, 40.4), (4.6, 84, 40.4), (3.0, 77, 42.4), (3.0, 84, 42.4), (4.0, 75.4, 38.0))], R)  # the corner stone parts the beams
    lathe('stone', [(9.4, 51.5), (13.2, 51.5), (13.8, 54), (13.2, 58), (9.4, 58)], 16, None, False); lathe('brass', [(9.0, 50.6), (12.2, 50.4), (12.6, 51.6), (9.0, 51.7)], 16, None, False)
    for k in (-1, 0, 1):
        for r in (0, 90):
            w = 2 * math.sqrt(9.6 ** 2 - (k * 5) ** 2); box('dark', (0, 0, 55), (w, .7, .7), at(rz=r + 22.5) @ at(0, k * 5, 0))


def vaultb():
    """the vault of the Armoury: ribs of bare stone"""
    vault(False)


def pier():
    """a wall pier under the corner of a hall's vault, 33.5 high: stepped basalt, a band of brass, a heavy capital"""
    slab('dark', (0, 0, -3), (11, 9, 5.4), b=.5); slab('stone', (0, 0, 2.4), (9, 7.4, 2.4), b=.5)
    slab('dark', (0, .3, 4.6), (7.2, 5.8, 20), b=.1); slab('stone', (0, -.6, 4.6), (4.6, 5.8, 20.2), b=.1)
    for z in (9.4, 19.4):  # a hoop of brass: two rims, a row of rivets on the stone between them
        for d in (0, 1.6): box('brass', (0, -.1, z + d), (7.8, 7.2, .5))
        for x in (-1.5, 0, 1.5): hull('brass', [(x - .32, -3.6, z + .8), (x + .32, -3.6, z + .8), (x, -3.6, z + .48), (x, -3.6, z + 1.12), (x, -3.95, z + .8)])
    for i, (w, d, h) in enumerate(((8, 7.2, 2.4), (10, 8.6, 2.4), (12.4, 10, 2.8))):
        slab(('dark', 'stone', 'dark')[i], (0, 0, 24.6 + sum((2.4, 2.4)[:i])), (w, d, h + .06), b=.35)
    hull('stone', [(x, y, z) for x in (-3.4, 3.4) for y, z in ((3, 31.8), (-4.6, 31.8), (-4.6, 33.5), (3, 33.5))])


def pillar():
    """a free pillar of the antechamber, 38 high, square and heavy, bands of old brass with rivets"""
    slab('dark', (0, 0, -3), (9.6, 9.6, 5), b=.5); slab('stone', (0, 0, 2), (8, 8, 2), b=.4); cyl('dark', (0, 0, 3.8), 3.6, 27, 8, 3.1, rot=(0, 0, 22.5))
    for z, r in ((5, 3.6), (15.4, 3.42), (25.6, 3.24)):
        band(r, z, 1.7, 8, at(rz=22.5), .42)
    for i, (w, h) in enumerate(((7.2, 2.2), (9.4, 2.2), (11.6, 3.4))):
        slab(('stone', 'dark', 'stone')[i], (0, 0, 30.4 + (0, 2.2, 4.4)[i]), (w, w, h + .05), b=.35)


def gateway(mark=True):
    """the frame of a corridor (clear 21 x 20): two leaning megaliths in brass, a lintel in three blocks with the sign; 33 wide, 25 high"""
    for k in (-1, 1):
        plate('stone', [(k * 11.0, -2), (k * 16.2, -2), (k * 14.6, 20), (k * 10.4, 20)][::k], -3.4, 3); plate('dark', [(k * 10.6, -2), (k * 12.2, -2), (k * 11.8, 20), (k * 10.3, 20)][::k], -4.2, 3)
        for z, w in ((3.2, 6.3), (13.5, 5.6)):
            x = k * (13.75 - z * .06); slab('brass', (x, -.4, z), (w, 8.0, 1.6), b=.3)
        slab('dark', (k * 13.8, -.4, -2), (8, 8.6, 4), b=.4)
        hull('stone', [(k * a, b, c) for a, c in ((6.0, 20.2), (15.6, 20.2), (15.2, 24.6), (5.2, 24.6), (10.4, 18.0)) for b in (-4, 3)])
    hull('dark', [(a, b, c) for a, c in ((-6.0, 20.0), (6.0, 20.0), (-5.0, 26.2), (5.0, 26.2)) for b in (-4.9, 3)])
    if mark: sign('brass', (0, 22.9), 1.75, -5.4, -4.7)
    else: box('brass', (0, -4.9, 21.6), (9.6, .7, .5)); box('brass', (0, -4.9, 24.4), (8.6, .7, .5)); [box('brass', (x, -4.95, 23), (.8, .6, .8), None, (0, 45, 0)) for x in (-3, 0, 3)]  # on the face to the room only: nothing gold over the heads in the passage


def gatewayb():
    """the same frame without the sign (side passages)"""
    gateway(False)


def doors():
    """the great leaves of the Gate of the Deep, thrown open against the wall: brass plates on iron, 13 x 23 each (stand 15 either side)"""
    for k in (-1, 1):
        M = at(k * 12.6, -3.6, 0, rz=k * -34) @ at(k * 6.4, 0, 0); r = random.Random(k)
        box('iron', (0, 0, 11), (12.8, 1.4, 23), M)
        for i in range(3):
            slab('brass', (0, -.75, .6 + 7.4 * i), (11.4, 1.1, 6.6), M, .25)
        box('dark', (0, -1.4, 7.6), (12.9, .8, .9), M); box('dark', (0, -1.4, 15), (12.9, .8, .9), M)
        lathe('iron', [(1.9, 0), (2.5, .3), (2.5, .9), (1.9, 1.0)], 8, M @ at(-k * 3.4, -1.3, 11.4, rx=90), False); sign('dark', (0, 18.4), 1.5, -1.75, -1.2, M, 'dark')
        for z in (3, 19):
            cyl('iron', (k * -6.6, 0, z), 1.0, 3, 6, M=M)


def brazier():
    """a tall bowl of coals on three legs, 9 high: a beaten bowl of iron in eight ribs, a riveted rim, jointed legs with claws"""
    slab('dark', (0, 0, -1.5), (4.6, 4.6, 2.4), b=.4)
    for i in range(3):
        a = 2 * pi * i / 3 + pi / 6; c, s = math.cos(a), math.sin(a); tube('brass_d', [(c * 2.0, s * 2.0, .7), (c * 1.1, s * 1.1, 2.2), (c * .8, s * .8, 3.8), (c * 2.3, s * 2.3, 6.6)], [.5, .36, .42, .3], 5, False)
        ball('brass', (c * .85, s * .85, 3.7), .62, 6, 3, None, False); hull('brass', [(c * q + x * s, s * q - x * c, z) for q, x, z in ((1.6, -.5, .8), (1.6, .5, .8), (2.7, 0, .75), (2.0, -.4, 1.5), (2.0, .4, 1.5))])
    lathe('iron', [(.3, 4.7), (1.9, 5.2), (3.0, 6.4), (3.35, 7.7), (3.0, 7.9), (2.6, 6.9)], 12, None, False)
    for i in range(6):
        a = pi / 3 * i; c, s = math.cos(a), math.sin(a); tube('brass_d', [(c * 1.2, s * 1.2, 4.85), (c * 2.6, s * 2.6, 5.75), (c * 3.35, s * 3.35, 7.2)], .2, 3, False)
    lathe('brass_d', [(3.0, 7.1), (3.62, 7.15), (3.62, 7.8), (3.0, 7.85)], 12, None, False); lathe('brass', [(2.9, 7.8), (3.75, 7.8), (3.7, 8.12), (2.9, 8.15)], 12, None, False); rivets('brass', 3.52, 7.45, 12, None, .13); coals((0, 0, 7.3), 2.9, 2.9, 9, 3, s=1.1)


# --------------------------------------------------------------------------------------------------- 2 the Great Forge
def crucible():
    """the Great Crucible: 35 wide, its bottom 14.6 over the floor, on four chains from the crown of the vault; the metal shows
    through a row of vents and runs over the spout (front)"""
    n = 20; K = [(0, 14.6), (5, 14.7), (9.6, 16.4), (13.0, 19.6), (15.2, 24), (16.2, 29), (16.6, 32.4)]
    lathe('iron', K + [(18.0, 33), (18.0, 34.8), (15.6, 34.8), (15.2, 32)], n, None, False); lathe('hot', [(0, 33.4), (15.5, 33.3)], n, None, False)
    R = lambda z: next(a[0] + (b[0] - a[0]) * (z - a[1]) / (b[1] - a[1]) for a, b in zip(K, K[1:]) if a[1] <= z <= b[1])
    for z0, z1 in ((18.6, 20.6), (28.4, 30.4)):
        hoop('brass', R(z0), z0, z1, n, None, .55, R(z1))
    hoop('brass', 17.8, 33.2, 34.4, n, None, .5); rivets('brass', 16.75, 29.4, 20, s=.36); rivets('brass', 13.6, 19.6, 20, s=.3)
    for i in range(20):  # the vents: the pot glows like a lantern
        a = 2 * pi * i / 20
        if i in (15,): continue
        V = [Vector((math.cos(t) * (R(z) + d), math.sin(t) * (R(z) + d), z)) for d in (.42, -.4) for t, z in ((a - .042, 22.4), (a + .042, 22.4), (a + .05, 26.2), (a, 27.2), (a - .05, 26.2))]
        lit = i not in (1, 3, 4, 7, 9, 10, 13, 14, 17, 19)  # half of the shutters are closed
        if not lit: V = [v + Vector((math.cos(a), math.sin(a), 0)) * .25 for v in V]
        add(('hot' if i % 4 == 0 else 'ember') if lit else 'iron', V, [(0, 1, 2, 3, 4)] + [((e + 1) % 5, e, 5 + e, 5 + (e + 1) % 5) for e in range(5)], False)
        if i % 2 == 0:
            hoop_a = [Vector((math.cos(a + pi / 20) * (R(z) + .1), math.sin(a + pi / 20) * (R(z) + .1), z)) for z in (20, 24, 28.6)]; tube('brass', hoop_a, .42, 4, False)
    hull('iron', [(x, y, z) for x, y, z in ((-4.4, -15.6, 34.8), (4.4, -15.6, 34.8), (-2.4, -22.2, 33.6), (2.4, -22.2, 33.6), (-1.9, -21.8, 31.8), (1.9, -21.8, 31.8), (-3.6, -15.8, 28.6), (3.6, -15.8, 28.6))])
    for i in range(4):  # lugs, chains
        a = pi / 4 + pi / 2 * i; c, s = math.cos(a), math.sin(a); q = at(c * 18.0, s * 18.0, 32.6, rz=math.degrees(a)); hull('brass', [(x, y, z) for x, z in ((-1.4, -5), (1.6, -2.4), (1.6, 1.8), (-.4, 3)) for y in (-1.5, 1.5)], q)
        lathe('iron', [(1.5, -.5), (2.3, -.5), (2.3, .5), (1.5, .5)], 8, at(c * 19.0, s * 19.0, 36.0, rz=math.degrees(a)) @ at(rx=90), False); chain('iron', (c * 18.8, s * 18.8, 37.4), (c * 11.6, s * 11.6, 60), 0, 3.0, w=.52)


def hearth():
    """a forge hearth of the giants before its niche: two stone cheeks, an arch, a brass hood up into the rock; open at the back, where
    the trough of lava of the cave glows; 27 wide, 27 high. A bed of coals, bellows on the left, an anvil on the right"""
    for k in (-1, 1):
        for i in range(4):
            slab('stone' if i % 2 else 'dark', (k * (10 + .2 * (i % 2)), 1, -3 + i * 3.6 + (0 if i else 0)), (6.4 - .4 * (i % 2), 9, 3.55 + (0 if i else 0)), b=.35)
        hull('stone', [(k * a, b, c) for a, b, c in ((7.6, -4.6, 9.4), (12.6, -4.6, 9.4), (7.6, -3.2, 5.8), (12.6, -3.2, 5.8), (7.6, 0, 11.6), (12.6, 0, 11.6), (7.6, -5, 11.6), (12.6, -5, 11.6))])
    slab('dark', (0, .4, 11.4), (27.6, 11.6, 2.4), b=.4); box('brass', (0, -5.6, 12.6), (27, .6, 1.3))
    P = [(-12.4, 13.7), (12.4, 13.7), (5.2, 25), (5.2, 41), (-5.2, 41), (-5.2, 25)]
    V = [(x, y0, z) for (x, z), y0 in zip(P, (-5, -5, -.4, -.4, -.4, -.4))] + [(x, 6, z) for x, z in P]; add('dark', V, [tuple(range(6)), tuple(range(11, 5, -1))] + [((i + 1) % 6, i, 6 + i, 6 + (i + 1) % 6) for i in range(6)], False)
    for k in (-1, 0, 1):
        tube('brass', [(k * 12.4, -5.1, 13.7), (k * 5.2, -.5, 25), (k * 5.2, -.5, 41)], .55, 4, False)
    slab('stone', (0, -1.4, 23.6), (20, 9.4, 5.4), b=.5); box('brass', (0, -1.4, 24.6), (20.5, 9.9, .8)); hull('stone', [(x, y, z) for x, z in ((-7, 28.6), (7, 28.6), (-5.4, 33), (5.4, 33)) for y in (-5.2, 3)])  # the breast of the flue
    slab('dark', (0, 1, -3), (15, 9, 5.2), b=.3); box('brass', (0, -3.6, 2.0), (14, .5, .6)); coals((0, 0, 2), 6.6, 3.1, 14, 5, s=2.1)
    for x, y, h, w, d in ((-4.6, .5, 3.0, .8, .5), (-2.7, -.3, 5.0, 1.15, -.6), (-.4, .6, 6.8, 1.45, .5), (1.9, -.2, 5.6, 1.2, .8), (4.2, .5, 3.6, .9, -.5)):  # the fire over the coals: seen from the way in, a third of the mouth
        limb('ember', [(x, y, 2.6), (x + d * .3, y, 2.6 + h * .3), (x + d, y, 2.6 + h * .68), (x + d * .5, y, 2.6 + h)], [w * .8, w, w * .55, .06], 5)
    M = at(16.6, -6.4, 0, rz=-14)  # anvil on its block
    slab('dark', (0, 0, -2), (4.6, 3.6, 4.2), M, .3); anvil_body(M @ at(0, 0, 2.2, s=.32))


def anvil_body(M, m='steel'):
    """an anvil 18 long, 9 high; the horn to -x"""
    slab('iron', (0, 0, 0), (12, 8, 2.2), M, .6); hull('iron', [(x, y, z) for x, y, z in ((-4.6, -3, 2), (4.6, -3, 2), (-4.6, 3, 2), (4.6, 3, 2), (-2.6, -1.8, 4), (2.8, -1.8, 4), (-2.6, 1.8, 4), (2.8, 1.8, 4))], M)
    hull('iron', [(x, y, z) for x, y, z in ((-2.6, -1.8, 4), (2.8, -1.8, 4), (-2.6, 1.8, 4), (2.8, 1.8, 4), (-5, -2.8, 6.4), (6.6, -2.8, 6.4), (-5, 2.8, 6.4), (6.6, 2.8, 6.4))], M)
    slab(m, (.9, 0, 6.3), (12.2, 5.8, 2.8), M, .3); hull(m, [(-5, y, z) for y in (-2.3, 2.3) for z in (6.5, 8.8)] + [(-5.0, 0, 5.8), (-8.4, -1.3, 8.6), (-8.4, 1.3, 8.6), (-8.4, 0, 7.4), (-11, 0, 8.8)], M)


def flat(m, P0, P1, z, n):
    """a flat strip 0.6 deep between two curves (functions of 0..1), its top at z"""
    V = [(*p, h) for h in (-.6, z) for f in (P0, P1) for p in (f(i / n) for i in range(n + 1))]; w = n + 1
    add(m, V, [f for i in range(n) for f in ((2 * w + i, 2 * w + i + 1, 3 * w + i + 1, 3 * w + i), (i, i + 1, 2 * w + i + 1, 2 * w + i), (w + i, 3 * w + i, 3 * w + i + 1, w + i + 1))], False)


def seal():
    """the seal of the smiths in a floor, 56 across, 0.4 high (fine): two brass rings with metal running between them, slabs, the sign"""
    c = lambda r: (lambda t: (math.cos(2 * pi * t) * r, math.sin(2 * pi * t) * r))
    flat('brass', c(24.6), c(25.8), .4, 32); flat('hot', c(25.8), c(27), .2, 32); flat('brass', c(27), c(28.2), .4, 32)
    for i in range(16):
        a = lambda r, e: (math.cos(2 * pi * (i + e) / 16) * r, math.sin(2 * pi * (i + e) / 16) * r)
        add('dark', [(*a(r0, e), h) for h in (-.6, .3) for r0, e in ((14, .05), (23.6, .03), (23.6, .97), (14, .95))], [(4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], False)
    sign('brass', (0, 0), 6.0, -.3, .4, Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, 1, 0, 0), (0, 0, 0, 1))))


def runs():
    """four bent channels of metal from the seal to the four hearths (0.4 high, fine)"""
    for k in range(4):
        def c(o): return lambda t: (lambda q, a: (math.cos(a) * q - math.sin(a) * o, math.sin(a) * q + math.cos(a) * o))(27.6 + 50 * t, pi / 4 + pi / 2 * k - .95 * (1 - t) ** 1.6)
        flat('brass', c(-1.7), c(-.9), .4, 9); flat('hot', c(-.9), c(.9), .2, 9); flat('brass', c(.9), c(1.7), .4, 9)


def bellows():
    """a giant double bellows on its frame, 17 long, 10 high; the nozzle to the right"""
    for x in (-6, 5):
        for k in (-1, 1): box('wood', (x, k * 3.8, 3), (1.1, 1.1, 9))
        box('wood', (x, 0, 3.0), (1.3, 8.6, 1.1))
    for i, (z, o) in enumerate(((3.6, 1.0), (5.4, 1.12), (7.2, 1.0))):
        hull('wood', [(-8, -3.4 * o, z), (-8, 3.4 * o, z), (5, -1.1, z + .2), (5, 1.1, z + .2), (-8, -3.4 * o, z + .5), (-8, 3.4 * o, z + .5), (5, -1.1, z + .6), (5, 1.1, z + .6)])
    for z in (4.1, 5.9):
        for j in range(3):
            q = 3.1 - .12 * abs(j - 1) + (.4 if j == 1 else 0); hull('dark', [(x, y, z + .43 * j + c) for x, y in ((-7.6, -q), (-7.6, q), (4.6, -.9), (4.6, .9)) for c in (0, .45)])
    tube('brass', [(4.6, 0, 5.8), (8, 0, 5.2), (11, 0, 4.4)], [1.2, .75, .5], 7, False); hoop('brass', 1.0, 0, .8, 7, at(5.0, 0, 5.75, ry=100), .4); tube('iron', [(-8, 0, 7.6), (-11, 0, 9.6)], .35, 4, False); box('wood', (-11, 0, 9.7), (.8, 5, .8))


def ingots():
    """a stack of ingots on a sledge, 10 x 6, 4.4 high: steel, two of brass"""
    for y in (-2, 2): box('wood', (0, y, -.2), (11, .8, 1.6))
    for r, (n, z) in enumerate(((4, .6), (3, 1.65), (2, 2.7))):
        for i in range(n):
            for x in ((-2.4, 2.4) if r < 2 else (0,)):
                ingot('brass' if (r, i) in ((1, 1), (2, 0)) else 'steel', (x + .25 * (i % 2), (i - (n - 1) / 2) * 1.75, z), 4.4, 1.6, 1.05)


# ------------------------------------------------------------------------------------------------------- 3 the Gullet
def colossus():
    """the giant of the Gullet: a smith up to his belt in the lava, the roof of the hall on his shoulders. The atlant's upper body (same origin and
    size) with broader arms, a mantle of stone rays round the head, the glow in the grooves of his bracers; what is under the lava is left out"""
    Q = at(0, 1.2, 3.7); torso(Q); arm_up(Q, 1); arm_up(Q, -1)
    limb('stone', [(0, -.6, 21.6), (0, -2.0, 22.6), (0, -2.6, 23.2)], [1.9, 1.55, 1.4], 7, Q); giant_head(Q @ at(0, -3.0, 21.7, rx=16, s=1.22))
    loft('dark', [(6.0, 0, .2, 5.0, 3.6, .07), (9.5, 0, .1, 4.4, 3.1, .06), (12.6, 0, .1, 3.6, 2.5, .03)], 16, Q, smooth=False)  # the skirt down into the lava
    slab('stone', (0, 1.4, 25.4), (19, 7.4, 3.0), Q, .4); slab('dark', (0, 1.6, 28.4), (22, 9, 3.4), Q, .5); box('brass', (0, 1.4, 27.2), (19.5, 7.8, .5), Q)
    for x in (-7.6, -3.8, 3.8, 7.6): hull('brass', [(x + a, -2.6, 25.6 + c) for a, c in ((-1.1, 0), (1.1, 0), (-1.1, 1.3), (1.1, 1.3))] + [(x, -3.0, 26.2)], Q)
    for k in (-1, 1):
        for a, b in (((8.72, -3.6, 19.4), (8.3, -3.85, 20.8)), ((8.1, -3.85, 21.3), (7.7, -3.75, 22.5))): tube('ember', [(k * a[0], a[1], a[2]), (k * b[0], b[1], b[2])], .26, 4, False, Q)
    plate('ember', [(-1.5, 17.55), (1.5, 17.55), (1.7, 17.95), (-1.7, 17.95)], -4.35, -3.9, Q)  # the light under the sign on his apron
    r = random.Random(3)
    for i in range(7):  # the crust that has set round him
        a = pi * (1.08 + .84 * i / 6); crag('dark', (math.cos(a) * 7.2, 1.2 + math.sin(a) * 6.4, 13.55), (3.0, 2.2, .6), 70 + i, None, (0, 0, r.uniform(0, 90)))


def cleft():
    """a wall of the cave torn open: two leaves of basalt with a jagged crevice between them, the embers show deep in it and in two side cracks; 26 wide, 23 high"""
    Z = [-3, 2.4, 6.6, 10.4, 14.2, 18.0, 21.4]; X = [.6, -1.5, .9, -.9, 1.5, .2, 1.4]; W = [1.6, 1.9, 1.5, 1.7, 1.1, .8, .12]
    for z0, z1, x0, x1, w0, w1 in zip(Z, Z[1:], X, X[1:], W, W[1:]):
        hull('ember', [(x + k * w * .95, -.6, z) for z, x, w in ((z0, x0, w0), (z1, x1, w1)) for k in (-1, 1)] + [(x + k * (w + 1), 3, z) for z, x, w in ((z0, x0, w0), (z1, x1, w1)) for k in (-1, 1)])
        for k in (-1, 1):  # the lips: rough pillars that lean over the light, lower and lower towards the sides
            f = .5 + .5 * math.sin(z0 * 1.7 + k)
            hull('dark', [(x + k * (w + o), y, z) for z, x, w in ((z0 - .1, x0, w0), (z1 + .25, x1, w1)) for o, y in ((0, -2.4 - f), (.2, 3), (3.6 + f, -3.6 - 1.2 * f), (6.4, 3))])
    for k in (-1, 1):
        for i, (x, w, h) in enumerate(((5.6, 5.4, 18.0 if k > 0 else 15.6), (9.4, 4.6, 12.4 if k > 0 else 9.8), (12.4, 3.6, 6.6))):
            crag('dark', (k * x, .3 + .7 * i, h / 2 - 2), (w, 6.6 - i, h + 3), 80 + i + 5 * (k > 0), None, (4, k * -5, k * (8 + 9 * i)), .12, .3)
        tube('ember', [(k * 3.6, -4.0, 5.4 + 3 * (k > 0)), (k * 5.4, -4.3, 6.8 + 3 * (k > 0)), (k * 6.8, -3.9, 6.4 + 3 * (k > 0)), (k * 8.6, -3.5, 8.0 + 3 * (k > 0))], [.5, .42, .36, .1], 4, False)
    for i, (x, y, a) in enumerate(((-5, -5.6, 2.4), (3.4, -6.2, 1.8), (7.6, -5.4, 2.8), (-9, -4.6, 1.8))): crag('dark', (x, y, a * .25), (a * 1.3, a, a), 95 + i, None, (12 * i, 9, 50 * i))
    coals((.4, -3.4, -.6), 2.6, 1.8, 6, 9, None, 1.0, .5)


def ruin():
    """a length of the fallen gallery of the giants, 30 wide, 20 high: courses of squared blocks that break off in steps, half a niche arch, a pilaster
    with its capital, a drum of a column; before it the stone fist of a statue lies in the rubble"""
    r = random.Random(14); H = [20.4, 20.4, 17, 17, 13.6, 10.2, 10.2, 6.8, 3.4]; w = 3.1
    for row in range(6):
        z = -1.4 + 3.4 * row; x = -13 - (1.55 if row % 2 else 0)
        while x < 14:
            i = min(8, max(0, int((x + 13) / w))); L = w * r.choice((1, 1.35, 1.6)); mid = x + L / 2; top = H[min(8, max(0, int((mid + 13) / w)))]
            if z + 3.4 <= top - 1.3 and not (2.0 < mid < 8.0 and z < 5):
                o = r.uniform(-.35, .3); slab('stone' if r.random() < .66 else 'dark', (mid, 1.6 + o, z), (L - .22, 4.6, 3.28), None, .3, (0, 0, r.uniform(-2, 2)))
            x += L
    for i in range(4):  # what is left of the arch over the niche
        a = pi * (1 - i / 6); b = pi * (1 - (i + .92) / 6); plate('stone', [(5 + math.cos(t) * q, 4.6 + math.sin(t) * q * .9) for t, q in ((b, 3.4), (b, 5.6), (a, 5.6), (a, 3.4))], -1.4 - .2 * (i % 2), 3)
    box('dark', (0, 4.4, 5), (24, 2, 12))
    slab('dark', (-11, -1.2, -2), (6.4, 5.4, 4), b=.4); slab('stone', (-11, -.8, 2), (4.6, 4.2, 14), b=.2); [box('brass', (-11, -.9, z), (5.0, 4.7, .55)) for z in (3.4, 14.6)]
    slab('stone', (-11, -.8, 16), (6.0, 5.2, 1.8), b=.35); slab('dark', (-11, -.8, 17.8), (7.6, 6.2, 1.5), b=.3)
    D = at(9.6, -4.6, 2.3, rz=24, ry=90)  # a drum of a column, on its side
    cyl('stone', (0, 0, -3.4), 2.7, 6.4, 10, 2.6, D); [hoop('brass', 2.7, z, z + .55, 10, D, .22) for z in (-3.2, 2.2)]
    F = at(-2.4, -5.6, 2.5, rz=-24, rx=-62, ry=16, s=2.0); hand(F, 1); limb('stone', [(0, .1, -.6), (.1, .2, -3.0), (.1, .5, -4.4)], [1.05, 1.0, 1.1], 7, F); hoop('brass', 1.0, -2.7, -1.6, 7, F @ at(.1, .2, 0), .3)
    for i, (x, y, a) in enumerate(((3.6, -4.4, 2.9), (-7.4, -5.0, 2.4), (13.4, -1.8, 3.4), (5.4, -7.4, 1.9))): slab('stone' if i % 2 else 'dark', (x, y, -.7), (a * 1.35, a, a), None, .3, (r.uniform(-14, 14), r.uniform(-16, 16), 37 * i))


def face():
    """the head of a fallen giant, 17 high: it stands on the shore where it came to rest, sunk in to the beard, leaning on a boulder"""
    giant_head(at(0, -1, 6.2, rx=-3, ry=13, s=2.9)); rock('dark', (1, 6.5, 4), (9, 4, 8), 4, 16)
    for i, (x, y, a) in enumerate(((-8, -1, 5), (8.4, -2, 4.4), (5, -7, 2.6), (-5.5, -6.6, 2.8))): crag('dark' if i % 2 else 'stone', (x, y, .2 + a * .18), (a * 1.2, a, a), 20 + i, None, (10 * i, 14, 50 * i))


# ------------------------------------------------------------------------------------------------------ 4 the Smelter
def tiltpot():
    """the tilted crucible: a pot 22 wide between two pylons of basalt, a gear wheel on the right, the metal pours over its lip into
    the pool in front (the stream ends 9 before the origin, 1.4 under the floor); 42 wide, 31 high"""
    for k in (-1, 1):
        hull('dark', [(k * a, b, c) for a, b, c in ((13.4, -6, -3), (20.6, -6, -3), (13.4, 7, -3), (20.6, 7, -3), (14, -3, 23), (19, -3, 23), (14, 4, 23), (19, 4, 23))])
        for z, w, d in ((4, 8, 12.4), (13, 7.2, 10.6)): slab('brass', (k * 16.8, .5, z), (w, d, 1.5), b=.2)
        slab('stone', (k * 16.6, .5, 22.6), (8.6, 10.4, 3), b=.5); hull('stone', [(k * a, b, c) for a, c in ((14, 25.4), (19.4, 25.4), (15.4, 29), (18, 29)) for b in (-2.6, 3.6)]); cyl('brass', (k * 11.4, .5, 18.6), 2.3, 2.6, 8, rot=(0, k * 90, 0)); 
    box('stone', (0, 1.4, 27), (32, 3.6, 3)); box('brass', (0, -.6, 27), (28, .5, 1))
    Q = at(0, .5, 18.6, rx=54) @ at(0, 0, -11.5); n = 16
    lathe('iron', [(0, 0), (4.4, .4), (8, 2.8), (10, 7), (10.8, 12), (11, 16), (11.9, 16.3), (11.9, 17.6), (10.2, 17.6), (9.9, 14)], n, Q, False); lathe('crust', [(0, 11.2), (10.3, 11.1), (10.2, 10.4), (0, 10.4)], n, Q, False); lathe('dark', [(9.9, 14), (9.7, 9)], n, Q, False)
    hull('crust', [(x, y, z) for x, y, z in ((-7.4, -5.4, 11.0), (7.4, -5.4, 11.0), (-4, -8.8, 11), (4, -8.8, 11), (-2.4, -10.4, 16.8), (2.4, -10.4, 16.8), (-5.4, -5, 11.3), (5.4, -5, 11.3))], Q)
    # the hot middle: one ragged tongue out of the darker, cooler metal at the rim, off the axis, running to the lip
    for P in ([(-3.6, -5.2, 11.6), (-5.6, -3.0, 11.6), (-4.6, -1.0, 11.6), (-1.8, -.2, 11.6), (.6, 1.8, 11.6), (3.0, 2.6, 11.6), (5.4, 1.2, 11.6), (6.4, -1.4, 11.6), (5.4, -3.8, 11.6), (4.0, -5.2, 11.6)], [(-1.7, -10.5, 17.1), (-3.6, -5.2, 11.6), (4.0, -5.2, 11.6), (1.9, -10.5, 17.1)]):
        k = len(P); add('melt', P + [(x, y, z - .5) for x, y, z in P], [tuple(range(k)), tuple(reversed(range(k, 2 * k)))] + [(i, (i + 1) % k, k + (i + 1) % k, k + i) for i in range(k)], False, Q)
    q = random.Random(12); m_ = 15; E = []  # one ragged skin of slag along the far left of the rim, no loose plates (they made a face)
    for i in range(m_ + 1):
        t = i / m_; a = math.radians(62 + 150 * t); d = (.5 + 4.3 * math.sin(pi * t) ** .8) * q.uniform(.72, 1.2); c, e = math.cos(a), math.sin(a)
        E += [(c * 10.6, e * 10.6, 11.0), (c * 10.6, e * 10.6, 12.3), (c * (10.5 - d * .55), e * (10.5 - d * .55), 12.0 + q.uniform(-.1, .35)), (c * (10.5 - d), e * (10.5 - d), 11.3)]
    add('iron', E, [(4 * i + k, 4 * i + k + 1, 4 * i + k + 5, 4 * i + k + 4) for i in range(m_) for k in range(3)] + [(4 * i, 4 * i + 3, 4 * i + 7, 4 * i + 4) for i in range(m_)] + [(3, 2, 1, 0), (4 * m_, 4 * m_ + 1, 4 * m_ + 2, 4 * m_ + 3)], False, Q)
    for z0, z1, a, b in ((4.6, 6.0, 9.0, 9.7), (10.8, 12.4, 10.6, 10.85)): hoop('brass', a, z0, z1, n, Q, .5, b)
    S = Q @ Vector((0, -10.6, 17.4)); y = S.y; z = S.z
    path = ((y + 2.6, z + 1.3, 2.7), (y - .4, z + .45, 2.1), (y - 1.7, z - 2.2, 1.65), (y - 2.1, z - 7, 1.55), (y - 2.2, 2.6, 2.1), (y - 2.3, -.4, 3.5))
    def strand(m, x0, x1, f, d):  # a ribbon of the stream between two shares of its width
        V = [(w * x, yy - f + e, zz + f * .4 - e * .2) for e in (0, d) for yy, zz, w in path for x in (x0, x1)]; n = len(path); q = n * 2
        add(m, V, [(i * 2, i * 2 + 1, i * 2 + 3, i * 2 + 2) for i in range(n - 1)] + [(q + i * 2 + 1, q + i * 2, q + i * 2 + 2, q + i * 2 + 3) for i in range(n - 1)] + [f_ for i in range(n - 1) for f_ in ((i * 2, i * 2 + 2, q + i * 2 + 2, q + i * 2), (i * 2 + 1, q + i * 2 + 1, q + i * 2 + 3, i * 2 + 3))] + [(1, 0, q, q + 1), (q - 2, q - 1, 2 * q - 1, 2 * q - 2)], False)
    strand('hot', -.86, .86, 0, 1.0); strand('melt', -.5, .56, .16, .5)
    r = random.Random(5)
    for k in (-1, 1):  # the cooling skin on both edges, in ragged lengths
        for i in range(3):
            (y0, z0, w0), (y1, z1, w1) = path[i], path[i + 1]
            for h in range((1, 1, 1, 2)[i]):  # long ragged tongues, two gaps
                if (k, i, h) in ((1, 2, 0), (-1, 3, 1)): continue
                n = (1, 1, 1, 2)[i]; t0, t1 = h / n, (h + 1) / n; g = lambda t, u: (k * (w0 + (w1 - w0) * t) * u, y0 + (y1 - y0) * t, z0 + (z1 - z0) * t)
                hull('iron', [(g(t, u)[0], g(t, u)[1] + dy, g(t, u)[2]) for t, u, dy in ((t0, r.uniform(.62, .8), -.2), (t0, 1.08, .1), (t0 * .6 + t1 * .4, r.uniform(.45, .7), -.25), (t1, r.uniform(.7, .9), -.2), (t1, 1.08, .1), (t0, 1.1, 1.1), (t1, 1.1, 1.1), ((t0 + t1) / 2, 1.26, .4), (t0, .8, 1.0), (t1, .8, 1.0))])
    # the trough under the stream: the metal spreads in it, a kerb of broken stone with a gap to the hall
    P = at(0, y - 2.6, 0); n = 13; ex = [r.uniform(.88, 1.1) for _ in range(n)]
    for m, k, h in (('hot', 1, .22), ('melt', .62, .34)):
        R = [(math.cos(2 * pi * i / n) * 6.2 * k * ex[i], math.sin(2 * pi * i / n) * 4.2 * k * ex[(i * 5) % n if k < 1 else i], h) for i in range(n)]
        add(m, [(0, 0, h)] + R + [(a, b, -.8) for a, b, _ in R], [(0, 1 + i, 1 + (i + 1) % n) for i in range(n)] + [(1 + n + i, 1 + n + (i + 1) % n, 1 + (i + 1) % n, 1 + i) for i in range(n)], False, P)
    for i in range(n):
        if i in (9, 10): continue
        a = 2 * pi * (i + .5) / n; crag('stone', (math.cos(a) * 6.9, math.sin(a) * 4.9, .1), (r.uniform(2.6, 3.3), 1.5, r.uniform(1.0, 1.7)), 500 + i, P, (0, 0, math.degrees(math.atan2(math.cos(a) * 4.9, -math.sin(a) * 6.9))), .1, .2)
    G0 = at(22.6, .5, 18.6, ry=90); lathe('brass', [(4.6, -.7), (6.0, -.7), (6.0, .7), (4.6, .7)], 14, G0, False); cyl('brass', (0, 0, -1), 1.5, 2, 8, M=G0)  # the wheel
    for i in range(6): box('brass', (0, 0, 0), (9.8, .9, .8), G0 @ at(rz=30 * i)) if i < 3 else None
    for i in range(14): box('brass', (6.4, 0, 0), (1.2, 1.2, 1.2), G0 @ at(rz=360 / 14 * i))
    chain('iron', (22.6, -5.2, 18), (22.2, -5.6, 1), 0, 1.9, w=.34)
    for k in (-1, 1): chain('iron', (k * 9, 1.4, 28), (k * 10.4, 2, 44), 0, 3.0, w=.5); hull('brass', [(k * 9 + a, 1.4 + b, c) for a, b, c in ((-2, -2.2, 25.2), (2, -2.2, 25.2), (-2, 2.2, 25.2), (2, 2.2, 25.2), (-1, -2, 29.4), (1, -2, 29.4), (-1, 2, 29.4), (1, 2, 29.4))])


def furnace():
    """a blast furnace of the giants, 28 high: a tapering tower in brass hoops, a glowing mouth, a flue into the rock"""
    loft('dark', [(-3, 0, 0, 9.4, 9.4), (3, 0, 0, 9, 9), (3.01, 0, 0, 8.2, 8.2), (20, 0, 0, 5.4, 5.4), (20.01, 0, 0, 6.4, 6.4), (22.4, 0, 0, 6.6, 6.6), (22.41, 0, 0, 3.4, 3.4), (36, 0, 0, 3, 3)], 8, at(rz=22.5), smooth=False)
    for z in (4.6, 11.4, 17.6): hoop('brass', 8.2 - (z - 3) * .165, z, z + 1.2, 8, at(rz=22.5), .5, 8.2 - (z - 1.8) * .165)
    r = 3.4; plate('hot', [(-r, 1.2), (r, 1.2)] + [(r * math.cos(pi * i / 6), 4.6 + r * math.sin(pi * i / 6)) for i in range(7)], -8.4, -5)
    arch('stone', 3.4, 5.4, 4.6, -10.4, -5, 7, key='brass'); [slab('stone', (k * 4.5, -7.8, -2), (2.2, 5.2, 6.7), b=.2) for k in (-1, 1)]; slab('stone', (0, -9, -2), (11.4, 5.2, 3.2), b=.3)
    for i in range(3): box('iron', (-1.7 + 1.7 * i, -8.9, 4.6), (.45, .45, 7.2))
    for a in (-52,): plate('ember', [(-.7, 13.6), (.7, 13.6), (.5, 15.8), (-.5, 15.8)], -6.5, -5, at(rz=a))
    tube('brass', [(7.4, 1, 8), (10.6, 1, 8.4), (11, 1, 12), (11, 1, 34)], 1.0, 7, False); hoop('brass', 1.0, 15, 16, 7, at(11, 1, 0), .5); hoop('brass', 1.0, 24, 25, 7, at(11, 1, 0), .5)


def moulds():
    """a row of six ingot moulds fed by a stone runner behind them, 27 long, 3.4 high: the metal runs down the runner, four moulds still glow"""
    slab('dark', (0, 0, -2), (26, 7, 2.6), b=.3)
    for i in range(6):
        x = -10.4 + 4.15 * i
        for k in (-1, 1): box('stone', (x + k * 1.7, 0, 1.1), (.6, 6, 1.4)); box('stone', (x, k * 2.8, 1.1), (3.2, .6, 1.4))
        box({0: 'steel', 3: 'steel'}.get(i, 'ember'), (x, 0, .9), (2.9, 5.1, 1.2))
        if i not in (0, 3): hull('hot', [(x + a, b, c) for a in (-.6, .6) for b, c in ((1.9, 1.4), (2.6, 1.4), (3.4, 2.6), (3.4, 3.1), (4.2, 3.0))])
    runner_run(27, 5.0)


def runner_run(L, y=0, z=1.5):
    """a trough of stone blocks, L long, its metal at z + 1.4"""
    n = round(L / 4.4)
    for i in range(n):
        x = -L / 2 + L / n * (i + .5); o = .12 * (i % 2)
        box('stone', (x, y, z / 2 - 1), (L / n - .15, 3.4 + o, z + 3)); box('stone', (x, y + 1.45, z + 1.2 + o), (L / n - .2, .8, 1.6)); box('stone', (x, y - 1.45, z + .75 + o / 2), (L / n - .5, .8, .9))
    box('hot', (0, y, z + 1.15), (L + 1, 2.3, .9))


def runner():
    """a length of the runner alone, 20 long, on its way from the pool to the moulds"""
    runner_run(20)


def spill():
    """the casting floor before the great pot (fine, 0.45 high): five channels fan out from the pool of metal to pits in the floor, kerbs of
    broken stone; the middle of the hall stays free"""
    r = random.Random(21)
    for k, (a, L, w) in enumerate(((-74, 27, 1.0), (-42, 33, 1.3), (-8, 24, 1.2), (24, 33, 1.3), (56, 29, 1.0))):
        q = math.radians(a - 90); b = r.uniform(-.25, .25); c = lambda o: (lambda t: (lambda d, e: (math.cos(e) * d - math.sin(e) * o, math.sin(e) * d + math.cos(e) * o))(9 + (L - 9) * t, q + b * t + .05 * math.sin(9 * t + k)))
        flat('hot', c(-w), c(w), .16, 7)
        for s in (-1, 1):
            for i in range(6):
                if r.random() < .14: continue
                t0, t1 = i / 6 + .012, (i + 1) / 6 - .012; h = .42 + r.uniform(-.1, .03); P = [c(s * w)(t0), c(s * w)(t1), c(s * (w + 1.1 + r.uniform(-.2, .3)))(t1), c(s * (w + 1.1 + r.uniform(-.2, .3)))(t0)]
                hull('dark', [(*v, z) for v in P for z in (-.6, h)])
        x, y = c(0)(1.0); n = 9; R = 3.4 + .5 * (k % 2); E = [(x + math.cos(2 * pi * i / n) * R * r.uniform(.85, 1.1), y + math.sin(2 * pi * i / n) * R * r.uniform(.85, 1.1)) for i in range(n)]
        add('hot', [(x, y, .18)] + [(*e, .18) for e in E] + [(*e, -.6) for e in E], [(0, 1 + i, 1 + (i + 1) % n) for i in range(n)] + [(1 + n + i, 1 + n + (i + 1) % n, 1 + (i + 1) % n, 1 + i) for i in range(n)])
        for i in range(n): u, v = E[i]; crag('dark', (x + (u - x) * 1.12, y + (v - y) * 1.12, -.05), (2.5, 1.5, .9), 300 + 11 * k + i, None, (0, 0, math.degrees(math.atan2(v - y, u - x)) + 90), .08, .2)
        crag('dark', (x + .4, y - .3, .16), (R * .9, R * .7, .3), 360 + k, None, (0, 0, 40 * k), .1, .3)


def ringseg(m, r0, r1, a0, a1, n, t, M):
    """a closed piece of a flat ring round Z between two bearings (degrees), t thick"""
    V = []
    for i in range(n + 1):
        a = math.radians(a0 + (a1 - a0) * i / n); V += [(math.cos(a) * r, math.sin(a) * r, z) for r, z in ((r0, -t / 2), (r1, -t / 2), (r1, t / 2), (r0, t / 2))]
    add(m, V, [(4 * i + e, 4 * i + (e + 1) % 4, 4 * i + 4 + (e + 1) % 4, 4 * i + 4 + e) for i in range(n) for e in range(4)] + [(3, 2, 1, 0), (4 * n, 4 * n + 1, 4 * n + 2, 4 * n + 3)], False, M)


def millhall():
    """the hammer mill of the old smiths, fallen in, 50 wide, 31 high: two square columns still bear a length of the beam, the next length has slid down on the
    stump of the third; under it the great cracked gear wheel, behind its spokes one cleft with embers; in the left bay the trip hammer rests on its block"""
    r = random.Random(8)
    for x in (-20.5, -3.5):
        slab('dark', (x, 0, -3), (8.6, 8.4, 5), b=.4); slab('stone', (x, 0, 1.9), (7, 7, 1.7), b=.3); slab('stone', (x, 0, 3.5), (5.6, 5.6, 17.6), b=.05)
        for z in (6.4, 17.6): box('brass', (x, 0, z), (6.2, 6.2, 1.1))
        slab('dark', (x, 0, 20.8), (7.4, 7.4, 2), b=.3); slab('stone', (x, 0, 22.7), (9.4, 8.6, 2.2), b=.3)
    for x0, x1, k in ((-26.4, -16.0, 0), (-15.8, -6.4, 1), (-6.2, 1.4, 0)):  # the beam on the columns: three stones, a frieze, a cornice that has lost a piece
        slab('stone', ((x0 + x1) / 2, .2 * k, 24.9), (x1 - x0, 6.6, 3.7), b=.15); slab('dark', ((x0 + x1) / 2, .2 * k, 28.5), (x1 - x0 + .1, 8.2 - .5 * k, 2.3), b=.35)
    box('brass', (-13.6, -3.35, 26.7), (23.4, .5, .7)); crag('stone', (2.2, 0, 26.6), (3.4, 5.6, 3.6), 31, None, (0, 14, 6), .2, .3)
    B = at(12.0, 1.6, 16.0, ry=40)  # the length that has slid down: its upper end behind the capital, its lower end on the stump
    slab('stone', (0, 0, -1.9), (25, 6.2, 3.7), B, .2); slab('dark', (-2.2, 0, 1.75), (19, 7.6, 2.0), B, .35); box('brass', (-1.5, -3.1, 0), (18, .5, .7), B)
    slab('dark', (22, 0, -3), (8.6, 8.4, 5), b=.4); slab('stone', (22, 0, 1.9), (7, 7, 1.7), b=.3); hull('stone', [(22 + x, y, z) for x, y, z in ((-2.8, -2.8, 3), (2.8, -2.8, 3), (2.8, 2.8, 3), (-2.8, 2.8, 3), (-2.8, -2.8, 7.4), (2.8, -2.8, 5.2), (2.8, 2.8, 6.6), (-2.8, 2.8, 9.4), (.4, 0, 9.0))])
    # the back of the mill: courses of squared stone that break off, the cleft in the open bay
    for row, xs in enumerate(((-16, -9.2, 0.6, 18.4), (-13.4, -7.6, 18.0), (-16.4, -10.4))):
        for x in xs: slab('stone' if (row + round(x)) % 3 else 'dark', (x, 4.2, -1.5 + 3.5 * row), (5.8, 4.4, 3.4), None, .3, (0, 0, r.uniform(-3, 3)))
    Z = [-2, 3.2, 7.4, 11.2, 15.2, 19.0]; X = [9.4, 11.4, 8.8, 10.8, 8.2, 9.0]; W = [2.2, 2.5, 2.1, 1.9, 1.2, .1]
    for z0, z1, x0, x1, w0, w1 in zip(Z, Z[1:], X, X[1:], W, W[1:]):
        hull('ember', [(x + k * (w + e), y, z) for z, x, w in ((z0, x0, w0), (z1, x1, w1)) for k in (-1, 1) for y, e in ((3.4, 0), (6, 1))])
        for k in (-1, 1): hull('dark', [(x + k * (w + o), y, z) for z, x, w in ((z0 - .1, x0, w0), (z1 + .2, x1, w1)) for o, y in ((0, 2.5), (.2, 7), (3.4, 1.4 + .8 * math.sin(z0 + k)), (5.4, 7))])
    # the wheel: its rim broken in two pieces, the smaller one has dropped; five spokes, one of them lost
    Q = at(11.6, -3.9, 9.0, rx=78); q = Q @ at(.5, -1.3, .5, rz=-5)
    ringseg('brass', 7.0, 9.2, 62, 296, 12, 2.0, Q); ringseg('brass', 7.0, 9.2, 303, 398, 5, 2.0, q)
    for i in range(15):
        a = 24 * i + 8
        if 40 < a < 62: continue
        box('brass', (10.0, 0, 0), (2.2, 1.9, 1.7), (Q if 62 <= a <= 296 else q) @ at(rz=a))
    for a in (90, 162, 234): box('brass', (4.4, 0, 0), (5.8, 1.7, 1.2), Q @ at(rz=a))
    box('brass', (3.0, 0, 0), (3.2, 1.7, 1.2), Q @ at(rz=306)); cyl('dark', (0, 0, -2.4), 2.5, 5.2, 8, 2.1, Q); cyl('brass', (0, 0, 1.9), 1.3, 1.2, 6, M=Q)
    # the trip hammer: a banded head on its block, the helve back into the wall
    slab('dark', (-12, -3.4, -2), (6.4, 6.0, 4.6), b=.4); slab('dark', (-12, -3.4, 2.5), (4.6, 4.4, 1.4), b=.3)
    H = at(-12, -3.4, 4.0, rx=-7); hull('dark', [(x, y, z) for z, a in ((0, 1.9), (1.4, 2.6), (6.0, 2.6), (7.2, 2.0)) for x in (-a, a) for y in (-a, a)], H); [box('brass', (0, 0, z), (5.6, 5.6, .8), H) for z in (1.9, 5.2)]
    box('stone', (0, 5.6, 3.7), (1.9, 7.4, 2.1), H); [slab('stone', (-12 + k * 2.6, 2.0, -2), (1.9, 3.0, 12.4), b=.2) for k in (-1, 1)]; cyl('brass', (-15.6, 2.0, 7.9), .8, 7.2, 6, rot=(0, 90, 0))
    for i, (x, y, a) in enumerate(((3.6, -6.2, 2.6), (19.0, -6.6, 3.2), (24.6, -5.0, 2.2), (-4.6, -6.0, 1.7))): crag('stone' if i % 2 else 'dark', (x, y, a * .15), (a * 1.4, a, a), 40 + i, None, (8 * i, 10, 47 * i), .14, .25)


def battery():
    """three blast furnaces of the giants side by side, 58 wide: the tall one between two lower ones, one brass main feeds air to all three, their metal runs
    down three spouts into one gutter and along it to a basin. No pair of openings over a mouth (that makes a face)"""
    def oven(x, y, R, h, r, rz, flue):
        M = at(x, y, 0, rz=rz); q = at(rz=22.5); k = 1 / math.cos(pi / 8); w = lambda z: R * (1 - .36 * max(0, z - 4) / (h - 4))
        loft('stone', [(-3, 0, 0, R * 1.16, R * 1.16), (3.2, 0, 0, R * 1.12, R * 1.12), (4, 0, 0, R * 1.02, R * 1.02)], 8, M @ q, smooth=False)
        loft('dark', [(3.9, 0, 0, R, R), (h, 0, 0, w(h), w(h)), (h + .01, 0, 0, w(h) * 1.2, w(h) * 1.2), (h + 2.2, 0, 0, w(h) * 1.24, w(h) * 1.24), (h + 5.4, 0, 0, w(h) * .56, w(h) * .56), (flue, 0, 0, w(h) * .5, w(h) * .5)], 8, M @ q, smooth=False)
        for z in (h * .52, h * .8): hoop('brass', w(z), z, z + 1.3, 8, M @ q, .5, w(z + 1.3))
        f = -R / k * 1.0; z = 4.2; plate('hot', [(-r, 2.0), (r, 2.0)] + [(r * math.cos(pi * i / 6), z + r * math.sin(pi * i / 6)) for i in range(7)], f - .7, f + 3, M)
        arch('stone', r, r + 1.9, z, f - 2.4, f + 3, 7, 0, M, key='brass'); [slab('stone', (s * (r + 1.0), f - .2, -2), (2.0, 4.6, 6.3), M, .2) for s in (-1, 1)]
        for i in range(3): box('dark', ((i - 1) * r * .5, f - 1.3, 4.3), (.45, .45, r * 2 - .4), M)
        slab('stone', (0, f - 1.6, -2), (r * 2 + 1.6, 4.4, 3.4), M, .25); return M, f
    ovens = ((-20.5, 1.5, 7.6, 14.5, 2.7, 12, 34), (0, 2.6, 10.2, 21, 3.7, 0, 44), (20.0, 1.0, 7.0, 12.5, 2.5, -12, 34))
    for o in ovens:
        M, f = oven(*o); x, y = (M @ Vector((0, f - 3.4, 0)))[:2]
        hull('hot', [(x + a, y + b, c) for a in (-.75, .75) for b, c in ((1.8, 1.75), (0, 1.75), (-.9, .9), (1.8, .8))])
    # the main, and a bent pipe from it into the shoulder of every furnace; a stop wheel on the middle one
    tube('brass', [(-29.5, 8, 12), (-29.4, 3, 16.6), (-26, -2.6, 19.4), (-20.5, -5.0, 19.8), (-10, -7.8, 19.8), (0, -8.6, 19.8), (10, -7.2, 19.8), (20, -4.6, 19.8), (25.6, -2.0, 19.4), (28.8, 3, 18.8), (30, 9, 18)], 1.45, 7)
    for x, y0, z1, y1 in ((-20.5, -5.0, 15.4, -3.6), (20.0, -4.6, 13.2, -3.4)): tube('brass', [(x, y0, 19.6), (x, y1, z1 - 2)], [1.1, 1.0], 6)
    for x in (-9.6, 9.6): hoop('brass', 1.45, -.7, .7, 7, at(x, -7.75 if x < 0 else -7.25, 19.8, rz=(-14 if x < 0 else 14)) @ at(ry=90), .55)
    # the gutter: blocks on both sides, no two alike, the metal between them, a basin at its end
    r = random.Random(4); P = [(-24.5, -9.0), (-12, -11.3), (0, -12.2), (12, -11.3), (23.5, -9.2)]
    for i, (a, b) in enumerate(zip(P, P[1:])):
        L = math.hypot(b[0] - a[0], b[1] - a[1]); T = at((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, 0, rz=math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))); box('hot', (0, 0, .5), (L + .5, 1.7, 1.0), T)
        for e in (-1, 1):
            for j in range(2): slab('stone', ((j - .5) * L / 2, e * 1.45, -1.4), (L / 2 - .2, 1.3 + r.uniform(0, .3), (2.6 if e > 0 else 1.9) + r.uniform(-.1, .3)), T, .2)
    n = 9; c = (27.2, -7.6); add('hot', [(*c, .9)] + [(c[0] + math.cos(2 * pi * i / n) * 3.1, c[1] + math.sin(2 * pi * i / n) * 3.1, z) for z in (.9, -.8) for i in range(n)], [(0, 1 + i, 1 + (i + 1) % n) for i in range(n)] + [(1 + n + i, 1 + n + (i + 1) % n, 1 + (i + 1) % n, 1 + i) for i in range(n)] + [tuple(range(2 * n, n, -1))])
    for i in range(n):
        a = 2 * pi * (i + .5) / n
        if i != 3: slab('stone', (c[0] + math.cos(a) * 3.7, c[1] + math.sin(a) * 3.7, -1), (1.5, 2.6, 2.6 + r.uniform(-.4, .5)), None, .3, (r.uniform(-4, 4), 0, math.degrees(a)))


def hopper():
    """the ore bin of the smelter on its staging, 15 wide, 25 high: a banded timber bin heaped with ore, a chute down to the pile before it"""
    for x in (-5.6, 5.6):
        for y in (-3.4, 4): hull('timber', [(x * k + a, y * (1 + .1 * (k - 1)) + b, z) for k, z in ((1.12, -2), (.96, 14)) for a in (-.75, .75) for b in (-.75, .75)])
        tube('timber', [(x * 1.05, -3.4, 2.4), (x * .98, 4, 11.6)], .5, 4, False)
    box('timber', (0, -3.6, 12.6), (14.4, 1.5, 1.5)); box('timber', (0, 4, 12.6), (14.4, 1.5, 1.5)); box('timber', (0, -3.7, 3.6), (12.6, .9, 1.0))
    A, B = [(-4.4, -3.2, 13.2), (4.4, -3.2, 13.2), (4.4, 4.2, 13.2), (-4.4, 4.2, 13.2)], [(-7.4, -5.6, 21.6), (7.4, -5.6, 21.6), (7.4, 5.4, 21.6), (-7.4, 5.4, 21.6)]
    add('timber', A + B, [(3, 2, 1, 0), (4, 5, 6, 7)] + [(i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i) for i in range(4)])
    for t in (.12, .82):
        c = [Vector(a).lerp(Vector(b), t) for a, b in zip(A, B)]; w, d = c[1].x + .3, (c[2].y - c[0].y) / 2 + .3; m = (c[2].y + c[0].y) / 2
        box('brass', (0, m - d, c[0].z), (2 * w, .5, 1.1)); box('brass', (0, m + d, c[0].z), (2 * w, .5, 1.1)); [box('brass', (k * w, m, c[0].z), (.5, 2 * d, 1.1)) for k in (-1, 1)]
    for x in (-3.7, 0, 3.7): box('timber', (x, -4.7, 17.4), (.7, .7, 8.4), None, (16, 0, 0))
    r = random.Random(9)
    for i, (x, y, a) in enumerate(((-3.6, -1, 4.6), (2.6, -1.4, 5.2), (0, 2, 5.6), (5, 1.6, 3.4))): crag('dark', (x, y, 21.8 + a * .16), (a * 1.25, a, a), 150 + i, None, (9 * i, 12, 50 * i), .14, .3)
    hull('timber', [(x, y, z) for x in (-2.2, 2.2) for y, z in ((-2.4, 13.6), (-2.4, 12.8), (-7.6, 6.6), (-7.6, 5.8))]); [hull('brass', [(k * x, y, z) for x in (2.1, 2.6) for y, z in ((-2.4, 14.8), (-2.4, 12.6), (-7.8, 7.8), (-7.8, 5.6))]) for k in (-1, 1)]
    for i, (x, y, a) in enumerate(((0, -8.0, 4.2), (-3.4, -6.6, 3.2), (3.3, -7.2, 3.0), (.8, -10.4, 2.0))): crag('dark', (x, y, a * .22), (a * 1.3, a * 1.1, a), 160 + i, None, (11 * i, 8, 63 * i), .14, .3)


# ------------------------------------------------------------------------------------------------------ 5 the Foundry
def garm(M):
    """an arm of the golem, hanging from the shoulder at the origin, 19 long: rough plates on a dark core"""
    limb('dark', [(0, 0, 1), (-.3, -.2, -5), (-.4, .2, -9), (-.4, -1.2, -15)], [2.2, 1.9, 1.7, 2.0], 7, M)
    for c, s, q in (((-.3, .1, -4.6), (5.2, 5.6, 5.6), (4, 5, 6)), ((-.9, -2.0, -3.6), (3.8, 2.4, 4.6), (-8, 8, 0)), ((-.3, -.1, -8.5), (4.9, 5.0, 3.6), (0, 0, 14)),
                    ((-.5, -.9, -12.0), (6.0, 6.0, 6.6), (-6, -4, -5)), ((-1.3, -3.4, -11.6), (4.0, 2.2, 5.4), (-8, 6, 0)), ((1.6, -2.6, -13.2), (2.8, 3.0, 4.2), (0, -8, 10)), ((-.5, -1.8, -17.0), (5.4, 5.0, 3.8), (-8, 0, 0))):
        crag('stone', c, s, int(c[2] * 7 + c[0] * 3), M, q)
    for i in range(4): crag('stone', (-2.5 + 1.35 * i, -3.9, -17.5 - .25 * (i in (1, 2))), (1.4, 2.0, 3.4), 60 + i, M, (12, 0, 0), .08)
    crag('stone', (2.4, -2.8, -16.6), (1.5, 2.6, 2.4), 66, M, (0, 0, -20))
    for x, z in ((-2.6, -9.6), (1.9, -9.2)): box('brass', (x, -2.2, z), (.6, .7, 2.2), M, (-6, 0, 0))  # the clamps at the elbow


def crack(path, w):
    """a glowing split over whatever stone is drawn there already: a ragged strip (x, z) laid on the front of the surface, pointed at both ends"""
    from mathutils.bvhtree import BVHTree
    V, F_ = G['hewn']; T = BVHTree.FromPolygons([Vector(v) for v in V], [f for f, _ in F_]); r = random.Random(round(path[0][0] * 10)); P = []
    for (a, b), (c, d) in zip(path, path[1:]):
        n = max(2, round(math.hypot(c - a, d - b) / .55)); P += [(a + (c - a) * i / n, b + (d - b) * i / n) for i in range(n)]
    P.append(path[-1]); N = len(P) - 1; rows = []
    for i, (x, z) in enumerate(P):
        (a, b), (c, d) = P[max(0, i - 1)], P[min(N, i + 1)]; L = math.hypot(c - a, d - b) or 1; h = w * .5 * min(1, .12 + 3.2 * min(i, N - i) / N) * r.uniform(.75, 1.2); row = []
        for k in (-1, 0, 1):
            u, v = x - (d - b) / L * h * k, z + (c - a) / L * h * k; hit = T.ray_cast(Vector((u, -30, v + 1.4)), Vector((0, 1, 0)))[0]; row.append((u, hit.y - .1, v + 1.4) if hit else None)
        ok = None not in row and max(v[1] for v in row) - min(v[1] for v in row) < 1.3
        if not ok or rows and abs(row[1][1] - rows[-1][1][1]) > 1.3:  # torn where the plates step back
            shut(rows); rows = []
        if ok: rows.append(row + [(x, row[1][1] + 1.2, z + 1.4)])
    shut(rows)


def shut(rows):
    """a closed splinter through rows of four points"""
    n = len(rows) - 1
    if n > 0: add('ember', [v for row in rows for v in row], [(4 * i + k, 4 * i + (k + 1) % 4, 4 * i + 4 + (k + 1) % 4, 4 * i + 4 + k) for i in range(n) for k in range(4)] + [(3, 2, 1, 0), (4 * n, 4 * n + 1, 4 * n + 2, 4 * n + 3)])


def golem():
    """the unfinished golem, 27 high, in its scaffold: overlapping plates of rough basalt on a dark body, shoulders 32 wide, the small head sunk
    between them; the embers show between the ribs of the open chest and in the splits of its joints; the right arm lies on its trestles (armcart)"""
    slab('dark', (0, 0, -3), (27, 17, 4.4), b=.5); box('brass', (0, 0, .8), (27.4, 17.4, .5)); F = at(0, 1.4, 1.4)
    # the raw block it is hewn from still stands behind it and on its right, dark and stepped
    for c, s_, q in (((0, 5.4, 9), (36, 3.4, 20), 0), ((1.6, 5.4, 23), (33.5, 3.0, 13), 1), ((4, 5.4, 32), (22, 2.8, 8), -3), ((13.4, 2.0, 6), (5.4, 7, 14), 4)): crag('soot', c, s_, int(c[2]) + 200, F, (0, q, 0), .05, .12)
    loft('dark', [(12.4, 0, .3, 4.6, 3.0), (16, 0, .3, 5.0, 3.2), (19, 0, .2, 8.2, 3.5), (22, 0, .3, 10, 3.8), (24.4, 0, .8, 8, 3.2), (26, 0, 1.0, 3, 2)], 10, F, smooth=False)
    P = lambda c, s, q=(0, 0, 0), m='stone', j=.13, b=.2: crag(m, c, s, round(c[0] * 11 + c[1] * 5 + c[2] * 3), F, q, j, b)
    for k in (-1, 1):
        limb('dark', [(k * 5, 0, 1), (k * 5, 0, 7), (k * 4, 0, 13)], [1.9, 1.9, 2.3], 7, F)
        P((k * 5.1, -1.2, 1.3), (6.2, 8.6, 3.0)); P((k * 5.0, -.2, 5.2), (5.2, 5.6, 5.0), (0, k * 3, 4)); P((k * 5.3, -2.9, 5.2), (3.8, 1.9, 5.0), (4, k * 4, k * 8)); P((k * 4.9, -2.3, 8.7), (4.6, 3.4, 2.8), (0, k * -5, 0))
        P((k * 4.4, -.1, 11.2), (5.8, 5.8, 4.6), (0, k * 6, 0)); P((k * 5.4, -2.7, 11.6), (3.8, 2.0, 4.2), (-6, k * 10, k * 10))
        P((k * 7.9, -2.7, 21.4), (6.0, 4.6, 6.4), (-4, k * 7, k * 14)); P((k * 5.2, -2.2, 24.3), (8.2, 5.4, 2.6), (6, k * 13, k * 5)); P((k * 7.0, -1.8, 17.5), (4.6, 5.2, 3.6), (0, k * 16, k * 10)); P((k * 3.3, -2.5, 14.6), (3.8, 2.6, 2.6), (0, k * 8, k * 12))
    P((0, -.2, 13.3), (9.6, 6.4, 3.2)); P((.3, -3.0, 13.0), (4.4, 2.2, 3.0)); P((0, 1.2, 25.6), (8.4, 4.4, 2.8))
    plate('ember', [(-3.2, 16.6), (3.2, 16.6), (4.9, 23), (-4.9, 23)], -4.0, -3.0, F)  # the embers behind the ribs
    r = random.Random(4)
    for k in (-1, 1):
        for i in range(4):
            z = 17.1 + 1.72 * i; w = 3.2 + .5 * i; a, b, c = [r.uniform(-.14, .14) for _ in range(3)]
            hull('stone', [(k * x, y, zz) for x, y, zz in ((.9, -5.2, z - .3 + a), (.9, -5.2, z + .4 + b), (w + 1, -4.4, z + .2 + c), (w + 1, -4.4, z + 1.2 + a), (w * .55, -5.5, z - .1), (w * .55, -5.5, z + .75), (.9, -4.2, z - .2), (w + 1, -3.4, z + .3), (.9, -4.2, z + .3), (w + 1, -3.4, z + 1.05))], F)
    for z, w, h in ((17.4, 1.3, 2.0), (19.4, 1.1, 2.3), (21.8, 1.5, 2.7)): P((.15 * math.sin(z), -5.2, z), (w, 1.5, h), (0, 6 * math.sin(z * 2), 0), 'dark')
    P((0, -3.6, 26.4), (5.2, 5.2, 4.8), (10, 0, 0)); P((-.1, -6.4, 27.2), (5.6, 2.0, 1.9), (12, 3, 0), j=.12, b=.3); P((.1, -6.0, 24.6), (4.2, 2.2, 2.2), (0, -4, 0), j=.12, b=.3); box('dark', (0, -5.9, 26.0), (4.2, .9, 1.0), F, (0, 2, 0)); [box('ember', (k * 1.05, -6.3, 26.0), (1.1, .3, .4), F, (0, k * 8, 0)) for k in (-1, 1)]  # the head, bowed
    garm(F @ at(-12.4, -.6, 21.6, ry=-9)); P((-10.6, -1.6, 21.6), (4.6, 5.0, 5.0), (0, 10, 0)); P((-12.6, -.1, 22.4), (7.0, 7.2, 5.8), (0, -8, 0)); P((-13.0, -.3, 25.0), (6.4, 6.8, 2.4), (4, -16, 6)); P((-14.4, -1.6, 20.2), (4.6, 5.0, 3.4), (0, -10, 8))
    P((10.8, 0, 22.8), (3.8, 6.8, 6.4), (0, 6, 0)); P((11.2, -.4, 25.6), (4.8, 6.2, 1.8), (4, 14, 0)); lathe('brass', [(1.9, 0), (2.6, 0), (2.6, 1.1), (1.9, 1.1)], 9, F @ at(12.3, 0, 22.6, ry=90), False); cyl('dark', (12.3, 0, 22.6), 1.9, .5, 9, M=F, rot=(0, 90, 0))
    for x, y, z, q in ((-3.6, -4.3, 23.6, 10), (4.0, -4.2, 16.2, -12), (6.4, -5.0, 19.0, 14)): box('brass', (x, y, z), (2.2, .6, .7), F, (0, q, 0))  # clamps
    # the splits: along the joints, no two alike (pairs of the same bend looked like painted signs)
    for q, w in (([(-15.4, 24.4), (-14.2, 23.7), (-13.1, 23.6), (-11.6, 22.6), (-10.7, 22.4), (-9.4, 21.2)], .62), ([(-11.6, 22.6), (-11.9, 21.0), (-11.3, 19.6), (-11.5, 18.2)], .42), ([(8.0, 25.4), (8.9, 24.4), (9.1, 22.8), (9.7, 21.4), (9.6, 19.4)], .6),
                 ([(-15.8, 12.9), (-14.3, 12.6), (-13.0, 12.9), (-11.4, 12.3), (-10.4, 12.4)], .7), ([(-12.8, 12.7), (-13.2, 11.2), (-12.8, 9.4), (-13.1, 7.8)], .4), ([(-7.2, 13.1), (-5.8, 12.8), (-4.6, 13.2), (-3.0, 12.7), (-.8, 12.9), (1.0, 12.3)], .55),
                 ([(2.4, 9.3), (3.8, 9.5), (5.0, 9.1), (6.2, 9.4), (7.4, 9.0)], .7), ([(5.2, 9.2), (5.6, 7.6), (5.1, 6.2), (5.5, 4.4)], .4), ([(-6.6, 9.9), (-5.6, 8.6), (-5.4, 7.0), (-4.6, 5.8)], .5)):
        crack(q, w)
    # the scaffold of fresh timber: two narrow towers well off the body, a ladder up the right one; nothing crosses the golem
    for x in (-19.6, 19.6):
        for y in (-8.6, 6.4): tube('timber', [(x, y, -2), (x, y, 29)], .55, 5, False)
        for z in (10, 20.6):
            box('timber', (x, -1, z), (.9, 16.6, .9)); [box('timber', (x - (.2 + 1.3 * j) * (1 if x > 0 else -1), -1 + .3 * (j % 2), z + .65), (1.2, 15.6 + (j % 2), .4)) for j in range(2)]
        tube('timber', [(x, -8.4, .4), (x, 6.2, 9.6)], .3, 4, False); tube('timber', [(x, 6.2, 10.8), (x, -8.4, 20)], .3, 4, False)
    box('timber', (0, 6.4, 28.4), (40.5, 1.0, 1.2))
    for k in (-1, 1): tube('timber', [(18.9 + k * .95, -11.6, -1), (18.9 + k * .95, -9.4, 13)], .26, 4, False)
    for i in range(7): box('timber', (18.9, -11.4 + .22 * i, .9 + 1.55 * i), (1.9, .35, .35))
    for x in (-5, 5): chain('iron', (x * 1.2, 6.2, 28.2), (x, 4.6, 25.4), 0, 1.4, w=.26)


def armcart():
    """the golem's right arm on two low trestles, 22 long, 9 high"""
    garm(at(-9.6, 0, 5.7, ry=-90)); crag('stone', (-9.4, .2, 5.4), (4.4, 5.6, 5.6), 71)
    for x in (-5.6, 6.6):
        box('timber', (x, 0, 2.6), (1.4, 8.4, 1.1)); [tube('timber', [(x + e * .3, k * 2.8, 2.4), (x + e * 1.2, k * 3.6, -1.4)], .42, 4, False) for k in (-1, 1) for e in (-1, 1)]
    for k in (-1, 1): box('timber', (.5, k * 3.3, .7), (14, .5, .7))


def gantry():
    """a travelling hoist along the wall over the casting pit: two heavy posts, twin beams 32 long, a trolley, an empty hook; 26 high"""
    for x in (-13, 13):
        slab('dark', (x, 1, -3), (6.4, 6.4, 5), b=.5); [box('wood', (x, 1 + k * 1.5, 12), (2.0, 1.7, 21)) for k in (-1, 1)]; [box('brass', (x, 1, z), (2.6, 5.2, 1.1)) for z in (5, 13, 20)]; box('wood', (x, 3, 22.8), (2.6, 11, 1.8))
        hull('wood', [(x + (-1 if x > 0 else 1) * a, 1 + b, c) for a, c in ((0, 15), (0, 17.4), (6, 23), (8, 23)) for b in (-.6, .6)])
    for k in (-1, 1): box('wood', (0, 1 + k * 1.6, 24.4), (33, 1.3, 2.2)); box('dark', (0, 1 + k * 1.6, 25.8), (33, .7, .6))
    slab('dark', (4, 1, 26), (6, 5.4, 2.2), b=.4); [lathe('brass', [(.4, -.5), (1.3, -.5), (1.3, .5), (.4, .5)], 9, at(4 + a, 1 + k * 1.7, 26.4, rx=90), False) for a in (-2.2, 2.2) for k in (-1, 1)]
    [chain('iron', (4 + a, 1, 26), (4 + a, 1, 21.6), 0, 1.3, w=.24) for a in (-.7, .7)]; hull('brass', [(4 + a, 1 + b, c) for a, c in ((-1.6, 19.6), (1.6, 19.6), (-1.8, 22.2), (1.8, 22.2), (0, 18.4)) for b in (-.7, .7)])
    tube('dark', [(4, 1, 19), (4, 1, 17.4), (5.3, 1, 16), (4.6, 1, 14.2), (3.0, 1, 14.1), (2.2, 1, 15.4)], [.5, .5, .65, .7, .5, .12], 6, False)


def castfloor():
    """the floor of the Foundry (fine, 0.4 high): a burnt casting bed of black sand 34 x 25 with the prints of ingots, and the rails from the gate to
    the golem beside it"""
    r = random.Random(11); n = 18; E = [(math.cos(2 * pi * i / n) * 16.6 * r.uniform(.93, 1.05), math.sin(2 * pi * i / n) * 12 * r.uniform(.93, 1.05)) for i in range(n)]
    add('soot', [(0, 0, .12)] + [(x, y, .12) for x, y in E] + [(x, y, -.6) for x, y in E], [(0, 1 + i, 1 + (i + 1) % n) for i in range(n)] + [(1 + n + i, 1 + n + (i + 1) % n, 1 + (i + 1) % n, 1 + i) for i in range(n)])
    for i in range(n):  # the kerb: two stones are gone
        (a, b), (c, d) = E[i], E[(i + 1) % n]
        if i not in (4, 11): crag('stone', ((a + c) / 2 * 1.05, (b + d) / 2 * 1.05, -.1), (math.hypot(c - a, d - b) * .98, 2.0, 1.1), i, None, (0, 0, math.degrees(math.atan2(d - b, c - a))), .05, .12)
    for x, y, q in ((-7, 3, 8), (-1, 3.6, 4), (5, 3.2, -4), (-6.4, -4, 5), (6.4, -4.4, 10)): box('stone', (x, y, .1), (4.6, .3, .3), None, (0, 0, q)); box('stone', (x + .2, y - 3, .1), (4.6, .3, .3), None, (0, 0, q)); [box('stone', (x + k * 2.3, y - 1.5, .1), (.3, 3.1, .3), None, (0, 0, q)) for k in (-1, 1)]
    for a, b in ((-6.6, 1.4), (5, 1.6)): box('ember', (a, b, .14), (3.6, 1.8, .14), None, (0, 0, 4))
    for x in (21.4, 26.6): box('iron', (x, 1, .06), (.55, 96, .6))
    for i in range(20): box('soot', (24 + r.uniform(-.2, .2), -45.5 + 4.8 * i, -.12), (9, 1.5, .5), None, (0, 0, r.uniform(-3, 3)))


def paving():
    """the old paving of the Armoury (fine, 0.35 high): rings of worn slabs round a round slab, no sign, stones missing towards the edge; 52 across"""
    r = random.Random(6); cyl('stone', (0, 0, -.6), 5.6, .95, 12)
    for q, (r0, r1, n) in enumerate(((6.2, 11.4, 10), (12.0, 17.2, 16), (17.8, 22.0, 22), (22.6, 26.4, 26))):
        for i in range(n):
            if r.random() < (0, .04, .16, .42)[q]: continue
            a, b = 2 * pi * (i + q * .3) / n, 2 * pi * (i + 1 + q * .3) / n; g = .35 / r1; h = .32 + r.uniform(-.1, .04); m = 'stone' if r.random() < .8 else 'dark'
            V = [(math.cos(t) * u, math.sin(t) * u) for t, u in ((a + g, r0), (a + g, r1 + r.uniform(-.4, .1)), (b - g, r1 + r.uniform(-.4, .1)), (b - g, r0))]
            add(m, [(*v, -.6) for v in V] + [(*v, h) for v in V], [(4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])


GOLEM = [(-7.2, 2.4), (-2.4, 2.4), (-1.9, 10.4), (1.7, 10.4), (2.2, 2.4), (7.0, 2.4), (7.2, 9.6), (6.0, 14.6), (7.4, 17.4), (8.0, 15.6), (6.9, 11.6), (7.4, 6.8), (10.4, 6.4), (11.6, 8.4), (11.4, 15.4), (12.2, 20.6), (10.6, 24.4), (6.2, 25.8), (2.4, 25.4), (1.9, 27.4), (-1.7, 27.6), (-2.4, 25.4),
         (-6.4, 26.0), (-10.8, 24.0), (-12.2, 20.2), (-11.4, 15.2), (-11.8, 8.2), (-10.2, 6.2), (-7.4, 6.8), (-7.0, 11.8), (-8.0, 15.4), (-7.4, 17.6), (-6.2, 14.4), (-7.4, 9.4)]


def mould():
    """half of the golem's casting mould leaning on the wall, 30 x 31: six plates of stone clamped together, the hollow of the giant 2 deep in it, a
    crust of metal still glowing at its bottom"""
    from mathutils.geometry import tessellate_polygon
    M = at(0, 0, -1, rx=-5); slab('dark', (0, 4.0, 0), (30, 3.4, 31), M, .4); O = [(-15, 0), (15, 0), (15, 31), (-15, 31)]; H = [(x * 1.02, z) for x, z in GOLEM]
    T = tessellate_polygon([[Vector((x, 0, z)) for x, z in O], [Vector((x, 0, z)) for x, z in H]]); V = O + H; n = len(H)
    add('stone', [(x, .3, z) for x, z in V], [tuple(t) for t in T], False, M); add('stone', [(x, .3, z) for x, z in O] + [(x, 3, z) for x, z in O], [(i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i) for i in range(4)], False, M)
    add('stone', [(x, .3, z) for x, z in H] + [(x * .97, 2.6, z) for x, z in H], [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], False, M)
    for x0, x1, z in ((-15, -11.9, 13.6), (11.6, 15, 13.6), (-15, -12, 21.6), (12, 15, 21.6), (-7.6, 7.6, 13.0)): box('dark', ((x0 + x1) / 2, .3 if abs(x0) > 8 else 2.3, z), (x1 - x0, .5, .45), M)  # the joints of the plates
    for x, z, h in ((0, 1.2, 2.4), (0, 29.4, 3), (.1, 18, 15)): box('dark', (x, .3 if h < 5 else 2.3, z), (.45, .5, h), M)
    for x, z in ((-13.4, 13.6), (13.4, 13.6), (-13.4, 21.6), (13.4, 21.6), (0, 29.4), (0, 1.3)): box('brass', (x, .1, z), (2.6, .9, 1.6) if abs(x) < 1 else (1.6, .9, 2.8), M)  # clamps
    for x0, z0, x1, z1, y in ((-7.0, 17.6, -.4, 24.6, 1.9), (.5, 18.2, 7.0, 24.2, 2.1), (-6.6, 3.4, -2.8, 9.6, 1.9), (2.8, 5, 6.6, 10.4, 2.0), (-11.0, 7.4, -8.0, 13.8, 2.0), (8.2, 8.6, 10.9, 14.6, 1.9), (-3.4, 11.4, 3.6, 16.6, 2.0)):
        hull('dark', [(x, yy, z) for yy, g in ((y, .5), (2.7, 0)) for x in (x0 + g, x1 - g) for z in (z0 + g, z1 - g)], M)  # the print of the golem's plates
    for x0, x1, s_ in ((-7.0, -2.5, 1), (2.3, 6.8, 2)): hull('ember', [(x, y, z) for x, z in ((x0, 2.3), (x1, 2.3), (x1 + .1, 3.3 + .5 * s_), (x0 * .7 + x1 * .3, 3.0 + .8 * (3 - s_)), (x0, 3.2)) for y in (1.0, 2.6)], M)
    hull('dark', [(-6.2, .8, 2.2), (-3.4, .8, 2.2), (-5, .7, 3.2), (-6, 1.8, 3.8), (-3.6, 1.8, 3.4)], M); crag('stone', (12.6, -2.2, .9), (4.4, 3.2, 3.2), 9, None, (10, 14, 30)); box('dark', (0, 5, 4), (24, 5, 10), M)


# ------------------------------------------------------------------------------------------------------- 6 the Armoury
def canopy():
    """the niche of an armour: plinth, two posts, a stone canopy with a brass edge"""
    slab('dark', (0, 1, -3), (17, 9.6, 4.6), b=.5); [slab('stone', ((0, -3.7, 3.7)[j] if n == 2 else (-4.6, 0, 4.6)[j], 4.2 - .3 * ((i + j) % 2), 1.6 + 4.2 * i), ((7.2, 7.2)[0] if n == 2 else 4.4, 2.2, 4.0), b=.3) for i, n in enumerate((3, 2, 3, 2, 3)) for j in ((1, 2) if n == 2 else (0, 1, 2))]; box('dark', (0, 5.6, 12), (15, 1, 24)); [slab('dark', (k * 7.6, 2.4, 1.6), (2.0, 5.6, 21), b=.1) for k in (-1, 1)]; slab('stone', (0, 1.8, 22.4), (18, 8.4, 2.2), b=.4); box('brass', (0, -2.2, 23.4), (16.6, .7, 1)); return at(0, .2, 1.6)


def sword(M, L=17):
    """a giant's sword, point down on the plinth: a ridged blade, a broad guard, a wound grip"""
    n = [(-.95, 1.6), (0, 0), (.95, 1.6), (1.15, L * .7), (-1.15, L * .7)]
    for k in (-1, 1): hull('steel', [(0, 0, 0), (k * .95, 0, 1.6), (k * 1.2, 0, L * .7), (0, -.45, 2.2), (0, -.5, L * .7), (0, .45, 2.2), (0, .5, L * .7)], M)
    hull('brass', [(x, y, L * .7 + z) for x, z in ((-2.2, .6), (2.2, .6), (-.8, -.4), (.8, -.4), (-1.9, 1.1), (1.9, 1.1)) for y in (-.6, .6)], M); cyl('wood', (0, 0, L * .7 + .9), .42, L * .2, 6, .36, M); ball('brass', (0, 0, L * .94), .8, 6, 3, M, False)


def axe(M, L=18):
    """a long axe on the plinth, one broad steel blade, a spike behind"""
    cyl('wood', (0, 0, 0), .42, L, 6, .36, M); z = L - 3.4
    hull('steel', [(x, y, z + c) for x, c, w in ((.3, -.9, .5), (.3, 1.1, .5), (2.0, -1.9, .22), (2.0, 2.2, .22)) for y in (-w, w)] + [(3.3, 0, z - 2.7), (3.9, 0, z), (3.4, 0, z + 3.0)], M); hull('steel', [(-.3, y, z + c) for y in (-.45, .45) for c in (-.6, .8)] + [(-2.2, 0, z + .1)], M)
    for q in (z - 1.6, z + 1.5, 2.0): hoop('brass', .42, q, q + .6, 6, M, .3)


def armor():
    """a giant's armour on its stand under a stone canopy, 24 high: cuirass, broad pauldrons, a closed helm with a crest"""
    F = canopy()
    cyl('wood', (0, .4, 0), .7, 14, 6, M=F); box('wood', (0, .4, .4), (6, 3, .8), F)
    loft('steel', [(3.6, 0, 0, 4.0, 2.5, .05), (6.6, 0, 0, 3.4, 2.2, .04), (8.8, 0, 0, 2.6, 1.9, .02)], 10, F, smooth=False); hoop('brass', 2.7, 8.6, 9.5, 10, F, .4, sy=.75)  # the skirt of plates
    loft('steel', [(9.2, 0, 0, 2.5, 1.8), (11.4, 0, -.2, 3.3, 2.4), (13.8, 0, -.2, 3.9, 2.5), (15.6, 0, .1, 3.1, 1.9), (16.4, 0, .1, 1.5, 1.2)], 10, F, smooth=False)
    hull('brass', [(x, y, z) for x, y, z in ((-2.2, -2.5, 14.4), (2.2, -2.5, 14.4), (0, -3.2, 13.4), (0, -2.8, 10.4), (-1, -2.7, 14.9), (1, -2.7, 14.9))], F)
    for k in (-1, 1):
        for r, z, m in ((2.75, 13.4, 'steel'), (2.6, 14.6, 'brass'), (2.0, 15.7, 'steel')): loft(m, [(z - 1.5, k * 4.5, 0, r * 1.05, r * 1.1), (z - .5, k * 4.4, 0, r, r * 1.05), (z + .5, k * 4.1, 0, r * .5, r * .55)], 7, F @ at(ry=-k * 6), smooth=False)
        limb('steel', [(k * 5.0, 0, 12.6), (k * 5.6, -.3, 9.4), (k * 5.3, -.9, 6.6)], [1.2, 1.05, .8], 6, F); hoop('brass', 1.0, 8.2, 9.0, 6, F @ at(k * 5.5, -.5, 0), .35)
    for k in (-1, 1):
        limb('steel', [(k * 1.7, 0, 4.4), (k * 1.8, -.2, 2.2), (k * 1.8, 0, .2)], [1.25, 1.15, .9], 6, F); hull('brass', [(k * 1.8 + a, b, c) for a, b, c in ((-1.1, -1.0, 2.5), (1.1, -1.0, 2.5), (0, -1.9, 2.4), (0, -1.2, 3.6), (0, -1.2, 1.4))], F); hull('steel', [(k * 1.9 + a, b, c) for a, b, c in ((-1, 1, 0), (1, 1, 0), (-1.1, -1.4, 0), (1.1, -1.4, 0), (0, -2.8, 0), (-.8, -.8, 1.3), (.8, -.8, 1.3))], F)
    H = F @ at(0, -.1, 16.2); loft('steel', [(-.4, 0, 0, 1.75, 1.8), (1.0, 0, -.1, 1.7, 1.95), (2.6, 0, -.05, 1.75, 1.95), (3.9, 0, .1, 1.1, 1.3), (4.3, 0, .2, .3, .4)], 9, H, smooth=False)
    hull('brass', [(-1.75, -1.3, 1.9), (1.75, -1.3, 1.9), (0, -2.6, 1.7), (-1.3, -1.5, -.3), (1.3, -1.5, -.3), (0, -2.2, -.5)], H); [plate('void', [(k * .15, 2.1), (k * 1.3, 2.3), (k * 1.3, 2.65), (k * .15, 2.45)][::k], -2.25, -1.2, H) for k in (-1, 1)]
    plate('brass', [(.0, 3.4), (1.8, 2.6), (2.2, 4.4), (.8, 5.8), (-1.2, 5.6), (-1.6, 4.2)], -.22, .22, H @ at(rz=90))
    hull('steel', [(x, y, z) for x, y, z in ((-2.9, -2.35, 14.0), (2.9, -2.35, 14.0), (-2.6, -2.5, 11.6), (2.6, -2.5, 11.6), (0, -3.05, 12.6), (0, -2.5, 10.4))], F)  # the ridge of the breastplate
    for z, q in ((4.6, 2.75), (6.4, 2.45)): hull('steel', [(x, -q - .3 + abs(x) * .16, z + c) for x in (-2.6, 0, 2.6) for c in (0, 1.1)] + [(0, -1.4, z + .5)], F)
    sword(F @ at(-6.9, -2.2, .1, rz=-8, rx=-4))


def armorb():
    """the second armour: long coat of scales to the ground, one great pauldron, a flat helm with a crest across, a round shield leaning on the leg"""
    F = canopy()
    loft('steel', [(3.0, 0, .1, 3.7, 2.5, .06), (6.2, 0, 0, 3.3, 2.25, .04), (6.21, 0, 0, 3.6, 2.4, .04), (9.6, 0, 0, 2.7, 1.95, .02)], 12, F, smooth=False); hoop('brass', 3.55, 2.8, 3.3, 12, F, .3, sy=.67)
    for k in (-1, 1): limb('steel', [(k * 1.8, 0, 3.6), (k * 1.9, -.2, 1.8), (k * 1.9, 0, .1)], [1.45, 1.35, 1.05], 6, F); hull('steel', [(k * 2.0 + a, b, c) for a, b, c in ((-1.1, 1, 0), (1.1, 1, 0), (-1.2, -1.6, 0), (1.2, -1.6, 0), (0, -2.9, 0), (-.8, -.8, 1.3), (.8, -.8, 1.3))], F)
    hoop('brass', 2.8, 9.0, 10.2, 10, F, .45, sy=.75); loft('steel', [(9.8, 0, 0, 2.7, 1.9), (12.0, 0, -.3, 3.7, 2.6), (14.2, 0, -.2, 4.0, 2.5), (15.8, 0, .1, 2.9, 1.9), (16.6, 0, .1, 1.6, 1.4)], 10, F, smooth=False)
    for z in (12.6,): hull('brass', [(x, y, z + c) for x, y in ((-2.9, -2.1), (0, -3.15), (2.9, -2.1), (0, -2.0)) for c in (0, .45)], F)
    for r, z in ((3.7, 13.8), (3.3, 15.2), (2.5, 16.6)): loft('steel' if r != 3.3 else 'brass', [(z - 1.7, -4.9, 0, r * 1.05, r), (z - .4, -4.8, 0, r, r * .95), (z + .7, -4.4, 0, r * .5, r * .5)], 8, F @ at(ry=8), smooth=False)
    loft('steel', [(12.6, 4.6, 0, 2.2, 2.2), (14.4, 4.4, 0, 2.0, 2.1), (15.6, 4.0, 0, .9, 1.1)], 8, F, smooth=False)
    for k in (-1, 1): limb('steel', [(k * 5.2, 0, 12.8), (k * 6.1, -.5, 9.6), (k * 5.0, -2.2, 7.6)], [1.35, 1.2, .95], 6, F); hoop('brass', 1.15, 8.8, 9.7, 6, F @ at(k * 5.8, -.8, 0), .35)
    H = F @ at(0, -.1, 16.4); loft('steel', [(-.5, 0, -.1, 1.75, 1.9), (2.0, 0, -.1, 1.95, 2.15), (3.9, 0, 0, 1.75, 1.95), (4.3, 0, .1, 1.2, 1.4)], 8, H @ at(rz=22.5), smooth=False); hoop('brass', 1.95, 2.3, 2.9, 8, H @ at(rz=22.5), .22, sy=1.08)
    plate('void', [(-1.35, 1.65), (1.35, 1.65), (1.35, 2.05), (-1.35, 2.05)], -2.25, -1.2, H); plate('brass', [(-2.0, 3.9), (2.0, 3.9), (2.7, 5.2), (1.6, 6.5), (0, 6.9), (-1.6, 6.5), (-2.7, 5.2)], -.3, .3, H)  # the crest stands across
    for z, q in ((4.0, 2.75), (5.5, 2.6), (7.0, 2.6), (8.2, 2.3)): hull('steel', [(x, -q - .25 + abs(x) * .2, z + c) for x in (-2.7, 0, 2.7) for c in (0, .8)] + [(0, -1.4, z + .4)], F)  # the rows of the coat
    axe(F @ at(-7.0, -2.0, .1, rz=-14, rx=-4)); rshield(at(5.0, -3.0, 4.6, rx=-14, rz=8), 3.9, 2)


def armorx():
    """the empty niche: the armour was thrown down, the helm, a pauldron, a gauntlet and the breastplate lie about, the stand is a broken stump"""
    F = canopy(); cyl('wood', (0, .6, 0), .8, 4.6, 6, .55, F, (0, 7, 0)); box('wood', (0, .6, .4), (6, 3, .8), F)
    B = F @ at(-3.6, -1.0, 1.7, rz=24, rx=72); loft('steel', [(-2.4, 0, 0, 2.3, 1.7), (-.4, 0, -.2, 3.1, 2.2), (2.0, 0, -.2, 3.5, 2.2), (3.4, 0, .1, 2.4, 1.6)], 9, B, smooth=False); hull('brass', [(x, y, z) for x, y, z in ((-1.9, -2.3, 2.4), (1.9, -2.3, 2.4), (0, -2.9, 1.4), (0, -2.4, -1.4))], B)
    H = F @ at(4.2, -1.7, 1.2, rz=-30, ry=70); loft('steel', [(-.4, 0, 0, 1.75, 1.8), (1.0, 0, -.1, 1.7, 1.95), (2.6, 0, -.05, 1.75, 1.95), (3.9, 0, .1, 1.1, 1.3), (4.3, 0, .2, .3, .4)], 9, H, smooth=False); hull('brass', [(-1.75, -1.3, 1.9), (1.75, -1.3, 1.9), (0, -2.6, 1.7), (-1.3, -1.5, -.3), (1.3, -1.5, -.3), (0, -2.2, -.5)], H)
    loft('steel', [(0, 0, 0, 2.7, 2.6), (1.2, 0, 0, 2.3, 2.2), (2.2, 0, 0, 1.1, 1.0)], 7, F @ at(1.0, -2.0, -.1, ry=8), smooth=False); limb('steel', [(2.6, 1.8, .7), (4.6, 1.4, .8), (6.2, .6, .6)], [1.1, .95, .5], 6, F)
    rshield(F @ at(-5.2, 1.6, 4.6, rx=-10, rz=-6), 3.4, 1)


def rshield(M, d=6, look=0):
    """a giant's round shield of radius d: a dished steel face, a brass rim, boss and one of three devices"""
    Q = M @ at(rx=90); n = 16; lathe('steel' if look != 1 else 'iron', [(0, 1.5), (d * .5, 1.1), (d * .9, .25), (d * .9, -.4)], n, Q, False); lathe('brass', [(d * .86, .1), (d * .92, .75), (d, .45), (d, -.4), (d * .86, -.4)], n, Q, False)
    lathe('brass', [(d * .24, .9), (d * .2, 2.0), (d * .08, 2.5), (0, 2.55)], 8, Q, False)
    if look == 0:
        for i in range(8): hull('brass', [(d * .3, -.35, 1.05), (d * .3, .35, 1.05), (d * .78, 0, .5), (d * .42, 0, 1.6)], Q @ at(rz=45 * i + 22.5))
    elif look == 1:
        lathe('brass', [(d * .5, .9), (d * .52, 1.45), (d * .62, 1.2), (d * .62, .7)], n, Q, False)
    else:
        for i in range(3): hull('brass', [(d * .28, -.9, 1.0), (d * .28, .9, 1.0), (d * .8, -.3, .4), (d * .8, .3, .4), (d * .5, 0, 1.75)], Q @ at(rz=120 * i + 90))


def shieldwall():
    """three round shields of the giants on a wall frame of basalt, 26 wide, 22 high, a bench of helms below"""
    box('dark', (0, 3, 11), (26, 3, 24)); [slab('stone', (k * 13, 2.4, -2), (3, 5.6, 25), b=.3) for k in (-1, 1)]; slab('stone', (0, 2, 21.6), (29, 7, 2), b=.4); box('brass', (0, .6, 20.6), (24, 1.0, .8))
    rshield(at(0, 1, 13.6, rx=-4), 6.4, 0); rshield(at(-8.4, .9, 9.0, rx=-6), 4.6, 1); rshield(at(8.4, .9, 9.0, rx=-6), 4.6, 2)
    slab('stone', (0, -.6, -2), (24, 5.4, 4.2), b=.3)
    for x in (-3.4, 1.2, 5.4):
        H = at(x, -.9, 2.2, rz=x * 5, s=.72); loft('steel', [(0, 0, 0, 1.8, 1.9), (1.8, 0, 0, 1.8, 2.0), (3.2, 0, .1, 1.1, 1.3), (3.6, 0, .1, .2, .3)], 7, H, smooth=False); hull('brass', [(-1.6, -1.5, 1.7), (1.6, -1.5, 1.7), (0, -2.5, 1.5), (-1.1, -1.5, 0), (1.1, -1.5, 0), (0, -2.1, 0)], H)


def hammers():
    """a rack of giant war hammers, their heads on the floor, 24 wide, 17 high"""
    box('wood', (0, 2.6, 11), (24, 1.4, 1.4)); [box('wood', (k * 11, 3.2, 6), (1.6, 1.6, 15)) for k in (-1, 1)]
    for i, x in enumerate((-8, -3, 2.4, 7.6)): hammer(at(x, -1.6, 0, rz=(-6, 8, -4, 10)[i], rx=-15), (13.5, 16, 12.6, 15.4)[i], .55 + .06 * (i % 2))


def hammer(M, L, k):
    """head down: the head's middle on the ground at the origin, the handle up along z"""
    M = M @ at(s=k); L /= k
    hull('steel', [(x, y, z) for x, y, z in ((-4.4, -2.6, .4), (4.4, -2.6, .4), (-4.4, 2.6, .4), (4.4, 2.6, .4), (-4.4, -2.6, 5), (4.4, -2.6, 5), (-4.4, 2.6, 5), (4.4, 2.6, 5))], M)
    for s in (-1, 1): hull('steel', [(s * a, b, c) for a, w in ((4.6, 2.1), (5.4, 3.0), (6.6, 3.0), (7, 2.7)) for b in (-w, w) for c in (2.7 - w, 2.7 + w)], M); box('brass', (s * 3.2, 0, 2.7), (1.1, 5.7, 5.1), M)
    cyl('wood', (0, 0, 4.6), .95, L - 7, 7, .8, M); hoop('brass', 1.1, 5.0, 6.8, 7, M, .5)
    for z in (.62, .7, .78): hoop('brass', .85, L * z, L * z + .7, 7, M, .35)
    lathe('brass', [(.8, L - 2.8), (1.5, L - 1.8), (1.2, L - .6), (0, L)], 7, M, False)


# --------------------------------------------------------------------------------------------------- 7 the Heart
def heartcore():
    """the Heart of the Forge: a ball of molten metal under a broken crust (about 60 % of it dark, a net of glowing cracks), in three turned rings of
    brass hung from the crown of the vault; 24 wide, its lowest point 14.4 over the floor, drawn up to 52"""
    c = (0, 0, 26.6); ball('hot', c, 5.2, 14, 9, None, False); r = random.Random(2); N = 26; S = []
    for i in range(N):
        a = i * 2.39996 + r.uniform(-.55, .55); z = max(-.97, min(.97, 1 - 2 * (i + .5) / N + r.uniform(-.13, .13))); q = math.sqrt(1 - z * z); S.append(Vector((q * math.cos(a), q * math.sin(a), z)))
    for i, d in enumerate(S):  # every floe is the cell of its point, drawn in from the cracks
        u = d.orthogonal().normalized(); w = d.cross(u); P = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
        for e in S:
            if e is d or d.dot(e) < .1: continue
            h = (e - d); nx, ny = h.dot(u), h.dot(w); k = h.dot(d); L = -k; Q = []  # points p = d + x u + y w nearer to d than to e: x nx + y ny + k <= 0
            f = lambda p: p[0] * nx + p[1] * ny - L
            for a, b in zip(P, P[1:] + P[:1]):
                fa, fb = f(a), f(b)
                if fa <= 0: Q.append(a)
                if fa * fb < 0: t = fa / (fa - fb); Q.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
            P = Q
        cx, cy = sum(p[0] for p in P) / len(P), sum(p[1] for p in P) / len(P); g = r.uniform(.74, .96); h = r.uniform(5.35, 5.6)
        T = [(d + u * (cx + (x - cx) * g * r.uniform(.94, 1.03)) + w * (cy + (y - cy) * g * r.uniform(.94, 1.03))).normalized() for x, y in P]; hull('iron', [t * k for t in T for k in (4.7, h)] + [(d + u * cx + w * cy).normalized() * (h + .12)], at(*c))
    for R, rx, ry, w in ((12, 14, 0, 1.1), (10.0, 66, 28, .95), (8.0, -48, 40, .8)):
        Q = at(*c, rx=rx, ry=ry); lathe('brass', [(R - .7, -w), (R, -w), (R, w), (R - .7, w)], 24, Q, False); rivets('iron', R + .02, 0, 12, Q, .34)
    for i in range(4):
        a = pi / 4 + i * pi / 2; chain('iron', at(*c, rx=14) @ Vector((math.cos(a) * 11.65, math.sin(a) * 11.65, .6)), (math.cos(a) * 8.6, math.sin(a) * 8.6, 52), 0, 2.6, w=.42)


def firstanvil():
    """the First Smith's anvil on its steps and his hammer, its head on the ground, the handle leaning on the anvil; 34 wide, 20 high"""
    slab('dark', (1, 0, -3), (27, 16, 4.2), b=.5); slab('stone', (1, 0, 1), (22, 12, 2.6), b=.5); box('brass', (1, 0, 2.2), (22.4, 12.4, .6)); anvil_body(at(0, 0, 3.4, s=1.12))
    hull('hot', [(x, y, z) for x, y, z in ((-2.4, -.8, 13.6), (4.4, -.8, 13.6), (-2.4, .8, 13.6), (4.4, .8, 13.6), (-2.2, -.6, 14.3), (4.2, -.6, 14.3), (-2.2, .6, 14.3), (4.2, .6, 14.3))]); sign('brass', (.8, 5.9), .8, -3.2, -2.0)
    # W23 secret: the print of the Thorn's spearhead beside the hot bar, only its outline glows
    P = [(-4.4, -2.1), (-2.2, -2.75), (1.0, -2.35), (1.0, -1.85), (-2.2, -1.45)]
    for (x0, y0), (x1, y1) in zip(P, P[1:] + P[:1]):
        box('rune', ((x0 + x1) / 2, (y0 + y1) / 2, 13.62), (math.hypot(x1 - x0, y1 - y0) + .1, .12, .1), rot=(0, 0, math.degrees(math.atan2(y1 - y0, x1 - x0))))
    hammer(at(18.6, -4.6, 1.5, rz=8) @ at(rx=-5, ry=-37), 25, 1.27)


def basin():
    """the bowl of metal: a round rim of basalt and brass round the cave's pool of lava (r 6), a stone spout on the wall pours into it"""
    n = 14
    for i in range(n): 
        a = 2 * pi * i / n; q = at(math.cos(a) * 8.0, math.sin(a) * 8.0, 0, rz=math.degrees(a)); slab('stone' if i % 2 else 'dark', (0, 0, -3), (2.8, 3.62, 5.2 + .3 * (i % 2)), q, .3)
    hoop('brass', 9.2, .4, 1.4, n, at(rz=180 / n), .5); hull('stone', [(x, y, z) for x, y, z in ((-4, 9.4, 12), (4, 9.4, 12), (-5.6, 15, 10), (5.6, 15, 10), (-5.6, 15, 21), (5.6, 15, 21), (-3, 9.8, 17), (3, 9.8, 17))])
    slab('dark', (0, 14, -3), (17, 5, 27), b=.4); slab('stone', (0, 13.4, 23.6), (20, 7, 2.2), b=.4); sign('brass', (0, 20.2), 1.4, 9.8, 13); hull('brass', [(x, y, z) for x, y, z in ((-2.6, 10, 15), (2.6, 10, 15), (-2.6, 10, 12.4), (2.6, 10, 12.4), (-1.9, 6, 13.6), (1.9, 6, 13.6), (-1.9, 6, 12), (1.9, 6, 12))])
    tube('hot', [(0, 9, 14.3), (0, 6.2, 13.9), (0, 5.2, 12.6), (0, 4.8, 8), (0, 4.6, -1.4)], [1.2, 1.2, 1.0, .85, 1.1], 7, False); tube('heat', [(0, 8.6, 14.9), (0, 5.8, 14.2), (0, 4.5, 12.6), (0, 4.25, 8), (0, 4.0, -1.4)], [.6, .6, .5, .42, .5], 5, False)


# ---------------------------------------------------------------------------------------------------- 8 the Antechamber
def bossframe():
    """the frame round the gate of the boss (clear 30 x 26): two pylons cut like flames, a brow of basalt, under it one level slit of embers with ragged lips; the gate
    itself stays as the game builds it"""
    for k in (-1, 1):
        hull('dark', [(k * a, b, c) for a, c in ((15.6, -3), (25, -3), (16.4, 27), (22, 27)) for b in (-4, 5)]); [slab('brass', (k * (20.2 - z * .03), .5, z), (9.6 - z * .06, 10, 1.6), b=.25) for z in (4, 19)]
        hull('stone', [(k * a, b, c) for a, b, c in ((15, -4.4, 26), (23, -4.4, 26), (15, 5, 26), (23, 5, 26), (17, -4, 31), (22, -4, 31), (21, 0, 37.6), (17, 4, 31), (22, 4, 31))])
    r = random.Random(12); n = 14; X = [-14.6 + 29.2 * i / n for i in range(n + 1)]
    plate('ember', [(x, 26.35) for x in X] + [(x, 27.5) for x in reversed(X)], -2.6, 0)
    for x0, x1 in zip(X, X[1:]):  # the lips of the slit: blocks of uneven height below, the brow above
        slab('dark', ((x0 + x1) / 2, -1.6, 25.9), (x1 - x0 + .02, 4.6, .55 + r.uniform(0, .35)), b=.12); hull('dark', [(x, y, z) for x in (x0, x1) for y, z in ((-3.4, 28), (3, 28), (-3.2, 27.35 - r.uniform(0, .3)), (3, 27.2))])
    hull('dark', [(x, y, z) for x, z in ((-16.5, 27.6), (16.5, 27.6), (-16.5, 32), (16.5, 32), (0, 35.4)) for y in (-3.4, 4.6)]); box('brass', (0, -3.5, 28.5), (32, .8, 1.1)); sign('brass', (0, 31.2), 2.0, -4.4, -3)


def road():
    """a length of the giants' road, 40 x 13, 0.35 high, brass kerbs (fine)"""
    r = random.Random(3)
    for i in range(8):
        y = -17.5 + 5 * i; n = 2 + i % 2
        for j in range(n):
            w = 10.6 / n
            if r.random() > .1: box('stone' if (i + j) % 3 else 'dark', (-5.3 + w * (j + .5), y, -.4 + r.uniform(-.05, .05)), (w - .25, 4.7, 1.4))
    for k in (-1, 1):
        for i in range(8): box('brass', (k * 6.2 + r.uniform(-.06, .06), -17.5 + 5 * i, -.36 + r.uniform(-.06, .05)), (.6, 4.6 if (i + k) % 5 else 3.0, 1.4), None, (0, 0, r.uniform(-1, 1)))


def bigchain():
    """a chain of the giants across a cave, 100 long, sagging 9; both ends hang from great staples on bosses of rock, 6 deep in the ceiling"""
    chain('iron', (-47, 0, 34.6), (47, 0, 34.6), 9, 6.4, w=1.0)
    for k in (-1, 1):
        M = at(k * 50, 0, 38, ry=k * 14); loft('iron', [(-3.4, 0, 0, 2.4, 2.4), (-2.6, 0, 0, 4.0, 3.8), (1.0, 0, 0, 5.4, 5.0), (12, 0, 0, 7, 6.6)], 7, M, smooth=False)
        tube('iron', [(-1.9, 0, -2), (-1.9, 0, -5.4), (0, 0, -7.2), (1.9, 0, -5.4), (1.9, 0, -2)], .8, 5, False, M); [box('iron', (math.cos(a) * 3.3, math.sin(a) * 3.1, -3), (1.1, 1.1, 1.6), M, (0, 0, 45)) for a in (0, pi / 2, pi, 3 * pi / 2)]


def swag():
    """a heavy chain hung between two pillars 27 apart, its ends at 24 over the floor"""
    chain('iron', (-11, 0, 25.6), (11, 0, 25.6), 7.5, 2.6, w=.46); [lathe('brass', [(1.2, -.4), (1.9, -.4), (1.9, .4), (1.2, .4)], 8, at(k * 10.6, 0, 26, ry=90), False) for k in (-1, 1)]


MODELS = {f.__name__: f for f in (atlant, atlantb, kneeler, vault, vaultb, pier, pillar, gateway, gatewayb, doors, brazier, crucible, hearth, seal, runs, bellows, ingots, colossus, cleft, ruin, face, tiltpot, furnace, battery, millhall, hopper, moulds, runner, spill,
                                  golem, armcart, gantry, castfloor, mould, armor, armorb, armorx, paving, shieldwall, hammers, heartcore, firstanvil, basin, bossframe, road, swag, bigchain)}


def lin(h):
    v = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return [c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4 for c in v]


def export(name):
    pre = f'cave_forge_{name}_01'
    bpy.ops.wm.read_factory_settings(use_empty=True); G.clear(); NOW[0] = name; MODELS[name](); total = big = 0
    lo, hi = Vector((1e9,) * 3), Vector((-1e9,) * 3)
    for m, (V, F) in G.items():
        d = C[m]; me = bpy.data.meshes.new(pre); me.from_pydata(V, [], [f for f, _ in F])
        me.polygons.foreach_set('use_smooth', [s for _, s in F]); me.update()
        b = bmesh.new(); b.from_mesh(me); bmesh.ops.recalc_face_normals(b, faces=b.faces); b.to_mesh(me); b.free()
        mt = bpy.data.materials.new(m); mt.use_nodes = True; p = mt.node_tree.nodes['Principled BSDF']; col = (*lin(d[0]), 1)
        p.inputs['Base Color'].default_value = col; p.inputs['Roughness'].default_value = .5 if d[1] == 'Metal' else .9
        if len(d) > 2:
            p.inputs['Emission Color'].default_value = col; p.inputs['Emission Strength'].default_value = d[2]
        me.materials.append(mt); n = sum(len(f.vertices) - 2 for f in me.polygons); total += n; big = max(big, n)
        for v in V:
            lo = Vector(map(min, lo, v)); hi = Vector(map(max, hi, v))
        bpy.context.scene.collection.objects.link(bpy.data.objects.new(f'{pre}_{m}__{d[1]}', me))
    bpy.ops.export_scene.gltf(filepath=os.path.join(HERE, pre + '.glb'), export_format='GLB', export_yup=True, export_texcoords=False)
    print(f'MODEL {name}: {total} tris, {len(G)} parts, biggest {big}, {[round(v, 1) for v in lo]} .. {[round(v, 1) for v in hi]}')
    return total


T = sum(export(name) for name in (sys.argv[1].split(',') if len(sys.argv) > 1 else MODELS))
print('unique', T)
