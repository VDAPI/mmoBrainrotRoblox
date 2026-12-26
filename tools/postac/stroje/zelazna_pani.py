"""Outfit "Zelazna Pani" (postac.zelazna_pani): the lady of the keep, a woman's skin for the Warrior, the pair of the Iron Lord
(zelazny_lord.py: the same house, the same blackened iron and old brass, another cut). Modelled and skinned on body B v3
(tools/postac/cialo_b.py), seen and judged on the woman's figure (cialo_k.Warp "k3"); roblox_k.py cuts her layers from this GLB.

Signature (from the player's camera, behind and above): a tall collar of forged steel petals that opens on both sides of the
head like a gate, low in the middle so that the hair falls through it, and a long cape of velvet the colour of dried wine
with the house's tower under the lord's crown and a forged hem. In front a waisted, engraved cuirass (one convex plate),
petal tassets over a splinted leather war skirt to the knees, open in front over mail and plate legs; a forged diadem.

Layers (one 1024 atlas):
  L1_Spod       quilted wine sleeves, mail under the arms and on the legs
  L2_Plyta      gorget, breastplate with a plackart, back plate, faulds, leaf-shaped pauldrons
  L3_Spodnica   the war skirt with steel splints, petal tassets
  L4_Peleryna   the cape with its forged hem (bones Cape1..Cape3)
  L5_Kolnierz   the collar's petals, their band, the clasps (UpperTorso only: rigid in the game)
  L6_Nogi       plate legs and shoes, vambraces, gauntlets
  L7_Ozdoby     belt, the keep's keys, the seal, the dagger, the small shield on the left forearm, the chain
  L8_Diadem     the diadem (Head only: rigid)

The cape and the collar are drawn in the woman's space (kit.inv), or her waist would pinch them.

Versions (the code is the last one's; the earlier ones: git):
  v1a  the fan: petals of one height all round the back
  v1b  the gate: two wings of petals, low in the middle (chosen: the V reads from 35 studs)
  v2   wider wings, a brass rim on every petal, a calmer velvet
  v3   a wider gate, its tallest petals turned to the camera; a waist (narrower plate, belt, faulds, pauldrons), clear hands;
       the diadem lies on the hair; an embroidered tower with the crown on its battlements; the cape bends in one arc

CLI: /tmp/bpyenv/bin/python -I tools/postac/stroje/zelazna_pani.py --templates DIR --out DIR --variant v3
     [--shots front,back,...] quick views only  [--fast] [--no-render] [--hair hair_k_crown] [--lord GLB]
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
from PIL import Image, ImageDraw, ImageFont  # noqa: E402

import cialo_b  # noqa: E402
import lclib  # noqa: E402
import pan_choragwi as C_  # noqa: E402  the plate's under-layers, arms and legs
import uczen_akademii as U  # noqa: E402
import wedrowiec as W  # noqa: E402
import wladca_nocy as M  # noqa: E402
import wladca_nocy_kit as Q  # noqa: E402
import zelazna_pani_kit as KW  # noqa: E402
import zelazna_pani_paint as T  # noqa: E402
import zelazny_lord_kit as ZK  # noqa: E402
from uczen_akademii import G, K, P, Piece, X, Y, Z, interp, lerp, ss, torso_w  # noqa: E402
from wladca_nocy_kit import noise, strip, stud, tube  # noqa: E402

ATLAS = K.ATLAS
VARIANT = "v3"
WINE, WINE_D, WINE_L = T.WINE, T.WINE_D, T.WINE_L
main_override = None

for _s, _q in (("steel", (0.42, 0.72, 0.0, 0.0)), ("mail", (0.52, 0.60, 0.0, 0.0)), ("brass", (0.44, 0.70, 0.0, 0.0)), ("linen", (0.93, 0.0, 0.0, 0.0)),
               ("silk", (0.74, 0.0, 0.0, 0.0)), ("leather", (0.60, 0.0, 0.0, 0.0)), ("glass", (0.35, 0.0, 0.0, 0.0))):
    if _s not in K.SLOTS:
        K.SLOTS.append(_s)
    K.SLOT_PROPS[_s] = _q

CAPE_CHAIN = [("Cape1", Vector((0.0, 0.62, 1.50)), Vector((0.0, 0.76, 0.55))),
              ("Cape2", Vector((0.0, 0.76, 0.55)), Vector((0.0, 0.88, -0.40))),
              ("Cape3", Vector((0.0, 0.88, -0.40)), Vector((0.0, 1.08, -1.90)))]
CAPE_SWING = {"rest": (0.0, 0.0, 0.0), "walk": (9.0, 10.0, 9.0), "run": (21.0, 14.0, 12.0)}


def pal():
    return {"main": main_override or WINE, "main_d": WINE_D, "main_l": WINE_L, "thread": T.BRASS_L, "acc": T.LEATHER, "acc_d": T.LEATHER_D, "acc_l": T.LEATHER}


U.pal = W.pal = pal
# her waist: the profile that every layer of the trunk stands on (mail, plate, belt, faulds), 6-9 % narrower under the breast
WAIST = {0.30: 0.690, 0.50: 0.640, 0.72: 0.656, 0.95: 0.758, 1.18: 0.868}
C_.GP = [(q[0], WAIST.get(q[0], q[1]), *q[2:]) for q in C_.GP]
FIX = U.w_fixed
CHEST = FIX({"UpperTorso": 1.0})


def rad(q):
    return Vector((q.x, q.y, 0)).normalized()


def lined(thick=0.022, density=0.25, rim=False, style="steel_in", slot="steel"):
    return {"thick": thick, "style": style, "slot": slot, "density": density, **({"rim_only": True} if rim else {})}


def fit(body, p, parts, out_dir, reach, tol, poses=("rest", "walk", "run", "run2")):
    wt = p.weights if callable(p.weights) else FIX({p.weights: 1.0})
    print(f"  {p.name}: points moved", K.push_out_body(p.rows, K.pose_frames(body, parts, poses), wt, out_dir, reach=reach, tol=tol))


def hip_pt(t, z, out=0.0):
    """C_.low_pt with a nearer limit on both sides: the faulds and the tassets pass inside the hanging hands."""
    q = C_.low_pt(t, z, out)
    q.x = math.copysign(min(abs(q.x), 0.706 + 0.40 * out + 0.12 * ss(-0.02, -0.50, z)), q.x)
    return q


def cape_w(p):
    """The torso, then Cape1..Cape3 in blends longer than a segment, so that the running cape bends in one arc; the corners of
    the hem trail less than its middle."""
    c1, c2 = ss(1.72, 0.55, p.z), ss(1.10, -0.55, p.z)
    c3 = ss(0.25, -1.75, p.z) * (1 - 0.45 * min(1.0, abs(p.x) / 1.2) ** 2)
    return {b: v for b, v in {"UpperTorso": 1 - c1, "Cape1": c1 * (1 - c2), "Cape2": c1 * c2 * (1 - c3), "Cape3": c1 * c2 * c3}.items() if v > 1e-4}


# ---------------------------------------------------------------------------------------------------------------
# L1 under the plate


def under(body):
    pcs = []
    for p in C_.under(body):
        if p.name == "mail_skirt":
            continue
        if p.name.startswith("mail_sleeve"):
            p.style, p.slot, p.share = "gambeson", "linen", "gambeson"
        elif p.name.startswith("hose_") and p.name != "hose_seat":
            p.style, p.slot, p.share = "chausses", "mail", "chausses"
        elif p.name == "hose_seat":
            p.style, p.slot = "seat", "mail"
        else:
            p.style = "mail"
            for row in p.rows:  # the woman's warp brings the narrowed mail a hair inside her waist
                for q in row:
                    q.x += math.copysign(0.016, q.x) * min(1.0, abs(q.x) / 0.4) * (q.z < 1.0)
        if p.name == "hose_seat":
            for row in p.rows:
                for q in row:
                    q.x *= 0.955
        if p.name.startswith("hose_"):
            x = 0.34 * (("Left" in p.name) - ("Right" in p.name))
            fit(body, p, ("LowerTorso", "LeftUpperLeg", "RightUpperLeg", "LeftLowerLeg", "RightLowerLeg"), lambda q, x=x: Vector((q.x - x, q.y, 0)).normalized(), 0.12, 0.006)
            if x:  # the fit must not carry the inner seam over to the other thigh; the top edge a little wider, it swings into the hips
                for j, row in enumerate(p.rows):
                    for q in row:
                        q.x = math.copysign(max(q.x * math.copysign(1, x), 0.014), x)
                        if j == len(p.rows) - 1:
                            q.y += math.copysign(0.024, q.y) * min(1.0, abs(q.y) / 0.2)
            else:
                p.caps = (Vector((0, 0, -0.250)), None)
        pcs.append(p)
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# L2 the plate


BR = [(0.44, 82.0), (0.475, 83.0), (0.62, 85.0), (0.82, 85.0), (1.02, 77.0), (1.20, 65.0), (1.38, 56.0), (1.52, 53.0), (1.64, 50.0)]


def chest_pt(t, z, out=0.0):
    """One convex plate from the waist to the collar, its fullest height under the collarbones, a soft keel."""
    p = C_.on_gam(t, z, 0.032 + out)
    q = max(-1.0, min(1.0, (t + 90.0) / 85.0))
    p.y -= 0.050 * math.cos(q * math.pi / 2) * math.sin(math.pi * min(1.0, max(0.0, (z - 0.42) / 1.30))) ** 0.8
    p.y -= 0.022 * max(0.0, 1 - abs(q) / 0.20) * ss(0.45, 0.7, z) * (1 - ss(1.40, 1.62, z))
    return p


def cuirass(body):
    L, C = "L2_Plyta", 15
    rows = []
    for j, (z, half) in enumerate(BR):
        rows.append([chest_pt(-90 + (2 * i / (C - 1) - 1) * half, z - 0.16 * ss(1.25, 1.64, z) * (1 - min(1.0, abs(2 * i / (C - 1) - 1) / 0.62) ** 2),
                              (0.040, 0.026, 0.0)[min(j, 2)]) for i in range(C)])
    pcs = [Piece("breast", L, "steel", "breast", torso_w, rows=rows, closed=False, inside=Vector((0, 0, 1.0)), double=lined(rim=True))]
    # the plackart: a second plate over the waist that climbs to a point, an ogee on both sides
    rows = []
    for z, half in ((0.485, 74.0), (0.60, 73.0), (0.73, 63.0), (0.86, 45.0), (0.98, 28.0), (1.11, 13.0), (1.27, 2.5)):
        rows.append([chest_pt(-90 + (2 * i / 12 - 1) * half, z, 0.030) for i in range(13)])
    pcs.append(Piece("plackart", L, "steel", "plackart", torso_w, rows=rows, closed=False, inside=Vector((0, 0, 0.8)), double=lined(0.026, rim=True)))
    rows = []
    for z, half in ((0.46, 92.0), (0.66, 94.0), (0.90, 88.0), (1.14, 66.0), (1.36, 58.0), (1.56, 54.0), (1.70, 56.0)):
        rows.append([C_.on_gam(90 + half * (2 * i / 12 - 1), z, 0.030 - 0.006 * (half > 85)) for i in range(13)])
    pcs.append(Piece("back", L, "steel", "back", torso_w, rows=rows, closed=False, inside=Vector((0, 0, 1.0))))
    for p, y in zip(pcs, (-0.3, -0.3, 0.3)):
        fit(body, p, ("UpperTorso", "LeftUpperArm", "RightUpperArm"), lambda q, y=y: Vector((-math.copysign(1, q.x), y, 0)).normalized(), 0.10, 0.008, ("rest", "walk", "run"))
    for k, (z1, z0, out) in enumerate(((0.32, 0.10, 0.050), (0.14, -0.08, 0.040))):  # hoops over the hips, their edge drawn to a point in front
        rows = []
        for z, o in ((z0, 0.012), (z0 + 0.024, 0.026), (z1, 0.0)):
            row = []
            for i in range(22):
                t = 90 + 360 * i / 22
                f = max(0.0, -math.sin(math.radians(t))) ** 6
                q = hip_pt(t, z, out + o - 0.068 * abs(math.cos(math.radians(t))) ** 3)
                q.z -= 0.06 * f * (z < z1)
                row.append(q)
            rows.append(row)
        pcs.append(Piece(f"fauld_{k}", L, "steel", "fauld", M.skirt_w, rows=rows, closed=True, inside=Vector((0, 0, z0)), double=lined(rim=True)))
        fit(body, pcs[-1], ("LowerTorso", "UpperTorso"), rad, 0.08, 0.002)
    lames = [[(1.60, 0.845, 0.470), (1.615, 0.850, 0.482), (1.68, 0.765, 0.436), (1.74, 0.690, 0.400)],
             [(1.72, 0.712, 0.418), (1.735, 0.712, 0.421), (1.82, 0.560, 0.365), (1.90, 0.455, 0.345), (1.985, 0.462, 0.360)]]
    for k, prof in enumerate(lames):
        rows = [G.ring(Vector((0, 0.008, z)), a, b, 2.25, 16) for z, a, b in prof]
        if k:
            for q in rows[-1]:
                q.z += 0.020 * q.y / 0.35
        pcs.append(Piece(f"gorget_{k}", L, "steel", "gorget", CHEST, rows=rows, closed=True, inside=Vector((0, 0, prof[0][0] + 0.05)), double=lined(0.018, rim=True)))
    return pcs


def pauldron(sx):
    """Three leaves laid over each other down the arm, every edge drawn to a point on the outside; no spikes (those are his)."""
    L, side = "L2_Plyta", "Left" if sx > 0 else "Right"
    tc, pcs, N = (0.0 if sx > 0 else 180.0), [], 13
    cx, cz, r0, rz = sx * 0.890, 1.33, 0.440, 0.500

    def weights(share):
        def w(p):
            k = ss(0.60, 1.05, abs(p.x)) * ss(1.82, 1.25, p.z) * share
            return {"UpperTorso": 1 - k, side + "UpperArm": k}
        return w
    for k, (zs, off, half, dip) in enumerate((
            ((1.02, 1.045, 1.15, 1.28), (0.006, 0.020, 0.0, -0.010), 100.0, 0.12),
            ((1.19, 1.215, 1.33, 1.47), (0.020, 0.034, 0.012, 0.004), 110.0, 0.13),
            ((1.385, 1.41, 1.52, 1.63, 1.73, 1.80, 1.822), (0.032, 0.046, 0.026, 0.020, 0.014, 0.008, 0.0), 122.0, 0.15))):
        rows = []
        for j, (z, o) in enumerate(zip(zs, off)):
            e = math.sqrt(max(0.004, 1.0 - ((z - cz) / rz) ** 2)) if z > cz else 1.0 - 0.16 * ss(1.30, 1.0, z)
            hf = half + (30.0 * ss(1.45, 1.85, z) if k == 2 else 0.0)
            row = G.ring(Vector((cx, 0, z)), r0 * e + o, r0 * e * 1.02 + o, 2.1, N, tc - hf, tc + hf)
            fade = (1.0, 0.95, 0.42, 0.10)[j] if j < 4 else 0.0
            for i, q in enumerate(row):
                u = abs(2 * i / (N - 1) - 1)
                q.z -= dip * (1 - u) ** 1.3 * fade
                d = Vector((q.x - cx, q.y, 0)).normalized()
                q += d * (0.030 * max(0.0, 1 - u / 0.16) * (1.0 if k == 2 else 0.8))  # the keel over the shoulder
            rows.append(row)
        cap = Vector((cx - sx * 0.02, 0, cz + rz * 0.995)) if k == 2 else None
        pcs.append(Piece(f"pauldron_{side}_{k}", L, "steel", f"pauldron_{min(k, 1) if k < 2 else 2}", weights((0.95, 0.82, 0.66)[k]), rows=C_.mir(rows, sx), closed=False,
                         caps=(None, cap), inside=Vector((cx - sx * 0.1, 0, zs[0] + 0.1)), share=f"pauldron_{k}", double=lined(0.024, 0.3, rim=True)))
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# L3 the war skirt

TZ = [-1.30, -0.86, -0.56, -0.26, 0.02, 0.24, 0.42]
TA = [0.970, 0.870, 0.805, 0.747, 0.712, 0.704, 0.700]
TB = [0.755, 0.710, 0.680, 0.640, 0.575, 0.515, 0.470]
TT = [-54.0, -60.0, -65.0, -71.0, -78.0, -84.0, -87.0]
PANELS = 6


def skirt_pt(u, z, out=0.0):
    t = lerp(interp(z, TZ, TT), 91.0, u)
    a, b = interp(z, TZ, TA), interp(z, TZ, TB)
    s = (u * PANELS) % 1.0
    k = 0.040 * ss(0.25, -0.8, z) * math.sin(math.pi * s) ** 0.8 - 0.012
    x, y = G.se(math.radians(t), a + k + out, b + k + out, 2.35)
    return Vector((x, y + 0.02 * ss(0.2, -0.8, z), z))


def skirt():
    C, rows, F = PANELS * 3 + 1, [], []
    for v in (0.0, 0.11, 0.30, 0.52, 0.76, 1.0):
        row, f2 = [], []
        for i in range(C):
            u = i / (C - 1)
            s = abs(2 * ((u * PANELS) % 1.0) - 1) if i % 3 else 1.0
            hem = -1.28 + 0.13 * s ** 1.5 + 0.40 * ss(0.45, 0.88, u)  # every panel ends in a point; shorter behind, over the kicked-up calf
            z = lerp(hem, 0.40, v)
            row.append(skirt_pt(u, z))
            f2.append((1 - 1.7 * s) * ss(0.3, -0.3, z))
        rows.append(row)
        F.append(f2)
    return Piece("skirt_Left", "L3_Spodnica", "leather", "skirt", M.skirt_w, rows=rows, closed=False, fold=F, inside=Vector((0.2, 0, -0.4)),
                 double={"thick": 0.026, "style": "skirt_lining", "slot": "linen", "density": 0.35})


def splints(sk):
    """A forged splint down the middle of every panel, bent over it, pointed at the end."""
    wt, pcs = Q.surf_weights(sk), []
    for k in range(PANELS - 1):
        u0 = (k + 0.5) / PANELS
        hem = -1.28 + 0.40 * ss(0.45, 0.88, u0)
        rows = []
        for z, w in ((hem + 0.075, 0.10), (hem + 0.20, 1.0), (-0.45 + 0.1 * (k > 3), 0.90), (0.10, 0.80)):
            row = []
            for s in (-1, 0, 1):
                q = skirt_pt(u0 + s * 0.040 * w / max(0.8, interp(z, TZ, TA)), z, 0.0)
                h = wt.bvh.ray_cast(q + rad(q) * 0.6, -rad(q), 1.2)
                row.append((h[0] if h[0] is not None else q) + rad(q) * (0.014 + 0.016 * (s == 0)))
            rows.append(row)
        pcs.append(Piece(f"splint_Left_{k}", "L3_Spodnica", "steel", "splint", wt, rows=rows, closed=False, inside=Vector((0.2, 0, -0.4)), share="splint", double=lined(0.018, rim=True)))
    return pcs


def tassets():
    """Two petals on each side, the same leaf as the collar's, laid over each other from the front to the hip."""
    pcs = []
    for k, (t0, half, ln) in enumerate(((-60.0, 20.0, 0.94), (-28.0, 18.0, 0.74))):
        rows = []
        for h, w in ((0.0, 0.05), (0.13, 0.50), (0.30, 0.86), (0.52, 1.0), (0.78, 0.96), (1.0, 0.86)):
            z = 0.10 - ln * (1 - h)
            row = []
            for i in range(5):
                s = i / 2 - 1
                q = hip_pt(t0 + s * half * w, z, 0.090 + 0.022 * (k == 1) + 0.026 * (1 - abs(s)) + 0.055 * (1 - h) ** 2)
                row.append(q)
            rows.append(row)
        pcs.append(Piece(f"tasset_Left_{k}", "L3_Spodnica", "steel", "tasset", M.skirt_w, rows=rows, closed=False, inside=Vector((0, 0, -0.3)), share="tasset", double=lined(0.022, 0.2, rim=True)))
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# L4 the cape (drawn in the woman's space)

