"""Mosshollow Cave (meadows_cave), team models v01: python3 build.py [name,name]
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
    'fern': ('#4B8A4A', 'Fabric'), 'vine': ('#2F4A2C', 'Fabric'),
    'cap': ('#1E6A63', 'SmoothPlastic'), 'cap2': ('#2F8A74', 'SmoothPlastic'), 'stem': ('#93A890', 'Fabric'),
    'gill': ('#2FA98E', 'Neon', 1.5), 'spot': ('#7DE8C4', 'Neon', 1.5), 'worm': ('#6FE0D0', 'Neon', 2.0),
    'water': ('#58B4AC', 'SmoothPlastic', 0, 0.8), 'foam': ('#86C6BC', 'Neon', 1.5),
    'bark': ('#54412F', 'Wood'), 'bark_d': ('#33281F', 'Wood'), 'wood_l': ('#A8845A', 'Wood'),
    'straw': ('#8E7646', 'Fabric'), 'hole': ('#0C1110', 'SmoothPlastic'), 'comb': ('#C98A2B', 'SmoothPlastic'),
    'honey': ('#D98A22', 'Neon', 1.5), 'bone': ('#CFC6A8', 'SmoothPlastic'), 'fur': ('#4A3526', 'Fabric'),
    'plank': ('#5B442E', 'WoodPlanks'), 'stake': ('#6E5539', 'Wood'), 'rope': ('#A08C62', 'Fabric'),
    'hide': ('#8A6E4A', 'Fabric'), 'hide_d': ('#5F4A33', 'Fabric'), 'hide_g': ('#5B6A3A', 'Fabric'),
    'red': ('#8E2F25', 'Fabric'), 'red_d': ('#5E211D', 'Fabric'), 'iron': ('#2B2D30', 'Metal'),
    'drum': ('#C2A677', 'Fabric'), 'fire': ('#F0621C', 'Neon', 1.5), 'fire_l': ('#FFB347', 'Neon', 1.6),
    'lamp': ('#FFAE50', 'Neon', 2.0), 'gfire': ('#1FB457', 'Neon', 1.5), 'gfire_l': ('#8FF59A', 'Neon', 1.6),
    'rune': ('#46C878', 'Neon', 1.5),
    'silk': ('#C4D2CA', 'Fabric'), 'veil': ('#A9C4BC', 'SmoothPlastic', 0, 0.28), 'cocoon': ('#B4BFB4', 'Fabric'),
    'cocoon_d': ('#8A968C', 'Fabric'), 'egg': ('#A5C98A', 'Neon', 1.5), 'back': ('#1F7F66', 'Neon', 1.5),
    'gskin': ('#5D7F38', 'SmoothPlastic'),
}
G = {}


def add(m, vs, fs, smooth=False, M=None):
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


def fern(c, s, seed, n=7, m='fern', M=None):
    q = random.Random(seed)
    for k in range(n):
        a = 2 * pi * k / n + q.uniform(-.3, .3); L = s * q.uniform(.8, 1.2); w = s * .17
        d = Vector((math.cos(a), math.sin(a), 0)); e = Vector((-d.y, d.x, 0)); b = Vector(c)
        pts = [b, b + d * L * .45 + Vector((0, 0, L * .62)), b + d * L + Vector((0, 0, L * .45))]
        vs = [pts[0], pts[1] + e * w, pts[1] + Vector((0, 0, .08 * s)), pts[1] - e * w, pts[2]]
        add(m, vs, [(0, 1, 2), (0, 2, 3), (1, 4, 2), (2, 4, 3), (2, 1, 0), (3, 2, 0), (2, 4, 1), (3, 4, 2)], False, M)


def flame(c, s=1, green=False, M=None, seed=0):
    a, b = ('gfire', 'gfire_l') if green else ('fire', 'fire_l'); q = random.Random(seed)
    for k in range(5):
        t = 2 * pi * k / 5; h = q.uniform(1.5, 2.5) * s; d = .55 * s; x, y = c[0] + math.cos(t) * d, c[1] + math.sin(t) * d
        tube(a, [(x, y, c[2]), (x * 1 + math.cos(t) * .1 * s, y, c[2] + h * .4), (c[0] + math.cos(t) * .3 * s, c[1] + math.sin(t) * .3 * s, c[2] + h)],
             [.42 * s, .5 * s, .03], 5, M=M)
    tube(b, [(*c[:2], c[2]), (c[0], c[1], c[2] + 1.1 * s), (c[0] + .15 * s, c[1], c[2] + 2.7 * s)], [.5 * s, .55 * s, .03], 6, M=M)


def campfire(c, s=1, green=False, seed=0, M=None):
    for k in range(8):
        a = 2 * pi * k / 8
        rock('rock_l' if k % 2 else 'rock', (c[0] + math.cos(a) * 1.9 * s, c[1] + math.sin(a) * 1.9 * s, c[2] + .2), (.62 * s, .55 * s, .5 * s), seed + k, 8, M=M)
    for k in range(4):
        a = pi * k / 4 + .3; d = 1.3 * s
        tube('bark_d', [(c[0] - math.cos(a) * d, c[1] - math.sin(a) * d, c[2] + .2), (c[0] + math.cos(a) * d * .4, c[1] + math.sin(a) * d * .4, c[2] + 1.1 * s)], .24 * s, 5, M=M)
    flame((c[0], c[1], c[2] + .4), s, green, M, seed)


def shroom(c, H, R, lean=(0, 0), seed=0, seg=20, cap='cap', M=None):
    """a giant mushroom: bent stem with a skirt, domed cap, glowing pleated gills, spots, moss on the foot"""
    q = random.Random(seed); b = Vector(c); top = b + Vector((lean[0], lean[1], H)); r = R * .17 + .2
    mid = b + Vector((lean[0] * .15 + q.uniform(-.06, .06) * H, lean[1] * .15, H * .5))
    P = lambda t: b * (1 - t) ** 2 + mid * 2 * t * (1 - t) + top * t * t
    ts = [0, .08, .3, .6, 1]
    tube('stem', [b - Vector((0, 0, 2))] + [P(t) for t in ts], [r * k for k in (2.2, 1.9, 1.35, 1, .85, 1.05)], max(6, seg // 2), M=M, caps=False)
    tilt = at(*top, rx=-lean[1] * 1.2, ry=lean[0] * 1.2); tilt = M @ tilt if M else tilt
    h = R * .52
    lathe(cap, [(R, -.12 * R), (R * 1.03, 0), (R * .95, h * .32), (R * .74, h * .66), (R * .42, h * .92), (R * .02, h)], seg, tilt, wob=.018, seed=seed)
    # pleated gills
    n = seg * 2; vs = []
    for i, (rr, z) in enumerate(((R * .99, -.12 * R), (R * .6, -.02 * R), (r * .9, -.16 * R))):
        for j in range(n):
            a = 2 * pi * j / n
            vs.append((math.cos(a) * rr, math.sin(a) * rr, z - (0 if j % 2 else (.1 * R if i == 1 else 0))))
    fs = [(i * n + (j + 1) % n, i * n + j, (i + 1) * n + j, (i + 1) * n + (j + 1) % n) for i in range(2) for j in range(n)]
    add('gill', vs, fs, False, tilt)
    # the skirt
    k = at(*P(.72)); k = M @ k if M else k
    lathe('stem', [(r * .9, .3 * r), (r * 1.7, -.3 * r), (r * 2.1, -1.1 * r)], max(6, seg // 2), k, wob=.05, seed=seed)
    for _ in range(int(3 + R * .45)):
        t, d = q.uniform(0, 2 * pi), q.uniform(.25, .82); z = h * (1 - d ** 2.4) * .98
        w = R * q.uniform(.05, .11)
        nrm = Vector((math.cos(t) * d * .75, math.sin(t) * d * .75, 1)).normalized()
        S = Matrix.Translation((math.cos(t) * d * R, math.sin(t) * d * R, z)) @ Vector((0, 0, 1)).rotation_difference(nrm).to_matrix().to_4x4()
        lathe('spot', [(w, -.05 * R), (w * .8, .015 * R), (.01, .03 * R)], 5, tilt @ S)


# ------------------------------------------------------------------------------------------------------- the models
def waterfall():
    """a stepped cliff 50 wide, 36 high: the water comes from a crack and falls over two ledges into the lake"""
    steps = [(-6, -7), (9, -6.5), (10.5, -1.5), (21, -.5), (22.5, 4.5), (38, 7)]  # z, y of the water's line

    def face(z):
        for (z0, y0), (z1, y1) in zip(steps, steps[1:]):
            if z <= z1:
                return y0 + (y1 - y0) * (z - z0) / (z1 - z0)
        return steps[-1][1]
    nx, zs = 17, [-6, -1, 4, 9, 10.5, 15, 21, 22.5, 27, 32, 38]
    for tone in (0, 1):
        vs, fs = [], []
        for z in zs:
            for i in range(nx + 1):
                u = i / nx * 2 - 1; x = u * 26
                side = max(0, abs(u) - .46); n = noise.noise((x * .13, z * .16, 3.1)); n2 = noise.noise((x * .4, z * .45, 9))
                y = face(z) - side * 9 * (1 + .4 * n) + n * 3.4 * min(1, side * 4 + .25) + n2 * 1.2 + max(0, abs(u) - .8) * 34
                vs.append((x + n2 * 1.3, y, z + n * 1.2 * (side > 0)))
        for j in range(len(zs) - 1):
            for i in range(nx):
                wet = 4 < i < 12
                if (wet or (i * 7 + j * 5) % 4 == 0) == bool(tone):
                    a = j * (nx + 1) + i; fs.append((a, a + 1, a + nx + 2, a + nx + 1))
        add('rock_d' if tone else 'rock', vs, fs)
    # water: three falls and two runs, in overlapping strands
    q = random.Random(4)
    lines = [((4.6, 33), (4, 23)), ((4, 22.9), (-1.6, 22.2), (-2.2, 11)), ((-2.2, 10.9), (-7.1, 10.4), (-8.2, 4), (-8.8, -3))]
    half = [6, 9, 12.5]
    for li, ln in enumerate(lines):
        w = half[li]
        cuts = [(-1, -.62, 0), (-.55, .12, -.5), (.02, .5, 0), (.6, .98, -.4)] if li else [(-1, -.3, 0), (-.18, .45, -.4), (.55, 1, 0)]
        for x0, x1, yy, m in [(a * w, b * w, y, 'water') for a, b, y in cuts]:
            def P(u, v, x0=x0, x1=x1, yy=yy):
                t = v * (len(ln) - 1); i = min(int(t), len(ln) - 2); f = t - i
                y = ln[i][0] + (ln[i + 1][0] - ln[i][0]) * f; z = ln[i][1] + (ln[i + 1][1] - ln[i][1]) * f
                x = x0 + (x1 - x0) * u + (.55 * math.sin(v * 9 + x0) + .3 * math.sin(v * 17 + x1)) * (1 if abs(u - .5) > .4 else .2)
                return x * (1 + .12 * v), y + yy + .35 * math.sin(x * 2.1) - .9, z
            sheet(m, P, 3, (len(ln) - 1) * 3, both=False)
        for k in range(11 + li * 7):  # bright strands
            x = q.uniform(-w * .95, w * .95); ww = q.uniform(.07, .26); (y0, z0), (y1, z1) = ln[1] if li == 2 else ln[-2], ln[-1]; a, b = sorted((q.uniform(0, .5), q.uniform(.5, 1)))
            sheet('foam', lambda u, v: (x + (u - .5) * ww * 2 * (1 - (2 * v - 1) ** 2) + (u - .5) * .04, y0 + (y1 - y0) * (a + (b - a) * v) - (1.9 if li == 2 else 1.55) + .35 * math.sin(x * 2.1), z0 + (z1 - z0) * (a + (b - a) * v)), 1, 3, both=False)
        y1, z1 = ln[-1]
        for k in range(10 + li * 6):  # foam at the foot of each fall
            x = q.uniform(-w, w) * 1.1
            ball('foam', (x, y1 - 1.6 - q.uniform(0, 1.3 + li * 1.1), max(z1, -1.2) + .1), (q.uniform(.4, 1), q.uniform(.3, .7), q.uniform(.12, .32)), 5, 2)
    # the crack, rocks in the stream, flanking boulders with moss, ferns, small mushrooms
    ball('hole', (0, 6.2, 33), (8, 1.8, 4), 9, 5)
    for k, (x, y, z, s) in enumerate([(-12.5, -7, 10, 3.6), (13, -6.5, 10.5, 3.8), (-10, -2, 22, 3), (10.4, -1.5, 22, 3.2), (2, -5, 10.8, 1.9), (-5, -9.2, .3, 2.2), (7.6, -9.4, .2, 2.4), (4.6, -1.6, 22.2, 1.6),
                                      (-16.5, -10, 0, 6), (17, -10.5, 0, 5.4), (-21, -8, 2, 7), (21.5, -7, 3, 7), (-17, -5, 13, 5), (17.5, -4, 14, 5), (-13, 0, 25, 4.6), (13.5, 0, 26, 5)]):
        rock(['rock', 'rock_l', 'rock_d'][k % 3], (x, y, z), (s * 1.15, s, s * .85), 40 + k, 14, 'moss' if k % 2 else 'moss_l')
    for k in range(15):  # moss tongues hanging over the ledges
        s = -1 if k % 2 else 1; x = s * q.uniform(8, 22); z = q.choice((12, 22.8, 30)); L = q.uniform(3, 6.5); w = q.uniform(1.2, 2.6)
        y = face(z) - (abs(x) / 26 - .46) * 9 - 2.4
        sheet('moss_d' if k % 3 else 'moss', lambda u, v: (x + (u - .5) * w * 2 * (1 - v * .75), y - .5 * math.sin(v * 3), z + 1 - v * L * (1 + .35 * math.sin(u * 9 + k))), 3, 3)
    for k in range(9):
        s = -1 if k % 2 else 1; fern((s * q.uniform(11, 21), -9 - q.uniform(0, 4), q.uniform(3.5, 6)), q.uniform(2.5, 3.6), k)
    for x, y, z, H, R, sd in ((-16, -8, 15.5, 6, 3.2, 1), (-19, -7, 16, 4, 2.2, 2), (18, -7, 17, 6.5, 3.4, 3), (11.5, -9, 12.5, 3.4, 1.9, 5)):
        shroom((x, y, z), H, R, (x * .03, -1), sd, 12, 'cap2')


def shrooms(giant=True):
    if giant:
        shroom((-7, 2, 0), 29, 14.5, (-3, -3.5), 1, 20)
        shroom((9.5, 3, 0), 20.5, 10.5, (3.5, -3), 2, 18, 'cap2')
        shroom((1.5, -2.5, 0), 11.5, 5.6, (1, -2), 3, 12)
        shroom((-15.5, -.5, 0), 8.5, 4.4, (-2, -1), 4, 11, 'cap2')
        for k, (x, y, s) in enumerate([(-7, 1, 4.6), (9.5, 2, 3.8), (2, -1.6, 2.6), (-15, 0, 2.4)]):
            rock('moss' if k % 2 else 'moss_d', (x, y, -.7), (s, s * .85, 2.2), k, 13)
        rock('rock', (4, 6, 0), (4, 3.4, 4.6), 9, 13, 'moss_l'); rock('rock_d', (-14, 5, 0), (4.6, 4, 5), 11, 13, 'moss')
        for k in range(3):
            fern((-13 + k * 11, -4.5 + (k % 2) * 2, 0), 2.4 + k % 3 * .5, k, 6)
    else:
        for k, (x, y, H, R) in enumerate([(-3, 1, 8, 4.2), (2.4, .5, 5.4, 3), (.2, -2.2, 3, 1.7), (5.4, -1, 2.4, 1.3), (-6, -1.2, 3.4, 1.9)]):
            shroom((x, y, 0), H, R, (x * .22, -.8), k + 20, 8, 'cap' if k % 2 else 'cap2')
        rock('moss', (0, 0, -.8), (6, 3.4, 1.7), 3, 14); fern((4, -2, 0), 2.6, 3); fern((-4, -2.4, 0), 2.2, 5)


def leaf(p, a, L, w, m='fern'):
    d = Vector((math.cos(a), math.sin(a), -.45)); e = Vector((-math.sin(a), math.cos(a), 0)) * w; p = Vector(p)
    add(m, [p, p + d * L * .5 + e, p + d * L - Vector((0, 0, L * .3)), p + d * L * .5 - e], [(0, 1, 2, 3), (3, 2, 1, 0)])


def beard(m, x, y, z, L, w, ph, seg=4, M=None):
    """one hanging strand of moss: a tapering ribbon with a frayed edge, both faces"""
    vs, fs = [], []
    for i in range(seg + 1):
        v = i / seg; k = w * (1 - v ** 1.6) * (1 + (.35 if i % 2 else -.15)) + .02
        cx, cy, a = x + .3 * math.sin(v * 5 + ph), y + .3 * math.sin(v * 4 + ph * 2), ph + v * .8
        for s in (-1, 1):
            vs.append((cx + s * k * math.cos(a) , cy + s * k * math.sin(a) * .6, z - v * L))
    for i in range(seg):
        f = (2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2); fs += [f, tuple(reversed(f))]
    add(m, vs, fs, True, M)


def curtain():
    """moss beards, vines and glow-worm threads; origin = the ceiling"""
    q = random.Random(12)
    for k in range(4):
        rock('moss_d', (-12 + k * 8, q.uniform(-1.5, 1.5), .5), (6, 4, 1.9), k + 60, 10)
    for k in range(46):
        x = -15.5 + k * .69 + q.uniform(-.4, .4); y = q.uniform(-3.4, 3.4); mid = 1 - (abs(x) / 17) ** 2 * .6
        beard(('moss', 'moss_d', 'moss_l', 'moss_d')[k % 4], x, y, .3, (5 + 10 * q.random() ** 1.4) * mid, q.uniform(.35, .85), q.uniform(-.6, .6))
    for k in range(6):
        x = -13 + k * 5 + q.uniform(-1, 1); y = q.uniform(-3.5, 3.5); L = 9 + 7 * q.random()
        tube('vine', [(x + .5 * math.sin(i * 1.5 + k), y, .5 - L * i / 5) for i in range(6)], [.2, .17, .14, .12, .1, .03], 3, caps=False)
        for i in range(12):
            v = .12 + i * .072; leaf((x + .5 * math.sin(v * 7.5 + k), y, .5 - L * v), i * 2.4, q.uniform(.9, 1.5), .3, 'fern' if i % 3 else 'moss_l')
    for k in range(8):
        x, y, L = q.uniform(-14, 14), q.uniform(-4, 4), q.uniform(5, 12)
        tube('silk', [(x, y, 0), (x, y, -L)], .03, 3, caps=False)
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
        rock('moss_d' if k % 2 else 'moss', (x, 1.6, z), (w, 2.3, h), 400 + k, 13)
    for k in range(26):
        x = -15 + k * 1.2 + q.uniform(-.5, .5); beard(('moss', 'moss_l', 'moss_d')[k % 3], x, -1.1 - q.random(), q.choice((9, 15, 20, 22)) + q.uniform(-1, 1), q.uniform(4, 9), q.uniform(.4, .9), q.uniform(-.4, .4), 3)
    for k, (x, z, R) in enumerate([(-9, 10, 2.6), (-6.2, 12.4, 1.9), (-10.5, 13.2, 1.5), (6, 16, 3), (9.4, 18.6, 2), (4, 19.4, 1.7), (12, 8.5, 2.5), (9, 6.4, 1.6), (-2, 4.6, 1.8)]):
        M = at(x, -.3, z, rx=-6)  # a half disc: dark top, glowing underside
        n = 8; e = [(math.cos(pi + pi * i / n) * R, math.sin(pi + pi * i / n) * R * .9) for i in range(n + 1)]
        add('cap2' if k % 2 else 'cap', [(a, b, .1) for a, b in e] + [(a * .5, b * .5, .5 * R * .6) for a, b in e] + [(0, 0, R * .4)], [(i, i + 1, n + 2 + i, n + 1 + i) for i in range(n)] + [(n + 1 + i, n + 2 + i, 2 * n + 2) for i in range(n)], True, M)
        add('gill', [(a * (1 if i % 2 else .95), b, .1) for i, (a, b) in enumerate(e)] + [(0, 0, -.1 * R)], [(i + 1, i, n + 1) for i in range(n)], False, M)
    for k in range(6):
        x = -15 + k * 6; tube('bark_d', [(x, 1.5, 25), (x + q.uniform(-2, 2), -1, 17), (x + q.uniform(-3, 3), -.6, 9), (x + q.uniform(-4, 4), -1.4, -1)], [.7, .55, .4, .2], 5)
    for k in range(4):
        fern((-13 + k * 8.5, -2.4, 0), q.uniform(2.4, 3.2), 70 + k, 6)


def carpet():
    """a ragged moss carpet for the flat cores: under 0.5 high"""
    q = random.Random(7)
    for m, R, h, sd in (('moss_d', 1, .12, 1), ('moss', .8, .24, 2), ('moss_l', .5, .33, 5)):
        n = 28; ring, inn = [], []
        for j in range(n):
            a = 2 * pi * j / n
            k = R * (1 + .30 * noise.noise((math.cos(a) * 1.3, math.sin(a) * 1.3, sd)) * 1.4 + .16 * noise.noise((math.cos(a) * 4, math.sin(a) * 4, sd + 4)) + (.07 if j % 2 else -.05))
            ring.append((math.cos(a) * 17 * k, math.sin(a) * 11 * k, -.05 if R == 1 else h - .14)); inn.append((math.cos(a) * 17 * k * .93, math.sin(a) * 11 * k * .92, h))
        add(m, ring + inn + [(0, 0, h + .03)], [(j, (j + 1) % n, n + (j + 1) % n, n + j) for j in range(n)] + [(n + j, n + (j + 1) % n, 2 * n) for j in range(n)], False)
    for k in range(7):
        a, d = q.uniform(0, 6.3), q.uniform(.2, .75); x, y = math.cos(a) * 17 * d, math.sin(a) * 11 * d
        ball('moss_l' if k % 2 else 'moss', (x, y, .2), (q.uniform(.6, 1.5), q.uniform(.5, 1.1), .24), 5, 2)
    for k in range(5):
        a, d = q.uniform(0, 6.3), q.uniform(.4, .85); ball('spot', (math.cos(a) * 17 * d, math.sin(a) * 11 * d, .33), (.13, .13, .1), 4, 2)


def bearden():
    """the bears' lair: a fallen giant tree with its root plate over a hollow, bed of straw, honeycombs"""
    q = random.Random(5)
    for k, (x, y, z, s) in enumerate([(-15, 7, 3, 7), (-7, 9, 7, 7), (4, 10, 8, 7.5), (13, 8, 4, 7), (-19, 2, 0, 4.4), (20, 5, 1, 5)]):
        rock(['rock', 'rock_d', 'rock_l'][k % 3], (x, y, z), (s * 1.15, s * .8, s), 80 + k, 15, 'moss' if k % 2 else None)
    ball('hole', (-3, 3.4, 3.2), (9, 3, 5.6), 12, 6)  # the hollow
    a, b = Vector((-23, 1.5, 15.5)), Vector((17, -.5, 7.2)); r = 3.6  # the trunk leans over it
    pts = [a + (b - a) * t + Vector((0, 0, -1.2 * math.sin(t * pi))) for t in (0, .2, .45, .7, 1)]
    tube('bark', pts, [2.5, 2.8, 3.1, 3.5, 4.4], 11, smooth=False)
    tube('wood_l', [a - (b - a) * .003, a - (b - a) * .008], [2.1, 1.7], 11, smooth=False)
    for k in range(7):  # moss saddle along the top
        t = .05 + k * .14; p = a + (b - a) * t + Vector((0, 0, -1.2 * math.sin(t * pi)))
        rock('moss' if k % 2 else 'moss_l', (p.x, p.y, p.z + 2.4 + t), (3.6, 2.7, 1.5), 90 + k, 11)
    for k in range(15):  # the root plate, sun-like, facing the room
        t = 2 * pi * k / 15 + q.uniform(-.1, .1); L = q.uniform(6, 10.5); c = Vector((18, -1, 8)); d = Vector((.35, math.cos(t) * .85, math.sin(t)))
        tube('bark' if k % 3 else 'bark_d', [c, c + d * L * .35 + Vector((1, 0, 0)), c + d * L * .7 + Vector((2.2, 0, q.uniform(-1, 1))), c + d * L + Vector((3 + q.uniform(-1, 1), q.uniform(-1, 1), q.uniform(-1.5, .5)))], [1.6, 1, .6, .12], 6)
    rock('bark_d', (19, -1, 8), (2.4, 5, 5), 44, 14)
    for k in range(9):  # roots hanging into the hollow
        x = -15 + k * 3 + q.uniform(-.8, .8); z = 14.2 - (x + 23) / 40 * 8.3 - 2; L = q.uniform(2, 4.4)
        tube('bark_d', [(x, -1.4, z), (x + .4, -2, z - L * .5), (x + q.uniform(-.8, .8), -1.8, z - L)], [.32, .22, .04], 4)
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
    shroom((-17.5, -3.5, 0), 5, 2.7, (-.8, -.5), 3, 12); shroom((-15.4, -4.6, 0), 2.8, 1.5, (.4, -.3), 4, 10, 'cap2')


