"""Spectral stag (widmowy jelen, Duskwood, levels 20-27): the whole monster made here, no source files.

  python3 art/zespol/potwory/spectralStag/build.py                 the model, textures, FBX, GLB and the bones' dump
  python3 art/zespol/potwory/spectralStag/build.py --render DIR    .. and the pictures (needs poses.json, see pozy.luau)
  python3 art/zespol/potwory/spectralStag/build.py --only-render DIR   the pictures of the model built before

Needs only bpy (5.x), numpy and pillow; the tools (distance functions, surface nets, noise, reduction) are the shore
crab's (../shoreCrab/build.py). Places are in studs as the game draws them (front -Z, up +Y, its right +X, the feet on
y = 0); Blender's own frame is (x, -z, y).

How: the hide is one solid (a distance function: trunk, neck, head and legs melted together, furrowed like fur, torn
open on the flanks), meshed finely, painted per vertex and reduced; the ribs in the tears, the antlers, the ears and the
eyes are solids of their own; the locks of hair, the moss and the shreds at the legs are closed strips. Everything is
opaque: the light in the tears is paint. The hide bends (up to 4 bones a vertex), the rest rides one bone.
"""
import importlib.util, json, math, os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "../../../.."))
NAME = "spectralStag"
DUMP = os.path.join(REPO, "tools/anim/rigs", NAME + ".json")
TEX = 1024

_spec = importlib.util.spec_from_file_location("crabkit", os.path.join(HERE, "../shoreCrab/build.py"))
kit = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(kit)
kit.NAME = NAME
V, unit, noise, fbm, smin, smax = kit.V, kit.unit, kit.noise, kit.fbm, kit.smin, kit.smax
ellipsoid, bezier, rgb, mix, step, evaluate = kit.ellipsoid, kit.bezier, kit.rgb, kit.mix, kit.step, kit.evaluate
b3, mesh_object, volume = kit.b3, kit.mesh_object, kit.volume

# ------------------------------------------------------------------ the skeleton

# a fore leg: shoulder, elbow, knee, fetlock, hoof tip; a hind one: hip, stifle, hock, fetlock, hoof tip (right side)
FORE = [V(0.46, 4.30, -1.28), V(0.50, 3.12, -0.98), V(0.47, 1.76, -1.16), V(0.46, 0.44, -1.10), V(0.46, 0.0, -1.32)]
HIND = [V(0.42, 4.35, 1.40), V(0.56, 3.05, 1.02), V(0.47, 1.90, 1.92), V(0.46, 0.44, 1.72), V(0.46, 0.0, 1.50)]
NECK = [V(0, 4.75, -1.45), V(0, 5.65, -1.98), V(0, 6.62, -2.42)]
NOSE = V(0, 5.98, -3.56)
JAW = V(0, 6.34, -2.72)
FLIP = V(-1, 1, 1)


def skeleton():
    bones = [
        ("Root", None, V(0, 4.30, 0.35), V(0, 4.90, 0.35)),
        ("Pelvis", "Root", V(0, 4.55, 0.85), V(0, 4.60, 1.95)),
        ("Spine", "Root", V(0, 4.55, 0.25), V(0, 4.55, -0.45)),
        ("Chest", "Spine", V(0, 4.55, -0.45), V(0, 4.75, -1.35)),
        ("Neck1", "Chest", NECK[0], NECK[1]),
        ("Neck2", "Neck1", NECK[1], NECK[2]),
        ("Head", "Neck2", NECK[2], NOSE),
        ("Jaw", "Head", JAW, V(0, 5.84, -3.36)),
        ("EarL", "Head", V(-0.24, 6.74, -2.38), V(-0.86, 6.98, -2.10)),
        ("EarR", "Head", V(0.24, 6.74, -2.38), V(0.86, 6.98, -2.10)),
        ("Mane1", "Neck1", V(0, 5.05, -2.12), V(0, 4.35, -2.20)),
        ("Mane2", "Mane1", V(0, 4.35, -2.20), V(0, 3.55, -2.05)),
        ("Tail", "Pelvis", V(0, 4.82, 2.10), V(0, 4.05, 2.42)),
    ]
    for side, s in (("L", FLIP), ("R", V(1, 1, 1))):
        for end, pts, parent in (("F", FORE, "Chest"), ("H", HIND, "Pelvis")):
            up = parent
            for i, n in enumerate(("Shoulder", "Elbow", "Knee", "Hoof") if end == "F" else ("Hip", "Stifle", "Hock", "Hoof")):
                name = f"{end}{side}_{n}"
                bones.append((name, up, pts[i] * s, pts[i + 1] * s))
                up = name
    return bones


# ------------------------------------------------------------------ the hide

def tube(p, pts, rs, k=0.05, squash=None):
    """Tapered capsules point to point; `squash` thins it along x."""
    if squash:
        p = p * V(squash, 1, 1)
        pts = [q * V(squash, 1, 1) for q in pts]
    d = None
    for i in range(len(pts) - 1):
        a, b, ra, rb = pts[i], pts[i + 1], rs[i], rs[i + 1]
        ab = b - a
        t = np.clip((p - a) @ ab / (ab @ ab), 0, 1)
        e = np.linalg.norm(p - a - np.multiply.outer(t, ab), axis=1) - (ra + (rb - ra) * t)
        d = e if d is None else smin(d, e, k)
    return d


def trunk_f(p):
    d = ellipsoid(p, V(0, 4.28, -0.80), (0.72, 1.06, 1.16))
    d = smin(d, ellipsoid(p, V(0, 4.42, 0.40), (0.63, 0.74, 1.30)), 0.30)
    d = smin(d, ellipsoid(p, V(0, 4.52, 1.36), (0.66, 0.74, 0.92)), 0.30)
    d = smin(d, tube(p, [V(0, 5.02, -1.25), V(0, 4.98, -0.55), V(0, 4.94, 0.6), V(0, 5.02, 1.35), V(0, 4.75, 2.0)], [0.36, 0.26, 0.20, 0.22, 0.16]), 0.22)
    return d


def neck_f(p):
    d = tube(p, [NECK[0] + V(0, -0.15, 0.1), NECK[1] + V(0, 0, 0.05), NECK[2] + V(0, -0.02, 0.02)], [0.78, 0.50, 0.33], 0.1, 1.28)
    # the ruff under the throat, heavy as a rutting stag's
    return smin(d, tube(p, [V(0, 3.95, -1.72), V(0, 4.75, -2.08), V(0, 5.55, -2.40), V(0, 6.10, -2.62)], [0.42, 0.46, 0.36, 0.20], 0.1, 1.15), 0.18)


MUZZLE = unit(NOSE - NECK[2])