CAPE_V = [0.0, 0.040, 0.13, 0.24, 0.35, 0.46, 0.57, 0.68, 0.79, 0.88, 0.95, 1.0]
CZ = [-2.1, -1.4, -0.6, 0.2, 0.8, 1.2, 1.55, 1.70, 1.82]
CW = [1.360, 1.240, 1.110, 1.010, 0.955, 0.925, 0.850, 0.755, 0.600]
CY = [1.100, 0.985, 0.860, 0.755, 0.690, 0.655, 0.610, 0.570, 0.520]


def soft(x, xs, ys):
    return sum(interp(x + d, xs, ys) for d in (-0.12, -0.08, -0.04, 0.0, 0.04, 0.08, 0.12)) / 7


def cape_fold(u, z):
    """Deep folds that spring from the collar, uneven and wandering a little; the middle, under the arms of the house, stays calm."""
    a = math.cos(2 * math.pi * (2.55 * u + 0.05 * math.sin(1.7 * z + 2 * u)))
    b = math.cos(2 * math.pi * (4.3 * u + 0.09 * z) + 1.3)
    return max(-1.0, min(1.0, 0.80 * a + 0.34 * b)) * (0.45 + 0.55 * ss(0.10, 0.42, abs(u)))


def cape(body, under_):
    N, rows, F = 27, [], []
    bvh = K.grid_bvh(under_)
    for v in CAPE_V:
        row, f2 = [], []
        for i in range(N):
            u = 2 * i / (N - 1) - 1
            z = lerp(-2.06 + 0.26 * u * u, 1.83 - 0.02 * u * u, v)
            f, low = cape_fold(u, z), ss(1.60, -0.2, z)
            w, y = soft(z, CZ, CW), soft(z, CZ, CY)
            y += (0.022 + 0.100 * low) * f * ss(1.82, 1.45, z) - lerp(0.10, 0.27, ss(1.7, 0.3, z)) * abs(u) ** 2.6
            x = u * w - 0.030 * low * math.sin(2 * math.pi * 2.55 * u)
            q = KW.inv(Vector((x, y, z)))
            h = bvh.ray_cast(Vector((q.x, 3.0, z)), -Y, 3.0)
            if h[0] is not None and h[0].y > 0:
                q.y = max(q.y, h[0].y + 0.045)
            row.append(q)
            f2.append(f * ss(1.75, 0.9, z))
        rows.append(row)
        F.append(f2)
    for row in rows:
        ys = [q.y for q in row]
        for i in range(1, N - 1):
            row[i].y = max(row[i].y, (ys[i - 1] + ys[i + 1]) / 2 - 0.05)
    return Piece("cape", "L4_Peleryna", "linen", "cape", cape_w, rows=rows, closed=False, fold=F, inside=Vector((0, 0, 0.6)),
                 double={"thick": 0.028, "style": "cape_lining", "slot": "silk", "density": 0.42})


