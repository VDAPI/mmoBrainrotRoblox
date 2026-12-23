"""Outfit "Gwiezdny mag" (postac.gwiezdny_mag): the star wizard, a skin for every class (the old outfit_lc_wizard_star)
on body B v3 (tools/postac/cialo_b.py).

Signature (read from the player's camera, behind and above): the pointed felt hat with a broken, slumped tip and a wide
crumpled brim, big hand-embroidered stars and a moon on it. Under it a navy robe with a flat collar cut into star points
and cream-gold lozenge embroidery on the wide sleeves and the hem. No cape: the hat is the outfit.

Layers (one 1024 atlas; L7_Kapelusz is the only rigid part, weights Head; the rest is layered clothing):
  L1_Spodnia     grey-blue tunic, linen cuffs, trousers
  L2_Szata       the robe: body, skirt open in front, sleeves, wide bells with the lozenge cuffs
  L3_Kolnierz    the collar with star points, the low stand collar, the moon clasp, moon buttons
  L5_Pas         rust sash, belt, the astrolabe on its chain, the scroll, the pouch of star dust
  L6_Buty        boots with moon buckles
  L7_Kapelusz    the hat (rigid, Head)

Versions:
  v1a  the crown breaks at two thirds and falls to the wearer's right, the brim rolled up behind; collar with star points
  v1b  a tall crown crumpled like bellows, its tip curling forward, the brim pinned up on the right; a round collar
  v2   v1a developed (accepted)
  v3   (default) v2 polished for the game: round stitches and stars on the hat's back, three folds in the tunic's front
       and in the back of the robe, the pouch and the astrolabe clear of the robe, a bluer navy, the back brim 0.1 higher

The dye mask (vN_maska.png, white = dyed) is the navy cloth: robe, collar and hat.

CLI: /tmp/bpyenv/bin/python -I tools/postac/stroje/gwiezdny_mag.py --templates DIR --out DIR --variant v3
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
import gwiezdny_mag_haft as E  # noqa: E402
import gwiezdny_mag_kit as Q  # noqa: E402
import uczen_akademii as U  # noqa: E402
import wedrowiec as W  # noqa: E402
from gwiezdny_mag_kit import strip, stud, tube  # noqa: E402
from uczen_akademii import G, K, P, Piece, X, Y, Z, interp, lerp, ss, torso_w  # noqa: E402

ATLAS = K.ATLAS
VARIANT = "v3"

# --- palette: navy, cream-gold, grey-blue linen; one warm accent (rust), old brass, brown leather ------------------
NAVY0, NAVY0_D, NAVY0_L = "#2D344F", "#191E33", "#59637E"
FELT0, FELT0_D, FELT0_L = "#2A3049", "#151928", "#646D84"
CREAM, CREAM_D, CREAM_L = "#C0AC7C", "#8A7648", "#DCCDA2"
GOLD, GOLD_D = "#C39A4C", "#6E5226"
INK = "#1B2347"
TUNIC, TUNIC_D = "#69738C", "#474F66"
TROUSER = "#3A3B4C"
RUST, RUST_D, OCHRE = "#93452F", "#5A2A20", "#A87B3C"
LINEN, LINEN_D = "#C9BFA6", "#968A70"
LEATHER, LEATHER_L, LEATHER_D = "#4A3427", "#6E523B", "#2C1E17"
BRASS, BRASS_L = "#B08A4A", "#C9A45E"
MUD = "#7B6F62"
dye = None  # a grey used in place of the navy when the dye mask is painted

K.SLOT_PROPS["linen"] = (0.95, 0.0, 0.0, 0.0)
K.SLOT_PROPS["silk"] = (0.80, 0.0, 0.0, 0.0)
K.SLOT_PROPS["leather"] = (0.68, 0.0, 0.0, 0.0)
if "felt" not in K.SLOTS:
    K.SLOTS.append("felt")
K.SLOT_PROPS["felt"] = (1.0, 0.0, 0.0, 0.0)


def _shade(k):
    return "#%02X%02X%02X" % tuple(min(255, int(int(dye[i:i + 2], 16) * k)) for i in (1, 3, 5))


def navy():
    return (dye, _shade(0.62), _shade(1.65)) if dye else (NAVY0, NAVY0_D, NAVY0_L)


def felt():
    return (dye, _shade(0.58), _shade(1.75)) if dye else (FELT0, FELT0_D, FELT0_L)


def pal():
    n, f = navy(), felt()
    return {"main": n[0], "main_d": n[1], "main_l": n[2], "thread": CREAM, "acc": RUST, "acc_d": RUST_D, "acc_l": OCHRE,
            "hat": f[0], "hat_d": f[1], "hat_l": f[2]}


U.pal = W.pal = pal


def is_b():
    return VARIANT == "v1b"


def v3():
    return VARIANT == "v3"


def polish():
    """v3's navy, towards the brief's #2A3566; motifs measured along the cloth (E.ROUND)."""
    global NAVY0, NAVY0_D, NAVY0_L, FELT0, FELT0_D, FELT0_L
    NAVY0, NAVY0_D, NAVY0_L = "#2B345C", "#181E3A", "#566088"
    FELT0, FELT0_D, FELT0_L = "#293156", "#141A31", "#606A8E"
    E.ROUND = True


# ---------------------------------------------------------------------------------------------------------------
# the robe's shape (after baza_mag.py: the same body, a wider fall behind)

SK_Z = [0.56, 0.20, -0.065, -0.40, -0.74, -1.08, -1.42, -1.72]
SK_A = [0.712, 0.756, 0.814, 0.900, 0.982, 1.062, 1.140, 1.212]
SK_B = [0.450, 0.490, 0.546, 0.618, 0.682, 0.738, 0.790, 0.838]
SK_CY = [0.0, 0.0, 0.01, 0.02, 0.03, 0.04, 0.05, 0.06]
SK_G = [2.0, 4.6, 7.6, 11.0, 14.4, 17.0, 19.6, 21.4]
SK_AMP = [0.0, 0.012, 0.028, 0.044, 0.060, 0.074, 0.086, 0.094]
SK_N = 2.3


def skirt_at(z):
    zs = SK_Z[::-1]
    return tuple(interp(z, zs, q[::-1]) for q in (SK_A, SK_B, SK_CY, SK_AMP))


def on_skirt(t, z, out=0.0):
    a, b, cy, amp = skirt_at(z)
    x, y = G.se(math.radians(t), a + amp + out, b + amp + out, SK_N)
    return Vector((x, y + cy, z))


skirt_w = U.skirt_like


def tunic_w(p):
    return U.w_trunk(p, 0.26, 0.15)


def radial(q):
    return Vector((q.x, q.y, 0)).normalized()


FRONT_T = [-58.0, -38.0] + [4.0 * k for k in range(-6, 7)] + [38.0, 58.0]


def under():
    L, pcs = "L1_Spodnia", []
    prof = [(0.36, 0.690, 0.418, 0.0, 2.5), (0.62, 0.650, 0.402, 0.0, 2.45), (0.95, 0.742, 0.427, -0.012, 2.4),
            (1.26, 0.852, 0.444, -0.02, 2.4), (1.47, 0.872, 0.422, -0.01, 2.4), (1.625, 0.790, 0.382, 0.0, 2.35),
            (1.745, 0.620, 0.324, 0.01, 2.25), (1.84, 0.454, 0.284, 0.01, 2.1), (1.92, 0.330, 0.268, 0.01, 2.0)]
    rows = [G.ring(Vector((0, cy, z)), a, b, n, 16) for z, a, b, cy, n in prof]
    pcs.append(Piece("tunic_body", L, "linen", "tunic", torso_w, rows=rows, closed=True))
    rows = []
    for z in (-1.16, -0.90, -0.62, -0.32, -0.02, 0.30, 0.50):
        a, b, cy, _ = skirt_at(z)
        row = G.ring(Vector((0, cy, z)), a - 0.05, b - 0.03, SK_N, 17, -90 - 58, -90 + 58)
        if v3():  # finer columns where the robe opens
            row = [Vector((*G.se(math.radians(-90 + t), a - 0.05, b - 0.03, SK_N), z)) + Vector((0, cy, 0)) for t in FRONT_T]
        for q in row:
            q -= radial(q) * 0.055 * ss(20.0, 42.0, abs(math.degrees(math.atan2(q.x, -q.y)))) * ss(0.40, 0.10, z)
        rows.append(row)
    cents = [Vector((0, 0.02, r_[0].z)) for r_ in rows]
    rows, F = K.fold_rows(rows, cents, [0.026, 0.022, 0.016, 0.010, 0.004, 0.0, 0.0], 11, phase=0.9, closed=False)
    if v3():  # three real folds in the opening instead of a board
        for row, f2, k in zip(rows, F, (1.0, 0.95, 0.85, 0.65, 0.40, 0.15, 0.0)):
            for i, (q, t) in enumerate(zip(row, FRONT_T)):
                f = math.cos(2 * math.pi * (t + 1.5 * math.sin(q.z * 3)) / 16.0) * ss(30.0, 22.0, abs(t))
                q += radial(q) * (0.036 * k * f - 0.012 * k)
                f2[i] = f * k
    pcs.append(Piece("tunic_front", L, "linen", "tunic_front", tunic_w, rows=rows, closed=False, fold=F, inside=Vector((0, 0.3, -0.4))))
    for side, sx in (("Left", 1.0), ("Right", -1.0)):
        prof = [(-0.05, 0.196, 0.258), (-0.03, 0.202, 0.262), (0.10, 0.202, 0.258), (0.115, 0.182, 0.236), (0.24, 0.198, 0.234),
                (0.40, 0.208, 0.230), (0.56, 0.206, 0.220)]
        rows = [G.ring(Vector((sx * 0.96, -0.01, z)), a, b, 2.2, 12) for z, a, b in prof]
        pcs.append(Piece("sleeve_in_" + side, L, "linen", "sleeve_in", K.w_arm(side), rows=rows, closed=True))
        prof = [(-1.66, 0.250, 0.258, 0.02), (-1.36, 0.282, 0.292, 0.02), (-1.02, 0.292, 0.292, 0.0), (-0.78, 0.306, 0.306, 0.0),
                (-0.52, 0.322, 0.322, 0.0), (-0.32, 0.330, 0.330, 0.0)]
        rows = [G.ring(Vector((sx * 0.34, cy, z)), a, b, 2.1, 10) for z, a, b, cy in prof]
        pcs.append(Piece("trousers_" + side, L, "linen", "trousers", K.w_leg(side), rows=rows, closed=True))
    return pcs


BELL = [(0.18, 0.352, 0.560, 1.128), (0.31, 0.332, 0.510, 1.102), (0.45, 0.304, 0.440, 1.066), (0.59, 0.274, 0.366, 1.024),
        (0.72, 0.248, 0.302, 0.982), (0.82, 0.236, 0.266, 0.960)]


def bell_row(sx, j, off=0.0, n=16):
    """Row j of the bell sleeve (0 = the mouth), cut on a slant: high in front, hanging at the back."""
    z, a, b, cx = [lerp(p, q, j % 1.0) for p, q in zip(BELL[int(j)], BELL[min(int(j) + 1, len(BELL) - 1)])]
    c = Vector((sx * cx, 0.0, z))
    row = G.ring(c, a + off, b + off, 2.1, n)
    k = (1 - j / (len(BELL) - 1)) ** 1.5
    for q in row:
        s_ = (q.y - c.y) / b
        q.z += k * (-0.26 * s_ if s_ > 0 else -0.15 * s_)
        lim = interp(q.z, [0.0, 0.25, 0.45, 0.62, 0.75], [0.860, 0.785, 0.752, 0.746, 0.74]) - off
        q.x = sx * max(sx * q.x, lim)
    return row, c


CUFF_J = 1.55  # how far up the bell the lozenge band reaches


