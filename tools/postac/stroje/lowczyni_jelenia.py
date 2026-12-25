"""Outfit "Lowczyni Jelenia" (postac.lowczyni_jelenia): the Stag Huntress, a woman's skin for the Hunter. A huntress of the old
forest rite, who asks the stag's leave before she draws. Modelled and skinned on body B v3 (cialo_b.py), judged and rendered on
the woman's figure (cialo_k.Warp "k3"); roblox_k.py cuts her layers from this GLB.

Signature (from the player's camera, behind and above): a pair of slender pale antlers bound with red thread over a wreath of
bark and rowan; under them a short mantle of a fawn's spotted hide that ends in the pale rump patch and the little tail.

Layers (one 1024 atlas):
  L1_Spodnia   linen shirt and sleeves, trousers
  L2_Kaftan    the laced, tooled leather jerkin and its scalloped tabs
  L3_Spodnica  the riding skirt, two halves split in front and behind, a woven border
  L4_Skora     the fawn hide mantle, its woven tape, winter-fur collar, tail, bone toggles
  L5_Pas       the woven belt with an antler disc, the antler knife, herb pouch, rowan, the necklace
  L6_Buty      tall soft boots with turned cuffs, bound crosswise with red thongs
  L7_Rece      the bow arm's long bracer, the draw hand's half glove
  L8_Wieniec   the wreath and the antlers (Head only: rigid)

Versions (the code is the last one's; v1a / v1b by --variant):
  v1a  the antlers on the wreath
  v1b  the antlers on a carved yoke over the shoulders, only the wreath on the head
  v2   v1a finished
  v3   the polish after the critic: a straight peplum over the seat, the skirt lapped behind, the front halves close to the thighs

CLI: /tmp/bpyenv/bin/python -I tools/postac/stroje/lowczyni_jelenia.py --templates DIR --out DIR --variant v3
     [--shots front,back,...] quick views only  [--cam] [--layers] [--only widoki,...] [--no-render] [--hair hair_k_crown]
     GLOWA_LIB = a folder with scipy
"""

import json
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), "layered"))
if os.environ.get("GLOWA_LIB"):
    sys.path.append(os.environ["GLOWA_LIB"])

import bpy  # noqa: E402,I001
from mathutils import Matrix, Vector  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402

import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402

import cialo_b  # noqa: E402
import lclib  # noqa: E402
import uczen_akademii as U  # noqa: E402
import wedrowiec as W  # noqa: E402
import wilcza_skora as WL  # noqa: E402  the tufts, the wool sleeves
import wladca_nocy as M  # noqa: E402
import wladca_nocy_kit as Q  # noqa: E402
import zimowe_swieto as ZS  # noqa: E402
import lowczyni_jelenia_kit as KJ  # noqa: E402
import lowczyni_jelenia_paint as T  # noqa: E402
from uczen_akademii import G, K, P, Piece, X, Y, Z, interp, lerp, ss, torso_w  # noqa: E402
from wladca_nocy_kit import strip, stud, tube  # noqa: E402

ATLAS = K.ATLAS
VARIANT = "v3"
dye = None  # a grey used in place of the skirt's wool when the dye mask is painted

for _s, _q in (("linen", (0.92, 0.0, 0.0, 0.0)), ("fur", (0.95, 0.0, 0.0, 0.0)), ("leather", (0.66, 0.0, 0.0, 0.0)), ("bone", (0.55, 0.0, 0.0, 0.0)),
               ("wood", (0.85, 0.0, 0.0, 0.0)), ("berry", (0.32, 0.0, 0.0, 0.0))):
    if _s not in K.SLOTS:
        K.SLOTS.append(_s)
    K.SLOT_PROPS[_s] = _q

ALL = ("rest", "walk", "run", "run2")
LEGS = ("LeftUpperLeg", "RightUpperLeg", "LeftLowerLeg", "RightLowerLeg")
FIX = U.w_fixed


def set_pose(body, name):
    """The kit's poses, "run2" (the other half of the stride) and "sit" (the saddle)."""
    K_POSE(body, "rest" if name == "draw" else "run" if name == "run2" else name)
    if name == "draw":  # the bow arm stretched, the other at the string (KJ.weapon_board)
        arm = body.arm
        for bone, axis, deg in (("LeftUpperArm", X, -88), ("RightUpperArm", X, -80), ("RightLowerArm", Z, 60)):
            m = arm.data.bones[bone].matrix_local.to_3x3().inverted()
            arm.pose.bones[bone].matrix_basis = Matrix.Rotation(math.radians(deg), 4, (m @ axis).normalized())
        bpy.context.view_layer.update()
    if name == "run2":
        pb = body.arm.pose.bones
        for limb in ("UpperLeg", "LowerLeg", "UpperArm", "LowerArm"):
            a, b = pb["Left" + limb], pb["Right" + limb]
            a.matrix_basis, b.matrix_basis = b.matrix_basis.copy(), a.matrix_basis.copy()
        bpy.context.view_layer.update()


K_POSE = WL._kit_pose
K.set_pose = set_pose


def pal():
    return {"main": dye or T.WOOL, "main_d": T.WOOL_D, "main_l": T.WOOL_L, "thread": T.CREAM, "acc": T.ROWAN, "acc_d": T.ROWAN_D, "acc_l": T.ROWAN_L}


U.pal = W.pal = pal


def yoke():
    return VARIANT == "v1b"


def rad(q):
    return Vector((q.x, q.y, 0)).normalized()


def rim(thick, style):
    return {"thick": thick, "rim_only": True, "style": style}


def lined(thick, style, slot="linen", density=0.35):
    return {"thick": thick, "style": style, "slot": slot, "density": density}


def fit(body, p, parts, out_dir, reach, tol, poses=ALL):
    wt = p.weights if callable(p.weights) else FIX({p.weights: 1.0})
    print(f"  {p.name}: points moved", K.push_out_body(p.rows, K.pose_frames(body, parts, poses), wt, out_dir, reach=reach, tol=tol), flush=True)


# ---------------------------------------------------------------------------------------------------------------
# L1 the shirt, the trousers


def under():
    pcs = []
    for p in U.shirt():
        if p.name == "shirt_torso":
            p.style = "shirt"
            for q in p.rows[0] + p.rows[1]:  # well inside the jerkin and the belt
                q.x, q.y = q.x * 0.95, q.y * 0.95
            pcs.append(p)
    for side, sx in (("Left", 1.0), ("Right", -1.0)):
        # full linen sleeves, gathered at the shoulder and into the bracers, sagging a little over the elbow
        prof = [(0.28, 0.190, 0.212), (0.40, 0.205, 0.228), (0.52, 0.222, 0.248), (0.64, 0.236, 0.264), (0.78, 0.246, 0.270), (0.98, 0.240, 0.256), (1.18, 0.236, 0.250), (1.32, 0.238, 0.246)]
        if sx > 0:  # through the bracer to the wrist: with the arm forward the skin showed between it and the hand
            prof[0], prof[1] = (-0.015, 0.168, 0.200), (0.14, 0.186, 0.217)
        c = [Vector((sx * (0.957 - 0.55 * max(0, z - 1.37)), 0, z)) for z, _, _ in prof]
        rows, amps = [G.ring(cc, min(a, 0.262), b, 2.1, 14) for cc, (z, a, b) in zip(c, prof)], [0.0, 0.002, 0.004, 0.010, 0.018, 0.014, 0.012, 0.006]
        for z, inner in ((1.43, 0.80), (1.53, 0.79), (1.60, 0.75), (1.645, 0.71)):
            e = math.sqrt(max(0.0, 1.0 - ((z - 1.36) / 0.33) ** 2))
            outer = 0.87 + 0.29 * e
            cc = Vector((sx * (outer + inner) / 2, 0.0, z))
            rows.append(G.ring(cc, (outer - inner) / 2, 0.255 * e, 2.1, 14))
            c.append(cc)
            amps.append(0.0)
        rows, F = U.fold_rows(rows, c, amps, 6, phase=sx * 1.3)

        def cap(q, arm=K.w_arm(side)):  # the shoulder's top stays with the body: with the arm raised it came out through the mantle's back
            k = 0.85 * ss(1.40, 1.60, q.z)
            w = {b: v * (1 - k) for b, v in arm(q).items()}
            w["UpperTorso"] = w.get("UpperTorso", 0.0) + k
            return w
        pcs.append(Piece("sleeve_" + side, "L1_Spodnia", "linen", "sleeve", cap, rows=rows, closed=True, fold=F, caps=(None, Vector((sx * 0.84, 0, 1.685)))))
    for p in M.legs():
        if p.name == "trousers_Left":  # down into the boots, with rings at the knee: bent it must not bare the shin
            p.rows = [G.ring(Vector((0.34, 0.012, z)), a, b, 2.1, 12) for z, a, b in ((-1.46, 0.262, 0.270), (-1.22, 0.290, 0.304), (-1.10, 0.300, 0.324), (-1.00, 0.304, 0.330), (-0.88, 0.308, 0.322),
                                                                                       (-0.52, 0.322, 0.324), (-0.30, 0.330, 0.330), (-0.10, 0.285, 0.290))]
            def knee(q, up=p.weights):  # a short bend: the thigh's cloth stays with the thigh down to the knee
                w, lo = up(Vector((q.x, q.y, max(q.z, -0.8)))), ss(-0.94, -1.12, q.z)
                w = {b: v * (1 - lo) for b, v in w.items()}
                w["LeftLowerLeg"] = w.get("LeftLowerLeg", 0.0) + lo
                return w
            p.weights = knee
        else:  # over the belly's front, seen between the skirt's halves
            for row in p.rows:
                for q in row:
                    if q.z > -0.2:
                        q.y *= 1.075

            def seat_w(q):
                k = 0.85 * ss(-0.10, -0.36, q.z)
                left = ss(-0.15, 0.15, q.x)
                w = {"LowerTorso": 1 - k, "LeftUpperLeg": k * left, "RightUpperLeg": k * (1 - left)}
                return {b: v for b, v in w.items() if v > 1e-4}
            p.weights = seat_w
        p.layer, p.style = "L1_Spodnia", "trousers" if p.name != "trousers_seat" else "seat"
        pcs.append(p)
        if p.name == "trousers_Left":
            pcs.append(M.mirror(p))
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# L2 the jerkin

JP = [(0.34, 0.706, 0.446, 0.00, 2.4, 1.4), (0.48, 0.680, 0.434, 0.00, 2.4, 1.6), (0.64, 0.674, 0.430, 0.00, 2.4, 2.4), (0.82, 0.722, 0.446, -0.008, 2.4, 3.4),
      (1.00, 0.800, 0.468, -0.016, 2.45, 4.4), (1.18, 0.868, 0.480, -0.020, 2.5, 5.4), (1.34, 0.900, 0.472, -0.015, 2.5, 8.0), (1.50, 0.888, 0.450, -0.01, 2.5, 14.0),
      (1.64, 0.812, 0.410, 0.0, 2.4, 23.0), (1.75, 0.650, 0.356, 0.01, 2.3, 32.0)]


def on_jerkin(t, z, out=0.0):
    zs = [q[0] for q in JP]
    a, b, cy, n = (interp(z, zs, [q[k] for q in JP]) for k in (1, 2, 3, 4))
    x, y = G.se(math.radians(t), a + out, b + out, n)
    return Vector((x, y + cy, z))


