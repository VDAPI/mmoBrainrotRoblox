"""Outfit "Druid Jesieni" (postac.druid_jesieni): the autumn druid, a Mage's skin (the old outfit_mage_autumn) on body B v3
(tools/postac/cialo_b.py).

Signature (read from the player's camera, behind and above): a cloak of overlapping oak and maple leaves, amber, rust and
bark brown, from the shoulders to the waist, its lower edge ragged with whole leaves; under it a long rust robe woven with
falling leaves. Moss green (the roll at the neck, the sash, the bindings) holds the warm colours apart.

Layers (one 1024 atlas, all layered clothing):
  L1_Spodnia   oat linen neckcloth and tight sleeves, trousers, the bark brown front panel with an embroidered oak twig
  L2_Szata     the rust robe: body, wrapped front with a moss edge, the skirt with sewn-on leaves, bell sleeves
  L3_Liscie    the cloak: a cloth painted with leaf litter and rows of leaf meshes on it (bone Cape1, Cape2)
  L4_Barki     the moss roll at the neck, the clasp of two slices of wood, moss and two mushrooms on the left shoulder
  L5_Pas       a moss sash with a belt of twisted roots, acorns, rowan, the herb bag, leaves hanging at the hips
  L6_Buty      boots with wraps, bark bracers, a twig bracelet

Versions:
  v1a  an even cloak to the waist all round
  v1b  a cloak that runs out in a long tail of leaves to the calves and a standing collar of maple leaves
  v2   v1a developed (accepted at 100)
  v3   (default) v2 polished for the game: the leaves go from dark rust at the neck to light amber at the edge, no bare cloth
       in the middle of the back, leaves clear of the staff and of the sleeves, a herb bag with a flap

The dye mask (vN_maska.png, white = dyed) is the rust cloth of the robe.

CLI: /tmp/bpyenv/bin/python -I tools/postac/stroje/druid_jesieni.py --templates DIR --out DIR --variant v3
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
from mathutils import Vector  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402

import numpy as np  # noqa: E402

from PIL import Image  # noqa: E402

import cialo_b  # noqa: E402
import druid_jesieni_kit as Q  # noqa: E402
import druid_jesieni_liscie as F  # noqa: E402
import lclib  # noqa: E402
import uczen_akademii as U  # noqa: E402
import wedrowiec as W  # noqa: E402
import zelazny_lord_kit as ZK  # noqa: E402
from druid_jesieni_kit import mix, noise, strip  # noqa: E402
from uczen_akademii import G, K, P, Piece, X, Y, Z, interp, lerp, ss, torso_w  # noqa: E402

ATLAS = K.ATLAS
VARIANT = "v3"

# --- palette: rust wool, amber and brown leaves, bark, oat linen; moss green as the counterweight ---------------------
RUST, RUST_D, RUST_L = "#6C4535", "#3E271D", "#A28370"
AMBER, AMBER_D, AMBER_L = "#B27B38", "#6B4521", "#DDB876"
BARK, BARK_D, BARK_L = "#4B3A2E", "#2A2019", "#8C7560"
MOSS, MOSS_D, MOSS_L = "#5D6242", "#373C28", "#969A6C"
OAT, OAT_D = "#A8997C", "#6E624C"
LEATHER, LEATHER_L = "#553B2A", "#8A6B50"
BRASS = "#94783F"
BERRY = "#8C2F24"
CAP, STEM = "#C9A476", "#D8CBAE"
MUD = "#7A6A56"
main_override = None

# the leaves: (colour, light, dark)
LV = {"amber": ("#B47C36", "#DDB36A", "#6A431F"), "gold": ("#A47C44", "#D0AE78", "#614425"), "rust": ("#8F4E2D", "#C48657", "#4C2A1B"),
      "wine": ("#73392C", "#AC6F55", "#3C211B"), "umber": ("#66482F", "#A5845C", "#35261A"), "olive": ("#6F6838", "#A9A168", "#3C3A20")}

for _s, _p in (("leaf", (0.78, 0.0, 0.0, 0.0)), ("moss", (0.97, 0.0, 0.0, 0.0)), ("wood", (0.80, 0.0, 0.0, 0.0)), ("mush", (0.55, 0.0, 0.0, 0.0)),
               ("berry", (0.50, 0.0, 0.0, 0.0)), ("iron", (0.55, 0.60, 0.0, 0.0))):
    if _s not in K.SLOTS:
        K.SLOTS.append(_s)
    K.SLOT_PROPS[_s] = _p
K.SLOT_PROPS["linen"] = (0.93, 0.0, 0.0, 0.0)
K.SLOT_PROPS["leather"] = (0.62, 0.0, 0.0, 0.0)
K.SLOT_PROPS["thread"] = (0.75, 0.0, 0.0, 0.0)

CAPE_CHAIN = [("Cape1", Vector((0.0, 0.46, 1.35)), Vector((0.0, 0.62, 0.62))),
              ("Cape2", Vector((0.0, 0.62, 0.62)), Vector((0.0, 0.74, -0.45)))]
CAPE_SWING = {"rest": (0.0, 0.0), "walk": (5.0, 8.0), "run": (12.0, 22.0)}


def rust():
    return main_override or RUST


def pal():
    return {"main": rust(), "main_d": RUST_D, "main_l": RUST_L, "thread": OAT, "acc": MOSS, "acc_d": MOSS_D, "acc_l": MOSS_L,
            "hat": BARK, "hat_d": BARK_D, "hat_l": BARK_L}


U.pal = W.pal = pal  # the shared painter layers take this outfit's colours


def is_b():
    return VARIANT == "v1b"


def is_3():
    return VARIANT == "v3"


# ---------------------------------------------------------------------------------------------------------------
# geometry helpers


def pt_tube(path, radii, sides, up=None, flat=1.0):
    """Rings along a path without twist (parallel transport); point 0 of every ring looks along `up`."""
    m = len(path)
    tg = [(path[min(k + 1, m - 1)] - path[max(k - 1, 0)]).normalized() for k in range(m)]
    u = up if up is not None else (Z if abs(tg[0].z) < 0.9 else X)
    rows = []
    for k in range(m):
        u = (u - tg[k] * u.dot(tg[k])).normalized()
        v = tg[k].cross(u)
        r = radii[k]
        rows.append([path[k] + u * (math.cos(a) * r * flat) + v * (math.sin(a) * r)
                     for a in [2 * math.pi * i / sides for i in range(sides)]])
    return rows


def tatter(n, seed, seg=(3, 6), depth=(0.12, 0.40), wave=0.03, ends=True):
    """How far each point of a torn hem is pulled up: tongues of uneven width with a sharp slit between them."""
    r = random.Random(seed)
    dz = [r.uniform(-wave, wave) for _ in range(n)]
    i = r.randint(*seg) if ends else r.randint(1, seg[1] - 1)
    while i < n - 1:
        d = r.uniform(*depth)
        dz[i] = d
        k = r.choice((-1, 1))
        if 0 < i + k < n - 1:
            dz[i + k] = d * r.uniform(0.30, 0.55)  # one side of the slit hangs open
        i += r.randint(*seg)
    return dz


def radial(q):
    return Vector((q.x, q.y, 0)).normalized()


# ---------------------------------------------------------------------------------------------------------------
# L1 under the robe


TP = [(0.30, 0.752, 0.486, 0.000, 2.40), (0.50, 0.722, 0.466, 0.000, 2.40), (0.72, 0.716, 0.462, 0.000, 2.40),
      (0.95, 0.790, 0.480, -0.010, 2.40), (1.18, 0.874, 0.492, -0.018, 2.45), (1.36, 0.910, 0.488, -0.015, 2.45),
      (1.52, 0.894, 0.464, -0.010, 2.45), (1.66, 0.802, 0.420, 0.000, 2.40), (1.76, 0.652, 0.368, 0.010, 2.30),
      (1.85, 0.500, 0.336, 0.010, 2.10)]


def on_torso(t, z, out=0.0):
    zs = [q[0] for q in TP]
    a, b, cy, n = (interp(z, zs, [q[k] for q in TP]) for k in (1, 2, 3, 4))
    x, y = G.se(math.radians(t), a + out, b + out, n)
    return Vector((x, y + cy, z))
SK_Z = [0.50, 0.18, -0.16, -0.54, -0.94, -1.32, -1.78]
SK_A = [0.746, 0.782, 0.842, 0.924, 1.003, 1.074, 1.165]
SK_B = [0.484, 0.518, 0.576, 0.648, 0.718, 0.776, 0.842]
SK_CY = [0.0, 0.0, 0.012, 0.024, 0.036, 0.05, 0.06]
SK_G = [3.0, 6.2, 10.0, 14.0, 17.5, 20.3, 23.0]
SK_AMP = [0.0, 0.010, 0.026, 0.042, 0.057, 0.069, 0.078]
SK_N = 2.3


def skirt_at(z):
    zs = SK_Z[::-1]
    return tuple(interp(z, zs, q[::-1]) for q in (SK_A, SK_B, SK_CY, SK_AMP))


def on_skirt(t, z, out=0.0):
    a, b, cy, amp = skirt_at(z)
    x, y = G.se(math.radians(t), a + amp + out, b + amp + out, SK_N)
    return Vector((x, y + cy, z))


skirt_w = U.skirt_like


def tongue_w(sx):
    """One leg only; under the knee the cloth goes with the shin, so it folds over the raised thigh and hangs."""
    side = "Left" if sx > 0 else "Right"

    def f(p):
        up, hip, lo = ss(0.32, 0.64, p.z), ss(-0.50, 0.08, p.z), ss(-0.82, -1.34, p.z) * 0.92
        k = (1 - up) * (1 - hip)
        lag = 0.36 * (1 - 0.5 * lo)  # hangs a little behind the leg: a board otherwise
        return {b: v for b, v in {"UpperTorso": up, "LowerTorso": (1 - up) * hip + k * lag, side + "UpperLeg": k * (1 - lo) * (1 - lag),
                                  side + "LowerLeg": k * lo * (1 - lag)}.items() if v > 1e-4}
    return f


def under():
    L = "L1_Spodnia"
    pcs = [p for p in U.shirt() if p.name.startswith("trousers_")]
    for p in pcs:
        p.layer, p.style = L, "trousers"
    r = random.Random(9)
    rows = []  # the neckcloth: oat linen wound round the throat, loose on the chest in the robe's opening
    for z, a, b in ((1.62, 0.640, 0.424), (1.74, 0.560, 0.392), (1.80, 0.500, 0.372), (1.83, 0.512, 0.384), (1.90, 0.462, 0.360),
                    (1.915, 0.474, 0.368), (1.975, 0.430, 0.345), (1.97, 0.390, 0.315)):
        row = G.ring(Vector((0, 0.01, z)), a, b, 2.1, 12)
        for q in row:
            q.z += r.uniform(-0.010, 0.010)
            if z < 1.70 and q.y < 0:
                q.z -= 0.26 * ss(0.50, 0.0, abs(q.x))
                q.y -= 0.050 * ss(0.50, 0.0, abs(q.x))
        rows.append(row)
    pcs.append(Piece("neckcloth", L, "linen", "neckcloth", "UpperTorso", rows=rows, closed=True, inside=Vector((0, 0, 1.8))))
    # two front tongues in the robe's split, bark brown linen with an embroidered oak twig: each goes with its own leg, so the front
    # opens in the run (one panel across both legs was dragged into streaks)
    for side, sx in (("Left", 1.0), ("Right", -1.0)):
        rows, C = [], 7
        for z in (-1.40, -1.16, -0.94, -0.66, -0.32, 0.02, 0.44):
            a, b, cy, _ = skirt_at(z)
            half = interp(z, [-1.42, 0.46], [36.0, 32.0])
            t0, t1 = (-93.0, -90 + half) if sx > 0 else (-90 - half, -85.0)
            up = 0.012 + (0.020 if sx < 0 else 0.0)
            row = G.ring(Vector((0, cy, z)), a - 0.055 + up, b - 0.045 + up, SK_N, C, t0, t1)
            for i, q in enumerate(row):
                q += radial(q) * (0.022 * math.sin(i * 2.1 + 0.5 * z + sx) * ss(0.3, -0.7, z) - 0.045 * ss(20.0, 36.0, abs(math.degrees(math.atan2(q.x, -q.y)))))
            rows.append(row)
        for i, q in enumerate(rows[0]):
            u = i / (C - 1) if sx > 0 else 1 - i / (C - 1)
            q.z += (0.05, -0.05, -0.10, -0.03, 0.03, 0.10, 0.16)[int(round(u * 6))]
        pcs.append(Piece("panel_" + side, L, "linen", "panel_" + side, tongue_w(sx), rows=rows, closed=False, inside=Vector((0, 0.3, -0.4)),
                         double={"thick": 0.014, "rim_only": True, "style": "panel_" + side}))
    for side, sx in (("Left", 1.0), ("Right", -1.0)):  # tight sleeves of the tunic under the bells
        prof = [(0.10, 0.204, 0.256), (0.24, 0.204, 0.238), (0.40, 0.210, 0.232), (0.58, 0.208, 0.222)]
        c = [Vector((sx * 0.96, -0.01, z)) for z, _, _ in prof]
        rows = [G.ring(cc, a, b, 2.2, 12) for cc, (z, a, b) in zip(c, prof)]
        pcs.append(Piece("sleeve_in_" + side, L, "linen", "sleeve_in", K.w_arm(side), rows=rows, closed=True))
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# L2 the robe


BELL = [(0.20, 0.350, 0.500, 1.110), (0.38, 0.312, 0.428, 1.076), (0.56, 0.276, 0.350, 1.026),
        (0.74, 0.250, 0.290, 0.977), (0.82, 0.244, 0.272, 0.960)]


def bell_row(sx, j, n=14):
    """Row j of the bell sleeve (0 = the mouth): cut on a slant, high in front, hanging in a point at the back."""
    z, a, b, cx = BELL[j]
    c = Vector((sx * cx, 0.0, z))
    row = G.ring(c, a, b, 2.1, n)
    k = (1 - j / (len(BELL) - 1)) ** 1.5
    for q in row:
        s_ = (q.y - c.y) / b
        q.z += k * (-0.26 * s_ if s_ > 0 else -0.14 * s_)
    return row, c


def robe():
    L = "L2_Szata"
    pcs = []
    rows = [G.ring(Vector((0, cy, z)), a, b, n, 16) for z, a, b, cy, n in TP if z not in (0.50, 1.52)]
    pcs.append(Piece("robe_torso", L, "linen", "robe_torso", torso_w, rows=rows, closed=True, inside=Vector((0, 0, 1.0))))
    # the wrapped front: its edge runs from the left of the throat to the right hip
    rows = []
    zs = (0.40, 0.62, 0.86, 1.08, 1.30, 1.48, 1.62, 1.72)
    for z in zs:
        t0 = interp(z, [0.40, 1.08, 1.72], [-131.0, -100.0, -70.0])
        row = []
        for i in range(9):
            u = i / 8
            t = lerp(t0, -16.0, u ** 1.15)
            row.append(on_torso(t, z, 0.030 * (1 - 0.7 * u) + 0.012 * math.sin(u * 9 + z * 3) * (1 - u) * ss(0.4, 0.7, z)))
        rows.append(row)
    pcs.append(Piece("robe_wrap", L, "linen", "robe_wrap", torso_w, rows=rows, closed=False, inside=Vector((0, 0.1, 1.0)),
                     double={"thick": 0.026, "rim_only": True, "style": "robe_wrap"}))
    # the skirt
    C = 37
    rows, cents, amps = [], [], []
    for z, g in zip(SK_Z[::-1], SK_G[::-1]):
        a, b, cy, amp = skirt_at(z)
        rows.append(G.ring(Vector((0, cy, z)), a, b, SK_N, C, -90 + g, 270 - g))
        cents.append(Vector((0, cy, z)))
        amps.append(amp)
    rows, F = K.fold_rows(rows, cents, amps, 11, phase=0.4, edge_fade=0.05, closed=False)
    tz = tatter(C, 23, (3, 6), (0.05, 0.15), 0.02)
    for i, p in enumerate(rows[0]):
        p.z += 0.03 * F[0][i] + tz[i]
        q = p + radial(p) * -0.05 * tz[i]
        p.x, p.y = q.x, q.y
        e = min(i, C - 1 - i) / (C - 1)
        p.z += 0.16 * max(0.0, 1.0 - e / 0.07) ** 2
    pcs.append(Piece("robe_skirt", L, "linen", "robe_skirt", skirt_w, rows=rows, closed=False, fold=F, inside=Vector((0, 0, -0.3)),
                     double={"thick": 0.024, "style": "lining", "slot": "linen", "density": 0.40}))
    for side, sx in (("Left", 1.0), ("Right", -1.0)):
        wt = K.w_arm(side)
        rows, c = [], []
        for z, r in ((0.74, 0.250), (0.88, 0.264), (1.08, 0.280), (1.30, 0.276)):
            cc = Vector((sx * (0.955 - 0.05 * max(0.0, z - 1.0)), 0.0, z))
            rows.append(G.ring(cc, min(r, 0.264), r, 2.1, 12))
            c.append(cc)
        for z in (1.45, 1.58, 1.650):
            e = math.sqrt(max(0.0, 1.0 - ((z - 1.36) / 0.33) ** 2))
            outer, inner = 0.875 + 0.30 * e, interp(z, [1.43, 1.53, 1.60, 1.650], [0.80, 0.79, 0.75, 0.71])
            cc = Vector((sx * (outer + inner) / 2, 0.0, z))
            rows.append(G.ring(cc, (outer - inner) / 2, 0.258 * e, 2.1, 12))
            c.append(cc)
        rows, F = K.fold_rows(rows, c, [0.004, 0.018, 0.016, 0.005, 0, 0, 0], 5, phase=1.0 * sx)
        pcs.append(Piece("sleeve_" + side, L, "linen", "sleeve", wt, rows=rows, closed=True, fold=F,
                         caps=(None, Vector((sx * 0.84, 0, 1.690)))))
        rb = [bell_row(sx, j) for j in range(len(BELL))]
        rows, F = K.fold_rows([q for q, _ in rb], [q for _, q in rb], [0.030, 0.026, 0.018, 0.004, 0.0], 6, phase=0.6 * sx)
        for q, d in zip(rows[0], tatter(14, 41 if sx > 0 else 47, (2, 4), (0.05, 0.11), 0.015)):
            q.z += d
        pcs.append(Piece("bell_" + side, L, "linen", "bell", wt, rows=rows, closed=True, fold=F, inside=rb[2][1],
                         double={"thick": 0.020, "style": "bell_in", "slot": "linen", "density": 0.5}))
        # the seam at the elbow is bound with a violet cord
        rows = [G.ring(Vector((sx * 0.957, 0, z)), 0.258 + d, 0.276 + d, 2.1, 14)
                for z, d in ((0.752, -0.004), (0.762, 0.016), (0.800, 0.016), (0.810, -0.004))]
        pcs.append(Piece("bind_" + side, L, "thread", "cord", wt, rows=rows, closed=True, uvmode="norm", inside=Vector((sx * 0.957, 0, 0.78))))
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# L3 the cloak of leaves


CP = [(-1.40, 1.12, 1.02, 0.05), (-0.60, 1.14, 0.92, 0.05), (0.00, 1.18, 0.83, 0.05), (0.50, 1.27, 0.765, 0.05),
      (0.90, 1.320, 0.715, 0.05), (1.16, 1.315, 0.690, 0.05), (1.30, 1.285, 0.668, 0.05), (1.44, 1.215, 0.638, 0.045),
      (1.56, 1.110, 0.596, 0.04), (1.68, 0.965, 0.545, 0.035), (1.77, 0.800, 0.490, 0.03), (1.84, 0.650, 0.445, 0.02),
      (1.90, 0.540, 0.410, 0.02)]


def smooth_interp(x, xs, ys):
    return sum(interp(x + d, xs, ys) for d in (-0.09, -0.06, -0.03, 0.0, 0.03, 0.06, 0.09)) / 7


def cape_pt(t, z, off=0.0):
    zs = [q[0] for q in CP]
    a, b, cy = (smooth_interp(z, zs, [q[k] for q in CP]) for k in (1, 2, 3))
    x, y = G.se(math.radians(t), a + off, b + off, 2.15)
    return Vector((x, y + cy, z))


HEM_T = [-62, -48, -30, -8, 14, 34, 52, 72, 90, 108, 128, 146, 166, 188, 210, 228, 242]


def hem_z(t):
    """The cloth's lower edge: to the chest in front, over the elbow at the sides, to the waist behind (v1b: a tail)."""
    zs = [1.02, 0.96, 0.90, 0.84, 0.80, 0.66, 0.50, 0.40, 0.34, 0.40, 0.50, 0.66, 0.80, 0.84, 0.90, 0.96, 1.02]
    if VARIANT == "v1a":
        zs = [1.02, 0.98, 0.94, 0.90, 0.86, 0.80, 0.74, 0.70, 0.68, 0.70, 0.74, 0.80, 0.86, 0.90, 0.94, 0.98, 1.02]
    if is_b():
        zs = [1.06, 1.02, 0.98, 0.96, 0.92, 0.66, 0.16, -0.46, -0.86, -0.46, 0.16, 0.66, 0.92, 0.96, 0.98, 1.02, 1.06]
    return interp(t, HEM_T, zs)


