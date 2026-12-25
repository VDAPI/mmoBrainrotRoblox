"""Mosshollow Cave (meadows_cave), team models v02: python3 build.py [name,name]
1 unit = 1 stud, Z up, front = -Y (to the room), origin = floor (hanging models: the ceiling). One mesh per colour:
<glb>_<part>__<Roblox material>."""
import math, os, random, sys
import bpy, bmesh
from mathutils import Vector, Matrix, noise
HERE = os.path.dirname(os.path.abspath(__file__))
pi = math.pi
# colour: hex, Roblox material, glow (Neon), alpha
C = {
    'rock': ('#46534F', 'Rock'), 'rock_d': ('#303B3A', 'Slate'), 'rock_l': ('#64736B', 'Rock'),
    'moss': ('#3F6B3A', 'Grass'), 'moss_l': ('#5E8F43', 'LeafyGrass'), 'moss_d': ('#294B30', 'LeafyGrass'),
    'fern': ('#4B8A4A', 'Fabric'), 'vine': ('#74803F', 'Fabric'),
    'cap': ('#174A4B', 'Sand'), 'cap2': ('#3A8069', 'Sand'), 'stem': ('#8C9C80', 'Fabric'),
    'gill': ('#1F7562', 'Neon', 1.5), 'spot': ('#63BA9C', 'Neon', 1.5), 'worm': ('#6FE0D0', 'Neon', 2.0),
    'water': ('#2B4D4B', 'Ice', 0, 0.94), 'mid': ('#3C6B66', 'Ice'), 'run': ('#588E86', 'Ice'), 'fall': ('#5E948C', 'Ice'), 'foam': ('#92C0B8', 'Ice'),
    'sheen': ('#5F9A92', 'Neon', .35), 'mist': ('#A9D2CA', 'SmoothPlastic', 0, 0.16), 'frost': ('#8CCBFF', 'Neon', 1.5),
    'bark': ('#654E36', 'Wood'), 'bark_d': ('#4C3B29', 'Wood'), 'root': ('#87693F', 'Wood'), 'wood_l': ('#A8845A', 'Wood'),
    'straw': ('#8E7646', 'Fabric'), 'hole': ('#0C1110', 'SmoothPlastic'), 'comb': ('#8F6326', 'Sand'),
    'honey': ('#B8741E', 'Neon', 1.1), 'bone': ('#CFC6A8', 'SmoothPlastic'), 'fur': ('#4A3526', 'Fabric'),
    'plank': ('#5B442E', 'WoodPlanks'), 'stake': ('#6E5539', 'Wood'), 'rope': ('#A08C62', 'Fabric'),
    'hide': ('#8A6E4A', 'Fabric'), 'hide_d': ('#5F4A33', 'Fabric'), 'hide_g': ('#5B6A3A', 'Fabric'),
    'red': ('#80602E', 'Fabric'), 'red_d': ('#4C321E', 'Fabric'), 'iron': ('#2B2D30', 'Metal'),
    'drum': ('#8C7856', 'Fabric'), 'fire': ('#F0621C', 'Neon', 1.5), 'fire_l': ('#FFB347', 'Neon', 1.6),
    'lamp': ('#FFAE50', 'Neon', 2.0), 'gfire': ('#1FB457', 'Neon', 1.5), 'gfire_l': ('#4FDC78', 'Neon', 1.5),
    'rune': ('#46C878', 'Neon', 1.5),
    'silk': ('#C4D2CA', 'Fabric'), 'veil': ('#A9C4BC', 'SmoothPlastic', 0, 0.28), 'cocoon': ('#B4BFB4', 'Fabric'),
    'turf_d': ('#2C4628', 'LeafyGrass'), 'turf': ('#30502B', 'Grass'), 'turf_l': ('#3A5D30', 'LeafyGrass'),
    'cap_o': ('#6E4427', 'Sand'), 'hem_o': ('#99713F', 'Sand'), 'trunk': ('#857A5E', 'Wood'),
    'cocoon_d': ('#8A968C', 'Fabric'), 'egg': ('#7C9E66', 'Neon', 1.5), 'back': ('#1F7F66', 'Neon', 1.5),
    }
