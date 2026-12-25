"""Outfit "Dama Dworu" (postac.dama_dworu): the court lady of a cold mountain kingdom, a woman's skin for every class, the
pair of the Nobleman (szlachcic.py: the same emerald, champagne silk, old gold and garnets, another cut). Modelled and
skinned on body B v3 (cialo_b.py), seen and judged on the woman's figure (cialo_k.Warp "k3").

Signature (from the player's camera, behind and above): a tall lace collar on gilded wires that opens round the head like
two shells, low in the middle for the hair, and under it a brocade panel that falls free from the shoulders to the hem in
two box pleats (a Watteau back) with the house's mountain rose: his lace rosette and his chain's garnet, embroidered large
under a crown. In front a pointed stomacher, a pearl and enamel girdle, the gown split over an embroidered underskirt.

Layers (one 1024 atlas):
  L1_Spodnia    hose, tight forearm sleeves, lace cuffs
  L2_Suknia     bodice, stomacher, gown, underskirt, back panel: one cloth, one set of weights
  L3_Rekawy     the paned puffs with their ribbons
  L4_Kolnierz   the lace collar, its band, pearls (UpperTorso only: rigid in the game)
  L5_Pas        girdle, its long end with the jewel, the book, the folded fan
  L6_Buty       riding boots, kid gloves

Cloth does not swing in the game, so nothing here has cape bones: from the hips down every sheet has skirt_w (the weights of
the gown's surface where the ray from the axis meets it) and settle() lays it over the legs and boots in every pose.

Versions (the code is the last one's; the earlier ones: git):
  v1a  one round fan of lace, an emerald panel with a champagne rose
  v1b  two shells of lace with a low middle, a champagne panel with an emerald rose
  v2   the chosen one finished
  v3   after the critic: the pleat between the legs is modelled and hangs in an arc, the back panel lifts as one sheet, gloves
       with fingers, darker openings in the lace, the skirt falls over the knees in the saddle

CLI: /tmp/bpyenv/bin/python -I tools/postac/stroje/dama_dworu.py --templates DIR --out DIR --variant v3
     [--shots front,back,...] quick views only [--cam] [--checks]  [--only widoki,...] [--no-render] [--lord v3_szlachcic.glb]
     env GLOWA_LIB = a folder with scipy (the head and the hairstyles)
"""

import json
import math
import os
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
from mathutils.kdtree import KDTree  # noqa: E402

import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402

import cialo_b  # noqa: E402
import lclib  # noqa: E402
import gwiezdna_suknia as D  # noqa: E402  gloves, hose, the right side's twins
import wladca_nocy_kit as Q  # noqa: E402
import szlachcic as S  # noqa: E402  (last: its G.build_piece)
import dama_dworu_kit as KD  # noqa: E402
import dama_dworu_malowanie as T  # noqa: E402
import uczen_akademii as U  # noqa: E402
from uczen_akademii import G, K, Piece, X, Y, Z, interp, lerp, ss, torso_w  # noqa: E402

ATLAS = K.ATLAS
VARIANT = "v3"
ALL = ("rest", "walk", "walk2", "run", "run2")
FIX = U.w_fixed
mirror = D.mirror
LEGS = ("LowerTorso", "LeftUpperLeg", "RightUpperLeg", "LeftLowerLeg", "RightLowerLeg", "LeftFoot", "RightFoot")


for _s, _q in (("linen", (0.90, 0.0, 0.0, 0.0)), ("silk", (0.60, 0.0, 0.0, 0.0)), ("leather", (0.58, 0.0, 0.0, 0.0)), ("metal", (0.40, 0.75, 0.0, 0.0)),
               ("thread", (0.62, 0.2, 0.0, 0.0)), ("bone", (0.32, 0.0, 0.0, 0.0)), ("gem", (0.18, 0.0, 0.0, 0.0))):
    if _s not in K.SLOTS:
        K.SLOTS.append(_s)
    K.SLOT_PROPS[_s] = _q


def first():
    return VARIANT == "v1a"


def radial(q):
    return Vector((q.x, q.y, 0)).normalized()


# ---------------------------------------------------------------------------------------------------------------
# the surfaces: the trunk (tailored to her waist) and the gown

TORSO = [(0.34, 0.672, 0.428, 0.00, 2.35), (0.52, 0.654, 0.412, 0.00, 2.3), (0.70, 0.670, 0.420, -0.004, 2.3), (0.95, 0.774, 0.460, -0.014, 2.35),
         (1.18, 0.852, 0.478, -0.022, 2.4), (1.38, 0.894, 0.468, -0.016, 2.45), (1.55, 0.872, 0.440, -0.008, 2.45), (1.68, 0.776, 0.398, 0.0, 2.35),
         (1.78, 0.610, 0.350, 0.01, 2.25), (1.87, 0.462, 0.318, 0.01, 2.1)]
SK_Z = [0.52, 0.30, 0.06, -0.20, -0.42, -0.74, -1.08, -1.42, -1.80]
SK_A = [0.664, 0.735, 0.790, 0.815, 0.885, 1.030, 1.170, 1.290, 1.400]
SK_B = [0.432, 0.520, 0.600, 0.680, 0.750, 0.860, 0.965, 1.055, 1.140]
SK_CY = [0.0, 0.015, 0.03, 0.045, 0.055, 0.07, 0.085, 0.10, 0.115]
SK_AMP = [0.004, 0.012, 0.022, 0.032, 0.042, 0.056, 0.068, 0.076, 0.082]
ZS = SK_Z[::-1]


def sk(z):
    return tuple(interp(z, ZS, q[::-1]) for q in (SK_A, SK_B, SK_CY, SK_AMP))


def on_torso(t, z, out=0.0):
    zs = [q[0] for q in TORSO]
    a, b, cy, n = (interp(z, zs, [q[k] for q in TORSO]) for k in (1, 2, 3, 4))
    x, y = G.se(math.radians(t), a + out, b + out, n)
    return Vector((x, y + cy, z))


def fold_at(t, z):
    """The gown's folds, the same on both sides: -1 .. 1."""
    d = abs((t + 90.0 + 180) % 360 - 180) / 180.0  # 0 in front, 1 behind
    return 0.80 * math.cos(2 * math.pi * (6.5 * d + 0.06 * math.sin(2.1 * z))) + 0.20 * math.cos(2 * math.pi * 11.0 * d + 1.1 + 0.6 * z)


def on_skirt(t, z, out=0.0, fold=None):
    a, b, cy, amp = sk(z)
    x, y = G.se(math.radians(t), a + out, b + out, 2.25)
    q = Vector((x, y + cy, z))
    q += radial(q) * amp * (fold_at(t, z) if fold is None else fold)
    lim = interp(z, [-0.64, -0.42, -0.30, 0.25, 0.56], [1.00, 0.735, 0.700, 0.695, 0.695]) + 0.5 * out  # room for the hands and the cuffs
    if abs(q.x) > lim:
        q.x = math.copysign(lerp(lim, abs(q.x), ss(0.24, 0.46, abs(q.y))), q.x)
    return q


BAND = ((0.24, 0.045), (0.50, 0.045))  # how wide the cloth passes from one leg to the other: in front, behind; at the hips, at the hem
SHIN = (0.50, 0.60)  # how much of it follows the shins: in front, behind (a kicked back boot lifts the hem)


def top4(w):
    """The game keeps four bones to a point: the same choice as in the export, so that settle() sees what the game shows."""
    q = sorted(((b, v) for b, v in w.items() if v > 1e-3), key=lambda kv: -kv[1])[:4]
    t = sum(v for _, v in q)
    return {b: v / t for b, v in q}


def skirt_w(p, back=None, shin=None):
    """The skin of every sheet of the skirt: the weights of the gown's surface where the ray from the axis meets it, so that
    two sheets one over the other move as one cloth."""
    a, b, cy, _ = sk(p.z)
    d = Vector((p.x, p.y - cy, 0))
    d = d.normalized() if d.length > 1e-6 else Vector((0, -1, 0))
    r = (abs(d.x / a) ** 2.25 + abs(d.y / b) ** 2.25) ** (-1 / 2.25)
    q = Vector((d.x * r, d.y * r + cy, p.z))
    front = ss(0.10, -0.35, d.y)
    k = 0.20 * ss(0.3, 0.85, abs(d.x)) * (1 - front)
    low = ss(-0.40, -0.95, p.z)  # lower down the boots stand close to the middle: the cloth between them is narrow
    w = K.w_trunk(q, lerp(lerp(*(back or BAND[1]), low), lerp(*BAND[0], low), front), lerp(shin or SHIN[1], SHIN[0], front))
    out = {b_: v * (1 - k) if "Leg" in b_ else v for b_, v in w.items()}
    out["LowerTorso"] = out.get("LowerTorso", 0.0) + sum(v * k for b_, v in w.items() if "Leg" in b_)
    return top4(out)


PANEL_BAND = (0.60, 0.55)  # the back panel passes from leg to leg over most of its width: it lifts as one sheet, without a crease


PANEL_SHIN = (1.0, 0.60, 0.08, 0.45)  # its middle rises with the kicked back shin (or the boot comes through it), its edges like the gown


def panel_w(p):
    return skirt_w(p, PANEL_BAND, lerp(*PANEL_SHIN[:2], ss(*PANEL_SHIN[2:], abs(p.x))))


