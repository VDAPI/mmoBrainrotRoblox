"""Owner 2026-12-08 ("customising the look doesn't work, beards are weird little squares"): the face kit, every beard,
head detail and the face masks modelled on the classic block head (tools/faces/headgeo.py), exported as one GLB for
Import 3D (ReplicatedStorage.Assets.FaceLooks.face_kit, tools/studio/sort_imports.luau) and the piece list that
Data/FaceKitPieces.luau is generated from.

    python tools/faces/face_blend.py --out <dir> [--render ...]     (pip install bpy==5.3.1; see face_blend.py)
    python3 tools/faces/gen_pieces.py                             (Data/FaceKitPieces.luau from face_kit.json)

Writes <dir>/face_kit.glb, tools/faces/face_kit.json (piece -> group, role, anchor) and with --render preview PNGs.
Every piece is named `<group>-<part>`; the markers `face_kit__ref` (1-stud cube at the head's centre), `face_kit__up`
(2 studs up) and `face_kit__fwd` (2 studs forward) give the frame back whatever the import does (Util/MarkerFrame).
Roles (Data/FaceKit.ROLES) colour a piece in the game: hair / hairdark / hairlight follow the hair colour, skin the
head, the rest are fixed (gold, silver, leather, cloth, gem, quill, tip, lens). Anchors move a piece with the face it is
worn on (Data/BodyLooks.faceLayout): "mouth" (moustaches), "eyes" (eyepatch, monocle), "brows" (the brow strip);
"" stays.
"""

import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import headgeo as hg  # noqa: E402
from headgeo import Mesh, R, bezier, lerp, loft, patch, smooth, surface  # noqa: E402

DEG = math.pi / 180

# Face layout of the classic faces on the block head (studs, Blender axes; Data/BodyLooks.faceLayout moves the
# "mouth" / "eyes" / "brows" pieces per face).
EYE_Z = 0.09
EYE_X = 0.21
MOUTH_Z = -0.16
MOUTH_W = 0.17

PIECES = {}  # name -> (Mesh, role, anchor, smooth)


def put(name, mesh, role, anchor="", smooth_shade=True):
    if name in PIECES:
        old = PIECES[name][0]
        old.extend(mesh)
    else:
        PIECES[name] = (mesh, role, anchor, smooth_shade)


def merge(*meshes):
    m = Mesh()
    for x in meshes:
        m.extend(x)
    return m


# ---------------------------------------------------------------------------------------------------------------
# beards


def groove(theta, s, amount, wave=0.055, seed=0.0):
    """Strand grooves running down the beard (1 = full thickness): broad clumps and fine strands, a little
    irregular so they do not read as corrugation."""
    x = theta * R
    wobble = 0.35 * math.sin(s * 5.3 + seed) + 0.2 * math.sin(x * 11.0 + seed * 1.7)
    clumps = 0.5 - 0.5 * math.cos(2 * math.pi * (x / (wave * 2.4) + wobble))
    fine = 0.5 - 0.5 * math.cos(2 * math.pi * (x / (wave * 0.8) + wobble * 1.6 + 0.3 * math.sin(s * 13)))
    return 1.0 - amount * (0.82 * clumps + 0.18 * fine)


def jaw(top_front, top_side, corner, back, bottom_front, bottom_side, t_front, t_side, edge=0.012, band=0.06,
        grooves=0.35, wave=0.055, mouth=None, lip=None, res=(100, 22)):
    """A beard shell over the jaw. Heights are z (studs) on the wall: `top_front` the upper border before the mouth
    corners (|theta| < corner degrees), rising to `top_side` at the sideburns (|theta| >= 72 degrees); `back` the last
    angle (degrees); `bottom_front` / `bottom_side` the arc length where it ends under the chin. `mouth` = (half
    width, z top, z bottom) of a hole for the mouth; `lip` = (half width, z) where the shell rises to meet a moustache
    at the mouth corners."""
    s_top_front = hg.s_of_z(top_front)
    s_top_side = hg.s_of_z(top_side)

    def s_top(deg):
        a = abs(deg)
        if a <= corner:
            base = s_top_front
        elif a >= 72:
            base = s_top_side
        else:
            t = smooth((a - corner) / (72 - corner))
            base = lerp(s_top_front, s_top_side, t)
        if lip:
            # the shell climbs the cheeks beside the mouth to meet the moustache's ends
            hw, z = lip
            c = hw / R / DEG
            k = math.exp(-((a - c) / 7.0) ** 2)
            base = lerp(base, hg.s_of_z(z), k)
        return base

    def s_bottom(deg):
        t = smooth((abs(deg) - 20) / (back - 20))
        return lerp(bottom_front, bottom_side, t)

    def thickness(th, s):
        deg = th / DEG
        _, zz, _, _ = hg.profile(s)
        # the back border: the sideburn's back edge leans forward at the top and rounds off under the jaw
        lim = back - 10 * smooth((zz - (top_side - 0.25)) / 0.25) - 14 * smooth((-0.32 - zz) / 0.25)
        d = min(s - s_top(deg), s_bottom(deg) - s, (lim - abs(deg)) * DEG * R)
        if mouth:
            hw, zt, zb = mouth
            _, z, _, _ = hg.profile(s)
            ex = (th * R) / hw
            ez = (z - (zt + zb) / 2) / ((zt - zb) / 2)
            d = min(d, (math.sqrt(ex * ex + ez * ez) - 1.0) * min(hw, (zt - zb) / 2))
        if d < 0:
            return None
        front = smooth(1 - abs(deg) / 75)
        tmax = lerp(t_side, t_front, front)
        # thicker lower down (the chin), thinner up the sideburns
        _, z, _, _ = hg.profile(s)
        tmax *= lerp(0.55, 1.0, smooth((top_side - z) / 0.45))
        t = edge + (tmax - edge) * smooth(d / band)
        return t * groove(th, s, grooves, wave)

    th = (back + 2) * DEG
    s0 = hg.s_of_z(max(top_side, top_front)) - 0.02
    s1 = max(bottom_front, bottom_side) + 0.02
    return patch(-th, th, s0, s1, res[0], res[1], lambda a, s: max(0.0, thickness(a, s) or 0.0),
                 interval=lambda a: hg.column_span(a, s0, s1, lambda a2, s2: thickness(a2, s2) is not None))


