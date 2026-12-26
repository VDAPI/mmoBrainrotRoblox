"""Ozdoby siedzib, zestaw dziki v01 (world_seat_set_wild_01): 21 props that dress the rims of bare plazas and Elite
places in the Meadows, Duskwood, on the coast and in Ashen. One GLB, each piece its own object `dzikie_<piece>` with its
origin at its foot; the game places every piece on its own (Data/WorldModels `pieces`).

    /tmp/bpyenv/bin/python build_wild.py --glb                      the GLB
    /tmp/bpyenv/bin/python build_wild.py --work slup wilk           quick sheets to /tmp/ozd (close, above, 30 studs)
    /tmp/bpyenv/bin/python build_wild.py --final                    the catalogue montage
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from wspolne import *  # noqa: E402,F403
from wspolne import TAU, X, Matrix, Vector, arc, at, barrel, beam, begin, bone, box, boxr, chain, crate, curve, cyl, cyl_tip  # noqa: E402
from wspolne import egg, ell, flames, glyph, hull, lantern, lathe, lerps, loft, log, mound, mtx, prism, rad, ring, rock  # noqa: E402
from wspolne import band, rope, run, sack, shingles, spiral, torus, tube, up, wheel  # noqa: E402

PAL = {
    'kora': '#5A4130', 'kora2': '#46352A', 'drewno': '#6E4A2E', 'deski': '#8A6240', 'belki': '#4E3422', 'sloj': '#C9A574',
    'stare': '#83715C', 'martwe': '#6F665C', 'martwe2': '#575049', 'dach': '#7A3F2E', 'listwy': '#5E3024', 'kolo': '#5C3B24',
    'kamien': '#8E8C88', 'kamien2': '#A7A49D', 'k_dark': '#5E5C59', 'mech': '#54733E', 'mech2': '#6C8748', 'ziemia': '#5B4A38',
    'szczelina': '#1C1714', 'kosc': '#D9CDB2', 'kosc2': '#B9A98A', 'zweglone': '#4A433D', 'zweglone2': '#6E645A',
    'lina': '#A98F66', 'metal': ('#33333A', {'rough': 0.5, 'metal': 0.5}), 'zloto': ('#D9A93F', {'rough': 0.35, 'metal': 0.6}),
    'ogien': ('#FFC46A', {'emit': 2.2}), 'plomien': ('#FF7A1F', {'emit': 1.7}), 'zar': ('#FF5A14', {'emit': 1.6}),
    'runa': ('#7FE3D0', {'emit': 1.3}), 'runa2': ('#FF8A3C', {'emit': 1.4}), 'urok': ('#79F26A', {'emit': 1.9}),
    'szklo_z': ('#3F9A58', {'rough': 0.2}), 'szklo_b': ('#B8742C', {'rough': 0.2}), 'szklo_n': ('#3D6C9E', {'rough': 0.2}),
    'wosk': '#E9DFC4', 'grzyb': '#B5533C', 'grzyb2': '#E4D7BC', 'papier': '#E2D6B8', 'skora': '#6B3D28',
    'plotno': '#D8CBAC', 'czerwien': '#93402F', 'granat': '#34506B', 'ochra': '#C48A35', 'fiolet': '#6A4A73', 'worek': '#B9A27A',
    'siano': '#D6B55E', 'siano2': '#B38F43', 'popiol': '#57504B', 'popiol2': '#3E3936', 'bazalt': '#4B4A52', 'bazalt2': '#393840',
    'bazalt3': '#62616A', 'jajo': '#C9C08E', 'jajo2': '#7C8F6B', 'plamka': '#6B4B32', 'piasek': '#C9B78A',
    'muszla': '#E3B98F', 'muszla2': '#B96F4C', 'muszla3': '#F2DCCB', 'glon': '#4D7A4A', 'glon2': '#2F5B49', 'koral': '#D2694B',
    'woda': ('#3E7F8C', {'rough': 0.12}), 'jablko': '#B8402C', 'glina': '#A9603C',
}


# ================================================================ 1 slup: a trunk post with claw marks
def slup():
    def R(a, z):
        flare = 0.95 * math.exp(-max(z, 0) / 0.8) * (0.55 + 0.45 * math.cos(5 * a + 0.6))
        return 1.32 - 0.02 * z + flare + 0.07 * math.sin(6 * a + 0.7 * z)

    def pt(a, z, off=0.0):
        r = R(a, z) + off
        return (r * math.cos(a) + 0.03 * z, r * math.sin(a), z)
    n = 13
    zs = [-0.7, 0.0, 0.5, 1.2, 2.4, 4.4, 6.6, 8.6]
    rr = random.Random(4)
    rings = [[pt(TAU * i / n, z) for i in range(n)] for z in zs]
    rings.append([pt(TAU * i / n, 9.3 + rr.uniform(-0.5, 0.5), -0.05) for i in range(n)])
    rings.append([(0.3 + 0.5 * math.cos(TAU * i / n), 0.5 * math.sin(TAU * i / n), 8.5) for i in range(n)])
    loft('kora', rings, lambda c, nr, i: 'sloj' if i >= n * 8 else ('kora2' if (i * 7) % 11 < 3 else None))
    # the broken crown: long splinters
    for k, (a, h, w) in enumerate(((0.3, 2.6, 0.5), (1.5, 1.5, 0.45), (2.7, 3.5, 0.55), (3.9, 1.2, 0.4), (5.0, 2.0, 0.45))):
        b0 = Vector(pt(a, 8.4, -0.38))
        tube('sloj' if k % 2 else 'kora', [b0, b0 + Vector((0.05, 0, h * 0.6)), b0 + Vector((0.3 * math.cos(a), 0.2 * math.sin(a), h))],
             [w, w * 0.62, 0], 4, seed=k)
    # the bark torn off in front: pale wood, its edge ragged
    f = -math.pi / 2

    def patch(m, pts, off, deep=-0.12):
        """pts: outline rows [(z, a0, a1)] drawn proud of the trunk."""
        rows = []
        for z, a0, a1 in pts:
            row = [pt(a0 + (a1 - a0) * k / 4, z, off) for k in range(5)]
            rows.append(row + [pt(a1, z, deep), pt(a0, z, deep)])
        loft(m, rows)
    patch('sloj', [(1.7, f - 0.12, f + 0.1), (2.5, f - 0.62, f + 0.4), (3.6, f - 0.78, f + 0.72), (5.0, f - 0.7, f + 0.8), (6.3, f - 0.82, f + 0.62),
                   (7.3, f - 0.4, f + 0.5), (8.0, f - 0.05, f + 0.18)], 0.05)

    def gouge(z0, z1, a0, a1, w):
        rows, lip = [], []
        for k in range(7):
            t = k / 6
            z, a = z0 + (z1 - z0) * t, a0 + (a1 - a0) * t + 0.05 * math.sin(math.pi * t)
            ww = w * math.sin(math.pi * (0.06 + 0.9 * t)) ** 0.6
            rows.append([pt(a - ww, z, 0.1), pt(a + ww, z, 0.1), pt(a + ww, z, -0.1), pt(a - ww, z, -0.1)])
            lip.append([pt(a + ww, z, 0.06), pt(a + ww, z, 0.2), pt(a + ww + 0.05, z, 0.06)])
        loft('szczelina', rows)
        loft('deski', lip)
    for j in range(4):   # one great swipe down across the wood, a second lower
        gouge(7.35 - 0.28 * abs(j - 1), 4.0 - 0.2 * abs(j - 1), f - 0.62 + j * 0.3, f - 0.3 + j * 0.3, 0.085)
    for j in range(3):
        gouge(3.55, 2.35 + 0.15 * j, f - 0.3 + j * 0.24, f - 0.42 + j * 0.24, 0.06)
    # peeled bark hanging off, chips and moss at the foot
    tube('kora2', [pt(f + 0.85, 6.4, 0.0), pt(f + 0.9, 5.7, 0.35), pt(f + 0.98, 4.4, 0.42), pt(f + 1.0, 3.6, 0.8)], [0.3, 0.42, 0.36, 0], 5, ell=0.25)
    tube('kora2', [pt(f - 0.9, 5.3, 0.0), pt(f - 1.0, 4.4, 0.3), pt(f - 1.05, 3.3, 0.35)], [0.26, 0.34, 0], 5, ell=0.25)
    for k in range(8):
        a = f + rr.uniform(-1.1, 1.1)
        r = rr.uniform(2.6, 3.7)
        box('sloj' if k % 2 else 'kora2', (r * math.cos(a), r * math.sin(a), 0.1), (rr.uniform(0.6, 1.2), 0.3, 0.14), (0, rr.uniform(-0.2, 0.2), rr.uniform(0, 3)))
    # a cut stub of a branch, shelf mushrooms
    cyl('kora', pt(0.25, 6.0, -0.4), (2.7, 0.75, 6.9), 0.42, 7, 0.34)
    cyl('sloj', (2.62, 0.72, 6.86), (2.74, 0.77, 6.92), 0.3, 7)
    for k, (a, z) in enumerate(((2.6, 2.6), (2.9, 3.4), (2.45, 4.1))):
        with at(pt(a, z, -0.05), (0, 0, a)):
            lathe('grzyb2', [(0.5 - 0.06 * k, 0), (0.56 - 0.06 * k, 0.1), (0.2, 0.26)], 8)
    for a, r in ((2.2, 1.9), (4.0, 1.9), (0.7, 1.9), (5.6, 2.0)):
        rock('mech', (r * math.cos(a), r * math.sin(a), 0.05), (0.75, 0.55, 0.35), int(a * 10), 10)


# ================================================================ 2 wilk: a howling wolf carved from the boulder it sits on
def wilk():
    stone = lambda c, n, i: 'kamien2' if n.z > 0.55 and c.z > 3 else ('mech' if n.z > 0.75 else None)  # noqa: E731
    rock('k_dark', (0, 0.1, 0.1), (3.4, 2.7, 0.95), 5, 18, up('mech', 0.8), sq=0.55, rot=(0, 0, 0.1))
    box('kamien', (0, 0, 1.4), (4.6, 3.4, 1.9), (0, 0, 0.0), ch=0.24, taper=(0.95, 0.95))
    with at((0.25, 0.1, 2.15), (0, 0, rad(-62)), 1.06):   # it looks along its -Y; turned so its side shows
        body = curve([(0, 1.75, 0.75), (0, 1.05, 1.45), (0, 0.15, 2.4), (0, -0.5, 3.25), (0, -0.8, 4.05)], 2)
        tube('kamien', body, lerps([0.75, 1.2, 1.28, 1.12, 0.95, 0.7], len(body)), 10, stone, ell=1.12)
        # the ruff: rows of carved tufts
        for row, (y, z, r, ln) in enumerate(((-0.66, 3.75, 0.84, 0.95), (-0.42, 3.15, 1.06, 1.05), (-0.1, 2.55, 1.2, 1.0))):
            for k in range(7):
                a = TAU * (k + 0.5 * (row % 2)) / 7
                p = Vector((r * math.cos(a), y + r * 0.85 * math.sin(a), z + 0.25 * math.sin(a)))
                q = p + Vector((0.42 * math.cos(a), 0.42 * math.sin(a) + 0.1, -ln))
                cyl_tip('kamien' if (k + row) % 2 else 'kamien2', p + (p - q) * 0.12, q, 0.4, 4)
        # the head raised in a howl: a blunt muzzle, the jaw a little open, the ears laid back and free of the ruff
        with at((0, -0.86, 4.3), (rad(-42), 0, 0)):   # -Y along the muzzle, now up
            loft('kamien2', [[(0.62 * math.cos(a) * w, y, 0.55 * math.sin(a) * h + dz) for a in [TAU * (i + 0.5) / 8 for i in range(8)]]
                             for y, w, h, dz in ((0.75, 0.75, 0.85, 0.0), (0.2, 1.2, 1.15, 0.05), (-0.35, 1.08, 1.0, 0.02), (-0.7, 0.72, 0.68, -0.02),
                                                 (-1.3, 0.58, 0.54, -0.04), (-1.62, 0.42, 0.40, -0.02))])
            loft('kamien', [[(x * w, y, z + dz) for x, z in ((-0.4, 0.0), (0.4, 0.0), (0.26, -0.22), (-0.26, -0.22))]
                            for y, w, dz in ((-0.2, 1.1, -0.36), (-0.75, 0.9, -0.52), (-1.32, 0.6, -0.66))])
            boxr('szczelina', -0.25, 0.25, -1.1, -0.3, -0.48, -0.2)
            box('szczelina', (0, -1.6, 0.1), (0.36, 0.16, 0.24))
            for s in (-1, 1):
                hull('kamien', [(s * 0.14, 0.05, 0.42), (s * 0.74, 0.12, 0.22), (s * 0.5, 0.62, 0.25), (s * 0.22, 0.55, 0.42), (s * 0.62, 0.72, 1.62)])
                hull('szczelina', [(s * 0.27, 0.0, 0.60), (s * 0.62, 0.03, 0.48), (s * 0.58, 0.45, 1.22), (s * 0.44, 0.3, 0.6)])
                box('szczelina', (s * 0.58, -0.42, 0.22), (0.14, 0.34, 0.12), (0, 0, s * 0.35))
                cyl_tip('kamien2', (s * 0.24, -1.4, -0.14), (s * 0.23, -1.42, -0.42), 0.09, 4)
        # legs
        for s in (-1, 1):
            tube('kamien', [(s * 0.62, -0.45, 2.45), (s * 0.68, -0.95, 1.5), (s * 0.64, -1.0, 0.45), (s * 0.64, -1.05, 0.05)], [0.55, 0.4, 0.32, 0.36], 7, stone)
            ell('kamien', (s * 0.64, -1.3, 0.16), (0.38, 0.55, 0.3), 8, 4, paint=stone)
            ell('kamien', (s * 0.95, 0.95, 1.05), (0.52, 1.05, 1.05), 9, 5, (rad(20), 0, 0), stone)
            ell('kamien', (s * 1.02, -0.15, 0.2), (0.36, 0.75, 0.3), 8, 4, paint=stone)
        tl = curve([(0, 1.7, 0.65), (1.0, 1.95, 0.45), (1.75, 1.2, 0.42), (1.8, 0.0, 0.42), (1.45, -1.15, 0.4)], 2)
        tube('kamien2', tl, lerps([0.42, 0.55, 0.62, 0.52, 0.05], len(tl)), 6, seed=2)
    # the plinth's band: a claw rune between two moons, faintly alight
    glyph('pazur', mtx((0, -1.66, 1.6), (rad(-3), 0, 0)), 0.95)
    glyph('ksiezyc', mtx((-1.35, -1.66, 1.6), (rad(-3), 0, 0)), 0.85)
    glyph('ksiezyc', mtx((1.35, -1.66, 1.6), (rad(-3), math.pi, 0)), 0.85)
    for k, (x, y, s) in enumerate(((-3.0, -1.2, 0.8), (3.1, 0.6, 0.95), (-2.5, 1.9, 0.7), (2.3, -2.0, 0.55))):
        rock('kamien' if k % 2 else 'k_dark', (x, y, 0.1), (s, s * 0.85, s * 0.7), 20 + k, 11, up('mech', 0.8))


# ================================================================ 3 kosci: a bone heap under a horned beast's skull
def beast_skull(s=1.0):
    """A great bull's skull, its snout to -Y; the eyes at the sides, long and beastly."""
    N = 10
    prof = [(1.15, 0.72, 0.62, 0.05), (0.55, 1.18, 0.95, 0.05), (-0.15, 1.3, 0.98, 0.0), (-0.75, 0.92, 0.78, -0.1), (-1.7, 0.66, 0.6, -0.28),
            (-2.6, 0.72, 0.5, -0.42), (-3.0, 0.52, 0.3, -0.5)]
    with at(s=s):
        loft('kosc', [[(w * math.cos(a), y, h * math.sin(a) + dz) for a in [TAU * (i + 0.5) / N for i in range(N)]] for y, w, h, dz in prof])
        for q in (-1, 1):
            with at((q * 1.08, -0.42, 0.18), (0, 0, q * rad(-24))):
                torus('kosc', 0.4, 0.13, mtx((0, 0, 0), (0, math.pi / 2, 0)), 8, 3)
                ell('szczelina', (0.02 * q, 0, 0), (0.16, 0.4, 0.4), 8, 4)
            # nostrils: two long slots down the muzzle
            hull('szczelina', [(q * 0.1, -2.0, 0.2), (q * 0.4, -2.35, 0.02), (q * 0.1, -2.95, -0.25), (q * 0.42, -2.85, -0.3), (q * 0.1, -2.4, 0.13), (q * 0.12, -2.5, -0.4)])
            for k in range(5):
                box('kosc2', (q * 0.5, -0.9 - 0.34 * k, -0.85 - 0.02 * k), (0.24, 0.27, 0.34))
            h = curve([(q * 1.0, 0.55, 0.45), (q * 2.0, 0.75, 0.6), (q * 3.1, 0.35, 0.9), (q * 3.6, -0.45, 1.9), (q * 3.35, -0.9, 2.9)], 2)
            tube('kosc2', h, lerps([0.5, 0.46, 0.38, 0.24, 0], len(h)), 6, lambda c, n, i: 'zweglone' if i >= 6 * 6 else None)
            torus('zweglone2', 0.5, 0.1, mtx((q * 1.12, 0.57, 0.46), (0, math.pi / 2, 0)), 8, 4)
        hull('szczelina', [(0.05, -1.3, 0.52), (-0.05, -1.3, 0.52), (0.1, 0.2, 0.98), (-0.16, 0.5, 0.98), (0, -0.6, 0.86), (0.02, 0.4, 0.8)])  # a crack


