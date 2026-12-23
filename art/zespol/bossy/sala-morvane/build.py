"""Grobowiec Morvane v2 (bossy.sala-morvane): the boss hall of Morvane, Queen of the Crypts (Duskwood, lvl 45).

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
VER = arg('--ver', 'v2')
PRE = 'morvane_'
pi, sin, cos = math.pi, math.sin, math.cos

# name: (hex, roughness, metallic, emission, alpha, Roblox material)
MATS = {
    'kamien': ('#50525E', .92, 0, 0, 1, 'Slate'),
    'kamien_j': ('#6C7080', .9, 0, 0, 1, 'Slate'),
    'kamien_c': ('#343640', .95, 0, 0, 1, 'Slate'),
    'cien': ('#17171C', 1, 0, 0, 1, 'Basalt'),
    'marmur': ('#A3A2A6', .72, 0, 0, 1, 'Marble'),
    'marmur_c': ('#787E8E', .8, 0, 0, 1, 'Marble'),
    'krol': ('#9A9CA8', .88, 0, 0, 1, 'Limestone'),
    'mozaika_a': ('#202026', .85, 0, 0, 1, 'Basalt'),
    'mozaika_b': ('#25252C', .85, 0, 0, 1, 'Basalt'),
    'mozaika_c': ('#2A2A32', .85, 0, 0, 1, 'Slate'),
    'inkrust': ('#28282F', .85, 0, 0, 1, 'Metal'),
    'zelazo': ('#565660', .5, .4, 0, 1, 'CorrodedMetal'),
    'srebro': ('#AEB4C2', .45, .15, 0, 1, 'Metal'),
    'ciern': ('#25232B', .95, 0, 0, 1, 'Slate'),
    'tkanina': ('#2C2536', .97, 0, 0, 1, 'Fabric'),
    'tkanina_c': ('#1D1A26', .97, 0, 0, 1, 'Fabric'),
    'wosk': ('#CDBD9A', .7, 0, .12, 1, 'SmoothPlastic'),
    'plomien': ('#FFB35C', .6, 0, 9, 1, 'Neon'),
    'blask': ('#A9C8E8', .6, 0, 2.2, 1, 'Neon'),
    'mgla': ('#B4C6DA', 1, 0, .16, .11, 'SmoothPlastic'),
    'snop': ('#BCD0EA', 1, 0, .28, .022, 'Neon'),
    # TLO (not exported)
    't_sciana': ('#40424C', .97, 0, 0, 1, ''), 't_kopula': ('#3A3C46', .97, 0, 0, 1, ''),
    't_podloga': ('#141419', .95, 0, 0, 1, ''), 't_gracz': ('#62666F', .8, 0, 0, 1, ''),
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
REMAP = {}        # material merges of the current object (every material is one more part in Roblox)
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
    m = REMAP.get(m, m)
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


def box(m, x0, x1, y0, y1, z0, z1, top=1.0, topy=None, skip=''):
    """Axis box; `top` scales the top face (battered blocks); `skip` drops hidden faces: b t f(-Y) k(+Y) l r."""
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    ty = top if topy is None else topy
    p = [(x, y, z0) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
    p += [(cx + (x - cx) * top, cy + (y - cy) * ty, z1) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
    f = dict(b=(0, 3, 2, 1), t=(4, 5, 6, 7), f=(0, 1, 5, 4), r=(1, 2, 6, 5), k=(2, 3, 7, 6), l=(3, 0, 4, 7))
    mesh(m, p, [v for k, v in f.items() if k not in skip])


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


def herb_s(r, y, m, t=.1):
    """The arms in 30 triangles, for things seen from far."""
    n = 8
    p = [(k * cos(g), y - t, k * sin(g)) for k in (r, r * .8) for g in [2 * pi * (i + .5) / n for i in range(n)]]
    mesh(m, p, [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)])
    st = [(-.34, -.7), (0, -.08), (.22, .72)]
    for (x0, z0), (x1, z1) in zip(st, st[1:]):
        mesh(m, [((x0 - .1) * r, y - t, z0 * r), ((x0 + .1) * r, y - t, z0 * r), ((x1 + .08) * r, y - t, z1 * r),
                 ((x1 - .08) * r, y - t, z1 * r)], [(0, 1, 2, 3)])
    for (x, z), (dx, dz) in (((-.12, -.32), (-.42, .2)), ((.0, -.08), (.5, .12)), ((.08, .25), (-.42, .2))):
        mesh(m, [((x + dz * .3) * r, y - t, (z - dx * .3) * r), ((x - dz * .3) * r, y - t, (z + dx * .3) * r),
                 ((x + dx) * r, y - t, (z + dz) * r)], [(0, 1, 2)])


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


def obj(name, fn, places=((0, 0, 0, 0),), tlo=False, fix=True, remap=None):
    """Build one mesh, link it once per placement (x, y, z, yaw deg[, scale])."""
    global B, SLOTS, REMAP
    B, SLOTS, REMAP = bmesh.new(), [], remap or {}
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
    """Quarter of the black mosaic, r 15..74, top faces only, 0.05..0.085 high; one thorn spoke per quarter."""
    rr = random.Random(4)
    rs = [15, 21, 29.4, 30.6, 38, 46, 54, 61.4, 62.6, 68, 73.6]
    for i in range(len(rs) - 1):
        r0, r1 = rs[i], rs[i + 1]
        line = r1 - r0 < 2
        n = 8 if line else max(4, round((r0 + r1) / 2 * pi / 2 / 9))
        for k in range(n):
            a0, a1 = pi / 2 * k / n, pi / 2 * (k + 1) / n
            g = 0 if line else .11
            m = 'inkrust' if line else ('mozaika_b' if (i + k) % 2 else 'mozaika_a')
            if not line and rr.random() < .14:
                m = 'inkrust'
            seg = 2 if r0 < 60 or line else 1
            pts = [(r * cos(a), r * sin(a), .08 if line else .05) for r in (r0 + g, r1 - g)
                   for a in [a0 + g / r + (a1 - a0 - 2 * g / r) * q / seg for q in range(seg + 1)]]
            mesh(m, pts, [(q, q + 1, q + seg + 2, q + seg + 1) for q in range(seg)])
    a = pi / 4
    d, nn = Vector((cos(a), sin(a), 0)), Vector((-sin(a), cos(a), 0))
    c = lambda r, o, z=.085: d * r + nn * o + Vector((0, 0, z))
    mesh('inkrust', [c(33, -.5), c(60, 0), c(33, .5)], [(0, 1, 2)])
    for r, q in ((38, 1), (44, -1), (50, 1)):
        mesh('inkrust', [c(r, 0), c(r + 3, 0), c(r + 5.4, q * 3.2)], [(0, 1, 2)])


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
    loft('kamien', [ring(0, 0, z, r, n=8) for z, r in ((0, 2.9), (1.5, 2.6), (3.0, 1.4), (25.2, 1.3))], False, False, False)
    for a in (-90, 0, 180):
        x, y = 1.5 * cos(math.radians(a)), 1.5 * sin(math.radians(a))
        loft('kamien_j', [ring(x, y, z, r, n=5) for z, r in ((2.6, .6), (25.2, .55))], False, False, False)
    loft('kamien', [ring(0, 0, z, r, n=8) for z, r in ((13.2, 1.7), (13.6, 2.3), (14.3, 2.3), (14.7, 1.7))], False, False, False)
    loft('kamien_j', [ring(0, 0, z, r, n=8) for z, r in ((25.0, 1.5), (27.2, 2.9), (28.3, 3.0))], False, False, True)
    N = 10                                          # the rib: quarter ellipse up to the ring keystone (r 10, z 52)
    prev = []
    for k in range(N + 1):
        t = (k / N) ** .9 * pi / 2
        r, z = 10 + 77 * cos(t), 28 + 24 * sin(t)
        tn = Vector((0, -77 * sin(t), 24 * cos(t))).normalized()
        nn = Vector((0, -tn.z, tn.y))
        nn = -nn if nn.z > 0 else nn
        w = 1.25 - .35 * k / N
        prev.append([Vector((0, r - 87, z)) + Vector((x * w, 0, 0)) + nn * d for x, d in
                     ((-1, -1.8), (-1, .1), (-.4, .95), (.4, .95), (1, .1), (1, -1.8))])
    loft('kamien_j', prev, False, False, False, closed=False)


def luk_scienny():
    arch_ring('kamien', 14.2, 28, 38.2, 1.5, -.9, 1.3, seg=5, alt='kamien_j')


def zwornik():
    """Ring keystone (r 11, z ~51) with a stone crown looking down; nothing hangs below 48."""
    n = 20
    pr = [(11.6, 53.4), (11.9, 50.6), (11.0, 49.6), (9.4, 49.6), (8.6, 50.6), (8.6, 53.4)]
    loft('kamien_j', [[(r * cos(2 * pi * i / n), r * sin(2 * pi * i / n), z) for i in range(n)] for r, z in pr],
         False, False, False)
    mesh('cien', ring(0, 0, 53.2, 8.7, n=n), [tuple(range(n))])
    for k in range(4):
        with at(R(k * 90 + 45, 'Z'), T(0, -11.9, 51.6), ):
            herb_s(1.5, 0, 'srebro')
    turned('kamien', [(53.2, 4.4), (51.0, 4.2), (50.4, 3.6)], 8)
    for k in range(8):
        a = 2 * pi * k / 8
        hull('kamien_j', [(4.0 * cos(a + d), 4.0 * sin(a + d), 51) for d in (-.22, .22)] +
             [(3.2 * cos(a), 3.2 * sin(a), 51), (4.6 * cos(a), 4.6 * sin(a), 48.2)])


def galeria(broken=False):
    """One gallery bay (chord 33.5): an arched recess for a sarcophagus, two lancets with urns, cornice, balustrade.
    `broken`: the middle of the balustrade and cornice has come down and lies in front of the recess."""
    H = 16.8
    mesh('kamien_c', [(-H, 2.4, 0), (H, 2.4, 0), (H, 2.4, 14), (-H, 2.4, 14)], [(0, 1, 2, 3)])
    big, lan = pointed(9.6, 5.2, 11.9, 4), pointed(1.9, 7.0, 10.6, 2)
    out = [(-H, 0)]
    for cx, ar in ((-13.0, lan), (0, big), (13.0, lan)):
        w = -ar[0][0]
        out += [(cx - w, 0)] + [(cx + x, z) for x, z in ar] + [(cx + w, 0)]
    out += [(H, 0), (H, 13.2), (-H, 13.2)]
    prism('kamien', out, 0, 2.4)
    arch_ring('kamien_j', 9.6, 5.2, 11.9, .8, -.45, 0, 4, foot=0)
    for q in (-1, 1):
        with at(T(q * 13.0, 0, 0)):
            box('kamien', -2.0, 2.0, .3, 2.4, 0, 2.6, skip='bklr')
            arch_ring('kamien_j', 1.9, 7.0, 10.6, .45, -.3, 0, 2, foot=2.6)
            loft('kamien_j', [ring(0, 1.3, z, r, n=6) for z, r in ((2.6, .7), (4.4, 1.1), (5.5, .55), (6.4, .15))],
                 False, False, True)
    gap = (-7.6, 5.4) if broken else (0, 0)
    for x0, x1 in ((-H, gap[0]), (gap[1], H)):
        box('kamien_j', x0, x1, -1.3, 2.6, 13.2, 14.1, skip='')
        box('kamien', x0, x1, -.9, .1, 14.1, 14.6, skip='b')
        box('kamien_j', x0, x1, -1.1, .3, 16.9, 17.5)
    if broken:
        box('kamien', gap[0], gap[1], .2, 2.6, 13.2, 13.9, skip='b')
    for k in range(6):
        x = -14.5 + 5.8 * k
        if not (broken and gap[0] < x < gap[1]):
            mesh('kamien', [(x - .4, 0, 11.4), (x + .4, 0, 11.4), (x + .4, -1.1, 13.2), (x - .4, -1.1, 13.2),
                            (x - .4, 0, 13.2), (x + .4, 0, 13.2)], [(0, 1, 2, 3), (1, 5, 2), (0, 3, 4)])
    for k in range(11):
        x = -15.2 + 3.04 * k
        if not (broken and gap[0] < x < gap[1]):
            box('kamien', x - .38, x + .38, -.8, -.05, 14.6, 16.9, skip='bt')
    if broken:
        rr = random.Random(3)
        with at(T(.6, -8.6, .9), R(16, 'Z'), R(-8, 'Y')):                  # a length of rail with its posts
            box('kamien_j', -4.2, 4.2, -.7, .7, -.3, .3)
            for x in (-3, 0, 3):
                box('kamien', x - .38, x + .38, -.38, .38, .3, 2.4, .9, skip='b')
        with at(T(-9.3, -3.6, 2.7), R(-24, 'Z'), R(58, 'Y')):                  # a slab of cornice leaning on the wall
            box('kamien_j', -3.6, 2.6, -1.6, 1.6, -.5, .5)
        for k in range(9):
            x, y, q = rr.uniform(-10, 8), rr.uniform(-10, -6.4), rr.uniform(.5, 1.3)
            hull('kamien' if k % 2 else 'kamien_j', [(x + q * rr.uniform(-1, 1), y + q * rr.uniform(-1, 1),
                 q * rr.uniform(-.1, 1.1)) for _ in range(7)])


def nisza():
    """Aedicule behind a gallery king: a tall pointed niche with a gable and side pinnacles (origin +14)."""
    out = [(-5.4, 0), (-3.9, 0)] + pointed(3.9, 13.4, 19.0, 3) + [(3.9, 0), (5.4, 0), (5.4, 14.5), (0, 22.6), (-5.4, 14.5)]
    prism('kamien', out, 0, 2.2)
    mesh('kamien', [(-4, 2.1, 0), (4, 2.1, 0), (4, 2.1, 19.2), (-4, 2.1, 19.2)], [(0, 1, 2, 3)])
    arch_ring('kamien_j', 3.9, 13.4, 19.0, .55, -.35, 0, 3, foot=0)
    for q in (-1, 1):
        box('kamien_j', q * 5.6 - .75, q * 5.6 + .75, -.5, 1.5, 0, 14.0, skip='btk')
        hull('kamien_j', [(q * 5.6 + a, .5 + b, 14.0) for a in (-1, 1) for b in (-1, 1)] + [(q * 5.6, .5, 18.6)])


def wneka():
    """What stands over one gallery bay: the wall arch between the piers and the king's niche (origin on the floor)."""
    with at(T(0, R_PIER * cos(math.radians(11)) + .6, 0)):
        luk_scienny()
    with at(T(0, 101.5, 14)):
        nisza()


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
        tube(m, [(0, 1.5, .9), (0, .1, 2.4), (0, -.35, 3.3), (0, -.45, 3.9)], [.4, 1.2, .8, .5], 6)
        ball(m, (0, -.6, 4.05), (.66, .78, .62), 6, 4)
        hull(m, [(-.24, -1.1, 4.25), (.24, -1.1, 4.25), (0, -1.1, 3.7), (0, -2.15, 3.72)])
        for q in (-1, 1):
            hull(m, [(q * .7, -.6, 3.0), (q * 1.3, .3, 2.3), (q * .5, 2.6, .3), (q * .4, 1.4, 2.1), (q * .5, 0, 3.2)])
            box(m, q * .45 - .16, q * .45 + .16, -.2, .3, 0, 1.4, skip='bt')
        hull(m, [(-.45, 1.4, 1.0), (.45, 1.4, 1.0), (-.6, 3.2, -.2), (.6, 3.2, -.2), (0, 1.4, 1.35)])


