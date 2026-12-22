"""miasto.baszty (R13): towers of the town wall, kit slot `wall:tower`, two variants per version.

    python3 build.py export 1|2          -> v<N>_a.glb, v<N>_b.glb (+ budzet_v<N>.txt)
    python3 build.py render 1|2 [shots] [samples] [pct]   -> v<N>_1.png .. v<N>_3.png (Cycles)

v1  a  round tower, R 7.5: battered dark plinth, coursed ashlar in the wall kit's three tones, string course,
       stepped corbels (machicolation), parapet with merlons (top 24.8), a tall kicked slate cone on a drum behind
       the merlons, one lit dormer, a red swallow-tailed pennant on the finial; slits (dark), a lit window over a
       timber door on the town side, a lantern seated on a two-armed bracket.
    b  square tower 13.2 x 13.2: stone to 18.6, a timber gallery (ganek) all round on joists with knee braces,
       board breastwork, posts, an open band under a red-tiled hipped roof (daszek) with a chimney; lit window in the
       gallery and one in the stone on the town side, door and lantern below.
v2  a  octagonal stone tower with an overhanging half-timbered storey (white plaster, dark beams, no crosses: only
       studs, sills and A-braces at the corners) on stone corbels, a tall octagonal slate helm with an iron vane.
    b  open-gorge D tower (the round front faces outside, the back is open to the town): timber floors at 8 and 16,
       ladders, barrels, lanterns inside, merlons on the shell and a red-tiled half-cone roof over the platform.

Axes: 1 unit = 1 stud, Z up, outside of the town = +Y (wall kit convention), town side = Blender -Y (front).
Pivot: the tower's axis at ground level z = 0; footing rocks go down to z = -2.2 (like city_tower_02).
Meshes `bsz_<material>__<RobloxMaterial>`, one flat colour each; Neon only for lit windows / lanterns.
"""
import bpy, bmesh, sys, os, math, random
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from kit import *          # noqa: E402,F401,F403
import kit                 # noqa: E402

LIGHTS = []                # (variant, (x, y, z), energy) render-only warm fills for the Neon


def neon_at(p, e=120.0):
    LIGHTS.append((CUR[0], tuple(p), e))


CUR = ['a']
V3 = [False]               # v3 = v1 + critic fixes (darker plinth, streaks, stone-coloured slit frames, ...)
DRNG = random.Random(1333)  # streaks under slits / merlons (v3)
PLINTH = [2.8]
AVOID = []                 # 2D points (windows) the v3 streaks under the corbels keep clear of             # top of the battered plinth (v3: 2.0)


def v3_mats():
    """v3 tones: plinth ~25 % darker, lightest block tone ~15 % darker, darker streaks, black slit holes,
    and a one-tone-lighter wood set used by v3_b's gallery."""
    kit.MATS.update({
        'k_cokol': ('403E3B', 'Slate', 0.97),
        'k_light': ('8E8B85', 'Slate', 0.9),
        'k_mid': ('817E79', 'Slate', 0.9),
        'zacieki': ('46443F', 'Slate', 0.97),
        'otwor': ('0B0B0B', 'Slate', 1.0),
        'drewno_j': ('4D3A2B', 'Wood', 0.85),
        'drewno2_j': ('5E4A38', 'Wood', 0.88),
        'deski_j': ('46352A', 'WoodPlanks', 0.85),
        'deski2_j': ('5C4734', 'WoodPlanks', 0.9),
    })


# ================================================================ small parts
def open_offset(pts, d):
    """Offsets an open polyline (CCW sense: outward = right of travel) by d, mitred inside, square at the ends."""
    out = []
    n = len(pts)
    for i in range(n):
        if i == 0:
            a, b = pts[0], pts[1]
            nn = norm2((b[1] - a[1], -(b[0] - a[0])))
            out.append((a[0] + nn[0] * d, a[1] + nn[1] * d))
        elif i == n - 1:
            a, b = pts[-2], pts[-1]
            nn = norm2((b[1] - a[1], -(b[0] - a[0])))
            out.append((b[0] + nn[0] * d, b[1] + nn[1] * d))
        else:
            a, b, c = pts[i - 1], pts[i], pts[i + 1]
            n1 = norm2((b[1] - a[1], -(b[0] - a[0])))
            n2 = norm2((c[1] - b[1], -(c[0] - b[0])))
            k = 1 + n1[0] * n2[0] + n1[1] * n2[1]
            out.append((b[0] + d * (n1[0] + n2[0]) / k, b[1] + d * (n1[1] + n2[1]) / k))
    return out


def strip(g, key, pts, z0, z1, closed=False, flip=False):
    """Vertical faces along a polyline (outward = right of travel; flip for the inside)."""
    n = len(pts)
    for i in range(n if closed else n - 1):
        j = (i + 1) % n
        q = [(*pts[i], z0), (*pts[j], z0), (*pts[j], z1), (*pts[i], z1)]
        g.poly(key, q[::-1] if flip else q)


def band(g, key, inner, outer, z, up=True, closed=False):
    """Horizontal ring band between two polylines at height z."""
    n = len(inner)
    for i in range(n if closed else n - 1):
        j = (i + 1) % n
        q = [(*inner[i], z), (*inner[j], z), (*outer[j], z), (*outer[i], z)]
        g.poly(key, q[::-1] if up else q)


def samples(pts, step, closed=True):
    """Evenly spaced points (and unit tangents) along a polyline."""
    segs = [(pts[i], pts[(i + 1) % len(pts)]) for i in range(len(pts) if closed else len(pts) - 1)]
    L = sum(math.dist(a, b) for a, b in segs)
    k = max(2, int(round(L / step)))
    out = []
    for m in range(k):
        d = L * (m + 0.5) / k
        for a, b in segs:
            s = math.dist(a, b)
            if d <= s:
                t = d / s
                out.append(((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t), norm2((b[0] - a[0], b[1] - a[1]))))
                break
            d -= s
    return out


def footing(g, rng, prof, closed=True):
    fp = offset(prof, 0.9) if closed else open_offset(prof, 0.9)
    for i in range(len(fp) if closed else len(fp) - 1):
        a, b = fp[i], fp[(i + 1) % len(fp)]
        mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        u = norm2((b[0] - a[0], b[1] - a[1]))
        rock(g, rng, mid, math.dist(a, b) * 0.6 + 0.4, 1.0, -2.2, rng.uniform(0.2, 0.8), rot=math.atan2(u[1], u[0]))


