"""Heart of the Glacier (frostpeak_cave), team models v01: python3 build.py [name,name]
1 unit = 1 stud, Z up, front = -Y (to the room), origin = floor in the middle of the foot (hanging things: the ceiling).
One mesh per colour: cave_heart_<name>_01_<part>__<Roblox material>. Faces are turned outside when they are drawn
(signed volume), so nothing here needs a recalculation of normals. Emission .5 = the colour itself in the preview."""
import math, os, random, sys
import bpy, bmesh
from mathutils import Vector, Matrix
HERE = os.path.dirname(os.path.abspath(__file__))
pi = math.pi
# colour: hex, Roblox material, glow (Neon), alpha
C = {
    'navy': ('#12294F', 'Ice'), 'deep': ('#1D4A7C', 'Ice'), 'mid': ('#2F83A8', 'Ice'), 'light': ('#74C6DA', 'Ice'),
    'edge': ('#BFEFF5', 'Ice'), 'snow': ('#C6D8E8', 'Snow'), 'shadow': ('#132E62', 'Neon', .5), 'void': ('#070F20', 'SmoothPlastic'),
    'violet': ('#5A41A8', 'Ice'), 'lilac': ('#A08AE0', 'Ice'),
    'glow': ('#22B8E6', 'Neon', .5), 'hot': ('#8BEAFA', 'Neon', .6), 'dim': ('#1668B4', 'Neon', .36), 'glow2': ('#1B8FD2', 'Neon', .42), 'vdim': ('#33359A', 'Neon', .4), 'vmid': ('#4E3FC4', 'Neon', .45), 'vglow': ('#6A48E8', 'Neon', .5), 'vhot': ('#A98CFF', 'Neon', .6),
    'skin': ('#8FE3F0', 'Glass', 0, .12), 'membrane': ('#4FB9D6', 'Glass', 0, .42), 'shed': ('#B9A6DC', 'Glass', 0, .62),
    'bone': ('#D8CCB0', 'Limestone'), 'bone2': ('#85806F', 'Limestone'), 'horn': ('#857F8C', 'Slate'), 'scale': ('#22406B', 'Slate'), 'pearl': ('#6E7FC0', 'Slate'),
    'gold': ('#D9992F', 'Metal'), 'goldl': ('#FFD067', 'Metal'), 'silver': ('#A9B9C9', 'Metal'), 'iron': ('#2B313C', 'Metal'), 'wood': ('#54392A', 'Wood'),
    'ruby': ('#C23A5E', 'Glass'), 'flame': ('#FFB040', 'Neon', .6), 'cloth': ('#2F3E66', 'Fabric'), 'leather': ('#6B4A30', 'Fabric'),
}
G = {}
# close colours share one mesh (at most 8 to a model, 3-4 where a model stands many times)
_X = {'navy': 'deep', 'light': 'mid', 'snow': 'edge', 'violet': 'deep', 'lilac': 'mid'}
MERGE = {
    'colossus': {'navy': 'deep', 'violet': 'deep', 'lilac': 'light', 'mid': 'light', 'snow': 'edge'}, 'beam': _X, 'druse': {**_X, 'hot': 'edge', 'glow': 'mid'}, 'cluster': {**_X, 'vhot': 'edge', 'vglow': 'mid'}, 'mouth': _X,
    'cluster_02': {'navy': 'violet', 'deep': 'violet', 'snow': 'edge', 'hot': 'edge', 'glow': 'lilac'}, 'grove': {'navy': 'deep', 'light': 'mid', 'snow': 'edge', 'lilac': 'violet', 'hot': 'edge', 'glow': 'mid'}, 'flow': {'light': 'mid', 'snow': 'edge', 'dim': 'deep'},
    'cliff': {'navy': 'deep', 'light': 'mid'}, 'icicles': {'edge': 'light', 'mid': 'light'}, 'ribs': {'mid': 'light', 'edge': 'light', 'snow': 'light', 'navy': 'deep', 'violet': 'deep', 'lilac': 'light'},
    'skull': {'navy': 'deep', 'violet': 'deep', 'lilac': 'light', 'mid': 'light', 'edge': 'light', 'hot': 'glow'}, 'wing': {'snow': 'light', 'horn': 'bone'},
    'nest': {'navy': 'violet', 'deep': 'violet', 'mid': 'light', 'snow': 'edge', 'lilac': 'light', 'shadow': 'scale'}, 'burrow': {'violet': 'deep', 'lilac': 'edge', 'light': 'edge', 'snow': 'edge', 'navy': 'deep'},
    'organ': {'navy': 'deep', 'violet': 'deep', 'lilac': 'light', 'void': 'deep'}, 'pipes': {'void': 'deep', 'dim': 'deep', 'edge': 'light', 'snow': 'light'}, 'heart': {'navy': 'deep', 'light': 'mid', 'violet': 'deep', 'lilac': 'mid'},
    'hoard': {'navy': 'deep', 'violet': 'deep', 'light': 'mid', 'edge': 'mid', 'iron': 'wood', 'leather': 'wood', 'ruby': 'flame'}, 'treasure': {'navy': 'deep', 'light': 'mid', 'edge': 'mid', 'iron': 'wood'},
    'warden': {'dim': 'deep', 'snow': 'edge', 'wood': 'iron'}, 'sleeper': {'navy': 'deep', 'violet': 'deep', 'lilac': 'light', 'mid': 'light', 'snow': 'edge'}, 'slashes': {'navy': 'deep', 'snow': 'light'},
    'claws': {'navy': 'deep', 'violet': 'deep', 'lilac': 'light', 'snow': 'edge'}, 'lantern': {'cloth': 'leather', 'wood': 'leather'}, 'shedskin': {'edge': 'vhot', 'lilac': 'vmid'}, 'floes': {'mid': 'deep'}, 'crack': {'mid': 'glow'}, 'spill': {'silver': 'goldl'}, 'ledge': {**_X, 'light': 'edge', 'deep': 'mid', 'navy': 'mid'},
}
NOW = ['']
SH = [None]


def add(m, vs, fs, smooth=False, M=None, flip=None):
    """m = a colour or one colour per face; the whole piece is turned outside by its signed volume (flip: leave as drawn)"""
    mg = MERGE.get(NOW[0]) or MERGE.get(NOW[0].rsplit('_', 1)[0], {})
    if SH[0]:
        M = SH[0] @ M if M else SH[0]
    P = [M @ Vector(v) if M else Vector(v) for v in vs]
    if flip is None:
        c = sum(P, Vector()) / len(P); vol = 0
        for f in fs:
            a = P[f[0]] - c
            for i in range(1, len(f) - 1):
                vol += a.dot((P[f[i]] - c).cross(P[f[i + 1]] - c))
        flip = vol < 0
    ms = [mg.get(k, k) for k in (m if isinstance(m, list) else [m] * len(fs))]
    ix = {}
    for f, k in zip(fs, ms):
        V, F = G.setdefault(k, ([], [])); q = []
        for i in f:
            if (k, i) not in ix:
                ix[k, i] = len(V); V.append(P[i])
            q.append(ix[k, i])
        F.append((tuple(reversed(q)) if flip else tuple(q), smooth))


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
    add(m, [v.co.copy() for v in b.verts], [[v.index for v in f.verts] for f in b.faces], False, M); b.free()


def box(m, c, s, M=None, rot=(0, 0, 0)):
    q = at(*c, rz=rot[2], rx=rot[0], ry=rot[1]); q = M @ q if M else q
    x, y, z = (v / 2 for v in s)
    add(m, [(-x, -y, -z), (x, -y, -z), (x, y, -z), (-x, y, -z), (-x, -y, z), (x, -y, z), (x, y, z), (-x, y, z)],
        [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], False, q)


def tube(m, path, rad, n=6, smooth=True, M=None, caps=True, flat=1, twist=0):
    """swept tube; rad = number or list; flat < 1 = squashed along its second axis"""
    P = [Vector(p) for p in path]; k = len(P)
    rad = rad if isinstance(rad, (list, tuple)) else [rad] * k
    vs, fs, up = [], [], None
    for i, p in enumerate(P):
        t = (P[min(i + 1, k - 1)] - P[max(i - 1, 0)]).normalized()
        if up is None:
            up = t.orthogonal().normalized()
        u = up - t * up.dot(t); u = u.normalized() if u.length > 1e-4 else t.orthogonal().normalized(); up = u
        w = t.cross(u)
        for j in range(n):
            a = 2 * pi * j / n + twist
            vs.append(p + (u * math.cos(a) + w * math.sin(a) * flat) * rad[i])
    for i in range(k - 1):
        for j in range(n):
            a, b = i * n + j, i * n + (j + 1) % n; fs.append((a, b, b + n, a + n))
    if caps:
        fs += [tuple(reversed(range(n))), tuple(range((k - 1) * n, k * n))]
    add(m, vs, fs, smooth, M, flip=False)


def lathe(m, prof, n=12, M=None, smooth=True, wob=0, seed=0):
    r = random.Random(seed); ph = r.uniform(0, 6); vs, fs = [], []
    for rr, z in prof:
        for j in range(n):
            a = 2 * pi * j / n; k = 1 + wob * (math.sin(3 * a + ph) + .6 * math.sin(5 * a + ph * 2))
            vs.append((math.cos(a) * rr * k, math.sin(a) * rr * k, z))
    for i in range(len(prof) - 1):
        for j in range(n):
            a, b = i * n + j, i * n + (j + 1) % n; fs.append((a, b, b + n, a + n))
    add(m, vs, fs, smooth, M)


def ball(m, c, s, n=8, k=5, M=None, smooth=True, rz=0, rx=0, ry=0):
    q = at(*c, rz=rz, rx=rx, ry=ry, s=s if isinstance(s, tuple) else (s, s, s))
    lathe(m, [(math.cos(a), math.sin(a)) for a in [-pi / 2 * .98 + pi * .98 * i / k for i in range(k + 1)]], n, M @ q if M else q, smooth)


def plate(m, pts, y0, y1, M=None):
    """a flat outline (x, z) extruded from y0 (front) to y1"""
    n = len(pts); V = [(x, y0, z) for x, z in pts] + [(x, y1, z) for x, z in pts]
    add(m, V, [tuple(range(n)), tuple(reversed(range(n, 2 * n)))] + [((i + 1) % n, i, n + i, n + (i + 1) % n) for i in range(n)], False, M)


def rock(m, c, s, seed, n=12, M=None, lo=.78):
    r = random.Random(seed); pts = []
    for i in range(n):
        z = 1 - 2 * (i + .5) / n; a = i * 2.4 + r.uniform(-.4, .4); q = math.sqrt(1 - z * z); k = r.uniform(lo, 1.12)
        pts.append((c[0] + q * math.cos(a) * s[0] * k, c[1] + q * math.sin(a) * s[1] * k, c[2] + z * s[2] * k))
    hull(m, pts, M)


def curve(P, n):
    """a smooth line through points (Catmull-Rom), n steps to a part"""
    P = [Vector(p) for p in P]; Q = [P[0] * 2 - P[1]] + P + [P[-1] * 2 - P[-2]]; out = []
    for i in range(1, len(Q) - 2):
        a, b, c, d = Q[i - 1:i + 3]
        for k in range(n):
            t = k / n; out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return out + [P[-1]]


def horn(m, pts, r0, n=6, k=4, M=None, tip=.12, flat=1, smooth=True):
    P = curve(pts, k); L = len(P) - 1; tube(m, P, [r0 * (1 - (1 - tip) * (i / L) ** 1.25) for i in range(L + 1)], n, smooth, M, flat=flat)


# ----------------------------------------------------------------------------------------------------------- crystals
ICE = ('navy', 'deep', 'mid', 'light')