def robe():
    L, pcs, r = "L2_Szata", [], random.Random(23)
    prof = [(0.36, 0.738, 0.456, 0.00, 2.45, 3.0), (0.62, 0.694, 0.442, 0.00, 2.45, 3.5), (0.95, 0.786, 0.465, -0.012, 2.45, 8.0),
            (1.18, 0.874, 0.476, -0.02, 2.5, 13.0), (1.36, 0.908, 0.470, -0.015, 2.5, 19.0), (1.52, 0.894, 0.448, -0.01, 2.5, 26.0),
            (1.66, 0.802, 0.406, 0.00, 2.4, 33.0), (1.76, 0.648, 0.356, 0.01, 2.3, 39.0), (1.84, 0.490, 0.316, 0.01, 2.1, 46.0)]
    rows = [G.ring(Vector((0, cy, z)), a, b, n, 27, -90 + g, 270 - g) for z, a, b, cy, n, g in prof]
    pcs.append(Piece("robe_body", L, "linen", "robe_body", torso_w, rows=rows, closed=False, inside=Vector((0, 0, 1.1))))
    zs = SK_Z[::-1]
    rows, cents, amps = [], [], []
    for z in zs:
        a, b, cy, amp = skirt_at(z)
        g = interp(z, zs, SK_G[::-1])
        rows.append(G.ring(Vector((0, cy, z)), a, b, SK_N, 45, -90 + g, 270 - g))
        cents.append(Vector((0, cy, z)))
        amps.append(amp)
    rows, F = K.fold_rows(rows, cents, amps, 11, phase=0.4, edge_fade=0.06, closed=False)
    if v3():  # three deep folds down the back, on top of the small ones
        for row, f2 in zip(rows, F):
            for i, q in enumerate(row):
                t = math.degrees(math.atan2(q.y, q.x))
                f = math.cos(2 * math.pi * (t - 91.0) / 27.0 + 0.5 * math.sin(q.z * 1.7)) * ss(48.0, 34.0, abs(t - 91.0)) * ss(0.30, -0.75, q.z)
                q += radial(q) * (0.062 * f)
                f2[i] = f2[i] * (1 - 0.7 * ss(48.0, 34.0, abs(t - 91.0))) + 1.1 * f
    n_ = len(rows[0])
    wav = [r.uniform(-1, 1) for _ in range(n_)]
    for i, p in enumerate(rows[0]):  # a hem that has been trodden on: longer behind, uneven, the front corners rounded
        w = (wav[i] + wav[max(0, i - 1)] + wav[min(n_ - 1, i + 1)]) / 3
        dz = 0.03 * F[0][i] - 0.06 * ss(0.2, 0.8, p.y / max(1e-3, math.hypot(p.x, p.y))) + 0.050 * w
        e = min(i, n_ - 1 - i) / (n_ - 1)
        p.z += dz + 0.16 * max(0.0, 1.0 - e / 0.09) ** 2
        rows[1][i].z += dz * 0.45
    pcs.append(Piece("robe_skirt", L, "linen", "robe_skirt", skirt_w, rows=rows, closed=False, fold=F, inside=Vector((0, 0, -0.3)),
                     double={"thick": 0.024, "style": "lining", "slot": "linen", "density": 0.45}))
    for side, sx in (("Left", 1.0), ("Right", -1.0)):
        wt = K.w_arm(side)
        rows, c = [], []
        for z, q in ((0.74, 0.250), (0.86, 0.258), (1.00, 0.272), (1.16, 0.276), (1.30, 0.272)):
            cc = Vector((sx * (0.955 - 0.05 * max(0.0, z - 1.0)), 0.0, z))
            rows.append(G.ring(cc, min(q, 0.262), q, 2.1, 14))
            c.append(cc)
        for z in (1.43, 1.53, 1.60, 1.645):
            e = math.sqrt(max(0.0, 1.0 - ((z - 1.36) / 0.33) ** 2))
            outer, inner = 0.87 + 0.30 * e, interp(z, [1.43, 1.53, 1.60, 1.645], [0.80, 0.79, 0.75, 0.71])
            cc = Vector((sx * (outer + inner) / 2, 0.0, z))
            rows.append(G.ring(cc, (outer - inner) / 2, 0.255 * e, 2.1, 14))
            c.append(cc)
        rows, F = K.fold_rows(rows, c, [0.0, 0.014, 0.018, 0.012, 0.004, 0, 0, 0, 0], 5, phase=1.0)
        pcs.append(Piece("sleeve_" + side, L, "linen", "sleeve", wt, rows=rows, closed=True, fold=F, caps=(None, Vector((sx * 0.84, 0, 1.685)))))
        rb = [bell_row(sx, j) for j in range(len(BELL))]
        amps, ph = [0.034, 0.031, 0.025, 0.017, 0.007, 0.0], 0.6
        rows, F = K.fold_rows([q for q, _ in rb], [q for _, q in rb], amps, 6, phase=ph)
        pcs.append(Piece("bell_" + side, L, "linen", "bell", wt, rows=rows, closed=True, fold=F, inside=rb[2][1],
                         double={"thick": 0.020, "style": "bell_in", "slot": "silk", "density": 0.7}))
        js = (0.0, 0.02, 0.8, CUFF_J, CUFF_J + 0.06)
        rows, F = K.fold_rows([bell_row(sx, j, o)[0] for j, o in zip(js, (0.012, 0.032, 0.032, 0.030, 0.008))], [bell_row(sx, j)[1] for j in js],
                              [interp(j, range(6), amps) for j in js], 6, phase=ph)
        for q in rows[0]:
            q.z -= 0.012
        pcs.append(Piece("cuff_" + side, L, "linen", "cuff", wt, rows=rows, closed=True, fold=F, inside=bell_row(sx, 0.8)[1]))
        rows = [G.ring(Vector((sx * 0.957, 0, z)), 0.262 + d, 0.275 + d, 2.1, 14) for z, d in ((0.745, -0.004), (0.757, 0.014), (0.815, 0.014), (0.827, -0.006))]
        pcs.append(Piece("welt_" + side, L, "linen", "welt", wt, rows=rows, closed=True, inside=Vector((sx * 0.957, 0, 0.78))))
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# L3 the collar


CP = [(0.80, 1.300, 0.600, 0.03), (1.16, 1.290, 0.580, 0.02), (1.30, 1.272, 0.570, 0.02), (1.42, 1.225, 0.555, 0.02), (1.56, 1.135, 0.525, 0.02),
      (1.68, 1.000, 0.485, 0.02), (1.77, 0.830, 0.445, 0.02), (1.84, 0.660, 0.410, 0.02), (1.90, 0.515, 0.385, 0.02), (1.95, 0.480, 0.375, 0.02)]
# the points of the collar: angle, half width (degrees), depth; hand-cut, so no two alike
POINTS = [(-55, 17, 0.27), (-19, 21, 0.17), (13, 20, 0.25), (52, 21, 0.24), (91, 23, 0.44), (131, 21, 0.22), (168, 20, 0.28), (199, 21, 0.16), (234, 17, 0.25)]


def col_pt(t, z, off=0.0):
    zs = [q[0] for q in CP]
    a, b, cy = (sum(interp(z + d, zs, [q[k] for q in CP]) for d in (-0.05, 0.0, 0.05)) / 3 for k in (1, 2, 3))
    x, y = G.se(math.radians(t), a + off + 0.05 * ss(1.88, 1.70, z), b + off, 2.2)
    return Vector((x, y + cy, z))


def col_hem(t):
    base = 1.33 - 0.07 * math.exp(-((t - 90) / 60.0) ** 2)
    if is_b():
        return base - 0.10 - 0.02 * math.sin(math.radians(t * 5))
    return base - max(d * max(0.0, 1 - abs(t - c) / w) ** 0.92 for c, w, d in POINTS)


def collar(hb):
    L, pcs = "L3_Kolnierz", []
    ts = [-68 + 316.0 * i / 48 for i in range(49)]
    if not is_b():  # columns on the tips and in the notches
        want = [c for c, _, _ in POINTS] + [(a[0] + a[1] + b[0] - b[1]) / 2 for a, b in zip(POINTS, POINTS[1:])]
        for c in want:
            k = min(range(1, 48), key=lambda i: abs(ts[i] - c))
            ts[k] = float(c)
    rows, F = [], []
    vs = (0.0, 0.22, 0.45, 0.64, 0.82, 1.0)
    for j, v in enumerate(vs):
        row, f_ = [], []
        for i, t in enumerate(ts):
            tt = lerp(t, 90 + (t - 90) * (154.0 / 158.0), v)
            z = lerp(col_hem(t), 1.95, v)
            f = (0.7 * math.sin(math.radians(t * 6.3 + 40)) + 0.5 * math.sin(math.radians(t * 10.7))) * ss(0.95, 0.1, v)
            row.append(col_pt(tt, z, 0.026 * f + (0.012 if j == 0 else 0.0)))
            f_.append(f)
        rows.append(row)
        F.append(f_)
    K.push_out_arms(rows, 0.335, z1=1.26, x=0.955)
    wt = K.w_shoulders(0.62, 1.74, 1.34, 0.62, 1.06)
    pcs.append(Piece("collar", L, "linen", "collar", wt, rows=rows, closed=False, fold=F, inside=Vector((0, 0, 1.3)),
                     double={"thick": 0.022, "style": "collar_in", "slot": "linen", "density": 0.4}))
    rows = [G.ring(Vector((0, 0.03, z)), a, b, 2.3, 23, -90 + g, 270 - g) for z, a, b, g in
            ((1.90, 0.548, 0.412, 32), (1.955, 0.556, 0.432, 33), (2.02, 0.592, 0.476, 34), (2.055, 0.622, 0.508, 36))]
    K.push_out_head(rows, hb, 0.05)
    pcs.append(Piece("stand", L, "linen", "stand", "UpperTorso", rows=rows, closed=False, inside=Vector((0, 0.03, 1.98)),
                     double={"thick": 0.020, "style": "stand_in", "slot": "linen", "density": 0.5}))
    # the clasp: a brass crescent with a star in its arms, a chain to the other side
    c = Vector((0.0, col_pt(-90, 1.66).y - 0.030, 1.655))
    o = Vector((0.0, -1.0, 0.28)).normalized()
    ol = [(p[0], p[1]) for p in P.crescent_pts(0, 0, 0.165, 90.0, 0.80, 0.42, 9)]
    v, f = G.prism(ol, 0.040, c, G.mat_look(o))
    pcs.append(Piece("clasp_moon", L, "metal", "brass", "UpperTorso", verts=v, faces=f, inside=c - Z * 0.12))
    v, f = G.prism(G.star_outline(5, 0.085, 0.036), 0.030, c + Z * 0.045 + o * 0.006, G.mat_look(o), dome=0.018)
    pcs.append(Piece("clasp_star", L, "metal", "brass_l", "UpperTorso", verts=v, faces=f, inside=c + Z * 0.045))
    for s in (1, -1):
        a = col_pt(-90 + s * 36.0, 1.80, 0.020)
        pcs += U.chain_tube(a, c + X * s * 0.135 + Z * 0.02 + o * 0.01, -Z * 0.05 - Y * 0.05, f"chain_clasp_{s}", L, "UpperTorso", 0.016, 5)
        pcs.append(stud(a, Vector((a.x, a.y * 1.6, 0.2)), 0.042, f"clasp_stud_{s}", L, "UpperTorso", "brass_l", "metal"))
    return pcs


def buttons(robe_body, skirt):
    """Moon buttons: small domed discs, a crescent cut into each."""
    pcs = []
    at = [(robe_body.rows[j][1], torso_w, robe_body.rows[j][1]) for j in (2, 3, 4)]
    at += [(skirt.rows[j][-3], None, skirt.rows[j][-3]) for j in (6, 5, 4)]
    for k, (q, wt, _) in enumerate(at):
        o = Vector((q.x * 0.8, q.y, 0.05)).normalized()
        w = wt or K.w_fixed(skirt_w(q))
        pcs.append(Piece(f"button_{k}", "L3_Kolnierz", "metal", "button", w, rows=G.lathe(q + o * 0.004, o, [(0.058, 0.0), (0.054, 0.020)], 8),
                         closed=True, uvmode="norm", caps=(None, q + o * 0.034), inside=q, share="button"))
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# L5 the sash, the belt and what hangs on them


