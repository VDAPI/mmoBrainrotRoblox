"""miasto.brama-wodna (R19): the river's passage under the town wall, one model for the whole 32 studs.

    python3 build.py              -> v1.glb .. v3.glb, budzet.txt (triangles, boxes, end-section and hole checks)
    python3 scene.py v1 1,2,3 28  -> v1_1.png ..; python3 karta.py v1

v1  three arches on two piers with cutwaters, a jettied windlass house (red tile) over the middle arch.
v3  v1 with ragged damp from the corbels' feet, rafters under the walk's roof, darker mixed tiles, no moss on the town face.
v2  one wide arch between two low round turrets (slate cones), the windlass on the walk under a cross gable.

Axes: 1 unit = 1 stud, Z up, wall along X (x -16..16), outside of the town = +Y, wall axis y 0, walk z 16.
z 0 = the map's height 0 = the river's level (Data/Town city terrain.river: water 0, bed -6; the wall over the river
is measured from it, Structures wallPiece `top = max(hi, 0) + 16`). The footing goes down to -8.
Both ends carry the section of ../mur v2 (courses, tones, relief, parapet, roofed walk) for EDGE = 1.75 studs.
Meshes `wod_<material>__<Roblox>`.
"""
import bpy, bmesh, importlib.util, math, os, random, sys
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
MUR = os.path.join(HERE, '..', 'mur')
sys.path.insert(0, MUR)
_s = importlib.util.spec_from_file_location('murb', os.path.join(MUR, 'build.py'))
B = importlib.util.module_from_spec(_s)
_s.loader.exec_module(B)
import kit                                                                          # noqa: E402
from kit import box, prism, circle, face_poly, rect_on, roof_plane, shade, cone, norm2, rock   # noqa: E402

kit.MATS.update({
    'k_cokol': ('403E3B', 'Slate', 0.97),
    'mokry': ('2B2D29', 'Slate', 0.8),            # wet stone over the waterline
    'glon': ('2C3A22', 'Grass', 1.0),             # weed at the waterline
    'krata': ('211F1E', 'CorrodedMetal', 0.7),
    'tynk': ('A69E8C', 'Plaster', 0.97),
    'dachowka': ('6E392B', 'Slate', 0.88),
})
B.ALIAS.update({'rock': 'k_cokol', 'rock2': 'k_cokol', 'dachowka_l': 'dachowka',
                'otwor': 'krata', 'metal': 'krata', 'zloto2': 'krata'})
OUT, TOWN = 1, -1
HX, HY, H = 16.0, 3.0, 16.0
FOOT = -8.0
COURSES = B.COURSES
P, R = B.P, B.R
STEP = B.PERIOD / 4                       # the merlons' spacing
LIMIT, MESHES = 5000, 16
TOPJ = 9.75                               # course joint over the arches, behind the string course


class Arch:
    def __init__(s, xc, a, ring, n):
        s.xc, s.a, s.ring, s.n = xc, a, ring, n
        s.zc = 9.62 - ring - a            # every crown meets the string course

    def half(s, z, r):
        return r if z <= s.zc else math.sqrt(max(0.0, r * r - (z - s.zc) ** 2))

    def pts(s, r, n=None):
        n = n or s.n
        return [(s.xc - r * math.cos(math.pi * k / n), s.zc + r * math.sin(math.pi * k / n)) for k in range(n + 1)]


