"""Abandoned Mine (ashen_mine), team models v02: python3 build.py [name,name]
1 unit = 1 stud, Z up, front = -Y (to the room), origin = floor in the middle of the foot. One mesh per colour:
cave_mine_<name>_<part>__<Roblox material>. track_N: curved to the ways of this cave (lines.json, written by place.py lines view.json)."""
import json, math, os, random, sys
import bpy, bmesh
from mathutils import Vector, Matrix
HERE = os.path.dirname(os.path.abspath(__file__))
pi = math.pi
# colour: hex, Roblox material, glow (Neon), alpha
C = {
    'wood': ('#7D5D42', 'Wood'), 'dark': ('#4A372B', 'Wood'), 'iron': ('#33373D', 'Metal'), 'steel': ('#6F767E', 'Metal'), 'rust': ('#85502F', 'CorrodedMetal'),
    'old': ('#5B4A3C', 'Wood'), 'grey': ('#40352D', 'Wood'), 'stone': ('#5C5B60', 'Slate'), 'ore': ('#3E3D44', 'Slate'), 'void': ('#0B0B0D', 'SmoothPlastic'), 'leather': ('#5E3E2C', 'Fabric'),
    'canvas': ('#A29076', 'Fabric'), 'cloth': ('#47484D', 'Fabric'), 'crust': ('#1E1B1E', 'Basalt'), 'melt': ('#C63E12', 'Neon', .95), 'hot': ('#FF8226', 'Neon', 1.25), 'straw': ('#94804E', 'Grass'), 'bone': ('#A79E88', 'Limestone'), 'skull': ('#79705D', 'Limestone'), 'paper': ('#C0AC84', 'Fabric'),
    'brass': ('#9C7436', 'Metal'), 'lamp': ('#FFB35C', 'Neon', 1.25), 'fire': ('#FF7A2E', 'Neon', 1.3), 'mith': ('#6FAFDB', 'Neon', .62),
    'ice': ('#5F9CC4', 'Glass'), 'ray': ('#CFDDE4', 'Neon', .6, .02),
    'day': ('#C9D6DC', 'Neon', .85), 'beam': ('#CFDDE4', 'Neon', .6, .035),
}
G = {}
# close colours share one mesh (at most 8 to a model): model -> {colour: the colour it is drawn with}
MERGE = {
    'pump': {'dark': 'wood', 'lamp': 'fire', 'paper': 'steel', 'ore': 'iron', 'brass': 'steel'}, 'office': {'stone': 'dark', 'steel': 'iron', 'ore': 'iron', 'mith': 'lamp', 'bone': 'skull', 'brass': 'rust', 'leather': 'cloth'},
    'crib': {'grey': 'stone'}, 'rack': {'iron': 'steel', 'dark': 'wood'}, 'crib_02': {'grey': 'stone'}, 'adit': {'stone': 'ore', 'steel': 'ore', 'iron': 'ore', 'mith': 'ore', 'dark': 'wood'}, 'vein_1': {'stone': 'ore'}, 'vein_2': {'stone': 'ore'}, 'orepile': {'stone': 'ore', 'steel': 'ore'}, 'headframe': {}, 'gateway': {'dark': 'wood', 'steel': 'iron'}, 'tent': {'dark': 'wood', 'leather': 'cloth', 'iron': 'wood'}, 'firepit': {'dark': 'wood', 'stone': 'rust', 'steel': 'iron'},
    'supplies': {'leather': 'wood', 'iron': 'steel'}, 'pipes': {'wood': 'iron'}, 'wagon': {'stone': 'ore'}, 'wagon_02': {'stone': 'ore'}, 'trestle_03': {'stone': 'ore'}, 'props': {'iron': 'wood'}, 'buffer': {'mith': 'ore', 'stone': 'ore', 'iron': 'rust', 'steel': 'rust'}, 'lamppost': {'dark': 'wood', 'stone': 'iron'}, 'bulkhead': {'dark': 'wood'},
    'track_1': {'dark': 'wood'}, 'track_2': {'dark': 'wood'}, 'track_3': {'dark': 'wood'}, 'track_4': {'dark': 'wood'},
    'gallery': {'mith': 'ore', 'stone': 'ore', 'steel': 'iron', 'old': 'dark'}, 'loader': {'mith': 'ore', 'stone': 'ore', 'old': 'dark'}, 'stamps': {'stone': 'ore'}, 'tipple': {'stone': 'ore'}, 'pens': {'leather': 'rust', 'dark': 'wood', 'iron': 'steel'}, 'winder': {}, 'headframe': {},
}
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


def plate(m, pts, y0, y1, M=None):
    """a flat outline (x, z), counter-clockwise from the front, extruded from y0 (front) to y1"""
    n = len(pts); V = [(x, y0, z) for x, z in pts] + [(x, y1, z) for x, z in pts]
    add(m, V, [tuple(range(n)), tuple(reversed(range(n, 2 * n)))] + [((i + 1) % n, i, n + i, n + (i + 1) % n) for i in range(n)], False, M)