def lock(top, bottom, width, depth, bend=(0.0, 0.06), lobes=5, lobe_depth=0.16, ring=12, n=14, tip=0.2,
         curl=0.0, twist=0.0):
    """A hanging clump of beard from `top` to `bottom` (points), bulging forward by bend[1], sideways by bend[0],
    tapering to `tip` of its width with a rounded end; `curl` turns the end forward."""
    x0, y0, z0 = top
    x1, y1, z1 = bottom
    p1 = (lerp(x0, x1, 0.3) + bend[0], lerp(y0, y1, 0.3) + bend[1], lerp(z0, z1, 0.3))
    p2 = (lerp(x0, x1, 0.72) + bend[0] * 0.5, lerp(y0, y1, 0.72) + bend[1] * 0.55 + curl * 0.5, lerp(z0, z1, 0.72))
    end = (x1, y1 + curl, z1 + curl * 0.4)
    path = bezier(top, p1, p2, end, n)

    def w(t):
        body = lerp(1.0, tip, smooth(t) ** 1.1) * (0.9 + 0.1 * math.sin(math.pi * min(1, t * 1.8)))
        return width * body * (math.sqrt(max(0.0, 1 - ((t - 0.9) / 0.1) ** 2)) if t > 0.9 else 1.0)

    def d(t):
        body = lerp(1.0, tip * 1.3, smooth(t))
        return depth * body * (math.sqrt(max(0.0, 1 - ((t - 0.9) / 0.1) ** 2)) if t > 0.9 else depth * body)

    return loft(path, w, d, ring=ring, lobes=lobes, lobe_depth=lobe_depth, twist=twist, shape=2.0)


def moustache(width, height, thick, droop=0.03, z=None, tips=0.0, curl=0.0, gap=0.006, lobes=4, n=20, ring=12,
              spread=1.0, lift=0.004, strands=3):
    """Two halves on the upper lip from the middle out to `width` studs: `height` half-height, `thick` half-depth out
    of the face (they lie flat on it); `droop` lowers the ends, `tips` = their width at the end (part of `height`),
    `curl` (handlebar) rolls them up and out. Owner's review 2026-12-08 ("cartoonish": a roll with the mouth line as a
    dark outline under it): each half is `strands` combed strands, a little apart in length and droop, and it sits low
    enough to cover the mouth line (the lower lip shows under it)."""
    z = MOUTH_Z + 0.035 if z is None else z
    if strands <= 1:
        rows = [(0.0, 1.0, 1.0, 1.0, 0.0)]
    else:
        # (z offset in half-heights, length, droop, height, lift) from the top strand down
        rows = [(0.42, 0.9, 0.8, 0.64, 0.0), (0.0, 1.0, 1.0, 0.68, 0.006), (-0.4, 0.86, 1.18, 0.6, 0.002)]
    out = Mesh()
    for side in (-1, 1):
        for dz, ln, dr, hh, up in rows:
            pts, ups = [], []
            for i in range(n):
                t = i / (n - 1)
                x = side * (gap + (width * ln - gap) * t * spread)
                th = math.asin(max(-0.99, min(0.99, x / R)))
                zz = z + dz * height - droop * dr * smooth(t) ** 1.2
                s = hg.s_of_z(zz)
                off = lift + up + thick * 0.6 * (1 - 0.3 * t)
                p, nrm = surface(th, s, off)
                if curl and t > 0.6:
                    k = (t - 0.6) / 0.4
                    a = k * math.pi * 1.15
                    p = (p[0] + side * curl * 0.12 * math.sin(a), p[1] + nrm[1] * curl * 0.35 * math.sin(a) ** 2,
                         p[2] + curl * (1 - math.cos(a)) * 0.5)
                pts.append(p)
                ups.append((math.sin(th), math.cos(th), 0.0))
            tip = tips if tips else 0.3

            def w(t, hh=hh, tip=tip):
                # fullest a third of the way out, tapering to the tip
                k = lerp(0.8, 1.0, smooth(t / 0.3)) if t < 0.3 else lerp(1.0, tip, smooth((t - 0.3) / 0.7))
                return height * hh * k

            def d(t):
                return thick * lerp(1.0, 0.55, smooth(t))

            out.extend(loft_up(pts, w, d, ups, ring=ring, lobes=min(lobes, 2) if strands > 1 else lobes,
                               lobe_depth=0.12))
    return out


def loft_up(path, width, depth, ups, ring=12, lobes=0, lobe_depth=0.0, shape=2.0, twist=0.0):
    """loft() with one `up` per point (the section's depth points along it)."""
    m = Mesh()
    n = len(path)
    rings = []
    for k, c in enumerate(path):
        t = k / (n - 1)
        w = width(t) if callable(width) else width
        d = depth(t) if callable(depth) else depth
        tan = hg._frame(path, k)
        side = hg._norm(hg._cross(tan, ups[k]))
        fwd = hg._norm(hg._cross(side, tan))
        ids = []
        for r in range(ring):
            phi = 2 * math.pi * r / ring + twist * t * 2 * math.pi
            cx, cy = math.cos(phi), math.sin(phi)
            ex = math.copysign(abs(cx) ** (2 / shape), cx)
            ey = math.copysign(abs(cy) ** (2 / shape), cy)
            bump = 1.0 + (lobe_depth * math.cos(lobes * phi) if lobes else 0.0)
            x, y = ex * w * bump, ey * d * bump
            ids.append(m.add((c[0] + side[0] * x + fwd[0] * y, c[1] + side[1] * x + fwd[1] * y,
                              c[2] + side[2] * x + fwd[2] * y)))
        rings.append(ids)
    # faces look out of the tube, as in hg.loft
    for k in range(n - 1):
        a, b = rings[k], rings[k + 1]
        for r in range(ring):
            r2 = (r + 1) % ring
            m.face(a[r], b[r], b[r2], a[r2])
    for end, ids, flip in ((path[0], rings[0], True), (path[-1], rings[-1], False)):
        c = m.add(end)
        for r in range(ring):
            a, b = ids[r], ids[(r + 1) % ring]
            m.face(*((a, b, c) if flip else (b, a, c)))
    return m


