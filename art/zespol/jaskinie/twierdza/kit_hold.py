"""Shapes shared by the models of the Frozen Hold: every primitive is closed and turned outwards before its faces are split by colour, the
colour 'ICE' picks a shade of ice for every facet (up and left = lighter, low and under = navy), so ice reads as ice without drawn edges."""
import math, random
import bmesh
from mathutils import Vector, Matrix
pi = math.pi
C = {  # colour: hex, Roblox material, glow (Neon; .5 in the preview = the plain colour)
    'slate': ('#515B6B', 'Slate'), 'trim': ('#7D8899', 'Slate'), 'dark': ('#2C333F', 'Slate'), 'void': ('#0F1626', 'Slate'),
    'silver': ('#A9B8CC', 'Metal'), 'steel': ('#5F6E86', 'Metal'), 'iron': ('#485468', 'Metal'), 'cloth': ('#263C78', 'Fabric'), 'cloth2': ('#1B2A56', 'Fabric'), 'cloth3': ('#121C3B', 'Fabric'),
    'wood': ('#5C4A3E', 'Wood'), 'timber': ('#7B6350', 'Wood'), 'hide': ('#7D6552', 'Fabric'), 'fur': ('#A8937C', 'Fabric'), 'paper': ('#B9A67E', 'Fabric'),
    'deep': ('#12294A', 'Ice'), 'ice1': ('#1E4E74', 'Ice'), 'ice2': ('#2F7E9E', 'Ice'), 'ice3': ('#63B4C9', 'Ice'), 'snow': ('#A3B6CC', 'Snow'),
    'deep0': ('#0A1A33', 'Ice'), 'rime': ('#C6DCEA', 'Snow'), 'umber': ('#6E6761', 'Slate'),  # the wave: its hollow, its white crest; a warmer stone
    'vio': ('#46489C', 'Ice'), 'lil': ('#7F7CCB', 'Ice'), 'pane': ('#7CC6DC', 'Glass', None, .1),
    'sh1': ('#0E1E3A', 'Ice'), 'sh2': ('#1B3A5C', 'Ice'), 'sh3': ('#356A8C', 'Ice'),
    'glow': ('#3FA6DC', 'Neon', .5), 'glowd': ('#2263A6', 'Neon', .5), 'core': ('#8A7BFF', 'Neon', .5), 'blue': ('#4C7DFF', 'Neon', .5), 'blue2': ('#8FB4FF', 'Neon', .5),
    'flame': ('#B02E08', 'Neon', .5), 'flame1': ('#EE5A0C', 'Neon', .5), 'flame2': ('#FF9226', 'Neon', .5),  # the bonfire: its tips, its body, its heart
    'wood_d': ('#4A443D', 'Wood'), 'wood_g': ('#7A7367', 'Wood'), 'hide_d': ('#5C5046', 'Fabric'), 'hide_l': ('#8B8174', 'Fabric'),  # greyed: under the fire's light these read as wood and hide, not as orange
    'fire': ('#E0520E', 'Neon', .5), 'fire2': ('#FFBE5A', 'Neon', .5), 'lamp': ('#FFB35C', 'Neon', .5),
}
G = {}
MERGE = [{}]
SH = [None]      # an extra move of everything drawn
TONE = [None]    # a function (normal, height 0..1, colour) -> colour for every facet
BIAS = [0.0]     # lighter (+) or darker (-) ice
SNOW = [0.0]     # chance of snow on a facet that looks up
R = random.Random(5)


def ice(n, t):
    if n.z > .72 and R.random() < SNOW[0]:
        return 'snow'
    s = .5 * n.z - .24 * n.x + .34 * (t - .5) + R.uniform(-.17, .17) + BIAS[0]
    return 'ice3' if s > .56 else 'ice2' if s > .2 else 'ice1' if s > -.2 else 'deep'


def shade(n, t, m):
    """a shape deep in the ice: navy in front, a lighter edge where the surface turns away"""
    return 'sh1' if t < .16 else 'sh3' if n.z > .55 or abs(n.x) > .86 else 'sh2' if n.z > .1 or abs(n.x) > .5 else 'sh1'


