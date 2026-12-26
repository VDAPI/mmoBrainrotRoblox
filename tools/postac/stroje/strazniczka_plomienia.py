"""Outfit "Strażniczka Płomienia" (postac.strazniczka_plomienia): the keeper of a temple's eternal fire, a Cleric's skin for
the woman's figure. Modelled and skinned on body B v3 (cialo_b.py); looked at and rendered on the woman's shape (cialo_k.py,
Warp "k3"), whose Roblox files roblox_k.py makes from the same GLB.

Signature (read from the player's camera, behind and above): a long pleated mantle in the colours of a fire, carmine at the
nape, rust, amber at the hem, one tone climbing into the next in dyed tongues; it hangs from two bronze bowls on the
shoulders out of which forged bronze flames rise. The flames are metal and do not glow. Unlike the Dawn Priest (white, gold, a
halo) and the Oracle (white veils, violet) the burning cloth and the bronze carry the whole back.

Layers (one 1024 atlas):
  L1_Spodnie   wool hose
  L2_Suknia    the cream gown's bodice and collar, tight rust undersleeves, wide pleated sleeves
  L3_Spodnica  the pleated skirt (a half for each leg, closed behind), the front panel between them
  L4_Plaszcz   the mantle (R15 bones only: torso, under the hips the thighs, as the back of the skirt)
  L5_Pas       the tablet-woven belt with its flame buckle and hanging end, the censer, the coal tongs, the candle case, the
               prayer string
  L5_Napiersnik the bronze gorget with its uneven rays
  L5_Czary     the shoulder bowls with the forged flames: RIGID (UpperTorso only)
  L6_Buty      boots, the coal glove on the right hand, a bronze bracelet on the left
  L7_Diadem    the diadem of small forged flames: RIGID (Head only)

Versions:
  v1a  the free mantle: one fall from shoulder to ground, a round hem, the flames upright like a crown of the shoulders
  v1b  the belted mantle: the woven belt draws it in at the waist, its hem cut in uneven tongues, the flames swept out and back
  v2   the chosen one developed (WPISY.md)
  v3   calmer bronze, forged shoulder flames, hems clear of the boots in the run, a slimmer belt over ribs that run
       together at the waist, an embroidered strip down the front, tongs with a coal instead of the fire steel, no nape chain
  v4   (default) the mantle moves with the game's bones only, four or five soft waves at its hem, lighter roots of the shoulder flames,
       a front panel whose embroidery keeps its shape in the run, smoother bowl feet and diadem

CLI: /tmp/bpyenv/bin/python -I tools/postac/stroje/strazniczka_plomienia.py --templates DIR --out DIR --variant v4
     [--shots front,back,...] [--cam] [--fast] [--no-render] [--hair hair_k_crown]     (GLOWA_LIB = where scipy is)
"""

import json
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
POSTAC = os.path.dirname(HERE)
for _p in (os.path.join(POSTAC, "glowa"), os.path.join(os.path.dirname(POSTAC), "layered"), POSTAC, HERE):
    sys.path.insert(0, _p)
if os.environ.get("GLOWA_LIB"):
    sys.path.append(os.environ["GLOWA_LIB"])

import bpy  # noqa: E402,I001
import bmesh  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402
from mathutils.kdtree import KDTree  # noqa: E402

import numpy as np  # noqa: E402

from PIL import Image, ImageDraw  # noqa: E402

import cialo_b  # noqa: E402
import gwiezdna_suknia as S  # noqa: E402
import gwiezdna_suknia_haft as N  # noqa: E402
import gwiezdna_suknia_kit as Q  # noqa: E402
import lclib  # noqa: E402
import strazniczka_plomienia_malowanie as M  # noqa: E402
import uczen_akademii as U  # noqa: E402
import zelazny_lord_kit as ZK  # noqa: E402
from gwiezdna_suknia import blend, mirror, on_torso, room_for_hand  # noqa: E402
from gwiezdna_suknia_kit import stud, tube  # noqa: E402
from uczen_akademii import G, K, Piece, X, Y, Z, interp, lerp, ss, torso_w  # noqa: E402

ATLAS = K.ATLAS
VARIANT = "v4"
POSES = ("rest", "walk", "run", "run2")
LEGS = S.LEGS


def belted():
    return VARIANT == "v1b"


# ---------------------------------------------------------------------------------------------------------------
# L1, L2: hose, bodice, sleeves


def hose():
    pcs = S.legs()
    for p in pcs:
        p.layer = "L1_Spodnie"
        if p.name != "trousers_seat":  # the legs end lower, under the seat: higher they sank into the hips in the run
            for q in p.rows[-1]:
                q.z = -0.235
            p.measure()
    return pcs


def gown():
    """The bodice, the standing collar and the tight undersleeves of the night gown's cut; wide pleated sleeves over them."""
    L, pcs = "L2_Suknia", []
    for p in S.bodice():
        if p.name in ("bodice", "collar") or p.name.startswith("sleeve_"):
            p.layer = L
            p.style = {"sleeve": "undersleeve"}.get(p.style, p.style)
            p.share = {"sleeve": "undersleeve"}.get(p.share, p.share)
            pcs.append(p)
    C, n, rows, F = 22, 7, [], []
    prof = ((0.400, 1.420, 0.735, 0.405, 1.00), (0.440, 1.410, 0.735, 0.402, 1.00), (0.620, 1.355, 0.730, 0.378, 0.95), (0.860, 1.310, 0.720, 0.355, 0.75),
            (1.100, 1.295, 0.708, 0.350, 0.60), (1.320, 1.300, 0.705, 0.352, 0.55), (1.500, 1.268, 0.700, 0.335, 0.45), (1.630, 1.160, 0.690, 0.285, 0.30), (1.725, 0.985, 0.685, 0.180, 0.15))
    for z, xo, xi, b, k in prof:
        row, f2 = [], []
        for i in range(C):
            t = 2 * math.pi * i / C + math.pi / C
            f = math.cos(n * t + 0.30 * math.sin(2 * t))
            r_ = 1 + 0.085 * k * f
            x, y = G.se(t, (xo - xi) / 2 * r_, b * r_, 2.1)
            q = Vector(((xo + xi) / 2 + x, y, z - 0.10 * ss(0.75, 0.40, z) * ss(-0.4, 1.0, math.sin(t))))  # longer behind
            q.x = max(q.x, 0.700)
            row.append(q)
            f2.append(f * k)
        rows.append(row)
        F.append(f2)
    p = Piece("bell_Left", L, "linen", "bell", K.w_arm("Left"), rows=rows, closed=True, fold=F, caps=(None, Vector((0.80, 0, 1.745))), inside=Vector((1.0, 0, 1.2)),
              double={"thick": 0.024, "rim_only": True, "style": "bell"})
    pcs += [p, mirror(p)]
    # inside the wide mouth: a facing of dyed silk, one band up from the edge
    rows = [[q + (Vector((1.04, 0, q.z)) - q).normalized() * 0.026 for q in rows[0]], [q + (Vector((1.02, 0, q.z)) - q).normalized() * 0.030 for q in rows[3]]]
    p = Piece("facing_Left", L, "silk", "facing", K.w_arm("Left"), rows=rows, closed=True, fold=[F[0], F[3]], inside=None)
    p.flip = True
    pcs += [p, mirror(p)]
    pcs[-1].flip = True
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# L3 the skirt: two pleated halves (one a leg), closed behind; the front panel between them

SZ, SB = S.SZ, S.SB
SA = S.SA[:-3] + [0.764, 0.708, 0.706]  # slimmer at the waist, under the narrowed belt
SO = [23.0, 21.0, 18.5, 16.0, 13.5, 11.0, 8.5, 6.5, 5.5]  # how far the front edge has opened (degrees from the middle)
S_END = 90.7  # the halves lap over each other behind


def knife(w):
    """A pressed pleat over its phase w (turns): a slow rise, a quick fall."""
    a = w - math.floor(w)
    return (1 - 2 * a / 0.72) if a < 0.72 else (-1 + 2 * (a - 0.72) / 0.28)


def skirt_fold(u, z, sx):
    return -knife(7.0 * (u + 0.012 * math.sin(u * 9 + sx)) + 0.06 * z + 0.15)


def waist_gap(x, y, z, lim):
    """S.room_for_hand along the belt's whole height: the forearms hang there too."""
    k = ss(0.62, 0.28, abs(y)) * ss(-0.72, -0.42, z) * ss(0.86, 0.66, z)
    return x if abs(x) <= lim else math.copysign(abs(x) - (abs(x) - lim) * k, x)


