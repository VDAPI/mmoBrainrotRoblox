"""Gargoyle (gargulec, Duskwood's Blood Cliffs, levels 38-45): the whole monster made here, no source files.

  python3 art/zespol/potwory/gargoyle/build.py                 the model, texture, FBX, GLB and the bones' dump
  python3 art/zespol/potwory/gargoyle/build.py --render DIR    .. and the pictures (needs poses.json, see pozy.luau)
  python3 art/zespol/potwory/gargoyle/build.py --only-render DIR   the pictures of the model built before

Made the shore crab's way (../shoreCrab/build.py, whose meshing, reducing and baking are used here): solids given by
distance functions, meshed finely, painted per vertex, reduced and baked onto the reduced mesh (colour + normal map,
1024). Places are studs in the game's frame (front -Z, up +Y, its right +X, feet on y = 0). Unlike the crab the limbs are
one surface each, their skin blended over the joints; the left arm, leg and wing are the right ones mirrored (they share
the texture). The bones carry the names of Logic/BipedPose; Wing* and WingTip* are driven through the pose's clavicle and
toe keys (Data/MonsterRigs/gargoyle).
"""
import importlib.util, json, math, os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "../../../.."))
NAME = "gargoyle"
DUMP = os.path.join(REPO, "tools/anim/rigs", NAME + ".json")


def sibling(file, name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, "../shoreCrab", file))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    m.HERE, m.NAME = HERE, NAME
    return m


K = sibling("build.py", "crab_build")
V, unit, smin, smax, cone, curve, bezier, ellipsoid = K.V, K.unit, K.smin, K.smax, K.cone, K.curve, K.bezier, K.ellipsoid
noise, fbm, planed, rgb, mix, step, evaluate = K.noise, K.fbm, K.planed, K.rgb, K.mix, K.step, K.evaluate
AXES = (V(1, 0, 0), V(0, 1, 0), V(0, 0, 1))
FLIP = V(-1, 1, 1)

# ------------------------------------------------------------------ the skeleton (the right side; the left mirrored)

# The pieces are drawn standing upright, then the trunk is bowed about the pelvis and the rest moved with it: BOWED
# turns the trunk's places (and TRUNK the points of space back to the drawing), *_AT is where a limb's drawing goes.
BOW, PIVOT = math.radians(17), V(0, 2.10, 0.30)
_c, _s = math.cos(BOW), math.sin(BOW)
TURN = np.array([[1, 0, 0], [0, _c, _s], [0, -_s, _c]])  # up goes ahead (-Z)
BOWED = lambda x: PIVOT + TURN @ (x - PIVOT) + V(0, 0, 0.10)
TRUNK = lambda p: (p - V(0, 0, 0.10) - PIVOT) @ TURN + PIVOT
HEAD_AT = BOWED(V(0, 4.34, -0.78)) - V(0, 4.34, -0.78) + V(0, 0.06, 0.16)
ARM_AT = BOWED(V(1.08, 3.78, -0.16)) - V(1.08, 3.78, -0.16) + V(0.06, 0, 0)
LEG_AT = V(0.09, 0, 0)
WING_AT = BOWED(V(0.40, 3.90, 0.50)) - V(0.40, 3.90, 0.50)

HIPS, SPINE, SPINE1, SPINE2, NECK = [BOWED(x) for x in (V(0, 2.05, 0.30), V(0, 2.42, 0.24), V(0, 2.92, 0.14), V(0, 3.42, 0.00), V(0, 4.02, -0.42))]
HEAD, CROWN = V(0, 4.34, -0.78) + HEAD_AT, V(0, 4.75, -1.15) + HEAD_AT
# the arm bends in the plane it hangs in, as Logic/BipedPose turns it (out 0.30, back 0.23, the elbow 0.90 rad:
# Data/MonsterStyles/Gargoyle REST), so the pose of the model's own rest is the model as it was made
SHOULDER, ELBOW, WRIST, HAND_END = V(1.08, 3.78, -0.16), V(1.432, 2.644, 0.119), V(1.719, 1.716, -0.651), V(1.67, 0.84, -1.05)
FIST = WRIST - V(1.56, 1.66, -0.52)  # where the hand's drawing goes
HIP, KNEE, ANKLE, TOE = V(0.46, 1.92, 0.28), V(0.86, 1.24, -0.34), V(0.84, 0.34, 0.26), V(0.92, 0.08, -0.62)
WING, WING_WRIST = V(0.40, 3.90, 0.50), V(1.22, 5.82, 1.10)
# the wing's fingers from its wrist: the tips, folded
FINGERS = [V(1.34, 2.62, 1.42), V(1.52, 2.78, 2.02), V(1.62, 3.32, 2.55)]
WING_FOOT = V(0.50, 2.78, 0.86)  # where the membrane meets the back


def skeleton():
    bones = [("Hips", None, HIPS, SPINE), ("Spine", "Hips", SPINE, SPINE1), ("Spine1", "Spine", SPINE1, SPINE2),
             ("Spine2", "Spine1", SPINE2, NECK), ("Neck", "Spine2", NECK, HEAD), ("Head", "Neck", HEAD, CROWN)]
    for side, m in (("Left", FLIP), ("Right", V(1, 1, 1))):
        s = side[0]
        for at, chained in ((ARM_AT, (("Arm", "Spine2", SHOULDER, ELBOW), ("ForeArm", "Arm", ELBOW, WRIST), ("Hand", "ForeArm", WRIST, HAND_END))),
                            (LEG_AT, (("UpLeg", "Hips", HIP, KNEE), ("Leg", "UpLeg", KNEE, ANKLE), ("Foot", "Leg", ANKLE, TOE)))):
            for name, parent, a, b in chained:
                bones.append((side + name, parent if parent in ("Spine2", "Hips") else side + parent, (a + at) * m, (b + at) * m))
        bones += [(f"Wing{s}", "Spine2", (WING + WING_AT) * m, (WING_WRIST + WING_AT) * m),
                  (f"WingTip{s}", f"Wing{s}", (WING_WRIST + WING_AT) * m, (FINGERS[1] + WING_AT) * m)]
    return bones