def cape_trim(cp):
    """The forged hem: a band of steel links along the bottom, a narrow one up both edges; they bend with the cloth."""
    wt = Q.surf_weights(cp)
    vs = [q for row in cp.rows for q in row]
    N = len(cp.rows[0])
    fs = [(j * N + i, j * N + i + 1, (j + 1) * N + i + 1, (j + 1) * N + i) for j in range(len(cp.rows) - 1) for i in range(N - 1)]
    nor = G.vertex_normals(vs, fs)
    if sum(n.y for n in nor) < 0:
        nor = [-n for n in nor]

    def at(j, i, o):
        return cp.rows[j][i] + nor[j * N + i] * o
    low = [[at(0, i, 0.012) - Z * 0.022 for i in range(N)], [at(0, i, 0.024).lerp(at(1, i, 0.024), 0.5) for i in range(N)], [at(1, i, 0.010) for i in range(N)]]
    pcs = [Piece("cape_hem", "L4_Peleryna", "steel", "cape_hem", wt, rows=low, closed=False, inside=Vector((0, 0, 0)))]
    for s, (i0, i1) in ((1, (N - 1, N - 2)), (-1, (0, 1))):
        rows = [[at(j, i0, 0.018), at(j, i0, 0.018).lerp(at(j, i1, 0.018), 0.80)] for j in range(1, len(cp.rows))]
        pcs.append(Piece("cape_edge_" + ("Left" if s > 0 else "Right"), "L4_Peleryna", "steel", "cape_edge", wt, rows=rows, closed=False, inside=Vector((0, 0, 0)), share="cape_edge"))
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# L5 the collar (the woman's space too)


def seam(e, out=0.0, up=0.0):
    """The ring the petals stand on: round the nape, over the pauldrons, down to the collarbones."""
    t = math.radians(90 + e * 136)
    k = abs(e)
    x, y = G.se(t, 0.640 + out, 0.560 + out, 2.2)
    return Vector((x, y + 0.02, 1.805 + 0.185 * ss(0.26, 0.48, k) * (1 - ss(0.78, 0.96, k)) - 0.110 * ss(0.72, 1.0, k) + up))


# (where, how tall, half width, how far it leans out, how far it turns to the back in degrees); hair falls over the first three
PETALS = [(0.0, 0.20, 0.150, -0.03), (0.145, 0.25, 0.160, -0.03), (0.29, 0.34, 0.155, -0.03), (0.455, 1.14, 0.250, 0.74, 16.0),
          (0.62, 1.24, 0.265, 0.86, 16.0), (0.785, 0.66, 0.190, 0.50), (0.95, 0.33, 0.105, 0.10)]


LEAF = ((0.0, 0.66), (0.20, 0.84), (0.44, 1.0), (0.68, 0.88), (0.86, 0.52), (1.0, 0.03))


def petal(k, e, H, w, lean, turn=0.0):
    p0 = seam(e)
    d = Vector((p0.x / 0.66 ** 2, p0.y / 0.60 ** 2, 0)).normalized()
    tau = Z.cross(d)
    face = Matrix.Rotation(math.radians(math.copysign(turn, p0.x)), 3, "Z")  # the leaf turned about its own axis, not its lean
    rows, n = [], 5 if H > 0.45 else 3
    for h, m in LEAF if n == 5 else (LEAF[0], LEAF[2], LEAF[4], LEAF[5]):
        row = []
        for i in range(n):
            s = 2 * i / (n - 1) - 1
            q = p0 + Z * (H * h - 0.03 * (h == 0)) + d * (lean * (0.30 * h + 0.70 * h ** 1.9)) + face @ tau * (s * w * m)
            q -= face @ d * (0.55 * (s * w * m) ** 2 + 0.030 * abs(s) * m)  # bent round the neck, a keel down the middle
            q += d * (0.022 * (k % 2) - 0.004)
            row.append(KW.inv(q))
        rows.append(row)
    big = H > 0.45
    return Piece(f"petal_{'L' if e > 0 else 'R' if e < 0 else 'M'}{k}", "L5_Kolnierz", "steel", "petal" if big else "petal_small", "UpperTorso", rows=rows if e >= 0 else [r[::-1] for r in rows], closed=False,
                 inside=KW.inv(p0 - d * 0.5 + Z * 0.3), share=("petal" if big else "petal_small"), double=lined(0.024, 0.80, style="petal_in" if big else "petal_small", slot="steel"))


def collar():
    pcs = []
    for k, (e, *cfg) in enumerate(PETALS):
        for s in ((1,) if e == 0 else (1, -1)):
            pcs.append(petal(k, s * e, *cfg))
    rows = []
    for up, o in ((-0.050, 0.020), (-0.035, 0.050), (0.040, 0.056), (0.058, 0.026)):
        rows.append([KW.inv(seam(2 * i / 24 - 1, o, up)) for i in range(25)])
    pcs.append(Piece("collar_band", "L5_Kolnierz", "brass", "collar_band", "UpperTorso", rows=rows, closed=False, inside=Vector((0, 0.02, 1.8)), double=lined(0.012, rim=True)))
    for s in (1, -1):  # the clasps: a small shield with the crown
        q = seam(s * 1.0, 0.055)
        o = Vector((s * 0.45, -0.85, 0.12)).normalized()
        c = KW.inv(q)
        out = [(-0.105, 0.105), (-0.105, -0.02), (-0.06, -0.095), (0.0, -0.140), (0.06, -0.095), (0.105, -0.02), (0.105, 0.105), (0.0, 0.130)]
        v, f = G.prism(out, 0.040, c, G.mat_look(o))
        pcs.append(Piece(f"clasp_{'L' if s > 0 else 'R'}", "L5_Kolnierz", "brass", "clasp", "UpperTorso", verts=v, faces=f, inside=c))
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# L6 plate legs, arms


def cover_hand(body, p, side, tol=0.014):
    """The glove let out where the hand (the thumb above all) would come through between its points."""
    ob = body.parts[side + "Hand"]
    vs = [ob.matrix_world @ v.co for v in ob.data.vertices]
    pts = vs + [(vs[e.vertices[0]] + vs[e.vertices[1]]) / 2 for e in ob.data.edges]
    n, moved = len(p.rows[0]), set()
    zs = [sum(q.z for q in row) / n for row in p.rows]
    mid = [sum(row, Vector()) / n for row in p.rows]
    fs = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(len(p.rows) - 1) for i in range(n)]
    for _ in range(40):
        flat = [q for row in p.rows for q in row]
        bvh, push = BVHTree.FromPolygons(flat, fs), {}
        for q in pts:
            if not zs[0] < q.z < zs[-1]:
                continue
            c = Vector((interp(q.z, zs, [m.x for m in mid]), interp(q.z, zs, [m.y for m in mid]), q.z))
            d = q - c
            h = bvh.ray_cast(c, d.normalized(), 1.0) if d.length > 1e-3 else (None,)
            lack = d.length + tol - h[3] if h[0] is not None else 0
            if lack > 0:
                for i in fs[h[2]]:
                    if lack > push.get(i, (0,))[0]:
                        push[i] = (lack, d.normalized())
        for i, (k, d) in push.items():
            flat[i] += d * k * 0.6
        moved |= set(push)
        if not push:
            break
    print("  hand covered", side, len(moved), "left", len(push))