def head_f(p):
    q = p.copy()
    q[:, 0] = np.abs(q[:, 0])
    up = unit(np.cross(V(1, 0, 0), MUZZLE))
    up = up if up[1] > 0 else -up
    at = lambda f, u, s=0.0: NECK[2] + MUZZLE * f + up * u + V(s, 0, 0)
    d = ellipsoid(q, at(0.10, 0.02), (0.29, 0.31, 0.38), (V(1, 0, 0), up, MUZZLE))
    d = smin(d, tube(q, [at(0.25, 0.02), at(0.72, 0.0), at(1.16, -0.015)], [0.255, 0.165, 0.140], 0.05, 1.12), 0.08)
    d = smin(d, ellipsoid(q, at(1.22, -0.01), (0.135, 0.125, 0.12), (V(1, 0, 0), up, MUZZLE)), 0.05)  # the nose
    # brows, cheekbones, the hollow behind the muzzle
    d = smin(d, tube(q, [at(0.16, 0.20, 0.16), at(0.36, 0.19, 0.215), at(0.56, 0.10, 0.16)], [0.06, 0.075, 0.035]), 0.05)
    d = smin(d, tube(q, [at(0.30, -0.06, 0.20), at(0.72, -0.02, 0.13)], [0.075, 0.03]), 0.05)
    d = smax(d, -ellipsoid(q, at(0.70, -0.06, 0.235), (0.075, 0.075, 0.19), (V(1, 0, 0), up, MUZZLE)), 0.06)
    d = smax(d, -ellipsoid(q, EYE, (0.10, 0.075, 0.125), (V(1, 0, 0), up, MUZZLE)), 0.03)
    d = smax(d, -(np.linalg.norm(q - at(1.27, 0.045, 0.075), axis=1) - 0.032), 0.02)  # nostrils
    # pedicles
    d = smin(d, tube(q, [at(-0.02, 0.18, 0.14), ANTLER], [0.13, 0.12]), 0.05)
    return d


_up = unit(np.cross(V(1, 0, 0), MUZZLE))
_up = _up if _up[1] > 0 else -_up
EYE = NECK[2] + MUZZLE * 0.40 + _up * 0.075 + V(0.232, 0, 0)
ANTLER = V(0.19, 6.98, -2.36)


def jaw_f(p):
    q = p * V(1.25, 1, 1)
    d = tube(q, [JAW + V(0, -0.06, 0.02), V(0, 6.03, -3.02), V(0, 5.85, -3.36)], [0.15, 0.10, 0.085], 0.04)
    return d


def hoof_f(p, fet, tip):
    """Two toes, flat below."""
    f = unit((tip - fet) * V(1, 0, 1))
    d = None
    for s in (-1, 1):
        c = V(fet[0] + s * 0.068, 0, 0)
        a, b = V(c[0], 0.27, fet[2]) + f * 0.10, V(c[0], 0.085, fet[2]) + f * 0.20
        e = tube(p, [a, b], [0.082, 0.112], 0.02)
        d = e if d is None else np.minimum(d, e)
    dew = tube(p, [fet + V(-0.06, -0.02, 0) - f * 0.10, fet + V(-0.06, -0.12, 0) - f * 0.15], [0.05, 0.03])
    dew = np.minimum(dew, tube(p, [fet + V(0.06, -0.02, 0) - f * 0.10, fet + V(0.06, -0.12, 0) - f * 0.15], [0.05, 0.03]))
    return smax(np.minimum(d, dew), -p[:, 1], 0.012)


def leg_f(p, pts, hind):
    """One side's leg, `p` with x mirrored onto it."""
    a, b, c, d_, e = pts
    if hind:
        d = tube(p, [a + V(0, 0.05, 0.05), a * 0.45 + b * 0.55 + V(0.02, 0, 0.10), b], [0.60, 0.46, 0.27], 0.1, 1.35)
        d = smin(d, tube(p, [b, b * 0.5 + c * 0.5 + V(0, 0.02, -0.04), c], [0.265, 0.185, 0.125]), 0.08)
        d = smin(d, tube(p, [b + V(0, 0.25, 0.55), c + V(0, 0.12, 0.09)], [0.16, 0.065]), 0.10)  # the hamstring to the hock's point
        d = smin(d, ellipsoid(p, c + V(0, 0.02, 0.03), (0.125, 0.19, 0.155)), 0.05)
    else:
        d = tube(p, [a + V(-0.02, 0.25, 0.05), a * 0.4 + b * 0.6, b], [0.44, 0.34, 0.225], 0.1, 1.45)
        d = smin(d, tube(p, [b + V(0, -0.02, 0.05), b * 0.6 + c * 0.4, c], [0.235, 0.165, 0.115]), 0.08)
        d = smin(d, ellipsoid(p, c + V(0, -0.02, -0.02), (0.125, 0.18, 0.135)), 0.05)
    d = smin(d, tube(p, [c, c * 0.5 + d_ * 0.5, d_], [0.105, 0.082, 0.092]), 0.05)
    d = smin(d, ellipsoid(p, d_, (0.112, 0.125, 0.125)), 0.04)
    toe = V(d_[0], 0.26, d_[2]) + unit((e - d_) * V(1, 0, 1)) * 0.10
    return smin(d, tube(p, [d_, toe], [0.10, 0.095]), 0.03)


# the tears: side, middle z, y, half length, half height, slant, seed; `deep` how far in the hide is gone
TEARS = [
    (1, 0.02, 4.30, 0.92, 0.50, -0.18, 1),
    (-1, -0.32, 4.36, 0.60, 0.46, 0.15, 2),
    (-1, 0.86, 4.22, 0.36, 0.30, -0.25, 3),
]
# narrow rents that only show the light: side, from (z, y) to (z, y), half width
RENTS = [
    (1, (-1.62, 4.55), (-1.24, 3.72), 0.055), (1, (1.62, 4.72), (1.34, 3.95), 0.060), (1, (1.90, 4.50), (1.74, 3.98), 0.040),
    (-1, (-1.50, 4.66), (-1.30, 3.86), 0.050), (-1, (1.72, 4.62), (1.40, 3.72), 0.060), (1, (-2.05, 5.72), (-1.92, 5.10), 0.045),
    (-1, (-2.00, 5.60), (-1.98, 5.02), 0.045),
]
DEEP = 0.24


def tear2d(p):
    """Distance (in the flank's plane) to the torn openings, < 0 inside; and to the narrow rents."""
    z, y, x = p[:, 2], p[:, 1], p[:, 0]
    q = np.stack([z, y, 0 * z], 1)
    ragged = 0.10 * noise(q, 5.5, 3) + 0.05 * noise(q, 13, 4)
    big = np.full(len(p), 9.0)
    for s, cz, cy, rz, ry, sl, seed in TEARS:
        dz, dy = z - cz, y - cy - sl * (z - cz)
        r = np.hypot(dz / rz, dy / ry)
        d = (r - 1) * min(rz, ry) + ragged
        # strands of hide left across it
        for k in range(2 if rz > 0.5 else 0):
            c0 = cz + (k - 0.5) * rz * 0.95 + 0.1 * math.sin(seed * 3 + k)
            line = np.abs(dz + cz - c0 - 0.45 * dy + 0.05 * np.sin(dy * 9 + seed)) * 0.9
            d = np.maximum(d, 0.050 - line + 0.05 * np.abs(dy))
        big = np.where(x * s > 0, np.minimum(big, d), big)
    slit = np.full(len(p), 9.0)
    for s, a, b, w in RENTS:
        a, b = np.array(a), np.array(b)
        ab = b - a
        r = np.stack([z, y], 1) - a
        t = np.clip(r @ ab / (ab @ ab), 0, 1)
        d = np.linalg.norm(r - np.multiply.outer(t, ab), axis=1) - w * np.sin(np.pi * np.clip(t * 0.94 + 0.03, 0, 1)) ** 0.7 + 0.35 * ragged
        slit = np.where(x * s > 0, np.minimum(slit, d), slit)
    return big, slit