def crown(m, z, r, h, n=7, y=0., k0=10):
    loft(m, [ring(0, y, q, w, n=k0) for q, w in ((z, r), (z + h * .35, r * 1.08))], False, False, True)
    for k in range(n):
        a = 2 * pi * k / n - pi / 2
        c, s = cos(a), sin(a)
        hull(m, [(r * 1.02 * cos(a + d), y + r * 1.02 * sin(a + d), z + h * .3) for d in (-.3, .3)] +
             [(r * .75 * c, y + r * .75 * s, z + h * .3), (r * 1.25 * c, y + r * 1.25 * s, z + h)])


def thorn_crown(m, base, d, r, h, n=5, k=5, w=.2):
    """Sceptre head: thorn branches that open like a crown round a stone bud."""
    base, d = Vector(base), Vector(d).normalized()
    u = d.cross(Vector((0, 1, 0))).normalized()
    v = d.cross(u)
    for i in range(n):
        g = 2 * pi * (i + .25) / n
        o = u * cos(g) + v * sin(g)
        P = [base, base + o * r * .8 + d * h * .22, base + o * r + d * h * .55, base + o * r * .62 + d * h]
        tube(m, P, [w, w, w * .8, .02], k, False)
        hull(m, [P[2] - d * w * 1.4, P[2] + d * w * 1.4, P[2] + v.cross(o) * .01 + o.cross(d) * w,
                 P[2] + o * r * .55 + d * h * .16])