# ---------------------------------------------------------------- faces
def wall_face(g, rng, side, arches, bare=()):
    """Mortar core with the arches cut out, coursed blocks up to the arch rings, the rings, the end blocks of mur."""
    edges = [None] + arches + [None]
    for l, r in zip(edges, edges[1:]):
        lp = [(-HX, FOOT), (-HX, TOPJ)] if l is None else [(l.xc + l.a, FOOT)] + l.pts(l.a)[::-1][:l.n // 2 + 1] + [(l.xc, TOPJ)]
        rp = [(HX, FOOT), (HX, TOPJ)] if r is None else [(r.xc - r.a, FOOT)] + r.pts(r.a)[:r.n // 2 + 1] + [(r.xc, TOPJ)]
        P(g, 'fuga', side, lp + rp[::-1], 0.0)
    R(g, 'fuga', side, -HX, HX, TOPJ, H, 0.0)
    prev = []

    def poly(key, pts, off, x0, x1, za, zb):
        P(g, key, side, pts, off)
        B.BLOCKS.append((side, HY, x0, x1, za, zb, off, key))
    for ci, (za, zb) in enumerate(zip(COURSES, COURSES[1:])):
        wl, wr = B.END_W if ci % 2 else B.END_W[::-1]
        a, b = za + 0.055, zb - 0.055
        under = [q for q in arches if za < q.zc + q.a + q.ring - 0.3]
        ed = [None] + under + [None]
        used = []
        for l, r in zip(ed, ed[1:]):
            def side_x(q, z, s):
                if q is None:
                    return -s * HX
                return q.xc + s * (q.half(z, q.a + q.ring) if zb > q.zc + 0.4 else q.a + 0.02)
            zs = [a + (b - a) * k / 3 for k in range(4)] if (l or r) else [a, b]
            zs = [z for z in zs if side_x(r, z, -1) - side_x(l, z, 1) > 0.25]
            if len(zs) < 2:
                continue
            L = [(side_x(l, z, 1) + (0.03 if l else 0), z) for z in zs]
            Rr = [(side_x(r, z, -1) - (0.03 if r else 0), z) for z in zs]
            lo, hi = max(p[0] for p in L), min(p[0] for p in Rr)
            c0 = -HX + wl if l is None else lo
            c1 = HX - wr if r is None else hi
            inner = c1 - c0
            for _ in range(14):
                n = max(1, round(inner / rng.uniform(2.4, 3.2)))
                ws = [rng.uniform(1.0, 1.8) for _ in range(n)]
                xs = [c0]
                for w in ws:
                    xs.append(xs[-1] + w * inner / sum(ws))
                cuts = xs[1:-1] + ([c0] if l is None and inner > 0.7 else []) + ([c1] if r is None and inner > 0.7 else [])
                if all(abs(x - p) > 0.4 for x in xs[1:-1] for p in prev):
                    break
            cuts = sorted(cuts)
            used += cuts
            for k in range(len(cuts) + 1):
                first, last = k == 0, k == len(cuts)
                pl = L if first else [(cuts[k - 1] + 0.055, zs[0]), (cuts[k - 1] + 0.055, zs[-1])]
                pr = Rr if last else [(cuts[k] - 0.055, zs[0]), (cuts[k] - 0.055, zs[-1])]
                end = (first and l is None) or (last and r is None)
                key = B.END_KEY[ci] if end else shade(rng, za, 2.3, 16)
                off = B.END_OFF if end else 0.11 + rng.uniform(0, 0.07)
                x0, x1 = max(p[0] for p in pl), min(p[0] for p in pr)
                poly(key, [pl[0]] + pr + pl[:0:-1], off, x0, x1, zs[0], zs[-1])
        prev = used
    for q in arches:                      # the ring: voussoirs with real edges, a tall keystone
        r0, r1, n = q.a, q.a + q.ring, q.n + 1 - q.n % 2
        for k in range(n):
            keyst = k == n // 2
            m = 0.02 if q.a > 5 else 0.03
            t0, t1 = (k + (0 if keyst else m)) / n, (k + 1 - (0 if keyst else m)) / n
            at = lambda r, t: (q.xc - r * math.cos(math.pi * t), q.zc + r * math.sin(math.pi * t))
            off = 0.5 if keyst else 0.26 if q.zc < 2.3 and k in (0, 1, n - 2, n - 1) else 0.28 + 0.06 * (k % 2)
            r2 = r1 + 0.5 if keyst else r1
            key = 'k_light' if keyst else ('k_mid', 'k_dark', 'k_mid', 'k_light')[(k * 3 + int(q.xc)) % 4]
            quad = [at(r0, t0), at(r0, t1), at(r2, t1), at(r2, t0)]
            P(g, key, side, quad, off)
            for u, v in ((quad[3], quad[2]), (quad[0], quad[1])) + (((quad[0], quad[3]), (quad[1], quad[2])) if keyst else ()):
                strip(g, key if keyst else 'k_dark', side, u, v, 0.0, off, (q.xc, q.zc), v is quad[2] and u is quad[3])
        if q.zc > 4.5:                    # dressed quoins between the plinth and the spring line
            for s in (-1, 1):
                x0, x1 = sorted((q.xc + s * q.a, q.xc + s * (q.a + q.ring)))
                y0, y1 = (HY, HY + 0.28) if side > 0 else (-HY - 0.28, -HY)
                for k, (za, zb) in enumerate(((2.3, 3.38), (3.42, q.zc - 0.04))):
                    box(g, ('k_dark', 'k_mid')[k], x0, x1, y0, y1, za, zb,
                        skip=('-y' if side > 0 else '+y', '-x' if s > 0 else '+x', '-z'))


def strip(g, key, side, u, v, o0, o1, c, outward):
    """Edge of a voussoir between the depths o0 and o1, facing away from (outward) or to the arch's middle."""
    y0, y1 = side * (HY + o0), side * (HY + o1)
    q = [Vector((u[0], y0, u[1])), Vector((v[0], y0, v[1])), Vector((v[0], y1, v[1])), Vector((u[0], y1, u[1]))]
    mid = Vector(((u[0] + v[0]) / 2 - c[0], 0, (u[1] + v[1]) / 2 - c[1]))
    if abs(u[0] + v[0] - 2 * c[0]) > 0 and abs((u[0] - v[0]) * mid.z - (u[1] - v[1]) * mid.x) < 0.25 * mid.length * math.dist(u, v):
        mid = Vector((mid.x, 0, 0))       # a keystone's cheek
        outward = True
    n = (q[1] - q[0]).cross(q[3] - q[0])
    if (n.dot(mid) > 0) != outward:
        q.reverse()
    g.poly(key, [tuple(p) for p in q])


def tunnel(g, rng, q):
    """Jambs and soffit of a passage, full depth, with the grate's dark groove."""
    y0, y1 = -HY - 0.28, HY + 0.28
    ys = (y0, 0.2, y1)
    for s in (-1, 1):
        x = q.xc + s * q.a
        def wall(key, ya, yb, za, zb, e=0.0):
            p = [(x - s * e, ya, za), (x - s * e, yb, za), (x - s * e, yb, zb), (x - s * e, ya, zb)]
            g.poly(key, p[::-1] if s > 0 else p)
        top = max(2.3, FOOT)
        if q.zc > 2.3:
            wall('fuga', y0, y1, top, q.zc)
            wall('k_cokol', y0, y1, FOOT, top)
            for a, b in ((y0, -1.6), (-1.6, 0.9), (0.9, y1)):
                wall(rng.choice(('k_dark', 'k_mid')), a + (0.05 if a > y0 else 0), b - (0.05 if b < y1 else 0), top + 0.05, q.zc - 0.05, 0.05)
        else:
            wall('k_cokol', y0, y1, FOOT, q.zc)
        wall('otwor', GRATE_Y - 0.32, GRATE_Y + 0.32, FOOT, q.zc, 0.07)
        band(g, rng, lambda t, z, o, x=x, s=s: (x - s * (o + 0.06), t, z), y0, y1, flip=s > 0)
    n = q.n
    pts = q.pts(q.a)
    for k in range(n):
        a, b = pts[k], pts[k + 1]
        for ya, yb in zip(ys, ys[1:]):
            key = rng.choice(('k_dark', 'k_dark', 'k_mid')) if q.zc + q.a * math.sin(math.pi * (k + 0.5) / n) > 2.3 else 'k_cokol'
            g.poly(key, [(a[0], ya, a[1]), (a[0], yb, a[1]), (b[0], yb, b[1]), (b[0], ya, b[1])])
        c = lambda p: (q.xc + (p[0] - q.xc) * 0.985, q.zc + (p[1] - q.zc) * 0.985)
        a, b = c(a), c(b)
        g.poly('otwor', [(a[0], GRATE_Y - 0.32, a[1]), (a[0], GRATE_Y + 0.32, a[1]), (b[0], GRATE_Y + 0.32, b[1]), (b[0], GRATE_Y - 0.32, b[1])])


GRATE_Y = 1.7


def grate(g, q, n, bar=0.17):
    """Upright bars with spear points; they end in one head beam under the crown, so nothing crosses in the light."""
    zb0, zb1 = q.zc + q.a - 1.15, q.zc + q.a - 0.5
    w = q.half(zb0, q.a)
    box(g, 'krata', q.xc - w, q.xc + w, GRATE_Y - 0.3, GRATE_Y + 0.3, zb0, zb1)
    top = [p for p in q.pts(q.a, 24) if p[1] > zb1 - 0.05]
    for sd in (-1, 1):                    # the light over the beam is shut by a plate
        pl = [(x, GRATE_Y + sd * 0.12, z) for x, z in ([(q.xc - q.half(zb1, q.a), zb1)] + top + [(q.xc + q.half(zb1, q.a), zb1)])]
        g.poly('krata', pl if sd > 0 else pl[::-1])
    for i in range(n):
        x = q.xc - q.a + 2 * q.a * (i + 0.5) / n
        zt = min(zb0 + 0.1, q.zc + q.half_at(x) + 0.15)
        c = circle(x, GRATE_Y, bar * 1.25, 4, math.pi / 4)
        prism(g, 'krata', c, -4.6, zt, caps=(False, False))
        c2 = circle(x, GRATE_Y, bar * 2.1, 4, math.pi / 4)
        for k in range(4):                # spear point
            j = (k + 1) % 4
            g.poly('krata', [(x, GRATE_Y, -5.7), (*c2[j], -4.6), (*c2[k], -4.6)])
        g.poly('krata', [(*p, -4.6) for p in c2])


Arch.half_at = lambda s, x: math.sqrt(max(0.0, s.a ** 2 - (x - s.xc) ** 2))


def band(g, rng, at, t0, t1, flip=False, hw=(1.1, 1.8), hg=(0.25, 0.95)):
    """The river's mark along a wet wall: a dark damp band and weed below it, one uneven rim from end to end.
    `at(t, z, off)` maps the place along the wall, the height and the distance off the stone to 3D."""
    for key, (a, b), off in (('mokry', hw, 0.02), ('glon', hg, 0.05)):
        n = max(3, round((t1 - t0) / (0.95 if key == 'mokry' else 0.6)))
        h = [rng.uniform(a, b) for _ in range(n + 1)]
        ts = [t0] + [t0 + (t1 - t0) * (k + rng.uniform(-0.3, 0.3)) / n for k in range(1, n)] + [t1]
        rim = [at(t, z, off) for t, z in zip(ts, h)]
        pts = [at(t0, -1.6, off), at(t1, -1.6, off)] + rim[::-1]
        g.poly(key, pts[::-1] if flip else pts)


def abutment(g, rng, xi):
    """mur's battered plinth from the passage's jamb (|x| = xi) to the end, carried down to the bed, closed ends."""
    for s in (-1, 1):
        x0, x1 = s * xi, s * HX
        for side in (OUT, TOWN):
            d = 0.9 if side > 0 else 0.6
            Y = lambda z: side * (HY + (d if z <= -1.2 else 0.2 + (d - 0.2) * (2.0 - z) / 3.2))
            f = (s > 0) == (side < 0)
            for za, zb in ((FOOT, -1.2), (-1.2, 2.0)):
                q = [(x0, Y(za), za), (x1, Y(za), za), (x1, Y(zb), zb), (x0, Y(zb), zb)]
                g.poly('k_cokol', q if f else q[::-1])
            R(g, 'k_cokol', side, min(x0, x1), max(x0, x1), 1.9, 2.3, 0.3)
            q = [(x0, side * (HY + 0.3), 2.3), (x1, side * (HY + 0.3), 2.3), (x1, side * HY, 2.3), (x0, side * HY, 2.3)]
            g.poly('k_cokol', q if f else q[::-1])
            # cheek to the passage
            q = [(x0, side * HY, FOOT), (x0, Y(FOOT), FOOT), (x0, Y(-1.2), -1.2), (x0, Y(2.0), 2.0), (x0, side * (HY + 0.3), 2.3), (x0, side * HY, 2.3)]
            g.poly('k_cokol', q if f else q[::-1])
            band(g, rng, lambda t, z, o, side=side, Y=Y: (t, Y(z) + side * o, z), *((x0, x1) if s > 0 else (x1, x0)), flip=side > 0)
        x = x1
        q = [(x, -HY - 0.6, FOOT), (x, HY + 0.9, FOOT), (x, HY + 0.9, -1.2), (x, HY + 0.2, 2.0), (x, HY, 2.3), (x, HY, H), (x, -HY, H), (x, -HY, 2.3),
             (x, -HY - 0.2, 2.0), (x, -HY - 0.6, -1.2)]
        g.poly('k_dark', q if s > 0 else q[::-1])
        q = [(x, 3.05, H), (x, 4.25, H), (x, 4.25, 17.7), (x, 3.05, 17.7)]
        g.poly('k_mid', q if s > 0 else q[::-1])


def merlon(g, xc, key):
    y0, y1, w = 3.05, 4.25, 1.15
    box(g, key, xc - w, xc + w, y0, y1, 17.7, 20.1, skip=('-z', '+z'))
    R(g, 'k_light' if key != 'k_light' else 'k_mid', OUT, xc - 0.42, xc + 0.42, 18.05, 19.75, 0.04, y1)
    R(g, 'otwor', OUT, xc - 0.14, xc + 0.14, 18.2, 19.6, 0.08, y1)
    a, b, ym, zc = xc - w - 0.15, xc + w + 0.15, 3.65, 20.1
    g.poly('dach', [(a, y1 + 0.25, zc), (a, ym, zc + 0.75), (b, ym, zc + 0.75), (b, y1 + 0.25, zc)])
    g.poly('dach', [(a, y0 - 0.25, zc), (b, y0 - 0.25, zc), (b, ym, zc + 0.75), (a, ym, zc + 0.75)])
    g.poly('dach', [(a, y0 - 0.25, zc), (a, ym, zc + 0.75), (a, y1 + 0.25, zc)])
    g.poly('dach', [(b, y1 + 0.25, zc), (b, ym, zc + 0.75), (b, y0 - 0.25, zc)])
    g.poly('dach', [(a, y0 - 0.25, zc), (a, y1 + 0.25, zc), (b, y1 + 0.25, zc), (b, y0 - 0.25, zc)])


def parapet(g, rng, spans, merlons):
    """The projecting parapet over the x spans, corbels and merlons in mur's rhythm counted from the ends."""
    for x0, x1 in spans:
        for s in (-1, 1):
            for k in range(8):
                xc = s * (14.62 - k * B.PERIOD / 8)
                if x0 + 0.3 < xc < x1 - 0.3:
                    for za, zb, d, key in ((14.4, 15.2, 0.55, 'k_mid'), (15.2, H, 1.25, 'k_light')):
                        box(g, key, xc - 0.38, xc + 0.38, HY, HY + d, za, zb, skip=('-y', '+z'))
        g.poly('otwor', [(x0, HY, H), (x0, 4.25, H), (x1, 4.25, H), (x1, HY, H)])
        R(g, 'fuga', OUT, x0, x1, H, 17.7, 0.0, 4.25)
        R(g, 'k_dark', TOWN, x0, x1, H - 0.05, 17.7, 0.0, -3.05)
        g.poly('k_mid', [(x0, 3.05, 17.7), (x1, 3.05, 17.7), (x1, 4.25, 17.7), (x0, 4.25, 17.7)])
        for x, f in ((x0, -1), (x1, 1)):      # an end inside the house or a turret is closed
            if abs(x) != HX:
                q = [(x, 3.05, H), (x, 4.25, H), (x, 4.25, 17.7), (x, 3.05, 17.7)]
                g.poly('k_mid', q if f > 0 else q[::-1])
        # blocks: mur's end block (2.1 wide) at the model's ends
        cx = [x0 + 2.1 if x0 == -HX else x0, x1 - 2.1 if x1 == HX else x1]
        m = max(1, round((cx[1] - cx[0]) / 2.4))
        xs = [cx[0] + (cx[1] - cx[0]) * (k + (rng.uniform(-0.15, 0.15) if 0 < k < m else 0)) / m for k in range(m + 1)]
        xs = ([x0] if x0 == -HX else []) + xs + ([x1] if x1 == HX else [])
        for a, b in zip(xs, xs[1:]):
            end = a == -HX or b == HX
            key = 'k_mid' if end else shade(rng)
            a2, b2 = a + (0.05 if a != -HX else 0), b - (0.05 if b != HX else 0)
            off = 0.06 if end else rng.uniform(0.03, 0.07)
            R(g, key, OUT, a2, b2, H + 0.05, 17.65, off, 4.25)
            B.BLOCKS.append((OUT, 4.25, a2, b2, H + 0.05, 17.65, off, key))
    for xc in merlons:
        merlon(g, xc, 'k_mid' if abs(xc) > 13 else rng.choice(('k_mid', 'k_light', 'k_dark')))


def walk(g, rng, roof_cut=None):
    """Flags, the roofed walk's posts, beam and lean-to, the timber edge on joists: mur's, over 32 studs."""
    g.poly('fuga', [(-HX, -HY, H - 0.03), (HX, -HY, H - 0.03), (HX, HY + 0.06, H - 0.03), (-HX, HY + 0.06, H - 0.03)])
    xs = [-HX, -13.0, -9.7, -6.5, -3.3, 0.0, 3.3, 6.4, 9.7, 13.0, HX]
    xs2 = xs[:2] + [-11.4, -8.1, -4.9, -1.7, 1.7, 4.8, 8.1, 11.4] + xs[-2:]      # broken joints: no four corners meet
    for ya, yb in ((-HY, 0.1), (0.1, HY)):
        xs = xs if ya < 0 else xs2
        for i in range(len(xs) - 1):
            e0, e1 = 0.0 if i == 0 else 0.05, 0.0 if i == len(xs) - 2 else 0.05
            key = 'k_mid' if i in (0, len(xs) - 2) else rng.choice(('k_mid', 'k_mid', 'k_dark'))
            g.poly(key, [(xs[i] + e0, ya + 0.04, H), (xs[i + 1] - e1, ya + 0.04, H), (xs[i + 1] - e1, yb - 0.04, H), (xs[i] + e0, yb - 0.04, H)])
    for x in (-13.05, -8.0, -2.95, 2.95, 8.0, 13.05):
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
    g.poly('drewno', [(-HX, lo, 19.13), (-HX, hi, 20.43), (HX, hi, 20.43), (HX, lo, 19.13)])
    R(g, 'dach', OUT, -HX, HX, 20.43, 20.55, 0.0, hi)
    R(g, 'drewno2', TOWN, -HX, HX, 19.0, 19.25, 0.0, -lo)
    g.poly('drewno2', [(-HX, lo, 19.0), (-HX, lo + 0.12, 19.14), (HX, lo + 0.12, 19.14), (HX, lo, 19.0)])
    box(g, 'drewno2', -HX, HX, -HY - 0.55, -HY + 0.06, 15.6, 16.02, skip=('+y', '-x', '+x'))
    for x in (s * a for s in (-1, 1) for a in (14.73, 11.36, 9.68, 6.32, 4.64, 1.2)):
        box(g, 'drewno', x - 0.2, x + 0.2, -HY - 0.8, -HY, 15.15, 15.6, skip=('+y', '+z'))
        w = 0.16
        a, b = (-HY - 0.1, 13.2), (-HY - 0.75, 15.15)
        g.poly('drewno2', [(x - w, a[0], a[1]), (x + w, a[0], a[1]), (x + w, b[0], b[1]), (x - w, b[0], b[1])])
        for s in (-1, 1):
            q = [(x + s * w, *a), (x + s * w, -HY, 13.5), (x + s * w, b[0] + 0.45, b[1]), (x + s * w, *b)]
            g.poly('drewno2', q if s > 0 else q[::-1])


LIGHTS = []


def lantern(g, x, y, z):
    """Standing lantern: stone foot, iron plate, glass between four corner posts, a hipped iron cap."""
    prism(g, 'k_mid', circle(x, y, 0.85, 4, math.pi / 4), z, z + 1.1, caps=(False, True), prof_top=circle(x, y, 0.68, 4, math.pi / 4))
    box(g, 'k_light', x - 0.66, x + 0.66, y - 0.66, y + 0.66, z + 1.1, z + 1.35)
    z += 1.35
    box(g, 'ogien', x - 0.38, x + 0.38, y - 0.38, y + 0.38, z, z + 1.45, skip=('-z', '+z'))
    for a in (-1, 1):
        for b in (-1, 1):
            box(g, 'metal', x + a * 0.42 - 0.08, x + a * 0.42 + 0.08, y + b * 0.42 - 0.08, y + b * 0.42 + 0.08, z, z + 1.45, skip=('-z', '+z'))
    box(g, 'metal', x - 0.56, x + 0.56, y - 0.56, y + 0.56, z + 1.45, z + 1.6)
    cone(g, 'metal', (x, y), 0.76, z + 1.6, z + 2.35, n=4, a0=math.pi / 4)
    LIGHTS.append((x, y, z + 0.7))


def clad(g, rng, prof, zs, off=0.1, keys=('k_mid', 'k_dark', 'k_mid', 'k_light')):
    """One or two blocks per course on each edge of an open CCW profile, corners closed (each block runs to the edge)."""
    for ci, (a, b) in enumerate(zip(zs, zs[1:])):
        ring = kit.offset(prof, off)
        for i in range(len(prof) - 1):
            p, q = ring[i], ring[i + 1]
            u = norm2((q[0] - p[0], q[1] - p[1]))
            W = math.dist(p, q)
            cut = [0, W] if W < 2.2 else [0, W * (0.38 if ci % 2 else 0.62), W]
            for k in range(len(cut) - 1):
                rect_on(g, rng.choice(keys), p, u, cut[k] + (0.05 if k else 0), cut[k + 1] - (0.05 if k < len(cut) - 2 else 0), a + 0.05, b - 0.05, 0.0)
        # joints: closed by a dark ledge so no block floats
        for z, up in ((a + 0.05, False), (b - 0.05, True)):
            for i in range(len(prof) - 1):
                q = [(*prof[i], z), (*ring[i], z), (*ring[i + 1], z), (*prof[i + 1], z)]
                g.poly('fuga', q if up else q[::-1])


def pier(g, rng, xc, w):
    """v1: cutwater against the stream outside, a blunter one with the lantern on the town side."""
    h = w / 2 + 0.12
    o = lambda pts, s: [(xc + x * s, s * (HY + y)) for x, y in pts]
    for s, pts, top in ((1, [(h, 0), (h, 0.5), (0, 3.1), (-h, 0.5), (-h, 0)], 4.3), (-1, [(h, 0), (h, 1.7), (0.55, 3.0), (-0.55, 3.0), (-h, 1.7), (-h, 0)], 4.0)):
        prof = o(pts, s)
        closed = prof
        prism(g, 'k_cokol', kit.offset(closed, 0.22), FOOT, 1.9, caps=(False, True))
        prism(g, 'fuga', closed, 1.9, top, caps=(False, False))
        clad(g, rng, closed, [1.9, 3.1, top])
        rim = kit.offset(closed, 0.25)
        prism(g, 'k_light', rim, top, top + 0.35, caps=(True, s < 0))
        if s > 0:                         # weathered cap dying into the pier
            c = [(*p, top + 0.35) for p in rim]
            ap = [(xc - 0.5, HY + 0.02, 6.6), (xc + 0.5, HY + 0.02, 6.6)]
            for i in range(len(c) - 1):
                m = ap[1] if i < 2 else ap[0]
                g.poly(('k_mid', 'k_dark', 'k_mid', 'k_dark')[i], [c[i], c[i + 1], m])
            g.poly('k_light', [c[2], ap[0], ap[1]])
            g.poly('k_dark', [c[-1], c[0], ap[1], ap[0]])      # its back shows past the pier, through the arch
        else:
            lantern(g, xc, -HY - 1.45, top + 0.35)
        base = kit.offset(closed, 0.22)
        for i in range(len(base) - 1):
            p, q = base[i], base[i + 1]
            u = norm2((q[0] - p[0], q[1] - p[1]))
            nrm = (u[1], -u[0])
            band(g, rng, lambda t, z, of, p=p, u=u, nrm=nrm: (p[0] + u[0] * t + nrm[0] * of, p[1] + u[1] * t + nrm[1] * of, z), 0, math.dist(p, q))


def chain(g, x, y, z0, z1):
    n = max(2, round((z1 - z0) / 0.42))
    for k in range(n):
        a, b = z0 + (z1 - z0) * k / n - 0.05, z0 + (z1 - z0) * (k + 1) / n + 0.05
        w, d = (0.15, 0.06) if k % 2 else (0.06, 0.15)
        box(g, 'krata', x - w, x + w, y - d, y + d, a, b, skip=('-z', '+z'))


def windlass(g, y, x0, x1, chains, z=17.75):
    """Drum along the wall in two solid timber cheeks, coils and chains into the floor, a solid pegged wheel."""
    pr = lambda x, r, n=8, a0=math.pi / 8: [(x, y + r * math.cos(a0 + 2 * math.pi * k / n), z + r * math.sin(a0 + 2 * math.pi * k / n)) for k in range(n)]
    def drum(key, xa, xb, r, n=8, caps=False):
        a, b = pr(xa, r, n), pr(xb, r, n)
        for k in range(n):
            j = (k + 1) % n
            g.poly(key, [a[k], b[k], b[j], a[j]][::-1])
        if caps:
            g.poly(key, b)
            g.poly(key, a[::-1])
    drum('drewno2', x0, x1, 0.42)
    for x in (x0 + 0.2, x1 - 0.2):        # cheeks: closed trapezoids, no crossed struts
        q = [(-0.8, H), (0.8, H), (0.42, z + 0.75), (-0.42, z + 0.75)]
        for s in (-1, 1):
            pts = [(x + s * 0.18, y + a, b) for a, b in q]
            g.poly('drewno', pts if s > 0 else pts[::-1])
        for a, b in zip(q[1:], q[2:] + q[:1]):
            g.poly('drewno', [(x - 0.18, y + a[0], a[1]), (x + 0.18, y + a[0], a[1]), (x + 0.18, y + b[0], b[1]), (x - 0.18, y + b[0], b[1])][::-1])
    for x in chains:
        drum('krata', x - 0.35, x + 0.35, 0.52, 8, True)
        chain(g, x, y + 0.5, H - 0.05, z)
        box(g, 'otwor', x - 0.4, x + 0.4, y + 0.2, y + 0.8, H, H + 0.03, skip=('-z',))
    xw = x1 + 0.25
    drum('drewno', x1 - 0.02, xw + 0.2, 0.84, 10, True)      # solid wheel, short pegs round the rim
    for k in range(5):
        a = 2 * math.pi * k / 5 + 0.3
        p = lambda r, w: (y + r * math.cos(a) - w * math.sin(a), z + r * math.sin(a) + w * math.cos(a))
        q = [p(0.78, -0.1), p(1.14, -0.1), p(1.14, 0.1), p(0.78, 0.1)]
        for x, f in ((xw - 0.02, False), (xw + 0.14, True)):
            pts = [(x, *c) for c in q]
            g.poly('drewno2', pts if f else pts[::-1])
        for c, d in zip(q[:3], q[1:]):
            g.poly('drewno2', [(xw - 0.02, *c), (xw + 0.14, *c), (xw + 0.14, *d), (xw - 0.02, *d)][::-1])


def window(g, o, u, s, z0, z1, w, off, bars=2):
    """Lit window: glass, a frame of four, two upright bars (never a cross)."""
    rect_on(g, 'ogien', o, u, s - w / 2, s + w / 2, z0, z1, off)
    e = 0.2
    for a, b, c, d in ((s - w / 2 - e, s - w / 2, z0 - e, z1 + e), (s + w / 2, s + w / 2 + e, z0 - e, z1 + e), (s - w / 2, s + w / 2, z1, z1 + e), (s - w / 2 - e, s + w / 2 + e, z0 - e - 0.12, z0)):
        rect_on(g, 'drewno', o, u, a, b, c, d, off + 0.07)
    for k in range(bars):
        x = s - w / 2 + w * (k + 1) / (bars + 1)
        rect_on(g, 'drewno', o, u, x - 0.06, x + 0.06, z0, z1, off + 0.05)


# ---------------------------------------------------------------- v1, v3
def var1(v3=False):
    g = B.Geo('wod')
    rng = random.Random(1907)
    B.BLOCKS.clear()
    LIGHTS.clear()
    A = [Arch(-9.7, 3.4, 1.05, 9), Arch(0.0, 3.9, 1.1, 11), Arch(9.7, 3.4, 1.05, 9)]
    for side in (OUT, TOWN):
        wall_face(g, rng, side, A)
    for q, n in zip(A, (6, 7, 6)):
        tunnel(g, rng, q)
        grate(g, q, n)
    abutment(g, rng, 13.1)
    for x in (-5.1, 5.1):
        pier(g, rng, x, 2.4)
    box(g, 'k_mid', -HX, HX, HY, HY + 0.42, 9.5, 10.0, skip=('-y', '-x', '+x'))
    W, Y0, Y1 = 5.3, 1.95, 6.5            # the windlass house: half width, its open back to the walk, its front
    parapet(g, rng, ((-HX, -W), (W, HX)), [s * (13.68 - k * STEP) for s in (-1, 1) for k in (0, 1)])
    walk(g, rng)
    if v3:
        rafters(g, W, Y0 - 0.12)
    for x in (-7.2, 7.2):                 # over the piers: never on a keystone's axis
        B.arrow_slit(g, rng, OUT, x, 10.75)
    # jetty: five stepped corbels, floor slab, stone breast
    for i, x in enumerate((-4.7, -2.35, 0, 2.35, 4.7)):
        for za, zb, d, key in ((11.9, 13.0, 1.0, 'k_dark'), (13.0, 14.1, 2.0, 'k_mid'), (14.1, 15.3, 3.1, 'k_light' if i % 2 else 'k_mid')):
            box(g, key, x - 0.5, x + 0.5, HY, HY + d, za, zb, skip=('-y',) if zb < 15 else ('-y', '+z'))
    box(g, 'k_dark', -W - 0.15, W + 0.15, HY, Y1 + 0.15, 15.3, 15.85, skip=('-y',))
    g.poly('drewno2', [(-W, HY, H + 0.01), (W, HY, H + 0.01), (W, Y1, H + 0.01), (-W, Y1, H + 0.01)])
    ST, EV = 18.0, 23.0
    prof = [(-W, Y0), (-W, Y1), (W, Y1), (W, Y0)][::-1]
    faces = [((W, 3.0), (0, 1), 3.5), ((W, Y1), (-1, 0), 2 * W), ((-W, Y1), (0, -1), 3.5)]
    for (o, u, wd) in faces:              # stone breast, from the parapet outwards
        rect_on(g, 'fuga', o, u, 0, wd, 15.85, ST, 0.0)
        xs = [0, wd * 0.45, wd] if wd < 5 else [0, 2.3, 4.4, 6.9, 8.5, wd]
        for za, zb, sh in ((15.85, 16.9, 0.0), (16.9, ST, 0.55)):
            cx = [xs[0]] + [min(max(x + sh, 0.6), wd - 0.6) for x in xs[1:-1]] + [xs[-1]]
            for a, b in zip(cx, cx[1:]):
                rect_on(g, shade(rng), o, u, a + 0.04, b - 0.04, za + 0.05, zb - 0.05, 0.08)
    for s in (-1, 1):                     # boarded flank between the parapet and the back posts
        rect_on(g, 'drewno2', (s * W, 2.5), (0, s), -0.6, 0.6, H, ST, 0.0)
    # timber storey: plaster, posts and two rails; the studs stop at the rails
    box(g, 'tynk', -W, W, Y0, Y1, ST, EV, skip=('-z', '+z', '-y'))
    rect_on(g, 'tynk', (-W, Y0), (1, 0), 0, 2 * W, 19.9, EV, 0.0)
    sides = [((W, Y1), (-1, 0), 2 * W, ST), ((W, Y0), (0, 1), Y1 - Y0, ST), ((-W, Y1), (0, -1), Y1 - Y0, ST), ((-W, Y0), (1, 0), 2 * W, 19.85)]
    for i, (o, u, wd, zb) in enumerate(sides):
        for a, b in ((zb, zb + 0.45), (EV - 0.45, EV)):
            rect_on(g, 'drewno', o, u, -0.12, wd + 0.12, a, b, 0.12)
        studs = [0.25, wd / 3, 2 * wd / 3, wd - 0.25] if wd > 6 else [0.25, wd - 0.25]
        for x in studs:
            rect_on(g, 'drewno', o, u, x - 0.25, x + 0.25, zb + 0.45, EV - 0.45, 0.1)
        for x in ([wd / 6, wd / 2, 5 * wd / 6] if wd > 6 else [wd / 2]):
            window(g, o, u, x, *((19.4, 21.6) if zb == ST else (21.2, 22.2)), 1.5 if i == 0 else 1.3, 0.03)
    g.poly('drewno', [(-W, Y1, ST), (-W - 0.12, Y1 + 0.12, ST), (W + 0.12, Y1 + 0.12, ST), (W, Y1, ST)][::-1])
    # inside, seen from the walk: lining, ceiling, posts, two lit panes
    box(g, 'drewno2', -W + 0.1, W - 0.1, Y0, Y1 - 0.1, H, 20.45, skip=('-z', '+z', '-y', '-x', '+x', '+y'))
    q = [(-W + 0.12, Y0), (-W + 0.12, Y1 - 0.12), (W - 0.12, Y1 - 0.12), (W - 0.12, Y0)]
    for a, b in zip(q, q[1:]):
        g.poly('k_dark', [(*a, H), (*b, H), (*b, ST), (*a, ST)])
        g.poly('drewno2', [(*a, ST), (*b, ST), (*b, 20.5), (*a, 20.5)])
    g.poly('drewno', [(-W, 3.0, 20.45), (-W, Y1, 20.45), (W, Y1, 20.45), (W, 3.0, 20.45)])
    for x in (-3.5, 3.5):
        window(g, (x, Y1 - 0.12), (1, 0), 0, 19.05, 20.05, 1.4, 0.02)
    for x in (-W + 0.02, -1.75, 1.75, W - 0.02):
        box(g, 'drewno', x - 0.22, x + 0.22, Y0 - 0.2, Y0 + 0.24, H, 20.3, skip=('-z', '+z'))
    windlass(g, 4.7, -3.6, 2.6, (-1.9, 1.0))
    # roof: steep red tile, ridge along the wall
    ox, y0, y1, ym, zr = W + 1.1, Y0 - 1.25, Y1 + 1.25, (Y0 + Y1) / 2, 29.0
    ze = EV - 0.3
    kw = dict(bands=5, key='dachowka', lkey='dachowka_l')
    if v3:
        tiles(g, (-ox, y0, ze), (ox, y0, ze), (-ox, ym, zr), (ox, ym, zr), (1, 4, 5))
        tiles(g, (ox, y1, ze), (-ox, y1, ze), (ox, ym, zr), (-ox, ym, zr), (2, 5))
    else:
        roof_plane(g, (-ox, y0, ze), (ox, y0, ze), (-ox, ym, zr), (ox, ym, zr), **kw)
        roof_plane(g, (ox, y1, ze), (-ox, y1, ze), (ox, ym, zr), (-ox, ym, zr), **kw)
    for y in (y0, y1):
        q = [(-ox, y, ze - 0.06), (ox, y, ze - 0.06), (ox, ym, zr - 0.06), (-ox, ym, zr - 0.06)]
        g.poly('drewno', q if y == y1 else q[::-1])
    # chimney of the guards' stove, off the middle
    cx, cy = 3.2, 5.5
    box(g, 'k_mid', cx - 0.65, cx + 0.65, cy - 0.65, cy + 0.65, 24.0, 28.4, skip=('-z', '+z'))
    box(g, 'k_dark', cx - 0.67, cx + 0.67, cy - 0.67, cy + 0.67, 26.6, 27.3, skip=('-z', '+z'))
    box(g, 'k_light', cx - 0.85, cx + 0.85, cy - 0.85, cy + 0.85, 28.4, 28.8)
    box(g, 'krata', cx - 0.4, cx + 0.4, cy - 0.4, cy + 0.4, 28.8, 28.83, skip=('-z',))
    box(g, 'dachowka', -ox - 0.05, ox + 0.05, ym - 0.22, ym + 0.22, zr - 0.12, zr + 0.22)
    for s in (-1, 1):
        q = [(s * W, Y0, EV), (s * W, Y1, EV), (s * W, ym, zr - 0.9)]
        g.poly('drewno2', q if s > 0 else q[::-1])
        for a in (-1.0, 0.0, 1.0):        # boards of the gable
            zt = EV + (zr - 0.9 - EV) * (1 - abs(a) / ((Y1 - Y0) / 2)) - 0.1
            rect_on(g, 'drewno', (s * W, ym), (0, s), s * 0 + a - 0.09, a + 0.09, EV, zt, 0.05)
        for y in (y0, y1):                # verge boards
            d = 0.55
            for x, f in ((s * (ox + 0.02), 1), (s * (ox - 0.22), -1)):
                q = [(x, y, ze - d * 0.6), (x, y, ze + 0.1), (x, ym, zr + 0.1), (x, ym, zr - d)]
                g.poly('drewno', q if (s * f > 0) == (y == y1) else q[::-1])
            q = [(s * (ox + 0.02), y, ze - d * 0.6), (s * (ox - 0.22), y, ze - d * 0.6), (s * (ox - 0.22), ym, zr - d), (s * (ox + 0.02), ym, zr - d)]
            n = (Vector(q[1]) - Vector(q[0])).cross(Vector(q[3]) - Vector(q[0]))
            g.poly('drewno', q if n.z < 0 else q[::-1])
    if v3:
        marks3(g, rng)
    else:
        marks(g, rng, (-14.62, -8.94, 10.84, 12.73), (-12.3, 9.0, 13.0), (-12.4, -3.4, 3.1, 12.3))
    plaque(g, 0.0)
    return g


def tiles(g, lo0, lo1, hi0, hi1, second, bands=7):
    """roof_plane row by row, the rows in `second` in the second tile."""
    lo0, lo1, hi0, hi1 = map(Vector, (lo0, lo1, hi0, hi1))
    down = (lo0 - hi0).normalized()
    sn = (lo1 - lo0).cross(hi0 - lo0).normalized()
    sn = sn if sn.z > 0 else -sn
    for k in range(bands):
        key = 'dachowka2' if k in second else 'dachowka'
        a0, a1, b0, b1 = (p.lerp(q, t) for t in (k / bands, (k + 1) / bands) for p, q in ((lo0, hi0), (lo1, hi1)))
        if k:
            dn = sn * 0.16 + down * 0.05
            q = [a0 + dn, a1 + dn, a1, a0]
            g.poly(key, [tuple(v) for v in (q if (q[1] - q[0]).cross(q[3] - q[0]).dot(down) > 0 else q[::-1])])
            a0, a1 = a0 + dn, a1 + dn
        q = [a0, a1, b1, b0]
        g.poly(key, [tuple(v) for v in (q if (q[1] - q[0]).cross(q[3] - q[0]).z > 0 else q[::-1])])


def rafters(g, house, yh):
    """Seven rafters under the walk's roof, from the top of the long beam to the merlons, the house's flank or header (yh):
    they stop on the beam, off the posts, so no timber passes through another."""
    y0 = -HY + 0.65
    top = lambda y: 19.13 + 1.3 * (y + 4.2) / 7.25
    for x in (-13.9, -10.0, -5.62, 0.0, 5.62, 10.0, 13.9):
        y1 = yh if abs(x) < house else 3.03
        z0, z1, w = 19.31, top(y1) - 0.34, 0.2
        g.poly('drewno2', [(x - w, y0, z0), (x - w, y1, z1), (x + w, y1, z1), (x + w, y0, z0)])
        for s in (-1, 1):
            q = [(x + s * w, y0, z0), (x + s * w, y1, z1), (x + s * w, y1, top(y1)), (x + s * w, y0, top(y0))]
            g.poly('drewno2', q if s > 0 else q[::-1])
        if abs(x) > house:
            g.poly('drewno2', [(x + w, y1, z1), (x - w, y1, z1), (x - w, y1, top(y1)), (x + w, y1, top(y1))])


def stain3(g, rng, side, x, z, length, w, m):
    """mur-oporowy v3's damp: a patch from the corbel's foot running out in blunt tongues of unlike lengths."""
    j = lambda a: a + rng.uniform(-0.035, 0.035)
    l0, l1, l2 = j(-0.8), j(-1.0), j(-0.7)
    c = [(-0.5, j(-0.3)), (-0.2, -0.56), (j(-0.16), -0.58), (0.06, -0.6), (0.1, j(-0.58)), (0.5, j(-0.4))]
    n = 0
    for p in ([(-0.44, 0), (0.42, 0), *c[::-1]],
              [c[0], c[1], (-0.26, l0), (-0.44, l0 + 0.05)],
              [c[2], c[3], (0.0, l2), (-0.1, l2 + 0.03)],
              [c[4], c[5], (0.45, l1 + 0.1), (0.36, l1), (0.17, l1 + 0.04)]):
        pts = [(x + m * a * w, z + b * length) for a, b in p]
        for sd, fy, x0, x1, z0, z1, off, key in B.BLOCKS:
            if sd != side or fy != HY or key == 'k_dark':
                continue
            q = pts
            for ax, at, sg in ((0, x0, 1), (0, x1, -1), (1, z0, 1), (1, z1, -1)):
                q = B.clip(q, ax, at, sg) if q else q
            if len(q) > 2 and abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(q, q[1:] + q[:1]))) / 2 > 0.02:
                P(g, 'zacieki', side, q, off + 0.025)
                n += 1
    if n < 3:
        print('stain hidden', side, x, z)


