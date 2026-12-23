"""miasto.cmentarz v4: five new pieces for the bigger graveyard (uklad4.py); the v3 pieces stay as they are.

    python3 build4.py export                      -> v4_*.glb, budzet4.txt
    python3 build4.py render <shots> [samples] [pct] -> v4_<shot>.png (scene4.py; 'kit' <piece:sides> for close-ups)

mauzoleum    eight-sided family hall, slate tent roof with a lit lantern on top, a porch on two columns, doors open on candlelight
kolumbarium  free-standing wall of urns, two staggered rows of niches under a slate saddle, a ledge for lights
drzewo       old spreading oak with a ring bench of stone round its foot
latarnia     grave light on a stone post (stands on its foot, no arm)
plotek       5-stud piece of the low fence round a family's plot: kerb, upright bars ending under one rail
Same rules as build.py: no cross anywhere, joints never line up, front = -Y, pivot on the ground."""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build as B                                   # noqa: E402
from build import *                                 # noqa: E402,F401,F403
from build import Geo, LIGHTS                       # noqa: E402
import kit                                          # noqa: E402

STONE4 = {**B.STONE3, 'blask2': ('6C3B16', 'Neon', 0.8),      # v5's back wall: v3's blask, 30% darker
          'kora': ('3F352B', 'Wood', 0.95), 'lisc': ('3E5733', 'LeafyGrass', 1.0), 'lisc2': ('2C4229', 'LeafyGrass', 1.0)}
kit.MATS.update(STONE4)


def window(g, o, u, s, z0, hw, zs, zt, glow=0.35, fr=0.32):
    """Round-headed light in a pale stone frame with a sill, no bars."""
    oo = (o[0] + u[0] * s, o[1] + u[1] * s)
    inn, out = arch(hw, zs, zt, 6), arch(hw + fr, zs, zt + fr, 6)
    inn, out = [(hw, z0)] + inn + [(-hw, z0)], [(hw + fr, z0 - 0.1)] + out + [(-hw - fr, z0 - 0.1)]
    face_poly(g, 'ogien', oo, u, inn, 0.02)
    P3 = lambda p, f: (oo[0] + u[0] * p[0] + u[1] * f, oo[1] + u[1] * p[0] - u[0] * f, p[1])
    for a, b, c, d in zip(inn, inn[1:], out[1:], out):
        face_poly(g, 'k_light', oo, u, [a, b, c, d], 0.2)
        for p, q in ((b, a), (d, c)):
            g.poly('k_dark', [P3(p, 0.0), P3(q, 0.0), P3(q, 0.2), P3(p, 0.2)])
    n = (u[1], -u[0])
    obox(g, 'k_mid', (oo[0] + n[0] * 0.17, oo[1] + n[1] * 0.17), u, hw + fr + 0.12, 0.24, z0 - 0.38, z0 - 0.02)
    light(g, (oo[0] + n[0] * 1.1, oo[1] + n[1] * 1.1, (z0 + zt) / 2), glow)