def limbs(body):
    L, pcs = "L6_Nogi", []
    names = {"vambrace": "vambrace", "couter": "cop", "poleyn": "cop", "handplate": "handplate", "greave": "greave", "sabaton": "sabaton", "glove": "glove", "boot": "boot"}
    for p in C_.arms(body) + C_.legs(body):
        p.layer = L
        p.style = names[p.name.split("_")[0]]
        if p.name.endswith("_back"):
            continue
        if p.slot == "gold":
            p.slot = "steel"
        if p.double:
            p.double = dict(p.double, style="steel_in", slot="steel")
        if p.name.startswith("sabaton"):
            sd = "Left" if "Left" in p.name else "Right"
            fit(body, p, (sd + "Foot", sd + "LowerLeg"), lambda q, x=(0.35 if sd == "Left" else -0.35): Vector((q.x - x, -0.25, 0.35)).normalized(), 0.12, 0.004)
        if p.name.startswith(("vambrace", "glove")):  # the woman's arms hang closer to the hips: a flat inner side
            sd, sx = ("Left", 1.0) if "Left" in p.name else ("Right", -1.0)
            for row in p.rows:
                c = sum(q.x for q in row) / len(row)
                w = max(abs(q.x - c) for q in row)
                for q in row:
                    q.x += sx * (0.040 if p.name.startswith("vamb") else 0.0) * max(0.0, -sx * (q.x - c) / w)
            fit(body, p, (sd + "LowerArm", sd + "Hand", sd + "UpperArm"), Vector((-sx, 0, 0)), 0.08, 0.004 if p.name.startswith("vamb") else 0.018)
            if p.name.startswith("glove"):
                cover_hand(body, p, sd)
        pcs.append(p)
    for side, sx in (("Left", 1.0), ("Right", -1.0)):  # cuisses: plates over the front of the thighs
        rows = []
        for z, r, h in ((-0.855, 0.388, 76), (-0.835, 0.396, 78), (-0.62, 0.384, 84), (-0.46, 0.374, 80), (-0.34, 0.356, 66)):
            row = G.ring(Vector((sx * 0.342, 0.0, z)), r, r * 1.02, 2.1, 9, -90 - h, -90 + h)
            for i, q in enumerate(row):
                q.y -= 0.022 * max(0.0, 1 - abs(i - 4) / 1.2)
                q.x = sx * max(sx * q.x, 0.045)
            rows.append(row)
        p = Piece("cuisse_" + side, L, "steel", "cuisse", side + "UpperLeg", rows=rows, closed=False, inside=Vector((sx * 0.342, 0, -0.5)), share="cuisse", double=lined(0.018, rim=True))
        fit(body, p, (side + "UpperLeg", side + "LowerLeg"), lambda q, x=sx * 0.342: Vector((q.x - x, q.y, 0)).normalized(), 0.08, 0.006, ("rest", "walk", "run"))
        pcs.append(p)
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# L7 belt, keys, seal, dagger, shield, chain


def belt_pt(t, out=0.0, dz=0.0):
    p = C_.on_gam(t, 0.34, 0.096 - 0.052 * abs(math.cos(math.radians(t))) ** 3 + out)
    p.z = 0.375 + dz + 0.045 * math.sin(math.radians(t))
    return p


def key(c, o, u, ln, r, name, layer, wt, turn):
    """One key hanging down from c: a pierced bow, a collar, a stem and a bit cut with wards."""
    d = (-Z + u * turn).normalized()
    sd = o.cross(d).normalized()
    b = c + d * r * 1.1
    pcs = [tube([b + (sd * math.cos(a) * r * 0.95 + d * math.sin(a) * r) for a in [2 * math.pi * i / 8 for i in range(8)]], r * 0.24, 4, name + "_bow", layer, "brass", "key", wt, closed=True, inside=b, share="key_bow")]
    s0 = b + d * r
    pcs.append(tube([s0 - d * 0.01, s0 + d * 0.035, s0 + d * ln], r * 0.25, 5, name + "_stem", layer, "brass", "key", wt, inside=s0 + d * ln * 0.5, share="key_stem"))
    e = s0 + d * ln
    out = [(0.0, 0.0), (0.0, 0.115), (0.045, 0.115), (0.045, 0.085), (0.070, 0.085), (0.070, 0.115), (0.115, 0.115), (0.115, 0.0), (0.075, 0.0), (0.075, 0.035), (0.050, 0.035), (0.050, 0.0)]
    k = r / 0.075
    vs = []
    for y in (-0.016, 0.016):
        vs += [e + sd * (x * k) - d * (zz * k) + o * y for x, zz in out]
    n = len(out)
    fs = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    fs += [(0, 1, 2, 3), (0, 3, 10, 11), (3, 4, 9, 10), (4, 5, 6, 7), (4, 7, 8, 9)]
    fs += [tuple(n + q for q in f[::-1]) for f in fs[n:]]
    pcs.append(Piece(name + "_bit", layer, "brass", "key", wt, verts=vs, faces=fs, inside=e, share="key_bit"))
    return pcs


def ornaments(plates):
    L, pcs = "L7_Ozdoby", []
    rows = [[belt_pt(90 + 360 * i / 26, o, dz) for i in range(26)] for dz, o in ((-0.082, -0.03), (-0.074, 0.0), (0.074, 0.0), (0.082, -0.03))]
    pcs.append(Piece("belt", L, "leather", "belt", torso_w, rows=rows, closed=True, inside=Vector((0, 0, 0.375))))
    c = belt_pt(-90, 0.024)
    v, f = G.prism([(-0.175, -0.075), (-0.105, -0.125), (0.0, -0.165), (0.105, -0.125), (0.175, -0.075), (0.175, 0.090), (0.0, 0.125), (-0.175, 0.090)], 0.045, c, G.mat_look(-Y))
    pcs.append(Piece("buckle", L, "brass", "buckle", torso_w, verts=v, faces=f, inside=c))
    # the keep's keys on the right hip
    t = -131.0
    top, o = belt_pt(t, 0.030, -0.03), rad(belt_pt(t))
    u = Z.cross(o)
    wt = FIX(M.skirt_w(Vector((top.x, top.y, 0.02))))
    rc = top + o * 0.050 - Z * 0.165
    pcs.append(strip("key_loop", L, "leather", "strap", wt, [top + Z * 0.06, top - Z * 0.05 + o * 0.015, rc + Z * 0.095 + o * 0.004], u, 0.075, 0.014, Vector((0, 0, 0.2)), share="strap"))
    pcs.append(tube([rc + u * math.cos(a) * 0.105 + Z * math.sin(a) * 0.105 for a in [2 * math.pi * i / 8 for i in range(8)]], 0.017, 4, "key_ring", L, "steel", "steel_plain", wt, closed=True, inside=rc))
    for k, (a, ln, r, tn) in enumerate(((-128, 0.31, 0.066, -0.22), (-92, 0.38, 0.075, 0.02), (-56, 0.25, 0.058, 0.26))):
        a = math.radians(a)
        pcs += key(rc + u * math.cos(a) * 0.10 + Z * (math.sin(a) * 0.10 + 0.02) + o * (0.030 * (k - 1)), o, u, ln, r, f"key_{k}", L, wt, tn)
    # the seal of the house: a brass matrix on a chain, its red wax
    t = -58.0
    top, o = belt_pt(t, 0.030, -0.05), rad(belt_pt(t))
    wt = FIX(M.skirt_w(Vector((top.x, top.y, 0.02))))
    low = top - Z * 0.215 + o * 0.060
    pcs += U.chain_tube(top, low, Vector((0, 0, 0)), "seal_chain", L, wt, 0.018, 4)
    pcs.append(Piece("seal", L, "brass", "seal", wt, rows=G.lathe(low, -Z, [(0.020, -0.03), (0.036, 0.0), (0.030, 0.045), (0.050, 0.095), (0.092, 0.120), (0.096, 0.165)], 8), closed=True,
                     uvmode="norm", caps=(low + Z * 0.035, low - Z * 0.170), inside=low - Z * 0.1))
    # the dagger on the left hip, slanting forward
    t = -27.0
    h, o = belt_pt(t, 0.105, 0.02), rad(belt_pt(t))
    wt = FIX(M.skirt_w(Vector((h.x, h.y, 0.02))))
    ax = Vector((-0.10, -0.40, -0.91)).normalized()
    a0 = h + Vector((0.0, -0.13, 0.03))
    n = o.cross(ax).normalized()

    def blade(name, slot, style, prof, share=None):
        rows = [[a0 + ax * d + n * (math.cos(q) * w) + o * (math.sin(q) * th) for q in [2 * math.pi * i / 6 for i in range(6)]] for d, w, th in prof]
        return Piece(name, L, slot, style, wt, rows=rows, closed=True, uvmode="norm", caps=(a0 + ax * (prof[0][0] - 0.012), a0 + ax * (prof[-1][0] + 0.02)), inside=a0 + ax * (prof[0][0] + prof[-1][0]) / 2, share=share)
    pcs.append(blade("dagger_sheath", "leather", "sheath", [(0.0, 0.060, 0.034), (0.30, 0.050, 0.030), (0.56, 0.036, 0.024)]))
    pcs.append(blade("dagger_chape", "brass", "fitting", [(0.46, 0.047, 0.034), (0.56, 0.042, 0.032), (0.66, 0.018, 0.018)]))
    pcs.append(blade("dagger_locket", "brass", "fitting", [(-0.015, 0.068, 0.042), (0.075, 0.066, 0.040)]))
    pcs.append(blade("dagger_grip", "leather", "grip", [(-0.24, 0.026, 0.024), (-0.14, 0.034, 0.030), (-0.035, 0.028, 0.026)]))
    pcs.append(blade("dagger_pommel", "brass", "fitting", [(-0.315, 0.020, 0.018), (-0.275, 0.050, 0.036), (-0.235, 0.028, 0.024)]))
    pcs.append(blade("dagger_guard", "brass", "fitting", [(-0.050, 0.125, 0.026), (-0.015, 0.110, 0.030)]))
    # the small shield on the left forearm
    rows = []
    for zz, w in ((0.115, 0.02), (0.185, 0.115), (0.30, 0.185), (0.46, 0.205), (0.600, 0.205)):
        rows.append([Vector((1.262 - 0.90 * (s * w) ** 2 + 0.020 * (1 - abs(s)), -0.01 + s * w, zz + 0.030 * (1 - abs(s)) * (zz > 0.55))) for s in (-1, -0.5, 0, 0.5, 1)])
    pcs.append(Piece("shield", L, "steel", "shield", "LeftLowerArm", rows=rows, closed=False, inside=Vector((0.9, 0, 0.4)), double=lined(0.030, 0.3)))
    # the chain over the breast, from clasp to clasp
    bvh = K.grid_bvh(plates)
    for k, (dip, r) in enumerate(((0.34, 0.019),)):
        a = KW.inv(seam(1.0, 0.05, -0.05))
        path = []
        for i in range(11):
            s = 2 * i / 10 - 1
            x, z = s * a.x, a.z - 0.02 - dip * (1 - s * s) ** 0.85
            y = C_.front_hit(bvh, x, z, r * 1.1).y
            path.append(Vector((x, y if abs(s) < 0.99 else min(y, a.y), z)))
        pcs.append(tube(path, r, 4, f"breast_chain_{k}", L, "brass", "chainlinks", "UpperTorso", share="breast_chain"))
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# L8 the diadem