def rib(m, base, out, h, r, side, lean=0.0, n=5):
    c = curve([base, (base[0] + lean * 0.4, base[1] + side * out * 0.75, base[2] + h * 0.42), (base[0] + lean * 0.8, base[1] + side * out, base[2] + h * 0.75),
               (base[0] + lean, base[1] + side * out * 0.55, base[2] + h)], 2)
    tube(m, c, lerps([r, r * 0.95, r * 0.75, 0], len(c)), n)


def kosci():
    mound('ziemia', 4.3, 3.2, 1.1, 3)
    with at((0.1, -0.5, 2.35), (rad(16), rad(-7), rad(10)), 1.12):
        beast_skull()
    for k, (a, b_, r) in enumerate((((-3.6, -1.9, 0.5), (-0.4, -2.5, 0.75), 0.24), ((3.9, -1.0, 0.35), (1.0, -2.7, 0.7), 0.26), ((-2.9, 0.9, 0.8), (0.4, 1.8, 1.35), 0.27),
                                    ((3.2, 1.6, 0.5), (1.0, 0.4, 1.7), 0.24), ((2.2, -2.9, 0.15), (4.3, -2.6, 0.2), 0.18))):
        bone('kosc' if k % 2 else 'kosc2', a, b_, r)
    for k, (x, y, rz, s) in enumerate(((-3.2, 0.9, 0.5, 0.95), (-1.9, 1.7, 0.3, 1.1), (-0.5, 2.0, 0.1, 1.15), (0.9, 1.9, -0.1, 1.0))):   # a rib cage behind
        with at((x, y, 0.2), (0, 0, rz), s):
            rib('kosc', (0, 0, 0), 1.0, 4.6, 0.24, 1 if k % 2 else -1, 0.5)
    # vertebrae rolled off the heap, a jaw
    for k, (x, y) in enumerate(((-3.3, -2.6), (3.0, 2.3), (-1.2, -3.2))):
        with at((x, y, 0.3), (0.5 * k, 0.4, k)):
            lathe('kosc2', [(0.32, -0.25), (0.26, 0), (0.32, 0.25)], 7)
            box('kosc2', (0, 0.42, 0), (0.18, 0.7, 0.3))
            box('kosc2', (0, 0, 0), (1.0, 0.2, 0.25))
    for q in (-1, 1):
        tube('kosc', [(1.3 + 0.1 * q, -3.6 + 0.1 * q, 0.2), (0.5 + 0.2 * q, -3.3 + 0.42 * q, 0.25), (-0.4, -3.2 + 0.5 * q, 0.35), (-0.7, -3.15 + 0.55 * q, 0.9)], [0.13, 0.18, 0.22, 0.14], 5)
    for k in range(4):
        a = 0.6 + k * 1.7
        rock('mech' if k % 2 else 'k_dark', (3.6 * math.cos(a), 2.7 * math.sin(a), 0.15), (0.6, 0.5, 0.35), 40 + k, 9)


# ================================================================ 4 palisada: the wreck of a stockade
def palisada():
    rr = random.Random(12)
    mound('ziemia', 7.6, 1.5, 0.6, 8, 16)
    broken = {3: 4.4, 5: 2.4, 6: 5.0}
    for k in range(9):
        x = -6.2 + k * 1.5
        lean = rr.uniform(-0.07, 0.07) + (0.16 if k > 6 else 0)
        m = 'drewno' if k % 3 else 'kora'
        h = broken.get(k, 7.4 + rr.uniform(-0.6, 0.6))
        foot = Vector((x, rr.uniform(-0.12, 0.12), -0.7))
        if k in (4,):
            continue   # the breach
        top = foot + Vector((lean * h, rr.uniform(-0.25, 0.25), h + 0.7))
        cyl(m, foot, top, 0.72, 7, 0.66)
        if k in broken:
            for j in range(4):
                a = TAU * j / 4 + k
                p = top + Vector((0.32 * math.cos(a), 0.32 * math.sin(a), -0.3))
                cyl_tip('sloj', p, p + Vector((0.1, 0, rr.uniform(0.7, 1.6))), 0.3, 4)
        else:
            d = (top - foot).normalized()
            lathe('sloj', [(0.62, 0), (0.05, 1.35)], 8, wsp_along(top, top + d))
    for z in (2.0, 5.3):   # the rails: whole on the left, snapped over the breach
        beam('belki', (-6.8, 0.8, z), (-1.0 if z < 3 else -2.3, 0.8, z + 0.1), 0.42, 0.36)
        beam('belki', (2.4 if z < 3 else 3.9, 0.8, z), (6.6, 0.9, z - 0.15), 0.42, 0.36)
    cyl_tip('sloj', (-1.8, 0.8, 2.1), (-0.8, 0.85, 1.9), 0.24, 4)
    for x in (-6.2, -4.7, 5.8):
        for z in (2.05, 5.35):
            torus('lina', 0.8, 0.09, mtx((x, 0.1, z), (rad(12), 0, 0)), 7, 3)
    # two stakes thrown forward, a third against the rest
    for a, b_, r in (((-0.6, -0.5, 0.45), (-3.6, -5.2, 0.5), 0.62), ((1.6, -4.3, 0.5), (4.9, -0.9, 0.95), 0.6)):
        a, b_ = Vector(a), Vector(b_)
        log('drewno', a, b_, r, 8)
        d = (b_ - a).normalized()
        lathe('sloj', [(r * 0.98, 0), (0.05, 1.3)], 8, wsp_along(b_, b_ + d))
    # a shield left under it, split planks, stones
    with at((3.3, -1.0, 1.35), (rad(62), 0, rad(14))):
        lathe('deski', [(1.35, -0.1), (1.35, 0.06), (0.5, 0.2)], 14, paint=lambda c, n, i: 'czerwien' if 28 <= i or (14 <= i < 28 and i % 14 < 7) else None)
        torus('metal', 1.35, 0.09, None, 14, 4)
        ell('metal', (0, 0, 0.2), (0.38, 0.38, 0.26), 8, 4)
    for k in range(5):
        beam('sloj' if k % 2 else 'drewno', (rr.uniform(-2, 3), rr.uniform(-4, -1.4), 0.1), (rr.uniform(-2, 3), rr.uniform(-4, -1.4), 0.16), 0.3, 0.12)
    for k in range(6):
        rock('k_dark' if k % 2 else 'kamien', (-6 + k * 2.4, -1.1 + 0.4 * (k % 2), 0.1), (0.65, 0.5, 0.45), 60 + k, 10)


def wsp_along(a, b_):
    from wspolne import along
    return along(a, b_)