def marks3(g, rng):
    """v3: damp only right under a corbel, a strut's foot or the string course; moss only where a ledge carries it."""
    for i, (side, x, z, ln, w) in enumerate((
            (OUT, -14.62, 14.4, 1.7, 0.56), (OUT, -8.94, 14.4, 2.9, 0.6), (OUT, 7.05, 14.4, 1.4, 0.52), (OUT, 10.84, 14.4, 3.5, 0.62), (OUT, 12.73, 14.4, 2.1, 0.55),
            (OUT, -5.1, 9.5, 2.7, 0.55), (OUT, 13.7, 9.5, 1.3, 0.5),
            (TOWN, -11.36, 13.35, 3.3, 0.6), (TOWN, -6.32, 13.35, 1.5, 0.52), (TOWN, 4.64, 13.35, 2.0, 0.54), (TOWN, 9.68, 13.35, 3.8, 0.62), (TOWN, 11.36, 13.35, 1.7, 0.5))):
        stain3(g, rng, side, x, z, ln, w, (-1, 1, 1, -1, 1)[i % 5])
    for side, x, z, w, off in ((OUT, -13.2, 10.0, 0.9, 0.2), (OUT, 10.6, 10.0, 1.3, 0.2), (TOWN, -14.0, 2.3, 0.8, 0.31), (OUT, 14.0, 2.3, 0.7, 0.31)):
        n = 7
        top = [(x - w + 2 * w * k / n, z + (0.0 if k in (0, n) else rng.uniform(0.12, 0.5))) for k in range(n + 1)]
        low = [(x - w * 0.8 + 1.6 * w * k / 4, z - rng.uniform(0.03, 0.3)) for k in range(5)]
        P(g, 'mech', side, low + top[::-1], off)