G = {}
# close colours share one mesh (at most 7 to a model): model -> {colour: the colour it is drawn with}; None = left out
_shroom = {'moss_d': 'moss', 'moss_l': 'moss', 'fern': 'moss', 'rock_d': 'rock', 'spot': 'stem'}
MERGE = {
    'waterfall': {'moss_d': 'moss', 'moss_l': 'moss', 'fern': 'moss', 'rock_l': 'rock'},
    'shrooms': _shroom, 'shrooms2': _shroom, 'shroomlets': _shroom, 'elder': _shroom, 'verge': {'moss_d': 'moss', 'moss_l': 'moss', 'fern': 'moss', 'rock_d': 'rock', 'rock_l': 'rock', 'cap': 'stem', 'cap2': 'stem', 'spot': 'stem'},
    'curtain': {'moss': 'moss_l', 'moss_d': 'vine', 'fern': 'moss_l', 'silk': 'vine'},
    'stars': {'spot': 'worm'}, 'carpet': {},
    'wall': {'moss_d': 'moss', 'fern': 'moss_l'},
    'home': {'gill': 'hem_o', 'moss_d': 'moss', 'moss_l': 'moss', 'fern': 'moss', 'rock': 'trunk', 'spot': 'hem_o', 'iron': 'bark_d', 'plank': 'stake', 'rope': 'hide', 'drum': 'hide'},
    'bearden': {'root': 'bark', 'rock_d': 'rock', 'rock_l': 'rock', 'moss_l': 'moss', 'fern': 'moss', 'comb': 'straw', 'fur': 'bark_d', 'bone': 'straw', 'wood_l': 'straw'},
    'camp': {'bark': 'stake', 'bark_d': 'stake', 'plank': 'stake', 'fur': 'stake', 'hide_d': 'stake', 'bone': 'hide', 'drum': 'hide', 'rope': 'hide',
             'hole': 'iron', 'rock': 'iron', 'rock_l': 'iron', 'lamp': 'fire_l'},
    'avenue': {'plank': 'stake', 'bone': 'drum', 'hole': 'iron', 'hide': 'drum', 'hide_d': 'red_d', 'rope': 'drum'},
    'web': {'cocoon': 'cocoon_d', 'bone': 'cocoon_d', 'rock_d': 'rock', 'moss_d': 'rock'},
    'cocoons': {'cocoon': 'cocoon_d'},
    'shrine': {'rock_l': 'rock', 'rock_d': 'rock', 'moss_d': 'moss', 'fern': 'moss', 'plank': 'bark', 'hole': 'bark_d', 'red': 'bark_d', 'rope': 'bark_d', 'rune': 'gfire'},
    'scouts': {'bark': 'stake', 'bark_d': 'stake', 'rock_l': 'rock', 'rope': 'hide', 'drum': 'hide', 'lamp': 'fire_l', 'hide_d': 'stake', 'bone': 'hide', 'hole': 'rock', 'iron': 'rock'},
    'mouth': {'moss_d': 'moss', 'fern': 'moss', 'gill': 'hem_o', 'mid': 'run'},
    'watch': {'bark': 'bark_d', 'rock': 'bark_d', 'rock_l': 'bark_d', 'iron': 'bark_d', 'drum': 'hide', 'hide_g': 'red', 'lamp': 'fire_l', 'rope': 'hide'},
    'lair': {'rock_d': 'rock', 'hole': 'hole', 'cocoon': 'cocoon_d'},
    'lantern': {'rope': 'hide', 'hide_d': 'hide', 'drum': 'hide', 'bark': 'stake'},
    'bowls': {'rock_l': 'rock', 'fire': 'fire_l'}, 'amulet': {'rope': 'cocoon_d', 'rock_l': 'rock'},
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
    # an end thinner than .13 is one point, not a ring with a lid (R09: nobody sees the difference)
    tip = [rad[0] <= .13 and k > 2, rad[-1] <= .13 and k > 1]
    for i in range(k - 1):
        for j in range(n):
            a, b = i * n + j, i * n + (j + 1) % n
            fs.append((0, b + n, a + n) if i == 0 and tip[0] else (a, b, (k - 1) * n) if i == k - 2 and tip[1] else (a, b, b + n, a + n))
    if tip[0]:
        vs[0] = P[0]
    if tip[1]:
        vs[(k - 1) * n] = P[-1]
    if caps:
        fs += [f for f, t in ((tuple(reversed(range(n))), tip[0]), (tuple(range((k - 1) * n, k * n)), tip[1])) if not t]
    add(m, vs, fs, smooth, M)


def lathe(m, prof, n=12, M=None, smooth=True, wob=0, seed=0):
    """profile [(r, z)] round Z"""
    r = random.Random(seed); ph = r.uniform(0, 6); vs, fs = [], []
    for (rr, z) in prof:
        for j in range(n):
            a = 2 * pi * j / n; k = 1 + wob * (math.sin(3 * a + ph) + .6 * math.sin(5 * a + ph * 2))
            vs.append((math.cos(a) * rr * k, math.sin(a) * rr * k, z))
    big = max(p[0] for p in prof); k = len(prof); tip = [k > 2 and prof[e][0] <= .07 * big for e in (0, -1)]  # a pole is one point (R09)
    for i in range(k - 1):
        for j in range(n):
            a, b = i * n + j, i * n + (j + 1) % n
            fs.append((0, b + n, a + n) if i == 0 and tip[0] else (a, b, (k - 1) * n) if i == k - 2 and tip[1] else (a, b, b + n, a + n))
    for e, t in ((0, tip[0]), (k - 1, tip[1])):
        if t:
            vs[e * n] = (0, 0, prof[e][1])
    add(m, vs, fs, smooth, M)


def ball(m, c, s, n=8, k=5, M=None, smooth=True, rz=0, rx=0):
    q = at(*c, rz=rz, rx=rx, s=s if isinstance(s, tuple) else (s, s, s))
    lathe(m, [(math.cos(a), math.sin(a)) for a in [-pi / 2 * .98 + pi * .98 * i / k for i in range(k + 1)]], n, M @ q if M else q, smooth)


def cyl(m, c, r, h, n=10, r2=None, M=None, rot=(0, 0, 0), smooth=False):
    q = at(*c, rz=rot[2], rx=rot[0], ry=rot[1]); q = M @ q if M else q
    r2 = r if r2 is None else r2
    vs = [(math.cos(2 * pi * j / n) * rr, math.sin(2 * pi * j / n) * rr, z) for rr, z in ((r, 0), (r2, h)) for j in range(n)]
    add(m, vs, [(j, (j + 1) % n, n + (j + 1) % n, n + j) for j in range(n)] + [tuple(reversed(range(n))), tuple(range(n, 2 * n))], smooth, q)


def sheet(m, P, nu, nv, both=True, smooth=True, M=None, off=0.06, flip=False):
    vs = [Vector(P(i / nu, j / nv)) for j in range(nv + 1) for i in range(nu + 1)]
    fs = [(j * (nu + 1) + i, j * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i) for j in range(nv) for i in range(nu)]
    if flip:  # one side only: the game draws no backs
        fs = [tuple(reversed(f)) for f in fs]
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


def fern(c, s, seed, n=7, m='fern', M=None, up_=False):
    """fronds with a toothed edge that rise, bend over and end in a point"""
    q = random.Random(seed)
    for k in range(n):
        a = 2 * pi * k / n + q.uniform(-.3, .3); L = s * q.uniform(.75, 1.25); w = s * q.uniform(.15, .2); up = q.uniform(.5, .8)
        d = Vector((math.cos(a), math.sin(a), 0)); e = Vector((-d.y, d.x, 0)); b = Vector(c)
        P = lambda t: b + d * L * t + Vector((0, 0, L * up * math.sin(t * 2.3)))
        vs, fs = [P(0)], []
        for i, (t, k0) in enumerate(((.22, .55), (.42, 1), (.62, .85), (.8, .5))):  # a rib point, two leaflets drawn forward
            vs += [P(t), P(t + .15) + e * w * k0 - Vector((0, 0, w * .35)), P(t + .15) - e * w * k0 - Vector((0, 0, w * .35))]
            r, l, h = 3 * i + 1, 3 * i + 2, 3 * i + 3; o = r - 3 if i else 0
            fs += [(o, l, r), (o, r, h)]
        vs.append(P(1.05)); fs.append((10, 11, 13)); fs.append((10, 13, 12))
        back = [tuple(reversed(f)) for f in fs]; fs = back if up_ else fs + back  # up_: seen from above (the exporter keeps one of two faces on the same points)
        add(m, vs, fs, False, M)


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


def stalk(P, r, foot, n, seed, M=None, top=1.0):
    """a fluted stem with a swollen foot; moss climbs its grooves to uneven heights"""
    q = random.Random(seed); ts = (-.06, 0, .07, .16, .3, .48, .7, 1); vs, pale, moss = [], [], []
    hs = [q.choice((1, 2, 2, 3, 4, 5)) for _ in range(n)]
    for i, t in enumerate(ts):
        c = P(max(t, 0)) + Vector((0, 0, min(t, 0) * 30)); g = max(0, t) * (len(foot) - 1); a0 = min(int(g), len(foot) - 2); k = foot[a0] + (foot[a0 + 1] - foot[a0]) * (g - a0)
        for j in range(n):
            a = 2 * pi * j / n; u = r * k * (1 + (.2 * (1 - t) if j % 2 else -.05) + q.uniform(-.05, .05)); vs.append((c.x + math.cos(a) * u, c.y + math.sin(a) * u, c.z))
    for i in range(len(ts) - 1):
        for j in range(n):
            a, b = i * n + j, i * n + (j + 1) % n; u, v = hs[j], hs[(j + 1) % n]
            if i == hs[j]:  # the moss ends in a point
                (moss if u >= v else pale).append((a, b, a + n)); pale.append((b, b + n, a + n))
            else:
                (moss if i < u else pale).append((a, b, b + n, a + n))
    add('stem', vs, pale, False, M); add('moss', vs, moss, False, M)


def shroom(c, H, R, lean=(0, 0), seed=0, seg=20, cap='cap', M=None, kind='flat', wob=None):
    """a giant mushroom of one of three kinds: a flat parasol with a skirt, a tall bell with a frilled hem, a funnel. Dark crown, lighter ragged
    hem, pale warts; under it a glowing band cut by dark gills"""
    q = random.Random(seed); b = Vector(c); r = R * {'flat': .13, 'bell': .2, 'funnel': .17}[kind] + .2; low = .72 * R if kind == 'funnel' else 0
    rim = 'cap2' if cap == 'cap' else 'cap'
    top = b + Vector((lean[0], lean[1], H - low))
    mid = b + Vector((lean[0] * .15 + q.uniform(-.06, .06) * H, lean[1] * .15, H * .5))
    P = lambda t: b * (1 - t) ** 2 + mid * 2 * t * (1 - t) + top * t * t
    foot = {'flat': (2.4, 1.6, 1.15, .95, .85, 1.05), 'bell': (2.1, 1.7, 1.4, 1.2, .95, .8), 'funnel': (1.7, 1.25, .95, .8, .85, 1.25)}[kind]
    stalk(P, r, foot, max(6, seg // 2 // 2 * 2), seed, M)
    tilt = at(*top, rx=-lean[1] * 1.2, ry=lean[0] * 1.2); tilt = M @ tilt if M else tilt; ph = random.Random(seed).uniform(0, 6)
    if kind == 'funnel':
        tilt = tilt @ at(0, 0, low); wob = .05
        prof = [(1.03, .24), (.97, .16), (.62, -.2), (.3, -.55), (r * 1.1 / R, -.8)][::-1]; over = [(1.03, .24), (.9, .17), (.42, -.1), (.02, -.25)]
        under = [(1.0, .13), (.62, -.24), (.3, -.6)]
    elif kind == 'flat':
        wob = wob or .04; over = prof = [(.97, -.09), (1, 0), (.9, .13), (.66, .22), (.3, .25), (.02, .2)]; under = [(.97, -.09), (.6, -.04), (r * .9 / R, -.14)]
    else:
        wob = wob or .07; over = prof = [(1.12, -.72), (1.0, -.55), (.84, -.1), (.66, .34), (.36, .7), (.02, .92)]; under = [(1.1, -.72), (.74, -.42), (r * .9 / R, -.2)]
    W = lambda a: 1 + wob * (math.sin(3 * a + ph) + .6 * math.sin(5 * a + ph * 2))

    def skin(prof, depth):
        """the cap's skin in two tones: the hem's colour reaches up `depth` rings, by a ring more or less"""
        vs = [(math.cos(2 * pi * j / seg) * rr * R * W(2 * pi * j / seg), math.sin(2 * pi * j / seg) * rr * R * W(2 * pi * j / seg), z * R - (.05 * R * q.random() if i == 0 else 0)) for i, (rr, z) in enumerate(prof) for j in range(seg)]
        tone = {cap: [], rim: []}
        for j in range(seg):
            h = depth + q.choice((-1, 0, 0, 1))
            for i in range(len(prof) - 1):
                x, y = i * seg + j, i * seg + (j + 1) % seg; f = (x, y, y + seg, x + seg)
                if i == h and i:
                    tone[rim].append((x, y, x + seg)); tone[cap].append((y, y + seg, x + seg))
                else:
                    tone[rim if i < h else cap].append(f)
        for m, fs in tone.items():
            add(m, vs, fs, True, tilt)
    if kind == 'funnel':
        skin(prof, 2); skin(over, 1)
    else:
        skin(prof, 2)
        n = seg; vs = [(math.cos(2 * pi * j / n) * rr * R * (W(2 * pi * j / n) if i < 2 else 1) * .985, math.sin(2 * pi * j / n) * rr * R * (W(2 * pi * j / n) if i < 2 else 1) * .985, z * R) for i, (rr, z) in enumerate(under) for j in range(n)]
        for i, m in ((0, 'gill'), (1, rim)):  # the outer band glows, towards the stem it is dark
            add(m, vs, [(i * n + (j + 1) % n, i * n + j, (i + 1) * n + j, (i + 1) * n + (j + 1) % n) for j in range(n)], False, tilt)
    n = seg * (2 if R > 6 else 1)
    for j in range(n):  # the gills: thin dark leaves across the glow
        a = 2 * pi * (j + .5) / n; d = Vector((math.cos(a), math.sin(a), 0)); short = 1 if j % 2 else 2
        up = [d * rr * R * (W(a) if i < 2 else 1) * (.975 if i == 0 else 1) + Vector((0, 0, z * R)) for i, (rr, z) in enumerate(under[:short + 1])]
        e = d.cross(Vector((0, 0, 1))) * .012 * R; drop = [Vector((0, 0, -.015 * R)), Vector((0, 0, -.085 * R)), Vector((0, 0, -.03 * R))]
        if kind == 'funnel':
            drop = [d * .02 * R, d * .07 * R + Vector((0, 0, -.05 * R)), d * .03 * R]
        for i in range(short):
            f = [up[i] + e, up[i + 1] + e, up[i + 1] + drop[i + 1], up[i] + drop[i]]; add(cap, f, [(0, 1, 2, 3), (3, 2, 1, 0)], False, tilt)
    if kind == 'flat':  # the torn skirt
        k = at(*P(.72)); k = M @ k if M else k; n = max(6, seg // 2)
        vs = [(math.cos(2 * pi * j / n) * rr * r, math.sin(2 * pi * j / n) * rr * r, z * r - (q.uniform(0, .9) * r if i == 2 else 0)) for i, (rr, z) in enumerate(((.9, .3), (1.7, -.3), (2.1, -1.1))) for j in range(n)]
        fs = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(2) for j in range(n)]
        add('stem', vs, fs + [tuple(reversed(f)) for f in fs], False, k)
    if kind == 'funnel':
        return
    up = prof[1:][::-1]
    for i in range(int(7 + R * .9)):  # warts of three sizes, denser towards the crown
        t, d = 2.4 * i + q.uniform(-.4, .4), .12 + .78 * ((i + .5) / int(7 + R * .9)) ** .7; w = R * q.choice((.035, .05, .05, .085))
        (d0, z0), (d1, z1) = next(((x, y) for x, y in zip(up, up[1:]) if y[0] >= d), (up[-2], up[-1])); z = z0 + (z1 - z0) * (d - d0) / (d1 - d0); sl = -(z1 - z0) / (d1 - d0)
        nrm = Vector((math.cos(t) * sl, math.sin(t) * sl, 1)).normalized()
        S = Matrix.Translation((math.cos(t) * d * R * W(t), math.sin(t) * d * R * W(t), z * R)) @ Vector((0, 0, 1)).rotation_difference(nrm).to_matrix().to_4x4()
        lathe('spot', [(w * 1.15, -.03 * R), (w * .8, w * .4), (.01, w * .6)], 5, tilt @ S, False, .12, i)


def elder():
    """the Elder of the spider hall: one mushroom 40 high on a stem like an old trunk, shelves of fungus round it, two young ones, a bed of
    rocks, moss and ferns (56 wide)"""
    q = random.Random(41)
    shroom((0, 2, 0), 38, 19, (-3.5, -5), 3, 30, 'cap', kind='flat', wob=.06)
    P = lambda t: Vector((-3.5 * t * t, 2 - 5 * t * t, 38 * t))
    for k in range(9):  # roots that run out over the floor
        a = 2 * pi * k / 9 + q.uniform(-.2, .2); L = q.uniform(8, 13); u, v = math.cos(a), math.sin(a) * .8; w = q.uniform(-2, 2)
        tube('stem' if k % 3 else 'moss', [(u * 3, 2 + v * 3, 6.5), (u * 5.4, 2 + v * 5.4, 2.6), (u * L * .7 - v * w, 2 + v * L * .7 + u * w, .7), (u * L, 2 + v * L, -.6)], [1.5, 1.35, .8, .2], 6, smooth=False)
    for k in range(11):  # shelves up the stem: dark above, glowing below
        t = .13 + k * .058; a = -pi / 2 + (k * 2.1 % 3.6) - 1.8; R = q.uniform(1.9, 3.6) * (1.2 - t * .6); p = P(t); rr = 2.6 + 1.6 * (1 - t) ** 3; n = 8
        M = at(p.x + math.cos(a) * rr * .8, p.y + math.sin(a) * rr * .8, p.z, rz=math.degrees(a) + 90)
        e = [(math.cos(pi + pi * i / n) * R * (1 + .08 * (i % 2)), math.sin(pi + pi * i / n) * R * .95) for i in range(n + 1)]
        add('cap2', [(x, y, .1) for x, y in e] + [(x * .6, y * .6, .34 * R) for x, y in e], [(i, i + 1, n + 2 + i, n + 1 + i) for i in range(n)], True, M)
        add('cap', [(x * .6, y * .6, .34 * R) for x, y in e] + [(0, 0, .5 * R)], [(i, i + 1, n + 1) for i in range(n)], True, M)
        add('gill', [(x, y, .08) for x, y in e] + [(0, 0, -.18 * R)], [(i + 1, i, n + 1) for i in range(n)], False, M)
    for k in range(20):  # strands of moss from the hem
        a = 2 * pi * k / 20 + q.uniform(-.1, .1); d = 17.6; M = at(-3.5, -3, 38, rx=6, ry=-4.2)
        p = M @ Vector((math.cos(a) * d, math.sin(a) * d, -1.2)); beard('moss', p.x, p.y, p.z, q.uniform(2.5, 8), q.uniform(.3, .6), a, 3)
    shroom((-17, 0, 0), 19, 8.4, (-2.5, -2), 6, 18, 'cap2', kind='bell'); shroom((15.5, -2.5, 0), 13, 6.6, (2.5, -2), 7, 16, 'cap', kind='funnel')
    shroom((9, -7, 0), 6.5, 3.4, (.6, -1.4), 8, 10, 'cap', kind='flat'); shroom((-9.5, -7.5, 0), 5, 2, (-.6, -1), 9, 10, 'cap2', kind='bell'); shroom((21.5, -5, 0), 5.5, 2.2, (1, -1), 10, 9, 'cap', kind='bell')
    for k, (x, y, s) in enumerate(((-24, 2, 5), (-11, 7, 5.5), (10, 8, 6), (23, 3, 5), (-20, -6, 2.4), (4.5, -9.5, 1.9), (19, -8, 2.2), (-5, -9, 1.5))):
        rock('rock', (x, y, .3), (s * 1.1, s * .9, s * .8), 700 + k, 13, 'moss' if k % 3 else None)
    for k in range(9):
        fern((-22 + k * 5.6, -8.5 + (k * 7 % 5) * .8, 0), q.uniform(2.6, 4.2), 710 + k, 6, up_=True)


def old_cap(M, R, seg, seed, lift=.09):
    """the cap of an old mushroom: a heavy dome with a sagging, notched hem in a lighter tone; under it leaves between dark grooves"""
    q = random.Random(seed); ph = q.uniform(0, 6); W = lambda a: 1 + .05 * math.sin(3 * a + ph) + .035 * math.sin(5 * a + ph * 2)
    sag = [q.uniform(-.07, .05) + (lift if math.sin(2 * pi * j / seg) < -.4 else 0) for j in range(seg)]
    prof = [(.95, -.27), (1.02, -.2), (1.0, -.08), (.86, .13), (.62, .32), (.34, .43), (.12, .47)]
    vs = [(math.cos(2 * pi * j / seg) * r * R * W(2 * pi * j / seg), math.sin(2 * pi * j / seg) * r * R * W(2 * pi * j / seg), (z + sag[j] * max(0, 1 - i * .4) + q.uniform(-.012, .012)) * R)
          for i, (r, z) in enumerate(prof) for j in range(seg)] + [(0, 0, .48 * R)]
    tone = {'cap_o': [], 'hem_o': [], 'moss': []}
    for j in range(seg):
        k = (j + 1) % seg; h = q.choice((1, 2, 2, 3))
        for i in range(len(prof) - 1):
            f = (i * seg + j, i * seg + k, (i + 1) * seg + k, (i + 1) * seg + j)
            if i == h:  # the light hem climbs in points
                tone['hem_o'].append(f[:2] + f[3:]); tone['cap_o'].append(f[1:])
            else:
                tone['hem_o' if i < h else 'moss' if i > 2 and noise.noise((vs[f[0]][0] * 2.6 / R, vs[f[0]][1] * 2.6 / R, seed)) > .08 else 'cap_o'].append(f)
        tone['cap_o'].append(((len(prof) - 1) * seg + j, (len(prof) - 1) * seg + k, len(vs) - 1))
    for m, fs in tone.items():
        add(m, vs, fs, True, M)
    n = seg * 2; ring = []
    for i, (r, z) in enumerate(((.95, -.27), (.62, -.1), (.2, -.02))):  # the gills: folds, light on their edges, dark between
        for j in range(n):
            a = 2 * pi * j / n; s_ = (sag[j // 2] + sag[(j + 1) // 2 % seg]) / 2; ring.append((math.cos(a) * r * R * (W(a) if i == 0 else 1), math.sin(a) * r * R * (W(a) if i == 0 else 1), (z + (s_ if i == 0 else 0) - (.05 if j % 2 and i == 1 else 0)) * R))
    for j in range(n):  # the gills start on the hem's own edge, no gap between them
        ring[j] = tuple((Vector(vs[j // 2]) + Vector(vs[(j + 1) // 2 % seg])) / 2)
    for g, m in ((0, 'hem_o'), (1, 'cap_o')):
        add(m, ring, [(i * n + (j + 1) % n, i * n + j, (i + 1) * n + j, (i + 1) * n + (j + 1) % n) for i in range(2) for j in range(n) if j % 2 == g], False, M)
    for i in range(6 if R > 12 else 3):  # broad warts, more of them towards the crown
        t = 2.4 * i + ph; d = .15 + .62 * ((i + .5) / 6) ** .8; z = .455 - .42 * d ** 2.2; w = R * q.choice((.05, .07, .1))
        lathe('hem_o', [(w * 1.25, -.08 * R), (w * .85, w * .35), (.01, w * .5)], 5, M @ at(math.cos(t) * d * R, math.sin(t) * d * R, z * R, rz=math.degrees(t) + 90, rx=-50 * d ** 1.3), False, .12, i)


def lamp_on(p, s=1):
    """a lantern for the distance: warm glass between a hood and a foot"""
    q = at(*p, s=s); cyl('lamp', (0, 0, -1.7), .5, 1.2, 5, .42, q); cyl('bark_d', (0, 0, -.6), .72, .6, 5, .08, q); cyl('bark_d', (0, 0, -1.9), .5, .24, 5, .6, q)


def home():
    """the Old Cap: goblins live in one ancient mushroom 42 high, with a round door, a gallery and its ladder, a chimney through the cap; the
    young family has the small one at its side (56 wide)"""
    q = random.Random(83)

    def radius(a, z):
        """the trunk's skin: a broad foot, a waist, flutes that fade upwards"""
        t = max(0, z) / 32; r = 7 + 6.2 * max(0, 1 - z / 13) ** 2.2 + 1.8 * max(0, t - .7)
        return r * (1 + (.07 - .04 * t) * math.sin(7 * a + 1.5 * t) + .05 * math.sin(3 * a + 2))
    lean = lambda z: Vector((1.6 * math.sin(z * .1), .04 * z, z))

    def skin(a, z, out=0):
        r = radius(a, z) + out; c = lean(z); return Vector((c.x + math.cos(a) * r, c.y + math.sin(a) * r, z))

    def on(deg, z, out=0):
        """a frame on the trunk: -Y looks out of it"""
        return at(*skin(math.radians(deg), z, out), rz=deg + 90)
    n = 19; zs = (-2, 0, 2.5, 6, 10, 15, 21, 27, 33); vs = [skin(2 * pi * j / n, z) for z in zs for j in range(n)]; part = {'trunk': [], 'moss': []}
    top = [q.choice((1, 2, 2, 3, 4)) for _ in range(n)]
    for i in range(len(zs) - 1):
        for j in range(n):
            k = (j + 1) % n; f = (i * n + j, i * n + k, (i + 1) * n + k, (i + 1) * n + j)
            if i == top[j]:
                part['moss'].append(f[:2] + f[3:]); part['trunk'].append(f[1:])
            else:
                part['moss' if i < top[j] else 'trunk'].append(f)
    for m, fs in part.items():
        add(m, vs, fs, False)
    old_cap(at(lean(32).x, lean(32).y, 31.5, rx=-5, ry=-4), 21, 22, 5)

    def arch(M, w, h, r, m='bark_d'):
        tube(m, [(-w, -.2, -.5), (-w * 1.05, -.3, h * .55), (-w * .62, -.4, h * .92), (0, -.45, h * 1.05), (w * .62, -.4, h * .92), (w * 1.05, -.3, h * .55), (w, -.2, -.5)], r, 4, False, M, False)

    def pane(M, w, h, y=-.35):
        """warm light: a flat arched block"""
        hull('lamp', [(x * w, y + d, z * h) for x, z in ((-1, 0), (1, 0), (1, .55), (.6, .9), (0, 1), (-.6, .9), (-1, .55)) for d in (0, 1.5)], M)

    def window(M, w, h, hood=True):
        pane(M, w, h); arch(M, w, h, .38); box('stake', (0, -.8, -.45), (w * 2.8, 1.5, .5), M); [box('bark_d', (g * w * .36, -.45, h * .43), (.2 * w ** .5, .3, h * .9), M) for g in (-1, 1)]  # upright bars alone
        if hood:
            bracket(M @ at(0, .6, h * 1.25), w * 1.7, 5, 'hem_o', 5)

    def door(M, w, h, ajar=True):
        """boards in a crooked frame; light falls out on the side it stands open"""
        pane(M, w, h, -.1); arch(M, w, h, .62)
        for k in range(4):
            x = -w + (k + .5) * w * .43; box('stake', (x, -.7, h * (.44 + .03 * (k in (1, 2)))), (w * .45, .5, h * (.84 + .06 * (k in (1, 2)))), M, (0, 0, -6))
        for z in (.24, .66) if w > 2 else ():
            box('bark_d', (-w * .16, -1.02, h * z), (w * 1.6, .25, .55), M, (0, 0, -6))
        for k in range(2):  # two steps
            rock('trunk', (.3 * k, -2 - k * 1.6, .1 - .3 * k), (w * 1.25, 1.5, .7), 60 + k, 9, M=M)
    # the door, left of the middle, under a hood of fungus; the gallery with its lit doorway to the right and higher; a round window over it
    D = on(-112, 1, .1); door(D, 3.1, 8.6); bracket(D @ at(0, 1.5, 10.2), 5.4, 3, 'cap_o', 7)
    G0 = on(-62, 14.6, .1); pane(G0, 2.3, 6.8); arch(G0, 2.3, 6.8, .55)
    sheet('hide', lambda u, v: (-2.3 + 1.6 * u * (1 - .25 * v), -.75 - .25 * math.sin(u * 9), 6.3 - 5.4 * v - .6 * math.sin(u * 7) * v), 5, 3, off=.15, M=G0)
    window(on(-104, 21.2, .05), 1.5, 3.2)
    window(on(-28, 6.6, .05), 1.6, 3.4)
    # no post before that door: rails and posts drew a cross on its light
    # the gallery: boards round the trunk on struts, a rail
    a0, a1, z = -96, 14, 14; posts = (-93, -86, -54, -34, -12, 10)
    for k in range(12):
        a = a0 + (a1 - a0) * (k + .5) / 12; M = on(a, z); L = q.uniform(6.2, 7.2); box('stake', (0, .9 - L / 2, q.uniform(-.08, .08)), (2.3, L, .5), M)
    for k in range(6):
        a = posts[k]; p = skin(math.radians(a), z, 5); e = skin(math.radians(a), z - 5.5, -.4)
        tube('bark_d', [e, p + Vector((0, 0, -.2))], .42, 4, caps=False); tube('bark_d', [p + Vector((0, 0, -.6)), p + Vector((q.uniform(-.2, .2), 0, 3.7))], .3, 4, caps=False)
    for h, r in ((2, .16), (3.4, .24)):
        tube('stake', [skin(math.radians(a), z, 5) + Vector((0, 0, h + .25 * math.sin(k * 2.2))) for k, a in enumerate(sorted(posts + (-75, -65)))], r, 3, False, caps=False)
    # the ladder leans on the gallery's edge
    A = skin(math.radians(-42), 0, 0); p = skin(math.radians(-42), z, 5.3); o = Vector((math.cos(math.radians(-42)), math.sin(math.radians(-42)), 0)); w = Vector((-o.y, o.x, 0)) * 1.35; f = p + o * 3.6; f.z = -.6; t = p + Vector((0, 0, 3.2)) - o * .6
    for s_ in (-1, 1):
        tube('bark_d', [f + w * s_ * 1.15, t + w * s_], .32, 4, caps=False)
    for k in range(9):
        c = f + (t - f) * (.1 + k * .088); tube('stake', [c - w * 1.3, c + w * 1.3], .22, 3, caps=False)
    # shelves up the bare side, the chimney through the cap
    for k, (a, h, R) in enumerate(((-150, 13, 3), (-140, 17.5, 2.2), (-20, 24, 2.9))):
        bracket(on(a, h, -.6), R, k + 11, 'hem_o', 5)
    tube('bark_d', [(7, 1, 37), (7.6, .8, 42.5), (9, .5, 44.5), (9.4, .5, 46)], [1.3, 1.15, 1.1, 1.2], 5, False); cyl('stake', (9.5, .5, 46.6), 2.1, 1.3, 6, .3)
    # roots
    for k in range(9):
        a = 2 * pi * k / 9 + .5 + q.uniform(-.15, .15); L = q.uniform(15, 19); u, v = math.cos(a), math.sin(a); w_ = q.uniform(-2, 2)
        if abs(math.degrees(a) % 360 - 248) < 17:  # none before the door
            continue
        tube('moss' if k % 3 == 1 else 'trunk', [(u * 8, v * 8, 4.5), (u * 11, v * 11, 2.2), (u * L * .85 - v * w_, v * L * .85 + u * w_, .7), (u * L, v * L, -.8)], [2, 1.7, 1, .2], 5, smooth=False, caps=False)
    # the young family's house
    h0 = Vector((-19, -1.5, 0)); r1 = lambda z: 4.1 + 1.7 * max(0, 1 - z / 6) ** 2
    lathe('trunk', [(6.4, -1.5), (5.8, 0), (4.8, 2.5), (4.2, 6), (4.1, 10), (4.5, 13.5)], 11, at(*h0), False, .05, 3)
    old_cap(at(h0.x, h0.y, 13, rx=-4, ry=6), 9, 11, 9)
    H = lambda deg, z, out=0: at(h0.x + math.cos(math.radians(deg)) * (r1(z) + out), h0.y + math.sin(math.radians(deg)) * (r1(z) + out), z, rz=deg + 90)
    door(H(-74, .6, -.5), 1.9, 5.6); window(H(-128, 6.4, .1), 1, 2.1, False)
    # lanterns on a cord from the great cap to the small one, one by the door, one over the gallery
    cord = [Vector((-7 - 9 * k / 5, -9.5 + .6 * k, 20.5 - 7.6 * k / 5 - 2.6 * math.sin(pi * k / 5))) for k in range(6)]; cord[0] = skin(math.radians(-128), 22, -.3)
    tube('hide', cord, .13, 3, False, caps=False)
    for k in (1, 3):
        lamp_on(cord[k], 1.2)
    tube('bark_d', [skin(math.radians(-82), 11, -.5), skin(math.radians(-82), 11.6, 2.6)], .2, 4); lamp_on(skin(math.radians(-82), 11.5, 2.4), 1.5)
    # what lies about: a barrel, a basket, firewood, spears; moss, ferns
    lathe('stake', [(1.3, 0), (1.75, 1.6), (1.35, 3.3), (.1, 3.2)], 7, at(-2.5, -13.4, 0), False); rock('hide', (1.4, -13.8, .9), (1.5, 1.3, 1.5), 41, 10)
    for k in range(4):
        x = 18 + (k % 3 - 1) * 1.5 + (k // 3) * .7; tube('bark_d' if k % 2 else 'stake', [(x, -7.5, .8 + (k // 3) * 1.35), (x + .3, -2.5, .8 + (k // 3) * 1.35)], .75, 5, False)
    for k in range(3):
        f = Vector((-10.8 + k * 1.1, -11.4 + k * .3, 0)); e = f + Vector((.5, 2.8, 8.5 + k * .6)); tube('stake', [f, e], .16, 4); tube('hem_o', [e, e + Vector((.05, .2, .7)), e + Vector((.12, .6, 2.2))], [.12, .42, .02], 4, False)
    for k, (x, y, s_) in enumerate(((-26, 3, 4.6), (-11.5, 6, 5.5), (17, 7, 6), (24.5, 2, 4.4), (22, -5.5, 2))):
        rock('moss' if k % 2 else 'trunk', (x, y, .2), (s_ * 1.1, s_ * .9, s_ * .75), 820 + k, 10, None if k % 2 else 'moss')
    for k, (x, y) in enumerate(((-25.5, -4.5), (-12.5, -9.5), (23, -8))):
        fern((x, y, 0), q.uniform(2.6, 3.8), 830 + k, 5, up_=True)
    for k in range(8):  # moss from the hem, away from the lights
        a = math.radians((-172, -160, -146, -58, -40, -24, -8, 6, 20)[k]); beard('moss', lean(32).x + math.cos(a) * 20.4, lean(32).y + math.sin(a) * 20.4, 27.4, q.uniform(3, 7.5), q.uniform(.45, .8), a + pi / 2, 3, front=True)
    lean_on_rock(2.5)


def verge():
    """the foot of a wall: boulders of three sizes, moss, ferns, a fallen root (30 wide)"""
    q = random.Random(52)
    for k, (x, y, s) in enumerate(((-12, 3, 4.6), (-5.5, 4.4, 3), (2, 3.4, 5.6), (10.5, 4, 3.8), (15, 2, 2.4), (-15.5, -1, 1.9), (-7.4, -.6, 1.6), (7.2, -.8, 2.1), (12, -1.8, 1.1), (-2.2, -1.8, 1))):
        rock('rock', (x, y, s * .15), (s * q.uniform(1, 1.3), s * .9, s * q.uniform(.8, 1.15)), 760 + k, 13, 'moss' if k % 3 != 2 else None)
    for k in range(11):
        fern((-15 + k * 3 + q.uniform(-.8, .8), -2.4 + (k * 3 % 4) * .9, 0), q.uniform(2.4, 4.6), 780 + k, 6, up_=True)
    for k in range(5):  # R09: plain little ones (a stem, a cap), 5 studs high at most
        x, y, h, R = -4.6 + k * 1.9, -3.2 + (k % 2) * 1.1, (3.6, 2.2, 4.4, 1.7, 2.8)[k], (1.2, .8, 1.5, .6, .9)[k]
        tube('stem', [(x, y, -.4), (x + .1, y - .2, h * .5), (x + .2, y - .4, h)], [R * .34, R * .22, R * .2], 5, caps=False)
        lathe('stem', [(R * .2, -.1 * R), (R, -.5 * R), (R * 1.02, -.36 * R), (R * .75, .35 * R), (R * .35, .72 * R), (.01, .82 * R)], 8, at(x + .2, y - .4, h, rx=-6), True, .05, k)


def lean_on_rock(y0, least=.72):
    """a model that stands against the wall: what lies behind y0 and looks straight into the rock is left out"""
    for V, F in G.values():
        def hidden(f):
            a, b, c = (Vector(V[i]) for i in f[:3]); n = (b - a).cross(c - a); return n.length > 1e-9 and n.normalized().y > least and sum(V[i][1] for i in f) / len(f) > y0
        F[:] = [x for x in F if not hidden(x[0])]


# ------------------------------------------------------------------------------------------------------- the models
def waterfall():
    """a cliff 104 wide, 62 high that closes the bay: water from a crack under the vault, three streams 1 : 2 : 3 wide with rock between them,
    over ledges of uneven height into the lake (drawn in full size, z 0 = the lake)"""
    q = random.Random(4)

    def lips(x):
        """the two ledges' heights: every stream breaks elsewhere"""
        def step(k):
            for (x0, h0), (x1, h1) in zip(k, k[1:]):
                if x <= x1:
                    t = max(0, (x - x0) / (x1 - x0)); return h0 + (h1 - h0) * t * t * (3 - 2 * t)
            return k[-1][1]
        return step(((-24, 25), (-18, 25), (-14, 14), (1, 15), (7, 21), (18, 23), (30, 17))) + 2 * noise.noise((x * .2, 1.7, 0)), \
            step(((-24, 44), (-18, 43), (-14, 35), (1, 33), (7, 42), (18, 41), (30, 36))) + 2 * noise.noise((x * .2, 8.3, 0))
    def face(x, z):
        """the front of the cliff: ledges that wander with x"""
        a, b = lips(x); y = 4.5
        for h, d, soft in ((a, 5.5, 5), (b, 4.2, 7)):
            t = min(1, max(0, (z - h + soft * .75) / soft)); y += -d * (1 - t * t * (3 - 2 * t)) - .05 * max(0, h - z)
        return y + max(0, abs(x) - 24) ** 1.5 * .1
    nx, nz = 27, 17; vs, part = [], {'rock': [], 'rock_d': []}
    for j in range(nz + 1):
        for i in range(nx + 1):
            x = (i / nx * 2 - 1) * 52 + q.uniform(-1, 1); z = -8 + 70 * j / nz + q.uniform(-1.1, 1.1); wet = max(0, 1 - max(0, abs(x + 1) - 20) / 8)
            y = face(x, z) + (noise.noise((x * .1, z * .12, 3.1)) * 4.5 + noise.noise((x * .33, z * .36, 9)) * 2) * (1 - .75 * wet) + .6 * wet
            if 52 < z < 58 and abs(x + 1) < 21 + 2 * noise.noise((x * .3, z, 2)):
                y += 9  # the crack
            elif z >= 58 and abs(x + 1) < 26:
                y -= 6 + 2 * noise.noise((x * .2, z, 5))  # its brow
            vs.append((x, y, z))
    for j in range(nz):
        for i in range(nx):
            a = j * (nx + 1) + i; n = nx + 1; t = [(a, a + 1, a + n + 1), (a, a + n + 1, a + n)] if (i + j) % 2 else [(a, a + 1, a + n), (a + 1, a + n + 1, a + n)]
            for f in t:
                c = sum((Vector(vs[k]) for k in f), Vector()) / 3
                part['rock_d' if c.y > 8 and 50 < c.z < 59 and abs(c.x) < 24 or noise.noise((c.x * .09, c.z * .16, 5.5)) > .1 or abs(c.x + 1) < 21 and (i + j) % 3 else 'rock'].append(f)
    for m, fs in part.items():
        add(m, vs, fs)

    def stream(cx, w0, w1, top, ph, threads):
        """one stream with its own drift: the body, a few bright threads on it, foam in heaps at its foot"""
        def at_(z):
            t = (top - z) / top; c = cx + .6 * math.sin(z * .11 + ph) + .8 * noise.noise((z * .16, ph, 1)); return c, (w0 + (w1 - w0) * max(0, t) ** .9) / 2 * (1 + .13 * noise.noise((z * .09, ph, 6)))

        def surf(x, z, off):
            back = 5 * max(0, min(1, (z - top + 3) / 3))  # it wells out of the crack
            return min(face(x + d, z + e) for d in (-1.5, 1.5) for e in (-1.2, .8)) - 1.6 - off + .28 * math.sin(x * 1.3 + ph) + back

        # the body in three tones down the fall, dark under the vault and light at the foot: each runs up into the one above in long
        # fingers two columns wide, so the change of tone draws the falling water (no loose chips on it)
        tones = ('water', 'mid', 'run'); rows = 28; cols = 2 * max(2, round(w1 / 3.2)); n = cols + 1
        us = [-1 + 2 * i / cols + (q.uniform(-.45, .45) / cols if 0 < i < cols else 0) for i in range(n)]

        def body(u, z):
            c, w = at_(z); x = c + u * w + (abs(u) ** 3) * 1.3 * noise.noise((z * .13, u * 3, ph)); return x, surf(x, z, 0) + .5 * u * u, z
        zs = [top + (-2.5 - top) * j / rows for j in range(rows + 1)]; vs = [body(u, z) for z in zs for u in us]
        row = lambda z: round((top - z) / (top + 2.5) * rows)
        for f in range(cols // 2):
            cut = [row(40 + (-9, 8, 0)[f % 3] + q.uniform(-4, 4)), row(19 + (9, -4, 3, -9)[f % 4] + q.uniform(-3, 3))]; cut[1] = max(cut[1], cut[0] + 5)
            for i, g in ((2 * f, 1), (2 * f + 1, 0)):  # g: the finger's tip is on this side of the column
                j = 0; tone = 0
                while j < rows:
                    if tone < 2 and j >= cut[tone] - 3 and j + 3 < rows:
                        k = min(5, rows - j); a = [r * n + i for r in range(j, j + k + 1)]; b = [v + 1 for v in a]
                        # the tip is a[0] or b[0], the finger's far side reaches k rows lower
                        T, O = (b, a) if g else (a, b); up_ = [T[0]] + O[::-1]; low = T + [O[-1]]
                        for m, poly in ((tones[tone], up_), (tones[tone + 1], low)):
                            add(m, vs, [tuple(reversed(poly) if g else poly)], True)
                        tone += 1; j += k
                    else:
                        add(tones[tone], vs, [(j * n + i, (j + 1) * n + i, (j + 1) * n + i + 1, j * n + i + 1)], True); j += 1

        def thread(m, u0, z0, z1, b, off):
            """one bright thread, thin at both ends, that bends with the stream"""
            def P(u, v):
                z = z0 + (z1 - z0) * v; c, w = at_(z); x = c + (u0 + .1 * noise.noise((z * .07, u0 * 7, ph))) * w + (2 * u - 1) * b * math.sin(pi * min(1, .04 + .93 * v)) ** .7
                return x, surf(x, z, off), z
            sheet(m, P, 1, 8, both=False, flip=True)
        for k in range(threads):  # uneven: a broad one, then thin ones, none like its neighbour
            u = -.7 + 1.4 * (k + q.uniform(.2, .8)) / threads; z0 = q.uniform(42, top - 3) if k % 3 == 0 else q.uniform(26, 38); L = q.uniform(16, 27)
            thread('mid' if z0 > 41 else 'run', u, z0, max(3, z0 - L), (.8, .3, .55)[k % 3] * q.uniform(.8, 1.2), .3)
        c, w = at_(0)
        for k in range(threads + 1):  # white water low on it, thin threads of uneven height
            thread('foam', -.8 + 1.6 * (k + q.uniform(.2, .8)) / (threads + 1), (5, 13, 8, 4, 10)[k % 5] + q.uniform(-1, 2), -2.4, q.uniform(.35, .7), .5)
        for k in range(round(w * 1.4) + 3):  # foam in two or three heaps of uneven height at its foot, open water between them
            h = k % 3; x = c + (-.8, .1, .9)[h] * w + q.gauss(0, .17) * w; d = q.random() ** 1.6; r = q.uniform(.8, 2) * (1.2, .75, 1)[h]
            ball('foam', (x, face(x, 0) - 2.4 - d * 5, .5), (r * 1.2, r * .9, r * (1.25 - .8 * d)), 7, 3)
        return at_
    stream(-7, 11, 20, 55, 0, 6); stream(12.5, 5, 9, 54, 2.1, 3); stream(-20.6, 2.4, 4, 53.5, 4.4, 1)
    # the last drop of the great stream; the game lets water run down this mesh alone (TownFx "waterfall"):
    # a narrow one, its beams cover the mesh's whole box and a broad one stood there as a white square (R07)
    x = -7; y = min(face(x + d, 1) for d in (-4, 0, 4)) - 2.6; rock('rock', (23.6, face(23.6, 0) - 1.9, 12), (3, 2.6, 4), 77, 12, 'moss')
    sheet('fall', lambda u, v: (x + 1 + (u - .5) * (1.6 + 1.6 * v ** .7) + .3 * math.sin(v * 5), y - .4 * math.sin(u * pi) - .8 * v, 13.5 - 15 * v + 2.2 * math.sin(u * pi) * (1 - v)), 3, 8, both=False, flip=True)
    # light thrown back by the lake: broken streaks before every stream, wide by the foam, thin and short towards the shore
    for cx, w, n in ((-7, 11, 11), (12.5, 6, 6), (-20.6, 3, 3)):
        for k in range(n):
            d = (k + q.random()) / n; X = cx + q.uniform(-1, 1) * w * (1 - .35 * d); Y = face(cx, 0) - 6 - 14 * d; L = q.uniform(1, 3) * (1.15 - .7 * d); b = q.uniform(.5, 1.2) * (1.3 - .6 * d); t = q.uniform(-.3, .3)
            add('sheen', [(X - L, Y - t, 1.22), (X - L * .3, Y - b, 1.22), (X + L * .5, Y - b * .7 + t, 1.22), (X + L, Y + t, 1.22), (X + L * .2, Y + b, 1.22), (X - L * .5, Y + b * .8, 1.22)], [(0, 1, 2, 3, 4, 5)])
    for k, (x, y, r, h) in enumerate([(-19, -1, 7, 5), (-7, -2, 11, 8), (4, -1.4, 7, 4.6), (13, -1.5, 9, 7)]):
        ball('mist', (x, face(x, 0) - 3.5 + y, 1), (r, r * .3, h), 9, 4)
    # rock between the streams: broken ribs that the water runs round, not one of them the whole way up
    for k, (x, z, s, h) in enumerate([(3.6, 47, 2.2, 4.6), (2.6, 39.5, 2.9, 3), (4.3, 29, 2.3, 5), (3.4, 20, 3.2, 3), (4.8, 8, 2, 5), (4.2, 1, 3.6, 3), (-15.6, 49, 1.9, 4), (-16.4, 40, 2.6, 3), (-17, 30, 1.7, 5.5), (-17, 19.5, 2.4, 2.8), (-18, 7, 1.7, 5),
                                      (20.4, 46, 3.2, 5), (21, 36, 4, 3.4), (20.6, 21, 3.4, 3), (-25.6, 45, 3, 5.5), (-26, 34, 4.2, 3.6), (-26.4, 20, 4, 4), (28, 19.5, 3.6, 2.4)]):
        rock('rock' if k % 3 else 'rock_d', (x, face(x, z) - 1.3, z), (s, 2.6 + s * .35, h), 40 + k, 12, 'moss' if k % 4 == 1 or z < 22 and k % 2 else None)
    # the brow over the crack, boulders at the foot and on the flanks
    for k, (x, y, z, s) in enumerate([(-19, -2, 59, 6.5), (-7, -3.4, 60, 7), (5, -2.6, 59.4, 6.4), (17, -2, 59.6, 7), (27, 0, 55, 5.6), (-29, 0, 54, 6), (-23.6, -13, 0, 5), (-32, -11, 1, 7.4), (-42, -4, 1, 8), (20.5, -12.6, 0, 4.4), (29.5, -10, 1, 7), (39, -5, 2, 8.4),
                                      (-34, -5, 16, 6.6), (35, -3.6, 18, 6.6), (-37, 0, 34, 6), (37, 0, 36, 6.4), (-2, -15, -.4, 2.4), (9.6, -14.6, -.4, 2), (-12.4, -14.6, -.6, 2.2), (26, -17, -.4, 3), (-27.6, -18, -.4, 2.8)]):
        rock(('rock', 'rock_d')[k % 5 == 2], (x, y, z), (s * 1.2, s * .9, s * .85), 70 + k, 14, 'moss' if k > 5 and k % 3 else None)
    for k in range(12):  # moss hanging over the ledges, three or four strands of uneven length together
        s = -1 if k % 2 else 1; x = s * q.uniform(25, 44); z = q.choice((18, 26, 38, 46)) + q.uniform(-2, 2); y = min(face(x + d, z - e) for d in (-2, 2) for e in (0, 3, 6)) - 2.6
        rock('moss', (x, y + 1, z), (q.uniform(2.4, 3.6), 1.7, 1), 300 + k, 9)
        for i in range(3 + k % 2):
            beard('moss', x - 2 + i * 1.3, y + q.uniform(-.4, .4), z + .3, q.uniform(3, 9), q.uniform(.5, .9), q.uniform(-.4, .4), 3)
    for k in range(9):
        s = -1 if k % 2 else 1; fern((s * q.uniform(24, 42), -15 + q.uniform(0, 5), q.uniform(4, 7)), q.uniform(3, 4.6), k)


def shrooms(v=1):
    """a grove: v 1 under a great parasol, 2 under a great bell, 0 a small cluster"""
    if v:
        L = [(-7, 2, 28, 14.5, (-3, -3.5), 20, 'cap', 'flat'), (9.5, 2.5, 21, 7.6, (3, -2.5), 16, 'cap2', 'bell'), (1.8, -2.5, 13, 5.8, (1, -2), 14, 'cap', 'funnel'), (-16, -.5, 8.5, 3.2, (-1.6, -1), 10, 'cap2', 'bell'), (15.5, -1.5, 7, 3.6, (1.4, -1), 10, 'cap', 'funnel')] if v == 1 else \
            [(6, 2.5, 28, 10, (2, -3), 18, 'cap2', 'bell'), (-8.5, 2, 20, 8.6, (-2.6, -2.5), 16, 'cap', 'funnel'), (-1, -2.6, 11, 6.2, (-.6, -2), 14, 'cap2', 'flat'), (15, 0, 11, 5.6, (2.4, -1), 12, 'cap', 'flat'), (-15.5, -1, 6.5, 2.7, (-1, -.8), 9, 'cap2', 'bell')]
        for k, (x, y, H, R, ln, seg, cap, kind) in enumerate(L):
            shroom((x, y, 0), H, R, ln, k + v * 9, seg, cap, kind=kind)
            if k < 4:
                f = H * .13 + 1; rock('moss', (x, y - .6, -.7), (f, f * .85, 2), k, 12)
        rock('rock', (3 * (3 - 2 * v), 6, 0), (4, 3.4, 4.6), 9, 13, 'moss_l'); rock('rock_d', (-14, 5, 0), (4.6, 4, 5), 11, 13, 'moss')
        for k in range(3):
            fern((-13 + k * 11, -4.5 + (k % 2) * 2, 0), 2.4 + k % 3 * .5, k, 6)
    else:
        for k, (x, y, H, R, kind) in enumerate([(-3, 1, 8.4, 3.2, 'bell'), (2.4, .5, 5.8, 3.3, 'flat'), (.2, -2.2, 3.4, 1.7, 'funnel'), (5.4, -1, 3, 1.1, 'bell'), (-6, -1.2, 4, 2, 'funnel')]):
            shroom((x, y, 0), H, R, (x * .22, -.8), k + 20, 9, 'cap' if k % 2 else 'cap2', kind=kind)
        rock('moss', (0, 0, -.8), (6, 3.4, 1.7), 3, 14); fern((4, -2, 0), 2.6, 3); fern((-4, -2.4, 0), 2.2, 5)


def leaf(p, a, L, w, m='fern'):
    d = Vector((math.cos(a), math.sin(a), -.45)); e = Vector((-math.sin(a), math.cos(a), 0)) * w; p = Vector(p)
    add(m, [p, p + d * L * .5 + e, p + d * L - Vector((0, 0, L * .3)), p + d * L * .5 - e], [(0, 1, 2, 3), (3, 2, 1, 0)])


def beard(m, x, y, z, L, w, ph, seg=5, M=None, front=False):
    """one hanging strand of moss: a ribbon with a torn, toothed edge that ends in two or three tips, both faces"""
    q = random.Random(int((x * 7 + y * 13 + L * 31) * 100)); vs, fs = [], []; ends = []

    def c(v):
        return x + .3 * math.sin(v * 5 + ph), y + .3 * math.sin(v * 4 + ph * 2), ph + v * .8
    for i in range(seg):
        v = i / seg; k = w * (1 - .75 * v ** 1.6); cx, cy, a = c(v)
        for g in (-1, 1):
            e = k * q.uniform(.55, 1.35); vs.append((cx + g * e * math.cos(a), cy + g * e * math.sin(a) * .6, z - v * L + q.uniform(-.04, .04) * L * (i > 0)))
    for i in range(seg - 1):
        fs.append((2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2))
    for i in range(1, seg):  # teeth on the edges and the tips
        for g in (0, 1):
            j = 2 * i + g; p, o = Vector(vs[j]), Vector(vs[j - 2]); d = Vector((p.x - c(i / seg)[0], p.y - c(i / seg)[1], 0)); vs.append(p + d * .45 + Vector((0, 0, -L * q.uniform(.1, .2)))); fs.append((j - 2, j, len(vs) - 1))
    a, b = Vector(vs[2 * seg - 2]), Vector(vs[2 * seg - 1]); m0 = (a + b) / 2
    vs += [m0, a + Vector((0, 0, -L * q.uniform(.12, .22))), m0 * .5 + b * .5 + Vector((0, 0, -L * q.uniform(.16, .3)))]; n = len(vs)
    fs += [(2 * seg - 2, n - 3, n - 2), (n - 3, 2 * seg - 1, n - 1)]
    add(m, vs, [tuple(reversed(f)) for f in fs] if front else fs + [tuple(reversed(f)) for f in fs], True, M)


def curtain():
    """moss beards, vines and glow-worm threads; origin = the ceiling"""
    q = random.Random(12)
    for k in range(11):  # torn cushions where the strands grow, each at its own height, most of them inside the rock
        rock('moss_d' if k % 3 else 'moss', (-13.5 + k * 2.7 + q.uniform(-.8, .8), q.uniform(-3.2, 3.2), 1.3 + q.uniform(-.3, .9)), (q.uniform(1.5, 3), q.uniform(1.1, 2.2), q.uniform(1, 1.9)), k + 60, 9)
    for k in range(31):
        x = -15.5 + k * 1.02 + q.uniform(-.4, .4); y = q.uniform(-3.4, 3.4); mid = 1 - (abs(x) / 17) ** 2 * .6
        beard(('moss', 'moss_d', 'moss_l', 'moss_d')[k % 4], x, y, 1.6, 1.3 + (4 + 11 * q.random() ** 1.6) * mid, q.uniform(.45, 1), q.uniform(-.6, .6), 4)
    for k in range(4):  # R09: few, thick and olive: thin dark ones read as black scratches in the game
        x = -11.5 + k * 7.6 + q.uniform(-1, 1); y = q.uniform(-3.5, 3.5); L = 9 + 6 * q.random()
        tube('vine', [(x + .6 * math.sin(i * 1.5 + k), y, 1.6 - L * i / 5) for i in range(6)], [.5, .44, .38, .32, .24, .1], 4, caps=False)
        for i in range(8):
            v = .14 + i * .108; leaf((x + .6 * math.sin(v * 7.5 + k), y, .5 - L * v), i * 2.4, q.uniform(1.3, 2.1), .5, 'fern' if i % 3 else 'vine')
    for k in range(8):
        x, y, L = q.uniform(-14, 14), q.uniform(-4, 4), q.uniform(5, 12)
        tube('silk', [(x, y, 1.6), (x, y, -L)], .06, 3, caps=False)
        for i in range(4):
            ball('worm', (x, y, -L * (.45 + i * .18)), (.12, .12, .24), 4, 2)


def stars():
    """glow-worms on the vault: 50 tiny lights on short threads over 44 x 44 (origin = the ceiling)"""
    q = random.Random(77)
    for k in range(50):
        a, d = q.uniform(0, 2 * pi), 22 * math.sqrt(q.random()); x, y = math.cos(a) * d, math.sin(a) * d; z = -.6 - 3.2 * q.random() ** 2; r = q.uniform(.06, .15)
        add('worm' if k % 4 else 'spot', [(x + r, y, z), (x - r * .5, y + r * .87, z), (x - r * .5, y - r * .87, z), (x, y, z + r * 1.6), (x, y, z - r * 2.4)],
            [(0, 1, 3), (1, 2, 3), (2, 0, 3), (1, 0, 4), (2, 1, 4), (0, 2, 4)])


def wall():
    """a mossy wall panel 34 x 24: shelves of glowing bracket fungus, beards of moss, roots (origin = floor)"""
    q = random.Random(31)
    for k, (x, z, w, h) in enumerate([(-11, 15, 6, 5), (0, 19, 7, 4.4), (10, 13, 7, 5.5), (-5, 7, 5, 4), (14, 4, 4.5, 4), (-14, 4, 4.5, 4.5), (5, 22, 6, 3)]):
        for i in range(4):  # a cushion of four lumps in two tones
            a = i * 1.6 + k; rock('moss_l' if (i + k) % 4 == 0 else 'moss', (x + math.cos(a) * w * .42, 1.5 + q.uniform(-.7, .3), z + math.sin(a) * h * .45), (w * q.uniform(.42, .62), q.uniform(1.6, 2.5), h * q.uniform(.4, .62)), 400 + k * 5 + i, 10)
    for k in range(20):
        x = -15 + k * 1.56 + q.uniform(-.5, .5); beard(('moss', 'moss_l', 'moss_d')[k % 3], x, -1.1 - q.random(), q.choice((9, 15, 20, 22)) + q.uniform(-1, 1), q.uniform(4, 9), q.uniform(.4, .9), q.uniform(-.4, .4), 3, front=True)
    # R09: thick pale roots that come out of the rock over the moss, sweep across it, cross one another and end in toes on the ground
    # (six thin dark uprights were black streaks in the game); no arms at half height: with a shelf on top they made figures
    roots = []
    for k, (P, r0) in enumerate((([(-19, 11, 27), (-15.5, 2.5, 23), (-10.5, -1.6, 18), (-9.2, -2.4, 12.5), (-10.6, -2.2, 7), (-12, -2.2, 2.6), (-14.8, -3.4, -1)], 1.35),
                                 ([(7, 12, 29), (3.6, 2.5, 24.4), (-1.6, -1.4, 20), (-3, -2, 14.5), (.6, -2.6, 9), (4.2, -2.4, 4), (3, -3.6, -1)], 1.6),
                                 ([(19, 11, 24), (15, 2, 20.6), (12.2, -1.4, 16), (10.8, -2.4, 10.6), (10.6, -2.2, 6), (11.8, -2.4, 2.4), (14.6, -3.6, -1)], 1.3),
                                 ([(-9.6, 1, 19.5), (-5.4, -.6, 16), (-1.6, -3.6, 13), (3.6, -1.6, 12.4), (8, -1, 9.8), (12, -.6, 8.4)], .8),
                                 ([(-3.4, 4, 24), (-6.6, .4, 20.6), (-6, -1.4, 14), (-7.4, -1.7, 8), (-4.6, -1.9, 3), (-5.6, -2.8, -.8)], .7))):
        roots.append([Vector(p) for p in P]); w = (.9, 1, .9, .82, .84, 1, 1.35) if len(P) == 7 else (.7, 1, .95, .85, .8, .5)
        tube('root', roots[-1], [r0 * e for e in w], 6 if r0 > 1 else 5, False, caps=False)
        if r0 > 1:  # toes; a cushion of moss along its upper side
            p = roots[-1][5]
            for dx, y in ((5.4, -3), (-4.2, -4.4)):
                tube('root', [p + Vector((0, .3, .6)), p + Vector((dx * .45, y * .4, -1.2)), p + Vector((dx, y * .6, -3.6))], [r0 * .8, r0 * .55, .25], 5, False, caps=False)
            p = roots[-1][2]; rock('moss_l', p + Vector((.4, -.3 * r0, .5 * r0)), (r0 * 1.5, r0 * .95, r0 * 1.2), 520 + k * 3, 10)
    for k, i, R, g in ((0, 3, 2.9, .7), (0, 4, 2, -.8), (1, 2, 2.3, .8), (1, 4, 3.2, -.9), (2, 3, 2.8, -.7), (2, 2, 1.9, .9)):  # R08: each one grows out of a root, to its side
        x, y, z = roots[k][i]; bracket(at(x + g * R * .55, y + .3, z, rz=g * 24), R, k + i)
    for k in range(4):
        fern((-13 + k * 8.5, -2.4, 0), q.uniform(2.4, 3.2), 70 + k, 6, up_=True)
    lean_on_rock(-1.2, .5)


def bracket(M, R, seed, cap='cap2', n=6):
    """a thick shelf of fungus, its heel in the wood: domed top, a fat rim, a glowing band under it, a wedge that runs back to the stem"""
    q = random.Random(seed + 60); w = [1 + q.uniform(-.09, .09) for _ in range(n + 1)]; vs = []
    for r, z in ((.05, .62), (.6, .5), (.94, .24), (1, .02), (.9, -.14), (.62, -.12), (.12, -.75)):  # from the crown over the rim to the heel
        vs += [(math.cos(pi + pi * i / n) * R * r * w[i], math.sin(pi + pi * i / n) * R * r * w[i], z * R) for i in range(n + 1)]
    band = lambda j: [(j * (n + 1) + i, (j + 1) * (n + 1) + i, (j + 1) * (n + 1) + i + 1, j * (n + 1) + i + 1) for i in range(n)]
    add(cap, vs, band(0) + band(1) + band(2) + band(3) + band(5), True, M)
    add('gill', vs, band(4), True, M)




def carpet():
    """moss on the earth, at most 0.45 high, 38 x 26: four close, bumpy clumps with a ragged rim, the large ones towards the wall (+Y), a few
    loose tufts at their edges, bare ground between them. One skin to a clump: separate cushions looked like confetti or lily pads"""
    q = random.Random(7); clumps = ((-9.5, 5.5, 8.6, 5.4), (9, 6.5, 7.8, 4.8), (-1.5, -3.6, 4.8, 3), (15, -3, 3, 2.1)); rings = (.3, .55, .76, .92, 1)
    for cx, cy, w, d in clumps:
        n = round(9 + 1.9 * w); a0 = q.uniform(0, 6); vs = [(cx, cy, .4)]
        for k, e in enumerate(rings):
            for i in range(n):
                a = a0 + 2 * pi * (i + (k % 2) * .5 + q.uniform(-.2, .2)) / n; c, s = math.cos(a), math.sin(a)
                u = e * (1 + .34 * noise.noise((c * 1.6 + cx, s * 1.6, 2)) * e) * (q.uniform(.9, 1.1) if e > .9 else 1); x, y = cx + c * u * w, cy + s * u * d
                vs.append((x, y, -.12 if k == 4 else min(.45, (.36, .36, .33, .22)[k] + q.uniform(-.09, .09))))
        fs = [(0, 1 + i, 1 + (i + 1) % n) for i in range(n)]
        for k in range(4):
            o, p = 1 + k * n, 1 + (k + 1) * n
            for i in range(n):
                j = (i + 1) % n; fs += [(o + i, p + i, p + j), (o + i, p + j, o + j)] if k % 2 else [(o + i, p + i, o + j), (o + j, p + i, p + j)]
        for f in fs:
            c = sum((Vector(vs[v]) for v in f), Vector()) / 3; g = 1 - math.hypot((c.x - cx) / w, (c.y - cy) / d) + .55 * noise.noise((c.x * .28, c.y * .4, 5))
            add('turf_d' if g < .16 else 'turf' if g < .5 else 'turf_l', vs, [f], True)
    for k in range(34):  # tufts close to a clump
        cx, cy, w, d = clumps[k % 4]; a = q.uniform(0, 2 * pi); u = q.uniform(1.05, 1.35); R = q.uniform(.35, .8); x, y = cx + math.cos(a) * w * u, cy + math.sin(a) * d * u
        rim = [(x + math.cos(i * pi / 3 + a) * R * q.uniform(.85, 1.15), y + math.sin(i * pi / 3 + a) * R, -.05) for i in range(6)]; add('turf_d', rim + [(x, y, .16)], [(i, (i + 1) % 6, 6) for i in range(6)], True)


def bearden():
    """the bears' lair: a fallen giant tree with its root plate over a hollow, bed of straw, honeycombs"""
    q = random.Random(5)
    for k, (x, y, z, s) in enumerate([(-17, 7, 2.4, 5.4), (-6, 9, 7, 7), (4, 10, 8, 7.5), (13, 8, 4, 7), (20, 5, 1, 5), (-17.9, -8.4, 1, 2.9)]):
        rock(['rock', 'rock_d', 'rock_l'][k % 3], (x, y, z), (s * 1.15, s * .8, s), 80 + k, 15, 'moss' if k % 2 else None)
    ball('hole', (-3, 3.4, 3.2), (9, 3, 5.6), 12, 6)  # the hollow
    a, b = Vector((-32, 5.5, 18)), Vector((17, -.5, 7.2)); r = 3.6  # the trunk leans over it
    pts = [a + (b - a) * t + Vector((0, 0, -1.2 * math.sin(t * pi))) for t in (0, .2, .45, .7, 1)]
    tube('bark', pts, [2.5, 2.8, 3.1, 3.5, 4.4], 11, smooth=False)
    tube('wood_l', [a - (b - a) * .003, a - (b - a) * .008], [2.1, 1.7], 11, smooth=False)
    for k in range(8):  # moss saddle along the top
        t = .16 + k * .108; p = a + (b - a) * t + Vector((0, 0, -1.2 * math.sin(t * pi)))
        rock('moss' if k % 2 else 'moss_l', (p.x, p.y, p.z + 2.4 + t), (3.6, 2.7, 1.5), 90 + k, 11)
    # the root plate: a ball of earth and stones torn out with the tree, thick roots that wind out of it towards the room, fork and taper
    c = Vector((18, -1.4, 8.4))
    rock('bark_d', c, (4.4, 6.4, 6.6), 44, 26); rock('bark', c + Vector((1.6, -2.2, -2)), (3.6, 4.4, 4.2), 45, 18); rock('bark_d', c + Vector((2.4, 1, 3)), (3.2, 4.2, 3.6), 46, 16)
    for k in range(9):
        t = 2.4 * k; rock('bark_d' if k % 3 == 0 else 'bark' if k % 3 == 1 else 'moss', c + Vector((3.9 + .3 * (k % 3), math.cos(t) * (1.2 + k * .5), math.sin(t) * (1.2 + k * .5))), (.9, q.uniform(.6, 1.3), q.uniform(.6, 1.2)), 460 + k, 9)
    for k in range(17):
        t = 2 * pi * k / 17 + q.uniform(-.14, .14); L = q.uniform(5.5, 10) * (.8 if math.sin(t) < -.3 else 1); u = Vector((0, math.cos(t) * .85, math.sin(t))); v = Vector((0, -u.z, u.y)); w = q.uniform(-1.8, 1.8); f = q.uniform(1.5, 5.5)
        R = [c + u * 2.6 + Vector((1, 0, 0)), c + u * 5 + Vector((2.6 + f * .2, 0, 0)), c + u * (4.4 + L * .35) + v * w * .5 + Vector((2.4 + f * .7, 0, .3)), c + u * (4.2 + L * .62) + v * w + Vector((1.6 + f, 0, -.4)), c + u * (4 + L * .8) + v * w * 2.1 + Vector((.6 + f * 1.25, 0, -1.6))]
        z = q.uniform(1.15, 1.9); m = 'bark' if k % 3 else 'bark_d'; tube(m, R, [z, z * .9, z * .66, z * .4, .08], 7, smooth=False)
        if k % 2:  # a fork
            p = R[2]; tube('bark_d' if k % 3 else 'bark', [p, p + u * 1.6 - v * w * .8 + Vector((f * .4, 0, .4)), p + u * 2.6 - v * w * 1.7 + Vector((f * .7, 0, -.9))], [z * .5, z * .3, .05], 5, smooth=False)
        if k % 4 == 0:  # clods and moss that hang on it
            rock('moss', R[1] + Vector((.3, 0, z * .7)), (1.5, 1.4, .8), 480 + k, 9)
    for k in range(5):  # roots hanging down from the plate
        y = c.y - 5 + k * 2.4; z = c.z + 1 - abs(k - 2) * .9; tube('root', [(21.5 + k % 3, y, z), (22.4 + k % 3, y + .4, z - 2.6), (21.8 + k % 2, y - .3, z - 5 - k % 3)], [.5, .36, .1], 5)
    for k in range(5):  # roots hanging into the hollow
        x = -15 + k * 5.6 + q.uniform(-.8, .8); z = 14.2 - (x + 23) / 40 * 8.3 - 2; L = q.uniform(2.4, 4.4)
        tube('root', [(x, -1.4, z), (x + .4, -2, z - L * .5), (x + q.uniform(-.8, .8), -1.8, z - L)], [.6, .42, .1], 5)
    lathe('straw', [(9, -3), (8.4, 0), (7.6, 1), (6.2, 1.5), (4.8, .7), (.1, .45)], 16, at(-3, -2.2, 0, s=(1, .66, 1)), False, .04, 3)
    for k in range(26):
        t = q.uniform(0, 2 * pi); x, y = -3 + math.cos(t) * 7.2, -2.2 + math.sin(t) * 4.8; d = q.uniform(0, 6)
        tube('straw' if k % 2 else 'bark', [(x, y, .9), (x + math.cos(d) * 2.2, y + math.sin(d) * 1.4, 1.3 + q.random() * .8)], [.13, .05], 3)
    rock('fur', (-4, -1.8, .7), (3.6, 2.2, .6), 7, 12)
    for x, z, s in ((-11.5, 8.6, 1.25), (-7, 7.4, 1), (1.6, 5.7, 1.15)):  # honeycombs under the trunk
        for k, (dx, dz) in enumerate([(0, 0), (.95, -.55), (-.95, -.55), (0, -1.1), (.95, -1.65), (-.95, -1.65), (0, -2.2), (0, -3.3)]):
            cyl('honey' if k in (3, 6) else 'comb', (x + dx * s, -2.7, z + dz * s), .56 * s, 1.1, 6, M=None, rot=(90, 0, 0))
        tube('honey', [(x, -3.3, z - 3.4 * s), (x, -3.3, z - 4.4 * s)], [.2, .05], 5)
    for k in range(4):  # claw marks on a tilted slab
        tube('wood_l', [(5.5 + k * .7, -3.95 + k * .03, 10.6 - k * .14), (4.4 + k * .7, -4.0 + k * .02, 7.9 - k * .14)], [.05, .16], 4)
    bones((6, -5, 0), 7, 3); skull((8.6, -5.2, .1), 1.3, 30); bones((-12, -4.4, 0), 4, 9, 1.5)
    for k in range(6):
        fern((-20 + k * 7.4, -3.4 - (k % 2) * 1.3, 0), q.uniform(2, 3.2), 30 + k)


def fang_mark(M, s=1):
    """Grimrok's sign: two tusks, standing off the cloth (front -Y)"""
    for k in (-1, 1):
        add('bone', [(k * .25 * s, -.06, .5 * s), (k * 1.25 * s, -.06, .75 * s), (k * .95 * s, -.06, -.35 * s), (k * .5 * s, -.06, -1.3 * s)],
            [(0, 1, 2, 3) if k < 0 else (0, 3, 2, 1), (3, 2, 1, 0) if k < 0 else (1, 2, 3, 0)], False, M)


def pole(c, H, seed=0, M=None):
    """a horned pole: a thick crooked trunk, a great skull on it whose horns bend steeply up (no crossbar), old cloth bound round the trunk that
    hangs down along it; H = the trunk's height, the horns reach 6 more"""
    q = at(*c, rz=8 * math.sin(seed)); q = M @ q if M else q; r = random.Random(seed + 5)
    tube('stake', [(0, .1, -2), (.12, 0, H * .3), (-.16, .1, H * .65), (0, 0, H + .3)], [1.2, 1.02, .9, .82], 7, False, q)
    for k in range(3):  # wedges at its foot
        a = 2 * pi * k / 3 + seed; rock('stake', (math.cos(a) * 1.3, math.sin(a) * 1.3, .2), (.8, .7, .9), seed + k, 8, M=q)
    skull((0, -.15, H), 2.1, 0, q)
    for k in (-1, 1):
        tube('bone', [(k * .9, .1, H + 2), (k * 2.1, .1, H + 2.3), (k * 2.95, 0, H + 3.7), (k * 2.75, -.1, H + 5.6), (k * 1.9, -.2, H + 7)], [.6, .56, .42, .26, .03], 6, False, q)
    n, rows = 9, 8; top, low = H - .5, 2.4; tie = (.02, .34, .66); tear = [r.uniform(0, 1.4) + (1.6 if i % 4 == 1 else 0) for i in range(n + 1)]

    def P(i, j):
        u, v = i / n, j / rows; a = (u - .5) * 3.1; f = math.sin(u * 4.5 * 2 * pi + seed)
        w = min(abs(v - t) for t in tie); full = min(1, w / .13)  # drawn in where a rope holds it, wide and loose between and below
        R = 1.05 + full * (.5 + .55 * v + .28 * f * (.4 + v))
        return Vector((math.sin(a) * R * 1.15 + .15 * math.sin(v * 7 + seed), -math.cos(a) * R - .1, top - (top - low) * v - (tear[i] if j == rows else tear[i] * .2 * v)))
    vs = [P(i, j) for j in range(rows + 1) for i in range(n + 1)]; part = {'red': [], 'red_d': []}
    for j in range(rows):
        for i in range(n):
            a = j * (n + 1) + i; f = [(a, a + n + 1, a + n + 2), (a, a + n + 2, a + 1)]
            deep = math.sin((i + .5) / n * 9 * pi + seed) < -.3; dirt = j + r.uniform(-.7, .7) > rows - 1.8
            for k, g in enumerate(f):
                part['red_d' if deep or dirt or (k and j == rows - 3 and i % 2) else 'red'].append(g)
    for m, fs in part.items():
        add(m, vs, fs, False, q); add(m, [v + Vector((0, .05, 0)) for v in vs], [tuple(reversed(f)) for f in fs], False, q)  # (own points: a face drawn twice on the same ones is dropped)
    for k, t in enumerate(tie):
        z = top - (top - low) * t; tube('rope', [(math.cos(a) * 1.3, math.sin(a) * 1.3 - .05, z + .16 * math.sin(a + k)) for a in [2 * pi * i / 8 for i in range(9)]], .2, 4, M=q, caps=False)


def drum(c, r, M=None, tilt=62):
    """a great war drum on a cradle, its skin towards the room"""
    q = at(*c); q = M @ q if M else q; z = r + 1.6
    D = q @ at(0, 0, z, rx=tilt)
    lathe('plank', [(r * .86, -r * .75), (r * 1.07, 0), (r * .96, r * .66)], 12, D, False)
    lathe('red', [(r * 1.0, r * .52), (r * 1.09, r * .5), (r * 1.09, r * .7), (r * .98, r * .74)], 12, D, False)
    lathe('drum', [(r * 1.0, r * .73), (r * .5, r * .72), (.01, r * .72)], 12, D, False)
    lathe('hide_d', [(r * .42, r * .735), (r * .3, r * .745)], 12, D, False)
    lathe('iron', [(r * 1.0, -r * .45), (r * 1.06, -r * .34), (r * 1.04, -r * .22)], 12, D, False)
    for k in range(9):
        a = 2 * pi * k / 9
        tube('rope', [(math.cos(a) * r * 1.1, math.sin(a) * r * 1.1, r * .55), (math.cos(a + .35) * r * 1.09, math.sin(a + .35) * r * 1.09, 0), (math.cos(a) * r * 1.0, math.sin(a) * r * 1.0, -r * .4)], .1, 3, M=D, caps=False)
    for x in (-1, 1):
        tube('stake', [(x * r * 1.05, -r * .9, -1.5), (x * r * 1.12, r * .1, z + r * .5)], [.5, .36], 6, M=q)
        tube('stake', [(x * r * 1.05, r * .9, -1.5), (x * r * 1.12, -r * .1, z + r * .4)], [.5, .36], 6, M=q)
    tube('stake', [(-r * 1.3, -r * .1, 1.6), (r * 1.3, -r * .1, 1.6)], .42, 6, M=q)
    for x in (-.35, .35):  # beaters
        tube('stake', [(x * r, -r * 1.05, z * .25), (x * r * 1.4, -r * .75, z * .9)], .14, 4, M=q); ball('hide', (x * r * 1.4, -r * .75, z * .95), .55, 7, 4, q)


def basket(c, H=6, s=1.0, M=None, seed=0):
    q = at(*c); q = M @ q if M else q
    for k in range(3):
        a = 2 * pi * k / 3 + .5
        tube('iron', [(math.cos(a) * 1.7, math.sin(a) * 1.7, -1), (math.cos(a) * .4, math.sin(a) * .4, H * .6), (math.cos(a) * 1.3 * s, math.sin(a) * 1.3 * s, H)], .16, 4, M=q)
    lathe('iron', [(.7 * s, H - 1), (1.5 * s, H + .1), (1.6 * s, H + .5)], 8, q, False)
    ball('fire', (0, 0, H + .1), (1.35 * s, 1.35 * s, .5), 8, 3, q); flame((0, 0, H + .2), s * 1.05, False, q, seed)


def avenue():
    """one bay of Grimrok's guard: war drum between two horned poles, fire basket, spikes, skulls (32 wide)"""
    pole((-9.6, .4, 0), 12.4, 1); pole((9.4, .8, 0), 14, 4)
    drum((0, 1, 0), 3.7)
    basket((15.6, -2.2, 0), 5.4, 1.0)
    for k in range(4):
        x = -17.5 + k * 1.7
        tube('stake', [(x, 1.5, -1), (x - .3, -2.6 - k % 2 * .5, 4.4)], [.42, .04], 5)
    tube('stake', [(-18.6, -.3, 1.6), (-11.4, -.3, 1.7)], .28, 5)
    for x, y, s in ((-5.6, -3.4, 1.4), (-4, -3.9, 1.1), (5.3, -3.4, 1.3), (-4.9, -3.3, 1.2)):
        skull((x, y, 0 if s != 1.2 else 1.35), s, x * 6)


def tent(c, w, L, h, rz, m, seed, M=None):
    q = at(*c, rz=rz); q = M @ q if M else q; r = random.Random(seed)
    for s in (-1, 1):
        def P(u, v, s=s):
            x = s * (w / 2 * (1.12 * v ** .9)); z = h * (1 - v) - .35 * math.sin(u * pi) * (1 - v)
            return x, (u - .5) * L * (1 + .08 * v), z - .5 * math.sin(v * pi) * .6
        sheet(m, P, 4, 4, smooth=False, M=q, off=.12)
        for k in range(3):  # patches
            u, v = r.uniform(.12, .7), r.uniform(.25, .7); W = r.uniform(.14, .22)
            sheet(['hide_d', 'red', 'hide', 'hide_g'][(k + seed) % 4], lambda a, b: Vector(P(u + a * W, v + b * W)) + Vector((s * .16, 0, .14)), 1, 1, both=False, M=q)
            sheet(['hide_d', 'red', 'hide', 'hide_g'][(k + seed) % 4], lambda a, b: Vector(P(u + W - a * W, v + b * W)) + Vector((s * .16, 0, .14)), 1, 1, both=False, M=q)
        for y in (-L / 2, L / 2):
            tube('stake', [(s * w * .6, y, -1), (-s * w * .1, y * .98, h * 1.22)], [.26, .2], 5, M=q)
    tube('stake', [(0, -L * .62, h * .99), (0, L * .6, h)], .24, 5, M=q)
    add('hole', [(-w * .5, L * .3, -.2), (w * .5, L * .3, -.2), (0, L * .3, h * .95)], [(0, 1, 2)], False, q)
    sheet(m, lambda u, v: (-w * .5 * v - .1, -L * .5 + u * -1.6 * v, h * .9 * (1 - v)), 2, 3, smooth=False, M=q)
    box('lamp', (0, -L * .25, h * .62), (.7, .7, .9), q); box('iron', (0, -L * .25, h * .62 + .6), (.9, .9, .2), q)
    tube('rope', [(0, -L * .25, h * .72), (0, -L * .25, h)], .06, 3, M=q)
    rock('fur', (0, -L * .1, .2), (w * .3, L * .3, .5), seed, 10, M=q)


def shield(c, r, rx=-14, rz=0, M=None, m='red'):
    q = at(*c, rz=rz, rx=90 + rx); q = M @ q if M else q
    lathe(m, [(r, 0), (r * .5, .3), (.01, .4)], 10, q, False); lathe('iron', [(r * 1.06, -.1), (r * 1.08, .12), (r * .94, .12)], 10, q, False)
    ball('iron', (0, 0, .4), (r * .22, r * .22, .3), 6, 3, q)
    lathe(m, [(.01, -.1), (r * 1.05, -.1)], 10, q, False)


def camp():
    """barracks of the goblins: palisade by the wall, two tents, weapon rack, cooking fire, garland of lanterns (50 wide)"""
    q = random.Random(9); FY = -10.6  # the cooking fire, about 6 before the tents (no collision: nothing of it is `stake`)
    for k in range(37):
        t = k / 36 * 2 - 1; x = t * 25
        if abs(x) < 4:  # the way through under the lookout, to the vein behind the camp
            continue
        y = 6.2 - abs(t) ** 2.2 * 6; H = q.uniform(8.5, 12.5) + (2.5 if k in (0, 36) else 0)
        m = ('stake', 'bark', 'plank')[k % 3]; l = q.uniform(-.5, .5)
        tube(m, [(x, y, -2.5), (x + l * .5, y, H - 1.8), (x + l, y, H)], [.66, .6, .04], 5, smooth=False)
    for z in (3, 7.4):
        for g in (-1, 1):
            tube('bark_d', [(g * t * 25, 5.5 - t ** 2.2 * 6, z + .3 * math.sin(t * 9)) for t in (.17, .33, .66, 1)], .3, 5)
    tent((-14.5, -.5, 0), 11, 10, 8.4, -16, 'hide', 1); tent((14.6, -.3, 0), 10, 9.5, 7.6, 18, 'hide_g', 2)
    # spears leaning on the palisade in two loose bunches, shields at the lookout's feet
    for k, x in enumerate((-7.6, -6.7, -5.6, 5.2, 6.4, 7.1)):
        l = q.uniform(-.7, .7); H = q.uniform(8.6, 10); tube('stake', [(x, 2.6, 0), (x + l, 5.0, H)], .14, 4)
        tube('iron', [(x + l, 5.0, H - .2), (x + l * 1.05, 5.1, H + .5), (x + l * 1.1, 5.3, H + 1.7)], [.1, .36, .02], 4, smooth=False)
    for x, rz, m in ((-5.4, -8, 'red'), (7, 16, 'hide_g')):
        shield((x, 1.0, 1.5), 1.55, -14, rz, m=m)
    # cooking fire with a cauldron
    campfire((0, FY, 0), 1.45, seed=3)
    for k in range(3):
        a = 2 * pi * k / 3 + .5; tube('iron', [(math.cos(a) * 3.2, FY + math.sin(a) * 3.2, -.5), (math.cos(a) * -.3, FY, 7.8)], .2, 4)
    tube('iron', [(0, FY, 7.3), (0, FY, 4.9)], .07, 3)
    lathe('iron', [(.3, 3.2), (1.2, 3.5), (1.55, 4.3), (1.25, 5), (1.4, 5.15)], 10, at(0, FY, .4))
    # stores: barrels, crates, sacks; a stump with an axe
    for x, y, h in ((-23, -4.6, 3.4), (-20.6, -5.4, 2.8), (22.6, -4.8, 3.3)):
        lathe('plank', [(1.05, 0), (1.35, h * .5), (1.05, h), (.01, h)], 9, at(x, y, 0), False); lathe('iron', [(1.26, h * .25), (1.3, h * .33)], 9, at(x, y, 0), False); lathe('iron', [(1.3, h * .67), (1.26, h * .75)], 9, at(x, y, 0), False)
    box('plank', (9, 1.2, 1.2), (2.6, 2.6, 2.6), rot=(0, 0, 14)); box('plank', (9.2, 1.4, 3.4), (2, 2, 1.9), rot=(0, 0, -18))
    for x, y in ((21, -6), (20, -3.8), (-7.6, .6)):
        ball('drum', (x, y, .8), (1.2, 1, 1.1), 7, 4)
    cyl('bark', (6.4, -4.6, -.3), 1.3, 1.9, 8); tube('stake', [(6.3, -4.6, 1.9), (7.4, -5.4, 4.2)], .13, 4); hull('iron', [(6, -4.6, 1.5), (6.5, -4.3, 1.5), (5.5, -4.2, 2.9), (6.9, -4.9, 2.2)])
    for x, rz in ((-5.6, 24), (4.4, -40)):
        tube('bark', [(x - 1.6, FY + 3.4, .5), (x + 1.8, FY + 4.4, .5)], .55, 6)
    # garland of lanterns over the camp, two banners
    a, b = Vector((-24.5, .2, 12.5)), Vector((24.5, .2, 12.5)); pts = [a + (b - a) * t + Vector((0, 1.5 * math.sin(t * pi), -2.6 * math.sin((t * 2 % 1) * pi) + 1.5 * (1 - abs(2 * t - 1)))) for t in [i / 12 for i in range(13)]]
    tube('rope', pts, .09, 3)
    for i in (1, 3, 4, 9, 11):  # (none beside the lookout: a pair of lights under a gable looks back)
        p = pts[i]; box('lamp', (p.x, p.y, p.z - .9), (.7, .7, .9)); cyl('iron', (p.x, p.y, p.z - .5), .62, .4, 4, .1)
    # a lookout over the palisade: four legs, a platform, a steep gable to the front on two posts; one shield and a torn banner, off its axis
    X, Y, F, E, T = 0, 3.6, 8.6, 11.7, 17.2  # floor, eaves, ridge (the ceiling is at 17-18 here)
    for sx in (-1, 1):
        for sy in (-1, 1):
            tube('stake', [(X + sx * 3.9, Y + sy * 2.3, -1), (X + sx * 3, Y + sy * 1.8, F), (X + sx * 2.8, Y + sy * 1.8, E + .9)], [.46, .4, .34], 5)
    for k in range(5):
        box('plank', (X - 3 + k * 1.5, Y - .1, F + (k % 2) * .12), (1.36, 5.2, .4), rot=(0, 0, (k * 37 % 5) - 2))
    slope = math.degrees(math.atan2(T - E, 4.1)); L = math.hypot(T - E, 4.1)
    for sg in (-1, 1):  # planks along the ridge, three to a slope, each lapping over the one below; the lowest is short on one side
        for k in range(4):
            t = (k + .5) / 4; ln = (7.4, 6.9, 7.3, 6.6 if sg > 0 else 5.6)[k]
            box('hide' if (k + sg) % 3 == 0 else 'plank', (X + sg * (4.1 * t + .12), Y + .1 * ((k * 5) % 3 - 1), T - (T - E) * t + .1 + .1 * (k % 2)), (L / 4 * 1.16, ln, .3), rot=(0, sg * slope, 0))
    for k in range(7):  # the gable: upright boards of uneven length under the slopes
        x = -2.85 + k * .95; top = T - .35 - abs(x) * (T - E) / 4.1; low = E + .35 + (.5, 0, .3, -.35, .2, .55, .1)[k]
        if top - low > .4:
            box('plank' if k % 3 else 'hide', (X + x, Y - 2.5 - .06 * (k % 2), (top + low) / 2), (.88, .2, top - low))
    shield((X - 2.2, Y - 2.75, F + 1.5), 1.35, 6, 0, m='red')
    sheet('red', lambda u, v: (X + .3 + u * 2.7 - .25 * v, Y - 2.85 - .25 * math.sin(v * 4 + u * 3), F - .1 - v * (2.6 + (0, 1.7, .5, 1.2, .1)[round(u * 4)])), 4, 3)
    bones((3, -8, 0), 3, 5, 1.2); skull((-9, -5.8, 0), 1.1, -20)


def cocoon(c, s, seed=0, hang=None, M=None):
    q = random.Random(seed); x, y, z = c
    prof = [(.05, -2.1), (.55, -1.8), (.98, -.7), (1.0, .3), (.72, 1.4), (.28, 2.1), (.06, 2.5)]
    lathe('cocoon', [(r * s, h * s) for r, h in prof], 8, M @ at(x, y, z) if M else at(x, y, z), wob=.05, seed=seed)
    # one thread wound round it from top to bottom (R09: short pieces of rings, half sunk in it, looked like pairs of eyes)
    def skin(h):
        return next(a[0] + (b[0] - a[0]) * (h - a[1]) / (b[1] - a[1]) for a, b in zip(prof, prof[1:]) if h <= b[1])
    ph = q.uniform(0, 6); W = []
    for i in range(23):
        h = 1.75 - 3.3 * i / 22; a = ph + 2 * pi * i / 7; r = skin(h) * 1.07 + .05; W.append((x + math.cos(a) * r * s, y + math.sin(a) * r * s, z + h * s))
    tube('silk', W, .1 * s, 3, M=M, caps=False)
    if hang:
        tube('silk', [(x, y, z + 2.3 * s), (x, y, hang)], .09, 3, M=M)


def web():
    """the Queen's web, 48 x 30: a torn funnel sinks into the rock left of and above the middle; its threads run on into the rock of the bay"""
    q = random.Random(3); n = 20; T = Vector((-7.5, 3.2, 18)); S = []
    for k in range(n):
        a = 2 * pi * k / n + q.uniform(-.09, .09); w, h = 24 * q.uniform(.86, 1.05), 15 * q.uniform(.86, 1.05)
        S.append(Vector((math.cos(a) * w, -2 - 1.5 * q.random(), 14.5 + math.sin(a) * h)))
    # the mouth: every thread ends at its own distance, a long tear runs down to the right; no ring is a circle
    M = []
    for k in range(n):
        g = (S[k] - T); g.y = 0; g.normalize(); r = (3.4, 5.0, 2.9, 4.1, 5.6, 3.3, 2.7, 4.6, 3.2, 5.2, 3.0, 4.4, 2.8, 4.9, 3.6, 5.4, 6.4, 8.6, 6.2, 4.4)[k]
        M.append(T + g * r + Vector((0, -.35 * r * .5, 0)))
    P = lambda k, d: M[k % n].lerp(S[k % n], d) + Vector((0, 2.2 * (1 - d) * d, 0))
    ds = [0, .13, .28, .44, .6, .77, .92]
    for k in range(n):
        tube('silk', [P(k, d) for d in (0, .28, .6, 1)], [.07, .1, .13, .2], 3, caps=False)
    for i, d in enumerate(ds[1:]):
        for k in range(n):
            if (k * 7 + i * 5) % (9 if i else 4) == 0:
                continue
            tube('silk', [P(k, d + .035 * math.sin(k * 2.3 + i)), P(k + 1, d + .035 * math.sin(k * 2.3 + 2.3 + i))], .08, 3, caps=False)
    for k in range(n):  # the frame sags between the threads; veils: torn sectors, more of them near the mouth
        a, b = S[k], S[(k + 1) % n]; m = (a + b) / 2; m += (Vector((0, m.y, 14.5)) - m) * .07
        tube('silk', [a, m, b], .13, 3, caps=False)
        for i in range(len(ds) - 1):
            if (k * 3 + i * 2) % (3 if i < 2 else 6) == 0:
                add('veil', [P(k, ds[i]), P(k + 1, ds[i]), P(k + 1, ds[i + 1]), P(k, ds[i + 1])], [(3, 2, 1, 0)], True)
    # the funnel: drawn back, up and to the left, darker with every step; its bottom lies behind the edge, not in the middle of the mouth
    R = [[M[k] for k in range(n)]]
    for (dx, y, dz, r) in ((-.7, 5.6, .5, .62), (-1.5, 7.6, 1.2, .4), (-2.4, 9.4, 1.9, .2)):
        c = Vector((T.x + dx, y, T.z + dz)); R.append([c + Vector(((M[k].x - T.x) * r, q.uniform(-.5, .5), (M[k].z - T.z) * r)) for k in range(n)])
    for j, m in enumerate(('cocoon_d', 'rock', 'hole')):
        for k in range(n):
            if j == 0 and k % 5 == 3:  # a hole torn in its lip
                add('rock', [R[0][k], R[0][(k + 1) % n], R[1][(k + 1) % n], R[1][k]], [(0, 1, 2, 3)]); continue
            add(m, [R[j][k], R[j][(k + 1) % n], R[j + 1][(k + 1) % n], R[j + 1][k]], [(0, 1, 2, 3)])
    add('hole', R[3], [tuple(range(n))])
    for k, l, w in ((4, .3, .6), (7, .42, .5), (8, .7, .8), (10, .5, .5), (13, .2, .6)):  # rags hanging from its left lip
        a, b = M[k], M[(k + 1) % n].lerp(M[k], 1 - w); c = (a + b) / 2; c = c.lerp(T, l) + Vector((.5, -.5, -1.2 * l)); add('cocoon_d', [a + Vector((0, -.2, 0)), b + Vector((0, -.2, 0)), c], [(0, 1, 2)])
    for i, j in ((3, 15), (19, 16)):  # threads across it
        tube('silk', [M[i], (M[i] + M[j]) / 2 + Vector((0, .8, -.5)), M[j]], .07, 3, caps=False)
    # a little moss behind the lower half + rocks of the wall round it
    for k in range(18):
        a = 2 * pi * k / 18 + q.uniform(-.1, .1); d = q.uniform(.42, .85); x, z = math.cos(a) * 21 * d, 14.5 + math.sin(a) * 13 * d
        if math.hypot(x - T.x + 1, z - T.z) < 9:
            continue
        r = q.uniform(.22, .5); ball('back', (x + q.uniform(-2.4, 2.4), 8.6 + q.random() - 3 * d, z + q.uniform(-1.8, 1.8)), (r, .3, r * .8), 5, 2)
        if k % 2:
            rock('moss_d', (x * 1.1, 10.5 - 3 * d, z), (3.4, 1.4, 2.4), 200 + k, 10)
    for k in range(9):
        x = -26 + k * 6.5; rock('rock_d' if k % 2 else 'rock', (x, 2.4, -.6), (4.4, 3.4, 3 + 2.6 * (abs(x) > 18)), 130 + k, 13, 'moss_d' if k % 3 == 0 else None)
    for s in (-1, 1):
        rock('rock', (s * 25.5, 4, 10), (4.6, 4, 9), 150 + s, 15); rock('rock_d', (s * 23, 5, 24), (5, 4, 6), 160 + s, 14)
        # the outer threads run on into these rocks and, slanting, into the ground (no upright thread beside a level one)
        for k, e in ((0 if s > 0 else 10, (25.5, 3.5, 12)), (1 if s > 0 else 9, (24.5, 4, 22)), (19 if s > 0 else 11, (25.5, 3, 5)), (18 if s > 0 else 12, (23, 1, -1))):
            tube('silk', [S[k], (s * e[0], e[1], e[2])], .12, 3, caps=False)
    # cocoons hanging from the web's own threads, eggs in a silk nest
    for x, z, sc in ((-16.5, 7.2, 1.7), (-11.5, 8.6, 1.15), (14, 9.5, 1.9), (18.4, 13.5, 1.2), (7, 16.5, 1.0)):
        h = min((P(j, t) for j in range(n) for t in (.2, .3, .4, .5, .6, .7, .8, .9)), key=lambda p: abs(p.x - x) * 1.6 + abs(p.z - (z + 2.3 * sc + 3)))
        cocoon((x, h.y - 2.2, z), sc, int(x * 7)); tube('silk', [(x, h.y - 2.2, z + 2.3 * sc), h], .09, 3)
    for k in range(17):
        a = k * 2.4; d = .8 * math.sqrt(k); r = q.uniform(.8, 1.5)
        ball('egg' if k % 3 else 'cocoon', (math.cos(a) * d * 1.7, -5 + math.sin(a) * d * .9, .5 + max(0, 1.9 - d * .55)), (r * .86, r * .86, r), 6, 4)
    lathe('cocoon_d', [(8.4, -.3), (6.6, .6), (4.6, .9)], 14, at(0, -5, 0, s=(1, .6, 1)), wob=.06, seed=2)
    bones((-9, -6.5, 0), 5, 2, 2); skull((9.5, -7, 0), 1.3, 20); skull((11.4, -6.4, 0), 1, -30)


def cocoons():
    """a cluster of cocoons and torn veils under the ceiling (origin = the ceiling)"""
    q = random.Random(21)
    for x, y, z, s in ((-3.4, 0, -10, 1.5), (1.6, 1.6, -7, 1.9), (4.8, -1.4, -11.5, 1.2), (-6.6, 1.6, -6.4, 1.1)):
        cocoon((x, y, z), s, int(x * 9), 1.5)
    for k in range(5):
        a = k * 1.25; x, y = math.cos(a) * 9, math.sin(a) * 5
        tube('silk', [(x, y, .6), (x * .35, y * .35, -3.5 - k % 2), (-x * .8, -y * .8, .6)], .08, 3, caps=False)
    for x0, x1, y0, y1, L in ((-9, 0, 1, -1, 6), (0, 8.6, -1.5, 1, 7.5), (-5, 4, 3, 2.6, 5)):
        sheet('veil', lambda u, v: (x0 + (x1 - x0) * (u * (1 - v * .3) + .15 * v), y0 + (y1 - y0) * u, .5 - v * L * (.35 + .65 * abs(math.sin(u * 5 + x0)))), 7, 2)


def totem(c, H, w, seed, M=None):
    q = at(*c); q = M @ q if M else q; r = random.Random(seed)
    tube('bark', [(0, 0, -2), (0, 0, H * .5), (0, .2, H)], [w * .56, w * .5, w * .52], 8, smooth=False, M=q)
    n = 2
    for i in range(n):
        z = H * (.3 + .42 * i); s = w * (.72 + .16 * i); F = q @ at(0, -w * .38, z)
        hull('plank', [(x * s, y, zz * s) for x, zz in ((-.8, 1.1), (.8, 1.1), (1, .3), (.7, -.9), (-.7, -.9), (-1, .3)) for y in (-.5, .5)], F)
        box('bark_d', (0, -.6, .72 * s), (1.9 * s, .8, .4 * s), F); hull('bark', [(-.18 * s, -.5, .5 * s), (.18 * s, -.5, .5 * s), (-.34 * s, -.5, -.2 * s), (.34 * s, -.5, -.2 * s), (0, -1.3, -.15 * s)], F)
        for k in (-1, 1):
            add('rune', [(k * .22 * s, -.56, .32 * s), (k * .72 * s, -.56, .46 * s), (k * .6 * s, -.56, .12 * s)], [(0, 1, 2) if k < 0 else (2, 1, 0)], False, F)
        box('hole', (0, -.5, -.52 * s), (1.05 * s, .14, .42 * s), F)
        for row, (z0, g) in enumerate(((-.33, -1), (-.71, 1))):  # crooked teeth: long, short, broken off, some missing
            x = -.48
            while x < .4:
                tw = r.uniform(.1, .22); h = r.uniform(.14, .4) * (1 - .3 * row); lean = r.uniform(-.06, .06); f = r.random()
                if f > .2:
                    tip = [(x + tw / 2 + lean, z0 + g * h)] if f > .45 else [(x + tw * .15, z0 + g * h * .55), (x + tw * .8, z0 + g * h * .3)]
                    hull('bone', [(a * s, y, b * s) for a, b in [(x, z0), (x + tw, z0)] + tip for y in (-.6 - .1 * row, -.72 - .1 * row)], F)
                x += tw + r.uniform(.02, .1)
        for k in (-1, 1):  # horns, ears
            tube('bone' if i else 'plank', [(k * .8 * s, 0, .7 * s), (k * 1.6 * s, 0, .95 * s), (k * 1.9 * s, 0, 1.8 * s)], [.26 * s, .2 * s, .03], 5, M=F)
    skull((0, 0, H), w * .5, 0, q)
    for k in range(3):
        tube('rope', [(math.cos(a) * w * .6, math.sin(a) * w * .6, H * .53 + k * .3) for a in [2 * pi * i / 8 for i in range(9)]], .13, 3, M=q, caps=False)


def shaman_mark(kind, M, back=False):
    """the shamans' own signs, no script: 0 tusk, 1 eye, 2 spiral, 3 rhomb in a rhomb"""
    def line(pts, r=.12, close=False):
        pts = [(x, 0, z) for x, z in pts]; tube('rune', pts + pts[:1] if close else pts, r, 3, M=M)
    if kind == 0:
        L = [(-.8, .75), (-.72, .1), (-.4, -.6), (.75, -1.25)]; R = [(.45, .75), (.36, .3), (.3, -.25), (.75, -1.25)]  # one filled, curved tusk
        for y, flip in ((-.1, False), (.1, True)):
            add('rune', [(x, y, z) for x, z in L + R], [f if not flip else tuple(reversed(f)) for f in ((0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 6))], False, M)
        line([(-1, 1.05), (-.2, 1.2), (.65, 1.05)], .15)
    elif kind == 1:
        n = 7; line([(-1 + 2 * i / n, .58 * math.sin(pi * i / n)) for i in range(n + 1)]); line([(-1 + 2 * i / n, -.58 * math.sin(pi * i / n)) for i in range(n + 1)])
        ball('rune', (0, 0, 0), (.26, .12, .34), 6, 3, M)
    elif kind == 2:
        line([(math.cos(a) * r, math.sin(a) * r) for a, r in ((i * .62, .1 + i * .052) for i in range(20))])
    else:
        line([(0, 1.2), (.75, 0), (0, -1.2), (-.75, 0)], close=True); line([(0, .5), (.3, 0), (0, -.5), (-.3, 0)], close=True)


def shrine():
    """the shamans' shrine: standing stones with glowing marks round a green fire, three totems behind (44 x 26)"""
    q = random.Random(8)
    cyl('rock_d', (0, 0, -3), 9.6, 3.35, 14, 9)
    for k in range(9):  # an open horseshoe towards the room
        a = math.radians(-52 + k * 35.5); x, y = math.cos(a) * 13, math.sin(a) * 10; H = q.uniform(7, 10.5) * (.75 + .3 * max(0, math.sin(a)))
        M = at(x, y, 0, rz=math.degrees(a) + 90, rx=q.uniform(-6, 6), ry=q.uniform(-6, 6))
        b = [(sx * 1.7, sy * .9, -2.5) for sx in (-1, 1) for sy in (-1, 1)]
        hull('rock_l' if k % 3 == 0 else 'rock', b + [(sx * q.uniform(1.4, 1.9), sy * .85, H * q.uniform(.6, .75)) for sx in (-1, 1) for sy in (-1, 1)] + [(sx * q.uniform(.5, 1.1), sy * .6, H * q.uniform(.92, 1.04)) for sx in (-1, 1) for sy in (-1, 1)], M)
        rock('moss' if k % 2 else 'moss_d', (0, 0, 0), (2.7, 2, 1.1), 300 + k, 11, M=M)
        for side in (-1.06, 1.06) if k not in (3, 4, 5) else (1.06,):  # none towards the wall
            shaman_mark((2, 1, 0, 3, 0, 1, 2, 3, 0)[k], M @ at(0, side, H * .5), side > 0)
    for k in range(16):  # ring of small stones, the fire on a stepped hearth
        a = 2 * pi * k / 16; rock('rock_l' if k % 2 else 'rock', (math.cos(a) * 5.2, math.sin(a) * 4.4, .4), (.95, .8, .7), 330 + k, 8)
    lathe('rock', [(3.8, .2), (3.4, 1.3), (2.5, 1.4), (2.1, 2.5), (1.2, 2.2), (.1, 2.1)], 9, None, False)
    flame((0, 0, 2.1), 3, True, seed=4)
    totem((0, 12, 0), 21, 4, 1); totem((-12.5, 10.5, 0), 15.5, 3.2, 2); totem((12.5, 10.5, 0), 16.5, 3.2, 3)
    for s in (-1, 1):  # strings of charms between the totems
        a, b = Vector((0, 10.8, 16)), Vector((s * 12.5, 9.6, 12)); pts = [a + (b - a) * t + Vector((0, 0, -3 * math.sin(t * pi))) for t in [i / 7 for i in range(8)]]
        tube('rope', pts, .09, 3)
        for i in range(1, 7):
            p = pts[i]
            if i % 2:
                skull((p.x, p.y, p.z - 1.5), .85, 0)
            else:
                sheet('red', lambda u, v: (p.x + (u - .5) * 1.1 * (1 - .5 * v), p.y, p.z - v * 2.4), 1, 2)
    for k in range(7):
        skull((-5.4 + (k % 4) * 1.3 + (k // 4) * .6, -7.8 + (k % 2) * .4, .1 + (k // 4) * 1.2), 1.15, k * 23 - 60)
    for k, (x, y) in enumerate(((4.4, -7.8), (5.4, -7.2), (3.4, -8.3))):
        cyl('bone', (x, y, .2), .28, .8 + k * .3, 6)
    for k in range(5):
        fern((-18 + k * 9, 5 if k % 2 else 7.5, 0), 2.6, 50 + k, up_=True)


def lantern_at(p, s=1, M=None):
    """a goblin lantern: iron cage, warm glass; p = the ring at its top"""
    q = at(*p, s=s); q = M @ q if M else q
    cyl('lamp', (0, 0, -1.65), .42, 1.1, 6, .36, q); cyl('iron', (0, 0, -.6), .62, .42, 6, .1, q); cyl('iron', (0, 0, -1.85), .5, .24, 6, .56, q)
    for k in range(3):
        a = 2 * pi * k / 3; box('iron', (math.cos(a) * .46, math.sin(a) * .46, -1.1), (.09, .09, 1.1), q)
    tube('iron', [(math.cos(a) * .2, 0, math.sin(a) * .2 - .1) for a in [2 * pi * i / 6 for i in range(7)]], .05, 3, M=q, caps=False)


def pack(c, s=1, rz=0):
    q = at(*c, rz=rz, rx=-10, s=s)
    rock('hide', (0, 0, 1), (1.1, .8, 1.15), 5, 12, M=q); tube('drum', [(-1.15, 0, 2.25), (1.15, 0, 2.25)], .42, 7, M=q)
    box('hide_d', (0, -.72, 1.1), (1.1, .3, .8), q); tube('stake', [(-1.0, .3, .2), (-1.2, .5, 3.4)], .1, 4, M=q)


def lantern():
    """left behind: a lantern on a bent crook, a pack and a bundle by it (6 wide)"""
    rock('stake', (0, 0, -.2), (.9, .8, .6), 2, 10)
    tube('stake', [(0, 0, -1.5), (.1, 0, 2.4), (-.15, 0, 5.2), (-.9, -.1, 6.5), (-2, -.2, 6.7), (-2.5, -.2, 6.2)], [.3, .26, .22, .18, .14, .1], 6)
    lantern_at((-2.4, -.2, 6.1), 1.25)
    pack((1.6, -.2, 0), 1, 20); tube('drum', [(-2.6, -1.2, .4), (-.6, -1.7, .4)], .42, 7)


def bowls():
    """three clay oil bowls with small warm flames on flat stones (5 wide)"""
    for k, (x, y, h, r) in enumerate(((0, .4, 1.9, .8), (-1.7, -.5, .9, .62), (1.5, -.7, .5, .55))):
        rock('rock_l', (x, y, h * .3), (r * 1.5, r * 1.3, h * .7 + .35), 20 + k, 12); z = h + .3
        lathe('stake', [(r * .5, z - .1), (r, z + .32), (r * 1.05, z + .5), (r * .85, z + .42), (.05, z + .3)], 9, at(x, y, 0), False)
        flame((x, y, z + .35), .42 + .1 * (k == 0), seed=k + 3)


def scouts():
    """goblin scouts by the lake: a lean-to of patched hide, a small fire, bedroll, packs, spears, a lantern (18 wide)"""
    for x in (-7.2, .4):  # the lean-to: two forked posts, a ridge, hide down to the ground behind
        tube('stake', [(x, 0, -1), (x + .2, .2, 5.6)], [.3, .22], 5)
    tube('stake', [(-8.4, .2, 5.5), (1.8, .2, 5.7)], .2, 5)
    tear = [.0, .5, .1, .8, .2, .6, 0]
    sheet('hide_g', lambda u, v: (-8 + 9.2 * u, -.4 + 5.6 * v, 5.75 - 5.9 * v ** .85 - .45 * math.sin(u * pi * 2) ** 2 * math.sin(v * pi) - (tear[int(round(u * 6))] if v < .01 else 0)), 6, 4, smooth=False, off=.14)
    for u, v, w, m in ((.2, .3, .16, 'hide'), (.62, .5, .2, 'red'), (.42, .15, .12, 'hide')):
        sheet(m, lambda a, b: (-8 + 9.2 * (u + a * w), -.4 + 5.6 * (v + b * .2) - .12, 5.75 - 5.9 * (v + b * .2) ** .85 + .12), 2, 2, both=False)
    rock('hide', (-4, 1.4, .15), (3, 1.5, .5), 3, 12); tube('red', [(-6.6, .6, .7), (-6.4, 2.3, .7)], .55, 7)
    campfire((4.2, -2.4, 0), 1, seed=8)
    tube('bark', [(.4, -4.0, .5), (2, -5.6, .5)], .5, 6); tube('bark', [(7.4, -4, .5), (8, -1.4, .5)], .5, 6)
    for k in range(3):  # spears laid against the lean-to, no taller than it by much (upright they drew a post under the slab of the arch)
        f = Vector((-10.6 - .5 * k, -.6 + .8 * k, 0)); e = Vector((-7.4 + .3 * k, .3 + .2 * k, 5.9 + .3 * k)); d = (e - f).normalized(); tube('stake', [f, e], .13, 4); tube('iron', [e, e + d * .6, e + d * 1.6], [.1, .34, .02], 4, smooth=False)
    shield((6.2, 2.2, 1.4), 1.5, -18, 8); pack((2.4, 2, 0), 1, -15); lantern_at((-3.2, -.2, 5.5), 1.1)
    skull((-8.8, -1.6, 0), 1.1, -30); bones((3, -5.2, 0), 3, 4, 1)


def amulet():
    """the frost amulet (secret W21): a pale blue drop on a cord, laid on a low stone in torn silk"""
    rock('rock_l', (0, 0, .1), (1.7, 1.3, .8), 4, 13); lathe('moss', [(1.9, .05), (1.2, .85), (.3, .98)], 9, None, wob=.16, seed=3)
    tube('rope', [(-.35, -.2, 1.05), (-.75, .35, 1.02), (-.2, .75, 1.05), (.55, .5, 1.03), (.35, -.2, 1.06)], .06, 4)
    F = at(0, -.35, 1.12, rx=-70)
    hull('frost', [(0, 0, .5), (-.32, 0, .05), (.32, 0, .05), (0, 0, -.42), (0, -.14, .05), (0, .1, .05)], F)
    for k in (-1, 1):
        tube('rope', [(k * .1, 0, .55), (k * .46, 0, .06), (0, 0, -.52)], .05, 4, M=F)


def mouth():
    """the way out: two old roots grow up over it and knot under the vault, boulders in moss at their feet, one great mushroom to the right;
    behind it the Meadows' waterfall comes down in uneven threads. Free in the middle: 27 wide, 19 high (62 wide, 28 high)"""
    q = random.Random(101)
    # the roots: each a thick one with two thinner that wind round it
    L = [(-24, 1, -2), (-20.5, 0, 4), (-17.2, -1, 10), (-16.4, -.5, 16), (-12.5, 0, 21.6), (-5, .4, 24.4), (4, 1, 25.2), (13, 1.5, 28.5)]
    R = [(19.5, 3, -2), (17.6, 2, 5), (18.4, 1.6, 11), (16.6, 1.4, 17), (12, 1.2, 21.8), (4.5, .6, 23.6), (-4.6, 1.4, 25.8), (-12, 2, 29.5)]
    tube('bark', L, [4.4, 3.2, 2.5, 2.2, 2.1, 1.8, 1.5, 1.2], 7, False, caps=False); tube('bark', R, [3.8, 2.9, 2.3, 2, 1.8, 1.6, 1.3, 1], 7, False, caps=False)
    for k, (P, a0, r0) in enumerate(((L, 0, 3), (L, 2.6, 2.6), (R, 1, 2.7))):  # they part from the trunk, wind round it and end in the vault
        pts = [Vector(p) + Vector((math.cos(a0 + i * .85), math.sin(a0 + i * .85) * .9, .25 * math.sin(i))) * (r0 * (1.5 - .13 * i) if i else r0 * 2.1) for i, p in enumerate(P[:7])]
        tube('bark', pts + [Vector((pts[-1].x + (-6, 5, 3)[k], 2, 29.5))], [1.3, 1.05, .9, .8, .75, .65, .55, .4], 4, False, caps=False)
    for x0, x1, y, z in ((-23, -33, -3, 1.2), (-21.5, -26.5, -7.5, 1.4), (-18.5, -17.5, -7, 1), (17.5, 15.6, -5.5, 1)):  # feet over the ground
        tube('bark', [((x0 * 2 + -20 * (x0 < 0) + 18 * (x0 > 0)) / 3, y * .2, 3.6), (x0, y * .5, 1.9), ((x0 + x1) / 2, y * .8, z * .7), (x1, y, -.7)], [1.5, 1.2, .8, .2], 5, False, caps=False)
    # boulders of three sizes, lying on one another; moss on the upper ones
    for k, (x, y, z, s) in enumerate(((-30, 4, 2.4, 6.4), (-25.5, 6, 10, 4.6), (-32, 5, 11.5, 3.6), (-20.4, -4.8, .3, 2.6), (-28.6, -3.6, .4, 2.9), (26.5, 6, 3, 6.6), (22.8, 6.5, 11.4, 4.4), (33, 4.4, 1.4, 4.4), (15.4, -3.4, .2, 2), (-16.2, -7.6, 0, 1.2))):
        rock('rock', (x, y, z), (s * q.uniform(1, 1.2), s * .9, s * q.uniform(.85, 1)), 900 + k, 12, 'moss' if k % 3 != 2 else None)
    # the great mushroom, of the goblins' house's family
    P = lambda t: Vector((25.5 + 2.2 * math.sin(t * 2.4), -5 - 1.6 * t, 17 * t)); n = 9; vs = []
    for i, (t, r) in enumerate(((-.07, 4), (.03, 3.5), (.16, 2.7), (.4, 2.1), (.7, 1.9), (1.02, 2.3))):
        c = P(t); vs += [(c.x + math.cos(2 * pi * j / n) * r * q.uniform(.92, 1.08), c.y + math.sin(2 * pi * j / n) * r * q.uniform(.92, 1.08), c.z) for j in range(n)]
    for i in range(5):
        for j in range(n):
            k = (j + 1) % n; add('moss' if i < (1, 2, 1, 3, 1, 2, 2, 1, 3)[j] else 'hem_o', vs, [(i * n + j, i * n + k, (i + 1) * n + k, (i + 1) * n + j)])
    c = P(1); old_cap(at(c.x + .4, c.y, 17.4, rx=-7, ry=5), 11.5, 14, 12)
    lathe('hem_o', [(3.9, -1.3), (3.3, .1), (1.9, .9)], 9, at(P(.76).x, P(.76).y, P(.76).z), False, .14, 5)
    for x, y, h, r in ((19.6, -8.4, 5, 2), (31.8, -6.4, 7.4, 2.9)):  # its young
        tube('hem_o', [(x, y, -.6), (x + .2, y - .1, h * .5), (x + .3, y - .3, h)], [r * .42, r * .27, r * .24], 6, caps=False)
        lathe('cap_o', [(r * .2, -.1 * r), (r * .98, -.34 * r), (r * 1.04, -.2 * r), (r * .8, .3 * r), (r * .4, .58 * r), (.02, .66 * r)], 9, at(x + .3, y - .3, h, rx=-6), False, .05, int(h))
    for x, z, R_, rz in ((-18.8, 7.2, 2.6, -14), (-17.4, 12.4, 2, 10), (17.6, 9.6, 1.9, 8)):  # shelves on the roots
        bracket(at(x, -1.7, z, rz=rz), R_, int(z * 3), 'hem_o', 5)
    # moss from the knot, longer to the sides so the way stays open; ferns
    for k in range(15):
        x = -15.6 + k * 2.1 + q.uniform(-.7, .7); beard('moss', x, -1.6 - q.random(), 23.8 - abs(x + 1) * .13 + q.uniform(-.3, .8), 1.4 + abs(x + 1) * .42 * q.uniform(.5, 1.3) + q.uniform(0, 1.4), q.uniform(.35, .75), q.uniform(-.4, .4), 4, front=True)
    for k, (x, y) in enumerate(((-23.6, -8.2), (-33, -3.4), (21.6, -10), (30, -9.4))):
        fern((x, y, 0), q.uniform(3, 4.2), 930 + k, 6, up_=True)
    # the water: a lip of rock under the knot, uneven threads that narrow and part, foam where they fall
    for k, (x, s) in enumerate(((-9, 3.4), (-1.5, 4), (7, 3.6))):
        rock('rock', (x, 6.5, 24.4 + (k % 2) * .8), (s * 1.5, 3, 2.2), 950 + k, 11, 'moss')
    for x, w, m, y, top in ((-10.6, .85, 'run', 2, 23), (-7.4, 2.1, 'run', 3, 24), (-3.6, .35, 'mid', 4.8, 23), (3.2, 1.2, 'run', 4.2, 24), (6.2, .4, 'mid', 4.6, 23.4), (10.6, .7, 'run', 4.4, 23)):
        # threads of even width that bend a little; none ends in a point (a row of points under the arch drew teeth)
        sheet(m, lambda u, v: (x + (u * 2 - 1) * w * (1 + .3 * v + .22 * noise.noise((v * 6, x, u * 2))) + .5 * math.sin(v * 4 + x), y - 1.6 * math.sin(min(1, v * 4) * pi / 2) + .5 * abs(u * 2 - 1), top - (top + 1.4) * v), 2 if w > 1 else 1, 6, both=False, flip=True)
    for x, y, z, r in ((-7.4, 1, 1, 2), (3.2, 2, 0, 1.6), (-10.9, -.2, .9, 1.3), (10.6, 2.2, 0, 1.1), (-3.8, 2.4, 0, .9), (6.4, 2.4, 0, .9)):
        # a splash where each one meets the ground (it climbs to the left)
        ball('run', (x, y, z), (r * 1.35, r * .9, r * .6), 6, 2); ball('run', (x + r, y - r * .7, z - .1), (r * .6, r * .5, r * .3), 5, 2)


def watch():
    """the goblins' guard post by the way in: a log blockhouse with a lit door, an open watch room under a wide roof of hides, a palisade that
    runs on along the wall with lanterns between its high posts, a target, spears, a cooking fire (56 wide, 27 high)"""
    q = random.Random(57); X, Y = -10, 1.5

    def log(m, x, y, z0, z1, r, n=6, lean=0):
        """an upright sharpened log"""
        tube(m, [(x, y, z0), (x + lean * .6, y, z1 - r * 2.4), (x + lean, y, z1)], [r * 1.06, r, .05], n, False, caps=False)
    # the blockhouse: corner posts, a front of broad logs with the door in it, plank sides
    for sx in (-1, 1):
        for sy in (-1,):
            tube('stake', [(X + sx * 7, Y + sy * 5, -2), (X + sx * 6.3, Y + sy * 4.6, 10), (X + sx * 6, Y + sy * 4.4, 19.4)], [.95, .8, .62], 6, False)
        for k in range(3):
            box('bark_d' if k % 2 else 'stake', (X + sx * 6.5, Y, 1.6 + k * 3.2), (.9, 9.4, 3.1), rot=(q.uniform(-1.5, 1.5), 0, 0))
    for k in range(8):
        x = X - 5.5 + k * 1.57; door = 2 <= k <= 4
        z0 = 7.4 if door else -1; tube('stake' if k % 3 else 'bark_d', [(x, Y - 4.7, z0), (x + q.uniform(-.12, .12), Y - 4.5, 10.3)], .86, 6, False)
    dx = X - .8; hull('lamp', [(dx + x, Y - 4.4 + d, z) for x, z in ((-2.5, 0), (2.5, 0), (2.4, 5.6), (1.2, 7.4), (-1.2, 7.4), (-2.4, 5.6)) for d in (0, .8)])
    tube('bark_d', [(dx - 2.7, Y - 5.4, -.6), (dx - 2.7, Y - 5.4, 5.6), (dx - 1.3, Y - 5.6, 7.6), (dx + 1.4, Y - 5.6, 7.7), (dx + 2.7, Y - 5.4, 5.6), (dx + 2.8, Y - 5.4, -.6)], .5, 5, False, caps=False)
    sheet('hide', lambda u, v: (dx - 2.5 + 2.5 * u * (1 - .35 * v), Y - 5.6 - .3 * math.sin(u * 8), 7.4 - 6 * v - .7 * math.sin(u * 7) * v), 4, 2, off=.15)  # the hide drawn half aside
    # the watch room: a floor on joists that stand out to the front, a breast wall of uneven boards with a cloth over it, dark back, a lamp
    for k in range(5):
        tube('bark_d', [(X - 6.4 + k * 3.2, Y - 8, 10.2), (X - 6.4 + k * 3.2, Y + 4, 10.4)], .52, 5, False)
    box('stake', (X, Y - 1.2, 11), (16, 12.4, .7))
    for k in range(10):
        h = q.uniform(3.2, 4.4); box('stake' if k % 3 else 'bark_d', (X - 7.1 + k * 1.58, Y - 7.1, 11 + h / 2), (1.48, .4, h), rot=(0, q.uniform(-2, 2), 0))
    for sx in (-1, 1):
        box('bark_d', (X + sx * 7.7, Y - 1.2, 12.8), (.4, 11.6, 3.2))
    box('bark_d', (X, Y + 4, 15), (13, .5, 8.5))
    sheet('red', lambda u, v: (X + .6 + u * 5.6, Y - 7.5 - .25 * math.sin(u * 11 + v * 2) - .2 * math.sin(v * 3), 15.2 - v * (3 + (0, .7, .2, .8, .1, .5, -.2)[round(u * 6)])), 6, 3, off=.12)
    lamp_on((X - 1.4, Y - 3.6, 18.6), 1.8); tube('bark_d', [(X - 1.4, Y - 3.6, 18.4), (X - 1.4, Y - 3.4, 21)], .14, 3, caps=False)
    for sx in (-1, 1):  # the front posts of the roof
        tube('stake', [(X + sx * 7.2, Y - 7, 10.6), (X + sx * 6.6, Y - 6.4, 20)], .5, 5, False)
    # a wide hipped roof of hides in two torn layers, dark under it
    n = 14
    for j, (z, r0, r1, h, m) in enumerate(((17.6, 11.8, 5.6, 5, 'stake'), (21.2, 7.8, .5, 5.4, 'hide'))):
        rim = [(X + math.copysign(abs(math.cos(a)) ** .7, math.cos(a)) * r0 * w, Y - 1.2 + math.copysign(abs(math.sin(a)) ** .7, math.sin(a)) * r0 * .82 * w, z - (q.uniform(0, 1.3) if i % 2 else 0)) for i in range(n) for a, w in ((2 * pi * i / n, q.uniform(.95, 1.05)),)]
        up = [(X + (x - X) * r1 / r0, Y - 1.2 + (y - Y + 1.2) * r1 / r0, z + h + q.uniform(-.2, .2)) for x, y, _ in rim]
        fs = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
        for g, mm in ((0, m), (1, 'hide' if j == 0 else 'hide_g')):
            add(mm, rim + up, [f for i, f in enumerate(fs) if (i * 5 % 7 < 3) == bool(g)])
        add('hide', up, [tuple(range(n))]); add('bark_d', rim, [tuple(reversed(range(n)))])
    # the ladder at its right side
    for s_ in (-1, 1):
        tube('bark_d', [(X + 9.6 + s_ * 1.1, Y - 8.6, -.6), (X + 8.9 + s_ * .9, Y - 4.6, 13.4)], .28, 4, False, caps=False)
    for k in range(8):
        t = .08 + k * .115; tube('stake', [(X + 9.6 - .7 * t + s_ * 1.4, Y - 8.6 + 4 * t, -.6 + 14 * t) for s_ in (-1, 1)], .2, 3, False, caps=False)
    # the palisade, bent like the wall; three high posts carry a cord of lanterns from the roof on
    py = lambda x: 5.5 - 8.5 * max(0, x / 30) ** 2.2
    for k in range(20):
        x = 1.2 + k * 1.46; high = k in (6, 13, 19)
        log('bark_d' if k % 4 == 1 else 'stake', x + q.uniform(-.15, .15), py(x) + q.uniform(-.3, .3), -2.5, 17 if high else q.uniform(9.4, 12.6), .95 if high else .78, 5, q.uniform(-.6, .6))
    for z in (3.4, 7.8):
        tube('bark_d', [(x, py(x) - 1, z + .3 * math.sin(x)) for x in (1, 8, 15, 22, 29)], .34, 4, False)
    ps = [Vector((X + 7.4, Y - 6, 18.4))] + [Vector((1.2 + k * 1.46, py(1.2 + k * 1.46), 15.4)) for k in (6, 13, 19)]
    for a, b in zip(ps, ps[1:]):
        pts = [a + (b - a) * (i / 6) + Vector((0, -.4, -2.2 * math.sin(pi * i / 6))) for i in range(7)]; tube('hide', pts, .12, 3, False, caps=False); lamp_on(pts[3], 1.35)
    # work: a target of straw with arrows, a hide pegged out to dry, spears, stores, the fire with its seats
    T = at(21.6, -1.6, 4.4, rx=-14, rz=-20); cyl('hide', (0, .6, 0), 3.5, 1.2, 13, M=T, rot=(90, 0, 0)); cyl('red', (0, -.55, 0), 2.3, .12, 11, M=T, rot=(90, 0, 0)); cyl('hide', (0, -.62, 0), 1.1, .12, 9, M=T, rot=(90, 0, 0))
    for x in (-2, 2):
        tube('stake', [(x * .75, 1, 3), (x * 1.5, 1.6 + abs(x) * .2, -5.4)], .3, 4, M=T)
    for x, z, a in ((.4, .5, 8), (-1.5, -.9, -12), (1.2, 1.9, 5)):
        tube('stake', [(x, -.5, z), (x + a * .03, -3.1, z + .5)], .1, 3, False, T); add('red', [(x + a * .02, -2.3, z + .35), (x + a * .03, -3.3, z + 1), (x + a * .03, -3.3, z + .1)], [(0, 1, 2)], False, T)
    sheet('hide_g', lambda u, v: (9 + (u - .5) * (6.6 - 1.6 * math.sin(v * pi) + (1.2 if v in (0, 1) else 0)), py(9) - 1.5 - .2 * math.sin(u * 5), 9.6 - 6.4 * v + .7 * math.sin(u * pi) * (1 if v < .5 else -1)), 4, 3, off=.12)
    for k, x in enumerate((-18.6, -17.7, -19.4)):
        e = Vector((x + 1.4, Y - 4.8, 10.6 + k * .7)); f = Vector((x, Y - 8, 0)); d = (e - f).normalized(); tube('stake', [f, e], .17, 4, False); tube('iron', [e, e + d * .7, e + d * 2.1], [.12, .42, .02], 4, False)
    shield((X + 5, Y - 6.3, 1.7), 1.8, -16, 6, m='hide_g')
    for x, y, h in ((-17.6, -4.6, 3.6), (-15.2, -6, 2.8)):
        lathe('stake', [(1.1, 0), (1.45, h * .5), (1.1, h), (.01, h)], 8, at(x, y, 0), False); lathe('iron', [(1.36, h * .3), (1.42, h * .4)], 8, at(x, y, 0), False)
    campfire((0, 0, 0), .69, seed=6, M=at(8.4, -6.6, 0, s=1.9))
    lathe('iron', [(.3, 2.9), (1.1, 3.2), (1.4, 4), (1.15, 4.7), (.05, 4.5)], 8, at(8.4, -6.6, .4)); tube('iron', [(5.4, -6.2, -.4), (6, -6.3, 5), (8.4, -6.6, 5.7), (10.8, -6.8, 5), (11.4, -6.9, -.4)], .17, 4, False, caps=False); tube('iron', [(8.4, -6.6, 5.6), (8.4, -6.6, 4.8)], .08, 3, False)
    tube('bark_d', [(12.6, -9, .6), (14.4, -5.6, .6)], .65, 6, False); tube('bark_d', [(3, -9.6, .6), (3.2, -5.6, .6)], .6, 6, False)


def lair():
    """a hunting spider's larder: no wheel this time but a tunnel of silk that runs back into the rock from the ground; its skirts are pulled out
    to the vault, the walls and the floor; the prey hangs and lies before it (66 wide, 27 high)"""
    q = random.Random(63); n = 17; X = 7; lip, out = [], []
    for k in range(n + 1):  # from the right foot over the crown to the left foot; the arch leans, its foot is broad
        a = pi * k / n; c, s = math.cos(a), math.sin(a)
        lip.append(Vector((X - 1.6 * s + c * 9.6 * q.uniform(.86, 1.12), .6 - 1.6 * abs(c), 12.6 * s ** .75 * q.uniform(.84, 1.1) - .3)))
        # every second point is pulled far out and holds on the rock, the next hangs back between two threads
        g = 1 if k % 2 == 0 else .62; w = 38 if c < 0 else 24
        out.append(lip[k].lerp(Vector((X + c * w, 2.6 - 8 * c * c, 24.5 * s ** .8 - .4 + 3 * abs(math.sin(3 * a)))), g))
    P = lambda k, d: lip[k].lerp(out[k], d) + Vector((0, 3 * d * (1 - d), 0)); ds = (0, .15, .42, .74)
    for k in range(n + 1):
        for i in range(3 if k < n else 0):
            if i == 2 and k * 7 % 5 == 0:
                continue
            f = [P(k, ds[i]), P(k + 1, ds[i]), P(k + 1, ds[i + 1]), P(k, ds[i + 1])]; add('cocoon_d' if i == 0 and k % 4 != 1 else 'veil', f, [(3, 2, 1, 0)], True)
        e = out[k]; o = (e - lip[k]).normalized()
        tube('silk', [lip[k] - Vector((0, .1, 0)), P(k, .5) - Vector((0, .2, 0)), e] + ([e + o * 5 + Vector((0, 3, 0))] if k % 2 == 0 else []), [.17, .15, .19, .24][:4 if k % 2 == 0 else 3], 3, False, caps=False)
    for i, d in enumerate((.21, .46, .75, .97)):
        for k in range(n):
            if (k * 5 + i * 3) % (11 if i < 2 else 5) == 0:
                continue
            a, b = P(k, d) - Vector((0, .2, 0)), P(k + 1, d) - Vector((0, .2, 0)); m = (a + b) / 2; tube('silk', [a, m + (Vector((X, 0, 4)) - m).normalized() * .7, b], .11, 3, False, caps=False)
    # the tunnel: arches of silk, each darker and lower, that turn away to the right
    R = [lip]
    for dx, y, r in ((1, 4.6, .84), (3, 8, .68), (6, 10.5, .5)):
        R.append([Vector((X + dx + (p.x - X) * r, y + q.uniform(-.3, .3), p.z * r)) for p in lip])
    for j, m in enumerate(('cocoon_d', 'rock', 'hole')):
        for k in range(n):
            add('rock' if j == 0 and k % 6 == 1 else m, [R[j][k], R[j][k + 1], R[j + 1][k + 1], R[j + 1][k]], [(0, 1, 2, 3)])
    add('hole', R[3], [tuple(range(n + 1))])
    # its threshold: a tongue of trodden silk that runs out over the ground
    add('cocoon_d', [(X - 9, 8, .1), (X + 9.6, 8, .1), (X + 10.4, -1, .2), (X + 7.4, -6.4, .1), (X + 2.6, -5.4, .25), (X - 1.4, -8.6, .1), (X - 5.4, -5.8, .25), (X - 10.6, -7, .1), (X - 10.4, -1, .2)], [tuple(reversed(range(9)))])
    for k, (x, y, z, s) in enumerate(((-35, 4, 3, 6.4), (-26, 7, 1, 5), (34, 3, 3, 6.6), (27, 6, 13, 5.4), (20.5, 6.5, .6, 4.4), (-33, 5.5, 14, 5.2))):
        rock('rock', (x, y, z), (s * 1.1, s * .8, s), 970 + k, 12)
    # the larder: three hang from the skirt's own threads, a bear-sized one lies wrapped, a small one leans on it
    def prey(M, s, seed, L=1):
        lathe('cocoon_d', [(r * s, h * s * L) for r, h in ((.05, -2.1), (.6, -1.7), (1, -.6), (.96, .5), (.66, 1.5), (.05, 2.5))], 7, M, False, .07, seed)
        for k in range(3):
            h = -1.1 + k * .95; r = 1.05 - .17 * abs(h) ** 1.5; tube('silk', [M @ Vector((math.cos(a) * r * 1.05 * s, math.sin(a) * r * 1.05 * s, (h + .3 * math.sin(a + k * 1.7)) * s * L)) for a in [2 * pi * i / 7 for i in range(8)]], .14 * s ** .5, 3, False, caps=False)
    for x, z, s in ((-21, 9.5, 2.3), (-13.4, 12.6, 1.6), (22.4, 9.6, 1.9)):
        h = min((P(j, t) for j in range(n + 1) for t in (.4, .5, .6, .7, .8, .9)), key=lambda p: abs(p.x - x) * 1.6 + abs(p.z - (z + 2.5 * s + 1.5)))
        prey(at(x, h.y - 2.6, z, rz=x * 9, ry=4), s, int(x)); tube('silk', [(x, h.y - 2.6, z + 2.3 * s), h], .14, 3, False)
    prey(at(-16, -6.4, 2.7, rz=14, ry=84), 2.8, 5, 1.25); prey(at(-24.5, -5, 2.6, rz=30, ry=-16), 1.4, 8)
    for x0, y0, x1, y1 in ((-20.5, -7.6, -22.5, -10), (-11.6, -7.2, -9.8, -10.2)):  # it is tied down
        tube('silk', [(x0 * .5 - 8, -6.2, 5.4), (x0, y0, 2.4), (x1, y1, -.2)], .13, 3, False, caps=False)
    # eggs in a nest of silk to the right of the mouth
    lathe('cocoon_d', [(6, -.4), (4.8, .7), (3.2, 1)], 11, at(21.5, -5, 0, s=(1, .72, 1)), wob=.09, seed=2)
    for k in range(8):
        d = .95 * math.sqrt(k); r = q.uniform(.95, 1.45); ball('egg', (21.5 + math.cos(k * 2.4) * d * 1.4, -5 + math.sin(k * 2.4) * d, 1.1 + max(0, 1.4 - d * .6)), (r * .86, r * .86, r), 6, 3)


MODELS = {'mouth': mouth, 'watch': watch, 'lair': lair, 'elder': elder, 'home': home, 'verge': verge, 'scouts': scouts, 'lantern': lantern, 'bowls': bowls, 'amulet': amulet, 'shrooms2': lambda: shrooms(2), 'waterfall': waterfall, 'shrooms': shrooms, 'curtain': curtain, 'wall': wall, 'stars': stars, 'carpet': carpet, 'bearden': bearden,
          'camp': camp, 'web': web, 'cocoons': cocoons, 'shrine': shrine, 'avenue': avenue}


def lin(h):
    v = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return [c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4 for c in v]


def export(name):
    pre = f'cave_moss_{name}_01' if name != 'shrooms2' else 'cave_moss_shrooms_02'
    bpy.ops.wm.read_factory_settings(use_empty=True); G.clear(); NOW[0] = name; MODELS[name](); total = 0
    lo, hi = Vector((1e9,) * 3), Vector((-1e9,) * 3); big = 0
    for m, (V, F) in G.items():
        d = C[m]; me = bpy.data.meshes.new(pre); me.from_pydata(V, [], [f for f, _ in F]); me.validate()
        me.polygons.foreach_set('use_smooth', [F[i][1] if i < len(F) else False for i in range(len(me.polygons))]); 
        if any(s for _, s in F):  # one-sided pieces keep their winding, closed smooth ones are recalculated by the exporter
            me.update()
        mt = bpy.data.materials.new(m); mt.use_nodes = True; p = mt.node_tree.nodes['Principled BSDF']; col = (*lin(d[0]), 1)
        p.inputs['Base Color'].default_value = col; p.inputs['Roughness'].default_value = .35 if m == 'water' else .9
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