def braid(top, bottom, width, n_cross=7, strand=0.032, bend=0.05, n=44, ring=7):
    """A three-strand plait from `top` to `bottom`, `width` studs wide, crossing n_cross times."""
    out = Mesh()
    x0, y0, z0 = top
    x1, y1, z1 = bottom
    for i in range(3):
        ph = 2 * math.pi * i / 3
        pts = []
        for k in range(n):
            t = k / (n - 1)
            a = t * n_cross * math.pi + ph
            taper = lerp(1.0, 0.7, t)
            cx = lerp(x0, x1, t) + math.sin(a) * width * 0.5 * taper
            cy = lerp(y0, y1, t) + bend * math.sin(math.pi * t) + math.sin(2 * a) * width * 0.22 * taper
            cz = lerp(z0, z1, t)
            pts.append((cx, cy, cz))

        def w(t, i=i):
            return strand * lerp(1.0, 0.75, t)

        out.extend(loft(pts, w, w, ring=ring, lobes=0))
    return out


def ring_band(center, radius, half_h, thick, axis_tilt=0.0, n=64, ring=8, shape=4.0, z_of=None, z_xy=None):
    """A band round the head: a horizontal ring of `radius` at height center (or z_of(x) per point)."""
    pts = []
    ups = []
    for k in range(n + 1):
        a = 2 * math.pi * k / n
        x, y = radius * math.sin(a), radius * math.cos(a)
        z = z_xy(x, y) if z_xy else z_of(x) if z_of else center
        pts.append((x, y, z))
        ups.append((math.sin(a), math.cos(a), 0.0))
    m = loft_up(pts, half_h, thick, ups, ring=ring, shape=shape)
    return m


def torus(center, normal, radius, tube, n=24, ring=8):
    """A ring of `radius` around `normal` through `center`."""
    nx, ny, nz = hg._norm(normal)
    helper = (0, 0, 1) if abs(nz) < 0.9 else (1, 0, 0)
    u = hg._norm(hg._cross(normal, helper))
    v = hg._norm(hg._cross((nx, ny, nz), u))
    pts = []
    for k in range(n + 1):
        a = 2 * math.pi * k / n
        pts.append(tuple(center[i] + (u[i] * math.cos(a) + v[i] * math.sin(a)) * radius for i in range(3)))
    return loft(pts, tube, tube, ring=ring, up=(nx, ny, nz), cap0=False, cap1=False)


def blob(center, size, ring=12, rows=8):
    """An ellipsoid."""
    m = Mesh()
    cx, cy, cz = center
    sx, sy, sz = size
    rows_ids = []
    for j in range(1, rows):
        b = math.pi * j / rows
        ids = []
        for i in range(ring):
            a = 2 * math.pi * i / ring
            ids.append(m.add((cx + sx * math.sin(b) * math.cos(a), cy + sy * math.sin(b) * math.sin(a),
                              cz + sz * math.cos(b))))
        rows_ids.append(ids)
    top = m.add((cx, cy, cz + sz))
    bot = m.add((cx, cy, cz - sz))
    for i in range(ring):
        i2 = (i + 1) % ring
        m.face(top, rows_ids[0][i], rows_ids[0][i2])
        m.face(bot, rows_ids[-1][i2], rows_ids[-1][i])
    for j in range(len(rows_ids) - 1):
        a, b = rows_ids[j], rows_ids[j + 1]
        for i in range(ring):
            i2 = (i + 1) % ring
            m.face(a[i], b[i], b[i2], a[i2])
    return m


def chin_point(z=-0.47, off=0.0):
    """The front of the chin (on the bottom fillet) at height z."""
    p, _ = surface(0.0, hg.s_of_z(z), off)
    return p


def locks_fan(count, spread, top_z, length, width, depth, forward=0.08, seed=1, lobes=5, tip=0.22, curl=0.0,
              jitter=0.25, sides_short=0.35, inward=0.55, drop=0.0):
    """`count` locks side by side across the chin (spread = half width in studs) hanging `length` studs below the
    head, the middle ones longest; `inward` gathers the ends towards the middle."""
    rnd = random.Random(seed)
    out = Mesh()
    for i in range(count):
        u = (i / (count - 1)) * 2 - 1 if count > 1 else 0.0
        u += (rnd.random() - 0.5) * 0.12
        x = u * spread
        th = math.asin(max(-0.95, min(0.95, x / R)))
        # start inside the shell on the chin
        st, _ = surface(th, hg.s_of_z(top_z - drop * u * u), -0.025)
        long = length * (1 - sides_short * u * u) * (1 + jitter * (rnd.random() - 0.5))
        end = (x * inward + (rnd.random() - 0.5) * 0.03, st[1] + forward + 0.02 * (1 - u * u),
               -0.6 - long)
        out.extend(lock(st, end, width * (1 - 0.2 * u * u) * (0.9 + 0.2 * rnd.random()), depth,
                        bend=(x * 0.08, forward * 0.9), lobes=lobes, tip=tip, curl=curl,
                        twist=0.2 * (rnd.random() - 0.5)))
    return out


