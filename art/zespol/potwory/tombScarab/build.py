"""Tomb scarab (skarabeusz grobowy, the Ashen Wastes' dunes, levels 60-70): the whole monster made here, no source files.

  python3 art/zespol/potwory/tombScarab/build.py                 the model, texture, FBX, GLB and the bones' dump
  python3 art/zespol/potwory/tombScarab/build.py --render DIR    .. and the pictures (needs DIR/poses.json, see pozy.luau)
  python3 art/zespol/potwory/tombScarab/build.py --only-render DIR   the pictures of the model built before
  .. --draft                                                     coarse, for looking at the shapes

Made the shore crab's way (../shoreCrab/build.py, whose meshing, reducing and baking are used here): solids given by
distance functions, meshed finely, painted per vertex, reduced and baked onto the reduced mesh (colour + normal map,
1024). Places are studs in the game's frame (front -Z, up +Y, its right +X, the feet on y = 0). A beetle is hard: each
piece rides one bone whole. The left legs, wing cover, mandible and antenna are the right ones mirrored (they share the
texture); the linen lies on one side only.
"""
import importlib.util, json, math, os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "../../../.."))
NAME = "tombScarab"
DUMP = os.path.join(REPO, "tools/anim/rigs", NAME + ".json")


def sibling(file, name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, "../shoreCrab", file))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    m.HERE, m.NAME = HERE, NAME
    return m


K = sibling("build.py", "crab_build")
V, unit, smin, smax, cone, curve, bezier, ellipsoid = K.V, K.unit, K.smin, K.smax, K.cone, K.curve, K.bezier, K.ellipsoid
noise, fbm, rgb, mix, step, evaluate = K.noise, K.fbm, K.rgb, K.mix, K.step, K.evaluate
FLIP = V(-1, 1, 1)

# ------------------------------------------------------------------ the skeleton

# hip, knee, foot tip of the right legs (1 the front pair); the ankle lies on the straight line knee -> tip, where
# Logic/OctoPose carries the last segment down to the ground (k = 1 / share - 1)
LEGS = {
    1: (V(0.98, 0.98, -1.12), V(1.72, 1.56, -1.72), V(2.06, 0.0, -2.36)),
    2: (V(1.16, 0.94, 0.14), V(2.10, 1.62, 0.22), V(2.68, 0.0, 0.34)),
    3: (V(1.02, 0.94, 1.16), V(1.82, 1.60, 1.82), V(2.32, 0.0, 2.44)),
}
SHARE = 0.60  # the ankle's place between the knee and the tip
LEFT_TURN = {1: 5, 2: -5, 3: 4}  # degrees the mirrored legs are turned on their hips
NECK, HEAD, HEAD_END = V(0, 1.40, -1.35), V(0, 1.44, -1.85), V(0, 1.48, -2.30)
JAW, JAW_TIP = V(0.40, 1.08, -2.08), V(0.10, 0.84, -3.16)
HINGE, COVER_END = V(0.42, 2.28, -0.16), V(0.55, 2.10, 2.10)


def leg_points(i, side=1):
    h, k, t = LEGS[i]
    pts = [h, k, k + (t - k) * SHARE, t]
    if side < 0:
        pts = [turned(p * FLIP, i) for p in pts]
    return pts


def turned(p, i):
    """A mirrored leg's points turned on its hip."""
    a, o = math.radians(LEFT_TURN[i]), LEGS[i][0] * FLIP
    c, s = math.cos(a), math.sin(a)
    q = np.asarray(p) - o
    return np.stack([q[..., 0] * c + q[..., 2] * s, q[..., 1], -q[..., 0] * s + q[..., 2] * c], -1) + o


def skeleton():
    bones = [("Body", None, V(0, 1.2, 0.2), V(0, 1.9, 0.2))]
    for side, s in (("L", -1), ("R", 1)):
        for i in LEGS:
            p = leg_points(i, s)
            for n, a, parent in (("Hip", 0, "Body"), ("Knee", 1, f"{side}{i}_Hip"), ("Ankle", 2, f"{side}{i}_Knee")):
                bones.append((f"{side}{i}_{n}", parent, p[a], p[a + 1]))
    bones += [("Neck", "Body", NECK, HEAD), ("Head", "Neck", HEAD, HEAD_END)]
    for side, m in (("L", FLIP), ("R", V(1, 1, 1))):
        bones += [(f"Jaw{side}", "Head", JAW * m, JAW_TIP * m), (f"Cover{side}", "Body", HINGE * m, COVER_END * m)]
    return bones


# ------------------------------------------------------------------ the shell

E, ER = V(0, 1.38, 0.80), (1.50, 1.50, 1.72)  # the wing covers' dome
P, PR = V(0, 1.38, -0.52), (1.56, 1.42, 1.40)  # the breast shield's
RIM = 1.24  # the covers' lower edge


def absx(p):
    q = p.copy()
    q[:, 0] = np.abs(q[:, 0])
    return q


def bell(x, w):
    return np.exp(-(x / w) ** 2)


def around(q, c):
    """The angle from the crown about the body's length (0 the middle of the back, pi / 2 the side)."""
    return np.arctan2(q[:, 0], q[:, 1] - c[1])


STRIAE = (0.36, 0.86, 1.20)


def cover_marks(q):
    """(grooves, gold): the grooves along a cover, the chevrons let into it, its raised gold border."""
    a, z = around(q, E), q[:, 2]
    body = step(z, -0.25, 0.0) * (1 - step(z, 1.9, 2.3))
    grooves = sum(bell(a - s, 0.030) for s in STRIAE) * body
    v = np.abs(a - 0.61)
    t = (z * 2.1 - v * 3.6) % 1
    line = (np.abs(t - 0.34) < 0.085) | (np.abs(t - 0.60) < 0.045)
    chev = line * (v < 0.17) * (z > 0.02) * (z < 1.75)
    chev = np.maximum(chev, (np.hypot((z * 2.1) % 1 - 0.5, (a - 1.03) * 3.2) < 0.13) * (z > 0.0) * (z < 1.4))
    border = np.maximum(1 - step(q[:, 1] - RIM, 0.10, 0.13), 1 - step(q[:, 0], 0.085, 0.105))
    return grooves, chev.astype(float), border


