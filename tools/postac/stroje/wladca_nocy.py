"""Outfit "Wladca Nocy" (postac.wladca_nocy): the lord of the night, a skin for every class (the old
outfit_lc_nightlord_black) on body B v3 (tools/postac/cialo_b.py).

Signature (read from the player's camera, behind and above): a huge standing collar that opens like two bat's wings on
both sides of the head, its carmine lining turned to the camera, and a black cape cut like a bat's wing: six ribs run
down it as raised carmine cords and end in points, the cloth between them is scalloped up and shows the lining and the
boots. In front a black uniform: two rows of old gold buttons, carmine piping, gold epaulettes, a garnet brooch.
It is cloth, not armour (Rycerz Zmierzchu), a drawn, even outline, not rags and thorns (Czarnoksieznik), a cape and a uniform,
not a tailcoat (Hrabia).

Layers (one 1024 atlas; all of it layered clothing, nothing rigid but the collar's weights):
  L1_Spodnie    slate trousers with a carmine and gold side stripe
  L2_Mundur     the uniform: body, plastron, buttons, stand collar, sleeves, cuffs, two skirts open in front
  L3_Peleryna   the cape (bones Cape1..Cape3)
  L4_Kolnierz   the collar with its ribs and gold claws, all on UpperTorso
  L5_Ozdoby     epaulettes, brooch and chains, aiguillette, sash with fringed ends, the key to the crypt, rings
  L6_Buty       hussar boots with a gold edge and tassel, suede gloves

Versions:
  v1a  the bat: a scalloped collar with its peaks beside the head, one cape with five scallops
  v1b  the fan: a smooth round collar with low ends, the cape slit in the middle into two wings
  v2   v1a developed
  v3   (default) the last polish before the game (R14): big bats with a gold outline in the lining, a corded band where the
       collar meets the cape, a quieter back with one tone-on-tone crest, the collar clear of the epaulettes, deeper
       scallops in the middle of the hem, the coat's skirt clear of the kicked-up boot

The dye mask (vN_maska.png, white = dyed) is the black cloth of the uniform, the cape and the collar's outside.

CLI: /tmp/bpyenv/bin/python -I tools/postac/stroje/wladca_nocy.py --templates DIR --out DIR --variant v2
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
import lclib  # noqa: E402
import wladca_nocy_kit as Q  # noqa: E402
import uczen_akademii as U  # noqa: E402
import wedrowiec as W  # noqa: E402
import zelazny_lord_kit as ZK  # noqa: E402
from wladca_nocy_kit import mix, noise, strip, stud, tube  # noqa: E402
from uczen_akademii import G, K, P, Piece, Z, interp, lerp, ss, torso_w  # noqa: E402

ATLAS = K.ATLAS
VARIANT = "v3"

# --- palette: three blacks, muted carmine, old gold ------------------------------------------------------------------
BLACK, BLACK_D, BLACK_L = "#3B3738", "#1B191D", "#716C70"
RED, RED_D, RED_L = "#6F2B30", "#3A171B", "#8F4F4C"
GOLD, GOLD_D, GOLD_L = "#A8854B", "#5B4526", "#D0B071"
SLATE = "#5C5958"
BOOT = "#2D2928"
SUEDE = "#77706A"
IRON = "#8F7A58"
MUD = "#6B5E50"
main_override = None

for _s, _q in (("linen", (0.93, 0.0, 0.0, 0.0)), ("silk", (0.68, 0.0, 0.0, 0.0)), ("leather", (0.50, 0.0, 0.0, 0.0)),
               ("glass", (0.45, 0.0, 0.0, 0.0))):
    if _s not in K.SLOTS:
        K.SLOTS.append(_s)
    K.SLOT_PROPS[_s] = _q

CAPE_CHAIN = [("Cape1", Vector((0.0, 0.70, 1.50)), Vector((0.0, 0.82, 0.55))),
              ("Cape2", Vector((0.0, 0.82, 0.55)), Vector((0.0, 0.93, -0.40))),
              ("Cape3", Vector((0.0, 0.93, -0.40)), Vector((0.0, 1.08, -1.80)))]
CAPE_SWING = {"rest": (0.0, 0.0, 0.0), "walk": (9.0, 10.0, 9.0), "run": (20.0, 24.0, 17.0)}


def v3():
    return VARIANT not in ("v1a", "v1b", "v2")


def main_col():
    return main_override or BLACK


def pal():
    return {"main": main_col(), "main_d": BLACK_D, "main_l": BLACK_L, "thread": GOLD_L, "acc": RED, "acc_d": RED_D, "acc_l": RED_L}


U.pal = W.pal = pal  # the shared painter layers take this outfit's colours


# ---------------------------------------------------------------------------------------------------------------
# frames: the coat's torso, a point of it over (x, z), mirroring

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
    pcs = [p for p in U.shirt() if p.name == "trousers_Left"]
    for p in pcs:
        p.layer, p.style = L, "trousers"
        p.rows = p.rows[1:]  # they end in the boots' tops
        p.rows.append(G.ring(Vector((0.335, 0.0, -0.10)), 0.285, 0.285, 2.1, len(p.rows[0])))
        p.measure()
    rows = [G.ring(Vector((0, 0, z)), a, b, 2.4, 16) for z, a, b in
            ((-0.42, 0.540, 0.260), (-0.27, 0.640, 0.338), (-0.08, 0.674, 0.394), (0.12, 0.674, 0.400), (0.42, 0.660, 0.398))]
    for row, k in ((rows[0], 0.75), (rows[1], 0.50), (rows[2], 0.10)):  # the crotch: drawn in between the thighs
        for q in row:
            q.y *= 1 - k * math.exp(-(q.x / 0.17) ** 2)
    pcs.append(Piece("trousers_seat", L, "linen", "trousers_seat", U.w_trunk, rows=rows, closed=True))
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# L2 the uniform

CZ = [0.30, 0.44, 0.58, 0.76, 0.95, 1.16, 1.36, 1.52, 1.66, 1.76, 1.85]


def uniform():
    L, C = "L2_Mundur", 26
    rows = []
    for z in CZ:
        rows.append([on_torso(90 + 360 * i / C, max(z, 0.31)) for i in range(C)])
        for q in rows[-1]:
            q.z = z
    pcs = [Piece("coat_torso", L, "linen", "coat_torso", torso_w, rows=rows, closed=True, inside=Vector((0, 0, 1.0)))]
    # the plastron: a black satin front, wide at the chest, edged with carmine
    rows = []
    for z, w in ((0.40, 0.200), (0.62, 0.225), (0.86, 0.275), (1.10, 0.345), (1.34, 0.410), (1.54, 0.435), (1.70, 0.360), (1.79, 0.250)):
        rows.append([on_front(w * (2 * i / 8 - 1), z, 0.030 - 0.010 * (abs(i - 4) == 4)) for i in range(9)])
    pl = Piece("plastron", L, "silk", "plastron", torso_w, rows=rows, closed=False, inside=Vector((0, 0, 1.1)),
               double={"thick": 0.024, "style": "plastron", "slot": "silk", "density": 0.2, "rim_only": True})
    pcs.append(pl)
    for k, (x, z) in enumerate(BUTTONS):
        c = on_front(x, z, 0.030)
        q = stud(c, Vector((c.x * 0.5, c.y, 0)).normalized(), 0.047, f"front_button_Left_{k}", L, torso_w, "gold", "metal", 7, "button")
        pcs += [q, mirror(q)]
    # the uniform's own stand collar: carmine with a gold edge
    rows = [G.ring(Vector((0, 0.01, z)), a, b, 2.1, 16) for z, a, b in ((1.74, 0.560, 0.370), (1.83, 0.500, 0.372), (1.93, 0.478, 0.372))]
    for row in rows:
        for q in row:
            q.z -= 0.05 * max(0.0, -q.y / 0.38) ** 2
    pcs.append(Piece("stand_collar", L, "linen", "stand_collar", "UpperTorso", rows=rows, closed=True, inside=Vector((0, 0, 1.8))))
    # sleeves: narrow, a little gathered at the head, creased at the elbow
    sp = [(0.16, 0.222), (0.30, 0.232), (0.46, 0.240), (0.60, 0.250), (0.73, 0.262), (0.86, 0.258), (1.02, 0.272), (1.17, 0.284), (1.30, 0.286)]
    amps = [0.0, 0.004, 0.010, 0.017, 0.022, 0.014, 0.010, 0.006, 0.0]
    c = [U.sleeve_centre(1.0, z) for z, _ in sp]
    rows = [G.ring(cc, min(q, 0.226 + 0.056 * ss(0.8, 1.05, z)), q, 2.1, 14) for cc, (z, q) in zip(c, sp)]
    for z in (1.43, 1.54, 1.62, 1.675):
        e = math.sqrt(max(0.0, 1.0 - ((z - 1.36) / 0.36) ** 2))
        outer, inner = 0.875 + 0.290 * e, interp(z, [1.43, 1.54, 1.62, 1.675], [0.80, 0.785, 0.745, 0.70])
        cc = Vector(((outer + inner) / 2, 0.0, z))
        rows.append(G.ring(cc, (outer - inner) / 2, 0.270 * e, 2.1, 14))
        c.append(cc)
        amps.append(0.010 if z < 1.65 else 0.0)
    rows, F = U.fold_rows(rows, c, amps, 6, phase=1.0)
    p = Piece("sleeve_Left", L, "linen", "sleeve", K.w_arm("Left"), rows=rows, closed=True, fold=F, caps=(None, Vector((0.81, 0, 1.70))))
    pcs += [p, mirror(p)]
    # carmine cuffs, turned back, pointed on the outside
    rows = []
    for z, r in ((0.080, 0.240), (0.072, 0.268), (0.26, 0.290), (0.44, 0.316), (0.455, 0.308), (0.44, 0.255)):
        cc = U.sleeve_centre(1.0, z)
        row = G.ring(cc, r * 0.95, r, 2.1, 14)
        for q in row:
            if z > 0.4:
                q.z += 0.12 * max(0.0, (q.x - cc.x) / r) ** 2
            q.x = max(q.x, 0.748)  # flat where it lies against the hip
        rows.append(row)
    p = Piece("cuff_Left", L, "linen", "cuff", U.w_fixed({"LeftLowerArm": 1.0}), rows=rows, closed=True, inside=U.sleeve_centre(1.0, 0.30))
    pcs += [p, mirror(p)]
    return pcs


BUTTONS = ((0.312, 1.450), (0.285, 1.245), (0.245, 1.040), (0.200, 0.835), (0.160, 0.630))

TZ = [-1.45, -1.10, -0.76, -0.46, -0.16, 0.12, 0.32, 0.48]
TA = [0.990, 0.925, 0.862, 0.798, 0.746, 0.716, 0.712, 0.700]
TB = [0.735, 0.715, 0.690, 0.662, 0.624, 0.556, 0.492, 0.450]
TC = [0.05, 0.05, 0.045, 0.035, 0.02, 0.01, 0.0, 0.0]
SFRONT = [-53.0, -56.0, -60.0, -65.0, -71.0, -78.0, -84.0, -87.0]


def skirt_fold(u, z):
    ph = 2 * math.pi * 4.4 * (u + 0.04 * math.sin(u * 9.0)) + 0.5 * (z + 1.0) + 0.9
    return 0.82 * math.cos(ph) + 0.18 * math.cos(2.1 * ph + 0.8)


def skirt_pt(u, z, out=0.0):
    t = lerp(interp(z, TZ, SFRONT), 91.0, u)
    a, b, cy = (interp(z, TZ, q) for q in (TA, TB, TC))
    k = 0.066 * ss(0.30, -0.9, z) ** 0.85 * skirt_fold(u, z)
    x, y = G.se(math.radians(t), a + k + out, b + k + out, 2.35)
    return Vector((x, y + cy, z))


def skirt_w(p):
    """The front half goes with the thigh, the back half half with it and half with the cape's first bone."""
    up, free = ss(0.32, 0.64, p.z), ss(0.30, -0.40, p.z)
    back = ss(-0.02, 0.42, p.y)
    leg = lerp(0.94, 0.55, back)
    side = "Left" if p.x > 0 else "Right"
    k = (1 - up) * free
    w = {"UpperTorso": up, "LowerTorso": (1 - up) * (1 - free) + k * (1 - leg) * 0.5, side + "UpperLeg": k * leg, "Cape1": k * (1 - leg) * 0.5}
    return {b: v for b, v in w.items() if v > 1e-4}


