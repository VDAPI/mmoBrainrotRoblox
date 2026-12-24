"""Outfit "Gwiezdna suknia" (postac.gwiezdna_suknia): a riding gown of the night, a skin for every class (the old
outfit_lc_rose_starry) on body B v3 (tools/postac/cialo_b.py).

Signature (read from the player's camera, behind and above): a long train that falls in deep folds from the waist, its
embroidered stars few at the waist and crowding into a pale drift at the hem; both its front edges are turned back and
show the violet lining. Unlike the Astrologer (a chart of constellations on a cape) and the Star Mage (a hat, a braid of
lozenges) there is no line, no pattern: only stars of all sizes, thicker and thicker to the ground.

Layers (one 1024 atlas, everything layered clothing):
  L1_Spodnie    trousers, seat
  L2_Stanik     the night-blue bodice closed to the throat, the cream front with gold buttons, puffed shoulders, sleeves
  L3_Spodnica   two skirt panels (one a leg) open in front, the cream-gold panel between them
  L4_Tren       the train with its turned-back edges, a few gold stars sewn on (bones Cape1..Cape3)
  L5_Gorset     the laced corset, its bow, the belt of star links, the fan, the needlewoman's chatelaine, the shoulder star
  L6_Buty       boots, long gloves with buttons, a bracelet

The train is long, but never on the ground: its lowest point stands 0.1 over the soles, on a step down it lies over the
stairs, in the saddle over the horse's rump (the bones' angles in CAPE_SWING, the board vN_tren.png).

Versions:
  v1a  the sweeping train: a symmetrical fan, both edges turned back
  v1b  the pinned train: gathered up on the right hip with a star, one diagonal cascade of violet, a shorter hem
  v2   the chosen one developed
  v3   the bow lies on the train, the train's front corners round and closer to the skirt, a longer pleated
       cream panel, a violet lining light enough to read in the shade, bluer night cloth, a lighter corset
  v4   a gathered ruff of warm lawn with a lace edge, sleeves that cover the arm's inner side in the run, a train
       flat to the knees (room for the staff on the back), great stars and a pale hem on the front panels too, wider and
       lighter turned-back edges, worn hems and two darns
  v5   a night sky to the very hem: the cloth stays dark, only the stars crowd; darker turned-back edges with a
       woven pattern, a seam and a broken outline; warm sleeves creased across; closed knees in the run; the great stars
       smaller, in satin stitch, without a black shadow
  v6   the apron lies on the thighs in the saddle and sinks between them, and stands off the knee in the stride; the
       train and the skirt laid out upright in the atlas, so the stars at the sides are stars in the run too; nine great
       stars in clear dark cloth at the hem, a third fewer specks; an even ruff with light folds
  v7   (default) the apron's weights are found by laying it on the legs (drape): in the saddle it falls between the thighs in
       two soft folds; the middle of its hem 0.13 lower; the train's hem one arc, lower in the middle; its stars fitted
       to the cloth under their whole rim, so the outer ones are no longer drawn out

The dye mask (vN_maska.png, white = dyed) is the night-blue cloth.

CLI: /tmp/bpyenv/bin/python -I tools/postac/stroje/gwiezdna_suknia.py --templates DIR --out DIR --variant v2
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
from mathutils.bvhtree import BVHTree  # noqa: E402

import numpy as np  # noqa: E402

from PIL import Image, ImageDraw  # noqa: E402

import cialo_b  # noqa: E402
import gwiezdna_suknia_kit as Q  # noqa: E402
import lclib  # noqa: E402
import uczen_akademii as U  # noqa: E402
import wedrowiec as W  # noqa: E402
import zelazny_lord_kit as ZK  # noqa: E402
import gwiezdna_suknia_haft as N  # noqa: E402
from gwiezdna_suknia_kit import mix, noise, strip, stud, tube  # noqa: E402
from uczen_akademii import G, K, P, Piece, X, Y, Z, interp, lerp, ss, torso_w  # noqa: E402

ATLAS = K.ATLAS
VARIANT = "v7"

# --- palette: night blue, cream and old gold, violet for the lining; plum-black corset, grey-lilac trousers --------
NIGHT, NIGHT_D, NIGHT_L = "#2A2E59", "#171826", "#6C7090"
CORSET, CORSET_L = "#43325A", "#806E9A"
TURNED = "#5E4F78"  # the turned-back edges: a tone lighter than the ribbons
VIOLET, VIOLET_D, VIOLET_L = "#594A6E", "#352B45", "#8579A0"
CREAM, CREAM_D = "#C6C9CC", "#8C8574"
LAWN, LAWN_D = "#C8BB9E", "#746B5F"
GOLD, GOLD_D, GOLD_L = "#A8854B", "#5B4526", "#D0B071"
TROUSER = "#4A4658"
BOOT, BOOT_TOP = "#3A2F35", "#5E4A4C"
KID = "#6A5A72"
MUD = "#6E6660"
SKIRT_LINING = "#7C6B99"
DUSK = "#3B3568"  # what the night fades to at the hem: more violet, hardly lighter
main_override = None

for _s, _q in (("linen", (0.93, 0.0, 0.0, 0.0)), ("silk", (0.62, 0.0, 0.0, 0.0)), ("leather", (0.55, 0.0, 0.0, 0.0))):
    if _s not in K.SLOTS:
        K.SLOTS.append(_s)
    K.SLOT_PROPS[_s] = _q

CAPE_CHAIN = [("Cape1", Vector((0.0, 0.45, 0.40)), Vector((0.0, 0.80, -0.45))),
              ("Cape2", Vector((0.0, 0.80, -0.45)), Vector((0.0, 1.20, -1.25))),
              ("Cape3", Vector((0.0, 1.20, -1.25)), Vector((0.0, 1.85, -2.00)))]
CAPE_SWING = {"rest": (0.0, 0.0, 0.0), "walk": (17.0, 4.0, -8.0), "run": (37.0, 11.0, -20.0), "sit": (36.0, 28.0, -60.0),
              "up": (6.0, 0.0, 0.0), "down": (41.0, 38.0, -12.0)}


def main_col():
    return main_override or NIGHT


def pal():
    return {"main": main_col(), "main_d": NIGHT_D, "main_l": NIGHT_L, "thread": CREAM, "acc": VIOLET, "acc_d": VIOLET_D, "acc_l": VIOLET_L}


U.pal = W.pal = pal  # the shared painter layers take this outfit's colours


def is_b():
    return VARIANT == "v1b"


# ---------------------------------------------------------------------------------------------------------------
# frames: the torso, a point of it over (x, z), mirroring

TP = [(0.30, 0.748, 0.486, 0.000, 2.40), (0.50, 0.716, 0.468, 0.000, 2.40), (0.72, 0.722, 0.464, 0.000, 2.40),
      (0.95, 0.796, 0.480, -0.010, 2.40), (1.18, 0.876, 0.492, -0.018, 2.45), (1.36, 0.910, 0.488, -0.015, 2.45),
      (1.52, 0.894, 0.464, -0.010, 2.45), (1.66, 0.802, 0.420, 0.000, 2.40), (1.76, 0.652, 0.368, 0.010, 2.30),
      (1.85, 0.500, 0.336, 0.010, 2.10)]


def tp(z):
    zs = [q[0] for q in TP]
    return tuple(interp(z, zs, [q[k] for q in TP]) for k in (1, 2, 3, 4))


def on_torso(t, z, out=0.0):
    a, b, cy, n = tp(z)
    x, y = G.se(math.radians(t), a + out, b + out, n)
    return Vector((x, y + cy, z))


def half_angle(x, z):
    """The ring parameter (degrees from the middle) of the point at |x| on the torso's ring at z."""
    a, _, _, n = tp(z)
    return math.degrees(math.asin(min(1.0, abs(x) / a) ** (n / 2)))


def on_front(x, z, out=0.0):
    return on_torso(-90 + math.copysign(half_angle(x, z), x), z, out)


FLIP = {"Left": "Right", "Right": "Left"}


def swap(b):
    for s in FLIP:
        if b.startswith(s):
            return FLIP[s] + b[len(s):]
    return b


def mirror(p):
    """The right side's twin of a left piece: x flipped, the bones swapped, the same place in the atlas."""
    def f(q):
        return Vector((-q.x, q.y, q.z))
    wt = p.weights
    w2 = (lambda q: {swap(b): v for b, v in wt(f(q)).items()}) if callable(wt) else swap(wt)
    p.share = p.share or p.name.replace("_Left", "")
    kw = dict(double=p.double, caps=tuple(f(c) if c is not None else None for c in p.caps), uvmode=p.uvmode, fold=p.fold, share=p.share,
              inside=f(p.inside) if p.inside is not None else None, closed=p.closed)
    nm = p.name.replace("_Left", "_Right")
    if p.kind == "grid":
        return Piece(nm, p.layer, p.slot, p.style, w2, rows=[[f(q) for q in r] for r in p.rows], **kw)
    return Piece(nm, p.layer, p.slot, p.style, w2, verts=[f(q) for q in p.verts], faces=p.faces, **kw)


# ---------------------------------------------------------------------------------------------------------------
# L1 trousers


def legs():
    L = "L1_Spodnie"
    pcs = [p for p in U.shirt() if p.name.startswith("trousers_")]
    for p in pcs:
        p.layer, p.style, p.share = L, "trousers", "trousers"
        sx = 1.0 if p.name.endswith("Left") else -1.0
        # they end in the boots' tops; close rings over the knee, so the bent leg of the run stays under the cloth
        prof = ((-1.36, 0.304), (-1.20, 0.330), (-1.08, 0.338), (-0.96, 0.332), (-0.82, 0.322), (-0.52, 0.322), (-0.32, 0.330), (-0.10, 0.285))
        p.rows = [G.ring(Vector((sx * 0.335, 0.0, z)), q, q, 2.15, 14) for z, q in prof]
        for row in p.rows:  # between the knees it stays close: a full leg came through the cream panel in the stride
            for q in row:
                if sx * q.x < 0.335:
                    q.x = sx * 0.335 + (q.x - sx * 0.335) * (1 - 0.06 * ss(-0.50, -0.80, q.z) * ss(0.10, -0.06, q.y))
        p.measure()
    rows = [G.ring(Vector((0, 0, z)), a, b, 2.4, 16) for z, a, b in
            ((-0.42, 0.540, 0.260), (-0.27, 0.640, 0.338), (-0.08, 0.674, 0.394), (0.12, 0.674, 0.400), (0.42, 0.660, 0.398))]
    for row, k in ((rows[0], 0.45), (rows[1], 0.15), (rows[2], 0.0)):  # the crotch: drawn in between the thighs (more, and it showed skin in the saddle)
        for q in row:
            q.y *= 1 - k * math.exp(-(q.x / 0.17) ** 2)
    pcs.append(Piece("trousers_seat", L, "linen", "trousers_seat", U.w_trunk, rows=rows, closed=True))
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# L2 the bodice


def front_half(z):
    """Half the width of the cream front: wide on the chest, a point at the waist."""
    return interp(z, [0.28, 0.60, 0.95, 1.30, 1.58, 1.76, 1.86], [0.115, 0.125, 0.180, 0.260, 0.300, 0.310, 0.300])


RUFF = ((1.845, 0.560, 0.74, 0.0, 0.0), (1.890, 0.585, 0.76, 0.024, 0.006), (1.938, 0.610, 0.78, 0.040, 0.014), (1.985, 0.630, 0.78, 0.046, 0.022))
RUFF_FRONT = (0.0, 0.03, 0.06, 0.09)  # wider and taller under the chin, where no hair falls


def ruff_rows(n=12):
    """The gathered ruff: n folds of four points each. At the sides and behind it stays close, inside the long hair."""
    rows, F = [], []
    for (z, a, k, am, dz), wide in zip(RUFF, RUFF_FRONT):
        row, f2 = [], []
        for i in range(4 * n):
            t = 2 * math.pi * (i + 0.10 * math.sin(i * 0.9)) / (4 * n) - math.pi / 2
            fr = ss(0.45, 0.85, -math.sin(t))
            f = math.cos(math.pi * i / 2) * (1 + 0.08 * math.sin(3 * t + 1))
            m = am * (1 + 0.45 * fr)
            x, y = G.se(t, a + wide * 0.6 * fr + m * f, a * k + wide * fr + m * f, 2.1)
            row.append(Vector((x, y + 0.01, z + wide * 0.45 * fr + dz * (1 + 0.4 * fr) * math.cos(math.pi * i / 2 + 0.8))))
            f2.append(f if am else 0.0)
        rows.append(row)
        F.append(f2)
    return rows, F


def bodice():
    L, pcs = "L2_Stanik", []
    rows = [G.ring(Vector((0, cy, z)), a, b, n, 22) for z, a, b, cy, n in TP]
    pcs.append(Piece("bodice", L, "linen", "bodice", torso_w, rows=rows, closed=True, inside=Vector((0, 0, 1.0))))
    # the cream front, from the throat to the waist: its edge corded with gold, buttons down the middle
    rows = []
    for z in (0.34, 0.62, 0.90, 1.14, 1.36, 1.56, 1.72, 1.84):
        h = front_half(z)
        rows.append([on_front(h * e, z, 0.030 - 0.018 * abs(e) ** 3) for e in (-1.0, -0.55, 0.0, 0.55, 1.0)])
    pcs.append(Piece("front", L, "silk", "front", torso_w, rows=rows, closed=False, inside=Vector((0, 0.2, 1.1)),
                     double={"thick": 0.024, "rim_only": True, "style": "front"}))
    for k, z in enumerate((1.33, 1.46, 1.59, 1.72)):
        c = on_front(0.0, z, 0.034)
        pcs.append(stud(c, Vector((0, -1, 0.1)), 0.036, f"front_button_{k}", L, "UpperTorso", "gold", "metal", 6, "button"))
    # the standing collar and the little gathered frill over it
    C, rows = 20, []
    for z, a, b in ((1.72, 0.690, 0.392), (1.80, 0.585, 0.372), (1.885, 0.520, 0.372), (1.925, 0.505, 0.372)):
        rows.append(G.ring(Vector((0, 0.01, z)), a, b, 2.1, C))
    pcs.append(Piece("collar", L, "linen", "collar", "UpperTorso", rows=rows, closed=True, inside=Vector((0, 0, 1.8))))
    rows, F = ruff_rows()
    pcs.append(Piece("frill", L, "linen", "lace", "UpperTorso", rows=rows, closed=True, fold=F, uvmode="norm", inside=Vector((0, 0, 1.93)),
                     double={"thick": 0.012, "style": "lace_in", "slot": "linen", "density": 0.9}))
    # tight lawn sleeves, creased over the elbow
    sp = [(0.10, 0.205), (0.24, 0.212), (0.42, 0.224), (0.54, 0.246), (0.61, 0.234), (0.74, 0.258), (0.81, 0.243), (0.92, 0.266), (1.02, 0.254), (1.12, 0.262)]
    amps = [0.0, 0.006, 0.008, 0.010, 0.006, 0.010, 0.006, 0.008, 0.004, 0.0]  # pushed up: it breaks across the arm
    c = [U.sleeve_centre(1.0, z) for z, _ in sp]
    rows = [G.ring(cc, min(q, 0.240 + 0.03 * ss(0.8, 1.05, z)), q, 2.1, 13) for cc, (z, q) in zip(c, sp)]
    rows, F = U.fold_rows(rows, c, amps, 5, phase=1.0)
    for row in rows:  # flat where it lies against the corset
        for q in row:
            q.x = max(q.x, interp(q.z, [0.3, 0.75, 1.0], [0.765, 0.760, 0.740]))
    p = Piece("sleeve_Left", L, "linen", "sleeve", K.w_arm("Left"), rows=rows, closed=True, fold=F)
    pcs += [p, mirror(p)]
    # the puffs: gathered into the armhole and into a band, violet silk between the panes
    C, rows, F = 20, [], []
    prof = ((1.055, 1.232, 0.712, 0.278, 0.0), (1.085, 1.285, 0.700, 0.330, 0.6), (1.165, 1.365, 0.700, 0.385, 1.0), (1.300, 1.392, 0.705, 0.405, 1.0),
            (1.440, 1.360, 0.715, 0.395, 1.0), (1.570, 1.270, 0.705, 0.350, 0.8), (1.665, 1.130, 0.690, 0.275, 0.5), (1.725, 0.985, 0.685, 0.180, 0.2))
    for z, xo, xi, b, k in prof:
        row, f2 = [], []
        for i in range(C):
            t = 2 * math.pi * i / C + math.pi / C
            f = math.cos(10 * t)
            r_ = 1 + 0.055 * k * f
            x, y = G.se(t, (xo - xi) / 2 * r_, b * r_, 2.05)
            row.append(Vector(((xo + xi) / 2 + x, y, z - 0.05 * k * ss(0.2, 1.0, math.cos(t)) * (z < 1.4))))
            f2.append(f * k)
        rows.append(row)
        F.append(f2)
    p = Piece("puff_Left", L, "linen", "puff", K.w_arm("Left"), rows=rows, closed=True, fold=F, caps=(None, Vector((0.80, 0, 1.745))),
              inside=Vector((1.02, 0, 1.36)))
    pcs += [p, mirror(p)]
    rows = [G.ring(Vector((0.970, 0, z)), 0.262 + d, 0.282 + d, 2.1, 14) for z, d in ((1.00, 0.0), (1.01, 0.022), (1.075, 0.024), (1.09, 0.0))]
    p = Piece("band_Left", L, "linen", "band", K.w_arm("Left"), rows=rows, closed=True, inside=Vector((0.970, 0, 1.05)))
    pcs += [p, mirror(p)]
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# L3 the skirt: a panel for each leg, the cream panel between them

