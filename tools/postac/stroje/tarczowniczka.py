"""Outfit "Tarczowniczka Polnocy" (postac.tarczowniczka, Warrior, a woman's cut; the Northern Mercenary's countrywoman,
not his copy): a shield-maiden of the northern fjords.

Signature: two great raven wings of real feathers, folded over the shoulders and down the shoulder blades into one
point, their bones bound in bronze; they pass into a heavy cloak with woven knotwork.

Modelled and skinned on body B (cialo_b.py); judged and rendered on the woman's figure (cialo_k.Warp("k3")).

Layers (one mesh each, one 1024 atlas for all):
  L1_Spodnia    linen collar, dark sleeves, trousers
  L2_Tunika     knee-length wool tunic slit at the sides, sleeves to the forearm, a woven tablet band
  L3_Kolczuga   mail to the thigh, slit in front and behind, mail sleeves
  L4_Zbroja     the scale corset with a leather yoke, bracers, the arm ring
  L5_Plaszcz    the cloak, the wings, their bindings and brooches (one layer: they lie on each other)
  L6_Pas        belt with a small round shield for a buckle, hatchet, drinking horn, rune tablets, pouch, amber chains
  L7_Buty       high boots with fur and thongs
  L8_Opaska     the bronze circlet (rigid on the head)

CLI: GLOWA_LIB=/tmp/r21py /tmp/bpyenv/bin/python -I tools/postac/stroje/tarczowniczka.py --templates DIR --out DIR
     [--variant v4] [--shots front,back,... [--male]] [--fast] [--no-render]
"""

import argparse
import json
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
for _p in (HERE, os.path.dirname(HERE), os.path.join(os.path.dirname(os.path.dirname(HERE)), "layered")):
    sys.path.insert(0, _p)

import bpy  # noqa: E402,I001
from mathutils import Matrix, Vector  # noqa: E402

import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402

import cialo_b  # noqa: E402
import lclib  # noqa: E402
import pielgrzym as R  # noqa: E402
import pielgrzym_geo as G  # noqa: E402
import pielgrzym_kit as K  # noqa: E402
import pielgrzym_paint as P  # noqa: E402
import straz_switu as S  # noqa: E402
import straz_switu_kit as T  # noqa: E402
import tarczowniczka_kit as Q  # noqa: E402
from pielgrzym_geo import Piece, Y, Z, interp, lerp, ss  # noqa: E402

ATLAS = K.ATLAS
ID, TITLE = "tarczowniczka", "Tarczowniczka Polnocy"
K.SLOTS += ["amber", "fur"] + [q for q in ("wood", "horn") if q not in K.SLOTS]
K.SLOT_PROPS.update({"gold": (0.46, 0.60, 0.0, 0.0), "mail": (0.50, 0.65, 0.0, 0.0), "steel": (0.44, 0.55, 0.0, 0.0),
                     "feather": (0.60, 0.0, 0.0, 0.0), "amber": (0.16, 0.0, 0.0, 0.0), "fur": (0.92, 0.0, 0.0, 0.0), "horn": (0.35, 0.0, 0.0, 0.0),
                     "wood": (0.72, 0.0, 0.0, 0.0)})
K.SLOTS.append("steel")

BLUE, BLUE_L, BLUE_D = "#5F7280", "#8FA0AB", "#3C4A55"
CLOAK, CLOAK_L, CLOAK_D = "#8F877A", "#B0A797", "#625B53"
DARK, DARK_D = "#3D3A3C", "#262427"
LINEN = "#B3A588"
LEATHER, LEATHER_L, LEATHER_D = "#5B3B26", "#8A6040", "#2E1E15"
BRONZE, BRONZE_L, BRONZE_D = Q.BRONZE, Q.BRONZE_L, Q.BRONZE_D
STRANDS = ("#A87A44", "#CDB68E", "#8A4F2C")

TITLES = {"v4": TITLE + " v4 (piora z tulowiem, welna)"}  # v1a - v2: commit d579b15aa, v3: 83342a94f


# ---------------------------------------------------------------------------------------------------------------
# weights


HEM = -0.80  # the cloak's
LIFT = 0.70  # how much of a thigh's swing the wool behind takes; the rest stays with the torso
MID = 0.33  # half the middle third: there the wool goes over from one thigh to the other


def thighs(p, k):
    left = ss(-MID, MID, p.x)
    return {b: v * k for b, v in (("LeftUpperLeg", left), ("RightUpperLeg", 1 - left)) if v * k > 1e-4}


def cape_w(p):
    """The cloak, with the bones the game has (no Cape bones: those go to the UpperTorso): a board with the torso to the
    hips; under them the wool goes with the thighs, or a running calf would come out through it."""
    k = LIFT * ss(0.02, -0.52, p.z)
    return {"UpperTorso": 1 - k, **thighs(p, k)}


def skirt_w(p):
    """The tunic and the mail: in front as on the Dawn Guard, behind with the cloak that lies on them."""
    f = ss(0.20, -0.40, p.y)
    w = {b: v * f for b, v in S.skirt_w(p).items()}
    up = ss(0.32, 0.64, p.z)
    k = LIFT * ss(0.02, -0.52, p.z) * (1 - up)
    for b, v in {"UpperTorso": up, "LowerTorso": 1 - up - k, **thighs(p, k)}.items():
        w[b] = w.get(b, 0) + v * (1 - f)
    return {b: v for b, v in w.items() if v > 1e-4}


def wing_w(side):
    """The feathers go with the torso, tips and all; those over the shoulder's side and front partly with the arm."""
    def f(p):
        w = {"UpperTorso": 1.0}
        k = ss(0.74, 1.12, abs(p.x)) * ss(1.72, 1.25, p.z) * ss(0.30, -0.02, p.y) * 0.60
        w = {b: v * (1 - k) for b, v in w.items() if v > 0}
        if k > 0:
            w[side + "UpperArm"] = k
        return w
    return f


# ---------------------------------------------------------------------------------------------------------------
# clothes


def tunic(body):
    pcs, skirts = [], []
    zs = [-1.02, -0.86, -0.60, -0.28, 0.06, 0.36]
    for name, t0, t1 in (("back", 0.0, 180.0), ("front", 180.0, 360.0)):
        rows, cents, amps = [], [], []
        for z in zs:
            a, b, cy, amp = R.skirt_at(z)
            g = 1.0 + 7.0 * ss(-0.05, -1.0, z)
            rows.append(G.ring(Vector((0, cy, z)), a, b, R.SK_N, 15, t0 + g, t1 - g))
            cents.append(Vector((0, cy, z)))
            for p in rows[-1]:
                if p.y < 0:
                    p.y -= 0.050 * ss(0.62, 0.35, abs(p.x)) * ss(0.12, -0.25, z)
            amps.append(amp * 1.4)
        rows, F = K.fold_rows(rows, cents, amps, 9, phase=0.4, edge_fade=0.10, closed=False)
        for i, p in enumerate(rows[0]):
            p.z += 0.02 * F[0][i]
        for e in (0, -1):
            T.round_corners(rows, (e,), 0.13, 0.34)
        if name == "back":  # shorter under the cloak: one hem behind, not two on each other
            for row, k in zip(rows, (0.25, 0.18, 0.08)):
                for q in row:
                    q.z += k * (1 + 0.7 * ss(0.70, 0.10, abs(q.x)))
            for q in (q for row in rows for q in row):  # its corners stay behind the front's
                q.x = math.copysign(min(abs(q.x), 0.86 + 0.25 * max(0.0, abs(q.x) - 0.86)), q.x)
        W = S.clear_legs(rows, body, -1.0 if name == "front" else 1.0, [[skirt_w(q) for q in row] for row in rows], extra=0.03)
        p = Piece("tunic_" + name, "L2_Tunika", "wool", "tunic_" + name, S.blend_w(rows, W), rows=rows, closed=False,
                  fold=F, double={"thick": 0.020, "style": "lining", "slot": "wool", "density": 0.35},
                  inside=Vector((0, 0, -0.3)))
        skirts.append(p)
        pcs.append(p)
    fr = K.pose_frames(body, ("UpperTorso", "LeftUpperArm", "RightUpperArm"))
    for side, sx in (("Left", 1.0), ("Right", -1.0)):  # a sleeve to the bracer, gathered over it
        prof = [(0.52, 0.244), (0.56, 0.268), (0.66, 0.274), (0.82, 0.258), (1.00, 0.252), (1.18, 0.254), (1.34, 0.258)]
        amp = [0.0, 0.010, 0.020, 0.016, 0.010, 0.004, 0.0]
        rows, c = [], []
        for z, r in prof:
            cc = Vector((sx * (0.955 + 0.02 * ss(0.95, 0.52, z)), 0, z))
            rows.append(G.ring(cc, r * 0.96, r, 2.1, 14))
            c.append(cc)
        rows, F = K.fold_rows(rows, c, amp, 5, phase=1.1 * sx)
        p = Piece("sleeve_" + side, "L2_Tunika", "wool", "sleeve", K.w_arm(side), rows=rows, closed=True, fold=F,
                  inside=Vector((sx * 0.95, 0, 0.95)))
        K.push_out_body(p.rows, fr, p.weights, Vector((sx, 0, 0)))
        p.measure()
        pcs.append(p)
    return pcs, skirts


