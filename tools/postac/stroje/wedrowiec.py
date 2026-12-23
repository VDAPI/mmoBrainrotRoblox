"""Outfit "Wędrowiec" (postac.wedrowiec): the Wanderer, a shared outfit for every class, on body B v3
(tools/postac/cialo_b.py).

Signature (read from the player's camera, behind and above): a battered wide hat, its brim asymmetric (one side turned
up and pinned with a round pilgrim badge, the other broken down with a hard crease, a torn and sewn edge), the band
full of keepsakes from the road and its loose ends falling over the brim; under it a long dusty travelling coat (a
short shoulder cape with the road stitched on it, a back vent, coat tails that go with the legs). It must not read as
the Pielgrzym (hood on the back, staff and gourd, sun wheel) nor as a wizard's hat: the crown is low and pinched.

Layers (one 1024 atlas; L6_Kapelusz is the only rigid part, weights Head; everything else is layered clothing):
  L1_Spodnia   linen shirt, gathered sleeves, wool trousers (uczen_akademii.shirt)
  L2_Kamizelka leather waistcoat with buttons, its short skirt, the belt with a buckle, a pouch, a pocket compass
  L3_Plaszcz   the coat: body, sleeves with turned cuffs, two skirt panels parted by the front opening and the vent
  L4_Peleryna  the shoulder cape and the knitted scarf with its tails down the back
  L5_Bagaz     blanket roll, map tube, rolled map, satchel with a tin cup, the straps
  L6_Kapelusz  the hat (rigid, Head)
  L7_Buty      laced boots (uczen_akademii.boots)

Versions:
  v1a  petrol coat, ochre scarf and lining, tobacco felt hat with the right side turned up
  v1b  slate coat, rust lining, a two-tier cape, a pale straw hat with a frayed edge and the brim broken on both sides
  v2   v1a + a crooked, sagging crown, the brim torn and sewn, the road on the cape bigger, a dustier coat, pockets
  v3   v2 + the shirt no longer through the sleeves, the straps and the pockets lying on the coat
  v4   (default) less of a cowboy: a round domed crown with a shallow dent, darker and cooler felt, a round pilgrim
       badge instead of the star, a brick ribbon; a smooth brim edge; the luggage on the back (the roll bent round the
       waist, a longer map tube slung aslant); a flat, folded scarf in a calmer ochre; a narrower vent

The dye: only the coat, its cuffs and the cape take the main colour (vN_maska.png, white = dyed), DYES lists four.

CLI: /tmp/bpyenv/bin/python -I tools/postac/stroje/wedrowiec.py --templates DIR --out DIR --variant v1a [--quick]
The kit, the generic painter layers, the shirt and the boots are imported from uczen_akademii (_geo/_kit/_paint).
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
from uczen_akademii import G, K, P, Piece, X, Y, Z, ss, interp, lerp  # noqa: E402

ATLAS = K.ATLAS
VARIANT = "v4"

# --- palette ------------------------------------------------------------------------------------------------------
DYES = {"morski (domyslny)": "#475B5C", "rdzawy": "#7A4630", "lesny": "#53603A", "grafit": "#4C4945"}
MAIN = {"v1b": "#4C505B"}
OCHRE = "#A8824A"
OCHRE_D = "#7B5F33"
OCHRE_L = "#C1A06B"
FELT = "#584A41"
FELT_D = "#393230"
FELT_L = "#84766A"
RIBBON = "#96503C"  # the hat's ribbon: its own shade, not the scarf's
RIBBON_D = "#65342A"
STRAW = "#CDB27A"
STRAW_D = "#9C8150"
STRAW_L = "#E3CE9C"
RUST = "#A2442F"
RUST_D = "#6E2F22"
LINEN = U.PARCH
LINEN_L = U.PARCH_L
LEATHER, LEATHER_L, LEATHER_D = "#4A3322", "#6B4A30", "#2E2017"
BRASS, BRASS_L, BRASS_D = U.BRASS, U.BRASS_L, U.BRASS_D
TIN = "#9DA3A8"
DUST = "#A8957A"
main_override = None


def straw():
    return VARIANT == "v1b"


def scale_hex(h, k, grey=0.0):
    c = P.hexf(h) * k
    c = c * (1 - grey) + c.mean() * grey
    return "#%02X%02X%02X" % P.rgb8(c)


def pal():
    m = main_override or MAIN.get(VARIANT, DYES["morski (domyslny)"])
    acc = (RUST, RUST_D, "#C4664C") if straw() else (OCHRE, OCHRE_D, OCHRE_L)
    hat = (STRAW, STRAW_D, STRAW_L) if straw() else (FELT, FELT_D, FELT_L)
    return {"main": m, "main_d": scale_hex(m, 0.66), "main_l": scale_hex(m, 1.28, 0.12),
            "acc": acc[0], "acc_d": acc[1], "acc_l": acc[2], "thread": LINEN_L,
            "hat": hat[0], "hat_d": hat[1], "hat_l": hat[2]}


U.pal = pal  # the shared painter layers (gores) take this outfit's colours


def bump(t, c, w):
    """A smooth bump (1 at angle c, 0 past +-w degrees)."""
    d = abs((t - c + 180.0) % 360.0 - 180.0)
    return ss(w, 0.0, d)


def tri(t, c, w):
    """A hard V (1 at angle c, linear to 0 at +-w): a crease or a tear."""
    d = abs((t - c + 180.0) % 360.0 - 180.0)
    return max(0.0, 1.0 - d / w)


# ---------------------------------------------------------------------------------------------------------------
# the hat

HAT = {"o": Vector((0.0, 0.03, 2.80))}


def hat_rot():
    # leaning back a little (the back of the brim shows to the camera) and to the wearer's left
    return Matrix.Rotation(math.radians(5.0 if straw() else 6.0), 3, "Y") @ \
        Matrix.Rotation(math.radians(-5.0), 3, "X")


def hat_w(p):
    return HAT["o"] + hat_rot() @ p


def brim_local(t, s):
    """The brim's point at angle t (degrees; -90 the face, 0 the wearer's left, 90 the back), s 0 at the crown .. 1
    at the edge, in the hat's own frame."""
    if straw():
        R = 1.30 + 0.05 * bump(t, 90, 60) + 0.018 * math.sin(math.radians(5 * t + 40))
        up = bump(t, 118, 36)
        z = -0.13 * s ** 2 + 0.30 * s ** 2.2 * up - 0.20 * s ** 2 * bump(t, 15, 50) - 0.16 * s ** 2 * bump(t, 200, 50)
        z -= 0.15 * s * tri(t, 62, 15) + 0.10 * s * tri(t, 160, 12)
        R -= 0.16 * tri(t, 150, 8) + 0.10 * up + 0.05 * tri(t, 62, 15)
    else:
        up = bump(t, 186, 58)
        R = 1.24 + 0.12 * bump(t, 72, 62) + 0.024 * math.sin(math.radians(5 * t + 40)) - 0.22 * bump(t, 184, 92)
        z = 0.02 * s - 0.05 * s ** 2 + 0.62 * s ** 1.4 * up
        z -= 0.14 * s ** 2 * bump(t, 18, 55) + 0.06 * s ** 2 * bump(t, 92, 45) + 0.02 * s ** 2 * bump(t, -90, 45)
        z -= 0.17 * s * bump(t, 48, 22)
        z += 0.06 * s * bump(t, 72, 20)
        R -= 0.22 * tri(t, 110, 8.0) + 0.04 * bump(t, 48, 22)
    a, b = math.cos(math.radians(t)), math.sin(math.radians(t))
    x0, y0 = G.se(math.radians(t), 0.655, 0.665, 2.7)
    r0 = math.hypot(x0, y0)
    r = lerp(r0, R, s)
    return Vector((a * r, b * r, z))


def brim_pt(t, s, lift=0.0):
    p = brim_local(t, s)
    if lift:
        e = 0.02
        dt = brim_local(t + 2, max(s, 0.05)) - brim_local(t - 2, max(s, 0.05))
        dr = brim_local(t, s + e) - brim_local(t, s - e)
        n = dr.cross(dt).normalized()
        if n.z < 0 and abs(n.z) > 0.2:
            n = -n
        p = p + n * lift
    return hat_w(p)


def crown_rows():
    zs = ([(-0.01, 0.660, 0.670), (0.12, 0.655, 0.662), (0.26, 0.640, 0.645), (0.36, 0.600, 0.600), (0.405, 0.480, 0.480), (0.40, 0.300, 0.300)] if straw() else
          [(0.13, 0.650, 0.660), (0.32, 0.625, 0.638), (0.47, 0.565, 0.580),
           (0.575, 0.440, 0.455), (0.645, 0.235, 0.250)])
    rows = []
    for j, (z, a, b) in enumerate(zs):
        row = []
        top = j / (len(zs) - 1)
        for i in range(20):
            t = 90.0 + 360.0 * i / 20
            x, y = G.se(math.radians(t), a, b, 2.7 if j < 2 else 2.35 if j < 3 else 2.1)
            zz = z
            if not straw():
                # slumped with age: a round dome with one shallow crooked dent, a soft push at the back left and the
                # front right, the whole crown sagging back to the wearer's left (no tidy twin pinches: not a cowboy hat)
                k = ss(0.35, 1.0, top)
                zz -= 0.050 * k * math.exp(-(((x - 0.10) * 0.9 + (y + 0.05) * 0.35) / 0.20) ** 2)
                for c, d in ((44, 0.085), (-135, 0.06), (125, 0.03)):
                    q = 1.0 - d * ss(0.15, 0.75, top) * bump(t, c, 40)
                    x, y = x * q, y * q
                zz += 0.03 * k * ss(0.2, -0.5, x) - 0.03 * k * ss(0.0, 0.5, y)
                x, y = x + 0.07 * top, y + 0.06 * top
            else:
                zz -= 0.05 * ss(0.4, 1.0, top) * bump(t, 30, 70)
                q = 1.0 - 0.06 * ss(0.3, 0.8, top) * bump(t, 62, 30)
                x, y = x * q, y * q
            row.append(hat_w(Vector((x, y, zz))))
        rows.append(row)
    pole = hat_w(Vector((0, 0.02, 0.39) if straw() else (0.08, 0.06, 0.635)))
    return rows, pole


def hat():
    L = "L6_Kapelusz"
    pcs = []
    slot = "linen"
    # the brim in two halves (each keeps the atlas' full width): the back 0..180, the front 180..360
    extra = (62, 150, 160) if straw() else (102, 110, 118)
    nb, nf = 33, 22  # even, fine steps: the edge must read as a curve
    ang = [180.0 * i / nb for i in range(nb + 1)]
    for c in extra:
        k = min(range(1, nb), key=lambda i: abs(ang[i] - c))
        ang[k] = float(c)
    half = {"back": ang, "front": [180.0 + 180.0 * i / nf for i in range(nf + 1)]}
    r = random.Random(17)
    for nm, an in half.items():
        rows = []
        for s in (1.0, 0.60, 0.0):
            row = []
            for i, t in enumerate(an):
                q = s
                if s == 1.0 and 0 < i < len(an) - 1:
                    q += r.uniform(-0.045, 0.03) if straw() else r.uniform(-0.004, 0.003)
                row.append(hat_w(brim_local(t, q)))
            rows.append(row)
        pcs.append(Piece("brim_" + nm, L, slot, "brim_" + nm, "Head", rows=rows, closed=False,
                         double={"thick": 0.034, "style": "brim_under", "slot": slot, "density": 0.42},
                         inside=HAT["o"] - Z * 3))
    rows, pole = crown_rows()
    pcs.append(Piece("crown", L, slot, "crown", "Head", rows=rows, closed=True, caps=(None, pole),
                     inside=HAT["o"] + Z * 0.1))
    # the band: a folded strip of cloth, a knot at the back left, two loose ends over the brim and down
    hb = 0.02 if straw() else 0.0
    rows = []
    for dz, dr in ((0.0, 0.040), (0.16, 0.036), (0.175, -0.035)):
        row = []
        for i in range(18):
            t = 90.0 + 360.0 * i / 18
            x, y = G.se(math.radians(t), 0.655 + dr, 0.665 + dr, 2.7)
            row.append(hat_w(Vector((x, y, hb + dz + 0.012 * math.sin(math.radians(2 * t))))))
        rows.append(row)
    pcs.append(Piece("hat_band", L, "linen", "hat_band", "Head", rows=rows, closed=True, inside=HAT["o"]))
    tk = 66.0 if not straw() else 100.0
    kc = brim_pt(tk, 0.10) + Z * 0.09
    v, f = G.rounded_box(kc, (0.17, 0.12, 0.15), 0.045, hat_rot() @ Matrix.Rotation(math.radians(tk - 90), 3, "Z"), 1)
    pcs.append(Piece("band_knot", L, "linen", "band_tail", "Head", verts=v, faces=f, inside=kc))
    for q, (dt, drop, w) in enumerate(((-3.0, 0.42, 0.085), (11.0, 0.27, 0.075))):
        rows = []
        path = [(0.12, 0.05), (0.45, 0.03), (0.80, 0.03), (1.03, 0.03)]
        cs = [brim_pt(tk + dt * s, s, lf) for s, lf in path]
        out = Vector((math.cos(math.radians(tk + dt)), math.sin(math.radians(tk + dt)), 0))
        cs += [cs[-1] + out * 0.05 - Z * drop * 0.5, cs[-1] + out * 0.02 - Z * drop + X * 0.03]
        side = Z.cross(out).normalized()
        for k, c in enumerate(cs):
            ww = w * (0.7 + 0.4 * k / 5)
            tw = 0.02 * math.sin(k * 1.4 + q)
            rows.append([c - side * ww + Z * tw, c + side * ww - Z * tw])
        rows = rows[::-1]
        rows[0][0] = rows[0][0] - Z * 0.05
        pcs.append(Piece(f"band_tail_{q}", L, "linen", "band_tail", "Head", rows=rows, closed=False,
                         double={"thick": 0.012, "style": "band_tail", "slot": "linen", "density": 0.5},
                         inside=HAT["o"] - Z * 0.6))
    pcs += keepsakes(hb)
    return pcs