def chain(p, names, joints, bands):
    """Weights along a chain of bones: across joint i (its place, the way over it) the skin passes from bone i to i + 1."""
    out, left = {}, np.ones(len(p))
    for name, (at, way), band in zip(names, joints, bands):
        t = step((p - at) @ unit(way), -band, band)
        out[name] = left * (1 - t)
        left = left * t
    out[names[-1]] = left
    return out


def over(a, b, c):
    return b, unit(b - a) + unit(c - b)


def skin_body(p):
    return chain(p, ["Hips", "Spine", "Spine1", "Spine2", "Neck"],
                 [over(HIPS, SPINE, SPINE1), over(SPINE, SPINE1, SPINE2), over(SPINE1, SPINE2, NECK), over(SPINE2, NECK, HEAD)],
                 [0.22, 0.24, 0.24, 0.20])


def skin_arm(p):
    p = p - ARM_AT
    return chain(p, ["RightArm", "RightForeArm", "RightHand"], [over(SHOULDER, ELBOW, WRIST), over(ELBOW, WRIST, HAND_END)], [0.17, 0.10])


def skin_leg(p):
    p = p - LEG_AT
    return chain(p, ["RightUpLeg", "RightLeg", "RightFoot"], [over(HIP, KNEE, ANKLE), (ANKLE, V(0, -1, -0.35))], [0.16, 0.12])


def skin_wing(p):
    """The arm of the wing and the skin by it on the first bone, the fan of fingers on the second."""
    p = p - WING_AT
    a = unit(WING_WRIST - WING)
    f = unit(FINGERS[0] - WING_WRIST)
    q = p - WING_WRIST
    # the angle from the first finger back to the arm, seen in the wing's own plane
    da, df = q @ -a, q @ f
    far = np.linalg.norm(q, axis=1)
    ang = np.arccos(np.clip(df / np.maximum(far, 1e-6), -1, 1))
    inner = ((np.cross(q, f) @ np.cross(-a, f)) > 0) * step(ang, 0.03, 0.40) * step(far, 0.06, 0.30)
    inner = np.maximum(inner, step((WING_WRIST - p) @ a, -0.02, 0.22) * (da > df + 0.02))
    return {"WingR": inner, "WingTipR": 1 - inner}


rigid = lambda bone: (lambda p: {bone: np.ones(len(p))})

# ------------------------------------------------------------------ stone


def cells(p, freq, seed=0.0):
    """Distance to the nearest wall between Voronoi cells (in cells), the cell's own number 0..1 and its seed's place."""
    off = seed * 5.7
    q = p * freq + off
    i = np.floor(q).astype(int)
    one, two, own, home = np.full(len(p), 9.0), np.full(len(p), 9.0), np.zeros(len(p)), np.zeros_like(p)
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            for dz in (-1, 0, 1):
                c = i + (dx, dy, dz)
                a, b, e = c[:, 0] % 32, c[:, 1] % 32, c[:, 2] % 32
                at = c + np.stack([K.LATTICE[a, b, e], K.LATTICE[b, e, a], K.LATTICE[e, a, b]], 1)
                d = np.linalg.norm(q - at, axis=1)
                near = d < one
                two = np.where(near, one, np.minimum(two, d))
                own = np.where(near, K.LATTICE[b, a, e], own)
                home[near] = at[near]
                one = np.minimum(one, d)
    return two - one, own, (home - off) / freq


def chisel(f, p, d, size, amount, most):
    """The mason's cuts: over each Voronoi cell the surface is the plane that touches it by the cell's seed."""
    wall, _, home = cells(p, 1 / size, 17)
    _, first, back = np.unique(np.round(home, 5), axis=0, return_index=True, return_inverse=True)
    c = home[first]
    at, g = f(c), K.gradient(f, c)
    g /= np.maximum(np.linalg.norm(g, axis=1, keepdims=True), 1e-6)
    back = back.reshape(-1)
    flat = at[back] + ((p - home) * g[back]).sum(1)
    return d + np.clip(flat - d, -most, most) * amount * step(wall, 0.0, 0.16)


CRACK = 1.15


def blocks(p):
    """The stone broken in blocks: how far from the nearest crack (in blocks) and the block's own number."""
    return cells(p + 0.10 * np.stack([noise(p, 3.1, 11), noise(p, 3.1, 12), noise(p, 3.1, 13)], 1), CRACK, 3)[:2]


def cracks(p, wall):
    """0..1: how deep in a crack a point is: long broken lines, wandering, gone over half the stone."""
    wide = 0.042 * step(fbm(p, 0.9, 14, 2), -0.25, 0.35) + 0.004
    return 1 - step(wall, 0.25 * wide, wide)


def stone(f, cut=1.0, chip=1.0, size=0.34, bold=lambda p: 0.9):
    """A solid with the mason's broad planes (`bold`: how flat, 0 leaves the drawing), chipped edges, cracks and pits."""
    def g(p):
        d = f(p)
        near = np.abs(d) < 0.16
        if near.any():
            q = p[near]
            wall, own = blocks(q)
            # each block weathered back by its own share, cut in broad planes
            e = chisel(f, q, d[near], size, bold(q), 0.18 * size) - d[near]
            e = e + 0.045 * chip * (own - 0.5) * step(wall, 0.0, 0.08)
            e = e + 0.006 * fbm(q, 13, 7, 2) + 0.024 * chip * np.clip(noise(q, 8, 8) - 0.5, 0, 1)
            e = e + 0.042 * cut * cracks(q, wall)
            d[near] = d[near] + e
        return d
    return g


# ------------------------------------------------------------------ the pieces

def mirror_x(p):
    q = p.copy()
    q[:, 0] = np.abs(q[:, 0])
    return q