def jerkin(body):
    L, C = "L2_Kaftan", 29
    rows = [G.ring(Vector((0, cy, z)), a, b, n, C, -90 + g, 270 - g) for z, a, b, cy, n, g in JP]
    p = Piece("jerkin", L, "leather", "jerkin", torso_w, rows=rows, closed=False, inside=Vector((0, 0, 1.1)), double=rim(0.030, "jerkin"))
    pcs = [p]
    # the lacing: a red thong criss-crossed over the linen
    zs = [0.52, 0.68, 0.84, 1.00, 1.16, 1.32]

    def eye(s, z):
        g = interp(z, [q[0] for q in JP], [q[5] for q in JP])
        return on_jerkin(-90 + s * (g + 4.5), z, 0.018)
    for k, (z0, z1) in enumerate(zip(zs, zs[1:])):
        for s in (-1, 1):
            a, b = eye(s, z0), eye(-s, z1)
            pcs.append(tube([a, (a + b) / 2 - Y * (0.018 + 0.010 * (s > 0)), b], 0.017, 3, f"lace_{k}{'ab'[s > 0]}", L, "linen", "thong", torso_w, share="lace", ends=False, inside=(a + b) / 2 + Y * 0.004))
    for s in (-1, 1):  # the thong's ends hang from the top cross
        a = eye(s, zs[-1])
        e = a + Vector((-s * 0.02, -0.035, -0.26 - 0.05 * s))
        pcs.append(tube([a, a + Vector((0, -0.045, -0.08)), e], 0.015, 3, f"lace_end_{'ab'[s > 0]}", L, "linen", "thong", torso_w, share="lace", inside=a.lerp(e, 0.5)))
    # the tabs: scallops in front and at the sides; behind one straight piece with a shallow V, well over the seat
    rows, C2 = [], 49
    for v in (0.0, 0.14, 0.45, 0.78, 1.0):
        row = []
        for i in range(C2):
            u = i / (C2 - 1)
            t = -90 + 3 + 354 * u
            q = abs(2 * ((u * 8) % 1.0) - 1) if 0 < i < C2 - 1 else 1.0
            d = abs(t - 90)
            seat = 1 - ss(48, 88, d)
            q = lerp(q, 0.45, seat)
            hem = lerp(-0.12 + 0.13 * q ** 2.2 - 0.05 * max(0.0, math.sin(math.radians(t))), -0.345 + 0.0013 * d, seat)
            z = lerp(hem, 0.44, v)
            o = skirt_pt(t, z, 0.040 + 0.014 * (1 - q) - 0.012 * v - 0.016 * abs(math.cos(math.radians(t))) ** 3)
            row.append(o)
        rows.append(row)
    p = Piece("tabs", L, "leather", "tabs", skirt_w, rows=rows, closed=False, inside=Vector((0, 0, 0)), double=rim(0.024, "tabs"))
    pcs.append(p)
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# L3 the riding skirt

TZ = [-1.30, -0.86, -0.56, -0.26, 0.02, 0.24, 0.44]
TA = [0.975, 0.875, 0.812, 0.752, 0.714, 0.704, 0.700]
TB = [0.770, 0.715, 0.680, 0.636, 0.574, 0.512, 0.462]
TF = [0.470, 0.465, 0.470, 0.490, 0.520, 0.505, 0.462]  # in front: close to the thighs, or the halves stand out in the saddle


def skirt_pt(t, z, out=0.0):
    b = lerp(interp(z, TZ, TB), interp(z, TZ, TF), ss(0.0, -0.75, math.sin(math.radians(t))))
    x, y = G.se(math.radians(t), interp(z, TZ, TA) + out, b + out, 2.35)
    return Vector((x, y + 0.02 * ss(0.2, -0.8, z), z))


def skirt_w(p):
    """Down from the hips the cloth goes with the thigh of its side: cut apart in front, behind (the halves lapped) as one cloth."""
    up, free = ss(0.32, 0.62, p.z), ss(0.26, -0.34, p.z)
    k = (1 - up) * free
    leg = k * lerp(0.96, lerp(0.55, 0.86, ss(-0.34, -0.60, p.z)), ss(0.0, 0.45, p.y))  # over the seat more with the hips
    left = ss(-0.30, 0.30, p.x) if p.y > 0 else ss(-0.10, 0.10, p.x) if p.z > -0.16 else float(p.x > 0)
    w = {"UpperTorso": up, "LowerTorso": 1 - up - leg, "LeftUpperLeg": leg * left, "RightUpperLeg": leg * (1 - left)}
    return {b: v for b, v in w.items() if v > 1e-4}


def skirt_fold(u, z):
    ph = 2 * math.pi * 3.9 * (u + 0.05 * math.sin(u * 8.0 + 1.0)) + 0.4 * (z + 1.0)
    return 0.80 * math.cos(ph) + 0.20 * math.cos(2.1 * ph + 0.8)


def skirt():
    C, rows, F = 21, [], []
    for v in (0.0, 0.11, 0.22, 0.42, 0.64, 0.84, 1.0):
        row, f2 = [], []
        for i in range(C):
            u = i / (C - 1)
            hem = -1.02 + 0.16 * (1 - u) ** 5 + 0.36 * ss(0.36, 0.90, u) + 0.018 * math.sin(u * 17)
            z = lerp(hem, 0.42, v)
            t = lerp(interp(z, TZ, [-58.0, -63.0, -68.0, -74.0, -80.0, -85.0, -87.5]), interp(z, TZ, [101.0, 101.0, 101.0, 100.5, 99.0, 97.0, 95.0]), u)
            k = 0.060 * ss(0.25, -0.8, z) * skirt_fold(u, z) * (1 - 0.85 * ss(0.72, 0.95, u))
            q = skirt_pt(t, z, k)
            row.append(q)
            f2.append(skirt_fold(u, z) * ss(0.40, -0.4, z))
        rows.append(row)
        F.append(f2)
    return Piece("skirt_Left", "L3_Spodnica", "linen", "skirt", skirt_w, rows=rows, closed=False, fold=F, inside=Vector((0.2, 0, -0.4)), double=lined(0.026, "skirt_in"))


# ---------------------------------------------------------------------------------------------------------------
# L4 the mantle of the fawn's hide

MZ = [0.24, 0.55, 0.86, 1.10, 1.32, 1.50, 1.65, 1.77, 1.88]
MA = [0.84, 0.95, 1.18, 1.265, 1.255, 1.165, 0.975, 0.745, 0.560]
MB = [0.690, 0.690, 0.680, 0.665, 0.630, 0.590, 0.535, 0.470, 0.400]
MV = [0.0, 0.05, 0.115, 0.24, 0.38, 0.52, 0.66, 0.78, 0.89, 1.0]


def mantle_w(p):
    k = ss(0.62, 1.10, abs(p.x)) * ss(1.76, 1.40, p.z) * 0.72
    w = {"UpperTorso": 1 - k}
    if k > 0:
        w[("Left" if p.x > 0 else "Right") + "UpperArm"] = k
    return w


def hem(t):
    """The hide's lower edge by the angle (0 her left, 90 the back): over the arms at the elbow, a tongue behind."""
    d = abs((t - 90 + 180) % 360 - 180)
    return interp(d, [0, 14, 28, 42, 56, 72, 90, 112, 135, 156], [0.27, 0.32, 0.52, 0.76, 0.92, 0.97, 0.95, 0.99, 1.06, 1.20])


def mantle(body, under_):
    C, rows, F = 41, [], []
    for j, v in enumerate(MV):
        row, f2 = [], []
        for i in range(C):
            u = 2 * i / (C - 1) - 1
            half = lerp(154.0, 166.0, v)
            t = 90 - u * half  # from her right front edge round the back to the left
            t = 90 + (t - 90) * lerp(1.0, 0.985, v)
            z0 = hem(t) + 0.018 * math.sin(i * 1.7) + 0.012 * math.sin(i * 4.1)
            z = lerp(z0, 1.90, v) if j > 2 else z0 + (0.0, 0.055, 0.135)[j]
            z = max(z, z0)
            x, y = G.se(math.radians(t), interp(z, MZ, MA), interp(z, MZ, MB), 2.2)
            f = 0.62 * math.cos(math.radians(t - 90) * 7.0) + 0.38 * math.cos(math.radians(t - 90) * 11.6 + 0.6)
            if abs(t - 90) < 22:
                f *= 0.35
            q = Vector((x, y + 0.01, z))
            q += rad(q) * (0.030 * f * ss(1.55, 0.95, z))
            q.y += 0.075 * ss(0.50, 0.15, abs(q.x)) * ss(1.12, 1.42, z) * ss(1.88, 1.70, z) * (q.y > 0)  # up under hair that hangs free
            row.append(q)
            f2.append(f * ss(1.6, 0.9, z))
        rows.append(row)
        F.append(f2)
    mid = C // 2
    p = Piece("mantle", "L4_Skora", "fur", "mantle", mantle_w, rows=rows, closed=False, fold=F, inside=Vector((0, 0, 1.0)), double=lined(0.034, "mantle_in", "leather", 0.30))
    fr = K.pose_frames(body, (), ALL + ("draw",))
    by = {q.name: q for q in under_}
    for sd, sx in (("Left", 1.0), ("Right", -1.0)):
        print("  mantle off the sleeve", sd, Q.clear_sleeve(p, by["sleeve_" + sd], fr, sx, mantle_w, margin=0.055, reach=0.26, z_min=0.6), flush=True)
    bvh = K.grid_bvh([by["jerkin"]])
    for row in p.rows:  # never under the jerkin
        for k, q in enumerate(row):
            d = rad(q)
            h = bvh.ray_cast(Vector((0, 0, q.z)) + d * 2.5, -d, 2.45)
            if h[0] is not None and Vector((q.x, q.y, 0)).length < 2.5 - h[3] + 0.050:
                row[k] = Vector((0, 0, q.z)) + d * (2.5 - h[3] + 0.050)
    p.measure()
    ln = p.col_cum[mid][-1]
    T.COAT.update(ky=ln / p.H, len=ln)
    print("  mantle's back", round(ln, 2), "studs")
    return p


