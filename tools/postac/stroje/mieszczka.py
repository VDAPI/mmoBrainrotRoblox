"""Outfit "Mieszczka" (postac.mieszczka): the Burgher's Wife, a common women's outfit for every class, the pair of
"Mieszczanin" (mieszczanin.py; buying one gives both). Modelled and skinned on body B v3 (cialo_b.py), judged and rendered
on the woman's figure (cialo_k.Warp "k3").

A cloth merchant of a walled mountain town on market day. The signature, read from behind in the player's camera: a big
ochre shawl, its point down the back, the clothiers' shears in a petrol roundel on it, its ends drawn round the waist and
tied behind in a big fringed bow over a petrol skirt.
Shared with Mieszczanin: the ochre printed cloth, the bow behind, the guild's shears (medallion), the grey apron with its
petrol and brick stripes, the drawstring purse, the pincushion, petrol damask and brick wool; the same four dyes.

Layers (separate objects, one 1024 atlas):
  L1_Koszula   linen blouse with full gathered sleeves and a frilled collar, stockings
  L2_Suknia    the laced brick bodice, the petrol wool skirt with a printed hem, the brick petticoat with a lace edge
  L3_Chusta    the shawl, its fringe, its ends round the waist, the bow with two long ends; the guild's clasp
  L4_Fartuch   apron with a pocket and a tape measure, belt, chatelaine (scissors, key, needle case), purse
  L5_Dodatki   the wrist pincushion and a wound tape
  L6_Buty      laced boots

Versions: v1a the shawl with the big bow; v1b a wicker basket of cloth worn on the back over the shawl; v2, v3 see WPISY.md.

CLI: /tmp/bpyenv/bin/python -I tools/postac/stroje/mieszczka.py --templates DIR --out DIR --variant v1a|v1b|v3
     [--shots front,back,...] [--cam]  quick views only   [--only widoki,kamera,...] [--no-render] [--man v3_mieszczanin.glb]
     GLOWA_LIB = a folder with scipy (the woman's head and hairstyles)
"""

import json
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import mieszczanin as MZ  # noqa: E402,I001  (first: it sets the paths; the men's outfit, its palette, dyes and painter)
import bpy  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

import numpy as np  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402

import cialo_b  # noqa: E402
import lclib  # noqa: E402
import mieszczka_kit as KW  # noqa: E402
from mieszczanin import (G, K, P, Piece, U, X, Y, Z, button, interp, lerp, on_vest, outward, ss, strip, torso_w,  # noqa: E402
                         w_arm, w_fixed, w_foot, w_leg)
from mieszczka_kit import ALL, radial  # noqa: E402

ATLAS = K.ATLAS
VARIANT = "v3"
MZ.VARIANT = "v3"
G.build_piece = KW.two_sided(G.build_piece)
CREAM, SIGN = "#C7B78F", "#DCCEA8"  # aged linen; the guild's sign a tone lighter, it is read from afar
FLAX = "#C2B38F"  # the blouse
DIRT = "#4B3B2A"
OCHRE, OCHRE_D, OCHRE_L = "#A67637", "#6E4D25", "#CB9E58"
WICKER, WICKER_D = "#A27B4A", "#5E4226"
AL = {}  # the pieces by name, for the painters that work in space


def is_b():
    return VARIANT == "v1b"


def full():
    return not VARIANT.startswith("v1")


# ---------------------------------------------------------------------------------------------------------------
# surfaces

SK_Z = [0.50, 0.36, 0.20, -0.065, -0.40, -0.74, -1.08, -1.42, -1.70]
SK_A = [0.668, 0.690, 0.735, 0.862, 0.965, 1.070, 1.165, 1.250, 1.310]
SK_B = [0.432, 0.450, 0.505, 0.588, 0.690, 0.788, 0.874, 0.950, 1.005]
SK_CY = [0.0, 0.0, 0.004, 0.012, 0.02, 0.03, 0.04, 0.05, 0.06]
SK_AMP = [0.0, 0.004, 0.012, 0.028, 0.044, 0.058, 0.070, 0.080, 0.086]


def fold_at(t, z):
    """The folds of all the skirts at one place, so the layers lie in each other: -1 .. 1."""
    a = math.radians(t)
    f = 0.62 * math.sin(11 * a + 0.4 + 0.5 * math.sin(1.7 * z)) + 0.38 * math.sin(7 * a + 1.7)
    d = abs((t - 90.0 + 180) % 360 - 180)
    k = ss(56.0, 38.0, d) * ss(0.30, -0.75, z)
    return f * (1 - 0.75 * k) + 0.75 * k * math.cos(2 * math.pi * (t - 90.0) / 26.0)


def on_skirt(t, z, out=0.0, folds=True):
    zs = SK_Z[::-1]
    a, b, cy, amp = (interp(z, zs, q[::-1]) for q in (SK_A, SK_B, SK_CY, SK_AMP))
    x, y = G.se(math.radians(t), a + out, b + out, 2.3)
    q = Vector((x, y + cy, z))
    if folds:
        q += radial(q) * (amp * fold_at(t, z))
    lim = interp(z, [-1.05, -0.36, 0.25, 0.50], [1.20, 0.734, 0.684, 0.680]) + out  # room for the hands
    if abs(q.x) > lim:
        q.x = math.copysign(lerp(lim, abs(q.x), ss(0.20, 0.42, abs(q.y))), q.x)
    return q


BAND, SHIN, SOFT = 0.35, (0.30, 0.60), 0.2  # how the cloth passes between the legs behind; in front, behind: how much follows
# the shins; how much more the sides behind hang from the hips
REACH, LIFT = (-0.45, 0.60), (0.95, 0.62)  # in front: how far over the middle a thigh carries the cloth, how much of it the hem
# follows over the leg and at the side


def skirt_w(p):
    """The skin of everything that hangs with the skirt: the weights of one surface, taken where the ray from the axis meets
    it, so the petticoat, the apron and the bow's ends move exactly like the skirt. In front the middle and the hem are held
    by the hips (v3): only its own thigh lifts a side, and the hem draws a curve instead of a corner."""
    zs = SK_Z[::-1]
    a, b, cy = (interp(p.z, zs, q[::-1]) for q in (SK_A, SK_B, SK_CY))
    d = Vector((p.x, p.y - cy, 0)).normalized()
    r = (abs(d.x / a) ** 2.3 + abs(d.y / b) ** 2.3) ** (-1 / 2.3)
    q = Vector((d.x * r, d.y * r + cy, p.z))
    side, front = abs(d.x), ss(0.25, -0.45, d.y)
    k = SOFT * ss(0.3, 0.85, side) * (1 - front)
    w = K.w_trunk(q, BAND, SHIN[1])
    out = {n: v * (1 - k) if "Leg" in n else v for n, v in w.items()}
    legs, lo = sum(v for n, v in w.items() if "Leg" in n), ss(-0.80, -1.45, q.z) * SHIN[0]
    f = {n: v for n, v in w.items() if "Leg" not in n}
    for sd, sx in (("Left", 1), ("Right", -1)):
        v = legs * ss(*REACH, sx * q.x) * lerp(1.0, lerp(*LIFT, ss(0.35, 0.80, sx * q.x)), ss(-0.60, -1.40, q.z))
        f[sd + "UpperLeg"], f[sd + "LowerLeg"] = v * (1 - lo), v * lo
    out = {n: out.get(n, 0.0) * (1 - front) + f.get(n, 0.0) * front for n in dict.fromkeys((*out, *f))}
    out["LowerTorso"] = out.get("LowerTorso", 0.0) + max(0.0, 1.0 - sum(out.values()))
    return {n: v for n, v in out.items() if v > 1e-5}


def waist(t, out=0.0, z=0.44):
    """A point over the bodice (above z 0.42) or the smooth skirt."""
    q = on_vest(t, max(z, 0.42), out) if z > 0.42 else on_skirt(t, z, out + interp(z, SK_Z[::-1], SK_AMP[::-1]), False)
    q.z = z
    return q


def belt_z(t):
    return 0.265 + 0.03 * math.sin(math.radians(t))


MZ.waist_pt, MZ.belt_z, MZ.skirt_like = waist, belt_z, skirt_w  # his belt and purse on her skirt