BACK = [(2.10, 0.13), (2.42, 0.15), (2.74, 0.17), (3.06, 0.19), (3.40, 0.21), (3.74, 0.22), (4.06, 0.19), (4.36, 0.16)]


def back_at(y):
    """The spine's ridge over the back: its place and the way out."""
    ys = np.array([1.9, 2.4, 2.9, 3.4, 3.9, 4.3, 4.6])
    zs = np.array([0.72, 0.66, 0.70, 0.74, 0.55, 0.10, -0.30])
    z = np.interp(y, ys, zs)
    s = (np.interp(y + 0.1, ys, zs) - np.interp(y - 0.1, ys, zs)) / 0.2
    return V(0, y, z), unit(V(0, -s, 1))


def torso_f(p):
    p = TRUNK(p)
    q = mirror_x(p)
    d = planed(p, V(0, 3.26, 0.05), V(0.86, 0.78, 0.66), AXES, 0.7)
    lean = (V(1, 0, 0), unit(V(0, 0.92, -0.38)), unit(V(0, 0.38, 0.92)))
    d = smin(d, planed(p, V(0, 3.76, 0.10), V(1.05, 0.44, 0.56), lean, 0.7), 0.12)
    d = smin(d, planed(q, V(0.40, 3.50, -0.42), V(0.46, 0.34, 0.24), AXES, 0.8), 0.05)  # the breast's two slabs
    d = smin(d, ellipsoid(p, V(0, 2.60, 0.16), (0.64, 0.62, 0.50)), 0.12)
    d = smin(d, planed(p, V(0, 2.05, 0.28), V(0.76, 0.38, 0.52), AXES, 0.6), 0.10)
    d = smin(d, ellipsoid(q, V(0.44, 1.92, 0.28), (0.40, 0.38, 0.40)), 0.08)
    # the belly's blocks
    for y, r in ((2.86, 0.17), (2.58, 0.17), (2.32, 0.15)):
        d = smin(d, planed(q, V(0.19, y, -0.27 + (2.9 - y) * 0.10), V(0.21, r * 0.85, 0.14), AXES, 0.9), 0.02)
    # the ribs' ends under the breast
    for i in range(3):
        a = V(0.42 + 0.07 * i, 3.16 - 0.17 * i, -0.46 + 0.05 * i)
        d = smin(d, cone(q, a, V(0.80, 3.10 - 0.14 * i, -0.06), 0.075, 0.06), 0.045)
    # the neck, thick and thrust forward
    d = smin(d, cone(p, V(0, 3.84, -0.12), V(0, 4.38, -0.80), 0.52, 0.36), 0.12)
    d = smin(d, cone(q, V(0.62, 3.98, 0.02), V(0.18, 4.36, -0.62), 0.24, 0.16), 0.08)
    # the blades the wings grow from
    d = smin(d, planed(q, V(0.42, 3.84, 0.50), V(0.27, 0.42, 0.24), AXES, 0.6), 0.08)
    for y, h in BACK:
        at, out = back_at(y)
        up = unit(V(0, 1, 0) - out * out[1])
        axes = (V(1, 0, 0), up, out)
        # a broken tooth of stone each, leaning down the back
        t = at + out * (h * 0.40) - up * 0.05
        s = np.stack([(p - t) @ a for a in axes], 1)
        w = np.clip(1 - (s[:, 2] + h * 0.7) / (h * 1.75), 0.10, 1)
        b = np.maximum(np.abs(s[:, 0]) - 0.105 * w - 0.02, np.abs(s[:, 1] + 0.35 * s[:, 2]) - 0.150 * w)
        d = smin(d, smax(b * 0.8, np.abs(s[:, 2]) - h * 0.8, 0.02), 0.03)
    # the mason's carving: a band round the waist, broad slabs lapped under it
    d = smin(d, ellipsoid(p, V(0, 2.42, 0.42), (0.68, 0.46, 0.44)), 0.10)  # the loins, filled behind the band
    band = ellipsoid(p, V(0, 2.18, 0.26), (0.79, 0.62, 0.54)) - 0.060
    d = smin(d, smax(band, np.abs(p[:, 1] - 2.20 - 0.10 * np.abs(p[:, 0])) - 0.085, 0.03), 0.02)
    for x, z, turn, l, w in ((0, -0.30, 0, 0.30, 0.42), (0, 0.70, 180, 0.36, 0.46), (0.52, -0.12, 44, 0.30, 0.34), (0.52, 0.56, 136, 0.32, 0.34)):
        a = math.radians(turn)
        n = unit(V(math.sin(a), 0.22, -math.cos(a)))
        s = unit(np.cross(V(0, 1, 0), n))
        d = smin(d, planed(q if x else p, V(x, 2.16 - l, z), V(w, l, 0.15), (s, np.cross(n, s), n), 0.95), 0.04)
    return d


# the head: its own frame, tipped a little down; places below are (side, up, ahead) from HC
HC = V(0, 4.50, -1.02) + HEAD_AT
HA = (V(1, 0, 0), unit(V(0, 0.985, -0.17)), unit(V(0, -0.17, -0.985)))
at_head = lambda x, u, f: HC + HA[0] * x + HA[1] * u + HA[2] * f
EYE = at_head(0.200, 0.058, 0.400)


def horn(s):
    pts = bezier(at_head(s * 0.25, 0.24, 0.06), at_head(s * 0.52, 0.72, 0.10), at_head(s * 0.92, 1.14, -0.42), 9)
    rs = list(0.155 * (1 - np.linspace(0, 1, 9)) ** 0.75 + 0.018)
    return (pts, rs) if s > 0 else (pts[:6], rs[:6])  # the left one broken off


