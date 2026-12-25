"""Ice wraith (lodowa zjawa, the Frost Peaks' Icewatch, levels 85-100): the whole monster made here, no source files.

  python3 art/zespol/potwory/iceWraith/build.py                 the model, texture, FBX, GLB and the bones' dump
  python3 art/zespol/potwory/iceWraith/build.py --render DIR    .. and the pictures (needs poses.json, see pozy.luau)
  python3 art/zespol/potwory/iceWraith/build.py --only-render DIR   the pictures of the model built before

Made the gargoyle's way (../gargoyle/build.py, whose `build` runs over the pieces given here; the meshing, reducing and
baking are the shore crab's): solids given by distance functions, painted per vertex, reduced and baked onto the
reduced mesh (colour + normal map, 1024). Places are studs in the game's frame (front -Z, up +Y, its right +X); the
wraith floats, so its hem hangs over y = 0. The left arm is the right one mirrored; the armour is not (a pauldron on
its left shoulder, ice grown on the right one). The robe hangs on five chains of bones (Data/MonsterRigs/iceWraith,
Logic/SpiritMotion `chains`).
"""
import importlib.util, json, math, os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "../../../.."))
NAME = "iceWraith"
DUMP = os.path.join(REPO, "tools/anim/rigs", NAME + ".json")


def load(folder, file, name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, "..", folder, file))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    m.HERE, m.NAME = HERE, NAME
    return m


G = load("gargoyle", "build.py", "gargoyle_build")
K = G.K
K.HERE, K.NAME = HERE, NAME
V, unit, smin, smax, cone, curve, bezier, ellipsoid = K.V, K.unit, K.smin, K.smax, K.cone, K.curve, K.bezier, K.ellipsoid
noise, fbm, planed, rgb, mix, step = K.noise, K.fbm, K.planed, K.rgb, K.mix, K.step
AXES, FLIP, rigid, chain, over, cells, mirror_x = G.AXES, G.FLIP, G.rigid, G.chain, G.over, G.cells, G.mirror_x


def sibling(file, name):
    return load("shoreCrab", file, name)

# ------------------------------------------------------------------ the skeleton


HIPS, SPINE, SPINE1, SPINE2 = V(0, 3.10, 0.12), V(0, 3.46, 0.14), V(0, 3.90, 0.16), V(0, 4.34, 0.12)
NECK, HEAD, CROWN = V(0, 4.98, -0.08), V(0, 5.20, -0.26), V(0, 5.95, -0.36)


def rot(axis, a):
    x, y, z = axis
    c, s = math.cos(a), math.sin(a)
    t = 1 - c
    return np.array([[t * x * x + c, t * x * y - s * z, t * x * z + s * y], [t * x * y + s * z, t * y * y + c, t * y * z - s * x],
                     [t * x * z - s * y, t * y * z + s * x, t * z * z + c]])


# the right arm hangs as Logic/BipedPose turns it by the style's REST (out 0.34, back 0.10, the elbow 0.72): so the pose
# of the model's own rest is the model as it was made. Its frame: `side` away from the body, `along`, `palm` (back).
OUT, BACK, BEND = 0.34, -0.10, 0.72
_a = rot((0, 0, 1), OUT) @ rot((1, 0, 0), BACK)
_f = _a @ rot((1, 0, 0), BEND)
UP_AX, FORE_AX, PALM, SIDE = _a @ V(0, -1, 0), _f @ V(0, -1, 0), _f @ V(0, 0, 1), _f @ V(1, 0, 0)
CLAV = V(0.16, 4.72, 0.06)
SHOULDER = V(0.66, 4.70, 0.10)
ELBOW = SHOULDER + UP_AX * 1.16
WRIST = ELBOW + FORE_AX * 1.12
KNUCKLE = WRIST + FORE_AX * 0.30
CLAW_END = KNUCKLE + FORE_AX * 0.92
hand = lambda s, a, b: WRIST + SIDE * s + FORE_AX * a + PALM * b  # a place by the hand: aside, along, to the palm

# the robe's chains: the angle round the body (0 ahead, + to its right), the heights of the joints and of the last tip
CHAINS = {"RobeFR": (34, 3), "RobeSR": (100, 2), "RobeB": (180, 3), "RobeSL": (-100, 2), "RobeFL": (-34, 3)}
LEVELS = {3: (3.02, 2.28, 1.58, 0.85), 2: (3.02, 2.02, 1.0)}


def girth(y):
    """The skirt's radius and how far back its middle hangs at a height."""
    r = np.interp(y, [0.4, 0.9, 1.5, 2.2, 2.8, 3.2, 3.5], [0.66, 0.79, 0.84, 0.74, 0.57, 0.42, 0.36])
    back = 0.12 + 0.125 * np.clip(3.1 - y, 0, 9) ** 1.35
    return r, back


def on_skirt(deg, y, out=0.0):
    r, back = girth(y)
    a = math.radians(deg)
    return V((r + out) * math.sin(a), y, float(back) - (r + out) * 0.86 * math.cos(a))


def skeleton():
    bones = [("Hips", None, HIPS, SPINE), ("Spine", "Hips", SPINE, SPINE1), ("Spine1", "Spine", SPINE1, SPINE2),
             ("Spine2", "Spine1", SPINE2, NECK), ("Neck", "Spine2", NECK, HEAD), ("Head", "Neck", HEAD, CROWN)]
    for side, m in (("Left", FLIP), ("Right", V(1, 1, 1))):
        for name, parent, a, b in (("Shoulder", "Spine2", CLAV, SHOULDER), ("Arm", side + "Shoulder", SHOULDER, ELBOW),
                                   ("ForeArm", side + "Arm", ELBOW, WRIST), ("Hand", side + "ForeArm", WRIST, KNUCKLE),
                                   ("Claws", side + "Hand", KNUCKLE, CLAW_END)):
            bones.append((side + name if name != "Claws" else "Claws" + side[0], parent, a * m, b * m))
    for name, (deg, n) in CHAINS.items():
        ys = LEVELS[n]
        for i in range(n):
            bones.append((f"{name}{i + 1}", f"{name}{i}" if i else "Hips", on_skirt(deg, ys[i], -0.05), on_skirt(deg, ys[i + 1], -0.05)))
    return bones


def around(p):
    """The angle of a place round the skirt's middle, degrees."""
    r, back = girth(p[:, 1])
    return np.degrees(np.arctan2(p[:, 0], -(p[:, 2] - back) / 0.86))