def king_head():
    ball('krol', (0, -.25, 13.0), (.95, 1.05, 1.2), 8, 5)
    hull('krol', [(-.75, -.8, 12.7), (.75, -.8, 12.7), (-.5, -1.35, 12.3), (.5, -1.35, 12.3), (0, -1.5, 10.6)])   # beard
    hull('krol', [(-.2, -1.1, 13.25), (.2, -1.1, 13.25), (0, -1.65, 12.75), (0, -1.0, 12.7)])                    # nose
    hull('krol', [(-.8, -.95, 13.3), (.8, -.95, 13.3), (0, -1.45, 13.35), (0, -1.1, 13.7)])                      # brow
    for q in (-1, 1):
        mesh('kamien', [(q * .26, -1.27, 13.05), (q * .56, -1.1, 13.0), (q * .54, -1.1, 13.18), (q * .28, -1.27, 13.2)],
             [(0, 1, 2, 3)])
    crown('krol', 13.7, 1.0, 1.9, 6, -.22, 6)


def king(kind):
    """Stone king about 13.8 high on a 1.4 base, facing -Y: a shield, b sceptre at his side, c broken at the waist."""
    box('kamien', -3.4, 3.4, -2.7, 2.6, -2.6, 0, .96, skip='bk')
    box('kamien', -3.1, 3.1, -2.4, 2.4, 0, 1.4, .94, skip='bk')
    rows = [(1.4, 2.6, 2.0, .1), (4.5, 2.05, 1.55, .08), (7.6, 1.8, 1.3, .04), (9.6, 2.1, 1.35, .0),
            (10.9, 2.35, 1.25, 0), (11.5, 1.5, .95, 0), (11.8, .7, .6, 0)]
    if kind == 'c':
        rr = random.Random(9)
        L = [folds(z, a, b, f, 12, 4, ph=.6) for z, a, b, f in lerp_rows(rows, (1.4, 4.2, 7.0))]
        L.append([(x * .97, y * .97, 7.6 + .55 * x + rr.uniform(-.6, .9)) for x, y, z in L[-1]])
        L.append([(x * .5, y * .5, 7.5 + .3 * x) for x, y, z in L[2]])
        loft('krol', L)
        hull('krol', [(1.4, 1.9, 1.5), (2.9, 1.3, 1.5), (2.75, -.5, 1.5), (2.5, .2, 8.6), (1.7, 1.2, 8.2)])
        hull('krol', [(-1.4, 1.9, 1.5), (-2.9, 1.3, 1.5), (-2.75, -.5, 1.5), (-2.3, .4, 5.6), (-1.6, 1.2, 6.2)])
        with at(T(-3.1, -4.6, -.9), R(35, 'Z'), R(104, 'X'), R(24, 'Y'), T(0, 0, -13)):     # his head on the floor
            king_head()
        for x, y, z, q in ((2.2, -4.2, -2.6, 1.7), (4.6, -3.4, -2.6, 1.0), (.2, -4.4, -2.6, .8), (-1.6, -2.0, 1.3, .8)):
            hull('krol', [(x + q * rr.uniform(-1, 1), y + q * rr.uniform(-.8, .8), z + q * rr.uniform(0, 1.4))
                          for _ in range(8)])
        return
    loft('krol', [folds(z, a, b, f, 12, 4, ph=.6) for z, a, b, f in lerp_rows(rows, (1.4, 4.2, 7.4, 9.8, 10.9, 11.8))])
    for q in (-1, 1):                                                       # mantle, arms, hands
        hull('krol', [(q * 1.4, -1.15, 11.4), (q * 2.8, -.5, 10.8), (q * 1.2, .9, 11.6), (q * 3.0, 1.3, 1.5),
                      (q * 1.9, 1.9, 1.5), (q * 2.85, -.5, 1.5)])
        sc = kind == 'b' and q > 0
        ha = (2.75, -2.3, 7.6) if sc else (-.35, -1.75, 8.7) if kind == 'b' else (q * .95, -2.0, 7.7)
        tube('krol', [(q * 2.35, -.2, 10.6), (q * 2.85, -.9, 7.8), ha], [.8, .74, .5], 5)
        ball('krol', (ha[0], ha[1] - .1, ha[2]), (.55, .5, .55), 5, 3)
    king_head()
    if kind == 'a':
        with at(T(0, -2.35, 5.1), R(-5, 'X')):
            prism('kamien', [(-1.9, 2.4), (-1.75, -.6), (0, -3.3), (1.75, -.6), (1.9, 2.4)], -.3, .15)
            with at(T(0, 0, .35)):
                herb_s(1.35, -.3, 'krol', t=.08)
    else:
        a, b = Vector((2.1, -2.5, 1.4)), Vector((3.35, -2.3, 11.4))
        tube('krol', [a, b], [.2, .18], 5)
        thorn_crown('krol', b, b - a, .85, 2.1, 4, 3, .17)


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
    n = max(1, round(d[-1] / (L * .8)))

    def q(t):
        for i in range(len(P) - 1):
            if t <= d[i + 1] or i == len(P) - 2:
                return P[i].lerp(P[i + 1], (t - d[i]) / (d[i + 1] - d[i]))
    for i in range(n):
        t = d[-1] * (i + .5) / n
        link(m, q(t), q(min(t + .2, d[-1])) - q(max(t - .2, 0)), pi / 2 * (i % 2) + .25, L, w, th)