SZ = [-1.86, -1.60, -1.30, -0.96, -0.60, -0.26, 0.06, 0.32, 0.50]
SA = [1.215, 1.165, 1.095, 1.010, 0.930, 0.858, 0.794, 0.752, 0.716]
SB = [0.840, 0.808, 0.762, 0.706, 0.646, 0.586, 0.528, 0.490, 0.468]
SO = [39.0, 35.5, 31.0, 26.5, 21.5, 17.0, 12.5, 9.0, 7.0]  # how far the front edge has opened (degrees from the middle)


def skirt_fold(u, z, sx):
    ph = 2 * math.pi * 3.3 * (u + 0.05 * math.sin(u * 7 + sx)) + 0.35 * (z + 1) + (0.6 if sx > 0 else 1.5)
    return 0.80 * math.cos(ph) + 0.20 * math.cos(2.2 * ph + 1.1)


def room_for_hand(x, y, z, lim):
    """The hands hang by the hips: the cloth is pressed in there instead of running through them."""
    k = ss(0.62, 0.28, abs(y)) * ss(-0.72, -0.42, z) * ss(0.62, 0.40, z)
    over = abs(x) - lim
    return x if over <= 0 or k <= 0 else math.copysign(abs(x) - over * k, x)


def skirt_pt(u, z, sx, out=0.0):
    a, b, op = (interp(z, SZ, q) for q in (SA, SB, SO))
    t = lerp(-90.0 + op, 44.0, u)
    k = 0.092 * ss(0.42, -1.3, z) * skirt_fold(u, z, sx) * ss(0.0, 0.05, u + 0.02) + 0.012 * math.sin(z * 4 + u * 5)
    under = (0.055 + 0.055 * ss(0.1, -1.2, z)) * ss(-6.0, 24.0, t)  # the train lies over it there
    k = k * (1 - 0.5 * ss(-10.0, 20.0, t)) - under
    x, y = G.se(math.radians(t), a + k + out, b + k + out, 2.3)
    return Vector((sx * room_for_hand(x, y, z, 0.700 + out), y + 0.012, z))


def cape_mix(z):
    c1 = ss(0.46, 0.02, z)
    c2 = ss(-0.10, -0.80, z)
    c3 = ss(-0.92, -1.58, z)
    return {"UpperTorso": 1 - c1, "Cape1": c1 * (1 - c2), "Cape2": c1 * c2 * (1 - c3), "Cape3": c1 * c2 * c3}


def blend(a, b, k):
    out = {}
    for w, m in ((a, 1 - k), (b, k)):
        for bone, v in w.items():
            if v * m > 1e-4:
                out[bone] = out.get(bone, 0.0) + v * m
    return out


def leg_w(p, side, soft=0.14):
    """A skirt panel goes with its own leg; a part stays with the hips, so it lags behind the thigh."""
    up = ss(0.32, 0.64, p.z)
    hip = (1 - up) * ss(-0.42, 0.14, p.z)
    leg = 1 - up - hip
    lo = ss(-0.80, -1.45, p.z) * 0.40  # more, and the bent knee throws the hem up behind
    return {b: v for b, v in {"UpperTorso": up, "LowerTorso": hip + leg * soft, side + "UpperLeg": leg * (1 - soft) * (1 - lo),
                              side + "LowerLeg": leg * (1 - soft) * lo}.items() if v > 1e-4}


def skirt_w(p):
    """Towards the back, under the train, half of it hangs on the train's bones: the cloth between the leg and the train
    spreads over the whole panel instead of tearing at one seam."""
    side = "Left" if p.x > 0 else "Right"
    t = math.degrees(math.atan2(p.y, abs(p.x)))
    return blend(leg_w(p, side), cape_mix(p.z), 0.55 * ss(-45.0, 48.0, t))


HEM_MOST = 0.12  # how far off_legs may move its lower half
APRON_OFF = 0.035  # its lower third stands off the knee
APRON = (0.62, 0.80)  # how far it may hang from the hips instead of the thighs: its sides, its middle (drape() finds how far it can)
APRON_LONG = 0.13  # the middle of its hem hangs so much lower than in v6: seated it falls between the thighs
APRON_FOLD = 0.08  # and its valleys more than its ridges: seated, the two pleats sink deeper instead of going flat


def apron_fold(e):
    """The apron's pleats over e = -1..1: ridges in the middle and at 2/3, two valleys between them."""
    return math.cos(e * math.pi * 3.0)


def apron_half(z):
    return interp(z, [-1.12, -0.6, 0.0, 0.46], [30.0, 29.0, 26.0, 20.0])


def apron_hang(p):
    """0..1: the most a point of the apron may hang from the hips instead of the thighs: the middle all but wholly, the sides
    less (they have to go with the thigh in the stride), the valleys of the pleats more than the ridges."""
    side, mid = APRON
    half = (interp(p.z, SZ, SA) - 0.08) * math.sin(math.radians(apron_half(p.z))) ** (2 / 2.3)
    e = max(-1.0, min(1.0, p.x / half))
    return lerp(side, mid, math.exp(-(e / 0.55) ** 2)) - APRON_FOLD * apron_fold(e) * ss(-0.25, -0.75, p.z)


def apron_w(p, hang):
    up = ss(0.32, 0.64, p.z)
    k = (1 - up) * ss(0.14, -0.40, p.z) * 0.99 * (1 - hang * ss(0.05, -0.40, p.z))
    left = ss(-0.19, 0.19, p.x)
    return {b: v for b, v in {"UpperTorso": up, "LowerTorso": 1 - up - k, "LeftUpperLeg": k * left, "RightUpperLeg": k * (1 - left)}.items() if v > 1e-4}


def panel_w(p):
    """Before drape() has found the true shares."""
    return apron_w(p, 0.3)


def hem_z(u):
    return interp(u, [0.0, 0.10, 0.45, 0.75, 1.0], [-1.58, -1.76, -1.90, -1.86, -1.72])


def skirt():
    L, pcs = "L3_Spodnica", []
    C, r = 20, random.Random(31)
    for side, sx in (("Left", 1.0), ("Right", -1.0)):
        rows, F = [], []
        for v in (0.0, 0.09, 0.24, 0.40, 0.56, 0.72, 0.87, 1.0):
            row, f2 = [], []
            for i in range(C):
                u = i / (C - 1)
                z = lerp(hem_z(u), 0.48, v)
                q = skirt_pt(u, z, sx)
                if v == 0.0:
                    q.z += 0.030 * skirt_fold(u, z, sx) + r.uniform(-0.008, 0.008)
                row.append(q)
                f2.append(skirt_fold(u, z, sx) * ss(0.45, -0.3, z))
            rows.append(row)
            F.append(f2)
        pcs.append(Piece("skirt_" + side, L, "linen", "skirt_" + side, skirt_w, rows=rows, closed=False, fold=F, inside=Vector((0, 0, -0.5)),
                         double={"thick": 0.024, "style": "lining", "slot": "silk", "density": 0.42}, share=None))
    # the cream-gold panel: a tongue with soft pleats that ends in a round point between the knees
    rows, F, C = [], [], 19
    for z in (-1.12, -1.00, -0.85, -0.69, -0.52, -0.34, -0.14, 0.12, 0.46):
        a, b = interp(z, SZ, SA), interp(z, SZ, SB)
        half = apron_half(z)
        row, f2 = [], []
        for i in range(C):
            e = 2 * i / (C - 1) - 1
            t = math.radians(-90 + half * e)
            f = apron_fold(e) * ss(0.40, -0.5, z)
            d = ss(0.42, 0.10, z)  # at the waist it lies on the bodice, lower it hangs behind the skirt's edges
            x, y = G.se(t, a - 0.080 * d, b - 0.005 - 0.066 * d - 0.085 * d * abs(e) ** 3, 2.3)
            q = Vector((x, y + 0.012 - (0.035 + 0.040 * ss(-0.3, -1.1, z)) * f - (0.055 * ss(-0.2, -0.7, z) + 0.070 * ss(-0.75, -1.05, z)) * (1 - e ** 4) - APRON_OFF * ss(-0.45, -0.85, z), z))
            k = ss(-0.55, -1.12, z)
            q.z += k * ((0.36 + APRON_LONG) * abs(e) ** 1.7 - 0.20 - APRON_LONG) + k * 0.012 * f
            row.append(q)
            f2.append(f)
        rows.append(row)
        F.append(f2)
    pcs.append(Piece("panel", L, "silk", "panel", panel_w, rows=rows, closed=False, fold=F, inside=Vector((0, 0.3, -0.4)),
                     double={"thick": 0.028, "shift": Y * 0.028, "style": "panel_in", "slot": "silk", "density": 0.35}))
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# L4 the train

TZ = [-2.22, -2.12, -1.95, -1.72, -1.40, -1.00, -0.60, -0.22, 0.12, 0.34, 0.48]
TA = [2.115, 2.020, 1.850, 1.655, 1.430, 1.210, 1.075, 0.960, 0.858, 0.794, 0.742]
TB = [2.150, 2.020, 1.790, 1.490, 1.130, 0.810, 0.725, 0.690, 0.620, 0.550, 0.500]  # flat to the knees: the staff on the back stands before y 0.85
TT = [24.8, 24.0, 22.5, 20.5, 17.5, 14.0, 10.5, 7.0, 4.0, 2.0, 1.0]  # where its front edge hangs (degrees from the side)


HEM_LOW = -2.150  # the middle of the hem; the sides rise from it in one arc


def train_hem(u):
    e = abs(2 * u - 1)
    q = max(0.0, (e - 0.62) / 0.38)
    z = HEM_LOW + 0.20 * e ** 2.2 + 0.36 * (1 - math.sqrt(max(0.0, 1 - q ** 2.2)))  # the corners are cut round
    if is_b():  # gathered up on the right hip
        z = lerp(-1.95, -0.62, ss(0.42, 1.0, u) ** 1.25) + 0.30 * ss(0.35, 0.0, u)
    return z


def train_fold(u, z):
    """Deep pleats from the waist, of uneven width; they split in two on their way down."""
    w = u + 0.030 * math.sin(u * 11.0 + 0.7) + 0.018 * math.sin(u * 23.0)
    ph = 2 * math.pi * 5.6 * w + 0.45 * math.sin(z * 1.3 + u * 4)
    f = math.cos(ph)
    f = math.copysign(abs(f) ** 0.75, f)
    return 0.78 * f + 0.22 * math.cos(2.17 * ph + 1.9) * ss(-0.3, -1.6, z) + 0.10 * math.cos(0.5 * ph)


def train_pt(u, z, out=0.0):
    a, b, t0 = (interp(z, TZ, q) for q in (TA, TB, TT))
    t = lerp(t0, 180.0 - t0, u)
    k = 0.150 * ss(0.46, -1.5, z) ** 0.80 * train_fold(u, z)
    k *= 1 - 0.40 * ss(-1.25, -0.80, z) * ss(30.0, 70.0, t if t < 90 else 180 - t)  # shallow behind the thighs
    k += 0.028 * math.sin(z * 3.6 + u * 6.0) * ss(-0.2, -1.0, z)  # it hangs in slow waves down its length
    near = 0.34 * ss(0.58, 0.96, abs(2 * u - 1)) * ss(0.0, -0.7, z)  # its front edges keep close to the skirt
    a, b = lerp(a, interp(z, SZ, SA), near), lerp(b, interp(z, SZ, SB), near)
    x, y = G.se(math.radians(t), a + k + out, b + k + out, 2.15)
    return Vector((room_for_hand(x, y, z, 0.746 + 0.6 * out), y, z))


def train_w(p):
    """The middle flies on the train's bones; the front edges lag behind with the hips, so in a run they close the skirt's
    side instead of standing out like fins."""
    t = math.degrees(math.atan2(p.y, abs(p.x)))
    return blend(cape_mix(p.z), {"LowerTorso": 1.0}, 0.12 * ss(80.0, 22.0, t) * ss(0.1, -0.9, p.z))


TRAIN_V = [0.0, 0.055, 0.13, 0.215, 0.305, 0.395, 0.485, 0.575, 0.665, 0.755, 0.84, 0.925, 1.0]
TURN = (0.07, 0.24, 0.46, 0.72, 1.0)  # the turned-back edge: how far each of its columns lies in from the fold


def turn_width(z, side):
    """How wide the edge is turned back (in u)."""
    w = 0.280 * ss(0.42, -1.30, z) ** 0.85
    if is_b():
        w = 0.24 * ss(0.44, -0.5, z) ** 0.8 if side > 0 else 0.05 * ss(0.40, -1.0, z)
    return max(0.012, w)


BREAK = 0.17  # how far the free edge steps in and out


def edge_break(z, side):
    """-1..1: the free edge of the turned-back cloth is no ruled line: three bends, not at the same height on both sides."""
    zs = [-1.75, -1.32, -1.02, -0.72, -0.40, 0.0] if side < 0 else [-1.75, -1.45, -1.12, -0.80, -0.50, 0.0]
    return interp(z, zs, [0.2, -1.0, 0.9, -0.8, 0.7, 0.0])


def train():
    L, r = "L4_Tren", random.Random(23)
    C, rows, F = 35, [], []
    for v in TRAIN_V:
        row, f2 = [], []

        def turned(side):
            out_, fo = [], []
            for q in TURN:
                u0 = 0.0 if side < 0 else 1.0
                z = lerp(train_hem(u0) + 0.62 * q ** 0.72, 0.48, v)  # the corner is pinned up, its fold round
                w = turn_width(z, side) * (1 + BREAK * edge_break(z, side) * ss(0.4, 1.0, q)) * q
                u = w if side < 0 else 1 - w
                rip = math.cos(q * 9.0 + 2.2 + z * 0.5)
                p = train_pt(u, z, 0.040 + 0.045 * math.sin(math.pi * min(1.0, q * 1.1)) * ss(0.4, -0.6, z) + 0.038 * rip * ss(0.2, -0.9, z))
                out_.append(p)
                fo.append(0.6 * rip)
            return out_, fo
        a, fa = turned(-1)
        row += a[::-1]
        f2 += fa[::-1]
        for i in range(C):
            u = i / (C - 1)
            z = lerp(train_hem(u), 0.48, v)
            q = train_pt(u, z)
            if v == 0.0:
                q.z += 0.026 * train_fold(u, z) + r.uniform(-0.008, 0.008)
            row.append(q)
            f2.append(train_fold(u, z) * ss(0.46, -0.4, z))
        a, fa = turned(1)
        row += a
        f2 += fa
        rows.append(row)
        F.append(f2)
    p = Piece("train", L, "linen", "train", train_w, rows=rows, closed=False, fold=F, inside=Vector((0, -0.4, -0.4)),
              double={"thick": 0.026, "style": "train_lining", "slot": "silk", "density": 0.62})
    return p


def flat_star(name, layer, wt, c, o, r, pts, rot, lift=0.030, style="star_gold", slot="metal", inner=0.42, up=Z):
    """A star of metal thread sewn on the cloth: a low pyramid without a back (ten triangles for five points)."""
    o = o.normalized()
    u = up.cross(o)
    u = (u if u.length > 1e-3 else X).normalized()
    w = o.cross(u)
    vs = []
    for k in range(2 * pts):
        q = r * (1.0 if k % 2 == 0 else inner)
        a = rot + math.pi * k / pts
        vs.append(c + u * (math.cos(a) * q) + w * (math.sin(a) * q))
    vs.append(c + o * lift)
    n = 2 * pts
    return Piece(name, layer, slot, style, wt, verts=vs, faces=[(k, (k + 1) % n, n) for k in range(n)], inside=c - o * 0.1, share=style + str(pts))


