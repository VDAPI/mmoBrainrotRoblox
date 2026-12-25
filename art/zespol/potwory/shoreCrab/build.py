"""Shore crab (krab skalny, Crab Cove, levels 10-16): the whole monster made here, no source files.

  python3 art/zespol/potwory/shoreCrab/build.py                 the model, texture, FBX, GLB and the bones' dump
  python3 art/zespol/potwory/shoreCrab/build.py --render DIR    .. and the pictures (needs poses.json, see pozy.luau)
  python3 art/zespol/potwory/shoreCrab/build.py --only-render DIR   the pictures of the model built before

Needs only bpy (5.x), numpy and pillow. Places are in studs in the game's frame (front -Z, up +Y, its right +X, the feet
on y = 0, the origin on the ground between them); Blender's own frame is (x, -z, y), as in tools/anim/rigskin.

How: every hard piece of the crab (the shell, three pieces a leg, the arms, the pincers, the eyes ..) is a solid given by
a distance function, meshed finely (surface nets), painted per vertex (rust, wear, grooves, shade) and reduced to the
game's triangles; the fine one's colour and relief are baked onto the reduced one (colour + normal map, 1024). A crab is
hard: each piece rides one bone whole, and the ball at its joint turns inside the cuff of the piece before it.
The left legs are the right ones mirrored (they share the texture), each turned a little on its hip.
"""
import json, math, os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "../../../.."))
NAME = "shoreCrab"
DUMP = os.path.join(REPO, "tools/anim/rigs", NAME + ".json")
TEX = 1024
V = lambda *p: np.array(p, float)

# ------------------------------------------------------------------ the skeleton

# hip, knee, foot tip of the right legs (1 the front pair); the ankle lies on the straight line knee -> tip, where
# Logic/OctoPose carries the last segment down to the ground (k = 1 / share - 1)
LEGS = {
    1: (V(0.80, 1.00, -0.42), V(1.58, 1.52, -1.00), V(2.02, 0.0, -1.42)),
    2: (V(0.90, 1.00, -0.10), V(1.85, 1.62, -0.24), V(2.45, 0.0, -0.40)),
    3: (V(0.88, 1.00, 0.24), V(1.80, 1.58, 0.52), V(2.36, 0.0, 0.76)),
    4: (V(0.74, 1.00, 0.54), V(1.42, 1.44, 1.14), V(1.88, 0.0, 1.66)),
}
SHARE = 0.55  # the ankle's place between the knee and the tip
LEFT_TURN = {1: 5, 2: -4, 3: 5, 4: -5}  # degrees the mirrored legs are turned on their hips
SHOULDER_R, WRIST_R, TIP_R = V(0.66, 0.98, -0.62), V(1.32, 1.10, -1.14), V(0.62, 0.96, -2.62)
SHOULDER_L, WRIST_L, TIP_L = V(-0.62, 0.98, -0.62), V(-1.20, 1.05, -1.12), V(-0.62, 0.92, -2.30)


def unit(v):
    return v / np.linalg.norm(v)


def frame(a, b, up):
    """Axes of a pincer pointing a -> b: forward, up (nearest `up`), side."""
    e1 = unit(b - a)
    e2 = unit(up - e1 * (up @ e1))
    return e1, e2, np.cross(e1, e2)


def leg_points(i, side):
    h, k, t = LEGS[i]
    pts = [h, k, k + (t - k) * SHARE, t]
    if side < 0:
        a = math.radians(LEFT_TURN[i])
        c, s = math.cos(a), math.sin(a)
        out = []
        for p in pts:
            q = p * V(-1, 1, 1)
            o = h * V(-1, 1, 1)
            d = q - o
            out.append(o + V(d[0] * c + d[2] * s, d[1], -d[0] * s + d[2] * c))
        pts = out
    return pts


FR = frame(WRIST_R, TIP_R, V(0.30, 1, 0))
FL = frame(WRIST_L, TIP_L, V(-0.30, 1, 0))
LEN_R, LEN_L = np.linalg.norm(TIP_R - WRIST_R), np.linalg.norm(TIP_L - WRIST_L)


def on(origin, axes, f, u=0.0, s=0.0):
    return origin + axes[0] * f + axes[1] * u + axes[2] * s


BIG = LEN_R / 1.43  # the crusher was drawn 1.43 long
CUT = LEN_L / 1.07  # .. the cutter 1.07
HINGE_R = on(WRIST_R, FR, 0.80 * BIG, 0.17 * BIG)


def skeleton():
    bones = [("Body", None, V(0, 0.85, 0.1), V(0, 1.35, 0.1))]
    for side, s in (("L", -1), ("R", 1)):
        for i in LEGS:
            p = leg_points(i, s)
            for n, a, b, parent in (("Hip", 0, 1, "Body"), ("Knee", 1, 2, f"{side}{i}_Hip"), ("Ankle", 2, 3, f"{side}{i}_Knee")):
                bones.append((f"{side}{i}_{n}", parent, p[a], p[b]))
    bones += [
        ("ArmR", "Body", SHOULDER_R, WRIST_R),
        ("ClawR", "ArmR", WRIST_R, TIP_R),
        ("ClawR_Finger", "ClawR", HINGE_R, on(WRIST_R, FR, LEN_R, 0.10)),
        ("ArmL", "Body", SHOULDER_L, WRIST_L),
        ("ClawL", "ArmL", WRIST_L, TIP_L),
    ]
    return bones


# ------------------------------------------------------------------ distance functions (points n x 3)

RNG = np.random.default_rng(20261225)
LATTICE = RNG.random((32, 32, 32))


def noise(p, freq, seed=0.0):
    q = p * freq + seed * 7.13
    i = np.floor(q).astype(int)
    f = q - i
    f = f * f * (3 - 2 * f)
    out = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = (f[:, 0] if dx else 1 - f[:, 0]) * (f[:, 1] if dy else 1 - f[:, 1]) * (f[:, 2] if dz else 1 - f[:, 2])
                out = out + w * LATTICE[(i[:, 0] + dx) % 32, (i[:, 1] + dy) % 32, (i[:, 2] + dz) % 32]
    return out * 2 - 1


def fbm(p, freq, seed=0.0, octaves=3):
    out, a, total = 0, 1.0, 0
    for o in range(octaves):
        out = out + a * noise(p, freq * 2.03**o, seed + o)
        total += a
        a *= 0.5
    return out / total


def smin(a, b, k):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
    return b + (a - b) * h - k * h * (1 - h)


def smax(a, b, k):
    return -smin(-a, -b, k)


def ellipsoid(p, c, r, axes=None):
    q = p - c
    if axes is not None:
        q = np.stack([q @ a for a in axes], 1)
    r = np.array(r, float)
    k0 = np.linalg.norm(q / r, axis=1)
    k1 = np.linalg.norm(q / (r * r), axis=1)
    return k0 * (k0 - 1) / np.maximum(k1, 1e-9)


PLANED = 0.55  # how flat the limbs' sides are planed (0 round, 1 a six-sided bar)


def cone(p, a, b, ra, rb, flat=None, squeeze=1.0):
    """A tapered capsule a -> b; with `flat` it is thinned along it (`squeeze` > 1) and its sides planed."""
    if flat is not None:
        def sq(q):
            return q + np.multiply.outer(q @ flat, flat) * (squeeze - 1)
        p, a, b = sq(p), sq(a), sq(b)
    ab = b - a
    t = np.clip((p - a) @ ab / (ab @ ab), 0, 1)
    q = p - a - np.multiply.outer(t, ab)
    d = np.linalg.norm(q, axis=1)
    if flat is not None:
        up = unit(np.cross(unit(ab), flat))
        x, y, z = np.abs(q @ flat), q @ up, q @ unit(ab)
        # a ridge above and below, two planes a side
        plane = np.maximum(x * 0.80 + np.abs(y + 0.15 * ra) * 0.60, x)
        d = d + PLANED * (np.sqrt(plane**2 + z * z) * 1.06 - d)
    return d - (ra + (rb - ra) * t)


def curve(p, pts, rs, k=0.03, flat=None, squeeze=1.0):
    d = None
    for i in range(len(pts) - 1):
        e = cone(p, pts[i], pts[i + 1], rs[i], rs[i + 1], flat, squeeze)
        d = e if d is None else smin(d, e, k)
    return d