def cover_f(p):
    """The right wing cover: a thick shell cut along the back, hinged at the breast shield's edge."""
    d0 = ellipsoid(p, E, ER)
    grooves, chev, border = cover_marks(p)
    d = d0 + 0.045 * grooves + 0.016 * chev - 0.030 * border
    d = d + 0.030 * cover_ribs(p) + hammered(p) * step(around(p, E), 1.18, 1.26)
    # broad planes, dents of ages, a fine grain
    d = d + 0.030 * (np.abs(noise(p, 1.5, 8)) - 0.25) + 0.012 * fbm(p, 3.4, 1, 2) + 0.005 * fbm(p, 13, 2, 2)
    d = smax(d, -(d0 + 0.17), 0.03)
    # the lower edge rises behind, a bite out of it here and there
    low = RIM + 0.10 * step(p[:, 2], 1.2, 2.5) + 0.05 * step(noise(p * V(1, 0, 1), 3.1, 21), 0.35, 0.6)
    d = smax(d, low - p[:, 1], 0.035)
    d = smax(d, 0.012 - p[:, 0], 0.03)
    return smax(d, -0.30 - p[:, 2], 0.03)


def cover_ribs(q):
    """The bronze side of a cover: short upright ribs under the last groove."""
    a, z = around(q, E), q[:, 2]
    return bell(((z * 3.6 + 0.8 * (a - 1.3)) % 1 - 0.5) / 3.6, 0.028) * step(a, 1.24, 1.28) * step(q[:, 1], RIM + 0.13, RIM + 0.18) * step(z, 0.0, 0.1) * (1 - step(z, 1.7, 1.9))


def slashes(q):
    """The bronze side of the breast shield: long cuts slanting forward and down."""
    a, z = around(q, P), q[:, 2]
    t = z + 0.55 * (a - 1.2)
    cut = sum(bell(t - c, 0.020) for c in (-0.72, -0.84, -0.96, -1.26))
    return cut * step(a, 1.08, 1.12) * (1 - step(a, 1.46, 1.52))


def hammered(p):
    return 0.016 * np.abs(noise(p, 5.2, 61)) + 0.008 * np.abs(noise(p, 9.7, 62))


def pron_marks(q):
    a, z = around(q, P), q[:, 2]
    back = (z > -0.40) * (z < -0.10)
    rim = np.maximum(step(z, -0.18, -0.16), (np.abs(z + 0.43) < 0.030).astype(float))
    t = (a * 3.2) % 1
    teeth = ((np.abs(t - 0.5) * 2 < (-0.20 - z) / 0.19) * (z > -0.385) * (z < -0.21)).astype(float)
    # two lines running forward to the horns
    lines = bell(a - 0.30 - 0.12 * step(-z, 0.5, 1.5), 0.028) * step(-z, 0.50, 0.60) * (1 - step(-z, 1.45, 1.60))
    grooves = bell(a - 0.98, 0.035) * step(-z, 0.5, 0.7) * (1 - step(-z, 1.2, 1.5))
    return grooves, np.clip(teeth + lines, 0, 1), rim * back + 0


def pron_f(p):
    """The breast shield: a dome cut off behind over the covers' front, hollowed ahead for the head, two blunt horns."""
    q = absx(p)
    d0 = ellipsoid(p, P, PR)
    grooves, gold, rim = pron_marks(q)
    d = d0 + 0.040 * grooves + 0.014 * gold - 0.032 * rim
    d = d + 0.034 * slashes(q) + hammered(p) * step(around(q, P), 0.96, 1.04)
    d = d + 0.030 * (np.abs(noise(p, 1.6, 9)) - 0.25) + 0.012 * fbm(p, 3.6, 3, 2) + 0.005 * fbm(p, 13, 4, 2)
    # a dip each side of the middle, a keel between
    d = d + 0.07 * bell(q[:, 0] - 0.36, 0.20) * bell(p[:, 2] + 1.35, 0.42) * (p[:, 1] > 1.5)
    d = smin(d, curve(q, [V(0.78, 2.12, -1.10), V(0.84, 2.38, -1.52), V(0.80, 2.62, -1.90), V(0.70, 2.80, -2.06)], [0.30, 0.22, 0.13, 0.03], 0.05), 0.10)
    # the side corners drawn forward into points
    d = smin(d, curve(q, [V(1.22, 1.36, -1.00), V(1.30, 1.30, -1.50), V(1.18, 1.26, -1.92)], [0.24, 0.15, 0.025], 0.05), 0.08)
    d = smax(d, RIM - 0.10 - 0.10 * step(p[:, 2], -0.9, -0.2) - p[:, 1], 0.05)
    d = smax(d, p[:, 2] + 0.13, 0.03)
    # the head's place, under a brow
    return smax(d, -ellipsoid(p, V(0, 1.30, -1.98), (0.86, 0.62, 0.62)), 0.06)


def belly_marks(q):
    """The seams between the rings of the hind body, where it glows."""
    z = q[:, 2]
    return sum(bell(z - s - 0.05 * q[:, 0], 0.045) for s in (0.10, 0.52, 0.94, 1.36, 1.78))


def belly_f(p):
    q = absx(p)
    d = ellipsoid(p, E + V(0, -0.02, 0), (1.26, 1.24, 1.48))
    d = smax(d, 1.0 - p[:, 1], 0.05)
    under = smin(ellipsoid(p, V(0, 1.12, 0.92), (1.26, 0.50, 1.50)), ellipsoid(p, V(0, 1.10, -0.72), (1.20, 0.46, 0.92)), 0.12)
    d = smin(d, under, 0.06) + 0.05 * belly_marks(q) * (p[:, 2] > -0.1)
    d = d + 0.03 * bell(q[:, 0], 0.03) * (p[:, 1] > 1.8)
    for h, k, _ in LEGS.values():
        ax = unit((k - h) * V(1, 0.15, 1))
        d = smin(d, cone(q, h - ax * 0.45, h - ax * 0.02, 0.29, 0.255), 0.06)
    return d + 0.012 * fbm(p, 4.5, 5, 2) + 0.004 * fbm(p, 15, 6, 2)


# ------------------------------------------------------------------ the head