def band_pt(t, z, out):
    x, y = G.se(math.radians(t), 0.69 + out, 0.70 + out, 2.7)
    return hat_w(Vector((x, y, z)))


def disc(c, o, r, name, layer, wt, style, slot="metal", points=0, depth=0.022, dome=0.012, share=None, segs=8):
    if points:
        ol = G.star_outline(points, r, r * 0.45)
    else:
        ol = [(r * math.cos(2 * math.pi * k / segs), r * math.sin(2 * math.pi * k / segs)) for k in range(segs)]
    v, f = G.prism(ol, depth, c, G.mat_look(o), dome=dome)
    return Piece(name, layer, slot, style, wt, verts=v, faces=f, inside=c, share=share)


def keepsakes(hb):
    """The band's keepsakes, each different: a tin badge with a leaf, an enamelled pilgrim-road token, a holed coin, a
    folded ticket, a dried sprig, a key; the pinned side's round pilgrim badge (a shell); a long pheasant feather."""
    L = "L6_Kapelusz"
    pcs = []
    R = hat_rot()

    def o_at(t):
        return (R @ Vector((math.cos(math.radians(t)), math.sin(math.radians(t)), 0.1))).normalized()
    t0 = 0.0 if not straw() else 24.0
    z0 = 0.11 + hb
    pcs.append(disc(band_pt(90 + t0, z0, 0.015), o_at(90 + t0), 0.105, "badge_tin", L, "Head", "badge_tin", segs=10))
    pcs.append(disc(band_pt(112 + t0, z0 + 0.02, 0.015), o_at(112 + t0), 0.082, "badge_enamel", L, "Head", "enamel"))
    pcs.append(disc(band_pt(32 + t0 * 0.3, z0 - 0.01, 0.015), o_at(32 + t0 * 0.3), 0.078, "badge_coin", L, "Head", "coin"))
    # the ticket: a stiff folded paper tucked in the band, standing over it
    c = band_pt(133 + t0, z0 + 0.10, 0.012)
    pcs.append(U.note(c, R @ Z, o_at(133 + t0), 0.17, 0.25, "hat_ticket", L, "Head", 0.02, 14.0, style="note2"))
    # the brooch on the turned-up side (on the brim's underside, which faces out there)
    if straw():
        tb, sb, lf = 118.0, 0.74, 0.03
        c = brim_pt(tb, sb, lf)
        o = (c - (HAT["o"] + Z * 1.2)).normalized() * -1
        o = (R @ Vector((-0.25, 0.2, 1.0))).normalized()
        c = c + o * 0.03
    else:
        tb, sb = 176.0, 0.66
        c = brim_pt(tb, sb)
        du = brim_pt(tb, sb + 0.05) - brim_pt(tb, sb - 0.05)
        o = du.cross(brim_pt(tb + 3, sb) - brim_pt(tb - 3, sb)).normalized()
        if o.x > 0:
            o = -o
        c = c + o * 0.05
    pcs.append(disc(c, o, 0.150, "brooch_rim", L, "Head", "brass_plain", depth=0.026, dome=0.0, segs=12))
    pcs.append(disc(c + o * 0.016, o, 0.122, "brooch", L, "Head", "brooch_disc", depth=0.018, dome=0.010, segs=12))
    # the feathers, tucked behind the band at the right back, sweeping back over the brim
    tf = 146.0 if not straw() else 52.0
    b = band_pt(tf, z0 - 0.04, 0.012)
    o = o_at(tf)
    d1 = (R @ Vector((-0.22 if not straw() else 0.30, 0.50, 0.80))).normalized()
    d2 = (R @ Vector((-0.42 if not straw() else 0.52, 0.62, 0.60))).normalized()
    pcs.append(feather(b, d1, o, 1.05, 0.095, "feather_a", "feather"))
    pcs.append(feather(b + o * 0.02, d2, o, 0.66, 0.085, "feather_b", "feather_b"))
    # a dried sprig at the coin's side
    bs = band_pt(12 + t0 * 0.3, z0 - 0.02, 0.012)
    o = o_at(12)
    d = (R @ Vector((0.42, 0.28, 0.85))).normalized()
    pcs.append(Piece("sprig_stem", L, "linen", "sprig", "Head", rows=G.tube_rows([bs, bs + d * 0.18, bs + d * 0.34 + Y * 0.02], 0.011, 3, False),
                     closed=True, uvmode="norm", inside=bs + d * 0.1))
    for k, (h, sd) in enumerate(((0.16, 1), (0.25, -1), (0.35, 0))):
        q = bs + d * h + d.cross(o).normalized() * 0.045 * sd
        rows = G.lathe(q - d * 0.03, d, [(0.024, 0.0), (0.038, 0.03)], 4)
        pcs.append(Piece(f"sprig_bud_{k}", L, "linen", "bud", "Head", rows=rows, closed=True, uvmode="norm",
                         caps=(q - d * 0.045, q + d * 0.04), inside=q, share="bud"))
    return pcs


def feather(base, d, facing, ln, wd, name, style, curve=0.16):
    side = d.cross(facing).normalized()
    nrm = side.cross(d).normalized()
    rows = []
    n = 6
    for k in range(n):
        s_ = k / (n - 1)
        w = wd * (0.25 + 0.75 * math.sin(math.pi * min(1.0, 0.12 + s_ * 0.88)) ** 0.8) * (1.0 - 0.3 * s_) + 0.004
        w = 0.014 if k == 0 else w * (0.12 if k == n - 1 else 1.0)
        c = base + d * (ln * s_) + (Vector((0, 1, 0)) * 0.7 - Z * 0.7) * (curve * ln * s_ * s_)
        rows.append([c - side * w * (0.75 if k % 3 else 0.6), c + nrm * 0.012, c + side * w])
    return Piece(name, "L6_Kapelusz", "linen", style, "Head", rows=rows, closed=False,
                 double={"thick": 0.012, "style": style, "slot": "linen", "density": 0.8}, inside=base - nrm * 0.4)


# ---------------------------------------------------------------------------------------------------------------
# the waistcoat, belt


def waist_pt(t, out=0.0, z=0.48):
    x, y = G.se(math.radians(t), 0.722 + out, 0.462 + out, 2.4)
    return Vector((x, y, z))


def vest():
    pcs = []
    L = "L2_Kamizelka"
    prof = [(0.36, 0.715, 0.442, 0.00, 2.45, 1.5), (0.62, 0.682, 0.432, 0.00, 2.45, 1.5),
            (0.95, 0.774, 0.456, -0.012, 2.45, 2.0), (1.18, 0.866, 0.468, -0.02, 2.5, 7.0),
            (1.36, 0.900, 0.462, -0.015, 2.5, 13.0), (1.52, 0.888, 0.440, -0.01, 2.5, 21.0),
            (1.66, 0.796, 0.400, 0.00, 2.4, 29.0), (1.80, 0.560, 0.335, 0.01, 2.2, 38.0)]
    rows = [G.ring(Vector((0, cy, z)), a, b, n, 25, -90 + g, 270 - g) for z, a, b, cy, n, g in prof]
    pcs.append(Piece("vest_torso", L, "leather", "vest", U.torso_w, rows=rows, closed=False, inside=Vector((0, 0, 1.1))))
    zs = [-0.40, -0.12, 0.14, 0.40, 0.54]
    A, B = [0.800, 0.752, 0.722, 0.708, 0.700], [0.512, 0.490, 0.466, 0.446, 0.436]
    g = [15.0, 9.0, 5.0, 2.5, 2.0]
    rows = [G.ring(Vector((0, 0.0, z)), a, b, 2.3, 25, -90 + q, 270 - q) for z, a, b, q in zip(zs, A, B, g)]
    for i, p in enumerate(rows[0]):
        p.z += 0.10 * max(0.0, 1 - min(i, 24 - i) / 2.5) ** 2
    pcs.append(Piece("vest_skirt", L, "leather", "vest_skirt", U.skirt_w, rows=rows, closed=False,
                     inside=Vector((0, 0, 0))))
    U.waist_pt = waist_pt
    for p in U.belt():
        p.layer = L
        pcs.append(p)
    # a pouch and a pocket compass on a chain, both in the coat's opening
    o = U.outward(-60)
    c = waist_pt(-60, 0.075, 0.30)
    v, f = G.rounded_box(c, (0.20, 0.11, 0.21), 0.035, G.mat_look(o), 1)
    pcs.append(Piece("pouch", L, "leather", "strap", U.torso_w, verts=v, faces=f, inside=c))
    v, f = G.rounded_box(c + o * 0.052 + Z * 0.045, (0.215, 0.02, 0.12), 0.009, G.mat_look(o), 1)
    pcs.append(Piece("pouch_flap", L, "leather", "belt", U.torso_w, verts=v, faces=f, inside=c))
    pcs.append(disc(c + o * 0.068 - Z * 0.005, o, 0.024, "pouch_stud", L, U.torso_w, "brass_plain", share="stud"))
    a = Vector((0.02, -0.505, 0.98))
    b = Vector((-0.17, -0.475, 0.72))
    pcs += U.chain_tube(a, b, Vector((0, -0.02, -0.12)), "chain_compass", L, "UpperTorso", 0.014, 8)
    pcs.append(disc(b + Vector((0, -0.03, -0.06)), Vector((-0.15, -1, 0.05)).normalized(), 0.082, "compass", L,
                    "UpperTorso", "compass", depth=0.03, dome=0.006))
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# the coat

CZ = [-1.50, -1.26, -1.00, -0.72, -0.44, -0.16, 0.12, 0.36, 0.56]
CA = [1.150, 1.085, 1.010, 0.930, 0.858, 0.802, 0.768, 0.752, 0.742]
CB = [0.830, 0.780, 0.715, 0.650, 0.592, 0.546, 0.512, 0.492, 0.480]
CC = [0.10, 0.085, 0.06, 0.04, 0.028, 0.018, 0.01, 0.0, 0.0]
C_AMP = [0.060, 0.050, 0.040, 0.030, 0.020, 0.012, 0.004, 0.0, 0.0]
C_FRONT = [44.0, 42.0, 39.0, 36.0, 33.0, 30.0, 28.0, 26.0, 25.0]
C_VENT = [10.5, 7.4, 4.6, 2.5, 1.0, 0.0, 0.0, 0.0, 0.0]


def coat_at(z):
    return tuple(interp(z, CZ, q) for q in (CA, CB, CC, C_AMP))


def on_coat(t, z, out=0.0):
    a, b, cy, amp = coat_at(z)
    x, y = G.se(math.radians(t), a + amp + out, b + amp + out, 2.3)
    return Vector((x, y + cy, z))


def panel_w(side):
    """A coat tail: above the vent it blends across the middle (both tails move as one), below it goes with its own
    leg (thigh, then 70% of the calf)."""
    own = 1.0 if side == "Left" else 0.0

    def f(p):
        z = p.z
        up = ss(0.32, 0.64, z)
        hip = (1 - up) * ss(-0.42, 0.10, z)
        legs = max(0.0, 1 - up - hip)
        left = lerp(ss(-0.42, 0.42, p.x), own, ss(-0.02, -0.70, z))
        lo = ss(-0.78, -1.40, z) * 0.72
        r = math.hypot(p.x, p.y) or 1.0
        soft = 0.12 * (1.0 - ss(0.2, 0.7, abs(p.y) / r))
        w = {"UpperTorso": up, "LowerTorso": hip + legs * soft}
        for sd, k in (("Left", left), ("Right", 1 - left)):
            w[sd + "UpperLeg"] = legs * (1 - soft) * k * (1 - lo)
            w[sd + "LowerLeg"] = legs * (1 - soft) * k * lo
        return {b: v for b, v in w.items() if v > 1e-4}
    return f


