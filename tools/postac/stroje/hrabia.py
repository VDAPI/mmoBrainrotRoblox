"""Outfit "Hrabia" (postac.hrabia): the count, a skin for every class (the old outfit_lc_tailcoat_count) on body B v3
(tools/postac/cialo_b.py).

Signature (read from the player's camera, behind and above): a narrow burgundy tailcoat whose two long tails part from a
row of gold buttons at the waist and end in two points like a swallow's tail, their vent edges turned out so that the pale
patterned lining draws a light fork on the dark cloth; a piped back seam, a high black collar with a white shirt collar
over it. In front a high white jabot. Unlike Szlachcic (puffs, lace wings, a flared skirt): one narrow, straight line.

Layers (one 1024 atlas; all of it layered clothing, nothing rigid):
  L1_Spodnie     knee breeches with a gold side cord, the shirt collar and the stock
  L2_Kamizelka   the black waistcoat with gold buttons, the jabot, the brooch, the watch on its chain, the monocle
  L3_Frak        the coat's body, sleeves, cuffs, lapels, the high collar, the front buttons
  L4_Poly        the two tails (bones Cape1..Cape3 together with each one's own thigh), the half belt, the back buttons
  L5_Buty        riding boots with turned tops and tassels, lace ruffles at the wrists, kid gloves, the signet ring

Versions:
  v1a  the swallowtail: the front cut away at the waist, two pointed tails to the ankles
  v1b  the long court coat: skirts from the front edge round to the vent, a straight hem at the knee, a low turned collar
  v2   v1a developed (accepted at 100)
  v3   (default) v2 polished for the game: the collar a third lower and closer at the nape (long hair hangs over it), its front
       corner closed, narrower upper sleeves, the velvet's stripes half as strong, clean twill breeches with a seam

The dye mask (vN_maska.png, white = dyed) is the burgundy velvet.

CLI: /tmp/bpyenv/bin/python -I tools/postac/stroje/hrabia.py --templates DIR --out DIR --variant v3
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
import hrabia_kit as Q  # noqa: E402
import uczen_akademii as U  # noqa: E402
import wedrowiec as W  # noqa: E402
import zelazny_lord_kit as ZK  # noqa: E402
from hrabia_kit import mix, noise, strip, stud, tube  # noqa: E402
from uczen_akademii import G, K, P, Piece, X, Y, Z, interp, lerp, ss, torso_w  # noqa: E402

ATLAS = K.ATLAS
VARIANT = "v3"

# --- palette: burgundy velvet, black, old gold, ivory --------------------------------------------------------------
VEL, VEL_D, VEL_L = "#502A2B", "#2B1719", "#85595A"
BLACK, BLACK_D, BLACK_L = "#2B2729", "#171416", "#615A58"
GOLD, GOLD_D, GOLD_L = "#A8854B", "#5B4526", "#D0B071"
WHITE, WHITE_D = "#D3CCBC", "#8F8674"
LINING, LINING_D = "#C4B89E", "#7A3F43"
BREECH, BREECH_D = "#827868", "#544C41"
BOOT, BOOT_TOP = "#2A2321", "#5F4735"
KID = "#A79C89"
GARNET = "#7A1F2C"
MUD = "#6B5E50"
main_override = None

for _s, _q in (("linen", (0.93, 0.0, 0.0, 0.0)), ("silk", (0.68, 0.0, 0.0, 0.0)), ("leather", (0.50, 0.0, 0.0, 0.0)),
               ("glass", (0.12, 0.0, 0.0, 0.0))):
    if _s not in K.SLOTS:
        K.SLOTS.append(_s)
    K.SLOT_PROPS[_s] = _q

CAPE_CHAIN = [("Cape1", Vector((0.0, 0.42, 0.34)), Vector((0.0, 0.62, -0.55))),
              ("Cape2", Vector((0.0, 0.62, -0.55)), Vector((0.0, 0.72, -1.15))),
              ("Cape3", Vector((0.0, 0.72, -1.15)), Vector((0.0, 0.82, -1.80)))]
CAPE_SWING = {"rest": (0.0, 0.0, 0.0), "walk": (17.0, 18.0, -12.0), "run": (42.0, 38.0, -52.0)}


def main_col():
    return main_override or VEL


def pal():
    return {"main": main_col(), "main_d": VEL_D, "main_l": VEL_L, "thread": WHITE, "acc": LINING, "acc_d": LINING_D, "acc_l": WHITE}


U.pal = W.pal = pal  # the shared painter layers take this outfit's colours


def is_b():
    return VARIANT == "v1b"


def is_3():
    return VARIANT == "v3"


def low_nape(rows, base):
    """v3: the collar behind the ears a third lower and drawn in towards the neck; the front keeps its height."""
    if not is_3():
        return
    for row in rows:
        for q in row:
            k = ss(-0.05, 0.62, q.y / max(1e-3, math.hypot(q.x, q.y)))
            up = max(0.0, q.z - base)
            q.z -= 0.42 * k * up
            q.y *= 1 - 0.30 * k * ss(0.0, 0.25, up)
            q.x *= 1 - 0.10 * k * ss(0.0, 0.25, up)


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
# L1 breeches, stock, shirt collar


def legs(hb):
    L = "L1_Spodnie"
    pcs = [p for p in U.shirt() if p.name.startswith("trousers_")]
    for p in pcs:
        p.layer, p.style = L, "breeches_" + p.name.split("_")[1]
        p.rows = p.rows[1:]  # they end in the boots' tops
        sx = 1.0 if p.name.endswith("Left") else -1.0
        p.rows.append(G.ring(Vector((sx * 0.335, 0.0, -0.10)), 0.285, 0.285, 2.1, len(p.rows[0])))
        p.measure()
    rows = [G.ring(Vector((0, 0, z)), a, b, 2.4, 16) for z, a, b in
            ((-0.42, 0.540, 0.260), (-0.27, 0.640, 0.338), (-0.08, 0.674, 0.394), (0.12, 0.674, 0.400), (0.42, 0.660, 0.398))]
    for row, k in ((rows[0], 0.75), (rows[1], 0.50), (rows[2], 0.10)):  # the crotch: drawn in between the thighs
        for q in row:
            q.y *= 1 - k * math.exp(-(q.x / 0.17) ** 2)
    pcs.append(Piece("trousers_seat", L, "linen", "breeches_seat", U.w_trunk, rows=rows, closed=True))
    r, rows = random.Random(9), []
    for z, a, b in ((1.70, 0.545, 0.350), (1.80, 0.470, 0.345), (1.86, 0.482, 0.362), (1.94, 0.462, 0.360)):
        row = G.ring(Vector((0, 0.01, z)), a, b, 2.1, 14)
        for q in row:
            q.z += r.uniform(-0.006, 0.006)
        rows.append(row)
    pcs.append(Piece("stock", L, "linen", "stock", "UpperTorso", rows=rows, closed=True, inside=Vector((0, 0, 1.8))))
    # the shirt's collar: stands over the coat's at the back, its two points beside the chin
    C, rows = 17, []
    for j, (z, a, b) in enumerate(((1.84, 0.555, 0.430), (1.98, 0.625, 0.590), (2.16, 0.700, 0.700), (2.33, 0.722, 0.722))):
        g = lerp(30.0, 40.0, j / 3)
        row = G.ring(Vector((0, 0.01, z)), a, b, 2.6, C, -90 + g, 270 - g)
        for i, q in enumerate(row):
            e = abs(2 * i / (C - 1) - 1)
            q.z += (j / 3) * (0.02 + 0.06 * ss(0.72, 1.0, e) - 0.05 * ss(0.35, 0.65, e) * (1 - ss(0.72, 1.0, e)) - (0.03 if is_b() else 0.0))
        rows.append(row)
    low_nape(rows, 1.80)
    K.push_out_head(rows, hb, 0.040 if is_3() else 0.075)
    pcs.append(Piece("shirt_collar", L, "linen", "shirt_collar", "UpperTorso", rows=rows, closed=False, inside=Vector((0, 0, 2.0)),
                     double={"thick": 0.016, "style": "shirt_collar", "slot": "linen", "density": 0.6}))
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# L2 waistcoat, jabot, watch, monocle


def on_vest(x, z, out=0.0):
    return on_front(x, max(z, 0.30), out - 0.040)


def waistcoat():
    L, C, rows = "L2_Kamizelka", 15, []
    for j, z in enumerate((0.05, 0.20, 0.36, 0.55, 0.78, 1.02, 1.28, 1.52, 1.74)):
        half = interp(z, [0.05, 0.36, 0.95, 1.74], [66.0, 66.0, 58.0, 60.0])
        row = []
        for i in range(C):
            e = 2 * i / (C - 1) - 1
            p = on_torso(-90 + half * e, max(z, 0.30), -0.040 + 0.030 * ss(0.36, 0.05, z))
            p.z = z - (0.17 * math.exp(-((abs(e) - 0.17) / 0.11) ** 2) * (1 - j / 2) if j < 2 else 0.0)  # two points
            p.y -= 0.016 * math.exp(-(e / 0.35) ** 2) * ss(0.4, 0.9, z)
            row.append(p)
        rows.append(row)
    pcs = [Piece("vest", L, "silk", "vest", U.w_trunk, rows=rows, closed=False, inside=Vector((0, 0.2, 1.0)),
                 double={"thick": 0.022, "style": "vest", "slot": "silk", "density": 0.2, "rim_only": True})]
    vw = Q.surf_weights(pcs[0])
    for k, z in enumerate((0.72, 0.58, 0.44, 0.30)):  # its buttons, under the jabot's end
        c = on_vest(0.0, z, 0.018)
        pcs.append(stud(c, Vector((0, -1, 0.05)), 0.036, f"vest_button_{k}", L, U.w_fixed(vw(c)), "gold", "metal", 6, "button"))
    # the jabot: tiers of gathered lawn edged with lace, each over the next one
    tiers = [(1.09, 0.76, 0.160, 0.230, 0), (1.33, 0.97, 0.175, 0.285, 1), (1.56, 1.19, 0.160, 0.290, 2), (1.77, 1.41, 0.110, 0.250, 3)]
    for z1, z0, w1, w0, k in tiers:
        C, rows, F = 19, [], []
        for j in range(4):
            v = j / 3
            row, f2 = [], []
            for i in range(C):
                e = 2 * i / (C - 1) - 1
                hw = lerp(w0, w1, v ** 0.7)
                f = math.cos(e * math.pi * 3.6 + k * 0.9) * (0.75 + 0.25 * math.sin(i * 2.1 + k))
                z = lerp(z0, z1, v) + (0.075 * abs(e) ** 1.7 - 0.012 * f) * (1 - v)
                p = on_front(hw * e, z, 0.0)
                p.y -= 0.040 + 0.012 * k + (0.060 + 0.046 * f) * (1 - v) ** 0.8
                row.append(p)
                f2.append(f * (1 - 0.6 * v))
            rows.append(row)
            F.append(f2)
        pcs.append(Piece(f"jabot_{k}", L, "linen", "jabot", "UpperTorso", rows=rows, closed=False, fold=F, inside=Vector((0, 0, lerp(z0, z1, 0.5))),
                         double={"thick": 0.012, "style": "jabot_in", "slot": "linen", "density": 0.35}, share="jabot"))
    c = on_front(0.0, 1.76, 0.0) - Y * 0.105  # the brooch at the throat: a garnet in a gold rim
    o = Vector((0, -1, 0.22)).normalized()
    pcs.append(Piece("brooch", L, "metal", "brooch", "UpperTorso", rows=G.lathe(c, o, [(0.082, -0.02), (0.088, 0.016), (0.060, 0.034)], 10),
                     closed=True, uvmode="norm", caps=(None, c + o * 0.050), inside=c - o * 0.01))
    # the watch: drawn out of its pocket, hanging from the third button on a chain, with a fob seal
    cw = on_vest(-0.235, 0.47, 0.030)
    o = Vector((-0.22, -1, 0.10)).normalized()
    wt = U.w_fixed(vw(cw))
    pcs.append(Piece("watch", L, "metal", "gold", wt, rows=G.lathe(cw, o, [(0.100, -0.02), (0.118, 0.006), (0.104, 0.026)], 12), closed=True,
                     uvmode="norm", inside=cw, share="watch_case"))
    pcs.append(W.disc(cw + o * 0.012, o, 0.104, "watch_dial", L, wt, "watch", "silk", depth=0.022, dome=0.004, segs=12))
    top = cw + Z * 0.105
    pcs.append(stud(top, Z, 0.022, "watch_crown", L, wt, "gold", "metal", 5, "button"))
    p0 = on_vest(0.0, 0.58, 0.045)
    pcs += U.chain_tube(p0, top, Vector((-0.01, -0.02, -0.15)), "chain_watch", L, vw, 0.013, 8)
    p2 = on_vest(0.27, 0.42, 0.030)
    pcs += U.chain_tube(p0, p2, Vector((0.02, -0.02, -0.19)), "chain_watch_2", L, vw, 0.013, 8)
    c = on_vest(0.12, 0.50, 0.050)
    c.z = 0.42
    pcs.append(Piece("fob", L, "metal", "brooch", U.w_fixed(vw(c)), rows=G.lathe(c, -Z, [(0.012, -0.05), (0.030, -0.01), (0.026, 0.02), (0.036, 0.055)], 6),
                     closed=True, uvmode="norm", caps=(None, c - Z * 0.060), inside=c, share="fob"))
    # the monocle on a silk cord, let down from the lapel
    c = on_vest(0.205, 0.655, 0.045)
    o = Vector((0.25, -1, 0.05)).normalized()
    wt = U.w_fixed(vw(c))
    u, v = o.cross(Z).normalized(), Z
    ring = [c + (u * math.cos(2 * math.pi * k / 10) + v * math.sin(2 * math.pi * k / 10)) * 0.082 for k in range(10)]
    pcs.append(tube(ring, 0.015, 3, "monocle", L, "metal", "chainlinks", wt, closed=True, inside=c))
    pcs.append(Piece("monocle_glass", L, "glass", "glass", wt, rows=G.lathe(c - o * 0.004, o, [(0.080, 0.0), (0.045, 0.010)], 10), closed=True,
                     uvmode="norm", caps=(None, c + o * 0.010), inside=c - o * 0.1))
    pcs += U.chain_tube(on_vest(0.33, 1.44, 0.075), c + Z * 0.085, Vector((0.05, -0.02, -0.10)), "chain_monocle", L, vw, 0.010, 7)
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# L3 the coat


CZ = [0.33, 0.44, 0.58, 0.76, 0.95, 1.16, 1.36, 1.52, 1.66, 1.76, 1.85]
CX = [0.400, 0.375, 0.345, 0.315, 0.300, 0.305, 0.325, 0.345, 0.350, 0.330, 0.290]  # half the opening in front


def coat_edge(z):
    return interp(z, CZ, CX)


def coat():
    L, C, rows = "L3_Frak", 27, []
    for j, z in enumerate(CZ):
        g = half_angle(coat_edge(z), z)
        row = [on_torso(-90 + g + (360 - 2 * g) * i / (C - 1), z, 0.012 * ss(0.44, 0.33, z)) for i in range(C)]
        if j < 2 and not is_b():  # the cut-away front ends in two short points
            for i, q in enumerate(row):
                e = abs(2 * i / (C - 1) - 1)
                q.z -= (0.13 if j == 0 else 0.05) * ss(0.70, 0.97, e)
        rows.append(row)
    pcs = [Piece("coat_torso", L, "linen", "coat_torso", torso_w, rows=rows, closed=False, inside=Vector((0, 0, 1.0)),
                 double={"thick": 0.026, "style": "coat_torso", "slot": "linen", "density": 0.2, "rim_only": True})]
    # lapels: black velvet, wide at the chest, a notch under the collar
    zs = [0.80, 0.94, 1.10, 1.26, 1.42, 1.485, 1.50, 1.62, 1.76]
    ws = [0.020, 0.100, 0.165, 0.215, 0.255, 0.262, 0.190, 0.185, 0.130]
    rows = []
    for z, w in zip(zs, ws):
        x0 = coat_edge(z) - 0.018
        rows.append([on_front(x0 + w * k / 3, z + 0.045 * (k / 3) * ss(1.2, 1.45, z) * (z < 1.49), (0.018, 0.050, 0.050, 0.030)[k]) for k in range(4)])
    p = Piece("lapel_Left", L, "linen", "lapel", torso_w, rows=rows, closed=False, inside=Vector((0, 0, 1.2)),
              double={"thick": 0.018, "style": "lapel", "slot": "linen", "density": 0.2, "rim_only": True})
    pcs += [p, mirror(p)]
    for k, (x, z) in enumerate(((0.55, 0.98), (0.51, 0.78), (0.485, 0.58), (0.485, 0.39))):
        c = on_front(x, z, 0.004)
        o = Vector((c.x * 0.6, c.y, 0)).normalized()
        q = stud(c, o, 0.040, f"front_button_Left_{k}", L, torso_w, "gold", "metal", 6, "button")
        pcs += [q, mirror(q)]
    # sleeves: narrow, a little gathered at the head, creased at the elbow
    sx = 1.0
    sp = [(0.16, 0.222), (0.30, 0.232), (0.46, 0.240), (0.60, 0.250), (0.73, 0.262), (0.86, 0.258), (1.02, 0.272), (1.17, 0.284), (1.30, 0.286)]
    amps = [0.0, 0.004, 0.010, 0.017, 0.022, 0.014, 0.010, 0.006, 0.0]
    if is_3():  # the upper arm an eighth narrower
        sp = [(z, q * (1 - 0.14 * ss(0.70, 1.10, z))) for z, q in sp]
    c = [U.sleeve_centre(sx, z) for z, _ in sp]
    rows = [G.ring(cc, min(q, 0.226 + 0.056 * ss(0.8, 1.05, z)), q, 2.1, 14) for cc, (z, q) in zip(c, sp)]
    for z in (1.43, 1.54, 1.62, 1.675):
        e = math.sqrt(max(0.0, 1.0 - ((z - 1.36) / 0.36) ** 2))
        outer, inner = (0.850 + 0.255 * e if is_3() else 0.875 + 0.290 * e), interp(z, [1.43, 1.54, 1.62, 1.675], [0.80, 0.785, 0.745, 0.70])
        cc = Vector((sx * (outer + inner) / 2, 0.0, z))
        rows.append(G.ring(cc, (outer - inner) / 2, (0.236 if is_3() else 0.270) * e, 2.1, 14))
        c.append(cc)
        amps.append(0.010 if z < 1.65 else 0.0)
    rows, F = U.fold_rows(rows, c, amps, 6, phase=1.0)
    p = Piece("sleeve_Left", L, "linen", "sleeve", K.w_arm("Left"), rows=rows, closed=True, fold=F, caps=(None, Vector((sx * 0.81, 0, 1.70))))
    pcs += [p, mirror(p)]
    # the deep turned-back cuffs with three buttons
    rows = []
    for z, r in ((0.150, 0.240), (0.142, 0.272), (0.30, 0.296), (0.47, 0.326), (0.485, 0.318), (0.47, 0.262)):
        cc = U.sleeve_centre(sx, z)
        row = G.ring(cc, r * 0.95, r, 2.1, 14)
        for q in row:
            if z > 0.4:
                q.z += 0.055 * max(0.0, (q.x - cc.x) / r) ** 2
            q.x = max(q.x, 0.748)  # flat where it lies against the hip
        rows.append(row)
    p = Piece("cuff_Left", L, "linen", "cuff", "LeftLowerArm", rows=rows, closed=True, inside=U.sleeve_centre(sx, 0.32))
    pcs += [p, mirror(p)]
    for k, a in enumerate((52.0, 82.0, 112.0)):  # (at the back of the arm, for the camera)
        cc = U.sleeve_centre(sx, 0.345)
        d = Vector((math.cos(math.radians(a)), math.sin(math.radians(a)), 0))
        q = stud(cc + Vector((d.x * 0.290, d.y * 0.305, 0)), d, 0.034, f"cuff_button_Left_{k}", L, "LeftLowerArm", "gold", "metal", 6, "button")
        pcs += [q, mirror(q)]
    return pcs


def collar(hb):
    """The coat's collar: stands high round the back of the neck and folds over, its ends on the lapels."""
    L, C, rows = "L3_Frak", 21, []
    prof = (((1.76, 0.630, 0.420, 0), (1.92, 0.655, 0.560, 0), (2.09, 0.710, 0.690, 1), (2.215, 0.738, 0.742, 1), (2.225, 0.768, 0.774, 1),
             (2.05, 0.805, 0.785, 1), (1.80, 0.830, 0.615, 0)) if not is_b() else
            ((1.78, 0.650, 0.440, 0), (1.90, 0.680, 0.580, 0), (2.02, 0.735, 0.680, 1), (2.035, 0.775, 0.715, 1), (1.94, 0.840, 0.740, 1),
             (1.84, 0.900, 0.730, 0)))
    for j, (z, a, b, up) in enumerate(prof):
        fall = max(0, j - 3) if not is_b() else max(0, j - 2)
        g = 38.0 - 3.0 * fall
        row = G.ring(Vector((0, 0.02, z)), a, b, 2.5, C, -90 + g, 270 - g)
        for i, q in enumerate(row):
            e = abs(2 * i / (C - 1) - 1)
            q.z -= 0.13 * up * ss(0.45, 1.0, e) + 0.035 * fall * ss(0.60, 1.0, e) + 0.12 * (j == len(prof) - 1) * max(0.0, 1 - e / 0.42)
        rows.append(row)
    low_nape(rows, 1.76)
    K.push_out_head(rows[:4], hb, 0.070 if is_3() else 0.110)
    if is_3():  # the front corner: the fallen part lies on the standing one and covers its edge
        for i in range(C):
            k = ss(0.74, 1.0, abs(2 * i / (C - 1) - 1))
            for j, m, d in ((4, 3, 0.012), (5, 2, 0.030), (6, 1, 0.045)):
                s_ = rows[m][i]
                o = Vector((s_.x, s_.y, 0)).normalized()
                z = lerp(rows[j][i].z, min(rows[j][i].z, s_.z + 0.02), k)
                rows[j][i] = rows[j][i].lerp(s_ + o * d, k)
                rows[j][i].z = z
    p = Piece("collar", L, "linen", "collar", "UpperTorso", rows=rows, closed=False, inside=Vector((0, 0.02, 1.7)),
              double={"thick": 0.020, "style": "collar_in", "slot": "linen", "density": 0.4})
    ends = []
    if is_3():  # the front corner sewn shut: one looked through between the standing and the fallen part
        for nm, i in (("collar_end_Left", 0), ("collar_end_Right", C - 1)):
            ends.append(Piece(nm, L, "linen", "collar_in", "UpperTorso", rows=[[rows[j][i].copy(), rows[m][i].copy()] for j, m in ((6, 0), (6, 1), (5, 2), (4, 3))],
                              closed=False, inside=rows[2][i] * 0.5 + rows[2][C // 2] * 0.5, share="collar_end"))
    return [p] + ends


# ---------------------------------------------------------------------------------------------------------------
# L4 the tails


TZ = [-1.80, -1.45, -1.10, -0.76, -0.46, -0.16, 0.12, 0.32, 0.48]
TA = [1.230, 1.140, 1.045, 0.960, 0.885, 0.832, 0.780, 0.745, 0.708]
TB = [0.800, 0.775, 0.745, 0.710, 0.672, 0.624, 0.556, 0.492, 0.450]
TC = [0.10, 0.09, 0.07, 0.05, 0.035, 0.02, 0.01, 0.0, 0.0]


def tail_cfg():
    if is_b():
        return dict(front=[-52.0, -52.0, -52.0, -53.0, -54.0, -56.0, -59.0, -61.0, -62.0], vent=[81.0, 82.5, 84.5, 86.5, 88.0, 89.0, 90.0, 91.0, 91.0],
                    hem=lambda u: -1.24 - 0.06 * math.sin(u * 3), amp=0.085, folds=5.2, C=27)
    return dict(front=[31.0, 32.0, 32.0, 31.0, 30.0, 27.0, 16.0, 2.0, -8.0], vent=[72.0, 76.0, 79.5, 83.0, 86.0, 88.5, 90.0, 91.0, 91.0],
                hem=lambda u: interp(u, [0.0, 0.30, 0.48, 1.0], [-1.30, -1.70, -1.72, -1.34]), amp=0.115, folds=2.6, C=23)


def tail_fold(u, z):
    cfg = tail_cfg()
    ph = 2 * math.pi * cfg["folds"] * (u + 0.04 * math.sin(u * 9.0)) + 0.5 * (z + 1.0) + 0.9
    return 0.82 * math.cos(ph) + 0.18 * math.cos(2.1 * ph + 0.8)


def tail_pt(u, z, out=0.0):
    cfg = tail_cfg()
    t = lerp(interp(z, TZ, cfg["front"]), interp(z, TZ, cfg["vent"]), u)
    a, b, cy = (interp(z, TZ, q) for q in (TA, TB, TC))
    k = cfg["amp"] * ss(0.36, -1.1, z) ** 0.85 * tail_fold(u, z)
    k += 0.022 * math.sin(z * 4.6 + u * 5.0) * ss(-0.1, -0.8, z)  # the cloth hangs in a slow wave down its length
    x, y = G.se(math.radians(t), a + k + out, b + k + out, 2.35)
    return Vector((x, y + cy, z))


def tail_w(p):
    """Both tails swing on Cape1..Cape3; a third of each goes with its own thigh, so the running tails part and the one
    over the kicked-back leg rides over the calf."""
    up = ss(0.32, 0.64, p.z)
    free = ss(0.30, -0.45, p.z)
    back = ss(0.02, 0.36, p.y) if is_b() else 1.0
    leg = 0.36 * back + 0.92 * (1 - back)
    low = ss(-0.18, -0.95, p.z)
    end = ss(-1.00, -1.42, p.z)
    calf = 0.30 * ss(-0.80, -1.40, p.z) * (1 - back)
    side = "Left" if p.x > 0 else "Right"
    k = (1 - up) * free
    w = {"UpperTorso": up, "LowerTorso": (1 - up) * (1 - free), side + "UpperLeg": k * leg * (1 - calf), side + "LowerLeg": k * leg * calf,
         "Cape1": k * (1 - leg) * (1 - low), "Cape2": k * (1 - leg) * low * (1 - end), "Cape3": k * (1 - leg) * low * end}
    return {b: v for b, v in w.items() if v > 1e-4}


TAIL_V = [0.0, 0.075, 0.16, 0.25, 0.34, 0.43, 0.52, 0.61, 0.70, 0.79, 0.87, 0.94, 1.0]


def tails():
    L, cfg = "L4_Poly", tail_cfg()
    C, rows, F, r = cfg["C"], [], [], random.Random(23)
    for v in TAIL_V:
        row, f2 = [], []
        for i in range(C):
            u = i / (C - 1)
            z = lerp(cfg["hem"](u), 0.48, v)
            q = tail_pt(u, z)
            if v == 0.0:
                q.z += 0.035 * tail_fold(u, z) + r.uniform(-0.008, 0.008)
            row.append(q)
            f2.append(tail_fold(u, z) * ss(0.40, -0.5, z))
        rows.append(row)
        F.append(f2)
    p = Piece("tail_Left", L, "linen", "tail", tail_w, rows=rows, closed=False, fold=F, inside=Vector((0.2, 0, -0.6)),
              double={"thick": 0.028, "style": "lining", "slot": "silk", "density": 0.62})
    return p


def back_trim(tail):
    """The half belt over the waist seam with its row of gold buttons, and the buttons down the tails' pleats."""
    L, pcs = "L4_Poly", []
    path = []
    for i in range(15):
        t = lerp(28.0, 152.0, i / 14)
        path.append(on_torso(t, 0.385, 0.030) + Z * (-0.035 * math.exp(-((t - 90) / 22.0) ** 2)))
    pcs.append(strip("half_belt", L, "linen", "half_belt", torso_w, path, Z, lambda u: 0.165 if 0.02 < u < 0.98 else 0.10, 0.018, Vector((0, 0, 0.4))))
    for k, t in enumerate((40.0, 60.0, 78.5)):
        c = on_torso(t, 0.385, 0.044) + Z * (-0.035 * math.exp(-((t - 90) / 22.0) ** 2))
        o = Vector((c.x * 0.7, c.y, 0)).normalized()
        q = stud(c, o, 0.056 if k < 2 else 0.062, f"back_button_Left_{k}", L, torso_w, "gold", "metal", 8, "button_big")
        pcs += [q, mirror(q)]
    tw = Q.surf_weights(tail)
    for k, z in enumerate((0.04, -0.27, -0.58)):
        u = 0.66
        c, _, _, _ = tw.bvh.ray_cast(Vector((0, 0, z)), Vector((tail_pt(u, z).x, tail_pt(u, z).y, 0)).normalized(), 3)
        if c is None:
            c = tail_pt(u, z)
        o = Vector((c.x * 0.5, c.y, 0)).normalized()
        q = stud(c, o, 0.046, f"tail_button_Left_{k}", L, U.w_fixed(tw(c)), "gold", "metal", 7, "button_big")
        pcs += [q, mirror(q)]
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# L5 boots, ruffles, gloves


def boots_gloves(body):
    L = "L5_Buty"
    pcs = []
    for p in U.boots():
        if p.name in ("boot_Left", "boot_Right"):
            p.share, p.layer = "boot", L
            pcs.append(p)
    a, g, sx = cialo_b.J("LeftAnkle"), cialo_b.GROUND, 1.0
    sc = Vector((a.x, a.y + 0.025, 0))
    prof = [(g + 0.26, 0.262, 0.272), (a.z + 0.12, 0.274, 0.282), (a.z + 0.14, 0.290, 0.298), (-1.66, 0.286, 0.300), (-1.46, 0.306, 0.330), (-1.30, 0.320, 0.338)]
    rows = [G.ring(Vector((sc.x, sc.y, z)), hx, hy, 2.0, 12) for z, hx, hy in prof]
    p = Piece("boot_shaft_Left", L, "leather", "boot_shaft", K.w_foot("Left"), rows=rows, closed=True, inside=Vector((sc.x, sc.y, a.z + 0.2)))
    pcs += [p, mirror(p)]
    rows = []
    for j, (z, r) in enumerate(((-1.375, 0.340), (-1.365, 0.362), (-1.22, 0.378), (-1.13, 0.392), (-1.115, 0.384), (-1.15, 0.326))):
        row = []
        for i in range(14):
            t = math.pi / 2 + 2 * math.pi * i / 14
            f = max(0.0, -math.sin(t))
            dz = -0.05 * f ** 2 if j < 2 else 0.07 * f ** 1.5 - 0.10 * f ** 12
            row.append(Vector((sc.x + math.cos(t) * r, sc.y + math.sin(t) * (r + 0.006), z + dz)))
        rows.append(row)
    p = Piece("boot_cuff_Left", L, "leather", "boot_cuff", "LeftLowerLeg", rows=rows, closed=True, inside=Vector((sc.x, sc.y, -1.24)))
    pcs += [p, mirror(p)]
    c = Vector((sc.x, sc.y - 0.405, -1.19))  # a gold tassel under the notch
    p = Piece("tassel_Left", L, "metal", "tassel", "LeftLowerLeg", rows=G.lathe(c, -Z, [(0.018, -0.02), (0.034, 0.015), (0.024, 0.045), (0.046, 0.15)], 6),
              closed=True, uvmode="norm", caps=(c + Z * 0.03, c - Z * 0.150), inside=c - Z * 0.05)
    pcs += [p, mirror(p)]
    # the lace at the wrist: gathered, longer at the back of the hand
    rows, F = [], []
    for z, r, am in ((-0.045, 0.300, 0.030), (0.05, 0.268, 0.020), (0.17, 0.228, 0.004)):
        cc = U.sleeve_centre(sx, max(z, 0.1))
        cc.z = z
        row, f2 = [], []
        for i in range(18):
            t = math.pi / 2 + 2 * math.pi * i / 18
            f = math.cos(6 * t)
            rr = r + am * f
            row.append(cc + Vector((math.cos(t) * rr * 0.95, math.sin(t) * rr, 0.014 * f * (z < 0) - 0.03 * max(0.0, math.cos(t)) * (z < 0))))
            f2.append(f)
        rows.append(row)
        F.append(f2)
    p = Piece("ruffle_Left", L, "linen", "ruffle", "LeftLowerArm", rows=rows, closed=True, fold=F, inside=U.sleeve_centre(sx, 0.05),
              double={"thick": 0.012, "style": "jabot_in", "slot": "linen", "density": 0.3})
    pcs += [p, mirror(p)]
    ob = body.parts["LeftHand"]
    vs = [ob.matrix_world @ v.co for v in ob.data.vertices]
    rows = []
    for z in (-0.345, -0.27, -0.18, -0.08, 0.03, 0.150):
        cc = Vector((0.948, -0.03, z))
        pts = [(q.x - cc.x, q.y - cc.y) for q in vs if abs(q.z - z) < 0.110]
        rows.append([cc + Vector((math.cos(q), math.sin(q), 0)) * (max(K.hull_radius(pts, q + dq) for dq in (-0.2, 0.0, 0.2)) + 0.024)
                     for q in [2 * math.pi * i / 12 for i in range(12)]])
    p = Piece("glove_Left", L, "leather", "glove", "LeftHand", rows=rows, closed=True, caps=(Vector((0.948, -0.03, -0.375)), None),
              inside=Vector((0.948, -0.03, -0.1)))
    pcs += [p, mirror(p)]
    # the signet ring over the right glove
    row = rows[2]
    e = max(row, key=lambda q: q.x)
    c, o = Vector((-e.x - 0.004, e.y, e.z)), Vector((-1, 0, 0))
    pcs.append(Piece("signet", L, "metal", "brooch", "RightHand", rows=G.lathe(c, o, [(0.050, -0.02), (0.058, 0.012), (0.040, 0.026)], 8), closed=True,
                     uvmode="norm", caps=(None, c + o * 0.034), inside=c, share="signet"))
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
            w = 0.45 if is_3() else 1.0
            cv.mul(1 - 0.24 * w * line + 0.05 * w * (1 - s))
            cv.hgt = cv.hgt - 0.35 * w * line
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


def lining_colour(cv):
    """The lining's silk: ivory with a small burgundy diamond and dots between, a fine diagonal weave."""
    p = 0.105
    x, y = cv.su / p, cv.sv / p
    a, b = x + y, x - y
    d1 = np.abs(a - np.round(a)) + np.abs(b - np.round(b))
    dia = np.clip((0.30 - d1) / 0.06, 0, 1)
    a2, b2 = a - 0.5, b - 0.5
    d2 = np.hypot(a2 - np.round(a2), b2 - np.round(b2))
    dot = np.clip((0.12 - d2) / 0.05, 0, 1)
    line = np.clip((0.035 - np.abs(a - np.round(a))) / 0.03, 0, 1) * 0.22
    m = np.clip(np.maximum(np.maximum(dia, dot * 0.8), line), 0, 1)[..., None] * 0.80
    base = P.hexf(LINING)[None, None, :] * (1 + 0.07 * noise(cv, 0.2, 5) + 0.05 * np.sin((cv.su + cv.sv) * 2 * math.pi / 0.020))[..., None]
    return base * (1 - m) + P.hexf(LINING_D)[None, None, :] * m


def lay_lining():
    def f(cv):
        lum = cv.img.mean(axis=2, keepdims=True)
        cv.img = lining_colour(cv) * lum / max(1e-3, float(lum.mean()))
    return f


def lay_facing(side, widths, top=9.0):
    """An edge of the tail turned out and pressed: the lining to the width widths(sv) from the edge (side +1: su max), a
    gold cord along it and its shadow on the velvet."""
    def f(cv):
        w = np.interp(cv.sv, *widths)
        d = cv.half - side * cv.su
        m = ((d < w) & (cv.sv < top)).astype(np.float32)
        lum = K.blur(cv.img.mean(axis=2), 3.0)[..., None]
        rel = np.clip(lum / max(1e-3, float(lum.mean())), 0.65, 1.30)
        cv.mul(1 - 0.45 * np.exp(-np.clip(d - w, 0, None) / 0.035) * (w > 0.01) * (1 - m) * (cv.sv < top))
        cv.img = np.where(m[..., None] > 0, lining_colour(cv) * rel, cv.img)
        cv.mul(1 - 0.18 * m * np.exp(-np.clip(w - d, 0, None) / 0.05))
        c = np.clip((0.0135 - np.abs(d - w)) / 0.005, 0, 1) * (w > 0.02) * (cv.sv < top)
        tw = 0.8 + 0.45 * (np.sin(cv.sv * 2 * math.pi / 0.022) > 0)
        cv.img = cv.img * (1 - c[..., None]) + P.hexf(GOLD)[None, None, :] * tw[..., None] * c[..., None]
        cv.hgt = np.maximum(cv.hgt, np.maximum(m * 0.45, c * 0.9))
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


def lay_lace(height=0.075, step=0.062, net=0.05):
    """Needle lace along the lower edge: scallops, a row of eyelets, a net above; fine tucks over the lawn."""
    def f(cv):
        u = cv.su / step
        c = (u - np.floor(u) - 0.5) * step
        v = cv.sv
        d1 = np.hypot(c, v - height * 0.34)
        hole = np.clip((0.0125 - d1) / 0.006, 0, 1)
        rim = np.clip((0.007 - np.abs(d1 - 0.021)) / 0.005, 0, 1)
        u2 = (u + 0.5 - np.floor(u + 0.5) - 0.5) * step
        hole = np.maximum(hole, np.clip((0.008 - np.hypot(u2, v - height * 0.78)) / 0.005, 0, 1))
        band = np.clip((0.006 - np.abs(v - height)) / 0.004, 0, 1)
        edge = (v < 0.012 + 0.012 * np.cos(2 * math.pi * u + math.pi))
        k = np.clip(hole * 0.85 + edge * 0.55, 0, 1)
        mix(cv, k, "#5E5348")
        cv.mul(1 + 0.10 * np.maximum(rim, band))
        g = np.abs(np.sin(math.pi * (cv.su + v) / 0.030)) * np.abs(np.sin(math.pi * (cv.su - v) / 0.030))
        mix(cv, np.clip((g - 0.55) / 0.3, 0, 1) * (v < height + net) * (v > height) * 0.35, "#6B6155")
        cv.hgt = np.maximum(cv.hgt, np.maximum(rim, band) * 0.6)
    return f


def lay_brocade():
    """The waistcoat's black silk: a tone-on-tone ogee, a thin gold thread in its middle."""
    def f(cv):
        x, y = cv.su / 0.150, cv.sv / 0.215
        a = np.cos(2 * math.pi * x) + np.cos(2 * math.pi * y)
        line = np.clip(1 - np.abs(a) / 0.26, 0, 1)
        fx, fy = (x - np.round(x)) * 0.150, (y - np.round(y)) * 0.215
        bud = np.clip((0.030 * (0.7 + 0.3 * np.cos(6 * np.arctan2(fy, fx))) - np.hypot(fx, fy)) / 0.006, 0, 1)
        cv.mul(1 + 0.50 * line + 0.9 * bud)
        g = np.clip((0.009 - np.hypot(fx, fy)) / 0.004, 0, 1)
        mix(cv, g * 0.8, GOLD, False)
        cv.hgt = np.maximum(cv.hgt, np.maximum(line, bud) * 0.4)
    return f


def dial(d, x, y, r):
    """The watch's face: ivory enamel in a gold ring, twelve strokes, two hands at ten past ten, a small seconds ring."""
    ink = P.rgb8(P.hexf("#2A2220"))
    d.ellipse((x - r, y - r, x + r, y + r), fill=P.rgb8(P.hexf(GOLD_D)))
    d.ellipse((x - r * .86, y - r * .86, x + r * .86, y + r * .86), fill=P.rgb8(P.hexf("#D9D0BA")))
    for k in range(12):
        a = math.pi * k / 6
        d.line((x + math.cos(a) * r * .58, y + math.sin(a) * r * .58, x + math.cos(a) * r * .78, y + math.sin(a) * r * .78), fill=ink, width=max(2, int(r * .09)))
    for a, ln in ((-150, 0.38), (-32, 0.56)):
        a = math.radians(a)
        d.line((x, y, x + math.cos(a) * r * ln, y + math.sin(a) * r * ln), fill=ink, width=max(2, int(r * .10)))
    d.ellipse((x - r * .09, y - r * .09, x + r * .09, y + r * .09), fill=ink)


def lay_garnet(cv):
    v = cv.V
    m = v > 0.55
    cv.img = np.where(m[..., None], P.hexf(GARNET)[None, None, :] * (0.65 + 0.9 * np.clip(v - 0.55, 0, 1) + 0.4 * (np.sin(cv.U * 16 * math.pi) > 0.3))[..., None], cv.img)
    cv.mul(1 - 0.55 * np.exp(-((v - 0.55) / 0.04) ** 2))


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


def styles():
    cap = U.lay_highlight_cap(0.84)
    st = {}
    vel = dict(col=main_col(), weave=0.0, slub=0.0, mottle=0.07, relief=0.5, ridge=0.75, edge_light=0.10)
    wear = W.lay_edge_wear("#96706C", 0.022, 0.50, 47)
    # the coat's body: su 0 = the back's middle seam
    princess = [(0.105, 0.0), (0.120, 0.20), (0.175, 0.42), (0.290, 0.60), (0.445, 0.74)]
    seams = [[(0.0, 0.0), (0.0, 1.0)], princess, [(-a, b) for a, b in princess]]
    st["coat_torso"] = dict(vel, density=1.25, layers=[
        lay_velvet(0.110, 0.24, seed=3), U.lay_creases(10, 0.25, 35, 0.15), lay_cords(seams, 0.0125),
        lay_vine(frac_path([(0.0, 0.52), (0.0, 0.84)]), 0.062, 0.070, seed=7), U.lay_sewn_seams((-0.62, 0.62), 0.6, 1.2),
        Q.lay_edge(BLACK, 0.030, 0.9, bottom=False, stitch=None), wear, lay_sheen(), cap])
    wf = ([0.0, 0.30, 0.95, 1.55, 1.95], [0.360, 0.330, 0.215, 0.100, 0.0])
    wn = ([0.0, 0.35, 1.0, 1.7], [0.055, 0.050, 0.035, 0.0])
    if is_b():
        wf = ([0.0, 0.28, 0.55, 0.60], [0.36, 0.20, 0.02, 0.0])
        wn = ([0.0, 0.28, 0.55, 0.60], [0.34, 0.20, 0.02, 0.0])
    st["tail"] = dict(vel, fold_amount=0.42, ridge=0.9, density=1.30, layers=[
        lay_velvet(0.150, 0.30, seed=11), U.lay_linen_folds(0.36, 0.08), U.lay_creases(7, 0.4, 41, 0.15),
        W.lay_road_dust(0.45, 0.34, 45, MUD),
        lay_vine(edge_path(-1, 0.135, 0.12, 1.25), 0.064, 0.105, seed=13), lay_vine(hem_path(0.115, -0.86, 0.45), 0.064, 0.105, seed=15),
        lay_facing(-1, wn), lay_facing(1, wf), Q.lay_edge(BLACK, 0.026, 0.92, edges=False), wear, U.lay_frayed(49, 0.02), lay_sheen(), cap])
    st["lining"] = dict(col=LINING, weave=0.02, mottle=0.08, fold_amount=0.40, ridge=0.5, edge_light=0.0, layers=[
        lay_lining(), W.lay_bars([(q / 5, 0.010, LINING_D) for q in range(1, 5)], "u"), W.lay_road_dust(0.4, 0.40, 51, MUD), cap])
    st["sleeve"] = dict(vel, fold_amount=0.42, ridge=0.8, density=1.05, layers=[
        lay_velvet(0.110, 0.24, seed=17), U.lay_creases(9, 0.4, 49, 0.17), U.lay_sewn_seams((0.0,), 0.6, 1.2), lay_sheen(), cap])
    blk = dict(col=BLACK, weave=0.0, slub=0.0, mottle=0.12, relief=0.5, edge_light=0.12)
    st["lapel"] = dict(blk, density=1.35, layers=[
        lay_velvet(0, 0, 0.2, 19), Q.lay_edge(GOLD, 0.017, 0.95, bottom=False), lay_vine(edge_path(1, 0.085, 0.10, 0.70), 0.045, 0.075, seed=21), cap])
    st["collar"] = dict(blk, density=1.35, layers=[
        lay_velvet(0, 0, 0.2, 23), lay_vine(lambda cv: [(q, cv.H * 0.84) for q in np.linspace(-cv.half_at(cv.H * .84) * .92, cv.half_at(cv.H * .84) * .92, 60)], 0.062, 0.100, seed=25),
        Q.lay_edge(GOLD, 0.018, 0.95, bottom=False, top=True), W.lay_edge_wear(BLACK_L, 0.0, 0.0, 27), cap])
    st["collar_in"] = dict(blk, density=0.5, layers=[lay_velvet(0, 0, 0.2, 29)])
    st["cuff"] = dict(blk, density=1.25, layers=[
        lay_velvet(0, 0, 0.2, 31), lay_vine(lambda cv: [(q, cv.H * 0.42) for q in np.linspace(-cv.half_at(cv.H * .42), cv.half_at(cv.H * .42), 60)], 0.060, 0.098, seed=33),
        lay_cords([[(-1, 0.72), (1, 0.72)], [(-1, 0.10), (1, 0.10)]], 0.013), cap])
    st["half_belt"] = dict(blk, density=1.4, layers=[lay_velvet(0, 0, 0.2, 35), Q.lay_edge(GOLD, 0.019, 0.95, top=True), cap])
    # waistcoat and linen
    st["vest"] = dict(col=BLACK, weave=0.03, diag=True, mottle=0.08, relief=0.5, density=1.0, layers=[
        lay_brocade(), Q.lay_edge(GOLD, 0.016, 0.9, edges=False), lay_cords([[(0.02, 0.0), (0.02, 1.0)]], 0.007, BLACK_L), U.lay_creases(8, 0.4, 37, 0.15), cap])
    lawn = dict(col=WHITE, weave=0.03, weave_period=0.022, slub=0.04, mottle=0.05, relief=0.5, edge_light=0.05)
    st["jabot"] = dict(lawn, fold_amount=0.50, ridge=0.25, density=1.25, layers=[U.lay_linen_folds(0.07, 0.12), lay_lace(), cap])
    st["jabot_in"] = dict(lawn, col="#A79F8E", density=0.35)
    st["ruffle"] = dict(lawn, fold_amount=0.45, ridge=0.25, density=1.1, layers=[lay_lace(0.07, 0.058), cap])
    st["stock"] = dict(lawn, density=0.7, layers=[W.lay_wrap_folds(((0.30, 0.2), (0.62, 0.2)), WHITE_D), cap])
    st["shirt_collar"] = dict(lawn, density=0.8, layers=[Q.lay_edge("#E0DACB", 0.040, 0.5, bottom=False, top=True, stitch=WHITE_D), cap])
    if is_3():  # clean twill: no blotches, a weave one can see, a sewn seam in front of the gold side cord
        tw = dict(col=BREECH, weave=0.15, weave_period=0.034, diag=True, slub=0.05, mottle=0.03, relief=0.6)
        for sd, k in (("Left", 1), ("Right", -1)):
            st["breeches_" + sd] = dict(tw, layers=[
                U.lay_linen_folds(0.24, 0.045), lay_cords([[(0.5 * k, 0.0), (0.5 * k, 0.93)]], 0.012), U.lay_sewn_seams((-0.5 * k, 0.40 * k), 0.6, 1.15), cap])
        st["breeches_seat"] = dict(tw, density=0.8, layers=[U.lay_linen_folds(0.24, 0.045), U.lay_sewn_seams((0.0,), 0.6, 1.15)])
    for sd, k in (("Left", 1), ("Right", -1)) if not is_3() else ():
        st["breeches_" + sd] = dict(col=BREECH, weave=0.06, weave_period=0.028, diag=True, mottle=0.09, relief=0.4, layers=[
            U.lay_linen_folds(0.16, 0.10), lay_cords([[(0.5 * k, 0.0), (0.5 * k, 0.93)]], 0.012), U.lay_ash_dust(0.15, 23, 0.0, "#6A5F50"), cap])
    if not is_3():
        st["breeches_seat"] = dict(col=BREECH, weave=0.06, weave_period=0.028, diag=True, mottle=0.08, density=0.6, layers=[U.lay_linen_folds(0.16, 0.08)])
    # metal
    brass = dict(kind="brass", col=GOLD, patina=0.25)
    st["gold"] = st["gold_big"] = dict(brass, density=2.0, layers=[lay_button])
    st["brooch"] = dict(brass, density=1.8, layers=[lay_garnet])
    st["watch"] = dict(col="#CFC6B0", weave=0.0, mottle=0.03, density=2.6, edge_light=0.0, layers=[U.cells(dial)])
    st["chainlinks"] = dict(brass, layers=[U.engrave_links()])
    st["glass"] = dict(col="#A9B7BC", weave=0.0, mottle=0.03, density=1.6, edge_light=0.0, layers=[
        lambda cv: cv.mul(1 + 0.6 * np.exp(-((cv.U - 0.35) / 0.06) ** 2) - 0.25 * (cv.V < 0.3))])
    st["tassel"] = dict(brass, density=1.4, layers=[lambda cv: cv.mul(np.where(cv.V > 0.45, 0.75 + 0.4 * (np.sin(cv.U * 2 * math.pi * 14) > 0), 1.0))])
    # leather
    st["boot"] = dict(kind="leather", col=BOOT, layers=[U.lay_scuffs(0.24, 65, "#6A5A4E"), W.lay_road_dust(0.40, 0.45, 81, MUD)])
    st["boot_shaft"] = dict(kind="leather", col=BOOT, density=0.9, layers=[U.lay_scuffs(0.22, 67, "#6A5A4E"), U.lay_creases(9, 0.6, 68, 0.2), U.lay_sewn_seams((0.0,), 0.5, 1.4)])
    st["boot_cuff"] = dict(kind="leather", col=BOOT_TOP, layers=[U.lay_scuffs(0.20, 70), Q.lay_stitches("#C9A878", 0.030), U.lay_creases(9, 0.6, 71, 0.14)])
    st["glove"] = dict(kind="leather", col=KID, density=0.9, layers=[U.lay_scuffs(0.14, 45, "#8A7C66"), U.lay_creases(8, 0.6, 46, 0.18),
                                                                     lay_cords([[(q, 0.55), (q, 0.92)] for q in (-0.10, 0.0, 0.10)], 0.007, "#6E614E")])
    for v in st.values():
        v.setdefault("layers", [])
    return st


# ---------------------------------------------------------------------------------------------------------------
# outfit


def outfit(body):
    K.CFG["glow"], K.CFG["neon"] = [], []
    hb = K.head_bvh(body)
    base, vest, ct = legs(hb), waistcoat(), coat()
    al = {p.name: p for p in base + ct}

    def rad(q):
        return Vector((q.x, q.y, 0)).normalized()

    def fit(p, parts, out_dir, reach, tol, poses=("rest", "walk", "run", "run2")):
        wt = p.weights if callable(p.weights) else U.w_fixed({p.weights: 1.0})
        print(f"  {p.name}: points moved", K.push_out_body(p.rows, K.pose_frames(body, parts, poses), wt, out_dir, reach=reach, tol=tol))
    leg = ("LeftUpperLeg", "RightUpperLeg", "LeftLowerLeg", "RightLowerLeg")
    for sd, sx in (("Left", 1.0), ("Right", -1.0)):
        fit(al["sleeve_" + sd], ("UpperTorso", sd + "UpperArm"), Vector((sx, 0, 0)), 0.2, 0.008)
        fit(al["trousers_" + sd], ("LowerTorso", sd + "UpperLeg", sd + "LowerLeg"),
            lambda q, sx=sx: Vector((q.x - sx * 0.34, q.y, 0)).normalized(), 0.12, 0.01)
    fit(al["coat_torso"], ("UpperTorso", "LeftUpperArm", "RightUpperArm"), lambda q: Vector((-math.copysign(1, q.x), 0, 0)), 0.16, 0.01)
    fit(al["coat_torso"], ("UpperTorso",), rad, 0.10, 0.004, ("rest",))
    fit(al["trousers_seat"], ("LowerTorso",) + leg, rad, 0.12, 0.008)
    fit(vest[0], ("LowerTorso", "UpperTorso") + leg, rad, 0.16, 0.0)
    fit(al["stock"], ("UpperTorso",), rad, 0.2, 0.0, ("rest",))
    tl = tails()
    fit(tl, ("LowerTorso", "LeftUpperLeg", "LeftLowerLeg", "LeftFoot"), lambda q: Vector((q.x * 0.3, 1, 0)).normalized(), 0.30, 0.0)
    pcs = base + vest + ct + collar(hb) + [tl, mirror(tl)] + back_trim(tl) + boots_gloves(body)
    for p in pcs:
        p.measure()
        if p.double and callable(p.weights):
            p.weights = Q.shell_weights(p)
    return pcs


TITLES = {"v1a": "Hrabia v1a - frak z jaskolczym ogonem: dwie dlugie poly ze spiczastymi koncami, wylozona podszewka",
          "v1b": "Hrabia v1b - dlugi frak dworski: poly od przodu, prosty dol przy kolanie, niski kolnierz",
          "v2": "Hrabia v2 - bordowy frak z jaskolczym ogonem, guziki w talii, wysoki kolnierz i zabot",
          "v3": "Hrabia v3 - nizszy tyl kolnierza, wezsze rekawy, spokojniejszy aksamit"}
LAYER_NAMES = {
    "L1_Spodnie": "spodnie do kolan, plastron, bialy kolnierz koszuli",
    "L2_Kamizelka": "czarna kamizelka ze zlotymi guzikami, zabot z czterech falban, brosza z granatem, zegarek z lancuszkiem i pieczatka",
    "L3_Frak": "korpus fraka ze szwami, waskie rekawy, wywiniete mankiety, klapy, wysoki kolnierz, guziki",
    "L4_Poly": "dwie dlugie poly z podszewka w drobny wzor, patka w talii z rzedem zlotych guzikow",
    "L5_Buty": "wysokie buty z wywinieta cholewka i chwostem, koronka przy nadgarstkach, rekawiczki, sygnet"}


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
    """(albedo, height, dye mask): the mask from painting again with two greys as the burgundy: where only the burgundy moved,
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


BIG = ("coat_torso", "sleeve_", "cuff_L", "cuff_R", "lapel", "collar", "tail_L", "tail_R", "half_belt", "vest", "jabot", "trousers_", "stock", "shirt_collar",
       "glove_", "ruffle_", "boot_shaft", "boot_cuff_L", "boot_cuff_R", "watch", "monocle")


def check_layers(body, objs):
    """Cloth through cloth: pairs of pieces whose triangles cut each other in the rest, the walk and the run (pieces
    sewn or pinned together on purpose are left out)."""
    sewn = ({"coat", "sleeve"}, {"coat", "collar"}, {"coat", "lapel"}, {"coat", "tail"}, {"coat", "half"}, {"tail", "half"}, {"lapel", "collar"},
            {"stock", "vest"}, {"stock", "coat"}, {"stock", "jabot"}, {"vest", "jabot"}, {"cuff", "sleeve"}, {"cuff", "ruffle"}, {"glove", "ruffle"}, {"sleeve", "ruffle"},
            {"boot", "trousers"}, {"shirt", "stock"}, {"sleeve", "glove"}, {"vest", "watch"}, {"trousers", "vest"})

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
    K.CFG.update({"bg": VEL_D, "shadow_prefixes": ("chain_", "brooch", "watch", "fob", "front_button", "back_button", "tail_button", "cuff_button", "vest_button"), "shadow_rims": (),
                  "receivers": ("L2_Kamizelka", "L3_Frak", "L4_Poly"),
                  "title_roblox": f"Hrabia {variant} - tylko mapy Roblox (kolor, normal, MR)"})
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
    atlas_img = K.to_image("hr_albedo", albedo)
    ao_img = bpy.data.images.new("hr_ao", ATLAS, ATLAS, alpha=False, float_buffer=False)
    ao_img.colorspace_settings.name = "Non-Color"
    layers = {}
    for p in pcs:
        layers.setdefault(p.layer, []).append(p)
    nrm_img = bpy.data.images.load(save(K.normal_map(height), "normal.png"))
    nrm_img.colorspace_settings.name = "Non-Color"
    em_img = bpy.data.images.new("hr_em", 8, 8, alpha=False)
    mr_img = bpy.data.images.new("hr_mr", K.PROP_SIZE, K.PROP_SIZE, alpha=False)
    mats = K.make_layer_materials(sorted(layers), atlas_img, mr_img, em_img, ao_img, nrm_img)
    objs, tris = [], {}
    for lname in sorted(layers):
        mats[lname].name = "Hrabia_" + lname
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
                if is_3() and p.style.startswith("breeches"):  # pale cloth: the baked shade read as stains
                    shade[sl] = 0.90 + 0.10 * np.clip(K.blur(aoa, 6.0), 0, 1)[sl]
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
    bpy.ops.export_scene.gltf(filepath=os.path.join(out, f"{variant}_hrabia.glb"), export_format="GLB", use_selection=True,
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
        "rzecz": "postac.hrabia", "wersja": variant, "cialo": "postac.cialo_b v3",
        "trojkaty_warstwy": r["tris"], "trojkaty_razem": r["total"], "limity": {"stroj": 12000, "cel": "9000-11000", "warstwa": 4000},
        "w_limicie": r["total"] <= 11000 and max(r["tris"].values()) <= 4000,
        "warstwy": LAYER_NAMES,
        "materialy": {"bordowy aksamit (barwiony)": VEL, "czarny aksamit": BLACK, "jedwab podszewki w drobny wzor": LINING, "czarny brokat kamizelki": BLACK,
                      "bialy batyst i koronka": WHITE, "welna spodni": BREECH, "skora butow": BOOT, "skora rekawiczek": KID, "stare zloto": GOLD},
        "akcesoria": ["zegarek na lancuszku", "pieczatka przy lancuszku", "monokl na sznurku", "brosza z granatem", "sygnet", "rekawiczki",
                      "chwosty przy butach", "patka z 6 guzikami", "koronki przy mankietach"],
        "neon": "brak", "pointlight": "brak", "kosci_pol": [b[0] for b in CAPE_CHAIN],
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
