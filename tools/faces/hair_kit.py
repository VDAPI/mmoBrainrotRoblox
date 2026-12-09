"""Owner 2026-12-08 ("the character's look is better but still not it"): the hairstyles of the creator modelled on the
classic block head in the face kit's style, instead of the classic Roblox hair accessories (Stylish Brown Hair, Brown
Scene Hair, Lavender Updo...) whose own textures only reached some colours. Every hairstyle is a group of the face kit
(tools/faces/face_kit.py exports them in face_kit.glb): `hair_<id>-<part>` pieces in the hair colour roles (hair,
hairdark for the under layer, hairlight for a few lit locks), so every hair colour of the creator works on every
hairstyle. hair_shaved ("Łysa głowa") has no pieces: the bare head.

Built from two things: a cap (a shell over the scalp up to the style's hairline, thick on top, thin at its border,
with a skirt into the head) and locks (flattened, tapering tubes) laid over it along the style's flow, or hanging
below the head outside the head and the torso. Pure Python on headgeo's head; face_blend.py makes the meshes.

Blender axes (headgeo): +X the character's right, +Y the face's direction, +Z up; the head centred on the origin, its
top at z = 0.6; the torso's top at z = -0.6 (the block R15: 2 wide, 1 deep).
"""

import math
import random

import headgeo as hg
from headgeo import F, H, R, Mesh, lerp, smooth, surface

DEG = math.pi / 180
TORSO_TOP = -0.6
TORSO_HALF_X = 1.0
TORSO_HALF_Y = 0.5


# ---------------------------------------------------------------------------------------------------------------
# the head's surface from any point


def nearest(p):
    """The head surface's point nearest to p, its outward normal and p's signed distance (negative inside)."""
    x, y, z = p
    rho = math.hypot(x, y)
    th = math.atan2(x, y)
    cr = min(max(rho, 0.0), R - F)
    cz = min(max(z, -(H - F)), H - F)
    dr, dz = rho - cr, z - cz
    d = math.hypot(dr, dz)
    if d > 1e-9:
        nr, nz = dr / d, dz / d
        pr, pz = cr + F * nr, cz + F * nz
        dist = d - F
    else:
        to_wall, to_top = R - rho, H - abs(z)
        if to_wall < to_top:
            nr, nz, pr, pz, dist = 1.0, 0.0, R, z, -to_wall
        else:
            nr, nz, pr, pz, dist = 0.0, math.copysign(1.0, z), rho, math.copysign(H, z), -to_top
    st, ct = math.sin(th), math.cos(th)
    return (pr * st, pr * ct, pz), (nr * st, nr * ct, nz), dist


def theta_s(p):
    """(theta, s) of the surface point nearest to p (headgeo's parameters)."""
    q, n, _ = nearest(p)
    th = math.atan2(q[0], q[1])
    rho = math.hypot(q[0], q[1])
    z = q[2]
    # the arc length from the top centre along the profile
    if z >= H - 1e-6 and rho <= R - F:
        s = rho
    elif z >= H - F and rho >= R - F:
        a = math.atan2(rho - (R - F), z - (H - F))
        s = hg.S_TOP + a * F
    elif abs(z) < H - F:
        s = hg.S_TOPF + (H - F - z)
    elif z <= -(H - F) and rho >= R - F:
        a = math.atan2(-(H - F) - z, rho - (R - F))
        s = hg.S_WALL + a * F
    else:
        s = hg.S_BOTF + (R - F - rho)
    return th, s


def add(a, b, k=1.0):
    return (a[0] + b[0] * k, a[1] + b[1] * k, a[2] + b[2] * k)


def norm(a):
    n = math.sqrt(a[0] ** 2 + a[1] ** 2 + a[2] ** 2) or 1.0
    return (a[0] / n, a[1] / n, a[2] / n)


def mix(a, b, t):
    return (lerp(a[0], b[0], t), lerp(a[1], b[1], t), lerp(a[2], b[2], t))


FACE_EDGE = 60.0  # degrees from the front: the face's edge (the eyes sit at about 20, the cheeks' edge near 50)


def off_face(u, d_far, side, edge=FACE_EDGE):
    """Where a lock of a row that leaves the parting between the front and `d_far` (u = 0..1 its place in the row)
    comes down below the forehead: the row's lower ends spread over edge..d_far on its side, so none hangs over the
    face (the locks still cross the forehead's corners above it, framing the face)."""
    return side * lerp(edge, abs(d_far), u)


# ---------------------------------------------------------------------------------------------------------------
# the hairline and the cap


class Hairline:
    """The lowest z the hair covers at each azimuth (degrees; 0 = the front, 180 = the back), from control points
    (deg, z) spread round the head (mirrored when only 0..180 is given), interpolated smoothly."""

    def __init__(self, points, mirror=True):
        pts = sorted(points)
        if mirror:
            pts = sorted(set(pts + [(-d, z) for d, z in pts if 0 < d < 180]))
        self.pts = pts

    def z(self, deg):
        deg = (deg + 180) % 360 - 180
        pts = self.pts
        ext = [(d - 360, z) for d, z in pts[-2:]] + pts + [(d + 360, z) for d, z in pts[:2]]
        for i in range(1, len(ext) - 2):
            d1, z1 = ext[i]
            d2, z2 = ext[i + 1]
            if d1 <= deg <= d2:
                d0, z0 = ext[i - 1]
                d3, z3 = ext[i + 2]
                t = (deg - d1) / (d2 - d1) if d2 > d1 else 0.0
                # Catmull-Rom on uneven knots, softened towards linear so it never overshoots much
                m1 = (z2 - z0) / (d2 - d0) * (d2 - d1)
                m2 = (z3 - z1) / (d3 - d1) * (d2 - d1)
                t2, t3 = t * t, t * t * t
                cr = (2 * t3 - 3 * t2 + 1) * z1 + (t3 - 2 * t2 + t) * m1 + (-2 * t3 + 3 * t2) * z2 + (t3 - t2) * m2
                lin = lerp(z1, z2, t)
                return lerp(lin, cr, 0.7)
        return pts[0][1]

    def s(self, deg):
        return hg.s_of_z(max(-H + 0.02, min(H, self.z(deg))))


def cap(line, top=0.07, edge=0.012, band=0.1, crown=None, grooves=0.0, wave=0.05, nt=80, ns=24, skirt=0.04,
        lift=0.003, seed=0.0):
    """A shell over the scalp down to `line` (a Hairline): `top` studs thick over most of it, thinning to `edge` over
    `band` studs of arc length before the hairline; `crown(deg, s)` -> extra thickness (volume where the style puts
    it); `grooves` cuts strand grooves running down from the crown. A single vertex at the top centre, a seamless ring
    round the head, a skirt into the head along the hairline."""
    m = Mesh()
    rings = []  # rings[j][i]: vertex of column i at row j (row 0 = nearest the top)
    cols = []
    for i in range(nt):
        deg = -180 + 360 * i / nt
        cols.append((deg * DEG, line.s(deg)))

    def thick(th, s, s_end):
        d = s_end - s
        t = edge + (top - edge) * smooth(d / band)
        if crown:
            t += crown(th / DEG, s) * smooth(d / band)
        if grooves:
            x = th * R
            wob = 0.3 * math.sin(s * 6.1 + seed) + 0.2 * math.sin(th * 7.0 + seed)
            g = 0.5 - 0.5 * math.cos(2 * math.pi * (x / wave + wob))
            t *= 1.0 - grooves * g * smooth(s / 0.25)
        return t

    apex_t = thick(0.0, 0.0, min(c[1] for c in cols))
    apex = m.add((0.0, 0.0, H + lift + apex_t))
    for j in range(1, ns + 1):
        f = j / ns
        row = []
        for th, s_end in cols:
            s = s_end * f
            p, _ = surface(th, s, lift + thick(th, s, s_end))
            row.append(m.add(p))
        rings.append(row)
    # columns run from -180 deg through the front (+Y) towards +X: clockwise from above, so the rows are taken in
    # this order to look out of the head
    for i in range(nt):
        i2 = (i + 1) % nt
        m.face(apex, rings[0][i2], rings[0][i])
    for j in range(ns - 1):
        a, b = rings[j], rings[j + 1]
        for i in range(nt):
            i2 = (i + 1) % nt
            m.face(a[i], a[i2], b[i2], b[i])
    # the skirt: from the border row into the head
    low = []
    for th, s_end in cols:
        p, _ = surface(th, s_end, -skirt)
        low.append(m.add(p))
    last = rings[-1]
    for i in range(nt):
        i2 = (i + 1) % nt
        m.face(last[i], last[i2], low[i2], low[i])
    return m