def fang_mark(M, s=1):
    """Grimrok's sign: two tusks under a brow, standing off the cloth (front -Y)"""
    for k in (-1, 1):
        add('bone', [(k * .25 * s, -.06, .5 * s), (k * 1.25 * s, -.06, .75 * s), (k * .95 * s, -.06, -.35 * s), (k * .5 * s, -.06, -1.3 * s)],
            [(0, 1, 2, 3) if k < 0 else (0, 3, 2, 1), (3, 2, 1, 0) if k < 0 else (1, 2, 3, 0)], False, M)
    box('bone', (0, -.08, 1.15 * s), (2.7 * s, .1, .3 * s), M)


def banner(c, w, h, H, seed=0, M=None):
    """a tall red banner with a torn hem on a bent pole with tusks; H = the pole's height"""
    q = at(*c); q = M @ q if M else q
    tube('stake', [(0, .5, -2), (.15, .5, H * .5), (0, .5, H + 1.4)], [.48, .42, .3], 6, M=q)
    box('stake', (0, .1, H - .4), (w + 1.6, .42, .42), q)
    for k in (-1, 1):
        tube('bone', [(k * (w / 2 + .6), .1, H - .3), (k * (w / 2 + 1.9), .1, H + .3), (k * (w / 2 + 1.7), .1, H + 2)], [.34, .26, .03], 5, M=q)
        ball('rope', (k * w / 2, .1, H - .4), .36, 6, 3, q)
    skull((0, -.1, H + .3), 1.35, 0, q)
    n = 6; tear = [0, 1.6, .3, 2.4, .9, 1.9, .1]

    def P(u, v):
        i = u * n; z = v * (h - tear[int(round(i))] * v)
        return (u - .5) * w * (1 - .06 * v), -.25 - .35 * math.sin(u * 6 + seed) * v - .3 * math.sin(v * 5 + seed), H - .5 - z
    sheet('red', P, n, 4, M=q)
    for k in (-1, 1):
        sheet('red_d', lambda u, v: Vector(P(.5 + k * (.43 + .07 * u) if k > 0 else .07 * u, v * .82)) + Vector((0, -.07, 0)), 1, 4, both=False, M=q)
    fang_mark(q @ at(0, -.75, H - h * .42), w * .28)