# ------------------------------------------------------------------------------------------------- parts of the mine
def beam(m, a, b, w=1.0, h=None, M=None, roll=0.0):
    """a squared timber (or bar) from a to b; w = width, h = height of the section"""
    a, b = Vector(a), Vector(b); d = b - a; L = d.length; h = h or w; d.normalize()
    up = Vector((0, 0, 1)) if abs(d.z) < .95 else Vector((0, 1, 0))
    s = d.cross(up).normalized(); u = s.cross(d)
    if roll:
        R = Matrix.Rotation(roll, 3, d); s = R @ s; u = R @ u
    V = [p + s * (i * w / 2) + u * (j * h / 2) for p in (a, b) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    add(m, V, [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], False, M)


def band(a, b, ts, w, h=None, m='iron', M=None, L=.5):
    """iron straps round a timber at fractions ts of its length"""
    a, b = Vector(a), Vector(b); d = (b - a).normalized() * L / 2
    for t in ts:
        p = a.lerp(b, t); beam(m, p - d, p + d, w + .22, (h or w) + .22, M)


def legs(m, a, b, w, ts=(.12, .85), M=None):
    beam(m, a, b, w, None, M); band(a, b, ts, w, None, 'iron', M)


def ringband(m, r0, r1, w, n, M, smooth=False):
    """a flat hoop round Y"""
    V = [(math.cos(2 * pi * j / n) * r, y, math.sin(2 * pi * j / n) * r) for r, y in ((r0, -w / 2), (r1, -w / 2), (r1, w / 2), (r0, w / 2)) for j in range(n)]
    add(m, V, [(i * n + j, i * n + (j + 1) % n, (i + 1) % 4 * n + (j + 1) % n, (i + 1) % 4 * n + j) for i in range(4) for j in range(n)], smooth, M)


def wheel(r, w, M, spokes=6, n=20, rim=.14, teeth=0, m='iron', sm='rust', hub=.18, groove=False, ph=.26):
    """a spoked wheel in the XZ plane, its axle along Y"""
    if groove:  # two flanges and the cable's bed
        for k in (-1, 1):
            ringband(m, r * (1 - rim), r, w * .22, n, M @ at(0, k * w * .39, 0))
        ringband(sm, r * (1 - rim), r * .95, w * .6, n, M)
    else:
        ringband(m, r * (1 - rim), r, w, n, M)
    for i in range(spokes):
        a = 2 * pi * i / spokes + ph; c, s = math.cos(a), math.sin(a)
        beam(sm, (c * r * hub * .8, 0, s * r * hub * .8), (c * r * (1 - rim * .8), 0, s * r * (1 - rim * .8)), w * .45, r * .09, M)
    cyl(m, (0, w * .75, 0), r * hub, w * 1.5, 8, None, M, (90, 0, 0))
    for i in range(teeth):
        a = 2 * pi * (i + .5) / teeth
        box(m, (0, 0, r + r * .025), (r * 3.1 / teeth, w * .9, r * .09), M @ at(ry=-math.degrees(a) + 90))


def rivets(m, pts, r, M=None, n=(0, -1, 0)):
    """small square studs on a face looking along n (y or z only)"""
    for p in pts:
        x, y, z = p
        if n[1]:
            hull(m, [(x - r, y, z), (x + r, y, z), (x, y, z - r), (x, y, z + r), (x, y + n[1] * r * .8, z)], M)
        else:
            hull(m, [(x - r, y, z), (x + r, y, z), (x, y - r, z), (x, y + r, z), (x, y, z + r * .8)], M)


def lantern(c, s=1.0, M=None, lit=True, chain=0):
    """a miner's lamp: glass in an iron cage, its hook at c"""
    q = at(*c, s=s); q = M @ q if M else q
    if chain:
        beam('iron', (0, 0, 0), (0, 0, chain / s), .12, None, q)
    cyl('lamp' if lit else 'steel', (0, 0, -2.0), .52, 1.25, 6, .52, q); cyl('iron', (0, 0, -.8), .82, .5, 6, .2, q); cyl('iron', (0, 0, -2.35), .72, .38, 6, .72, q)
    for i in range(3):
        a = 2 * pi * i / 3 + .5; beam('iron', (math.cos(a) * .64, math.sin(a) * .64, -2.1), (math.cos(a) * .64, math.sin(a) * .64, -.7), .12, None, q)


def heap(m, c, rx, ry, h, seed, M=None, n=9, glint=0):
    """a pile of broken ore: a low cone and lumps, some with a vein of mithril"""
    r = random.Random(seed); q = at(*c); q = M @ q if M else q
    pts = [(math.cos(2 * pi * i / 9) * rx * r.uniform(.85, 1.05), math.sin(2 * pi * i / 9) * ry * r.uniform(.85, 1.05), -.4) for i in range(9)]
    pts += [(math.cos(2 * pi * i / 6 + .4) * rx * .55, math.sin(2 * pi * i / 6 + .4) * ry * .55, h * r.uniform(.62, .8)) for i in range(6)] + [(0, 0, h)]
    hull(m, pts, q)
    for i in range(n):
        a = i * 2.4; d = math.sqrt((i + .7) / n) * .85; z = h * (1 - d) * .95; k = r.uniform(.16, .27) * min(rx, ry, 5)
        rock('mith' if i < glint else ('stone' if i % 3 == 1 else m), (math.cos(a) * d * rx, math.sin(a) * d * ry, z + .15), (k * (.6 if i < glint else 1), k * .8, k * (.9 if i < glint else .7)), seed + i, 7, q)


def crystals(c, n, r, h, seed, M=None, tilt=30, m='ice'):
    q = random.Random(seed)
    for i in range(n):
        a = i * 2.4; d = r * math.sqrt(i / n); k = h * q.uniform(.45, 1) * (1.1 - .5 * d / max(r, .01)); w = k * q.uniform(.16, .22)
        T = at(c[0] + math.cos(a) * d, c[1] + math.sin(a) * d * .5, c[2], rz=math.degrees(a) + 90, rx=-tilt * d / max(r, .01) - q.uniform(0, 8)); T = M @ T if M else T
        hull(m, [(math.cos(t) * w * e, math.sin(t) * w * e, z) for t in [2 * pi * j / 5 for j in range(5)] for z, e in ((-1, .8), (k * .72, 1))] + [(w * .2, 0, k)], T)


def rails(x0, x1, y, z, M=None, g=1.9, step=2.6, m='wood'):
    n = max(1, int((x1 - x0) / step))
    for i in range(n):
        x = x0 + (x1 - x0) * (i + .5) / n; box(m, (x, y, z), (.9, g * 2 + 2, .5), M)
    for k in (-1, 1):
        box('steel', ((x0 + x1) / 2, y + k * g, z + .5), (x1 - x0, .38, .55), M)


def tub(M=None, load=True, seed=1, n=6, glint=1):
    """an ore wagon, 7 long (x), 5 wide, 5.6 high, on the rails' heads at z 0"""
    P = lambda x, y, z: (x, y, z)
    lo = [(-2.3, -1.6, 1.5), (2.3, -1.6, 1.5), (2.3, 1.6, 1.5), (-2.3, 1.6, 1.5)]; hi = [(-3.3, -2.4, 4.9), (3.3, -2.4, 4.9), (3.3, 2.4, 4.9), (-3.3, 2.4, 4.9)]
    inn = [(-2.9, -2.0, 4.9), (2.9, -2.0, 4.9), (2.9, 2.0, 4.9), (-2.9, 2.0, 4.9)]; bot = [(-2.1, -1.3, 2.6), (2.1, -1.3, 2.6), (2.1, 1.3, 2.6), (-2.1, 1.3, 2.6)]
    V = lo + hi + inn + bot; F = [(3, 2, 1, 0)] + [(a + i, a + (i + 1) % 4, a + 4 + (i + 1) % 4, a + 4 + i) for a in (0, 4, 8) for i in range(4)] + [(12, 13, 14, 15)]
    add('rust', V, F, False, M)
    for k in (-1, 1):
        beam('iron', (-3.6, k * 2.45, 4.8), (3.6, k * 2.45, 4.8), .4, .55, M); beam('iron', (k * 3.35, -2.6, 4.8), (k * 3.35, 2.6, 4.8), .4, .55, M)
        beam('iron', (-3.2, k * 1.3, 1.25), (3.2, k * 1.3, 1.25), .5, .6, M)
        for x in (-1.1, 1.1):
            beam('iron', (x * .85, k * 1.72, 1.6), (x * 1.15, k * 2.5, 4.7), .3, .3, M)
        for x in (-1.6, 1.6):
            cyl('iron', (x, k * 1.9 + .25, .85), .95, .5, 8, None, M, (90, 0, 0))
    if load:
        q = at(0, 0, 4.2); heap('ore', (0, 0, 4.0), 2.8, 1.9, 2.1, seed, M, n, glint)


def deck(m, x0, x1, y0, y1, z, n, M=None, t=.5, along=True, seed=0, gone=()):
    """planks; along = they run along x"""
    r = random.Random(seed)
    for i in range(n):
        if i in gone: continue
        if along:
            y = y0 + (y1 - y0) * (i + .5) / n; a, b = r.uniform(-.4, .4), r.uniform(-.4, .4); box(m, ((x0 + x1 + a + b) / 2, y, z + r.uniform(-.06, .06)), (x1 - x0 + a - b, (y1 - y0) / n - .12, t), M)
        else:
            x = x0 + (x1 - x0) * (i + .5) / n; a, b = r.uniform(-.4, .4), r.uniform(-.4, .4); box(m, (x, (y0 + y1 + a + b) / 2, z + r.uniform(-.06, .06)), ((x1 - x0) / n - .12, y1 - y0 + a - b, t), M)


def railing(a, b, h=3.2, n=None, M=None, m='wood', mid=True):
    a, b = Vector(a), Vector(b); L = (b - a).length; n = n or max(1, round(L / 5)); up = Vector((0, 0, h))
    for i in range(n + 1):
        p = a.lerp(b, i / n); beam(m, p, p + up, .45, None, M)
    beam(m, a + up, b + up, .5, .4, M)
    if mid:
        beam(m, a + up * .5, b + up * .5, .3, .3, M)


def gusset(c, s, k, M=None, y=-1, m='iron'):
    """a riveted corner plate in x, z; k = -1 / 1 the side it opens to"""
    x, yy, z = c; pts = [(x, z), (x + k * s, z), (x + k * s, z - s * .35), (x + k * s * .35, z - s), (x, z - s)]
    plate(m, pts if k < 0 else pts[::-1], yy - .16, yy + .16, M)
    rivets('steel', [(x + k * s * a, yy - .16, z - s * b) for a, b in ((.2, .17), (.8, .17), (.18, .8))], .22, M)


def ladder(a, b, w=1.8, M=None, n=None):
    a, b = Vector(a), Vector(b); n = n or int((b - a).length / 1.7)
    for k in (-1, 1):
        beam('dark', a + Vector((k * w / 2, 0, 0)), b + Vector((k * w / 2, 0, 0)), .35, None, M)
    for i in range(n):
        p = a.lerp(b, (i + .6) / n); beam('wood', p - Vector((w / 2, 0, 0)), p + Vector((w / 2, 0, 0)), .28, None, M)


def pipe(m, pts, r, n=7, M=None, fl=()):
    tube(m, pts, r, n, True, M); P = [Vector(p) for p in pts]
    for i, t in fl:  # flanges
        a, b = P[i], P[i + 1]; p = a.lerp(b, t); d = (b - a).normalized() * .3; tube('rust' if NOW[0] == 'pump' else 'iron', [p - d, p + d], r * 1.32, n, False, M)


def handwheel(c, r, M=None, m='rust'):
    q = at(*c); q = M @ q if M else q; wheel(r, .35, q, 6, 10, .2, 0, m, m, .22)


def barrel(c, s=1.0, M=None, m='wood', rot=(0, 0, 0)):
    q = at(*c, rz=rot[2], rx=rot[0], ry=rot[1], s=s); q = M @ q if M else q
    lathe(m, [(0, 0), (1.35, 0), (1.62, 1.1), (1.68, 1.9), (1.62, 2.7), (1.35, 3.8), (0, 3.8)], 9, q)
    for z, r in ((.65, 1.56), (3.1, 1.58)):
        cyl('iron', (0, 0, z), r + .06, .35, 9, None, q)


def crate(c, s, M=None, rz=0, lid=True):
    x, y, z = s; q = at(*c, rz=rz); q = M @ q if M else q
    box('dark', (0, 0, z / 2), (x * .92, y * .92, z * .92), q)
    for k in (-1, 1):
        for h in (.12, .88):
            box('wood', (0, k * y * .47, z * h), (x, .3, z * .2), q); box('wood', (k * x * .47, 0, z * h), (.3, y, z * .2), q)
        for i in (-1, 1):
            box('wood', (k * x * .44, i * y * .46, z / 2), (.45, .45, z), q)


# ------------------------------------------------------------------------------------------------------- the models
def headframe():
    """the winding tower, 27 wide, 49 high: battered legs, two sheave wheels, the cage over the black shaft, cables to the winder"""
    for k in (-1, 1):  # the collar of the shaft
        slab('stone', (0, k * 8.4, -2.5), (22, 3.2, 5), b=.3); slab('stone', (k * 9.6, 0, -2.5), (3.2, 14, 4.8), b=.3)
        beam('iron', (-10.6, k * 7.2, 2.6), (10.6, k * 7.2, 2.6), .7, .5); beam('iron', (k * 8.5, -7, 2.5), (k * 8.5, 7, 2.5), .7, .5)
    box('void', (0, 0, .9), (16.4, 14, .4))
    L = lambda kx, ky, z: (kx * (12.2 - 6.4 * z / 40), ky * (10 - 5 * z / 40), z)
    for kx in (-1, 1):
        for ky in (-1, 1):
            a, b = L(kx, ky, -3), L(kx, ky, 41); beam('wood', a, b, 1.9); band(a, b, (.16, .43, .63, .92), 1.9)
            slab('stone', (kx * 12.1, ky * 9.9, -3), (4, 4, 5), b=.4); slab('iron', (kx * 12, ky * 9.8, 1.9), (3, 3, .7), b=.15)
        for z0, z1 in ((3, 17), (19, 29), (29.5, 39)):  # braces of the sides
            beam('dark', L(kx, -1, z0), L(kx, 1, z1), .8); beam('dark', L(kx, 1, z0), L(kx, -1, z1), .8)
    for ky in (-1, 1):
        for z0, z1 in ((19, 29), (29.5, 39)):
            beam('dark', L(-1, ky, z0), L(1, ky, z1), .85); beam('dark', L(1, ky, z0), L(-1, ky, z1), .85)
        for z, w in ((17.4, 1.5), (29.2, 1.1), (39.4, 1.7)):
            a, b = L(-1, ky, z), L(1, ky, z); beam('wood', (a[0] - 1.6, a[1], z), (b[0] + 1.6, b[1], z), w)
        for kx in (-1, 1):
            c = L(kx, ky, 16.6); beam('wood', L(kx, ky, 10.5), (kx * 4.6, c[1], 16.8), 1.0)
            if ky < 0:
                gusset((c[0] + kx * .4, c[1] - 1.05, 18.2), 3.2, -kx); gusset((L(kx, ky, 40)[0] + kx * .3, L(kx, ky, 40)[1] - 1.0, 40.4), 2.6, -kx)
    # the landing at 18 (the trestle's rails come in from the left), its railing, a lamp under it
    deck('wood', -13.6, 13.6, -11.4, -4.4, 18.5, 5, seed=1); deck('wood', -13.6, 13.6, 4.4, 9, 18.5, 3, seed=2); deck('wood', -13.4, -5.4, -4.3, 4.3, 18.5, 5, seed=3); deck('wood', 5.6, 13.4, -4.3, 4.3, 18.5, 5, seed=4)
    railing((-13.4, -11.2, 18.7), (13.4, -11.2, 18.7), 3.3, 6); railing((13.4, -11.2, 18.7), (13.4, 8.6, 18.7), 3.3, 4); rails(-13.5, -5.4, -7.6, 19.3)
    for k in (-1, 1):
        beam('dark', (k * 11, -11, 17.9), (k * 11, 9, 17.9), .9, .9)
    # the sheave deck and its two wheels
    deck('dark', -8.6, 8.6, -7, 7, 40.6, 6, seed=5); railing((-8.4, -6.8, 40.9), (8.4, -6.8, 40.9), 2.2, 4, mid=False)
    for y, s in ((-3.1, 0), (3.1, 1)):
        W = at(0, y, 47.6, rz=-14); wheel(6.4, 1.3, W, 8, 24, .13, 0, 'iron', 'rust', .15, True, .2 + s * .3)
        for k in (-1, 1):
            for x in (-3.6, 3.6):
                beam('wood', (x, y + k * 1.75, 40.8), (x * .22, y + k * 1.75, 47.4), .95)
            box('iron', (0, y + k * 1.75, 47.7), (2, 1.0, 1.7))
    # the two back stays to the right, foot in the rock's edge
    for y in (-4.4, 5):
        a, b = (24, y * 1.7, -4), (5.6, y, 39.6); beam('wood', a, b, 1.7); band(a, b, (.12, .4, .7, .95), 1.7)
    for t in (.3, .55, .78):
        beam('dark', Vector((24, -7.5, -4)).lerp(Vector((5.6, -4.4, 39.6)), t), Vector((24, 8.5, -4)).lerp(Vector((5.6, 5, 39.6)), t), .9)
    # the cables: one down to the cage, both over the hall to the winder's drum (WINDER, in the model's axes)
    for y, k in ((-3.1, 0), (3.1, 1)):
        a = (math.cos(.95) * 6.1, y - 1.2, 47.6 + math.sin(.95) * 6.1); b = (WINDER[0] + k * 1.6, WINDER[1] - k * 1.6, WINDER[2]); mid = Vector(a).lerp(Vector(b), .5) - Vector((0, 0, 1.3))
        tube('iron', [a, tuple(mid), b], .32, 4)
    tube('iron', [(-6.1 + 5.9, -3.1, 41), (0, -.4, 19.6)], .2, 4); beam('rust', (0, 3.1, 41), (.4, 2.4, 25.5), .16); tube('rust', [(.4, 2.4, 25.5), (1.4, 2.0, 24.6), (.9, 1.6, 23.4)], .14, 3)
    # the cage: two decks, half out of the shaft, hanging askew
    M = at(0, -.3, 19.4, ry=3.5, rx=-1.5)
    hull('iron', [(-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0), (-3.4, -3.2, -2), (3.4, -3.2, -2), (3.4, 3.2, -2), (-3.4, 3.2, -2)], M); ringband('steel', .5, .9, .5, 8, M @ at(0, 0, .4))
    for z in (-2.3, -8.6, -15.1):
        box('rust' if z < -3 else 'iron', (0, 0, z), (7.4, 6.8, .7), M)
    for kx in (-1, 1):
        for ky in (-1, 1):
            beam('steel', (kx * 3.4, ky * 3.1, -2), (kx * 3.4, ky * 3.1, -15), .55, None, M)
        for z in (-8.2, -14.7):
            for i in range(3):
                beam('iron', (kx * 3.4, -3, z + 1.1 + i * 1.3), (kx * 3.4, 3, z + 1.1 + i * 1.3), .22, None, M)
    for z in (-8.2, -14.7):  # the gates: bars, the lower one shut half way
        for i in range(7 if z < -10 else 3):
            beam('iron', (-3 + i * 1.0, -3.2, z), (-3 + i * 1.0, -3.2, z + 3.9), .24, None, M)
        beam('iron', (-3.3, -3.2, z + 3.9), (3.3, -3.2, z + 3.9), .35, None, M)
    lantern((0, 0, -2.6), 1.7, M); lantern((-9.2, -11.8, 17), 1.35, chain=1.2); lantern((9.2, -11.8, 17), 1.35, chain=1.2)
    beam('iron', (-9.2, -11.4, 18), (-9.2, -12.2, 18), .3); beam('iron', (9.2, -11.4, 18), (9.2, -12.2, 18), .3)


WINDER = (53.2, -36.4, 15.6)


def winder():
    """the winding engine, 32 wide, 25 high: a drum with the cable, a great toothed wheel, a pinion with cranks, the brake"""
    slab('stone', (0, .5, -2.5), (32, 15, 4.3), b=.4); slab('stone', (-1, 0, 1.7), (27, 11.6, 1.3), b=.25)
    for x in (-10.4, 3.6):  # the two trestles that carry the axle
        for k in (-1, 1):
            a, b = (x, k * 5.4, 2.4), (x, k * .9, 15); beam('wood', a, b, 1.7); band(a, b, (.12, .5, .88), 1.7)
        beam('wood', (x, -6.4, 3.4), (x, 6.4, 3.4), 1.8); beam('dark', (x, -3.4, 8.6), (x, 3.4, 8.6), 1.1); box('iron', (x, 0, 14.4), (2.4, 3.6, 3.0))
    beam('steel', (-13, 0, 14.6), (10.4, 0, 14.6), 1.1)
    R = lambda x: at(x, 0, 14.6, rz=90)
    n = 14  # the drum: staves under rows of cable
    V = [(x, math.cos(2 * pi * j / n) * r, 14.6 + math.sin(2 * pi * j / n) * r) for x, r in ((-9, 3.9), (2.2, 3.9)) for j in range(n)]
    add('wood', V, [(j, (j + 1) % n, n + (j + 1) % n, n + j) for j in range(n)], False)
    for x in (-9.1, 2.3):
        wheel(5.6, .7, R(x), 8, 18, .16, 0, 'iron', 'rust', .2)
        cyl('dark', (x - .15, 0, 14.6), 4.7, .3, 14, None, None, (90, 0, 90))
    for i in range(7):
        ringband('iron' if i % 2 else 'steel', 3.8, 4.45, 1.0, 14, R(-7.6 + i * 1.12))
    wheel(9.8, 1.7, R(7.4), 8, 32, .13, 36, 'iron', 'rust', .14)  # the great wheel
    ringband('steel', 8.0, 8.6, 1.9, 24, R(7.4))
    P = at(7.4, -11.2, 8.4, rz=90); wheel(2.5, 2.1, P, 6, 12, .25, 11, 'steel', 'iron', .3)  # the pinion before it
    beam('steel', (2.6, -11.2, 8.4), (13.2, -11.2, 8.4), .8)
    for x in (4.4, 11):
        beam('wood', (x, -13.2, -2), (x, -11.2, 9.6), 1.1); beam('wood', (x, -8.6, -2), (x, -11.2, 9.6), 1.1); box('iron', (x, -11.2, 8.5), (1.7, 1.9, 1.7))
    for x, a in ((13, 40), (2.8, 220)):  # cranks
        c, s = math.cos(math.radians(a)) * 3, math.sin(math.radians(a)) * 3; beam('iron', (x, -11.2, 8.4), (x, -11.2 + c, 8.4 + s), .5); beam('dark', (x - .2, -11.2 + c, 8.4 + s), (x + (2.6 if x > 5 else -2.6), -11.2 + c, 8.4 + s), .5)
    # the brake: a shoe on the drum's flange and its long lever
    hull('dark', [(x, y, z) for x in (-9.9, -8.3) for y, z in ((-5.7, 12.4), (-7.2, 12), (-5.7, 17), (-7.2, 17.2))]); beam('rust', (-9.1, -6.8, 3), (-9.1, -7, 21), .7); beam('rust', (-9.1, -7, 20.6), (-6.2, -11, 22), .5)
    beam('wood', (-14, 5, 2), (-14, 5, 22), 1.4); beam('wood', (11.8, 6, -1), (11.8, 6, 25), 1.4); beam('wood', (-15.4, 5.4, 22), (13.2, 5.9, 25), 1.5)  # the rack behind with spare parts
    ringband('rust', 2.4, 3.0, .7, 12, at(-13.9, 3.9, 13, rz=6)); tube('iron', [(-14, 4, 18), (-13.9, 3.5, 15.6)], .16, 4)
    lantern((-4.2, -5.6, 22.2), 1.4); beam('wood', (-4.2, 6, 23.3), (-4.2, -6.2, 22.7), .9)


def bent(x, z=18, M=None, w=3.4, foot=5.4):
    """one frame of the trestle under its cap at z"""
    for k in (-1, 1):
        a, b = (x, k * foot, -4), (x, k * w * .8, z - 1.6); beam('wood', a, b, 1.3, None, M); band(a, b, (.3, .93), 1.3, None, 'iron', M)
    beam('wood', (x, -w - 1.4, z - 1.2), (x, w + 1.4, z - 1.2), 1.5, None, M); beam('dark', (x, -4.3, 8), (x, 4.3, 8), .9, None, M)
    beam('dark', (x + .75, -4.6, 1.5), (x + .75, 3, z - 2.2), .6, None, M); beam('dark', (x - .75, 4.6, 1.5), (x - .75, -3, z - 2.2), .6, None, M)


def trestle():
    """a bay of the high line, 20 long, the rails' heads at 20"""
    bent(0)
    for k in (-1, 1):
        beam('wood', (-10.4, k * 2, 18.2), (10.4, k * 2, 18.2), 1.0, 1.6)
        for x in (-1, 1):
            beam('dark', (0, k * 3.0, 11.4), (x * 6.2, k * 2, 17.6), .8)
    rails(-10.2, 10.2, 0, 19.3, step=2.9); box('dark', (0, -3.6, 19.45), (20.4, 1.1, .3)); railing((-10, -4.1, 19.4), (10, -4.1, 19.4), 3, 3, mid=False)


def trestle_02():
    """a trussed span of the high line over a passage, 30 long, clear 23 wide and 15.5 high"""
    for x in (-13.4, 13.4):
        bent(x)
    for k in (-1, 1):
        y = k * 3.6
        beam('wood', (-15.2, y, 18), (15.2, y, 18), 1.1, 1.6); beam('wood', (-9.4, y, 26), (9.4, y, 26), 1.0, 1.1)
        T = [(-14, 18), (-9.4, 26), (-4.7, 18), (0, 26), (4.7, 18), (9.4, 26), (14, 18)]
        for (a, b), (c, d) in zip(T, T[1:]):
            beam('dark' if a not in (-14, 9.4) else 'wood', (a, y, b), (c, y, d), .85)
        for x in (-9.4, 0, 9.4):
            box('iron', (x, y - .0, 26), (1.9, 1.35, 1.5)); beam('iron', (x, y, 18), (x, y, 26), .28)
    for x in (-9.4, 9.4):
        beam('wood', (x, -4.2, 26.3), (x, 4.2, 26.3), .9)
    rails(-15, 15, 0, 19.3, step=2.9)


def trestle_03():
    """the broken end: the rails hang down, a wagon slid over the edge and caught"""
    bent(5)
    for k in (-1, 1):
        beam('wood', (-4 - k, k * 2, 18.2), (10.4, k * 2, 18.2), 1.0, 1.6); beam('dark', (5, k * 3, 11.4), (-1, k * 2, 17.6), .8)
        tube('steel', [(10.2, k * 1.9, 19.9), (-1, k * 1.9, 19.8), (-5, k * 1.9 + .3, 18.6), (-8, k * 1.6 + .5, 14.6), (-9.2, k * 1.2 + .6, 10)], .24, 4)
    for i in range(4):
        box('wood', (8.6 - i * 3, 0, 19.3), (.9, 5.8, .5))
    box('wood', (-6.4, .5, 16.6), (.8, 5.6, .5), rot=(8, -58, 0)); beam('wood', (-8, 3.4, -2), (-3.4, 2.6, 15.4), 1.2); beam('dark', (-10, -3, -1), (-3, -3.4, 7), 1.0); beam('dark', (-13, 1, .4), (-4, -4, 1.4), 1.1)
    tub(at(-3.1, .1, 19.6, ry=-52), False); heap('ore', (-10.5, 0, 0), 4.6, 4.2, 2.8, 4, None, 7, 2); railing((0, -4.1, 19.4), (10, -4.1, 19.4), 3, 2, mid=False); box('dark', (5, -3.6, 19.45), (10.4, 1.1, .3))


def wagon():
    """a full wagon on its own rails' height (0.5)"""
    tub(at(0, 0, .5), True, 3, 7, 2)


def wagon_02():
    """a wagon on its side, its ore spilt to the front"""
    tub(at(0, 1.2, 2.2, rx=68, rz=8), False); heap('ore', (.4, -3.4, 0), 4.2, 3.4, 2.0, 9, None, 9, 3); wheel(1.0, .4, at(5.6, -1, .4, rx=80), 0, 9, .5, 0, 'iron', 'iron', .4)


def gateway():
    """the timber mouth of a passage, clear 19 x 15.6, dry stone at its sides, a lamp"""
    for k in (-1, 1):
        a, b = (k * 11, -1.2, -3), (k * 10.6, -1.2, 16.6); beam('wood', a, b, 2.3); band(a, b, (.3, .9), 2.3); a, b = (k * 11.6, 2, -3), (k * 11.2, 2, 16.6); beam('dark', a, b, 2)
        slab('stone', (k * 11.1, -1.2, -2), (3.6, 3.6, 3.6), b=.3); r = random.Random(5 + k)
        z = -2
        for i in range(5):  # dry stone packing
            h = r.uniform(3.3, 4.2); slab('stone', (k * (15 + r.uniform(-.4, .4)), 1.2, z), (6.4 - i * .55 + r.uniform(-.4, .4), 4.4, h), b=.35, rot=(0, 0, r.uniform(-4, 4))); z += h - .1
        beam('wood', (k * 10.6, -1.2, 15.2), (k * 8.2, -1.2, 17.2), 1.1); gusset((k * 12, -2.7, 19.2), 4.0, -k)
    a, b = (-14, -1.2, 17.8), (14, -1.2, 18.1); beam('wood', a, b, 2.4, 2.6); band(a, b, (.3, .7), 2.4, 2.6); beam('dark', (-14, 2, 17.8), (14, 2, 17.8), 2, 2.4)
    r = random.Random(3)
    for i in range(9):
        x = -11.6 + 2.9 * i; h = r.uniform(3.4, 6.2) * (1.15 - abs(x) / 22); box('dark' if i % 2 else 'wood', (x, .6, 19 + h / 2), (2.6, .6, h), rot=(r.uniform(-4, 4), r.uniform(-3, 3), 0))
    beam('iron', (6.4, -2.2, 18.7), (6.4, -4.4, 18.7), .3); lantern((6.4, -4.2, 18.7), 1.1)


def props():
    """a plain set of props for the inside of a passage, clear 16.6 x 14"""
    for k in (-1, 1):
        a, b = (k * 9.6, 0, -3), (k * 9.5, 0, 15); beam('wood', a, b, 1.6); band(a, b, (.85,), 1.6)
    beam('wood', (-11, 0, 15.9), (11, 0, 15.6), 1.8, 1.7); [box('dark', (x, .2, 16.9), (3.3, 5, .4), rot=(0, x, 0)) for x in (-7.6, -3.8, 0, 3.8, 7.6)]


def tipple():
    """the ore bunker over the way in: clear 20 x 16, 34 wide, 33 high; a chute over a wagon, stairs, a big lamp in the gate"""
    for k in (-1, 1):
        for y in (-7, 0, 6):
            a, b = (k * (13 + (y < 0) * .8), y, -3), (k * 12, y, 20); beam('wood', a, b, 2.0); band(a, b, (.22, .9), 2.0); slab('stone', (k * 13.3, y, -3), (4, 4, 4.6), b=.4)
        for a, b in ((-7, 0), (0, -7), (0, 6)):
            beam('dark', (k * 13.6, a, 2.5), (k * 12.2, b, 18), .9)
        gusset((k * 13.4, -8.3, 21), 4.2, -k)
        beam('wood', (k * 12.4, -7, 15), (k * 8, -7, 19.6), 1.4)
    for y in (-7, 0, 6):
        a, b = (-16, y, 20.6), (16, y, 20.6); beam('wood', a, b, 1.8, 2.2); band(a, b, (.08, .5, .92), 1.8, 2.2)
    # the bunker: planks in iron hoops, wider to the top
    for k in (-1, 1):
        for i in range(5):
            z = 22 + i * 2.25; o = i * .42; box('wood' if i % 2 else 'dark', (0, k * (5 + o) - .5, z + 1.1), (22 + o * 2, .7, 2.15), rot=(-k * 10, 0, 0)); box('wood' if (i + 1) % 2 else 'dark', (k * (11 + o), -.5, z + 1.1), (.7, 10.4 + o * 2, 2.15), rot=(0, k * 10, 0))
        for x in (-9.4, -3.2, 3.2, 9.4):
            beam('iron', (x * .98, k * 5.4 - .5, 21.6), (x * 1.08, k * 7.4 - .5, 33.4), .55, .4)
        beam('iron', (-13.4, k * 7.5 - .5, 32.9), (13.4, k * 7.5 - .5, 32.9), .6, .8); beam('iron', (k * 13.3, -8.2, 32.9), (k * 13.3, 7.2, 32.9), .6, .8)
    box('dark', (0, -.5, 21.9), (21, 9, .8)); heap('ore', (0, -.5, 31.6), 12, 6.8, 4.2, 2, None, 13, 3)
    # the chute to the left over the wagon
    q = at(-15, -9.4, 12.8, rz=0, ry=0)
    for k in (-1, 1):
        beam('rust', (-9.4 + k * 1.9, -6, 23.6), (-13 + k * 1.9, -13.4, 11.2), .35, 2.4)
    beam('rust', (-9.4, -6, 22.7), (-13, -13.4, 10.2), 3.9, .35); beam('iron', (-14.6, -9.4, 18), (-8.6, -9.4, 18), .5, .7); beam('wood', (-17, -10.6, -2), (-14.6, -10.6, 15.4), 1.0)
    M = at(-13.4, -16, .2, rz=90); tub(M, True, 6, 7, 2); rails(-6, 6, 0, -.45, M)
    deck('wood', 11, 16.4, -9.6, 6.4, 21.9, 3, along=False, seed=3); railing((16.2, -9.4, 22), (16.2, 6, 22), 3.2, 3); railing((11.4, -9.4, 22), (16.2, -9.4, 22), 3.2, 1); ladder((14, -12.8, -1), (14, -9.8, 22))
    beam('iron', (0, -8, 20.6), (0, -11, 20.6), .5); lantern((0, -10.6, 20.4), 2.5); railing((-11, -8.6, 21.6), (11, -8.6, 21.6), 2.4, 5, mid=False)


def bellows(M, z0, h, n):
    """a standing bellows: leather folds between iron hoops and two boards"""
    pr = [(5.0, z0)]
    for i in range(n):
        pr += [(5.5, z0 + h * (i + .5) / n), (4.2, z0 + h * (i + 1) / n)]
    lathe('leather', pr, 14, M, False)
    for i in range(n):
        ringband('rust', 5.42, 5.72, .35, 14, M @ at(0, 0, z0 + h * (i + .5) / n, rx=90))
    for z in (z0 - .8, z0 + h):
        cyl('wood', (0, 0, z), 5.9, .9, 14, None, M); cyl('iron', (0, 0, z + .15), 6.05, .55, 14, None, M)


def pump():
    """the great pump, 44 wide, 34 high: a rocking iron beam over a riveted boiler, a tall bellows and a pressed one, pipes into the rock"""
    slab('stone', (0, 1, -3), (41, 15, 4.6), b=.4); slab('stone', (0, 1, 1.5), (15, 12, 1.5), b=.3)
    for y in (-4.6, 5):  # the A frames
        for k in (-1, 1):
            a, b = (k * 8.4, y, 1.5), (k * 1.1, y, 23.6); beam('wood', a, b, 1.9); band(a, b, (.1, .45, .9), 1.9)
        beam('wood', (-5.4, y, 12.5), (5.4, y, 12.5), 1.3, 1.6); box('iron', (0, y, 23.6), (4.4, 2.3, 4))
        if y < 0:
            rivets('steel', [(a, y - 1.15, 23.6 + b) for a in (-1.6, 1.6) for b in (-1.4, 1.4)], .3)
    beam('steel', (0, -6, 23.8), (0, 6, 23.8), 1.4)
    B = at(0, .2, 23.8, ry=9)  # the beam: higher on the left
    o = [(-17, -1.5), (-9, -2.4), (0, -3.1), (9, -2.4), (17, -1.5), (17, 1.5), (9, 2.6), (0, 3.7), (-9, 2.6), (-17, 1.5)]
    plate('iron', o, -.7, .7, B)
    for a, b in zip(o, o[1:] + o[:1]):
        beam('steel', (a[0], 0, a[1]), (b[0], 0, b[1]), 2.1, .55, B)
    rivets('steel', [(x, -.7, z) for x in (-13.5, -10, -6.5, -3, 3, 6.5, 10, 13.5) for z in (-1.0, 1.1)], .3, B)
    for x0, x1, z0, z1 in ((-9, -3, -1.6, 1.9), (3, 9, 1.9, -1.6)):
        beam('steel', (x0, -.9, z0 * .8), (x1, -.9, z1 * .8), .5, .5, B)
    for k in (-1, 1):  # the arch heads and the rods
        pts = [(k * 17, -2.4), (k * 18.3, -2.0), (k * 18.9, 0), (k * 18.4, 2.6), (k * 17, 3)]; plate('iron', pts if k > 0 else pts[::-1], -1.3, 1.3, B)
        top = 23.8 - k * 2.9
        for y in (-.7, 1.1):
            beam('steel', (k * 18.6, y, top), (k * 17.4, y, 17.2 if k < 0 else 9.6), .32)
        box('iron', (k * 17.4, .2, 16.8 if k < 0 else 9.2), (2.6, 3, 1.2))
    bellows(at(-17.4, .2, 0), 2.6, 13, 5); bellows(at(17.4, .2, 0), 2.6, 5.6, 5)
    # the boiler and its fire
    lathe('iron', [(5.2, 2.6), (5.2, 11.4), (5.0, 12.8), (3.7, 14.6), (1.5, 15.6), (.1, 15.8)], 14, at(0, .6, 0)); [cyl('rust', (0, .6, z), 5.42, .7, 14) for z in (2.8, 8.4, 11.2)]
    for i in range(14):
        a = 2 * pi * i / 14; rivets('steel', [(math.cos(a) * 5.4, .6 + math.sin(a) * 5.4, z + .7) for z in (11.2,)], .26, None, (0, 0, 1))
    # the fire hole: low and wide, its door swung open to the left; the ash pan under it
    plate('iron', [(-3.6, 2.9), (3.6, 2.9), (3.6, 7.4), (-3.6, 7.4)], -5.6, -4.0); plate('fire', [(-2.5, 4.4), (2.7, 4.4), (2.7, 6.3), (-2.5, 6.3)], -5.75, -5.4)
    for z in (4.1, 6.6):
        beam('steel', (-3.0, -5.8, z), (3.2, -5.8, z), .5, .5)
    Q = at(-3.3, -5.8, 0, rz=62); plate('iron', [(-5.2, 3.7), (0, 3.7), (0, 7), (-5.2, 7)], -.3, .15, Q); [beam('steel', (-4.9, -.4, z), (-.2, -.4, z), .5, .25, Q) for z in (4.4, 6.3)]
    box('steel', (.3, -6.6, 1.9), (5, 2, .5)); heap('ore', (6.4, -5.6, 1.5), 2.6, 1.8, 1.6, 8, None, 5)
    # the pressure gauge: small, on the pipe at the right
    beam('steel', (10.8, 6.2, 15.4), (10.8, 4.5, 15.4), .35); cyl('steel', (10.8, 4.6, 15.4), .85, .4, 10, None, None, (90, 0, 0)); beam('iron', (10.8, 4.1, 15.4), (11.2, 4.1, 15.9), .16)
    pipe('iron', [(0, 1.4, 15), (0, 2.6, 18.6), (0, 6.4, 20), (0, 7.4, 24), (0, 7.4, 40)], 1.35, 9, None, ((3, .1), (3, .5)))
    for k in (-1, 1):  # the pipes along the wall and up
        pipe('iron', [(k * 5, 3, 5.4), (k * 9.6, 4.4, 5.4), (k * 10.6, 5, 6.6), (k * 10.8, 6.4, 19), (k * 12, 7, 20.6), (k * 24, 8, 21)], 1.05, 8, None, ((0, .5), (2, .1), (2, .6), (4, .12), (4, .5)))
        pipe('steel', [(k * 17.4, 6, 3.4), (k * 17.4, 8.4, 4.6), (k * 17.6, 8.6, 12), (k * 17.6, 9, 36)], .8, 7, None, ((2, .15), (2, .45)))
        beam('iron', (k * 10.8, 3.4, 12), (k * 10.8, 6, 12), .3); handwheel((k * 10.8, 3.4, 12), 1.5)
    tube('leather', [(12.4, -1, 2.6), (10.4, -4.4, 1.2), (6.4, -7.6, .4), (1, -9.2, .2), (-4, -8.2, .3)], .5, 6)
    lantern((-6, -6.6, 12), 1.35); beam('iron', (-5.6, -5.4, 12.2), (-6, -6.8, 12.2), .3)


def crib(top=41, seed=3):
    """a chock: thick round logs notched over each other from the floor to the roof, 9 wide (scaled a little to the ceiling), packed with broken stone"""
    r = random.Random(seed); z = -2.5; i = 0
    while z < top:
        w = r.uniform(1.6, 1.95)
        for k in (-1, 1):
            L0, L1 = -r.uniform(4.2, 4.9), r.uniform(4.2, 4.9); c = k * 2.7 + r.uniform(-.2, .2); d = c + r.uniform(-.3, .3); e = w * r.uniform(.85, 1)
            a, b = ((L0, c, z + w), (L1, d, z + w)) if i % 2 else ((c, L0, z + w), (d, L1, z + w)); tube('old', [a, b], [w, e], 7, False)
        if i % 2 == 0:
            rock('stone', (r.uniform(-.4, .4), r.uniform(-.4, .4), z + 2.6), (3.7, 3.7, 3.4), i, 11)
        z += w * 1.6; i += 1


def crib_02():
    """the same for the low rooms"""
    crib(25, 8)


def office():
    """the foreman's office, now the chief's seat: 36 wide, 27 high; below an open hall with maps, a desk and a safe, above a lit cabin with a balcony"""
    slab('stone', (0, 1, -4), (37, 16.4, 5), b=.4); deck('wood', -17.6, 17.6, -7, 8, 1.15, 7, seed=1, t=.4)
    for x in (-17, -6.4, 6.4, 17):
        a, b = (x, -6.2, .9), (x, -6.2, 12.6); beam('wood', a, b, 1.5); band(a, b, (.1, .9), 1.5)
        if abs(x) < 10:
            beam('dark', (x, -6.2, 9), (x + (3 if x < 0 else -3), -6.2, 12.4), .9)
    for i in range(12):
        box('dark' if i % 3 else 'wood', (-16.5 + i * 3, 6.6, 6.8), (2.88, .6, 11.6))
    for k in (-1, 1):
        for i in range(4):
            box('dark' if i % 2 else 'wood', (k * 17.6, -4 + i * 3.4, 6.8), (.6, 3.2, 11.6))
    beam('wood', (-18.6, -6.2, 13.2), (18.6, -6.2, 13.2), 1.8, 1.7); deck('dark', -18.2, 18.2, -9.6, 7, 14.3, 5, seed=2, t=.6)
    for x in (-17, -6.4, 6.4, 17):
        beam('dark', (x, -9.6, 13.7), (x, 7, 13.7), .8)
    railing((-18, -9.3, 14.5), (18, -9.3, 14.5), 3.3, 8, m='iron')
    # the cabin: plank wall, four lit windows with upright bars, a door
    for i in range(10):
        box('wood' if i % 2 else 'dark', (-13.5 + i * 3, -3.4, 19.4), (2.9, .7, 9.8))
    for k in (-1, 1):
        box('dark', (k * 15, 1.6, 19.4), (.7, 10.4, 9.8)); beam('wood', (k * 15, -3.6, 14.4), (k * 15, -3.6, 24.6), 1.3)
    for x in (-10.6, -4.8, 5.2, 10.8):
        box('lamp' if x in (-4.8, 10.8) else 'iron', (x, -3.82, 19.8), (3.4, .3, 4)); [box('iron', (x + d, -4.0, 19.8), (.28, .3, 4)) for d in (-.6, .6)]
        for d in (-2, 2):
            box('wood', (x + d, -4, 19.8), (.6, .6, 5))
        box('wood', (x, -4.1, 22.3), (4.8, .8, .6)); box('wood', (x, -4.2, 17.5), (4.8, 1.0, .5))
    box('iron', (.2, -3.9, 18.4), (3.6, .4, 7.4)); rivets('steel', [(.2 + a, -4.1, 18.4 + b) for a in (-1.3, 1.3) for b in (-3, 0, 3)], .26)
    for i in range(3):  # steps, to the right of the middle
        slab('stone', (3.4, -8.4 - i * 1.5, -5), (9 + i * 1.2, 3, 5.6 - i * 1.5), b=.2)
    # the stair to the balcony on the left, the hoist on the right
    for k in (-1, 1):
        beam('wood', (-24.6, -6.4 + k * 1.7, -2), (-17.6, -6.4 + k * 1.7, 14.4), .6, 1.3); beam('wood', (-24.2, -6.4 + k * 1.8, 2.4), (-17.4, -6.4 + k * 1.8, 18), .4)
    for i in range(9):
        t = (i + .8) / 9.4; box('dark', (-24.6 + 7 * t, -6.4, -2 + 16.4 * t), (1.5, 3.6, .35))
    beam('wood', (20.6, -5, -4), (20.6, -5, 27), 1.7); band((20.6, -5, -4), (20.6, -5, 27), (.3, .6, .95), 1.7); beam('wood', (20.6, -3, 25.6), (20.6, -12, 27.2), 1.4); beam('dark', (20.6, -5, 19), (20.6, -10, 26), .9)
    beam('iron', (20.6, -11, 27), (20.6, -11, 9), .22); ringband('iron', .6, 1.2, .7, 10, at(20.6, -11, 26, rz=90)); tub(at(20.6, -11, 3.8, rz=8, ry=4), True, 5, 6, 3); [beam('iron', (20.6, -11, 13), (20.6 + a, -11 + b, 8.7), .22) for a in (-3, 3) for b in (-2, 2)]
    # the roof of rusty sheets, a stove pipe
    for i in range(9):
        x = -16 + i * 4; box('rust' if i % 3 else 'steel', (x, -1.6, 26.2 + .12 * (i % 2)), (4.2, 14.4, .35), rot=(11, 0, 0))
    beam('wood', (-17.6, -7.6, 24.4), (17.6, -7.6, 24.4), .9, 1.0); [beam('dark', (x, -8.4, 24.6), (x, -3.8, 21), .6) for x in (-15, 15)]
    pipe('iron', [(10.6, 2, 25), (10.6, 2, 31), (10.6, 4.5, 34), (10.6, 9, 35)], .9, 7, None, ((0, .6), (1, .5)))
    # below: the maps on the wall
    for x, z, w, h, t in ((-10.6, 7.6, 7.4, 5.8, -2), (-2.6, 8.6, 5.4, 4.2, 3), (3.9, 7.4, 5.6, 5.8, -3)):
        box('paper', (x, 6.15, z), (w, .14, h), rot=(0, t, 0)); r = random.Random(int(w * 10)); p = [(x - w * .4, 6.02, z - h * .1)]
        for i in range(4):
            p.append((p[-1][0] + w * .2, 6.02, z + r.uniform(-.32, .32) * h))
        for a, b in zip(p, p[1:]):
            beam('dark', a, b, .1, .26)
        hull('cloth', [(p[3][0] + math.cos(j) * .45, 6.0, p[3][2] + math.sin(j) * .45) for j in range(6)] + [(p[3][0], 5.9, p[3][2])])
    # the desk with papers, a lamp, coins; the chair of a wagon's end and springs
    D = at(-4.2, -1.0, 1.3, rz=20); box('wood', (0, 0, 3.4), (11, 4.6, .6), D); [box('dark', (k * 3.9, 0, 1.6), (2.6, 4, 3.2), D) for k in (-1, 1)]; [box('brass', (k * 3.9, -2.05, z), (1.0, .2, .25), D) for k in (-1, 1) for z in (1, 2.3)]
    box('paper', (-1, -.4, 3.75), (4, 2.6, .1), D, (0, 0, 12)); box('paper', (2.8, .3, 3.78), (2.2, 2.8, .1), D, (0, 0, -14)); lantern((-4.3, .4, 6.0), 1.0, D); hull('brass', [(4 + math.cos(j) * .8, -.8 + math.sin(j) * .6, 3.7) for j in range(6)] + [(4, -.8, 4.5)], D)
    T = D @ at(.4, 4.6, 0, rz=-14)  # a plain chair with a low leather back, pushed aside
    box('dark', (0, 0, 2.4), (3.8, 3.4, .6), T); box('cloth', (0, 0, 2.9), (3.4, 3, .5), T); box('dark', (0, 1.5, 5), (3.8, .5, 2.6), T, (-8, 0, 0)); [beam('dark', (k * 1.7, 1.4, 0), (k * 1.7, 1.6, 6.4), .5, None, T) for k in (-1, 1)]; [beam('dark', (k * 1.7, -1.4, 0), (k * 1.7, -1.4, 4.4), .5, None, T) for k in (-1, 1)]
    crate((3.6, 4.4, 1.3), (3.4, 3, 3), rz=8); barrel((14.6, -4, 1.3), .9)
    # the safe: door ajar, its wheel and bolts
    S = at(11.6, 2, 1.3, rz=-12)
    for c, s in (((0, 2.6, 4), (7.4, .5, 8)), ((-3.5, 0, 4), (.6, 5, 8)), ((3.5, 0, 4), (.6, 5, 8)), ((0, 0, .3), (7.4, 5, .6)), ((0, 0, 7.8), (7.4, 5, .6)), ((0, .6, 4), (6.6, 3.6, .3))):
        box('iron', c, s, S)
    [box('brass', (x, .2, z), (1.5, .8, .5), S) for x, z in ((-2, 4.4), (-.2, 4.4), (-1.1, 4.95), (1.8, .9), (0, .9), (.9, 1.4))]
    Q = S @ at(3.6, -2.6, 0, rz=58); box('steel', (-3.4, -.4, 4), (6.8, .9, 7.4), Q); wheel(1.6, .4, Q @ at(-3.4, -1.3, 4.2), 6, 12, .2, 0, 'brass', 'brass', .25); [box('steel', (-7, -.3, z), (.8, .4, .5), Q) for z in (1.6, 4, 6.4)]; [box('iron', (-3.4, -.9, z), (6.4, .2, .5), Q) for z in (1.2, 7)]
    # chests at the left
    for x, y, s, t in ((-13, -2.6, 1.0, 14), (-13.6, 2.6, .85, -6)):
        K = at(x, y, 1.3, rz=t, s=s); box('dark', (0, 0, 1.4), (5, 3.2, 2.8), K); hull('wood', [(a, b, c) for a in (-2.5, 2.5) for b, c in ((-1.6, 2.8), (1.6, 2.8), (-1.1, 3.8), (1.1, 3.8))], K); [box('iron', (a, 0, 1.6), (.45, 3.45, 3.4), K) for a in (-1.7, 1.7)]; box('brass', (0, -1.7, 2.6), (.9, .3, 1), K)
    for x in (-11.7, 11.7):
        lantern((x, -7.6, 12.4), 1.35); beam('iron', (x, -6.4, 12.6), (x, -8, 12.6), .3)
    beam('dark', (-17.8, -8.3, 26.0), (17.8, -8.3, 26.3), 1.3); [beam('wood', (x, -8.3, 24.4), (x, -8.3, 26.2), .8) for x in (-15, -6, 4, 15)]  # the ridge log
    skull = at(-8.4, -7.7, 27.1, s=1.75, rx=20, ry=7, rz=16) @ at(0, 0, -.75)  # the skull of a hyena lies on it: the chief's sign
    def head(m, P): hull(m, P, skull)
    K = (-1, 1)
    head('bone', [(k * a, b, c) for k in K for a, b, c in ((1.45, .2, 1.9), (1.05, -.1, 2.9), (.9, 1.6, 1.6), (.35, 1.0, 3.5), (.85, -.9, 1.5), (.45, -.8, 2.75), (.8, 1.2, .9))])
    head('bone', [(k * a, b, c) for k in K for a, b, c in ((.8, -.7, 2.1), (.45, -1.0, 2.5), (.55, -2.7, 1.25), (.36, -2.9, 1.5), (.62, -2.5, .55), (.9, -.5, 1.0))])
    for k in K:
        head('bone', [(k * a, b, c) for a, b, c in ((.8, -.9, 1.35), (1.65, -.5, 1.65), (1.7, .5, 1.8), (.9, -.8, 1.0), (1.6, .4, 1.35), (1.55, -.5, 1.3))])  # the cheek bone
        head('iron', [(k * a, b, c) for a, b, c in ((.42, -1.12, 1.95), (1.12, -.75, 1.85), (1.05, -.7, 2.45), (.62, -.95, 2.5), (.8, -.3, 2.1))])
    head('iron', [(-.22, -2.92, 1.2), (.22, -2.92, 1.2), (0, -2.8, 1.62), (0, -2.4, 1.3)])
    for k, h in ((-1, 9.6), (1, 8.8)):  # two plain dust sheets of grey canvas, straight hems with a batten
        x = k * 14.6; beam('iron', (x - 2.9, -10.2, 25.0), (x + 2.9, -10.2, 25.0), .35)
        sheet('cloth', lambda u, v: (x + (u - .5) * 5.2, -10.3 + .28 * math.sin(u * 10 + v * 2) * (.4 + v), 25 - v * h), 6, 3, True, False, off=.12); beam('dark', (x - 2.8, -10.3, 25 - h), (x + 2.8, -10.3, 25 - h - .1), .4)
    F = at(-15.4, -11.8, -1.6); lathe('iron', [(.3, 2.2), (1.7, 3.4), (2.0, 4.6), (1.7, 4.6), (.2, 3.8)], 8, F, False); [beam('iron', (math.cos(a) * 1.7, math.sin(a) * 1.7, -2.6), (math.cos(a) * .7, math.sin(a) * .7, 3), .3, None, F) for a in (.5, 2.6, 4.7)]  # one basket of fire at the side
    for i, h in enumerate((2.6, 1.9, 1.6)):
        c, t = math.cos(i * 2.2) * .7 * (i > 0), math.sin(i * 2.2) * .7 * (i > 0); hull('lamp', [(c + .7, t, 4.2), (c - .35, t + .6, 4.2), (c - .35, t - .6, 4.2), (c * 1.2 + .35, t, 4.2 + h * .45), (c * 1.2 - .3, t + .2, 4.2 + h * .45), (c * .8 + .2, t, 4.2 + h)], F)


def stamps():
    """the ore mill, 33 wide, 29 high: five iron-shod stamps lifted by a cam shaft, a great wheel at the side, a hopper behind"""
    slab('stone', (0, 1, -3), (33, 13, 4.4), b=.4); slab('dark', (-3, -.6, 1.3), (22, 6.6, 2.6), b=.2)
    for x in (-13.6, 7.6):
        a, b = (x, -.4, 1), (x, -.4, 27); beam('wood', a, b, 2.2); band(a, b, (.12, .5, .93), 2.2); beam('dark', (x, 7, 0), (x, 0, 17.6), 1.4); beam('dark', (x, -6, .6), (x, -1, 11), 1.2)
    for z, w in ((9.6, 1.5), (20.4, 1.6), (26.4, 2.1)):
        for y in (-1.9, 1.1):
            beam('wood', (-15, y, z), (9, y, z), 1.0, w)
    H = (.4, 3.6, 1.2, 4.6, 2.2)
    for i in range(5):
        x = -11 + i * 4; h = H[i]; beam('dark', (x, -.4, 7.6 + h), (x, -.4, 25.4 + h), 1.5); box('steel', (x, -.4, 5.7 + h), (2.7, 2.7, 4)); box('iron', (x, -.4, 7.4 + h), (2.95, 2.95, .7)); box('iron', (x, -1.6, 14.6 + h), (1.9, 1.7, .8))
    beam('steel', (-15.6, -3.6, 13.6), (12.8, -3.6, 13.6), 1.4)
    for i in range(5):
        a = [2.9, .7, 2.2, .35, 1.3][i]; x = -11 + i * 4
        for k in (0, pi):
            c, s = math.cos(a + k), math.sin(a + k); hull('rust', [(x + e, -3.6 + c * p - s * q, 13.6 + s * p + c * q) for e in (-.45, .45) for p, q in ((0, -.9), (0, .9), (2.7, -.1), (2.4, .7))])
    for x in (-15.2, 9.4):
        beam('wood', (x, -3.6, 0), (x, -3.6, 13), 1.4); box('iron', (x, -3.6, 13.6), (1.9, 2.6, 2.4))
    wheel(8.2, 1.6, at(12.6, -3.6, 13.6, rz=62), 8, 28, .14, 30, 'iron', 'rust', .15)
    q = [(-13, 4, 19), (7, 4, 19), (7, 5, 19), (-13, 5, 19)]  # the hopper behind and its chute
    hull('dark', [(-12, 2.4, 17), (6, 2.4, 17), (-12, 4.4, 17), (6, 4.4, 17), (-14, 2.4, 25.6), (8, 2.4, 25.6), (-14, 9, 25.6), (8, 9, 25.6)]); heap('ore', (-3, 5.6, 25.2), 10, 3.4, 3.2, 5, None, 9, 2); beam('iron', (-14.4, 2.2, 25.2), (8.4, 2.2, 25.2), .5, .9)
    beam('rust', (-3, 5, 17), (-3, 1.8, 6), 18, .4)
    box('rust', (-3, -4.4, 3.2), (20, .4, 2.6), rot=(-14, 0, 0)); heap('ore', (-6, -8, 0), 6, 3.4, 2.6, 7, None, 8, 3); heap('stone', (4.4, -7.4, 0), 4, 2.8, 1.7, 8, None, 5, 1)
    lantern((-13.6, -3.6, 21), 1.4); beam('iron', (-13.6, -1.6, 21.3), (-13.6, -4, 21.3), .35)
    for i in range(16):  # an old nest on top (the vultures of the shaft)
        r = random.Random(i); a = i * 2.4; c, s = math.cos(a), math.sin(a); beam('dark' if i % 2 else 'wood', (1 + c * 3.4 - s * 2.2, s * 3 + c * 2, 27.7 + r.uniform(0, 1)), (1 + c * 3.2 + s * 2.6, s * 3 - c * 2.4, 27.9 + r.uniform(.2, 1.6)), .3)


def grille(x0, x1, z0, z1, y, M=None, torn=False, n=5, m='steel'):
    """an iron net in a frame"""
    w, h = x1 - x0, z1 - z0
    for a, b in (((x0, y, z0), (x1, y, z0)), ((x0, y, z1), (x1, y, z1)), ((x0, y, z0), (x0, y, z1)), ((x1, y, z0), (x1, y, z1))):
        beam('iron', a, b, .4, None, M)
    st = (w + h) / (n + 1)
    for i in range(1, n + 1):
        for k in (0, 1):
            if torn and (i + k) % 3 == 0: continue
            t = i * st; a = (max(0, t - h), min(t, h)); b = (min(t, w), max(0, t - w)); f = (lambda p: (x0 + p[0], z0 + p[1])) if k else (lambda p: (x1 - p[0], z0 + p[1]))
            p, q = f(a), f(b); beam(m, (p[0], y + (k - .5) * .16, p[1]), (q[0], y + (k - .5) * .16, q[1]), .34, .34, M)


def pens():
    """three pens for the dogs, 32 wide, 14 high: plank walls, iron nets, straw, a door off its hinge, sheets weighed down with stones"""
    slab('stone', (0, 1, -3), (33, 13, 3.6), b=.3)
    for i in range(4):
        x = -15.6 + i * 10.4; a, b = (x, -5, .4), (x, -5, 11.4); beam('wood', a, b, 1.4); band(a, b, (.12, .9), 1.4); beam('wood', (x, 6.4, 0), (x, 6.4, 13.4), 1.3)
        for j in range(4):
            box('dark' if (i + j) % 2 else 'wood', (x, .7, 1.8 + j * 2.15), (.5, 11, 2.0), rot=(((i * 5 + j * 3) % 5 - 2) * .8, 0, 0))
    for i in range(11):
        box('dark' if i % 3 else 'wood', (-15 + i * 3, 6.9, 6.6), (2.85, .5, 13))
    beam('wood', (-17, -5, 11.8), (17, -5, 11.8), 1.4, 1.3); beam('wood', (-17, 6.4, 13.8), (17, 6.4, 13.8), 1.2, 1.2)
    for i in range(8):
        x = -15 + i * 4.3; box('rust' if i % 3 else 'steel', (x, .3, 13.35 + .14 * (i % 2)), (4.4, 15, .3), rot=(9.5, 0, (i * 7 % 5 - 2) * .9))
    [rock('stone', (x, y, z), (1.3, 1.1, .8), i, 9) for i, (x, y, z) in enumerate(((-9, -2, 13.6), (3, 1, 14.2), (11.4, -3, 13.6)))]
    grille(-14.6, -6.2, 1.0, 9.6, -5); grille(-14.6, -6.2, 5.2, 5.4, -5, n=0)
    grille(6.2, 14.8, 1.0, 9.6, -5, torn=True)
    grille(0, 8.4, 0, 8.6, 0, at(-4.4, -5.2, .7, rz=-62, ry=-4))  # the open door of the middle pen
    for x in (-10.4, 0, 10.4):
        r = random.Random(int(x)); hull('straw', [(x + math.cos(2 * pi * i / 9) * 4.2 * r.uniform(.85, 1.1), 1.4 + math.sin(2 * pi * i / 9) * 3.6, .5) for i in range(9)] + [(x + math.cos(2 * pi * i / 7) * 3, 1.8 + math.sin(2 * pi * i / 7) * 2.6, 1.7) for i in range(7)] + [(x, 2, 1.4)])
        for i in range(6):
            a = r.uniform(0, 6); beam('straw', (x + math.cos(a) * 3.4, 1.2 + math.sin(a) * 3, 1.0), (x + math.cos(a + .5) * 5, .6 + math.sin(a + .5) * 4.4, .75), .22)
    for x, y in ((-12, -7.4), (4.6, -7.2)):
        lathe('steel', [(1.3, -.4), (1.7, .42), (1.45, .42), (1.0, .1), (0, .1)], 9, at(x, y, 0), False)
    bone((8.8, -7.2, .3), 2.6, 20); bone((-3, -8.4, .3), 2, -40); bone((1.6, -2.6, 1.0), 2.2, 70)
    tube('iron', [(5.2, -5.8, 7), (5.6, -7, 3), (6.4, -8.4, .4), (9.6, -10, .3), (11, -9, .3)], .2, 4); ringband('leather', .8, 1.05, .5, 9, at(11.6, -8.8, .2, rx=90))
    lantern((-5.2, -7, 11), 1.3); beam('iron', (-5.2, -5.4, 11.3), (-5.2, -7.4, 11.3), .3)
    # before the pens: a bed in half an ore tub's hoop, two big bowls, gnawed bones, a stake with its chain
    q = at(-8.8, -9.8, 0, rz=8); tube('wood', [(math.cos(2 * pi * i / 10) * 3.7, math.sin(2 * pi * i / 10) * 2.6, .55) for i in range(11)], .75, 6, False, q); hull('straw', [(math.cos(2 * pi * i / 9) * r, math.sin(2 * pi * i / 9) * r * .7, z) for i in range(9) for r, z in ((3.4, .2), (2.6, .95))], q); bone((.6, -.3, 1.2), 3.4, 34, q)
    for x, y, r in ((1.4, -9.8, 2.5), (6.2, -10.6, 1.8)):
        lathe('steel', [(r * .8, -.4), (r, 1.5), (r * .84, 1.5), (r * .6, .6), (0, .6)], 10, at(x, y, 0), False)
    hull('rust', [(1.4 + math.cos(2 * pi * i / 7) * 1.7, -9.8 + math.sin(2 * pi * i / 7) * 1.7, .7) for i in range(7)] + [(1.4, -9.8, 1.8)]); bone((1.8, -9.6, 2.0), 4.4, 25)
    bone((11.6, -9.4, .6), 6.4, 22); bone((13.0, -8.2, 1.3), 5.0, -38); bone((10.4, -7.6, .5), 4.0, 80)
    beam('wood', (7.9, -7.6, -1), (8.1, -7.7, 2.6), .7)
    # on the roof: bales of straw, a cask, planks: the store for the winter
    for i, (x, y, z, t) in enumerate(((-12.4, 3, 0, 4), (-7.6, 3.4, 0, -5), (-10, 3.4, 2.6, 7), (6.2, 3.2, 0, 3), (11, 3, 0, -6), (-2.9, 3.4, 0, 9))):
        box('straw', (x, y, 15.1 + z), (4.4, 3, 2.6), None, (0, 0, t)); [box('rust', (x + a, y, 15.1 + z), (.25, 3.1, 2.7), None, (0, 0, t)) for a in (-1.2, 1.2)]
    barrel((2.4, 2.6, 13.6), 1.0)


def bone(c, L, rz, M=None):
    q = at(*c, rz=rz); q = M @ q if M else q; beam('bone', (-L / 2, 0, 0), (L / 2, 0, 0), L * .13, None, q)
    for k in (-1, 1):
        for j in (-1, 1):
            rock('bone', (k * L / 2, j * L * .08, .05), (L * .12, L * .1, L * .1), j + k, 6, q)




def bulkhead():
    """the round iron gate against the magma, torn open: a riveted ring 30 across (clear 19 wide), the toothed door hanging aside"""
    M = at(0, 0, 10.2); n = 24
    ringband('iron', 10.6, 13.6, 3.4, n, M); ringband('rust', 12.9, 14.6, 4.4, n, M); ringband('steel', 10.4, 11.3, 4.0, n, M)
    for i in range(n):
        a = 2 * pi * (i + .5) / n; c, s = math.cos(a), math.sin(a)
        if s > -.75:
            rivets('steel', [(c * 12.1, -1.7, 10.2 + s * 12.1)], .5)
    for i in range(5):  # the bolts' jaws round it
        a = 2 * pi * i / 5 + .3; c, s = math.cos(a), math.sin(a)
        if s > -.6:
            box('iron', (0, -.2, 13.9), (3.2, 5.2, 2.6), M @ at(ry=90 - math.degrees(a)))
    for k in (-1, 1):  # props and stone at both sides
        a, b = (k * 16.6, 0, -3), (k * 15.8, 0, 27); beam('wood', a, b, 2.2); band(a, b, (.15, .5, .85), 2.2)
        r = random.Random(3 + k); z = -2
        for i in range(6 if k > 0 else 0):  # (an ore vein stands at the left)
            h = r.uniform(3.2, 4.4); slab('stone', (k * (20 + r.uniform(-.5, .5)), 1, z), (6.6, 5, h), b=.35, rot=(0, 0, r.uniform(-5, 5))); z += h - .1
        hull('stone', [(k * a, y, b) for a, b in ((8, -1), (15.6, -1), (15.6, 6.4), (13.2, 5.6), (10, 1.2)) for y in (-1.2, 2.4)]); hull('stone', [(k * a, y, b) for a, b in ((7.5, 25.2), (15.6, 25.2), (15.6, 14), (13.6, 15), (10.6, 20.6)) for y in (-.6, 2.8)])
    for i in range(8): slab('stone', (-17.4 + .5 * (i % 2), 5, -2 + i * 3.5), (5.6, 4, 3.6), b=.35, rot=(0, 0, (i * 5) % 7 - 3))  # packed behind the left prop, no dark slit
    beam('wood', (-24, 1, 26.2), (27, 1, 25.6), 2.2, 2.4); box('stone', (0, -.4, -.8), (17, 5, 1.8))
    # the door: torn off its hinge, cracked from rim to rim and folded along the crack, half its bolts gone
    D = at(22, -5.6, 9.7, rz=-26, rx=-9, ry=14); jag = [(2.6, 9.25), (.9, 5.4), (2.5, 2.4), (-.7, -.9), (.8, -4.4), (-3.2, -9.05)]; rad = math.radians
    for lo, hi, J, Q in ((74, 251, jag[::-1], D @ at(rz=5)), (251, 434, jag, D @ at(.55, .35, -.3, rz=-13, ry=-2))):
        arc = lambda r, n: [(math.cos(rad(lo + (hi - lo) * i / n)) * r, math.sin(rad(lo + (hi - lo) * i / n)) * r) for i in range(n + 1)]
        plate('iron', arc(9.6, 10)[1:-1] + J, -1.1, 1.1, Q); a, b = arc(10.1, 10), arc(8.3, 10)
        for i in range(10):  # the rim
            for k in (-1, 1):
                plate('rust', [a[i], a[i + 1], b[i + 1], b[i]], k * 1.45 - .4, k * 1.45 + .4, Q)
        rivets('steel', [(x, -1.85, z) for x, z in arc(9.2, 9)[:-1]], .42, Q)
        for z in (-5, .6, 5.6):  # straps with rivets
            w = math.sqrt(8.2 ** 2 - z * z); e = {-5: .2, .6: .6, 5.6: 1.2}[z]; x0, x1 = (-w, e - .6) if lo < 100 else (e + 1.0, w)
            box('rust', ((x0 + x1) / 2, -1.25, z), (x1 - x0, .5, 1.5), Q, (0, 2, 0)); n = max(2, int((x1 - x0) / 2.2)); rivets('steel', [(x0 + (x1 - x0) * (i + .5) / n, -1.5, z) for i in range(n)], .34, Q)
        for t in ((100, 152, 236) if lo < 100 else (296, 340, 398)):
            box('steel', (10.6, 0, 0), (2.4, 1.6, 1.7), Q @ at(ry=-t))
    beam('rust', (13.6, -1, 15), (17.4, -3, 14), 1.8, 2.4); beam('rust', (13.6, -1, 4), (17.4, -3, 5.4), 1.8, 2.4)
    for i, (x, y, z, s) in enumerate(((-6, -4.4, .2, 1.8), (9.6, -4.6, .2, 1.7), (4.4, -3.6, .1, 1.3), (-3, -7, 0, 1.0))):
        rock('stone', (x, y, z), (s, s * .9, s * .75), i, 10)
    beam('dark', (-13, -3, 0), (-4, -6.4, 1.4), 1.3)
    lavawall()


def lavawall():
    """behind the pool of lava: a cooled flow that fills the hole from side to side. Rough plates of very different size and thickness; the melt lies deep between them,
    yellow at the foot, red above, dead near the top"""
    r = random.Random(5); K = [Vector(p) for p in ((-19, 5), (-17.5, 12), (-14.5, 19.5), (-9, 23.6), (-3, 24.6), (1.6, 21.4), (4.6, 15.8), (9, 12.4), (16, 10.6), (21, 10))]; H0, H1 = -2.5, 28
    wave = lambda x, z, k: math.sin(x * .9 + z * .5 + k) * .5 + math.sin(z * 1.3 - x * .6 + k * 2.3) * .35 + math.sin(x * 2.3 + z * 2.9 + k * 4.1) * .3
    path = []
    for a, b, c, d in zip([K[0]] + K, K, K[1:], K[2:] + [K[-1]]):  # a smooth curve through K, then steps of equal length
        path += [.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3) for t in [i / 12 for i in range(12)]]
    run = [0]
    for a, b in zip(path, path[1:]): run.append(run[-1] + (b - a).length)
    W = run[-1]

    def on(x, z, d):
        """x along the wall, z up, d out of the rock towards the gate"""
        i = max(0, min(len(run) - 2, sum(1 for v in run if v <= x) - 1)); a, b = path[i], path[i + 1]; t = (b - a).normalized(); q = a + t * (x - run[i])
        lo, hi = path[max(i - 5, 0)], path[min(i + 6, len(path) - 1)]; t = (hi - lo).normalized(); d += 1.1 * math.sin(x * .33 + z * .2) + .9 * max(0, 1 - z / 5) ** 2
        return (q.x + t.y * d, q.y - t.x * d, z)
    nx, nz = int(W / 1.9), 18  # the bed of the cracks: hot, red or dead
    for i in range(nx):
        for k in range(nz):
            u = [(W * (i + a) / nx, H0 + (H1 - H0) * (k + b) / nz) for a, b in ((0, 0), (1, 0), (1, 1), (0, 1))]; x, z = u[0]; h = z + 5 * wave(x * .5, z * .3, 1)
            dead = wave(x * .42, z * .42, 7) + (z - 11) * .055 > .28 or x < 7
            add('crust' if dead else 'hot' if h < 5.5 else 'melt', [on(*q, .5 if dead else 0) for q in u], [(0, 1, 2, 3)])
    S = []  # seeds: a few big plates, crumbs crowding between them
    for rad, n in ((4.6, 9), (3.0, 22), (1.7, 60), (1.05, 60)):
        for _ in range(n * 6):
            q = (r.uniform(0, W), r.uniform(H0, H1), rad)
            if n and all(math.hypot(q[0] - b[0], (q[1] - b[1]) * 1.25) > (rad + b[2]) * .92 for b in S): S.append(q); n -= 1
    gaps = {}
    for a in S:
        P = [(0, H0), (W, H0), (W, H1), (0, H1)]
        for b in S:
            n = Vector((b[0] - a[0], b[1] - a[1])); L = n.length
            if a == b or L > 16: continue
            n /= L; g = gaps.setdefault((min(a, b), max(a, b)), r.choice((.05, .06, .1, .16, .25, .36, .5)))
            lim = (L * L + a[2] ** 2 - b[2] ** 2) / 2 / L - g / 2; out = []; f = lambda p: (p[0] - a[0]) * n.x + (p[1] - a[1]) * n.y - lim
            for p, q in zip(P, P[1:] + P[:1]):
                u, v = f(p), f(q)
                if u <= 0: out.append(p)
                if u * v < 0: t = u / (u - v); out.append((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t))
            P = out
        if len(P) < 3: continue
        E = []  # broken edges: neighbours share the same bends, so a crack winds but stays a crack
        for p, q in zip(P, P[1:] + P[:1]):
            L = math.hypot(q[0] - p[0], q[1] - p[1]); n = max(1, round(L / 1.9)) if L > .25 else 0
            E += [(p[0] + (q[0] - p[0]) * i / n, p[1] + (q[1] - p[1]) * i / n) for i in range(n)]
        if len(E) < 3: continue
        E = [(x + .5 * wave(x, z, 2), z + .5 * wave(x, z, 5)) for x, z in E]; N = len(E); c = (sum(e[0] for e in E) / N, sum(e[1] for e in E) / N); R = sum(math.dist(e, c) for e in E) / N
        d = r.choice((.5, .8, 1.3, 2.0, 2.8)) + R * r.uniform(.05, .3); tx, tz = r.uniform(-.34, .34), r.uniform(-.2, .36); V = []
        for cut, up in ((0, -.4), (min(.16 + d * .07, R * .2), .8), (min(.5 + d * .16, R * .42), 1)):
            for x, z in E:
                k = 1 - cut / R * r.uniform(.75, 1.25) if cut else 1; x, z = c[0] + (x - c[0]) * k, c[1] + (z - c[1]) * k
                V.append(on(x, z, up if up < 0 else d * up * r.uniform(.84, 1.08) + ((x - c[0]) * tx - (z - c[1]) * tz) * up))
        V.append(on(*c, d * r.uniform(.92, 1.12)))
        add('crust', V, [(k * N + i, k * N + (i + 1) % N, k * N + N + (i + 1) % N, k * N + N + i) for k in range(2) for i in range(N)] + [(2 * N + i, 2 * N + (i + 1) % N, 3 * N) for i in range(N)])