def mirrored(p):
    q = p.copy()
    q[:, 0] = np.abs(q[:, 0])
    return q


def smooth_hide(p):
    """The body without its fur and tears."""
    q = mirrored(p)
    d = smin(trunk_f(p), neck_f(p), 0.28)
    d = smin(d, leg_f(q, FORE, False), 0.16)
    d = smin(d, leg_f(q, HIND, True), 0.16)
    return smin(d, np.minimum(head_f(p), 9), 0.10)


def fur(p):
    """Relief of the coat: locks running back along the trunk, down the neck and the legs."""
    y, z = p[:, 1], p[:, 2]
    down = np.clip(step(-z, 1.0, 1.7) + step(-y, -3.5, -3.0), 0, 1)
    a = p * V(5.5, 5.5, 1.5) + V(0, 1, 0) * (0.8 * z)[:, None]
    b = p * V(5.5, 1.5, 5.5)
    n = (1 - down) * noise(a, 1.0, 11) + down * noise(b, 1.0, 12)
    m = (1 - down) * noise(a, 2.6, 13) + down * noise(b, 2.6, 14)
    ruff = step(-z + 0.45 * (y - 5), 1.5, 2.1) * step(-(np.linalg.norm(p - NECK[2], axis=1)), -4, -0.75) * step(y, 3.2, 3.8)
    leg = step(-y, -3.0, -2.2)
    head = 1 - step(np.linalg.norm(p - (NECK[2] + NOSE) / 2, axis=1), 0.70, 0.95)
    amp = (0.030 + 0.050 * ruff) * (1 - 0.72 * leg) * (1 - 0.85 * head)
    return amp * (np.abs(n) * 2 - 0.6 + 0.55 * m)


def hide_f(p):
    d0 = smooth_hide(p)
    out = d0.copy()
    near = np.abs(d0) < 0.45
    if near.any():
        q = p[near]
        s = d0[near]
        big, slit = tear2d(q)
        lip = 0.030 * np.exp(-((big - 0.03) / 0.06) ** 2)
        d = s + fur(q) - lip
        d = smax(d, -np.maximum(big, -(s + DEEP)), 0.02)
        d = smax(d, -np.maximum(slit, -(s + 0.10)), 0.02)
        out[near] = d
    out = smin(out, jaw_f(p), 0.015)
    m = mirrored(p)
    for pts in (FORE, HIND):
        out = np.minimum(out, hoof_f(m, pts[3], pts[4]))
    return out


# ------------------------------------------------------------------ the pieces

def flank(z, y, s):
    """The smooth hide's surface at (z, y) on side `s`, and the way out."""
    x = np.linspace(0, 1.4, 500)
    p = np.stack([x * s, np.full(500, y), np.full(500, z)], 1)
    d = trunk_f(p) if y > 3.0 else smooth_hide(p)
    i = int(np.argmax(d > 0))
    return V(x[i] * s, y, z)


def ribs_f(s):
    chains = []
    for i in range(7):
        z0 = -1.10 + 0.31 * i
        pts = []
        for t in np.linspace(0, 1, 7):
            y = 4.98 - 1.32 * t
            z = z0 + 0.34 * t - 0.10 * math.sin(math.pi * t)
            pts.append(flank(z, y, s) * V(1, 1, 1) - V(s * 0.125, 0, 0))
        chains.append(pts)

    def f(p):
        d = None
        for pts in chains:
            e = tube(p, pts, [0.052, 0.058, 0.064, 0.066, 0.062, 0.056, 0.048], 0.02)
            d = e if d is None else np.minimum(d, e)
        d = d + 0.010 * noise(p, 9, 21)
        # only where the hide is open, a little under its edge
        big, _ = tear2d(p)
        return smax(np.maximum(d, 0.02 - p[:, 0] * s), big - 0.10, 0.01)
    return f


# an antler (right side): each branch its points and radii
def antler_branches(side):
    j = lambda x, y, z: V(x, y, z)
    main = [ANTLER, j(0.44, 7.34, -2.12), j(0.98, 7.72, -1.92), j(1.46, 8.24, -1.94), j(1.70, 8.86, -2.18), j(1.66, 9.40, -2.52)]
    b = [(main, [0.135, 0.125, 0.115, 0.095, 0.070, 0.022])]
    add = lambda pts, r: b.append((pts, r))
    add([main[0] + V(0.05, 0.10, 0), j(0.36, 7.10, -2.86), j(0.48, 7.34, -3.30), j(0.44, 7.78, -3.52)], [0.085, 0.070, 0.050, 0.016])  # brow
    if side > 0:
        add([main[1], j(0.72, 7.36, -2.62), j(0.96, 7.72, -3.02), j(0.98, 8.10, -3.16)], [0.080, 0.062, 0.044, 0.014])  # bez
    else:
        add([main[1], j(0.70, 7.34, -2.56), j(0.86, 7.52, -2.80)], [0.080, 0.064, 0.050])  # .. broken short
    add([main[2] + V(0.02, 0.02, 0), j(1.40, 8.02, -2.46), j(1.56, 8.52, -2.82), j(1.46, 8.98, -3.02)], [0.080, 0.062, 0.044, 0.014])  # tray
    add([main[3], j(1.92, 8.54, -1.70), j(2.22, 9.02, -1.72), j(2.24, 9.42, -1.92)], [0.075, 0.056, 0.038, 0.013])  # the crown
    add([main[4] - V(0, 0.12, 0), j(1.44, 9.10, -1.80), j(1.36, 9.50, -1.72)], [0.058, 0.040, 0.013])
    # twigs
    add([main[2] - V(0.2, 0.12, 0), j(0.80, 8.02, -1.60), j(0.94, 8.34, -1.50)], [0.046, 0.030, 0.010])
    add([j(1.56, 8.52, -2.82), j(1.80, 8.72, -3.00)], [0.036, 0.010])
    add([j(2.08, 8.80, -1.70), j(2.40, 8.86, -1.50)], [0.034, 0.010])
    out = []
    for pts, r in b:
        pts = [p.copy() for p in pts]
        if side < 0:  # not a mirror image: the left one leans a little lower and wider
            for p in pts:
                u = p - ANTLER
                a = -0.07
                u[0], u[1] = u[0] * math.cos(a) - u[1] * math.sin(a), u[0] * math.sin(a) + u[1] * math.cos(a)
                u[2] += 0.05 * u[1]
                p[:] = ANTLER + u
                p[0] *= -1
        out.append((pts, r))
    return out