def mail(body, skirts):
    pcs = [p for p in S.mail(body) if p.name != "mail_torso"]
    for p in pcs:
        for row in p.rows[:1]:
            for k, q in enumerate(row):
                q.z -= 0.05 + 0.035 * (k % 2)
        if p.name.startswith("mail_sleeve"):  # close to the arm: the shoulders' line stays inside the hips' from the front
            for q in (q for row in p.rows for q in row):
                q.x, q.y = math.copysign(0.957 + (abs(q.x) - 0.957) * 0.855, q.x), q.y * 0.92
        p.measure()
    zs = [-0.47, -0.36, -0.08, 0.20, 0.46]
    shell = K.grid_bvh(skirts)
    for name, t0, t1 in (("left", -90.0, 90.0), ("right", 90.0, 270.0)):  # split in front and behind, for the stride
        rows = []
        for j, z in enumerate(zs):
            g = 2.0 + 9.0 * ss(0.15, -0.45, z)
            row = []
            for i in range(17):
                t = lerp(t0 + g, t1 - g, i / 16)
                q, _ = T.around(shell, t, max(min(z, 0.34), -0.80), 0.040)
                a, b, cy, _ = R.skirt_at(z)
                x, y = G.se(math.radians(t), a + 0.045, b + 0.045, R.SK_N)
                e = Vector((x, y + cy, z))
                q.z = z
                if Vector((q.x, q.y)).length < Vector((e.x, e.y)).length:
                    q = e
                if j == 0:
                    q.z += -0.055 if i % 2 else 0.015
                row.append(q)
            rows.append(row)
        near = skirts
        base = [w for p in near for w in [p.weights]]

        def wt(p, base=base):
            f = base[0] if p.y > 0 else base[1]
            w = dict(f(p))
            k = ss(0.02, 0.30, p.z)
            w = {b: v * (1 - k) for b, v in w.items()}
            for b, v in R.torso_w(p).items():
                w[b] = w.get(b, 0) + v * k
            return w
        W = [[wt(q) for q in row] for row in rows]
        pcs.append(Piece("mail_skirt_" + name, "L3_Kolczuga", "mail", "mail", S.blend_w(rows, W), rows=rows, closed=False,
                         inside=Vector((0, 0, 0)), double={"thick": 0.016, "style": "mail_in", "slot": "mail", "density": 0.3},
                         share="mail_skirt"))
    return pcs


TIERS = [(0.335, 0.635), (0.565, 0.865), (0.795, 1.095), (1.025, 1.310), (1.235, 1.46)]


def corset(body):
    pcs = []
    N = 26
    rows = []
    for k, (z0, z1) in enumerate(TIERS):
        for m, z in enumerate((z0, z1)):
            a, b, cy, n = S.torso_at(z)
            if k == 0:
                a, b = a + 0.030, b + 0.030
            o = 0.064 if m == 0 else 0.012  # the top tucked well under the next tier
            row = G.ring(Vector((0, cy, z)), a + o, b + o, n, N)
            for i, q in enumerate(row):
                f = max(0.0, -q.y)
                q.y -= 0.035 * ss(0.0, 0.35, f) * ss(0.70, 1.10, z) * (1 - ss(1.30, 1.50, z)) * max(0.0, 1 - (q.x / 0.7) ** 2)
                if m == 0:  # the scales' lower rim: rounded teeth
                    q.z += 0.030 if i % 2 else -0.012
                q.z += 0.10 * ss(0.45, 0.85, abs(q.x)) * (-0.0 if k < 4 else -1.0) * (1 if m else 0)
            rows.append(row)
    fr = K.pose_frames(body, ("UpperTorso", "LeftUpperArm", "RightUpperArm"))
    K.push_out_body(rows, fr, R.torso_w, lambda q: Vector((-math.copysign(1, q.x), 0, 0)), reach=0.14, tol=0.008)
    for q in (q for row in rows for q in row):
        q.x = math.copysign(min(abs(q.x), lerp(0.95, 0.835, ss(1.02, 1.20, q.z)) + 0.085 * ss(1.30, 1.36, q.z)), q.x)
    for k in range(len(TIERS)):  # one open band per tier: a ledge between them fights with the scales over it
        pcs.append(Piece(f"corset_{k}", "L4_Zbroja", "steel", f"scales_{k}", R.torso_w, rows=rows[2 * k:2 * k + 2], closed=True,
                         inside=Vector((0, 0, sum(TIERS[k]) / 2))))
    # the yoke: tooled leather over the shoulders to the neck, its lower rim over the top scales
    prof = [(1.33, 0.918, 0.500), (1.47, 0.920, 0.492), (1.62, 0.842, 0.446), (1.75, 0.675, 0.384), (1.84, 0.500, 0.334),
            (1.885, 0.425, 0.322)]
    rows = [G.ring(Vector((0, -0.01, z)), a, b, 2.45 if z < 1.7 else 2.15, 22) for z, a, b in prof]
    for i, q in enumerate(rows[0]):
        k = 1 - min(1.0, abs(q.x) / 0.62)
        q.y -= 0.030 * k if q.y < 0 else 0.0
        q.z += lerp(0.06, -0.05, k) + (0.02 if i % 2 else 0.0)
    p = Piece("yoke", "L4_Zbroja", "leather", "yoke", K.w_fixed({"UpperTorso": 1.0}), rows=rows, closed=True, inside=Vector((0, 0, 1.4)))
    K.push_out_body(p.rows, fr, p.weights, lambda q: Vector((-math.copysign(1, q.x), 0, 0)), reach=0.14, tol=0.008)
    p.measure()
    pcs.append(p)
    # the torc: a twist of bronze round the neck, two knobs in front
    pts = [Vector((math.sin(q) * 0.455, 0.0 - math.cos(q) * 0.365, 1.855 + 0.045 * math.cos(q) * -1)) for q in
           [math.radians(lerp(18, 342, k / 12)) for k in range(13)]]
    pcs.append(tube("torc", pts, 0.030, 5, "gold", "twist", "UpperTorso", "L4_Zbroja", caps=False))
    for k, (e, f) in enumerate(((pts[0], pts[1]), (pts[-1], pts[-2]))):
        d = (e - f).normalized()
        pcs.append(Piece(f"torc_knob_{k}", "L4_Zbroja", "gold", "brass", "UpperTorso", closed=True, uvmode="norm", share="brass",
                         rows=G.lathe(e, d, [(0.034, -0.02), (0.052, 0.012), (0.034, 0.044)], 6), caps=(None, e + d * 0.052)))
    for side, sx in (("Left", 1.0), ("Right", -1.0)):
        LA = side + "LowerArm"
        prof = [(0.055, 0.196, 0.222), (0.075, 0.214, 0.242), (0.12, 0.210, 0.236), (0.46, 0.236, 0.260),
                (0.52, 0.262, 0.284), (0.555, 0.238, 0.258)]
        rows = [G.ring(Vector((sx * (0.955 + 0.03 * ss(0.8, 0.15, z)), -0.006, z)), a, b, 2.1, 12) for z, a, b in prof]
        b = Piece("bracer_" + side, "L4_Zbroja", "leather", "bracer", LA, rows=rows, closed=True, uvmode="norm",
                  share="bracer", inside=Vector((sx * 0.97, 0, 0.3)))
        fr2 = K.pose_frames(body, (side + "LowerArm", side + "UpperArm", side + "Hand"))
        K.push_out_body(b.rows, fr2, lambda q, LA=LA: {LA: 1.0},
                        lambda q, sx=sx: Vector((q.x - sx * 0.97, q.y, 0)).normalized(), reach=0.05, tol=0.004)
        b.measure()
        pcs.append(b)
        m = 11
        for k in range(2 if sx > 0 else 1):  # arm rings: a twist of bronze over the sleeve
            z = 0.745 + 0.075 * k
            c = Vector((sx * 0.965, 0, z))
            ring = [c + Vector((math.cos(2 * math.pi * q / m) * 0.292, math.sin(2 * math.pi * q / m) * 0.302, 0.012 * math.cos(
                2 * math.pi * q / m))) for q in range(m)]
            pcs.append(Piece(f"armring_{side}_{k}", "L4_Zbroja", "gold", "twist", K.w_arm(side), closed=True, uvmode="norm",
                             rows=G.tube_rows(ring, 0.024, 4), share="armring", inside=c))
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# cloak and wings


def back_of_arms(body):
    """y(x, z): how far back the arms swing in the walk and the run (either stride), None where they never are."""
    frames = K.pose_frames(body, [s + p for s in ("Left", "Right") for p in ("UpperArm", "LowerArm", "Hand")],
                           ("rest", "walk", "run"))
    cache = {}

    def f(x, z):
        key = (round(abs(x) / 0.04), round(z / 0.04))
        if key not in cache:
            best = None
            for bvhs, _ in frames:
                for m in (1, -1):
                    for b in bvhs.values():
                        for dx in (-0.05, 0.0, 0.05):
                            for dz in (-0.05, 0.0, 0.05):
                                h = b.ray_cast(Vector((m * key[0] * 0.04 + dx, 3, key[1] * 0.04 + dz)), Vector((0, -1, 0)), 3.0)
                                if h[0] is not None:
                                    best = h[0].y if best is None else max(best, h[0].y)
            cache[key] = best
        return cache[key]

    soft = {}

    def g(x, z):  # smoothed over its neighbourhood: a feather gives way in one bow, not in steps
        key = (round(abs(x) / 0.03), round(z / 0.03))
        if key not in soft:
            v = [f(key[0] * 0.03 + 0.07 * i, key[1] * 0.03 + 0.07 * j) for i in range(-2, 3) for j in range(-2, 3)]
            soft[key] = sum(0.30 if q is None else q for q in v) / len(v) if any(q is not None for q in v) else None
        return soft[key]
    return g