HORN = [V(0, 1.52, -1.98), V(0, 1.68, -2.52), V(0, 2.00, -2.94), V(0, 2.46, -3.12), V(0, 2.84, -3.05)]
HORN_R = [0.40, 0.31, 0.235, 0.165, 0.10]
EYE = V(0.545, 1.50, -2.05)
_t = math.radians(16)
SH = (V(1, 0, 0), V(0, math.cos(_t), -math.sin(_t)), V(0, math.sin(_t), math.cos(_t)))  # the face plate's axes, sloping ahead
SC = V(0, 1.36, -2.12)


def head_f(p):
    q = absx(p)
    d = ellipsoid(p, V(0, 1.40, -1.86), (0.64, 0.42, 0.50))
    # the face plate: a shovel with a toothed edge
    s, f = (q - SC) @ SH[0], (q - SC) @ SH[2]
    ang = np.arctan2(s, -f)
    r = np.hypot(s / 0.86, f / 0.62)
    edge = 0.88 + 0.26 * np.abs(np.cos(ang * 2.9)) ** 1.8
    plate = smax((r - edge) * 0.55, np.abs((q - SC) @ SH[1] + 0.10 * r * r) - 0.060 - 0.022 * bell(r - 0.74, 0.06), 0.03)
    plate = smax(plate, f - 0.35, 0.05)
    d = smin(d, plate, 0.07)
    # the horn, two prongs at its tip, a thorn on its back
    h = curve(p, HORN, HORN_R, 0.06, V(1, 0, 0), 1.05)
    h = smin(h, curve(q, [V(0.0, 2.60, -3.10), V(0.17, 2.80, -3.15), V(0.28, 2.99, -3.04)], [0.13, 0.09, 0.015], 0.03), 0.04)
    h = smin(h, cone(p, V(0, 2.05, -2.78), V(0, 2.42, -2.66), 0.13, 0.015), 0.05)
    y = np.linalg.norm(p - HORN[0], axis=1)
    h = h + 0.014 * np.cos(y * 2 * math.pi / 0.13) * step(y, 0.80, 0.95) * (1 - step(y, 1.25, 1.4))
    h = h - 0.030 * (np.abs(y - 0.62) < 0.055) - 0.022 * (np.abs(y - 0.76) < 0.025)
    d = smin(d, h, 0.12)
    # brows over the eyes, their sockets
    d = smin(d, curve(q, [V(0.34, 1.68, -1.96), V(0.56, 1.70, -2.10), V(0.72, 1.60, -2.24)], [0.11, 0.10, 0.03], 0.03), 0.05)
    d = smax(d, -(np.linalg.norm(q - EYE - V(0.06, 0, -0.03), axis=1) - 0.135), 0.03)
    return d + 0.010 * fbm(p, 5, 11, 2) + 0.004 * fbm(p, 17, 12, 2)


def eye_f(p):
    return ellipsoid(p, EYE, (0.115, 0.105, 0.125))


def neck_f(p):
    d = ellipsoid(p, V(0, 1.34, -1.56), (0.60, 0.44, 0.48))
    return d + 0.035 * (0.5 + 0.5 * np.cos(p[:, 2] * 2 * math.pi / 0.16)) * (p[:, 2] < -1.3)


def jaw_f(p):
    """A mandible: out from under the face plate and round to its tip, a thumb of a tooth inside."""
    pts = [JAW + V(-0.02, 0, 0.06), V(0.74, 0.98, -2.42), V(0.80, 0.90, -2.76), V(0.52, 0.85, -3.06), JAW_TIP]
    d = curve(p, pts, [0.20, 0.185, 0.155, 0.105, 0.018], 0.06, V(0, 1, 0), 1.15)
    d = smin(d, cone(p, V(0.72, 0.92, -2.62), V(0.44, 0.88, -2.70), 0.095, 0.015), 0.05)
    d = smin(d, cone(p, V(0.66, 0.88, -2.92), V(0.44, 0.86, -2.90), 0.07, 0.012), 0.04)
    d = smin(d, np.linalg.norm(p - JAW, axis=1) - 0.235, 0.05)
    return d + 0.007 * fbm(p, 7, 14, 2)


FAN = V(1.18, 1.36, -2.44)  # where the club's leaves part


def feeler_f(p):
    """An antenna: an elbowed stalk with the three leaves of a scarab's club."""
    d = curve(p, [V(0.62, 1.20, -1.98), V(1.00, 1.24, -2.16), FAN], [0.065, 0.050, 0.050], 0.02)
    for a in (-34, 0, 34):
        t = math.radians(a)
        ax = unit(V(math.sin(t) * 0.8 + 0.25, 0.45, -math.cos(t)))
        flat = unit(np.cross(ax, V(0, 1, 0)))
        d = smin(d, ellipsoid(p, FAN + ax * 0.20, (0.22, 0.095, 0.036), (ax, unit(np.cross(flat, ax)), flat)), 0.012)
    return d


# ------------------------------------------------------------------ the legs

SIZE = {1: 1.02, 2: 1.06, 3: 1.08}


def leg_axes(i):
    h, k, a, t = leg_points(i)
    flat = unit(np.cross(k - h, V(0, 1, 0)))
    return h, k, a, t, flat, unit(V(t[0] - h[0], 0, t[2] - h[2]))