def effigy(L, big=False):
    """Recumbent knight along X (head at +X), lying on z = 0, about L long."""
    n = 8
    with at(Matrix.Scale(L / 10, 4)):
        box('kamien', 3.3, 5.0, -1.2, 1.2, 0, .55, .85, skip='b')
        el = lambda x, rx, ry, z0: [(x, rx * cos(a), z0 + ry * sin(a)) for a in [2 * pi * (i + .5) / n for i in range(n)]]
        loft('krol', [el(-3.4, .85, .5, .55), el(-1.4, 1.0, .65, .65), el(.6, .95, .75, .75),
                      el(1.9, 1.45, .95, .85), el(2.8, 1.3, .8, .85), el(3.15, .5, .5, .85)], True, False, False)
        for q in (-1, 1):
            hull('krol', [(2.0, q * 1.0, .4), (3.1, q * 1.0, .4), (2.1, q * 2.0, .5), (3.0, q * 1.9, .5),
                          (2.1, q * 1.7, 1.4), (3.0, q * 1.5, 1.5), (2.5, q * 1.0, 1.7)])
            tube('krol', [(2.3, q * 1.6, .8), (1.0, q * 1.75, .85), (.7, q * .45, 1.6)], [.4, .36, .3], 4)
            hull('krol', [(-3.3, q * .1, .1), (-3.3, q * .85, .1), (-4.3, q * .15, .1), (-4.3, q * .8, .1),
                          (-3.4, q * .4, 1.1), (-4.25, q * .3, 1.75), (-4.25, q * .65, 1.75)])
        loft('krol', [el(3.1, .72, .72, 1.05), el(3.6, .88, .88, 1.1), el(4.3, .84, .84, 1.1), el(4.75, .45, .45, 1.1)],
             False, False, True)                                            # great helm with an eye slit
        box('cien' if big else 'kamien', 3.8, 4.06, -.55, .55, 1.6, 2.02, skip='b')
        if big:
            for q in (-1, 1):
                hull('krol', [(4.0, q * .7, 1.3), (4.4, q * .7, 1.3), (4.2, q * .6, 1.0), (5.0, q * 1.9, 1.7)])
        with at(T(-.4, 0, 1.55), R(90, 'Z'), R(-94, 'X')):
            prism('kamien', [(-1.05, 1.5), (-1.0, -.3), (0, -2.0), (1.0, -.3), (1.05, 1.5)], -.22, .1)
            with at(T(0, 0, .2)):
                herb_s(.75, -.22, 'krol', t=.05)


def chest(L, W, H, bays, hollow=False):
    x, y = L / 2, W / 2
    box('kamien', -x - .7, x + .7, -y - .7, y + .7, 0, H * .16, skip='bk')
    if hollow:                                                              # four walls and a black, empty inside
        for q in (-1, 1):
            box('kamien', *sorted((q * x, q * (x - .8))), -y, y, H * .16, H, skip='b')
            box('kamien', -x + .8, x - .8, *sorted((q * y, q * (y - .8))), H * .16, H, skip='blr')
        mesh('cien', [(-x, -y, .7), (x, -y, .7), (x, y, .7), (-x, y, .7)], [(0, 1, 2, 3)])
        for q in (-1, 1):
            box('kamien', -x - .35, x + .35, *sorted((q * (y + .35), q * (y - .1))), H * .84, H + .02)
    else:
        box('kamien', -x, x, -y, y, H * .16, H * .84, skip='btk')
        box('kamien', -x - .35, x + .35, -y - .35, y + .35, H * .84, H, skip='k')
    st = L / bays
    for k in range(bays + 1):
        c = max(-x + .3, min(x - .3, -x + st * k))
        box('kamien', c - .3, c + .3, -y - .3, -y, H * .16, H * .84, skip='btk')
    for k in range(bays):
        h = st / 2 - .3
        c = -x + st * (k + .5)
        for q in (-1, 1):                                                   # the arch heads as two corner spandrels
            mesh('kamien', [(c + q * h, -y - .22, H * .46), (c + q * h, -y - .22, H * .84), (c, -y - .22, H * .84),
                            (c + q * h * .62, -y - .22, H * .68), (c + q * h, -y, H * .46), (c, -y, H * .84),
                            (c + q * h * .62, -y, H * .68)], [(0, 1, 2, 3), (0, 3, 6, 4), (3, 2, 5, 6)])


def rycerz():
    chest(12, 5.2, 4.2, 4)
    with at(T(0, 0, 4.2)):
        box('kamien', -6.5, 6.5, -3.0, 3.0, 0, .55, .96, skip='b')
        with at(T(0, 0, .55)):
            effigy(10.8)


def otwarty():
    """A knight's tomb that stands open and empty: the lid has slid off and leans on the rim, head up, feet on the floor."""
    chest(12, 5.2, 4.2, 4, True)
    with at(T(-2.2, -3.9, 2.55), R(-9, 'Z'), R(90, 'Z'), R(-22.5, 'Y')):
        box('kamien', -5.9, 5.9, -2.7, 2.7, -.3, .3, .97)
        with at(T(0, 0, .3)):
            effigy(9.6)
    rr = random.Random(6)
    for x, y, q in ((3.2, -6.2, .8), (4.6, -7.4, .5), (2.4, -4.4, .6), (-6.6, -6.4, .6)):
        hull('kamien', [(x + q * rr.uniform(-1, 1), y + q * rr.uniform(-1, 1), q * rr.uniform(-.1, 1.2)) for _ in range(7)])


def ciernie():
    """Black stone-hard brambles that broke the wall: up over the recess and the balustrade to the king (r 87.6)."""
    vines = [([(-11, -2.6, 0), (-10.4, -1.2, 4.5), (-11.8, -.8, 9), (-9.4, -1.7, 13.6), (-7.2, -1.6, 17.9), (-3.4, 3, 18.2),
               (-3.0, 9.4, 21), (-3.9, 11, 27), (-1.6, 10.6, 31)], .62),
             ([(-8.6, -2.6, 0), (-9.6, -.9, 5), (-6.8, -.9, 10.2), (-1.6, -1.0, 12.6), (3.8, -1.7, 14.6), (8.2, -1.5, 17.8),
               (12.6, -1.4, 16.4)], .5),
             ([(9.8, -2.2, 0), (10.6, -.9, 5.6), (8.6, -1.0, 11.2), (10.8, -1.6, 15.2), (7.0, -1.5, 18.2), (4.6, 5, 17.5),
               (4.3, 10.6, 24), (3.2, 10.4, 30)], .5)]
    for P, w in vines:
        n = len(P)
        tube('ciern', P, [w * (1 - .8 * i / (n - 1)) for i in range(n)], 4, False)
        P = [Vector(p) for p in P]
        for i in range(n - 1):
            for t, q in ((.3, 1), (.75, -1)):
                c, d = P[i].lerp(P[i + 1], t), (P[i + 1] - P[i]).normalized()
                o = Vector((q * .8, -.6, .35)).normalized()
                r = w * (1 - .75 * i / n)
                mesh('ciern', [c - d * r * .9, c + d * r * .9, c + o.cross(d) * r * .7, c + o * (1.0 + r * 1.8)],
                     [(0, 1, 3), (1, 2, 3), (2, 0, 3)])