def ring(p, at, ax, width):
    """1 in a thin band about the axis at `at` (a seam between two plates)."""
    return np.exp(-(((p - at) @ ax) / width) ** 2)


def bezier(a, m, b, n):
    t = np.linspace(0, 1, n)[:, None]
    return list((1 - t) ** 2 * a + 2 * t * (1 - t) * m + t * t * b)


# ------------------------------------------------------------------ the pieces

C = V(0, 1.20, 0.04)  # the shell's middle


def rim(t):
    """The shell's margin seen from above: t = 0 the front's middle, 1 the back's middle (right side)."""
    keys = np.array([0, 0.10, 0.2, 0.32, 0.44, 0.56, 0.72, 0.86, 1.0])
    xs = np.array([0, 0.34, 0.68, 1.00, 1.19, 1.08, 0.78, 0.46, 0.0])
    zs = np.array([-0.86, -0.86, -0.80, -0.58, -0.22, 0.20, 0.64, 0.86, 0.90])
    ys = np.array([0.02, 0.02, 0.01, 0, 0.02, 0.0, -0.02, -0.04, -0.04])
    return V(np.interp(t, keys, xs), np.interp(t, keys, ys), np.interp(t, keys, zs))


RIM = np.array([rim(t) for t in np.linspace(0, 1, 40)])
RIM = np.concatenate([RIM, RIM[::-1][1:-1] * V(-1, 1, 1)])
for _ in range(3):
    RIM = 0.25 * np.roll(RIM, 1, 0) + 0.5 * RIM + 0.25 * np.roll(RIM, -1, 0)
RIM_ANGLE = np.arctan2(RIM[:, 0], -RIM[:, 2])
_o = np.argsort(RIM_ANGLE)
RIM_A, RIM_R, RIM_Y = RIM_ANGLE[_o], np.hypot(RIM[:, 0], RIM[:, 2])[_o], RIM[:, 1][_o]


def margin(q):
    """Share of the way from the shell's middle to its margin, the margin's radius there and its height."""
    a = np.arctan2(q[:, 0], -q[:, 2])
    r = np.hypot(q[:, 0], q[:, 2])
    R = np.interp(a, RIM_A, RIM_R, period=2 * math.pi)
    return r / R, R, np.interp(a, RIM_A, RIM_Y, period=2 * math.pi)


# the spines of the shell's front side edges, small to great: share of the rim, length, radius
EDGE = [(0.200, 0.20, 0.070), (0.255, 0.24, 0.080), (0.310, 0.27, 0.088), (0.368, 0.31, 0.096), (0.435, 0.42, 0.125), (0.505, 0.20, 0.075)]
FRONT = [(0.095, 0.21, 0.075), (0.024, 0.25, 0.070)]
EYES = [(V(s * 0.270, 1.24, -0.76), V(s * 0.325, 1.445, -0.93)) for s in (1, -1)]


def tubercles():
    """Knobs on the shell's lobes (x, z, radius), on both sides, never quite even."""
    out = []
    rows = [(0.16, -0.52, 0.045), (0.36, -0.50, 0.05), (0.56, -0.40, 0.055), (0.30, -0.28, 0.06), (0.78, -0.22, 0.06),
            (0.52, -0.16, 0.065), (0.92, 0.02, 0.055), (0.66, 0.06, 0.07), (0.80, 0.26, 0.055), (0.54, 0.34, 0.06),
            (0.66, 0.50, 0.045), (0.16, 0.20, 0.055), (0.15, 0.46, 0.05), (0.38, 0.62, 0.045), (0.14, 0.70, 0.035)]
    for x, z, r in rows:
        for s in (1, -1):
            j = RNG.normal(0, 0.022, 2)
            out.append((s * x + j[0], z + j[1], r * RNG.uniform(0.8, 1.2)))
    return out


KNOBS = tubercles()


def dome(q):
    """The shell's upper face over its middle, its lower face under (heights at a point), before the knobs."""
    u, _, y = margin(q)
    x, z = q[:, 0], q[:, 2]
    ax = np.abs(x)
    g = lambda cx, cz, sx, sz: np.exp(-((ax - cx) / sx) ** 2 - ((z - cz) / sz) ** 2)
    body = np.sqrt(np.clip(1 - np.clip(u, 0, 1) ** 2.4, 0, 1))
    top = y + 0.05 + 0.33 * body + 0.15 * g(0.0, -0.28, 0.30, 0.24) + 0.13 * g(0.60, 0.08, 0.30, 0.40) + 0.13 * g(0, 0.44, 0.17, 0.24) + 0.05 * g(0.42, -0.48, 0.18, 0.16)
    # broad planes meeting in soft creases, as if chipped
    top = top + 0.075 * (0.22 - np.abs(noise(np.stack([x, 0 * x, z], 1), 2.9, 8))) * body
    # the grooves between the lobes: an H about the middle
    groove = np.exp(-((ax - (0.25 + 0.16 * np.abs(z - 0.18))) / 0.045) ** 2) * np.exp(-((z - 0.2) / 0.42) ** 4)
    neck = np.exp(-((z - 0.09 + 0.36 * ax) / 0.045) ** 2) * np.exp(-(x / 0.72) ** 4)
    top = top - (0.075 * groove + 0.07 * neck) * body
    return top, y - 0.05 - 0.10 * body, u


def shell_f(p):
    q = p - C
    u, R, _ = margin(q)
    top, low, _ = dome(q)
    d = smax(q[:, 1] - top, low - q[:, 1], 0.05)
    d = smax(d * 0.8, (u - 1) * R * 0.85, 0.05)
    for x, z, r in KNOBS:
        near = (np.abs(q[:, 0] - x) < 0.25) & (np.abs(q[:, 2] - z) < 0.25)
        if near.any():
            t = dome(np.array([[x, 0, z]]))[0][0]
            d[near] = smin(d[near], np.linalg.norm(q[near] - V(x, t - 0.35 * r, z), axis=1) - r, 0.035)
    for spines, front in ((EDGE, False), (FRONT, True)):
        for t, length, r in spines:
            a, b = rim(t), rim(t + 0.01)
            tan = unit(b - a)
            outw = V(0, 0, -1.0) if front else unit(V(-tan[2], 0, tan[0]))
            if not front and outw @ a < 0:
                outw = -outw
            dirv = unit(outw + (V(0, 0.42, 0) if front else V(0, 0.16, -0.55)))
            for s in (1, -1):
                m = V(s, 1, 1)
                base = C + (a - outw * 0.06) * m
                pts = bezier(base, base + dirv * m * length * 0.6, base + (dirv * (length + 0.06) + V(0, 0.05, -0.05)) * m, 4)
                d = smin(d, curve(p, pts, [r, r * 0.8, r * 0.45, 0.012], 0.02), 0.04)
    # the eye sockets, a brow over each
    for a, b in EYES:
        d = smax(d, -cone(p, a + V(0, 0.02, -0.04), b, 0.115, 0.15), 0.04)
    # weathering: broad dents, a fine grain, pits
    d = d + 0.016 * fbm(p, 3.2, 1, 2) + 0.006 * fbm(p, 14, 2, 2)
    pits = np.clip(noise(p, 11, 5) - 0.45, 0, 1)
    return d + 0.03 * pits * (q[:, 1] > 0.05)