def add(m, vs, fs, M=None, open_=None):
    """open_: a direction the open surface looks to; None = a closed body (turned outwards here)"""
    if SH[0]:
        M = SH[0] @ M if M else SH[0]
    P = [M @ Vector(v) if M else Vector(v) for v in vs]
    b = bmesh.new(); bv = [b.verts.new(p) for p in P]
    for f in fs:
        try: b.faces.new([bv[i] for i in f])
        except ValueError: pass
    b.verts.index_update(); b.normal_update()
    if open_ is None:
        bmesh.ops.recalc_face_normals(b, faces=b.faces); b.normal_update()
    lo, hi = min(p.z for p in P), max(p.z for p in P); D = Vector(open_) if open_ else None
    if D is not None and M: D = M.to_3x3() @ D
    parts = {}
    for f in b.faces:
        n = f.normal.copy(); ids = [v.index for v in f.verts]
        if D is not None and n.dot(D) < 0: n = -n; ids.reverse()
        t = (f.calc_center_median().z - lo) / max(.01, hi - lo); k = m(n, t, f.calc_center_median()) if callable(m) else m
        if TONE[0]: k = TONE[0](n, t, k)
        elif k == 'ICE': k = ice(n, t)
        parts.setdefault(MERGE[0].get(k, k), []).append(ids)
    b.free()
    for k, F0 in parts.items():
        V, F = G.setdefault(k, ([], [])); at_ = {}
        for f in F0:
            for i in f:
                if i not in at_: at_[i] = len(V); V.append(P[i])
            F.append(tuple(at_[i] for i in f))


def at(x=0, y=0, z=0, rz=0, rx=0, ry=0, s=1):
    M = Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(rz), 4, 'Z') @ Matrix.Rotation(math.radians(rx), 4, 'X') @ Matrix.Rotation(math.radians(ry), 4, 'Y')
    return M @ (Matrix.Diagonal((*s, 1)) if isinstance(s, tuple) else Matrix.Scale(s, 4))


def hull(m, pts, M=None):
    b = bmesh.new()
    for p in pts: b.verts.new(p)
    r = bmesh.ops.convex_hull(b, input=b.verts); bmesh.ops.delete(b, geom=list(set(r['geom_interior'] + r['geom_unused'])), context='VERTS'); b.verts.index_update()
    add(m, [v.co.copy() for v in b.verts], [[v.index for v in f.verts] for f in b.faces], M); b.free()


def box(m, c, s, M=None, rot=(0, 0, 0)):
    q = at(*c, rz=rot[2], rx=rot[0], ry=rot[1]); q = M @ q if M else q; x, y, z = (v / 2 for v in s)
    add(m, [(-x, -y, -z), (x, -y, -z), (x, y, -z), (-x, y, -z), (-x, -y, z), (x, -y, z), (x, y, z), (-x, y, z)], [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], q)


def tube(m, path, rad, n=6, M=None, turn=0):
    P = [Vector(p) for p in path]; k = len(P); rad = rad if isinstance(rad, (list, tuple)) else [rad] * k; vs, fs, up = [], [], None
    for i, p in enumerate(P):
        t = (P[min(i + 1, k - 1)] - P[max(i - 1, 0)]).normalized(); up = up or t.orthogonal().normalized()
        u = up - t * up.dot(t); u = u.normalized() if u.length > 1e-4 else t.orthogonal().normalized(); up = u; w = t.cross(u)
        for j in range(n):
            a = 2 * pi * j / n + turn; vs.append(p + (u * math.cos(a) + w * math.sin(a)) * rad[i])
    for i in range(k - 1):
        for j in range(n):
            a, b = i * n + j, i * n + (j + 1) % n; fs.append((a, b, b + n, a + n))
    add(m, vs, fs + [tuple(reversed(range(n))), tuple(range((k - 1) * n, k * n))], M)