def tent():
    """a lean-to of patched canvas on old props, open to the front, 18 wide, 11 high: bedding, a crate, a cask, a lamp"""
    for x, h in ((-8.4, 10.6), (0, 11.2), (8.4, 10.2)):
        beam('wood', (x, -5, -2), (x, -5, h), .9)
    beam('wood', (-9.6, -5, 10.5), (9.6, -5, 10.2), .8); beam('wood', (-9.6, 7, 2.2), (9.6, 7, 2.2), .7)
    sheet('canvas', lambda u, v: ((u - .5) * 19.4, -6.4 + v * 14, 10.9 - .3 * u - 8.4 * v ** 1.15 - .8 * math.sin(u * 2 * pi) ** 2 * math.sin(v * pi) - (.0 if v else 1.0 + .5 * math.sin(u * 23))), 10, 6, True, False, off=.22)
    for k in (-1, 1):  # the side cloths
        sheet('canvas', lambda u, v: (k * (9.2 + .35 * math.sin(u * 9)), -1.5 + u * 8.5, (10.2 - 8.2 * ((u * 8.5 + 4.9) / 14) ** 1.15) * (1 - v) - .4 * v), 4, 2, True, False, off=.2 * k)
        beam('canvas', (k * 9.2, -5.4, 10.4), (k * 10.6, -10.4, -.4), .18); beam('wood', (k * 10.6, -10.6, -1), (k * 10.3, -10.2, 1), .45)
    for x, t, m in ((-4.6, 4, 'cloth'), (3.4, -6, 'leather')):
        q = at(x, -1.6, .9, rz=t); [box('wood', (0, b, .1), (4.6, .5, 1.6), q) for b in (-3.4, 3.2)]; hull('straw', [(a * 2.2, b * 3.8, c) for a in (-1, 1) for b in (-1, 1) for c in (-.4, .7)] + [(a * 1.8, b * 3.3, 1.2) for a in (-1, 1) for b in (-1, 1)], q); box(m, (0, -.7, 1.35), (4.1, 5, .35), q, (2, 0, 3)); box('canvas', (0, 2.6, 1.6), (2.8, 1.5, .8), q)
    crate((7.2, -2.8, -.2), (2.8, 2.6, 2.4), rz=12); barrel((-7.6, -2.6, -.2), .8); lantern((0, -5.8, 9.6), 1.2)