def surf_of(p):
    s = WL.Surf(p)
    if s.n(5, s.C // 2).y < 0:
        s.nor = [[-n for n in row] for row in s.nor]
    return s


def mantle_trims(p, hb):
    L, pcs = "L4_Skora", []
    s = surf_of(p)
    # the little tail, over the patch: a leaf of hair hinged under its upper rim
    top = s.pt(3.8, (s.C - 1) / 2)
    n = Vector((0, 1, 0.05)).normalized()
    rows = []
    for v, w, o in ((0.0, 0.040, 0.055), (0.16, 0.078, 0.085), (0.45, 0.108, 0.098), (0.76, 0.094, 0.095), (1.0, 0.026, 0.070)):
        c = Vector((0.0, 0, 0)) + top - Z * (0.55 * v - 0.02) + n * o
        rows.append([c + X * (e * w) - n * (0.045 * e * e + 0.012 * (abs(e) == 1)) for e in (-1, -0.45, 0.45, 1)])
    pcs.append(Piece("tail", L, "fur", "tail", "UpperTorso", rows=rows[::-1], closed=False, inside=top - n * 0.5, double=lined(0.030, "tail")))
    # the winter-fur collar
    path = []
    for i in range(17):
        t = math.radians(90 + 146 * (2 * i / 16 - 1))
        c, b = math.cos(t), math.sin(t)
        path.append(Vector((0.565 * c, 0.03 + 0.430 * b, 1.880 - 0.13 * ss(0.1, -0.9, b))))
    rows = U.fur_tube(path, lambda k: (lerp(0.040, 0.105, math.sin(math.pi * k) ** 0.5), lerp(0.045, 0.085, math.sin(math.pi * k) ** 0.5)), 6, False, 5, lump=0.10)
    K.push_out_head(rows, hb, 0.02)
    pcs.append(Piece("collar", L, "fur", "collar", "UpperTorso", rows=rows, closed=True, uvmode="norm", caps=(path[0], path[-1]), inside=path[8]))
    # two slices of antler for buttons, in red loops, close it on the breast
    for k, j in enumerate((8.0, 6.6)):
        a, b = s.pt(j, 0.35), s.pt(j, s.C - 1.35)
        y = min(a.y, b.y) - 0.040
        a, b = Vector((a.x, y, a.z)), Vector((b.x, y, a.z))
        c = (a + b) / 2 - Y * 0.030
        wt = "UpperTorso"
        pcs.append(disc(c - Y * 0.012, -Y, 0.068, f"toggle_{k}", L, wt))
        for m, e in enumerate((a, b)):
            for q in (-0.028, 0.028):
                pcs.append(tube([e + Z * q * 0.6 + Y * 0.03, c + Z * q - Y * 0.024], 0.016, 3, f"loop_{k}{m}{'ab'[q > 0]}", L, "linen", "thong", wt, share="lace", ends=False, inside=(c + e) / 2 + Y * 0.01))
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# berries, leaves, antlers


def berry(c, r, name, layer, wt, up=Z):
    return Piece(name, layer, "berry", "berry", wt, rows=G.lathe(c, up, [(r * 0.86, -r * 0.42), (r * 0.86, r * 0.46)], 5), closed=True, uvmode="norm", caps=(c - up * r, c + up * r),
                 share="berry", inside=c)


def cluster(c, o, n, r, name, layer, wt, seed, spread=1.0, flat=0.55):
    """Berries packed on the side `o` of the point c."""
    rnd, pcs, at = random.Random(seed), [], []
    u = Z.cross(o).normalized()
    v = o.cross(u)
    for k in range(n * 40):
        if len(at) >= n:
            break
        a, q = rnd.uniform(0, 2 * math.pi), math.sqrt(rnd.random()) * spread
        p = c + (u * math.cos(a) + v * math.sin(a)) * (q * r * math.sqrt(n) * 0.95) + o * (r * flat * (1 - q * q) * 2 + rnd.uniform(0, r * 0.4))
        if all((p - x).length > r * 1.55 for x in at):
            at.append(p)
    for k, p in enumerate(at):
        pcs.append(berry(p, r * rnd.uniform(0.90, 1.10), f"{name}_{k}", layer, wt, (Z + o * 0.4).normalized()))
    return pcs


def leaves(base, d, face, ln, name, layer, wt, pairs=3, wd=0.060, stem=0.0):
    """A rowan leaf: leaflets in pairs along a rib and one at the end; two-sided (Roblox draws one side of a face)."""
    pcs = []
    d = d.normalized()
    side = d.cross(face).normalized()
    up = side.cross(d).normalized()
    vs, fs, uv = [], [], []

    def leaflet(b, dd, l_, w):
        sd = dd.cross(up).normalized()
        k = len(vs)
        for o in (0.005, -0.005):  # the two sides apart: on shared points their normals cancelled out
            vs.extend([b + up * o, b + dd * l_ * 0.45 + sd * w + up * (0.008 + o), b + dd * l_ + up * (o - 0.02), b + dd * l_ * 0.45 - sd * w + up * (0.008 + o)])
        for f, q in (((0, 1, 2), ((0.5, 0), (1, 0.45), (0.5, 1))), ((0, 2, 3), ((0.5, 0), (0.5, 1), (0, 0.45)))):
            a, b_ = tuple(k + i for i in f), tuple(k + 4 + i for i in f)
            if G.face_normal(vs, a).dot(up) < 0:
                a, b_, q = a[::-1], b_[::-1], q[::-1]
            fs.extend([a, b_[::-1]])
            uv.extend([list(q), list(q[::-1])])
    for k in range(pairs):
        b = base + d * (ln * (0.16 + 0.60 * k / max(1, pairs - 1))) - up * (0.03 * k * k * 0.2)
        for s in (-1, 1):
            leaflet(b, (d * 0.62 + side * s * 0.78).normalized(), wd * 2.5 * (1 - 0.12 * k), wd * 0.62)
    leaflet(base + d * ln * 0.74, d, wd * 2.8, wd * 0.64)
    p = Piece(name, layer, "linen", "leaf", wt, verts=vs, faces=fs, share="leaf", inside=base)
    p.own_uv = uv
    p.W, p.H = 0.16, 0.30
    pcs.append(p)
    if stem:  # what hangs free is tied by its stem, from `stem` below the base to the last leaflet
        a, b = base - d * stem, base + d * ln * 0.80
        pcs.append(tube([a, b], 0.011, 3, name + "_stem", layer, "linen", "leaf", wt, share="leaf", ends=False, inside=(a + b) / 2))
    return pcs


def crspline(pts, n):
    """n points on a smooth curve through pts, even in length."""
    pts = [Vector(p) for p in pts]
    q = [pts[0] * 2 - pts[1]] + pts + [pts[-1] * 2 - pts[-2]]
    fine = []
    for k in range(1, len(q) - 2):
        for m in range(12):
            t = m / 12
            a, b, c, d = q[k - 1:k + 3]
            fine.append(0.5 * ((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    fine.append(pts[-1])
    cum = [0.0]
    for a, b in zip(fine, fine[1:]):
        cum.append(cum[-1] + (b - a).length)
    out = []
    for k in range(n):
        s = cum[-1] * k / (n - 1)
        i = min(len(cum) - 2, max(0, int(np.searchsorted(cum, s)) - 1))
        f = (s - cum[i]) / max(1e-9, cum[i + 1] - cum[i])
        out.append(fine[i].lerp(fine[i + 1], f))
    return out


BEAM = [(0.0, 0.0, 0.0), (0.13, 0.08, 0.26), (0.40, 0.18, 0.58), (0.70, 0.22, 0.98), (0.79, 0.15, 1.36), (0.68, 0.05, 1.70)]
# tines: where on the beam (share of its length), points from there, root radius, the wrap of thread at its root
TINES = [(0.10, [(0.03, -0.24, 0.10), (0.02, -0.42, 0.30), (-0.03, -0.46, 0.50)], 0.056), (0.40, [(0.20, -0.06, 0.06), (0.36, -0.08, 0.22), (0.41, -0.07, 0.42)], 0.050),
         (0.70, [(0.17, 0.02, 0.10), (0.30, 0.0, 0.26), (0.33, -0.04, 0.45)], 0.042), (0.72, [(-0.12, 0.10, 0.16), (-0.22, 0.12, 0.34), (-0.24, 0.10, 0.50)], 0.036)]


def limb(path, radius, sides):
    """G.tube_rows for a branch: the ring's frame is carried along the path (its own jumped where the path turned upright and
    pinched the tube)."""
    rows, u, m = [], None, len(path)
    for k, p in enumerate(path):
        t = (path[min(k + 1, m - 1)] - path[max(k - 1, 0)]).normalized()
        u = t.cross(Y if abs(t.y) < 0.9 else X).normalized() if u is None else (u - t * u.dot(t)).normalized()
        v = t.cross(u)
        r = radius(k / max(1, m - 1))
        rows.append([p + (u * math.cos(2 * math.pi * i / sides) + v * math.sin(2 * math.pi * i / sides)) * r for i in range(sides)])
    return rows


def antler(o, sx, layer, wt, scale=1.0, turn=0.0):
    """A slender red deer's antler from the burr `o`: one curved beam, a brow tine forward, one outward, a fork at the top."""
    R = Matrix.Rotation(math.radians(turn * sx), 3, "Z")

    def at(q):
        return o + R @ (Vector((sx * q[0], q[1], q[2])) * scale)
    side = "Left" if sx > 0 else "Right"
    path = crspline([at(q) for q in BEAM], 11)
    rows = limb(path, lambda k: 0.098 * (1 - k) ** 0.62 * (1 - 0.22 * k) + 0.014 + 0.018 * max(0.0, 1 - k / 0.05), 7)
    pcs = [Piece("antler_" + side, layer, "bone", "antler", wt, rows=rows, closed=True, uvmode="norm", caps=(None, path[-1] + (path[-1] - path[-2]) * 0.15), share="antler", inside=path[5])]
    for k, (s, pts, r) in enumerate(TINES):
        i = s * (len(path) - 1)
        b = path[int(i)].lerp(path[min(len(path) - 1, int(i) + 1)], i - int(i))
        tp = crspline([b] + [b + R @ (Vector((sx * q[0], q[1], q[2])) * scale) for q in pts], 5)
        rows = limb(tp, lambda q, r=r: r * 1.18 * (1 - q) ** 0.7 + 0.012, 5)
        pcs.append(Piece(f"tine_{side}_{k}", layer, "bone", "tine", wt, rows=rows, closed=True, uvmode="norm", caps=(None, tp[-1] + (tp[-1] - tp[-2]) * 0.12), share="tine", inside=tp[2]))
    # the burr
    d = (path[1] - path[0]).normalized()
    pcs.append(Piece("burr_" + side, layer, "bone", "burr", wt, rows=G.lathe(path[0], d, [(0.080, -0.05), (0.132, 0.0), (0.124, 0.035), (0.085, 0.060)], 8), closed=True, uvmode="norm", share="burr",
                     caps=(path[0] - d * 0.06, None), inside=path[0]))
    return pcs, path


# ---------------------------------------------------------------------------------------------------------------
# L8 the wreath

WZ = 2.905
WREATH = [(0, 0.555), (30, 0.570), (60, 0.615), (90, 0.650), (120, 0.690), (150, 0.715), (180, 0.715)]  # on the hair of every style


def wreath_pt(az, out=0.0, up=0.0):
    """az from the brow (0) over her left (90) to the back (180)."""
    d = abs((az + 180) % 360 - 180)
    g = interp(d, [q[0] for q in WREATH], [q[1] for q in WREATH]) + out
    a = math.radians(az)
    return Vector((math.sin(a) * g, -math.cos(a) * g, WZ + 0.020 * math.cos(a) + up))


def wreath():
    L, wt, pcs = "L8_Wieniec", "Head", []
    n = 26
    for m in range(2):  # two withies twisted round each other
        path = []
        for i in range(n):
            az = 360 * i / n
            ph = 2 * math.pi * (i * 6.5 / n * 2 / 2 + m * 0.5) if False else 2 * math.pi * (6 * i / n + m * 0.5)
            path.append(wreath_pt(az, 0.034 * math.cos(ph), 0.040 * math.sin(ph)))
        rows = G.tube_rows(path, 0.052, 5, True)
        pcs.append(Piece(f"withy_{m}", L, "wood", "withy", wt, rows=rows, closed=True, uvmode="norm", share="withy", inside=None))
        pcs[-1].ring = True
    for s in (1, -1):
        nm = "Left" if s > 0 else "Right"
        if not yoke():
            o = wreath_pt(s * 66, -0.045, 0.045)
            a, path = antler(o, s, L, wt, 1.0)
            pcs += a
            # the thread's end hangs from the outer tine with berries and a bone bead
            i = TINES[1][0] * (len(path) - 1)
            tip = path[int(i)] + Vector((s * 0.26, -0.075, 0.09))
            low = tip - Z * 0.30
            pcs.append(tube([tip, low], 0.013, 3, "pendant_" + nm, L, "linen", "thong", wt, share="lace", ends=False, inside=(tip + low) / 2 + X * 0.001))
            pcs += [berry(low - Z * (0.035 + 0.075 * k) + X * (0.018 * (-1) ** k), 0.046, f"pend_{nm}_{k}", L, wt) for k in range(3)]
        for k, (az, ln, up) in enumerate(((40, 0.30, 0.30), (92, 0.32, 0.15), (118, 0.30, 0.42), (150, 0.28, 0.10))):
            b = wreath_pt(s * az, 0.050, 0.010)
            o = rad(b)
            tau = Z.cross(o) * s
            pcs += leaves(b, tau * (1 if k % 2 else -1) + Z * up + o * 0.22, (o + Z * 0.5).normalized(), ln, f"leaf_{nm}_{k}", L, wt)
        c = wreath_pt(s * 100, 0.045, 0.0)
        pcs += cluster(c, (rad(c) + Z * 0.25).normalized(), 7, 0.052, f"rowan_{nm}", L, wt, 5 + s)
    c = wreath_pt(180, 0.045, 0.0)
    pcs += cluster(c, (rad(c) + Z * 0.3).normalized(), 7, 0.052, "rowan_back", L, wt, 9)
    pcs += leaves(wreath_pt(172, 0.05), -X * 1.0 + Z * 0.05 + Y * 0.15, (Y + Z * 0.4).normalized(), 0.30, "leaf_back_a", L, wt)
    pcs += leaves(wreath_pt(188, 0.05), X * 1.0 + Z * 0.05 + Y * 0.15, (Y + Z * 0.4).normalized(), 0.30, "leaf_back_b", L, wt)
    # over the brow: a slice of antler with a red ring
    c = wreath_pt(0, 0.070, -0.005)
    pcs.append(disc(c, -Y + Z * 0.1, 0.085, "brow_disc", L, wt))
    return pcs


def disc(c, o, r, name, layer, wt):
    o = o.normalized()
    return Piece(name, layer, "bone", "disc", wt, rows=G.lathe(c, o, [(r * 0.96, -0.020), (r, 0.010), (r * 0.62, 0.024)], 10), closed=True, uvmode="norm", caps=(None, c + o * 0.022), share="disc", inside=c - o * 0.01)


def shoulder_yoke():
    """v1b: a carved yoke of bark round the nape, an antler rising from each shoulder."""
    L, pcs = "L8_Wieniec", []
    path = [Vector((0.86 * math.cos(math.radians(t)), 0.16 + 0.50 * math.sin(math.radians(t)), 1.86 - 0.10 * abs(math.cos(math.radians(t))) ** 2)) for t in np.linspace(-8, 188, 13)]
    pcs.append(Piece("yoke", L, "wood", "withy", "UpperTorso", rows=G.tube_rows(path, lambda k: 0.055 + 0.045 * math.sin(math.pi * k) ** 0.4, 7, False), closed=True, uvmode="norm",
                     caps=(path[0], path[-1]), inside=path[6]))
    for s in (1, -1):
        a, _ = antler(Vector((s * 0.80, 0.34, 1.86)), s, L, "UpperTorso", 1.12, 8)
        pcs += a
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# L5 the belt and what hangs on it


def belt_pt(t, out=0.0, dz=0.0):
    p = skirt_pt(t, 0.42, 0.052 + out)
    p.z = 0.40 + dz + 0.03 * math.sin(math.radians(t))
    return p


def hang_w(p):
    return FIX(skirt_w(Vector((p.x, p.y, min(p.z, 0.05)))))


def ornaments(plates):
    L, pcs = "L5_Pas", []
    rows = [[belt_pt(90 + 360 * i / 28, o, dz) for i in range(28)] for dz, o in ((-0.092, -0.02), (-0.084, 0.006), (0.084, 0.006), (0.092, -0.02))]
    pcs.append(Piece("belt", L, "linen", "belt", torso_w, rows=rows, closed=True, inside=Vector((0, 0, 0.40))))
    c = belt_pt(-90, 0.030)
    pcs.append(disc(c, -Y, 0.125, "belt_disc", L, torso_w))
    for k, (dx, ln) in enumerate(((-0.05, 0.40), (0.06, 0.52))):  # the belt's ends, knotted behind the disc
        a = c + Vector((dx, 0.01, -0.09))
        e = skirt_pt(-90 + dx * 90, -0.14 - 0.1 * k, 0.135)
        pcs.append(strip(f"belt_end_{k}", L, "linen", "belt_end", hang_w(e) if False else belt_end_w, [e + Z * (0.30 - ln), (a + e) / 2 - Y * 0.085 - Z * (ln - 0.30) * 0.4, a], X, 0.085, 0.012, Vector((0, 0.3, 0)), share="belt_end"))
    # the antler knife at her left front, slanting back
    t = -47.0
    o = rad(belt_pt(t))
    h = belt_pt(t, 0.070, 0.02)
    wt = FIX(skirt_w(h))  # the hilt with the belt, the sheath hangs down to the thigh: in the saddle the hilt went into the hip
    ax = Vector((0.20, 0.10, -1.0)).normalized()
    n = o.cross(ax).normalized()

    def blade(name, slot, style, prof, share=None):
        rows = [[h + ax * d + n * (math.cos(q) * w) + o * (math.sin(q) * th) for q in [2 * math.pi * i / 6 for i in range(6)]] for d, w, th in prof]
        return Piece(name, L, slot, style, skirt_w if name == "knife_sheath" else wt, rows=rows, closed=True, uvmode="norm", caps=(h + ax * (prof[0][0] - 0.01), h + ax * (prof[-1][0] + 0.02)), inside=h + ax * (prof[0][0] + prof[-1][0]) / 2, share=share)
    pcs.append(blade("knife_sheath", "leather", "sheath", [(-0.04, 0.066, 0.036), (0.06, 0.062, 0.034), (0.26, 0.052, 0.030), (0.44, 0.030, 0.022)]))
    g = [h + ax * d + n * e + o * q for d, e, q in ((-0.03, 0.0, 0.0), (-0.13, 0.006, 0.0), (-0.23, 0.0, 0.004), (-0.33, -0.035, 0.012))]
    pcs.append(Piece("knife_grip", L, "bone", "tine", wt, rows=limb(g, lambda k: 0.040 + 0.010 * math.sin(math.pi * k * 2), 6), closed=True, uvmode="norm", caps=(g[0], g[-1] - ax * 0.025), inside=g[1]))
    f0 = h - ax * 0.22 + n * 0.02
    pcs.append(Piece("knife_tine", L, "bone", "tine", wt, rows=limb([f0, f0 + n * 0.07 - ax * 0.05, f0 + n * 0.10 - ax * 0.13], lambda k: 0.030 * (1 - k) + 0.008, 5), closed=True, uvmode="norm",
                     caps=(None, f0 + n * 0.105 - ax * 0.15), inside=f0 + n * 0.06 - ax * 0.04, share="tine"))
    # the herb pouch at her right front, herbs standing out of it
    t = -136.0
    o = rad(belt_pt(t))
    c = belt_pt(t, 0.075, -0.17)
    wt = hang_w(c)
    rot = G.mat_look(o)
    v, f = G.rounded_box(c, (0.27, 0.12, 0.25), 0.05, rot, 1)
    pcs.append(Piece("pouch", L, "leather", "pouch", wt, verts=v, faces=f, inside=c))
    u = rot @ X
    rows = [[c + o * dd + u * (e * 0.140 * w) + Z * (dz + 0.045 * e * e * (k < 2)) for e in (-1, -0.5, 0, 0.5, 1)] for k, (dz, dd, w) in
            enumerate(((-0.055, 0.075, 0.72), (0.02, 0.078, 0.96), (0.115, 0.070, 1.0), (0.140, -0.055, 1.0)))]
    pcs.append(Piece("pouch_flap", L, "leather", "flap", wt, rows=rows, closed=False, inside=c - o * 0.2, double=rim(0.016, "flap")))
    pcs.append(Piece("pouch_toggle", L, "bone", "tine", wt, rows=G.lathe(c + o * 0.095 - Z * 0.03, u, [(0.014, -0.05), (0.022, 0.0), (0.012, 0.05)], 5), closed=True, uvmode="norm",
                     caps=(c + o * 0.095 - Z * 0.03 - u * 0.055, c + o * 0.095 - Z * 0.03 + u * 0.055), inside=c + o * 0.095 - Z * 0.03, share="toggle"))
    for k in range(3):
        b = c + u * (0.070 * (k - 1)) + Z * 0.085 + o * 0.005
        pcs += leaves(b, Z + u * 0.45 * (k - 1) + o * 0.35, (o + Z * 0.2).normalized(), 0.20 + 0.03 * (k == 1), f"herb_{k}", L, wt, 2, 0.045, 0.05)
    # rowan tied to the belt at her left back, and three bone toggles on red thongs at her right back
    t = 38.0
    o = rad(belt_pt(t))
    c = skirt_pt(t, 0.06, 0.13)
    wt = hang_w(c)
    pcs.append(tube([belt_pt(t, 0.02, -0.05), c + Z * 0.08], 0.018, 3, "sprig_cord", L, "linen", "thong", wt, share="lace", ends=False, inside=c + Z * 0.15 - o * 0.05))
    pcs += leaves(c + Z * 0.10, -Z + X * 0.5, o, 0.34, "sprig_a", L, wt, stem=0.02)
    pcs += leaves(c + Z * 0.10, -Z - X * 0.6, o, 0.32, "sprig_b", L, wt, stem=0.02)
    pcs += cluster(c - Z * 0.02, o, 8, 0.048, "sprig_rowan", L, wt, 4)
    for k, (t, ln) in enumerate(((128.0, 0.34), (134.0, 0.46), (140.0, 0.28))):
        a = belt_pt(t, 0.020, -0.05)
        e = skirt_pt(t, 0.35 - ln, 0.075)
        wt = hang_w(e)
        pcs.append(tube([a, a.lerp(e, 0.5) + rad(a) * 0.02, e], 0.014, 3, f"charm_cord_{k}", L, "linen", "thong", wt, share="lace", ends=False, inside=a.lerp(e, 0.5)))
        pcs.append(Piece(f"charm_{k}", L, "bone", "tine", wt, rows=G.lathe(e, -Z, [(0.026, -0.01), (0.030, 0.05), (0.014, 0.13)], 5), closed=True, uvmode="norm", caps=(e + Z * 0.015, e - Z * 0.155), inside=e - Z * 0.06, share="toggle"))
    # the necklace: rowan berries on a thread, a slice of antler in the middle
    bvh = K.grid_bvh(plates)
    pts = []
    for i in range(13):
        s = i / 6 - 1
        x, z = 0.30 * math.sin(s * math.pi / 2), 1.70 - 0.30 * math.cos(s * math.pi / 2) ** 0.8
        h_ = bvh.ray_cast(Vector((x, -3, z)), Y)
        pts.append(Vector((x, (h_[0].y if h_[0] is not None else -0.40) - 0.022, z)))
    pcs.append(tube(pts, 0.012, 3, "neck_thread", L, "linen", "thong", "UpperTorso", share="lace"))
    for k in range(2, 11):
        pcs.append(berry(pts[k] - Y * 0.016, 0.034, f"neck_berry_{k}", L, "UpperTorso"))
    return pcs


def belt_end_w(p):
    return skirt_w(Vector((p.x * 0.6, p.y, p.z))) if p.z < 0.25 else torso_w(p)


# ---------------------------------------------------------------------------------------------------------------
# L6 boots, L7 arms


def boots(body):
    L, out = "L6_Buty", []
    g, a = cialo_b.GROUND, cialo_b.J("LeftAnkle")
    for p in U.boots():
        if p.name == "boot_Left":
            p.style = "boot"
            out.append(p)
    c = Vector((a.x, a.y + 0.025, 0))
    r = random.Random(4)
    prof = [(g + 0.315, 0.262, 0.270, 0), (g + 0.29, 0.336, 0.338, 0), (a.z + 0.12, 0.322, 0.326, 0), (-1.72, 0.306, 0.316, 1), (-1.62, 0.292, 0.300, 0), (-1.50, 0.316, 0.326, 1), (-1.38, 0.308, 0.318, 0), (-1.24, 0.330, 0.338, 0), (-1.10, 0.340, 0.348, 0)]
    rows = []
    for k, (z, rx, ry, sag) in enumerate(prof):
        row = G.ring(Vector((c.x, c.y - 0.02 * ss(-1.6, -1.1, z), z)), rx, ry, 2.0, 14)
        for i, q in enumerate(row):
            q.z += (0.026 * math.sin(i * 0.9 + k * 1.3) + r.uniform(-0.008, 0.008)) * (2 < k < 8)
            q.x = max(q.x, 0.030)
        rows.append(row)
    out.append(Piece("shaft_Left", L, "leather", "shaft", K.w_foot("Left"), rows=rows, closed=True, inside=Vector((c.x, c.y, -1.5))))
    rows = []
    for z, o, wv in ((-1.33, 0.020, 1), (-1.325, 0.044, 1), (-1.20, 0.046, 0.3), (-1.085, 0.034, 0), (-1.075, 0.004, 0)):
        row = G.ring(Vector((c.x, c.y - 0.02, z)), 0.338 + o, 0.346 + o, 2.0, 14)
        for i, q in enumerate(row):
            an = 2 * math.pi * i / 14
            q.z += wv * (0.030 * math.sin(3 * an + 0.6) + 0.055 * max(0.0, math.cos(an)) ** 2 * -1)  # deeper on the outside
            q.x = max(q.x, 0.018)
        rows.append(row)
    out.append(Piece("cuff_Left", L, "fur", "bootcuff", "LeftLowerLeg", rows=rows, closed=True, inside=Vector((c.x, c.y, -1.2))))
    for m in range(2):  # two red thongs wound crosswise up the shaft
        path = []
        for i in range(15):
            k = i / 14
            an = math.radians(-90) + (1 if m else -1) * 2 * math.pi * 1.5 * k
            z = lerp(-1.80, -1.38, k)
            rr = interp(z, [q[0] for q in prof], [q[1] for q in prof]) + 0.018
            q = Vector((c.x + math.cos(an) * rr, c.y + math.sin(an) * (rr + 0.010), z))
            q.x = max(q.x, 0.020)
            path.append(q)
        out.append(tube(path, 0.018, 3, f"thong_Left_{m}", L, "linen", "thong", "LeftLowerLeg", share="lace", ends=False, inside=Vector((c.x, c.y, -1.6))))
        out[-1].ring = True
    q = Vector((c.x + 0.335, c.y - 0.12, -1.40))
    out.append(Piece("boot_toggle_Left", L, "bone", "tine", "LeftLowerLeg", rows=G.lathe(q, Z + Y * 0.3, [(0.018, -0.08), (0.028, 0.0), (0.014, 0.08)], 5), closed=True, uvmode="norm",
                     caps=(q - (Z + Y * 0.3).normalized() * 0.09, q + (Z + Y * 0.3).normalized() * 0.09), inside=q, share="toggle"))
    for row in out[0].rows:
        for q in row:  # a little more room at the sides of the foot
            q.x = c.x + (q.x - c.x) * 1.06
    fit(body, out[0], ("LeftFoot", "LeftLowerLeg"), rad_from(Vector((a.x, a.y - 0.1, 0))), 0.06, 0.0, ALL)
    return out + [M.mirror(p) for p in out]


def arms(body):
    L, pcs = "L7_Rece", []
    # the bow arm: a long bracer that rises to a leaf over the elbow, laced with red inside
    c = Vector((0.960, -0.006, 0))
    rows = []
    for z, a, b, o in ((0.082, 0.180, 0.212, 0.0), (0.095, 0.200, 0.232, 0.020), (0.26, 0.212, 0.238, 0.012), (0.40, 0.226, 0.250, 0.010), (0.54, 0.240, 0.266, 0.014), (0.60, 0.244, 0.270, 0.022), (0.612, 0.236, 0.262, 0.0)):
        row = G.ring(Vector((c.x, c.y, z)), a + o, b + o, 2.1, 18)
        for i, q in enumerate(row):
            e = max(0.0, 0.5 + 0.5 * math.cos(2 * math.pi * i / 18)) ** 1.6
            q.z += 0.19 * e * (z > 0.5) - 0.045 * e * (z < 0.2)
            q.x += 0.020 * e * (z > 0.5)
        rows.append(row)
    p = Piece("bracer", L, "leather", "bracer", "LeftLowerArm", rows=rows, closed=True, inside=Vector((c.x, c.y, 0.4)))
    pcs.append(p)
    for k, z in enumerate((0.19, 0.50)):
        ring = [Vector((c.x + math.cos(2 * math.pi * i / 12) * interp(z, [0.15, 0.55], [0.236, 0.270]), c.y + math.sin(2 * math.pi * i / 12) * interp(z, [0.15, 0.55], [0.262, 0.296]), z)) for i in range(12)]
        pcs.append(tube(ring, 0.021, 4, f"bracer_thong_{k}", L, "linen", "thong", "LeftLowerArm", closed=True, share="thong_ring", inside=Vector((c.x, c.y, z))))
        pcs[-1].ring = True
        q = Vector((c.x + 0.10, c.y - 0.285, z))
        pcs.append(Piece(f"bracer_toggle_{k}", L, "bone", "tine", "LeftLowerArm", rows=G.lathe(q, Z + X * 0.3, [(0.016, -0.07), (0.026, 0.0), (0.013, 0.07)], 5), closed=True, uvmode="norm",
                         caps=(q - (Z + X * 0.3).normalized() * 0.08, q + (Z + X * 0.3).normalized() * 0.08), inside=q, share="toggle"))
    # the draw hand: a soft half glove with a pale turned edge
    c = Vector((-0.960, -0.006, 0))
    rows = [G.ring(Vector((c.x, c.y, z)), a, b, 2.1, 14) for z, a, b in ((-0.055, 0.182, 0.262), (0.02, 0.186, 0.252), (0.10, 0.190, 0.232), (0.22, 0.210, 0.238), (0.36, 0.226, 0.250), (0.44, 0.240, 0.264), (0.452, 0.226, 0.250))]
    p = Piece("glove", L, "leather", "glove", lambda q: {"RightHand": ss(0.12, 0.04, q.z), "RightLowerArm": 1 - ss(0.12, 0.04, q.z)}, rows=rows, closed=True, inside=Vector((c.x, c.y, 0.2)))
    fit(body, p, ("RightHand", "RightLowerArm"), rad_from(c), 0.10, 0.0, ("rest", "walk", "run"))
    pcs.append(p)
    for k, z in enumerate((0.13, 0.185, 0.24)):
        ring = [Vector((c.x + math.cos(2 * math.pi * i / 11) * (0.212 + 0.012 * k), c.y + math.sin(2 * math.pi * i / 11) * (0.250 + 0.006 * k), z + 0.012 * math.sin(4 * math.pi * i / 11 + k))) for i in range(11)]
        pcs.append(tube(ring, 0.022, 3, f"glove_thong_{k}", L, "linen", "thong", "RightLowerArm", closed=True, share="thong_ring", inside=Vector((c.x, c.y, z))))
        pcs[-1].ring = True
    return pcs


def rad_from(c):
    return lambda q: Vector((q.x - c.x, q.y - c.y, 0)).normalized()


# ---------------------------------------------------------------------------------------------------------------
# styles


def styles():
    cap = U.lay_highlight_cap(0.90)
    main = dye or T.WOOL
    st = {}
    lin = dict(col=T.LINEN, weave=0.05, slub=0.10, mottle=0.06)
    st["shirt"] = dict(lin, density=0.45, layers=[U.lay_linen_folds(0.18, 0.06), cap])
    st["sleeve"] = dict(lin, fold_amount=0.32, ridge=0.45, density=0.85, layers=[T.lay_gathers(0.14, 0.085), U.lay_sewn_seams((0.0,), 0.78, 1.10), U.lay_creases(7, 0.40, 49, 0.14), W.lay_road_dust(0.25, 0.12, 5, "#A08C6A"), cap])
    tr = dict(col=T.TROUSER, weave=0.06, weave_period=0.028, diag=True, mottle=0.08)
    st["trousers"] = dict(tr, density=0.60, layers=[U.lay_sewn_seams((0.0, 0.5), 0.74, 1.10), U.lay_creases(6, 0.45, 25, 0.16), W.lay_road_dust(0.45, 0.30, 27, "#5F4E3A")])
    st["seat"] = dict(tr, density=0.35, layers=[U.lay_linen_folds(0.16, 0.08)])
    lea = dict(kind="leather", col=T.JERKIN)
    princess = [[(s * 0.10, 0.02), (s * 0.13, 0.30), (s * 0.20, 0.52), (s * 0.30, 0.72), (s * 0.34, 0.90)] for s in (-1, 1)]
    front = [[(s * 0.80, 0.02), (s * 0.77, 0.28), (s * 0.70, 0.50), (s * 0.66, 0.66), (s * 0.70, 0.96)] for s in (-1, 1)]
    st["jerkin"] = dict(lea, density=1.0, layers=[
        T.lay_suede(0.13, T.JERKIN_L, 6), U.lay_scuffs(0.16, 71, T.JERKIN_L), T.lay_seams(princess + front), U.lay_creases(6, 0.35, 41, 0.14),
        M.lay_vine(lambda cv: [(-(cv.half_at(s) - 0.110), s) for s in np.linspace(0.10, cv.H * 0.93, 40)], 0.052, 0.110, T.JERKIN_L, T.JERKIN_D, seed=3, wear=0.10),
        M.lay_vine(lambda cv: [(cv.half_at(s) - 0.110, s) for s in np.linspace(0.10, cv.H * 0.93, 40)], 0.052, 0.110, T.JERKIN_L, T.JERKIN_D, seed=4, wear=0.10),
        Q.lay_edge(T.JERKIN_D, 0.034, 0.75, bottom=False, top=True, stitch=T.CREAM), cap])
    st["tabs"] = dict(lea, density=0.95, layers=[T.lay_suede(0.13, T.JERKIN_L, 9), U.lay_scuffs(0.16, 73, T.JERKIN_L), T.lay_seams([[(-1 + k / 4, 0.0), (-1 + k / 4, 0.98)] for k in (1, 2, 6, 7)], 0.35, 1.2, None),
                                                  Q.lay_edge(T.JERKIN_D, 0.030, 0.75, edges=False, stitch=T.CREAM), lay_double_stitch, cap])
    st["skirt"] = dict(col=main, weave=0.0, slub=0.07, mottle=0.08, fold_amount=0.40, ridge=0.75, density=1.0, layers=[
        WL.lay_herring(T.WOOL_L if not dye else M_shade(1.5)), U.lay_creases(6, 0.3, 43, 0.10), T.lay_sprigs(0.262, 0.088, 0.262, T.CREAM_D), T.lay_tape(0.112, bottom=0.030, step=0.15),
        U.lay_hem_wear(0.35, 0.10, 5), cap])
    st["skirt_in"] = dict(col="#A98D64", weave=0.07, mottle=0.10, fold_amount=0.26, edge_light=0.0, layers=[Q.lay_edge("#5E3F2A", 0.034, 0.75, stitch=T.CREAM)])
    st["mantle"] = dict(col=T.FAWN, weave=0.0, fold_amount=0.0, edge_light=0.0, density=1.42, layers=[T.lay_coat(), lay_soft_folds, T.lay_tape(0.086, bottom=0.022, edges=0.022, step=0.13)])
    st["mantle_in"] = dict(col="#A98C68", weave=0.0, mottle=0.12, fold_amount=0.2, edge_light=0.0, layers=[U.lay_scuffs(0.15, 91, "#C2AE90")])
    st["tail"] = dict(col=T.FAWN, weave=0.0, fold_amount=0, edge_light=0.0, density=1.5, layers=[T.lay_tail()])
    st["collar"] = dict(col=T.CREAM, weave=0.0, fold_amount=0, edge_light=0.0, density=0.95, layers=[T.lay_locks("#EAD8B0", "#B59263", 5)])
    st["bootcuff"] = dict(col=T.FAWN, weave=0.0, fold_amount=0, edge_light=0.0, density=0.9, layers=[T.lay_locks("#CDB48A", "#94744C", 8)])
    st["belt"] = dict(col=T.ROWAN, weave=0.0, mottle=0.05, fold_amount=0, density=1.15, layers=[lambda cv: T.tape(cv, cv.sv - (cv.H - 0.172) / 2, cv.su, 0.172, 0.21), cap])
    st["belt_end"] = dict(col=T.ROWAN, weave=0.0, mottle=0.05, fold_amount=0, density=1.1, layers=[lay_belt_end, cap])
    st["thong"] = dict(col=T.ROWAN, weave=0.0, mottle=0.12, fold_amount=0, edge_light=0.0, density=0.6, layers=[lambda cv: cv.mul(0.88 + 0.22 * np.sin(2 * math.pi * (cv.V * cv.H / 0.05 + cv.U)))])
    st["withy"] = dict(col=T.BARK_L, weave=0.0, mottle=0.1, fold_amount=0, edge_light=0.0, density=0.75, layers=[T.lay_bark([(0.105, 0.150), (0.485, 0.520), (0.850, 0.895)] if not yoke() else ())])
    ant = dict(col=T.BONE, weave=0.0, mottle=0.06, fold_amount=0, edge_light=0.0)
    st["antler"] = dict(ant, density=0.95, layers=[T.lay_antler([(0.045, 0.130), (0.405, 0.455)], 0.30)])
    st["tine"] = dict(ant, density=1.0, layers=[T.lay_antler((), 0.12)])
    st["burr"] = dict(ant, col="#9A7A54", density=1.0, layers=[lambda cv: cv.mul(1 + 0.35 * T.noise(cv, 0.018, 3))])
    st["disc"] = dict(ant, density=1.6, layers=[T.lay_disc])
    st["berry"] = dict(col="#C2331C", weave=0.0, mottle=0.04, fold_amount=0, edge_light=0.0, density=1.6, layers=[T.lay_berry])
    st["leaf"] = dict(col=T.LEAF, weave=0.0, mottle=0.1, fold_amount=0, edge_light=0.0, density=1.6, layers=[T.lay_leaf])
    su = dict(kind="leather", col=T.SUEDE)
    st["boot"] = dict(su, density=0.75, layers=[T.lay_suede(0.06, T.SUEDE, 12), T.lay_boot()])
    st["shaft"] = dict(su, density=0.85, layers=[T.lay_suede(0.10, T.SUEDE, 14), T.lay_seams([[(0.0, 0.0), (0.0, 0.98)]], 0.5, 1.2, T.CREAM), U.lay_creases(9, 0.4, 66, 0.14), T.lay_ankle(0.30), Q.lay_edge("#4B3322", 0.024, 0.7, stitch=T.CREAM)])
    st["bracer"] = dict(lea, col="#6A472E", density=1.35, layers=[T.lay_suede(0.10, T.JERKIN_L, 16), U.lay_scuffs(0.2, 75, T.JERKIN_L), Q.lay_edge(T.JERKIN_D, 0.030, 0.8, top=True, stitch=T.CREAM), lay_bracer_mark, cap])
    st["glove"] = dict(su, density=0.85, layers=[T.lay_suede(0.14, T.SUEDE_L, 18), U.lay_creases(7, 0.5, 73, 0.18), Q.lay_edge("#3F2A1C", 0.026, 0.8, top=True, stitch=T.CREAM)])
    st["sheath"] = dict(lea, col="#4A3122", density=1.3, layers=[U.lay_scuffs(0.2, 69), lambda cv: T.thread(cv, 0.62, 0.80)])
    st["pouch"] = dict(su, density=0.8, layers=[T.lay_suede(0.16, T.SUEDE_L, 20)])
    st["flap"] = dict(lea, density=1.4, layers=[T.lay_suede(0.12, T.JERKIN_L, 21), T.lay_tooled(0.0, 0.10, 0.075), Q.lay_edge(T.JERKIN_D, 0.020, 0.7, stitch=T.CREAM)])
    for v in st.values():
        v.setdefault("layers", [])
    return st


def M_shade(k):
    c = np.clip(P.hexf(dye) * k, 0, 1)
    return "#%02X%02X%02X" % tuple(int(x * 255) for x in c)


def lay_soft_folds(cv):
    """The hide's soft waves (a fold value is no use under the painted hair: it is shaded after)."""
    t = cv.su / np.maximum(cv.half, 1e-3) * math.radians(154)
    f = 0.62 * np.cos(t * 7.0) + 0.38 * np.cos(t * 11.6 + 0.6)
    cv.mul(1 + 0.13 * f * np.clip(1.15 - cv.V * 1.2, 0, 1) * np.clip((np.abs(t) - 0.35) / 0.2, 0.2, 1))


def lay_double_stitch(cv):
    """A second sewn line over the hem's: a turned strip of leather."""
    d = cv.sv - 0.098
    cv.mul(1 - 0.40 * np.exp(-(d / 0.009) ** 2) + 0.20 * np.exp(-((d - 0.022) / 0.012) ** 2))
    cv.hgt = cv.hgt - 0.4 * np.exp(-(d / 0.009) ** 2).astype(np.float32)


def lay_bracer_mark(cv):
    """The stag's antlers down the outside of the bow arm (U 0 and 1 meet there: +x)."""
    for u in (0.0, cv.W / 2, -cv.W / 2):
        T.lay_tooled(u if u else 9.0, cv.H * 0.50, 0.150)(cv)


def lay_belt_end(cv):
    """The tape running down, its last bit a red fringe."""
    T.tape(cv, cv.su + 0.0425, cv.sv, 0.085, 0.12)
    m = (cv.sv < 0.075).astype(np.float32)
    s = np.sin(cv.su * 2 * math.pi / 0.017)
    c = P.hexf(T.ROWAN)[None, None, :] * (0.75 + 0.35 * s)[..., None]
    cv.img = WL.mixc(cv.img, c, m)


# ---------------------------------------------------------------------------------------------------------------
# outfit


def ease(p, was, k=0.62):
    """What the fit pushed out alone drags its neighbours along: a lone point's bent faces crossed their own lining."""
    d = [[(q - o).length for q, o in zip(a, b)] for a, b in zip(p.rows, was)]
    print("  eased", p.name, [(j, i, round(x, 3), [round(c, 2) for c in was[j][i]]) for j, row in enumerate(d) for i, x in enumerate(row) if x > 0.004][:12])
    for _ in range(3):
        d = [[max([d[j][i]] + [k * d[a][b] for a, b in ((j - 1, i), (j + 1, i), (j, i - 1), (j, i + 1)) if 0 <= a < len(d) and 0 <= b < len(d[0])]) for i in range(len(d[0]))] for j in range(len(d))]
    for j, row in enumerate(p.rows):
        for i, q in enumerate(row):
            now = (q - was[j][i]).length
            if d[j][i] > now + 1e-4:
                q += rad(q) * (d[j][i] - now)


def over(p, under_, gap):
    """The piece's points at least `gap` outside the cloth under it."""
    bvh = K.grid_bvh(under_)
    for row in p.rows:
        for q in row:
            d = rad(q)
            h = bvh.ray_cast(Vector((0, 0, q.z)) + d * 2.5, -d, 2.3)
            if h[0] is not None:
                r_ = 2.5 - h[3] + gap - Vector((q.x, q.y, 0)).length
                if r_ > 0:
                    q += d * r_


def outfit(body):
    K.CFG["glow"], K.CFG["neon"] = [], []
    hb = K.head_bvh(body)
    un, je = under(), jerkin(body)
    al = {p.name: p for p in un + je}
    for sd, sx in (("Left", 1.0), ("Right", -1.0)):
        old = [[q.copy() for q in row] for row in al["trousers_" + sd].rows]
        fit(body, al["trousers_" + sd], ("LowerTorso", sd + "UpperLeg", sd + "LowerLeg"), rad_from(Vector((sx * 0.34, 0, 0))), 0.16, 0.0, ALL + ("sit",))
        for row, was in zip(al["trousers_" + sd].rows, old):  # in the crook of the sitting knee the parts overlap: no bulge for it
            for k, q in enumerate(row):
                m = 0.03 if was[k].y > 0.0 else 0.06 if was[k].z > -0.2 else 9.0  # nor for the groin: the top edge came out through the skirt
                if (q - was[k]).length > m:
                    row[k] = was[k] + (q - was[k]).normalized() * m
        for row in al["trousers_" + sd].rows:  # room over the bent knee: the shin's corner stood out between the points
            for q in row:
                k = ss(-1.24, -1.08, q.z) * ss(-0.66, -0.90, q.z)
                c = Vector((sx * 0.34, 0.01, q.z))
                q += (q - c) * (0.068 * k) - Y * (0.035 * k * (q.y < 0))
        fit(body, al["sleeve_" + sd], (sd + "UpperArm", sd + "LowerArm", sd + "Hand"), rad_from(Vector((sx * 0.957, 0, 0))), 0.12, 0.0)
    fit(body, al["trousers_seat"], ("LowerTorso",) + LEGS, rad, 0.12, 0.004)
    fit(body, al["jerkin"], ("UpperTorso", "LowerTorso"), rad, 0.10, 0.0, ("rest",))
    sk = skirt()
    was = [[q.copy() for q in row] for row in sk.rows]
    over(sk, [al["trousers_seat"], al["trousers_Left"]], 0.050)  # its lining too: the trousers' top edge showed through under the tabs
    fit(body, sk, ("LowerTorso", "LeftUpperLeg", "LeftLowerLeg"), rad, 0.24, 0.0, ALL + ("sit",))
    ease(sk, was)
    skirts = [sk, M.mirror(sk)]
    for p, o in zip(skirts, (0.018, -0.026)):  # behind the left half laps over the right one
        for row in p.rows:
            for q in row:
                q += rad(q) * (o * ss(0.34, 0.16, abs(q.x)) * ss(0.44, 0.20, q.z) * (q.y > 0))
    over(al["tabs"], skirts, 0.026)
    was = [[q.copy() for q in row] for row in al["tabs"].rows]
    fit(body, al["tabs"], ("LowerTorso", "LeftUpperLeg", "RightUpperLeg"), rad, 0.14, 0.0, ALL + ("sit",))
    ease(al["tabs"], was)
    ma = mantle(body, un + je)
    pcs = un + je + skirts + [ma] + mantle_trims(ma, hb) + ornaments([al["jerkin"], al["shirt_torso"]]) + boots(body) + arms(body) + wreath()
    if yoke():
        pcs += shoulder_yoke()
    for p in pcs:
        p.measure() if not getattr(p, "own_uv", None) else None
        if p.double and callable(p.weights) and not p.double.get("rim_only"):
            p.weights = Q.shell_weights(p)
    return pcs


TITLES = {"v1a": "Lowczyni Jelenia v1a - poroze na wiencu z kory i jarzebiny", "v1b": "Lowczyni Jelenia v1b - poroze na jarzmie na barkach",
          "v3": "Lowczyni Jelenia v3 - poroze na wiencu, plaszcz ze skory jelonka z jasnym lustrem"}
LAYER_NAMES = {
    "L1_Spodnia": "lniana koszula z marszczonymi rekawami, welniane spodnie",
    "L2_Kaftan": "skorzany kaftan wiazany czerwonym rzemieniem, tloczony, zabkowana baskina",
    "L3_Spodnica": "spodnica do konnej jazdy z dwoch polow (rozciecie z przodu i z tylu), tkana lamowka",
    "L4_Skora": "krotki plaszcz ze skory jelonka: cetki, prega, jasne lustro, ogonek, tkana tasma, futrzany kolnierz, kosciane kolki",
    "L5_Pas": "tkany pas z krazkiem poroza, noz z poroza, sakwa z ziolami, jarzebina, naszyjnik",
    "L6_Buty": "wysokie miekkie buty z wywinieta cholewa, oplecione czerwonym rzemieniem",
    "L7_Rece": "dlugi karwasz reki luku, polrekawiczka reki cieciwy",
    "L8_Wieniec": "wieniec z kory i jarzebiny z porozem (sztywny, Head)"}


# ---------------------------------------------------------------------------------------------------------------
# build

SEWN = [set(q.split("+")) for q in (
    "shirt+jerkin shirt+sleeve jerkin+sleeve jerkin+lace jerkin+tabs jerkin+belt tabs+belt tabs+skirt skirt+belt jerkin+skirt trousers+skirt trousers+shaft trousers+cuff trousers+jerkin shaft+boot shaft+cuff shaft+thong cuff+thong "
    "boot+thong mantle+hem mantle+tail mantle+collar mantle+loop toggle+loop collar+jerkin collar+shirt sleeve+bracer sleeve+glove shirt+trousers mantle+toggle shirt+neck lace+shirt loop+hem hem+tail belt+lace lace+tabs hem+toggle").split()]
SKIP = ("knife", "pouch", "herb", "sprig", "charm", "rowan", "leaf", "pend", "withy", "antler", "tine", "burr", "brow", "neck", "belt_disc", "belt_end", "boot_toggle", "bracer_t", "glove_thong")


def check_layers(body, objs):
    out = {}
    for pose in ALL + ("sit",):
        K.set_pose(body, pose)
        tr = {k: v for k, v in KJ.trees(objs).items() if not k.startswith(SKIP)}
        if os.environ.get("KS_CLIPPOS"):
            ob = next(o for o in objs if o.name == "L4_Skora").evaluated_get(bpy.context.evaluated_depsgraph_get())
            for sd in ("Left", "Right"):
                ps = [tr["sleeve_" + sd].overlap(tr["mantle"])]
                hit = sorted({a for a, _ in ps[0]})
                print("    MANTLE at", pose, sd, len(hit))
        names = sorted(tr)
        for i, a in enumerate(names):
            for b in names[i + 1:]:
                fa, fb = a.split("_")[0], b.split("_")[0]
                if fa == fb or {fa, fb} in SEWN:
                    continue
                n = len(tr[a].overlap(tr[b]))
                if n:
                    out[f"{pose}:{a}x{b}"] = n
    K.set_pose(body, "rest")
    print("  LAYERS", sum(out.values()), dict(sorted(out.items(), key=lambda kv: -kv[1])[:30]))
    return out


def paint(pcs, density, mask=True):
    global dye
    albedo, height = K.paint_atlas(pcs, styles(), density)
    if not mask:
        return albedo, height, None
    res = []
    for c in ("#3A3A3A", "#666666"):
        dye = c
        res.append(K.paint_atlas(pcs, styles(), density)[0].mean(axis=2))
    dye = None
    return albedo, height, np.clip((res[1] / np.maximum(res[0], 0.02) - 1.0) / (0x66 / 0x3A - 1.0), 0, 1)


SHOTS = dict(M.SHOTS, drawb=("draw", 160, 0.65, 6.2, 0.18), drawf=("draw", -35, 0.65, 6.2, 0.18), zdraw=("draw", 170, 1.4, 3.0, 0.35), zdf=("draw", 0, 1.4, 1.6, 0.18), zdrawl=("draw", 90, 1.4, 3.0, 0.35), sitf=("sit", 0, 0.65, 6.2, 0.18), sits=("sit", 90, 0.65, 6.2, 0.18), sitb=("sit", 180, 0.65, 6.2, 0.18), zr2=("run2", 60, 0.9, 3.0, 0.7), zr2b=("run2", 160, 0.9, 3.0, 0.5), zrf=("run2", 5, 1.0, 2.4, 0.9), zrg=("run2", 100, 1.0, 3.0, 0.75), zsitf=("sit", 25, 0.0, 2.8, 0.45), zsitb=("sit", 180, 0.0, 2.8, 0.2), zpouch=("rest", -75, 0.2, 1.5, 0.15), zpouch2=("rest", -30, 0.2, 1.5, 0.25), zbootb=("run", 170, -0.9, 2.8, 0.1), zboots=("rest", 75, -1.6, 1.9, 0.15), zcrot=("rest", 0, -0.1, 1.7, 0.1), zdl=("draw", 60, 1.4, 2.4, 0.6), zsit0=("sit", 0, -0.2, 2.8, 0.1), zsitl=("sit", -60, -0.2, 2.8, 0.2), zlin=("sit", -30, -0.2, 2.8, 0.05), zknee=("run", 20, -0.8, 3.0, 0.2), sit3=("sit", 38, 0.65, 6.2, 0.18),
             zmant=("rest", 180, 1.1, 2.9, 0.30), zhead=("rest", 180, 3.0, 3.2, 0.25), zheadf=("rest", -25, 3.0, 3.2, 0.10), zbootf=("rest", -30, -1.3, 2.4, 0.2), zarml=("rest", 70, 0.6, 2.4, 0.15),
             zchestf=("rest", 0, 1.2, 2.4, 0.08), zbeltb=("rest", 180, 0.0, 2.4, 0.2), high=("rest", 180, 1.1, 6.4, 0.70), highf=("rest", 0, 1.1, 6.4, 0.18))


def quick_shots(body, path, names, res=(440, 560)):
    cam = K.setup_scene(res, 14)
    ims = []
    for nm in names:
        pose, yaw, cz, scale, pitch = SHOTS[nm]
        K.set_pose(body, pose)
        KJ.aim(cam, yaw, pitch, (0, 0, cz + 0.45 * (scale > 6)), scale + 1.2 * (scale > 6))
        ims.append(K.label(K.render_to(path + ".t.png"), nm))
    K.set_pose(body, "rest")
    n = min(4, len(ims))
    sheet = Image.new("RGB", (res[0] * n, res[1] * math.ceil(len(ims) / n)))
    for i, im in enumerate(ims):
        sheet.paste(im, (res[0] * (i % n), res[1] * (i // n)))
    sheet.save(path)


def soft_normals(ob, pieces):
    """The tufts shaded with the hide's own normals."""
    WL.soft_normals(ob, pieces)


def build(variant, templates, out, a):
    global VARIANT
    VARIANT = variant
    G.ROW_UNIFORM = False
    lclib.clear()
    os.makedirs(out, exist_ok=True)
    body = cialo_b.build(templates)
    pcs = outfit(body)
    K.CFG.update({"bg": "#3A2C22", "shadow_prefixes": ("lace", "toggle", "neck_berry", "neck_disc", "knife", "pouch", "sprig_rowan"), "shadow_rims": (),
                  "receivers": ("L2_Kaftan", "L3_Spodnica", "L1_Spodnia"), "title_roblox": f"Lowczyni Jelenia {variant} - tylko mapy Roblox (kolor, normal, MR)"})
    sty = styles()
    for p in pcs:
        p.dens = sty[p.style].get("density", 1.0)
    order = sorted(pcs, key=lambda p: getattr(p, "vnor", None) is not None)
    density = G.pack(order, ATLAS, mode="guillotine", pad=4, fill=0.05)
    twins = {p.share: p for p in pcs if p.share and p.rect_in is not None}
    for p in pcs:
        if p.share in twins and p.double and p.rect_in is None:
            p.rect_in = twins[p.share].rect_in
    print(f"[{variant}] pieces {len(pcs)}  density {density:.1f} px/stud", flush=True)
    quick = bool(a.shots)
    albedo, height, mask = paint(order, density, not quick)

    def save(arr, name, mode="RGB"):
        path = os.path.join(out, f"{variant}_{name}")
        Image.fromarray((np.clip(arr, 0, 1) * 255).astype(np.uint8), mode).save(path)
        return path
    if mask is not None:
        save(mask, "maska.png", "L")
    atlas_img = K.to_image("lj_albedo", albedo)
    ao_img = bpy.data.images.new("lj_ao", ATLAS, ATLAS, alpha=False, float_buffer=False)
    ao_img.colorspace_settings.name = "Non-Color"
    layers = {}
    for p in pcs:
        layers.setdefault(p.layer, []).append(p)
    nrm_img = bpy.data.images.load(save(K.normal_map(height, 5.0), "normal.png"))
    nrm_img.colorspace_settings.name = "Non-Color"
    em_img = bpy.data.images.new("lj_em", 8, 8, alpha=False)
    mr_img = bpy.data.images.new("lj_mr", K.PROP_SIZE, K.PROP_SIZE, alpha=False)
    mats = K.make_layer_materials(sorted(layers), atlas_img, mr_img, em_img, ao_img, nrm_img)
    objs, tris = [], {}
    for lname in sorted(layers):
        mats[lname].name = "LowczyniJelenia_" + lname
        ob, t = G.make_object(lname, layers[lname], ATLAS, K.SLOTS, [mats[lname]], body.arm)
        soft_normals(ob, layers[lname])
        objs.append(ob)
        tris[lname] = t
    total = sum(tris.values())
    print(f"[{variant}] triangles {tris}  total {total}")
    ix, fam = {s: k for k, s in enumerate(K.SLOTS)}, {}
    for p in pcs:
        k = p.name.replace("_Left", "").replace("_Right", "").rstrip("0123456789ab_")
        fam[k] = fam.get(k, 0) + sum(len(f) - 2 for f in G.build_piece(p, ATLAS, ix)[1])
    print("   families", sorted(fam.items(), key=lambda q: -q[1]), flush=True)
    mr, _ = K.property_maps(pcs, objs)
    mr2 = bpy.data.images.load(save(mr, "mr.png"))
    mr2.colorspace_settings.name = "Non-Color"
    check = not quick or a.layers
    clip = K.check_clipping(body, objs, ALL + ("sit",)) if check else {}
    K.bake_ao(objs, ao_img, 4 if quick else 12 if a.fast else 32)
    ao = K.read_image(ao_img)[..., 0]
    aoa = np.where(ao < 0.999, ao, 1.0)
    shade = 0.50 + 0.50 * np.clip(aoa, 0, 1) ** 0.9
    sb = np.clip(K.blur(aoa, 2.0), 0, 1)
    for p in pcs:
        for rect, slot in ((p.rect, p.slot), (p.rect_in, (p.double or {}).get("slot"))):
            if rect is None:
                continue
            x, y, w, h = [int(v) for v in rect]
            sl = (slice(max(0, y - 4), y + h + 4), slice(max(0, x - 4), x + w + 4))
            if p.name == "mantle" and rect == p.rect:
                shade[sl] = 0.80 + 0.20 * sb[sl]
            elif p.share and p.name not in ("skirt_Left",):
                shade[sl] = 1.0
            elif p.name == "skirt_Left" and rect == p.rect_in:  # the bake is of her standing: in the saddle the lining is seen
                shade[sl] = 0.86 + 0.14 * sb[sl]
            elif slot == "linen":
                shade[sl] = 0.68 + 0.32 * sb[sl] ** 0.8
    final = albedo * shade[..., None] * (1 - K.contact_shadows(pcs, objs, density))[..., None]
    fin = bpy.data.images.load(save(final, "atlas.png"))
    for m in mats.values():
        for n in list(m.node_tree.nodes):
            if n.type != "TEX_IMAGE":
                continue
            if n.image is atlas_img:
                n.image = fin
            elif n.image is mr_img:
                n.image = mr2
            elif n.image is ao_img:
                m.node_tree.nodes.remove(n)
    if not quick:
        bpy.ops.object.select_all(action="DESELECT")
        for name, ob in body.parts.items():
            ob.select_set(name != "Head")  # the repo is public: no Roblox template mesh
        for ob in objs + [body.arm]:
            ob.select_set(True)
        bpy.ops.export_scene.gltf(filepath=os.path.join(out, f"{variant}_lowczyni_jelenia.glb"), export_format="GLB", use_selection=True, export_animations=False)
    ZS.cull_backfaces(mats)  # Roblox draws one side of a face
    # everything from here on is seen on the woman's figure
    KJ.to_woman(body, objs)
    clip_k = K.check_clipping(body, objs, ALL + ("sit",)) if check else {}
    boot = boots_through(body, objs) if check else {}
    seen = visible_body(body, objs) if check else {}
    cuts = check_layers(body, objs) if check else {}
    show = lambda c: {f"{k[0]}:{k[1]}>{k[2]}": v for k, v in sorted(c.items(), key=lambda q: -q[1])}  # noqa: E731
    print("  CLIP B", show(clip), "\n  CLIP K", show(clip_k), "\n  BODY THROUGH", boot, "\n  BODY SEEN", seen, flush=True)
    r = {"tris": tris, "total": total, "density": density, "clip": show(clip), "clip_k": show(clip_k), "cuts": cuts, "through": boot, "seen": seen}
    if not quick:
        rects = {q for p in pcs for q in (p.rect, p.rect_in if p.double else None) if q is not None}
        r.update(widths=K.silhouette_widths(objs), use=round(sum(q[2] * q[3] for q in rects) / float(ATLAS * ATLAS), 3))
        old = os.path.join(out, f"{variant}_pomiary.json")
        keep = json.load(open(old, encoding="utf-8")) if os.path.exists(old) else {}
        r["wlosy"], r["bron"] = keep.get("fryzury", {}), keep.get("bron", {})
        write_measures(old, variant, r)
    if a.no_render:
        return
    who = KJ.head(body, "face_k_vera", a.hair, a.colour, brows="brows_k2")
    if quick:
        quick_shots(body, os.path.join(out, f"{variant}_shots.png"), a.shots.split(","))
        if a.cam:
            Q.strip_lights()
            K.setup_scene((440, 600), 12)
            K.player_render(body, out, f"{variant}_kamera_gracza.png", 165.0, "kamera gracza")
        return
    want = set(a.only.split(",")) if a.only else None

    def on(k):
        return want is None or k in want
    if on("widoki"):
        sheet(body, os.path.join(out, f"{variant}_widoki.png"), TITLES[variant])
    Q.strip_lights()
    K.setup_scene((340, 500), 28)
    if on("zblizenie"):
        ims = []
        for yaw, tgt in ((28.0, Vector((0.0, -0.1, 1.75))), (155.0, Vector((0.0, 0.2, 1.75)))):
            K.closeup_render(out, "_c.png", yaw, tgt, 9.2)
            ims.append(Image.open(os.path.join(out, "_c.png")).convert("RGB"))
            os.remove(os.path.join(out, "_c.png"))
        im2 = Image.new("RGB", (1800, 1000))
        for i, im in enumerate(ims):
            im2.paste(im, (900 * i, 0))
        im2.save(os.path.join(out, f"{variant}_zblizenie.png"))
    if on("kamera"):
        K.player_render(body, out, f"{variant}_kamera_gracza.png", 165.0, "kamera gracza: zza plecow, 35 st., 35 studow, chod")
        K.player_render(body, out, f"{variant}_kamera_przod.png", -30.0, "kamera gracza: z przodu, 35 st., 35 studow, chod")
    if on("detale"):
        Q.strip_lights()
        quick_shots(body, os.path.join(out, f"{variant}_detale.png"), "zheadf,zhead,zmant,zchestf,zbelt,zbeltb,zarml,zbootf".split(","), (520, 560))
    if on("suwaki"):
        Q.strip_lights()
        Q.sliders_render(body, objs, out, f"{variant}_suwaki.png")
    if on("siodlo"):
        Q.strip_lights()
        KJ.saddle_board(body, os.path.join(out, f"{variant}_siodlo.png"))
    if on("wlosy"):
        Q.strip_lights()
        r["wlosy"] = KJ.hair_board(body, objs, who, os.path.join(out, f"{variant}_wlosy.png"))
    if on("bron"):
        Q.strip_lights()
        r["bron"] = KJ.weapon_board(body, objs, os.path.join(out, f"{variant}_bron.png"))
    write_measures(os.path.join(out, f"{variant}_pomiary.json"), variant, r)
    if on("mapy"):
        Q.strip_lights()
        K.roblox_render(body, out, mats, f"{variant}_roblox_mapy.png")


def sheet(body, path, title):
    """The twelve views (rest, walk, run) with room for the antlers."""
    from PIL import ImageDraw
    cam = K.setup_scene((340, 500), 28)
    im = Image.new("RGB", (340 * 4, 500 * 3 + 34), (34, 38, 48))
    for j, (pose, lab) in enumerate((("rest", "spoczynek"), ("walk", "chod"), ("run", "bieg"))):
        K.set_pose(body, pose)
        for i, (v, yaw) in enumerate((("przod", 0), ("3/4", -38), ("bok", -90), ("tyl", 180))):
            KJ.aim(cam, yaw, 0.18, (0, 0, 1.10), 7.7)
            im.paste(K.label(K.render_to(path + ".t.png"), f"{lab} {v}"), (340 * i, 34 + 500 * j))
    K.set_pose(body, "rest")
    ImageDraw.Draw(im).text((10, 10), title, fill=(230, 226, 214))
    im.save(path)


CLOTH = ("skirt", "tabs", "mantle", "tail")


def boots_through(body, objs):
    """The other way round: points of the body and of the boots and trousers that come out through the cloth hung over them: outside
    the skirt, the tabs or the mantle (seen from the piece's own axis) though the cloth covers their direction."""
    out = {}
    for pose in ALL + ("sit",):
        K.set_pose(body, pose)
        tr = {k: v for k, v in KJ.trees(objs).items() if k.startswith(CLOTH)}
        dg = bpy.context.evaluated_depsgraph_get()
        for name, t in tr.items():
            sides = ("Left", "Right") if name.startswith(("tabs", "mantle", "tail")) else (name.split("_")[1],)
            n = 0
            for sd in sides:
                for part in ("UpperLeg", "LowerLeg", "Foot"):
                    ob = body.parts[sd + part].evaluated_get(dg)
                    me = ob.to_mesh()
                    vs = [ob.matrix_world @ v.co for v in me.vertices]
                    ob.to_mesh_clear()
                    b = body.arm.pose.bones[sd + ("UpperLeg" if part != "Foot" else "LowerLeg")]
                    mw = body.arm.matrix_world
                    p0, p1 = mw @ b.head, mw @ b.tail
                    ax = (p1 - p0)
                    for q in vs:
                        k = max(0.0, min(1.0, (q - p0).dot(ax) / max(ax.length_squared, 1e-6)))
                        c = p0 + ax * k
                        d = q - c
                        if d.length < 0.02:
                            continue
                        h = t.ray_cast(c, d.normalized(), d.length - 0.004)
                        n += h[0] is not None
            if n:
                out[f"{pose}:{name}"] = n
    K.set_pose(body, "rest")
    return out


def visible_body(body, objs, step=0.030):
    """What of the body is seen past the clothes: parallel rays from 14 sides, the first front face met (Roblox draws one side of a
    face) belongs to a body part other than the head and hands, below the neck's skin. Counts of rays by pose and part."""
    out = {}
    poses = ALL + ("sit", "draw")
    views = [(math.sin(math.radians(y)) * math.cos(p), -math.cos(math.radians(y)) * math.cos(p), math.sin(p)) for y in range(0, 360, 45) for p in (0.18, 0.75)][:16]
    for pose in poses:
        K.set_pose(body, pose)
        dg = bpy.context.evaluated_depsgraph_get()
        vs, fs, who = [], [], []
        for nm, ob in [(o.name, o) for o in objs] + list(body.parts.items()):
            ev = ob.evaluated_get(dg)
            me = ev.to_mesh()
            k = len(vs)
            vs += [ev.matrix_world @ v.co for v in me.vertices]
            for p in me.polygons:
                fs.append([k + i for i in p.vertices])
                who.append(nm)
            ev.to_mesh_clear()
        t = BVHTree.FromPolygons(vs, fs)
        skin = {"Head", "LeftHand", "RightHand"}
        for d in views:
            d = -Vector(d)
            u = d.cross(Z).normalized()
            v = u.cross(d)
            for i in range(int(4.0 / step)):
                for j in range(int(5.4 / step)):
                    o = Vector((0, 0, 0.1)) - d * 6 + u * (i * step - 2.0) + v * (j * step - 2.7)
                    for _ in range(8):
                        h = t.ray_cast(o, d)
                        if h[0] is None or h[1].dot(d) < 0:
                            break
                        o = h[0] + d * 1e-4
                    if h[0] is not None and pose == "rest" and who[h[2]] == "L1_Spodnia" and abs(h[0].x) > 0.85 and h[0].z > 1.08:
                        out.setdefault("rest:sleeve_through_mantle", []).append(h[0])
                    if h[0] is not None and who[h[2]] in body.parts and who[h[2]] not in skin:
                        nm = who[h[2]]
                        if nm == "UpperTorso" and h[0].z > 1.72:
                            continue  # the neck
                        key = f"{pose}:{nm}"
                        out.setdefault(key, []).append(h[0])
    K.set_pose(body, "rest")
    if os.environ.get("KS_CLIPPOS"):
        for k, q in out.items():
            print("    SEEN", k, len(q), [tuple(round(c, 2) for c in x) for x in q[:: max(1, len(q) // 5)]])
    return {k: len(q) for k, q in out.items()}


def write_measures(path, variant, r):
    def by(c, poses=ALL + ("sit",)):
        return {pose: sum(v for k, v in c.items() if k.startswith(pose + ":")) for pose in poses}
    d = {
        "rzecz": "postac.lowczyni_jelenia", "wersja": variant, "cialo": "modelowane na postac.cialo_b v3, ogladane na cialo_k (k3)",
        "trojkaty_warstwy": r["tris"], "trojkaty_razem": r["total"], "limity": {"stroj": 11700, "warstwa": 4000}, "w_limicie": r["total"] <= 11700 and max(r["tris"].values()) <= 4000,
        "warstwy": LAYER_NAMES, "sztywne": ["L8_Wieniec (Head)"], "luzne": ["L3_Spodnica", "L4_Skora"],
        "materialy": {"skora jelonka": T.FAWN, "skora kaftana": T.JERKIN, "welna spodnicy (barwiona)": T.WOOL, "len": T.LINEN, "poroze": T.BONE, "kora": T.BARK, "czerwona nic": T.ROWAN},
        "neon": "brak", "pointlight": "brak", "tekstury": {"atlas": 1024, "normal": 1024, "mr": 512, "maska": 1024, "wykorzystanie_atlasu": r.get("use")},
        "gestosc_px_na_stud": round(r["density"], 1), "szerokosci_studs_kobieta": r.get("widths"),
        "przebicia": {"metoda": "wierzcholki stroju w ciele glebiej niz 0.012; spoczynek, chod, bieg (dwa kroki), siodlo", "cialo_b": {**by(r["clip"]), "elementy": r["clip"]},
                      "kobieta_k3": {**by(r["clip_k"]), "elementy": r["clip_k"]}},
        "cialo_przez_tkanine": {"metoda": "punkty nog i stop ciala na zewnatrz spodnicy, baskiny albo plaszcza (promien od osi nogi)", **by(r["through"]), "elementy": r["through"]},
        "cialo_widoczne": {"metoda": "promienie z 16 stron co 0.03 studa: pierwsza trafiona scianka to cialo (bez glowy, szyi i dloni)", **by(r["seen"], ALL + ("sit", "draw")), "elementy": r["seen"]},
        "warstwa_w_warstwe": {"metoda": "pary przecinajacych sie trojkatow roznych czesci (bez zszytych i przypietych), na sylwetce kobiety", **by(r["cuts"]), "pary": r["cuts"]},
        "fryzury": r.get("wlosy", {}), "bron": r.get("bron", {})}
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(d, fh, ensure_ascii=False, indent=2)


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--templates", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--variant", default=VARIANT)
    ap.add_argument("--shots", default="", help="names from SHOTS: quick views, no checks")
    ap.add_argument("--cam", action="store_true")
    ap.add_argument("--layers", action="store_true", help="with --shots: also the checks")
    ap.add_argument("--fast", action="store_true")
    ap.add_argument("--only", default="", help="widoki,zblizenie,kamera,detale,suwaki,siodlo,wlosy,bron,mapy")
    ap.add_argument("--no-render", action="store_true")
    ap.add_argument("--hair", default="hair_k_crown")
    ap.add_argument("--colour", default="#6A3A22")
    a = ap.parse_args()
    build(a.variant, a.templates.rstrip("/") + "/", a.out, a)


if __name__ == "__main__":
    main()
