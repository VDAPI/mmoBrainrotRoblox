"""Outfit "Pogromca" (postac.pogromca): the witch hunter, a Cleric's skin (the old outfit_cleric_inquisitor) on body
B v3 (tools/postac/cialo_b.py).

Signature (read from the player's camera, behind and above): the wide black hunter's hat with a tall slouched crown and
a buckled belt round it, over a red capelet with a high standing collar and the order's eight-rayed sun on its back.
Under it a long narrow black coat with a red lining, a steel breastplate with the same sun, steel on one shoulder only.

Layers (one 1024 atlas; L7_Kapelusz is the only rigid part, weights Head; the rest is layered clothing):
  L1_Spodnie     wool trousers, the linen neckcloth
  L2_Plaszcz     the coat (body, sleeves, two tails that go with the legs), the grey front panel
  L3_Pancerz     the breastplate with the sun, its straps, the right pauldron with two lames
  L4_Pas         the belt, the book on two straps, three vials, three stakes in a sheath, the warrant, the chain
  L5_Peleryna    the capelet (bones Cape1, Cape2), the standing collar, the two clasps and their chain
  L6_Buty        boots with straps, gauntlets and gloves
  L7_Kapelusz    the hat (rigid, Head)

Versions:
  v1a  a level hat, the capelet over both shoulders to the hips, thrown back over the steel shoulder
  v1b  the hat's right side pinned up, a half cape from the left shoulder to the knee
  v2   v1a developed (accepted)
  v3   (default) v2 polished for the game: a darker mat red, a black felt hat without pale spots, the steel shoulder a
       tenth smaller, the chain in front of the left hip

The dye mask (vN_maska.png, white = dyed) is the red cloth: the capelet, the collar and the coat's lining.

CLI: /tmp/bpyenv/bin/python -I tools/postac/stroje/pogromca.py --templates DIR --out DIR --variant v3
     [--shots front,back,...]  a few quick views only   [--fast] [--no-render] [--obok "label=file.png|glb,..."]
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

import bpy  # noqa: E402,I001
from mathutils import Matrix, Vector  # noqa: E402

import numpy as np  # noqa: E402

from PIL import Image, ImageDraw  # noqa: E402

import cialo_b  # noqa: E402
import lclib  # noqa: E402
import pogromca_kit as Q  # noqa: E402
import uczen_akademii as U  # noqa: E402
import wedrowiec as W  # noqa: E402
import zelazny_lord_kit as ZK  # noqa: E402
from pogromca_kit import buckle, mix, noise, strip, stud, tube  # noqa: E402
from uczen_akademii import G, K, P, Piece, X, Y, Z, interp, lerp, ss, torso_w  # noqa: E402

ATLAS = K.ATLAS
VARIANT = "v3"

# --- palette: four blacks of different stuff, one red, steel, a little old brass and linen --------------------------
RED, RED_D, RED_L = "#8C2A2C", "#4E1A1D", "#A8574E"
COAT, COAT_D, COAT_L = "#3A3836", "#232120", "#67625C"  # charcoal wool (neutral: a cool grey turned navy in the dusk light)
FELT, FELT_D, FELT_L = "#302D31", "#1D1B1F", "#77716F"  # felt: warmer, rubbed grey at the edges
LEATHER, LEATHER_D, LEATHER_L = "#40302A", "#261B17", "#75604F"  # oiled brown-black leather
TROUSER = "#4C443E"
PANEL, PANEL_D = "#7F8386", "#565A5F"  # grey linen
LINEN, LINEN_D = "#CFC6B0", "#978C74"
STEEL = "#80868D"
BRASS, BRASS_D, BRASS_L = "#A5834A", "#5E4A28", "#C9A866"
WOOD, WOOD_D = "#A88457", "#6B4E30"
MUD = "#7D6F5E"
red_override = None

K.SLOT_PROPS["linen"] = (0.93, 0.0, 0.0, 0.0)
K.SLOT_PROPS["silk"] = (0.70, 0.0, 0.0, 0.0)
K.SLOT_PROPS["leather"] = (0.60, 0.0, 0.0, 0.0)
K.SLOT_PROPS["glass"] = (0.15, 0.0, 0.0, 0.0)

CAPE_CHAIN = [("Cape1", Vector((0.0, 0.46, 1.45)), Vector((0.0, 0.62, 0.70))),
              ("Cape2", Vector((0.0, 0.62, 0.70)), Vector((0.0, 0.74, -0.20)))]
CAPE_SWING = {"rest": (0.0, 0.0), "walk": (8.0, 9.0), "run": (14.0, 22.0)}


def red():
    return red_override or RED


def pal():
    return {"main": COAT, "main_d": COAT_D, "main_l": COAT_L, "thread": LINEN, "acc": red(), "acc_d": RED_D, "acc_l": RED_L,
            "hat": FELT, "hat_d": FELT_D, "hat_l": FELT_L}


U.pal = W.pal = pal  # the shared painter layers take this outfit's colours


def is_b():
    return VARIANT == "v1b"


def v3():
    return VARIANT == "v3"


def polish():
    """v3's red (a sixth darker, mat) and felt (black, its rubbed tones close to it)."""
    global RED, RED_D, RED_L, FELT, FELT_D, FELT_L
    RED, RED_D, RED_L = "#732325", "#401518", "#83413B"
    FELT, FELT_D, FELT_L = "#262327", "#171518", "#3E3A3B"
    K.SLOT_PROPS["silk"] = (0.93, 0.0, 0.0, 0.0)


# ---------------------------------------------------------------------------------------------------------------
# L1 trousers, neckcloth; L2 the coat


TP = [(0.30, 0.752, 0.486, 0.000, 2.40), (0.50, 0.726, 0.468, 0.000, 2.40), (0.72, 0.722, 0.464, 0.000, 2.40),
      (0.95, 0.792, 0.480, -0.010, 2.40), (1.18, 0.874, 0.492, -0.018, 2.45), (1.36, 0.910, 0.488, -0.015, 2.45),
      (1.52, 0.894, 0.464, -0.010, 2.45), (1.66, 0.802, 0.420, 0.000, 2.40), (1.76, 0.652, 0.368, 0.010, 2.30),
      (1.85, 0.500, 0.336, 0.010, 2.10)]


def on_torso(t, z, out=0.0):
    zs = [q[0] for q in TP]
    a, b, cy, n = (interp(z, zs, [q[k] for q in TP]) for k in (1, 2, 3, 4))
    x, y = G.se(math.radians(t), a + out, b + out, n)
    return Vector((x, y + cy, z))


def legs():
    L = "L1_Spodnie"
    pcs = [p for p in U.shirt() if p.name.startswith("trousers_")]
    for p in pcs:
        p.layer, p.style = L, "trousers"
    rows = [G.ring(Vector((0, 0, z)), a, b, 2.4, 16) for z, a, b in
            ((-0.34, 0.655, 0.352), (-0.10, 0.672, 0.392), (0.12, 0.674, 0.400), (0.36, 0.664, 0.398))]
    pcs.append(Piece("trousers_seat", L, "linen", "trousers_seat", U.w_trunk, rows=rows, closed=True))
    # the neckcloth: wound twice round the throat, two short tabs over the plate's top
    r = random.Random(9)
    rows = []
    for z, a, b in ((1.70, 0.560, 0.372), (1.80, 0.480, 0.352), (1.83, 0.500, 0.372), (1.90, 0.462, 0.352),
                    (1.915, 0.480, 0.366), (1.98, 0.440, 0.350), (1.975, 0.400, 0.320)):
        row = G.ring(Vector((0, 0.01, z)), a, b, 2.1, 16)
        for q in row:
            q.z += r.uniform(-0.008, 0.008) + 0.03 * (q.y > 0.1)
        rows.append(row)
    pcs.append(Piece("neckcloth", L, "linen", "neckcloth", "UpperTorso", rows=rows, closed=True, inside=Vector((0, 0, 1.8))))
    for k, (t, dx, z1) in enumerate(((-96.0, -0.03, 1.47), (-85.0, 0.03, 1.52))):
        path = [on_torso(t, 1.86, 0.045), on_torso(t, 1.74, 0.085) + X * dx * 0.3, on_torso(t, 1.60, 0.105) + X * dx * 0.7,
                on_torso(t, z1, 0.125) + X * dx]
        pcs.append(strip(f"neck_tab_{k}", L, "linen", "neck_tab", "UpperTorso", path[::-1], X, lambda u: lerp(0.185, 0.105, u),
                         0.014, Vector((0, 0, 1.6)), 0.3))
    return pcs


SZ = [-1.60, -1.34, -1.06, -0.76, -0.46, -0.16, 0.12, 0.36, 0.50]
SA = [1.020, 0.985, 0.940, 0.890, 0.842, 0.800, 0.772, 0.756, 0.746]
SB = [0.745, 0.715, 0.680, 0.636, 0.590, 0.548, 0.516, 0.494, 0.482]
SC = [0.085, 0.07, 0.055, 0.04, 0.028, 0.018, 0.01, 0.0, 0.0]
S_AMP = [0.062, 0.054, 0.044, 0.034, 0.023, 0.013, 0.004, 0.0, 0.0]
S_FRONT = [27.0, 24.5, 21.0, 17.5, 13.5, 9.5, 6.0, 3.5, 2.5]
S_VENT = [9.0, 6.4, 4.0, 2.2, 0.9, 0.0, 0.0, 0.0, 0.0]


def on_coat(t, z, out=0.0):
    a, b, cy, amp = (interp(z, SZ, q) for q in (SA, SB, SC, S_AMP))
    x, y = G.se(math.radians(t), a + amp + out, b + amp + out, 2.3)
    return Vector((x, y + cy, z))


def coat():
    L = "L2_Plaszcz"
    pcs = []
    rows = [G.ring(Vector((0, cy, z)), a, b, n, 24) for z, a, b, cy, n in TP]
    pcs.append(Piece("coat_torso", L, "linen", "coat_torso", torso_w, rows=rows, closed=True, inside=Vector((0, 0, 1.0))))
    C, r = 17, random.Random(5)
    for side in ("Left", "Right"):
        rows, cents = [], []
        for j, z in enumerate(SZ):
            t0, t1 = ((-90 + S_FRONT[j], 90 - S_VENT[j]) if side == "Left" else (90 + S_VENT[j], 270 - S_FRONT[j]))
            rows.append(G.ring(Vector((0, SC[j], z)), SA[j], SB[j], 2.3, C, t0, t1))
            cents.append(Vector((0, SC[j], z)))
        rows, F = U.fold_rows(rows, cents, S_AMP, 9, phase=0.9 if side == "Left" else 2.1, closed=False)
        for i, p in enumerate(rows[0]):
            back = ss(0.0, 0.6, p.y / max(1e-3, math.hypot(p.x, p.y)))
            p.z += -0.06 * back + 0.03 * F[0][i] + r.uniform(-0.016, 0.016) + 0.05 * (min(i, C - 1 - i) == 0)
        pcs.append(Piece("coat_tail_" + side, L, "linen", "coat_tail_" + side, W.panel_w(side), rows=rows, closed=False,
                         fold=F, double={"thick": 0.026, "style": "coat_lining", "slot": "silk", "density": 0.45},
                         inside=Vector((0, 0, -0.5))))
    # the grey linen panel hanging in the opening from the belt to mid-thigh, frayed
    rows = []
    for z in (-0.62, -0.46, -0.28, -0.08, 0.12, 0.34):
        half = interp(z, [-0.62, 0.34], [17.0, 13.0])
        rows.append([on_coat(-90 + half * (2 * i / 6 - 1), z, -0.050 + 0.014 * math.sin(i * 1.9)) for i in range(7)])
    for i, dz in enumerate((0.05, -0.02, 0.03, -0.05, 0.01, -0.03, 0.04)):
        rows[0][i].z += dz * 0.7
    pcs.append(Piece("panel", L, "linen", "panel", U.skirt_w, rows=rows, closed=False, inside=Vector((0, 0, 0)),
                     double={"thick": 0.014, "style": "panel_in", "slot": "linen", "density": 0.3}))
    for side, sx in (("Left", 1.0), ("Right", -1.0)):
        sp = [(0.10, 0.232), (0.22, 0.240), (0.36, 0.246), (0.50, 0.252), (0.63, 0.262), (0.75, 0.272), (0.88, 0.266),
              (1.04, 0.284), (1.18, 0.290), (1.30, 0.284)]
        amps = [0.0, 0.0, 0.004, 0.010, 0.016, 0.022, 0.014, 0.012, 0.007, 0.0]
        c = [U.sleeve_centre(sx, z) for z, _ in sp]
        rows = [G.ring(cc, min(q, 0.232 + 0.05 * ss(0.8, 1.05, z)), q, 2.1, 14) for cc, (z, q) in zip(c, sp)]
        for z in (1.43, 1.53, 1.60, 1.655):
            e = math.sqrt(max(0.0, 1.0 - ((z - 1.36) / 0.33) ** 2))
            outer, inner = 0.88 + 0.30 * e, interp(z, [1.43, 1.53, 1.60, 1.655], [0.80, 0.79, 0.75, 0.71])
            cc = Vector((sx * (outer + inner) / 2, 0.0, z))
            rows.append(G.ring(cc, (outer - inner) / 2, 0.262 * e, 2.1, 14))
            c.append(cc)
            amps.append(0.0)
        rows, F = U.fold_rows(rows, c, amps, 5, phase=1.0 * sx)
        pcs.append(Piece("sleeve_" + side, L, "linen", "sleeve", K.w_arm(side), rows=rows, closed=True, fold=F,
                         caps=(None, Vector((sx * 0.84, 0, 1.695)))))
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# L3 the breastplate and the pauldron


