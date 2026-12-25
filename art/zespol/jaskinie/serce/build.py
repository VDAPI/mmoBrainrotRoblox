"""Heart of the Glacier (frostpeak_cave), team models v02: python3 build.py [name,name]
1 unit = 1 stud, Z up, front = -Y (to the room), origin = floor in the middle of the foot (hanging things: the ceiling).
One mesh per colour: cave_heart_<name>_01_<part>__<Roblox material>. Faces are turned outside when they are drawn
(signed volume), so nothing here needs a recalculation of normals. Emission .5 = the colour itself in the preview."""
import math, os, random, sys
import bpy, bmesh
from mathutils import Vector, Matrix, noise
import numpy as np
from mathutils.bvhtree import BVHTree
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '../../miasto/okna'))
from odwroc import closed  # noqa: E402
from sprawdz_belki import judge, pieces  # noqa: E402
pi = math.pi
# colour: hex, Roblox material, glow (Neon), alpha
C = {
    'navy': ('#12294F', 'Ice'), 'deep': ('#1D4A7C', 'Ice'), 'mid': ('#2F83A8', 'Ice'), 'light': ('#74C6DA', 'Ice'),
    'edge': ('#BFEFF5', 'Ice'), 'snow': ('#C6D8E8', 'Snow'), 'shadow': ('#132E62', 'Neon', .5), 'void': ('#070F20', 'SmoothPlastic'),
    'sh1': ('#17346A', 'Neon', .5), 'sh2': ('#2C5C9C', 'Neon', .5), 'sh3': ('#214A86', 'Neon', .5), 'sh5': ('#3176BE', 'Neon', .5), 'sh4': ('#5CAEE4', 'Neon', .5), 'stone': ('#26303F', 'Slate'), 'sky': ('#5FB2E2', 'Neon', .55), 'day': ('#A6DCF6', 'Neon', .6),
    'violet': ('#5A41A8', 'Ice'), 'lilac': ('#A08AE0', 'Ice'),
    'glow': ('#22B8E6', 'Neon', .5), 'hot': ('#8BEAFA', 'Neon', .6), 'dim': ('#1668B4', 'Neon', .36), 'glow2': ('#1B8FD2', 'Neon', .42), 'vdim': ('#33359A', 'Neon', .4), 'vmid': ('#4E3FC4', 'Neon', .45), 'vglow': ('#6A48E8', 'Neon', .5), 'vhot': ('#A98CFF', 'Neon', .6),
    'core': ('#1D3440', 'Ice'), 'skin': ('#8FE3F0', 'Glass', 0, .12), 'membrane': ('#4FB9D6', 'Glass', 0, .42), 'shed': ('#B5AB9C', 'Fabric'), 'shed2': ('#4F4858', 'Fabric'), 'shedl': ('#D2C8B4', 'Fabric'),
    'bone': ('#8E8574', 'Limestone'), 'bonel': ('#AFA48E', 'Limestone'), 'boned': ('#655E52', 'Limestone'), 'bone2': ('#2E2B29', 'Slate'), 'tooth': ('#B5A98F', 'Limestone'), 'horn': ('#5A5248', 'Slate'),
    'cliffr': ('#40607F', 'Glacier'), 'slate': ('#2C425B', 'Slate'), 'slate2': ('#1F3044', 'Slate'), 'slate3': ('#121C2A', 'Slate'), 'drift': ('#8195AA', 'Snow'), 'shell': ('#A996DE', 'Limestone'), 'husk': ('#465C9E', 'Slate'), 'scale': ('#22406B', 'Slate'), 'pearl': ('#6E7FC0', 'Slate'),
    'gold': ('#8E6424', 'Pebble'), 'goldd': ('#38230F', 'Pebble'), 'goldl': ('#CF9A40', 'Metal'), 'silver': ('#A9B9C9', 'Metal'), 'iron': ('#2B313C', 'Metal'), 'wood': ('#54392A', 'Wood'),
    'drk1': ('#1C3247', 'Slate'), 'drk2': ('#456C8C', 'Slate'), 'drk3': ('#7298AF', 'Slate'), 'gem': ('#D8F4F2', 'Ice'), 'banner': ('#7C3A38', 'Fabric'),
    'ruby': ('#C23A5E', 'Glass'), 'flame': ('#FFB040', 'Neon', .6), 'cloth': ('#2F3E66', 'Fabric'), 'leather': ('#6B4A30', 'Fabric'),
}
# the eggs in their nests: a warmer, paler light than the ice round them, and warmer scales (the parts keep their names)
EGGS = {'vglow': ('#C062E6', 'Neon', .55), 'vhot': ('#E48EEA', 'Neon', .65), 'scale': ('#4A3870', 'Slate'), 'pearl': ('#8672B8', 'Slate')}
# the crystals of the Crystal Hall: calm grey-blue ice, dark inside; the sleeper is pale stone in it, with a thin lit rim. Only the heart glows
CALM = {'navy': ('#1C2B39', 'Ice'), 'deep': ('#2B4254', 'Ice'), 'light': ('#5F7C8C', 'Ice'), 'core': ('#1D3440', 'Ice'), 'glow2': ('#2F6B84', 'Neon', .5), 'glow': ('#4B8299', 'Neon', .5), 'vglow': ('#6A5CA8', 'Neon', .5),
        'sh1': ('#364854', 'Slate'), 'sh3': ('#6B8390', 'Slate'), 'sh4': ('#A2B6BD', 'Slate')}
HEART = {'vglow': ('#9A7CFF', 'Neon', .6), 'vhot': ('#D2C4FF', 'Neon', .75), 'vdim': ('#6A50E6', 'Neon', .5), 'edge': ('#8FAFBC', 'Ice'), 'mid': ('#4A6878', 'Ice'), 'deep': ('#26394A', 'Ice')}
OWN = {**{f'colossus{k}': CALM for k in ('', '_02', '_03', '_04')}, 'heart': HEART, 'nest': EGGS, 'nest_02': EGGS, 'cradle': EGGS, 'vault': {'cliffr': ('#5A6875', 'Glacier')}, 'hoard': {'silver': ('#74808E', 'Metal')}, 'digger': {'husk': ('#2F4A78', 'Slate'), 'pearl': ('#8299BE', 'Slate')}}
G = {}
# close colours share one mesh (at most 8 to a model, 3-4 where a model stands many times)
_X = {'navy': 'deep', 'light': 'mid', 'snow': 'edge', 'violet': 'deep', 'lilac': 'mid'}
MERGE = {
    'colossus': {'violet': 'navy', 'lilac': 'light', 'mid': 'light', 'snow': 'light', 'edge': 'light', 'sh5': 'sh4'}, 'beam': _X, 'druse': {**_X, 'hot': 'edge', 'glow': 'mid'}, 'cluster': {**_X, 'vhot': 'edge', 'vglow': 'mid'}, 'mouth': _X,
    'cluster_02': {'navy': 'violet', 'deep': 'violet', 'snow': 'edge', 'hot': 'edge', 'glow': 'lilac'}, 'grove': {'navy': 'deep', 'light': 'mid', 'snow': 'edge', 'lilac': 'violet', 'hot': 'edge', 'glow': 'mid'}, 'flow': {'light': 'mid', 'snow': 'edge', 'dim': 'deep'},
    'cliff': {'light': 'mid', 'glow2': 'dim', 'stone': 'navy'}, 'icicles': {'edge': 'light', 'mid': 'light'}, 'ribs': {'mid': 'light', 'edge': 'light', 'snow': 'light', 'navy': 'deep', 'violet': 'deep', 'lilac': 'light', 'bonel': 'tooth'},
    'skull': {'navy': 'deep', 'deep': 'light', 'bonel': 'tooth'}, 'strata': {'light': 'mid', 'snow': 'edge', 'stone': 'navy'}, 'mouth_02': {}, 'vault': {}, 'cradle': {'mid': 'light', 'navy': 'deep', 'vhot': 'vglow'}, 'gnawed': {'navy': 'deep', 'mid': 'deep'}, 'prow': {'navy': 'deep', 'mid': 'light', 'goldl': 'gold', 'silver': 'gold', 'goldd': 'leather'}, 'scales': {}, 'slit': {'mid': 'light'}, 'stumps': {}, 'wing': {'snow': 'light', 'horn': 'boned'}, 'spine': {'bonel': 'bone'}, 'shells': {'navy': 'violet', 'deep': 'violet', 'mid': 'light', 'lilac': 'light', 'edge': 'light', 'snow': 'light'},
    'nest': {'navy': 'violet', 'deep': 'violet', 'mid': 'light', 'snow': 'light', 'edge': 'light', 'lilac': 'light', 'shadow': 'scale'}, 'burrow': {'mid': 'drift', 'edge': 'drift'},
    'organ': {}, 'pipes': {}, 'heart': {'vmid': 'vglow', 'navy': 'deep', 'light': 'mid', 'violet': 'deep', 'lilac': 'mid'},
    'hoard': {'navy': 'deep', 'violet': 'deep', 'light': 'mid', 'edge': 'mid', 'iron': 'goldd', 'leather': 'wood', 'ruby': 'wood', 'gem': 'silver'}, 'treasure': {'navy': 'deep', 'light': 'deep', 'mid': 'deep', 'edge': 'deep', 'iron': 'goldd', 'silver': 'goldl', 'ruby': 'wood', 'gem': 'goldl'},
    'warden': {'dim': 'deep', 'snow': 'edge', 'wood': 'iron'}, 'sleeper': {'sh5': 'sh2', 'sh4': 'sh2', 'navy': 'deep', 'violet': 'deep', 'lilac': 'light', 'mid': 'light', 'edge': 'light'}, 'slashes': {'navy': 'deep', 'snow': 'light'},
    'claws': {'navy': 'deep', 'violet': 'deep', 'lilac': 'mid', 'light': 'mid'}, 'lantern': {'cloth': 'leather', 'wood': 'leather'}, 'shedskin': {}, 'floes': {'mid': 'deep'}, 'crack': {'mid': 'glow'}, 'spill': {'silver': 'goldl'}, 'icewall': {}, 'icetomb': {'light': 'edge'}, 'digger': {}, 'icehoard': {'goldd': 'wood', 'iron': 'gold', 'mid': 'deep', 'navy': 'deep', 'silver': 'goldl', 'edge': 'gem'}, 'icearms': {'cloth': 'banner', 'edge': 'mid', 'navy': 'deep'}, 'exitfall': {'cliffr': 'deep'}, 'ledge': {**_X, 'light': 'edge', 'deep': 'mid', 'navy': 'mid'},
}
FULL = {'sh1', 'sh2', 'sh3', 'sh4', 'sh5', 'glow2', 'glow', 'vmid', 'vhot', 'sky', 'day'}
NOW = ['']
SH = [None]


def add(m, vs, fs, smooth=False, M=None, flip=None):
    """m = a colour or one colour per face; the whole piece is turned outside by its signed volume (flip: leave as drawn)"""
    mg = MERGE[NOW[0]] if NOW[0] in MERGE else MERGE.get(NOW[0].rsplit('_', 1)[0], {})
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


def mottle(k, tone):
    """the faces already drawn in the colour k take the colour tone(centre, normal): old bone is never one flat tone"""
    mg = MERGE.get(NOW[0]) or MERGE.get(NOW[0].rsplit('_', 1)[0], {}); V, F = G.pop(k); ix = {}
    for f, smooth in F:
        P = [V[i] for i in f]; c = sum(P, Vector()) / len(P); nm = Vector()
        for i in range(1, len(P) - 1):
            nm += (P[i] - P[0]).cross(P[i + 1] - P[0])
        t = tone(c, nm.normalized() if nm.length else nm); t = mg.get(t, t); W, Q = G.setdefault(t, ([], [])); q = []
        for i in f:
            if (t, i) not in ix:
                ix[t, i] = len(W); W.append(V[i])
            q.append(ix[t, i])
        Q.append((tuple(q), smooth))


def old_bone(c, nm):
    """grey brown bone: worn pale where the light falls, dark underneath and in stained patches"""
    k = noise.noise(c * .13) + .45 * nm.z + .25 * noise.noise(c * .5)
    return 'bonel' if k > .42 else 'boned' if k < -.17 else 'bone'


def fissure(P, r, a, i0, n, seed, w=.2, flat=1):
    """a dark crack along a tube of points P with radii r: starts at point i0 on the side a, wanders over n points and goes out"""
    R = random.Random(seed); Q = []
    for j in range(n * 2 + 1):
        t = min(len(P) - 1.001, i0 + j / 2); i = int(t); u = t - i; p = P[i].lerp(P[i + 1], u); d = (P[i + 1] - P[i]).normalized(); f = Vector((0, -1, 0)); f = (f - d * d.dot(f)).normalized(); s = d.cross(f)
        a += R.uniform(-.55, .55); q = r[i] + (r[i + 1] - r[i]) * u; Q.append(p + (f * math.cos(a) * flat + s * math.sin(a)) * q * .97)
    tube('bone2', Q, [.04] + [w * R.uniform(.7, 1.4) for _ in Q[2:]] + [.04], 3, False, caps=False)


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
def lit(draw, M, grow=0, rim='glow'):
    """a sleeper: a real body 3-5 studs thick, shaded round its bulk in four night tones (back and top lit, belly dark); grow: the same body behind it, a little bigger, in the tone of the rim"""
    keep = dict(G); G.clear(); draw(M, grow); got = dict(G); G.clear(); G.update(keep)
    L = Vector((-.55, -.4, .73)).normalized()
    for V, F in got.values():
        T = []
        for f, _ in F:
            nm = sum(((V[f[i]] - V[f[0]]).cross(V[f[i + 1]] - V[f[0]]) for i in range(1, len(f) - 1)), Vector()); k = nm.normalized().dot(L) if nm.length else 0
            T.append(rim if grow else 'sh4' if k > .84 else 'sh5' if k > .5 else 'sh3' if k > .08 else 'sh1')
        add(T, V, [f for f, _ in F], False, None, flip=False)


def sail(W, P, y0, y1, M):
    """the skin of a wing: from the wrist W to tips (even) and notches (odd) on the rim; it swells between the fingers, so every bay has a lit and a dark side"""
    V = [(W[0], y0, W[1])] + [(x, y1 if i % 2 else y0, z) for i, (x, z) in enumerate(P)]; F = [(0, i, i + 1) for i in range(1, len(P))]; V = [M @ Vector(v) for v in V]
    c = [f if (V[f[1]] - V[f[0]]).cross(V[f[2]] - V[f[0]]).y < 0 else f[::-1] for f in F]; add('sh1', V, c, False, None, flip=False)


def wedge(pts, y, M):
    """a convex slab (x, z) of half thickness y, its rim bevelled"""
    c = Vector((sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)))
    hull('sh1', [(x, d, z) for x, z in pts for d in (-y * .45, y * .45)] + [(c.x + (x - c.x) * .72, d, c.y + (z - c.y) * .72) for x, z in pts for d in (-y, y)], M)


def sweep(P, R, n, M, k=3, grow=0):
    """a tube through points with a radius at every point, smooth in both"""
    Q = curve(P, k); W = curve([(r, 0, 0) for r in R], k); tube('sh1', Q, [max(.08, w.x) + grow for w in W], n, False, M)


def sh_dragon(M, g=0):
    """a dragon sitting in the ice, seen from the side: a heavy body on its haunches, the neck in an S, a long horned head to the left, one wing spread wide to the right, the tail round its feet (27 wide, 33 high)"""
    sweep([(-13, -1, 3.6), (-9, -1.4, 1.4), (-2, -1, 1.4), (6, 0, 2.4), (8, .4, 6.4), (5, .2, 11), (1.6, 0, 16), (-.4, 0, 20.4), (.6, 0, 24.4), (-1.4, 0, 28), (-5, 0, 29.2)], [.15, .7, 1.2, 2.4, 4.0, 4.1, 3.5, 2.2, 1.7, 1.5, 1.6], 6 if g else 9, M, 2, g)
    wedge([(-3 + g, 30.6 + g), (-6.4, 31.6 + g), (-9.4 - g, 29.4 + g), (-14 - g, 26.2), (-14.2 - g, 24.8 - g), (-9, 25.6 - g), (-4 + g, 26.6 - g)], 1.9 + g, M)  # skull and snout, the jaw hangs open under it
    wedge([(-4 + g, 26.4), (-8.6, 24.2), (-12.6 - g, 21.6), (-12 + g, 20.6 - g), (-7.6 + g, 22 - g), (-3.4 + g, 24.4)], 1.2 + g, M)
    for q in ((-4.6, 30.8, -1.4, 33.4, 3, 33.8), (-3.6, 29.6, 0, 31, 2.8, 30.4)):
        horn('sh1', [(q[0], -.8, q[1]), (q[2], -.8, q[3]), (q[4], -.8, q[5])], .9 + g * .8, 5, 2, M, .12)
    W = (5.4, 28.4); T = [(12, 30), (14.4, 22.6), (13.6, 14.6)]; B = [T[0], (11.6, 25.8), T[1], (11.8, 18.8), T[2], (9, 14.6), (5, 13.6)]  # the wing: arm up to the wrist, three fingers fanned out, the skin cut deep between them
    if g:
        plate('sh3', [(3 - g, 17), (W[0] - g, W[1] + g), (T[0][0], T[0][1] + g + .4), (T[0][0] + g, T[0][1]), (11.6 + g, 25.8), (T[1][0] + g, T[1][1]), (11.8 + g, 18.8), (T[2][0] + g, T[2][1] - g), (9, 14.6 - g)], -3.0 + g * 3, -2.2 + g * 3, M); return
    sail(W, B, -4.4, -2.4, M)
    for x, z in T:
        horn('sh4', [(W[0], -3.9, W[1]), ((W[0] + x) / 2 + .3, -4.7, (W[1] + z) / 2 + .8), (x, -4, z)], .6, 4, 2, M, .3)
    horn('sh1', [(2.4, -3, 17), (3, -4.4, 23), (W[0], -4, W[1] + .4)], 1.15, 5, 2, M, .7)
    for P, q in ((((-.4, -2.4, 14.6), (-4.4, -3.4, 11), (-4.8, -3.2, 5)), 1.5), (((8, -2.8, 7), (2.6, -4.4, 7.4), (2.4, -3.8, 2.4)), 2.3)):  # a foreleg, a haunch
        horn('sh1', P, q, 6, 2, M, .5); x, y, z = P[-1]
        for d in (-1, 0, 1):
            horn('sh4', [(x + d * .7, y - .4, z), (x - 1.5 + d * .9, y - .8, z - 1), (x - 2.2 + d, y - .6, z - 2)], .5, 4, 1, M, .1)
    for x, z in ((3.6, 20.6), (2.4, 23.4), (3, 26), (.6, 29.4)):  # the crest down its neck
        horn('sh4', [(x - 1.6, 0, z - .3), (x + .6, 0, z + 1.1)], .75, 4, 1, M, .1)