def horns_f(p):
    out = None
    for s in (1, -1):
        pts, rs = horn(s)
        d = None
        for i in range(len(pts) - 1):
            e = cone(p, pts[i], pts[i + 1], rs[i], rs[i + 1])
            if i < 6:  # the rings
                e = e - 0.016 * np.exp(-(((p - pts[i + 1]) @ unit(pts[i + 1] - pts[i])) / 0.035) ** 2)
            d = e if d is None else smin(d, e, 0.02)
        if s < 0:
            n = unit(unit(pts[-1] - pts[-2]) + V(-0.35, 0.2, 0.3))
            d = smax(d, (p - pts[-1]) @ n + 0.02 + 0.05 * noise(p, 9, 21), 0.01)
        out = d if out is None else np.minimum(out, d)
    return out


def head_f(p):
    h = np.stack([(p - HC) @ a for a in HA], 1)
    q = h.copy()
    q[:, 0] = np.abs(q[:, 0])
    A = AXES
    E = lambda c, r, amount=0.6: planed(q, V(*c), V(*r), A, amount)
    d = planed(h, V(0, 0.06, 0.02), V(0.40, 0.36, 0.44), A, 0.7)
    d = smin(d, E((0.25, -0.06, 0.18), (0.17, 0.17, 0.26)), 0.06)  # the cheek bones
    snout = planed(h, V(0, -0.045, 0.47), V(0.255, 0.140, 0.31), A, 0.8)
    d = smin(d, snout, 0.06)
    d = smin(d, E((0.075, 0.010, 0.745), (0.075, 0.065, 0.060), 0.6), 0.03)  # the nose's wings
    for f in (0.42, 0.53, 0.64):  # the snarl's folds over the snout
        d = d + 0.022 * np.exp(-((h[:, 2] - f + 0.30 * q[:, 0]) / 0.018) ** 2) * (h[:, 1] > 0.0) * (h[:, 2] > 0.3)
    # the lower jaw dropped open, a spur on the chin
    jaw = curve(q, [V(0.27, -0.16, 0.02), V(0.235, -0.31, 0.34), V(0.09, -0.40, 0.64)], [0.125, 0.105, 0.095], 0.04)
    jaw = smin(jaw, cone(h, V(0, -0.36, 0.30), V(0, -0.42, 0.62), 0.11, 0.09), 0.05)
    jaw = smin(jaw, cone(h, V(0, -0.45, 0.58), V(0, -0.70, 0.50), 0.085, 0.015), 0.04)
    d = smin(d, jaw, 0.04)
    # the maw
    d = smax(d, -ellipsoid(h, V(0, -0.235, 0.50), (0.175, 0.095, 0.40)), 0.025)
    # the brow, two heavy slabs meeting in a frown over deep sockets
    d = smax(d, -ellipsoid(q, V(0.205, 0.075, 0.42), (0.125, 0.085, 0.13)), 0.03)
    d = smin(d, curve(q, [V(0.02, 0.105, 0.49), V(0.20, 0.185, 0.46), V(0.42, 0.290, 0.20)], [0.090, 0.098, 0.060], 0.03), 0.025)
    # fangs: two long ones above, two tusks below, small ones between
    for a, b, r in ((V(0.150, -0.12, 0.66), V(0.160, -0.33, 0.70), 0.042), (V(0.185, -0.33, 0.52), V(0.225, -0.11, 0.58), 0.040),
                    (V(0.055, -0.15, 0.76), V(0.055, -0.25, 0.78), 0.027), (V(0.195, -0.14, 0.46), V(0.200, -0.25, 0.47), 0.028),
                    (V(0.060, -0.36, 0.68), V(0.062, -0.26, 0.70), 0.025), (V(0.21, -0.15, 0.33), V(0.21, -0.23, 0.33), 0.026)):
        d = smin(d, cone(q, a, b, r, 0.006), 0.012)
    # the ears, swept back, hollowed
    ear = cone(q, V(0.34, 0.10, -0.02), V(0.88, 0.32, -0.36), 0.125, 0.012, flat=unit(V(0.45, -0.15, 0.85)), squeeze=1.9)
    ear = smax(ear, -cone(q, V(0.44, 0.13, 0.05), V(0.74, 0.25, -0.18), 0.065, 0.03), 0.02)
    d = smin(d, ear, 0.04)
    # a crest of knobs over the skull
    for f, u, r in ((0.30, 0.31, 0.055), (0.12, 0.39, 0.065), (-0.08, 0.41, 0.07), (-0.28, 0.35, 0.07)):
        d = smin(d, planed(h, V(0, u, f), V(r * 0.8, r, r * 1.3), A, 0.9), 0.03)
    return smin(d, horns_f(p), 0.03)


def eye_f(p):
    return ellipsoid(mirror_x(p), EYE, (0.090, 0.054, 0.055), HA)


def finger(p, base, mid, end, tip, r, d):
    d = smin(d, curve(p, [base, mid, end], [r, r * 1.02, r * 0.84], 0.03), 0.035)
    d = smin(d, ellipsoid(p, mid, (r * 1.18,) * 3), 0.02)
    return smin(d, curve(p, [end, 0.5 * (end + tip) + (end - mid) * 0.10, tip], [r * 0.80, r * 0.50, 0.012], 0.02), 0.012)


# the fingers and the thumb: base, middle joint, last joint, claw's tip
HAND = [
    (V(1.38, 1.22, -0.76), V(1.30, 0.98, -0.92), V(1.31, 0.80, -0.90), V(1.36, 0.54, -0.72)),
    (V(1.54, 1.18, -0.78), V(1.52, 0.92, -0.96), V(1.52, 0.73, -0.94), V(1.53, 0.45, -0.74)),
    (V(1.70, 1.22, -0.74), V(1.75, 0.98, -0.89), V(1.75, 0.81, -0.87), V(1.70, 0.56, -0.68)),
    (V(1.32, 1.42, -0.62), V(1.14, 1.26, -0.80), V(1.12, 1.10, -0.86), V(1.20, 0.88, -0.86)),
]
HAND = [tuple(x + FIST for x in f) for f in HAND]