def skirt_pt(u, z, sx, out=0.0):
    a, b, op = (interp(z, SZ, q) for q in (SA, SB, SO))
    t = lerp(-90.0 + op, S_END, u)
    k = 0.058 * ss(0.44, -0.9, z) * skirt_fold(u, z, sx) * ss(0.0, 0.05, u + 0.02) + 0.012 * math.sin(z * 4 + u * 5)
    under = (0.055 + 0.075 * ss(0.1, -1.2, z)) * ss(-2.0, 30.0, t)  # the mantle hangs over it there
    k = k * (1 - 0.35 * ss(-2.0, 30.0, t)) - under
    x, y = G.se(math.radians(t), a + k + out, b + k + out, 2.3)
    return Vector((sx * waist_gap(x, y, z, 0.724 + out), y + 0.012, z))


# The cloth behind has only the bones of the body. What its weights and its fall have to be so that no boot comes out through it
# in the walk and both halves of the run was searched for (boots, legs and skirt against the mantle; the hem never in the ground,
# no harder step along it and no sharper bend down it than needed).
MID = 0.635  # half the breadth over which it goes over from one leg to the other
BACK_Z = [-2.10, -1.50, -1.00, -0.60, -0.20, 0.14]
BACK_LEG = [0.582, 0.783, 1.0, 1.0, 0.603, 0.0]  # how much of it goes with the legs; the hem lags
BACK_SHIN = [1.0, 1.0, 0.429, 0.062, 0.062, 0.062]  # and how much of that with the shins: they swing far back and hardly forward
FALL_Z = [-2.10, -1.50, -1.00, -0.60, -0.10]
FALL = {"mantle": ([-0.46, 0.106, 0.228, 0.06, 0.0], 0.539), "skirt": ([0.33, 0.19, 0.115, 0.02, 0.0], 0.76)}  # how far it falls behind; its hem's lift
FALL_MID = [0.0, 0.25, 0.55, 0.95]  # from the middle seam (0) to the front edge (1): how far it swells there at three heights, the hem's own lift
SWELL_Z = [-1.95, -1.35, -0.85, -0.30]
SWELL = [[-0.049, -0.073, -0.072, -0.063], [0.240, -0.063, -0.053, -0.064], [0.232, 0.046, 0.005, -0.081], [0.0, 0.0, 0.0, 0.0]]
HEM_UP = [0.163, 0.040, 0.004, 0.041]


def back_w(p):
    """The cloth behind, the mantle and the skirt under it alike: the torso to the hips, under them the legs, across the middle
    one after the other."""
    up = ss(0.32, 0.64, p.z)
    leg = (1 - up) * interp(p.z, BACK_Z, BACK_LEG)
    shin, left = interp(p.z, BACK_Z, BACK_SHIN), ss(-MID, MID, p.x)
    w = {"UpperTorso": up, "LowerTorso": 1 - up - leg}
    for side, k in (("Left", left), ("Right", 1 - left)):
        w[side + "UpperLeg"], w[side + "LowerLeg"] = leg * k * (1 - shin), leg * k * shin
    return {b: v for b, v in w.items() if v > 1e-4}


def fall(rows, kind):
    """The cloth behind let out where a boot kicks and its hem taken up, nothing in front."""
    out, lift = FALL[kind]
    for row in rows:
        for i, q in enumerate(row):
            e = i / (len(row) - 1)
            e = abs(2 * e - 1) if kind == "mantle" else 1 - e
            t = math.degrees(math.atan2(q.y, abs(q.x)))
            z = q.z
            if z < -0.2:
                q.z = -0.2 + (z + 0.2) * (1 - lift / 1.9 * ss(0.0 if kind == "mantle" else -70.0, 40.0, t))
            q.y += interp(z, FALL_Z, out) * ss(0.0, 50.0, t) + interp(q.z, SWELL_Z, [interp(e, FALL_MID, k) for k in SWELL]) * ss(0.0, 30.0, t)
            if kind == "mantle":
                q.z += interp(e, FALL_MID, HEM_UP) * ss(-0.6, -1.9, q.z)


def skirt_w(p):
    """In front with its own leg; behind, under the mantle, as the mantle: closed at the middle seam."""
    side = "Left" if p.x > 0 else "Right"
    t = math.degrees(math.atan2(p.y, abs(p.x)))
    return blend(S.leg_w(p, side), back_w(p), ss(-60.0, 15.0, t))


PANEL_MID = 0.32  # half the breadth over which the front panel goes over from thigh to thigh (the night gown's: 0.19)


def apron_w(p, hang):
    """S.apron_w, its middle not torn apart by the stride: the embroidery there smeared."""
    up = ss(0.32, 0.64, p.z)
    k = (1 - up) * ss(0.14, -0.40, p.z) * 0.99 * (1 - hang * ss(0.05, -0.40, p.z))
    left = ss(-PANEL_MID, PANEL_MID, p.x)
    return {b: v for b, v in {"UpperTorso": up, "LowerTorso": 1 - up - k, "LeftUpperLeg": k * left, "RightUpperLeg": k * (1 - left)}.items() if v > 1e-4}


S.apron_w = apron_w


def even_uv(p, frames):
    """Lays every row of a cloth out by the mean of its length at rest and in motion: what is painted keeps its shape."""
    ln = np.zeros((len(p.rows), len(p.rows[0]) - 1))
    for _, mats in frames:
        P_ = np.array([[tuple(K.deform(q, p.weights(q), mats)) for q in row] for row in p.rows])
        ln += np.linalg.norm(np.diff(P_, axis=1), axis=-1)
    for j, n in enumerate(p.row_len):
        c = np.concatenate([[0.0], np.cumsum(ln[j])])
        p.row_cum[j] = [float(v) for v in c / c[-1] * n]


def hem_z(u):
    return interp(u, [0.0, 0.05, 0.12, 0.30, 0.65, 1.0], [-1.57, -1.69, -1.80, -1.91, -1.98, -2.00])  # rounded at the opening: a corner swung out as a spike


PZ = (-1.40, -1.26, -1.08, -0.90, -0.70, -0.48, -0.20, 0.12, 0.46)


def skirt():
    L, pcs, C, r = "L3_Spodnica", [], 25, random.Random(31)
    for side, sx in (("Left", 1.0), ("Right", -1.0)):
        rows, F = [], []
        for v in (0.0, 0.10, 0.27, 0.45, 0.63, 0.82, 1.0):
            row, f2 = [], []
            for i in range(C):
                u = i / (C - 1)
                z = lerp(hem_z(u), 0.48, v)
                q = skirt_pt(u, z, sx)
                if v == 0.0:
                    q.z += 0.020 * skirt_fold(u, z, sx) + r.uniform(-0.006, 0.006)
                row.append(q)
                f2.append(skirt_fold(u, z, sx) * ss(0.46, 0.0, z))
            rows.append(row)
            F.append(f2)
        fall(rows, "skirt")
        pcs.append(Piece("skirt_" + side, L, "linen", "skirt_" + side, skirt_w, rows=rows, closed=False, fold=F, inside=Vector((0, 0, -0.5)),
                         double={"thick": 0.024, "style": "skirt_in", "slot": "linen", "density": 0.35}))
    rows, F, C = [], [], 17
    for z in PZ:
        a, b = interp(z, SZ, SA), interp(z, SZ, SB)
        half = S.apron_half(z)
        row, f2 = [], []
        for i in range(C):
            e = 2 * i / (C - 1) - 1
            t = math.radians(-90 + half * e)
            f = S.apron_fold(e) * ss(0.40, -0.5, z)
            d = ss(0.42, 0.10, z)
            x, y = G.se(t, a - 0.080 * d, b - 0.005 - 0.066 * d - 0.085 * d * abs(e) ** 3, 2.3)
            q = Vector((x, y + 0.012 - (0.030 + 0.030 * ss(-0.3, -1.1, z)) * f - (0.055 * ss(-0.2, -0.7, z) + 0.050 * ss(-0.75, -1.05, z)) * (1 - e ** 4)
                        - S.APRON_OFF * ss(-0.45, -0.85, z), z))
            q.z += ss(-0.70, -1.40, z) * (0.16 * abs(e) ** 1.8 - 0.10 + 0.012 * f)
            row.append(q)
            f2.append(f)
        rows.append(row)
        F.append(f2)
    pcs.append(Piece("panel", L, "linen", "panel", S.panel_w, rows=rows, closed=False, fold=F, inside=Vector((0, 0.3, -0.4)),
                     double={"thick": 0.028, "shift": Y * 0.028, "style": "panel_in", "slot": "linen", "density": 0.3}))
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# L4 the mantle

#      z      a      b      t0 (where its front edge hangs, degrees from the side)
MT = [(-2.22, 2.080, 2.060, 25.0), (-2.12, 1.985, 1.930, 24.5), (-1.95, 1.835, 1.720, 23.5), (-1.72, 1.660, 1.450, 22.0), (-1.40, 1.450, 1.120, 20.5),
      (-1.00, 1.235, 0.840, 19.0), (-0.60, 1.095, 0.755, 18.0), (-0.22, 0.995, 0.735, 18.0), (0.12, 0.930, 0.715, 21.0), (0.34, 0.900, 0.700, 26.0),
      (0.48, 0.880, 0.690, 30.0), (0.66, 0.850, 0.668, 35.0), (0.80, 0.830, 0.628, 37.0), (1.05, 0.845, 0.612, 38.0), (1.30, 0.920, 0.606, 33.0), (1.50, 1.010, 0.594, 30.0),
      (1.64, 1.100, 0.560, 27.0), (1.74, 1.160, 0.480, 12.0), (1.84, 1.140, 0.400, 2.0)]