def train_stars(tr):
    """A dozen of the stars are of gold wire and catch the light: thicker to the hem, never in a row."""
    tw, pcs, r = Q.surf_weights(tr), [], random.Random(77)
    spots = [(0.23, 0.10, .105), (0.34, 0.24, .070), (0.42, 0.075, .085), (0.50, 0.17, .120), (0.59, 0.06, .072), (0.655, 0.26, .085), (0.76, 0.12, .110),
             (0.45, 0.37, .060), (0.30, 0.45, .052), (0.70, 0.43, .058), (0.625, 0.60, .046), (0.185, 0.27, .060)]
    for k, (u, v, s) in enumerate(spots):
        z = lerp(train_hem(u), 0.48, v)
        p, e = train_pt(u, z), 0.01
        o = (train_pt(u + e, z) - p).cross(train_pt(u, z + e) - p).normalized()
        if o.y < 0:
            o = -o
        c, n, _, _ = tw.bvh.ray_cast(p + o * 0.3, -o, 1.0)
        if c is None:
            continue
        n = n if n.dot(o) > 0 else -n
        pcs.append(flat_star(f"wire_star_{k}", "L4_Tren", U.w_fixed(tw(c)), c + n * 0.006, n, s, r.choice((4, 5, 5, 6)), r.uniform(0, 1.2)))
    for sd in (0, -1):  # and one, bigger, pins each turned corner
        if is_b() and sd == 0:
            continue
        q = tr.rows[1][1 if sd == 0 else -2]
        o = Vector((q.x * 0.5, q.y * 0.6, 0.12)).normalized()
        w = tr.weights(q)
        pcs.append(flat_star(f"pin_star_{sd}", "L4_Tren", U.w_fixed(w), q + o * 0.035, o, 0.165, 8, math.pi / 2, 0.055, "star_link", inner=0.46))
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# L5 the corset and what hangs from it

CO = 0.036  # the corset over the bodice


def corset_top(t):
    f = math.cos(math.radians(t + 90))  # 1 in front, -1 behind
    return 1.185 + 0.085 * ss(0.95, 0.55, f) * ss(-0.2, 0.4, f) - 0.06 * ss(0.93, 1.0, f) + 0.06 * ss(-0.4, -1.0, f)


def corset_low(t):
    f = math.cos(math.radians(t + 90))
    return 0.335 - 0.20 * ss(0.86, 1.0, f) - 0.09 * ss(-0.90, -1.0, f)


def on_corset(t, z, out=0.0):
    return on_torso(t, max(z, 0.30), CO + out) + Z * (min(z, 0.30) - 0.30) + (Vector((0, -0.05, 0)) if t < 0 and z < 0.30 else Vector()) * (0.30 - min(z, 0.30)) * 2


def corset():
    L, C = "L5_Gorset", 30
    rows = []
    for v in (0.0, 0.12, 0.30, 0.48, 0.66, 0.83, 1.0):
        rows.append([on_corset(t, lerp(corset_low(t), corset_top(t), v), 0.010 * ss(0.10, 0.0, v)) for t in [90.0 + 360.0 * i / C for i in range(C)]])
    pcs = [Piece("corset", L, "leather", "corset", torso_w, rows=rows, closed=True, inside=Vector((0, 0, 0.8)),
                 double={"thick": 0.030, "rim_only": True, "style": "corset"})]
    cw = Q.surf_weights(Piece("t", L, "linen", "corset", torso_w, rows=[r_ + [r_[0]] for r_ in rows], closed=False))

    def lace(name, t0, zs, w, col):
        """Crossed gold cords between two rows of eyelets."""
        for k, (z0, z1) in enumerate(zip(zs, zs[1:])):
            for s in (-1, 1):
                a, b = on_corset(t0 + s * w(z0), z0, 0.020), on_corset(t0 - s * w(z1), z1, 0.020)
                m = on_corset(t0, (z0 + z1) / 2, 0.034 if s > 0 else 0.022)
                pcs.append(tube([a, m, b], 0.0125, 3, f"{name}_{k}{s}", L, "metal", "cord", torso_w, share="lace", ends=False))
    lace("lace_front", -90.0, [0.42, 0.55, 0.68, 0.81, 0.94, 1.07], lambda z: 9.5, GOLD)
    lace("lace_back", 90.0, [0.40, 0.54, 0.68, 0.82, 0.96, 1.10], lambda z: lerp(8.0, 13.0, (z - 0.4) / 0.7), GOLD)
    return pcs, cw


def lying(pcs, r=0.045):
    """y(x, z): the height of the back over the given grid pieces, levelled over their folds (the highest spot within r)."""
    trees = []
    for p in pcs:
        C, n = len(p.rows[0]), len(p.rows[0]) - (0 if p.closed else 1)
        trees.append(BVHTree.FromPolygons([q for row in p.rows for q in row],
                                          [(j * C + i, j * C + (i + 1) % C, (j + 1) * C + (i + 1) % C, (j + 1) * C + i) for j in range(len(p.rows) - 1) for i in range(n)]))

    def one(x, z):
        ys = [h[0].y for h in (t.ray_cast(Vector((x, 4.0, z)), -Y, 3.9) for t in trees) if h[0] is not None]
        return max(ys) if ys else 0.0
    return lambda x, z: sum(max(one(x + dx * k, z + dz * k) for k in (0.0, r)) for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1))) / 4


def bow(tr, under):
    """The violet bow that ties the back lacing over the belt: two full round loops, a knot, two round-ended ribbons. All of it
    lies on the cloth, 0.05 over it, and swings with the train."""
    L, pcs = "L5_Gorset", []
    tw, y0 = Q.surf_weights(tr), lying(under)
    c = Vector((0.0, 0.0, 0.330))
    for s in (-1, 1):
        rows, F = [], []
        d, w = Vector((s * 0.97, 0, -0.17 if s > 0 else -0.10)), Vector((0, 0, 1))
        for t, h in ((0.05, 0.050), (0.16, 0.078), (0.32, 0.122), (0.52, 0.146), (0.72, 0.140), (0.88, 0.108), (0.97, 0.062), (1.0, 0.020)):
            row = []
            for e in (-1.0, -0.55, 0.0, 0.55, 1.0):
                q = c + d * (0.43 * t) + w * (h * e - 0.02 * math.sin(math.pi * t))
                full = math.sin(math.pi * min(1.0, t * 0.92 + 0.08)) * (1 - e * e)
                row.append(Vector((q.x, y0(q.x, q.z) + 0.046 + 0.050 * full, q.z)))
            rows.append(row)
        pcs.append(Piece(f"bow_loop_{s}", L, "silk", "bow", tw, rows=rows, closed=False, inside=c + Vector((s * 0.2, 0.0, -0.02)), share="bow",
                         double={"thick": 0.034, "rim_only": True, "style": "bow"}))
        rows = []
        end = 0.92 if s > 0 else 0.70
        for t, h in ((0.0, 0.040), (0.14, 0.062), (0.32, 0.078), (0.50, 0.090), (0.68, 0.099), (0.84, 0.102), (0.94, 0.084), (1.0, 0.040)):
            row = []
            for e in (-1.0, -0.36, 0.36, 1.0):
                x = s * (0.030 + 0.170 * t + 0.018 * math.sin(t * 5.0)) + h * e
                z = c.z - 0.03 - end * t + 0.02 * s * e * t
                row.append(Vector((x, y0(x, z) + 0.040 + 0.012 * math.cos(e * 3.0 + t * 4), z)))
            rows.append(row)
        rows.reverse()
        pcs.append(Piece(f"bow_end_{s}", L, "silk", "ribbon_end", tw, rows=rows, closed=False, inside=Vector((0, 0, -0.1)), share="bow_end",
                         double={"thick": 0.028, "rim_only": True, "style": "ribbon_end"}))
    k = Vector((0, y0(0, c.z) + 0.030, c.z))
    rows = [G.ring(k + Z * z, a, b, 2.2, 8) for z, a, b in ((-0.078, 0.030, 0.030), (-0.060, 0.056, 0.062), (0.0, 0.064, 0.078), (0.060, 0.056, 0.062), (0.078, 0.030, 0.030))]
    pcs.append(Piece("bow_knot", L, "silk", "ribbon_in", U.w_fixed(tw(k)), rows=rows, closed=True, uvmode="norm", inside=k))
    return pcs


def belt_path(t):
    """The star belt lies loose on the hips: high behind, low in front over the right thigh."""
    f = math.cos(math.radians(t + 90))
    z = 0.235 - 0.13 * ss(-0.2, 1.0, f) - 0.04 * math.sin(math.radians(t)) * 0.0 + 0.045 * math.cos(math.radians(t - 20))
    tt = t % 360.0
    if 0.0 <= tt <= 180.0:
        u = min(1.0, max(0.0, (tt - 2.0) / 176.0))  # it lies on the pleats' ridges, not in every valley
        p = train_pt(u, z, 0.046 + 0.150 * ss(0.46, -1.5, z) ** 0.80 * max(0.0, 0.9 - train_fold(u, z)))
    else:
        a, b = interp(z, SZ, SA), interp(z, SZ, SB)
        x, y = G.se(math.radians(tt), a + 0.055, b + 0.055, 2.3)
        p = Vector((x, y + 0.012, z))
    o = Vector((p.x, p.y * 1.5, 0)).normalized()
    return p, o


BELT = {}


def belt_w(p):
    if p.y < 0.02:
        return {"LowerTorso": 1.0}
    return blend({"LowerTorso": 1.0}, BELT["train"](p), ss(0.02, 0.16, p.y))


def belt(tr):
    L, pcs, n = "L5_Gorset", [], 30
    BELT["train"] = Q.surf_weights(tr)
    pts = [belt_path(360.0 * i / n)[0] for i in range(n)]
    pts = [(pts[i - 1] + pts[i] * 2 + pts[(i + 1) % n]) / 4 for i in range(n)]
    pcs.append(Piece("belt_chain", L, "metal", "belt_chain", belt_w, rows=G.tube_rows(pts, 0.019, 3), closed=True, uvmode="norm", inside=Vector((0, 0, 0.2))))
    r = random.Random(5)
    for k in range(13):
        if k == 6:  # the bow's knot sits there
            continue
        t = 360.0 * (k + 0.5) / 13 - 90.0
        p, o = belt_path(t)
        big = k in (0, 12)
        s = (0.120 if k == 0 else 0.092) * r.uniform(0.94, 1.06)
        pcs.append(flat_star(f"belt_star_{k}", L, U.w_fixed(belt_w(p)), p + o * 0.012, o, s, 8 if k % 2 == 0 else 5, math.pi / 2 + r.uniform(-0.12, 0.12), 0.042, "star_link",
                             inner=0.52 if big else 0.48))
    # its end hangs down in front on the right thigh: a chain with a moonstone star
    p, o = belt_path(-108.0)
    sx = -1.0
    end = skirt_pt(0.075, -0.40, sx, 0.075)
    wt = U.w_fixed(blend(leg_w(end, "Right"), {}, 0.0))
    top = belt_w(p)
    pcs += U.chain_tube(p + o * 0.02, end, o * 0.05, "chain_belt", L, lambda q: blend(wt(q), top, ss(-0.40, 0.15, q.z)), 0.014, 5)
    pcs.append(flat_star("belt_drop", L, wt, end - Z * 0.09 + o * 0.01, o, 0.105, 6, math.pi / 2, 0.045, "star_link", inner=0.40))
    return pcs


def fan():
    """The fan at the left hip hangs by a ribbon, folded but for a few blades: night silk with stars, bone sticks."""
    L, pcs = "L5_Gorset", []
    side, sx = "Left", 1.0
    top, _ = belt_path(-46.0)
    c = skirt_pt(0.29, 0.03, sx, 0.13)
    o = Vector((c.x, c.y * 1.4, 0)).normalized()
    wt = U.w_fixed(leg_w(Vector((c.x, c.y, -0.35)), side, 0.30))
    u = Z.cross(o).normalized()
    a0, a1, R, n = math.radians(-116), math.radians(-66), 0.66, 12

    def pt(k, r, lift=0.0):
        a = lerp(a0, a1, k / n)
        z = -0.0 + r * math.sin(a)
        base = c + u * (r * math.cos(a)) + Z * z
        return base + o * ((0.022 if k % 2 else -0.012) * (0.3 + r / R) + lift + 0.10 * r)
    rows = [[pt(k, r) for k in range(n + 1)] for r in (R, R * 0.68, R * 0.40)]
    F = [[1.0 if k % 2 else -1.0 for k in range(n + 1)] for _ in rows]
    pcs.append(Piece("fan", L, "silk", "fan", wt, rows=rows, closed=False, fold=F, inside=c - o * 0.5, double={"thick": 0.010, "style": "fan", "rim_only": True}))
    rows = [[pt(k, r) for k in range(0, n + 1, 2)] for r in (R * 0.42, 0.02)]
    pcs.append(Piece("fan_sticks", L, "leather", "fan_sticks", wt, rows=rows, closed=False, inside=c - o * 0.5))
    for k in (0, n):
        pcs.append(tube([pt(k, -0.05, 0.012), pt(k, R * 0.5, 0.014), pt(k, R * 1.02, 0.014)], 0.024, 4, f"fan_guard_{k}", L, "leather", "bone", wt, share="fan_guard"))
    pcs.append(stud(c + o * 0.02, o, 0.036, "fan_rivet", L, wt, "gold", "metal", 6, "button"))
    m = (top + c) / 2 + o * 0.03
    tw = belt_w(top)
    pcs.append(tube([top, m, c + Z * 0.03], 0.016, 3, "fan_ribbon", L, "silk", "ribbon_in", lambda q: blend(wt(q), tw, ss(0.02, 0.2, q.z)), share="cordlet"))
    # a little tassel under the rivet
    pcs.append(Piece("fan_tassel", L, "silk", "tassel", wt, rows=G.lathe(c + o * 0.055 - Z * 0.02, -Z, [(0.014, 0.0), (0.030, 0.03), (0.020, 0.055), (0.044, 0.19)], 6), closed=True,
                     uvmode="norm", caps=(None, c + o * 0.055 - Z * 0.21), inside=c + o * 0.055 - Z * 0.1))
    return pcs


def chatelaine():
    """The needlewoman's things at the right hip: a gold clip, scissors in the shape of a stork's bill, a spool of the
    thread the stars are sewn with, a needle case."""
    L, pcs = "L5_Gorset", []
    sx = -1.0
    top, o0 = belt_path(180.0 + 44.0)
    c = skirt_pt(0.33, -0.02, sx, 0.10)
    o = Vector((c.x, c.y * 1.4, 0)).normalized()
    u = Z.cross(o).normalized()
    wt = U.w_fixed(leg_w(Vector((c.x, c.y, -0.35)), "Right", 0.30))
    tw = belt_w(top)

    def w2(q):
        return blend(wt(q), tw, ss(0.0, 0.2, q.z))
    items = ((-0.115, -0.13, "spool"), (0.0, -0.24, "scissors"), (0.105, -0.09, "case"))
    for k, (du, z, kind) in enumerate(items):
        q = skirt_pt(0.33, z, sx, 0.105) + u * du
        pcs += U.chain_tube(top + o0 * 0.02 + u * du * 0.3, q, Vector(), f"chain_ch{k}", L, w2, 0.011, 2)
        if kind == "spool":
            pcs.append(Piece("spool", L, "metal", "spool", wt, rows=G.lathe(q - u * 0.075 - Z * 0.05, u, [(0.050, 0.0), (0.050, 0.022), (0.038, 0.030), (0.040, 0.120), (0.050, 0.128), (0.050, 0.150)], 7),
                             closed=True, uvmode="norm", caps=(q - u * 0.075 - Z * 0.05, q + u * 0.075 - Z * 0.05), inside=q - Z * 0.05))
        elif kind == "case":
            pcs.append(Piece("needle_case", L, "leather", "bone", wt, rows=G.lathe(q - Z * 0.02, -Z, [(0.018, -0.01), (0.034, 0.02), (0.036, 0.20), (0.020, 0.235)], 7),
                             closed=True, uvmode="norm", caps=(q - Z * 0.005, q - Z * 0.265), inside=q - Z * 0.12))
        else:
            for s in (-1, 1):
                ring = [q - Z * 0.045 + u * (s * 0.043 + 0.036 * math.cos(a)) + Z * (0.040 * math.sin(a)) for a in [2 * math.pi * i / 6 for i in range(6)]]
                pcs.append(tube(ring, 0.011, 3, f"scissor_ring_{s}", L, "metal", "gold", wt, closed=True, share="scissor_ring"))
                a, b = q - Z * 0.09 + u * s * 0.034 + o * 0.008, q - Z * 0.36 - u * s * 0.012 + o * 0.008
                pcs.append(tube([a, (a + b) / 2 - u * s * 0.018, b], 0.013, 3, f"scissor_blade_{s}", L, "metal", "star_link", wt, share="scissor_blade"))
    return pcs


