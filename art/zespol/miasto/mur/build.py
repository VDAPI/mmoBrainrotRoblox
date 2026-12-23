"""miasto.mur (R17): the plain piece of the town wall, kit slot `wall:segment`, two variants of one outline.

    python3 build.py export                       -> v2_a.glb, v2_b.glb, budzet_v2.txt
    python3 build.py render <shots> [samples] [pct] -> v2_<shot>.png (Cycles)

Replaces mur-brama v01_a_odcinek.glb (city_wall_02), whose merlon loops had a cross bar. Outline, walkway (z 16),
merlons, roofed wall walk, run ends (x -8..8) and the whole bounding box are that model's, to the hundredth.
a  plain: two arrow slits, streaks, a relieving arch on the town face.
b  same outline: a buttress, patched rubble and ivy outside; patched stone and a torch (Neon) on the town face.

v2 (review of v1): the rhythm of corbels, merlons, posts and joists repeats with PERIOD, the distance between two
neighbouring pieces in model studs, so it runs on over the joints; damp stains instead of tapering streaks; one mesh
per material and fewer materials (ALIAS): 13 / 14 meshes.

The generator lets neighbouring pieces run 1.2 studs into each other (Structures.OVERLAP), so the first and last
EDGE studs of every face are identical in both variants and at both ends: same courses, same offsets, same tone per
course, no joint, streak or moss there. Any order (a a, a b, b a, b b) meets without a gap, a step or z-fighting.

Axes: 1 unit = 1 stud, Z up, outside of the town = +Y, wall along X, ground z = 0. Meshes `mur_<material>__<Roblox>`.
"""
import bpy, bmesh, sys, os, math, random
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from kit import *          # noqa: E402,F401,F403
import kit                 # noqa: E402

# baszty v3 stone (owner 100) + the walkway flags of mur-brama and a warmer tone for patched rubble
kit.MATS.update({
    'k_cokol': ('403E3B', 'Slate', 0.97),
    'k_light': ('8E8B85', 'Slate', 0.9),
    'k_mid': ('817E79', 'Slate', 0.9),
    'zacieki': ('686560', 'Slate', 0.97),
    'otwor': ('0B0B0B', 'Slate', 1.0),
    'k_flag': ('7E7B76', 'Cobblestone', 0.95),
    'k_lata': ('75695A', 'Slate', 0.95),
})
NEON_STRENGTH = kit.NEON_STRENGTH

# A piece of length L is stretched to L + 2 x OVERLAP over the model's 16 studs, so the next piece stands
# 16 L / (L + 1.2) model studs on: 14.91..15.24 for the 101 pieces of 16.4..24 on the real terrain (14.35..14.54 for
# the halves of 10.4..12 on slopes); 15.14 at the median 21.
PERIOD = 15.14
# materials close enough to share a mesh (one draw call each, the piece stands ~140 times round the city)
ALIAS = {'deski': 'drewno', 'deski2': 'drewno2', 'listwy': 'dach', 'rock2': 'rock', 'k_flag': 'k_mid', 'mech2': 'mech',
         'metal': 'otwor'}


class Geo(kit.Geo):
    def poly(self, key, pts):
        super().poly(ALIAS.get(key, key), pts)


HX, HY, H = 8.0, 3.0, 16.0
BOX = ((-8.3532, 8.4065), (-4.5391, 4.5595), (-2.3708, 20.85))   # measured on v01_a_odcinek.glb
COURSES = [2.3, 4.5, 6.3, 8.0, 9.75, 11.7, 13.8, 16.0]
END_KEY = ['k_dark', 'k_mid', 'k_mid', 'k_light', 'k_mid', 'k_mid', 'k_mid']
END_W = (1.75, 2.25)       # half blocks at the run's ends, swapped every course
EDGE = 1.75
END_OFF = 0.14
OUT, TOWN = 1, -1
LIMIT = 1051               # v01_a_odcinek 841 tris + 25 %


# ---------------------------------------------------------------- faces addressed by x (both sides)
def fr(side, y=HY):
    return ((0.0, side * y), (-1.0, 0.0) if side > 0 else (1.0, 0.0))


def P(g, key, side, pts, off, y=HY):
    o, u = fr(side, y)
    face_poly(g, key, o, u, [(-x if side > 0 else x, z) for x, z in pts], off)