SUN_Z = 1.02


def breastplate():
    L = "L3_Pancerz"
    pcs = []
    spec = [(0.43, 66.0), (0.47, 67.0), (0.66, 70.0), (0.86, 71.0), (1.06, 67.0), (1.24, 58.0), (1.40, 51.0), (1.53, 47.0),
            (1.60, 45.0)]
    C, rows, zt = 15, [], 1.60
    for j, (z, half) in enumerate(spec):
        row = []
        for i in range(C):
            q = 2 * i / (C - 1) - 1
            zz = z - 0.17 * ss(1.2, zt, z) * (1 - min(1.0, abs(q) / 0.62) ** 2)  # the neck's scoop
            if j < 3:
                zz -= 0.07 * (1 - abs(q)) * (1 - j / 3)  # the waist dips to a point
            globe = 0.050 * math.cos(q * math.pi / 2) * math.sin(math.pi * min(1.0, max(0.0, (z - 0.38) / 1.2))) ** 0.7
            p = on_torso(-90 + q * half, max(zz, 0.34), 0.036 + (0.020 if j == 0 else 0.0))
            p.y -= globe + 0.040 * max(0.0, 1 - abs(q) / 0.20) * ss(0.45, 0.8, z) * (1 - ss(1.25, 1.5, z))  # a keel
            row.append(p)
        rows.append(row)
    br = Piece("breast", L, "steel", "breast", torso_w, rows=rows, closed=False, inside=Vector((0, 0, 1.0)),
               double={"thick": 0.028, "style": "steel_in", "slot": "steel", "density": 0.05, "rim_only": True})
    pcs.append(br)
    bvh = K.grid_bvh([br])

    def plate_y(x, z):
        h = bvh.ray_cast(Vector((x, -3, z)), Y, 4)
        return h[0].y if h[0] is not None else -0.5
    # the sun: eight long rays bent onto the plate, a boss in a ring
    ol = []
    for k in range(16):
        a = math.radians(90 + 22.5 * k)
        rr = 0.300 if k % 2 == 0 else 0.108
        ol.append((rr * math.cos(a), rr * math.sin(a)))
    v, f = G.prism(ol, 0.03, Vector((0, 0, SUN_Z)), Matrix.Identity(3), dome=0.045)
    v = [Vector((q.x, plate_y(q.x, q.z) - 0.010 + q.y, q.z)) for q in v]
    pcs.append(Piece("sun", L, "metal", "sun", "UpperTorso", verts=v, faces=f, inside=Vector((0, plate_y(0, SUN_Z), SUN_Z))))
    c = Vector((0, plate_y(0, SUN_Z) - 0.045, SUN_Z))
    pcs.append(Piece("sun_boss", L, "metal", "sun_boss", "UpperTorso",
                     rows=G.lathe(c, -Y, [(0.092, 0.0), (0.096, 0.016), (0.060, 0.030)], 10), closed=True, uvmode="norm",
                     caps=(None, c - Y * 0.038), inside=c))
    for s in (1, -1):  # the shoulder straps, gone under the capelet, and the waist straps
        path = [on_torso(-90 + s * a, z, 0.024) for a, z in ((36.0, 1.40), (47.0, 1.57), (70.0, 1.665), (110.0, 1.665))]
        pcs.append(strip(f"plate_strap_{s}", L, "leather", "strap", torso_w, path,
                         lambda k, s=s: (X * s if k < 3 else (X * s + Z * 0.3)).normalized(), 0.115, 0.016,
                         Vector((0, 0, 1.2)), share="pstrap"))
        pcs += buckle(path[0].lerp(path[1], 0.45) + Vector((0, -0.022, 0.010)), Vector((0.1 * s, -1, 0.35)), 0.15, 0.12,
                      f"plate_buckle_{s}", L, torso_w, 0.014)
        path = [on_torso(-90 + s * a, 0.70, 0.030 if a < 75 else 0.016) for a in (62.0, 74.0, 96.0, 120.0, 142.0)]
        pcs.append(strip(f"waist_strap_{s}", L, "leather", "strap", torso_w, path, Z, 0.095, 0.014, Vector((0, 0, 0.7)),
                         share="wstrap"))
        pcs.append(stud(path[0] + Vector((0, 0, 0)), Vector((path[0].x, path[0].y * 1.4, 0)), 0.034, f"waist_stud_{s}", L,
                        torso_w))
    return pcs


def pauldron():
    L = "L3_Pancerz"
    sx, side, pcs = -1.0, "Right", []
    C0 = Vector((-0.90, 0.0, 1.35))
    rx, ry, rz = 0.550, 0.585, 0.560
    small = 0.90 if v3() else 1.0
    rx, ry, rz = rx * small, ry * small, rz * small

    def w_cap(p):
        k = ss(0.60, 1.05, abs(p.x)) * ss(1.80, 1.25, p.z) * 0.70
        return {"UpperTorso": 1 - k, side + "UpperArm": k}
    rows = []
    for z, o in ((1.18, 0.040), (1.205, 0.056), (1.33, 0.028), (1.48, 0.012), (1.63, 0.006), (1.75, 0.002), (1.84, 0.0),
                 (1.888, 0.0)):
        z = C0.z + (z - C0.z) * small
        e = math.sqrt(max(0.004, 1.0 - ((z - C0.z) / rz) ** 2)) if z > C0.z else 1.0
        hf = 118.0 + 34.0 * ss(1.45, 1.85, z)
        rows.append(G.ring(Vector((C0.x, 0, z)), rx * e + o, ry * e + o, 2.1, 15, 180 - hf, 180 + hf))
    dome = Piece("pauldron", L, "steel", "pauldron", w_cap, rows=rows, closed=False,
                 caps=(None, Vector((C0.x + 0.03, 0, C0.z + rz * 0.985))), inside=C0 - Vector((-0.1, 0, 0.15)),
                 double={"thick": 0.030, "style": "steel_in", "slot": "steel", "density": 0.25})
    pcs.append(dome)
    for k in range(2):
        z1 = 1.20 - 0.150 * k
        z0, r1 = z1 - 0.19, (0.375 if v3() else 0.392) - 0.024 * k
        rows = [G.ring(Vector((sx * 0.975, 0, z)), r * 0.97, r, 2.1, 12, 180 - 108, 180 + 108) for z, r in
                ((z0, r1 + 0.030), (z0 + 0.022, r1 + 0.042), (z1, r1))]
        pcs.append(Piece(f"lame_{k}", L, "steel", "lame", side + "UpperArm", rows=rows, closed=False,
                         inside=Vector((sx * 0.95, 0, z0)),
                         double={"thick": 0.022, "style": "steel_in", "slot": "steel", "density": 0.2}))
    # the strap from the dome's front edge to the breastplate
    bvh, dome_w = K.grid_bvh([dome]), Q.surf_weights(dome)

    def on_dome(ang, z):
        d = Vector((math.cos(math.radians(ang)), math.sin(math.radians(ang)), 0))
        h = bvh.ray_cast(Vector((C0.x, 0, z)) + d * 2, -d, 3)
        return (h[0] if h[0] is not None else Vector((C0.x, 0, z)) + d * rx) + d * 0.030
    ends = [on_dome(252.0, 1.50), on_dome(266.0, 1.475), on_torso(-112.0, 1.36, 0.112)]
    mid = ends[1].lerp(ends[2], 0.45) - Y * 0.03
    d0, d1 = (ends[0] - ends[1]).normalized(), (ends[2] - mid).normalized()
    path = [ends[0] + d0 * 0.055 + Y * 0.012, ends[0], ends[1], mid, ends[2], ends[2] + d1 * 0.055 + Y * 0.014]
    x1, x2 = abs(ends[1].x), abs(ends[2].x)

    def strap_w(p):
        k = dome_w(p).get(side + "UpperArm", 0.0) * min(1.0, max(0.0, (abs(p.x) - x2 - 0.03) / (x1 - x2 - 0.03)))
        return {"UpperTorso": 1 - k, side + "UpperArm": k}
    ws = [0.045, 0.10, 0.10, 0.10, 0.10, 0.045]
    pcs.append(strip("pauldron_strap", L, "leather", "strap",
                     lambda p: strap_w(min(path, key=lambda q: (q - p).length)), path, Z, lambda u: ws[round(u * 5)], 0.014,
                     Vector((-0.6, 0, 1.4))))
    for k, q in enumerate((ends[0], ends[2])):
        pcs.append(stud(q - Y * 0.008, Vector((-0.2 if k == 0 else 0.1, -1, 0)), 0.034, f"pauldron_stud_{k}", L,
                        U.w_fixed(strap_w(q))))
    pcs += buckle(path[3] - Y * 0.012, -Y, 0.10, 0.125, "pauldron_buckle", L, U.w_fixed(strap_w(path[3])), 0.012)
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# L4 the belt and what hangs on it


BZ = 0.27


def belt_pt(t, out=0.0, z=0.0):
    p = on_torso(t, 0.31, 0.045 + out)
    p.z = BZ + z - 0.02 * math.cos(math.radians(t))
    return p


def hang_w(t, z=-0.02):
    """What hangs on the belt moves with the coat at that spot (one fixed blend: it stays stiff)."""
    return U.w_fixed(W.panel_w("Left" if math.cos(math.radians(t)) > 0 else "Right")(on_coat(t, z)))