def coat():
    pcs = []
    L = "L3_Plaszcz"
    prof = [(0.34, 0.790, 0.520, 0.00, 2.4, 25.0), (0.62, 0.742, 0.498, 0.00, 2.4, 25.0),
            (0.95, 0.818, 0.505, -0.005, 2.45, 27.0), (1.18, 0.908, 0.512, -0.01, 2.5, 29.0),
            (1.36, 0.940, 0.505, -0.01, 2.5, 32.0), (1.52, 0.925, 0.484, -0.005, 2.5, 36.0),
            (1.66, 0.834, 0.440, 0.00, 2.4, 42.0), (1.80, 0.600, 0.372, 0.01, 2.2, 50.0)]
    rows = [G.ring(Vector((0, cy, z)), a, b, n, 27, -90 + g, 270 - g) for z, a, b, cy, n, g in prof]
    pcs.append(Piece("coat_torso", L, "linen", "coat_torso", U.torso_w, rows=rows, closed=False,
                     double={"thick": 0.012, "style": "coat_lining", "slot": "silk", "density": 0.3},
                     inside=Vector((0, 0, 1.1))))
    C = 18
    r = random.Random(5)
    for side in ("Left", "Right"):
        rows, cents = [], []
        for j, z in enumerate(CZ):
            t0, t1 = ((-90 + C_FRONT[j], 90 - C_VENT[j]) if side == "Left" else (90 + C_VENT[j], 270 - C_FRONT[j]))
            rows.append(G.ring(Vector((0, CC[j], z)), CA[j], CB[j], 2.3, C, t0, t1))
            cents.append(Vector((0, CC[j], z)))
        rows, F = U.fold_rows(rows, cents, C_AMP, 9, phase=0.9, closed=False)
        for i, p in enumerate(rows[0]):  # a worn, uneven hem: lower at the back, the corners swung up
            e = min(i, C - 1 - i)
            back = ss(0.0, 0.6, p.y / max(1e-3, math.hypot(p.x, p.y)))
            p.z += -0.07 * back + 0.025 * F[0][i] + r.uniform(-0.018, 0.018) + 0.05 * (e == 0)
        pcs.append(Piece("coat_tail_" + side, L, "linen", "coat_tail_" + side, panel_w(side), rows=rows, closed=False,
                         fold=F, double={"thick": 0.024, "style": "tail_lining", "slot": "silk", "density": 0.45},
                         inside=Vector((0, 0, -0.5))))
    for side, t in (("Left", -34.0), ("Right", 214.0)):  # flapped pockets on the front of the tails
        o = (on_coat(t + 6, -0.28) - on_coat(t - 6, -0.28)).cross(on_coat(t, -0.15) - on_coat(t, -0.41)).normalized()
        for nm, z, size, st in (("pocket", -0.30, (0.21, 0.050, 0.28), "pocket"),
                                ("pocket_flap", -0.18, (0.23, 0.040, 0.11), "cuff_flat")):
            c = on_coat(t, z, 0.004 if nm == "pocket" else 0.022)
            v, f = G.rounded_box(c, size, 0.012, G.mat_look(o), 1)
            pcs.append(Piece(f"{nm}_{side}", L, "linen", st, K.w_fixed(panel_w(side)(on_coat(t, -0.25))), verts=v,
                             faces=f, inside=c))
        pcs.append(disc(on_coat(t, -0.20, 0.046), o, 0.028, "pocket_stud_" + side, L,
                        K.w_fixed(panel_w(side)(on_coat(t, -0.25))), "brass_plain", share="stud"))
    for side, sx in (("Left", 1.0), ("Right", -1.0)):
        sp = [(0.16, 0.272), (0.30, 0.262), (0.46, 0.250), (0.62, 0.252), (0.74, 0.266), (0.88, 0.262), (1.04, 0.284),
              (1.18, 0.290), (1.30, 0.284)]
        amps = [0.0, 0.006, 0.012, 0.014, 0.018, 0.012, 0.010, 0.006, 0.0]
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
        rows = []
        for z, dr in ((0.135, 0.018), (0.142, 0.040), (0.34, 0.052), (0.405, 0.045), (0.41, 0.010)):
            cc = U.sleeve_centre(sx, z)
            row = G.ring(cc, 0.232 + dr, 0.268 + dr * 1.3, 2.1, 14)
            for q in row:  # the turned cuff's top edge rises to a point at the back of the arm
                if z > 0.3:
                    q.z += 0.05 * max(0.0, (q.y - cc.y) / 0.32) ** 2
            rows.append(row)
        pcs.append(Piece("cuff_" + side, L, "linen", "cuff", K.w_arm(side), rows=rows, closed=True,
                         inside=U.sleeve_centre(sx, 0.27)))
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# the cape and the scarf


def hem_cape(t):
    back = max(math.sin(math.radians(t)), 0.0)
    side = abs(math.cos(math.radians(t)))
    lean = 0.13 * math.cos(math.radians(t))  # longer over the left shoulder: it hangs crooked
    tear = 0.17 * tri(t, 124, 9.0)  # torn over the right shoulder blade
    return 1.15 - 0.05 * side ** 2 - 0.20 * back ** 1.5 - lean * back + tear


def hem_cape2(t):
    back = max(math.sin(math.radians(t)), 0.0)
    return 1.42 - 0.04 * abs(math.cos(math.radians(t))) ** 2 - 0.12 * back ** 1.5


def cape():
    L = "L4_Peleryna"
    pcs = []
    wt = K.w_shoulders(0.75)
    tiers = [("cape", hem_cape, 0.0, 41, 8, 0.024)]
    if straw():
        tiers.append(("cape2", hem_cape2, 0.05, 37, 5, 0.012))
    for nm, hem, off, C, R, thick in tiers:
        rows = U.tier_rows(C, R, 27.0, 36.0, 1.92, hem, off)
        cents = [Vector((0, 0.05, sum(q.z for q in r_) / len(r_))) for r_ in rows]
        amps = [0.050, 0.042, 0.028, 0.016, 0.006, 0, 0, 0][:R] if nm == "cape" else [0.016, 0.010, 0, 0, 0]
        rows, F = U.fold_rows(rows, cents, amps, 8, phase=0.3, edge_fade=0.06, closed=False)
        r = random.Random(31)
        for i, q in enumerate(rows[0]):
            q.z += 0.045 * F[0][i] + r.uniform(-0.018, 0.018)
        U.push_out_arms(rows, 0.355 + off, z1=1.28, x=0.955)
        pcs.append(Piece(nm, L, "linen", nm, wt, rows=rows, closed=False, fold=F,
                         double={"thick": thick, "style": "cape_lining", "slot": "silk", "density": 0.45},
                         inside=Vector((0, 0, 1.3))))
    return pcs


def scarf(under):
    L = "L4_Peleryna"
    pcs = []
    # two loose loops round the neck: a flat wide wrap with two or three
    # folds running round it, and a narrower turn over it, crossing it aslant
    for k, (a, b, z, tilt, ra, rz) in enumerate(((0.622, 0.510, 1.880, -0.065, 0.074, 0.128),
                                                 (0.570, 0.462, 1.985, 0.060, 0.058, 0.080))):
        rows = []
        n = 22
        r = random.Random(41 + k)
        for i in range(n):
            t = math.radians(90 + 360.0 * i / n)
            c = Vector((math.cos(t) * a, 0.02 + math.sin(t) * b, z + tilt * -math.sin(t) + 0.02 * math.sin(3 * t + k)))
            o = Vector((math.cos(t), math.sin(t), 0))
            m = 1 + 0.16 * math.sin(2 * t + 2.2 * k + 0.6) + 0.07 * math.sin(5 * t + k) + r.uniform(-0.05, 0.05)
            row = []
            for q in range(10):
                a_ = 2 * math.pi * q / 10
                # the folds: the outer face alternates ridge and groove, drifting along the wrap
                g = 1 + 0.34 * max(0.0, math.cos(a_)) * math.sin(3.2 * a_ + 1.3 * math.sin(t + k) + 0.9)
                row.append(c + o * (math.cos(a_) * ra * m * g + 0.03 * math.sin(a_) * -1) + Z * (math.sin(a_) * rz * m))
            rows.append(row)
        rows.append([q.copy() for q in rows[0]])
        pcs.append(Piece(f"scarf_loop_{k}", L, "linen", "scarf_loop", "UpperTorso", rows=rows, closed=True,
                         uvmode="norm", inside=None))
        pcs[-1].inside = Vector((0, 0.02 + b, z + tilt * -1))
    # the knot the tails hang from (it also hides the loops' seam)
    c = Vector((-0.075, 0.565, 1.895))
    v, f = G.rounded_box(c, (0.31, 0.15, 0.25), 0.055, Matrix.Rotation(math.radians(-9), 3, "Y") @ Matrix.Rotation(
        math.radians(12), 3, "X"), 1)
    pcs.append(Piece("scarf_knot", L, "linen", "scarf_knot", "UpperTorso", verts=v, faces=f, inside=c))
    bvh = K.grid_bvh(under)

    def cast(x, z, prev):
        h = bvh.ray_cast(Vector((x, 3.0, z)), -Y, 4.0)
        return h[0].y if h[0] is not None and h[0].y > 0.2 else prev
    # the tails down the back, lying on the cape, each a little twisted and of its own length
    for k, (x0, x1, z1, w) in enumerate(((0.02, -0.12, 0.95, 0.150), (-0.18, -0.36, 1.13, 0.120))):
        n = 9 if k == 0 else 7
        rows = []
        prev = 0.6
        for j in range(n):
            s = j / (n - 1)
            z = lerp(1.87, z1, s)
            x = lerp(x0, x1, s) + 0.03 * math.sin(s * 5 + k)
            ww = w * (0.72 + 0.28 * ss(0, 0.35, s)) * (1 + 0.05 * math.sin(s * 9))
            row = []
            for i in range(4):
                u = i / 3 * 2 - 1
                prev = max(cast(x + u * ww, z, prev), prev - 0.02) if z < 1.7 else cast(x + u * ww, z, prev)
                y = prev + 0.035 + 0.012 * k + 0.018 * (1 - u * u) + 0.05 * ss(0.85, 1.0, s)
                if s < 0.12:
                    y = min(max(y, 0.57), 0.60)
                row.append(Vector((x + u * ww, y, z + 0.02 * u)))
            rows.append(row)
        rows = rows[::-1]
        for q, i in ((0.03, 0), (-0.03, 2)):
            rows[0][i].z += q
        pcs.append(Piece(f"scarf_tail_{k}", L, "linen", "scarf_tail", "UpperTorso", rows=rows, closed=False,
                         double={"thick": 0.024, "style": "scarf_tail", "slot": "linen", "density": 0.4},
                         inside=Vector((0, 0, 1.2))))
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# the luggage

ROLL_Z = 0.40


def back_y(bvh, x, z, default=0.45):
    h = bvh.ray_cast(Vector((x, 3, z)), -Y, 2.8)
    return h[0].y if h[0] is not None else default


