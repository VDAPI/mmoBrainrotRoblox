"""Grobowiec Morvane v1 (bossy.sala-morvane): the boss hall of Morvane, Queen of the Crypts (Duskwood, lvl 45).

A royal crypt of the house of Vael. Fourteen slender piers carry high vault ribs to a ring keystone; between them a
gallery (+14) with a balustrade and a row of stone kings in niches, knights' sarcophagi in arched recesses under it.
Signature: the north apse, where the queen's huge sarcophagus has burst in two and cold mist climbs out of it, under a
colossal statue of the young queen, her face split by a crack, in a shaft of moonlight. Only warmth: hundreds of candles.

Units: 1 = 1 stud, Z up, origin = the fight's centre = game (0, 0, -10); game (x, y, z) = (bx, bz, -by - 10).
Repeated meshes are exported once; every placement is in `rozmieszczenie.json`.

    python3 build.py [--no-render] [--shots 1234] [--res 50] [--samples 28] [--cam x,y,z,tx,ty,tz,lens]
"""
import json
import math
import os
import random
import sys

import bpy
import bmesh
from mathutils import Matrix, Vector

argv = sys.argv[1:]


def arg(n, d=None):
    return argv[argv.index(n) + 1] if n in argv else d


HERE = os.path.dirname(os.path.abspath(__file__))
VER = arg('--ver', 'v1')
PRE = 'morvane_'
pi, sin, cos = math.pi, math.sin, math.cos

# name: (hex, roughness, metallic, emission, alpha, Roblox material)
MATS = {
    'kamien': ('#4C4B54', .92, 0, 0, 1, 'Slate'),
    'kamien_j': ('#6A6871', .9, 0, 0, 1, 'Slate'),
    'kamien_c': ('#303038', .95, 0, 0, 1, 'Slate'),
    'cien': ('#17171C', 1, 0, 0, 1, 'Basalt'),
    'marmur': ('#A3A2A6', .72, 0, 0, 1, 'Marble'),
    'marmur_c': ('#7C7A82', .8, 0, 0, 1, 'Marble'),
    'krol': ('#8A8890', .88, 0, 0, 1, 'Limestone'),
    'mozaika_a': ('#141418', .55, 0, 0, 1, 'Basalt'),
    'mozaika_b': ('#1D1D23', .6, 0, 0, 1, 'Basalt'),
    'mozaika_c': ('#282830', .6, 0, 0, 1, 'Slate'),
    'inkrust': ('#34343D', .6, .1, 0, 1, 'Metal'),
    'zelazo': ('#565660', .5, .4, 0, 1, 'CorrodedMetal'),
    'srebro': ('#AEB4C2', .45, .15, 0, 1, 'Metal'),
    'drewno': ('#3B2A1F', .9, 0, 0, 1, 'Wood'),
    'tkanina': ('#2C2536', .97, 0, 0, 1, 'Fabric'),
    'tkanina_c': ('#1D1A26', .97, 0, 0, 1, 'Fabric'),
    'wosk': ('#CDBD9A', .7, 0, .12, 1, 'SmoothPlastic'),
    'plomien': ('#FFB35C', .6, 0, 9, 1, 'Neon'),
    'blask': ('#A9C8E8', .6, 0, 2.2, 1, 'Neon'),
    'mgla': ('#B4C6DA', 1, 0, .16, .11, 'SmoothPlastic'),
    'snop': ('#BCD0EA', 1, 0, .28, .022, 'Neon'),
    # TLO (not exported)
    't_sciana': ('#2B2B33', .97, 0, 0, 1, ''), 't_kopula': ('#24242C', .97, 0, 0, 1, ''),
    't_podloga': ('#101014', .8, 0, 0, 1, ''), 't_gracz': ('#5E6F92', .8, 0, 0, 1, ''),
    't_boss': ('#3C3350', .8, 0, 0, 1, ''), 't_korona': ('#A9C8E8', .5, 0, 1.5, 1, ''),
}