# how far the band lies from the head's axis, by the angle from the brow: on the hair of every style, the ends curled into it
DIADEM_AZ, DIADEM_R = [0, 15, 30, 45, 60, 75, 90, 101, 112], [0.525, 0.550, 0.585, 0.600, 0.605, 0.600, 0.585, 0.530, 0.440]


def diadem():
    """A forged band over the brow with seven petals, the tallest in the middle; its ends go into the hair over the ears."""
    L, pcs = "L8_Diadem", []

    def at(az, up, out):
        a = math.radians(az)
        g = interp(abs(az), DIADEM_AZ, DIADEM_R) + out
        x, y = math.sin(a) * g, -math.cos(a) * g
        return Vector((x, y, 2.865 + 0.022 * math.cos(a) + up))
    rows = [[at(az, up, o) for az in np.linspace(-112, 112, 17)] for up, o in ((-0.048, 0.0), (-0.030, 0.018), (0.030, 0.018), (0.044, -0.045))]  # the top lip leans onto the hair: no light behind the band
    pcs.append(Piece("diadem_band", L, "steel", "diadem_band", "Head", rows=rows, closed=False, inside=Vector((0, 0, 2.86)), double=lined(0.020, rim=True)))
    for k, (az, h, w) in enumerate(((0, 0.330, 0.098), (24, 0.235, 0.082), (45, 0.175, 0.074), (65, 0.125, 0.064))):
        for s in ((1,) if k == 0 else (1, -1)):
            c = at(s * az, 0.030, 0.012)
            d = rad(c)
            tau = Z.cross(d)
            rows = []
            for hh, m in ((0.0, 0.62), (0.30, 1.0), (0.66, 0.72), (1.0, 0.04)):
                rows.append([c + Z * (h * hh) + d * (0.10 * h * hh ** 2 + 0.016 * (q == 0)) + tau * (q * w * m) for q in ((-1, 0, 1) if s > 0 else (1, 0, -1))])
            pcs.append(Piece(f"diadem_petal_{k}{'L' if s > 0 else 'R'}", L, "steel", "diadem_petal", "Head", rows=rows, closed=False, inside=Vector((0, 0, 2.9)), share="diadem_petal",
                             double=lined(0.018, 0.4, rim=False, style="diadem_petal")))
    c = at(0, 0.020, 0.030)
    pcs.append(Piece("diadem_stone", L, "glass", "stone", "Head", rows=G.lathe(c, -Y, [(0.056, -0.02), (0.058, 0.012), (0.034, 0.034)], 6, phase=30), closed=True, uvmode="norm", caps=(None, c - Y * 0.040), inside=c))
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# styles


def styles():
    cap = U.lay_highlight_cap(0.86)
    main = main_override or WINE
    st = {}

    def fe(seed, layers=(), **kw):
        return dict(dict(kind="steel", col=T.IRON, seed=seed, layers=list(layers)), **kw)
    gr = C_.lay_grooves
    st["steel_in"] = fe(2, col="#25282E", rim=0.0, scratches=3, rub=0.1)
    st["steel_plain"] = fe(3, rim=0.0, scratches=6)
    st["breast"] = fe(4, [T.rib(0.040, 0.20), T.etched(T.side(-1, 0.105, 0.05, 0.98), seed=3), T.etched(T.side(1, 0.105, 0.05, 0.98), seed=4), gr((-0.62, -0.50, 0.50, 0.62), 0.12, 0.62),
                          T.lay_tower(1.045, 0.270, T.BRASS_L, "#14161A", "#1A1510", thread=False, halo="#101216", relief=0.5)], density=1.25, rim=0.032, rim_col=T.IRON_L)
    st["plackart"] = fe(6, [T.rib(0.034, 0.30, T.BRASS), T.etched(T.low(0.090), 0.044, 0.032, 0.075, seed=7), gr((-0.78, -0.56, -0.34, 0.34, 0.56, 0.78), 0.20, 0.86)], density=1.2, rim=0.030, rim_col=T.BRASS)
    st["back"] = fe(8, [T.rib(0.036, 0.25), gr((-0.6, -0.3, 0.3, 0.6), 0.1, 0.9)], density=0.55)
    st["fauld"] = fe(10, [T.etched(T.low(0.085), 0.036, 0.027, 0.066, seed=11)], rim=0.024, density=0.95, rim_col=T.IRON_L)
    st["gorget"] = fe(12, [T.rivets(T.low(0.055), 0.15, 0.016, seed=12)], rim=0.022, rim_col=T.BRASS)
    for k in range(3):
        st[f"pauldron_{k}"] = fe(14 + k, [T.rib(0.034, 0.30), T.etched(T.low(0.092), 0.044, 0.033, 0.078, seed=15 + k)]
                                 + ([T.veins(4, 0.008, 0.5)] if k == 2 else []), rims="low", rim=0.032, density=1.12, rim_col=T.BRASS)
    leaf = [T.rib(0.030, 0.42, T.BRASS_L), T.veins(5, 0.009, 0.55), T.etched(T.side(-1, 0.066, 0.03, 0.80), 0.030, 0.024, 0.062, seed=21), T.etched(T.side(1, 0.066, 0.03, 0.80), 0.030, 0.024, 0.062, seed=22)]
    st["petal"] = fe(20, leaf, col="#8A929E", rim=0.042, density=1.7, rim_col="#D9B262", scratches=16)
    st["petal_in"] = fe(24, [T.rib(0.026, 0.35), T.veins(5, 0.009, 0.5)], col="#767D88", rim=0.032, rim_col="#C2C8CE")
    st["petal_small"] = fe(25, [T.rib(0.024, 0.40, T.BRASS_L), T.veins(3, 0.009, 0.5)], col="#8A929E", rim=0.034, density=1.2, rim_col="#D9B262")
    st["tasset"] = fe(26, [T.rib(0.030, 0.36, T.BRASS), T.veins(4, 0.009, 0.5), T.etched(T.side(-1, 0.066, 0.10, 0.96), 0.030, 0.024, 0.062, seed=27), T.etched(T.side(1, 0.066, 0.10, 0.96), 0.030, 0.024, 0.062, seed=28),
                           T.rivets(T.top(0.045), 0.10, 0.016, seed=26)], rim=0.026, density=1.25, rim_col=T.IRON_L)
    st["splint"] = fe(30, [T.rib(0.020, 0.30), T.rivets(T.middle(0.18, 0.99), 0.30, 0.017, seed=30)], rim=0.014, density=1.0)
    st["cuisse"] = fe(32, [T.rib(0.030, 0.26), gr((-0.6, 0.6), 0.1, 0.9)], rim=0.024, density=0.75)
    st["vambrace"] = fe(34, [gr((-0.5, -0.12, 0.12, 0.5), 0.2, 0.86), T.etched(T.top(0.080), 0.036, 0.027, 0.066, seed=35)], rim=0.024, rim_col=T.BRASS)
    st["cop"] = fe(36, [gr([k / 6 for k in range(-5, 7)], 0.10, 0.95, 0.012, 0.22)], rim=0.020)
    st["handplate"] = fe(38, [T.rivets(T.low(0.05), 0.075, 0.014, seed=38)], rim=0.018)
    st["greave"] = fe(40, [T.rib(0.030, 0.28), gr((-0.62, -0.38, 0.38, 0.62), 0.12, 0.9), T.etched(T.top(0.085), 0.038, 0.028, 0.070, seed=41)], rim=0.026, rim_col=T.IRON_L)
    st["sabaton"] = fe(42, [T.rivets(T.low(0.055), 0.12, 0.015, seed=42)], rims="low", rim=0.028)
    st["shield"] = fe(44, [T.lay_tower(0.300, 0.34, T.BRASS_L, "#191A1E", "#15161A", thread=False, halo="#1A0B10", relief=0.6, crown_col=T.BRASS_L), T.rivets(T.side(1, 0.050), 0.12, 0.014, seed=44), T.rivets(T.side(-1, 0.050), 0.12, 0.014, seed=45)],
                      col="#4B1822", rim=0.034, density=1.7, rim_col=T.IRON_L)
    st["diadem_band"] = fe(46, [T.etched(lambda cv: [(q, cv.H * 0.37) for q in np.linspace(-cv.W / 2, cv.W / 2, 60)], 0.028, 0.022, 0.060, seed=47)], rim=0.014, density=1.4, rim_col=T.BRASS_L, col="#666D78")
    st["diadem_petal"] = fe(48, [T.rib(0.022, 0.42, T.BRASS_L), T.veins(3, 0.007, 0.5)], rim=0.016, density=1.9, rim_col="#C2C8CE", col="#6E757F")
    st["cape_hem"] = fe(50, [T.etched(lambda cv: [(q, cv.H * 0.5) for q in np.linspace(-cv.W / 2, cv.W / 2, 120)], 0.046, 0.036, 0.085, seed=51), lay_links(0.21)], rims="all", rim=0.022, density=0.95, rim_col=T.IRON_L)
    st["cape_edge"] = fe(52, [lay_links(0.0, 0.24)], rim=0.016, density=0.85, rim_col=T.IRON_L)
    # brass
    br = dict(kind="brass", col=T.BRASS, patina=0.30)
    st["collar_band"] = dict(br, density=1.2, layers=[T.etched(lambda cv: [(q, cv.H * 0.5) for q in np.linspace(-cv.W / 2, cv.W / 2, 90)], 0.032, 0.026, 0.070, T.BRASS_L, T.BRASS_L, 61)])
    face = C_.cells
    st["clasp"] = dict(br, density=1.6, layers=[face(lambda d, x, y, r: T.draw_tower(d, x, y, r * 1.15, (40, 27, 14), None, None, 1))])
    st["buckle"] = dict(br, density=1.7, layers=[face(lambda d, x, y, r: (d.rectangle((x - r * 0.88, y - r * 0.52, x + r * 0.88, y + r * 0.52), outline=(44, 30, 14), width=max(2, int(r * 0.07))),
                                                                       T.draw_tower(d, x, y + r * 0.02, r * 0.92, (52, 35, 16), None, (222, 190, 126), max(1, int(r * 0.04)))))])
    st["key"] = dict(br, col="#B8954F", patina=0.2, density=1.2, layers=[lambda cv: cv.mul(1 + 0.25 * noise(cv, 0.03, 5))])
    st["seal"] = dict(br, density=1.6, layers=[lambda cv: wax(cv)])
    st["fitting"] = dict(br, density=1.4)
    st["chainlinks"] = dict(br, density=0.8, layers=[U.engrave_links()])
    st["stone"] = dict(br, density=1.6, layers=[M.lay_garnet])
    # cloth
    vel = dict(col=main, weave=0.0, slub=0.0, mottle=0.08, relief=0.5, ridge=1.0, edge_light=0.05)
    st["cape"] = dict(vel, fold_amount=0.46, density=1.30, layers=[
        M.lay_velvet(0, 0, 0.05, 21), M.lay_smooth, U.lay_linen_folds(0.22, 0.07), U.lay_creases(6, 0.3, 43, 0.08), M.lay_depth(0.10, 0.35),
        T.lay_diaper(0.150, 0.46, 0.44, 0.24, (0.0, TOWER[0], 0.62, 0.90)), W.lay_road_dust(0.34, 0.22, 45, "#6E6058"),
        M.lay_vine(M.hem_path(0.305, -0.93, 0.93), 0.080, 0.130, T.BRASS, T.BRASS_D, seed=15, wear=0.20),
        M.lay_cords([[(-1, 0.106), (1, 0.106)], [(-1, 0.062), (1, 0.062)]], 0.0125, T.BRASS),
        T.lay_tower(TOWER[0], TOWER[1], "#646469", "#16070C", T.BRASS, halo="#1E070E", lw=0.018, crown_col="#A98444"), M.lay_sheen(None, 0.14), W.lay_edge_wear("#8A6B6E", 0.012, 0.18, 47), cap])
    st["cape_lining"] = dict(col="#3A2A30", weave=0.0, mottle=0.08, fold_amount=0.44, ridge=0.45, edge_light=0.0, layers=[M.lay_silk(0.12, 7), M.lay_depth(-0.1, 0.4), W.lay_road_dust(0.4, 0.30, 53, "#6E6058"), cap])
    st["gambeson"] = dict(vel, fold_amount=0.26, density=1.05, layers=[T.lay_quilt(0.120, 0.34), M.lay_velvet(0, 0, 0.12, 31), cap])
    # leather
    lea = dict(kind="leather", col=T.LEATHER)
    st["skirt"] = dict(lea, density=0.95, layers=[lay_gores(), U.lay_scuffs(0.24, 65, "#7A5C50"), U.lay_creases(7, 0.5, 66, 0.16), W.lay_road_dust(0.40, 0.25, 45, "#6E6058"), Q.lay_edge(main, 0.040, 0.95, edges=True, stitch=T.BRASS)])
    st["skirt_lining"] = dict(col="#2A1A1C", weave=0.05, mottle=0.1, fold_amount=0.25, edge_light=0.0)
    st["belt"] = dict(lea, col="#33221E", density=1.1, layers=[U.lay_scuffs(0.2, 67), Q.lay_stitches(T.BRASS, 0.026), T.rivets(lambda cv: [(q, cv.H * 0.5) for q in np.linspace(-cv.W / 2, cv.W / 2, 60)], 0.17, 0.022, seed=68)])
    st["strap"] = dict(lea, density=0.9, layers=[Q.lay_stitches(T.BRASS, 0.016)])
    st["sheath"] = dict(lea, col="#4A1A24", density=1.3, layers=[U.lay_scuffs(0.2, 69)])
    st["grip"] = dict(lea, col="#241A18", density=1.3, layers=[lambda cv: cv.mul(0.75 + 0.5 * (np.sin((cv.V * 9 + cv.U) * 2 * math.pi) > 0))])
    st["glove"] = dict(lea, col="#3A2A26", density=0.8, layers=[U.lay_scuffs(0.2, 72), U.lay_creases(8, 0.5, 73, 0.18)])
    st["boot"] = dict(lea, col="#2E211E", density=0.8, layers=[U.lay_scuffs(0.22, 74), W.lay_road_dust(0.4, 0.2, 75, "#6E6058")])
    # mail
    st["mail"] = dict(T.mail(), density=0.55)
    st["chausses"] = dict(T.mail("#71777F"), density=0.75, layers=[T.lay_mail_grime])
    st["seat"] = dict(T.mail("#5A6068"), density=0.4)
    for v in st.values():
        v.setdefault("layers", [])
    return st