def arm_f(p):
    p = p - ARM_AT
    ax = unit(ELBOW - SHOULDER)
    side = unit(np.cross(ax, V(0, 0, 1)))
    tri = (side, ax, np.cross(side, ax))
    d = planed(p, SHOULDER + V(0.08, 0.02, 0), V(0.47, 0.46, 0.46), AXES, 0.7)
    d = smin(d, curve(p, [SHOULDER, SHOULDER + ax * 0.62 + V(0.02, 0, -0.03), ELBOW], [0.34, 0.32, 0.24], 0.06), 0.08)
    d = smin(d, planed(p, SHOULDER + ax * 0.60 + V(0, 0, -0.14), V(0.24, 0.36, 0.20), tri, 0.6), 0.06)
    # the shoulder's cap: two lapped slabs, a spur
    for k, (c, r) in enumerate(((V(1.20, 4.04, -0.14), V(0.44, 0.13, 0.42)), (V(1.42, 3.76, -0.12), V(0.36, 0.11, 0.38)))):
        n = unit(V(0.45 + 0.42 * k, 0.86 - 0.36 * k, 0.0))
        s = unit(np.cross(n, V(0, 0, 1)))
        d = smin(d, planed(p, c, r, (s, n, V(0, 0, 1)), 0.9), 0.02)
    d = smin(d, cone(p, V(1.36, 4.08, -0.10), V(1.62, 4.44, 0.04), 0.13, 0.015), 0.03)
    # the forearm, heavier than the arm above it
    f = unit(WRIST - ELBOW)
    d = smin(d, curve(p, [ELBOW, ELBOW + f * 0.42 + V(0.03, 0, -0.02), WRIST - f * 0.05], [0.245, 0.315, 0.205], 0.07), 0.05)
    d = smin(d, planed(p, ELBOW + f * 0.42 + V(0.09, 0, 0.06), V(0.27, 0.42, 0.25), (unit(np.cross(f, V(0, 0, 1))), f, V(0, 0, 1)), 0.7), 0.05)
    d = smin(d, cone(p, ELBOW + V(0.02, 0.06, 0.10), ELBOW + V(0.08, 0.24, 0.52), 0.15, 0.015), 0.04)
    # a broken shackle of carved stone at the wrist
    s = (p - (WRIST - f * 0.16)) @ f
    r = np.linalg.norm(p - (WRIST - f * 0.16) - np.multiply.outer(s, f), axis=1)
    d = smin(d, smax(np.abs(r - 0.225) - 0.055, np.abs(s) - 0.085, 0.02), 0.012)
    d = smin(d, planed(p, V(1.54, 1.38, -0.66) + FIST, V(0.24, 0.27, 0.16), (V(1, 0, 0), -f, unit(np.cross(V(1, 0, 0), -f))), 0.7), 0.06)
    for j, (a, b, c, t) in enumerate(HAND):
        d = finger(p, a, b, c, t, 0.092 if j < 3 else 0.095, d)
    return d


TOES = [(V(0.72, 0.17, -0.10), V(0.62, 0.17, -0.44), V(0.60, 0.05, -0.80)), (V(0.90, 0.18, -0.12), V(0.92, 0.18, -0.52), V(0.94, 0.05, -0.92)),
        (V(1.06, 0.17, -0.06), V(1.20, 0.16, -0.38), V(1.29, 0.05, -0.70)), (V(0.84, 0.17, 0.42), V(0.82, 0.13, 0.66), V(0.81, 0.04, 0.86))]


def leg_f(p):
    p = p - LEG_AT
    d = ellipsoid(p, HIP + V(0.05, 0, 0), (0.44, 0.42, 0.46))
    t = unit(KNEE - HIP)
    d = smin(d, curve(p, [HIP, HIP + t * 0.50 + V(0.05, 0.02, 0.04), KNEE], [0.44, 0.42, 0.27], 0.07), 0.06)
    d = smin(d, planed(p, KNEE + V(0.02, 0.03, -0.10), V(0.20, 0.23, 0.17), AXES, 0.9), 0.03)  # the knee's plate
    d = smin(d, cone(p, KNEE + V(0.03, 0.10, -0.18), KNEE + V(0.06, 0.32, -0.36), 0.10, 0.012), 0.03)
    s = unit(ANKLE - KNEE)
    d = smin(d, curve(p, [KNEE, KNEE + s * 0.40 + V(0.02, 0, 0.09), ANKLE], [0.255, 0.285, 0.195], 0.06), 0.05)
    d = smin(d, cone(p, KNEE + s * 0.12 + V(0, 0, -0.13), ANKLE + V(0, 0.10, -0.12), 0.10, 0.07), 0.04)  # the shin's edge
    # the foot: a wedge on the ground, three toes and one behind
    d = smin(d, planed(p, V(0.88, 0.20, 0.10), V(0.28, 0.20, 0.36), AXES, 0.7), 0.06)
    for a, b, c in TOES:
        d = smin(d, curve(p, [a, b], [0.135, 0.115], 0.03), 0.04)
        d = smin(d, curve(p, [b, 0.5 * (b + c) + V(0, 0.05, 0), c], [0.095, 0.070, 0.014], 0.02), 0.012)
    return smax(d, -p[:, 1] - 0.0, 0.02)