def R(g, key, side, x0, x1, z0, z1, off, y=HY):
    P(g, key, side, [(x0, z0), (x1, z0), (x1, z1), (x0, z1)], off, y)


BLOCKS = []      # (side, face y, x0, x1, z0, z1, offset, key) of every coursed block, filled by ashlar / body


def clip(pts, axis, at, sign):
    out = []
    for p, q in zip(pts, pts[1:] + pts[:1]):
        a, b = sign * (p[axis] - at), sign * (q[axis] - at)
        if a >= 0:
            out.append(p)
        if (a >= 0) != (b >= 0):
            t = a / (a - b)
            out.append((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t))
    return out


def on_stone(g, side, pts, y=HY):
    """Darkens the blocks under the outline `pts`: cut at the joints and laid 0.025 on each stone, so mortar and
    relief stay and nothing hangs on the wall. The dark stones keep their tone (the stain would be paler)."""
    for sd, fy, x0, x1, z0, z1, off, key in BLOCKS:
        if sd != side or fy != y or key == 'k_dark':
            continue
        q = pts
        for ax, at, sg in ((0, x0, 1), (0, x1, -1), (1, z0, 1), (1, z1, -1)):
            q = clip(q, ax, at, sg) if q else q
        if len(q) < 3:
            continue
        area = abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(q, q[1:] + q[:1]))) / 2
        if area > 0.06:
            P(g, 'zacieki', side, q, off + 0.025, y)


def stain(g, rng, side, x, z, length, w=0.8, y=HY):
    """Damp stain right under a corbel, the string course or a joist, as wide at the foot as at the head, with a
    blunt uneven end."""
    j = lambda a: a + rng.uniform(-0.05, 0.05)
    m = rng.choice((-1, 1))
    for sd, fy, x0, x1, z0, z1, _, key in BLOCKS:      # ends at the first dark stone, no scraps below it
        if sd == side and fy == y and key == 'k_dark' and x0 - 0.2 < x < x1 + 0.2 and z0 < z and z1 > z - length:
            length = max(0.0, z - z1 - 0.05)
    if length < 0.8:
        print('stain hidden', 'out' if side > 0 else 'town', round(x, 2), z)
        return
    pts = [(-0.5, 0), (0.5, 0), (j(0.52), -j(0.76)), (j(0.24), -j(0.94)), (-0.16, -1.0), (j(-0.5), -j(0.84))]
    on_stone(g, side, [(x + m * a * w, z + b * length) for a, b in pts], y)


def moss(g, rng, side, x, z, w, h, off=0.33):
    o, u = fr(side)
    moss_patch(g, rng, o, u, -x if side > 0 else x, z, w, h, off)


def cut(a, b, holes):
    """Interval [a, b] minus the holes."""
    out = [(a, b)]
    for ha, hb in holes:
        nxt = []
        for p, q in out:
            if hb <= p or ha >= q:
                nxt.append((p, q))
                continue
            if ha - p > 0.35:
                nxt.append((p, ha))
            if q - hb > 0.35:
                nxt.append((hb, q))
        out = nxt
    return out