def skin_robe(p):
    """Down each chain by the height, round the body from each chain into its neighbours, the waist on the hips."""
    y, deg = p[:, 1], around(p)
    near = {}
    for name, (at, _) in CHAINS.items():
        d = np.abs((deg - at + 180) % 360 - 180)
        near[name] = np.exp(-(d / 34.0) ** 2)
    total = sum(near.values())
    top = 1 - step(y, 2.78, 3.12)  # below the belt the cloth is the chains'
    out = {"Hips": 1 - top}
    # above the belt the trunk
    for name, (_, n) in CHAINS.items():
        w = near[name] / total * top
        ys = LEVELS[n]
        for i in range(n):
            t = 1 - step(y, ys[i + 1] - 0.24, ys[i + 1] + 0.24) if i + 1 < n else np.zeros(len(p))
            out[f"{name}{i + 1}"] = w * (1 - t)
            w = w * t
    return out


def skin_trunk(p):
    return chain(p, ["Hips", "Spine", "Spine1", "Spine2", "Neck"],
                 [over(HIPS, SPINE, SPINE1), over(SPINE, SPINE1, SPINE2), over(SPINE1, SPINE2, NECK), over(SPINE2, NECK, HEAD)],
                 [0.14, 0.20, 0.20, 0.14])


def skin_hood(p):
    """The mantle on the chest, a little on the shoulders, the hood on the head."""
    t = step(p[:, 1] + 0.35 * p[:, 2], 4.74, 5.06)
    s = step(np.abs(p[:, 0]), 0.42, 0.80) * (1 - t) * 0.6
    r = p[:, 0] > 0
    return {"Head": t, "RightShoulder": s * r, "LeftShoulder": s * ~r, "Spine2": 1 - t - s}


def skin_arm(p):
    w = chain(p, ["RightShoulder", "RightArm", "RightForeArm", "RightHand"],
              [(SHOULDER - UP_AX * 0.02, unit(V(1, -0.35, 0))), over(SHOULDER, ELBOW, WRIST), (WRIST, FORE_AX)], [0.13, 0.17, 0.07])
    return w


def skin_claws(p):
    t = step((p - KNUCKLE) @ FORE_AX, -0.05, 0.05)
    thumb = step((p - WRIST) @ SIDE, -0.13, -0.17) * ((p - KNUCKLE) @ FORE_AX < 0.25)
    t = t * (1 - 0.5 * thumb)
    return {"ClawsR": t, "RightHand": 1 - t}

# ------------------------------------------------------------------ the pieces


def crystal(p, a, b, r, turn=0.0, tip=0.55):
    """A six-sided spike of ice from a to its point b; `tip`: the share of its length that narrows to the point."""
    ax = b - a
    long = np.linalg.norm(ax)
    ax = ax / long
    u = unit(np.cross(ax, V(0.31, 0.42, 0.85)))
    w = np.cross(ax, u)
    q = p - a
    s = q @ ax
    wide = r * np.clip((long - s) / (long * tip), -1, 1) * (0.86 + 0.14 * np.clip(s / (0.3 * long), 0, 1))
    d = np.full(len(p), -9.0)
    for i in range(6):
        t = turn + math.pi / 3 * i
        d = np.maximum(d, q @ (u * math.cos(t) + w * math.sin(t)) - wide * (1 + 0.16 * (i % 2)))
    d = np.maximum(d * 0.94, -s - 0.02)
    far = np.linalg.norm(p - b, axis=1)
    return np.where(s > long, far, d)


def union(ds, k=0.0):
    d = None
    for e in ds:
        d = e if d is None else (smin(d, e, k) if k else np.minimum(d, e))
    return d


# the strips the skirt is torn into: the slit's place (degrees) and height before each strip, the strip's tip: where
# across it (-1..1) and how low
STRIPS = [(-14, 2.05, 0.3, 1.05), (12, 1.55, -0.4, 0.82), (33, 1.95, 0.2, 1.42), (52, 1.35, -0.2, 0.95), (79, 2.10, 0.5, 1.25),
          (97, 1.50, -0.3, 0.72), (126, 1.85, 0.2, 1.10), (143, 1.25, 0.3, 0.55), (170, 1.75, -0.4, 0.62), (196, 1.20, 0.1, 0.48),
          (222, 1.90, 0.4, 0.98), (240, 1.45, -0.2, 0.66), (268, 2.05, 0.1, 1.32), (286, 1.40, -0.4, 0.80), (311, 1.80, 0.4, 1.18), (327, 1.50, 0.0, 0.90)]
# holes torn in the cloth: the angle, the height, half the width (degrees) and half the height
HOLES = [(44, 1.98, 5, 0.20), (-46, 2.22, 4, 0.16), (112, 1.72, 6, 0.24), (158, 2.35, 4, 0.20), (206, 1.62, 6, 0.26), (-84, 1.75, 5, 0.18), (2, 1.45, 4, 0.15)]


def torn(deg, strips, slit_wide=2.2):
    """The lowest height of the cloth at an angle, and the strip's number."""
    deg = (deg - strips[0][0]) % 360 + strips[0][0]
    low, own = np.full(len(deg), 9.0), np.zeros(len(deg))
    for i, (at, slit, lean, tip) in enumerate(strips):
        nxt = strips[i + 1] if i + 1 < len(strips) else (strips[0][0] + 360, strips[0][1])
        m = (deg >= at) & (deg <= nxt[0])
        if not m.any():
            continue
        half = (nxt[0] - at) / 2
        u = (deg[m] - at) / half - 1
        k = np.where(u < lean, (lean - u) / (1 + lean), (u - lean) / (1 - lean))
        top = np.where(u < lean, slit, nxt[1])
        # a long tongue: straight sides, then a ragged point; right at the slit cut to its top
        edge = tip + (top - tip) * np.where(k < 0.8, 0.62 * (k / 0.8) ** 1.25, 0.62 + 0.38 * np.clip((k - 0.8) / 0.2, 0, 1) ** 0.8)
        gap = np.minimum(deg[m] - at, nxt[0] - deg[m])
        low[m] = np.where(gap < slit_wide * 0.5, top + 0.05, edge)
        own[m] = i
    return low, own


def folds(deg, y, p):
    a = np.radians(deg)
    grow = step(-y, -3.25, -1.9)
    return grow * (0.055 * np.cos(9 * a + 1.3 * noise(p, 0.8, 3)) + 0.030 * np.cos(17 * a + 2.0 + 1.1 * y)) + 0.012 * noise(p * V(1, 0.4, 1), 5, 4)