def cape_w(p):
    """The torso, the sides on the shoulders with the arms, the back on Cape1 / Cape2: long blends round the joints, so the
    running cloak hangs in one arc."""
    back = ss(0.20, 0.42, p.y)
    x = abs(p.x)
    arm = ss(0.62, 1.02, x) * ss(1.80, 1.38, p.z) * 0.80 * (1 - back * ss(1.15, 0.70, p.z))
    arm = max(arm, 0.55 * back * ss(0.60, 0.98, x) * ss(1.55, 1.25, p.z) * ss(0.10, 0.80, p.z))
    c1 = back * ss(1.50, 0.75, p.z)
    c2 = back * ss(0.95, -0.15, p.z)
    k = 1 - arm
    return {b: v for b, v in {("Left" if p.x > 0 else "Right") + "UpperArm": arm, "UpperTorso": k * (1 - c1),
                              "Cape1": k * c1 * (1 - c2), "Cape2": k * c1 * c2}.items() if v > 1e-4}


CLOAK_ROWS = [0.0, 0.15, 0.30, 0.45, 0.60, 0.74, 0.87, 1.0]


def cloak():
    """The cloth under the leaves: open in front, soft deep folds at the lower edge."""
    C, rows, folds = 27, [], []
    r = random.Random(17)
    jit = [r.uniform(-1, 1) for _ in range(C)]
    for v in CLOAK_ROWS:
        row, f2 = [], []
        for i in range(C):
            u = i / (C - 1)
            th = lerp(-52.0, 232.0, u)
            t = lerp(th, lerp(-66.0, 246.0, u), v)
            z = lerp(hem_z(th), 1.86, v)
            low = ss(1.55, 0.55, z)
            f = 0.8 * math.sin(th * 0.127 + 0.5 * z) + 0.35 * math.sin(th * 0.071 + 1.0)
            back = ss(20, 60, th) * ss(160, 120, th)
            row.append(cape_pt(t, z, (0.035 + 0.055 * back) * f * low + 0.008 * jit[i] * low))
            f2.append(f * low)
        rows.append(row)
        folds.append(f2)
    for row in rows:  # flat on the shoulder blades: the game's long hair hangs at y 0.54 - 0.60 and falls over it
        for q in row:
            lim = 0.500 + (0.17 if is_3() else 0.25) * ss(1.35, 0.80, q.z)
            k = ss(0.95, 0.66, abs(q.x)) * ss(0.85, 1.25, q.z)
            if q.y > lim:
                q.y = lerp(q.y, lim + 0.10 * (q.y - lim), k)
        if is_3():  # the cloth itself bulged past the staff and over its own lowest leaves
            press(row, STAFF_Y - 0.09, 0.12)
    return Piece("cloak", "L3_Liscie", "linen", "cloak", cape_w, rows=rows, closed=False, fold=folds, inside=Vector((0.0, 0, 1.0)),
                 double={"thick": 0.026, "style": "cloak_in", "slot": "linen", "density": 0.42})