def var3():
    """v1 with the critic's points; the plinth shares the mortar's mesh (two near-equal greys), the second tile takes its place."""
    alias = dict(B.ALIAS)
    kit.MATS.update({'dachowka': ('5A2F23', 'Slate', 0.9), 'dachowka2': ('47302A', 'Slate', 0.92)})
    B.ALIAS.update({'k_cokol': 'fuga', 'rock': 'fuga', 'rock2': 'fuga'})
    kit.NEON_STRENGTH = 1.0               # amber in any viewer, not white; Roblox takes the colour
    g = var1(True)
    B.ALIAS.clear()
    B.ALIAS.update(alias)
    return g


def plaque(g, x, z=11.5):
    """Town face, over the crown: a stone tablet with three waves (the river's gate)."""
    R(g, 'k_light', TOWN, x - 1.7, x + 1.7, z - 1.15, z + 1.15, 0.3)
    box(g, 'k_light', x - 1.7, x + 1.7, -HY - 0.3, -HY, z - 1.15, z + 1.15, skip=('-y', '+y'))
    R(g, 'k_dark', TOWN, x - 1.45, x + 1.45, z - 0.9, z + 0.9, 0.32)
    for k in range(3):
        zz = z + 0.55 - k * 0.55
        up = [(x - 1.25 + 2.5 * i / 8, zz + (0.13 if i % 2 else -0.13)) for i in range(9)]
        P(g, 'k_light', TOWN, [(a, b - 0.17) for a, b in up] + up[::-1], 0.35)