def robe_f(p):
    y = p[:, 1]
    r, back = girth(y)
    deg = around(p)
    x, z = p[:, 0], (p[:, 2] - back) / 0.86
    low, own = torn(deg + 3.0 * noise(p, 1.6, 6), STRIPS)
    rr = np.sqrt(x * x + z * z)
    # each strip hangs a little in or out of its neighbours and curls at its end
    loose = step(-y, -2.3, -1.2)
    wide = r + folds(deg, y, p) + loose * (0.055 * np.where(own % 2 > 0, 1, -1) + 0.05 * np.sin(own * 2.4 + 2.2 * y))
    thick = 0.050 + 0.022 * step(y, 2.0, 3.0)
    shell = (np.abs(rr - wide) - thick) * 0.80
    # closed above by the waist
    waist = smax((rr - wide) * 0.8, 2.85 - y, 0.05)
    d = smin(shell, waist, 0.04)
    # frayed: small deep tears along every edge
    fray = np.abs(((deg + 5 * noise(p, 2.1, 7)) / 7.0) % 1 - 0.5) * 2
    hem = low + 0.20 * fray ** 2 + 0.09 * noise(p, 6.5, 8) + 0.04 * noise(p, 15, 9)
    for at, up, w, h in HOLES:
        u, v = ((deg - at + 180) % 360 - 180) / w, (y - up) / h
        hole = (1 - np.sqrt((u + 0.35 * v) ** 2 + v * v)) - 0.25 * noise(p, 9, 10)
        d = smax(d, hole * 0.06, 0.012)
    d = smax(d, (hem - y) * 0.42, 0.02)
    d = smax(d, y - 3.34, 0.03)
    for i, (deg_, top, long, wide_) in enumerate(HANGING):
        at = on_skirt(deg_, top)
        d = np.minimum(d, crystal(p, at, at + V(0, -long, 0.12 * long), wide_, turn=0.3 * i, tip=0.85))
    return d


# ice hanging off the hem: the angle, the height it grows from, its length and width
HANGING = [(-6, 1.30, 0.52, 0.055), (20, 1.12, 0.40, 0.048), (64, 1.25, 0.46, 0.050), (106, 1.10, 0.48, 0.052), (152, 0.95, 0.50, 0.055), (186, 0.86, 0.42, 0.050),
           (212, 1.12, 0.44, 0.048), (250, 1.02, 0.50, 0.055), (296, 1.12, 0.46, 0.050), (334, 1.20, 0.42, 0.050)]


PANELS = [(-24, 24, 1.62, 0.12), (150, 212, 1.75, 0.10), (60, 98, 2.32, 0.08), (-104, -66, 2.12, 0.09)]


def surcoat_f(p):
    """What is left of the guard's surcoat: a long tongue before, one behind, short tatters at the hips."""
    y, deg = p[:, 1], around(p)
    r, back = girth(y)
    rr = np.sqrt(p[:, 0] ** 2 + ((p[:, 2] - back) / 0.86) ** 2)
    lay = r + folds(deg, y, p) * 0.75 + 0.075
    shell = (np.abs(rr - lay) - 0.045) * 0.8
    out = np.full(len(p), 9.0)
    for lo, hi, tip, off in PANELS:
        mid, half = (lo + hi) / 2, (hi - lo) / 2
        u = ((deg - mid + 180) % 360 - 180) / half
        teeth = 0.22 * np.abs(((u * 1.7 + 0.35) % 1) - 0.5) * 2
        hem = tip + 0.35 * np.abs(u) ** 2 + teeth + 0.05 * noise(p, 7, 12)
        d = smax(shell, (np.abs(u) - 1 + 0.05 * noise(p, 4, 13)) * half * 0.0174 * np.maximum(r, 0.3), 0.02)
        d = smax(d, (hem - y) * 0.5, 0.02)
        out = np.minimum(out, d)
    return smax(out, y - 3.24, 0.02)


def trunk_f(p):
    """A starved trunk under wound, torn cloth."""
    q = mirror_x(p)
    d = ellipsoid(p, V(0, 4.32, 0.14), (0.50, 0.66, 0.36))
    d = smin(d, ellipsoid(p, V(0, 3.44, 0.13), (0.43, 0.50, 0.36)), 0.12)
    d = smin(d, curve(p, [V(-0.62, 4.68, 0.10), V(0, 4.80, 0.16), V(0.62, 4.68, 0.10)], [0.17, 0.25, 0.17], 0.06), 0.10)
    d = smin(d, cone(p, V(0, 4.70, 0.06), V(0, 5.10, -0.16), 0.22, 0.17), 0.08)
    d = smin(d, ellipsoid(p, V(0, 3.27, 0.13), (0.50, 0.24, 0.43)), 0.08)  # the tunic hanging over the belt
    # the hunched back's ridge
    d = smin(d, curve(p, [V(0, 3.7, 0.40), V(0, 4.3, 0.50), V(0, 4.85, 0.36)], [0.05, 0.08, 0.06], 0.03), 0.06)
    # a torn tunic: folds falling from the shoulders and gathered over the belt, one side lapped over the other
    a = np.arctan2(p[:, 0], -(p[:, 2] - 0.13))
    d = d + (0.012 + 0.018 * (1 - step(p[:, 1], 3.5, 4.2))) * np.cos(15 * a + 2.2 * noise(p, 1.5, 21)) + 0.010 * noise(p, 9, 22)
    lap = p[:, 0] - 0.62 * (p[:, 1] - 4.0) + 0.04 * noise(p, 5, 23)
    d = d - 0.030 * step(-lap, -0.02, 0.0) * step(-p[:, 2], 0.0, 0.1)
    # ribs showing at the sides
    for i in range(4):
        d = d - 0.018 * np.exp(-((q[:, 1] - 4.42 + 0.15 * i + 0.35 * q[:, 0]) / 0.030) ** 2) * step(q[:, 0], 0.22, 0.34)
    return d