def ashlar(g, rng, side, patches=(), gap=0.11):
    """Coursed blocks of one face; the end blocks run to x = +-8 without a joint, in the tone both ends share."""
    prev = []
    for ci in range(len(COURSES) - 1):
        za, zb = COURSES[ci], COURSES[ci + 1]
        wl, wr = END_W if ci % 2 else END_W[::-1]
        a, b = -HX + wl, HX - wr
        holes = [(p[0], p[1]) for p in patches if p[2] <= ci < p[3]]
        for _ in range(12):      # inner joints, kept off the joints of the course below
            n = rng.choice((4, 5, 5))
            ws = [rng.uniform(1.0, 2.0) for _ in range(n)]
            t = (b - a) / sum(ws)
            xs = [a]
            for w in ws:
                xs.append(xs[-1] + w * t)
            if all(abs(x - p) > 0.4 for x in xs[1:-1] for p in prev):
                break
        prev = xs
        def block(key, x0, x1, off):
            R(g, key, side, x0, x1, za + gap / 2, zb - gap / 2, off)
            BLOCKS.append((side, HY, x0, x1, za + gap / 2, zb - gap / 2, off, key))
        block(END_KEY[ci], -HX, a - gap / 2, END_OFF)
        block(END_KEY[ci], b + gap / 2, HX, END_OFF)
        for k in range(n):
            for p, q in cut(xs[k], xs[k + 1], holes):
                block(shade(rng, za, 2.3, 16), p + gap / 2, q - gap / 2, 0.11 + rng.uniform(0, 0.07))
    for xa, xb, ca, cb in patches:       # rubble patch: smaller, uneven, warmer stones in fresh mortar
        z0, z1 = COURSES[ca], COURSES[cb]
        rows = max(2, round((z1 - z0) / 1.15))
        for r in range(rows):
            n = max(2, round((xb - xa) / 1.25)) - (r % 2)
            ws = [rng.uniform(0.75, 1.25) for _ in range(n)]
            t = (xb - xa) / sum(ws)
            x = xa
            za, zb = z0 + (z1 - z0) * r / rows, z0 + (z1 - z0) * (r + 1) / rows
            for w in ws:
                j = lambda: rng.uniform(0.04, 0.16)
                P(g, 'k_lata' if rng.random() < 0.6 else rng.choice(('k_dark', 'k_mid')), side,
                  [(x + j(), za + j()), (x + w * t - j(), za + j()), (x + w * t - j(), zb - j()), (x + j(), zb - j())],
                  0.1 + rng.uniform(0, 0.08))
                x += w * t


def arrow_slit(g, rng, side, x, z0, h=2.1, off=0.26):
    """Plain upright slit: near-black slot, a jamb each side, lintel and sill in the stone's own tone. The streak
    hangs off one end of the sill, never under the slot (slot + sill + streak would draw a cross)."""
    R(g, 'k_light', side, x - 0.52, x - 0.15, z0, z0 + h, off)
    R(g, 'k_light', side, x + 0.15, x + 0.52, z0, z0 + h, off)
    R(g, 'k_mid', side, x - 0.6, x + 0.6, z0 + h, z0 + h + 0.4, off + 0.03)
    R(g, 'k_mid', side, x - 0.6, x + 0.6, z0 - 0.38, z0, off + 0.03)
    R(g, 'otwor', side, x - 0.15, x + 0.15, z0, z0 + h, off - 0.03)