def leg_f(i, seg):
    h, k, a, t, flat, out = leg_axes(i)
    s = SIZE[i]
    if seg == 0:
        ax, L = unit(k - h), np.linalg.norm(k - h)
        up = np.cross(flat, ax)
        up = unit(up) * (1 if up[1] > 0 else -1)

        def f(p):
            d = curve(p, [h, h + ax * L * 0.36, h + ax * L * 0.72 + up * 0.02, k - ax * 0.03], [0.205 * s, 0.285 * s, 0.255 * s, 0.160 * s], 0.06, flat, 1.25)
            d = d + 0.022 * K.ring(p, k - ax * 0.30, ax, 0.028)
            x = (p - h) @ flat
            d = d + 0.030 * bell(np.abs(x) - 0.13 * s, 0.030) * ((p - h) @ up > 0) * step((p - h) @ ax, L * 0.25, L * 0.35) - 0.035 * bell(x, 0.05) * ((p - h) @ up > 0)
            for u, l in ((0.48, 0.17), (0.74, 0.15)):
                b = h + ax * L * u + up * 0.22 * s
                d = smin(d, cone(p, b, b + unit(ax * 0.7 + up) * l, 0.075, 0.010), 0.035)
            return d + 0.010 * fbm(p, 6, i, 2) + 0.004 * noise(p, 23, i)
    elif seg == 1:
        ax, L = unit(a - k), np.linalg.norm(a - k)
        up = unit(out - ax * (out @ ax))

        def f(p):
            # the knee's ball, then the digging shin widening to its end, great teeth along its outer edge
            d = np.linalg.norm(p - k, axis=1) - 0.215 * s
            d = smin(d, curve(p, [k + ax * 0.10, k + ax * L * 0.45 + up * 0.03, k + ax * L * 0.86 + up * 0.02, a], [0.175 * s, 0.205 * s, 0.255 * s, 0.135 * s], 0.05, flat, 1.7), 0.03)
            # the knee's cap, a plate of its own
            crest = unit(up * 0.55 + V(0, 1, 0))
            cap = K.planed(p, k + crest * 0.04, V(0.255, 0.225, 0.215) * s, (unit(ax - crest * (ax @ crest)), crest, flat), 0.85)
            cap = smin(cap, cone(p, k + crest * 0.12, k + crest * 0.40 - ax * 0.04, 0.115, 0.012), 0.05)
            d = smin(d, cap, 0.012)
            for u, l in ((0.34, 0.20), (0.55, 0.27), (0.76, 0.32), (0.95, 0.30)):
                b = k + ax * L * u + up * 0.17 * s
                d = smin(d, cone(p, b, b + unit(ax * 0.75 + up) * l * s, 0.082, 0.010), 0.03)
            side = np.abs((p - k) @ flat)
            line = bell((p - k) @ up + 0.02, 0.026) * (side > 0.05) * step((p - k) @ ax, 0.25, 0.35)
            return d + 0.034 * line + 0.009 * fbm(p, 7, 10 + i, 2)
    else:
        ax, L = unit(t - a), np.linalg.norm(t - a)
        up = unit(out - ax * (out @ ax))

        def f(p):
            d = curve(p, [a, a + ax * L * 0.45 + up * 0.03, a + ax * L * 0.72 + up * 0.03], [0.150 * s, 0.120 * s, 0.100 * s], 0.04, flat, 1.15)
            u = (p - a) @ ax
            d = d + 0.018 * np.cos(u * 2 * math.pi / 0.15) * (u > 0.12)
            # two claws, the longer one the foot's tip
            side = flat * 0.10
            d = smin(d, curve(p, [a + ax * L * 0.70 + up * 0.02, a + ax * L * 0.86 + up * 0.09, t - ax * 0.012], [0.095, 0.065, 0.012], 0.03), 0.03)
            return smin(d, curve(p, [a + ax * L * 0.70, a + ax * L * 0.80 + up * 0.13 + side, a + ax * L * 0.93 + up * 0.20 + side], [0.075, 0.05, 0.012], 0.03), 0.03)
    return f


# ------------------------------------------------------------------ the linen

def frayed(p, d, edge, w, seed):
    """A band `w` wide on each side of `edge` = 0, its sides torn, its weave ribbed."""
    return smax(d, (np.abs(edge) - w * (1 + 0.28 * noise(p, 3.7, seed) + 0.12 * noise(p, 13, seed))) * 0.8, 0.012)


def layer(d, out=0.045, deep=0.05):
    """A thin cloth lying on the solid of distance `d`."""
    return np.maximum(d - out, -d - deep)


def sash_f(p):
    """A broad band laid over the breast shield aslant and down its left side, torn off on the right of the crown."""
    d = ellipsoid(p, P, PR)
    n = unit(V(0.52, 0.10, 0.85))
    e = (p - V(-0.35, 2.4, -0.92)) @ n + 0.05 * noise(p, 1.3, 31)
    fold = 0.018 * np.cos(e * 34 + 1.5 * noise(p, 1.5, 33))
    d = smax(layer(d, 0.080 + fold, 0.10), (np.abs(e) - 0.24 * (1 + 0.14 * noise(p, 3.1, 32) + 0.05 * noise(p, 11, 32))) * 0.8, 0.02)
    d = smax(smax(d, p[:, 0] - 0.62 + 0.16 * noise(p, 4, 34), 0.02), p[:, 2] + 0.10, 0.02)
    d = smax(d, -ellipsoid(p, V(0, 1.30, -1.98), (0.93, 0.69, 0.69)), 0.03)
    return smax(d, 1.16 - p[:, 1], 0.02)


def rag_f(p):
    """The sash's loose end hanging from the shield's left edge."""
    y = np.clip((1.30 - p[:, 1]) / 0.72, 0, 1)
    x0 = -1.50 - 0.10 * np.sin(y * 3.0) + 0.05 * y
    z0 = -0.62 + 0.10 * y + 0.03 * np.sin(p[:, 1] * 9)
    w = 0.15 * (1 - 0.35 * y) * (1 + 0.25 * noise(p, 6, 35))
    d = np.maximum((np.abs(p[:, 2] - z0) - w) * 0.8, np.abs(p[:, 0] - x0 - 0.02 * np.cos((p[:, 2] - z0) * 22)) - 0.048)
    return smax(np.maximum(d, p[:, 1] - 1.42), 0.62 + 0.28 * (p[:, 2] - z0) + 0.05 * noise(p, 9, 36) - p[:, 1], 0.012)


def horn_wrap_f(p):
    """Three turns about the horn's root and a short tail."""
    d = curve(p, HORN, HORN_R, 0.06, V(1, 0, 0), 1.05)
    y = np.linalg.norm(p - HORN[0], axis=1)
    e = np.abs(((y + 0.09 * np.sin(np.arctan2(p[:, 0], p[:, 1] - 1.9))) - 0.98) / 0.13)
    lap = np.abs((e * 0.5 + 0.5) % 1 - 0.5)
    d = np.maximum(d - 0.030 - 0.030 * lap, -d - 0.04)
    return smax(d, (np.abs(y - 0.99) - 0.155 * (1 + 0.15 * noise(p, 6, 41))) * 0.8, 0.012)