def smooth_path(pts, rs, n):
    """A Catmull-Rom curve through the points."""
    P = np.array([2 * pts[0] - pts[1], *pts, 2 * pts[-1] - pts[-2]])
    out, rad = [], []
    for i in range(len(pts) - 1):
        a, b, c, d = P[i:i + 4]
        for t in np.linspace(0, 1, n, endpoint=False):
            out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t**3))
            rad.append(rs[i] + (rs[i + 1] - rs[i]) * t)
    return out + [pts[-1]], rad + [rs[-1]]


def antler_f(side):
    lines = [smooth_path(p, r, 4) for p, r in antler_branches(side)]

    def f(p):
        d = np.full(len(p), 9.0)
        for pts, rs in lines:
            lo, hi = np.min(pts, 0) - 0.25, np.max(pts, 0) + 0.25
            m = ((p > lo) & (p < hi)).all(1)
            if m.any():
                d[m] = smin(d[m], tube(p[m], pts, rs, 0.012), 0.035)
        d = smin(d, np.linalg.norm((p - ANTLER * V(side, 1, 1)) * V(1, 1.7, 1), axis=1) - 0.175, 0.03)  # the burr
        near = d < 0.2
        q = p[near]
        # bark: furrows along the branch, knots
        d[near] += 0.014 * noise(q * V(1, 0.5, 1), 13, 31) + 0.012 * np.clip(noise(q, 4.3, 32), 0, 1) * -2
        return d
    return f


def ear_f(p):
    q = mirrored(p)
    a, b = V(0.22, 6.72, -2.38), V(0.90, 7.00, -2.08)
    ax = unit(b - a)
    flat = unit(V(0.35, 0.05, -1) - ax * (V(0.35, 0.05, -1) @ ax))
    side = np.cross(ax, flat)
    r = q - a
    t = r @ ax / np.linalg.norm(b - a)
    w = 0.165 * np.clip(np.sin(np.pi * np.clip(t * 0.86 + 0.14, 0, 1)), 0, 1) ** 0.75 + 0.012
    u, v = r @ side, r @ flat
    d = np.hypot(u / w, (v - 0.55 * u * u / w) / 0.048) - 1
    d = d * 0.045
    return np.maximum(d, np.maximum(t - 1.0, -t) * 0.6)


def eye_f(p):
    return ellipsoid(mirrored(p), EYE - V(0.018, 0, 0), (0.088, 0.064, 0.098), (V(1, 0, 0), _up, MUZZLE))


# ------------------------------------------------------------------ strips: locks, moss, shreds

RNG = np.random.default_rng(1225)
RAGGED = {"wisp": 0.35, "shred": 0.35, "moss": 0.45, "crest": 0.25}


def strip(pts, widths, normal, thick=0.03):
    """A closed tapering strip through `pts`: a flat diamond in section, the last point sharp."""
    verts, faces = [], []
    n = len(pts) - 1
    for i in range(n):
        t = unit(pts[i + 1] - pts[max(i - 1, 0)])
        s = unit(np.cross(t, normal))
        m = np.cross(s, t)
        w, h = widths[i] / 2, max(thick * widths[i] / widths[0], 0.012)
        verts += [pts[i] - s * w, pts[i] - m * h, pts[i] + s * w, pts[i] + m * h]
    verts.append(pts[-1])
    for i in range(n - 1):
        a, b = 4 * i, 4 * (i + 1)
        for j in range(4):
            k = (j + 1) % 4
            faces += [(a + j, b + j, b + k), (a + j, b + k, a + k)]
    a = 4 * (n - 1)
    faces += [(a + j, 4 * n, a + (j + 1) % 4) for j in range(4)] + [(0, 1, 2), (0, 2, 3)]
    v, f = np.array(verts), np.array(faces)
    return v, f if volume(v, f) > 0 else f[:, ::-1]


def project(p, lift=0.0):
    """The nearest point of the smooth hide, and the way out of it."""
    p = p[None]
    for _ in range(12):
        g = kit.gradient(smooth_hide, p)[0]
        g = g / max(np.linalg.norm(g), 1e-6)
        p = p - g * smooth_hide(p)[0]
    return p[0] + g * lift, g