def cap_thickness_fn(line, top=0.07, edge=0.012, band=0.1, crown=None):
    """The cap's thickness at a point's (theta, s), for laying locks on it (0 outside the cap)."""

    def f(th, s):
        s_end = line.s(th / DEG)
        if s > s_end:
            return 0.0
        d = s_end - s
        t = edge + (top - edge) * smooth(d / band)
        if crown:
            t += crown(th / DEG, s) * smooth(d / band)
        return t

    return f


# ---------------------------------------------------------------------------------------------------------------
# locks


def spline(points, n):
    """A Catmull-Rom curve through `points` (at least 2), n points long."""
    pts = [points[0]] + list(points) + [points[-1]]
    segs = len(points) - 1
    out = []
    for k in range(n):
        u = k / (n - 1) * segs
        i = min(int(u), segs - 1)
        t = u - i
        p0, p1, p2, p3 = pts[i], pts[i + 1], pts[i + 2], pts[i + 3]
        t2, t3 = t * t, t * t * t
        out.append(tuple(0.5 * ((2 * p1[c]) + (-p0[c] + p2[c]) * t + (2 * p0[c] - 5 * p1[c] + 4 * p2[c] - p3[c]) * t2
                                + (-p0[c] + 3 * p1[c] - 3 * p2[c] + p3[c]) * t3) for c in range(3)))
    return out


def keep_out(p, margin=0.03):
    """p pushed out of the torso box (the block body under the head), through its nearest side."""
    x, y, z = p
    top = TORSO_TOP + margin
    hx, hy = TORSO_HALF_X + margin, TORSO_HALF_Y + margin
    if z >= top or abs(x) >= hx or abs(y) >= hy:
        return p
    dz = top - z
    dy = hy - abs(y)
    dx = hx - abs(x)
    m = min(dz, dy, dx)
    if m == dz:
        return (x, y, top)
    if m == dy:
        return (x, math.copysign(hy, y), z)
    return (math.copysign(hx, x), y, z)


def place(points, n, rest, lift, hug):
    """The lock's centre line: a spline through `points`; at each point, where `hug(t)` is 1 it lies on the cap
    (`rest(theta, s)` = the cap's thickness there) `lift(t)` above it, where it is 0 it hangs free (kept `lift` out of
    the head and out of the torso). Returns the points and the up vectors (the side the lock's depth points to)."""
    raw = spline(points, n)
    out, ups = [], []
    for k, p in enumerate(raw):
        t = k / (n - 1)
        if isinstance(hug, tuple):
            # ("z", z_free): on the head above z_free + 0.15, hanging below z_free
            h = smooth((p[2] - hug[1]) / 0.15)
        else:
            h = hug(t) if callable(hug) else hug
        q, nrm, dist = nearest(p)
        th, s = theta_s(p)
        base = rest(th, s) if rest else 0.0
        on = add(q, nrm, base + lift(t))
        if h >= 1:
            pt = on
        else:
            free = p
            if dist < base + lift(t):
                free = add(q, nrm, base + lift(t))
            free = keep_out(free)
            pt = mix(free, on, h)
        # up: the surface normal on the head, outwards from the body's axis below it
        radial = norm((pt[0], pt[1], 0.0)) if math.hypot(pt[0], pt[1]) > 1e-6 else (0.0, -1.0, 0.0)
        up = norm(mix(radial, nrm, h if pt[2] > -0.45 else h * 0.3))
        out.append(pt)
        ups.append(up)
    return out, ups


def lock_mesh(path, ups, width, depth, root=0.55, tip=0.12, belly=0.3, ring=8, lobes=3, lobe_depth=0.14,
              twist=0.0, flat_tip=False):
    """A lock along `path`: its width swells from `root` of `width` to full by `belly` of its length, then tapers to
    `tip`; the depth follows. Ends closed."""
    import face_kit as fk

    def w(t):
        if t < belly:
            k = lerp(root, 1.0, smooth(t / belly))
        else:
            k = lerp(1.0, tip, smooth((t - belly) / (1 - belly)) ** 0.9)
        return width * k

    def d(t):
        k = w(t) / width
        return depth * (k if not flat_tip else max(k, 0.5))

    return fk.loft_up(path, w, d, ups, ring=ring, lobes=lobes, lobe_depth=lobe_depth, shape=2.0, twist=twist)


class Hair:
    """Collects the pieces of one hairstyle: the cap, then locks in layers (roles: hairdark under, hair, hairlight)."""

    def __init__(self, gid, line, top=0.07, edge=0.012, band=0.1, crown=None, seed=1, cap_role="hairdark",
                 grooves=0.18):
        self.gid = gid
        self.line = line
        self.rest = cap_thickness_fn(line, top, edge, band, crown)
        self.parts = {}  # part name -> (Mesh, role)
        self.rnd = random.Random(seed)
        # the cap: darker under loose locks (depth), the hair's own colour under hair pulled tight (no dark patches
        # between the locks gathered to a tie)
        self.add("cap", cap(line, top, edge, band, crown, grooves=grooves, seed=seed), cap_role)

    def add(self, part, mesh, role):
        """Meshes of one part and role go into one piece: `<part>` in the hair colour, `<part>_dark` / `<part>_light`
        in the darker / lighter role (any other role: `<part>_<role>`)."""
        suffix = {"hair": "", "hairdark": "_dark", "hairlight": "_light"}.get(role, f"_{role}")
        key = f"{part}{suffix}"
        if key in self.parts:
            self.parts[key][0].extend(mesh)
        else:
            self.parts[key] = (mesh, role)

    def lock(self, part, points, width, depth, role="hair", n=18, lift=0.012, hug=1.0, **kw):
        # a lighter lock lies a hair over its neighbours, a darker one under them (no patchy overlaps of two colours)
        extra = {"hairlight": 0.013, "hairdark": -0.003}.get(role, 0.0)
        base = lift if callable(lift) else (lambda t, v=lift: v)
        lift_fn = (lambda t: max(0.002, base(t) + extra)) if extra else base
        path, ups = place(points, n, self.rest, lift_fn, hug)
        self.add(part, lock_mesh(path, ups, width, depth, **kw), role)
        return path

    def jitter(self, a):
        return (self.rnd.random() - 0.5) * 2 * a

    def put(self):
        import face_kit as fk

        for part, (mesh, role) in self.parts.items():
            fk.put(f"{self.gid}-{part}", mesh, role)


def on_head(deg, z, off=0.0):
    """The head surface's point at azimuth `deg` and height z (on the wall / fillets), pushed `off` out."""
    p, _ = surface(deg * DEG, hg.s_of_z(max(-H, min(H, z))), off)
    return p


def on_top(x, y, off=0.0):
    """The head surface's point straight above / below (x, y) on the top."""
    q, n, _ = nearest((x, y, H + 1.0))
    return add(q, n, off)