def firepit():
    """an ore tub cut down to a fire basket, 9 across: a kettle on a bent rail over it, two seats"""
    lathe('rust', [(2.0, .2), (3.0, 2.8), (2.6, 2.8), (1.8, 1.4), (0, 1.4)], 9, None, False); cyl('iron', (0, 0, 2.35), 3.0, .5, 9, 3.12)
    for i in range(4):
        a = 2 * pi * i / 4 + .5; beam('iron', (math.cos(a) * 2.6, math.sin(a) * 2.6, -1), (math.cos(a) * 2.1, math.sin(a) * 2.1, 1.4), .45)
    for i, h in enumerate((3.6, 2.6, 2.3, 2.9, 2.0)):
        a = i * 2.5; c, s = math.cos(a) * 1.0 * (i > 0), math.sin(a) * 1.0 * (i > 0); hull('fire' if i % 2 else 'lamp', [(c + .75, s, 2), (c - .4, s + .65, 2), (c - .4, s - .65, 2), (c * 1.3 + .4, s * 1.3, 2 + h * .45), (c * 1.3 - .4, s * 1.3 + .2, 2 + h * .45), (c * .9 + .2, s * .9, 2 + h)])
    [beam('dark', (-2, -1 + i * .9, 2.4), (1.9, .9 - i * .8, 2.9), .55) for i in range(3)]
    tube('steel', [(-4.6, .4, -1), (-4.6, .4, 7), (-3.6, .3, 8.4), (0, 0, 8.8)], .26, 5); beam('iron', (0, 0, 8.8), (0, 0, 7.8), .12); lathe('iron', [(0, 5.4), (1.1, 5.6), (1.45, 6.5), (1.2, 7.4), (0, 7.5)], 9)
    for x, y, t in ((-1.4, -6, 6), (6, 1.6, 78)):
        q = at(x, y, 0, rz=t); box('wood', (0, 0, 1.7), (5.4, 1.6, .5), q); [box('stone', (k * 1.8, 0, .6), (1.2, 1.5, 1.7), q) for k in (-1, 1)]