def belt_pt(t, out=0.0, z=0.47):
    x, y = G.se(math.radians(t), 0.752 + out * (0.35 + 0.65 * abs(math.sin(math.radians(t)))), 0.518 + out, 2.4)
    return Vector((x, y, z + 0.018 * math.sin(math.radians(t) + 0.4)))


def hang_w(t, z):
    return U.w_fixed(skirt_w(on_skirt(t, z)))


def belt(skirt):
    L, pcs, r = "L5_Pas", [], random.Random(5)
    rows = []  # the sash: wound twice, so its middle has a step
    for dz, o in ((-0.150, -0.030), (-0.142, 0.012), (-0.03, 0.030), (0.0, 0.012), (0.03, 0.034), (0.138, 0.012), (0.150, -0.034)):
        rows.append([belt_pt(90 + 360.0 * i / 26, o + 0.006 * math.sin(i * 2.1), 0.47) + Z * (dz + 0.012 * math.sin(i * 1.3 + dz * 20)) for i in range(26)])
    pcs.append(Piece("sash", L, "silk", "sash", torso_w, rows=rows, closed=True, inside=Vector((0, 0, 0.47))))
    rows = [[belt_pt(90 + 360.0 * i / 26, o, 0.455) + Z * dz for i in range(26)] for dz, o in ((-0.058, 0.026), (-0.054, 0.052), (0.054, 0.052), (0.058, 0.026))]
    pcs.append(Piece("belt", L, "leather", "belt", torso_w, rows=rows, closed=True, inside=Vector((0, 0, 0.45))))
    c = belt_pt(-90, 0.068, 0.455)
    v, f = G.prism([(p[0], p[1]) for p in P.crescent_pts(0, 0, 0.135, -35.0, 0.78, 0.40, 8)], 0.034, c, G.mat_look(-Y))
    pcs.append(Piece("buckle_moon", L, "metal", "brass_l", torso_w, verts=v, faces=f, inside=c - X * 0.1))
    pcs.append(tube([c - X * 0.13 - Y * 0.012, c + X * 0.12 - Y * 0.016], 0.013, 4, "buckle_pin", L, "metal", "brass", torso_w, inside=c, share="pin"))
    # the sash's end hanging at the back left, fringed
    t0 = 118.0
    rows = []
    for k, z in enumerate((-0.50, -0.48, -0.28, -0.06, 0.16, 0.40)):
        half = (0.115, 0.115, 0.108, 0.096, 0.082, 0.070)[k]
        c = on_skirt(t0 + 2.0 * k, z, 0.040 if z < 0.3 else 0.03)
        u = Z.cross(radial(c)).normalized()
        rows.append([c + u * (half * e) + radial(c) * 0.010 * math.cos(e * 3.1) - Z * 0.03 * e * (k < 2) for e in (-1, 0, 1)])
    pcs.append(Piece("sash_end", L, "silk", "sash_end", Q.surf_weights(skirt), rows=rows, closed=False, inside=Vector((0, 0, -0.1)),
                     double={"thick": 0.014, "style": "sash", "slot": "silk", "density": 0.3}))
    for k in range(5):
        q = rows[0][0].lerp(rows[0][2], (k + 0.5) / 5)
        d = Z * -r.uniform(0.10, 0.15) + X * r.uniform(-0.02, 0.02)
        pcs.append(Piece(f"fringe_{k}", L, "silk", "fringe", U.w_fixed(skirt_w(q)), rows=G.tube_rows([q + Z * 0.01, q + d * 0.5, q + d], 0.020, 3, False),
                         closed=True, uvmode="norm", inside=q + d * 0.4, share="fringe"))
    return pcs


def astrolabe():
    """A brass astrolabe the size of a palm: a graduated limb, an engraved plate, the star net with its pointers, the rule
    and a shackle, on a chain from the belt at the left front."""
    L, pcs, t = "L5_Pas", [], -50.0
    o = (U.outward(-58) + Z * 0.10).normalized()
    c = on_skirt(t, 0.0, 0.115) - Z * 0.03
    wt = hang_w(t, 0.0)
    R = G.mat_look(o)
    r = 0.205

    def at(x, z, d=0.0):
        return c + R @ Vector((x, -d, z))
    n = 16
    pr = [(r, -0.020), (r + 0.006, 0.020), (r - 0.036, 0.024), (r - 0.044, 0.006)]
    rows = [[at(math.cos(2 * math.pi * i / n) * q, math.sin(2 * math.pi * i / n) * q, d) for i in range(n)] for q, d in pr]
    pcs.append(Piece("astro_limb", L, "metal", "astro_limb", wt, rows=rows, closed=True, uvmode="norm", inside=c))
    v, f = G.prism([(math.cos(2 * math.pi * i / 12) * (r - 0.03), math.sin(2 * math.pi * i / 12) * (r - 0.03)) for i in range(12)], 0.024, c, R)
    pcs.append(Piece("astro_plate", L, "metal", "astro_plate", wt, verts=v, faces=f, inside=c))
    for k, (x, z, q) in enumerate(((0.035, 0.045, 0.100), (-0.02, -0.03, 0.135))):  # the net: two rings off centre
        path = [at(x + math.cos(2 * math.pi * i / 10) * q, z + math.sin(2 * math.pi * i / 10) * q, 0.026) for i in range(10)]
        pcs.append(tube(path, 0.010, 3, f"astro_net_{k}", L, "metal", "brass_l", wt, closed=True, inside=at(x, z, 0.02), share="net"))
    for k, (a, ln) in enumerate(((38, 0.19), (218, 0.19))):  # the rule
        a = math.radians(a)
        d, s = Vector((math.cos(a), 0, math.sin(a))), Vector((-math.sin(a), 0, math.cos(a)))
        pts = [at(*(s * -0.020).xz, 0.040), at(*(d * ln).xz, 0.036), at(*(s * 0.020).xz, 0.040)]
        v = pts + [q - o * 0.012 for q in pts]
        pcs.append(Piece(f"astro_rule_{k}", L, "metal", "brass_l", wt, verts=v, faces=[(0, 1, 2), (5, 4, 3), (0, 3, 4, 1), (1, 4, 5, 2)], inside=c, share="rule"))
    pcs.append(stud(at(0, 0, 0.034), o, 0.030, "astro_pin", L, wt, "brass", "metal"))
    top = at(0, r + 0.045)
    path = [top + R @ Vector((math.cos(2 * math.pi * i / 8) * 0.045, 0, math.sin(2 * math.pi * i / 8) * 0.045)) for i in range(8)]
    pcs.append(tube(path, 0.013, 4, "astro_ring", L, "metal", "brass_l", wt, closed=True, inside=top))
    for k, dt in enumerate((-7.0, 6.0)):
        p = belt_pt(t + dt, 0.060, 0.42)
        pcs += U.chain_tube(p, top + Z * 0.03, o * 0.03 - Z * 0.02, f"chain_astro_{k}", L, wt, 0.014, 4)
    return pcs


def stand_off(pcs, skirt, o, gap=0.060):
    """v3: moves a hanging thing out until its nearest point is `gap` off the robe; what holds it follows from the belt down."""
    bvh = K.grid_bvh([skirt])

    def points(p):
        return [q for row in p.rows for q in row] + [q for q in p.caps if q is not None] if p.kind == "grid" else p.verts
    core = [p for p in pcs if not p.name.startswith(("chain_", "pouch_loop"))]
    near = 9.0
    for q in [q for p in core for q in points(p)]:
        h = bvh.find_nearest(q)[0]
        near = min(near, (q - h).length * (1 if (q - h).dot(radial(h)) > 0 else -1))
    top = max(q.z for p in core for q in points(p))
    for p in pcs:
        for q in {id(q): q for q in points(p)}.values():
            q += o * ((gap - near) * (1.0 if p in core else ss(0.42, min(top, 0.30), q.z)))
    print(f"  {pcs[0].name}: {near:.3f} off the robe, now {gap}")
    return pcs


def scroll():
    """The star chart: a thick roll slung across the small of the back, tied with a rust ribbon, its edge unrolling."""
    L, pcs = "L5_Pas", []
    wt = K.w_fixed({"LowerTorso": 0.75, "UpperTorso": 0.25})
    a = Vector((-0.60, 0.760, 0.235))
    b = Vector((0.34, 0.700, 0.420))
    ax = (b - a).normalized()
    ln = (b - a).length
    prof = [(0.052, 0.012), (0.088, 0.0), (0.092, ln * 0.33), (0.086, ln * 0.36), (0.092, ln * 0.39), (0.090, ln), (0.050, ln - 0.012)]
    pcs.append(Piece("scroll", L, "paper", "scroll", wt, rows=G.lathe(a, ax, prof, 10, phase=20), closed=True, caps=(a + ax * 0.05, b - ax * 0.05), inside=a + ax * 0.4))
    u, v = G.frame(ax)
    # the loose edge of the paper
    rows = []
    for k in range(2):
        d = ax * (0.03 + k * (ln - 0.06))
        rows.append([a + d + (u * math.cos(q) + v * math.sin(q)) * rr for q, rr in ((-1.9, 0.094), (-1.4, 0.104), (-0.95, 0.128))])
    for k, d in enumerate((ln * 0.36,)):
        ring_ = [(u * math.cos(2 * math.pi * i / 10) + v * math.sin(2 * math.pi * i / 10)) for i in range(10)]
        rws = [[a + ax * (d + dz) + q * rr for q in ring_] for dz, rr in ((-0.040, 0.086), (-0.036, 0.102), (0.036, 0.102), (0.040, 0.086))]
        pcs.append(Piece("scroll_band", L, "leather", "strap", wt, rows=rws, closed=True, inside=a + ax * d, share="sband"))
    c = a + ax * (ln * 0.36) + Y * 0.105
    pcs.append(W.disc(c, Y + Z * 0.2, 0.066, "scroll_seal", L, wt, "seal", slot="leather", depth=0.026, dome=0.010, segs=9))
    for k, f_ in enumerate((0.12, 0.72)):  # slings from the belt
        q = a + ax * (ln * f_)
        t = belt_pt(90 - math.degrees(math.atan2(q.x, 0.95)), 0.056, 0.47)
        path = [t + Z * 0.05, t.lerp(q, 0.5) + Y * 0.03 + Z * 0.05, q + Z * 0.100 + Y * 0.02, q + Y * 0.106, q - Z * 0.098 + Y * 0.02, q - Z * 0.05 - Y * 0.09]
        pcs.append(strip(f"scroll_sling_{k}", L, "leather", "strap", wt, path, X, 0.062, 0.012, q, share="ssling"))
    return pcs


def pouch():
    """A drawstring pouch of star dust at the right front hip, its mouth puckered, the dust leaking down the robe."""
    L, pcs, t = "L5_Pas", [], -128.0
    o = U.outward(-125)
    c = on_skirt(t, -0.02, 0.165)
    wt = hang_w(t, -0.02)
    prof = [(0.050, -0.235), (0.128, -0.200), (0.165, -0.105), (0.150, 0.005), (0.092, 0.085), (0.056, 0.110), (0.088, 0.150), (0.105, 0.185)]
    rows = G.lathe(c, Z, prof, 12)
    for j, row in enumerate(rows):
        for i, q in enumerate(row):
            d = q - Vector((c.x, c.y, q.z))
            k = 1 + (0.05 if j < 4 else 0.13) * math.cos(math.pi * i)
            q.x, q.y = c.x + d.x * k, c.y + d.y * k
            q -= o * 0.20 * max(0.0, d.dot(-o)) * (j < 5)
    pcs.append(Piece("pouch", L, "leather", "pouch", wt, rows=rows, closed=True, caps=(c - Z * 0.245, c + Z * 0.120), inside=c, uvmode="norm"))
    path = [c + Z * 0.108 + (X * math.cos(2 * math.pi * i / 8) + Y * math.sin(2 * math.pi * i / 8)) * 0.066 for i in range(8)]
    pcs.append(tube(path, 0.015, 3, "pouch_cord", L, "silk", "cord", wt, closed=True, inside=c + Z * 0.108))
    for k, s in enumerate((-1, 1)):
        u = Z.cross(o).normalized()
        q = c + Z * 0.105 + o * 0.075
        e = q + u * s * 0.045 + o * 0.075 - Z * (0.17 + 0.04 * k)
        pcs.append(tube([q, q.lerp(e, 0.5) + o * 0.03, e], 0.012, 3, f"pouch_string_{k}", L, "silk", "cord", wt, share="pstring"))
        pcs.append(Piece(f"pouch_bead_{k}", L, "metal", "brass_l", wt, rows=G.lathe(e + Z * 0.02, -Z, [(0.018, 0.0), (0.030, 0.024), (0.018, 0.048)], 6),
                         closed=True, uvmode="norm", caps=(e + Z * 0.02, e - Z * 0.032), inside=e, share="bead"))
    top = belt_pt(t, 0.058, 0.46)
    pcs.append(strip("pouch_loop", L, "leather", "strap", lambda p: wt(p) if p.z < 0.3 else torso_w(p),
                     [c + Z * 0.13 + o * 0.02, top - Z * 0.12 + o * 0.03, top + o * 0.004 + Z * 0.06], Z.cross(o).normalized(), 0.070, 0.012, c - o * 0.3))
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# L6 boots