# ---------------------------------------------------------------------------------------------------------------
# the hairstyles (Data/ClassLooks.HAIRS ids; names in Localization: look.hair.<id>)


def top_volume(amount, front_deg=0.0, front_amount=0.0, reach=0.5):
    """Extra thickness on the top of the head (s < reach), more towards `front_deg` by `front_amount`."""

    def crown(deg, s):
        top = amount * (1 - smooth((s - reach * 0.5) / (reach * 0.5)))
        d = (deg - front_deg + 180) % 360 - 180
        front = front_amount * math.exp(-(d / 45) ** 2) * math.exp(-((s - 0.32) / 0.18) ** 2)
        return top + front

    return crown


def short_combed():
    """hair_short "Krótkie zaczesane": short, combed back and over to the right from a parting on the left; volume on
    top, close at the sides and the back."""
    line = Hairline([(0, 0.43), (30, 0.45), (52, 0.42), (75, 0.2), (95, 0.12), (125, -0.14), (155, -0.34),
                     (180, -0.4)])
    h = Hair("hair_short", line, top=0.022, edge=0.01, band=0.08, crown=top_volume(0.035, 15, 0.035), seed=3)
    part_x = -0.16
    # the front: from the hairline right of the parting, up and back over the top, swept to the right
    for i in range(9):
        deg = lerp(-14, 62, i / 8) + h.jitter(3)
        p0 = on_head(deg, line.z(deg) + 0.015)
        x0 = p0[0]
        pts = [p0, (x0 + 0.03, 0.42, 0.66), (x0 * 0.85 + 0.1, 0.05, 0.7), (x0 * 0.7 + 0.16, -0.32, 0.62),
               (x0 * 0.6 + 0.2, -0.58, 0.25 + h.jitter(0.05))]
        role = "hairlight" if i in (3, 6) else "hair"
        h.lock("top", pts, 0.115 + h.jitter(0.01), 0.03, role=role, n=22,
               lift=lambda t: 0.01 + 0.028 * math.sin(math.pi * min(1, t * 1.6)) * (1 - t), lobes=3, root=0.7,
               tip=0.2)
    # left of the parting: over to the left side and back, flat
    for i in range(5):
        y0 = lerp(0.38, 0.0, i / 4)
        pts = [on_top(part_x, y0), (part_x - 0.25, y0 - 0.05, 0.62), (-0.6, y0 - 0.16, 0.42),
               (-0.62, y0 - 0.3, line.z(-90) + 0.04)]
        h.lock("left", pts, 0.1 + h.jitter(0.01), 0.022, n=18, lift=0.008, lobes=3, root=0.6, tip=0.25)
    # the right side: short, from the top's edge down and back to the side hairline
    for i in range(6):
        y0 = lerp(0.3, -0.3, i / 5)
        pts = [on_top(0.46, y0), (0.62, y0 - 0.1, 0.42), (0.62, y0 - 0.2, line.z(90) + 0.03)]
        h.lock("right", pts, 0.1, 0.02, n=14, lift=0.007, lobes=3, root=0.6, tip=0.3)
    # the back: from the crown down to the nape, close to the head
    for i in range(12):
        deg = lerp(112, 248, i / 11) + h.jitter(3)
        p_end = on_head(deg, line.z(deg) + 0.03)
        pts = [on_top(p_end[0] * 0.35, -0.1 + h.jitter(0.04)), on_top(p_end[0] * 0.75, -0.4),
               on_head(deg, 0.3), p_end]
        h.lock("back", pts, 0.11, 0.022, n=18, lift=0.007, lobes=3, root=0.6, tip=0.3)
    return h


STYLES = {
    "hair_short": short_combed,
}


def build_hair(only=None):
    for gid, fn in STYLES.items():
        if only and gid not in only:
            continue
        fn().put()


def ring_point(deg, r, z):
    return (r * math.sin(deg * DEG), r * math.cos(deg * DEG), z)


def flow_down(h, part, deg0, deg1, count, z_end, crown_r=0.12, crown_y=-0.05, width=0.12, depth=0.03, role="hair",
              lights=(), flare=1.06, wave=0.0, sweep=0.0, z_free=-0.42, lift=0.01, tip=0.2, lobes=3, jitter=3.0,
              hang=None, n=26):
    """`count` locks from the crown (a point `crown_r` out from (0, crown_y) towards each lock's azimuth) over the top,
    down the head's wall at azimuths deg0..deg1, to z_end: on the head while above z_free, then hanging (flaring out
    to `flare` of the head's radius, `wave` studs of waves, `sweep` degrees turned towards the back as it falls).
    `hang(deg, p)` may move the last points (over the shoulders, behind the back)."""
    for i in range(count):
        u = i / (count - 1) if count > 1 else 0.5
        deg = lerp(deg0, deg1, u) + h.jitter(jitter)
        c0 = (crown_r * math.sin(deg * DEG), crown_y + crown_r * math.cos(deg * DEG))
        pts = [on_top(c0[0], c0[1]), on_top(0.42 * math.sin(deg * DEG), 0.42 * math.cos(deg * DEG)),
               on_head(deg, 0.42), on_head(deg + sweep * 0.3, 0.1)]
        if z_end < z_free:
            z_mid = max(z_end, -0.35)
            pts.append(on_head(deg + sweep * 0.6, z_mid, 0.01))
            steps = 3
            for k in range(1, steps + 1):
                f = k / steps
                z = lerp(z_mid, z_end, f)
                d = deg + sweep * lerp(0.6, 1.0, f)
                r = R * lerp(1.0, flare, f)
                w = wave * math.sin(f * math.pi * 2.2 + i * 1.7) if wave else 0.0
                q = ring_point(d + w / R / DEG, r, z)
                pts.append(q)
            if hang:
                pts = hang(deg, pts)
        else:
            pts.append(on_head(deg + sweep, z_end))
        role_i = "hairlight" if i in lights else role
        h.lock(part, pts, width + h.jitter(width * 0.08), depth, role=role_i, n=n, lift=lift,
               hug=("z", z_free), lobes=lobes, root=0.6, tip=tip)


def fringe_locks(h, part, x0, x1, count, z_end, top_y=0.05, width=0.1, depth=0.028, lights=(), sweep=0.0,
                 lift=0.014, jitter=0.012):
    """A fringe: locks from the top (around (x, top_y)) forward over the front and down the forehead to z_end
    (varying a little), their tips turned `sweep` studs sideways."""
    for i in range(count):
        u = i / (count - 1) if count > 1 else 0.5
        x = lerp(x0, x1, u) + h.jitter(jitter)
        deg = math.degrees(math.asin(max(-0.95, min(0.95, x / R))))
        zt = z_end + h.jitter(0.025) + 0.03 * (2 * u - 1) ** 2
        pts = [on_top(x * 0.5, top_y), on_top(x * 0.85, 0.38), on_head(deg, 0.5),
               on_head(deg + math.degrees(sweep / R) * 0.5, lerp(0.5, zt, 0.5)),
               on_head(deg + math.degrees(sweep / R), zt)]
        role = "hairlight" if i in lights else "hair"
        h.lock(part, pts, width + h.jitter(0.01), depth, role=role, n=20, lift=lift, lobes=3, root=0.65, tip=0.12)


def fringed():
    """hair_fringe "Krótka grzywka": short, with a fringe brushed forward over the forehead."""
    line = Hairline([(0, 0.47), (35, 0.46), (55, 0.4), (75, 0.2), (95, 0.17), (130, -0.04), (160, -0.24),
                     (180, -0.3)])
    h = Hair("hair_fringe", line, top=0.024, edge=0.01, band=0.08, crown=top_volume(0.04, 0, 0.02), seed=5)
    fringe_locks(h, "fringe", -0.4, 0.42, 9, 0.34, sweep=0.05, lights=(2, 6))
    flow_down(h, "sides", 60, 120, 5, 0.2, crown_y=0.0, width=0.1, depth=0.02, lift=0.007, tip=0.3)
    flow_down(h, "sides", -120, -60, 5, 0.2, crown_y=0.0, width=0.1, depth=0.02, lift=0.007, tip=0.3)
    flow_down(h, "back", 118, 242, 12, -0.26, crown_y=-0.05, width=0.11, depth=0.022, lift=0.007, tip=0.3)
    return h