def belly_f(p):
    """The pale underside: the breast plates, the tail flap folded under them, the legs' sockets, the face."""
    d = ellipsoid(p, V(0, 1.0, 0.06), (0.84, 0.33, 0.70))
    d = smin(d, ellipsoid(p, V(0, 0.90, 0.20), (0.44, 0.27, 0.62)), 0.08)
    q = p.copy()
    q[:, 0] = np.abs(q[:, 0])
    for z in (-0.18, 0.12, 0.42):  # the plates' seams, one between two legs
        d = d + 0.022 * np.exp(-((q[:, 2] - z - 0.16 * q[:, 0]) / 0.022) ** 2)
    for i, (h, k, _) in LEGS.items():
        dirv = unit(k - h)
        d = smin(d, cone(q, h - dirv * 0.30, h - dirv * 0.02, 0.17, 0.175), 0.05)
    flap = ellipsoid(p, V(0, 0.80, 0.34), (0.25, 0.20, 0.50))
    flap = flap + 0.012 * np.cos((p[:, 2]) * 2 * math.pi / 0.17) * (np.abs(p[:, 0]) < 0.4)
    d = np.minimum(d, flap)
    d = smin(d, cone(p, V(0.44, 0.98, -0.42), SHOULDER_R - unit(WRIST_R - SHOULDER_R) * 0.03, 0.21, 0.21), 0.05)
    d = smin(d, cone(p, V(-0.42, 0.98, -0.42), SHOULDER_L - unit(WRIST_L - SHOULDER_L) * 0.03, 0.18, 0.175), 0.05)
    # the face under the brow, hollowed where the mouth plates lie
    d = smin(d, ellipsoid(p, V(0, 1.03, -0.50), (0.46, 0.17, 0.26)), 0.05)
    return d + 0.008 * fbm(p, 6, 3, 2)


def body_f(p):
    return smin(shell_f(p), belly_f(p) , 0.02)


def mouth_f(p):
    """The two mouth plates like a pair of doors, a seam between them, a narrow one outside each."""
    q = p.copy()
    q[:, 0] = np.abs(q[:, 0])
    n = unit(V(0.22, -0.20, -1))
    ax = (V(1, 0, 0), unit(np.cross(n, V(1, 0, 0))), n)
    c = V(0.120, 0.96, -0.740)
    d = ellipsoid(q, c, (0.140, 0.185, 0.070), ax)
    d = smax(d, -(ellipsoid(q, c + V(0.0, 0.02, -0.095), (0.055, 0.15, 0.04), ax)), 0.03)
    d = np.minimum(d, ellipsoid(q, V(0.315, 0.99, -0.665), (0.075, 0.19, 0.07), ax))
    d = smax(d, 0.012 - q[:, 0], 0.015)
    return d + 0.004 * fbm(p, 12, 4, 2)


def eye_f(i):
    a, b = EYES[i]

    def f(p):
        up = unit(b - a)
        d = curve(p, [a - V(0, 0.03, -0.08), a + (b - a) * 0.55, b], [0.110, 0.092, 0.094], 0.03)
        d = d + 0.012 * ring(p, a + (b - a) * 0.62, up, 0.022)
        # the eye: a long bead capped by the stalk behind and above
        side = unit(np.cross(up, V(0, 0, -1)))
        return smin(d, ellipsoid(p, b + up * 0.055 + V(0, 0, -0.018), (0.088, 0.108, 0.088), (side, up, np.cross(side, up))), 0.008)
    return f


def leg_f(i, seg):
    h, k, a, t = leg_points(i, 1)
    flat = unit(np.cross(k - h, V(0, 1, 0)))  # across the leg's plane
    size = {1: 1.0, 2: 1.06, 3: 1.04, 4: 0.92}[i]
    out = unit(V(t[0] - h[0], 0, t[2] - h[2]))
    if seg == 0:
        ax = unit(k - h)
        up = unit(np.cross(flat, ax)) * (1 if np.cross(flat, ax)[1] > 0 else -1)

        def f(p):
            L = np.linalg.norm(k - h)
            d = curve(p, [h, h + ax * L * 0.30 + up * 0.03, h + ax * L * 0.70 + up * 0.04, k - ax * 0.04],
                      [0.120 * size, 0.205 * size, 0.185 * size, 0.100 * size], 0.05, flat, 1.55)
            d = d + 0.020 * ring(p, k - ax * 0.24, ax, 0.022)
            # a keel on top, thorns along it
            for j, u in enumerate((0.34, 0.56, 0.78)):
                b = h + ax * L * u + up * 0.16 * size
                d = smin(d, cone(p, b, b + unit(ax * 0.8 + up) * (0.16 - 0.01 * j), 0.052, 0.008), 0.03)
            return d + 0.008 * fbm(p, 7, i, 2) + 0.004 * noise(p, 26, i)
    elif seg == 1:
        ax = unit(a - k)
        up = unit(out - ax * (out @ ax))

        def f(p):
            L = np.linalg.norm(a - k)
            # the short knee piece, a seam, the long flat shin with its own cuff
            # (the ball stands about the joint itself: the thigh's end stays inside it however it turns)
            d = np.linalg.norm(p - k - up * 0.012, axis=1) - 0.152 * size
            d = smin(d, curve(p, [k, k + ax * L * 0.17 + up * 0.05], [0.135 * size, 0.158 * size], 0.04, flat, 1.3), 0.03)
            shin = curve(p, [k + ax * L * 0.30 + up * 0.02, k + ax * L * 0.55 + up * 0.045, a - ax * 0.02], [0.115 * size, 0.170 * size, 0.080 * size], 0.05, flat, 1.75)
            d = smin(d, shin, 0.02)
            b = k + ax * L * 0.10 + up * 0.13 * size
            d = smin(d, cone(p, b, b + unit(ax * 0.7 + up) * 0.13, 0.045, 0.007), 0.025)
            for j, u in enumerate((0.42, 0.60, 0.77)):
                b = k + ax * L * u + up * (0.17 - 0.012 * j) * size
                d = smin(d, cone(p, b, b + unit(ax * 1.0 + up) * 0.085, 0.030, 0.006), 0.02)
            side = np.abs((p - k) @ flat)
            line = np.exp(-(((p - k) @ up - 0.03) / 0.024) ** 2) * (side > 0.04)
            return d + 0.013 * line + 0.007 * fbm(p, 8, 10 + i, 2)
    else:
        ax = unit(t - a)
        up = unit(out - ax * (out @ ax))

        def f(p):
            L = np.linalg.norm(t - a)
            d = curve(p, [a, a + ax * L * 0.18 + up * 0.03, a + ax * L * 0.60 + up * 0.05, t - ax * 0.012],
                      [0.100 * size, 0.105 * size, 0.062 * size, 0.012], 0.05, flat, 1.35)
            d = smin(d, np.linalg.norm(p - a, axis=1) - 0.118 * size, 0.03)
            side = np.abs((p - a) @ flat)
            line = np.exp(-(((p - a) @ up - 0.03) / 0.016) ** 2) * (side > 0.025)
            return d + 0.010 * line + 0.005 * fbm(p, 9, 20 + i, 2)
    return f


def arm_f(sh, wr, big, s):
    ax = unit(wr - sh)
    flat = unit(np.cross(ax, V(0, 1, 0)))
    up = unit(np.cross(flat, ax)) * (1 if np.cross(flat, ax)[1] > 0 else -1)
    L = np.linalg.norm(wr - sh)
    outw = V(s, 0, 0) - ax * (V(s, 0, 0) @ ax)
    outw = unit(outw)

    def f(p):
        d = curve(p, [sh, sh + ax * L * 0.48], [0.155 * big, 0.205 * big], 0.05, flat, 1.2)
        d = d + 0.02 * ring(p, sh + ax * L * 0.62, ax, 0.03)
        # the wrist: a knob of its own
        d = smin(d, ellipsoid(p, wr - ax * 0.05 * big, (0.235 * big, 0.22 * big, 0.22 * big), (ax, up, flat)), 0.03)
        for b, v, l in ((sh + ax * L * 0.30 + up * 0.15 * big, up + ax * 0.5, 0.13), (sh + ax * L * 0.62 + up * 0.17 * big, up + ax * 0.5, 0.15),
                        (wr + outw * 0.16 * big + up * 0.08, outw + up * 0.4, 0.17), (wr + up * 0.17 * big, up + ax * 0.2, 0.13)):
            d = smin(d, cone(p, b, b + unit(v) * l * big, 0.055 * big, 0.01), 0.035)
        return d + 0.010 * fbm(p, 6, 31 + s, 2) + 0.004 * noise(p, 24, 3)
    return f


def crusher_f(p):
    return palm_f((p - WRIST_R) / BIG + WRIST_R) * BIG


def finger_f(p):
    return thumb_f((p - WRIST_R) / BIG + WRIST_R) * BIG