def mauzoleum(v5=False):
    """v5: no streaks (whole dark stones instead), the gable's right-hand stones half a course lower, an urn and two lights inside."""
    g, rng = Geo('cme'), random.Random(402)
    LIGHTS.clear()
    g.push(Matrix.Translation((0, 1.6, 0)))
    A, Z0, ZC = 5.0, 0.9, 7.3
    R = A / math.cos(math.pi / 8)
    ring = circle(0, 0, R, 8, math.pi / 8)
    W = math.dist(ring[0], ring[1])
    cs = [0.9, 1.95, 2.95, 4.05, 5.05, 6.2, 7.3]
    # foot with a sloped top
    lathe(g, 'k_cokol', (0, 0), [(R + 0.62, -0.6), (R + 0.56, 0.62), (R + 0.02, 0.98)], 8, cap1=False)
    F = 5                                      # the face with the door looks along -Y
    hw, zs, zt = 1.3, 3.8, 5.1
    op = [(hw, Z0)] + arch(hw, zs, zt, 8) + [(-hw, Z0)]
    for i in range(8):
        a, b = ring[i], ring[(i + 1) % 8]
        u = norm2((b[0] - a[0], b[1] - a[1]))
        if i != F:
            face_poly(g, 'fuga', a, u, [(0, 0.6), (W, 0.6), (W, ZC + 0.1), (0, ZC + 0.1)])
        lit = i in (0, 2, 4, 6, 7, 3)
        holes = [(W / 2 - 0.86, W / 2 + 0.86, 2.15, 5.75)] if lit else [(W / 2 - 1.7, W / 2 + 1.7, 0.5, 5.5)] if i == F else []
        masonry(g, a, u, cs, rng, lambda p, q: (0.3, W - 0.3), holes=holes, b=(1.4, 2.2), fid=f'mauz {i}', lite=True)
        if lit:
            window(g, a, u, W / 2, 2.55, 0.5, 4.75, 5.25)
        # pier on the corner, one stone a course and a half, tones never repeat upward
        n = norm2(a)
        for k, (p, q) in enumerate(((0.7, 2.75), (2.81, 5.3), (5.36, 7.3))):
            tone = ('k_mid', 'k_dark', 'k_light', 'k_mid', 'k_dark')[(i * 2 + k * (1 + i % 2)) % 5]
            if v5:
                tone = ('k_mid k_light k_dark', 'k_dark k_mid k_light', 'k_mid k_light k_mid', 'k_dark k_mid k_dark')[i % 4].split()[k]
            obox(g, tone, (n[0] * (R + 0.08), n[1] * (R + 0.08)), (-n[1], n[0]),
                 0.56 - 0.03 * (k % 2), 0.4, p, q, skip=('b',) if k else ())
        if i not in (F, 1) and not v5:
            damp(g, rng, a, u, 0.75, 1.35 + rng.uniform(0, 0.3), 7.28, rng.uniform(1.0, 1.9), 0.152, 1)
    # the door's wall: core round the opening
    m = len(op)
    for i in range(1, (m - 1) // 2):
        (xa, za), (xb, zb) = op[i], op[i + 1]
        for s in (-1, 1):
            flat_xz(g, 'fuga', [(s * xa, za), (s * W / 2, za), (s * W / 2, zb), (s * xb, zb)], -A)
    for s in (-1, 1):
        flat_xz(g, 'fuga', [(s * hw, 0.6), (s * W / 2, 0.6), (s * W / 2, zs), (s * hw, zs)], -A)
    flat_xz(g, 'fuga', [(-W / 2, zt), (W / 2, zt), (W / 2, ZC), (-W / 2, ZC)], -A)
    outer = [(1.78, Z0)] + arch(1.78, zs, zt + 0.48, 8) + [(-1.78, Z0)]
    yb = -A + 3.0
    for i in range(m - 1):
        a, b, c, d = op[i], op[i + 1], outer[i + 1], outer[i]
        parts = 2 if i in (0, m - 2) else 1
        for k in range(parts):
            le = lambda p, q, t: (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t)
            t0, t1 = k / parts + 0.012, (k + 1) / parts - 0.012
            pts = [le(a, b, t0), le(a, b, t1), le(d, c, t1), le(d, c, t0)]
            loft(g, ('k_light', 'k_mid')[(i + k) % 2], [[(x, -A + 0.02, z) for x, z in pts], [(x, -A - 0.28, z) for x, z in pts]], cap0=False)
        g.poly('k_dark', [(a[0], -A, a[1]), (b[0], -A, b[1]), (b[0], -A + 0.7, b[1]), (a[0], -A + 0.7, a[1])])
        g.poly('k_dark' if v5 else 'blask' if 1 < i < m - 3 else 'otwor', [(a[0], -A + 0.7, a[1]), (b[0], -A + 0.7, b[1]), (b[0], yb, b[1]), (a[0], yb, a[1])])
    face_poly(g, 'blask2' if v5 else 'blask', (0, yb), (1, 0), op)
    g.poly('k_dark', [(-hw, -A - 0.28, Z0 + 0.01), (hw, -A - 0.28, Z0 + 0.01), (hw, yb, Z0 + 0.01), (-hw, yb, Z0 + 0.01)])
    if v5:      # an urn on a low footstone left of the middle, two grave lights on the floor to its right
        prism(g, 'k_dark', circle(-0.42, yb - 1.0, 0.72, 6, 0.2), Z0, Z0 + 0.5, caps=(False, True), prof_top=circle(-0.42, yb - 1.0, 0.64, 6, 0.2))
        lathe(g, 'k_light', (-0.42, yb - 1.0), [(0.3, Z0 + 0.5), (0.2, Z0 + 0.62), (0.5, Z0 + 1.2), (0.44, Z0 + 1.5), (0.24, Z0 + 1.72), (0.34, Z0 + 1.8), (0.3, Z0 + 1.92), (0, Z0 + 2.15)], 6, cap1=False)
        candle(g, (0.62, yb - 1.35), Z0, 1.25, 4)
        candle(g, (0.98, yb - 0.7), Z0, 0.95, 4)
    else:
        # the tomb chest inside with candles on it
        box(g, 'k_dark', -0.8, 0.8, yb - 1.2, yb - 0.1, Z0, 1.85, skip=('-z', '+z', '+y'))
        box(g, 'k_mid', -0.95, 0.95, yb - 1.35, yb - 0.05, 1.85, 2.1, skip=('+y',))
        for x, y, h, w in ((-0.55, 0.7, 0.75, 0.13), (-0.2, 0.95, 0.4, 0.13), (0.5, 0.75, 0.55, 0.14)):
            lathe(g, 'kwiat2', (x, yb - y), [(w, 2.1), (w * 0.9, 2.1 + h)], 4)
            lathe(g, 'ogien', (x, yb - y), [(0.05, 2.1 + h), (0.12, 2.3 + h), (0, 2.65 + h)], 4, cap1=False)
    light(g, (0, -A + 0.9, 3.2), 0.5)
    # two leaves thrown open into the porch: upright boards
    ztop = lambda q: zs + (zt - zs) * math.sqrt(max(0.0, 1 - ((hw - q) / hw) ** 2))
    for s in (-1, 1):
        g.push(Matrix.Translation((s * (hw + 0.06), -A - 0.34, 0)) @ Matrix.Rotation(math.radians(180 + 128 if s > 0 else -128), 4, 'Z'))
        for k, (p, q) in enumerate(((0.0, 0.4), (0.43, 0.85), (0.88, 1.27))):
            o = [(p, Z0 + 0.06), (q, Z0 + 0.06), (q, ztop(q) - 0.05), (p, ztop(p) - 0.05)]
            t = 0.07 + 0.02 * (k % 2)
            loft(g, 'drewno', [[(x, t, z) for x, z in o], [(x, -t, z) for x, z in o]])
        for e in (-1, 1):
            lathe(g, 'zloto', (1.08, e * 0.12), [(0, 2.62), (0.11, 2.74), (0, 2.86)], 5)
        g.pop()
    # porch: floor, three steps, two columns, a beam all round, a gable with a wreath and the family's lozenge
    box(g, 'k_mid', -3.3, 3.3, -7.75, -A + 0.1, 0.45, Z0, skip=('-z', '+y'))
    box(g, 'k_cokol', -3.4, 3.4, -7.85, -A - 0.3, -0.6, 0.45, skip=('-z', '+y'))
    for i, (w, y, z) in enumerate(((2.75, -8.9, 0.3), (2.45, -8.35, 0.6))):
        box(g, ('k_mid', 'k_light')[i], -w, w, y, -7.7, -0.6 if i == 0 else 0.3, z, skip=('+y', '-z'))
    for s in (-1, 1):
        c = (s * 2.45, -7.1)
        box(g, 'k_dark', c[0] - 0.58, c[0] + 0.58, c[1] - 0.55, c[1] + 0.55, Z0, 1.35, skip=('-z',))
        lathe(g, 'k_light', c, [(0.55, 1.35), (0.53, 1.52), (0.42, 1.68), (0.41, 3.4), (0.35, 4.95), (0.58, 5.3)], 8, cap1=False)
        box(g, 'k_mid', c[0] - 0.62, c[0] + 0.62, c[1] - 0.55, c[1] + 0.55, 5.3, 5.6)
        a, b = sorted((s * 1.95, s * 2.95))
        box(g, 'k_dark', a, b, -6.6, -A + 0.1, 5.6, 6.45, skip=('+y', '-y', '+z'))
        # half pier against the wall under the side beam
        box(g, 'k_mid', *sorted((s * 2.02, s * 2.88)), -A - 0.42, -A + 0.1, Z0, 5.6, skip=('-z', '+z', '+y'))
    xs = [-3.05, -1.1, 0.95, 3.05]
    for k in range(3):
        box(g, ('k_light', 'k_mid', 'k_light')[k], xs[k] + 0.02 * (k > 0), xs[k + 1] - 0.02 * (k < 2), -7.62, -6.58, 5.6, 6.45)
    g.poly('drewno', [(-2, -6.6, 6.35), (-2, -A, 6.35), (2, -A, 6.35), (2, -6.6, 6.35)])
    ze, zr, hx = 6.45, 9.75, 3.45
    flat_xz(g, 'k_dark', [(-3.4, ze), (3.4, ze), (3.4, ze + 0.12), (0, zr - 0.12), (-3.4, ze + 0.12)], -7.3)
    masonry(g, (-3.05, -7.3), (1, 0), [ze, 7.2, 8.0, 8.9], rng, lambda p, q: ((q - ze) * 0.98 + 0.1, 6.1 - (q - ze) * 0.98 - 0.1),
            holes=[(3.05 - 0.95, 6.2 if v5 else 3.05 + 0.95, 6.5, 8.95 if v5 else 8.55)], b=(1.1, 1.7), fid='mauz szczyt', off=0.06, lite=True)
    if v5:      # right of the roundel: a thin stone first, so the next one sits half a course lower than its twin on the left
        for z0_, z1_, key, d in ((6.48, 6.82, 'k_dark', 0.06), (6.88, 7.62, 'k_mid', 0.09)):
            block(g, key, (-3.05, -7.3), (1, 0), 4.0, 6.0 - (z1_ - ze) * 0.98, z0_, z1_, d, 0.03, lite=True)
    ci = circle(0, 7.5, 0.98, 10, math.pi / 10)
    loft(g, 'k_mid', [[(x, -7.28, z) for x, z in ci], [(x, -7.46, z) for x, z in ci]], cap0=False)
    wreath(g, 'k_light', (0, 7.5), -7.47, 0.62, 0.94, 9)
    for k, r in (('zloto', 0.5), ('k_dark', 0.26)):
        flat_xz(g, k, [(-0.68 * r / 0.5 * 0.55, 7.5), (0, 7.5 - r), (0.68 * r / 0.5 * 0.55, 7.5), (0, 7.5 + r)], -7.48 - (0.02 if r < 0.4 else 0))
    for s in (-1, 1):
        def P(t, r, s=s):
            kick = 0.25 * (1 - r) ** 3
            return (s * (hx * (1 - r) + kick * 0.5), -7.55 + 3.35 * t, ze - 0.08 + (zr - ze) * r + kick * 0.5)
        shingles(g, rng, P, 5, 3, 'dach', 'dach2', lip=0.12, drop=0.08)
        a, b = P(0, 0), P(0, 1)
        q = [(a[0], a[2] - 0.22), (a[0], a[2] + 0.2), (0, b[2] + 0.26), (0, b[2] - 0.32)]
        loft(g, 'k_light', [[(x, -7.7, z) for x, z in q], [(x, -7.25, z) for x, z in q]])
        g.poly('drewno', [(a[0], -7.3, ze - 0.1), (a[0], -A, ze - 0.1), (s * 2.9, -A, ze - 0.02), (s * 2.9, -7.3, ze - 0.02)][::s])
        q = [(s * 0.32, -7.25, zr - 0.22), (s * 0.32, -4.3, zr - 0.22), (0, -4.3, zr + 0.2), (0, -7.25, zr + 0.2)]
        g.poly('dach', q[::1 if s > 0 else -1])
    # frieze and cornice of the hall
    lathe(g, 'k_dark', (0, 0), [(R + 0.18, 7.28), (R + 0.18, 7.62)], 8, cap0=True, cap1=False)
    lathe(g, 'k_light', (0, 0), [(R + 0.24, 7.62), (R + 0.52, 7.92), (R + 0.52, 8.14)], 8, cap0=True, cap1=False)
    # tent roof: shingles, hips, the lit lantern on its stone collar
    RE, RT, z0, z1 = R + 0.95, 1.0, 8.06, 14.3
    er, tr = circle(0, 0, 1, 8, math.pi / 8), None
    rad = lambda r: RT + (RE - RT) * (1 - r) + 0.35 * (1 - r) ** 4 - 0.35 * math.sin(math.pi * r) * 0.6
    zz = lambda r: z0 + (z1 - z0) * r + 0.0
    for i in range(8):
        a, b = er[i], er[(i + 1) % 8]
        def mk(r0, r1):
            def P(t, r):
                q = r0 + (r1 - r0) * r
                k = rad(q)
                return ((a[0] + (b[0] - a[0]) * t) * k, (a[1] + (b[1] - a[1]) * t) * k, zz(q))
            return P
        shingles(g, rng, mk(0, 0.34), 2, 3, 'dach', 'dach2', lip=0.13, drop=0.08)
        shingles(g, rng, mk(0.34, 0.7), 2, 2, 'dach', 'dach2', lip=0.13, drop=0.08)
        shingles(g, rng, mk(0.7, 1.0), 2, 1, 'dach', 'dach2', lip=0.13, drop=0.0)
        t = (-a[1], a[0])
        for r0, r1 in ((0, 0.34), (0.34, 0.68), (0.68, 1.0)):
            k0, k1 = rad(r0) + 0.12, rad(r1) + 0.12
            for s in (-1, 1):
                w0, w1, lo = (0.36, 0.28, 0.14) if v5 else (0.24, 0.18, 0.02)      # v5: wide enough to cover the tiles' lifted ends
                q = [(a[0] * k0 + t[0] * s * w0, a[1] * k0 + t[1] * s * w0, zz(r0) - lo), (a[0] * k1 + t[0] * s * w1, a[1] * k1 + t[1] * s * w1, zz(r1) + 0.02 - lo),
                     (a[0] * k1, a[1] * k1, zz(r1) + 0.26), (a[0] * k0, a[1] * k0, zz(r0) + 0.26)]
                g.poly('dach', q if s > 0 else q[::-1])
        o0, o1, i0, i1 = [(p[0] * k, p[1] * k, z) for p, k, z in ((a, RE + 0.3, z0 - 0.02), (b, RE + 0.3, z0 - 0.02), (a, R + 0.4, z0 + 0.02), (b, R + 0.4, z0 + 0.02))]
        g.poly('drewno', [o1, o0, i0, i1])
    lathe(g, 'k_mid', (0, 0), [(1.3, z1 - 0.35), (1.18, z1 + 0.15), (1.02, z1 + 0.2)], 8)
    lantern(g, (0, 0), z1 + 0.18, 1.75)
    g.pop()
    # fires either side of the steps, flowers, ivy at the back
    for s in (-1, 1):
        c = (s * 4.35, -5.6)
        prism(g, 'k_dark', circle(*c, 0.84, 6), -0.4, 0.55)
        prism(g, 'k_mid', circle(*c, 0.58, 6), 0.55, 2.0, caps=(False, False), prof_top=circle(*c, 0.47, 6))
        prism(g, 'k_light', circle(*c, 0.66, 6), 2.0, 2.25, caps=(True, True))
        bowl(g, c, 2.22, 1.7, 'k_dark', n=6)
        light(g, (c[0], c[1], 4.1), 0.5)
        posy(g, rng, 'kwiat', (s * 3.55, -6.75), 0.02, 0.5, 3, br=0.2)
    a = (ring[1][0], ring[1][1] + 1.6)
    creeper(g, rng, a, (-1, 0), [(1.0, 2.0, 1.0, 1.3), (1.5, 3.8, 0.8, 1.2), (0.7, 5.3, 0.6, 0.9)], 0.2, leaves=5)
    return g


def kolumbarium():
    g, rng = Geo('cme'), random.Random(403)
    LIGHTS.clear()
    HX, YF, YB = 4.0, -0.55, 0.9
    box(g, 'k_cokol', -HX - 0.1, HX + 0.1, YF - 0.05, YB + 0.12, -0.6, 0.5, skip=('-z',))
    box(g, 'k_cokol', -HX + 0.55, HX - 0.55, -1.3, YF, -0.6, 0.62, skip=('-z', '+y', '+z'))     # the ledge people sit on and set lights on
    for a, b, k in ((-3.5, -1.3, 'k_mid'), (-1.26, 0.9, 'k_light'), (0.94, 3.5, 'k_mid')):
        box(g, k, a, b, -1.38, YF, 0.62, 0.85, skip=('+y',))
    for s in (-1, 1):
        pillar(g, rng, *sorted((s * 3.1, s * 4.0)), -0.85, YB, [0.45, 1.55, 2.6, 3.7, 4.88], random.Random(50 + s))
    o, u = (0.0, YF), (1.0, 0.0)
    rows = ((0.85, 2.75, 1.12, 1.95, 2.45, (-2.3, -0.75, 0.8, 2.3)), (2.75, 4.88, 3.0, 3.8, 4.3, (-1.52, 0.02, 1.55)))
    fill = ('uo.u', '.uo')
    for r, (b0, b1, z0, zs, zt, xs) in enumerate(rows):
        ns = []
        for x, f in zip(xs, fill[r]):
            ring = [(x + 0.68, z0)] + [(x + p, z) for p, z in arch(0.68, zs, zt + 0.17, 4)] + [(x - 0.68, z0)]
            if f == '.':            # closed with a plate and a carved leaf pair
                p = [(x + 0.55, z0)] + [(x + q, z) for q, z in arch(0.55, zs, zt, 4)] + [(x - 0.55, z0)]
                flat_xz(g, 'k_dark', ring, YF - 0.03)
                flat_xz(g, 'k_light', p, YF - 0.06)
                for s, z in ((1, z0 + 0.35), (-1, z0 + 0.62)):
                    flat_xz(g, 'k_dark', [(x - s * 0.05, z - 0.08), (x + s * 0.2, z + 0.04), (x + s * 0.27, z + 0.3), (x + s * 0.02, z + 0.2)], YF - 0.08)
                continue
            ns.append(niche(g, o, u, x, z0, 0.52, zs, zt, 0.6, 4))
            a = [(x + 0.52, z0)] + [(x + q, z) for q, z in arch(0.52, zs, zt, 4)] + [(x - 0.52, z0)]
            for k in range(len(a) - 1):
                flat_xz(g, 'k_dark', [a[k], a[k + 1], ring[k + 1], ring[k]], YF - 0.03)
            if f == 'u':
                half_lathe(g, 'k_light', (x, YF + 0.3), [(0.16, z0), (0.3, z0 + 0.45), (0.15, z0 + 0.7), (0.21, z0 + 0.78), (0, z0 + 0.95)], 3, 170, 370)
            else:
                half_lathe(g, 'metal', (x, YF + 0.25), [(0.24, z0), (0.2, z0 + 0.12)], 3, 170, 370)
                half_lathe(g, 'ogien', (x, YF + 0.25), [(0.17, z0 + 0.12), (0.19, z0 + 0.5), (0, z0 + 0.78)], 3, 170, 370)
                light(g, (x, YF - 0.4, z0 + 0.5), 0.35)
        pierced(g, 'k_mid', o, u, -3.12, 3.12, b0, b1, ns)
    box(g, 'k_light', -3.12, 3.12, YF - 0.12, YF + 0.02, 2.72, 2.88, skip=('+y', '-x', '+x'))
    face_poly(g, 'fuga', (0, YB - 0.08), (-1, 0), [(-3.12, 0.4), (3.12, 0.4), (3.12, 4.88), (-3.12, 4.88)])
    masonry(g, (3.12, YB - 0.08), (-1, 0), [0.5, 1.55, 2.6, 3.7, 4.88], rng, lambda a, b: (0, 6.24), b=(1.8, 2.7), fid='kolumb4 tyl', lite=True)
    # slate saddle
    ym, ze, zr = 0.0, 4.72, 6.15
    zs = ze + 0.17
    g.poly('k_dark', [(-HX - 0.21, -1.33, zs), (-HX - 0.21, 1.33, zs), (HX + 0.21, 1.33, zs), (HX + 0.21, -1.33, zs)])
    for s in (-1, 1):
        def P(t, r, s=s):
            kick = 0.12 * (1 - r) ** 2
            return ((HX + 0.35) * (2 * t - 1), ym + s * 1.35 * (1 - r), ze + 0.08 + kick + (zr - ze) * r - 0.1 * math.sin(math.pi * t) * r)
        shingles(g, rng, P, 3 if s < 0 else 2, 7 if s < 0 else 5, 'dach', 'dach2', lip=0.1, drop=0.06)
        q = [(-HX - 0.35, s * 0.24, zr - 0.05), (0, s * 0.24, zr - 0.15), (0, 0, zr + 0.12), (-HX - 0.35, 0, zr + 0.22)]
        q2 = [(0, s * 0.24, zr - 0.15), (HX + 0.35, s * 0.24, zr - 0.05), (HX + 0.35, 0, zr + 0.22), (0, 0, zr + 0.12)]
        for f in (q, q2):
            g.poly('dach', f if s < 0 else f[::-1])
        f = [(s * (HX + 0.2), -1.25, ze), (s * (HX + 0.2), 1.25, ze), (s * (HX + 0.2), 0, zr + 0.05)]
        g.poly('k_mid', f if s > 0 else f[::-1])
    candle(g, (-2.6, -1.0), 0.85, 1.1)
    posy(g, rng, 'kwiat', (2.7, -1.0), 0.86, 0.34, 3, br=0.17)
    return g


def blob(g, rng, c, sx, sy, sz):
    """Clump of leaves: a lumpy ball, its underside in the darker green."""
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
    rot = Matrix.Rotation(rng.uniform(0, 6.28), 3, 'Z')
    for v in bm.verts:
        p = rot @ v.co
        k = rng.uniform(0.84, 1.12)
        v.co = Vector((c[0] + p.x * sx * k, c[1] + p.y * sy * k, c[2] + p.z * sz * k * (0.75 if p.z < 0 else 1)))
    bm.normal_update()
    for f in bm.faces:
        g.poly('lisc2' if f.normal.z < -0.05 + rng.uniform(-0.25, 0.25) else 'lisc', [tuple(v.co) for v in f.verts])
    bm.free()


def drzewo():
    g, rng = Geo('cme'), random.Random(404)
    LIGHTS.clear()
    # trunk: short, thick, leaning and twisted; roots; limbs that rise steeply before they spread
    spine(g, 'kora', [((0, 0, -0.4), 1.95, 1.95), ((0.05, 0, 0.9), 1.5, 1.4), ((0.35, 0.1, 2.8), 1.15, 1.3), ((0.2, 0.25, 4.6), 1.2, 1.1), ((-0.1, 0.2, 6.0), 1.25, 1.1), ((-0.1, 0.2, 6.9), 0.7, 0.7)], 8, cap0=False, up=(0, 1, 0))
    for k in range(6):
        a = 2 * math.pi * k / 6 + rng.uniform(-0.25, 0.25)
        d = lambda r, z: (r * math.cos(a), r * math.sin(a), z)
        spine(g, 'kora', [(d(0.8, 1.7), 0.42, 0.5), (d(1.6, 0.42), 0.42, 0.4), (d(2.25, -0.25), 0.2, 0.2)], 5, cap0=False, cap1=False)
    limbs = []
    for k, (a, r, z) in enumerate(((20, 5.2, 9.6), (75, 4.3, 11.0), (140, 5.0, 9.8), (200, 4.6, 10.9), (262, 5.2, 9.9), (320, 4.2, 11.6))):
        a = math.radians(a)
        e = (r * math.cos(a), r * math.sin(a), z)
        limbs.append(e)
        spine(g, 'kora', [((0.3 * math.cos(a), 0.3 * math.sin(a), 5.2), 0.55, 0.55), ((e[0] * 0.38 + 0.2, e[1] * 0.38, 7.6 + 0.3 * (k % 2)), 0.42, 0.42), ((e[0] * 0.85, e[1] * 0.85, z - 0.7), 0.24, 0.24)], 5, cap0=False, cap1=False)
    for x, y, z in limbs:
        blob(g, rng, (x * 1.08, y * 1.08, z), rng.uniform(3.2, 3.9), rng.uniform(3.2, 3.9), rng.uniform(2.3, 2.9))
    for x, y, z, s in ((0.6, 1.2, 14.0, 3.9), (-2.4, -1.4, 13.2, 3.5), (2.2, -2.0, 13.3, 3.2)):
        blob(g, rng, (x, y, z), s, s, s * 0.74)
    # ring bench: slabs of uneven width with open joints on low blocks
    cuts = [0.0, 0.7, 1.55, 2.25, 3.1, 3.85, 4.7, 5.45, 2 * math.pi]
    for k in range(8):
        a, b = cuts[k] + 0.012, cuts[k + 1] - 0.012
        q = [(r * math.cos(t), r * math.sin(t)) for r, t in ((2.3, a), (3.2, a), (3.24, (a + b) / 2), (3.2, b), (2.3, b), (2.24, (a + b) / 2))]
        prism(g, ('k_mid', 'k_light')[k % 2], q, 1.0, 1.28, caps=(False, True))
        t = cuts[k]
        obox(g, 'k_dark', (2.72 * math.cos(t), 2.72 * math.sin(t)), (-math.sin(t), math.cos(t)), 0.32, 0.34, -0.3, 1.0, skip=('b', 't'))
    for x, y, s in ((-0.7, -1.78, 1.15), (1.55, -1.05, 1.0), (-1.7, 0.95, 1.1)):
        candle(g, (x, y), 0.02, s)
    return g


def latarnia():
    g, rng = Geo('cme'), random.Random(405)
    LIGHTS.clear()
    prism(g, 'k_dark', circle(0, 0, 0.72, 6, 0.3), -0.4, 0.42, prof_top=circle(0, 0, 0.64, 6, 0.3))
    prism(g, 'k_mid', circle(0, 0, 0.44, 6, 0.3), 0.42, 1.55, caps=(False, False), prof_top=circle(0, 0, 0.39, 6, 0.3))
    prism(g, 'k_dark', circle(0, 0, 0.41, 6, 0.42), 1.55, 2.75, caps=(False, False), prof_top=circle(0, 0, 0.34, 6, 0.42))
    prism(g, 'k_light', circle(0, 0, 0.4, 6, 0.3), 2.75, 3.05, caps=(True, True), prof_top=circle(0, 0, 0.6, 6, 0.3))
    lantern(g, (0, 0), 3.03, 1.05)
    for a in (3.9, 5.2):
        posy(g, rng, 'kwiat', (0.62 * math.cos(a), 0.62 * math.sin(a)), 0.02, 0.32, 3, lk='trawa', br=0.17)
    return g


def plotek():
    g = Geo('cme')
    LIGHTS.clear()
    box(g, 'k_cokol', -2.5, 2.5, -0.24, 0.24, -0.4, 0.34, skip=('-z', '-x', '+x'))
    for s in (-1, 1):           # both ends the same square post on the module's end: neighbours and corners fall into one
        x = s * 2.5
        box(g, 'k_dark', x - 0.3, x + 0.3, -0.3, 0.3, -0.4, 1.42, skip=('-z', '+z'))
        lathe(g, 'k_light', (x, 0), [(0.54, 1.42), (0.54, 1.52), (0, 1.82)], 4, cap0=True)
    box(g, 'metal', -2.25, 2.25, -0.07, 0.07, 1.14, 1.28, skip=('-x', '+x'))
    for k in range(8):
        prism(g, 'metal', circle(-1.96 + 0.56 * k, 0, 0.055, 3, k), 0.33, 1.15, caps=(False, False))
    return g


B.PIECES['v4'] = [('mauzoleum', B.swapped(mauzoleum, trawa='mech'), 3000), ('kolumbarium', kolumbarium, 900), ('drzewo', drzewo, 1500), ('latarnia', latarnia, 250), ('plotek', plotek, 150)]

if __name__ == '__main__':
    args = sys.argv[1:]
    if args[0] == 'export':
        with open(os.path.join(HERE, 'budzet4.txt'), 'w') as f:
            f.write('\n'.join(B.export('v4')) + '\n')
    else:
        import scene4
        scene4.render(B, args[1].split(','), int(args[2]) if len(args) > 2 else 24, int(args[3]) if len(args) > 3 else 100)