def tousled():
    """hair_charmer "Rozwiane": medium length, full and windswept, locks every way, the tips flicking out."""
    line = Hairline([(0, 0.44), (35, 0.44), (55, 0.36), (78, 0.08), (100, 0.04), (140, -0.25), (180, -0.36)])
    h = Hair("hair_charmer", line, top=0.04, edge=0.012, band=0.1, crown=top_volume(0.05, 30, 0.03), seed=7)
    rnd = h.rnd
    # the front: swept up and to the character's right, the tips lifting
    for i in range(8):
        deg = lerp(-40, 50, i / 7) + h.jitter(4)
        p0 = on_head(deg, line.z(deg) + 0.02)
        x0 = p0[0]
        pts = [p0, (x0 + 0.06, 0.4, 0.7), (x0 + 0.2 + h.jitter(0.04), 0.1, 0.76), (x0 + 0.32, -0.15, 0.72)]
        h.lock("front", pts, 0.13 + h.jitter(0.015), 0.035, role="hairlight" if i in (2, 5) else "hair", n=20,
               lift=lambda t: 0.012 + 0.05 * math.sin(math.pi * t), lobes=3, root=0.7, tip=0.12, hug=0.75)
    flow_down(h, "sides", 55, 125, 6, -0.12, crown_y=0.05, width=0.13, depth=0.03, lift=0.012, sweep=-10, tip=0.15,
              lights=(2,))
    flow_down(h, "sides", -125, -55, 6, -0.12, crown_y=0.05, width=0.13, depth=0.03, lift=0.012, sweep=10, tip=0.15)
    flow_down(h, "back", 120, 240, 11, -0.42, crown_y=-0.05, width=0.13, depth=0.03, lift=0.012, tip=0.15,
              lights=(4, 8), z_free=-0.38, flare=1.12)
    return h


def layered_chin():
    """hair_slicked "Cieniowane do brody": layered, down to the chin, parted a little off the middle, framing the
    face."""
    line = Hairline([(0, 0.44), (30, 0.43), (55, 0.33), (80, 0.0), (110, -0.15), (150, -0.4), (180, -0.45)])
    h = Hair("hair_slicked", line, top=0.03, edge=0.012, band=0.1, crown=top_volume(0.03), seed=9)
    part_x = -0.1
    # from the parting over the front corners and down the sides to the chin, in two layers; below the forehead
    # every lock keeps off the face
    for side, (d0, d1) in ((1, (-4, 125)), (-1, (-125, -16))):
        for layer, (z_end, lift, role) in enumerate(((-0.42, 0.01, "hairdark"), (-0.3, 0.026, "hair"))):
            count = 7
            for i in range(count):
                u = i / (count - 1)
                deg = (lerp(d0, d1, u) if side > 0 else lerp(d1, d0, u)) + h.jitter(3)
                low = off_face(u, 125, side, 58 + 4 * layer) + h.jitter(2)
                start = on_top(part_x + side * 0.05, lerp(0.3, -0.1, u))
                ze = z_end - 0.08 * math.sin(math.pi * u) + h.jitter(0.03)
                pts = [start, on_top(0.4 * math.sin(deg * DEG), 0.4 * math.cos(deg * DEG)),
                       on_head(lerp(deg, low, 0.25), 0.47), on_head(lerp(deg, low, 0.6), 0.36),
                       on_head(low, 0.2), on_head(low + side * 2, -0.1),
                       on_head(low + side * 4, ze, 0.01)]
                rl = "hairlight" if (layer == 1 and i in (2, 5)) else role
                part = f"{'right' if side > 0 else 'left'}{layer}"
                h.lock(part, pts, 0.13 + h.jitter(0.012), 0.03, role=rl, n=26, lift=lift, lobes=3, root=0.6,
                       tip=0.14)
    flow_down(h, "back", 122, 238, 13, -0.5, crown_y=-0.08, width=0.14, depth=0.03, lift=0.016, tip=0.16,
              z_free=-0.55, lights=(3, 8))
    return h


def over_shoulders(back_y=-0.62, low=-1.25, wave=0.0):
    """hang(): the side locks go over the shoulders and down the back; the back ones straight down behind it."""

    def hang(deg, pts):
        out = [p for p in pts if p[2] > -0.45]
        a = math.sin(deg * DEG)
        c = math.cos(deg * DEG)
        x_side = 0.64 * a
        # off the head's bottom edge, over the shoulder top towards the back, then down behind it
        out.append((x_side * 1.04, 0.62 * c * 0.9, -0.5))
        if c > -0.85:
            out.append((x_side * 1.06, max(-0.55, 0.62 * c * 0.6 - 0.15), -0.585))
        steps = 4
        for k in range(1, steps + 1):
            f = k / steps
            x = x_side * lerp(1.0, 0.8, f) + (wave * math.sin(f * 7 + deg) if wave else 0.0)
            out.append((x, back_y - 0.02 * f, lerp(-0.62, low, f)))
        return out

    return hang


def shoulder_length():
    """hair_bob "Do ramion": shoulder length, straight with the ends turned under, a side parting."""
    line = Hairline([(0, 0.44), (30, 0.43), (55, 0.33), (80, -0.05), (110, -0.2), (150, -0.45), (180, -0.5)])
    h = Hair("hair_bob", line, top=0.035, edge=0.012, band=0.1, crown=top_volume(0.03), seed=11)
    for side, (d0, d1) in ((1, (7, 160)), (-1, (-160, -7))):
        count = 12
        for i in range(count):
            u = i / (count - 1)
            deg = (lerp(d0, d1, u) if side > 0 else lerp(d1, d0, u)) + h.jitter(3)
            low = off_face(u, 160, side) + h.jitter(2)
            a, c = math.sin(low * DEG), math.cos(low * DEG)
            start = on_top(-0.06 + side * 0.04, lerp(0.3, -0.15, u))
            # the ends rest on the shoulders at the sides, hang a little lower behind
            behind = c < -0.5
            z_end = -0.72 if behind else -0.56
            r_end = R * (1.1 if not behind else 1.02)
            pts = [start, on_top(0.4 * math.sin(deg * DEG), 0.4 * math.cos(deg * DEG)),
                   on_head(lerp(deg, low, 0.25), 0.47), on_head(lerp(deg, low, 0.6), 0.36),
                   on_head(low, 0.2), on_head(low, -0.2, 0.012),
                   (r_end * a, r_end * c * (0.95 if not behind else 1.0), z_end + 0.08),
                   (r_end * 0.96 * a, r_end * 0.96 * c, z_end)]
            pts = [keep_out(p, 0.035) for p in pts]
            role = "hairlight" if i in (3, 7) else "hair"
            h.lock("right" if side > 0 else "left", pts, 0.14 + h.jitter(0.012), 0.032, role=role, n=28, lift=0.014,
                   hug=("z", -0.35), lobes=3, root=0.6, tip=0.45, flat_tip=True)
    flow_down(h, "under", 140, 220, 6, -0.56, crown_y=-0.1, width=0.15, depth=0.03, lift=0.006, z_free=-0.4,
              role="hairdark", tip=0.2)
    return h