def planed(p, c, r, axes, amount):
    """An ellipsoid cut to broad planes."""
    d = ellipsoid(p, c, r, axes)
    q = np.stack([(p - c) @ a for a in axes], 1)
    poly = np.full(len(p), -9.0)
    for a, b in ((0, 90), (35, 50), (35, 130), (0, 50), (0, 130), (35, 0), (35, 180), (68, 90), (90, 90)):
        t, f = math.radians(a), math.radians(b)
        for s in (1, -1):
            for w in (1, -1):
                n = V(math.cos(f) * math.cos(t), w * math.sin(t), s * math.sin(f) * math.cos(t)) if a else V(math.cos(f), 0, s * math.sin(f))
                n = unit(n)
                h = np.linalg.norm(n * r) * 0.965
                poly = np.maximum(poly, q @ n - h)
    return d + amount * (np.maximum(poly, d) - d)


def palm_f(p):
    o, ax = WRIST_R, FR
    P = lambda f, u, s=0.0: on(o, ax, f, u, s)
    d = planed(p, P(0.47, 0.03), V(0.51, 0.40, 0.265), ax, 0.8)
    d = smin(d, ellipsoid(p, P(0.05, 0.0), (0.20, 0.17, 0.16), ax), 0.07)
    d = smin(d, ellipsoid(p, P(0.74, -0.11), (0.30, 0.25, 0.20), ax), 0.08)
    # the fixed finger, bent up at its tip
    d = smin(d, curve(p, [P(0.78, -0.13), P(1.02, -0.18), P(1.24, -0.13), P(1.41, 0.00)], [0.215, 0.165, 0.115, 0.030], 0.05, ax[2], 1.15), 0.06)
    for f, u, r in ((0.90, 0.015, 0.080), (1.03, -0.015, 0.075), (1.16, -0.020, 0.058), (1.26, 0.005, 0.04)):
        d = smin(d, np.linalg.norm(p - P(f, u), axis=1) - r, 0.02)
    # the socket of the moving finger
    d = smax(d, -(np.linalg.norm(p - P(0.86, 0.17), axis=1) - 0.185), 0.04)
    # a crest of knobs over the back, two rows on each face
    for f, u, s, r in ((0.14, 0.24, 0, 0.055), (0.29, 0.35, 0, 0.065), (0.46, 0.41, 0, 0.07), (0.62, 0.375, 0, 0.06),
                       (0.34, 0.20, 0.22, 0.055), (0.54, 0.15, 0.235, 0.06), (0.42, -0.05, 0.245, 0.05), (0.66, -0.06, 0.225, 0.05), (0.24, 0.02, 0.19, 0.045),
                       (0.34, 0.20, -0.22, 0.055), (0.54, 0.15, -0.235, 0.06), (0.42, -0.05, -0.245, 0.05), (0.66, -0.06, -0.225, 0.05), (0.24, 0.02, -0.19, 0.045)):
        d = smin(d, np.linalg.norm(p - P(f, u, s), axis=1) - r, 0.035)
    return d + 0.012 * fbm(p, 4.5, 41, 2) + 0.005 * fbm(p, 17, 42, 2)


def thumb_f(p):
    o, ax = WRIST_R, FR
    P = lambda f, u, s=0.0: on(o, ax, f, u, s)
    d = curve(p, [P(0.80, 0.17), P(0.93, 0.345), P(1.13, 0.365), P(1.31, 0.255), P(1.40, 0.115)], [0.150, 0.155, 0.130, 0.088, 0.028], 0.05, ax[2], 1.2)
    for f, u, r in ((0.95, 0.20, 0.06), (1.07, 0.225, 0.058), (1.19, 0.21, 0.045)):
        d = smin(d, np.linalg.norm(p - P(f, u), axis=1) - r, 0.02)
    for f, u in ((0.90, 0.49), (1.06, 0.50), (1.20, 0.44)):
        d = smin(d, np.linalg.norm(p - P(f, u), axis=1) - 0.045, 0.03)
    return d + 0.008 * fbm(p, 6, 51, 2)


def cutter_f(p):
    return slim_f((p - WRIST_L) / CUT + WRIST_L) * CUT


def slim_f(p):
    o, ax = WRIST_L, FL
    P = lambda f, u, s=0.0: on(o, ax, f, u, s)
    L = 1.07
    d = planed(p, P(0.32, 0.02), V(0.36, 0.225, 0.165), ax, 0.8)
    d = smin(d, ellipsoid(p, P(0.04, 0.0), (0.15, 0.14, 0.13), ax), 0.07)
    d = smin(d, curve(p, [P(0.52, -0.08), P(0.76, -0.135), P(L - 0.02, -0.02)], [0.125, 0.085, 0.018], 0.05, ax[2], 1.25), 0.05)
    fing = curve(p, [P(0.52, 0.10), P(0.68, 0.215), P(0.87, 0.200), P(L - 0.02, 0.075)], [0.11, 0.085, 0.062, 0.016], 0.05, ax[2], 1.25)
    d = smin(d, fing, 0.03)
    for f in (0.68, 0.76, 0.84, 0.92):  # saw teeth
        d = smin(d, cone(p, P(f, -0.080 + (f - 0.68) * 0.10), P(f, -0.020 + (f - 0.68) * 0.10), 0.03, 0.006), 0.012)
        d = smin(d, cone(p, P(f + 0.03, 0.155 - (f - 0.68) * 0.12), P(f + 0.03, 0.095 - (f - 0.68) * 0.12), 0.03, 0.006), 0.012)
    for f, u, s, r in ((0.22, 0.20, 0, 0.045), (0.40, 0.215, 0, 0.045), (0.30, 0.07, 0.135, 0.04), (0.30, 0.07, -0.135, 0.04)):
        d = smin(d, np.linalg.norm(p - P(f, u, s), axis=1) - r, 0.03)
    return d + 0.010 * fbm(p, 6, 61, 2) + 0.004 * noise(p, 24, 62)


def shell_top(x, z):
    """The shell's surface under a point, and the way out of it."""
    y = np.linspace(1.9, 1.0, 400)
    d = shell_f(np.stack([np.full(400, x), y, np.full(400, z)], 1))
    i = int(np.argmax(d < 0))
    p = V(x, y[i], z)
    e = 0.02
    g = np.array([shell_f((p + v)[None])[0] - shell_f((p - v)[None])[0] for v in np.eye(3) * e])
    return p, unit(g)


def feeler_mesh(s):
    """A whip of three sides from beside the mouth."""
    pts = bezier(V(s * 0.115, 1.10, -0.76), V(s * 0.16, 1.34, -1.12), V(s * 0.46, 1.30, -1.46), 6)
    verts, faces = [], []
    for i, c in enumerate(pts[:-1]):
        t = unit(pts[i + 1] - c)
        a = unit(np.cross(t, V(0, 1, 0)))
        b = np.cross(a, t)
        r = 0.030 * (1 - i / 6.5)
        verts += [c + (a * math.cos(k * 2.0944 + 0.5) + b * math.sin(k * 2.0944 + 0.5)) * r for k in range(3)]
    verts.append(pts[-1])
    n = len(pts) - 1
    for i in range(n - 1):
        for j in range(3):
            k = (j + 1) % 3
            faces += [(3 * i + j, 3 * i + 3 + j, 3 * i + 3 + k), (3 * i + j, 3 * i + 3 + k, 3 * i + k)]
    faces += [(3 * n - 3 + j, 3 * n, 3 * n - 3 + (j + 1) % 3) for j in range(3)] + [(0, 1, 2)]
    v, f = np.array(verts), np.array(faces)
    return v, f if volume(v, f) > 0 else f[:, ::-1]


# x, z, radius, height
BARNACLES = [(0.40, 0.50, 0.150, 0.15), (0.60, 0.42, 0.110, 0.11), (0.27, 0.66, 0.105, 0.09), (0.50, 0.64, 0.075, 0.07),
             (-0.92, -0.16, 0.125, 0.12), (-0.80, 0.03, 0.090, 0.09), (-0.72, -0.24, 0.070, 0.06)]