# ---------------------------------------------------------------- the shared body
def body(g, rng, out_patches=(), town_patches=(), slits=(-4.0, 4.0)):
    BLOCKS.clear()
    # footing rocks, then fitted to the old model's box (it is what the kit measures)
    r = Geo('r')
    for i in range(3):
        xm = -HX + 16 * (i + 0.5) / 3
        for side in (OUT, TOWN):
            rock(r, rng, (xm, side * 3.6), 16 / 3 * 0.55, 0.9, -2.2, rng.uniform(0.2, 0.75))
    vs = [v for vv, _ in r.d.values() for v in vv]
    for ax in range(3):
        lo, hi = min(v[ax] for v in vs), max(v[ax] for v in vs)
        a, b = BOX[ax] if ax < 2 else (BOX[2][0], 0.85)
        for v in vs:
            v[ax] = a + (v[ax] - lo) * (b - a) / (hi - lo)
    for k, (v, f) in r.d.items():
        g.d[k] = (v, f)
    # dark battered plinth with its ledge
    for side in (OUT, TOWN):
        d = 0.9 if side > 0 else 0.6
        q = [(-HX, side * (HY + d), -1.2), (HX, side * (HY + d), -1.2), (HX, side * (HY + 0.2), 2.0), (-HX, side * (HY + 0.2), 2.0)]
        g.poly('k_cokol', q if side < 0 else q[::-1])
        R(g, 'k_cokol', side, -HX, HX, 1.9, 2.3, 0.3)
        q = [(-HX, side * (HY + 0.3), 2.3), (HX, side * (HY + 0.3), 2.3), (HX, side * HY, 2.3), (-HX, side * HY, 2.3)]
        g.poly('k_cokol', q if side < 0 else q[::-1])
    # full mortar core behind the blocks, closed ends (seen where the ground steps and the next piece stands lower)
    for side in (OUT, TOWN):
        R(g, 'fuga', side, -HX, HX, 1.9, H, 0.0)
    for s in (-1, 1):
        x = s * HX
        q = [(x, -HY - 0.6, -1.2), (x, HY + 0.9, -1.2), (x, HY + 0.2, 2.0), (x, HY, 2.3), (x, HY, H), (x, -HY, H), (x, -HY, 2.3), (x, -HY - 0.2, 2.0)]
        g.poly('k_dark', q if s > 0 else q[::-1])
        q = [(x, 3.05, H), (x, 4.25, H), (x, 4.25, 17.7), (x, 3.05, 17.7)]
        g.poly('k_mid', q if s > 0 else q[::-1])
    ashlar(g, rng, OUT, out_patches)
    ashlar(g, rng, TOWN, town_patches)
    # string course outside
    box(g, 'k_mid', -HX, HX, HY, HY + 0.42, 9.5, 10.0, skip=('-y', '-x', '+x'))
    # walkway: mortar bed and flags (the end flags run out without a joint)
    g.poly('fuga', [(-HX, -HY, H - 0.03), (HX, -HY, H - 0.03), (HX, HY + 0.06, H - 0.03), (-HX, HY + 0.06, H - 0.03)])
    xs = [-HX, -5.0, -1.7, 1.6, 4.9, HX]
    for i in range(5):
        for ya, yb in ((-HY, 0.1), (0.1, HY)):
            e0, e1 = 0.0 if i == 0 else 0.05, 0.0 if i == 4 else 0.05
            key = 'k_flag' if i in (0, 4) else rng.choice(('k_flag', 'k_mid', 'k_dark'))
            g.poly(key, [(xs[i] + e0, ya + 0.04, H), (xs[i + 1] - e1, ya + 0.04, H), (xs[i + 1] - e1, yb - 0.04, H), (xs[i] + e0, yb - 0.04, H)])
    # corbels (two steps) and the projecting parapet
    for i in range(8):
        xc = PERIOD * (2 * i - 7) / 16
        for za, zb, d, key in ((14.4, 15.2, 0.55, 'k_mid'), (15.2, H, 1.25, 'k_light')):
            box(g, key, xc - 0.38, xc + 0.38, HY, HY + d, za, zb, skip=('-y', '+z'))
    g.poly('otwor', [(-HX, HY, H), (-HX, 4.25, H), (HX, 4.25, H), (HX, HY, H)])
    R(g, 'fuga', OUT, -HX, HX, H, 17.7, 0.0, 4.25)
    R(g, 'k_dark', TOWN, -HX, HX, H - 0.05, 17.7, 0.0, -3.05)
    g.poly('k_mid', [(-HX, 3.05, 17.7), (HX, 3.05, 17.7), (HX, 4.25, 17.7), (-HX, 4.25, 17.7)])
    cx = [-HX, -5.9] + sorted(rng.uniform(-1, 1) * 0.5 + c for c in (-3.6, -1.3, 1.2, 3.6)) + [5.9, HX]
    for i in range(7):
        end = i in (0, 6)
        b = ('k_mid' if end else shade(rng), cx[i] + (0 if i == 0 else 0.05), cx[i + 1] - (0 if i == 6 else 0.05),
             0.06 if end else rng.uniform(0.03, 0.07))
        R(g, b[0], OUT, b[1], b[2], H + 0.05, 17.65, b[3], 4.25)
        BLOCKS.append((OUT, 4.25, b[1], b[2], H + 0.05, 17.65, b[3], b[0]))
    # merlons with a plain upright loop and the slate saddle caps
    for m in range(4):
        xc = PERIOD * (2 * m - 3) / 8
        key = 'k_mid' if m in (0, 3) else rng.choice(('k_mid', 'k_light', 'k_dark'))
        y0, y1, w = 3.05, 4.25, 1.15
        box(g, key, xc - w, xc + w, y0, y1, 17.7, 20.1, skip=('-z', '+z'))
        fk = 'k_light' if key != 'k_light' else 'k_mid'
        R(g, fk, OUT, xc - 0.42, xc + 0.42, 18.05, 19.75, 0.04, y1)
        R(g, 'otwor', OUT, xc - 0.14, xc + 0.14, 18.2, 19.6, 0.08, y1)
        a, b, ym, zc = xc - w - 0.15, xc + w + 0.15, 3.65, 20.1
        g.poly('dach', [(a, y1 + 0.25, zc), (a, ym, zc + 0.75), (b, ym, zc + 0.75), (b, y1 + 0.25, zc)])
        g.poly('dach', [(a, y0 - 0.25, zc), (b, y0 - 0.25, zc), (b, ym, zc + 0.75), (a, ym, zc + 0.75)])
        g.poly('listwy', [(a, y0 - 0.25, zc), (a, ym, zc + 0.75), (a, y1 + 0.25, zc)])
        g.poly('listwy', [(b, y1 + 0.25, zc), (b, ym, zc + 0.75), (b, y0 - 0.25, zc)])
        g.poly('listwy', [(a, y0 - 0.25, zc), (a, y1 + 0.25, zc), (b, y1 + 0.25, zc), (b, y0 - 0.25, zc)])
    for x in slits:
        arrow_slit(g, rng, OUT, x, 10.75)
    # roofed wall walk: posts with knee braces to both sides, head beam, lean-to
    for x in (-PERIOD / 3, 0.0, PERIOD / 3):
        box(g, 'drewno', x - 0.25, x + 0.25, -HY + 0.05, -HY + 0.55, H, 19.3, skip=('-z', '+z'))
        for s in (-1, 1):
            p = [(x + s * 0.25, 17.9), (x + s * 0.25, 18.3), (x + s * 1.25, 19.3), (x + s * 1.65, 19.3)]
            pts = [p[0], p[3], p[2], p[1]]
            P(g, 'drewno2', TOWN, pts, -0.12)
            P(g, 'drewno2', OUT, pts, 0.0, -HY + 0.45)
            q = [(p[0][0], -HY + 0.12, p[0][1]), (p[0][0], -HY + 0.45, p[0][1]), (p[3][0], -HY + 0.45, p[3][1]), (p[3][0], -HY + 0.12, p[3][1])]
            g.poly('drewno2', q if s > 0 else q[::-1])
            q = [(p[1][0], y_, p[1][1]) for y_ in (-HY + 0.12, -HY + 0.45)] + [(p[2][0], y_, p[2][1]) for y_ in (-HY + 0.45, -HY + 0.12)]
            g.poly('drewno2', q[::-1] if s > 0 else q)
    box(g, 'drewno', -HX, HX, -HY + 0.05, -HY + 0.65, 19.3, 19.75, skip=('-x', '+x', '+z'))
    lo, hi = -4.2, 3.05
    roof_plane(g, (HX, lo, 19.25), (-HX, lo, 19.25), (HX, hi, 20.55), (-HX, hi, 20.55), bands=4)
    g.poly('deski', [(-HX, lo, 19.13), (-HX, hi, 20.43), (HX, hi, 20.43), (HX, lo, 19.13)])
    R(g, 'listwy', OUT, -HX, HX, 20.43, 20.55, 0.0, hi)
    R(g, 'drewno2', TOWN, -HX, HX, 19.0, 19.25, 0.0, -lo)
    g.poly('drewno2', [(-HX, lo, 19.0), (-HX, lo + 0.12, 19.14), (HX, lo + 0.12, 19.14), (HX, lo, 19.0)])
    # town face: the walkway's timber edge on joists with struts into the wall (each a closed triangle; the joists
    # stand between the posts, so no post, edge and strut ever line up into a cross)
    box(g, 'deski2', -HX, HX, -HY - 0.55, -HY + 0.06, 15.6, 16.02, skip=('+y', '-x', '+x'))
    for x in (PERIOD * k / 9 for k in (-4, -2, -1, 1, 2, 4)):
        box(g, 'drewno', x - 0.2, x + 0.2, -HY - 0.8, -HY, 15.15, 15.6, skip=('+y', '+z'))
        w = 0.16
        a, b = (-HY - 0.1, 13.2), (-HY - 0.75, 15.15)
        g.poly('drewno2', [(x - w, a[0], a[1]), (x + w, a[0], a[1]), (x + w, b[0], b[1]), (x - w, b[0], b[1])])
        for s in (-1, 1):
            q = [(x + s * w, *a), (x + s * w, -HY, 13.5), (x + s * w, b[0] + 0.45, b[1]), (x + s * w, *b)]
            g.poly('drewno2', q if s > 0 else q[::-1])