def loft(m, rings, n=8, M=None, fold=0):
    """closed rings (z, cx, cy, rx, ry)"""
    V = []
    for z, cx, cy, rx, ry in rings:
        for j in range(n):
            a = 2 * pi * (j + .5) / n; k = 1 + (fold if j % 2 else -fold); V.append((cx + math.cos(a) * rx * k, cy + math.sin(a) * ry * k, z))
    F = [(i * n + j, i * n + (j + 1) % n, i * n + n + (j + 1) % n, i * n + n + j) for i in range(len(rings) - 1) for j in range(n)]
    add(m, V, F + [tuple(reversed(range(n))), tuple(range((len(rings) - 1) * n, len(rings) * n))], M)


def ringbody(m, prof, n=12, M=None, a0=0, a1=360):
    """a profile [(r, z)] (closed loop) turned round Z from a0 to a1 degrees"""
    k = len(prof); full = a1 - a0 >= 360; V = []; q = n if full else n + 1
    for j in range(q):
        a = math.radians(a0 + (a1 - a0) * j / n); V += [(math.cos(a) * r, math.sin(a) * r, z) for r, z in prof]
    F = [(j * k + i, (j + 1) % q * k + i, (j + 1) % q * k + (i + 1) % k, j * k + (i + 1) % k) for j in range(n) for i in range(k)]
    if not full: F += [tuple(range(k)), tuple(reversed(range(n * k, n * k + k)))]
    add(m, V, F, M)


def plate(m, pts, y0, y1, M=None):
    n = len(pts); V = [(x, y0, z) for x, z in pts] + [(x, y1, z) for x, z in pts]
    add(m, V, [tuple(range(n)), tuple(reversed(range(n, 2 * n)))] + [((i + 1) % n, i, n + i, n + (i + 1) % n) for i in range(n)], M)


def rock(m, c, s, seed, n=11, M=None):
    r = random.Random(seed); pts = []
    for i in range(n):
        z = 1 - 2 * (i + .5) / n; a = i * 2.4 + r.uniform(-.5, .5); q = math.sqrt(1 - z * z); k = r.uniform(.78, 1.14); pts.append((c[0] + q * math.cos(a) * s[0] * k, c[1] + q * math.sin(a) * s[1] * k, c[2] + z * s[2] * k))
    hull(m, pts, M)


def block(m, c, s, seed=0, M=None, rot=(0, 0, 0), j=.05):
    """a hewn stone: a box whose corners are a little moved"""
    r = random.Random(seed); q = at(*c, rz=rot[2], rx=rot[0], ry=rot[1]); hull(m, [tuple(d * a * (.5 - r.uniform(0, j)) for d, a in zip((i, k, l), s)) for i in (-1, 1) for k in (-1, 1) for l in (-1, 1)], M @ q if M else q)


def grid(P, nu, nv, tone, jit=0, seed=0, M=None, look=(0, -1, 0)):
    """an open faceted surface P(u, v), triangles; tone(normal, height, middle) or a colour"""
    r = random.Random(seed); V = []
    for j in range(nv + 1):
        for i in range(nu + 1):
            p = Vector(P(i / nu, j / nv)); V.append(p + Vector((r.uniform(-1, 1), r.uniform(-1, 1), r.uniform(-1, 1))) * jit)
    F = []
    for j in range(nv):
        for i in range(nu):
            a, b, c, d = j * (nu + 1) + i, j * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i
            F += [(a, b, c), (a, c, d)] if r.random() < .5 else [(a, b, d), (b, c, d)]
    if look == 'uv':  # a curling surface: the faces keep the order of the grid (u right, v up looks to the front)
        addraw(tone, V, F, M)
    else: add(tone, V, F, M, open_=look)