def stone_body(g, rng, prof, z_top, z_string=None, closed=True, skip_edge=None):
    """Footing rocks, battered dark plinth, ledge, mortar core and coursed ashlar to z_top, string course."""
    footing(g, rng, prof, closed)
    off = (lambda p, d: offset(p, d)) if closed else (lambda p, d: open_offset(p, d))
    pb = off(prof, 0.85)
    pt = PLINTH[0]
    n = len(prof)
    for i in range(n if closed else n - 1):
        j = (i + 1) % n
        key = 'k_cokol' if rng.random() < 0.7 else 'k_dark'
        if V3[0]:
            key = 'k_cokol'
        g.poly(key, [(*pb[i], -0.6), (*pb[j], -0.6), (*prof[j], pt), (*prof[i], pt)])
    ledge = off(prof, 0.25)
    strip(g, 'k_cokol' if V3[0] else 'k_dark', ledge, pt - 0.25, pt + 0.2, closed)
    band(g, 'k_cokol' if V3[0] else 'k_dark', prof, ledge, pt + 0.2, True, closed)
    strip(g, 'fuga', prof, pt, z_top, closed)
    courses = make_courses(pt + 0.2, z_top, rng)
    ashlar_profile(g, prof, courses, rng, closed=closed, skip_edge=skip_edge, zrange=(pt + 0.2, z_top))
    if z_string:
        sc = off(prof, 0.42)
        strip(g, 'k_light', sc, z_string, z_string + 0.5, closed)
        band(g, 'k_light', prof, sc, z_string + 0.5, True, closed)
        band(g, 'k_dark', prof, sc, z_string, False, closed)
    return courses


def parapet(g, rng, prof, zb, out=1.0, closed=True, z_merl=22.0, z_top=24.8, step=2.75, gap_ends=False):
    """Stepped corbels from zb, breastwork face to z_merl, merlons with caps to z_top (crenels between)."""
    off = (lambda p, d: offset(p, d)) if closed else (lambda p, d: open_offset(p, d))
    zc = zb + 1.6          # corbel top = parapet bottom
    for c, u in samples(prof, step, closed):
        nn = (u[1], -u[0])
        for st, (z0, z1, d) in enumerate(((zb, zb + 0.8, 0.5), (zb + 0.8, zc, out + 0.05))):
            cc = (c[0] + nn[0] * d / 2, c[1] + nn[1] * d / 2)
            obox(g, 'k_light' if st else 'k_mid', cc, u, 0.42, d / 2, z0, z1, skip=('b',) if st else ())
    strip(g, 'fuga', prof, zb - 0.2, z_merl, closed)         # the core goes on behind the corbels
    po = off(prof, out)
    pi_ = off(prof, out - 0.9)
    band(g, 'otwor', prof, po, zc, False, closed)           # dark machicolation underside
    strip(g, 'k_mid', po, zc, z_merl, closed)
    strip(g, 'k_dark', pi_, zc - 0.4, z_merl, closed, flip=True)
    band(g, 'k_light', pi_, po, z_merl, True, closed)
    ashlar_profile(g, po, [zc, z_merl], rng, closed=closed, gap=0.1, out=0.06, bmin=1.4, bmax=2.6)
    if not closed:
        for e in (0, -1):
            a, b = pi_[e], po[e]
            q = [(*a, zc), (*b, zc), (*b, z_merl), (*a, z_merl)]
            g.poly('k_light', q if e == 0 else q[::-1])
    hm = z_top - 0.3
    for c, u in samples(po, 3.0, closed):
        nn = (u[1], -u[0])
        cc = (c[0] - nn[0] * 0.45, c[1] - nn[1] * 0.45)
        obox(g, shade(rng), cc, u, 0.8, 0.45, z_merl, hm, skip=('b',))
        obox(g, 'k_light', cc, u, 0.9, 0.55, hm, z_top)
        rect_on(g, 'otwor', c, u, -0.12, 0.12, z_merl + 0.45, hm - 0.45, 0.02)   # loop in the merlon (vertical only)
    if V3[0]:   # rain streaks: down the breastwork under the merlons, and down the body under the corbels
        for c, u in samples(po, 3.0, closed):
            drip(g, DRNG, c, u, DRNG.uniform(-0.5, 0.5), z_merl, DRNG.uniform(0.6, z_merl - zc - 0.1), 0.12,
                 w=DRNG.uniform(0.35, 0.6))
        for k, (c, u) in enumerate(samples(prof, 3.0, closed)):
            if k % 3 == 1 or any(math.dist(c, q) < 2.2 for q in AVOID):
                continue
            drip(g, DRNG, c, u, DRNG.uniform(-0.8, 0.8), zb - 0.05, DRNG.uniform(2.5, 6.5), 0.24,
                 w=DRNG.uniform(0.4, 0.75))
    return po, pi_


# ---- openings (no cross bars anywhere: slits are plain, windows have two upright bars)
def slit(g, o, u, s, z0, h=2.4, off=0.2):
    if V3[0]:   # frame in the stone's own tone, black slot, a streak running down from the sill
        rect_on(g, 'k_mid', o, u, s - 0.5, s - 0.15, z0 - 0.3, z0 + h + 0.3, off)
        rect_on(g, 'k_mid', o, u, s + 0.15, s + 0.5, z0 - 0.3, z0 + h + 0.3, off)
        rect_on(g, 'k_dark', o, u, s - 0.55, s + 0.55, z0 + h, z0 + h + 0.42, off + 0.03)
        rect_on(g, 'k_dark', o, u, s - 0.55, s + 0.55, z0 - 0.42, z0, off + 0.03)
        rect_on(g, 'otwor', o, u, s - 0.15, s + 0.15, z0, z0 + h, off - 0.04)
        drip(g, DRNG, o, u, s + DRNG.uniform(-0.1, 0.1), z0 - 0.42, DRNG.uniform(1.6, min(4.5, z0 - PLINTH[0] - 0.6)),
             off + 0.02, w=DRNG.uniform(0.45, 0.65))
        return
    rect_on(g, 'k_light', o, u, s - 0.5, s - 0.15, z0 - 0.3, z0 + h + 0.3, off)
    rect_on(g, 'k_light', o, u, s + 0.15, s + 0.5, z0 - 0.3, z0 + h + 0.3, off)
    rect_on(g, 'k_light', o, u, s - 0.55, s + 0.55, z0 + h, z0 + h + 0.42, off + 0.03)
    rect_on(g, 'k_light', o, u, s - 0.55, s + 0.55, z0 - 0.42, z0, off + 0.03)
    rect_on(g, 'otwor', o, u, s - 0.15, s + 0.15, z0, z0 + h, off - 0.04)