def locks():
    """(name, kind, bone or None for the hide's own weight at its root, verts, faces, 0..1 along it)"""
    out = []

    def add(kind, bone, root, course, w, normal, n=4, thick=0.035):
        pts = [root]
        for d in course:
            pts.append(pts[-1] + d)
        ws = [w * (0.8 + 0.4 * math.sin(math.pi * (i + 0.6) / n)) * (1 - 0.75 * (i / n) ** 1.6) * (1 + RAGGED.get(kind, 0) * RNG.uniform(-1, 1)) for i in range(n)]
        v, f = strip(pts, ws, normal, thick)
        along = np.minimum(np.arange(len(v)) // 4, n) / n
        out.append((f"{kind}{len(out)}", kind, bone, v, f, along))

    def bend(length, a, b, n=4, jitter=0.05):
        a, b = unit(a), unit(b)
        return [unit(a + (b - a) * (i / (n - 1))) * length / n + RNG.normal(0, jitter * length / n * 2, 3) for i in range(n)]

    # the ruff: long locks down the throat and the brisket
    for i in range(15):
        t = (i + 0.5) / 15
        s = (-1) ** i
        a = (0.15 + 0.95 * RNG.random()) * s
        c = np.array([V(0, 5.95, -2.60), V(0, 5.05, -2.35), V(0, 4.15, -2.05)])
        q = c[0] * (1 - t) + c[2] * t + V(0, 0.08, 0.10 * math.sin(math.pi * t))
        root, g = project(q + V(math.sin(a) * 0.6, 0, -math.cos(a) * 0.6), -0.05)
        length = (0.62 + 0.55 * t) * RNG.uniform(0.85, 1.15)
        bone = None if t < 0.30 else "Mane1" if t < 0.6 else "Mane2"  # (the topmost stay on the throat)
        add("ruff", bone, root, bend(length, V(0, -1, 0) + g * 0.45, V(0, -1, 0.12) + g * 0.05), 0.26 + 0.10 * t, g)
    # the crest: along the neck's back to the withers, laid back
    for i in range(12):
        t = i / 11
        q = V(0.09 * (-1) ** i, 6.72 - 1.50 * t, -2.02 + 1.25 * t)
        root, g = project(q + V(0, 0.25, 0.25), -0.05)
        back = V(0, -0.55 + 0.25 * t, 1.0)
        add("crest", None, root, bend(RNG.uniform(0.45, 0.90), back + g * 0.55 + V(0.3 * (-1) ** i, 0, 0), back + V(0.25 * (-1) ** i, -0.7, 0)), 0.26, V(1, 0.35 * (-1) ** i, 0), 4, 0.02)
    # torn hide under the belly and off the elbows, stifles and rump
    for x, y, z, l in ((0.25, 3.40, -0.55, 0.62), (-0.30, 3.45, -0.15, 0.80), (0.18, 3.55, 0.30, 0.55), (-0.15, 3.60, 0.62, 0.62), (0.36, 3.62, 0.72, 0.70),
                       (-0.12, 3.30, -0.85, 0.50), (0.52, 3.30, -0.62, 0.55), (-0.52, 3.28, -0.60, 0.70)):
        root, g = project(V(x, y, z), -0.05)
        add("shred", None, root, bend(l, V(0, -1, 0.25), V(0, -1, 0.55)), 0.24, V(1, 0, 0.3) if abs(x) > 0.2 else V(0.3, 0, 1))
    # mist and torn hair streaming back off the legs
    for pts, end in ((FORE, "F"), (HIND, "H")):
        for s, side in ((-1, "L"), (1, "R")):
            m = V(s, 1, 1)
            rows = ((1, 0.30, 1.20, 0.24, 0.25), (1, 0.80, 0.95, 0.18, 0.45), (2, 0.18, 1.15, 0.21, 0.35), (2, 0.62, 0.85, 0.16, 0.8), (3, 0.0, 1.05, 0.20, 1.6))
            for j, (seg, t, l, w, back) in enumerate(rows):
                # each hangs off the back of the leg and is drawn out behind it, like smoke
                at = (pts[seg] * (1 - t) + pts[seg + 1] * t) * m
                away = V(s * RNG.uniform(-0.25, 0.55), 0, 1)
                root = at + unit(away) * (0.05 if seg > 1 else 0.10)
                names = ("Shoulder", "Elbow", "Knee", "Hoof") if end == "F" else ("Hip", "Stifle", "Hock", "Hoof")
                l *= RNG.uniform(0.85, 1.15)
                course = bend(l, unit(away) * back + V(0, -1 if seg < 3 else -0.25, 0), unit(away) + V(0, -0.45 if seg < 3 else 0.12, 0), 5, 0.12)
                add("wisp", f"{end}{side}_{names[seg]}", root, course, w * RNG.uniform(0.9, 1.15), V(s, 0.1, 0.1 * s), 5, 0.035)
    # the tail
    for x, l, w in ((0, 0.98, 0.34), (0.12, 0.78, 0.22), (-0.13, 0.84, 0.22)):
        add("tail", "Tail", V(x * 0.6, 4.86, 1.98), bend(l, V(x, -0.55, 1), V(x * 0.6, -1, 0.22)), w, V(0, 0.5, 1) if x == 0 else V(0.4 * np.sign(x), 0.4, 1), 4, 0.07)
    # moss hanging from the antlers
    for side in (1, -1):
        br = antler_branches(side)
        for b, i, t, l in ((0, 1, 0.35, 0.55), (0, 1, 0.75, 0.95), (0, 2, 0.45, 0.70), (0, 2, 0.70, 1.15), (0, 3, 0.7, 0.60), (3, 1, 0.3, 0.85), (4, 0, 0.8, 0.80), (1, 1, 0.3, 0.50),
                           (2, 0, 0.8, 0.70), (3, 1, 0.7, 0.45)):
            if side < 0:
                l *= RNG.uniform(0.7, 1.3)
            path, _ = smooth_path(*br[b], 4)
            k = min((i + t) * 4, len(path) - 1.001)
            at = path[int(k)] + (path[int(k) + 1] - path[int(k)]) * (k % 1)
            add("moss", "Head", at + V(0, 0.03, 0), bend(l * RNG.uniform(0.85, 1.15), V(0, -1, 0), V(0.05, -1, 0.1), 4, 0.16), 0.125, V(RNG.normal(), 0, 1), 4, 0.04)
    return out


# ------------------------------------------------------------------ paint

COAT, COAT_DARK, COAT_LIGHT = rgb("#39454F"), rgb("#1B2229"), rgb("#66757C")
FROST, LEG = rgb("#93A2A3"), rgb("#1E252B")
GLOW, GLOW_DEEP, GLOW_CORE = rgb("#86D3C8"), rgb("#3C8584"), rgb("#CFF5EA")
BONE, BONE_DARK = rgb("#C6C5B0"), rgb("#5F6A60")
BARK, BARK_DARK, BARK_TIP = rgb("#5F5749"), rgb("#2B2925"), rgb("#A39A83")
MOSS_A, MOSS_B, MOSS_C = rgb("#39452F"), rgb("#667256"), rgb("#93A597")
HOOF, NOSE_C = rgb("#14171A"), rgb("#12161A")


def paint(kind, p, n, q, shade):
    lap = [(b * n).sum(1) for b in kit.bends(p, q)]
    h = np.linalg.norm(p[q[:, 0]] - p[q[:, 1]], axis=1).mean()
    ridge = np.clip(lap[0] / (0.35 * h), -1, 1)
    broad = np.clip(lap[1] / (1.6 * h), -1, 1)
    big, mid, fine = fbm(p, 0.9, 71), fbm(p, 2.8, 72), fbm(p, 10, 73, 2)
    one = lambda c: np.tile(c, (len(p), 1))
    y, z = p[:, 1], p[:, 2]
    glow = np.zeros(len(p))
    if kind == "hide":
        s = smooth_hide(p)
        tear, slit = tear2d(p)
        c = mix(one(COAT), COAT_LIGHT, 0.12 + 0.45 * mid + 0.30 * big)
        c = mix(c, COAT_DARK, step(fine + 0.6 * mid, 0.15, 0.6) * 0.45)
        # a dark line along the back, legs dark from the knee down, the belly paler
        c = mix(c, COAT_DARK, step(y + 0.10 * mid, 4.95, 5.25) * step(z, -1.3, -0.7) * 0.75)
        c = mix(c, LEG, step(-y + 0.25 * mid, -2.9, -1.7) * 0.85)
        # hoarfrost: the ruff, the rump, the brows
        ruff = step(-z + 0.45 * (y - 5), 1.45, 2.05) * step(y, 3.4, 4.2)
        head = 1 - step(np.linalg.norm(p - (NECK[2] + NOSE) / 2, axis=1), 0.70, 0.95)
        c = mix(c, FROST, ruff * (1 - head) * np.clip(0.42 + 0.5 * ridge + 0.4 * mid + 0.25 * broad, 0, 0.9))
        c = mix(c, FROST, step(z, 1.75, 2.15) * step(y, 3.6, 4.2) * 0.5)
        c = mix(c, FROST, np.clip(broad * 0.5 + ridge * 0.4 - 0.12, 0, 1) * 0.45 * step(y, 1.5, 3))
        c = mix(c, COAT_DARK, np.clip(-broad, 0, 1) * 0.65)
        # the face: a dark mask down the nose, frost on the cheek and the jaw
        f = (p - NECK[2]) @ MUZZLE
        u = (p - NECK[2]) @ _up
        c = mix(c, COAT_DARK, head * step(u, 0.02, 0.16) * 0.6)
        c = mix(c, FROST, head * step(-u, 0.03, 0.14) * step(-f, -1.02, -0.7) * 0.55)
        c = mix(c, NOSE_C, step(f, 1.12, 1.22) * head * 0.9)
        c = mix(c, COAT_DARK, step(y, 6.72, 6.88) * 0.85)  # the antlers' roots: no frost on their edges
        # the eye sockets glow a little round the eye
        e = np.linalg.norm(mirrored(p) - EYE, axis=1)
        c = mix(c, NOSE_C, head * (1 - step(e, 0.12, 0.24)) * 0.8)
        c = mix(c, GLOW, head * (1 - step(e, 0.085, 0.145)) * 0.8)
        # hooves
        c = mix(c, HOOF, step(-y, -0.34, -0.26) * 0.9)
        c = mix(c, COAT_LIGHT, np.exp(-((y - 0.36) / 0.05) ** 2) * 0.35)
        # the tears: a dark burnt rim, inside it the light, strongest in the middle and low down
        rim = np.exp(-((tear - 0.035) / 0.05) ** 2)
        c = mix(c, NOSE_C, rim * 0.75)
        inside = step(-s, 0.07, 0.15) * (step(-tear, -0.03, 0.01))
        flick = 0.5 + 0.5 * fbm(p, 2.2, 95)
        lit = np.clip(0.42 + 2.4 * np.clip(-tear, 0, 0.3) + 0.35 * flick, 0, 1)
        g = mix(one(GLOW_DEEP), GLOW, lit * 1.25)
        g = mix(g, GLOW_CORE, step(lit + 0.25 * mid, 0.72, 1.0) * 0.75)
        c = mix(c, g, inside)
        cut = (1 - step(slit, -0.015, 0.015)) * step(-s, 0.02, 0.05)
        c = mix(c, NOSE_C, np.exp(-((slit - 0.02) / 0.035) ** 2) * 0.7)
        c = mix(c, mix(one(GLOW), GLOW_CORE, step(-slit, 0.012, 0.045)), cut)
        # its light on the hide around
        c = mix(c, GLOW, np.exp(-np.clip(np.minimum(tear, slit * 1.3), 0, 9) / 0.10) * 0.22 * (1 - inside))
        glow = np.maximum(inside * (0.45 + 0.5 * lit), cut)
    elif kind == "ribs":
        c = mix(one(BONE), BONE_DARK, np.clip(0.18 + 0.5 * mid + 0.8 * step(-np.abs(n[:, 0]), -0.75, -0.2), 0, 1))
        c = mix(c, GLOW_DEEP, step(-np.abs(n[:, 0]), -0.55, 0.1) * 0.5)
        glow += 0.25
    elif kind == "antler":
        c = mix(one(BARK), BARK_DARK, 0.25 + 0.7 * mid + 0.8 * np.clip(-ridge, 0, 1) + 0.5 * fine)
        t = np.linalg.norm(p - ANTLER * V(np.sign(p[:, 0].mean()), 1, 1), axis=1)
        c = mix(c, BARK_TIP, np.clip(0.55 * ridge + 0.25 * fine, 0, 1) + step(t + 0.4 * mid, 1.5, 3.0) * 0.40)
        grow = step(fbm(p, 1.9, 90) + 0.3 * fine + 0.35 * n[:, 1], 0.05, 0.40) * (1 - step(t, 2.0, 2.9))
        c = mix(c, mix(one(MOSS_A), MOSS_B, 0.5 + 0.8 * mid + 0.4 * ridge), grow * 0.9)
    elif kind == "ear":
        c = mix(one(COAT), COAT_DARK, 0.3 + 0.6 * mid)
        c = mix(c, FROST, step(-n[:, 2], 0.2, 0.7) * 0.45)
        c = mix(c, COAT_DARK, step(np.abs(p[:, 0]), 0.62, 0.85) * 0.6)
    elif kind == "eye":
        c = mix(one(GLOW_CORE), rgb("#E6FFF6"), 0.6 + 0 * mid)
        glow += 1
    k = 0.34 + 0.66 * np.clip(shade, 0, 1) ** 1.1
    k = k + (1 - k) * np.clip(glow, 0, 1)
    c = c * np.stack([k ** 1.08, k, k ** 0.92], 1)
    c = c * (0.92 + 0.13 * n[:, 1:2] * (1 - glow[:, None]))
    return np.clip(c, 0.002, 1)


def strip_paint(kind, v, along, i):
    one = lambda c: np.tile(c, (len(v), 1))
    j = noise(v, 5, i)
    if kind == "moss":
        c = mix(one(MOSS_A), MOSS_B, 0.25 + 0.7 * along + 0.5 * j)
        return mix(c, MOSS_C, step(along, 0.7, 1.0) * 0.6)
    if kind in ("ruff", "tail"):
        c = mix(one(COAT), FROST, 0.15 + 0.85 * along + 0.25 * j)
        return mix(c, COAT_DARK, (1 - along) * 0.35)
    if kind == "crest":
        return mix(one(COAT_DARK), COAT_LIGHT, 0.15 + 0.65 * along + 0.3 * j)
    # shreds and wisps: hide that turns to cold mist toward the tip
    c = mix(one(LEG if kind == "wisp" else COAT_DARK), rgb("#5B7A80"), step(along, 0.10, 0.6))
    return mix(c, rgb("#A6CFC8"), step(along, 0.45, 1.0) * 0.9)


def shading(f, p, n):
    occ, w = 0, 1.0
    for d in (0.05, 0.12, 0.26, 0.5):
        occ = occ + w * np.clip(d - evaluate(f, p + n * d), 0, d) / d
        w *= 0.72
    return 1 - np.clip(occ / 1.9, 0, 1)


# ------------------------------------------------------------------ the bones' weights on the hide

def weights(p, names):
    """n x bones: the hide's parts by their nearness, each part's bones by the place along it."""
    q = mirrored(p)
    parts = {"trunk": trunk_f(p), "neck": neck_f(p), "head": np.minimum(head_f(p), jaw_f(p)), "F": np.minimum(leg_f(q, FORE, False), hoof_f(q, FORE[3], FORE[4])),
             "H": np.minimum(leg_f(q, HIND, True), hoof_f(q, HIND[3], HIND[4]))}
    # a leg's top belongs to the trunk that covers it: its hold grows down from the joint
    parts["F"] = parts["F"] + 0.55 * step(p[:, 1], 3.35, 4.9)
    parts["H"] = parts["H"] + 0.55 * step(p[:, 1], 3.45, 5.0)
    keys = list(parts)
    d = np.stack([parts[k] for k in keys], 1)
    d = d - d.min(1, keepdims=True)
    share = np.exp(-(d / 0.13) ** 1.3)
    share /= share.sum(1, keepdims=True)
    W = np.zeros((len(p), len(names)))
    I = {n: i for i, n in enumerate(names)}
    put = lambda bone, w: W.__setitem__((slice(None), I[bone]), W[:, I[bone]] + w)
    t = share[:, 0]
    z = p[:, 2]
    rear, fore = step(z, 0.30, 1.05), step(-z, 0.05, 0.75)
    put("Pelvis", t * rear)
    put("Chest", t * fore)
    put("Spine", t * (1 - rear) * (1 - fore))

    def chain(w, bones, joints, soft):
        """Along a chain: bone i takes over from i - 1 about joint i, across the plane that halves its bend."""
        hold = w
        for i in range(len(bones) - 1):
            a, b, c = joints[i], joints[i + 1], joints[i + 2]
            half = unit(unit(b - a) + unit(c - b))
            u = step((p * M - b) @ half, -soft[i], soft[i])
            put(bones[i], hold * (1 - u))
            hold = hold * u
        put(bones[-1], hold)
    M = V(1, 1, 1)
    chain(share[:, 1], ["Chest", "Neck1", "Neck2", "Head"], [V(0, 4.3, -0.6), *NECK, NOSE], [0.45, 0.45, 0.28])
    f = (p - JAW) @ MUZZLE
    jaw = step(head_f(p) - jaw_f(p), 0.0, 0.05) * step(f, 0.0, 0.20)
    put("Jaw", share[:, 2] * jaw)
    put("Head", share[:, 2] * (1 - jaw))
    for k, pts, bones in (("F", FORE, ("Shoulder", "Elbow", "Knee", "Hoof")), ("H", HIND, ("Hip", "Stifle", "Hock", "Hoof"))):
        for s, side in ((-1, "L"), (1, "R")):
            M = V(s, 1, 1)
            w = share[:, keys.index(k)] * (p[:, 0] * s > 0)
            chain(w, [f"{k}{side}_{b}" for b in bones], pts, [0.24, 0.13, 0.10])
    # four at most
    cut = np.sort(W, 1)[:, -4][:, None]
    W = np.where((W >= cut) & (W > 0.02), W, 0)
    return W / W.sum(1, keepdims=True)


# ------------------------------------------------------------------ Blender

def reduce(bpy, name, v, f, tris, keep=None):
    """kit.reduce with a share of detail kept by vertex (`keep` 0..1: 1 loses the least)."""
    ob = mesh_object(bpy, name, v, f)
    ob.modifiers.new("tri", "TRIANGULATE")
    m = ob.modifiers.new("dec", "DECIMATE")
    m.use_collapse_triangulate = True
    if keep is not None:
        g = ob.vertex_groups.new(name="keep")
        for lo in range(20):
            ids = np.nonzero((keep * 19.99).astype(int) == lo)[0]
            if len(ids):
                g.add(ids.tolist(), 1 - lo / 20, "REPLACE")
        m.vertex_group, m.vertex_group_factor = "keep", 1.0
    m.ratio = tris / (2 * len(f))
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    ob.modifiers.clear()
    ob.data = me
    out = kit.arrays(ob)
    bpy.data.objects.remove(ob)
    return out


def solid_pieces():
    """(name, bone or None = weighted, kind, distance function, box, grid step, triangles)"""
    return [
        ("hide", None, "hide", hide_f, (V(-1.15, -0.06, -3.85), V(1.15, 7.25, 2.50)), 0.030, 4030),
        ("ribsR", "Spine", "ribs", ribs_f(1), (V(-0.05, 3.3, -1.6), V(1.0, 5.4, 1.6)), 0.016, 330),
        ("ribsL", "Spine", "ribs", ribs_f(-1), (V(-1.0, 3.3, -1.6), V(0.05, 5.4, 1.6)), 0.016, 270),
        ("antlerR", "Head", "antler", antler_f(1), (V(-0.10, 6.6, -3.80), V(2.75, 9.75, -1.20)), 0.020, 860),
        ("antlerL", "Head", "antler", antler_f(-1), (V(-2.95, 6.4, -3.80), V(0.10, 9.75, -1.00)), 0.020, 800),
        ("earR", "EarR", "ear", ear_f, (V(0.12, 6.4, -2.75), V(1.1, 7.3, -1.8)), 0.012, 64),
        ("earL", "EarL", "ear", ear_f, (V(-1.1, 6.4, -2.75), V(-0.12, 7.3, -1.8)), 0.012, 64),
        ("eyeR", "Head", "eye", eye_f, (EYE - 0.17, EYE + 0.17), 0.010, 40),
        ("eyeL", "Head", "eye", eye_f, ((EYE * FLIP) - 0.17, (EYE * FLIP) + 0.17), 0.010, 40),
    ]


def biggest(v, f):
    """The connected bodies of a mesh with more than 60 triangles (crumbs the tears leave are dropped)."""
    parent = np.arange(len(v))
    edges = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]] if f.shape[1] == 3 else [f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 3]]])
    while True:
        low = np.minimum(parent[edges[:, 0]], parent[edges[:, 1]])
        new = parent.copy()
        np.minimum.at(new, edges[:, 0], low)
        np.minimum.at(new, edges[:, 1], low)
        new = new[new]
        if (new == parent).all():
            break
        parent = new
    ids, count = np.unique(parent[f[:, 0]], return_counts=True)
    keep = np.isin(parent[f[:, 0]], ids[count > max(60, 0.004 * len(f))])
    f = f[keep]
    used = np.unique(f)
    at = np.full(len(v), -1)
    at[used] = np.arange(len(used))
    return v[used], at[f]