def straznik():
    """Sarcophagus of a Crypt Guardian: twice the knights' bulk, chained shut; the lid already shifted."""
    chest(17.5, 8.4, 6.2, 5)
    box('blask', -8.4, 8.4, -3.9, 3.9, 6.2, 6.5, skip='bt')
    with at(T(.35, .25, 6.5), R(2.2, 'Z')):
        box('kamien', -9.3, 9.3, -4.7, 4.7, 0, .95, .97)
        with at(T(0, 0, .95)):
            effigy(16.4, True)
    for sx in (-1, 1):                                                      # corner posts with thorn spikes, iron rings
        for sy in (-1, 1):
            with at(T(sx * 9.6, sy * 4.9, 0)):
                box('kamien', -1.0, 1.0, -1.0, 1.0, 0, 8.6, .86, skip='bt')
                box('kamien', -1.15, 1.15, -1.15, 1.15, 8.6, 9.2)
                hull('kamien', [(a, b, 9.2) for a in (-.8, .8) for b in (-.8, .8)] + [(0, 0, 11.6)])
            if sy < 0:
                box('zelazo', sx * 9.6 - .7, sx * 9.6 + .7, -6.2, -5.8, 4.4, 5.8, skip='k')
                link('zelazo', (sx * 9.6, -6.6, 4.4), (0, 0, 1), pi / 2, 2.8, 2.3, .28)
    for x, z in ((-5.0, 9.0), (3.4, 9.9)):                                  # two chains across the lid
        chain('zelazo', [(x, -5.3, .6), (x, -5.4, 7.2), (x, -3.2, 8.4), (x, -1.4, z), (x, 1.4, z), (x, 3.2, 8.4)],
              3.2, 1.9, .27)
    for sx in (-1, 1):                                                      # the broken ends reach for the arena
        chain('zelazo', [(sx * 9.6, -6.8, 3.2), (sx * 8.8, -7.2, .5), (sx * 6.4, -7.4, .34), (sx * 3.0, -7.0, .34)],
              3.0, 1.8, .27)