def marks(g, rng, corb, string, town):
    """Damp and moss, each cut at the joints, uneven in place and length."""
    for x in corb:
        B.stain(g, rng, OUT, x, 14.4, rng.uniform(1.4, 2.6))
    for x in string:
        B.stain(g, rng, OUT, x, 9.5, rng.uniform(1.0, 2.0), rng.uniform(0.6, 0.9))
    for x in town:
        B.stain(g, rng, TOWN, x, 15.6, rng.uniform(1.8, 4.2), rng.uniform(0.6, 0.95))
    # moss creeps along the ledges: low ragged mats, wide and thin, no round pads
    for side, x, z, w, off in ((OUT, -13.2, 10.0, 0.9, 0.2), (OUT, 10.6, 10.0, 1.3, 0.2), (TOWN, -14.0, 2.3, 0.8, 0.31), (TOWN, 7.4, 9.75, 1.2, 0.2), (OUT, 14.0, 2.3, 0.7, 0.31)):
        n = 7
        top = [(x - w + 2 * w * k / n, z + (0.0 if k in (0, n) else rng.uniform(0.12, 0.5))) for k in range(n + 1)]
        low = [(x - w * 0.8 + 1.6 * w * k / 4, z - rng.uniform(0.03, 0.3)) for k in range(5)]
        P(g, 'mech', side, low + top[::-1], off)