def addraw(m, vs, fs, M=None):
    if SH[0]: M = SH[0] @ M if M else SH[0]
    P = [M @ v if M else v for v in vs]; lo, hi = min(p.z for p in P), max(p.z for p in P); parts = {}
    for f in fs:
        a, b, c = (P[i] for i in f[:3]); n = (b - a).cross(c - a); n = n.normalized() if n.length > 1e-6 else Vector((0, -1, 0)); mid = sum((P[i] for i in f), Vector()) / len(f); t = (mid.z - lo) / max(.01, hi - lo)
        k = m(n, t, mid) if callable(m) else m; k = ice(n, t) if k == 'ICE' else k; parts.setdefault(MERGE[0].get(k, k), []).append(f)
    for k, F0 in parts.items():
        V, F = G.setdefault(k, ([], [])); at_ = {}
        for f in F0:
            for i in f:
                if i not in at_: at_[i] = len(V); V.append(P[i])
            F.append(tuple(at_[i] for i in f))


# ------------------------------------------------------------------------------------------------------------- ice
def icicle(p, L, r, seed=0, M=None, n=5, m='ICE'):
    q = random.Random(seed); x, y, z = p; dx, dy = q.uniform(-.05, .05) * L, q.uniform(-.05, .05) * L; k = q.uniform(.3, .5)
    tube(m, [(x, y, z + r * 1.2), (x, y, z), (x + dx * .4, y + dy * .4, z - L * k), (x + dx, y + dy, z - L)], [r * 1.15, r, r * q.uniform(.5, .68), .04], n, M, q.uniform(0, 1))


def fringe(x0, x1, y, z, L, seed, M=None, depth=3, n=None, back=3):
    """dripping ice under an edge: one thick uneven root (its back reaches `back` studs into what it hangs from), icicles of every length out of it"""
    q = random.Random(seed); w = x1 - x0; k = max(2, round(w / 7))
    for i in range(k):
        a = x0 + w * (i + .5) / k + q.uniform(-1, 1); h = q.uniform(1.6, 3.2); u = w / k * q.uniform(.62, .8)
        hull('ICE', [(a - u, y + back, z + h), (a + u, y + back, z + h), (a - u * .9, y - depth * .5, z + h * .7), (a + u * .9, y - depth * .4, z + h * .8), (a - u * .55, y - depth * .55, z - h * .5), (a + u * .5, y - depth * .5, z - h * .35), (a - u * .8, y + back, z - h * .3), (a + u * .7, y + back, z - h * .5), (a + q.uniform(-1, 1), y - depth * .7, z + h * .15)], M)
    if n == -1: return  # only the root
    x = x0 + 1
    while x < x1 - .6:
        l = L * (q.random() ** 1.7 * .85 + .15); r = .35 + l * .085; icicle((x, y + q.uniform(-.5, .45) * depth, z + .4), l, r, q.random(), M); x += r * q.uniform(1.7, 4.2)


def crystal(p, d, L, r, seed=0, M=None, tones=('ice1', 'ice2', 'deep', 'ice1', 'ice3', 'ice2'), n=6):
    q = random.Random(seed); T = Matrix.Translation(p) @ Vector(d).to_track_quat('Z', 'Y').to_matrix().to_4x4(); T = M @ T if M else T; off = q.randrange(n); V = []
    for k, z in ((.82, 0), (1, L * q.uniform(.6, .72))):
        V += [(math.cos(2 * pi * j / n) * r * k * (1 + .12 * (j % 3)), math.sin(2 * pi * j / n) * r * k, z + (q.uniform(-.12, .1) * L if z else 0)) for j in range(n)]
    V.append((q.uniform(-.3, .3) * r, q.uniform(-.3, .3) * r, L))
    for j in range(n):
        t = tones[(j + off) % len(tones)]; add(t, [V[j], V[(j + 1) % n], V[n + (j + 1) % n], V[n + j]], [(0, 1, 2, 3)], T, open_=(math.cos(2 * pi * (j + .5) / n), math.sin(2 * pi * (j + .5) / n), 0))
        t = tones[(j + off + 1 + j % 2) % len(tones)]; add(t, [V[n + j], V[n + (j + 1) % n], V[2 * n]], [(0, 1, 2)], T, open_=(math.cos(2 * pi * (j + .5) / n), math.sin(2 * pi * (j + .5) / n), .5))


