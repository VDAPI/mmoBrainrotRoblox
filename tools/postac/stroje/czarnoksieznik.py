"""Outfit "Czarnoksieznik" (postac.czarnoksieznik): the warlock, a Mage's skin (the old outfit_mage_warlock) on body B
v3 (tools/postac/cialo_b.py).

Signature (read from the player's camera, behind and above): a collar of crooked black thorns, a bramble wound round the
neck whose long spikes claw up on both sides of the head, and one shoulder (the left) under a mantle of raven feathers.
Under them a plum robe torn at the hem, a short black cape torn into three points with violet tassels.

Layers (one 1024 atlas; L3_Ciernie is the only rigid part, weights UpperTorso; the rest is layered clothing):
  L1_Spodnia    ash linen tunic and neckcloth, trousers, the embroidered front panel, tight sleeves
  L2_Szata      the plum robe: body, the wrapped front with a violet edge, the torn skirt, bell sleeves
  L3_Ciernie    the bramble collar (three stems, the thorns, the violet cord)
  L4_Piora      the raven mantle on the left shoulder and its leather cap, the raven skull, the bone necklace
  L5_Peleryna   the black cape (bones Cape1, Cape2) with three tassels
  L6_Pas        the belt, the candle, bone talismans, tassels, pouch, black rag strips at the hips
  L7_Buty       boots with wraps, fingerless gloves, rings, the bramble bracelet

Versions:
  v1a  a crown of thorns even on both sides, the feathers lie down over the arm
  v1b  a leaning briar bush behind the left shoulder, the feathers raised in a fan, a cape to the calves
  v2   v1a developed (accepted)
  v3   (default) v2 polished for the game: five thorns on the nape, the two longest 15% shorter, the raised pinions
       turned 28 degrees with sharp tips, a duller and narrower violet trim, the skirt off the thighs in the run,
       a readable wick and runs of wax, fewer triangles

The dye mask (vN_maska.png, white = dyed) is the plum cloth of the robe.

CLI: /tmp/bpyenv/bin/python -I tools/postac/stroje/czarnoksieznik.py --templates DIR --out DIR --variant v3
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

from PIL import Image, ImageDraw  # noqa: E402

import cialo_b  # noqa: E402
import czarnoksieznik_kit as Q  # noqa: E402
import lclib  # noqa: E402
import uczen_akademii as U  # noqa: E402
import wedrowiec as W  # noqa: E402
import zelazny_lord_kit as ZK  # noqa: E402
from czarnoksieznik_kit import mix, noise, strip, stud  # noqa: E402
from uczen_akademii import G, K, P, Piece, X, Y, Z, interp, lerp, ss, torso_w  # noqa: E402

ATLAS = K.ATLAS
VARIANT = "v3"

# --- palette: plum wool, a cooler black, ash linen, warm leather, bone; violet only in the trims and tassels ---------
PLUM, PLUM_D, PLUM_L = "#47384B", "#292130", "#76667A"
BLACK, BLACK_D, BLACK_L = "#322F37", "#1A181D", "#6D6873"
VIOLET, VIOLET_D, VIOLET_L = "#7A4AA8", "#4B2D69", "#A684C8"
ASH, ASH_D = "#8B8488", "#5B555D"
BONE, BONE_D = "#D2C5A6", "#857457"
LEATHER, LEATHER_L = "#4A342A", "#7A5E48"
BRASS, BRASS_D = "#94783F", "#5A4826"
THORN, THORN_L = "#241D21", "#BBA997"
RAVEN = "#20222B"
MUD = "#75695F"
main_override = None

for _s, _p in (("bone", (0.70, 0.0, 0.0, 0.0)), ("thorn", (0.62, 0.0, 0.0, 0.0)), ("feather", (0.66, 0.0, 0.0, 0.0)),
               ("wax", (0.55, 0.0, 0.0, 0.0)), ("iron", (0.55, 0.60, 0.0, 0.0))):
    if _s not in K.SLOTS:
        K.SLOTS.append(_s)
    K.SLOT_PROPS[_s] = _p
K.SLOT_PROPS["linen"] = (0.93, 0.0, 0.0, 0.0)
K.SLOT_PROPS["silk"] = (0.72, 0.0, 0.0, 0.0)
K.SLOT_PROPS["leather"] = (0.62, 0.0, 0.0, 0.0)
K.SLOT_PROPS["thread"] = (0.75, 0.0, 0.0, 0.0)

CAPE_CHAIN = [("Cape1", Vector((0.0, 0.46, 1.45)), Vector((0.0, 0.62, 0.62))),
              ("Cape2", Vector((0.0, 0.62, 0.62)), Vector((0.0, 0.74, -0.45)))]
CAPE_SWING = {"rest": (0.0, 0.0), "walk": (6.0, 13.0), "run": (11.0, 36.0)}


def plum():
    return main_override or PLUM


def pal():
    return {"main": plum(), "main_d": PLUM_D, "main_l": PLUM_L, "thread": ASH, "acc": VIOLET, "acc_d": VIOLET_D, "acc_l": VIOLET_L,
            "hat": BLACK, "hat_d": BLACK_D, "hat_l": BLACK_L}


U.pal = W.pal = pal  # the shared painter layers take this outfit's colours


def is_b():
    return VARIANT == "v1b"


def v3():
    return VARIANT == "v3"


def polish():
    """v3's violet: 18% less saturated."""
    global VIOLET, VIOLET_D, VIOLET_L
    VIOLET, VIOLET_D, VIOLET_L = "#764F9C", "#4B3264", "#A287C0"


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


def spike(name, layer, style, wt, base, d0, d1, L, r, sides=5, n=4, share=None):
    """A curved thorn: leaves along d0, ends along d1. Returns the piece and its centre line."""
    d0, d1 = d0.normalized(), d1.normalized()

    def at(s):
        return base + (d0 * (s - s * s / 2) + d1 * (s * s / 2)) * L
    ts = {5: [0.0, 0.10, 0.36, 0.64, 0.86], 4: [0.0, 0.12, 0.45, 0.78], 3: [0.0, 0.40, 0.75], 2: [0.0, 0.5]}[n]
    rad = [r * (1.35 if s == 0 else 1.0) * (1 - s) ** 0.75 for s in ts]
    rows = pt_tube([at(s) for s in ts], rad, sides)
    return Piece(name, layer, "thorn", style, wt, rows=rows, closed=True, uvmode="norm", caps=(None, at(1.0)), share=share,
                 inside=at(0.3)), at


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


def panel_w(p):
    return U.w_trunk(p, 0.26, 0.15)


def under():
    L = "L1_Spodnia"
    pcs = [p for p in U.shirt() if p.name.startswith("trousers_")]
    for p in pcs:
        p.layer, p.style = L, "trousers"
    r = random.Random(9)
    rows = []  # the neckcloth: ash linen wound round the throat, loose on the chest in the robe's opening
    for z, a, b in ((1.62, 0.640, 0.424), (1.74, 0.560, 0.392), (1.80, 0.500, 0.372), (1.83, 0.512, 0.384), (1.90, 0.462, 0.360),
                    (1.915, 0.474, 0.368), (1.975, 0.430, 0.345), (1.97, 0.390, 0.315)):
        row = G.ring(Vector((0, 0.01, z)), a, b, 2.1, 13 if v3() else 15)
        for q in row:
            q.z += r.uniform(-0.010, 0.010)
            if z < 1.70 and q.y < 0:
                q.z -= 0.26 * ss(0.50, 0.0, abs(q.x))
                q.y -= 0.050 * ss(0.50, 0.0, abs(q.x))
        rows.append(row)
    pcs.append(Piece("neckcloth", L, "linen", "neckcloth", "UpperTorso", rows=rows, closed=True, inside=Vector((0, 0, 1.8))))
    # the front panel in the robe's split: black-edged ash linen with the old warlock's eight-rayed star
    rows, C = [], 11
    for z in (-1.42, -1.18, -0.90, -0.62, -0.34, -0.06, 0.22, 0.46):
        a, b, cy, _ = skirt_at(z)
        half = interp(z, [-1.42, 0.46], [33.0, 30.0])
        row = G.ring(Vector((0, cy, z)), a - 0.045, b - 0.030, SK_N, C, -90 - half, -90 + half)
        for i, q in enumerate(row):
            q += radial(q) * (0.034 * math.sin(i * 1.9 + 0.5 * z) * ss(0.3, -0.7, z) - 0.05 * ss(20.0, 36.0, abs(math.degrees(math.atan2(q.x, -q.y)))))
        rows.append(row)
    for q, d in zip(rows[0], (0.14, 0.02, 0.0, 0.24, 0.04, -0.06, 0.02, 0.19, -0.04, 0.05, 0.16)):
        q.z += d
    pcs.append(Piece("panel", L, "linen", "panel", panel_w, rows=rows, closed=False, inside=Vector((0, 0.3, -0.4)),
                     double={"thick": 0.014, "rim_only": True, "style": "panel"}))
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


def bell_row(sx, j, n=16):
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
    rows = [G.ring(Vector((0, cy, z)), a, b, n, 20) for z, a, b, cy, n in TP]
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
    C = 43 if v3() else 47
    rows, cents, amps = [], [], []
    for z, g in zip(SK_Z[::-1], SK_G[::-1]):
        a, b, cy, amp = skirt_at(z)
        rows.append(G.ring(Vector((0, cy, z)), a, b, SK_N, C, -90 + g, 270 - g))
        cents.append(Vector((0, cy, z)))
        amps.append(amp)
    rows, F = K.fold_rows(rows, cents, amps, 11, phase=0.4, edge_fade=0.05, closed=False)
    tz = tatter(C, 23, (4, 8), (0.16, 0.42))
    for i, p in enumerate(rows[0]):
        p.z += 0.03 * F[0][i] + tz[i]
        q = p + radial(p) * -0.05 * tz[i]
        p.x, p.y = q.x, q.y
        e = min(i, C - 1 - i) / (C - 1)
        p.z += 0.16 * max(0.0, 1.0 - e / 0.07) ** 2
    pcs.append(Piece("robe_skirt", L, "linen", "robe_skirt", skirt_w, rows=rows, closed=False, fold=F, inside=Vector((0, 0, -0.3)),
                     double={"thick": 0.024, "style": "lining", "slot": "linen", "density": 0.40}))
    if v3():
        pcs[-1].lining_to = 5  # not under the belt
    for side, sx in (("Left", 1.0), ("Right", -1.0)):
        wt = K.w_arm(side)
        rows, c = [], []
        for z, r in ((0.74, 0.250), (0.86, 0.262), (1.00, 0.276), (1.16, 0.280), (1.30, 0.276)):
            cc = Vector((sx * (0.955 - 0.05 * max(0.0, z - 1.0)), 0.0, z))
            rows.append(G.ring(cc, min(r, 0.264), r, 2.1, 14))
            c.append(cc)
        for z in (1.43, 1.53, 1.60, 1.650):
            e = math.sqrt(max(0.0, 1.0 - ((z - 1.36) / 0.33) ** 2))
            outer, inner = 0.875 + 0.30 * e, interp(z, [1.43, 1.53, 1.60, 1.650], [0.80, 0.79, 0.75, 0.71])
            cc = Vector((sx * (outer + inner) / 2, 0.0, z))
            rows.append(G.ring(cc, (outer - inner) / 2, 0.258 * e, 2.1, 14))
            c.append(cc)
        rows, F = K.fold_rows(rows, c, [0.004, 0.018, 0.018, 0.010, 0.005, 0, 0, 0, 0], 5, phase=1.0 * sx)
        pcs.append(Piece("sleeve_" + side, L, "linen", "sleeve", wt, rows=rows, closed=True, fold=F,
                         caps=(None, Vector((sx * 0.84, 0, 1.690)))))
        rb = [bell_row(sx, j) for j in range(len(BELL))]
        rows, F = K.fold_rows([q for q, _ in rb], [q for _, q in rb], [0.030, 0.026, 0.018, 0.004, 0.0], 6, phase=0.6 * sx)
        for q, d in zip(rows[0], tatter(16, 41 if sx > 0 else 47, (3, 5), (0.06, 0.13), 0.015)):
            q.z += d
        pcs.append(Piece("bell_" + side, L, "linen", "bell", wt, rows=rows, closed=True, fold=F, inside=rb[2][1],
                         double={"thick": 0.020, "style": "bell_in", "slot": "linen", "density": 0.5}))
        # the seam at the elbow is bound with a violet cord
        rows = [G.ring(Vector((sx * 0.957, 0, z)), 0.258 + d, 0.276 + d, 2.1, 14)
                for z, d in ((0.752, -0.004), (0.762, 0.016), (0.800, 0.016), (0.810, -0.004))]
        pcs.append(Piece("bind_" + side, L, "thread", "cord", wt, rows=rows, closed=True, uvmode="norm", inside=Vector((sx * 0.957, 0, 0.78))))
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# L3 the bramble collar