def boots():
    L = "L6_Buty"
    pcs = [p for p in U.boots() if not p.name.startswith("lace_")]
    a = cialo_b.J("LeftAnkle")
    for side, sx in (("Left", 1.0), ("Right", -1.0)):
        cc = Vector((sx * a.x, a.y + 0.025, -1.635))
        rows = [[cc + Vector((math.cos(q) * (0.306 + dr), math.sin(q) * (0.318 + dr), dz)) for q in [2 * math.pi * i / 12 for i in range(12)]]
                for dz, dr in ((-0.036, 0.0), (0.0, 0.018), (0.036, 0.0))]
        pcs.append(Piece("boot_strap_" + side, L, "leather", "strap", side + "LowerLeg", rows=rows, closed=True, inside=cc, share="bstrap"))
        o = Vector((sx * 0.55, -0.84, 0)).normalized()
        c = cc + Vector((o.x * 0.318, o.y * 0.330, 0))
        pcs.append(Piece("boot_moon_" + side, L, "metal", "button", side + "LowerLeg", rows=G.lathe(c - o * 0.008, o, [(0.066, 0.0), (0.060, 0.026)], 8),
                         closed=True, uvmode="norm", caps=(None, c + o * 0.034), inside=c, share="button"))
    for p in pcs:
        p.layer = L
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# L7 the hat

HAT_O = Vector((0.0, 0.01, 2.80))


def hat_rot():
    # sat back and to the wearer's right a little: the face stays free, the crown shows to the camera
    return Matrix.Rotation(math.radians(-2.5), 3, "Y") @ Matrix.Rotation(math.radians(-2.0 if not is_b() else 2.0), 3, "X")


def hat_w(p):
    return HAT_O + hat_rot() @ p


def bump(t, c, w):
    return ss(w, 0.0, abs((t - c + 180.0) % 360.0 - 180.0))


def brim_local(t, s):
    """The brim at angle t (-90 the face, 0 the wearer's left, 90 the back), s 0 at the crown .. 1 at the edge."""
    a, b = math.cos(math.radians(t)), math.sin(math.radians(t))
    x0, y0 = G.se(math.radians(t), 0.680, 0.695, 2.7)
    r0 = math.hypot(x0, y0)
    wav = math.sin(math.radians(5 * t + 40)) * 0.6 + math.sin(math.radians(9 * t - 70)) * 0.4
    if is_b():
        R = 1.42 + 0.035 * wav - 0.10 * bump(t, 90, 60)
        up = bump(t, 184, 56)
        z = -0.10 * s ** 2 + 0.70 * s ** 1.4 * up + 0.055 * s ** 2 * wav * (1 - up)
        R -= 0.26 * up
        z -= 0.10 * s ** 2 * bump(t, 30, 50)
    else:
        # behind, the brim is rolled up toward the crown: the stars on it face the camera and a staff on the back clears it
        up = ss(2.0, 34.0, t) * ss(172.0, 128.0, t) if -90 <= t <= 200 else 0.0
        R = 1.46 + 0.035 * wav - 0.07 * bump(t, -90, 55)
        R = lerp(R, 0.985 + 0.03 * wav, up)
        z = 0.02 * s + (0.055 * wav + 0.022 * math.sin(math.radians(8 * t + 100))) * s ** 1.5
        z -= 0.13 * s * bump(t, -36, 24) + 0.10 * s * bump(t, -152, 22) - 0.07 * s * bump(t, -8, 20)  # sharp folds
        z += up * ((0.43 if v3() else 0.33) + 0.05 * math.sin(math.radians(3 * t))) * s ** 1.7
        z -= 0.17 * s ** 1.6 * bump(t, -8, 48) + 0.06 * s ** 1.6 * bump(t, 196, 40)  # the sides hang, one lower than the other
        z += 0.05 * s ** 2 * bump(t, -118, 34) - 0.03 * s ** 2 * bump(t, -70, 26)  # a dent over the brow
    r = lerp(r0, R, s)
    return Vector((a * r, b * r, z))


def crown_spine():
    """(centre, radius, superellipse n) from the band to the tip."""
    if is_b():
        return [((0, 0, 0.0), 0.690, 2.7), ((0, 0, 0.20), 0.668, 2.6), ((0, 0.02, 0.36), 0.585, 2.4), ((0.01, 0.05, 0.47), 0.560, 2.3),
                ((0.01, 0.06, 0.55), 0.470, 2.2), ((0.03, 0.05, 0.68), 0.480, 2.1), ((0.05, 0.05, 0.83), 0.400, 2.1), ((0.05, 0.04, 0.90), 0.335, 2.0),
                ((0.02, 0.05, 1.02), 0.350, 2.0), ((-0.01, 0.06, 1.18), 0.275, 2.0), ((-0.01, 0.04, 1.25), 0.225, 2.0), ((0.02, -0.03, 1.38), 0.225, 2.0),
                ((0.04, -0.17, 1.46), 0.165, 2.0), ((0.05, -0.32, 1.44), 0.115, 2.0), ((0.05, -0.43, 1.33), 0.065, 2.0)], (0.05, -0.47, 1.24)
    return [((0, 0, 0.0), 0.690, 2.7), ((0, 0, 0.20), 0.668, 2.6), ((0.0, 0.01, 0.35), 0.585, 2.4), ((0.03, 0.03, 0.47), 0.580, 2.3),
            ((0.04, 0.05, 0.56), 0.468, 2.2), ((0.03, 0.06, 0.72), 0.470, 2.1), ((0.01, 0.07, 0.92), 0.348, 2.1), ((0.02, 0.08, 1.12), 0.335, 2.0),
            ((0.00, 0.09, 1.34), 0.268, 2.0), ((-0.10, 0.10, 1.50), 0.200, 2.0), ((-0.27, 0.11, 1.560), 0.212, 2.0), ((-0.52, 0.13, 1.52), 0.158, 2.0),
            ((-0.76, 0.15, 1.38), 0.112, 2.0), ((-0.95, 0.16, 1.17), 0.062, 2.0)], (-1.04, 0.16, 1.00)


SEAM = 62.0  # the angle of the crown's seam
CROWN_N = 17


def crown_ks():
    n = len(crown_spine()[0])
    return [0.75, 1] + [float(k) for k in range(2, n)] if is_b() else [0.85, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13]


def crown_ring(k, off=0.0):
    """Ring k of the crown (k may be fractional), in the hat's frame; the first point at the seam."""
    sp, _ = crown_spine()
    j, f = min(int(k), len(sp) - 2), k - min(int(k), len(sp) - 2)
    cs = [Vector(q[0]) for q in sp]
    c = cs[j].lerp(cs[j + 1], f)
    r = lerp(sp[j][1], sp[j + 1][1], f) + off
    n = lerp(sp[j][2], sp[j + 1][2], f)
    T = [(cs[min(i + 1, len(cs) - 1)] - cs[max(i - 1, 0)]).normalized() for i in range(len(cs))]
    T[0] = T[1] = Z.copy()
    t = T[j].lerp(T[j + 1], f).normalized()
    rot = Z.rotation_difference(t).to_matrix()
    row = []
    soft = ss(1.6, 3.2, k)
    for i in range(CROWN_N):
        an = SEAM + 360.0 * i / CROWN_N
        x, y = G.se(math.radians(an), r, r * 1.02 if k < 2 else r, n)
        # an old hat: hollows and swellings of its own on every level, the folds lie askew
        q = 1 + soft * (0.055 * math.sin(math.radians(2 * an) + 1.9 * k) + 0.040 * math.sin(math.radians(3 * an) - 2.7 * k + 1.0))
        q -= 0.16 * ss(1.8, 2.6, k) * ss(4.4, 3.4, k) * bump(an, 205, 40) + 0.10 * ss(4.6, 5.5, k) * ss(7.6, 6.4, k) * bump(an, 35, 40)
        dz = soft * ss(9.5, 8.0, k) * (0.068 * math.sin(math.radians(an) + 1.7 * k) + 0.018 * math.sin(math.radians(3 * an) + k))
        row.append(c + rot @ Vector((x * q, y * q, dz)))
    return row