def leg_wrap_f(i, seg, at, w, mirror):
    a, b = leg_points(i)[seg:seg + 2]
    ax = unit(b - a)
    g = leg_f(i, seg)

    def f(p):
        q = p
        if mirror:  # on a left leg: back to the right one it is made from
            t, o = math.radians(-LEFT_TURN[i]), LEGS[i][0] * FLIP
            c, s = math.cos(t), math.sin(t)
            r = p - o
            q = (np.stack([r[:, 0] * c + r[:, 2] * s, r[:, 1], -r[:, 0] * s + r[:, 2] * c], 1) + o) * FLIP
        u = (q - a) @ ax - at + 0.05 * np.sin(np.arctan2(q[:, 1] - a[1], q[:, 2] - a[2]))
        d = g(q)
        d = np.maximum(d - 0.030 - 0.022 * np.abs(((u / 0.15) % 1) - 0.5), -d - 0.03)
        return smax(d, (np.abs(u) - w * (1 + 0.2 * noise(q, 5, 43))) * 0.8, 0.012)
    return f


def patch_f(p):
    """A torn strip left lying across the left cover."""
    q = p * FLIP
    d = ellipsoid(q, E, ER)
    e = (q - V(0.9, 2.3, 1.25)) @ unit(V(0.35, 0.0, 0.94)) + 0.05 * noise(q, 1.8, 51)
    d = frayed(q, layer(d, 0.062 + 0.010 * np.cos(e * 60), 0.05), e, 0.17, 52)
    d = smax(d, 0.30 + 0.12 * noise(q, 4, 53) - q[:, 0], 0.02)
    return smax(d, 1.42 + 0.10 * noise(q, 5, 54) - q[:, 1], 0.02)


def box(*pts, m=0.35):
    return np.min(pts, 0) - m, np.max(pts, 0) + m


def pieces():
    """(name, bone, kind, distance function, box, grid step, triangles, mirrored)"""
    out = [
        ("belly", "Body", "belly", belly_f, (V(-1.75, 0.40, -1.95), V(1.75, 2.85, 2.6)), 0.026, 620, False),
        ("shield", "Body", "shield", pron_f, (V(-1.85, 0.95, -2.25), V(1.85, 3.0, 0.0)), 0.021, 960, False),
        ("cover", "CoverR", "cover", cover_f, (V(-0.1, 1.05, -0.45), V(1.7, 3.05, 2.7)), 0.019, 630, True),
        ("neck", "Neck", "neck", neck_f, (V(-0.75, 0.75, -2.15), V(0.75, 1.9, -1.0)), 0.022, 90, False),
        ("head", "Head", "head", head_f, (V(-1.1, 0.80, -3.65), V(1.1, 3.2, -1.25)), 0.015, 1020, False),
        ("eye", "Head", "eye", eye_f, box(EYE, m=0.2), 0.012, 40, True),
        ("jaw", "JawR", "jaw", jaw_f, (V(-0.05, 0.55, -3.35), V(1.1, 1.45, -1.7)), 0.013, 220, True),
        ("feeler", "Head", "feeler", feeler_f, (V(0.45, 0.95, -3.0), V(1.65, 1.80, -1.8)), 0.011, 120, True),
    ]
    for i in LEGS:
        pts = leg_points(i)
        for seg, tris in ((0, 150), (1, 226), (2, 104)):
            out.append((f"leg{i}{seg}", f"R{i}_" + ("Hip", "Knee", "Ankle")[seg], ("thigh", "shin", "foot")[seg], leg_f(i, seg), box(pts[seg], pts[seg + 1], m=0.5), 0.015, tris, True))
    l3 = leg_points(3, -1)
    out += [
        ("sash", "Body", "linen", sash_f, (V(-1.85, 1.0, -2.1), V(0.9, 3.0, 0.2)), 0.017, 260, False),
        ("rag", "Body", "linen", rag_f, (V(-1.85, 0.4, -1.0), V(-1.25, 1.55, -0.2)), 0.012, 120, False),
        ("hornwrap", "Head", "linen", horn_wrap_f, (V(-0.5, 1.2, -3.6), V(0.5, 2.7, -2.0)), 0.012, 130, False),
        ("wrap3", "L3_Knee", "linen", leg_wrap_f(3, 1, 0.42, 0.20, True), box(l3[1], l3[2], m=0.6), 0.013, 130, False),
        ("patch", "CoverL", "linen", patch_f, (V(-1.75, 1.2, 0.5), V(0.0, 3.05, 2.2)), 0.016, 140, False),
    ]
    return out


# ------------------------------------------------------------------ paint

OBSIDIAN, OBSIDIAN_LIGHT = rgb("#222028"), rgb("#4C4852")
BRONZE, BRONZE_LIGHT, BRONZE_DARK = rgb("#40291B"), rgb("#704B2E"), rgb("#1C1310")
SHEEN, VERDIGRIS = rgb("#94703F"), rgb("#43544A")
GOLD, GOLD_LIGHT, GOLD_DARK = rgb("#977436"), rgb("#D9BD7A"), rgb("#46341E")
SAND_C, SAND_DARK = rgb("#B99D6C"), rgb("#8A7049")
LINEN, LINEN_LIGHT, LINEN_DARK = rgb("#AB9C7C"), rgb("#D3C7A8"), rgb("#5E4F39")
AMBER, EMBER = rgb("#E0912C"), rgb("#6E3410")