def skirt():
    C, rows, F = 19, [], []
    for v in (0.0, 0.10, 0.24, 0.40, 0.56, 0.71, 0.84, 0.93, 1.0):
        row, f2 = [], []
        for i in range(C):
            u = i / (C - 1)
            z = lerp(-1.00 + 0.24 * (1 - u) ** 6 + (0.31 if v3() else 0.27) * ss(0.38, 0.85, u) + (0.10 * ss(0.80, 0.98, u) if v3() else 0.0), 0.46, v)  # short at the back: clear of the kicked-up calf
            q = skirt_pt(u, z)
            if v == 0.0:
                q.z += 0.02 * skirt_fold(u, z)
            row.append(q)
            f2.append(skirt_fold(u, z) * ss(0.40, -0.4, z))
        rows.append(row)
        F.append(f2)
    return Piece("skirt_Left", "L2_Mundur", "linen", "skirt", skirt_w, rows=rows, closed=False, fold=F, inside=Vector((0.2, 0, -0.4)),
                 double={"thick": 0.026, "style": "skirt_lining", "slot": "silk", "density": 0.35})


# ---------------------------------------------------------------------------------------------------------------
# L3 the cape: a bat's wing

CP = [(-1.95, 1.500, 1.050, 0.06), (-1.20, 1.420, 0.985, 0.05), (-0.60, 1.345, 0.925, 0.05), (0.00, 1.285, 0.870, 0.05), (0.50, 1.255, 0.825, 0.05),
      (0.90, 1.240, 0.790, 0.05), (1.20, 1.215, 0.765, 0.05), (1.42, 1.145, 0.755, 0.05), (1.58, 1.065, 0.750, 0.05), (1.70, 0.980, 0.745, 0.05),
      (1.80, 0.885, 0.735, 0.04)]
CAPE_V = [0.0, 0.045, 0.11, 0.19, 0.28, 0.37, 0.46, 0.55, 0.64, 0.73, 0.81, 0.88, 0.94, 1.0]
CREST_V = 0.80  # the crest's height on the cape (0 the hem, 1 the seam)
CAPE_RIBS, CAPE_MID = [], []  # for the painter: the ribs as (su, sv) lines, and the middle of every scallop


def cape_cfg():
    """ribs: where they are (u), how low each point hangs; arch: how high the scallop between two ribs is cut."""
    if VARIANT == "v1b":
        return dict(span=((13.0, 84.0), (17.0, 89.5)), ribs=[0.0, 0.36, 0.70, 1.0], low=[-1.02, -1.50, -1.90, -1.55], arch=[0.30, 0.36, 0.30], seg=6, halves=True)
    return dict(span=((14.0, 166.0), (24.0, 156.0)), ribs=[0.0, 0.175, 0.385, 0.615, 0.825, 1.0], low=[-1.12, -1.62, -1.94, -1.90, -1.64, -1.10],
                arch=[0.32, 0.50, 0.55, 0.50, 0.32] if v3() else [0.32, 0.42, 0.46, 0.42, 0.32], seg=7, halves=False)


def cape_pt(t, z, out=0.0):
    zs = [q[0] for q in CP]
    a, b, cy = (sum(interp(z + d, zs, [q[k] for q in CP]) for d in (-0.08, -0.04, 0.0, 0.04, 0.08)) / 5 for k in (1, 2, 3))
    x, y = G.se(math.radians(t), a + out, b + out, 2.35 + 0.65 * ss(0.60, 1.70, z))  # squarer under the collar: long hair hangs inside
    return Vector((x, y + cy, z))


def cape_w(p):
    """The torso, then Cape1..Cape3 in long blends, so that the running cape hangs in one arc."""
    c1, c2, c3 = ss(1.62, 0.95, p.z), ss(0.95, 0.05, p.z), ss(-0.05, -1.05, p.z)
    return {b: v for b, v in {"UpperTorso": 1 - c1, "Cape1": c1 * (1 - c2), "Cape2": c1 * c2 * (1 - c3), "Cape3": c1 * c2 * c3}.items() if v > 1e-4}