def hat():
    L, pcs, r = "L7_Kapelusz", [], random.Random(17)
    nb, nf = 24, 21
    half = {"back": [180.0 * i / nb for i in range(nb + 1)], "front": [180.0 + 180.0 * i / nf for i in range(nf + 1)]}
    if not is_b():
        half["back"] = [18.0 + 160.0 * i / nb for i in range(nb + 1)]
        half["front"] = [178.0 + 200.0 * i / nf for i in range(nf + 1)]
    for nm, an in half.items():
        rows = []
        for s in (1.0, 0.58, 0.0):
            rows.append([hat_w(brim_local(t if t <= 200 else t - 360, s + (r.uniform(-0.018, 0.010) if s == 1.0 and 0 < i < len(an) - 1 else 0.0)))
                         for i, t in enumerate(an)])
        pcs.append(Piece("brim_" + nm, L, "felt", "brim_" + nm, "Head", rows=rows, closed=False, inside=HAT_O - Z * 3,
                         double={"thick": 0.036, "style": "brim_under", "slot": "felt", "density": 0.55}))
    sp, pole = crown_spine()
    rows = [[hat_w(q) for q in crown_ring(k)] for k in crown_ks()]
    crown = Piece("crown", L, "felt", "crown", "Head", rows=rows, closed=True, caps=(None, hat_w(Vector(pole))), inside=HAT_O + Z * 0.2)
    pcs.append(crown)
    # the ribbon: cream-gold with the lozenges, sat crooked; knotted at the back right, two tails over the brim
    rows = []
    for j, (z, o) in enumerate(((0.0, 0.040), (0.205, 0.032), (0.217, 0.0))):
        row = []
        for i in range(18):
            an = SEAM + 360.0 * i / 18
            x, y = G.se(math.radians(an), 0.686 - 0.07 * z + o, 0.700 - 0.07 * z + o, 2.65)
            row.append(hat_w(Vector((x, y, z + 0.022 * math.sin(math.radians(an - 40)) * (j > 0) + 0.010 * math.sin(math.radians(3 * an))))))
        rows.append(row)
    pcs.append(Piece("hat_band", L, "silk", "hat_band", "Head", rows=rows, closed=True, inside=HAT_O))
    R = hat_rot()

    def at(t, z, off):
        x, y = G.se(math.radians(t), 0.686 - 0.07 * z + off, 0.700 - 0.07 * z + off, 2.65)
        return hat_w(Vector((x, y, z)))

    def o_at(t, up=0.06):
        return (R @ Vector((math.cos(math.radians(t)), math.sin(math.radians(t)), up))).normalized()
    # the buckle: a square brass frame, a crescent for its tongue
    t = -58.0
    c, o = at(t, 0.110, 0.052), o_at(t)
    xa, za = (R @ Z).cross(o).normalized(), R @ Z
    w, h = 0.155, 0.150
    path = [c + xa * a * w + za * b * h for a, b in ((-1, -0.75), (-0.75, -1), (0.75, -1), (1, -0.75), (1, 0.75), (0.75, 1), (-0.75, 1), (-1, 0.75))]
    pcs.append(tube(path, 0.024, 4, "hat_buckle", L, "metal", "brass_l", "Head", closed=True, inside=c))
    v, f = G.prism([(p[0], p[1]) for p in P.crescent_pts(0, 0, 0.100, -30.0, 0.78, 0.42, 5)], 0.030, c + o * 0.012, G.mat_look(o))
    pcs.append(Piece("hat_buckle_moon", L, "metal", "brass_l", "Head", verts=v, faces=f, inside=c - xa * 0.07))
    # the knot and the tails
    tk = 133.0 if not is_b() else 112.0
    kc = at(tk, 0.115, 0.070)
    v, f = G.rounded_box(kc, (0.17, 0.12, 0.19), 0.045, R @ Matrix.Rotation(math.radians(tk - 90), 3, "Z") @ Matrix.Rotation(0.25, 3, "Y"), 1)
    pcs.append(Piece("hat_knot", L, "silk", "hat_knot", "Head", verts=v, faces=f, inside=kc))
    for q, (dt, drop, wd) in enumerate(((-6.0, 0.52, 0.105), (12.0, 0.33, 0.098))):
        cs = []
        for s, lf in ((0.10, 0.10), (0.40, 0.045), (0.75, 0.040), (1.02, 0.045)):
            cs.append(hat_w(brim_local(tk + dt * s, s) + Z * lf))
        out = o_at(tk + dt, 0.0)
        cs += [cs[-1] + out * 0.06 - Z * drop * 0.45, cs[-1] + out * 0.03 - Z * drop + X * 0.02]
        sd = Z.cross(out).normalized()
        rows = []
        for k, c in enumerate(cs):
            ww = wd * (0.7 + 0.42 * k / 5)
            tw = 0.022 * math.sin(k * 1.4 + q)
            rows.append([c - sd * ww + Z * tw, c + out * 0.004 + Z * 0.012, c + sd * ww - Z * tw])
        rows[-1][1].z += 0.075  # cut to a swallowtail
        pcs.append(Piece(f"hat_tail_{q}", L, "silk", "hat_tail", "Head", rows=rows[::-1], closed=False, inside=HAT_O - Z * 0.6,
                         double={"thick": 0.012, "style": "hat_tail", "slot": "silk", "density": 0.5}, share="hat_tail"))
    # a pair of dividers stuck in the ribbon at the left, a folded chart behind them
    t = 22.0 if not is_b() else 40.0
    b, o = at(t, 0.05, 0.050), o_at(t)
    u = Z.cross(o).normalized()
    top = b + (R @ Z) * 0.50 + o * 0.10 + u * 0.09
    for k, s in enumerate((-1, 1)):
        foot = b + u * (0.085 * s - 0.02) - Z * 0.03 + o * 0.03
        pcs.append(tube([foot, foot.lerp(top, 0.55) + u * 0.012 * s, top], lambda q: 0.012 + 0.010 * q, 4, f"divider_{k}", L, "metal", "brass_l", "Head", share="divider"))
    pcs.append(Piece("divider_head", L, "metal", "brass", "Head", rows=G.lathe(top - o * 0.030, o, [(0.042, 0.0), (0.042, 0.060)], 7), closed=True,
                     uvmode="norm", caps=(top - o * 0.034, top + o * 0.036), inside=top, share="dhead"))
    c = at(t + 17, 0.20, 0.040)
    o, zz = o_at(t + 17), R @ Matrix.Rotation(math.radians(11.0), 3, "Y") @ Z
    u = zz.cross(o).normalized()
    pcs.append(Piece("hat_chart", L, "paper", "chart", "Head", rows=[[c + zz * h + u * (0.11 * e) + o * w for e in (-1, 1)] for h, w in ((-0.14, 0), (0.05, 0.012), (0.17, 0.045))],
                     closed=False, double={"thick": 0.008, "style": "chart_back", "slot": "paper", "density": 0.5}, inside=c - o * 0.2))
    # the star on a chain from the tip
    tip = hat_w(Vector(pole))
    e = tip - Z * 0.17 + X * 0.01
    pcs.append(tube([tip + Z * 0.02, tip - Z * 0.08, e], 0.012, 3, "chain_tip", L, "metal", "chainlinks", "Head"))
    o = Vector((-0.25, 0.95, 0.10)).normalized()
    c = e - Z * 0.105
    v, f = G.prism(G.star_outline(5, 0.120, 0.052), 0.030, c, G.mat_look(o), dome=0.026)
    f = f + [tuple(reversed(q)) for q in []]
    pcs.append(Piece("tip_star", L, "metal", "brass_l", "Head", verts=v, faces=f, inside=c))
    if is_b():  # a moon brooch holds the pinned side
        q = hat_w(brim_local(-176, 0.62))
        o = (R @ Vector((-0.95, 0, 0.30))).normalized()
        c = q + o * 0.055
        v, f = G.prism([(p[0], p[1]) for p in P.crescent_pts(0, 0, 0.165, 20.0, 0.80, 0.42, 9)], 0.036, c, G.mat_look(o))
        pcs.append(Piece("brooch", L, "metal", "brass_l", "Head", verts=v, faces=f, inside=c))
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# where the motifs lie


def cast(piece, t, z, centre=Vector((0, 0, 0)), pitch=0.0):
    """(point, normal) of a piece seen from outside at angle t and height z (the collar and the skirt: the angle of
    their own curve)."""
    bvh = K.grid_bvh([piece])
    on = {"collar": col_pt, "robe_skirt": on_skirt}.get(piece.name)
    if on:
        q = on(t, z)
        h = bvh.find_nearest(q)
        d = radial(q)
        n = h[1] if h[1].dot(d) > 0 else -h[1]
        return tuple(h[0]), tuple((n * 0.7 + d * 0.3).normalized())
    d = Vector((math.cos(math.radians(t)), math.sin(math.radians(t)), math.tan(math.radians(pitch)))).normalized()
    c = Vector((centre.x, centre.y, z))
    h = bvh.ray_cast(c + d * 4, -d, 4)
    if h[0] is None:
        h = bvh.find_nearest(c + d)
    n = h[1] if h[1].dot(d) > 0 else -h[1]
    return tuple(h[0]), tuple((n * 0.6 + d * 0.4).normalized())


def lay_motifs(name, items):
    """items: ("star", t, z, r, options) | ("moon", ...) | ("patch", t, z, w, h, colour, options) | ("line", [(t, z)...])."""
    def f(cv):
        pc = E.REG[name]
        pos = E.pos_of(name, cv)
        for kind, *a in items:
            kw = dict(a[-1]) if isinstance(a[-1], dict) else {}
            pitch = kw.pop("pitch", 0.0)
            if kind == "line":
                pts = [cast(pc, t, z, pitch=pitch) for t, z in a[0]]
                E.thread_line(cv, pos, [q for q, _ in pts], None, kw.get("col", CREAM), kw.get("width", 0.014))
                continue
            C, N = cast(pc, a[0], a[1], pitch=pitch)
            if kind == "star":
                E.star(cv, pos, C, N, a[2], kw.pop("col", CREAM_L), kw.pop("dark", INK if not dye else _shade(0.45)), **kw)
            elif kind == "moon":
                E.moon(cv, pos, C, N, a[2], kw.pop("col", CREAM), kw.pop("dark", INK if not dye else _shade(0.45)), **kw)
            elif kind == "patch":
                E.patch(cv, pos, C, N, a[2], a[3], a[4], kw.pop("thread", CREAM_L), "#14141F", **kw)
    return f


def lay_brim_motifs(name, items):
    """The same on the brim: (kind, angle, s, size, options)."""
    def f(cv):
        pos = E.pos_of(name, cv)
        for kind, t, s, *a in items:
            kw = dict(a[-1]) if isinstance(a[-1], dict) else {}
            q = hat_w(brim_local(t, s))
            n = (hat_w(brim_local(t, s + 0.05)) - q).cross(hat_w(brim_local(t + 3, s)) - q).normalized()
            n = n if n.z > 0 else -n
            up = tuple(-(hat_w(brim_local(t, s + 0.05)) - q).normalized())
            dk = INK if not dye else _shade(0.45)
            if kind == "star":
                E.star(cv, pos, tuple(q), tuple(n), a[0], kw.pop("col", CREAM_L), dk, up=up, **kw)
            else:
                E.patch(cv, pos, tuple(q), tuple(n), a[0], a[1], a[2], kw.pop("thread", CREAM_L), "#14141F", **kw)
    return f


# ---------------------------------------------------------------------------------------------------------------
# painter layers of the hat


def lay_crumple():
    """The folds of the crown: a dark valley where a ring is pinched, a rubbed lip over it, short creases running out."""
    def f(cv):
        p = E.REG["crown"]
        sp, _ = crown_spine()
        rad = [q[1] for q in sp]
        rv = np.interp(range(len(sp)), crown_ks(), p.row_v)  # the height of every ring of the spine
        wob = E.noise(cv, 0.35, 41) * 0.040 + E.noise(cv, 0.10, 42) * 0.012
        d_, l_ = felt()[1], felt()[2]
        for k in range(2, len(sp) - 1):
            pinch = (rad[k - 1] + rad[k + 1]) / 2 - rad[k]
            sv = rv[k] * p.H
            if pinch > 0.004:
                E.crease(cv, cv.sv - sv + wob, 0.030 + 0.012 * E.noise(cv, 0.2, 60 + k), 0.52, 0.16)
            elif pinch < -0.012:
                m = np.exp(-((cv.sv - sv + wob) / 0.045) ** 2) * (0.55 + 0.6 * E.noise(cv, 0.08, 70 + k))
                E.blend(cv, np.clip(m, 0, 1) * 0.42, l_)
        r = random.Random(43)
        for _ in range(26):  # creases, more of them round the break
            sv = r.uniform(0.18, 0.90) * p.H
            half = cv.half_at(sv)
            su = r.uniform(-0.92, 0.92) * half
            a, ln = r.uniform(-0.65, 0.65) + (math.pi / 2 if r.random() < 0.3 else 0), r.uniform(0.10, 0.26)
            u = (cv.su - su) * math.cos(a) + (cv.sv - sv) * math.sin(a)
            v = -(cv.su - su) * math.sin(a) + (cv.sv - sv) * math.cos(a) + 0.35 * u * u / ln * r.choice((-1, 1))
            env = np.clip(1 - (u / ln) ** 2, 0, 1)
            cv.mul(1 - env * (0.34 * np.exp(-(v / 0.013) ** 2)) + env * 0.16 * np.exp(-((v - 0.024) / 0.014) ** 2))
            cv.hgt = cv.hgt - 0.6 * env * np.exp(-(v / 0.013) ** 2)
        E.blend(cv, np.clip(1 - cv.sv / 0.16, 0, 1) ** 1.3 * 0.65, d_)  # dark in the corner over the ribbon
        E.blend(cv, np.clip((cv.V - 0.86) / 0.14, 0, 1) * 0.35 * (0.8 + 0.5 * E.noise(cv, 0.05, 44)), l_)  # the tip rubbed pale
    return f