def window(g, o, u, s, z0, w=1.3, h=2.0, off=0.2, glow=True, shutters=True):
    key = 'ogien' if glow else 'otwor'
    FR = 'k_mid' if V3[0] else 'k_light'
    rect_on(g, key, o, u, s - w / 2, s + w / 2, z0, z0 + h, off - 0.05)
    face_poly(g, key, o, u, [(s - w / 2, z0 + h), (s + w / 2, z0 + h), (s + w * 0.32, z0 + h + w * 0.34),
                             (s, z0 + h + w * 0.46), (s - w * 0.32, z0 + h + w * 0.34)], off - 0.05)
    for bx_ in (s - w / 6, s + w / 6):
        rect_on(g, 'metal', o, u, bx_ - 0.05, bx_ + 0.05, z0, z0 + h + w * 0.4, off)
    rect_on(g, FR, o, u, s - w / 2 - 0.35, s - w / 2, z0, z0 + h, off + 0.02)
    rect_on(g, FR, o, u, s + w / 2, s + w / 2 + 0.35, z0, z0 + h, off + 0.02)
    rect_on(g, FR, o, u, s - w / 2 - 0.45, s + w / 2 + 0.45, z0 - 0.4, z0, off + 0.12)
    # arched head: three stones round the arch
    r0, r1 = w / 2, w / 2 + 0.45
    for k in range(3):
        a0, a1 = math.pi * k / 3, math.pi * (k + 1) / 3
        pts = [(s + r1 * math.cos(a0), z0 + h + r1 * math.sin(a0) * 0.8), (s + r1 * math.cos(a1), z0 + h + r1 * math.sin(a1) * 0.8),
               (s + r0 * math.cos(a1), z0 + h + r0 * math.sin(a1) * 0.8), (s + r0 * math.cos(a0), z0 + h + r0 * math.sin(a0) * 0.8)]
        face_poly(g, FR, o, u, pts, off + 0.04)
    if shutters:
        rect_on(g, 'deski2', o, u, s - w / 2 - 1.25, s - w / 2 - 0.4, z0 - 0.05, z0 + h + 0.1, off + 0.1)
        rect_on(g, 'deski2', o, u, s + w / 2 + 0.4, s + w / 2 + 1.25, z0 - 0.05, z0 + h + 0.1, off + 0.1)
    if glow:
        n = (u[1], -u[0])
        neon_at((o[0] + u[0] * s - n[0] * 1.5, o[1] + u[1] * s - n[1] * 1.5, z0 + h / 2), 90.0)


def rect_window(g, o, u, s, z0, w=1.0, h=1.6, off=0.2, outward_light=True):
    """Small square-headed lit window: Neon pane, two upright iron bars (never a single cross bar), stone jambs,
    lintel and a projecting sill in the stone's own tones."""
    rect_on(g, 'ogien', o, u, s - w / 2, s + w / 2, z0, z0 + h, off - 0.05)
    for bx_ in (s - w / 6, s + w / 6):
        rect_on(g, 'metal', o, u, bx_ - 0.05, bx_ + 0.05, z0, z0 + h, off)
    rect_on(g, 'k_mid', o, u, s - w / 2 - 0.32, s - w / 2, z0, z0 + h, off + 0.03)
    rect_on(g, 'k_mid', o, u, s + w / 2, s + w / 2 + 0.32, z0, z0 + h, off + 0.03)
    rect_on(g, 'k_dark', o, u, s - w / 2 - 0.4, s + w / 2 + 0.4, z0 + h, z0 + h + 0.45, off + 0.05)
    n = (u[1], -u[0])
    c = (o[0] + u[0] * s + n[0] * (off + 0.12), o[1] + u[1] * s + n[1] * (off + 0.12))
    obox(g, 'k_dark', c, u, w / 2 + 0.4, 0.2, z0 - 0.3, z0)
    d = 1.4 if outward_light else -1.5
    neon_at((o[0] + u[0] * s + n[0] * d, o[1] + u[1] * s + n[1] * d, z0 + h / 2), 70.0)


def door(g, o, u, s, z0, w=2.8, h=4.4, off=0.2):
    """Arched plank door: vertical boards, two full-width iron straps, voussoirs, a threshold stone."""
    FR = 'k_mid' if V3[0] else 'k_light'
    rect_on(g, 'otwor', o, u, s - w / 2 - 0.1, s + w / 2 + 0.1, z0, z0 + h, off - 0.02)
    nb = 5
    for k in range(nb):
        rect_on(g, 'deski' if k % 2 else 'deski2', o, u, s - w / 2 + w * k / nb, s - w / 2 + w * (k + 1) / nb,
                z0, z0 + h - 0.1, off)
    pts = [(s + w / 2 * math.cos(math.pi * k / 6), z0 + h + w / 2 * 0.7 * math.sin(math.pi * k / 6)) for k in range(7)]
    face_poly(g, 'deski', o, u, pts, off)
    for zz in (z0 + 1.0, z0 + h - 1.0):
        rect_on(g, 'metal', o, u, s - w / 2, s + w / 2, zz, zz + 0.22, off + 0.04)
    rect_on(g, 'metal', o, u, s + w / 2 - 0.65, s + w / 2 - 0.4, z0 + 2.0, z0 + 2.4, off + 0.06)
    r0, r1 = w / 2 + 0.05, w / 2 + 0.7
    for k in range(5):
        a0, a1 = math.pi * k / 5, math.pi * (k + 1) / 5
        P = lambda r, a: (s + r * math.cos(a), z0 + h + r * math.sin(a) * 0.7)
        face_poly(g, FR if k != 2 else ('k_dark' if V3[0] else 'k_mid'), o, u, [P(r1, a0), P(r1, a1), P(r0, a1), P(r0, a0)], off + 0.08)
    for side in (-1, 1):
        rect_on(g, FR, o, u, s + side * (w / 2 + 0.05), s + side * (w / 2 + 0.6), z0, z0 + h, off + 0.08)
    n = (u[1], -u[0])
    c = (o[0] + u[0] * s + n[0] * (off + 0.6), o[1] + u[1] * s + n[1] * (off + 0.6))
    obox(g, 'k_dark', c, u, w / 2 + 0.6, 0.6, -0.3, 0.3)


def lantern(g, o, u, s, z, off=0.2, arm=1.1):
    """Lantern seated on a wall bracket with two arms (level arm + strut), never hanging."""
    n = (u[1], -u[0])
    P = lambda d: (o[0] + u[0] * s + n[0] * (off + d), o[1] + u[1] * s + n[1] * (off + d))
    obox(g, 'metal', P(0.05), u, 0.25, 0.05, z - 1.2, z + 0.2)                           # wall plate
    obox(g, 'metal', P(arm / 2), n, arm / 2, 0.07, z - 0.12, z)                          # level arm
    a, b = Vector((*P(0.05), z - 1.05)), Vector((*P(arm - 0.15), z - 0.1))               # strut
    m = (a + b) / 2
    d = (b - a)
    ln = d.length
    t = d.normalized()
    ss = Vector((u[0], u[1], 0))
    nn = t.cross(ss).normalized()
    hw, ht = 0.06, 0.06
    corners = []
    for su, sn in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        corners.append(m + ss * hw * su + nn * ht * sn)
    bt = [c - t * ln / 2 for c in corners]
    tp = [c + t * ln / 2 for c in corners]
    for i in range(4):
        j = (i + 1) % 4
        q = [tuple(bt[i]), tuple(bt[j]), tuple(tp[j]), tuple(tp[i])]
        g.poly('metal', q)
        g.poly('metal', q[::-1])
    c = P(arm)
    obox(g, 'metal', c, u, 0.36, 0.36, z, z + 0.12)
    obox(g, 'ogien', c, u, 0.28, 0.28, z + 0.12, z + 0.85)
    for sa, sb in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        obox(g, 'metal', (c[0] + u[0] * 0.3 * sa + n[0] * 0.3 * sb, c[1] + u[1] * 0.3 * sa + n[1] * 0.3 * sb), u,
             0.04, 0.04, z + 0.12, z + 0.85, skip=('b', 't'))
    obox(g, 'metal', c, u, 0.4, 0.4, z + 0.85, z + 1.2, top_scale=0.15)
    neon_at((c[0] + n[0] * 0.8, c[1] + n[1] * 0.8, z + 0.5), 140.0)