def long_wavy():
    """hair_long "Długie faliste": long and wavy, a middle parting, over the shoulders and down the back."""
    line = Hairline([(0, 0.45), (30, 0.43), (55, 0.33), (80, -0.05), (110, -0.2), (150, -0.45), (180, -0.5)])
    h = Hair("hair_long", line, top=0.035, edge=0.012, band=0.1, crown=top_volume(0.035), seed=13)
    for side, (d0, d1) in ((1, (6, 178)), (-1, (-178, -6))):
        count = 13
        for i in range(count):
            u = i / (count - 1)
            deg = (lerp(d0, d1, u) if side > 0 else lerp(d1, d0, u)) + h.jitter(3)
            low = off_face(u, 178, side) + h.jitter(2)
            start = on_top(side * 0.03, lerp(0.32, -0.2, u))
            pts = [start, on_top(0.4 * math.sin(deg * DEG), 0.4 * math.cos(deg * DEG)),
                   on_head(lerp(deg, low, 0.25), 0.47), on_head(lerp(deg, low, 0.6), 0.36),
                   on_head(low, 0.2), on_head(low, -0.15, 0.014)]
            pts = over_shoulders(back_y=-0.6 - 0.04 * (1 - abs(math.cos(low * DEG))), low=-1.25 + h.jitter(0.08),
                                 wave=0.05)(low, pts)
            role = "hairlight" if i in (3, 8) else "hair"
            h.lock("right" if side > 0 else "left", pts, 0.15 + h.jitter(0.015), 0.034, role=role, n=36, lift=0.016,
                   hug=("z", -0.3), lobes=3, root=0.6, tip=0.15)
    flow_down(h, "under", 135, 225, 7, -1.15, crown_y=-0.1, width=0.16, depth=0.03, lift=0.006, z_free=-0.4,
              role="hairdark", hang=over_shoulders(back_y=-0.565, low=-1.15))
    return h


def long_straight():
    """hair_straight "Długie proste": long and straight from a middle parting, smooth."""
    line = Hairline([(0, 0.45), (30, 0.43), (55, 0.33), (80, -0.05), (110, -0.2), (150, -0.45), (180, -0.5)])
    h = Hair("hair_straight", line, top=0.03, edge=0.012, band=0.1, crown=top_volume(0.02), seed=15)
    for side, (d0, d1) in ((1, (5, 178)), (-1, (-178, -5))):
        count = 14
        for i in range(count):
            u = i / (count - 1)
            deg = (lerp(d0, d1, u) if side > 0 else lerp(d1, d0, u)) + h.jitter(2)
            low = off_face(u, 178, side) + h.jitter(1.5)
            start = on_top(side * 0.015, lerp(0.34, -0.2, u))
            pts = [start, on_top(0.4 * math.sin(deg * DEG), 0.4 * math.cos(deg * DEG)),
                   on_head(lerp(deg, low, 0.25), 0.47), on_head(lerp(deg, low, 0.6), 0.36),
                   on_head(low, 0.2), on_head(low, -0.15, 0.012)]
            pts = over_shoulders(back_y=-0.58, low=-1.3)(low, pts)
            role = "hairlight" if i in (4, 9) else "hair"
            h.lock("right" if side > 0 else "left", pts, 0.14 + h.jitter(0.008), 0.03, role=role, n=36, lift=0.014,
                   hug=("z", -0.3), lobes=2, lobe_depth=0.08, root=0.6, tip=0.3)
    flow_down(h, "under", 135, 225, 7, -1.2, crown_y=-0.1, width=0.16, depth=0.028, lift=0.006, z_free=-0.4,
              role="hairdark", hang=over_shoulders(back_y=-0.555, low=-1.2))
    return h


def tie_band(center, normal, radius, h, part):
    import face_kit as fk

    h.add(part, fk.torus(center, normal, radius, 0.022, n=20, ring=8), "leather")


def ponytail():
    """hair_ponytail "Kucyk": pulled back tight to a tie at the back of the head, the tail down the back."""
    line = Hairline([(0, 0.45), (30, 0.44), (55, 0.36), (80, 0.05), (100, -0.1), (125, -0.34), (150, -0.47),
                     (180, -0.52)])
    h = Hair("hair_ponytail", line, top=0.022, edge=0.01, band=0.08, crown=top_volume(0.02), seed=17, cap_role="hair")
    tie = (0.0, -0.64, 0.18)
    # everything combed back to the tie
    for i in range(16):
        deg = lerp(-150, 150, i / 15) + h.jitter(3)
        if abs(deg) > 145:
            continue
        p0 = on_head(deg, line.z(deg) + 0.015)
        mid = on_top(0.35 * math.sin(deg * DEG), 0.0) if abs(deg) < 60 else on_head(deg + math.copysign(40, deg), 0.3)
        pts = [p0, mid, on_head(math.copysign(160, deg), 0.25), (tie[0] + 0.04 * math.sin(deg * DEG), tie[1] + 0.03,
                                                                tie[2] + 0.02 * math.cos(deg * DEG))]
        h.lock("locks", pts, 0.11, 0.022, role="hairlight" if i in (5, 10) else "hair", n=20, lift=0.008, lobes=3,
               root=0.28, tip=0.5, belly=0.35)
    # the nape: straight up to the tie
    for i in range(7):
        deg = lerp(142, 218, i / 6) + h.jitter(2)
        p0 = on_head(deg, line.z(deg) + 0.015)
        pts = [p0, on_head(lerp(deg, 180, 0.4), lerp(p0[2], tie[2], 0.5)), (tie[0] + 0.05 * math.sin(deg * DEG),
                                                                           tie[1] + 0.02, tie[2] - 0.03)]
        h.lock("locks", pts, 0.12, 0.022, role="hair", n=16, lift=0.008, lobes=3, root=0.3, tip=0.5, belly=0.35)
    tie_band((tie[0], tie[1] - 0.02, tie[2]), (0, -1, 0.15), 0.065, h, "tie")
    # the tail: a bundle of locks from the tie, out a little and down the back
    for i in range(11):
        a = 2 * math.pi * i / 10
        r = 0.05 if i < 10 else 0.0
        off = (r * math.cos(a), 0.0, r * math.sin(a))
        fan = 1.0 + 0.4 * (i % 2)
        pts = [(tie[0] + off[0], tie[1] - 0.03, tie[2] + off[2]), (off[0] * 1.6, -0.8, 0.03 + off[2]),
               (off[0] * 2.4 * fan + h.jitter(0.02), -0.77 + off[2] * 0.5, -0.4),
               (off[0] * 2.6 * fan + h.jitter(0.03), -0.66 + off[2] * 0.3, -0.88 + h.jitter(0.06))]
        h.lock("tail", pts, 0.11, 0.055, role="hairlight" if i in (2, 7) else "hair", n=24, lift=0.0, hug=0.0,
               lobes=3, root=0.7, tip=0.12)
    return h