def lay_seam():
    """The crown's back seam: a puckered ridge, crossed by thick uneven stitches in cream thread."""
    def f(cv):
        n = E.noise(cv, 0.10, 45)
        e = cv.edge
        if v3():  # measured along the seam in space: on the flat map the stitches came out drawn long and askew
            pos, line = E.pos_of("crown", cv), [np.array(tuple(row[0]), np.float32) for row in E.REG["crown"].rows]
            best, along, run = np.full(e.shape, 9.0, np.float32), np.zeros(e.shape, np.float32), 0.0
            for a, b in zip(line, line[1:]):
                d = b - a
                ln = float(np.linalg.norm(d))
                t = np.clip(((pos - a) @ d) / ln ** 2, 0, 1)
                far = np.linalg.norm(pos - a - t[..., None] * d, axis=2)
                along = np.where(far < best, run + t * ln, along)
                best = np.minimum(best, far)
                run += ln
            e = np.where(cv.edge < 0.30, best, 9.0)
            cv.mul(1 - 0.62 * np.exp(-(e / 0.013) ** 2) + 0.20 * np.exp(-((e - 0.036) / 0.016) ** 2))
            cv.hgt = cv.hgt - 0.8 * np.exp(-(e / 0.013) ** 2)
            q = (along + np.sign(cv.su) * e * 0.25) / 0.098
            k = np.floor(q)
            m = (np.abs(q % 1 - 0.5) < 0.12) & (e < 0.052 + 0.010 * np.sin(k * 1.9 + 1.0))
            E.blend(cv, m * 0.95, CREAM, 1.0)
            cv.mul(1 - 0.35 * ((np.abs(q % 1 - 0.70) < 0.06) & (e < 0.050)))
            return
        cv.mul(1 - 0.62 * np.exp(-(e / 0.013) ** 2) + 0.20 * np.exp(-((e - 0.036) / 0.016) ** 2))
        cv.hgt = cv.hgt - 0.8 * np.exp(-(e / 0.013) ** 2)
        pk = np.exp(-(e / 0.10) ** 2) * np.maximum(0, np.sin(cv.sv * 2 * math.pi / 0.10 + 2 * n)) ** 3
        cv.mul(1 - 0.22 * pk)
        q = (cv.sv + np.sign(cv.su) * e * 0.30) / 0.088 + 0.10 * n
        k = np.floor(q)
        m = (np.abs(q % 1 - 0.5) < 0.13) & (e < 0.062 + 0.020 * np.sin(k * 1.9 + 1.0))
        E.blend(cv, m * 0.95, CREAM, 1.0)
        cv.mul(1 - 0.35 * ((np.abs(q % 1 - 0.70) < 0.06) & (e < 0.060)))
    return f


def lay_brim(back, seed):
    """The brim's felt: dark at the crown, creases across it, tide marks, a tear sewn up."""
    def f(cv):
        d_, l_ = felt()[1], felt()[2]
        n = E.noise(cv, 0.22, seed)
        E.blend(cv, np.clip((cv.V - 0.62) / 0.38, 0, 1) ** 1.4 * 0.7, d_)
        E.blend(cv, np.clip(1 - cv.V / 0.40 + 0.5 * n, 0, 1) * 0.26, l_)
        r = random.Random(seed)
        for _ in range(17):
            su = r.uniform(-0.94, 0.94) * cv.W / 2
            lean, w = r.uniform(-0.35, 0.35), r.uniform(0.010, 0.022)
            top = r.uniform(0.35, 0.95) * cv.H
            v = cv.su - su - lean * cv.sv - 0.02 * np.sin(cv.sv * 9 + su)
            env = np.clip((top - cv.sv) / (0.4 * top), 0, 1)
            cv.mul(1 - env * 0.36 * np.exp(-(v / w) ** 2) + env * 0.17 * np.exp(-((v - 1.7 * w) / w) ** 2))
            cv.hgt = cv.hgt - 0.6 * env * np.exp(-(v / w) ** 2)
        for off in (0.105, 0.150):  # two rows of quilting stitches along the edge
            s = (np.abs(cv.sv - off - 0.006 * n) < 0.0065) & (np.sin(cv.su * 2 * math.pi / 0.062 + off * 40) > -0.15)
            cv.mul(1 - 0.18 * np.exp(-((cv.sv - off) / 0.012) ** 2))
            E.blend(cv, s * 0.75, CREAM_D, 0.7)
    return f


def lay_tear(su, ln, seed=3):
    """A tear in from the edge, darned with coarse stitches."""
    def f(cv):
        r = random.Random(seed)
        v = cv.su - su - 0.20 * cv.sv - 0.012 * np.sin(cv.sv * 30)
        env = (cv.sv < ln).astype(np.float32)
        cv.mul(1 - 0.85 * env * np.exp(-(v / (0.008 + 0.014 * np.clip(1 - cv.sv / ln, 0, 1))) ** 2))
        k = 6
        for i in range(k):
            sv = ln * (i + 0.6) / k
            w = 0.05 * r.uniform(0.7, 1.2)
            m = (np.abs(cv.sv - sv - r.uniform(-0.3, 0.3) * v) < 0.0085) & (np.abs(v) < w)
            E.blend(cv, m * 0.95, OCHRE, 1.0)
    return f


# ---------------------------------------------------------------------------------------------------------------
# styles


def engrave_button(cv):
    """A crescent cut into the button."""
    a = (cv.U - 0.0) * 2 * math.pi
    r = 1 - cv.V * 0.9
    x, y = r * np.cos(a), r * np.sin(a)
    m = (np.hypot(x, y) < 0.72) & (np.hypot(x - 0.28, y - 0.08) > 0.55)
    cv.mul(np.where(m, 0.30, 1.0) * (1 - 0.3 * np.exp(-((r - 0.86) / 0.05) ** 2)))


def engrave_limb(cv):
    n = 36
    k = np.abs((cv.U * n) % 1 - 0.5)
    band = (cv.V > 0.42) & (cv.V < 0.86)
    cv.mul(1 - 0.60 * ((k < 0.13) & band) - 0.45 * np.exp(-((cv.V - 0.40) / 0.03) ** 2))


def engrave_plate():
    def cell(d, x, y, r):
        c, w = P.rgb8(P.hexf("#4A371C")), max(2, int(r * 0.055))
        for q, dx, dy in ((0.80, 0, 0), (0.52, 0, 0), (0.62, r * 0.28, -r * 0.10), (0.40, r * 0.36, -r * 0.16), (0.70, -r * 0.35, r * 0.22)):
            d.arc((x + dx - q * r, y + dy - q * r, x + dx + q * r, y + dy + q * r), 0, 360, fill=c, width=w)
        d.line((x - r * 0.95, y, x + r * 0.95, y), fill=c, width=w)
        d.line((x, y - r * 0.95, x, y + r * 0.95), fill=c, width=w)
    return U.cells(cell)


def lay_dust_specks(n, seed, top=1.0, cols=("#F1DFA8", "#D9B45E", "#FFF6DA")):
    """Star dust spilled on the cloth: glinting specks, thick at the mouth and thinning out."""
    def f(cv):
        r = random.Random(seed)

        def draw(d):
            for _ in range(n):
                x, y = r.uniform(0, cv.w), cv.h * r.random() ** 1.4 * top
                e = r.uniform(0.005, 0.013) * cv.ppu
                c = P.rgb8(P.hexf(r.choice(cols)))
                if r.random() < 0.25:
                    d.polygon(P.star_pts(x, y, e * 2.2, 4, 0.25), fill=c)
                else:
                    d.ellipse((x - e, y - e, x + e, y + e), fill=c)
        cv.overlay(draw, relief=0.4)
    return f


def lay_spill(t, z0, z1, seed=5):
    """The dust run down the robe under the pouch."""
    def f(cv):
        pos = E.pos_of("robe_skirt", cv)
        r = random.Random(seed)
        for k in range(46):
            q = r.random() ** 1.5
            z = lerp(z0, z1, q)
            p = on_skirt(t + r.gauss(0, 2.2 + 3.0 * q), z)
            d = np.linalg.norm(pos - np.array(tuple(p), np.float32), axis=2)
            E.blend(cv, E.aa(r.uniform(0.006, 0.013) - d, cv) * 0.95, r.choice(("#F1DFA8", "#D9B45E", "#FFF6DA")), 0.5)
    return f


def lay_ladder(name, t, z0, z1, step=0.150):
    """A line of small lozenges and stitches up the middle of the back."""
    def f(cv):
        pos = E.pos_of(name, cv)
        pc = E.REG[name]
        n = int((z1 - z0) / step)
        dk = INK if not dye else _shade(0.45)
        for k in range(n + 1):
            C, N = cast(pc, t, z0 + k * step)
            if k % 2 == 0:
                E.star(cv, pos, C, N, 0.062, CREAM, dk, rays=4, inner=0.50, wear=0.12, seed=k)
            else:
                a, b, dep = E.local(pos, C, N, (0, 0, 1))
                E.blend(cv, E.aa(0.018 - np.hypot(a, b), cv) * (np.abs(dep) < 0.1), GOLD, 0.9)
    return f