def table_w(p, w):
    """The skin of a sheet given point by point (rows x columns): the pleat's layers lie too close to tell them by place."""
    pts = [q.copy() for row in p.rows for q in row]
    flat = [v for row in w for v in row]
    kd = KDTree(len(pts))
    for i, q in enumerate(pts):
        kd.insert(q, i)
    kd.balance()
    return lambda q: flat[kd.find(q)[1]]


# ---------------------------------------------------------------------------------------------------------------
# L1


def under():
    L, pcs = "L1_Spodnia", []
    for p in D.legs():
        p.layer, p.style = L, "hose" if p.name != "trousers_seat" else "hose_seat"
        p.name = p.name.replace("trousers", "hose")
        p.share = "hose" if "seat" not in p.name else None
        if p.share:  # the top ring stood inside the hips; the seat covers the join
            p.rows = p.rows[:-1]
            p.measure()
        pcs.append(p)
    # the tight forearm sleeve and the lace that falls over the glove's cuff
    wt = K.w_arm("Left")
    rows = [G.ring(U.sleeve_centre(1.0, z), a, b, 2.2, 12) for z, a, b in ((0.34, 0.226, 0.232), (0.46, 0.222, 0.230), (0.60, 0.224, 0.232), (0.76, 0.226, 0.236))]
    p = Piece("forearm_Left", L, "linen", "forearm", wt, rows=rows, closed=True)
    pcs += [p, mirror(p)]
    N, rows = 24, []
    for j, (z, r_, amp) in enumerate(((0.52, 0.236, 0.0), (0.45, 0.268, 0.010), (0.35, 0.318, 0.022), (0.255, 0.360, 0.028))):
        row = []
        for i in range(N):
            t = math.pi / 2 + 2 * math.pi * i / N
            w = math.cos(math.pi * i)
            x, y = G.se(t, r_ + amp * w, r_ + amp * w, 2.1)
            if x < 0:  # flat towards the hip
                x *= lerp(1.0, 0.66, j / 3)
            c = U.sleeve_centre(1.0, z)
            row.append(Vector((c.x + x, c.y + y, z - (0.030 * (w * 0.5 + 0.5) if j == 3 else 0.0) - 0.05 * j / 3 * max(0.0, x / r_))))
        rows.append(row)
    p = S.table_uv(Piece("cuff_Left", L, "linen", "lace_cuff", FIX({"LeftLowerArm": 1.0}), rows=rows, closed=True, inside=Vector((0.96, 0, 0.5)),
                         double={"thick": 0.010, "style": "lace_in", "slot": "linen", "density": 0.35}), 2)
    m = mirror(p)
    m.uvmode, m.u_col, m.v_row, m.squeeze = p.uvmode, p.u_col, p.v_row, p.squeeze
    return pcs + [p, m]


# ---------------------------------------------------------------------------------------------------------------
# L2 the dress


def bodice():
    L = "L2_Suknia"
    rows = [G.ring(Vector((0, cy, z)), a, b, n, 28) for z, a, b, cy, n in TORSO]
    pcs = [Piece("bodice", L, "linen", "bodice", torso_w, rows=rows, closed=True, inside=Vector((0, 0, 1.1)))]
    # the stomacher: a stiff plate from the breast to a point under the waist
    rows, C = [], 9
    for z, h in ((0.10, 0.030), (0.22, 0.090), (0.40, 0.150), (0.62, 0.200), (0.86, 0.262), (1.12, 0.330), (1.34, 0.375), (1.47, 0.385)):
        row = []
        for i in range(C):
            u = 2 * i / (C - 1) - 1
            x = h * u
            if z >= 0.34:
                a, b, cy, n = (interp(z, [q[0] for q in TORSO], [q[k] for q in TORSO]) for k in (1, 2, 3, 4))
                y = cy - b * (1 - (abs(x) / a) ** n) ** (1 / n) - 0.026
            else:
                a, b, cy, _ = sk(z)
                y = cy - b * (1 - (abs(x) / a) ** 2.25) ** (1 / 2.25) - 0.050
            row.append(Vector((x, y - 0.012 * (1 - abs(u)), z - 0.03 * (1 - u * u) * (z > 1.4))))
        rows.append(row)
    pcs.append(Piece("stomacher", L, "silk", "stomacher", torso_w, rows=rows, closed=False, inside=Vector((0, 0, 1.0)),
                     double={"thick": 0.020, "style": "stomacher", "slot": "silk", "rim_only": True}))
    pcs[-1].weights = lambda q: torso_w(q)
    return pcs


def opening(z):
    """Half the gown's opening in front, degrees."""
    return interp(z, [-1.7, -1.2, -0.7, -0.2, 0.2, 0.52], [45.0, 38.0, 30.0, 22.0, 14.0, 7.0])


def panel_deg(z):
    """Half the back panel's width on the skirt, degrees."""
    return interp(z, [-1.8, -1.2, -0.6, 0.0, 0.3], [48.0, 49.0, 50.0, 47.0, 42.0])


def gown_hem(t):
    d = abs((t + 90.0 + 180) % 360 - 180) / 180.0
    return -1.60 - 0.08 * ss(0.45, 1.0, d) + 0.16 * ss(0.36, 0.20, d) + 0.02 * fold_at(t, -1.4)


GV = [0.0, 0.055, 0.20, 0.36, 0.52, 0.68, 0.84, 1.0]


def gown():
    """The left half, from the opening in front to under the back panel."""
    C, rows, F = 21, [], []
    for v in GV:
        row, f2 = [], []
        for i in range(C):
            u = i / (C - 1)
            z = 0.0
            for _ in range(4):  # the angle hangs on the height and the hem on the angle
                t = lerp(-90 + opening(z), 90 - panel_deg(z) + 11.0, u)
                z = lerp(gown_hem(t), 0.50, v)
            row.append(on_skirt(t, z))
            f2.append(fold_at(t, z) * ss(0.5, 0.0, z))
        rows.append(row)
        F.append(f2)
    return Piece("gown_Left", "L2_Suknia", "linen", "gown", skirt_w, rows=rows, closed=False, fold=F, inside=Vector((0.1, 0.03, -0.4)),
                 double={"thick": 0.022, "style": "lining", "slot": "silk", "density": 0.40})


# The pleat in the middle of the underskirt, from its right lip to its left one: (sideways, how deep it lies, the left leg's
# share); the first and the last column are the edges of its emerald facings. At rest it is folded away behind the lips; in the stride the shares pull it out into the gown's side between the legs,
# and the sideways steps stay as its folds. (The middle keeps close to x = 0: there the leading leg passes it.)
PLEAT = [(-0.072, 0.0, 0.0), (-0.012, 0.0, 0.0), (-0.150, 0.092, 0.08), (0.006, 0.140, 0.24), (0.0, 0.180, 0.50), (-0.006, 0.140, 0.76), (0.150, 0.092, 0.92), (0.012, 0.0, 1.0), (0.072, 0.0, 1.0)]
SIDE = [1.0, 0.80, 0.61, 0.43, 0.26, 0.11]  # the embroidered halves, from the tucked edge to the lip
PLEAT_TOP = (-1.0, -0.20)  # over this height the pleat closes: at the thighs there is no room for it
SAG = 0.45  # how much of the hips the pleat's middle keeps: its hem hangs in an arc instead of a straight line from foot to foot


def underskirt():
    """The embroidered front between the gown's edges, its sides tucked under them, an inverted pleat in its middle."""
    cols = [(-u, None) for u in SIDE] + [(0.0, k) for k in range(len(PLEAT))] + [(u, None) for u in SIDE[::-1]]
    rows, F, W_ = [], [], []
    for v in GV:
        row, f2, wr = [], [], []
        for u, k in cols:
            z = lerp(-1.68 + 0.03 * u * u, 0.46, v)
            f = 0.55 * math.cos(2 * math.pi * 3.0 * u) * ss(0.2, -0.6, z)
            if k is None:
                q = on_skirt(-90 + u * (opening(z) + 15.0), z, lerp(-0.055, -0.010, ss(-0.1, 0.35, z)), fold=-0.55 + 0.45 * f)
                w = skirt_w(q)
            else:
                x, dp, s = PLEAT[k]
                open_ = lerp(1.0, 0.12, ss(*PLEAT_TOP, z))
                bell = 4 * s * (1 - s)
                q = on_skirt(-90, z + 0.012 * bell, lerp(-0.055, -0.010, ss(-0.1, 0.35, z)), fold=-0.55 + 0.45 * f)
                q += Vector((x * (open_ if 0 < k < len(PLEAT) - 1 else lerp(1.0, 0.25, ss(-1.0, 0.30, z))), dp * open_, 0))
                w = {}
                for side, m in (("Left", s), ("Right", 1 - s)):
                    for b_, x_ in skirt_w(Vector((0.3 if side == "Left" else -0.3, q.y, z))).items():
                        w[b_] = w.get(b_, 0.0) + x_ * m
                keep = SAG * bell
                sh = {}
                for b_, x_ in w.items():  # the pleat's middle leaves the shins alone
                    to = b_.replace("Lower", "Upper") if b_.endswith("LowerLeg") else b_
                    sh[b_] = sh.get(b_, 0.0) + x_ * (1 - (bell if to != b_ else 0.0)) * (1 - (keep if "Leg" in b_ else 0.0))
                    if to != b_:
                        sh[to] = sh.get(to, 0.0) + x_ * bell * (1 - keep)
                sh["LowerTorso"] = sh.get("LowerTorso", 0.0) + sum(x_ for b_, x_ in w.items() if "Leg" in b_) * keep
                w = top4(sh)
                f = 0.0
            row.append(q)
            f2.append(f)
            wr.append(w)
        rows.append(row)
        F.append(f2)
        W_.append(wr)
    p = Piece("underskirt", "L2_Suknia", "silk", "underskirt", skirt_w, rows=rows, closed=False, fold=F, inside=Vector((0, 0.1, -0.5)),
              double={"thick": 0.018, "style": "under_in", "slot": "linen", "density": 0.45})
    p.table, p.folded = W_, range(len(SIDE), len(cols) - len(SIDE))
    p.weights = table_w(p, W_)
    return p