def strap(top_side, half, bottom_s, back=95, side_deg=88):
    """A chin strap: a band `half` studs wide down each side (at side_deg) and along the jaw under the chin."""
    def thickness(th, s):
        deg = abs(th / DEG)
        _, z, _, _ = hg.profile(s)
        if z > top_side + 0.02 or deg > back + 4:
            return None
        # distance to the band's middle line: vertical at the sides, along the jaw (s = bottom_s) in front
        dv = abs(deg - side_deg) * DEG * R if s < bottom_s else math.hypot(abs(deg - side_deg) * DEG * R,
                                                                            s - bottom_s)
        dh = abs(s - bottom_s) if deg < side_deg else 9
        d = half - min(dv, dh)
        d = min(d, top_side - z)
        if d < 0:
            return None
        t = 0.012 + 0.028 * smooth(d / (half * 0.8))
        return t * groove(th, s, 0.25)

    th = (back + 4) * DEG
    s0, s1 = hg.s_of_z(top_side + 0.02), bottom_s + half + 0.02
    return patch(-th, th, s0, s1, 120, 14, lambda a, s: max(0.0, thickness(a, s) or 0.0),
                 interval=lambda a: hg.column_span(a, s0, s1, lambda a2, s2: thickness(a2, s2) is not None))


def full_shell(t_front=0.085, t_side=0.042, top_side=0.13, back=98, grooves=0.35, wave=0.055):
    # the upper border thin and the thickness rising slowly from it, so the cheek line fades into the skin instead of
    # ending in a step (owner's review 2026-12-08: "cartoonish")
    return jaw(top_front=MOUTH_Z - 0.065, top_side=top_side, corner=18, back=back, bottom_front=2.02,
               bottom_side=1.64, t_front=t_front, t_side=t_side, edge=0.004, band=0.1, grooves=grooves, wave=wave,
               lip=(MOUTH_W + 0.02, MOUTH_Z + 0.045))