def styles():
    cap = U.lay_highlight_cap(0.90)
    N, ND, NL = navy()
    F, FD, FL = felt()
    b = is_b()
    st = {}
    haft = dict(ground=CREAM, ink=INK, gold=GOLD, pale=CREAM_L)
    lin = dict(weave=0.05, slub=0.05, mottle=0.08, relief=0.5, ridge=0.5)
    st["tunic"] = dict(lin, col=TUNIC, density=0.7, layers=[
        U.lay_linen_folds(0.24, 0.09), U.lay_lacing(0.70, 1.34, 0.09, CREAM, n=7, cord=0.014, eyelet=BRASS_L), Q.lay_grime("#4A4640", 0.3, 0.2, 3, 0.3), cap])
    st["tunic_front"] = dict(lin, col=TUNIC, fold_amount=0.4, layers=[
        U.lay_linen_folds(0.22, 0.11), U.lay_sewn_seams((-0.36, 0.36), 0.68, 1.18), U.lay_creases(6, 0.45, 13, 0.16),
        U.lay_patch(0.16, 0.62, 0.17, 0.16, "#7D6A55", 15, -7.0, CREAM_L), Q.lay_edge(RUST, 0.045, 0.9, edges=False, stitch=CREAM),
        W.lay_road_dust(0.4, 0.4, 17, MUD), U.lay_frayed(19, 0.03), cap])
    st["trousers"] = dict(lin, col=TROUSER, diag=True, density=0.6, layers=[U.lay_sewn_seams((0.0,), 0.7, 1.15), U.lay_creases(4, 0.4, 17, 0.14)])
    st["sleeve_in"] = dict(lin, col=LINEN, density=0.9, layers=[
        U.lay_linen_folds(0.10, 0.12), U.lay_creases(6, 0.5, 19, 0.16), Q.lay_edge(RUST, 0.030, 0.85, stitch=None), U.lay_ink(4, 0.15, 21, (0.012, 0.030)), cap])
    wool = dict(weave=0.075, weave_period=0.030, diag=True, slub=0.05, mottle=0.13, relief=0.5, ridge=0.75, col=N)
    fade = [U.lay_ash_dust(0.26, 11, 0.25, NL), U.lay_ash_dust(0.16, 13, 0.0, ND), E.lay_nap(15)]
    st["robe_body"] = dict(wool, layers=[
        U.lay_linen_folds(0.30, 0.10)] + fade + [U.lay_sewn_seams((-0.50, 0.50), 0.62, 1.22), U.lay_creases(8, 0.4, 23, 0.20),
        E.lay_lattice_edges(0.125, 0.150, seed=3, **haft), cap])
    skirt = [U.lay_linen_folds(0.36, 0.10)] + fade + [
        U.lay_gores(ND, (-0.68, -0.25, 0.25, 0.68), 0.15), U.lay_sewn_seams((-0.68, -0.25, 0.25, 0.68), 0.62, 1.22), U.lay_creases(13, 0.55, 25, 0.22),
        lay_ladder("robe_skirt", 91.0, -1.20, 0.10), lay_spill(-128.0, -0.30, -1.30),
        W.lay_road_dust(0.75, 0.35, 27, MUD),
        E.lay_lattice(0.235, 0.205, off=0.030, seed=5, **haft), E.lay_lattice_edges(0.105, 0.150, seed=7, **haft),
        lay_motifs("robe_skirt", [
            ("patch", 47.0, -0.72, 0.30, 0.27, RUST, dict(rot=9.0, seed=4, pattern="dots", col2=OCHRE)),
            ("patch", 148.0, -1.02, 0.22, 0.25, "#4C6076", dict(rot=-8.0, seed=9, pattern="stripes", col2="#36475C")),
            ("patch", -38.0, -0.86, 0.20, 0.20, OCHRE, dict(rot=6.0, seed=12))]),
        Q.lay_grime(MUD, 0.55, 0.16, 29), W.lay_edge_wear("#5C5040", 0.024, 0.7, 31, edges=False), U.lay_frayed(33, 0.03), cap]
    st["robe_skirt"] = dict(wool, fold_amount=0.50, density=1.05, layers=skirt)
    st["lining"] = dict(col="#5E566A", weave=0.05, slub=0.05, mottle=0.10, fold_amount=0.3, edge_light=0.0, layers=[W.lay_road_dust(0.4, 0.35, 35, MUD)])
    st["sleeve"] = dict(wool, fold_amount=0.34, density=0.85, layers=[
        U.lay_linen_folds(0.24, 0.10)] + fade + [U.lay_sewn_seams((0.0,), 0.62, 1.2), U.lay_creases(7, 0.5, 37, 0.20), cap])
    st["bell"] = dict(wool, fold_amount=0.38, layers=[
        U.lay_linen_folds(0.24, 0.10)] + fade + [U.lay_sewn_seams((0.0,), 0.62, 1.2), U.lay_creases(9, 0.7, 39, 0.20), cap])
    st["bell_in"] = dict(col="#8A7A55", weave=0.05, slub=0.05, mottle=0.10, fold_amount=0.4, edge_light=0.0, layers=[
        U.lay_linen_folds(0.2, 0.12), U.lay_sewn_seams((-0.5, 0.0, 0.5), 0.7, 1.15)])
    st["cuff"] = dict(lin, col=CREAM, fold_amount=0.24, density=1.1, layers=[
        lambda cv: E.lay_lattice(cv.H - 0.075, 0.235, off=0.045, seed=9, **haft)(cv), Q.lay_grime("#6B5C40", 0.35, 0.10, 41),
        W.lay_edge_wear("#7A6A48", 0.02, 0.6, 43, edges=False), cap])
    st["welt"] = dict(lin, col=CREAM_D, density=0.9, layers=[E.lay_whip(CREAM, INK, 0.03, 0.06, 45)])
    st["collar"] = dict(wool, col=("#363F68" if v3() else "#363F5C") if not dye else _shade(1.18), density=1.25, fold_amount=0.26, layers=[
        U.lay_linen_folds(0.22, 0.13), U.lay_creases(9, 0.6, 24, 0.18)] + fade + [U.lay_sewn_seams((-0.42, 0.42), 0.60, 1.2),
        lay_motifs("collar", [
            ("moon", 91.0, 1.20, 0.105, dict(rot=205.0, wear=0.10, seed=3)), ("star", 91.0, 1.02, 0.060, dict(wear=0.08, rays=4, inner=0.30)),
            ("line", [(52, 1.24), (62, 1.44), (91, 1.56), (120, 1.42), (131, 1.25)], dict(col=CREAM_D)),
            ("star", 62.0, 1.44, 0.062, dict(col=CREAM, seed=21)), ("star", 91.0, 1.56, 0.090, dict(seed=22)), ("star", 120.0, 1.42, 0.066, dict(col=CREAM, seed=23)),
            ("star", 52.0, 1.24, 0.080, dict(wear=0.10, seed=5)), ("star", 131.0, 1.25, 0.080, dict(wear=0.10, seed=6)),
            ("star", 13.0, 1.24, 0.074, dict(seed=7)), ("star", 168.0, 1.22, 0.074, dict(seed=8)),
            ("star", -55.0, 1.26, 0.070, dict(seed=9)), ("star", 234.0, 1.27, 0.070, dict(seed=10)),
            ("star", 32.0, 1.42, 0.050, dict(rays=4, inner=0.30, col=GOLD)), ("star", 148.0, 1.44, 0.050, dict(rays=4, inner=0.30, col=GOLD)),
            ("star", 78.0, 1.30, 0.042, dict(rays=4, inner=0.30, col=GOLD)), ("star", 106.0, 1.31, 0.042, dict(rays=4, inner=0.30, col=GOLD))]),
        E.lay_whip(CREAM, INK, 0.050, 0.085, 47), Q.lay_edge(CREAM, 0.045, 0.9, bottom=False), cap])
    st["collar_in"] = dict(col=ND, weave=0.05, mottle=0.1, edge_light=0.0)
    st["stand"] = dict(lin, col=CREAM, density=1.2, layers=[
        lambda cv: E.lay_lattice(cv.H - 0.02, 0.150, off=0.010, seed=11, **haft)(cv), Q.lay_grime("#6B5C40", 0.3, 0.08, 49, 0.2), cap])
    st["stand_in"] = dict(lin, col=CREAM_D, density=0.6, edge_light=0.0)
    # sash, belt, metal
    st["sash"] = dict(col=RUST, weave=0.05, slub=0.05, mottle=0.10, fold_amount=0, density=0.9, layers=[
        W.lay_wrap_folds(((0.20, 0.25), (0.48, 0.45), (0.80, 0.25)), RUST_D), U.lay_linen_folds(0.12, 0.13), cap])
    st["sash_end"] = dict(col=RUST, weave=0.05, slub=0.05, mottle=0.10, density=1.1, layers=[
        U.lay_linen_folds(0.09, 0.14), W.lay_bars([(0.10, 0.018, CREAM), (0.15, 0.012, GOLD), (0.20, 0.018, CREAM)]), cap])
    st["fringe"] = dict(col=CREAM, weave=0, slub=0, mottle=0.1)
    st["cord"] = dict(col=RUST, weave=0, slub=0, mottle=0.1, layers=[U.lay_cord_twist(0.05, RUST)])
    lea = dict(kind="leather", col=LEATHER)
    st["belt"] = dict(kind="leather", col=LEATHER_L, density=1.0, layers=[U.lay_scuffs(0.24, 33), Q.lay_stitches(LINEN_D, 0.026), U.lay_creases(12, 0.4, 34, 0.12)])
    st["strap"] = dict(lea, density=0.9, layers=[U.lay_scuffs(0.20, 35), Q.lay_stitches(LINEN_D, 0.015)])
    st["pouch"] = dict(kind="leather", col="#7A5A3C", density=1.3, layers=[
        U.lay_scuffs(0.28, 37), U.lay_creases(9, 0.6, 38, 0.28), lay_dust_specks(70, 39, 0.8)])
    st["brass"] = dict(kind="brass", col=BRASS, patina=0.30)
    st["brass_l"] = dict(kind="brass", col=BRASS_L, patina=0.16)
    st["button"] = dict(kind="brass", col=BRASS_L, patina=0.12, density=1.8, engrave=engrave_button)
    st["astro_limb"] = dict(kind="brass", col=BRASS_L, patina=0.20, density=1.5, engrave=engrave_limb)
    st["astro_plate"] = dict(kind="brass", col="#9C7A42", patina=0.25, density=1.5, layers=[engrave_plate()])
    st["chainlinks"] = dict(kind="brass", col=BRASS_L, patina=0.15, layers=[U.engrave_links()])
    st["scroll"] = dict(col="#B8A578", weave=0.0, slub=0.04, mottle=0.12, density=1.1, layers=[
        lambda cv: cv.mul(1 - 0.38 * np.exp(-(((cv.U * 1.0) % 1 - 0.10) / 0.012) ** 2)), U.lay_ash_dust(0.3, 51, 0.6, "#8D7448"),
        Q.lay_edge("#8D7448", 0.05, 0.6, top=True), lambda cv: big_const(cv)])
    st["seal"] = dict(col="#97301F", weave=0.0, mottle=0.12, density=1.8, layers=[U.lay_wax_seal()])
    st["chart"] = dict(col="#CDBC92", weave=0.0, slub=0.04, mottle=0.10, density=1.6, layers=[
        lambda cv: P.big_constellation(cv, "kasjopeja", 0.0, cv.H * 0.62, 0.075, col="#4A3E57", star_col="#8A3A28"),
        W.lay_edge_wear("#7C6540", 0.02, 0.6, 53)])
    st["chart_back"] = dict(col="#A99768", weave=0.0, mottle=0.1)
    st["boot"] = dict(lea, layers=[U.lay_scuffs(0.24, 65, "#80664E"), W.lay_road_dust(0.40, 0.45, 81, MUD)])
    st["boot_shaft"] = dict(lea, layers=[U.lay_scuffs(0.22, 67, "#80664E"), U.lay_creases(9, 0.6, 68, 0.2),
                                         U.lay_lacing(0.06, 0.50, 0.10, LINEN_D, n=5, eyelet=BRASS, cord=0.013)])
    st["boot_cuff"] = dict(kind="leather", col=LEATHER_L, layers=[U.lay_scuffs(0.18, 70), Q.lay_stitches(LINEN_D, 0.03)])
    # the hat
    fb = dict(col=F, weave=0.0, slub=0.0, mottle=0.08, fold_amount=0, relief=0.4, edge_light=0.0)
    if b:
        crown = [("star", 96, 3.42, 0.205, dict(wear=0.10, seed=61)), ("moon", 150, 3.50, 0.150, dict(rot=200.0, wear=0.12, seed=62)), ("star", 196, 3.40, 0.150, dict(seed=63)),
                 ("star", -80, 3.42, 0.180, dict(seed=64)), ("star", 20, 3.45, 0.120, dict(seed=65)), ("star", 118, 3.80, 0.085, dict(seed=66)), ("star", 70, 3.86, 0.10, dict(seed=67)),
                 ("patch", 30, 3.22, 0.24, 0.22, RUST, dict(rot=12.0, seed=3, pattern="dots", col2=OCHRE)), ("star", -30, 3.70, 0.09, dict(seed=68))]
    else:
        crown = [("line", [(84, 3.24), (110, 3.48), (120, 3.90), (166, 3.66)], dict(col=CREAM_D)),
                 ("patch", 182, 3.19, 0.28, 0.25, RUST, dict(rot=-11.0, seed=3, pattern="dots", col2=OCHRE)),
                 ("star", 110, 3.53, 0.250, dict(wear=0.08, seed=61)), ("moon", 152, 3.50, 0.185, dict(rot=205.0, wear=0.10, seed=62)),
                 ("star", 122, 3.92, 0.135, dict(seed=66, pitch=10)), ("star", 78, 3.80, 0.110, dict(seed=67, pitch=10)), ("star", 82, 3.16, 0.085, dict(rays=4, inner=0.3, col=GOLD)),
                 ("star", 134, 3.17, 0.075, dict(rays=4, inner=0.3, col=GOLD)), ("star", 100, 4.12, 0.075, dict(seed=74, pitch=20)),
                 ("star", -78, 3.54, 0.175, dict(wear=0.08, seed=64)), ("star", -116, 3.80, 0.095, dict(seed=65)), ("star", -52, 3.78, 0.095, dict(seed=68)),
                 ("moon", -128, 3.30, 0.120, dict(rot=160.0, seed=69)), ("star", 14, 3.44, 0.150, dict(seed=70)), ("star", -14, 3.20, 0.075, dict(rays=4, inner=0.3, col=GOLD)),
                 ("star", 212, 3.58, 0.120, dict(seed=71)), ("star", 25, 3.86, 0.080, dict(seed=72)), ("star", -90, 4.02, 0.080, dict(seed=73, pitch=15))]
    if v3():  # the back's stars smaller and off the pinched rings and the seam
        swap = {("star", 110): ("star", 112, 3.555, 0.190, dict(wear=0.08, seed=61)), ("star", 78): ("star", 90, 3.83, 0.090, dict(seed=67, pitch=10)),
                ("star", 122): ("star", 128, 3.95, 0.110, dict(seed=66, pitch=10)), ("star", 82): ("star", 88, 3.17, 0.080, dict(rays=4, inner=0.3, col=GOLD)),
                ("star", 100): ("star", 106, 4.14, 0.070, dict(seed=74, pitch=20))}
        crown = [swap.get(q[:2], q) if q[0] != "line" else ("line", [(90, 3.24), (112, 3.50), (126, 3.88), (160, 3.64)], q[2]) for q in crown]
    st["crown"] = dict(fb, density=1.45, layers=[E.lay_felt("crown", FD, FL, 71), lay_crumple(), lay_seam(), lay_motifs("crown", crown), cap])
    if b:
        bb = [("star", 60, 0.62, 0.13, dict(seed=81)), ("star", 110, 0.60, 0.10, dict(seed=82)), ("patch", 140, 0.70, 0.24, 0.24, OCHRE, dict(seed=83))]
        bf = [("star", -60, 0.60, 0.12, dict(seed=84)), ("star", -110, 0.55, 0.10, dict(seed=85)), ("star", -20, 0.62, 0.10, dict(seed=86))]
    else:
        bb = [("star", 36, 0.62, 0.125, dict(seed=81)), ("star", 64, 0.48, 0.060, dict(seed=82, rays=4, inner=0.3, col=GOLD)),
              ("star", 118, 0.55, 0.080, dict(seed=87)), ("patch", 166, 0.80, 0.27, 0.25, OCHRE, dict(seed=83, rot=14.0, thread=CREAM_L))]
        bf = [("star", -146, 0.60, 0.140, dict(seed=84)), ("star", -112, 0.62, 0.070, dict(seed=85, rays=4, inner=0.3, col=GOLD)),
              ("star", -84, 0.55, 0.095, dict(seed=88)), ("star", -22, 0.60, 0.150, dict(seed=86)), ("star", 8, 0.45, 0.070, dict(seed=89, rays=4, inner=0.3, col=GOLD))]
    whip = [E.lay_whip(CREAM, INK, 0.060, 0.095, 55)]
    st["brim_back"] = dict(fb, density=1.35, layers=[E.lay_felt("brim_back", FD, FL, 73), lay_brim(True, 74), lay_brim_motifs("brim_back", bb), lay_tear(0.35, 0.24)] + whip + [cap])
    st["brim_front"] = dict(fb, density=1.15, layers=[E.lay_felt("brim_front", FD, FL, 75), lay_brim(False, 76), lay_brim_motifs("brim_front", bf), lay_tear(-0.70, 0.30, 4)] + whip + [cap])
    st["brim_under"] = dict(col="#A6864F", weave=0.05, slub=0.05, mottle=0.12, density=0.55, edge_light=0.0, layers=[
        U.lay_sewn_seams(tuple(-0.92 + 0.23 * k for k in range(9)), 0.62, 1.15), Q.lay_grime("#4C4230", 0.55, 0.3, 77, 0.8), E.lay_whip(CREAM, INK, 0.05, 0.095, 57)])
    st["hat_band"] = dict(lin, col=CREAM, density=1.3, layers=[
        lambda cv: E.lay_lattice(cv.H - 0.045, 0.185, off=0.030, seed=13, **haft)(cv), Q.lay_grime("#6B5C40", 0.4, 0.07, 58, 0.25), cap])
    st["hat_knot"] = dict(lin, col=CREAM, density=1.2, layers=[U.lay_linen_folds(0.07, 0.22), Q.lay_grime("#6B5C40", 0.3, 0.1, 59)])
    st["hat_tail"] = dict(lin, col=CREAM, density=1.2, layers=[
        U.lay_linen_folds(0.09, 0.14), W.lay_bars([(0.14, 0.022, INK), (0.20, 0.014, GOLD), (0.26, 0.022, INK)]), Q.lay_grime("#6B5C40", 0.4, 0.15, 60),
        W.lay_edge_wear("#8A7850", 0.012, 0.6, 61), cap])
    for v in st.values():
        v.setdefault("layers", [])
    return st