MZ = [q[0] for q in MT]
BELT_IN = 0.085  # v1b: how far the belt draws the mantle in at the waist


def m_at(z):
    a, b, t0 = (interp(z, MZ, [q[k] for q in MT]) for k in (1, 2, 3))
    if belted():
        k = BELT_IN * math.exp(-((z - 0.44) / 0.20) ** 2) - 0.055 * math.exp(-((z - 0.86) / 0.22) ** 2)  # and it blouses over it
        a, b = a - 0.5 * k, b - k
    return a, b, t0


def m_top(u):
    """Its upper edge: a shallow swag between the shoulders."""
    e = abs(2 * u - 1)
    return 1.560 + 0.255 * e ** 2.4


CUT = random.Random(12)
TONGUES = [(0.02 + 0.96 * (i + CUT.uniform(0.25, 0.75)) / 9, CUT.uniform(0.050, 0.075), CUT.uniform(0.18, 0.40)) for i in range(9)]


def m_hem(u):
    e = abs(2 * u - 1)
    q = max(0.0, (e - 0.62) / 0.38)
    z = -2.130 + 0.18 * e ** 2.2 + 0.34 * (1 - math.sqrt(max(0.0, 1 - q ** 2.2)))
    if belted():  # cut in long tongues, each its own width and length
        z += 0.30 - max([0.0] + [h * max(0.0, 1 - abs(u - c) / w) ** 0.8 for c, w, h in TONGUES])
    return z


def m_fold(u, z):
    """Pressed pleats that open into deep soft folds towards the ground."""
    w = u + 0.020 * math.sin(u * 11.0 + 0.7)
    ph = 2 * math.pi * 7.0 * w + 0.35 * math.sin(z * 1.2 + u * 4) * ss(0.6, -0.8, z)
    f = math.cos(ph)
    f = 0.86 * math.copysign(abs(f) ** 0.8, f) + 0.14 * math.cos(0.5 * ph + 0.4)
    k = ss(-0.75, -1.65, z)  # seven pleats run together into four and a half soft waves at the hem
    return lerp(f, math.cos(2 * math.pi * 4.5 * (u - 0.5) + 0.25 * math.sin(u * 9.0)), k)


def mantle_pt(u, z, out=0.0):
    a, b, t0 = m_at(z)
    t = lerp(t0, 180.0 - t0, u)
    k = interp(z, [-1.9, -1.0, 0.0, 0.5, 1.2, 1.6, 1.85], [0.105, 0.092, 0.076, 0.052, 0.046, 0.040, 0.030]) * m_fold(u, z)
    k *= 1 - 0.40 * ss(-1.25, -0.80, z) * ss(0.2, -0.3, z) * ss(30.0, 70.0, t if t < 90 else 180 - t)
    k += 0.020 * math.sin(z * 3.6 + u * 6.0) * ss(-0.2, -1.0, z)
    near = 0.30 * ss(0.58, 0.96, abs(2 * u - 1)) * ss(0.0, -0.7, z)  # its front edges keep close to the skirt
    a, b = lerp(a, interp(z, SZ, SA), near), lerp(b, interp(z, SZ, SB), near)
    x, y = G.se(math.radians(t), a + k + out, b + k + out, 2.15)
    return Vector((room_for_hand(x, y, z, 0.746 + 0.6 * out), y, z))


M_LOW = (0.0, 0.05, 0.13, 0.23, 0.34, 0.46, 0.58, 0.70, 0.82, 0.92, 1.0)  # hem .. z 0.48
M_UP = (0.27, 0.54, 0.78, 1.0)  # .. its upper edge


def mantle():
    C, rows, F = 39, [], []
    for part, v in [(0, v) for v in M_LOW] + [(1, v) for v in M_UP]:
        row, f2 = [], []
        for i in range(C):
            u = i / (C - 1)
            z = lerp(m_hem(u), 0.48, v) if part == 0 else lerp(0.48, m_top(u), v)
            q = mantle_pt(u, z)
            if part == 0 and v == 0.0:
                q.z += 0.016 * m_fold(u, z)
            row.append(q)
            f2.append(m_fold(u, z))
        rows.append(row)
        F.append(f2)
    fall(rows, "mantle")
    return Piece("mantle", "L4_Plaszcz", "linen", "mantle", back_w, rows=rows, closed=False, fold=F, inside=Vector((0, -0.4, 0.0)),
                 double={"thick": 0.026, "style": "mantle_in", "slot": "silk", "density": 0.40})


# ---------------------------------------------------------------------------------------------------------------
# L5 bronze: the gorget, the bowls, the forged flames


GC = 48
_r = random.Random(41)
RAYS = [_r.uniform(0.62, 1.12) for _ in range(12)]


def g_drop(t):
    """How far down the gorget reaches at the angle t (degrees, -90 = the front)."""
    f = math.cos(math.radians(t + 90))
    return interp(f, [-1.0, -0.80, -0.35, 0.0, 0.35, 0.72, 1.0], [0.34, 0.31, 0.15, 0.10, 0.16, 0.42, 0.58])


def g_pt(t, s, out=0.0):
    D = g_drop(t)
    a, b = 0.575 + 0.42 * s ** 0.75, 0.385 + (0.245 if math.sin(math.radians(t)) > 0 else 0.195) * s ** 0.62
    x, y = G.se(math.radians(t), a + out, b + out, 2.25)
    return Vector((x, y + 0.01, 1.850 - D * s ** 1.35 + 0.012 * out))


