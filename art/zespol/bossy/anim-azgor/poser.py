"""Poses of Azgor from goals (bossy.anim-azgor): a port of Logic/BipedPose's upper body and a solver that puts his
hands and his weapon where a key wants them. `spec.py` holds the keys, `build.py` writes src/shared/Data/AzgorStyle.luau.

Units: leg lengths (his hip joint over the ground). Points: (right, up, ahead). Directions: (left, up) in degrees, 0 0
straight ahead. The weapon (measured on the mesh): the shaft runs through the right palm, 0.91 to the point, 0.49 behind.
"""
import json, math
import numpy as np
from scipy.optimize import least_squares

RIG = "tools/anim/rigs/azgor.json"
AHEAD, BEHIND = 0.91, 0.49


def rx(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])


def ry(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


def rz(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


def body(y, p, r):
    return ry(y) @ rx(-p) @ rz(r)


def unit(v):
    return v / np.linalg.norm(v)


def from_to(a, b):
    a, b = unit(a), unit(b)
    v, c = np.cross(a, b), float(a @ b)
    if c < -0.9999:
        o = unit(np.cross(a, [1, 0, 0] if abs(a[0]) < 0.9 else [0, 1, 0]))
        return 2 * np.outer(o, o) - np.eye(3)
    k = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3) + k + k @ k / (1 + c)


class Rig:
    def __init__(self, path=RIG):
        d = json.load(open(path))
        raw = {}
        for b in d["bones"]:
            raw.setdefault(b["name"].split(":")[-1], np.array(b["pos"], float))
        h = raw["Hips"]
        turn = ry(math.radians(18))
        self.turn = turn
        to = np.array([0, h[1], 0])
        self.p = {k: to + turn @ (v - h) for k, v in raw.items()}
        self.L = max(self.p["LeftUpLeg"][1], self.p["RightUpLeg"][1])
        for k in self.p:
            self.p[k] = self.p[k] / self.L
        # measured on the mesh (dump units, the export's axes): the shaft's line and where it passes the right wrist
        self.grip = unit(turn @ np.array([0.93742, -0.22954, -0.26183]))
        self.flat = unit(turn @ np.array([0.19199, -0.2866, 0.93862]))  # the blade's flat side, measured the same way
        self.palmR = turn @ np.array([-0.08, -0.35, 0.04]) / self.L
        self.palmL = turn @ np.array([0.08, -0.44, -0.10]) / self.L
        self.axisL = unit(turn @ np.array([0.32, 0.05, -0.26]))  # little finger -> index of the left fist
        self.fit = {}
        for s, side in (("R", "Right"), ("L", "Left")):
            a, f, w = (self.p[side + x] for x in ("Arm", "ForeArm", "Hand"))
            self.fit[s] = (from_to(f - a, [0, -1, 0]), from_to(w - f, [0, -1, 0]))


def pose(rig, c, arms="RL"):
    g = lambda k: c.get(k, 0.0)
    p = rig.p
    out, W = {}, {}
    hips = body(g("pyaw"), g("ppitch"), g("proll"))
    at = p["Hips"] + np.array([g("px"), g("py"), g("pz")])
    out["Hips"], W["Hips"] = at, hips
    m, prev, q = hips, "Hips", at
    for k, sh in (("Spine", 0.3), ("Spine1", 0.33), ("Spine2", 0.37)):
        q = q + m @ (p[k] - p[prev])
        m = m @ body(g("syaw") * sh, g("spitch") * sh, g("sroll") * sh)
        out[k], W[k], prev = q, m, k
    chest = m
    out["Neck"] = out["Spine2"] + chest @ (p["Neck"] - p["Spine2"])
    n = chest @ body(g("hyaw") * 0.4, g("hpitch") * 0.4, g("hroll") * 0.4)
    out["Head"] = out["Neck"] + n @ (p["Head"] - p["Neck"])
    W["Head"] = n @ body(g("hyaw") * 0.6, g("hpitch") * 0.6, g("hroll") * 0.6)
    for s in arms:
        side, k = ("Right", 1) if s == "R" else ("Left", -1)
        clav = chest @ rz(k * g(f"c{s}u")) @ ry(k * g(f"c{s}f"))
        sh = out["Spine2"] + chest @ (p[side + "Shoulder"] - p["Spine2"])
        a = sh + clav @ (p[side + "Arm"] - p[side + "Shoulder"])
        at_ = clav @ ry(k * g(f"a{s}y")) @ rz(k * g(f"a{s}o")) @ rx(g(f"a{s}p")) @ ry(k * g(f"a{s}t"))
        fa, ff = rig.fit[s]
        e = a + at_ @ fa @ (p[side + "ForeArm"] - p[side + "Arm"])
        el = at_ @ rx(g(f"e{s}"))
        w = e + el @ ff @ (p[side + "Hand"] - p[side + "ForeArm"])
        hand = el @ rx(g(f"w{s}p")) @ ry(k * g(f"w{s}y")) @ rz(k * g(f"w{s}r")) @ ff
        out[side + "Shoulder"], out[side + "Arm"], out[side + "ForeArm"], out[side + "Hand"] = sh, a, e, w
        if s == "R":
            W["bare"] = hand
            b = np.array([g("bRx"), g("bRy"), g("bRz")])
            if np.linalg.norm(b) > 0.01:
                hand = from_to(hand @ rig.grip, b) @ hand
            out["PalmR"] = w + hand @ rig.palmR
            W["blade"] = hand @ rig.grip
            W["flat"] = hand @ rig.flat
        else:
            out["PalmL"] = w + hand @ rig.palmL
            W["axisL"] = hand @ rig.axisL
        W[side + "Hand"] = hand
    return out, W


def aim(d):
    yaw, up = math.radians(d[0]), math.radians(d[1])
    return np.array([-math.sin(yaw) * math.cos(up), math.sin(up), -math.cos(yaw) * math.cos(up)])


def pt(v):
    return np.array([v[0], v[1], -v[2]], float)


def seg_dist(q, a, b):
    t = np.clip((q - a) @ (b - a) / ((b - a) @ (b - a)), 0, 1)
    return np.linalg.norm(q - a - t * (b - a)), t


def inside(out, q, slack=0.0):
    """How deep a point is in the trunk or the head."""
    d, t = seg_dist(q, out["Hips"], out["Neck"])
    deep = max(0.0, 0.25 + 0.03 * t - slack - d)
    return max(deep, max(0.0, 0.17 - slack - np.linalg.norm(q - out["Head"] - np.array([0, 0.09, 0]))))


ARM = ("p", "o", "y", "t", "e")
LO = {"p": -1.3, "o": -0.35, "y": -1.3, "t": -1.2, "e": 0.03}
HI = {"p": 3.1, "o": 2.0, "y": 1.7, "t": 1.2, "e": 2.35}


def solve(rig, c, R=None, B=None, L=None, prev=None, stiff=0.1, near=0.07, flat=None):
    """Fills the arm controls of `c`: the right palm at `R` with the blade along `B`; the left palm at `L` (a point), or
    on the shaft (`L` a number: leg lengths from the right palm, + toward the point). `stiff`: how much a bent wrist costs;
    `near`: how much leaving the last key's arms costs; `flat`: where the blade's broad side faces (a direction)."""
    c = dict(c)
    prev = prev or {}
    if B is not None:
        b = aim(B)
        c["bRx"], c["bRy"], c["bRz"] = (float(x) for x in b)

    def run(s, keys, cost):
        lo = [LO[k] if k in LO else -0.9 for k in keys]
        hi = [HI[k] if k in HI else 0.9 for k in keys]
        nm = [("e" + s) if k == "e" else (f"a{s}{k}" if k in LO else f"w{s}{k[1]}") for k in keys]
        best = None
        starts = [[prev.get(n, c.get(n, 0.3)) for n in nm]]
        for p0, o0, y0, e0 in ((0.6, 0.4, 0.2, 1.0), (1.6, 0.5, 0.4, 1.0), (2.4, 0.4, 0.1, 1.2), (0.2, 0.9, -0.3, 0.8)):
            starts.append(([p0, o0, y0, 0.0, e0] + [0.0] * 3)[: len(keys)])
        for i, x0 in enumerate(starts):
            x0 = np.clip(x0, np.array(lo) + 1e-3, np.array(hi) - 1e-3)

            def f(x):
                d = dict(c)
                d.update(zip(nm, x))
                r = list(cost(d))
                r += [near * (v - prev[n]) for v, n in zip(x, nm) if n in prev]
                r += [0.02 * v for v, n in zip(x, nm) if n[2:] == "t" or n[0] == "w"]
                return np.array(r)

            z = least_squares(f, x0, bounds=(lo, hi), max_nfev=160)
            if best is None or z.cost < best[0] - 1e-5:
                best = (z.cost, z.x)
        c.update({n: float(v) for n, v in zip(nm, best[1])})

    if R is not None:
        goal = pt(R)

        def right(d):
            o, w = pose(rig, d, "R")
            r = list(4 * (o["PalmR"] - goal))
            bend = math.acos(np.clip((w["bare"] @ rig.grip) @ w["blade"], -1, 1))
            r += [stiff * max(0, bend - 0.6), 0.4 * max(0, bend - 1.2)]
            r += [0.25 * max(0, o["RightForeArm"][1] + 0.12 - max(o["RightArm"][1], o["PalmR"][1] + 0.12))]
            r += [3 * inside(o, o["RightForeArm"], 0.06), 3 * inside(o, o["RightHand"], 0.04)]
            if flat is not None:
                r += [0.5 * (1 - abs(w["flat"] @ aim(flat)))]
            return r

        run("R", ARM + ("wp", "wy", "wr") if flat is not None else ARM, right)
        o, w = pose(rig, c, "R")
        c["_missR"] = float(np.linalg.norm(o["PalmR"] - goal))
        c["_bend"] = math.degrees(math.acos(np.clip((w["bare"] @ rig.grip) @ w["blade"], -1, 1)))
    o, w = pose(rig, c, "R")
    shaft = [o["PalmR"] + w["blade"] * t for t in np.linspace(-BEHIND, AHEAD, 15)]
    c["_shaft"] = max(inside(o, q) for q in shaft)
    c["_tip"] = shaft[-1]
    c["_butt"] = shaft[0]
    if L is not None:
        on = not isinstance(L, tuple)
        goal = o["PalmR"] + w["blade"] * L if on else pt(L)

        def left(d):
            q, z = pose(rig, d, "L")
            r = list(4 * (q["PalmL"] - goal))
            if on:
                r += [0.12 * (1 - abs(z["axisL"] @ w["blade"]))]
            r += [0.25 * max(0, q["LeftForeArm"][1] + 0.12 - max(q["LeftArm"][1], q["PalmL"][1] + 0.12))]
            if d["aLo"] > 0.9 and q["PalmL"][1] < q["LeftArm"][1] - 0.2:  # no wing: the elbow hangs under a low hand
                r += [0.12 * (d["aLo"] - 0.9)]
            else:
                r += [0.0]
            r += [0.3 * max(0, q["LeftForeArm"][1] - 0.5 * (q["LeftArm"][1] + q["PalmL"][1]) - 0.05)]
            r += [3 * inside(q, q["LeftForeArm"], 0.06), 3 * inside(q, q["LeftHand"], 0.04)]
            return r

        run("L", ARM + ("wp", "wy", "wr") if on else ARM, left)
        q, _ = pose(rig, c, "L")
        c["_missL"] = float(np.linalg.norm(q["PalmL"] - goal))
    return c