# ================================================================ 5 krag: the witch's ring of crooked poles, her green lantern
def krag():
    rr = random.Random(21)
    R = 4.3
    tops = []
    for k in range(7):
        a = -math.pi / 2 + rad(38) + k * rad(284) / 6   # open to the front
        x, y = R * math.cos(a), R * math.sin(a)
        h = (5.6, 6.8, 5.4, 9.2, 6.0, 7.0, 5.2)[k]
        s = 1 if k % 2 else -1
        tx, ty = -math.sin(a) * s, math.cos(a) * s
        P = [(x, y, -0.6), (x + tx * 0.35, y + ty * 0.35, h * 0.3), (x - tx * 0.45, y - ty * 0.45, h * 0.62), (x + tx * 0.25, y + ty * 0.25, h * 0.86)]
        if k == 3:   # the tallest curls over the ring like a crook
            P += [(0.0 + x * 0.9, y * 0.9, h * 1.0), (x * 0.55 + 0.1, y * 0.62, h * 1.06), (0.15, y * 0.36, h * 0.98), (0.1, y * 0.24, h * 0.86), (0.05, y * 0.34, h * 0.8)]
        else:
            P += [(x + tx * 0.9 - x * 0.12, y + ty * 0.9 - y * 0.12, h)]
        c = curve(P, 2)
        tube('martwe' if k % 2 else 'kora', c, lerps([0.36, 0.3, 0.26, 0.22, 0.16, 0.12] if k != 3 else [0.46, 0.4, 0.34, 0.3, 0.26, 0.22, 0.18, 0.14, 0.1], len(c)), 5, jit=0.12, seed=k)
        top = Vector(c[-1]) if k != 3 else Vector(c[8])
        tops.append(top)
        if k != 3:   # a crooked twig
            q = Vector(c[5])
            tube('kora2', [q, q + Vector((-tx * 0.7, -ty * 0.7, 0.5)), q + Vector((-tx * 0.9, -ty * 0.9, 1.3))], [0.13, 0.1, 0], 4)
        rock('k_dark', (x * 1.03, y * 1.03, 0.05), (0.6, 0.5, 0.35), 80 + k, 8, up('mech', 0.7))
        torus('czerwien', 0.33, 0.1, mtx(Vector(c[3]) + Vector((0, 0, 0.2))), 6, 3)
    # sagging cords with charms between the poles
    for k in range(6):
        a, b_ = tops[k] - Vector((0, 0, 0.5)), tops[k + 1] - Vector((0, 0, 0.5 if k + 1 != 3 else 3.2))
        if k == 3:
            a = tops[3] - Vector((0, 0, 3.2))
        P = rope('lina', a, b_, 0.7, 0.055, 4, 3)
        for j, i in enumerate((1, 3)):
            p = P[i]
            kind = (k + j) % 4
            cyl('lina', p, p - Vector((0, 0, 0.5)), 0.03, 3)
            q = p - Vector((0, 0, 0.9))
            if kind == 0:     # a hoop with a feather
                torus('kora2', 0.36, 0.07, mtx(q, (math.pi / 2, 0, a.x * 0.2)), 7, 3)
                hull('kosc', [q + Vector(v) for v in ((-0.12, 0, -0.3), (0.12, 0, -0.3), (0.16, 0.03, -0.7), (-0.16, 0.03, -0.7), (0, 0, -1.25))])
            elif kind == 1:   # a bird's long skull
                ell('kosc', q + Vector((0, 0, 0.1)), (0.24, 0.26, 0.24), 5, 3)
                cyl_tip('kosc', q + Vector((0, 0, 0)), q + Vector((0.05, -0.2, -0.75)), 0.15, 5)
            elif kind == 2:   # a little bottle, alight
                lathe('urok', [(0.16, 0), (0.25, 0.15), (0.2, 0.42), (0.08, 0.6)], 5, mtx(q - Vector((0, 0, 0.2))))
            else:             # three carved sticks
                for s in (-0.2, 0, 0.2):
                    cyl('sloj', q + Vector((s, 0, 0.3)), q + Vector((s * 1.4, 0, -0.35 - abs(s))), 0.055, 4)
    # the lantern on the crook, over a stone with her rune
    lantern((0.05, 1.42, 7.45), 1.45, 'urok')
    with at((0, 0.9, 0)):
        rock('kamien', (0, 0, 0.35), (1.5, 1.2, 0.85), 95, 16, up('mech2', 0.93), sq=0.4, rot=(0, 0, 0.2))
        lathe('metal', [(0.35, 1.05), (0.75, 1.3), (0.85, 1.65), (0.72, 1.65), (0.6, 1.4)], 9, cap=(True, False))
        lathe('urok', [(0.7, 1.5), (0.4, 1.56), (0, 1.52)], 9, cap=(True, True))
        for k, (x, y, h) in enumerate(((-1.35, -0.75, 0.75), (1.3, -0.8, 0.55), (-0.85, -1.2, 0.4), (0.9, -1.15, 0.85))):
            cyl('wosk', (x, y, -0.2), (x, y, h), 0.17, 6)
            ell('ogien', (x, y, h + 0.2), (0.09, 0.09, 0.22), 5, 3)
    for k in range(6):   # toadstools round the ring
        a = -math.pi / 2 + rad(30) + rr.uniform(0, rad(300))
        r = R + rr.uniform(-0.9, 0.7)
        h = rr.uniform(0.6, 1.1)
        cyl('grzyb2', (r * math.cos(a), r * math.sin(a), -0.2), (r * math.cos(a) + 0.05, r * math.sin(a), h), 0.12, 5, 0.09)
        lathe('grzyb', [(0.52, h - 0.08), (0.4, h + 0.14), (0, h + 0.34)], 7, mtx((r * math.cos(a) + 0.05, r * math.sin(a), 0)))


# ================================================================ 6 stol: a stump for a table
def bottle(m, c, s=1.0, tall=1.0, rot=(0, 0, 0), cork='sloj'):
    with at(c, rot, s):
        lathe(m, [(0.28, 0), (0.32, 0.6 * tall), (0.11, 0.85 * tall), (0.13, 1.2 * tall)], 7)
        cyl(cork, (0, 0, 1.18 * tall), (0, 0, 1.38 * tall), 0.09, 5)


def stol():
    n = 12
    rr = random.Random(6)

    def R(a, z):
        return 2.0 + 1.25 * math.exp(-max(z, 0) / 0.6) * (0.45 + 0.55 * math.cos(6 * a)) + 0.06 * math.sin(5 * a)
    rings = [[(R(TAU * i / n, z) * math.cos(TAU * i / n), R(TAU * i / n, z) * math.sin(TAU * i / n), z) for i in range(n)] for z in (-0.6, 0.0, 0.5, 1.2, 2.3, 2.62)]
    rings.append([(x * 0.9, y * 0.9, 2.72) for x, y, z in rings[-1]])
    loft('kora', rings, lambda c, nr, i: 'sloj' if i >= 6 * n else ('kora2' if i % 5 == 0 else None))
    for r in (0.65, 1.2):
        torus('deski', r, 0.05, mtx((0.12, 0.1, 2.72)), 10, 3)
    # what stands on it
    bottle('szklo_z', (-1.1, 0.55, 2.7), 1.15, 1.2)
    bottle('szklo_b', (-0.45, 0.95, 2.7), 1.0, 0.85)
    bottle('szklo_n', (0.35, 1.0, 2.7), 1.3, 0.7)
    bottle('szklo_b', (1.05, -0.95, 2.98), 1.0, 1.0, (rad(90), 0, rad(35)))
    lathe('urok', [(0.2, 0), (0.42, 0.25), (0.4, 0.55), (0.12, 0.85), (0.12, 1.1), (0.18, 1.15)], 8, mtx((1.15, 0.45, 2.7)))   # the round flask, alight
    # an open book, a mortar, a candle run down over the edge
    with at((-0.45, -0.75, 2.72), (0, 0, rad(-14))):
        box('skora', (0, 0, 0.06), (1.75, 1.15, 0.1))
        for s in (-1, 1):
            hull('papier', [(s * 0.02, y, z) for y in (-0.5, 0.5) for z in (0.1, 0.26)] + [(s * 0.45, y, 0.34) for y in (-0.5, 0.5)] + [(s * 0.8, y, z) for y in (-0.5, 0.5) for z in (0.1, 0.22)])
            for k in range(3):
                box('kora2', (s * 0.42, 0.28 - 0.27 * k, 0.345), (0.5, 0.06, 0.02), (0, 0, 0))
    lathe('kamien', [(0.28, 0), (0.24, 0.12), (0.42, 0.3), (0.46, 0.6), (0.36, 0.6), (0.3, 0.4)], 9, mtx((0.55, -0.15, 2.7)))
    cyl('kamien2', (0.55, -0.15, 3.1), (0.85, 0.05, 3.75), 0.08, 5, 0.12)
    for x, y, h in ((-1.5, -0.2, 0.75), (-1.35, 0.15, 0.4)):
        cyl('wosk', (x, y, 2.6), (x, y, 2.72 + h), 0.17, 7, 0.14)
        ell('ogien', (x, y, 2.72 + h + 0.2), (0.09, 0.09, 0.22), 5, 3)
    hull('wosk', [(-1.95, -0.35, 2.75), (-1.95, 0.0, 2.75), (-1.35, -0.4, 2.78), (-1.35, 0.1, 2.78), (-2.08, -0.2, 2.1), (-1.98, -0.3, 2.3), (-1.7, -0.2, 2.6)])
    # two log seats, roots, toadstools, moss, an axe-cut slab
    for x, y, h in ((-3.7, -1.3, 1.35), (3.1, -2.2, 1.2)):
        log('kora', (x, y, -0.4), (x + 0.05, y, h), 0.8, 9, 0.74)
        torus('deski', 0.35, 0.04, mtx((x + 0.05, y, h)), 7, 3)
    for k, (a, z) in enumerate(((4.1, 0.9), (4.35, 1.5), (5.4, 1.2), (5.65, 0.7))):
        r = R(a, z)
        with at((r * math.cos(a), r * math.sin(a), z), (0, 0, a)):
            lathe('grzyb', [(0.42, 0), (0.44, 0.08), (0.12, 0.26)], 7, paint=lambda c, n, i: 'grzyb2' if n.z < -0.5 else None)
    for k in range(5):
        a = 0.4 + 1.25 * k
        rock('mech' if k % 2 else 'mech2', (2.7 * math.cos(a), 2.7 * math.sin(a), 0.05), (0.7, 0.6, 0.4), 30 + k, 10)


# ================================================================ 7 drzewo: a twisted dead tree
def drzewo():
    rr = random.Random(3)
    skin = lambda c, n, i: 'martwe2' if i % 7 in (0, 3) else None  # noqa: E731
    trunk = curve([(0, 0, -0.8), (0.1, 0, 0.8), (0.9, 0.1, 3.0), (0.7, -0.2, 5.4), (-0.7, -0.1, 7.6), (-0.9, 0.2, 9.6), (0.3, 0.3, 11.6)], 2)
    rs = lerps([1.9, 1.45, 1.15, 1.05, 0.95, 0.8, 0.55, 0.5], len(trunk))
    tube('martwe', trunk, rs, 10, skin, lobes=(3, 0.2), twist=0.26, seed=2)
    P = [Vector(p) for p in trunk]

    def limb(p0, pts, r, twigs, seed):
        c = curve([p0] + [Vector(p0) + Vector(p) for p in pts], 2)
        tube('martwe', c, lerps([r, r * 0.8, r * 0.5, 0], len(c)), 6, skin, jit=0.12, seed=seed)
        q = random.Random(seed)
        for t in twigs:
            b = c[t]
            d = Vector((q.uniform(-1, 1), q.uniform(-1, 1), q.uniform(0.1, 0.9))).normalized()
            e = b + d * 0.9 + Vector((0, 0, 0.3))
            tube('martwe2', [b, e, e + d * 0.6 + Vector((q.uniform(-0.4, 0.4), 0, 0.7))], [r * 0.38, r * 0.25, 0], 4, seed=seed)
    limb(P[6], [(1.6, -0.6, 0.9), (3.2, -0.5, 0.6), (4.3, -0.2, 1.7), (4.7, 0.5, 3.1)], 0.55, (3, 5, 6), 5)
    limb(P[8], [(-1.4, -0.4, 0.6), (-3.0, -0.8, 1.5), (-3.6, -0.6, 3.0), (-5.0, -1.0, 3.4)], 0.5, (3, 5, 6), 8)
    limb(P[10], [(-0.9, 1.0, 0.8), (-1.6, 2.2, 1.0), (-1.4, 3.0, 2.3)], 0.4, (3, 4), 13)
    limb(P[12], [(0.9, -0.2, 0.9), (1.9, 0.0, 1.0), (2.5, 0.3, 2.4)], 0.42, (2, 4), 17)
    limb(P[12], [(-0.3, 0.2, 1.1), (-1.1, 0.1, 2.0), (-1.0, 0.3, 3.4)], 0.42, (2, 4), 23)
    for k in range(7):   # clutching roots
        a = TAU * k / 7 + 0.25
        l = 2.6 + 1.2 * (k % 3) / 2
        ca, sa = math.cos(a), math.sin(a)
        tube('martwe', [(0.8 * ca, 0.8 * sa, 1.5), (1.7 * ca, 1.7 * sa, 0.55), ((l - 0.6) * ca - 0.4 * sa, (l - 0.6) * sa + 0.4 * ca, 0.3), (l * 1.1 * ca, l * 1.1 * sa, -0.5)],
             [0.6, 0.5, 0.32, 0.12], 6, skin, seed=k)
    # the hollow, shelf mushrooms, moss
    with at((0.5, -1.02, 3.4), (rad(-4), rad(10), rad(6))):
        lathe('martwe2', [(0.8, -0.2), (0.74, 0.12), (0.5, 0.16)], 9, mtx((0, 0, 0), (math.pi / 2, 0, 0)) @ Matrix.Diagonal((0.72, 1.35, 1, 1)))
        lathe('szczelina', [(0.55, 0.1), (0.5, 0.19)], 9, mtx((0, 0, 0), (math.pi / 2, 0, 0)) @ Matrix.Diagonal((0.72, 1.35, 1, 1)))
    for k, (x, y, z) in enumerate(((-0.35, -1.1, 1.6), (-0.15, -1.15, 2.2), (-0.75, -0.85, 5.6), (-0.95, -0.8, 6.2))):
        lathe('grzyb2', [(0.5, 0), (0.54, 0.1), (0.15, 0.24)], 8, mtx((x, y, z)))
    for k in range(4):
        a = 0.8 + k * 1.5
        rock('mech', (2.0 * math.cos(a), 2.0 * math.sin(a), 0.1), (0.8, 0.6, 0.35), 50 + k, 10)