# ---------------------------------------------------------------- v2
def turret(g, rng, xc):
    """Low round turret in the water: battered foot, coursed drum, corbelled crown, slate cone. Its back stands in the
    wall below the walk and opens to the walk above it, 4 studs of passage stay free."""
    yc, r, n = 5.05, 3.3, 14
    a0 = math.pi / n
    ring = lambda rr: circle(xc, yc, rr, n, a0)
    vis = lambda p, q: (p[1] + q[1]) / 2 > HY - 0.45          # edges in front of the wall's face
    def drum(key, r0, r1, z0, z1, all_=False):
        a, b = ring(r0), ring(r1)
        for i in range(n):
            j = (i + 1) % n
            if all_ or vis(a[i], a[j]):
                g.poly(key, [(*a[i], z0), (*a[j], z0), (*b[j], z1), (*b[i], z1)])
    drum('k_cokol', r + 0.75, r + 0.75, FOOT, -1.2)
    drum('k_cokol', r + 0.75, r + 0.3, -1.2, 2.1)
    drum('k_cokol', r + 0.3, r, 2.1, 2.35)
    drum('fuga', r, r, 2.3, H)
    side = r * math.sin(math.pi / n) * 2
    zs = COURSES
    cr = ring(r + 0.12)
    for ci, (a, b) in enumerate(zip(zs, zs[1:])):
        i = ci % 2
        key = None
        for k in range(n):
            e = (k + i) % n
            if key is None or k % 2 == 0:
                key = shade(rng, a, 2.3, 16)
            p, q = cr[e], cr[(e + 1) % n]
            if not vis(p, q):
                continue
            u = norm2((q[0] - p[0], q[1] - p[1]))
            W = math.dist(p, q)
            rect_on(g, key, p, u, 0.05 if k % 2 == 0 else 0, W - (0.05 if k % 2 else 0), a + 0.055, b - 0.055, 0.0)
    drum('k_mid', r + 0.12, r + 0.45, 9.4, 9.6)
    drum('k_mid', r + 0.45, r + 0.45, 9.6, 9.95)
    drum('k_mid', r + 0.45, r + 0.12, 9.95, 10.1)
    # river's mark
    base = ring(r + 0.75)
    f = lambda z: r + 0.75 - 0.45 * (z + 1.2) / 3.3 if z > -1.2 else r + 0.75
    for i in range(n):
        j = (i + 1) % n
        if vis(base[i], base[j]):
            def at(t, z, o, i=i, j=j):
                p, q = circle(xc, yc, f(z), n, a0)[i], circle(xc, yc, f(z), n, a0)[j]
                u = norm2((q[0] - p[0], q[1] - p[1]))
                return (p[0] + (q[0] - p[0]) * t / side + u[1] * o, p[1] + (q[1] - p[1]) * t / side - u[0] * o, z)
            rim_band(g, i, at, side)
    # corbelled crown: small brackets, a wider stone drum, slits, the cone
    R1, back = r + 0.05, 1.75
    crown = ring(R1 + 0.35)
    drum('k_dark', r, R1 + 0.35, 14.7, 15.5)
    for i in range(n):
        p = crown[i]
        if p[1] > HY + 0.3:
            u = norm2((p[0] - xc, p[1] - yc))
            c = (xc + u[0] * (r + 0.2), yc + u[1] * (r + 0.2))
            kit.obox(g, 'k_light', c, (-u[1], u[0]), 0.24, 0.42, 13.9, 15.3, skip=('t',), top_scale=1.0)
    prof = [p for p in crown]
    # upper drum: closed from the parapet outwards, open to the walk (its back cut off at y = back)
    up = clip_y(crown, back)
    prism(g, 'k_mid', up, 15.5, 16.0, caps=(True, False))
    g.poly('drewno2', [(*p, H + 0.02) for p in clip_y(crown, HY - 0.02)])
    ZT = 20.9
    m = len(up)
    for i in range(m):
        p, q = up[i], up[(i + 1) % m]
        if abs(p[1] - back) < 1e-6 and abs(q[1] - back) < 1e-6:
            box(g, 'drewno', min(p[0], q[0]), max(p[0], q[0]), back - 0.12, back + 0.2, 20.25, ZT)
            for x in (p[0], q[0]):
                box(g, 'drewno', x - 0.2, x + 0.2, back - 0.12, back + 0.28, H, 20.3, skip=('-z', '+z'))
            continue
        u = norm2((q[0] - p[0], q[1] - p[1]))
        W = math.dist(p, q)
        rect_on(g, 'fuga', p, u, 0, W, 16.0, ZT, 0.0)
        face_poly(g, 'k_dark', q, (-u[0], -u[1]), [(0, 16), (W, 16), (W, ZT), (0, ZT)], 0.12)
        for za, zb in ((16.0, 17.6), (17.6, 19.4), (19.4, ZT)):
            rect_on(g, shade(rng), p, u, 0.0, W, za + 0.04, zb - 0.04, 0.05)
        mid = (p[1] + q[1]) / 2
        if mid > 5 and i % 3 == 1:         # lit slits
            rect_on(g, 'k_light', p, u, W / 2 - 0.42, W / 2 + 0.42, 17.5, 19.8, 0.1)
            rect_on(g, 'ogien', p, u, W / 2 - 0.17, W / 2 + 0.17, 17.8, 19.5, 0.13)
    kit.roof(g, circle(xc, yc, R1 + 1.35, n, a0), ZT - 0.15, 28.6, bands=6, soffit=None, key='dach', lkey='dach')
    cap = circle(xc, yc, R1 + 1.35, n, a0)
    g.poly('drewno', [(*p, ZT - 0.13) for p in cap[::-1]])
    cone(g, 'zloto2', (xc, yc), 0.28, 28.2, 29.5, n=5)