PU = [-1.0, -0.86, -0.70, -0.555, -0.50, -0.445, -0.24, -0.040, 0.0, 0.040, 0.24, 0.445, 0.50, 0.555, 0.70, 0.86, 1.0]
PR = [0.0, 0.62, 0.90, 0.80, 0.02, 0.80, 0.98, 1.0, 1.0, 1.0, 0.98, 0.80, 0.02, 0.80, 0.90, 0.62, 0.0]  # two box pleats and a flat middle
PZ = [1.735, 1.60, 1.38, 1.10, 0.80, 0.50, 0.20, -0.12, -0.45, -0.80, -1.15, -1.55, -1.72]
PANEL_TOP, PANEL_WAIST = 0.400, 0.410


def panel_pt(k, z, out=0.0):
    u, r = PU[k], PR[k]
    w = panel_deg(z)
    t = 90.0 - u * w
    low = on_skirt(t, z, 0.040 + out, fold=lerp(1.0, 0.80, r) + 0.0)
    low += radial(low) * (0.075 * r * ss(0.4, -0.9, z))
    if z < -0.10:
        return low
    # above the hips it hangs free, straight from the shoulders to the fullest part of the skirt
    y0 = on_torso(90, 1.70).y + 0.045
    y1 = on_skirt(90, -0.10, 0.040, fold=1.0).y + 0.02
    y = lerp(y1, y0, ss(-0.25, 1.95, z)) - 0.050 * u * u + 0.055 * (r - 0.4) * ss(1.76, 1.30, z) + out
    x = u * interp(z, [-0.10, 0.5, 1.2, 1.735], [abs(on_skirt(90 - panel_deg(-0.1), -0.1).x), PANEL_WAIST, PANEL_WAIST, PANEL_TOP])
    return Vector((x, y, z)).lerp(low, ss(0.32, -0.10, z))


def panel(body_):
    rows, F = [], []
    bvh = K.grid_bvh(body_)
    for z in PZ[::-1]:
        row = []
        for k in range(len(PU)):
            zz = z - (0.045 * (1 - PU[k] ** 2) if z < -1.4 else 0.0) + 0.03 * PU[k] ** 2 * (z > 1.7)
            q = panel_pt(k, zz)
            h = bvh.ray_cast(Vector((q.x, 3.0, q.z)), -Y, 3.0)
            if h[0] is not None and h[0].y > 0:
                q.y = max(q.y, h[0].y + 0.036)
            row.append(q)
        rows.append(row)
        F.append([(2 * r - 1) * 0.9 for r in PR])

    wt = panel_w
    return Piece("panel", "L2_Suknia", "linen", "panel", wt, rows=rows, closed=False, fold=F, inside=Vector((0, 0.0, 0.0)),
                 double={"thick": 0.022, "style": "panel_in", "slot": "silk", "density": 0.35})


# ---------------------------------------------------------------------------------------------------------------
# L3 the sleeves


def sleeves():
    L, pcs = "L3_Rekawy", []
    wt = K.w_arm("Left")

    def pr(rows):
        zs = [q[0] for q in rows]
        while math.sin(math.pi * (zs[-1] - zs[0]) / (zs[-1] - zs[0])) < 0:  # puff() takes a root of this sine: rounding must not leave it under zero
            zs[-1] += 1e-4
        return [(z, (i + o) / 2, (o - i) / 2, b) for z, (_, i, o, b) in zip(zs, rows)]
    pcs += S.puff("puff_Left", L, (0, 0), pr([(1.02, 0.745, 1.190, 0.240), (1.12, 0.735, 1.300, 0.325), (1.30, 0.735, 1.385, 0.385), (1.50, 0.725, 1.350, 0.360),
                                              (1.66, 0.700, 1.190, 0.265), (1.745, 0.700, 1.020, 0.160)]), 9, wt, share=0.56, bulge=0.030, skip=(4, 5), seed=3, phase=0.0)
    pcs += S.puff("pufb_Left", L, (0, 0), pr([(0.72, 0.735, 1.185, 0.244), (0.80, 0.720, 1.235, 0.280), (0.90, 0.720, 1.240, 0.285), (0.98, 0.735, 1.195, 0.250)]),
                  8, wt, share=0.50, bulge=0.018, skip=(4,), seed=5, phase=0.0)
    for p in pcs:
        if p.name.endswith("_silk"):
            p.caps = (None, None) if p.name.startswith("pufb") else p.caps  # its pole stood inside the arm, under the ribbon
    for k, (z, a, h) in enumerate(((1.00, 0.222, 0.090), (0.715, 0.214, 0.080))):
        pcs.append(S.ringband(f"ribbon_Left_{k}", L, (0.965, 0), z, a, a * 1.06, h, "ribbon", wt, count=12, out=0.016))
    # the knot of the ribbon on the outer side, a garnet in it
    for k, z in enumerate((1.00,)):
        c = Vector((1.205, 0.0, z))
        for s in (-1, 1):
            rows = []
            for d, h in ((0.0, 0.022), (0.075, 0.055), (0.135, 0.030)):
                rows.append([c + Vector((0.012 + 0.018 * math.sin(q), s * d + 0.004, h * math.cos(q) - 0.02 * d)) for q in [2 * math.pi * i / 5 for i in range(5)]])
            pcs.append(Piece(f"bow_Left_{s}", L, "silk", "ribbon_plain", wt, rows=rows, closed=True, uvmode="norm", caps=(None, c + Vector((0.012, s * 0.145, -0.01))), share="bow", inside=c + Vector((0.01, s * 0.07, 0))))
    for p in pcs:
        p.layer = L
        if p.slot == "gold":
            p.slot = "metal"
    return pcs + [mirror(p) for p in pcs]


# ---------------------------------------------------------------------------------------------------------------
# L4 the collar

EDGE = {  # degrees from the nape: (radius, height) of the lace's edge
    "v1a": ([0, 18, 40, 70, 100, 126, 150], [0.98, 1.06, 1.20, 1.28, 1.12, 0.90, 0.72], [2.34, 2.46, 2.70, 2.74, 2.44, 2.12, 1.94]),
    "v2": ([0, 13, 28, 50, 76, 102, 126, 150], [0.72, 0.80, 1.20, 1.52, 1.50, 1.20, 0.92, 0.72], [2.03, 2.10, 2.62, 3.04, 2.96, 2.52, 2.13, 1.93])}


def wing(t):
    c = abs(((t - 90.0) + 180) % 360 - 180)
    cs, r, z = EDGE["v1a" if first() else "v2"]
    return soft(c, cs, r), soft(c, cs, z)


def soft(x, xs, ys):
    return sum(interp(x + d, xs, ys) for d in (-6, -4, -2, 0, 2, 4, 6)) / 7


def bead(name, c, r, layer, wt, style="pearl", slot="bone", n=5, share="bead"):
    return Piece(name, layer, slot, style, wt, rows=G.lathe(c - Z * r * 0.5, Z, [(r * 0.86, 0.0), (r * 0.86, r)], n), closed=True, uvmode="norm",
                 caps=(c - Z * r, c + Z * r), inside=c, share=share)