MIX = (("amber", 30), ("gold", 12), ("rust", 24), ("umber", 16), ("wine", 11), ("olive", 7))


def pick(r, last, bias=None):
    names = [n for n, _ in MIX if n != last]
    wt = [k * (bias or {}).get(n, 1.0) for n, k in MIX if n != last]
    return r.choices(names, wt)[0]


# v3: a colour for every row, the hem first: light amber below, dark rust and wine at the neck
ROW_HUES = ({"amber": 1.6, "gold": 3.2, "rust": 0.0, "umber": 0.0, "wine": 0.0, "olive": 0.5}, {"amber": 2.4, "gold": 0.9, "rust": 0.25, "umber": 0.0, "wine": 0.0, "olive": 0.7},
            {"amber": 0.9, "gold": 0.0, "rust": 2.0, "umber": 0.1, "wine": 0.2, "olive": 0.8}, {"amber": 0.0, "gold": 0.0, "rust": 2.0, "umber": 0.7, "wine": 1.6, "olive": 0.3},
            {"amber": 0.0, "gold": 0.0, "rust": 1.0, "umber": 1.2, "wine": 2.4, "olive": 0.0})
STAFF_Y = 0.80  # a weapon on the back starts at y 0.85: the leaves end before it


def press(pts, most, soft):
    """Points further back than `most` pressed towards the back, softly over the last `soft` studs (v3)."""
    for q in pts:
        e = q.y - (most - soft)
        if e > 0:
            q.y = most - soft * math.exp(-e / soft)