def cloak(body, arms):
    zs = [HEM, HEM + 0.10, HEM + 0.28, lerp(HEM, 0.20, 0.52), lerp(HEM, 0.20, 0.76), 0.20, 0.56, 0.94, 1.28, 1.54, 1.72, 1.80]
    A = [1.08, 1.06, 1.00, 0.93, 0.87, 0.82, 0.80, 0.84, 0.94, 0.90, 0.72, 0.52]
    B = [0.94, 0.91, 0.855, 0.805, 0.750, 0.735, 0.715, 0.665, 0.620, 0.565, 0.485, 0.400]
    span = [70, 68, 64, 59, 54, 51, 51, 54, 62, 74, 80, 78]
    amp = [0.062, 0.060, 0.056, 0.048, 0.038, 0.026, 0.016, 0.010, 0.004, 0.0, 0.0, 0.0]
    rows = [G.ring(Vector((0, 0.02, z)), a, b, 2.3, 19, 90 - s, 90 + s) for z, a, b, s in zip(zs, A, B, span)]
    rows, F = K.fold_rows(rows, [Vector((0, 0.02, z)) for z in zs], amp, 13, phase=0.9, closed=False)
    r = random.Random(5)
    for i, q in enumerate(rows[0]):
        q.z += 0.03 * F[0][i] + r.uniform(-0.02, 0.02)
    for row, k in zip(rows, (1.0, 0.75, 0.40, 0.12)):  # a rider's hem, higher in the middle: over a running calf
        for q in row:
            q.z += 0.20 * k * ss(0.62, 0.05, abs(q.x))
    for e in (0, -1):
        T.round_corners(rows, (e,), 0.26, 0.48)
    for row, k in zip(rows, (0.12, 0.12, 0.08, 0.03)):  # room between the calves: the wool there hangs from both thighs
        for q in row:
            q.y += k * ss(0.60, 0.15, abs(q.x))
    legs(rows, body)
    for row in rows:
        for q in row:
            y = arms(q.x, q.z)
            if y is not None and abs(q.x) > 0.45 and q.z > -0.45:
                q.y = max(q.y, min(q.y + 0.22, y + 0.05))
    return Piece("cloak", "L5_Plaszcz", "wool", "cloak", cape_w, rows=rows, closed=False, fold=F, inside=Vector((0, 0, 0.3)),
                 double={"thick": 0.024, "style": "cloak_in", "slot": "wool", "density": 0.45})


def legs(rows, body, rounds=14, most=0.34):
    """The cloak's lower half pushed back off the running legs (S.clear_legs with this cloth's own weights)."""
    lower = [row for row in rows if row[0].z < 0.05]
    W = [[cape_w(q) for q in row] for row in lower]
    S.clear_legs(lower, body, 1.0, W, extra=0.12, most=most, rounds=rounds)


def wing_path():
    """The wing's bone from the nape over the shoulder to the brooch on the chest (left wing)."""
    return [Vector(q) for q in ((0.16, 0.50, 1.60), (0.44, 0.53, 1.80), (0.90, 0.52, 2.18), (1.33, 0.41, 2.24),
                                (1.38, 0.12, 1.88), (1.19, -0.25, 1.60), (0.88, -0.47, 1.41), (0.60, -0.560, 1.30))]


# the long feathers: (u of the root on the bone, tip); from the outside of the wing to the spine
TIPS = [(0.57, (1.66, 0.70, 1.08)), (0.49, (1.56, 0.78, 0.68)), (0.41, (1.31, 0.84, 0.36)), (0.33, (1.00, 0.86, 0.22)),
        (0.26, (0.77, 0.87, 0.08)), (0.19, (0.56, 0.90, -0.04)), (0.12, (0.36, 0.98, -0.12))]