def build_beards():
    # --- stubble: a thin shadow over the jaw and the upper lip (Data/FaceKit gives it its transparency)
    stub = jaw(top_front=MOUTH_Z - 0.05, top_side=0.12, corner=16, back=98, bottom_front=1.98, bottom_side=1.6,
               t_front=0.005, t_side=0.005, edge=0.004, band=0.03, grooves=0.0, lip=(MOUTH_W + 0.02, MOUTH_Z + 0.02),
               res=(64, 16))
    lip = moustache(MOUTH_W + 0.01, 0.028, 0.006, droop=0.02, lobes=0, tips=0.9, lift=0.002, z=MOUTH_Z + 0.05,
                   strands=1)
    put("beard_stubble-shadow", merge(stub, lip), "hairdark")

    # --- chin strap: a narrow strap along the jaw line from ear to ear, under the chin
    put("beard_chinstrap-strap", strap(0.11, 0.048, 1.47), "hair")

    # --- moustache (plain chevron)
    put("beard_moustache-main", moustache(MOUTH_W + 0.02, 0.048, 0.03, droop=0.055), "hair", "mouth")

    # --- handlebar: a thick moustache, ends rolled up
    put("beard_handlebar-main", moustache(MOUTH_W + 0.06, 0.046, 0.034, droop=0.0, curl=0.1, tips=0.35),
        "hair", "mouth")

    # --- goatee: moustache + a short pointed chin tuft
    put("beard_goatee-moustache", moustache(MOUTH_W, 0.042, 0.028, droop=0.06), "hair", "mouth")
    gpatch = jaw(top_front=MOUTH_Z - 0.065, top_side=-0.5, corner=14, back=26, bottom_front=1.92, bottom_side=1.55,
                 t_front=0.05, t_side=0.03, edge=0.014, band=0.05, grooves=0.4, res=(30, 16))
    tuft = lock(chin_point(-0.42, -0.03), (0.0, 0.66, -0.8), 0.11, 0.07, bend=(0, 0.07), lobes=4, tip=0.15)
    put("beard_goatee-main", merge(gpatch, tuft), "hair")

    # --- short beard: full cover, trimmed
    put("beard_short-main", full_shell(t_front=0.065, t_side=0.032), "hair")
    put("beard_short-moustache", moustache(MOUTH_W + 0.015, 0.048, 0.03, droop=0.05), "hair", "mouth")
    put("beard_short-chin", locks_fan(5, 0.22, -0.46, 0.07, 0.11, 0.07, forward=0.09, seed=3, tip=0.45,
                                      sides_short=0.2), "hairdark")

    # --- full beard
    put("beard_full-main", full_shell(), "hair")
    put("beard_full-moustache", moustache(MOUTH_W + 0.03, 0.052, 0.034, droop=0.06), "hair", "mouth")
    put("beard_full-locks", locks_fan(9, 0.36, -0.43, 0.2, 0.12, 0.085, forward=0.11, seed=5, tip=0.3), "hair")
    put("beard_full-shade", locks_fan(7, 0.3, -0.5, 0.14, 0.11, 0.07, forward=0.1, seed=6, tip=0.45),
        "hairdark")

    # --- long beard: to the chest
    put("beard_long-main", full_shell(), "hair")
    put("beard_long-moustache", moustache(MOUTH_W + 0.035, 0.052, 0.034, droop=0.09), "hair", "mouth")
    put("beard_long-locks", locks_fan(9, 0.34, -0.43, 0.6, 0.13, 0.085, forward=0.13, seed=8, tip=0.16,
                                     sides_short=0.55), "hair")
    put("beard_long-shade", locks_fan(7, 0.28, -0.5, 0.42, 0.11, 0.07, forward=0.11, seed=9, tip=0.3,
                                     sides_short=0.5), "hairdark")

    # --- forked: a full beard split into two points
    put("beard_forked-main", full_shell(t_front=0.08, t_side=0.04), "hair")
    put("beard_forked-moustache", moustache(MOUTH_W + 0.03, 0.05, 0.032, droop=0.07), "hair", "mouth")
    forks = Mesh()
    for side in (-1, 1):
        for dx, ln, w in ((0.0, 0.4, 0.11), (0.07, 0.33, 0.085), (-0.06, 0.31, 0.08), (0.13, 0.22, 0.07)):
            x = side * (0.12 + dx)
            th = math.asin(x / R)
            st, _ = surface(th, hg.s_of_z(-0.44), -0.025)
            forks.extend(lock(st, (side * (0.2 + dx * 0.4), 0.75, -0.6 - ln), w, 0.065, bend=(side * 0.05, 0.12),
                              lobes=4, tip=0.12))
    put("beard_forked-forks", forks, "hair")
    put("beard_forked-shade", locks_fan(5, 0.22, -0.5, 0.12, 0.1, 0.065, forward=0.1, seed=12, tip=0.45),
        "hairdark")

    # --- braided: a full beard gathered into one braid
    put("beard_braided-main", full_shell(t_front=0.08, t_side=0.04), "hair")
    put("beard_braided-moustache", moustache(MOUTH_W + 0.03, 0.05, 0.032, droop=0.07), "hair", "mouth")
    gather = locks_fan(7, 0.27, -0.43, 0.14, 0.13, 0.09, forward=0.12, seed=14, tip=0.4, sides_short=0.1,
                       inward=0.2)
    put("beard_braided-gather", merge(gather, braid((0, 0.71, -0.7), (0, 0.73, -1.08), 0.12, n_cross=6,
                                                     strand=0.034)), "hair")
    put("beard_braided-tie", merge(torus((0, 0.725, -1.03), (0, 0, 1), 0.048, 0.016),
                                   torus((0, 0.712, -0.74), (0, 0, 1), 0.062, 0.017)), "gold")
    put("beard_braided-tassel", lock((0, 0.725, -1.05), (0, 0.735, -1.17), 0.05, 0.045, bend=(0, 0.01), lobes=6,
                                     tip=0.7), "hairdark")

    # --- twin braids
    put("beard_twinbraids-main", full_shell(t_front=0.075, t_side=0.04), "hair")
    put("beard_twinbraids-moustache", moustache(MOUTH_W + 0.03, 0.05, 0.032, droop=0.07), "hair", "mouth")
    twins, ties, tassels = Mesh(), Mesh(), Mesh()
    for side in (-1, 1):
        for dx in (-0.06, 0.0, 0.06):
            x = side * 0.15 + dx
            st, _ = surface(math.asin(x / R), hg.s_of_z(-0.43), -0.025)
            twins.extend(lock(st, (side * 0.16, 0.71, -0.72), 0.1, 0.075, bend=(0, 0.08), lobes=4, tip=0.6))
        twins.extend(braid((side * 0.16, 0.71, -0.7), (side * 0.17, 0.72, -1.04), 0.1, n_cross=6, strand=0.029))
        ties.extend(torus((side * 0.17, 0.72, -0.99), (0, 0, 1), 0.042, 0.014))
        tassels.extend(lock((side * 0.17, 0.72, -1.01), (side * 0.17, 0.73, -1.13), 0.042, 0.04, bend=(0, 0.01),
                            lobes=6, tip=0.7))
    put("beard_twinbraids-braids", twins, "hair")
    put("beard_twinbraids-ties", ties, "silver")
    put("beard_twinbraids-tassels", tassels, "hairdark")

    # --- mutton chops: thick sideburns down to the jaw, joined by the moustache, the chin shaved
    chops = Mesh()
    for side in (-1, 1):
        def thick(th, s, side=side):
            deg = th / DEG * side
            _, z, _, _ = hg.profile(s)
            # the front edge: narrow sideburns at the top, widening down the cheek to the moustache's end
            front_lim = lerp(70, 26, smooth((0.14 - z) / 0.27))
            if deg < front_lim or deg > 98 or z > 0.14 or s > 1.66:
                return None
            # the lower front edge sweeps from the moustache's end down to the jaw corner
            line = lerp(MOUTH_Z + 0.02, -0.44, smooth((deg - 26) / 44))
            if z < line and deg < 70:
                return None
            lim = 98 - 10 * smooth((z + 0.1) / 0.25)
            d = min((deg - front_lim) * DEG * R, (lim - deg) * DEG * R, 0.14 - z, 1.66 - s,
                    (z - line) if deg < 70 else 1.0)
            if d < 0:
                return None
            t = 0.014 + 0.055 * smooth(d / 0.06)
            return t * groove(th, s, 0.3)
        lo, hi = (22 * DEG, 100 * DEG) if side > 0 else (-100 * DEG, -22 * DEG)
        s0, s1 = hg.s_of_z(0.16), 1.7
        chops.extend(patch(lo, hi, s0, s1, 50, 22, lambda a, s, f=thick: max(0.0, f(a, s) or 0.0),
                           interval=lambda a, f=thick: hg.column_span(a, s0, s1, lambda a2, s2: f(a2, s2) is not None)))
    put("beard_muttonchops-main", chops, "hair")
    put("beard_muttonchops-moustache", moustache(MOUTH_W + 0.1, 0.05, 0.032, droop=0.09), "hair", "mouth")

    # --- new 2026-12-08: van dyke (moustache + pointed chin, apart)
    put("beard_vandyke-moustache", moustache(MOUTH_W + 0.02, 0.04, 0.028, droop=0.0, curl=0.06, tips=0.35),
        "hair", "mouth")
    vd = jaw(top_front=MOUTH_Z - 0.065, top_side=-0.5, corner=10, back=18, bottom_front=1.9, bottom_side=1.5,
             t_front=0.045, t_side=0.03, edge=0.012, band=0.04, grooves=0.35, res=(24, 14))
    vpoint = lock(chin_point(-0.4, -0.03), (0.0, 0.67, -0.88), 0.1, 0.065, bend=(0, 0.08), lobes=4, tip=0.08)
    put("beard_vandyke-main", merge(vd, vpoint), "hair")

    # --- new 2026-12-08: bushy (a wide wild full beard)
    put("beard_bushy-main", full_shell(t_front=0.11, t_side=0.07, top_side=0.16, back=100, grooves=0.45,
                                       wave=0.07), "hair")
    put("beard_bushy-moustache", moustache(MOUTH_W + 0.06, 0.058, 0.04, droop=0.1, lobes=5), "hair", "mouth")
    put("beard_bushy-locks", locks_fan(11, 0.46, -0.38, 0.28, 0.14, 0.1, forward=0.15, seed=30, tip=0.32,
                                      jitter=0.4, sides_short=0.45, drop=0.15), "hair")
    put("beard_bushy-shade", locks_fan(9, 0.4, -0.46, 0.2, 0.12, 0.08, forward=0.11, seed=31, tip=0.45,
                                      jitter=0.4), "hairdark")

    # --- new 2026-12-08: sage (a very long beard to the belt, mages and hermits)
    put("beard_sage-main", full_shell(), "hair")
    put("beard_sage-moustache", moustache(MOUTH_W + 0.05, 0.05, 0.032, droop=0.16, tips=0.25), "hair", "mouth")
    put("beard_sage-locks", locks_fan(9, 0.32, -0.43, 1.05, 0.13, 0.085, forward=0.16, seed=40, tip=0.1,
                                     sides_short=0.6, jitter=0.15), "hair")
    put("beard_sage-shade", locks_fan(7, 0.26, -0.5, 0.8, 0.11, 0.07, forward=0.12, seed=41, tip=0.25,
                                     sides_short=0.55, jitter=0.15), "hairdark")