def off_sleeves(pcs, al, fr):
    """Each leaf by the arms pushed out whole until it clears the sleeves and the bells in every pose (v3)."""
    n = 0
    for sd, sx in (("Left", 1.0), ("Right", -1.0)):
        under_ = []
        for nm in ("sleeve_" + sd, "bell_" + sd):
            u = al[nm]
            C = len(u.rows[0])
            fs = [(j * C + i, j * C + (i + 1) % C, (j + 1) * C + (i + 1) % C, (j + 1) * C + i) for j in range(len(u.rows) - 1) for i in range(C)]
            for _, mats in fr:
                vs = [K.deform(q, u.weights(q), mats) for row in u.rows for q in row]
                under_.append((BVHTree.FromPolygons(vs, fs), [sum((vs[j * C + i] for i in range(C)), Vector()) / C for j in range(len(u.rows))], C, mats))
        for p in pcs:
            if p.kind != "leaf" or max(sx * q.x for q in p.verts) < 0.66:
                continue
            ws = [p.weights(q) for q in p.verts]
            mid = sum(p.verts, Vector()) / len(p.verts)
            o = Vector((mid.x - sx * 0.80, mid.y, 0.15)).normalized()

            def bad(a):
                k = 0
                for bvh, ax, C, mats in under_:
                    for q, w in zip(p.verts, ws):
                        d = K.deform(q + o * a, w, mats)
                        h, _, f, dist = bvh.find_nearest(d, 0.30)
                        if h is not None and (d - ax[f // C]).length < (h - ax[f // C]).length + 0.012:
                            k += 1
                return k
            if not bad(0.0):
                continue
            best = min((bad(a), a) for a in (0.0, 0.02, 0.04, 0.06, 0.08, 0.10, 0.12, 0.14))
            if best[1]:
                n += 1
                pairs = [(q + o * best[1], w) for q, w in zip(p.verts, ws)]
                p.verts = [q for q, _ in pairs]
                p.weights = F.by_nearest(p.verts, [w for _, w in pairs])
    return n


STYLES3 = {("oak", "amber"): "lf_oak_amber", ("oak", "rust"): "lf_oak_rust", ("oak", "umber"): "lf_oak_umber", ("oak", "gold"): "lf_oak_gold",
           ("oak", "wine"): "lf_oak_rust", ("oak", "olive"): "lf_oak_olive",
           ("maple", "amber"): "lf_maple_amber", ("maple", "rust"): "lf_maple_rust", ("maple", "umber"): "lf_maple_wine", ("maple", "gold"): "lf_maple_gold",
           ("maple", "wine"): "lf_maple_wine", ("maple", "olive"): "lf_maple_gold",
           ("birch", "amber"): "lf_birch_gold", ("birch", "gold"): "lf_birch_gold", ("birch", "rust"): "lf_birch_umber", ("birch", "umber"): "lf_birch_umber",
           ("birch", "wine"): "lf_birch_umber", ("birch", "olive"): "lf_birch_gold"}


MIDDLE = ((0.42, 0.86, 0.40, "maple", "wine", 12), (0.58, 0.85, 0.40, "maple", "rust", 10),
          (0.39, 0.66, 0.42, "oak", "rust", 16), (0.47, 0.70, 0.42, "maple", "rust", -12), (0.55, 0.67, 0.42, "oak", "wine", 14),
          (0.43, 0.48, 0.44, "oak", "amber", -14), (0.51, 0.47, 0.42, "maple", "amber", 14), (0.59, 0.48, 0.44, "oak", "rust", -10),
          (0.42, 0.27, 0.42, "maple", "amber", -12), (0.515, 0.32, 0.46, "maple", "amber", -8), (0.565, 0.25, 0.44, "oak", "gold", 10), (0.61, 0.33, 0.42, "oak", "amber", -12))
EDGE_3 = ((4.9, 0.72, 0.52, "maple", "rust", 14, 0.20), (7.3, 0.66, 0.52, "oak", "amber", -18, 0.20), (22.4, 0.70, 0.52, "oak", "rust", -12, 0.21),
          (25.1, 0.66, 0.52, "maple", "amber", 16, 0.20), (11.4, 0.10, 0.40, "maple", "gold", 12, 0.06), (15.6, 0.06, 0.54, "oak", "gold", -8, 0.06),
          (18.8, 0.11, 0.42, "maple", "amber", -14, 0.06))


def cloak_leaves(cl):
    """Rows of leaves on the cloth, hem first. Sizes, turns, kinds and colours vary, neighbours never match, and the lower
    edge of every row is ragged: a shingled row of equal petals is what this must not look like."""
    L, r = "L3_Liscie", random.Random(29)
    sf = F.Surf(cl, Vector((0, 0, 1.0)))
    pcs = []
    # (height of the stems as a share of the cloth, leaf length, spacing, height over the cloth, tip lift, closed back)
    tiers = [(0.15, 0.50, 0.300, 0.020, 0.030, True), (0.36, 0.47, 0.350, 0.038, 0.060, False), (0.57, 0.44, 0.335, 0.046, 0.075, False),
             (0.77, 0.41, 0.305, 0.050, 0.085, False), (0.935, 0.35, 0.350, 0.048, 0.080, False)]
    if is_3():  # the game draws the layers from both sides: no closed backs, their triangles went to the middle of the back
        tiers[0] = tiers[0][:5] + (False,)
    last = None
    for m, (v, ln, gap, off, lift, back) in enumerate(tiers):
        c, n = r.uniform(0.0, 0.6), 0
        while c < sf.C - 1:
            s = v * sf.H
            u = c / (sf.C - 1)
            kind = r.choices(("oak", "maple", "birch"), (52, 38, 10))[0]
            size = ln * r.uniform(0.80, 1.20) * (0.90 if kind == "maple" else 1.0) * (0.72 if kind == "birch" else 1.0)
            hue = pick(r, last, ROW_HUES[m] if is_3() else {0: {"umber": 0.5, "amber": 1.7}, 4: {"umber": 0.5}}.get(m))
            last = hue
            turn = r.gauss(0, 19) + r.choice((-10, 10))
            edge = min(u, 1 - u) * (sf.C - 1)
            if edge < 1.6:  # along the front opening the leaves turn out of it
                turn = abs(turn) * (1 if u < 0.5 else -1)
            pcs.append(F.lay_on(sf, f"leaf{m}_{n}", L, STYLES3[(kind, hue)], kind, c, s + r.uniform(-0.055, 0.055), size, turn,
                                off + 0.014 * (n % 2) + r.uniform(0, 0.008), lift + r.uniform(-0.015, 0.045), r.uniform(0.02, 0.11), r.uniform(-0.04, 0.10),
                                r.uniform(-0.25, 0.25), r.uniform(0, 6), back))
            c += gap * (0.72 if kind == "birch" else 1.0) * r.uniform(0.84, 1.20) / sf.scale(c, s)[0]
            n += 1
    # the cloth is longest over the shoulders: more leaves there
    for i, (u, v, size, turn) in enumerate(((0.10, 0.70, 0.40, 24), (0.155, 0.83, 0.38, -20), (0.20, 0.68, 0.42, 30), (0.245, 0.86, 0.36, 12), (0.30, 0.74, 0.40, -26),
                                            (0.70, 0.74, 0.40, 22), (0.755, 0.86, 0.37, -14), (0.80, 0.68, 0.42, -28), (0.845, 0.83, 0.38, 18), (0.90, 0.70, 0.40, -22))):
        hue = pick(r, last, ROW_HUES[3 if v > 0.8 else 2] if is_3() else None)
        last = hue
        kind = ("oak", "maple")[(i * 3 // 2) % 2]
        pcs.append(F.lay_on(sf, f"leafs_{i}", L, STYLES3[(kind, hue)], kind, u * (sf.C - 1), v * sf.H, size, turn, 0.062, 0.095, 0.06, 0.05, 0.12 * (-1) ** i, i * 0.7, False))
    # leaves that stand off the shoulders and the lower edge and break the outline
    if is_3():
        for i, (u, v, size, kind, hue, turn) in enumerate(MIDDLE):
            pcs.append(F.lay_on(sf, f"leafm_{i}", L, STYLES3[(kind, hue)], kind, u * (sf.C - 1), v * sf.H, size, turn, 0.070 if v < 0.4 else 0.042, 0.060, 0.06, 0.04, 0.12 * (-1) ** i, i * 0.9, False))
    for i, (c, s, size, kind, hue, turn, lift) in enumerate(EDGE_3 if is_3() else (
            (4.9, 0.72, 0.56, "maple", "amber", 14, 0.20), (7.3, 0.66, 0.54, "oak", "rust", -18, 0.20), (22.4, 0.70, 0.55, "oak", "amber", -12, 0.21),
            (25.1, 0.66, 0.56, "maple", "rust", 16, 0.20), (11.4, 0.10, 0.60, "maple", "gold", 12, 0.10), (15.6, 0.06, 0.64, "oak", "amber", -8, 0.10),
            (18.8, 0.11, 0.58, "maple", "amber", -14, 0.10))):
        pcs.append(F.lay_on(sf, f"edge_{i}", L, STYLES3[(kind, hue)], kind, c / 30 * (sf.C - 1), s * sf.H, size, turn, 0.085, lift, 0.06, 0.06, 0.1 * (-1) ** i, i, not is_3()))
    if is_b():
        up = random.Random(5)
        for i, t in enumerate((20, 42, 66, 90, 114, 138, 160)):  # the standing collar
            o = U.outward(t)
            base = cape_pt(t, 1.78, 0.02)
            pcs.append(F.free(f"collar_{i}", L, STYLES3[("maple", pick(up, None))], "maple", base, Z + o * 0.75, -o + Z * 0.5, 0.62 + 0.06 * (i % 2),
                              -0.05, 0.10, 0.1, i, K.w_fixed({"UpperTorso": 1.0})))
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# L4 the moss roll, the clasp, the mushrooms


def lumpy(rows, seed, amount):
    r = random.Random(seed)
    for row in rows:
        c = sum(row, Vector()) / len(row)
        for q in row:
            q += (q - c).normalized() * r.uniform(-amount, amount)
    return rows


def collar():
    L = "L4_Barki"
    pcs, r = [], random.Random(6)
    n = 18
    path = []
    for i in range(n):
        t = lerp(-60.0, 240.0, i / (n - 1))
        x, y = G.se(math.radians(t), 0.640, 0.455, 2.2)
        s = math.sin(math.radians(t))
        path.append(Vector((x, y + 0.01, 1.835 - 0.12 * ss(0.2, 1.0, -s) + 0.012 * math.sin(i * 1.7))))
    rad = [(0.092 + 0.018 * math.sin(i * 2.3)) * (0.55 + 0.45 * ss(0, 2.5, min(i, n - 1 - i))) for i in range(n)]
    rows = lumpy(pt_tube(path, rad, 5, up=Z), 8, 0.020)
    pcs.append(Piece("moss_roll", L, "moss", "moss", "UpperTorso", rows=rows, closed=True, uvmode="norm", inside=path[n // 2],
                     caps=(path[0] * 1.7 - path[1] * 0.7, path[-1] * 1.7 - path[-2] * 0.7)))
    # two slices of a branch, a cord between them, an acorn on it
    ends = []
    for k, sx in enumerate((1, -1)):
        c = Vector((sx * 0.345, -0.545, 1.600))
        o = Vector((sx * 0.22, -1.0, 0.42)).normalized()
        rows = G.lathe(c, o, [(0.122, -0.030), (0.134, 0.012), (0.116, 0.036), (0.045, 0.040)], 10)
        for row in rows:
            for i, q in enumerate(row):
                q += (q - c) * (0.05 * math.sin(i * 2.1 + k))
        pcs.append(Piece(f"slice_{k}", L, "wood", "slice", "UpperTorso", rows=rows, closed=True, uvmode="norm", inside=c, caps=(None, c + o * 0.041), share="slice"))
        ends.append(c + o * 0.055)
    a, b = ends
    for k, sag in enumerate((0.05, 0.14)):
        pts = [a.lerp(b, t) - Z * (sag * 4 * t * (1 - t)) - Y * (0.045 * math.sin(math.pi * t)) for t in [i / 6 for i in range(7)]]
        pcs.append(Piece(f"clasp_cord_{k}", L, "thread", "cord", "UpperTorso", rows=pt_tube(pts, [0.021] * 7, 4), closed=True, uvmode="norm", inside=pts[3], share="clasp"))
    pcs.append(acorn("acorn_clasp", pts[3] - Z * 0.01, -Z - Y * 0.10, 0.062, L, "UpperTorso"))
    return pcs


def shoulder(cl):
    """Moss and two mushrooms on the left shoulder, on the cloak's own weights at that spot."""
    L = "L4_Barki"
    pcs = []
    c = Vector((0.800, 0.10, 1.690))
    w0 = cape_w(c)
    up = Vector((0.34, 0.10, 1.0)).normalized()
    rows = lumpy(G.lathe(c, up, [(0.265, -0.095), (0.235, 0.010), (0.130, 0.058)], 11, squash=1.15), 14, 0.024)
    pcs.append(Piece("moss_pad", L, "moss", "moss", K.w_fixed(w0), rows=rows, closed=True, uvmode="norm", inside=c - up * 0.1, caps=(None, c + up * 0.070)))
    for k, (dx, dy, h, r, lean) in enumerate(((0.035, 0.085, 0.265, 0.185, Vector((0.16, 0.14, 1))), (-0.035, -0.125, 0.170, 0.128, Vector((0.10, -0.38, 1))))):
        b = c + Vector((dx, dy, 0.03))
        d = lean.normalized()
        path = [b, b + (d * 0.6 + up * 0.4) * (h * 0.5), b + d * h]
        pcs.append(Piece(f"stem_{k}", L, "mush", "stem", K.w_fixed(w0), rows=pt_tube(path, [r * 0.36, r * 0.27, r * 0.25], 6), closed=True, uvmode="norm", inside=path[1], share="mstem"))
        t = b + d * h
        rows = G.lathe(t, d, [(r * 0.24, 0.006), (r * 0.96, -r * 0.20), (r * 1.02, -r * 0.08), (r * 0.80, r * 0.34), (r * 0.42, r * 0.56)], 10)
        pcs.append(Piece(f"cap_{k}", L, "mush", "cap", K.w_fixed(w0), rows=rows, closed=True, uvmode="norm", inside=t + d * r * 0.1, caps=(None, t + d * r * 0.62), share="mcap"))
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# L5 the belt and what hangs on it


BZ = 0.30


def belt_pt(t, out=0.0, z=0.0):
    p = on_torso(t, 0.34, 0.046 + out)
    p.z = BZ + z - 0.03 * math.cos(math.radians(t) - 0.5)
    return p


def hang_w(t, z=-0.05):
    return K.w_fixed(skirt_w(on_skirt(t, z)))


def cord(name, pts, wt, r=0.013, style="string"):
    return Piece(name, "L5_Pas", "thread", style, wt, rows=pt_tube(pts, [r] * len(pts), 3), closed=True, uvmode="norm",
                 inside=pts[len(pts) // 2], share=style + str(len(pts)))


def acorn(name, top, d, r, layer, wt):
    """An acorn hanging along d: a scaled cup, the nut and its point."""
    d = d.normalized()
    prof = [(0.35, 0.0), (1.02, 0.30), (1.12, 0.82), (0.96, 0.90), (0.98, 1.45), (0.62, 2.10)]
    rows = G.lathe(top, d, [(r * a, r * h) for a, h in prof], 7)
    return Piece(name, layer, "berry", "acorn", wt, rows=rows, closed=True, uvmode="norm", inside=top + d * r, caps=(top - d * r * 0.15, top + d * r * 2.55), share="acorn")


def berries(name, c, r, n, seed, layer, wt, spread=0.10):
    """A bunch of rowan berries."""
    q = random.Random(seed)
    pcs = []
    for i in range(n):
        a = i * 2.4
        k = math.sqrt((i + 0.4) / n)
        p = c + Vector((math.cos(a) * spread * k, math.sin(a) * spread * k * 0.75, -0.055 * (1 - k) - 0.03 * (i % 2) + q.uniform(-0.015, 0.015)))
        ax = Vector((q.uniform(-0.4, 0.4), q.uniform(-0.6, 0.1), -1)).normalized()
        rows = G.lathe(p, ax, [(r * 0.78, -r * 0.55), (r * 0.82, r * 0.50)], 8)
        pcs.append(Piece(f"{name}_{i}", layer, "berry", "berry", wt, rows=rows, closed=True, uvmode="norm", inside=p, caps=(p - ax * r, p + ax * r), share="berry"))
    return pcs


def belt(skirt):
    L = "L5_Pas"
    pcs, r = [], random.Random(19)
    # the moss green sash under the roots
    rows = [[], [], [], []]
    for i in range(28):
        t = 90.0 + 360.0 * i / 28
        for k, (dr, dz) in enumerate(((-0.03, -0.128), (0.0, -0.118), (0.004, 0.118), (-0.03, 0.128))):
            rows[k].append(belt_pt(t, dr, dz + 0.008 * math.sin(i * 1.7)))
    pcs.append(Piece("belt", L, "linen", "sash", torso_w, rows=rows, closed=True, inside=Vector((0, 0, BZ))))
    # three roots wound round each other
    n = 28
    for k in range(3):
        path, rad = [], []
        for i in range(n):
            t = -90 + 360 * i / n
            ph = 2 * math.pi * (i / n * 5 + k / 3)
            path.append(belt_pt(t, 0.034 + 0.026 * math.cos(ph), 0.058 * math.sin(ph)))
            rad.append(0.036 * (1 + 0.28 * math.sin(i * 1.9 + k * 2)) * (1.0 if k else 1.15))
        rows = G.tube_rows(path, lambda s, rad=rad: rad[min(n - 1, int(round(s * (n - 1))))], 3)
        pcs.append(Piece(f"root_{k}", L, "wood", "root", torso_w, rows=rows, closed=True, uvmode="norm", inside=Vector((0, 0, BZ)), share="root"))
    # the knot at the right front and the root ends hanging from it
    t0 = -118.0
    o = U.outward(t0)
    c = belt_pt(t0, 0.050)
    ring_ = [c + (X * math.cos(a) + Z * math.sin(a)) * 0.100 + o * (0.022 * math.sin(2 * a)) for a in [2 * math.pi * k / 9 for k in range(9)]]
    pcs.append(Piece("root_knot", L, "wood", "root_s", torso_w, rows=G.tube_rows(ring_, 0.040, 5), closed=True, uvmode="norm", inside=c))
    for k, (dt, z1, side, rr) in enumerate(((2.0, -0.42, 0.05, 0.040), (-6.0, -0.24, -0.06, 0.036), (9.0, -0.16, 0.10, 0.030))):
        wt = hang_w(t0 + dt, -0.2)
        s_ = Vector((-math.sin(math.radians(t0)), math.cos(math.radians(t0)), 0))
        m = 6
        pts = []
        for i in range(m):
            u = i / (m - 1)
            z = lerp(BZ - 0.06, z1, u)
            q = on_skirt(t0 + dt, min(z, 0.45), 0.075 + 0.02 * math.sin(u * 7 + k)) if i else c - Z * 0.06
            pts.append(q + s_ * (side * u + 0.030 * math.sin(u * 8 + k * 2)))
        rad = [rr * (1 - 0.72 * i / (m - 1)) for i in range(m)]
        pcs.append(Piece(f"root_end_{k}", L, "wood", "root_s", lambda p, wt=wt: torso_w(p) if p.z > 0.2 else wt(p), rows=pt_tube(pts, rad, 3), closed=True, uvmode="norm",
                         inside=pts[2], caps=(None, pts[-1] + (pts[-1] - pts[-2]) * 0.4), share="root_end"))
        if k < 2:  # a side rootlet
            b = pts[3]
            e = [b, b - Z * 0.07 + s_ * (0.07 * (-1) ** k) + o * 0.01, b - Z * 0.17 + s_ * (0.10 * (-1) ** k)]
            pcs.append(Piece(f"rootlet_{k}", L, "wood", "root_s", wt, rows=pt_tube(e, [rr * 0.5, rr * 0.4, rr * 0.2], 3), closed=True, uvmode="norm", inside=e[1], share="rootlet"))
    # acorns on strings at the left front
    for i, (t, z1, rr) in enumerate(((-66.0, -0.02, 0.070), (-56.5, -0.24, 0.078), (-46.0, -0.08, 0.066))):
        wt = hang_w(t, z1 - 0.12)
        o = U.outward(t)
        top, end = belt_pt(t, 0.066, -0.02), on_skirt(t, z1, 0.105)
        pcs.append(cord(f"string_{i}", [top, (top + end) / 2 + o * 0.025, end], lambda p, wt=wt: torso_w(p) if p.z > 0.2 else wt(p), 0.014))
        pcs.append(acorn(f"acorn_{i}", end + Z * 0.01, -Z + o * 0.12 + X * (0.12 * (i - 1)), rr, L, wt))
    # rowan at the left hip: two bunches on one string
    for i, (t, z1, m) in enumerate(((-30.0, 0.00, 4), (-20.0, -0.26, 5))):
        wt = hang_w(t, z1 - 0.1)
        o = U.outward(t)
        top, end = belt_pt(t, 0.066, -0.02), on_skirt(t, z1, 0.115)
        pcs.append(cord(f"string_{i + 3}", [top, (top + end) / 2 + o * 0.02, end - Z * 0.05], lambda p, wt=wt: torso_w(p) if p.z > 0.2 else wt(p), 0.014))
        pcs += berries(f"rowan{i}", end - Z * 0.08, 0.056, m, 5 + i, L, wt)
    # the herb bag at the back of the right hip, dried herbs looking out of it
    t = 140.0
    o = U.outward(t)
    wt = hang_w(t, -0.16)
    c = on_skirt(t, -0.17, 0.165)
    rows = G.lathe(c, Z, [(0.070, -0.200), (0.165, -0.160), (0.195, -0.050), (0.160, 0.075), (0.090, 0.140), (0.140, 0.205)], 10, squash=1.0)
    for row in rows:
        for i, q in enumerate(row):
            q += (q - Vector((c.x, c.y, q.z))) * (0.08 * (-1) ** i)
    pcs.append(Piece("pouch", L, "leather", "pouch", wt, rows=rows, closed=True, inside=c, caps=(c - Z * 0.215, c + Z * 0.15)))
    pcs.append(Piece("pouch_tie", L, "thread", "cord", wt, rows=G.lathe(c + Z * 0.140, Z, [(0.094, -0.020), (0.114, 0.0), (0.094, 0.020)], 8), closed=True,
                     uvmode="norm", inside=c + Z * 0.14, share="tie"))
    pcs.append(cord("pouch_cord", [c + Z * 0.14 + o * 0.03, belt_pt(t, 0.05, -0.02)], wt, 0.018))
    s_ = Z.cross(o).normalized()
    if is_3():  # a flap over the front with a thong round a toggle, a seam round its edge
        fl = [[], [], [], []]
        for j, (dz, rr, hw) in enumerate(((-0.105, 0.206, 0.30), (-0.050, 0.216, 0.62), (0.045, 0.200, 0.86), (0.135, 0.120, 1.05))):
            for i in range(6):
                a = lerp(-hw, hw, i / 5)
                fl[j].append(c + (o * math.cos(a) + s_ * math.sin(a)) * rr + Z * (dz - (0.020 * math.cos(a * 3) if j == 0 else 0.0)))
        pcs.append(Piece("pouch_flap", L, "leather", "flap", wt, rows=fl, closed=False, inside=c, double={"thick": 0.016, "rim_only": True, "style": "flap"}))
        q = c + o * 0.226 - Z * 0.070
        pcs.append(Piece("pouch_toggle", L, "wood", "root_s", wt, rows=pt_tube([q - s_ * 0.050, q, q + s_ * 0.050], [0.012, 0.017, 0.012], 4), closed=True, uvmode="norm",
                         inside=q, share="rootlet"))
        for k in (-1, 1):
            pcs.append(cord(f"pouch_thong_{k}", [q + s_ * 0.012 * k, q - Z * 0.075 + s_ * 0.028 * k + o * 0.004, q - Z * 0.150 + s_ * 0.022 * k - o * 0.012], wt, 0.010))
    for i, (a, h) in enumerate(((-0.55, 0.30), (0.05, 0.36), (0.60, 0.28))):
        b = c + Z * 0.15 + s_ * (0.05 * a) + o * 0.03
        pcs.append(F.free(f"herb_{i}", L, "lf_herb", "birch", b, Z + s_ * a * 0.8 + o * 0.35, o - Z * 0.2, h, 0.04, -0.12, 0.2, i, wt, False))
    # leaves caught in the belt: the cloak thins out over the skirt
    sf = F.Surf(skirt, Vector((0, 0, -0.4)))
    C = len(skirt.rows[0]) - 1
    top = sf.H * 0.945
    for i, (u, s, size, kind, hue, turn) in enumerate(((0.29, 0.02, 0.44, "oak", "amber", 14), (0.355, 0.10, 0.40, "maple", "rust", -20), (0.43, 0.04, 0.46, "maple", "gold", 16),
                                                      (0.50, 0.12, 0.42, "oak", "umber", -10), (0.555, 0.03, 0.46, "oak", "amber", 8), (0.62, 0.09, 0.38, "maple", "amber", 22),
                                                      (0.685, 0.05, 0.38, "oak", "gold", -16))):
        pcs.append(F.lay_on(sf, f"fall_{i}", L, STYLES3[(kind, hue)], kind, u * C, top - s, size, turn, 0.050, 0.055, 0.05, 0.03, 0.1 * (-1) ** i, i * 1.3, False))
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# L6 boots, bracers


def boots_gloves(body):
    L = "L6_Buty"
    pcs = [p for p in U.boots() if not p.name.startswith("lace_")]
    a = cialo_b.J("LeftAnkle")
    for side, sx in (("Left", 1.0), ("Right", -1.0)):
        # linen wraps wound up the shaft
        rows, n = [], 12
        prof = ((-1.72, 0.0), (-1.70, 0.026), (-1.63, 0.010), (-1.565, 0.034), (-1.475, 0.004))
        for z, dr in prof:
            cc = Vector((sx * a.x, a.y + 0.025, z))
            rows.append([cc + Vector((math.cos(q) * (0.306 + dr), math.sin(q) * (0.312 + dr), 0.022 * math.sin(q + 1.0))) for q in
                         [2 * math.pi * i / n + math.pi / 2 for i in range(n)]])
        pcs.append(Piece("wrap_" + side, L, "linen", "wrap", side + "LowerLeg", rows=rows, closed=True, inside=Vector((sx * a.x, a.y, -1.6))))
        # a fingerless glove cast on the hand, its lower edge cut off over the fingers
        ob = body.parts[side + "Hand"]
        vs = [ob.matrix_world @ v.co for v in ob.data.vertices]

        def hand_ring(z, out, n=10):
            cc = Vector((sx * 0.948, -0.03, z))
            pts = [(q.x - cc.x, q.y - cc.y) for q in vs if abs(q.z - z) < 0.110]
            return [cc + Vector((math.cos(q), math.sin(q), 0)) * (max(K.hull_radius(pts, q + dq) for dq in (-0.2, 0.0, 0.2)) + out) for q in
                    [2 * math.pi * i / n for i in range(n)]]
        rows = [hand_ring(-0.170, 0.008), hand_ring(-0.165, 0.026), hand_ring(-0.10, 0.026), hand_ring(0.0, 0.026), hand_ring(0.09, 0.024), hand_ring(0.18, 0.026)]
        for k in (0, 1):
            for i, q in enumerate(rows[k]):
                q.z += 0.010 * math.sin(i * 2.2 + sx) + 0.018 * (abs(math.cos(2 * math.pi * i / 10)) > 0.8)
        pcs.append(Piece("glove_" + side, L, "leather", "glove", side + "Hand", rows=rows, closed=True, inside=Vector((sx * 0.948, -0.03, -0.05))))
    # a twig bracelet on the right wrist, one leaf still on it
    n = 12
    c = Vector((-0.955, -0.01, 0.235))
    wt = K.w_fixed({"RightLowerArm": 1.0})
    for k in range(2):
        path = [c + Vector((math.cos(q) * 0.268, math.sin(q) * 0.282, 0.030 * math.sin(2 * q + k * 3.1))) for q in [2 * math.pi * i / n for i in range(n)]]
        pcs.append(Piece(f"bracelet_{k}", L, "wood", "root_s", wt, rows=G.tube_rows(path, 0.024, 3), closed=True, uvmode="norm", inside=c, share="bracelet"))
    pcs.append(F.free("bracelet_leaf", L, "lf_oak_gold", "oak", c + Vector((-0.17, -0.235, 0.02)), Vector((-0.45, 0.1, -0.9)), Vector((-0.6, -0.8, 0.1)), 0.24, 0.05, 0.05, 0.1, 2, wt))
    for p in pcs:
        p.layer = L
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# painting


def lay_trim(width, bottom=True, edges=True, top=False, wear=0.45, seed=5, offset=0.0):
    """The moss green binding: a woven tape with a small pattern of leaves, rubbed pale and missing in places."""
    def f(cv):
        d = np.full_like(cv.sv, 9.0)
        if bottom:
            d = np.minimum(d, cv.sv - offset)
        if top:
            d = np.minimum(d, cv.H - cv.sv - offset)
        if edges and not cv.closed:
            d = np.minimum(d, np.clip(cv.edge, 0, None) - offset)
        n, n2 = noise(cv, 0.10, seed), noise(cv, 0.025, seed + 1)
        m = ((d < width * (1 + 0.08 * n2)) & (d > -0.01)).astype(np.float32)
        m = m * np.clip(1.2 - np.clip(n - 0.55, 0, 1) * 3.0 * wear, 0, 1)
        mix(cv, m * 0.94, MOSS, False)
        q = np.clip(d / width, 0, 1)
        run = np.where(cv.sv < width * 1.05, cv.su, cv.sv)
        # a row of slanting stitches, two by two like leaves on a stalk
        ph = (run / 0.075) % 1.0
        v = np.abs(q - 0.5) * 2
        leaf = (np.abs(ph - 0.25 - 0.42 * v) < 0.17 * (1 - v ** 2) + 0.02) & (v < 0.80)
        mix(cv, m * leaf * 0.62, MOSS_L, False)
        cv.mul(1 + m * (0.10 * np.exp(-((q - 0.45) / 0.3) ** 2) - 0.10))
        cv.mul(1 - 0.50 * np.exp(-((d - width - 0.012) / 0.014) ** 2))
        for e in (0.10, 0.90):
            mix(cv, m * np.exp(-((q - e) / 0.045) ** 2) * 0.55, MOSS_D, False)
        mix(cv, m * np.clip(n2 * 1.6 - 0.6, 0, 1) * wear, OAT, False)
        cv.hgt = np.maximum(cv.hgt, m * (0.45 + 0.35 * leaf))
    return f


def lay_cord(turns=12, col=OAT):
    def f(cv):
        q = np.sin(2 * math.pi * (cv.U * 2 + cv.V * turns))
        cv.mul(0.92 + 0.20 * q)
        mix(cv, np.clip(q - 0.6, 0, 1) * 0.30, col, False)
        cv.hgt = 0.6 * q
    return f


def lay_moss(seed=1):
    """Cushions of moss: soft clumps, small fronds pointing every way, brown gaps between them."""
    def f(cv):
        r = random.Random(seed)
        n, n2, n3 = noise(cv, 0.09, seed), noise(cv, 0.035, seed + 1), noise(cv, 0.013, seed + 2)
        mix(cv, np.clip(0.55 * n + 0.45 * n2, 0, 1) * 0.75, "#7F8A4A", False)
        mix(cv, np.clip(-0.6 * n - 0.6 * n2 - 0.15, 0, 1) * 0.95, "#2E311E", False)
        cv.mul(1 + 0.22 * n3)

        def draw(d):
            for _ in range(int(cv.W * cv.H * 420)):
                x, y, a = r.uniform(0, cv.w), r.uniform(0, cv.h), r.uniform(0, 6.3)
                ln = r.uniform(0.016, 0.040) * cv.ppu
                c = r.choice(((151, 160, 92), (120, 132, 70), (70, 80, 40), (176, 170, 108)))
                d.line((x, y, x + math.cos(a) * ln, y + math.sin(a) * ln), fill=c + (185,), width=max(1, int(0.007 * cv.ppu)))
        cv.overlay(draw, relief=0.5)
        cv.hgt = cv.hgt + 0.35 * n2
    return f


def lay_root(seed=2):
    """Bark: long grain, dark splits, a rubbed ridge, moss in the hollows."""
    def f(cv):
        rg = np.random.default_rng(seed)
        g = np.interp(cv.U, np.linspace(0, 1, 26), rg.uniform(-1, 1, 26))
        n = noise(cv, 0.04, seed + 1)
        cv.mul(1 + 0.30 * g + 0.20 * n)
        mix(cv, np.clip(g * 1.4 - 0.2 + 0.5 * n, 0, 1) * 0.60, BARK_L, False)
        cv.mul(1 - 0.35 * np.exp(-((((cv.V * 19) % 1.0) - 0.5) / 0.08) ** 2) * (g > -0.2))
        mix(cv, np.clip(noise(cv, 0.12, seed + 3) - 0.25, 0, 1) * 1.1, "#66703D", False)
        cv.hgt = cv.hgt + 0.3 * g
    return f


def lay_slice(cv):
    """The end grain of a branch: rings, a split, a bark rim (V 0 = the back edge, 1 = the middle of the face)."""
    n = noise(cv, 0.05, 4)
    rad = np.clip((1 - cv.V) / 0.52, 0, 1.3) * 0.7 + 0.3
    q = np.sin(rad * 34 + 2.2 * np.sin(cv.U * 2 * math.pi) + 1.5 * n)
    face = cv.V > 0.50
    cv.mul(np.where(face, 1 + 0.15 * q, 1.0))
    mix(cv, (~face) * 0.95, BARK, False)
    mix(cv, np.exp(-((cv.V - 0.52) / 0.05) ** 2) * 0.85, BARK_D, False)
    cv.mul(1 - 0.6 * np.exp(-((cv.U - 0.30) / 0.010) ** 2) * face)
    cv.hgt = np.where(face, 0.3 * q, 0.0)


def lay_cap(cv):
    """A bolete's cap (V 0..0.35 the gills below, then the rim, 1 the crown): brown crown, pale rim, a few warts."""
    n, n2 = noise(cv, 0.10, 3), noise(cv, 0.03, 4)
    under = cv.V < 0.40
    mix(cv, np.clip((cv.V - 0.52) / 0.48, 0, 1) ** 0.8 * 0.92, "#8A5732", False)
    mix(cv, under * 0.9, "#DCCDA8", False)
    cv.mul(np.where(under, 0.78 + 0.18 * np.sin(cv.U * 2 * math.pi * 26), 1 + 0.08 * n + 0.05 * n2))

    def warts(d):
        r = random.Random(4)
        for _ in range(15):
            x, y = r.uniform(0, cv.w), cv.h * (1 - r.uniform(0.52, 0.97))
            a, b = r.uniform(0.020, 0.044) * cv.w, r.uniform(0.020, 0.040) * cv.h
            d.ellipse((x - a, y - b, x + a, y + b), fill=P.rgb8(P.hexf("#E6D9BA")))
    cv.overlay(warts, relief=0.8)
    cv.mul(1 - 0.35 * np.exp(-((cv.V - 0.41) / 0.03) ** 2))


def lay_acorn(cv):
    """V 0 = the stalk: the scaled cup, then the nut with a pale point."""
    cup = cv.V < 0.52
    q = np.sin(cv.U * 2 * math.pi * 9 + np.floor(cv.V * 18) * math.pi) * np.sin(cv.V * 18 * math.pi)
    mix(cv, cup * 0.95, "#6A5236", False)
    cv.mul(np.where(cup, 0.92 + 0.30 * q, 1 + 0.18 * np.sin(cv.U * 2 * math.pi * 7) * 0.4))
    cv.mul(1 - 0.55 * np.exp(-((cv.V - 0.53) / 0.025) ** 2))
    mix(cv, np.exp(-((cv.U - 0.30) / 0.07) ** 2) * (cv.V > 0.56) * 0.45, "#E0B878", False)
    mix(cv, np.clip((cv.V - 0.92) / 0.06, 0, 1) * 0.8, "#4A3020", False)
    cv.hgt = np.where(cup, 0.4 * q, 0.0)


def lay_berry(cv):
    cv.mul(1 + 0.12 * noise(cv, 0.04, 2))
    mix(cv, np.exp(-(((cv.U - 0.3) / 0.12) ** 2 + ((cv.V - 0.42) / 0.16) ** 2)) * 0.55, "#D98A6A", False)
    mix(cv, np.clip((cv.V - 0.86) / 0.10, 0, 1) * 0.9, "#2B1713", False)


def lay_twig(frame_h, su0=0.0, flip=0):
    """The embroidered oak twig of the front panel: a wandering stalk, oak leaves in amber and moss, acorns."""
    def f(cv):
        pts = [(su0 + 0.035 * math.sin(k * 0.55), lerp(0.24, frame_h, k / 24)) for k in range(25)]

        def draw(d):
            for off, c, w in ((2, P.rgb8(P.hexf(BARK_D)), 0.030), (0, P.rgb8(P.hexf("#A98652")), 0.018)):
                d.line([tuple(v + off for v in cv.px(*q)) for q in pts], fill=c, width=max(2, int(w * cv.ppu)))
            for i, k in enumerate((3, 7, 11, 15, 19, 23)):
                su, sv = pts[k]
                s = 1 if (i + flip) % 2 else -1
                F.stamp(d, cv, "oak", su + s * 0.02, sv, 0.225 - 0.012 * i, math.radians(s * (118 + 6 * (i % 3))),
                        *(LV["amber"] if i % 3 else ("#7C8748", "#B6BB7C", "#40481F")), 0.5, True, True)
            for i, k in enumerate((5, 13, 21)):
                su, sv = pts[k]
                s = -1 if (i + flip) % 2 else 1
                x, y = cv.px(su + s * 0.10, sv - 0.03)
                q = 0.030 * cv.ppu
                d.line([cv.px(su, sv), (x, y)], fill=P.rgb8(P.hexf("#A98652")), width=max(1, int(0.010 * cv.ppu)))
                d.ellipse((x - q, y - q, x + q, y + q * 1.8), fill=P.rgb8(P.hexf("#C99A58")))
                d.pieslice((x - q * 1.15, y - q * 1.1, x + q * 1.15, y + q * 1.0), 180, 360, fill=P.rgb8(P.hexf("#6A5236")))
        cv.overlay(draw, relief=0.8)
        cv.mul(1 + 0.10 * np.sin((cv.su + cv.sv) * 2 * math.pi / 0.022) * (cv.hgt > 0.4))
    return f


FALL = {}  # piece family -> the leaves sewn on it, set in outfit()


def fall_items(piece, inside, n, seed, lo=0.10, hi=0.95, size=(0.22, 0.36), thin=1.0, gap=0.33, margin=0.17):
    """Where the sewn leaves lie: thick under the belt, fewer towards the hem (thin), never over each other."""
    r, sf = random.Random(seed), F.Surf(piece, inside)
    out, at = [], []
    for _ in range(6000):
        if len(out) >= n:
            break
        v = r.uniform(lo, hi)
        c, s = r.uniform(0.0, sf.C - 1), v * sf.H
        if r.random() > lerp(1.0, v / hi, thin) or min(c, sf.C - 1 - c) * sf.step(s) < margin * (0 if piece.closed else 1) + (0.12 if piece.closed else 0):
            continue
        q = sf.on(c, s)
        if all((q - a).length > gap for a in at):
            at.append(q)
            hue = r.choices(("amber", "gold", "umber", "wine", "olive"), (38, 24, 14, 6, 18))[0]
            su, sv, M = F.paint_frame(sf, c, s)
            out.append((su, sv, r.uniform(*size), r.uniform(-65, 65), r.choice(("oak", "maple", "oak")), LV[hue], M))
    return out


def styles():
    cap = U.lay_highlight_cap(0.88)
    M = rust()
    st = {}
    oat = dict(col=OAT, weave=0.05, slub=0.07, mottle=0.09, relief=0.5)
    st["trousers"] = dict(col="#4A3C30", weave=0.07, weave_period=0.03, diag=True, mottle=0.09, density=0.7, layers=[
        U.lay_linen_folds(0.2, 0.09), U.lay_creases(8, 0.4, 21, 0.20), U.lay_sewn_seams((0.0,), 0.6, 1.15), cap])
    st["neckcloth"] = dict(oat, density=1.0, layers=[W.lay_wrap_folds(((0.30, 0.2), (0.62, 0.2)), OAT_D), U.lay_linen_folds(0.10, 0.12),
                                        Q.lay_grime("#6B5A44", 0.35, 0.10, 5, 0.3), cap])
    st["sleeve_in"] = dict(oat, layers=[U.lay_linen_folds(0.10, 0.10), U.lay_creases(7, 0.5, 19, 0.16), cap])
    for k, sd in enumerate(("Left", "Right")):
        st["panel_" + sd] = dict(oat, col="#54422F", weave=0.05, density=1.15, layers=[
            U.lay_linen_folds(0.20, 0.12), U.lay_creases(5, 0.4, 20 + k, 0.16), lay_twig(1.66, 0.04 if k else -0.04, k), lay_trim(0.055, True, True, seed=18 + k),
            Q.lay_grime(MUD, 0.45, 0.45, 53 + k), U.lay_frayed(55 + k, 0.05), cap])
    wool = dict(col=M, weave=0.060, weave_period=0.030, diag=True, slub=0.05, mottle=0.12, relief=0.5)
    dust = U.lay_ash_dust(0.14, 11, 0.3, RUST_L)
    if main_override:
        def dust(cv):
            return None
    st["robe_torso"] = dict(wool, density=0.70, layers=[U.lay_linen_folds(0.34, 0.10), dust, U.lay_sewn_seams((-0.5, 0.5), 0.6, 1.25),
                                                        U.lay_creases(10, 0.35, 35, 0.2), cap])
    st["robe_wrap"] = dict(wool, density=1.0, layers=[
        U.lay_linen_folds(0.30, 0.12), dust, U.lay_creases(9, 0.4, 36, 0.2), U.lay_sewn_seams((0.20,), 0.6, 1.2), F.lay_falling(FALL["wrap"], 9),
        lay_trim(0.070, False, True, seed=8), cap])
    st["robe_skirt"] = dict(wool, fold_amount=0.42, ridge=0.95, density=1.0, layers=[
        U.lay_linen_folds(0.36, 0.09), lay_homespun(7, 0.10), dust, U.lay_sewn_seams((-0.70, -0.36, 0.36, 0.70), 0.62, 1.22), U.lay_creases(14, 0.5, 39, 0.20),
        F.lay_falling(FALL["skirt"], 6), U.lay_patch(-1.95, 0.55, 0.22, 0.24, "#6A5236", 43, -7.0, OAT),
        W.lay_road_dust(0.55, 0.40, 45, MUD), lay_trim(0.090, True, True, seed=9), U.lay_frayed(49, 0.04), cap])
    st["lining"] = dict(col="#3A2C22", weave=0.03, slub=0.03, mottle=0.10, fold_amount=0.35, edge_light=0.0)
    st["sleeve"] = dict(wool, fold_amount=0.42, ridge=0.7, density=0.75, layers=[
        U.lay_linen_folds(0.26, 0.09), dust, U.lay_sewn_seams((0.0,), 0.6, 1.25), U.lay_creases(7, 0.4, 49, 0.18), cap])
    st["bell"] = dict(wool, fold_amount=0.42, ridge=0.9, layers=[
        U.lay_linen_folds(0.24, 0.09), dust, U.lay_creases(6, 0.5, 50, 0.18), F.lay_falling(FALL["bell"], 8),
        lay_trim(0.078, True, False, seed=10), U.lay_frayed(51, 0.03), cap])
    st["bell_in"] = dict(col="#3A2C22", weave=0.03, slub=0.03, mottle=0.10, fold_amount=0.35, edge_light=0.0)
    # leaves
    for k, (kind, hue, green) in enumerate((("oak", "amber", "#8E8644"), ("oak", "rust", None), ("oak", "umber", None), ("oak", "gold", "#80803F"), ("oak", "olive", "#5C6A34"),
                                            ("maple", "amber", None), ("maple", "rust", "#8A6A34"), ("maple", "gold", None), ("maple", "wine", None),
                                            ("birch", "gold", None), ("birch", "umber", None))):
        st[f"lf_{kind}_{hue}"] = dict(col=LV[hue][0], weave=0.0, mottle=0.0, edge_light=0.0, density=1.45, layers=[F.lay_leaf(kind, *LV[hue], 100 + k, 16, green)])
    st["lf_herb"] = dict(col="#76825A", weave=0.0, mottle=0.0, edge_light=0.0, density=0.9, layers=[F.lay_leaf("birch", "#76825A", "#B4BB92", "#434B33", 133, 6)])
    dim = [tuple(P_ for P_ in (scale(c, 0.86), scale(li, 0.78), scale(da, 0.80))) for c, li, da in (LV[k] for k in ("amber", "rust", "umber", "umber", "wine", "olive"))]
    if is_3():  # the painted bed lighter: a gap between the leaves is more leaves, not a hole
        dim = [tuple(scale(q, k) for q, k in zip(LV[h], (1.0, 0.92, 1.05))) for h in ("amber", "rust", "rust", "umber", "wine", "olive")]
    st["cloak"] = dict(col="#5E3E28" if is_3() else "#3B2A1E", weave=0.0, mottle=0.1, fold_amount=0.30, density=0.85, layers=[F.lay_falling(F.litter(FALL["cloak"], dim, (0.27, 0.40), 0.15), 14, 0.35, False, 0.55), cap])
    st["cloak_in"] = dict(col="#5A4632", weave=0.09, weave_period=0.05, slub=0.06, mottle=0.12, fold_amount=0.4, edge_light=0.0)
    # thread, moss, wood, fruit
    st["cord"] = dict(col="#A08A64", weave=0.0, mottle=0.08, density=0.9, layers=[lay_cord(7)])
    st["string"] = dict(col="#7E6A4C", weave=0.0, mottle=0.12, density=0.8, layers=[lay_cord(20, "#A8946E")])
    st["moss"] = dict(col=MOSS, weave=0.0, mottle=0.12, density=0.9, edge_light=0.0, layers=[lay_moss(11)])
    st["root"] = dict(col="#5B4734", weave=0.0, mottle=0.10, density=1.0, edge_light=0.0, relief=0.5, layers=[lay_root()])
    st["root_s"] = dict(st["root"], density=1.3)
    st["slice"] = dict(col="#A07C52", weave=0.0, mottle=0.08, density=2.0, edge_light=0.0, layers=[lay_slice])
    st["cap"] = dict(col=CAP, weave=0.0, mottle=0.06, density=1.8, edge_light=0.0, layers=[lay_cap])
    st["stem"] = dict(col=STEM, weave=0.0, mottle=0.12, density=1.2, layers=[lambda cv: cv.mul(1 + 0.10 * np.sin(cv.U * 2 * math.pi * 9)), lambda cv: cv.mul(0.70 + 0.30 * np.clip(cv.V * 1.6, 0, 1))])
    st["acorn"] = dict(col="#A8763C", weave=0.0, mottle=0.08, density=2.0, edge_light=0.0, layers=[lay_acorn])
    st["berry"] = dict(col=BERRY, weave=0.0, mottle=0.08, density=1.6, edge_light=0.0, layers=[lay_berry])
    st["sash"] = dict(col=MOSS, weave=0.08, weave_period=0.028, slub=0.08, mottle=0.14, density=0.9, layers=[
        lay_homespun(9, 0.18), W.lay_wrap_folds(((0.33, 0.12), (0.66, 0.12)), MOSS_D), cap])
    # leather
    st["pouch"] = dict(kind="leather", col="#6A4B32", density=1.1, layers=[U.lay_scuffs(0.24, 35, LEATHER_L), U.lay_creases(8, 0.6, 36, 0.2)])
    if is_3():
        st["pouch"]["layers"].append(U.lay_sewn_seams((-0.34, 0.34), 0.55, 1.3))
        st["flap"] = dict(kind="leather", col="#7C583A", density=1.7, layers=[U.lay_scuffs(0.24, 37, LEATHER_L), Q.lay_edge("#4A3425", 0.020, 0.7), Q.lay_stitches("#C9B48A", 0.034, 0.040, top=False)])
    st["boot"] = dict(kind="leather", col="#46342A", layers=[U.lay_scuffs(0.26, 65, LEATHER_L), W.lay_road_dust(0.45, 0.5, 81, MUD)])
    st["boot_shaft"] = dict(kind="leather", col="#4A382C", density=0.6, layers=[U.lay_scuffs(0.24, 67, LEATHER_L)])
    st["boot_cuff"] = dict(kind="leather", col="#5E4633", layers=[U.lay_scuffs(0.16, 70, LEATHER_L), Q.lay_stitches("#A89470", 0.03)])
    st["wrap"] = dict(oat, col="#857758", layers=[U.lay_linen_folds(0.09, 0.14), Q.lay_grime(MUD, 0.5, 0.3, 71), cap])
    st["glove"] = dict(kind="leather", col="#5A402E", density=1.0, layers=[U.lay_scuffs(0.24, 45, LEATHER_L), U.lay_creases(8, 0.6, 46, 0.18),
                                                                          Q.lay_stitches("#A89470", 0.025, top=False)])
    for v in st.values():
        v.setdefault("layers", [])
    return st


def scale(h, k):
    return "#%02x%02x%02x" % P.rgb8(P.hexf(h) * k)


def lay_homespun(seed=7, amount=0.16):
    """Thick and thin threads across and along."""
    def f(cv):
        r = np.random.default_rng(seed)
        a = np.interp(cv.sv, np.linspace(0, cv.H, max(8, int(cv.H / 0.018))), r.uniform(-1, 1, max(8, int(cv.H / 0.018))))
        b = np.interp(cv.su, np.linspace(-cv.W / 2, cv.W / 2, max(8, int(cv.W / 0.022))), r.uniform(-1, 1, max(8, int(cv.W / 0.022))))
        cv.mul(1 + amount * (0.6 * a + 0.4 * b) * (0.7 + 0.6 * noise(cv, 0.15, seed + 1)))
        cv.hgt = cv.hgt + 0.15 * a + 0.10 * b
    return f


# ---------------------------------------------------------------------------------------------------------------
# outfit


def outfit(body):
    K.CFG["glow"], K.CFG["neon"] = [], []
    base, rb = under(), robe()
    al = {p.name: p for p in base + rb}

    def fit(name, parts, out_dir, reach, tol, poses=("rest", "walk", "run")):
        p = al[name]
        wt = p.weights if callable(p.weights) else K.w_fixed({p.weights: 1.0})
        n = K.push_out_body(p.rows, K.pose_frames(body, parts, poses), wt, out_dir, reach=reach, tol=tol)
        p.measure()
        print(f"  {name}: points moved", n)
    leg = ("LowerTorso", "LeftUpperLeg", "RightUpperLeg", "LeftLowerLeg", "RightLowerLeg")
    for sd, sx in (("Left", 1.0), ("Right", -1.0)):
        fit("sleeve_" + sd, ("UpperTorso", sd + "UpperArm"), Vector((sx, 0, 0)), 0.2, 0.008)
        fit("sleeve_in_" + sd, (sd + "UpperArm", sd + "LowerArm", sd + "Hand"), lambda q, sx=sx: Vector((q.x - sx * 0.96, q.y + 0.01, 0)).normalized(), 0.08, 0.01)
        fit("trousers_" + sd, ("LowerTorso", sd + "UpperLeg", sd + "LowerLeg"), lambda q, sx=sx: Vector((q.x - sx * 0.34, q.y, 0)).normalized(), 0.12, 0.01)
    fit("robe_torso", ("UpperTorso", "LeftUpperArm", "RightUpperArm"), lambda q: Vector((-math.copysign(1, q.x), 0, 0)), 0.16, 0.01)
    fit("neckcloth", ("UpperTorso",), radial, 0.2, 0.0, ("rest",))
    for sd in ("Left", "Right"):
        fit("panel_" + sd, ("LowerTorso", sd + "UpperLeg", sd + "LowerLeg"), radial, 0.24, 0.004)
    sk = al["robe_skirt"]  # its lining (0.024 inside) has to clear the legs too
    sk.rows = [[q - radial(q) * 0.034 for q in row] for row in sk.rows]
    fit("robe_skirt", leg, radial, 0.24, 0.004)
    sk.rows = [[q + radial(q) * 0.034 for q in row] for row in sk.rows]
    sk.measure()
    FALL["skirt"] = fall_items(sk, Vector((0, 0, -0.4)), 44, 12, 0.13, 0.90, (0.24, 0.38), 0.75, 0.34)
    FALL["bell"] = fall_items(al["bell_Left"], Vector((0.96, 0, 0.5)), 9, 21, 0.22, 0.86, (0.17, 0.23), 0.0, 0.25)
    FALL["wrap"] = fall_items(al["robe_wrap"], Vector((0, 0.1, 1.0)), 6, 7, 0.12, 0.80, (0.19, 0.26), 0.0, 0.32, 0.22)
    cl = cloak()
    fr = K.pose_frames(body, (), ("rest", "walk", "run", "run2"))
    for sd, sx in (("Left", 1.0), ("Right", -1.0)):
        print("  cloak off the sleeve:", Q.clear_sleeve(cl, al["sleeve_" + sd], fr, sx, cape_w))
    cl.measure()
    FALL["cloak"] = F.Surf(cl, Vector((0, 0, 1.0)))
    lv = cloak_leaves(cl)
    if is_3():
        for p in lv:
            press(p.verts, STAFF_Y, 0.06)
        print("  leaves off the sleeves:", off_sleeves(lv, al, fr))
    pcs = base + rb + [cl] + lv + collar() + shoulder(cl) + belt(sk) + boots_gloves(body)
    for p in pcs:
        p.measure()
        if p.double and callable(p.weights) and not p.double.get("rim_only"):
            p.weights = Q.shell_weights(p)
    return pcs


TITLES = {"v1a": "Druid Jesieni v1a - rowny plaszcz z lisci od barkow do pasa",
          "v1b": "Druid Jesieni v1b - dlugi ogon z lisci do lydek i stojacy kolnierz z lisci klonu",
          "v2": "Druid Jesieni v2 - plaszcz z zachodzacych lisci debu i klonu, szata w opadajace liscie, pas z korzeni",
          "v3": "Druid Jesieni v3 - liscie od ciemnej rdzy przy szyi do jasnego bursztynu na brzegu, torba z klapa"}
LAYER_NAMES = {
    "L1_Spodnia": "lniana chusta i waskie rekawy, spodnie, brazowy pas z przodu z haftowana galazka debu",
    "L2_Szata": "rdzawa szata: zakladany przod z zielona lamowka, dol z naszytymi liscmi, rozszerzane rekawy",
    "L3_Liscie": "plaszcz z lisci debu, klonu i brzozy na tkaninie malowanej w sciolke (kosci Cape1, Cape2)",
    "L4_Barki": "walek mchu przy szyi, zapinka z dwoch plastrow galezi, mech i dwa grzyby na lewym barku",
    "L5_Pas": "zielona szarfa, pas z trzech korzeni, zoledzie, jarzebina, torba na ziola, liscie na biodrach",
    "L6_Buty": "buty z owijkami, karwasze, bransoleta z galazki"}


# ---------------------------------------------------------------------------------------------------------------
# build


SHOTS = {  # pose, yaw, centre z, ortho scale, pitch (z of the view direction)
    "front": ("rest", 0, 0.65, 6.2, 0.18), "three": ("rest", -35, 0.65, 6.2, 0.18), "three2": ("rest", 35, 0.65, 6.2, 0.18),
    "side": ("rest", -90, 0.65, 6.2, 0.18), "side2": ("rest", 90, 0.65, 6.2, 0.18),
    "back": ("rest", 180, 0.65, 6.2, 0.18), "back3": ("rest", 145, 0.65, 6.2, 0.18), "back4": ("rest", 215, 0.65, 6.2, 0.18),
    "runf": ("run", -30, 0.65, 6.2, 0.18), "runs": ("run", -90, 0.65, 6.2, 0.18), "runb": ("run", 160, 0.65, 6.2, 0.18),
    "runs2": ("run", 90, 0.65, 6.2, 0.18), "runb2": ("run", 205, 0.65, 6.2, 0.18), "walkb": ("walk", 180, 0.65, 6.2, 0.18),
    "r2b": ("run2", 180, 0.65, 6.2, 0.18), "r2s": ("run2", 90, 0.65, 6.2, 0.18), "r2s2": ("run2", -90, 0.65, 6.2, 0.18), "r2f": ("run2", 0, 0.65, 6.2, 0.18),
    "pcam": ("walk", 165, 0.65, 6.2, 0.70), "zneck": ("rest", 0, 1.9, 2.8, 0.05), "zneckb": ("rest", 180, 1.9, 2.8, 0.3),
    "zchest": ("rest", 25, 1.3, 2.6, 0.12), "zbelt": ("rest", 35, 0.0, 2.4, 0.2), "zbelt2": ("rest", -45, 0.0, 2.4, 0.2),
    "zmant": ("rest", 130, 1.4, 2.6, 0.2), "zmantr": ("run", 90, 1.4, 2.6, 0.2), "zmantf": ("rest", 60, 1.4, 2.6, 0.15), "ztop": ("rest", 180, 1.6, 3.6, 1.6),
    "zhem": ("rest", 180, -1.0, 2.8, 0.2), "zrr": ("run", -90, 1.0, 3.0, 0.15), "zrr2": ("run2", -90, 1.0, 3.0, 0.15), "zrb": ("run", 200, 1.0, 3.2, 0.15), "zrl": ("run", 60, 0.9, 3.2, 0.15), "zrl2": ("run2", 60, 0.9, 3.2, 0.15),
    "zmantb": ("rest", 180, 1.0, 2.8, 0.3), "zside": ("run", -35, 1.0, 3.0, 0.15), "zside2": ("walk", -35, 1.0, 3.0, 0.15), "zhand": ("rest", -80, 0.1, 1.6, 0.1),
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
    cam = K.setup_scene((440, 600), 12)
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
    sheet = Image.new("RGB", (440 * n, 600 * math.ceil(len(ims) / n)))
    for i, im in enumerate(ims):
        sheet.paste(im, (440 * (i % n), 600 * (i // n)))
    sheet.save(path)


def paint(pcs, density, mask=True):
    """(albedo, height, dye mask): the mask from painting again with two greys as the rust: where only the rust moved,
    the pixel is dyed."""
    global main_override
    albedo, height = K.paint_atlas(pcs, styles(), density)
    if not mask:
        return albedo, height, None
    res = []
    for c in ("#5A5A5A", "#8E8E8E"):
        main_override = c
        res.append(K.paint_atlas(pcs, styles(), density)[0].mean(axis=2))
    main_override = None
    return albedo, height, np.clip((res[1] / np.maximum(res[0], 0.02) - 1.0) / (0x8E / 0x5A - 1.0), 0, 1)


BIG = ("robe_torso", "robe_wrap", "robe_skirt", "sleeve_L", "sleeve_R", "bell_", "cloak", "leaf", "edge_", "fall_", "panel", "trousers_", "neckcloth", "belt", "pouch",
       "root_", "acorn_", "rowan", "herb_", "glove_", "boot_shaft", "wrap_", "moss_", "slice_", "cap_")


def check_layers(body, objs):
    """Cloth through cloth: pairs of pieces whose triangles cut each other in the rest, the walk and the run (pieces
    sewn, tied or pinned together on purpose are left out)."""
    sewn = ({"robe_torso", "robe_wrap"}, {"robe_torso", "robe_skirt"}, {"robe_torso", "belt"}, {"robe_wrap", "belt"}, {"robe_skirt", "belt"},
            {"robe_torso", "neckcloth"}, {"robe_wrap", "robe_skirt"}, {"panel", "belt"}, {"panel", "robe_torso"}, {"panel", "robe_wrap"}, {"robe_wrap", "neckcloth"})

    def fam(n):
        return n.split("_")[0].rstrip("0123")

    def joined(a, b):
        if {a, b} in sewn or fam(a) == fam(b):
            return True
        x = {fam(a), fam(b)}
        return x in ({"sleeve", "bell"}, {"sleeve", "robe"}, {"leaf", "cloak"}, {"edge", "cloak"}, {"edge", "leaf"}, {"moss", "cloak"}, {"moss", "leaf"},
                     {"moss", "neckcloth"}, {"moss", "cap"}, {"belt", "root"}, {"belt", "pouch"}, {"belt", "fall"}, {"root", "fall"}, {"boot", "wrap"}, {"trousers", "boot"},
                     {"slice", "cloak"}, {"slice", "moss"}, {"slice", "leaf"}, {"pouch", "herb"}, {"cloak", "neckcloth"}, {"root", "pouch"}, {"root", "robe"})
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
                if name.startswith(BIG) and "cord" not in name and "tassel" not in name:
                    trees[name] = BVHTree.FromPolygons(vs, [f for f in polys if int(a) <= f[0] < int(b)])
            ev.to_mesh_clear()
        names = sorted(trees)
        for i, a in enumerate(names):
            for b in names[i + 1:]:
                if not joined(a, b):
                    n = len(trees[a].overlap(trees[b]))
                    if n:
                        k = f"{pose}:{fam(a) if fam(a) in ('leaf', 'edge', 'fall', 'root') else a}x{fam(b) if fam(b) in ('leaf', 'edge', 'fall', 'root') else b}"
                        out[k] = out.get(k, 0) + n
    K.set_pose(body, "rest")
    print("  LAYERS", sum(out.values()), dict(sorted(out.items(), key=lambda kv: -kv[1])[:40]))
    return out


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
    K.set_pose = set_pose
    pcs = outfit(body)
    K.CFG.update({"bg": BARK_D, "shadow_prefixes": ("fall_", "slice_", "root_knot", "acorn_", "rowan", "pouch", "root_end"), "shadow_rims": (),
                  "receivers": ("L1_Spodnia", "L2_Szata"),
                  "title_roblox": f"DruidJesieni {variant} - tylko mapy Roblox (kolor, normal, MR)"})
    sty = styles()
    for p in pcs:
        p.dens = sty[p.style].get("density", 1.0)
        if p.kind == "grid" and p.uvmode == "norm" and p.H > 4 * p.W and p.slot != "leaf":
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
    atlas_img = K.to_image("dj_albedo", albedo)
    ao_img = bpy.data.images.new("dj_ao", ATLAS, ATLAS, alpha=False, float_buffer=False)
    ao_img.colorspace_settings.name = "Non-Color"
    layers = {}
    for p in pcs:
        layers.setdefault(p.layer, []).append(p)
    nrm_img = bpy.data.images.load(save(K.normal_map(height), "normal.png"))
    nrm_img.colorspace_settings.name = "Non-Color"
    em_img = bpy.data.images.new("dj_em", 8, 8, alpha=False)
    mr_img = bpy.data.images.new("dj_mr", K.PROP_SIZE, K.PROP_SIZE, alpha=False)
    mats = K.make_layer_materials(sorted(layers), atlas_img, mr_img, em_img, ao_img, nrm_img)
    objs, tris = [], {}
    for lname in sorted(layers):
        mats[lname].name = "DruidJesieni_" + lname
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
    shade = 0.50 + 0.50 * np.clip(aoa, 0, 1) ** 0.9
    sb = np.clip(K.blur(aoa, 2.0), 0, 1)
    for p in pcs:  # cloth: a soft AO (a full one reads as dirt, and dark cloth goes dead); shared pieces keep their paint
        for rect, slot in ((p.rect, p.slot), (p.rect_in, (p.double or {}).get("slot"))):
            if rect is None:
                continue
            x, y, w, h = [int(v) for v in rect]
            sl = (slice(max(0, y - 4), y + h + 4), slice(max(0, x - 4), x + w + 4))
            if slot in ("linen", "moss"):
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
    if quick:
        quick_shots(body, os.path.join(out, f"{variant}_shots.png"), a.shots.split(","))
        if a.cam:
            Q.strip_lights()
            K.setup_scene((440, 600), 12)
            K.player_render(body, out, f"{variant}_kamera_gracza.png", 165.0, "kamera gracza")
        return
    bpy.ops.object.select_all(action="DESELECT")
    for name, ob in body.parts.items():
        ob.select_set(name != "Head")  # the repo is public: no Roblox template mesh
    for ob in objs + [body.arm]:
        ob.select_set(True)
    bpy.ops.export_scene.gltf(filepath=os.path.join(out, f"{variant}_druid_jesieni.glb"), export_format="GLB", use_selection=True,
                              export_animations=False)
    rects = {r_ for p in pcs for r_ in (p.rect, p.rect_in if p.double else None) if r_ is not None}
    result = {"tris": tris, "total": total, "density": density, "clip": clip, "cuts": cuts, "widths": K.silhouette_widths(objs),
              "trunk": U.trunk_widths(objs), "use": round(sum(r_[2] * r_[3] for r_ in rects) / float(ATLAS * ATLAS), 3),
              "leaves": sum(p.kind == "leaf" for p in pcs)}
    with open(os.path.join(out, f"{variant}_pomiary.json"), "w", encoding="utf-8") as fh:
        json.dump(measurements(variant, result), fh, ensure_ascii=False, indent=2)
    print("  CLIP", {f"{k[0]}:{k[1]}>{k[2]}": v for k, v in sorted(clip.items(), key=lambda q: -q[1])})
    if a.no_render:
        return
    K.sheet_render(body, out, f"{variant}_widoki.png", TITLES[variant])
    ims = []
    for yaw, tgt in ((28.0, Vector((0.1, -0.1, 1.45))), (155.0, Vector((0.1, 0.2, 1.40)))):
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
    if a.obok:
        Q.strip_lights()
        Q.beside(body, objs, a.obok.split(","), os.path.join(out, f"{variant}_obok.png"))
    Q.strip_lights()
    K.roblox_render(body, out, mats, f"{variant}_roblox_mapy.png")


def measurements(variant, r):
    by = {pose: sum(v for k, v in r["clip"].items() if k[0] == pose) for pose in ("rest", "walk", "run")}
    lay = {pose: sum(v for k, v in r["cuts"].items() if k.startswith(pose)) for pose in ("rest", "walk", "run")}
    return {
        "rzecz": "postac.druid_jesieni", "wersja": variant, "cialo": "postac.cialo_b v3",
        "trojkaty_warstwy": r["tris"], "trojkaty_razem": r["total"], "limity": {"stroj": 12000, "cel": "9000-11000", "warstwa": 4000},
        "w_limicie": r["total"] <= 12000 and max(r["tris"].values()) <= 4000,
        "warstwy": LAYER_NAMES,
        "materialy": {"rdzawa welna (barwiona)": RUST, "liscie (6 odcieni)": AMBER, "mech i zielona szarfa": MOSS, "korzenie, drewno": BARK_L, "owsiany len": OAT,
                      "skora": LEATHER, "grzyby": CAP, "jarzebina": BERRY},
        "akcesoria": ["zapinka z dwoch plastrow galezi", "2 grzyby na mchu", "pas z trzech korzeni z wezlem", "3 zoledzie na sznurkach", "2 kiscie jarzebiny",
                      "torba na ziola z listkami", "karwasze", "bransoleta z galazki z lisciem", "walek mchu przy szyi"],
        "liscie": r["leaves"],
        "neon": "brak", "pointlight": "brak", "kosci_peleryny": [b[0] for b in CAPE_CHAIN],
        "tekstury": {"atlas": 1024, "normal": 1024, "mr": 512, "maska": 1024, "wykorzystanie_atlasu": r["use"]},
        "gestosc_px_na_stud": round(r["density"], 1), "szerokosci_studs": r["widths"], "szerokosci_bez_rak_studs": r["trunk"],
        "przebicia": {"metoda": "wierzcholki stroju w ciele glebiej niz 0.012; spoczynek, chod, bieg", **by,
                      "elementy": {f"{k[0]}:{k[1]}>{k[2]}": v for k, v in sorted(r["clip"].items(), key=lambda q: -q[1])}},
        "warstwa_w_warstwe": {"metoda": "pary przecinajacych sie trojkatow roznych czesci (bez zszytych i przypietych)", **lay, "pary": r["cuts"]}}


def main():
    import argparse

    ap = argparse.ArgumentParser()
    ap.add_argument("--templates", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--variant", default=VARIANT)
    ap.add_argument("--shots", default="", help="names from SHOTS: quick views, no checks")
    ap.add_argument("--cam", action="store_true", help="with --shots: also the player's camera")
    ap.add_argument("--layers", action="store_true", help="with --shots: also the layer check")
    ap.add_argument("--fast", action="store_true")
    ap.add_argument("--brief", action="store_true", help="the sheet, the close-ups and the player's camera only")
    ap.add_argument("--no-render", action="store_true")
    ap.add_argument("--obok", default="", help="label=file.png with {v} | file.glb, comma separated")
    a = ap.parse_args()
    build(a.variant, a.templates.rstrip("/") + "/", a.out, a)


if __name__ == "__main__":
    main()