def plate_f(p):
    """The breastplate, its lower right side broken away, the gorget over it."""
    d = ellipsoid(p, V(0, 4.33, 0.08), (0.62, 0.62, 0.46))
    ridge = 0.05 * np.exp(-(p[:, 0] / 0.10) ** 2)
    d = d - ridge
    d = smax(d, p[:, 2] - 0.02 - 0.10 * np.abs(p[:, 0]), 0.02)
    d = smax(d, p[:, 1] - 4.74 + 0.30 * np.exp(-(p[:, 0] / 0.22) ** 2), 0.02)
    low = 3.92 + 0.10 * np.abs(p[:, 0]) + 0.62 * step(p[:, 0], 0.02, 0.42) + 0.07 * noise(p * V(1, 0, 0), 9, 31)
    d = smax(d, low - p[:, 1], 0.012)
    # the lames under the breast on the whole side
    band = np.abs(((p[:, 1] + 0.12 * np.abs(p[:, 0])) * 6.2) % 1 - 0.5)
    d = d + 0.028 * step(band, 0.38, 0.47) * (p[:, 1] < 4.22)
    cr = cracks(p)
    return d + 0.030 * cr


def cracks(p):
    wall = cells(p + 0.10 * np.stack([noise(p, 3.1, 11), noise(p, 3.1, 12), noise(p, 3.1, 13)], 1), 2.3, 3)[0]
    return (1 - step(wall, 0.02, 0.10)) * step(fbm(p, 1.6, 14, 2), -0.35, 0.1)


KEYRING = V(0.50, 2.86, -0.32)


def belt_f(p):
    """A broad iron-bound belt, its buckle, a warden's ring with two keys, a broken chain, icicles."""
    r, back = girth(p[:, 1])
    rr = np.sqrt(p[:, 0] ** 2 + ((p[:, 2] - back) / 0.86) ** 2)
    tilt = p[:, 1] - 3.17 - 0.10 * p[:, 0]
    d = smax((np.abs(rr - 0.455) - 0.075) * 0.85, np.abs(tilt) - 0.105, 0.02)
    for s in (1, -1):
        d = smin(d, smax((np.abs(rr - 0.475) - 0.080) * 0.85, np.abs(tilt - s * 0.10) - 0.020, 0.01), 0.01)
    f = V(-0.02, 3.17, -0.34)
    d = smin(d, planed(p, f, V(0.15, 0.17, 0.07), AXES, 0.9), 0.01)
    # the ring of keys
    q = p - KEYRING
    n = unit(V(0.62, 0.10, -0.78))
    t = unit(np.cross(V(0, 1, 0), n))
    u = np.cross(n, t)
    a, b, c = q @ t, q @ u, q @ n
    ring = np.sqrt((np.sqrt(a * a + b * b) - 0.135) ** 2 + c * c) - 0.026
    d = np.minimum(d, ring)
    d = smin(d, cone(p, KEYRING + u * 0.12, KEYRING + u * 0.30 - n * 0.08, 0.030, 0.035), 0.01)
    for lean, long in ((-0.25, 0.42), (0.22, 0.34)):
        way = unit(-u + t * lean)
        top = KEYRING - u * 0.12 + t * lean * 0.25
        end = top + way * long
        d = smin(d, cone(p, top, end, 0.026, 0.024), 0.01)
        side = unit(np.cross(way, n))
        for k in (0.02, 0.10):
            d = smin(d, cone(p, end - way * k, end - way * k + side * 0.10, 0.022, 0.020), 0.008)
    # icicles off the belt
    for deg, long in ((-50, 0.30), (-62, 0.42), (-76, 0.24), (118, 0.34), (132, 0.22), (196, 0.40), (172, 0.26)):
        at = on_skirt(deg, 3.08, 0.12)
        d = np.minimum(d, crystal(p, at, at + V(0, -long, 0), 0.045, tip=0.9))
    return d


# the hood
HC = V(0, 5.43, -0.27)


def hood_f(p):
    q = mirror_x(p)
    out = ellipsoid(p, HC, (0.405, 0.47, 0.50))
    # the peak behind, sagging
    out = smin(out, curve(p, [V(0, 5.62, 0.02), V(0, 5.60, 0.34), V(0, 5.38, 0.56)], [0.30, 0.17, 0.05], 0.05), 0.10)
    # the brow pulled forward over the face
    out = smin(out, curve(q, [V(0, 5.74, -0.62), V(0.24, 5.60, -0.60), V(0.33, 5.25, -0.50), V(0.24, 4.95, -0.42)], [0.095, 0.095, 0.085, 0.075], 0.04), 0.05)
    # folds running back from the brow
    out = out + 0.016 * np.sin(16 * np.arctan2(p[:, 1] - 5.35, np.abs(p[:, 0]) + 0.05) + 3 * p[:, 2]) * step(p[:, 2], -0.55, -0.2)
    # the mantle over the shoulders, its edge torn
    a = np.arctan2(p[:, 0], -(p[:, 2] - 0.05))
    yy = p[:, 1]
    wide = np.interp(yy, [4.2, 4.5, 4.8, 5.0, 5.2], [0.95, 0.88, 0.66, 0.42, 0.34])
    rr = np.sqrt((p[:, 0]) ** 2 + ((p[:, 2] - 0.05) / 0.72) ** 2)
    m = (rr - wide - 0.022 * np.cos(11 * a) * step(-yy, -4.95, -4.6)) * 0.62
    saw = np.abs((a * 11 / (2 * math.pi) * 1.0 + 0.2) % 1 - 0.5) * 2
    edge = 4.36 + 0.20 * saw + 0.16 * np.cos(a) + 0.05 * noise(p, 6, 41)
    m = smax(m, (edge - yy) * 0.6, 0.02)
    m = smax(m, -(rr - wide + 0.085) * 0.62, 0.02)
    m = smax(m, yy - 5.12, 0.03)
    d = smin(out, m, 0.09)
    # the hollow and the face deep in it
    hollow = smax(ellipsoid(p, V(0, 5.33, -0.66), (0.235, 0.335, 0.42)), -9, 0.01)
    d = smax(d, -hollow, 0.03)
    face = ellipsoid(p, V(0, 5.36, -0.36), (0.185, 0.235, 0.20))
    face = smin(face, planed(p, V(0, 5.15, -0.42), V(0.105, 0.14, 0.13), AXES, 0.7), 0.05)
    face = smin(face, ellipsoid(q, V(0.115, 5.27, -0.47), (0.055, 0.04, 0.07)), 0.03)
    face = smin(face, curve(q, [V(0, 5.42, -0.545), V(0.17, 5.46, -0.49)], [0.040, 0.030], 0.02), 0.03)
    face = smax(face, -ellipsoid(q, EYE + V(0, 0, 0.0), (0.062, 0.048, 0.05)), 0.02)
    face = smax(face, -ellipsoid(p, V(0, 5.13, -0.55), (0.060, 0.050, 0.06)), 0.02)
    return smin(d, face, 0.02)