def paint(kind, p, n, q, shade):
    lap = [(b * n).sum(1) for b in K.bends(p, q)]
    h = np.linalg.norm(p[q[:, 0]] - p[q[:, 1]], axis=1).mean()
    ridge, broad = np.clip(lap[0] / (0.35 * h), -1, 1), np.clip(lap[1] / (1.6 * h), -1, 1)
    big, mid, fine = fbm(p, 1.1, 71), fbm(p, 4.6, 72), fbm(p, 19, 73, 2)
    one = lambda c: np.tile(c, (len(p), 1))
    rough = np.full(len(p), 0.5)
    m = absx(p)

    def old_gold():
        c = mix(one(GOLD), GOLD_DARK, step(mid + 0.4 * fine, 0.0, 0.6) * 0.75)
        return mix(c, GOLD_LIGHT, np.clip(ridge * 0.6 + broad * 0.4 + 0.3 * fine, 0, 1) * 0.6)

    def bronze(lift=0.0):
        c = mix(one(BRONZE), BRONZE_LIGHT, 0.30 + lift + 0.7 * mid)
        c = mix(c, BRONZE_DARK, step(big + 0.4 * mid, 0.05, 0.6) * 0.5)
        # the dull shine of old metal: a pale band where it turns to the sky, dark just under it, verdigris in the hollows
        lit = n[:, 1] + 0.10 * noise(p, 2.3, 78)
        c = mix(c, SHEEN, bell(lit - 0.52, 0.16) * (0.30 + 0.35 * mid))
        c = mix(c, BRONZE_DARK, bell(lit - 0.12, 0.20) * 0.40)
        c = mix(c, VERDIGRIS, step(-broad + 0.7 * mid + 0.3 * fine, 0.20, 0.62) * 0.55)
        return mix(c, SHEEN, np.clip(broad * 0.5 + ridge * 0.7 + 0.25 * fine - 0.1, 0, 1) * 0.70)

    def obsidian():
        c = mix(one(OBSIDIAN), OBSIDIAN_LIGHT, 0.20 + 0.45 * mid)
        # chipped edges shine
        return mix(c, OBSIDIAN_LIGHT * 1.35, np.clip(broad * 0.6 + ridge * 0.7 - 0.05, 0, 1) * 0.7)
    glow = np.zeros(len(p))
    sand = 0.55
    if kind == "eye":
        r = np.linalg.norm(p - EYE, axis=1)
        face = (p - EYE) @ unit(V(0.6, 0.15, -0.75)) / np.maximum(r, 1e-6)
        c = mix(one(EMBER), AMBER, step(face, 0.1, 0.75))
        c = mix(c, rgb("#FFD98A"), step(face, 0.86, 0.97) * 0.8)
        return c, rough
    if kind == "linen":
        c = mix(one(LINEN), LINEN_LIGHT, 0.35 + 0.6 * mid + 0.35 * np.clip(broad, 0, 1))
        c = mix(c, LINEN_DARK, step(big + 0.5 * mid, 0.0, 0.5) * 0.55 + 0.6 * np.clip(-ridge, 0, 1))
        weave = noise(p * V(1, 1, 1), 34, 74)
        c = c * (0.90 + 0.18 * weave)[:, None]
        rough += 0.4
    elif kind == "cover":
        grooves, chev, border = cover_marks(p)
        inner = step(-(ellipsoid(p, E, ER)), 0.10, 0.15)
        a = around(p, E)
        c = mix(obsidian(), bronze(), step(a + 0.10 * mid, 1.15, 1.26))
        c = mix(c, bronze(), step(0.42 - a + 0.05 * mid, 0.0, 0.08) * 0.85)
        worn = step(noise(p, 5, 76) + 0.4 * fine, 0.30, 0.55)  # the gold lost in places
        c = mix(c, old_gold(), np.maximum(chev * (1 - 0.85 * worn), border * (1 - 0.6 * worn)))
        c = mix(c, BRONZE_DARK * 0.6, step(grooves + cover_ribs(p), 0.25, 0.7) * 0.9)
        glow = grooves * step(big + 0.5 * mid, -0.25, 0.35) * 0.9
        c = mix(c, mix(one(BRONZE_DARK * 1.8), EMBER, step(big + mid, -0.2, 0.5) * 0.6), inner)
        glow = glow * (1 - inner)
    elif kind == "shield":
        grooves, gold, rim = pron_marks(m)
        a = around(m, P)
        c = mix(bronze(), obsidian(), step(0.98 - a + 0.05 * mid, 0.0, 0.06) * step(-p[:, 2] + 0.04 * mid, 0.44, 0.48))
        tip = np.maximum(step(m[:, 1], 2.42, 2.70) * step(-p[:, 2], 1.4, 1.7), step(-p[:, 2], 1.5, 1.85) * (p[:, 1] < 1.6))
        c = mix(c, OBSIDIAN, tip * 0.8)
        worn = step(noise(p, 5, 77) + 0.4 * fine, 0.30, 0.55)
        c = mix(c, old_gold(), np.maximum(gold * (1 - 0.8 * worn), rim * (1 - 0.5 * worn)))
        cut = slashes(m)
        c = mix(c, old_gold(), step(cut, 0.15, 0.5) * (1 - 0.7 * worn))
        c = mix(c, BRONZE_DARK * 0.6, np.maximum(step(grooves, 0.25, 0.7), step(cut, 0.86, 0.97)) * 0.9)
        glow = grooves * step(mid + big, -0.2, 0.3) * 0.9
        c = mix(c, BRONZE_DARK, step(-ellipsoid(p, P, PR), 0.10, 0.18))
    elif kind == "belly":
        seams = belly_marks(m) * (p[:, 2] > -0.1)
        up = step(p[:, 1], 1.25, 1.5)
        c = mix(bronze(-0.15), mix(one(rgb("#43210F")), rgb("#6B3917"), 0.4 + 0.6 * mid), up)
        c = mix(c, SAND_DARK, step(mid + 0.4 * fine, 0.1, 0.6) * 0.35 * (1 - up))
        glow = np.clip(seams * 1.5 + 0.35 * np.clip(-broad, 0, 1) + 0.15 * mid, 0, 1) * up
        sand = 0.15
    elif kind == "neck":
        c = mix(one(BRONZE_DARK), BRONZE, 0.35 + 0.5 * mid)
        glow = np.clip(-broad, 0, 1) * 0.55
    elif kind == "head":
        y = np.linalg.norm(p - HORN[0], axis=1)
        horn = np.maximum(1 - step(curve(p, HORN, HORN_R, 0.06, V(1, 0, 0), 1.05), 0.03, 0.09), step(p[:, 1], 1.95, 2.05))
        horn = horn * step(y, 0.50, 0.60)
        c = bronze(0.05)
        r = np.hypot((m - SC) @ SH[0] / 0.86, (m - SC) @ SH[2] / 0.62)
        c = mix(c, old_gold(), bell(r - 0.74, 0.055) * (1 - horn) * (p[:, 1] < 1.62) * step(-p[:, 2], 2.0, 2.15) * 0.9)
        c = mix(c, OBSIDIAN, step(r, 0.84, 1.0) * (1 - horn) * (p[:, 1] < 1.5) * step(-p[:, 2], 2.1, 2.3) * 0.75)
        c = mix(c, obsidian(), horn * step(y, 0.74, 0.84))
        c = mix(c, OBSIDIAN_LIGHT, horn * step(y, 1.35, 1.65) * 0.55)
        c = mix(c, old_gold(), horn * np.maximum(np.abs(y - 0.62) < 0.065, np.abs(y - 0.76) < 0.032))
        c = mix(c, BRONZE_DARK * 0.6, (1 - step(np.linalg.norm(m - EYE - V(0.05, 0, -0.02), axis=1), 0.14, 0.20)) * 0.9)
    elif kind == "jaw":
        t = -p[:, 2]
        c = mix(bronze(0.1), obsidian(), step(t + 0.05 * mid, 2.45, 2.72))
        c = mix(c, OBSIDIAN_LIGHT, step(t, 2.95, 3.15) * 0.4)
    elif kind == "feeler":
        c = mix(bronze(), old_gold(), step(-p[:, 2], 2.42, 2.56) * 0.7)
    else:  # the legs
        i = min(LEGS, key=lambda k: np.linalg.norm(p.mean(0) - 0.5 * (leg_points(k)[{"thigh": 0, "shin": 1, "foot": 2}[kind]] + leg_points(k)[{"thigh": 1, "shin": 2, "foot": 3}[kind]])))
        a, b = leg_points(i)[{"thigh": 0, "shin": 1, "foot": 2}[kind]:][:2]
        t = (p - a) @ unit(b - a) / np.linalg.norm(b - a)
        c = mix(bronze(), obsidian(), {"thigh": 0.35, "shin": 0.55, "foot": 0.8}[kind] + 0.4 * mid)
        if kind == "thigh":  # a gold ring before the knee
            c = mix(c, old_gold(), bell(t - 0.80, 0.045) * 0.85)
        if kind == "shin":
            # the knee: a black cap with a gold hem over a bronze ball
            r, high = np.linalg.norm(p - a, axis=1), p[:, 1] - a[1]
            knee = 1 - step(r, 0.27, 0.33)
            c = mix(c, bronze(0.1), knee * 0.8)
            c = mix(c, old_gold(), knee * bell(high + 0.015, 0.035) * 0.9)
            c = mix(c, obsidian(), step(high, 0.02, 0.04) * (r < 0.62) * step(high + 0.30 * (0.25 - r), 0.0, 0.03))
            c = mix(c, BRONZE_DARK * 0.7, np.clip(-ridge - 0.1, 0, 1) * 0.8)
        teeth = step(broad, 0.35, 0.85)
        c = mix(c, OBSIDIAN_LIGHT, teeth * 0.35)
    # sand: on what faces the sky, in the hollows, over the feet
    lie = step(n[:, 1] + 0.2 * mid, 0.25, 0.75) * step(-broad + 0.45 * mid + 0.25 * fine, 0.12, 0.45)
    low = (1 - step(p[:, 1] + 0.12 * mid, 0.10, 0.50)) * 0.55
    if kind == "shield":  # drifted against the back band
        lie = np.maximum(lie, bell(p[:, 2] + 0.47, 0.06) * step(n[:, 1] + 0.3 * mid, 0.35, 0.7) * 0.9)
    c = mix(c, mix(one(SAND_DARK), SAND_C, 0.5 + 0.7 * fine), np.maximum(lie * sand * 1.4, low) * (0.75 if kind != "linen" else 0.35))
    rough = rough + 0.35 * lie
    s = np.clip(shade, 0, 1) ** 1.1
    k = 0.32 + 0.68 * s
    c = c * np.stack([k ** 0.95, k, k ** 1.03], 1) * (0.94 + 0.12 * n[:, 1:2])
    # the subdued heat in the seams, over the shade
    c = mix(c, EMBER, np.clip(glow * 1.2, 0, 1) * 0.85)
    c = mix(c, AMBER, step(glow, 0.55, 1.0) * 0.70)
    return np.clip(c, 0.002, 1), np.clip(rough + 0.08 * fine, 0.08, 1)