def sh_wyrm(M, g=0):
    """a wyrm: one loose coil on the ground, out of it the thick neck rears up in an S to a great horned head with open jaws, thorns down its back (26 wide, 33 high)"""
    P = [(12.6, -3, 7), (10.6, -4, 2.6), (3, -4.6, 2.4), (-6, -3.4, 3), (-10, 0, 5.4), (-4, 3, 7.4), (4, 2.6, 8.6), (8.4, 0, 12), (6.4, -1, 17), (.6, -1, 19.4), (-1, -1, 23.4), (2.4, -1, 27), (0, -1, 30)]
    R = [.2, 1.0, 2.1, 2.9, 3.2, 3.3, 3.4, 3.4, 3.1, 2.7, 2.4, 2.1, 2.0]; sweep(P, R, 6 if g else 9, M, 2, g); N = M @ at(0, -1, 0)
    wedge([(3.4 + g, 30.6), (1.6, 33.4 + g), (-3.4, 33 + g), (-8, 30 + g), (-12.4 - g, 28), (-12.6 - g, 26.6 - g), (-7, 27.2 - g), (0, 27.4 - g)], 2.3 + g, N)  # the head to the left, the lower jaw dropped
    wedge([(1.6, 27.6), (-3.4, 25.6), (-9.6 - g, 22.4), (-9.4 + g, 21.2 - g), (-4.4, 22.4 - g), (1.8 + g, 25.4 - g)], 1.5 + g, N)
    for q in ((1, 32.6, 5, 34, 9, 32), (2.4, 30.6, 6.4, 30.6, 9.4, 27.6)):
        horn('sh1', [(q[0], 0, q[1]), (q[2], 0, q[3]), (q[4], 0, q[5])], 1.0 + g * .7, 5, 2, N, .1)
    if g:
        return
    for x, z in ((-7, 27.6), (-9.6, 27.2), (-11.6, 27)):  # teeth
        horn('sh4', [(x, -1, z), (x + .3, -1.1, z - 2)], .5, 4, 1, N, .1)
    Q = curve(P, 2)
    for i in range(12, 23):  # the thorns stand off the outer side of the bend
        d = Q[i + 1] - Q[i - 1]; o = Vector((d.z, 0, -d.x)).normalized(); c = Q[i]; k = curve([(q, 0, 0) for q in R], 2)[i].x
        horn('sh4', [c + o * k * .8, c + o * (k + 2) + Vector((0, 0, .5))], .9, 4, 1, M, .08)


def sh_young(M, g=0):
    """a young dragon caught in the moment it raised one wing: the open sail to the left, the thin neck bent to the right, the tail hanging in a hook (25 wide, 31 high)"""
    sweep([(4.6, 1, 6.4), (6.6, 1, 3.2), (3.4, .6, 1.4), (-1.6, 0, 3.4), (-2.6, 0, 8), (-.6, 0, 12.6), (3.6, 0, 16.4), (6.4, 0, 20.4), (6, 0, 25), (7.8, 0, 28)], [.15, .5, 1, 1.8, 2.9, 3.0, 2.0, 1.45, 1.25, 1.4], 6 if g else 10, M, 2, g)
    wedge([(5.8 - g, 27 - g * .5), (6.4 - g, 29.6 + g), (8.6, 30.4 + g), (12, 27.8 + g), (14.6 + g, 24.6), (14 + g, 23.2 - g), (10.4, 24.8 - g)], 1.5 + g, M); wedge([(8, 26.4), (11.4, 24), (13.2 + g, 21.6), (12.4, 20.8 - g), (9.4 - g, 22.6 - g), (7, 25)], 1.0 + g, M)
    for a in ((6.8, 29.6, 4.2, 32.6, .8, 33.4), (6.2, 28.6, 3.6, 30.4, 1.4, 30.2)):
        horn('sh1', [(a[0], -.6, a[1]), (a[2], -.6, a[3]), (a[4], -.6, a[5])], .7 + g * .8, 5, 2, M, .15)
    W = (-5.4, 29.4); T = [(-13.4, 27.6), (-13.6, 18.4), (-10.6, 10), (-5.4, 7.6)]
    if g: plate('sh3', [(.6 + g, 14), (-1.8 + g, 22), (W[0] + g, W[1] + g + .5), (T[0][0] - g, T[0][1] + g), (-10.8, 23.4), (T[1][0] - g, T[1][1]), (-10, 15.6), (T[2][0] - g, T[2][1] - g), (-7, 11.6), (T[3][0], T[3][1] - g), (-1, 9.6)], -3.4 + g * 3, -2.4 + g * 3, M)
    if g:
        return
    sail(W, [T[0], (-10.8, 23.4), T[1], (-10, 15.6), T[2], (-7, 11.6), T[3], (-2.6, 10.6), (.2, 14)], -4.2, -2.2, M)
    for x, z in T:
        horn('sh1', [(W[0], -3.6, W[1]), ((W[0] + x) / 2 - .8, -4.2, (W[1] + z) / 2 + .8), (x, -3.6, z)], .55, 4, 2, M, .3)
    horn('sh1', [(.2, -3, 14), (-1.4, -3.8, 22), (W[0], -3.6, W[1] + .4)], 1.0, 5, 2, M, .7)
    for P in (((.6, -2.2, 12), (5, -3.2, 11), (7.6, -3, 8.4)), ((-2.6, -2.2, 7), (1.6, -3.4, 6.4), (3.6, -3.4, 3.6))):
        horn('sh1', P, 1.3, 6, 2, M, .5); x, y, z = P[-1]
        for d in (-1, 0, 1):
            horn('sh1', [(x, y, z), (x + 1.4 + d * .4, y - .3, z - .7 + d * .6), (x + 2 + d * .7, y - .2, z - 2 + d * .5)], .45, 4, 1, M, .1)
    for i, (x, z) in enumerate(((-.8, 16.4), (4.2, 20.4), (4, 24.8))):
        horn('sh1', [(x + .8, 0, z - .6), (x - 1.2, 0, z + .8)], .7, 4, 1, M, .1)


def sh_curled(M, g=0):
    """a dragon asleep on the ground: the hump of its back, folded wing, the neck bent down to the long head (40 wide, 17 high)"""
    sweep([(-18, 0, 6), (-19, 0, 2.6), (-14, 0, 1.4), (-8, 0, 3.6), (-2, 0, 5.4), (4, 0, 5), (8, 0, 8.6), (12, 0, 8.6), (13.6, 0, 5)], [.2, .9, 1.7, 4, 5, 4, 2.4, 1.9, 1.8], 8 - 2 * (g > 0), M, 3 - (g > 0), g)
    wedge([(11.6 - g, 6 + g), (14.4, 6 + g), (19, 3.6 + g), (21.6 + g, 1.7), (21 + g, .4 - g), (12, .4 - g)], 1.6 + g, M)
    if g:
        return
    plate('sh3', [(2, 9), (-3, 15.6), (-6.4, 16.8), (-9.6, 13.6), (-14, 10.4), (-11.4, 9), (-12, 5.6), (-7.6, 6.8), (-6, 3.6), (-2, 6.4)], -5.4, -4.4, M)
    for e in ((-14, 10.4), (-12, 5.6), (-6, 3.6)):
        horn('sh1', [(-5.6, -5.6, 16.4), ((e[0] - 5) / 2, -6, (e[1] + 16) / 2 + .8), (e[0], -5.6, e[1])], .5, 4, 2, M, .3)
    for d in (0, 1.6):
        horn('sh2', [(13.4 + d, -.8, 5.4), (11.4 + d, -.8, 8.6), (8 + d * 2, -.8, 10.6)], .7, 5, 2, M, .1)
    horn('sh1', [(3, -3.4, 4), (7, -4, 2), (10.4, -4.4, .8)], 1.4, 6, 2, M, .5)


EYES = {sh_dragon: ((-6.6, -1.7, 28.8),), sh_wyrm: ((-3.4, -3.2, 30.6),)}