def grime(g, rng, side, x, w):
    """Rising damp: a low band on the ledge with a shallow uneven rim."""
    z = 2.3
    xs = (1.0, 0.62, 0.2, -0.25, -0.68, -1.0)
    hs = (0.3, 0.75, 0.6, 0.85, 0.55, 0.25)
    on_stone(g, side, [(x - w, z), (x + w, z)] + [(x + w * a, z + h * rng.uniform(0.85, 1.15)) for a, h in zip(xs, hs)])


# ---------------------------------------------------------------- variants
CORB = PERIOD / 16      # corbels stand at the odd multiples, the gaps between them at the even ones
JOIST = PERIOD / 9


def var_a():
    g = Geo('mur')
    rng = random.Random(1701)
    body(g, rng, slits=(-CORB * 4, CORB * 4))
    for k, l in ((-7, 1.6), (-1, 2.4), (1, 1.5), (7, 2.2)):
        stain(g, rng, OUT, k * CORB, 14.4, l)
    for x, l, w in ((1.5, 2.6, 0.8),):
        stain(g, rng, OUT, x, 9.5, l, w)
    for x in (-2.4, 1.7):
        stain(g, rng, OUT, x, 17.7, 1.2, w=0.6, y=4.25)
    for x, w in ((-4.6, 1.5), (2.6, 1.8)):
        grime(g, rng, OUT, x, w)
    moss(g, rng, OUT, -1.6, 2.5, 1.4, 1.0)
    moss(g, rng, OUT, 4.9, 2.4, 1.0, 0.7)
    # town face: a low relieving arch, walled up with rubble
    xc, zc, ri, ro, n = 2.6, 3.9, 2.2, 3.0, 7
    arc = lambda r, k: (xc + r * math.cos(math.pi * k / n), zc + r * 0.8 * math.sin(math.pi * k / n))
    P(g, 'fuga', TOWN, [(xc - ro, 2.3), (xc + ro, 2.3)] + [arc(ro, k) for k in range(n + 1)], 0.21)
    for k in range(n):
        m = 0.05
        P(g, ('k_mid', 'k_light', 'k_dark')[(k * 2) % 3], TOWN, [arc(ri, k + m), arc(ro, k + m), arc(ro, k + 1 - m), arc(ri, k + 1 - m)], 0.3)
    for zz0, zz1, cuts in ((2.35, 3.5, (-2.15, -0.7, 0.8, 2.15)), (3.6, 4.6, (-2.05, -1.0, 0.6, 2.05)), (4.7, 5.5, (-1.3, 0.1, 1.3))):
        for p, q in zip(cuts, cuts[1:]):
            R(g, 'k_lata' if rng.random() < 0.5 else 'k_dark', TOWN, xc + p + 0.05, xc + q - 0.05, zz0, zz1, 0.26)
    for k, l in ((-2, 3.6),):
        stain(g, rng, TOWN, k * JOIST, 13.2, l, 0.6)
    for x, l, w in ((-0.75, 3.9, 0.7), (5.05, 3.0, 0.8)):
        stain(g, rng, TOWN, x, 15.6, l, w)
    grime(g, rng, TOWN, -3.6, 1.8)
    moss(g, rng, TOWN, -5.0, 2.5, 1.1, 0.8)
    return g