def drum(c, r, M=None, tilt=62):
    """a great war drum on a cradle, its skin towards the room"""
    q = at(*c); q = M @ q if M else q; z = r + 1.6
    D = q @ at(0, 0, z, rx=tilt)
    lathe('plank', [(r * .86, -r * .75), (r * 1.07, 0), (r * .96, r * .66)], 16, D, False)
    lathe('red', [(r * 1.0, r * .52), (r * 1.09, r * .5), (r * 1.09, r * .7), (r * .98, r * .74)], 16, D, False)
    lathe('drum', [(r * 1.0, r * .73), (r * .5, r * .72), (.01, r * .72)], 16, D, False)
    lathe('hide_d', [(r * .42, r * .735), (r * .3, r * .745)], 16, D, False)
    lathe('iron', [(r * 1.0, -r * .45), (r * 1.06, -r * .34), (r * 1.04, -r * .22)], 16, D, False)
    for k in range(12):
        a = 2 * pi * k / 12
        tube('rope', [(math.cos(a) * r * 1.1, math.sin(a) * r * 1.1, r * .55), (math.cos(a + .26) * r * 1.09, math.sin(a + .26) * r * 1.09, 0), (math.cos(a) * r * 1.0, math.sin(a) * r * 1.0, -r * .4)], .1, 3, M=D, caps=False)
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
    """one bay of Grimrok's avenue: war drum between two banners, fire basket, spikes, skulls (32 wide)"""
    banner((-10.5, 0, 0), 6.4, 14, 22, 0); banner((10.5, .4, 0), 6.4, 14, 23.5, 2)
    drum((0, 1, 0), 4.9)
    basket((15.6, -2.2, 0), 6.5, 1.1)
    for k in range(4):
        x = -17.5 + k * 1.7
        tube('stake', [(x, 1.5, -1), (x - .3, -2.6 - k % 2 * .5, 4.4)], [.42, .04], 5)
    tube('stake', [(-18.6, -.3, 1.6), (-11.4, -.3, 1.7)], .28, 5)
    for x, y, s in ((-5.6, -3.4, 1.4), (-4, -3.9, 1.1), (5.3, -3.4, 1.3), (-4.9, -3.3, 1.2)):
        skull((x, y, 0 if s != 1.2 else 1.35), s, x * 6)
    rock('rock', (6, 4, 0), (4, 3, 3), 3, 12, 'moss'); rock('rock_d', (-6, 4.5, 0), (4.4, 3, 3.4), 6, 12, 'moss_d')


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
    q = random.Random(9)
    for k in range(37):
        t = k / 36 * 2 - 1; x = t * 25; y = 6.2 - abs(t) ** 2.2 * 6; H = q.uniform(8.5, 12.5) + (2.5 if k in (0, 36, 18) else 0)
        m = ('stake', 'bark', 'plank')[k % 3]; l = q.uniform(-.5, .5)
        tube(m, [(x, y, -2.5), (x + l * .5, y, H - 1.8), (x + l, y, H)], [.66, .6, .04], 5, smooth=False)
    for z in (3, 7.4):
        tube('bark_d', [(t * 25, 5.5 - abs(t) ** 2.2 * 6, z + .3 * math.sin(t * 9)) for t in (-1, -.66, -.33, 0, .33, .66, 1)], .3, 5)
    tent((-14.5, -.5, 0), 11, 10, 8.4, -16, 'hide', 1); tent((14.6, -.3, 0), 10, 9.5, 7.6, 18, 'hide_g', 2)
    # weapon rack with spears and shields
    for x in (-5.4, 4.6):
        tube('stake', [(x, 3, -1), (x, 3.2, 6.2)], .32, 5)
    for z in (2.2, 5):
        tube('stake', [(-6.4, 2.7, z), (5.6, 2.7, z)], .22, 5)
    for k in range(6):
        x = -4.6 + k * 1.7; tube('stake', [(x, 1.4, 0), (x + .3, 2.7, 9.2)], .13, 4); tube('iron', [(x + .3, 2.7, 9), (x + .32, 2.75, 9.7), (x + .36, 2.8, 10.9)], [.1, .36, .02], 4, smooth=False)
    for k, x in enumerate((-3.4, 0, 3.2)):
        shield((x, 1.0, 2), 1.55, -14, q.uniform(-6, 6), m='red' if k != 1 else 'hide_g')
    # cooking fire with a cauldron
    campfire((0, -5.2, 0), 1.15, seed=3)
    for k in range(3):
        a = 2 * pi * k / 3 + .5; tube('stake', [(math.cos(a) * 3, -5.2 + math.sin(a) * 3, -.5), (math.cos(a) * -.3, -5.2, 7.4)], .18, 4)
    tube('iron', [(0, -5.2, 6.9), (0, -5.2, 4.9)], .07, 3)
    lathe('iron', [(.3, 3.2), (1.2, 3.5), (1.55, 4.3), (1.25, 5), (1.4, 5.15)], 10, at(0, -5.2, 0))
    # stores: barrels, crates, sacks; a stump with an axe
    for x, y, h in ((-23, -4.6, 3.4), (-20.6, -5.4, 2.8), (22.6, -4.8, 3.3)):
        lathe('plank', [(1.05, 0), (1.35, h * .5), (1.05, h), (.01, h)], 9, at(x, y, 0), False); lathe('iron', [(1.26, h * .25), (1.3, h * .33)], 9, at(x, y, 0), False); lathe('iron', [(1.3, h * .67), (1.26, h * .75)], 9, at(x, y, 0), False)
    box('plank', (7.4, 1.2, 1.2), (2.6, 2.6, 2.6), rot=(0, 0, 14)); box('plank', (7.7, 1.4, 3.4), (2, 2, 1.9), rot=(0, 0, -18))
    for x, y in ((21, -6), (20, -3.8), (-7.6, .6)):
        ball('drum', (x, y, .8), (1.2, 1, 1.1), 7, 4)
    cyl('bark', (6.4, -4.6, -.3), 1.3, 1.9, 8); tube('stake', [(6.3, -4.6, 1.9), (7.4, -5.4, 4.2)], .13, 4); hull('iron', [(6, -4.6, 1.5), (6.5, -4.3, 1.5), (5.5, -4.2, 2.9), (6.9, -4.9, 2.2)])
    for x, rz in ((-5.6, 24), (4.4, -40)):
        tube('bark', [(x - 1.8, -7.6, .55), (x + 1.8, -7.9, .55)], .6, 6)
    # garland of lanterns over the camp, two banners
    a, b = Vector((-24.5, .2, 12.5)), Vector((24.5, .2, 12.5)); pts = [a + (b - a) * t + Vector((0, 1.5 * math.sin(t * pi), -2.6 * math.sin((t * 2 % 1) * pi) + 1.5 * (1 - abs(2 * t - 1)))) for t in [i / 12 for i in range(13)]]
    tube('rope', pts, .09, 3)
    for i in (1, 3, 5, 7, 9, 11):
        p = pts[i]; box('lamp', (p.x, p.y, p.z - .9), (.7, .7, .9)); cyl('iron', (p.x, p.y, p.z - .5), .62, .4, 4, .1)
    # a lookout over the palisade: legs, platform with shields, roof of planks, a lamp and a hanging banner
    X, Y = 0, 3.6
    for sx in (-1, 1):
        for sy in (-1, 1):
            tube('stake', [(X + sx * 3.6, Y + sy * 2.2, -1), (X + sx * 2.6, Y + sy * 1.7, 11), (X + sx * 2.5, Y + sy * 1.6, 16.2)], [.42, .36, .3], 5)
        tube('bark_d', [(X + sx * 3.3, Y - 2.1, 4), (X - sx * 2.8, Y - 1.9, 9.6)], .2, 4)
    for k in range(5):
        box('plank', (X - 3 + k * 1.5, Y - .1, 11 + (k % 2) * .12), (1.36, 5, .4), rot=(0, 0, (k * 37 % 5) - 2))
    for k in range(-1, 2):
        shield((X + k * 2.1, Y - 2.5, 12.4), 1.25, 0, 0, m='red' if k else 'hide_g')
    for k in range(6):
        for sg in (-1, 1):
            box('plank' if (k + sg) % 3 else 'hide_d', (X - 3.75 + k * 1.5, Y + sg * 1.5, 16.9 + (k % 2) * .15), (1.4, 3.6, .3), rot=(-sg * 28, 0, (k * 53 % 7) - 3))
    box('lamp', (X + 2.2, Y - 2.2, 14.8), (.8, .8, 1)); cyl('iron', (X + 2.2, Y - 2.2, 15.3), .7, .5, 4, .1)
    sheet('red', lambda u, v: (X + (u - .5) * 3.4, Y - 2.75 - .2 * math.sin(v * 4), 10.8 - v * (4.6 + (.9 if abs(u - .5) < .3 else 0))), 4, 3)
    fang_mark(at(X, Y - 3.05, 8.7), .85)
    bones((3, -8, 0), 3, 5, 1.2); skull((-9, -5.8, 0), 1.1, -20)