# ================================================================ 8, 9 runy: two rune stones
def menhir(m, prof, seed, paint=None):
    """An upright slab with a flat front: prof = [(z, half width, front y, back y, dx)]."""
    rr = random.Random(seed)
    rings = []
    for z, w, y0, y1, dx in prof:
        j = lambda s=0.08: rr.uniform(-s, s)  # noqa: E731
        c = min(w * 0.45, 0.45)
        rings.append([(dx - w + c, y0, z), (dx + w - c, y0, z), (dx + w + j(), y0 + c * 0.8, z + j()), (dx + w + j(), y1 - c, z + j()), (dx + w - c * 1.3, y1 + j(), z + j()),
                      (dx - w + c * 1.3, y1 + j(), z + j()), (dx - w + j(), y1 - c, z + j()), (dx - w + j(), y0 + c * 0.8, z + j())])
    loft(m, rings, paint)


def moss_top(c, n, i):
    return 'mech' if n.z > 0.6 and c.z > 0.5 else ('kamien2' if n.x > 0.75 else None)


def runa1():
    with at((0, 0, 0), (rad(-4), rad(3), rad(-6))):
        menhir('kamien', [(-0.8, 1.75, -0.85, 0.9, 0), (0.6, 1.85, -0.85, 0.95, 0), (3.2, 1.62, -0.8, 0.85, -0.06), (5.2, 1.72, -0.74, 0.8, 0.05), (6.9, 1.5, -0.66, 0.65, 0.2),
                          (8.0, 1.0, -0.56, 0.5, 0.52), (9.1, 0.42, -0.4, 0.3, 0.85)], 4, moss_top)
        glyph('slimak', mtx((0.12, -0.75, 5.95), (rad(-3), 0, 0)), 1.9)
        glyph('grot', mtx((0.02, -0.84, 4.05), (rad(-2), 0, 0)), 1.35)
        glyph('fala', mtx((0.0, -0.87, 2.4), (0, 0, 0)), 1.35)
        # a chipped shoulder and a crack
        hull('k_dark', [(-1.75, -0.6, 4.7), (-1.72, 0.1, 5.4), (-1.35, -0.8, 5.0), (-1.45, -0.6, 5.7), (-1.7, 0.3, 4.6), (-1.5, -0.2, 4.3)])
        tube('szczelina', [(1.3, -0.8, 1.2), (0.95, -0.88, 0.75), (1.1, -0.88, 0.3), (0.8, -0.86, -0.1)], [0, 0.06, 0.08, 0.06], 4)
    for k in range(9):   # a kerb of small stones, moss
        a = -math.pi / 2 + (k - 4) * 0.62
        rock(('k_dark', 'kamien', 'kamien2')[k % 3], (2.5 * math.cos(a), 0.1 + 2.0 * math.sin(a), 0.1), (0.62, 0.48, 0.5), 70 + k, 10, up('mech2', 0.85))
    for x, y in ((-1.4, 1.3), (1.6, 1.2)):
        rock('mech', (x, y, 0.15), (0.9, 0.6, 0.45), 90 + int(x * 3), 10)


def runa2():
    """Broken: the foot stands aslant, its head lies before it."""
    with at((-0.6, 0.6, 0), (rad(9), rad(-8), rad(8))):
        menhir('k_dark', [(-1.0, 1.6, -0.75, 0.85, 0), (0.8, 1.7, -0.75, 0.9, 0), (3.0, 1.62, -0.7, 0.8, 0), (4.4, 1.5, -0.66, 0.75, 0.05)], 9,
               lambda c, n, i: 'mech' if n.z > 0.6 and c.z < 3 else None)
        hull('kamien', [(-1.35, -0.6, 4.35), (1.45, -0.6, 4.4), (1.4, 0.7, 4.5), (-1.3, 0.7, 4.3), (-0.9, -0.3, 5.7), (-0.3, 0.3, 5.1), (0.8, 0.1, 4.8)])
        glyph('oko', mtx((0.0, -0.76, 3.3), (0, 0, 0)), 1.7)
        glyph('brama', mtx((0.0, -0.78, 1.55), (0, 0, 0)), 1.45)
    with at((1.9, -2.6, 0.62), (rad(-76), rad(0), rad(-28))):   # the head, its face up
        menhir('k_dark', [(-1.1, 1.4, -0.6, 0.6, 0.0), (0.3, 1.3, -0.6, 0.6, 0.05), (1.4, 0.95, -0.52, 0.5, 0.1), (2.0, 0.4, -0.3, 0.3, 0.2)], 15)
        glyph('szczyt', mtx((0.05, -0.62, 0.15)), 1.6)
    for k in range(8):
        a = 0.3 + k * 0.8
        rock(('kamien', 'k_dark')[k % 2], ((2.3 + 0.7 * (k % 3)) * math.cos(a) - 0.3, 0.3 + (1.9 + 0.5 * (k % 2)) * math.sin(a), 0.1), (0.55, 0.45, 0.4), 110 + k, 9, up('mech2', 0.8))
    rock('mech', (-2.0, -0.4, 0.1), (1.1, 0.8, 0.45), 130, 10)
    rock('mech', (0.9, 1.6, 0.1), (1.2, 0.7, 0.5), 131, 10)


# ================================================================ 10 zarnik: a ritual brazier
def zarnik():
    lathe('k_dark', [(3.0, -0.6), (2.9, 0.32), (2.7, 0.45)], 12, jit=0.03, seed=2)
    lathe('kamien', [(2.2, 0.4), (2.15, 0.72), (2.0, 0.82)], 12, jit=0.02, seed=3)
    for k in range(6):   # runes on the step's top, glowing like the coals
        a = -math.pi / 2 + TAU * k / 6
        glyph(('grot', 'ksiezyc', 'szczyt')[k % 3], mtx((2.44 * math.cos(a), 2.44 * math.sin(a), 0.45), (0, 0, a + math.pi / 2)) @ mtx((0, 0, 0), (rad(-90), 0, 0)), 0.52, 'runa2')
    for k in range(3):   # beast's legs
        a = -math.pi / 2 + rad(60) + TAU * k / 3
        ca, sa = math.cos(a), math.sin(a)
        c = curve([(1.1 * ca, 1.1 * sa, 4.0), (1.75 * ca, 1.75 * sa, 3.2), (1.05 * ca, 1.05 * sa, 1.9), (1.45 * ca, 1.45 * sa, 1.0)], 2)
        tube('metal', c, lerps([0.26, 0.36, 0.2, 0.24], len(c)), 5)
        for j in (-1, 0, 1):
            b = a + j * 0.45
            tube('metal', [(1.45 * ca, 1.45 * sa, 1.05), (1.45 * ca + 0.35 * math.cos(b), 1.45 * sa + 0.35 * math.sin(b), 1.12), (1.45 * ca + 0.62 * math.cos(b), 1.45 * sa + 0.62 * math.sin(b), 0.8)], [0.17, 0.14, 0], 4)
    lathe('metal', [(0.35, 3.05), (1.0, 3.3), (1.75, 4.0), (2.0, 4.75), (2.15, 4.85), (2.15, 5.1), (1.8, 5.1), (1.6, 4.6)], 10)
    for k in range(7):   # the rim's horns
        a = TAU * k / 7
        tube('metal', [(1.98 * math.cos(a), 1.98 * math.sin(a), 4.9), (2.4 * math.cos(a), 2.4 * math.sin(a), 5.2), (2.42 * math.cos(a), 2.42 * math.sin(a), 6.0)], [0.2, 0.15, 0], 4)
    for k in range(3):
        a = -math.pi / 2 + rad(120) * k
        c = (2.08 * math.cos(a), 2.08 * math.sin(a), 4.35)
        torus('zloto', 0.32, 0.08, mtx(c, (math.pi / 2, 0, a + math.pi / 2)), 8, 3)
    rr = random.Random(5)
    lathe('zar', [(1.7, 4.8), (1.1, 5.12), (0, 5.25)], 10, cap=(True, True))
    for k in range(9):
        a, r = TAU * k / 9, 1.15 + 0.3 * (k % 2)
        rock('popiol2', (r * math.cos(a), r * math.sin(a), 5.1), (0.4, 0.34, 0.3), 140 + k, 6)
    flames((0, 0, 5.05), 1.35, 3.6, 9)
    for k, (a, h) in enumerate(((-0.75, 0.9), (-0.95, 0.5), (3.7, 0.7), (3.95, 1.1), (1.5, 0.6))):   # offerings of wax
        x, y = 3.3 * math.cos(a), 3.3 * math.sin(a)
        cyl('wosk', (x, y, -0.3), (x, y, h), 0.22, 6, 0.18)
        ell('ogien', (x, y, h + 0.22), (0.1, 0.1, 0.24), 5, 3)