def side_ponytail():
    """hair_sidetail "Kucyk na boku": gathered low on the right side behind the ear, the tail forward over the right
    shoulder and down the front."""
    line = Hairline([(0, 0.45), (30, 0.44), (55, 0.36), (80, 0.05), (110, -0.14), (130, -0.32), (150, -0.46),
                     (180, -0.5)])
    h = Hair("hair_sidetail", line, top=0.024, edge=0.01, band=0.08, crown=top_volume(0.025), seed=19, cap_role="hair")
    tie_deg, tie_z = 118.0, -0.2
    tie = on_head(tie_deg, tie_z, 0.045)

    def to_tie(part, p0, mids, i, lights=(4, 11)):
        pts = [p0] + mids + [tie]
        h.lock(part, pts, 0.11, 0.022, role="hairlight" if i in lights else "hair", n=24, lift=0.008, lobes=3,
               root=0.28, tip=0.55, belly=0.35)

    # the front: from the hairline back over the top, towards the crown's right, down to the tie
    for i in range(9):
        u = i / 8
        deg = lerp(-52, 52, u) + h.jitter(3)
        p0 = on_head(deg, line.z(deg) + 0.015)
        mids = [on_top(0.42 * math.sin(deg * DEG), 0.4 * math.cos(deg * DEG)),
                on_top(lerp(-0.05, 0.3, u) + 0.12, -0.12 + h.jitter(0.03)),
                on_head(lerp(132, 108, u), 0.24)]
        to_tie("front", p0, mids, i)
    # the left side: from the hairline round the back of the head, along the nape
    target = tie_deg - 360
    for i in range(10):
        deg = lerp(-60, -178, i / 9) + h.jitter(2)
        z0 = line.z(deg) + 0.015
        mids = [on_head(lerp(deg, target, f), lerp(z0, tie_z, f) + 0.05 * math.sin(math.pi * f)) for f in
                (0.3, 0.6, 0.85)]
        to_tie("left", on_head(deg, z0), mids, i, lights=(3, 7))
    # the crown: from the top's back half down the back of the head to the tie, over the left side's locks
    for i in range(7):
        u = i / 6
        x0, y0 = lerp(-0.42, 0.2, u), lerp(-0.05, -0.38, u) + h.jitter(0.03)
        deg = math.degrees(math.atan2(x0, y0))
        mids = [on_head(lerp(deg, 150 if deg > 0 else deg - 40, 0.5), 0.3),
                on_head(lerp(deg if deg > 0 else deg + 360, tie_deg, 0.7), lerp(0.1, tie_z, 0.6))]
        pts = [on_top(x0, y0)] + mids + [tie]
        h.lock("crown", pts, 0.12, 0.024, role="hairlight" if i == 2 else "hair", n=24, lift=0.016, lobes=3,
               root=0.3, tip=0.55, belly=0.35)
    # the nape and the right side: the short way to the tie
    for i in range(7):
        deg = lerp(178, 128, i / 6) + h.jitter(2)
        z0 = line.z(deg) + 0.015
        to_tie("back", on_head(deg, z0), [on_head(lerp(deg, tie_deg, 0.5), lerp(z0, tie_z, 0.5) + 0.04)], i,
               lights=(3,))
    for i in range(5):
        u = i / 4
        x0, y0 = lerp(0.22, 0.4, u), lerp(0.3, -0.25, u)
        pts = [on_top(x0, y0), on_head(lerp(55, 105, u), 0.32), on_head(lerp(85, 115, u), 0.05), tie]
        h.lock("temple", pts, 0.12, 0.022, role="hairlight" if i == 2 else "hair", n=20, lift=0.014, lobes=3,
               root=0.4, tip=0.55, belly=0.35)
    for i in range(4):
        deg = lerp(64, 100, i / 3) + h.jitter(2)
        z0 = line.z(deg) + 0.015
        to_tie("right", on_head(deg, z0), [on_head(lerp(deg, tie_deg, 0.5), lerp(z0, tie_z, 0.5) + 0.03)], i,
               lights=())
    out = norm((math.sin(tie_deg * DEG), math.cos(tie_deg * DEG), -0.35))
    tie_band(add(tie, out, 0.02), out, 0.07, h, "tie")
    # the tail: a full bundle from the tie, out a little, over the shoulder's top and down the front
    for i in range(11):
        a = 2 * math.pi * i / 10
        r = 0.075 if i < 10 else 0.0
        off = (r * math.cos(a) * 0.7, r * math.sin(a), r * math.cos(a) * 0.7)
        fan = 1.0 + 0.5 * (i % 2)
        pts = [add(tie, out, 0.02), add(add(tie, out, 0.14), off, 0.8),
               (0.82 + off[0], -0.12 + off[1], -0.56 + off[2] * 0.4),
               (0.84 + off[0] * fan + h.jitter(0.02), 0.32 + off[1] * 0.6, -0.7),
               (0.78 + off[0] * fan * 1.3 + h.jitter(0.03), 0.6 + off[1] * 0.3, -1.06 + h.jitter(0.06))]
        pts = [keep_out(p, 0.04) for p in pts]
        h.lock("tail", pts, 0.13, 0.06, role="hairlight" if i in (3, 7) else "hair", n=28, lift=0.0, hug=0.0,
               lobes=3, root=0.7, tip=0.12)
    return h


def braided():
    """hair_braid "Długie z warkoczem": combed back into one braid down the back, short locks framing the face."""
    import face_kit as fk

    line = Hairline([(0, 0.45), (30, 0.44), (55, 0.36), (80, 0.05), (100, -0.1), (125, -0.34), (150, -0.47),
                     (180, -0.52)])
    h = Hair("hair_braid", line, top=0.024, edge=0.01, band=0.08, crown=top_volume(0.025), seed=21, cap_role="hair")
    start = (0.0, -0.66, -0.3)
    for i in range(16):
        deg = lerp(-150, 150, i / 15) + h.jitter(3)
        if abs(deg) > 145:
            continue
        p0 = on_head(deg, line.z(deg) + 0.015)
        pts = [p0, on_top(0.3 * math.sin(deg * DEG), -0.05), on_head(math.copysign(165, deg), 0.0),
               (start[0] + 0.03 * math.sin(deg * DEG), start[1] + 0.02, start[2] + 0.03)]
        h.lock("locks", pts, 0.11, 0.022, role="hairlight" if i in (4, 11) else "hair", n=22, lift=0.008, lobes=3,
               root=0.28, tip=0.5, belly=0.35)
    for i in range(6):
        deg = lerp(145, 215, i / 5) + h.jitter(2)
        p0 = on_head(deg, line.z(deg) + 0.015)
        pts = [p0, on_head(lerp(deg, 180, 0.5), lerp(p0[2], start[2], 0.5) + 0.02),
               (start[0] + 0.03 * math.sin(deg * DEG), start[1] + 0.02, start[2] - 0.02)]
        h.lock("locks", pts, 0.12, 0.022, role="hair", n=14, lift=0.008, lobes=3, root=0.3, tip=0.5, belly=0.35)
    # the braid: three strands from the nape down behind the back
    h.add("braid", fk.braid((0.0, -0.66, -0.32), (0.0, -0.6, -1.35), 0.12, n_cross=9, strand=0.045, bend=-0.03,
                            n=60, ring=8), "hair")
    tie_band((0.0, -0.6, -1.3), (0, 0.15, 1), 0.04, h, "tie")
    # the tuft under the tie
    for i in range(5):
        a = 2 * math.pi * i / 5
        pts = [(0.02 * math.cos(a), -0.6, -1.32), (0.04 * math.cos(a), -0.61, -1.42), (0.05 * math.cos(a), -0.6,
                                                                                     -1.5)]
        h.lock("braid", pts, 0.035, 0.03, n=10, lift=0.0, hug=0.0, lobes=0, root=0.8, tip=0.15)
    # loose locks framing the face down to the jaw
    for side in (1, -1):
        for k in range(2):
            deg = side * (58 + 10 * k)
            pts = [on_top(side * 0.25, 0.3), on_head(deg, 0.45), on_head(deg + side * 3, 0.0),
                   on_head(deg + side * 6, -0.32 + 0.06 * k)]
            h.lock("frame", pts, 0.08, 0.025, n=20, lift=0.03, lobes=3, root=0.6, tip=0.12)
    return h