# ---- the apse
def podest():
    """Four steps (half-round, r 27..18 round the apse's centre) and the dais top at 4.1; cracked in the middle."""
    n = 20
    for k, r in enumerate((27.0, 24.0, 21.0, 18.0)):
        z0, z1 = k * 1.0, (k + 1) * 1.0 + (.1 if k == 3 else 0)
        arc = [(-r, 28)] + [(-r * cos(pi * i / n), -r * sin(pi * i / n)) for i in range(n + 1)] + [(r, 28)]
        low = [(x, y, z0) for x, y in arc]
        lip = [(x * (1 + .25 / r), y * (1 + .25 / r) if y < 0 else y, z1 - .28) for x, y in arc]
        lp2 = [(p[0], p[1], z1) for p in lip]
        m = 'kamien_c' if k % 2 else 'kamien'
        loft(m, [low, [(x, y, z1 - .28) for x, y in arc]], False, False, False, False)
        loft('kamien_j', [[(x, y, z1 - .28) for x, y in arc], lip, lp2], False, False, False, False)
        ri = r - 3.4
        inn = [(-ri, 28, z1)] + [(-ri * cos(pi * i / n), -ri * sin(pi * i / n), z1) for i in range(n + 1)] + \
              [(ri, 28, z1)]
        loft('kamien_c' if k < 3 else 'mozaika_c', [lp2, inn], False, False, False, False)
        if k == 3:
            mesh('kamien_c', inn, [tuple(range(len(inn)))])
    with at(T(ST[0], ST[1] - AY, DZ)):
        cokol()
    rr = random.Random(5)
    # the fallen half of the lid, sliding down the steps on the west side
    with at(T(-14.5, 93.2 - AY, 3.7), R(38, 'Z'), R(-21, 'X'), R(5, 'Y')):
        coped('marmur', 6.4, -6.4, 33, -1)
    for k in range(10):                                                     # blocks that prop up the raised broken ends
        x, y, q = (1 if k % 2 else -1) * (2.6 + 1.5 * (k // 4)), 107.5 - AY + (-4.2, -1.4, 1.4, 4.2)[(k // 2) % 4], 1.5
        hull('marmur_c', [(x + q * rr.uniform(-1.1, 1.1), y + q * rr.uniform(-1, 1), 4.1 + q * rr.uniform(-.1, 1.0))
                          for _ in range(7)])
    # rubble thrown out by the bursting tomb, on the steps
    for k in range(14):
        s = 1 if k % 2 else -1
        a = rr.uniform(.1, .55) * s
        r = rr.uniform(15, 30)
        z = 4.1 if r < 18 else 3 if r < 21 else 2 if r < 24 else 1 if r < 27 else 0
        q = rr.uniform(.4, 1.25)
        hull('marmur_c', [(r * sin(a) + q * rr.uniform(-1, 1), -r * cos(a) + q * rr.uniform(-1, 1),
                           z + q * rr.uniform(-.1, 1.1)) for _ in range(7)])


def luk_absydy():
    """The great arch before the apse: three stepped orders, arms of Vael crowned at the top, ravens on the imposts."""
    arch_ring('kamien_j', 19.4, 27, 51.0, 1.5, 0, 4.5, 7, foot=0, alt='kamien')
    arch_ring('kamien', 20.9, 27, 52.9, 1.5, -1.4, 3, 7, foot=0, alt='kamien_c')
    arch_ring('kamien_j', 22.4, 27, 54.8, .8, -2.2, 1, 7, foot=22)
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
    n = 14
    prism('kamien_c', [(r * cos(2 * pi * i / n), r * sin(2 * pi * i / n)) for i in range(n)], 0, d)


def absyda_zebro():
    """Slim shaft and rib of the apse; origin on the wall (r 29 round the apse's centre), +Y = out."""
    loft('kamien', [ring(0, 0, z, r, n=6) for z, r in ((0, 1.6), (6.0, 1.5), (6.8, .85), (35, .75))], False, False, False)
    loft('kamien_j', [ring(0, 0, z, r, n=6) for z, r in ((34.8, .8), (36.6, 1.7), (37.4, 1.7))], False, False, True)
    rs = []
    for k in range(7):
        t = k / 6 * pi / 2
        r, z = 9.5 + 19.5 * cos(t), 37 + 21 * sin(t)
        rs.append([(x, r - 29 + dy, z + dz) for x, dy, dz in
                   ((-.7, cos(t) * 1.2, sin(t) * 1.2), (-.7, 0, 0), (0, -cos(t) * .8, -sin(t) * .8), (.7, 0, 0),
                    (.7, cos(t) * 1.2, sin(t) * 1.2))])
    loft('kamien_j', rs, False, False, False, closed=False)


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
                    herb_s(1.15, 0, 'srebro', t=.15)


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


def sarkofag():
    sarkofag_l()
    sarkofag_p()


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


SHAFT = Vector((3.5, -7.6, 0)), Vector((8.4, -5.2, 30.0))     # the sceptre: beside her, 9.3 degrees off the vertical


def posag():
    """The young queen, 35 high (body up to the neck at 30): gown, open mantle, one hand at her heart, in the other a
    stone sceptre that stands beside her and opens over her shoulder into a crown of thorns."""
    rows = [(0, 7.0, 5.6, .085), (3, 6.0, 4.9, .085), (10, 4.7, 3.9, .07), (17.5, 3.75, 2.95, .035),
            (21.3, 2.3, 1.9, .012), (24.6, 3.0, 2.45, 0), (26.8, 3.3, 2.0, 0), (28.2, 2.5, 1.65, 0),
            (28.8, 1.15, 1.1, 0), (31.2, .92, .98, 0)]
    zs = (0, 3, 7, 12, 17, 21.3, 23, 24.8, 26.8, 28.1, 28.9, 31.2)
    loft('marmur', [folds(z, a, b, f, 32, 8, ph=.4) for z, a, b, f in lerp_rows(rows, zs)], True, False, False)
    loft('marmur_c', [folds(z, a, b, 0, 14, 1) for z, a, b in ((20.4, 2.7, 2.25), (21.0, 2.8, 2.35), (21.9, 2.5, 2.1))],
         True, False, False)
    hull('marmur_c', [(-.5, -2.2, 21), (.5, -2.2, 21), (-.75, -4.35, 9.5), (.75, -4.35, 9.5), (0, -4.6, 8.3),
                      (-.5, -1.9, 21), (.5, -1.9, 21), (0, -3.9, 9)])
    # mantle: an open shell round the back, flaring to the floor, its front edges framing the gown
    mr = [(0, 9.6, 7.4, .07), (5, 8.2, 6.4, .075), (13, 6.5, 5.1, .06), (21, 5.0, 3.9, .035), (25.5, 4.55, 3.1, .01),
          (27.6, 3.9, 2.4, 0), (28.9, 2.3, 1.75, 0)]
    out = []
    N = 26
    for z, a, b, f in lerp_rows(mr, (0, 4, 9.5, 16, 22, 25.5, 27.6, 28.9)):
        ro, ri = [], []
        open_ = 62 - 14 * min(1, z / 24)                                     # half-angle left open in front
        for i in range(N + 1):
            g = math.radians(-90 + open_ + (360 - 2 * open_) * i / N)
            k = 1 + f * 1.15 * cos(9 * g + .9)
            ro.append((a * k * cos(g), b * k * sin(g) + .3, z))
            if i in (0, 1, 3, 13, N - 3, N - 1, N):                          # the lining is hardly seen
                ri.append((a * k * .93 * cos(g), b * k * .92 * sin(g) + .3, z))
        out.append(ro + list(reversed(ri)))
    loft('marmur_c', out, True, False, True)
    for q in (-1, 1):                                                       # a rolled hem along the front edges
        pts = [r[N] if q > 0 else r[0] for r in out]
        tube('marmur', pts, [.44] * len(pts), 4)
    p0, p1 = SHAFT
    d = (p1 - p0).normalized()
    grip = p0.lerp(p1, .69)
    # arms: puffed shoulder, sleeve, forearm, wide hanging cuff
    for q, path in ((1, [(3.7, -.1, 26.6), (5.3, -.7, 23.9), (6.3, -1.9, 21.4), (6.75, -3.9, 20.7),
                         (grip.x + .15, grip.y + .7, grip.z)]),
                    (-1, [(-3.7, -.1, 26.6), (-4.8, -.7, 23.8), (-4.9, -1.7, 21.3), (-3.2, -3.0, 22.3), (-1.7, -3.1, 23.5)])):
        ball('marmur', (q * 3.55, -.1, 26.6), (1.5, 1.5, 1.55), 8, 5)
        tube('marmur', path, [1.35, 1.25, 1.12, .82, .52], 8)
        cuff = []
        P = [Vector(p) for p in path]
        for k in range(4):
            t = k / 3
            c = P[2].lerp(P[3], t * 1.25) + Vector((0, 0, -.1))
            drop = 1.4 + 5.0 * sin(pi * min(1, .3 + .6 * t))
            w = (P[3] - P[2]).normalized().cross(Vector((0, 0, 1))).normalized() * .62
            cuff.append([c + w * 1.1 + Vector((0, 0, .5)), c - w * 1.1 + Vector((0, 0, .5)),
                         c - w * .7 + Vector((0, 0, -drop * .6)), c + Vector((0, 0, -drop)),
                         c + w * .7 + Vector((0, 0, -drop * .6))])
        loft('marmur_c', cuff, False)
    # the right hand (viewer's right) holds the sceptre: palm behind, four fingers and a thumb round it
    ball('marmur', grip + Vector((.25, .5, 0)), (.62, .55, .85), 7, 5)
    for f in range(4):
        c = grip + d * (.62 - .42 * f)
        tube('marmur', [c + Vector((.62, .35, 0)), c + Vector((.62, -.4, 0)), c + Vector((-.1, -.72, 0)),
                        c + Vector((-.6, -.2, 0))], [.22, .24, .23, .15], 4)
    # the left hand lies on her heart
    ball('marmur', (-1.15, -3.05, 23.95), (.78, .32, .62), 7, 5)
    for f in range(4):
        tube('marmur', [(-.75, -3.1, 24.35 - .3 * f), (.0, -2.98, 24.6 - .32 * f), (.62 - .1 * abs(f - 1), -2.62, 24.7 - .34 * f)],
             [.2, .19, .1], 4)
    # the sceptre: a plain stone staff, a foot, a collar, a crown of thorns about 4.5 high
    tube('marmur_c', [p0, p1], [.46, .4], 7)
    tube('marmur_c', [p0, p0 + d * 1.0], [.8, .6], 7, False)
    for t in (.93, 1.0):
        p = p0.lerp(p1, t)
        tube('marmur', [p - d * .3, p + d * .3], [.75, .8], 7, False)
    ball('marmur_c', p1 + d * 1.0, (.72, .72, .9), 7, 5)
    thorn_crown('marmur', p1 + d * .2, d, 2.0, 4.6, 7, 4, .34)
    with at(T(0, -2.42, 25.7), R(-6, 'X')):                                 # necklace with the arms
        herb_s(.8, 0, 'srebro', t=.2)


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
            ball('marmur', (0, 0, 0), (.47, .34, .33), 8, 5)
            tube('marmur_c', [(-.46, -.12, -.02), (-.25, -.31, -.12), (0, -.36, -.16), (.25, -.31, -.12), (.46, -.12, -.02)],
                 [.03, .055, .06, .055, .03], 3)
        tube('marmur_c', [(HEAD.x + s * .32, HEAD.y - 2.16, HEAD.z + .95), (HEAD.x + s * .8, HEAD.y - 2.06, HEAD.z + 1.13),
                          (HEAD.x + s * 1.35, HEAD.y - 1.62, HEAD.z + .98)], [.05, .08, .03], 3)
    tube('marmur_c', [(HEAD.x + x, HEAD.y - 2.30 - d, HEAD.z - 1.15 + e) for x, d, e in
                      ((-.55, -.22, .03), (-.28, .0, -.02), (0, .06, .02), (.28, .0, -.02), (.55, -.22, .03))],
         [.02, .05, .055, .05, .02], 3)
    # --- hair: a parted cap set back from the brow, waves down over the shoulders
    cap = []
    for j in range(8):
        t = pi * (.02 + .66 * j / 7)
        rg = []
        for i in range(20):
            a = 2 * pi * i / 20
            w = 1 + .025 * cos(10 * a) * sin(t) - .05 * g(math.remainder(a + pi / 2, 2 * pi), 0, .18) * (1 if t < 1.4 else 0)
            rg.append((HEAD.x + 2.22 * w * sin(t) * cos(a), HEAD.y + .62 + 2.45 * w * sin(t) * sin(a),
                       HEAD.z + .45 + 2.75 * w * cos(t)))
        cap.append(rg)
    loft('marmur_c', list(reversed(cap)))
    for s in (-1, 1):
        for k, (dx, dy, end) in enumerate(((0, 0, 21.8), (.55, .5, 23.4), (.75, 1.15, 25.0))):
            p = []
            for i in range(7):
                t = i / 6
                z = HEAD.z + 1.0 - (HEAD.z + 1.0 - end) * t
                x = s * (1.95 + dx * .6 + .75 * sin(min(1, t * 1.8) * pi / 2) + .16 * sin(t * 9 + k))
                y = HEAD.y - .35 + dy - (1.75 if k == 0 else 1.2) * max(0, sin(min(1, max(0, t - .1) * 1.5) * pi / 2)) + \
                    .12 * cos(t * 11 + k)
                p.append((x, y, z))
            tube('marmur_c', p, [.5, .64, .64, .6, .54, .4, .08], 5)
    # --- the crown: a silver band, seven branches with side thorns; the one at the crack is snapped off
    cy = HEAD.y + .35
    N = 18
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
            tube('srebro', P[:3], [.46, .42, .38], 4, False)
            continue
        tube('srebro', P, [.46, .4, .3, .03], 4, False)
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
    ball('blask', (HEAD.x + .12, HEAD.y + .1, HEAD.z + .15), (1.42, 1.62, 1.9), 8, 6)     # cold light in the crack


def mgla():
    """Cold mist (transparent): two twisting veils climbing out of the break, thin banks spilling down the steps."""
    for h, w, ph, nr in ((21, 2.7, 0., 9), (13, 2.5, 2.6, 7)):
        rings = []
        for i in range(nr):
            t = i / (nr - 1)
            a = ph + t * 3.4
            cx, cy = (.6 + 2.6 * t) * cos(a) * (1 - .3 * t), (.5 + 1.5 * t) * sin(a) - .3
            q = w * (.55 + 1.1 * sin(pi * min(1, t * 1.25 + .12))) * (1 - t) ** .55 + .03
            b = a * .8 + .5
            rings.append([(cx + q * cos(g) * cos(b) - q * .3 * sin(g) * sin(b),
                           cy + (q * cos(g) * sin(b) + q * .3 * sin(g) * cos(b)) * .7, 2 + h * t)
                          for g in [2 * pi * m / 7 for m in range(7)]])
        loft('mgla', rings, True, False, False)
    rr = random.Random(21)
    for x, y, z, a, b, c in ((-9, -7.4, .5, 7.5, 2.4, .8), (9, -7.4, .5, 8, 2.4, .8), (3, -13, -.7, 11, 2.6, .7),
                             (-3, -18.5, -1.9, 12, 3.0, .6), (4, -26, -3.7, 14, 4.4, .5)):
        n = 10
        wob = [1 + rr.uniform(-.14, .14) for _ in range(n)]
        lay = [[(x + a * f * wob[i] * cos(2 * pi * i / n), y + b * f * wob[i] * sin(2 * pi * i / n), z + c * q)
                for i in range(n)] for f, q in ((1, 0), (.6, .85))]
        loft('mgla', lay, True, False, True)
    with at(T(0, -107.5, -DZ)):
        snop()


def snop():
    """Moonbeam: two nested open cones from the oculus down over the statue to the broken tomb."""
    n = 14
    for k in (1.0, .62):
        a = [(6.2 * k * cos(2 * pi * i / n), 110 + 5.2 * k * sin(2 * pi * i / n), 60) for i in range(n)]
        b = [(13.5 * k * cos(2 * pi * i / n), 117.5 + 12 * k * sin(2 * pi * i / n), 5) for i in range(n)]
        loft('snop', [a, b], True, False, False)


def swiece():
    """A row of six burnt-down candles: 4.4 x 2 studs, up to 2.6 high, in a puddle of wax."""
    rr = random.Random(77)
    mesh('wosk', [(2.4 * cos(2 * pi * i / 6) * rr.uniform(.85, 1.1), 1.0 * sin(2 * pi * i / 6), .06) for i in range(6)],
         [tuple(range(6))])
    for x, y, h, r in ((-1.85, .1, 1.0, .33), (-1.05, .4, 1.9, .3), (-.45, -.4, 1.2, .36), (.2, .4, 2.5, .33),
                       (.95, -.35, .75, .38), (1.65, .2, 1.6, .32)):
        loft('wosk', [ring(x, y, z, q, n=4) for z, q in ((0, r * 1.35), (h, r))], False, False, True)
        f = .19
        mesh('plomien', [(x, y, h + .02)] + [(x + f * cos(2 * pi * i / 3), y + f * sin(2 * pi * i / 3), h + .34)
                                            for i in range(3)] + [(x, y, h + 1.1)],
             [(0, 1 + (i + 1) % 3, 1 + i) for i in range(3)] + [(4, 1 + i, 1 + (i + 1) % 3) for i in range(3)])


def choragiew():
    """Torn banner of Vael, 5.4 x 21, hanging flat against a pier (origin = the rod)."""
    tube('kamien_j', [(-3.5, 0, 0), (3.5, 0, 0)], .2, 4, False)
    tears = [19.5, 17.2, 20.8, 18.4, 21.0, 16.6, 19.2]
    P = [((i / 6 - .5) * 5.4, -.25 + .3 * sin(i / 6 * 7 + j * 1.6) * (j / 4), -tears[i] * j / 4)
         for j in range(5) for i in range(7)]
    f = [(j * 7 + i, j * 7 + i + 1, j * 7 + i + 8, j * 7 + i + 7) for j in range(4) for i in range(6)]
    mesh('tkanina', P, f, True)
    with at(T(0, -.42, -6.2)):
        herb_s(2.0, 0, 'kamien_j', t=.05)


def portal():
    """The way in: a pointed gate with a raven over it, in the south wall (y -99), facing north."""
    arch_ring('kamien_j', 8, 9, 19, 1.4, 0, 3, 4, foot=0, alt='kamien')
    arch_ring('kamien_c', 9.4, 9, 20.7, 1.2, -1, 2, 4, foot=0)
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
    for z in (0, 8, 16, 24, 30, 36, 66):
        rows.append([])
        for i in range(n + 1):
            a = lim + (2 * pi - 2 * lim) * i / n
            r = 106 + 1.6 * nz(a * 6, z * .12, 1) - max(0, min(z, 36) - 26) ** 1.5 * .06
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
    # dome, lifted smoothly to 61 over the way to the great arch (proposal for the terrain)
    sm = lambda v: (lambda t: t * t * (3 - 2 * t))(max(0, min(1, v)))
    rr = [0, 12, 24, 36, 44, 50, 56, 62, 68, 74, 80, 86, 92, 100, 107]
    P = []
    m = 96
    for r in rr:
        for i in range(m):
            a = 2 * pi * i / m
            x, y = r * sin(a), r * cos(a)
            z = dome(r) + (.9 * nz(a * 5, r * .06, 4) if r > 14 else 0) + 1.2
            P.append((x, y, z + max(0, 61 - z) * sm((y - 44) / 26) * sm((44 - abs(x)) / 16)))
    mesh('t_kopula', P, [(j * m + i, j * m + (i + 1) % m, (j + 1) * m + (i + 1) % m, (j + 1) * m + i)
                         for j in range(len(rr) - 1) for i in range(m)], True)
    out = [(-48, 40), (-29.5, 40), (-29.5, 34), (-23, 28)] + pointed(23, 28, 54.5, 9)[1:-1] + \
          [(23, 28), (29.5, 34), (29.5, 40), (48, 40), (48, 66), (-48, 66)]
    mesh('t_kopula', [(x, 88.5, z) for x, z in out], [tuple(range(len(out)))])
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
    pr = [(30, 34), (27.5, 46), (22, 54), (14.5, 59), (9.5, 60.5)]             # vault between the great arch and the apse
    pr = [(-x, z) for x, z in pr] + pr[::-1]
    loft('t_sciana', [[(x, y, z) for x, z in pr] for y in (88.6, AY + .5)], False, False, False, closed=False)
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
    two = {'kamien_c': 'kamien'}
    obj('posadzka', posadzka, [(0, 0, 0, 90 * k) for k in range(4)])
    obj('medalion', medalion, remap={'mozaika_c': 'mozaika_b'})
    obj('filar', filar, [out(p, R_PIER) for p in RIBS])
    obj('zwornik', zwornik)
    obj('wneka', wneka, [out(p, 0) for p in BAYS])
    # bays that differ: 48 and -136 lost their balustrade, -48 and 92 their king, 70 and -92 an open tomb, -70 brambles
    lost, headless, opened = (48, -136), (-48, 92), (70, -92)
    obj('galeria', galeria, [out(p, R_FACE) for p in BAYS if p not in lost])
    obj('galeria_zawalona', lambda: galeria(True), [out(p, R_FACE) for p in lost])
    ka = [p for p in (26, -26, 70, 114, -114, 136) if p not in headless]
    obj('krol_tarcza', lambda: king('a'), [out(p, 99.4, 16.6) for p in ka])
    obj('krol_berlo', lambda: king('b'), [out(p, 99.4, 16.6) for p in BAYS if p not in ka and p not in headless])
    obj('krol_rozbity', lambda: king('c'), [out(p, 99.4, 16.6) for p in headless])
    obj('sarkofag_rycerza', rycerz, [out(p, 85.4) for p in BAYS if abs(p) != GUARD and p not in opened])
    obj('sarkofag_otwarty', otwarty, [out(p, 85.4) for p in opened])
    obj('sarkofag_straznika', straznik, [out(p, 83.2) for p in (GUARD, -GUARD)], remap={**two, 'kamien_j': 'kamien', 'cien': 'zelazo'})
    obj('ciernie', ciernie, [out(p, R_FACE) for p in (-70, 92, -136)])
    obj('podest', podest, [(0, AY, 0, 0)], remap={'kamien': 'kamien_j', 'mozaika_c': 'kamien_c', 'cien': 'kamien_c'})
    obj('luk_absydy', luk_absydy, [(0, 87, 0, 0)], remap={'marmur': 'srebro'})
    ap = [(29 * sin(math.radians(a)), AY + 29 * cos(math.radians(a)), 0, -a) for a in (28, -28, 60, -60, 92, -92)]
    obj('zebro_absydy', absyda_zebro, ap)
    obj('sarkofag_krolowej', sarkofag, [(0, 107.5, DZ, 0)])
    obj('posag', posag, [(ST[0], ST[1], DZ + 8.6, 0)])
    obj('posag_glowa', glowa, [(ST[0], ST[1], DZ + 8.6, 0)])
    obj('mgla', mgla, [(0, 107.5, DZ, 0)])
    c = []                                                                  # 40 rows of six candles
    for r, z, A in ((25.7, 1, (-19, -58, 19, 44, 66)), (22.7, 2, (-52, 30, 56)), (19.7, 3, (-60, 22, 46))):
        for a in A:
            g = math.radians(a)
            c.append((r * sin(g), AY - r * cos(g), z, a, 1.25 + .15 * (a % 3)))
    for q in (-1, 1):
        c += [(q * 15.5, 121, DZ, q * 60, 1.5), (q * 14.5, 101.2, DZ, q * 40, 1.4), (q * 29.5, 86.0, 0, q * 15, 1.6),
              (q * 17.6, 83.8, 0, 0, 1.5)]
        for p in (26, 48, 92):                                              # vigil lights by the knights
            c.append((*polar(q * (p - 6.4 if p != 48 else p + 6.4), 84.8), -q * p, 1.5))
        c.append((*polar(q * GUARD - q * 8.6, 82.5), -q * GUARD, 1.5))
    for p in BAYS:                                                          # one row at each king's feet
        if p not in (48, -136):
            c.append((*polar(p + 1.8, 95.6, 14), -p, 1.6))
    obj('swiece', swiece, [tuple(round(v, 3) for v in p) for p in c])
    ban = [out(p, 84.6, 24.2) for p in (15, -15, 37, -37, 81, -81)]
    obj('choragiew', choragiew, ban)
    obj('portal', portal, [(0, -99, 0, 180)])
    obj('jaskinia', tlo, tlo=True)
    obj('gracz', gracz, [(2.5, -40, .05, 0)], tlo=True)
    obj('boss', boss, tlo=True)


# game lights: (kind, x, y, z, hex, roblox range, blender watts)
LIGHTS = [
    ('Point', -20, 86, 7, '#FFB066', 26, 300), ('Point', 20, 86, 7, '#FFB066', 26, 300),
    ('Point', 0, 98, 11, '#A9C8E8', 30, 1900), ('Point', 0, 139, 34, '#8FB0E0', 40, 9000),
] + [('Point', *polar(p, 82)[:2], 19, '#FFB066', 36, 5000) for p in (48, -48, 112, -112)]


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
    spot((-11, 101, 56), (0, 122, 33), 88, float(arg('--moon', '60000')), '#C4D8F6')
    # stand-in for the preset's Ambient / OutdoorAmbient: a flat cold fill with contact shade. The terrain backdrop lets
    # the world light through (main() hides it from diffuse and shadow rays), so every surface gets it, soffits as well.
    A = bpy.data.lights.new('fill', 'AREA')
    A.energy, A.color, A.size, A.shape = float(arg('--fill', '26000')), lin('#98A0BC'), 90, 'DISK'
    o = bpy.data.objects.new('fill', A)
    o.location = (0, -10, 47)
    sc.collection.objects.link(o)
    w = bpy.data.worlds.new('w')
    sc.world = w
    w.use_nodes = True
    w.node_tree.nodes['Background'].inputs[0].default_value = (*lin(arg('--ambhex', '#949DB4')), 1)
    w.node_tree.nodes['Background'].inputs[1].default_value = float(arg('--amb', '1.5'))


SHOTS = {
    'a': ((34, 30, 12), (64, 58, 8), 28), 'b': ((-20, 28, 22), (-72, 64, 18), 26),   # odd bays
    'c': ((48, 4, 10), (82, 30, 4), 30), 'd': ((-30, -6, 20), (-86, 32, 16), 24),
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
    for o in TLO.objects:
        if 'jaskinia' in o.name:
            o.visible_shadow = o.visible_diffuse = False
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
    for k in arg('--shots', '123456'):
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
    tot = uniq = up = parts = 0
    lines = []
    for n, o in OBJ.items():
        t, c = len(o.data.polygons), len(PLACE[n])
        uniq += t
        tot += t * c
        k = len(set(q.material_index for q in o.data.polygons))
        assert k == len(o.data.materials) and (k <= 4 or c == 1), (n, [m.name for m in o.data.materials])
        up += k
        parts += k * c
        lines.append('%-22s %5d x %-3d %6d   mat %d x %-3d %4d' % (n, t, c, t * c, k, c, k * c))
    lines.append('SIATKI %d  UNIKALNE %d  W SCENIE %d  SWIECE %d' % (len(OBJ), uniq, tot, 6 * len(PLACE['swiece'])))
    lines.append('CZESCI UNIKALNE %d  CZESCI W SCENIE %d' % (up, parts))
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
