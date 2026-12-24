"""Ozdoby siedzib, zestaw mroźny v01 (world_seat_set_frost_01): 14 props that dress the rims of bare plazas and Elite
places on the Frost Peaks and at the dragons' seats. One GLB, each piece its own object `mrozne_<piece>` with its origin
at its foot; the game places every piece on its own (Data/WorldModels `pieces`).

    /tmp/bpyenv/bin/python build_frost.py --glb | --work rycerz1 dlon | --final      (as build_wild.py)
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from wspolne import *  # noqa: E402,F403
from wspolne import TAU, X, Matrix, Vector, along, at, band, beam, box, boxr, chain, curve, cyl, cyl_tip, egg, ell  # noqa: E402
from wspolne import flames, glyph, hull, lantern, lathe, lerps, loft, log, mound, mtx, prism, rad, ring, rock, rope, run, torus, tube, up  # noqa: E402

PAL = {
    'snieg': '#EEF3F8', 'lod': ('#8FC4DE', {'rough': 0.15}), 'lod2': ('#BFE2EE', {'rough': 0.15}), 'bryla': ('#74B9DC', {'rough': 0.08, 'alpha': 0.27}),
    'skala': '#6E7683', 'skala2': '#565D6A', 'k_jasny': '#A3AAB5', 'kamien': '#868D98', 'szczelina': '#20242C',
    'stal': ('#97A3B3', {'rough': 0.4, 'metal': 0.4}), 'stal2': ('#525D70', {'rough': 0.45, 'metal': 0.4}), 'metal': ('#33343C', {'rough': 0.5, 'metal': 0.5}),
    'zloto': ('#D9A93F', {'rough': 0.35, 'metal': 0.6}), 'granat': '#2C4A78', 'czerwien': '#93402F', 'plotno': '#D8CBAC',
    'drewno': '#6E4A2E', 'belki': '#4E3422', 'deski': '#8A6240', 'sloj': '#C9A574', 'lina': '#A98F66',
    'kosc': '#DCD6C6', 'kosc2': '#B4AFA6', 'zimny': ('#4FC3FF', {'emit': 1.7}), 'zimny2': ('#C6F2FF', {'emit': 2.2}), 'runa': ('#69D2FF', {'emit': 1.4}),
    'ogien': ('#FFC46A', {'emit': 2.2}), 'plomien': ('#FF7A1F', {'emit': 1.7}), 'zar': ('#FF5A14', {'emit': 1.6}),
    'jajo': '#4E6E9A', 'jajo2': '#7FA3C9', 'futro': '#7A5A41', 'futro2': '#C9BBA4', 'futro3': '#4F4038', 'skora': '#A9805A',
}


def drift(rx, ry, h, seed, c=(0, 0, 0), n=14):
    mound('snieg', rx, ry, h, seed, n, c)


def cap(c, s, seed):
    """A pad of snow lying on something."""
    ell('snieg', c, s, 8, 4, jit=0.1, seed=seed)


def icicles(pts, seed, lmin=0.7, lmax=2.0, r=0.17):
    rr = random.Random(seed)
    for x, y, z in pts:
        l = rr.uniform(lmin, lmax)
        tube('lod2', [(x, y, z + 0.15), (x + 0.03, y, z - l * 0.45), (x, y, z - l)], [r * (0.7 + l * 0.35), r * 0.55, 0], 4, seed=int(x * 9))


# ================================================================ knights
def knight(J, cape=True):
    """An armoured man from his joints J: hips, chest, neck, head direction, and (shoulder, elbow, hand), (hip, knee, foot)
    a side; he looks to -Y."""
    V = {k: ([Vector(p) for p in v] if isinstance(v[0], (tuple, list)) else Vector(v)) for k, v in J.items()}
    hips, chest, neck = V['hips'], V['chest'], V['neck']
    for s in ('L', 'R'):
        a, b_, c = V['leg' + s]
        tube('stal2', [a, a.lerp(b_, 0.5), b_], [0.42, 0.42, 0.3], 7)
        tube('stal', [b_, b_.lerp(c, 0.35), c + (b_ - c).normalized() * 0.3], [0.3, 0.38, 0.24], 7)
        d = Vector((0, -1, 0)) if abs((c - b_).normalized().z) > 0.5 else Vector((0, 0, -1))
        ell('stal', b_ + d * 0.12, (0.36, 0.36, 0.36), 6, 4)
        cyl_tip('stal', b_ + d * 0.3, b_ + d * 0.72, 0.17, 4)
        hull('stal2', [c + Vector(p) for p in ((-0.27, 0.36, -0.2), (0.27, 0.36, -0.2), (-0.3, -0.45, -0.2), (0.3, -0.45, -0.2), (0, -0.95, -0.2),
                                              (-0.22, 0.28, 0.3), (0.22, 0.28, 0.3), (-0.2, -0.3, 0.22), (0.2, -0.3, 0.22))])
        a, b_, c = V['arm' + s]
        tube('stal2', [a, b_], [0.3, 0.26], 6)
        tube('stal', [b_, b_.lerp(c, 0.4), c], [0.25, 0.32, 0.22], 6)
        ell('stal', b_, (0.32, 0.32, 0.32), 6, 4)
        ell('stal2', c, (0.3, 0.3, 0.3), 6, 4)
        o = (a - chest)
        o.z = 0
        o.normalize()
        for k, sc in enumerate((1.0, 0.8)):   # two plates on the shoulder
            ell('stal' if k == 0 else 'zloto', a + o * (0.08 + 0.12 * k) + Vector((0, 0, 0.22 - 0.24 * k)), (0.52 * sc + 0.05, 0.55 * sc + 0.05, 0.36), 8, 4)
    # body along hips -> chest
    d = (neck - hips)
    M = along(hips, neck)
    L = d.length
    loft('stal', [ring((0, 0), rx, ry, 10, 0.5, z * L) for rx, ry, z in ((0.62, 0.5, 0.05), (0.56, 0.44, 0.22), (0.76, 0.58, 0.55), (0.8, 0.58, 0.8), (0.45, 0.4, 1.0))], None, M)
    lathe('stal2', [(0.95, -0.95), (0.68, 0.0), (0.6, 0.22)], 10, M, jit=0.02)
    lathe('skora', [(0.66, 0.16), (0.7, 0.3), (0.64, 0.42)], 10, M)
    f = (M.to_3x3() @ Vector((0, 1, 0)))
    front = -1 if f.y > 0 else 1
    hull('granat', [M @ Vector((x, front * y, z)) for x, y, z in ((-0.32, 0.56, 0.1), (0.32, 0.56, 0.1), (-0.36, 0.98, -1.35), (0.36, 0.98, -1.35), (-0.32, 0.64, 0.1), (0.32, 0.64, 0.1), (0, 1.02, -1.55), (0, 0.94, -1.55))])
    # the helm: a closed one with a slit, a crest of cloth
    hd = V['head'].normalized()
    with at():
        H = along(neck + (neck - hips).normalized() * 0.02, neck + (neck - hips).normalized() + Vector((0, 0, 0.4)))
        lathe('stal2', [(0.52, -0.12), (0.4, 0.16)], 8, H)
        up_ = Vector((0, 0, 1))
        side = hd.cross(up_).normalized()
        up2 = side.cross(hd).normalized()
        B = Matrix((( side.x, -hd.x, up2.x, 0), (side.y, -hd.y, up2.y, 0), (side.z, -hd.z, up2.z, 0), (0, 0, 0, 1)))   # local -Y = where he looks
        C = Matrix.Translation(neck + (neck - hips).normalized() * 0.12) @ B
        loft('stal', [[(w * math.cos(a), h * math.sin(a) + dy, z) for a in [TAU * (i + 0.5) / 8 for i in range(8)]]
                      for w, h, dy, z in ((0.38, 0.42, 0, 0.0), (0.46, 0.52, -0.02, 0.35), (0.47, 0.53, -0.02, 0.7), (0.36, 0.42, 0.02, 1.0))] + [[(0, 0.05, 1.18)]], None, C)
        hull('szczelina', [(x, y, z) for x, y in ((-0.36, -0.36), (0.36, -0.36), (-0.2, -0.57), (0.2, -0.57)) for z in (0.52, 0.62)], C)
        hull('stal2', [(-0.07, -0.5, 0.0), (0.07, -0.5, 0.0), (0, -0.66, 0.12), (0, -0.66, 0.46), (-0.07, -0.5, 0.5), (0.07, -0.5, 0.5)], C)
        tube('czerwien', [C @ Vector(p) for p in ((0, -0.15, 1.1), (0, 0.15, 1.5), (0, 0.6, 1.35), (0, 0.85, 0.7), (0, 0.8, 0.2))], [0.12, 0.24, 0.28, 0.22, 0], 5)
    if cape:
        P = [chest + Vector((x, 0.5, 0.55)) for x in (-0.62, 0.0, 0.62)]
        Q = [hips + Vector((x, 0.85, -0.1)) for x in (-0.75, 0.0, 0.75)]
        z0 = max(0.15, hips.z - 2.2)
        R_ = [Vector((hips.x + x, hips.y + 1.25 + 0.15 * (i % 2), z0 + 0.12 * i)) for i, x in enumerate((-1.0, 0.0, 0.95))]
        loft('granat', [[p for p in r] + [p + Vector((0, 0.1, 0.03)) for p in r[::-1]] for r in (P, Q, R_)])


def ice_block(prof, top, seed, veins):
    """The clear block (its own see-through colour), hewn in a few great flat faces with a slanting head: `prof` = [(z, rx,
    ry, dx)], `top` = its crest's points; white cracks in it, crystals round its foot, snow on its shoulders."""
    rr = random.Random(seed)
    A = [0.35, 1.25, 2.15, 3.05, 4.05, 4.71 + 0.12, 5.6]   # uneven corners: no turned shape
    j = [rr.uniform(0.92, 1.1) for _ in A]
    pts = []
    for z, rx, ry, dx in prof:
        pts += [(dx + rx * j[i] * math.cos(a), ry * j[i] * math.sin(a), z) for i, a in enumerate(A)]
    hull('bryla', pts + top)
    for P in veins:   # cracks, thin white blades inside
        n = Vector((0.35, 1, 0.2)).normalized() * 0.03
        hull('snieg', [Vector(p) + n for p in P] + [Vector(p) - n for p in P])
    for k in range(9):   # opaque crystals growing at the foot
        a = TAU * k / 9 + rr.uniform(-0.2, 0.2)
        if abs(math.sin(a) + 1) < 0.16:
            continue
        x, y = prof[0][1] * 0.98 * math.cos(a), prof[0][2] * 0.98 * math.sin(a)
        h = rr.uniform(1.0, 2.9) * (0.5 if math.sin(a) < -0.4 else 1.1)
        tube('lod', [(x, y, -0.5), (x * 1.08, y * 1.08, h * 0.55), (x * 1.22, y * 1.22, h)], [0.55, 0.5, 0], 5, jit=0.15, seed=seed + k)
    drift(prof[0][1] * 1.5, prof[0][2] * 1.45, 0.5, seed + 3)