def luggage(under, cape_, sleeves):
    L = "L5_Bagaz"
    pcs = []
    wl = K.w_fixed({"LowerTorso": 0.65, "UpperTorso": 0.35})
    r0 = 0.165
    coat_b = K.grid_bvh(under)

    def roll_y(x):  # bent round the waist, pressed into the coat a little
        return max(back_y(coat_b, x + e, ROLL_Z + dz) for e in (-0.05, 0.0, 0.05) for dz in (-0.10, 0.0, 0.10)) + r0 - 0.025
    yc = roll_y(0.0)
    # the blanket roll: lumpy, pinched under its two straps
    rows, r = [], random.Random(7)
    xs = [-0.60, -0.585, -0.42, -0.30, -0.18, 0.0, 0.18, 0.30, 0.42, 0.585, 0.60]
    for k, x in enumerate(xs):
        rr = r0 * (0.80 if k in (0, 10) else 0.88 if k in (3, 7) else 1.0 + 0.05 * math.sin(k * 2.1))
        c = Vector((x, roll_y(x), ROLL_Z - 0.02 * math.cos(x * 2.4)))
        rows.append([c + (Y * math.cos(2 * math.pi * i / 12) + Z * math.sin(2 * math.pi * i / 12)) *
                     rr * (1 + r.uniform(-0.03, 0.03)) for i in range(12)])
    pcs.append(Piece("roll", L, "linen", "roll", wl, rows=rows, closed=True, uvmode="norm",
                     inside=Vector((0, yc, ROLL_Z))))
    for s in (-1, 1):  # the ends: a spiral of the rolled blanket
        c = Vector((s * 0.61, roll_y(s * 0.60), ROLL_Z))
        v, f = G.prism([(r0 * 0.84 * math.cos(2 * math.pi * i / 12), r0 * 0.84 * math.sin(2 * math.pi * i / 12))
                        for i in range(12)], 0.02, c, G.mat_look(X * s))
        pcs.append(Piece(f"roll_end_{s}", L, "linen", "roll_end", wl, verts=v, faces=f, inside=c, share="roll_end"))
        x = s * 0.30
        rows = []
        for dx, rr in ((-0.042, 0.150), (-0.040, 0.166), (0.040, 0.166), (0.042, 0.150)):
            rows.append([Vector((x + dx, roll_y(x), ROLL_Z - 0.015)) + (Y * math.cos(2 * math.pi * i / 12) + Z * math.sin(
                2 * math.pi * i / 12)) * rr for i in range(12)])
        pcs.append(Piece(f"roll_strap_{s}", L, "leather", "strap", wl, rows=rows, closed=True, uvmode="norm",
                         inside=Vector((x, roll_y(x), ROLL_Z))))
        c = Vector((x, roll_y(x) + 0.172, ROLL_Z - 0.02))
        v, f = G.prism([(-0.05, -0.04), (0.05, -0.04), (0.05, 0.04), (-0.05, 0.04)], 0.018, c, G.mat_look(Y), dome=0.006)
        pcs.append(Piece(f"roll_buckle_{s}", L, "metal", "brass", wl, verts=v, faces=f, inside=c, share="roll_buckle"))
        # the shoulder strap from the roll up under the cape
        bvh = K.grid_bvh(under)
        rows = []
        for q in range(5):
            z = lerp(0.52, 1.24, q / 4)
            xx = s * lerp(0.30, 0.40, q / 4)
            h = bvh.ray_cast(Vector((xx, 3, z)), -Y, 4)
            y = (h[0].y if h[0] is not None else 0.5) + 0.028
            rows.append([Vector((xx - 0.042, y, z)), Vector((xx + 0.042, y, z))])
        pcs.append(Piece(f"back_strap_{s}", L, "leather", "strap", U.torso_w, rows=rows, closed=False,
                         double={"thick": 0.012, "style": "strap", "slot": "leather", "density": 0.4},
                         inside=Vector((0, 0, 0.9))))
    # the map tube slung aslant over the small of the back: from the roll up past the left shoulder's outline (short,
    # thick and brass-capped: not a staff), a rolled map strapped under it; it moves with the chest, like the cape
    wt = K.w_fixed({"UpperTorso": 1.0})
    floor = K.grid_bvh(under + sleeves)
    back = K.grid_bvh(cape_)
    r1 = 0.098
    ends = [(-0.18, 0.700), (1.39, 1.535)]

    def lie(p, q, rad, press=0.13):
        """The straight line p-q strapped to the back: as close as the coat lets it, pressing the cape in."""
        n, best = 14, None
        ys = []
        for k in range(n + 1):
            x, z = lerp(p[0], q[0], k / n), lerp(p[1], q[1], k / n)
            ys.append(max(max(back_y(back, x, z + dz, 0.0) - press, back_y(floor, x, z + dz, 0.0) + 0.05)
                          for dz in (-rad, 0.0, rad)))
        for u in range(36):  # the lower end no further out than the roll it rests on
            y0 = 0.40 + u * 0.01
            y1 = max(0.20, max((ys[k] - y0 * (1 - k / n)) / (k / n) for k in range(3, n + 1)))
            if y0 < max(ys[:3]) or (best and y0 + y1 >= best[0]):
                continue
            best = (y0 + y1, y0, y1)
        return (Vector((p[0], best[1] + rad, p[1])), Vector((q[0], best[2] + rad, q[1])))
    a, b = lie(ends[0], ends[1], r1)
    print("  tube", a, b, "length", round((b - a).length, 2), "slope", round(math.degrees(math.atan2(b.z - a.z, b.x - a.x)), 1))
    d = (b - a).normalized()
    ln = (b - a).length
    for p in cape_:  # the cape dented under the tube (its verts behind the tube's inner side pushed in)
        for row in p.rows:
            for q in row:
                if q.y < 0.1:
                    continue
                k = max(-0.08, min(1.08, (q - a).dot(d) / ln))
                c = a + d * ln * k
                dist = math.hypot(q.x - c.x, q.z - c.z)
                over = q.y - (c.y - r1 - 0.004)
                if over > 0 and dist < 0.36:
                    q.y -= over * ss(0.36, 0.14, dist)
        p.measure()
    back = K.grid_bvh(cape_)
    rows = G.lathe(a, d, [(r1, 0.0), (r1, ln * 0.33), (r1, ln * 0.66), (r1, ln)], 10)
    pcs.append(Piece("tube", L, "leather", "tube_map", wt, rows=rows, closed=True, uvmode="norm", inside=a.lerp(b, 0.5)))
    for k, (q, s) in enumerate(((a, -1), (b, 1))):
        rows = G.lathe(q - d * s * 0.09, d * s, [(r1 + 0.002, 0.0), (r1 + 0.018, 0.008), (r1 + 0.018, 0.13),
                                                 (r1 * 0.72, 0.165)], 10)
        pcs.append(Piece(f"tube_cap_{k}", L, "metal", "brass", wt, rows=rows, closed=True, uvmode="norm",
                         caps=(None, q + d * s * 0.08), share="tube_cap", inside=q))
    dn = Vector((d.z, 0, -d.x)).normalized()  # square to the tube, down along the back
    m0, m1 = (a + d * ln * s + dn * 0.156 + Y * 0.02 for s in (0.17, 0.90))
    dm = (m1 - m0).normalized()
    lm = (m1 - m0).length
    rows = G.lathe(m0, dm, [(0.054, 0.0), (0.056, lm * 0.5), (0.054, lm)], 8)
    pcs.append(Piece("map_roll", L, "paper", "map_roll", wt, rows=rows, closed=True, uvmode="norm",
                     caps=(m0 + dm * 0.02, m1 - dm * 0.02), inside=m0.lerp(m1, 0.5)))
    for k, s in enumerate((0.30, 0.80)):  # two straps, each round the tube and the map together
        c0 = a + d * ln * s
        t_ = (c0 - m0).dot(dm)
        c1 = m0 + dm * t_
        up = (c0 - c1).normalized()
        out = d.cross(up).normalized()
        if out.y < 0:
            out = -out
        hull = [c0 + (up * math.cos(q) + out * math.sin(q)) * (r1 + 0.012) for q in (math.radians(v) for v in (-70, -25, 20, 65, 105))]
        hull += [c1 + (-up * math.cos(q) + out * math.sin(q)) * 0.070 for q in (math.radians(v) for v in (80, 25, -40))]
        rows = [[p + d * e for p in hull] for e in (-0.045, 0.045)]
        mid = c0.lerp(c1, 0.4)
        rows = [[p + (mid - p).normalized() * 0.02 - d * 0.002 for p in rows[0]]] + rows + [
            [p + (mid - p).normalized() * 0.02 + d * 0.002 for p in rows[1]]]
        pcs.append(Piece(f"tube_strap_{k}", L, "leather", "strap", wt, rows=rows, closed=True, uvmode="norm", inside=mid))
        c = c0 + out * (r1 + 0.018)
        v, f = G.prism([(-0.05, -0.04), (0.05, -0.04), (0.05, 0.04), (-0.05, 0.04)], 0.016, c, G.mat_look(out, up), dome=0.006)
        pcs.append(Piece(f"tube_buckle_{k}", L, "metal", "brass", wt, verts=v, faces=f, inside=c, share="roll_buckle"))
    # the sling: from the tube's upper strap over the left shoulder under the scarf; a tie down to the blanket roll
    def ribbon(name, rows):
        pcs.append(Piece(name, L, "linen", "strap_sling", wt, rows=rows, closed=False,
                         double={"thick": 0.014, "style": "strap", "slot": "leather", "density": 0.4},
                         inside=Vector((0, 0, 0.9))))
    p0 = a + d * ln * 0.80
    top = Vector((0.50, 0, 1.90))
    sd = (top - Vector((p0.x, 0, p0.z))).cross(Y).normalized() * 0.052
    rows = [[p0 + Y * 0.02 - sd, p0 + Y * 0.02 + sd]]
    for k in range(1, 7):  # each edge cast on the cape
        c = Vector((p0.x, 0, p0.z)).lerp(top, k / 6)
        rows.append([Vector((q.x, back_y(back, q.x, q.z, rows[-1][i].y) + 0.03, q.z)) for i, q in enumerate((c - sd, c + sd))])
    ribbon("tube_sling", rows)
    p0 = a + d * ln * 0.30
    ribbon("tube_tie", [[q - X * 0.045, q + X * 0.045] for q in (
        p0 - Y * 0.02, Vector((0.30, p0.y - 0.10, 0.74)), Vector((0.30, roll_y(0.30) + 0.06, 0.52)))])
    # the satchel at the right of the back, hanging on the coat under the roll, a tin cup on its side
    t = 121.0
    o = U.outward(t)
    c = on_coat(t, -0.08, 0.066)
    ws = K.w_fixed(panel_w("Right")(on_coat(t, 0.10)))
    rot = G.mat_look((o + Z * 0.04).normalized())
    v, f = G.rounded_box(c, (0.50, 0.18, 0.40), 0.05, rot, 2)
    pcs.append(Piece("satchel", L, "leather", "satchel", ws, verts=v, faces=f, inside=c))
    fc = c + o * 0.098 + Z * 0.055
    v, f = G.rounded_box(fc, (0.525, 0.022, 0.30), 0.010, rot, 1)
    pcs.append(Piece("satchel_flap", L, "leather", "satchel_flap", ws, verts=v, faces=f, inside=fc))
    sd = Z.cross(o).normalized()
    for s in (-1, 1):
        q = fc + o * 0.02 + sd * 0.13 * s - Z * 0.09
        v, f = G.prism([(-0.035, -0.045), (0.035, -0.045), (0.035, 0.045), (-0.035, 0.045)], 0.016, q, rot, dome=0.006)
        pcs.append(Piece(f"satchel_buckle_{s}", L, "metal", "brass", ws, verts=v, faces=f, inside=q, share="roll_buckle"))
    q = c + sd * 0.33 - Z * 0.02 + o * 0.04
    rows = G.lathe(q - Z * 0.07, Z, [(0.060, 0.0), (0.066, 0.02), (0.074, 0.13), (0.066, 0.132), (0.055, 0.05)], 9)
    pcs.append(Piece("cup", L, "metal", "tin", ws, rows=rows, closed=True, uvmode="norm", caps=(q - Z * 0.07, q - Z * 0.03),
                     inside=q))
    hd = [q + o * (0.07 + 0.045 * math.sin(math.pi * k / 4)) + Z * (0.045 - 0.09 * k / 4) for k in range(5)]
    pcs.append(Piece("cup_handle", L, "metal", "tin", ws, rows=G.tube_rows(hd, 0.011, 3, False), closed=True,
                     uvmode="norm", inside=q + o * 0.07, share=None))
    pcs += satchel_strap(under)
    return pcs


def satchel_strap(under):
    """The satchel's strap over the chest: from under the cape at the left shoulder down to the right hip, cast on
    the coat and the waistcoat from the front, taut over the coat's opening."""
    bvh = K.grid_bvh(under)
    a, b = Vector((0.52, 0, 1.40)), Vector((-0.70, 0, 0.42))
    pts = []
    for k in range(15):
        q = a.lerp(b, k / 14)
        h = bvh.ray_cast(Vector((q.x, -3, q.z)), Y, 4)
        y = h[0].y if h[0] is not None else -0.2
        pts.append(Vector((q.x, y, q.z)))
    ys = [q.y for q in pts]
    n = len(ys)
    env = [min(ys[max(0, i - 2):i + 3]) for i in range(n)]
    env = [(env[max(0, i - 1)] + env[i] + env[min(n - 1, i + 1)]) / 3 for i in range(n)]
    rows = [[], []]
    for i, q in enumerate(pts):
        q.y = min(env[i], ys[i]) - 0.03
    pts += [Vector((-0.785, -0.06, 0.36)), Vector((-0.795, 0.14, 0.30)), Vector((-0.70, 0.40, 0.20))]
    for i, q in enumerate(pts):
        tg = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        nrm = Vector((q.x * 0.5, q.y, 0)).normalized()
        s = tg.cross(nrm).normalized()
        rows[0].append(q - s * 0.05)
        rows[1].append(q + s * 0.05)
    return [Piece("satchel_strap", "L5_Bagaz", "leather", "strap_wide", U.torso_w, rows=rows, closed=False,
                  double={"thick": 0.012, "style": "strap", "slot": "leather", "density": 0.4},
                  inside=Vector((0, 0, 0.9)))]


# ---------------------------------------------------------------------------------------------------------------
# painter layers


def tint(cv, m, col, k):
    a = np.clip(m * k, 0, 1)[..., None]
    cv.img = cv.img * (1 - a) + P.hexf(col)[None, None, :] * a