_rb = random.Random(77)
_h = [[_rb.uniform(1.1, 1.8) for _ in range(64)], [_rb.uniform(0.25, 0.95) for _ in range(64)]]


def rim_band(g, i, at, W):
    """`band` round a drum: the rims meet from facet to facet."""
    for (key, off, hs) in (('mokry', 0.02, _h[0]), ('glon', 0.05, _h[1])):
        g.poly(key, [at(0, -1.6, off), at(W, -1.6, off), at(W, hs[2 * i + 2], off), at(W * 0.5, hs[2 * i + 1], off), at(0, hs[2 * i], off)])


def clip_y(pts, y0):
    return B.clip([tuple(p) for p in pts], 1, y0, 1)


def var2():
    g = B.Geo('wod')
    rng = random.Random(1923)
    B.BLOCKS.clear()
    LIGHTS.clear()
    q = Arch(0.0, 7.3, 1.25, 17)
    for side in (OUT, TOWN):
        wall_face(g, rng, side, [q])
    tunnel(g, rng, q)
    grate(g, q, 13, 0.19)
    abutment(g, rng, 7.18)
    TX = 10.85
    box(g, 'k_mid', -HX, HX, HY, HY + 0.42, 9.5, 10.0, skip=('-y', '-x', '+x'))
    e = 2.95
    parapet(g, rng, ((-HX, -TX - e), (-TX + e, TX - e), (TX + e, HX)), (-5.68, -1.8925, 1.8925, 5.68))
    walk(g, rng)
    for s in (-1, 1):
        turret(g, rng, s * TX)
        # town side: a stepped pier in the water with its lantern on it
        x = s * 10.4
        for za, zb, w, d, key in ((FOOT, 2.6, 1.75, 2.5, 'k_cokol'), (2.6, 3.0, 1.9, 2.65, 'k_light')):
            box(g, key, x - w, x + w, -HY - d, -HY, za, zb, skip=('+y',) if key != 'k_cokol' else ('+y', '+z'))
        prof = [(x - 1.75, -HY), (x - 1.75, -HY - 2.5), (x + 1.75, -HY - 2.5), (x + 1.75, -HY)]
        for a, b in zip(prof, prof[1:]):
            u = norm2((b[0] - a[0], b[1] - a[1]))
            band(g, rng, lambda t, z, o, a=a, u=u: (a[0] + u[0] * t + u[1] * o, a[1] + u[1] * t - u[0] * o, z), 0, math.dist(a, b))
        lantern(g, x, -HY - 1.35, 3.0)
    for x in (-3.3, 3.3):
        B.arrow_slit(g, rng, OUT, x, 11.0)
    windlass(g, 2.42, -3.4, 2.3, (-1.8, 0.8))
    # the cross gable over the windlass, to the town: slate, a plastered front with one lit window
    W, yf, ze, zr = 3.3, -3.55, 20.0, 24.6
    yb = 2.9
    rect_on(g, 'tynk', (-W, yf), (1, 0), 0, 2 * W, 19.55, ze, 0.0)
    g.poly('tynk', [(-W, yf, ze), (W, yf, ze), (0, yf, zr - 0.2)])
    rect_on(g, 'drewno', (0, yf), (1, 0), -W, W, 19.35, 19.9, 0.12)
    for x in (-1.75, 1.75):
        rect_on(g, 'drewno', (x, yf), (1, 0), -0.2, 0.2, 19.9, ze + (zr - ze) * (1 - 1.95 / W) - 0.1, 0.08)
    window(g, (0, yf), (1, 0), 0, 20.45, 22.3, 1.3, 0.03)
    for s in (-1, 1):
        # the eaves climb along the lean-to, so nothing hangs into the walk below it
        zl, zb = 19.36, 20.58
        ox, oxb = (W * (zr - z) / (zr - ze) for z in (zl, zb))
        kw = dict(bands=4)
        if s < 0:
            roof_plane(g, (-oxb, yb, zb), (-ox, yf - 0.8, zl), (0, yb, zr), (0, yf - 0.8, zr), **kw)
        else:
            roof_plane(g, (ox, yf - 0.8, zl), (oxb, yb, zb), (0, yf - 0.8, zr), (0, yb, zr), **kw)
        q2 = [(s * ox, yf - 0.8, zl - 0.06), (s * oxb, yb, zb - 0.06), (0, yb, zr - 0.06), (0, yf - 0.8, zr - 0.06)]
        g.poly('drewno', q2 if s < 0 else q2[::-1])
        for y, f in ((yf - 0.82, True), (yf - 0.58, False)):
            q3 = [(s * ox, y, zl - 0.35), (0, y, zr - 0.55), (0, y, zr + 0.12), (s * ox, y, zl + 0.12)]
            g.poly('drewno', q3 if (s < 0) == f else q3[::-1])
        g.poly('drewno2', [(-oxb, yb, 20.45), (0, yb, zr - 0.05), (oxb, yb, 20.45)]) if s > 0 else None
    box(g, 'dach', -0.2, 0.2, yf - 0.85, yb + 0.05, zr - 0.1, zr + 0.2)
    marks(g, rng, (-14.62, -5.16, 3.27, 5.16), (-5.6, 6.2), (-13.8, -5.6, 5.4, 12.9))
    plaque(g, 0.0)
    return g