def colossus(seed, shade, tilt, H=54, r=14.5, friends=((-1, 37, 5.4), (1, 19, 4.2), (-1, 12, 2.6)), warm=False, through=True):
    """a colossal crystal grown askew, wall to vault: deep facets of uneven width with worn, broken edges; through the clear ice in front (left open: a glass sheet there would only catch the lamps and hide the sleeper) one
    looks into its lit inside, ten studs deep, where something sleeps. shade None: burst open and empty. through: it runs on into the ceiling"""
    R = random.Random(seed); n = 7; A = [math.radians(a + R.uniform(-6, 6)) for a in (-160, -118, -66, -22, 32, 90, 148)]; rr = [r * R.uniform(.9, 1.07) for _ in range(n)]
    M = at(0, 0, 0, rx=tilt[0], ry=tilt[1]); tone, rim = ('vmid', 'vhot') if warm else ('glow2', 'glow'); ds = [R.uniform(20, 40) for _ in range(n)]; top = [H + (0 if through else R.uniform(-13, 1)) for _ in range(n)]

    def out(t, z, k=1.0):
        """a point of the shell: t = edge number + the way to the next"""
        j = int(math.floor(t)) % n; u = t - math.floor(t); q = []
        for i in (j, (j + 1) % n):
            f = rr[i] * k * (1.05 - .1 * max(0, min(1, (z - ds[i]) / 2.5)) - .0022 * max(0, z)); q.append(Vector((math.cos(A[i]) * f * 1.28, math.sin(A[i]) * f, z)))
        return q[0].lerp(q[1], u)
    seen = lambda p, e=0: ((p.x - (0 if shade else 1.5)) / 14.8) ** 2 + ((p.z - 17.5) / 18) ** 2 + e
    ph = R.uniform(0, 6)
    for j in range(n):  # the shell
        front = j < 3; nu = (3, 5, 4)[j] if front else 2; nv = 10 if front else 4; V, F, T = [], [], []
        for i in range(nv + 1):
            for k in range(nu + 1):
                q = 0 < k < nu; u = (k + (R.uniform(-.3, .3) if q else 0)) / nu; zt = top[j] + (top[(j + 1) % n] - top[j]) * u; z = -5 + (zt + 5) * (i + (R.uniform(-.3, .3) if 0 < i < nv and q else 0)) / nv
                p = out(j + u, z); p += Vector((p.x, p.y, 0)).normalized() * (R.uniform(-.5, .4) if q else 0); V.append(p)
        base = 'navy' if j in (0, 3, 5) else 'deep'
        for i in range(nv):
            for k in range(nu):
                a, b, c, d = i * (nu + 1) + k, i * (nu + 1) + k + 1, (i + 1) * (nu + 1) + k + 1, (i + 1) * (nu + 1) + k
                for f in ([(a, b, c), (a, c, d)] if (i + k) % 2 else [(a, b, d), (b, c, d)]):
                    m = sum((V[x] for x in f), Vector()) / 3; an = math.atan2(m.z - 17, m.x); e = seen(m, .2 * math.sin(an * 3 + ph) + R.uniform(-.13, .13)) if front else 9
                    if e < .92:
                        continue
                    F.append(f); T.append('light' if R.random() < (.22 if e < 1.14 else .04) else base if R.random() < .74 else ('deep' if base == 'navy' else 'navy'))
        add(T, V, F, False, M, flip=False)
    if not through:  # the broken point
        add(['light', 'deep', 'deep', 'navy', 'light', 'navy', 'deep'], [out(j, top[j]) for j in range(n)] + [Vector((3, 1, H + 1))], [(j, (j + 1) % n, n) for j in range(n)], False, M, flip=False)
    for j in range(n):  # the inside: big calm facets, light in the middle, night at the rim
        nu, nv = ((3, 9) if not shade else (2, 5)) if j > 2 else (1, 5); V, F, T = [], [], []
        for i in range(nv + 1):
            for k in range(nu + 1):
                p = out(j + (k + (R.uniform(-.25, .25) if 0 < k < nu else 0)) / nu, -4 + 44 * (i + (R.uniform(-.25, .25) if 0 < i < nv else 0)) / nv, .9 if j > 2 else .93); V.append(p)
        for i in range(nv):
            for k in range(nu):
                a, b, c, d = i * (nu + 1) + k, i * (nu + 1) + k + 1, (i + 1) * (nu + 1) + k + 1, (i + 1) * (nu + 1) + k
                for f in ([(a, c, b), (a, d, c)] if (i + k) % 2 else [(a, d, b), (b, d, c)]):
                    m = sum((V[x] for x in f), Vector()) / 3
                    if j < 3 and seen(m) < 1.25:
                        continue
                    l = ((m.x - 1 - (0 if shade else (m.z - 17) * .3)) / (17 if shade else 13)) ** 2 + ((m.z - 17) / (20 if shade else 26)) ** 2 + R.uniform(-.16, .2); F.append(f); T.append(rim if l < .3 and not shade and R.random() < .5 else ('core' if shade else tone) if l < (.62 if shade else .5) and j > 2 else 'deep' if R.random() < .6 else 'navy')
        if F: add(T, V, F, False, M, flip=False)
    if shade:
        q = at(0, 0, 3, s=(.86, .9, .84)); lit(shade, M @ at(0, -2.4) @ q); lit(shade, M @ at(0, 1.4) @ q, .5, 'vglow' if warm else 'glow2')
        for e in EYES.get(shade, ()):
            hull('vglow' if warm else 'glow2', [(e[0] + a * .9, e[1] + y, e[2] + c * .6) for a, c in ((-1, -.4), (0, 1), (1, .4), (0, -1)) for y in (-.5, .5)], M @ at(0, -2.4) @ q)

    def ribbon(P, W, m='light', k=1.012):
        """a strip over the shell through (edge, height) points"""
        V = []
        for i, (t, z) in enumerate(P):
            q = P[min(i + 1, len(P) - 1)]; o = P[max(i - 1, 0)]; a, b = out(o[0], o[1], k), out(q[0], q[1], k); d = (b - a).normalized(); c = out(t, z, k); s = d.cross(Vector((c.x, c.y, 0)).normalized()) * W[i]; V += [c - s, c + s]
        add(m, V, [(i * 2, i * 2 + 1, i * 2 + 3, i * 2 + 2) for i in range(len(P) - 1)], False, M, flip=False)
    for j in range(n):  # worn edges: broken pieces of uneven width, gone in places
        z = R.uniform(-3, 2)
        while z < top[j] - 4:
            L = R.uniform(4, 11)
            if R.random() < (.62 if j in (1, 2) else .8):
                ribbon([(j + R.uniform(-.015, .015), z), (j + R.uniform(-.03, .03), z + L * .3), (j + R.uniform(-.02, .02), z + L * .7), (j, min(top[j], z + L))], [.05, R.uniform(.25, .62), R.uniform(.18, .5), .04])
            z += L + R.uniform(.3, 5)
    for c in range(2 if shade else 0):  # cracks over the clear ice: they fork and go out
        t, z = ((.55, 2) if c else (2.45, 32)); a = R.uniform(.4, 1.1) * (1 if z < 16 else -1); P = [(t, z)]; s = 1 if c else -1
        for i in range(6):
            a += R.uniform(-.55, .55); t += math.cos(a) * .13 * s; z += math.sin(a) * 3.2; P.append((max(.1, min(2.9, t)), max(0, z)))
        ribbon(P, [.05, .34, .2, .26, .15, .1, .02], k=1.02); q = P[2]; ribbon([q, (q[0] - s * .1, q[1] + 1.8), (q[0] - s * .16, q[1] + 4.4)], [.16, .1, .02], k=1.02)
    for i, (s, hh, q) in enumerate(friends):  # younger crystals at its side
        x = s * (r * 1.2 + 2 + 4.4 * (i // 2)); crystal((x, 1.5 - i, -4), (x + s * (5 + i * 2.4), -4 - i * 2.4, hh), q, 6, seed * 7 + i, ('navy', 'deep', 'light') if i % 2 else ('navy', 'navy', 'deep', 'light'), 'light')
    for i in range(6):
        a = pi + pi * (i + R.uniform(.2, .8)) / 6; x, y = math.cos(a) * (r * 1.3), math.sin(a) * (r * .94 + 1); hh = R.uniform(1.6, 6.4)
        crystal((x, y, -3), (x + math.cos(a) * 1.8 + R.uniform(-1, 1), y + math.sin(a) * 1.8, hh), R.uniform(.8, 1.7), 5, seed * 9 + i, ('navy', 'deep', 'light'), 'light')
    if not shade:  # what the burst threw out
        for i in range(7):
            a = -pi / 2 + (i - 3) * .27 + R.uniform(-.1, .1); d = R.uniform(15, 17.5); rock(('deep', 'light', 'navy')[i % 3], (math.cos(a) * d * 1.7, math.sin(a) * d, .3), (R.uniform(1.4, 3.2), R.uniform(1, 2), R.uniform(.8, 1.7)), seed + i, 8)
    rock('light', (R.uniform(-3, 3), 1, -.9), (r * 1.3 + 4, r * .98, 1.7), seed, 13)


def heart():
    """the Heart of the Glacier under the dome of the hall: a lit crystal held by spokes of ice that run up into the rock (z 18 .. 62)"""
    n = 7; R = random.Random(5); prof = [(.3, 18), (4.8, 23.6), (7.9, 30.4), (7.2, 37.4), (3.8, 43.6), (.3, 47)]; band = ['vhot', 'vglow', 'vglow', 'vmid', 'vdim']; jit = [[(R.uniform(-.13, .13), R.uniform(.86, 1.12), R.uniform(-1.5, 1.5)) for _ in range(n)] for _ in prof]
    def pt(t, i, k=1.0):
        a, b = int(math.floor(t)) % n, (int(math.floor(t)) + 1) % n; u = t - math.floor(t); i = max(0, min(4.999, i)); i0 = int(i); w = i - i0; q = []
        for lv in (i0, i0 + 1):
            e = [Vector((math.cos(2 * pi * (j + .5 * (lv % 2) + jit[lv][j][0]) / n) * prof[lv][0] * jit[lv][j][1] * k, math.sin(2 * pi * (j + .5 * (lv % 2) + jit[lv][j][0]) / n) * prof[lv][0] * jit[lv][j][1] * k, 32 + (prof[lv][1] + jit[lv][j][2] * (0 < lv < 5) - 32) * k)) for j in (a, b)]; q.append(e[0].lerp(e[1], u))
        return q[0].lerp(q[1], w)
    for k, m in ((.74, 1), (1, 0)):
        V = [pt(j, i, k) for i in range(5) for j in range(n)] + [pt(j, 4.999, k) for j in range(n)]; F, T = [], []
        for i in range(5):
            for j in range(n):
                a, b, c, d = i * n + j, i * n + (j + 1) % n, i * n + n + j, i * n + n + (j + 1) % n
                F += [(a, b, c), (b, d, c)] if i % 2 == 0 else [(a, b, d), (a, d, c)]; T += [band[i] if m else 'skin', (('vhot', band[i], 'vdim', band[i])[(j * 5 + i * 3) % 4]) if m else 'skin']
        add(T, V, F, False)
    for c in range(5):  # cracks from the core: forked, uneven, going out
        P = [pt(c * 1.4 + .3, 2.1, 1.0)]; t, i, a = c * 1.4 + .3, 2.1 + R.uniform(-.4, .4), R.uniform(0, 6.28); P = []; W = []
        for s in range(6):
            P.append(pt(t, i, 1.015)); W.append((.1, .42, .3, .34, .18, .02)[s]); a += R.uniform(-.7, .7); t += math.cos(a) * .24; i += math.sin(a) * .34
        tube('vhot', P, W, 3, False, caps=False); d = (P[3] - P[2]).cross(P[2] - Vector((0, 0, 32))).normalized(); tube('vhot', [P[2], P[2] + d * 1.6 + (P[3] - P[2]) * .3, P[2] + d * 2.7 + (P[3] - P[2]) * 1.2], [.24, .14, .02], 3, False, caps=False)
    for i in range(9):  # spokes: up and out into the dome
        a = 2 * pi * i / 9 + R.uniform(-.15, .15); c, s = math.cos(a), math.sin(a); L = R.uniform(24, 36); z = 38 + (i % 3) * 2.6
        crystal((c * L, s * L, 63 - i % 2 * 2), (c * 3.4, s * 3.4, z - 3), 2.7 if i % 2 else 1.8, 6, 300 + i, ('navy', 'deep', 'mid', 'light') if i % 3 else ('navy', 'violet', 'lilac'), base=1.35, tip=.12)
        if i % 3 == 0:
            crystal((c * 4, s * 4, 33), (c * 12.5, s * 12.5, 25 + i % 2 * 4), 1.6, 6, 330 + i, ('deep', 'mid', 'light'))
    crystal((0, 0, 66), (.6, 0, 42), 4.2, 6, 350, ('navy', 'deep', 'mid'), base=1.4, tip=.3)


def beam():
    """a giant prism from a wall up into the vault, 78 long (its middle at 0, the low end at -X); both ends grow out of a mass of ice in the rock"""
    crystal((-40, 0, -13.4), (43, 0, 14.4), 4.9, 7, 5, ('navy', 'navy', 'deep', 'mid', 'light'), 'edge', tip=.03, base=1.1, w=.05)
    crystal((-39, 3, -14), (8, 7, 5), 2.8, 6, 8, ('navy', 'violet', 'lilac'), 'edge'); crystal((41, -2, 15), (2, -6, -1), 2.3, 6, 18, ('navy', 'deep', 'mid'), 'edge', base=1.2)
    for s, z in ((-1, -12.6), (1, 12.6)):
        rock('navy', (s * 37.5, 0, z), (5.4, 9.4, 8.6), 40 + s, 14)
        for i in range(6):
            a = i * 1.05; crystal((s * 36, math.cos(a) * 4, z + math.sin(a) * 4), (s * (25 - i % 3 * 3), math.cos(a) * (8 + i % 2 * 3), z * .86 + math.sin(a) * (8 + i % 2 * 2)), 1.7 - i % 3 * .3, 5, 60 + i + s, ('navy', 'deep', 'mid') if i % 2 else ('navy', 'violet', 'lilac'))


def druse():
    """the ceiling's answer: points hanging from a boss of the cave's own rock that swells out of the vault; 24 across, 15 long; the ceiling at 0"""
    rock('cliffr', (0, 0, 1.6), (12.5, 11, 5.2), 12, 20, lo=.9); rock('cliffr', (-2, -2, -2.6), (8.6, 8, 3.4), 14, 14, lo=.88)
    bunch((0, 0, 1), 10, 6.2, 18.5, 12, .34, ('navy', 'deep', 'mid', 'light'), M=at(rx=180)); crystal((1, -1, -2), (2, -2, -13), 1.2, 5, 77, ('glow', 'hot'), 'hot')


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


def icicles():
    """a curtain of icicles from the ceiling, 24 wide; its root at 0 (3 in the rock)"""
    R = random.Random(4)
    for i in range(15):
        x = -12 + 24 * (i + .5) / 15 + R.uniform(-.5, .5); y = R.uniform(-1.6, 1.6); L = 3 + 10 * abs(math.sin(i * 1.13 + .5)) * R.uniform(.7, 1.1); r = .42 + L * .075
        lathe('light', [(r * 1.5, 3), (r, 0), (r * .66, -L * .55), (.03, -L)], 5, at(x, y, 0))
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


VAULT = ((15, (60.0, 58.3, 56.5, 53.3, 50.2, 45.4, 41.7, 30.7)), (55, (60.0, 58.3, 55.9, 52.3, 48.8, 44.0, 38.0, 27.0)), (92, (60.2, 58.9, 56.8, 54.1, 51.4, 48.4, 46.1, 35.1)), (128, (60.0, 58.4, 55.9, 52.9, 49.5, 46.0, 39.3, 28.3)), (165, (60.0, 58.6, 56.9, 54.1, 51.2, 49.0, 44.2, 33.2)), (200, (59.9, 58.7, 56.4, 53.3, 50.8, 48.2, 45.7, 34.7)), (232, (59.9, 58.3, 55.6, 52.4, 48.9, 45.1, 39.1, 28.1)), (268, (60.2, 58.9, 56.9, 54.1, 51.3, 47.6, 42.5, 31.5)), (305, (60.1, 58.5, 56.3, 52.9, 49.7, 44.5, 40.0, 29.0)))


def vault():
    """the vault of the Crystal Hall: nine ribs of the cave's rock from the wall to a ring round the heart's roots, half sunk in the ceiling (its heights by bearing: VAULT); origin = the floor under the heart"""
    R = random.Random(31); D = (12, 24, 36, 48, 58, 68, 77, 87)
    for a, H in VAULT:
        t = math.radians(a); c, n = math.cos(t), math.sin(t); P = []
        for i, (d, h) in enumerate(zip(D, H)):
            j = R.uniform(-1.6, 1.6) * (0 < i < 7); P.append((c * d - n * j, -(n * d + c * j), h + R.uniform(-.5, .5)))
        tube('cliffr', P, [2.2, 2.4, 2.6, 2.9, 3.2, 3.6, 4.2, 5.0], 5, False, None, caps=False, twist=R.uniform(-.2, .2))
    tube('cliffr', [(math.cos(2 * pi * i / 9) * 12.6, math.sin(2 * pi * i / 9) * 12.6, 59.6 + R.uniform(-.5, .5)) for i in range(10)], [2.8 + .5 * (i % 2) for i in range(10)], 5, False, caps=False)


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


def strata():
    """a stretch of the glacier's wall, 50 wide, 36 high: tilted beds of old ice, night below, a fault across them, stones caught in the ice"""
    R = random.Random(23); n = 14; Y = lambda x: x * x * -.0068 + 1.6; zs = [-3, 4.4, 8.2, 10, 16, 19.4, 21, 28, 35]; col = ('navy', 'deep', 'stone', 'navy', 'mid', 'deep', 'deep', 'mid'); pro = (0, -.9, .5, -1.1, .1, -1.5, -.4, .7)
    wav = [math.sin(i * .9) * 1.0 + R.uniform(-.7, .7) for i in range(n + 1)]; top = lambda x: 1 - .42 * (abs(x + 4) / 28) ** 2.4
    Zf = lambda x, z: (z * top(x) + (x * .13 + 1.1 * math.sin(x * .17 + 1) + (3.6 if x > 7 else 0)) * min(1, max(0, z / 9))) if z > 0 else z
    X = [-25 + 50 * i / n for i in range(n + 1)]; X[9] = 6.9; X.insert(10, 7.1); wav.insert(10, wav[9] - .9); N = len(X)
    for b in range(8):
        V = []
        for z, s in ((zs[b], .7), (zs[b] + .35 * (zs[b + 1] - zs[b]), 0), (zs[b + 1], .35)):
            V += [(x, Y(x) + wav[i] * (.6 + .5 * math.sin(b * 2.1)) + pro[b] + s - 1.6 - .05 * z + (R.uniform(-.45, .45) if i % 2 else 0) + (9 if b == 7 and s == .35 else 0), Zf(x, z)) for i, x in enumerate(X)]
        F = [(k * N + i, k * N + i + 1, (k + 1) * N + i + 1, (k + 1) * N + i) for k in range(2) for i in range(N - 1)]
        add(col[b], V, F, False, None, flip=False)
        if b in (1, 5):  # a line of frost on the step
            V = [(x, Y(x) + wav[i] * .8 + d - 1.6 - .05 * zs[b + 1] + pro[b], Zf(x, zs[b + 1]) + dz) for d, dz in ((-.25, -.45), (-.1, .25), (2.4, .4)) for i, x in enumerate(X)]; add('edge', V, [(k * N + i, k * N + i + 1, (k + 1) * N + i + 1, (k + 1) * N + i) for k in range(2) for i in range(N - 1) if (i * 7 + b) % 5], False, None, flip=False)
    for i, (x, z, s) in enumerate(((-17, 7, 2.4), (-11.6, 9.8, 1.5), (-6, 8.6, 3.0), (-.6, 10.6, 1.3), (3.6, 9.6, 2.1), (11, 14, 2.6), (15.4, 14.6, 1.4), (19.6, 14, 2.1), (-14, 21.6, 1.7), (-3, 23, 2.2), (-20, 2.4, 2.8), (13, 3, 2.2))):
        rock('stone', (x, Y(x) - 2.2, z + (0 if z > 4 else -.6)), (s * 1.25, 1.7 + s * .25, s * .85), 60 + i, 9)
    for i in range(9):
        x = -20 + 5 * i; lathe('mid', [(.55, 1), (.4, 0), (.03, -2.4 - 2.6 * abs(math.sin(i * 1.7)))], 5, at(x, Y(x) - 2.7 - .05 * 21, Zf(x, 21)))
    for x in (-15, 2, 17):
        rock('mid', (x, Y(x) - 1.6, -.9), (9.6, 4.6, 1.7), int(x) + 40, 11)


def mouth2():
    """a way broken through the glacier: one mass of rock round a crooked arch, its rim buried in the wall, so the corner over each leg is full rock and never a bare beam;
    left a stepped buttress of split slabs, right a frozen fall run down over the rock, three wedges jammed over the crown and sloping down to the legs; clear 25 wide, 20.5 high; whole 56 x 40.
    One opening, no teeth or icicles under the arch, no single stones in it: those read as the head of a beast"""
    R = random.Random(12)
    I = [(-12.7, -4), (-13.1, 5), (-12.9, 12), (-11.4, 17.4), (-7.6, 21.6), (-2.2, 24.4), (3.4, 24), (8, 21.4), (11.6, 17), (13.4, 11), (13.6, 4.6), (12.9, -4)]
    O = [(-28, -4), (-28.4, 8), (-27, 18.6), (-23.4, 27.4), (-16.6, 34), (-6.4, 37.4), (4.6, 37), (14.2, 33.4), (21, 26.6), (25, 17.4), (26.4, 7.4), (26, -4)]
    K = ((0, 5, 0, 0), (0, -2.8, .5, .5), (.24, -4.7, .7, 1.1), (.62, -2.9, .8, 1.5), (1, 9, 0, 0))  # how far out, y, jitter
    n = len(I); V, F, T = [], [], []
    for k, y, j, jy in K:
        for (a, b), (c, d) in zip(I, O):
            V.append((a + (c - a) * k + R.uniform(-j, j) * (k > 0), y + R.uniform(-jy, jy), b + (d - b) * k + (R.uniform(-j, j) if b > 0 else 0)))
    for i in range(len(K) - 1):
        for j in range(n - 1):
            a, b, c, d = i * n + j, i * n + j + 1, i * n + n + j, i * n + n + j + 1
            for f in ((a, b, c), (b, d, c)) if (i + j) % 2 else ((a, b, d), (a, d, c)):
                F.append(f); T.append('slate' if i == 0 or R.random() < .3 else 'cliffr' if R.random() < .62 else 'mid' if i == 2 and R.random() < .35 else 'slate')
    add(T, V, F, False, None, flip=False)

    def slab(P, y0, y1, r):  # a split block: outline (x, z), front broken by a ridge off its middle and a chipped shoulder
        cx, cz = (sum(p[k] for p in P) / len(P) for k in (0, 1)); hull('rim', [(x, y, z) for x, z in P for y in (y0 + 1.6, y1)] + [(cx + (x - cx) * (.45, .8)[i % 2] + r, y0 + .5 * (i % 2), cz + (z - cz) * (.55, .85)[i % 2]) for i, (x, z) in enumerate(P)])
    slab([(-27, -4), (-18.6, -4), (-19.4, 13), (-22, 17.4), (-26, 14)], -5, 4, -.5); slab([(-20.6, -4), (-13.4, -4), (-13.6, 15), (-16.6, 21.6), (-20, 19)], -6.6, 3, .8)  # the buttress
    slab([(-18.6, 17), (-12.6, 16.6), (-5, 24.2), (-7.4, 32), (-17, 28)], -6.4, 3, .6); slab([(-7, 24.4), (4.8, 24.2), (7.4, 33.6), (-1, 36), (-9.4, 32.6)], -7, 4, -.7); slab([(3.6, 24.2), (9.4, 20.8), (14.6, 15.6), (20, 22), (15.4, 29), (5.4, 32.6)], -6.6, 3, .5)  # the wedges
    mottle('rim', lambda c, q: 'mid' if q.z > .72 and c.z > 12 else 'slate' if q.z < -.2 or q.x > .55 or noise.noise(c * .21) > .38 else 'cliffr')
    for m, P, r in (('mid', [(15.6, 1, 28), (16.6, -4.2, 22), (15.4, -5.2, 12), (16.4, -5.8, 4), (15.8, -6.4, -3)], (1.2, 2.1, 1.7, 2.5, 3.8)), ('mid', [(20, 1, 25), (20.2, -4, 17.6), (19.8, -4.6, 8), (21, -5, -3)], (.9, 2.0, 1.6, 3.4)), ('slate', [(18, 1, 24), (18.2, -3.4, 12), (18.2, -4.6, -3)], (1.6, 2.2, 3.2))):  # the frozen fall
        tube(m, P, r, 6, False, caps=False)
    for x, y, s, m in ((-19.4, -7.4, 1.7, 'cliffr'), (-15.6, -7.6, 1.2, 'slate'), (24.4, -5, 2.1, 'cliffr')):  # what has fallen
        rock(m, (x, y, s * .25), (s * 1.25, s, s * .85), int(x) + 60, 8)


def cradle():
    """a bank of ice where eggs lie frozen in the wall as in amber, 34 wide, 20 high: five of them, each in its own lit hollow"""
    R = random.Random(12); Y = lambda x: x * x * -.0068 + 1.5
    S = [(-11, 5.4, 9.4, -9), (-2.4, 3.6, 10.6, 5), (7.2, 5, 9.2, 10), (-6.6, 13.2, 7.4, 12), (2.8, 13.4, 7.8, -14)]
    for i, (x, z, w, h) in enumerate(((-13, 5, 8, 9), (-3, 4, 9, 8.4), (8, 5, 9, 9), (15.6, 2.4, 5, 6), (-8, 14, 7.4, 7), (3, 14.6, 7, 7.4), (-17, 1, 5, 6))):
        rock(('navy', 'deep', 'navy', 'deep', 'deep', 'navy', 'deep')[i], (x, Y(x) + .4, z), (w, 5.4, h), 30 + i, 16, lo=.86)
    for i, (x, z, h, t) in enumerate(S):
        y = Y(x) - 4.2; egg((x - h * .5 * math.sin(math.radians(t)), y - .8, z - h * .46), h, 40 + i, tilt=t, lite=True); n = 5; a0 = R.uniform(0, 1)
        for j in range(n):  # broken ice round every egg
            a = a0 + 2 * pi * j / n; q = R.uniform(.5, .6); px, pz = x + math.cos(a) * h * q * .9, z + math.sin(a) * h * q
            if pz > -1: crystal((px, y + 2.4, pz), (px + math.cos(a) * 2.6, y - 2 - R.uniform(0, 2), pz + math.sin(a) * 2.6), R.uniform(1.7, 2.5), 5, i * 20 + j, ('deep', 'light') if j % 3 else ('navy', 'deep'), 'light', tip=.4)
    for x in (-12, 4, 15):
        rock('light', (x, Y(x) - 4, -.9), (7, 3.6, 1.6), int(x) + 30, 11)


def gnawed():
    """a pillar of ice the wyrms have wound round: a waist worn thin, a polished groove climbing it like a screw; 15 across, 42 high"""
    n, m = 11, 17; V, F, T = [], [], []; R = random.Random(3)
    for i in range(m + 1):
        z = -4 + 46 * i / m; u = (z - 17) / 25; r = 3.5 + 4.4 * abs(u) ** 1.7
        for j in range(n):
            a = 2 * pi * j / n; g = max(0, math.cos(a - z * .36)) ** 3; V.append((math.cos(a) * r * (1.12 - .34 * g) + 1.1 * math.sin(z * .12), math.sin(a) * r * (1.12 - .34 * g), z + R.uniform(-.3, .3)))
    for i in range(m):
        for j in range(n):
            z = -4 + 46 * (i + .5) / m; g = math.cos(2 * pi * (j + .5) / n - z * .36); F.append((i * n + j, i * n + (j + 1) % n, i * n + n + (j + 1) % n, i * n + n + j)); T.append('light' if g > .86 else 'mid' if g > .5 else 'navy' if g < -.3 else 'deep')
    add(T, V, F, False)
    for i in range(9):
        a = -.4 - i * .32; rock('mid' if i % 2 else 'light', (math.cos(a) * (7 + i % 3), math.sin(a) * (6 + i % 3 * 1.4), .2), (1.5 - i % 3 * .3, 1.1, .8), i, 7)
    for i in range(5):
        a = pi + i * .8; lathe('light', [(1, 2), (.7, 0), (.03, -5 - i % 3 * 2)], 5, at(math.cos(a) * 5.6 + 1, math.sin(a) * 5.4, 37)); 
    rock('light', (0, 0, -.9), (10, 8, 1.9), 5, 13)


def prow():
    """the bow of a ship the dragon carried into its hoard: it breaks out of a wall of ice, its load of silver and gold runs out of the torn planks; 30 wide, 26 high"""
    M = at(0, 5, 5.5, rz=-24, rx=-13, ry=9); S = [(8, 7.6, -5, 9), (1, 7.4, -4.8, 9.2), (-6, 6.2, -4, 10), (-12, 3.9, -2.4, 11.6), (-17, 1.1, .8, 14)]; k = 5; V = []
    for y, w, z0, z1 in S:
        for s in (-1, 1):
            V += [(s * w * math.sin(pi / 2 * min(1, .12 + i / k)) ** .8, y - 1.6 * i / k, z0 + (z1 - z0) * i / k) for i in range(k + 1)]
    q = 2 * (k + 1); F, T = [], []
    for a in range(len(S) - 1):
        for s in (0, 1):
            for i in range(k):
                if s == 0 and a == 1 and i in (1, 2) or s == 0 and a == 2 and i == 1: continue  # the breach
                o = a * q + s * (k + 1) + i; f = (o, o + 1, o + q + 1, o + q); F.append(f if s else tuple(reversed(f))); T.append('wood' if (i + a // 2) % 2 else 'leather')
    add(T, V, F, False, M, flip=False); add(['leather'] * len(F), V, [tuple(reversed(f)) for f in F], False, M @ at(s=.985), flip=False)
    for s in (0, 1):  # rail and strakes
        for i in (3, 5):
            tube('wood', [Vector(V[a * q + s * (k + 1) + i]) * 1.01 for a in range(len(S))], .55 if i == 5 else .3, 4, False, M)
    tube('wood', curve([(0, 4, -6), (0, -8, -4.4), (0, -15.4, 0), (0, -19, 7), (0, -20.4, 14), (0, -18, 19), (0, -14.4, 19), (0, -14.4, 16)], 3), [1.2] * 12 + [1.1, 1, .95, .9, .85, .8, .7, .6, .5, .4][:10], 6, False, M)  # the stem, curled at its head
    tube('leather', [(0, -6, 9), (2.6, -3, 21), (3.4, -2.6, 25)], [1.0, .75, .3], 6, False, M); box('leather', (0, -4, 9.6), (13, 1, .8), M)
    crystal((9, 8, -4), (15, 2, 27), 6, 6, 21, ('navy', 'deep', 'light'), 'light'); crystal((-9, 9, -4), (-15, 3, 21), 5.4, 6, 22, ('navy', 'navy', 'deep'), 'light'); crystal((1, 11, -4), (0, 8, 31), 6, 6, 23, ('navy', 'deep', 'light'), 'light'); crystal((13, 1, -4), (18, -5, 11), 2.8, 6, 24, ('navy', 'deep', 'light'), 'light')
    for i in range(7):
        p = M @ Vector(V[(i % 4) * q + (i % 2) * (k + 1) + k]); lathe('light', [(.5, .4), (.36, -.6), (.03, -2.6 - i % 3 * 1.4)], 5, at(p.x, p.y, p.z))
    heap(8, 5.6, 4.6, 9, 9, at(-9, -4.6, -.2)); coin(-15, -8, .3, .8, random.Random(1)); goblet(at(-5, -9, .9, rx=74, rz=20), 'goldl'); rock('light', (4, -2, -.9), (13, 7, 1.9), 8, 12)


def scales():
    """scales Vaelgrath has shed, as tall as a man and more: they stand in the snow like shields; 24 wide, 13 high"""
    for i, (x, y, h, rz, rx, m) in enumerate(((-8.6, .6, 11, 14, 12, 'scale'), (-1.6, 2.4, 14.6, -8, 9, 'pearl'), (6.4, .8, 10.6, -24, 16, 'scale'), (2.4, -4.4, 6.6, 20, 32, 'pearl'), (-6, -5, 5.4, -30, 48, 'scale'), (11.6, -2.6, 7.4, -40, 22, 'pearl'))):
        w = h * .37; P = [(0, 1.06), (-.42, .93), (-.92, .62), (-1, .3), (-.6, -.1), (.6, -.1), (1, .3), (.92, .62), (.42, .93)]; q = at(x, y, -1.4, rz=rz, rx=-rx)
        A = [(a * w, -.09 * w * (1 - a * a) * 4 + .2, b * h) for a, b in P]; B = [(a * w * .8, y1 - .45, .06 * h + b * h * .84) for (a, b), (_, y1, _) in zip(P, A)]; C0 = (0, -.62 * w, h * .46); n = len(P)
        add('light', A + B, [((j + 1) % n, j, n + j, n + (j + 1) % n) for j in range(n)], False, q, flip=True); add([m if j < 4 else 'scale' for j in range(n)], B + [C0], [((j + 1) % n, j, n) for j in range(n)], False, q, flip=True); add('scale', A, [tuple(reversed(range(n)))], False, q, flip=True)
    rock('light', (0, 0, -.8), (15, 6.6, 1.9), 3, 13)


def slit():
    """the sky over the Crevasse: a torn gap in the ice, 104 long along X, 0-8 wide, bright; broken lips of ice hang round it (the ceiling at 0)"""
    R = random.Random(31); n = 22; X = [-51 + 102 * i / n for i in range(n + 1)]; c = [3.4 * math.sin(i * .55) + R.uniform(-1.2, 1.2) for i in range(n + 1)]; w = [max(.05, (2.5 + 1.9 * math.sin(i * 1.3 + 1)) * math.sin(pi * i / n) ** .5 + R.uniform(-.7, .7) * (0 < i < n)) for i in range(n + 1)]
    for k, m, z in ((1, 'sky', -.35), (.5, 'day', -.5)):
        V = [(x, c[i] + s * w[i] * k, z) for i, x in enumerate(X) for s in (-1, 1)]; add(m, V, [(i * 2, i * 2 + 1, i * 2 + 3, i * 2 + 2) for i in range(n)], False, None, flip=False)
    for s in (-1, 1):
        V, F, T = [], [], []
        for i, x in enumerate(X):
            e = c[i] + s * w[i]; j = R.uniform(-.5, .5); V += [(x, e, .6), (x + j, e + s * .3, -1.2 - R.uniform(0, 1.6)), (x - j, e + s * (2.4 + R.uniform(0, 1.6)), -1.5 - R.uniform(0, 1)), (x, e + s * (7.4 + R.uniform(-1, 1.5)), .8)]
        for i in range(n):
            for k in range(3):
                a = i * 4 + k; f = (a, a + 1, a + 5, a + 4); F.append(f if s < 0 else tuple(reversed(f))); T.append(('light', 'mid', 'deep')[k] if (i + k) % 5 else 'deep')
        add(T, V, F, False, None, flip=False)
    for i in range(17):
        j = 1 + (i * 5) % (n - 1); s = (-1, 1)[i % 2]; lathe('light' if i % 2 else 'mid', [(.8, 0), (.6, -1.6), (.03, -4 - 5 * abs(math.sin(i * 1.9)))], 5, at(X[j] + R.uniform(-1.5, 1.5), c[j] + s * (w[j] + 1.6), -.6))


def cliff(seed):
    """a wall of the Crevasse, 40 long, 44 high: beds of old ice, darker with depth, leaning out over the way"""
    R = random.Random(seed); n = 9; zs = [-3, 4, 9, 15.5, 21, 28, 35, 45]; col = ['navy', 'navy', 'deep', 'navy', 'mid', 'deep', 'light']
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
    x = R.uniform(-7, 7); V0 = lambda x, z: (x, base[max(0, min(n, int(round((x + 20) * n / 40))))] * .8 + lean(z) - 1.35, z)
    def vein(x, z, a, L, w, d):  # a lit vein: it forks, thins and goes out
        P, W = [V0(x, z)], [w * .5]
        for i in range(5):
            a += R.uniform(-.5, .5); x += math.cos(a) * L / 5; z += math.sin(a) * L / 5; P.append(V0(x, z)); W.append(w * (1 - (i + 1) / 5) ** .8 * R.uniform(.6, 1.35) + .02)
            if d and i in (0, 2, 3): vein(x, z, a + (1 if i != 2 else -1) * R.uniform(.6, 1.2), L * R.uniform(.3, .55), W[-1] * .75, d - 1)
        tube('dim' if d == 0 else 'glow2', P, W, 4, False)
    vein(x, 7, 1.2, 17, .42, 1); vein(x - 11 if x > 0 else x + 11, 19, -.4, 9, .24, 1)
    for i in range(7):  # stones caught in the ice
        x = -17 + 5.6 * i; z = (6, 12.6, 3, 24, 11, 18, 5)[(i + seed) % 7]; s = R.uniform(1.2, 2.8); rock('stone', (x, V0(x, z)[1] + .2, z), (s * 1.2, 1.5, s * .85), seed * 9 + i, 9)
    for i in range(11):  # icicles under the ledges
        k = 4 if i % 3 else 6; u = i / 10; z = zs[k] + .3; L = R.uniform(1.4, 4.2); lathe('mid', [(.5, z + .8), (.34, z - .4), (.03, z - L)], 5, at(-18 + 36 * u, base[min(n, int(u * n))] + lean(z) - 1.2, 0))
    for i in range(6):
        rock('snow', (-17 + 7 * i, -2 + R.uniform(-1, 1), -.9), (R.uniform(4, 6), 3.4, R.uniform(1.8, 3)), seed * 5 + i, 9)


# ------------------------------------------------------------------------------------------------------------- bones
def ribs(broken=0):
    """a pair of ribs over the hall: feet 57 to each side, top 46 (scaled in place.json); broken = both snapped high over the ways in, nothing of them lower than 33"""
    P = [(1.6, 0, 45), (9, -.6, 47.6), (21, -1, 47), (34, -.8, 42.4), (45.6, 0, 34), (53.6, .4, 23), (57.4, .6, 11), (57.6, 0, 0), (55.6, 0, -6)]
    for k in (-1, 1):
        q = curve([(k * x, y, z) for x, y, z in P], 2); n = len(q); r = [2.5, 2.1, 1.7, 1.65, 1.7, 1.8, 1.9, 2.0, 2.0, 1.95, 1.85, 1.75, 1.65, 1.6, 1.6, 1.7, 1.6]
        r = [v * (1 + .09 * math.sin(i * 2.3 + k)) for i, v in enumerate(r)]; cut = (9 if k < 0 else 8) if broken else n
        tube('bone', q[:cut], r[:cut], 8, flat=.78); e = q[cut - 1]
        if broken:
            for i in range(4):
                a = i * 1.7; d = (q[cut - 1] - q[cut - 2]).normalized(); s = Vector((math.cos(a) * .9, math.sin(a) * .9, 0)); tube('bone', [e + s - d * 2, e + s * .7 + d * (1 + i % 2 * 1.6)], [.75, .05], 4, False)
        for i, (i0, m, a) in enumerate(((1, 4, .2), (4, 3, -.7), (5, 3, .9)) if broken else ((1, 4, .2), (5, 4, -.7), (8, 5, .7), (11, 4, -.4))):
            fissure(q[:cut], r[:cut], a * k, i0, m, 30 + i * 3 + k, .26, .78)
        for i in range(3, min(cut - 1, 12), 2):  # ice that has dripped from the bone
            L = 2.2 + 3.4 * abs(math.sin(i * 2.3 + k)); lathe('light', [(.75, .2), (.5, -1.2), (.03, -1.2 - L)], 5, at(*q[i]))
        if not broken:
            rock('snow', (k * 57.2, 0, -.5), (5, 5, 2.4), 3 + k, 10); crystal((k * 58, -2.4, -2), (k * 55.6, -4.4, 6.5), 1.1, 5, 20 + k, ('deep', 'mid', 'light')); crystal((k * 60, 2, -2), (k * 59, 1, 10), 1.5, 5, 25 + k, ('navy', 'violet', 'lilac'))
    mottle('bone', old_bone)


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
    P = [(x, .2, Z(x) + .2) for x in [-60 + 6 * i for i in range(21)]]; tube('glow', P, .85, 5); mottle('bone', old_bone)


def carve(m, inner, V, F, cuts, floor):
    """the closed mesh V, F with ellipsoids (centre, radii, turn) cut out: hollows with real depth, their walls in the colour `inner`; floor(centre, normal): faces that are `inner` too"""
    def obj(V, F):
        b = bmesh.new(); vs = [b.verts.new(v) for v in V]
        for f in F:
            b.faces.new([vs[i] for i in f])
        bmesh.ops.triangulate(b, faces=[f for f in b.faces if len(f.verts) > 4]); bmesh.ops.recalc_face_normals(b, faces=b.faces); me = bpy.data.meshes.new('t'); b.to_mesh(me); b.free()
        o = bpy.data.objects.new('t', me); bpy.context.scene.collection.objects.link(o); return o
    o = obj(V, F); L, I = [], []
    for c, r, t in cuts:
        T = at(*c, *t); ks = 12; W = [T @ Vector((math.cos(2 * pi * k / ks) * math.sin(b) * r[0], math.sin(2 * pi * k / ks) * math.sin(b) * r[1], math.cos(b) * r[2])) for b in (.4, 1.05, pi - 1.05, pi - .4) for k in range(ks)]
        q = obj(W, [(i * ks + j, i * ks + (j + 1) % ks, (i + 1) * ks + (j + 1) % ks, (i + 1) * ks + j) for i in range(3) for j in range(ks)] + [tuple(range(ks)), tuple(range(3 * ks, 4 * ks))])
        d = o.modifiers.new('b', 'BOOLEAN'); d.operation = 'DIFFERENCE'; d.solver = 'EXACT'; d.object = q; L.append(q); I.append((T.inverted(), r))
    bpy.context.view_layer.update(); me = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); P = [v.co.copy() for v in me.vertices]
    ins = lambda p: any(sum(((T @ p)[i] / r[i]) ** 2 for i in range(3)) < 1.03 for T, r in I)
    FF = [tuple(f.vertices) for f in me.polygons]; TT = [inner if floor(f.center, f.normal) or ins(f.center) and all(ins(P[i]) for i in f.vertices) else m for f in me.polygons]
    add(TT, P, FF, False, None, flip=False)
    for q in [o] + L:
        bpy.data.objects.remove(q)


def skull():
    """the dragon's skull over the way to the gate, its nose bowed to the one who comes; the way runs through the open jaws: clear 30 wide, 21 high under the teeth.
    Real size (scale 1): 62 long, 78 across the horns; narrow snout with a ridge, straight brows, a lower jaw on its joint with teeth all along"""
    B = 'bone'
    # the loft of the face, from the neck to the beak: y, half width, z of the tooth row, z of the ridge
    S = [(-14, 11.6, 31.5, 46.4), (-22, 11.2, 30.6, 46), (-29, 8.8, 29, 42.4), (-36, 7.1, 27.4, 38.6), (-43, 6.3, 25.8, 35.6), (-50, 5.8, 24.2, 33.2), (-56, 5.2, 22.8, 31.4), (-60.5, 3.7, 21.6, 29), (-63, 1.4, 20.4, 25.6)]
    prof = ((-.9, 0), (-1.0, .2), (-.94, .5), (-.6, .76), (-.3, .84), (-.17, 1), (.17, 1), (.3, .84), (.6, .76), (.94, .5), (1.0, .2), (.9, 0)); n = len(prof)

    def at_face(s, h, k=1, out=0.0):
        """a point on the loft: s = section (0 .. 8), h = along the side from the teeth (0) to the ridge (5)"""
        i = min(len(S) - 2, int(s)); u = s - i; a = [S[i][m] + (S[i + 1][m] - S[i][m]) * u for m in range(4)]; g = min(4, int(h)); w = h - g; x = prof[6 + 5 - g][0] * (1 - w) + prof[max(6, 6 + 4 - g)][0] * w; z = prof[6 + 5 - g][1] * (1 - w) + prof[max(6, 6 + 4 - g)][1] * w
        return Vector((k * (x * a[1] + out), a[0], a[2] + z * (a[3] - a[2]) + out * (.6 if h > 2 else 0)))
    V = [(x * w, y, z0 + h * (z1 - z0)) for y, w, z0, z1 in S for x, h in prof]; F = [(i * n + j, i * n + (j + 1) % n, i * n + n + (j + 1) % n, i * n + n + j) for i in range(len(S) - 1) for j in range(n)] + [tuple(range((len(S) - 1) * n, len(S) * n)), tuple(reversed(range(n)))]
    # the eyes: big round hollows, deep and dark, no light in them; the long hollow of the snout; the nostrils
    EYE = (8.9, -27.6, 37.4); teeth = lambda y: max(a[2] + (b[2] - a[2]) * (y - a[0]) / (b[0] - a[0]) for a, b in zip(S, S[1:]) if a[0] + .01 >= y >= b[0] - .01)
    carve(B, 'void', V, F, [((k * c[0], c[1], c[2]), r, (0, 0, k * t)) for k in (-1, 1) for c, r, t in ((EYE, (5.2, 5.0, 4.5), 14), ((7.6, -41.6, 30.4), (2.6, 4.6, 1.7), 6), ((5.5, -57, 27.6), (2.2, 2.6, 1.7), 12))], lambda c, nm: nm.z < -.6 and c.z < teeth(c.y) + .3)
    hull(B, [(k * x, y, z) for x, y, z in ((5, -16, 47), (10.6, -13, 44), (12, -6, 41), (9, 0, 36), (9, -2, 31), (3, 2, 42), (3.4, -10, 48.4), (3, -22, 46.4)) for k in (-1, 1)])  # the brain case
    for i in range(5):  # low plates behind the brow, on the crown
        y = -21 + i * 4.6; z = 46 + (.8, 2, 2.4, 1.2, -1.6)[i]; hull('horn', [(k * .8, y - 2, z - 1.6) for k in (-1, 1)] + [(k * .9, y + 2, z - 1.6) for k in (-1, 1)] + [(0, y + 2.8, z + (2.2, 3, 3.6, 3.2, 3)[i])])
    for k in (-1, 1):
        m = Matrix.Diagonal((k, 1, 1, 1)); f = lambda s, h, o=0.0: at_face(s, h, k, o)
        Tb = lambda c, P, r, nn=6, s=3, fl=1: tube(c, [m @ p for p in curve(P, s)], [r[0] + (r[1] - r[0]) * i / ((len(P) - 1) * s) for i in range((len(P) - 1) * s + 1)], nn, False, None, True, fl)
        # the ring of the eye: an even round arch, its ends as low as each other (no frown)
        Q = curve([(6.7, -32.4, 34.6), (6.5, -32.2, 38.6), (7.5, -29, 42), (9.8, -24.8, 41.6), (11.7, -22, 37.8), (11.5, -22.6, 33.6)], 2); tube(B, [m @ p for p in Q], [.35, .9, 1.25, 1.4, 1.5, 1.55, 1.55, 1.5, 1.4, 1.1, .5], 6, False)
        hull(B, [(k * x, y, z) for x, y, z in ((8, -21, 45.6), (11.6, -21, 42.6), (13.6, -12, 45.4), (14, -11, 42), (6, -12, 47.6), (9, -23, 43))])  # the temple, under the horns
        Tb(B, [(12.6, -12, 44), (14, -13.4, 38), (13.4, -15, 32)], (2.0, 2.3)); Tb(B, [(14, -9, 31.4), (13.4, -17, 31.8), (10.8, -25.6, 32), (8.4, -33, 31.6)], (2.7, 1.1), 6, 3, .8)  # behind the eye; the cheek
        # seams
        for P in (((3.0, 3.8), (3.5, 3.5), (4.1, 3.7), (4.8, 3.3), (5.4, 3.5)), ((5.1, 2.7), (5.25, 2.0), (5.05, 1.3), (5.2, .5)), ((.3, 4.6), (.8, 3.9), (1.1, 4.2), (1.6, 3.6)), ((6.1, 3.9), (6.4, 3.0), (6.2, 2.4), (6.6, 1.6)), ((3.4, 1.2), (3.9, 1.7), (4.4, 1.3), (4.9, 1.6))):
            tube('bone2', [f(s, h, .06) for s, h in P], [.14] + [.3, .22, .34][:len(P) - 2] + [.08], 3, False, caps=False)
        # horns: the great pair out and up past the last rib, a lesser pair below, spikes on the cheek
        Q = curve([(8.6, -12, 45), (14, -15, 47.8), (20.4, -21, 47.6), (27, -30, 48.6), (32.6, -41, 53.6)], 4); W = [3.3 * (1 - .93 * (i / 16) ** 1.25) + (.3 if i % 2 else -.08) for i in range(17)]; tube('horn', [m @ p for p in Q], W, 7, False)
        Tb('horn', [(12.6, -10, 41), (20, -11, 42.6), (26, -18, 42), (29, -26, 45)], (2.1, .12), 6); Tb('horn', [(13.4, -10, 32), (18.4, -9, 31), (22, -12, 28.4)], (1.6, .1), 5); Tb('horn', [(12.4, -17, 30.8), (15.6, -18, 29.4), (17.6, -20, 27)], (1.0, .08), 5)
        for i in range(12):  # upper teeth: two fangs, the rest tapering back
            s = 7.55 - i * .55; L = (2.6, 6.2, 3, 3.8, 5.4, 3.2, 3.9, 3, 3.4, 2.6, 2.6, 2)[i]; p = f(s, .12, -.5); r = .5 + L * .09; tube('tooth', [p + Vector((0, 0, 1)), p + Vector((k * .25, -.5, -L * .5)), p + Vector((k * -.1, .5, -L))], [r, r * .72, .05], 5, False)
        # the lower jaw: joint, a broad plate behind it, the body straight down at the side of the way, the chin turned to the hall
        ball(B, (k * 14.6, -8.6, 31.6), (2.6, 2.9, 2.9), 8, 5); J = [(15, -9, 31, 3.2), (15.6, -8.6, 26, 3.9), (16.6, -9.4, 20, 3.7), (17.4, -11.4, 14, 3.1), (18.3, -13, 8.6, 2.6), (18.8, -15.4, 4.4, 2.2), (18.7, -17.8, 2.8, 1.8), (18.1, -19.6, 4.2, 1.0)]
        VV, FF = [], []; nj = 8
        for i, (x, y, z, d) in enumerate(J):
            a = Vector(J[max(0, i - 1)][1:3]); b = Vector(J[min(len(J) - 1, i + 1)][1:3]); t = (b - a).normalized(); nn2 = Vector((t.y, -t.x))  # across the jaw, towards the teeth (forward, up)
            for j in range(nj):
                c = 2 * pi * j / nj; VV.append((k * (x + math.sin(c) * (1.45 if i < 6 else 1.1)), y + nn2.x * math.cos(c) * d, z + nn2.y * math.cos(c) * d))
        FF = [(i * nj + j, i * nj + (j + 1) % nj, i * nj + nj + (j + 1) % nj, i * nj + nj + j) for i in range(len(J) - 1) for j in range(nj)] + [tuple(range(nj)), tuple(range((len(J) - 1) * nj, len(J) * nj))]; add(B, VV, FF, False)
        for i in range(10):  # its teeth, from the chin to the joint
            t = .25 + i * .56; q = len(J) - 1 - t; a = int(q); u = q - a; x, y, z, d = [J[a][m2] + (J[a + 1][m2] - J[a][m2]) * u for m2 in range(4)]; tv = (Vector(J[a + 1][1:3]) - Vector(J[a][1:3])).normalized(); o = Vector((0, tv.y, -tv.x)); up = o * .8 + Vector((0, 0, .55)); up.normalize()
            L = (3, 6.4, 3.4, 4.2, 5.2, 3.6, 4, 3.4, 3, 2.4)[i]; p = Vector((k * x, y, z)) + o * d * .8; r = .5 + L * .09; tube('tooth', [p, p + up * L * .55 + Vector((0, 0, 0)), p + up * L * .95 + Vector((0, .1 * L, .16 * L))], [r, r * .7, .05], 5, False)
        tube('bone2', [Vector((k * (x + 1.42), y - .3, z)) for x, y, z, d in J[1:7]], [.08, .2, .16, .22, .16, .06], 3, False, caps=False)
        crystal((k * 25, -2, -3), (k * 28, -7, 14), 2.2, 6, 5 + k, ('navy', 'deep', 'light'), 'light'); crystal((k * 22.6, -5, -3), (k * 23.6, -8, 6), 1.4, 5, 9 + k, ('deep', 'light'), 'light'); rock('light', (k * 21.4, -13, -.6), (4.4, 6, 1.6), 14 + k, 10)
    for i in range(8):  # ice on the upper jaw
        p = at_face(2.2 + i * .7, .3, (-1) ** i, .2); lathe('light', [(.6, .6), (.36, -.8), (.03, -2.6 - i % 3 * 1.2)], 5, at(*p))
    mottle(B, old_bone)


def stumps():
    """the last ribs before the skull, snapped at the shoulder: they frame the head and leave it free (feet 57 to each side, tips 36 high)"""
    P = [(42, -.4, 37), (47.6, 0, 32), (53.6, .4, 23), (57.4, .6, 11), (57.6, 0, 0), (55.6, 0, -6)]
    for k in (-1, 1):
        q = [Vector((k * p.x, p.y, p.z)) for p in curve(P, 2)]; q = q[(0 if k < 0 else 2):]; n = len(q); r = [1.75 + .25 * math.sin(pi * i / n) for i in range(n)]; tube('bone', q, r, 7, flat=.78); d = (q[0] - q[1]).normalized(); fissure(q, r, .4 * k, 1, 3, 70 + k, .24, .78); fissure(q, r, -.6 * k, 4, 3, 74 + k, .24, .78)
        for i in range(4):
            a = i * 1.7; s = Vector((0, math.cos(a) * .95, math.sin(a) * .95)); tube('bone', [q[0] + s - d * 1.6, q[0] + s * .6 + d * (1.2 + i % 2 * 2)], [.8, .05], 4, False)
        tube('light', [q[0] + Vector((0, 0, 1)), q[1] + Vector((0, 0, 1.4)), q[2] + Vector((0, 0, 1.2))], [1.5, 1.6, .3], 6, False)
        for i in (1, 3, 4):
            lathe('light', [(.75, .2), (.5, -1.2), (.03, -4 - i)], 5, at(*q[i]))
        rock('light', (k * 57.2, 0, -.5), (5.4, 5.4, 2.6), 3 + k, 10); crystal((k * 58, -2.4, -2), (k * 55.6, -5, 8.5), 1.4, 5, 20 + k, ('light',), 'light')
    mottle('bone', old_bone)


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
    rock('snow', (-2, 1, -1), (22, 5, 2.4), 4, 14); mottle('bone', lambda c, nm: 'boned' if old_bone(c, nm) == 'boned' else 'bone')


# ------------------------------------------------------------------------------------------------- hatchery and burrows
def egg(c, h, seed, M=None, hatch=False, tilt=0, lite=False):
    """a dragon's egg in overlapping dark scales; the light of the young one shows between them, strongest in the middle"""
    q = at(*c, ry=tilt); q = M @ q if M else q; r = h * .37; R = random.Random(seed)
    P = lambda t: (r * math.sin(pi * min(.985, max(.02, t))) ** .8 * (1.12 - .32 * t), h * t)
    n = 7 if lite else 10; ts = [.03, .3, .52, .74, .97] if lite else [.03, .2, .36, .52, .68, .84, .97]; V = [(math.cos(2 * pi * j / n) * a, math.sin(2 * pi * j / n) * a, z) for a, z in map(P, ts) for j in range(n)]; F, T = [], []
    for i in range(len(ts) - 1):
        for j in range(n):
            F.append((i * n + j, i * n + (j + 1) % n, i * n + n + (j + 1) % n, i * n + n + j)); T.append('vhot' if i in (2, 3) else 'vglow')
    add(T, V, F, True, q); rows, m = (5, 7) if lite else (7, 10); st = .185 if lite else .128
    for row in range(rows):
        t0 = .02 + row * st; g = .88 if row in (2, 3, 4) else .96
        for j in range(m):
            an = 2 * pi * (j + .5 * (row % 2)) / m + R.uniform(-.03, .03); w = pi / m * g; dt = st * 1.45 * R.uniform(.93, 1.05); e = lambda t, d, k: (math.cos(an + d) * P(t)[0] * k, math.sin(an + d) * P(t)[0] * k, P(t)[1])
            A = [e(t0, 0, 1.03), e(t0 + dt * .45, -w, 1.03), e(t0 + dt, 0, 1.16 if row < rows - 1 else 1.3), e(t0 + dt * .45, w, 1.03), e(t0 + dt * .55, 0, 1.13)]
            add('scale' if (row + j) % 3 else 'pearl', A, [(0, 4, 1), (1, 4, 2), (2, 4, 3), (3, 4, 0)], False, q, flip=False)
            if not lite: add('scale', A, [(0, 1, 2, 3)], False, q, flip=False)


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
    egg((-.2, 2.4, .4), 20.5, 1); egg((-6, -2.0, .2), 11, 2, tilt=-10); egg((5.6, -2.2, .2), 12, 3, tilt=9)


def nest2():
    """a small nest: one egg asleep, one already open (15 wide)"""
    pedestal(9, 5.6, 4, 780); rock('snow', (0, 0, -.6), (6, 5.4, 1.4), 6, 12); petals((0, 0, 0), 8, 5.0, 6.4, 9, gap=True); egg((1.6, 1, .2), 9, 5, tilt=5)
    n = 9; q = at(-3.2, -1.4, .2, ry=-14)
    V = [(math.cos(2 * pi * j / n) * a * k, math.sin(2 * pi * j / n) * a * k, z + (1.1 * (j % 2) if i == 3 else 0)) for k in (1, .9) for i, (a, z) in enumerate(((.9, 0), (2.2, 1), (2.6, 2.6), (2.5, 4))) for j in range(n)]
    o = 4 * n; F = [(i * n + j, i * n + (j + 1) % n, i * n + n + (j + 1) % n, i * n + n + j) for i in range(3) for j in range(n)]
    add('pearl', V[:o], F, True, q, flip=False); add('lilac', V[o:], F, True, q, flip=True); add('lilac', V, [(3 * n + j, 3 * n + (j + 1) % n, o + 3 * n + (j + 1) % n, o + 3 * n + j) for j in range(n)], False, q, flip=False)


def burrow():
    """a wyrm's hole torn through the rock of the wall: a ragged shelf of stone, then a tunnel that goes back in three steps and bends away to one side, its floor swept with snow, a faint blue light far in; a half choked crack at the floor beside it, snow swept out over the sill;
    40 wide, 30 high, stands 4 before the wall and needs 13 of hollow behind it"""

    W, S, D, B = 'cliffr', 'slate', 'slate2', 'slate3'

    def hole(cx, cz, r, n, rings, seed, sx=1.0, wob=.1):
        """rings: (radius factor, y, jitter of the radius, jitter of y, shift of the middle in x, z, colours of the band to the next ring)"""
        R = random.Random(seed); V, F, T = [], [], []; ph = R.uniform(0, 6)
        for i, (k, y, jr, jy, dx, dz, _) in enumerate(rings):
            for j in range(n):
                a = 2 * pi * (j + .5 * (i % 2)) / n + ph; q = r * k * (1 + wob * .3 * math.sin(2 * a - .8) + wob * math.sin(3 * a + 2.4) + wob * .5 * math.sin(5 * a) + R.uniform(-jr, jr)); V.append((cx + dx + math.cos(a) * q * sx, y + R.uniform(-jy, jy), max(cz + dz + math.sin(a) * q, -2.5 if y < 0 else -.6)))
        for i in range(len(rings) - 1):
            for j in range(n):
                a, b, c, d = i * n + j, i * n + (j + 1) % n, i * n + n + j, i * n + n + (j + 1) % n
                for f in ((a, b, c), (b, d, c)) if i % 2 == 0 else ((a, b, d), (a, d, c)):
                    F.append(f); q = rings[i][6]; k = q[R.randrange(len(q))]; low = sum(V[x][2] for x in f) / 3 < cz - r * .34 and rings[i][1] >= -1.6 and i > 3; T.append(('drift' if R.random() < .6 else W) if low else k)
        F.append(tuple(range((len(rings) - 1) * n, len(rings) * n))); T.append(B)
        add(T, V, F, False, None, flip=False)
    hole(-2.5, 10.6, 10, 17, [(1.86, 6, .1, .5, 0, 0, (W, W, S)), (1.66, -.6, .1, 1.0, 0, 0, (W, S, W)), (1.45, -2.8, .09, 1.1, 0, 0, (W, S)), (1.27, -4.8, .11, .8, 0, 0, (S, D, D)),
                             (1.2, -1.6, .07, .5, .2, 0, (S, D, D)), (1.0, -.9, .1, .5, .7, .2, (D, B)), (1.02, 3.0, .05, .4, 1.4, .3, (D, B)), (.78, 3.6, .1, .5, 2.4, .5, (B,)), (.8, 7.2, .05, .4, 3.4, .6, (B,)), (.55, 7.8, .1, .4, 4.7, .7, (B,)), (.36, 11.5, .12, .5, 6.0, 1.2, (B,))], 5, 1.06)
    hole(17.6, 1.6, 2.6, 9, [(2.2, 6, .12, .5, 0, 0, (S, W)), (1.7, -.4, .12, .8, 0, 0, (W, S)), (1.05, -2.6, .16, .5, 0, 0, (S, D)), (.8, .6, .1, .3, .5, 0, (D, B)), (.45, 2.6, .1, .2, 1.0, 0, (D, S))], 9, 1.5, .16)
    for a, L, w in ((.35, 5.4, 2.0), (.95, 4.2, 1.7), (1.5, 6, 2.3), (2.1, 4.6, 1.8), (2.75, 6.4, 2.2), (3.4, 4, 1.6)):  # slabs broken outwards round the hole: they lean over it like the splinters of a shot board
        c, z = math.cos(a), math.sin(a); p = Vector((-2.5 + c * 14, -1.6, 9.6 + z * 13)); q = Vector((-2.5 + c * 9.6, -4.6 - L * .5, 9.6 + z * 9.2)); s = Vector((-z, 0, c)) * w
        hull(S if L > 5 else W, [p + s * 1.4, p - s * 1.2, p + s * 1.3 + Vector((0, 3, 0)), p - s + Vector((0, 3, 0)), q + s * .35, q - s * .2, q * .55 + p * .45 + Vector((0, -1.5, 0))])
    for x, z, L in ((-8.4, 17.0, 4.4), (-6.2, 18.2, 2.2)):  # icicles at one side of the lip (never a row of teeth)
        lathe('drift', [(.8, 1), (.5, -.4), (.03, -L)], 5, at(x, -4.8, z))
    for x, y, z, sx, sy, sz, i in ((-2.6, -5.6, -.9, 10.6, 5.6, 1.9, 7), (17.6, -4, -.9, 4.6, 3.8, 1.7, 8), (-13, -2.6, -.6, 5, 3.4, 2.2, 9)):  # snow swept out over the sill
        rock('drift', (x, y, z), (sx, sy, sz), i, 13)
    for x, y, s in ((-12.6, -6, 1.7), (-9, -9.2, 1.0), (6.4, -8.2, 1.3), (10.6, -5.4, 2.2), (15.4, -4.4, 1.9), (20.4, -4.6, 1.5)):  # broken rock
        rock(S if s > 1.2 else W, (x, y, s * .3), (s * 1.2, s, s * .8), int(s * 50), 8)


def shells():
    """what is left of an older clutch: great eggs burst open, one still standing in its nest of ice, one thrown on its side with its hollow to the hall, a cap and shards round them; 34 wide, 17 high"""
    def husk(M, r, h, seed, n=10, top=.62, turn=0):
        """a shell broken off at `top` of its height: scales outside, pale inside, a ragged rim"""
        R = random.Random(seed); f = lambda t: r * math.sin(pi * min(.98, max(.03, t))) ** .8 * (1.12 - .32 * t); ts = [.03, .2, .4, top]; m = len(ts); V = []
        J = [(R.uniform(.14, .26) if j % 2 else -R.uniform(.04, .14)) for j in range(n)]
        for k in (1, .86):
            for i, t in enumerate(ts):
                for j in range(n):
                    tt = t + (J[j] if i == m - 1 else 0); a = 2 * pi * (j + .5 * (i % 2)) / n; b = (1.04 if (i + j) % 2 else .98) if k == 1 else k; V.append((math.cos(a) * f(tt) * b, math.sin(a) * f(tt) * b, h * tt + (0 if k == 1 else .02 * h)))
        o = m * n; F, T = [], []
        for i in range(m - 1):
            for j in range(n):
                a, b, c, d = i * n + j, i * n + (j + 1) % n, i * n + n + j, i * n + n + (j + 1) % n
                tri = ((a, b, c), (b, d, c)) if i % 2 == 0 else ((a, b, d), (a, d, c))
                for q, t in enumerate(tri):
                    F += [t, tuple(o + x for x in reversed(t))]; T += ['pearl' if (i + j + q) % 3 == 0 else 'husk', 'shell']
        for j in range(n):
            a, b = (m - 1) * n + j, (m - 1) * n + (j + 1) % n; F.append((a, b, o + b, o + a)); T.append('light')
        add(T, V, F, False, M, flip=False)
    husk(at(-5.4, 3, 0, rz=24, rx=27, ry=-5), 6.6, 19, 1, top=.56); husk(at(9.4, 2.4, 4.4, rz=24, rx=68), 5.4, 15, 2, top=.56); husk(at(-14.6, -4.4, 3.4, rx=150, rz=30), 3.8, 11, 3, 8, .42)
    R = random.Random(6)
    for i in range(9):  # shards, bent, stuck in the snow
        a = -pi * (i + .5) / 9; x, y = math.cos(a) * R.uniform(11, 17), -2.6 + math.sin(a) * R.uniform(3, 6); s = R.uniform(1.3, 2.6); M = at(x, y, -.2, rz=R.uniform(-60, 60), rx=R.uniform(-40, 10))
        for t, e, fl in (('pearl' if i % 2 else 'husk', 0, True), ('shell', .22, False)):
            add(t, [(-s, e, 0), (s * .8, e, 0), (0, e - s * .3, s * .9), (-s * .5, e, s * 1.7), (s * .9, e, s * 1.3)], [(0, 1, 2), (0, 2, 3), (1, 4, 2), (2, 4, 3)], False, M, flip=not fl)
    for lay, (c, r0, k0, k) in enumerate((((-5.4, 1.6), 6.6, 0, 11), ((9.4, 1.6), 6.4, .3, 9))):  # the nests of ice round them: low in front, high behind
        for i in range(k):
            a = 2 * pi * (i + k0) / k; x, y = math.cos(a), math.sin(a); h = (3.2 if y < -.4 else 8.6 if y > .3 else 5.6) * R.uniform(.8, 1.2); crystal((c[0] + x * r0 * .85, c[1] + y * r0 * .8, -2), (c[0] + x * (r0 + h * .5), c[1] + y * (r0 + h * .45), h), 1.7, 5, 300 + lay * 20 + i, ('navy', 'violet', 'lilac') if i % 3 else ('deep', 'light'), 'light')
    rock('snow', (-2, 0, -.9), (15.5, 7.6, 1.8), 6, 14)


def shedskin():
    """the shed skin of a wyrm, 60 long, dry and pale: thick and hollow it comes out of the hole (0, 0), winds along the wall (-X) in two low humps and thins to a tail with a fin;
    belted all along: every belt starts in a dark fold and flares to its hem. Origin = the floor of the hall"""
    K = [(2, 11, 0), (-.6, 3, 0), (-5, -4.4, 0), (-12, -8.6, 0), (-19, -8.2, 0), (-25, -12, 0), (-31, -16.6, 0), (-37.4, -16.2, 0), (-43, -18.6, 0), (-48, -18.4, 0)]
    C = curve(K, 12); D = [0]
    for a, b in zip(C, C[1:]):
        D.append(D[-1] + (b - a).length)
    L = D[-1]; n = 10; V, F, T = [], [], []; t = 0; N = 0
    W = lambda u: 4.7 * max(0, 1 - u) ** .85 * (1 + .1 * math.sin(u * 11)) + .22

    def on(t):
        t = min(L - .01, max(0, t)); i = next(i for i in range(len(D) - 1) if D[i + 1] > t); u = t / L
        return C[i].lerp(C[i + 1], (t - D[i]) / (D[i + 1] - D[i])) + Vector((0, 0, W(u) * .86 + 3.6 * math.exp(-((u - .47) / .085) ** 2) + 2.4 * math.exp(-((u - .76) / .06) ** 2)))
    while t < L - 1:
        w = W(t / L); step = max(1.1, w * .66)
        for tt, k in ((t, .8), (t + step * .22, .93), (t + step * 1.1, 1.08)):
            p = on(tt); d = (on(tt + .4) - on(tt - .4)).normalized(); s = d.cross(Vector((0, 0, 1))).normalized(); up = s.cross(d)
            for j in range(n):
                a = 2 * pi * (j + .5) / n; dent = 1 - .16 * math.exp(-((a - pi / 2 + .5 * math.sin(N * .9)) / .5) ** 2); V.append(p + (s * math.cos(a) + up * math.sin(a) * .9 * dent) * W(tt / L) * k)
        for i in range(3 if t + step < L - 1 else 2):  # the fold, the belt, and the step in to the next fold
            for j in range(n):
                a, b = (N * 3 + i) * n + j, (N * 3 + i) * n + (j + 1) % n; F.append((a, b, b + n, a + n)); T.append('shed2' if i != 1 else 'shedl' if 1 <= j <= 3 else 'shed')
        t += step; N += 1
    add(T, V, F, False, None, flip=False)
    a = V[:n]; add('shed2', [v + Vector((0, 0, .1)) for v in a], [tuple(range(n))], False, None, flip=False)
    p = on(L - 1.4); d = (on(L) - on(L - 2)).normalized(); s = Vector((d.y, -d.x, 0))  # the fin of the tail, one half up in the air
    for k, z in ((-1, .1), (1, 1.8)):
        hull('shedl' if k > 0 else 'shed', [p - Vector((0, 0, .2)), p + Vector((0, 0, .4)), p + d * 2 + s * k * 2 + Vector((0, 0, z)), p + d * 6 + s * k * 2.6 + Vector((0, 0, z * 1.6)), p + d * 3.4])


# --------------------------------------------------------------------------------------------------------- the organ
def pipe(m, x, y, z0, z1, r, seed=0, foot=False):
    """an icicle as an organ pipe: thick above, thin below, never quite straight, with rings of old thaw; foot: grown down into the floor"""
    R = random.Random(seed * 7 + 1); L = z1 - z0; bx, by = R.uniform(-.7, .7), R.uniform(-.5, .5); ks = ((0, 1.7), (.12, .95), (.33, .72), (.4, .92), (1, 1.35)) if foot else ((0, .03), (.12, .4), (.33, .6), (.38, .84), (1, 1.4))
    tube(m, [(x + bx * math.sin(k * 3) + R.uniform(-.12, .12), y + by * math.sin(k * 3), z0 + L * k) for k, _ in ks], [r * q for _, q in ks], 7 if r > 1.8 else 6 if r > 1.1 else 5, False, twist=seed)


def curtain(w, h, y, seed, tones, nu, nv, dx=0):
    """the lit ice behind the pipes: a broken wall of facets, bright in one spot, night at its rim"""
    R = random.Random(seed); V, F, T = [], [], []
    for i in range(nv + 1):
        for k in range(nu + 1):
            q = 0 < k < nu and 0 < i < nv; u = (k + (R.uniform(-.34, .34) if q else 0)) / nu; v = (i + (R.uniform(-.34, .34) if q else 0)) / nv; V.append(((u - .5) * w, y + R.uniform(-1.3, 1.3) + 4 * abs(u - .5) ** 2, -3 + v * (h + 3) * (1 - .3 * abs(u * 2 - 1) ** 2)))
    for i in range(nv):
        for k in range(nu):
            a, b, c, d = i * (nu + 1) + k, i * (nu + 1) + k + 1, (i + 1) * (nu + 1) + k + 1, (i + 1) * (nu + 1) + k
            for f in ([(a, b, c), (a, c, d)] if (i + k) % 2 else [(a, b, d), (b, c, d)]):
                m = sum((Vector(V[x]) for x in f), Vector()) / 3; l = ((m.x - dx) / (w * .42)) ** 2 + ((m.z - h * .3) / (h * .5)) ** 2 + R.uniform(-.2, .2); F.append(f); T.append(tones[0] if l < .13 else tones[1] if l < .75 else 'deep')
    add(T, V, F, False, None, flip=False)


def organ():
    """the Ice Organ: a frozen fall that turned into pipes, 54 wide, 44 high: three swells of icicles of every thickness, some grown down to the floor, light in the ice behind; what melted has run out in folds and frozen again"""
    R = random.Random(29); curtain(50, 40, 4.6, 5, ('glow', 'dim'), 11, 8, -5)
    H = lambda x: 9 + 5.5 * math.sin(x * .19 + 2.2) + 3 * math.sin(x * .47)  # how low the points hang
    x, i = -26.5, 0
    while x < 26.5:
        big = i % 4 == 1; r = (R.uniform(2.1, 2.7) if big else (.85, 1.25, 1.6)[i % 3] * R.uniform(.9, 1.15)); y = -2.2 + R.uniform(-1.2, 1.6) - (1.8 if big else 0) + abs(x) * .05; ft = i in (3, 9, 14, 19, 24)
        pipe(('light', 'mid', 'deep')[(i * 2 + big) % 3], x + r * .6, y, -3 if ft else max(4, H(x) + R.uniform(-2.4, 2.4) - 3 * big), 45 - abs(x) * .16 + R.uniform(-2, 2), r, i, ft); x += r * 1.35 + .25; i += 1
    for j in range(13):  # thin ones before and between
        x = -23 + 46 * j / 12 + R.uniform(-1, 1); pipe(('light', 'mid')[j % 2], x, -3.6 - R.uniform(0, 2.2), H(x) + R.uniform(5, 14), 44, R.uniform(.55, .8), 40 + j)
    for j in range(17):  # the frozen run-off: folds that start under the pipes and spread, no two alike
        a = R.uniform(-1.15, 1.15); x0 = -4 + a * 11; L = R.uniform(6, 13) * (1.1 - .35 * abs(a)); h = R.uniform(2.2, 5.4) * (1 - .3 * abs(a)); p = [(x0, 2, h), (x0 + math.sin(a) * L * .35, 2 - L * .4, h * .72), (x0 + math.sin(a) * L * .7, 2 - L * .75, h * .3), (x0 + math.sin(a) * L, 2 - L * 1.05, -.9)]
        tube(('light', 'mid', 'deep', 'mid')[j % 4], p, [2.3, 2.6, 2.3, 1.2], 7, True, flat=.7)
    for x, y, h, r in ((-15.6, -4, 7, 1.7), (-12, -8, 3.4, 1.2), (9.6, -8.4, 4.6, 1.4), (15.4, -3.4, 9.4, 2.0), (21, -4, 5, 1.5), (-22.6, -3.4, 5.6, 1.6)):  # stumps rising to meet them
        lathe('light', [(r * 1.9, -2.4), (r * 1.2, .5), (r * .7, h * .5), (r * .5, h * .55), (.05, h)], 7, at(x, y, 0), False, .1, int(x) + 40)


def pipes():
    """a swell of the organ on a side wall, 24 wide, 36 high"""
    R = random.Random(6); curtain(21, 28, 3.6, 8, ('mid', 'deep'), 5, 5)  # dark ice, no light of its own: flat bright patches between so few pipes
    for i, x in enumerate((-10.6, -8.2, -5.4, -2.6, -.6, 2.6, 5.2, 7.4, 10)):
        r = (1.1, 1.5, 1.0, 2.1, .9, 1.7, 1.1, 2.0, 1.0)[i]; pipe(('light', 'deep', 'mid')[i % 3], x, -1.6 + abs(x) * .16 - (r > 1.9), (6, 8.5, 12, -3, 9, 5, 11, -3, 9)[i], 37 - abs(x) * .45, r, i + 60, i in (3, 7))
    for i in range(6):
        x = -9 + i * 3.7; lathe('mid' if i % 2 else 'light', [(1.7, -3), (1, .4), (.6, 1.6), (.03, 2 + 3.4 * abs(math.sin(i * 1.7)))], 6, at(x, -1.6 - i % 2, 0))
    rock('light', (0, 0, -.8), (12, 4.6, 1.8), 5, 12)


# ------------------------------------------------------------------------------------------------------- the hoard
def coin(x, y, z, r, R, m='goldl', M=None):
    lathe(m, [(r, 0), (r, .28), (.02, .3)], 7, (M or Matrix()) @ at(x, y, z, rz=R.uniform(0, 360), rx=R.uniform(-28, 28)), False)


def heap(w, d, h, seed, coins, M=None):
    """a hill of coins that has slid: gullies run down it, dark in the depth, the worn ridges between them glint"""
    n = 22 if w > 12 else 14; nr = 9 if w > 12 else 6; V, B, F, T = [], [], [], []; R = random.Random(seed); o = Vector((seed * 3.7, 0, 0))
    for i in range(nr + 1):
        t = 1 - i / nr
        for j in range(n):
            a = 2 * pi * (j + .5 * (i % 2)) / n; k = 1 + .1 * math.sin(3 * a + seed); x, y = math.cos(a) * w * t * k, math.sin(a) * d * t * k; b = noise.noise(Vector((x * .22, y * .22, 0)) + o) * 1.2 + .75 * math.sin(a * 7 + seed + t * 2.6) * t + R.uniform(-.2, .2)
            z = h * (1 - t ** 1.25) + b * h * .085 * min(1, (1 - t) * 4); V.append((x, y, z if i else -1.5)); B.append(b)
    for i in range(nr):
        for j in range(n):
            a, b, c, e = i * n + j, i * n + (j + 1) % n, i * n + n + j, i * n + n + (j + 1) % n
            for f in ((a, b, c), (b, e, c)) if i % 2 == 0 else ((a, b, e), (a, e, c)):
                k = sum(B[q] for q in f) / 3; F.append(f); T.append('goldd' if k < -.16 or i == 0 and k < .3 else 'goldl' if k > .5 and R.random() < .6 else 'gold')
    add(T, V, F, False, M, flip=False)
    for i in range(coins):
        a, t = R.uniform(-pi, 0), R.uniform(.2, 1.12); z = max(.05, h * (1 - min(1, t) ** 1.25) + .5) if t < 1 else .1
        coin(math.cos(a) * w * t, math.sin(a) * d * t, z, R.uniform(.7, 1.1), R, 'silver' if i % 4 == 0 else 'goldl', M)


def flutes(prof, n, M, seq):
    """a turned vessel of beaten gold: light ribs, darker grooves; seq = the colours of every band, one after another round it"""
    V = [(math.cos(2 * pi * j / n) * r, math.sin(2 * pi * j / n) * r, z) for r, z in prof for j in range(n)]
    F = [(i * n + j, i * n + (j + 1) % n, i * n + n + (j + 1) % n, i * n + n + j) for i in range(len(prof) - 1) for j in range(n)]
    add([seq[i][j % len(seq[i])] for i in range(len(prof) - 1) for j in range(n)], V, F, False, M)


def goblet(M, m='goldl'):
    g = 'gold' if m == 'goldl' else m; flutes([(1, 0), (.22, .5), (.22, 1.5), (.8, 2), (1.15, 3.2), (.95, 3.2), (.02, 2.1)], 8, M, ((m,), (g,), (g,), (m, g), (m,), ('goldd',)))


def chest(M, seed=0):
    """a chest burst by ice, full"""
    box('wood', (0, 0, 1.6), (6.4, 4, 3.2), M)
    for x in (-2.9, 0, 2.9):
        box('iron', (x, 0, 1.62), (.6, 4.2, 3.4), M)
    ball('gold', (0, 0, 3), (2.9, 1.7, 1.1), 8, 3, M, False); q = M @ at(0, 1.9, 3.3, rx=-62)
    hull('wood', [(x, y, z) for x in (-3.2, 3.2) for y, z in ((0, 0), (0, .5), (-1, 1.5), (-2.8, 1.6), (-3.9, .8), (-3.9, .2))], q)
    for x in (-2.9, 0, 2.9):
        hull('iron', [(x + e, y, z) for e in (-.3, .3) for y, z in ((.05, 0), (.05, .6), (-1, 1.7), (-2.8, 1.8), (-4.05, .9), (-4.05, .1))], q)


def crownm(M, r=2, m='goldl'):
    n = 8
    lathe(m, [(r, 0), (r * 1.05, r * .5), (r * .9, r * .5), (r * .86, 0), (r, 0)], n * 2, M, False)
    lathe('gold', [(r * .88, r * .12), (r * .5, r * .42), (.02, r * .5)], 8, M, False)  # coins in it
    for j in range(n):
        a = 2 * pi * j / n; hull(m, [(math.cos(a + d) * r * k, math.sin(a + d) * r * k, z) for d, k, z in ((-.24, 1.04, r * .45), (.24, 1.04, r * .45), (-.24, .9, r * .45), (.24, .9, r * .45), (0, 1.16, r * (1.15 if j % 2 else .9)))], M)
        ball('gem', (math.cos(a) * r * 1.04, math.sin(a) * r * 1.04, r * .27), r * (.17 if j % 2 else .11), 5, 2, M, False)  # a pale stone under every point: never two dark ones, they look like eyes


def hoard():
    """the Ice Hoard: a dragon's bed of gold heaped against a split wall of ice, one great hill with two lower ones running out to its sides, single treasures half sunk in it; 54 wide, 32 high"""
    heap(18.5, 11, 16.5, 3, 16, at(0, 1.5, 0)); heap(11.5, 7.4, 6.4, 5, 8, at(17, -3.4, 0)); heap(11, 7, 5.4, 8, 8, at(-17.6, -4, 0)); heap(7, 4, 2.6, 12, 5, at(4, -10.4, 0))
    T = ('navy', 'deep', 'mid')
    for i, (a, b, r) in enumerate((((-9, 10, -4), (-16, 7, 31), 6.6), ((2, 12, -4), (5, 9, 36), 7.4), ((13, 10, -4), (20, 6, 27), 6), ((-19, 6, -4), (-29, 1, 20), 4.8), ((23, 5, -4), (32, -1, 17), 4.2), ((9, 6, 6), (12, 1, 21), 2.2), ((-8, 5, 8), (-11, 0, 20), 1.8), ((-25, -4, -3), (-30, -8, 9), 2.4))):
        crystal(a, b, r, 6, 31 + i, T + ('light',) if i % 2 else T)
    chest(at(-9.6, -5.2, 8.0, rz=26, ry=-10, rx=16, s=1.35)); chest(at(16.4, -8.2, 3.4, rz=-32, rx=-8, ry=9, s=1.2))
    q = at(2.4, -6.4, 9.4, rx=46, rz=8); lathe('silver', [(4.6, 0), (4.4, .6), (2.7, 1.2), (1.2, 1.3), (1.0, 2.3), (.02, 2.6)], 14, q); lathe('goldl', [(4.9, -.1), (4.95, .6), (4.2, .8)], 12, q)  # a round shield
    crownm(at(9.4, -4.4, 9.6, rx=30, ry=16, rz=22), 2.5)
    flutes([(1.3, 0), (2.6, 2.2), (3.0, 4.4), (1.5, 7), (1.9, 8.4), (1.5, 8.4), (.02, 6.6)], 12, at(-1.4, -9.6, 3.4, rx=34, ry=-58), (('goldd', 'gold'), ('gold', 'goldl', 'gold'), ('gold', 'goldd'), ('goldl', 'gold'), ('goldl',), ('goldd',))); lathe('silver', [(1.0, 0), (2.0, 1.8), (2.2, 3.4), (1.1, 5.4), (1.4, 6.4), (.02, 6)], 9, at(22.6, -7.6, 3.2, rx=20, ry=40))  # ewers
    for M, m in ((at(5.4, -11.4, 2.6, rx=22, s=1.6), 'goldl'), (at(-14.6, -10.4, 1.6, ry=74, rz=30, s=1.6), 'silver'), (at(-4.4, -3.4, 12.6, rx=30, ry=-16, s=1.5), 'silver'), (at(11, -11.6, .8, rx=66, rz=20, s=1.5), 'goldl')):
        goblet(M, m)
    R = random.Random(4)
    for i in range(9):  # bars, thrown about
        a = R.uniform(-2.9, -.3); t = R.uniform(.5, .95); box('goldl' if i % 3 else 'silver', (math.cos(a) * 18 * t, 1.5 + math.sin(a) * 11 * t, 16.5 * (1 - t ** 1.25) + .6), (3.2, 1.3, .9), None, (R.uniform(20, 50), R.uniform(-20, 20), R.uniform(0, 180)))
    rock('mid', (0, 0, -1), (27, 9, 1.7), 9, 14)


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
    flutes([(2.6, 0), (2.4, .5), (1.2, .5), (.02, 1.1)], 10, at(5, -4.6, 1.2, rx=50, rz=-20), (('goldl',), ('gold',), ('goldl', 'gold'))); crownm(at(2.6, -2, 3.6, rx=20, ry=12), 1.5)


# ----------------------------------------------------------------------------------------- the antechamber, the gate
def sleeper():
    """a window of clear ice in the wall, 46 wide, 30 high: a dragon asleep far inside, half behind the facets"""
    curtain(38, 27, 5.4, 6, ('glow', 'dim'), 7, 5, 2); lit(sh_curled, at(-1.6, 1.0, 5.4, s=(.84, .55, 1.0))); lit(sh_curled, at(-1.6, 3.4, 5.4, s=(.84, .3, 1.0)), .5)
    o = [(math.cos(a) * 20.4 * q, 13.4 + math.sin(a) * 13.6 * q) for a, q in [(2 * pi * i / 13, random.Random(50 + i).uniform(.84, 1.1)) for i in range(13)]]; n = len(o)
    for i in range(n):  # the broken rim of ice round it, blocks at the sides only
        x, z = o[i]; x1, z1 = o[(i + 1) % n]; a = math.atan2(z - 13.4, x); R = random.Random(i + 9); tube('deep' if i % 3 else 'navy', [(x, 2.6, z), ((x + x1) / 2 * 1.04, .4 - i % 2, (z + z1) / 2 + .4), (x1, 2.6, z1)], [3.2, 2.4 + i % 3 * .9, 3.2], 6, False)
        if z < 19:
            crystal((x * 1.04, 3.4, z - 3), (x * 1.06 + R.uniform(-2, 5) * (1 if x > 0 else -1), -3 - R.uniform(0, 3), z + R.uniform(5, 13)), R.uniform(2.2, 3.8), 5, 200 + i, ('navy', 'deep', 'mid') if i % 3 else ('navy', 'violet', 'lilac'), caps=True, tip=.3)
    for x, z, x1, z1, r in ((-13, -2, -9.6, 7, 1.3), (6, -2, 8.6, 5.4, 1.2), (-19, 0, -15, 17, 2.0)):  # crystals before it
        crystal((x, -1.4, z), (x1, -3.4, z1), r, 6, int(x) + 80, ('navy', 'deep', 'mid', 'light'))
    rock('light', (0, 0, -1), (22, 5, 2.4), 2, 14)


def slashes():
    """a slab of wall ice, 34 wide, 27 high, torn by one stroke of a claw: four deep furrows, lit in the depth"""
    R = random.Random(6); nx, nz = 8, 6
    V = [(-17 + 34 * i / nx + (R.uniform(-1, 1) if 0 < i < nx else 0), .4 - 1.6 * math.sin(pi * i / nx) + R.uniform(-.4, .4), -3 + 31 * j / nz - (abs(i - 4) ** 1.6 * .7 if j == nz else 0)) for j in range(nz + 1) for i in range(nx + 1)]
    F = [(j * 9 + i, j * 9 + i + 1, j * 9 + i + 10, j * 9 + i + 9) for j in range(nz) for i in range(nx)]; add(['navy' if i < nx * 2 else 'deep' for i in range(len(F))], V, F, False, None, flip=False)
    for i in range(4):
        x, z = -9.4 + i * 5.4, 24.4 - abs(i - 1.4) * 1.8; L = (15, 20, 18, 12)[i]; P = curve([(x, -1.5, z), (x + 3.4, -1.75, z - L * .4), (x + 4.6, -1.7, z - L)], 5); k = len(P) - 1
        w = [max(.05, 1.25 * math.sin(pi * (j / k) ** .7) ** .8) for j in range(k + 1)]; tube('light', P, [a * 1.45 for a in w], 5, False, flat=.6); tube('shadow', [p + Vector((0, -.55, 0)) for p in P], [a * .95 for a in w], 5, False, flat=.5); tube('glow', [p + Vector((.1, -.95, 0)) for p in P], [a * .34 for a in w], 4, False)
    for i in range(6):
        x = -14 + i * 5.6; rock('mid' if i % 2 else 'light', (x, -3.4 - i % 2 * 2, .3), (1.7, 1.3, 1.1), i, 8)
    rock('snow', (0, 0, -1), (17, 4.4, 2.2), 7, 13)


def claws():
    """the gate in the grip of two dragon's hands of pale ice: a forearm grows out of the frozen ground, from the wrist three long bones fan out to the knuckles and go on as jointed fingers, every one ends in a short dark cone;
    clear 30 wide, 28 high (68 wide, 40 high)"""
    for k in (-1, 1):
        m = Matrix.Diagonal((k, 1, 1, 1)); T = lambda P, s=3: [m @ Vector(p) for p in curve(P, s)]
        tube('mid', T([(44, -5, -3), (43.6, -6, 4), (42.4, -5.6, 10.4), (40.4, -4.4, 16)], 2), [8.6, 7.8, 6.8, 5.8, 5.2, 5.0, 5.2], 8, False)  # forearm and wrist
        KN = [(31.6, -8.6, 30.4), (29.8, -10.4, 22), (31.4, -9.4, 13.6)]
        hull('deep', [m @ Vector(p) for p in ((41.5, -1, 11), (41, -1, 19), (33.4, -4.6, 31.4), (30.6, -7, 26), (30, -7.6, 18), (32.4, -5.4, 12), (40, 3, 14), (35, 1, 29), (33, 1, 15))])  # the palm, dark between the bones
        for (a, b, c), r in zip((((27.4, -13.4, 35.4), (21.6, -12.4, 33.4), (16.6, -9.4, 26)), ((25, -14.8, 25), (19.8, -13, 22.2), (15.6, -9.6, 14.6)), ((26.8, -13.8, 14.6), (22, -12.4, 11.4), (18.4, -9.6, 3.6))), (3.3, 3.5, 3.2)):
            kn = KN.pop(0); W = (40.4, -4.6, 14.6 + (kn[2] - 22) * .22); mid = tuple((p + q) / 2 + o for p, q, o in zip(W, kn, (0, -1.8, .8)))
            Q = [m @ Vector(p) for p in (W, mid, kn)]; e = (Q[2] - Q[1]).normalized(); A, Bk = m @ Vector(a), m @ Vector(b); f = (A - Q[2]).normalized(); g = (Bk - A).normalized(); tip = m @ Vector(c)
            P = [Q[0], Q[1], Q[2] - e * 2, Q[2], Q[2] + f * 2, (Q[2] + A) / 2, A - f * 1.6, A, A + g * 1.6, (A + Bk) / 2 + g * .6, Bk]
            tube('mid', P, [r * v for v in (.9, .92, 1.12, 1.3, 1.1, .88, 1.02, 1.16, 1.0, .82, .86)], 8, False)  # a long bone, the knuckle, two joints: straight parts with thick ends
            h = (tip - Bk).normalized(); q = Bk - h * .5
            tube('edge', [q - h * .7, q + h * .7], [r * 1.02, r * .94], 8, False); tube('deep', [q, q.lerp(tip, .5) + Vector((0, -.35, .25)), tip], [r * .84, r * .52, .1], 6, False)  # a cuff and the talon: a straight cone, no sickle
            for i, z in ((3, 1.25), (7, 1.05)):  # one bright cap on each joint
                p, d = P[i], (P[i + 1] - P[i - 1]).normalized(); u = Vector((0, -.55, .83)); u = (u - d * d.dot(u)).normalized(); w = d.cross(u); a1 = r * z
                hull('edge', [p + u * a1 * .8 + w * a1 * .5 * s1 + d * s2 * 1.5 for s1 in (-1, 1) for s2 in (-1, 1)] + [p + u * a1 * 1.28 + d * s2 * .6 for s2 in (-1, 1)])
        for i in range(4):
            crystal(m @ Vector((33 + i * 3.4, 0 + i % 2 * 3, -3)), m @ Vector((35 + i * 4, -6, 5 + (i * 5) % 7)), 1.7, 5, 40 + i, ('navy', 'violet', 'lilac') if i % 2 else ('navy', 'deep', 'mid'))
        rock('mid', (k * 41, -6, -.8), (11.5, 8.5, 4), 6 + k, 14)  # the ice it grows from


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


# --------------------------------------------------------------- the walls of old ice and what is frozen in them (R09)
def rings(I, O, K, seed, tone, floor=-3, step=0):
    """a wall broken round an opening: I / O = the inner and the outer line (x, z), closed or open, K = (how far out, y, jitter in the plane, jitter of y) from the outer rim in"""
    R = random.Random(seed); n = len(I); V, F, T = [], [], []
    for k, y, j, jy in K:
        for (a, b), (c, d) in zip(I, O):
            V.append(Vector((a + (c - a) * k + R.uniform(-j, j), y + R.uniform(-jy, jy), max(floor, b + (d - b) * k + (R.uniform(-j, j) if b > 0 else 0)))))
    m = n if not step else n - 1
    for i in range(len(K) - 1):
        for j in range(m):
            a, b, c, d = i * n + j, i * n + (j + 1) % n, i * n + n + j, i * n + n + (j + 1) % n
            for f in ((a, c, b), (b, c, d)) if (i + j) % 2 else ((a, d, b), (a, c, d)):
                q = sum((V[x] for x in f), Vector()) / 3; w = (V[f[1]] - V[f[0]]).cross(V[f[2]] - V[f[0]]); w = w.normalized() if w.length else w; F.append(f); T.append(tone(q, w, i, R))
    add(T, V, F, False, None, flip=False)


def icewall():
    """a swell of the glacier in the wall, 60 wide, 38 high: tilted beds of old ice run round a hollow (32 x 24, 9 deep) that has broken open in it; its rim goes 9 back into the rock on every side, so it has no edge.
    What was frozen in stands in the hollow as a model of its own, with the ice that makes this hollow unlike the other: icehoard, icearms"""
    n = 22; I, O = [], []
    for i in range(n):
        a = -2 * pi * i / n; c, z = math.cos(a), math.sin(a); I.append((-1 + c * 15.4 * (1 + .07 * math.sin(3 * a + 1) + .05 * math.sin(7 * a)), max(-2, 14 + z * 11.6 * (1 + .08 * math.sin(2 * a + 2) + .05 * math.sin(5 * a)))))
        O.append((c * 30 * (1 + .06 * math.sin(4 * a) + .05 * math.sin(9 * a + 1)), max(-3, 15 + z * 24 * (1 + .09 * math.sin(3 * a + .6) + .05 * math.sin(8 * a)))))
    bed = lambda q: (q.z - q.x * .16 + 1.5 * math.sin(q.x * .16)) / 4.6

    def tone(q, w, i, R):
        if w.z > .62 and i < 4 and q.z > 5:
            return 'edge'
        k = int(math.floor(bed(q))) % 5; return 'navy' if i >= 4 else ('deep', 'navy', 'deep', 'mid', 'navy')[k]
    rings(I, O, [(1, 9, .4, .4), (.84, 2.4, 1.1, .8), (.6, -3.2, 1.2, 1.1), (.34, -4.6, 1.1, .9), (.05, -5, .5, .8), (-.05, -.6, .4, .4), (-.02, 5, .3, .2)], 41, tone)
    V = [(x * 1.12, 5.4, z) for x, z in I]; c = len(V); V.append((-1, 5.8, 13)); add('navy', V, [((i + 1) % c, i, c) for i in range(c)], False, None, flip=False)
    for i, (x, y, z, dx, dz, r) in enumerate(((-21, -4, -2, -5, 17, 2.5), (-25, -2, -2, -8, 9, 1.8), (23.6, -3, -2, 7, 20, 2.7))):  # split off slabs, at the two sides
        crystal((x, y, z), (x + dx, y - 2, z + dz), r, 5, 410 + i, ('navy', 'deep', 'mid'))
    for x, y, a, b, h, k in ((-6, -5, 11, 4, 1.7, 1), (9.6, -4.4, 8, 4.4, 2.3, 2)):
        rock('edge', (x, y, -.8), (a, b, h), 420 + k, 11)


def front(m, V, F, M=None):
    """an open shape, every face turned to the hall (-Y)"""
    V = [M @ Vector(v) if M else Vector(v) for v in V]; add(m, V, [f if (V[f[1]] - V[f[0]]).cross(V[f[2]] - V[f[0]]).y < 0 else f[::-1] for f in F], False, None, flip=False)


def slab(m, pts, M, d=2.2, side='deep', k=.84):
    """a broken plate of ice: its front (local y 0) a flat outline (x, z), its back `d` deeper and larger, so the broken sides show"""
    n = len(pts); c = Vector((sum(p[0] for p in pts) / n, sum(p[1] for p in pts) / n)); V = [(c.x + (x - c.x) * k, 0, c.y + (z - c.y) * k) for x, z in pts] + [(x, d, z) for x, z in pts]
    add([m] + [side if i % 3 else 'edge' for i in range(n)], V, [tuple(range(n))] + [((i + 1) % n, i, n + i, n + (i + 1) % n) for i in range(n)], False, M, flip=False)


def split(pts, M, w=.3, m='edge'):
    """a crack: a thin pale line on the front of a slab, thick in its middle"""
    n = len(pts); V, F = [], []
    for i, (x, z) in enumerate(pts):
        a, b = pts[max(0, i - 1)], pts[min(n - 1, i + 1)]; t = Vector((b[0] - a[0], b[1] - a[1])).normalized(); q = w * (1 - abs(2 * i / (n - 1) - 1)) + .05; V += [(x - t.y * q, -.07, z + t.x * q), (x + t.y * q, -.07, z - t.x * q)]
    front(m, V, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(n - 1)], M)


def icetomb():
    """a wall of old ice that has come down in slabs, 64 wide, 38 high; in the ragged gap between them an old dragon sleeps, curled up like a cat: the head laid on its own tail, jaws shut, eyes shut, the wing folded over its back.
    A brighter plate, cracked through, still stands before its haunch, broken ice covers its feet"""
    I = [(-17.6, -3), (-18.4, 5), (-14.8, 8.4), (-16.4, 14.6), (-9.6, 16.4), (-8.4, 24.6), (-2.6, 21.6), (2.4, 24.8), (4.4, 18.8), (11.4, 19), (12.8, 11.4), (17.6, 9), (16, 3), (18, -3)]
    O = [(-33, -3), (-32, 7), (-33.4, 16), (-27, 25), (-22, 35), (-12, 38.6), (-4, 34), (3, 36.4), (11, 29.4), (19, 29), (23, 21), (31, 18), (31.4, 8), (33, -3)]

    def tone(q, w, i, R):
        return 'edge' if w.z > .66 and i < 3 and q.z > 6 else 'navy' if i >= 3 else R.choice(('navy', 'deep', 'deep', 'mid') if q.x < 0 else ('navy', 'navy', 'deep'))
    rings(I, O, [(1, 7, 0, .4), (.66, .6, 1.3, .7), (.3, -2.4, 1.3, .9), (.02, -2.8, .4, .6), (-.06, 3.6, .3, .2)], 52, tone, step=1)
    R = random.Random(23); V, F, T = [], [], []; nu, nv = 7, 5  # the depth behind it: uneven, darker to the sides
    for i in range(nv + 1):
        for k in range(nu + 1):
            q = 0 < k < nu and 0 < i < nv; V.append((-1 + 40 * (k / nu - .5) + (R.uniform(-2, 2) if q else 0), 3.5 + (R.uniform(-1.1, .5) if q else 0), -2 + 29 * i / nv + (R.uniform(-2, 2) if q else 0)))
    for i in range(nv):
        for k in range(nu):
            a, b, c, d = i * (nu + 1) + k, i * (nu + 1) + k + 1, (i + 1) * (nu + 1) + k + 1, (i + 1) * (nu + 1) + k
            for f in ([(a, b, c), (a, c, d)] if (i + k) % 2 else [(a, b, d), (b, c, d)]):
                m = sum((Vector(V[x]) for x in f), Vector()) / 3; F.append(f); T.append('drk1' if ((m.x + 4) / 13) ** 2 + ((m.z - 14) / 9) ** 2 + R.uniform(-.5, .5) < 1 else 'navy')
    add(T, V, F, False, None, flip=False)
    keep = dict(G); G.clear(); M = at(.6, 0, -.4, s=(1.1, 1, 1.26))
    sweep([(1.6, -3.0, 1.0), (6.4, -3.0, 1.7), (11.4, -1.2, 2.4), (13.2, .8, 4.2), (9.4, 1.0, 6.2), (2.6, 1.2, 7.8), (-4.4, 1.0, 7.4), (-9.4, .4, 7.8), (-13.2, -.6, 6.6), (-13.2, -1.8, 4.2), (-9.8, -2.4, 3.2)], [.15, .9, 1.7, 2.9, 4.6, 5.0, 4.2, 2.8, 2.1, 1.8, 1.7], 9, M, 2)  # tail, haunch, back, shoulder, neck
    H = at(-11.2, -3.2, 3.9, rz=-7, ry=6, s=1.42)  # the head, to the right, on the tail
    hull('sh1', [(-1.6, y * 1.5, z) for y in (-1, 1) for z in (-.6, 1.7)] + [(1.6, y * 1.75, z) for y in (-1, 1) for z in (-.9, 1.3)] + [(1.4, y * .8, 2.3) for y in (-1, 1)] + [(-1.8, 0, 2.5)] + [(5.2, y * 1.0, z) for y in (-1, 1) for z in (-.2, .9)] + [(9.6, y * .95, z) for y in (-1, 1) for z in (-.2, .7)] + [(10.4, 0, .1), (8.8, 0, 1.3)], H)  # skull and snout
    hull('sh1', [(-.6, y * 1.4, -1.0) for y in (-1, 1)] + [(1.6, y * 1.45, -1.7) for y in (-1, 1)] + [(9, y * .75, z) for y in (-1, 1) for z in (-.32, -1.0)] + [(2, y * 1.4, -.5) for y in (-1, 1)], H)  # the lower jaw, shut
    for P, q in ((((-.6, -.8, 2.0), (-4.2, -1.3, 3.8), (-6.4, -1.2, 7.4)), .8), (((-.4, .8, 2.1), (-3, 1.0, 4.8), (-4, 1, 8.4)), .7), (((-.9, -1.3, .2), (-3.2, -2.0, .4), (-5, -2.0, 1.6)), .55)):
        horn('sh4', P, q, 5, 2, H, .08)
    hull('sh4', [(1.2, -1.75, 1.35), (4.4, -1.15, 1.15), (3.0, -1.7, 1.75), (1.4, -1.0, 2.3)], H)  # the brow
    for x, z, h in ((-10.6, 10.6, 1.7), (-7.6, 11.2, 2.1), (-4, 12.2, 2.4), (-.4, 12.9, 2.6)):  # the crest
        hull('sh4', [(x - 1.0, .7, z - 1.2), (x + 1.2, .7, z - 1.2), (x, .2, z - 1.2), (x, 1.2, z - 1.2), (x + 1.5, .8, z + h)], M)
    A = [(-4.6, 6.6), (-4.2, 11.6), (-1.0, 14.2), (5.6, 13.0), (7.6, 10.2), (14.6, 7.8), (10.6, 6.2), (13.6, 3.0), (6.4, 4.0), (1.2, 3.4)]  # the wing, half folded over its flank: the skin sinks between three fingers
    W = (-1.0, 14.2)
    for i, (y0, y1, tn) in enumerate(((-3.2, -2.0, 'sh2'), (-2.0, -3.4, 'sh1'), (-3.4, -2.0, 'sh2'), (-2.0, -3.4, 'sh1'), (-3.4, -2.2, 'sh1'), (-2.2, -2.8, 'sh2'))):  # from finger to notch and back
        a, b = A[3 + i], A[(4 + i) % 10]; front(tn, [(W[0], -4.4, W[1]), (a[0], y0, a[1]), (b[0], y1, b[1])], [(0, 1, 2)], M)
    front('sh2', [(W[0], -4.4, W[1]), (1.2, -2.8, 3.4), (-4.6, -2.6, 6.6)], [(0, 1, 2)], M)
    horn('sh4', [(-4.6, -2.4, 6.0), (-4.9, -4.0, 10.6), (-1.0, -4.4, 14.4)], .95, 5, 2, M, .7)
    for x, y, z, r in ((5.6, -3.3, 13.0, .7), (14.6, -3.5, 7.8, .8), (13.6, -3.5, 3.0, .7), (1.2, -2.9, 3.4, .6)):
        horn('sh4', [(-1.0, -4.5, 14.4), ((x - 1) / 2 + .5, -4.6, (z + 14.4) / 2 + .7), (x, y, z)], r, 4, 2, M, .3)
    got = dict(G); G.clear(); G.update(keep); L = Vector((-.5, -.45, .74)).normalized()
    for k0, (V, F) in got.items():  # three tones round its bulk
        T = []
        for f, _ in F:
            nm = sum(((V[f[i]] - V[f[0]]).cross(V[f[i + 1]] - V[f[0]]) for i in range(1, len(f) - 1)), Vector()); k = nm.normalized().dot(L) if nm.length else 0; T.append('drk3' if k > (.1 if k0 == 'sh4' else .78) else 'drk2' if k > (.3 if k0 != 'sh2' else -.2) else 'drk1')
        add(T, V, [f for f, _ in F], False, None, flip=False)
    front('drk1', [H @ Vector(p) for p in ((1.5, -1.95, .8), (2.6, -1.95, .34), (3.9, -1.7, .6), (2.6, -1.95, .74))], [(0, 1, 2, 3)])  # the shut eye
    Q = at(8.8, -5.2, -2, rz=7, rx=-3, ry=-5); slab('mid', [(-5.4, 0), (6.2, 0), (7.2, 6.2), (6.0, 11.6), (5.2, 17), (.8, 12.4), (-1.6, 13), (-4, 7)], Q, 1.6)  # the plate that still stands
    split([(-3.4, 7), (-.8, 6), (.6, 7.6), (3, 5.4), (4.4, 6.2), (6.2, 4.2)], Q); split([(.6, 7.6), (1.8, 10), (1.4, 10.8)], Q, .24); split([(3, 5.4), (2.4, 2.6), (3.6, .6)], Q, .24); split([(-.8, 6), (-1.8, 3), (-1.2, .8)], Q, .2)
    Q = at(-20.6, -4.0, -2, rz=-10, rx=-8, ry=5); slab('deep', [(-9, 0), (4.4, 0), (5.8, 7), (2.6, 12.8), (3.4, 19), (-2, 25.6), (-6.4, 20), (-9.6, 11)], Q, 3)  # a taller one that has slid down at the other side
    split([(-7.4, 8), (-4.6, 10), (-3.4, 8.8), (.4, 12.4), (1.4, 12)], Q, .34, 'mid'); split([(-3.4, 8.8), (-2.4, 5), (-3.6, 2)], Q, .3, 'mid')
    slab('navy', [(-6, 0), (7, 0), (6.4, 8), (2, 15), (-4.4, 11)], at(25.6, -3.2, -2, rz=16, rx=-9, ry=11), 3)
    for x, y, a, h, z, r in ((-13.8, -4.2, 3.2, 3.0, 12, 3), (-6.8, -4.7, 4.2, 2.2, -8, 4), (-.6, -4.6, 3.4, 3.1, 14, 5), (4.6, -5.0, 3.6, 2.4, -14, 6)):  # broken ice before its feet
        rock('mid' if r % 2 else 'deep', (x, y, .1), (a, 1.7, h), 460 + r, 9)
    rock('edge', (-9, -4.6, -.8), (10, 3, 1.7), 471, 11); rock('edge', (25, -4.8, -.8), (8, 2.8, 1.6), 472, 11)


def digger():
    """the wyrm at home: it has gone head first into its burrow and digs; what still lies outside is its tail, thick over the sill, bent up at the end with a spread fin; round it the ice it has thrown out. 34 wide, 23 high; goes with burrow"""
    P = [(6, 13, 12.4), (1.0, 7, 11.4), (-3.4, 0, 9), (-3, -6, 5.2), (3.4, -9.4, 3.2), (10.4, -9.2, 4.2), (14.6, -8.6, 8.8), (13.4, -9.2, 14.2), (9.6, -10, 17.6)]
    Q = curve(P, 3); W = [w.x for w in curve([(w, 0, 0) for w in (1.6, 2.9, 3.9, 4.1, 3.4, 2.6, 1.9, 1.2, .5)], 3)]; n = 8; V, F, T = [], [], []; up = Vector((0, 0, 1))
    for i, p in enumerate(Q):
        t = (Q[min(i + 1, len(Q) - 1)] - Q[max(i - 1, 0)]).normalized(); u = (up - t * up.dot(t)).normalized(); up = u; w = t.cross(u); k = W[i] * (1.05 if i % 2 else .95)
        V += [p + (u * math.cos(2 * pi * j / n) + w * math.sin(2 * pi * j / n)) * k for j in range(n)]
        if i % 2 and 3 < i < len(Q) - 2:  # the thorns down its back
            hull('pearl', [p + u * k * .8 + t * 1.0, p + u * k * .8 - t * 1.0, p + u * k * .8 + w * .5, p + u * k * .8 - w * .5, p + u * (k + 1.1 + .28 * W[i]) + t * 1.4])
    for i in range(len(Q) - 1):
        for j in range(n):
            a, b, c, d = i * n + j, i * n + (j + 1) % n, i * n + n + (j + 1) % n, i * n + n + j; F += [(a, b, c), (a, c, d)] if i % 2 else [(a, b, d), (b, c, d)]; T += ['pearl' if j in (2, 3, 4) else 'husk'] * 2  # the belly paler
    add(T, V, F)
    e, t = Q[-1], (Q[-1] - Q[-3]).normalized(); w = Vector((t.z, 0, -t.x))
    for k in (-1, 1):  # the fin: two blades, a notch between them
        hull('pearl', [e - t * 1.2, e - t * .4 + w * k * 1.4, e + t * 2.4 + w * k * 4.2, e + t * 6.2 + w * k * 3.4, e + t * 3.2 + w * k * .7, e + t + Vector((0, -.5, 0)), e + t + Vector((0, .5, 0))])
    R = random.Random(31)
    for i, (x, y, r) in enumerate(((-12.6, -7.6, 3.4), (-8.2, -9.8, 2.4), (-15.8, -9.4, 1.9), (-10.8, -11.8, 1.5), (-5.6, -11.4, 1.3), (1.6, -11.8, 1.6), (-3.4, -8.4, 2.2), (12.4, -12.6, 1.6), (8.8, -12.6, 1.1), (-17, -5.6, 2.6))):  # blocks of ice thrown out behind it
        rock('drift', (x, y, r * .35), (r * 1.15, r * .9, r * R.uniform(.8, 1.1)), 500 + i, 9)


def icehoard():
    """for the hollow of icewall: a part of the hoard the ice has taken: a hill of gold filling the hollow, a chest and a crown on it, a shield, cups; old ice has grown through it and holds it at both sides"""
    R = random.Random(9); heap(14.5, 5.6, 11.5, 5, 9, at(-1, .8, -.6))
    chest(at(-6.6, -1.4, 6.6, rz=20, rx=10, ry=-9, s=1.45)); crownm(at(2.2, -1.0, 9.9, rx=14, ry=-13, rz=20), 3.0)
    flutes([(4.1, -.4), (4.0, .5), (3.0, 1.1), (1.2, 1.2), (.02, 2.2)], 12, at(6.4, -3.4, 6.2, rx=62, rz=-12, ry=8), (('goldl',), ('gold', 'goldl'), ('gold',), ('goldl',)))  # a round shield
    goblet(at(-.8, -5.0, 3.4, rx=20, ry=30, s=1.7)); goblet(at(-11.4, -2.6, 3.4, rx=24, ry=-40, s=1.6))
    for i, (x, y, z, a, b, r) in enumerate(((-14.6, 2, -1, -12.4, 17, 2.6), (-10.4, 3.4, 4, -7.6, 21.6, 2.4), (-1.6, 3.6, 8, -2.4, 24, 2.2), (6.4, 3.4, 5, 8.6, 21, 2.7), (12.6, 1.6, -1, 11.4, 15.4, 2.5), (11, -2.6, -1, 13.6, 7.4, 1.5), (17, -6.4, -2, 21, 12, 2.3), (13.4, -8, -2, 14.4, 5, 1.5), (-16.4, -7, -2, -19, 9, 1.8))):  # the ice through it
        crystal((x, y, z), (a, y - 1, b), r, 5, 450 + i, ('deep', 'mid'), 'mid')


def icearms():
    """for the hollow of icewall: the arms of those who came before, by the gate: old ice has filled the lower half of the hollow and holds them, all grown into it: two shields, two spears, an axe, none of them upright and no two across each other"""
    for x, y, z, a, b, c, q, m in ((-7.4, .6, 1.6, 9.6, 4.6, 7.2, 1, 'deep'), (5.6, .2, 1.0, 10, 4.8, 5.6, 2, 'deep'), (12.4, .8, 3, 5, 3.8, 8.4, 3, 'navy'), (-14, .6, 3, 4.4, 3.6, 9, 4, 'navy'), (-1, -4.6, -.4, 14, 2.6, 2.2, 5, 'mid')):  # the ice at the bottom, in humps
        rock(m, (x, y, z), (a, b, c), 480 + q, 14)
    for A, B in (((-10.6, 1.4, 4), (-13.2, 2.6, 21.4)), ((10, 1.0, 4), (7.4, 2.6, 18.4))):  # spears
        A, B = Vector(A), Vector(B); d = (B - A).normalized(); s = d.cross(Vector((0, 1, 0))); tube('wood', [A, B], .36, 5)
        hull('silver', [B - d * .4 + s * .5, B - d * .4 - s * .5, B + d * 1.1 + s * 1.15, B + d * 1.1 - s * 1.15, B + d * 4.4, B + d * 1.1 + Vector((0, -.5, 0)), B + d * 1.1 + Vector((0, .4, 0))])
    q = at(-5.6, -2.5, 9.6, rz=-8, ry=-15, rx=-8, s=1.35)  # a kite shield, its point deep in the ice: cloth over boards, an iron rim and boss
    K = [(-3.9, 4.6), (0, 5.4), (3.9, 4.6), (3.5, 0), (0, -6.6), (-3.5, 0)]; hull('silver', [(x * 1.12, y, z * 1.1) for x, z in K for y in (.1, .8)], q); hull('cloth', [(x, -.25, z) for x, z in K] + [(0, -1.1, .6), (0, -1.0, 3)], q); lathe('silver', [(1.2, 0), (.9, .6), (.02, 1.0)], 7, q @ at(0, -.8, 1.2, rx=90), False)
    q = at(5.2, -3.9, 6.0, rx=76, rz=14, ry=8, s=1.25); lathe('silver', [(4.1, -.2), (4.15, .5), (3.6, .6)], 11, q, False); lathe('wood', [(3.6, .5), (2.4, .95), (1.2, 1.0)], 11, q, False); lathe('silver', [(1.25, .9), (.9, 1.7), (.02, 2)], 7, q, False)  # a round one, sunk to its boss
    for x, y, a, h, k in ((-6, -4.6, 5.2, 8.2, 6), (4.4, -6.0, 7.2, 6.4, 7), (-12, -4, 3, 4, 8)):  # the ice in front of them, up to their middles
        rock('mid' if k == 7 else 'deep', (x, y, .4), (a, 1.9, h), 480 + k, 13)
    A, B = Vector((2.6, 1.4, 7)), Vector((-1.2, 2.2, 21)); d = (B - A).normalized(); s = Vector((-d.z, 0, d.x)); tube('wood', [A, B], .42, 5)  # the axe
    hull('silver', [B - d * 2.8 + s * .4 + Vector((0, e, 0)) for e in (-.45, .45)] + [B - d * .6 + s * .4 + Vector((0, e, 0)) for e in (-.45, .45)] + [B - d * 4.4 + s * 3.4, B - d * 2.8 + s * 4.3, B - d * .8 + s * 4.4, B + d * .8 + s * 3.7])


def exitfall():
    """the way out of the glacier: a fall of ice that came down through the slit over it and froze round the opening (free 27 wide, 22 high): folds of every thickness, broken blocks at the left foot, snow blown in; its rim goes into both walls and the ceiling, 76 wide, 46 high"""
    I = [(-13.6, -3), (-14.2, 7), (-13.6, 14.6), (-10.8, 20.4), (-5.6, 23.4), (.6, 24.4), (6.4, 23), (11, 19.2), (13.8, 13), (14, 6), (13.6, -3)]
    O = [(-38, -3), (-38, 11), (-38, 26), (-34, 46), (-18, 46), (0, 46), (17, 46), (34, 46), (38, 27), (38, 12), (38, -3)]
    R = random.Random(77)
    rings(I, O, [(1, 9, 0, 0), (.62, 3, 1.4, 1.4), (.3, -1.2, 1.3, 1), (.07, -3.4, .5, .8), (0, 8, 0, 0)], 78, lambda q, w, i, R: 'edge' if w.z > .6 and q.z > 6 else 'cliffr' if i < 1 or R.random() < .25 else 'deep' if R.random() < .5 or i == 3 else 'mid', step=1)
    for x, z0, z1, r, m in ((-21, -3, 42, 3.0, 'mid'), (-17.4, -3, 34, 1.9, 'deep'), (-25.6, -3, 44, 2.4, 'deep'), (17.4, -3, 38, 2.2, 'deep'), (20.6, -3, 43, 3.3, 'mid'), (25.4, -3, 40, 2.2, 'mid'), (-11.8, 21.6, 43, 2.3, 'mid'), (-7.2, 24.4, 44, 1.6, 'deep'), (9.4, 22.6, 43, 2.6, 'mid'), (13.8, 18, 41, 1.7, 'deep'), (4.4, 25.6, 44, 1.5, 'mid')):  # the folds, thick at the foot where they reach the floor
        b = R.uniform(-.7, .7); L = z1 - z0; ks = ((0, 1.9), (.12, 1.15), (.4, .8), (.7, 1.0), (1, 1.5)) if z0 < 0 else ((0, .05), (.14, .5), (.4, .95), (1, 1.4))
        tube(m, [(x + b * math.sin(k * 5), -2.6 - (1.6 if z0 < 0 else .8) * (1 - k) + 5 * k * k, z0 + L * k) for k, _ in ks], [r * q for _, q in ks], 6, False, caps=False)
    for i, (x, y, h, r) in enumerate(((-18.6, -7, 11, 2.3), (-23, -7.6, 15, 2.7), (-15.8, -8.6, 5.6, 1.6), (24, -7, 8, 2.1))):  # blocks that broke off it
        crystal((x, y, -2), (x + (-2.6 if x < 0 else 2), y - 1, h), r, 5, 440 + i, ('deep', 'mid'))
    rock('edge', (-22, -7, -.8), (9, 5, 2.2), 441, 11); rock('edge', (21, -6, -.8), (8, 5, 2), 442, 11)


MODELS = {
    'colossus': lambda: colossus(1, sh_dragon, (6, 5)), 'colossus_02': lambda: colossus(2, sh_wyrm, (9, -8), friends=((1, 35, 5), (-1, 24, 4.4), (1, 13, 2.8))),
    'colossus_03': lambda: colossus(3, sh_young, (4, -11), H=43, warm=True, through=False, friends=((1, 27, 4.8), (-1, 33, 5.2), (1, 14, 3))), 'colossus_04': lambda: colossus(4, None, (11, 7), H=40, through=False, friends=((-1, 30, 5.4), (1, 16, 3.6))),
    'heart': heart, 'beam': beam, 'grove': grove, 'cluster': cluster, 'cluster_02': cluster2, 'druse': druse,
    'icicles': icicles, 'ledge': ledge, 'mouth': mouth, 'mouth_02': mouth2, 'strata': strata, 'cradle': cradle, 'gnawed': gnawed, 'prow': prow, 'scales': scales, 'slit': slit, 'stumps': stumps, 'cliff': lambda: cliff(1), 'cliff_02': lambda: cliff(4),
    'ribs': ribs, 'ribs_02': lambda: ribs(1), 'spine': spine, 'skull': skull, 'wing': wing, 'nest': nest, 'nest_02': nest2, 'burrow': burrow, 'shells': shells, 'shedskin': shedskin,
    'organ': organ, 'pipes': pipes, 'hoard': hoard, 'warden': warden, 'spill': spill, 'treasure': treasure, 'sleeper': sleeper, 'slashes': slashes, 'claws': claws,
    'vault': vault, 'floes': floes, 'crack': crack, 'prints': prints, 'lantern': lantern,
    'icewall': icewall, 'icetomb': icetomb, 'digger': digger, 'icehoard': icehoard, 'icearms': icearms, 'exitfall': exitfall,
}


def lin(h):
    v = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return [c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4 for c in v]


# what no eye can reach between the parts of a model is left out (R09; not where the skin is glass). AIR: seen from below too
NO_CULL = {'colossus', 'colossus_02', 'colossus_03', 'colossus_04', 'slit', 'crack', 'floes', 'prints', 'scales', 'spill', 'icewall', 'icetomb', 'exitfall', 'shedskin', 'warden', 'wing', 'heart'}; AIR = {'beam', 'druse', 'icicles', 'ledge', 'vault', 'spine', 'ribs', 'ribs_02', 'skull', 'lantern'}


def turn_out():
    """the closed bodies that came inside out the right way round, as cave_models.py does it: once a body is open it cannot tell"""
    for m, (v, f) in G.items():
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
    low = -1e9 if NOW[0] in AIR else -1.5  # what lies deeper is in the ground; under a hanging model there is none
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
    pre = 'cave_heart_' + (name if name[-1].isdigit() else name + '_01')
    bpy.ops.wm.read_factory_settings(use_empty=True); G.clear(); NOW[0] = name; MODELS[name](); total = 0
    if name not in NO_CULL:
        turn_out(); cull()
    lo, hi = Vector((1e9,) * 3), Vector((-1e9,) * 3)
    for m, (V, F) in G.items():
        d = OWN.get(name, {}).get(m, C[m]); me = bpy.data.meshes.new(pre); me.from_pydata(V, [], [f for f, _ in F]); me.polygons.foreach_set('use_smooth', [s for _, s in F]); me.update()
        mt = bpy.data.materials.new(m); mt.use_nodes = True; p = mt.node_tree.nodes['Principled BSDF']; col = (*lin(d[0]), 1)
        p.inputs['Base Color'].default_value = col; p.inputs['Roughness'].default_value = {'Metal': .35, 'Ice': .25, 'Glass': .1}.get(d[1], .9); p.inputs['Metallic'].default_value = .6 if d[1] == 'Metal' else 0
        if len(d) > 2 and d[2]:
            p.inputs['Emission Color'].default_value = col; p.inputs['Emission Strength'].default_value = d[2] / max(lin(d[0])) * (1 if m in FULL else .8)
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