def gorget():
    """A collar of hammered bronze over the chest and shoulders; its edge is twelve rays, no two alike, like tongues of a low fire."""
    L, pcs, rows, F = "L5_Napiersnik", [], [], []
    for s in (0.0, 0.10, 0.42, 0.78, 1.0):
        row, f2 = [], []
        for i in range(GC):
            t = 90.0 + 360.0 * i / GC
            k = ((i % 4) / 4.0 + 0.5) % 1.0
            tooth = 1 - abs(k - 0.5) * 2  # 1 on a ray's middle, 0 in the gap
            ln = RAYS[int((i + 2) // 4) % 12]
            q = s * (1 - 0.10 * ss(0.5, 0.8, s) * (1 - tooth)) if s < 1 else (0.74 + (0.12 + 0.24 * ln) * tooth ** 0.9)
            f2.append((tooth * 2 - 1) * ss(0.1, 0.6, s))
            row.append(g_pt(t, q, 0.020 * ss(0.1, 0.6, s) * tooth + (0.030 if s == 0.10 else 0.0)))
        rows.append(row)
        F.append(f2)
    pcs.append(Piece("gorget", L, "metal", "gorget", "UpperTorso", rows=rows, closed=True, fold=F, uvmode="norm", inside=Vector((0, 0, 1.3)),
                     double={"thick": 0.030, "rim_only": True, "style": "gorget"}))
    # a flame in relief on the breast, and the rivets of the shoulder bowls' clasps
    c = g_pt(-90.0, 0.62, 0.05)
    for k, (dx, h, w, ln) in enumerate(((0.0, 0.40, 0.085, 0.10), (-0.095, 0.27, 0.060, -0.30), (0.095, 0.24, 0.060, 0.32))):
        pcs.append(flame(c + X * dx - Z * 0.13, Z - Y * 0.10, -Y, h, w, ln, f"breast_{k}", L, "UpperTorso", rows=5, thick=0.55))
    return pcs


def flame(c, up, face, h, w, lean, name, layer, wt, rows=6, thick=0.42, curl=0.10, share=None):
    """A forged tongue of flame: a drop-shaped blade with a ridge, bent once to the side (lean, along its width) and back at
    the tip. face = where its flat side looks."""
    up = up.normalized()
    side = up.cross(face).normalized()
    nrm = side.cross(up).normalized()
    prof = {5: ((0.0, 0.50), (0.22, 1.0), (0.50, 0.74), (0.78, 0.36), (1.0, 0.02)),
            6: ((0.0, 0.50), (0.18, 0.96), (0.38, 0.92), (0.60, 0.60), (0.82, 0.28), (1.0, 0.02))}[rows]
    out = []
    for t, k in prof:
        m = c + up * (h * t) + side * (h * (lean * t * t - 0.55 * lean * t + curl * math.sin(t * 5.2) * (1 if lean >= 0 else -1))) + nrm * (0.05 * h * math.sin(t * 3))
        q = w * k
        out.append([m + side * q, m + nrm * q * thick, m - side * q, m - nrm * q * thick])
    p = Piece(name, layer, "bronze", "flame" if share == "flame" else "flame_small", wt, rows=out, closed=True, uvmode="norm", inside=c + up * h * 0.4, share=share or "flame_small")
    return p


BOWL = Vector((1.145, 0.040, 1.835))  # out of the long hairstyles' way


def bowls():
    """A bowl on each shoulder, its foot through the mantle into the gorget; five tongues of bronze, each its own height."""
    L, pcs = "L5_Czary", []
    ax = Vector((0.16, 0.05, 1.0)).normalized()
    c = BOWL
    rows = G.lathe(c, ax, [(0.285, -0.150), (0.268, -0.105), (0.130, -0.055), (0.110, -0.015), (0.165, 0.030), (0.255, 0.110), (0.300, 0.215), (0.262, 0.232), (0.200, 0.175)], 11)
    p = Piece("bowl_Left", L, "metal", "bowl", "UpperTorso", rows=rows, closed=True, uvmode="norm", caps=(None, c + ax * 0.15), inside=c + ax * 0.08)
    pcs += [p, mirror(p)]
    #        where in the bowl (x, y)  height width lean  the axis' tilt out, back
    spec = [((0.020, 0.040), 1.06, 0.190, 0.18, 0.14, 0.10), ((0.125, -0.050), 0.76, 0.150, 0.32, 0.40, -0.08), ((-0.085, -0.010), 0.68, 0.130, -0.14, 0.04, 0.02),
            ((0.030, 0.140), 0.54, 0.118, 0.34, 0.16, 0.42), ((0.030, -0.140), 0.46, 0.105, -0.30, 0.10, -0.36)]
    if belted():
        spec = [(at, h * 0.94, w, ln * 1.3, o + 0.34, b + 0.42) for at, h, w, ln, o, b in spec]
    for k, ((x, y), h, w, ln, o, b) in enumerate(spec):
        up = Vector((o, b, 1.0))
        f = flame(c + ax * 0.14 + X * x + Y * y, up, Y + X * (0.30 * (k % 3 - 1)), h, w, -ln, f"flame{k}_Left", L, "UpperTorso", rows=6, thick=0.60, share="flame")
        pcs += [f, mirror(f)]
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# L5 the belt and the keeper's tools

BW = [(0.235, 0.712, 0.530), (0.262, 0.720, 0.536), (0.44, 0.722, 0.528), (0.618, 0.738, 0.524), (0.645, 0.728, 0.512)]


def belt_ring(t, z, out=0.0):
    a, b = (interp(z, [q[0] for q in BW], [q[k] for q in BW]) for k in (1, 2))
    if belted() and math.sin(math.radians(t)) > 0:
        ma, mb, _ = m_at(z)
        k = ss(0.05, 0.6, math.sin(math.radians(t)))
        a, b = lerp(a, max(a, ma + 0.050), k), lerp(b, mb + 0.055, k)
    x, y = G.se(math.radians(t), a + out, b + out, 2.3)
    return Vector((waist_gap(x, y, z, 0.747 + out * 0.5), y + 0.004, z))


def tuck(q, gap=0.046):
    """A point of the bodice or the skirt under the belt: drawn in until it lies `gap` behind it (nothing above or below)."""
    k = ss(0.12, 0.22, q.z) * ss(0.74, 0.655, q.z)
    if k <= 0:
        return
    a, b = (interp(q.z, [r[0] for r in BW], [r[i] for r in BW]) - gap for i in (1, 2))
    f = ((abs(q.x) / a) ** 2.3 + (abs(q.y - 0.004) / b) ** 2.3) ** (1 / 2.3)
    if f > 1:
        q.x, q.y = q.x * lerp(1, 1 / f, k), q.y * lerp(1, 1 / f, k)


def belt_w(p):
    w = torso_w(p)
    if belted():
        return blend(w, S.cape_mix(p.z), ss(0.10, 0.30, p.y))
    return w


def dir_of(q):
    return Vector((q.x, q.y * 1.4, 0)).normalized()


def on_panel(pw, x, z, out):
    h = pw.bvh.ray_cast(Vector((x, -3.0, z)), Y, 4.0)[0]
    return Vector((x, (h.y if h else -0.6) - out, z))


def belt(panel):
    L, pcs, C = "L5_Pas", [], 28
    rows = [[belt_ring(90.0 + 360.0 * i / C, z, -0.022 if z in (0.235, 0.645) else 0.0) for i in range(C)] for z in (0.235, 0.262, 0.44, 0.618, 0.645)]
    pcs.append(Piece("belt", L, "linen", "belt", belt_w, rows=rows, closed=True, inside=Vector((0, 0, 0.44))))
    # the buckle: a hammered plate with a flame riveted on
    c = belt_ring(-90.0, 0.44, 0.010)
    ol = [(0.235 * math.cos(a) * (1.0 + 0.10 * math.cos(4 * a)), 0.225 * math.sin(a) * (1.0 + 0.10 * math.cos(4 * a))) for a in [2 * math.pi * i / 14 for i in range(14)]]
    v, f = G.prism(ol, 0.050, c, G.mat_look(-Y), dome=0.030)
    pcs.append(Piece("buckle", L, "metal", "plate", torso_w, verts=v, faces=f, inside=c))
    for k, (dx, h, w, ln) in enumerate(((0.0, 0.33, 0.070, 0.12), (-0.080, 0.21, 0.050, -0.34), (0.080, 0.23, 0.050, 0.30))):
        pcs.append(flame(c + Vector((dx, -0.052, -0.135)), Z, -Y, h, w, ln, f"buckle_flame_{k}", L, torso_w, rows=5, thick=0.5))
    # its woven end hangs in front, over the panel
    pw = Q.surf_weights(panel)
    path = [on_panel(pw, -0.015 + 0.030 * math.sin(3.0 * s), lerp(0.27, -0.80, s), 0.040 if s > 0.1 else 0.075) for s in (0.0, 0.14, 0.32, 0.5, 0.68, 0.84, 1.0)][::-1]
    bw = torso_w
    rows = []
    for q in path:  # it lies on the panel's folds across its whole breadth: stretched flat over them it sank in on one side in the run
        off = on_panel(pw, q.x, q.z, 0.0).y - q.y
        row = [on_panel(pw, q.x + 0.112 * e, q.z, off + 0.010 * (1 - e * e)) for e in (-1.0, -0.5, 0.0, 0.5, 1.0)]
        rows.append(row)
    pcs.append(Piece("belt_end", L, "linen", "belt_end", lambda q: blend(pw(q), bw(q), ss(0.0, 0.28, q.z)), rows=rows, closed=False, inside=Vector((0, 0.2, -0.3)),
                     double={"thick": 0.020, "rim_only": True, "style": "belt_end"}))
    for k in range(5):  # a fringe of knotted cords
        x = path[0].x + (k - 2) * 0.047
        a = Vector((x, path[0].y, path[0].z + 0.02))
        e = on_panel(pw, x + 0.004 * (k - 2), path[0].z - 0.150 - 0.020 * (k % 2), 0.034)
        wt = U.w_fixed(pw(a))
        pcs.append(tube([a, (a + e) / 2 - Y * 0.006, e], 0.018, 3, f"fringe_{k}", L, "linen", "fringe", wt, share="fringe"))
    return pcs


def hang(top, c, side):
    """Weights of a thing on a strap: at the belt with the hips, below with the leg (softly)."""
    wt = S.leg_w(Vector((c.x, c.y, -0.35)), side, 0.30)
    return U.w_fixed(wt), lambda q: blend(wt, torso_w(q), ss(top.z - 0.25, top.z, q.z))


def tools():
    L, pcs = "L5_Pas", []
    # the censer at the left hip: a pierced bronze pot on three chains
    top, c = belt_ring(-42.0, 0.27, 0.05), skirt_pt(0.235, -0.62, 1.0, 0.200)
    wt, w2 = hang(top, c, "Left")
    prof = [(0.040, -0.175), (0.085, -0.165), (0.045, -0.135), (0.120, -0.085), (0.158, -0.010), (0.150, 0.045), (0.166, 0.055), (0.150, 0.070), (0.100, 0.140), (0.050, 0.185), (0.060, 0.215), (0.020, 0.245)]
    pcs.append(Piece("censer", L, "metal", "censer", wt, rows=G.lathe(c, Z, prof, 10), closed=True, uvmode="norm", caps=(c - Z * 0.175, c + Z * 0.255), inside=c))
    ring_ = c + Z * 0.52
    for k in range(3):
        a = math.radians(30 + 120 * k)
        pcs += U.chain_tube(ring_, c + Vector((math.cos(a) * 0.155, math.sin(a) * 0.155, 0.050)), Vector((math.cos(a), math.sin(a), 0)) * 0.02, f"chain_censer{k}", L, wt, 0.011, 2)
    pcs += U.chain_tube(top + Z * 0.02, ring_, Vector(), "chain_censer_top", L, w2, 0.013, 3)
    pcs.append(stud(top + Z * 0.05, dir_of(top), 0.045, "hook_censer", L, torso_w, "rivet", "metal", 6, "rivet"))
    # the coal tongs beside it: two long iron legs crossing at a bronze rivet, bowed grips, a coal between the jaws
    top, c = belt_ring(-61.0, 0.27, 0.045), skirt_pt(0.105, -0.30, 1.0, 0.070)
    o = dir_of(c)
    u = Z.cross(o).normalized()
    wt, w2 = hang(top, c, "Left")
    for s in (-1, 1):
        pts = [c + Z * 0.33 + u * s * 0.022, c + Z * 0.27 + u * s * 0.085, c + Z * 0.13 + u * s * 0.080, c - Z * 0.02 + o * s * 0.010, c - Z * 0.14 - u * s * 0.082, c - Z * 0.27 - u * s * 0.094, c - Z * 0.35 - u * s * 0.038]
        pcs.append(tube(pts, 0.024, 4, f"tongs_{s}", L, "metal", "steel", wt, share="tongs"))
    pcs.append(stud(c - Z * 0.02 + o * 0.036, o, 0.040, "tongs_rivet", L, wt, "rivet", "metal", 6, "rivet"))
    v, f = G.rounded_box(c - Z * 0.275, (0.115, 0.085, 0.125), 0.030, Matrix.Rotation(0.5, 3, "Y"))
    pcs.append(Piece("coal", L, "leather", "coal", wt, verts=v, faces=f))
    pcs.append(tube([top + Z * 0.03, (top + c) / 2 + Z * 0.13 + o * 0.03, c + Z * 0.31 + o * 0.01], 0.017, 3, "strap_tongs", L, "leather", "strap", w2, share="strap_case"))
    # the candle case at the right hip: a stiff leather quiver, three candles in it
    top, c = belt_ring(180.0 + 40.0, 0.27, 0.05), skirt_pt(0.27, -0.10, -1.0, 0.150)
    o = dir_of(c)
    u = Z.cross(o).normalized()
    wt, w2 = hang(top, c, "Right")
    d = (Z + u * 0.16).normalized()
    b0 = c - d * 0.36
    pcs.append(Piece("candle_case", L, "leather", "case", wt, rows=G.lathe(b0, d, [(0.075, 0.0), (0.098, 0.02), (0.112, 0.30), (0.128, 0.40), (0.128, 0.45), (0.100, 0.452)], 9), closed=True, uvmode="norm",
                     caps=(b0 - d * 0.01, b0 + d * 0.36), inside=c - d * 0.1))
    for k, (x, y, h) in enumerate(((-0.045, 0.012, 0.66), (0.040, 0.030, 0.58), (0.006, -0.045, 0.62))):
        q = b0 + u * x + o * y
        pcs.append(Piece(f"candle_{k}", L, "silk", "candle", wt, rows=G.lathe(q, d, [(0.036, 0.36), (0.036, h - 0.02), (0.022, h), (0.008, h + 0.006), (0.006, h + 0.045)], 6), closed=True, uvmode="norm",
                         caps=(None, q + d * (h + 0.05)), inside=q + d * 0.4, share="candle"))
    for s in (-0.07, 0.07):
        pcs.append(tube([top + u * s * 0.6 + Z * 0.06, c + u * s + Z * 0.06 + o * 0.09], 0.017, 3, f"strap_case_{s}", L, "leather", "strap", w2, share="strap_case"))
    # the prayer string: carved wooden beads in a loop over the right thigh, a bronze ember at its end
    a, e = belt_ring(180.0 + 80.0, 0.265, 0.045), belt_ring(180.0 + 57.0, 0.265, 0.045)
    m = skirt_pt(0.115, -0.46, -1.0, 0.055)
    wt, w2 = hang(a, m, "Right")
    n, pts = 9, []
    for i in range(n + 1):
        s = i / n
        q = a.lerp(e, s) * ((1 - 2 * s) ** 2) + m * (1 - (1 - 2 * s) ** 2) + (e - a) * ((s - 0.5) * 0.55 * math.sin(math.pi * s))
        pts.append(q)
    r = random.Random(3)
    pcs.append(tube(pts, 0.010, 3, "bead_cord", L, "leather", "strap", w2, ends=False))
    for i in range(1, n):
        o = dir_of(pts[i])
        rr = r.uniform(0.034, 0.041) * (1.25 if i in (3, 6) else 1.0)
        q = pts[i] + o * 0.012
        pcs.append(Piece(f"bead_{i}", L, "leather", "bead_big" if i in (3, 6) else "bead", w2, rows=G.lathe(q, (pts[i + 1] - pts[i - 1]).normalized(), [(rr * 0.75, -rr * 0.6), (rr * 0.75, rr * 0.6)], 5), closed=True,
                         uvmode="norm", caps=(q - (pts[i + 1] - pts[i - 1]).normalized() * rr, q + (pts[i + 1] - pts[i - 1]).normalized() * rr), inside=q, share="bead_big" if i in (3, 6) else "bead"))
    q = pts[n // 2] - Z * 0.13
    pcs.append(flame(q - Z * 0.09, Z, dir_of(q), 0.22, 0.050, 0.15, "bead_drop", L, wt, rows=5, thick=0.7))
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# L6, L7


def boots_glove(body):
    pcs = []
    for p in S.boots_gloves(body):
        if p.name.startswith("boot") or p.name == "glove_Right":
            if p.name == "glove_Right":
                p.share = None
            pcs.append(p)
    c = U.sleeve_centre(1.0, 0.150)
    rows = [G.ring(c + Z * z, r, r * 1.02, 2.1, 14) for z, r in ((-0.075, 0.222), (-0.070, 0.244), (0.0, 0.236), (0.070, 0.246), (0.075, 0.224))]
    pcs.append(Piece("bracelet", "L6_Buty", "metal", "bracelet", "LeftLowerArm", rows=rows, closed=True, inside=c))
    return pcs


HEAD_Z = 2.5371


def diadem():
    """A band of bronze across the brow; small forged flames stand on it, the tallest a little off the middle."""
    L, pcs = "L7_Diadem", []

    def at(a, z, out=0.0):
        r = math.radians(a)
        k = interp(abs(a), [0, 20, 45, 70, 95, 118], [0.595, 0.610, 0.640, 0.640, 0.625, 0.570]) + out
        return Vector((math.sin(r) * k, -math.cos(r) * k, HEAD_Z + 0.335 - 0.10 * ss(20, 110, abs(a)) + z))
    A = [-116, -98, -80, -62, -46, -30, -15, 0, 15, 30, 46, 62, 80, 98, 116]
    rows = [[at(a, z * (1 + 0.35 * math.exp(-(a / 26.0) ** 2)), o) for a in A] for z, o in ((-0.048, 0.0), (-0.030, 0.020), (0.030, 0.022), (0.048, 0.002))]
    pcs.append(Piece("diadem", L, "metal", "diadem", "Head", rows=rows, closed=False, inside=Vector((0, 0, HEAD_Z + 0.3)), double={"thick": 0.024, "rim_only": True, "style": "diadem"}))
    for k, (a, h, w, ln) in enumerate(((2, 0.36, 0.078, 0.14), (-14, 0.25, 0.062, -0.26), (18, 0.22, 0.060, 0.30), (-30, 0.15, 0.050, -0.22), (34, 0.16, 0.050, 0.24), (-46, 0.10, 0.042, -0.34),
                                       (50, 0.09, 0.040, 0.30))):
        c = at(a, 0.030, 0.012)
        o = Vector((math.sin(math.radians(a)), -math.cos(math.radians(a)), 0))
        pcs.append(flame(c, Z + o * 0.06, o, h, w, ln, f"diadem_flame_{k}", L, "Head", rows=5, thick=0.38))
    pcs.append(stud(at(0, -0.002, 0.030), -Y, 0.040, "diadem_stone", L, "Head", "garnet", "gem", 7, "garnet"))
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# outfit


def swollen(p, mats, more):
    """A piece posed by mats, grown by `more` along its normals: the tree the cloth keeps out of."""
    if p.rows:
        C, R = len(p.rows[0]), len(p.rows)
        vs = [q for row in p.rows for q in row]
        fs = [(j * C + i, j * C + (i + 1) % C, (j + 1) * C + (i + 1) % C, (j + 1) * C + i) for j in range(R - 1) for i in range(C if p.closed else C - 1)]
        for row0, cap in zip((0, R - 1), p.caps or (None, None)):
            if cap is not None:
                vs.append(cap)
                fs += [(row0 * C + i, row0 * C + (i + 1) % C, len(vs) - 1) for i in range(C)]
    else:
        vs, fs = p.verts, [tuple(f) for f in p.faces]
    wt = p.weights if callable(p.weights) else (lambda q, w={p.weights: 1.0}: w)
    me = bpy.data.meshes.new("_swollen")
    me.from_pydata([K.deform(q, wt(q), mats) for q in vs], [], fs)
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.normal_update()
    tree = BVHTree.FromPolygons([v.co + v.normal * more for v in bm.verts], [[v.index for v in f.verts] for f in bm.faces])
    bm.free()
    bpy.data.meshes.remove(me)
    return tree


def kept_weights(rows, ws):
    """The weights every point had before it was moved."""
    flat, kd = [w for row in ws for w in row], KDTree(sum(len(row) for row in rows))
    for k, q in enumerate(q for row in rows for q in row):
        kd.insert(q, k)
    kd.balance()
    return lambda q: flat[kd.find(q)[1]]


def clear_of(p, frames, things, more, out_dir, reach=0.55, wide=6.0, tall=5.0, rounds=6):
    """Moves a cloth (a grid piece, row 0 = the hem) out over `things` (posed as in every frame, `more` thicker): what each
    spot of its cells needs is spread over the neighbours like a wave, and in full down to the hem, so it swells
    instead of kinking. Returns how far its points went at most and what is still left."""
    trees = [(mats, [swollen(q, mats, more) for q in things]) for _, mats in frames]
    R, C = len(p.rows), len(p.rows[0])
    base, D, left = [[q.copy() for q in row] for row in p.rows], np.zeros((R, C)), 0.0
    ws = [[p.weights(q) for q in row] for row in p.rows]
    dirs = [[out_dir(q) for q in row] for row in p.rows]
    jj, ii = np.mgrid[0:R, 0:C]
    for _ in range(rounds):
        need = np.zeros((R, C))
        for mats, ts in trees:
            P_ = [[K.deform(p.rows[j][i], ws[j][i], mats) for i in range(C)] for j in range(R)]
            Q_ = [[(K.deform(p.rows[j][i] + dirs[j][i] * 0.1, ws[j][i], mats) - P_[j][i]).normalized() for i in range(C)] for j in range(R)]
            for j in range(R - 1):
                for i in range(C - 1):
                    q4 = [(j, i), (j, i + 1), (j + 1, i), (j + 1, i + 1)]
                    for a, b in ((0, 0), (0.5, 0), (0, 0.5), (0.5, 0.5)) + (((1, 0), (1, 0.5)) if i == C - 2 else ()):
                        k4 = [(1 - a) * (1 - b), a * (1 - b), (1 - a) * b, a * b]
                        q = sum((P_[y][x] * k for (y, x), k in zip(q4, k4)), Vector())
                        d = sum((Q_[y][x] * k for (y, x), k in zip(q4, k4)), Vector()).normalized()
                        for t in ts:
                            h = t.ray_cast(q + d * reach, -d, reach)
                            if h[0] is not None:
                                for (y, x), k in zip(q4, k4):
                                    if k > 0:
                                        need[y, x] = max(need[y, x], reach - h[3])
        left = float(need.max())
        if left < 0.004:
            break
        grow = np.zeros((R, C))
        for y, x in zip(*np.nonzero(need > 0.002)):
            dx, dy = np.abs(ii - x) / wide, np.clip(jj - y, 0, None) / tall
            f = np.clip(1 - np.hypot(dx, dy), 0, 1)
            grow = np.maximum(grow, need[y, x] * f * f * (3 - 2 * f))
        D += grow * 1.03
        for j in range(R):
            for i in range(C):
                p.rows[j][i] = base[j][i] + dirs[j][i] * float(D[j, i])
    p.weights = kept_weights(p.rows, ws)
    return round(float(D.max()), 3), round(left, 3)


def tidy_loose(ob):
    """Rim pieces (G.add_rims) leave unused inner points: they go onto a used neighbour, so no check counts them."""
    used = sorted({k for f in ob.data.polygons for k in f.vertices})
    seen = set(used)
    kd = KDTree(len(used))
    for k in used:
        kd.insert(ob.data.vertices[k].co, k)
    kd.balance()
    for v in ob.data.vertices:
        if v.index not in seen:
            v.co = kd.find(v.co)[0]


def outfit(body):
    K.CFG["glow"], K.CFG["neon"] = [], []
    base, bod, sk = hose(), gown(), skirt()
    al = {p.name: p for p in base + bod + sk}

    def rad(q):
        return Vector((q.x, q.y, 0)).normalized()

    def fit(p, parts, out_dir, reach, tol, poses=POSES):
        wt = p.weights if callable(p.weights) else U.w_fixed({p.weights: 1.0})
        print(f"  {p.name}: points moved", K.push_out_body(p.rows, K.pose_frames(body, parts, poses), wt, out_dir, reach=reach, tol=tol))
    for sd, sx in (("Left", 1.0), ("Right", -1.0)):
        def arm_out(q, sx=sx):
            return Vector((q.x - sx * 0.955, q.y, 0)).normalized()
        fit(al["sleeve_" + sd], (sd + "UpperArm", sd + "LowerArm"), arm_out, 0.12, 0.001)
        fit(al["bell_" + sd], (sd + "UpperArm", sd + "LowerArm"), arm_out, 0.14, 0.001)
        for p in (al["bell_" + sd], al["sleeve_" + sd]):  # their inner sides lie on the torso, not in it
            fit(p, ("UpperTorso",), X * sx, 0.24, 0.009)
        # in the armpit the arm and the torso share their space: there a point slides out in front or behind
        fit(al["bell_" + sd], ("UpperTorso", sd + "UpperArm", sd + "LowerArm"), X * sx, 0.44, 0.009)
        fit(al["trousers_" + sd], ("LowerTorso", sd + "UpperLeg", sd + "LowerLeg"), lambda q, sx=sx: Vector((q.x - sx * 0.34, q.y, 0)).normalized(), 0.12, 0.001)
        fit(al["trousers_" + sd], ("LowerTorso",), rad, 0.20, 0.009)
        for q in al["trousers_" + sd].rows[-1]:  # the woman's hips are fuller there than body B's
            q.y += math.copysign(0.036, q.y) * ss(0.12, 0.28, abs(q.y))
        fit(al["skirt_" + sd], ("UpperTorso", "LowerTorso", sd + "UpperLeg", sd + "LowerLeg", sd + "Foot"), rad, 0.32, 0.001)
    fit(al["bodice"], ("UpperTorso", "LeftUpperArm", "RightUpperArm"), lambda q: Vector((-math.copysign(1, q.x), 0, 0)), 0.16, 0.01)
    fit(al["bodice"], ("UpperTorso",), rad, 0.10, 0.004, ("rest",))
    fit(al["trousers_seat"], ("LowerTorso",) + LEGS, rad, 0.12, 0.008)
    for nm, lim in (("bodice", 0.690), ("trousers_seat", 0.676)):  # under the belt and the skirt, not through their sides
        for row in al[nm].rows:
            for q in row:
                if q.z < 0.80:
                    q.x = math.copysign(min(abs(q.x), lerp(lim, 0.80, ss(0.62, 0.80, q.z) if nm == "bodice" else 0.0)), q.x)
    for nm in ("bodice", "skirt_Left", "skirt_Right"):
        for row in al[nm].rows:
            for q in row:
                tuck(q, 0.046 if nm == "bodice" else 0.018)
    boots = boots_glove(body)
    for p in boots:
        if p.name.startswith("boot_shaft"):
            sd, sx = p.name.split("_")[-1], 1.0 if p.name.endswith("Left") else -1.0
            fit(p, (sd + "Foot", sd + "LowerLeg"), lambda q, sx=sx: Vector((q.x - sx * 0.34, q.y, 0)).normalized(), 0.10, 0.008)
    S.fit_panel(body, al["panel"], al)
    S.off_legs(body, al["panel"], [p for p in boots if p.name.startswith(("boot_shaft", "boot_cuff"))], POSES, 0.034)
    mn = mantle()
    def back(q):
        return Vector((q.x * 0.3, 1, 0)).normalized()
    fit(mn, ("LowerTorso",) + LEGS + ("LeftFoot", "RightFoot"), back, 0.32, 0.001)
    pcs = base + bod + sk + [mn] + belt(al["panel"]) + tools() + gorget() + bowls() + boots + diadem()
    for p in pcs:
        p.measure()
        if p.double and callable(p.weights) and not p.double.get("rim_only"):
            p.weights = Q.shell_weights(p)
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# the woman: body, outfit and pivots under the warp of cialo_k, a face and hair on her


def woman(body, objs, hair="hair_k_crown", face="face_k_vera", color="#4A2C1E"):
    """Turns the scene (after the GLB is written) into the woman's figure: the same poses, her pivots. Returns her head's objects."""
    import cialo_k
    import importlib
    import rzezba as rz
    import scena
    import twarze
    import wlosy
    K.set_pose(body, "rest")
    warp = cialo_k.Warp("k3")
    for part, ob in body.parts.items():
        warp.mesh(ob, part)
    for ob in objs:
        warp.mesh(ob)
    old, new = cialo_b.JOINTS, warp.joints()
    near = {tuple(round(c, 3) for c in old[k]): new[k] - Vector(old[k]) for k in new}
    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = body.arm
    bpy.ops.object.mode_set(mode="EDIT")
    n = 0
    for b in body.arm.data.edit_bones:
        b.use_connect = False
    for b in body.arm.data.edit_bones:
        d = near.get(tuple(round(c, 3) for c in b.head))
        if d is not None and d.length > 1e-5:
            b.head, b.tail = b.head + d, b.tail + d
            n += 1
    bpy.ops.object.mode_set(mode="OBJECT")
    print("  woman: pivots moved", n)
    skin = bpy.data.materials.get("B_Skin")
    if skin:
        skin.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*scena.lin("#D6A57C"), 1)
    body.parts["Head"].hide_render = True
    s = rz.Sculpt(twarze.FACES[face][0])
    obs = list(scena.head(s, twarze.FACES[face][1], "#D6A57C", "#4E6A4A").values()) + [scena.brows(s, twarze.BROWS.get(face, "brows_k1") if isinstance(twarze.BROWS.get(face), str) else "brows_k1", color)]
    if hair:
        obs += list(wlosy.to_blender(importlib.import_module("fryzury." + hair).build(), hair, color).values())
    root = bpy.data.objects.new("head_root", None)
    bpy.context.scene.collection.objects.link(root)
    root.rotation_euler, root.location = (0, 0, math.pi), (0, 0, HEAD_Z)
    for ob in obs:
        ob.parent = root
    bpy.context.view_layer.update()
    return obs


# ---------------------------------------------------------------------------------------------------------------
# checks

SEWN = ({"bodice", "sleeve"}, {"bodice", "bell"}, {"bell", "sleeve"}, {"bell", "facing"}, {"facing", "sleeve"}, {"bodice", "collar"}, {"bodice", "skirt"}, {"skirt", "belt"}, {"panel", "belt"},
        {"panel", "bodice"}, {"bodice", "belt"}, {"trousers", "boot"}, {"gorget", "collar"}, {"bowl", "mantle"}, {"bowl", "gorget"}, {"bodice", "trousers"}, {"sleeve", "glove"},
        {"sleeve", "bracelet"}, {"gorget", "mantle"}, {"gorget", "bell"})
BIG = ("bodice", "collar", "sleeve_", "bell_", "facing_", "skirt_", "panel", "mantle", "belt", "gorget", "bowl_", "trousers_", "boot", "glove_", "censer", "candle_case")


def check_layers(body, objs):
    """Cloth through cloth, as S.check_layers: crossing triangles of pieces that are not sewn or pinned together."""
    def fam(n):
        return n.split("_")[0]
    out = {}
    for pose in POSES:
        K.set_pose(body, pose)
        dg, trees = bpy.context.evaluated_depsgraph_get(), {}
        for ob in objs:
            ev = ob.evaluated_get(dg)
            me = ev.to_mesh()
            vs, polys = [ev.matrix_world @ v.co for v in me.vertices], [tuple(p.vertices) for p in me.polygons]
            for name, a, b in (r.split(",") for r in ob["piece_ranges"].split(";")):
                if name.startswith(BIG):
                    trees[name] = BVHTree.FromPolygons(vs, [f for f in polys if int(a) <= f[0] < int(b)])
            ev.to_mesh_clear()
        names = sorted(trees)
        for i, a in enumerate(names):
            for b in names[i + 1:]:
                if fam(a) != fam(b) and {fam(a), fam(b)} not in SEWN:
                    n = len(trees[a].overlap(trees[b]))
                    if n:
                        out[f"{pose}:{a}x{b}"] = n
    K.set_pose(body, "rest")
    print("  LAYERS", sum(out.values()), dict(sorted(out.items(), key=lambda kv: -kv[1])[:30]))
    return out


def mannish(clip):
    return {f"{k[0]}:{k[1]}>{k[2]}": v for k, v in sorted(clip.items(), key=lambda q: -q[1])}


SHOTS = S.SHOTS
SHOTS.update({"zcuff": ("run2", 60, 0.55, 1.3, 0.05), "zcuffw": ("run", 60, 0.55, 1.3, 0.05), "zcuffr": ("rest", 60, 0.55, 1.3, 0.05), "zbowl": ("rest", 180, 2.1, 3.0, 0.2), "zbowlf": ("rest", 0, 2.0, 3.0, 0.1), "zbowls": ("rest", 90, 2.0, 3.0, 0.1), "zbowl3": ("rest", 145, 2.1, 2.6, 0.45),
              "zhead": ("rest", 0, 2.6, 1.9, 0.05), "zhead3": ("rest", 40, 2.6, 1.9, 0.08), "ztoolsl": ("rest", 48, -0.1, 2.0, 0.12), "ztoolsr": ("rest", -52, -0.1, 2.0, 0.12),
              "zhemb": ("rest", 180, -1.0, 3.4, 0.3), "walkb3": ("walk", 145, 0.65, 6.2, 0.18), "zfr": ("rest", 0, 0.9, 3.4, 0.08),
              # the hems in the run, both halves of the stride: from behind, 3/4 behind, the sides
              "r2 tyl": ("run2", 180, -0.3, 4.4, 0.12), "r2 tyl lewo": ("run2", 145, -0.3, 4.4, 0.12), "r2 tyl prawo": ("run2", 215, -0.3, 4.4, 0.12), "r2 bok lewy": ("run2", 90, -0.3, 4.8, 0.10),
              "r2 bok prawy": ("run2", -90, -0.3, 4.8, 0.10), "r2 przod": ("run2", 35, -0.3, 4.4, 0.12), "r1 tyl": ("run", 180, -0.3, 4.4, 0.12), "r1 bok": ("run", -90, -0.3, 4.8, 0.10),
              "w tyl": ("walk", 180, -0.3, 4.4, 0.12), "w bok": ("walk", 90, -0.3, 4.8, 0.10)})
HEMS = ["r2 tyl", "r2 tyl lewo", "r2 tyl prawo", "r2 bok lewy", "r2 bok prawy", "r2 przod", "r1 tyl", "r1 bok"]


# ---------------------------------------------------------------------------------------------------------------
# build

LAYER_NAMES = {
    "L1_Spodnie": "welniane nogawice", "L2_Suknia": "stanik i stojka z kremowej welny, rdzawe rekawy spodnie, szerokie plisowane rekawy z lamowka",
    "L3_Spodnica": "plisowana spodnica (po polowie na noge, z tylu zamknieta), przedni panel z haftem", "L4_Plaszcz": "plisowany plaszcz-welon w kolorach ognia",
    "L5_Pas": "tkany pas z klamra-plomieniem, kadzielnica, szczypce z weglem, futeral ze swiecami, sznur modlitewny", "L5_Napiersnik": "brazowy kolnierz z promieniami",
    "L5_Czary": "SZTYWNE (UpperTorso): czary na barkach z kutymi plomieniami", "L6_Buty": "buty, prawa rekawica do wegli, lewa bransoleta",
    "L7_Diadem": "SZTYWNE (Head): diadem z kutych plomykow"}
TITLE = "Strazniczka Plomienia {} - plaszcz w kolorach ognia na brazowych czarach z kutymi plomieniami (sylwetka kobiety k3)"


def paint(pcs, density, mask=True):
    albedo, height = K.paint_atlas(pcs, M.styles(), density)
    if not mask:
        return albedo, height, None
    res = []
    for c in ("#5A5A5A", "#8E8E8E"):
        M.override = c
        res.append(K.paint_atlas(pcs, M.styles(), density)[0].mean(axis=2))
    M.override = None
    return albedo, height, np.clip((res[1] / np.maximum(res[0], 0.02) - 1.0) / (0x8E / 0x5A - 1.0), 0, 1)


def build(variant, templates, out, a):
    global VARIANT
    VARIANT = M.VARIANT = variant
    G.ROW_UNIFORM = True
    lclib.clear()
    os.makedirs(out, exist_ok=True)
    body = cialo_b.build(templates)
    K.set_pose = S.set_pose
    pcs = outfit(body)
    K.CFG.update({"bg": "#4A2A22", "shadow_prefixes": ("chain_", "hook"), "shadow_rims": (), "receivers": ("L2_Suknia", "L3_Spodnica", "L4_Plaszcz"),
                  "title_roblox": f"Strazniczka Plomienia {variant} - tylko mapy Roblox (kolor, normal, MR)"})
    sty = M.styles()
    for p in pcs:
        if p.name in ("mantle", "skirt_Left", "skirt_Right"):
            N.widen(p, 0.90)
    for p in pcs:
        if p.name in ("panel", "belt_end"):
            even_uv(p, K.pose_frames(body, (), POSES))
    N.SEWN.update({p.name: p for p in pcs if p.kind == "grid"})
    for p in pcs:
        p.dens = sty[p.style].get("density", 1.0)
        if p.kind == "grid" and p.uvmode == "norm" and p.H > 4 * p.W and not p.style.startswith("flame"):
            p.dens *= 0.4
    density = G.pack(pcs, ATLAS, mode="guillotine", pad=4, fill=0.05)
    twins = {p.share: p for p in pcs if p.share and p.rect_in is not None}
    for p in pcs:
        if p.share in twins and p.double and p.rect_in is None:
            p.rect_in = twins[p.share].rect_in
    print(f"[{variant}] pieces {len(pcs)}  density {density:.1f} px/stud")
    quick = bool(a.shots)
    albedo, height, mask = paint(pcs, density, not quick)

    def save(arr, name, mode="RGB"):
        path = os.path.join(out, f"{variant}_{name}")
        Image.fromarray((np.clip(arr, 0, 1) * 255).astype(np.uint8), mode).save(path)
        return path
    if mask is not None:
        save(mask, "maska.png", "L")
    atlas_img = K.to_image("sp_albedo", albedo)
    ao_img = bpy.data.images.new("sp_ao", ATLAS, ATLAS, alpha=False, float_buffer=False)
    ao_img.colorspace_settings.name = "Non-Color"
    layers = {}
    for p in pcs:
        layers.setdefault(p.layer, []).append(p)
    nrm_img = bpy.data.images.load(save(K.normal_map(height), "normal.png"))
    nrm_img.colorspace_settings.name = "Non-Color"
    em_img, mr_img = bpy.data.images.new("sp_em", 8, 8, alpha=False), bpy.data.images.new("sp_mr", K.PROP_SIZE, K.PROP_SIZE, alpha=False)
    mats = K.make_layer_materials(sorted(layers), atlas_img, mr_img, em_img, ao_img, nrm_img)
    objs, tris = [], {}
    for lname in sorted(layers):
        mats[lname].name = "StrazniczkaPlomienia_" + lname
        ob, t = G.make_object(lname, layers[lname], ATLAS, K.SLOTS, [mats[lname]], body.arm)
        tidy_loose(ob)
        objs.append(ob)
        tris[lname] = t
    total = sum(tris.values())
    print(f"[{variant}] triangles {tris}  total {total}")
    ix = {s: k for k, s in enumerate(K.SLOTS)}
    print("   biggest", sorted(((sum(len(f) - 2 for f in G.build_piece(p, ATLAS, ix)[1]), p.name) for p in pcs), reverse=True)[:18])
    mr, _ = K.property_maps(pcs, objs)
    mr2 = bpy.data.images.load(save(mr, "mr.png"))
    mr2.colorspace_settings.name = "Non-Color"
    clip = {} if quick else K.check_clipping(body, objs, POSES)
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
            if p.share:
                shade[sl] = 1.0
            elif slot in ("linen", "silk"):
                shade[sl] = 0.74 + 0.26 * sb[sl] ** 0.8
    final = albedo * shade[..., None] * (1 - K.contact_shadows(pcs, objs, density))[..., None]
    fin = bpy.data.images.load(save(final, "atlas.png"))
    for m in mats.values():
        for n in list(m.node_tree.nodes):
            if n.type == "TEX_IMAGE":
                if n.image is atlas_img:
                    n.image = fin
                elif n.image is mr_img:
                    n.image = mr2
                elif n.image is ao_img:
                    m.node_tree.nodes.remove(n)
    cuts = check_layers(body, objs) if a.layers or not quick else {}
    if not quick:
        bpy.ops.object.select_all(action="DESELECT")
        for name, ob in body.parts.items():
            ob.select_set(name != "Head")  # the repo is public: no Roblox template mesh
        for ob in objs + [body.arm]:
            ob.select_set(True)
        bpy.ops.export_scene.gltf(filepath=os.path.join(out, f"{variant}_strazniczka_plomienia.glb"), export_format="GLB", use_selection=True, export_animations=False)
    woman(body, objs, a.hair)
    if quick:
        S.quick_shots(body, os.path.join(out, f"{variant}_shots.png"), a.shots.split(","))
        if a.cam:
            Q.strip_lights()
            K.setup_scene((440, 600), 12)
            K.player_render(body, out, f"{variant}_kamera_gracza.png", 165.0, "kamera gracza")
        return
    clip_k = K.check_clipping(body, objs, POSES)
    cuts_k = check_layers(body, objs)
    rects = {r_ for p in pcs for r_ in (p.rect, p.rect_in if p.double else None) if r_ is not None}

    def by(c):
        return {pose: sum(v for k, v in c.items() if k[0] == pose) for pose in POSES}
    with open(os.path.join(out, f"{variant}_pomiary.json"), "w", encoding="utf-8") as fh:
        json.dump({
            "rzecz": "postac.strazniczka_plomienia", "wersja": variant, "cialo": "cialo_b v3, ogladane na cialo_k k3",
            "trojkaty_warstwy": tris, "trojkaty_razem": total, "limity": {"stroj": 11700, "warstwa": 4000}, "w_limicie": total <= 11700 and max(tris.values()) <= 4000,
            "warstwy": LAYER_NAMES, "sztywne": ["L5_Czary", "L7_Diadem"], "materialy": M.MATERIALS,
            "akcesoria": ["kadzielnica na lancuchu", "szczypce z weglem", "futeral z trzema swiecami", "sznur modlitewny", "klamra-plomien", "rekawica do wegli", "bransoleta", "diadem"],
            "neon": "brak", "pointlight": "brak", "kosci_plaszcza": "tylko R15 (bez Cape): UpperTorso, LowerTorso, uda, podudzia",
            "tekstury": {"atlas": 1024, "normal": 1024, "mr": 512, "maska": 1024, "wykorzystanie_atlasu": round(sum(r_[2] * r_[3] for r_ in rects) / float(ATLAS * ATLAS), 3)},
            "gestosc_px_na_stud": round(density, 1), "szerokosci_studs_k3": K.silhouette_widths(objs),
            "przebicia": {"metoda": "wierzcholki stroju w ciele glebiej niz 0.012; spoczynek, chod, dwa kroki biegu", "cialo_b": by(clip), "cialo_k3": by(clip_k),
                          "elementy_b": mannish(clip), "elementy_k3": mannish(clip_k)},
            "warstwa_w_warstwe": {"metoda": "pary przecinajacych sie trojkatow roznych czesci (bez zszytych i przypietych)", "pary": cuts, "pary_k3": cuts_k},
            "but_przez_tkanine": {n: {f"{b}:{pose}": sum(v for k, v in c.items() if k.startswith(pose + ":") and "boot" in k and cloth in k) for b, cloth in (("plaszcz", "mantle"), ("spodnica", "skirt"), ("panel", "panel"))
                                      for pose in POSES} for n, c in (("cialo_b", cuts), ("cialo_k3", cuts_k))}}, fh, ensure_ascii=False, indent=2)
    if a.no_render:
        return
    K.shoot = S.shoot_train
    K.sheet_render(body, out, f"{variant}_widoki.png", TITLE.format(variant))
    ims = []
    for yaw, tgt, dist in ((28.0, Vector((0.0, -0.1, 0.95)), 6.6), (152.0, Vector((0.0, 0.2, 0.75)), 7.0)):
        K.closeup_render(out, "_c.png", yaw, tgt, dist)
        ims.append(Image.open(os.path.join(out, "_c.png")).convert("RGB"))
        os.remove(os.path.join(out, "_c.png"))
    sheet = Image.new("RGB", (1800, 1000))
    for i, im in enumerate(ims):
        sheet.paste(im, (900 * i, 0))
    sheet.save(os.path.join(out, f"{variant}_zblizenie.png"))
    K.player_render(body, out, f"{variant}_kamera_gracza.png", 165.0, "kamera gracza: zza plecow, 35 st., 35 studow, chod")
    Q.strip_lights()
    K.setup_scene((440, 600), 12)
    K.player_render(body, out, f"{variant}_kamera_przod.png", -30.0, "kamera gracza: z przodu, 35 st., 35 studow, chod")
    if a.brief:
        return
    Q.strip_lights()
    S.quick_shots(body, os.path.join(out, f"{variant}_detale.png"), ["zhead3", "zfr", "ztoolsl", "ztoolsr", "zbowl", "zbowl3", "zhemb", "zbelt"])
    Q.strip_lights()
    S.quick_shots(body, os.path.join(out, f"{variant}_bieg2.png"), HEMS)
    Q.strip_lights()
    Q.sliders_render(body, objs, out, f"{variant}_suwaki.png")
    Q.strip_lights()
    K.roblox_render(body, out, mats, f"{variant}_roblox_mapy.png")


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--templates", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--variant", default=VARIANT)
    ap.add_argument("--hair", default="hair_k_crown")
    ap.add_argument("--shots", default="", help="names from SHOTS: quick views, no checks")
    ap.add_argument("--cam", action="store_true", help="with --shots: also the player's camera")
    ap.add_argument("--layers", action="store_true", help="with --shots: also the layer check")
    ap.add_argument("--fast", action="store_true")
    ap.add_argument("--brief", action="store_true", help="the sheet, the close-ups and the player's cameras only")
    ap.add_argument("--no-render", action="store_true")
    a = ap.parse_args()
    build(a.variant, a.templates.rstrip("/") + "/", a.out, a)


if __name__ == "__main__":
    main()