def barnacle_f(x, z, r, h):
    p0, n = shell_top(x, z)
    side = unit(np.cross(n, V(0.3, 0.1, 1)))
    third = np.cross(n, side)

    def f(p):
        q = p - p0 + n * 0.035
        y = q @ n
        a = np.arctan2(q @ side, q @ third)
        rad = np.linalg.norm(q - np.multiply.outer(y, n), axis=1)
        ribs = 1 + 0.07 * np.cos(6 * a) + 0.03 * np.cos(11 * a + 1)
        R = r * ribs * (1 - 0.52 * np.clip(y / (h + 0.035), 0, 1.2) ** 0.8)
        d = smax((rad - R) * 0.8, smax(y - h - 0.035, -y, 0.01), 0.012)
        return smax(d, -smax((rad - r * 0.30), h * 0.35 + 0.035 - y, 0.012), 0.015)
    return f


# weed: strips laid on the shell: start x, z, heading (deg, 0 = to the back), length, width
WEED = [(-0.26, 0.34, 6, 0.86, 0.150), (-0.42, 0.28, -16, 0.72, 0.125), (-0.12, 0.44, 24, 0.66, 0.105), (-0.54, 0.38, -38, 0.60, 0.110)]


def weed_mesh(x, z, heading, length, width):
    """A closed strip following the shell and hanging over its edge."""
    n = 6
    a = math.radians(heading)
    step = V(math.sin(a), 0, math.cos(a)) * length / n
    pos, nrm = [], []
    fall = 0.0
    p = V(x, 0, z)
    for i in range(n + 1):
        u = margin((p - C)[None])[0][0]
        if u < 0.93:
            q, g = shell_top(p[0], p[2])
            last = q
        else:
            fall += length / n
            q = last + V(0, -fall * 0.92, 0) + unit(V(p[0], 0, p[2] - C[2])) * (0.05 + 0.10 * min(1, fall / 0.12))
            g = unit(V(p[0], 0.15, p[2] - C[2]))
        pos.append(q + g * (0.018 + 0.012 * math.sin(i * 2.1)))
        nrm.append(g)
        p = p + step + V(math.cos(a), 0, -math.sin(a)) * 0.03 * math.sin(i * 1.7 + x * 9)
    verts, faces = [], []
    for i in range(n + 1):
        t = unit(pos[min(i + 1, n)] - pos[max(i - 1, 0)])
        s = unit(np.cross(t, nrm[i]))
        w = width * 0.5 * (0.75 + 0.45 * math.sin(math.pi * (0.15 + 0.8 * i / n))) * (1 if i < n else 0.35) * (1 + 0.18 * (-1) ** i)
        th = 0.014
        for su, sn in ((-w, -th), (w, -th), (w, th), (-w, th)):
            verts.append(pos[i] + s * su + nrm[i] * (sn + (0.012 if abs(sn) == th and sn > 0 else 0)))
    for i in range(n):
        a0, b0 = 4 * i, 4 * (i + 1)
        for j in range(4):
            k = (j + 1) % 4
            faces += [(a0 + j, b0 + j, b0 + k), (a0 + j, b0 + k, a0 + k)]
    faces += [(0, 1, 2), (0, 2, 3), (4 * n, 4 * n + 2, 4 * n + 1), (4 * n, 4 * n + 3, 4 * n + 2)]
    v, f = np.array(verts), np.array(faces)
    if volume(v, f) < 0:
        f = f[:, ::-1]
    return v, f


def pieces():
    """(name, bone, kind, distance function, box, grid step, triangles)"""
    out = [
        ("body", "Body", "shell", body_f, (V(-1.75, 0.45, -1.3), V(1.75, 1.98, 1.15)), 0.016, 2540),
        ("mouth", "Body", "mouth", mouth_f, (V(-0.45, 0.6, -1.0), V(0.45, 1.3, -0.4)), 0.010, 180),
    ]
    for i in (0, 1):
        a, b = EYES[i]
        out.append((f"eye{i}", "Body", "eye", eye_f(i), (np.minimum(a, b) - 0.22, np.maximum(a, b) + 0.22), 0.008, 104))
    for i in LEGS:
        pts = leg_points(i, 1)
        for seg, tris in ((0, 128), (1, 112), (2, 72)):
            lo, hi = np.minimum(pts[seg], pts[seg + 1]) - 0.32, np.maximum(pts[seg], pts[seg + 1]) + 0.32
            out.append((f"leg{i}{seg}", f"R{i}_" + ("Hip", "Knee", "Ankle")[seg], ("merus", "shin", "claw")[seg], leg_f(i, seg), (lo, hi), 0.012, tris))
    for name, sh, wr, big, s, tris in (("armR", SHOULDER_R, WRIST_R, 1.0, 1, 230), ("armL", SHOULDER_L, WRIST_L, 0.80, -1, 200)):
        out.append((name, "ArmR" if s > 0 else "ArmL", "arm", arm_f(sh, wr, big, s), (np.minimum(sh, wr) - 0.45, np.maximum(sh, wr) + 0.45), 0.012, tris))
    out.append(("clawR", "ClawR", "clawR", crusher_f, (np.minimum(WRIST_R, TIP_R) - 0.7, np.maximum(WRIST_R, TIP_R) + 0.7), 0.013, 700))
    out.append(("fingerR", "ClawR_Finger", "fingerR", finger_f, (np.minimum(HINGE_R, TIP_R) - 0.5, np.maximum(HINGE_R, TIP_R) + 0.6), 0.011, 240))
    out.append(("clawL", "ClawL", "clawL", cutter_f, (np.minimum(WRIST_L, TIP_L) - 0.5, np.maximum(WRIST_L, TIP_L) + 0.5), 0.010, 460))
    for i, b in enumerate(BARNACLES):
        p, _ = shell_top(b[0], b[1])
        out.append((f"barnacle{i}", "Body", "barnacle", barnacle_f(*b), (p - 0.3, p + 0.3), 0.007, 50 if b[2] > 0.07 else 36))
    return out


# ------------------------------------------------------------------ meshing

def volume(v, f):
    a, b, c = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]
    return float((a * np.cross(b, c)).sum() / 6)


def evaluate(f, p):
    out = np.empty(len(p))
    for i in range(0, len(p), 200000):
        out[i:i + 200000] = f(p[i:i + 200000])
    return out


def surface(f, box, h):
    """Surface nets: one vertex a cell the surface crosses, a quad for each crossed edge; closed, facing out."""
    lo, hi = box
    n = np.ceil((hi - lo) / h).astype(int) + 1
    axes = [lo[i] + h * np.arange(n[i]) for i in range(3)]
    G = np.stack(np.meshgrid(*axes, indexing="ij"), -1).reshape(-1, 3)
    D = evaluate(f, G).reshape(n)
    for i in range(3):  # never open at the box's side
        s = [slice(None)] * 3
        for e in (0, -1):
            s[i] = e
            if (D[tuple(s)] < 0).any():
                sys.exit(f"the box cuts the piece: axis {i} end {e}")
    ins = D < 0
    total, count = np.zeros((*(n - 1), 3)), np.zeros(n - 1)
    I = np.stack(np.meshgrid(*[np.arange(k) for k in n], indexing="ij"), -1).astype(float)
    for ax in range(3):
        a = [slice(None)] * 3
        b = [slice(None)] * 3
        a[ax], b[ax] = slice(0, -1), slice(1, None)
        da, db = D[tuple(a)], D[tuple(b)]
        cross = ins[tuple(a)] != ins[tuple(b)]
        t = np.where(cross, da / np.where(cross, da - db, 1), 0)
        pos = I[tuple(a)].copy()
        pos[..., ax] += t
        o1, o2 = [k for k in range(3) if k != ax]
        for u in (0, 1):
            for w in (0, 1):
                s = [slice(None)] * 3
                s[o1] = slice(u, n[o1] - 1 + u)
                s[o2] = slice(w, n[o2] - 1 + w)
                m = cross[tuple(s)]
                total += pos[tuple(s)] * m[..., None]
                count += m
    used = count > 0
    ix = np.full(n - 1, -1)
    ix[used] = np.arange(used.sum())
    P = lo + h * total[used] / count[used][:, None]
    quads = []
    for ax in range(3):
        o1, o2 = (ax + 1) % 3, (ax + 2) % 3
        a = [slice(None)] * 3
        b = [slice(None)] * 3
        a[ax], b[ax] = slice(0, -1), slice(1, None)
        ia, ib = ins[tuple(a)], ins[tuple(b)]
        for flip, hit in ((False, ia & ~ib), (True, ~ia & ib)):
            c = np.argwhere(hit)
            c = c[(c[:, o1] > 0) & (c[:, o2] > 0)]

            def cell(d1, d2):
                q = c.copy()
                q[:, o1] -= d1
                q[:, o2] -= d2
                return ix[q[:, 0], q[:, 1], q[:, 2]]
            q = np.stack([cell(1, 1), cell(0, 1), cell(0, 0), cell(1, 0)], 1)
            quads.append(q[:, ::-1] if flip else q)
    Q = np.concatenate(quads)
    for _ in range(2):  # onto the surface itself
        g = gradient(f, P)
        d = evaluate(f, P)
        P = P - np.clip(d / np.maximum((g * g).sum(1), 0.05), -h, h)[:, None] * g
    return P, Q