def mound(x, y, rx, ry, h, seed, M=None, n=9, snow=.5, z=-3):
    """ice or snow heaped on the ground, its foot 3 studs under the floor"""
    q = random.Random(seed); s0 = SNOW[0]; SNOW[0] = snow; pts = []
    for k, zz in ((1, z), (.98, .3), (.72, h * .55), (.34, h * .92)):
        pts += [(x + math.cos(2 * pi * i / n + zz) * rx * k * q.uniform(.85, 1.1), y + math.sin(2 * pi * i / n + zz) * ry * k * q.uniform(.85, 1.1), zz * (q.uniform(.85, 1.15) if zz > 0 else 1)) for i in range(n)]
    hull('ICE', pts + [(x, y, h)], M); SNOW[0] = s0


# ------------------------------------------------------------------------------------------------------ the order
def petal2(c, s, a, w=.34):
    """a lance petal in x, z from c, long s, leaning a degrees"""
    k = math.radians(a); d, e = (math.sin(k), math.cos(k)), (math.cos(k), -math.sin(k))
    return [(c[0] + (d[0] * u + e[0] * v) * s, c[1] + (d[1] * u + e[1] * v) * s) for u, v in ((0, 0), (.45, w * .62), (.66, w * .5), (1, 0), (.66, -w * .5), (.45, -w * .62))]


def sign(m, c, s, y0, y1, M=None):
    """the sign of the Ice Guard: the frost flower, three petals out of one cup"""
    for a, k in ((0, 1.3), (-52, 1.0), (52, 1.0)): plate(m, petal2((c[0], c[1] - s * .45), s * k, a), y0, y1, M)
    plate(m, [(c[0] - .42 * s, c[1] - .62 * s), (c[0], c[1] - .95 * s), (c[0] + .42 * s, c[1] - .62 * s), (c[0], c[1] - .5 * s)], y0, y1, M)


HEATER = [(-1, 1.12), (-1, .1), (-.78, -.55), (-.42, -1.0), (0, -1.35), (.42, -1.0), (.78, -.55), (1, .1), (1, 1.12), (0, 1.24)]


def heater(M, s, face='cloth', rim='silver', th=.12):
    """a bowed heater shield, front -Y, half width s"""
    n = len(HEATER); f = lambda k, y: [(x * s * k, y + (.26 * s * x * x), z * s * k) for x, z in HEATER]
    V = f(1, 0) + f(1, th * s * 1.3) + f(.86, -.03 * s) + [(0, -.1 * s, 0)]
    add(rim, V[:2 * n] + V[2 * n:3 * n], [((i + 1) % n, i, n + i, n + (i + 1) % n) for i in range(n)] + [(i, (i + 1) % n, 2 * n + (i + 1) % n, 2 * n + i) for i in range(n)] + [tuple(range(n, 2 * n)), tuple(reversed(range(2 * n, 3 * n)))], M)
    add(face, V[2 * n:], [(i, (i + 1) % n, n) for i in range(n)], M, open_=(0, -1, 0))