def collar(hb):
    S.wing, S.LACE_N = wing, 13
    pcs = S.lace_collar(hb)
    lace = pcs[0]
    for p, n in zip(pcs, ("lace", "lace_in", "stand")):
        p.name = n
        p.share = "lace" if n != "stand" else None
    top = lace.rows[-1]
    for k in range(S.LACE_N):
        q = top[k * S.LACE_SUB + S.LACE_SUB // 2]
        pcs.append(bead(f"collar_pearl_{k}", q + Z * 0.010, 0.034, "L4_Kolnierz", "UpperTorso"))
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# L5 the girdle and what hangs from it


def girdle_z(t):
    f = max(0.0, -math.sin(math.radians(t)))
    return 0.47 - 0.24 * f ** 3.2


def girdle_pt(t, dz=0.0, out=0.0):
    z = girdle_z(t) + dz
    k = ss(0.44, 0.52, z)
    return on_skirt(t, z, out + 0.028, fold=1.0).lerp(on_torso(t, z, out + 0.028), k)


def girdle(gw, uw):
    L, pcs = "L5_Pas", []
    rows = [[], [], [], []]
    for i in range(30):
        t = 90 + 360 * i / 30
        for k, (o, dz) in enumerate(((-0.016, -0.066), (0.022, -0.058), (0.022, 0.058), (-0.016, 0.066))):
            rows[k].append(girdle_pt(t, dz, o))
    pcs.append(Piece("girdle", L, "metal", "girdle", torso_w, rows=rows, closed=True, inside=Vector((0, 0, 0.45))))
    # the clasp at the point: the rose, small
    c = girdle_pt(-90, 0.0, 0.030)
    c.y = min(c.y, -0.60 - 0.0)
    o = Vector((0, -1, 0.05)).normalized()
    pcs += jewel("clasp", c, o, 0.112, torso_w, L)

    # the long end down the underskirt: a pearl string and a pomander
    def on_under(x, z, out):
        h = uw.bvh.ray_cast(Vector((x, -3.0, z)), Y, 4.0)
        return (h[0] if h[0] is not None else on_skirt(-90, z)) + Vector((0, -out, 0))
    # (it falls over her right thigh: in the middle the stride closes the cloth round it)
    c = on_under(-0.160, -0.53, 0.085)
    dw = FIX(uw(c))
    pcs.append(Piece("drop_pomander", L, "metal", "pomander", dw, rows=G.lathe(c - Z * 0.085, Z, [(0.045, 0.0), (0.088, 0.045), (0.092, 0.10), (0.050, 0.150)], 8), closed=True,
                     uvmode="norm", caps=(c - Z * 0.10, c + Z * 0.085), inside=c))
    pcs.append(Piece("drop_tassel", L, "thread", "tassel", dw, rows=G.lathe(c - Z * 0.095, -Z, [(0.020, 0.0), (0.036, 0.03), (0.026, 0.055), (0.046, 0.17)], 6), closed=True, uvmode="norm",
                     caps=(None, c - Z * 0.265), inside=c - Z * 0.15))

    def on_gown(t, z, out):
        d = U.outward(t)
        c0 = Vector((0, sk(z)[2], z))
        h = gw.bvh.ray_cast(c0 + d * 3.0, -d, 3.0)
        return (h[0] if h[0] is not None else on_skirt(t, z)) + d * out

    def hold(q0, wt):  # a hanging thing moves as one piece
        w = wt(q0)
        return FIX(w)
    # her left: the girdle book, bound in garnet velvet, clasped in gold
    t = -52.0
    q = on_gown(t, -0.34, 0.085)
    w = hold(q, gw)
    o = Vector((q.x * 0.9, q.y * 1.1, 0.0)).normalized()
    a = Z.cross(o).normalized()
    up = (Z + o * 0.12).normalized()

    def box(name, c, wx, wy, wz, style, slot, share=None):
        n = a.cross(up)
        vs = [c + a * (sx * wx) + n * (sy * wy) + up * (sz * wz) for sz in (-1, 1) for sy in (-1, 1) for sx in (-1, 1)]
        return Piece(name, L, slot, style, w, verts=vs, faces=[(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], inside=c, share=share)
    pcs.append(box("book_pages", q, 0.092, 0.030, 0.128, "pages", "linen"))
    for k, s in enumerate((-1, 1)):
        n = a.cross(up)
        pcs.append(box(f"book_cover_{k}", q + n * (0.037 * s), 0.105, 0.009, 0.143, "book", "leather", "book"))
    pcs.append(box("book_spine", q - a * 0.100, 0.012, 0.044, 0.143, "book_spine", "leather"))
    pcs.append(box("book_clasp", q + a * 0.100, 0.014, 0.049, 0.026, "gold", "metal"))
    # her right: the folded fan, gilded sticks and a tassel
    t = 232.0
    q = on_gown(t, -0.30, 0.060)
    w = hold(q, gw)
    o = Vector((q.x * 0.9, q.y * 1.1, 0.0)).normalized()
    a, up = Z.cross(o).normalized(), (Z + o * 0.10).normalized()
    n = a.cross(up)
    rows = []
    for h, wx, wy in ((-0.27, 0.074, 0.034), (-0.26, 0.082, 0.040), (0.10, 0.046, 0.026), (0.21, 0.030, 0.022)):
        rows.append([q + a * (x * wx) + n * (y * wy) + up * h for x, y in ((-1, 0), (-0.72, -1), (-0.24, -0.45), (0.24, -1), (0.72, -0.45), (1, 0), (0.72, 1), (0.24, 0.45), (-0.24, 1), (-0.72, 0.45))])
    pcs.append(Piece("fan", L, "silk", "fan", w, rows=rows, closed=True, caps=(q - up * 0.262, q + up * 0.225), inside=q))
    tp = q + up * 0.20
    pcs.append(Piece("fan_tassel", L, "thread", "tassel_garnet", w, rows=G.lathe(tp + o * 0.035, -Z + a * 0.25, [(0.012, 0.0), (0.028, 0.02), (0.020, 0.04), (0.036, 0.14)], 5), closed=True, uvmode="norm",
                     caps=(None, tp + o * 0.035 + (-Z + a * 0.25) * 0.15), inside=tp - Z * 0.07 + o * 0.03))
    return pcs


def hang(name, a, b, layer, wt, sag=0.02, r=0.014, n=5, style="chainlinks", slot="metal", out=None):
    """A chain or a string of pearls from a to b, hugging what lies under it."""
    out = out or radial((a + b) / 2)
    path = [a.lerp(b, k / (n - 1)) + out * (sag * math.sin(math.pi * k / (n - 1))) for k in range(n)]
    return Piece(name, layer, slot, style, wt, rows=G.tube_rows(path, r, 4, closed_path=False), closed=True, uvmode="norm", inside=path[n // 2], share=None if slot == "bone" else "chain")


def clear_skirt(body, group, sheets, d, margin=0.012, step=0.015, most=0.30):
    """Moves a hanging thing (its pieces, as one) along d until no pose drives a skirt through it."""
    fr = K.pose_frames(body, (), ALL)
    cloth = []
    for _, mats in fr:
        vs, fs = [], []
        for p in sheets:
            n, C = len(vs), len(p.rows[0])
            vs += [K.deform(q, p.weights(q), mats) for row in p.rows for q in row]
            fs += [(n + j * C + i, n + j * C + i + 1, n + (j + 1) * C + i + 1, n + (j + 1) * C + i) for j in range(len(p.rows) - 1) for i in range(C - 1)]
        cloth.append(BVHTree.FromPolygons(vs, fs))

    def pts(p):
        return [q for r in p.rows for q in r] if p.kind == "grid" else p.verts

    def hits(o):
        for (_, mats), bvh in zip(fr, cloth):
            for p in group:
                for q in pts(p):
                    w = p.weights(q)
                    a, b = K.deform(q + o, w, mats), K.deform(q + o + d * 0.4, w, mats)
                    e = (b - a).normalized()
                    if bvh.ray_cast(a - e * margin, e, 0.35)[0] is not None:
                        return True
        return False
    k = 0
    while k * step < most and hits(d * (k * step)):
        k += 1
    o = d * (k * step)
    for p in group:
        if p.kind == "grid":
            p.rows = [[q + o for q in r] for r in p.rows]
        else:
            p.verts = [q + o for q in p.verts]
        p.inside = p.inside + o
        p.caps = tuple(c + o if c is not None else None for c in p.caps)
        p.measure()
    print("  clear", group[0].name, round(k * step, 3))
    return o


def neck(under_, pn):
    """The pearls over the breast with a drop, and the brooch that gathers the back panel's pleats under the collar."""
    L, bvh = "L5_Pas", K.grid_bvh(under_)
    path = []
    for k in range(13):
        u = k / 6 - 1
        q = Vector((0.36 * u, -3.0, 1.20 + 0.50 * abs(u) ** 1.7))
        h = bvh.ray_cast(q, Y, 4.0)
        path.append((h[0] if h[0] is not None else Vector((q.x, -0.4, q.z))) - Y * 0.026)
    chest = FIX({"UpperTorso": 1.0})
    pcs = [Piece("necklace", L, "bone", "pearl_string", chest, rows=G.tube_rows(path, 0.021, 4, closed_path=False), closed=True, uvmode="norm", inside=path[6])]
    c = path[6] - Y * 0.014 - Z * 0.075
    pcs += jewel("necklace_rose", c, Vector((0, -1, 0.06)).normalized(), 0.080, chest, L)
    pcs.append(Piece("necklace_drop", L, "bone", "pearl", chest, rows=G.lathe(c - Z * 0.075 - Y * 0.01, -Z, [(0.008, 0.0), (0.032, 0.045), (0.026, 0.070)], 6), closed=True, uvmode="norm",
                     caps=(None, c - Z * 0.165 - Y * 0.01), inside=c - Z * 0.12, share="drop"))
    C = len(pn.rows[0]) // 2
    q = pn.rows[-2][C].lerp(pn.rows[-1][C], 0.15) + Y * 0.030
    pcs += jewel("brooch", q, Vector((0, 1, 0.10)).normalized(), 0.135, chest, L)
    for k in (-1, 0, 1):
        a = q + Vector((0.055 * k, 0.012, -0.125 + 0.02 * abs(k)))
        ln = 0.13 if k else 0.17
        pcs.append(Piece(f"brooch_drop_{k + 1}", L, "bone", "pearl", chest, rows=G.lathe(a, -Z, [(0.007, 0.0), (0.030, ln * 0.55), (0.025, ln * 0.80)], 6), closed=True, uvmode="norm",
                         caps=(None, a - Z * ln), inside=a - Z * ln * 0.6, share="drop"))
    return pcs


def jewel(name, c, o, r, wt, L, n=16):
    """The house's rose as a jewel: eight petals of gold round a garnet."""
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n
        pts.append((r * (1.0 if i % 2 == 0 else 0.80) * math.cos(a), r * (1.0 if i % 2 == 0 else 0.80) * math.sin(a)))
    v, f = G.prism(pts, 0.030, c, G.mat_look(o), dome=0.010)
    out = [Piece(name, L, "metal", "rose_plate", wt, verts=v, faces=f, inside=c, share="rose_plate")]
    q = c + o * 0.022
    out.append(Piece(name + "_stone", L, "gem", "stone", wt, rows=G.lathe(q, o, [(r * 0.46, 0.0), (r * 0.36, 0.022)], 8), closed=True, uvmode="norm", caps=(None, q + o * 0.036), inside=q, share="stone"))
    return out


# ---------------------------------------------------------------------------------------------------------------
# L6


# the glove's columns as (across, fore and aft) on its ring, from the middle of the palm forwards; FINGERS: the grooves between
# the four fingers on the back of the hand and the one in the palm
HAND = [(-1, 0.0), (-1, -0.55), (-0.55, -1), (0.45, -1), (1, -0.78), (1, -0.50), (1, -0.25), (1, 0.0), (1, 0.25), (1, 0.50), (1, 0.78), (0.45, 1), (-0.55, 1), (-1, 0.55)]
FINGERS = (5, 7, 9)
TIPS = {4: 0.030, 6: 0.0, 8: -0.004, 10: 0.034}  # the first and the last finger are shorter


def hand(p):
    """The kid glove with fingers: the same shell, its columns laid so that three of them sink between the fingers."""
    rows = []
    for j, row in enumerate(p.rows):
        c = sum(row, Vector()) / len(row)
        hx, hy = max(abs(q.x - c.x) for q in row), max(abs(q.y - c.y) for q in row)
        k = ss(0.02, -0.16, c.z)
        out = []
        for i, (fx, fy) in enumerate(HAND):
            d, best = Vector((fx * hx, fy * hy, 0)).normalized(), None
            for a, b in zip(row, row[1:] + row[:1]):  # where the ray meets the ring
                e, f = b - a, a - c
                den = d.x * e.y - d.y * e.x
                if abs(den) < 1e-9:
                    continue
                t, u = (f.x * e.y - f.y * e.x) / den, (f.x * d.y - f.y * d.x) / den
                if t > 0 and -1e-6 <= u <= 1 + 1e-6:
                    best = (t, a.z + e.z * u)
            q = Vector((c.x + d.x * best[0], c.y + d.y * best[0], best[1]))
            if i in FINGERS:
                q -= d * 0.026 * k
                q.z += 0.045 * (j == 0)
            elif i in TIPS:
                q += d * 0.012 * k
                q.z += TIPS[i] * (j == 0)
            out.append(q)
        rows.append(out)
    p.rows = rows
    p.measure()


def boots_gloves(body):
    pcs, L = [], "L6_Buty"
    for p in D.boots_gloves(body):
        if p.name.startswith("boot"):
            pcs.append(p)
        elif p.name == "glove_Left":
            hand(p)
            pcs += [p, mirror(p)]
            # the thumb lies along the first finger
            row = min(p.rows, key=lambda r: abs(r[0].z + 0.15))
            y0, x0 = min(q.y for q in row), sum(q.x for q in row) / len(row)
            path = [Vector((x0 - 0.02, y0 + 0.045, 0.015)), Vector((x0 - 0.035, y0 - 0.012, -0.075)), Vector((x0 - 0.045, y0 - 0.022, -0.165)), Vector((x0 - 0.050, y0 - 0.006, -0.225))]
            rows = [[c + Vector((math.cos(a) * w, math.sin(a) * w * 0.9, 0)) for a in [2 * math.pi * i / 6 for i in range(6)]] for c, w in zip(path[::-1], (0.044, 0.062, 0.064, 0.050))]
            t = Piece("glove_thumb_Left", L, "leather", "glove_thumb", "LeftHand", rows=rows, closed=True, uvmode="norm", caps=(path[-1] - Z * 0.040, None), inside=path[2], share="thumb")
            pcs += [t, mirror(t)]
        elif p.name.startswith("glove_button"):
            pcs.append(p)
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# fitting: the skirts over the legs and the boots in every pose


def settle(body, sheets, legs, rounds=22, cap=0.34):
    """Moves the points of the sheets out (in rest space, away from the axis) until no pose drives a leg or a boot through
    them: every quad is sampled, the posed sample looks outwards along its posed normal and must meet no leg on that way."""
    fr = K.pose_frames(body, LEGS, ALL)
    trees, mats_ = [], []
    for bv, mats in fr:
        vs, fs = [], []
        for p in legs:
            wt = p.weights if callable(p.weights) else FIX({p.weights: 1.0})
            n, C = len(vs), len(p.rows[0])
            vs += [K.deform(q, wt(q), mats) for row in p.rows for q in row]
            fs += [(n + j * C + i, n + j * C + (i + 1) % C, n + (j + 1) * C + (i + 1) % C, n + (j + 1) * C + i) for j in range(len(p.rows) - 1) for i in range(C)]
            for j, cap_ in ((0, p.caps[0]), (len(p.rows) - 1, p.caps[1])):
                if cap_ is not None:
                    vs.append(K.deform(cap_, wt(cap_), mats))
                    fs += [(n + j * C + i, n + j * C + (i + 1) % C, len(vs) - 1) for i in range(C)]
        trees.append([BVHTree.FromPolygons(vs, fs)] + list(bv.values()))
        mats_.append(mats)
    S_ = 3
    for p in sheets:
        R, C = len(p.rows), len(p.rows[0])
        margin = p.gap
        deep = (p.double or {}).get("thick", 0.0)
        base = [[q.copy() for q in r] for r in p.rows]
        moved = np.zeros((R, C))
        w = [[p.weights(q) for q in r] for r in p.rows]
        for it in range(rounds):
            need, worst = np.zeros((R, C)), 0.0
            for tr, mats in zip(trees, mats_):
                g = [[K.deform(q, w[j][i], mats) for i, q in enumerate(r)] for j, r in enumerate(p.rows)]
                o = [[(K.deform(q + radial(q), w[j][i], mats) - g[j][i]).normalized() for i, q in enumerate(r)] for j, r in enumerate(p.rows)]
                for jj in range((R - 1) * S_ + 1):
                    for ii in range((C - 1) * S_ + 1):
                        a, b = min(jj // S_, R - 2), min(ii // S_, C - 2)
                        s, t = jj / S_ - a, ii / S_ - b
                        ks = ((a, b, (1 - s) * (1 - t)), (a, b + 1, (1 - s) * t), (a + 1, b, s * (1 - t)), (a + 1, b + 1, s * t))
                        q = sum((g[x][y] * k for x, y, k in ks), Vector())
                        d = sum((o[x][y] * k for x, y, k in ks), Vector()).normalized()
                        st = q - d * (deep + margin)
                        low = 0.0
                        for tree in tr:
                            e, far = st, 0.0
                            for _ in range(4):
                                h, n, _, dist = tree.ray_cast(e, d, 0.55 - far)
                                if h is None:
                                    break
                                far += dist + 1e-4
                                if n.dot(d) > 0.02:
                                    low = max(low, far)
                                e = h + d * 1e-4
                        if low > 0:
                            worst = max(worst, low)
                            for x, y, k in ks:
                                if k > 0.12:
                                    need[x, y] = max(need[x, y], low * min(1.0, 1.3 * k))
            if it in (0, rounds - 1) or worst < 0.003:
                print(f"  settle {p.name} {it}: worst {worst:.3f}, points {int((need > 0).sum())}, moved at most {moved.max():.3f}")
            if worst < 0.003:
                break
            moved = np.minimum(moved + need * 0.6, cap)
            for i in getattr(p, "folded", ()):  # the pleat stands between the legs, not over them: it goes with its lips
                moved[:, i] = np.minimum(moved[:, i], moved[:, len(SIDE) - 1])
            # single points pushed out dented the cloth: the push fades out over the neighbours
            for _ in range(2):
                pad = np.pad(moved, 1, mode="edge")
                moved = np.maximum(moved, (pad[:-2, 1:-1] + pad[2:, 1:-1] + pad[1:-1, :-2] + pad[1:-1, 2:]) / 4 * 0.97)
            top = np.array([[ss(0.30, 0.02, q.z) for q in r] for r in base])
            p.rows = [[q + radial(q) * float(moved[j, i] * top[j, i]) for i, q in enumerate(r)] for j, r in enumerate(base)]
        p.moved = moved
        if hasattr(p, "table"):
            p.weights = table_w(p, p.table)
        p.measure()


def over(outer, inner, gap):
    """The outer sheet's points out until they lie `gap` over the inner one (also between the inner one's points)."""
    bvh, n = K.grid_bvh(inner), 0
    for row in outer.rows:
        for k, q in enumerate(row):
            if q.z > 0.45:
                continue
            c = Vector((0, sk(q.z)[2], q.z))
            d = Vector((q.x, q.y - c.y, 0))
            far = 0.0
            for da in (-4.0, -2.0, 0.0, 2.0, 4.0):
                u = Matrix.Rotation(math.radians(da), 3, "Z") @ d.normalized()
                for dz in (-0.05, 0.0, 0.05):
                    h = bvh.ray_cast(c + Z * dz + u * 3.0, -u, 2.9)
                    if h[0] is not None:
                        far = max(far, 3.0 - h[3])
            if far and d.length < far + gap:
                row[k] = q + d.normalized() * (far + gap - d.length)
                n += 1
    outer.measure()
    return n


def fit(body, p, parts, out_dir, reach, tol, poses=ALL):
    wt = p.weights if callable(p.weights) else FIX({p.weights: 1.0})
    n = K.push_out_body(p.rows, K.pose_frames(body, parts, poses), wt, out_dir, reach=reach, tol=tol)
    p.measure()
    print(f"  {p.name}: points moved {n}")


def outfit(body):
    K.CFG["glow"], K.CFG["neon"] = [], []
    un, bd, sl = under(), bodice(), sleeves()
    al = {p.name: p for p in un + bd + sl}
    for sd, sx in (("Left", 1.0), ("Right", -1.0)):
        ax = lambda q, sx=sx: Vector((q.x - sx * 0.96, q.y + 0.01, 0)).normalized()  # noqa: E731
        fit(body, al["forearm_" + sd], (sd + "UpperArm", sd + "LowerArm", sd + "Hand"), ax, 0.08, 0.008)
        for nm in ("puff_", "pufb_"):
            for p in sl:
                if p.name.startswith(nm + sd):
                    fit(body, p, ("UpperTorso", sd + "UpperArm", sd + "LowerArm"), Vector((sx, 0, 0)), 0.14, 0.008)
    fit(body, al["bodice"], ("UpperTorso", "LowerTorso", "LeftUpperArm", "RightUpperArm"), lambda q: Vector((-math.copysign(1, q.x), 0, 0)), 0.16, 0.006)
    for p in un:
        if p.name.startswith("hose"):
            x = 0.34 * (("Left" in p.name) - ("Right" in p.name))
            fit(body, p, LEGS[:5], lambda q, x=x: Vector((q.x - x, q.y, 0)).normalized(), 0.12, 0.006)
            if x:  # the fit must not carry the inner seam over to the other thigh
                for row in p.rows:
                    for q in row:
                        q.x = math.copysign(max(q.x * math.copysign(1, x), 0.012), x)
                p.measure()
    ft = boots_gloves(body)
    hs = [p for p in un if p.name.startswith("hose")]
    for p in ft:
        if p.name.startswith("boot_shaft"):
            sd = "Left" if "Left" in p.name else "Right"
            fit(body, p, (sd + "Foot", sd + "LowerLeg"), lambda q, x=(0.34 if sd == "Left" else -0.34): Vector((q.x - x, q.y, 0)).normalized(), 0.10, 0.004)
    legs = hs + [p for p in ft if p.name.startswith("boot")]
    g, u, pn = gown(), underskirt(), panel([al["bodice"]])
    g.gap, u.gap, pn.gap = 0.020, 0.050, 0.050
    settle(body, [u, g, pn], legs)
    for v in (LEGS[1], "LeftHand"):
        pts = [body.parts[v].matrix_world @ q.co for q in body.parts[v].data.vertices]
        print("  ", v, "x", round(min(q.x for q in pts), 3), round(max(q.x for q in pts), 3), "glove", round(min(q.x for r in next(p for p in ft if p.name == "glove_Left").rows for q in r), 3))
    print("  gown over underskirt", over(g, [u], 0.052))
    g2 = mirror(g)
    print("  panel over gown", over(pn, [g, g2], 0.056))
    for p in (u, pn):  # the same on both sides
        C = len(p.rows[0])
        for row in p.rows:
            for i in range(C // 2 + 1):
                a, b = row[i], row[C - 1 - i]
                x, y = max(abs(a.x), abs(b.x)), (max if p is pn else min)(a.y, b.y)
                if p is u and len(SIDE) <= i < C - len(SIDE):
                    y = max(a.y, b.y)
                row[i], row[C - 1 - i] = Vector((math.copysign(x, a.x) if i != C // 2 else 0.0, y, a.z)), Vector((math.copysign(x, b.x) if i != C // 2 else 0.0, y, b.z))
        p.measure()
    u.weights = table_w(u, u.table)
    g2 = mirror(g)
    gw, uw = Q.surf_weights(g), Q.surf_weights(u)

    class Both:
        """The gown's surface on both sides: points on her right are asked on the left half."""
        class bvh:
            @staticmethod
            def ray_cast(o, d, far):
                s = 1.0 if o.x >= 0 else -1.0
                f = Matrix.Diagonal((s, 1, 1))
                h = gw.bvh.ray_cast(f @ o, f @ d, far)
                return (f @ h[0], h[1], h[2], h[3]) if h[0] is not None else h

        def __call__(self, q):
            if q.x >= 0:
                return gw(q)
            return {D.swap(b): v for b, v in gw(Vector((-q.x, q.y, q.z))).items()}
    gd = girdle(Both(), uw)
    both = Both()
    for nm, sh, t, top in (("drop", [u, g, g2], -90.0, "drop_pomander"), ("book", [g, u], -50.0, "book_spine"), ("fan", [g2, u], 230.0, "fan")):
        grp = [p for p in gd if p.name.startswith(nm)]
        c = sum((p.inside for p in grp), Vector()) / len(grp)
        clear_skirt(body, grp, sh, Vector((0, -1, 0)) if nm == "drop" else radial(c), 0.045 if nm == "drop" else 0.012)
        p = next(p for p in grp if p.name == top)
        pts = [q for r in p.rows for q in r] if p.kind == "grid" else p.verts
        zt = max(q.z for q in pts)
        hi = [q for q in pts if q.z > zt - 0.02]
        b = sum(hi, Vector()) / len(hi)
        a = girdle_pt(t, -0.055, 0.034)
        if nm == "drop":  # the string starts on her right half, not over the pleat
            a.x -= 0.065
        w0, w1 = both(a) if nm != "drop" else uw(a), p.weights(b)

        def between(q, a=a, b=b, w0=w0, w1=w1):  # from the girdle's weights to those of what hangs on it
            k = ss(a.z, b.z, q.z) if a.z != b.z else 1.0
            k = max(0.0, min(1.0, (a.z - q.z) / max(1e-3, a.z - b.z)))
            return {n: w0.get(n, 0.0) * (1 - k) + w1.get(n, 0.0) * k for n in {*w0, *w1}}
        gd.append(hang(nm + "_chain", a, b, "L5_Pas", between, *((0.050, 0.022, 7, "pearl_string", "bone", Vector((0, -1, 0))) if nm == "drop" else (0.03, 0.015, 4))))
    gd += neck([al["bodice"], al["stomacher"]], pn)
    pcs = un + bd + [g, g2, u, pn] + sl + collar(K.head_bvh(body)) + gd + ft
    for p in pcs:
        p.measure()
        if p.double and callable(p.weights) and not p.double.get("rim_only"):
            p.weights = Q.shell_weights(p)
    return pcs


TITLES = {"v1a": "Dama Dworu v1a - okragly wachlarz koronki, szmaragdowy bret z szampanska roza",
          "v1b": "Dama Dworu v1b - dwie muszle koronki z niskim srodkiem, szampanski bret ze szmaragdowa roza",
          "v2": "Dama Dworu v2 - koronkowe muszle na zlotych drutach, bret Watteau z roza rodu, suknia rozcieta nad haftem",
          "v3": "Dama Dworu v3 - koronkowe muszle na zlotych drutach, bret Watteau z roza rodu, suknia rozcieta nad haftem"}
LAYER_NAMES = {
    "L1_Spodnia": "ponczochy, waskie rekawy, koronkowe mankiety",
    "L2_Suknia": "stan z karczkiem, gorset-klin, suknia rozcieta z przodu, haftowana spodnica, bret Watteau z roza rodu",
    "L3_Rekawy": "ciete bufy ze szmaragdu na szampanskim jedwabiu, granatowe wstazki",
    "L4_Kolnierz": "dwie muszle koronki na zlotych drutach z perlami, stojka (sztywny, UpperTorso)",
    "L5_Pas": "pas z emalii i perel, klamra-roza, sznur perel z pomandrem, ksiazeczka na lancuszku, zlozony wachlarz",
    "L6_Buty": "buty do jazdy, rekawiczki z guzikami"}


# ---------------------------------------------------------------------------------------------------------------
# build

SEWN = [set(q.split("+")) for q in (
    "bodice+stomacher bodice+gown bodice+underskirt bodice+puff bodice+stand bodice+hose bodice+girdle bodice+panel gown+underskirt gown+girdle gown+panel stomacher+girdle stomacher+underskirt stomacher+gown "
    "underskirt+girdle panel+stand panel+girdle puff+ribbon pufb+ribbon puff+pufb ribbon+bow puff+bow pufb+bow pufb+forearm ribbon+forearm forearm+cuff forearm+glove cuff+glove hose+boot lace+stand lace+collar "
    "clasp+girdle girdle+drop girdle+book girdle+fan clasp+stomacher clasp+drop hose+gown hose+underskirt bodice+pufb panel+lace bodice+lace drop+stomacher necklace+stomacher necklace+bodice brooch+panel").split()]
SMALL = ("book", "fan", "drop", "clasp", "collar", "bow", "necklace", "brooch")


def check_layers(body, objs, poses=ALL):
    """Pairs of crossing triangles of different pieces (not the sewn ones), posed; boots, hose and gloves against the skirts apart."""
    out, legs_ = {}, {}
    for pose in poses:
        K.set_pose(body, pose)
        trees = KD.piece_trees(objs, bpy.context.evaluated_depsgraph_get())
        names = sorted(trees)
        for i, a in enumerate(names):
            for b in names[i + 1:]:
                fa, fb = a.split("_")[0], b.split("_")[0]
                if fa == fb or (fa in SMALL and fb in SMALL):
                    continue
                n = len(trees[a].overlap(trees[b]))
                if not n:
                    continue
                key = f"{pose}:{a}x{b}"
                if {fa, fb} & {"boot", "hose"} and {fa, fb} & {"gown", "underskirt", "panel"}:
                    legs_[key] = n
                elif {fa, fb} not in SEWN:
                    out[key] = n
    K.set_pose(body, "rest")
    print("  LAYERS", sum(out.values()), dict(sorted(out.items(), key=lambda kv: -kv[1])[:30]))
    print("  LEGS x SKIRTS", sum(legs_.values()), dict(sorted(legs_.items(), key=lambda kv: -kv[1])[:20]))
    return out, legs_


def body_through(body, objs, poses=ALL, tol=0.012):
    """Points of the legs and the feet that stand outside the skirts though they are at their height: the posed point looks
    outwards from the leg's axis; where it sees the inner side of a skirt it is under it, where it sees nothing but has a skirt
    behind it (towards the axis of the body), it has come through."""
    n = {}
    for pose in poses:
        K.set_pose(body, pose)
        dg = bpy.context.evaluated_depsgraph_get()
        cloth = KD.piece_trees(objs, dg, ("gown", "underskirt", "panel"))
        for nm in LEGS[1:]:
            ev = body.parts[nm].evaluated_get(dg)
            me = ev.to_mesh()
            vs = [ev.matrix_world @ v.co for v in me.vertices]
            t = BVHTree.FromPolygons(vs, [tuple(p.vertices) for p in me.polygons])
            ev.to_mesh_clear()
            c = sum(len({x for x, _ in t.overlap(tr)}) for tr in cloth.values())
            if c:
                n[f"{pose}:{nm}"] = c
    K.set_pose(body, "rest")
    print("  BODY x SKIRTS", n or "none")
    return n


SHOTS = dict(D.SHOTS)
SHOTS.update({"front": ("rest", 0, 0.65, 6.2, 0.18), "three": ("rest", -38, 0.65, 6.2, 0.18), "side": ("rest", -90, 0.65, 6.2, 0.18), "back": ("rest", 180, 0.65, 6.2, 0.18), "back3": ("rest", 145, 0.65, 6.2, 0.18),
              "runf": ("run", -30, 0.65, 6.2, 0.18), "runs": ("run", -90, 0.65, 6.2, 0.18), "runb": ("run", 180, 0.65, 6.2, 0.18), "runb3": ("run", 150, 0.65, 6.2, 0.18), "run0": ("run", 0, 0.65, 6.2, 0.18),
              "r2s": ("run2", 90, 0.65, 6.2, 0.18), "r2b": ("run2", 180, 0.65, 6.2, 0.18), "walkb": ("walk", 180, 0.65, 6.2, 0.18), "walks": ("walk", -90, 0.65, 6.2, 0.18), "walk0": ("walk", 0, 0.65, 6.2, 0.18),
              "sits": ("sit", -90, 0.65, 6.2, 0.18), "sitb": ("sit", 180, 0.65, 6.2, 0.18), "sitf": ("sit", -30, 0.65, 6.2, 0.18),
              "zchest": ("rest", -20, 1.45, 2.8, 0.12), "zbelt": ("rest", -30, 0.0, 2.6, 0.2), "zbelt2": ("rest", 35, 0.0, 2.6, 0.2), "zback": ("rest", 180, 1.5, 3.2, 0.3), "zcol": ("rest", 150, 2.1, 3.2, 0.3),
              "zmot": ("rest", 180, -0.3, 3.4, 0.2), "zhem": ("rest", -15, -1.0, 3.0, 0.1), "ztop": ("rest", 180, 1.6, 3.6, 1.6), "zwall": ("run", -70, -0.6, 3.0, 0.1), "zwall2": ("run2", 70, -0.6, 3.0, 0.1), "zrose": ("run", 180, -0.2, 3.0, 0.25), "zrosew": ("walk", 180, -0.2, 3.0, 0.25), "zhand": ("run", -90, 0.6, 2.2, 0.1), "zhand2": ("rest", -35, -0.1, 2.4, 0.1), "zarm": ("rest", -75, 0.9, 2.6, 0.1)})


def quick_shots(body, path, names, res=(440, 560)):
    cam = K.setup_scene(res, 14)
    ims = []
    for nm in names:
        pose, yaw, cz, scale, pitch = SHOTS[nm]
        K.set_pose(body, pose)
        cam.data.ortho_scale = scale
        y = math.radians(yaw)
        d = Vector((math.sin(y), -math.cos(y), pitch)).normalized()
        cam.location = Vector((0, 0, cz)) + d * 12
        cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
        ims.append(K.label(K.render_to(path + ".t.png"), nm))
    K.set_pose(body, "rest")
    n = min(4, len(ims))
    sheet = Image.new("RGB", (res[0] * n, res[1] * math.ceil(len(ims) / n)))
    for i, im in enumerate(ims):
        sheet.paste(im, (res[0] * (i % n), res[1] * (i // n)))
    sheet.save(path)


def paint(pcs, density, mask=True):
    albedo, height = K.paint_atlas(pcs, T.styles(first()), density)
    if not mask:
        return albedo, height, None
    res = []
    for c in ("#3A3A3A", "#666666"):
        T.dye(c)
        res.append(K.paint_atlas(pcs, T.styles(first()), density)[0].mean(axis=2))
    T.dye(None)
    return albedo, height, np.clip((res[1] / np.maximum(res[0], 0.02) - 1.0) / (0x66 / 0x3A - 1.0), 0, 1)


def build(variant, templates, out, a):
    global VARIANT
    VARIANT = variant
    G.ROW_UNIFORM = True
    lclib.clear()
    os.makedirs(out, exist_ok=True)
    body = cialo_b.build(templates)
    K.set_pose = KD.set_pose
    pcs = outfit(body)
    U.pal = T.pal
    T.COLS = {p.name: (np.array(p.row_v), np.array(p.row_cum) - np.array(p.row_len)[:, None] / 2) for p in pcs if p.name in ("underskirt", "glove_Left")}
    T.LIPS, T.FINGERS = (len(SIDE), len(SIDE) + len(PLEAT) - 1), FINGERS
    K.CFG.update({"bg": "#14251F", "shadow_prefixes": ("necklace", "brooch", "clasp", "drop", "book", "fan", "bow"), "shadow_rims": (), "receivers": ("L2_Suknia",),
                  "title_roblox": f"Dama Dworu {variant} - tylko mapy Roblox (kolor, normal, MR)"})
    sty = T.styles(first())
    for p in pcs:
        p.dens = sty[p.style].get("density", 1.0)
        if p.kind == "grid" and p.uvmode == "norm" and p.H > 4 * p.W:
            p.dens *= 0.4
    density = G.pack(pcs, ATLAS, mode="guillotine", pad=4, fill=0.05)
    twins = {p.share: p for p in pcs if p.share and p.rect_in is not None}
    for p in pcs:
        if p.share in twins and p.double and p.rect_in is None:
            p.rect_in = twins[p.share].rect_in
    print(f"[{variant}] pieces {len(pcs)}  density {density:.1f} px/stud")
    quick = bool(a.shots)
    if a.geo:
        for p in pcs:
            p.rect, p.rect_in = p.rect or (0, 0, 9, 9), p.rect_in
        objs, tris = [], {}
        m = bpy.data.materials.new("m")
        for lname in sorted({p.layer for p in pcs}):
            ob, tris[lname] = G.make_object(lname, [p for p in pcs if p.layer == lname], ATLAS, K.SLOTS, [m], body.arm)
            objs.append(ob)
        print("triangles", tris, sum(tris.values()))
        K.check_clipping(body, objs, ALL)
        KD.to_woman(body, objs)
        K.check_clipping(body, objs, ALL)
        check_layers(body, objs)
        body_through(body, objs)
        return
    albedo, height, mask = paint(pcs, density, not quick)

    def save(arr, name, mode="RGB"):
        path = os.path.join(out, f"{variant}_{name}")
        Image.fromarray((np.clip(arr, 0, 1) * 255).astype(np.uint8), mode).save(path)
        return path

    def load(path, data=False):
        im = bpy.data.images.load(path)
        if data:
            im.colorspace_settings.name = "Non-Color"
        return im
    if mask is not None:
        save(mask, "maska.png", "L")
    atlas_img = K.to_image("dd_albedo", albedo)
    ao_img = bpy.data.images.new("dd_ao", ATLAS, ATLAS, alpha=False, float_buffer=False)
    ao_img.colorspace_settings.name = "Non-Color"
    nrm_img = load(save(K.normal_map(height), "normal.png"), True)
    em_img = bpy.data.images.new("dd_em", 8, 8, alpha=False)
    mr_img = bpy.data.images.new("dd_mr", K.PROP_SIZE, K.PROP_SIZE, alpha=False)
    layers = {}
    for p in pcs:
        layers.setdefault(p.layer, []).append(p)
    mats = K.make_layer_materials(sorted(layers), atlas_img, mr_img, em_img, ao_img, nrm_img)
    objs, tris, fam = [], {}, {}
    for lname in sorted(layers):
        mats[lname].name = "DamaDworu_" + lname
        ob, t = G.make_object(lname, layers[lname], ATLAS, K.SLOTS, [mats[lname]], body.arm)
        objs.append(ob)
        tris[lname] = t
        rng = [(r[0].split("_")[0], int(r[1]), int(r[2])) for r in (q.split(",") for q in ob["piece_ranges"].split(";"))]
        for f in ob.data.polygons:
            v = f.vertices[0]
            k = next(n for n, a_, b_ in rng if a_ <= v < b_)
            fam[k] = fam.get(k, 0) + len(f.vertices) - 2
    total = sum(tris.values())
    print(f"[{variant}] triangles {tris}  total {total}")
    print("   families", sorted(fam.items(), key=lambda q: -q[1]))
    mr2 = load(save(K.property_maps(pcs, objs)[0], "mr.png"), True)
    checks = not quick or a.checks
    clip = K.check_clipping(body, objs, ALL) if checks else {}
    K.bake_ao(objs, ao_img, 4 if quick else 32)
    ao = K.read_image(ao_img)[..., 0]
    aoa = np.where(ao < 0.999, ao, 1.0)
    shade = 0.45 + 0.55 * np.clip(aoa, 0, 1) ** 0.9
    sb = np.clip(K.blur(aoa, 2.0), 0, 1)
    for p in pcs:
        for rect, slot in ((p.rect, p.slot), (p.rect_in, (p.double or {}).get("slot"))):
            if rect is None:
                continue
            x, y, w, h = [int(v) for v in rect]
            sl = (slice(max(0, y - 4), y + h + 4), slice(max(0, x - 4), x + w + 4))
            if slot in ("linen", "silk"):
                shade[sl] = 0.74 + 0.26 * sb[sl] ** 0.8
            elif p.share:
                shade[sl] = 1.0
    final = albedo * shade[..., None] * (1 - K.contact_shadows(pcs, objs, density))[..., None]
    fin = load(save(final, "atlas.png"))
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
        bpy.ops.export_scene.gltf(filepath=os.path.join(out, f"{variant}_dama_dworu.glb"), export_format="GLB", use_selection=True, export_animations=False)
    # everything from here on is seen on the woman's figure
    KD.to_woman(body, objs)
    clip_k = K.check_clipping(body, objs, ALL) if checks else {}
    cuts, legs = check_layers(body, objs) if checks else ({}, {})
    thru = body_through(body, objs) if checks else {}
    show = lambda c: {f"{k[0]}:{k[1]}>{k[2]}": v for k, v in sorted(c.items(), key=lambda q: -q[1])}  # noqa: E731
    print("  CLIP B", show(clip), "\n  CLIP K", show(clip_k))
    result = {"tris": tris, "total": total, "density": density, "clip": show(clip), "clip_k": show(clip_k), "cuts": cuts, "legs": legs, "through": thru, "widths": K.silhouette_widths(objs),
              "use": round(sum(r_[2] * r_[3] for r_ in {r for p in pcs for r in (p.rect, p.rect_in if p.double else None) if r is not None}) / float(ATLAS * ATLAS), 3)}

    def note():
        with open(os.path.join(out, f"{variant}_pomiary.json"), "w", encoding="utf-8") as fh:
            json.dump(measurements(variant, result), fh, ensure_ascii=False, indent=2)
    if not quick:
        note()
    if a.no_render:
        return
    who = KD.head(body, hair=a.hair)
    if quick:
        quick_shots(body, os.path.join(out, f"{variant}_shots.png"), a.shots.split(","))
        if a.cam:
            Q.strip_lights()
            K.setup_scene((440, 600), 12)
            K.player_render(body, out, f"{variant}_kamera_gracza.png", 165.0, "kamera gracza")
        return
    want = set(a.only.split(",")) if a.only else None

    def on(k):
        if want is not None and k not in want:
            return False
        Q.strip_lights()
        return True
    if on("widoki"):
        K.sheet_render(body, out, f"{variant}_widoki.png", TITLES[variant])
    if on("zblizenie"):
        K.setup_scene((340, 500), 28)
        ims = []
        for yaw, tgt in ((-26.0, Vector((0.0, -0.1, 1.35))), (155.0, Vector((0.0, 0.2, 1.30)))):
            K.closeup_render(out, "_c.png", yaw, tgt, 7.6)
            ims.append(Image.open(os.path.join(out, "_c.png")).convert("RGB"))
            os.remove(os.path.join(out, "_c.png"))
        sheet = Image.new("RGB", (1800, 1000))
        for i, im in enumerate(ims):
            sheet.paste(im, (900 * i, 0))
        sheet.save(os.path.join(out, f"{variant}_zblizenie.png"))
    if on("kamera"):
        K.setup_scene((340, 500), 28)
        K.player_render(body, out, f"{variant}_kamera_gracza.png", 165.0, "kamera gracza: zza plecow, 35 st., 35 studow, chod")
        if not a.brief:
            K.player_render(body, out, f"{variant}_kamera_przod.png", -30.0, "kamera gracza: z przodu, 35 st., 35 studow, chod")
    if a.brief:
        return
    if on("suwaki"):
        Q.sliders_render(body, objs, out, f"{variant}_suwaki.png")
    if on("wlosy"):
        result["hair"] = KD.hair_board(body, objs, who, os.path.join(out, f"{variant}_wlosy.png"), ("lace", "stand", "collar", "panel", "bodice", "puff"))
    if on("bron"):
        result["weapons"] = KD.weapon_board(body, objs, os.path.join(out, f"{variant}_bron.png"))
    if a.lord and on("para"):
        KD.pair(body, a.lord, os.path.join(out, f"{variant}_para.png"))
    if on("mapy"):
        K.roblox_render(body, out, mats, f"{variant}_roblox_mapy.png")
    note()


def measurements(variant, r):
    def by(c):
        return {pose: sum(v for k, v in c.items() if k.startswith(pose + ":")) for pose in ALL}
    return {
        "rzecz": "postac.dama_dworu", "wersja": variant, "cialo": "modelowane na postac.cialo_b v3, ogladane na cialo_k (k3)",
        "trojkaty_warstwy": r["tris"], "trojkaty_razem": r["total"], "limity": {"stroj": 11700, "warstwa": 4000},
        "w_limicie": r["total"] <= 11700 and max(r["tris"].values()) <= 4000, "warstwy": LAYER_NAMES,
        "materialy": {"szmaragdowy brokat (barwiony)": T.EMERALD, "szampanski jedwab": T.SILK, "koronka": S.LACE, "stare zloto": S.GOLD, "granat": T.GARNET, "skora": S.LEATHER},
        "akcesoria": ["klamra-roza z granatem", "sznur perel z pomandrem i chwostem", "ksiazeczka na lancuszku", "zlozony wachlarz z chwostem", "pas z emalii i perel", "perly na koronce", "wstazki na rekawach", "rekawiczki z guzikami", "sznur perel z roza na piersi", "brosza-roza z perlami na karku"],
        "neon": "brak", "pointlight": "brak", "kosci_peleryny": [],
        "tekstury": {"atlas": 1024, "normal": 1024, "mr": 512, "maska": 1024, "wykorzystanie_atlasu": r["use"]},
        "gestosc_px_na_stud": round(r["density"], 1), "szerokosci_studs_kobieta": r["widths"],
        "przebicia": {"metoda": "wierzcholki stroju w ciele glebiej niz 0.012; spoczynek, chod i bieg (oba kroki)", "cialo_b": {**by(r["clip"]), "elementy": r["clip"]}, "kobieta_k3": {**by(r["clip_k"]), "elementy": r["clip_k"]}},
        "cialo_przez_spodnice_k3": {"metoda": "trojkaty nog i stop ciala przecinajace suknie, spodnice albo bret", **by(r["through"]), "pary": r["through"]},
        "buty_i_ponczochy_x_spodnice_k3": {"metoda": "pary przecinajacych sie trojkatow", **by(r["legs"]), "pary": r["legs"]},
        "warstwa_w_warstwe_k3": {"metoda": "pary przecinajacych sie trojkatow roznych czesci (bez zszytych)", **by(r["cuts"]), "pary": r["cuts"]},
        **({"fryzury_x_stroj": r["hair"]} if "hair" in r else {}), **({"bron_na_plecach": r["weapons"]} if "weapons" in r else {})}


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--templates", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--variant", default=VARIANT)
    ap.add_argument("--shots", default="", help="names from SHOTS: quick views, no checks")
    ap.add_argument("--checks", action="store_true", help="with --shots: also the checks")
    ap.add_argument("--geo", action="store_true", help="the shapes and the checks only, nothing painted or rendered")
    ap.add_argument("--cam", action="store_true")
    ap.add_argument("--brief", action="store_true", help="the sheet, the close-ups and the player's camera only")
    ap.add_argument("--only", default="", help="widoki,zblizenie,kamera,suwaki,wlosy,bron,para,mapy")
    ap.add_argument("--no-render", action="store_true")
    ap.add_argument("--hair", default="hair_k_chignon")
    ap.add_argument("--lord", default="", help="v3_szlachcic.glb")
    a = ap.parse_args()
    build(a.variant, a.templates.rstrip("/") + "/", a.out, a)


if __name__ == "__main__":
    main()