def pennant(g, c, z, h=4.5, L=5.0, key='proporzec'):
    """Iron pole with a gold knob and a swallow-tailed pennant flying along +X, slightly waved."""
    prism(g, 'metal', circle(c[0], c[1], 0.13, 6), z - 0.6, z + h, caps=(False, True))
    octa(g, 'zloto', c, z + 0.6, 0.42, 0.55)
    cone(g, 'zloto', c, 0.2, z + h, z + h + 0.55, n=5)
    zt, zb = z + h - 0.15, z + h - 1.55
    xs = [0.0, L * 0.35, L * 0.7, L]
    ys = [0.0, 0.25, -0.1, 0.2]
    tops = [zt, zt - 0.2, zt - 0.4, zt - 0.5]
    bots = [zb, zb + 0.2, zb + 0.4, zb + 0.5]
    for i in range(3):
        a0, a1 = (c[0] + xs[i], c[1] + ys[i]), (c[0] + xs[i + 1], c[1] + ys[i + 1])
        if i < 2:
            q = [(*a0, bots[i]), (*a1, bots[i + 1]), (*a1, tops[i + 1]), (*a0, tops[i])]
            g.poly(key, q)
            g.poly(key, q[::-1])
        else:   # swallowtail: two tongues
            zm0 = (tops[i] + bots[i]) / 2
            zm1 = (tops[i + 1] + bots[i + 1]) / 2
            mid = ((a0[0] + a1[0]) / 2 + 0.3, (a0[1] + a1[1]) / 2)
            for q in ([(*a0, zm0), (*mid, zm0 + 0.05), (*a1, tops[i + 1]), (*a0, tops[i])],
                      [(*a0, bots[i]), (*a1, bots[i + 1]), (*mid, zm1 - 0.05), (*a0, zm0)]):
                g.poly(key, q)
                g.poly(key, q[::-1])


def stains(g, rng, faces, z_drip, n_moss=8, n_drip=6, off=0.24):
    for _ in range(n_moss):
        o, u = rng.choice(faces)()
        moss_patch(g, rng, o, u, 0, PLINTH[0] + 0.3 + rng.uniform(0, 1.0), rng.uniform(0.8, 1.5), rng.uniform(0.5, 1.4), off)
    for _ in range(n_drip):
        o, u = rng.choice(faces)()
        drip(g, rng, o, u, rng.uniform(-0.6, 0.6), z_drip, rng.uniform(3, 9.5), off, w=rng.uniform(0.35, 0.7))
    for _ in range(n_moss):     # damp grime over the plinth ledge (old, dirty stone)
        o, u = rng.choice(faces)()
        w = rng.uniform(1.0, 1.8)
        zg = PLINTH[0] + 0.2
        pts = [(-w, zg), (w, zg), (w * 0.8, zg + rng.uniform(0.6, 1.6)), (w * 0.2, zg + rng.uniform(1.2, 2.4)),
               (-w * 0.5, zg + rng.uniform(0.6, 1.8))]
        face_poly(g, 'zacieki', o, u, pts, off + 0.01)


def on_poly(R, N, k, a0=0.0):
    """Face k of a regular N-gon with circumradius R and vertex 0 at angle a0 (origin = edge middle, u = CCW)."""
    ang = a0 + 2 * math.pi * (k + 0.5) / N
    ap = R * math.cos(math.pi / N)
    return (ap * math.cos(ang), ap * math.sin(ang)), (-math.sin(ang), math.cos(ang))


def cone_r(eave_r, z_eave, apex, kick, z):
    """Radius of a kit roof (kick band then straight to apex) at height z."""
    z1 = z_eave + (apex - z_eave) * 0.13
    r1 = eave_r * kick
    if z <= z1:
        return eave_r + (r1 - eave_r) * (z - z_eave) / (z1 - z_eave)
    return r1 * (apex - z) / (apex - z1)


def dormer(g, ang, rr, z0, w=2.2, h=2.2, key='dach', lkey='listwy', glow=True):
    """Small gabled dormer on a cone at angle ang: front plane at radius rr from z0, buried into the roof."""
    d = (math.cos(ang), math.sin(ang))
    u = (-d[1], d[0])          # along the front (front faces outward d = right of u? right of u is (u1,-u0) = d)
    o = (d[0] * rr, d[1] * rr)
    back = 3.0
    P = lambda s, dd, z: (o[0] + u[0] * s - d[0] * dd, o[1] + u[1] * s - d[1] * dd, z)
    zr = z0 + h
    face_poly(g, 'k_mid', o, u, [(-w / 2, z0), (w / 2, z0), (w / 2, zr), (0, zr + w * 0.55), (-w / 2, zr)], 0.0)
    for sd in (-1, 1):
        q = [P(sd * w / 2, 0, z0), P(sd * w / 2, back, z0 + 1.6), P(sd * w / 2, back, zr), P(sd * w / 2, 0, zr)]
        g.poly('k_mid', q if sd > 0 else q[::-1])
        lo0, lo1 = P(sd * (w / 2 + 0.35), -0.35, zr - 0.2), P(sd * (w / 2 + 0.35), back, zr - 0.2)
        hi0, hi1 = P(0, -0.35, zr + w * 0.55 + 0.15), P(0, back, zr + w * 0.55 + 0.15)
        roof_plane(g, lo0, lo1, hi0, hi1, bands=2, key=key, lkey=lkey)
    ww = 0.9
    rect_on(g, 'ogien' if glow else 'otwor', o, u, -ww / 2, ww / 2, z0 + 0.4, z0 + 1.7, 0.03)
    rect_on(g, 'drewno', o, u, -ww / 2 - 0.15, -ww / 2, z0 + 0.3, z0 + 1.8, 0.06)
    rect_on(g, 'drewno', o, u, ww / 2, ww / 2 + 0.15, z0 + 0.3, z0 + 1.8, 0.06)
    rect_on(g, 'drewno', o, u, -ww / 2 - 0.2, ww / 2 + 0.2, z0 + 0.2, z0 + 0.35, 0.08)
    if glow:
        neon_at((o[0] + d[0] * 1.2, o[1] + d[1] * 1.2, z0 + 1.0), 60.0)


def barrel(g, c, z, h=1.8, r=0.75, n=8):
    prism(g, 'deski2', circle(c[0], c[1], r * 0.86, n), z, z + 0.3, caps=(False, False),
          prof_top=circle(c[0], c[1], r, n))
    prism(g, 'deski2', circle(c[0], c[1], r, n), z + 0.3, z + h - 0.3, caps=(False, False))
    prism(g, 'deski2', circle(c[0], c[1], r, n), z + h - 0.3, z + h, caps=(False, True),
          prof_top=circle(c[0], c[1], r * 0.86, n))
    for zz in (z + 0.35, z + h - 0.5):
        prism(g, 'metal', circle(c[0], c[1], r + 0.04, n), zz, zz + 0.15, caps=(False, False))