EYE = V(0.092, 5.36, -0.535)


def eye_f(p):
    e = (unit(V(1, 0.42, 0.16)), unit(V(-0.42, 1, 0)), unit(V(-0.16, 0, 1)))
    return ellipsoid(mirror_x(p), EYE + V(0, 0, -0.012), (0.066, 0.031, 0.034), e)


# the crown: a band of black iron round the hood and icicles standing on it
CROWN_AT, CROWN_N = V(0, 5.66, -0.27), unit(V(0, 1, 0.20))
SPIKES = [(0, 0.80, 0.085, 0.10), (27, 0.50, 0.062, 0.2), (-25, 0.58, 0.066, 0.2), (52, 0.66, 0.072, 0.3), (-50, 0.42, 0.058, 0.35), (-76, 0.62, 0.070, 0.4),
          (80, 0.40, 0.056, 0.4), (112, 0.52, 0.062, 0.45), (-110, 0.36, 0.055, 0.4), (150, 0.34, 0.052, 0.4), (-148, 0.44, 0.056, 0.4)]


def crown_f(p):
    n = CROWN_N
    fwd = unit(V(0, 0, -1) - n * -n[2])
    side = V(1, 0, 0)
    q = p - CROWN_AT
    x, y, z = q @ side, q @ n, q @ fwd
    rr = np.sqrt(x * x + (z / 1.18) ** 2)
    d = smax((np.abs(rr - 0.375) - 0.045) * 0.85, np.abs(y - 0.03 * np.cos(3 * np.arctan2(x, z))) - 0.060, 0.012)
    ds = [d]
    for i, (deg, long, r, lean) in enumerate(SPIKES):
        a = math.radians(deg)
        way = side * math.sin(a) + fwd * math.cos(a)
        at = CROWN_AT + side * math.sin(a) * 0.375 + fwd * math.cos(a) * 0.375 * 1.18 - n * 0.03
        ds.append(crystal(p, at, at + unit(n + way * lean) * long, r, turn=i * 0.4, tip=0.75))
    return union(ds)


def pauldron_f(p):
    """The left shoulder's armour: two lapped plates with raised rims, a dented spike, icicles under the edge."""
    ax = unit(V(-0.80, 0.60, 0.0))
    c = V(-0.72, 4.72, 0.10)
    a = ellipsoid(p, c, (0.42, 0.36, 0.42))
    a = smax(a, -((p - c) @ unit(V(-0.55, 0.84, 0))) + 0.02, 0.015)
    rim = np.abs((p - c) @ unit(V(-0.55, 0.84, 0)) - 0.05)
    a = a - 0.030 * (1 - step(rim, 0.02, 0.05))
    b = ellipsoid(p, c + V(-0.12, -0.13, 0), (0.36, 0.34, 0.38))
    b = smax(b, -((p - c) @ unit(V(-0.86, 0.50, 0))) + 0.02, 0.015)
    d = np.minimum(a, b)
    d = d + 0.022 * cracks(p + 5)
    d = smin(d, cone(p, c + ax * 0.30, c + ax * 0.66 + V(0, 0.06, 0.05), 0.09, 0.012), 0.03)
    ds = [d]
    for z, long in ((-0.24, 0.30), (-0.10, 0.44), (0.06, 0.26), (0.22, 0.36)):
        at = c + V(-0.36 + 0.5 * z * z, -0.02, z)
        ds.append(crystal(p, at, at + V(-0.03, -long, 0), 0.045, tip=0.9))
    return union(ds)


SHARDS = [(V(0.60, 4.72, 0.16), V(0.92, 5.52, 0.28), 0.115), (V(0.74, 4.70, 0.02), V(1.20, 5.18, -0.06), 0.095), (V(0.56, 4.76, 0.30), V(0.70, 5.24, 0.62), 0.085),
          (V(0.78, 4.66, 0.20), V(1.26, 4.92, 0.34), 0.080), (V(0.50, 4.78, 0.05), V(0.56, 5.16, -0.02), 0.075)]


def shards_f(p):
    d = union([crystal(p, a, b, r, turn=i * 0.5, tip=0.7) for i, (a, b, r) in enumerate(SHARDS)])
    return smin(d, ellipsoid(p, V(0.70, 4.70, 0.13), (0.27, 0.17, 0.27)) + 0.015 * noise(p, 8, 51), 0.03)


def arm_f(p):
    s = (p - ELBOW) @ FORE_AX
    q = p - ELBOW - np.multiply.outer(s, FORE_AX)
    a = np.arctan2(q @ SIDE, q @ PALM)
    r = np.linalg.norm(q, axis=1)
    # the sleeve: close on the upper arm, opening below the elbow, torn long at the back
    d = curve(p, [SHOULDER + V(-0.10, 0.04, 0), SHOULDER + UP_AX * 0.5, ELBOW], [0.19, 0.148, 0.150], 0.05)
    u = p - SHOULDER
    d = d + 0.015 * np.sin(11 * (u @ UP_AX) + 3.0 * np.arctan2(u @ _a[:, 0], u @ _a[:, 2]) + 2.5 * noise(p, 2.2, 61))
    wide = np.interp(s, [-0.1, 0.1, 0.45, 0.85], [0.15, 0.18, 0.25, 0.33]) + 0.016 * np.cos(7 * a)
    saw = np.abs((a * 6 / (2 * math.pi) + 0.1) % 1 - 0.5) * 2
    end = 0.52 + 0.17 * np.cos(a) - 0.20 * saw + 0.05 * noise(p, 7, 62)
    bell = smax((r - wide) * 0.85, -s - 0.02, 0.04)
    bell = smax(bell, -(smax((r - wide + 0.075) * 0.85, 0.12 - s, 0.03)), 0.02)
    bell = smax(bell, (s - end) * 0.55, 0.02)
    d = smin(d, bell, 0.05)
    # the arm in it: two bones under frozen skin
    b1 = curve(p, [ELBOW, ELBOW + FORE_AX * 0.55 + SIDE * 0.035, WRIST + SIDE * 0.035], [0.085, 0.070, 0.058], 0.02)
    b2 = curve(p, [ELBOW, ELBOW + FORE_AX * 0.55 - SIDE * 0.045, WRIST - SIDE * 0.035], [0.080, 0.062, 0.055], 0.02)
    d = smin(d, smin(b1, b2, 0.05), 0.02)
    # an iron cuff left on the wrist
    w = (p - WRIST) @ FORE_AX + 0.13
    d = smin(d, smax(np.abs(r - 0.100) - 0.030, np.abs(w) - 0.075, 0.012), 0.008)
    # the hand: a narrow palm
    d = smin(d, planed(p, hand(0.0, 0.17, 0.0), V(0.125, 0.19, 0.060), (SIDE, FORE_AX, PALM), 0.6), 0.04)
    for x in (-0.095, -0.032, 0.032, 0.095):
        d = smin(d, cone(p, hand(x * 0.5, 0.05, -0.03), hand(x, 0.29, -0.035), 0.022, 0.030), 0.02)
    # ice on the elbow
    e = ELBOW + V(0.03, 0.02, 0.10)
    return np.minimum(d, crystal(p, e, e + unit(V(0.35, 0.10, 0.95)) * 0.42, 0.07, tip=0.8))