def stem_pt(t, k=0, out=0.0):
    """The middle of the twisted collar (k None) or one of its three stems at angle t: it lies on the shoulders in front
    and at the sides, behind the head it dips close to the neck, under long hair."""
    back = ss(150.0, 60.0, abs(t - 90.0) * 2.0)
    s = math.sin(math.radians(t))
    a = 0.735
    b = lerp(0.600, 0.505, back) if s > 0 else 0.575
    x, y = G.se(math.radians(t), a, b, 2.2)
    z = lerp(1.790, 1.800, back) + 0.05 * abs(math.cos(math.radians(t))) - 0.13 * ss(0.3, 1.0, -s)
    p = Vector((x, y + 0.01, z))
    if k is not None:
        ph = math.radians(t * 3.4 + 120.0 * k)
        o = Vector((x, y * 1.4, 0)).normalized()
        e = 1 - 0.45 * back
        p += o * (0.060 * e * math.cos(ph)) + Z * (0.066 * math.sin(ph))
    return p + Vector((x, y * 1.4, 0)).normalized() * out


# (angle, length, lean from the vertical at the root, crook: how far the tip turns round the neck, base radius)
CROWN = [(41, 0.84, 66, 0.50, .096), (27, 1.18, 54, -0.40, .118), (10, 0.88, 60, 0.45, .102),
         (-8, 0.64, 62, -0.45, .086), (-32, 0.46, 64, 0.5, .072),
         (139, 0.78, 66, -0.50, .094), (152, 1.14, 54, 0.40, .116), (168, 0.94, 58, -0.45, .104),
         (184, 0.66, 62, -0.45, .086), (209, 0.48, 64, 0.5, .072)]