def spear(a, b_, m='drewno', pennant=None, head=1.0):
    a, b_ = Vector(a), Vector(b_)
    d = (b_ - a).normalized()
    cyl(m, a, b_, 0.1, 5)
    M = along(b_, b_ + d)
    loft('stal', [[(0.1, 0, -0.25), (0, 0.1, -0.25), (-0.1, 0, -0.25), (0, -0.1, -0.25)], [(0.27 * head, 0, 0.3 * head), (0, 0.08, 0.3 * head), (-0.27 * head, 0, 0.3 * head), (0, -0.08, 0.3 * head)],
                  [(0, 0, 1.25 * head)]], None, M)
    if pennant:
        p, q = b_ - d * 0.5, b_ - d * 1.5
        o = Vector((1.8, 0.25, -0.35))
        hull(pennant, [p, q, p + o, q + o * 0.75 + Vector((0, 0, 0.25)), p + Vector((0, 0.05, 0)), q + Vector((0, 0.05, 0)), p + o + Vector((0, 0.05, 0))])


def shield(m1, m2, r=1.35, kind='kolo'):
    """Face to local -Y, centre at the origin. `kolo`: round, a swirl of two colours; `migdal`: an almond with chevrons."""
    if kind == 'kolo':
        n = 14
        lathe(m1, [(r, -0.08), (r, 0.06), (r * 0.62, 0.2), (r * 0.3, 0.27), (0, 0.27)], n, mtx((0, 0, 0), (math.pi / 2, 0, 0)),
              paint=lambda c, nr, i: m2 if n <= i < 4 * n and ((i % n) + (i // n)) % 7 < 3 else None)
        torus('stal2', r, 0.1, mtx((0, 0, 0), (math.pi / 2, 0, 0)), n, 4)
        ell('stal', (0, -0.27, 0), (r * 0.3, 0.24, r * 0.3), 8, 4)
        for k in range(7):
            a = TAU * k / 7
            box('stal', (r * 0.82 * math.cos(a), -0.14, r * 0.82 * math.sin(a)), (0.13, 0.12, 0.13))
        return
    out = [(-0.95, 1.2), (0, 1.45), (0.95, 1.2), (1.05, 0.3), (0.7, -0.9), (0, -2.0), (-0.7, -0.9), (-1.05, 0.3)]
    prism('stal2', [(x * r, z * r) for x, z in out], 0.2)
    prism(m1, [(x * r * 0.87, z * r * 0.88) for x, z in out], 0.3)
    for z in (0.55, -0.15):
        prism(m2, [(-0.72 * r, z * r - 0.3 * r), (0, z * r + 0.12 * r), (0.72 * r, z * r - 0.3 * r), (0.72 * r, z * r - 0.02 * r), (0, z * r + 0.42 * r), (-0.72 * r, z * r - 0.02 * r)][::-1], 0.36)


def rycerz1():
    """He raises his shield, the spear drawn back; its point stands out of the ice."""
    with at((0, 0.1, 0.55)):
        knight({'hips': (0, 0.1, 2.35), 'chest': (0.05, 0.0, 3.5), 'neck': (0.05, -0.08, 4.25), 'head': (-0.1, -1, 0.12),
                'legL': [(-0.35, 0.05, 2.25), (-0.65, -0.75, 1.3), (-0.6, -0.75, 0.2)], 'legR': [(0.35, 0.15, 2.25), (0.6, 0.35, 1.2), (0.85, 1.1, 0.2)],
                'armL': [(-0.85, 0.0, 3.95), (-1.05, -0.8, 3.35), (-0.5, -1.35, 3.5)], 'armR': [(0.95, 0.05, 3.95), (1.7, 0.4, 3.75), (1.55, -0.2, 4.6)]})
        with at((-0.55, -1.6, 3.35), (rad(4), 0, rad(-12)), 0.86):
            shield('granat', 'kosc', 1.35)
        spear((2.05, 2.0, 3.35), (0.72, -3.3, 6.7), head=1.15)
    top = [(-1.9, 1.0, 6.1), (-0.9, -0.9, 6.3), (0.5, 1.6, 7.7), (1.5, 0.3, 8.1), (0.9, -0.7, 7.3)]
    ice_block([(-0.6, 2.5, 2.35, 0.05), (1.6, 2.75, 2.45, 0.1), (4.7, 2.6, 2.3, 0.15)], top, 5,
              [[(-2.4, 0.6, 3.6), (-1.5, 1.0, 5.2), (-1.7, 0.8, 6.0)], [(1.9, 1.3, 1.0), (2.5, 0.7, 2.6), (2.1, 1.0, 3.6)]])
    hull('snieg', [(0.35, 1.75, 7.6), (1.65, 0.25, 8.05), (0.85, -0.85, 7.2), (-0.3, 0.9, 7.1), (0.9, 0.5, 8.45), (1.2, 0.4, 8.4)])


def rycerz2():
    """Down on one knee behind his long shield, the arm thrown up before his face."""
    with at((0, 0.1, 0.45)):
        knight({'hips': (0.1, 0.45, 1.75), 'chest': (0.05, 0.1, 2.8), 'neck': (0.0, -0.1, 3.5), 'head': (0.15, -1, 0.35),
                'legL': [(-0.3, 0.4, 1.65), (-0.6, -0.8, 1.55), (-0.6, -0.7, 0.2)], 'legR': [(0.45, 0.5, 1.65), (0.6, 0.3, 0.4), (0.65, 1.5, 0.35)],
                'armL': [(-0.85, 0.1, 3.2), (-1.25, -0.5, 2.5), (-1.05, -1.2, 2.3)], 'armR': [(0.85, 0.05, 3.2), (1.5, -0.55, 3.6), (0.75, -1.05, 4.35)]})
        with at((-1.05, -1.55, 1.95), (rad(-7), rad(-6), rad(-14)), 0.98):
            shield('czerwien', 'plotno', 1.0, 'migdal')
    # the axe he let fall lies outside in the snow
    with at((1.9, -2.7, 0.62), (rad(6), 0, rad(24))):
        cyl('drewno', (-1.5, 0, 0), (1.5, 0, 0.12), 0.1, 5)
        hull('stal', [(1.05, 0.0, 0.2), (1.4, 0.0, 0.2), (0.75, -0.95, 0.12), (1.6, -0.95, 0.12), (1.2, -1.1, 0.12), (1.05, 0, 0.0), (1.4, 0, 0.0)])
        hull('stal2', [(1.1, 0.1, 0.0), (1.35, 0.1, 0.0), (1.1, 0.1, 0.2), (1.35, 0.1, 0.2), (1.22, 0.7, 0.1)])
    top = [(-1.7, 0.2, 5.8), (-0.9, 1.5, 6.9), (0.3, 0.7, 6.5), (1.7, 0.6, 5.4), (-0.9, -1.0, 5.9), (1.1, -1.55, 5.45)]
    ice_block([(-0.6, 2.45, 2.4, 0.0), (1.3, 2.7, 2.55, 0.0), (3.7, 2.35, 2.2, -0.05)], top, 11,
              [[(1.7, 0.9, 2.4), (2.2, 0.5, 3.6), (1.3, 0.9, 4.9)], [(-2.3, 0.9, 1.2), (-1.7, 1.3, 2.8), (-2.0, 1.0, 3.4)]])
    hull('snieg', [(-1.8, 0.1, 5.75), (-1.0, 1.65, 6.85), (0.3, 0.8, 6.45), (-0.8, -0.8, 5.95), (-0.9, 0.9, 7.2), (-0.6, 0.6, 7.05)])


# ================================================================ 3 oreze: shields and spears left standing in the snow
def oreze():
    drift(4.8, 2.9, 1.0, 21)
    for a, b_, pn in (((-2.6, 0.3, 0.1), (-3.6, 0.9, 8.2), 'granat'), ((-0.7, 0.8, 0.3), (-0.2, 1.3, 9.0), None), ((1.3, 0.5, 0.2), (2.2, 0.2, 7.6), 'czerwien'), ((2.9, 0.5, 0.0), (4.3, 1.2, 6.2), None)):
        spear(a, b_, pennant=pn, head=1.1)
        cap((a[0], a[1], 0.85 if abs(a[0]) < 2 else 0.6), (0.5, 0.45, 0.28), int(a[0] * 7))
    cyl('drewno', (0.7, 1.0, 0.3), (0.2, 1.1, 4.2), 0.1, 5)   # a snapped one
    cyl_tip('sloj', (0.2, 1.1, 4.2), (0.1, 1.1, 5.0), 0.1, 4)
    with at((-2.1, -0.9, 1.6), (rad(-16), rad(9), rad(12))):
        shield('granat', 'kosc', 1.45)
    with at((1.0, -1.2, 1.75), (rad(-20), rad(-12), rad(-10))):
        shield('czerwien', 'plotno', 1.05, 'migdal')
    with at((3.3, -1.1, 0.95), (rad(-62), rad(10), rad(-26))):
        shield('drewno', 'zloto', 1.15)
    # a helm on the snow, its crest gone, snow on every rim
    with at((-0.6, -2.35, 0.55), (rad(-24), rad(16), rad(20)), 1.35):
        loft('stal', [ring((0, 0), w, h, 8, 0.5, z) for w, h, z in ((0.5, 0.56, -0.3), (0.47, 0.54, 0.35), (0.34, 0.4, 0.68))] + [[(0, 0.05, 0.85)]])
        hull('szczelina', [(x, y, z) for x, y in ((-0.38, -0.36), (0.38, -0.36), (-0.2, -0.58), (0.2, -0.58)) for z in (0.12, 0.24)])
        hull('stal2', [(-0.07, -0.52, -0.3), (0.07, -0.52, -0.3), (0, -0.7, -0.1), (0, -0.68, 0.08), (0, -0.4, 0.1)])
    for x, y, z, s in ((-2.05, -0.7, 3.0, 0.55), (1.15, -0.85, 3.2, 0.5), (3.3, -0.75, 1.75, 0.6)):
        cap((x, y, z), (s, 0.3, 0.2), int(x * 11))
    for k, (x, y) in enumerate(((-4.0, -1.0), (4.2, -1.6), (0.3, 2.3))):
        rock('skala2', (x, y, 0.15), (0.7, 0.6, 0.5), 30 + k, 10, up('snieg', 0.6))


# ================================================================ 4 misa: a bowl of cold fire
def misa():
    lathe('skala2', [(2.5, -0.6), (2.45, 0.35), (2.2, 0.5)], 8, jit=0.03, seed=2, paint=up('snieg', 0.8))
    lathe('kamien', [(1.6, 0.4), (1.3, 0.9), (0.85, 1.3), (0.75, 2.6), (1.0, 3.1), (1.35, 3.3)], 8, phase=0.0)
    for k in range(4):   # dragon claws grip the bowl
        a = TAU * k / 4 + math.pi / 4
        ca, sa = math.cos(a), math.sin(a)
        c = curve([(0.7 * ca, 0.7 * sa, 1.9), (1.5 * ca, 1.5 * sa, 2.5), (2.3 * ca, 2.3 * sa, 3.6), (2.25 * ca, 2.25 * sa, 4.8), (1.75 * ca, 1.75 * sa, 5.3)], 2)
        tube('k_jasny', c, lerps([0.5, 0.45, 0.36, 0.26, 0], len(c)), 6, paint=up('snieg', 0.75))
    lathe('stal2', [(0.4, 2.9), (1.25, 3.3), (1.8, 4.0), (2.0, 4.6), (2.0, 4.8), (1.7, 4.8), (1.5, 4.4)], 12)
    lathe('zimny', [(1.6, 4.5), (1.0, 4.85), (0, 4.95)], 10, cap=(False, True), recalc=False)
    flames((0, 0, 4.75), 1.35, 3.3, 3, 'zimny', 'zimny2')
    for k in range(4):
        a = -math.pi / 2 + TAU * k / 4
        glyph(('oko', 'szczyt', 'ksiezyc', 'grot')[k], mtx((0.81 * math.cos(a), 0.81 * math.sin(a), 1.95), (0, 0, a + math.pi / 2)), 0.85)
    icicles([(1.75 * math.cos(a), 1.75 * math.sin(a), 3.85) for a in (0.1, 0.5, 1.9, 2.9, 3.4, 4.5, 4.9, 5.9)], 4, 0.5, 1.3, 0.14)
    for k in range(7):
        a = 0.4 + k * 0.9
        if k % 2:
            tube('lod', [(2.5 * math.cos(a), 2.5 * math.sin(a), -0.3), (2.75 * math.cos(a), 2.75 * math.sin(a), 0.7), (3.0 * math.cos(a), 3.0 * math.sin(a), 1.5 + 0.2 * k)], [0.4, 0.34, 0], 5, seed=k)
        else:
            drift(1.1, 0.9, 0.45, 40 + k, (2.7 * math.cos(a), 2.7 * math.sin(a), 0), 8)


# ================================================================ 5 barykada: a broken barricade
def stake(a, b_, r=0.42, m='drewno', tip=1.4, icy=True):
    a, b_ = Vector(a), Vector(b_)
    d = (b_ - a).normalized()
    log(m, a, b_, r, 7, r * 0.92, paint=up('snieg', 0.72) if icy else None)
    lathe('sloj', [(r * 0.92, 0), (0.04, tip)], 7, along(b_, b_ + d), paint=up('lod2', 0.75))


def barykada():
    drift(7.6, 2.4, 0.8, 31, n=16)
    # the beam, snapped right of its middle, and the stakes through it
    log('belki', (-6.4, 0.2, 2.1), (1.2, 0.0, 2.35), 0.5, 8, paint=up('snieg', 0.6))
    for k in range(4):
        cyl_tip('sloj', (1.1, -0.2 + 0.14 * k, 2.2 + 0.18 * (k % 2)), (1.9 + 0.3 * (k % 2), -0.35 + 0.25 * k, 2.3 + 0.12 * k), 0.22, 4)
    log('belki', (2.3, -0.7, 0.75), (6.6, 0.6, 1.7), 0.5, 8, paint=up('snieg', 0.6))
    rr = random.Random(3)
    for k in range(5):
        x = -5.6 + k * 1.55
        for s in (-1, 1):
            if (k, s) == (3, 1):
                continue
            lean = rr.uniform(-0.25, 0.25)
            stake((x + 0.3 * s, s * 1.75, -0.5), (x + 0.3 * s + lean, -s * 1.75 * 0.95, 4.1 + rr.uniform(-0.3, 0.3)), 0.36)
        torus('lina', 0.58, 0.11, mtx((x, 0.15, 2.18 + 0.03 * k), (0, math.pi / 2, 0)), 8, 4)
    stake((3.5, 1.5, -0.4), (3.0, -2.6, 2.2), 0.36)
    stake((5.2, -1.4, -0.3), (5.9, 2.0, 3.6), 0.36)
    stake((4.9, 1.6, -0.3), (5.6, -2.0, 3.5), 0.36)
    stake((0.8, -3.0, 0.45), (4.1, -3.8, 0.55), 0.36)   # one torn out, lying in front
    # a shield nailed on, an arrow or two, icicles under the beam
    with at((-2.6, -1.25, 2.3), (rad(-14), rad(8), rad(5))):
        shield('granat', 'kosc', 1.3)
    for x, z in ((-5.0, 2.4), (0.2, 2.5)):
        cyl('sloj', (x, -0.3, z), (x - 0.4, -1.9, z + 0.6), 0.05, 4)
        for q in (0, 1):
            box('czerwien', (x - 0.38, -1.8, z + 0.56), (0.3 if q else 0.04, 0.5, 0.04 if q else 0.3), (rad(-20), 0, rad(-14)))
    icicles([(x, 0.05, 1.75) for x in (-6.0, -4.5, -4.2, -3.1, -1.6, -0.4, 0.4)], 8, 0.5, 1.3, 0.13)
    for k, (x, y, s) in enumerate(((-6.6, -1.2, 1.3), (-1.0, -2.3, 1.1), (6.2, -1.3, 1.2), (2.0, 1.6, 1.3))):
        drift(s, s * 0.8, 0.6, 50 + k, (x, y, 0.2), 9)
    for x, y in ((-3.9, -2.7), (1.6, -2.0)):
        beam('deski', (x, y, 0.75), (x + 1.4, y - 0.4, 0.6), 0.4, 0.12)


# ================================================================ 6 zebra: a dragon's rib cage half under the snow
def zebra():
    drift(9.5, 4.6, 0.7, 41, n=18)
    sp = curve([(-9.4, 0.5, -0.4), (-7.0, 0.3, 3.2), (-3.8, 0.0, 6.3), (0.0, 0.0, 7.3), (3.6, 0.1, 6.2), (6.6, 0.0, 3.6), (8.8, -0.4, 0.2)], 3)
    S = [Vector(p) for p in sp]
    tube('kosc2', S, lerps([0.25, 0.42, 0.52, 0.55, 0.5, 0.42, 0.3], len(S)), 6)
    for i in range(1, len(S) - 1):
        t = (S[i + 1] - S[i - 1]).normalized()
        k = 0.5 + 0.5 * math.sin(math.pi * i / (len(S) - 1))
        M = mtx(S[i], (0, -math.atan2(t.z, t.x), 0))
        with at():
            from wspolne import XF
            XF.append(X() @ M)
            box('kosc', (0, 0, 0), (0.55, 1.5 * k, 1.15 * k), ch=0.0)
            hull('kosc', [(0.24, 0.15, 0.4 * k), (0.24, -0.15, 0.4 * k), (-0.3, 0.1, 0.4 * k), (-0.3, -0.1, 0.4 * k), (-0.75, 0, 2.3 * k)])
            if i % 2:
                cap((0, 0, 0.6 * k), (0.36, 0.6 * k, 0.16), i)
            XF.pop()
    for j, i in enumerate((4, 6, 8, 10, 12, 14)):
        p = S[i]
        w = (2.6, 3.5, 4.0, 4.0, 3.4, 2.5)[j]
        for s in (-1, 1):
            snapped = (j, s) in ((1, -1), (4, 1))
            c = [p, p + Vector((0.1, s * w * 0.62, 0.0)), Vector((p.x + 0.25, p.y + s * w, p.z * 0.56)), Vector((p.x + 0.45, p.y + s * w * 0.93, p.z * 0.2)), Vector((p.x + 0.6, p.y + s * w * 0.7, -0.6))]
            if snapped:
                c = c[:3]
            q = curve(c, 2)
            r = lerps([0.42, 0.42, 0.4, 0.34, 0.24][:len(c)], len(q))
            if snapped:
                r[-1] = 0
            tube('kosc' if (j + s) % 3 else 'kosc2', q, r, 6, paint=up('snieg', 0.8, p.z - 0.6))
            if not snapped:
                cap((p.x + 0.55, p.y + s * w * 0.78, 0.35), (0.9, 0.8, 0.45), j + s)
    icicles([(S[i].x + d, S[i].y + 0.3 * d, S[i].z - 0.45) for i in (5, 7, 9, 11, 13) for d in (-0.3, 0.4)], 5, 0.7, 1.9, 0.16)
    # a fallen rib and scales in the snow
    tube('kosc2', curve([(1.0, -4.8, 0.3), (2.9, -5.1, 0.7), (4.8, -4.4, 0.7), (6.0, -3.2, 0.3)], 2), lerps([0.34, 0.34, 0.26, 0], 7), 6, paint=up('snieg', 0.8))


# ================================================================ 7 gniazdo: dragon eggs on frost, one cracked, cold fire in it
def gniazdo():
    lathe('skala2', [(4.0, -0.6), (3.6, 0.3), (0, 0.4)], 13, jit=0.05, seed=3)
    rr = random.Random(9)
    for k in range(13):   # a wall of slabs leaning out, ice between
        a = TAU * k / 13 + rr.uniform(-0.08, 0.08)
        h = rr.uniform(1.3, 2.4) * (0.62 if math.sin(a) < -0.5 else 1.0)
        with at((3.5 * math.cos(a), 3.5 * math.sin(a), 0), (0, 0, a)):
            hull(('skala', 'skala2', 'lod')[(0, 1, 0, 2, 1)[k % 5]], [(x, y, z) for x, y, z in ((-0.4, -0.8, -0.5), (0.6, -0.7, -0.5), (-0.4, 0.8, -0.5), (0.6, 0.75, -0.5),
                 (0.1, -0.62, h * 0.8), (0.75, -0.5, h * 0.75), (0.15, 0.6, h * 0.78), (0.8, 0.45, h * 0.7), (0.65, 0.05, h))], paint=up('snieg', 0.55))
    ell('snieg', (0, 0, 0.35), (3.0, 3.0, 0.45), 11, 4, jit=0.08)

    def scales(c, n, i):
        return 'jajo2' if i % 2 else None
    for (x, y, rot, s) in ((-1.35, 0.75, (rad(8), rad(-12), 0.2), 1.05), (1.55, 0.95, (rad(-6), rad(14), 1.0), 0.95)):
        with at((x, y, 0.45), rot, s):
            egg('jajo', (0, 0, 0), 1.3, 3.5, 12, 9, paint=scales)
            for k in range(5):   # little thorns down the crown
                a = TAU * k / 5
                cyl_tip('kosc', (0.72 * math.cos(a), 0.72 * math.sin(a), 2.9), (1.1 * math.cos(a), 1.1 * math.sin(a), 3.5), 0.2, 4)
    with at((0.1, -1.15, 0.4), (rad(7), rad(4), 0.5), 1.1):
        egg('jajo', (0, 0, 0), 1.35, 3.6, 12, 9, paint=scales, cut=0.52, jag=0.34, seed=8, wall='zimny2')
        flames((0, 0, 1.0), 0.85, 3.3, 12, 'zimny', 'zimny2', 5)
        for a in (-1.9, -0.9, 2.2):   # light in the cracks
            f = lambda t: 1.35 * math.sqrt(1 - (2 * t - 1) ** 2) * (1.07 - 0.22 * t) * 1.0  # noqa: E731
            tube('zimny', [(f(t) * math.cos(a + d), f(t) * math.sin(a + d), t * 3.6) for t, d in ((0.5, 0.0), (0.4, 0.14), (0.31, -0.02), (0.2, 0.1))], [0.12, 0.1, 0.07, 0], 4)
    # the shell's cap before the nest, shards, crystals
    egg('jajo', (2.4, -4.4, 0.55), 1.2, 3.1, 12, 8, (rad(168), rad(14), 0.3), scales, 0.38, 0.28, 5, 'jajo2')
    for k in range(5):
        a = -2.4 + 0.42 * k
        r = 4.6 + 0.4 * (k % 2)
        x, y = r * math.cos(a), r * math.sin(a)
        hull('jajo2' if k % 2 else 'jajo', [(x - 0.4, y, 0.05), (x + 0.35, y + 0.2, 0.05), (x, y - 0.45, 0.1), (x, y, 0.32)])
    for k, a in enumerate((0.3, 1.1, 2.0, 2.8, 3.9)):
        tube('lod' if k % 2 else 'lod2', [(4.1 * math.cos(a), 4.1 * math.sin(a), -0.4), (4.4 * math.cos(a), 4.4 * math.sin(a), 1.0), (4.8 * math.cos(a), 4.8 * math.sin(a), 2.0 + 0.4 * (k % 3))], [0.5, 0.42, 0], 5, seed=k)
    for k in range(5):
        a = 0.5 + k * 1.2
        drift(1.4, 1.1, 0.5, 60 + k, (4.1 * math.cos(a), 4.1 * math.sin(a), 0), 8)


# ================================================================ 8 kolumna: a fallen column with spiked hoops
def drum(a, b_, r, seed, spikes=True, n=27):
    """A fluted drum of the column, an iron hoop with thorns round its middle."""
    L = (Vector(b_) - Vector(a)).length
    M = along(a, b_)
    rr = random.Random(seed)
    t = [rr.uniform(-0.16, 0.16) for _ in range(4)]

    def rg(z, k, i0):
        out = []   # nine flutes: a flat fillet, then a deep groove
        for i in range(n):
            q, an = r * k * (0.8 if i % 3 == 2 else 1.0), TAU * (i // 3 + (0, 0.45, 0.725)[i % 3]) / (n // 3)
            out.append((q * math.cos(an), q * math.sin(an), z + t[i0] * q * math.cos(an) + t[i0 + 1] * q * math.sin(an)))
        return out
    d = X().to_3x3() @ (Vector(b_) - Vector(a)).normalized()
    loft('kamien', [rg(0, 1, 0), rg(L, 1, 2)],
         lambda c, nr, i: 'k_jasny' if abs(nr.dot(d)) > 0.9 else ('snieg' if nr.z > 0.86 else ('skala2' if i % n % 3 else None)), M)
    if spikes:
        with at():
            from wspolne import XF
            XF.append(X() @ M)
            z = L * 0.5
            band('metal', r * 1.07, z - 0.3, 0.6, 12)
            for s in (-1, 1):
                lathe('metal', [(r * 0.9, z + s * 0.3), (r * 1.07, z + s * 0.3)][::-s], 12, cap=(False, False), recalc=False)
            for k in range(8):
                a_ = TAU * k / 8 + 0.2
                cyl_tip('stal2', (r * 1.0 * math.cos(a_), r * 1.0 * math.sin(a_), z), (r * 1.62 * math.cos(a_), r * 1.62 * math.sin(a_), z), 0.26, 4)
            XF.pop()


def kolumna():
    # the foot still stands
    box('skala2', (-5.6, 0.3, 0.2), (4.2, 4.2, 1.6), (0, 0, 0.08), paint=up('snieg', 0.8), ch=0.2)
    lathe('kamien', [(1.85, 1.0), (1.95, 1.3), (1.6, 1.65)], 12, mtx((-5.6, 0.3, 0)), paint=up('snieg', 0.85))
    drum((-5.6, 0.3, 1.5), (-5.5, 0.25, 4.3), 1.45, 3)
    hull('kamien', [(-6.7, -0.2, 4.0), (-5.0, 1.45, 4.0), (-6.4, 1.2, 4.0), (-5.4, 0.4, 4.0), (-6.3, 0.6, 6.1), (-5.6, 1.1, 5.0)], paint=up('snieg', 0.75))
    # its drums lie as they fell, the horned head last
    drum((-3.0, -1.1, 1.25), (0.4, -1.8, 1.25), 1.45, 5)
    drum((1.2, -1.2, 1.2), (4.3, -0.3, 1.15), 1.45, 7)
    with at((5.0, 0.1, 1.55), (0, rad(74), rad(24))):
        lathe('kamien', [(1.35, -0.2), (1.45, 0.3), (2.0, 1.0), (2.05, 1.3)], 12)
        box('k_jasny', (0, 0, 1.7), (3.7, 3.7, 0.85), (0, 0, 0.35), ch=0.14, paint=up('snieg', 0.8))
        box('kamien', (0, 0, 2.3), (2.6, 2.6, 0.5), (0, 0, 0.35), ch=0.1)
        for k in range(4):
            a = TAU * k / 4 + 0.35 + math.pi / 4
            tube('kamien', [(1.6 * math.cos(a), 1.6 * math.sin(a), 0.2), (2.3 * math.cos(a), 2.3 * math.sin(a), 0.5), (2.75 * math.cos(a), 2.75 * math.sin(a), 1.3)], [0.42, 0.34, 0], 5)
    for k, (x, y, s) in enumerate(((-3.3, 1.7, 0.8), (-1.2, 1.4, 0.55), (2.0, 1.5, 0.9), (0.6, -3.3, 0.6), (-3.4, -2.8, 0.7))):
        rock('kamien' if k % 2 else 'skala2', (x, y, 0.25), (s, s * 0.8, s * 0.7), 70 + k, 11, up('snieg', 0.6), sq=0.4)
    for k, (x, y, a, b_) in enumerate(((-1.4, -2.6, 2.6, 1.0), (2.6, -2.2, 2.2, 1.0), (-5.4, -2.0, 2.2, 0.9), (0.4, 0.4, 3.4, 1.0), (5.6, 1.2, 1.7, 1.2))):
        drift(a, b_, 0.6, 80 + k, (x, y, 0), 10)


# ================================================================ 9 dlon: a broken giant's stone hand
def seg(m, a, b_, w0, t0, w1, t1, nrm, paint=None):
    """A blocky finger bone from a to b: widths and thicknesses at both ends, thickness along nrm."""
    a, b_ = Vector(a), Vector(b_)
    d = (b_ - a).normalized()
    n = (Vector(nrm) - d * d.dot(Vector(nrm))).normalized()
    s = d.cross(n)
    out = []
    for p, w, t, e in ((a, w0, t0, 0.0), (b_, w1, t1, 0.0)):
        q = []
        for i in range(8):
            an = TAU * (i + 0.5) / 8
            ca, sa = math.cos(an), math.sin(an)
            q.append(p + s * (w * math.copysign(abs(ca) ** 0.55, ca)) + n * (t * math.copysign(abs(sa) ** 0.55, sa)) + d * e)
        out.append(q)
    loft(m, out, paint)


def dlon():
    sn = up('snieg', 0.62)
    # the wrist and its carved band, leaning back out of the drift
    with at((0, 0.4, 0), (rad(-10), rad(7), rad(8))):
        seg('skala', (0, 0.1, -1.2), (0, 0.0, 1.6), 1.75, 1.35, 1.5, 1.05, (0, 1, 0))
        seg('k_jasny', (0, 0.06, 0.55), (0, 0.03, 1.45), 1.98, 1.55, 1.92, 1.48, (0, 1, 0), sn)
        for x, g in ((-1.05, 'grot'), (0.0, 'oko'), (1.05, 'grot')):
            glyph(g, mtx((x, -1.5, 1.0)), 0.72)
        # the palm: heel, ball of the thumb, knuckles
        loft('skala', [[(x * w, y * t + dy, z) for x, y in ((-1, -0.55), (-0.55, -1), (0.55, -1), (1, -0.55), (1, 0.55), (0.6, 1), (-0.6, 1), (-1, 0.55))]
                       for z, w, t, dy in ((1.35, 1.5, 0.95, 0.0), (2.4, 2.0, 1.05, 0.0), (3.6, 2.2, 0.95, 0.05), (4.7, 2.12, 0.8, 0.1))], sn)
        ell('skala', (1.35, -0.75, 2.6), (0.95, 0.75, 1.3), 8, 5, (0, rad(18), 0))
        ell('skala', (-1.1, -0.72, 2.5), (0.8, 0.55, 1.25), 8, 5)
        for z in (3.05, 3.7):   # creases of the palm
            hull('skala2', [(-1.5, -0.92, z), (0.5, -1.03, z + 0.25), (0.5, -0.8, z + 0.4), (-1.5, -0.75, z + 0.16), (-0.4, -1.04, z + 0.02)])
        # fingers curl to the front; the ring finger is broken off
        F = ((-1.62, 0.92, 0.0), (-0.55, 1.06, 0.0), (0.55, 1.02, 1.0), (1.6, 0.98, 0.0))
        for k, (x, ln, brk) in enumerate(F):
            w = 0.56 if k else 0.5
            p0 = Vector((x, 0.1, 4.4))
            p1 = p0 + Vector((x * 0.12, -0.05, 1.55 * ln))
            if brk:
                seg('skala', p0, p0 + Vector((0.05, 0, 0.85)), w, w, w * 0.96, w * 0.94, (0, 1, 0))
                hull('k_jasny', [p0 + Vector((sx * 0.44, sy * 0.42, 0.85)) for sx in (-1, 1) for sy in (-1, 1)] + [p0 + Vector((0.2, 0.2, 1.3)), p0 + Vector((-0.2, 0.1, 1.1))])
                continue
            p2 = p1 + Vector((x * 0.05, -0.85 * ln, 1.05 * ln))
            p3 = p2 + Vector((0, -1.0 * ln, 0.12 * ln))
            seg('skala', p0, p1, w, w, w * 0.95, w * 0.93, (0, 1, 0), sn)
            seg('skala', p1, p2, w * 0.93, w * 0.92, w * 0.86, w * 0.84, (0, 1, 0.6), sn)
            seg('skala', p2, p3, w * 0.86, w * 0.82, w * 0.62, w * 0.55, (0, 0.1, 1), sn)
            for q in (p1, p2):
                ell('skala', q, (w * 1.04, w * 1.0, w * 0.98), 7, 4, paint=sn)
        # the thumb
        T = (Vector((1.7, -0.5, 2.5)), Vector((3.0, -1.0, 3.5)), Vector((3.45, -1.45, 4.8)))
        seg('skala', T[0], T[1], 0.72, 0.68, 0.6, 0.56, (0, 1, 0), sn)
        seg('skala', T[1], T[2], 0.58, 0.54, 0.38, 0.34, (0, 1, 0), sn)
        ell('skala', T[1], (0.62, 0.6, 0.6), 7, 4, paint=sn)
        # cracks
        for P in ([(-1.2, -1.02, 4.3), (-0.8, -1.05, 3.8), (-1.0, -1.02, 3.4), (-0.6, -1.0, 2.9)], [(0.6, -1.0, 2.0), (0.3, -1.05, 2.4), (0.55, -1.06, 2.9)]):
            tube('szczelina', P, [0] + [0.09] * (len(P) - 1), 4)
        for x, y, z, s in ((0.55, 0.15, 5.75, 0.0), (0.2, 0.6, 4.85, 0.7)):
            if s:
                cap((x, y, z), (1.4, 0.45, 0.25), 4)
    # the lost finger in the snow, rubble, drifts
    seg('skala', (2.6, -3.2, 0.55), (4.1, -2.5, 0.6), 0.52, 0.5, 0.48, 0.46, (0, 0, 1), sn)
    seg('skala', (4.1, -2.5, 0.6), (5.0, -1.6, 0.35), 0.47, 0.45, 0.3, 0.28, (0, 0, 1), sn)
    drift(4.2, 3.2, 1.0, 91, (0, 0.2, 0))
    for k, (x, y, s) in enumerate(((-3.2, -1.6, 0.8), (-2.2, -2.7, 0.5), (3.4, 1.8, 0.9), (0.6, -3.1, 0.45))):
        rock('skala2' if k % 2 else 'skala', (x, y, 0.35), (s, s * 0.8, s * 0.75), 95 + k, 11, up('snieg', 0.6), sq=0.4)


# ================================================================ 10 glowa: the giant's head, half in the snow
def glowa():
    sn = up('snieg', 0.74)
    with at((0, 0.6, -0.2), (rad(-14), rad(-13), rad(12)), 1.08):
        N = 12

        def R(rows):
            return [[(w * math.copysign(abs(math.cos(a)) ** 0.8, math.cos(a)), dy + d * math.copysign(abs(math.sin(a)) ** 0.85, math.sin(a)), z) for a in [TAU * (i + 0.5) / N for i in range(N)]] for z, w, d, dy in rows]
        # face and skull
        loft('skala', R([(-1.0, 2.0, 1.9, 0.0), (1.0, 2.3, 2.2, 0.0), (2.6, 2.55, 2.4, 0.05), (4.2, 2.6, 2.45, 0.1), (5.4, 2.55, 2.5, 0.1)]))
        # the helm: a band, a dome, a ridge, two horns (one broken)
        loft('k_jasny', R([(4.95, 2.78, 2.72, 0.1), (5.75, 2.8, 2.75, 0.1)]), sn)
        loft('kamien', R([(5.7, 2.68, 2.62, 0.1), (6.7, 2.35, 2.3, 0.15), (7.5, 1.5, 1.5, 0.2)]) + [[(0, 0.2, 7.95)]], sn)
        hull('k_jasny', [(x, y, z) for x in (-0.28, 0.28) for y, z in ((-2.75, 5.0), (-2.6, 6.2), (-1.7, 7.45), (0.2, 8.25), (0.2, 7.5), (-2.3, 5.0))], paint=sn)
        for k, g in ((-1, 'ksiezyc'), (1, 'ksiezyc')):
            glyph(g, mtx((k * 1.25, -2.6, 5.36), (0, 0 if k < 0 else math.pi, 0)) if k < 0 else mtx((k * 1.25, -2.6, 5.36), (0, math.pi, 0)), 0.55)
        h = curve([(2.5, 0.1, 5.5), (3.6, 0.1, 5.7), (4.5, -0.2, 6.6), (4.5, -0.5, 8.0)], 2)
        tube('k_jasny', h, lerps([0.72, 0.62, 0.42, 0], len(h)), 7, paint=sn)
        tube('k_jasny', [(-2.5, 0.1, 5.5), (-3.3, 0.1, 5.6), (-3.75, 0.05, 5.9)], [0.72, 0.64, 0.56], 7, paint=lambda c, n, i: 'skala2' if n.x < -0.8 else sn(c, n, i))
        # brows, sunken eyes shut under heavy lids, the broken nose, cheeks
        for s in (-1, 1):
            hull('skala', [(s * 0.25, -2.35, 4.2), (s * 0.3, -2.95, 4.35), (s * 2.0, -2.35, 4.7), (s * 2.2, -1.7, 4.5), (s * 0.3, -2.75, 4.85), (s * 1.9, -2.2, 5.05), (s * 1.2, -2.8, 4.45)], paint=sn)
            hull('kamien', [(s * 0.5, -2.45, 3.92), (s * 1.95, -2.0, 4.0), (s * 0.55, -2.4, 4.5), (s * 1.95, -1.95, 4.6), (s * 0.9, -2.72, 4.05), (s * 1.55, -2.55, 4.1), (s * 0.95, -2.6, 4.5),
                            (s * 1.55, -2.45, 4.55), (s * 1.2, -2.4, 3.84)])   # the lid
            hull('runa', [(s * 0.6, -2.45, 3.9), (s * 1.8, -2.1, 3.97), (s * 1.2, -2.66, 3.92), (s * 1.2, -2.56, 3.74), (s * 1.2, -2.2, 3.7)])
            hull('kamien', [(s * 0.6, -2.35, 3.5), (s * 1.85, -2.05, 3.6), (s * 1.2, -2.62, 3.5), (s * 1.2, -2.58, 3.76), (s * 1.2, -2.2, 3.8), (s * 1.2, -2.3, 3.2)])
            hull('skala', [(s * 0.75, -2.35, 3.5), (s * 1.6, -2.45, 3.25), (s * 2.3, -1.6, 3.4), (s * 1.0, -2.5, 2.75), (s * 2.0, -1.9, 2.5), (s * 1.7, -2.2, 3.6)])
            ell('skala', (s * 2.6, 0.15, 3.7), (0.35, 0.6, 0.85), 7, 4)
        hull('skala', [(-0.35, -2.4, 4.4), (0.35, -2.4, 4.4), (-0.42, -2.95, 3.5), (0.42, -2.95, 3.5), (-0.75, -2.4, 2.85), (0.75, -2.4, 2.85), (-0.5, -3.1, 2.95), (0.35, -3.0, 3.0), (0, -3.3, 3.3)])
        hull('k_jasny', [(-0.1, -3.3, 3.32), (0.5, -2.95, 3.4), (0.45, -3.05, 2.95), (-0.15, -3.22, 3.0), (0.3, -2.85, 3.0)])
        # moustache and the beard in carved plaits, banded, down into the snow
        for s in (-1, 1):
            tube('kamien', [(s * 0.1, -2.75, 2.7), (s * 1.0, -2.75, 2.45), (s * 1.75, -2.45, 1.7), (s * 1.9, -2.5, 0.9)], [0.34, 0.46, 0.36, 0], 6, paint=sn)
        box('szczelina', (0, -2.5, 2.12), (1.3, 0.35, 0.24))
        for k in range(5):
            x = (-1.9, -0.98, 0, 0.98, 1.9)[k]
            y = -2.25 - 0.45 * math.cos(x * 0.6)
            tube('kamien', [(x * 0.92, y + 0.35, 2.1 + 0.3 * abs(x) * 0.6), (x, y - 0.15, 1.2), (x * 1.04, y - 0.3, 0.3), (x * 1.05, y - 0.3, -0.8)], [0.42, 0.58, 0.5, 0.4], 6, paint=sn, jit=0.06, seed=k)
            if k % 2 == 0:
                torus('zloto', 0.52, 0.12, mtx((x * 1.03, y - 0.26, 0.75), (rad(6), 0, 0)), 8, 4)
        # the great crack
        for P in ([(0.9, -2.75, 5.0), (1.25, -2.65, 4.6), (1.0, -2.66, 4.3)], [(1.5, -2.5, 3.6), (1.35, -2.56, 3.1), (1.75, -2.3, 2.7), (1.6, -2.3, 2.3)], [(-2.2, -1.75, 5.9), (-1.9, -1.9, 6.4), (-2.1, -1.2, 6.9)]):
            tube('szczelina', P, [0.05] + [0.11] * (len(P) - 2) + [0], 4)
        icicles([(-2.4, -1.6, 4.9), (-2.0, -2.05, 4.95), (2.5, -1.2, 4.9), (2.15, -1.9, 4.9), (4.2, -0.3, 6.1)], 6, 0.6, 1.3, 0.14)
    drift(4.6, 4.0, 1.1, 101, (0, 0.5, 0), 16)
    drift(2.0, 1.4, 0.8, 104, (-3.4, -1.6, 0), 10)
    for k, (x, y, s) in enumerate(((-4.2, 0.6, 0.9), (3.9, -2.2, 0.75), (1.9, -3.9, 0.45), (-2.4, -3.3, 0.5))):
        rock('skala2' if k % 2 else 'kamien', (x, y, 0.35), (s, s * 0.8, s * 0.75), 105 + k, 11, up('snieg', 0.6), sq=0.4)


# ================================================================ 11 palenisko: a giants' fire bowl
def palenisko():
    lathe('skala2', [(4.4, -0.7), (4.3, 0.5), (4.0, 0.7)], 10, jit=0.04, seed=6, paint=lambda c, n, i: 'snieg' if n.z > 0.8 and (c.x ** 2 + c.y ** 2) > 0 else None)
    for k in range(3):   # three squat stone beasts' heads carry it
        a = -math.pi / 2 + TAU * k / 3
        with at((2.35 * math.cos(a), 2.35 * math.sin(a), 0.5), (0, 0, a + math.pi / 2)):
            hull('skala', [(-1.0, 0.9, 0), (1.0, 0.9, 0), (-1.05, -0.8, 0), (1.05, -0.8, 0), (-0.85, 0.9, 3.2), (0.85, 0.9, 3.2), (-0.8, -0.7, 3.0), (0.8, -0.7, 3.0)])
            hull('kamien', [(-0.85, -0.6, 1.0), (0.85, -0.6, 1.0), (-0.6, -1.65, 0.9), (0.6, -1.65, 0.9), (-0.55, -1.7, 1.6), (0.55, -1.7, 1.6), (-0.9, -0.6, 2.2), (0.9, -0.6, 2.2)], paint=up('snieg', 0.8))
            hull('skala2', [(-0.62, -0.8, 0.45), (0.62, -0.8, 0.45), (-0.45, -1.5, 0.35), (0.45, -1.5, 0.35), (-0.45, -1.5, 0.65), (0.45, -1.5, 0.65), (-0.6, -0.8, 0.8), (0.6, -0.8, 0.8)])
            for s in (-1, 1):
                hull('kamien', [(s * 0.15, -1.0, 2.0), (s * 0.95, -0.65, 2.3), (s * 0.2, -1.25, 2.2), (s * 0.95, -0.95, 2.55), (s * 0.2, -0.8, 2.55), (s * 0.9, -0.6, 2.75)])
                box('runa', (s * 0.52, -1.08, 1.95), (0.42, 0.16, 0.17), (0, s * rad(-14), s * rad(24)))
                cyl_tip('kosc', (s * 0.42, -1.45, 1.0), (s * 0.42, -1.52, 0.35), 0.13, 4)
                tube('k_jasny', [(s * 0.7, -0.3, 2.7), (s * 1.35, -0.35, 2.75), (s * 1.6, -0.7, 3.4)], [0.32, 0.26, 0], 5)
    n = 14
    lathe('metal', [(1.0, 3.0), (2.4, 3.35), (3.4, 4.3), (3.75, 5.3), (4.0, 5.4), (4.0, 5.85), (3.5, 5.85), (3.2, 5.1)], n)
    band('zloto', 3.62, 4.72, 0.3, n, 3.7)
    for k in range(7):   # rivets and thorns on the rim
        a = TAU * k / 7 + 0.2
        cyl_tip('metal', (3.85 * math.cos(a), 3.85 * math.sin(a), 5.6), (4.75 * math.cos(a), 4.75 * math.sin(a), 6.3), 0.34, 4)
    lathe('zar', [(3.4, 5.3), (2.2, 5.85), (0, 6.1)], n, cap=(False, True), recalc=False)
    for k in range(5):   # whole trunks burn in it
        a = TAU * k / 5 + 0.35
        log('belki', (2.9 * math.cos(a), 2.9 * math.sin(a), 5.75), (0.35 * math.cos(a + 0.5), 0.35 * math.sin(a + 0.5), 7.3), 0.36, 6, end='zar')
    flames((0, 0, 5.9), 2.35, 6.0, 7, count=7)
    for k in range(3):   # chains with rings between the heads
        a = -math.pi / 2 + TAU * (k + 0.5) / 3
        ca, sa = math.cos(a), math.sin(a)
        torus('stal2', 0.55, 0.12, mtx((3.75 * ca, 3.75 * sa, 4.35), (math.pi / 2, 0, a + math.pi / 2)), 9, 4)
    for k in range(6):
        a = 0.1 + k * 1.05
        drift(1.5, 1.1, 0.6, 110 + k, (4.4 * math.cos(a), 4.4 * math.sin(a), 0), 9)


# ================================================================ 12 sople: a rock under icicles
def sople():
    sn = up('snieg', 0.58)
    rock('skala', (-2.0, 0.5, 2.3), (2.0, 1.9, 3.7), 3, 20, sn, sq=0.45, rot=(0, rad(-7), 0.3))
    rock('skala2', (2.4, 0.7, 1.7), (1.8, 1.6, 2.9), 7, 18, sn, sq=0.45, rot=(0, rad(8), 0.8))
    rock('skala', (0.4, 0.4, 6.1), (4.3, 2.1, 1.75), 19, 20, sn, sq=0.75, rot=(rad(4), rad(7), 0.05))   # the lintel stone over the gap
    ell('snieg', (0.2, 0.45, 7.45), (3.7, 1.8, 0.65), 11, 5, (0, rad(7), 0.05), jit=0.1)
    ell('snieg', (-3.6, 0.1, 5.6), (0.8, 0.9, 0.4), 8, 4)
    # icicles off its lip, the longest reach the ground and stand as pillars
    icicles([(x, -1.35 - 0.12 * math.cos(x), 5.2 - 0.12 * x) for x in (-3.2, -2.75, -2.25, -1.8, 1.1, 1.6, 2.1, 2.6, 3.1, 3.5)], 3, 1.0, 2.6, 0.22)
    icicles([(x, -0.5, 5.2 - 0.16 * x) for x in (-0.9, 0.9, 1.4)], 4, 1.2, 2.4, 0.22)
    for x, r in ((-0.35, 0.42), (0.35, 0.3)):
        tube('lod2', [(x, -0.9, 5.2), (x + 0.05, -0.92, 3.4), (x, -0.95, 1.9), (x - 0.02, -0.98, 0.2)], [r * 1.5, r * 0.75, r * 0.7, r * 1.7], 6, jit=0.12, seed=5)
    for k in range(9):   # ice grown up under the drip
        a = -2.7 + 0.29 * k
        x, y = 3.3 * math.cos(a), 0.2 + 2.2 * math.sin(a)
        h = 0.8 + 0.75 * ((k * 5) % 4) / 2
        tube('lod' if k % 2 else 'lod2', [(x, y, -0.4), (x * 1.03, y * 1.05, h * 0.5), (x * 1.06, y * 1.12, h)], [0.42, 0.34, 0], 5, seed=k)
    drift(5.0, 3.0, 0.7, 121, (0.1, 0.2, 0), 15)


# ================================================================ 13 stojak: the hunters' rack with hides
def hide(m, w, h, seed, depth=0.09, belly=None):
    """A pelt as it is stretched: neck up, four legs' flaps, a tail; in the local XZ plane, centred."""
    rr = random.Random(seed)
    o = [(-0.16, 0.5), (0.16, 0.5), (0.22, 0.38), (0.5, 0.46), (0.52, 0.3), (0.33, 0.2), (0.3, -0.12), (0.52, -0.34), (0.44, -0.47), (0.2, -0.36), (0.06, -0.42), (0.0, -0.62),
         (-0.06, -0.42), (-0.2, -0.36), (-0.44, -0.47), (-0.52, -0.34), (-0.3, -0.12), (-0.33, 0.2), (-0.52, 0.3), (-0.5, 0.46), (-0.22, 0.38)]
    o = [(x * w * (1 + rr.uniform(-0.04, 0.04)), z * h) for x, z in o]
    prism(m, o[::-1], depth)
    if belly:
        prism(belly, [(x * 0.62, z * 0.66) for x, z in o][::-1], depth * 1.7)


def stojak():
    # two leaning trestles and the poles between them
    for x in (-4.0, 4.0):
        for s in (-1, 1):
            cyl('drewno', (x + 0.1 * s, s * 1.75, -0.5), (x - 0.05 * s, -s * 0.55, 7.2), 0.24, 6, 0.19)
        torus('lina', 0.36, 0.11, mtx((x, 0.0, 5.75), (rad(20), 0, 0)), 8, 4)
        beam('belki', (x, -1.25, 1.5), (x, 1.25, 1.5), 0.24)
    log('drewno', (-5.1, 0, 6.0), (5.1, 0, 6.05), 0.22, 7)
    log('drewno', (-4.4, 0.62, 3.0), (4.4, 0.62, 3.0), 0.17, 6)
    ell('snieg', (-1.5, 0, 6.24), (1.6, 0.2, 0.16), 8, 3)
    ell('snieg', (2.9, 0, 6.27), (1.1, 0.2, 0.15), 8, 3)
    # the great bear's hide laced on a hoop frame, two pelts beside it
    with at((-0.35, -0.75, 3.55), (rad(11), 0, 0)):
        hide('futro', 5.0, 4.9, 3, belly='skora')
        for s in (-1, 1):
            cyl('belki', (s * 2.75, 0.0, -2.9), (s * 2.55, 0.0, 2.75), 0.15, 6)
        for z in (-2.55, 2.45):
            cyl('belki', (-2.95, 0.05, z), (2.95, 0.05, z), 0.14, 6)
        for (x, z), (u, v) in (((2.5, 2.2), (2.62, 2.45)), ((2.55, 1.5), (2.65, 1.2)), ((2.55, -1.65), (2.7, -1.5)), ((2.2, -2.25), (2.3, -2.55)), ((0.8, 2.4), (0.8, 2.5)),
                               ((-2.5, 2.2), (-2.62, 2.45)), ((-2.55, 1.5), (-2.65, 1.2)), ((-2.55, -1.65), (-2.7, -1.5)), ((-2.2, -2.25), (-2.3, -2.55)), ((0.0, -2.95), (0.0, -2.6))):
            cyl('lina', (x, -0.02, z), (u * 1.03, -0.02, v * 1.03), 0.07, 4)
    with at((3.55, -0.22, 4.75), (rad(3), rad(3), 0)):
        hide('futro2', 1.7, 2.9, 5)
    with at((-3.75, -0.24, 4.6), (rad(3), rad(-4), 0)):
        hide('futro3', 1.6, 3.2, 7)
    # antlers on each head pole, snowshoes, a knife block, a frozen barrel of brine
    for x in (-5.0, 5.0):
        for s in (-1, 1):
            c = curve([(x, 0, 6.1), (x + 0.45 * s, -0.25, 6.9), (x + 1.05 * s, -0.35, 7.7), (x + 0.95 * s, -0.4, 8.7)], 2)
            tube('kosc', c, lerps([0.18, 0.15, 0.12, 0], len(c)), 5)
            for i, l in ((3, 0.8), (4, 0.7)):
                p = Vector(c[i])
                cyl_tip('kosc', p, p + Vector((0.45 * s, -0.35, l)), 0.1, 4)
    log('drewno', (2.6, -2.7, -0.3), (2.6, -2.7, 1.15), 0.72, 9)
    with at((2.5, -2.75, 1.15), (rad(14), rad(-12), 0)):
        hull('stal', [(-0.05, 0, 0.0), (0.05, 0, 0.0), (0, -0.16, 0.25), (0, 0.16, 0.25), (0, -0.16, 0.9), (0, 0.12, 0.9), (-0.05, 0, 0.9), (0.05, 0, 0.9)])
        cyl('belki', (0, 0, 0.88), (0, 0.02, 1.5), 0.1, 5)
    for k in range(3):   # rolled pelts stacked by it
        log(('futro3', 'futro', 'futro2')[k], (-3.6 + 0.5 * (k == 2), -2.6 + 0.85 * (k % 2) - 0.4 * (k == 2), 0.55 + 0.72 * (k == 2)),
            (-1.4 + 0.4 * (k == 2), -2.9 + 0.85 * (k % 2) - 0.35 * (k == 2), 0.55 + 0.72 * (k == 2)), 0.46, 8, end='skora')
        torus('lina', 0.48, 0.07, mtx((-2.6 + 0.45 * (k == 2), -2.74 + 0.85 * (k % 2) - 0.38 * (k == 2), 0.55 + 0.72 * (k == 2)), (0, math.pi / 2, rad(-8))), 8, 3)
    for k, (x, y, a, b_) in enumerate(((-4.0, 1.4, 1.6, 1.1), (4.1, 1.5, 1.5, 1.1), (0.4, 1.2, 2.6, 1.0), (4.2, -1.9, 1.3, 1.0))):
        drift(a, b_, 0.5, 130 + k, (x, y, 0), 10)


# ================================================================ 14 drogowskaz: a waymark with runes
def drogowskaz():
    lathe('skala2', [(2.6, -0.6), (2.45, 0.35), (2.1, 0.55)], 9, jit=0.06, seed=5, paint=up('snieg', 0.8))
    for k in range(10):   # a cairn round its foot
        a = TAU * k / 10
        rock(('kamien', 'skala', 'skala2')[k % 3], (1.65 * math.cos(a), 1.65 * math.sin(a), 0.85 + 0.2 * (k % 2)), (0.75, 0.62, 0.58), 140 + k, 10, up('snieg', 0.65), sq=0.4)
    with at((0, 0, 0.6), (rad(-2), rad(2), 0)):
        rg = []
        for z, w, d in ((0, 1.25, 0.95), (2.0, 1.15, 0.85), (5.4, 1.0, 0.72), (6.3, 0.92, 0.66)):
            c = 0.26
            rg.append([(-w + c, -d, z), (w - c, -d, z), (w, -d + c, z), (w, d - c, z), (w - c, d, z), (-w + c, d, z), (-w, d - c, z), (-w, -d + c, z)])
        loft('kamien', rg)
        # a dragon's head for a finial, its snout pointing the way (+X), snow on its brow
        box('k_jasny', (0, 0, 6.5), (2.35, 1.8, 0.45), ch=0.1)
        hull('k_jasny', [(-0.9, -0.55, 6.7), (-0.9, 0.55, 6.7), (-0.75, -0.5, 8.0), (-0.75, 0.5, 8.0), (0.7, -0.5, 6.8), (0.7, 0.5, 6.8), (0.6, -0.5, 7.9), (0.6, 0.5, 7.9)], paint=up('snieg', 0.75))
        hull('k_jasny', [(0.5, -0.45, 7.05), (0.5, 0.45, 7.05), (0.5, -0.45, 7.75), (0.5, 0.45, 7.75), (2.1, -0.25, 7.1), (2.1, 0.25, 7.1), (2.0, -0.25, 7.45), (2.0, 0.25, 7.45)], paint=up('snieg', 0.75))
        hull('kamien', [(0.4, -0.38, 6.6), (0.4, 0.38, 6.6), (0.4, -0.38, 6.9), (0.4, 0.38, 6.9), (1.85, -0.2, 6.65), (1.85, 0.2, 6.65), (1.85, 0, 6.85)])
        for s in (-1, 1):
            box('runa', (0.42, s * 0.52, 7.55), (0.4, 0.12, 0.2), (0, rad(-12), 0))
            tube('kamien', [(-0.5, s * 0.4, 7.8), (-1.2, s * 0.6, 8.2), (-1.9, s * 0.55, 8.9)], [0.26, 0.2, 0], 5)
            for k in range(3):
                cyl_tip('kosc', (1.0 + 0.4 * k, s * 0.3, 7.12), (1.0 + 0.4 * k, s * 0.3, 6.82), 0.09, 4)
        cyl_tip('kosc', (1.85, 0, 7.4), (2.1, 0, 8.05), 0.16, 4)
        for k in range(3):
            cyl_tip('kamien', (0.35 - 0.5 * k, 0, 7.85), (0.0 - 0.6 * k, 0, 8.6), 0.2, 4)
        # runes down two faces, one arrow-like band
        glyph('oko', mtx((0, -0.78, 5.1), (rad(-2.5), 0, 0)), 1.25)
        glyph('szczyt', mtx((0, -0.82, 3.6), (rad(-2.5), 0, 0)), 1.2)
        glyph('fala', mtx((0, -0.9, 2.2), (rad(-2.5), 0, 0)), 1.1)
        glyph('slimak', mtx((0, 0.78, 4.6), (rad(2.5), 0, math.pi)), 1.35)
        # an iron arm with a lantern on the way's side, ribbons of travellers
        tube('metal', [(0.9, -0.1, 4.6), (1.7, -0.1, 5.2), (2.4, -0.1, 5.1), (2.5, -0.1, 4.8)], [0.12, 0.11, 0.1, 0.08], 5)
        lantern((2.5, -0.1, 4.85), 1.05, 'ogien')
        lathe('czerwien', [(1.36, 5.72), (1.36, 6.0)], 8, Matrix.Diagonal((1, 0.76, 1, 1)))
        for s, l in ((-0.75, 1.5), (-1.02, 1.0)):
            hull('czerwien', [(s - 0.13, -0.98, 5.9), (s + 0.13, -0.98, 5.9), (s - 0.25, -1.15, 5.9 - l), (s + 0.05, -1.15, 5.8 - l), (s, -1.02, 5.9)])
    icicles([(x, -0.9, 6.9) for x in (-0.95, -0.5, 0.2, 0.85)], 7, 0.3, 0.7, 0.1)
    drift(2.0, 1.5, 0.7, 150, (-2.0, -1.4, 0), 9)
    drift(1.7, 1.4, 0.6, 151, (2.0, 1.5, 0), 9)


FOLD = {
    'rycerz1': {'lod2': 'lod', 'skora': 'drewno'}, 'rycerz2': {'lod2': 'lod', 'skora': 'drewno', 'szczelina': 'stal2'},
    'oreze': {'sloj': 'plotno', 'kosc': 'plotno', 'zloto': 'plotno', 'szczelina': 'skala2'},
    'barykada': {'deski': 'drewno', 'lina': 'sloj', 'kosc': 'sloj', 'stal2': 'stal'},
    'glowa': {}, 'palenisko': {'stal2': 'metal', 'k_jasny': 'kamien'},
    'stojak': {'belki': 'drewno', 'stal': 'kosc'},
    'gniazdo': {'lod2': 'lod', 'kosc': 'jajo2'}, 'misa': {'lod2': 'lod', 'kamien': 'k_jasny'},
}
BUILD = [('rycerz1', rycerz1), ('rycerz2', rycerz2), ('oreze', oreze), ('misa', misa), ('barykada', barykada), ('zebra', zebra), ('gniazdo', gniazdo), ('kolumna', kolumna),
         ('dlon', dlon), ('glowa', glowa), ('palenisko', palenisko), ('sople', sople), ('stojak', stojak), ('drogowskaz', drogowskaz)]
CAPTIONS = {'rycerz1': 'rycerz1: z włócznią', 'rycerz2': 'rycerz2: na kolanie', 'oreze': 'oreze: tarcze i włócznie', 'misa': 'misa: zimny ogień', 'barykada': 'barykada',
            'zebra': 'zebra: żebra smoka', 'gniazdo': 'gniazdo: smocze jaja', 'kolumna': 'kolumna: zwalona', 'dlon': 'dlon: ręka olbrzyma', 'glowa': 'glowa: głowa olbrzyma',
            'palenisko': 'palenisko: olbrzymów', 'sople': 'sople: skała', 'stojak': 'stojak: skóry', 'drogowskaz': 'drogowskaz: runy'}

if __name__ == '__main__':
    run('world_seat_set_frost_01', 'mrozne', PAL, BUILD, '#CBD5E2', ('#9FB0C8', '#4F6286'),
        'Ozdoby siedzib: zestaw mroźny v01 (14 elementów, czerwony gracz 5 studów)', 4, (320, 263), CAPTIONS,
        ['rycerz1', 'misa', 'dlon', 'drogowskaz', 'glowa', 'sople'], FOLD, ('bryla',))