def crystal(p, q, r, n=6, seed=0, tones=ICE, edge='edge', M=None, w=.12, tip=.2, base=.82, caps=False):
    """a faceted prism from p (foot) to q (point) with bright cut edges; a facet's tone follows where it looks"""
    R = random.Random(seed); p, q = Vector(p), Vector(q); t = (q - p).normalized(); L = (q - p).length
    u = t.cross(Vector((0, 1, 0))); u = u.normalized() if u.length > .05 else Vector((1, 0, 0)); v = t.cross(u)
    ph = R.uniform(0, 6.28); A = [ph + 2 * pi * (j + R.uniform(-.16, .16)) / n for j in range(n)]
    sh = [L * (1 - tip * R.uniform(.75, 1.35)) for _ in range(n)]
    ring = lambda a, z, k: p + t * z + (u * math.cos(a) + v * math.sin(a)) * r * k
    V, F, T = [], [], []
    for j in range(n):
        for d in (-w, w):
            V += [ring(A[j] + d, 0, base), ring(A[j] + d, sh[j], 1)]
    top = p + t * L + (u * R.uniform(-.25, .25) + v * R.uniform(-.25, .25)) * r
    V.append(top); I = len(V) - 1
    light = Vector((-.45, -.6, .66)).normalized()
    for j in range(n):
        a, b, c, d = j * 4 + 2, j * 4 + 3, (j + 1) % n * 4, (j + 1) % n * 4 + 1
        nm = (V[c] - V[a]).cross(V[b] - V[a]); nm.normalize(); am = (A[j] + A[(j + 1) % n] + (2 * pi if j == n - 1 else 0)) / 2
        o = u * math.cos(am) + v * math.sin(am); k = o.dot(light) + R.uniform(-.25, .25)
        tone = tones[min(len(tones) - 1, max(0, int((k + .75) / 1.5 * len(tones))))]
        F += [(a, c, d, b), (b, d, I)]; T += [tone, tones[min(len(tones) - 1, tones.index(tone) + 1)]]
        F += [(j * 4, j * 4 + 2, j * 4 + 3, j * 4 + 1), (j * 4 + 1, j * 4 + 3, I)]; T += [edge, edge]
    if caps:
        F.append(tuple(j * 4 + k * 2 for j in reversed(range(n)) for k in (1, 0))); T.append(tones[0])
    add(T, V, F, False, M)


def bunch(c, n, r, h, seed, spread=.55, tones=ICE, edge='edge', M=None, back=False, k=6):
    """a druse: the tallest in the middle, the others lean out"""
    R = random.Random(seed)
    for i in range(n):
        a = i * 2.4 + R.uniform(-.3, .3); d = r * math.sqrt(i / n); hh = h * (1 - .62 * (i / n) ** .8) * R.uniform(.85, 1.1)
        if back and math.sin(a) > .3:
            a = -a
        x, y = math.cos(a) * d, math.sin(a) * d; l = spread * d / max(r, .1) * hh
        crystal((c[0] + x, c[1] + y, c[2]), (c[0] + x + math.cos(a) * l, c[1] + y + math.sin(a) * l, c[2] + hh), hh * R.uniform(.11, .15) + .25, k if i < 3 else 5, seed * 31 + i, tones, edge, M)


# ---------------------------------------------------------------------------- shadows of sleepers, drawn flat in the ice
def flat(y, M=None, k=.06):
    q = Matrix.Translation((0, y, 0)) @ Matrix.Diagonal((1, k, 1, 1)); return M @ q if M else q


def sh_dragon(M):
    """a dragon asleep on its haunches: horned head bowed to the left, wings half open, the tail round its feet (18 wide, 31 high)"""
    S = 'shadow'; H = lambda pts: hull(S, [(x, y, z) for x, z in pts for y in (-1, 1)], M)
    H(((-3, 15), (2, 17), (4.6, 11), (4, 4), (-2, 3), (-4, 8))); horn(S, [(0, 0, 13), (3.4, 0, 18.4), (3.4, 0, 23), (.6, 0, 26)], 2.7, 6, 4, M, .5)
    H(((2, 27.4), (-1.6, 27.6), (-7.4, 23.4), (-7.6, 21.8), (-4, 22), (1, 23.6))); H(((-1, 22.8), (-6, 20.4), (-5.6, 19.8), (1, 21.8)))
    for a in ((1, 26.8, 4.6, 29.4, 8, 29.6), (.4, 27.2, 2.6, 30.6, 5.4, 32.4)):
        horn(S, [(a[0], 0, a[1]), (a[2], 0, a[3]), (a[4], 0, a[5])], .85, 5, 3, M, .08)
    plate(S, [(2, 15), (5.6, 21.6), (8.9, 26.6), (9.4, 19.4), (8.2, 16.6), (9, 12.4), (7.2, 10.6), (7.4, 6.4), (4, 9)], -1, 1, M)
    plate(S, [(-2.4, 14), (-5, 17.6), (-9, 18.4), (-9.2, 12), (-7.4, 12.6), (-7.6, 7.6), (-5.6, 9.4), (-4.4, 5.4), (-3, 9)], -1, 1, M)
    for x in (-2.4, 2.6):
        H(((x - 1.5, 5), (x + 1.5, 5), (x - 2.6, .6), (x + 1.2, .6), (x - 2.4, 0), (x + 1, 0)))
    horn(S, [(3.4, 0, 5), (7.8, 0, 1.6), (4, 0, -1.6), (-4, 0, -1.6), (-8.6, 0, 1.4), (-7, 0, 4.4)], 1.7, 6, 4, M, .08)


def sh_curled(M):
    """a dragon asleep on the ground: the hump of its back, folded wings, the neck bent down to the head (40 wide, 17 high)"""
    S = 'shadow'; H = lambda pts: hull(S, [(x, y, z) for x, z in pts for y in (-1, 1)], M)
    H(((-11, .6), (-11.6, 4.6), (-8, 9.4), (-1, 10.6), (5, 7.6), (6.6, .6))); plate(S, [(-9, 8), (-13.6, 14.4), (-7.4, 12), (-6, 17), (-2.2, 12.2), (1.6, 14.6), (4.6, 8), (0, 6)], -1, 1, M)
    horn(S, [(3.4, 0, 5.6), (7.6, 0, 9.6), (12, 0, 9), (13.4, 0, 4.6)], 2.7, 6, 4, M, .62); H(((11.6, 4.8), (14.6, 5), (20, 2.7), (21, 1.4), (20, .6), (12, .6)))
    horn(S, [(13, 0, 4.8), (15.2, 0, 7), (14.6, 0, 9.6)], .7, 5, 3, M, .1); horn(S, [(14.2, 0, 4.6), (17, 0, 6), (17.4, 0, 8)], .6, 5, 3, M, .1)
    horn(S, [(-9, 0, 2.6), (-15, 0, 1.2), (-19, 0, 2.4), (-18.4, 0, 5.6)], 2.0, 6, 4, M, .08); H(((4, .4), (10, .4), (9, 2.2), (5, 2.6)))


def sh_wyrm(M):
    """a wyrm wound in a spiral up the ice"""
    P = [(math.cos(t) * (6.6 - t * .24), 0, 1 + t * 1.75) for t in [i * .42 for i in range(36)]]
    tube('shadow', P, [.5 + 1.9 * min(1, i / 14) for i in range(36)], 5, True, M)
    x, _, z = P[-1]; hull('shadow', [(x + a, y, z + b) for a, b in ((-2.2, -1), (2, -1.4), (3.4, 3.4), (1, 6), (-1, 6), (-3, 3.4)) for y in (-1, 1)], M)
    for k in (-1, 1):
        horn('shadow', [(x + k * 2, 0, z + 1), (x + k * 5, 0, z + 1), (x + k * 6.4, 0, z - 1.6)], .8, 5, 3, M, .1)


def sh_giant(M):
    """a guardian half born: horned head, wide shoulders, long arms"""
    S = 'shadow'
    hull(S, [(x, y, z) for x, z in ((-6.6, 19), (6.6, 19.4), (5, 23), (-5.4, 23), (3.6, 8), (-3.6, 8)) for y in (-1, 1)], M)
    hull(S, [(x, y, z) for x, z in ((-1.9, 22), (1.9, 22), (2.4, 25.6), (1.2, 28), (-1.2, 28), (-2.4, 25.6)) for y in (-1, 1)], M)
    for k in (-1, 1):
        horn(S, [(k * 1.6, 0, 26.4), (k * 4.6, 0, 27.6), (k * 5.6, 0, 31.6)], .9, 5, 3, M, .1)
        horn(S, [(k * 6, 0, 21), (k * 7.8, 0, 14), (k * 6.4, 0, 8), (k * 6.8, 0, 4)], 1.8, 6, 3, M, .6)
        horn(S, [(k * 2.4, 0, 9), (k * 3.6, 0, 3), (k * 3.2, 0, -3)], 2.2, 6, 3, M, .7)