def crate(g, c, u, z, s=1.4):
    obox(g, 'deski2', c, u, s / 2, s / 2, z, z + s * 0.85, skip=('b',))
    obox(g, 'drewno', c, u, s / 2 + 0.03, s / 2 + 0.03, z + s * 0.85 - 0.18, z + s * 0.85 - 0.02, skip=('b', 't'))


def ladder(g, p0, p1, w=1.2):
    p0, p1 = Vector(p0), Vector(p1)
    t = (p1 - p0)
    side = Vector((1, 0, 0))
    for sx in (-1, 1):
        a = p0 + side * sx * w / 2
        b = p1 + side * sx * w / 2
        beam(g, 'drewno', a, b, 0.16)
    k = int(t.length / 0.9)
    for i in range(1, k):
        c = p0 + t * (i / k)
        beam(g, 'drewno2', c - side * w / 2, c + side * w / 2, 0.1)


def beam(g, key, p0, p1, w, d=None):
    p0, p1 = Vector(p0), Vector(p1)
    v = p1 - p0
    if v.length < 1e-4:
        return
    t = v.normalized()
    up = Vector((0, 0, 1)) if abs(t.z) < 0.95 else Vector((0, 1, 0))
    s = t.cross(up).normalized()
    nn = s.cross(t).normalized()
    d = d or w
    cs = [s * w / 2 * a + nn * d / 2 * b for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    A = [p0 + c for c in cs]
    B = [p1 + c for c in cs]
    for i in range(4):
        j = (i + 1) % 4
        g.poly(key, [tuple(A[i]), tuple(A[j]), tuple(B[j]), tuple(B[i])])
    g.poly(key, [tuple(A[i]) for i in (3, 2, 1, 0)])
    g.poly(key, [tuple(B[i]) for i in range(4)])


def fix_winding(g):
    """Every face's normal should point away from the tower axis or up/down as built; beams are closed, fine."""
    return g


# ================================================================ v1
def v1_a():
    g = Geo('bsz')
    rng = random.Random(1301)
    R, N = 7.5, 16
    a0 = math.pi / N                       # edges face 0, 22.5, ... deg: an edge faces the town (-Y) squarely
    prof = circle(0, 0, R, N, a0 - math.pi / N + math.pi / N)
    prof = circle(0, 0, R, N, 0.0)
    F = lambda k: on_poly(R, N, k)         # face k at angle (k + 0.5) * 22.5 deg
    # face looking -Y: angle 270 -> k + 0.5 = 12 -> k = 11.5: use a polygon rotated by half a step instead
    prof = circle(0, 0, R, N, -math.pi / N)
    F = lambda k: on_poly(R, N, k, -math.pi / N)   # face k at angle k * 22.5 deg; k = 12 -> -Y (town), 4 -> +Y
    zb = 19.4

    def skip_edge(i, s0, s1, za, zb_):
        return False
    stone_body(g, rng, prof, zb, z_string=11.0)
    parapet(g, rng, prof, zb, out=1.0, z_merl=22.0, z_top=24.8)
    # drum and the tall kicked slate cone (r 7.6 eave just inside the merlons)
    drum = circle(0, 0, 6.2, N, -math.pi / N)
    strip(g, 'k_dark', drum + [drum[0]], 21.0, 25.8)
    apex, z_e, eave_r, kick = 41.0, 25.8, 7.9, 0.84
    eave = circle(0, 0, eave_r, N, -math.pi / N)
    roof(g, eave, z_e, apex, bands=7, kick=kick, soffit=drum)
    pennant(g, (0, 0), apex - 0.3, h=4.2, L=5.2)
    # dormer to the town, lit
    zd = 29.2
    dormer(g, -math.pi / 2, cone_r(eave_r, z_e, apex, kick, zd) + 0.35, zd)
    # town side: door, lit window over it, lantern
    o, u = F(12)
    door(g, o, u, 0.0, 0.0)
    window(g, o, u, 0.0, 13.2)
    lantern(g, o, u, 2.6, 4.2)
    # slits round the rest (dark)
    if V3[0]:   # one small warm window to the field (+Y) under the merlons, instead of the upper slit there
        o, u = F(4)
        rect_window(g, o, u, 0.0, 15.6)
    for k, z in ((4, 6.0),) + (() if V3[0] else ((4, 14.6),)) + ((2, 8.5), (6, 8.5), (3, 15.5), (5, 15.5), (0, 10.0), (8, 10.0),
                 (14, 15.5), (10, 15.5), (1, 5.0), (7, 5.0)):
        o, u = F(k)
        slit(g, o, u, 0.0, z)
    stains(g, rng, [lambda: F(rng.choice([k for k in range(N) if k not in (11, 12, 13)]))], zb - 0.1, n_moss=10, n_drip=14)
    return g


def v1_b():
    g = Geo('bsz')
    rng = random.Random(1302)
    a = 6.6
    prof = [(-a, -a), (a, -a), (a, a), (-a, a)]
    F = lambda i, t=0.5: face_of(prof, i, t)       # 0: town (-Y), 1: +X, 2: outside (+Y), 3: -X
    zb = 18.6
    stone_body(g, rng, prof, zb, z_string=10.0)
    # cornice under the gallery
    cor = offset(prof, 0.4)
    strip(g, 'k_light', cor, zb - 0.5, zb, True)
    band(g, 'k_light', prof, cor, zb, True, True)
    band(g, 'k_dark', prof, cor, zb - 0.5, False, True)
    # stone core of the gallery storey (in the shade behind the gallery)
    strip(g, 'k_wnetrze', prof, zb, 25.0, True)
    # gallery deck
    G = 1.8
    dk = offset(prof, G)
    zf = 19.0
    prism(g, 'deski2', dk, zf - 0.3, zf, caps=(True, False))
    band(g, 'deski', prof, dk, zf, True, True)
    # joists and knee braces under the deck (each a triangle against the wall: joist + strut)
    for i in range(4):
        o, u = F(i, 0.0)
        n = (u[1], -u[0])
        for s in (1.2, 4.4, 8.8, 12.0):
            p = (o[0] + u[0] * s, o[1] + u[1] * s)
            obox(g, 'drewno', (p[0] + n[0] * G / 2, p[1] + n[1] * G / 2), u, 0.2, G / 2 + 0.15, zf - 0.75, zf - 0.3)
            beam(g, 'drewno', (p[0] + n[0] * 0.15, p[1] + n[1] * 0.15, zf - 3.1),
                 (p[0] + n[0] * (G - 0.25), p[1] + n[1] * (G - 0.25), zf - 0.7), 0.3)
    # posts: corners + two per side (never one in the middle of a side)
    zr = 24.8
    for i in range(4):
        o, u = F(i, 0.0)
        W = 2 * a + 2 * G
        oo = dk[i]
        for t in (0.0, 1 / 3, 2 / 3):
            p = (oo[0] + u[0] * W * t, oo[1] + u[1] * W * t)
            n = (u[1], -u[0])
            c = (p[0] - n[0] * 0.2 + u[0] * (0.2 if t == 0 else 0), p[1] - n[1] * 0.2 + u[1] * (0.2 if t == 0 else 0))
            obox(g, 'drewno', c, u, 0.22, 0.22, zf, zr)
    # breastwork: vertical boards between the posts, a top rail set back behind the posts
    zbw = 21.0
    for i in range(4):
        aa, bb = dk[i], dk[(i + 1) % 4]
        u = norm2((bb[0] - aa[0], bb[1] - aa[1]))
        W = math.dist(aa, bb)
        nb = int(W / 0.75)
        for q in range(nb):
            rect_on(g, 'deski' if (q * 7 + i) % 3 else 'deski2', aa, u, W * q / nb, W * (q + 1) / nb,
                    zf - 0.25 + 0.08 * ((q * 5) % 3), zbw + 0.06 * ((q * 3) % 4), -0.05)
            rect_on(g, 'deski', aa, u, W * (q + 1) / nb, W * q / nb, zf, zbw, -0.2) if False else None
        face_poly(g, 'deski', aa, (-u[0], -u[1]), [(-W, zf), (0, zf), (0, zbw), (-W, zbw)], 0.15)   # inner side
        n = (u[1], -u[0])
        mid = (aa[0] + u[0] * W / 2 - n[0] * 0.3, aa[1] + u[1] * W / 2 - n[1] * 0.3)
        obox(g, 'drewno2', mid, u, W / 2, 0.3, zbw, zbw + 0.22)
        # head beam under the eaves
        obox(g, 'drewno', (aa[0] + u[0] * W / 2 - n[0] * 0.2, aa[1] + u[1] * W / 2 - n[1] * 0.2), u, W / 2, 0.24,
             zr - 0.5, zr)
    # roof: red-tiled hip, wide eaves
    eave = offset(prof, G + 1.3)
    apex = zr + 8.8
    roof(g, eave, zr, apex, bands=5, kick=0.86, soffit=dk, key='dachowka', lkey='dachowka_l', hips=True)
    # chimney on the town slope
    cx, cy = 2.4, -2.6
    zc0 = zr + 4.2
    obox(g, 'k_mid', (cx, cy), (1, 0), 0.6, 0.6, zc0, apex - 0.5)
    obox(g, 'k_light', (cx, cy), (1, 0), 0.75, 0.75, apex - 0.5, apex - 0.2)
    obox(g, 'sadza', (cx, cy), (1, 0), 0.45, 0.45, apex - 0.2, apex - 0.1, skip=('b',))
    octa(g, 'zloto', (0, 0), apex + 0.2, 0.4, 0.6)
    # gallery: lit window in the core on the town side, dark doorway on +X
    o, u = F(0)
    if V3[0]:
        rect_window(g, o, u, 0.0, 21.4, w=1.0, h=1.6, off=0.14, outward_light=False)
    else:
        window(g, o, u, 0.0, 21.2, w=1.2, h=1.8, off=0.14, shutters=False)
    o, u = F(1)
    rect_on(g, 'otwor', o, u, -1.0, 1.0, zf, zf + 3.6, 0.02)
    # stone storey: door, lit window, lantern, slits
    o, u = F(0)
    door(g, o, u, 0.0, 0.0)
    if V3[0]:   # two square-headed lit windows to the town (no spade/keyhole head)
        rect_window(g, o, u, 2.6, 12.0, outward_light=False)
        rect_window(g, o, u, -2.6, 12.0, outward_light=False)
    else:
        window(g, o, u, 2.6, 12.0)
    lantern(g, o, u, -2.6, 4.2)
    for i, s, z in ((2, -3.0, 6.0), (2, 3.0, 6.0), (2, 0.0, 13.4), (1, -2.5, 7.5), (1, 2.5, 14.0), (3, 2.5, 7.5),
                    (3, -2.5, 14.0)) + (() if V3[0] else ((0, -3.0, 14.5),)):
        o, u = F(i)
        slit(g, o, u, s, z)
    stains(g, rng, [lambda: F(rng.choice((1, 2, 3)), rng.uniform(0.15, 0.85))], zb - 0.6, n_moss=10, n_drip=12)
    return g


# ================================================================ v2
def v2_a():
    g = Geo('bsz')
    rng = random.Random(1311)
    N, R = 8, 8.0
    prof = circle(0, 0, R, N, -math.pi / N)      # face k at angle k * 45: k = 6 -> -Y (town)
    F = lambda k: on_poly(R, N, k, -math.pi / N)
    zb = 15.0
    stone_body(g, rng, prof, zb, z_string=8.5)
    # stone corbels carrying the jettied storey
    for c, u in samples(prof, 2.0):
        nn = (u[1], -u[0])
        for st, (z0, z1, d) in enumerate(((zb - 1.2, zb - 0.2, 0.45), (zb - 0.2, zb + 0.9, 1.0))):
            obox(g, 'k_light' if st else 'k_mid', (c[0] + nn[0] * d / 2, c[1] + nn[1] * d / 2), u, 0.38, d / 2, z0, z1,
                 skip=('b',) if st else ())
    strip(g, 'k_light', offset(prof, 0.2), zb - 0.2, zb + 0.9, True) if False else None
    up = offset(prof, 1.0)                     # the jettied timber storey
    z0, z1 = zb + 0.9, 24.6
    band(g, 'drewno', prof, up, z0, False, True)
    for k in range(N):
        a, b = up[k], up[(k + 1) % N]
        u = norm2((b[0] - a[0], b[1] - a[1]))
        W = math.dist(a, b)
        o = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        H = z1 - z0
        town = k in (5, 6, 7)
        plaster = 'tynk' if rng.random() < 0.7 else 'tynk_brudny'
        rect_on(g, plaster, o, u, -W / 2, W / 2, z0, z1, 0.0)
        bo = 0.12
        rect_on(g, 'drewno', o, u, -W / 2 - 0.05, W / 2 + 0.05, z0, z0 + 0.45, bo)        # sill
        rect_on(g, 'drewno', o, u, -W / 2 - 0.05, W / 2 + 0.05, z1 - 0.45, z1, bo)        # head
        rect_on(g, 'drewno', o, u, -W / 2, -W / 2 + 0.4, z0, z1, bo + 0.02)              # corner posts
        rect_on(g, 'drewno', o, u, W / 2 - 0.4, W / 2, z0, z1, bo + 0.02)
        sw = 1.15                                                                      # studs flank the middle
        for sd in (-1, 1):
            rect_on(g, 'drewno', o, u, sd * sw - 0.18, sd * sw + 0.18, z0, z1, bo)
            # A-brace: from the corner post's foot up to the stud's head (left /, right \) -> never an X
            xa, xb = sd * (W / 2 - 0.4), sd * (sw + 0.18)
            face_poly(g, 'drewno', o, u, [(xa, z0 + 0.45), (xa, z0 + 1.15), (xb, z1 - 0.45), (xb, z1 - 1.15)], bo)
        if town and k != 7:
            window(g, o, u, 0.0, z0 + 2.4, w=1.4, h=2.4, off=bo + 0.02, shutters=False)
            rect_on(g, 'drewno', o, u, -sw, sw, z0 + 1.6, z0 + 2.0, bo + 0.01)            # sill between studs
        elif k == 2:
            rect_on(g, 'otwor', o, u, -0.8, 0.8, z0 + 3.0, z0 + 5.0, bo - 0.04)
            rect_on(g, 'deski2', o, u, -0.85, 0.85, z0 + 2.9, z0 + 5.1, bo + 0.04) if False else None
        else:
            # shuttered loop: closed board shutter between the studs
            rect_on(g, 'deski2', o, u, -0.75, 0.75, z0 + 2.6, z0 + 5.4, bo + 0.02)
    # helm roof
    eave = offset(prof, 2.4)
    apex = z1 + 17.0
    roof(g, eave, z1, apex, bands=7, kick=0.82, soffit=up)
    # iron vane: pole, knob, a flat iron flag (not a cross)
    prism(g, 'metal', circle(0, 0, 0.13, 6), apex - 0.5, apex + 4.0, caps=(False, True))
    octa(g, 'zloto', (0, 0), apex + 0.5, 0.45, 0.6)
    cone(g, 'zloto', (0, 0), 0.18, apex + 4.0, apex + 4.5, n=5)
    for q in ([(0, 0, apex + 2.4), (2.6, 0, apex + 2.6), (2.2, 0, apex + 3.3), (2.6, 0, apex + 3.9), (0, 0, apex + 3.8)],):
        g.poly('metal', q)
        g.poly('metal', q[::-1])
    zd = z1 + 4.5
    dormer(g, -math.pi / 2, cone_r(math.hypot(*eave[0]) * math.cos(math.pi / N), z1, apex, 0.82, zd) + 0.6, zd, w=2.0)
    # stone part: door + lantern on the town side, slits
    o, u = F(6)
    door(g, o, u, 0.0, 0.0)
    lantern(g, o, u, 2.5, 4.2)
    o, u = F(5)
    window(g, o, u, 0.0, 9.6, w=1.1, h=1.7, glow=False, shutters=True)
    for k, z in ((2, 5.5), (2, 11.5), (1, 9.5), (3, 9.5), (0, 5.5), (4, 5.5), (7, 11.5), (0, 12.0), (4, 12.0)):
        o, u = F(k)
        slit(g, o, u, 0.0, z)
    stains(g, rng, [lambda: F(rng.choice((0, 1, 2, 3, 4, 7)))], zb - 1.3, n_moss=9, n_drip=7)
    return g


def v2_b():
    g = Geo('bsz')
    rng = random.Random(1312)
    R, T, BK = 7.5, 1.6, -5.0                  # outer radius, shell thickness, the open back edge (y)
    n_arc = 10
    arc = [(R * math.cos(math.pi * i / n_arc), R * math.sin(math.pi * i / n_arc)) for i in range(n_arc + 1)]
    outer = [(R, BK)] + arc + [(-R, BK)]       # CCW seen from above (outward = right of travel)
    ri = R - T
    inner = [(ri, BK)] + [(ri * math.cos(math.pi * i / n_arc), ri * math.sin(math.pi * i / n_arc))
                          for i in range(n_arc + 1)] + [(-ri, BK)]
    zb = 19.4
    stone_body(g, rng, outer, zb, z_string=11.0, closed=False)
    # inner face, shell ends (quoins), rubble core top
    strip(g, 'k_wnetrze', inner, 0.0, 21.0, flip=True)
    for e, (po, pi_) in enumerate(((outer[0], inner[0]), (outer[-1], inner[-1]))):
        u = norm2((pi_[0] - po[0], pi_[1] - po[1])) if e == 0 else norm2((po[0] - pi_[0], po[1] - pi_[1]))
        o = po if e == 0 else pi_
        rect_on(g, 'k_dark', o, u, 0.0, T, -0.6, zb, 0.0) if False else None
        q = [(*po, -0.6), (*pi_, -0.6), (*pi_, 21.0), (*po, 21.0)]
        g.poly('k_mid', q if e == 0 else q[::-1])
        # quoin stones on the end faces
        zz = 0.0
        sgn = 1 if e == 0 else -1
        while zz < zb - 0.5:
            h = rng.uniform(1.5, 2.1)
            k = rng.choice(('k_light', 'k_mid', 'k_dark'))
            yo = BK - 0.1
            x0, x1 = (ri, R + 0.12) if e == 0 else (-R - 0.12, -ri)
            g.poly(k, [(x0, yo, zz + 0.06), (x1, yo, zz + 0.06), (x1, yo, min(zz + h, zb) - 0.06), (x0, yo, min(zz + h, zb) - 0.06)])
            zz += h
    # inner blocks here and there (the inside is seen from the town)
    for _ in range(26):
        i = rng.randrange(1, len(inner) - 2)
        a, b = inner[i], inner[i + 1]
        u = norm2((a[0] - b[0], a[1] - b[1]))
        W = math.dist(a, b)
        zz = rng.uniform(1.0, 19.0)
        s0 = rng.uniform(0, W * 0.4)
        rect_on(g, rng.choice(('k_mid', 'k_dark')), b, u, s0, s0 + rng.uniform(1.2, 2.2), zz, zz + rng.uniform(1.0, 1.8), 0.06)
    parapet(g, rng, outer, zb, out=1.0, closed=False, z_merl=22.0, z_top=24.8)
    # timber floors with beam ends at the open edge, a top platform
    fl = [(ri - 0.05, BK)] + [((ri - 0.05) * math.cos(math.pi * i / n_arc), (ri - 0.05) * math.sin(math.pi * i / n_arc))
                              for i in range(n_arc + 1)] + [(-ri + 0.05, BK)]
    fl_c = fl[:-1] if False else fl
    for zf in (8.0, 16.0, 21.0):
        prism(g, 'deski2', fl_c[:-1] + [fl_c[-1]], zf - 0.35, zf, caps=(True, True))
        box(g, 'drewno', -ri, ri, BK - 0.35, BK + 0.05, zf - 0.75, zf - 0.3)                     # edge joist
        for x in (-4.2, -1.4, 1.4, 4.2):
            box(g, 'drewno', x - 0.2, x + 0.2, BK - 0.45, BK + 3.0, zf - 0.75, zf - 0.35, skip=('+y',))
    # breastwork boards at the open edge of the upper floors (solid boards, no rails crossing)
    for zf in (16.0, 21.0):
        nb = 14
        for q in range(nb):
            x0 = -ri + 2 * ri * q / nb
            x1 = -ri + 2 * ri * (q + 1) / nb
            if zf == 16.0 and -1.8 < (x0 + x1) / 2 < 0.2:
                continue                                                                        # ladder hole
            h = 1.3 + 0.06 * ((q * 5) % 3)
            g.poly('deski' if q % 3 else 'deski2', [(x0, BK - 0.2, zf), (x1, BK - 0.2, zf), (x1, BK - 0.2, zf + h), (x0, BK - 0.2, zf + h)])
            g.poly('deski', [(x1, BK - 0.05, zf), (x0, BK - 0.05, zf), (x0, BK - 0.05, zf + h), (x1, BK - 0.05, zf + h)])
    # ladders
    ladder(g, (2.8, BK + 0.6, 0.0), (2.8, BK + 3.2, 8.0 + 1.0))
    ladder(g, (-0.8, BK + 0.6, 8.0), (-0.8, BK + 3.2, 16.0 + 1.0))
    # stores on the ground and lanterns inside (warm glow seen from the town)
    for (x, y) in ((-4.0, 2.2), (-2.4, 3.6), (-4.6, 0.4)):
        barrel(g, (x, y), 0.0)
    barrel(g, (-3.4, 2.4), 1.8, h=1.6, r=0.7)
    crate(g, (3.6, 2.6), (0.94, 0.34), 0.0, 1.6)
    crate(g, (4.4, 0.6), (1, 0), 0.0, 1.3)
    o, u = (0.0, ri), (1.0, 0.0)             # inner back of the shell (faces -Y: normal = right of u)
    lantern(g, o, u, 1.8, 3.6, off=0.0, arm=0.9)
    lantern(g, o, u, -1.8, 18.0, off=0.0, arm=0.9)
    # shields and a spear rack on the 16 floor? keep it plain: a bench
    box(g, 'drewno2', 1.0, 4.0, 2.0, 2.8, 16.0, 16.6)
    # half-cone roof over the D, its back slope over the open gorge
    arc_r = lambda r, i: (r * math.cos(math.pi * i / n_arc), r * math.sin(math.pi * i / n_arc))
    ring = [(R + 0.1, BK - 1.2), (R + 0.1, 0.0)] + [arc_r(R + 0.1, i) for i in range(1, n_arc)] + \
        [(-R - 0.1, 0.0), (-R - 0.1, BK - 1.2)]
    soff = [(ri, 0.0)] + [arc_r(ri, i) for i in range(1, n_arc)] + [(-ri, 0.0)]
    apex = 34.5
    roof(g, ring, 25.6, apex, bands=5, kick=0.85, key='dachowka', lkey='dachowka_l')
    # posts carrying the roof over the open edge
    for x in (-ri + 0.3, -2.0, 2.0, ri - 0.3):
        obox(g, 'drewno', (x, BK + 0.1), (1, 0), 0.22, 0.22, 21.0, 25.7)
    box(g, 'drewno', -R, R, BK - 0.1, BK + 0.4, 25.2, 25.7)
    # inner drum under the roof (dark, carries the rafters)
    strip(g, 'k_dark', soff, 21.0, 25.6)
    cone(g, 'zloto', centroid(ring), 0.2, apex - 0.2, apex + 1.0, n=5)
    # slits on the round front
    for i, z in ((5, 6.0), (5, 14.5), (2, 9.5), (8, 9.5), (3, 15.5), (7, 15.5), (1, 5.0), (9, 5.0)):
        a, b = arc[i], arc[i + 1]
        u = norm2((b[0] - a[0], b[1] - a[1]))
        o = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        slit(g, o, u, 0.0, z)
    # flank slits (toward the wall runs)
    for e, (a, b) in enumerate(((outer[0], outer[1]), (outer[-2], outer[-1]))):
        u = norm2((b[0] - a[0], b[1] - a[1]))
        o = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        slit(g, o, u, 0.0, 9.0)

    def rf():
        i = rng.randrange(0, len(outer) - 1)
        a, b = outer[i], outer[i + 1]
        return ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2), norm2((b[0] - a[0], b[1] - a[1]))
    stains(g, rng, [rf], zb - 0.1, n_moss=9, n_drip=7)
    return g