def knight(M, p, body='trim', plate_='trim', cloth='slate', dark='dark', cloak=True, visor=True, bigvisor=False):
    """a knight 10 high (scale by M). p: lean (rx, ry, rz of the torso), hip z, legs [(knee, foot)], arms [(elbow, hand)] left (-x), right; head (rx, rz)"""
    hz = p.get('hip', 4.9); T = M @ at(*p.get('at', (0, 0)), hz, *[p.get('lean', (0, 0, 0))[i] for i in (2, 0, 1)])
    for k, leg in zip((-1, 1), p['legs']):
        kn, ft = Vector(leg[0]), Vector(leg[1]); h = Vector((k * .55 + p.get('at', (0, 0))[0], p.get('at', (0, 0))[1], hz)); d = Vector((ft.x - kn.x, ft.y - kn.y, 0)); a = math.degrees(math.atan2(p.get('toe', (k * -14, k * -14))[0 if k < 0 else 1] / 57.3, 1))
        tube(body, [h, h.lerp(kn, .55), kn], [.62, .6, .42], 6, M); tube(plate_, [kn + Vector((0, .02, .1)), kn.lerp(ft, .4), ft + Vector((0, 0, .5))], [.44, .5, .34], 6, M)
        rock(plate_, kn + Vector((0, -.18, 0)), (.5, .5, .5), 3, 8, M)
        hull(plate_, [(-.38, .5, 0), (.38, .5, 0), (-.42, -.5, 0), (.42, -.5, 0), (0, -1.25, 0), (-.34, .35, .62), (.34, .35, .62), (-.3, -.3, .55), (.3, -.3, .55), (0, -1.0, .18)], M @ Matrix.Translation(ft) @ at(rz=a, rx=p.get('footrx', (0, 0))[0 if k < 0 else 1]))
    loft(cloth, [(-1.5, 0, .05, 1.3, 1.02), (-.2, 0, 0, 1.0, .74), (.6, 0, 0, .92, .68)], 10, T, .07)
    loft(body, [(.3, 0, 0, .94, .7), (.75, 0, -.02, .9, .68), (1.9, 0, -.12, 1.28, .95), (2.8, 0, -.03, 1.3, .82), (3.3, 0, .02, .62, .52), (3.6, 0, 0, .45, .42)], 8, T)
    ringbody(plate_, [(.82, .3), (1.12, .3), (1.12, .72), (.82, .72)], 8, T @ at(s=(.98, .76, 1)))
    for k, arm, sh in zip((-1, 1), p['arms'], (0, 1)):
        S = T @ Vector((k * 1.42, 0, 2.7)); S = M.inverted() @ S; e, h = Vector(arm[0]), Vector(arm[1])
        tube(body, [S, S.lerp(e, .5), e], [.46, .44, .36], 6, M); tube(plate_, [e, e.lerp(h, .35), h], [.4, .42, .26], 6, M); rock(plate_, h, (.32, .32, .34), 5, 8, M)
        d = (e - S).normalized(); rock(plate_, S + Vector((k * .1, 0, .12)) + d * .1, (.78, .74, .62), 9 + sh, 10, M)
    H = T @ at(0, -.12, 3.5, rx=p.get('head', (0, 0))[0], rz=p.get('head', (0, 0))[1], s=1.22 if bigvisor else 1)
    if visor:
        loft(plate_, [(0, 0, .04, .5, .52), (.5, 0, 0, .62, .68), (1.15, 0, .02, .6, .68), (1.62, 0, .1, .36, .42), (1.95, 0, .16, .06, .06)], 8, H)
        hull(plate_, [(-.5, -.36, 1.0), (.5, -.36, 1.0), (0, -.98, .62), (0, -.78, 1.02), (-.44, -.4, .2), (.44, -.4, .2), (0, -.62, .1)], H); box(dark, (0, -.66, .98), (.86, .5, .1), H)
    if cloak:
        q = p.get('sweep', 0); f = lambda u, v: (M.inverted() @ T) @ Vector(((u - .5) * (2.3 + 1.7 * v), .72 + .5 * v + .24 * math.sin(u * 9) * v + q * v * v, 2.95 - (hz + 2.75) * v))
        V = [f(i / 6, j / 3) for j in range(4) for i in range(7)]; F = [(j * 7 + i, j * 7 + i + 1, (j + 1) * 7 + i + 1, (j + 1) * 7 + i) for j in range(3) for i in range(6)]
        add(cloth, V, F, M, open_=(0, 1, 0)); add(cloth, V, F, M, open_=(0, -1, 0))
    return T