def buffer():
    """the end of the rails (they run in along x, from -x): a crib of sleepers filled with ore, two raked posts and a thick beam with iron pads, 5.4 high"""
    for i in range(4):
        z = .3 + i * .95
        if i % 2: [beam('wood', (x, -3.9 + .3 * i, z), (x, 4.1 - .2 * i, z), 1.05, .95) for x in (1.4, 5.0)]
        else: [beam('wood', (.3, y, z), (6.2, y, z), 1.05, .95) for y in (-2.9, 2.9)]
    heap('ore', (3.2, 0, .2), 2.4, 2.9, 4.2, 21, None, 9, 2)
    for y in (-1.9, 1.9):
        beam('wood', (5.6, y, .2), (.4, y, 5.0), 1.1); slab('rust', (-.95, y, 3.1), (.7, 1.7, 1.7), b=.25)
    beam('wood', (-.1, -4.3, 4.0), (-.1, 4.3, 3.85), 1.2, 1.7); band((-.1, -4.3, 4.0), (-.1, 4.3, 3.85), (.06, .94), 1.2, 1.7, 'rust')


def lamppost():
    """a lamp on a stout post, 11 high: it hangs flat against the post under a small iron hood"""
    rock('stone', (0, 0, 0), (1.9, 1.7, 1.3), 2, 10); beam('wood', (0, 0, -1), (0, 0, 11), 1.15); band((0, 0, -1), (0, 0, 11), (.2, .55, .95), 1.15)
    hull('iron', [(-1.3, .7, 11), (1.3, .7, 11), (-1.3, -2.4, 10.7), (1.3, -2.4, 10.7), (-.5, .5, 11.9), (.5, .5, 11.9), (-.5, -1, 11.7), (.5, -1, 11.7)]); lantern((0, -1.45, 10.9), 1.45); beam('iron', (0, -.4, 7.4), (0, -1.6, 7.4), .4)