def wing_f(p):
    """The folded wing: an arm rising from the shoulder blade, three fingers falling from its wrist, stone skin between."""
    p = p - WING_AT
    w = WING_WRIST
    arm = bezier(WING, WING + V(0.50, 0.85, 0.42), w, 5)
    d = curve(p, arm, [0.235, 0.200, 0.165, 0.140, 0.125], 0.05)
    d = smin(d, planed(p, w, V(0.17, 0.19, 0.18), AXES, 0.8), 0.04)
    d = smin(d, curve(p, [w, w + V(0.04, 0.22, -0.10), w + V(0.02, 0.36, -0.30)], [0.10, 0.065, 0.012], 0.02), 0.03)  # the thumb's claw
    lines = []
    for k, tip in enumerate(FINGERS):
        mid = 0.5 * (w + tip) + V(0.10, 0.20, 0.14 + 0.10 * k)
        pts = bezier(w, mid, tip, 6)
        lines.append(pts)
        d = smin(d, curve(p, pts, list(np.linspace(0.105, 0.030, 6)), 0.03), 0.02)
    # the skin: a strip between each two lines, thin in the middle, its hem scalloped
    inner = [WING_FOOT + (np.array(arm[-1]) - WING_FOOT) * t + (V(0.02, 0.0, 0.0)) for t in np.linspace(1, 0, 6)]
    edges = [inner] + lines
    for k in range(3):
        a, b = edges[k], edges[k + 1]
        d = smin(d, web(p, a, b, 0.055), 0.03)
    # the skin by the arm down to the back
    root = [arm[4], arm[3], arm[2], arm[1], arm[0], WING_FOOT * 0.35 + WING * 0.65]
    d = smin(d, web(p, root, inner, 0.060, hem=False), 0.03)
    return d


def triangle(p, a, b, c):
    """Distance to a triangle and, for its points, the shares of b and c."""
    ba, cb, ac = b - a, c - b, a - c
    n = np.cross(ba, ac)
    pa, pb, pc = p - a, p - b, p - c
    seg = lambda q, e: np.linalg.norm(q - np.multiply.outer(np.clip(q @ e / (e @ e), 0, 1), e), axis=1)
    side = np.sign(pa @ np.cross(ba, n)) + np.sign(pb @ np.cross(cb, n)) + np.sign(pc @ np.cross(ac, n))
    flat = np.abs(pa @ n) / np.linalg.norm(n)
    return np.where(side < 2, np.minimum(np.minimum(seg(pa, ba), seg(pb, cb)), seg(pc, ac)), flat)


def web(p, a, b, thick, hem=True):
    """A slab over the strip between polylines a and b; with a hem its last row hangs back in the middle."""
    lo = np.minimum(np.min(a, 0), np.min(b, 0)) - 0.35
    hi = np.maximum(np.max(a, 0), np.max(b, 0)) + 0.35
    m = ((p > lo) & (p < hi)).all(1)
    out = np.full(len(p), 0.3)
    if not m.any():
        return out
    q = p[m]
    d = np.full(len(q), 9.0)
    n = len(a)
    for i in range(n - 1):
        a0, a1, b0, b1 = a[i], a[i + 1], b[i], b[i + 1]
        if i == n - 2 and hem:
            c = 0.5 * (a0 + b0) * 0.45 + 0.5 * (a1 + b1) * 0.55
            tris = ((a0, a1, c), (a0, c, b0), (b0, c, b1))
        else:
            tris = ((a0, a1, b1), (a0, b1, b0))
        for t in tris:
            if np.linalg.norm(np.cross(t[1] - t[0], t[2] - t[0])) > 1e-5:
                d = np.minimum(d, triangle(q, *t))
    out[m] = d - thick
    return out


def pieces():
    """name, skin, kind, distance function, box, grid step, triangles, mirrored to the left"""
    box = lambda lo, hi, at=0: (V(*lo) + at, V(*hi) + at)
    return [
        ("body", skin_body, "body", stone(torso_f), box((-1.50, 1.05, -2.00), (1.50, 4.95, 1.45)), 0.022, 2220, False),
        ("head", rigid("Head"), "head", stone(head_f, 0.6, 0.3, 0.17, lambda p: 0.6 * step(np.linalg.norm((p - at_head(0, -0.2, 0.55)) / V(1, 0.9, 1), axis=1), 0.26, 0.42)), box((-1.25, 3.55, -2.10), (1.25, 6.10, -0.05), HEAD_AT), 0.014, 1900, False),
        ("eyes", rigid("Head"), "eye", eye_f, (EYE * V(-1, 1, 1) - 0.16, EYE + 0.16), 0.007, 72, False),
        ("arm", skin_arm, "arm", stone(arm_f, 0.9, 0.7, 0.27, lambda p: 0.2 + 0.7 * step((p - ARM_AT)[:, 1], 1.45, 1.75)), box((0.45, 0.30, -1.25), (2.25, 4.60, 0.95), ARM_AT), 0.018, 1020, True),
        ("leg", skin_leg, "leg", stone(leg_f, 0.9, 0.7, 0.27, lambda p: 0.25 + 0.65 * step(p[:, 1], 0.30, 0.55)), box((-0.15, -0.12, -1.10), (1.55, 2.60, 1.05), LEG_AT), 0.018, 680, True),
        ("wing", skin_wing, "wing", stone(wing_f, 0.25, 0.40, 0.30, lambda p: 0.30), box((-0.05, 2.35, -0.05), (1.95, 6.40, 2.80), WING_AT), 0.020, 600, True),
    ]


# ------------------------------------------------------------------ paint

SLATE, PALE, DARK, SAND = rgb("#5B5854"), rgb("#A59D8A"), rgb("#1F1F20"), rgb("#786650")
COLD = rgb("#4B5256")
MOSS, MOSS_LIGHT, LICHEN = rgb("#3C4A22"), rgb("#6A7634"), rgb("#A3A587")
GLOW, HALO, EYE_GLOW = rgb("#D9742E"), rgb("#7A3216"), rgb("#FFC46A")


def ember(p):
    """Where the heat shows in the cracks: the breast, the shoulders, the neck, a little on the fists and the wings' roots."""
    q = mirror_x(p)
    spots = ((BOWED(V(0.0, 3.35, -0.55)), 0.78), (V(1.15, 3.80, -0.25) + ARM_AT, 0.55), (BOWED(V(0, 3.55, 0.75)), 0.45), (V(1.60, 2.15, -0.30) + ARM_AT, 0.45))
    h = np.zeros(len(p))
    for c, r in spots:
        h = np.maximum(h, np.exp(-(np.linalg.norm(q - c, axis=1) / r) ** 2))
    return h