def belt():
    L = "L4_Pas"
    pcs = []
    rows = [[], [], [], []]
    for i in range(28):
        t = 90.0 + 360.0 * i / 28
        for k, (dr, dz) in enumerate(((-0.03, -0.098), (0.0, -0.092), (0.0, 0.092), (-0.03, 0.098))):
            rows[k].append(belt_pt(t, dr, dz))
    pcs.append(Piece("belt", L, "leather", "belt", torso_w, rows=rows, closed=True, inside=Vector((0, 0, BZ))))
    pcs += buckle(belt_pt(-90, 0.016), -Y, 0.27, 0.25, "belt_buckle", L, torso_w, 0.026, big=True)
    path = [belt_pt(-94, 0.018), belt_pt(-101, 0.030), belt_pt(-107, 0.040, -0.05), belt_pt(-108.5, 0.050, -0.19),
            belt_pt(-109, 0.066, -0.33)]
    sides = [Z, (Z + X * 0.2).normalized(), (Z * 0.55 + X * 0.8).normalized(), X, X]
    pcs.append(strip("belt_tongue", L, "leather", "tongue", W.panel_w("Right"), path, lambda k: sides[k],
                     lambda u: 0.115 if u < 0.95 else 0.055, 0.014, Vector((0, 0, 0.1))))
    # the book: a thick breviary bound in dark red-brown leather, on two straps, at the back of the left hip
    t = 57.0
    wt = hang_w(t)
    o = (U.outward(t) + Z * 0.10).normalized()
    c = on_coat(t, -0.17, 0.105)
    rot = G.mat_look(o) @ Matrix.Rotation(math.radians(-7), 3, "Y")
    xa, ya, za = rot @ X, -(rot @ Y), rot @ Z
    w, h, d = 0.40, 0.50, 0.150
    v, f = G.rounded_box(c, (w - 0.035, d - 0.035, h - 0.05), 0.012, rot, 1)
    pcs.append(Piece("book_pages", L, "paper", "pages", wt, verts=v, faces=f, inside=c))
    for s in (1, -1):
        cc = c + ya * (s * (d / 2 - 0.008))
        v, f = G.rounded_box(cc, (w, 0.026, h), 0.010, rot, 1)
        pcs.append(Piece(f"book_cover_{s}", L, "leather", "book_front" if s > 0 else "book", wt, verts=v, faces=f, inside=cc))
    cc = c - xa * (w / 2 - 0.004)
    v, f = G.rounded_box(cc, (0.030, d, h), 0.012, rot, 1)
    pcs.append(Piece("book_spine", L, "leather", "book", wt, verts=v, faces=f, inside=cc))
    for k, q in enumerate((-0.105, 0.105)):  # the straps: round the book and up over the belt
        ring_ = [c + xa * (q + a) + ya * b + za * e for a, b, e in
                 ((0, d / 2 + 0.014, -h / 2 - 0.010), (0, d / 2 + 0.016, 0.0), (0, d / 2 + 0.012, h / 2 + 0.010))]
        top = belt_pt(t - (8 if k else -8) * 1.0, 0.022, 0.0)
        path = [c + xa * q - ya * (d / 2) - za * (h / 2 + 0.012)] + ring_ + [top - Z * 0.05, top + Z * 0.10]
        pcs.append(strip(f"book_strap_{k}", L, "leather", "strap", lambda p, wt=wt: wt(p) if p.z < 0.16 else torso_w(p),
                         path, xa, 0.060, 0.013, c - ya * 0.2, share="bookstrap"))
        pcs += buckle(ring_[1] + ya * 0.012 - za * 0.06, ya, 0.085, 0.09, f"book_buckle_{k}", L, wt, 0.011, up=za)
    # three stakes in a leather sheath at the back of the right hip, their hammered heads out over the belt line
    t = 121.0
    wt = hang_w(t)
    o = U.outward(t)
    u = Z.cross(o).normalized()
    c = on_coat(t, -0.34, 0.095)
    ax = (Z + u * 0.16).normalized()
    v, f = G.rounded_box(Vector(), (0.33, 0.125, 0.46), 0.035, None, 1)
    v = [c + u * (q.x * (1.0 + 0.30 * q.z)) + o * -q.y + ax * q.z for q in v]
    pcs.append(Piece("sheath", L, "leather", "sheath", wt, verts=v, faces=f, inside=c))
    for k, (dx, top, lean) in enumerate(((-0.105, 0.27, -0.10), (0.0, 0.35, 0.02), (0.105, 0.30, 0.13))):
        b = c + u * dx + ax * 0.10
        a = (ax + u * lean).normalized()
        rows = G.lathe(b, a, [(0.038, 0.0), (0.046, top * 0.55), (0.052, top - 0.03), (0.056, top)], 7, phase=k * 20)
        pcs.append(Piece(f"stake_{k}", L, "wood", "stake", wt, rows=rows, closed=True, uvmode="norm",
                         caps=(None, b + a * (top + 0.006)), inside=b + a * 0.1, share="stake"))
    band = [c + u * a + o * b + ax * 0.13 for a, b in ((-0.185, -0.03), (-0.150, 0.074), (0.0, 0.084), (0.150, 0.074), (0.185, -0.03))]
    pcs.append(strip("sheath_band", L, "leather", "strap", wt, band, ax, 0.065, 0.012, c))
    for s in (-1, 1):
        top = belt_pt(t - s * 9.0, 0.022)
        pcs.append(strip(f"sheath_hanger_{s}", L, "leather", "strap", lambda p, wt=wt: wt(p) if p.z < 0.16 else torso_w(p),
                         [c + u * (0.125 * s) + ax * 0.10 + o * 0.085, top - Z * 0.06 + o * 0.020, top + Z * 0.105], u, 0.055, 0.012,
                         c - o * 0.2, share="hanger"))
    # three vials of holy water in loops on the right front
    for k, t in enumerate((-117.0, -129.0, -141.0)):
        o = U.outward(t)
        wt = hang_w(t)
        c = on_coat(t, -0.02, 0.062) - Z * (0.02 * (k == 1))
        prof = [(0.030, -0.135), (0.052, -0.120), (0.054, 0.010), (0.046, 0.040), (0.024, 0.062), (0.024, 0.085), (0.034, 0.090)]
        pcs.append(Piece(f"vial_{k}", L, "glass", "vial", wt, rows=G.lathe(c, Z, prof, 7), closed=True, uvmode="norm",
                         caps=(c - Z * 0.140, None), inside=c, share="vial"))
        pcs.append(Piece(f"vial_cork_{k}", L, "wood", "cork", wt, rows=G.lathe(c + Z * 0.088, Z, [(0.026, 0.0), (0.030, 0.045)], 6),
                         closed=True, uvmode="norm", caps=(None, c + Z * 0.138), inside=c + Z * 0.1, share="cork"))
        u = Z.cross(o).normalized()
        loop = [c + u * a + o * b - Z * 0.035 for a, b in ((-0.085, -0.045), (-0.058, 0.032), (0.0, 0.066), (0.058, 0.032), (0.085, -0.045))]
        pcs.append(strip(f"vial_loop_{k}", L, "leather", "strap", wt, loop, Z, 0.062, 0.010, c, share="vloop"))
    # the warrant: a folded parchment with a red seal, tucked behind the belt on the left front
    t = -57.0
    o = U.outward(t)
    c = on_coat(t, -0.02, 0.066)
    wt = hang_w(t)
    pcs.append(U.note(c, Z, o, 0.27, 0.44, "warrant", L, wt, 0.02, -7.0, style="note2"))
    pcs.append(W.disc(c + o * 0.026 - Z * 0.17, o, 0.062, "warrant_seal", L, wt, "seal", slot="leather", depth=0.022, dome=0.008,
                      segs=9))
    # the chain: from the belt's buckle side round the left hip to the book
    if v3():  # in front: from the buckle down over the coat, under the warrant and up to the belt at the hip
        pts = [belt_pt(-77, 0.045, -0.06), on_coat(-76, 0.02, 0.062), on_coat(-74, -0.14, 0.060), on_coat(-69, -0.29, 0.058),
               on_coat(-61, -0.39, 0.056), on_coat(-51, -0.42, 0.056), on_coat(-41, -0.36, 0.056), on_coat(-32, -0.22, 0.058),
               on_coat(-26, -0.05, 0.062), belt_pt(-23, 0.050, -0.06)]
        n = 45  # the links modelled: thick and thin in turn
        path = [pts[min(k * 9 // (n - 1), 8)].lerp(pts[min(k * 9 // (n - 1), 8) + 1], k * 9 / (n - 1) - min(k * 9 // (n - 1), 8)) for k in range(n)]
        pcs.append(Piece("chain_hip", L, "metal", "chain_hip", W.panel_w("Left"), closed=True, uvmode="norm", inside=(pts[0] + pts[-1]) / 2,
                         rows=G.tube_rows(path, lambda q: 0.035 if round(q * (n - 1)) % 2 else 0.016, 4, closed_path=False)))
        return pcs
    p0, p2 = belt_pt(-45, 0.035, -0.09), belt_pt(24, 0.050, -0.10)
    pcs += U.chain_tube(p0, p2, U.outward(-36) * 0.22 - Z * 0.36, "chain_hip", L, W.panel_w("Left"), 0.017, 14)
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# L5 the capelet and its collar


CP = [(-1.20, 1.10, 0.96, 0.05), (-0.60, 1.14, 0.88, 0.05), (0.00, 1.20, 0.80, 0.05), (0.50, 1.275, 0.740, 0.05),
      (0.90, 1.310, 0.705, 0.05), (1.16, 1.300, 0.690, 0.05), (1.30, 1.275, 0.675, 0.05), (1.44, 1.215, 0.648, 0.045),
      (1.56, 1.130, 0.610, 0.04), (1.68, 0.985, 0.565, 0.035), (1.77, 0.825, 0.515, 0.03), (1.84, 0.675, 0.470, 0.02),
      (1.91, 0.560, 0.435, 0.02)]


def smooth_interp(x, xs, ys):
    return sum(interp(x + d, xs, ys) for d in (-0.09, -0.06, -0.03, 0.0, 0.03, 0.06, 0.09)) / 7


def cape_pt(t, z, off=0.0):
    zs = [q[0] for q in CP]
    a, b, cy = (smooth_interp(z, zs, [q[k] for q in CP]) for k in (1, 2, 3))
    x, y = G.se(math.radians(t), a + off, b + off, 2.15)
    return Vector((x, y + cy, z))


def cape_cfg():
    if is_b():
        return dict(C=27, top=(-64.0, 200.0), hem=(-50.0, 100.0), amp=0.10, folds=2.8,
                    ts=[-50.0, -30.0, -5.0, 20.0, 45.0, 65.0, 82.0, 100.0],
                    zs=[1.08, 0.84, 0.66, 0.30, -0.42, -0.80, -0.92, -0.72])
    return dict(C=31, top=(-62.0, 240.0), hem=(-56.0, 131.0), amp=0.170, folds=3.5,
                ts=[-56.0, -36.0, -8.0, 14.0, 34.0, 54.0, 72.0, 86.0, 99.0, 115.0, 131.0],
                zs=[1.12, 0.92, 0.74, 0.62, 0.40, 0.12, -0.16, -0.30, -0.20, 0.06, 0.34])


def cape_w(p):
    """The torso, the parts on the shoulders with the arms, the tail on Cape1 / Cape2: long blends round the joints, so
    the running capelet hangs in one arc."""
    back = ss(0.20, 0.42, p.y)
    x = abs(p.x)
    arm = ss(0.62, 1.02, x) * ss(1.80, 1.38, p.z) * 0.78 * (1 - back * ss(1.15, 0.70, p.z))
    # (the right edge lies behind the shoulder: less, or it was dragged forward into a knot)
    arm = max(arm, (0.80 if p.x > 0 or is_b() else 0.45) * back * ss(0.46, 0.90, x) * ss(1.55, 1.25, p.z) * ss(-0.30, 0.60, p.z))
    c1 = back * ss(1.50, 0.80, p.z)
    c2 = back * ss(1.00, 0.05, p.z)
    k = 1 - arm
    return {b: v for b, v in {("Left" if p.x > 0 else "Right") + "UpperArm": arm, "UpperTorso": k * (1 - c1),
                              "Cape1": k * c1 * (1 - c2), "Cape2": k * c1 * c2}.items() if v > 1e-4}


CAPE_ROWS = [0.0, 0.09, 0.20, 0.31, 0.41, 0.50, 0.585, 0.665, 0.74, 0.82, 0.91, 1.0]


def cape_fold(t, z, n):
    """Deep folds in the back, leaning as they climb and of uneven width; one shallow in the front flap."""
    ub = (t - 2.0) / 130.0
    ph = 2 * math.pi * (n * (ub + 0.045 * math.sin(ub * 9.0)) + 0.30 * (z + 0.3)) + 2.6
    f = (0.80 * math.cos(ph) + 0.28 * math.cos(1.9 * ph + 0.7)) * ss(-0.06, 0.12, ub)
    f *= 1 - 0.75 * ss(0.70, 0.90, ub)  # (a tight pleat by the right edge showed the lining through itself)
    return f + 0.45 * math.sin(math.radians(t) * 4.2 + 0.6) * ss(0.06, -0.12, ub)


def smooth_right(rows, passes=3):
    """The cloth by the right edge relaxed: each point toward the middle of its neighbours, more toward the edge."""
    R, C = len(rows), len(rows[0])
    for _ in range(passes):
        old = [[q.copy() for q in row] for row in rows]
        for j in range(R - 2):
            for i in range(1, C):
                k = 0.7 * ss(-0.05, -0.45, old[j][i].x) * ss(0.0, 0.3, old[j][i].y)
                if k <= 0:
                    continue
                along = (old[j][i - 1] + old[j][i + 1]) / 2 if i < C - 1 else old[j][i]
                up = (old[j - 1][i] + old[j + 1][i]) / 2 if j else old[j][i]
                rows[j][i] = old[j][i].lerp((along + up) / 2, k)


def cape():
    L, cfg = "L5_Peleryna", cape_cfg()
    C, rows, F, r = cfg["C"], [], [], random.Random(17)
    jit = [r.uniform(-1, 1) for _ in range(C)]
    for v_ in CAPE_ROWS:
        s_ = v_ ** (1 / 0.86)
        row, f2 = [], []
        for i in range(C):
            u = (i / (C - 1)) ** 0.90
            th = lerp(*cfg["hem"], u)
            t = lerp(th, lerp(*cfg["top"], u), s_)
            z = lerp(interp(th, cfg["ts"], cfg["zs"]), 1.90, v_)
            low = 1 - ss(0.35, 1.55, z)
            f = cape_fold(th, z, cfg["folds"])
            amp = cfg["amp"] * (0.12 + 0.88 * low ** 0.8) * ss(1.74, 1.15, z)
            if not is_b():  # calmer under the embroidered sun
                amp *= 1 - 0.55 * math.exp(-(((th - 90.0) / 26.0) ** 2 + ((z - 0.92) / 0.40) ** 2))
            row.append(cape_pt(t, z, amp * f + 0.006 * jit[i] * low))
            f2.append(f * ss(1.75, 1.2, z))
        rows.append(row)
        F.append(f2)
    for i, q in enumerate(rows[0]):
        q.z += 0.060 * F[0][i] + 0.020 * jit[i]
    for row in rows:  # clear of the sleeves
        for q in row:
            if 0.05 < q.z < 1.30 and abs(q.x) > 0.4:
                sx = math.copysign(0.965, q.x)
                d = Vector((q.x - sx, q.y, 0))
                if q.x > 0 and d.length < 0.36:
                    d = d.normalized() if d.length > 1e-4 else X
                    q.x, q.y = sx + d.x * 0.36, d.y * 0.36
                elif q.x < 0:  # over the lames: straight back, so that the columns keep their order (no pleats)
                    lim = 0.37 + 0.12 * ss(0.62, 0.80, q.z)
                    if abs(d.x) < lim:
                        q.y = max(q.y, math.sqrt(lim * lim - d.x * d.x))
    if not is_b():
        smooth_right(rows)
    return [Piece("cape", L, "linen", "cape", cape_w, rows=rows, closed=False, fold=F, inside=Vector((0.0, 0, 1.0)),
                  double={"thick": 0.030, "style": "cape_lining", "slot": "linen", "density": 0.45})]


def collar(hb):
    """The standing collar: open in front, flaring from the neck, its corners the highest, one of them bent out."""
    L = "L5_Peleryna"
    pcs, C, rows = [], 23, []
    for j, (z, a, b, n) in enumerate(((1.80, 0.700, 0.500, 2.2), (1.90, 0.655, 0.545, 2.3), (2.02, 0.690, 0.655, 2.6),
                                      (2.16, 0.745, 0.735, 2.8), (2.30, 0.795, 0.800, 2.8), (2.40, 0.860, 0.870, 2.7))):
        g = lerp(30.0, 47.0, j / 5)
        row = G.ring(Vector((0, 0.03, z)), a, b, n, C, -90 + g, 270 - g)
        for i, q in enumerate(row):
            e = 2 * i / (C - 1) - 1  # -1 the wearer's left front corner .. 1 the right one
            k = (j / 5) ** 1.5
            q.z += k * (0.10 * abs(e) ** 2.2 - 0.05 * math.exp(-((abs(e) - 0.0) / 0.16) ** 2) - 0.16 * ss(0.82, 1.0, abs(e)))
            o = Vector((q.x, q.y, 0)).normalized()
            q += o * k * (0.05 * math.sin(e * 7.0 + 0.8) * 0.5 + 0.10 * ss(0.78, 1.0, abs(e)))
        rows.append(row)
    K.push_out_head(rows, hb, 0.110)
    pcs.append(Piece("collar", L, "linen", "collar", "UpperTorso", rows=rows, closed=False, inside=Vector((0, 0.03, 2.1)),
                     double={"thick": 0.030, "style": "collar_in", "slot": "silk", "density": 0.75}))
    # two sun clasps on the capelet's front corners and the chain between them
    ends = []
    for s in (1, -1):
        c = on_torso(-90 + s * 34.0, 1.73, 0.115)
        o = Vector((c.x * 0.5, c.y, 0.25)).normalized()
        v, f = G.prism(G.star_outline(8, 0.118, 0.062), 0.028, c, G.mat_look(o), dome=0.022)
        pcs.append(Piece(f"clasp_{s}", L, "metal", "clasp", "UpperTorso", verts=v, faces=f, inside=c, share="clasp"))
        ends.append(c + o * 0.012 - Z * 0.05)
    for k, sag in enumerate((0.17, 0.33)):
        pcs += U.chain_tube(ends[0], ends[1], Vector((0, -0.16, -sag)), f"chain_clasp_{k}", L, "UpperTorso", 0.013, 9)
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# L6 boots, gauntlets, gloves


def boots_gloves(body):
    L = "L6_Buty"
    pcs = [p for p in U.boots() if not p.name.startswith("lace_")]
    a = cialo_b.J("LeftAnkle")
    for side, sx in (("Left", 1.0), ("Right", -1.0)):
        for k, (z, r) in enumerate(((-1.63, 0.322),)):  # straps round the shaft
            cc = Vector((sx * a.x, a.y + 0.025, z))
            rows = [[cc + Vector((math.cos(q) * (r - 0.012 + dr), math.sin(q) * (r + dr), dz)) for q in
                     [2 * math.pi * i / 12 for i in range(12)]] for dz, dr in ((-0.036, 0.0), (0.0, 0.016), (0.036, 0.0))]
            pcs.append(Piece(f"boot_strap_{side}_{k}", L, "leather", "strap", side + "LowerLeg", rows=rows, closed=True, inside=cc,
                             share="bstrap"))
            o = Vector((sx * 0.75, -0.66, 0)).normalized()
            pcs += buckle(cc + o * (r - 0.034), o, 0.095, 0.10, f"boot_buckle_{side}_{k}", L, side + "LowerLeg", 0.012)
        # the gauntlet's flared cuff with a point at the elbow, its strap, and a glove cast on the hand
        rows = []
        for z, r in ((0.128, 0.200), (0.12, 0.246), (0.24, 0.262), (0.38, 0.296), (0.52, 0.352), (0.535, 0.356), (0.53, 0.325)):
            cc = U.sleeve_centre(sx, z)
            row = G.ring(cc, r * 0.96, r, 2.1, 14)
            for q in row:
                if z > 0.5:
                    q.z += 0.10 * max(0.0, (q.x - cc.x) * sx / r) ** 2 - 0.02
            rows.append(row)
        pcs.append(Piece("gauntlet_" + side, L, "leather", "gauntlet", side + "LowerArm", rows=rows, closed=True,
                         inside=U.sleeve_centre(sx, 0.35)))
        cc = U.sleeve_centre(sx, 0.225)
        rows = [G.ring(cc + Z * dz, (0.262 + dr) * 0.96, 0.262 + dr, 2.1, 14) for dz, dr in ((-0.034, 0.0), (0.0, 0.018), (0.034, 0.010))]
        pcs.append(Piece("gauntlet_strap_" + side, L, "leather", "strap", side + "LowerArm", rows=rows, closed=True, inside=cc,
                         share="gstrap"))
        o = Vector((sx * 0.80, -0.60, 0)).normalized()
        pcs += buckle(cc + Vector((o.x * 0.250, o.y * 0.264, 0)), o, 0.085, 0.09, "gauntlet_buckle_" + side, L, side + "LowerArm", 0.011)
        ob = body.parts[side + "Hand"]
        vs = [ob.matrix_world @ v.co for v in ob.data.vertices]
        rows = []
        for z in (-0.345, -0.27, -0.18, -0.08, 0.03, 0.165):
            cc = Vector((sx * 0.948, -0.03, z))
            pts = [(q.x - cc.x, q.y - cc.y) for q in vs if abs(q.z - z) < 0.110]
            rows.append([cc + Vector((math.cos(q), math.sin(q), 0)) * (max(K.hull_radius(pts, q + dq) for dq in (-0.2, 0.0, 0.2)) + 0.024) for q in
                         [2 * math.pi * i / 12 for i in range(12)]])
        pcs.append(Piece("glove_" + side, L, "leather", "glove", side + "Hand", rows=rows, closed=True,
                         caps=(Vector((sx * 0.948, -0.03, -0.375)), None), inside=Vector((sx * 0.948, -0.03, -0.1))))
    for p in pcs:
        p.layer = L
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# L7 the hat


HAT_O = Vector((0.0, 0.01, 2.80))


def hat_rot():
    # the front a little down (it shades the eyes, and the back lets the collar show), a touch to the wearer's left
    return Matrix.Rotation(math.radians(2.5), 3, "Y") @ Matrix.Rotation(math.radians(3.0), 3, "X")


def hat_w(p):
    return HAT_O + hat_rot() @ p


def bump(t, c, w):
    d = abs((t - c + 180.0) % 360.0 - 180.0)
    return ss(w, 0.0, d)


def brim_local(t, s):
    """The brim at angle t (-90 the face, 90 the back), s 0 at the crown .. 1 at the edge."""
    R = 1.36 + 0.03 * bump(t, 0, 60) + 0.03 * bump(t, 180, 60) - 0.05 * bump(t, 90, 50) - 0.04 * bump(t, -90, 50)
    R += 0.016 * math.sin(math.radians(5 * t + 40))
    # v1 rolled the sides up: with the slouched crown it read as a cowboy's hat; now a broad flat brim, bent by the rain
    z = 0.03 * s + (0.07 if is_b() else 0.012) * s ** 2 * (bump(t, 8, 62) + bump(t, 176, 62))
    z -= 0.09 * s ** 2 * bump(t, 90, 60) + 0.07 * s ** 2 * bump(t, -90, 60)  # the back and the front droop
    z -= 0.11 * s * bump(t, 52, 26) + 0.05 * s * bump(t, 128, 20) - 0.045 * s * bump(t, 78, 14)  # years of rain
    if is_b():
        up = bump(t, 186, 62)
        z += 0.72 * s ** 1.4 * up
        R -= 0.26 * up
    a, b = math.cos(math.radians(t)), math.sin(math.radians(t))
    x0, y0 = G.se(math.radians(t), 0.680, 0.695, 2.7)
    r = lerp(math.hypot(x0, y0), R, s)
    return Vector((a * r, b * r, z))


def crown_ring(z, off=0.0, count=20):
    zs = [-0.02, 0.10, 0.24, 0.40, 0.60, 0.80, 0.865]
    a = interp(z, zs, [0.678, 0.672, 0.652, 0.600, 0.530, 0.462, 0.390]) + off
    b = interp(z, zs, [0.692, 0.686, 0.664, 0.608, 0.534, 0.464, 0.390]) + off
    top = ss(0.10, 0.85, z)
    row = []
    for i in range(count):
        t = 90.0 + 360.0 * i / count
        x, y = G.se(math.radians(t), a, b, lerp(2.7, 2.1, top))
        # slumped: the crown leans back and to the left, a long dent down the right, a buckled fold at the back left
        q = 1.0 - 0.13 * bump(t, 200, 34) * ss(0.22, 0.6, z) - 0.095 * bump(t, 58, 26) * ss(0.25, 0.5, z) * ss(0.75, 0.55, z)
        zz = z - 0.10 * top * ss(-0.1, 0.55, x) * ss(0.45, 0.85, z) + 0.05 * top * ss(0.1, -0.5, x) * ss(0.45, 0.85, z)
        row.append(hat_w(Vector((x * q + 0.05 * top ** 2, y * q + 0.10 * top ** 2, zz))))
    return row


def hat():
    L, pcs = "L7_Kapelusz", []
    r = random.Random(17)
    nb, nf = 30, 22
    half = {"back": [180.0 * i / nb for i in range(nb + 1)], "front": [180.0 + 180.0 * i / nf for i in range(nf + 1)]}
    for nm, an in half.items():
        rows = []
        for s in (1.0, 0.60, 0.0):
            rows.append([hat_w(brim_local(t, s + (r.uniform(-0.006, 0.004) if s == 1.0 and 0 < i < len(an) - 1 else 0.0)))
                         for i, t in enumerate(an)])
        pcs.append(Piece("brim_" + nm, L, "linen", "brim_" + nm, "Head", rows=rows, closed=False,
                         double={"thick": 0.040, "style": "brim_under", "slot": "linen", "density": 0.42},
                         inside=HAT_O - Z * 3))
    rows = [crown_ring(z) for z in (0.17, 0.32, 0.50, 0.67, 0.80, 0.865)]
    pcs.append(Piece("crown", L, "linen", "crown", "Head", rows=rows, closed=True, caps=(None, hat_w(Vector((0.06, 0.12, 0.765)))),
                     inside=HAT_O + Z * 0.2))
    # the belt round the crown: a wide strap, its big buckle in front, a second narrow turn with a buckle at the back
    rows = [crown_ring(z, o) for z, o in ((-0.01, 0.020), (0.0, 0.036), (0.185, 0.038), (0.20, 0.004))]
    pcs.append(Piece("hat_belt", L, "leather", "hat_belt", "Head", rows=rows, closed=True, inside=HAT_O))
    R = hat_rot()

    def at(t, z, off):
        x, y = G.se(math.radians(t), interp(z, [0, 0.24], [0.678, 0.652]) + off, interp(z, [0, 0.24], [0.690, 0.664]) + off, 2.7)
        return hat_w(Vector((x, y, z)))

    def o_at(t):
        return (R @ Vector((math.cos(math.radians(t)), math.sin(math.radians(t)), 0.06))).normalized()
    for nm, t, w, h, rr in (("front", -74.0, 0.330, 0.285, 0.030), ("back", 104.0, 0.280, 0.250, 0.026)):
        pcs += buckle(at(t, 0.095, 0.052), o_at(t), w, h, "hat_buckle_" + nm, L, "Head", rr, up=R @ Z, big=True)
    path = [at(t, z, o) for t, z, o in ((95.0, 0.095, 0.058), (82.0, 0.085, 0.062), (71.0, 0.050, 0.075), (63.0, -0.005, 0.110))]
    pcs.append(strip("hat_tongue", L, "leather", "tongue", "Head", path, R @ Z, lambda u: 0.135 if u < 0.95 else 0.06, 0.016, HAT_O,
                     0.3))
    # the order's pin on the right side, over the belt
    t = 158.0
    c = at(t, 0.10, 0.058)
    v, f = G.prism(G.star_outline(8, 0.120, 0.055), 0.024, c, G.mat_look(o_at(t)), dome=0.022)
    pcs.append(Piece("hat_pin", L, "metal", "clasp", "Head", verts=v, faces=f, inside=c, share="clasp"))
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# painter layers


def lay_sun(su, sv, r, col, dark, rays=8, tilt=0.0, wear=0.0, seed=3, M=None):
    """The order's sun in couched thread: eight long and eight short rays, a ring, a disc; rubbed away by `wear`. M:
    the cloth's own (su, sv) per stud right and up, so that a sun on a slanting grid is round on the body."""
    m0, m1, m2, m3 = M or (1.0, 0.0, 0.0, 1.0)

    def f(cv):
        old = cv.img.copy()
        x0, y0 = cv.px(su, sv)
        R = r * cv.ppu
        o = max(2, int(R * 0.035))

        def at(px, py, off=0.0):
            return x0 + m0 * px - m1 * py + off, y0 - m2 * px + m3 * py + off

        def disc(q, off):
            return [at(math.cos(k * math.pi / 24) * q, math.sin(k * math.pi / 24) * q, off) for k in range(49)]

        def draw_with(d, c, off):
            for k in range(rays * 2):
                a = math.pi * k / rays - math.pi / 2 + tilt
                ln = 1.0 if k % 2 == 0 else 0.62
                w = 0.105 if k % 2 == 0 else 0.065
                nx, ny = -math.sin(a), math.cos(a)
                p = [(0.36, w), (0.60, w * 0.75), (ln, 0.0), (0.60, -w * 0.75), (0.36, -w)] if ln == 1 else [
                    (0.40, w), (ln, 0.0), (0.40, -w)]
                d.polygon([at((math.cos(a) * e + nx * s) * R, (math.sin(a) * e + ny * s) * R, off) for e, s in p], fill=c)
            q = R * 0.43
            d.polygon(disc(q, off), fill=c)
            if not off:  # an engraved ring inside the disc
                q = R * 0.27
                d.line(disc(q, 0.0), fill=P.rgb8(P.hexf(dark)), width=max(2, int(R * 0.06)))
        cv.overlay(lambda d: draw_with(d, P.rgb8(P.hexf(dark)) + (200,), o), relief=0.0)
        cv.overlay(lambda d: draw_with(d, P.rgb8(P.hexf(col)), 0), relief=0.9)
        m = (np.hypot(cv.su - su, cv.sv - sv) < r * 1.1).astype(np.float32)
        th = np.sin((cv.su * 0.8 + cv.sv) * 2 * math.pi / 0.022)
        cv.img *= (1 + 0.10 * th * m * (np.abs(cv.img - old).sum(axis=2) > 0.1))[..., None]
        if wear:
            n = noise(cv, 0.05, seed) * 0.6 + noise(cv, 0.16, seed + 1) * 0.6
            k = np.clip((n - (0.55 - wear)) * 3, 0, 1)[..., None] * m[..., None] * 0.75
            cv.img = cv.img * (1 - k) + old * k
    return f


def lay_felt(back, seed=3):
    """The brim: dark at the crown, bent grey creases, rain marks, a rubbed pale edge with a sewn binding."""
    def f(cv):
        n = noise(cv, 0.22, seed)
        cv.mul(1 + 0.14 * n + 0.06 * noise(cv, 0.05, seed + 1))
        W.tint(cv, np.clip((cv.V - 0.60) / 0.40, 0, 1) ** 1.4, FELT_D, 0.6)
        W.tint(cv, np.clip(1 - cv.V / 0.50 + 0.45 * n, 0, 1), FELT_L, 0.30)
        r = random.Random(seed)
        lay = Image.new("RGBA", (cv.w, cv.h), (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        for _ in range(16 if back else 11):
            su = r.uniform(-0.94, 0.94) * cv.W / 2
            x0, y0 = cv.px(su, r.uniform(0.0, 0.25) * cv.H)
            x1, y1 = cv.px(su * 0.97 + r.uniform(-0.06, 0.06), r.uniform(0.5, 0.95) * cv.H)
            wd = max(1, int(r.uniform(0.006, 0.016) * cv.ppu))
            d.line((x0, y0, x1, y1), fill=(12, 11, 13, 160), width=wd)
            d.line((x0 + wd, y0, x1 + wd, y1), fill=(150, 144, 142, 30 if v3() else 80), width=max(1, wd // 2))
        for _ in range(5):
            x, y = cv.px(r.uniform(-0.9, 0.9) * cv.W / 2, r.uniform(0.2, 0.7) * cv.H)
            e = r.uniform(0.06, 0.13) * cv.ppu
            d.ellipse((x - e * 1.5, y - e, x + e * 1.5, y + e), outline=(170, 162, 152, 0 if v3() else 55), width=max(1, int(0.008 * cv.ppu)))
        U._composite(cv, lay)
        if v3():
            U.lay_band("bottom", 0.045, "#1E1B1D", FELT_L, motif="dots", motif_col="#5E5752", spacing=0.055, motif_size=0.14, lines=1)(cv)
            W.lay_edge_wear("#4A4442", 0.020, 0.45, seed + 1, edges=False)(cv)
            return
        U.lay_band("bottom", 0.045, "#4A4344", FELT_L, motif="dots", motif_col="#A59C92", spacing=0.055, motif_size=0.16, lines=1)(cv)
        W.lay_edge_wear("#938A82", 0.035, 0.75, seed + 1, edges=False)(cv)
    return f


def lay_crown():
    def f(cv):
        cv.mul(1 + 0.12 * noise(cv, 0.2, 5) + 0.05 * noise(cv, 0.05, 6))
        W.tint(cv, np.clip(1 - cv.V / 0.22, 0, 1), FELT_D, 0.6)
        n = noise(cv, 0.12, 121)
        W.tint(cv, np.exp(-((cv.V - 0.80) / 0.06) ** 2) * (0.7 + 0.6 * n), FELT_L, 0.75)  # the rubbed edge of the top
        W.tint(cv, np.clip((n - 0.2) * 1.4, 0, 1) * (cv.V < 0.75), FELT_L, 0.25)
        W.tint(cv, np.clip((cv.V - 0.86) / 0.14, 0, 1), FELT_D, 0.55)
    return f


def lay_quilt_line(sv, col=LINEN_D):
    def f(cv):
        s = (np.abs(cv.sv - sv) < 0.006) & (np.sin(cv.su * 2 * math.pi / 0.05) > -0.1)
        mix(cv, s * 0.7, col, False)
    return f


def lay_buttons(at, col="#8A9097"):
    """Pewter buttons at (su fraction of the half width, sv) with a worn buttonhole beside each."""
    def f(cv):
        def draw(d):
            for fr, sv in at:
                x, y = cv.px(fr * cv.half_at(sv), sv)
                q = 0.030 * cv.ppu
                d.line((x + q * 1.3, y, x + q * 3.0, y), fill=(14, 14, 16, 255), width=max(1, int(q * 0.35)))
                d.ellipse((x - q * 1.25, y - q * 1.1, x + q * 1.25, y + q * 1.45), fill=(14, 14, 16, 220))
                d.ellipse((x - q, y - q, x + q, y + q), fill=P.rgb8(P.hexf(col) * 0.75))
                d.ellipse((x - q * .75, y - q * .8, x + q * .5, y + q * .4), fill=P.rgb8(P.hexf(col) * 1.15))
        cv.overlay(draw, relief=0.7)
    return f


def lay_vial():
    """Pale water behind old glass: a waterline, a bright streak down each facet's edge."""
    def f(cv):
        fu = (cv.U * 7) % 1.0
        cv.img = np.where((cv.V < 0.66)[..., None], P.hexf("#7FA9B4") * (0.72 + 0.5 * cv.V)[..., None], P.hexf("#A9B7B8")[None, None, :])
        cv.mul(1 + 0.55 * np.exp(-((fu - 0.3) / 0.12) ** 2) - 0.22 * (fu > 0.85))
        cv.mul(1 - 0.35 * np.exp(-((cv.V - 0.66) / 0.02) ** 2))
    return f


CAPE_SUN = [0.0, 0.0, None]


def styles():
    cap = U.lay_highlight_cap(0.88)
    R = red()
    st = {}
    st["trousers"] = dict(col=TROUSER, weave=0.07, weave_period=0.03, diag=True, mottle=0.09, layers=[
        U.lay_linen_folds(0.2, 0.09), U.lay_creases(8, 0.4, 21, 0.20), U.lay_sewn_seams((0.0,), 0.6, 1.15),
        U.lay_ash_dust(0.18, 23, 0.0, "#756A5E"), cap])
    st["trousers_seat"] = dict(col=TROUSER, weave=0.07, weave_period=0.03, diag=True, mottle=0.09, density=0.6)
    st["neckcloth"] = dict(col=LINEN, weave=0.03, slub=0.05, mottle=0.06, layers=[
        W.lay_wrap_folds(((0.30, 0.2), (0.62, 0.2)), LINEN_D), U.lay_linen_folds(0.10, 0.10), Q.lay_grime("#857860", 0.35, 0.10, 5, 0.3), cap])
    st["neck_tab"] = dict(col=LINEN, weave=0.03, slub=0.05, mottle=0.06, density=0.8, layers=[
        U.lay_linen_folds(0.07, 0.12), Q.lay_grime("#857860", 0.4, 0.12, 6), cap])
    wool = dict(col=COAT, weave=0.055, weave_period=0.030, diag=True, slub=0.05, mottle=0.11, relief=0.5)
    wear = U.lay_ash_dust(0.20, 11, 0.3, COAT_L)
    st["coat_torso"] = dict(wool, density=0.8, layers=[U.lay_linen_folds(0.36, 0.10), wear, U.lay_sewn_seams((-0.5, 0.0, 0.5), 0.6, 1.25),
                                                       U.lay_creases(9, 0.35, 35, 0.2), cap])
    for side, s in (("Left", 1), ("Right", -1)):
        # su grows from the front edge to the vent on the left tail, the other way on the right one
        front = -s
        st["coat_tail_" + side] = dict(wool, fold_amount=0.34, ridge=0.9, density=1.05, layers=[
            U.lay_linen_folds(0.40, 0.09), wear, U.lay_gores("#2C2C33", (-0.30, 0.34), 0.11), U.lay_sewn_seams((-0.30, 0.34), 0.6, 1.3),
            U.lay_creases(9, 0.5, 39 + s, 0.20),
            U.lay_patch(-0.02 * s, 0.50, 0.24, 0.22, "#4B423C", 41 + s, 7.0 * s, LINEN_D) if s > 0 else wear,
            Q.lay_edge(R, 0.034, 0.95, bottom=False, stitch=None), Q.lay_edge(COAT_D, 0.055, 0.8, edges=False, stitch="#8D8C8E"),
            lay_buttons([(front * 0.80, sv) for sv in (0.62, 0.86, 1.10, 1.34, 1.58, 1.82)]),
            W.lay_turnback(front, 0.36, 0.60, R, RED_D), W.lay_turnback(s, 0.30, 0.50, R, RED_D),
            W.lay_road_dust(0.80, 0.55, 45 + s, MUD), W.lay_edge_wear("#8F8A84", 0.028, 0.5, 47), U.lay_frayed(49 + s, 0.04), cap])
    st["coat_lining"] = dict(col=R, weave=0.03, slub=0.03, mottle=0.10, fold_amount=0.35, density=0.45, edge_light=0.0, layers=[
        W.lay_bars([(q / 8, 0.012, RED_D) for q in range(1, 8)], "u"), W.lay_road_dust(0.5, 0.35, 51, MUD)])
    st["sleeve"] = dict(wool, fold_amount=0.42, ridge=0.7, layers=[
        U.lay_linen_folds(0.26, 0.09), wear, U.lay_sewn_seams((0.0,), 0.6, 1.25), U.lay_creases(7, 0.4, 49, 0.18), cap])
    st["panel"] = dict(col=PANEL, weave=0.06, slub=0.06, mottle=0.09, relief=0.5, layers=[
        U.lay_linen_folds(0.16, 0.12), Q.lay_edge(BRASS, 0.024, 0.75, bottom=False), lay_sun(0.0, 0.40, 0.125, BRASS, "#3A3024", wear=0.10),
        Q.lay_grime(MUD, 0.5, 0.4, 53), U.lay_frayed(55, 0.07), cap])
    st["panel_in"] = dict(col=PANEL_D, weave=0.05, mottle=0.08, edge_light=0.0)
    # steel
    pl = dict(kind="steel", col=STEEL, rim_col="#9AA0A6")
    st["breast"] = dict(pl, rim_w=0.034, density=1.25, layers=[
        Q.lay_hammer(3, 0.045, 0.15), Q.lay_wear(4, 34), Q.lay_dent(0.42, 0.30, 0.10, 0.7), Q.lay_rivets("all", 0.072, 0.17, 0.019, 5)])
    st["pauldron"] = dict(pl, rims=False, density=1.1, bright=0.0, layers=[
        Q.lay_rim(), Q.lay_hammer(9, 0.075, 0.12), Q.lay_wear(10, 34, dome=True), Q.lay_dent(0.35, 0.42, 0.11, 0.6),
        Q.lay_rivets("all", 0.080, 0.20, 0.023, 11)])
    st["lame"] = dict(pl, rim_w=0.022, layers=[Q.lay_hammer(12, 0.09, 0.08), Q.lay_wear(13, 8), Q.lay_rivets("edges", 0.055, 0.09, 0.018, 14)])
    st["steel_in"] = dict(kind="steel", col="#3A3D42", rims=False, grime=0.5, density=0.3)
    st["sun"] = dict(kind="brass", col=BRASS, patina=0.25, density=1.5)
    st["clasp"] = dict(kind="brass", col=BRASS_L, patina=0.2, density=1.6)

    def boss(cv):
        cv.img = np.where((cv.V > 0.62)[..., None], P.hexf("#7E2226")[None, None, :], cv.img)
        cv.mul(1 - 0.5 * np.exp(-((cv.V - 0.62) / 0.05) ** 2))
    st["sun_boss"] = dict(kind="brass", col=BRASS_L, patina=0.15, density=1.6, layers=[boss])
    st["iron"] = dict(kind="silver", col="#8B9198", tarnish=0.40)
    st["chain_hip"] = dict(kind="silver", col="#A6ACB2", tarnish=0.25, density=2.0, layers=[
        lambda cv: cv.mul(0.55 + 0.55 * np.abs(np.sin(cv.V * 22 * math.pi)))])
    st["chainlinks"] = dict(kind="silver", col="#8E949B", tarnish=0.3, layers=[U.engrave_links()])
    # leather
    lea = dict(kind="leather", col=LEATHER)
    st["strap"] = dict(lea, density=0.9, layers=[U.lay_scuffs(0.18, 31), Q.lay_stitches()])
    st["belt"] = dict(lea, density=1.1, layers=[U.lay_scuffs(0.22, 33), Q.lay_stitches(LINEN_D, 0.030), U.lay_creases(12, 0.3, 34, 0.12)])
    st["tongue"] = dict(lea, density=1.0, layers=[U.lay_scuffs(0.20, 35), Q.lay_stitches(LINEN_D, 0.026)])
    st["hat_belt"] = dict(kind="leather", col="#4E382D", density=1.2, layers=[
        U.lay_scuffs(0.24, 36), Q.lay_stitches(LINEN_D, 0.040), U.lay_creases(12, 0.5, 37, 0.14)])
    st["sheath"] = dict(kind="leather", col="#523B2D", layers=[U.lay_scuffs(0.25, 38)])
    st["book"] = dict(kind="leather", col="#5A2A22", density=1.0, layers=[U.lay_scuffs(0.25, 39, "#8A5440")])

    def cover(d, x, y, q):
        c = P.rgb8(P.hexf(BRASS))
        a, b, w = q * 0.90, q * 1.12, max(2, int(q * 0.05))
        d.rectangle((x - a, y - b, x + a, y + b), outline=P.rgb8(P.hexf(BRASS_D)), width=w)
        for sx in (-1, 1):
            for sy in (-1, 1):
                d.polygon([(x + sx * a, y + sy * b), (x + sx * (a - q * .34), y + sy * b), (x + sx * a, y + sy * (b - q * .34))], fill=c)
        for k in range(16):
            an = math.pi * k / 8
            ln = q * (0.52 if k % 2 == 0 else 0.33)
            d.line((x, y, x + math.cos(an) * ln, y + math.sin(an) * ln), fill=c, width=max(2, int(q * 0.07)))
        d.ellipse((x - q * .17, y - q * .17, x + q * .17, y + q * .17), fill=c)
    st["book_front"] = dict(kind="leather", col="#5A2A22", density=1.7, layers=[U.lay_scuffs(0.25, 40, "#8A5440"), U.cells(cover)])
    st["pages"] = dict(col="#C2B492", weave=0.0, mottle=0.08, layers=[
        lambda cv: cv.mul(1 + 0.16 * np.sin(cv.U * cv.w * 0.45) * np.sin(cv.U * cv.w * 0.17 + 1))])
    st["stake"] = dict(col=WOOD, weave=0.0, mottle=0.14, density=1.2, layers=[
        lambda cv: cv.mul(1 + 0.20 * np.sin(cv.U * 2 * math.pi * 9 + 2.5 * noise(cv, 0.1, 5)) * (0.6 + 0.4 * noise(cv, 0.2, 6))),
        lambda cv: mix(cv, np.clip((cv.V - 0.86) / 0.10, 0, 1) * (0.7 + 0.5 * noise(cv, 0.03, 7)), WOOD_D)])
    st["cork"] = dict(col="#A98C5E", weave=0.0, mottle=0.18)
    st["vial"] = dict(col="#9DB4BC", weave=0.0, mottle=0.05, density=1.8, edge_light=0.0, layers=[lay_vial()])
    st.update({k: v for k, v in U.styles("v2").items() if k.startswith("note2")})
    st["seal"] = dict(col="#8E2B26", weave=0.0, mottle=0.12, density=1.8, layers=[U.lay_wax_seal()])
    st["boot"] = dict(kind="leather", col="#352A26", layers=[U.lay_scuffs(0.26, 65, "#7C6552"), W.lay_road_dust(0.45, 0.5, 81, MUD)])
    st["boot_shaft"] = dict(kind="leather", col="#3B2E29", layers=[U.lay_scuffs(0.24, 67, "#7C6552"), U.lay_creases(9, 0.6, 68, 0.2)])
    st["boot_cuff"] = dict(kind="leather", col="#4A382F", layers=[U.lay_scuffs(0.16, 70), Q.lay_stitches(LINEN_D, 0.03)])
    st["gauntlet"] = dict(kind="leather", col="#46332A", density=1.1, layers=[
        U.lay_scuffs(0.26, 43), U.lay_creases(7, 0.5, 44, 0.16), Q.lay_stitches(LINEN_D, 0.045), U.lay_sewn_seams((-0.5, 0.5), 0.55, 1.2)])
    st["glove"] = dict(kind="leather", col="#352825", density=0.9, layers=[U.lay_scuffs(0.22, 45), U.lay_creases(8, 0.6, 46, 0.18)])
    # the red cloth
    st["cape"] = dict(col=R, weave=0.08, weave_period=0.03, diag=True, slub=0.03, mottle=0.13, fold_amount=0.40, ridge=0.8, relief=0.5,
                      density=1.2, layers=[
        U.lay_linen_folds(0.28, 0.05), U.lay_creases(11, 0.4, 51, 0.13), U.lay_sewn_seams((-0.42, 0.42), 0.62, 1.15),
        fade_cloth(53, 0.34), Q.lay_threads(7, 0.14), Q.lay_grime("#46221F", 0.5, 0.26, 59),
        U.lay_patch(-0.9, 0.42, 0.24, 0.22, "#6A3A34", 61, 9.0, LINEN_D),
        lay_sun(CAPE_SUN[0], CAPE_SUN[1], 0.400, "#C0A06A", "#3E1416", wear=0.10, M=CAPE_SUN[2]),
        Q.lay_edge("#2A2529", 0.055, 0.92, stitch="#B0A08A"), W.lay_edge_wear("#A0807A", 0.022, 0.55, 62), cap])
    st["cape_lining"] = dict(col="#2F2427" if v3() else "#3A2D30", weave=0.05, slub=0.03, mottle=0.1, fold_amount=0.4, edge_light=0.0)
    st["collar"] = dict(col=R, weave=0.07, weave_period=0.03, diag=True, slub=0.03, mottle=0.12, relief=0.5, density=1.3, layers=[
        U.lay_linen_folds(0.20, 0.07), U.lay_creases(9, 0.5, 63, 0.12), fade_cloth(64, 0.25), lay_quilt_line(0.20, "#C9A98C"),
        Q.lay_edge("#2A2529", 0.055, 0.92, bottom=False, top=True, stitch="#B0A08A"), W.lay_edge_wear("#A0807A", 0.0, 0.0, 65), cap])
    st["collar_in"] = dict(col=("#4B1C20" if v3() else "#5A2226") if red_override is None else R, weave=0.02, slub=0.02, mottle=0.08, fold_amount=0, density=0.75, edge_light=0.0, layers=[
        U.lay_sewn_seams((-0.6, -0.2, 0.2, 0.6), 0.65, 1.2)])
    # the hat
    fb = dict(col=FELT, weave=0.0, slub=0.03, mottle=0.10, fold_amount=0, relief=0.5, edge_light=0.0)
    st["brim_back"] = dict(fb, density=1.3, layers=[lay_felt(True, 103), cap])
    st["brim_front"] = dict(fb, density=1.0, layers=[lay_felt(False, 107), cap])
    st["brim_under"] = dict(col="#252227", weave=0, slub=0.03, mottle=0.12, density=0.42, edge_light=0.0, layers=[
        W.lay_edge_wear(FELT_L, 0.05, 0.3 if v3() else 0.5, 109, edges=False)])
    st["crown"] = dict(fb, density=1.15, layers=[lay_crown(), cap])
    for v in st.values():
        v.setdefault("layers", [])
    return st


def fade_cloth(seed=5, amount=0.42):
    """Sun-faded wool: the ridges of the folds bleached, uneven (toward the cloth's own light, so a dye keeps it)."""
    def f(cv):
        lum = cv.img.mean(axis=2)
        r = lum / max(1e-3, float(lum.mean()))
        n = noise(cv, 0.4, seed) * 0.5 + noise(cv, 0.1, seed + 1) * 0.3
        m = np.clip((r - 1.05) * 3.0 + 0.20 * n, 0, 1) * amount
        if red_override:
            cv.mul(1 + 0.25 * m)
        else:
            mix(cv, m, RED_L)
    return f


# ---------------------------------------------------------------------------------------------------------------
# outfit


def outfit(body):
    K.CFG["glow"], K.CFG["neon"] = [], []
    base, ct = legs(), coat()
    al = {p.name: p for p in base + ct}

    def rad(q):
        return Vector((q.x, q.y, 0)).normalized()

    def fit(name, parts, out_dir, reach, tol, poses=("rest", "walk", "run")):
        p = al[name]
        wt = p.weights if callable(p.weights) else U.w_fixed({p.weights: 1.0})
        n = K.push_out_body(p.rows, K.pose_frames(body, parts, poses), wt, out_dir, reach=reach, tol=tol)
        print(f"  {name}: points moved", n)
    leg = ("LeftUpperLeg", "RightUpperLeg", "LeftLowerLeg", "RightLowerLeg")
    for sd, sx in (("Left", 1.0), ("Right", -1.0)):
        fit("sleeve_" + sd, ("UpperTorso", sd + "UpperArm"), Vector((sx, 0, 0)), 0.2, 0.008)
        fit("trousers_" + sd, ("LowerTorso", sd + "UpperLeg", sd + "LowerLeg"),
            lambda q, sx=sx: Vector((q.x - sx * 0.34, q.y, 0)).normalized(), 0.12, 0.01)
        fit("coat_tail_" + sd, ("LowerTorso",) + leg, rad, 0.20, 0.0)
    fit("coat_torso", ("UpperTorso", "LeftUpperArm", "RightUpperArm"), lambda q: Vector((-math.copysign(1, q.x), 0, 0)), 0.16, 0.01)
    fit("trousers_seat", ("LowerTorso",) + leg, rad, 0.12, 0.008)
    fit("panel", ("LowerTorso",) + leg, rad, 0.24, 0.0)
    fit("neckcloth", ("UpperTorso",), rad, 0.2, 0.0, ("rest",))
    br = breastplate()
    K.push_out_body(br[0].rows, K.pose_frames(body, ("UpperTorso", "LeftUpperArm", "RightUpperArm")), torso_w,
                    lambda q: Vector((-math.copysign(1, q.x), -0.3, 0)).normalized(), reach=0.10, tol=0.008)
    cp = cape()
    fr = K.pose_frames(body, (), ("rest", "walk", "run", "run2"))
    for sd, sx in (("Left", 1.0), ("Right", -1.0)):
        print("  cape off the sleeve:", clear_sleeve(cp[0], al["sleeve_" + sd], fr, sx))
    pcs = base + ct + br + pauldron() + belt() + cp + collar(K.head_bvh(body)) + boots_gloves(body) + hat()
    CAPE_SUN[:] = Q.grid_frame(cp[0], cape_pt(90, 0.92), 0.50)
    for p in pcs:
        p.measure()
        if p.double and callable(p.weights):
            p.weights = Q.shell_weights(p)
    return pcs


def clear_sleeve(cp, sleeve, fr, sx):
    """The capelet pushed off the swinging sleeve on one side (Q.clear_of works on the left: mirrored for the right)."""
    if sx > 0:
        return Q.clear_of(cp.rows, cape_w, [sleeve], fr, Vector((0.85, 0.0, 1.25)))
    flip = Matrix.Diagonal((-1, 1, 1))

    def sw(w):
        return {("Right" + b[4:] if b.startswith("Left") else "Left" + b[5:] if b.startswith("Right") else b): v for b, v in w.items()}

    class Twin:
        rows = [[flip @ q for q in row] for row in sleeve.rows]

        @staticmethod
        def weights(q):
            return sw(sleeve.weights(flip @ q))
    f4 = flip.to_4x4()
    fr2 = [(b, {k: f4 @ m @ f4 for k, m in sw(mats).items()}) for b, mats in fr]
    rows = [[flip @ q for q in row] for row in cp.rows]
    n = Q.clear_of(rows, cape_w, [Twin], fr2, Vector((0.85, 0.0, 1.25)), margin=0.035)
    cp.rows = [[flip @ q for q in row] for row in rows]
    return n


TITLES = {"v1a": "Pogromca v1a - rowne rondo, czerwona pelerynka przez oba barki do bioder, odrzucona nad stala",
          "v1b": "Pogromca v1b - rondo podpiete z prawej, polpeleryna z lewego barku do kolana",
          "v2": "Pogromca v2 - kapelusz lowcy z klamrami, czerwona pelerynka ze stojacym kolnierzem i sloncem",
          "v3": "Pogromca v3 - jak v2, ciemniejsza matowa czerwien, czarny filc, mniejszy naramiennik"}
LAYER_NAMES = {
    "L1_Spodnie": "welniane spodnie, lniana chusta pod szyja z dwoma koncami",
    "L2_Plaszcz": "dlugi czarny plaszcz z czerwona podszewka (dwie poly, rozciecie z tylu, wywiniete rogi), rekawy, szary pas z przodu",
    "L3_Pancerz": "stalowy napiersnik z osmioramiennym sloncem, paski, prawy naramiennik z dwiema folgami",
    "L4_Pas": "pas z klamra, ksiega na paskach, trzy fiolki, trzy kolki w pochwie, pismo z pieczecia, lancuch",
    "L5_Peleryna": "czerwona pelerynka z haftowanym sloncem, stojacy kolnierz, dwie zapinki z lancuszkami",
    "L6_Buty": "buty z paskami, rekawice z szerokim mankietem",
    "L7_Kapelusz": "kapelusz (sztywna ozdoba glowy, wagi Head)"}


# ---------------------------------------------------------------------------------------------------------------
# build


SHOTS = {  # pose, yaw, centre z, ortho scale, pitch (z of the view direction)
    "front": ("rest", 0, 0.65, 6.2, 0.18), "three": ("rest", -35, 0.65, 6.2, 0.18), "side": ("rest", -90, 0.65, 6.2, 0.18),
    "back": ("rest", 180, 0.65, 6.2, 0.18), "back3": ("rest", 145, 0.65, 6.2, 0.18), "back4": ("rest", 215, 0.65, 6.2, 0.18),
    "runf": ("run", -30, 0.65, 6.2, 0.18), "runs": ("run", -90, 0.65, 6.2, 0.18), "runb": ("run", 160, 0.65, 6.2, 0.18),
    "runs2": ("run", 90, 0.65, 6.2, 0.18), "runb2": ("run", 205, 0.65, 6.2, 0.18), "walkb": ("walk", 180, 0.65, 6.2, 0.18),
    "r2b": ("run2", 180, 0.65, 6.2, 0.18), "r2s": ("run2", 90, 0.65, 6.2, 0.18), "r2s2": ("run2", -90, 0.65, 6.2, 0.18),
    "zcape": ("run", 90, 0.9, 3.0, 0.18), "zcape2": ("run", 180, 0.9, 3.0, 0.18), "zfeet": ("rest", -35, -1.6, 1.9, 0.3),
    "pcam": ("walk", 165, 0.65, 6.2, 0.70), "zhat": ("rest", 160, 2.75, 3.2, 0.45), "zhatf": ("rest", -30, 2.75, 3.2, 0.12),
    "zchest": ("rest", -20, 1.2, 2.9, 0.15), "zbelt": ("rest", -45, 0.0, 2.4, 0.2), "zbeltb": ("rest", 150, 0.0, 2.4, 0.2),
    "r2z": ("run2", 180, 1.0, 2.4, 0.18), "r2z2": ("run2", 205, 0.4, 2.4, 0.18),
    "zbeltb2": ("rest", 210, 0.0, 2.4, 0.2), "zneck": ("rest", 0, 1.9, 2.4, 0.05), "zcoat": ("run", -60, -0.7, 2.8, 0.18),
}


def set_pose(body, name):
    """The kit's poses + "run2": the other half of the stride (every limb mirrored)."""
    ZK.set_pose(body, "run" if name == "run2" else name)
    if name == "run2":
        pb = body.arm.pose.bones
        for limb in ("UpperLeg", "LowerLeg", "UpperArm", "LowerArm"):
            a, b = pb["Left" + limb], pb["Right" + limb]
            a.matrix_basis, b.matrix_basis = b.matrix_basis.copy(), a.matrix_basis.copy()
        bpy.context.view_layer.update()


def quick_shots(body, path, names):
    cam = K.setup_scene((400, 560), 12)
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
    sheet = Image.new("RGB", (400 * n, 560 * math.ceil(len(ims) / n)))
    for i, im in enumerate(ims):
        sheet.paste(im, (400 * (i % n), 560 * (i // n)))
    sheet.save(path)


def paint(pcs, density, mask=True):
    """(albedo, height, dye mask): the mask from painting again with two greys as the red: where only the red moved,
    the pixel is dyed."""
    global red_override
    albedo, height = K.paint_atlas(pcs, styles(), density)
    if not mask:
        return albedo, height, None
    res = []
    for c in ("#5A5A5A", "#8E8E8E"):
        red_override = c
        res.append(K.paint_atlas(pcs, styles(), density)[0].mean(axis=2))
    red_override = None
    return albedo, height, np.clip((res[1] / np.maximum(res[0], 0.02) - 1.0) / (0x8E / 0x5A - 1.0), 0, 1)


def check_layers(body, objs):
    """Cloth through cloth: pairs of pieces whose triangles cut each other in the rest, the walk and the run (pieces
    sewn, strapped or pinned together on purpose are left out)."""
    big = ("coat_torso", "coat_tail_", "sleeve_", "cape", "collar", "panel", "trousers_", "breast", "pauldron", "lame_", "gauntlet_L",
           "gauntlet_R", "book_c", "sheath", "stake_", "vial_", "brim_", "boot_shaft", "boot_cuff")
    sewn = ({"cape", "collar"}, {"coat_torso", "coat_tail_Left"}, {"coat_torso", "coat_tail_Right"}, {"coat_torso", "sleeve_Left"},
            {"coat_torso", "sleeve_Right"}, {"coat_tail_Left", "coat_tail_Right"}, {"pauldron", "pauldron_strap"}, {"breast", "pauldron_strap"})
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
                if name.startswith(big):
                    trees[name] = K.BVHTree.FromPolygons(vs, [f for f in polys if int(a) <= f[0] < int(b)])
            ev.to_mesh_clear()
        names = sorted(trees)
        for i, a in enumerate(names):
            for b in names[i + 1:]:
                if {a, b} not in sewn and a.rstrip("_012") != b.rstrip("_012") and not (a[:5] == b[:5]):
                    n = len(trees[a].overlap(trees[b]))
                    if n:
                        out[f"{pose}:{a}x{b}"] = n
    K.set_pose(body, "rest")
    print("  LAYERS", sum(out.values()), dict(sorted(out.items(), key=lambda kv: -kv[1])[:40]))
    return out


def beside(body, objs, others, path):
    """The comparison board: the old skin (png with {v} for przod / tyl), this outfit, another outfit (GLB), from the
    front and from the back (after baza_kaplan.py)."""
    cam = K.setup_scene((520, 640), 28)
    cam.data.ortho_scale = 6.3
    head = body.parts["Head"]

    def views():
        out = []
        for yaw in (-30.0, 150.0):
            y = math.radians(yaw)
            d = Vector((math.sin(y), -math.cos(y), 0.18)).normalized()
            cam.location = Vector((0, 0, 0.75)) + d * 12
            cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
            out.append(K.render_to(path + ".t.png"))
        return out
    cols = [("Pogromca (nowy)", views())]
    for item in others:
        name, src = item.split("=", 1)
        if "{v}" in src:
            ims = []
            for v, ref in zip(("przod", "tyl"), cols[0][1]):
                im = Image.open(src.replace("{v}", v)).convert("RGBA")
                im = im.crop(im.getbbox())
                k = 0.62 * ref.height / im.height
                im = im.resize((int(im.width * k), int(im.height * k)), Image.LANCZOS)
                bg = Image.new("RGB", ref.size, ref.getpixel((5, 5)))
                bg.paste(im, ((bg.width - im.width) // 2, int(0.86 * bg.height) - im.height), im)
                ims.append(bg)
        else:
            shown = [ob for ob in list(body.parts.values()) + objs if ob is not head]
            for ob in shown:
                ob.hide_render = True
            had = set(bpy.data.objects)
            bpy.ops.import_scene.gltf(filepath=src)
            new = [ob for ob in bpy.data.objects if ob not in had]
            for ob in new:
                if ob.type == "MESH" and ob.name.startswith("Icosphere"):
                    ob.hide_render = True
            ims = views()
            for ob in new:
                bpy.data.objects.remove(ob, do_unlink=True)
            for ob in shown:
                ob.hide_render = False
        cols.append((name, ims))
    cols.insert(0, cols.pop(1))
    w, h = cols[0][1][0].size
    sheet = Image.new("RGB", (w * len(cols), h * 2 + 34), (34, 38, 48))
    for i, (name, ims) in enumerate(cols):
        ImageDraw.Draw(sheet).text((i * w + 10, 10), name, fill=(230, 226, 214))
        for j, im in enumerate(ims):
            sheet.paste(im, (i * w, 34 + j * h))
    sheet.save(path)


def build(variant, templates, out, a):
    global VARIANT
    VARIANT = variant
    if v3():
        polish()
    G.ROW_UNIFORM = True
    lclib.clear()
    os.makedirs(out, exist_ok=True)
    body = cialo_b.build(templates)
    ZK.add_cape_bones(body, CAPE_CHAIN)
    ZK.CAPE_SWING.clear()
    ZK.CAPE_SWING.update(CAPE_SWING)
    K.set_pose = set_pose
    pcs = outfit(body)
    K.CFG.update({"bg": COAT_D, "shadow_prefixes": ("chain_", "clasp", "sun_boss", "belt_buckle", "warrant_seal"), "shadow_rims": (),
                  "receivers": ("L2_Plaszcz", "L3_Pancerz", "L4_Pas", "L5_Peleryna"),
                  "title_roblox": f"Pogromca {variant} - tylko mapy Roblox (kolor, normal, MR)"})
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
    atlas_img = K.to_image("pg_albedo", albedo)
    ao_img = bpy.data.images.new("pg_ao", ATLAS, ATLAS, alpha=False, float_buffer=False)
    ao_img.colorspace_settings.name = "Non-Color"
    layers = {}
    for p in pcs:
        layers.setdefault(p.layer, []).append(p)
    nrm_img = bpy.data.images.load(save(K.normal_map(height), "normal.png"))
    nrm_img.colorspace_settings.name = "Non-Color"
    em_img = bpy.data.images.new("pg_em", 8, 8, alpha=False)
    mr_img = bpy.data.images.new("pg_mr", K.PROP_SIZE, K.PROP_SIZE, alpha=False)
    mats = K.make_layer_materials(sorted(layers), atlas_img, mr_img, em_img, ao_img, nrm_img)
    objs, tris = [], {}
    for lname in sorted(layers):
        mats[lname].name = "Pogromca_" + lname
        ob, t = G.make_object(lname, layers[lname], ATLAS, K.SLOTS, [mats[lname]], body.arm)
        objs.append(ob)
        tris[lname] = t
    total = sum(tris.values())
    print(f"[{variant}] triangles {tris}  total {total}")
    ix = {s: k for k, s in enumerate(K.SLOTS)}
    print("   biggest", sorted(((sum(len(f) - 2 for f in G.build_piece(p, ATLAS, ix)[1]), p.name) for p in pcs), reverse=True)[:14])
    mr, _ = K.property_maps(pcs, objs)
    mr2 = bpy.data.images.load(save(mr, "mr.png"))
    mr2.colorspace_settings.name = "Non-Color"
    clip = {} if quick else K.check_clipping(body, objs)
    cuts = check_layers(body, objs) if a.layers or not quick else {}
    K.bake_ao(objs, ao_img, 4 if quick else 12 if a.fast else 32)
    ao = K.read_image(ao_img)[..., 0]
    aoa = np.where(ao < 0.999, ao, 1.0)
    shade = 0.45 + 0.55 * np.clip(aoa, 0, 1) ** 0.9
    sb = np.clip(K.blur(aoa, 2.0), 0, 1)
    for p in pcs:  # cloth: a soft AO (a full one reads as dirt, and black cloth goes dead)
        for rect, slot in ((p.rect, p.slot), (p.rect_in, (p.double or {}).get("slot"))):
            if rect is not None and slot in ("linen", "silk"):
                x, y, w, h = [int(v) for v in rect]
                sl = (slice(max(0, y - 4), y + h + 4), slice(max(0, x - 4), x + w + 4))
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
    if quick:
        quick_shots(body, os.path.join(out, f"{variant}_shots.png"), a.shots.split(","))
        return
    bpy.ops.object.select_all(action="DESELECT")
    for name, ob in body.parts.items():
        ob.select_set(name != "Head")  # the repo is public: no Roblox template mesh
    for ob in objs + [body.arm]:
        ob.select_set(True)
    bpy.ops.export_scene.gltf(filepath=os.path.join(out, f"{variant}_pogromca.glb"), export_format="GLB", use_selection=True,
                              export_animations=False)
    rects = {r_ for p in pcs for r_ in (p.rect, p.rect_in if p.double else None) if r_ is not None}
    result = {"tris": tris, "total": total, "density": density, "clip": clip, "cuts": cuts, "widths": K.silhouette_widths(objs),
              "trunk": U.trunk_widths(objs), "use": round(sum(r_[2] * r_[3] for r_ in rects) / float(ATLAS * ATLAS), 3)}
    with open(os.path.join(out, f"{variant}_pomiary.json"), "w", encoding="utf-8") as fh:
        json.dump(measurements(variant, result), fh, ensure_ascii=False, indent=2)
    print("  CLIP", {f"{k[0]}:{k[1]}>{k[2]}": v for k, v in sorted(clip.items(), key=lambda q: -q[1])})
    if a.no_render:
        return
    K.sheet_render(body, out, f"{variant}_widoki.png", TITLES[variant])
    ims = []
    for yaw, tgt in ((-28.0, Vector((0, -0.1, 1.45))), (155.0, Vector((0, 0.2, 1.40)))):
        K.closeup_render(out, "_c.png", yaw, tgt, 7.9)
        ims.append(Image.open(os.path.join(out, "_c.png")).convert("RGB"))
        os.remove(os.path.join(out, "_c.png"))
    sheet = Image.new("RGB", (1800, 1000))
    for i, im in enumerate(ims):
        sheet.paste(im, (900 * i, 0))
    sheet.save(os.path.join(out, f"{variant}_zblizenie.png"))
    K.player_render(body, out, f"{variant}_kamera_gracza.png", 165.0, "kamera gracza: zza plecow, 35 st., 35 studow, chod")
    if a.brief:
        return
    K.player_render(body, out, f"{variant}_kamera_przod.png", -30.0, "kamera gracza: z przodu, 35 st., 35 studow, chod")
    Q.strip_lights()
    Q.sliders_render(body, objs, out, f"{variant}_suwaki.png")
    Q.strip_lights()
    Q.hair_weapon_render(body, objs, out, f"{variant}_wlosy_bron.png")
    if a.obok:
        Q.strip_lights()
        beside(body, objs, a.obok.split(","), os.path.join(out, f"{variant}_obok.png"))
    Q.strip_lights()
    K.roblox_render(body, out, mats, f"{variant}_roblox_mapy.png")


def measurements(variant, r):
    by = {pose: sum(v for k, v in r["clip"].items() if k[0] == pose) for pose in ("rest", "walk", "run")}
    lay = {pose: sum(v for k, v in r["cuts"].items() if k.startswith(pose)) for pose in ("rest", "walk", "run")}
    return {
        "rzecz": "postac.pogromca", "wersja": variant, "cialo": "postac.cialo_b v3",
        "trojkaty_warstwy": r["tris"], "trojkaty_razem": r["total"],
        "limity": {"stroj": 12000, "cel": "9000-11000", "warstwa": 4000, "ozdoba_glowy": 1500},
        "w_limicie": r["total"] <= 12000 and max(r["tris"].values()) <= 4000 and r["tris"]["L7_Kapelusz"] <= 1500,
        "warstwy": LAYER_NAMES,
        "materialy": {"czerwona welna (barwiona)": RED, "czarna welna plaszcza": COAT, "filc kapelusza": FELT, "skora": LEATHER,
                      "stal": STEEL, "stary mosiadz": BRASS, "len": LINEN, "szary len": PANEL, "drewno": WOOD},
        "akcesoria": ["ksiega na dwoch paskach", "3 fiolki", "3 kolki w pochwie", "pismo z pieczecia", "lancuch przy pasie",
                      "2 zapinki z lancuszkami", "2 klamry i odznaka na kapeluszu", "chusta pod szyja", "rekawice z mankietem"],
        "neon": "brak", "pointlight": "brak", "kosci_peleryny": [b[0] for b in CAPE_CHAIN],
        "tekstury": {"atlas": 1024, "normal": 1024, "mr": 512, "maska": 1024, "wykorzystanie_atlasu": r["use"]},
        "gestosc_px_na_stud": round(r["density"], 1), "szerokosci_studs": r["widths"], "szerokosci_bez_rak_studs": r["trunk"],
        "przebicia": {"metoda": "wierzcholki stroju w ciele glebiej niz 0.012; spoczynek, chod, bieg", **by,
                      "elementy": {f"{k[0]}:{k[1]}>{k[2]}": v for k, v in sorted(r["clip"].items(), key=lambda q: -q[1])}},
        "warstwa_w_warstwe": {"metoda": "pary przecinajacych sie trojkatow roznych czesci (bez zszytych i przypietych)", **lay,
                              "pary": r["cuts"]}}


def main():
    import argparse

    ap = argparse.ArgumentParser()
    ap.add_argument("--templates", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--variant", default=VARIANT)
    ap.add_argument("--shots", default="", help="names from SHOTS: quick views, no checks")
    ap.add_argument("--layers", action="store_true", help="with --shots: also the layer check")
    ap.add_argument("--fast", action="store_true")
    ap.add_argument("--brief", action="store_true", help="the sheet, the close-ups and the player's camera only")
    ap.add_argument("--no-render", action="store_true")
    ap.add_argument("--obok", default="", help="label=file.png with {v} | file.glb, comma separated")
    a = ap.parse_args()
    build(a.variant, a.templates.rstrip("/") + "/", a.out, a)


if __name__ == "__main__":
    main()