def cocoon(c, s, seed=0, feet=False, hang=None, M=None):
    q = random.Random(seed); x, y, z = c
    prof = [(.05, -2.1), (.55, -1.8), (.98, -.7), (1.0, .3), (.72, 1.4), (.28, 2.1), (.06, 2.5)]
    lathe('cocoon', [(r * s, h * s) for r, h in prof], 8, M @ at(x, y, z) if M else at(x, y, z), wob=.05, seed=seed)
    for k in range(4):
        h = -1.25 + k * .75; r = 1.04 - .16 * abs(h) ** 1.5
        tube('cocoon_d', [(x + math.cos(a) * r * s, y + math.sin(a) * r * s, z + (h + .28 * math.sin(a + k * 1.7)) * s) for a in [2 * pi * i / 6 for i in range(7)]], .08 * s, 3, M=M, caps=False)
    if feet:
        for k in (-.4, .4):
            tube('gskin', [(x + k * s, y - .2, z - 1.5 * s), (x + k * 1.2 * s, y - .5, z - 2.6 * s)], .2 * s, 5, M=M); ball('hide_d', (x + k * 1.2 * s, y - .75, z - 2.7 * s), (.28 * s, .5 * s, .24 * s), 6, 3, M)
    if hang:
        tube('silk', [(x, y, z + 2.3 * s), (x, y, hang)], .09, 3, M=M)