def paint(kind, p, n, q, shade):
    lap = [(b * n).sum(1) for b in K.bends(p, q)]
    h = np.linalg.norm(p[q[:, 0]] - p[q[:, 1]], axis=1).mean()
    ridge, broad = np.clip(lap[0] / (0.35 * h), -1, 1), np.clip(lap[1] / (1.6 * h), -1, 1)
    big, mid, fine = fbm(p, 0.9, 71), fbm(p, 4.2, 72), fbm(p, 19, 73, 2)
    rough = np.full(len(p), 0.85)
    wall, own = blocks(p)
    if kind == "eye":
        e = np.linalg.norm((mirror_x(p) - EYE - HA[2] * 0.045) / 0.075, axis=1)
        c = mix(np.tile(EYE_GLOW, (len(p), 1)), GLOW, step(e, 0.25, 0.75))
        c = mix(c, HALO, step(e, 0.75, 1.15))
        return c, rough
    c = mix(np.tile(SLATE, (len(p), 1)), SAND, step(big + 0.4 * mid, -0.10, 0.45) * 0.55)
    c = mix(c, COLD, step(-big + 0.4 * mid, 0.05, 0.5) * 0.7)
    c = mix(c, PALE, 0.18 + 0.28 * mid)
    c = mix(c, DARK, step(fine + 0.4 * mid, 0.22, 0.7) * 0.28)
    c = c * (0.80 + 0.40 * own)[:, None]  # no two blocks quite alike
    # rain streaks down the upright faces
    streak = noise(p * V(1, 0.16, 1), 7.5, 75)
    c = mix(c, DARK, step(streak, 0.15, 0.7) * (1 - np.abs(n[:, 1])) * 0.35)
    # edges worn pale, hollows black
    c = mix(c, PALE, np.clip(broad * 0.7 + ridge * 0.55 + 0.25 * fine - 0.15, 0, 1) * 0.62)
    c = mix(c, DARK, np.clip(-broad * 0.9 - 0.1, 0, 1) * 0.62)
    if kind == "wing":
        c = mix(c, DARK, step(-broad + 0.3 * mid, -0.05, 0.4) * 0.35)
    # claws, horns and fangs: bare darker stone, pale at the tip
    if kind in ("arm", "leg", "head"):
        if kind == "arm":
            l = p - ARM_AT
            claw = np.max([1 - step((l - e) @ -unit(t - e), -0.10, 0.0) for _, _, e, t in HAND], 0) * (l[:, 1] < 1.18)
        elif kind == "leg":
            claw = np.max([1 - step(np.linalg.norm(p - LEG_AT - t, axis=1), 0.24, 0.32) for _, _, t in TOES], 0)
        else:
            x = (p - HC) @ HA[1]
            claw = step(x, 0.36, 0.50) * step(np.abs(p[:, 0]), 0.20, 0.30)
        c = mix(c, rgb("#34302D"), claw * (0.62 + 0.3 * mid))
        c = mix(c, PALE, claw * np.clip(ridge, 0, 1) * 0.4)
        if kind == "head":
            u, f = (p - HC) @ HA[1], (p - HC) @ HA[2]
            maw = np.exp(-(((p[:, 0]) / 0.20) ** 2 + ((u + 0.235) / 0.11) ** 2 + ((f - 0.42) / 0.34) ** 2) ** 2)
            tooth = maw * step(broad, 0.15, 0.7)
            c = mix(c, rgb("#1A1412"), maw * (1 - tooth) * 0.92)
            c = mix(c, HALO, maw * (1 - tooth) * step(-f, -0.45, -0.15) * 0.5)
            c = mix(c, rgb("#C9BFA4"), tooth * 0.85)
            socket = np.exp(-(np.linalg.norm((mirror_x(p) - EYE) / V(0.15, 0.10, 0.13), axis=1) ** 4))
            c = mix(c, mix(np.tile(DARK, (len(p), 1)), HALO, np.full(len(p), 0.35)), socket * 0.9)
    # moss on what faces the sky and in the hollows there, lichen in round spots
    up = step(n[:, 1] + 0.25 * mid, 0.30, 0.80)
    grow = step(fbm(p, 1.7, 90) + 0.35 * fbm(p, 9, 91) + 0.30 * np.clip(-broad, 0, 1) - 0.25 * np.clip(broad, 0, 1), -0.14, 0.14)
    much = {"body": 0.95, "wing": 0.8, "head": 0.55, "arm": 0.85, "leg": 0.45}[kind]
    if kind == "head":
        grow = grow * step(-(p - HC) @ HA[2], -0.35, -0.05)
    m = up * grow * much
    c = mix(c, mix(np.tile(MOSS, (len(p), 1)), MOSS_LIGHT, 0.45 + 0.9 * fine + 0.4 * broad), m)
    spots = step(cells(p, 5.5, 9)[0], 0.42, 0.55) * step(fbm(p, 1.3, 95), 0.05, 0.3)
    c = mix(c, LICHEN, spots * 0.5 * (1 - m) * (0.4 + 0.6 * step(n[:, 1], -0.3, 0.4)))
    # shade, with the sky's cold light from above
    s = np.clip(shade, 0, 1) ** 1.1
    k = 0.32 + 0.68 * s
    c = c * np.stack([k ** 1.0, k ** 0.98, k ** 0.93], 1) * (0.92 + 0.14 * n[:, 1:2])
    # the cracks: black, and where the heat is, a dull glow with a singed rim
    crack = cracks(p, wall)
    near = 1 - step(wall, 0.02, 0.10)
    heat = np.clip(ember(p) * 1.15 + 0.25 * mid - 0.12, 0, 1) * (kind != "head") * (0.6 if kind == "wing" else 1)
    c = mix(c, DARK * 0.5, crack * 0.85)
    c = mix(c, HALO * 0.45, near * heat * 0.6 * step(crack + near, 0.2, 0.9))
    c = mix(c, mix(np.tile(HALO, (len(p), 1)), GLOW, crack * heat * 1.3), step(crack, 0.35, 0.9) * step(heat, 0.22, 0.6))
    return np.clip(c, 0.002, 1), np.clip(rough + 0.08 * fine + 0.05 * m, 0.08, 1)