TOWER = [1.92, 1.50]  # the arms on the cape: the middle's height over the hem, the full height (studs)


def wax(cv):
    m = np.clip((cv.V - 0.80) / 0.02, 0, 1)
    cv.img = cv.img * (1 - m[..., None]) + P.hexf("#8A2A26")[None, None, :] * m[..., None]


def lay_links(step=0.21, up=0.0):
    """The band is forged of single plates: a dark joint and a rivet between two of them."""
    def f(cv):
        s, p = (cv.sv, up) if up else (cv.su, step)
        q = s / p + 0.5
        d = np.abs(q - np.round(q)) * p
        cv.mul((1 - 0.75 * np.exp(-(d / 0.010) ** 2)) * (1 + 0.25 * np.exp(-((d - 0.022) / 0.008) ** 2)))
        cv.hgt = cv.hgt - 0.6 * np.exp(-(d / 0.010) ** 2)
    return f


def lay_gores():
    """The panels of the skirt: a dark overlapped seam with a bright worn lip, two rows of stitches."""
    def f(cv):
        s = np.clip((cv.su + cv.half) / np.maximum(1e-3, 2 * cv.half), 0, 1) * PANELS
        d = (s - np.round(s)) * 2 * cv.half / PANELS
        inner = (np.round(s) > 0) & (np.round(s) < PANELS)
        cv.mul(1 - 0.60 * np.exp(-(d / 0.012) ** 2) * inner + 0.45 * np.exp(-((d - 0.026) / 0.010) ** 2) * inner)
        st = (np.abs(np.abs(d) - 0.052) < 0.005) & (np.sin(cv.sv * 2 * math.pi / 0.045) > -0.1) & inner
        Q.mix(cv, st * 0.7, "#9A8468", False)
        cv.hgt = cv.hgt - 0.6 * np.exp(-(d / 0.012) ** 2) * inner
    return f


# ---------------------------------------------------------------------------------------------------------------
# outfit


def outfit(body):
    K.CFG["glow"], K.CFG["neon"] = [], []
    un, pl = under(body), cuirass(body)
    pd = pauldron(1.0) + pauldron(-1.0)
    sk = skirt()
    fit(body, sk, ("LowerTorso", "LeftUpperLeg", "LeftLowerLeg"), rad, 0.24, 0.030)
    back = lambda q: Vector((q.x * 0.35, 1.0, 0)).normalized() if q.y > 0.1 else rad(q)  # noqa: E731
    fit(body, sk, ("LeftLowerLeg",), back, 0.46, 0.14, ("run", "run2"))
    left = [sk] + splints(sk) + tassets()
    for p in left[1:]:
        if p.name.startswith("tasset"):
            fit(body, p, ("LowerTorso", "LeftUpperLeg"), rad, 0.16, 0.02, ("rest", "walk", "run", "run2"))
    skirts = left + [M.mirror(p) for p in left]
    lb = limbs(body)
    al = {p.name: p for p in un + pl + pd + lb}
    cp = cape(body, [al["back"], al["gorget_0"], al["gorget_1"]] + [p for p in pd])
    fr = K.pose_frames(body, (), ("rest", "walk", "run", "run2"))
    for sd, sx in (("Left", 1.0), ("Right", -1.0)):
        for nm, c, kw in (("mail_sleeve_", Vector((0.85, 0, 1.25)), dict(margin=0.05, reach=0.24)), ("vambrace_", Vector((0.80, -0.15, 0.40)), dict(margin=0.175, reach=0.50, z_min=-0.6)),
                          ("glove_", Vector((0.80, -0.15, 0.0)), dict(margin=0.080, reach=0.40, z_min=-0.9))):
            p = al[nm + sd]
            if not callable(p.weights):
                p.weights = FIX({p.weights: 1.0})
            print("  cape off", p.name, Q.clear_sleeve(cp, p, fr, sx, cape_w, c, **kw))
    cp.measure()
    pcs = un + pl + pd + skirts + [cp] + cape_trim(cp) + collar() + lb + ornaments([al["breast"], al["plackart"], al["gorget_0"], al["gorget_1"]]) + diadem()
    for p in pcs:
        p.measure()
        if p.double and callable(p.weights) and not p.double.get("rim_only"):
            p.weights = Q.shell_weights(p)
    return pcs


TITLES = {"v1a": "Zelazna Pani v1a - pelny wachlarz stalowych platkow dookola karku",
          "v1b": "Zelazna Pani v1b - kolnierz jak brama: dwa skrzydla platkow, niski srodek na wlosy",
          "v3": "Zelazna Pani v3 - szersza brama kolnierza, talia, diadem na wlosach, haftowana wieza pod korona"}