def buttress(g, rng, xc, w=1.15, top=9.45, sh=8.0):
    """Battered buttress on the outside, its weathered slope dying under the string course."""
    y0, y1 = 4.45, 4.12
    yy = lambda z: y0 + (y1 - y0) * (z + 1.2) / (sh + 1.2)
    g.poly('fuga', [(xc + w, y0, -1.2), (xc - w, y0, -1.2), (xc - w, y1, sh), (xc + w, y1, sh)])
    for s in (-1, 1):
        q = [(xc + s * w, HY, -1.2), (xc + s * w, y0, -1.2), (xc + s * w, y1, sh), (xc + s * w, HY, top)]
        g.poly('k_dark', q if s > 0 else q[::-1])
    zs = [-1.2, 2.0, 3.6, 5.0, 6.6, sh]
    for i in range(5):
        a, b = zs[i] + (0.05 if i else 0), zs[i + 1] - 0.05
        cutx = [-w, w] if i in (0, 2, 4) else [-w, -w + 2 * w * (0.4 if i == 1 else 0.58), w]
        for p, q in zip(cutx, cutx[1:]):
            key = 'k_cokol' if i == 0 else rng.choice(('k_mid', 'k_light', 'k_dark', 'k_mid'))
            m = 0.05 if len(cutx) > 2 else 0.0
            g.poly(key, [(xc + q - (m if q < w else 0), yy(a) + 0.07, a), (xc + p + (m if p > -w else 0), yy(a) + 0.07, a),
                         (xc + p + (m if p > -w else 0), yy(b) + 0.07, b), (xc + q - (m if q < w else 0), yy(b) + 0.07, b)])
    e = 0.12
    for s in (-1, 1):
        q = [(xc + s * (w + e), y1 + 0.2, sh - 0.12), (xc + s * (w + e), HY, top), (xc + s * (w + e), HY, sh - 0.12)]
        g.poly('k_light', q if s > 0 else q[::-1])
    g.poly('k_light', [(xc + w + e, y1 + 0.2, sh - 0.12), (xc - w - e, y1 + 0.2, sh - 0.12), (xc - w - e, HY, top), (xc + w + e, HY, top)])
    g.poly('k_dark', [(xc + w + e, y1 + 0.2, sh - 0.12), (xc + w + e, HY, sh - 0.12), (xc - w - e, HY, sh - 0.12), (xc - w - e, y1 + 0.2, sh - 0.12)])