# the fingers: across the knuckles, how long, how they spread
FINGERS = [(-0.100, 0.92, -0.16), (-0.034, 1.04, -0.05), (0.034, 1.00, 0.05), (0.100, 0.86, 0.17)]


def finger_line(x, long, spread):
    return [hand(x, 0.29, -0.01), hand(x + spread * 0.30, 0.29 + 0.24 * long, -0.055), hand(x + spread * 0.55, 0.29 + 0.46 * long, 0.005),
            hand(x + spread * 0.75, 0.29 + 0.76 * long, 0.085), hand(x + spread * 0.80, 0.29 + 0.98 * long, 0.230)]


THUMB = [hand(-0.10, 0.10, 0.02), hand(-0.23, 0.23, 0.05), hand(-0.27, 0.40, 0.10), hand(-0.25, 0.56, 0.17), hand(-0.20, 0.68, 0.27)]


def claws_f(p):
    ds = []
    for line, r in [(finger_line(*f), 0.044) for f in FINGERS] + [(THUMB, 0.044)]:
        d = curve(p, line[:3], [r, r * 1.10, r * 0.95], 0.012)
        d = smin(d, ellipsoid(p, line[1], (r * 1.28,) * 3), 0.012)
        # the claw of ice, thicker than the finger at its root, flat like a blade
        flat = unit(np.cross(line[3] - line[2], PALM))
        c = curve(p, line[2:], [r * 1.45, r * 1.15, 0.008], 0.02, flat=flat, squeeze=1.5)
        ds.append(np.minimum(d, c))
    return union(ds)


def pieces():
    """name, skin, kind, distance function, box, grid step, triangles, mirrored to the left"""
    box = lambda lo, hi: (V(*lo), V(*hi))
    hand_box = np.array([CLAW_END, WRIST, THUMB[-1], KNUCKLE] + [x for f in FINGERS for x in finger_line(*f)])
    arm_box = np.array([SHOULDER, ELBOW, KNUCKLE])
    return [
        ("robe", skin_robe, "robe", robe_f, box((-1.25, 0.25, -1.10), (1.25, 3.42, 2.10)), 0.016, 2480, False),
        ("surcoat", skin_robe, "surcoat", surcoat_f, box((-1.35, 1.35, -1.20), (1.35, 3.32, 1.55)), 0.016, 680, False),
        ("trunk", skin_trunk, "trunk", trunk_f, box((-0.95, 2.85, -0.50), (0.95, 5.35, 0.75)), 0.018, 520, False),
        ("plate", rigid("Spine2"), "plate", plate_f, box((-0.75, 3.75, -0.52), (0.75, 4.85, 0.20)), 0.013, 420, False),
        ("belt", rigid("Hips"), "belt", belt_f, box((-0.85, 2.15, -0.75), (0.85, 3.40, 0.85)), 0.012, 640, False),
        ("head", skin_hood, "hood", hood_f, box((-1.15, 4.10, -1.05), (1.15, 6.05, 0.90)), 0.014, 1200, False),
        ("eyes", rigid("Head"), "eye", eye_f, (EYE * V(-1, 1, 1) - 0.13, EYE + 0.13), 0.006, 64, False),
        ("crown", rigid("Head"), "crown", crown_f, box((-0.95, 5.35, -1.10), (0.95, 6.70, 0.60)), 0.011, 520, False),
        ("pauldron", lambda p: {"LeftShoulder": np.full(len(p), 0.55), "LeftArm": np.full(len(p), 0.45)}, "pauldron", pauldron_f,
         box((-1.55, 4.10, -0.45), (-0.25, 5.35, 0.65)), 0.013, 380, False),
        ("shards", lambda p: {"RightShoulder": np.full(len(p), 0.55), "RightArm": np.full(len(p), 0.45)}, "ice", shards_f,
         box((0.30, 4.45, -0.25), (1.40, 5.65, 0.80)), 0.011, 260, False),
        ("arm", skin_arm, "arm", arm_f, (arm_box.min(0) - 0.55, arm_box.max(0) + 0.55), 0.013, 560, True),
        ("claws", skin_claws, "claws", claws_f, (hand_box.min(0) - 0.2, hand_box.max(0) + 0.2), 0.009, 360, True),
    ]


# ------------------------------------------------------------------ paint

CLOTH, CLOTH_LIGHT, CLOTH_DARK = rgb("#262F3C"), rgb("#3D4A5A"), rgb("#0E1219")
COAT, COAT_LIGHT, SIGIL = rgb("#3A3540"), rgb("#5A5560"), rgb("#8E8568")
FROST, RIME = rgb("#9FB6C4"), rgb("#6E8798")
STEEL, STEEL_LIGHT, STEEL_DARK = rgb("#555E66"), rgb("#98A3A9"), rgb("#1A1E22")
BRONZE = rgb("#6E5A38")
ICE_DEEP, ICE, ICE_TIP = rgb("#255265"), rgb("#639DB2"), rgb("#C3DEE6")
CRACK = rgb("#7FC0D4")
SKIN, SKIN_DARK = rgb("#4F5E69"), rgb("#1B232B")
EYE_CORE, EYE_GLOW = rgb("#F1FCFF"), rgb("#9FE3F5")


def icy(p, tip, ridge, mid):
    """Ice from its root (tip 0) to its point (1)."""
    c = mix(np.tile(ICE_DEEP, (len(p), 1)), ICE, 0.25 + 0.75 * tip + 0.30 * mid)
    c = mix(c, ICE_TIP, step(tip, 0.45, 1.0) * 0.75 + 0.55 * np.clip(ridge, 0, 1))
    return c