def cape(sx=1.0):
    cfg = cape_cfg()
    ribs, seg = cfg["ribs"], cfg["seg"]
    n = len(ribs) - 1
    C, rows, F = n * seg + 1, [], []
    r = random.Random(17)
    lean = [r.uniform(-0.10, 0.10) for _ in range(n)]
    for v in CAPE_V:
        row, f2 = [], []
        for i in range(C):
            k = min(i // seg, n - 1)
            s = (i - k * seg) / seg
            u = lerp(ribs[k], ribs[k + 1], s)
            low = lerp(cfg["low"][k], cfg["low"][k + 1], s) + cfg["arch"][k] * (1 - abs(2 * s - 1) ** 2.3)
            z = lerp(low, 1.80, v)
            t = lerp(lerp(*cfg["span"][0], u), lerp(*cfg["span"][1], u), v ** 1.3) - 5.0 * (1 - 2 * u) * abs(1 - 2 * u) * ss(0.80, 1.0, v)
            # ridges on the ribs, the cloth between them sinks in and carries one smaller fold of its own, off the middle
            m = 0.5 + 0.22 * math.sin(k * 2.4 + 0.6) + lean[k] * (1 - v)
            f = math.cos(2 * math.pi * s) + 0.95 * math.exp(-((s - m) / 0.13) ** 2) * (0.55 + 0.45 * math.sin(k * 1.9 + 1.0 + 2 * v))
            hang = ss(1.62, 0.35, z)
            amp = 0.135 * hang ** 1.1 + 0.020 * ss(1.80, 1.55, z)
            wave = 0.030 * math.sin(z * 3.1 + u * 6.0) * ss(0.4, -0.8, z)
            tip = 0.075 * ss(0.10, 0.0, v) * max(0.0, math.cos(2 * math.pi * s)) ** 2  # the points curl out a little
            q = cape_pt(t, z, amp * f + wave + tip)
            q.x *= sx
            row.append(q)
            f2.append(max(-1.0, min(1.0, f * 0.85)) * (0.30 + 0.70 * hang))
        rows.append(row)
        F.append(f2)
    nm = "cape" if not cfg["halves"] else "cape_Left" if sx > 0 else "cape_Right"
    return Piece(nm, "L3_Peleryna", "linen", "cape", cape_w, rows=rows, closed=False, fold=F, inside=Vector((0.0, 0, 0.6)), share="cape",
                 double={"thick": 0.030, "style": "cape_lining", "slot": "silk", "density": 0.78 if v3() else 0.62})


def mark_cape(p):
    """The painter's coordinates of the ribs and of the middles between them."""
    seg = cape_cfg()["seg"]
    p.measure()

    def line(i):
        return [(p.row_cum[j][i] - p.row_len[j] / 2, p.row_v[j] * p.H) for j in range(len(p.rows))]
    C = len(p.rows[0])
    CAPE_RIBS[:] = [line(i) for i in range(0, C, seg)]
    CAPE_MID[:] = [line(i + seg // 2) for i in range(0, C - 1, seg)]


def cape_points(p):
    """An old gold ferrule on every point of the wing, like the claws of the collar."""
    seg, pcs = cape_cfg()["seg"], []
    n = len(p.rows[0]) // seg
    for k in range(n + 1):
        i = min(k * seg, len(p.rows[0]) - 1)
        a, b = p.rows[2][i], p.rows[0][i]
        d = (b - a).normalized()
        o = Vector((b.x, b.y, 0)).normalized()
        c = b - o * 0.014 - d * 0.02
        pcs.append(Piece(f"point_{k}", p.layer, "metal", "gold_plain", U.w_fixed(cape_w(b)), rows=G.lathe(c, d, [(0.036, -0.10), (0.044, -0.02), (0.026, 0.060)], 5),
                         closed=True, uvmode="norm", caps=(None, c + d * 0.13), inside=c, share="claw"))
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# L4 the collar


COLLAR_RIBS = []


def collar_cfg():
    if VARIANT == "v1b":
        return dict(ribs=[-1.0, -0.72, -0.44, -0.15, 0.15, 0.44, 0.72, 1.0], arch=0.0, seg=4, open=50.0,
                    h=([0.0, 0.40, 0.62, 0.85, 1.0], [0.60, 0.70, 0.86, 0.80, 0.62]), out=([0.0, 0.5, 1.0], [0.20, 0.44, 0.50]))
    return dict(ribs=[-1.0, -0.79, -0.56, -0.30, 0.0, 0.30, 0.56, 0.79, 1.0], arch=0.105, seg=4, open=46.0,
                h=([0.0, 0.30, 0.56, 0.79, 1.0], [0.55, 0.62, 0.86, 1.02, 0.66]), out=([0.0, 0.30, 0.56, 0.79, 1.0], [0.17, 0.24, 0.42, 0.54, 0.44]))


def collar_pt(e, h, H):
    """e: -1 (the right front end) .. 1 over the back; h: 0 at the seam .. 1 at the rim; H: how high the rim is there."""
    cfg = collar_cfg()
    t = math.radians(90 + e * (180 - cfg["open"]))
    k = abs(e)
    o = interp(k, *cfg["out"]) * (0.35 * h + 0.65 * h ** 2)
    x, y = G.se(t, 0.805 + 0.06 * ss(0, 0.25, h) + o, 0.745 + 0.09 * ss(0, 0.25, h) + o * 0.9, 2.25)
    return Vector((x, y + 0.03 - 0.10 * ss(0.75, 1.0, k) * h, 1.765 + 0.030 * ss(0.36, 0.52, k) * (1 - ss(0.80, 0.98, k)) * (1 - h) + H * h))


def big_collar():
    cfg = collar_cfg()
    ribs, seg = cfg["ribs"], cfg["seg"]
    n = len(ribs) - 1
    C = n * seg + 1
    rows = [[], []]
    es, Hs, F = [], [], []
    for i in range(C):
        k = min(i // seg, n - 1)
        s = (i - k * seg) / seg
        e = lerp(ribs[k], ribs[k + 1], s)
        es.append(e)
        Hs.append(interp(abs(e), *cfg["h"]) - cfg["arch"] * (1 - abs(2 * s - 1) ** 2.0))
        F.append(math.cos(2 * math.pi * s))
        t = math.radians(90 + e * (180 - cfg["open"]))
        for j, (z, a, b) in enumerate(((1.800, 0.555, 0.415), (1.752, 0.720, 0.610))):
            x, y = G.se(t, a, b, 2.2)
            rows[j].append(Vector((x, y + 0.02, z + 0.02 * j * ss(0.36, 0.52, abs(e)) * (1 - ss(0.80, 0.98, abs(e))))))
    for h in (0.0, 0.16, 0.38, 0.62, 0.84, 1.0):
        rows.append([collar_pt(e, h, H) for e, H in zip(es, Hs)])
        for i, q in enumerate(rows[-1]):  # the ribs stand out of the cloth
            d = Vector((q.x, q.y, 0)).normalized()
            q += d * (0.020 * F[i] * ss(0.0, 0.5, h))
    p = Piece("collar", "L4_Kolnierz", "linen", "collar", "UpperTorso", rows=rows, closed=False, inside=Vector((0, 0.02, 1.9)),
              fold=[[f * min(1.0, j / 4) for f in F] for j in range(len(rows))],
              double={"thick": 0.030, "style": "collar_lining", "slot": "silk", "density": 1.0})
    p.measure()
    COLLAR_RIBS[:] = [[(p.row_cum[j][i] - p.row_len[j] / 2, p.row_v[j] * p.H) for j in range(len(rows))] for i in range(0, C, seg)]
    pcs = [p]
    if v3():  # the band over the seam: a rolled carmine strip, a tenth of a stud wide, all the way round
        band = []
        for z0, o in ((0.0, 0.006), (0.012, 0.034), (0.050, 0.044), (0.088, 0.034), (0.100, 0.004)):
            row = []
            for i in range(0, C, 2):
                side = ss(0.36, 0.50, abs(es[i])) * (1 - ss(0.82, 0.98, abs(es[i])))  # over the epaulettes it rides a little higher
                z = 1.772 + 0.055 * side + z0
                q = collar_pt(es[i], (z - 1.765) / Hs[i], Hs[i])
                row.append(q + Vector((q.x, q.y, 0)).normalized() * o)
            band.append(row)
        pcs.append(Piece("collar_band", "L4_Kolnierz", "linen", "collar_band", "UpperTorso", rows=band, closed=False, inside=Vector((0, 0.02, 1.8)),
                         double={"thick": 0.012, "style": "collar_band", "slot": "linen", "density": 0.2, "rim_only": True}))
    for i in range(0, C, seg):  # a gold claw on every rib
        a, b = rows[-2][i], rows[-1][i]
        d = (b - a).normalized()
        big = 1.0 + 0.45 * (abs(abs(es[i]) - 0.79) < 0.01)
        c = b - Vector((b.x, b.y, 0)).normalized() * 0.015
        tip = c + d * 0.105 * big + Z * 0.02
        pcs.append(Piece(f"claw_{i}", "L4_Kolnierz", "metal", "gold_plain", "UpperTorso", rows=G.lathe(c, d, [(0.030 * big, -0.075), (0.034 * big, 0.0), (0.020 * big, 0.055 * big)], 5),
                         closed=True, uvmode="norm", caps=(None, tip), inside=c, share="claw"))
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# L5 epaulettes, brooch, chains, sash, key, rings


BAT = [(0.0, 0.10), (0.06, 0.32), (0.13, 0.14), (0.32, 0.22), (0.60, 0.42), (1.0, 0.12), (0.80, 0.04), (0.68, -0.22), (0.52, -0.04), (0.38, -0.30),
       (0.23, -0.10), (0.10, -0.36), (0.0, -0.46)]  # half a bat, x to the wing's tip


def bat_outline(w, h):
    r = [(x * w, z * h) for x, z in BAT]
    return [(-x, z) for x, z in r[1:-1]][::1] + [r[-1]] + r[1:-1][::-1] + [r[0]]


def epaulette():
    """Old gold: a boat-shaped board on the shoulder's top, a rolled edge and a fringe of bullion over the sleeve's head."""
    L = "L5_Ozdoby"

    def w(p):
        k = 0.45 * ss(1.66, 1.42, p.z) * ss(0.95, 1.2, p.x)
        return {"UpperTorso": 1 - k, "LeftUpperArm": k}
    o = Vector((0.40, 0.0, 0.92)).normalized()
    c = Vector((1.035 if v3() else 1.005, 0.0, 1.655))
    ax = Vector((0.92, 0.0, -0.40)).normalized()

    def at(t, r, d):
        x = math.cos(t) * r * 0.255
        if v3() and x < 0:  # shorter towards the neck: a gap of 0.05 under the collar
            x *= 0.66
        return c + ax * (x - 0.03) + Vector((0, 1, 0)) * (math.sin(t) * r * 0.232) + o * d
    rows = [[at(2 * math.pi * i / 14, r, d) for i in range(14)] for r, d in ((0.98, -0.02), (1.10, 0.012), (1.06, 0.052), (0.90, 0.060), (0.84, 0.040))]
    pcs = [Piece("epaulette_Left", L, "metal", "epaulette", w, rows=rows, closed=True, uvmode="norm", inside=c - o * 0.05)]
    rows = [[at(2 * math.pi * i / 14, r, d) for i in range(14)] for r, d in ((0.86, 0.040), (0.45, 0.062), (0.05, 0.068))]
    pcs.append(Piece("moon_Left", L, "linen", "moon", w, rows=rows, closed=True, uvmode="norm", caps=(None, at(0, 0.113, 0.069)), inside=c - o * 0.05, share="moon"))
    rows, C = [], 17
    r = random.Random(5)
    for j, (dz, rr) in enumerate(((-0.265, 1.40), (-0.13, 1.33), (0.0, 1.04))):
        row = []
        for i in range(C):
            t = math.radians(lerp(-118, 118, i / (C - 1)))
            q = at(t, rr, 0.0)
            q.z += dz * (0.72 + 0.28 * max(0.0, math.cos(t))) + (r.uniform(-0.018, 0.018) if j == 0 else 0.0)
            row.append(q)
        rows.append(row)
    pcs.append(Piece("fringe_Left", L, "metal", "fringe", w, rows=rows, closed=False, uvmode="norm", inside=c - Z * 0.2, share="fringe",
                     double={"thick": 0.022, "style": "fringe", "slot": "metal", "density": 0.3, "rim_only": True}))
    pcs[0].share = "epaulette"
    return pcs + [mirror(p) for p in pcs]


def sash_pt(t, z, out=0.0):
    q = on_torso(t, max(z, 0.31), (0.045 + out) * (0.30 + 0.70 * abs(math.sin(math.radians(t))) ** 0.7))
    q.z = z
    return q


def ornaments():
    L = "L5_Ozdoby"
    pcs = epaulette()
    # the brooch: a bat of old gold with a dull garnet, holding the collar's two chains
    c = on_front(0.0, 1.655, 0.080)
    o = Vector((0, -1, 0.16)).normalized()
    v, f = G.prism(bat_outline(0.400, 0.300), 0.040, c, G.mat_look(o))
    pcs.append(Piece("brooch_bat", L, "metal", "bat", "UpperTorso", verts=v, faces=f, inside=c))
    g = c + o * 0.022 - Z * 0.005
    pcs.append(Piece("brooch", L, "glass", "brooch", "UpperTorso", rows=G.lathe(g, o, [(0.080, -0.02), (0.084, 0.014), (0.060, 0.034)], 10), closed=True,
                     uvmode="norm", caps=(None, g + o * 0.052), inside=g - o * 0.02))
    e = collar_pt(1.0, 0.10, 0.66)
    for sx in (1, -1):
        a = c + Vector((sx * 0.30, 0.0, 0.10))
        b = Vector((sx * (e.x - 0.03), e.y - 0.03, e.z))
        pcs += U.chain_tube(a, b, Vector((0, -0.035, -0.075)), f"chain_{sx}", L, "UpperTorso", 0.017, 8)
        pcs.append(stud(b, Vector((sx * 0.4, -1, 0.1)), 0.050, f"clasp_{sx}", L, "UpperTorso", "gold", "metal", 7, "button"))
    # the aiguillette: two gold cords from the right epaulette to the plastron
    p0, p1 = Vector((-0.94, -0.215, 1.69)) if v3() else Vector((-0.82, -0.235, 1.66)), on_front(-0.365, 1.44, 0.055)
    for k, (sg, out) in enumerate(((0.16, 0.055), (0.30, 0.065))):
        path = []
        for i in range(8):
            u = i / 7
            q = p0.lerp(p1, u) - Z * (4 * sg * u * (1 - u))
            path.append(on_front(q.x, q.z, out) if 0 < i < 7 else q)
        pcs.append(tube(path, 0.021, 4, f"aiguillette_{k}", L, "metal", "cord", "UpperTorso", share="aiguillette"))
    # the sash: folded carmine silk, a knot on the left hip and two fringed ends
    rows = []
    for j, (z, out) in enumerate(((0.265, 0.004), (0.285, 0.036), (0.355, 0.050), (0.42, 0.034), (0.49, 0.052), (0.545, 0.034), (0.56, 0.002))):
        rows.append([sash_pt(90 + 360 * i / 20, z - 0.055 * math.cos(math.radians(360 * i / 20 - 25)) * 0.5, out) for i in range(20)])
    pcs.append(Piece("sash", L, "silk", "sash", torso_w, rows=rows, closed=True, inside=Vector((0, 0, 0.4))))
    t0 = -48.0
    k0 = sash_pt(t0, 0.40, 0.07)
    kn = Vector((k0.x * 0.7, k0.y, 0)).normalized()
    pcs.append(Piece("sash_knot", L, "silk", "sash_knot", torso_w, rows=G.lathe(k0 - kn * 0.03, kn, [(0.095, 0.0), (0.118, 0.045), (0.080, 0.090)], 8),
                     closed=True, uvmode="norm", caps=(None, k0 + kn * 0.070), inside=k0 - kn * 0.02))
    for k, (t1, ln, wd) in enumerate(((-60.0, 1.02, 0.115), (-43.0, 0.80, 0.100))):
        rows = []
        for j in range(6):
            v = j / 5
            z = 0.36 - ln * (1 - v)
            row = []
            for i in range(5):
                x = 2 * i / 4 - 1
                hw = wd * (0.55 + 0.55 * ss(1.0, 0.2, v))
                u = (lerp(t1, t0, v ** 2) + 84.0) / 175.0
                q = skirt_pt(u, min(z, 0.30), 0.085 + 0.022 * math.cos(x * 5 + k) - 0.018 * k)
                d = Vector((-q.y, q.x, 0)).normalized()
                row.append(q + d * (x * hw) + Z * (z - min(z, 0.30)))
            rows.append(row)
        pcs.append(Piece(f"sash_end_{k}", L, "silk", "sash_end", skirt_w, rows=rows, closed=False, inside=Vector((0.1, 0, -0.2)), share="sash_end",
                         double={"thick": 0.016, "style": "sash_end", "slot": "silk", "density": 0.3}))
    # the key to the crypt on a ring at the right hip
    t = -140.0
    top = sash_pt(t, 0.27, 0.085)
    o = Vector((top.x, top.y, 0)).normalized()
    sd = o.cross(Z).normalized()
    kw = U.w_fixed(skirt_w(Vector((top.x, top.y, -0.10))))
    kc = top + o * 0.045 - Z * 0.17
    ring = [top + o * 0.01 - Z * 0.02 + o.lerp(Z, 0.5).normalized() * 0 + (sd * math.cos(q) * 0.055 + Z * math.sin(q) * 0.075) for q in [2 * math.pi * i / 8 for i in range(8)]]
    pcs.append(tube(ring, 0.014, 4, "key_ring", L, "metal", "gold_plain", kw, closed=True, inside=top))
    bow = [kc + sd * math.cos(q) * 0.092 + Z * math.sin(q) * 0.080 for q in [2 * math.pi * i / 8 for i in range(8)]]
    pcs.append(tube(bow, 0.024, 4, "key_bow", L, "metal", "key", kw, closed=True, inside=kc))
    a, b = kc - Z * 0.08, kc - Z * 0.47
    pcs.append(tube([a, a - Z * 0.03, b], 0.026, 6, "key_stem", L, "metal", "key", kw, inside=kc - Z * 0.3))
    bit = [(0.0, -0.13), (0.05, -0.13), (0.05, -0.09), (0.09, -0.09), (0.09, -0.13), (0.155, -0.13), (0.155, 0.035), (0.09, 0.035), (0.09, 0.0), (0.05, 0.0), (0.05, 0.035), (0.0, 0.035)]
    v, f = G.prism(bit, 0.030, b + Z * 0.12, G.mat_look(o))
    pcs.append(Piece("key_bit", L, "metal", "key", kw, verts=v, faces=f, inside=b + Z * 0.12 + sd * 0.0))
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# L6 boots, gloves, rings


def boots_gloves(body):
    L = "L6_Buty"
    pcs = []
    for p in U.boots():
        if p.name in ("boot_Left", "boot_Right"):
            p.share, p.layer = "boot", L
            pcs.append(p)
    a, g = cialo_b.J("LeftAnkle"), cialo_b.GROUND
    sc = Vector((a.x, a.y + 0.025, 0))
    prof = [(g + 0.26, 0.262, 0.272), (a.z + 0.12, 0.274, 0.282), (a.z + 0.15, 0.292, 0.300), (-1.62, 0.290, 0.304), (-1.40, 0.312, 0.336), (-1.20, 0.330, 0.348),
            (-1.12, 0.344, 0.360), (-1.10, 0.330, 0.346)]
    rows = []
    for j, (z, hx, hy) in enumerate(prof):
        row = G.ring(Vector((sc.x, sc.y, z)), hx, hy, 2.0, 14)
        if j >= 5:  # the hussar's heart-shaped top: up in front with a notch, down at the back of the knee
            for q in row:
                f = -(q.y - sc.y) / hy
                q.z += (0.11 * max(0.0, f) ** 1.5 - 0.12 * max(0.0, f) ** 12 - 0.07 * max(0.0, -f) ** 2) * (j - 4) / 3
        rows.append(row)
    p = Piece("boot_shaft_Left", L, "leather", "boot_shaft", K.w_foot("Left"), rows=rows, closed=True, inside=Vector((sc.x, sc.y, a.z + 0.2)))
    pcs += [p, mirror(p)]
    c = Vector((sc.x, sc.y - 0.385, -1.14))
    p = Piece("tassel_Left", L, "metal", "tassel", "LeftLowerLeg", rows=G.lathe(c, -Z, [(0.022, -0.03), (0.042, 0.015), (0.030, 0.050), (0.056, 0.19)], 6),
              closed=True, uvmode="norm", caps=(c + Z * 0.04, c - Z * 0.190), inside=c - Z * 0.05)
    pcs += [p, mirror(p)]
    ob = body.parts["LeftHand"]
    vs = [ob.matrix_world @ v.co for v in ob.data.vertices]
    rows = []
    for z in (-0.345, -0.27, -0.18, -0.08, 0.03, 0.120):
        cc = Vector((0.948, -0.03, z))
        pts = [(q.x - cc.x, q.y - cc.y) for q in vs if abs(q.z - z) < 0.110]
        rows.append([cc + Vector((math.cos(q), math.sin(q), 0)) * (max(K.hull_radius(pts, q + dq) for dq in (-0.2, 0.0, 0.2)) + 0.024)
                     for q in [2 * math.pi * i / 12 for i in range(12)]])
    p = Piece("glove_Left", L, "leather", "glove", U.w_fixed({"LeftHand": 1.0}), rows=rows, closed=True, caps=(Vector((0.948, -0.03, -0.375)), None),
              inside=Vector((0.948, -0.03, -0.1)))
    pcs += [p, mirror(p)]
    # rings over the gloves: a garnet and a plain gold one on the right hand, a garnet on the left
    for k, (sx, j, dy, st) in enumerate(((-1, 1, -0.075, "ring_gem"), (-1, 1, 0.060, "gold"), (1, 1, -0.02, "ring_gem"))):
        e = max(rows[j], key=lambda q: q.x)
        c, o = Vector((sx * (e.x - 0.004), e.y + dy, e.z + 0.03)), Vector((sx, 0, 0))
        pcs.append(Piece(f"ring_{k}", L, "metal", st, ("Left" if sx > 0 else "Right") + "Hand", rows=G.lathe(c, o, [(0.050, -0.02), (0.056, 0.012), (0.038, 0.028)], 7),
                         closed=True, uvmode="norm", caps=(None, c + o * 0.036), inside=c, share=st))
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# painter layers


def lay_velvet(stripes=0.150, sprigs=0.32, nap=0.13, seed=3):
    """Cut velvet: the pile brushed up and down in patches, a narrow stripe of shorn pile, small sprigs left raised."""
    def f(cv):
        n1, n2, n3 = noise(cv, 0.30, seed), noise(cv, 0.09, seed + 1), noise(cv, 0.028, seed + 2)
        cv.mul(1 + nap * (0.7 * n1 + 0.5 * n2) + 0.09 * n3)
        cv.hgt = cv.hgt + 0.10 * n3
        if stripes:
            s = 0.5 + 0.5 * np.cos(2 * math.pi * cv.su / stripes)
            line = np.clip((s - 0.86) / 0.10, 0, 1)
            cv.mul(1 - 0.24 * line + 0.05 * (1 - s))
            cv.hgt = cv.hgt - 0.35 * line
        if sprigs:
            px, py = stripes * 2, sprigs
            col = np.floor(cv.su / px)
            x = (cv.su / px - col - 0.5) * px
            y = cv.sv / py + 0.5 * (col % 2)
            y = (y - np.floor(y) - 0.5) * py
            r, t = np.hypot(x, y), np.arctan2(y, x)
            bud = np.clip((0.040 * (0.68 + 0.32 * np.cos(5 * t + 0.6)) - r) / 0.007, 0, 1)
            stem = np.clip((0.006 - np.abs(x - 0.012 * np.sin(y * 40))) / 0.005, 0, 1) * (y < -0.02) * (y > -0.105)
            leaf = np.clip(1 - (((np.abs(x) - 0.026) / 0.020) ** 2 + ((y + 0.068 - (np.abs(x) - 0.026) * 0.5) / 0.012) ** 2), 0, 1) ** 0.5
            m = np.clip(np.maximum(np.maximum(bud, stem), leaf), 0, 1) * (0.75 + 0.35 * n2)
            cv.mul(1 + 0.26 * m)
            cv.hgt = np.maximum(cv.hgt, 0.55 * m)
    return f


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


def lay_vine(path, size=0.050, step=0.095, col=GOLD, dark=GOLD_D, seed=5, wear=0.25):
    """Couched gold: a waving stem with curled leaves on both sides and small berries, rubbed through in places. path(cv)
    -> points (su, sv)."""
    def f(cv):
        old = cv.img.copy()
        pts = path(cv)
        cum = [0.0]
        for a, b in zip(pts, pts[1:]):
            cum.append(cum[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]

        def at(s):
            x, y = np.interp(s, cum, xs), np.interp(s, cum, ys)
            x2, y2 = np.interp(s + 0.01, cum, xs), np.interp(s + 0.01, cum, ys)
            x1, y1 = np.interp(s - 0.01, cum, xs), np.interp(s - 0.01, cum, ys)
            ln = math.hypot(x2 - x1, y2 - y1) or 1.0
            tx, ty = (x2 - x1) / ln, (y2 - y1) / ln
            q = math.sin(s * math.pi / step) * size * 0.32
            return x - ty * q, y + tx * q, tx, ty
        L = cum[-1]

        def draw(d, c, o):
            stem = [cv.px(*at(s)[:2]) for s in np.arange(0, L, 0.012)]
            d.line([(x + o, y + o) for x, y in stem], fill=c, width=max(2, int(0.011 * cv.ppu)), joint="curve")
            for k in range(int(L / step)):
                s = (k + 0.5) * step
                x, y, tx, ty = at(s)
                sd = 1 if k % 2 == 0 else -1
                nx, ny = -ty * sd, tx * sd
                e = size * (0.95 + 0.15 * math.sin(k * 2.3))
                leaf = [(0, 0), (0.30, 0.34), (0.70, 0.62), (1.05, 0.60), (1.18, 0.36), (0.92, 0.44), (0.72, 0.22), (0.38, 0.02)]
                d.polygon([tuple(v + o for v in cv.px(x + (tx * a + nx * b * 1.35) * e, y + (ty * a + ny * b * 1.35) * e)) for a, b in leaf], fill=c)
                bx, by = cv.px(x + (tx * 0.15 - nx * 0.62) * e, y + (ty * 0.15 - ny * 0.62) * e)
                q = 0.011 * cv.ppu
                d.ellipse((bx - q + o, by - q + o, bx + q + o, by + q + o), fill=c)
        o = max(2, int(0.007 * cv.ppu))
        cv.overlay(lambda d: draw(d, P.rgb8(P.hexf(dark) * 0.7) + (210,), o), relief=0.0)
        before = cv.img.copy()
        cv.overlay(lambda d: draw(d, P.rgb8(P.hexf(col)), 0), relief=0.9)
        m = (np.abs(cv.img - before).sum(axis=2) > 0.06).astype(np.float32)
        th = np.sin((cv.su * 0.7 + cv.sv) * 2 * math.pi / 0.016)
        n = noise(cv, 0.07, seed)
        cv.mul(1 + m * (0.16 * th + 0.18 * n))
        k = np.clip((n - (0.75 - wear)) * 3, 0, 1)[..., None] * m[..., None] * 0.7
        cv.img = cv.img * (1 - k) + old * k
    return f


def lay_button(cv):
    """A turned gold button: a rope rim, a dark ring, a boss."""
    cv.mul(1 - 0.50 * np.exp(-((cv.V - 0.52) / 0.05) ** 2) + 0.15 * (cv.V > 0.75))
    cv.mul(np.where(cv.V < 0.45, 0.82 + 0.3 * (np.sin(cv.U * 2 * math.pi * 12) > 0), 1.0))


def edge_path(side, off, s0, s1):
    return lambda cv: [(side * (cv.half_at(s) - off), s) for s in np.linspace(s0, min(s1, cv.H * 0.98), 40)]


def hem_path(off, a=-1.0, b=1.0, inset=0.06):
    return lambda cv: [(q, off) for q in np.linspace(a * (cv.half_at(off) - inset), b * (cv.half_at(off) - inset), 40)]


def frac_path(pts):
    return lambda cv: [(a * cv.half_at(b * cv.H), b * cv.H) for a, b in pts]


def draw_bat(d, x, y, r, rot, c):
    """A flying bat as one flat patch: ears, a small body, scalloped wings."""
    half = [(0.0, 0.16), (0.05, 0.30), (0.10, 0.18), (0.16, 0.14), (0.40, 0.34), (0.62, 0.46), (1.0, 0.24), (0.90, -0.06), (0.74, 0.08), (0.60, -0.16), (0.44, 0.00),
            (0.30, -0.24), (0.17, -0.06), (0.07, -0.30), (0.0, -0.34)]
    pts = half + [(-a, b) for a, b in half[::-1]]
    ca, sa = math.cos(rot), math.sin(rot)
    d.polygon([(x + (a * ca - b * sa) * r, y - (a * sa + b * ca) * r) for a, b in pts], fill=c)


def draw_bat3(d, x, y, r, rot, c):
    """R14: a cleaner bat: pointed ears, a hooked thumb on the wing, three deep scallops."""
    def arc(a, b, sag, n=5):
        out = []
        for i in range(1, n + 1):
            q = i / n
            out.append((a[0] + (b[0] - a[0]) * q, a[1] + (b[1] - a[1]) * q + sag * 4 * q * (1 - q)))
        return out
    half = [(0.0, 0.20), (0.05, 0.22), (0.085, 0.36), (0.13, 0.20), (0.16, 0.13)]
    half += arc(half[-1], (0.50, 0.46), -0.07)
    half += [(0.53, 0.56), (0.57, 0.45)]
    half += arc(half[-1], (1.0, 0.10), 0.05)
    half += arc((1.0, 0.10), (0.70, -0.20), 0.13) + arc((0.70, -0.20), (0.38, -0.30), 0.13) + arc((0.38, -0.30), (0.12, -0.22), 0.09)
    half += [(0.0, -0.46)]
    pts = half + [(-a, b) for a, b in half[-2:0:-1]]
    ca, sa = math.cos(rot), math.sin(rot)
    d.polygon([(x + (a * ca - b * sa) * r, y - (a * sa + b * ca) * r) for a, b in pts], fill=c)


def lay_bats(col, edge=None, px=0.34, py=0.27, size=0.115, seed=3, relief=0.35):
    """Bats in flight, embroidered over the silk: every one of another size and tilt, some in worn gold thread."""
    def f(cv):
        r = random.Random(seed)
        items = []
        for j in range(-1, int(cv.H / py) + 2):
            for i in range(-int(cv.W / px / 2) - 1, int(cv.W / px / 2) + 2):
                if r.random() < 0.12 or not size * 0.55 < j * py < cv.H - size * 0.6:
                    continue
                items.append(((i + 0.5 * (j % 2) + r.uniform(-0.17, 0.17)) * px, (j + r.uniform(-0.12, 0.12)) * py, size * r.choice((0.62, 0.8, 1.0, 1.2)), r.uniform(-0.5, 0.5),
                              r.random()))

        def draw(d):
            for su, sv, q, a, g in items:
                x, y = cv.px(su, sv)
                gold = edge and g < 0.38  # some in worn gold thread
                draw_bat(d, x, y, q * (0.8 if gold else 1.0) * cv.ppu, a, P.rgb8(P.hexf(edge if gold else col)) + (215 if gold else 235,))
        before = cv.img.copy()
        cv.overlay(draw, relief=relief)
        m = np.abs(cv.img - before).sum(axis=2) > 0.04
        cv.mul(1 + m * 0.14 * np.sin((cv.su + cv.sv * 0.6) * 2 * math.pi / 0.015))
    return f


def lay_big_bats(ribs, seed=3, size=0.30, rows=4, v0=0.12, v1=0.92, fill="#2A1013", line=GOLD):
    """R14: big bats, one or two between two ribs (never over a rib, so no fold pulls them), every one with a sharp gold
    outline; drawn at true proportions, a finer place on the atlas does the rest."""
    def f(cv):
        r = random.Random(seed)
        items = []
        for k, (a, b) in enumerate(zip(ribs, ribs[1:])):
            for j in range(rows):
                sv = cv.H * (v0 + (v1 - v0) * (j + (0.25 if k % 2 else 0.70) + r.uniform(-0.05, 0.05)) / rows)
                xa, xb = (float(np.interp(sv, [q[1] for q in ln], [q[0] for q in ln])) for ln in (a, b))
                q = min(size * r.choice((0.86, 1.0, 1.12)), abs(xb - xa) * 0.44)
                if q < size * 0.42 or not q * 0.7 < sv < cv.H - q * 0.6:
                    continue
                items.append(((xa + xb) / 2, sv, q, r.uniform(-0.30, 0.30)))
        w = max(3, round(0.0125 * cv.ppu))

        def draw(d, grow, c):
            for su, sv, q, a in items:
                x, y = cv.px(su, sv)
                if grow:
                    for t in range(12):
                        draw_bat3(d, x + math.cos(t * math.pi / 6) * w, y + math.sin(t * math.pi / 6) * w, q * cv.ppu, a, c)
                else:
                    draw_bat3(d, x, y, q * cv.ppu, a, c)
        before = cv.img.copy()
        cv.overlay(lambda d: draw(d, True, P.rgb8(P.hexf(line) * 1.12)), relief=0.7)
        cv.overlay(lambda d: draw(d, False, P.rgb8(P.hexf(fill))), relief=0.2)
        m = np.abs(cv.img - before).sum(axis=2) > 0.04
        cv.mul(1 + m * 0.10 * np.sin((cv.su + cv.sv * 0.6) * 2 * math.pi / 0.015))
    return f


def lay_crest(sv, size, col):
    """One crest between the shoulder blades, tone on tone: a bat with spread wings under a crescent moon, in raised pile of
    the cape's own black (the dye takes it along)."""
    def f(cv):
        from PIL import ImageDraw
        im = Image.new("L", (cv.w, cv.h), 0)
        d = ImageDraw.Draw(im)
        x, y = cv.px(0.0, sv)
        s = size * cv.ppu
        draw_bat3(d, x, y + 0.10 * s, s, 0.0, 255)
        cy = y - 0.62 * s
        d.ellipse((x - 0.42 * s, cy - 0.42 * s, x + 0.42 * s, cy + 0.42 * s), fill=255)
        d.ellipse((x - 0.33 * s, cy - 0.52 * s, x + 0.33 * s, cy + 0.14 * s), fill=0)
        m = np.asarray(im, np.float32) / 255
        rim = np.clip(m - K.blur(m, max(1.0, 0.012 * cv.ppu)), 0, 1) * 2
        th = np.sin((cv.su * 0.8 + cv.sv) * 2 * math.pi / 0.018)
        cv.mul(1 + m * (col + 0.07 * th) + 0.45 * rim)
        cv.hgt = np.maximum(cv.hgt, m * 0.55)
    return f


def lay_silk(amount=0.10, seed=5, grain=0.022):
    """Heavy silk: a fine diagonal rib and soft cloudy lustre."""
    def f(cv):
        n = noise(cv, 0.26, seed)
        cv.mul(1 + amount * n + 0.045 * np.sin((cv.su + cv.sv) * 2 * math.pi / grain))
    return f


def lay_ribs(lines, w, col, light, groove=0.45, top=1.0):
    """The wing's bones: a round corded ridge down every line, thick at the top and thin at the point, wrapped with thread."""
    def f(cv):
        for ln in lines:
            m, s, d = cord_mask(cv, ln, 1.0)
            ww = w * (0.55 + 0.45 * np.clip(cv.sv / cv.H, 0, 1))
            m = np.clip((ww - d) / (ww * 0.35), 0, 1) * (cv.sv < cv.H * top)
            cv.mul(1 - groove * np.exp(-np.clip(d - ww, 0, None) / 0.040) * (1 - m))
            rnd = np.sqrt(np.clip(1 - (d / np.maximum(ww, 1e-3)) ** 2, 0, 1))
            wrap = 0.84 + 0.26 * (np.sin((s + d * 0.6) * 2 * math.pi / 0.030) > -0.2)
            c = P.hexf(col)[None, None, :] * (0.55 + 0.45 * rnd)[..., None] + P.hexf(light)[None, None, :] * (0.30 * rnd ** 6)[..., None]
            cv.img = cv.img * (1 - m[..., None]) + c * wrap[..., None] * m[..., None]
            cv.hgt = np.maximum(cv.hgt, m * rnd)
    return f


def lay_veins(ribs, mids, n=7, amount=0.30, seed=9, sag=0.10):
    """The skin between the bones: stitched veins that hang from rib to rib like slack ropes, finer ones branching off them."""
    def f(cv):
        r = random.Random(seed)
        lay = np.zeros((cv.h, cv.w), np.float32)

        def at(ln, v):
            return np.interp(v, [q[1] for q in ln], [q[0] for q in ln])
        paths = []
        for k, (a, b) in enumerate(zip(ribs, ribs[1:])):
            m = mids[k]
            for j in range(n):
                v = cv.H * (0.10 + 0.84 * (j + 0.5 + r.uniform(-0.2, 0.2)) / n)
                va, vb = v + r.uniform(-0.04, 0.04), v + r.uniform(-0.04, 0.04)
                s_ = sag * cv.H / 3.6 * r.uniform(0.8, 1.5)
                pts = []
                for q in range(9):
                    u = q / 8
                    sv = va * (1 - u) + vb * u - 4 * s_ * u * (1 - u)
                    pts.append((float(at(a, sv) * (1 - u) + at(b, sv) * u), sv))
                paths.append((pts, 0.0065))
                q = r.randint(2, 6)
                paths.append(([pts[q], (pts[q][0] + r.uniform(-0.06, 0.06), pts[q][1] - r.uniform(0.10, 0.2)), (float(at(m, pts[q][1] - 0.3)), pts[q][1] - r.uniform(0.24, 0.36))], 0.0045))
        im = Image.new("L", (cv.w, cv.h), 0)
        from PIL import ImageDraw
        d = ImageDraw.Draw(im)
        for pts, w in paths:
            d.line([cv.px(*q) for q in pts], fill=255 if w > 0.005 else 170, width=max(1, int(w * 2 * cv.ppu)), joint="curve")
        lay = np.asarray(im, np.float32) / 255
        sh = np.roll(lay, max(1, int(0.010 * cv.ppu)), axis=0)
        cv.mul(1 + amount * lay - 0.22 * np.clip(sh - lay, 0, 1))
        cv.hgt = np.maximum(cv.hgt, lay * 0.55)
    return f


def lay_panels(ribs, amount=0.13):
    """Every panel cut from the cloth in another direction: the nap takes the light differently on both sides of a rib."""
    def f(cv):
        k = np.zeros_like(cv.sv)
        for n, ln in enumerate(ribs[1:-1]):
            x = np.interp(cv.sv, [q[1] for q in ln], [q[0] for q in ln])
            k = np.where(cv.su > x, n + 1, k)
        cv.mul(1 + amount * np.where(k % 2 == 0, 1.0, -0.6))
        d = np.sin((cv.su * np.where(k % 2 == 0, 1.0, -1.0) + cv.sv) * 2 * math.pi / 0.060)
        cv.mul(1 + 0.055 * d)
    return f


def lay_smooth(cv):
    """The nap stays in the colour: in the normal map of these big, grazing-lit pieces it looks like fur."""
    cv.hgt = cv.hgt * 0.25


def lay_tone(k):
    return lambda cv: cv.mul(np.full_like(cv.sv, k))


def lay_depth(bottom=0.12, top=0.0, h=0.5):
    """Lighter towards the hem (road dust and light), darker under the collar."""
    def f(cv):
        cv.mul(1 + bottom * np.clip(1 - cv.sv / (cv.H * h), 0, 1) - top * np.clip(1 - (cv.H - cv.sv) / (0.10 * cv.H), 0, 1))
    return f


def lay_piping(width, gold=0.0, bottom=True, edges=True, top=False, inset=0.0, col=RED, seed=3):
    """A carmine binding along the borders (its own weave and rubbed spots) and a thin gold cord inside it."""
    def f(cv):
        d = np.full_like(cv.sv, 9.0)
        if bottom:
            d = np.minimum(d, cv.sv)
        if top:
            d = np.minimum(d, cv.H - cv.sv)
        if edges and not cv.closed:
            d = np.minimum(d, np.clip(cv.edge, 0, None))
        d = d - inset
        n = noise(cv, 0.07, seed)
        m = ((d >= 0) & (d < width)).astype(np.float32)
        lum = K.blur(cv.img.mean(axis=2), 2.0)
        lum = np.clip(lum / max(1e-3, float(lum.mean())), 0.7, 1.35)
        c = P.hexf(col)[None, None, :] * ((0.80 + 0.32 * np.sin(np.clip(d / width, 0, 1) * math.pi)) * (1 + 0.12 * n) * lum)[..., None]
        cv.mul(1 - 0.42 * np.exp(-np.clip(d - width, 0, None) / 0.022) * (d >= width))
        cv.img = cv.img * (1 - m[..., None]) + c * m[..., None]
        cv.hgt = np.maximum(cv.hgt, m * 0.55)
        if gold:
            g = np.clip((gold - np.abs(d - width - gold * 1.6)) / (gold * 0.45), 0, 1)
            run = np.where(cv.edge < cv.sv, cv.sv, cv.su)
            tw = (0.72 + 0.45 * (np.sin(run * 2 * math.pi / 0.026) > 0)) * (1 - 0.45 * np.clip((n - 0.35) * 3, 0, 1))
            cv.img = cv.img * (1 - g[..., None]) + P.hexf(GOLD)[None, None, :] * tw[..., None] * g[..., None]
            cv.hgt = np.maximum(cv.hgt, g * 0.9)
    return f


def lay_frogging(cv):
    """Black cords from button to button over the plastron, a trefoil knot in the middle of each."""
    lines = []
    for x, z in BUTTONS:
        v = (z - 0.40) / 1.40 * cv.H
        for dv in (-0.022, 0.022):
            lines.append([(-x, v), (-x * 0.5, v + dv), (0, v + dv * 0.4), (x * 0.5, v + dv), (x, v)])
        for s in (-1, 1):
            lines.append([(0, v), (s * 0.045, v + 0.055), (s * 0.075, v + 0.012), (s * 0.02, v - 0.012), (0, v - 0.06)])
    for ln in lines:
        m, s, d = cord_mask(cv, ln, 0.0135)
        cv.mul(1 - 0.45 * np.exp(-np.clip(d - 0.0135, 0, None) / 0.016))
        tw = 0.78 + 0.42 * (np.sin(s * 2 * math.pi / 0.024) > 0)
        cv.img = cv.img * (1 - m[..., None]) + P.hexf(GOLD)[None, None, :] * (0.86 * tw)[..., None] * m[..., None]
        cv.hgt = np.maximum(cv.hgt, m * 0.85)


def lay_moire(seed=5):
    """The plastron's satin: watered silk in the same black."""
    def f(cv):
        n = noise(cv, 0.22, seed)
        w = np.sin((cv.sv + 0.05 * n + 0.02 * np.sin(cv.su * 11)) * 2 * math.pi / 0.055)
        cv.mul(1 + 0.13 * w * (0.4 + 0.6 * np.clip(n + 0.4, 0, 1)))
    return f


def lay_sash_folds(cv):
    n = noise(cv, 0.10, 5)
    s = np.sin((cv.sv + 0.02 * np.sin(cv.su * 2.3) + 0.012 * n) * 2 * math.pi / 0.085)
    cv.mul(1 + 0.24 * s)
    cv.hgt = np.maximum(cv.hgt, 0.4 * np.clip(s, 0, 1))


def lay_sash_end(cv):
    """Pleats down the end, a gold band with small crescents, a bullion fringe below it."""
    cv.mul(1 + 0.16 * np.sin(cv.su * 2 * math.pi / 0.075 + 0.8 * noise(cv, 0.2, 3)))
    f0, f1 = 0.135, 0.235
    band = (cv.sv > f0) & (cv.sv < f1)
    fr = cv.sv <= f0
    thr = 0.55 + 0.55 * np.abs(np.sin(cv.su * math.pi / 0.026))
    g = P.hexf(GOLD)[None, None, :]
    cv.img = np.where(fr[..., None], g * (thr * (1 - 0.35 * np.exp(-((cv.sv - f0) / 0.02) ** 2)))[..., None], cv.img)
    e = np.exp(-(np.minimum(np.abs(cv.sv - f0), np.abs(cv.sv - f1)) / 0.010) ** 2)
    x = (cv.su / 0.062 - np.round(cv.su / 0.062)) * 0.062
    y = cv.sv - (f0 + f1) / 2
    moon = (np.hypot(x, y) < 0.022) & (np.hypot(x - 0.011, y - 0.004) > 0.018)
    cv.img = np.where((band & (moon | (e > 0.4)))[..., None], g * 1.02, np.where(band[..., None], cv.img * 0.55, cv.img))
    cv.hgt = np.maximum(cv.hgt, np.maximum(fr * thr * 0.6, band * (moon | (e > 0.4)) * 0.8))


def lay_fringe(cv):
    """Rolls of bullion: round twisted cords hanging side by side, dark between them."""
    p = 1 / 19
    s = np.abs(np.sin(cv.U / p * math.pi))
    cv.mul((0.34 + 0.82 * s ** 0.7) * (0.90 + 0.16 * (np.sin(cv.V * 2 * math.pi * 13 + cv.U / p * 6) > 0)))
    cv.mul(1 - 0.35 * np.exp(-((1 - cv.V) / 0.14) ** 2))
    cv.hgt = np.maximum(cv.hgt, s * 0.9)


def lay_epaulette(cv):
    """The board's edge: a rope of gold wire."""
    cv.mul(0.74 + 0.42 * (np.sin(cv.U * 2 * math.pi * 26 + cv.V * 6) > 0))
    cv.mul(1 - 0.5 * np.exp(-((cv.V - 0.98) / 0.10) ** 2))


def lay_moon(cv):
    """The board's top: carmine cloth with a crescent moon and three stars worked in gold."""
    r, t = 1 - cv.V, cv.U * 2 * math.pi
    x, y = r * np.cos(t), r * np.sin(t)
    m = (np.hypot(x, y) < 0.74) & (np.hypot(x - 0.32, y) > 0.60)
    for a, b in ((0.40, 0.0), (0.66, 0.38), (0.66, -0.38)):
        m = m | (np.hypot(x - a, y - b) < 0.10)
    g = P.hexf(GOLD)[None, None, :] * (1.05 + 0.18 * np.sin((x + y) * 60))[..., None]
    cv.img = np.where(m[..., None], g, cv.img)
    cv.mul(1 - 0.55 * np.exp(-(cv.V / 0.07) ** 2))
    cv.hgt = np.maximum(cv.hgt, m * 0.8)


def lay_garnet(cv):
    """Dull garnet: deep, cloudy, a soft lighter side, a gold rim."""
    v = cv.V
    m = v > 0.55
    n = noise(cv, 0.05, 3)
    cv.img = np.where(m[..., None], P.hexf("#6E1F2B")[None, None, :] * (0.60 + 0.55 * np.clip(v - 0.55, 0, 1) + 0.28 * np.sin(cv.U * 2 * math.pi + 1.0) + 0.12 * n)[..., None], cv.img)
    cv.mul(1 - 0.55 * np.exp(-((v - 0.55) / 0.04) ** 2))


def lay_bat_plate(cv):
    """The brooch's wings: a brushed plate, a little darker towards its lower edge."""
    cv.mul(0.88 + 0.22 * (cv.V % 0.5) * 2)


def styles():
    cap = U.lay_highlight_cap(0.84)
    st = {}
    vel = dict(col=main_col(), weave=0.0, slub=0.0, mottle=0.08, relief=0.5, ridge=0.85, edge_light=0.10)
    wear = W.lay_edge_wear("#8A7F80", 0.020, 0.40, 47)
    princess = [(0.60, 0.0), (0.585, 0.20), (0.60, 0.42), (0.66, 0.60), (0.72, 0.80)]
    st["coat_torso"] = dict(vel, density=1.0, layers=[
        lay_velvet(0.110, 0.24, seed=3), U.lay_creases(10, 0.25, 35, 0.17), lay_cords([princess, [(-a, b) for a, b in princess]], 0.0125, RED), lay_sheen(), cap])
    st["skirt"] = dict(vel, fold_amount=0.46, density=1.1, layers=[
        lay_velvet(0.130, 0.30, seed=11), U.lay_linen_folds(0.36, 0.08), U.lay_creases(7, 0.4, 41, 0.15), W.lay_road_dust(0.40, 0.30, 45, MUD),
        lay_vine(hem_path(0.150, -0.93, 0.95), 0.058, 0.105, seed=15, wear=0.32), lay_piping(0.050, 0.010, seed=5), wear, lay_sheen(), cap])
    silk = dict(col=RED, weave=0.0, mottle=0.08, fold_amount=0.44, ridge=0.45, edge_light=0.0)
    st["skirt_lining"] = dict(silk, layers=[lay_silk(), W.lay_road_dust(0.4, 0.40, 51, MUD), cap])
    st["cape"] = dict(vel, fold_amount=0.50, ridge=1.1, density=1.12, layers=[
        lay_tone(0.90), lay_velvet(0, 0, 0.16, 21), lay_smooth, U.lay_linen_folds(0.30, 0.09), U.lay_creases(9, 0.3, 43, 0.14), lay_panels(CAPE_RIBS), lay_veins(CAPE_RIBS, CAPE_MID, 6, 0.50), lay_depth(0.25, 0.25),
        W.lay_road_dust(0.40, 0.26, 45, MUD),
        lay_vine(hem_path(0.185, -0.95, 0.95), 0.074, 0.125, seed=15, wear=0.22), lay_ribs(CAPE_RIBS[1:-1], 0.036, RED, RED_L), lay_piping(0.062, 0.0115, seed=7), wear, U.lay_frayed(49, 0.015), lay_sheen(None, 0.20), cap])
    if v3():  # half the rubbing, one crest
        st["cape"] = dict(vel, fold_amount=0.44, ridge=1.1, density=1.12, layers=[
            lay_tone(0.90), lay_velvet(0, 0, 0.08, 21), lay_smooth, U.lay_linen_folds(0.16, 0.09), U.lay_creases(5, 0.3, 43, 0.07), lay_panels(CAPE_RIBS, 0.10), lay_veins(CAPE_RIBS, CAPE_MID, 6, 0.24), lay_depth(0.25, 0.25),
            W.lay_road_dust(0.30, 0.22, 45, MUD), lay_sheen(None, 0.10), lay_crest(CREST_V * CAPE_RIBS[0][-1][1], 0.37, 0.36),
            lay_vine(hem_path(0.185, -0.95, 0.95), 0.074, 0.125, seed=15, wear=0.18), lay_ribs(CAPE_RIBS[1:-1], 0.036, RED, RED_L), lay_piping(0.062, 0.0115, seed=7),
            W.lay_edge_wear("#8A7F80", 0.014, 0.22, 47), U.lay_frayed(49, 0.015), cap])
        st["collar_band"] = dict(col=RED, weave=0.0, slub=0.0, mottle=0.10, relief=0.5, edge_light=0.10, density=1.2, layers=[
            lay_velvet(0, 0, 0.12, 37), lay_cords([[(-1, 0.20), (1, 0.20)], [(-1, 0.80), (1, 0.80)]], 0.0135), cap])
    st["cape_lining"] = dict(silk, layers=[lay_silk(0.12, 7), lay_big_bats(CAPE_RIBS, 13, 0.33, 4, 0.10, 0.93) if v3() else lay_bats("#2A1013", GOLD, 0.52, 0.42, 0.215, 13), lay_ribs(CAPE_RIBS[1:-1], 0.016, RED_D, RED), W.lay_road_dust(0.4, 0.40, 53, MUD), cap])
    st["collar"] = dict(vel, fold_amount=0.34, density=1.25, layers=[
        lay_velvet(0, 0, 0.18, 23), lay_smooth, lay_ribs(COLLAR_RIBS[1:-1], 0.021, GOLD, GOLD_L, 0.45), lay_piping(0.050, 0.010, bottom=False, top=True, seed=9), lay_sheen(), cap])
    st["collar_lining"] = dict(silk, fold_amount=0.36, layers=[
        lay_silk(0.12, 9), lay_big_bats(COLLAR_RIBS, 23, 0.26, 1, 0.42, 0.98) if v3() else lay_bats("#2A1013", GOLD, 0.40, 0.27, 0.165, 23), lay_ribs(COLLAR_RIBS[1:-1], 0.013, RED_D, RED, 0.3), lay_depth(-0.45, 0.0, 0.5),
        lay_piping(0.026, 0.0, bottom=False, top=True, col=GOLD, seed=11), cap])
    st["sleeve"] = dict(vel, fold_amount=0.42, ridge=0.8, density=1.0, layers=[
        lay_velvet(0.110, 0.24, seed=17), U.lay_creases(9, 0.4, 49, 0.17), lay_cords([[(0.0, 0.16), (0.0, 0.92)]], 0.013, RED), lay_sheen(), cap])
    red = dict(col=RED, weave=0.0, slub=0.0, mottle=0.12, relief=0.5, edge_light=0.12)
    st["cuff"] = dict(red, density=1.2, layers=[
        lay_velvet(0, 0, 0.2, 31), lay_vine(lambda cv: [(q, cv.H * 0.40) for q in np.linspace(-cv.half_at(cv.H * .40), cv.half_at(cv.H * .40), 60)], 0.058, 0.098, seed=33),
        lay_cords([[(-1, 0.72), (1, 0.72)], [(-1, 0.10), (1, 0.10)]], 0.013), cap])
    st["stand_collar"] = dict(red, density=1.2, layers=[lay_velvet(0, 0, 0.2, 35), lay_piping(0.026, 0.0, bottom=False, top=True, col=GOLD), cap])
    st["plastron"] = dict(col=main_col(), weave=0.0, mottle=0.06, relief=0.5, density=1.45, edge_light=0.05, layers=[
        lay_moire(), lay_frogging, lay_piping(0.030, 0.0, bottom=False, top=False, seed=13), cap])
    st["sash"] = dict(red, density=1.2, layers=[lay_silk(0.08), lay_sash_folds, cap])
    st["sash_knot"] = dict(red, density=1.3, layers=[lambda cv: cv.mul(1 + 0.25 * np.sin(cv.U * 2 * math.pi * 7 + cv.V * 4)), cap])
    st["sash_end"] = dict(red, density=1.4, layers=[lay_silk(0.08), lay_sash_end, cap])
    side = [[(0.5, 0.0), (0.5, 0.93)]]
    st["trousers"] = dict(col=SLATE, weave=0.06, weave_period=0.028, diag=True, mottle=0.10, relief=0.4, density=0.85, layers=[
        U.lay_linen_folds(0.16, 0.12), U.lay_creases(8, 0.5, 57, 0.18), lay_cords(side, 0.046, RED, 0.5), lay_cords(side, 0.012), U.lay_ash_dust(0.15, 23, 0.0, "#6A5F50"), cap])
    st["trousers_seat"] = dict(col=SLATE, weave=0.06, weave_period=0.028, diag=True, mottle=0.08, density=0.60, layers=[U.lay_linen_folds(0.16, 0.08)])
    # metal
    gold = dict(kind="brass", col=GOLD, patina=0.30)
    st["gold"] = dict(gold, density=2.0, layers=[lay_button])
    st["gold_plain"] = dict(gold, density=1.2)
    st["epaulette"] = dict(gold, density=1.3, layers=[lay_epaulette])
    st["moon"] = dict(col=RED_D, weave=0.0, mottle=0.10, density=1.5, edge_light=0.0, layers=[lay_moon])
    st["fringe"] = dict(gold, density=1.2, layers=[lay_fringe])
    st["brooch"] = dict(gold, density=1.8, layers=[lay_garnet])
    st["ring_gem"] = dict(gold, density=1.8, layers=[lay_garnet])
    st["bat"] = dict(gold, patina=0.10, density=1.3, layers=[lay_bat_plate])
    st["cord"] = dict(gold, density=0.8, layers=[lambda cv: cv.mul(0.72 + 0.45 * (np.sin(cv.U * 2 * math.pi * 1 + cv.V * 2 * math.pi * 22) > 0))])
    st["chainlinks"] = dict(gold, layers=[U.engrave_links()])
    st["key"] = dict(kind="brass", col=IRON, patina=0.45, density=1.0, layers=[lambda cv: cv.mul(1 + 0.25 * noise(cv, 0.03, 5))])
    st["tassel"] = dict(gold, density=1.4, layers=[lambda cv: cv.mul(np.where(cv.V > 0.45, 0.75 + 0.4 * (np.sin(cv.U * 2 * math.pi * 14) > 0), 1.0))])
    # leather
    st["boot"] = dict(kind="leather", col=BOOT, layers=[U.lay_scuffs(0.24, 65, "#6A5A4E"), W.lay_road_dust(0.40, 0.45, 81, MUD)])
    st["boot_shaft"] = dict(kind="leather", col=BOOT, density=0.95, layers=[
        U.lay_scuffs(0.22, 67, "#6A5A4E"), U.lay_creases(9, 0.6, 68, 0.2), U.lay_sewn_seams((0.0,), 0.5, 1.4), lay_piping(0.040, 0.0, bottom=False, top=True, inset=0.03, col=GOLD, seed=15)])
    st["glove"] = dict(kind="leather", col=SUEDE, density=0.9, layers=[U.lay_scuffs(0.14, 45, "#8A7C66"), U.lay_creases(8, 0.6, 46, 0.18),
                                                                       lay_cords([[(q, 0.55), (q, 0.92)] for q in (-0.10, 0.0, 0.10)], 0.007, "#4E4843")])
    for v in st.values():
        v.setdefault("layers", [])
    return st


# ---------------------------------------------------------------------------------------------------------------
# outfit


def outfit(body):
    K.CFG["glow"], K.CFG["neon"] = [], []
    base, ct = legs(), uniform()
    al = {p.name: p for p in base + ct}

    def rad(q):
        return Vector((q.x, q.y, 0)).normalized()

    def fit(p, parts, out_dir, reach, tol, poses=("rest", "walk", "run", "run2")):
        wt = p.weights if callable(p.weights) else U.w_fixed({p.weights: 1.0})
        print(f"  {p.name}: points moved", K.push_out_body(p.rows, K.pose_frames(body, parts, poses), wt, out_dir, reach=reach, tol=tol))
    leg = ("LeftUpperLeg", "RightUpperLeg", "LeftLowerLeg", "RightLowerLeg")
    for sd, sx in (("Left", 1.0), ("Right", -1.0)):
        fit(al["sleeve_" + sd], ("UpperTorso", sd + "UpperArm"), Vector((sx, 0, 0)), 0.2, 0.008)
    tr = al["trousers_Left"]
    fit(tr, ("LowerTorso", "LeftUpperLeg", "LeftLowerLeg"), lambda q: Vector((q.x - 0.34, q.y, 0)).normalized(), 0.12, 0.01)
    base.append(mirror(tr))
    fit(al["coat_torso"], ("UpperTorso", "LeftUpperArm", "RightUpperArm"), lambda q: Vector((-math.copysign(1, q.x), 0, 0)), 0.16, 0.01)
    fit(al["coat_torso"], ("UpperTorso",), rad, 0.10, 0.004, ("rest",))
    fit(al["trousers_seat"], ("LowerTorso",) + leg, rad, 0.12, 0.008)
    fit(al["stand_collar"], ("UpperTorso",), rad, 0.2, 0.004, ("rest",))
    sk = skirt()
    fit(sk, ("LowerTorso", "LeftUpperLeg", "LeftLowerLeg"), rad, 0.24, 0.030)
    back = lambda q: Vector((q.x * 0.35, 1.0, 0)).normalized() if q.y > 0.1 else rad(q)  # noqa: E731  the calf of the kicked-back leg
    fit(sk, ("LeftLowerLeg",), back, 0.46 if v3() else 0.34, 0.115 if v3() else 0.075, ("run", "run2"))
    skirts = [sk, mirror(sk)]
    boots = boots_gloves(body)
    gloves = {p.name: p for p in boots if p.name.startswith("glove_")}
    capes = [cape()] if not cape_cfg()["halves"] else [cape(1.0), cape(-1.0)]
    fr = K.pose_frames(body, (), ("rest", "walk", "run", "run2"))
    for cp in capes:
        for sd, sx in (("Left", 1.0), ("Right", -1.0)):
            if cp.name.endswith(FLIP[sd]):
                continue
            print("  cape off the sleeve:", Q.clear_sleeve(cp, al["sleeve_" + sd], fr, sx, cape_w, margin=0.045, reach=0.24),
                  Q.clear_sleeve(cp, al["cuff_" + sd], fr, sx, cape_w, Vector((0.80, -0.15, 0.20)), margin=0.075, reach=0.40, z_min=-0.6),
                  Q.clear_sleeve(cp, gloves["glove_" + sd], fr, sx, cape_w, Vector((0.80, -0.15, 0.0)), margin=0.070, reach=0.40, z_min=-0.9))
        cp.measure()
    mark_cape(capes[0])
    pcs = base + ct + skirts + capes + big_collar() + ornaments() + cape_points(capes[0]) + boots
    for p in pcs:
        p.measure()
        if p.double and callable(p.weights) and not p.double.get("rim_only"):
            p.weights = Q.shell_weights(p)
    return pcs


TITLES = {"v1a": "Wladca Nocy v1a - kolnierz jak skrzydla nietoperza, jedna peleryna z piecioma wycieciami",
          "v1b": "Wladca Nocy v1b - gladki okragly kolnierz, peleryna rozcieta posrodku na dwa skrzydla",
          "v3": "Wladca Nocy v3 - nietoperze ze zlotym konturem w podszewce, lamowka pod kolnierzem, spokojny tyl z jednym znakiem",
          "v2": "Wladca Nocy v2 - kolnierz jak skrzydla nietoperza, peleryna na szesciu zebrach, czarny mundur ze starym zlotem"}
LAYER_NAMES = {
    "L1_Spodnie": "lupkowe spodnie z karminowo-zlotym lampasem",
    "L2_Mundur": "czarny mundur: plastron ze zlotym szamerunkiem, dwa rzedy guzikow, stojka, rekawy, karminowe mankiety, poly rozciete z przodu",
    "L3_Peleryna": "peleryna wycieta jak skrzydlo nietoperza, zebra, haft nietoperzy w podszewce (kosci Cape1..Cape3)",
    "L4_Kolnierz": "wielki stojacy kolnierz z karminowa podszewka, zlote zebra i pazurki",
    "L5_Ozdoby": "epolety z fredzlami, brosza-nietoperz z matowym granatem, lancuchy, akselbanty, szarfa, klucz do krypty",
    "L6_Buty": "huzarskie buty ze zlotym brzegiem i chwostem, zamszowe rekawiczki, pierscienie"}


# ---------------------------------------------------------------------------------------------------------------
# build


SHOTS = {  # pose, yaw, centre z, ortho scale, pitch (z of the view direction)
    "front": ("rest", 0, 0.65, 6.2, 0.18), "three": ("rest", -35, 0.65, 6.2, 0.18), "three2": ("rest", 35, 0.65, 6.2, 0.18),
    "side": ("rest", -90, 0.65, 6.2, 0.18), "side2": ("rest", 90, 0.65, 6.2, 0.18),
    "back": ("rest", 180, 0.65, 6.2, 0.18), "back3": ("rest", 145, 0.65, 6.2, 0.18), "back4": ("rest", 215, 0.65, 6.2, 0.18),
    "runf": ("run", -30, 0.65, 6.2, 0.18), "runs": ("run", -90, 0.65, 6.2, 0.18), "runb": ("run", 160, 0.65, 6.2, 0.18),
    "runs2": ("run", 90, 0.65, 6.2, 0.18), "runb2": ("run", 205, 0.65, 6.2, 0.18), "walkb": ("walk", 180, 0.65, 6.2, 0.18), "walks": ("walk", -90, 0.65, 6.2, 0.18),
    "r2b": ("run2", 180, 0.65, 6.2, 0.18), "r2s": ("run2", 90, 0.65, 6.2, 0.18), "r2s2": ("run2", -90, 0.65, 6.2, 0.18), "r2f": ("run2", 0, 0.65, 6.2, 0.18),
    "pcam": ("walk", 165, 0.65, 6.2, 0.70), "zneck": ("rest", 0, 2.0, 3.2, 0.05), "zneckb": ("rest", 180, 2.0, 3.2, 0.3),
    "zchest": ("rest", 25, 1.3, 2.6, 0.12), "zbelt": ("rest", 35, 0.0, 2.4, 0.2), "zbelt2": ("rest", -45, 0.0, 2.4, 0.2),
    "zshl": ("rest", 60, 1.5, 2.4, 0.3), "ztop": ("rest", 180, 1.6, 3.6, 1.6), "zhem": ("rest", 180, -1.0, 3.2, 0.2), "zrr": ("run", -90, 0.6, 3.4, 0.15),
    "zrl": ("run", 60, 0.6, 3.4, 0.15), "under": ("run", 200, 0.0, 5.0, -0.35),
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
    """(albedo, height, dye mask): the mask from painting again with two greys as the black: where only the black moved,
    the pixel is dyed."""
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


BIG = ("coat_torso", "sleeve_", "cuff_", "plastron", "collar", "cape", "skirt_", "trousers_", "sash", "stand_collar", "glove_", "boot_shaft", "epaulette", "moon", "fringe", "key", "brooch_bat")


def check_layers(body, objs):
    """Cloth through cloth: pairs of pieces whose triangles cut each other in the rest, the walk and the run (pieces
    sewn or pinned together on purpose are left out)."""
    sewn = ({"coat", "sleeve"}, {"coat", "stand"}, {"coat", "plastron"}, {"coat", "skirt"}, {"coat", "collar"}, {"coat", "sash"}, {"cape", "collar"}, {"plastron", "stand"},
            {"plastron", "sash"}, {"plastron", "skirt"}, {"skirt", "sash"}, {"cuff", "sleeve"}, {"cuff", "glove"}, {"sleeve", "glove"}, {"boot", "trousers"}, {"collar", "stand"},
            {"epaulette", "sleeve"}, {"epaulette", "fringe"}, {"epaulette", "moon"}, {"epaulette", "coat"}, {"fringe", "sleeve"}, {"plastron", "brooch"})

    def fam(n):
        return n.split("_")[0]

    def joined(a, b):
        return fam(a) == fam(b) or {fam(a), fam(b)} in sewn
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
    K.CFG.update({"bg": BLACK_D, "shadow_prefixes": ("chain_", "brooch", "front_button", "aiguillette", "key", "clasp"), "shadow_rims": (),
                  "receivers": ("L2_Mundur", "L3_Peleryna"),
                  "title_roblox": f"Wladca Nocy {variant} - tylko mapy Roblox (kolor, normal, MR)"})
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
    atlas_img = K.to_image("wn_albedo", albedo)
    ao_img = bpy.data.images.new("wn_ao", ATLAS, ATLAS, alpha=False, float_buffer=False)
    ao_img.colorspace_settings.name = "Non-Color"
    layers = {}
    for p in pcs:
        layers.setdefault(p.layer, []).append(p)
    nrm_img = bpy.data.images.load(save(K.normal_map(height), "normal.png"))
    nrm_img.colorspace_settings.name = "Non-Color"
    em_img = bpy.data.images.new("wn_em", 8, 8, alpha=False)
    mr_img = bpy.data.images.new("wn_mr", K.PROP_SIZE, K.PROP_SIZE, alpha=False)
    mats = K.make_layer_materials(sorted(layers), atlas_img, mr_img, em_img, ao_img, nrm_img)
    objs, tris = [], {}
    for lname in sorted(layers):
        mats[lname].name = "WladcaNocy_" + lname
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
    bpy.ops.export_scene.gltf(filepath=os.path.join(out, f"{variant}_wladca_nocy.glb"), export_format="GLB", use_selection=True,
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
    lay = {pose: sum(v for k, v in r["cuts"].items() if k.startswith(pose + ":")) for pose in ("rest", "walk", "run")}
    return {
        "rzecz": "postac.wladca_nocy", "wersja": variant, "cialo": "postac.cialo_b v3",
        "trojkaty_warstwy": r["tris"], "trojkaty_razem": r["total"], "limity": {"stroj": 12000, "cel": "9000-11000", "warstwa": 4000},
        "w_limicie": r["total"] <= 11000 and max(r["tris"].values()) <= 4000,
        "warstwy": LAYER_NAMES,
        "materialy": {"czarny aksamit (barwiony)": BLACK, "karminowy jedwab": RED, "karminowy aksamit mankietow": RED, "czarna mora plastronu": BLACK,
                      "welna spodni": SLATE, "skora butow": BOOT, "zamsz rekawiczek": SUEDE, "stare zloto": GOLD, "granat": "#6E1F2B", "stary braz klucza": IRON},
        "akcesoria": ["epolety z fredzlami", "brosza-nietoperz z granatem", "dwa lancuchy", "akselbanty", "szarfa z fredzlami", "klucz do krypty", "trzy pierscienie",
                      "chwosty przy butach", "zlote pazurki kolnierza", "rekawiczki"],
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