def thorns():
    L, wt = "L3_Ciernie", "UpperTorso"
    pcs, r = [], random.Random(3)
    n = 20 if v3() else 22
    for k in range(3):
        path = [stem_pt(lerp(-62.0 - 5 * k, 242.0 + 4 * k, i / (n - 1)), k) for i in range(n)]
        rad = [0.050 * (0.62 + 0.38 * math.sin(math.pi * min(1.0, 0.12 + i / (n - 1) * 0.76))) * r.uniform(0.86, 1.14) * (0.30 + 0.70 * ss(0, 3, min(i, n - 1 - i))) for i in range(n)]
        rows = pt_tube(path, rad, 3 if k == 1 else 4)
        pcs.append(Piece(f"stem_{k}", L, "thorn", "stem", wt, rows=rows, closed=True, uvmode="norm", caps=(path[0] * 2.4 - path[1] * 1.4, path[-1] * 2.4 - path[-2] * 1.4),
                         inside=path[n // 2], share="stem" if k != 1 else None))

    def add(nm, t, ln, lean, crook, rad, big):
        o = Vector((math.cos(math.radians(t)), math.sin(math.radians(t)) * 0.8, 0)).normalized()
        tg = Z.cross(o)
        a = math.radians(lean + r.uniform(-5, 5))
        d0 = o * math.sin(a) + Z * math.cos(a)
        d1 = Z * 1.0 + o * 0.05 + tg * crook
        base = stem_pt(t, None, -0.01)
        p, at = spike(nm, L, "thorn_" + "ab"[len(pcs) % 2] if big else "thorn_s", wt, base, d0, d1, ln, rad, 5 if big else 4, 5 if big and ln > 0.6 else 4 if big else 2,
                      ("thorn_" + "ab"[len(pcs) % 2]) if big else "thorn_s")
        pcs.append(p)
        return at, o, tg
    for i, (t, ln, lean, crook, rad) in enumerate(CROWN):
        if v3() and ln > 1.1:
            ln *= 0.85
        at, o, tg = add(f"thorn_{i}", t, ln * (0.92 if is_b() else 1.0), lean, crook, rad, True)
        for q, s in (((0.30, 1), (0.52, -1)) if ln > 0.8 else ((0.36, 1),) if ln > 0.55 else ()):  # side thorns
            b = at(q)
            d = (tg * s * (1 if i % 2 else -1) + o * 0.5 + Z * 0.25).normalized()
            p, _ = spike(f"barb_{i}_{q}", L, "thorn_s", wt, b, d, (d + Z * 0.9).normalized(), 0.15 + 0.10 * (1 - q), rad * 0.42, 3, 2, "thorn_t")
            pcs.append(p)
    # short ones between, low and pointing out; behind the head they lie along the stems (long hair falls over them)
    for i, t in enumerate((-46, -20, 1, 19, 34, 146, 160, 176, 197, 224)):
        add(f"small_{i}", t, r.uniform(0.20, 0.30), 88 + 14 * (i % 2), r.choice((-0.5, 0.5)), 0.040, False)
    if v3():  # five on the nape, up and back, uneven: from behind the collar goes all the way round
        for i, (t, ln, lean, crook) in enumerate(((62, 0.44, 52, 0.35), (76, 0.30, 62, -0.40), (91, 0.34, 68, 0.30), (105, 0.28, 64, 0.45), (119, 0.46, 52, -0.35))):
            add(f"nape_{i}", t, ln, lean, crook, 0.050, False)
    for i, (t, s) in enumerate(() if v3() else ((76, 1), (90, -1), (103, -1))):
        b = stem_pt(t, i, 0.0)
        tg = Z.cross(Vector((math.cos(math.radians(t)), math.sin(math.radians(t)), 0)))
        p, _ = spike(f"nape_{i}", L, "thorn_s", wt, b, tg * s + Z * 0.5, tg * s - Z * 0.1, 0.24, 0.036, 4, 3, "thorn_s")
        pcs.append(p)
    # violet cord whipped round the stems in four places
    for i, t in enumerate((-50.0, 229.0)):
        c = stem_pt(t, None)
        ax = (stem_pt(t + 4, None) - stem_pt(t - 4, None)).normalized()
        rows = pt_tube([c + ax * d for d in (-0.075, -0.06, 0.0, 0.06, 0.075)], [0.098, 0.118, 0.110, 0.118, 0.098], 8)
        pcs.append(Piece(f"whip_{i}", L, "thread", "cord", wt, rows=rows, closed=True, uvmode="norm", inside=c, share="whip"))
    if is_b():  # the briar bush: long boughs from behind the left shoulder
        for i, (t, ln, d0, d1) in enumerate(((44, 1.55, (0.8, 0.35, 0.9), (-0.25, 0.1, 1)), (30, 1.75, (1.1, 0.1, 0.8), (0.0, 0.0, 1)),
                                             (18, 1.35, (1.2, -0.1, 0.7), (0.4, 0, 1)), (56, 1.15, (0.6, 0.5, 0.9), (-0.7, 0, 1)))):
            b = stem_pt(t, None)
            p, at = spike(f"bough_{i}", L, "thorn_a", wt, b, Vector(d0), Vector(d1), ln, 0.085, 5, 5, "thorn_a")
            pcs.append(p)
            for q in (0.22, 0.38, 0.54, 0.70):
                s = 1 if int(q * 50) % 2 else -1
                d = Vector((s, r.uniform(-0.3, 0.3), 0.35)).normalized()
                p, _ = spike(f"bbarb_{i}_{q}", L, "thorn_s", wt, at(q), d, d + Z, 0.24 * (1.1 - q * 0.6), 0.036, 3, 2, "thorn_t")
                pcs.append(p)
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# L4 the raven mantle

MC = Vector((0.930, 0.0, 1.355))  # the shoulder joint: the arm turns the mantle about its own middle
MR = (0.350, 0.385, 0.372)


def dome(el, az, out=0.0):
    e, a = math.radians(el), math.radians(az)
    n = Vector((math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e)))
    p = MC + Vector((n.x * (MR[0] + out), n.y * (MR[1] + out), n.z * (MR[2] + out)))
    dn = Vector((math.sin(e) * math.cos(a), math.sin(e) * math.sin(a), -math.cos(e)))
    return p, n, dn


def mantle_w(el):
    k = lerp(0.86, 0.30, ss(5.0, 70.0, el))
    return {"LeftUpperArm": k, "UpperTorso": 1 - k}


def feather(name, root, d, n, L, w, style, wt, rows_n=5, bend=0.10, arch=0.05, layer="L4_Piora", split=None, sharp=False):
    """A closed lens of four points a row (edge, shaft in front, edge, shaft behind): a narrow quill, parallel vanes,
    one broader than the other, a slanted tip. bend: sideways; arch: how far it bows off the surface; split: (row, side)
    where the vane has parted."""
    d, n = d.normalized(), n.normalized()
    s = d.cross(n).normalized()
    ts = {6: [0.0, 0.16, 0.38, 0.62, 0.82, 0.95], 5: [0.0, 0.22, 0.52, 0.80, 0.95], 4: [0.0, 0.34, 0.74, 0.94]}[rows_n]
    rows, cents = [], []

    def centre(t):
        c = root + d * (L * t) + s * (bend * L * t * t) + n * (arch * L * math.sin(math.pi * min(1.0, t * 0.9)))
        if c.y > 0.66:  # the weapon hangs behind y 0.85: feathers that reach that far lie over instead
            c.y = 0.66 + 0.13 * (1 - math.exp(-(c.y - 0.66) / 0.13))
        return (c,
                (d + s * (2 * bend * t) + n * (arch * 2.8 * math.cos(math.pi * min(1.0, t * 0.9)))).normalized())
    for j, t in enumerate(ts):
        c, dd = centre(t)
        nn = (n - dd * n.dot(dd)).normalized()
        sd = dd.cross(nn).normalized()
        k = interp(t, [0.0, 0.16, 0.45, 0.72, 0.88, 0.95], [0.28, 0.78, 1.0, 0.92, 0.52, 0.22] if sharp else [0.28, 0.78, 1.0, 0.97, 0.78, 0.50])
        a, b = w * 0.40 * k, w * 0.60 * k
        if split and split[0] == j:
            a, b = (a * 0.45, b) if split[1] < 0 else (a, b * 0.50)
        th = 0.015 * (1.2 - 0.7 * t)
        rows.append([c - sd * a - nn * 0.16 * a, c + nn * th, c + sd * b - nn * 0.16 * b, c - nn * th])
        cents.append(c)
    tip, dd = centre(1.0)
    return Piece(name, layer, "feather", style, wt, rows=rows, closed=True, uvmode="norm", caps=(None, tip - dd.cross(n).normalized() * w * (0.02 if sharp else 0.12)),
                 share=style, inside=sum(cents, Vector()) / len(cents))


def mantle():
    L = "L4_Piora"
    pcs, r = [], random.Random(12)
    # the leather cap the feathers are sewn to
    rows = []
    for el in (-14, 8, 30, 52, 74):
        rows.append([dome(el, az, -0.018)[0] for az in range(-120, 121, 30)])
    pcs.append(Piece("cap", L, "leather", "cap", lambda p: mantle_w(math.degrees(math.asin(max(-1, min(1, (p.z - MC.z) / MR[2]))))), rows=rows,
                     closed=False, inside=MC, caps=(None, dome(90, 0, -0.018)[0])))
    b = is_b()
    # (elevation, azimuths, length, width, flare off the dome, rows, styles)
    tiers = [(0, (-74, -52, -32, -12, 8, 28, 48, 68, 90), 0.80, 0.225, 0.34, 5, "abc"),
             (27, (-82, -56, -32, -8, 16, 40, 64, 90), 0.64, 0.225, 0.30, 4, "bca"),
             (50, (-88, -52, -16, 20, 56, 98), 0.50, 0.215, 0.28, 4, "cab"),
             (71, (-95, -35, 25, 90), 0.36, 0.200, 0.26, 4, "ss")]
    for m, (el, azs, ln, w, flare, rn, sty) in enumerate(tiers):
        for i, az in enumerate(azs):
            e2, a2 = el + r.uniform(-3, 3), az + r.uniform(-4, 4)
            p, n, dn = dome(e2, a2, 0.004)
            sd = n.cross(dn)
            d = (dn + n * (flare + r.uniform(-0.06, 0.10)) + sd * r.uniform(-0.16, 0.16)).normalized()
            nn = (n + sd * r.uniform(-0.22, 0.22)).normalized()
            # longer behind and outward: the mantle reads from the player's camera
            lk = ln * r.uniform(0.88, 1.12) * (1 + 0.16 * ss(-20, 60, az))
            sp = (r.choice((2, 3)) if rn > 4 else 2, r.choice((-1, 1))) if m < 2 and r.random() < 0.35 else None
            pcs.append(feather(f"fe{m}_{i}", p - d * 0.03, d, nn, lk, w * r.uniform(0.9, 1.08), "fe_" + sty[i % len(sty)], K.w_fixed(mantle_w(el)),
                               rn, r.uniform(-0.12, 0.14), 0.05, split=sp, sharp=v3()))
    # the long pinions that break the outline: out and back, a few raised
    pin = [(12, 74, 0.80, 0.62, -0.10), (18, 54, 0.98, 0.95, 0.08), (26, 34, 1.08, 1.10, 0.28), (34, 14, 1.00, 1.10, 0.48), (42, -8, 0.82, 1.00, 0.62)]
    if b:
        pin = [(30, 80, 0.95, 1.0, 0.9), (38, 58, 1.15, 1.1, 1.2), (44, 38, 1.25, 1.1, 1.5), (48, 18, 1.15, 1.1, 1.8), (52, -4, 0.95, 1.0, 2.0)]
    for i, (el, az, ln, flare, lift) in enumerate(pin):
        p, n, dn = dome(el, az, 0.0)
        d = (dn * 0.45 + n * flare + Z * lift).normalized()
        nn = (Y * 0.85 + Z * 0.55 - X * 0.15)  # the broad side to the player's camera
        if v3():  # turned about the shaft: from the front they were edge on in the walk and the run
            a = math.radians((28, 33, 28, 25, 30)[i])
            nn = Y * (0.85 * math.cos(a) + 0.55 * math.sin(a)) + Z * (0.55 * math.cos(a) - 0.85 * math.sin(a)) - X * 0.15
        pcs.append(feather(f"pin_{i}", p - n * 0.02, d, nn, ln * 1.05, 0.245, "fe_" + "abc"[i % 3], K.w_fixed(mantle_w(45)), 6, 0.16, -0.05,
                           split=((3, 1), (2, -1), (4, 1))[i % 3], sharp=v3()))
    # the strap that holds it: from the cap's front under the thorns across the chest to the right armpit
    path = [dome(24, -112, 0.03)[0]] + [on_torso(t, z, 0.066) for t, z in ((-52, 1.34), (-70, 1.24), (-90, 1.12), (-110, 1.00), (-130, 0.89), (-152, 0.82), (-172, 0.80))]
    sides = [(Z + X * 0.35).normalized()] * len(path)
    pcs.append(strip("strap", L, "leather", "strap", torso_w, path, lambda k: sides[k], 0.095, 0.014, Vector((0, 0, 1.1)), 0.4))
    # the raven skull pinned where strap and mantle meet
    c = on_torso(-56, 1.40, 0.105)
    o = Vector((0.45, -1.0, 0.18)).normalized()
    dn = (-Z + X * -0.22).normalized()
    dn = (dn - o * dn.dot(o)).normalized()
    path = [c + dn * a + o * h for a, h in ((-0.125, -0.010), (-0.105, 0.0), (-0.050, 0.012), (0.010, 0.012), (0.055, 0.004), (0.095, 0.004),
                                            (0.175, 0.004), (0.250, -0.018))]
    rows = pt_tube(path, [0.030, 0.072, 0.098, 0.094, 0.070, 0.050, 0.036, 0.018], 8, up=o, flat=0.72)
    pcs.append(Piece("skull", L, "bone", "skull", "UpperTorso", rows=rows, closed=True, uvmode="norm", inside=path[3],
                     caps=(path[0] - dn * 0.012, path[-1] + dn * 0.045 - o * 0.024)))
    # a necklace of bones on a cord across the chest
    a, e = on_torso(-128, 1.58, 0.10), c - dn * 0.05 + o * 0.02
    mid = on_torso(-93, 1.24, 0.110)
    cp = [a * (1 - t) ** 2 + (mid * 2 - (a + e) / 2) * 2 * t * (1 - t) + e * t * t for t in [i / 10 for i in range(11)]]
    cp = [Vector((q.x, min(q.y, on_torso(math.degrees(math.atan2(q.y, q.x)), q.z, 0.088).y), q.z)) for q in cp]
    pcs.append(Piece("necklace", L, "thread", "string", "UpperTorso", rows=pt_tube(cp, [0.013] * 11, 3), closed=True, uvmode="norm", inside=mid))
    for i, (k, ln) in enumerate(((2, 0.17), (3, 0.23), (4, 0.28), (5, 0.24), (6, 0.18))):
        pcs.append(bone(f"tooth_{i}", cp[k] - Y * 0.020, -Z + X * (0.08 * (i - 2)), ln, 0.030, L, "UpperTorso", claw=True))
    return pcs


def bone(name, top, d, ln, r, layer, wt, claw=False):
    """A small knuckle bone (or a claw) hanging from `top` along d."""
    d = d.normalized()
    if claw:
        p, _ = spike(name, layer, "bone", wt, top + Z * 0.02, d, d + Vector((0.1, -0.35, 0)), ln, r, 5, 4, "claw")
        p.slot = "bone"
        return p
    path = [top + d * (ln * t) for t in (0.0, 0.08, 0.20, 0.80, 0.92, 1.0)]
    rows = pt_tube(path, [r * k for k in (0.7, 1.35, 0.72, 0.68, 1.40, 0.75)], 5)
    return Piece(name, layer, "bone", "bone", wt, rows=rows, closed=True, uvmode="norm", caps=(path[0], path[-1]), inside=path[2], share="bone")


# ---------------------------------------------------------------------------------------------------------------
# L5 the cape


CP = [(-1.40, 1.10, 1.02, 0.05), (-0.60, 1.10, 0.92, 0.05), (0.00, 1.14, 0.83, 0.05), (0.50, 1.22, 0.755, 0.05),
      (0.90, 1.290, 0.700, 0.05), (1.16, 1.295, 0.675, 0.05), (1.30, 1.270, 0.655, 0.05), (1.44, 1.205, 0.628, 0.045),
      (1.56, 1.110, 0.590, 0.04), (1.68, 0.965, 0.540, 0.035), (1.77, 0.800, 0.485, 0.03), (1.84, 0.650, 0.440, 0.02),
      (1.90, 0.540, 0.410, 0.02)]


def smooth_interp(x, xs, ys):
    return sum(interp(x + d, xs, ys) for d in (-0.09, -0.06, -0.03, 0.0, 0.03, 0.06, 0.09)) / 7


def cape_pt(t, z, off=0.0):
    zs = [q[0] for q in CP]
    a, b, cy = (smooth_interp(z, zs, [q[k] for q in CP]) for k in (1, 2, 3))
    x, y = G.se(math.radians(t), a + off, b + off, 2.15)
    return Vector((x, y + cy, z))


def cape_cfg():
    if is_b():
        return dict(C=31, top=(40.0, 214.0), hem=(52.0, 150.0), amp=0.11, folds=3.6,
                    ts=[52, 62, 72, 84, 96, 108, 120, 132, 142, 150], zs=[-1.0, -1.35, -1.55, -1.25, -1.45, -1.60, -1.30, -0.9, -0.3, 0.2])
    return dict(C=30, top=(38.0, 226.0), hem=(47.0, 156.0), amp=0.205, folds=4.6,
                ts=[47, 56, 65, 75, 86, 96, 106, 116, 126, 138, 149, 160],
                zs=[-0.05, -0.46, -0.86, -0.46, -0.42, -0.98, -0.50, -0.14, -0.46, 0.14, 0.58, 0.80])


def cape_w(p):
    """The torso, the part on the right shoulder with the arm, the tail on Cape1 / Cape2: long blends round the joints, so
    the running cape hangs in one arc."""
    back = ss(0.20, 0.42, p.y)
    x = abs(p.x)
    arm = ss(0.62, 1.02, x) * ss(1.80, 1.38, p.z) * 0.78 * (1 - back * ss(1.15, 0.70, p.z))
    arm = max(arm, 0.55 * back * ss(0.60, 0.98, x) * ss(1.55, 1.25, p.z) * ss(0.10, 0.80, p.z))
    if p.x > 0:
        arm *= 0.35  # the left edge lies under the mantle, behind the arm
    c1 = back * ss(1.50, 0.75, p.z)
    c2 = back * ss(0.95, -0.15, p.z)
    k = 1 - arm
    return {b: v for b, v in {("Left" if p.x > 0 else "Right") + "UpperArm": arm, "UpperTorso": k * (1 - c1),
                              "Cape1": k * c1 * (1 - c2), "Cape2": k * c1 * c2}.items() if v > 1e-4}


CAPE_ROWS = [0.0, 0.11, 0.22, 0.33, 0.44, 0.55, 0.66, 0.77, 0.87, 0.94, 1.0]


def cape_fold(t, z, n):
    """Deep folds in the back, leaning as they climb and of uneven width."""
    ub = (t - 40.0) / 120.0
    ph = 2 * math.pi * (n * (ub + 0.05 * math.sin(ub * 8.0)) + 0.22 * (z + 0.3)) + 1.2
    return 0.80 * math.cos(ph) + 0.28 * math.cos(1.9 * ph + 0.7)


CAPE_TIPS = []
CAPE_MARK = [0.0, 0.0, None]  # where the raven goes: the painter's coordinates of the middle of the back


def cape():
    L, cfg = "L5_Peleryna", cape_cfg()
    C, rows, F, r = cfg["C"], [], [], random.Random(17)
    jit = [r.uniform(-1, 1) for _ in range(C)]
    for v_ in CAPE_ROWS:
        s_ = v_ ** (1 / 0.86)
        row, f2 = [], []
        for i in range(C):
            u = i / (C - 1)
            th = lerp(*cfg["hem"], u)
            t = lerp(th, lerp(*cfg["top"], u), s_)
            z = lerp(interp(th, cfg["ts"], cfg["zs"]), 1.88, v_)
            low = 1 - ss(0.35, 1.55, z)
            f = cape_fold(th, z, cfg["folds"])
            amp = cfg["amp"] * (0.14 + 0.86 * low ** 0.8) * ss(1.74, 1.10, z) * ss(0.0, 0.08, u) * (0.35 + 0.65 * ss(1.0, 0.80, u))
            amp *= 1 - 0.50 * math.exp(-(((th - 92.0) / 22.0) ** 2 + ((z - 0.75) / 0.40) ** 2))  # calmer under the raven
            row.append(cape_pt(t, z, amp * f + 0.006 * jit[i] * low))
            f2.append(f * ss(1.75, 1.2, z))
        rows.append(row)
        F.append(f2)
    for row in rows:  # flat on the shoulder blades: the game's long hair hangs at y 0.54 - 0.60 and falls over it
        for q in row:
            lim = 0.505 + 0.30 * ss(1.30, 0.80, q.z)
            k = ss(0.95, 0.66, abs(q.x)) * ss(0.85, 1.25, q.z)
            if q.y > lim:
                q.y = lerp(q.y, lim + 0.10 * (q.y - lim), k)
    CAPE_TIPS[:] = [i for i in range(2, C - 2) if rows[0][i].z < min(rows[0][k].z for k in (i - 2, i - 1, i + 1, i + 2))]
    tz = tatter(C, 31, (3, 6), (0.08, 0.24))
    for i, q in enumerate(rows[0]):
        q.z += 0.050 * F[0][i] + (0.0 if min(abs(i - k) for k in CAPE_TIPS) < 1 else tz[i])
    for row in rows:  # clear of the sleeves
        for q in row:
            if 0.05 < q.z < 1.30 and abs(q.x) > 0.4:
                sx = math.copysign(0.965, q.x)
                d = Vector((q.x - sx, q.y, 0))
                if d.length < 0.36:
                    d = d.normalized() if d.length > 1e-4 else Y
                    q.x, q.y = sx + d.x * 0.36, d.y * 0.36
    return [Piece("cape", L, "linen", "cape", cape_w, rows=rows, closed=False, fold=F, inside=Vector((0.0, 0, 1.0)),
                  double={"thick": 0.028, "style": "cape_lining", "slot": "linen", "density": 0.40})]


def tassel(name, top, layer, wt, ln=0.26, r=0.058, d=-Z, share="tassel"):
    """A knot, a neck and a flared skirt of threads."""
    d = d.normalized()
    path = [top, top + d * 0.036, top + d * 0.085, top + d * (ln * 0.60), top + d * ln]
    rows = pt_tube(path, [r * k for k in (0.45, 1.0, 0.50, 0.92, 1.12)], 6)
    return Piece(name, layer, "thread", "tassel", wt, rows=rows, closed=True, uvmode="norm", caps=(path[0], path[-1] - d * 0.015), inside=path[3], share=share)


def cape_tassels(cp):
    pcs = []
    for i in CAPE_TIPS:
        q = cp.rows[0][i]
        w = K.w_fixed(cape_w(q))
        pcs.append(tassel(f"cape_tassel_{i}", q + Z * 0.035 + radial(q) * 0.014, "L5_Peleryna", w, 0.34, 0.072))
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# L6 the belt and what hangs on it


BZ = 0.30


def belt_pt(t, out=0.0, z=0.0):
    p = on_torso(t, 0.34, 0.046 + out)
    p.z = BZ + z - 0.03 * math.cos(math.radians(t) - 0.5)
    return p


def hang_w(t, z=-0.05):
    return K.w_fixed(skirt_w(on_skirt(t, z)))


def cord(name, pts, wt, r=0.013, style="string"):
    return Piece(name, "L6_Pas", "thread", style, wt, rows=pt_tube(pts, [r] * len(pts), 3), closed=True, uvmode="norm",
                 inside=pts[len(pts) // 2], share=style + str(len(pts)))


def rags(skirt):
    """The old skin's black fringe: torn strips of cloth hung from the belt round the hips, each with its own length."""
    pcs, r = [], random.Random(8)
    C = len(skirt.rows[0])
    for i, (col, ln, w) in enumerate(((3.4, 3.1, 1.2), (6.3, 4.2, 1.35), (9.3, 2.9, 1.2), (12.4, 4.4, 1.35),
                                      (33.8, 3.6, 1.3), (36.8, 4.5, 1.35), (39.8, 3.0, 1.2), (42.7, 4.0, 1.25))):
        js = [lerp(5.42 - ln * 0.80, 5.42, k / 3) for k in range(4)]
        rows, wts, pts = [], [], []
        for n, j in enumerate(js):
            row = []
            half = w * (0.62 + 0.38 * n / 3) * (0.82 if n == 0 else 1.0)
            for u in (-1.0, 0.0, 1.0):
                c = min(C - 1.01, max(0.01, col + u * half + 0.35 * math.sin(n * 1.3 + i)))
                j0, c0 = min(int(j), 5), int(c)
                fj, fc = j - j0, c - c0
                q, wq = Vector(), {}
                for jj, cc, k in ((j0, c0, (1 - fj) * (1 - fc)), (j0, c0 + 1, (1 - fj) * fc), (j0 + 1, c0, fj * (1 - fc)), (j0 + 1, c0 + 1, fj * fc)):
                    s = skirt.rows[jj][cc]
                    q += s * k
                    for b, v in skirt.weights(s).items():
                        wq[b] = wq.get(b, 0.0) + v * k
                q = q + radial(q) * (lerp(0.058, 0.016, ss(4.7, 5.4, j)) + 0.018 * (1 - n / 3) + 0.014 * (u == 0) * (n < 3)) + Z * (r.uniform(-0.05, 0.05) - 0.07 * (u == 0) if n == 0 else 0)
                row.append(q)
                pts.append(q)
                wts.append(wq)
            rows.append(row)

        def wt(p, pts=pts, wts=wts):
            return wts[min(range(len(pts)), key=lambda k: (pts[k] - p).length_squared)]
        pcs.append(Piece(f"rag_{i}", "L6_Pas", "linen", "rag_" + "ab"[i % 2], wt, rows=rows, closed=False, inside=Vector((0, 0, rows[2][1].z)),
                         double={"thick": 0.018, "rim_only": True, "style": "rag_a"}, share="rag_" + "ab"[i % 2]))
    return pcs


def belt(skirt):
    L = "L6_Pas"
    pcs = rags(skirt)
    rows = [[], [], [], []]
    m = 24 if v3() else 28
    for i in range(m):
        t = 90.0 + 360.0 * i / m
        for k, (dr, dz) in enumerate(((-0.03, -0.104), (0.0, -0.096), (0.0, 0.096), (-0.03, 0.104))):
            rows[k].append(belt_pt(t, dr, dz))
    pcs.append(Piece("belt", L, "leather", "belt", torso_w, rows=rows, closed=True, inside=Vector((0, 0, BZ))))
    # a violet cord wound twice round the belt, knotted at the right front, two tassels hanging from the knot
    for k, (dz, ph) in enumerate(((0.0, 0.4),)):
        n = 22 if v3() else 26
        path = [belt_pt(-70 + 360 * i / n, 0.010, dz + 0.050 * math.sin(2 * math.pi * i / n * 2 + ph)) for i in range(n)]
        pcs.append(Piece(f"belt_cord_{k}", L, "thread", "cord_long", torso_w, rows=G.tube_rows(path, 0.026, 3), closed=True, uvmode="norm",
                         inside=Vector((0, 0, BZ)), share="belt_cord"))
    t = -115.0
    o = U.outward(t)
    c = belt_pt(t, 0.034)
    pcs.append(Piece("knot", L, "thread", "cord", torso_w, rows=G.lathe(c - o * 0.01 - Z * 0.065, Z, [(0.03, 0.0), (0.070, 0.03), (0.076, 0.065), (0.066, 0.105), (0.03, 0.13)], 8),
                     closed=True, uvmode="norm", inside=c, caps=(c - Z * 0.075, c + Z * 0.07)))
    for k, (dt, z1) in enumerate(((3.0, -0.38), (-4.5, -0.62))):
        wt = hang_w(t + dt, -0.2)
        pts = [c - Z * 0.03, on_skirt(t + dt, 0.08, 0.075), on_skirt(t + dt, (z1 + 0.08) / 2, 0.070), on_skirt(t + dt, z1, 0.070)]
        pcs.append(cord(f"tassel_cord_{k}", pts, wt, 0.018, "cord"))
        pcs.append(tassel(f"belt_tassel_{k}", pts[-1] + Z * 0.03, L, wt, 0.33, 0.072))
    # the buckle: a plain ring of old brass with its tongue
    c = belt_pt(-90, 0.020)
    ring_ = [c + X * (0.115 * math.cos(a)) + Z * (0.125 * math.sin(a)) for a in [2 * math.pi * k / 10 for k in range(10)]]
    pcs.append(Piece("buckle", L, "metal", "brass", torso_w, rows=G.tube_rows(ring_, 0.024, 4 if v3() else 5), closed=True, uvmode="norm", inside=c))
    pcs.append(Piece("buckle_pin", L, "metal", "brass", torso_w, rows=G.tube_rows([c - X * 0.13 - Y * 0.015, c + X * 0.12 - Y * 0.028], 0.015, 4, closed_path=False),
                     closed=True, uvmode="norm", inside=c, caps=(c - X * 0.135 - Y * 0.015, c + X * 0.13 - Y * 0.028)))
    # the candle: a stout cream candle burnt down on one side, tied to the belt at the right hip with two cords
    t = -141.0
    o = U.outward(t)
    wt = hang_w(t)
    b = on_skirt(t, -0.30, 0.140)
    ax = (Z + o * 0.05).normalized()
    ring8 = [(0.100, 0.0), (0.108, 0.02), (0.102, 0.26), (0.108, 0.40), (0.096, 0.455), (0.070, 0.440)]
    rows = G.lathe(b, ax, ring8, 10)
    r = random.Random(4)
    for row in rows[3:]:
        for i, q in enumerate(row):
            q += ax * (0.045 * math.cos(2 * math.pi * i / 10 + 0.7) + r.uniform(-0.012, 0.012))
    pcs.append(Piece("candle", L, "wax", "candle", wt, rows=rows, closed=True, uvmode="norm", inside=b + ax * 0.2, caps=(b, b + ax * 0.425)))
    fat = 1.35 if v3() else 1.0
    for i, (a, h, ln) in enumerate(((0.3, 0.43, 0.30), (2.4, 0.43, 0.40), (4.6, 0.43, 0.23)) if v3() else ((0.3, 0.40, 0.20), (2.6, 0.38, 0.27), (4.6, 0.41, 0.15))):  # runs of wax
        u, v = G.frame(ax)
        e = u * math.cos(a) + v * math.sin(a)
        p = [b + ax * (h - ln * s) + e * (0.104 + 0.006 * s) for s in (0.0, 0.7, 1.0)]
        pcs.append(Piece(f"drip_{i}", L, "wax", "drip", wt, rows=pt_tube(p, [0.016 * fat, 0.018 * fat, 0.024 * fat * fat], 5 if v3() else 4, up=e), closed=True, uvmode="norm", inside=p[1],
                         caps=(None, p[-1] - ax * 0.022), share="drip"))
    w0 = b + ax * 0.42
    hw = 1.6 if v3() else 1.0  # v3: a wick to be seen, over the rim
    pcs.append(Piece("wick", L, "thread", "wick", wt, rows=pt_tube([w0, w0 + ax * 0.05 * hw, w0 + ax * 0.085 * hw + o * 0.025], [0.012 * hw, 0.011 * hw, 0.010 * hw], 4), closed=True,
                     uvmode="norm", inside=w0 + ax * 0.04, caps=(None, w0 + ax * 0.095 * hw + o * 0.03)))
    for i, h in enumerate((0.105, 0.215)):
        rows = G.lathe(b + ax * h, ax, [(0.106, -0.022), (0.122, 0.0), (0.106, 0.022)], 10)
        pcs.append(Piece(f"candle_tie_{i}", L, "thread", "cord", wt, rows=rows, closed=True, uvmode="norm", inside=b + ax * h, share="tie"))
        s = Z.cross(o).normalized() * (0.055 * (1 if i else -1))
        pts = [b + ax * h + s + o * 0.02, b + ax * 0.34 + s * 1.3 - o * 0.11, belt_pt(t + (4 if i else -4), 0.030, -0.03)]
        pcs.append(cord(f"candle_cord_{i}", pts, wt, 0.015))
    # bone talismans on strings at the left hip: knuckle bones, a holed disc with a rune, a claw, a violet bead
    for i, (t, z1, kind) in enumerate(((-66.0, -0.08, "bone"), (-56.0, -0.32, "disc"), (-46.0, -0.10, "bone"), (-37.0, -0.28, "claw"))):
        wt = hang_w(t, z1 - 0.12)
        o = U.outward(t)
        top = belt_pt(t, 0.030, -0.02)
        end = on_skirt(t, z1, 0.112)
        pcs.append(cord(f"tal_cord_{i}", [top, (top + end) / 2 + o * 0.03, end], lambda p, wt=wt: torso_w(p) if p.z > 0.2 else wt(p)))
        if kind == "disc":
            v, f = G.prism([(0.090 * math.cos(2 * math.pi * k / 9), 0.090 * math.sin(2 * math.pi * k / 9)) for k in range(9)], 0.026, end - Z * 0.07, G.mat_look(o), dome=0.006)
            pcs.append(Piece("tal_disc", L, "bone", "rune_disc", wt, verts=v, faces=f, inside=end - Z * 0.07))
        elif kind == "claw":
            pcs.append(bone(f"tal_{i}", end, -Z + o * 0.2, 0.26, 0.040, L, wt, claw=True))
        else:
            pcs.append(bone(f"tal_{i}", end + Z * 0.01, -Z + Z.cross(o) * 0.12, 0.27, 0.036, L, wt))
        pcs.append(Piece(f"bead_{i}", L, "thread", "bead", wt, rows=G.lathe(end + Z * 0.035, Z, [(0.018, 0.0), (0.034, 0.02), (0.018, 0.045)], 6),
                         closed=True, uvmode="norm", inside=end + Z * 0.05, share="bead"))
    # the herb pouch with a drawstring at the back of the right hip
    t = 146.0
    o = U.outward(t)
    wt = hang_w(t, -0.16)
    c = on_skirt(t, -0.10, 0.160)
    prof = [(0.050, -0.185), (0.125, -0.150), (0.150, -0.060), (0.120, 0.050), (0.062, 0.105), (0.100, 0.165)]
    rows = G.lathe(c, Z, prof, 10)
    for row in rows:
        for i, q in enumerate(row):
            q += (q - Vector((c.x, c.y, q.z))) * (0.10 * (-1) ** i)
    pcs.append(Piece("pouch", L, "leather", "pouch", wt, rows=rows, closed=True, inside=c, caps=(c - Z * 0.20, c + Z * 0.13)))
    pcs.append(Piece("pouch_tie", L, "thread", "cord", wt, rows=G.lathe(c + Z * 0.105, Z, [(0.066, -0.016), (0.082, 0.0), (0.066, 0.016)], 8), closed=True,
                     uvmode="norm", inside=c + Z * 0.105, share="tie"))
    pcs.append(cord("pouch_cord", [c + Z * 0.10 + o * 0.05, belt_pt(t, 0.034, -0.02)], wt, 0.016))
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# L7 boots, gloves, rings


def boots_gloves(body):
    L = "L7_Buty"
    pcs = [p for p in U.boots() if not p.name.startswith("lace_")]
    a = cialo_b.J("LeftAnkle")
    for side, sx in (("Left", 1.0), ("Right", -1.0)):
        # rag wraps wound up the shaft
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

        def hand_ring(z, out, n=12):
            cc = Vector((sx * 0.948, -0.03, z))
            pts = [(q.x - cc.x, q.y - cc.y) for q in vs if abs(q.z - z) < 0.110]
            return [cc + Vector((math.cos(q), math.sin(q), 0)) * (max(K.hull_radius(pts, q + dq) for dq in (-0.2, 0.0, 0.2)) + out) for q in
                    [2 * math.pi * i / n for i in range(n)]]
        rows = [hand_ring(-0.170, 0.008), hand_ring(-0.165, 0.026), hand_ring(-0.10, 0.026), hand_ring(0.0, 0.026), hand_ring(0.09, 0.024), hand_ring(0.18, 0.026)]
        for k in (0, 1):
            for i, q in enumerate(rows[k]):
                q.z += 0.010 * math.sin(i * 2.2 + sx) + 0.018 * (abs(math.cos(2 * math.pi * i / 12)) > 0.8)
        pcs.append(Piece("glove_" + side, L, "leather", "glove", side + "Hand", rows=rows, closed=True, inside=Vector((sx * 0.948, -0.03, -0.05))))
        # rings on the bare fingers
        for k, z in enumerate((-0.240,)):
            rows = [hand_ring(z + dz, o_, 12) for dz, o_ in ((-0.013, 0.0), (0.0, 0.013), (0.013, 0.0))]
            pcs.append(Piece(f"ring_{side}{k}", L, "metal", "brass", side + "Hand", rows=rows, closed=True, uvmode="norm", inside=Vector((sx * 0.948, -0.03, z)),
                             share="ring"))
            q = rows[1][0 if sx > 0 else 6]
            pcs.append(stud(q, X * sx, 0.048 if k == 0 else 0.036, f"ring_stone_{side}{k}", L, side + "Hand", "stone", "gem", 7, "ring_stone"))
    # the bramble bracelet on the right wrist
    n = 14
    c = Vector((-0.955, -0.01, 0.235))
    path = [c + Vector((math.cos(q) * 0.268, math.sin(q) * 0.282, 0.022 * math.sin(3 * q))) for q in [2 * math.pi * i / n for i in range(n)]]
    pcs.append(Piece("bracelet", L, "thorn", "stem", "RightLowerArm", rows=G.tube_rows(path, 0.026, 4), closed=True, uvmode="norm", inside=c))
    for i in range(0, n, 2):
        o = (path[i] - c).normalized()
        if o.x > 0.4:  # not on the body's side
            continue
        p, _ = spike(f"bracelet_t{i}", L, "thorn_s", "RightLowerArm", path[i], o + Z * 0.2, o * 0.4 + Z * (-1) ** (i // 2), 0.13, 0.020, 3, 2, "thorn_t")
        pcs.append(p)
    for p in pcs:
        p.layer = L
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# painting


def lay_thorn(tip=0.55, seed=1):
    """Black horn: long grain, a rubbed ridge, the last third worn pale."""
    def f(cv):
        rg = np.random.default_rng(seed)
        g = np.interp(cv.U, np.linspace(0, 1, 40), rg.uniform(-1, 1, 40))
        n = noise(cv, 0.05, seed + 1)
        cv.mul(1 + 0.30 * g + 0.12 * n)
        ridge = np.maximum.reduce([np.exp(-((cv.U - c) / 0.035) ** 2) for c in (0.0, 0.2, 0.4, 0.6, 0.8, 1.0)])
        mix(cv, ridge * (0.40 + 0.25 * n), "#6E6066", False)
        k = np.clip((cv.V + 0.10 * n + 0.06 * g - tip) / 0.38, 0, 1) ** 1.2
        mix(cv, k * 0.88, THORN_L, False)
        for c in (0.18, 0.27, 0.40):  # growth rings at the foot
            cv.mul(1 - 0.35 * np.exp(-((cv.V - c - 0.02 * g) / 0.012) ** 2))
        cv.mul(np.clip(0.70 + cv.V * 1.6, 0, 1))
        cv.hgt = cv.hgt + 0.25 * g
    return f


def lay_bark(seed=2):
    def f(cv):
        rg = np.random.default_rng(seed)
        g = np.interp(cv.U, np.linspace(0, 1, 26), rg.uniform(-1, 1, 26))
        n = noise(cv, 0.03, seed + 1)
        cv.mul(1 + 0.35 * g + 0.20 * n)
        mix(cv, np.clip(g * 1.5 - 0.3 + 0.5 * n, 0, 1) * 0.55, "#76676A", False)
        cv.mul(1 - 0.4 * np.exp(-((((cv.V * 17) % 1.0) - 0.5) / 0.09) ** 2))
        cv.hgt = cv.hgt + 0.3 * g
    return f


def lay_feather(seed=1, sheen=0.75, splits=3, small=False):
    """A raven's feather, both faces (U 0..0.5 the front, 0.5..1 the back): barbs slanting to the tip, a blue sheen on the
    broad vane, a violet one on the narrow, a dull pale rim, a horn shaft, slits where the barbs have parted."""
    def f(cv):
        rg, rnd = np.random.default_rng(seed), random.Random(seed)
        x = (cv.U * 2) % 1.0 - 0.5
        wd = cv.W / 2
        dist = np.abs(x) * wd
        n = noise(cv, 0.10, seed)
        s = cv.sv - dist * 1.5
        cell = rg.random(2048).astype(np.float32)
        barb = cell[np.clip(((s + 0.006 * n) / 0.011 + 400).astype(int), 0, 2047)] * 2 - 1
        side = np.where(cv.U < 0.5, x, -x) > 0
        band = np.exp(-((np.abs(x) - 0.26 - 0.05 * n) / 0.13) ** 2) * np.clip((cv.V - 0.12) / 0.3, 0, 1)
        mix(cv, band * sheen * (0.62 + 0.38 * barb) * side, "#46566E", False)
        mix(cv, band * sheen * 0.75 * (0.62 + 0.38 * barb) * ~side, "#584A72", False)
        rim = np.clip((np.abs(x) * 2 - 0.80) / 0.16, 0, 1)
        rim = np.maximum(rim, np.clip((cv.V - 0.90 + 0.25 * np.abs(x)) / 0.08, 0, 1) * 0.8)
        mix(cv, rim * (0.55 + 0.30 * barb) * np.clip((cv.V - 0.25) / 0.2, 0, 1) * 0.80, "#8E97A8", False)
        cv.mul(1 + 0.26 * barb)
        cv.hgt = 0.26 * barb
        for _ in range(splits):
            s0, sd, reach = rnd.uniform(0.35, 0.88) * cv.H, rnd.choice((-1, 1)), rnd.uniform(0.12, 0.26)
            m = (np.sign(x) == sd) & (np.abs(x) > reach)
            g = np.exp(-((s - s0) / (0.006 + 0.03 * np.clip(np.abs(x) - reach, 0, 1))) ** 2) * m
            cv.mul(1 - 0.75 * g)
            cv.hgt = cv.hgt - 0.6 * g
        shaft = 0.008 * (1.3 - cv.V)
        cv.mul(1 - 0.5 * np.exp(-((dist - shaft * 2.0) / 0.008) ** 2))
        mix(cv, np.clip(1.5 - dist / shaft, 0, 1) * (cv.V < 0.90) * 0.55, "#6C6B76", False)
        cv.hgt = np.maximum(cv.hgt, np.exp(-(dist / shaft / 1.4) ** 2) * 0.8)
        cv.mul(np.clip(0.42 + cv.V / 0.42, 0, 1))  # the shadow of the tier above
    return f


def lay_bramble(col, where="bottom", at=0.27, amp=0.045, period=0.62, amount=0.85, w=0.013, seed=4, dark=None):
    """An embroidered bramble along the hem or up the open edges: a wandering stem, thorns and small torn leaves."""
    def f(cv):
        r = random.Random(seed)
        c = P.rgb8(P.hexf(col)) + (int(255 * amount),)
        sh = P.rgb8(P.hexf(dark or BLACK_D)) + (150,)

        def lines():
            if where == "bottom":
                h = cv.half_at(at)
                n = int(2 * h / 0.02)
                yield [(-h + 2 * h * k / n, at + amp * math.sin(2 * math.pi * (2 * h * k / n) / period + 0.5 * math.sin(k * 0.05))) for k in range(n + 1)]
            else:
                for s in (-1, 1):
                    n = int((cv.H - at) / 0.02)
                    pts = []
                    for k in range(n + 1):
                        sv = at + (cv.H * 0.96 - at) * k / n
                        pts.append((s * (cv.half_at(sv) - 0.13 - amp * math.sin(2 * math.pi * sv / period)), sv))
                    yield pts

        def draw(d, off, fill, k_):
            for pts in lines():
                px = [cv.px(*q) for q in pts]
                px = [(x + off, y + off) for x, y in px]
                d.line(px, fill=fill, width=max(2, int(w * k_ * cv.ppu)))
                for i in range(4, len(px) - 4, 5):
                    (x0, y0), (x1, y1) = px[i - 1], px[i + 1]
                    ln = math.hypot(x1 - x0, y1 - y0) or 1
                    tx, ty = (x1 - x0) / ln, (y1 - y0) / ln
                    s = 1 if (i // 5) % 2 else -1
                    nx, ny = -ty * s, tx * s
                    q = 0.040 * cv.ppu * r.uniform(0.7, 1.2)
                    x, y = px[i]
                    d.polygon([(x - tx * q * .35, y - ty * q * .35), (x + tx * q * .35, y + ty * q * .35), (x + nx * q + tx * q * .5, y + ny * q + ty * q * .5)], fill=fill)
                    if (i // 5) % 4 == 2:  # a leaf
                        q = 0.075 * cv.ppu
                        a, b = (x + nx * q * 1.5 + tx * q * .7, y + ny * q * 1.5 + ty * q * .7), (x + nx * q * .8 - tx * q * .35, y + ny * q * .8 - ty * q * .35)
                        d.polygon([(x, y), b, a, (x + nx * q * .5 + tx * q * .75, y + ny * q * .5 + ty * q * .75)], fill=fill)
        o = max(1, int(0.008 * cv.ppu))
        st = r.getstate()
        cv.overlay(lambda d: draw(d, o, sh, 1.3), relief=0.0)
        r.setstate(st)
        cv.overlay(lambda d: draw(d, 0, c, 1.0), relief=0.8)
        n = noise(cv, 0.06, seed + 9)  # the thread is worn away here and there
        cv.mul(1 - 0.12 * np.clip(n, 0, 1))
    return f


def lay_trim(width, bottom=True, edges=True, top=False, wear=0.45, seed=5, offset=0.0):
    """The violet binding: a folded tape with a paler ridge and a stitch, rubbed grey and missing in places."""
    width = width * 2 / 3 if v3() else width

    def f(cv):
        d = np.full_like(cv.sv, 9.0)
        if bottom:
            d = np.minimum(d, cv.sv - offset)
        if top:
            d = np.minimum(d, cv.H - cv.sv - offset)
        if edges and not cv.closed:
            d = np.minimum(d, np.clip(cv.edge, 0, None) - offset)
        n, n2 = noise(cv, 0.10, seed), noise(cv, 0.025, seed + 1)
        m = ((d < width * (1 + 0.10 * n2)) & (d > -0.01)).astype(np.float32)
        m = m * np.clip(1.2 - np.clip(n - 0.55, 0, 1) * 3.0 * wear, 0, 1)
        mix(cv, m * 0.92, VIOLET, False)
        q = np.clip(d / width, 0, 1)
        cv.mul(1 + m * (0.42 * np.exp(-((q - 0.45) / 0.22) ** 2) - 0.20))
        cv.mul(1 - 0.45 * np.exp(-((d - width - 0.012) / 0.014) ** 2))
        mix(cv, m * np.clip(n2 * 1.6 - 0.5, 0, 1) * wear, VIOLET_L, False)
        run = np.where(cv.sv < width * 1.05, cv.su, cv.sv)
        s = (np.abs(d - width * 0.84) < 0.005) & (np.sin(run * 2 * math.pi / 0.045) > 0.2)
        mix(cv, s * m * 0.5, VIOLET_L, False)
        cv.hgt = np.maximum(cv.hgt, m * 0.5)
    return f


def lay_star8(su, sv, r, col, dark):
    """The old warlock's eight-rayed star, embroidered."""
    def f(cv):
        def draw(d, off, c, k_):
            x, y = cv.px(su, sv)
            for k in range(8):
                a = math.pi * k / 4 + math.pi / 2
                R = r * (1.0 if k % 2 == 0 else 0.62) * cv.ppu * k_
                t = r * 0.13 * cv.ppu * k_
                d.polygon([(x + math.cos(a) * R + off, y - math.sin(a) * R + off), (x - math.sin(a) * t + off, y - math.cos(a) * t + off),
                           (x + math.sin(a) * t + off, y + math.cos(a) * t + off)], fill=c)
            q = r * 0.26 * cv.ppu
            d.ellipse((x - q + off, y - q + off, x + q + off, y + q + off), fill=c)
        cv.overlay(lambda d: draw(d, 2, P.rgb8(P.hexf(dark)), 1.06), relief=0.0)
        cv.overlay(lambda d: draw(d, 0, P.rgb8(P.hexf(col)), 1.0), relief=0.9)

        def hole(d):
            x, y = cv.px(su, sv)
            q = r * 0.13 * cv.ppu
            d.ellipse((x - q, y - q, x + q, y + q), fill=P.rgb8(P.hexf(VIOLET_D)))
        cv.overlay(hole, relief=0.3)
    return f


RAVEN_HALF = [(0.0, 0.30), (0.05, 0.27), (0.07, 0.17), (0.17, 0.20), (0.33, 0.33), (0.52, 0.40), (0.70, 0.37), (0.90, 0.24), (0.76, 0.24),
              (0.84, 0.10), (0.68, 0.14), (0.72, -0.02), (0.57, 0.05), (0.57, -0.11), (0.44, -0.01), (0.41, -0.16), (0.31, -0.05), (0.25, -0.17),
              (0.17, -0.10), (0.11, -0.22), (0.15, -0.50), (0.07, -0.42), (0.0, -0.54)]


def lay_raven(frame, size, col, dark):
    """An embroidered raven, wings spread, on the cape's back: satin stitches slant from the spine, the thread worn through
    in places. frame = (su, sv, M): the best flat map of the grid round its middle (Q.grid_frame)."""
    def f(cv):
        su, sv, M = frame

        def px(x, y):
            x, y = x * size, y * size
            return cv.px(su + M[0] * x + M[1] * y, sv + M[2] * x + M[3] * y)
        m = Image.new("L", (cv.w, cv.h), 0)
        d = ImageDraw.Draw(m)
        for s_ in (-1, 1):
            d.polygon([px(s_ * x, y) for x, y in RAVEN_HALF], fill=255)
        d.polygon([px(*q) for q in ((-0.05, 0.27), (0.06, 0.29), (0.05, 0.40), (0.17, 0.43), (0.04, 0.50), (-0.06, 0.46))], fill=255)
        k = np.asarray(m, np.float32) / 255.0
        rim = np.clip(K.blur(k, 0.045 * cv.ppu) * 1.6, 0, 1)
        mix(cv, rim * 0.7, dark, False)
        n, n2 = noise(cv, 0.09, 21), noise(cv, 0.025, 22)
        q = np.sin((np.abs(cv.su - su) * 0.9 - cv.sv) * 2 * math.pi / 0.026)
        a = k * np.clip(1.05 - np.clip(n - 0.35, 0, 1) * 1.8 - np.clip(n2 - 0.6, 0, 1), 0, 1)
        mix(cv, a * (0.80 + 0.20 * q), col, False)
        cv.hgt = np.maximum(cv.hgt, a * (0.45 + 0.35 * q))

        def lines(d2):  # the quills between the wing feathers, a violet eye
            for s_ in (-1, 1):
                for (x0, y0), (x1, y1) in (((0.25, 0.20), (0.86, 0.22)), ((0.22, 0.14), (0.78, 0.09)), ((0.19, 0.08), (0.64, -0.01)), ((0.16, 0.02), (0.50, -0.09)), ((0.13, -0.02), (0.33, -0.13))):
                    d2.line([px(s_ * x0, y0), px(s_ * x1, y1)], fill=P.rgb8(P.hexf(dark)) + (220,), width=max(2, int(0.010 * cv.ppu)))
            x, y = px(0.015, 0.44)
            e = 0.018 * cv.ppu
            d2.ellipse((x - e, y - e, x + e, y + e), fill=P.rgb8(P.hexf(VIOLET_L)))
        cv.overlay(lines, relief=-0.3)
    return f


def lay_cord(turns=12, col=VIOLET_L):
    def f(cv):
        q = np.sin(2 * math.pi * (cv.U * 2 + cv.V * turns))
        cv.mul(0.92 + 0.20 * q)
        mix(cv, np.clip(q - 0.6, 0, 1) * 0.30, col, False)
        cv.hgt = 0.6 * q
    return f


def lay_tassel():
    def f(cv):
        cv.mul(np.where(cv.V > 0.36, 1 + 0.34 * np.sin(cv.U * 2 * math.pi * 14 + 2 * noise(cv, 0.05, 3)), 1 + 0.25 * np.sin(cv.V * 90)))
        cv.mul(1 - 0.55 * np.exp(-((cv.V - 0.33) / 0.05) ** 2))
        mix(cv, np.clip((cv.V - 0.75) / 0.25, 0, 1) * 0.45, VIOLET_L, False)
    return f


def lay_skull(cv):
    """Bone with two sockets, a crack and a darker horn beak (U 0 = the front, V from the crown to the beak's tip)."""
    n = noise(cv, 0.04, 5)
    mix(cv, np.clip(n * 0.8, 0, 1) * 0.45, BONE_D, False)
    mix(cv, np.clip((cv.V - 0.62) / 0.12, 0, 1) * 0.75, "#5E5348", False)
    cv.mul(1 - 0.35 * np.exp(-((cv.V - 0.60) / 0.02) ** 2))

    def draw(d):
        for u in (0.135, 0.865):
            x, y = u * cv.w, (1 - 0.42) * cv.h
            a, b = 0.062 * cv.w, 0.080 * cv.h
            d.ellipse((x - a, y - b, x + a, y + b), fill=(34, 27, 30))
        for u in (0.045, 0.955):
            x, y = u * cv.w, (1 - 0.68) * cv.h
            d.ellipse((x - 0.014 * cv.w, y - 0.035 * cv.h, x + 0.014 * cv.w, y + 0.035 * cv.h), fill=(38, 30, 28))
        pts = [(0.02, 0.12), (0.05, 0.20), (0.03, 0.26), (0.07, 0.31)]
        d.line([(u * cv.w, (1 - v) * cv.h) for u, v in pts], fill=(92, 78, 62), width=2)
    cv.overlay(draw, relief=-0.8)


def lay_candle(cv):
    mix(cv, np.clip((cv.V - 0.55) / 0.4, 0, 1) * 0.35, "#F0E3BC", False)
    mix(cv, np.clip((0.22 - cv.V) / 0.2, 0, 1) * (0.5 + 0.5 * noise(cv, 0.08, 4)) * 0.6, "#8D7A5C", False)
    mix(cv, np.clip((cv.V - 0.93) / 0.05, 0, 1) * 0.65, "#6A5542", False)
    cv.mul(1 + 0.08 * noise(cv, 0.10, 3))


def lay_rune_disc():
    def fn(d, x, y, r):
        d.ellipse((x - r * 0.95, y - r * 0.95, x + r * 0.95, y + r * 0.95), outline=P.rgb8(P.hexf(BONE_D)), width=max(1, int(r * 0.10)))
        P.rune(d, x, y, r * 0.55, P.rgb8(P.hexf(VIOLET_D)), 2)
    return U.cells(fn)


def styles():
    cap = U.lay_highlight_cap(0.88)
    M = plum()
    st = {}
    ash = dict(col=ASH, weave=0.05, slub=0.07, mottle=0.09, relief=0.5)
    st["trousers"] = dict(col="#3B3740", weave=0.07, weave_period=0.03, diag=True, mottle=0.09, density=0.8, layers=[
        U.lay_linen_folds(0.2, 0.09), U.lay_creases(8, 0.4, 21, 0.20), U.lay_sewn_seams((0.0,), 0.6, 1.15), cap])
    st["neckcloth"] = dict(ash, density=1.0, layers=[W.lay_wrap_folds(((0.30, 0.2), (0.62, 0.2)), ASH_D), U.lay_linen_folds(0.10, 0.12),
                                        Q.lay_grime("#5C5458", 0.35, 0.10, 5, 0.3), cap])
    st["sleeve_in"] = dict(ash, layers=[U.lay_linen_folds(0.10, 0.10), U.lay_creases(7, 0.5, 19, 0.16), cap])
    st["panel"] = dict(ash, col="#787178", weave=0.02, density=1.1, layers=[
        U.lay_linen_folds(0.20, 0.14), U.lay_creases(7, 0.4, 20, 0.16), Q.lay_edge(BLACK, 0.050, 0.9, stitch=ASH),
        lay_star8(0.0, 1.02, 0.155, BRASS, "#2B2326"), lay_star8(0.0, 0.62, 0.075, BRASS, "#2B2326"),
        lay_bramble("#54415F", "bottom", 0.24, 0.035, 0.40, 0.9, 0.012, 14, ASH_D), Q.lay_grime("#4A3F40", 0.55, 0.6, 53), U.lay_frayed(55, 0.07), cap])
    wool = dict(col=M, weave=0.060, weave_period=0.030, diag=True, slub=0.05, mottle=0.12, relief=0.5)
    dust = U.lay_ash_dust(0.16, 11, 0.3, PLUM_L)
    if main_override:
        def dust(cv):
            return None
    st["robe_torso"] = dict(wool, density=0.80, layers=[U.lay_linen_folds(0.34, 0.10), dust, U.lay_sewn_seams((-0.5, 0.5), 0.6, 1.25),
                                                        U.lay_creases(10, 0.35, 35, 0.2), cap])
    st["robe_wrap"] = dict(wool, density=1.05, layers=[
        U.lay_linen_folds(0.30, 0.12), dust, U.lay_creases(9, 0.4, 36, 0.2), U.lay_sewn_seams((0.20,), 0.6, 1.2),
        lay_trim(0.060, False, True, seed=8), cap])
    st["robe_skirt"] = dict(wool, fold_amount=0.42, ridge=0.95, density=1.0, layers=[
        U.lay_linen_folds(0.36, 0.09), dust, U.lay_sewn_seams((-0.70, -0.36, 0.36, 0.70), 0.62, 1.22), U.lay_creases(14, 0.5, 39, 0.20),
        U.lay_patch(1.35, 0.95, 0.24, 0.22, "#54505C", 41, 8.0, ASH), U.lay_patch(-1.75, 0.70, 0.20, 0.24, "#3A2E40", 43, -7.0, ASH),
        lay_bramble("#97809F", "bottom", 0.36, 0.050, 0.70, 0.62, 0.014, 6, PLUM_D),
        lay_trim(0.075, True, True, seed=9), W.lay_road_dust(0.55, 0.42, 45, MUD), U.lay_frayed(49, 0.05), cap])
    st["lining"] = dict(col="#2C2430", weave=0.03, slub=0.03, mottle=0.10, fold_amount=0.35, edge_light=0.0)
    st["sleeve"] = dict(wool, fold_amount=0.42, ridge=0.7, density=0.95, layers=[
        U.lay_linen_folds(0.26, 0.09), dust, U.lay_sewn_seams((0.0,), 0.6, 1.25), U.lay_creases(7, 0.4, 49, 0.18), cap])
    st["bell"] = dict(wool, fold_amount=0.42, ridge=0.9, layers=[
        U.lay_linen_folds(0.24, 0.09), dust, U.lay_creases(6, 0.5, 50, 0.18), lay_bramble("#97809F", "bottom", 0.17, 0.028, 0.46, 0.62, 0.012, 7, PLUM_D),
        lay_trim(0.058, True, False, seed=10), U.lay_frayed(51, 0.04), cap])
    st["bell_in"] = dict(col="#2C2430", weave=0.03, slub=0.03, mottle=0.10, fold_amount=0.35, edge_light=0.0)
    # thread
    st["cord"] = dict(col=VIOLET, weave=0.0, mottle=0.08, density=0.9, layers=[lay_cord(7)])
    st["cord_long"] = dict(col=VIOLET, weave=0.0, mottle=0.08, density=0.9, layers=[lay_cord(60)])
    st["string"] = dict(col="#A08E70", weave=0.0, mottle=0.12, density=0.8, layers=[lay_cord(20, "#C9B892")])
    st["tassel"] = dict(col=VIOLET, weave=0.0, mottle=0.08, density=1.3, layers=[lay_tassel()])
    st["bead"] = dict(col=VIOLET_D, weave=0.0, mottle=0.1, density=1.2)
    st["wick"] = dict(col="#2A2422", weave=0.0, mottle=0.2)
    # thorns, feathers, bone
    th = dict(col=THORN, weave=0.0, mottle=0.10, edge_light=0.0, relief=0.5)
    st["thorn_a"] = dict(th, density=1.5, layers=[lay_thorn(0.42, 61)])
    st["thorn_b"] = dict(th, density=1.5, layers=[lay_thorn(0.47, 67)])
    st["thorn_s"] = dict(th, density=1.5, layers=[lay_thorn(0.36, 71)])
    st["stem"] = dict(th, col="#322A2C", density=1.2, layers=[lay_bark()])
    fe = dict(col=RAVEN, weave=0.0, mottle=0.0, edge_light=0.0, density=2.0)
    for k, s in enumerate("abc"):
        st["fe_" + s] = dict(fe, layers=[lay_feather(21 + k, 0.66 + 0.08 * k, 5)])
    st["fe_s"] = dict(fe, layers=[lay_feather(31, 0.62, 2)])
    st["cap"] = dict(kind="leather", col="#232127", density=0.5, layers=[U.lay_scuffs(0.2, 72)])
    st["skull"] = dict(col=BONE, weave=0.0, mottle=0.10, density=2.4, layers=[lay_skull])
    st["bone"] = dict(col=BONE, weave=0.0, mottle=0.14, density=1.5, layers=[
        lambda cv: mix(cv, np.clip(np.abs(cv.V - 0.5) * 2 - 0.55, 0, 1) * 0.8, BONE_D, False),
        lambda cv: mix(cv, np.clip(noise(cv, 0.02, 4), 0, 1) * 0.4, BONE_D, False)])
    st["rune_disc"] = dict(col=BONE, weave=0.0, mottle=0.14, density=1.8, layers=[lay_rune_disc()])
    st["candle"] = dict(col="#D9C9A0", weave=0.0, mottle=0.05, density=1.2, layers=[lay_candle])
    st["drip"] = dict(col="#E6D9B4", weave=0.0, mottle=0.05)
    # leather, metal
    lea = dict(kind="leather", col=LEATHER)
    st["strap"] = dict(lea, density=0.9, layers=[U.lay_scuffs(0.18, 31, LEATHER_L), Q.lay_stitches()])
    st["belt"] = dict(lea, density=1.0, layers=[U.lay_scuffs(0.24, 33, LEATHER_L), Q.lay_stitches("#9A8A70", 0.030), U.lay_creases(12, 0.3, 34, 0.14)])
    st["pouch"] = dict(kind="leather", col="#5C4434", density=1.1, layers=[U.lay_scuffs(0.24, 35, LEATHER_L), U.lay_creases(8, 0.6, 36, 0.2)])
    st["brass"] = dict(kind="brass", col=BRASS, patina=0.35)
    st["stone"] = dict(col=VIOLET_D, weave=0.0, mottle=0.1, density=1.4, layers=[
        lambda cv: mix(cv, np.exp(-(((cv.U - 0.3) / 0.12) ** 2 + ((cv.V - 0.7) / 0.2) ** 2)) * 0.8, VIOLET_L, False)])
    st["boot"] = dict(kind="leather", col="#3A2D28", layers=[U.lay_scuffs(0.26, 65, LEATHER_L), W.lay_road_dust(0.45, 0.5, 81, MUD)])
    st["boot_shaft"] = dict(kind="leather", col="#3E302A", density=0.6, layers=[U.lay_scuffs(0.24, 67, LEATHER_L)])
    st["boot_cuff"] = dict(kind="leather", col="#4E3A2F", layers=[U.lay_scuffs(0.16, 70, LEATHER_L), Q.lay_stitches("#9A8A70", 0.03)])
    st["wrap"] = dict(ash, col="#6E666C", layers=[U.lay_linen_folds(0.09, 0.14), Q.lay_grime(MUD, 0.5, 0.3, 71), cap])
    st["glove"] = dict(kind="leather", col="#3A2F33", density=1.0, layers=[U.lay_scuffs(0.24, 45, "#7A6A6C"), U.lay_creases(8, 0.6, 46, 0.18),
                                                                          Q.lay_stitches("#8A7C80", 0.025, top=False)])
    # the black cloth
    blk = dict(col=BLACK, weave=0.08, weave_period=0.03, diag=True, slub=0.05, mottle=0.14, relief=0.5)
    st["cape"] = dict(blk, fold_amount=0.62, ridge=1.35, density=1.05, layers=[
        U.lay_linen_folds(0.28, 0.07), U.lay_creases(12, 0.4, 51, 0.16), U.lay_sewn_seams((-0.42, 0.42), 0.62, 1.25), fade(53, 0.38), lay_homespun(7, 0.17),
        lay_yoke(0.50), U.lay_patch(-0.72, 1.78, 0.24, 0.20, "#45404E", 67, -8.0, ASH), U.lay_patch(0.62, 0.78, 0.26, 0.24, "#3E3A48", 61, 9.0, ASH),
        lay_bramble("#8D829A", "bottom", 0.30, 0.055, 0.66, 0.85, 0.016, 5), lay_bramble("#8D829A", "edges", 0.40, 0.035, 0.52, 0.70, 0.013, 15),
        lay_raven(CAPE_MARK, 0.68, "#918B9C", BLACK_D), lay_trim(0.085, seed=11), U.lay_frayed(59, 0.05), cap])
    st["cape_lining"] = dict(col="#3B2C46", weave=0.05, slub=0.03, mottle=0.1, fold_amount=0.4, edge_light=0.0)
    for k, s in enumerate("ab"):
        st["rag_" + s] = dict(blk, density=0.9, layers=[U.lay_linen_folds(0.12, 0.16), fade(63 + k, 0.35), W.lay_edge_wear("#6C6A76", 0.030, 0.8, 64 + k),
                                                        U.lay_frayed(65 + k, 0.10), W.lay_road_dust(0.3, 0.25, 66 + k, MUD), cap])
    for v in st.values():
        v.setdefault("layers", [])
    return st


def lay_yoke(depth):
    """The yoke across the shoulders: a sewn seam, small pleats let out under it."""
    def f(cv):
        y = cv.H - depth + 0.07 * np.cos(np.clip(cv.su / 0.9, -1.5, 1.5) * math.pi / 2)
        d = cv.sv - y
        cv.mul(1 - 0.45 * np.exp(-(d / 0.012) ** 2) + 0.16 * np.exp(-((d - 0.026) / 0.014) ** 2))
        mix(cv, ((np.abs(d - 0.045) < 0.005) & (np.sin(cv.su * 2 * math.pi / 0.05) > 0)) * 0.7, "#8A8094", False)
        pl = np.exp(-(((cv.su * 5.5 + 0.12 * np.sin(cv.su * 9)) % 1.0 - 0.5) / 0.13) ** 2) * np.clip(1 + d / 0.42, 0, 1) * (d < 0)
        cv.mul(1 - 0.30 * pl)
        cv.hgt = cv.hgt - 0.4 * pl
    return f


def lay_homespun(seed=7, amount=0.16):
    """Thick and thin threads across and along."""
    def f(cv):
        r = np.random.default_rng(seed)
        a = np.interp(cv.sv, np.linspace(0, cv.H, max(8, int(cv.H / 0.018))), r.uniform(-1, 1, max(8, int(cv.H / 0.018))))
        b = np.interp(cv.su, np.linspace(-cv.W / 2, cv.W / 2, max(8, int(cv.W / 0.022))), r.uniform(-1, 1, max(8, int(cv.W / 0.022))))
        cv.mul(1 + amount * (0.6 * a + 0.4 * b) * (0.7 + 0.6 * noise(cv, 0.15, seed + 1)))
        cv.hgt = cv.hgt + 0.15 * a + 0.10 * b
    return f


def fade(seed=5, amount=0.42):
    """Sun-faded black: the ridges of the folds bleached to a cool grey."""
    def f(cv):
        lum = cv.img.mean(axis=2)
        r = lum / max(1e-3, float(lum.mean()))
        n = noise(cv, 0.4, seed) * 0.5 + noise(cv, 0.1, seed + 1) * 0.3
        mix(cv, np.clip((r - 1.0) * 2.2 + 0.25 * n, 0, 1) * amount, BLACK_L, False)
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
    fit("panel", leg, radial, 0.24, 0.004)
    sk = al["robe_skirt"]  # its lining (0.024 inside) has to clear the legs too
    sk.rows = [[q - radial(q) * 0.034 for q in row] for row in sk.rows]
    fit("robe_skirt", leg, radial, 0.24, 0.004)
    sk.rows = [[q + radial(q) * 0.034 for q in row] for row in sk.rows]
    if v3():  # and the trousers and boots, in both halves of the stride
        legs_ = [p for p in base if p.name.startswith("trousers_")] + [p for p in boots_gloves(body) if p.name.startswith(("boot_shaft", "wrap_"))]
        fr_ = K.pose_frames(body, (), ("rest", "walk", "run", "run2"))
        print("  skirt, panel off the legs:", Q.clear_legs(sk, legs_, fr_, reach=0.26), Q.clear_legs(al["panel"], legs_, fr_, margin=0.030))
        al["panel"].measure()
    sk.measure()
    cp = cape()
    if v3():
        cp[0].lining_to = 7  # the shoulders' lining lies on the robe
    fr = K.pose_frames(body, (), ("rest", "walk", "run", "run2"))
    for sd, sx in (("Left", 1.0), ("Right", -1.0)):
        print("  cape off the sleeve:", Q.clear_sleeve(cp[0], al["sleeve_" + sd], fr, sx, cape_w))
    cp[0].measure()
    CAPE_MARK[:] = Q.grid_frame(cp[0], cape_pt(92, 0.72), 0.55)
    pcs = base + rb + thorns() + mantle() + cp + cape_tassels(cp[0]) + belt(sk) + boots_gloves(body)
    for p in pcs:
        p.measure()
        if p.double and callable(p.weights) and not p.double.get("rim_only"):
            p.weights = Q.shell_weights(p)
    return pcs


def head_room(body, pcs):
    """The nearest a thorn or a feather comes to a head of 1.2 (hats, hair), and how far back they reach."""
    head = body.parts["Head"]
    vs = [head.matrix_world @ v.co for v in head.data.vertices]
    c = Vector((0, 0, sum(v.z for v in vs) / len(vs)))
    bvh = BVHTree.FromPolygons([c + (v - c) * 1.2 for v in vs], [tuple(p.vertices) for p in head.data.polygons])
    low, back, inside = (9.0, ""), (0.0, ""), []
    for p in pcs:
        if p.layer not in ("L3_Ciernie", "L4_Piora") or p.kind != "grid":
            continue
        for q in [q for row in p.rows for q in row] + [q for q in p.caps if q is not None]:
            h, n, _, d = bvh.find_nearest(q)
            if (q - h).dot(n) < 0 and q.z > 1.98:
                inside.append(p.name)
            low = min(low, (round(d, 3), p.name))
            back = max(back, (round(q.y, 3), p.name))
    print("  HEAD 1.2: nearest", low, "furthest back", back, "inside", sorted(set(inside)))
    return {"do_glowy_1_2": low[0], "najdalej_w_tyl_y": back[0], "w_glowie_1_2": len(set(inside))}


TITLES = {"v1a": "Czarnoksieznik v1a - wieniec cierni po obu stronach glowy, krucze piora splywaja na lewe ramie",
          "v1b": "Czarnoksieznik v1b - krzak glogu zza lewego barku, piora uniesione w wachlarz, peleryna do lydek",
          "v3": "Czarnoksieznik v3 - jak v2: ciernie na karku, ostre piora, wezsza lamowka, szata odsunieta od nog",
          "v2": "Czarnoksieznik v2 - kolnierz z krzywych cierni, kruczy naramiennik, poszarpana pelerynka z chwostami"}
LAYER_NAMES = {
    "L1_Spodnia": "popielata chusta, waskie rekawy, spodnie, haftowany pas z przodu z osmioramienna gwiazda",
    "L2_Szata": "sliwkowa szata: zakladany przod z fioletowa lamowka, poszarpany dol, rozszerzane rekawy",
    "L3_Ciernie": "kolnierz z trzech splecionych galezi z cierniami, owiniety fioletowym sznurem (sztywny)",
    "L4_Piora": "naramiennik z kruczych pior na lewym barku, pasek, kruczy czerep z kosci, naszyjnik z pazurow",
    "L5_Peleryna": "czarna pelerynka z haftem galazki ciernia, trzy chwosty (kosci Cape1, Cape2)",
    "L6_Pas": "pas z fioletowym sznurem, swieca, talizmany z kosci, chwosty, mieszek, czarne strzepy na biodrach",
    "L7_Buty": "buty z owijkami, rekawice bez palcow, pierscienie, bransoleta z ciernia"}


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
    "zhand": ("rest", -80, 0.1, 1.6, 0.1),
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
    """(albedo, height, dye mask): the mask from painting again with two greys as the plum: where only the plum moved,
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


BIG = ("robe_torso", "robe_wrap", "robe_skirt", "sleeve_L", "sleeve_R", "bell_", "cape", "panel", "trousers_", "neckcloth", "belt", "pouch", "candle", "tal_",
       "fe", "pin_", "stem_", "thorn_", "strap", "skull", "tooth", "glove_", "boot_shaft", "wrap_", "rag_", "cap")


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
        return x in ({"sleeve", "bell"}, {"sleeve", "robe"}, {"fe", "pin"}, {"fe", "cap"}, {"pin", "cap"}, {"stem", "thorn"}, {"strap", "cap"}, {"skull", "strap"},
                     {"rag", "belt"}, {"sleeve", "cap"}, {"strap", "fe"}, {"belt", "candle"}, {"belt", "pouch"}, {"belt", "tal"}, {"boot", "wrap"}, {"trousers", "boot"},
                     {"stem", "neckcloth"}, {"cape", "neckcloth"}, {"stem", "cape"}, {"thorn", "cape"}, {"cap", "robe"}, {"tooth", "robe"})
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
                        k = f"{pose}:{fam(a) if fam(a) in ('fe', 'pin', 'thorn', 'rag') else a}x{fam(b) if fam(b) in ('fe', 'pin', 'thorn', 'rag') else b}"
                        out[k] = out.get(k, 0) + n
    K.set_pose(body, "rest")
    print("  LAYERS", sum(out.values()), dict(sorted(out.items(), key=lambda kv: -kv[1])[:40]))
    return out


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
    room = head_room(body, pcs)
    K.CFG.update({"bg": PLUM_D, "shadow_prefixes": ("thorn_", "fe0", "fe1", "pin_", "skull", "tooth", "buckle", "knot", "candle", "tal_"), "shadow_rims": (),
                  "receivers": ("L2_Szata", "L5_Peleryna", "L6_Pas"),
                  "title_roblox": f"Czarnoksieznik {variant} - tylko mapy Roblox (kolor, normal, MR)"})
    sty = styles()
    for p in pcs:
        p.dens = sty[p.style].get("density", 1.0)
        if p.kind == "grid" and p.uvmode == "norm" and p.H > 4 * p.W and p.slot not in ("feather", "thorn"):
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
    atlas_img = K.to_image("cz_albedo", albedo)
    ao_img = bpy.data.images.new("cz_ao", ATLAS, ATLAS, alpha=False, float_buffer=False)
    ao_img.colorspace_settings.name = "Non-Color"
    layers = {}
    for p in pcs:
        layers.setdefault(p.layer, []).append(p)
    nrm_img = bpy.data.images.load(save(K.normal_map(height), "normal.png"))
    nrm_img.colorspace_settings.name = "Non-Color"
    em_img = bpy.data.images.new("cz_em", 8, 8, alpha=False)
    mr_img = bpy.data.images.new("cz_mr", K.PROP_SIZE, K.PROP_SIZE, alpha=False)
    mats = K.make_layer_materials(sorted(layers), atlas_img, mr_img, em_img, ao_img, nrm_img)
    objs, tris = [], {}
    for lname in sorted(layers):
        mats[lname].name = "Czarnoksieznik_" + lname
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
    bpy.ops.export_scene.gltf(filepath=os.path.join(out, f"{variant}_czarnoksieznik.glb"), export_format="GLB", use_selection=True,
                              export_animations=False)
    rects = {r_ for p in pcs for r_ in (p.rect, p.rect_in if p.double else None) if r_ is not None}
    result = {"tris": tris, "total": total, "density": density, "clip": clip, "cuts": cuts, "widths": K.silhouette_widths(objs), "room": room,
              "trunk": U.trunk_widths(objs), "use": round(sum(r_[2] * r_[3] for r_ in rects) / float(ATLAS * ATLAS), 3),
              "feathers": sum(p.slot == "feather" for p in pcs), "thorns": sum(p.layer == "L3_Ciernie" and p.style.startswith("thorn") for p in pcs)}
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
        "rzecz": "postac.czarnoksieznik", "wersja": variant, "cialo": "postac.cialo_b v3",
        "trojkaty_warstwy": r["tris"], "trojkaty_razem": r["total"], "limity": {"stroj": 12000, "cel": "9000-11000", "warstwa": 4000},
        "w_limicie": r["total"] <= 12000 and max(r["tris"].values()) <= 4000,
        "warstwy": LAYER_NAMES,
        "materialy": {"sliwkowa welna (barwiona)": PLUM, "czarne sukno": BLACK, "popielaty len": ASH, "fiolet (lamowka, chwosty)": VIOLET, "ciernie": THORN,
                      "krucze piora": RAVEN, "kosc": BONE, "skora": LEATHER, "stary mosiadz": BRASS, "wosk": "#D9C9A0"},
        "akcesoria": ["kruczy czerep", "naszyjnik z pazurow", "swieca przy pasie", "4 talizmany na sznurkach", "2 chwosty przy pasie", "3 chwosty peleryny",
                      "mieszek", "rekawice bez palcow", "2 pierscienie z kamieniem", "bransoleta z ciernia", "czarne strzepy na biodrach"],
        "piora": r["feathers"], "ciernie": r["thorns"], "miejsce_na_glowe": r["room"],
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