def giant(M, p, skin='slate', hair='fur', fur='hide', dark='dark'):
    """a frost giant, 11 high upright: a barrel of a chest, long arms, a small head sunk between the shoulders, beard, fur kilt; no horns"""
    hz = p.get('hip', 4.3); T = M @ at(*p.get('at', (0, 0)), hz, *[p.get('lean', (0, 0, 0))[i] for i in (2, 0, 1)])
    for k, leg in zip((-1, 1), p['legs']):
        kn, ft = map(Vector, leg); h = Vector((k * .85, 0, hz)); tube(skin, [h, h.lerp(kn, .5), kn], [1.0, 1.05, .74], 7, M); tube(fur, [kn, kn.lerp(ft, .4), ft + Vector((0, 0, .7))], [.74, .95, .72], 7, M)
        hull(fur, [(-.75, .9, 0), (.75, .9, 0), (-.85, -1.0, 0), (.85, -1.0, 0), (0, -1.75, 0), (-.6, .6, 1.1), (.6, .6, 1.1), (-.5, -.6, .9), (.5, -.6, .9)], M @ Matrix.Translation(ft) @ at(rz=k * 14))
    loft(fur, [(-2.0, 0, .1, 1.95, 1.6), (-.4, 0, 0, 1.75, 1.35), (.8, 0, -.05, 1.6, 1.25)], 11, T, .1)
    loft(skin, [(.4, 0, 0, 1.55, 1.2), (1.4, 0, -.25, 1.75, 1.45), (3.0, 0, -.2, 2.25, 1.6), (4.3, 0, .15, 2.2, 1.35), (5.0, 0, .2, 1.2, .95)], 9, T)
    hull(fur, [(-2.4, -.9, 4.2), (2.4, -.9, 4.2), (-2.7, 1.0, 4.0), (2.7, 1.0, 4.0), (-1.4, 1.6, 2.6), (1.4, 1.6, 2.6), (-1.2, -1.2, 4.4), (1.2, -1.2, 4.4), (-1.3, .6, 5.5), (1.3, .6, 5.5)], T)
    for k, arm in zip((-1, 1), p['arms']):
        S = M.inverted() @ T @ Vector((k * 2.25, 0, 4.0)); e, h = map(Vector, arm); tube(skin, [S, S.lerp(e, .5), e], [.98, .92, .7], 7, M); tube(skin, [e, e.lerp(h, .4), h], [.74, .86, .5], 7, M); rock(skin, h, (.62, .62, .66), 4, 9, M)
        tube(fur, [e.lerp(h, .45), e.lerp(h, .85)], [.98, .74], 7, M)
    H = T @ at(0, -.7, 4.75, rx=p.get('head', (0, 0))[0], rz=p.get('head', (0, 0))[1]); rock(skin, (0, 0, .8), (.82, .9, 1.0), 6, 12, H)
    hull(hair, [(-.75, -.62, .5), (.75, -.62, .5), (-.6, -1.0, .1), (.6, -1.0, .1), (-.5, -.9, -1.3), (.5, -.9, -1.3), (0, -1.0, -1.9), (0, -1.15, .3), (0, -.3, -.6)], H)
    hull(hair, [(-.9, -.3, 1.4), (.9, -.3, 1.4), (0, -.75, 1.6), (-.95, .6, .4), (.95, .6, .4), (0, 0, 2.05), (-.7, .95, -.5), (.7, .95, -.5), (0, 1.0, 1.4)], H)
    return T


def halberd(a, b, M=None, wood='wood', steel='steel', s=1.0):
    a, b = Vector(a), Vector(b); tube(wood, [a, b], .13 * s, 5, M); T = Matrix.Translation(b) @ (b - a).to_track_quat('Z', 'Y').to_matrix().to_4x4(); T = M @ T if M else T
    plate(steel, [(.1 * s, -1.6 * s), (.9 * s, -1.9 * s), (1.15 * s, -1.0 * s), (.85 * s, -.2 * s), (.1 * s, -.5 * s)], -.08 * s, .08 * s, T); hull(steel, [(-.14 * s, -.06 * s, 0), (.14 * s, .06 * s, 0), (-.14 * s, .06 * s, -.2 * s), (.14 * s, -.06 * s, -.2 * s), (0, 0, 1.5 * s)], T)