def web():
    """the Queen's funnel web, 48 x 30: spokes and rings sink into a dark throat, moss glows behind, cocoons and eggs"""
    q = random.Random(3); n = 20; T = Vector((0, 8, 14.5)); S = []
    for k in range(n):
        a = 2 * pi * k / n + q.uniform(-.06, .06); w, h = 24 * q.uniform(.9, 1.06), 15 * q.uniform(.9, 1.08)
        S.append(Vector((math.cos(a) * w, -2 - 1.5 * q.random(), 14.5 + math.sin(a) * h)))
    # d: 0 throat .. 1 rim; the funnel sinks fast near the throat
    P = lambda k, d: Vector((T.x + (S[k % n].x - T.x) * (.14 + .86 * d), T.y + (S[k % n].y - T.y) * min(1, d * 1.25) ** .5, T.z + (S[k % n].z - T.z) * (.14 + .86 * d)))
    ds = [0, .06, .14, .24, .36, .49, .63, .78, .92]
    for k in range(n):
        tube('silk', [P(k, d) for d in (0, .14, .49, 1)], [.1, .1, .13, .2], 3, caps=False)
    for i, d in enumerate(ds[1:]):
        for k in range(n):
            if i > 3 and (k * 7 + i * 5) % 11 == 0:
                continue
            a, b = P(k, d), P(k + 1, d); m = (a + b) / 2 + (T - (a + b) / 2) * .05 + Vector((0, 0, -.1))
            tube('silk', [a, b], .08, 3, caps=False)
    for k in range(n):  # veils in the funnel and some torn sectors outside
        for i in range(len(ds) - 1):
            if i < 4 or (k * 3 + i) % 5 == 0:
                a, b, c, d = P(k, ds[i]), P(k + 1, ds[i]), P(k + 1, ds[i + 1]), P(k, ds[i + 1])
                add('veil', [a, b, c, d], [(0, 1, 2, 3)], True)
    ball('hole', (0, 9.6, 14.5), (4, 2, 2.8), 10, 5)
    # the moss that lights it from behind + rocks of the wall round it
    for k in range(18):
        a = 2 * pi * k / 18 + q.uniform(-.1, .1); d = q.uniform(.42, .85); x, z = math.cos(a) * 21 * d, 14.5 + math.sin(a) * 13 * d
        for _ in range(2):  # small lights of moss, not lamps
            r = q.uniform(.22, .6); ball('back', (x + q.uniform(-2.4, 2.4), 8.6 + q.random() - 3 * d, z + q.uniform(-1.8, 1.8)), (r, .3, r * .8), 5, 2)
        if k % 2:
            rock('moss_d', (x * 1.1, 10.5 - 3 * d, z), (3.4, 1.4, 2.4), 200 + k, 10)
    for k in range(9):
        x = -26 + k * 6.5; rock('rock_d' if k % 2 else 'rock', (x, 2.4, -.6), (4.4, 3.4, 3 + 2.6 * (abs(x) > 18)), 130 + k, 13, 'moss_d' if k % 3 == 0 else None)
    for s in (-1, 1):
        rock('rock', (s * 25.5, 4, 10), (4.6, 4, 9), 150 + s, 15); rock('rock_d', (s * 23, 5, 24), (5, 4, 6), 160 + s, 14)
        tube('silk', [S[0 if s > 0 else 10], (s * 27, -7, 1)], .12, 3); tube('silk', [S[2 if s > 0 else 8], (s * 25, -8, .5)], .1, 3)
    # cocoons hanging before the web, eggs in a silk nest
    for x, y, z, sc, f in ((-15.5, -4, 8, 1.7, True), (-10.8, -5, 13.5, 1.25, False), (14, -4.5, 9.5, 1.9, False), (18.4, -4, 14, 1.2, True), (9.6, -3, 17, 1.0, False)):
        cocoon((x, y, z), sc, int(x * 7), f, 29)
    for k in range(17):
        a = k * 2.4; d = .8 * math.sqrt(k); r = q.uniform(.8, 1.5)
        ball('egg' if k % 3 else 'cocoon', (math.cos(a) * d * 1.7, -5 + math.sin(a) * d * .9, .5 + max(0, 1.9 - d * .55)), (r * .86, r * .86, r), 6, 4)
    lathe('cocoon_d', [(8.4, -.3), (6.6, .6), (4.6, .9)], 14, at(0, -5, 0, s=(1, .6, 1)), wob=.06, seed=2)
    bones((-9, -6.5, 0), 5, 2, 2); skull((9.5, -7, 0), 1.3, 20); skull((11.4, -6.4, 0), 1, -30); shield((-17.5, -6.2, 1), 1.3, -40, 12)