def orepile():
    """a store of ore with pale veins of mithril, 14 wide"""
    heap('ore', (0, 0, 0), 7, 5, 4.6, 11, None, 14, 5); heap('ore', (6.4, -2.6, 0), 3.6, 3, 2.2, 12, None, 6, 1); beam('wood', (-5.4, -3.8, .3), (-1.2, -1.2, 4.6), .35); hull('steel', [(-1.6, -1.6, 4.2), (-.6, -1, 4.2), (-1.2, -2.2, 4.4), (.2, -1.8, 5.4), (.6, -.8, 5.2), (-.2, -1.4, 5.0)])


def vein(i):
    """a seam of mithril in the wall of the Chief's Hall, laid on the rock of this cave (lines.json, the cave's own studs): one unbroken slanting lip, crystals in it"""
    r = random.Random(4 + int(i)); P = [Vector((x, -z, y)) for x, y, z in LINES['veins'][str(i)]['pts']]; O = [Vector((x, -z, 0)) for x, z in LINES['veins'][str(i)]['out']]
    for k, (p, o) in enumerate(zip(P, O)):
        t = (P[min(k + 1, len(P) - 1)] - P[max(k - 1, 0)]).normalized(); n = o.cross(t).normalized(); end = 1 - .35 * (abs(2 * k / (len(P) - 1) - 1) ** 3)
        for q in (-1, 1):
            c = p + n * q * 2.1 * end + o * .9; rock('ore', c, tuple(v * end for v in (2.7, 2.7, 2.3)), k * 2 + q + 5, 11)
        rock('ore', p + o * 1.5, (3.1, 3.1, 2.8), k + 40, 11)
        for q in range(4):
            u = r.uniform(-.8, .8); L = r.uniform(2.4, 4.6) * (1.2 - abs(u) * .35) * end; w = L * r.uniform(.13, .19); d = (-o + n * (u * .45) + t * r.uniform(-.45, .45) + Vector((0, 0, r.uniform(0, .35)))).normalized()
            T = Matrix.Translation(p + n * u + t * r.uniform(-1.2, 1.2) - o * .7) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4()
            hull('mith' if q == 0 else 'ice', [(math.cos(a) * w * e, math.sin(a) * w * e, z) for a in [2 * pi * j / 5 for j in range(5)] for z, e in ((-1.8, .8), (L * .7, 1))] + [(w * .2, 0, L)], T)