def gradient(f, p, e=0.004):
    return np.stack([(evaluate(f, p + v) - evaluate(f, p - v)) / (2 * e) for v in np.eye(3) * e], 1)


# ------------------------------------------------------------------ paint

def rgb(h):
    c = np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)]) / 255
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def mix(a, b, t):
    return a + (b - a) * np.clip(t, 0, 1)[:, None]


def step(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


RUST, RUST_LIGHT, RUST_DARK, PLUM = rgb("#78301F"), rgb("#9C4A2E"), rgb("#36150F"), rgb("#43202A")
UMBER = rgb("#47271E")
PALE, PALE_DARK, TIP, WEAR = rgb("#D2B48A"), rgb("#8C6446"), rgb("#1F1614"), rgb("#CC9468")
ALGAE, CHALK, CHALK_DARK, EYE = rgb("#55602F"), rgb("#BDB6A4"), rgb("#6E675A"), rgb("#0C0A0B")
WEED_A, WEED_B = rgb("#2C3318"), rgb("#6A6430")


def bends(p, q):
    """How far each vertex stands out of its surroundings (+ ridges, - grooves), over about 3 and 12 cells."""
    n = len(p)
    e = np.concatenate([q[:, [0, 1]], q[:, [1, 2]], q[:, [2, 3]], q[:, [3, 0]]])
    e = np.concatenate([e, e[:, ::-1]])
    deg = np.bincount(e[:, 0], minlength=n)[:, None]
    s = p
    out = []
    for i in range(1, 25):
        s = np.stack([np.bincount(e[:, 0], s[e[:, 1], k], n) for k in range(3)], 1) / deg
        if i in (4, 24):
            out.append(s)
    return [p - o for o in out]


def paint(kind, p, n, q, shade):
    lap = [(b * n).sum(1) for b in bends(p, q)]
    h = np.linalg.norm(p[q[:, 0]] - p[q[:, 1]], axis=1).mean()
    ridge = np.clip(lap[0] / (0.35 * h), -1, 1)
    broad = np.clip(lap[1] / (1.6 * h), -1, 1)
    big, mid, fine = fbm(p, 1.7, 71), fbm(p, 5.5, 72), fbm(p, 21, 73, 2)

    def rust(lift):
        c = mix(np.tile(RUST, (len(p), 1)), RUST_LIGHT, 0.45 + 0.9 * lift + 0.5 * mid)
        c = mix(c, PLUM, step(big + 0.35 * mid, 0.05, 0.55) * 0.65)
        c = mix(c, RUST_DARK, step(fine + 0.5 * mid, 0.18, 0.6) * 0.45)
        c = mix(c, RUST_DARK, np.clip(-broad, 0, 1) * 0.85)
        c = mix(c, WEAR, np.clip(broad * 0.55 + ridge * 0.5 + 0.35 * fine - 0.22, 0, 1) * 0.8)
        return c

    rough = np.full(len(p), 0.62)
    if kind == "shell":
        qy = p - C
        u = margin(qy)[0]
        c = rust(0.25 * step(qy[:, 1], 0.05, 0.4) - 0.1)
        # old shell: burnt umber over the lobes, the rust left bright along the margin
        c = mix(c, UMBER, np.clip((1 - step(u, 0.55, 1.0)) * (0.62 + 0.5 * mid) + 0.35 * step(big, 0.1, 0.5), 0, 0.85))
        c = mix(c, WEAR, np.clip(broad * 0.7 + ridge * 0.6 - 0.15, 0, 1) * 0.55)
        # freckles, the paler margin, the underside of the rim
        c = mix(c, WEAR, step(noise(p, 15, 80), 0.55, 0.8) * 0.4)
        c = mix(c, PALE, step(-n[:, 1], 0.05, 0.6) * 0.85)
        under = step(shell_f(p) - belly_f(p), -0.01, 0.03)
        b = mix(np.tile(PALE, (len(p), 1)), PALE_DARK, 0.15 + 0.7 * mid + 1.2 * np.clip(-broad, 0, 1) + 0.5 * np.clip(-ridge, 0, 1))
        b = mix(b, RUST, step(np.hypot(p[:, 0], p[:, 2] * 1.05), 0.66, 0.95) * 0.75)
        b = mix(b, RUST_DARK, step(-p[:, 2], 0.55, 0.72) * step(p[:, 1], 1.0, 1.1) * 0.8)  # the shadowed face
        # spine tips burnt dark
        c = mix(c, TIP, step(u, 1.07, 1.24) * 0.8)
        grow = step(fbm(p, 2.6, 90) + 0.35 * fbm(p, 12, 91) - 0.5 * np.clip(broad, 0, 1), 0.02, 0.4) * step(qy[:, 2] + 0.25 * np.abs(qy[:, 0]), -0.05, 0.6) * step(n[:, 1], 0.2, 0.7)
        c = mix(c, ALGAE, grow * 0.7)
        c = mix(c, b, under)
    elif kind == "mouth":
        c = mix(np.tile(PALE, (len(p), 1)), PALE_DARK, 0.25 + 0.7 * mid + np.clip(-broad, 0, 1))
        c = mix(c, PALE_DARK, 0.45 + 0.4 * mid)
        c = mix(c, RUST_DARK, step(p[:, 1] + 0.05 * mid, 0.90, 1.10) * 0.75)
        c = mix(c, RUST, step(np.abs(p[:, 0]), 0.18, 0.26) * 0.6)
        rough += 0.08
    elif kind == "eye":
        a, b = EYES[0] if p[:, 0].mean() > 0 else EYES[1]
        t = (p - a) @ unit(b - a) / np.linalg.norm(b - a)
        ball = step(t + 0.35 * (-(p[:, 2] - b[2])) / 0.09 * 0.5, 1.02, 1.10)
        c = mix(rust(0.1), RUST_DARK, ball)
        # an amber ring, the dark bead, a glint painted high on it (the game has no gloss of its own)
        eye = mix(np.tile(EYE, (len(p), 1)), rgb("#8A5A1E"), 1 - step(t, 1.05, 1.22))
        top = b + unit(b - a) * 0.055 + V(0, 0, -0.018)
        glint = unit(V(0.25 * (1 if a[0] > 0 else -1), 0.75, -0.75))
        dirn = (p - top) / np.maximum(np.linalg.norm(p - top, axis=1, keepdims=True), 1e-6)
        eye = mix(eye, rgb("#C9D2D6"), step(dirn @ glint, 0.965, 0.99) * 0.6)
        c = mix(c, eye, ball)
    elif kind in ("merus", "shin", "claw"):
        c = rust(0.05)
        i = [k for k in LEGS if np.linalg.norm(p.mean(0) - leg_points(k, 1)[1]) < 1.2]
        i = min(LEGS, key=lambda k: min(np.linalg.norm(p.mean(0) - 0.5 * (leg_points(k, 1)[j] + leg_points(k, 1)[j + 1])) for j in range(3)))
        a, b = leg_points(i, 1)[{"merus": 0, "shin": 1, "claw": 2}[kind]:][:2]
        t = (p - a) @ unit(b - a) / np.linalg.norm(b - a)
        # pale bands by the joints, the underside pale
        c = mix(c, PLUM, {"merus": 0.22, "shin": 0.5, "claw": 0.55}[kind] + 0.25 * mid)
        if kind != "claw":
            c = mix(c, WEAR, step(t, 0.84, 0.92) * 0.18)
            c = mix(c, RUST_DARK, np.exp(-((t - {"merus": 0.74, "shin": 0.25}[kind]) / 0.03) ** 2) * 0.7)
        if kind != "merus":  # the ball of the joint rubbed pale
            c = mix(c, WEAR, (1 - step(np.linalg.norm(p - a, axis=1), 0.13, 0.22)) * step(ridge + mid, -0.3, 0.5) * 0.35)
        c = mix(c, PALE, step(-n[:, 1], 0.25, 0.9) * (0.7 if kind == "merus" else 0.35))
        c = mix(c, RUST_DARK, (1 - step(t, 0.02, 0.18)) * 0.5)
        if kind == "claw":
            c = mix(c, TIP, step(t + 0.05 * mid, 0.42, 0.72))
    elif kind == "arm":
        c = rust(0.1)
        c = mix(c, PALE, step(-n[:, 1], 0.2, 0.8) * 0.75)
    elif kind in ("clawR", "fingerR", "clawL"):
        o, ax, L = (WRIST_L, FL, LEN_L) if kind == "clawL" else (WRIST_R, FR, LEN_R)
        f = (p - o) @ ax[0] / L
        up = (p - o) @ ax[1]
        c = rust(0.22)
        # the belly side of the palm, cream
        c = mix(c, PALE, step(-up + 0.05 * mid, 0.10, 0.30) * (1 - step(f, 0.5, 0.75)) * 0.8)
        edge = {"clawR": 0.66, "fingerR": 0.72, "clawL": 0.68}[kind]
        c = mix(c, TIP, step(f + 0.035 * mid + 0.02 * fine, edge, edge + 0.10) * 0.96)
        tip = f > edge + 0.08
        c = mix(c, rgb("#5B4A40"), np.clip(ridge, 0, 1) * 0.6 * tip)
        rough = np.where(tip, 0.38, rough)
    elif kind == "barnacle":
        c = mix(np.tile(CHALK, (len(p), 1)), CHALK_DARK, 0.3 + 0.6 * mid + 1.2 * np.clip(-broad, 0, 1) + 0.6 * np.clip(-ridge, 0, 1))
        c = mix(c, ALGAE, step(-shade, -0.6, -0.2) * 0.3)
        rough += 0.2
    # shade: the hollows and what the rest of the body keeps from the sky, the tint of the light in them warm
    s = np.clip(shade, 0, 1) ** 1.15
    k = 0.30 + 0.70 * s
    c = c * np.stack([k ** 0.85, k, k ** 1.05], 1)
    c = c * (0.90 + 0.14 * n[:, 1:2])  # a breath of light from above
    return np.clip(c, 0.002, 1), np.clip(rough + 0.08 * fine, 0.08, 1)


def total_f(parts, mirrored=True):
    """The whole crab's distance (coarse: for its shade)."""
    def near(p, f, lo, hi, d):
        m = ((p > lo - 0.3) & (p < hi + 0.3)).all(1)
        if m.any():
            d[m] = np.minimum(d[m], f(p[m]))

    def f(p):
        d = np.full(len(p), 0.5)
        for name, _, kind, g, (lo, hi), _, _ in parts:
            if kind == "barnacle":
                continue
            near(p, g, lo, hi, d)
            if name.startswith("leg"):
                near(p * V(-1, 1, 1), g, lo, hi, d)
        return d
    return f


def shading(parts, p, n):
    f = total_f(parts)
    occ, w = 0, 1.0
    for d in (0.03, 0.07, 0.14, 0.26):
        occ = occ + w * np.clip(d - evaluate(f, p + n * d), 0, d) / d
        w *= 0.72
    return 1 - np.clip(occ / 1.9, 0, 1)


# ------------------------------------------------------------------ Blender

def b3(p):
    p = np.asarray(p, float)
    return np.stack([p[..., 0], -p[..., 2], p[..., 1]], -1)


def mesh_object(bpy, name, v, f, smooth=True):
    me = bpy.data.meshes.new(name)
    me.from_pydata(b3(v).tolist(), [], f if isinstance(f, list) else f.tolist())
    me.polygons.foreach_set("use_smooth", [smooth] * len(me.polygons))
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def arrays(ob):
    me = ob.data
    v = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("co", v)
    v = v.reshape(-1, 3)
    me.calc_loop_triangles()
    t = np.empty(len(me.loop_triangles) * 3, int)
    me.loop_triangles.foreach_get("vertices", t)
    return np.stack([v[:, 0], v[:, 2], -v[:, 1]], 1), t.reshape(-1, 3)


def reduce(bpy, name, v, f, tris):
    ob = mesh_object(bpy, name, v, f)
    m = ob.modifiers.new("tri", "TRIANGULATE")
    m = ob.modifiers.new("dec", "DECIMATE")
    m.ratio = tris / (2 * len(f))
    m.use_collapse_triangulate = True
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    ob.modifiers.clear()
    ob.data = me
    out = arrays(ob)
    bpy.data.objects.remove(ob)
    return out


def check_solid(name, v, f):
    e = np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), 1)
    _, c = np.unique(e, axis=0, return_counts=True)
    if (c % 2).any():
        sys.exit(f"{name} is open: {(c % 2).sum()} edges")
    if volume(v, f) <= 0:
        sys.exit(f"{name} is turned inside out")