def loose_bun():
    """hair_bun "Luźny kok": gathered up into a loose bun at the back of the crown, a few strands loose by the face."""
    import face_kit as fk

    line = Hairline([(0, 0.45), (30, 0.44), (55, 0.36), (80, 0.05), (100, -0.1), (125, -0.34), (150, -0.47),
                     (180, -0.52)])
    h = Hair("hair_bun", line, top=0.024, edge=0.01, band=0.08, crown=top_volume(0.02), seed=23, cap_role="hair")
    bun = (0.0, -0.42, 0.72)
    for i in range(26):
        deg = lerp(-179, 179, i / 25) + h.jitter(2.5)
        p0 = on_head(deg, line.z(deg) + 0.015)
        pts = [p0, on_head(deg * 0.95, min(0.56, p0[2] + 0.14)),
               on_top(0.2 * math.sin(deg * DEG), -0.25 + 0.1 * math.cos(deg * DEG)),
               (bun[0] + 0.06 * math.sin(deg * DEG), bun[1] + 0.05 * math.cos(deg * DEG), bun[2] - 0.06)]
        h.lock("locks", pts, 0.12, 0.022, role="hairlight" if i in (7, 18) else "hair", n=22, lift=0.008, lobes=3,
               root=0.3, tip=0.5, belly=0.35)
    # the bun: loops of hair wound round
    for k in range(5):
        a = 2 * math.pi * k / 5 + 0.3
        c = (bun[0] + 0.05 * math.cos(a), bun[1] + 0.03 * math.sin(a), bun[2] + 0.02 * math.sin(a * 2))
        h.add("bun", fk.torus(c, (0.25 * math.cos(a), 0.4 + 0.2 * math.sin(a), 1.0), 0.1 + 0.015 * k, 0.045, n=22,
                              ring=8), "hair" if k % 2 else "hairlight")
    h.add("bun", fk.blob((bun[0], bun[1], bun[2] + 0.02), (0.12, 0.12, 0.09), ring=14, rows=8), "hairdark")
    # loose strands by the temples
    for side in (1, -1):
        pts = [on_top(side * 0.3, 0.32), on_head(side * 62, 0.45), on_head(side * 66, 0.1), on_head(side * 70, -0.2)]
        h.lock("loose", pts, 0.05, 0.018, n=18, lift=0.025, lobes=2, root=0.6, tip=0.1)
    return h


STYLES.update({
    "hair_fringe": fringed,
    "hair_charmer": tousled,
    "hair_slicked": layered_chin,
    "hair_bob": shoulder_length,
    "hair_long": long_wavy,
    "hair_straight": long_straight,
    "hair_ponytail": ponytail,
    "hair_sidetail": side_ponytail,
    "hair_braid": braided,
    "hair_bun": loose_bun,
})


# ---------------------------------------------------------------------------------------------------------------
# 2026-12-09: four more (short curls, the warrior's braid, twin braids, the mane)


def braid_path(points, width, facing, n_cross=8, strand=0.04, n=60, ring=7, taper=0.7):
    """A three-strand plait along a curve through `points`, `width` studs wide, its flat side towards `facing` (a
    direction), crossing n_cross times."""
    import face_kit as fk

    centre = spline(points, n)
    out = Mesh()
    frames = []
    for k in range(n):
        a = centre[max(0, k - 1)]
        b = centre[min(n - 1, k + 1)]
        tan = norm((b[0] - a[0], b[1] - a[1], b[2] - a[2]))
        side = hg._norm(hg._cross(tan, facing))
        depth = hg._norm(hg._cross(side, tan))
        frames.append((side, depth))
    for i in range(3):
        ph = 2 * math.pi * i / 3
        pts = []
        for k in range(n):
            t = k / (n - 1)
            a = t * n_cross * math.pi + ph
            tp = lerp(1.0, taper, t)
            side, depth = frames[k]
            p = add(centre[k], side, math.sin(a) * width * 0.5 * tp)
            pts.append(add(p, depth, math.sin(2 * a) * width * 0.22 * tp))

        def w(t):
            return strand * lerp(1.0, 0.78, t)

        out.extend(fk.loft(pts, w, w, ring=ring, lobes=0))
    return out


def tassel(h, part, at, down, count=5, length=0.13, width=0.035, role="hair"):
    """A short brush of hair under a tie at `at`, hanging along `down`."""
    for i in range(count):
        a = 2 * math.pi * i / count
        off = (0.02 * math.cos(a), 0.02 * math.sin(a), 0.0)
        p0 = add(at, off)
        pts = [p0, add(add(p0, down, length * 0.5), off, 0.6), add(add(p0, down, length), off, 1.2)]
        h.lock(part, pts, width, width * 0.8, role=role, n=10, lift=0.0, hug=0.0, lobes=0, root=0.8, tip=0.2)


def short_curls():
    """hair_curls "Krótkie kręcone": short curls all over, rows of small comma-shaped clumps from the crown outwards
    (forward over the front, down the sides and the back), each tip turning to its own side, a few lighter."""
    line = Hairline([(0, 0.44), (30, 0.45), (52, 0.41), (75, 0.2), (95, 0.1), (125, -0.16), (155, -0.36),
                     (180, -0.42)])
    h = Hair("hair_curls", line, top=0.03, edge=0.008, band=0.05, crown=top_volume(0.014, 0, 0.012), seed=29,
             grooves=0.0, cap_role="hairdark")
    s_step, gap = 0.095, 0.09
    row = 0
    s = 0.04
    while s < hg.S_WALL + 0.1:
        rho = hg.profile(s)[0]
        count = max(4, int(2 * math.pi * max(rho, 0.1) / gap))
        for i in range(count):
            deg = -180 + 360 * (i + 0.5 * (row % 2) + h.jitter(0.25)) / count
            s_end = line.s(deg)
            if s > s_end - 0.03:
                continue
            ln = min(0.13 + h.jitter(0.02), s_end - s + 0.02)
            th = deg * DEG
            # a ringlet: rising from the head, over and round to one side, its tip back down beside its root
            turn = (1 if h.rnd.random() < 0.5 else -1) * (0.05 + h.jitter(0.012)) / max(rho, 0.25)
            pts = [surface(th, s)[0], surface(th + turn * 0.1, s + ln * 0.5)[0],
                   surface(th + turn * 0.55, s + ln * 0.85)[0], surface(th + turn * 1.05, s + ln * 0.55)[0],
                   surface(th + turn * 1.0, s + ln * 0.2)[0]]
            r = h.rnd.random()
            role = "hairlight" if r < 0.1 else "hair"
            # four pieces by where they lie (none over the budget), the lighter curls in one
            part = "crown" if s < 0.4 else ("front" if abs(deg) < 55 else ("left" if deg < 0 else "right"))
            if role == "hairlight":
                part = "curls"
            rise = 0.035 + h.jitter(0.008)
            h.lock(part, pts, 0.034 + h.jitter(0.004), 0.03, role=role, n=8, ring=5,
                   lift=lambda t, r=rise: 0.012 + r * math.sin(math.pi * min(1.0, t * 1.15)), lobes=0, root=0.9,
                   tip=0.7, belly=0.3)
        s += s_step
        row += 1
    return h