# ================================================================ 11 wywerna: a scorched wyvern's skeleton
def wywerna():
    mound('popiol', 8.2, 3.6, 0.55, 5, 18, jit=0.16)
    spine = curve([(-8.0, 1.6, 0.25), (-6.0, 0.4, 0.45), (-3.6, 0.6, 1.5), (-0.8, 0.5, 3.3), (1.8, 0.0, 3.5), (3.8, -0.6, 2.3), (5.4, -1.4, 1.5), (6.4, -1.7, 1.35)], 3)
    S = [Vector(p) for p in spine]
    tube('zweglone', S, lerps([0.05, 0.16, 0.28, 0.34, 0.34, 0.28, 0.26, 0.26], len(S)), 6)
    for i in range(3, len(S) - 1):   # vertebrae with their thorns
        t = (S[i + 1] - S[i - 1]).normalized()
        k = 0.35 + 0.65 * math.sin(math.pi * min(1, i / 17))
        with at(S[i], (0, 0, math.atan2(t.y, t.x))):
            box('zweglone2', (0, 0, 0), (0.34, 0.74 * k + 0.2, 0.62 * k))
            hull('zweglone2', [(0.16, 0.08, 0.2 * k), (0.16, -0.08, 0.2 * k), (-0.16, 0, 0.2 * k), (-0.34, 0, 1.25 * k + 0.1)])
    for j, i in enumerate((8, 9, 10, 11, 12, 13)):   # the ribs
        w = (1.35, 1.75, 2.0, 2.0, 1.75, 1.3)[j]
        for s in (-1, 1):
            if (j, s) == (4, -1):
                continue
            p = S[i]
            low = 0.9 if (j + s) % 3 == 0 else -0.1
            c = curve([p, p + Vector((0.1, s * w * 0.8, -0.35)), (p.x + 0.3, p.y + s * w, p.z * 0.5), (p.x + 0.5, p.y + s * w * 0.72, low)], 2)
            tube('kosc2' if (j + s) % 2 else 'zweglone2', c, lerps([0.22, 0.22, 0.18, 0.07], len(c)), 4)
    # the skull: long beaked jaws, back-swept horns
    with at((6.9, -1.85, 1.35), (rad(0), rad(14), rad(74)), 1.15):   # its snout along local -Y -> the world's +X
        N = 8
        loft('zweglone2', [[(w * math.cos(a), y, h * math.sin(a) + dz) for a in [TAU * (i + 0.5) / N for i in range(N)]]
                           for y, w, h, dz in ((0.7, 0.42, 0.4, 0.0), (0.2, 0.72, 0.58, 0.08), (-0.35, 0.66, 0.5, 0.05), (-0.9, 0.42, 0.34, -0.05), (-2.0, 0.28, 0.24, -0.12), (-2.5, 0.12, 0.16, -0.3))])
        loft('zweglone', [[(x * w, y, z + dz) for x, z in ((-0.5, 0.06), (0.5, 0.06), (0.36, -0.14), (-0.36, -0.14))] for y, w, dz in ((0.2, 1.1, -0.62), (-1.0, 0.8, -0.86), (-2.2, 0.35, -1.0))])
        for s in (-1, 1):
            ell('szczelina', (s * 0.62, -0.3, 0.2), (0.12, 0.25, 0.17), 6, 4, (0, 0, s * 0.3))
            tube('zweglone', [(s * 0.45, 0.45, 0.35), (s * 0.75, 1.3, 0.75), (s * 0.7, 2.3, 0.95)], [0.24, 0.17, 0], 5)
            tube('zweglone', [(s * 0.6, 0.3, 0.05), (s * 1.0, 0.9, 0.0), (s * 1.05, 1.5, 0.05)], [0.16, 0.11, 0], 4)
            for k in range(4):
                cyl_tip('kosc', (s * (0.36 - 0.05 * k), -0.85 - 0.38 * k, -0.24), (s * (0.36 - 0.05 * k), -0.9 - 0.38 * k, -0.58), 0.09, 4)
            for k in range(3):
                cyl_tip('kosc', (s * (0.34 - 0.06 * k), -1.0 - 0.42 * k, -0.78), (s * (0.34 - 0.06 * k), -1.0 - 0.42 * k, -0.5), 0.07, 4)

    # wings: one still raised, its fingers splayed; the other fallen flat
    def wing(sh, el, wr, tips, shred):
        tube('zweglone2', [sh, el], [0.3, 0.22], 6)
        ell('zweglone2', el, (0.36, 0.36, 0.36), 6, 3)
        tube('zweglone2', [el, wr], [0.24, 0.18], 6)
        ell('zweglone2', wr, (0.3, 0.3, 0.3), 6, 3)
        F = []
        for tp in tips:
            mid = Vector(wr).lerp(Vector(tp), 0.5) + Vector((0, 0, 0.55))
            c = curve([wr, mid, tp], 2)
            tube('zweglone', c, lerps([0.16, 0.13, 0.03], len(c)), 4)
            F.append(c)
        cyl_tip('kosc', wr, Vector(wr) + Vector((0.25, -0.3, 0.8)), 0.13, 4)
        for a, b_ in zip(F, F[1:]):   # scorched rags of the membrane at the wrist
            if shred:
                q0, q1 = Vector(a[2]), Vector(b_[2])
                w0 = Vector(wr)
                m1 = (Vector(a[1]) + Vector(b_[1])) / 2
                o = Vector((0.03, 0.05, 0.02))
                hull('popiol2', [w0, q0, q1, m1 + (m1 - w0) * 0.4, w0 + o, q0 + o, q1 + o])
    wing(S[13], (1.8, 1.4, 6.2), (-0.8, 2.6, 8.4), [(-7.0, 4.2, 5.2), (-5.6, 4.6, 2.4), (-3.0, 4.6, 0.4), (-0.2, 4.0, 0.0)], True)
    wing((2.6, -0.5, 2.8), (2.2, -2.6, 1.6), (-0.3, -3.9, 0.7), [(-5.8, -4.0, 0.15), (-4.6, -2.7, 0.2), (-2.6, -2.2, 0.15)], False)
    for k, (x, y) in enumerate(((-1.6, -1.2), (0.6, 1.0), (3.2, 1.8), (-4.2, -1.0))):   # embers in the ash
        rock('zar' if k < 3 else 'popiol2', (x, y, 0.5), (0.45, 0.35, 0.18), 160 + k, 8)
        rock('popiol2', (x + 0.5, y + 0.25, 0.42), (0.7, 0.5, 0.3), 170 + k, 9)


# ================================================================ 12 gniazdo: a nest on the ground, speckled eggs
def gniazdo():
    rr = random.Random(31)
    lathe('ziemia', [(2.9, -0.5), (2.4, 0.3), (0, 0.35)], 12)
    for lay, (R, z, cnt) in enumerate(((3.1, 0.2, 12), (2.95, 0.65, 11), (2.75, 1.1, 10), (3.35, 0.5, 7))):
        for k in range(cnt):
            a = TAU * k / cnt + lay * 0.3 + rr.uniform(-0.1, 0.1)
            l = rr.uniform(0.5, 0.7)
            r0, r1 = R + rr.uniform(-0.25, 0.1), R + rr.uniform(0.0, 0.5)
            p, q = (r0 * math.cos(a - l), r0 * math.sin(a - l), z + rr.uniform(-0.12, 0.12)), (r1 * math.cos(a + l), r1 * math.sin(a + l), z + rr.uniform(0.05, 0.5))
            tube(('martwe', 'kora', 'stare', 'kora2')[(k + lay) % 4], [p, (Vector(p) + Vector(q)) / 2 * 1.06, q], [0.19, 0.21, 0.07], 4, seed=k)
    ell('siano2', (0, 0, 0.55), (2.5, 2.5, 0.45), 12, 4, jit=0.08)
    for k in range(9):
        a = rr.uniform(0, TAU)
        tube('siano', [(2.1 * math.cos(a), 2.1 * math.sin(a), 0.9), (2.7 * math.cos(a + 0.2), 2.7 * math.sin(a + 0.2), 1.35), (3.3 * math.cos(a + 0.3), 3.3 * math.sin(a + 0.3), 1.0)], [0.1, 0.09, 0], 3)
    for j, (x, y, rot, s, m) in enumerate((((-0.95), 0.1, (rad(12), rad(-14), 0), 1.0, 'jajo'), (0.85, 0.55, (rad(-10), rad(12), 1), 1.12, 'jajo2'),
                                            (0.35, -0.95, (rad(20), rad(8), 2), 0.92, 'jajo'))):
        with at((x, y, 0.65), rot, s):
            egg(m, (0, 0, 0), 0.98, 2.3, 11, 7)
            q = random.Random(40 + j)
            for k in range(25):   # a quail's freckles: many, small, all over (never a pair of large ones)
                a, t = k * 2.39996 + q.uniform(-0.25, 0.25), 0.3 + 0.64 * (k + 0.5) / 25
                r = 0.98 * math.sqrt(1 - (2 * t - 1) ** 2) * (1.07 - 0.22 * t)
                sz = q.uniform(0.06, 0.13)
                nz = (2 * t - 1)
                M = Matrix.Translation((r * math.cos(a), r * math.sin(a), t * 2.3)) @ Matrix.Rotation(a, 4, 'Z') @ Matrix.Rotation(-math.asin(nz), 4, 'Y')
                hull('plamka', [(-0.1, sz * math.cos(TAU * v / 4), 1.2 * sz * math.sin(TAU * v / 4)) for v in range(4)] + [(0.045, 0, 0)], M)
    # a hatched shell over the edge, feathers
    egg('jajo', (3.3, -2.4, 0.62), 0.85, 2.0, 10, 6, (rad(82), 0, rad(-20)), cut=0.55, jag=0.2, seed=4, wall='kosc')
    for k, (a, l) in enumerate(((0.2, 1.8), (2.4, 2.1), (3.9, 1.6))):
        with at((2.9 * math.cos(a), 2.9 * math.sin(a), 1.2), (rad(-20), rad(18) * (1 if k % 2 else -1), a)):
            prism(('granat', 'ochra', 'granat')[k], [(-0.05, 0), (0.05, 0), (0.32, 0.5 * l), (0.24, 0.85 * l), (0, l), (-0.22, 0.7 * l), (-0.24, 0.4 * l)], 0.05)
            box('kosc', (0, 0, 0.45 * l), (0.05, 0.09, l))


# ================================================================ 13 zarzewie: an ember vent
def zarzewie():
    lathe('zar', [(4.5, -0.5), (4.3, 0.2), (2.7, 1.15), (1.55, 1.95), (1.0, 1.6), (0, 1.5)], 14, cap=(True, True))
    rr = random.Random(17)
    H = lambda r: 0.42 + 2.55 * max(0, 1 - r / 5.0) ** 1.15  # noqa: E731
    for tier, (r0, r1, cnt) in enumerate(((1.25, 2.55, 7), (2.75, 4.5, 10))):   # basalt plates, fire in the gaps
        for k in range(cnt):
            a0 = TAU * (k + 0.5 * tier) / cnt + 0.045 + rr.uniform(0, 0.03)
            a1 = TAU * (k + 1 + 0.5 * tier) / cnt - 0.045 - rr.uniform(0, 0.03)
            d = rr.uniform(-0.12, 0.28)
            pts = []
            for r in (r0, r1 + rr.uniform(-0.25, 0.4)):
                for a in (a0, (a0 + a1) / 2, a1):
                    rr_ = r * (1.04 if a not in (a0, a1) else 1)
                    pts += [(rr_ * math.cos(a), rr_ * math.sin(a), H(r) + d + (0.18 if r == r0 else 0)), (rr_ * math.cos(a), rr_ * math.sin(a), max(-0.6, H(r) - 1.3))]
            hull(('bazalt2', 'bazalt', 'popiol2')[(k + tier) % 3], pts, paint=up('bazalt3', 0.93) if k % 3 == 0 else None)
    for k in range(7):   # the crater's teeth, bent outward
        a = TAU * k / 7 + 0.2
        h = (1.9, 1.1, 2.6, 1.3, 2.1, 0.9, 1.6)[k]
        ca, sa = math.cos(a), math.sin(a)
        tube('bazalt2', [(1.55 * ca, 1.55 * sa, 1.6), (1.6 * ca, 1.6 * sa, 2.3 + h * 0.3), (2.0 * ca, 2.0 * sa, 2.3 + h)], [0.62, 0.45, 0], 5, jit=0.15, seed=k)
    flames((0, 0, 1.6), 0.95, 2.6, 5, count=4)
    for k in range(7):
        a = 0.5 + k * 0.93
        r = 4.9 + 0.45 * (k % 2)
        rock('bazalt' if k % 3 else 'bazalt2', (r * math.cos(a), r * math.sin(a), 0.12), (0.6, 0.5, 0.45), 200 + k, 9)
        if k % 3 == 0:
            rock('zar', (r * 0.93 * math.cos(a + 0.2), r * 0.93 * math.sin(a + 0.2), 0.15), (0.3, 0.26, 0.2), 210 + k, 7)


# ================================================================ 14 bazalt: fallen basalt columns
def hexcol(a, b_, r, m, turn=0.0, tilt=0.12, seed=1):
    q = random.Random(seed)
    L = (Vector(b_) - Vector(a)).length
    M = wsp_along(a, b_)
    t = [q.uniform(-tilt, tilt) for _ in range(2)]
    R = [ring((0, 0), rr_, rr_, 6, turn, z) for rr_, z in ((r, 0), (r, L - 0.14), (r * 0.88, L))]
    R[1] = [(x, y, z + t[0] * x + t[1] * y) for x, y, z in R[1]]
    R[2] = [(x, y, z + t[0] * x + t[1] * y) for x, y, z in R[2]]
    d = X().to_3x3() @ (Vector(b_) - Vector(a)).normalized()
    loft(m, R, lambda c, n, i: 'bazalt3' if abs(n.dot(d)) > 0.9 else ('bazalt2' if m == 'bazalt' and i % 6 in (1, 4) and i < 12 else None), M)