def ivy(g, rng, x, z0):
    """Ivy spread along the plinth and up to z 6.5: a few ragged mats, loose leaves standing off them, two bare stems at the foot."""
    mats = [(x - 0.2, z0 + 0.75, 2.5, 0.95), (x + 1.2, z0 + 2.0, 1.05, 1.3), (x - 1.2, z0 + 1.75, 0.8, 0.95), (x + 0.75, z0 + 3.5, 0.75, 0.8)]
    for i, (cx, cz, w, h) in enumerate(mats):
        pts = []
        for k in range(10):
            a = 2 * math.pi * k / 10 + 0.2
            rr = rng.uniform(0.95, 1.12) if k % 2 else rng.uniform(0.55, 0.72)
            pts.append((cx + math.cos(a) * w * rr, cz + math.sin(a) * h * rr))
        P(g, 'mech' if i % 2 else 'mech2', OUT, pts, 0.31 + 0.04 * (i % 2))
    for _ in range(26):
        cx, cz, w, h = rng.choice(mats)
        a, r = rng.uniform(0, 6.28), rng.uniform(0.5, 1.1)
        px, pz, s = cx + math.cos(a) * w * r, max(cz + math.sin(a) * h * r, z0 + 0.2), rng.uniform(0.24, 0.4)
        y = HY + 0.36
        g.poly(rng.choice(('mech', 'mech2')), [(px, y + 0.22, pz - s * 1.1), (px - s, y + 0.1, pz), (px, y, pz + s * 0.6), (px + s, y + 0.1, pz)])
    # the foot of it hangs over the plinth down to the ground
    pts = [(x + a, z) for a, z in ((-2.3, 2.3), (-1.9, 1.3), (-1.2, 1.7), (-0.7, 0.5), (0.0, 0.2), (0.5, 1.1), (1.1, 0.6), (1.7, 1.5), (2.0, 2.3))]
    g.poly('mech', [(a, HY + 0.7 - 0.3 * (z - 0.2) / 2.1, z) for a, z in pts])


LIGHTS = []


def torch(g, x, z):
    """Torch seated in an iron cup against the town face: wall plate, cup held by an arm and a strut below it."""
    y = -HY - 0.75
    R(g, 'metal', TOWN, x - 0.2, x + 0.2, z - 1.0, z + 0.5, 0.27)
    box(g, 'metal', x - 0.08, x + 0.08, y, -HY - 0.2, z - 0.12, z + 0.04, skip=('+y', '-y'))
    for s in (-1, 1):       # solid iron cheek between arm and wall, no thin arm on its own
        q = [(x + s * 0.06, -HY - 0.27, z - 0.95), (x + s * 0.06, -HY - 0.27, z - 0.1), (x + s * 0.06, y - 0.05, z - 0.1)]
        g.poly('metal', q if s > 0 else q[::-1])
    g.poly('metal', [(x - 0.06, -HY - 0.27, z - 0.95), (x + 0.06, -HY - 0.27, z - 0.95), (x + 0.06, y - 0.05, z - 0.1), (x - 0.06, y - 0.05, z - 0.1)])
    prism(g, 'drewno2', circle(x, y, 0.11, 5), z - 0.7, z + 0.75, caps=(True, False), prof_top=circle(x, y, 0.17, 5))
    prism(g, 'metal', circle(x, y, 0.2, 6), z + 0.55, z + 1.0, caps=(True, True), prof_top=circle(x, y, 0.38, 6))
    prism(g, 'ogien', circle(x, y, 0.26, 5), z + 1.0, z + 1.35, caps=(False, False), prof_top=circle(x, y, 0.36, 5))
    cone(g, 'ogien', (x, y), 0.36, z + 1.35, z + 2.25, n=5)
    LIGHTS.append((x, y - 0.9, z + 1.5))