LAYER_NAMES = {
    "L1_Spod": "pikowane rekawy z welwetu (barwione), kolczuga pod pachami, kolcze nogawice",
    "L2_Plyta": "obojczyk, dopasowany napiersnik z plakartem, plecy, folgi na biodrach, naramienniki z trzech lisci",
    "L3_Spodnica": "skorzana spodnica bojowa do kolan ze stalowymi szynami, rozcieta z przodu, taszki-platki",
    "L4_Peleryna": "welwetowa peleryna z herbem wiezy i kuta lamowka (kosci Cape1..Cape3)",
    "L5_Kolnierz": "kolnierz z kutych platkow, mosiezna opaska, dwie klamry (sztywny, UpperTorso)",
    "L6_Nogi": "nabiodrki, nakolanki, nagolenice, trzewiki, karwasze, rekawice",
    "L7_Ozdoby": "pas, pek kluczy twierdzy, pieczec rodowa, sztylet, tarczka na lewym karwaszu, lancuch na piersi",
    "L8_Diadem": "kuty diadem z siedmiu platkow z granatem (sztywny, Head)"}


# ---------------------------------------------------------------------------------------------------------------
# build

SEWN = [set(q.split("+")) for q in (
    "breast+plackart breast+back breast+gorget breast+mail plackart+belt breast+belt back+belt back+mail back+gorget fauld+belt fauld+tasset fauld+skirt fauld+splint mail+plackart mail+fauld cuisse+fauld hose+skirt belt+mail mail+skirt fauld+breast fauld+plackart fauld+back skirt+belt "
    "skirt+tasset skirt+splint mail+pauldron pauldron+breast pauldron+back pauldron+gorget mail+hose hose+cuisse hose+greave hose+poleyn greave+boot greave+sabaton boot+sabaton greave+poleyn poleyn+cuisse vambrace+mail vambrace+glove "
    "glove+handplate vambrace+couter mail+couter collar+petal cape+collar cape+petal collar+pauldron shield+vambrace diadem+diadem collar+breast collar+gorget hose+boot mail+gorget handplate+vambrace").split()]
SKIP = ("key", "seal", "buckle", "dagger", "clasp")


def check_layers(body, objs):
    out = {}
    for pose in ("rest", "walk", "run"):
        K.set_pose(body, pose)
        dg = bpy.context.evaluated_depsgraph_get()
        trees = {}
        for ob in objs:
            ev = ob.evaluated_get(dg)
            me = ev.to_mesh()
            vs = [ev.matrix_world @ v.co for v in me.vertices]
            polys = [tuple(p.vertices) for p in me.polygons]
            for name, a, b in (r.split(",") for r in ob["piece_ranges"].split(";")):
                if not name.startswith(SKIP):
                    trees[name] = BVHTree.FromPolygons(vs, [f for f in polys if int(a) <= f[0] < int(b)])
            ev.to_mesh_clear()
        names = sorted(trees)
        for i, a in enumerate(names):
            for b in names[i + 1:]:
                fa, fb = a.split("_")[0], b.split("_")[0]
                if fa == fb or {fa, fb} in SEWN:
                    continue
                n = len(trees[a].overlap(trees[b]))
                if n:
                    out[f"{pose}:{a}x{b}"] = n
    K.set_pose(body, "rest")
    print("  LAYERS", sum(out.values()), dict(sorted(out.items(), key=lambda kv: -kv[1])[:30]))
    return out


def paint(pcs, density, mask=True):
    global main_override
    albedo, height = K.paint_atlas(pcs, styles(), density)
    if not mask:
        return albedo, height, None
    res = []
    for c in ("#3A3A3A", "#666666"):
        main_override = c
        res.append(K.paint_atlas(pcs, styles(), density)[0].mean(axis=2))
    main_override = None
    return albedo, height, np.clip((res[1] / np.maximum(res[0], 0.02) - 1.0) / (0x66 / 0x3A - 1.0), 0, 1)


def quick_shots(body, path, names, res=(480, 640)):
    cam = K.setup_scene(res, 14)
    ims = []
    for nm in names:
        pose, yaw, cz, scale, pitch = M.SHOTS[nm]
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


def build(variant, templates, out, a):
    global VARIANT
    VARIANT = variant
    G.ROW_UNIFORM = True
    lclib.clear()
    os.makedirs(out, exist_ok=True)
    body = cialo_b.build(templates)
    ZK.add_cape_bones(body, CAPE_CHAIN)
    ZK.CAPE_SWING.clear()
    ZK.CAPE_SWING.update(CAPE_SWING)
    K.set_pose = M.set_pose
    pcs = outfit(body)
    K.CFG.update({"bg": "#15161A", "shadow_prefixes": ("breast_chain", "key", "seal", "buckle", "dagger", "clasp"), "shadow_rims": (),
                  "receivers": ("L2_Plyta", "L3_Spodnica"), "title_roblox": f"Zelazna Pani {variant} - tylko mapy Roblox (kolor, normal, MR)"})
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
    albedo, height, mask = paint(pcs, density, not quick)

    def save(arr, name, mode="RGB"):
        path = os.path.join(out, f"{variant}_{name}")
        Image.fromarray((np.clip(arr, 0, 1) * 255).astype(np.uint8), mode).save(path)
        return path
    if mask is not None:
        save(mask, "maska.png", "L")
    atlas_img = K.to_image("zp_albedo", albedo)
    ao_img = bpy.data.images.new("zp_ao", ATLAS, ATLAS, alpha=False, float_buffer=False)
    ao_img.colorspace_settings.name = "Non-Color"
    layers = {}
    for p in pcs:
        layers.setdefault(p.layer, []).append(p)
    nrm_img = bpy.data.images.load(save(K.normal_map(height), "normal.png"))
    nrm_img.colorspace_settings.name = "Non-Color"
    em_img = bpy.data.images.new("zp_em", 8, 8, alpha=False)
    mr_img = bpy.data.images.new("zp_mr", K.PROP_SIZE, K.PROP_SIZE, alpha=False)
    mats = K.make_layer_materials(sorted(layers), atlas_img, mr_img, em_img, ao_img, nrm_img)
    objs, tris = [], {}
    for lname in sorted(layers):
        mats[lname].name = "ZelaznaPani_" + lname
        ob, t = G.make_object(lname, layers[lname], ATLAS, K.SLOTS, [mats[lname]], body.arm)
        objs.append(ob)
        tris[lname] = t
    total = sum(tris.values())
    print(f"[{variant}] triangles {tris}  total {total}")
    ix = {s: k for k, s in enumerate(K.SLOTS)}
    fam = {}
    for p in pcs:
        k = p.name.replace("_Left", "").replace("_Right", "").rstrip("0123456789LRM_")
        fam[k] = fam.get(k, 0) + sum(len(f) - 2 for f in G.build_piece(p, ATLAS, ix)[1])
    print("   families", sorted(fam.items(), key=lambda q: -q[1]))
    mr, _ = K.property_maps(pcs, objs)
    mr2 = bpy.data.images.load(save(mr, "mr.png"))
    mr2.colorspace_settings.name = "Non-Color"
    clip = {} if quick and not a.layers else K.check_clipping(body, objs)
    K.bake_ao(objs, ao_img, 4 if quick else 12 if a.fast else 32)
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
                shade[sl] = 0.72 + 0.28 * sb[sl] ** 0.8
            elif p.share:
                shade[sl] = 1.0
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
        bpy.ops.export_scene.gltf(filepath=os.path.join(out, f"{variant}_zelazna_pani.glb"), export_format="GLB", use_selection=True, export_animations=False)
    # everything from here on is seen on the woman's figure
    KW.to_woman(body, objs)
    clip_k = {} if quick and not a.layers else K.check_clipping(body, objs)
    cuts = {} if quick and not a.layers else check_layers(body, objs)
    show = lambda c: {f"{k[0]}:{k[1]}>{k[2]}": v for k, v in sorted(c.items(), key=lambda q: -q[1])}  # noqa: E731
    print("  CLIP B", show(clip), "\n  CLIP K", show(clip_k))
    rects = {r_ for p in pcs for r_ in (p.rect, p.rect_in if p.double else None) if r_ is not None}
    if not quick:
        result = {"tris": tris, "total": total, "density": density, "clip": show(clip), "clip_k": show(clip_k), "cuts": cuts, "widths": K.silhouette_widths(objs),
                  "use": round(sum(r_[2] * r_[3] for r_ in rects) / float(ATLAS * ATLAS), 3)}
        with open(os.path.join(out, f"{variant}_pomiary.json"), "w", encoding="utf-8") as fh:
            json.dump(measurements(variant, result), fh, ensure_ascii=False, indent=2)
    if a.no_render:
        return
    scena = KW.glowa()[0]
    KW.skin_colour()
    who = KW.head(body, "face_k_vera", a.hair, "#5A2E1E", brows="brows_k2")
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
        K.sheet_render(body, out, f"{variant}_widoki.png", TITLES.get(variant, TITLES["v3"]))
    K.setup_scene((340, 500), 28)
    if on("zblizenie"):
        ims = []
        for yaw, tgt in ((28.0, Vector((0.0, -0.1, 1.45))), (155.0, Vector((0.0, 0.2, 1.40)))):
            K.closeup_render(out, "_c.png", yaw, tgt, 7.6)
            ims.append(Image.open(os.path.join(out, "_c.png")).convert("RGB"))
            os.remove(os.path.join(out, "_c.png"))
        sheet = Image.new("RGB", (1800, 1000))
        for i, im in enumerate(ims):
            sheet.paste(im, (900 * i, 0))
        sheet.save(os.path.join(out, f"{variant}_zblizenie.png"))
    if on("kamera"):
        K.player_render(body, out, f"{variant}_kamera_gracza.png", 165.0, "kamera gracza: zza plecow, 35 st., 35 studow, chod")
    if a.brief:
        return
    if on("kamera"):
        K.player_render(body, out, f"{variant}_kamera_przod.png", -30.0, "kamera gracza: z przodu, 35 st., 35 studow, chod")
    if on("suwaki"):
        Q.strip_lights()
        Q.sliders_render(body, objs, out, f"{variant}_suwaki.png")
    if on("wlosy"):
        Q.strip_lights()
        hair_board(body, objs, who, os.path.join(out, f"{variant}_wlosy.png"))
    if a.lord and on("para"):
        Q.strip_lights()
        pair(body, objs, who, a.lord, os.path.join(out, f"{variant}_para.png"))
    if on("mapy"):
        Q.strip_lights()
        K.roblox_render(body, out, mats, f"{variant}_roblox_mapy.png")
    _ = scena