def bazalt():
    r = 0.92
    hs = {(0, 0): 8.4, (1, 0): 6.9, (-1, 0): 7.2, (2, 0): 5.0, (-2, 0): 4.4, (0, 1): 9.6, (1, 1): 8.0, (-1, 1): 6.3, (-2, 1): 5.4, (0, -1): 5.6, (1, -1): 3.6, (2, -1): 2.4,
          (-1, -1): 3.4, (3, -1): 1.2, (-3, 0): 2.3, (-2, -1): 1.5}
    for k, ((q, s), h) in enumerate(hs.items()):   # the organ pipes still standing
        x = r * math.sqrt(3) * (q + (s % 2) * 0.5) * 1.02
        y = r * 1.5 * s * 1.02 + 1.4
        hexcol((x, y, -0.7), (x + 0.03 * h * 0.5, y, h), r, 'bazalt2' if k % 3 == 0 else 'bazalt', 0.5, 0.16, k)
    # fallen forward, broken into drums
    for k, (a, b_) in enumerate((((-3.7, -1.7, 0.75), (-1.0, -3.6, 0.78)), ((-0.55, -3.9, 0.76), (1.1, -4.9, 0.72)), ((0.9, -1.8, 0.8), (4.4, -2.7, 0.74)),
                                 ((4.95, -2.95, 0.72), (6.3, -3.5, 0.6)), ((-0.6, -1.6, 1.9), (2.4, -2.9, 1.95)))):
        hexcol(a, b_, 0.86, 'bazalt' if k % 2 else 'bazalt2', 0.5 if k != 4 else 0.2, 0.2, 30 + k)
    hexcol((4.6, 0.3, -0.5), (5.6, -0.2, 1.6), 0.85, 'bazalt', 0.3, 0.2, 40)
    for k in range(9):
        a = -2.9 + k * 0.42
        rock('bazalt2' if k % 2 else 'bazalt3', (4.6 * math.cos(a), -1.0 + 4.2 * math.sin(a), 0.08), (0.5, 0.42, 0.36), 230 + k, 8)


# ================================================================ 15 lup: smuggled loot
def lup():
    # the open chest, coins heaped over its lip
    with at((-1.2, -0.4, 0), (0, 0, rad(-12))):
        boxr('drewno', -1.7, 1.7, -1.05, 1.05, 0.0, 1.5)
        for x in (-1.72, -0.0, 1.72):
            boxr('metal', x - 0.16, x + 0.16, -1.12, 1.12, 0.0, 1.55)
        boxr('metal', -1.76, 1.76, -1.12, 1.12, 1.4, 1.58)
        box('zloto', (0, -1.15, 1.2), (0.55, 0.12, 0.65), ch=0.05)
        ell('zloto', (0, -0.05, 1.45), (1.5, 0.85, 0.62), 10, 4, jit=0.09, seed=3)
        with at((0, 1.05, 1.55), (rad(-68), 0, 0)):   # the vaulted lid thrown back
            n = 6
            rings = [[(x, 1.05 - 1.05 * math.cos(math.pi * i / n) - 0.0, 0.72 * math.sin(math.pi * i / n)) for i in range(n + 1)] for x in (-1.7, 1.7)]
            loft('deski', [[(x, -2.1 + y, z) for x, y, z in rg] for rg in rings], cap=(True, True))
            for x in (-1.6, 0, 1.6):
                rg = [[(xx, -2.1 + 1.05 - 1.12 * math.cos(math.pi * i / n), 0.8 * math.sin(math.pi * i / n)) for i in range(n + 1)] for xx in (x - 0.17, x + 0.17)]
                loft('metal', rg)
        for k in range(6):
            q = random.Random(k)
            with at((q.uniform(-1.3, 1.3), -1.3 - q.uniform(0, 0.9), 0.08), (q.uniform(-0.3, 0.3), 0, 0)):
                lathe('zloto', [(0.24, -0.05), (0.24, 0.05)], 6)
        # a goblet, a string of pearls, gems
        lathe('zloto', [(0.22, 0), (0.07, 0.12), (0.07, 0.4), (0.3, 0.6), (0.34, 1.0), (0.26, 1.0), (0.2, 0.7)], 8, mtx((0.95, -0.2, 1.8), (0.25, 0.3, 0)))
        for x, y, z, m in ((-0.7, -0.35, 2.05, 'szklo_z'), (0.2, -0.55, 2.0, 'jablko'), (-0.1, 0.2, 2.15, 'szklo_n')):
            rock(m, (x, y, z), (0.27, 0.24, 0.27), 5, 8)
    crate((2.0, 1.4, 0), (2.5, 2.3, 2.1), rad(8))
    crate((2.15, 1.35, 2.1), (1.9, 1.8, 1.6), rad(-14))
    barrel((-2.9, 1.9, -0.05), 1.25)
    barrel((3.9, -1.3, 0.98), 1.0, (rad(90), 0, rad(62)))
    # rolled carpets leaning on the crates, bottles in straw
    for k, (a, b_, m) in enumerate((((0.1, 0.4, 0.1), (0.6, 2.0, 5.2), 'czerwien'), ((0.75, 0.0, 0.1), (1.2, 1.4, 4.6), 'granat'))):
        log(m, a, b_, 0.4, 9, end='plotno')
        for t in (0.12, 0.88):
            p = Vector(a).lerp(Vector(b_), t)
            q = Vector(a).lerp(Vector(b_), t + 0.05)
            cyl('zloto', p, q, 0.44, 8)
    with at((1.3, -2.3, 0), (0, 0, rad(20))):   # a broken crate of bottles
        boxr('deski', -1.0, 1.0, -0.65, 0.65, 0, 0.7)
        boxr('siano', -0.9, 0.9, -0.55, 0.55, 0.6, 0.8)
        for x, m in ((-0.6, 'szklo_z'), (0.0, 'szklo_b'), (0.6, 'szklo_z')):
            bottle(m, (x, 0.05 * x, 0.55), 1.0, 0.9)
        for sy in (-1, 1):
            boxr('drewno', -1.08, 1.08, sy * 0.68 - 0.07, sy * 0.68 + 0.07, 0.45, 0.72)
    sack((-3.6, -0.7, -0.05), 0.95, 0.4)
    # an old net over the crates, its cork floats
    for k in range(4):
        x = 1.0 + 0.62 * k
        tube('lina', [(x - 0.1, 0.12, 0.7), (x, 0.16, 2.15), (x + 0.1, 0.36, 3.7), (x, 1.8, 3.85)], 0.06, 3)
    for z, y in ((1.2, 0.1), (1.9, 0.12), (2.8, 0.34), (3.4, 0.33)):
        cyl('lina', (0.85, y, z), (3.05, y, z + 0.1), 0.05, 3)
    for k in range(4):
        ell('czerwien', (0.95 + 0.66 * k, 0.05, 0.62 + 0.1 * (k % 2)), (0.22, 0.18, 0.22), 5, 3)
    torus('lina', 0.55, 0.2, mtx((-0.1, -3.0, 0.15)), 9, 4)
    # the smuggler's shuttered lantern on the barrel
    lantern((-2.9, 1.9, 4.65), 1.05)


