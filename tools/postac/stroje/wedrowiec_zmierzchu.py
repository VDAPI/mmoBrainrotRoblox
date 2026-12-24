"""Outfit "Wedrowiec zmierzchu" (postac.wedrowiec_zmierzchu): the dusk wanderer, a skin for every class (the old
outfit_lc_wanderer_indigo) on body B v3 (tools/postac/cialo_b.py).

Signature (read from the player's camera, behind and above): a wide hat of plaited straw, old, out of shape and frayed at
the rim, and the long red sash knotted at the back, its two tails down to the calves. Under them unevenly dyed indigo with
white cotton edges and a wave pattern on the sleeves and the hem.

Layers (one 1024 atlas; L6_Mata and L8_Kapelusz are rigid, the sash's tails hang on two bones, the rest is layered clothing):
  L1_Spodnia     white under-robe, pale front panel, trousers, forearm wraps
  L2_Szata       the indigo robe crossed in front, its white collar bands, wide sleeves with waves
  L3_Kamizela    the quilted over-vest with stiff shoulder flaps, tucked into the sash, its skirts below it
  L4_Szarfa      the red sash wound twice, cord, knot, bow (UpperTorso / LowerTorso)
  L5_Konce       the two long tails (bones PasTail -> PasTailEnd)
  L6_Mata        the rolled rush mat on a rope
  L7_Nogi        leg wraps, split-toed socks, straw sandals
  L8_Kapelusz    the hat (rigid, Head)
  L9_Drobiazgi   the medicine box on its cord, a gourd, spare straw sandals

Versions:
  v1a  a low wide hat with a broken rim, the mat across the shoulder blades, tails down the middle (built like v2 today)
  v1b  a deep bell-shaped hat, the mat hanging at the right hip, one big loop, tails to one side
  v2   v1a developed
  v3   (default) the last polish before the game (R14): the brim lifted over the face, the chin cord along the cheeks,
       lighter and warmer straw with quieter stitches, softer front skirts, the broken rim clear of a staff on the back

The dye mask (vN_maska.png, white = dyed) is the indigo cloth: robe, sleeves and vest.

CLI: /tmp/bpyenv/bin/python -I tools/postac/stroje/wedrowiec_zmierzchu.py --templates DIR --out DIR --variant v2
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
import uczen_akademii as U  # noqa: E402
import wedrowiec as W  # noqa: E402
import wedrowiec_zmierzchu_kit as Q  # noqa: E402
import wedrowiec_zmierzchu_paint as E  # noqa: E402
from wedrowiec_zmierzchu_kit import strip, stud, tube  # noqa: E402
from uczen_akademii import G, K, P, Piece, X, Y, Z, interp, lerp, ss, torso_w  # noqa: E402

ATLAS = K.ATLAS
VARIANT = "v3"

# --- palette: greyed indigo, bone-white cotton, old straw; one accent (madder red); wood ---------------------------
INDIGO0, INDIGO0_D, INDIGO0_L = "#3B435A", "#1F2637", "#717B8C"
WHITE, WHITE_D = "#CFC7B2", "#8E8672"
STITCH = "#B4B5AF"
GREY, GREY_D = "#5E626E", "#3C404C"  # the pale under-robe
TROUSER = "#343643"
RED, RED_D, RED_L = "#86342C", "#481C1B", "#AC5C4B"
STRAW = ("#3A3021", "#968A6C", "#C4BA9C", "#6B604A")  # seam, body, bleached, old
STRAW3 = ("#4A3B22", "#B09A66", "#D8C692", "#84703F")  # v3: lighter and warmer
RUSH = ("#3A3420", "#928A5E")
WOOD, WOOD_D = "#6E4A30", "#3E2819"
MUD = "#7B6F62"
dye = None  # a grey used in place of the indigo when the dye mask is painted

K.SLOT_PROPS["linen"] = (0.95, 0.0, 0.0, 0.0)
K.SLOT_PROPS["silk"] = (0.86, 0.0, 0.0, 0.0)
K.SLOT_PROPS["leather"] = (0.68, 0.0, 0.0, 0.0)
for s_, r_ in (("straw", 0.90), ("wood", 0.62)):
    if s_ not in K.SLOTS:
        K.SLOTS.append(s_)
    K.SLOT_PROPS[s_] = (r_, 0.0, 0.0, 0.0)

# the sash's tails: two bones
TAIL = [("PasTail", Vector((0.0, 0.56, 0.42)), Vector((0.0, 0.74, -0.42))),
        ("PasTailEnd", Vector((0.0, 0.74, -0.42)), Vector((0.0, 0.88, -1.40)))]
SWING = {"rest": {}, "walk": {"PasTail": (15, 3), "PasTailEnd": (10, -4)}, "run": {"PasTail": (62, 5), "PasTailEnd": (-30, -9)}}


def _shade(k):
    return "#%02X%02X%02X" % tuple(min(255, int(int(dye[i:i + 2], 16) * k)) for i in (1, 3, 5))


def indigo():
    return (dye, _shade(0.58), _shade(1.65)) if dye else (INDIGO0, INDIGO0_D, INDIGO0_L)


def pal():
    n = indigo()
    return {"main": n[0], "main_d": n[1], "main_l": n[2], "thread": WHITE, "acc": RED, "acc_d": RED_D, "acc_l": RED_L,
            "hat": n[0], "hat_d": n[1], "hat_l": n[2]}


U.pal = W.pal = pal


def v3():
    return VARIANT not in ("v1a", "v1b", "v2")


def is_b():
    return VARIANT == "v1b"


# ---------------------------------------------------------------------------------------------------------------
# the robe

SK_Z = [0.56, 0.20, -0.065, -0.36, -0.66, -0.94, -1.20]
SK_A = [0.712, 0.756, 0.814, 0.892, 0.966, 1.030, 1.086]
SK_B = [0.450, 0.490, 0.546, 0.612, 0.668, 0.716, 0.756]
SK_CY = [0.0, 0.0, 0.01, 0.02, 0.03, 0.04, 0.05]
SK_AMP = [0.0, 0.010, 0.022, 0.036, 0.050, 0.062, 0.070]
SK_N = 2.3
# the crossed front: the outer edge (the wearer's left panel over the right) and the inner one, degrees
SK_T0 = [-116, -112, -106, -99, -93, -89, -86]
SK_T1 = [286, 283, 278, 272, 267, 264, 261]


def skirt_at(z):
    zs = SK_Z[::-1]
    return tuple(interp(z, zs, q[::-1]) for q in (SK_A, SK_B, SK_CY, SK_AMP))


def on_skirt(t, z, out=0.0):
    a, b, cy, amp = skirt_at(z)
    x, y = G.se(math.radians(t), a + amp + out, b + amp + out, SK_N)
    return Vector((x, y + cy, z))


def skirt_w(p):
    """The skirt goes with the thighs: in front, where it opens, each side with nearly all of its own leg's swing (a
    narrow blend at the slit), softer and blended wide behind."""
    up = ss(0.32, 0.64, p.z)
    f = ss(0.45, -0.45, p.y / max(1e-3, math.hypot(p.x, p.y)))
    most, slit = (0.86, 0.13) if v3() else (0.97, 0.05)  # v3: the panels hang behind the thigh a little and bend at the slit
    leg = (1 - up) * ss(0.12, -0.42, p.z) * lerp(0.56, most, f)
    left = ss(-1.0, 1.0, p.x / lerp(0.62, slit, f ** 0.6))
    w = {"UpperTorso": up, "LowerTorso": 1 - up - leg, "LeftUpperLeg": leg * left, "RightUpperLeg": leg * (1 - left)}
    return {k: v for k, v in w.items() if v > 1e-4}


def radial(q):
    return Vector((q.x, q.y, 0)).normalized()


# the trunk of the robe: z, a, b, cy, n and half the opening (degrees)
BODY = [(0.36, 0.722, 0.446, 0.00, 2.45, 3.0), (0.66, 0.690, 0.436, 0.00, 2.45, 3.0), (0.95, 0.780, 0.460, -0.012, 2.45, 3.0),
        (1.18, 0.866, 0.470, -0.02, 2.5, 9.0), (1.36, 0.900, 0.464, -0.015, 2.5, 22.0), (1.52, 0.886, 0.442, -0.01, 2.5, 31.0),
        (1.66, 0.794, 0.402, 0.00, 2.4, 40.0), (1.76, 0.640, 0.352, 0.01, 2.3, 48.0), (1.86, 0.470, 0.312, 0.01, 2.1, 58.0)]


def on_body(t, z, out=0.0):
    zs = [q[0] for q in BODY]
    a, b, cy, n = (interp(z, zs, [q[k] for q in BODY]) for k in (1, 2, 3, 4))
    x, y = G.se(math.radians(t), a + out, b + out, n)
    return Vector((x, y + cy, z))


def under():
    L, pcs = "L1_Spodnia", []
    prof = [(0.62, 0.650, 0.402, 0.0, 2.45), (0.95, 0.742, 0.427, -0.012, 2.4), (1.26, 0.852, 0.444, -0.02, 2.4),
            (1.47, 0.872, 0.422, -0.01, 2.4), (1.625, 0.790, 0.382, 0.0, 2.35), (1.745, 0.620, 0.324, 0.01, 2.25),
            (1.85, 0.440, 0.288, 0.01, 2.1), (1.95, 0.392, 0.300, 0.01, 2.0)]
    rows = [G.ring(Vector((0, cy, z)), a, b, n, 14) for z, a, b, cy, n in prof]
    pcs.append(Piece("under_body", L, "linen", "under_body", torso_w, rows=rows, closed=True))
    for side, sx in (("Left", 1), ("Right", -1)):  # the under-robe's two front panels, one a leg, crossed at the middle
        rows = []
        gap = 0.075 if v3() else 0.02
        for z in (-1.30, -1.04, -0.72, -0.36, 0.0, 0.44):
            a, b, cy, amp = skirt_at(z)
            k = 0.018 if sx > 0 else 0.0
            row = [Vector((*G.se(math.radians(-90 + sx * (i * 66 / 8 - 7)), a - gap - 1.25 * amp + k, b - gap - 0.01 - 1.25 * amp + k, SK_N), z)) + Y * cy for i in range(9)]
            for q in row:
                q -= radial(q) * 0.055 * ss(26.0, 48.0, abs(math.degrees(math.atan2(q.x, -q.y)))) * ss(0.40, 0.10, z)
            rows.append(row if sx > 0 else row[::-1])
        rows, F = K.fold_rows(rows, [Vector((0, 0.02, r_[0].z)) for r_ in rows], [0.018, 0.015, 0.010, 0.006, 0.0, 0.0], 10, phase=0.4, closed=False)
        leg = {side + "UpperLeg": 0.97, "LowerTorso": 0.03}
        pcs.append(Piece("under_front_" + side, L, "linen", "under_front",
                         skirt_w if v3() else lambda p, leg=leg: {b_: v for b_, v in ((b_, leg.get(b_, 0) * ss(0.12, -0.42, p.z) + (b_ == "LowerTorso") * ss(-0.42, 0.12, p.z)) for b_ in ("LowerTorso", *leg)) if v > 1e-4},
                         rows=rows, closed=False, fold=F, inside=Vector((0, 0.3, -0.4))))
    for side, sx in (("Left", 1.0), ("Right", -1.0)):
        prof = [(-0.05, 0.196, 0.258), (-0.03, 0.204, 0.264), (0.10, 0.204, 0.258), (0.24, 0.206, 0.240), (0.40, 0.212, 0.234), (0.56, 0.206, 0.220)]
        rows = [G.ring(Vector((sx * 0.96, -0.01, z)), a, b, 2.2, 12) for z, a, b in prof]
        pcs.append(Piece("wrap_arm_" + side, L, "linen", "wrap_arm", K.w_arm(side), rows=rows, closed=True))
        prof = [(-1.44, 0.292, 0.300, 0.02), (-1.36, 0.336, 0.346, 0.03), (-1.20, 0.350, 0.356, 0.02), (-0.98, 0.338, 0.338, 0.0),
                (-0.66, 0.326, 0.326, 0.0), (-0.32, 0.330, 0.330, 0.0)]
        rows = [G.ring(Vector((sx * 0.34, cy, z)), a, b, 2.1, 10) for z, a, b, cy in prof]
        rows, F = K.fold_rows(rows, [Vector((sx * 0.34, cy, z)) for z, _, _, cy in prof], [0.006, 0.026, 0.024, 0.012, 0.0, 0.0], 5)
        pcs.append(Piece("trousers_" + side, L, "linen", "trousers", K.w_leg(side), rows=rows, closed=True, fold=F))
    return pcs


# the wide sleeve: z, half width, half depth, centre x; the mouth hangs low at the back
BELL = [(0.20, 0.318, 0.640, 1.100), (0.33, 0.312, 0.590, 1.090), (0.47, 0.298, 0.505, 1.060), (0.61, 0.274, 0.400, 1.024),
        (0.74, 0.250, 0.312, 0.982), (0.84, 0.238, 0.268, 0.960)]


def bell_row(sx, j, off=0.0, n=16):
    z, a, b, cx = [lerp(p, q, j % 1.0) for p, q in zip(BELL[int(j)], BELL[min(int(j) + 1, len(BELL) - 1)])]
    c = Vector((sx * cx, 0.05 * (1 - j / 5), z))
    row = G.ring(c, a + off, b + off, 2.6, n)
    k = (1 - j / (len(BELL) - 1)) ** 1.4
    for q in row:
        s_ = (q.y - c.y) / b
        q.z += k * (-0.34 * s_ if s_ > 0 else -0.10 * s_)
        lim = interp(q.z, [-0.1, 0.0, 0.25, 0.45, 0.62, 0.75], [0.90, 0.870, 0.805, 0.780, 0.765, 0.745]) - off
        q.x = sx * max(sx * q.x, lim)
    return row, c


def robe():
    L, pcs, r = "L2_Szata", [], random.Random(23)
    rows = [G.ring(Vector((0, cy, z)), a, b, n, 23, -90 + g, 270 - g) for z, a, b, cy, n, g in BODY]
    pcs.append(Piece("robe_body", L, "linen", "robe_body", torso_w, rows=rows, closed=False, inside=Vector((0, 0, 1.1))))
    zs = SK_Z[::-1]
    rows, cents, amps = [], [], []
    for z in zs:
        a, b, cy, amp = skirt_at(z)
        t0, t1 = (interp(z, zs, q[::-1]) for q in (SK_T0, SK_T1))
        row = G.ring(Vector((0, cy, z)), a, b, SK_N, 37, t0, t1)
        for i, q in enumerate(row):
            q -= radial(q) * 0.042 * ss(236, 252, lerp(t0, t1, i / 36.0))
        rows.append(row)
        cents.append(Vector((0, cy, z)))
        amps.append(amp)
    rows, F = K.fold_rows(rows, cents, amps, 10, phase=0.4, edge_fade=0.06, closed=False)
    n_ = len(rows[0])
    wav = [r.uniform(-1, 1) for _ in range(n_)]
    for i, p in enumerate(rows[0]):
        w = (wav[i] + wav[max(0, i - 1)] + wav[min(n_ - 1, i + 1)]) / 3
        dz = 0.03 * F[0][i] - 0.07 * ss(0.2, 0.8, p.y / max(1e-3, math.hypot(p.x, p.y))) + 0.040 * w
        e = min(i, n_ - 1 - i) / (n_ - 1)
        p.z += dz + 0.07 * max(0.0, 1.0 - e / 0.09) ** 2
        rows[1][i].z += dz * 0.45
    pcs.append(Piece("robe_skirt", L, "linen", "robe_skirt", skirt_w, rows=rows, closed=False, fold=F, inside=Vector((0, 0, -0.3)),
                     double={"thick": 0.024, "style": "lining", "slot": "linen", "density": 0.40}))
    for side, sx in (("Left", 1.0), ("Right", -1.0)):
        wt = K.w_arm(side)
        rows, c = [], []
        for z, q in ((0.76, 0.252), (0.92, 0.268), (1.12, 0.278), (1.30, 0.274)):
            cc = Vector((sx * (0.955 - 0.05 * max(0.0, z - 1.0)), 0.0, z))
            rows.append(G.ring(cc, min(q, 0.262), q, 2.1, 12))
            c.append(cc)
        for z in (1.43, 1.55, 1.645):
            e = math.sqrt(max(0.0, 1.0 - ((z - 1.36) / 0.33) ** 2))
            outer, inner = 0.87 + 0.30 * e, interp(z, [1.43, 1.53, 1.60, 1.645], [0.80, 0.79, 0.75, 0.71])
            cc = Vector((sx * (outer + inner) / 2, 0.0, z))
            rows.append(G.ring(cc, (outer - inner) / 2, 0.255 * e, 2.1, 12))
            c.append(cc)
        rows, F = K.fold_rows(rows, c, [0.0, 0.016, 0.014, 0.004, 0, 0, 0], 5, phase=1.0)
        pcs.append(Piece("sleeve_" + side, L, "linen", "sleeve", wt, rows=rows, closed=True, fold=F, caps=(None, Vector((sx * 0.84, 0, 1.685)))))
        rb = [bell_row(sx, j) for j in range(len(BELL))]
        rows, F = K.fold_rows([q for q, _ in rb], [q for _, q in rb], [0.030, 0.028, 0.024, 0.017, 0.007, 0.0], 6, phase=0.6)
        pcs.append(Piece("bell_" + side, L, "linen", "bell", wt, rows=rows, closed=True, fold=F, inside=rb[2][1],
                         double={"thick": 0.022, "style": "bell_in", "slot": "linen", "density": 0.5}))
    # the crossed white collar: two bands from the nape, the wearer's left one over the right one
    for nm, s, lift, keys in (
            ("collar_r", -1, 0.012, [(90, 1.985), (120, 1.975), (150, 1.945), (184, 1.90), (206, 1.840), (222, 1.745), (237, 1.60), (249, 1.40), (258, 1.18), (264, 1.04)]),
            ("collar_l", 1, 0.040, [(90, 1.985), (60, 1.975), (30, 1.945), (-4, 1.90), (-26, 1.840), (-42, 1.745), (-57, 1.60), (-70, 1.39), (-81, 1.16), (-94, 0.93), (-107, 0.70), (-114, 0.52)])):
        cs, nn = [], []
        for t, z in keys:
            zz = min(z, 1.86)
            q = on_body(t, zz, lift + 0.05 * ss(1.80, 1.98, z))
            q.z = z
            cs.append(q)
            nn.append((radial(q) + Z * 0.9 * ss(1.40, 1.80, z)).normalized())
        rows = [[], [], []]
        for k, q in enumerate(cs):
            d = (cs[min(k + 1, len(cs) - 1)] - cs[max(k - 1, 0)]).normalized()
            side = nn[k].cross(d).normalized() * s
            for j, e in enumerate((-0.080, 0.0, 0.080)):
                rows[j].append(q + side * e + nn[k] * (0.012 if j == 1 else 0.0))
        pcs.append(Piece(nm, L, "linen", "collar", torso_w, rows=rows, closed=False, inside=Vector((0, 0, 1.2)),
                         double={"thick": 0.022, "style": "collar", "slot": "linen", "density": 0.2}, share="collar"))
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# L3 the over-vest


def vest_pt(t, z, out=0.0):
    return on_body(t, z, 0.040 + 0.012 * ss(0.9, 1.3, z) + out)


def flap_out(z):
    return 0.045 + 0.075 * ss(0.30, -0.35, z)


def vest():
    L, pcs = "L3_Kamizela", []
    zs = (0.42, 0.70, 0.98, 1.22, 1.44, 1.60, 1.71, 1.80)
    rows = []
    for z in zs:
        g = interp(z, zs, (26, 28, 32, 37, 43, 49, 56, 64))
        rows.append([vest_pt(-90 + g + (360 - 2 * g) * i / 24, z) for i in range(25)])
    pcs.append(Piece("vest", L, "linen", "vest", torso_w, rows=rows, closed=False, inside=Vector((0, 0, 1.1)),
                     double={"thick": 0.020, "style": "vest_in", "slot": "linen", "density": 0.25}))
    # the skirts of the vest under the sash: the back and the two front flaps, slit at the sides
    for nm, t0, t1, n, hem in (("vest_back", 22, 158, 13, -0.40), ("vest_front_l", -66, -8, 6, -0.30), ("vest_front_r", 188, 236, 6, -0.30)):
        rows, F = [], []
        for v in (0.0, 0.33, 0.68, 1.0):
            row = []
            for i in range(n):
                t = lerp(t0, t1, i / (n - 1))
                z = lerp(hem + (0.05 if nm == "vest_back" else 0.03) * abs(2 * i / (n - 1) - 1) ** 2, 0.42, v)
                wv = 0.030 * (1 - v) * math.sin(math.radians(t * 7.5))
                row.append(on_skirt(t, z, flap_out(z) + wv))
            rows.append(row)
            F.append([(1 - v) * math.sin(math.radians(lerp(t0, t1, i / (n - 1)) * 7.5)) for i in range(n)])
        pcs.append(Piece(nm, L, "linen", nm, skirt_w, rows=rows, closed=False, fold=F, inside=Vector((0, 0, 0)),
                         double={"thick": 0.022, "style": "vest_in", "slot": "linen", "density": 0.3}))
    # the stiff shoulder flaps over the sleeves
    for side, sx in (("Left", 1.0), ("Right", -1.0)):
        rows, F = [], []
        for u in (0.0, 0.25, 0.60, 1.0):
            row = []
            for i in range(11):
                ph = math.radians(lerp(-22, 202, i / 10))
                x = lerp(0.60, 1.27, u)
                b = lerp(0.40, 0.375, u) + 0.028
                top = 1.735 - 0.115 * u ** 2.2 + 0.012 * math.sin(i * 1.9)
                zc = lerp(1.32, 1.28, u) + 0.10 * u * abs(math.cos(ph)) ** 4
                q = Vector((sx * x, -math.cos(ph) * b, zc + math.sin(ph) * (top - zc) * (1.0 if math.sin(ph) > 0 else 1.6)))
                q.x -= sx * u * (0.05 + 0.17 * (1 - max(0.0, math.sin(ph))) ** 1.6)
                q.z += 0.10 * u * max(0.0, -math.sin(ph)) ** 0.5
                row.append(q)
            rows.append(row[::int(1)])
            F.append([0.0] * 11)
        pcs.append(Piece("flap_" + side, L, "linen", "flap", K.w_shoulders(0.80, 1.76, 1.52, 0.66, 1.06), rows=rows[::-1], closed=False,
                         inside=Vector((sx * 0.98, 0, 1.2)), double={"thick": 0.022, "style": "vest_in", "slot": "linen", "density": 0.3}))
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# L4, L5 the red sash


def belt_pt(t, out=0.0, z=0.47):
    x, y = G.se(math.radians(t), 0.782 + out * (0.35 + 0.65 * abs(math.sin(math.radians(t)))), 0.540 + out, 2.4)
    return Vector((x, y, z + 0.018 * math.sin(math.radians(t) + 0.4)))


KNOT_T = 92.0


def knot_c():
    return belt_pt(KNOT_T if not is_b() else 122.0, 0.10, 0.47)


def sash():
    L, pcs = "L4_Szarfa", []
    rows = []
    for dz, o in ((-0.185, -0.035), (-0.176, 0.014), (-0.040, 0.036), (-0.012, 0.018), (0.016, 0.044), (0.165, 0.020), (0.180, -0.035)):
        rows.append([belt_pt(90 + 360.0 * i / 26, o + 0.007 * math.sin(i * 2.1), 0.47) + Z * (dz + 0.014 * math.sin(i * 1.3 + dz * 20)) for i in range(26)])
    pcs.append(Piece("sash", L, "silk", "sash", torso_w, rows=rows, closed=True, inside=Vector((0, 0, 0.47))))
    path = [belt_pt(90 + 360.0 * i / 20, 0.058, 0.455) + Z * 0.015 * math.sin(i * 1.7) for i in range(20)]
    pcs.append(tube(path, 0.026, 4, "sash_cord", L, "silk", "cord", torso_w, closed=True, inside=Vector((0, 0, 0.45))))
    kc = knot_c()
    wt = K.w_fixed({"LowerTorso": 0.5, "UpperTorso": 0.5})
    ang = KNOT_T if not is_b() else 122.0
    o = U.outward(ang)
    u = Z.cross(o).normalized()
    rot = Matrix.Rotation(math.radians(ang - 90), 3, "Z") @ Matrix.Rotation(0.16, 3, "Y")
    v, f = G.rounded_box(kc + o * 0.02, (0.30, 0.22, 0.34), 0.085, rot, 2)
    pcs.append(Piece("knot", L, "silk", "knot", wt, verts=v, faces=f, inside=kc))
    # the loops: a wide band going out, turning over and coming back under itself; they droop
    loops = ((1, 0.56, 0.02, 0.17), (-1, 0.44, -0.07, 0.15)) if not is_b() else ((1, 0.70, -0.02, 0.24),)
    for k, (s, ln, drop, wd) in enumerate(loops):
        a = u * s
        path = [kc + a * 0.08 + Z * 0.05 + o * 0.03, kc + a * (0.42 * ln) + Z * (0.150 + drop * 0.3) + o * 0.100, kc + a * (0.82 * ln) + Z * (0.115 + drop) + o * 0.100,
                kc + a * ln + Z * (-0.005 + drop) + o * 0.06, kc + a * (0.84 * ln) + Z * (-0.095 + drop) + o * 0.05, kc + a * (0.42 * ln) + Z * (-0.085 + drop * 0.5) + o * 0.05,
                kc + a * 0.08 - Z * 0.05 + o * 0.03]
        wds = [0.7, 1.0, 1.15, 1.15, 1.05, 0.9, 0.7]
        rows = [[q + (o * 0.92 + Z * -0.38).normalized() * (e * wd * w_) for e in (-1, 0.1, 1)] for q, w_ in zip(path, wds)]
        pcs.append(Piece(f"loop_{k}", L, "silk", "loop", wt, rows=rows, closed=False, inside=kc + a * 0.55 * ln + Z * drop,
                         double={"thick": 0.024, "style": "loop", "slot": "silk", "density": 0.6}, share="loop"))
    return pcs


def tail_w(p):
    k = ss(0.38, 0.16, p.z)
    e = ss(-0.18, -0.66, p.z)
    return {b: v for b, v in {"LowerTorso": 1 - k, "PasTail": k * (1 - e), "PasTailEnd": k * e}.items() if v > 1e-4}


def tails():
    """The two long ends: broad silk bands with folds and a slow twist of their own, so they never hang like boards."""
    L, pcs, r = "L5_Konce", [], random.Random(9)
    kc = knot_c()
    # x drift, half width, the hem, phase
    sets = ((0.20, 0.180, -1.52, 0.3, 1), (-0.17, 0.165, -1.14, 2.2, -1)) if not is_b() else ((0.10, 0.17, -1.20, 0.3, 1), (-0.20, 0.155, -0.86, 2.2, -1))
    n = 10
    for k, (dx, hw, hem, ph, s) in enumerate(sets):
        rows = []
        for j in range(n):
            v = j / (n - 1)
            z = lerp(hem, 0.38, v)
            q = 1 - v
            x = kc.x + s * 0.05 + dx * q ** 0.8 * 1.25 + 0.055 * q * math.sin(4.6 * q + ph)
            y0 = on_skirt(90, min(z, 0.30), 0.0).y + 0.150 + 0.075 * k
            y = max(y0, lerp(y0, kc.y + 0.05, ss(0.5, 1.0, v))) + 0.050 * math.sin(6.2 * q + 0.3) * ss(0.0, 0.35, q)
            tw = 0.55 * math.sin(3.4 * q + ph * 1.7) * ss(0.05, 0.4, q)
            sd = Vector((math.cos(tw), math.sin(tw), 0.10 * s))
            nr = Vector((-math.sin(tw), math.cos(tw), 0))
            w = hw * (0.55 + 0.45 * ss(0.0, 0.35, q)) * (1 + 0.05 * math.sin(9 * q))
            row = []
            for i, e in enumerate((-1, -0.55, 0.0, 0.5, 1)):
                f_ = 0.040 * math.cos(e * 5.2 + 0.8 * ph) * ss(1.05, 0.2, v) + 0.02 * (1 - abs(e))
                p = Vector((x, y, z)) + sd * (w * e) + nr * f_
                p.y = max(p.y, on_skirt(math.degrees(math.atan2(0.75, p.x)), min(p.z, 0.3), 0.085 + 0.075 * k).y)
                if j == 0:
                    p.z += 0.07 * e * s + r.uniform(-0.015, 0.015)
                row.append(p)
            rows.append(row)
        pcs.append(Piece(f"tail_{k}", L, "silk", f"tail_{k}", tail_w, rows=rows, closed=False, inside=Vector((kc.x, -2, -0.4)),
                         double={"thick": 0.022, "style": "tail_in", "slot": "silk", "density": 0.45}))
        for i in range(9):  # the fringe
            a, b = rows[0][int(i * 4 / 9)], rows[0][int(i * 4 / 9) + 1]
            q = a.lerp(b, (i * 4 / 9) % 1.0) - Y * 0.010
            d = Vector((r.uniform(-0.03, 0.03), r.uniform(-0.01, 0.03), -r.uniform(0.09, 0.17)))
            pcs.append(Piece(f"fringe_{k}_{i}", L, "silk", "fringe", tail_w, rows=G.tube_rows([q + Z * 0.02, q + d], lambda t: 0.018 - 0.008 * t, 3, False), closed=True,
                             uvmode="norm", caps=(None, q + d * 1.12), inside=q + d * 0.4, share="fringe"))
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# L6 the mat


def mat(under_pcs):
    L, pcs = "L6_Mata", []
    if is_b():
        t = 146.0
        o = U.outward(150)
        wt = K.w_fixed({"LowerTorso": 1.0})
        c, ax, ln, rr = on_skirt(t, -0.02, 0.30), (Z + Vector((-0.10, 0.22, 0))).normalized(), 1.02, 0.170
    else:
        wt = K.w_fixed({"UpperTorso": 1.0})
        c, ax, ln, rr = Vector((0.02, 0.700, 1.340)), Vector((1.0, 0.0, 0.20)).normalized(), 1.66, 0.190
    a = c - ax * ln / 2
    prof = [(rr * 0.30, 0.020), (rr * 0.70, 0.004), (rr * 0.98, 0.0), (rr * 1.03, 0.05), (rr * 0.99, ln * 0.21), (rr * 0.90, ln * 0.245), (rr * 1.01, ln * 0.29),
            (rr * 1.03, ln * 0.5), (rr * 1.0, ln * 0.71), (rr * 0.90, ln * 0.755), (rr, ln * 0.80), (rr * 1.03, ln - 0.05), (rr * 0.98, ln), (rr * 0.70, ln - 0.004), (rr * 0.30, ln - 0.02)]
    rows = G.lathe(a, ax, prof, 12, phase=15)
    u, v = G.frame(ax)
    for j, row in enumerate(rows):  # an uneven roll, flat where it lies on the back
        for i, q in enumerate(row):
            d = q - (a + ax * prof[j][1])
            q += d * 0.05 * math.sin(i * 1.9 + j * 0.7)
            if not is_b():
                q.y += 0.05 * max(0.0, -d.y / rr)
    pcs.append(Piece("mat", L, "straw", "mat", wt, rows=rows, closed=True, caps=(a + ax * 0.026, a + ax * (ln - 0.026)), inside=c, uvmode="norm"))
    # the outer end of the rolled mat, lifted: a loose lip along the roll, below and behind
    rws = []
    e1 = (Y - ax * Y.dot(ax)).normalized() if not is_b() else (o - ax * o.dot(ax)).normalized()
    e2 = ax.cross(e1)
    e2 = e2 if e2.z >= 0 else -e2
    for k in range(5):
        d = ax * (0.05 + k * (ln - 0.10) / 4)
        rws.append([a + d + (e1 * math.cos(q) + e2 * math.sin(q)) * rr * e for q, e in ((0.55, 1.03), (0.05, 1.10), (-0.38, 1.25 + 0.06 * math.sin(k * 2.0)))])
    pcs.append(Piece("mat_lip", L, "straw", "mat_lip", wt, rows=rws, closed=False, inside=c, double={"thick": 0.024, "style": "mat_lip", "slot": "straw", "density": 0.4}))
    for k, f_ in enumerate((0.245, 0.755)):
        q0 = a + ax * (ln * f_)
        for h in (0,):
            path = [q0 + (u * math.cos(2 * math.pi * i / 9) + v * math.sin(2 * math.pi * i / 9)) * rr * 1.0 for i in range(9)]
            pcs.append(tube(path, 0.026, 4, f"mat_rope_{k}", L, "straw", "rope", wt, closed=True, inside=q0, share="mrope"))
    if is_b():
        top = belt_pt(t, 0.05, 0.42)
        for k, f_ in enumerate((0.755,)):
            q0 = a + ax * (ln * f_)
            pcs.append(tube([q0 + o * 0.10, q0.lerp(top, 0.5) + o * 0.10 + Z * 0.06, top + Z * 0.03], 0.024, 4, "mat_sling", L, "straw", "rope", wt))
        return pcs
    # the carrying rope: from the mat's left end over the left shoulder, across the chest, under the right arm
    bvh = K.grid_bvh(under_pcs)

    def cast(p, d, lift=0.030):
        h = bvh.ray_cast(p + d * 2.2, -d, 4.4)
        return h[0] + d * lift if h[0] is not None else p
    pL, pR = a + ax * (ln * 0.755), a + ax * (ln * 0.245)
    pts = [pL + Y * 0.02 + Z * rr]
    for ph in (62, 86, 108, 128, 146):
        an = math.radians(ph)
        d = Vector((0.0, math.cos(an), math.sin(an)))
        pts.append(cast(Vector((0.50 - 0.05 * math.sin(an), 0.02, 1.40)), d))
    f0, end = pts[-1], Vector((-0.80, -0.30, 0.87))
    for k in range(1, 6):
        q = f0.lerp(end, k / 6)
        pts.append(cast(Vector((q.x, -0.2, q.z)), -Y))
    for t_, z in ((205, 0.93), (184, 1.00), (164, 1.09)):
        d = U.outward(t_)
        pts.append(cast(Vector((0, 0, z)), d, 0.022))
    pts.append(pR - Z * rr * 0.9 - Y * 0.03)
    pts = [pts[0]] + [(pts[i - 1] + pts[i] * 4 + pts[i + 1]) / 6 for i in range(1, len(pts) - 1)] + [pts[-1]]
    pcs.append(tube(pts, 0.030, 4, "mat_strap", L, "straw", "rope", "UpperTorso", inside=Vector((0, 0, 1.2))))
    pcs[-1].inside = None
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# L7 leg wraps, socks, straw sandals


def feet():
    L, pcs = "L7_Nogi", []
    g, a = cialo_b.GROUND, cialo_b.J("LeftAnkle")
    for p in U.boots():
        if p.name in ("boot_Left", "boot_Right"):
            p.name, p.layer, p.slot, p.style = p.name.replace("boot", "sock"), L, "linen", "sock"
            pcs.append(p)
    for side, sx in (("Left", 1.0), ("Right", -1.0)):
        sc = Vector((sx * a.x, a.y + 0.025, 0))
        prof = [(g + 0.24, 0.246, 0.258), (a.z + 0.02, 0.258, 0.268), (-1.78, 0.276, 0.282), (-1.62, 0.300, 0.302), (-1.46, 0.312, 0.316), (-1.36, 0.306, 0.312)]
        if v3():  # the foot's top edge (z -1.68 to -1.80) stood 0.01 through the wrap
            prof[1:4] = [(a.z + 0.02, 0.280, 0.290), (-1.80, 0.304, 0.310), (-1.66, 0.306, 0.310)]
        rows = [G.ring(Vector((sc.x, sc.y, z)), hx, hy, 2.0, 12) for z, hx, hy in prof]
        pcs.append(Piece("wrap_leg_" + side, L, "linen", "wrap_leg", U.w_foot(side) if hasattr(U, "w_foot") else K.w_foot(side), rows=rows, closed=True,
                         inside=Vector((sc.x, sc.y, -1.6))))
        path = [sc + Vector((math.cos(2 * math.pi * i / 10) * 0.322, math.sin(2 * math.pi * i / 10) * 0.326, -1.46 + 0.012 * math.sin(i * 2.0))) for i in range(10)]
        pcs.append(tube(path, 0.024, 4, "wrap_tie_" + side, L, "silk", "cord", side + "LowerLeg", closed=True, inside=sc - Z * 1.46, share="wtie"))
        # the sandal: a thick plaited sole wider than the foot, a rope over the instep and round the ankle
        cx = sx * (a.x + 0.01)
        ol = [(-0.655, 0.10), (-0.60, 0.215), (-0.42, 0.272), (-0.12, 0.246), (0.14, 0.236), (0.28, 0.190), (0.325, 0.08)]
        v, f = G.prism([(x, y) for y, x in ol] + [(-x, y) for y, x in reversed(ol)], 0.086, Vector((cx, a.y, g + 0.040)), G.mat_look(Z, Y))
        pcs.append(Piece("sole_" + side, L, "straw", "sole", K.w_fixed({side + "Foot": 1.0}), verts=v, faces=f, inside=Vector((cx, a.y - 0.1, g + 0.04)), share="sole"))
        ft = K.w_fixed({side + "Foot": 1.0})
        bv = K.grid_bvh([p for p in pcs if p.name == "sock_" + side])
        for k, s in enumerate((-1, 1)):
            pts = []
            for y, x, z in ((-0.50, 0.0, 0.5), (-0.36, 0.09 * s, 0.5), (-0.20, 0.20 * s, 0.4)):
                p0 = Vector((cx + x, a.y + y, g + z))
                h = bv.ray_cast(p0 + Z, -Z, 3)
                pts.append((h[0] if h[0] else p0) + Z * 0.022)
            pts.append(Vector((cx + 0.268 * s, a.y - 0.06, g + 0.09)))
            pcs.append(tube(pts, 0.024, 4, f"thong_{side}_{k}", L, "straw", "rope", ft, share="thong"))
        path = [sc + Vector((math.cos(2 * math.pi * i / 10) * 0.284, 0.01 + math.sin(2 * math.pi * i / 10) * 0.298, a.z + 0.02 + 0.05 * math.sin(2 * math.pi * i / 10))) for i in range(10)]
        pcs.append(tube(path, 0.022, 4, "ankle_rope_" + side, L, "straw", "rope", K.w_foot(side), closed=True, inside=sc + Z * a.z, share="arope"))
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# L9 what hangs on the sash


def hang_w(t, z):
    return K.w_fixed(skirt_w(on_skirt(t, z)))


def medicine_box():
    """The medicine box: four shallow wooden trays stacked under a lid, held shut by the cord they hang on; a carved bead
    and a toggle over the sash."""
    L, pcs, t = "L9_Drobiazgi", [], -52.0
    o = U.outward(-60)
    c = on_skirt(t, -0.05, 0.215)
    wt = hang_w(t, -0.24)
    rot = Matrix.Rotation(math.radians(30), 3, "Z") @ Matrix.Rotation(0.06, 3, "Y")
    w, d, h = 0.135, 0.082, 0.40
    prof = [(0.0, 0.86), (0.02, 1.0), (0.095, 1.0), (0.100, 0.93), (0.106, 1.0), (0.190, 1.0), (0.195, 0.93), (0.201, 1.0), (0.285, 1.0), (0.290, 0.93), (0.296, 1.0), (0.375, 1.0), (0.40, 0.84)]
    rows = []
    for z, k in prof:
        rows.append([c + rot @ Vector((*G.se(2 * math.pi * i / 10 + 0.314, w * k, d * k, 3.0), z - h / 2)) for i in range(10)])
    pcs.append(Piece("med_box", L, "wood", "med_box", wt, rows=rows, closed=True, caps=(c + rot @ Vector((0, 0, -h / 2 - 0.006)), c + rot @ Vector((0, 0, h / 2 + 0.006))), inside=c))
    top = belt_pt(t, 0.075, 0.60)
    for s in (-1, 1):
        q = c + rot @ Vector((s * (w + 0.012), 0, 0))
        pcs.append(tube([q - Z * 0.17, q + Z * 0.19, c + Z * 0.30 + o * 0.02], 0.013, 3, f"med_cord_{s}", L, "silk", "cord", wt, share="mcord"))
    b = c + Z * 0.315 + o * 0.01
    pcs.append(Piece("med_bead", L, "wood", "bead", wt, rows=G.lathe(b - Z * 0.045, Z, [(0.022, 0), (0.050, 0.025), (0.050, 0.060), (0.022, 0.088)], 7), closed=True, uvmode="norm",
                     caps=(b - Z * 0.047, b + Z * 0.045), inside=b))
    pcs.append(tube([b, b.lerp(top, 0.6) + o * 0.05, top], 0.014, 3, "med_cord_top", L, "silk", "cord", wt))
    pcs.append(Piece("med_toggle", L, "wood", "bead", torso_w, rows=G.lathe(top - o * 0.03, (o + Z * 0.3).normalized(), [(0.055, 0.0), (0.075, 0.035), (0.045, 0.075)], 7), closed=True,
                     uvmode="norm", caps=(None, top + (o + Z * 0.3).normalized() * 0.058), inside=top, share="med_bead"))
    return pcs


def gourd():
    L, pcs, t = "L9_Drobiazgi", [], -132.0
    o = U.outward(-128)
    c = on_skirt(t, 0.0, 0.215)
    wt = hang_w(t, -0.24)
    pcs.append(Piece("gourd", L, "wood", "gourd", wt, rows=G.lathe(c - Z * 0.22, Z, [(0.075, 0.0), (0.142, 0.06), (0.145, 0.13), (0.085, 0.215), (0.080, 0.235), (0.105, 0.29), (0.080, 0.35), (0.036, 0.385)], 10),
                     closed=True, caps=(c - Z * 0.232, None), inside=c - Z * 0.1, uvmode="norm"))
    pcs.append(Piece("gourd_cork", L, "wood", "bead", wt, rows=G.lathe(c + Z * 0.155, Z, [(0.040, 0.0), (0.044, 0.05)], 6), closed=True, uvmode="norm", caps=(None, c + Z * 0.215), inside=c + Z * 0.18, share="med_bead"))
    path = [c + Z * 0.005 + U.outward(36 * i) * 0.092 for i in range(10)]
    pcs.append(tube(path, 0.018, 3, "gourd_cord", L, "silk", "cord", wt, closed=True, inside=c))
    top = belt_pt(t, 0.050, 0.36)
    pcs.append(tube([c + Z * 0.01 + o * 0.09, c + Z * 0.16 + o * 0.10, top + o * 0.01], 0.015, 3, "gourd_sling", L, "silk", "cord", wt, inside=c))
    return pcs


def spare_sandals():
    """A spare pair of straw sandals tied by their thongs, hanging behind the left hip."""
    L, pcs, t = "L9_Drobiazgi", [], 57.0
    o = U.outward(66)
    u = Z.cross(o).normalized()
    top = belt_pt(t, 0.055, 0.36)
    wt = hang_w(t, -0.05)
    for k, (dz, tilt, du) in enumerate(((0.0, 0.26, -0.07), (-0.13, -0.16, 0.08))):
        c = on_skirt(t, -0.10, 0.165 + 0.055 * k) + Z * dz + u * du
        up = (Z + u * tilt + o * -0.10).normalized()
        sd = up.cross(o).normalized()
        nn = sd.cross(up).normalized()
        if nn.dot(o) < 0:
            nn = -nn
        ol = [(-0.26, 0.05), (-0.21, 0.095), (0.0, 0.095), (0.16, 0.115), (0.25, 0.075), (0.275, 0.0)]
        pts = ol + [(y, -x) for y, x in reversed(ol[:-1])]
        v, f = G.prism([(x * 1.12, y * 1.12) for y, x in pts], 0.050, Vector(), Matrix.Identity(3))
        v = [c + sd * q.x + up * q.z - nn * q.y for q in v]
        pcs.append(Piece(f"spare_{k}", L, "straw", "sole", wt, verts=v, faces=f, inside=c, share="spare"))
        for s in (-1, 1):
            pcs.append(tube([c + up * 0.15 + nn * 0.03, c + up * 0.03 + sd * s * 0.055 + nn * 0.045, c - up * 0.09 + sd * s * 0.095 + nn * 0.02], 0.020, 3, f"spare_thong_{k}_{s}", L, "silk", "thong", wt, share="sthong"))
        pcs.append(tube([c + up * 0.24 + nn * 0.02, top.lerp(c + up * 0.27, 0.4) + o * 0.03, top], 0.016, 3, f"spare_cord_{k}", L, "straw", "rope", wt, share="scord"))
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# L8 the hat

HAT_O = Vector((0.0, 0.02, 2.80))
HAT_ROW = 0.0340  # one braid, in units of s (tip 0 .. rim 1)


def hat_rot():
    return Matrix.Rotation(math.radians(-3.5), 3, "Y") @ Matrix.Rotation(math.radians(-1.0 if v3() else 5.0), 3, "X")


def hat_w(p):
    return HAT_O + hat_rot() @ p


def bump(t, c, w):
    return ss(w, 0.0, abs((t - c + 180.0) % 360.0 - 180.0))


def hat_pt(t, s):
    """The hat at angle t (-90 the face, 0 the wearer's left, 90 the back), s 0 at the tip .. 1 at the rim."""
    c, d = math.cos(math.radians(t)), math.sin(math.radians(t))
    w1 = math.sin(math.radians(3 * t + 50)) * 0.6 + math.sin(math.radians(5 * t - 30)) * 0.4
    if is_b():
        R = 1.16 + 0.03 * w1 - 0.10 * bump(t, 55, 30)
        r = R * s ** 0.82
        z = interp(s, [0, 0.12, 0.3, 0.5, 0.7, 0.86, 1.0], [0.93, 0.90, 0.78, 0.60, 0.34, 0.06, -0.24])
        z += 0.05 * w1 * s ** 3
        return Vector((c * r + 0.05 * (1 - s), d * r + 0.03 * (1 - s), z))
    R = 1.44 + 0.030 * w1 + 0.018 * math.sin(math.radians(11 * t))
    R -= (0.52 if v3() else 0.41) * bump(t, 52, 40) ** 1.1 + 0.09 * bump(t, 196, 20) + 0.07 * bump(t, -40, 16)  # the rim broken off
    r = R * s
    z = interp(s, [0, 0.07, 0.16, 0.30, 0.46, 0.62, 0.80, 1.0], [0.985, 0.955, 0.870, 0.735, 0.545, 0.345, 0.135, -0.065])
    e = ss(0.25, 1.0, s)
    z += 0.055 * w1 * e
    z -= 0.13 * e * bump(t, 152, 42) - 0.10 * e * bump(t, 98, 34)  # the rim sags behind the right shoulder, springs up beside it
    z -= 0.10 * e * bump(t, -20, 40) - 0.06 * e * bump(t, -72, 34)
    if v3():
        z += 0.08 * e * bump(t, -90, 75) + 0.05 * e * bump(t, -20, 40)  # the brim lifted over the face
    z -= 0.085 * math.exp(-((s - 0.44) / 0.16) ** 2) * bump(t, 116, 46)  # the crown dented by years of rain
    z -= 0.060 * math.exp(-((s - 0.38) / 0.14) ** 2) * bump(t, -62, 40)
    z += 0.020 * math.sin(math.radians(2 * t)) * ss(0.05, 0.3, s)
    return Vector((c * r + 0.085 * (1 - s) ** 2, d * r + 0.05 * (1 - s) ** 2, z))


def hat_local(pos):
    """Texel positions -> (radius, angle, s)."""
    M = np.array(hat_rot().inverted(), np.float32)
    q = (pos - np.array(tuple(HAT_O), np.float32)) @ M.T
    x, y, z = q[..., 0], q[..., 1], q[..., 2]
    t = np.arctan2(y, x)
    r = np.hypot(x, y)
    s = r / 1.42
    for _ in range(3):  # undo the tip's shift and the rim's uneven radius
        k = np.clip(1 - s, 0, 1) ** 2
        xx, yy = x - 0.085 * k, y - 0.05 * k
        t, r = np.arctan2(yy, xx), np.hypot(xx, yy)
        s = r / (_rim_r(t))
    return r, t, s


def _rim_r(t):
    a = np.degrees(t)
    tab = _rim_r.__dict__.setdefault(VARIANT, np.array([math.hypot(*hat_pt(q, 1.0).xy) for q in range(-180, 181)], np.float32))
    R = np.interp(a, np.arange(-180, 181), tab)
    return R


HAT_S = (1.0, 0.86, 0.70, 0.53, 0.36, 0.20, 0.08)
GORES = 4
GN = 12


def hat(body):
    L, pcs, r = "L8_Kapelusz", [], random.Random(17)
    N = GORES * GN
    jag = [r.uniform(-0.030, 0.012) + (r.uniform(-0.07, -0.02) if r.random() < 0.22 else 0.0) for _ in range(N)]
    tip = hat_w(hat_pt(0, 0) + Z * 0.02)

    def at(i, s):
        i %= N
        return hat_w(hat_pt(-180.0 + 360.0 * i / N, s + (jag[i] if s == 1.0 else 0.0)))
    for g in range(GORES):
        rows = [[at(g * GN + i, s) for i in range(GN + 1)] for s in HAT_S]
        pcs.append(Piece(f"hat_{g}", L, "straw", f"hat_{g}", "Head", rows=rows, closed=False, caps=(None, tip), inside=HAT_O - Z * 2))
    # the underside: dark plait with split-bamboo ribs; it meets the rim in a thick lip
    rows = [[at(i, 1.0) for i in range(N)], [at(i, 0.985) - Z * 0.050 for i in range(N)]]
    pcs.append(Piece("hat_lip", L, "straw", "hat_lip", "Head", rows=rows, closed=True, inside=HAT_O + Z * 3))
    rows = []
    for s, d in ((0.985, 0.050), (0.60, 0.050), (0.34, 0.055)):
        rows.append([at(i, s) - Z * d for i in range(0, N, 2)] if s < 0.9 else [at(i, s) - Z * d for i in range(0, N, 2)])
    pcs.append(Piece("hat_under", L, "straw", "hat_under", "Head", rows=rows, closed=True, caps=(None, hat_w(hat_pt(0, 0) - Z * 0.17)), inside=HAT_O + Z * 3))
    # broken straws standing out of the rim, in tufts where it is worn
    k = 0
    for i in range(150):
        t = r.uniform(-180, 180)
        b = max(0.5 * bump(t, 52, 40), bump(t, 196, 30), bump(t, -40, 26))
        if r.random() > 0.50 + 0.6 * b:
            continue
        s = 0.975 + r.uniform(-0.03, 0.0)
        q = hat_w(hat_pt(t, s)) - Z * 0.012
        o = (hat_w(hat_pt(t, 1.0)) - hat_w(hat_pt(t, 0.85))).normalized()
        sd = Z.cross(o).normalized()
        d = (o + sd * r.uniform(-0.75, 0.75) + Z * r.uniform(-0.45, 0.30)).normalized() * r.uniform(0.09, 0.22) * (1 + 0.8 * b)
        if abs(t - 52) < 20:  # a staff on the back passes the broken rim here
            d *= 0.40
        w = r.uniform(0.012, 0.020)
        tri = [q + sd * w - Z * 0.004, q - sd * w - Z * 0.004, q + Z * w]
        pcs.append(Piece(f"straw_{k}", L, "straw", "straw", "Head", rows=[tri], closed=True, uvmode="norm", caps=(None, q + d), inside=q, share="straw") if False else
                   Piece(f"straw_{k}", L, "straw", "straw", "Head", verts=tri + [q + d], faces=[(0, 1, 3), (1, 2, 3), (2, 0, 3)], inside=q + d * 0.2, share="straw"))
        k += 1
    # the tip: a cord wound round the topknot of straw ends
    c = hat_w(hat_pt(0, 0) - Z * 0.02)
    up = hat_rot() @ Vector((0.10, 0.12, 1)).normalized()
    pcs.append(Piece("hat_tip", L, "straw", "hat_tip", "Head", rows=G.lathe(c, up, [(0.120, -0.03), (0.082, 0.045), (0.070, 0.085), (0.118, 0.165)], 8), closed=True, uvmode="norm",
                     caps=(None, c + up * 0.13), inside=c))
    for i, q in enumerate(pcs[-1].rows[-1]):  # straw ends, cut by eye
        q += up * (0.05 * math.sin(i * 2.4) - 0.01) + (q - c - up * (q - c).dot(up)) * 0.30 * math.sin(i * 4.1)
    pcs[-1].measure()
    pcs.append(tube([c + up * 0.066 + (G.frame(up)[0] * math.cos(2 * math.pi * i / 8) + G.frame(up)[1] * math.sin(2 * math.pi * i / 8)) * 0.080 for i in range(8)], 0.020, 3,
                    "hat_tip_cord", L, "silk", "cord", "Head", closed=True, inside=c))
    # the chin cord
    bv = K.head_bvh(body)

    def skin(x, y, z):  # the point of the head's surface nearest to it, a cord's thickness out
        q, n, _, _ = bv.find_nearest(Vector((x, y, z)))
        return q + n * 0.016
    for s in (-1, 1):
        if v3():  # flat on the cheek, from under the brim down to the chin
            pts = [skin(s * 0.72, y, z) for y, z in ((-0.02, 2.96), (-0.06, 2.72), (-0.13, 2.48), (-0.23, 2.26))]
            pts += [skin(s * 0.62, -0.36, 2.06), skin(s * 0.42, -0.46, 1.92), skin(s * 0.20, -0.47, 1.88), skin(0.0, -0.47, 1.88)]
            pcs.append(tube(pts, 0.020, 3, f"chin_{s}", L, "silk", "cord", "Head", share="chin", ends=False))
            continue
        a = Vector((s * 0.655, -0.10, 2.98))
        pts = [a, Vector((s * 0.632, -0.14, 2.42)), Vector((s * 0.585, -0.30, 2.03)), Vector((s * 0.30, -0.52, 1.915)), Vector((0.0, -0.570, 1.905))]
        pcs.append(tube(pts, 0.020, 3, f"chin_{s}", L, "silk", "cord", "Head", share="chin", ends=False))
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# styles


def lay_box_ends(cv):
    """Rolled mat: the ends show the spiral of the layers."""
    d = np.minimum(cv.V, 1 - cv.V)
    m = d < 0.075
    k = 0.5 + 0.5 * np.sin(d / 0.075 * 9 * math.pi + cv.U * 2 * math.pi)
    cv.img = np.where(m[..., None], P.hexf(RUSH[1])[None, None, :] * (0.35 + 0.65 * k)[..., None], cv.img)
    cv.hgt = np.where(m, k * 0.8, cv.hgt)


def lay_grain(col, seed=1, along="v"):
    def f(cv):
        q = cv.su if along == "v" else cv.sv
        n = E.noise(cv, 0.12, seed)
        g = np.sin((q + 0.03 * n) * 2 * math.pi / 0.028 + 3 * n)
        cv.mul(1 + 0.10 * g + 0.10 * n)
        E.blend(cv, np.clip(E.noise(cv, 0.05, seed + 1) - 0.45, 0, 1) * 0.6, col)
    return f


def lay_box_paint(cv):
    """The medicine box: lacquer rubbed to the wood on the corners, dark joints of the trays, a small wave painted on."""
    for j in (0.25, 0.485, 0.72):
        cv.mul(1 - 0.55 * np.exp(-((cv.V - j) / 0.012) ** 2))
    d, row = E.waves(cv.su, cv.sv - 0.09, 0.075)
    m = np.clip((0.13 - np.abs(d - 0.80)) / 0.06, 0, 1) * (cv.sv > 0.08) * (cv.sv < 0.22)
    E.blend(cv, m * 0.75, "#B9924F")
    n = E.noise(cv, 0.05, 3)
    E.blend(cv, np.clip(np.abs(np.sin(cv.U * 4 * math.pi)) ** 8 * 0.8 + n * 0.5 - 0.3, 0, 1) * 0.7, "#A47A50")


def yoke(pos):
    """The doubled cloth of the shoulders: down to the shoulder blades, its lower edge stepped."""
    return (pos[..., 2] > 1.10 + 0.05 * np.sign(np.sin(pos[..., 0] * 9))).astype(np.float32)


def styles():
    cap = U.lay_highlight_cap(0.88)
    N, ND, NL = indigo()
    st = {}
    lin = dict(weave=0.05, slub=0.05, mottle=0.08, relief=0.5, ridge=0.4)
    st["under_body"] = dict(lin, col=WHITE, density=0.55, layers=[U.lay_linen_folds(0.22, 0.10), Q.lay_grime("#6B6250", 0.3, 0.2, 3, 0.2), cap])
    st["under_front"] = dict(lin, col=GREY, fold_amount=0.4, density=0.9, layers=[
        U.lay_linen_folds(0.22, 0.12), E.lay_streaks(GREY_D, "#858995", 9, 4, 0.35), E.lay_piping("#9A978C", GREY_D, 0.028, 5, edges=False),
        W.lay_road_dust(0.40, 0.45, 17, MUD), U.lay_frayed(19, 0.03), cap])
    st["trousers"] = dict(lin, col=TROUSER, diag=True, density=0.6, fold_amount=0.35, layers=[U.lay_creases(6, 0.5, 17, 0.16), W.lay_road_dust(0.35, 0.35, 18, MUD)])
    st["wrap_arm"] = dict(lin, col=WHITE_D, density=1.0, layers=[E.lay_wraps(6, 0.35, "#4B463C", 21), Q.lay_grime("#5C5344", 0.4, 0.2, 22), cap])
    blue = dict(weave=0.05, weave_period=0.030, slub=0.05, mottle=0.06, relief=0.5, ridge=0.7, col=N)

    def dyed(name, seed, amount=1.0):
        return E.lay_dye(name, ND, NL, seed, amount)
    st["robe_body"] = dict(blue, density=0.6, layers=[U.lay_linen_folds(0.26, 0.10), dyed("robe_body", 31), U.lay_creases(6, 0.4, 23, 0.2), cap])
    st["robe_skirt"] = dict(blue, fold_amount=0.50, density=1.05, layers=[
        U.lay_linen_folds(0.34, 0.11), dyed("robe_skirt", 33), U.lay_sewn_seams((-0.50, 0.02, 0.52), 0.62, 1.22), U.lay_creases(13, 0.55, 25, 0.24),
        E.lay_waves(0.50, 0.165, WHITE, 26, off=0.055), W.lay_road_dust(0.42, 0.42, 27, MUD), E.lay_piping(WHITE, ND, 0.050, 28), U.lay_frayed(33, 0.03), cap])
    st["lining"] = dict(col="#565A68", weave=0.05, slub=0.05, mottle=0.10, fold_amount=0.3, edge_light=0.0, layers=[W.lay_road_dust(0.4, 0.35, 35, MUD)])
    st["sleeve"] = dict(blue, fold_amount=0.34, density=0.75, layers=[U.lay_linen_folds(0.24, 0.10), dyed("sleeve", 35), U.lay_creases(7, 0.5, 37, 0.20), cap])
    st["bell"] = dict(blue, fold_amount=0.40, density=1.1, layers=[
        U.lay_linen_folds(0.24, 0.10), dyed("bell", 36), U.lay_creases(7, 0.7, 39, 0.20), E.lay_waves(0.46, 0.150, WHITE, 40, off=0.055),
        Q.lay_grime(MUD, 0.30, 0.12, 29), E.lay_piping(WHITE, ND, 0.050, 41), cap])
    st["bell_in"] = dict(col="#8B8878", weave=0.05, slub=0.05, mottle=0.10, fold_amount=0.4, edge_light=0.0, layers=[U.lay_linen_folds(0.2, 0.12)])
    st["collar"] = dict(lin, col=WHITE, density=1.0, layers=[
        lambda cv: cv.mul(1 - 0.35 * np.exp(-((cv.V - 0.5) / 0.06) ** 2)), U.lay_linen_folds(0.06, 0.10), Q.lay_grime("#7C7058", 0.35, 0.05, 43, 0.2), cap])
    deep = "#2D354A" if not dye else _shade(0.74)
    vest = dict(blue, col=deep, ridge=0.6)
    st["vest"] = dict(vest, density=1.15, layers=[
        U.lay_linen_folds(0.26, 0.08), dyed("vest", 45, 0.85), U.lay_sewn_seams((0.0,), 0.6, 1.2),
        E.lay_sashiko("vest", STITCH, 0.165, yoke, 46), E.lay_sashiko("vest", "#7C8596", 0.22, lambda p: 1 - yoke(p), 47, "rows"),
        lay_yoke_edge, lay_vest_patches, E.lay_piping(WHITE, ND, 0.045, 48, bottom=False), cap])
    for k, n in enumerate(("vest_back", "vest_front_l", "vest_front_r")):
        st[n] = dict(vest, density=1.05, fold_amount=0.35, layers=[
            U.lay_linen_folds(0.26, 0.10), dyed(n, 45 + k, 0.85), E.lay_sashiko(n, "#99A0A6" if k == 0 else "#8E959E", 0.185 if k == 0 else 0.18, None, 49 + k, "diamond" if k == 0 else "rows"),
            W.lay_road_dust(0.2, 0.25, 50 + k, MUD), E.lay_piping(WHITE, ND, 0.045, 51 + k), cap])
    st["vest_in"] = dict(col=ND, weave=0.05, mottle=0.1, edge_light=0.0)
    st["flap"] = dict(vest, density=1.05, layers=[dyed("flap", 55, 0.9), E.lay_sashiko("flap", STITCH, 0.165, None, 56), E.lay_piping(WHITE, ND, 0.050, 57, bottom=True), cap])
    # the red silk
    red = dict(col=RED, weave=0.05, slub=0.06, mottle=0.12)
    st["sash"] = dict(red, fold_amount=0, density=0.95, layers=[
        E.lay_dye("sash", RED_D, RED_L, 61, 0.45), W.lay_wrap_folds(((0.20, 0.25), (0.48, 0.45), (0.80, 0.25)), RED_D), lay_rows_folds((0.18, 0.36, 0.52, 0.70, 0.86), RED_D, RED_L), cap])
    st["knot"] = dict(red, density=1.1, layers=[E.lay_streaks(RED_D, RED_L, 40, 62, 0.45)])
    st["loop"] = dict(red, density=0.95, layers=[E.lay_streaks(RED_D, RED_L, 20, 63, 0.50), W.lay_edge_wear(RED_L, 0.012, 0.5, 60), lambda cv: cv.mul(1 - 0.45 * np.exp(-np.minimum(cv.V, 1 - cv.V) / 0.10))])
    for k in (0, 1):
        n = f"tail_{k}"
        st[n] = dict(red, density=1.15, layers=[
            E.lay_dye(n, RED_D, RED_L, 64 + k, 0.60), E.lay_streaks(RED_D, RED_L, 13, 66 + k, 0.42), lay_tail_bands, W.lay_road_dust(0.22, 0.30, 68 + k, MUD),
            lambda cv: cv.mul(1 - 0.40 * np.exp(-(1 - cv.V) / 0.06)), W.lay_edge_wear(RED_L, 0.014, 0.6, 69), cap])
    st["tail_in"] = dict(col="#742A25", weave=0.05, slub=0.05, mottle=0.12, edge_light=0.0, layers=[E.lay_streaks(RED_D, RED_L, 9, 70, 0.35)])
    st["fringe"] = dict(col="#A2473A", weave=0, slub=0, mottle=0.1)
    st["cord"] = dict(col="#B9A67C", weave=0, slub=0, mottle=0.1, layers=[U.lay_cord_twist(0.05, "#B9A67C")])
    st["rope"] = dict(col="#A08A5C", weave=0, slub=0, mottle=0.14, layers=[U.lay_cord_twist(0.06, "#A08A5C")])
    # straw
    STRAW = STRAW3 if v3() else globals()["STRAW"]
    bands = ((0.975, 0.045, "#54452F", 0.90), (0.80, 0.035, "#75634A", 0.40), (0.47, 0.050, "#66563C", 0.75), (0.08, 0.10, "#54452F", 0.65))
    if v3():
        bands = tuple((c, w, col, am * 0.6) for c, w, col, am in bands)
    dyed_ring = (0.625, 0.745, "#3A4152")
    for g in range(GORES):
        n = f"hat_{g}"
        lay = [E.lay_straw(hat_local, n, STRAW, HAT_ROW, bands, dyed_ring, (0.306, 0.612, 0.748, 0.918), 71, 0.56 if v3() else 0.80)]
        if not is_b():
            lay += [E.lay_break(hat_local, n, 50, 0.74, 0.30, 0.018, STRAW[0], 1), E.lay_break(hat_local, n, 63, 0.84, 0.20, 0.014, STRAW[0], 2),
                    E.lay_break(hat_local, n, 196, 0.80, 0.24, 0.016, STRAW[0], 3), E.lay_break(hat_local, n, -40, 0.82, 0.22, 0.014, STRAW[0], 4),
                    E.lay_break(hat_local, n, 118, 0.30, 0.18, 0.010, STRAW[0], 5)]
        lay += [E.lay_mended(hat_local, n, 128, 0.47, 0.40, 0.33, ("#3A3021", "#C0A970" if v3() else "#A59674"), RED, 73), lay_hat_shade]
        st[n] = dict(col=STRAW[1], weave=0, slub=0, mottle=0.0, fold_amount=0, edge_light=0.0, density=1.50, layers=lay)
    st["thong"] = dict(col="#4A4F60", weave=0, slub=0, mottle=0.1)
    st["hat_lip"] = dict(col="#6B5838", weave=0, slub=0, mottle=0.14, density=0.55, edge_light=0.0, layers=[U.lay_cord_twist(0.07, "#6B5838")])
    st["hat_under"] = dict(col="#5F4C30", weave=0.0, slub=0.05, mottle=0.14, density=0.40, edge_light=0.0, layers=[
        lambda cv: cv.mul(1 - 0.35 * (np.abs((cv.sv / 0.075) % 1 - 0.5) < 0.12)), lambda cv: E.blend(cv, (np.abs((cv.U * 24) % 1 - 0.5) < 0.09) * 0.8, "#8A7146")])
    st["straw"] = dict(col="#C0A671", weave=0, slub=0, mottle=0.16, edge_light=0.0)
    st["hat_tip"] = dict(col="#A98F5E", weave=0, slub=0, mottle=0.12, density=1.2, layers=[E.lay_streaks(STRAW[0], STRAW[2], 26, 74, 0.6)])
    st["mat"] = dict(col=RUSH[1], weave=0, slub=0, mottle=0, fold_amount=0, edge_light=0.0, density=1.05, layers=[E.lay_mat(RUSH, "#5C3A2C"), lay_box_ends, cap])
    st["mat_lip"] = dict(col=RUSH[1], weave=0, slub=0, mottle=0, fold_amount=0, edge_light=0.0, density=0.9, layers=[E.lay_mat(RUSH, "#5C3A2C")])
    st["sole"] = dict(col="#A8905C", weave=0, slub=0, mottle=0.12, density=0.65, edge_light=0.0, layers=[lay_plait_flat])
    st["sock"] = dict(lin, col="#8D8675", density=0.7, layers=[W.lay_road_dust(0.5, 0.45, 81, MUD), U.lay_creases(5, 0.5, 82, 0.15)])
    st["wrap_leg"] = dict(lin, col="#4A5064", density=0.95, layers=[E.lay_wraps(7, 0.40, "#23283A", 83, "#A6987A"), W.lay_road_dust(0.35, 0.45, 84, MUD), cap])
    # wood
    wd = dict(col=WOOD, weave=0, slub=0, mottle=0.10)
    st["med_box"] = dict(wd, col="#59301F", density=1.5, layers=[lay_grain(WOOD_D, 91), lay_box_paint, cap])
    st["bead"] = dict(wd, col="#8A6A44", density=1.2, layers=[lay_grain(WOOD_D, 92)])
    st["gourd"] = dict(wd, col="#8C683B", density=1.0, layers=[lay_grain("#6A4822", 93), lambda cv: cv.mul(1 - 0.25 * np.clip(E.noise(cv, 0.10, 94), 0, 1))])
    for v in st.values():
        v.setdefault("layers", [])
    return st


def lay_rows_folds(at, d, l_):
    """Folds running round the sash."""
    def f(cv):
        n = E.noise(cv, 0.30, 5)
        for k, v in enumerate(at):
            x = cv.V - v - 0.05 * n - 0.03 * np.sin(cv.su * 2.1 + k * 1.7)
            env = np.clip(0.6 + 0.6 * np.sin(cv.su * 1.7 + k * 2.3), 0, 1)
            E.blend(cv, env * 0.60 * np.exp(-(x / 0.030) ** 2), d)
            E.blend(cv, env * 0.40 * np.exp(-((x - 0.055) / 0.030) ** 2), l_)
            cv.hgt = cv.hgt - (0.7 * env * np.exp(-(x / 0.030) ** 2)).astype(np.float32)
    return f


def lay_tail_bands(cv):
    """Woven white bars and a wave row at the end of the sash."""
    n = E.noise(cv, 0.05, 6)
    for s, w in ((0.10, 0.026), (0.155, 0.012), (0.46, 0.012), (0.51, 0.026)):
        E.blend(cv, E.aa(w / 2 - np.abs(cv.sv - s), cv) * (0.85 - 0.4 * np.clip(n, 0, 1)), WHITE, 0.5)
    d, _ = E.waves(cv.su, cv.sv - 0.215, 0.085)
    m = np.clip((0.12 - np.abs(d - 0.78)) / 0.06, 0, 1) * (cv.sv > 0.195) * (cv.sv < 0.42)
    E.blend(cv, m * (0.80 - 0.5 * np.clip(n, 0, 1)), WHITE, 0.4)


def lay_hat_shade(cv):
    """Broad light and dark of an old hat: dust pale on the ridge, dark in the dents and towards the rim."""
    pos = E.pos_of(next(n for n, p in E.REG.items() if n.startswith("hat_") and E._cache.get((n, cv.w, cv.h)) is not None and p.W == cv.W), cv)
    n = E.noise3(pos, 0.60, 99)
    cv.mul(1 + 0.13 * n)
    cv.img = np.clip(cv.img, 0, 0.86)


def lay_plait_flat(cv):
    """A sandal's sole: straw wound across it, ridge by ridge."""
    y = cv.sv / 0.052 + 0.22 * E.noise(cv, 0.10, 3)
    k = np.floor(y)
    s = np.sin(np.pi * (y - k)) ** 0.7
    f = 0.5 + 0.5 * np.sin(cv.su * 2 * math.pi / 0.045 + k * 1.9)
    cv.mul((0.38 + 0.72 * s) * (0.84 + 0.16 * f) * (0.85 + 0.3 * E.rnd(k, 1, 4)))
    cv.hgt = cv.hgt + 0.9 * s.astype(np.float32)


def lay_yoke_edge(cv):
    """The lower edge of the doubled shoulders: a fold with a shadow and a row of thick stitches."""
    pos = E.pos_of("vest", cv)
    d = pos[..., 2] - (1.10 + 0.05 * np.sign(np.sin(pos[..., 0] * 9)))
    cv.mul(1 - 0.45 * np.exp(-((d + 0.014) / 0.016) ** 2) + 0.20 * np.exp(-((d - 0.012) / 0.010) ** 2))
    s = (np.abs(d - 0.040) < 0.007) & (np.sin(cv.su * 2 * math.pi / 0.075) > -0.1)
    E.blend(cv, s * 0.9, WHITE, 1.0)


def lay_vest_patches(cv):
    pos = E.pos_of("vest", cv)
    for t, z, w, h, col, th, kw in ((116, 0.92, 0.27, 0.23, "#5C6A86", WHITE, dict(rot=8.0, seed=4, pattern="stripes", col2="#46526E")),
                                    (-48, 1.05, 0.17, 0.18, "#75604A", WHITE, dict(rot=-7.0, seed=9))):
        q = vest_pt(t, z)
        E.patch(cv, pos, tuple(q), tuple(radial(q)), w, h, col, th, "#10131F", **kw)


# ---------------------------------------------------------------------------------------------------------------
# outfit


def add_tail_bones(body):
    arm = body.arm
    bpy.context.view_layer.objects.active = arm
    arm.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    parent = arm.data.edit_bones["LowerTorso"]
    for name, head, tail in TAIL:
        eb = arm.data.edit_bones.new(name)
        eb.head, eb.tail = head, tail
        eb.align_roll(Vector((0, -1, 0)))
        eb.parent = parent
        parent = eb
    bpy.ops.object.mode_set(mode="OBJECT")
    arm.select_set(False)


def outfit(body):
    K.CFG["glow"], K.CFG["neon"] = [], []
    base = under() + robe()
    al = {p.name: p for p in base}

    def push(name, parts, d, **kw):
        n = K.push_out_body(al[name].rows, K.pose_frames(body, parts), al[name].weights, d, **kw)
        al[name].measure()
        print(f"  {name}: points moved {n}")
    for sd, sx in (("Left", 1.0), ("Right", -1.0)):
        push("sleeve_" + sd, ("UpperTorso", sd + "UpperArm"), Vector((sx, 0, 0)))
        push("wrap_arm_" + sd, (sd + "UpperArm", sd + "LowerArm", sd + "Hand"),
             lambda q, sx=sx: Vector((q.x - sx * 0.96, q.y + 0.01, 0)).normalized(), reach=0.08, tol=0.01)
        push("trousers_" + sd, ("LowerTorso", sd + "UpperLeg", sd + "LowerLeg"),
             lambda q, sx=sx: Vector((q.x - sx * 0.34, q.y, 0)).normalized(), reach=0.12, tol=0.01)
    for n in ("under_body", "robe_body"):
        push(n, ("UpperTorso", "LeftUpperArm", "RightUpperArm"), lambda q: Vector((-math.copysign(1, q.x), 0, 0)), reach=0.16, tol=0.01)
    legs = ("LowerTorso", "LeftUpperLeg", "RightUpperLeg", "LeftLowerLeg", "RightLowerLeg")
    sk = al["robe_skirt"]
    sk.rows = [[q - radial(q) * 0.034 for q in row] for row in sk.rows]
    push("robe_skirt", legs, radial, reach=0.2, tol=0.004)
    sk.rows = [[q + radial(q) * 0.034 for q in row] for row in sk.rows]
    ve = vest()
    for p in base + ve:
        p.measure()
    pcs = base + ve + sash() + tails() + mat(ve[:1] + [al[n] for n in ("robe_body", "under_body", "collar_l", "collar_r")]) + feet() + medicine_box() + gourd() + spare_sandals() + hat(body)
    for p in pcs:
        for sd in ("_Left", "_Right"):  # the two sides are cut alike: one place in the atlas for both, so finer texels
            if p.name.endswith(sd) and not p.share:
                p.share = p.name[:-len(sd)]
        p.measure()
        if p.double and callable(p.weights) and p.kind == "grid" and p.name.startswith(("robe_skirt", "vest_", "flap_", "tail_")):
            p.weights = Q.shell_weights(p)
    return pcs


TITLES = {"v1a": "Wedrowiec zmierzchu v1a - niski szeroki kapelusz ze zlamanym rondem, mata na lopatkach, wezel posrodku",
          "v1b": "Wedrowiec zmierzchu v1b - gleboki kapelusz-dzwon, mata przy biodrze, jedna petla pasa z boku",
          "v3": "Wedrowiec zmierzchu v3 - rondo wyzej nad twarza, ciepla slomka, podpinka po policzku, miekkie poly",
          "v2": "Wedrowiec zmierzchu v2 - pleciony slomkowy kapelusz, dlugi czerwony pas, indygo w fale"}
LAYER_NAMES = {
    "L1_Spodnia": "biala koszula spodnia, jasny panel z przodu, spodnie, owijki na przedramionach",
    "L2_Szata": "indygowa szata zakladana na krzyz, bialy kolnierz, szerokie rekawy w fale",
    "L3_Kamizela": "pikowana kamizela z klapami na barkach, wpuszczona w pas",
    "L4_Szarfa": "czerwony pas owiniety dwa razy, sznur, wezel i petle",
    "L5_Konce": "dwa dlugie konce pasa (kosci PasTail, PasTailEnd)",
    "L6_Mata": "zwinieta mata na sznurze (sztywna)",
    "L7_Nogi": "owijki na lydkach, skarpety, slomiane sandaly",
    "L8_Kapelusz": "slomkowy kapelusz (sztywna ozdoba glowy, wagi Head)",
    "L9_Drobiazgi": "pojemnik na lekarstwa, tykwa, zapasowe sandaly"}


# ---------------------------------------------------------------------------------------------------------------
# build


SHOTS = {  # pose, yaw, centre z, ortho scale, pitch (z of the view direction)
    "front": ("rest", 0, 1.05, 7.2, 0.18), "three": ("rest", -35, 1.05, 7.2, 0.18), "side": ("rest", -90, 1.05, 7.2, 0.18),
    "side2": ("rest", 90, 1.05, 7.2, 0.18), "back": ("rest", 180, 1.05, 7.2, 0.18), "back3": ("rest", 145, 1.05, 7.2, 0.18),
    "runf": ("run", -30, 1.05, 7.2, 0.18), "runs": ("run", -90, 1.05, 7.2, 0.18), "runb": ("run", 160, 1.05, 7.2, 0.18),
    "runs2": ("run", 90, 1.05, 7.2, 0.18), "runb2": ("run", 205, 1.05, 7.2, 0.18), "walkb": ("walk", 180, 1.05, 7.2, 0.18),
    "r2b": ("run2", 180, 1.05, 7.2, 0.18), "r2s": ("run2", 90, 1.05, 7.2, 0.18), "r2s2": ("run2", -90, 1.05, 7.2, 0.18), "r2f": ("run2", 20, 1.05, 7.2, 0.18),
    "pcam": ("walk", 165, 1.05, 7.2, 0.70), "zhat": ("rest", 165, 3.4, 3.9, 0.45), "zhatf": ("rest", -25, 3.4, 3.9, 0.10),
    "zhatl": ("rest", 75, 3.4, 3.9, 0.25), "zhatr": ("rest", -100, 3.4, 3.9, 0.25), "zhatt": ("rest", 180, 3.0, 3.6, 2.5),
    "zchest": ("rest", -15, 1.3, 2.7, 0.15), "zbelt": ("rest", 30, 0.0, 2.2, 0.2), "zbeltr": ("rest", -40, 0.0, 2.2, 0.2),
    "zbeltb": ("rest", 180, 0.1, 2.4, 0.2), "zback": ("rest", 180, 1.2, 2.7, 0.2), "zhem": ("rest", 165, -1.0, 2.7, 0.2), "zsleeve": ("rest", 100, 0.7, 2.7, 0.1),
}


def set_pose(body, name):
    """The kit's poses + "run2": the other half of the stride (every limb mirrored); the sash's tails swing."""
    _pose(body, "run" if name == "run2" else name)
    if name == "run2":
        pb = body.arm.pose.bones
        for limb in ("UpperLeg", "LowerLeg", "UpperArm", "LowerArm"):
            a, b = pb["Left" + limb], pb["Right" + limb]
            a.matrix_basis, b.matrix_basis = b.matrix_basis.copy(), a.matrix_basis.copy()
    swing = SWING["run" if name == "run2" else name]
    for bn, _, _ in TAIL:
        pitch, roll = swing.get(bn, (0.0, 0.0))
        if name == "run2":
            roll = -roll
        inv = body.arm.data.bones[bn].matrix_local.to_3x3().inverted()
        body.arm.pose.bones[bn].matrix_basis = Matrix.Rotation(math.radians(pitch), 4, (inv @ X).normalized()) @ Matrix.Rotation(math.radians(-roll), 4, (inv @ Y).normalized())
    bpy.context.view_layer.update()


_pose = K.set_pose


def quick_shots(body, path, names):
    cam = K.setup_scene((440, 560), 14)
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
    sheet = Image.new("RGB", (440 * n, 560 * math.ceil(len(ims) / n)))
    for i, im in enumerate(ims):
        sheet.paste(im, (440 * (i % n), 560 * (i // n)))
    sheet.save(path)


def weld_normals(ob, prefix, skip):
    """One shading across the gores of the hat: points at the same place share their normal."""
    me = ob.data
    sel = [i for r_ in ob["piece_ranges"].split(";") for n, a, b in (r_.split(","),) if n.startswith(prefix) and not n.startswith(skip) for i in range(int(a), int(b))]
    keep = set(sel)
    acc = {}
    nv = [v.normal.copy() for v in me.vertices]
    for p in me.polygons:
        for i in p.vertices:
            if i in keep:
                k = tuple(round(x, 4) for x in me.vertices[i].co)
                acc[k] = acc.get(k, Vector()) + p.normal * p.area
    for i in sel:
        nv[i] = acc[tuple(round(x, 4) for x in me.vertices[i].co)].normalized()
    cor = [c.vector.copy() for c in me.corner_normals]
    me.normals_split_custom_set([nv[lo.vertex_index] if lo.vertex_index in keep else cor[k] for k, lo in enumerate(me.loops)])


def paint(pcs, density, mask=True):
    """(albedo, height, dye mask): the mask from painting again with two greys as the indigo: where only the indigo moved, the
    pixel is dyed."""
    global dye
    E.reset(pcs)
    albedo, height = K.paint_atlas(pcs, styles(), density)
    if not mask:
        return albedo, height, None
    res = []
    for c in ("#4A4A4A", "#747474"):
        dye = c
        res.append(K.paint_atlas(pcs, styles(), density)[0].mean(axis=2))
    dye = None
    return albedo, height, np.clip((res[1] / np.maximum(res[0], 0.02) - 1.0) / (0x74 / 0x4A - 1.0), 0, 1)


def check_layers(body, objs):
    """Cloth through cloth: pairs of pieces whose triangles cut each other in the rest, the walk and both halves of the
    run (pieces sewn, strapped or pinned together on purpose are left out)."""
    big = ("robe_", "sleeve_", "bell_", "collar_", "vest", "flap_", "under_front", "trousers_", "sash", "tail_", "loop_", "knot", "mat", "med_box", "gourd", "spare_0", "spare_1", "hat_",
           "wrap_", "sole_")
    sewn = [("robe_body", "robe_skirt"), ("robe_body", "sleeve_"), ("robe_body", "collar_"), ("collar_", "collar_"), ("collar_", "sash"), ("sleeve_", "bell_"), ("sash", "robe_"),
            ("sash", "under_front"), ("sash", "vest"), ("vest_", "vest"), ("knot", "sash"), ("knot", "loop_"), ("knot", "tail_"), ("loop_", "tail_"), ("loop_", "sash"), ("tail_", "sash"),
            ("mat", "mat"), ("hat_", "hat_"), ("wrap_leg", "trousers_"), ("wrap_tie", "wrap_leg"), ("wrap_tie", "trousers_"), ("sole_", "wrap_leg"), ("sash", "sash_cord"),
            ("vest", "collar_"), ("robe_body", "vest"), ("sleeve_", "sleeve_"), ("mat_sling", "sash"), ("mat_strap", "vest"), ("flap_", "vest"), ("flap_", "robe_body"), ("flap_", "collar_"), ("sleeve_", "vest"), ("flap_", "sleeve_"), ("mat_strap", "flap_"), ("mat_strap", "robe_body"), ("mat_strap", "sleeve_"), ("under_front", "under_front"), ("under_front", "sash"), ("mat_strap", "collar_")]
    out = {}
    for pose in ("rest", "walk", "run", "run2"):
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
                if not any((a.startswith(p) and b.startswith(q)) or (a.startswith(q) and b.startswith(p)) for p, q in sewn):
                    n = len(trees[a].overlap(trees[b]))
                    if n:
                        out[f"{pose}:{a}x{b}"] = n
    K.set_pose(body, "rest")
    print("  LAYERS", sum(out.values()), dict(sorted(out.items(), key=lambda kv: -kv[1])[:40]))
    return out


def beside(body, objs, others, path):
    """The comparison board: the old skin (png with {v} for przod / tyl), this outfit, another outfit (GLB)."""
    cam = K.setup_scene((520, 680), 28)
    cam.data.ortho_scale = 7.3
    head = body.parts["Head"]

    def views():
        out = []
        for yaw in (-30.0, 150.0):
            y = math.radians(yaw)
            d = Vector((math.sin(y), -math.cos(y), 0.18)).normalized()
            cam.location = Vector((0, 0, 1.08)) + d * 12
            cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
            out.append(K.render_to(path + ".t.png"))
        return out
    cols = [("Wedrowiec zmierzchu (nowy)", views())]
    for item in others:
        name, src = item.split("=", 1)
        if "{v}" in src:
            ims = []
            for v, ref in zip(("przod", "tyl"), cols[0][1]):
                im = Image.open(src.replace("{v}", v)).convert("RGBA")
                im = im.crop(im.getbbox())
                k = 0.72 * ref.height / im.height
                im = im.resize((int(im.width * k), int(im.height * k)), Image.LANCZOS)
                bg = Image.new("RGB", ref.size, ref.getpixel((5, 5)))
                bg.paste(im, ((bg.width - im.width) // 2, int(0.90 * bg.height) - im.height), im)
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
    G.ROW_UNIFORM = True
    lclib.clear()
    os.makedirs(out, exist_ok=True)
    body = cialo_b.build(templates)
    add_tail_bones(body)
    K.set_pose = set_pose
    pcs = outfit(body)
    K.CFG.update({"bg": INDIGO0_D, "shadow_prefixes": ("med_", "gourd", "spare_", "knot", "loop_", "mat", "chin_"),
                  "shadow_rims": (), "receivers": ("L1_Spodnia", "L2_Szata", "L3_Kamizela", "L4_Szarfa"),
                  "title_roblox": f"Wedrowiec zmierzchu {variant} - tylko mapy Roblox (kolor, normal, MR)"})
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
    atlas_img = K.to_image("wz_albedo", albedo)
    ao_img = bpy.data.images.new("wz_ao", ATLAS, ATLAS, alpha=False, float_buffer=False)
    ao_img.colorspace_settings.name = "Non-Color"
    layers = {}
    for p in pcs:
        layers.setdefault(p.layer, []).append(p)
    nrm_img = bpy.data.images.load(save(K.normal_map(height), "normal.png"))
    nrm_img.colorspace_settings.name = "Non-Color"
    em_img = bpy.data.images.new("wz_em", 8, 8, alpha=False)
    mr_img = bpy.data.images.new("wz_mr", K.PROP_SIZE, K.PROP_SIZE, alpha=False)
    mats = K.make_layer_materials(sorted(layers), atlas_img, mr_img, em_img, ao_img, nrm_img)
    objs, tris = [], {}
    for lname in sorted(layers):
        mats[lname].name = "WedrowiecZmierzchu_" + lname
        ob, t = G.make_object(lname, layers[lname], ATLAS, K.SLOTS, [mats[lname]], body.arm)
        objs.append(ob)
        tris[lname] = t
        if lname == "L8_Kapelusz":
            weld_normals(ob, "hat_", ("hat_under", "hat_lip", "hat_tip"))
    total = sum(tris.values())
    print(f"[{variant}] triangles {tris}  total {total}")
    ix = {s: k for k, s in enumerate(K.SLOTS)}
    print("   biggest", sorted(((sum(len(f) - 2 for f in G.build_piece(p, ATLAS, ix)[1]), p.name) for p in pcs), reverse=True)[:22], "HAT", [(sum(len(f) - 2 for f in G.build_piece(p, ATLAS, ix)[1]), p.name) for p in pcs if p.layer[:2] == "L8"])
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
    for p in pcs:  # cloth and felt: a soft AO (a full one reads as dirt)
        for rect, slot in ((p.rect, p.slot), (p.rect_in, (p.double or {}).get("slot"))):
            if rect is not None and slot in ("linen", "silk", "straw"):
                x, y, w, h = [int(v) for v in rect]
                sl = (slice(max(0, y - 4), y + h + 4), slice(max(0, x - 4), x + w + 4))
                shade[sl] = 0.64 + 0.36 * sb[sl] ** 0.8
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
    bpy.ops.export_scene.gltf(filepath=os.path.join(out, f"{variant}_wedrowiec_zmierzchu.glb"), export_format="GLB", use_selection=True, export_animations=False)
    rects = {r_ for p in pcs for r_ in (p.rect, p.rect_in if p.double else None) if r_ is not None}
    result = {"tris": tris, "total": total, "density": density, "clip": clip, "cuts": cuts, "widths": K.silhouette_widths(objs),
              "trunk": U.trunk_widths(objs), "use": round(sum(r_[2] * r_[3] for r_ in rects) / float(ATLAS * ATLAS), 3)}
    print("  CLIP", {f"{k[0]}:{k[1]}>{k[2]}": v for k, v in sorted(clip.items(), key=lambda q: -q[1])})

    def measure():
        with open(os.path.join(out, f"{variant}_pomiary.json"), "w", encoding="utf-8") as fh:
            json.dump(measurements(variant, result), fh, ensure_ascii=False, indent=2)
    measure()
    if a.no_render:
        return
    shoot = K.shoot

    def tall(cam, view, tmp, centre=None):  # the hat needs a taller frame
        cam.data.ortho_scale = 7.3
        return shoot(cam, view, tmp, Vector((0, 0, 1.08)))
    K.shoot = tall
    K.sheet_render(body, out, f"{variant}_widoki.png", TITLES[variant])
    ims = []
    for yaw, tgt, dist in ((-26.0, Vector((0, -0.1, 1.75)), 9.0), (158.0, Vector((0, 0.2, 1.75)), 9.0), (165.0, Vector((-0.1, 0.1, 3.45)), 5.4)):
        K.closeup_render(out, "_c.png", yaw, tgt, dist)
        ims.append(Image.open(os.path.join(out, "_c.png")).convert("RGB"))
        os.remove(os.path.join(out, "_c.png"))
    sheet = Image.new("RGB", (2700, 1000))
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
    result["bron"] = Q.hair_weapon_render(body, objs, out, f"{variant}_wlosy_bron.png")
    measure()
    if a.obok:
        Q.strip_lights()
        beside(body, objs, a.obok.split(","), os.path.join(out, f"{variant}_obok.png"))
    Q.strip_lights()
    K.roblox_render(body, out, mats, f"{variant}_roblox_mapy.png")


def measurements(variant, r):
    by = {pose: sum(v for k, v in r["clip"].items() if k[0] == pose) for pose in ("rest", "walk", "run")}
    lay = {pose: sum(v for k, v in r["cuts"].items() if k.startswith(pose + ":")) for pose in ("rest", "walk", "run", "run2")}
    return {
        "rzecz": "postac.wedrowiec_zmierzchu", "wersja": variant, "cialo": "postac.cialo_b v3",
        "trojkaty_warstwy": r["tris"], "trojkaty_razem": r["total"],
        "limity": {"stroj": 12000, "cel": "9000-11000", "warstwa": 4000, "ozdoba_glowy": 1500},
        "w_limicie": r["total"] <= 12000 and max(r["tris"].values()) <= 4000 and r["tris"]["L8_Kapelusz"] <= 1500,
        "warstwy": LAYER_NAMES,
        "materialy": {"indygo (barwione)": INDIGO0, "biala bawelna": WHITE, "czerwony jedwab": RED, "slomka": STRAW[1], "sitowie": RUSH[1], "drewno": WOOD},
        "akcesoria": ["sznur pod broda", "wiazany czub kapelusza", "latka na kapeluszu", "zwinieta mata na sznurze", "pojemnik na lekarstwa z koralikiem i kolkiem", "tykwa",
                      "zapasowe slomiane sandaly", "owijki na rekach i nogach", "sznur na pasie", "laty"],
        "neon": "brak", "pointlight": "brak", "kosci_dodatkowe": ["PasTail", "PasTailEnd"],
        "tekstury": {"atlas": 1024, "normal": 1024, "mr": 512, "maska": 1024, "wykorzystanie_atlasu": r["use"]},
        "gestosc_px_na_stud": round(r["density"], 1), "szerokosci_studs": r["widths"], "szerokosci_bez_rak_studs": r["trunk"],
        "przebicia": {"metoda": "wierzcholki stroju w ciele glebiej niz 0.012; spoczynek, chod, bieg", **by,
                      "elementy": {f"{k[0]}:{k[1]}>{k[2]}": v for k, v in sorted(r["clip"].items(), key=lambda q: -q[1])}},
        "warstwa_w_warstwie": {"metoda": "pary przecinajacych sie trojkatow roznych czesci (bez zszytych i przypietych); run2 = drugi krok biegu", **lay,
                               "pary": r["cuts"]},
        "bron_na_plecach": r.get("bron", "-")}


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