def build():
    import bpy, time
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.threads_mode, sc.render.threads = "FIXED", 2
    bones = skeleton()
    names = [b[0] for b in bones]
    done = []

    def everything(p):
        return np.minimum(hide_f(p), 0.8)
    t0 = time.time()
    for name, bone, kind, f, box, h, tris in solid_pieces():
        v, q = kit.surface(f, box, h)
        v, q = biggest(v, q)
        n = kit.gradient(f, v)
        n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
        shade = shading(everything if kind in ("hide", "ribs") else f, v, n) if kind != "ribs" else 0.55 + 0.45 * shading(f, v, n)
        col = paint(kind, v, n, q, shade)
        keep = None
        if kind == "hide":
            keep = np.clip(1 - step(np.linalg.norm(v - (NECK[2] + NOSE) / 2, axis=1), 0.75, 1.1) * 0.55, 0, 1)
            keep = np.maximum(keep, 0.9 * step(-v[:, 1], -2.3, -1.6))
            keep = np.maximum(keep, 0.75 * np.exp(-(tear2d(v)[0] / 0.08) ** 2) * (np.abs(smooth_hide(v)) < 0.4))
        lv, lf = reduce(bpy, name, v, q, tris, keep)
        kit.check_solid(name, lv, lf)
        done.append(dict(name=name, bone=bone, v=v, q=q, col=col, lv=lv, lf=lf))
        print(f"  {name}: {len(v)} fine vertices, {len(lf)} triangles, {time.time() - t0:.0f} s", flush=True)
    for i, (name, kind, bone, v, f, along) in enumerate(locks()):
        kit.check_solid(name, v, f)
        # finer rows for the paint, the shape the same
        done.append(dict(name=name, bone=bone, root=None if bone else v[:4].mean(0), v=v, q=f, col=strip_paint(kind, v, along, i), lv=v, lf=f))

    gap = lambda i: V((i % 9) * 7.0, 0, (i // 9) * 8.0)

    def joined(name, vk, fk):
        vs, fs, base = [], [], 0
        for i, d in enumerate(done):
            vs.append(d[vk] + gap(i))
            fs += (d[fk] + base).tolist()
            base += len(d[vk])
        return mesh_object(bpy, name, np.concatenate(vs), fs)
    fine, low = joined("fine", "v", "q"), joined("low", "lv", "lf")
    bpy.context.view_layer.objects.active = low
    low.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.0, area_weight=0.6, correct_aspect=True, scale_to_bounds=False)
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.average_islands_scale()
    bpy.ops.object.mode_set(mode="OBJECT")
    # the head and its eyes take a denser texture, the strips a sparser one
    uvl = low.data.uv_layers[0].data
    uv = np.empty(len(low.data.loops) * 2)
    uvl.foreach_get("uv", uv)
    uv = uv.reshape(-1, 3, 2)
    size = np.concatenate([np.where(np.linalg.norm(d["lv"][d["lf"]].mean(1) - (NECK[2] + NOSE) / 2, axis=1) < 0.85, 1.7, 1.0) if d["name"] == "hide"
                           else np.full(len(d["lf"]), 1.7 if d["name"][:3] == "eye" else 1.15 if d["name"][:3] in ("rib", "ear") else 0.8 if d["name"][:3] == "ant" else 0.55) for d in done])
    uvl.foreach_set("uv", island_scale(uv, size).ravel())
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.pack_islands(rotate=True, margin_method="ADD", margin=0.0028, shape_method="CONCAVE")
    bpy.ops.object.mode_set(mode="OBJECT")
    uvl = low.data.uv_layers[0].data
    uv = np.empty(len(low.data.loops) * 2)
    uvl.foreach_get("uv", uv)
    uv = uv.reshape(-1, 3, 2)

    a = fine.data.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
    a.data.foreach_set("color", np.concatenate([np.c_[d["col"], np.ones(len(d["col"]))] for d in done]).ravel())
    images = bake(bpy, fine, low)
    bpy.data.objects.remove(fine)
    bpy.data.objects.remove(low)

    V_, F_, W_ = [], [], []
    base = 0
    for d in done:
        v = d["lv"]
        if d["bone"]:
            w = np.zeros((len(v), len(names)))
            w[:, names.index(d["bone"])] = 1
            if d["name"].startswith("ribs"):  # the cage goes with the hide around it
                w = weights(v * V(1.12, 1, 1), names)
        elif d.get("root") is not None:
            w = np.repeat(weights(project(d["root"])[0][None], names), len(v), 0)
        else:
            w = weights(v, names)
        V_.append(v)
        F_.append(d["lf"] + base)
        W_.append(w)
        base += len(v)
    v, f, w = np.concatenate(V_), np.concatenate(F_), np.concatenate(W_)
    print(f"lowest point {v[:, 1].min():.4f}, most bones a vertex {(w > 0).sum(1).max()}")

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
    ob.data.uv_layers.new(name="UVMap").data.foreach_set("uv", uv.reshape(-1))
    for j, name in enumerate(names):
        g = ob.vertex_groups.new(name=name)
        for i in np.nonzero(w[:, j])[0]:
            g.add([int(i)], float(w[i, j]), "REPLACE")
    ob.data.materials.append(kit.material(bpy, images))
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
    json.dump({"model": NAME, "source": "art/zespol/potwory/spectralStag/build.py", "units": "studs", "size": r(size), "centre": r(mid),
               "bones": [{"name": n, "parent": p, "head": r(a), "tail": r(c)} for n, p, a, c in bones]}, open(DUMP, "w"), indent=1)
    print(f"{NAME}: {len(f)} triangles, {len(v)} vertices, {len(bones)} bones; box {r(size)} centre {r(mid)}")
    body = done[0]["lv"]
    back = body[(np.abs(body[:, 2] + 0.9) < 0.4)]
    print(f"  withers {back[:, 1].max():.2f}, body width {2 * np.abs(body[:, 0]).max():.2f}, belly {body[(np.abs(body[:, 2]) < 0.4), 1].min():.2f}")


def island_scale(uv, size):
    """Each UV island scaled about its middle by the greatest `size` of its triangles."""
    keys = np.round(uv.reshape(-1, 2) * 1e5).astype(np.int64)
    _, ids = np.unique(keys, axis=0, return_inverse=True)
    ids = ids.reshape(-1, 3)
    parent = np.arange(ids.max() + 1)
    while True:
        low = parent[ids].min(1)
        new = parent.copy()
        for k in range(3):
            np.minimum.at(new, ids[:, k], low)
        new = new[new]
        if (new == parent).all():
            break
        parent = new
    isl = parent[ids[:, 0]]
    _, isl = np.unique(isl, return_inverse=True)
    n = isl.max() + 1
    s = np.zeros(n)
    np.maximum.at(s, isl, size)
    c = np.stack([np.bincount(isl, uv[:, :, k].mean(1), n) for k in (0, 1)], 1) / np.bincount(isl, minlength=n)[:, None]
    return (uv - c[isl][:, None]) * s[isl][:, None, None] + c[isl][:, None]


def bake(bpy, fine, low):
    """The fine mesh's colour and relief on the reduced one (as the crab's, with a cage for a bigger beast)."""
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    fm = bpy.data.materials.new("paint")
    fm.use_nodes = True
    nt = fm.node_tree
    N, L = nt.nodes, nt.links.new
    out, geo = N["Material Output"], N.new("ShaderNodeNewGeometry")
    col, em = N.new("ShaderNodeAttribute"), N.new("ShaderNodeEmission")
    col.attribute_name = "Col"
    # a grain of hair finer than the vertices
    tex, tex2, add = N.new("ShaderNodeTexNoise"), N.new("ShaderNodeTexNoise"), N.new("ShaderNodeMath")
    sq = N.new("ShaderNodeVectorMath")
    sq.operation = "MULTIPLY"
    sq.inputs[1].default_value = (1, 0.55, 0.32)
    tex.inputs["Scale"].default_value, tex.inputs["Detail"].default_value = 17, 4
    tex2.inputs["Scale"].default_value, tex2.inputs["Detail"].default_value = 48, 2
    L(geo.outputs["Position"], sq.inputs[0])
    for t in (tex, tex2):
        L(sq.outputs[0], t.inputs["Vector"])
    L(tex.outputs["Fac"], add.inputs[0])
    L(tex2.outputs["Fac"], add.inputs[1])
    rng, mx = N.new("ShaderNodeMapRange"), N.new("ShaderNodeVectorMath")
    rng.inputs["From Min"].default_value, rng.inputs["From Max"].default_value = 0.7, 1.3
    rng.inputs["To Min"].default_value, rng.inputs["To Max"].default_value = 0.76, 1.22
    mx.operation = "SCALE"
    L(add.outputs[0], rng.inputs["Value"])
    L(col.outputs["Color"], mx.inputs[0])
    L(rng.outputs[0], mx.inputs["Scale"])
    L(mx.outputs[0], em.inputs["Color"])
    bump = N.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = 0.35, 0.035
    L(add.outputs[0], bump.inputs["Height"])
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
    for key, kind in (("color", "EMIT"), ("normal", "NORMAL")):
        im = bpy.data.images.new(f"{NAME}_{key}", TEX, TEX)
        if key == "normal":
            im.colorspace_settings.name = "Non-Color"
        node.image = im
        L((em.outputs[0] if key == "color" else N["Principled BSDF"].outputs[0]), out.inputs["Surface"])
        sc.cycles.samples = 8
        bpy.ops.object.bake(type=kind, use_selected_to_active=True, cage_extrusion=0.07, max_ray_distance=0.18, margin=8)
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