def lin(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return [x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c]


def material(n):
    m = bpy.data.materials.get(n)
    if m:
        return m
    hx, ro, me, em, al, _ = MATS[n]
    m = bpy.data.materials.new(n)
    m.use_nodes = True
    p = m.node_tree.nodes['Principled BSDF']
    c = (*lin(hx), 1)
    p.inputs['Base Color'].default_value = c
    p.inputs['Roughness'].default_value = ro
    p.inputs['Metallic'].default_value = me
    p.inputs['Alpha'].default_value = al
    if em:
        p.inputs['Emission Color'].default_value = c
        p.inputs['Emission Strength'].default_value = em
    return m


# ------------------------------------------------------------------------------------------------ mesh builder
I4 = Matrix.Identity(4)
B = None          # current bmesh
SLOTS = []        # its material names
XF = I4


def T(x=0., y=0., z=0.):
    return Matrix.Translation((x, y, z))


def R(d, ax):
    return Matrix.Rotation(math.radians(d), 4, ax)


class at:
    def __init__(self, *ms):
        self.m = I4
        for m in ms:
            self.m = self.m @ m

    def __enter__(self):
        global XF
        self.o = XF
        XF = XF @ self.m

    def __exit__(self, *a):
        global XF
        XF = self.o


def slot(m):
    if m not in SLOTS:
        SLOTS.append(m)
    return SLOTS.index(m)


def mesh(m, pts, faces, smooth=False):
    vs = [B.verts.new(XF @ Vector(p)) for p in pts]
    i = slot(m)
    out = []
    for f in faces:
        try:
            q = B.faces.new([vs[k] for k in f])
        except ValueError:
            continue
        q.material_index = i
        q.smooth = smooth
        out.append(q)
    return out


def hull(m, pts, smooth=False):
    b = bmesh.new()
    vs = [b.verts.new(p) for p in pts]
    r = bmesh.ops.convex_hull(b, input=vs)
    j = list({g for g in r['geom_interior'] + r['geom_unused'] if isinstance(g, bmesh.types.BMVert)})
    if j:
        bmesh.ops.delete(b, geom=j, context='VERTS')
    bmesh.ops.dissolve_limit(b, angle_limit=.01, verts=b.verts, edges=b.edges)
    b.verts.index_update()
    mesh(m, [v.co.copy() for v in b.verts], [[v.index for v in f.verts] for f in b.faces], smooth)
    b.free()


def box(m, x0, x1, y0, y1, z0, z1, top=1.0, topy=None):
    """Axis box; `top` scales the top face (battered blocks)."""
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    ty = top if topy is None else topy
    p = [(x, y, z0) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
    p += [(cx + (x - cx) * top, cy + (y - cy) * ty, z1) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
    mesh(m, p, [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])


def loft(m, rings, smooth=True, cap0=True, cap1=True, closed=True):
    n = len(rings[0])
    pts = [p for r in rings for p in r]
    f = []
    for j in range(len(rings) - 1):
        for i in range(n if closed else n - 1):
            k = (i + 1) % n
            f.append((j * n + i, j * n + k, (j + 1) * n + k, (j + 1) * n + i))
    if cap0:
        f.append(tuple(reversed(range(n))))
    if cap1:
        f.append(tuple(range((len(rings) - 1) * n, len(rings) * n)))
    return mesh(m, pts, f, smooth)


def ring(cx, cy, z, rx, ry=None, n=8, ph=.5):
    ry = rx if ry is None else ry
    return [(cx + rx * cos(2 * pi * (i + ph) / n), cy + ry * sin(2 * pi * (i + ph) / n), z) for i in range(n)]


def turned(m, prof, n=8, x=0, y=0, smooth=False, cap0=False):
    loft(m, [ring(x, y, z, r, n=n) for z, r in prof], smooth, cap0, True)


def tube(m, path, rad, n=6, smooth=True, flat=1.0):
    """Tube along points with radii; frames kept steady with the previous normal."""
    P = [Vector(p) for p in path]
    rad = rad if isinstance(rad, (list, tuple)) else [rad] * len(P)
    rings, nx = [], None
    for i, p in enumerate(P):
        d = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()
        if nx is None:
            nx = d.cross(Vector((0, 0, 1)) if abs(d.z) < .9 else Vector((0, 1, 0))).normalized()
        nx = (nx - d * nx.dot(d)).normalized()
        ny = d.cross(nx)
        rings.append([p + nx * cos(2 * pi * (k + .5) / n) * rad[i] + ny * sin(2 * pi * (k + .5) / n) * rad[i] * flat
                      for k in range(n)])
    loft(m, rings, smooth)


def ball(m, c, s, u=10, v=6, smooth=True):
    rs = []
    for j in range(1, v):
        t = pi * j / v
        rs.append([(c[0] + s[0] * sin(t) * cos(2 * pi * i / u), c[1] + s[1] * sin(t) * sin(2 * pi * i / u),
                    c[2] - s[2] * cos(t)) for i in range(u)])
    pts = [p for r in rs for p in r] + [(c[0], c[1], c[2] - s[2]), (c[0], c[1], c[2] + s[2])]
    f = [(j * u + i, j * u + (i + 1) % u, (j + 1) * u + (i + 1) % u, (j + 1) * u + i)
         for j in range(v - 2) for i in range(u)]
    f += [(len(pts) - 2, (i + 1) % u, i) for i in range(u)]
    f += [(len(pts) - 1, (v - 2) * u + i, (v - 2) * u + (i + 1) % u) for i in range(u)]
    mesh(m, pts, f, smooth)


def prism(m, pts, y0, y1, back=False, m_side=None):
    """Outline in XZ (counter-clockwise seen from -Y) extruded from y0 (front) to y1."""
    n = len(pts)
    P = [(x, y0, z) for x, z in pts] + [(x, y1, z) for x, z in pts]
    mesh(m, P, [tuple(range(n))] + ([tuple(reversed(range(n, 2 * n)))] if back else []))
    mesh(m_side or m, P, [(i, i + n, (i + 1) % n + n, (i + 1) % n) for i in range(n)])


def pointed(h, spring, apex, seg=5):
    """Pointed arch from (-h, spring) over the apex to (h, spring)."""
    rise = apex - spring
    q = (rise * rise - h * h) / (2 * h)      # arc centre at (q, spring) for the left half
    rad = h + q
    a1 = math.atan2(rise, -q)
    left = [(q + rad * cos(pi + (a1 - pi) * k / seg), spring + rad * sin(pi + (a1 - pi) * k / seg))
            for k in range(seg + 1)]
    return left + [(-x, z) for x, z in reversed(left[:-1])]


def arch_ring(m, h, spring, apex, w, y0, y1, seg=5, foot=None, alt=None):
    """Pointed band of width w around an opening; `foot` = the legs' bottom z; alternating voussoir tones."""
    a, b = pointed(h, spring, apex, seg), pointed(h + w, spring, apex + w * 1.25, seg)
    if foot is not None:
        a = [(-h, foot)] + a + [(h, foot)]
        b = [(-h - w, foot)] + b + [(h + w, foot)]
    for i in range(len(a) - 1):
        q = [a[i], a[i + 1], b[i + 1], b[i]]
        P = [(x, y, z) for y in (y0, y1) for x, z in q]
        f = [(0, 1, 2, 3)[::-1], (0, 4, 5, 1), (3, 2, 6, 7)]
        if i == 0 or i == len(a) - 2:
            f += [(0, 3, 7, 4), (1, 5, 6, 2)]
        mesh(alt if alt and i % 2 else m, P, f)


def herb(r, y, m='srebro', m2=None, t=.18):
    """Arms of the house of Vael (bor.md A5): a thorn branch in a circle. In local XZ facing -Y."""
    n = 16
    for i in range(n):
        a, b = 2 * pi * i / n, 2 * pi * (i + 1) / n
        q = [(k * cos(g), k * sin(g)) for k, g in ((r, a), (r, b), (r * .84, b), (r * .84, a))]
        mesh(m, [(x, yy, z) for yy in (y - t, y) for x, z in q], [(3, 2, 1, 0)[::-1], (0, 1, 5, 4), (3, 7, 6, 2)])
    stem = [(-.34, -.72), (-.12, -.32), (.06, .02), (.04, .36), (.24, .74)]
    for i in range(4):
        (x0, z0), (x1, z1) = stem[i], stem[i + 1]
        w0, w1 = .11 - .02 * i, .11 - .025 * (i + 1)
        mesh(m, [(x0 * r - w0 * r, y - t, z0 * r), (x0 * r + w0 * r, y - t, z0 * r), (x1 * r + w1 * r, y - t, z1 * r),
                 (x1 * r - w1 * r, y - t, z1 * r)], [(0, 1, 2, 3)])
    for (x, z), (dx, dz) in (((-.12, -.32), (-.42, .2)), ((.0, -.12), (.46, .14)), ((.05, .2), (-.36, .24)),
                             ((-.2, -.5), (.4, -.02))):
        nx, nz = -dz * .28, dx * .28
        mesh(m, [((x - nx) * r, y - t, (z - nz) * r), ((x + nx) * r, y - t, (z + nz) * r),
                 ((x + dx) * r, y - t, (z + dz) * r)], [(0, 1, 2)[::-1]])


# ------------------------------------------------------------------------------------------------ objects, placement
OBJ = {}
PLACE = {}
MODEL = TLO = None


def polar(phi, r, z=0.):
    a = math.radians(phi)
    return (r * sin(a), r * cos(a), z)


def obj(name, fn, places=((0, 0, 0, 0),), tlo=False, fix=True):
    """Build one mesh, link it once per placement (x, y, z, yaw deg[, scale])."""
    global B, SLOTS
    B, SLOTS = bmesh.new(), []
    fn()
    if fix:
        bmesh.ops.remove_doubles(B, verts=B.verts, dist=1e-4)
    bmesh.ops.recalc_face_normals(B, faces=B.faces)
    bmesh.ops.triangulate(B, faces=B.faces)
    me = bpy.data.meshes.new(PRE + name if not tlo else 'tlo_' + name)
    B.to_mesh(me)
    B.free()
    for s in SLOTS:
        me.materials.append(material(s))
    for i, p in enumerate(places):
        o = bpy.data.objects.new(me.name + ('' if i == 0 else '__%d' % i), me)
        o.matrix_world = T(*p[:3]) @ R(p[3], 'Z') @ Matrix.Scale(p[4] if len(p) > 4 else 1, 4)
        (TLO if tlo else MODEL).objects.link(o)
        if i == 0 and not tlo:
            OBJ[name] = o
    if not tlo:
        PLACE[name] = [list(p) for p in places]


# ------------------------------------------------------------------------------------------------ layout
STEP = 22.0
RIBS = [s * (15 + STEP * k) for k in range(7) for s in (1, -1)]
BAYS = [s * (26 + STEP * k) for k in range(6) for s in (1, -1)]
GUARD = 114.0
R_PIER, R_FACE = 87.0, 87.6
AY = 114.0          # apse centre
ST = (0, 126.0)     # statue
DZ = 4.1            # dais top


# ---- floor
def posadzka():
    """45 degree sector of the black mosaic, r 15..74, top faces only, 0.02..0.08 high."""
    rr = random.Random(4)
    rs = [15, 21, 29.4, 30.6, 38, 46, 54, 61.4, 62.6, 68, 73.6]
    for i in range(len(rs) - 1):
        r0, r1 = rs[i], rs[i + 1]
        line = r1 - r0 < 2
        n = 4 if line else max(2, round((r0 + r1) / 2 * pi / 4 / 9))
        for k in range(n):
            a0, a1 = pi / 4 * k / n, pi / 4 * (k + 1) / n
            g = 0 if line else .11
            m = 'inkrust' if line else ('mozaika_b' if (i + k) % 2 else 'mozaika_a')
            if not line and rr.random() < .16:
                m = 'mozaika_c'
            z = .08 if line else .05
            pts = []
            seg = 2
            for r in (r0 + g, r1 - g):
                for s in range(seg + 1):
                    a = a0 + g / r + (a1 - a0 - 2 * g / r) * s / seg
                    pts.append((r * cos(a), r * sin(a), z))
            mesh(m, pts, [(s, s + 1, s + seg + 2, s + seg + 1) for s in range(seg)])
    # a thorn-shaped spoke on the sector's axis, pointing out
    a = pi / 8
    for (ra, rb, w) in ((32, 60, 1.0),):
        d, nn = Vector((cos(a), sin(a), 0)), Vector((-sin(a), cos(a), 0))
        c = lambda r, o, z=.085: d * r + nn * o + Vector((0, 0, z))
        mesh('inkrust', [c(ra, -w * .5), c(rb, 0), c(ra, w * .5)], [(0, 1, 2)])
        for r, s in ((38, 1), (44, -1), (50, 1)):
            mesh('inkrust', [c(r, 0), c(r + 3, 0), c(r + 5.4, s * 3.2)], [(0, 1, 2)])


def medalion():
    """The centre: arms of Vael in dull silver; the processional way from the entry and on to the apse."""
    n = 32
    mesh('mozaika_a', [(14.7 * cos(2 * pi * i / n), 14.7 * sin(2 * pi * i / n), .03) for i in range(n)],
         [tuple(range(n))])
    with at(T(0, 0, .06), R(-90, 'X'), ):
        herb(13.2, 0, 'inkrust', t=.02)
    rr = random.Random(8)
    for y0, y1 in ((-98, -75), (75, 86.5)):
        y = y0
        while y < y1 - 1:
            L = min(rr.uniform(3.4, 4.4), y1 - y)
            for x0, x1 in ((-9, -3.1), (-2.9, 2.9), (3.1, 9)):
                mesh('mozaika_c' if rr.random() < .3 else 'mozaika_b',
                     [(x0, y + .1, .06), (x1, y + .1, .06), (x1, y + L - .1, .06), (x0, y + L - .1, .06)],
                     [(0, 1, 2, 3)])
            y += L
        for s in (-1, 1):
            mesh('inkrust', [(s * 9.3, y0, .06), (s * 10, y0, .06), (s * 10, y1, .06), (s * 9.3, y1, .06)],
                 [(0, 1, 2, 3)])


# ---- piers, ribs, arches
def filar():
    """Pier with its rib; local +Y = out of the hall, origin at r 87."""
    turned('kamien_c', [(0, 2.9), (1.1, 2.9), (1.5, 2.4), (2.6, 2.3), (3.0, 1.75)], 8)
    turned('kamien', [(3.0, 1.35), (25.2, 1.25)], 8)
    for a in (-90, 0, 180):
        x, y = 1.45 * cos(math.radians(a)), 1.45 * sin(math.radians(a))
        turned('kamien_j', [(2.8, .55), (25.2, .5)], 6, x, y)
    for z in (9.5, 17.2):
        turned('kamien_c', [(z, 1.7), (z + .25, 2.15), (z + .8, 2.15), (z + 1.05, 1.7)], 8)
    turned('kamien_j', [(25.0, 1.5), (26.0, 1.9), (27.2, 2.9), (28.3, 3.0)], 8)
    # the rib: quarter ellipse from the capital up to the ring keystone (r 10, z 52)
    N = 13
    prev = []
    for k in range(N + 1):
        t = (k / N) ** .9 * pi / 2
        r = 10 + 77 * cos(t)
        z = 28 + 24 * sin(t)
        tn = Vector((0, -77 * sin(t), 24 * cos(t))).normalized()
        nn = Vector((0, -tn.z, tn.y))           # inner side of the curve is -nn for the soffit
        if nn.z > 0:
            nn = -nn
        c = Vector((0, r - 87, z))
        w = 1.25 - .35 * k / N
        prev.append([c + Vector((x * w, 0, 0)) + nn * d for x, d in
                     ((-1, -1.8), (1, -1.8), (1, .1), (.45, .95), (-.45, .95), (-1, .1))])
    loft('kamien_j', prev, smooth=False, cap0=False)


def luk_scienny():
    arch_ring('kamien', 14.2, 28, 38.2, 1.5, -.9, 1.3, seg=6, alt='kamien_j')
    arch_ring('kamien_c', 13.6, 28, 37.4, .7, -.3, .9, seg=6)


def zwornik():
    """Ring keystone (r 11, z ~51) with an open crown of eight tines round it; nothing hangs below 48."""
    n = 28
    pr = [(11.6, 53.4), (11.9, 50.6), (11.0, 49.6), (9.4, 49.6), (8.6, 50.6), (8.6, 53.4)]
    loft('kamien_j', [[(r * cos(2 * pi * i / n), r * sin(2 * pi * i / n), z) for i in range(n)] for r, z in pr],
         False, False, False)
    mesh('cien', ring(0, 0, 53.2, 8.7, n=n), [tuple(range(n))])
    for k in range(4):
        with at(R(k * 90 + 45, 'Z'), T(0, -11.9, 51.6), ):
            herb(1.5, 0)
    # the boss: a stone crown looking down
    turned('kamien', [(53.2, 4.4), (51.0, 4.2), (50.4, 3.6)], 12)
    for k in range(8):
        a = 2 * pi * k / 8
        hull('kamien_j', [(4.0 * cos(a + d), 4.0 * sin(a + d), 51) for d in (-.22, .22)] +
             [(3.2 * cos(a + d), 3.2 * sin(a + d), 51) for d in (-.22, .22)] + [(4.6 * cos(a), 4.6 * sin(a), 48.2)])


def galeria():
    """One gallery bay (chord 33.5): a wide arched recess for a sarcophagus, two lancets, cornice, balustrade."""
    H = 16.8
    mesh('cien', [(-H, 2.4, 0), (H, 2.4, 0), (H, 2.4, 14), (-H, 2.4, 14)], [(0, 1, 2, 3)])
    big = pointed(9.6, 5.2, 11.9, 5)
    lan = pointed(1.9, 7.0, 10.6, 3)
    out = [(-H, 0)]
    for cx, ar in ((-13.0, lan), (0, big), (13.0, lan)):
        w = -ar[0][0]
        base = 0 if cx == 0 else 2.2
        if base:
            out += [(cx - w, 0), (cx - w, base)] if False else [(cx - w, 0)]
        else:
            out += [(cx - w, 0)]
        out += [(cx + x, z) for x, z in ar] + [(cx + w, 0)]
    out += [(H, 0), (H, 13.2), (-H, 13.2)]
    prism('kamien', out, 0, 2.4)
    arch_ring('kamien_j', 9.6, 5.2, 11.9, .8, -.45, 0, 5, foot=0, alt='kamien')
    for s in (-1, 1):
        with at(T(s * 13.0, 0, 0)):
            box('kamien_c', -2.0, 2.0, .3, 2.4, 0, 2.6)                       # sill of the lancet
            arch_ring('kamien_j', 1.9, 7.0, 10.6, .45, -.3, 0, 3, foot=2.6)
            # an urn in the lancet
            turned('kamien_j', [(2.6, .6), (3.2, .5), (4.2, 1.05), (5.2, 1.0), (5.7, .6), (6.0, .75), (6.6, .1)], 7,
                   0, 1.3)
        box('kamien_c', s * 10.35 if s > 0 else -H, H if s > 0 else -10.35, -.55, 0, 0, 1.7)
    # string course, cornice with corbels, balustrade
    box('kamien_j', -H, H, -1.3, 2.6, 13.2, 14.1)
    box('kamien_c', -H, H, -.7, 0, 12.6, 13.2)
    for k in range(8):
        x = -14.7 + 4.2 * k
        hull('kamien', [(x - .35, 0, 12.6), (x + .35, 0, 12.6), (x - .35, 0, 11.3), (x + .35, 0, 11.3),
                        (x - .35, -.95, 12.6), (x + .35, -.95, 12.6)])
    box('kamien_c', -H, H, -.9, .1, 14.1, 14.6)
    box('kamien_j', -H, H, -1.1, .3, 16.9, 17.5)
    for k in range(13):
        x = -15.0 + 2.5 * k
        box('kamien', x - .3, x + .3, -.7, -.1, 14.6, 16.9)
        if k < 12:       # little pointed arches between the posts
            hull('kamien_c', [(x + .3, y, z) for y in (-.6, -.2) for z in (16.0, 16.9)] +
                 [(x + .9, y, 16.9) for y in (-.6, -.2)])
            hull('kamien_c', [(x + 2.2, y, z) for y in (-.6, -.2) for z in (16.0, 16.9)] +
                 [(x + 1.6, y, 16.9) for y in (-.6, -.2)])


def nisza():
    """Aedicule behind a gallery king: a tall pointed niche with a gable and side pinnacles (origin +14)."""
    out = [(-5.4, 0)] + [(-3.6, 0)] + pointed(3.6, 13.2, 18.4, 4) + [(3.6, 0), (5.4, 0), (5.4, 14.5), (0, 22.0),
                                                                    (-5.4, 14.5)]
    prism('kamien', out, 0, 2.2)
    mesh('cien', [(-3.7, 2.1, 0), (3.7, 2.1, 0), (3.7, 2.1, 18.6), (-3.7, 2.1, 18.6)], [(0, 1, 2, 3)])
    arch_ring('kamien_j', 3.6, 13.2, 18.4, .55, -.35, 0, 4, foot=0)
    for s in (-1, 1):
        box('kamien_j', s * 5.4 - .75, s * 5.4 + .75, -.5, 1.5, 0, 14.0)
        hull('kamien_c', [(s * 5.4 + a, .5 + b, 14.0) for a in (-1, 1) for b in (-1, 1)] + [(s * 5.4, .5, 18.6)])


# ---- figures
def folds(z, rx, ry, amp, n, k, cx=0, cy=0, ph=0.):
    r = []
    for i in range(n):
        a = 2 * pi * i / n
        f = 1 + amp * (cos(k * a + ph) + .4 * cos((k * 2 + 1) * a + ph * 2))
        r.append((cx + rx * f * cos(a), cy + ry * f * sin(a), z))
    return r


def lerp_rows(rows, zs):
    out = []
    for z in zs:
        for a, b in zip(rows, rows[1:]):
            if a[0] <= z <= b[0]:
                t = (z - a[0]) / (b[0] - a[0])
                t = t * t * (3 - 2 * t) * .5 + t * .5
                out.append((z,) + tuple(p + (q - p) * t for p, q in zip(a[1:], b[1:])))
                break
    return out


def raven(m='kamien_c', s=1.0):
    """Perched stone raven, about 4.6 high, looking to -Y."""
    with at(Matrix.Scale(s, 4)):
        tube(m, [(0, 1.5, .9), (0, .9, 1.5), (0, .1, 2.4), (0, -.35, 3.3), (0, -.45, 3.9)], [.35, 1.0, 1.15, .72, .5],
             8, flat=1.0)
        ball(m, (0, -.6, 4.05), (.62, .75, .6), 8, 5)
        hull(m, [(-.24, -1.1, 4.2), (.24, -1.1, 4.2), (-.2, -1.1, 3.75), (.2, -1.1, 3.75), (0, -2.15, 3.72)])
        for q in (-1, 1):
            hull(m, [(q * .75, -.5, 3.0), (q * 1.25, .1, 2.6), (q * 1.2, .9, 1.3), (q * .5, 2.5, .3), (q * .35, 1.6, 2.0),
                     (q * .5, 0, 3.2), (q * .8, 1.6, .6)])
            box(m, q * .45 - .14, q * .45 + .14, -.2, .3, 0, 1.4)
        hull(m, [(-.45, 1.4, 1.0), (.45, 1.4, 1.0), (-.6, 3.2, -.2), (.6, 3.2, -.2), (0, 3.2, .0), (0, 1.4, 1.35)])


def crown(m, z, r, h, n=7, y=0.):
    turned(m, [(z, r), (z + h * .35, r * 1.08)], 10, 0, y)
    for k in range(n):
        a = 2 * pi * k / n - pi / 2
        c, s = cos(a), sin(a)
        hull(m, [(r * 1.02 * cos(a + d), y + r * 1.02 * sin(a + d), z + h * .3) for d in (-.26, .26)] +
             [(r * .82 * c, y + r * .82 * s, z + h * .3), (r * 1.25 * c, y + r * 1.25 * s, z + h)])


def king(kind):
    """Stone king about 13.6 high on a 1.4 base, facing -Y."""
    box('kamien_c', -3.4, 3.4, -2.7, 2.6, -2.6, 0, .96)
    box('kamien_j', -3.1, 3.1, -2.4, 2.4, 0, 1.4, .94)
    rows = [(1.4, 2.5, 1.9, .09), (4.5, 2.05, 1.55, .08), (7.6, 1.8, 1.3, .04), (9.6, 2.1, 1.35, .0),
            (10.9, 2.35, 1.25, 0), (11.5, 1.5, .95, 0), (11.8, .7, .6, 0)]
    loft('krol', [folds(z, a, b, f, 18, 6, ph=.6) for z, a, b, f in
                  lerp_rows(rows, (1.4, 3, 5, 7.2, 8.6, 9.8, 10.9, 11.5, 11.8))])
    # heavy mantle over the shoulders
    for s in (-1, 1):
        hull('krol', [(s * 1.4, -1.15, 11.4), (s * 2.7, -.6, 10.8), (s * 2.9, .4, 10.5), (s * 1.2, .9, 11.6),
                      (s * 2.9, 1.3, 1.5), (s * 2.0, 1.9, 1.5), (s * 2.75, -.5, 1.5), (s * 2.35, -1.0, 9.6)])
        el = (s * 2.75, -.9, 7.9)
        ha = (s * (.45 if kind == 'b' else .95), -2.0, 8.4 if kind == 'b' else 7.7)
        tube('krol', [(s * 2.35, -.2, 10.6), el, ha], [.8, .72, .5], 6)
        ball('krol', (ha[0], ha[1] - .1, ha[2]), (.48, .5, .5), 6, 4)
    ball('krol', (0, -.25, 13.0), (.92, 1.02, 1.2), 10, 7)
    hull('krol', [(-.7, -.8, 12.7), (.7, -.8, 12.7), (-.55, -1.25, 12.3), (.55, -1.25, 12.3), (0, -1.45, 10.6),
                  (-.4, -1.15, 11.0), (.4, -1.15, 11.0)])                    # beard
    hull('krol', [(-.16, -1.15, 13.2), (.16, -1.15, 13.2), (0, -1.5, 12.75), (0, -1.1, 12.7)])
    for s in (-1, 1):
        hull('cien', [(s * .2, -1.16, 13.05), (s * .58, -1.02, 13.05), (s * .56, -1.04, 13.25), (s * .22, -1.18, 13.28),
                      (s * .4, -.9, 13.1)])
    crown('krol', 13.7, .98, 1.7, 7, -.22)
    if kind == 'a':                                                         # a shield with the arms before him
        with at(T(0, -2.35, 5.1), R(-5, 'X')):
            prism('kamien_c', [(-1.9, 2.4), (-1.75, -.6), (0, -3.3), (1.75, -.6), (1.9, 2.4)], -.3, .15, True)
            with at(T(0, 0, .35)):
                herb(1.35, -.3, 'kamien_j', t=.1)
    else:                                                                   # a sceptre budding into a thorn
        tube('kamien_j', [(0, -2.35, 1.4), (0, -2.35, 10.6)], [.2, .17], 5)
        for k in range(3):
            a = 2 * pi * k / 3 + .5
            tube('kamien_j', [(0, -2.35, 10.2), (.7 * cos(a), -2.35 + .7 * sin(a), 10.8),
                              (.35 * cos(a), -2.35 + .35 * sin(a), 11.9)], [.16, .14, .02], 4)


def link(m, c, d, roll, L=1.5, w=.95, th=.17):
    """One chain link: a flattened hexagonal ring (triangular section)."""
    d = Vector(d).normalized()
    sd = d.cross(Vector((0, 0, 1)) if abs(d.z) < .95 else Vector((1, 0, 0))).normalized()
    up = sd.cross(d)
    a = sd * cos(roll) + up * sin(roll)
    nn = d.cross(a)
    c = Vector(c)
    path = [(L * .5, 0), (L * .3, w * .5), (-L * .3, w * .5), (-L * .5, 0), (-L * .3, -w * .5), (L * .3, -w * .5)]
    P = []
    for u, v in path:
        o = (d * u + a * v)
        q = o.normalized()
        P += [c + o + q * th, c + o - q * th * .7 + nn * th, c + o - q * th * .7 - nn * th]
    f = [(i * 3 + j, i * 3 + (j + 1) % 3, ((i + 1) % 6) * 3 + (j + 1) % 3, ((i + 1) % 6) * 3 + j)
         for i in range(6) for j in range(3)]
    mesh(m, P, f)


def chain(m, pts, L=1.5, w=.95, th=.17):
    P = [Vector(p) for p in pts]
    d = [0]
    for a, b in zip(P, P[1:]):
        d.append(d[-1] + (b - a).length)
    n = max(1, round(d[-1] / (L * .74)))

    def q(t):
        for i in range(len(P) - 1):
            if t <= d[i + 1] or i == len(P) - 2:
                return P[i].lerp(P[i + 1], (t - d[i]) / (d[i + 1] - d[i]))
    for i in range(n):
        t = d[-1] * (i + .5) / n
        link(m, q(t), q(min(t + .2, d[-1])) - q(max(t - .2, 0)), pi / 2 * (i % 2) + .25, L, w, th)


def effigy(L, big=False):
    """Recumbent knight along X (head at +X), lying on z = 0, about L long."""
    k = L / 10
    with at(Matrix.Scale(k, 4)):
        box('kamien_c', 3.3, 5.0, -1.2, 1.2, 0, .55, .85)
        el = lambda x, rx, ry, z0: [(x, rx * cos(a), z0 + ry * sin(a)) for a in [2 * pi * (i + .5) / 10 for i in range(10)]]
        loft('krol', [el(-3.4, .85, .5, .55), el(-1.4, 1.0, .65, .65), el(.2, 1.05, .75, .75), el(.6, .95, .75, .75),
                      el(1.9, 1.45, .95, .85), el(2.8, 1.3, .8, .85), el(3.15, .5, .5, .85)])
        for s in (-1, 1):
            ball('krol', (2.55, s * 1.4, .95), (.75, .6, .75), 7, 4)
            tube('krol', [(2.3, s * 1.6, .8), (1.0, s * 1.75, .85), (.7, s * .45, 1.6)], [.4, .36, .3], 6)
            hull('krol', [(-3.3, s * .1, .3), (-3.3, s * .85, .3), (-4.3, s * .15, .3), (-4.3, s * .8, .3),
                          (-3.4, s * .15, 1.1), (-3.4, s * .7, 1.1), (-4.25, s * .3, 1.75), (-4.25, s * .65, 1.75)])
        # great helm with an eye slit and a ridge
        loft('kamien_j', [el(3.1, .72, .72, 1.05), el(3.6, .86, .86, 1.1), el(4.3, .84, .84, 1.1), el(4.75, .5, .5, 1.1)],
             False)
        box('cien', 3.86, 4.06, -.62, .62, 1.6, 2.0)
        if big:
            for s in (-1, 1):
                hull('kamien_j', [(4.0, s * .7, 1.3), (4.4, s * .7, 1.3), (4.2, s * .6, 1.0), (5.0, s * 1.9, 1.7)])
        with at(T(-.4, 0, 1.55), R(90, 'Z'), R(-94, 'X')):
            prism('kamien_c', [(-1.05, 1.5), (-1.0, -.3), (0, -2.0), (1.0, -.3), (1.05, 1.5)], -.22, .1, True)
            with at(T(0, 0, .2)):
                herb(.75, -.22, 'kamien_j', t=.06)


def chest(L, W, H, bays, m='kamien'):
    x, y = L / 2, W / 2
    box('kamien_c', -x - .7, x + .7, -y - .7, y + .7, 0, H * .16)
    box('kamien_c', -x, x, -y, y, H * .16, H * .84)
    box(m, -x - .35, x + .35, -y - .35, y + .35, H * .84, H)
    st = L / bays
    for k in range(bays + 1):
        c = -x + st * k
        c = max(-x + .3, min(x - .3, c))
        box(m, c - .3, c + .3, -y - .28, -y, H * .16, H * .84)
    for k in range(bays):
        with at(T(-x + st * (k + .5), -y, 0)):
            h = st / 2 - .3
            pts = pointed(h, H * .5, H * .8, 3)
            prism(m, [(-h, H * .84), (-h, pts[0][1])] + pts[1:-1] + [(h, pts[-1][1]), (h, H * .84)], -.2, 0)


def rycerz():
    chest(12, 5.2, 4.2, 4)
    with at(T(0, 0, 4.2)):
        box('kamien_j', -6.5, 6.5, -3.0, 3.0, 0, .55, .96)
        with at(T(0, 0, .55)):
            effigy(10.8)


def straznik():
    """Sarcophagus of a Crypt Guardian: twice the knights' bulk, chained shut; the lid already shifted."""
    chest(17.5, 8.4, 6.2, 5)
    box('blask', -8.4, 8.4, -3.9, 3.9, 6.2, 6.5)
    with at(T(.35, .25, 6.5), R(2.2, 'Z')):
        box('kamien_j', -9.3, 9.3, -4.7, 4.7, 0, .95, .97)
        with at(T(0, 0, .95)):
            effigy(16.4, True)
    for sx in (-1, 1):                                                      # corner posts with thorn spikes, iron rings
        for sy in (-1, 1):
            with at(T(sx * 9.6, sy * 4.9, 0)):
                box('kamien', -1.0, 1.0, -1.0, 1.0, 0, 8.6, .86)
                box('kamien_j', -1.15, 1.15, -1.15, 1.15, 8.6, 9.2)
                hull('kamien_c', [(a, b, 9.2) for a in (-.8, .8) for b in (-.8, .8)] + [(0, 0, 11.6)])
            if sy < 0:
                box('zelazo', sx * 9.6 - .7, sx * 9.6 + .7, -6.2, -5.8, 4.4, 5.8)
                link('zelazo', (sx * 9.6, -6.6, 4.4), (0, 0, 1), pi / 2, 2.8, 2.3, .26)
    for x in (-5.4, 1.2, 5.2):                                              # chains across the lid
        z = 9.9 if x > 0 else 9.0
        chain('zelazo', [(x, -5.3, .6), (x, -5.4, 7.2), (x, -3.2, 8.4), (x, -1.4, z), (x, 1.4, z), (x, 3.2, 8.4),
                         (x, 5.0, 7.4)], 2.7, 1.7, .22)
    for sx in (-1, 1):                                                      # the broken ends reach for the arena
        chain('zelazo', [(sx * 9.6, -6.8, 3.4), (sx * 9.0, -7.1, .5), (sx * 7.0, -7.6, .32), (sx * 4.6, -7.0, .32),
                         (sx * 2.6, -7.9, .32)], 2.7, 1.7, .22)


# ---- the apse
def podest():
    """Four steps (half-round, r 27..18 round the apse's centre) and the dais top at 4.1; cracked in the middle."""
    n = 26
    for k, r in enumerate((27.0, 24.0, 21.0, 18.0)):
        z0, z1 = k * 1.0, (k + 1) * 1.0 + (.1 if k == 3 else 0)
        arc = [(-r, 28)] + [(-r * cos(pi * i / n), -r * sin(pi * i / n)) for i in range(n + 1)] + [(r, 28)]
        low = [(x, y, z0) for x, y in arc]
        lip = [(x * (1 + .25 / r), y * (1 + .25 / r) if y < 0 else y, z1 - .28) for x, y in arc]
        lp2 = [(p[0], p[1], z1) for p in lip]
        m = 'kamien_c' if k % 2 else 'kamien'
        loft(m, [low, [(x, y, z1 - .28) for x, y in arc]], False, False, False, False)
        loft('kamien_j', [[(x, y, z1 - .28) for x, y in arc], lip, lp2], False, False, False, False)
        ri = r - 3.2
        inn = [(-ri, 28, z1)] + [(-ri * cos(pi * i / n), -ri * sin(pi * i / n), z1) for i in range(n + 1)] + \
              [(ri, 28, z1)]
        loft('kamien_c' if k < 3 else 'mozaika_c', [lp2, inn], False, False, False, False)
        if k == 3:
            mesh('mozaika_b', inn, [tuple(range(len(inn)))])
    rr = random.Random(5)
    # the fallen half of the lid, sliding down the steps on the west side
    with at(T(-14.5, 93.2 - AY, 3.7), R(38, 'Z'), R(-21, 'X'), R(5, 'Y')):
        coped('marmur', 6.4, -6.4, 33, -1)
    for k in range(10):                                                     # blocks that prop up the raised broken ends
        x, y, q = (1 if k % 2 else -1) * (2.6 + 1.5 * (k // 4)), 107.5 - AY + (-4.2, -1.4, 1.4, 4.2)[(k // 2) % 4], 1.5
        hull('marmur_c', [(x + q * rr.uniform(-1.1, 1.1), y + q * rr.uniform(-1, 1), 4.1 + q * rr.uniform(-.1, 1.0))
                          for _ in range(9)])
    # rubble thrown out by the bursting tomb, on the steps
    for k in range(20):
        s = 1 if k % 2 else -1
        a = rr.uniform(.1, .55) * s
        r = rr.uniform(15, 30)
        z = 4.1 if r < 18 else 3 if r < 21 else 2 if r < 24 else 1 if r < 27 else 0
        q = rr.uniform(.4, 1.25)
        hull('marmur_c', [(r * sin(a) + q * rr.uniform(-1, 1), -r * cos(a) + q * rr.uniform(-1, 1),
                           z + q * rr.uniform(-.1, 1.1)) for _ in range(8)])


def luk_absydy():
    """The great arch before the apse: three stepped orders, arms of Vael crowned at the top, ravens on the imposts."""
    arch_ring('kamien_j', 19.4, 27, 51.0, 1.5, 0, 4.5, 9, foot=0, alt='kamien')
    arch_ring('kamien', 20.9, 27, 52.9, 1.5, -1.4, 3, 9, foot=0, alt='kamien_c')
    arch_ring('kamien_j', 22.4, 27, 54.8, .8, -2.2, 1, 9, foot=22)
    for s in (-1, 1):
        box('kamien_c', s * 21.4 - 2.7, s * 21.4 + 2.7, -2.6, 5, 0, 3.2, .92)
        box('kamien_j', s * 21.0 - 2.6, s * 21.0 + 2.6, -2.4, 4.9, 25.4, 27.2)
        with at(T(s * 20.6, -.7, 27.2), R(s * 18, 'Z')):
            raven('kamien_c', 1.35)
    with at(T(0, -2.2, 53.6), Matrix.Scale(.72, 4)):
        turned_disc(4.6, 1.6)
        herb(4.1, -.02, 'marmur', t=.3)
        for k, h in enumerate((2.2, 3.2, 4.4, 3.2, 2.2)):
            x = (k - 2) * 1.6
            hull('srebro', [(x - .7, 0, 4.2), (x + .7, 0, 4.2), (x - .7, .5, 4.2), (x + .7, .5, 4.2), (x * 1.25, .2, 4.2 + h)])


def turned_disc(r, d):
    n = 18
    prism('kamien_c', [(r * cos(2 * pi * i / n), r * sin(2 * pi * i / n)) for i in range(n)], 0, d)


def absyda_zebro():
    """Slim shaft and rib of the apse; origin on the wall (r 29 round the apse's centre), +Y = out."""
    turned('kamien_c', [(0, 1.6), (6.0, 1.5), (6.8, 1.0)], 6)
    turned('kamien', [(6.8, .8), (35, .7)], 6)
    turned('kamien_j', [(35, .9), (36.6, 1.7), (37.4, 1.7)], 6)
    rs = []
    for k in range(9):
        t = k / 8 * pi / 2
        r, z = 9.5 + 19.5 * cos(t), 37 + 21 * sin(t)
        rs.append([(x, r - 29 + dy, z + dz) for x, dy, dz in
                   ((-.7, sin(t) * .0 + cos(t) * 1.2, sin(t) * 1.2), (.7, cos(t) * 1.2, sin(t) * 1.2),
                    (.7, 0, 0), (0, -cos(t) * .8, -sin(t) * .8), (-.7, 0, 0))])
    loft('kamien_j', rs, False, False, False)


def tomb_half(s):
    """Half of the queen's sarcophagus: outer end at x = s*13.5, jagged break near 0. Open trough, y -5..5."""
    rr = random.Random(12 if s < 0 else 13)
    W, H = 5.0, 8.4
    levels = [0, 1.5, 2.9, 4.4, 5.9, 7.2, H]
    edge = {y: [rr.uniform(.2, 2.6) for _ in range(len(levels))] for y in (-1, 1)}
    X = lambda v: s * v

    def slab(m, y0, y1, z0, z1, e0, e1, x1=13.5):
        hull(m, [(X(a), y, z) for z, a in ((z0, e0), (z1, e1)) for y in (y0, y1)] +
             [(X(x1), y, z) for z in (z0, z1) for y in (y0, y1)])
    for q in (-1, 1):
        for i in range(len(levels) - 1):
            z0, z1 = levels[i], levels[i + 1]
            big = i == 0 or i == len(levels) - 2
            o = .75 if i == 0 else .55 if big else 0
            ys = sorted((q * (W + o), q * (W - 1.4)))
            slab('marmur_c' if big else 'marmur', ys[0], ys[1], z0, z1, edge[q][i], edge[q][i + 1], 13.5 + o)
    box('marmur', *sorted((X(12.1), X(13.6))), -W + 1.2, W - 1.2, 0, 7.2)
    box('marmur_c', *sorted((X(12.0), X(14.05))), -W + 1.0, W - 1.0, 7.2, H)
    slab('cien', -W + 1.3, W - 1.3, 0, 1.9, 1.8, 2.2, 12.2)
    slab('blask', -W + 1.5, W - 1.5, 1.9, 2.1, 2.4, 2.4, 11.8)       # cold light at the bottom of the trough
    # front: blind arcade with slim shafts, one roundel with the arms
    for k in range(4):
        x = 3.6 + 3.2 * k
        box('marmur_c', *sorted((X(x - .26), X(x + .26))), -W - .42, -W, 1.5, 7.2)
    for k in range(3):
        with at(T(X(3.6 + 3.2 * (k + .5)), -W, 0)):
            h = 1.34
            pts = pointed(h, 4.7, 6.7, 3)
            prism('marmur_c', [(-h, 7.2), (-h, pts[0][1])] + pts[1:-1] + [(h, pts[-1][1]), (h, 7.2)], -.32, 0)
            if k == 1:
                with at(T(0, 0, 3.6)):
                    herb(1.15, 0, 'srebro', t=.15)


def coped(m, x0, x1, seed, s=1):
    """Coped (roof-shaped) lid slab with one jagged end at x0."""
    rr = random.Random(seed)
    sec = [(-5.7, 0), (5.7, 0), (5.7, .9), (2.0, 2.9), (-2.0, 2.9), (-5.7, .9)]
    a = [(x0 + s * rr.uniform(-1.3, 1.6), y, z) for y, z in sec]
    b = [(x1, y, z) for y, z in sec]
    c = [(x1 - s * .1, y * .97, z) for y, z in sec]
    loft(m, [a, c, b], False)
    with at(T((x0 + x1) / 2, 0, 0)):
        L = abs(x1 - x0)
        box('marmur_c', -L * .42, L * .42, -.45, .45, 2.8, 3.35)


def sarkofag_l():
    with at(T(-1.9, 0, .15), R(-0.0, 'Z'), T(-13.5, 0, 0), R(-8, 'Y'), T(13.5, 0, 0)):
        tomb_half(-1)


def sarkofag_p():
    with at(T(1.9, 0, .15), T(13.5, 0, 0), R(9.5, 'Y'), T(-13.5, 0, 0)):
        tomb_half(1)
        with at(T(1.6, .9, 8.5), R(-7, 'Z'), R(2, 'Y')):                      # the half of the lid that stayed on
            coped('marmur', 3.6, 14.2, 31)


def cokol():
    """Plinth of the statue (8.6 high) with thorn relief and two ravens on the front corners."""
    box('kamien_c', -10.6, 10.6, -8.6, 8.6, 0, 1.4)
    box('marmur_c', -9.6, 9.6, -7.8, 7.8, 1.4, 7.6)
    box('kamien_j', -10.2, 10.2, -8.3, 8.3, 7.6, 8.6)
    for s in (-1, 1):
        for k in range(4):                                                  # thorn frieze
            x = s * (1.3 + 2.2 * k)
            mesh('srebro', [(x - .9, -7.85, 1.8), (x + .9, -7.85, 1.8), (x + s * .5, -7.85, 6.9)], [(0, 1, 2)])
        box('kamien', s * 11.6 - 2.0, s * 11.6 + 2.0, -9.4, -5.4, 0, 6.2, .9)
        box('kamien_j', s * 11.6 - 2.15, s * 11.6 + 2.15, -9.55, -5.25, 6.2, 6.9)
        with at(T(s * 11.6, -7.6, 6.9), R(-s * 14, 'Z')):
            raven('cien', 1.3)


def posag():
    """The young queen, 35 high (body up to the neck at 30): gown, open mantle, both hands on a broken spear shaft."""
    rows = [(0, 7.0, 5.6, .085), (3, 6.0, 4.9, .085), (10, 4.7, 3.9, .07), (17.5, 3.75, 2.95, .035),
            (21.3, 2.3, 1.9, .012), (24.6, 3.0, 2.45, 0), (26.8, 3.3, 2.0, 0), (28.2, 2.5, 1.65, 0),
            (28.8, 1.15, 1.1, 0), (31.2, .92, .98, 0)]
    zs = (0, .7, 3, 6, 9.5, 13, 16, 18.5, 20.2, 21.3, 22.6, 24.4, 25.8, 27, 28.1, 28.9, 29.6, 31.2)
    loft('marmur', [folds(z, a, b, f, 44, 11, ph=.4) for z, a, b, f in lerp_rows(rows, zs)])
    # girdle with a long falling end
    loft('marmur_c', [folds(z, a, b, 0, 20, 1) for z, a, b in ((20.5, 2.62, 2.2), (20.9, 2.72, 2.3), (21.7, 2.58, 2.2),
                                                             (21.9, 2.4, 2.0))])
    hull('marmur_c', [(-.5, -2.2, 21), (.5, -2.2, 21), (-.75, -4.35, 9.5), (.75, -4.35, 9.5), (0, -4.6, 8.3),
                      (-.5, -1.9, 21), (.5, -1.9, 21), (0, -3.9, 9)])
    # mantle: an open shell round the back, flaring to the floor, its front edges framing the gown
    mr = [(0, 9.6, 7.4, .07), (5, 8.2, 6.4, .075), (13, 6.5, 5.1, .06), (21, 5.0, 3.9, .035), (25.5, 4.55, 3.1, .01),
          (27.6, 3.9, 2.4, 0), (28.9, 2.3, 1.75, 0)]
    out, inn = [], []
    N = 36
    for z, a, b, f in lerp_rows(mr, (0, 1, 4, 8, 12.5, 17, 21, 24, 26, 27.6, 28.9)):
        ro, ri = [], []
        open_ = 62 - 14 * min(1, z / 24)                                     # half-angle left open in front
        for i in range(N + 1):
            t = -90 + open_ + (360 - 2 * open_) * i / N
            g = math.radians(t)
            k = 1 + f * (cos(9 * g + .9) + .3 * cos(17 * g))
            ro.append((a * k * cos(g), b * k * sin(g) + .3, z))
            ri.append((a * k * .93 * cos(g), b * k * .92 * sin(g) + .3, z))
        out.append(ro + list(reversed(ri)))
    loft('marmur_c', out)
    for s in (-1, 1):                                                       # a rolled hem along the front edges
        pts = []
        for r in out:
            p = r[N] if s > 0 else r[0]
            pts.append((p[0], p[1], p[2]))
        tube('marmur', pts[1:], [.42] * (len(pts) - 1), 5)
    # arms: puffed shoulder, sleeve, forearm, wide hanging cuff, hand on the shaft
    HY = -5.0
    for s in (-1, 1):
        hz = 22.6 if s > 0 else 20.6
        ball('marmur', (s * 3.55, -.1, 26.6), (1.5, 1.5, 1.55), 10, 6)
        tube('marmur', [(s * 3.7, -.1, 26.6), (s * 4.7, -.7, 23.6), (s * 4.75, -1.6, 21.0), (s * 3.0, -3.5, hz - .7),
                        (s * .95, HY + .1, hz)], [1.35, 1.25, 1.15, .8, .52], 10)
        cuff = []
        for k in range(5):
            t = k / 4
            c = Vector((s * (4.7 - 2.6 * t), -1.6 - 2.3 * t, 20.8 + (hz - .6 - 20.8) * t))
            drop = 1.2 + 5.6 * sin(pi * min(1, .25 + .62 * t))
            cuff.append([c + Vector((x * .55, y * .55, z)) for x, y, z in
                         ((s * .8, .9, .5), (-s * .5, -1.2, .6), (-s * .4, -.9, -drop * .6), (0, 0, -drop),
                          (s * .5, .7, -drop * .6))])
        loft('marmur_c', cuff, False)
        # hand: palm plus four fingers wrapped round the shaft
        ball('marmur', (s * .62, HY + .25, hz), (.55, .5, .75), 8, 5)
        for f in range(4):
            z = hz + .55 - .36 * f
            tube('marmur', [(s * .72, HY + .1, z), (s * .5, HY - .52, z), (-s * .12, HY - .62, z), (-s * .42, HY - .3, z)],
                 [.2, .2, .19, .13], 5)
    # the broken shaft of the spear Vael's Thorn: dark wood, silver ferrule, splintered end, a thorn branch round it
    a, b = Vector((0, -7.4, 0)), Vector((0, HY + .4, 24.9))
    tube('drewno', [a, a.lerp(b, .5), b], [.42, .42, .38], 8)
    d = (b - a).normalized()
    for q in range(5):
        g = 2 * pi * q / 5
        o = Vector((cos(g) * .24, sin(g) * .24, 0))
        hull('drewno', [b + o + Vector((x, y, -.2)) for x, y in ((-.15, -.1), (.15, -.1), (0, .16))] +
             [b + o * 1.5 + d * (1.0 + (q * 7 % 5) * .5)])
    for t in (.02, .8, .955):
        p = a.lerp(b, t)
        tube('srebro', [p - d * .4, p + d * .4], [.58, .55], 8, False)
    sp = []
    for i in range(27):
        t = i / 26
        p = a.lerp(b, .04 + t * .66)
        g = t * 4.2 * 2 * pi
        sp.append(p + Vector((cos(g) * .62, sin(g) * .62, 0)))
    tube('marmur_c', sp, .17, 4)
    for i in range(1, 26, 3):
        p, o = sp[i], (sp[i] - a.lerp(b, .04 + i / 26 * .66)).normalized()
        hull('marmur_c', [p + Vector((0, 0, .22)), p - Vector((0, 0, .22)), p + o.cross(Vector((0, 0, .2))),
                          p + o * 1.0 + Vector((0, 0, .45))])
    # necklace with the arms
    with at(T(0, -2.42, 25.4), R(-6, 'X')):
        herb(.95, 0, 'srebro', t=.2)


HEAD = Vector((0, -.4, 32.7))


def glowa():
    """Head, hair and the branch crown, split by one jagged crack from the left temple to the right jaw."""
    global B
    # --- face on a dense front grid
    U, W = 40, 27
    g = lambda x, x0, w: math.exp(-((x - x0) / w) ** 2)
    rows = []
    for j in range(1, W):
        v = -1 + 2 * j / W
        nz = sin(v * pi / 2)
        cr = cos(v * pi / 2)
        row = []
        for i in range(U):
            u = 2 * pi * i / U
            a = u - .55 * sin(u)                                            # denser at the front (a = 0)
            nx, ny = sin(a) * cr, -cos(a) * cr
            low = max(0, -nz)
            x = nx * 1.98 * (1 - .47 * low ** 1.5)
            y = ny * (2.25 - .25 * low)
            z = nz * 2.75
            if ny < 0:
                fr = min(1, -ny * 1.5)
                ax = abs(x)
                dy = 0
                dy -= .78 * g(x, 0, .27) * (g(z, -.15, .42) + .55 * g(z, .35, .42))   # nose
                dy -= .22 * g(ax, .30, .16) * g(z, -.38, .2)                          # nostril wings
                dy += .62 * g(ax, .80, .44) * g(z, .52, .36)                          # sockets
                dy -= .22 * g(ax, .75, .55) * g(z, 1.0, .22)                          # brow
                dy -= .17 * g(ax, .98, .5) * g(z, -.32, .5)                           # cheekbones
                dy -= .40 * g(x, 0, .50) * (g(z, -1.0, .13) + 1.05 * g(z, -1.32, .16))   # lips
                dy += .34 * g(x, 0, .62) * g(z, -1.15, .08)                           # mouth line
                dy += .2 * g(x, 0, .6) * g(z, -1.62, .15)
                dy -= .30 * g(x, 0, .55) * g(z, -2.12, .34)                           # chin
                y += dy * fr
            row.append((HEAD.x + x, HEAD.y + y, HEAD.z + z))
        rows.append(row)
    loft('marmur', rows)
    for s in (-1, 1):                                                       # lowered lids
        with at(T(HEAD.x + s * .80, HEAD.y - 1.60, HEAD.z + .45), R(s * 14, 'Z')):
            ball('marmur', (0, 0, 0), (.47, .34, .33), 10, 6)
            tube('marmur_c', [(-.46, -.12, -.02), (-.25, -.31, -.12), (0, -.36, -.16), (.25, -.31, -.12), (.46, -.12, -.02)],
                 [.03, .055, .06, .055, .03], 4)
        tube('marmur_c', [(HEAD.x + s * .32, HEAD.y - 2.16, HEAD.z + .95), (HEAD.x + s * .8, HEAD.y - 2.06, HEAD.z + 1.13),
                          (HEAD.x + s * 1.35, HEAD.y - 1.62, HEAD.z + .98)], [.05, .08, .03], 4)
    tube('marmur_c', [(HEAD.x + x, HEAD.y - 2.30 - d, HEAD.z - 1.15 + e) for x, d, e in
                      ((-.55, -.22, .03), (-.28, .0, -.02), (0, .06, .02), (.28, .0, -.02), (.55, -.22, .03))],
         [.02, .05, .055, .05, .02], 4)
    # --- hair: a parted cap set back from the brow, waves down over the shoulders
    cap = []
    for j in range(10):
        t = pi * (.02 + .66 * j / 9)
        rg = []
        for i in range(28):
            a = 2 * pi * i / 28
            w = 1 + .025 * cos(14 * a) * sin(t) - .05 * g(math.remainder(a + pi / 2, 2 * pi), 0, .18) * (1 if t < 1.4 else 0)
            rg.append((HEAD.x + 2.22 * w * sin(t) * cos(a), HEAD.y + .62 + 2.45 * w * sin(t) * sin(a),
                       HEAD.z + .45 + 2.75 * w * cos(t)))
        cap.append(rg)
    loft('marmur_c', list(reversed(cap)))
    for s in (-1, 1):
        for k, (dx, dy, end) in enumerate(((0, 0, 21.8), (.55, .5, 23.4), (.75, 1.15, 25.0))):
            p = []
            for i in range(9):
                t = i / 8
                z = HEAD.z + 1.0 - (HEAD.z + 1.0 - end) * t
                x = s * (1.95 + dx * .6 + .75 * sin(min(1, t * 1.8) * pi / 2) + .16 * sin(t * 9 + k))
                y = HEAD.y - .35 + dy - (1.75 if k == 0 else 1.2) * max(0, sin(min(1, max(0, t - .1) * 1.5) * pi / 2)) + \
                    .12 * cos(t * 11 + k)
                p.append((x, y, z))
            tube('marmur_c', p, [.5, .62, .66, .62, .6, .56, .5, .36, .08], 6)
    # --- the crown: a silver band, seven branches with side thorns; the one at the crack is snapped off
    cy = HEAD.y + .35
    N = 24
    band = [[(2.14 * q * cos(2 * pi * i / N), cy + 2.36 * q * sin(2 * pi * i / N), HEAD.z + z +
              .12 * cos(2 * pi * i / N * 1) * 0) for i in range(N)] for q, z in
            ((1.0, 1.35), (1.07, 1.4), (1.09, 2.0), (1.0, 2.08))]
    loft('srebro', band, False, False, False)
    for k in range(9):
        a = -pi / 2 + 2 * pi * k / 9
        c, s = cos(a), sin(a)
        h = (5.4, 4.6, 3.7, 3.1, 2.8, 2.8, 3.1, 3.7, 4.6)[k]
        if k == 1:
            h = 1.6
        base = Vector((2.2 * c, cy + 2.45 * s, HEAD.z + 1.7))
        o = Vector((c, s, 0))
        sw = Vector((-s, c, 0)) * (.35 if k % 2 else -.35)
        P = [base, base + o * .55 + sw * .5 + Vector((0, 0, h * .33)), base + o * .75 + sw + Vector((0, 0, h * .66)),
             base + o * .6 + sw * .4 + Vector((0, 0, h))]
        if k == 1:
            tube('srebro', P[:3], [.46, .42, .38], 5, False)
            continue
        tube('srebro', P, [.46, .4, .3, .03], 5, False)
        for j, q in ((1, 1), (2, -1)):
            t = Vector((-s, c, 0)) * q
            hull('srebro', [P[j] + Vector((0, 0, .42)), P[j] - Vector((0, 0, .42)), P[j] + o * .28, P[j] - o * .28,
                            P[j] + t * (1.15 - .25 * j) + Vector((0, 0, .85))])
    with at(T(0, cy - 2.62, HEAD.z + 1.75)):
        hull('blask', [(-.32, 0, 0), (.32, 0, 0), (0, 0, .5), (0, 0, -.5), (0, -.3, 0)])
    # --- the crack: shear the zigzag straight, cut, cap, part the halves
    bmesh.ops.remove_doubles(B, verts=B.verts, dist=1e-4)
    zig = [(-4, .0), (-2.0, .0), (-1.35, .5), (-.75, -.28), (-.2, .42), (.35, -.35), (.9, .34), (1.4, -.2), (2.2, .2), (5, 0)]

    def zz(x):
        for (a, p), (b, q) in zip(zig, zig[1:]):
            if a <= x <= b:
                return p + (q - p) * (x - a) / (b - a)
        return 0
    # crack line in the face plane: z = 1.15 * x + .1 + zig (left temple is +x for the viewer's right)
    f = lambda v, k: v.co.z + k * (.95 * (v.co.x - HEAD.x) + zz(v.co.x - HEAD.x))
    for v in B.verts:
        v.co.z = f(v, 1)
    pl = HEAD.z + .05
    parts = []
    for side in (1, -1):
        b = B.copy()
        r = bmesh.ops.bisect_plane(b, geom=b.verts[:] + b.edges[:] + b.faces[:], plane_co=(0, 0, pl),
                                   plane_no=(0, 0, 1), clear_inner=side > 0, clear_outer=side < 0)
        ed = [e for e in b.edges if e.is_boundary and all(abs(v.co.z - pl) < 1e-4 for v in e.verts)]
        res = bmesh.ops.holes_fill(b, edges=ed, sides=0)
        si = slot('cien')
        for q in res['faces']:
            q.material_index = si
            q.smooth = False
        for v in b.verts:
            v.co.z = f(v, -1)
        if side > 0:                                                        # the upper part slides up and away
            M = T(.27, .05, .30) @ T(*HEAD) @ R(2.6, 'Y') @ T(*(-HEAD))
            bmesh.ops.transform(b, matrix=M, verts=b.verts)
        parts.append(b)
    B.clear()
    for b in parts:
        me = bpy.data.meshes.new('t')
        b.to_mesh(me)
        b.free()
        B.from_mesh(me)
        bpy.data.meshes.remove(me)
    ball('blask', (HEAD.x + .12, HEAD.y + .1, HEAD.z + .15), (1.42, 1.62, 1.9), 12, 8)     # cold light in the crack


def mgla():
    """Cold mist (transparent): three twisting veils climbing out of the break, thin banks spilling down the steps."""
    for k, (h, w, ph) in enumerate(((21, 2.7, 0.), (15, 2.3, 2.2), (10, 2.6, 4.2))):
        rings = []
        for i in range(15):
            t = i / 14
            a = ph + t * 3.4
            cx, cy = (.6 + 2.6 * t) * cos(a) * (1 - .3 * t), (.5 + 1.5 * t) * sin(a) - .3
            q = w * (.55 + 1.1 * sin(pi * min(1, t * 1.25 + .12))) * (1 - t) ** .55 + .03
            b = a * .8 + .5
            rings.append([(cx + q * cos(g) * cos(b) - q * .3 * sin(g) * sin(b),
                           cy + (q * cos(g) * sin(b) + q * .3 * sin(g) * cos(b)) * .7, 2 + h * t)
                          for g in [2 * pi * m / 10 for m in range(10)]])
        loft('mgla', rings)
    rr = random.Random(21)
    for x, y, z, a, b, c in (
            (-9, -7.4, .5, 7.5, 2.4, .8), (9, -7.4, .5, 8, 2.4, .8), (0, -8.4, .4, 8, 2.6, .9),
            (-6, -13, -.7, 8, 2.6, .6), (8, -13.6, -.8, 9, 2.6, .6), (0, -17, -1.8, 11, 2.8, .6),
            (-9, -21, -3.0, 10, 3.4, .6), (10, -22, -3.2, 11, 3.8, .55), (0, -26, -3.7, 13, 4.4, .5)):
        n = 16
        wob = [1 + rr.uniform(-.14, .14) for _ in range(n)]
        lay = [[(x + a * f * wob[i] * cos(2 * pi * i / n), y + b * f * wob[i] * sin(2 * pi * i / n), z + c * q)
                for i in range(n)] for f, q in ((1, -.3), (.93, .3), (.68, .8), (.3, 1.0))]
        loft('mgla', lay)


def snop():
    """Moonbeam: two nested open cones from the oculus down over the statue to the broken tomb."""
    n = 18
    for k in (1.0, .62):
        a = [(6.2 * k * cos(2 * pi * i / n), 110 + 5.2 * k * sin(2 * pi * i / n), 60) for i in range(n)]
        b = [(13.5 * k * cos(2 * pi * i / n), 117.5 + 12 * k * sin(2 * pi * i / n), 5) for i in range(n)]
        loft('snop', [a, b], True, False, False)


def swiece():
    """A row of burnt-down candles for a stair tread: 4.4 x 2 studs, up to 2.6 high, in puddles of wax."""
    rr = random.Random(77)
    mesh('wosk', [(2.3 * cos(2 * pi * i / 9) * rr.uniform(.8, 1.1), .95 * sin(2 * pi * i / 9), .06) for i in range(9)],
         [tuple(range(9))])
    for x, y, h, r in ((-1.9, .1, 1.0, .27), (-1.35, -.45, .55, .3), (-1.0, .4, 1.9, .25), (-.35, -.2, 1.2, .3),
                       (.2, .45, 2.5, .27), (.65, -.45, .7, .32), (1.15, .25, 1.6, .26), (1.75, -.15, .9, .3)):
        turned('wosk', [(0, r * 1.5), (.14, r), (h, r * .86)], 5, x, y)
        f = .30
        mesh('plomien', [(x, y, h + .02)] + [(x + f * .52 * cos(2 * pi * i / 4), y + f * .52 * sin(2 * pi * i / 4), h + .3)
                                            for i in range(4)] + [(x, y, h + 1.0)],
             [(0, 1 + (i + 1) % 4, 1 + i) for i in range(4)] + [(5, 1 + i, 1 + (i + 1) % 4) for i in range(4)])


def choragiew():
    """Torn banner of Vael, 5.4 x 21, hanging flat against a pier (origin = the rod)."""
    tube('zelazo', [(-3.3, 0, 0), (3.3, 0, 0)], .16, 5, False)
    for s in (-1, 1):
        ball('zelazo', (s * 3.4, 0, 0), (.36, .36, .36), 6, 4)
    tears = [19.5, 17.2, 20.8, 18.4, 21.0, 16.6, 19.2]
    N = 6
    P = []
    for j in range(8):
        for i in range(N + 1):
            u = i / N
            z = -tears[i] * j / 7
            P.append(((u - .5) * 5.4, -.25 + .28 * sin(u * 7 + j * .8) * (j / 7), z))
    f = [(j * 7 + i, j * 7 + i + 1, j * 7 + i + 8, j * 7 + i + 7) for j in range(7) for i in range(N)]
    mesh('tkanina', P, f, True)
    mesh('tkanina_c', [(x, y + .1, z) for x, y, z in P], f, True)
    with at(T(0, -.5, -6.2)):
        herb(2.0, 0, 'kamien_j', t=.05)


def portal():
    """The way in: a pointed gate with a raven over it, in the south wall (y -99), facing north."""
    arch_ring('kamien_j', 8, 9, 19, 1.4, 0, 3, 5, foot=0, alt='kamien')
    arch_ring('kamien_c', 9.4, 9, 20.7, 1.2, -1, 2, 5, foot=0)
    for s in (-1, 1):
        box('kamien', s * 11.6 - 1.4, s * 11.6 + 1.4, -1.6, 2, 0, 17, .9)
        hull('kamien_c', [(s * 11.6 + a, .2 + b, 17) for a in (-1.6, 1.6) for b in (-1.8, 1.8)] + [(s * 11.6, .2, 23)])
    box('kamien_j', -2.2, 2.2, -1.6, 2, 22.0, 23.2)
    with at(T(0, 0, 23.2)):
        raven('kamien_c', 1.3)


# ------------------------------------------------------------------------------------------------ backdrop (terrain)
def nz(a, b, s):
    return sin(a * 3.1 + s) * .5 + sin(a * 7.7 + b * 2.3 + s * 2) * .3 + sin(b * 5.1 + a * 1.7 + s * 3) * .4


def dome(r):
    return 56 * (1 - .4 * (r / 106) ** 2)


def tlo():
    n = 96
    # floor
    mesh('t_podloga', ring(0, 0, -.02, 108, n=64), [tuple(range(64))])
    mesh('t_podloga', [(-40, 80, -.01), (40, 80, -.01), (40, 150, -.01), (-40, 150, -.01)], [(0, 1, 2, 3)])
    # wall with the apse opening (|x| < 30 north)
    lim = math.asin(30 / 106)
    rows = []
    for z in (0, 8, 16, 24, 30, 36):
        rows.append([])
        for i in range(n + 1):
            a = lim + (2 * pi - 2 * lim) * i / n
            r = 106 + 1.6 * nz(a * 6, z * .12, 1) - max(0, z - 26) ** 1.5 * .06
            rows[-1].append((r * sin(a), r * cos(a), z))
    loft('t_sciana', rows, False, False, False, False)
    # gallery terrace +14 (r 90..108) from bearing 15 to 147 on both sides
    for s in (-1, 1):
        A = [math.radians(s * (15 + 132 * i / 30)) for i in range(31)]
        q = [[(r * sin(a), r * cos(a), z) for a in A] for r, z in ((90, 0), (90, 13.9), (108, 14.05))]
        loft('t_sciana', q, False, False, False, False)
        a = A[-1]
        mesh('t_sciana', [(r * sin(a), r * cos(a), z) for r, z in ((90, 0), (108, 0), (108, 14), (90, 14))], [(0, 1, 2, 3)])
        # solid rock between the great arch and the apse wall
        mesh('t_sciana', [(s * 22.5, 89, 0), (s * 30, 89, 0), (s * 30, 89, 60), (s * 22.5, 89, 60)], [(0, 1, 2, 3)])
        mesh('t_sciana', [(s * 29.5, 88, 0), (s * 29.5, 116, 0), (s * 29.5, 116, 62), (s * 29.5, 88, 62)], [(0, 1, 2, 3)])
    # dome, cut open above the great arch (proposal: the ceiling lifted there to 60)
    rr = [0, 12, 24, 36, 48, 58, 68, 76, 84, 92, 100, 107]
    P = []
    m = 72
    for r in rr:
        for i in range(m):
            a = 2 * pi * i / m
            P.append((r * sin(a), r * cos(a), dome(r) + (.9 * nz(a * 5, r * .06, 4) if r > 14 else 0) + 1.2))
    f = []
    for j in range(len(rr) - 1):
        for i in range(m):
            q = (j * m + i, j * m + (i + 1) % m, (j + 1) * m + (i + 1) % m, (j + 1) * m + i)
            c = sum((Vector(P[k]) for k in q), Vector()) / 4
            if c.y > 56 and abs(c.x) < 26:
                continue
            f.append(q)
    mesh('t_kopula', P, f)
    # the wall over the great arch, and the lifted strip of ceiling before it
    out = [(-29, 34), (-23, 28)] + pointed(23, 28, 54.5, 9)[1:-1] + [(23, 28), (29, 34), (29, 66), (-29, 66)]
    mesh('t_sciana', [(x, 88.5, z) for x, z in out], [tuple(range(len(out)))])
    mesh('t_kopula', [(-44, 46, 61), (44, 46, 61), (44, 105.5, 61), (-44, 105.5, 61)], [(0, 1, 2, 3)])
    for s in (-1, 1):
        mesh('t_kopula', [(s * 28, 46, 36), (s * 28, 90, 36), (s * 28, 90, 61), (s * 28, 46, 61)], [(0, 1, 2, 3)])
    # apse: half cylinder r 30 round (0, 114), domed to 60 with the oculus r 9
    k = 26
    rows = []
    for z, r in ((0, 30), (12, 30), (24, 30), (36, 30), (46, 27.5), (54, 22), (59, 14.5), (60.5, 9.5), (70, 9.0)):
        rows.append([((r + .8 * nz(i * .9, z * .1, 2) * (z < 58)) * cos(2 * pi * i / (2 * k)),
                      AY + (r + .8 * nz(i * .9, z * .1, 2) * (z < 58)) * sin(2 * pi * i / (2 * k)), z) for i in range(2 * k)])
    pts = [p for r in rows for p in r]
    ff = []
    for j in range(len(rows) - 1):
        for i in range(2 * k):
            q = (j * 2 * k + i, j * 2 * k + (i + 1) % (2 * k), (j + 1) * 2 * k + (i + 1) % (2 * k), (j + 1) * 2 * k + i)
            c = sum((Vector(pts[a]) for a in q), Vector()) / 4
            if c.y < AY - 1 and c.z < 60:
                continue
            ff.append(q)
    mesh('t_sciana', pts, ff)
    # entry niche
    mesh('t_kopula', [(-8, -101, 0), (8, -101, 0), (8, -101, 19), (-8, -101, 19)], [(0, 1, 2, 3)])


def gracz():
    for s in (-1, 1):
        box('t_gracz', s * .5 - .45, s * .5 + .45, -.4, .4, 0, 2.1)
        box('t_gracz', s * 1.35 - .35, s * 1.35 + .35, -.4, .4, 2.1, 4.1)
    box('t_gracz', -1, 1, -.5, .5, 2.1, 4.2)
    box('t_gracz', -.6, .6, -.6, .6, 4.3, 5.5)


def boss():
    rows = [(1.2, 1.2, 1.0, .1), (4, 3.2, 2.6, .1), (8, 2.2, 1.8, .06), (10, 1.3, 1.1, 0), (12, 2.0, 1.3, 0),
            (13, .7, .7, 0), (13.4, .6, .6, 0)]
    loft('t_boss', [folds(z, a, b, f, 20, 7) for z, a, b, f in rows])
    ball('t_boss', (0, 0, 14), (.8, .9, 1.0), 10, 6)
    crown('t_korona', 14.6, .85, 1.7)
    for s in (-1, 1):
        tube('t_boss', [(s * 1.8, 0, 12.2), (s * 3.4, -.4, 10.2), (s * 4.4, -1.4, 11.4)], [.6, .5, .25], 6)


# ------------------------------------------------------------------------------------------------ assembly
def assemble():
    out = lambda phi, r, z=0., d=0.: (*polar(phi, r, z), -phi + d)
    obj('posadzka', posadzka, [(0, 0, 0, 45 * k) for k in range(8)])
    obj('medalion', medalion)
    obj('filar', filar, [out(p, R_PIER) for p in RIBS])
    obj('luk_scienny', luk_scienny, [out(p, R_PIER * cos(math.radians(11)) + .6) for p in BAYS])
    obj('zwornik', zwornik)
    obj('galeria', galeria, [out(p, R_FACE) for p in BAYS])
    obj('nisza', nisza, [out(p, 101.5, 14) for p in BAYS])
    ka = [p for i, p in enumerate(BAYS) if (i // 2) % 2 == 0]
    obj('krol_tarcza', lambda: king('a'), [out(p, 99.4, 16.6) for p in ka])
    obj('krol_berlo', lambda: king('b'), [out(p, 99.4, 16.6) for p in BAYS if p not in ka])
    obj('sarkofag_rycerza', rycerz, [out(p, 85.4) for p in BAYS if abs(p) != GUARD])
    obj('sarkofag_straznika', straznik, [out(p, 83.2) for p in (GUARD, -GUARD)])
    obj('podest', podest, [(0, AY, 0, 0)])
    obj('luk_absydy', luk_absydy, [(0, 87, 0, 0)])
    ap = [(29 * sin(math.radians(a)), AY + 29 * cos(math.radians(a)), 0, -a) for a in (28, -28, 60, -60, 92, -92)]
    obj('zebro_absydy', absyda_zebro, ap)
    obj('sarkofag_krolowej_l', sarkofag_l, [(0, 107.5, DZ, 0)])
    obj('sarkofag_krolowej_p', sarkofag_p, [(0, 107.5, DZ, 0)])
    obj('cokol', cokol, [(ST[0], ST[1], DZ, 0)])
    obj('posag', posag, [(ST[0], ST[1], DZ + 8.6, 0)])
    obj('posag_glowa', glowa, [(ST[0], ST[1], DZ + 8.6, 0)])
    obj('mgla', mgla, [(0, 107.5, DZ, 0)])
    obj('snop', snop)
    c = []
    for k, r in enumerate((25.7, 22.7, 19.7)):
        z = k + 1.0
        for s in (-1, 1):
            for a in ((17, 29, 42, 56, 71), (24, 38, 54, 72), (20, 36, 55, 75))[k]:
                if s < 0 and a < 50 and k < 3 and not (a == 17 and k == 0):   # the fallen lid lies here
                    if 24 <= a <= 45:
                        continue
                g = math.radians(s * a)
                c.append((r * sin(g), AY - r * cos(g), z, s * a, 1.0 + .12 * ((a + k) % 3)))
    for s in (-1, 1):
        c += [(s * 7.5, 117.2, DZ, 0, 1.25), (s * 15.5, 121, DZ, s * 60, 1.35), (s * 14.5, 101.2, DZ, s * 40, 1.2),
              (s * 29.5, 86.0, 0, s * 15, 1.4), (s * 17.6, 83.8, 0, 0, 1.3)]
        for p in (48, 92):                                                  # vigil lights by the knights
            x, y, _ = polar(s * p + 6.4, 84.8)
            c.append((x, y, 0, -s * p, 1.35))
        for d in (-8.6, 8.6):
            x, y, _ = polar(s * GUARD + d, 82.5)
            c.append((x, y, 0, -s * GUARD, 1.35))
        for p in (26, 70, 136):
            x, y, _ = polar(s * p - 6.4, 84.8)
            c.append((x, y, 0, -s * p, 1.25))
    for p in BAYS:                                                          # one row at each king's feet
        c.append((*polar(p, 95.6, 14), -p, 1.5))
    obj('swiece', swiece, [tuple(round(v, 3) for v in p) for p in c])
    ban = [out(p, 84.6, 24.2) for p in (15, -15, 37, -37, 81, -81)]
    obj('choragiew', choragiew, ban)
    obj('portal', portal, [(0, -99, 0, 180)])
    obj('jaskinia', tlo, tlo=True)
    obj('gracz', gracz, [(2.5, -40, .05, 0)], tlo=True)
    obj('boss', boss, tlo=True)


# game lights: (kind, x, y, z, hex, roblox range, blender watts)
LIGHTS = [
    ('Point', -15, 88, 9, '#FFB066', 34, 1000), ('Point', 15, 88, 9, '#FFB066', 34, 1000),
    ('Point', 0, 107.5, 12, '#A9C8E8', 26, 3200), ('Point', 0, 139, 34, '#8FB0E0', 40, 9000),
] + [('Point', *polar(p, 74)[:2], 13, '#FFB066', 40, 6000) for p in (48, -48, 112, -112)]


def lights():
    sc = bpy.context.scene
    for i, (_, x, y, z, hx, _r, w) in enumerate(LIGHTS):
        L = bpy.data.lights.new('p%d' % i, 'POINT')
        L.energy, L.color, L.shadow_soft_size = w, lin(hx), 1.5
        o = bpy.data.objects.new('p%d' % i, L)
        o.location = (x, y, z)
        sc.collection.objects.link(o)

    def spot(loc, tgt, deg, w, hx, blend=.5):
        L = bpy.data.lights.new('spot', 'SPOT')
        L.energy, L.color, L.spot_size, L.spot_blend, L.shadow_soft_size = w, lin(hx), math.radians(deg), blend, 1.2
        o = bpy.data.objects.new('spot', L)
        o.location = loc
        o.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
        sc.collection.objects.link(o)
    spot((-11, 101, 56), (0, 122, 33), 88, float(arg('--moon', '80000')), '#C4D8F6')
    # stand-in for the preset's ambient (dungeonTomb): a cold fill from the dome, no shadow edge
    A = bpy.data.lights.new('fill', 'AREA')
    A.energy, A.color, A.size, A.shape = float(arg('--fill', '58000')), lin('#8C93C8'), 90, 'DISK'
    o = bpy.data.objects.new('fill', A)
    o.location = (0, -10, 48)
    sc.collection.objects.link(o)
    w = bpy.data.worlds.new('w')
    sc.world = w
    w.use_nodes = True
    w.node_tree.nodes['Background'].inputs[0].default_value = (*lin('#5F6390'), 1)
    w.node_tree.nodes['Background'].inputs[1].default_value = .7


SHOTS = {
    '1': ((0, -72, 14), (0, 40, 19), 18),
    '2': ((3, -64, 19), (0, 30, 9), 18),
    '3': ((47, -55, 39), (-7, 42, 6), 16),
    '4': ((-13, 66, 21), (1, 121, 25), 21),
    '5': ((-5, 107, 41), (0, 124, 46), 34),
    '6': ((-52, -18, 13), (-81, -36, 8), 24),
    '7': ((-10, -20, 16), (-90, 30, 18), 22),
}


def render():
    sc = bpy.context.scene
    lights()
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = int(arg('--samples', '28'))
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 4
    sc.cycles.transparent_max_bounces = 24
    sc.cycles.sample_clamp_indirect = 3
    sc.render.threads_mode = 'FIXED'
    sc.render.threads = 2
    sc.render.resolution_x, sc.render.resolution_y = 1280, 720
    sc.render.resolution_percentage = int(arg('--res', '100'))
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'
    sc.view_settings.exposure = float(arg('--exp', '0.7'))
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.data.clip_end = 1000
    if arg('--cam'):
        v = [float(t) for t in arg('--cam').split(',')]
        SHOTS['0'] = (tuple(v[:3]), tuple(v[3:6]), v[6])
    for k in arg('--shots', '1234'):
        loc, tgt, lens = SHOTS[k]
        cam.location = loc
        cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
        cam.data.lens = lens
        sc.render.filepath = os.path.join(arg('--out', HERE), '%s_%s.png' % (VER, k))
        bpy.ops.render.render(write_still=True)


def main():
    global MODEL, TLO
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    MODEL, TLO = bpy.data.collections.new('SALA'), bpy.data.collections.new('TLO')
    sc.collection.children.link(MODEL)
    sc.collection.children.link(TLO)
    assemble()
    bpy.context.view_layer.update()
    tot = uniq = 0
    lines = []
    for n, o in OBJ.items():
        t, c = len(o.data.polygons), len(PLACE[n])
        uniq += t
        tot += t * c
        lines.append('%-22s %5d x %d' % (n, t, c))
    lines.append('SIATKI %d  UNIKALNE %d  W SCENIE %d  SWIECE %d' % (len(OBJ), uniq, tot, 8 * len(PLACE['swiece'])))
    print('\n'.join(lines))
    # contract: nothing higher than 0.1 within r 50; nothing under 28 within r 74; the entry strip is free
    bad = {}
    for o in MODEL.objects:
        for v in o.data.vertices:
            p = o.matrix_world @ v.co
            r = math.hypot(p.x, p.y)
            if (r < 74 and .1001 < p.z < 28) or (r < 80 and 20 < p.z < 28 and 'choragiew' not in o.name) or \
                    (abs(p.x) < 14 and -90 < p.y < 0 and .1001 < p.z < 28):
                bad.setdefault(o.name, [round(c, 1) for c in p])
    print('KONTRAKT', bad or 'OK')
    if '--final' in argv:
        open(os.path.join(HERE, 'stats.txt'), 'w').write(VER + '\n' + '\n'.join(lines) + '\n')
        def bb(n):                                                          # game axes: (x, z, -y)
            v = [(q.co.x, q.co.z, -q.co.y) for q in OBJ[n].data.vertices]
            lo, hi = [min(c) for c in zip(*v)], [max(c) for c in zip(*v)]
            return {'size': [round(h - l, 3) for l, h in zip(lo, hi)],
                    'center': [round((h + l) / 2, 3) for l, h in zip(lo, hi)]}
        game = {PRE + n: {**bb(n), 'tris': len(OBJ[n].data.polygons), 'places': [
            {'x': round(p[0], 2), 'y': round(p[2], 2), 'z': round(-p[1] - 10, 2),
             'rotY': round(p[3], 2), 'scale': round(p[4], 2) if len(p) > 4 else 1} for p in ps]}
                for n, ps in PLACE.items()}
        json.dump(game, open(os.path.join(HERE, 'rozmieszczenie.json'), 'w'), indent=1)
        # exported once each, at the mesh's own origin (rozmieszczenie.json says where they stand)
        keep = {o: o.matrix_world.copy() for o in OBJ.values()}
        for o in OBJ.values():
            o.matrix_world = I4
            o.select_set(True)
        bpy.context.view_layer.objects.active = OBJ['posag']
        bpy.ops.export_scene.gltf(filepath=os.path.join(HERE, VER + '.glb'), use_selection=True, export_yup=True,
                                  export_format='GLB', export_materials='EXPORT')
        for o, m in keep.items():
            o.matrix_world = m
            o.select_set(False)
        bpy.context.view_layer.update()
    if '--no-render' not in argv:
        render()


main()