def shading(parts, p, n):
    def f(x):
        d = np.full(len(x), 0.5)
        for _, _, kind, g, (lo, hi), _, _, twin in parts:
            if kind == "eye":
                continue
            for m in (V(1, 1, 1), FLIP) if twin else (V(1, 1, 1),):
                y = x * m
                near = ((y > lo - 0.3) & (y < hi + 0.3)).all(1)
                if near.any():
                    d[near] = np.minimum(d[near], RAW[kind](y[near]))
        return d
    occ, w = 0, 1.0
    for r in (0.05, 0.12, 0.24, 0.42):
        occ = occ + w * np.clip(r - evaluate(f, p + n * r), 0, r) / r
        w *= 0.75
    return 1 - np.clip(occ / 1.9, 0, 1)


RAW = {"body": torso_f, "head": head_f, "arm": arm_f, "leg": leg_f, "wing": wing_f}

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
    parts = pieces()
    done = []
    draft = "--draft" in sys.argv  # coarse, for looking at the shapes
    for name, skin, kind, f, box, h, tris, twin in parts:
        v, q = whole(*K.surface(f, box, h * (2 if draft else 1)))
        n = K.gradient(f, v)
        n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
        col, rough = paint(kind, v, n, q, shading(parts, v, n))
        # (reduced from a coarser mesh of the same solid: over the finest the cuts leave folds that never collapse)
        lv, lf = K.reduce(bpy, name, *whole(*K.surface(f, box, h * 2)), tris)
        K.check_solid(name, lv, lf)
        done.append(dict(name=name, skin=skin, v=v, q=q, col=col, rough=rough, lv=lv, lf=lf, twin=twin))
        print(f"  {name}: {len(v)} fine vertices, {len(lf)} triangles", flush=True)

    # one unwrapped mesh of the pieces standing apart, so that the bake never sees a neighbour, and drawn smaller, so
    # that the crab's reach of the bake (0.05 out, 0.12 in) spans the cuts of a body this big
    small = 0.55
    gap = lambda i: V((i % 3) * 8.0, 0, (i // 3) * 8.0)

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
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(62), island_margin=0.0, area_weight=0.6, correct_aspect=True, scale_to_bounds=False)
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.average_islands_scale()
    bpy.ops.object.mode_set(mode="OBJECT")
    # the face twice as fine as the rest
    uv = np.empty(len(low.data.loops) * 2)
    layer = low.data.uv_layers[0].data
    layer.foreach_get("uv", uv)
    uv = uv.reshape(-1, 2)
    base = 0
    for d in done:
        k = {"head": 1.75, "eyes": 1.4, "wing": 0.85}.get(d["name"], 1.0)
        uv[base:base + 3 * len(d["lf"])] *= k
        base += 3 * len(d["lf"])
    layer.foreach_set("uv", uv.ravel())
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.pack_islands(rotate=True, margin_method="ADD", margin=0.0030, shape_method="CONCAVE")
    bpy.ops.object.mode_set(mode="OBJECT")
    uv = np.empty(len(low.data.loops) * 2)
    low.data.uv_layers[0].data.foreach_get("uv", uv)
    uv = uv.reshape(-1, 3, 2)

    a = fine.data.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
    a.data.foreach_set("color", np.concatenate([np.c_[d["col"], np.ones(len(d["col"]))] for d in done]).ravel())
    a = fine.data.attributes.new("Rough", "FLOAT", "POINT")
    a.data.foreach_set("value", np.concatenate([d["rough"] for d in done]))
    images = K.bake(bpy, fine, low)
    bpy.data.objects.remove(fine)
    bpy.data.objects.remove(low)

    bones = skeleton()
    names = [b[0] for b in bones]
    other = lambda bone: bone.replace("Right", "Left") if "Right" in bone else bone[:-1] + "L"
    V_, F_, U_, W_ = [], [], [], []
    base = tri = 0
    for d in done:
        t = uv[tri:tri + len(d["lf"])]
        tri += len(d["lf"])
        w = np.zeros((len(d["lv"]), len(names)))
        for bone, x in d["skin"](d["lv"]).items():
            w[:, names.index(bone)] = x
        copies = [(d["lv"], d["lf"], t, w)]
        if d["twin"]:
            o = np.zeros_like(w)
            for j in np.nonzero(w.any(0))[0]:
                o[:, names.index(other(names[j]))] = w[:, j]
            copies.append((d["lv"] * FLIP, d["lf"][:, ::-1], t[:, ::-1], o))
        for v, f, t, w in copies:
            V_.append(v)
            F_.append(f + base)
            U_.append(t)
            W_.append(w)
            base += len(v)
    v, f, u, w = np.concatenate(V_), np.concatenate(F_), np.concatenate(U_), np.concatenate(W_)
    w[w < 0.02] = 0
    w /= w.sum(1, keepdims=True)
    print(f"lowest point {v[:, 1].min():.4f}, at most {(w > 0).sum(1).max()} bones a vertex")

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
        g = ob.vertex_groups.new(name=name)
        for i in np.nonzero(w[:, j])[0]:
            g.add([int(i)], float(w[i, j]), "REPLACE")
    ob.data.validate()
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
    json.dump({"model": NAME, "source": "art/zespol/potwory/gargoyle/build.py", "units": "studs", "size": r(size), "centre": r(mid),
               "bones": [{"name": n, "parent": p, "head": r(a), "tail": r(c)} for n, p, a, c in bones]}, open(DUMP, "w"), indent=1)
    print(f"{NAME}: {len(ob.data.polygons)} triangles, {len(v)} vertices, {len(bones)} bones; box {r(size)} centre {r(mid)}")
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