# ---------------------------------------------------------------------------------------------------------------
# head details (Data/ClassLooks.DETAILS)


def build_details():
    # Owner 2026-12-12 ("the details look weak"): every detail made bolder and richer, to read at the game's
    # camera distance: thicker bands, metal fittings, bigger stones.

    # headband: a broad cloth band round the forehead with a gold plaque and studs in front, knotted at the back
    # with two long tails
    band = ring_band(0.2, R + 0.016, 0.075, 0.03, n=96, shape=5.0)
    knot = merge(blob((0.0, -0.645, 0.2), (0.075, 0.05, 0.065)), blob((-0.07, -0.632, 0.19), (0.05, 0.042, 0.05)),
                 blob((0.07, -0.632, 0.19), (0.05, 0.042, 0.05)))
    tails = Mesh()
    for side in (-1, 1):
        path = bezier((side * 0.04, -0.65, 0.17), (side * 0.09, -0.72, 0.04), (side * 0.13, -0.73, -0.12),
                      (side * 0.17, -0.7, -0.3), 18)
        tails.extend(loft(path, lambda t: 0.055 * lerp(1, 0.7, t), 0.01, ring=8, up=(0, -1, 0), shape=4.0))
    put("detail_headband-band", band, "cloth")
    put("detail_headband-knot", merge(knot, tails), "cloth")
    studs = Mesh()
    # the plaque: a lozenge of gold over the brow, set with a stud
    pc, pn = surface(0.0, hg.s_of_z(0.2), 0.048)
    plaque = Mesh()
    ids = []
    for i in range(4):
        ang = math.pi / 2 * i
        ids.append(plaque.add((pc[0] + 0.07 * math.cos(ang), pc[1] - 0.012, pc[2] + 0.065 * math.sin(ang))))
    for i in range(4):
        ang = math.pi / 2 * i
        ids.append(plaque.add((pc[0] + 0.055 * math.cos(ang), pc[1] + 0.016, pc[2] + 0.05 * math.sin(ang))))
    for i in range(4):
        i2 = (i + 1) % 4
        plaque.face(ids[i], ids[i2], ids[4 + i2], ids[4 + i])
    plaque.face(ids[7], ids[6], ids[5], ids[4])
    plaque.face(ids[0], ids[1], ids[2], ids[3])
    studs.extend(plaque)
    studs.extend(blob((pc[0], pc[1] + 0.024, pc[2]), (0.022, 0.016, 0.022)))
    for k in (-3, -2, -1, 1, 2, 3):
        th = k * 0.32
        sp, _ = surface(th, hg.s_of_z(0.2), 0.05)
        studs.extend(blob(sp, (0.02, 0.02, 0.02), ring=10, rows=6))
    put("detail_headband-studs", studs, "gold", "", False)

    # circlet: a broad gold ring over the brow rising to a point in front, a big set stone with its bezel, two
    # small stones at the temples and scrolls between
    ring = ring_band(0.255, R + 0.012, 0.036, 0.024, n=96, shape=2.6,
                     z_xy=lambda x, y: 0.255 + (0.07 * max(0.0, 1 - abs(x) / 0.2) ** 1.6 if y > 0 else 0.0))
    mount = torus((0.0, R + 0.03, 0.31), (0, 1, 0), 0.06, 0.013, n=24)
    scrolls = Mesh()
    for side in (-1, 1):
        pts = []
        for i in range(14):
            t = i / 13
            x = side * (0.07 + 0.2 * t)
            th = math.asin(min(0.99, x / R))
            p, _ = surface(th, hg.s_of_z(0.275 + 0.05 * math.sin(math.pi * t) - 0.02 * t), 0.02)
            pts.append(p)
        scrolls.extend(loft(pts, lambda t: 0.018 * lerp(1, 0.45, t), 0.012, ring=8, up=(0, 1, 0)))
        sp, sn = surface(math.asin(side * 0.42 / R), hg.s_of_z(0.255), 0.022)
        scrolls.extend(torus(sp, sn, 0.034, 0.01, n=20))
    put("detail_circlet-ring", merge(ring, mount, scrolls), "gold")

    def cut_stone(c, rx, rz, depth, n=8):
        gem = Mesh()
        top_ids = []
        for i in range(n):
            ang = 2 * math.pi * i / n
            top_ids.append(gem.add((c[0] + rx * math.cos(ang), c[1] + depth * 0.4, c[2] + rz * math.sin(ang))))
        front = gem.add((c[0], c[1] + depth, c[2]))
        back = gem.add((c[0], c[1] - depth * 0.3, c[2]))
        for i in range(n):
            i2 = (i + 1) % n
            gem.face(top_ids[i2], top_ids[i], front)
            gem.face(top_ids[i], top_ids[i2], back)
        return gem

    stones = cut_stone((0.0, R + 0.03, 0.31), 0.05, 0.06, 0.04)
    for side in (-1, 1):
        sp, sn = surface(math.asin(side * 0.42 / R), hg.s_of_z(0.255), 0.03)
        stones.extend(cut_stone((sp[0], sp[1], sp[2]), 0.026, 0.026, 0.02, n=6))
    put("detail_circlet-gem", stones, "gem", "", False)

    # earrings: a stud, a broad hoop and a dangling stone in a cup on each side
    metal = Mesh()
    gems = Mesh()
    for side in (-1, 1):
        metal.extend(blob((side * 0.6, 0.0, -0.02), (0.03, 0.03, 0.03)))
        metal.extend(torus((side * 0.626, 0.0, -0.11), (1, 0, 0), 0.09, 0.019, n=32))
        metal.extend(torus((side * 0.626, 0.0, -0.215), (1, 0, 0), 0.022, 0.009, n=16))
        gems.extend(blob((side * 0.626, 0.0, -0.265), (0.032, 0.032, 0.048), ring=8, rows=6))
    put("detail_earrings-gold", metal, "gold")
    put("detail_earrings-gem", gems, "gem", "", False)

    # eyepatch over the right eye (the viewer's left), its strap round the head
    ex = EYE_X
    eth = math.asin(ex / R)

    def patch_t(th, s):
        _, z, _, _ = hg.profile(s)
        u = (th - eth) * R / 0.14
        v = (z - (EYE_Z + 0.005)) / 0.115
        r = u * u + v * v
        if r > 1:
            return None
        return 0.016 + 0.016 * (1 - r) + 0.008 * smooth((r - 0.75) / 0.25)

    s0, s1 = hg.s_of_z(EYE_Z + 0.14), hg.s_of_z(EYE_Z - 0.14)
    ep = patch(eth - 0.3, eth + 0.3, s0, s1, 40, 24, lambda a, s: max(0.0, patch_t(a, s) or 0.0), lift=0.004,
               interval=lambda a: hg.column_span(a, s0, s1, lambda a2, s2: patch_t(a2, s2) is not None))
    put("detail_eyepatch-patch", ep, "leather", "eyes")
    k_tilt = -0.28
    z_at = EYE_Z + 0.05 - k_tilt * ex
    strap_ring = ring_band(0.0, R + 0.01, 0.024, 0.012, n=96, shape=3.0, z_of=lambda x: z_at + k_tilt * x)
    put("detail_eyepatch-strap", strap_ring, "leather", "eyes")
    # metal studs round the patch's edge
    rivets = Mesh()
    for i in range(8):
        ang = 2 * math.pi * i / 8 + 0.2
        th = eth + math.cos(ang) * 0.118 / R
        z = EYE_Z + 0.005 + math.sin(ang) * 0.098
        rp, _ = surface(th, hg.s_of_z(z), 0.03)
        rivets.extend(blob(rp, (0.014, 0.014, 0.014), ring=8, rows=5))
    put("detail_eyepatch-studs", rivets, "silver", "eyes", False)

    # feather: tucked over the right ear, sweeping up and back
    base = (0.6, -0.12, 0.2)
    path = bezier(base, (0.67, -0.2, 0.44), (0.7, -0.36, 0.7), (0.68, -0.56, 0.84), 22)
    quill = loft(path, lambda t: 0.011 * lerp(1, 0.4, t), 0.011, ring=8, up=(1, 0, 0))
    vane_path = path[3:]

    def vane_w(t):
        return 0.12 * math.sin(math.pi * min(1.0, t * 1.12)) ** 0.7 * (1 - 0.12 * (t > 0.5))

    vane = loft(vane_path, vane_w, 0.006, ring=12, up=(1, 0, 0), lobes=9, lobe_depth=0.12)
    tip_path = vane_path[int(len(vane_path) * 0.68):]
    tip = loft(tip_path, lambda t: 0.1 * (1 - t) ** 0.8 + 0.004, 0.009, ring=12, up=(1, 0, 0), lobes=7,
               lobe_depth=0.15)
    # a second, shorter feather beside it, and a gold clasp holding both
    path2 = bezier((0.6, -0.1, 0.2), (0.68, -0.12, 0.4), (0.74, -0.2, 0.56), (0.76, -0.33, 0.66), 18)
    quill2 = loft(path2, lambda t: 0.009 * lerp(1, 0.4, t), 0.009, ring=8, up=(1, 0, 0))
    vane2 = loft(path2[3:], lambda t: 0.085 * math.sin(math.pi * min(1.0, t * 1.1)) ** 0.7, 0.006, ring=12,
                 up=(1, 0, 0), lobes=7, lobe_depth=0.12)
    put("detail_feather-quill", merge(quill, vane, quill2, vane2), "quill")
    put("detail_feather-tip", tip, "tip")
    clasp = merge(torus((0.605, -0.11, 0.22), (0, 0, 1), 0.04, 0.016, n=20), blob((0.64, -0.11, 0.2), (0.022, 0.022, 0.03)))
    put("detail_feather-clasp", clasp, "gold")

    # beads: a thin braid in front of each ear with two beads
    strands, gold, silver = Mesh(), Mesh(), Mesh()
    for side in (-1, 1):
        x = side * 0.585
        top = (x, 0.12, 0.08)
        bottom = (x * 1.02, 0.16, -0.36)
        strands.extend(braid(top, bottom, 0.05, n_cross=6, strand=0.019, bend=0.02, n=40, ring=6))
        gold.extend(torus((x * 1.01, 0.137, -0.04), (0, 0, 1), 0.036, 0.018, n=18))
        silver.extend(torus((x * 1.015, 0.148, -0.17), (0, 0, 1), 0.034, 0.017, n=18))
        gold.extend(torus((x * 1.02, 0.158, -0.3), (0, 0, 1), 0.036, 0.018, n=18))
        strands.extend(lock((x * 1.02, 0.16, -0.34), (x * 1.03, 0.165, -0.44), 0.02, 0.018, bend=(0, 0.005),
                            lobes=5, tip=0.6, ring=10))
    put("detail_beads-strands", strands, "hair")
    put("detail_beads-gold", gold, "gold")
    put("detail_beads-silver", silver, "silver")

    # monocle over the left eye (the viewer's right), a chain to the side of the head
    mx = -EYE_X
    mth = math.asin(mx / R)
    mc, mn = surface(mth, hg.s_of_z(EYE_Z), 0.022)
    rim = torus(mc, mn, 0.095, 0.017, n=36)
    lens_m = Mesh()
    # a thin disc in the rim
    u = hg._norm(hg._cross(mn, (0, 0, 1)))
    v = hg._norm(hg._cross(mn, u))
    ids = []
    for i in range(24):
        a = 2 * math.pi * i / 24
        ids.append(lens_m.add(tuple(mc[j] + (u[j] * math.cos(a) + v[j] * math.sin(a)) * 0.09 for j in range(3))))
    cf = lens_m.add(tuple(mc[j] + mn[j] * 0.004 for j in range(3)))
    cb = lens_m.add(tuple(mc[j] - mn[j] * 0.004 for j in range(3)))
    for i in range(24):
        i2 = (i + 1) % 24
        lens_m.face(ids[i], ids[i2], cf)
        lens_m.face(ids[i2], ids[i], cb)
    start = tuple(mc[j] + (u[j] * math.cos(math.radians(200)) + v[j] * math.sin(math.radians(200))) * 0.09
                  for j in range(3))
    sp, _ = surface(math.asin(-0.5 / R), hg.s_of_z(-0.32), 0.012)
    ep2, _ = surface(-math.pi / 2 - 0.1, hg.s_of_z(-0.05), 0.012)
    chain_path = bezier(start, (start[0] - 0.05, start[1] + 0.03, start[2] - 0.2), sp, ep2, 30)
    chain = loft(chain_path, lambda t: 0.009 * (1 + 0.45 * abs(math.sin(t * 46 * math.pi))), 0.009, ring=8,
                 up=(0, 1, 0))
    put("detail_monocle-rim", merge(rim, chain), "gold", "eyes")
    put("detail_monocle-lens", lens_m, "lens", "eyes", False)