def wings(body, cl, arms):
    pcs = []
    bvh = K.grid_bvh([cl])
    path = wing_path()
    n_t = len(TIPS)
    for side, sx in (("Left", 1.0), ("Right", -1.0)):
        rnd = random.Random(7 if sx > 0 else 19)
        wt = wing_w(side)

        def m(v):
            return Vector((sx * v[0], v[1], v[2]))

        def nfun(p):  # round the shoulder in front, broadside behind (a wing seen from the player's camera)
            n = Vector((p.x - sx * min(0.62, abs(p.x) * 0.72), p.y, max(0.0, p.z - 1.30) * 0.9 + 0.05)).normalized()
            return n.lerp(Vector((0.22 * p.x, 1.0, 0.12)).normalized(), 0.85 * ss(-0.05, 0.32, p.y)).normalized()

        def fix(off):
            def g(p):  # off the cloak's cloth
                h = bvh.ray_cast(Vector((p.x, 3.0, p.z)), Vector((0, -1, 0)), 3.0) if p.y > 0.15 else (None,)
                return Vector((p.x, max(p.y, h[0].y + 0.03 + off), p.z)) if h[0] is not None else p
            return g

        def need(p, off):  # how far a point has to give way to the arm that swings back
            y = arms(p.x, p.z) if p.y > 0.05 and p.z < 1.45 else None
            return min(0.34, max(0.0, y + 0.15 + off - p.y)) if y is not None else 0.0

        def tip_at(u):  # the long feathers' tips as a line along the wing
            us = [q[0] for q in TIPS][::-1]
            return Vector([interp(u, us, [q[1][k] for q in TIPS][::-1]) for k in range(3)])

        def add(nm, u, tip, w, style, off, ts, lens=False, pull=0.10, jit=0.02):
            a = m(Q.catmull(path, u))
            c = m(tip) + Vector((rnd.uniform(-jit, jit), 0, rnd.uniform(-jit, jit) * 1.6))
            mid = (a + c) / 2
            b = mid + nfun(mid) * pull + Vector((sx * 0.065 * (a - c).length * ss(0.10, 0.6, u), 0, 0))
            n0 = nfun(a)
            c.y += need(c, off)  # the whole feather bows, it does not break
            b.y += 1.3 * max(need(a * (1 - t) ** 2 + b * (2 * t * (1 - t)) + c * (t * t), off) for t in (0.35, 0.55, 0.75))
            pcs.append(Q.plume(f"{nm}_{side}", a + n0 * off, b + n0 * off, c + nfun(c) * off, w * rnd.uniform(0.95, 1.05), nfun,
                               style, wt, "L5_Plaszcz", ts, lens, fix(off), ease=nm.startswith(("prim", "sec"))))
        for i, (u, tip) in enumerate(TIPS):
            add(f"prim{i}", u, tip, 0.355, "prim_" + "abc"[(i + (sx < 0)) % 3], 0.016 + 0.012 * (n_t - i) / n_t, (0.0, 0.20, 0.38, 0.54, 0.68, 0.80, 0.90, 0.965), True)
        for i in range(5):  # the greater coverts: half as long, each over the gap of two long ones
            u = lerp(0.55, 0.15, i / 4)
            a = Q.catmull(path, u)
            add(f"sec{i}", u, a.lerp(tip_at(u), 0.62), 0.335, "sec_" + "ab"[i % 2], 0.034 + 0.008 * (5 - i) / 5, (0.0, 0.34, 0.66, 0.84, 0.955))
        for r_, (cnt, f_, w_, o_) in enumerate(((7, 0.38, 0.29, 0.056), (8, 0.20, 0.26, 0.078))):  # two short round rows
            for i in range(cnt):
                u = lerp(0.60, 0.12, (i + 0.5 * r_ * 0.6) / (cnt - 1 + 0.3 * r_))
                a = Q.catmull(path, u)
                add(f"less{r_}{i}", u, a.lerp(tip_at(u), f_), w_, "less_" + "ab"[r_], o_ + 0.008 * (i % 2), (0.0, 0.45, 0.76, 0.93), jit=0.02)
        # over the shoulder's side and down the front to the brooch
        for i in range(6):
            u = lerp(0.62, 0.95, i / 5)
            a = Q.catmull(path, u)
            d = Vector((lerp(-0.165, -0.10, i / 5), lerp(0.06, -0.05, i / 5), -1.0)).normalized()
            add(f"front{i}", u, a + d * lerp(0.68, 0.25, i / 5), 0.31, "sec_" + "ab"[i % 2], 0.036 + 0.012 * (i % 2),
                (0.0, 0.34, 0.66, 0.84, 0.955), pull=0.09)
        for i in range(6):
            u = lerp(0.64, 0.93, i / 5)
            a = Q.catmull(path, u)
            add(f"frontl{i}", u, a + Vector((lerp(0.02, -0.08, i / 5), 0.02, -lerp(0.36, 0.20, i / 5))), 0.26, "less_f", 0.070,
                (0.0, 0.45, 0.76, 0.93), pull=0.06)
        # the wing's shoulder: small round feathers from the bone in to the neck, so the wing sits on her and is no hoop
        n = 13
        us = [lerp(0.03, 0.965, k / (n - 1)) for k in range(n)]
        edge = [m(Q.catmull(path, u)) for u in us]
        foot = [m(v) for v in [Q.catmull([Vector(q) for q in ((0.13, 0.42, 1.66), (0.34, 0.36, 1.80), (0.46, 0.20, 1.86), (0.52, 0.02, 1.85),
                                                             (0.52, -0.16, 1.80), (0.50, -0.34, 1.64), (0.49, -0.47, 1.42))], k / (n - 1)) for k in range(n)]]
        rows = [foot, [a.lerp(b, 0.52) + Z * 0.05 * math.sin(math.pi * k / (n - 1)) for k, (a, b) in enumerate(zip(foot, edge))],
                [q + nfun(q) * 0.03 for q in edge]]
        pcs.append(Piece("shoulder_" + side, "L5_Plaszcz", "feather", "down", wt, rows=rows, closed=False, uvmode="norm", share="down",
                         inside=Vector((sx * 0.9, 0.05, 1.2))))
        # the bone: bound in leather and bronze
        n = 15
        pts = [m(Q.catmull(path, lerp(0.03, 0.97, k / (n - 1)))) for k in range(n)]
        pts = [q + nfun(q) * 0.045 for q in pts]
        rows = G.tube_rows(pts, lambda f: 0.056 * (0.55 + 0.45 * math.sin(math.pi * min(1, max(0, f * 0.9 + 0.05))) ** 0.6), 6, False)
        pcs.append(Piece("bone_" + side, "L5_Plaszcz", "gold", "bone_band", wt, rows=rows, closed=True, uvmode="norm",
                         caps=(pts[0], pts[-1]), share="bone_band", inside=pts[n // 2] - nfun(pts[n // 2]) * 0.3))
        # brooches: amber set in bronze behind, on the bend; an oval bronze one on the chest
        for nm, u, r, sq, up in (("bend", 0.36, 0.125, 1.0, 0.10), ("chest", 0.985, 0.150, 0.78, 0.085)):
            c = m(Q.catmull(path, u))
            nn = (nfun(c) + Y * 0.8).normalized() if nm == "bend" else Vector((sx * 0.12, -1, 0.10)).normalized()
            c = c + nn * up
            rows = G.lathe(c, nn, [(r, -0.05), (r * 1.02, 0.0), (r * 0.84, 0.032), (r * 0.60, 0.040), (r * 0.52, 0.026)], 10, squash=sq)
            pcs.append(Piece(f"brooch_{nm}_{side}", "L5_Plaszcz", "gold", "brooch", wt, rows=rows, closed=True, uvmode="norm",
                             share="brooch", inside=c - nn * 0.02, caps=(c - nn * 0.05, None)))
            rows = G.lathe(c, nn, [(r * 0.54, 0.024), (r * 0.40, 0.064)], 8, squash=sq)
            pcs.append(Piece(f"stone_{nm}_{side}", "L5_Plaszcz", "amber", "amber", wt, rows=rows, closed=True, uvmode="norm",
                             caps=(None, c + nn * 0.082), share="amber", inside=c - nn * 0.05))
    pcs += loose(bvh)
    # a chain across the nape holds the two bones together
    a, b = Q.catmull(path, 0.05), Q.catmull(path, 0.05)
    b.x = -b.x
    a, b = a + Vector((0, 0.075, 0.03)), b + Vector((0, 0.075, 0.03))
    pcs.append(tube("nape_chain", [a, a.lerp(b, 0.5) + Vector((0, 0.02, -0.05)), b], 0.022, 4, "gold", "chain", "UpperTorso",
                    "L5_Plaszcz"))
    return pcs


def loose(bvh):
    """Under the long feathers' ends come more, greyer and sparser: the wing passes into the cloak's wool."""
    pcs = []
    r = random.Random(23)

    def on(p, off):
        h = bvh.ray_cast(Vector((p.x, 3.0, p.z)), Vector((0, -1, 0)), 3.0)
        return Vector((p.x, (h[0].y if h[0] is not None else 0.70) + off, p.z))
    us = [q[0] for q in TIPS][::-1]
    for row, (ug, dn, w, off) in enumerate((((0.15, 0.20, 0.25, 0.305), 0.10, 0.27, 0.042), ((0.125, 0.18, 0.235, 0.285), 0.21, 0.23, 0.028))):
        for k, u in enumerate(ug):
            c = Vector([interp(u, us, [q[1][j] for q in TIPS][::-1]) for j in range(3)])
            for sg in (1, -1):
                x, z = sg * min(0.58, c.x) + r.uniform(-0.03, 0.03), c.z - dn + r.uniform(-0.05, 0.05)
                a, e = Vector((x * 1.03, 0, z + 0.42)), Vector((x, 0, z))
                pcs.append(Q.plume(f"loose{row}{k}{sg}", on(a, off), on((a + e) / 2, off + 0.03), on(e, off + 0.022), w,
                                   lambda p: Vector((0.2 * p.x, 1, 0)).normalized(), "loose_" + "ab"[row], cape_w, "L5_Plaszcz",
                                   (0.0, 0.34, 0.66, 0.84, 0.955), fix=lambda p: Vector((p.x, max(p.y, on(p, off).y), p.z))))
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# belt, chains, boots, circlet


def tube(name, pts, r, sides, slot, style, wt, layer="L6_Pas", share=None, caps=True):
    return Piece(name, layer, slot, style, wt, closed=True, uvmode="norm", share=share or style,
                 rows=G.tube_rows(pts, r, sides, closed_path=False), caps=(pts[0], pts[-1]) if caps else (None, None),
                 inside=pts[len(pts) // 2])


def tablet(name, c, s, d, w, h, k, wt):
    rows = [[c + s * (x * w / 2) + Z * (z * h / 2) for x in (-1, 1)] for z in (-1, 0.72)]
    rows.append([c + s * (x * w * 0.30) + Z * (h / 2) for x in (-1, 1)])
    p = Piece(name, "L6_Pas", "wood", f"tablet{k}", wt, rows=rows, closed=False, inside=c - d * 0.2,
              double={"thick": 0.028, "style": "wood_in", "slot": "wood", "density": 0.3})
    return p


def shield(c):
    """The buckle: a small round shield of rust-red boards, a bronze rim, a steel boss."""
    r, n = 0.176, Vector((0, -1, 0.10)).normalized()

    def part(name, slot, style, prof, sides, cap=None):
        return Piece("shield_" + name, "L6_Pas", slot, style, R.torso_w, closed=True, uvmode="norm", inside=c + n * -0.05,
                     rows=G.lathe(c, n, prof, sides, squash=0.87), caps=(None, c + n * cap if cap else None))
    return [part("rim", "gold", "shield_rim", [(r, -0.03), (r * 1.02, 0.026), (r * 0.84, 0.034)], 14),
            part("face", "wood", "shield_face", [(r * 0.86, 0.026), (r * 0.30, 0.044)], 14),
            part("boss", "steel", "boss", [(r * 0.40, 0.034), (r * 0.36, 0.058), (r * 0.20, 0.084)], 8, 0.092)]


def belt_and_things(shell, armour):
    pcs, path = S.belt(shell)
    bc = next(p for p in pcs if p.name == "buckle_plate").inside - Y * 0.012
    pcs = [p for p in pcs if not p.name.startswith("buckle")] + shield(bc)
    for p in pcs:
        p.layer = "L6_Pas"
        if p.name == "belt":  # the arms hang close at the hips
            for q in (q for row in p.rows for q in row):
                q.x = math.copysign(min(abs(q.x), 0.725), q.x)
            p.measure()
    bvh = K.grid_bvh(shell + [p for p in armour if p.name.startswith(("corset", "yoke"))])

    def spot(t, z, out):
        c, d = T.around(bvh, t, z, out)
        return c, d, Vector((-d.y, d.x, 0))
    # the hatchet: hung head up in a ring at the right hip, the blade forward
    t = -152.0
    wt = K.w_fixed({"LowerTorso": 0.72, "RightUpperLeg": 0.28})
    low, d, s = spot(t, -0.36, 0.10)
    bel = R.rope_at(path, t) + d * 0.055
    top = Vector((bel.x, bel.y, 0.56)) + d * 0.045
    low = Vector((low.x, low.y, -0.36)) - s * 0.05
    pts = [low.lerp(top, k / 5) for k in range(6)]
    ax = (top - low).normalized()
    pcs.append(tube("axe_haft", pts, lambda f: 0.033 + 0.006 * (1 - f), 6, "wood", "haft", wt))
    fwd = s if s.y < 0 else -s
    fwd = (fwd - ax * fwd.dot(ax)).normalized()
    out = ax.cross(fwd).normalized()
    out = out if out.dot(d) > 0 else -out
    hc = top - ax * 0.10
    outl = [(-0.055, -0.055), (0.05, -0.05), (0.13, -0.085), (0.19, -0.20), (0.255, -0.17), (0.285, -0.02), (0.265, 0.12),
            (0.13, 0.075), (0.05, 0.065), (-0.055, 0.06)]
    rot = Matrix((fwd, -out, ax)).transposed()
    if rot.determinant() < 0:
        outl = outl[::-1]
    v, f = G.prism(outl, 0.055, hc, rot)
    pcs.append(Piece("axe_head", "L6_Pas", "wood", "axe", wt, verts=v, faces=f, inside=hc + fwd * 0.08))
    for k, q in enumerate((0.04, 0.20)):
        pcs.append(Piece(f"axe_ring_{k}", "L6_Pas", "gold", "brass", wt, rows=G.lathe(low + ax * (q + 0.02), ax, [
            (0.040, -0.02), (0.050, 0.0), (0.040, 0.02)], 6), closed=True, uvmode="norm", share="brass"))
    lc = low.lerp(top, (0.38 - low.z) / (top.z - low.z))
    ring = [lc + fwd * (math.cos(2 * math.pi * q / 7) * 0.062) + d * (math.sin(2 * math.pi * q / 7) * 0.070) for q in range(7)]
    pcs.append(Piece("axe_loop", "L6_Pas", "leather", "strap", wt, rows=G.tube_rows(ring, 0.020, 4), closed=True, uvmode="norm",
                     share="strap_tube", inside=lc))
    # the drinking horn at the left hip, two thongs
    t = -47.0
    wt = K.w_fixed({"LowerTorso": 0.74, "LeftUpperLeg": 0.26})
    c0, d, s = spot(t, 0.02, 0.105)
    c1, _, _ = spot(t, -0.28, 0.105)
    cy = c0.lerp(c1, 0.5)
    pts = []
    for k in range(9):  # an arc that hangs like a boat, the mouth at the back and up
        a = math.radians(lerp(12.0, 176.0, k / 8))
        rr = lerp(0.205, 0.185, k / 8)
        pts.append(Vector((cy.x, cy.y, -0.02)) + s * (math.cos(a) * rr) - Z * (math.sin(a) * rr * 0.86) + d * (0.02 * k / 8))
    pcs.append(tube("horn", pts, lambda f: lerp(0.088, 0.016, f ** 0.85), 8, "horn", "horn", wt))
    for k, (f, r) in enumerate(((0, 0.098), (3, 0.076), (8, 0.026))):
        dd = (pts[min(8, f + 1)] - pts[max(0, f - 1)]).normalized()
        cc = pts[f]
        pcs.append(Piece(f"horn_ring_{k}", "L6_Pas", "gold", "brass", wt, closed=True, uvmode="norm", share="brass",
                         rows=G.lathe(cc, dd, [(r * 0.86, -0.030), (r, -0.016), (r, 0.016), (r * 0.86, 0.030)], 8),
                         caps=(cc - dd * 0.012 if f == 0 else None, cc + dd * 0.05 if f == 8 else None)))
    for k, f in enumerate((0, 6)):
        bp = R.rope_at(path, t + (10 if k == 0 else -12)) + d * 0.05
        pcs.append(tube(f"horn_thong_{k}", [pts[f] + d * 0.03 + Z * 0.02, bp - Z * 0.03 + d * 0.02, bp + Z * 0.06 - d * 0.03], 0.014, 3,
                        "leather", "thong", wt))
    # rune tablets on thongs at the front, right of the buckle
    wt = K.w_fixed({"LowerTorso": 0.60, "RightUpperLeg": 0.40})
    for k, (t, z, w, h) in enumerate(((-109.0, -0.02, 0.125, 0.205), (-118.0, -0.16, 0.115, 0.190), (-127.5, -0.05, 0.120, 0.200))):
        c, d, s = spot(t, z, 0.055 + 0.012 * (k == 1))
        pcs.append(tablet(f"tablet_{k}", c, s, d, w, h, k, wt))
        bp = R.rope_at(path, t) + d * 0.045
        pcs.append(tube(f"tablet_thong_{k}", [c + Z * (h * 0.40) + d * 0.012, bp - Z * 0.04 + d * 0.008], 0.011, 3, "leather", "thong", wt))
    # a pouch at the front left
    t = -70.0
    wt = K.w_fixed({"LowerTorso": 0.70, "LeftUpperLeg": 0.30})
    c, d, s = spot(t, 0.13, 0.075)
    rot = Matrix((s, d, Z)).transposed()
    pcs.append(T.boxed("pouch", c, (0.235, 0.115, 0.235), rot, "leather", "pouch", wt, 0.034))
    pcs[-1].layer = "L6_Pas"
    flap = [[c + s * x + d * dy + Z * z for x in (-w, 0.0, w)] for z, dy, w in
            ((-0.045, 0.072, 0.050), (0.02, 0.078, 0.120), (0.105, 0.070, 0.126), (0.135, 0.0, 0.120))]
    pcs.append(Piece("pouch_flap", "L6_Pas", "leather", "flap", wt, rows=flap, closed=False, inside=c - Z * 0.1))
    pcs.append(R.bead(c + d * 0.088 - Z * 0.015, 0.027, "pouch_stud", "L6_Pas", wt, share="amber_bead", style="amber"))
    pcs[-1].slot = "amber"
    # the festoons between the chest brooches: two chains with amber
    ch = K.grid_bvh([p for p in armour if p.name.startswith(("corset", "yoke"))])
    r = random.Random(3)
    for k, (z0, sag, count) in enumerate(((1.28, 0.16, 5), (1.24, 0.31, 7))):
        pts = []
        for q in range(11):
            f = q / 10 * 2 - 1
            x = 0.54 * f
            z = z0 - sag * (1 - f * f)
            h = ch.ray_cast(Vector((x, -3, z)), Y, 4)
            pts.append(Vector((x, (h[0].y if h[0] is not None else -0.55) - 0.030, z)))
        pcs.append(tube(f"festoon_{k}", pts, 0.013, 3, "gold", "chain", "UpperTorso", caps=False))
        for q in range(count):
            f = (q + 1) / (count + 1) * 10
            c = pts[int(f)].lerp(pts[min(10, int(f) + 1)], f % 1) - Y * 0.014
            mid = abs(q - (count - 1) / 2) < 0.6
            pcs.append(R.bead(c - Z * (0.02 if mid else 0.0), (0.056 if mid else r.uniform(0.030, 0.042)), f"festoon_bead_{k}{q}", "L6_Pas",
                              "UpperTorso", share="amber_bead", style="amber", sides=6 if mid else 5))
            pcs[-1].slot = "amber"
    return pcs


def boots(body):
    pcs = [p for p in S.boots(body) if not p.name.startswith(("greave", "boot_strap"))]
    for side, sx in (("Left", 1.0), ("Right", -1.0)):
        LL = side + "LowerLeg"
        c = Vector((sx * 0.34, 0.015, 0))
        N = 14
        r = random.Random(41 + int(sx))
        rows = []
        for j, (z, a) in enumerate(((-1.45, 0.372), (-1.38, 0.408), (-1.26, 0.400), (-1.15, 0.366), (-1.11, 0.312))):
            row = G.ring(Vector((c.x, c.y, z)), a, a + 0.012, 2.1, N)
            for i, q in enumerate(row):
                if j == 0:
                    q.z += r.uniform(-0.09, 0.05)
                k = 1 + r.uniform(-0.025, 0.03) * (j < 4)
                q.x, q.y = c.x + (q.x - c.x) * k, c.y + (q.y - c.y) * k
            rows.append(row)
        fr = K.pose_frames(body, (side + "UpperLeg", side + "LowerLeg"))
        K.push_out_body(rows, fr, K.w_leg(side), lambda q, c=c: Vector((q.x - c.x, q.y - c.y, 0)).normalized(), reach=0.10, tol=0.004)
        pcs.append(Piece("fur_" + side, "L7_Buty", "fur", "fur", K.w_leg(side), rows=rows, closed=True, uvmode="norm", share="fur",
                         inside=c - Z * 1.2, caps=(None, None)))
        for i in range(10):  # locks over the lower rim
            a = 2 * math.pi * (i + r.uniform(-0.2, 0.2)) / 10
            d = Vector((math.cos(a), math.sin(a), 0))
            t = d.cross(Z)
            q = c + d * 0.395 - Z * r.uniform(1.30, 1.40)
            L = r.uniform(0.15, 0.24)
            w = r.uniform(0.045, 0.065)
            rows = [[q - t * w, q + t * w], [q + d * 0.035 - Z * L * 0.55 - t * w * 0.7, q + d * 0.035 - Z * L * 0.55 + t * w * 0.7]]
            pcs.append(Piece(f"lock_{side}_{i}", "L7_Buty", "fur", "fur", LL, rows=rows[::-1], closed=False, uvmode="norm", share="fur",
                             caps=(q + d * 0.02 - Z * L, None), inside=c + Z * q.z))
        for k, (z, dz) in enumerate(((-1.56, 0.07), (-1.56, -0.07), (-1.76, 0.05))):
            m = 10
            ring = [c + Vector((math.cos(2 * math.pi * q / m) * 0.306, 0.012 + math.sin(2 * math.pi * q / m) * 0.320, z + dz * math.cos(
                2 * math.pi * q / m + 0.6 * sx))) for q in range(m)]
            pcs.append(Piece(f"boot_thong_{side}_{k}", "L7_Buty", "leather", "strap", LL, rows=G.tube_rows(ring, 0.022, 3), closed=True,
                             uvmode="norm", share="strap_tube", inside=c + Z * z))
    return pcs


# the skin's radius round the head's axis at the brow (all four women's faces, within 0.002): azimuth from the front
SKIN_AZ = (0, 20, 40, 60, 80, 100, 140, 180)
SKIN_R = {0.15: (0.493, 0.499, 0.515, 0.508, 0.504, 0.516, 0.573, 0.590), 0.22: (0.474, 0.487, 0.506, 0.498, 0.497, 0.510, 0.567, 0.584),
          0.30: (0.439, 0.448, 0.465, 0.474, 0.474, 0.488, 0.545, 0.560), 0.38: (0.388, 0.398, 0.419, 0.429, 0.431, 0.445, 0.501, 0.516)}
HEAD_AT = 2.5371


def circlet():
    """A bronze band low on the brow, a peak with an amber drop; over the ears it runs into the hair, close to the skin."""
    def r_at(az, z):
        zs = sorted(SKIN_R)
        return interp(z, zs, [interp(abs(az), SKIN_AZ, SKIN_R[q]) for q in zs])
    az = [-180, -145, -110, -80, -58, -40, -26, -13, 0, 13, 26, 40, 58, 80, 110, 145, 180]
    lo = [0.200, 0.205, 0.220, 0.238, 0.246, 0.250, 0.252, 0.246, 0.225]
    hi = [0.250, 0.255, 0.275, 0.305, 0.318, 0.322, 0.330, 0.352, 0.392]
    lo, hi = lo + lo[-2::-1], hi + hi[-2::-1]

    def pt(a, z, o):
        q = math.radians(a)
        rr = r_at(a, z) + o
        return Vector((math.sin(q) * rr, -math.cos(q) * rr, HEAD_AT + z))
    rows = []
    for f, o in ((0.0, 0.004), (0.10, 0.026), (0.90, 0.026), (1.0, 0.004)):
        rows.append([pt(a, lerp(l_, h_, f), o + (0.006 if abs(a) < 30 else 0.0)) for a, l_, h_ in zip(az, lo, hi)])
    pcs = [Piece("circlet", "L8_Opaska", "gold", "circlet", "Head", rows=rows, closed=False, inside=Vector((0, 0, HEAD_AT + 0.2)))]
    c = pt(0, 0.300, 0.030)
    n = Vector((0, -1, 0.42)).normalized()
    pcs.append(Piece("circlet_set", "L8_Opaska", "gold", "brass", "Head", closed=True, uvmode="norm", share="brass",
                     rows=G.lathe(c, n, [(0.062, -0.02), (0.060, 0.012), (0.046, 0.018)], 8, squash=1.25)))
    pcs.append(Piece("circlet_stone", "L8_Opaska", "amber", "amber", "Head", closed=True, uvmode="norm", share="amber",
                     rows=G.lathe(c, n, [(0.047, 0.012), (0.034, 0.036)], 8, squash=1.25), caps=(None, c + n * 0.046)))
    for sg in (-1, 1):
        c = pt(sg * 46, 0.285, 0.026)
        n = Vector((c.x, c.y, 0)).normalized()
        pcs.append(Piece(f"circlet_side_{sg}", "L8_Opaska", "amber", "amber", "Head", closed=True, uvmode="norm", share="amber",
                         rows=G.lathe(c, n, [(0.028, -0.01), (0.020, 0.018)], 6), caps=(None, c + n * 0.024)))
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# styles


def engrave_twist(cv):
    tw = np.sin(2 * math.pi * (cv.sv / 0.075 + cv.U * 2))
    cv.mul(0.80 + 0.32 * tw)
    cv.hgt = cv.hgt + 0.5 * tw


def engrave_brooch(cv):
    n = 8
    fr = np.abs(((cv.U * n) % 1.0) - 0.5) * 2
    m = (cv.V > 0.42) & (cv.V < 0.80)
    S.tint(cv, m * np.exp(-((fr - 0.55 - 0.35 * np.sin(cv.V * 14)) / 0.16) ** 2) * 0.85, Q.PIT)
    for v in (0.40, 0.82):
        S.tint(cv, np.exp(-((cv.V - v) / 0.02) ** 2) * 0.8, Q.PIT)


def bronze(seed, engrave=None, col=BRONZE, rim=0.0, recess=0.5):
    f = S.old_gold(rim, 0.0, seed, 8, 0, recess=recess, engrave=engrave, col=col)

    def g(cv):
        gold = S.GOLD, S.GOLD_L, S.GOLD_D
        S.GOLD, S.GOLD_L, S.GOLD_D = BRONZE, BRONZE_L, BRONZE_D
        f(cv)
        S.GOLD, S.GOLD_L, S.GOLD_D = gold
    return g


def styles():
    wool = dict(weave=0.045, weave_period=0.030, diag=True, slub=0.06, mottle=0.07, relief=0.6, ridge=0.25, edge_light=0.03)
    raw = dict(col=BRONZE, weave=0.0, mottle=0.0, edge_light=0.0, fold_amount=0.0)
    linen = dict(weave=0.0, slub=0.08, mottle=0.07, relief=0.4, ridge=0.35, edge_light=0.05)
    cap = R.lay_highlight_cap(0.84)
    st = {}
    for nm, sd in (("front", 5), ("back", 6)):
        st["tunic_" + nm] = dict(wool, col=BLUE, fold_amount=0.55, layers=[
            T.lay_uneven(BLUE_D, 0.34, 0.45), R.lay_linen_folds(0.34, 0.08), R.lay_sewn_seams((-0.5, 0.5), 0.70, 1.05),
            R.lay_creases(8, 0.4, sd, 0.15),
            Q.lay_braid("bottom", 0.150, 0.035, BLUE_D, STRANDS, "#C9A066", 0.21, 0.019, 0.27),
            R.lay_band("edges", 0.040, "#3A2A20", "#C9A066", motif="dots", motif_col="#C9A066", spacing=0.05, lines=1, motif_size=0.2),
            S.lay_vine((-0.24, 0.24), 0.24, "#9DB2C4", 0.55), T.lay_mud(0.24, 0.40, sd), R.lay_hem_wear(0.3, 0.10, 7), cap])
    st["sleeve"] = dict(wool, col=BLUE, fold_amount=0.6, layers=[
        T.lay_uneven(BLUE_D, 0.26, 0.5), R.lay_linen_folds(0.26, 0.09), R.lay_creases(6, 0.4, 11, 0.16),
        Q.lay_braid("bottom", 0.105, 0.100, BLUE_D, STRANDS, "#C9A066", 0.17, 0.015, 0.27), cap])
    st["lining"] = dict(col="#3F4C58", weave=0.03, mottle=0.09, fold_amount=0.25, edge_light=0.0)
    st["cloak"] = dict(wool, col=CLOAK, weave=0.0, slub=0.03, mottle=0.05, fold_amount=0.70, ridge=0.45, layers=[
        T.lay_uneven(CLOAK_D, 0.18, 0.7), Q.lay_twill(), T.lay_mud(0.10, 0.25, 9), Q.lay_salt(0.40),
        Q.lay_braid("mid", 0.165, 0.0, "#1C2536", ("#A06A33", "#C39A66", "#7E4A28"), "#A8733A", 0.27, 0.021, 0.30),
        R.lay_band("edges", 0.050, "#2A1D16", "#C98A3E", motif="dots", motif_col="#C98A3E", spacing=0.06, lines=2, motif_size=0.2),
        Q.lay_braid("bottom", 0.215, 0.030, "#1C2536", ("#A06A33", "#C39A66", "#7E4A28"), "#A8733A", 0.33, 0.025, 0.30), cap])
    st["cloak_in"] = dict(col="#5A3A2C", weave=0.05, mottle=0.12, fold_amount=0.3, edge_light=0.0)
    for k, a in enumerate("abc"):
        st["prim_" + a] = dict(raw, density=1.5, layers=[Q.raven(21 + k, col="#191E28", splits=4, sheen="#3B4C66", gloss="#353349", rim="#B4C8E0", rim_k=0.90, tip_k=2.6, side_k=0.75)])
    for k, a in enumerate("ab"):
        st["sec_" + a] = dict(raw, density=1.4, layers=[Q.raven(31 + k, col="#1D222D", splits=2, sheen="#364459", gloss="#333145", rim="#A9BCD4", rim_k=0.90, tip_k=1.9, side_k=0.50)])
    st["down"] = dict(raw, density=1.4, layers=[Q.down(4, 0.17)])
    st["loose_a"] = dict(raw, density=1.2, layers=[Q.raven(51, col="#2E2F33", sheen="#4A4D54", rim="#9A9994", gloss="#403C40", splits=2)])
    st["loose_b"] = dict(raw, density=1.2, layers=[Q.raven(52, col="#5B5751", sheen="#77726A", rim="#B0A797", gloss="#625B55", splits=2)])
    st["less_b"] = dict(raw, density=1.4, layers=[Q.raven(42, col="#23262F", rim="#B4C2D6", splits=1, root=0.7, rim_k=0.95, tip_k=2.1)])
    st["less_a"] = dict(raw, density=1.4, layers=[Q.raven(41, col="#1D2029", rim="#B4C2D6", splits=1, root=0.7, rim_k=0.95, tip_k=2.1)])

    st["less_f"] = dict(raw, density=1.4, layers=[Q.raven(43, col="#262D3A", rim="#8FA0B6", splits=1, root=0.7, rim_k=0.70, side_k=0.45)])

    def knot(cv):
        bronze(9)(cv)
        cv.img *= 0.9
        Q.braid(cv, cv.sv, cv.su, cv.W * 0.36, cv.H / max(4, round(cv.H / 0.30)), ("#9C6733", "#7C4F27", "#B07A41"), Q.PIT, 0.026)
    st["bone_band"] = dict(raw, density=1.3, layers=[knot])
    st["brooch"] = dict(raw, density=1.4, layers=[bronze(11, engrave_brooch)])
    st["amber"] = dict(raw, density=1.2, layers=[Q.amber])
    for k in range(len(TIERS)):
        st[f"scales_{k}"] = dict(raw, density=1.1, layers=[Q.lay_scales(3 if k < 4 else 2, 0.122, seed=4 + k), Q.lay_sides()])
    st["yoke"] = dict(kind="leather", col=LEATHER, layers=[Q.leather_plates((0.075,)), Q.lay_tooled(0.415), Q.lay_braid(
        "bottom", 0.10, 0.145, "#3A2417", ("#7E5534", "#94683F", "#6A4429"), "#3A2417", 0.26, 0.017, 0.30), R.lay_wear_spots([(0.3, 0.6, 0.2), (-0.4, 0.4, 0.2)], 0.14)])
    st["bracer"] = dict(kind="leather", col=LEATHER, layers=[
        Q.lay_braid("bottom", 0.075, 0.03, BRONZE_D, (BRONZE_L, BRONZE, BRONZE_L), BRONZE_L, 0.15, 0.013, 0.27),
        Q.lay_braid("top", 0.075, 0.04, BRONZE_D, (BRONZE_L, BRONZE, BRONZE_L), BRONZE_L, 0.15, 0.013, 0.27),
        lace])
    st["twist"] = dict(raw, layers=[bronze(12, engrave_twist)])
    st["brass"] = dict(raw, layers=[bronze(13)])
    st["shield_rim"] = dict(raw, density=1.6, layers=[bronze(14)])
    st["shield_face"] = dict(raw, density=1.8, layers=[Q.shield_face])
    st["boss"] = dict(raw, density=1.4, layers=[axe_paint])
    st["chain"] = dict(raw, layers=[bronze(15), R.engrave_links("#2A1A0E")])
    st["circlet"] = dict(raw, density=1.6, layers=[bronze(16, rim=0.012), Q.lay_braid(
        "ring", 0.050, 0.0, BRONZE_D, (BRONZE_L, BRONZE, BRONZE_L), BRONZE_L, 0.115, 0.0095, 0.27)])
    st["mail"] = dict(raw, layers=[S.lay_mail(0.050)])
    st["mail_sleeve"] = dict(raw, layers=[S.lay_mail(0.050, seed=5)])
    st["mail_in"] = dict(col="#3A3C40", weave=0.05, mottle=0.1, edge_light=0.0)
    st["axe"] = dict(raw, density=1.2, layers=[axe_paint])
    st["haft"] = dict(col="#6E4C30", weave=0.0, mottle=0.12, layers=[R.lay_wood_grain()])
    st["horn"] = dict(raw, density=1.2, layers=[Q.horn_paint])
    for k in range(3):
        st[f"tablet{k}"] = dict(col="#B08F62", weave=0.0, mottle=0.12, density=1.8, layers=[Q.lay_rune((0, 2, 4)[k], "#7A2F18")])
    st["wood_in"] = dict(col="#7A5C3C", weave=0.0, mottle=0.1)
    st["fur"] = dict(raw, layers=[Q.fur(5, "#2B2522", "#6A5A4A", "#A8987F")])
    # linen, leather
    st["collar"] = dict(linen, col=LINEN, layers=[T.lay_uneven("#87795F", 0.3, 0.2), R.lay_linen_folds(0.12, 0.10)])
    st["under_sleeve"] = dict(linen, col=DARK, density=0.7, layers=[T.lay_uneven(DARK_D, 0.28, 0.3), R.lay_linen_folds(0.16, 0.10), cap])
    st["trousers"] = dict(linen, col=DARK, density=0.6, layers=[T.lay_uneven(DARK_D, 0.35, 0.3), R.lay_linen_folds(0.2, 0.08)])
    st["belt"] = dict(kind="leather", col="#4A2F1E", stitch_rows=[0.030, 0.135], layers=[Q.leather_plates((0.0825,))])
    st["strap"] = dict(kind="leather", col=LEATHER_L)
    st["thong"] = dict(kind="leather", col=LEATHER_L)
    st["pouch"] = dict(kind="leather", col=LEATHER)
    st["flap"] = dict(kind="leather", col="#6B4630", layers=[Q.leather_plates(())])
    st["boot"] = dict(kind="leather", col="#4A3324", layers=[R.lay_dust(0.35, 0.25, 7)])
    st["boot_foot"] = dict(kind="leather", col="#4A3324", layers=[R.lay_dust(0.12, 0.3, 7)])
    return st


def lace(cv):
    """A bracer's lacing: crossed thongs over a dark slit, twice round the arm."""
    def draw(d):
        for u in (0.25, 0.75):
            x = u * cv.w
            for k in range(5):
                a, b = cv.px(0, 0.15 + 0.052 * k)[1], cv.px(0, 0.15 + 0.052 * (k + 1))[1]
                e = 0.034 * cv.ppu
                w = max(1, int(0.013 * cv.ppu))
                d.line((x - e, a, x + e, b), fill=P.rgb8(P.hexf("#B08A5E")), width=w)
                d.line((x + e, a, x - e, b), fill=P.rgb8(P.hexf("#94704A")), width=w)
                for q in (x - e, x + e):
                    d.ellipse((q - w, a - w, q + w, a + w), fill=(30, 20, 14))
    cv.overlay(draw, relief=0.5)


def axe_paint(cv):
    P.base(cv, "#5E656E", weave=0.0, mottle=0.12)
    n = P.value_noise(cv.h, cv.w, max(3, cv.ppu * 0.05), cv.rng)
    S.tint(cv, np.clip(n * 0.8, 0, 1) * 0.5, "#3B3A3C")
    S.tint(cv, np.clip(-n * 0.8, 0, 1) * 0.30, "#98A0A8")


# ---------------------------------------------------------------------------------------------------------------
# assembly


LAYER_NAMES = {
    "L1_Spodnia": "lniany kolnierzyk, ciemne rekawy i spodnie",
    "L2_Tunika": "welniana tunika do kolan w stonowanym blekicie, rekawy, tkana krajka z plecionka",
    "L3_Kolczuga": "kolczuga do pol uda rozcieta z przodu i z tylu, krotkie rekawy kolczugi",
    "L4_Zbroja": "luskowy gorset ze stali i brazu, skorzany karczek z nitami, karwasze, brazowe obrecze",
    "L5_Plaszcz": "plaszcz z plecionka i dwa krucze skrzydla w brazowej oprawie, brosze z bursztynem",
    "L6_Pas": "pas z klamra-tarcza (rdzawa czerwien), toporek, rog do picia, tabliczki runiczne, sakiewka, lancuszki z bursztynem na piersi",
    "L7_Buty": "wysokie buty z futrem i rzemieniami",
    "L8_Opaska": "brazowa opaska z bursztynem na czole (sztywna, na glowie)",
}
MASK_R, MASK_G = ("tunic_", "sleeve_"), ("cloak",)
FAMS = ("prim", "sec", "less", "shoulder", "front", "loose")


def outfit(body):
    R.SK_A = [0.670, 0.715, 0.765, 0.825, 0.880, 0.925, 0.955]
    lo = [p for p in S.under(body) if not p.name.startswith("hand_wrap")]
    for p in lo:
        if p.name.startswith("trousers"):  # the top ends under the mail, outside the hips in every pose
            for q in p.rows[-1]:
                q.z -= 0.07
            p.measure()
    tn, skirts = tunic(body)
    ml = mail(body, skirts)
    ar = corset(body)
    arms = back_of_arms(body)
    cl = cloak(body, arms)
    wg = wings(body, cl, arms)
    shell = [p for p in ml if p.name.startswith("mail_skirt")] + [ar[0]]
    it = belt_and_things(shell, ar)
    return lo + tn + ml + ar + [cl] + wg + it + boots(body) + circlet()


def dye_mask(pcs, path):
    """R = the tunic's blue wool (the main cloth), G = the cloak's wool."""
    m = np.zeros((ATLAS, ATLAS, 3), np.uint8)
    for p in pcs:
        for ch, keys in ((0, MASK_R), (1, MASK_G)):
            if p.name.startswith(keys) and p.rect is not None:
                x, y, w, h = [int(v) for v in p.rect]
                m[max(0, y - 2):y + h + 2, max(0, x - 2):x + w + 2, ch] = 255
    Image.fromarray(m, "RGB").save(path)


def build(variant, templates, out, args):
    global VARIANT
    VARIANT = variant
    lclib.clear()
    body = cialo_b.build(templates)
    pcs = outfit(body)
    sty = styles()
    K.CFG.update({"bg": CLOAK_D, "glow": [], "close_tgt": Vector((0, -0.1, 1.40)), "close_dist": 8.6,
                  "shadow_prefixes": ("festoon_bead", "stone_chest"), "shadow_rims": (), "receivers": ("L4_Zbroja",),
                  "title_roblox": f"{TITLE} {variant} - tylko mapy Roblox (kolor, normal, MR)"})
    for p in pcs:
        p.dens = sty[p.style].get("density", 1.0)
        if p.kind == "grid" and p.uvmode == "norm" and p.H > 4 * p.W and p.slot not in ("feather", "gold", "horn"):
            p.dens *= 0.4
        if p.style in ("chain", "thong", "strap"):
            p.dens = 0.5
    density = G.pack(pcs, ATLAS, mode="guillotine")
    linings = {p.share: p.rect_in for p in pcs if p.share and p.rect_in is not None}
    for p in pcs:
        if p.share and p.double and p.rect_in is None:
            p.rect_in = linings[p.share]
    albedo, height = K.paint_atlas(pcs, sty, density)
    layers = {}
    for p in pcs:
        layers.setdefault(p.layer, []).append(p)
    os.makedirs(out, exist_ok=True)

    def path(s):
        return os.path.join(out, f"{variant}_{s}")
    dye_mask(pcs, path("maska.png"))
    Image.fromarray((np.clip(K.normal_map(height), 0, 1) * 255).astype(np.uint8), "RGB").save(path("normal.png"))
    nrm = bpy.data.images.load(path("normal.png"))
    nrm.colorspace_settings.name = "Non-Color"
    atlas = K.to_image(f"tz_{variant}_albedo", albedo)
    ao_img = bpy.data.images.new("tz_ao", ATLAS, ATLAS, alpha=False)
    ao_img.colorspace_settings.name = "Non-Color"
    mr_img = bpy.data.images.new("tz_mr", K.PROP_SIZE, K.PROP_SIZE, alpha=False)
    em_img = bpy.data.images.new("tz_em", K.PROP_SIZE, K.PROP_SIZE, alpha=False)
    mats = K.make_layer_materials(sorted(layers), atlas, mr_img, em_img, ao_img, nrm)
    objs, tris = [], {}
    for lname in sorted(layers):
        mats[lname].name = "Tarczowniczka_" + lname
        ob, t = G.make_object(lname, layers[lname], ATLAS, K.SLOTS, [mats[lname]], body.arm)
        T.split_quads(ob, [(p.name, (len(p.rows), len(p.rows[0]))) for p in layers[lname]
                           if p.name.startswith(("tunic_", "mail_skirt", "cloak"))])
        objs.append(ob)
        tris[lname] = t
    total = sum(tris.values())
    print(f"[{variant}] triangles {tris} total {total}, density {density:.1f} px/stud")
    fam = {}
    for p in layers["L5_Plaszcz"]:
        k = next((f for f in FAMS if p.name.startswith(f)), p.name.split("_")[0])
        v, f, _, _ = G.build_piece(p, ATLAS, {s: 0 for s in K.SLOTS})
        fam[k] = fam.get(k, 0) + sum(len(q) - 2 for q in f)
    print("  L5:", fam)
    mr, _ = K.property_maps(pcs, objs)
    Image.fromarray((mr * 255).astype(np.uint8), "RGB").save(path("mr.png"))
    mr2 = bpy.data.images.load(path("mr.png"))
    mr2.colorspace_settings.name = "Non-Color"
    clip = clip_k = cape = {}
    if not args.shots or args.check:
        clip = K.check_clipping(body, objs)
    K.bake_ao(objs, ao_img, 8 if args.fast else 32)
    final = S.shaded(pcs, albedo, K.read_image(ao_img)[..., 0])
    final = final * (1 - K.contact_shadows(pcs, objs, density))[..., None]
    Image.fromarray((np.clip(final, 0, 1) * 255).astype(np.uint8), "RGB").save(path("atlas.png"))
    atlas2 = bpy.data.images.load(path("atlas.png"))
    for m in mats.values():
        nt = m.node_tree
        for n in list(nt.nodes):
            if n.type == "TEX_IMAGE":
                if n.image is atlas:
                    n.image = atlas2
                elif n.image is mr_img:
                    n.image = mr2
                elif n.image in (ao_img, em_img):
                    nt.nodes.remove(n)
        nt.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 0.0
    if not args.shots:
        bpy.ops.object.select_all(action="DESELECT")
        for ob in [o for n, o in body.parts.items() if n != "Head"] + objs + [body.arm]:
            ob.select_set(True)  # without the template head: the repo is public
        bpy.ops.export_scene.gltf(filepath=path(ID + ".glb"), export_format="GLB", use_selection=True, export_animations=False)
    if not args.male:
        Q.to_woman(body, objs)
        if not args.shots or args.check:
            print("woman:")
            clip_k = K.check_clipping(body, objs)
            cape = Q.through_cloak(body, objs)
            print("  CLOAK", json.dumps(cape))
        hers = Q.her_head(body, args.hairstyle)
    for m in mats.values():
        one_sided(m)  # Roblox draws one side of a face: the renders do too
    if args.shots:
        T.SHOTS.update({"zfr": ("rest", 0, -0.4, 2.6, 0.1), "zr": ("rest", 165, 1.0, 2.2, 0.2), "zl": ("rest", 195, 1.0, 2.2, 0.2), "zcor": ("rest", -12, 0.75, 2.4, 0.15),
                        "zch": ("rest", -5, 1.25, 0.9, 0.15), "zwalk": ("walk", 180, 0.3, 4.0, 0.3), "zrun": ("run", 180, 0.3, 4.4, 0.3), "zax": ("rest", -38, 0.4, 1.8, 0.16), "zrunq": ("run", 150, 0.3, 4.4, 0.3), "zrunb": ("run", 90, 0.2, 4.4, 0.1), "zhem": ("rest", 185, -0.2, 2.6, 0.2), "zin": ("rest", -8, 1.75, 2.9, 0.40), "ztop": ("rest", 180, 1.0, 3.2, 0.7)})
        T.shots(body, path("dbg.png"), args.shots.split(","))
        if args.cam:
            K.player_render(body, out, f"{variant}_kamera_gracza.png", 180.0, "kamera gracza: zza plecow, 35 st., 35 studow")
        return {}
    rects = {r for p in pcs for r in (p.rect, p.rect_in if p.double else None) if r is not None}
    summ = lambda c: {**{q: sum(v for k, v in c.items() if k[0] == q) for q in ("rest", "walk", "run")},  # noqa: E731
                      "elementy": {f"{a}:{b}>{c_}": v for (a, b, c_), v in sorted(c.items(), key=lambda kv: -kv[1])}}
    res = {
        "rzecz": "postac." + ID, "wersja": variant, "cialo": "postac.cialo_b v3 (rendery: cialo_k k3)",
        "trojkaty_warstwy": tris, "trojkaty_razem": total, "limity": {"stroj": 11700, "warstwa": 4000},
        "w_limicie": total <= 11700 and max(tris.values()) <= 4000, "warstwy": LAYER_NAMES,
        "piora": sum(p.slot == "feather" for p in pcs),
        "tekstury": {"atlas": 1024, "normal": 1024, "mr": K.PROP_SIZE, "maska": 1024, "emisja": "brak",
                     "wykorzystanie_atlasu": round(sum(r[2] * r[3] for r in rects) / ATLAS ** 2, 3)},
        "gestosc_tekseli_px_na_stud": round(density, 1),
        "przebicia": {"metoda": "wierzcholki stroju w czesci ciala glebiej niz 0.012 studa; spoczynek, chod, bieg",
                      "cialo_b": summ(clip), "cialo_k3": summ(clip_k)},
        "przez_plaszcz_k3": {"metoda": "punkty nog, spodnicy i rak za zewnetrzna strona plaszcza i skrzydel (oba kroki), "
                                       "wagi jak w grze: bez kosci Cape", **cape},
    }
    def save():
        with open(path("pomiary.json"), "w", encoding="utf-8") as fh:
            json.dump(res, fh, ensure_ascii=False, indent=2)
    save()
    if args.boards:
        Q.pair_board(body, args.boards, path("para.png"))
        for ob in hers:
            bpy.data.objects.remove(ob, do_unlink=True)
        res["fryzury"] = Q.hair_board(body, objs, path("wlosy.png"))
        body.parts["Head"].hide_render = False
        res["bron_przeciecia"] = T.hair_weapon(body, objs, path("bron.png"))
        body.parts["Head"].hide_render = True
        Q.her_head(body, args.hairstyle)
        for ob in [q for q in bpy.data.objects if q.type in ("LIGHT", "CAMERA")]:
            bpy.data.objects.remove(ob, do_unlink=True)
        save()
    if not args.no_render:
        K.sheet_render(body, out, f"{variant}_widoki.png", TITLES[variant])
        K.closeup_render(out, f"{variant}_zblizenie.png")
        T.closeup_back(out, path("zblizenie.png"))
        K.player_render(body, out, f"{variant}_kamera_gracza.png", 180.0, "kamera gracza: zza plecow, 35 st., 35 studow")
        K.player_render(body, out, f"{variant}_kamera_przod.png", -30.0, "kamera gracza: z przodu, 35 st., 35 studow")
        K.roblox_render(body, out, mats, f"{variant}_roblox_mapy.png")
        for f in os.listdir(out):
            if f.endswith((".t.png", ".tmp.png")) or f == "_t.png":
                os.remove(os.path.join(out, f))
    return res


def one_sided(m):
    nt = m.node_tree
    if any(n.bl_idname == "ShaderNodeNewGeometry" for n in nt.nodes):
        return
    out = nt.nodes["Material Output"]
    geo, clr, mix = (nt.nodes.new(t) for t in ("ShaderNodeNewGeometry", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader"))
    nt.links.new(geo.outputs["Backfacing"], mix.inputs["Fac"])
    nt.links.new(nt.nodes["Principled BSDF"].outputs[0], mix.inputs[1])
    nt.links.new(clr.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--templates", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--variant", default="v4", choices=sorted(TITLES))
    ap.add_argument("--hairstyle", default="hair_k_crown")
    ap.add_argument("--no-render", action="store_true")
    ap.add_argument("--fast", action="store_true")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--male", action="store_true", help="the shots on body B itself")
    ap.add_argument("--boards", help="the Northern Mercenary's GLB: the pair, the hairstyles, the weapon")
    ap.add_argument("--shots")
    ap.add_argument("--cam", action="store_true", help="with --shots: the player's camera too")
    args = ap.parse_args()
    build(args.variant, args.templates.rstrip("/") + "/", args.out, args)


if __name__ == "__main__":
    main()