def colossus(seed, shade, lean=(0, -14), H=50, r=14.5, friends=3, warm=False):
    """a colossal crystal from the floor into the ceiling, leaning over the hall: a glowing heart, a sleeper before it, a clear skin"""
    R = random.Random(seed); t = Vector((lean[0], lean[1], H)).normalized(); zx = t.cross(Vector((0, 1, 0))).normalized(); yx = t.cross(zx)
    M = Matrix((zx.to_4d(), yx.to_4d(), t.to_4d(), (0, 0, 0, 1))).transposed()
    for c in range(3):
        M[3][c] = 0
    if M.determinant() < 0:
        M = M @ Matrix.Diagonal((-1, 1, 1, 1))
    if (M @ Vector((0, 1, 0))).y < 0:
        M = M @ Matrix.Rotation(pi, 4, 'Z')
    M = M @ Matrix.Diagonal((1.3, 1, 1, 1)); n = 6; A = [2 * pi * j / n + R.uniform(-.07, .07) for j in range(n)]; w = .032
    sh = [H * q for q in (.66, .56, .54, .62, .74, .84)]; tp = (3.6, 2, H + 5)  # a facet of the point begins at another height on every edge; facet 4 looks to the front
    # inner heart: bands of light, violet at the foot, turquoise, night at the top
    tone = ('vdim', 'vmid', 'vglow', 'vhot') if warm else ('dim', 'glow2', 'glow', 'hot'); e = lambda j, d=0: Vector((math.cos(A[j % n] + d) * r * .95, math.sin(A[j % n] + d) * r * .95, 0))
    for j in range(n):  # the inside: a mosaic of facets, a halo of light round the sleeper
        nu, nv = (1, 2) if j < 3 else (5, 9) if j == 4 else (3, 7); V, F, T = [], [], []
        for i in range(nv + 1):
            for k in range(nu + 1):
                u = k / nu; p = e(j).lerp(e(j + 1), u); z0, z1 = -5, sh[j] + (sh[(j + 1) % n] - sh[j]) * u; q = 0 < i < nv and 0 < k < nu
                w2 = (i + (R.uniform(-.34, .34) if q else 0)) / nv; p += (e(j + 1) - e(j)) * (R.uniform(-.3, .3) / nu if q else 0); V.append((p.x, p.y, z0 + (z1 - z0) * w2))
        V.append((tp[0] * .97, tp[1] * .97, tp[2] - .6)); top = nv * (nu + 1)
        for i in range(nv):
            for k in range(nu):
                a, b, c, d = i * (nu + 1) + k, i * (nu + 1) + k + 1, (i + 1) * (nu + 1) + k + 1, (i + 1) * (nu + 1) + k
                F += [(a, b, c), (a, c, d)] if (i + k) % 2 else [(a, b, d), (b, c, d)]
        F += [(top + k, top + k + 1, len(V) - 1) for k in range(nu)]
        for f in F:
            m = sum((Vector(V[i]) for i in f), Vector()) / 3; x = (m - (e(j) + e(j + 1)) / 2); x.z = 0
            l = 1.12 - (x.length / 13) ** 2 - ((m.z - 16) / 21) ** 2 + R.uniform(-.17, .17) - (.38 if j in (3, 5) else 0)
            T.append('deep' if j < 3 or l < -.12 else tone[min(3, max(0, int(l * 4)))])
        add(T, V, F, False, M, flip=False)
    d = -r * .95 * math.cos(pi / 6)
    shade(M @ flat(d - .45, k=.08) @ at(0, 0, 3.5, s=(.82, 1, .95)))
    # bright edges
    P = lambda j, d, z, k=1: (math.cos(A[j % n] + d) * r * k, math.sin(A[j % n] + d) * r * k, z)
    V, F = [], []
    for j in range(n):
        o = len(V); V += [P(j, -w, -5), P(j, w, -5), P(j, 0, -5, .93), P(j, -w, sh[j]), P(j, w, sh[j]), P(j, 0, sh[j] - .6, .93), tp]
        F += [(o, o + 1, o + 4, o + 3), (o + 1, o + 2, o + 5, o + 4), (o + 2, o, o + 3, o + 5), (o + 3, o + 4, o + 6), (o + 4, o + 5, o + 6), (o + 5, o + 3, o + 6)]
    add('edge', V, F, False, M, flip=False)
    for j in range(n):  # the shoulders
        tube('light', [P(j, 0, sh[j]), P(j + 1, 0, sh[(j + 1) % n])], .32, 3, False, M, caps=False)
    for i in range(friends):  # younger crystals at its foot
        s = (-1, 1, -1, 1)[i] * (1 if seed % 2 else -1); x = s * (r * 1.12 + 1.5 + 5.5 * (i // 2)); hh = (37, 20, 15, 8)[i] * R.uniform(.92, 1.08)
        crystal((x, 1.5 - i, -4), (x + s * (6 + i * 2), -5 - i * 1.5, hh), 5.4 - i * 1.3, 6, seed * 7 + i, ('navy', 'deep', 'mid') if i % 2 else ICE)
    for i in range(7):
        a = pi + pi * (i + .5) / 7; x, y = math.cos(a) * (r * 1.25), math.sin(a) * (r * .86 + 1); hh = R.uniform(3, 6.5)
        crystal((x, y, -3), (x + math.cos(a) * 1.8, y + math.sin(a) * 1.8, hh), R.uniform(.9, 1.5), 5, seed * 9 + i, ('deep', 'violet', 'lilac') if i % 3 == 0 else ('deep', 'mid', 'light'))
    rock('snow', (0, 1, -.6), (r * 1.3 + 5, r * .95, 1.7), seed, 14)


def heart():
    """the Heart of the Glacier, high under the dome of the hall: a lit crystal held by spokes of ice that run up into the rock (z 27 .. 66)"""
    n = 7; R = random.Random(5); prof = [(.3, 27.5), (4.6, 33.5), (7.4, 40), (6.8, 47), (3.4, 53), (.3, 57)]; band = ['vhot', 'vglow', 'vglow', 'vglow', 'dim']
    for k, cols in ((.72, band), (1, None)):
        V = [(math.cos(2 * pi * (j + .5 * (i % 2)) / n) * a * k, math.sin(2 * pi * (j + .5 * (i % 2)) / n) * a * k, 42 + (z - 42) * (.8 + .2 * k)) for i, (a, z) in enumerate(prof) for j in range(n)]; F, T = [], []
        for i in range(5):
            for j in range(n):
                a, b, c, d = i * n + j, i * n + (j + 1) % n, i * n + n + j, i * n + n + (j + 1) % n
                F += [(a, b, c), (b, d, c)] if i % 2 == 0 else [(a, b, d), (a, d, c)]; T += [band[i], 'vhot' if (j + i) % 5 == 0 else band[i]]
        if cols:
            add(T, V, F, False)
        else:
            add('skin', V, F, False); E = {tuple(sorted((f[i], f[(i + 1) % 3]))) for f in F for i in range(3)}
            for a, b in sorted(E):
                if (Vector(V[a]) - Vector(V[b])).length > 1:
                    tube('edge', [V[a], V[b]], .2, 3, False, caps=False)
    for i in range(9):  # spokes: up and out into the dome
        a = 2 * pi * i / 9 + R.uniform(-.15, .15); c, s = math.cos(a), math.sin(a); L = R.uniform(33, 42); z = 43 + (i % 3) * 3
        crystal((c * L, s * L, 66 - i % 2 * 2), (c * 3.4, s * 3.4, z - 4), 2.5 if i % 2 else 1.7, 6, 300 + i, ('navy', 'deep', 'mid', 'light') if i % 3 else ('navy', 'violet', 'lilac'), base=1.25, tip=.12)
        if i % 3 == 0:
            crystal((c * 4, s * 4, 40), (c * 14, s * 14, 31 + i % 2 * 4), 1.5, 6, 330 + i, ('deep', 'mid', 'light'))
    crystal((0, 0, 68), (.6, 0, 50), 3.6, 6, 350, ('navy', 'deep', 'mid'), base=1.3, tip=.3)


def beam():
    """a giant prism from wall to vault, 62 long; its middle at 0"""
    crystal((-33, 0, -11), (31, 0, 12), 2.9, 6, 5, ('navy', 'deep', 'mid', 'light'), 'edge', tip=.1, base=.9, w=.07)
    crystal((-28, 2.4, -13), (4, 5.5, 6), 1.7, 6, 8, ('navy', 'violet', 'lilac'), 'edge')


def grove():
    """a whole stretch of wall in crystal, 46 wide, 31 high, bent with the wall"""
    R = random.Random(17); Y = lambda x: x * x * -.0068 + 2.5
    for i in range(17):
        x = -21 + 42 * i / 16 + R.uniform(-.8, .8); h = (9 + 17 * abs(math.sin(i * .83 + .6)) ** 1.6 + 6 * (i in (5, 11))) * R.uniform(.9, 1.1); y = Y(x) + R.uniform(-1.2, 1); lx = x * .16 + R.uniform(-4, 4)
        crystal((x, y, -3.5), (x + lx, y - h * R.uniform(.1, .3), h), h * .085 + .8, 6 if h > 14 else 5, 500 + i, (ICE, ICE, ('navy', 'violet', 'violet', 'mid'))[i % 3])
    for i in range(11):
        x = -20 + 4 * i + R.uniform(-1, 1); y = Y(x) - 3.6 - R.uniform(0, 1.6); h = R.uniform(2, 5.4)
        crystal((x, y, -2), (x + R.uniform(-1.4, 1.4), y - h * .4, h), .55 + h * .1, 5, 540 + i, ('glow', 'hot') if i in (4, 8) else ('deep', 'mid', 'light'), 'hot' if i in (4, 8) else 'edge')
    for i in range(4):
        x = -16 + 10.6 * i; rock('snow', (x, Y(x) - 1.4, -.9), (7.4, 4.6, 1.9), 20 + i, 11)


def cluster():
    """a druse at a wall, 16 wide, 15 high"""
    bunch((0, 2, -2.5), 9, 7, 17.5, 3, .42, back=True); rock('snow', (0, 1.5, -1), (8.6, 6, 1.7), 3, 12)
    for i, x in enumerate((-5.5, 2.4, 6)):
        crystal((x, -4.6, -2), (x * 1.25, -7, 2.5 + i % 2), .7, 5, 60 + i, ('vglow', 'vhot'), 'vhot')


def cluster2():
    """violet spears with a glowing foot, 13 wide, 21 high"""
    bunch((0, 2, -3), 7, 5, 24, 8, .3, ('navy', 'violet', 'deep', 'lilac'), back=True)
    for i, (x, y, h) in enumerate(((-3.4, -3.6, 5), (1.2, -4.4, 6.6), (4.2, -2.6, 4))):
        crystal((x, y, -2), (x * 1.3, y - 1.6, h), .9, 5, 40 + i, ('glow', 'hot'), 'hot')
    rock('snow', (0, 1.5, -1), (7, 5.4, 1.6), 5, 12)


def druse():
    """the ceiling's answer: a bunch of points hanging down, 16 across, 15 long; its root at 0"""
    bunch((0, 0, -4), 10, 7.5, 17, 12, .32, ('navy', 'deep', 'mid', 'light'), M=at(rx=180)); crystal((1, -1, 3), (2, -2, -11), 1.1, 5, 77, ('glow', 'hot'), 'hot')


def icicles():
    """a curtain of icicles from the ceiling, 24 wide; its root at 0 (3 in the rock)"""
    R = random.Random(4)
    for i in range(15):
        x = -12 + 24 * (i + .5) / 15 + R.uniform(-.5, .5); y = R.uniform(-1.6, 1.6); L = 3 + 10 * abs(math.sin(i * 1.13 + .5)) * R.uniform(.7, 1.1); r = .42 + L * .075
        lathe(('mid', 'light', 'edge', 'light')[i % 4], [(r * 1.5, 3), (r, 0), (r * .8, -L * .4), (r * .5, -L * .75), (.03, -L)], 6, at(x, y, 0))
    rock('light', (0, 0, 1.6), (12.6, 3, 1.5), 9, 14)


def ledge():
    """a frozen overhang high on a wall, 50 wide, bent with it: snow on top, a fringe of icicles, 14 deep; its foot at 0 (hangs at 0 .. -13)"""
    R = random.Random(8); n = 14; Y = lambda x: x * x * -.0072; V, F, T = [], [], []
    for i in range(n + 1):
        x = -25 + 50 * i / n; o = 5.4 * math.sin(pi * i / n) ** .6 * R.uniform(.7, 1.15) + .4; h = 1.5 * math.sin(i * 1.1); y = Y(x)
        V += [(x, y + 8, h - 5.5), (x, y - o * .55, h - 3.2), (x, y - o, h - .6), (x, y - o * .9, h + .6), (x, y + 8, h + 3.6)]
    for i in range(n):
        for k in range(4):
            a = i * 5 + k; F += [(a, a + 5, a + 6), (a, a + 6, a + 1)]; T += [('deep', 'mid', 'edge', 'edge')[k]] * 2
    add(T, V, F, False, None, flip=False)
    for i in range(19):
        j = 1 + int(i / 19 * (n - 1)); a = Vector(V[j * 5 + 1]).lerp(Vector(V[j * 5 + 2]), .3 + .5 * (i % 2)); L = 2 + 9.5 * abs(math.sin(i * .77 + .4)) ** 1.5; r = .5 + L * .075
        lathe('edge' if i % 3 == 0 else 'mid', [(r * 1.4, a.z + 1.6), (r, a.z - .2), (r * .6, a.z - L * .6), (.03, a.z - L)], 6, at(a.x + R.uniform(-1, 1), a.y + .3, 0))


def flow():
    """a frozen flow down a wall, 26 wide, 32 high: folds of ice, a lit crack in the depth"""
    R = random.Random(11); n = 13
    for lay, (m, y, r, z1) in enumerate((('deep', 1.6, 2.3, 33), ('mid', -.2, 1.5, 31), ('light', -1.4, .75, 27))):
        for i in range(n - lay * 2):
            x = -12.4 + lay * 2 + (i + .5) * 24.8 / n + R.uniform(-.5, .5); q = r * R.uniform(.75, 1.3); z = z1 * (1 - .22 * abs(x) / 12) + R.uniform(-3, 2); lo = -3 if R.random() < .72 else R.uniform(4, 14)
            tube(m, [(x, y, lo), (x + R.uniform(-.5, .5), y - R.uniform(.4, 1.5), lo + (z - lo) * .3), (x + R.uniform(-.6, .6), y - .4, lo + (z - lo) * .72), (x * .97, y + 2.5, z)], [q * (1.5 if lo < 0 else .1), q, q * .85, q * .6], 6)
    rock('snow', (0, 0, -.8), (13.4, 4.6, 2), 6, 12); plate('dim', [(-10, 1), (10, 1), (8, 26), (-7, 28)], 1.3, 1.9)


def mouth():
    """a frozen way: columns of ice at both sides, a fringe of icicles, a few crystals; clear 25 wide, 20.5 high; whole 38 x 30"""
    R = random.Random(2); A = [-.6 + (pi + 1.2) * i / 18 for i in range(19)]; X = lambda a, r: math.cos(a) * r if math.sin(a) > 0 else math.copysign(r, math.cos(a))
    tube('deep', [(X(a, 16.2), 1.2, 10 + math.sin(a) * 15.8) for a in A], [3 + .7 * math.sin(i * 1.7) for i in range(19)], 7, False)
    tube('mid', [(X(a, 14.8), -1.1, 10.2 + math.sin(a) * 14.4) for a in A], [1.35 + .4 * math.sin(i * 2.3) for i in range(19)], 6)
    for k in (-1, 1):
        for i in range(6):
            x = k * (15.1 + i * 1.2); top = 13 + R.uniform(0, 9) + (3 if i < 3 else -2); r = R.uniform(.8, 1.4)
            tube(('light', 'deep', 'mid')[(i + (k > 0)) % 3], [(x, -1.6 - R.uniform(0, 1.4), -3), (x + R.uniform(-.3, .3), -2.0, top * .4), (x * .985, .2, top)], [r * 1.5, r, .25], 6)
        rock('snow', (k * 18.4, -1.8, -.6), (4.6, 4, 2), 8 + k, 10)
    for i in range(13):
        a = pi * (.2 + .6 * i / 12); x, z = math.cos(a) * 13.4, 10 + math.sin(a) * 13.9; L = min(z - 15, .9 + 3.4 * abs(math.sin(i * 1.9)))
        if L > .4 and abs(x) < 9:
            lathe("light", [(.62, z + 1.4), (.42, z), (.03, z - L)], 5, at(x, -1.2 + i % 2 * .8, 0))
    for i, (a, L, r) in enumerate(((1.02, 10, 2.3), (1.3, 7, 1.6), (.78, 6.4, 1.5), (2.5, 7.4, 1.9), (2.74, 5, 1.3))):
        x, z = math.cos(a) * 14, 10 + math.sin(a) * 14.6; crystal((x, 1, z), (x + math.cos(a) * L * .8, -3.4, z + math.sin(a) * L * .8 + 1.4), r, 6, 100 + i, ('navy', 'deep', 'mid'), caps=True, tip=.3)


def cliff(seed):
    """a wall of the Crevasse, 40 long, 44 high: beds of old ice, darker with depth, leaning out over the way"""
    R = random.Random(seed); n = 9; zs = [-3, 4, 9, 15.5, 21, 28, 35, 45]; col = ['navy', 'deep', 'navy', 'mid', 'deep', 'light', 'mid']
    base = [math.sin(i * 1.3 + seed) * 1.5 + R.uniform(-1, 1) for i in range(n + 1)]
    lean = lambda z: -11.5 * max(0, (z - 3) / 42) ** 1.7
    for b in range(7):
        o = R.uniform(-.9, .9) - (.9 if b % 2 else 0); V, F = [], []
        for z, s in ((zs[b], .25), (zs[b] + .8, 0), (zs[b + 1] - .5, 0), (zs[b + 1], .4)):
            for i in range(n + 1):
                q = R.uniform(-.5, .5) if i % 2 else 0
                V.append((-20 + 40 * i / n, base[i] * (1 - .05 * b) + o + lean(z) + s + q, z + math.sin(i * .9 + b) * .5))
        F = [(k * (n + 1) + i, k * (n + 1) + i + 1, (k + 1) * (n + 1) + i + 1, (k + 1) * (n + 1) + i) for k in range(3) for i in range(n)]
        add([col[b]] * (2 * n) + [('mid' if col[b] == 'deep' else 'deep') if b in (3, 5) else col[b]] * n, V, F, False, None, flip=False)
        if b in (1, 3, 5):  # snow on the ledges
            V = [(-20 + 40 * i / n, base[i] * (1 - .05 * b) + o + lean(zs[b + 1]) + d, zs[b + 1] + dz + math.sin(i * .9 + b) * .5) for d, dz in ((-.35, -.35), (-.2, .35), (3, .55)) for i in range(n + 1)]
            add('snow', V, [(k * (n + 1) + i, k * (n + 1) + i + 1, (k + 1) * (n + 1) + i + 1, (k + 1) * (n + 1) + i) for k in range(2) for i in range(n)], False, None, flip=False)
    for s in (-1, 1):  # the ends
        V = [(s * 20, lean(z) + (base[0] if s < 0 else base[-1]), z) for z in zs] + [(s * 20, 9, z) for z in zs]; k = len(zs)
        add('deep', V, [(i, i + 1, k + i + 1, k + i) if s > 0 else (i + 1, i, k + i, k + i + 1) for i in range(k - 1)], False, None, flip=True)
    x = R.uniform(-8, 8); P = [(x, -.4, 1)]  # one lit vein
    P = [(x + math.sin(i * 1.9 + seed) * 1.6, base[4] + lean(z) - 1.5, z) for i, z in enumerate((5, 9, 13, 18, 22, 27))]; tube('glow', P, [.03, .26, .42, .3, .2, .02], 4, False)
    for i in range(11):  # icicles under the ledges
        k = 4 if i % 3 else 6; u = i / 10; z = zs[k] + .3; L = R.uniform(1.4, 4.2); lathe('mid', [(.5, z + .8), (.34, z - .4), (.03, z - L)], 5, at(-18 + 36 * u, base[min(n, int(u * n))] + lean(z) - 1.2, 0))
    for i in range(6):
        rock('snow', (-17 + 7 * i, -2 + R.uniform(-1, 1), -.9), (R.uniform(4, 6), 3.4, R.uniform(1.8, 3)), seed * 5 + i, 9)


# ------------------------------------------------------------------------------------------------------------- bones
def ribs(broken=0):
    """a pair of ribs over the hall: feet 57 to each side, top 46 (scaled in place.json); broken = both snapped high over the ways"""
    P = [(1.6, 0, 45), (9, -.6, 47.6), (21, -1, 47), (34, -.8, 42.4), (45.6, 0, 34), (53.6, .4, 23), (57.4, .6, 11), (57.6, 0, 0), (55.6, 0, -6)]
    for k in (-1, 1):
        q = curve([(k * x, y, z) for x, y, z in P], 2); n = len(q); r = [2.5, 2.1, 1.7, 1.65, 1.7, 1.8, 1.9, 2.0, 2.0, 1.95, 1.85, 1.75, 1.65, 1.6, 1.6, 1.7, 1.6]
        cut = (10 if k < 0 else 8) if broken else n
        tube('bone', q[:cut], r[:cut], 7, flat=.78); e = q[cut - 1]
        if broken:
            for i in range(4):
                a = i * 1.7; d = (q[cut - 1] - q[cut - 2]).normalized(); s = Vector((math.cos(a) * .9, math.sin(a) * .9, 0)); tube('bone2', [e + s - d * 2, e + s * .7 + d * (1 + i % 2 * 1.6)], [.75, .05], 4, False)
        tube('bone2', [p + Vector((k * -.5, -1.0, -.5)) for p in q[2:cut - 1:1]], [.35] * (cut - 3), 4)  # the groove
        for i in range(3, min(cut - 1, 12), 2):  # ice that has dripped from the bone
            L = 2.2 + 3.4 * abs(math.sin(i * 2.3 + k)); lathe('light', [(.75, .2), (.5, -1.2), (.03, -1.2 - L)], 5, at(*q[i]))
        if not broken:
            rock('snow', (k * 57.2, 0, -.5), (5, 5, 2.4), 3 + k, 10); crystal((k * 58, -2.4, -2), (k * 55.6, -4.4, 6.5), 1.1, 5, 20 + k, ('deep', 'mid', 'light')); crystal((k * 60, 2, -2), (k * 59, 1, 10), 1.5, 5, 25 + k, ('navy', 'violet', 'lilac'))


def spine():
    """the backbone, 132 long along x, top of the hall: its middle at 47; both ends go down into the rock"""
    Z = lambda x: 47.5 - (abs(x) / 66) ** 2.6 * 13; n = 19
    for i in range(n):
        x = -64 + 128 * i / (n - 1); a = math.degrees(math.atan2(Z(x + 1) - Z(x - 1), 2)); s = 1.12 - .3 * (abs(x) / 66); M = at(x, 0, Z(x), ry=-a, s=s)
        lathe('bone', [(2.3, -2.7), (1.75, -.9), (1.75, .9), (2.4, 2.7), (.2, 2.9)], 8, M @ at(ry=90))
        hull('bone', [(-1.6, -.45, 1), (1.6, -.45, 1), (-1.6, .45, 1), (1.6, .45, 1), (-2.6, 0, 8.4), (-.6, 0, 9.2)], M)
        for k in (-1, 1):
            hull('bone', [(-1.1, k * 1.2, -.6), (1.1, k * 1.2, -.6), (0, k * 1.2, 1), (-.6, k * 5.2, -1.6), (.6, k * 5.2, -1.6), (0, k * 5, -.4)], M)
        if i % 3 == 1:
            lathe('light', [(1, 0), (.7, -2.6), (.03, -5 - i % 4)], 5, at(x + 1, .6, Z(x) - .6))
    P = [(x, .2, Z(x) + .2) for x in [-60 + 6 * i for i in range(21)]]; tube('glow', P, .85, 5)


def skull():
    """the dragon's skull over the way to the gate, jaws open: clear 30 wide, 21 high under the teeth; 46 long, horns 66 wide"""
    B = 'bone'; SH[0] = Matrix(((1, 0, 0, 0), (0, 1, 0, 0), (0, .125, 1, 0), (0, 0, 0, 1)))  # the head hangs down towards the way
    # the dark inside: seen in the sockets and behind the teeth
    hull('void', [(x * k, y, z) for x, y, z in ((9, 4, 25), (11.5, -6, 25), (8.6, -20, 26), (6, -36, 27), (10.6, 4, 37), (11, -8, 38), (7.4, -20, 34.5), (4.5, -36, 31)) for k in (-1, 1)])
    # snout: a loft from the face to the beak
    S = [(-19.5, 9.6, 26.6, 36.2), (-25, 8.4, 26.2, 35), (-31, 7.6, 25.8, 33.6), (-37, 7.6, 25.2, 33.2), (-42, 7.2, 24.4, 32.6), (-46, 5, 23.4, 30.6), (-48.4, 2.2, 22, 27.6)]
    V, F, n = [], [], 10
    prof = ((-1, 0), (-1.06, .34), (-.86, .66), (-.42, .9), (-.14, 1), (.14, 1), (.42, .9), (.86, .66), (1.06, .34), (1, 0))
    for y, w, z0, z1 in S:
        V += [(x * w, y, z0 + h * (z1 - z0)) for x, h in prof]
    F = [(i * n + j, i * n + (j + 1) % n, i * n + n + (j + 1) % n, i * n + n + j) for i in range(len(S) - 1) for j in range(n)] + [tuple(range((len(S) - 1) * n, len(S) * n)), tuple(reversed(range(n)))]
    add(B, V, F, False)
    # the cranium
    hull(B, [(x * k, y, z) for x, y, z in ((5, -14, 40), (9.6, -8, 42), (12, 2, 41), (12.6, 8, 35), (11, 8, 26), (3, -20, 37.4), (3, -8, 44), (4, 6, 45)) for k in (-1, 1)])
    for i in range(6):  # a crest of plates down the nose
        y = -4 - i * 6.6; z = (45, 41.6, 37.4, 35.4, 34, 33)[i]; h = (6, 5.4, 4.2, 3.2, 2.6, 2)[i]; hull('bone2', [(-.7, y - 2.2, z - 1.4), (.7, y - 2.2, z - 1.4), (-.8, y + 2.4, z - .6), (.8, y + 2.4, z - .6), (0, y + 3.4, z + h), (0, y + 2, z + h * .8)])
    for k in (-1, 1):
        m = Matrix.Diagonal((k, 1, 1, 1))
        T = lambda c, P, r, n=6, s=3, fl=1: tube(c, [m @ p for p in curve(P, s)], [r[0] + (r[1] - r[0]) * i / ((len(P) - 1) * s) for i in range((len(P) - 1) * s + 1)], n, True, None, True, fl)
        T(B, [(11, 1, 41), (14.4, -8, 41.4), (12, -17, 38.4), (8, -25, 35)], (3.2, 1.5))       # the brow
        T(B, [(14.4, 4, 25), (15.8, -7, 25.8), (12.6, -17, 27.4), (8.6, -24, 28.6)], (2.8, 1.8))  # the cheek
        T(B, [(14.2, -4, 40), (15.8, -5.4, 33), (15.2, -6, 26.6)], (1.9, 1.7))                  # behind the eye
        T(B, [(13, 5, 40), (14.6, 5, 32), (14.4, 4, 24)], (3, 2.8))
        ball('glow', (k * 10.0, -15.4, 32.8), (1.6, 1.6, 1.6), 9, 5)
        hull('void', [(k * x, y, z) for x, y, z in ((2.0, -46.2, 31.6), (4.6, -44.8, 32.2), (5.4, -45.2, 31.2), (3.4, -47.6, 29.6), (2.2, -47.8, 30.2), (3.4, -43, 29))]); T('bone', [(1.4, -47.2, 31.4), (3, -45.6, 32.6), (5.4, -44.4, 32.6), (6.6, -44.4, 30.6)], (.8, .5), 5)  # nostril
        hull('void', [(k * x, y, z) for x, y, z in ((7.6, -24, 34), (8.9, -30, 31.2), (9.2, -25, 29.8), (8.4, -36, 31.6), (8.6, -35, 29.6), (6.6, -29, 31))])
        # horns: two great ones swept up into the ice, one aside
        T('horn', [(8, 2, 43), (15, 6, 49), (25, 9, 52), (36, 8, 60)], (3.4, 1.0), 7); T('horn', [(14, 3, 35), (23, 4, 37), (30, 0, 35), (34, -8, 38)], (2.7, .15), 7, 4); T('horn', [(14.6, 2, 27), (20, 3, 25.6), (24, -1, 22.4)], (1.8, .12), 6)
        for i in range(9):  # teeth: long in front, short behind
            y = -45.6 + i * 3.35; w = (4.3, 7.0, 7.9, 7.9, 7.9, 7.8, 8.2, 8.8, 9.4)[i]; L = (3.4, 5.2, 3.4, 4.8, 3.6, 5, 3.6, 3.6, 2.6)[i]; z = (23.6, 24.6, 25.2, 25.6, 26, 26.2, 26.4, 26.6, 26.8)[i]
            horn('edge' if 0 else 'bone2', [(k * w, y, z + 1.2), (k * (w + .5), y - .3, z - L * .4), (k * (w - .1), y + .7, z - L)], .95 if L > 5 else .7, 5, 2)
        hold, SH[0] = SH[0], None
        # the lower jaw lies open to both sides of the way
        T(B, [(15.4, 3, 28), (18, -2, 21), (20.6, -6, 12), (21.8, -10.5, 5), (21.6, -15, 2.4), (20.4, -20, 2.8)], (3.6, 1.7), 7, 3, .8)
        for i in range(5):
            y = -19.4 + i * 2.7; L = (6.8, 4, 5.4, 3.8, 3)[i]; z = (3, 3, 3.6, 5.4, 9)[i]; x = (20.5, 21.2, 21.6, 21.8, 21.4)[i]; horn('bone2', [(k * x, y, z), (k * (x + .5), y - .6, z + L * .6), (k * (x - .3), y - .2, z + L)], .9 if L > 5 else .66, 5, 2)
        crystal((k * 27, 0, -3), (k * 30, -4, 16), 2.2, 6, 5 + k, ('navy', 'violet', 'lilac')); crystal((k * 27, -6, -3), (k * 30, -10, 8), 1.6, 6, 9 + k)
        SH[0] = hold
        crystal((k * 5, 2, 42), (k * 6, -4, 53), 1.7, 5, 15 + k, ('deep', 'mid', 'light'))
    hull('void', [(k * x, y, z) for x, y, z in ((6.6, -20, 26.4), (5.4, -30, 25.8), (5.4, -38, 25), (4.6, -43, 24.2), (0, -45, 23.8), (4, -30, 25.3), (4, -22, 25.8)) for k in (-1, 1)])  # the dark palate
    for i in range(7):  # ice on the upper jaw
        lathe('light', [(.6, .5), (.36, -1), (.03, -2.4 - i % 3)], 5, at((-1) ** i * (4 + i * .7), -40 + i * 5.4, 26))
    SH[0] = None


def wing():
    """a wing frozen to the wall, 44 wide, 40 high: the arm up, four fingers down, torn skin of ice between them"""
    W = Vector((-9, -4, 34)); tips = [(-23, -1, 4), (-9, -1.6, -2), (6, -1.6, -2), (18, -1, 3)]
    tube('bone', curve([(21, 5, 20), (16, 0, 26), (10, -3, 30)], 3), [2.6, 2.2, 1.9, 1.8, 1.8, 1.9, 2.2], 7); tube('bone', curve([(10, -3, 30), (0, -5, 34.6), W], 3), [2.3, 1.8, 1.5, 1.4, 1.4, 1.5, 2.1], 7)
    horn('horn', [W, (-12, -6, 38), (-11.4, -8, 42)], 1.4, 6, 3); L = []
    for i, t in enumerate(tips):
        t = Vector(t); mid = (W + t) / 2 + Vector(((-6, -3, 2.4, 6)[i], -2.4, 3.4)); P = curve([W, mid, t], 5); L.append(P)
        tube('bone', P, [1.35 - .95 * j / 10 + (.35 if j == 5 else 0) for j in range(11)], 6)
    for i in range(3):  # skin, torn at the hem
        a, b = L[i], L[i + 1]; V, F = [], []; R = random.Random(i); end = (9, 7, 8)[i]
        for j in range(end + 1):
            sag = math.sin(pi * .5 * j / end) * 2.2
            for k in range(5):
                u = k / 4; p = a[j].lerp(b[j], u); p.y += sag * math.sin(pi * u); p.z += (3.4 * math.sin(pi * u) + R.uniform(-1.6, 1.6) * (0 < k < 4)) * (j == end); V.append(p)
        F = [(j * 5 + k, j * 5 + k + 1, j * 5 + k + 6, j * 5 + k + 5) for j in range(end) for k in range(4) if not (j > 3 and (i * 5 + j * 3 + k * 2) % 11 == 0)]
        add('membrane', V, F, False, None, flip=False); add('membrane', [v + Vector((0, .08, 0)) for v in V], F, False, None, flip=True)
    for i in range(9):
        P = L[i % 4][3 + i % 3]; lathe('light', [(.5, .3), (.3, -1), (.03, -3 - i % 3 * 1.5)], 5, at(*P))
    rock('snow', (-2, 1, -1), (22, 5, 2.4), 4, 14)


# ------------------------------------------------------------------------------------------------- hatchery and burrows
def egg(c, h, seed, M=None, hatch=False, tilt=0):
    """a dragon's egg in overlapping dark scales; the light of the young one shows between them, strongest in the middle"""
    q = at(*c, ry=tilt); q = M @ q if M else q; r = h * .37; R = random.Random(seed)
    P = lambda t: (r * math.sin(pi * min(.985, max(.02, t))) ** .8 * (1.12 - .32 * t), h * t)
    n = 10; ts = [.03, .2, .36, .52, .68, .84, .97]; V = [(math.cos(2 * pi * j / n) * a, math.sin(2 * pi * j / n) * a, z) for a, z in map(P, ts) for j in range(n)]; F, T = [], []
    for i in range(6):
        for j in range(n):
            F.append((i * n + j, i * n + (j + 1) % n, i * n + n + (j + 1) % n, i * n + n + j)); T.append('vhot' if i in (2, 3) else 'vglow')
    add(T, V, F, True, q); rows, m = 7, 10
    for row in range(rows):
        t0 = .02 + row * .128; g = .88 if row in (2, 3, 4) else .96
        for j in range(m):
            an = 2 * pi * (j + .5 * (row % 2)) / m + R.uniform(-.03, .03); w = pi / m * g; dt = .185 * R.uniform(.93, 1.05); e = lambda t, d, k: (math.cos(an + d) * P(t)[0] * k, math.sin(an + d) * P(t)[0] * k, P(t)[1])
            A = [e(t0, 0, 1.03), e(t0 + dt * .45, -w, 1.03), e(t0 + dt, 0, 1.16 if row < 6 else 1.3), e(t0 + dt * .45, w, 1.03), e(t0 + dt * .55, 0, 1.13)]
            add('scale' if (row + j) % 3 else 'pearl', A, [(0, 4, 1), (1, 4, 2), (2, 4, 3), (3, 4, 0)], False, q, flip=False); add('scale', A, [(0, 1, 2, 3)], False, q, flip=False)


def petals(c, n, r, h, seed, M=None, gap=None):
    """a nest: two rings of crystals opening like a flower"""
    R = random.Random(seed)
    for lay, (k, rr, hh, l) in enumerate(((n, r, h, .75), (n + 3, r + 1.8, h * .62, 1.15))):
        for i in range(k):
            a = 2 * pi * (i + .5 * lay) / k
            q = h * .5 if gap and math.sin(a) < -.55 else hh; q *= R.uniform(.85, 1.15); x, y = math.cos(a), math.sin(a)
            crystal((c[0] + x * rr * .8, c[1] + y * rr * .8, c[2] - 2), (c[0] + x * (rr + q * l), c[1] + y * (rr + q * l), c[2] + q), 1.0 + h * .09, 5, seed * 50 + lay * 20 + i, ('navy', 'violet', 'lilac') if (i + lay) % 3 == 0 else ('deep', 'mid', 'light'), M=M)


def pedestal(n, r, h, seed):
    """roots of crystal that carry a nest"""
    for i in range(n):
        a = 2 * pi * i / n; x, y = math.cos(a), math.sin(a); crystal((x * r * .72, y * r * .72, -h - 4), (x * r * (1.1 + .12 * (i % 2)), y * r * (1.1 + .12 * (i % 2)), 1.6 + i % 3 * .5), r * .3, 5, seed + i, ('navy', 'violet', 'deep') if i % 3 else ('deep', 'mid', 'light'), tip=.25)


def nest():
    """the great clutch: three eggs in an open flower of crystals on a foot of roots, 42 wide, 22 high over its foot (stands 6 down)"""
    R = random.Random(3); pedestal(12, 8.6, 6, 700); rock('snow', (0, 0, -.4), (8.4, 7, 1.6), 2, 14)
    for lay, (k, r0, h, l) in enumerate(((11, 7.6, 11.5, .6), (12, 8.2, 8.4, 1.25), (9, 7.6, 4.4, 1.6))):
        for i in range(k):
            a = 2 * pi * (i + .5 * (lay % 2)) / k; x, y = math.cos(a), math.sin(a); q = h * R.uniform(.88, 1.14); d = l
            if y < -.5:  # low in front: the eggs are seen
                q *= .42; d = .5
            crystal((x * r0 * .8, y * r0 * .8, -2.4), (x * (r0 + q * d), y * (r0 + q * d), q), 1.75 - lay * .25, 5, 750 + lay * 20 + i, ('navy', 'violet', 'lilac') if (i + lay) % 3 == 0 else ('deep', 'mid', 'light'))
    egg((-.2, 1.8, .4), 16.5, 1); egg((-5.2, -2.0, .2), 11, 2, tilt=-10); egg((4.8, -2.2, .2), 12, 3, tilt=9)


def nest2():
    """a small nest: one egg asleep, one already open (15 wide)"""
    pedestal(9, 5.6, 4, 780); rock('snow', (0, 0, -.6), (6, 5.4, 1.4), 6, 12); petals((0, 0, 0), 8, 5.0, 6.4, 9, gap=True); egg((1.6, 1, .2), 9, 5, tilt=5)
    n = 9; q = at(-3.2, -1.4, .2, ry=-14)
    V = [(math.cos(2 * pi * j / n) * a * k, math.sin(2 * pi * j / n) * a * k, z + (1.1 * (j % 2) if i == 3 else 0)) for k in (1, .9) for i, (a, z) in enumerate(((.9, 0), (2.2, 1), (2.6, 2.6), (2.5, 4))) for j in range(n)]
    o = 4 * n; F = [(i * n + j, i * n + (j + 1) % n, i * n + n + (j + 1) % n, i * n + n + j) for i in range(3) for j in range(n)]
    add('pearl', V[:o], F, True, q, flip=False); add('lilac', V[o:], F, True, q, flip=True); add('lilac', V, [(3 * n + j, 3 * n + (j + 1) % n, o + 3 * n + (j + 1) % n, o + 3 * n + j) for j in range(n)], False, q, flip=False)


def burrow():
    """a wyrm's bore: polished rings going back into the dark, 21 wide, 19 high, opening 13.6"""
    n = 18; M = at(0, 0, 7.4, rx=90); R = random.Random(3)
    prof = [(10.2, -2.5), (10.4, 1.2), (9.2, 3), (7.6, 3.1), (6.9, 1.8)]
    lathe('deep', prof, n, M, False, .03, 2)
    y = 1.8; col = ['light', 'mid', 'light', 'mid', 'deep', 'mid', 'deep', 'navy', 'deep', 'navy']
    for i in range(10):  # rings of the bore (seen from inside)
        r0, r1 = 6.9 - i * .16, 6.9 - (i + 1) * .16; V = [(math.cos(2 * pi * j / n) * r, -zz, math.sin(2 * pi * j / n) * r + 7.4) for r, zz in ((r0, y), (r0 + .55, y - .8), (r1, y - 1.7)) for j in range(n)]
        F = [(k * n + j, k * n + (j + 1) % n, k * n + n + (j + 1) % n, k * n + n + j) for k in (0, 1) for j in range(n)]; add(col[i], V, F, False, None, flip=False); y -= 1.7
    add('void', [(math.cos(2 * pi * j / n) * 5.6, -y, math.sin(2 * pi * j / n) * 5.6 + 7.4) for j in range(n)] + [(0, -y, 7.4)], [(j, (j + 1) % n, n) for j in range(n)], False, None, flip=False)
    for i in range(3):  # grooves of the teeth run in a spiral
        P = [(math.cos(a) * (6.75 - .1 * k), -1.6 + k * 1.0, 7.4 + math.sin(a) * (6.75 - .1 * k)) for k, a in enumerate([i * 2.1 + .33 * k for k in range(13)])]; tube('edge', P, [.1] + [.24] * 11 + [.03], 3, False)
    for i, rr in enumerate((10.6, 11.2)):  # the lip, polished by its body, and the ice pushed up round it
        tube(('mid', 'deep')[i], [(math.cos(a) * rr * (1 + .05 * math.sin(3 * a + i)), -1.6 + i * 2.2, 7.4 + math.sin(a) * rr * (1 + .05 * math.sin(3 * a + i))) for a in [2 * pi * j / 20 for j in range(21)]], [1.2 + i * .9 + .4 * math.sin(j * 1.9) for j in range(20)] + [1.2 + i * .9], 6, True, caps=False)
    for a, L in ((.5, 5.4), (.86, 8), (2.2, 7), (2.7, 4.6)):
        x, z = math.cos(a) * 11, 7.4 + math.sin(a) * 11; crystal((x, 2, z), (x + math.cos(a) * L, -2.4, z + math.sin(a) * L), 1.7, 6, int(a * 100), ('navy', 'deep', 'mid') if a != .86 else ('navy', 'violet', 'lilac'))
    for i in range(8):  # shavings pushed out of it
        a = -pi * (i + .5) / 8; rock('light' if i % 3 else 'snow', (math.cos(a) * R.uniform(5, 9), -3 + math.sin(a) * R.uniform(1, 5), .2), (R.uniform(.8, 1.7), R.uniform(.7, 1.3), R.uniform(.5, .9)), i, 7)
    rock('snow', (0, -2.6, -.7), (9, 5, 1.2), 7, 12)


def shedskin():
    """the shed skin of a wyrm along a wall, 62 long: it leaves a bore at x -24, climbs in a loop and ends in the empty mask of the head"""
    Y = lambda x: -.0085 * x * x + 3  # the wall bends round the hall
    P = curve([(-28, 3, 8.6), (-22, -4, 7.6), (-14, -1.6, 3.2), (-6, 0, 6), (1, .4, 12), (8, 0, 12.6), (13, -1.2, 7.6), (17.5, -2.6, 4.2), (23, -5, 4.4)], 5); n = len(P); q, r = [], []
    for i, p in enumerate(P):
        k = min(1, .55 + i / 16) * (1 if i < n - 4 else .92); q.append(p); r.append(3.1 * k * (1.0 if i % 2 else .84))
    tube('shed', q, r, 9, False, caps=False)
    for i in range(2, n - 2, 2):  # belts between the segments, a comb on the back
        t = (P[i + 1] - P[i - 1]).normalized(); u = Vector((0, 0, 1)) - t * t.z; u = u.normalized() if u.length > .2 else Vector((0, -1, 0)); w = t.cross(u)
        tube('lilac', [P[i] + (u * math.cos(a) + w * math.sin(a)) * r[i] * 1.03 for a in [2 * pi * j / 8 for j in range(9)]], .2, 3, False, caps=False)
        hull('violet', [P[i] + u * r[i] * .9 + t * .9, P[i] + u * r[i] * .9 - t * .9, P[i] + u * (r[i] + 2.2) - t * 1.6, P[i] + u * r[i] * .9 + w * .3, P[i] + u * r[i] * .9 - w * .3])
    M = at(23.6, -5.4, 4.2, rz=62, rx=-4)  # the mask: brow, cheeks, open jaws
    hull('shed', [(k * x, y, z) for x, y, z in ((2.7, 1.6, .4), (3, -1.8, 1), (1.7, -7, .4), (2.2, 1.4, 3), (1.6, -2.4, 3.3), (.8, -7.6, 1.3)) for k in (-1, 1)], M)
    hull('shed', [(k * x, y, z) for x, y, z in ((2.6, 1.4, -1.2), (1.6, -6, -3.2), (2.4, 1, -2.4), (1, -6.4, -3.8)) for k in (-1, 1)], M)
    for k in (-1, 1):
        ball('void', (k * 2.5, -2.4, 2), (.5, 1, .62), 7, 4, M); horn('violet', [(k * 2, .6, 2.6), (k * 3.4, 3.4, 4), (k * 3.6, 6.6, 3.8)], .8, 5, 3, M)
        for i in range(4):
            horn('edge', [(k * (1.7 + .2 * i), -6.4 + i * 1.5, .6), (k * (1.7 + .2 * i), -6.3 + i * 1.5, -1.3)], .32, 4, 1, M)


# --------------------------------------------------------------------------------------------------------- the organ
def pipe(m, x, y, z0, z1, r, seed=0, lip=True):
    """an icicle as an organ pipe: a point below, a mouth with a lip, rings of old thaw"""
    L = z1 - z0; prof = [(.04, z0), (r * .34, z0 + r * 1.6), (r * .8, z0 + r * 3.6), (r * .98, z0 + r * 5), (r * .9, z0 + r * 5.4), (r, z0 + L * .45), (r * .93, z0 + L * .47), (r * 1.1, z1)]
    lathe(m, prof, 8, at(x, y, 0, rz=seed * 20), True)
    if lip:
        z = z0 + r * 5.6; hull('void', [(x - r * .46, y - r * .94, z), (x + r * .46, y - r * .94, z), (x, y - r * .97, z + r * 1.9), (x, y - r * .5, z + .3)]); hull('edge', [(x - r * .6, y - r * .86, z - .1), (x + r * .6, y - r * .86, z - .1), (x, y - r * 1.25, z - .5), (x - r * .4, y - r * .7, z - .7), (x + r * .4, y - r * .7, z - .7)])


def organ():
    """the Ice Organ: three towers and two flats of giant icicles, 48 wide, 44 high, light behind the pipes, a frozen fall at its feet"""
    plate('dim', [(-22, 1), (22, 1), (23, 30), (10, 41), (-10, 41), (-23, 30)], 5.4, 6); plate('glow', [(-15, 2), (15, 2), (13, 24), (5, 33), (-5, 33), (-13, 24)], 5, 5.5); plate('vglow', [(-7, 2), (7, 2), (5, 15), (0, 22), (-5, 15)], 4.7, 5.1)
    for i in range(7):   # the great tower
        k = i - 3; pipe('light' if i % 2 == 0 else 'mid', k * 2.75, -5 + abs(k) * 1.35, 5 + abs(k) * 1.9, 46, 1.62 - abs(k) * .1, i)
    for s in (-1, 1):
        for i in range(5):  # flats: the feet rise in a slant
            pipe(('mid', 'deep')[i % 2], s * (10.6 + i * 1.95), 1.6, 9.6 + i * 1.9, 43 - i * 1.2, 1.0, i, i % 2 == 0)
        for i in range(5):  # side towers
            k = i - 2; pipe(('light', 'mid')[i % 2], s * (22.4 + k * 2.1), -1.6 + abs(k) * 1.1, 7 + abs(k) * 1.9, 39 - abs(k), 1.25 - abs(k) * .08, i)
        crystal((s * 16, 1, -3), (s * 15, -3, 9), 2, 6, 11 + s, ('navy', 'violet', 'lilac')); crystal((s * 27, 0, -3), (s * 29, -5, 13), 2.2, 6, 14 + s)
    for i, (r, z, m) in enumerate(((21, 0, 'deep'), (16.5, 1.7, 'mid'), (12, 3.4, 'light'))):  # steps of ice the fall has built
        lathe(m, [(r + .8, -4), (r + .4, z + .5), (r, z + 1.7), (.2, z + 1.8)], 16, at(0, 6, 0, s=(1.2, .82, 1)), False, .04, i)
    for i in range(9):
        a = pi + pi * (i + .5) / 9; x, y = math.cos(a) * 17, 6 + math.sin(a) * 11.6; lathe('edge', [(.8, .5), (.5, 3), (.03, 4 + 2.2 * abs(math.sin(i * 2)))], 5, at(x, y, 0))


def pipes():
    """a flat of the organ for a side wall, 22 wide, 34 high"""
    plate('dim', [(-9, 3), (9, 3), (8, 22), (0, 28), (-8, 22)], 3, 3.5)
    for i in range(9):
        k = i - 4; pipe(('light', 'deep', 'mid')[abs(k) % 3], k * 2.35, -1.4 + abs(k) * .7, 5.5 + abs(k) * 1.7 + (i % 2) * 1.4, 37 - abs(k) * 1.3, 1.35 - abs(k) * .09, i, abs(k) % 2 == 0)
    for i in range(7):
        x = -9 + i * 3; lathe('mid' if i % 2 else 'light', [(1.5, -3), (1, .6), (.03, 3 + 3 * abs(math.sin(i * 1.7)))], 6, at(x, -.6 + i % 2, 0))
    rock('snow', (0, 1, -.8), (12, 4.4, 1.8), 5, 12)


# -------------------------------------------------------------------------------------------------------- the hoard
def coin(x, y, z, r, R, m='goldl', M=None):
    lathe(m, [(r, 0), (r, .28), (.02, .3)], 7, (M or Matrix()) @ at(x, y, z, rz=R.uniform(0, 360), rx=R.uniform(-28, 28)), False)


def heap(w, d, h, seed, coins, M=None):
    """a hill of coins: terraces with a rim that glints"""
    R = random.Random(seed); n = 16; prof = [(1.02, -2), (1, .0), (.86, .16), (.8, .3), (.62, .47), (.56, .62), (.36, .76), (.26, .9), (.02, 1)]; V, F, T = [], [], []
    for i, (r, z) in enumerate(prof):
        for j in range(n):
            a = 2 * pi * j / n; k = 1 + .1 * math.sin(3 * a + seed) + R.uniform(-.05, .05); V.append((math.cos(a) * w * r * k, math.sin(a) * d * r * k, z * h if z > 0 else z))
    for i in range(len(prof) - 1):
        for j in range(n):
            F.append((i * n + j, i * n + (j + 1) % n, i * n + n + (j + 1) % n, i * n + n + j)); T.append('goldl' if R.random() < .16 else 'gold')
    add(T, V, F, False, M)
    for i in range(coins):
        a, t = R.uniform(-pi, 0), R.uniform(.2, 1.12); z = max(.05, h * (1 - t) ** .85) if t < 1 else .1
        coin(math.cos(a) * w * t, math.sin(a) * d * t, z, R.uniform(.55, .85), R, 'silver' if i % 4 == 0 else 'goldl', M)


def goblet(M, m='goldl'):
    lathe(m, [(1, 0), (.9, .25), (.22, .5), (.22, 1.5), (.8, 2), (1.15, 3.2), (1.0, 3.2), (.6, 2.2), (.02, 2)], 8, M)


def chest(M, seed=0):
    """a chest burst by ice, full"""
    box('wood', (0, 0, 1.6), (6.4, 4, 3.2), M)
    for x in (-2.9, 0, 2.9):
        box('iron', (x, 0, 1.62), (.6, 4.2, 3.4), M)
    ball('goldl', (0, 0, 3), (2.9, 1.7, 1.1), 9, 4, M, False); q = M @ at(0, 1.9, 3.3, rx=-62)
    hull('wood', [(x, y, z) for x in (-3.2, 3.2) for y, z in ((0, 0), (0, .5), (-1, 1.5), (-2.8, 1.6), (-3.9, .8), (-3.9, .2))], q)
    for x in (-2.9, 0, 2.9):
        hull('iron', [(x + e, y, z) for e in (-.3, .3) for y, z in ((.05, 0), (.05, .6), (-1, 1.7), (-2.8, 1.8), (-4.05, .9), (-4.05, .1))], q)


def crownm(M, r=2, m='goldl'):
    n = 8
    lathe(m, [(r, 0), (r * 1.05, r * .5), (r * .9, r * .5), (r * .86, 0), (r, 0)], n * 2, M, False)
    for j in range(n):
        a = 2 * pi * j / n; hull(m, [(math.cos(a + d) * r * k, math.sin(a + d) * r * k, z) for d, k, z in ((-.24, 1.04, r * .45), (.24, 1.04, r * .45), (-.24, .9, r * .45), (.24, .9, r * .45), (0, 1.16, r * (1.15 if j % 2 else .9)))], M)
        if j % 2:
            ball('ruby', (math.cos(a) * r * 1.04, math.sin(a) * r * 1.04, r * .26), .26, 5, 3, M)


def hoard():
    """the Ice Hoard: a dragon's bed of gold spilling out of a split wall of ice, 44 wide, 27 high; the print of a claw in the gold"""
    heap(19, 10, 9.4, 3, 34); heap(9, 6, 5, 5, 10, at(-14, -5.5, 0)); heap(7.5, 5.4, 4, 8, 10, at(14.6, -5.4, 0))
    crystal((-13, 7, -4), (-21, -2, 27), 6.6, 6, 31, ('navy', 'deep', 'mid', 'light')); crystal((13, 8, -4), (22, 0, 29), 7.4, 6, 32, ('navy', 'deep', 'mid', 'light')); crystal((0, 11, -4), (3, 5, 33), 6.8, 6, 33, ('navy', 'deep', 'violet', 'mid'))
    crystal((-5.6, 9, -2), (-12, 3, 21), 3.4, 6, 34, ('deep', 'mid', 'light')); crystal((8, 6, 0), (12, -1, 17), 2.6, 6, 35, ('deep', 'mid', 'light')); crystal((-22, 2, -3), (-27, -4, 12), 3, 6, 36)
    for i, (x, z, w) in enumerate(((-3.4, 12, 1.6), (4.4, 14, 1.2), (.6, 18, .9))):  # veins of gold frozen in the ice behind
        tube('flame', [(x, 5.6, z - 6), (x + w, 4.6, z - 2), (x - w, 4.4, z + 1), (x + .4, 5, z + 5)], [.1, .5, .34, .03], 4, False)
    crownm(at(0, -1.6, 9, rx=14, ry=-9), 3.3); chest(at(-9.6, -5.4, 3.0, rz=24, ry=-7)); chest(at(11.4, -6.6, 1.2, rz=-30, rx=-5))
    for M, m in ((at(5.2, -5.6, 5, rx=22), 'goldl'), (at(-3.4, -8, 2.6, ry=74, rz=30), 'silver'), (at(16.8, -8.6, 2.0, rx=66, rz=20), 'goldl'), (at(-17.6, -9, 1.7, ry=-12), 'silver')):
        goblet(M @ Matrix.Scale(1.15, 4), m)
    lathe('silver', [(3.7, 0), (3.5, .5), (2, 1), (.9, 1.1), (.8, 1.9), (.02, 2.1)], 14, at(4.6, -8.2, 3.0, rx=62, rz=16)); lathe('goldl', [(3.9, -.05), (3.95, .5), (3.4, .62)], 14, at(4.6, -8.2, 3.0, rx=62, rz=16))
    for i, a in enumerate((-32, -8, 18)):  # a dragon's print pressed in the slope: three long toes
        x = -1.2 + a * .09; horn('leather', [(x, -7.2, 5.1), (x + a * .02, -8.6, 4.0), (x + a * .05, -10.4, 2.3)], .75, 5, 3, None, .1, .4)
    lathe('goldl', [(2.2, 0), (2.5, 2.5), (1.4, 5), (1.7, 6.6), (1.5, 6.6), (.02, 5.5)], 10, at(-16.4, -.6, 3.2, rx=8, ry=12)); box('silver', (9.6, -2.6, 6.8), (.5, .16, 11), None, (68, 0, 34)); box('goldl', (6.9, -6.5, 8.6), (3, .6, .6), None, (0, 24, 34))


def spill():
    """loose coins running out on the ice, 34 x 22, flat"""
    R = random.Random(14)
    for i in range(62):
        t = R.random() ** .8; x = R.gauss(0, 1) * (3 + 6 * t); y = 4 - 26 * t; r = R.uniform(.6, 1.0); z = R.uniform(.12, .34); n = 6; a0 = R.uniform(0, 6)
        V = [(x + math.cos(a0 + 2 * pi * j / n) * r, y + math.sin(a0 + 2 * pi * j / n) * r, h) for h in (-.4, z) for j in range(n)]
        add('silver' if i % 5 == 0 else 'goldl' if i % 2 else 'gold', V, [(j, (j + 1) % n, n + (j + 1) % n, n + j) for j in range(n)] + [tuple(range(n, 2 * n))], False)


def warden():
    """the last warden of the order in a block of ice, his shield before him (secret W24), a broken spear; 15 wide, 17 high"""
    V = [(-6, -3.4, -3), (6.2, -3.8, -3), (6.6, 4, -3), (-6.4, 4, -3), (-5.6, -3, 9), (5.8, -3.2, 8), (6, 4, 9), (-6, 4, 10), (-3, -2, 16.6), (3.4, -2.4, 14.8), (3, 3.4, 17), (-3.4, 3, 17.6)]
    F = [(0, 1, 5, 4), (4, 5, 9, 8), (1, 2, 6, 5), (5, 6, 10, 9), (3, 0, 4, 7), (7, 4, 8, 11), (8, 9, 10, 11)]; add('skin', V, F, False)
    add(['deep', 'dim'], V, [(2, 3, 7, 6), (6, 7, 11, 10)], False, at(0, -.1, 0), flip=True)
    for a, b in ((0, 4), (1, 5), (4, 8), (5, 9), (4, 5), (8, 9), (9, 10), (8, 11), (10, 11), (4, 7), (5, 6)):
        tube('edge', [V[a], V[b]], .22, 4, False)
    # the man: armour kneeling behind his shield
    hull('silver', [(x, y, z) for x, y, z in ((-2.4, 0, 9.4), (2.2, 0, 9.4), (-1.5, -1.4, 9), (1.4, -1.4, 9), (-1.5, -1, 5.4), (1.4, -1, 5.4), (0, 1.4, 8.6), (0, 1.2, 5.4))]); hull('silver', [(x, y, z) for x in (-1, 1) for y, z in ((-1.4, 10), (-1.6, 11.6), (-.4, 12.8), (1, 12), (1, 10))]); hull('iron', [(-.8, -1.75, 11.5), (.8, -1.75, 11.5), (.8, -1.75, 11), (-.8, -1.75, 11), (0, -1.2, 11.2)])
    for k in (-1, 1):
        ball('silver', (k * 2.6, -.1, 9.2), (1.2, 1.2, 1), 7, 4); horn('silver', [(k * 2.8, -.2, 8.8), (k * 3.2, -1, 7), (k * 1.4, -2, 6.6)], .7, 6, 2, None, .8)
    horn('silver', [(-1, 0, 5.4), (-1.6, -1.8, 4.8), (-1.6, -1.8, 1.2)], .9, 6, 2, None, .8); horn('silver', [(1, 0, 5.4), (1.4, 0, 2), (1.6, 2, .9)], .95, 6, 2, None, .8); plate('cloth', [(-2.4, 9.4), (2.4, 9.4), (3.6, 2), (1.2, 1), (-.6, 2), (-3, 1.2)], 1.4, 1.8)
    q = at(.2, -2.6, 5.6, rx=-6); lathe('cloth', [(2.9, 0), (2.7, .3), (.02, .6)], 14, q @ at(rx=90)); lathe('silver', [(3.1, -.1), (3.1, .4), (2.6, .5)], 14, q @ at(rx=90))
    for i in range(5):  # a flower of five petals, a thorn
        a = 2 * pi * i / 5 + pi / 2; hull('edge', [(math.cos(a + d) * r, -.62 - e, math.sin(a + d) * r) for d, r, e in ((0, .35, 0), (.42, 1.1, 0), (-.42, 1.1, 0), (0, 1.75, 0), (0, 1.0, .22))], q)
    horn('iron', [(.3, -.7, -.3), (.9, -.75, -1.3), (.7, -.7, -2.2)], .22, 4, 2, q)
    tube('wood', [(5.0, -1.6, 1), (4.0, -1.8, 9)], .24, 5); tube('wood', [(6.6, -5.6, .3), (1, -6.6, .4)], .24, 5); hull('iron', [(1.2, -6.3, .4), (1.2, -6.9, .4), (-1.6, -7, .4), (.8, -6.6, .8), (.8, -6.6, .1)])
    rock('snow', (0, -.6, -.8), (9, 5.6, 1.8), 3, 12)


def treasure():
    """a smaller heap by a wall, 17 wide"""
    heap(8.6, 5.6, 4, 12, 12); chest(at(-1.6, -.6, 2.6, rz=14, ry=5)); goblet(at(4.4, -3, 1.6, rx=10)); goblet(at(-6.4, -4.4, .6, ry=80), 'silver'); bunch((0, 5, -2), 6, 7, 15, 44, .4)
    lathe('silver', [(2.6, 0), (2.4, .5), (.02, 1)], 10, at(5, -4.6, 1.2, rx=50, rz=-20))


# ----------------------------------------------------------------------------------------- the antechamber, the gate
def sleeper():
    """a window of clear ice in the wall, 46 wide, 30 high: a dragon asleep far inside"""
    out = lambda k, seed: [(math.cos(a) * 20 * k * q, 13.4 + math.sin(a) * 13.4 * k * q) for a, q in [(2 * pi * i / 13, random.Random(seed * 50 + i).uniform(.86, 1.08)) for i in range(13)]]
    plate('deep', out(1.06, 1), 2.6, 3.2); plate('dim', out(.92, 2), 2.2, 2.7); plate('glow', out(.64, 3), 1.8, 2.3); sh_curled(flat(1.2) @ at(-.6, 0, 4.4, s=.86))
    o = out(1.02, 1); n = len(o)
    for i in range(n):  # broken blocks round it
        (x, z), (x1, z1) = o[i], o[(i + 1) % n]; a = math.atan2(z - 13.4, x); R = random.Random(i + 9)
        crystal((x * 1.0, 2.4, z), (x * 1.0 + math.cos(a) * 6, -3 - R.uniform(0, 2), z + math.sin(a) * 6 + 1), R.uniform(2.2, 3.3), 5, 200 + i, ('navy', 'deep', 'mid') if i % 3 else ('navy', 'violet', 'lilac'), caps=True, tip=.3)
        tube('light', [(x, -1.2, z), (x1, -1.2, z1)], .9, 5, False)
    rock('snow', (0, 0, -1), (22, 5, 2.4), 2, 14)


def slashes():
    """a slab of wall ice, 34 wide, 27 high, torn by one stroke of a claw: four deep furrows, lit in the depth"""
    R = random.Random(6); nx, nz = 8, 6
    V = [(-17 + 34 * i / nx + (R.uniform(-1, 1) if 0 < i < nx else 0), .4 - 1.6 * math.sin(pi * i / nx) + R.uniform(-.4, .4), -3 + 31 * j / nz - (abs(i - 4) ** 1.6 * .7 if j == nz else 0)) for j in range(nz + 1) for i in range(nx + 1)]
    F = [(j * 9 + i, j * 9 + i + 1, j * 9 + i + 10, j * 9 + i + 9) for j in range(nz) for i in range(nx)]; add([('deep', 'navy', 'mid', 'deep')[R.randrange(4)] for _ in F], V, F, False, None, flip=False)
    for i in range(4):
        x, z = -9.4 + i * 5.4, 24.4 - abs(i - 1.4) * 1.8; L = (15, 20, 18, 12)[i]; P = curve([(x, -1.5, z), (x + 3.4, -1.75, z - L * .4), (x + 4.6, -1.7, z - L)], 5); k = len(P) - 1
        w = [max(.05, 1.25 * math.sin(pi * (j / k) ** .7) ** .8) for j in range(k + 1)]; tube('light', P, [a * 1.45 for a in w], 5, False, flat=.6); tube('shadow', [p + Vector((0, -.55, 0)) for p in P], [a * .95 for a in w], 5, False, flat=.5); tube('glow', [p + Vector((.1, -.95, 0)) for p in P], [a * .34 for a in w], 4, False)
    for i in range(6):
        x = -14 + i * 5.6; rock('mid' if i % 2 else 'light', (x, -3.4 - i % 2 * 2, .3), (1.7, 1.3, 1.1), i, 8)
    rock('snow', (0, 0, -1), (17, 4.4, 2.2), 7, 13)


def claws():
    """the gate between two dragon's paws of ice: clear 31 wide, 28 high; talons close over it (62 wide, 36 high)"""
    for k in (-1, 1):
        m = Matrix.Diagonal((k, 1, 1, 1)); T = lambda P, s=4: [m @ p for p in curve(P, s)]
        tube('scale', T([(33, 7, -4), (30, 2, 5), (27, -2, 12), (24, -2, 16)]), [6.6, 6.7, 6.8, 6.8, 6.7, 6.6, 6.4, 6.2, 6.0, 5.8, 5.4, 4.8, 4.0], 9, False)  # the paw
        for i, (a, b, c, d, r) in enumerate((((24, -4, 13), (21.6, -8, 21), (16, -7, 28.6), (6.4, -4, 31), 4.0), ((26, -1, 16), (25, -4, 25), (18.6, -4, 33), (8.4, -2, 35.6), 4.1), ((25, -5, 9), (23, -10, 13), (20.4, -12.6, 8), (18.6, -12.4, 0), 3.3))):
            P = T([a, b, c, d], 5); n = len(P); s = n * 2 // 5  # a finger in plates, then the talon
            tube('deep', P[:s + 2], [r * (1.18 if j % 2 else .98) for j in range(s + 2)], 7, False); tube('light', P[s:], [r * 1.0 * (1 - ((j) / (n - s - 1)) ** 1.5) + .06 for j in range(n - s)], 7, False, flat=.8)
            tube('edge', [p + Vector((0, -r * .62 * (1 - (j / (n - s - 1)) ** 1.5), r * .4 * (1 - j / (n - s - 1)))) for j, p in enumerate(P[s:])], [.42 * (1 - j / (n - s)) + .03 for j in range(n - s)], 4, False)
        for i in range(9):  # scales on the paw
            t = i / 8; p = m @ Vector((32 - 7 * t, -3.4 - 2.8 * t + (i % 3 - 1) * 1.2, 1 + 14 * t + (i % 3 - 1) * 1.6)); hull('pearl' if i % 2 else 'deep', [p + Vector(q) for q in ((-2, -.4, -1.6), (2, -.4, -1.6), (0, -.6, 2.2), (0, -2, 0), (-1.8, -.2, .9), (1.8, -.2, .9))])
        for i in range(4):
            crystal(m @ Vector((29 + i * 2.6, 1 + i % 2 * 3, -3)), m @ Vector((31 + i * 3.6, -5, 7 + (i * 5) % 9)), 1.5, 5, 40 + i, ('navy', 'violet', 'lilac'))
        rock('snow', (k * 28, -3, -1), (10, 7, 2.2), 6 + k, 12)


# ----------------------------------------------------------------------------------------------------- floors, small things
def floes():
    """old clear ice in the floor: close plates with seams, 40 x 30, under half a stud"""
    R = random.Random(9); g = 6.4; pt = lambda i, j: (lambda q: (i * g + (j % 2) * g / 2 + q.uniform(-1.5, 1.5), j * g * .86 + q.uniform(-1.5, 1.5)))(random.Random(i * 77 + j * 13 + 5))
    for j in range(-3, 3):
        for i in range(-4, 3):
            e = j % 2; T = [(pt(i, j), pt(i + 1, j), pt(i + e, j + 1)), (pt(i + 1, j), pt(i + 1 + e, j + 1), pt(i + e, j + 1))]
            if (i * 3 + j * 5) % 4 == 0:
                T = [(*T[0][:2], T[1][1], T[0][2])]
            for P in T:
                x, y = sum(p[0] for p in P) / len(P), sum(p[1] for p in P) / len(P)
                if (x / 21) ** 2 + (y / 15) ** 2 > R.uniform(.6, 1.05):
                    continue
                k = 1 - .3 / g * 2; Q = [(x + (p[0] - x) * k, y + (p[1] - y) * k) for p in P]; z = R.uniform(.16, .3); n = len(Q); c = ('deep', 'mid', 'deep')[R.randrange(3)]
                add(c, [(a, b, -.5) for a, b in Q] + [(a, b, z) for a, b in Q], [(m, (m + 1) % n, n + (m + 1) % n, n + m) for m in range(n)] + [tuple(range(n, 2 * n))])


def crack():
    """a vein of the heart in the floor, 40 long from the wall (y = 0) towards the middle (-Y): it branches, thins and goes out"""
    R = random.Random(21)

    def run(p, a, L, w, d):
        P, W, n = [p], [w], max(3, int(L / 3.2))
        for i in range(n):
            a += R.uniform(-.5, .5); p = (p[0] + math.cos(a) * L / n, p[1] + math.sin(a) * L / n); P.append(p); W.append(w * (1 - (i + 1) / n) ** .7 * R.uniform(.6, 1.3) + .02)
            if d and i in (n // 4, n // 2, n * 3 // 4):
                run(p, a + (1 if R.random() < .5 else -1) * R.uniform(.6, 1.1), L * .36, W[-1] * .7, d - 1)
        for m, k, z in (('glow', 1, .22),):
            V = []
            for i, (x, y) in enumerate(P):
                q = P[min(i + 1, n)]; o = P[max(i - 1, 0)]; dx, dy = q[0] - o[0], q[1] - o[1]; l = math.hypot(dx, dy) or 1; V += [(x - dy / l * W[i] * k, y + dx / l * W[i] * k, z), (x + dy / l * W[i] * k, y - dx / l * W[i] * k, z)]
            add(m, V, [(i * 2, i * 2 + 1, i * 2 + 3, i * 2 + 2) for i in range(n)], False, None, flip=False)
    run((0, 0), -pi / 2, 42, .62, 2)


def prints():
    """a dragon's prints in frost, 36 long, flat"""
    for i in range(4):
        x, y = (4.4 if i % 2 else -4.4), 13 - i * 9; hull('light', [(x + a, y + b, z) for a, b in ((-1.7, 1.4), (1.7, 1.4), (-1.9, -.4), (1.9, -.4), (0, 2.2)) for z in (-.4, .16)])
        for t in (-1, 0, 1):
            hull('light', [(x + t * 1.5 + a, y - 1 + b, z) for a, b in ((-.55, 0), (.55, 0), (t * 1.2, -3.6), (t * .7 + .4, -2), (t * .7 - .4, -2)) for z in (-.4, .16)])


def lantern():
    """a climber's pack, a coil of rope and a lit lantern on the snow (the one warm light of the Crevasse)"""
    box('iron', (0, 0, .3), (1.8, 1.8, .4)); box('flame', (0, 0, 1.6), (1.1, 1.1, 2)); hull('iron', [(x, y, 2.7) for x in (-1.1, 1.1) for y in (-1.1, 1.1)] + [(0, 0, 3.8)])
    for x in (-.85, .85):
        for y in (-.85, .85):
            box('iron', (x, y, 1.6), (.2, .2, 2.4))
    tube('iron', [(math.cos(a) * .6, 0, 3.7 + math.sin(a) * .7) for a in [pi * i / 5 for i in range(6)]], .09, 4, False)
    hull('leather', [(-5.4 + x, 1 + y, z) for x, y, z in ((-1.6, -1, 0), (1.6, -1, 0), (-1.6, 1, 0), (1.6, 1, 0), (-1.4, -.9, 3.2), (1.4, -.9, 3.2), (-1.2, .9, 3.8), (1.2, .9, 3.8))]); tube('cloth', [(-7.2, 1, 4), (-3.6, 1, 4)], .7, 7); box('leather', (-5.4, -.3, 1.4), (1.8, .7, 1.4))
    for i in range(3):
        tube('wood', [(3.4 + math.cos(a) * 1.3, .4 + math.sin(a) * 1.3, .25 + i * .36) for a in [2 * pi * j / 10 for j in range(11)]], .2, 4, False)
    rock('snow', (-1, .6, -.7), (7.6, 3.6, .95), 4, 12)


MODELS = {
    'colossus': lambda: colossus(1, sh_dragon), 'colossus_02': lambda: colossus(2, sh_wyrm), 'colossus_03': lambda: colossus(3, sh_giant, warm=True), 'heart': heart, 'beam': beam, 'grove': grove, 'cluster': cluster, 'cluster_02': cluster2, 'druse': druse,
    'icicles': icicles, 'ledge': ledge, 'flow': flow, 'mouth': mouth, 'cliff': lambda: cliff(1), 'cliff_02': lambda: cliff(4),
    'ribs': ribs, 'ribs_02': lambda: ribs(1), 'spine': spine, 'skull': skull, 'wing': wing, 'nest': nest, 'nest_02': nest2, 'burrow': burrow, 'shedskin': shedskin,
    'organ': organ, 'pipes': pipes, 'hoard': hoard, 'warden': warden, 'spill': spill, 'treasure': treasure, 'sleeper': sleeper, 'slashes': slashes, 'claws': claws,
    'floes': floes, 'crack': crack, 'prints': prints, 'lantern': lantern,
}


def lin(h):
    v = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return [c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4 for c in v]


def export(name):
    pre = 'cave_heart_' + (name if name[-1].isdigit() else name + '_01')
    bpy.ops.wm.read_factory_settings(use_empty=True); G.clear(); NOW[0] = name; MODELS[name](); total = 0
    lo, hi = Vector((1e9,) * 3), Vector((-1e9,) * 3)
    for m, (V, F) in G.items():
        d = C[m]; me = bpy.data.meshes.new(pre); me.from_pydata(V, [], [f for f, _ in F]); me.polygons.foreach_set('use_smooth', [s for _, s in F]); me.update()
        mt = bpy.data.materials.new(m); mt.use_nodes = True; p = mt.node_tree.nodes['Principled BSDF']; col = (*lin(d[0]), 1)
        p.inputs['Base Color'].default_value = col; p.inputs['Roughness'].default_value = {'Metal': .35, 'Ice': .25, 'Glass': .1}.get(d[1], .9); p.inputs['Metallic'].default_value = .6 if d[1] == 'Metal' else 0
        if len(d) > 2 and d[2]:
            p.inputs['Emission Color'].default_value = col; p.inputs['Emission Strength'].default_value = d[2]
        if len(d) > 3:
            p.inputs['Alpha'].default_value = d[3]; mt.surface_render_method = 'BLENDED'
        me.materials.append(mt); total += sum(len(f.vertices) - 2 for f in me.polygons)
        for v in V:
            lo = Vector(map(min, lo, v)); hi = Vector(map(max, hi, v))
        bpy.context.scene.collection.objects.link(bpy.data.objects.new(f'{pre}_{m}__{d[1]}', me))
    bpy.ops.export_scene.gltf(filepath=os.path.join(HERE, pre + '.glb'), export_format='GLB', export_yup=True, export_texcoords=False)
    print(f'MODEL {name}: {total} tris, {len(G)} parts {sorted(G)}, {[round(v, 1) for v in lo]} .. {[round(v, 1) for v in hi]}')


for name in (sys.argv[1].split(',') if len(sys.argv) > 1 else MODELS):
    export(name)