def pipes():
    """pipes along a wall, 24 long, on brackets, with a valve and a gauge; one leaks no more"""
    for y, z, q, m in ((0, 13.4, 1.05, 'rust'), (.2, 10.2, .7, 'steel')):
        pipe(m, [(-15, 5.5, z), (-12, 1.6 + y, z), (-10.6, y, z), (10.6, y, z), (12, 1.6 + y, z), (15, 5.5, z)], q, 7, None, ((2, .1), (2, .5), (2, .9)))
    for x in (-7, 7):
        beam('wood', (x, 1.6, -2), (x, 1.6, 16), 1.2); beam('iron', (x, 2, 11.8), (x, -1.4, 11.8), .5); beam('iron', (x, -1.3, 9), (x, -1.3, 14.8), .4)
    pipe('rust', [(2, 0, 13.4), (2, -1, 9), (2, -1.2, 5), (2, 0, -1)], .8, 7, None, ((1, .3), (2, .6))); handwheel((2, -2.6, 6.2), 1.5); beam('iron', (2, -2.6, 6.2), (2, -1, 6.2), .4)


def supplies():
    """crates, casks, props and tools left behind, 13 wide"""
    crate((-3.6, .6, -.4), (4.2, 3.8, 3.8), rz=6); crate((1.2, 1.2, -.4), (4, 3.6, 3.4), rz=-9); crate((-1.6, 1, 3.2), (3.4, 3, 2.8), rz=20); barrel((5.2, .2, -.3), 1.05); barrel((5.4, -4, 1.4), .95, rot=(90, 0, 24), m='dark')
    for i in range(3):
        beam('wood', (-6.6 - i * .7, 2.6, -.5), (-5.6 - i * .5, 4.4, 9 - i), .8)
    beam('wood', (-1.4, -1.9, .1), (.2, -1.0, 5.4), .3); hull('steel', [(-.9, -1.2, 5.6), (-1.0, -1.3, 5.2), (2.0, -.9, 4.4), (.2, -.9, 5.7), (.3, -1.3, 5.2)]); tube('leather', [(-4.6 + math.cos(a * .9) * 1.2, -3 + math.sin(a * .9) * 1.2, .2 + a * .05) for a in range(13)], .22, 4)


def rack():
    """the shift's wall: planks with helmets on pegs, picks and shovels hung aslant, a shelf of lamps (one still lit), a bench; 17 wide, 12 high"""
    r = random.Random(6)
    for x in (-7.6, 0, 7.6):
        beam('wood', (x, 1.2, -3), (x, 1.2, 12.2), 1.0)
    for i in range(5):
        a, b = r.uniform(-.4, .4), r.uniform(-.4, .4); box('wood', ((a + b) / 2, .5, 2.6 + i * 2.05), (17 + a - b, .35, 1.9), None, (0, r.uniform(-.8, .8), 0))
    beam('wood', (-8.8, .6, 12.4), (8.8, .6, 12.1), 1.0, .7); box('wood', (0, -2.6, 2.3), (13, 2.2, .5)); [box('wood', (x, -2.6, .7), (.7, 2, 3.2)) for x in (-5, 5)]
    box('wood', (4.4, -.7, 8.4), (7.4, 1.9, .35))
    for i, x in enumerate((-7.2, -4.6, -2.0)):  # helmets
        lathe('steel', [(1.15, 0), (1.0, .1), (.92, .65), (.5, 1.05), (.05, 1.15)], 8, at(x, -.5, 9.7 + (i % 2) * .3, rx=48), False); beam('wood', (x, .4, 9.6), (x, -.8, 9.9), .2)
    for x, z, t, k in ((-5.6, 6.2, 24, 0), (-1.6, 6.0, -28, 1), (4.2, 5.6, 66, 0)):  # tools
        M = at(x, -.1, z, ry=t); beam('wood', (0, 0, -3.1), (0, 0, 2.8), .32, None, M)
        if k: hull('steel', [(-.85, 0, 2.4), (.85, 0, 2.4), (-.8, -.3, 4.0), (.8, -.3, 4.0), (0, -.1, 4.7), (0, .2, 2.6)], M)
        else: tube('steel', [(-1.9, 0, 2.0), (-.9, 0, 2.6), (0, 0, 2.8), (.9, 0, 2.6), (1.9, 0, 2.0)], [.06, .26, .36, .26, .06], 5, False, M)
    for i, x in enumerate((2, 4.2, 6.6)):
        lantern((x, -.8, 11.0), 1.0, None, i == 1)
    lathe('steel', [(.9, 2.5), (1.15, 4.0), (1.0, 4.0), (.75, 2.7), (0, 2.7)], 8, at(-3.8, -2.6, 0), False)


def adit():
    """an old working high in the wall: a timbered dark mouth over a platform on struts, ladders down, a lamp; 15 wide, 33 high, 8 deep into the rock"""
    box('void', (0, 1.4, 25), (8, .6, 9)); beam('wood', (-5, 0, 19.5), (-4.4, 0, 30), 1.6); beam('wood', (5, 0, 19.5), (4.4, 0, 30), 1.6); beam('wood', (-6.4, 0, 30.4), (6.4, 0, 30.6), 1.7)
    for k in (-1, 1):
        r = random.Random(k + 7); z = 17
        for i in range(4):
            h = r.uniform(3.2, 4.4); slab('stone', (k * (7.6 + r.uniform(-.5, .5)), 3, z), (5, 7, h), b=.4, rot=(0, 0, r.uniform(-6, 6))); z += h - .1
        beam('wood', (k * 5.6, 5, 9), (k * 5.6, -4.6, 18.6), 1.1); beam('dark', (k * 5.6, -5.4, 19), (k * 5.6, 6, 19), 1.1); beam('dark', (k * 3.4, 0, 27), (k * 1, 0, 29.8), .8)
        slab('stone', (k * 6, 4.6, 5), (4, 6, 5), b=.5)
    slab('stone', (0, 4, 30.6), (15, 7, 3.4), b=.7); slab('stone', (0, 5, 15), (12, 7, 4), b=.5); deck('wood', -7.4, 7.4, -5.6, 1, 19.8, 5, seed=4)
    railing((-7, -5.2, 20), (1.6, -5.2, 20), 3.1, 2); ladder((4.4, -8, -1), (4.4, -5.4, 22.4), 2.0); rails(-1.9, 1.9, 0, 0, at(0, -2, 20, rz=90), step=2) ; lantern((-3, -1.4, 28.8), 1.3); beam('iron', (-3, -.4, 29.2), (-3, -1.8, 29.2), .3)
    heap('ore', (-4, -3.4, 20.1), 2.2, 1.6, 1.5, 3, None, 4, 1)


def gallery():
    """the old gallery of the Lift Hall (R09), 33 wide, 28 high: a mouth hewn in the rock 15 over the floor (the hole is in the terrain), two timber sets in it with a lamp far in; before it a long landing on four braced bents,
    a wagon run out on its rails, a windlass over a hatch with the bucket on its rope half way up, a ladder"""
    for x in (-14.5, -5, 5.5, 14.5):
        for y0, y1 in ((-10.4, -9.8), (-1.4, -1.6)):
            a, b = (x, y0, -2), (x, y1, 13.2); beam('wood', a, b, 1.35); band(a, b, (.2, .92) if y0 < -5 else (), 1.35)
        beam('wood', (x, -11, 13.7), (x, 3, 13.7), 1.3, 1.1); beam('dark', (x + .8, -9.6, 4), (x + .8, -2.6, 12.6), .7); rock('stone', (x, -10.4, -.2), (1.9, 1.5, 1.2), int(x) + 80, 8)
    for y in (-9.9, -1.6):
        beam('dark', (-16.6, y, 14.6), (16.6, y, 14.6), .9, .9)
    for x, k in ((-14.5, 1), (-5, -1), (-5, 1), (5.5, -1), (14.5, -1)):
        beam('dark', (x, -10, 9.4), (x + k * 3.6, -10, 13.9), .8)
    deck('wood', -16.4, 6.8, -10.9, 2.6, 15.3, 8, seed=31, gone=(6,)); deck('wood', -16, 6, 1, 2.6, 15.3, 1, seed=3); deck('wood', 6.8, 16.4, -3.4, 2.6, 15.3, 4, seed=32); deck('wood', 13.2, 16.4, -10.9, -3.4, 15.3, 2, along=False, seed=33)
    railing((-10.4, -10.6, 15.4), (6.6, -10.6, 15.4), 3.2, 4); railing((-16.2, -10.4, 15.4), (-16.2, 1, 15.4), 3.2, 2); railing((16.2, -10.6, 15.4), (16.2, 1, 15.4), 3.2, 2); ladder((-13.2, -12, -1), (-13.2, -10.9, 18.6), 2.2)
    # the mouth: two sets of timber, the hewn stone packed round the first
    for y, w, h in ((1, 5.6, 26.4), (8, 5.0, 25.6)):
        for k in (-1, 1):
            a, b = (k * (w + .5), y, 14), (k * (w - .1), y, h - .6); beam('wood', a, b, 1.5); band(a, b, (.12, .88) if y < 5 else (), 1.5); beam('dark', (k * (w - .2), y, h - 4), (k * (w - 3), y, h - .4), .8)
        beam('wood', (-w - 1.8, y, h), (w + 1.8, y, h + .2), 1.6, 1.4)
    r = random.Random(9)
    for k in (-1, 1):
        z = 14
        while z < 26:
            h = r.uniform(2.6, 4.2); rock('stone', (k * (9.2 + r.uniform(-.7, .7)), 2.6 + r.uniform(-.6, .6), z + h / 2), (3.2, 3.2, h * .72), int(z * 10) + k + 5, 9); z += h
    for x, z, s in ((-5.4, 29, 3.6), (1.2, 29.6, 4.2), (7.2, 28.6, 3.4)):
        rock('stone', (x, 3, z), (s, 3.4, 2.5), int(x) + 60, 9)
    q = at(0, 0, 15.75, rz=90); rails(-9.4, 12, 0, 0, q, step=2.7); tub(at(0, -4.8, 16.3, rz=90), True, 12, 6, 2); beam('wood', (-2.6, -9.2, 16.6), (2.6, -9.2, 16.6), 1.1, 1.3)
    lantern((-3.6, .2, 25.6), 1.35); beam('iron', (-3.6, .8, 25.7), (-3.6, -.2, 25.7), .3); lantern((1.6, 8, 25), 1.2)
    # the windlass, its rope and its bucket
    for x in (7.4, 12.8):
        beam('wood', (x, -10.6, 15), (x, -6.6, 21.4), .95); beam('wood', (x, -3.4, 15), (x, -7.2, 21.4), .95); beam('dark', (x, -9.2, 17.2), (x, -4.6, 17.2), .6)
        beam('iron', (x + (1.2 if x > 9 else -1.2), -7, 20.6), (x + (1.2 if x > 9 else -1.2), -8.4, 18.4), .35); beam('iron', (x + (1.2 if x > 9 else -1.2), -8.4, 18.4), (x + (2.6 if x > 9 else -2.6), -8.4, 18.4), .4)
    tube('dark', [(6, -7, 20.6), (14.2, -7, 20.6)], .75, 8, False); tube('old', [(8.6, -7, 20.6), (11.8, -7, 20.6)], 1.25, 8, False)
    tube('old', [(10.1, -8.2, 20.4), (10.1, -8.2, 8.4)], .2, 4, False)
    q = at(10.1, -8.2, 4.4, rz=20); lathe('wood', [(0, 0), (1.35, 0), (1.75, 2.7), (1.45, 2.7), (1.3, 1.9), (0, 1.9)], 9, q, False); heap('ore', (0, 0, 2.0), 1.4, 1.4, 1.3, 14, q, 4, 1)
    for z, w in ((.5, 1.5), (2.2, 1.76)):
        cyl('iron', (0, 0, z), w, .35, 9, None, q)
    tube('iron', [(-1.7, 0, 2.4), (-1.1, 0, 3.6), (0, 0, 4.1), (1.1, 0, 3.6), (1.7, 0, 2.4)], .17, 4, False, q)
    barrel((-13, -3.6, 15.6), 1.0); heap('ore', (9.6, -5.4, 0), 4.6, 3.4, 2.6, 22, None, 7, 2)