VARIANTS = {'v1': var1, 'v2': var2, 'v3': var3}        # v3 last: it changes kit's tile and Neon


# ---------------------------------------------------------------- export and checks
def section(objs, x, zs):
    """Outermost |y| and mesh at a wall cut x for each z, both sides, by rays (compares the ends with mur v2_a)."""
    from mathutils.bvhtree import BVHTree
    trees = [(o.name.split('_', 1)[1], BVHTree.FromPolygons([tuple(o.matrix_world @ v.co) for v in o.data.vertices], [tuple(p.vertices) for p in o.data.polygons])) for o in objs]
    out = []
    for z in zs:
        for s in (-1, 1):
            hit = min((h for h in ((t.ray_cast(Vector((x, s * 30, z)), Vector((0, -s, 0)))[3], n) for n, t in trees) if h[0]), default=None)
            out.append((z, s, hit and round(s * (30 - hit[0]), 3), hit and hit[1]))
    return out


def export():
    lines = []
    for vn, fn in VARIANTS.items():
        B.reset()
        coll = bpy.data.collections.new('wod')
        bpy.context.scene.collection.children.link(coll)
        g = fn()
        objs = g.build(coll)
        for o in objs:
            bm = bmesh.new()
            bm.from_mesh(o.data)
            bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0005)
            bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=0.0005)
            bmesh.ops.triangulate(bm, faces=bm.faces)
            bm.to_mesh(o.data)
            bm.free()
        for o in bpy.context.scene.objects:
            o.select_set(o in objs)
        bpy.context.view_layer.objects.active = objs[0]
        path = os.path.join(HERE, f'{vn}.glb')
        bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True, export_yup=True, export_apply=True, export_materials='EXPORT')
        tris = sum(len(o.data.polygons) for o in objs)
        ext = [(min(v.co[i] for o in objs for v in o.data.vertices), max(v.co[i] for o in objs for v in o.data.vertices)) for i in range(3)]
        lines.append(f'{vn}: {tris} tris (limit {LIMIT}) meshes {len(objs)} (limit {MESHES}) box ' + ' '.join(f'{n} {p:.3f}..{q:.3f}' for n, (p, q) in zip('xyz', ext)))
        lines += [f'    {o.name} {len(o.data.polygons)}' for o in objs]
        assert tris <= LIMIT and len(objs) <= MESHES, lines[-len(objs) - 1]
        # the ends against mur v2_a (its x 8 is this model's 16)
        zs = [2.5 + 0.1 * k for k in range(184)] + [-1.0, -0.4]
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=os.path.join(MUR, 'v2_a.glb'))
        mu = [o for o in bpy.data.objects if o not in before and o.type == 'MESH']
        bpy.context.view_layer.update()
        for s in (-1, 1):
            for dx in (0.2, 0.9, 1.5):
                a, b = section(objs, s * (HX - dx), zs), [(*q[:3], q[3] and q[3].replace('otwor__Slate', 'krata__CorrodedMetal').replace('rock__Basalt', 'fuga__Slate' if vn == 'v3' else 'k_cokol__Slate')) for q in section(mu, s * (8 - dx), zs)]
                bad = [(p, q) for p, q in zip(a, b) if (p[2] is None) != (q[2] is None) or (p[2] is not None and (abs(p[2] - q[2]) > 0.06))]
                tone = [(p, q) for p, q in zip(a, b) if p not in [x for x, _ in bad] and p[3] != q[3]]
                lines.append(f'    end x {s * (HX - dx):+.1f}: {len(bad)} depth, {len(tone)} tone differences of {len(a)} rays' + (f' e.g. {bad[:2]}' if bad else '') + (f' tone {tone[:2]}' if tone else ''))
    print('\n'.join(lines))
    with open(os.path.join(HERE, 'budzet.txt'), 'w') as f:
        f.write('\n'.join(lines) + '\n')


if __name__ == '__main__':
    export()