def shading(parts, p, n, own):
    def f(x):
        d = np.full(len(x), 0.6)
        for name, _, kind, g, (lo, hi), _, _, twin in parts:
            if kind in ("eye", "feeler") or (kind == "linen" and own != "linen"):
                continue
            for m in (V(1, 1, 1), FLIP) if twin else (V(1, 1, 1),):
                y = x * m
                near = ((y > lo - 0.1) & (y < hi + 0.1)).all(1)
                if near.any():
                    d[near] = np.minimum(d[near], g(y[near]))
        return d
    occ, w = 0, 1.0
    for r in (0.05, 0.12, 0.24, 0.42):
        occ = occ + w * np.clip(r - evaluate(f, p + n * r), 0, r) / r
        w *= 0.72
    return 1 - np.clip(occ / 1.9, 0, 1)


# ------------------------------------------------------------------ the model

def whole(v, q):
    """The mesh without the crumbs the cuts leave beside it."""
    own = np.arange(len(v))
    while True:
        low = own[q].min(1)
        new = own.copy()
        np.minimum.at(new, q.ravel(), np.repeat(low, q.shape[1]))
        new = new[new]
        if (new == own).all():
            break
        own = new
    size = np.bincount(own, minlength=len(v))
    keep = size[own] > 0.02 * len(v)
    at = np.cumsum(keep) - 1
    return v[keep], at[q[keep[q[:, 0]]]]