# ================================================================ 16 muszla: a giant shell, weed over it
def muszla():
    mound('piasek', 5.0, 3.6, 0.75, 9, 16)
    with at((-0.2, 0.4, 3.45), (rad(-8), rad(-8), rad(-34)), 1.12):   # a coiled shell on its edge, the spiral to the front
        turns, per = 3.25, 13
        n = int(turns * per)
        path, radii = [], []
        for i in range(n + 1):
            t = i / n * turns
            g = 0.4 ** (turns - t)
            a = -math.pi / 2 + TAU * (t - turns) + rad(14)
            path.append((2.0 * g * math.cos(a), -1.15 * (1 - g), 2.0 * g * math.sin(a)))
            radii.append(1.32 * g)
        tube('muszla', path, radii, 9, lambda c, nr, i: 'muszla2' if (i // 9) % 3 == 0 else None, ell=1.05)
        for i in range(n - 14, n - 1, 2):   # thorns along the outer whorl
            p = Vector(path[i])
            o = Vector((p.x, 0, p.z)).normalized()
            q = p + o * radii[i] * 0.9
            cyl_tip('muszla3', q, q + o * 0.85, 0.32, 5)
        e = Vector(path[-1])   # the flared lip and the rosy mouth
        M = wsp_along(e, e + (e - Vector(path[-2])).normalized())
        lathe('muszla3', [(1.2, -0.3), (1.5, 0.15), (1.85, 0.5), (1.6, 0.52), (1.2, 0.2), (1.0, 0.02)], 12, M)
        lathe('koral', [(1.45, 0.38), (0.75, 0.1), (0, 0.05)], 12, M, cap=(False, False), recalc=False)
    # weed: ribbons over the shell and on the sand
    for k, P in enumerate(([(-3.0, -1.9, 0.4), (-2.3, -1.75, 1.3), (-2.9, -1.3, 2.4), (-2.3, -0.9, 3.5), (-2.75, -0.6, 4.4)], [(-3.6, -0.7, 0.4), (-3.3, -0.4, 1.8), (-3.3, 0.6, 3.2), (-3.0, 1.6, 2.4)],
                          [(3.2, -2.4, 0.5), (3.0, -2.9, 0.75), (1.9, -3.2, 0.6), (0.8, -3.4, 0.35)], [(-3.8, -1.2, 0.4), (-3.4, -2.0, 0.7), (-2.4, -2.4, 0.6), (-1.6, -2.9, 0.3)])):
        c = curve(P, 2)
        tube('glon' if k % 2 else 'glon2', c, lerps([0.3, 0.42, 0.36, 0.42, 0.05], len(c)), 4, ell=0.22, jit=0.2, seed=k)
    for k in range(7):   # upright weed behind
        a = 0.5 + k * 0.38
        x, y = 4.0 * math.cos(a), 2.7 * math.sin(a)
        h = 1.6 + 0.7 * (k % 3)
        tube('glon' if k % 2 else 'glon2', [(x, y, 0.1), (x + 0.2, y, h * 0.4), (x - 0.15, y, h * 0.75), (x + 0.15, y, h)], [0.2, 0.26, 0.2, 0], 4, ell=0.3, roll=k)
    # a starfish, barnacles, a small clam, stones
    with at((-2.9, -2.5, 0.62), (rad(-12), 0, 0.3)):
        for k in range(5):
            a = TAU * k / 5
            hull('ochra', [(0.2 * math.cos(a + 1.2), 0.2 * math.sin(a + 1.2), 0), (0.2 * math.cos(a - 1.2), 0.2 * math.sin(a - 1.2), 0), (0, 0, 0.24), (0.85 * math.cos(a), 0.85 * math.sin(a), 0.02), (0.4 * math.cos(a), 0.4 * math.sin(a), 0.2)])
    for k, (x, y, s) in enumerate(((3.9, -1.0, 0.75), (-4.1, 0.9, 0.6), (2.6, 2.6, 0.7))):
        rock('k_dark', (x, y, 0.3), (s, s * 0.8, s * 0.7), 250 + k, 10)
        for j in range(3):
            a = j * 2.1 + k
            lathe('muszla3', [(0.17, 0), (0.08, 0.2)], 5, mtx((x + 0.35 * s * math.cos(a), y + 0.35 * s * math.sin(a), 0.3 + 0.62 * s)))


# ================================================================ 17 lodz: the ribs of a broken boat
def lodz():
    mound('piasek', 8.0, 3.4, 0.7, 14, 18)
    with at((0, 0, 0.55), (rad(-13), rad(-3), 0)):
        keel = curve([(-6.4, 0, 0.15), (-3, 0, 0.0), (0, 0, 0.0), (3.6, 0, 0.1), (5.9, 0, 0.9), (7.2, 0, 2.9), (7.5, 0, 5.6)], 2)
        tube('belki', keel, 0.34, 4, roll=math.pi / 4, ell=1.0)
        ell('belki', (7.5, 0, 5.75), (0.5, 0.34, 0.5), 7, 4)

        def sect(x):
            t = max(0.0, min(1, (x + 7.5) / 14.5))
            w = 2.75 * math.sin(math.pi * (0.16 + 0.78 * t)) ** 0.7
            z0 = 0.05 + (0.9 * max(0, (x - 3) / 3) ** 2)
            return w, 3.9 + 0.5 * max(0, x / 5), z0

        def rp(x, s, u):
            w, h, z0 = sect(x)
            return Vector((x, s * w * math.sin(u * math.pi / 2) ** 0.8, z0 + (h - z0) * (1 - math.cos(u * math.pi / 2)) ** 0.9 * (1 if u < 1 else 1)))
        xs = [-5.6, -3.9, -2.2, -0.5, 1.2, 2.9, 4.6]
        cutn = {(-1, 1): 0.62, (-1, 2): 0.8, (-1, 4): 0.45, (1, 0): 0.75}
        for i, x in enumerate(xs):
            for s in (-1, 1):
                e = cutn.get((s, i), 1.0)
                c = [rp(x, s, e * j / 5) for j in range(6)]
                if e == 1.0:
                    c.append(c[-1] + Vector((0, -s * 0.05, 0.55)))
                tube('stare' if (i + s) % 3 else 'drewno', c, [0.27] * (len(c) - 1) + [0.2 if e == 1 else 0.06], 4, roll=math.pi / 4)
        # strakes: the far side still planked in part, the near side torn
        def strake(s, u, x0, x1, m, brk=0.0):
            nseg = max(1, int((x1 - x0) / 1.7))
            for side in (0,):
                P = [x0 + (x1 - x0) * j / nseg for j in range(nseg + 1)]
                rows = []
                for j, x in enumerate(P):
                    uu0, uu1 = u - 0.075, u + 0.075
                    if brk and j == nseg:
                        uu0, uu1 = u - 0.01, u + 0.05
                    a, b_ = rp(x, s, uu0), rp(x, s, uu1)
                    o = Vector((0, s * 0.3, -0.12))
                    o2 = o * 1.55
                    rows.append([a + o, b_ + o, b_ + o2, a + o2])
                loft(m, rows)
        for u, x0, x1, m, b_ in ((0.3, -5.9, 4.6, 'deski', 0), (0.47, -5.9, 5.0, 'stare', 0), (0.64, -4.3, 4.8, 'deski', 0), (0.81, -2.6, 5.1, 'stare', 1), (0.95, 0.8, 5.3, 'deski', 0)):
            strake(1, u, x0, x1, m, b_)
        for u, x0, x1, m, b_ in ((0.3, -5.9, 2.4, 'stare', 1), (0.47, -5.9, -1.4, 'deski', 1), (0.47, 2.6, 5.0, 'stare', 0), (0.64, 3.0, 5.1, 'deski', 0), (0.81, 3.4, 5.3, 'stare', 0)):
            strake(-1, u, x0, x1, m, b_)
        for x in (-2.2, 1.2):   # a thwart and its broken twin
            a, b_ = rp(x, 1, 0.66), rp(x, -1, 0.66)
            beam('drewno', a, a.lerp(b_, 1.0 if x > 0 else 0.55), 0.75, 0.16, roll=math.pi / 2)
    # weed, a barrel in the sand, loose planks, an oar
    for k in range(6):
        x = -5.5 + k * 1.9
        y = -2.4 - 0.4 * (k % 2)
        tube('glon' if k % 2 else 'glon2', [(x, y, 0.4), (x + 0.7, y - 0.35, 0.6), (x + 1.4, y - 0.1, 0.35)], [0.12, 0.36, 0], 4, ell=0.25, seed=k)
    barrel((-1.6, -3.1, 0.55), 0.95, (rad(68), 0, rad(24)))
    beam('stare', (1.6, -3.6, 0.35), (5.2, -2.6, 0.55), 0.6, 0.14, roll=0.1)
    beam('deski', (2.8, -3.9, 0.3), (4.6, -4.3, 0.25), 0.5, 0.14, roll=0.1)
    cyl('sloj', (-6.6, -2.2, 0.35), (-3.4, -3.3, 0.6), 0.12, 6)
    prism('sloj', [(-0.28, 0), (0.28, 0), (0.34, 1.0), (0.16, 1.5), (-0.16, 1.5), (-0.34, 1.0)], 0.1, wsp_along((-3.4, -3.3, 0.6), (-1.9, -3.8, 0.7)))
    for k in range(5):
        rock('kamien' if k % 2 else 'k_dark', (-6.4 + 3.1 * k, 2.6 + 0.3 * (k % 2), 0.2), (0.6, 0.5, 0.4), 260 + k, 9)


# ================================================================ 18 towary: a merchant's goods
def towary():
    # a pallet and what is stacked on it
    for y in (-1.3, 0, 1.3):
        boxr('belki', -3.4, 3.4, y - 0.2, y + 0.2, -0.4, 0.2)
    for k in range(7):
        boxr('deski' if k % 2 else 'stare', -3.4 + k * 0.98, -3.4 + k * 0.98 + 0.9, -1.75, 1.75, 0.2, 0.36)
    crate((-2.1, 0.45, 0.36), (2.4, 2.4, 2.2), 0.05)
    crate((-2.0, 0.55, 2.56), (1.8, 1.7, 1.5), rad(-12))
    barrel((0.35, 0.75, 0.36), 1.3)
    barrel((2.35, 0.55, 0.36), 1.12)
    # bolts of cloth across the barrels' front, striped ends
    for k, (x, z, m, m2) in enumerate(((0.0, 0.72, 'czerwien', 'ochra'), (0.0, 1.42, 'granat', 'plotno'), (-0.05, 2.05, 'ochra', 'czerwien'))):
        a, b_ = Vector((-0.75 + x, -0.95 - 0.0 * k, z)), Vector((1.75 + x, -0.95, z))
        log(m, a, b_, 0.36, 9, end='plotno')
        for t in (0.18, 0.78):
            cyl(m2, a.lerp(b_, t), a.lerp(b_, t + 0.09), 0.39, 7)
    # amphorae leaning before the pallet, a basket of apples, an open sack of grain
    for x, y, rx, ry, s in ((2.7, -1.1, -0.1, 0.12, 1.1), (3.7, -0.6, -0.12, 0.2, 0.95)):
        with at((x, y, 0.0), (rx, ry, 0), s):
            lathe('glina', [(0.15, -0.1), (0.5, 0.6), (0.72, 1.4), (0.62, 2.0), (0.24, 2.45), (0.24, 2.9), (0.36, 3.0)], 10,
                  paint=lambda c, n, i: 'plotno' if 20 <= i < 30 and i % 2 else None)
            for q in (-1, 1):
                tube('glina', [(q * 0.24, 0, 2.8), (q * 0.7, 0, 2.6), (q * 0.6, 0, 2.0)], 0.09, 4)
    with at((-1.0, -2.6, 0)):
        lathe('lina', [(0.8, -0.1), (1.0, 0.85), (1.06, 0.95), (0.9, 0.95), (0.85, 0.7)], 10, paint=lambda c, n, i: 'sloj' if i % 2 else None)
        for k in range(8):
            a = TAU * k / 6
            r = 0.52 if k < 6 else 0.2
            rock('jablko' if k % 3 else 'siano', (r * math.cos(a), r * math.sin(a), 0.95 if k < 6 else 1.25), (0.36, 0.36, 0.33), 300 + k, 7)
    sack((-3.2, -1.9, -0.05), 1.05, 0.3, open_='siano')
    sack((-4.35, -0.6, -0.05), 1.0, 1.2)
    # a tarpaulin half off the crates, a lantern on top, scales' little chest
    P = [(-3.55, 1.85, 1.2), (-3.3, 1.72, 3.95), (-2.0, 1.55, 4.2), (-0.9, 1.65, 4.0), (-0.55, 1.95, 1.6)]
    Q = [(-3.5, 0.2, 2.6), (-3.0, 0.3, 4.12), (-2.0, 0.35, 4.2), (-1.1, 0.35, 4.1), (-0.72, 0.4, 3.0)]
    R_ = [(x, 2.35, max(0.4, z - 2.8)) for x, y, z in P]
    loft('plotno', [[Vector(p) for p in r] + [Vector(p) - Vector((0, 0.05, 0.12)) for p in r[::-1]] for r in (Q, P, R_)])
    lantern((-2.0, 0.1, 6.0), 0.95)
    with at((0.4, 0.75, 3.09), (0, 0, 0.3)):
        boxr('skora', -0.6, 0.6, -0.4, 0.4, 0, 0.65)
        boxr('zloto', -0.64, 0.64, -0.44, 0.44, 0.38, 0.48)
        box('zloto', (0, -0.45, 0.38), (0.22, 0.08, 0.26))


# ================================================================ 19 studnia: a stone well under its roof
def studnia():
    rr = random.Random(8)
    lathe('k_dark', [(3.1, -0.6), (3.05, 0.12), (2.85, 0.2)], 14, jit=0.03, seed=4)
    for lay in range(3):   # courses of rough blocks
        n = 11
        for k in range(n):
            a0 = TAU * (k + 0.5 * (lay % 2)) / n + 0.03
            a1 = a0 + TAU / n - 0.06
            o = 2.15 + rr.uniform(-0.03, 0.1)
            z0, z1 = 0.1 + 0.68 * lay, 0.1 + 0.68 * lay + 0.63
            hull(('kamien', 'k_dark', 'kamien', 'kamien2')[(k * 3 + lay) % 4], [(r * math.cos(a), r * math.sin(a), z) for a in (a0, a1) for r, zz in ((1.5, 0), (o, 0)) for z in (z0, z1)])
    lathe('szczelina', [(1.93, 0.1), (1.93, 2.0), (1.55, 2.0), (1.55, 1.5)], 11)   # the mortar, dark, behind the joints
    lathe('woda', [(1.54, 1.3), (1.54, 1.56)], 13)
    for k in range(11):
        a0, a1 = TAU * k / 11 + 0.02, TAU * (k + 1) / 11 - 0.02
        t = rr.uniform(-0.03, 0.05)
        hull('kamien2' if k % 3 else 'kamien', [(r * math.cos(a), r * math.sin(a), z) for a in (a0, a1) for r, z in ((1.45, 2.12), (2.38, 2.12), (1.5, 2.45 + t), (2.3, 2.45 + t))])
    for s in (-1, 1):   # posts, braces, the windlass
        beam('drewno', (s * 1.95, 0, 2.3), (s * 1.95, 0, 6.6), 0.46, ch=0.08)
        beam('drewno', (s * 1.95, 0, 5.1), (s * 0.95, 0, 6.35), 0.26)
        for q in (-1, 1):
            beam('belki', (s * 1.95, 0, 5.6), (s * 1.95, q * 1.35, 6.4), 0.24)
        beam('belki', (s * 1.95, -1.75, 6.45), (s * 1.95, 1.75, 6.45), 0.32)
        prism('stare', [(-1.5, 6.55), (1.5, 6.55), (0, 8.15)], 0.16, mtx((s * 1.98, 0, 0), (0, 0, math.pi / 2)))
    beam('belki', (-2.7, 0, 6.5), (2.7, 0, 6.5), 0.36)
    beam('belki', (-2.85, 0, 8.32), (2.85, 0, 8.32), 0.34)
    shingles('dach', -2.75, 2.75, (0, 8.25), (2.15, 6.2), 3, 6, 5, 'listwy')
    log('drewno', (-1.75, 0, 4.4), (1.75, 0, 4.4), 0.3, 8)
    for k in range(4):
        torus('lina', 0.33, 0.1, mtx((-0.3 + 0.2 * k, 0, 4.4), (0, math.pi / 2, 0)), 7, 3)
    cyl('metal', (1.7, 0, 4.4), (2.6, 0, 4.4), 0.09, 6)
    beam('metal', (2.55, 0, 4.4), (2.55, -0.62, 3.95), 0.14)
    cyl('sloj', (2.5, -0.6, 3.96), (3.1, -0.6, 3.96), 0.12, 6)
    cyl('lina', (0, -0.3, 4.4), (0, -0.3, 3.55), 0.06, 4)
    tube('metal', [(-0.42, -0.3, 2.95), (-0.3, -0.3, 3.45), (0, -0.3, 3.62), (0.3, -0.3, 3.45), (0.42, -0.3, 2.95)], 0.05, 4)
    with at((0, -0.3, 2.2)):
        lathe('deski', [(0.38, 0), (0.48, 0.8), (0.4, 0.8), (0.36, 0.6)], 9, paint=lambda c, n, i: 'drewno' if i % 2 and i < 9 else None)
        for z in (0.12, 0.58):
            band('metal', 0.41 + 0.12 * z, z, 0.12, 9)
    lantern((-1.95, -1.75, 6.32), 0.85)
    # a second bucket, moss, stones and a tuft of flowers
    with at((2.4, -2.3, -0.05), (0, 0.0, 0)):
        lathe('deski', [(0.5, 0), (0.64, 1.0), (0.54, 1.0), (0.5, 0.75)], 9, paint=lambda c, n, i: 'drewno' if i % 2 and i < 9 else None)
        band('metal', 0.56, 0.2, 0.14, 9, 0.58)
        lathe('woda', [(0.53, 0.7), (0.53, 0.8)], 9)
        tube('metal', [(-0.6, 0, 1.0), (-0.5, 0.15, 0.4), (0, 0.72, 0.35), (0.5, 0.15, 0.4), (0.6, 0, 1.0)], 0.04, 3)
    for k in range(6):
        a = 0.7 + k * 1.02
        rock(('mech', 'kamien', 'mech2')[k % 3], (2.95 * math.cos(a), 2.95 * math.sin(a), 0.15), (0.65, 0.5, 0.34), 320 + k, 9)


# ================================================================ 20 wozek: a hay cart
def wozek():
    with at((0, 0, 2.05), (0, rad(9), 0)):   # rests on its shafts (+X)
        for y in (-1.45, 1.45):
            beam('belki', (-3.3, y, 0), (6.0, y * 0.72, 0), 0.32, 0.36)
        for k in range(8):
            x = -3.1 + k * 0.82
            boxr('deski' if k % 2 else 'stare', x - 0.38, x + 0.38, -1.75, 1.75, 0.16, 0.3)
        for s in (-1, 1):   # ladder sides, leaning out
            for z, o in ((0.95, 0.25), (1.85, 0.5)):
                beam('drewno', (-3.3, s * (1.7 + o), z), (3.1, s * (1.7 + o), z), 0.2, 0.22)
            for k in range(6):
                x = -3.05 + k * 1.2
                beam('drewno', (x, s * 1.7, 0.2), (x, s * 2.28, 2.1), 0.18, 0.2)
        beam('belki', (0.0, -2.0, -0.32), (0.0, 2.0, -0.32), 0.4)
        # the load: a deep heap with tufts
        ell('siano', (-0.1, 0, 1.7), (3.35, 2.1, 1.95), 11, 6, jit=0.09, seed=5, paint=lambda c, n, i: 'siano2' if i % 5 == 0 else None)
        rr = random.Random(2)
        for k in range(20):
            a, t = rr.uniform(0, TAU), rr.uniform(0.15, 1.25)
            d = Vector((math.cos(a) * math.sin(t), math.sin(a) * math.sin(t), math.cos(t)))
            p = Vector((-0.1 + 3.2 * d.x, 2.0 * d.y, 1.7 + 1.85 * d.z))
            q = p + d * 0.35 + Vector((rr.uniform(-0.6, 0.6), rr.uniform(-0.5, 0.5), rr.uniform(-0.45, 0.35)))
            tube('siano' if k % 3 else 'siano2', [p - d * 0.15, (p + q) / 2 + d * 0.1, q], [0.14, 0.12, 0], 3)
        for x in (-1.6, 1.5):   # ropes over it
            tube('lina', [(x, -2.25, 1.6), (x, -1.9, 2.9), (x, -0.9, 3.55), (x, 0.9, 3.55), (x, 1.9, 2.9), (x, 2.25, 1.6)], 0.07, 4)
        cyl('sloj', (-1.4, -0.9, 2.4), (-3.0, -2.6, 5.6), 0.1, 5)   # a fork left in it
    for s in (-1, 1):
        wheel((0, s * 2.35, 1.85), 1.85, (math.pi / 2, 0, 0))
        cyl_tip('metal', (0, s * 2.6, 1.85), (0, s * 3.0, 1.85), 0.14, 5)
    # shaft foot-rest, hay on the ground, a jug
    beam('belki', (5.7, 0, 0.0), (5.7, 0, 1.25), 0.3)
    beam('belki', (5.6, -1.25, 1.18), (5.6, 1.25, 1.18), 0.26)
    mound('siano', 1.5, 1.1, 0.8, 4, 9, (-3.6, -2.6, 0), jit=0.25)
    for k in range(12):   # it is hay: stalks stick out of the fallen heap
        a = TAU * k / 12
        p = Vector((-3.6 + 1.0 * math.cos(a), -2.6 + 0.75 * math.sin(a), 0.3 + 0.3 * (k % 2)))
        tube('siano2' if k % 2 else 'siano', [p, p + Vector((0.7 * math.cos(a), 0.6 * math.sin(a), 0.3)), p + Vector((1.2 * math.cos(a + 0.3), 1.0 * math.sin(a + 0.3), 0.02 * k))], [0.14, 0.11, 0], 3)
    with at((3.4, -2.5, 0)):
        lathe('glina', [(0.35, -0.1), (0.55, 0.5), (0.3, 1.05), (0.34, 1.25)], 9)


# ================================================================ 21 brama: a road gate with the wagon folk's sign
def emblem(c, r, m='zloto', th=0.12):
    with at(c, (math.pi / 2, 0, 0)):
        torus(m, r * 0.84, 0, None, 12, 4, sq=(r * 0.13, th))
        for i in range(7):
            a = TAU * i / 7 + math.pi / 2
            beam(m, (0, 0, 0), (r * 0.8 * math.cos(a), r * 0.8 * math.sin(a), 0), r * 0.13, th * 1.6)
        cyl(m, (0, 0, -th), (0, 0, th * 1.3), r * 0.24, 7)


def brama():
    W = 7.4   # posts at x +-7.4: 13.4 clear between the footings
    for s in (-1, 1):
        for k, (dx, dy, sz) in enumerate(((0, 0, 1.0), (0.75 * s, -0.55, 0.62), (0.7 * s, 0.6, 0.55), (-0.2, -0.85, 0.5))):
            rock(('kamien', 'k_dark', 'kamien2', 'k_dark')[k], (s * W + dx, dy, 0.35 * sz), (1.15 * sz, 1.05 * sz, 1.1 * sz), 340 + k + s, 14, up('mech', 0.85), sq=0.35)
        beam('drewno', (s * W, 0, -0.5), (s * W, 0, 12.2), 1.05, ch=0.16)
        for z in (2.6, 9.0):
            box('metal', (s * W, 0, z), (1.14, 1.14, 0.3))
        # carved head over the lintel
        lathe('belki', [(0.76, 12.2), (0.8, 12.5), (0.45, 12.9), (0.5, 13.3), (0, 14.1)], 6, mtx((s * W, 0, 0)))
        # arched braces: three pieces each
        P = [(s * (W - 0.4), 0, 7.4), (s * (W - 0.95), 0, 9.1), (s * (W - 2.2), 0, 10.4), (s * (W - 4.0), 0, 11.0)]
        for a, b_ in zip(P, P[1:]):
            beam('belki', a, b_, 0.52, 0.6)
        # a lantern on an iron arm, outside
        beam('metal', (s * W, -0.4, 7.6), (s * W, -1.9, 7.9), 0.15)
        beam('metal', (s * W, -0.5, 6.7), (s * W, -1.4, 7.75), 0.1)
        lantern((s * W, -1.8, 7.85), 1.15)
    beam('drewno', (-W - 1.7, 0, 11.35), (W + 1.7, 0, 11.35), 0.95, 0.85, ch=0.14)
    beam('belki', (-W - 0.9, 0, 12.35), (W + 0.9, 0, 12.35), 0.5, 0.5)
    for s in (-1, 1):   # a little roof of boards keeps the rain off
        for x in (-5.4, -1.8, 1.8, 5.4):
            beam('belki', (x, 0, 12.9), (x, s * 1.35, 12.15), 0.24)
    shingles('dach', -W + 0.9, W - 0.9, (0, 13.25), (1.6, 12.15), 2, 9, 6, 'listwy')
    beam('belki', (-W + 0.8, 0, 13.45), (W - 0.8, 0, 13.45), 0.32)
    # the sign on two chains (its foot 8.2 over the road)
    for s in (-1, 1):
        chain('metal', (s * 1.55, 0, 10.9), (s * 1.55, 0, 10.25), 0.3)
    boxr('deski', -2.3, 2.3, -0.16, 0.16, 9.55, 10.15)
    boxr('stare', -2.3, 2.3, -0.16, 0.16, 8.9, 9.52)
    boxr('deski', -2.3, 2.3, -0.16, 0.16, 8.25, 8.87)
    for s in (-1, 1):
        boxr('belki', s * 2.2 - 0.16, s * 2.2 + 0.16, -0.24, 0.24, 8.15, 10.3)
        with at((0, s * 0.2, 9.2), (0, 0, 0 if s < 0 else math.pi)):
            emblem((0, 0, 0), 0.92)
            for q in (-1, 1):
                prism('czerwien', [(q * 1.2, 0.28), (q * 1.75, 0), (q * 1.2, -0.28)][::q], 0.12, mtx((0, 0, 0)))
    # what gathers at a gate's feet
    crate((W + 2.1, 0.4, 0), (1.7, 1.7, 1.5), 0.2)
    barrel((-W - 2.0, 0.3, -0.05), 0.95)
    sack((W + 1.7, -1.5, -0.05), 0.75, 0.5)
    for k, (x, y) in enumerate(((-W - 1.0, -1.7), (-W + 1.3, 1.2), (W - 1.3, 1.1))):
        rock('mech' if k % 2 else 'k_dark', (x, y, 0.1), (0.6, 0.5, 0.35), 360 + k, 9)


# near colours joined, so a placed piece is about a dozen meshes at most
FOLD = {
    '*': {'mech2': 'mech'},
    'palisada': {'kora': 'belki', 'deski': 'sloj', 'k_dark': 'kamien'},
    'krag': {'kora2': 'kora', 'sloj': 'lina', 'grzyb': 'czerwien', 'grzyb2': 'kosc', 'wosk': 'kosc', 'k_dark': 'kamien'},
    'stol': {'kora2': 'kora', 'deski': 'sloj', 'grzyb2': 'wosk', 'papier': 'wosk', 'kamien2': 'kamien', 'skora': 'grzyb'},
    'gniazdo': {'kora2': 'kora', 'siano2': 'siano', 'ziemia': 'kora', 'kosc': 'jajo'},
    'lup': {'deski': 'drewno', 'siano': 'lina', 'sloj': 'lina', 'plotno': 'worek', 'jablko': 'czerwien', 'szklo_n': 'granat'},
    'lodz': {'glon2': 'glon', 'k_dark': 'kamien', 'sloj': 'piasek', 'drewno': 'belki'},
    'towary': {'belki': 'drewno', 'stare': 'deski', 'sloj': 'worek', 'lina': 'worek', 'plotno': 'worek', 'jablko': 'czerwien', 'glon': 'granat', 'siano': 'ochra',
               'zloto': 'ochra', 'skora': 'drewno'},
    'studnia': {'belki': 'drewno', 'stare': 'deski', 'sloj': 'lina', 'szczelina': 'k_dark'},
    'wozek': {'stare': 'deski', 'sloj': 'lina', 'belki': 'kolo'},
    'brama': {'stare': 'deski', 'lina': 'worek', 'kamien2': 'kamien', 'czerwien': 'dach'},
    'zarnik': {'popiol2': 'metal'},
}
BUILD = [('slup', slup), ('wilk', wilk), ('kosci', kosci), ('palisada', palisada), ('krag', krag), ('stol', stol), ('drzewo', drzewo), ('runa1', runa1), ('runa2', runa2),
         ('zarnik', zarnik), ('wywerna', wywerna), ('gniazdo', gniazdo), ('zarzewie', zarzewie), ('bazalt', bazalt), ('lup', lup), ('muszla', muszla), ('lodz', lodz),
         ('towary', towary), ('studnia', studnia), ('wozek', wozek), ('brama', brama)]
CAPTIONS = {'slup': 'slup: pień z pazurami', 'wilk': 'wilk: wyjący z głazu', 'kosci': 'kosci: stos z czaszką tura', 'palisada': 'palisada: wrak', 'krag': 'krag: czary wiedźmy',
            'stol': 'stol: pień-stół', 'drzewo': 'drzewo: martwe', 'runa1': 'runa1: kamień', 'runa2': 'runa2: pęknięty', 'zarnik': 'zarnik: rytualny', 'wywerna': 'wywerna: szkielet',
            'gniazdo': 'gniazdo: jaja', 'zarzewie': 'zarzewie: komin żaru', 'bazalt': 'bazalt: kolumny', 'lup': 'lup: przemytnicy', 'muszla': 'muszla', 'lodz': 'lodz: wręgi',
            'towary': 'towary: kupieckie', 'studnia': 'studnia', 'wozek': 'wozek: siano', 'brama': 'brama: znak wozu'}

if __name__ == '__main__':
    run('world_seat_set_wild_01', 'dzikie', PAL, BUILD, '#6E7F4E', ('#A9B7C9', '#5F7396'),
        'Ozdoby siedzib: zestaw dziki v01 (21 elementów, czerwony gracz 5 studów)', 5, (256, 210), CAPTIONS,
        ['wilk', 'kosci', 'krag', 'zarnik', 'runa1', 'gniazdo', 'studnia', 'bazalt'], FOLD)