def build():
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    parts = pieces()
    done = []
    for name, bone, kind, f, box, h, tris in parts:
        v, q = surface(f, box, h)
        n = gradient(f, v)
        n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
        col, rough = paint(kind, v, n, q, shading(parts, v, n))
        lv, lf = reduce(bpy, name, v, q, tris)
        check_solid(name, lv, lf)
        done.append(dict(name=name, bone=bone, v=v, q=q, col=col, rough=rough, lv=lv, lf=lf))
        print(f"  {name}: {len(v)} fine vertices, {len(lf)} triangles", flush=True)
    for i, s in ((0, 1), (1, -1)):
        v, f = feeler_mesh(s)
        check_solid(f"feeler{i}", v, f)
        col = mix(np.tile(RUST_LIGHT, (len(v), 1)), RUST_DARK, np.arange(len(v)) / len(v))
        done.append(dict(name=f"feeler{i}", bone="Body", v=v, q=f, col=col, rough=np.full(len(v), 0.6), lv=v, lf=f))
    for i, w in enumerate(WEED):
        v, f = weed_mesh(*w)
        check_solid(f"weed{i}", v, f)
        t = (np.arange(len(v)) // 4) / 6
        col = mix(np.tile(WEED_A, (len(v), 1)), WEED_B, t * 0.7 + 0.35 * noise(v, 9, i))
        done.append(dict(name=f"weed{i}", bone="Body", v=v, q=f, col=col, rough=np.full(len(v), 0.45), lv=v, lf=f))

    # one unwrapped mesh of the pieces standing apart, so that the bake never sees a neighbour
    gap = lambda i: V((i % 7) * 5.0, 0, (i // 7) * 5.0)

    def joined(name, vk, fk):
        vs, fs, base = [], [], 0
        for i, d in enumerate(done):
            vs.append(d[vk] + gap(i))
            fs += (d[fk] + base).tolist()
            base += len(d[vk])
        return mesh_object(bpy, name, np.concatenate(vs), fs)
    fine, low = joined("fine", "v", "q"), joined("low", "lv", "lf")
    # denser texture where the eye goes
    bpy.context.view_layer.objects.active = low
    low.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(62), island_margin=0.0, area_weight=0.6, correct_aspect=True, scale_to_bounds=False)
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.average_islands_scale()
    bpy.ops.uv.pack_islands(rotate=True, margin_method="ADD", margin=0.0032, shape_method="CONCAVE")
    bpy.ops.object.mode_set(mode="OBJECT")
    uv = np.empty(len(low.data.loops) * 2)
    low.data.uv_layers[0].data.foreach_get("uv", uv)
    uv = uv.reshape(-1, 3, 2)

    a = fine.data.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
    a.data.foreach_set("color", np.concatenate([np.c_[d["col"], np.ones(len(d["col"]))] for d in done]).ravel())
    a = fine.data.attributes.new("Rough", "FLOAT", "POINT")
    a.data.foreach_set("value", np.concatenate([d["rough"] for d in done]))
    images = bake(bpy, fine, low)
    bpy.data.objects.remove(fine)
    bpy.data.objects.remove(low)

    # the crab put together: the left legs are the right ones mirrored
    bones = skeleton()
    names = [b[0] for b in bones]
    V_, F_, U_, W_ = [], [], [], []
    base = tri = 0
    for d in done:
        t = uv[tri:tri + len(d["lf"])]
        tri += len(d["lf"])
        copies = [(d["lv"], d["lf"], t, d["bone"])]
        if d["name"].startswith("leg"):
            i = int(d["name"][3])
            ang = math.radians(LEFT_TURN[i])
            c, s = math.cos(ang), math.sin(ang)
            o = LEGS[i][0] * V(-1, 1, 1)
            q = d["lv"] * V(-1, 1, 1) - o
            q = np.stack([q[:, 0] * c + q[:, 2] * s, q[:, 1], -q[:, 0] * s + q[:, 2] * c], 1) + o
            copies.append((q, d["lf"][:, ::-1], t[:, ::-1], "L" + d["bone"][1:]))
        for v, f, t, bone in copies:
            V_.append(v)
            F_.append(f + base)
            U_.append(t)
            W_.append(np.full(len(v), names.index(bone)))
            base += len(v)
    v, f, u, w = np.concatenate(V_), np.concatenate(F_), np.concatenate(U_), np.concatenate(W_)
    ground = v[:, 1].min()
    print(f"lowest point {ground:.4f}")

    data = bpy.data.armatures.new("Armature")
    arm = bpy.data.objects.new("Armature", data)
    sc.collection.objects.link(arm)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="EDIT")
    made = {}
    for name, parent, a, c in bones:
        eb = data.edit_bones.new(name)
        eb.head, eb.tail = b3(a), b3(c)
        if parent:
            eb.parent = made[parent]
        made[name] = eb
    bpy.ops.object.mode_set(mode="OBJECT")
    ob = mesh_object(bpy, NAME, v, f)
    layer = ob.data.uv_layers.new(name="UVMap")
    layer.data.foreach_set("uv", u.reshape(-1))
    for j, name in enumerate(names):
        g = ob.vertex_groups.new(name=name)
        g.add(np.nonzero(w == j)[0].tolist(), 1.0, "REPLACE")
    ob.data.materials.append(material(bpy, images))
    ob.modifiers.new("Armature", "ARMATURE").object = arm
    ob.parent = arm
    for o in sc.objects:
        o.select_set(o in (arm, ob))
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join("/tmp", NAME + "_model.blend"))
    bpy.ops.export_scene.fbx(filepath=f"{HERE}/{NAME}.fbx", use_selection=True, object_types={"ARMATURE", "MESH"}, apply_unit_scale=True,
                             apply_scale_options="FBX_SCALE_UNITS", axis_forward="-Z", axis_up="Y", add_leaf_bones=False,
                             use_armature_deform_only=False, bake_anim=False, mesh_smooth_type="FACE", path_mode="COPY", embed_textures=True)
    bpy.ops.export_scene.gltf(filepath=f"{HERE}/{NAME}.glb", export_format="GLB", use_selection=True, export_yup=True, export_animations=False)
    r = lambda p: [round(float(x), 5) for x in p]
    size, mid = v.max(0) - v.min(0), (v.max(0) + v.min(0)) / 2
    json.dump({"model": NAME, "source": "art/zespol/potwory/shoreCrab/build.py", "units": "studs", "size": r(size), "centre": r(mid),
               "bones": [{"name": n, "parent": p, "head": r(a), "tail": r(c)} for n, p, a, c in bones]}, open(DUMP, "w"), indent=1)
    shell = np.concatenate([d["lv"] for d in done if d["name"] == "body"])
    print(f"{NAME}: {len(f)} triangles, {len(v)} vertices, {len(bones)} bones; box {r(size)} centre {r(mid)}")
    print(f"  shell {r(shell.min(0))} .. {r(shell.max(0))}")