def lay_road_dust(height=0.6, amount=0.45, seed=3, col=DUST):
    """The road: pale dust creeping up from the hem in uneven tongues, splashes above it."""
    def f(cv):
        rng = np.random.default_rng(seed)
        n = P.value_noise(cv.h, cv.w, max(8, cv.ppu * 0.30), rng)
        n2 = P.value_noise(cv.h, cv.w, max(3, cv.ppu * 0.045), rng)
        reach = height * (0.70 + 0.40 * n)
        k = np.clip(1 - cv.sv / np.maximum(reach, 0.05), 0, 1) ** 1.25 * (0.85 + 0.25 * n2)
        tint(cv, k, col, amount)
        r = random.Random(seed)
        lay = Image.new("RGBA", (cv.w, cv.h), (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        c = P.rgb8(P.hexf(col))
        for _ in range(int(cv.W * 26)):
            x, y = cv.px(r.uniform(-cv.W / 2, cv.W / 2), height * r.random() ** 1.5 * 1.3)
            e = r.uniform(0.004, 0.013) * cv.ppu
            d.ellipse((x - e, y - e * 1.4, x + e, y + e), fill=c + (int(r.uniform(60, 130)),))
        U._composite(cv, lay)
    return f


def lay_top_fade(depth=0.5, amount=0.22, col="#9FB0AC", seed=5):
    """Sun and rain on the shoulders: the cloth paler towards the top."""
    def f(cv):
        n = P.value_noise(cv.h, cv.w, max(6, cv.ppu * 0.2), np.random.default_rng(seed))
        k = np.clip(1 - (cv.H - cv.sv) / depth, 0, 1) * (0.8 + 0.4 * n)
        tint(cv, k, col, amount)
    return f


def lay_edge_wear(col, width=0.05, amount=0.6, seed=9, bottom=True, edges=True):
    """Rubbed edges: the cloth's pale threads along the hem and the open edges, broken up by noise."""
    def f(cv):
        n = P.value_noise(cv.h, cv.w, max(4, cv.ppu * 0.06), np.random.default_rng(seed))
        k = np.zeros_like(cv.sv)
        if bottom:
            k = np.maximum(k, np.clip(1 - cv.sv / width, 0, 1))
        if edges and not cv.closed:
            k = np.maximum(k, np.clip(1 - cv.edge / width, 0, 1))
        tint(cv, np.clip(k * 1.4 + 0.5 * n * (k > 0) - 0.25, 0, 1), col, amount)
    return f


def lay_route(col, pts, icons, width=0.022, dash=0.065):
    """The road sewn on the cape: a running stitch winding through crosses, hills and a tower (su, sv in studs)."""
    def f(cv):
        c = P.rgb8(P.hexf(col))
        dk = P.rgb8(P.hexf(pal()["main_d"]) * 0.7)
        # a smooth curve through the points
        cur = []
        for i in range(len(pts) - 1):
            p0, p1, p2, p3 = pts[max(0, i - 1)], pts[i], pts[i + 1], pts[min(len(pts) - 1, i + 2)]
            for q in range(14):
                t = q / 14
                cur.append(tuple(0.5 * (2 * p1[k] + (p2[k] - p0[k]) * t + (2 * p0[k] - 5 * p1[k] + 4 * p2[k] - p3[k]) *
                                        t * t + (3 * p1[k] - p0[k] - 3 * p2[k] + p3[k]) * t ** 3) for k in (0, 1)))

        def draw_with(d, col_, off, wd):
            s, on = 0.0, True
            for a, b in zip(cur, cur[1:]):
                s += math.hypot(b[0] - a[0], b[1] - a[1])
                if s > dash * (1.0 if on else 0.62):
                    s, on = 0.0, not on
                if on:
                    x0, y0 = cv.px(*a)
                    x1, y1 = cv.px(*b)
                    d.line((x0 + off, y0 + off, x1 + off, y1 + off), fill=col_, width=wd)
            for kind, su, sv, r in icons:
                x, y = cv.px(su, sv)
                x, y, R = x + off, y + off, r * cv.ppu
                if kind == "x":
                    d.line((x - R, y - R, x + R, y + R), fill=col_, width=wd)
                    d.line((x - R, y + R, x + R, y - R), fill=col_, width=wd)
                elif kind == "hill":
                    d.line([(x - R * 1.5, y + R), (x - R * 0.5, y - R), (x + R * 0.3, y + R * 0.4), (x + R * 0.8, y - R * 0.3),
                            (x + R * 1.6, y + R)], fill=col_, width=wd, joint="curve")
                elif kind == "tower":
                    d.line([(x - R * 0.6, y + R), (x - R * 0.6, y - R * 0.5), (x, y - R * 1.3), (x + R * 0.6, y - R * 0.5),
                            (x + R * 0.6, y + R), (x - R * 0.6, y + R)], fill=col_, width=wd)
                    d.line((x, y + R, x, y + R * 0.3), fill=col_, width=wd)
                elif kind == "rose":
                    d.ellipse((x - R * 0.72, y - R * 0.72, x + R * 0.72, y + R * 0.72), outline=col_, width=wd)
                    d.polygon(P.star_pts(x, y, R * 1.15, 4, 0.24, -90), fill=col_)
                    d.polygon(P.star_pts(x, y, R * 0.66, 4, 0.30, -45), fill=col_)
        w = max(2, int(width * cv.ppu))
        cv.overlay(lambda d: draw_with(d, dk, max(1, w // 2), w), relief=0.0)
        cv.overlay(lambda d: draw_with(d, c, 0, w), relief=0.8)
    return f


def lay_turnback(side, w, h, col, line):
    """A coat tail's lower back corner folded out and buttoned: a triangle of the lining with a shadow under it.
    side +1: the corner at the piece's su max."""
    def f(cv):
        def pts(k):
            out = []
            for su, sv in ((0.0, 0.0), (0.0, h * k), (w * k, 0.0)):
                hh = cv.half_at(max(0.0, sv))
                out.append(cv.px(side * (hh - su), sv))
            return out
        o = max(2, int(0.02 * cv.ppu))

        def shadow(d):
            d.polygon([(x - side * o * 0.5, y) for x, y in pts(1.02)], fill=P.rgb8(P.hexf(pal()["main_d"])) + (150,))
        cv.overlay(shadow, relief=0.0)

        def draw(d):
            q = pts(1.0)
            d.polygon(q, fill=P.rgb8(P.hexf(col)))
            d.line((q[1], q[2]), fill=P.rgb8(P.hexf(line)), width=max(2, int(0.014 * cv.ppu)))
            x = (q[1][0] + q[2][0]) / 2 * 0.86 + q[0][0] * 0.14
            y = (q[1][1] + q[2][1]) / 2 * 0.86 + q[0][1] * 0.14
            r = 0.032 * cv.ppu
            d.ellipse((x - r, y - r, x + r, y + r), fill=P.rgb8(P.hexf(BRASS_D) * 0.6))
            d.ellipse((x - r * .8, y - r * .8, x + r * .8, y + r * .8), fill=P.rgb8(P.hexf(BRASS_L)))
        cv.overlay(draw, relief=0.5)
    return f


def lay_felt_brim(back=True, seed=3):
    """The brim's top: a sweat-dark ring at the crown, radial creases, a rubbed pale edge with a sewn binding, stains,
    the torn place sewn with coarse stitches and a patch."""
    pl = pal()

    def f(cv):
        rng = np.random.default_rng(seed)
        v = cv.V
        n = P.value_noise(cv.h, cv.w, max(6, cv.ppu * 0.22), rng)
        n2 = P.value_noise(cv.h, cv.w, max(3, cv.ppu * 0.05), rng)
        cv.mul(1 + 0.12 * n + 0.05 * n2)
        tint(cv, np.clip((v - 0.62) / 0.38, 0, 1) ** 1.4, pl["hat_d"], 0.62)
        tint(cv, np.clip(1 - v / 0.55 + 0.35 * n, 0, 1), pl["hat_l"], 0.42)
        if straw():  # plaited rings with a slanted weave
            ring = np.sin(2 * math.pi * cv.sv / 0.075)
            plait = np.sin(2 * math.pi * (cv.su / 0.05 + np.floor(cv.sv / 0.075) * 0.5))
            cv.mul(1 - 0.17 * (ring < -0.55) + 0.09 * plait)
            cv.hgt += (0.3 * ring).astype(np.float32)
        r = random.Random(seed)
        lay = Image.new("RGBA", (cv.w, cv.h), (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        dk = P.rgb8(P.hexf(pl["hat_d"]) * 0.7)
        for _ in range(15 if back else 9):  # radial creases, dark with a lit side
            su = r.uniform(-0.94, 0.94) * cv.W / 2
            a, b = r.uniform(0.0, 0.25) * cv.H, r.uniform(0.5, 0.95) * cv.H
            x0, y0 = cv.px(su, a)
            x1, y1 = cv.px(su * 0.97 + r.uniform(-0.05, 0.05), b)
            wd = max(1, int(r.uniform(0.006, 0.016) * cv.ppu))
            d.line((x0, y0, x1, y1), fill=dk + (150,), width=wd)
            d.line((x0 + wd, y0, x1 + wd, y1), fill=(230, 205, 165, 80), width=max(1, wd // 2))
        for _ in range(5):  # rain stains: pale tide lines
            x, y = cv.px(r.uniform(-0.9, 0.9) * cv.W / 2, r.uniform(0.15, 0.7) * cv.H)
            R = r.uniform(0.06, 0.14) * cv.ppu
            d.ellipse((x - R * 1.5, y - R, x + R * 1.5, y + R), outline=(225, 205, 170, 70), width=max(1, int(0.008 * cv.ppu)))
        U._composite(cv, lay)
        if not straw():
            U.lay_band("bottom", 0.035, pl["hat_d"], pl["hat_l"], motif="dots", motif_col=pl["hat_l"], spacing=0.055,
                       motif_size=0.18, lines=1)(cv)
        lay_edge_wear(pl["hat_l"], 0.06, 0.75, seed + 1, edges=False)(cv)
    return f


def lay_sutures(su, sv0, sv1, col, n=6, w=0.055):
    """A tear sewn up with coarse uneven stitches running along sv."""
    def f(cv):
        r = random.Random(int(su * 100) + 7)

        def draw(d):
            d.line((*cv.px(su, sv0), *cv.px(su + 0.01, sv1)), fill=(34, 22, 14), width=max(2, int(0.016 * cv.ppu)))
            for k in range(n):
                sv = lerp(sv0, sv1, (k + 0.5) / n)
                a = cv.px(su - w * r.uniform(0.7, 1.2), sv + r.uniform(-0.015, 0.015))
                b = cv.px(su + w * r.uniform(0.7, 1.2), sv + r.uniform(-0.015, 0.015))
                d.line((*a, *b), fill=P.rgb8(P.hexf(col)), width=max(2, int(0.017 * cv.ppu)))
        cv.overlay(draw, relief=0.8)
    return f


def lay_knit(period=0.055, amount=0.16, uneven=0.0, seed=71):
    """A knitted rib: V stitches; `uneven`: hand-knitted, the stitches drift, swell and go slack in places."""
    def f(cv):
        rng = np.random.default_rng(seed)
        a = P.value_noise(cv.h, cv.w, max(6, cv.ppu * 0.22), rng) * uneven
        b = P.value_noise(cv.h, cv.w, max(6, cv.ppu * 0.13), rng) * uneven
        ph = (cv.su + 0.9 * period * a) / period
        fr = np.abs((ph - np.floor(ph)) - 0.5) * 2
        s = np.sin(2 * math.pi * ((cv.sv + 1.3 * period * b) / (period * 0.8) + fr * 0.8))
        k = np.clip(1 + 0.9 * a, 0.25, 1.6)
        cv.mul(1 + amount * k * (0.6 * s + 0.7 * (fr - 0.5)))
        cv.hgt += (0.25 * s * k).astype(np.float32)
    return f


def lay_wrap_folds(folds, col, seed=73):
    """Folds running along the wrap: soft wandering shadows (centre in U, depth), each with a lit lip."""
    def f(cv):
        r = random.Random(seed)
        for c, dep in folds:
            p, q = r.uniform(0, 6), r.uniform(0, 6)
            mid = c + 0.045 * np.sin(cv.V * 7 + p) + 0.025 * np.sin(cv.V * 17 + q)
            fade = np.clip(0.65 + 0.5 * np.sin(cv.V * 11 + q), 0.15, 1)
            x = cv.U - mid
            tint(cv, np.exp(-(x / 0.030) ** 2) * fade, col, dep)
            cv.mul(1 + 0.13 * np.exp(-((x - 0.065) / 0.035) ** 2) * fade)
            cv.hgt -= (0.9 * np.exp(-(x / 0.030) ** 2) * fade).astype(np.float32)
    return f


def lay_bars(items, along="v"):
    """Stripes at fractions (centre, width, colour)."""
    def f(cv):
        q = cv.V if along == "v" else cv.U
        g = cv.img.mean(axis=2, keepdims=True) / max(1e-3, float(cv.img.mean()))
        for c, w, col in items:
            m = (np.abs(q - c) < w / 2)[..., None]
            cv.img = np.where(m, P.hexf(col)[None, None, :] * (0.6 + 0.4 * g), cv.img)
    return f


def lay_spiral(col, turns=4):
    def f(cv):
        def fn(d, x, y, r):
            pts = []
            for k in range(90):
                t = k / 89
                a = t * turns * 2 * math.pi
                pts.append((x + math.cos(a) * r * 1.05 * t, y + math.sin(a) * r * 1.05 * t))
            d.line(pts, fill=P.rgb8(P.hexf(col)), width=max(2, int(r * 0.09)))
        U.cells(fn)(cv)
    return f


def lay_rose(col, dark, ring=True, needle=None):
    """A compass face: a ring, ticks, a four-point rose."""
    def fn(d, x, y, r):
        c, dk = P.rgb8(P.hexf(col)), P.rgb8(P.hexf(dark))
        if ring:
            d.ellipse((x - r * 0.95, y - r * 0.95, x + r * 0.95, y + r * 0.95), fill=dk, outline=c, width=max(2, int(r * 0.12)))
        d.polygon(P.star_pts(x, y, r * 0.8, 4, 0.25, -90), fill=c)
        d.polygon(P.star_pts(x, y, r * 0.5, 4, 0.30, -45), fill=c)
        if needle:
            d.polygon([(x, y - r * 0.7), (x + r * 0.13, y), (x - r * 0.13, y)], fill=P.rgb8(P.hexf(needle)))
    return U.cells(fn)


def lay_enamel(ground, col):
    def fn(d, x, y, r):
        d.ellipse((x - r * 0.9, y - r * 0.9, x + r * 0.9, y + r * 0.9), fill=P.rgb8(P.hexf(ground)),
                  outline=P.rgb8(P.hexf(BRASS_L)), width=max(2, int(r * 0.16)))
        c = P.rgb8(P.hexf(col))
        d.line([(x - r * 0.6, y + r * 0.35), (x - r * 0.2, y - r * 0.35), (x + r * 0.1, y + r * 0.1),
                (x + r * 0.3, y - r * 0.15), (x + r * 0.62, y + r * 0.35)], fill=c, width=max(2, int(r * 0.17)))
    return U.cells(fn)


def lay_shell(ground, col, line):
    """The pilgrim badge: a pale scallop shell on dull enamel, a dotted rim."""
    def fn(d, x, y, r):
        g, c, ln = (P.rgb8(P.hexf(q)) for q in (ground, col, line))
        d.ellipse((x - r * 0.97, y - r * 0.97, x + r * 0.97, y + r * 0.97), fill=g)
        base = (x, y + r * 0.62)
        fan = []
        for k in range(7):  # the ribs' round ends make the scalloped edge
            a = math.radians(-90 + (k - 3) * 22)
            ex, ey = base[0] + math.cos(a) * r * 1.08, base[1] + math.sin(a) * r * 1.08
            fan.append((ex, ey))
            q = r * 0.20
            d.ellipse((ex - q, ey - q, ex + q, ey + q), fill=c)
        d.polygon([base] + fan, fill=c)
        d.rectangle((x - r * 0.26, y + r * 0.46, x + r * 0.26, y + r * 0.68), fill=c)
        for k in range(6):
            a = math.radians(-90 + (k - 2.5) * 22)
            d.line((base[0], base[1] - r * 0.08, base[0] + math.cos(a) * r * 1.12, base[1] + math.sin(a) * r * 1.12), fill=ln,
                   width=max(1, int(r * 0.07)))
    return U.cells(fn)


def lay_leaf(col):
    def fn(d, x, y, r):
        c = P.rgb8(P.hexf(col))
        pts = [(x + s * r * 0.42 * math.sin(math.pi * k / 8), y - r * 0.66 + r * 1.15 * k / 8)
               for s, ks in ((1, range(9)), (-1, range(8, -1, -1))) for k in ks]
        d.polygon(pts, fill=c)
        d.line((x, y - r * 0.45, x, y + r * 0.78), fill=P.rgb8(P.hexf(TIN)), width=max(1, int(r * 0.09)))
        d.line((x, y + r * 0.45, x, y + r * 0.78), fill=c, width=max(1, int(r * 0.12)))
    return U.cells(fn)


def lay_coin():
    def fn(d, x, y, r):
        d.ellipse((x - r * 0.8, y - r * 0.8, x + r * 0.8, y + r * 0.8), outline=P.rgb8(P.hexf(BRASS_D) * 0.6),
                  width=max(2, int(r * 0.12)))
        d.rectangle((x - r * 0.24, y - r * 0.24, x + r * 0.24, y + r * 0.24), fill=(30, 22, 16))
    return U.cells(fn)


def lay_vane(cols, seed=1):
    """A barred feather: dark bars of uneven width slanting to the rachis, a dark tip."""
    def f(cv):
        r = random.Random(seed)
        q = cv.V + 0.10 * np.abs(cv.U - 0.5) * 2
        e = 0.0
        k = 0
        while e < 1.25:
            w = r.uniform(0.05, 0.10)
            m = ((q >= e) & (q < e + w))[..., None]
            cv.img = np.where(m, P.hexf(cols[k % len(cols)])[None, None, :], cv.img)
            e += w
            k += 1
        barb = np.sin((cv.sv + np.abs(cv.su) * 1.3) * 2 * math.pi / 0.03)
        cv.mul(1 + 0.09 * barb)
        tint(cv, np.clip((cv.V - 0.86) / 0.1, 0, 1), "#2C211A", 0.8)
        tint(cv, np.exp(-((cv.U - 0.5) / 0.05) ** 2), LINEN_L, 0.85)
    return f


# ---------------------------------------------------------------------------------------------------------------
# styles


def styles(variant):
    pl = pal()
    M, MD, ML = pl["main"], pl["main_d"], pl["main_l"]
    A, AD, AL = pl["acc"], pl["acc_d"], pl["acc_l"]
    cap = U.lay_highlight_cap(0.90)
    st = {k: v for k, v in U.styles("v2").items() if k.startswith(("shirt", "trousers", "boot", "lace", "chainlinks",
                                                                     "note2"))}
    st["shirt_sleeve"] = dict(st["shirt_sleeve"], layers=[
        U.lay_linen_folds(0.12, 0.08), U.lay_creases(6, 0.6, 21, 0.10),
        U.lay_band("bottom", 0.06, U.PARCH_D, LEATHER_L, motif="dots", motif_col=LEATHER, spacing=0.09, offset=0.02,
                   motif_size=0.28), cap])
    for k in ("boot", "boot_shaft"):
        st[k] = dict(st[k], layers=st[k]["layers"] + [lay_road_dust(0.55, 0.55, 81)])
    st["brass"] = dict(kind="brass", col=BRASS, patina=0.20)
    st["brass_plain"] = dict(kind="brass", col=BRASS_L, patina=0.10, density=1.4)
    st["tin"] = dict(kind="silver", col=TIN, tarnish=0.35, density=1.2)
    st["belt"] = dict(kind="leather", col=LEATHER_L, layers=[U.lay_scuffs(0.12, 69)])
    st["strap"] = dict(kind="leather", col=LEATHER, layers=[U.lay_scuffs(0.12, 71)])
    st["strap_wide"] = dict(kind="leather", col=LEATHER_L, layers=[U.lay_scuffs(0.12, 73),
                                                                   U.lay_sewn_seams((-0.7, 0.7), 0.7, 1.15)])
    st["strap_sling"] = dict(col="#6E4C32", weave=0.0, slub=0.0, mottle=0.12, fold_amount=0, relief=0.4)  # narrow: no scuffs or seams
    st["vest"] = dict(col="#6E4C32", weave=0.0, slub=0.0, mottle=0.12, fold_amount=0, relief=0.5, density=0.8, layers=[
        U.lay_scuffs(0.16, 75), U.lay_creases(6, 0.4, 35, 0.14), U.lay_sewn_seams((-0.5, 0.5), 0.7, 1.15),
        U.lay_band("edges", 0.045, LEATHER, AL, motif="dots", motif_col=AL, spacing=0.05, motif_size=0.2, lines=1),
        U.lay_buttons_edge(BRASS, (0.22, 0.34, 0.46, 0.57), side=-1), cap])
    st["vest_skirt"] = dict(st["vest"], layers=[
        U.lay_scuffs(0.16, 77), U.lay_creases(8, 0.5, 37, 0.14), U.lay_sewn_seams((-0.55, 0.55), 0.7, 1.15),
        U.lay_band("bottom", 0.05, LEATHER, AL, motif="dots", motif_col=AL, spacing=0.05, motif_size=0.2, lines=1),
        U.lay_band("edges", 0.045, LEATHER, AL, motif="dots", motif_col=AL, spacing=0.05, motif_size=0.2, lines=1), cap])
    wear = U.lay_ash_dust(0.16, 11, 0.4, ML)
    facing = U.lay_band("edges", 0.07, A, AL, motif="dots", motif_col=AD, spacing=0.08, motif_size=0.20, lines=1)
    st["coat_torso"] = dict(col=M, weave=0.04, slub=0.05, mottle=0.09, fold_amount=0, relief=0.5, layers=[
        U.lay_linen_folds(0.36, 0.08), wear, U.lay_sewn_seams((-0.45, 0.0, 0.45), 0.72, 1.14),
        U.lay_side_fold((-0.45, 0.45), top_frac=0.24), U.lay_creases(7, 0.35, 35, 0.16), facing,
        U.lay_band_shadows([], edges=0.075), cap])
    st["coat_lining"] = dict(col=AD, weave=0.02, slub=0.0, mottle=0.07, fold_amount=0, density=0.3, edge_light=0.0)
    for side, s in (("Left", 1), ("Right", -1)):
        # su grows from the front edge to the vent on the left tail (max = the vent), the other way on the right
        patches = ([U.lay_patch(0.42, 0.62, 0.30, 0.27, "#8A6A45", 41, 9.0, LINEN_L)] if s > 0 else
                   [U.lay_patch(0.05, 0.50, 0.23, 0.26, scale_hex(AD, 0.92), 43, -8.0, LINEN_L)])
        st["coat_tail_" + side] = dict(
            col=M, weave=0.04, slub=0.05, mottle=0.09, fold_amount=0.26, relief=0.5, ridge=0.7, layers=[
                U.lay_linen_folds(0.40, 0.08), wear, U.lay_gores(scale_hex(M, 0.82), (-0.30, 0.34), 0.11),
                U.lay_sewn_seams((-0.30, 0.34), 0.72, 1.14), U.lay_creases(9, 0.5, 39 + s, 0.18)] + patches + [
                U.lay_band("bottom", 0.018, AD, AD, motif="dots", motif_col=AD, lines=0, spacing=1, offset=0.13),
                facing, U.lay_band_shadows([], edges=0.075), lay_road_dust(1.15, 0.80, 45 + s),
                lay_turnback(s, 0.40, 0.62, A, AD), lay_edge_wear("#B7AC94", 0.035, 0.55, 47), U.lay_frayed(49 + s, 0.05),
                cap])
    st["tail_lining"] = dict(col=A, weave=0.03, slub=0.03, mottle=0.08, fold_amount=0.25, density=0.45, edge_light=0.0,
                             layers=[lay_bars([(q / 9, 0.018, AD) for q in range(1, 9)], "u"), lay_road_dust(0.6, 0.45, 51)])
    st["cape_lining"] = dict(col=A, weave=0.03, slub=0.03, mottle=0.08, fold_amount=0.2, density=0.45, edge_light=0.0)
    st["sleeve"] = dict(col=M, weave=0.04, slub=0.05, mottle=0.09, fold_amount=0.36, relief=0.5, ridge=0.5, layers=[
        U.lay_linen_folds(0.26, 0.08), wear, U.lay_sewn_seams((0.0,), 0.74, 1.12), U.lay_creases(6, 0.4, 49, 0.14),
        U.lay_patch(0.0, 0.58, 0.20, 0.24, "#8A6A45", 53, 5.0, LINEN_L), cap])
    st["cuff"] = dict(col=MD, weave=0.04, slub=0.04, mottle=0.09, fold_amount=0, relief=0.5, density=1.1, layers=[
        U.lay_ash_dust(0.14, 52, 0.2, ML),
        U.lay_band("top", 0.030, A, A, motif="dots", motif_col=A, lines=0, spacing=1),
        U.lay_band("bottom", 0.020, AD, AD, motif="dots", motif_col=AD, lines=0, spacing=1),
        cuff_buttons(), cap])
    st["pocket"] = dict(col=scale_hex(M, 0.94), weave=0.04, slub=0.04, mottle=0.09, fold_amount=0, layers=[wear])
    st["cuff_flat"] = dict(col=MD, weave=0.04, slub=0.04, mottle=0.09, fold_amount=0, layers=[
        U.cells(lambda d, x, y, q: d.rectangle((x - q * 1.05, y - q * 0.42, x + q * 1.05, y + q * 0.42),
                                               outline=P.rgb8(P.hexf(AL)), width=max(1, int(q * 0.05))))])
    route = [(-1.75, 0.34), (-1.25, 0.22), (-0.85, 0.42), (-0.45, 0.26), (-0.12, 0.44), (0.30, 0.24), (0.72, 0.40),
             (1.15, 0.24), (1.7, 0.36)]
    icons = [("x", -1.32, 0.40, 0.05), ("hill", -0.98, 0.22, 0.095), ("rose", -0.52, 0.62, 0.17),
             ("tower", 0.66, 0.60, 0.115), ("hill", 1.18, 0.46, 0.10), ("x", 0.86, 0.22, 0.05)]
    cape_layers = [U.lay_linen_folds(0.32, 0.08), wear, U.lay_creases(10, 0.55, 57, 0.15),
                   U.lay_sewn_seams((-0.55, 0.55), 0.76, 1.12)]
    trim = [U.lay_band("bottom", 0.055, A, AL, motif="dots", motif_col=AD, spacing=0.09, motif_size=0.20, lines=1),
            U.lay_band("edges", 0.05, A, AL, motif="dots", motif_col=AD, spacing=0.09, motif_size=0.20, lines=1),
            U.lay_band_shadows([(0.0, 0.055)], edges=0.05), lay_edge_wear("#B7AC94", 0.03, 0.5, 58)]
    st["cape"] = dict(col=scale_hex(M, 1.10, 0.05), weave=0.04, slub=0.05, mottle=0.09, fold_amount=0.36, relief=0.5,
                      ridge=0.5, density=1.15, layers=cape_layers + ([] if straw() else [lay_route(AL, route, icons)]) + [
                          lay_top_fade(0.45, 0.20), lay_road_dust(0.30, 0.40, 59)] + trim + [cap])
    st["cape2"] = dict(st["cape"], layers=cape_layers + [lay_top_fade(0.4, 0.2)] + trim + [cap])
    scarf_l = [lay_knit(0.055, 0.12, 0.9), lay_wrap_folds(((0.30, 0.45), (0.68, 0.35)), scale_hex(AD, 0.72), 75)]
    st["scarf_loop"] = dict(col=A, weave=0, slub=0.03, mottle=0.10, fold_amount=0, relief=0.5, density=2.0, layers=[
        lay_knit(0.05, 0.10, 1.0, 77), lay_wrap_folds(((0.06, 0.55), (0.22, 0.45), (0.82, 0.6), (0.94, 0.4)), scale_hex(AD, 0.62)), U.lay_ash_dust(0.12, 61, 0.2, AL), cap])
    st["scarf_knot"] = dict(col=A, weave=0, slub=0.03, mottle=0.10, fold_amount=0, relief=0.5, density=1.4, layers=[
        lay_knit(0.05, 0.12, 0.9, 79)])
    st["scarf_tail"] = dict(col=A, weave=0, slub=0.03, mottle=0.10, fold_amount=0, relief=0.5, density=1.1, layers=scarf_l + [
        lay_bars([(0.10, 0.045, LINEN), (0.17, 0.030, RUST_D if not straw() else LEATHER_D), (0.23, 0.030, LINEN)]),
        lay_road_dust(0.25, 0.25, 63), U.lay_frayed(65, 0.07), cap])
    BL, BLD = ("#8A4030", "#5E2A20") if not straw() else ("#5D6B52", "#3E4A38")
    st["roll"] = dict(col=BL, weave=0.05, slub=0.05, mottle=0.10, fold_amount=0, relief=0.4, density=1.0, layers=[
        U.lay_ash_dust(0.14, 67, 0.4, "#B07A62"),
        lay_bars([(0.10, 0.030, LINEN), (0.145, 0.018, LINEN), (0.86, 0.018, LINEN), (0.90, 0.030, LINEN),
                  (0.5, 0.05, BLD), (0.455, 0.012, LINEN), (0.545, 0.012, LINEN)]),
        lay_bars([(0.62, 0.022, BLD)], "u"), cap])
    st["roll_end"] = dict(col=BL, weave=0.03, slub=0.03, mottle=0.08, fold_amount=0, layers=[lay_spiral(BLD)])
    st["tube_map"] = dict(col="#86613E", weave=0, slub=0, mottle=0.12, fold_amount=0, relief=0.5, density=1.2, layers=[
        U.lay_scuffs(0.18, 89), lay_bars([(0.14, 0.03, LEATHER_D), (0.55, 0.04, LEATHER_D), (0.92, 0.03, LEATHER_D)]),
        U.lay_sewn_seams((0.0,), 0.6, 1.2)])
    st["map_roll"] = dict(col="#C6B184", weave=0, slub=0.02, mottle=0.08, fold_amount=0, density=1.2, edge_light=0.0, layers=[
        U.lay_scroll(91, 0.5, RUST, 0.5)])
    st["satchel"] = dict(kind="leather", col=LEATHER_L, density=0.9, layers=[U.lay_scuffs(0.18, 75)])
    st["satchel_flap"] = dict(kind="leather", col="#7C5636", density=1.0, layers=[
        U.lay_scuffs(0.20, 77), U.cells(lambda d, x, y, r: d.rounded_rectangle(
            (x - r * 1.05, y - r * 0.62, x + r * 1.05, y + r * 0.62), radius=r * 0.15, outline=(190, 150, 104),
            width=max(1, int(r * 0.03)))), lay_road_dust(0.3, 0.2, 79)])
    # the hat
    H, HD, HL = pl["hat"], pl["hat_d"], pl["hat_l"]
    fb = dict(col=H, weave=0.0, slub=0.03, mottle=0.10, fold_amount=0, relief=0.5, edge_light=0.0)
    st["brim_back"] = dict(fb, density=1.35, layers=[lay_felt_brim(True, 103)] + ([
        lay_sutures(1.19, 0.0, 0.34, LINEN_L, 5)] if straw() else [
        U.lay_patch(-0.98, 0.29, 0.44, 0.26, "#4E6A6A", 105, -7.0, LINEN_L),
        lay_sutures(0.62, 0.0, 0.34, LINEN_L, 5)]) + [cap])
    st["brim_front"] = dict(fb, density=1.1, layers=[lay_felt_brim(False, 107), cap])
    st["brim_under"] = dict(col=scale_hex(HD, 1.15), weave=0, slub=0.03, mottle=0.12, fold_amount=0, density=0.42,
                            edge_light=0.0, layers=[lay_edge_wear(HL, 0.05, 0.5, 109, edges=False)])
    st["crown"] = dict(fb, density=1.1, layers=[
        U.lay_ash_dust(0.30, 111, 0.4, HL), crown_paint(), cap])
    st["hat_band"] = dict(col=RIBBON, weave=0.05, slub=0.06, mottle=0.10, fold_amount=0, relief=0.5,
                          density=1.2, layers=[lay_bars([(0.30, 0.05, RIBBON_D), (0.62, 0.05, RIBBON_D)]),
                                               U.lay_ash_dust(0.14, 113, 0.3, "#B98A76"), cap])
    st["band_tail"] = dict(col=RIBBON, weave=0.05, slub=0.06, mottle=0.10, fold_amount=0, density=1.2, layers=[
        lay_bars([(0.12, 0.05, RIBBON_D), (0.2, 0.03, LINEN)]), U.lay_frayed(115, 0.05), cap])
    st["badge_tin"] = dict(kind="silver", col=TIN, tarnish=0.45, density=1.8, engrave=lay_leaf("#3E444A"))
    st["enamel"] = dict(kind="brass", col=BRASS, patina=0.1, density=2.0, engrave=lay_enamel("#2F5E70", LINEN_L))
    st["coin"] = dict(kind="brass", col=BRASS_L, patina=0.15, density=2.0, engrave=lay_coin())
    st["compass"] = dict(kind="brass", col=BRASS, patina=0.1, density=2.2, engrave=lay_rose(LINEN_L, "#24343A", True, RUST))
    st["brooch_disc"] = dict(kind="brass", col=BRASS, patina=0.2, density=2.2, engrave=lay_shell("#33525A", LINEN_L, "#8E7F62"))
    st["feather"] = dict(col="#8A6644", weave=0, slub=0, mottle=0.05, fold_amount=0, density=1.5, layers=[
        lay_vane(("#A9835A", "#4A3322", "#C49E6C", "#5B3A26"), 117)])
    st["feather_b"] = dict(col=RUST, weave=0, slub=0, mottle=0.05, fold_amount=0, density=1.3, layers=[
        lay_vane((RUST, "#7A3022", "#B85A3C", "#5B261C"), 119)])
    st["sprig"] = dict(col="#6B6B43", weave=0, slub=0, mottle=0.08, fold_amount=0)
    st["bud"] = dict(col="#B9A6C8" if not straw() else "#7F9CB0", weave=0, slub=0, mottle=0.10, fold_amount=0)
    for v in st.values():
        v.setdefault("layers", [])
    return st


def cuff_buttons():
    def f(cv):
        def draw(d):
            for fr in (-0.12, 0.0, 0.12):
                x, y = cv.px(fr * cv.W, cv.H * 0.55)
                r = 0.030 * cv.ppu
                d.ellipse((x - r, y - r, x + r, y + r), fill=P.rgb8(P.hexf(BRASS_D) * 0.5))
                d.ellipse((x - r * .8, y - r * .8, x + r * .8, y + r * .8), fill=P.rgb8(P.hexf(BRASS_L)))
        cv.overlay(draw, relief=0.6)
    return f


def crown_paint():
    pl = pal()

    def f(cv):
        tint(cv, np.clip(1 - (cv.V - 0.16) / 0.30, 0, 1), pl["hat_d"], 0.6)  # the sweat band over the ribbon
        n = P.value_noise(cv.h, cv.w, max(5, cv.ppu * 0.12), np.random.default_rng(121))
        tint(cv, np.exp(-((cv.V - 0.60) / 0.09) ** 2) * (0.7 + 0.5 * n), pl["hat_l"], 0.6)  # the rubbed ridge
        tint(cv, np.clip((cv.V - 0.78) / 0.22, 0, 1), pl["hat_d"], 0.45)  # the crease's bottom
        if straw():
            ring = np.sin(2 * math.pi * cv.sv / 0.075)
            cv.mul(1 - 0.16 * (ring < -0.55) + 0.08 * np.sin(2 * math.pi * cv.su / 0.05 + np.floor(cv.sv / 0.075) * math.pi))
    return f


# ---------------------------------------------------------------------------------------------------------------
# outfit


def outfit(body, peek=False):
    K.CFG["glow"] = []
    base = U.shirt()
    for p in base:  # the shirt sleeve is slim inside the coat's (its puff came through at the cuff)
        if p.name.startswith("shirt_sleeve_"):
            for row in p.rows:
                c = sum(row, Vector()) / len(row)
                if c.z > 0.09:
                    k = min(1.0, 0.203 / max(abs(q.x - c.x) for q in row))
                    for q in row:
                        q.x, q.y = c.x + (q.x - c.x) * k, c.y + (q.y - c.y) * min(k, 0.92)
            p.measure()
    vs = vest()
    ct = coat()
    cp = cape()
    al = {p.name: p for p in base + vs + ct}

    def fit(name, parts, out_dir, reach, tol):
        if peek:
            return
        p = al[name]
        fr = K.pose_frames(body, parts)
        print(f"  {name}: points moved", K.push_out_body(p.rows, fr, p.weights, out_dir, reach=reach, tol=tol))
        p.measure()
    legs = ("LeftUpperLeg", "RightUpperLeg", "LeftLowerLeg", "RightLowerLeg")
    for sd, sx in (("Left", 1.0), ("Right", -1.0)):
        fit("sleeve_" + sd, ("UpperTorso", sd + "UpperArm"), Vector((sx, 0, 0)), 0.2, 0.008)
        fit("shirt_sleeve_" + sd, (sd + "UpperArm", sd + "LowerArm", sd + "Hand"),
            lambda q, sx=sx: Vector((q.x - sx * 0.96, q.y + 0.01, 0)).normalized(), 0.08, 0.01)
        fit("trousers_" + sd, ("LowerTorso", sd + "UpperLeg", sd + "LowerLeg"),
            lambda q, sx=sx: Vector((q.x - sx * 0.34, q.y, 0)).normalized(), 0.12, 0.01)
        fit("coat_tail_" + sd, ("LowerTorso",) + legs + (sd + "Hand", sd + "LowerArm"),
            lambda q: Vector((q.x, q.y, 0)).normalized(), 0.16, 0.036)
    for nm in ("shirt_torso", "vest_torso", "coat_torso"):
        fit(nm, ("UpperTorso", "LeftUpperArm", "RightUpperArm"), lambda q: Vector((-math.copysign(1, q.x), 0, 0)),
            0.16, 0.01)
    fit("vest_skirt", ("LowerTorso",) + legs, lambda q: Vector((q.x, q.y, 0)).normalized(), 0.2, 0.01)
    trunk = [p for p in vs + ct if p.name in ("vest_torso", "coat_torso", "vest_skirt")] + [
        p for p in ct if p.name.startswith("coat_tail")]
    bt = U.boots()
    for p in bt:
        p.layer = "L7_Buty"
    bags = luggage(trunk, cp, [p for p in ct if p.name.startswith("sleeve_")])  # first: the tube dents the cape
    return base + vs + ct + cp + scarf(cp) + bags + hat() + bt


TITLES = {
    "v1a": "Wedrowiec v1a - filcowy kapelusz z podpietym i zalamanym rondem, plaszcz morski, ochra",
    "v1b": "Wedrowiec v1b - slomkowy kapelusz z postrzepionym rondem, dwupietrowa peleryna, plaszcz lupkowy, rdza",
}
TITLES["v4"] = TITLES["v2"] = TITLES["v3"] = "Wedrowiec {} - kapelusz z podpietym, zalamanym i zszytym rondem, plaszcz morski, wyszyty szlak"
LAYER_NAMES = {"L1_Spodnia": "koszula lniana, bufiaste rekawy, welniane spodnie",
               "L2_Kamizelka": "skorzana kamizelka z guzikami, pas z klamra, sakiewka, kompas na lancuszku",
               "L3_Plaszcz": "dlugi plaszcz: rekawy z wywinietym mankietem, dwie poly, rozciecie z tylu, wywiniete rogi",
               "L4_Peleryna": "krotka pelerynka z wyszytym szlakiem, dziergany szal z 2 koncami na plecach",
               "L5_Bagaz": "zwiniety koc na paskach, skosna tuba na mapy na pasie, zwinieta mapa, torba z kubkiem",
               "L6_Kapelusz": "kapelusz (sztywna ozdoba glowy, wagi Head)",
               "L7_Buty": "sznurowane buty z wywinieciem"}


def paint(pcs, density, peek=False):
    """(albedo, height, dye mask): the mask comes from painting twice with two greys as the main colour: where only
    the main colour moved, the pixel is dyed (0..1, soft at stitches and dust)."""
    global main_override
    sty = styles(VARIANT)
    albedo, height = K.paint_atlas(pcs, sty, density)
    if peek:
        return albedo, height, np.zeros(albedo.shape[:2])
    res = []
    for c in ("#5A5A5A", "#8E8E8E"):
        main_override = c
        K.CFG["bg"] = "#808080"
        res.append(K.paint_atlas(pcs, styles(VARIANT), density)[0])
    main_override = None
    a, b = (r.mean(axis=2) for r in res)
    mask = np.clip((b / np.maximum(a, 0.02) - 1.0) / (0x8E / 0x5A - 1.0), 0, 1)
    return albedo, height, mask


def dye(atlas, mask, col, base):
    """The atlas in another main colour: the dyed share of every pixel keeps its shade and takes the new hue."""
    k = P.hexf(col) / np.maximum(P.hexf(base), 0.02)
    m = mask[..., None]
    return np.clip(atlas * (1 - m) + atlas * k[None, None, :] * m, 0, 1)


def build_variant(variant, templates, out, quick=False, fast=False, no_render=False, peek=False):
    global VARIANT
    VARIANT = variant
    G.ROW_UNIFORM = True
    lclib.clear()
    body = cialo_b.build(templates)
    pcs = outfit(body, peek)
    K.SLOT_PROPS["silk"] = (0.6, 0.0, 0.0, 0.0)
    K.SLOT_PROPS["linen"] = (0.92, 0.0, 0.0, 0.0)
    sty = styles(variant)
    K.CFG.update({"bg": pal()["main_d"], "shadow_prefixes": ("chain_", "compass", "badge", "brooch", "pouch", "buckle"),
                  "shadow_rims": (), "receivers": ("L2_Kamizelka", "L3_Plaszcz", "L4_Peleryna", "L6_Kapelusz"),
                  "title_roblox": f"Wedrowiec {variant} - tylko mapy Roblox (kolor, normal, MR)"})
    for p in pcs:
        p.dens = sty[p.style].get("density", 1.0)
        if p.kind == "grid" and p.uvmode == "norm" and p.H > 4 * p.W:
            p.dens *= 0.4
    density = G.pack(pcs, ATLAS, mode="guillotine", pad=4, fill=0.05)
    print(f"[{variant}] pieces {len(pcs)}  texel density {density:.1f} px/stud")
    albedo, height, mask = paint(pcs, density, peek)
    mx = albedo.max(axis=2, keepdims=True)
    albedo = albedo * np.where(mx > 0.92, (0.92 + (mx - 0.92) * 0.3) / np.maximum(mx, 1e-4), 1.0)
    os.makedirs(out, exist_ok=True)

    def save(arr, name, mode="RGB"):
        path = os.path.join(out, name)
        Image.fromarray((np.clip(arr, 0, 1) * 255).astype(np.uint8), mode).save(path)
        return path
    save(mask, f"{variant}_maska.png", "L")
    atlas_img = K.to_image("wd_albedo", albedo)
    ao_img = bpy.data.images.new("wd_ao", ATLAS, ATLAS, alpha=False, float_buffer=False)
    ao_img.colorspace_settings.name = "Non-Color"
    layers = {}
    for p in pcs:
        layers.setdefault(p.layer, []).append(p)
    nrm_img = bpy.data.images.load(save(K.normal_map(height), f"{variant}_normal.png"))
    nrm_img.colorspace_settings.name = "Non-Color"
    em_img = bpy.data.images.new("wd_em", 8, 8, alpha=False)
    mr_img = bpy.data.images.new("wd_mr", K.PROP_SIZE, K.PROP_SIZE, alpha=False)
    mats = K.make_layer_materials(sorted(layers), atlas_img, mr_img, em_img, ao_img, nrm_img)
    objs, tris = [], {}
    for lname in sorted(layers):
        mats[lname].name = "Wedrowiec_" + lname
        ob, t = G.make_object(lname, layers[lname], ATLAS, K.SLOTS, [mats[lname]], body.arm)
        objs.append(ob)
        tris[lname] = t
    total = sum(tris.values())
    print(f"[{variant}] triangles {tris}  total {total}")
    mr, _ = K.property_maps(pcs, objs)
    mr2 = bpy.data.images.load(save(mr, f"{variant}_mr.png"))
    mr2.colorspace_settings.name = "Non-Color"
    clip = {} if peek else K.check_clipping(body, objs)
    K.bake_ao(objs, ao_img, 2 if peek else 12 if fast or quick else 32)
    ao = K.read_image(ao_img)[..., 0]
    aoa = np.where(ao < 0.999, ao, 1.0)
    shade = 0.45 + 0.55 * np.clip(aoa, 0, 1) ** 0.9
    sb = np.clip(K.blur(aoa, 2.0), 0, 1)
    for p in pcs:  # cloth and linings: a soft AO (a full one reads as grey dirt)
        for rect, floor, on in ((p.rect, 0.74, p.slot == "linen"), (p.rect_in, 0.74, bool(p.double))):
            if rect is None or not on:
                continue
            x, y, w, h = [int(v) for v in rect]
            sl = (slice(max(0, y - 4), y + h + 4), slice(max(0, x - 4), x + w + 4))
            shade[sl] = floor + (1 - floor) * sb[sl] ** 0.8
    final = albedo * shade[..., None] * (1 - K.contact_shadows(pcs, objs, density))[..., None]
    apath = save(final, f"{variant}_atlas.png")
    fin = bpy.data.images.load(apath)
    fin.name = "wd_atlas"
    atlas_nodes = []
    for m in mats.values():
        for n in list(m.node_tree.nodes):
            if n.type != "TEX_IMAGE":
                continue
            if n.image is atlas_img:
                n.image = fin
                atlas_nodes.append(n)
            elif n.image is mr_img:
                n.image = mr2
            elif n.image is ao_img:
                m.node_tree.nodes.remove(n)
    glb = os.path.join(out, f"{variant}_wedrowiec.glb")  # without the template head (the repo is public)
    bpy.ops.object.select_all(action="DESELECT")
    for name, ob in body.parts.items():
        ob.select_set(name != "Head")
    for ob in objs + [body.arm]:
        ob.select_set(True)
    bpy.ops.export_scene.gltf(filepath=glb, export_format="GLB", use_selection=True, export_animations=False)
    result = {"tris": tris, "total": total, "density": density, "pieces": [p.name for p in pcs], "clip": clip,
              "widths": K.silhouette_widths(objs), "widths_trunk": U.trunk_widths(objs)}
    with open(os.path.join(out, f"{variant}_pomiary.json"), "w", encoding="utf-8") as fh:
        json.dump(measurements(variant, result), fh, ensure_ascii=False, indent=2)
    if no_render:
        return result
    if peek:
        peek_render(body, out, variant)
        hat_close(out, f"{variant}_kapelusz.png")
        return result
    K.sheet_render(body, out, f"{variant}_widoki.png", TITLES[variant].format(variant))
    K.player_render(body, out, f"{variant}_kamera_gracza.png", 172.0,
                    "kamera gracza: zza plecow, 35 st., 35 studow, chod")
    K.closeup_render(out, f"{variant}_zblizenie_tyl.png", 158.0, Vector((0, 0.1, 1.25)), 8.2)
    if quick:
        return result
    K.closeup_render(out, f"{variant}_zblizenie.png", -32.0, Vector((0, 0, 1.2)), 8.0)
    hat_close(out, f"{variant}_kapelusz.png")
    K.player_render(body, out, f"{variant}_kamera_przod.png", -30.0, "kamera gracza: z przodu, 35 st., 35 studow, chod")
    sliders_render(body, out, f"{variant}_suwaki.png")
    dyes_render(atlas_nodes, final, mask, fin, out, f"{variant}_barwy.png")
    K.roblox_render(body, out, mats, f"{variant}_roblox_mapy.png")
    return result


def peek_render(body, out, variant):
    """While iterating: five small views, no fitting, no clipping check."""
    cam = K.setup_scene((400, 560), 10)
    sc = bpy.context.scene
    shots = []
    for pose, yaw, pitch, scale, cz in (("rest", 172, 35, 5.2, 0.75), ("rest", 178, 8, 6.0, 0.7), ("walk", 215, 20, 6.0, 0.6),
                                        ("rest", -90, 4, 5.0, 0.8), ("walk", -90, 4, 5.0, 0.8)):
        K.set_pose(body, pose)
        cam.data.ortho_scale = scale
        y, p = math.radians(yaw), math.radians(pitch)
        d = Vector((math.sin(y) * math.cos(p), -math.cos(y) * math.cos(p), math.sin(p)))
        cam.location = Vector((0, 0, cz)) + d * 12
        cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
        shots.append(K.render_to(os.path.join(out, "_p.png")))
    K.set_pose(body, "rest")
    _row(out, f"{variant}_peek.png", variant, shots)
    del sc


def hat_close(out, name):
    """The hat from the player's side, close: four angles from behind and above."""
    sc = bpy.context.scene
    cam = sc.camera
    tiles = []
    for yaw, pitch in ((172, 35), (130, 28), (215, 28), (-30, 12)):
        sc.render.resolution_x, sc.render.resolution_y = 520, 460
        sc.cycles.samples = 28
        cam.data.type = "ORTHO"
        cam.data.ortho_scale = 3.3
        y, p = math.radians(yaw), math.radians(pitch)
        d = Vector((math.sin(y) * math.cos(p), -math.cos(y) * math.cos(p), math.sin(p)))
        cam.location = Vector((0, 0.05, 2.75)) + d * 12
        cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
        tiles.append(K.label(K.render_to(os.path.join(out, "_t.png")), f"kapelusz {yaw} st., z gory {pitch} st."))
    sheet = Image.new("RGB", (1040, 920))
    for i, im in enumerate(tiles):
        sheet.paste(im, (520 * (i % 2), 460 * (i // 2)))
    sheet.save(os.path.join(out, name))


def _row(out, name, title, shots):
    w, h = shots[0].size
    sheet = Image.new("RGB", (w * len(shots), h + 34), (34, 38, 48))
    for i, im in enumerate(shots):
        sheet.paste(im, (i * w, 34))
    ImageDraw.Draw(sheet).text((10, 10), title, fill=(230, 226, 214))
    sheet.save(os.path.join(out, name))


def small_cam():
    sc = bpy.context.scene
    sc.render.resolution_x, sc.render.resolution_y = 340, 500
    sc.cycles.samples = 24
    sc.camera.data.type = "ORTHO"
    sc.camera.data.sensor_fit = "AUTO"
    sc.camera.data.ortho_scale = 6.6
    return sc.camera


def sliders_render(body, out, name):
    """The body sliders (width 1.1, depth 1.2): everything skinned to the body is stretched, the head and the rigid
    hat keep their size (Roblox scales them only by HeadScale)."""
    cam = small_cam()
    rigid = [body.parts["Head"], bpy.data.objects["L6_Kapelusz"]]
    shots = []
    old = {ob.name: [v.co.copy() for v in ob.data.vertices] for ob in rigid}
    for sx, sy in ((1.0, 1.0), (1.1, 1.2)):
        body.arm.scale = (sx, sy, 1.0)
        for ob in rigid:
            inv = ob.matrix_world.copy()
            loc = Matrix.Diagonal((1 / sx, 1 / sy, 1.0, 1.0))
            for v, c in zip(ob.data.vertices, old[ob.name]):
                v.co = loc @ c
            del inv
        bpy.context.view_layer.update()
        for v in ("three", "side", "back"):
            shots.append(K.label(K.shoot(cam, v, os.path.join(out, "_t.png")), f"szer. {sx} gleb. {sy} {v}"))
    body.arm.scale = (1, 1, 1)
    for ob in rigid:
        for v, c in zip(ob.data.vertices, old[ob.name]):
            v.co = c
    bpy.context.view_layer.update()
    _row(out, name, "suwaki ciala: 1,0/1,0 i 1,1/1,2 (glowa i kapelusz bez zmian)", shots)


def dyes_render(nodes, final, mask, orig, out, name):
    cam = small_cam()
    shots = []
    base = MAIN.get(VARIANT, DYES["morski (domyslny)"])
    for k, (nm, col) in enumerate(DYES.items()):
        path = os.path.join(out, f"_dye{k}.png")
        Image.fromarray((dye(final, mask, col, base) * 255).astype(np.uint8), "RGB").save(path)
        img = bpy.data.images.load(path)
        for n in nodes:
            n.image = img
        shots.append(K.label(K.shoot(cam, "back", os.path.join(out, "_t.png")), f"{nm} {col}"))
        os.remove(path)
    for n in nodes:
        n.image = orig
    _row(out, name, "4 barwienia (maska koloru glownego: plaszcz, mankiety, pelerynka)", shots)


def measurements(variant, r):
    by = {pose: sum(v for k, v in r["clip"].items() if k[0] == pose) for pose in ("rest", "walk", "run")}
    pl = pal()
    return {
        "rzecz": "postac.wedrowiec", "wersja": variant, "cialo": "postac.cialo_b v3",
        "trojkaty_warstwy": r["tris"], "trojkaty_razem": r["total"], "limity": {"stroj": 11700, "warstwa": 4000,
                                                                              "ozdoba_glowy": 1500},
        "w_limicie": r["total"] <= 11700 and max(r["tris"].values()) <= 4000 and r["tris"]["L6_Kapelusz"] <= 1500,
        "warstwy": LAYER_NAMES,
        "materialy": {"welna plaszcza (barwiona)": pl["main"], "podszewka, szal": pl["acc"], "filc/sloma kapelusza": pl["hat"], "wstazka kapelusza": RIBBON,
                      "skora": [LEATHER, LEATHER_L], "len": LINEN, "mosiadz": BRASS, "cyna": TIN},
        "akcesoria": ["zwiniety koc na paskach", "tuba na mapy", "zwinieta mapa", "pas nosny tuby", "torba", "cynowy kubek", "kompas na lancuszku",
                      "sakiewka", "pas z klamra", "szal", "okragla odznaka pielgrzymia z muszla", "2 piora", "cynowa odznaka z lisciem", "emalia",
                      "moneta", "bilet", "suszona galazka"],
        "barwienia": DYES, "tekstury": {"atlas": 1024, "normal": 1024, "mr": 512, "maska": 1024, "emisja": "brak"},
        "neon": "brak", "pointlight": "brak",
        "szerokosci_studs": r["widths"], "szerokosci_bez_rak_studs": r["widths_trunk"],
        "gestosc_tekseli_px_na_stud": round(r["density"], 1),
        "przebicia": {"metoda": "wierzcholki stroju w ciele glebiej niz 0.012 studa", **by,
                      "elementy": {f"{k[0]}:{k[1]}>{k[2]}": v for k, v in sorted(r["clip"].items(), key=lambda q: -q[1])}},
    }


def main():
    import argparse

    ap = argparse.ArgumentParser()
    ap.add_argument("--templates", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--variant", default=VARIANT)
    ap.add_argument("--quick", action="store_true", help="the sheet, the player's camera and the back close-up only")
    ap.add_argument("--peek", action="store_true", help="five small views, no fitting and no check")
    ap.add_argument("--fast", action="store_true")
    ap.add_argument("--no-render", action="store_true")
    a = ap.parse_args()
    r = build_variant(a.variant, a.templates.rstrip("/") + "/", a.out, a.quick, a.fast, a.no_render, a.peek)
    print(a.variant, r["tris"], r["total"], r["widths"], r["widths_trunk"])


if __name__ == "__main__":
    main()