def cocoons():
    """a cluster of cocoons and torn veils under the ceiling (origin = the ceiling)"""
    q = random.Random(21)
    for x, y, z, s, f in ((-3.4, 0, -10, 1.5, True), (1.6, 1.6, -7, 1.9, False), (4.8, -1.4, -11.5, 1.2, False), (-6.6, 1.6, -6.4, 1.1, False)):
        cocoon((x, y, z), s, int(x * 9), f, .5)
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
        for k in (-.36, -.12, .12, .36):
            hull('bone', [(k * s - .1 * s, -.62, -.33 * s), (k * s + .1 * s, -.62, -.33 * s), (k * s, -.62, -.66 * s), (k * s, -.5, -.33 * s)], F)
        for k in (-1, 1):  # horns, ears
            tube('bone' if i else 'plank', [(k * .8 * s, 0, .7 * s), (k * 1.6 * s, 0, .95 * s), (k * 1.9 * s, 0, 1.8 * s)], [.26 * s, .2 * s, .03], 5, M=F)
    skull((0, 0, H), w * .5, 0, q)
    for k in range(3):
        tube('rope', [(math.cos(a) * w * .6, math.sin(a) * w * .6, H * .53 + k * .3) for a in [2 * pi * i / 8 for i in range(9)]], .13, 3, M=q, caps=False)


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
        z = H * .5  # hand-drawn marks on the inner side
        inn = 1.05
        for (u0, v0, u1, v1) in (((0, -1.2, 0, 1.2), (-.7, .9, 0, .2), (.7, .9, 0, .2)), ((-.6, -.8, .6, .8), (-.6, .8, .6, -.8)), ((-.7, 0, 0, 1), (0, 1, .7, 0), (-.7, 0, 0, -1), (0, -1, .7, 0)))[k % 3]:
            tube('rune', [(u0, inn, z + v0), (u1, inn, z + v1)], .13, 3, M=M)
            tube('rune', [(u0, -inn, z + v0), (u1, -inn, z + v1)], .13, 3, M=M)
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
        skull((-8.6 + (k % 4) * 1.3 + (k // 4) * .6, -7.8 + (k % 2) * .4, .1 + (k // 4) * 1.2), 1.15, k * 23 - 60)
    for k, (x, y) in enumerate(((8, -7.6), (9.8, -7), (6.6, -8.4))):
        cyl('bone', (x, y, .2), .28, .8 + k * .3, 6); flame((x, y, 1 + k * .3), .25, True, seed=k)
    shroom((-17.5, 3, 0), 7.5, 4, (-1.4, -1), 6, 13); shroom((17.8, 4, 0), 6, 3.2, (1.2, -1), 7, 12, 'cap2')
    for k in range(5):
        fern((-18 + k * 9, 5 if k % 2 else 7.5, 0), 2.6, 50 + k)


MODELS = {'waterfall': waterfall, 'shrooms': shrooms, 'shroomlets': lambda: shrooms(False), 'curtain': curtain, 'wall': wall, 'stars': stars, 'carpet': carpet, 'bearden': bearden,
          'camp': camp, 'web': web, 'cocoons': cocoons, 'shrine': shrine, 'avenue': avenue}


def lin(h):
    v = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return [c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4 for c in v]


def export(name):
    bpy.ops.wm.read_factory_settings(use_empty=True); G.clear(); MODELS[name](); pre = f'cave_moss_{name}_01'; total = 0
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