# ---------------------------------------------------------------------------------------------------------------
# face masks: the decals of the face (Data/BodyLooks.blockFaces), the paint and the brows sit on these, so the image
# follows the curve of the head instead of floating on a flat sheet before it


FACE_HALF = 0.552  # the face image spans 2 x FACE_HALF studs (0.92 of the head, as the old FaceSheet)
BROW_RECT = (-0.4, 0.4, 0.1, 0.32)  # x0, x1, z0, z1 of the brow image (Util/AvatarBuild moves it per face)


def mask(x0, x1, z0, z1, lift, nx=40, nz=36, front=76.0):
    """A sheet on the front of the head over the rectangle x0..x1, z0..z1 (as seen from the front) with planar UVs
    (u = 0 at the viewer's left, which is +X; v = 0 at the bottom), its border skirted into the head."""
    m = Mesh()
    grid = {}
    for i in range(nx + 1):
        x = lerp(x0, x1, i / nx)
        for j in range(nz + 1):
            z = lerp(z0, z1, j / nz)
            r = hg.radius_at(z)
            if r <= 0 or abs(x) > r * math.sin(front * DEG):
                continue
            th = math.asin(x / r)
            # the lift fades out towards the border so the sheet melts into the head (no step, no seam)
            edge = min(x - x0, x1 - x, z - z0, z1 - z, (r * math.sin(front * DEG) - abs(x)))
            p, n = surface(th, hg.s_of_z(z), lerp(0.0004, lift, smooth(edge / 0.05)))
            grid[(i, j)] = (m.add(p, ((x1 - x) / (x1 - x0), (z - z0) / (z1 - z0))), th, z)
    kept = []
    for i in range(nx):
        for j in range(nz):
            cs = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
            if all(c in grid for c in cs):
                # +x to the right, +z up, the normal out along +Y: winding (i,j) (i+1,j) (i+1,j+1) (i,j+1) faces -Y;
                # reversed it faces out
                m.face(*(grid[c][0] for c in reversed(cs)))
                kept.append(list(reversed(cs)))
    count = {}
    for q in kept:
        for a, b in zip(q, q[1:] + q[:1]):
            key = (min(a, b), max(a, b))
            count[key] = count.get(key, 0) + 1
    # the skirt has its own copies of the border vertices, so its normals do not bend the sheet's shading (a dark
    # crease along the border)
    low, top = {}, {}
    for q in kept:
        for a, b in zip(q, q[1:] + q[:1]):
            if count[(min(a, b), max(a, b))] == 1:
                for c in (a, b):
                    if c not in low:
                        _, th, z = grid[c]
                        p, _ = surface(th, hg.s_of_z(z), -0.01)
                        low[c] = m.add(p, m.uvs[grid[c][0]])
                        top[c] = m.add(m.verts[grid[c][0]], m.uvs[grid[c][0]])
                m.face(top[b], top[a], low[a], low[b])
    return m


def build_masks():
    put("mask_face-skin", mask(-FACE_HALF, FACE_HALF, -FACE_HALF, FACE_HALF, 0.003), "skin")
    x0, x1, z0, z1 = BROW_RECT
    put("mask_brows-skin", mask(x0, x1, z0, z1, 0.005, nx=32, nz=10), "skin", "brows")


def build_all():
    import hair_kit

    build_beards()
    build_details()
    build_masks()
    hair_kit.build_hair()


if __name__ == "__main__":
    build_all()
    print(len(PIECES), "pieces")