def shoulder():
    """The star on the left shoulder pins a violet sash that falls across the back into the corset."""
    L, pcs = "L5_Gorset", []
    rows, F = [], []
    path = [(-40.0, 1.49, 0.052), None, (43.0, 1.730, 0.042), (57.0, 1.620, 0.044), (72.0, 1.490, 0.044), (88.0, 1.350, 0.044), (106.0, 1.210, 0.040), (120.0, 1.090, 0.012)]
    ctr = [Vector((0.640, 0.0, 1.800)) if q is None else on_torso(q[0], q[1], 0) for q in path]
    wid = [0.12, 0.17, 0.24, 0.36, 0.44, 0.46, 0.42, 0.36]
    C = 9
    for k, cc in enumerate(ctr):
        d = (ctr[min(k + 1, len(ctr) - 1)] - ctr[max(k - 1, 0)]).normalized()
        n = Vector((cc.x * 0.4, cc.y, 0.25)).normalized() if k != 1 else Vector((0.35, 0.0, 1.0)).normalized()
        s = d.cross(n).normalized()
        row, f2 = [], []
        for i in range(C):
            e = 2 * i / (C - 1) - 1
            f = math.cos(e * math.pi * 2.5 + 0.6 + 0.25 * k) * (0.5 + 0.5 * ss(0, 2, k))
            q = cc + s * (wid[k] * e * 0.5)
            if k != 1:  # laid back on the torso's surface, tucked in the corset's top
                z = min(q.z, 1.82)
                t = 90 - math.copysign(half_angle(min(abs(q.x), tp(z)[0] * 0.98), z), q.x)
                t = -t if k == 0 else t
                p2 = on_torso(t, z, lerp(0.010, lerp(path[k][2] + 0.016 * f, 0.017, abs(e) ** 3), ss(-0.05, 0.05, z - corset_top(t)) if k else 1.0))
                q = Vector((p2.x, p2.y, z))
            else:
                q += Z * 0.02 * f
            row.append(q)
            f2.append(f)
        rows.append(row)
        F.append(f2)
    pcs.append(Piece("sash", L, "silk", "sash", "UpperTorso", rows=rows, closed=False, fold=F, inside=Vector((0, 0, 1.3)),
                     double={"thick": 0.014, "style": "ribbon_in", "slot": "silk", "density": 0.3}))
    c = on_torso(-40.0, 1.50, 0.095)
    o = Vector((0.45, -1.0, 0.45)).normalized()
    v, f = G.prism(G.star_outline(8, 0.190, 0.095), 0.026, c, G.mat_look(o), dome=0.050)
    pcs.append(Piece("clasp", L, "metal", "star_link", "UpperTorso", verts=v, faces=f, inside=c))
    pcs.append(stud(c + o * 0.045, o, 0.046, "clasp_stone", L, "UpperTorso", "stone", "gem", 7, "clasp_stone"))
    p2 = on_torso(-60.0, 1.33, 0.050)
    pcs += U.chain_tube(c - Y * 0.02 - Z * 0.05, p2, Vector((0.0, -0.02, -0.06)), "chain_clasp", L, "UpperTorso", 0.011, 5)
    pcs.append(flat_star("clasp_drop", L, "UpperTorso", p2 - Z * 0.05, Vector((p2.x * 0.5, p2.y, 0)), 0.060, 5, math.pi / 2, 0.028, "star_link"))
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# L6 boots, gloves


def boots_gloves(body):
    L, pcs = "L6_Buty", []
    for p in U.boots():
        if p.name in ("boot_Left", "boot_Right"):
            p.share, p.layer = "boot", L
            pcs.append(p)
    a, g = cialo_b.J("LeftAnkle"), cialo_b.GROUND
    sc = Vector((a.x, a.y + 0.025, 0))
    prof = [(g + 0.235, 0.226, 0.236), (g + 0.265, 0.264, 0.274), (a.z + 0.10, 0.290, 0.296), (a.z + 0.14, 0.300, 0.306), (-1.66, 0.290, 0.300), (-1.46, 0.304, 0.326), (-1.28, 0.316, 0.332)]
    # squarer where the foot's own corners stand under it: they showed as skin in the run
    rows = [G.ring(Vector((sc.x, sc.y, z)), hx, hy, 2.8 if z < -1.6 else 2.2, 12) for z, hx, hy in prof]
    p = Piece("boot_shaft_Left", L, "leather", "boot_shaft", K.w_foot("Left"), rows=rows, closed=True, inside=Vector((sc.x, sc.y, a.z + 0.2)))
    pcs += [p, mirror(p)]
    rows = []
    for j, (z, r) in enumerate(((-1.32, 0.334), (-1.31, 0.356), (-1.200, 0.372), (-1.185, 0.362), (-1.210, 0.322))):
        row = []
        for i in range(12):
            t = math.pi / 2 + 2 * math.pi * i / 12
            f = max(0.0, -math.sin(t))
            row.append(Vector((max(sc.x + math.cos(t) * r, sc.x - 0.285), sc.y + math.sin(t) * (r + 0.006), z + (0.09 if j > 1 else -0.03) * f ** 2)))
        rows.append(row)
    p = Piece("boot_cuff_Left", L, "leather", "boot_cuff", "LeftLowerLeg", rows=rows, closed=True, inside=Vector((sc.x, sc.y, -1.25)))
    pcs += [p, mirror(p)]
    # long kid gloves to the middle of the forearm, four small buttons on the outside
    ob = body.parts["LeftHand"]
    vs = [ob.matrix_world @ v.co for v in ob.data.vertices]
    rows = []
    for z in (-0.345, -0.27, -0.18, -0.08, 0.03):
        cc = Vector((0.948, -0.03, z))
        pts = [(q.x - cc.x, q.y - cc.y) for q in vs if abs(q.z - z) < 0.110]
        rows.append([cc + Vector((math.cos(q), math.sin(q), 0)) * (max(K.hull_radius(pts, q + dq) for dq in (-0.2, 0.0, 0.2)) + (0.024 if z < 0.0 else 0.040))
                     for q in [2 * math.pi * i / 12 for i in range(12)]])
    for z, r in ((0.12, 0.236), (0.22, 0.232), (0.33, 0.243), (0.43, 0.256), (0.445, 0.240)):
        cc = U.sleeve_centre(1.0, z)
        row = G.ring(cc, r, r * 1.02, 2.1, 12)
        rows.append([Vector((max(q.x, 0.735 if z < 0.3 else 0.770), q.y, q.z + (0.05 * max(0.0, (q.x - cc.x) / r) if z > 0.4 else 0.0))) for q in row])

    for j in range(1, len(rows)):  # the hand's rings and the sleeve's start at other angles: the wrist was wrung and thin
        k = min(range(12), key=lambda k: sum((rows[j][(i + k) % 12] - rows[j - 1][i]).length for i in range(12)))
        rows[j] = rows[j][k:] + rows[j][:k]

    def gw(q):
        k = ss(0.0, 0.16, q.z)
        return {"LeftHand": 1 - k, "LeftLowerArm": k}
    p = Piece("glove_Left", L, "leather", "glove", gw, rows=rows, closed=True, caps=(Vector((0.948, -0.03, -0.375)), None), inside=Vector((0.948, -0.03, 0.0)))
    pcs += [p, mirror(p)]
    for k, z in enumerate((0.16, 0.235, 0.31, 0.385)):
        cc = U.sleeve_centre(1.0, z)
        d = Vector((0.75, 0.66, 0)).normalized()
        q = stud(cc + d * lerp(0.222, 0.246, k / 3), d, 0.026, f"glove_button_Left_{k}", L, "LeftLowerArm", "gold", "metal", 5, "button")
        pcs += [q, mirror(q)]
    # a bracelet of small stars over the right glove
    c = U.sleeve_centre(-1.0, 0.075)
    n = 14
    path = [c + Vector((math.cos(q) * 0.248, math.sin(q) * 0.262, 0.016 * math.sin(2 * q))) for q in [2 * math.pi * i / n for i in range(n)]]
    pcs.append(Piece("bracelet", L, "metal", "belt_chain", "RightLowerArm", rows=G.tube_rows(path, 0.015, 3), closed=True, uvmode="norm", inside=c, share="bracelet"))
    for k in (4, 6, 8, 10):
        o = (path[k] - c).normalized()
        pcs.append(flat_star(f"bracelet_star_{k}", L, "RightLowerArm", path[k] + o * 0.012, o, 0.052, 5, math.pi / 2 + k, 0.020, "star_gold"))
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# painter layers


def lay_sheen(fold=None, amount=0.18):
    """Velvet's light: the grazing edges of the folds pale, the faces turned to the eye deep."""
    def f(cv):
        lum = K.blur(cv.img.mean(axis=2), max(1.5, cv.ppu * 0.02))
        q = lum / max(1e-3, float(lum.mean()))
        cv.mul(1 + amount * np.clip((q - 1.04) * 4, 0, 1))
    return f


def cord_mask(cv, pts, w):
    """Distance field to a polyline of (su, sv) points: (mask, along)."""
    best, along = np.full((cv.h, cv.w), 9.0, np.float32), np.zeros((cv.h, cv.w), np.float32)
    s0 = 0.0
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        ln = math.hypot(x1 - x0, y1 - y0)
        if ln < 1e-6:
            continue
        t = np.clip(((cv.su - x0) * (x1 - x0) + (cv.sv - y0) * (y1 - y0)) / ln ** 2, 0, 1)
        d = np.hypot(cv.su - x0 - t * (x1 - x0), cv.sv - y0 - t * (y1 - y0))
        k = d < best
        best, along = np.where(k, d, best), np.where(k, s0 + t * ln, along)
        s0 += ln
    return np.clip((w - best) / (w * 0.45), 0, 1), along, best


def lay_cords(lines, w=0.014, col=GOLD, groove=0.35):
    """Twisted piping along lines given as (fraction of the half width, fraction of the height), a pressed seam under it."""
    def f(cv):
        for ln in lines:
            pts = [(a * cv.half_at(b * cv.H), b * cv.H) for a, b in ln]
            m, s, d = cord_mask(cv, pts, w)
            cv.mul(1 - groove * np.exp(-np.clip(d - w, 0, None) / 0.018))
            tw = 0.75 + 0.5 * (np.sin(s * 2 * math.pi / (w * 1.7)) > 0)
            cv.img = cv.img * (1 - m[..., None]) + P.hexf(col)[None, None, :] * tw[..., None] * m[..., None]
            cv.hgt = np.maximum(cv.hgt, m * 0.9)
    return f


def lay_ruff_lace(n=48, h=0.40):
    """The ruff's lace edge (the top third): scallops with the dark air between them, one eyelet in each, a corded line."""
    def f(cv):
        u = np.clip(cv.su / np.maximum(cv.half, 0.02), -1, 1) * n / 2
        c = np.abs(u - np.floor(u) - 0.5) * 2  # 0 in a scallop's middle, 1 between two
        v = 1 - cv.V
        mix(cv, np.clip((c ** 2.4 * h * 0.42 - v) / 0.02, 0, 1) * 0.34, "#7A6850")
        eye = np.exp(-(((c / 0.40) ** 2 + ((v - h * 0.58) / (h * 0.24)) ** 2) ** 2))
        mix(cv, eye * 0.26, "#97835F", False)
        line = np.exp(-((v - h) / 0.030) ** 2)
        cv.mul(1 - 0.18 * line)
        cv.mul(1 + 0.12 * np.exp(-((v - h - 0.07) / 0.04) ** 2) + 0.10 * (v < h) * (1 - eye))
        cv.hgt = np.maximum(cv.hgt, 0.5 * (v < h) * (1 - eye))
    return f


def lay_button(cv):
    """A turned gold button: a rope rim, a dark ring, a boss."""
    cv.mul(1 - 0.50 * np.exp(-((cv.V - 0.52) / 0.05) ** 2) + 0.15 * (cv.V > 0.75))
    cv.mul(np.where(cv.V < 0.45, 0.82 + 0.3 * (np.sin(cv.U * 2 * math.pi * 12) > 0), 1.0))


def frac_path(pts):
    return lambda cv: [(a * cv.half_at(b * cv.H), b * cv.H) for a, b in pts]


def lay_nap(amount=0.12, seed=3):
    """The cloth's face: a short nap brushed in patches."""
    def f(cv):
        n1, n2, n3 = noise(cv, 0.30, seed), noise(cv, 0.09, seed + 1), noise(cv, 0.028, seed + 2)
        cv.mul(1 + amount * (0.7 * n1 + 0.5 * n2) + 0.07 * n3)
        cv.hgt = cv.hgt + 0.08 * n3
    return f


def lay_panes(n=10):
    """Slashed puffs: the violet silk pulled out between the panes, a gold cord along every cut."""
    def f(cv):
        x = np.abs(((cv.U * n) % 1.0) - 0.5) * 2  # 1 between two panes
        w = 0.46 * np.clip(np.sin(math.pi * np.clip((cv.V - 0.06) / 0.80, 0, 1)), 0, 1) ** 0.6
        m = np.clip((x - (1 - w)) / 0.05, 0, 1) * (w > 0.05)
        pleat = 0.78 + 0.22 * np.sin(cv.V * 60 + 2 * noise(cv, 0.1, 3))
        mix(cv, m * 0.95, VIOLET, True)
        cv.mul(1 - m * (1 - pleat) * 0.9)
        e = np.exp(-((x - (1 - w) + 0.03) / 0.035) ** 2) * (w > 0.05)
        tw = 0.65 + 0.5 * (np.sin(cv.sv * 2 * math.pi / 0.026) > 0)
        cv.img = cv.img * (1 - e[..., None]) + P.hexf(GOLD)[None, None, :] * tw[..., None] * e[..., None]
        cv.mul(1 - 0.35 * np.exp(-((x - (1 - w) - 0.05) / 0.05) ** 2) * m)
        cv.hgt = cv.hgt + e * 0.7 - 0.25 * m
    return f


def lay_bones(fracs, gap_front=9.5, gap_back=9.5):
    """The corset's bone channels: two rows of stitches and a ridge between; the laced gaps show the cloth under."""
    def f(cv):
        ang = (cv.U * 360.0 + 90.0) % 360.0  # the ring's parameter (0 = the left side, 270 = the front)
        for t in fracs:
            d = (np.abs((ang - t + 180) % 360 - 180)) / 360.0 * cv.W
            cv.mul(1 + 0.20 * np.exp(-(d / 0.017) ** 2) - 0.30 * np.exp(-((d - 0.034) / 0.007) ** 2))
            cv.hgt = cv.hgt + 0.55 * np.exp(-(d / 0.018) ** 2) - 0.30 * np.exp(-((d - 0.034) / 0.008) ** 2)
        st_ = (np.sin(cv.sv * 2 * math.pi / 0.030) > 0)
        for c, g, col in ((270.0, gap_front, CREAM), (90.0, None, VIOLET)):
            d = np.abs((ang - c + 180) % 360 - 180)
            half = gap_front - 3.4 if g else (4.6 + 5.0 * cv.V)
            m = np.clip((half - d) / 0.5, 0, 1)
            lum = 0.80 + 0.14 * noise(cv, 0.06, 5) + 0.06 * np.sin(cv.sv * 200)
            cv.img = cv.img * (1 - m[..., None]) + P.hexf(col)[None, None, :] * lum[..., None] * m[..., None]
            cv.mul(1 - 0.45 * np.exp(-(((half - d)) / 1.3) ** 2) * (d < half))
            e = np.exp(-((d - half - 0.7) / 0.55) ** 2)
            cv.img = cv.img * (1 - e[..., None]) + P.hexf(GOLD)[None, None, :] * (0.6 + 0.45 * st_)[..., None] * e[..., None]
            cv.hgt = cv.hgt + e * 0.6 - m * 0.4
    return f


def lay_eyelets(rows_):
    """rows_: [(angle0, [fractions of V], half width at V)]: small brass rings where the cords go through."""
    def f(cv):
        def draw(d):
            for t0, vs, w in rows_:
                for v in vs:
                    for s in (-1, 1):
                        u = (((t0 + s * w(v)) - 90.0) % 360.0) / 360.0
                        x, y = u * cv.w, (1 - v) * cv.h
                        r = 0.020 * cv.ppu
                        d.ellipse((x - r, y - r, x + r, y + r), fill=P.rgb8(P.hexf(GOLD_L)))
                        d.ellipse((x - r * .5, y - r * .5, x + r * .5, y + r * .5), fill=(24, 18, 22))
        cv.overlay(draw, relief=0.7)
    return f


def lay_sprigs(seed=7, col=CORSET_L, n=46):
    """The corset's brocade: small curled sprigs, tone on tone, scattered by hand."""
    def f(cv):
        r = random.Random(seed)

        def draw(d):
            for _ in range(n):
                x, y = r.uniform(0, cv.w), r.uniform(0, cv.h)
                q, a = r.uniform(0.045, 0.075) * cv.ppu, r.uniform(0, 360)
                d.arc((x - q, y - q, x + q, y + q), a, a + 200, fill=P.rgb8(P.hexf(col)) + (170,), width=max(2, int(0.011 * cv.ppu)))
                b = math.radians(a + 200)
                e = q * 0.28
                cx, cy = x + math.cos(b) * q, y + math.sin(b) * q
                d.ellipse((cx - e, cy - e, cx + e, cy + e), fill=P.rgb8(P.hexf(col)) + (190,))
        cv.overlay(draw, relief=0.35)
    return f