def _v3(fn, avoid=(), wood=False):
    """v3 = the v1 shape with the critic's fixes switched on (V3 flag), optionally one-tone-lighter wood."""
    def run():
        v3_mats()
        V3[0], PLINTH[0] = True, 2.0
        AVOID[:] = list(avoid)
        DRNG.seed(1333 if fn is v1_a else 1334)
        try:
            g = fn()
        finally:
            V3[0], PLINTH[0] = False, 2.8
            AVOID.clear()
        if wood:
            for k in ('drewno', 'drewno2', 'deski', 'deski2'):
                if k in g.d:
                    v, f = g.d.pop(k)
                    v2, f2 = g.d.setdefault(k + '_j', ([], []))
                    base = len(v2)
                    v2.extend(v)
                    f2.extend([[i + base for i in ff] for ff in f])
        return g
    return run


v3_a = _v3(v1_a, avoid=[(0.0, 7.4)])
v3_b = _v3(v1_b, wood=True)

VARIANTS = {1: {'a': v1_a, 'b': v1_b}, 2: {'a': v2_a, 'b': v2_b}, 3: {'a': v3_a, 'b': v3_b}}
BUDGET = 3500


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    kit._matcache.clear()


def export(ver):
    lines = []
    for vn, fn in VARIANTS[ver].items():
        reset()
        LIGHTS.clear()
        CUR[0] = vn
        coll = bpy.data.collections.new('bsz')
        bpy.context.scene.collection.children.link(coll)
        g = fn()
        objs = g.build(coll)
        for o in objs:      # merge doubles, drop degenerate faces
            bm = bmesh.new()
            bm.from_mesh(o.data)
            bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0005)
            bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=0.0005)
            bm.to_mesh(o.data)
            bm.free()
        for o in bpy.context.scene.objects:
            o.select_set(o in objs)
        bpy.context.view_layer.objects.active = objs[0]
        path = os.path.join(HERE, f'v{ver}_{vn}.glb')
        bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True, export_yup=True,
                                  export_apply=True, export_materials='EXPORT')
        tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in objs)
        lo = [min(v.co[i] for o in objs for v in o.data.vertices) for i in range(3)]
        hi = [max(v.co[i] for o in objs for v in o.data.vertices) for i in range(3)]
        lines.append(f'v{ver}_{vn}: {tris} tris (limit {BUDGET}) meshes {len(objs)} size '
                     f'{hi[0]-lo[0]:.1f} x {hi[1]-lo[1]:.1f} x {hi[2]-lo[2]:.1f} (x {lo[0]:.1f}..{hi[0]:.1f}, '
                     f'y {lo[1]:.1f}..{hi[1]:.1f}, z {lo[2]:.1f}..{hi[2]:.1f}), {os.path.getsize(path)} B')
    print('\n'.join(lines))
    with open(os.path.join(HERE, f'budzet_v{ver}.txt'), 'w') as f:
        f.write('\n'.join(lines) + '\n')


if __name__ == '__main__':
    args = sys.argv[1:]
    if args[0] == 'export':
        export(int(args[1]))
    else:
        import scene
        scene.render(sys.modules[__name__], int(args[1]), args[2] if len(args) > 2 else '1,2,3',
                     int(args[3]) if len(args) > 3 else 24, int(args[4]) if len(args) > 4 else 100)