def tube(path, r, sides, name, layer, slot, style, wt, closed=False, share=None, inside=None, ends=True):
    return Piece(name, layer, slot, style, wt, rows=G.tube_rows(path, r, sides, closed_path=closed), closed=True, uvmode="norm",
                 caps=(None, None) if closed or not ends else (path[0], path[-1]), inside=inside or path[len(path) // 2], share=share)


def cr(x, xs, pts):
    """Catmull-Rom through pts at xs, for floats or Vectors."""
    if xs[0] > xs[-1]:
        xs, pts = xs[::-1], pts[::-1]
    x = max(xs[0], min(xs[-1], x))
    i = next((k for k in range(len(xs) - 1) if x <= xs[k + 1]), len(xs) - 2)
    t, h = (x - xs[i]) / (xs[i + 1] - xs[i]), xs[i + 1] - xs[i]

    def tan(k):
        a, b = max(0, k - 1), min(len(xs) - 1, k + 1)
        return (pts[b] - pts[a]) * (1.0 / (xs[b] - xs[a]))
    return (pts[i] * (2 * t ** 3 - 3 * t * t + 1) + tan(i) * (h * (t ** 3 - 2 * t * t + t)) + pts[i + 1] * (3 * t * t - 2 * t ** 3)
            + tan(i + 1) * (h * (t ** 3 - t * t)))


# ---------------------------------------------------------------------------------------------------------------
# L1 the blouse


def blouse(body):
    L, pcs = "L1_Koszula", []
    rows = [G.ring(Vector((0, cy, z)), a - 0.034, b - 0.034, n, 18) for z, a, b, cy, n in MZ.WPROF[1:]]
    pcs.append(Piece("shirt_torso", L, "linen", "shirt", torso_w, rows=rows, closed=True, inside=Vector((0, 0, 1.2))))
    rows = []
    for k, (z, a, b) in enumerate(((1.80, 0.500, 0.335), (1.865, 0.440, 0.322), (1.905, 0.452, 0.345), (1.925, 0.480, 0.385))):
        row = G.ring(Vector((0, 0.02, z)), a, b, 2.1, 26)
        if k == 3:
            row = [q + radial(q) * (0.012 * math.sin(i * 2.4)) + Z * (0.012 * math.sin(i * 2.4 + 1.2)) for i, q in enumerate(row)]
        rows.append(row)
    pcs.append(Piece("collar", L, "linen", "frill", "UpperTorso", rows=rows, closed=True, inside=Vector((0, 0.02, 1.86)),
                     double={"thick": 0.014, "rim_only": True, "style": "frill"}))
    for side, sx in (("Left", 1.0), ("Right", -1.0)):
        # a full bishop sleeve gathered at the shoulder and into a band on the forearm; the fulness goes outward and back
        prof = [(0.255, 0.236, 0.0), (0.290, 0.190, 0.0), (0.345, 0.192, 0.0), (0.385, 0.232, 0.008), (0.47, 0.290, 0.020), (0.60, 0.328, 0.026),
                (0.76, 0.338, 0.026), (0.92, 0.334, 0.022), (1.10, 0.326, 0.018), (1.28, 0.312, 0.010)]
        rows, c, amps = [], [], []
        for z, r, am in prof:
            rx = min(r, 0.250 + 0.35 * max(0.0, r - 0.250))
            cc = Vector((sx * (0.710 + rx - 0.004) if r > 0.24 else sx * 0.958, 0.0, z))
            rows.append(G.ring(cc, rx, r * 0.97, 2.1, 16))
            c.append(cc)
            amps.append(am)
        for z in (1.43, 1.53, 1.60, 1.645):
            e = math.sqrt(max(0.0, 1.0 - ((z - 1.36) / 0.33) ** 2))
            outer, inner = 0.88 + 0.32 * e, interp(z, [1.43, 1.53, 1.60, 1.645], [0.815, 0.81, 0.775, 0.74])
            cc = Vector((sx * (outer + inner) / 2, 0.0, z))
            rows.append(G.ring(cc, (outer - inner) / 2, 0.275 * e, 2.1, 16))
            c.append(cc)
            amps.append(0.006)
        rows, F = K.fold_rows(rows, c, amps, 7, phase=1.0 * sx)
        for i, q in enumerate(rows[0]):  # the frill below the band
            q.z += 0.014 * math.sin(i * 2.4)
        pcs.append(Piece("sleeve_" + side, L, "linen", "sleeve", w_arm(side), rows=rows, closed=True, fold=F, caps=(None, Vector((sx * 0.885, 0, 1.68)))))
        prof = [(-1.58, 0.250, 0.260, 0.025), (-1.36, 0.268, 0.276, 0.02), (-1.02, 0.290, 0.290, 0.0), (-0.78, 0.306, 0.306, 0.0), (-0.36, 0.330, 0.330, 0.0)]
        rows = [G.ring(Vector((sx * 0.34, cy, z)), a + 0.014 * (z < -0.9), b + 0.022 * (z < -0.9), 2.2, 14) for z, a, b, cy in prof]
        pcs.append(Piece("stocking_" + side, L, "linen", "stocking", w_leg(side), rows=rows, closed=True, share="stocking"))
    al = {p.name: p for p in pcs}
    for sd, sx in (("Left", 1.0), ("Right", -1.0)):
        KW.push(body, al["sleeve_" + sd], (sd + "UpperArm", sd + "LowerArm"), lambda q, sx=sx: Vector((q.x - sx * 0.96, q.y * 0.6, 0)).normalized(), reach=0.10)
        KW.push(body, al["sleeve_" + sd], ("UpperTorso",), lambda q, sx=sx: X * sx, reach=0.16, tol=0.009)
        KW.push(body, al["stocking_" + sd], ("LowerTorso", sd + "UpperLeg", sd + "LowerLeg"), lambda q, sx=sx: Vector((q.x - sx * 0.34, q.y, 0)).normalized(), reach=0.12, tol=0.0, poses=(*ALL, "sit"))
    KW.push(body, al["shirt_torso"], ("UpperTorso", "LeftUpperArm", "RightUpperArm"), lambda q: Vector((-math.copysign(1, q.x), 0, 0)), reach=0.16, tol=0.01)
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# L2 bodice, skirt, petticoat


def bodice_top(t):
    f = abs((t + 90 + 180) % 360 - 180)  # degrees from the front
    return 1.335 - 0.05 * ss(20, 60, f) + 0.12 * ss(110, 160, f) + 0.018 * math.cos(math.radians(f * 4)) * ss(40, 0, f)


def bodice(body):
    L, C, rows = "L2_Suknia", 36, []
    for v in (0.0, 0.16, 0.36, 0.56, 0.78, 0.96, 1.0):
        rows.append([on_vest(90 + 360.0 * i / C, lerp(0.40 - 0.05 * max(0, -math.sin(math.radians(90 + 360.0 * i / C))) ** 6, bodice_top(90 + 360.0 * i / C), v), 0.010 - 0.022 * (v == 1.0) - 0.042 * v * v * math.cos(math.radians(360.0 * i / C + 90)) ** 4) for i in range(C)])
    b = Piece("bodice", L, "linen", "bodice", torso_w, rows=rows, closed=True, inside=Vector((0, 0, 0.8)))
    fr = K.pose_frames(body, ("UpperTorso", "LeftUpperArm", "RightUpperArm"), ALL)
    K.push_out_body(b.rows, fr, b.weights, lambda q: Vector((-math.copysign(1, q.x), 0, 0)), reach=0.16, tol=0.01)
    pcs = [b]
    zs = [1.265, 1.145, 1.025, 0.905, 0.785, 0.665]  # the lacing over a linen stomacher
    w = 7.6
    for k in range(len(zs) - 1):
        for s in (-1, 1):
            path = [on_vest(-90 + s * w * q, lerp(zs[k], zs[k + 1], (1 - q) / 2), 0.024 + 0.014 * (1 - abs(q)) + 0.004 * s) for q in (1, 0, -1)]
            pcs.append(tube(path, 0.0155, 4, f"lace_{k}_{s}", L, "leather", "lace", torso_w, share="lace"))
    for k, z in enumerate(zs):
        for s in (-1, 1):
            pcs.append(button(on_vest(-90 + s * w, z, 0.012), -Y, 0.024, f"eyelet_{k}_{s}", L, torso_w, n=5))
    c = on_vest(-90, 0.60, 0.040)  # its bow
    for s in (-1, 1):
        path = [c, c + Vector((s * 0.075, -0.012, 0.045)), c + Vector((s * 0.115, -0.010, -0.005)), c + Vector((s * 0.05, -0.012, -0.02))]
        pcs.append(tube(path, 0.0125, 4, f"lace_loop_{s}", L, "leather", "lace", torso_w, share="lace"))
    return pcs


SKIRT_N = 44


PET_LOW = 0.14  # how much of the petticoat shows


def levels(t):
    """The heights of the points of a skirt at `t`: the petticoat and the apron have theirs there too, so no layer cuts across
    another one's facets when the legs move."""
    h = hem(t)
    return (h, h + 0.17, h + 0.35, lerp(h, 0.5, 0.38), lerp(h, 0.5, 0.54), lerp(h, 0.5, 0.71), lerp(h, 0.5, 0.87), 0.50)


def hem(t):
    a = math.radians(t)
    return -1.40 + 0.030 * math.sin(3 * a + 0.8) + 0.018 * math.sin(7 * a + 2.0) + 0.05 * max(0.0, -math.sin(a)) ** 2


def skirts():
    ts = [90 + 360.0 * i / SKIRT_N for i in range(SKIRT_N)]

    def sheet(heights, out, flare=0.0):
        rows, F = [], []
        for j in range(len(heights(0.0))):
            row, f2 = [], []
            for t in ts:
                z = heights(t)[j]
                deep = 0.075 * ss(50, 15, abs((t + 90 + 180) % 360 - 180)) * ss(-0.35, -0.8, z) * (out < 0)  # in front the run folds it sideways
                q = on_skirt(t, z, out * (1.0 if z < -0.1 else 0.8) - deep)
                row.append(q + radial(q) * (flare * (j == 0)))
                f2.append(fold_at(t, z) * ss(0.45, -0.4, z))
            rows.append(row)
            F.append(f2)
        return rows, F

    L = "L2_Suknia"
    rows, F = sheet(levels, 0.0)
    sk = Piece("skirt", L, "linen", "skirt", skirt_w, rows=rows, closed=True, fold=F, inside=Vector((0, 0, -0.5)), double={"thick": 0.020, "rim_only": True, "style": "skirt"})
    rows, F = sheet(lambda t: (hem(t) - PET_LOW, *levels(t)[0:5]), -0.050, 0.020)
    for i, q in enumerate(rows[0]):
        q.z += 0.012 * math.sin(i * 2.3)
    for i, q in enumerate(rows[0]):  # shorter between the legs, where the run would let it hang out
        q.z += 0.025 * ss(35, 0, abs(ts[i] - 270))
    pt = Piece("petticoat", L, "linen", "petticoat", skirt_w, rows=rows, closed=True, fold=F, inside=Vector((0, 0, -1.2)),
               double={"thick": 0.016, "style": "petti_in", "slot": "linen", "density": 0.30})
    return [sk, pt]


# ---------------------------------------------------------------------------------------------------------------
# L3 the shawl

MANTLE = [(0.80, 1.300, 0.590, 0.00), (1.10, 1.300, 0.580, 0.0), (1.30, 1.265, 0.565, 0.0), (1.46, 1.190, 0.540, 0.0), (1.59, 1.075, 0.505, 0.005), (1.70, 0.880, 0.462, 0.01),
          (1.78, 0.690, 0.425, 0.015), (1.85, 0.515, 0.378, 0.02), (1.90, 0.446, 0.338, 0.02)]
HEM = [(90, (0.00, 0.625, 0.10)), (82, (0.12, 0.635, 0.26)), (73, (0.30, 0.640, 0.50)), (63, (0.52, 0.635, 0.73)), (52, (0.79, 0.600, 0.92)), (40, (1.05, 0.510, 1.05)), (27, (1.26, 0.350, 1.10)),
       (12, (1.36, 0.120, 1.10)), (-3, (1.34, -0.110, 1.10)), (-17, (1.20, -0.300, 1.09)), (-31, (0.96, -0.460, 1.02)), (-43, (0.77, -0.535, 0.88)), (-52, (0.66, -0.555, 0.70))]


def mantle(t, z, off=0.0):
    zs = [q[0] for q in MANTLE]
    a, b, cy = (interp(z, zs, [q[k] for q in MANTLE]) for k in (1, 2, 3))
    x, y = G.se(math.radians(t), a + off, b + off, 2.15)
    return Vector((x, y + cy, z))


def shawl_pt(t, v):
    s = 1.0 if t <= 90 else -1.0
    t = t if t <= 90 else 180 - t
    h = cr(t, [q[0] for q in HEM], [Vector(q[1]) for q in HEM])
    tt = lerp(t, 90 + (t - 90) * 1.02, v)
    z0 = max(h.z, 0.82)
    q = mantle(tt, lerp(z0, 1.885, v)) + (h - mantle(t, z0)) * (1 - v) ** 1.6
    return Vector((q.x * s, q.y, q.z))


def shawl_w(p):
    base = torso_w(p)
    if p.z < 0.30:
        k, sk = ss(0.30, 0.05, p.z), skirt_w(p)
        base = {n: base.get(n, 0.0) * (1 - k) + sk.get(n, 0.0) * k for n in dict.fromkeys((*base, *sk))}
    return K.w_shoulders(SH_SHARE, 1.74, 1.34, 0.62, 1.10, lambda _: base)(p)


def shawl():
    half = [90, 84.5, 79, 73, 67, 61, 54.5, 48, 41, 34, 27, 20, 13, 6, -1, -9, -17, -25, -34, -43, -52]
    ts = [180 - t for t in half[::-1]][:-1] + half
    rows, F = [], []
    for v in (0.0, 0.09, 0.22, 0.38, 0.55, 0.72, 0.87, 1.0):
        row, f2 = [], []
        for t in ts:
            q = shawl_pt(t, v)
            f = 0.6 * math.sin(math.radians(t * 9.0 + 40)) + 0.4 * math.sin(math.radians(t * 14.0))
            f *= ss(1.0, 0.5, v) * ss(6, 30, abs(t - 90)) * ss(0, 14, min(t + 52, 232 - t))
            row.append(q + radial(q) * (0.018 * f))
            f2.append(f)
        rows.append(row)
        F.append(f2)
    return Piece("shawl", "L3_Chusta", "linen", "shawl", shawl_w, rows=rows, closed=False, fold=F, inside=Vector((0, 0.0, 0.9)),
                 double={"thick": 0.020, "style": "shawl_in", "slot": "linen", "density": 0.40})


def wraps():
    """The shawl's ends drawn from its front corners round the waist to the knot behind."""
    pcs = []
    for s in (1, -1):
        path = []
        ts = [-40, -33, -23, -10, 8, 26, 44, 62, 80]
        for k, t in enumerate(ts):
            u = k / (len(ts) - 1)
            z = lerp(0.84, 0.50, ss(0.0, 0.75, u))
            q = on_vest(t, z, 0.036 + 0.030 * ss(0.5, 1.0, u))
            path.append(Vector((q.x * s, q.y, z)))
        pcs.append(strip(f"wrap_{s}", "L3_Chusta", "linen", "wrap", torso_w, path, lambda k, s=s: (Z + X * 0.10 * s).normalized(), lambda u: 0.13 + 0.13 * ss(0.0, 0.25, u) - 0.08 * u, 0.018, Vector((0, 0, 0.6)), 0.4, mid=True, share="wrap"))
    return pcs


def fringe(edge, inner, name, wt, r, step=0.047, layer="L3_Chusta", sleeves=()):
    """Yarn knotted into a hem (v3): thin three-sided strands of uneven length and lean, here and there a tassel, never flat
    teeth. inner: the next row in (its slope). sleeves: (outer BVH test per pose) from `clear_of`, what a strand must not enter."""
    cum = [0.0]
    for a, b in zip(edge, edge[1:]):
        cum.append(cum[-1] + (b - a).length)
    pcs, s, k, last = [], step * 0.4, 0, 0
    while s < cum[-1] - 0.01:
        i = min(len(edge) - 2, max(0, int(np.searchsorted(cum, s)) - 1))
        f = (s - cum[i]) / max(1e-6, cum[i + 1] - cum[i])
        q, p = edge[i].lerp(edge[i + 1], f), inner[i].lerp(inner[i + 1], f)
        tg = (edge[i + 1] - edge[i]).normalized()
        big = k - last >= 3 and r.random() < 0.45
        last = k if big else last
        d0 = ((q - p).normalized() * 0.40 - Z * 0.80 + tg * r.uniform(-0.17, 0.17)).normalized()
        L = r.uniform(0.150, 0.195) if big else r.uniform(0.070, 0.165)
        w = wt(q)
        o = radial(q)
        for out in (0.08, 0.2, 0.35, 0.55, 0.8, 1.2):  # lifted off the sleeve as far as the swinging arm asks
            d = (d0 + o * out).normalized()
            if all(t(q + d * (L * u), w) for t in sleeves for u in (0.5, 1.0)):
                break
        else:
            L *= 0.5
        u = d.cross(tg).normalized()
        v = d.cross(u)
        a0 = r.uniform(0, 2.1)
        prof = ((1.0, 0.017), (0.42, 0.027), (0.22, 0.012), (-0.10, 0.016)) if big else ((1.0, 0.007), (-0.10, 0.0145))
        rows = [[q + d * (L * at) + (u * math.cos(a0 + g) + v * math.sin(a0 + g)) * rad for g in (0.0, 2.0944, 4.1888)] for at, rad in prof]
        n = r.randrange(3)
        pcs.append(Piece(f"{name}_{k}", layer, "linen", "fringe_t" if big else "fringe_" + "abc"[n], w_fixed(w), rows=rows, closed=True, uvmode="norm", inside=q + d * (L * 0.5),
                         share="yarn_t" if big else "yarn_" + "abc"[n]))
        s += step * (1.55 if big else r.uniform(0.75, 1.3))
        k += 1
    return pcs


def clear_of(body, p, gap=0.012):
    """A test (point at rest, its weights) -> the point stays outside the closed tube `p` in every pose."""
    from mathutils.bvhtree import BVHTree
    R, C = len(p.rows), len(p.rows[0])
    faces = [(j * C + i, j * C + (i + 1) % C, (j + 1) * C + (i + 1) % C, (j + 1) * C + i) for j in range(R - 1) for i in range(C)]
    trees = []
    for _, m in K.pose_frames(body, [], ALL):
        vs = [K.deform(q, p.weights(q), m) for row in p.rows for q in row]
        trees.append((BVHTree.FromPolygons(vs, faces), m))
    mid = sum(p.rows[R // 2], Vector()) / C
    c, n, _, _ = BVHTree.FromPolygons([q for row in p.rows for q in row], faces).find_nearest(mid + X * 3)
    sign = 1.0 if n.x > 0 else -1.0

    def test(q, w):
        for t, m in trees:
            x = K.deform(q, w, m)
            c, n, _, dist = t.find_nearest(x, 0.4)
            if c is not None and (x - c).dot(n) * sign < gap:
                return False
        return True
    return test


def bow(sk, r):
    """The knot, two loops standing off the back and two long ends, all of the shawl's cloth."""
    L, pcs = "L3_Chusta", []
    kn = Vector((0.0, 0.690, 0.485))
    big = 1.0 if not is_b() else 0.55
    for s in (-1, 1):
        path, m = [], 11
        ln = (0.66 if s > 0 else 0.70) * big
        for k in range(m):
            u = k / (m - 1)
            a = 2 * math.pi * u
            x = ln * (1 - math.cos(a)) / 2
            y = 0.095 * math.sin(a) + 0.05 * math.sin(math.pi * u) - 0.14 * (x / ln) ** 2 * big
            path.append(kn + Vector((s * x, y + 0.01, 0.10 * math.sin(math.pi * u) - 0.36 * (x / ln) ** 2 * ln)))
        up = (Z + X * (s * 0.30)).normalized()
        pcs.append(strip(f"bow_loop_{s}", L, "linen", "bow", torso_w, path, up, lambda u: (0.12 + 0.36 * math.sin(math.pi * u) ** 1.3) * big, 0.016, kn, 0.6, mid=True))
    v, f = G.rounded_box(kn + Vector((0, 0.045, 0)), (0.18, 0.15, 0.20), 0.055, None, 2)
    pcs.append(Piece("bow_knot", L, "linen", "bow_knot", torso_w, verts=v, faces=f, inside=kn))
    return pcs


def bow_ends():
    """Rows from the end up to the knot, three columns: they lie on the skirt and are settled with it."""
    pcs = []
    for s in (-1, 1):
        rows, m = [], 9
        low = (-0.80 if s > 0 else -0.98) if not is_b() else -0.35
        for k in range(m):
            u = 1 - k / (m - 1)
            c, z = 90 - s * (4 + 17 * u + 2.0 * math.sin(u * 6)), lerp(0.46, low, u)
            hw = lerp(0.055, 0.205, ss(0.0, 0.85, u)) / interp(z, SK_Z[::-1], SK_A[::-1]) * 57.0
            rows.append([on_skirt(c - s * e * hw, z - 0.05 * u * e * s * s, 0.075 + 0.05 * ss(0.0, 0.3, z) + 0.018 * math.sin(u * 8 + e)) for e in (-1, -0.33, 0.33, 1)])
        pcs.append(Piece(f"bow_end_{s}", "L3_Chusta", "linen", "bow_end", skirt_w, rows=rows, closed=False, inside=Vector((0, 0, -0.2)),
                         double={"thick": 0.020, "style": "shawl_in", "slot": "linen", "density": 0.35}))
    return pcs


def clasp(sh):
    """The guild chain between the shawl's edges with the medallion of the shears, as he wears it."""
    L, pcs = "L3_Chusta", []
    pts = {}
    for s, i in ((1, len(sh.rows[0]) - 1), (-1, 0)):
        col = [row[i] for row in sh.rows]
        k = min(range(len(col) - 1), key=lambda j: abs(col[j].z - 1.55) + abs(col[j + 1].z - 1.55))
        f = max(0.0, min(1.0, (1.55 - col[k].z) / (col[k + 1].z - col[k].z)))
        q = col[k].lerp(col[k + 1], f)
        o = Vector((s * 0.35, -1, 0.25)).normalized()
        pts[s] = (q + o * 0.012 + X * s * 0.055, o)
        pcs.append(button(pts[s][0], o, 0.058, f"clasp_{s}", L, "UpperTorso", share="clasp"))
    c = on_vest(-90, 1.395, 0.066)
    for s in (1, -1):
        a = pts[s][0] + pts[s][1] * 0.025
        n = 6
        for q in range(n):
            u = (q + 0.6) / n

            def at(u):
                p = a.lerp(c + Vector((s * 0.09, 0, 0.09)), u)
                p.z -= 0.05 * math.sin(math.pi * u)
                y = on_vest(math.degrees(math.atan2(-0.45, p.x)), p.z, 0.034).y
                p.y = min(p.y, y)
                return p
            m, tg = at(u), (at(u + 0.05) - at(u - 0.05)).normalized()
            o = Vector((m.x * 0.5, m.y, 0.1)).normalized()
            tg = (tg - o * tg.dot(o)).normalized()
            rot = Matrix((tg, -o, tg.cross(-o))).transposed()
            hl, hw = (0.066, 0.046) if q % 2 == 0 else (0.058, 0.020)
            v, f = G.prism([(hl * math.cos(math.pi * i / 3), hw * math.sin(math.pi * i / 3) * 1.15) for i in range(6)], 0.018 if q % 2 == 0 else 0.034, m, rot)
            pcs.append(Piece(f"chain_{s}_{q}", L, "metal", "link" if q % 2 == 0 else "brass_plain", torso_w, verts=v, faces=f, inside=m, share="link_" + "ab"[q % 2]))
    out = [(0.150 * math.cos(2 * math.pi * q / 14), 0.135 * math.sin(2 * math.pi * q / 14)) for q in range(14)]
    v, f = G.prism(out, 0.026, c, G.mat_look(-Y), dome=0.0)
    pcs.append(Piece("medallion", L, "metal", "guild", torso_w, verts=v, faces=f, inside=c))
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# v1b the basket


def basket():
    L, pcs = "L3_Chusta", []
    c = Vector((0.0, 0.88, 0.95))
    wt = "UpperTorso"
    prof = [(0.33, -0.46), (0.37, -0.44), (0.41, -0.20), (0.45, 0.06), (0.48, 0.30), (0.50, 0.33), (0.47, 0.36)]
    rows = [G.ring(c + Z * z, r, r * 0.66, 2.7, 18) for r, z in prof]
    pcs.append(Piece("basket", L, "wood", "wicker", wt, rows=rows, closed=True, caps=(c - Z * 0.46, None), inside=c))
    pcs.append(Piece("basket_cloth", L, "linen", "bow_knot", wt, rows=[G.ring(c + Z * z, r, r * 0.66, 2.5, 14) for r, z in ((0.45, 0.30), (0.40, 0.42), (0.20, 0.47))], closed=True, caps=(None, c + Z * 0.48), inside=c))
    for k, (x, y, lean, h, st) in enumerate(((-0.24, 0.05, -0.30, 0.55, "bolt_a"), (0.06, 0.10, 0.10, 0.70, "bolt_b"), (0.28, 0.0, 0.35, 0.50, "bolt_a"))):
        a, d = c + Vector((x, y, 0.20)), Vector((lean, 0.05, 1)).normalized()
        pcs.append(Piece(f"bolt_{k}", L, "linen", st, wt, rows=G.lathe(a, d, [(0.105, 0.0), (0.110, h * 0.5), (0.105, h)], 10), closed=True, inside=a + d * h / 2))
        pcs.append(Piece(f"bolt_end_{k}", L, "linen", st + "_end", wt, rows=G.lathe(a + d * h, d, [(0.105, 0.0), (0.04, -0.015)], 10), closed=True, uvmode="norm", caps=(None, a + d * (h - 0.015)), inside=a))
    for s in (1, -1):
        path = [Vector((s * 0.36, 0.62, 1.22)), Vector((s * 0.46, 0.50, 1.60)), Vector((s * 0.50, 0.20, 1.80)), Vector((s * 0.52, -0.25, 1.74)), Vector((s * 0.56, -0.56, 1.40)), Vector((s * 0.60, -0.56, 0.95)),
                Vector((s * 0.70, -0.25, 0.70)), Vector((s * 0.68, 0.30, 0.62)), Vector((s * 0.36, 0.62, 0.62))]
        pcs.append(strip(f"basket_strap_{s}", L, "leather", "belt", wt, path, X, 0.10, 0.014, c, share="bstrap"))
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# L4 apron, belt, chatelaine, purse

AP_GAP, APRON_M, PURSE_OFF, AP_EDGE = 0.040, 5, 0.0, 0.55  # half its width in the skirt's columns


def apron(sk):
    """Cut from the settled skirt (v3): its points are the skirt's, a finger off along the normals, so in no stride one crosses
    the other; the corners are rounded and the sides lie down on the skirt."""
    R, C = len(sk.rows), SKIRT_N
    nor = KW.normals(sk.rows, True)
    sg = 1.0 if nor[C * 2 + C // 2].dot(radial(sk.rows[2][C // 2])) > 0 else -1.0
    rows, F = [], []
    for j in range(2, R):
        row, f2 = [], []
        for i in range(C // 2 - APRON_M, C // 2 + APRON_M + 1):
            e = abs(i - C // 2) / APRON_M
            k, f = (j, [0.02, 0.03, 0.07, 0.17, 0.36, 0.72][min(5, round(e * 5))] if j == 2 else 0.0) if j < R - 1 else (R - 2, 0.60)
            q = sk.rows[k][i].lerp(sk.rows[k + 1][i], f)
            n = (nor[k * C + i].lerp(nor[(k + 1) * C + i], f) * sg).normalized()
            row.append(q + n * (lerp(AP_GAP, 0.050, ss(0.10, -0.3, q.z)) * lerp(1.0, AP_EDGE, ss(0.5, 1.0, e))))
            f2.append(sk.fold[k][i])
        rows.append(row)
        F.append(f2)
    return [Piece("apron", "L4_Fartuch", "linen", "apron", skirt_w, rows=rows, closed=False, fold=F, inside=Vector((0, 0, -0.3)), double={"thick": 0.008, "rim_only": True, "style": "apron"})]


def apron_things(ap):
    """The band and the pocket with its chalk, laid on the settled apron (the tape measure is painted, lay_tape)."""
    L, pcs, bvh = "L4_Fartuch", [], K.grid_bvh([ap])

    def on(t, z, out):
        d = radial(on_skirt(t, z, 0, False))
        h = bvh.ray_cast(Vector((0, 0.02, z)) + d * 2.5, -d, 2.4)
        return (h[0] if h[0] is not None else on_skirt(t, z, 0.05)) + d * out
    nor, C, m = KW.normals(ap.rows, False), len(ap.rows[0]), len(ap.rows[0]) // 2
    sg = 1.0 if nor[C * 2 + m].dot(radial(ap.rows[2][m])) > 0 else -1.0
    rows = [[ap.rows[j][i] + nor[j * C + i] * (0.028 * sg) for i in range(m - 2, m + 3)] for j in (2, 3)]  # quad for quad over the apron's
    pcs.append(Piece("pocket", L, "linen", "apron_pocket", skirt_w, rows=rows, closed=False, double={"thick": 0.014, "rim_only": True, "style": "apron_pocket"}, inside=Vector((0, 0, -.2))))
    c = on(-98, -0.16, 0.012)
    pcs.append(Piece("chalk", L, "linen", "chalk", skirt_w, rows=G.lathe(c, (Z + X * 0.12).normalized(), [(0.028, 0), (0.028, 0.17), (0.016, 0.20)], 6), closed=True, uvmode="norm", caps=(None, c + Z * 0.205), inside=c + Z * 0.1))
    rows = [[], [], [], []]
    for i in range(30):
        t = 90 + 360 * i / 30
        for k, (dr, dz) in enumerate(((-0.02, -0.058), (0.0, -0.064), (0.0, 0.064), (-0.02, 0.058))):
            rows[k].append(waist(t, dr + 0.040 - 0.012 * math.cos(math.radians(t)) ** 2, 0.435) + Z * dz)
    pcs.append(Piece("band", L, "linen", "band_l", torso_w, rows=rows, closed=True, inside=Vector((0, 0, 0.43))))
    return pcs


def off(pcs, things, o, gap=0.045):
    """Moves a hanging thing along `o` until its nearest point is `gap` off the cloth `things`."""
    bvh = K.grid_bvh(things)

    def points(p):
        return [q for row in p.rows for q in row] + [q for q in p.caps if q is not None] if p.kind == "grid" else p.verts
    near = 9.0
    for q in [q for p in pcs for q in points(p)]:
        h = bvh.find_nearest(q)[0]
        if h is not None:
            near = min(near, (q - h).length * (1 if (q - h).dot(radial(h)) > 0 else -1))
    for p in pcs:
        for q in {id(q): q for q in points(p)}.values():
            q += o * ((gap - near) * ss(0.30, 0.12, q.z))
    return pcs


def clear_poses(body, pcs, things, o, gap=0.012, most=0.10):
    """Moves a hanging thing along `o` until no pose brings it nearer than `gap` to the cloth it hangs on."""
    from mathutils.bvhtree import BVHTree
    frames = [m for _, m in K.pose_frames(body, [], ALL)]
    grids = []
    for p in things:
        R, C = len(p.rows), len(p.rows[0])
        f = [(j * C + i, j * C + (i + 1) % C, (j + 1) * C + (i + 1) % C, (j + 1) * C + i) for j in range(R - 1) for i in range(C if p.closed else C - 1)]
        pts = [q for row in p.rows for q in row]
        n = (pts[f[0][1]] - pts[f[0][0]]).cross(pts[f[0][3]] - pts[f[0][0]])
        grids.append((pts, [p.weights(q) for q in pts], f, 1.0 if n.dot(radial(pts[0])) > 0 else -1.0))
    pts = {id(q): (q, KW.wof(p, q)) for p in pcs for q in ([q for row in p.rows for q in row] + [q for q in p.caps if q is not None] if p.kind == "grid" else p.verts)}
    near = 9.0
    for m in frames:
        for gp, gw, f, sg in grids:
            t = BVHTree.FromPolygons([K.deform(q, w, m) for q, w in zip(gp, gw)], f)
            for q, w in pts.values():
                if q.z > 0.16:
                    continue
                x = K.deform(q, w, m)
                c, n, _, _ = t.find_nearest(x, 0.4)
                if c is not None:
                    near = min(near, (x - c).dot(n) * sg)
    go = max(-most, min(most, gap - near))
    print(f"  {pcs[0].name}: nearest over the poses {near:.3f}, moved {go:.3f}")
    for q, _ in pts.values():
        q += o * (go * ss(0.30, 0.12, q.z))
    return pcs


PURSE_T, PURSE_K, PURSE_S = -144.0, 1.0, 0.82


def purse():
    """Mieszczanin's drawstring purse, flatter and close under the belt."""
    L, t = "L4_Fartuch", PURSE_T
    o = outward(t)
    c = waist(t, 0.10 * PURSE_S, belt_z(t) - 0.055 - 0.205 * PURSE_S)

    def wt(q):  # the cloth's under it, its height counted less, so it goes with the hip and keeps its shape
        return skirt_w(Vector((q.x, q.y, c.z + (q.z - c.z) * (PURSE_K if q.z < c.z + 0.16 else 1.0))))
    prof = [(0.045, -0.125), (0.105, -0.100), (0.138, -0.035), (0.130, 0.035), (0.085, 0.105), (0.052, 0.140), (0.076, 0.178), (0.094, 0.205)]
    prof = [(a * PURSE_S, b * PURSE_S) for a, b in prof]
    rows, F = K.fold_rows(G.lathe(c, Z, prof, 12), [c + Z * p[1] for p in prof], [0, 0.004, 0.006, 0.008, 0.010, 0.006, 0.012, 0.016], 6)

    def flat(q):
        return q - o * ((q - c).dot(o) * 0.38)
    pcs = [Piece("purse", L, "linen", "purse", wt, rows=[[flat(q) for q in row] for row in rows], closed=True, fold=F, caps=(c - Z * 0.133 * PURSE_S, None), inside=c)]
    ring = [flat(c + (Z * 0.145 + (X * math.cos(a) + Y * math.sin(a)) * 0.066) * PURSE_S) for a in [2 * math.pi * q / 10 for q in range(10)]]
    pcs.append(Piece("purse_cord", L, "leather", "cord", wt, rows=G.tube_rows(ring, 0.017, 4), closed=True, uvmode="norm", inside=c + Z * 0.145))
    path = [c + (Z * h + o * d) * PURSE_S for h, d in ((0.145, 0.045), (0.05, 0.103), (-0.05, 0.108))]
    pcs.append(Piece("purse_string", L, "leather", "cord", wt, rows=G.tube_rows(path, 0.012, 4, closed_path=False), closed=True, uvmode="norm", inside=path[1], share="string"))
    pcs.append(Piece("purse_tassel", L, "linen", "cord", wt, rows=G.lathe(path[-1], -Z, [(0.015, 0.0), (0.024, 0.03), (0.018, 0.05), (0.034, 0.13)], 7), closed=True, uvmode="norm", caps=(path[-1], path[-1] - Z * 0.13), inside=path[-1] - Z * 0.07, share="tassel"))
    for s in (-1, 1):
        a, b = c + (Z * 0.15 + Z.cross(o) * (0.055 * s)) * PURSE_S, waist(t + s * 5, 0.085, belt_z(t) + 0.03)
        pcs.append(Piece(f"purse_hang_{s}", L, "leather", "cord", wt, rows=G.tube_rows([a, (a + b) / 2 + o * 0.012, b], 0.013, 4, closed_path=False), closed=True, uvmode="norm", inside=(a + b) / 2, share="string"))
    return pcs


def chatelaine(body, cloth):
    """A brass hook plate on the belt, three chains: the merchant's scissors, the key of the chest, a needle case."""
    L, pcs = "L4_Fartuch", []
    t0 = -38.0
    o = outward(t0)
    wt = w_fixed(skirt_w(on_skirt(t0, -0.12)))
    c = waist(t0, 0.095, belt_z(t0) - 0.03)
    R0 = G.mat_look(o)
    v, f = G.prism([(-0.10, 0.075), (-0.10, 0.02), (0.0, -0.11), (0.10, 0.02), (0.10, 0.075)][::1], 0.022, c, R0, dome=0.012)
    top = [Piece("chat_plate", L, "metal", "brass_plain", w_fixed(torso_w(c)), verts=v, faces=f, inside=c)]
    for k, (dx, ln) in enumerate(((-0.075, 0.24), (0.0, 0.40), (0.075, 0.20))):
        t = t0 + dx * 62
        a = c + R0 @ Vector((dx, -0.01, -0.02 - 0.05 * (k == 1)))
        e = on_skirt(t, a.z - ln, 0.085)
        u = R0 @ X
        m = 5
        for q in range(m):  # chain: flat links and links on edge by turns
            p, d = a.lerp(e, (q + 0.5) / m), (e - a).normalized()
            rows = [[p + d * (0.030 * math.cos(g)) + (u if q % 2 == 0 else o) * (0.015 * math.sin(g)) + (o if q % 2 == 0 else u) * (0.007 * h) for h in (-1, 1)] for g in [2 * math.pi * i / 6 for i in range(7)]]
            pcs.append(Piece(f"chain_c{k}_{q}", L, "metal", "brass_plain", wt, rows=[list(r) for r in zip(*rows)], closed=False, uvmode="norm", inside=p, share="clink"))
            pcs[-1].twosided = True
        if k == 0:  # the needle case: a turned tube with two rings
            pcs.append(Piece("case", L, "bone", "bone_case", wt, rows=G.lathe(e, -Z, [(0.018, 0.0), (0.034, 0.02), (0.034, 0.17), (0.018, 0.19)], 7), closed=True, caps=(e, e - Z * 0.20), inside=e - Z * 0.1))
        elif k == 1:  # scissors hanging by one ring, closed, points down
            R = G.mat_look((o + Z * 0.05).normalized())
            for s in (-1, 1):
                cc = e + R @ Vector((s * 0.052, 0, -0.05))
                pcs.append(tube([cc + R @ Vector((0.043 * math.cos(g), 0, 0.055 * math.sin(g))) for g in [2 * math.pi * i / 8 for i in range(8)]], 0.0135, 4, f"scissor_ring_{s}", L, "metal", "brass_plain", wt, closed=True, inside=cc, share="sring"))
                v, f = G.prism([(s * 0.040 + 0.014, 0.0), (s * 0.040 - 0.014, 0.0), (-s * 0.026 - 0.006, -0.25), (-s * 0.026 + 0.008, -0.25)], 0.014, e + R @ Vector((0, 0.006 * s, -0.09)), R)
                pcs.append(Piece(f"scissor_blade_{s}", L, "metal", "steel", wt, verts=v, faces=f, inside=e - Z * 0.2, share="sblade"))
        else:  # the key
            R = G.mat_look(o)
            pcs.append(tube([e + R @ Vector((0.045 * math.cos(g), 0, 0.045 * math.sin(g) - 0.04)) for g in [2 * math.pi * i / 8 for i in range(8)]], 0.012, 4, "key_bow", L, "metal", "steel", wt, closed=True, inside=e - Z * 0.04, share="sring"))
            pcs.append(tube([e - Z * 0.08, e - Z * 0.27], 0.014, 5, "key_stem", L, "metal", "steel", wt, share="shank"))
            v, f = G.prism([(0.0, -0.265), (0.075, -0.265), (0.075, -0.225), (0.045, -0.225), (0.045, -0.205), (0.075, -0.205), (0.075, -0.180), (0.0, -0.180)], 0.016, e, R)
            pcs.append(Piece("key_bit", L, "metal", "steel", wt, verts=v, faces=f, inside=e + R @ Vector((0.03, 0, -0.22)), share="shank"))
    return top + clear_poses(body, off(pcs, cloth, o, 0.020), cloth, o, 0.008, 0.05)


# ---------------------------------------------------------------------------------------------------------------
# L6 boots


def boots():
    pcs = U.boots()
    for p in pcs:
        p.layer = "L6_Buty"
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# paint


def lay_print(h=0.30, y0=0.05, step=0.34, col=CREAM, heart=OCHRE_L, amount=0.88):
    """The printed hem: a row of pomegranates between curling leaves, lines and dots; the block's print a little uneven."""
    def f(cv):
        lay = Image.new("RGBA", (cv.w, cv.h), (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        c, hc = (*P.rgb8(P.hexf(col)), 255), (*P.rgb8(P.hexf(heart)), 255)
        n = max(1, round(cv.W / step))
        lw = max(1, int(0.013 * cv.ppu))
        for y, w in ((y0, 0.020), (y0 + 0.032, 0.009), (y0 + h, 0.012), (y0 + h + 0.026, 0.007)):
            yy = cv.px(0, y)[1]
            d.line((0, yy, cv.w, yy), fill=hc if w > 0.015 else c, width=max(1, int(w * cv.ppu)))
        m = y0 + 0.03 + h / 2
        for k in range(-1, n + 1):
            half = cv.half_at(m)
            su = -half + (k + 0.5) * 2 * half / n
            q = lambda x, y, su=su: cv.px(su + x, m + y)  # noqa: E731
            r = h * 0.30
            d.polygon([q(r * 0.80 * math.sin(a) * (1 - 0.28 * math.cos(a)), -r * 0.95 * math.cos(a)) for a in [2 * math.pi * i / 18 for i in range(18)]], fill=c)
            d.polygon([q(r * 0.42 * math.sin(a) * (1 - 0.4 * math.cos(a)), -r * 0.60 * math.cos(a)) for a in [2 * math.pi * i / 14 for i in range(14)]], fill=hc)
            for s in (-1, 1):
                d.polygon([q(0, r * 0.75), q(s * r * 0.45, r * 1.45), q(s * r * 0.12, r * 1.05)], fill=c)  # the crown
                pts = [q(s * (r * 0.2 + 0.5 * h * u), -r * 1.15 + 0.35 * h * math.sin(u * 3.0)) for u in [i / 9 for i in range(10)]]
                d.line(pts, fill=c, width=lw)
                for u, e in ((0.45, 1), (0.8, -1)):
                    x, y = s * (r * 0.2 + 0.5 * h * u), -r * 1.15 + 0.35 * h * math.sin(u * 3.0)
                    g = 0.075 * h / 0.30
                    d.polygon([q(x, y), q(x + s * g * 0.5, y + e * g * 0.8), q(x + s * g * 1.5, y + e * g * 0.9), q(x + s * g, y + e * g * 0.1)], fill=c)
            for j in range(4):
                x, y = q((j + 0.5) / 4 * 2 * half / n - half / n, h / 2 + 0.028)
                e = 0.012 * cv.ppu
                d.ellipse((x - e, y - e, x + e, y + e), fill=c)
        a = np.asarray(lay, np.float32) / 255.0
        worn = np.clip(0.80 + 0.35 * P.value_noise(cv.h, cv.w, max(6, cv.ppu * 0.2), np.random.default_rng(3)), 0, 1)
        k = a[..., 3:4] * amount * worn[..., None]
        shade = cv.img.mean(axis=2, keepdims=True) / max(1e-3, float(cv.img.mean()))
        cv.img = cv.img * (1 - k) + a[..., :3] * np.clip(shade, 0.5, 1.4) * k
    return f


def lay_lace(h=0.038):
    """The petticoat's lace edge: cream scallops with holes."""
    def f(cv):
        n = max(1, round(cv.W / 0.060))
        x = np.abs(((cv.su / cv.W + 0.5) * n) % 1.0 - 0.5) * 2
        top = h * (1 - 0.28 * x ** 2)
        on = np.clip((top - cv.sv) * cv.ppu * 0.7 + 0.5, 0, 1)
        hole = np.exp(-(((x * 0.03) ** 2 + (cv.sv - h * 0.50) ** 2) / 0.007 ** 2))
        c = P.hexf(CREAM) * (1 - 0.55 * np.clip(hole, 0, 1))[..., None]
        cv.img = cv.img * (1 - on[..., None]) + c * on[..., None]
        cv.hgt = np.maximum(cv.hgt, 0.5 * on * (1 - hole))
    return f


_shears = None


def shears_tile(n=1024):
    """The guild's sign drawn once: RGBA, x and z from -1 to 1."""
    global _shears
    if _shears is None:
        im = Image.new("RGBA", (n, n), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        c = n / 2
        MZ.shears(d, c, c + n * 0.03, n * 0.43, (*P.rgb8(P.hexf(SIGN)), 255), (*P.rgb8(P.hexf(OCHRE_D)), 255))
        _shears = np.asarray(im, np.float32) / 255.0
    return _shears


def lay_shawl():
    """Painted in space: the hem's border by the way along the cloth, the roundel by where it lies on the back."""
    def f(cv):
        pm = KW.posmap(AL["shawl"], cv)
        x, y, z, up, along_r = (pm[..., k] for k in range(5))
        pal = MZ.pal()
        ink, ink_d, brick, brick_d = (P.hexf(pal[k]) for k in ("m", "md", "h", "hd"))
        cream, oc = P.hexf(CREAM), P.hexf(OCHRE_L)
        sh = np.clip(cv.img.mean(axis=2) / max(1e-3, float(cv.img.mean())), 0.6, 1.35)
        aa = cv.ppu

        def put(m, col, k=1.0):
            m = np.clip(m, 0, 1)[..., None] * k
            cv.img = cv.img * (1 - m) + (col[None, None] * sh[..., None]) * m
        edge = np.minimum(up, np.maximum(cv.edge, 0.0) + 0.03)  # along the hem and up the front edges
        # small printed flowers on the field
        s = 0.135
        gx, gz = along_r / s, up / s
        row = np.floor(gz)
        fx, fz = (gx + 0.5 * (row % 2)) % 1.0 - 0.5, gz % 1.0 - 0.5
        rr = np.hypot(fx, fz) * s
        an = np.arctan2(fz, fx)
        put((0.024 * (0.72 + 0.28 * np.cos(4 * an)) - rr) * aa * 0.8 + 0.5, cream, 0.85)
        put((0.007 - rr) * aa * 0.8 + 0.5, brick)
        # the border
        put((0.190 - edge) * aa * 0.6 + 0.5, brick)
        put((0.012 - np.abs(edge - 0.190)) * aa * 0.6 + 0.5, cream)
        put((0.010 - np.abs(edge - 0.030)) * aa * 0.6 + 0.5, oc)
        along = np.where(up < cv.edge + 0.03, along_r, up)
        t = 0.165
        q = np.abs(along / t - np.round(along / t)) * t
        put((0.050 - q - np.abs(edge - 0.110) * 0.95) * aa * 0.6 + 0.5, cream)
        put((0.022 - q - np.abs(edge - 0.110) * 0.95) * aa * 0.6 + 0.5, ink)
        q2 = np.abs(along / t + 0.5 - np.round(along / t + 0.5)) * t
        for o in (0.065, 0.155):
            put((0.011 - np.hypot(q2, edge - o)) * aa * 0.6 + 0.5, oc)
        # the roundel
        cz, R = ROUND
        on = y > 0.15
        r = np.where(on, np.hypot(x, z - cz), 9.0)
        a = np.arctan2(z - cz, x)
        ray = R + 0.095 + 0.030 * np.cos(a * 16)
        put((ray - r) * aa * 0.6 + 0.5, brick)
        put((R + 0.045 - r) * aa * 0.6 + 0.5, P.hexf(SIGN))
        put((R - r) * aa * 0.6 + 0.5, ink_d * 0.5 + ink * 0.5)
        put((0.010 - np.abs(r - R * 0.90)) * aa * 0.6 + 0.5, oc)
        tl = shears_tile()
        n = tl.shape[0]
        k = R * 0.95
        ix = np.clip(((-x / k) * 0.5 + 0.5) * n, 0, n - 1).astype(int)
        iz = np.clip((0.5 - (z - cz) / k * 0.5) * n, 0, n - 1).astype(int)
        s_ = tl[iz, ix] * (r < R)[..., None]
        put(s_[..., 3], P.hexf(SIGN))
        dark = (s_[..., 3] > 0.5) & (s_[..., 0] < 0.6)
        cv.img[dark] = P.hexf(OCHRE_D)
        cv.hgt = np.maximum(cv.hgt, 0.7 * s_[..., 3])
        cv.hgt = np.maximum(cv.hgt, 0.4 * (np.abs(r - R - 0.02) < 0.026))
    return f


ROUND = (1.15, 0.38)  # the roundel's middle (z) and radius


def lay_yarn(tassel=False):
    """One strand of the fringe: twisted yarn, darker at the root; a tassel is bound with brick thread under its head."""
    def f(cv):
        s = np.sin((cv.U * 3 + cv.V * (2.0 if tassel else 5.0)) * 2 * math.pi)
        cv.mul((0.90 + 0.16 * s) * (0.62 + 0.42 * np.clip((1 - cv.V) * 1.8, 0, 1)))
        if tassel:
            m = np.abs(cv.V - 0.71) < 0.075
            cv.img[m] = P.hexf(MZ.pal()["h"]) * (0.85 + 0.15 * s[m])[..., None]
        cv.hgt = cv.hgt + 0.4 * s
    return f


def lay_dirt(h=0.22, k=0.6, seed=5, spots=0.35):
    """What the street leaves on a hem: a ragged brown edge from below, thinner upwards, and a few splashes over it."""
    def f(cv):
        rng = np.random.default_rng(seed)
        n1 = P.value_noise(cv.h, cv.w, max(8, cv.ppu * 0.32), rng)
        n2 = P.value_noise(cv.h, cv.w, max(4, cv.ppu * 0.06), rng)
        n1, n2 = ((n - n.min()) / max(1e-3, float(n.max() - n.min())) for n in (n1, n2))
        up = cv.sv / (h * (0.35 + 1.0 * n1))
        m = np.clip(1.0 - up, 0, 1) ** 0.7 * (0.65 + 0.35 * n2) * k
        m = np.maximum(m, np.clip((n2 - 0.80) * 9, 0, 1) * np.clip(1.6 - cv.sv / h * 0.7, 0, 1) * spots * k)
        cv.img = cv.img * (1 - m[..., None]) + P.hexf(DIRT) * (0.8 + 0.3 * n2)[..., None] * m[..., None]
    return f


def lay_tape(path, w=0.074):
    """The tape measure, its end out of the pocket, painted (v3): as a strip of its own it stood out of a rider's lap."""
    def f(cv):
        n = 40
        pts = [cr(i / (n - 1), [k / (len(path) - 1) for k in range(len(path))], [Vector((*q, 0)) for q in path]) for i in range(n)]
        best, along, side = np.full((cv.h, cv.w), 9.0), np.zeros((cv.h, cv.w)), np.zeros((cv.h, cv.w))
        s = 0.0
        for a, b in zip(pts, pts[1:]):
            d = b - a
            t = np.clip(((cv.su - a.x) * d.x + (cv.sv - a.y) * d.y) / d.length_squared, 0, 1)
            dx, dy = cv.su - a.x - t * d.x, cv.sv - a.y - t * d.y
            r_ = np.hypot(dx, dy)
            m = r_ < best
            best, along, side = np.where(m, r_, best), np.where(m, s + t * d.length, along), np.where(m, (dx * d.y - dy * d.x) / d.length, side)
            s += d.length
        cv.mul(1 - 0.38 * np.clip((w * 0.5 + 0.030 - best) / 0.030, 0, 1))  # its shadow on the apron
        on = np.clip((w * 0.5 - best) * cv.ppu + 0.5, 0, 1) * (along > 0.0) * (along < s)
        tick = (np.abs(along / 0.045 - np.round(along / 0.045)) * 0.045 < 0.0065) & (side > np.where(np.round(along / 0.045) % 4 == 0, -0.012, 0.010))
        c = P.hexf("#B79A55") * (1 - 0.70 * tick)[..., None]
        cv.img = cv.img * (1 - on[..., None]) + c * on[..., None]
        cv.hgt = np.maximum(cv.hgt, 0.6 * on)
    return f


def lay_rows(items):
    """Stripes across a strip at fractions of its length counted from V = 0: (v0, v1, colour)."""
    def f(cv):
        sh = cv.img.mean(axis=2, keepdims=True) / max(1e-3, float(cv.img.mean()))
        for a, b, c in items:
            m = (cv.V >= a) & (cv.V < b)
            cv.img = np.where(m[..., None], P.hexf(c) * sh, cv.img)
    return f


def lay_diamonds(v, col, step=0.13, r=0.045, core=None):
    def f(cv):
        def draw(d):
            n = max(1, round(2 * cv.half_at(v * cv.H) / step))
            h = cv.half_at(v * cv.H)
            for k in range(n):
                x, y = cv.px(-h + (k + 0.5) * 2 * h / n, v * cv.H)
                for c, q in ((col, r), (core, r * 0.42)):
                    if c:
                        e = q * cv.ppu
                        d.polygon([(x - e, y), (x, y - e), (x + e, y), (x, y + e)], fill=P.rgb8(P.hexf(c)))
        cv.overlay(draw)
    return f


def lay_stomacher(width, ground, edge):
    """The front opening: a quilted linen stomacher between two bound edges."""
    def f(cv):
        a, on = np.abs(cv.su), cv.sv > cv.H * 0.16
        sh = cv.img.mean(axis=2, keepdims=True) / max(1e-3, float(cv.img.mean()))
        mid = (a < width) & on
        q = 1 - 0.20 * (np.minimum(np.abs(((cv.su + cv.sv) / 0.055) % 1 - 0.5), np.abs(((cv.su - cv.sv) / 0.055) % 1 - 0.5)) < 0.07)
        cv.img = np.where(mid[..., None], P.hexf(ground) * sh * q[..., None] * (0.72 + 0.28 * np.clip((width - a) / 0.05, 0, 1))[..., None], cv.img)
        rim = (np.abs(a - width - 0.017) < 0.020) & on
        cv.img = np.where(rim[..., None], P.hexf(edge) * (0.8 + 0.3 * (np.sin(cv.sv * 2 * math.pi / 0.04) > 0))[..., None], cv.img)
        cv.hgt = np.where(rim, 0.6, np.where(mid, -0.2, cv.hgt))
    return f


def lay_wicker(step=0.075):
    def f(cv):
        u, v = cv.su / step, cv.sv / (step * 0.55)
        row = np.floor(v)
        w = np.cos((u + 0.5 * (row % 2)) * 2 * math.pi)
        r = np.sin((v % 1.0) * math.pi)
        cv.mul((0.55 + 0.55 * r) * (0.86 + 0.22 * w))
        cv.hgt = cv.hgt + 0.7 * r * (0.6 + 0.4 * w)
    return f


def styles():
    st = MZ.styles()
    p = MZ.pal()
    M, MD, ML, H, HD, HL = (p[k] for k in ("m", "md", "ml", "h", "hd", "hl"))
    cap = MZ.lay_highlight_cap(0.90)
    lin = dict(col=FLAX, weave=0.018, slub=0.06, mottle=0.06, relief=0.4, ridge=0.4)
    wool = dict(weave=0.03, slub=0.03, mottle=0.08, relief=0.5, ridge=0.5)
    och = dict(col=OCHRE, weave=0.035, slub=0.05, mottle=0.07, relief=0.2)
    st["shirt"] = dict(lin, density=0.55, layers=[MZ.lay_linen_folds(0.10, 0.14), MZ.lay_creases(22, 0.5, 9, 0.14), cap])
    st["frill"] = dict(lin, density=1.1, layers=[MZ.lay_vstripes(MZ.LINEN_D, 0.075, 0.018, 0.55), MZ.lay_band("top", 0.022, CREAM, OCHRE, lines=1, motif="dots", motif_col=OCHRE, spacing=0.05), cap])
    st["sleeve"] = dict(lin, fold_amount=0.34, layers=[
        MZ.lay_linen_folds(0.13, 0.10), MZ.lay_creases(16, 0.40, 21, 0.16), MZ.lay_ash_dust(0.08, 8, 0.15, MZ.LINEN_D),
        MZ.lay_band("bottom", 0.062, H, HL, motif="diamonds", motif_col=CREAM, spacing=0.085, offset=0.060, lines=2, motif_size=0.30),
        MZ.lay_sewn_seams((0.0,), 0.85, 1.05), cap])
    st["bodice"] = dict(wool, col=H, density=1.15, layers=[
        MZ.lay_damask(HL, 0.24, 0.55), MZ.lay_linen_folds(0.34, 0.05), MZ.lay_ash_dust(0.08, 11, 0.2, HL),
        MZ.lay_sewn_seams((-0.44, 0.44), 0.70, 1.15), MZ.lay_sewn_seams((-0.24, 0.24), 0.78, 1.12), MZ.lay_side_fold((-0.5, 0.5), top_frac=0.2),
        lay_stomacher(0.105, FLAX, OCHRE), MZ.lay_band("top", 0.055, HD, OCHRE, motif="diamonds", motif_col=OCHRE_L, spacing=0.09, lines=2, motif_size=0.30),
        MZ.lay_band("bottom", 0.030, HD, OCHRE, motif="dots", motif_col=OCHRE, spacing=0.06, lines=1), cap])
    st["skirt"] = dict(wool, col=M, fold_amount=0.46, density=1.0, layers=[
        MZ.lay_damask(ML, 0.30, 0.30), MZ.lay_linen_folds(0.30, 0.07), MZ.lay_creases(34, 0.45, 39, 0.22), MZ.lay_ash_dust(0.09, 13, 0.3, ML), MZ.lay_sewn_seams((-0.5, 0.0, 0.5), 0.74, 1.12),
        MZ.lay_hem_wear(0.30, 0.08, 43), lay_print(), lay_dirt(0.32, 0.80), cap])
    st["petticoat"] = dict(wool, col=H, fold_amount=0.42, density=0.72, layers=[
        MZ.lay_vstripes(HD, 0.17, 0.045, 0.75), MZ.lay_vstripes(OCHRE, 0.17, 0.012, 0.8), MZ.lay_linen_folds(0.2, 0.08), MZ.lay_ash_dust(0.14, 17, 0.4, "#5E4636"), lay_lace(), lay_dirt(0.17, 0.75, 9), cap])
    st["petti_in"] = dict(wool, col=HD, fold_amount=0.3, edge_light=0.0, layers=[MZ.lay_linen_folds(0.2, 0.08)])
    st["shawl"] = dict(och, fold_amount=0.30, density=1.22, layers=[MZ.lay_linen_folds(0.26, 0.07), MZ.lay_creases(12, 0.5, 71, 0.12), lay_shawl(), cap])
    st["shawl_in"] = dict(och, col=OCHRE_D, fold_amount=0.2, edge_light=0.0, layers=[MZ.lay_linen_folds(0.2, 0.08)])
    for k, c in (("a", "#B98D4C"), ("b", OCHRE), ("c", "#8C642F"), ("t", "#B08142")):
        st["fringe_" + k] = dict(och, col=c, weave=0.0, edge_light=0.0, density=2.2, layers=[lay_yarn(k == "t")])
    pleat = MZ.lay_vstripes(OCHRE_D, 0.062, 0.016, 0.55)
    st["wrap"] = dict(och, density=0.9, layers=[lambda cv: cv.mul(1 + 0.16 * np.sin(cv.U * 26 + np.sin(cv.V * 7))), MZ.lay_dots(CREAM, 0.15, 0.013), MZ.lay_band("edges", 0.035, H, CREAM, lines=1, motif="dots", motif_col=CREAM, spacing=0.09), cap])
    st["bow"] = dict(och, density=1.0, layers=[MZ.lay_pinch(), MZ.lay_linen_folds(0.16, 0.08), MZ.lay_dots(CREAM, 0.15, 0.016), MZ.lay_band("edges", 0.052, H, CREAM, lines=1, motif="diamonds", motif_col=CREAM, spacing=0.10, motif_size=0.32), cap])
    st["bow_end"] = dict(och, density=1.0, layers=[MZ.lay_linen_folds(0.16, 0.10), MZ.lay_dots(CREAM, 0.15, 0.016), MZ.lay_band("edges", 0.045, H, CREAM, lines=1, motif="dots", motif_col=CREAM, spacing=0.10),
                                                   MZ.lay_band("bottom", 0.20, H, CREAM, lines=2, motif="dots", motif_col=H, spacing=0.10), lay_diamonds(0.085, CREAM, 0.135, 0.055, M), cap])
    st["bow_knot"] = dict(och, layers=[pleat, cap])
    st["apron"] = dict(st["apron"], layers=[*st["apron"]["layers"], lay_dirt(0.20, 0.45, 21, 0.7)])
    st["apron_pocket"] = dict(st["apron_pocket"], density=1.5, layers=[*st["apron_pocket"]["layers"], lay_tape(((0.13, 0.42), (0.12, 0.25), (0.17, 0.13), (0.24, 0.05)), 0.058)])
    st["band_l"] = dict(lin, col=MZ.APRON, layers=[MZ.lay_ring(0.25, 0.012, M, 0.2), MZ.lay_ring(0.75, 0.012, M, 0.2), MZ.lay_linen_folds(0.12, 0.10), cap])
    st["bone_case"] = dict(col=CREAM, weave=0.0, slub=0.0, mottle=0.06, layers=[MZ.lay_ring(0.28, 0.022, MD, 0.4), MZ.lay_ring(0.62, 0.014, H, 0.4)])
    st["boot"] = dict(kind="leather", col=MZ.LEATHER, layers=[MZ.lay_scuffs(0.16, 79)])
    st["boot_shaft"] = dict(kind="leather", col=MZ.LEATHER, density=1.1, layers=[MZ.lay_scuffs(0.14, 81), U.lay_lacing(0.18, 0.84, 0.10, OCHRE, 6), MZ.lay_ring(0.42, 0.014, MZ.LINEN_D, 0.4)])
    st["boot_cuff"] = dict(kind="leather", col=MZ.LEATHER_L, layers=[MZ.lay_scuffs(0.14, 83), MZ.lay_ring(0.4, 0.012, OCHRE, 0.4)])
    st["stocking"] = dict(st["stocking"], density=0.5)
    st["wicker"] = dict(col=WICKER, weave=0.0, slub=0.0, mottle=0.12, layers=[lay_wicker(), MZ.lay_ring(0.90, 0.05, WICKER_D, 0.8)])
    return st


# ---------------------------------------------------------------------------------------------------------------
# outfit


PET_GAP, SK_CAP, ROUNDS, SH_SHARE = 0.045, 0.18, 40, 1.0


def lay_skirts(body):
    """Skirt over petticoat over stockings and boots in every pose (v3)."""
    under = [("petticoat", b, 0.020 if b.startswith("st") else 0.012) for b in AL if b.startswith(("stocking_", "boot_cuff"))]
    KW.settle(body, AL, [*under, ("skirt", "petticoat", PET_GAP)], {"petticoat": 1.0, "skirt": 1.0}, ROUNDS, SK_CAP, say="skirts", smooth=2)


def outfit(body):
    K.CFG["glow"], K.CFG["neon"] = [], []
    r = random.Random(17)
    bl, bd, sk = blouse(body), bodice(body), skirts()
    sh, wr, en = shawl(), wraps(), bow_ends()
    AL.clear()
    AL.update({p.name: p for p in bl + bd + sk + [sh] + wr + en})
    bo = boots()
    AL.update({p.name: p for p in bo})
    legs = ("LowerTorso", "LeftUpperLeg", "RightUpperLeg", "LeftLowerLeg", "RightLowerLeg", "LeftFoot", "RightFoot")
    KW.push(body, AL["petticoat"], legs, radial, 0.022, reach=0.24, tol=0.004)
    KW.push(body, AL["skirt"], legs, radial, 0.030, reach=0.24, tol=0.004)
    KW.push(body, AL["petticoat"], legs, radial, 0.030, reach=0.2, tol=0.0)
    lay_skirts(body)
    ap = apron(AL["skirt"])
    AL["apron"] = ap[0]
    KW.settle(body, AL, [("wrap_1", "bodice", 0.030), ("wrap_-1", "bodice", 0.030), ("wrap_1", "skirt", 0.030), ("wrap_-1", "skirt", 0.030)], {"wrap_1": 1.0, "wrap_-1": 1.0}, 12, say="wraps")
    KW.settle(body, AL, [("shawl", "bodice", 0.040), ("shawl", "shirt_torso", 0.034), ("shawl", "sleeve_Left", 0.036), ("shawl", "sleeve_Right", 0.036), ("shawl", "skirt", 0.05), ("shawl", "wrap_1", 0.030), ("shawl", "wrap_-1", 0.030)],
              {"shawl": 1.0}, 40, 0.16, say="shawl", smooth=4)
    KW.settle(body, AL, [("bow_end_1", "skirt", 0.040), ("bow_end_-1", "skirt", 0.040), ("bow_end_1", "shawl", 0.034), ("bow_end_-1", "shawl", 0.034)], {"bow_end_1": 1.0, "bow_end_-1": 1.0}, 24, 0.24, say="ends")
    pcs = bl + bd + sk + [sh] + wr + en + bow(AL["skirt"], r)
    n = len(sh.rows[0])
    tests = [clear_of(body, AL["sleeve_" + sd]) for sd in ("Left", "Right")]
    pcs += fringe(sh.rows[0], sh.rows[1], "fringe", shawl_w, r, sleeves=tests)
    for s in (1, -1):
        e = AL[f"bow_end_{s}"]
        pcs += fringe(e.rows[0], e.rows[1], f"fringe_end{s}", skirt_w, r, 0.040)
    pcs += clasp(sh)
    if is_b():
        pcs += basket()
    pcs += ap + apron_things(AL["apron"])
    belt = MZ.belt()
    pu = clear_poses(body, purse(), [AL["skirt"], AL["apron"]], outward(PURSE_T), 0.012, PURSE_OFF)
    pcs += belt + pu + chatelaine(body, [AL["skirt"], AL["apron"]])
    pcs += MZ.wrists(body) + bo
    layer = {"L4_Pas": "L4_Fartuch", "L5_Ozdoby": "L5_Dodatki"}
    for p in pcs:
        p.layer = layer.get(p.layer, p.layer)
        p.measure()
        if p.double and callable(p.weights) and p.kind == "grid" and not p.double.get("rim_only"):
            p.weights = MZ.shell_weights(p)
        elif p.double and p.kind == "grid" and callable(p.weights) and p.name in ("skirt", "apron", "pocket"):
            p.weights = MZ.shell_weights(p)
    AL.update({p.name: p for p in pcs})
    return pcs


TITLES = {"v1a": "Mieszczka v1a - ochrowa chusta ze znakiem cechu, zwiazana z tylu w duza kokarde z fredzlami",
          "v1b": "Mieszczka v1b - wiklinowy kosz z belami sukna na plecach, na chuscie",
          "v3": "Mieszczka v3 - ochrowa chusta ze znakiem cechu i kokarda z fredzlami, petrolowa spodnica z drukowanym rabkiem"}
LAYER_NAMES = {
    "L1_Koszula": "lniana koszula z pelnymi, marszczonymi rekawami i falbanka przy szyi, ponczochy",
    "L2_Suknia": "sznurowany gorset z ceglanego adamaszku, petrolowa spodnica z drukowanym rabkiem, ceglana halka z koronka",
    "L3_Chusta": "ochrowa chusta ze znakiem cechu, fredzle, konce wokol talii, kokarda z dwoma koncami, lancuch z medalionem",
    "L4_Fartuch": "szary fartuch z kieszenia i miara, pas z klamra, szatelena (nozyczki, klucz, igielnik), sakiewka",
    "L5_Dodatki": "poduszeczka na szpilki, miara na nadgarstku",
    "L6_Buty": "sznurowane buty z cholewa"}
BIG = ("shirt_", "sleeve_", "stocking_", "bodice", "skirt", "petticoat", "shawl", "wrap_", "bow_", "apron", "pocket", "band", "belt", "purse", "holster", "boot_", "fringe", "wrist_")
SEWN = [("shirt_", "sleeve_"), ("shirt_", "bodice"), ("bodice", "skirt"), ("bodice", "band"), ("bodice", "belt"), ("skirt", "band"), ("skirt", "belt"), ("apron", "band"), ("apron", "belt"), ("band", "belt"),
        ("wrap_", "shawl"), ("wrap_", "wrap_"), ("wrap_", "bow_"), ("wrap_", "band"), ("wrap_", "belt"), ("bow_", "bow_"), ("bow_", "shawl"), ("bow_", "band"), ("bow_", "belt"), ("shawl", "band"), ("shawl", "belt"), ("fringe", "shawl"), ("fringe", "bow_"),
        ("fringe", "fringe"), ("stocking_", "boot_"), ("boot_", "boot_"), ("pocket", "apron"), ("purse", "purse"), ("purse", "belt"), ("belt", "belt"), ("wrap_", "skirt"), ("wrap_", "bodice"), ("bodice", "apron"), ("sleeve_", "sleeve_"), ("wrist_", "wrist_")]


# ---------------------------------------------------------------------------------------------------------------
# build


def paint(pcs, density, dye):
    old, MZ.DYE = MZ.DYE, dye
    K.CFG["bg"] = "#3B3436"
    a, h = K.paint_atlas(pcs, styles(), density)
    MZ.DYE = old
    return MZ.soft_cap(a), h


def dye_mask(pcs, density):
    """R = the petrol cloth, G = the brick cloth, as in Mieszczanin's mask."""
    base_, _ = paint(pcs, density, "petrol")
    keep = MZ.DYES["petrol"]
    out = np.zeros((ATLAS, ATLAS, 3), np.float32)
    for g in (0, 1):
        m = [tuple(q) for q in keep]
        m[g] = ("#0C0C0C", "#0C0C0C", "#0C0C0C")
        MZ.DYES["petrol"] = tuple(m)
        a, _ = paint(pcs, density, "petrol")
        out[..., g] = np.clip((np.clip(1 - a.max(axis=2) / np.maximum(base_.max(axis=2), 1e-3), 0, 1) - 0.12) / 0.6, 0, 1)
    MZ.DYES["petrol"] = keep
    return out


def build(variant, templates, out, a):
    global VARIANT
    VARIANT = variant
    G.ROW_UNIFORM = True
    lclib.clear()
    os.makedirs(out, exist_ok=True)
    body = cialo_b.build(templates)
    pcs = outfit(body)
    K.SLOT_PROPS["silk"] = (0.5, 0.0, 0.1, 0.0)
    K.CFG.update({"shadow_prefixes": ("medallion", "chain_", "clasp", "buckle", "purse_string", "eyelet", "lace_", "chat_", "scissor", "key", "case", "chalk"), "shadow_rims": (),
                  "receivers": ("L1_Koszula", "L2_Suknia", "L3_Chusta", "L4_Fartuch"), "title_roblox": f"Mieszczka {variant} - tylko mapy Roblox (kolor, normal, MR): bez emisji, bez sheen"})
    sty = styles()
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
    albedo, height = paint(pcs, density, MZ.DYE)

    def save(arr, name, mode="RGB"):
        path = os.path.join(out, f"{variant}_{name}")
        Image.fromarray((np.clip(arr, 0, 1) * 255).astype(np.uint8), mode).save(path)
        return path

    def load(path, data=True):
        im = bpy.data.images.load(path)
        if data:
            im.colorspace_settings.name = "Non-Color"
        return im
    atlas_img = K.to_image("mk_albedo", albedo)
    ao_img = bpy.data.images.new("mk_ao", ATLAS, ATLAS, alpha=False, float_buffer=False)
    ao_img.colorspace_settings.name = "Non-Color"
    layers = {}
    for p in pcs:
        layers.setdefault(p.layer, []).append(p)
    nrm_img = load(save(K.normal_map(height), "normal.png"))
    em_img = bpy.data.images.new("mk_em", 8, 8, alpha=False)
    mr_img = bpy.data.images.new("mk_mr", K.PROP_SIZE, K.PROP_SIZE, alpha=False)
    mats = K.make_layer_materials(sorted(layers), atlas_img, mr_img, em_img, ao_img, nrm_img)
    objs, tris = [], {}
    for lname in sorted(layers):
        mats[lname].name = "Mieszczka_" + lname
        ob, t = G.make_object(lname, layers[lname], ATLAS, K.SLOTS, [mats[lname]], body.arm)
        objs.append(ob)
        tris[lname] = t
    total = sum(tris.values())
    print(f"[{variant}] triangles {tris}  total {total}")
    ix, fam = {s: k for k, s in enumerate(K.SLOTS)}, {}
    for p in pcs:
        k = p.layer[:2] + " " + p.name.replace("_Left", "").replace("_Right", "").rstrip("0123456789-").rstrip("_")
        fam[k] = fam.get(k, 0) + sum(len(f) - 2 for f in G.build_piece(p, ATLAS, ix)[1])
    print("   biggest", sorted(((n, k) for k, n in fam.items()), reverse=True)[:30])
    mr, _ = K.property_maps(pcs, objs)
    mr2 = load(save(mr, "mr.png"))
    checks = not quick or a.layers
    clip_b = K.check_clipping(body, objs, ALL) if checks else {}
    K.bake_ao(objs, ao_img, 4 if quick else 32)
    ao = K.read_image(ao_img)[..., 0]
    aoa = np.where(ao < 0.999, ao, 1.0)
    shade = 0.45 + 0.55 * np.clip(aoa, 0, 1) ** 0.9
    sb = np.clip(K.blur(aoa, 2.0), 0, 1)
    for p in pcs:
        for rect, slot in ((p.rect, p.slot), (p.rect_in, (p.double or {}).get("slot"))):
            if rect is not None and slot in ("linen", "silk"):
                x, y, w, h = [int(v) for v in rect]
                sl = (slice(max(0, y - 4), y + h + 4), slice(max(0, x - 4), x + w + 4))
                shade[sl] = 0.92 if p.style.startswith("fringe") else 0.68 + 0.32 * sb[sl] ** 0.8
    shade = shade * (1 - K.contact_shadows(pcs, objs, density))
    fin = load(save(albedo * shade[..., None], "atlas.png"), False)
    nodes = []
    for m in mats.values():
        for n in list(m.node_tree.nodes):
            if n.type != "TEX_IMAGE":
                continue
            if n.image is atlas_img:
                n.image = fin
                nodes.append(n)
            elif n.image is mr_img:
                n.image = mr2
            elif n.image is ao_img:
                m.node_tree.nodes.remove(n)
    dyes = []
    if not quick:
        save(dye_mask(pcs, density), "maska.png")
        if full():
            for d in MZ.DYES:
                if d != MZ.DYE:
                    dyes.append((d, load(save(paint(pcs, density, d)[0] * shade[..., None], f"atlas_{d}.png"), False)))
        bpy.ops.object.select_all(action="DESELECT")
        for name, ob in body.parts.items():
            ob.select_set(name != "Head")  # the repo is public: no Roblox template mesh
        for ob in objs + [body.arm]:
            ob.select_set(True)
        bpy.ops.export_scene.gltf(filepath=os.path.join(out, f"{variant}_mieszczka.glb"), export_format="GLB", use_selection=True, export_animations=False)
    # from here on everything is seen on the woman
    KW.to_woman(body, objs)
    clip, cuts, bare, hands = {}, {}, {}, {}
    if checks:
        clip = K.check_clipping(body, objs, ALL)
        cuts = KW.check_layers(body, objs, BIG, SEWN)
        bare = KW.body_through(body, objs, ("LowerTorso", "LeftUpperLeg", "RightUpperLeg", "LeftLowerLeg", "RightLowerLeg"), lambda n: n in ("skirt", "petticoat"))
        bare.update({"stocking " + k: v for k, v in KW.body_through(body, objs, ("LeftLowerLeg", "RightLowerLeg"), lambda n: n.startswith(("stocking_", "boot_shaft"))).items()})
    if checks:
        hands = KW.hands_free(body, objs, ("sleeve_", "wrist_", "pin", "wtape"))
    rects = {r_ for p in pcs for r_ in (p.rect, p.rect_in if p.double else None) if r_ is not None}
    result = {"tris": tris, "total": total, "density": density, "clip_b": clip_b, "clip": clip, "cuts": cuts, "bare": bare, "hands": hands, "widths": K.silhouette_widths(objs), "trunk": U.trunk_widths(objs),
              "use": round(sum(r_[2] * r_[3] for r_ in rects) / float(ATLAS * ATLAS), 3)}

    def measure():
        if not quick:
            with open(os.path.join(out, f"{variant}_pomiary.json"), "w", encoding="utf-8") as fh:
                json.dump(measurements(variant, result), fh, ensure_ascii=False, indent=2)
    measure()
    if a.no_render:
        return
    KW.face(body)
    hs = KW.hair(a.hair, "#6E3E2C")
    if quick:
        KW.quick_shots(body, os.path.join(out, f"{variant}_shots.png"), a.shots.split(","))
        if a.cam:
            KW.strip_lights()
            K.setup_scene((440, 600), 12)
            K.player_render(body, out, f"{variant}_kamera_gracza.png", 165.0, "kamera gracza")
        return
    want = set(a.only.split(",")) if a.only else None

    def on(k):
        return want is None or k in want
    file = lambda n: os.path.join(out, f"{variant}_{n}.png")  # noqa: E731
    if on("widoki"):
        K.sheet_render(body, out, f"{variant}_widoki.png", TITLES[variant])
        KW.strip_lights()
    K.setup_scene((340, 500), 28)
    if on("zblizenie"):
        ims = []
        for yaw, tgt, dist in ((-24.0, Vector((0, -0.1, 1.15)), 8.4), (160.0, Vector((0.0, 0.2, 0.95)), 8.6), (18.0, Vector((0.1, -0.3, 0.05)), 5.6)):
            K.closeup_render(out, "_c.png", yaw, tgt, dist)
            ims.append(Image.open(os.path.join(out, "_c.png")).convert("RGB"))
            os.remove(os.path.join(out, "_c.png"))
        sheet = Image.new("RGB", (2700, 1000))
        for i, im in enumerate(ims):
            sheet.paste(im, (900 * i, 0))
        sheet.save(file("zblizenie"))
    if on("kamera"):
        K.player_render(body, out, f"{variant}_kamera_gracza.png", 165.0, "kamera gracza: zza plecow, 35 st., 35 studow, chod")
    if not full():
        return
    if on("kamera"):
        K.player_render(body, out, f"{variant}_kamera_przod.png", -30.0, "kamera gracza: z przodu, 35 st., 35 studow, chod")
    KW.strip_lights()
    if on("para") and a.man:
        KW.pair_board(a.man, file("para"))
        KW.strip_lights()
    if on("barwienia") and dyes:
        cam, shots = K.setup_scene((340, 500), 20), []
        for d, img in [(MZ.DYE, fin)] + dyes:
            for n in nodes:
                n.image = img
            for v in ("back", "three"):
                shots.append(K.label(K.shoot(cam, v, os.path.join(out, "_t.png")), d))
        for n in nodes:
            n.image = fin
        sheet = Image.new("RGB", (340 * 8, 500))
        for i, im in enumerate(shots):
            sheet.paste(im, (i * 340, 0))
        sheet.save(file("barwienia"))
        KW.strip_lights()
    if on("suwaki"):
        KW.scaled_board(body, objs, file("suwaki"), (body.parts["Head"].name,))
        KW.strip_lights()
    if on("siodlo"):
        KW.saddle_board(body, file("siodlo"))
        KW.strip_lights()
    if on("bron"):
        result["bron"] = KW.weapon_board(body, objs, file("bron"))
        KW.strip_lights()
    if on("wlosy"):
        result["wlosy"] = KW.hair_board(body, objs, hs, file("wlosy"), "Mieszczka: 12 fryzur kobiecych z gry, z tyłu i z boku",
                                        lambda n: n.startswith(("shawl", "collar", "shirt", "sleeve", "bow", "fringe", "clasp", "chain", "medallion")), (-60, 0.12))
        KW.strip_lights()
    measure()
    if on("mapy"):
        K.roblox_render(body, out, mats, f"{variant}_roblox_mapy.png")


def measurements(variant, r):
    def by(c):
        return {pose: sum(v for k, v in c.items() if (k[0] if isinstance(k, tuple) else k.split(":")[0]) == pose) for pose in ALL}

    def items(c):
        return {f"{k[0]}:{k[1]}>{k[2]}": v for k, v in sorted(c.items(), key=lambda q: -q[1])}
    return {
        "rzecz": "postac.mieszczka", "wersja": variant, "cialo": "modelowane na postac.cialo_b v3, ogladane na cialo_k (k3)", "para": "postac.mieszczanin v3",
        "trojkaty_warstwy": r["tris"], "trojkaty_razem": r["total"], "limity": {"stroj": 11700, "warstwa": 4000}, "w_limicie": r["total"] <= 11700 and max(r["tris"].values()) <= 4000, "warstwy": LAYER_NAMES,
        "materialy": ["welna petrolowa z drukiem", "adamaszek ceglany", "len (koszula, fartuch)", "drukowana welna ochrowa (chusta)", "skora", "mosiadz i stal"],
        "akcesoria": ["medalion cechu na lancuchu", "szatelena: nozyczki, klucz, igielnik", "sakiewka z fredzlem", "miara krawiecka (2)", "kreda", "poduszeczka na szpilki", "klamra pasa"],
        "neon": "brak", "pointlight": "brak", "tekstury": {"atlas": 1024, "normal": 1024, "mr": 512, "maska": "1024: R petrol, G cegla (jak Mieszczanin)", "wykorzystanie_atlasu": r["use"]},
        "gestosc_px_na_stud": round(r["density"], 1), "szerokosci_studs_kobieta": r["widths"], "szerokosci_bez_rak_studs": r["trunk"],
        "przebicia": {"metoda": "wierzcholki stroju w ciele glebiej niz 0.012; spoczynek, chod, bieg i drugi krok biegu", "kobieta_k3": by(r["clip"]), "cialo_b": by(r["clip_b"]), "elementy_k3": items(r["clip"]), "elementy_b": items(r["clip_b"])},
        "cialo_przez_spodnice_k3": {"metoda": "punkty bioder i nog, nad ktorymi nie ma juz spodnicy, choc lezy tuz pod skora", **by(r["bare"]), "pary": r["bare"]},
        "warstwa_w_warstwie_k3": {"metoda": "pary przecinajacych sie trojkatow roznych czesci (bez zszytych i zwiazanych)", **by(r["cuts"]), "pary": r["cuts"]},
        "dlonie_i_przedramiona_k3": {"metoda": "pary trojkatow dloni i przedramion z reszta stroju (bez rekawow i nadgarstkow)", **by(r["hands"]), "pary": r["hands"]},
        "bron_na_plecach_y": r.get("bron", "-"), "wlosy_przeciecia": r.get("wlosy", "-")}


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--templates", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--variant", default=VARIANT)
    ap.add_argument("--shots", default="", help="names from mieszczka_kit.SHOTS: quick views only")
    ap.add_argument("--cam", action="store_true")
    ap.add_argument("--layers", action="store_true", help="with --shots: also the checks")
    ap.add_argument("--only", default="", help="widoki,zblizenie,kamera,para,barwienia,suwaki,siodlo,bron,wlosy,mapy")
    ap.add_argument("--no-render", action="store_true")
    ap.add_argument("--hair", default="hair_k_crown")
    ap.add_argument("--man", default="", help="v3_mieszczanin.glb")
    a = ap.parse_args()
    for v in a.variant.split(","):
        build(v, a.templates.rstrip("/") + "/", a.out, a)


if __name__ == "__main__":
    main()