def material(bpy, images, only_colour=False):
    m = bpy.data.materials.new(NAME)
    m.use_nodes = True
    m.use_backface_culling = True
    nt = m.node_tree
    bs = nt.nodes["Principled BSDF"]
    t = nt.nodes.new("ShaderNodeTexImage")
    t.image = images["color"]
    nt.links.new(t.outputs["Color"], bs.inputs["Base Color"])
    n = nt.nodes.new("ShaderNodeTexImage")
    n.image = images["normal"]
    k = nt.nodes.new("ShaderNodeNormalMap")
    nt.links.new(n.outputs["Color"], k.inputs["Color"])
    nt.links.new(k.outputs["Normal"], bs.inputs["Normal"])
    bs.inputs["Roughness"].default_value = 0.6
    return m


def bake(bpy, fine, low):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    fm = bpy.data.materials.new("paint")
    fm.use_nodes = True
    nt = fm.node_tree
    N = nt.nodes
    out = N["Material Output"]
    col, em, geo = N.new("ShaderNodeAttribute"), N.new("ShaderNodeEmission"), N.new("ShaderNodeNewGeometry")
    col.attribute_name = "Col"
    # a grain finer than the vertices
    tex, tex2 = N.new("ShaderNodeTexNoise"), N.new("ShaderNodeTexNoise")
    tex.inputs["Scale"].default_value, tex.inputs["Detail"].default_value = 26, 4
    tex2.inputs["Scale"].default_value, tex2.inputs["Detail"].default_value = 75, 2
    mul = N.new("ShaderNodeMath")
    mul.operation = "ADD"
    rng = N.new("ShaderNodeMapRange")
    rng.inputs["From Min"].default_value, rng.inputs["From Max"].default_value = 0.7, 1.3
    rng.inputs["To Min"].default_value, rng.inputs["To Max"].default_value = 0.74, 1.24
    mx = N.new("ShaderNodeVectorMath")
    mx.operation = "SCALE"
    L = nt.links.new
    for t in (tex, tex2):
        L(geo.outputs["Position"], t.inputs["Vector"])
    L(tex.outputs["Fac"], mul.inputs[0])
    L(tex2.outputs["Fac"], mul.inputs[1])
    L(mul.outputs[0], rng.inputs["Value"])
    L(col.outputs["Color"], mx.inputs[0])
    L(rng.outputs[0], mx.inputs["Scale"])
    L(mx.outputs[0], em.inputs["Color"])
    # the same grain as relief
    bump = N.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = 0.35, 0.02
    L(mul.outputs[0], bump.inputs["Height"])
    L(bump.outputs[0], N["Principled BSDF"].inputs["Normal"])
    fine.data.materials.append(fm)
    lm = bpy.data.materials.new("target")
    lm.use_nodes = True
    low.data.materials.append(lm)
    node = lm.node_tree.nodes.new("ShaderNodeTexImage")
    lm.node_tree.nodes.active = node
    for o in sc.objects:
        o.select_set(o in (fine, low))
    bpy.context.view_layer.objects.active = low
    images = {}
    for key, kind, samples in (("color", "EMIT", 8), ("normal", "NORMAL", 8)):
        im = bpy.data.images.new(f"{NAME}_{key}", TEX, TEX)
        if key == "normal":
            im.colorspace_settings.name = "Non-Color"
        node.image = im
        L((em.outputs[0] if key == "color" else N["Principled BSDF"].outputs[0]), out.inputs["Surface"])
        sc.cycles.samples = samples
        bpy.ops.object.bake(type=kind, use_selected_to_active=True, cage_extrusion=0.05, max_ray_distance=0.12, margin=10)
        path = f"{HERE}/{NAME}{'' if key == 'color' else '_' + key}.png"
        im.filepath_raw, im.file_format = path, "PNG"
        im.save()
        bpy.data.images.remove(im)
        images[key] = bpy.data.images.load(path)
        if key == "normal":
            images[key].colorspace_settings.name = "Non-Color"
    return images


if __name__ == "__main__":
    args = sys.argv[1:]
    if "--only-render" not in args:
        build()
    for a in ("--render", "--only-render"):
        if a in args:
            sys.path.insert(0, HERE)
            import render
            render.main(args[args.index(a) + 1])