HAIRS = (("hair_k_bob", "bob", "#2A2226"), ("hair_k_crown", "warkocz-korona", "#C49A5A"), ("hair_k_halfup", "półupięcie", "#3A2A26"), ("hair_k_highpony", "wysoka kitka", "#A8502C"),
         ("hair_k_chignon", "kok niski", "#4A3024"), ("hair_k_lowpony", "niska kitka", "#8A5A34"), ("hair_k_fringe", "grzywka", "#2A2226"), ("hair_k_pixie", "krótkie", "#C49A5A"),
         ("hair_k_curls", "loki", "#5A2E1E"), ("hair_k_sidebraid", "warkocz z boku", "#A8502C"), ("hair_k_twinbraids", "dwa warkocze", "#4A3024"), ("hair_k_waves", "fale", "#6E3E2C"))


def hair_board(body, objs, who, path):
    """The women's hairstyles from behind and from the side, what of them cuts the collar and the cape; a two-handed sword on the back."""
    for ob in who["hair"]:
        ob.hide_render = True
    cam = K.setup_scene((300, 400), 24)
    cam.data.ortho_scale = 4.2
    f = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 15)
    sheet = Image.new("RGB", (300 * 6, 400 * 5 + 30), (34, 38, 48))
    d = ImageDraw.Draw(sheet)
    d.text((10, 6), "Żelazna Pani: fryzury kobiece z gry; dolny rząd: miecz dwuręczny 4,6 studa na plecach", font=f, fill=(230, 226, 214))
    trees = {}
    dg = bpy.context.evaluated_depsgraph_get()
    for ob in objs:
        ev = ob.evaluated_get(dg)
        me = ev.to_mesh()
        vs = [ev.matrix_world @ v.co for v in me.vertices]
        polys = [tuple(p.vertices) for p in me.polygons]
        for name, a, b in (r.split(",") for r in ob["piece_ranges"].split(";")):
            fam = name.split("_")[0]
            if fam in ("petal", "cape", "collar", "diadem", "pauldron", "gorget"):
                trees[name] = BVHTree.FromPolygons(vs, [f_ for f_ in polys if int(a) <= f_[0] < int(b)])
        ev.to_mesh_clear()
    sword = None
    for i, (hid, lab, col) in enumerate(HAIRS):
        hs = KW.put_hair(hid, col)
        bpy.context.view_layer.update()
        n = {}
        for ob in hs:
            vs = [ob.matrix_world @ v.co for v in ob.data.vertices]
            t = BVHTree.FromPolygons(vs, [tuple(p.vertices) for p in ob.data.polygons])
            for nm, tr in trees.items():
                k = len({x for x, _ in t.overlap(tr)})
                if k:
                    n[nm.split("_")[0]] = n.get(nm.split("_")[0], 0) + k
        print("  HAIR", hid, n or "none")
        for j, (yaw, pitch) in enumerate(((180, 0.30), (128, 0.18), (165, 0.45))):
            if j == 2 and i > 5:
                continue
            at = (300 * (i % 6), 30 + 400 * (4 if j == 2 else 2 * (i // 6) + j))
            if j == 2 and sword is None:
                sword = greatsword()
            for ob in sword or []:
                ob.hide_render = j != 2
            y = math.radians(yaw)
            v = Vector((math.sin(y), -math.cos(y), pitch)).normalized()
            cam.location = Vector((0, 0.1, 1.55 if j < 2 else 0.9)) + v * 12
            cam.data.ortho_scale = 4.2 if j < 2 else 6.0
            cam.rotation_euler = (-v).to_track_quat("-Z", "Y").to_euler()
            sheet.paste(K.render_to(path + ".t.png"), at)
            d.text((at[0] + 8, at[1] + 6), lab, font=f, fill=(20, 22, 28))
        for ob in hs:
            bpy.data.objects.remove(ob, do_unlink=True)
    for ob in sword or []:
        bpy.data.objects.remove(ob, do_unlink=True)
    for ob in who["hair"]:
        ob.hide_render = False
    sheet.save(path)


def greatsword():
    """A stand-in of the game's size, across the cape."""
    c, d = Vector((0.0, 1.10, 0.80)), Vector((-0.55, 0.0, 0.83)).normalized()
    obs = []
    for nm, a, b, w, th, col, me_ in (("blade", -2.4, 1.0, 0.17, 0.03, (0.42, 0.45, 0.5), 0.8), ("guard", 1.0, 1.10, 0.48, 0.07, (0.25, 0.17, 0.06), 0.7), ("grip", 1.10, 1.95, 0.06, 0.06, (0.05, 0.03, 0.02), 0.0),
                                      ("pommel", 1.95, 2.12, 0.11, 0.10, (0.25, 0.17, 0.06), 0.7)):
        s = d.cross(Y).normalized()
        vs = [c + d * t + s * (x * w) + Y * (y * th) for t in (a, b) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        me = bpy.data.meshes.new("sword_" + nm)
        me.from_pydata(vs, [], [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)])
        m = bpy.data.materials.new("sword_" + nm)
        m.use_nodes = True
        b_ = m.node_tree.nodes["Principled BSDF"]
        b_.inputs["Base Color"].default_value = (*col, 1)
        b_.inputs["Metallic"].default_value, b_.inputs["Roughness"].default_value = me_, 0.4
        me.materials.append(m)
        obs.append(lclib.link(bpy.data.objects.new("sword_" + nm, me)))
    return obs


def pair(body, objs, who, lord, path):
    """She and the man in the Iron Lord, front and back, at rest."""
    old = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=lord)
    new = [o for o in bpy.data.objects if o not in old]
    for ob in new:
        if ob.name.startswith("Icosphere"):
            ob.hide_render = True
    scena, twarze, _, rz = KW.glowa()
    s = rz.Sculpt(twarze.FACES["face_stern"][0])
    obs = list(scena.head(s, twarze.FACES["face_stern"][1], "#C68F63", "#4F6F8F").values()) + [scena.brows(s, "brows_2", "#2A2226")]
    for ob in obs:
        ob.matrix_world = Matrix.Translation(Vector((0, 0, scena.HEAD_AT))) @ Matrix.Rotation(math.pi, 4, "Z")
    bpy.context.view_layer.update()
    tops = [o for o in new if o.parent is None] + obs
    base = [(o, o.matrix_world.copy()) for o in tops]
    cam = K.setup_scene((900, 760), 32)
    cam.data.ortho_scale = 7.4
    sheet = Image.new("RGB", (1800, 760))
    for i, (yaw, x) in enumerate(((0, -2.35), (180, 2.35))):
        for o, m in base:
            o.matrix_world = Matrix.Translation(Vector((x, 0, 0))) @ m
        bpy.context.view_layer.update()
        y = math.radians(yaw)
        d = Vector((math.sin(y), -math.cos(y), 0.18)).normalized()
        cam.location = Vector((x / 2, 0, 0.75)) + d * 14
        cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
        sheet.paste(K.render_to(path + ".t.png"), (900 * i, 0))
    sheet.save(path)
    for ob in new + obs:
        bpy.data.objects.remove(ob, do_unlink=True)


def measurements(variant, r):
    def by(c):
        return {pose: sum(v for k, v in c.items() if k.startswith(pose + ":")) for pose in ("rest", "walk", "run")}
    return {
        "rzecz": "postac.zelazna_pani", "wersja": variant, "cialo": "modelowane na postac.cialo_b v3, ogladane na cialo_k (k3)",
        "trojkaty_warstwy": r["tris"], "trojkaty_razem": r["total"], "limity": {"stroj": 11700, "warstwa": 4000},
        "w_limicie": r["total"] <= 11700 and max(r["tris"].values()) <= 4000, "warstwy": LAYER_NAMES,
        "materialy": {"welwet zakrzeplego wina (barwiony)": WINE, "czerniona stal": T.IRON, "stary mosiadz": T.BRASS, "skora": T.LEATHER, "kolczuga": "#71777F", "jedwabna podszewka": "#3A2A30"},
        "akcesoria": ["diadem z granatem", "pek trzech kluczy", "pieczec rodowa na lancuchu", "sztylet", "tarczka na karwaszu", "klamra pasa z wieza", "dwie klamry kolnierza", "podwojny lancuch na piersi"],
        "neon": "brak", "pointlight": "brak", "kosci_peleryny": [b[0] for b in CAPE_CHAIN],
        "tekstury": {"atlas": 1024, "normal": 1024, "mr": 512, "maska": 1024, "wykorzystanie_atlasu": r["use"]},
        "gestosc_px_na_stud": round(r["density"], 1), "szerokosci_studs_kobieta": r["widths"],
        "przebicia": {"metoda": "wierzcholki stroju w ciele glebiej niz 0.012; spoczynek, chod, bieg", "cialo_b": {**by(r["clip"]), "elementy": r["clip"]}, "kobieta_k3": {**by(r["clip_k"]), "elementy": r["clip_k"]}},
        "warstwa_w_warstwe": {"metoda": "pary przecinajacych sie trojkatow roznych czesci (bez zszytych i przypietych), na sylwetce kobiety", **by(r["cuts"]), "pary": r["cuts"]}}


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--templates", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--variant", default=VARIANT)
    ap.add_argument("--shots", default="", help="names from wladca_nocy.SHOTS: quick views, no checks")
    ap.add_argument("--cam", action="store_true")
    ap.add_argument("--layers", action="store_true", help="with --shots: also the checks")
    ap.add_argument("--fast", action="store_true")
    ap.add_argument("--brief", action="store_true", help="the sheet, the close-ups and the player's camera only")
    ap.add_argument("--only", default="", help="widoki,zblizenie,kamera,suwaki,wlosy,para,mapy")
    ap.add_argument("--no-render", action="store_true")
    ap.add_argument("--hair", default="hair_k_crown")
    ap.add_argument("--lord", default="", help="v3_zelazny_lord.glb")
    a = ap.parse_args()
    build(a.variant, a.templates.rstrip("/") + "/", a.out, a)


if __name__ == "__main__":
    main()