def loader():
    """the loading stage of the Chief's Hall (R09), 40 wide, 25 high: a steep skip way up to a landing with its winch, a plank bin under a board roof, its chute over a wagon on a siding, an empty one waiting"""
    rails(-19, 18, -9.6, 0, step=2.7); tub(at(7, -9.6, .75), True, 5, 6, 2); tub(at(15.4, -9.6, .75), False)
    # the skip way
    L = 21.4; an = math.degrees(math.atan2(14.4, 15.8)); M = at(-20.4, -2.6, -.6, ry=-an)
    for y in (-2, 2):
        beam('wood', (0, y, -.9), (L, y, -.9), 1.0, 1.5, M)
    rails(.6, L, 0, .1, M, step=2.7); tub(M @ at(11.6, 0, .85), True, 8, 5, 1)
    tube('steel', [M @ Vector((15.2, 0, 3.0)), Vector((-2.0, -2.6, 17.2))], .17, 4, False)
    for x, z in ((-13.4, 4.4), (-8, 9.4)):
        for y in (-5, 0):
            beam('wood', (x, y - (.6 if y < -1 else -.6), -2), (x, y, z), 1.1)
        beam('dark', (x, -5.8, z - .4), (x, .8, z - .4), 1.0); beam('dark', (x + .6, -5.2, 1), (x + .6, -.2, z - 1), .6)
    # the landing and the winch
    for y in (-5.8, 2.4):
        a, b = (-4.2, y, -2), (-4.2, y, 13); beam('wood', a, b, 1.3); band(a, b, (.2, .92), 1.3); beam('dark', (-5.4, y, 13.4), (3, y, 13.4), 1.0)
    beam('dark', (-4.2, -5.6, 7), (.8, -5.9, 13), .8); deck('wood', -5.6, 1.4, -6.6, 3.4, 14.2, 6, seed=41); railing((-5.2, -6.4, 14.4), (.8, -6.4, 14.4), 3, 1)
    for y in (-5, -.2):
        plate('dark', [(-3.6, 14.4), (.2, 14.4), (-.9, 18.2), (-2.6, 18.2)], y - .3, y + .3)
    cyl('old', (-1.7, -2.6, 16.8), 1.3, 4.2, 9, None, None, (90, 0, 0)); handwheel((-1.7, -5.7, 16.8), 1.9)
    # the bin
    lo = [(4.2, -5.6), (9.8, -5.6), (9.8, .6), (4.2, .6)]; hi = [(1.6, -7), (12.4, -7), (12.4, 3.4), (1.6, 3.4)]; n = 4; P = lambda i, t, e=0: Vector((lo[i % 4][0] + (hi[i % 4][0] - lo[i % 4][0]) * t + e * (.45 if i % 4 in (0, 3) else -.45), lo[i % 4][1] + (hi[i % 4][1] - lo[i % 4][1]) * t + e * (.45 if i % 4 < 2 else -.45), 9 + 7.6 * t))
    for j in range(n):
        for i in range(4):
            a, b = j / n + .012, (j + 1) / n - .012; hull(('wood', 'dark')[(i + j) % 2], [P(i, a), P(i + 1, a), P(i, b), P(i + 1, b), P(i, a, 1), P(i + 1, a, 1), P(i, b, 1), P(i + 1, b, 1)])
    for i in range(4):
        beam('iron', P(i, 0), P(i, 1.02), .7)
        beam('iron', P(i, 1.0), P(i + 1, 1.0), .55, .7)
    for x in (4.6, 9.4):
        beam('iron', (x, -5.8, 9), (x + (x - 7) * .25, -7.25, 16.6), .5, .35)
    heap('ore', (7, -1.8, 15.6), 5.2, 4.9, 3.2, 31, None, 7, 3)
    for x in (2, 12):
        for y in (-6.4, 3):
            a, b = (x + (x - 7) * .16, y, -2), (x, y, 22.4 if y < 0 else 20.6); beam('wood', a, b, 1.3); band(a, b, (.14, .44), 1.3); slab('stone', (x + (x - 7) * .16, y, -1.4), (2.8, 2.8, 2.6), b=.35)
        beam('dark', (x, -6.4, 9.2), (x, 3, 9.2), 1.1); beam('dark', (x, -6, 3), (x, 2, 8.6), .7)
    for y in (-6.4, 3):
        beam('dark', (1, y, 8.4), (13, y, 8.4), 1.1, 1.2)
    for k in (-1, 1):
        beam('dark', (7 + k * 5, -6.5, 4.6), (7 + k * 2, -6.5, 8), .8)
    beam('wood', (.6, -6.4, 22.6), (13.4, -6.4, 22.6), 1.0); beam('wood', (.6, 3, 20.8), (13.4, 3, 20.8), 1.0); q = at(7, -1.7, 22.3, rx=11); deck('old', -7.6, 7.6, -7, 6.4, .7, 9, q, .4, False, 44, (6,)); deck('dark', -7.4, 7.4, -7, 6.2, .35, 3, q, .3, True, 45)
    # the chute: a trough of iron, its shutter up, a few lumps on the way down
    a, b = Vector((7, -5, 9.6)), Vector((7, -9.4, 7.5)); add('rust', [p + Vector((x, 0, z)) for p in (a, b) for x, z in ((-1.9, 1.5), (-1.6, 0), (1.6, 0), (1.9, 1.5), (2.2, 1.5), (1.9, -.35), (-1.9, -.35), (-2.2, 1.5))], [(i, (i + 1) % 8, 8 + (i + 1) % 8, 8 + i) for i in range(8)] + [tuple(range(8)), tuple(range(8, 16))])
    for i, t in enumerate((.15, .45, .8)):
        rock('ore', a.lerp(b, t) + Vector(((i - 1) * .7, 0, .7)), (.95, .8, .6), 50 + i, 7)
    plate('iron', [(5.2, 11), (8.8, 11), (8.8, 14.6), (5.2, 14.6)], -6.9, -6.5); beam('iron', (8.6, -7.1, 13.4), (13.6, -7.8, 11.4), .4)
    lantern((2, -7.6, 21.6), 1.5); beam('iron', (2, -6.6, 21.7), (2, -8, 21.7), .35); heap('ore', (3, -1.6, 0), 4.6, 3.6, 3.2, 47, None, 5, 1); beam('old', (14.6, -5.8, 0), (13, -5.4, 7), .32); hull('steel', [(14.2, -6, 0), (15.6, -5.9, 0), (14, -6.4, 1.8), (15.2, -6.3, 1.9), (14.9, -6.2, -1)])


def shaftlight():
    """the great shaft over the headframe: a ragged rim, a patch of day high up, a faint beam down to the floor"""
    lathe('void', [(15, 73), (12, 78), (.1, 79)], 12, None, False, .05, 2); lathe('day', [(11, 74.6), (.1, 75)], 12, None, False, .12, 4)
    lathe('beam', [(10.5, 73.5), (17, .3)], 20, None, True); lathe('beam', [(7, 74), (13.4, .3)], 16, None, True)


def airshaft():
    """an old air shaft in the roof, 27 across, its mouth at 34: a collar of timber, a bent grate, day far up, a faint beam"""
    n = 8
    for q, z, w in ((13.6, 33.4, 2.0), (13.0, 35.4, 1.9), (13.4, 37.3, 1.9), (12.8, 39.2, 1.9), (13.2, 41.1, 1.9)):
        for i in range(n):
            a, b = 2 * pi * (i + .5) / n, 2 * pi * (i + 1.5) / n; e = .03; beam('old' if (i + int(z)) % 3 else 'grey', (math.cos(a - e) * q, math.sin(a - e) * q, z), (math.cos(b + e) * q, math.sin(b + e) * q, z), w)
    for y in (-6, 0, 6):
        w = math.sqrt(13 ** 2 - y * y); beam('grey', (-w, y, 36.4), (w if y else 3, y, 36.4 - (0 if y else 3)), 1.1)
    lathe('void', [(13.2, 42), (11.5, 47.4), (.1, 48)], 12, None, False); lathe('day', [(9.4, 46.4), (.1, 46.8)], 12, None, False, .14, 4)
    lathe('ray', [(7, 46), (9.5, .3)], 18, None, True); lathe('ray', [(4, 46), (5.5, .3)], 14, None, True)


def turntable():
    """the turning plate for wagons in the middle of the hall, 21 across, 0.45 high"""
    n = 24
    for r0, r1, m, z in ((9.2, 10.4, 'iron', .3), (6.2, 6.8, 'rust', .33)):
        V = [(math.cos(2 * pi * j / n) * r, math.sin(2 * pi * j / n) * r, h) for r, h in ((r0, -.5), (r0, z), (r1, z), (r1, -.5)) for j in range(n)]
        add(m, V, [(i * n + j, i * n + (j + 1) % n, i * n + n + (j + 1) % n, i * n + n + j) for i in range(3) for j in range(n)], False)
    for i in range(9):
        y = -8 + i * 2; w = math.sqrt(max(0, 9.1 ** 2 - (abs(y) + .9) ** 2)); box('dark' if i % 2 else 'wood', (0, y, .0), (w * 2, 1.9, .55))
    for k in (-1, 1):
        box('steel', (0, k * 1.9, .3), (18.2, .4, .32)); 
    cyl('iron', (0, 0, -.2), 1.3, .62, 8)
    for i in range(12):
        a = 2 * pi * i / 12 + .1; rivets('steel', [(math.cos(a) * 9.8, math.sin(a) * 9.8, .3)], .2, None, (0, 0, 1))


def track(i):
    """rails along way i of the cave, in the cave's own studs (game x, y, z = model x, z, -y); at most 0.5 over the floor"""
    P = [Vector((x, -z, y)) for x, y, z in LINES[str(i)]['pts']]; gone = LINES[str(i)].get('gone', [])
    d = [0]
    for a, b in zip(P, P[1:]):
        d.append(d[-1] + (b - a).length)
    def pos(s):
        k = max(j for j in range(len(d)) if d[j] <= s + 1e-6); k = min(k, len(P) - 2); t = (s - d[k]) / (d[k + 1] - d[k]); return P[k].lerp(P[k + 1], t)
    L = d[-1]; r = random.Random(i); s = 1.2
    N = lambda s: (lambda t: Vector((-t.y, t.x, 0)).normalized())(pos(min(s + 1, L)) - pos(max(s - 1, 0)))
    while s < L:
        if not any(a < s < b for a, b in gone) and r.random() > .06:
            p = pos(s); q = N(s) * (3.1 + r.uniform(-.4, .4)); beam('wood' if r.random() < .6 else 'dark', p - q + Vector((0, 0, .05)), p + q + Vector((0, 0, .05)), 1.2, .5)
        s += 3.6
    for k in (-1, 1):
        cuts = [0.0] + [v for g in gone for v in g] + [L]
        for a, b in zip(cuts[::2], cuts[1::2]):
            m = max(1, int((b - a) / 7)); pts = [pos(a + (b - a) * j / m) + N(a + (b - a) * j / m) * k * 1.9 + Vector((0, 0, .25)) for j in range(m + 1)]
            for p, q in zip(pts, pts[1:]):
                e = (q - p).normalized() * .06; beam('steel', p - e, q + e, .4, .3)


LINES = json.load(open(os.path.join(HERE, 'lines.json'))) if os.path.exists(os.path.join(HERE, 'lines.json')) else {}
MODELS = {f.__name__: f for f in (headframe, winder, trestle, trestle_02, trestle_03, wagon, wagon_02, gateway, props, tipple, pump, office, stamps, pens, bulkhead, tent, firepit,
                                  lamppost, buffer, orepile, pipes, supplies, adit, rack, crib, crib_02, shaftlight, airshaft, turntable, gallery, loader)}
MODELS.update({f'track_{i}': (lambda i=i: track(i)) for i in LINES if i != 'veins'}); MODELS.update({f'vein_{i}': (lambda i=i: vein(i)) for i in LINES.get('veins', {})})


def lin(h):
    v = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return [c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4 for c in v]


def export(name):
    pre = 'cave_mine_' + (name if name[-1].isdigit() else name + '_01')
    bpy.ops.wm.read_factory_settings(use_empty=True); G.clear(); NOW[0] = name; MODELS[name](); total = big = 0
    lo, hi = Vector((1e9,) * 3), Vector((-1e9,) * 3)
    for m, (V, F) in G.items():
        d = C[m]; me = bpy.data.meshes.new(pre); me.from_pydata(V, [], [f for f, _ in F])
        me.polygons.foreach_set('use_smooth', [s for _, s in F]); me.update()
        if m not in ('beam', 'ray', 'canvas'):  # closed parts: normals outside
            b = bmesh.new(); b.from_mesh(me); bmesh.ops.recalc_face_normals(b, faces=b.faces); b.to_mesh(me); b.free()
        mt = bpy.data.materials.new(m); mt.use_nodes = True; p = mt.node_tree.nodes['Principled BSDF']; col = (*lin(d[0]), 1)
        p.inputs['Base Color'].default_value = col; p.inputs['Roughness'].default_value = .5 if d[1] == 'Metal' else .9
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