def build():
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.threads_mode, sc.render.threads = "FIXED", 2
    parts = pieces()
    done = []
    draft = 2 if "--draft" in sys.argv else 1
    for name, bone, kind, f, bx, h, tris, twin in parts:
        v, q = whole(*K.surface(f, bx, h * draft))
        n = K.gradient(f, v)
        n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
        col, rough = paint(kind, v, n, q, shading(parts, v, n, kind))
        # (reduced from a coarser mesh of the same solid, but for the thin linen)
        lv, lf = K.reduce(bpy, name, *(whole(*K.surface(f, bx, h * 2)) if kind not in ("linen", "eye", "feeler", "foot", "jaw") else (v, q)), tris)
        K.check_solid(name, lv, lf)
        done.append(dict(name=name, bone=bone, kind=kind, v=v, q=q, col=col, rough=rough, lv=lv, lf=lf, twin=twin))
        print(f"  {name}: {len(v)} fine vertices, {len(lf)} triangles", flush=True)

    # one unwrapped mesh of the pieces standing apart, so that the bake never sees a neighbour, and drawn smaller, so
    # that the crab's reach of the bake (0.05 out, 0.12 in) spans the cuts of a body this big
    small = 0.62
    gap = lambda i: V((i % 6) * 6.0, 0, (i // 6) * 6.0)

    def joined(name, vk, fk):
        vs, fs, base = [], [], 0
        for i, d in enumerate(done):
            vs.append(d[vk] * small + gap(i))
            fs += (d[fk] + base).tolist()
            base += len(d[vk])
        return K.mesh_object(bpy, name, np.concatenate(vs), fs)
    fine, low = joined("fine", "v", "q"), joined("low", "lv", "lf")
    bpy.context.view_layer.objects.active = low
    low.select_set(True)

    def edit(*ops):
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        for op, kw in ops:
            if low.data.uv_layers:
                bpy.ops.uv.select_all(action="SELECT")
            op(**kw)
        bpy.ops.object.mode_set(mode="OBJECT")
    edit((bpy.ops.uv.smart_project, dict(angle_limit=math.radians(62), island_margin=0.0, area_weight=0.6, correct_aspect=True, scale_to_bounds=False)),
         (bpy.ops.uv.average_islands_scale, {}))

    def uvs():
        uv = np.empty(len(low.data.loops) * 2)
        low.data.uv_layers[0].data.foreach_get("uv", uv)
        return uv.reshape(-1, 3, 2)
    # denser where the eye goes, thin where nothing shows
    uv, base = uvs(), 0
    for d in done:
        uv[base:base + len(d["lf"])] *= {"head": 1.25, "cover": 1.15, "jaw": 1.1, "belly": 0.62, "neck": 0.6, "eye": 1.2, "thigh": 0.85, "foot": 0.85}.get(d["kind"], 1.0)
        base += len(d["lf"])
    low.data.uv_layers[0].data.foreach_set("uv", uv.ravel())
    edit((bpy.ops.uv.pack_islands, dict(rotate=True, margin_method="ADD", margin=0.0028, shape_method="CONCAVE")))
    uv = uvs()

    a = fine.data.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
    a.data.foreach_set("color", np.concatenate([np.c_[d["col"], np.ones(len(d["col"]))] for d in done]).ravel())
    a = fine.data.attributes.new("Rough", "FLOAT", "POINT")
    a.data.foreach_set("value", np.concatenate([d["rough"] for d in done]))
    images = K.bake(bpy, fine, low)
    bpy.data.objects.remove(fine)
    bpy.data.objects.remove(low)

    bones = skeleton()
    names = [b[0] for b in bones]
    V_, F_, U_, W_ = [], [], [], []
    base = tri = 0
    for d in done:
        t = uv[tri:tri + len(d["lf"])]
        tri += len(d["lf"])
        copies = [(d["lv"], d["lf"], t, d["bone"])]
        if d["twin"]:
            w = d["lv"] * FLIP
            bone = d["bone"]
            if d["name"].startswith("leg"):
                w, bone = turned(w, int(d["name"][3])), "L" + bone[1:]
            elif bone.endswith("R"):
                bone = bone[:-1] + "L"
            copies.append((w, d["lf"][:, ::-1], t[:, ::-1], bone))
        for v, f, t, bone in copies:
            V_.append(v)
            F_.append(f + base)
            U_.append(t)
            W_.append(np.full(len(v), names.index(bone)))
            base += len(v)
    v, f, u, w = np.concatenate(V_), np.concatenate(F_), np.concatenate(U_), np.concatenate(W_)
    print(f"lowest point {v[:, 1].min():.4f}")

    data = bpy.data.armatures.new("Armature")
    arm = bpy.data.objects.new("Armature", data)
    sc.collection.objects.link(arm)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="EDIT")
    made = {}
    for name, parent, a, c in bones:
        eb = data.edit_bones.new(name)
        eb.head, eb.tail = K.b3(a), K.b3(c)
        if parent:
            eb.parent = made[parent]
        made[name] = eb
    bpy.ops.object.mode_set(mode="OBJECT")
    ob = K.mesh_object(bpy, NAME, v, f)
    ob.data.uv_layers.new(name="UVMap").data.foreach_set("uv", u.reshape(-1))
    for j, name in enumerate(names):
        ob.vertex_groups.new(name=name).add(np.nonzero(w == j)[0].tolist(), 1.0, "REPLACE")
    ob.data.materials.append(K.material(bpy, images))
    ob.modifiers.new("Armature", "ARMATURE").object = arm
    ob.parent = arm
    for o in sc.objects:
        o.select_set(o in (arm, ob))
    bpy.ops.file.pack_all()
    bpy.ops.export_scene.fbx(filepath=f"{HERE}/{NAME}.fbx", use_selection=True, object_types={"ARMATURE", "MESH"}, apply_unit_scale=True,
                             apply_scale_options="FBX_SCALE_UNITS", axis_forward="-Z", axis_up="Y", add_leaf_bones=False,
                             use_armature_deform_only=False, bake_anim=False, mesh_smooth_type="FACE", path_mode="COPY", embed_textures=True)
    bpy.ops.export_scene.gltf(filepath=f"{HERE}/{NAME}.glb", export_format="GLB", use_selection=True, export_yup=True, export_animations=False)
    r = lambda p: [round(float(x), 5) for x in p]
    size, mid = v.max(0) - v.min(0), (v.max(0) + v.min(0)) / 2
    json.dump({"model": NAME, "source": "art/zespol/potwory/tombScarab/build.py", "units": "studs", "size": r(size), "centre": r(mid),
               "bones": [{"name": n, "parent": p, "head": r(a), "tail": r(c)} for n, p, a, c in bones]}, open(DUMP, "w"), indent=1)
    print(f"{NAME}: {len(f)} triangles, {len(v)} vertices, {len(bones)} bones; box {r(size)} centre {r(mid)}")
    for d in done:
        print(f"  {d['name']} {r(d['lv'].min(0))} .. {r(d['lv'].max(0))}")


if __name__ == "__main__":
    args = sys.argv[1:]
    if "--only-render" not in args:
        build()
    for a in ("--render", "--only-render"):
        if a in args:
            sys.path.insert(0, HERE)
            import render
            render.main(args[args.index(a) + 1])