def paint(kind, p, n, q, shade):
    lap = [(b * n).sum(1) for b in K.bends(p, q)]
    h = np.linalg.norm(p[q[:, 0]] - p[q[:, 1]], axis=1).mean()
    ridge, broad = np.clip(lap[0] / (0.35 * h), -1, 1), np.clip(lap[1] / (1.6 * h), -1, 1)
    big, mid, fine = fbm(p, 1.1, 71), fbm(p, 4.5, 72), fbm(p, 21, 73, 2)
    rough = np.full(len(p), 0.8)
    y = p[:, 1]
    tile = lambda c: np.tile(c, (len(p), 1))
    if kind == "eye":
        e = np.linalg.norm((mirror_x(p) - EYE) / 0.068, axis=1)
        return mix(tile(EYE_CORE), EYE_GLOW, step(e, 0.45, 1.05)), rough

    def cloth(base, light, dark):
        weave = noise(p * V(1, 0.25, 1), 26, 80)
        c = mix(tile(base), light, 0.30 + 0.5 * big + 0.30 * mid + 0.14 * weave)
        c = mix(c, dark, np.clip(-broad * 0.9 + 0.25 * fine - 0.05, 0, 1) * 0.75)
        return mix(c, light, np.clip(broad * 0.8 + ridge * 0.4, 0, 1) * 0.60)

    def steel():
        c = mix(tile(STEEL), STEEL_DARK, np.clip(0.42 + 0.7 * mid - 0.4 * big, 0, 1) * 0.7)
        c = mix(c, STEEL_LIGHT, np.clip(ridge * 0.8 + broad * 0.6 + 0.2 * fine, 0, 1) * 0.75)
        return mix(c, STEEL_DARK, np.clip(-broad - 0.15, 0, 1) * 0.7)

    def rime(c, much, light=FROST):
        """Frost where the snow lies: upper sides, folds' tops, in broken patches."""
        up = step(n[:, 1] + 0.30 * mid, 0.25, 0.85)
        patch = step(fbm(p, 2.4, 90) + 0.35 * fbm(p, 10, 91), -0.10, 0.30)
        return mix(c, light, up * patch * much)

    if kind in ("robe", "surcoat"):
        c = cloth(CLOTH, CLOTH_LIGHT, CLOTH_DARK) if kind == "robe" else cloth(COAT, COAT_LIGHT, CLOTH_DARK)
        deg = around(p)
        r, back = girth(y)
        rr = np.sqrt(p[:, 0] ** 2 + ((p[:, 2] - back) / 0.86) ** 2)
        inside = step(-(n[:, 0] * p[:, 0] + n[:, 2] * (p[:, 2] - back)) / np.maximum(rr, 0.1), 0.1, 0.5)
        c = mix(c, CLOTH_DARK, inside * 0.75)
        if kind == "robe":
            low = torn(deg + 3.0 * noise(p, 1.6, 6), STRIPS)[0]
            reach = y - low
            lying = 0.42
        else:
            reach = np.full(len(p), 9.0)
            for lo, hi, tip, _ in PANELS:
                u = ((deg - (lo + hi) / 2 + 180) % 360 - 180) / ((hi - lo) / 2)
                m = np.abs(u) < 1.15
                reach = np.where(m, y - tip - 0.35 * np.abs(u) ** 2, reach)
            lying = 0.36
            # a worn sigil before: a tower under a star, in dull gold
            front = (np.abs(p[:, 0]) < 0.4) & (p[:, 2] < 0)
            x, v = p[:, 0] / 1.45, (y - 2.36) / 1.45
            tower = np.maximum(np.abs(x) - (0.085 + 0.05 * (np.abs(v - 0.10) < 0.045)), np.abs(v) - 0.145)
            tower = np.maximum(tower, -np.maximum(np.abs(np.abs(x) - 0.055) - 0.020, -(v - 0.115)))
            star = np.sqrt(np.abs(x)) * 0.6 + np.sqrt(np.abs(v - 0.31)) * 0.6 - 0.20
            hem_line = np.abs(np.abs(((deg + 180) % 360 - 180)) - 19.5) - 1.6
            mark = np.maximum(1 - step(tower, -0.006, 0.010), 1 - step(star, -0.02, 0.02))
            mark = np.maximum(mark, (1 - step(hem_line, -0.4, 0.4)) * (y < 3.05))
            c = mix(c, SIGIL, mark * front * (1 - inside) * step(mid + 0.5 * fine, -0.85, -0.30) * 0.85)
        # the hem frozen stiff: rime creeping up it in fingers, ice at the very edge
        creep = lying * (0.85 + 0.9 * fbm(p * V(1, 0.35, 1), 4.2, 93) + 0.25 * fine)
        t = 1 - step(reach, creep * 0.35, creep + 0.05)
        c = mix(c, RIME, t * 0.80)
        c = mix(c, ICE_TIP, (1 - step(reach, 0.02, 0.15 + 0.10 * mid)) * 0.55)
        c = rime(c, 0.35, RIME)
        if kind == "robe":
            for deg_, top, long, wide_ in HANGING:
                at = on_skirt(deg_, top)
                g = p - at
                on = (np.hypot(g[:, 0], g[:, 2] + 0.12 * g[:, 1]) < wide_ * 1.35) & (g[:, 1] > -long * 1.05)
                c = mix(c, icy(p, np.clip(-g[:, 1] / long, 0, 1), ridge, mid), on * step(-g[:, 1], -0.02, 0.05))
    elif kind == "trunk":
        c = rime(cloth(CLOTH, CLOTH_LIGHT, CLOTH_DARK) * 0.85, 0.5)
    elif kind == "plate":
        c = steel()
        cr = cracks(p)
        c = mix(c, STEEL_DARK, step(cr, 0.02, 0.3) * 0.8)
        c = mix(c, CRACK, step(cr, 0.35, 0.95) * 0.95)
        c = mix(c, BRONZE, step(y, 4.60, 4.66) * (1 - step(cr, 0.1, 0.4)) * 0.7)
        c = rime(c, 0.65)
    elif kind == "belt":
        c = mix(tile(rgb("#2B2320")), rgb("#54463A"), 0.4 + 0.7 * mid + 0.4 * broad)
        r, back = girth(y)
        rr = np.sqrt(p[:, 0] ** 2 + ((p[:, 2] - back) / 0.86) ** 2)
        tilt = y - 3.17 - 0.10 * p[:, 0]
        buckle = 1 - step(np.linalg.norm((p - V(-0.02, 3.17, -0.36)) / V(0.17, 0.19, 0.12), axis=1), 0.95, 1.1)
        key = 1 - step(np.linalg.norm((p - KEYRING - V(0, -0.12, 0)) / V(0.30, 0.50, 0.30), axis=1), 0.95, 1.05)
        metal = np.maximum(np.maximum(step(np.abs(tilt), 0.075, 0.09), buckle), key)
        c = mix(c, mix(steel(), BRONZE, 0.25 + 0.6 * np.maximum(buckle, key)), metal)
        hang = step(-(tilt + 0.11), 0.0, 0.03) * (1 - key)
        c = mix(c, icy(p, np.clip(-(tilt + 0.11) / 0.35, 0, 1), ridge, mid), hang)
        c = rime(c, 0.45)
    elif kind == "hood":
        c = cloth(CLOTH, CLOTH_LIGHT, CLOTH_DARK)
        c = rime(c, 0.55, RIME)
        a = np.arctan2(p[:, 0], -(p[:, 2] - 0.05))
        c = mix(c, RIME, (1 - step(y, 4.42, 4.62 + 0.10 * mid)) * 0.45)
        # the hollow: black, the face hardly there, the eyes' light on its bones
        deep = 1 - step(np.linalg.norm((p - V(0, 5.31, -0.52)) / V(0.245, 0.335, 0.26), axis=1), 0.86, 1.04)
        dark = mix(tile(rgb("#05070A")), rgb("#1B2630"), 0.2 + 0.8 * np.clip(broad + 0.3 * ridge, 0, 1))
        e = np.linalg.norm((mirror_x(p) - EYE) / V(1.25, 1, 1), axis=1)
        dark = mix(dark, rgb("#4E90A6"), np.exp(-(e / 0.075) ** 2) * 0.85)
        c = mix(c, dark, deep)
    elif kind == "crown":
        up = (p - CROWN_AT) @ CROWN_N
        c = icy(p, np.clip((up - 0.02) / 0.62, 0, 1), ridge, mid)
        iron = 1 - step(up, 0.055, 0.085)
        c = mix(c, rime(steel() * 0.5, 0.35, RIME), iron)
    elif kind == "pauldron":
        c = steel()
        cr = cracks(p + 5)
        c = mix(c, STEEL_DARK, step(cr, 0.02, 0.3) * 0.8)
        c = mix(c, CRACK, step(cr, 0.35, 0.95) * 0.8)
        rim = np.abs((p - V(-0.72, 4.72, 0.10)) @ unit(V(-0.55, 0.84, 0)) - 0.05)
        c = mix(c, BRONZE, (1 - step(rim, 0.03, 0.05)) * 0.6)
        c = rime(c, 0.75)
        hang = step(-(y - 4.62), 0.0, 0.06)
        c = mix(c, icy(p, np.clip((4.70 - y) / 0.4, 0, 1), ridge, mid), hang)
    elif kind == "ice":
        tip = np.clip((np.linalg.norm(p - V(0.70, 4.70, 0.13), axis=1) - 0.15) / 0.65, 0, 1)
        c = icy(p, tip, ridge, mid)
    elif kind == "arm":
        s = (p - ELBOW) @ FORE_AX
        off = np.linalg.norm(p - ELBOW - np.multiply.outer(s, FORE_AX), axis=1)
        c = rime(cloth(CLOTH, CLOTH_LIGHT, CLOTH_DARK), 0.6, RIME)
        c = mix(c, RIME, step(s, 0.30, 0.55 + 0.1 * mid) * 0.5)
        flesh = mix(tile(SKIN), SKIN_DARK, 0.35 + 0.8 * mid - 0.6 * broad)
        flesh = mix(flesh, FROST, np.clip(ridge + broad, 0, 1) * 0.45)
        bare = step(-off, -0.150, -0.125) * step(s, 0.16, 0.24)
        bare = np.maximum(bare, step(s, 0.92, 0.98))
        c = mix(c, flesh, bare)
        cuff = (1 - step(np.abs(s - 1.12 + 0.13), 0.075, 0.09)) * step(off, 0.095, 0.110)
        c = mix(c, steel(), cuff)
        e = ELBOW + V(0.03, 0.02, 0.10)
        spike = step((p - e) @ unit(V(0.35, 0.10, 0.95)), 0.07, 0.11) * (np.linalg.norm(p - e, axis=1) < 0.5) * (s < 0.30)
        c = mix(c, icy(p, np.clip(((p - e) @ unit(V(0.35, 0.10, 0.95))) / 0.4, 0, 1), ridge, mid), spike)
    else:  # the claws
        a = np.zeros(len(p))
        best = np.full(len(p), 9.0)
        for line in [finger_line(*f) for f in FINGERS] + [THUMB]:
            total = sum(np.linalg.norm(line[i + 1] - line[i]) for i in range(4))
            run = 0
            for i in range(4):
                ab = line[i + 1] - line[i]
                t = np.clip((p - line[i]) @ ab / (ab @ ab), 0, 1)
                d = np.linalg.norm(p - line[i] - np.multiply.outer(t, ab), axis=1)
                near = d < best
                best = np.where(near, d, best)
                a = np.where(near, i + t, a)
        c = mix(tile(SKIN), SKIN_DARK, 0.35 + 0.8 * mid - 0.5 * broad)
        c = mix(c, icy(p, np.clip((a - 1.7) / 2.0, 0, 1), ridge, mid), step(a, 1.75, 2.05))
    # shade, the sky's cold light from above
    k = 0.30 + 0.70 * np.clip(shade, 0, 1) ** 1.1
    c = c * np.stack([k, k**0.96, k**0.90], 1) * (0.94 + 0.12 * n[:, 1:2])
    return np.clip(c, 0.002, 1), np.clip(rough + 0.08 * fine, 0.08, 1)


RAW = {k: f for _, _, k, f, _, _, _, _ in pieces()}

# the gargoyle's builder over these pieces
G.HERE, G.NAME, G.DUMP = HERE, NAME, DUMP
G.skeleton, G.pieces, G.paint, G.RAW = skeleton, pieces, paint, RAW

if __name__ == "__main__":
    args = sys.argv[1:]
    if "--only-render" not in args:
        G.build()
        dump = json.load(open(DUMP))
        dump["source"] = f"art/zespol/potwory/{NAME}/build.py"
        json.dump(dump, open(DUMP, "w"), indent=1)
    for a in ("--render", "--only-render"):
        if a in args:
            sys.path.insert(0, HERE)
            import render
            render.main(args[args.index(a) + 1])