def lay_panel_gold(seed=4):
    """The cream panel's work: a climbing spray of gold with stars for flowers, loose at the top, heavy at the point."""
    def f(cv):
        r = random.Random(seed)
        old = cv.img.copy()

        def draw(d, col, o):
            r.seed(seed)
            for side in (-1, 1):
                pts = []
                for i in range(60):
                    t = i / 59
                    sv = cv.H * (0.10 + 0.84 * t)
                    pts.append((side * (0.060 + 0.17 * (1 - t) ** 0.8 + 0.040 * math.sin(t * 13 + side)), sv))
                px = [cv.px(*q) for q in pts]
                d.line([(x + o, y + o) for x, y in px], fill=col, width=max(2, int(0.017 * cv.ppu)), joint="curve")
                for i in range(3, 57, 4):
                    x, y = px[i]
                    s = 1 if (i // 4) % 2 else -1
                    ln = r.uniform(0.065, 0.105) * (1.25 - i / 90) * cv.ppu
                    a = math.radians(-90 + s * r.uniform(35, 75))
                    ex, ey = x + math.cos(a) * ln, y + math.sin(a) * ln
                    d.line((x + o, y + o, ex + o, ey + o), fill=col, width=max(2, int(0.011 * cv.ppu)))
                    if r.random() < 0.55 - i / 200:
                        if o:
                            continue
                        N.star(d, ex, ey, r.uniform(0.042, 0.066) * cv.ppu, r.choice((4, 5, 6)), r.uniform(0, 2), GOLD if r.random() < 0.75 else VIOLET, 0.38)
                    else:
                        w = ln * 0.40
                        nx, ny = -math.sin(a) * w, math.cos(a) * w
                        mx, my = (x + ex * 2) / 3, (y + ey * 2) / 3
                        d.polygon([(x + o, y + o), (mx + nx + o, my + ny + o), (ex + o, ey + o), (mx - nx + o, my - ny + o)], fill=col)
        cv.overlay(lambda d: draw(d, P.rgb8(P.hexf(CREAM_D) * 0.75) + (150,), max(1, int(0.006 * cv.ppu))), relief=0.0)
        cv.overlay(lambda d: draw(d, P.rgb8(P.hexf(GOLD)), 0), relief=0.85)
        n = noise(cv, 0.09, seed + 3)
        k = np.clip((n - 0.5) * 2.2, 0, 0.6)[..., None]
        cv.img = cv.img * (1 - k) + old * k
    return f


def lay_panel_pleats():
    """The pressed pleats in the panel's middle, closed at rest: a stride opens them, and they show as long folds with a
    line of gold stitches and stars down each."""
    def f(cv):
        w = 0.060
        x = cv.su / w + 0.10 * np.sin(cv.sv * 3.0)
        m = np.clip((2.4 - np.abs(x)) / 0.4, 0, 1) * np.clip((cv.H - cv.sv) / 0.35, 0, 1)
        a = x - np.floor(x)
        cv.mul(1 + m * (0.13 - 0.42 * np.clip(1 - a / 0.55, 0, 1) ** 1.4))
        g = np.exp(-((a - 0.72) / 0.055) ** 2) * m * (np.sin(cv.sv * 2 * math.pi / 0.055) > -0.35)
        mix(cv, g * 0.9, GOLD, False)
        cv.hgt = np.maximum(cv.hgt, g * 0.6)

        def draw(d):
            r = random.Random(19)
            for k in range(16):  # slim ones: the open pleat widens them
                px, py = cv.px((k % 4 - 1.5) * w + r.uniform(-0.01, 0.01), cv.H * (0.10 + 0.74 * k / 16))
                q = r.uniform(0.026, 0.040) * cv.ppu
                d.polygon([(px, py - q * 1.5), (px + q * .22, py - q * .3), (px + q * .55, py), (px + q * .22, py + q * .3), (px, py + q * 1.5), (px - q * .22, py + q * .3),
                           (px - q * .55, py), (px - q * .22, py - q * .3)], fill=P.rgb8(P.hexf(GOLD if k % 3 else VIOLET)))
        cv.overlay(draw, relief=0.6)
    return f


def lay_panel_hem(w=0.075):
    """The panel's gold lace: a broad braid with a beaded edge along the round hem."""
    def f(cv):
        d = cv.sv
        m = np.clip((w - d) / 0.006, 0, 1)
        x = np.abs(((cv.su / 0.052) % 1.0) - 0.5) + np.abs(d / w - 0.52) * 0.8
        tone = np.where(x < 0.24, 1.25, np.where(x < 0.34, 0.45, 0.86))
        tone = np.where((d < 0.012) | (np.abs(d - w + 0.008) < 0.006), 1.15, tone)
        cv.img = cv.img * (1 - m[..., None]) + P.hexf(GOLD)[None, None, :] * tone[..., None] * m[..., None]
        cv.mul(1 - 0.35 * np.exp(-((d - w - 0.014) / 0.012) ** 2))
        cv.hgt = np.maximum(cv.hgt, m * 0.8)
    return f


def lay_fan(cv):
    """Night silk painted with a few stars, a pale border on the arc."""
    cv.mul(0.86 + 0.22 * (np.sin(cv.U * 12 * math.pi) > 0))
    r = random.Random(6)

    def draw(d):
        for _ in range(26):
            v = 1 - r.random() ** 0.8 * 0.0 - r.random()
            N.star(d, r.uniform(0.04, 0.96) * cv.w, r.uniform(0.05, 0.95) * cv.h, r.uniform(0.012, 0.034) * cv.ppu, r.choice((4, 5, 6)), r.uniform(0, 2), r.choice((CREAM, GOLD)), 0.36)
            del v
    cv.overlay(draw, relief=0.2)
    mix(cv, (cv.V < 0.09) * 0.85, GOLD, False)


def lay_star_metal(cv):
    """Old gold: every facet its own tone, dark in the notches."""
    cv.mul(1 + 0.16 * noise(cv, 0.03, 4) + 0.10 * np.sin(cv.su * 90))


def lay_cross_folds(at, seed=57):
    """The sleeve pushed up the arm: a few soft folds run across it, each slanting its own way and dying out."""
    def f(cv):
        r = random.Random(seed)
        n = noise(cv, 0.25, seed)
        for k, v in enumerate(at):
            a, ph, deep = r.uniform(0.018, 0.034), r.uniform(0, 6.28), r.uniform(0.8, 1.0)
            d = cv.sv - v * cv.H - a * np.sin(cv.U * 2 * math.pi + ph) - 0.012 * np.sin(cv.U * 4 * math.pi + 2 * ph) - 0.010 * n
            on = deep * np.clip(0.72 + 0.45 * np.sin(cv.U * 2 * math.pi * (1 + k % 2) + 1.7 * k), 0.30, 1)
            low, top = np.exp(-(d / np.where(d > 0, 0.012, 0.030)) ** 2), np.exp(-((d - 0.036) / 0.020) ** 2)
            cv.img = cv.img * (1 - (on * low)[..., None] * np.array([0.32, 0.37, 0.44], np.float32)[None, None, :])
            cv.mul(1 + 0.09 * on * top)
            cv.hgt = cv.hgt - 0.55 * on * low + 0.45 * on * top
    return f


def lay_turned_work(seed=83):
    """The turned-back edge: a pressed hem with two couched cords and a stitched seam, moons and stars woven tone on tone."""
    def f(cv):
        d, run = np.clip(cv.edge, 0, None), cv.sv
        cv.mul(1 - 0.34 * np.exp(-((d - 0.150) / 0.012) ** 2) + 0.12 * np.exp(-((d - 0.176) / 0.014) ** 2))
        cv.hgt = cv.hgt - 0.5 * np.exp(-((d - 0.150) / 0.014) ** 2) + 0.35 * np.exp(-((d - 0.180) / 0.018) ** 2)
        s = (np.abs(d - 0.200) < 0.009) & (np.sin(run * 2 * math.pi / 0.075) > -0.2)
        mix(cv, s * 0.75, "#B9A070", False)
        cv.hgt = np.where(s, 0.5, cv.hgt)
        for at, w, col in ((0.088, 0.013, "#A98C5C"), (0.118, 0.009, "#9C89B8")):  # couched cords along the hem: lines, for the
            on = np.clip((w - np.abs(d - at)) / (w * 0.5), 0, 1)  # cloth is too slanted in the atlas there for stars
            mix(cv, on * 0.85, col, False)
            cv.hgt = np.maximum(cv.hgt, 0.7 * on)
        r = random.Random(seed)

        tr = N.SEWN["train"]
        lie = N.Drape(tr).at

        def wide(sv):
            return float(np.interp(sv / cv.H, tr.row_v, tr.wide))

        def spot(sd, e, sv):
            su = sd * (cv.half_at(min(max(sv, 0.0), cv.H)) - e * wide(sv))
            return cv.px(su, sv), lie(su, sv)

        def star(dr, sd, e, sv, q, n, rot, col, inner=0.38):
            (x, y), m = spot(sd, e, sv)
            N.star(dr, x, y, q * cv.ppu, n, rot, col, inner, m=m)

        def moon(dr, sd, e, sv, q, a0, col):
            (x, y), m = spot(sd, e, sv)
            o = [m @ (q * cv.ppu * math.cos(a0 + t * 0.55), q * cv.ppu * math.sin(a0 + t * 0.55)) for t in range(8)]
            dr.line([(x + k[0], y + k[1]) for k in o], fill=N.rgb(col), width=2)

        def woven(dr):  # tone on tone: moons and little stars in uneven rows
            for sd in (-1, 1):
                for j in range(int(cv.H / 0.17) + 1):
                    for i in range(7):
                        e, sv = 0.31 + 0.17 * (i + 0.5 * (j % 2)) + r.uniform(-.02, .02), 0.12 + 0.17 * j + r.uniform(-.02, .02)
                        if e * wide(sv) > cv.half_at(min(sv, cv.H)) * 0.7:
                            continue
                        if (i + j) % 2:
                            star(dr, sd, e, sv, r.uniform(0.050, 0.062), 4, r.uniform(0, 1.5), "#8F7DAE", 0.34)
                        else:
                            a0, q = r.uniform(0, 6.28), r.uniform(0.040, 0.050)
                            moon(dr, sd, e, sv, q, a0, "#8F7DAE")
        cv.overlay(woven, relief=0.35)
    return f


def lay_smock():
    """The sleeve's smocking under the band and a darned vine of gold down its outer side."""
    def f(cv):
        x, y = cv.su / 0.052, cv.sv / 0.052
        d = np.minimum(np.abs((x + y) - np.round(x + y)), np.abs((x - y) - np.round(x - y)))
        m = np.clip((cv.sv - (cv.H - 0.30)) / 0.05, 0, 1)
        cv.mul(1 - m * (0.26 * np.exp(-(d / 0.10) ** 2) - 0.05))
        cv.hgt = cv.hgt - m * 0.4 * np.exp(-(d / 0.12) ** 2)
        w = np.abs(cv.su - 0.035 * np.sin(cv.sv * 14))
        k = np.clip((0.009 - w) / 0.004, 0, 1) * (cv.sv < cv.H - 0.30)
        ph = (cv.sv / 0.075) % 1.0
        leaf = np.exp(-(((np.abs(cv.su) - 0.050) / 0.022) ** 2 + ((ph - 0.5) / 0.20) ** 2) * 1.6) > 0.5
        k = np.maximum(k, leaf * 1.0 * (cv.sv < cv.H - 0.32))
        mix(cv, k * 0.75, GOLD, False)
        cv.hgt = np.maximum(cv.hgt, k * 0.6)
    return f


# the great stars of the skirt's front, where the player's camera finds no train; both panels open at su < 0: (fraction of the half width, V, size, points)
GREAT = ([(-0.60, 0.300, 0.176, 8), (-0.08, 0.440, 0.152, 5), (-0.50, 0.110, 0.150, 5), (0.02, 0.170, 0.135, 4)],
         [(-0.64, 0.330, 0.172, 8), (-0.16, 0.200, 0.160, 5), (-0.62, 0.105, 0.148, 5), (-0.20, 0.470, 0.145, 4)])


# the nine great stars of the train's hem: (place along the hem 0..1, V, size, points); they stand clear of the wire stars
GREAT_TRAIN = ((0.175, 0.150, 0.180, 8), (0.285, 0.165, 0.200, 6), (0.365, 0.335, 0.150, 5), (0.505, 0.050, 0.130, 5), (0.455, 0.215, 0.175, 8), (0.560, 0.300, 0.150, 5),
               (0.590, 0.165, 0.185, 5), (0.710, 0.165, 0.205, 8), (0.860, 0.160, 0.180, 5))


def great_train(p):
    """The great stars as fractions of the half width of the whole row, turned edges and all."""
    out = []
    for u, v, q, n in GREAT_TRAIN:
        j = min(range(len(p.row_v)), key=lambda k: abs(p.row_v[k] - v))
        i = len(TURN) + u * (len(p.rows[0]) - 2 * len(TURN) - 1)
        out.append((2 * float(np.interp(i, range(len(p.rows[0])), p.row_cum[j])) / p.row_len[j] - 1, v, q, n))
    return out


def styles():
    cap = U.lay_highlight_cap(0.84)
    st = {}
    cloth = dict(col=main_col(), weave=0.035, weave_period=0.026, diag=True, slub=0.03, mottle=0.08, relief=0.5, edge_light=0.08)
    wear = W.lay_edge_wear(NIGHT_L, 0.022, 0.55, 47)
    princess = [(0.13, 0.0), (0.15, 0.25), (0.22, 0.50), (0.33, 0.70), (0.47, 0.86)]
    st["bodice"] = dict(cloth, density=0.95, layers=[
        lay_nap(0.12, 3), U.lay_linen_folds(0.30, 0.07), U.lay_creases(9, 0.3, 35, 0.14), lay_cords([princess, [(-a, b) for a, b in princess]], 0.0115),
        U.lay_sewn_seams((-0.5, 0.0, 0.5), 0.62, 1.2), N.lay_stars(61, 60, 1.0, 0.052, 0.016, 0.55, 90, 0, size_top=0.9), lay_sheen(), cap])
    sky = dict(cloth, fold_amount=0.42, ridge=0.9)
    st["train"] = dict(sky, density=1.42, layers=[
        N.lay_true_edge("train"),
        lay_nap(0.11, 11), U.lay_linen_folds(0.42, 0.06), N.lay_dusk(13, 0.66, 0.70, DUSK), N.lay_darn(0.33, 0.52, 0.125, 0.25, 3), U.lay_sewn_seams((-0.52, -0.18, 0.18, 0.52), 0.66, 1.15), U.lay_creases(12, 0.35, 41, 0.18),
        W.lay_road_dust(0.12, 0.16, 45, MUD), N.lay_stars(23, 2800, 1.0, 0.140, 0.026, 3.0, 15800, 11, great=great_train, bare=((0.33, 0.52, 0.17),), on="train", halo=1.7, bent=1.45), N.lay_hem_braid(), wear, N.lay_threadbare(71, 0.10, 0.65), lay_sheen(), cap])
    for k, sd in enumerate(("Left", "Right")):
        st["skirt_" + sd] = dict(sky, density=1.12, layers=[
            N.lay_true_edge("skirt_" + sd),
            lay_nap(0.11, 17 + k), U.lay_linen_folds(0.36, 0.07), N.lay_dusk(19 + 6 * k, 0.60, 0.65, DUSK), *([N.lay_darn(0.22, 0.48, 0.095, -0.3, 5)] if k else []), U.lay_sewn_seams((-0.35 + 0.7 * k,), 0.66, 1.15), U.lay_creases(7, 0.4, 43 + k, 0.17),
            W.lay_road_dust(0.12, 0.16, 49 + k, MUD), N.lay_stars(31 + 8 * k, 770, 1.0, 0.125, 0.026, 2.7, 3600, 4, halo=1.4, great=GREAT[k], bare=((0.22, 0.48, 0.13),) if k else (), on="skirt_" + sd), N.lay_hem_braid(), lay_edge_cord(-1), wear, N.lay_threadbare(73 + k, 0.08, 0.65),
            lay_sheen(), cap])
    sil = dict(col=VIOLET_D, weave=0.0, mottle=0.10, relief=0.35, fold_amount=0.40, ridge=0.7, edge_light=0.05)
    st["lining"] = dict(sil, col=SKIRT_LINING, fold_amount=0.26, layers=[N.lay_damask(5, 0.30, 0.14), W.lay_road_dust(0.3, 0.14, 51, MUD), N.lay_hem_braid(0.05, GOLD, 9), cap])
    st["train_lining"] = dict(sil, col=TURNED, density=0.8, layers=[
        N.lay_true_edge("train"),
        N.lay_damask(4, 0.24, 0.22, 0.2, 1.1, on="train"), U.lay_linen_folds(0.30, 0.10), W.lay_road_dust(0.3, 0.18, 51, MUD), lay_turned_work(), N.lay_hem_braid(0.05, GOLD, 9, True), N.lay_threadbare(75, 0.07, 0.5, "#9A8BB0", True), lay_sheen(None, 0.10), cap])
    st["puff"] = dict(cloth, fold_amount=0.40, ridge=0.8, density=1.0, layers=[
        lay_nap(0.12, 21), U.lay_linen_folds(0.12, 0.06), N.lay_stars(63, 46, 1.0, 0.045, 0.016, 0.2, 60, 0, size_top=1.0), lay_panes(10), lay_sheen(), cap])
    st["band"] = dict(col=CORSET, weave=0.0, mottle=0.1, relief=0.5, density=1.0, layers=[
        lay_cords([[(-1, 0.30), (1, 0.30)], [(-1, 0.74), (1, 0.74)]], 0.011), cap])
    st["collar"] = dict(cloth, density=1.05, layers=[lay_nap(0.12, 25), N.lay_stars(65, 40, 1.0, 0.040, 0.016, 0.3, 50, 0, size_top=1.0), lay_cords([[(-1, 0.93), (1, 0.93)]], 0.012), cap])
    lawn = dict(col=LAWN, weave=0.03, weave_period=0.022, slub=0.05, mottle=0.06, relief=0.5, edge_light=0.05)
    ruff = dict(lawn, col="#FFEDC0", mottle=0.04, fold_amount=0.32, ridge=0.25, layers=[lay_ruff_lace(), cap])
    st["lace"], st["lace_in"] = dict(ruff, density=1.35), ruff
    st["sleeve"] = dict(lawn, fold_amount=0.14, ridge=0.4, density=1.0, layers=[
        U.lay_linen_folds(0.11, 0.05), lay_cross_folds((0.445, 0.545, 0.645, 0.745)), lay_smock(), cap])
    crm = dict(col=CREAM, weave=0.03, weave_period=0.022, slub=0.05, mottle=0.08, relief=0.5, edge_light=0.06)
    st["front"] = dict(crm, density=1.25, layers=[
        U.lay_linen_folds(0.10, 0.06), lay_quilt(), Q.lay_edge(GOLD, 0.020, 0.95, bottom=False), Q.lay_grime("#7A6A50", 0.2, 0.3, 27), cap])
    st["panel"] = dict(crm, fold_amount=0.40, ridge=0.5, density=1.35, layers=[
        U.lay_linen_folds(0.16, 0.07), U.lay_creases(6, 0.3, 53, 0.12), lay_panel_pleats(), lay_panel_gold(), Q.lay_grime("#7C776E", 0.16, 0.30, 55), Q.lay_edge(GOLD, 0.024, 0.95), lay_panel_hem(), cap])
    st["panel_in"] = dict(crm, col="#A9A6A0", layers=[Q.lay_edge(GOLD, 0.03, 0.8)])
    tr = dict(col=TROUSER, weave=0.06, weave_period=0.028, diag=True, mottle=0.09, relief=0.4)
    st["trousers"] = dict(tr, density=0.8, layers=[U.lay_linen_folds(0.16, 0.10), U.lay_creases(8, 0.5, 21, 0.18), U.lay_sewn_seams((-0.5, 0.5), 0.6, 1.2), cap])
    st["trousers_seat"] = dict(tr, density=0.5, layers=[U.lay_linen_folds(0.16, 0.08)])
    # the corset
    ev = [(z - 0.30) / 0.95 for z in (0.42, 0.55, 0.68, 0.81, 0.94, 1.07)]
    st["corset"] = dict(kind="leather", col=CORSET, density=1.35, layers=[
        lay_sprigs(), lay_bones((112.0, 135.0, 160.0, 185.0, 210.0, 235.0, 250.0, 290.0, 305.0, 330.0, 355.0, 20.0, 45.0, 68.0)),
        lay_eyelets([(270.0, ev, lambda v: 9.5), (90.0, [(z - 0.27) / 1.0 for z in (0.40, 0.54, 0.68, 0.82, 0.96, 1.10)], lambda v: lerp(8.0, 13.0, v))]),
        lay_cords([[(-1, 0.965), (1, 0.965)], [(-1, 0.035), (1, 0.035)]], 0.014), U.lay_scuffs(0.16, 33, CORSET_L), N.lay_threadbare(79, 0.085, 0.80, "#9A88AC", top=True, off_back=True), cap])
    rib = dict(col=VIOLET, weave=0.0, mottle=0.08, relief=0.3, edge_light=0.18)
    st["ribbon"] = dict(rib, density=1.0, layers=[lambda cv: cv.mul(0.80 + 0.30 * np.abs(np.sin(cv.V * math.pi * 2.5 + 0.4)) + 0.10 * np.sin(cv.U * 25)), Q.lay_edge(VIOLET_L, 0.012, 0.8, bottom=False)])
    st["bow"] = dict(rib, density=1.2, layers=[lay_loop(), Q.lay_edge(GOLD, 0.014, 0.85)])
    st["ribbon_end"] = dict(rib, density=1.0, layers=[U.lay_linen_folds(0.07, 0.14), Q.lay_edge(GOLD, 0.012, 0.8)])
    st["ribbon_in"] = dict(rib, col=VIOLET_D, density=0.6, layers=[lambda cv: cv.mul(0.85 + 0.25 * np.sin(cv.U * 40))])
    st["sash"] = dict(sil, col=VIOLET, density=1.0, layers=[
        N.lay_damask(8, 0.24, 0.16), U.lay_linen_folds(0.09, 0.16), N.lay_stars(69, 26, 1.0, 0.040, 0.014, 0.4, 40, 0, size_top=1.0), Q.lay_edge(GOLD, 0.014, 0.9, bottom=False), lay_sheen(None, 0.2), cap])
    # trinkets
    brass = dict(kind="brass", col=GOLD, patina=0.30)
    st["gold"] = dict(brass, density=1.8, layers=[lay_button])
    st["star_gold"] = dict(brass, col=GOLD_L, density=1.3, layers=[lay_star_metal])
    st["star_link"] = dict(brass, density=1.5, layers=[lay_star_metal])
    st["belt_chain"] = st["chainlinks"] = dict(brass, layers=[U.engrave_links()])
    st["cord"] = dict(brass, col="#B8965A", density=1.2, layers=[lambda cv: cv.mul(0.70 + 0.5 * (np.sin(2 * math.pi * (cv.U + cv.V * 9)) > 0))])
    st["stone"] = dict(col=VIOLET, weave=0.0, mottle=0.1, density=1.8, layers=[lambda cv: mix(cv, np.exp(-(((cv.U - 0.3) / 0.12) ** 2 + ((cv.V - 0.7) / 0.2) ** 2)) * 0.8, "#C6B8DA", False)])
    st["fan"] = dict(col="#39335A", weave=0.0, mottle=0.08, relief=0.3, fold_amount=0.30, density=1.5, layers=[lay_fan])
    st["bone"] = dict(col="#BBAA88", weave=0.0, mottle=0.14, density=1.3, layers=[lambda cv: mix(cv, np.clip(noise(cv, 0.03, 4), 0, 1) * 0.5, "#7D6A4E", False)])
    st["fan_sticks"] = dict(col="#BBAA88", weave=0.0, mottle=0.1, density=1.3, layers=[lambda cv: cv.mul(np.where(np.abs(((cv.U * 6) % 1) - 0.5) > 0.34, 0.30, 1.0))])
    st["tassel"] = dict(col=VIOLET, weave=0.0, mottle=0.08, density=1.3, layers=[lambda cv: cv.mul(np.where(cv.V > 0.36, 1 + 0.34 * np.sin(cv.U * 2 * math.pi * 12), 1 - 0.3 * (cv.V > 0.24)))])
    st["spool"] = dict(col="#C9AF6C", weave=0.0, mottle=0.05, density=1.6, layers=[
        lambda cv: cv.mul(0.80 + 0.30 * np.sin(cv.V * 2 * math.pi * 16 + cv.U * 3)), lambda cv: mix(cv, ((cv.V < 0.24) | (cv.V > 0.76)) * 1.0, "#6B4A34", False)])
    # leather
    st["boot"] = dict(kind="leather", col=BOOT, layers=[U.lay_scuffs(0.24, 65, "#7A6A6C"), W.lay_road_dust(0.40, 0.42, 81, MUD)])
    st["boot_shaft"] = dict(kind="leather", col=BOOT, density=0.9, layers=[U.lay_scuffs(0.22, 67, "#7A6A6C"), U.lay_creases(9, 0.6, 68, 0.2), U.lay_sewn_seams((0.0,), 0.5, 1.4)])
    st["boot_cuff"] = dict(kind="leather", col=BOOT_TOP, layers=[U.lay_scuffs(0.20, 70, "#8E7A78"), Q.lay_stitches("#B7A08A", 0.030)])
    st["glove"] = dict(kind="leather", col=KID, density=0.95, layers=[
        U.lay_scuffs(0.14, 45, "#93839A"), U.lay_creases(10, 0.6, 46, 0.18), Q.lay_edge(GOLD, 0.014, 0.8, bottom=False, top=True),
        lay_cords([[(q, 0.12), (q, 0.34)] for q in (0.38, 0.48, 0.58)], 0.007, "#463A4E")])
    for v in st.values():
        v.setdefault("layers", [])
    return st


def lay_loop():
    """The bow's loop: gathers running out of the knot and the dusk inside the loop."""
    def f(cv):
        k = np.clip(1 - cv.V / 0.75, 0, 1)
        cv.mul(1 + 0.45 * k * np.sin(np.clip(cv.su / np.maximum(cv.half, 0.02), -1, 1) * 9.0 + 0.6))
        cv.mul(1 - 0.45 * np.exp(-(((cv.V - 0.60) / 0.20) ** 2 + (cv.su / 0.050) ** 2)))
        cv.mul(0.80 + 0.28 * np.clip(cv.V / 0.3, 0, 1))
    return f


def lay_edge_cord(side, off=0.030, w=0.016, top=1.0):
    """A gold cord along the panel's front edge."""
    def f(cv):
        d = np.where(side * cv.su > 0, cv.edge, 9.0)
        m = np.clip((w - np.abs(d - off)) / (w * 0.45), 0, 1)
        tw = 0.72 + 0.48 * (np.sin(cv.sv * 2 * math.pi / 0.030) > 0)
        cv.img = cv.img * (1 - m[..., None]) + P.hexf(GOLD)[None, None, :] * tw[..., None] * m[..., None]
        cv.mul(1 - 0.32 * np.exp(-((d - off - w * 1.4) / 0.016) ** 2))
        cv.hgt = np.maximum(cv.hgt, m * 0.9)
    return f


def lay_quilt(cell=0.105):
    """The front's quilting: a slanted net of stitches, a tiny gold bead where they cross here and there."""
    def f(cv):
        a, b = (cv.su + cv.sv) / cell, (cv.su - cv.sv) / cell
        fa, fb = np.abs(a - np.round(a)), np.abs(b - np.round(b))
        d = np.minimum(fa, fb)
        cv.mul(1 - 0.17 * np.exp(-(d / 0.07) ** 2) + 0.05 * np.clip(d * 2, 0, 1))
        cv.hgt = cv.hgt - 0.35 * np.exp(-(d / 0.08) ** 2)
        k = np.clip((0.10 - np.hypot(fa, fb)) / 0.04, 0, 1) * (noise(cv, 0.16, 9) > -0.1)
        mix(cv, k * 0.9, GOLD, False)
        cv.hgt = np.maximum(cv.hgt, k * 0.6)
    return f


# ---------------------------------------------------------------------------------------------------------------
# outfit


HORSE = ((0, -0.2, -1.10), (0.66, 1.5, 0.70))  # its withers under the rider: an ellipsoid (centre, half axes)
ALL_POSES = ("rest", "walk", "run", "run2")
LEGS = ("LeftUpperLeg", "RightUpperLeg", "LeftLowerLeg", "RightLowerLeg")


def skinned(p, mats):
    """The grid piece's points in a pose (skinned like in the game)."""
    wt = p.weights if callable(p.weights) else U.w_fixed({p.weights: 1.0})
    return [[K.deform(q, wt(q), mats) for q in row] for row in p.rows]


def leg_frames(body, legs_, poses, seat=False):
    """Per pose (its name, the trousers' tree, the bones' matrices); seat: with a horse's back under the rider."""
    frames = []
    for pose, (_, mats) in zip(poses, K.pose_frames(body, (), poses)):
        vs, fs = [], []
        for p in legs_:
            C, n = len(p.rows[0]), len(vs)
            vs += [q for row in skinned(p, mats) for q in row]
            fs += [(n + j * C + i, n + j * C + (i + 1) % C, n + (j + 1) * C + (i + 1) % C, n + (j + 1) * C + i) for j in range(len(p.rows) - 1) for i in range(C)]
        if seat and pose == "sit":
            n, N1, N2 = len(vs), 24, 12
            c, r = HORSE
            for j in range(N2 + 1):
                b = math.pi * (j / N2 - 0.5)
                for i in range(N1):
                    a = 2 * math.pi * i / N1
                    vs.append(Vector((c[0] + r[0] * math.cos(a) * math.cos(b), c[1] + r[1] * math.sin(a) * math.cos(b), c[2] + r[2] * math.sin(b))))
            fs += [(n + j * N1 + i, n + j * N1 + (i + 1) % N1, n + (j + 1) * N1 + (i + 1) % N1, n + (j + 1) * N1 + i) for j in range(N2) for i in range(N1)]
        frames.append((pose, BVHTree.FromPolygons(vs, fs), mats))
    return frames


def dips(panel, frame, margin, S=4):
    """How deep each point of the apron (and the cloth round it, S x S samples to a quad) lies under the trousers in a pose."""
    pose, bvh, mats = frame
    R, C = len(panel.rows), len(panel.rows[0])
    g, wt = skinned(panel, mats), panel.weights
    fwd = [[(K.deform(q - Y, wt(q), mats) - K.deform(q, wt(q), mats)).normalized() for q in row] for row in panel.rows]
    need, deep = np.zeros((R, C)), 0.0
    for j in range((R - 1) * S + 1):
        for i in range((C - 1) * S + 1):
            a, b = min(j // S, R - 2), min(i // S, C - 2)
            s, t = j / S - a, i / S - b
            q = g[a][b] * ((1 - s) * (1 - t)) + g[a][b + 1] * ((1 - s) * t) + g[a + 1][b] * (s * (1 - t)) + g[a + 1][b + 1] * (s * t)
            d = fwd[a + round(s)][b + round(t)]
            o, low = q - d * margin, 0.0  # out through the front of the trousers, the way the cloth is moved
            for _ in range(4):
                h, n, _, _ = bvh.ray_cast(o, d, 0.30)
                if h is None:
                    break
                if n.dot(d) > 0.05:
                    low = (h - q).dot(d) + margin
                o = h + d * 1e-4
            if low > 0:
                deep = max(deep, low - margin)
                for jj, ii, k in ((a, b, (1 - s) * (1 - t)), (a, b + 1, (1 - s) * t), (a + 1, b, s * (1 - t)), (a + 1, b + 1, s * t)):
                    if k > 0.15:
                        need[jj, ii] = max(need[jj, ii], low * min(1.0, k * 1.6))
    return need, deep


def drape(body, panel, legs_, margin=0.030):
    """The apron's weights, found and not guessed: every point starts hung from the hips as far as APRON lets it, so in the
    saddle the cloth falls straight down; where it would fall into a thigh (or a knee in the stride, or the horse's back)
    its share of the thighs grows until it lies on them. So it is laid over the legs and sinks between them."""
    frames = leg_frames(body, legs_, ALL_POSES + ("sit", "up"), True)
    R, C = len(panel.rows), len(panel.rows[0])
    hang = np.array([[apron_hang(q) for q in row] for row in panel.rows])
    key = {(round(q.x, 5), round(q.z, 5)): (j, i) for j, row in enumerate(panel.rows) for i, q in enumerate(row)}

    def weights(q):
        return apron_w(q, float(hang[key[(round(q.x, 5), round(q.z, 5))]]))
    panel.weights = weights
    arm_ = np.array([[max(0.35, 1.3 * -min(0.0, q.z - 0.1)) for q in row] for row in panel.rows])
    for turn_ in range(40):
        need = np.max([dips(panel, f, margin, 3)[0] for f in frames], axis=0)
        need = np.maximum(need, need[:, ::-1])
        if need.max() < 4e-3:
            break
        hang = np.clip(hang - 0.30 * np.minimum(need, 0.12) / arm_, 0.0, 1.0)
        for _ in range(2):  # no point hangs alone: a soft cloth, not a dented one
            e = np.pad(hang, 1, mode="edge")
            hang = np.minimum(hang, (e[1:-1, :-2] + e[1:-1, 2:] + e[:-2, 1:-1] + e[2:, 1:-1]) / 4 + 0.05)
    print("  apron hung from the hips: hem", np.round(hang[0, :C // 2 + 1], 2), " middle", np.round(hang[:, C // 2], 2))


def off_legs(body, panel, legs_, poses, margin=0.028, most=0.17):
    """Moves the apron forward until, in every pose, its cloth (four samples to a quad's side, not only its corners) lies
    `margin` off the trousers. Returns the deepest dip left per pose."""
    frames = leg_frames(body, legs_, poses)
    R, C = len(panel.rows), len(panel.rows[0])
    moved = np.zeros((R, C))
    left = {}
    for turn_ in range(14):
        need = np.zeros((R, C))
        left = {}
        for f in frames:
            n, left[f[0]] = dips(panel, f, margin)
            need = np.maximum(need, n)
        need = np.minimum(need, np.clip(most - moved, 0, None))
        if need.max() < 1e-3:
            break
        want = moved + need
        want = np.maximum(want, want[:, ::-1])  # the same on both sides, and in a soft swell: single points would crease it
        for _ in range(3):
            e = np.pad(want, 1, mode="edge")
            want = np.maximum(want, (e[1:-1, :-2] + e[1:-1, 2:] + e[:-2, 1:-1] + e[2:, 1:-1]) / 4)
        for j in range(R):  # at the waist it stays under the corset and the belt
            want[j] = np.minimum(want[j], 0.05 * ss(0.44, 0.12, panel.rows[j][C // 2].z) + 9 * ss(0.10, -0.12, panel.rows[j][C // 2].z))
            if j < R - 1:  # and no lower than its middle does the swell grow: the hem would stand out like a beak
                want[j] = np.minimum(want[j], lerp(most, HEM_MOST, ss(-0.30, -0.75, panel.rows[j][C // 2].z)))
        need, moved = np.maximum(want - moved, 0), np.maximum(want, moved)
        for j in range(R):
            for i in range(C):
                panel.rows[j][i].y -= float(need[j, i])
    print("  apron off the legs: most", round(float(moved.max()), 3), " deepest left", {k: round(v, 3) for k, v in left.items()})
    return left


def under_skirt(panel, skirts, gap=0.030):
    """The apron's sides go back behind the skirt's front edges (off_legs moves them forward, where the skirt hides the leg anyway)."""
    trees = []
    for p in skirts:
        C = len(p.rows[0])
        trees.append(BVHTree.FromPolygons([q for row in p.rows for q in row], [(j * C + i, j * C + i + 1, (j + 1) * C + i + 1, (j + 1) * C + i) for j in range(len(p.rows) - 1) for i in range(C - 1)]))
    for row in panel.rows:
        for q in row:
            for dx in (0.0, 0.03, -0.03):
                for t in trees:
                    h = t.ray_cast(Vector((q.x + dx, -3, q.z)), Y)[0]
                    if h and h.y < 0:
                        q.y = max(q.y, h.y + gap)


def fit_panel(body, panel, al):
    drape(body, panel, [al["trousers_Left"], al["trousers_Right"]])
    moved = K.push_out_body(panel.rows, K.pose_frames(body, ("LowerTorso",) + LEGS, ALL_POSES + ("up",)), panel.weights, -Y, reach=0.22, tol=0.022)
    print("  panel: points moved", moved)
    off_legs(body, panel, [al["trousers_Left"], al["trousers_Right"]], ALL_POSES + ("sit", "up"))
    under_skirt(panel, [al["skirt_Left"], al["skirt_Right"]])


def outfit(body):
    K.CFG["glow"], K.CFG["neon"] = [], []
    base, bod, sk = legs(), bodice(), skirt()
    al = {p.name: p for p in base + bod + sk}

    def rad(q):
        return Vector((q.x, q.y, 0)).normalized()

    def fit(p, parts, out_dir, reach, tol, poses=ALL_POSES):
        wt = p.weights if callable(p.weights) else U.w_fixed({p.weights: 1.0})
        print(f"  {p.name}: points moved", K.push_out_body(p.rows, K.pose_frames(body, parts, poses), wt, out_dir, reach=reach, tol=tol))
    for sd, sx in (("Left", 1.0), ("Right", -1.0)):
        # away from the arm, not from the torso: at rest its inner side goes into the corset, and in the run no skin shows
        fit(al["sleeve_" + sd], (sd + "UpperArm", sd + "LowerArm"), lambda q, sx=sx: Vector((q.x - sx * 0.955, q.y, 0)).normalized(), 0.12, -0.010)
        fit(al["trousers_" + sd], ("LowerTorso", sd + "UpperLeg", sd + "LowerLeg"),
            lambda q, sx=sx: Vector((q.x - sx * 0.34, q.y, 0)).normalized(), 0.12, -0.016, ALL_POSES + ("sit", "up"))
        fit(al["skirt_" + sd], ("LowerTorso", sd + "UpperLeg", sd + "LowerLeg", sd + "Foot"), rad, 0.30, 0.0, ALL_POSES + ("sit", "up"))
    for sd, sx in (("Left", 1.0), ("Right", -1.0)):  # between the knees the trousers stay inside the flattened boot cuffs
        for q in [q for row in al["trousers_" + sd].rows for q in row]:
            over = 0.335 - 0.268 - sx * q.x
            if over > 0 and q.z < -1.0:
                q.x += sx * over * ss(-1.0, -1.18, q.z)
    fr = al["frill"]
    own = [[q.copy() for q in row] for row in fr.rows]
    fit(fr, ("Head",), rad, 0.12, -0.012, ("rest",))
    for row, old in zip(fr.rows, own):  # off the head by even steps: pushed point by point the waves of its edge broke
        need = np.array([(q - o).length for q, o in zip(row, old)])
        need = np.max([np.roll(need, k) for k in range(-4, 5)], axis=0)
        need = sum(np.roll(need, k) for k in range(-4, 5)) / 9
        row[:] = [o + rad(o) * float(k) for o, k in zip(old, need)]
    fit(al["bodice"], ("UpperTorso", "LeftUpperArm", "RightUpperArm"), lambda q: Vector((-math.copysign(1, q.x), 0, 0)), 0.16, 0.01)
    fit(al["bodice"], ("UpperTorso",), rad, 0.10, 0.004, ("rest",))
    fit(al["trousers_seat"], ("LowerTorso",) + LEGS, rad, 0.12, 0.008)
    boots = boots_gloves(body)
    fit_panel(body, al["panel"], al)
    tr = train()
    fit(tr, ("LowerTorso",) + LEGS + ("LeftFoot", "RightFoot"), lambda q: Vector((q.x * 0.3, 1, 0)).normalized(), 0.30, 0.0)
    cor, _ = corset()
    bel = belt(tr)
    pcs = base + bod + sk + [tr] + train_stars(tr) + cor + bow(tr, [tr, cor[0], bel[0]]) + bel + fan() + chatelaine() + shoulder() + boots
    for p in pcs:
        p.measure()
        if p.double and callable(p.weights):
            p.weights = Q.shell_weights(p)
    return pcs


TITLES = {"v1a": "Gwiezdna suknia v1a - szeroki tren w faldach, oba brzegi wywiniete fioletowa podszewka",
          "v1b": "Gwiezdna suknia v1b - tren podpiety gwiazda na prawym biodrze, jedna skosna kaskada fioletu",
          "v2": "Gwiezdna suknia v2 - tren z haftem gwiazd gestniejacym ku dolowi, sznurowany gorset, pas z gwiezdnych ogniw",
          "v4": "Gwiezdna suknia v4 - tren z haftem gwiazd gestniejacym ku dolowi, sznurowany gorset, plisowana kryza, przetarcia i cery",
          "v5": "Gwiezdna suknia v5 - tren jak nocne niebo: ciemne sukno do samego rabka, gestniejace gwiazdy, wywiniecia ze wzorem i szwem",
          "v6": "Gwiezdna suknia v6 - tren jak nocne niebo: wielkie gwiazdy na czystym ciemnym suknie, panel lezacy na udach w siodle",
          "v7": "Gwiezdna suknia v7 - panel opada miekko miedzy uda w siodle, rabek trenu w luku, gwiazdy po bokach trenu bez rozciagniecia",
          "v3": "Gwiezdna suknia v3 - tren z haftem gwiazd gestniejacym ku dolowi, sznurowany gorset, pas z gwiezdnych ogniw"}
LAYER_NAMES = {
    "L1_Spodnie": "spodnie",
    "L2_Stanik": "granatowy stanik zapiety pod szyje, kremowy przod ze zlotymi guzikami, bufki, rekawy z batystu, kryza",
    "L3_Spodnica": "dwa pola spodnicy (po jednym na noge), kremowo-zloty panel miedzy nimi",
    "L4_Tren": "tren z wywinietymi brzegami, naszyte gwiazdy ze zlotego drutu",
    "L5_Gorset": "sznurowany gorset, kokarda, pas z gwiezdnych ogniw, wachlarz, nozyczki, szpulka i iglica, szarfa ze spinka-gwiazda",
    "L6_Buty": "buty, dlugie rekawiczki z guzikami, bransoleta z gwiazdek"}


# build


SHOTS = {
    "sits": ("sit", 90, 0.45, 6.9, 0.2), "sitb": ("sit", 155, 0.45, 6.9, 0.2), "ups": ("up", 90, 0.45, 6.9, 0.2), "downs": ("down", 90, 0.45, 6.9, 0.2),
    "zback": ("rest", 180, 1.0, 2.9, 0.25), "ztrain": ("rest", 180, -1.0, 4.0, 0.5), "ztr2": ("rest", 150, -0.9, 3.6, 0.3), "zfront": ("rest", 0, 1.0, 2.9, 0.1),
    "zhipl": ("rest", 50, 0.0, 2.2, 0.15), "zhipr": ("rest", -65, 0.0, 2.2, 0.15), "zlow": ("rest", 0, -0.9, 3.0, 0.1), "walks": ("walk", 90, 0.65, 6.2, 0.18), "walks2": ("walk", -90, 0.65, 6.2, 0.18),  # pose, yaw, centre z, ortho scale, pitch (z of the view direction)
    "front": ("rest", 0, 0.65, 6.2, 0.18), "three": ("rest", -35, 0.65, 6.2, 0.18), "three2": ("rest", 35, 0.65, 6.2, 0.18),
    "side": ("rest", -90, 0.65, 6.2, 0.18), "side2": ("rest", 90, 0.65, 6.2, 0.18),
    "back": ("rest", 180, 0.65, 6.2, 0.18), "back3": ("rest", 145, 0.65, 6.2, 0.18), "back4": ("rest", 215, 0.65, 6.2, 0.18),
    "runf": ("run", -30, 0.65, 6.2, 0.18), "runs": ("run", -90, 0.65, 6.2, 0.18), "runb": ("run", 160, 0.65, 6.2, 0.18),
    "runs2": ("run", 90, 0.65, 6.2, 0.18), "runb2": ("run", 205, 0.65, 6.2, 0.18), "walkb": ("walk", 180, 0.65, 6.2, 0.18),
    "r2b": ("run2", 180, 0.65, 6.2, 0.18), "r2s": ("run2", 90, 0.65, 6.2, 0.18), "r2s2": ("run2", -90, 0.65, 6.2, 0.18), "r2f": ("run2", 0, 0.65, 6.2, 0.18),
    "pcam": ("walk", 165, 0.65, 6.2, 0.70), "zneck": ("rest", 0, 1.9, 2.8, 0.05), "zneckb": ("rest", 180, 1.9, 2.8, 0.3),
    "zchest": ("rest", 25, 1.3, 2.6, 0.12), "zbelt": ("rest", 35, 0.0, 2.4, 0.2), "zbelt2": ("rest", -45, 0.0, 2.4, 0.2),
    "zmant": ("rest", 130, 1.4, 2.6, 0.2), "zmantr": ("run", 90, 1.4, 2.6, 0.2), "zmantf": ("rest", 60, 1.4, 2.6, 0.15), "ztop": ("rest", 180, 1.6, 3.6, 1.6),
    "zhem": ("rest", 170, -1.35, 2.2, 0.35), "zrr": ("run", -90, 1.0, 3.0, 0.15), "zrr2": ("run2", -90, 1.0, 3.0, 0.15), "zrb": ("run", 200, 1.0, 3.2, 0.15), "zrl": ("run", 60, 0.9, 3.2, 0.15), "zrl2": ("run2", 60, 0.9, 3.2, 0.15),
    "rb": ("run", 180, 0.65, 6.2, 0.18), "zrun": ("run", 180, -0.9, 2.8, 0.18), "zrun2": ("run2", 180, -0.9, 2.8, 0.18), "zrunl": ("run", 205, -0.9, 2.8, 0.18),
    "zrunu": ("run", 180, -0.9, 2.8, -0.1), "zbow": ("rest", 90, 0.1, 2.0, 0.15), "zbowb": ("rest", 180, 0.1, 2.0, 0.2), "zbow3": ("rest", 145, 0.1, 2.0, 0.2),
    "bieg 1, tyl": ("run", 180, 0.45, 5.2, 0.18), "bieg 1, tyl z lewej": ("run", 145, 0.45, 5.2, 0.18), "bieg 1, tyl z prawej": ("run", 215, 0.45, 5.2, 0.18),
    "bieg 1, z gory": ("run", 180, 0.45, 5.2, 0.70), "bieg 2, tyl": ("run2", 180, 0.45, 5.2, 0.18), "bieg 2, tyl z lewej": ("run2", 145, 0.45, 5.2, 0.18),
    "bieg 2, tyl z prawej": ("run2", 215, 0.45, 5.2, 0.18), "bieg 2, z gory": ("run2", 180, 0.45, 5.2, 0.70),
    "runs1": ("run", -90, 0.0, 4.0, 0.18), "run31": ("run", -45, 0.0, 4.0, 0.18), "run3l": ("run", 45, 0.0, 4.0, 0.18), "run23": ("run2", 40, 0.0, 4.0, 0.18),
    "zturn": ("rest", 90, -0.9, 2.6, 0.15), "zturn2": ("rest", -90, -0.9, 2.6, 0.15), "zturnb": ("rest", 145, -0.9, 2.6, 0.3), "zturnc": ("rest", 215, -0.9, 2.6, 0.3),
    "zside": ("rest", 0, -0.8, 2.9, 0.15), "zside3": ("rest", -35, -0.8, 2.9, 0.15), "zsider": ("run", 0, -0.5, 2.9, 0.15), "zsidew": ("walk", 0, -0.8, 2.9, 0.15),
    "zpan": ("walk", 0, -0.4, 2.8, 0.15), "zpanr": ("run", 0, -0.4, 2.8, 0.15), "zpan0": ("rest", 0, -0.4, 2.8, 0.15), "zpan3": ("run", -35, -0.4, 2.8, 0.15), "zpan32": ("run2", 35, -0.4, 2.8, 0.15), "zpanw3": ("walk", -35, -0.4, 2.8, 0.15), "zpanu": ("up", 35, -0.4, 2.8, 0.15), "zpans": ("sit", 25, -0.4, 2.8, 0.15),
    "walkf": ("walk", 0, 0.65, 6.2, 0.18), "runf0": ("run", 0, 0.65, 6.2, 0.18), "walk3": ("walk", -35, 0.65, 6.2, 0.18), "run3": ("run", -35, 0.65, 6.2, 0.18),
    "zknee": ("run", -35, -0.6, 1.8, 0.10), "zknee2": ("run2", 35, -0.6, 1.8, 0.10), "zturns": ("rest", 60, -0.7, 1.7, 0.2),
    "zhand": ("rest", -80, 0.1, 1.6, 0.1),
    "siodlo, przod": ("sit", 0, 0.45, 5.6, 0.18), "siodlo, 3/4": ("sit", 38, 0.45, 5.6, 0.22), "siodlo, bok": ("sit", 90, 0.45, 6.4, 0.18), "siodlo, tyl": ("sit", 180, 0.45, 5.6, 0.30),
    "zsitu": ("sit", 0, -0.35, 2.9, 0.8), "zsitl": ("sit", 60, -0.35, 2.9, 0.6), "zsitr": ("sit", -60, -0.35, 2.9, 0.6),
    "zsit": ("sit", 0, -0.35, 2.9, 0.35), "zsit3": ("sit", 40, -0.35, 2.9, 0.25), "zsit4": ("sit", -40, -0.35, 2.9, 0.45), "zsits": ("sit", 90, -0.35, 2.9, 0.1),
}
RUN_BEHIND = tuple(f"bieg {k}, {v}" for k in (1, 2) for v in ("tyl", "tyl z lewej", "tyl z prawej", "z gory"))
SADDLE = ("siodlo, przod", "siodlo, 3/4", "siodlo, bok", "siodlo, tyl")


def turn(arm, bone, m):
    b = arm.data.bones[bone].matrix_local.to_3x3()
    arm.pose.bones[bone].matrix_basis = (b.inverted() @ m.to_3x3() @ b).to_4x4()


def rot(axis, deg):
    return Matrix.Rotation(math.radians(deg), 3, axis)


def set_pose(body, name):
    """The kit's poses, "run2" (the other half of the stride), "sit" (in the saddle), "up" and "down" (on stairs)."""
    if name in ("sit", "up", "down"):
        ZK.set_pose(body, "rest")
        arm = body.arm
        for side, sx in (("Left", 1.0), ("Right", -1.0)):
            if name == "sit":
                turn(arm, side + "UpperLeg", rot("Z", 30 * sx) @ rot("X", -68))
                turn(arm, side + "LowerLeg", rot("X", 62))
                turn(arm, side + "UpperArm", rot("X", -22))
                turn(arm, side + "LowerArm", rot("X", -52))
            else:
                fwd = side == "Left"
                turn(arm, side + "UpperLeg", rot("X", (-52 if fwd else 6) if name == "up" else (-24 if fwd else -8)))
                turn(arm, side + "LowerLeg", rot("X", (56 if fwd else 6) if name == "up" else (10 if fwd else 36)))
                turn(arm, side + "UpperArm", rot("X", 18 if fwd else -20))
                turn(arm, side + "LowerArm", rot("X", -18))
        ZK.swing_cape(body, name)
        return
    ZK.set_pose(body, "run" if name == "run2" else name)
    if name == "run2":
        pb = body.arm.pose.bones
        for limb in ("UpperLeg", "LowerLeg", "UpperArm", "LowerArm"):
            a, b = pb["Left" + limb], pb["Right" + limb]
            a.matrix_basis, b.matrix_basis = b.matrix_basis.copy(), a.matrix_basis.copy()
        bpy.context.view_layer.update()


def props(kind):
    """Stand-ins for the train's board: a horse's back or a flight of stairs (rise 0.5, tread 0.9)."""
    out = []
    m = bpy.data.materials.new("prop")
    m.use_nodes = True
    m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.12, 0.085, 0.06, 1) if kind == "sit" else (0.20, 0.20, 0.21, 1)
    if kind == "sit":
        for c, r_ in (HORSE, ((0, 1.35, -1.10), (0.74, 1.05, 0.74))):
            bpy.ops.mesh.primitive_uv_sphere_add(radius=1, location=c, segments=32, ring_count=20)
            ob = bpy.context.object
            ob.scale = r_
            bpy.ops.object.shade_smooth()
            out.append(ob)
    else:
        for k in range(-5, 5):
            top = cialo_b.GROUND + 0.5 * k
            y = (-0.9 * k if kind == "up" else 0.9 * k) + (0.05 if kind == "up" else 0.0)
            bpy.ops.mesh.primitive_cube_add(size=1, location=(0, y, top - 1.0))
            ob = bpy.context.object
            ob.scale = (3.6, 0.9, 2.0)
            out.append(ob)
    for ob in out:
        ob.data.materials.append(m)
    return out


def step_top(kind, y):
    """The height of the stairs of props() at y."""
    return cialo_b.GROUND + 0.5 * max(-5, min(4, round((-(y - 0.05) if kind == "up" else y) / 0.9)))


def train_board(body, objs, path):
    """vN_tren.png: the train at rest, running, in the saddle and on the stairs; every picture says how high over the
    soles its lowest point is."""
    cam = K.setup_scene((440, 520), 24)
    ims, low = [], {}
    tr = next(o for o in objs if o.name.startswith("L4_"))
    for pose, yaw, lab in (("rest", 90, "spoczynek"), ("rest", 150, "spoczynek"), ("run", 90, "bieg"), ("run2", 150, "bieg, drugi krok"),
                           ("sit", 90, "w siodle"), ("sit", 155, "w siodle"), ("up", 90, "schody w gore"), ("down", 90, "schody w dol")):
        K.set_pose(body, pose)
        pr = props(pose) if pose in ("sit", "up", "down") else []
        ev = tr.evaluated_get(bpy.context.evaluated_depsgraph_get())
        me = ev.to_mesh()
        pts = [ev.matrix_world @ v.co for v in me.vertices]
        zs = min(q.z - (step_top(pose, q.y) - cialo_b.GROUND if pose in ("up", "down") else 0.0) for q in pts)
        ev.to_mesh_clear()
        low[pose] = round(zs - cialo_b.GROUND, 3)
        cam.data.ortho_scale = 6.9
        y = math.radians(yaw)
        d = Vector((math.sin(y), -math.cos(y), 0.22)).normalized()
        cam.location = Vector((0, 0.75, 0.45)) + d * 14
        cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
        ims.append(K.label(K.render_to(path + ".t.png"), lab + (f", najnizej {low[pose]:.2f} nad " + ("stopniem" if pose in ("up", "down") else "podeszwa") if pose != "sit" else "")))
        for ob in pr:
            bpy.data.objects.remove(ob, do_unlink=True)
    K.set_pose(body, "walk")
    ev = tr.evaluated_get(bpy.context.evaluated_depsgraph_get())
    me = ev.to_mesh()
    low["walk"] = round(min((ev.matrix_world @ v.co).z for v in me.vertices) - cialo_b.GROUND, 3)
    ev.to_mesh_clear()
    K.set_pose(body, "rest")
    sheet = Image.new("RGB", (440 * 4, 520 * 2))
    for i, im in enumerate(ims):
        sheet.paste(im, (440 * (i % 4), 520 * (i // 4)))
    sheet.save(path)
    print("  TRAIN lowest over the soles", low)
    return low


def quick_shots(body, path, names, columns=4):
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
        pr = props(pose) if pose == "sit" else []
        ims.append(K.label(K.render_to(path + ".t.png"), nm))
        for ob in pr:
            bpy.data.objects.remove(ob, do_unlink=True)
    K.set_pose(body, "rest")
    n = min(columns, len(ims))
    sheet = Image.new("RGB", (440 * n, 600 * math.ceil(len(ims) / n)))
    for i, im in enumerate(ims):
        sheet.paste(im, (440 * (i % n), 600 * (i // n)))
    sheet.save(path)


_shoot = K.shoot


def shoot_train(cam, view, tmp, centre=None):
    """The kit's views, stepped back so that the train stays in the picture."""
    cam.data.ortho_scale = 7.6
    return _shoot(cam, view, tmp, Vector((0, 0.85, 0.55)))


def paint(pcs, density, mask=True):
    """(albedo, height, dye mask): the mask from painting again with two greys as the night blue: where only the night blue moved,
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


BIG = ("bodice", "sleeve_", "puff_", "band_", "front", "collar", "frill", "skirt_", "panel", "train", "corset", "sash", "bow_", "fan", "trousers_", "glove_", "boot_shaft", "boot_cuff",
       "belt_chain")


def check_layers(body, objs):
    """Cloth through cloth: pairs of pieces whose triangles cut each other in the rest, the walk and the run (pieces
    sewn or pinned together on purpose are left out)."""
    sewn = ({"bodice", "sleeve"}, {"bodice", "puff"}, {"puff", "sleeve"}, {"puff", "band"}, {"band", "sleeve"}, {"bodice", "front"}, {"bodice", "collar"}, {"collar", "frill"},
            {"front", "collar"}, {"front", "corset"}, {"bodice", "corset"}, {"bodice", "skirt"}, {"corset", "sash"}, {"corset", "bow"}, {"train", "corset"}, {"train", "bodice"},
            {"skirt", "corset"}, {"panel", "corset"}, {"panel", "bodice"}, {"sleeve", "glove"}, {"trousers", "boot"}, {"train", "bow"}, {"bodice", "sash"}, {"front", "panel"},
            {"sash", "puff"}, {"bodice", "trousers"}, {"collar", "sash"})

    def fam(n):
        return n.split("_")[0]

    def joined(a, b):
        return fam(a) == fam(b) or {fam(a), fam(b)} in sewn
    out = {}
    for pose in CLIP_POSES:
        K.set_pose(body, pose)
        dg = bpy.context.evaluated_depsgraph_get()
        trees = {}
        for ob in objs:
            ev = ob.evaluated_get(dg)
            me = ev.to_mesh()
            vs = [ev.matrix_world @ v.co for v in me.vertices]
            polys = [tuple(p.vertices) for p in me.polygons]
            for name, a, b in (r.split(",") for r in ob["piece_ranges"].split(";")):
                if name.startswith(BIG):
                    trees[name] = BVHTree.FromPolygons(vs, [f for f in polys if int(a) <= f[0] < int(b)])
            ev.to_mesh_clear()
        names = sorted(trees)
        for i, a in enumerate(names):
            for b in names[i + 1:]:
                if not joined(a, b):
                    n = len(trees[a].overlap(trees[b]))
                    if n:
                        k = f"{pose}:{a}x{b}"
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
    K.CFG.update({"bg": NIGHT_D, "shadow_prefixes": ("chain_", "front_button", "glove_button", "belt_star", "clasp"), "shadow_rims": (),
                  "receivers": ("L2_Stanik", "L3_Spodnica", "L4_Tren"),
                  "title_roblox": f"Gwiezdna suknia {variant} - tylko mapy Roblox (kolor, normal, MR)"})
    sty = styles()
    for p in pcs:
        if p.name in ("train", "skirt_Left", "skirt_Right"):
            N.POSED[p.name] = [np.array([[tuple(K.deform(q, p.weights(q), mats)) for q in row] for row in p.rows])
                               for _, mats in K.pose_frames(body, (), ("walk", "run", "run2"))]
            N.widen(p, 0.92)
    N.SEWN.update({p.name: p for p in pcs if p.kind == "grid"})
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
    atlas_img = K.to_image("gs_albedo", albedo)
    ao_img = bpy.data.images.new("gs_ao", ATLAS, ATLAS, alpha=False, float_buffer=False)
    ao_img.colorspace_settings.name = "Non-Color"
    layers = {}
    for p in pcs:
        layers.setdefault(p.layer, []).append(p)
    nrm_img = bpy.data.images.load(save(K.normal_map(height), "normal.png"))
    nrm_img.colorspace_settings.name = "Non-Color"
    em_img = bpy.data.images.new("gs_em", 8, 8, alpha=False)
    mr_img = bpy.data.images.new("gs_mr", K.PROP_SIZE, K.PROP_SIZE, alpha=False)
    mats = K.make_layer_materials(sorted(layers), atlas_img, mr_img, em_img, ao_img, nrm_img)
    objs, tris = [], {}
    for lname in sorted(layers):
        mats[lname].name = "GwiezdnaSuknia_" + lname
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
    clip = {} if quick else K.check_clipping(body, objs, CLIP_POSES)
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
            if p.style.startswith("skirt_") and rect is p.rect_in:  # dark at rest, but the run turns it out to the camera
                shade[sl] = 0.93 + 0.07 * sb[sl]
            elif p.name == "frill":  # its folds are painted; the AO under the head would turn the cream to mud
                shade[sl] = 0.94 + 0.06 * sb[sl]
            elif slot in ("linen", "silk"):
                shade[sl] = 0.86 + 0.14 * sb[sl] if p.name.startswith("sleeve_") else 0.72 + 0.28 * sb[sl] ** 0.8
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
        quick_shots(body, os.path.join(out, f"{variant}_shots.png"), a.shots.split(";" if ";" in a.shots else ","))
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
    bpy.ops.export_scene.gltf(filepath=os.path.join(out, f"{variant}_gwiezdna_suknia.glb"), export_format="GLB", use_selection=True,
                              export_animations=False)
    rects = {r_ for p in pcs for r_ in (p.rect, p.rect_in if p.double else None) if r_ is not None}
    result = {"tris": tris, "total": total, "density": density, "clip": clip, "cuts": cuts, "widths": K.silhouette_widths(objs),
              "trunk": U.trunk_widths(objs), "use": round(sum(r_[2] * r_[3] for r_ in rects) / float(ATLAS * ATLAS), 3)}
    with open(os.path.join(out, f"{variant}_pomiary.json"), "w", encoding="utf-8") as fh:
        json.dump(measurements(variant, result), fh, ensure_ascii=False, indent=2)
    print("  CLIP", {f"{k[0]}:{k[1]}>{k[2]}": v for k, v in sorted(clip.items(), key=lambda q: -q[1])})
    if a.no_render:
        return
    K.shoot = shoot_train
    K.sheet_render(body, out, f"{variant}_widoki.png", TITLES[variant])
    ims = []
    for yaw, tgt in ((28.0, Vector((0.05, -0.1, 0.62))), (152.0, Vector((0.1, 0.5, 0.02)))):
        K.closeup_render(out, "_c.png", yaw, tgt, 7.0)
        ims.append(Image.open(os.path.join(out, "_c.png")).convert("RGB"))
        os.remove(os.path.join(out, "_c.png"))
    sheet = Image.new("RGB", (1800, 1000))
    for i, im in enumerate(ims):
        sheet.paste(im, (900 * i, 0))
    sheet.save(os.path.join(out, f"{variant}_zblizenie.png"))
    K.player_render(body, out, f"{variant}_kamera_gracza.png", 165.0, "kamera gracza: zza plecow, 35 st., 35 studow, chod")
    Q.strip_lights()
    result["low"] = train_board(body, objs, os.path.join(out, f"{variant}_tren.png"))
    with open(os.path.join(out, f"{variant}_pomiary.json"), "w", encoding="utf-8") as fh:
        json.dump(measurements(variant, result), fh, ensure_ascii=False, indent=2)
    if a.brief:
        return
    for nm, names in (("siodlo", SADDLE), ("bieg_tyl", RUN_BEHIND)):
        Q.strip_lights()
        quick_shots(body, os.path.join(out, f"{variant}_{nm}.png"), names)
    Q.strip_lights()
    K.setup_scene((440, 600), 12)
    K.player_render(body, out, f"{variant}_kamera_przod.png", -30.0, "kamera gracza: z przodu, 35 st., 35 studow, chod")
    Q.strip_lights()
    Q.sliders_render(body, objs, out, f"{variant}_suwaki.png")
    if a.obok:
        Q.strip_lights()
        Q.beside(body, objs, a.obok.split(","), os.path.join(out, f"{variant}_obok.png"))
    Q.strip_lights()
    K.roblox_render(body, out, mats, f"{variant}_roblox_mapy.png")


def star_table():
    """How far from round the stars of the train lie on the cloth (long axis / short axis), its outer sixth and all of it."""
    st = np.array(N.star_shapes(N.SEWN["train"]))
    inner = 1 - 2 * len(TURN) / (len(N.SEWN["train"].rows[0]) - 1)  # without the turned-back edges
    out = {}
    for nm, sel in (("zewnetrzne 15%", np.abs(st[:, 0]) > 0.70 * inner), ("wszystkie", st[:, 0] > -2)):
        q = st[sel]
        out[nm] = {"gwiazd": len(q), **{p: {"mediana": round(float(np.median(q[:, k])), 2), "p90": round(float(np.percentile(q[:, k], 90)), 2)} for p, k in (("spoczynek", 3), ("bieg", 4))}}
    return out


CLIP_POSES = ("rest", "walk", "run", "run2", "sit")


def measurements(variant, r):
    by = {pose: sum(v for k, v in r["clip"].items() if k[0] == pose) for pose in CLIP_POSES}
    lay = {pose: sum(v for k, v in r["cuts"].items() if k.startswith(pose + ":")) for pose in CLIP_POSES}
    return {
        "rzecz": "postac.gwiezdna_suknia", "wersja": variant, "cialo": "postac.cialo_b v3",
        "trojkaty_warstwy": r["tris"], "trojkaty_razem": r["total"], "limity": {"stroj": 12000, "cel": "9000-11000", "warstwa": 4000},
        "w_limicie": r["total"] <= 12000 and max(r["tris"].values()) <= 4000,
        "warstwy": LAYER_NAMES,
        "materialy": {"nocny granat (barwiony)": NIGHT, "fioletowy jedwab podszewki": VIOLET, "kremowy jedwab": CREAM, "batyst rekawow": LAWN, "brokat gorsetu": CORSET,
                      "welna spodni": TROUSER, "skora butow": BOOT, "skora rekawiczek": KID, "stare zloto": GOLD},
        "akcesoria": ["pas z 13 gwiezdnych ogniw", "wachlarz", "nozyczki", "szpulka zlotej nici", "iglica", "spinka-gwiazda z kamieniem", "szarfa", "kokarda", "rekawiczki z guzikami",
                      "bransoleta z gwiazdek"],
        "neon": "brak", "pointlight": "brak", "kosci_trenu": [b[0] for b in CAPE_CHAIN], "wychylenia_trenu_stopnie": CAPE_SWING,
        "tren_najnizszy_punkt_nad_podeszwa": r.get("low"),
        "tekstury": {"atlas": 1024, "normal": 1024, "mr": 512, "maska": 1024, "wykorzystanie_atlasu": r["use"]},
        "gwiazdy_trenu_wydluzenie": star_table(),
        "gestosc_px_na_stud": round(r["density"], 1), "szerokosci_studs": r["widths"], "szerokosci_bez_rak_studs": r["trunk"],
        "przebicia": {"metoda": "wierzcholki stroju w ciele glebiej niz 0.012; spoczynek, chod, dwa kroki biegu, siodlo", **by,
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