def warrior_braid():
    """hair_warrior "Warkocz wojownika": the sides cut to stubble, a strip of longer hair on top combed back into one
    braid down the back of the head and the neck."""
    import face_kit as fk

    line = Hairline([(0, 0.44), (30, 0.45), (52, 0.42), (75, 0.2), (95, 0.08), (125, -0.2), (155, -0.4),
                     (180, -0.46)])
    # the cap is the stubble: dark and see-through in the game (Data/FaceKit.TRANSPARENCY), the skin under it
    h = Hair("hair_warrior", line, top=0.007, edge=0.004, band=0.04, seed=31, grooves=0.0)
    start = (0.0, -0.64, 0.3)
    # the strip: from the front hairline over the top, narrowing to the braid at the back of the crown
    for i in range(11):
        u = i / 10
        deg = lerp(-30, 30, u) + h.jitter(2)
        p0 = on_head(deg, line.z(deg) + 0.01)
        x0 = p0[0]
        pts = [p0, on_head(deg * 0.95, 0.53), on_top(x0 * 0.9, 0.2), on_top(x0 * 0.7, -0.15),
               on_top(x0 * 0.35, -0.42), (start[0] + x0 * 0.12, start[1] + 0.01, start[2] + 0.03)]
        h.lock("strip", pts, 0.12, 0.028, role="hairlight" if i in (3, 7) else "hair", n=26,
               lift=lambda t: 0.012 + 0.02 * math.sin(math.pi * min(1.0, t * 1.3)), lobes=3, root=0.45, tip=0.6,
               belly=0.3)
    # the strip's edges fade into the stubble
    for side in (1, -1):
        for k in range(6):
            y0 = lerp(0.3, -0.35, k / 5)
            pts = [on_top(side * 0.33, y0 + 0.05), on_top(side * 0.38, y0 - 0.08), on_top(side * 0.3, y0 - 0.2)]
            h.lock("strip", pts, 0.09, 0.016, n=10, lift=0.008, lobes=2, root=0.4, tip=0.4, belly=0.35)
    h.add("braid", braid_path([start, (0.0, -0.68, 0.05), (0.0, -0.7, -0.4), (0.0, -0.68, -0.85)], 0.13,
                              (0.0, -1.0, 0.0), n_cross=9, strand=0.046), "hair")
    tie_band((0.0, -0.68, -0.8), (0, 0.05, 1), 0.045, h, "tie")
    tie_band((0.0, -0.66, 0.26), (0, -0.2, 1), 0.06, h, "tie")
    tassel(h, "tassel", (0.0, -0.68, -0.83), (0.0, -0.05, -1.0), count=5, length=0.13, width=0.034)
    return h


def twin_braids():
    """hair_twinbraids "Dwa warkocze": a middle parting, the hair gathered behind the ears into two braids that come
    forward over the shoulders and down the front."""
    line = Hairline([(0, 0.45), (30, 0.44), (55, 0.36), (80, 0.05), (100, -0.1), (125, -0.34), (150, -0.47),
                     (180, -0.52)])
    h = Hair("hair_twinbraids", line, top=0.024, edge=0.01, band=0.08, crown=top_volume(0.02), seed=33,
             cap_role="hair")
    for side in (1, -1):
        tie = on_head(side * 112, -0.3, 0.05)
        # from the parting down over the temples to the tie (off the face); each lock a hair over the one before it
        # (no flicker where they cross), a lighter one narrower and higher still
        for i in range(12):
            u = i / 11
            deg = side * lerp(5, 60, u) + h.jitter(2)
            p0 = on_head(deg, line.z(deg) + 0.012) if abs(deg) > 30 else on_top(side * 0.02, lerp(0.39, 0.3, u))
            pts = [p0, on_head(lerp(deg, side * 78, 0.5), 0.4), on_head(side * lerp(80, 95, u), 0.12),
                   on_head(side * 104, -0.12), tie]
            light = i in (4, 8)
            h.lock("front", pts, 0.085 if light else 0.1, 0.024, role="hairlight" if light else "hair", n=24,
                   lift=0.008 + 0.0016 * i + (0.008 if light else 0.0), lobes=3, root=0.5, tip=0.55, belly=0.3)
        # from the parting over the back of the top, and up from the nape, to the tie
        for i in range(8):
            u = i / 7
            p0 = on_top(side * 0.03, lerp(0.25, -0.38, u))
            back = side * lerp(100, 175, u)
            pts = [p0, on_top(side * 0.35, lerp(0.1, -0.35, u)), on_head(lerp(back, side * 112, 0.3), 0.2),
                   on_head(lerp(back, side * 112, 0.7), -0.1), tie]
            h.lock("back", pts, 0.13, 0.024, role="hair", n=24, lift=0.01 + 0.0016 * i, lobes=3, root=0.5, tip=0.55,
                   belly=0.3)
        for i in range(5):
            deg = side * lerp(178, 128, i / 4)
            p0 = on_head(deg, line.z(deg) + 0.012)
            pts = [p0, on_head(lerp(deg, side * 112, 0.5), lerp(p0[2], -0.3, 0.5) + 0.03), tie]
            h.lock("nape", pts, 0.12, 0.022, role="hair", n=14, lift=0.008, lobes=3, root=0.4, tip=0.55, belly=0.3)
        out = norm((math.sin(side * 112 * DEG), math.cos(side * 112 * DEG), -0.2))
        tie_band(add(tie, out, 0.01), out, 0.055, h, "tie")
        pts = [add(tie, out, 0.03), (side * 0.74, -0.08, -0.52), (side * 0.76, 0.28, -0.66), (side * 0.72, 0.6, -0.86),
               (side * 0.7, 0.64, -1.12)]
        pts = [keep_out(p, 0.085) for p in pts]
        h.add("braids", braid_path(pts, 0.14, (0.0, 1.0, 0.0), n_cross=10, strand=0.046), "hair")
        end = pts[-1]
        tie_band(end, (0, 0.1, 1), 0.04, h, "tie")
        tassel(h, "tassel", add(end, (0, 0, -0.02)), (0.0, 0.05, -1.0), count=5, length=0.12, width=0.03)
    return h


def mane():
    """hair_mane "Grzywa": long, thick and wild, swept back from the face and over the shoulders, the ends flicking
    every way."""
    line = Hairline([(0, 0.46), (30, 0.44), (55, 0.33), (80, -0.05), (110, -0.2), (150, -0.45), (180, -0.5)])
    h = Hair("hair_mane", line, top=0.05, edge=0.012, band=0.12, crown=top_volume(0.06, 0, 0.04), seed=35)
    for side in (1, -1):
        count = 15
        for i in range(count):
            u = i / (count - 1)
            deg = side * lerp(4, 178, u) + h.jitter(3)
            low = off_face(u, 178, side, 64) + h.jitter(3)
            # from the parting itself (no dark wedge between the first locks of the two sides)
            start = on_top(side * (0.012 + abs(h.jitter(0.006))), lerp(0.37, -0.22, u))
            pts = [start, on_top(0.42 * math.sin(deg * DEG), 0.42 * math.cos(deg * DEG)),
                   on_head(lerp(deg, low, 0.08), 0.56), on_head(lerp(deg, low, 0.3), 0.48),
                   on_head(lerp(deg, low, 0.7), 0.34), on_head(low, 0.12), on_head(low, -0.15, 0.02)]
            pts = over_shoulders(back_y=-0.62 - 0.05 * (1 - abs(math.cos(low * DEG))), low=-1.12 + h.jitter(0.12),
                                 wave=0.08)(low, pts)
            # the ends flick out
            last = pts[-1]
            pts[-1] = (last[0] * (1.12 + h.jitter(0.06)), last[1] - 0.04 + h.jitter(0.03), last[2] + 0.06)
            light = i in (3, 10)
            # a lighter lock a little narrower and over its neighbours (no ragged edges where they cross)
            up = 0.012 if light else 0.0
            h.lock("right" if side > 0 else "left", pts, (0.14 if light else 0.17) + h.jitter(0.02), 0.04,
                   role="hairlight" if light else "hair", n=34,
                   lift=lambda t, up=up: 0.02 + up + 0.035 * math.sin(math.pi * min(1.0, t * 1.5)), hug=("z", -0.28),
                   lobes=3, root=0.6, tip=0.12)
    flow_down(h, "under", 132, 228, 8, -1.05, crown_y=-0.1, width=0.17, depth=0.034, lift=0.008, z_free=-0.4,
              role="hairdark", hang=over_shoulders(back_y=-0.57, low=-1.05))
    return h


STYLES.update({
    "hair_curls": short_curls,
    "hair_warrior": warrior_braid,
    "hair_twinbraids": twin_braids,
    "hair_mane": mane,
})