def var_b():
    g = Geo('mur')
    rng = random.Random(1716)
    LIGHTS.clear()
    body(g, rng, out_patches=((-0.6, 2.9, 1, 3),), town_patches=((-5.6, -2.3, 2, 4),), slits=(0.0, CORB * 4))
    buttress(g, rng, -4.0)
    ivy(g, rng, 4.5, 2.2)
    for k, l in ((-3, 1.5), (7, 1.7)):
        stain(g, rng, OUT, k * CORB, 14.4, l)
    for x, l, w in ((-1.7, 3.4, 0.9), (3.6, 1.6, 0.8)):
        stain(g, rng, OUT, x, 9.5, l, w)
    stain(g, rng, OUT, -1.6, 17.7, 1.2, w=0.6, y=4.25)
    grime(g, rng, OUT, -1.2, 1.4)
    moss(g, rng, OUT, 1.6, 2.4, 1.2, 0.8)
    torch(g, 3.1, 7.2)
    for k, l in ((-1, 2.6), (4, 1.8)):
        stain(g, rng, TOWN, k * JOIST, 13.2, l, 0.6)
    stain(g, rng, TOWN, -4.3, 15.6, 3.8, 0.8)
    grime(g, rng, TOWN, 0.6, 1.7)
    moss(g, rng, TOWN, 4.6, 2.5, 1.2, 0.8)
    return g


VARIANTS = {'a': var_a, 'b': var_b}


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    kit._matcache.clear()


def export():
    lines = []
    for vn, fn in VARIANTS.items():
        reset()
        coll = bpy.data.collections.new('mur')
        bpy.context.scene.collection.children.link(coll)
        g = fn()
        objs = g.build(coll)
        for o in objs:
            bm = bmesh.new()
            bm.from_mesh(o.data)
            bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0005)
            bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=0.0005)
            bm.to_mesh(o.data)
            bm.free()
        for o in bpy.context.scene.objects:
            o.select_set(o in objs)
        bpy.context.view_layer.objects.active = objs[0]
        path = os.path.join(HERE, f'v2_{vn}.glb')
        bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True, export_yup=True,
                                  export_apply=True, export_materials='EXPORT')
        tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in objs)
        ext = [(min(v.co[i] for o in objs for v in o.data.vertices), max(v.co[i] for o in objs for v in o.data.vertices)) for i in range(3)]
        for i in range(3):
            assert all(abs(p - q) < 0.002 for p, q in zip(ext[i], BOX[i])), (vn, i, ext[i], BOX[i])
        lines.append(f'v2_{vn}: {tris} tris (limit {LIMIT}, v01_a_odcinek 841) meshes {len(objs)} box ' +
                     ' '.join(f'{n} {p:.3f}..{q:.3f}' for n, (p, q) in zip('xyz', ext)) + f', {os.path.getsize(path)} B')
        for o in objs:
            print('   ', o.name, sum(len(p.vertices) - 2 for p in o.data.polygons))
    print('\n'.join(lines))
    with open(os.path.join(HERE, 'budzet_v2.txt'), 'w') as f:
        f.write('\n'.join(lines) + '\n')


if __name__ == '__main__':
    args = sys.argv[1:]
    if args[0] == 'export':
        export()
    else:
        import scene
        scene.render(sys.modules[__name__], args[1] if len(args) > 1 else '1,2,3',
                     int(args[2]) if len(args) > 2 else 24, int(args[3]) if len(args) > 3 else 100)