def big_const(cv):
    P.big_constellation(cv, "kasjopeja", 0.0, cv.H * 0.70, 0.12, col="#4A3E57", star_col="#8A3A28", rot=80.0)


# ---------------------------------------------------------------------------------------------------------------
# outfit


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
        push("sleeve_in_" + sd, (sd + "UpperArm", sd + "LowerArm", sd + "Hand"),
             lambda q, sx=sx: Vector((q.x - sx * 0.96, q.y + 0.01, 0)).normalized(), reach=0.08, tol=0.01)
        push("trousers_" + sd, ("LowerTorso", sd + "UpperLeg", sd + "LowerLeg"),
             lambda q, sx=sx: Vector((q.x - sx * 0.34, q.y, 0)).normalized(), reach=0.12, tol=0.01)
    for n in ("tunic_body", "robe_body"):
        push(n, ("UpperTorso", "LeftUpperArm", "RightUpperArm"), lambda q: Vector((-math.copysign(1, q.x), 0, 0)), reach=0.16, tol=0.01)
    legs = ("LowerTorso", "LeftUpperLeg", "RightUpperLeg", "LeftLowerLeg", "RightLowerLeg")
    push("tunic_front", legs, radial, reach=0.2, tol=0.008)
    sk = al["robe_skirt"]
    sk.rows = [[q - radial(q) * 0.034 for q in row] for row in sk.rows]
    push("robe_skirt", legs, radial, reach=0.2, tol=0.004)
    sk.rows = [[q + radial(q) * 0.034 for q in row] for row in sk.rows]
    pcs = base + collar(K.head_bvh(body)) + buttons(al["robe_body"], sk) + belt(sk) + (stand_off(astrolabe(), sk, U.outward(-58)) if v3() else astrolabe()) + scroll() + (stand_off(pouch(), sk, U.outward(-125)) if v3() else pouch()) + boots() + hat()
    for p in pcs:
        for sd in ("_Left", "_Right"):  # the two sides are cut alike: one place in the atlas for both, so finer texels
            if p.name.endswith(sd) and not p.share:
                p.share = p.name[:-len(sd)]
        p.measure()
        if p.double and callable(p.weights) and p.kind == "grid" and p.name in ("collar", "robe_skirt"):
            p.weights = Q.shell_weights(p)
    return pcs


TITLES = {"v1a": "Gwiezdny mag v1a - czub zlamany w bok, rondo podwiniete z tylu, kolnierz w gwiezdne zeby",
          "v1b": "Gwiezdny mag v1b - wysoki stozek w harmonijke, czub do przodu, rondo podpiete z prawej",
          "v3": "Gwiezdny mag v3 - jak v2: faldy z przodu i z tylu, wyzsze rondo z tylu, rowny haft na kapeluszu",
          "v2": "Gwiezdny mag v2 - filcowy kapelusz ze zlamanym czubem i haftowanymi gwiazdami, granatowa szata z haftem w romby"}
LAYER_NAMES = {
    "L1_Spodnia": "szaroblekitna tunika, lniane mankiety, spodnie",
    "L2_Szata": "granatowa szata (rozcieta z przodu), rekawy, szerokie dzwony z haftem w romby",
    "L3_Kolnierz": "kolnierz wyciety w gwiezdne zeby, stojka, zapinka-ksiezyc, guziki-ksiezyce",
    "L5_Pas": "rdzawa szarfa, pas z klamra-ksiezycem, astrolabium na lancuszku, zwoj, sakiewka z gwiezdnym pylem",
    "L6_Buty": "sznurowane buty z guzami-ksiezycami",
    "L7_Kapelusz": "kapelusz (sztywna ozdoba glowy, wagi Head)"}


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
    """The kit's poses + "run2": the other half of the stride (every limb mirrored)."""
    _pose(body, "run" if name == "run2" else name)
    if name == "run2":
        pb = body.arm.pose.bones
        for limb in ("UpperLeg", "LowerLeg", "UpperArm", "LowerArm"):
            a, b = pb["Left" + limb], pb["Right" + limb]
            a.matrix_basis, b.matrix_basis = b.matrix_basis.copy(), a.matrix_basis.copy()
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


def paint(pcs, density, mask=True):
    """(albedo, height, dye mask): the mask from painting again with two greys as the navy: where only the navy moved, the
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
    big = ("robe_", "sleeve_", "bell_", "cuff_", "collar", "stand", "tunic_front", "trousers_", "sash", "astro_limb", "pouch", "scroll", "brim_", "crown",
           "boot_shaft", "boot_cuff", "hat_tail")
    sewn = [("robe_body", "robe_skirt"), ("robe_body", "sleeve_"), ("collar", "stand"), ("sleeve_", "bell_"), ("bell_", "cuff_"), ("sleeve_", "cuff_"),
            ("sash", "robe_"), ("sash", "tunic_front"), ("brim_", "crown"), ("hat_tail", "crown"), ("scroll", "scroll"), ("pouch", "pouch"), ("sash", "sash"),
            ("stand", "robe_body"), ("collar", "robe_body"), ("scroll", "sash"), ("hat_tail", "brim_"), ("boot_", "boot_"), ("trousers_", "boot_"), ("sleeve_", "sleeve_"), ("hat_tail", "hat_tail"), ("brim_", "brim_")]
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
    cols = [("Gwiezdny mag (nowy)", views())]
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
    if v3():
        polish()
    G.ROW_UNIFORM = True
    lclib.clear()
    os.makedirs(out, exist_ok=True)
    body = cialo_b.build(templates)
    K.set_pose = set_pose
    pcs = outfit(body)
    K.CFG.update({"bg": NAVY0_D, "shadow_prefixes": ("chain_", "clasp", "button", "buckle", "astro_", "scroll", "pouch", "hat_buckle", "divider", "hat_knot"),
                  "shadow_rims": (), "receivers": ("L1_Spodnia", "L2_Szata", "L3_Kolnierz", "L5_Pas", "L7_Kapelusz"),
                  "title_roblox": f"Gwiezdny mag {variant} - tylko mapy Roblox (kolor, normal, MR)"})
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
    atlas_img = K.to_image("gm_albedo", albedo)
    ao_img = bpy.data.images.new("gm_ao", ATLAS, ATLAS, alpha=False, float_buffer=False)
    ao_img.colorspace_settings.name = "Non-Color"
    layers = {}
    for p in pcs:
        layers.setdefault(p.layer, []).append(p)
    nrm_img = bpy.data.images.load(save(K.normal_map(height), "normal.png"))
    nrm_img.colorspace_settings.name = "Non-Color"
    em_img = bpy.data.images.new("gm_em", 8, 8, alpha=False)
    mr_img = bpy.data.images.new("gm_mr", K.PROP_SIZE, K.PROP_SIZE, alpha=False)
    mats = K.make_layer_materials(sorted(layers), atlas_img, mr_img, em_img, ao_img, nrm_img)
    objs, tris = [], {}
    for lname in sorted(layers):
        mats[lname].name = "GwiezdnyMag_" + lname
        ob, t = G.make_object(lname, layers[lname], ATLAS, K.SLOTS, [mats[lname]], body.arm)
        objs.append(ob)
        tris[lname] = t
    total = sum(tris.values())
    print(f"[{variant}] triangles {tris}  total {total}")
    ix = {s: k for k, s in enumerate(K.SLOTS)}
    print("   biggest", sorted(((sum(len(f) - 2 for f in G.build_piece(p, ATLAS, ix)[1]), p.name) for p in pcs), reverse=True)[:22], "HAT", [(sum(len(f) - 2 for f in G.build_piece(p, ATLAS, ix)[1]), p.name) for p in pcs if p.layer[:2] == "L7"])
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
            if rect is not None and slot in ("linen", "silk", "felt"):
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
    bpy.ops.export_scene.gltf(filepath=os.path.join(out, f"{variant}_gwiezdny_mag.glb"), export_format="GLB", use_selection=True, export_animations=False)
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
        "rzecz": "postac.gwiezdny_mag", "wersja": variant, "cialo": "postac.cialo_b v3",
        "trojkaty_warstwy": r["tris"], "trojkaty_razem": r["total"],
        "limity": {"stroj": 12000, "cel": "9000-11000", "warstwa": 4000, "ozdoba_glowy": 1500},
        "w_limicie": r["total"] <= 12000 and max(r["tris"].values()) <= 4000 and r["tris"]["L7_Kapelusz"] <= 1500,
        "warstwy": LAYER_NAMES,
        "materialy": {"welna granatowa (barwiona)": NAVY0, "filc kapelusza (barwiony)": FELT0, "haft kremowo-zloty": [CREAM, GOLD], "len szaroblekitny": TUNIC,
                      "rdzawa szarfa": RUST, "skora": [LEATHER, LEATHER_L], "mosiadz": BRASS, "papier": "#CDBC92"},
        "akcesoria": ["klamra kapelusza z ksiezycem", "wezel i konce wstegi", "cyrkiel", "zlozona mapka", "gwiazda na lancuszku przy czubie",
                      "zapinka-ksiezyc", "6 guzikow-ksiezycow", "astrolabium", "zwoj z pieczecia", "sakiewka z gwiezdnym pylem", "szarfa z fredzlami", "laty"],
        "neon": "brak", "pointlight": "brak", "kosci_dodatkowe": "brak",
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
