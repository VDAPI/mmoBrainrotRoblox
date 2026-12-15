"""Outfit "Strażnik Bramy" (postac.straznik_bramy v1): the Vaelthorn gate guard, Warrior starter/mid outfit, on body B.

Signature (reads from the player camera): a quilted gambeson in diamonds, ONE big steel pauldron on the left shoulder
with the city's arms (a brass lantern on a navy field), a red wool scarf round the neck.

Layers (each its own object, skinned to body B's armature, so they can be cut into Roblox layers later):
  Koszula      linen shirt: collar ring and frilled cuffs
  Spodnie      wool trousers (seat + legs, a darned knee patch painted)
  Przeszywanica gambeson: body, split skirt (left/right halves follow their leg: slit front and back), quilted
               sleeves, leather elbow patches, brass buttons
  Buty         tall boots with a turned-down cuff, sole and heel, ankle straps with buckles
  Pas          wide belt with brass buckle and hanging tail, studs, baldric (left shoulder -> right hip), medallion,
               two pouches (flap + button), key ring with three keys, dagger in a sheath (locket, chape, guard, pommel)
  Naramiennik  pauldron: dome, two lames, rolled rims, rivets, the arms plate (rigid, partly following the arm)
  Karwasze     steel bracers with rolled rims, rivets, two leather straps with buckles each
  Szal         scarf roll, knot, two tails with stripes and fringe            (v1a)
  Peleryna     half-cape on the right shoulder, fur collar, brooch and chain    (v1b)
  Rog          signal horn on cords at the back (v1b; replaces the big pouch, the dagger moves to the left back)

Texture: one 1024 atlas painted from each island's stud coordinates (straznik_bramy_kit), AO baked in Cycles, a
normal map from the same height functions.

CLI: /tmp/bpyenv/bin/python -I tools/postac/stroje/straznik_bramy.py --templates DIR --out DIR [--variant v1a,v1b]
     [--no-render] [--only sheet,close,player]
"""

import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
POSTAC = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, POSTAC)
sys.path.insert(0, os.path.join(os.path.dirname(POSTAC), "layered"))

import bpy  # noqa: E402,I001
import numpy as np  # noqa: E402
from mathutils import Vector  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402

import cialo_b  # noqa: E402
import lclib  # noqa: E402
import straznik_bramy_kit as K  # noqa: E402
from straznik_bramy_kit import X, Y, Z, C, Piece, Sub, island, rigid, smooth  # noqa: E402

PI = math.pi
G = cialo_b.GROUND

# palette (KARTA.md, direction C)
NAVY, STEELBLUE, LINEN = "#1E2A44", "#2F4652", "#CFC7B6"
LEATHER_L, LEATHER_D, RED = "#5F5242", "#3B2A1F", "#A2442F"
STEEL, BRASS = "#8C9298", "#B08A4A"


# ---------------------------------------------------------------------------------------------------------------
# weights


def torso_w(p):
    up = smooth(0.30, 0.60, p.z)
    return {"UpperTorso": up, "LowerTorso": 1 - up}


def skirt_w(side):
    def f(p):
        k = smooth(0.30, -0.36, p.z)
        return {side + "UpperLeg": k, "LowerTorso": 1 - k}
    return f


def sleeve_w(side):
    def f(p):
        lo = smooth(0.98, 0.70, p.z)
        return {side + "UpperArm": 1 - lo, side + "LowerArm": lo}
    return f


def leg_w(side):
    def f(p):
        up = smooth(-0.10, 0.12, p.z)
        lo = smooth(-0.80, -1.08, p.z)
        return {"LowerTorso": up, side + "UpperLeg": (1 - up) * (1 - lo), side + "LowerLeg": (1 - up) * lo}
    return f


def boot_w(side):
    def f(p):
        k = smooth(-1.62, -1.76, p.z)
        return {side + "Foot": k, side + "LowerLeg": 1 - k}
    return f


def pauldron_w(p):
    k = 0.6 * smooth(0.95, 1.40, p.x)
    return {"UpperTorso": 1 - k, "LeftUpperArm": k}


def cape_w(p):
    k = 0.65 * smooth(-0.80, -1.25, p.x) * smooth(1.80, 1.40, p.z)
    return {"UpperTorso": 1 - k, "RightUpperArm": k}


def mirror_w(fn_left):
    """The right side's weights from a left-side function (bone names swapped)."""
    def f(p):
        w = fn_left(Vector((-p.x, p.y, p.z)))
        return {("Right" + k[4:] if k.startswith("Left") else "Left" + k[5:] if k.startswith("Right") else k): v
                for k, v in w.items()}
    return f


def both(piece, sub, wl):
    """Adds a left-side sub and its mirror (same UVs) to a piece."""
    piece.add(sub, wl)
    piece.add(sub.mirrored(), mirror_w(wl))


# ---------------------------------------------------------------------------------------------------------------
# islands of the outfit


def islands(variant):
    I = {}
    I["torso"] = island("torso", "gambeson", 1.1, base=STEELBLUE, collar=True)
    I["skirt"] = island("skirt", "gambeson", 1.1, base=STEELBLUE, edges="blr", hem=True)
    I["sleeve"] = island("sleeve", "sleeve", 1.0, base="#26344F", edges="b")
    I["lining"] = island("lining", "lining", 0.35, shared=True)
    I["elbow"] = island("elbow", "leather", 1.6, base=LEATHER_L, base2="#4E4234", edges="lrbt", stitch="lrbt")
    I["collar"] = island("collar", "linen", 1.2, edges="t", stitch="t")
    I["cuff"] = island("cuff", "linen", 1.2, edges="b", stitch="b", frill=True)
    I["linen_in"] = island("linen_in", "linen", 0.4, shared=True, dark=True)
    I["seat"] = island("seat", "wool", 0.45)
    I["leg"] = island("leg", "wool", 0.75, knee=True)
    I["boot"] = island("boot", "leather", 0.9, base=LEATHER_D, base2="#4A3727", creases=True, edges="", seam_back=True)
    I["shaft"] = island("shaft", "leather", 0.9, base=LEATHER_D, base2="#4A3727", creases=True, edges="t",
                        seam_back=True)
    I["bootcuff"] = island("bootcuff", "suede", 1.2, base=LEATHER_L, edges="b", stitch="b")
    I["sole"] = island("sole", "sole", 0.6)
    I["leather_in"] = island("leather_in", "leather", 0.3, shared=True, base="#2A1E16", base2="#33261C", edges="")
    I["belt"] = island("belt", "leather", 1.3, base=LEATHER_D, base2="#4B3626", edges="lr", stitch="lr")
    I["baldric"] = island("baldric", "leather", 1.2, base=LEATHER_L, base2="#6E604D", edges="lr", stitch="lr")
    I["strap"] = island("strap", "leather", 1.2, shared=True, base="#4A3A2B", base2="#5A4836", edges="lr", stitch="lr")
    I["pouch"] = island("pouch", "leather", 1.3, base=LEATHER_L, base2="#6A5B47", edges="", seam_back=True,
                        shared=True)
    I["flap"] = island("flap", "leather", 1.4, base=LEATHER_D, base2="#4B3626", edges="lrt", stitch="lrt",
                       shared=True, tool=True)
    I["sheath"] = island("sheath", "leather", 1.4, base="#2E2119", base2="#3E2D20", edges="", tool=True)
    I["grip"] = island("grip", "grip", 1.0, shared=True)
    I["paul"] = island("paul", "steel", 1.1, up=1, hammer=True, radial=0.7)
    I["lame"] = island("lame", "steel", 1.3, edges="tb", up=1)
    I["steel_in"] = island("steel_in", "steel", 0.3, shared=True, dark=True)
    I["bracer"] = island("bracer", "steel", 1.3, edges="lrtb", up=1)
    I["herb"] = island("herb", "herb", 3.0, norot=True)
    I["medal"] = island("medal", "medal", 2.6, norot=True)
    I["brass"] = island("brass", "brass", 1.2, shared=True)
    I["steel_s"] = island("steel_s", "steel", 1.0, shared=True)
    I["iron"] = island("iron", "iron", 1.0, shared=True)
    if variant == "v1a":
        I["scarf"] = island("scarf", "scarf", 1.1)
        I["tail"] = island("tail", "scarf", 1.4, stripes=True, edges="lr")
        I["scarf_s"] = island("scarf_s", "scarf", 0.8, shared=True)
    else:
        I["fur"] = island("fur", "fur", 1.0)
        I["cape"] = island("cape", "cape", 0.95, edges="b")
        I["cape_in"] = island("cape_in", "cape_in", 0.45)
        I["horn"] = island("horn", "horn", 1.6)
    return I


# ---------------------------------------------------------------------------------------------------------------
# geometry


TORSO = [  # (z, half width, half depth, centre y)
    (0.20, 0.700, 0.470, 0.00), (0.40, 0.695, 0.465, 0.00), (0.62, 0.705, 0.468, 0.00),
    (0.88, 0.752, 0.498, -0.01), (1.12, 0.772, 0.518, -0.02), (1.34, 0.815, 0.518, -0.02),
    (1.52, 0.875, 0.488, -0.01), (1.65, 0.862, 0.448, 0.00), (1.75, 0.790, 0.398, 0.00),
    (1.82, 0.630, 0.348, 0.01), (1.87, 0.425, 0.302, 0.01), (1.905, 0.312, 0.272, 0.01),
    (1.93, 0.288, 0.252, 0.01), (1.915, 0.252, 0.222, 0.01),
]
SKIRT = [(-0.64, 0.862, 0.600), (-0.46, 0.838, 0.577), (-0.24, 0.802, 0.546), (0.0, 0.766, 0.516),
         (0.18, 0.727, 0.492), (0.36, 0.706, 0.476)]
EXP = 2.5


def build_torso(I):
    s = Sub()
    rings = [K.ring(Vector((0, cy, z)), X, Y, a, b, EXP, 24) for z, a, b, cy in TORSO]
    idx, us, vs = s.grid(rings, I["torso"])
    s.cap(idx[0], us, vs[0], Vector((0, 0, 0.16)), I["torso"], flip=True)
    I["torso"].params["front_u"] = us[-1] * 0.75
    I["torso"].params["seams"] = [0.0, us[-1] * 0.5]
    I["torso"].params["collar_v"] = vs[-4]
    return s


def build_skirt_left(I):
    s = Sub()
    g = 0.025
    rows = []
    for k, (z, a, b) in enumerate(SKIRT):
        amp = 0.018 * (1 - k / (len(SKIRT) - 1))
        rows.append(K.ring(Vector((0, 0, z)), X, Y, a, b, EXP, 13, t0=-PI / 2 + g, t1=PI / 2 - g,
                           mod=lambda t, amp=amp: 1 + amp * math.sin(7 * t + 0.6)))

    def out(p):
        return Vector((p.x, p.y, 0)).normalized()

    K.shell(s, rows, 0.035, I["skirt"], I["lining"], out)
    return s


def build_sleeve_left(I):
    s = Sub()
    pv = Vector(cialo_b.JOINTS["LeftShoulder"])
    prof = [(0.30, 1.0, 0.252, 0.258), (0.48, 1.0, 0.268, 0.274), (0.68, 1.005, 0.284, 0.29), (0.86, 1.01, 0.30, 0.306),
            (1.04, 1.018, 0.315, 0.325), (1.24, 1.022, 0.330, 0.340), (1.45, 1.02, 0.338, 0.348)]
    rings = [K.ring(Vector((cx, 0, z)), X, Y, a, b, 2.2, 14) for z, cx, a, b in prof]
    # the dome over the shoulder, centred on the pivot
    for k in range(1, 4):
        th = PI / 2 * k / 4
        c = Vector((1.02, 0, pv.z + 0.36 * math.sin(th)))
        rings.append(K.ring(c, X, Y, 0.338 * math.cos(th), 0.348 * math.cos(th), 2.2, 14))
    inner = [K.ring(Vector((1.0, 0, 0.34)), X, Y, 0.235, 0.24, 2.2, 14)]
    idx, us, vs = s.grid(inner + rings, I["sleeve"])
    s.cap(idx[-1], us, vs[-1], Vector((1.02, 0, pv.z + 0.36)), I["sleeve"])
    I["sleeve"].params["seam_u"] = us[-1] * 0.5
    I["sleeve"].params["v_end"] = vs[1]
    return s, prof


def on_tube(c, a, b, t, z, off, n=2.2):
    x, y = K.se(t, a + off, b + off, n)
    return Vector((c.x + x, c.y + y, z))


def build_elbow_left(I):
    s = Sub()
    rows = []
    for k in range(5):
        z = 0.74 + 0.24 * k / 4
        a = 0.286 + (0.30 - 0.286) * k / 4
        rows.append([on_tube(Vector((1.008, 0, 0)), a, a + 0.006, PI / 2 + (j / 4 - 0.5) * 1.15 * (1 - 0.25 * abs(k - 2) / 2),
                             z, 0.014) for j in range(5)])
    K.shell(s, rows, 0.012, I["elbow"], I["leather_in"], lambda p: Vector((p.x - 1.0, p.y, 0)).normalized())
    return s


def build_cuff_left(I):
    s = Sub()
    prof = [(0.37, 0.243), (0.29, 0.252), (0.21, 0.268), (0.135, 0.288)]
    rows = []
    for k, (z, r) in enumerate(prof):
        amp = 0.075 * (k / 3) ** 1.5
        rows.append(K.ring(Vector((1.0, -0.005, z)), X, Y, r, r + 0.01, 2.0, 12,
                           mod=lambda t, amp=amp: 1 + amp * math.sin(7 * t)))
    rows.reverse()
    K.shell(s, rows, 0.014, I["cuff"], I["linen_in"], lambda p: Vector((p.x - 1.0, p.y, 0)).normalized(), closed=True)
    return s


def build_collar(I):
    s = Sub()
    prof = [(1.84, 0.272, 0.258), (1.90, 0.262, 0.248), (1.95, 0.27, 0.256)]
    rows = [K.ring(Vector((0, 0.01, z)), X, Y, a, b, 2.0, 16) for z, a, b in prof]
    K.shell(s, rows, 0.014, I["collar"], I["linen_in"], lambda p: Vector((p.x, p.y, 0)).normalized(), closed=True)
    return s


def build_trousers(I):
    seat = Sub()
    prof = [(-0.14, 0.50, 0.32), (0.06, 0.700, 0.420), (0.27, 0.706, 0.426), (0.48, 0.665, 0.405)]
    rows = [K.ring(Vector((0, 0, z)), X, Y, a, b, EXP, 20) for z, a, b in prof]
    idx, us, vs = seat.grid(rows, I["seat"])
    seat.cap(idx[0], us, vs[0], Vector((0, 0, -0.20)), I["seat"], flip=True)
    leg = Sub()
    prof = [(-1.30, 0.276), (-1.12, 0.286), (-0.96, 0.302), (-0.74, 0.326), (-0.50, 0.346), (-0.24, 0.358),
            (-0.02, 0.36)]
    rows = []
    for z, r in prof:
        amp = 0.03 * math.exp(-((z + 0.9) / 0.25) ** 2)
        rows.append(K.ring(Vector((0.34, 0.005, z)), X, Y, r, r, 2.0, 12,
                           mod=lambda t, amp=amp: 1 + amp * math.sin(5 * t + 1.0)))
    _, us, vs = leg.grid(rows, I["leg"])
    I["leg"].params["knee_v"] = vs[2] + 0.05
    I["leg"].params["front_u"] = us[-1] * 0.75
    return seat, leg


def build_boot_left(I):
    c = Vector((0.34, 0.01, 0))
    shaft = Sub()
    prof = [(-1.74, 0.262, 0.262), (-1.58, 0.276, 0.282), (-1.40, 0.296, 0.306), (-1.22, 0.316, 0.326),
            (-1.05, 0.332, 0.342), (-1.02, 0.336, 0.346)]
    rows = [K.ring(Vector((c.x, c.y, z)), X, Y, a, b, 2.1, 12) for z, a, b in prof]
    rows.append(K.ring(Vector((c.x, c.y, -1.03)), X, Y, 0.31, 0.32, 2.1, 12))  # the lip turning in
    shaft.grid(rows, I["shaft"])
    # turned-down cuff: from the fold (top) down and out, scalloped lower edge
    cuff = Sub()
    rows = []
    for k in range(4):
        f = k / 3
        rows.append([])
        for i in range(12):
            t = 2 * PI * i / 12 + PI / 12
            r = 0.352 + 0.028 * f
            z = -1.0 - 0.25 * f + (0.035 * abs(math.sin(2 * t)) * f ** 3)
            x, y = K.se(t, r, r + 0.01, 2.1)
            rows[-1].append(Vector((c.x + x, c.y + y, z)))
    rows.reverse()
    K.shell(cuff, rows, 0.02, I["bootcuff"], I["leather_in"], lambda p: Vector((p.x - c.x, p.y - c.y, 0)).normalized(),
            closed=True)
    foot = Sub()
    fp = [(0.38, 0.20, G + 0.42, G + 0.05), (0.28, 0.255, G + 0.53, G + 0.035), (0.10, 0.265, G + 0.50, G + 0.035),
          (-0.15, 0.27, G + 0.42, G + 0.035), (-0.38, 0.262, G + 0.31, G + 0.035), (-0.54, 0.236, G + 0.255, G + 0.04),
          (-0.66, 0.168, G + 0.215, G + 0.055)]
    rows = [K.ring(Vector((c.x, y, (t + b) / 2)), X, Z, hw, (t - b) / 2, 2.6, 12) for y, hw, t, b in fp]
    idx, us, vs = foot.grid(rows, I["boot"])
    foot.cap(idx[0], us, vs[0], Vector((c.x, 0.42, G + 0.24)), I["boot"], flip=True)
    foot.cap(idx[-1], us, vs[-1], Vector((c.x, -0.71, G + 0.13)), I["boot"])
    # sole and heel
    sole = Sub()
    srows = []
    for z, k in ((G, 1.0), (G + 0.06, 1.02)):
        srows.append(K.ring(Vector((c.x, -0.15, z)), X, Y, 0.285 * k, 0.585 * k, 2.4, 14,
                            mod=lambda t: 1.0 - 0.12 * max(0.0, math.sin(t))))
    idx, us, vs = sole.grid(srows, I["sole"])
    sole.cap(idx[0], us, vs[0], Vector((c.x, -0.15, G)), I["sole"], flip=True)
    sole.cap(idx[-1], us, vs[-1], Vector((c.x, -0.15, G + 0.06)), I["sole"])
    hrows = [K.ring(Vector((c.x, 0.26, z)), X, Y, 0.205, 0.15, 3.0, 8) for z in (G - 0.0, G + 0.10)]
    idx, us, vs = sole.grid(hrows, I["sole"])
    sole.cap(idx[0], us, vs[0], Vector((c.x, 0.26, G)), I["sole"], flip=True)
    sole.cap(idx[-1], us, vs[-1], Vector((c.x, 0.26, G + 0.10)), I["sole"])
    # ankle strap with a buckle on the outside
    strap = Sub()
    path, nrm = [], []
    for i in range(12):
        t = 2 * PI * i / 12
        x, y = K.se(t, 0.300, 0.312, 2.1)
        path.append(Vector((c.x + x, c.y + y, -1.46)))
        nrm.append(Vector((x, y, 0)).normalized())
    K.ribbon(strap, path, nrm, 0.07, 0.016, I["strap"], I["leather_in"], closed_path=True)
    bc = Vector((c.x + 0.318, c.y - 0.02, -1.46))
    buckle(strap, bc, X, Z, 0.085, 0.09, I)
    return shaft, cuff, foot, sole, strap


def buckle(sub, c, fwd, up, w, h, I, r=0.011):
    """A small brass buckle frame (rounded rectangle) facing `fwd`, with a prong."""
    side = up.cross(fwd).normalized()
    pts = []
    for i in range(8):
        t = 2 * PI * i / 8 + PI / 8
        x, y = K.se(t, w / 2, h / 2, 3.5)
        pts.append(c + fwd * 0.012 + side * x + up * y)
    K.tube(sub, pts, r, I["brass"], count=4, closed_path=True, up=fwd, metal=True)
    K.tube(sub, [c + fwd * 0.02 - side * (w * 0.45), c + fwd * 0.03 + side * (w * 0.2)], r * 0.8, I["brass"], count=3,
           metal=True)


def belt_point(t, z0=0.31):
    a, b = 0.722, 0.51
    x, y = K.se(t, a, b, EXP)
    z = z0 + 0.025 * (y / b)
    n = Vector((x / (a * a), y / (b * b), 0)).normalized()
    return Vector((x, y, z)), n


def t_of_dir(dx, dy):
    """The superellipse parameter whose point lies in direction (dx, dy)."""
    best, bt = 9, 0
    for i in range(720):
        t = 2 * PI * i / 720
        p, _ = belt_point(t)
        d = Vector((p.x, p.y)).normalized()
        e = (d - Vector((dx, dy)).normalized()).length
        if e < best:
            best, bt = e, t
    return bt


def build_belt(I, variant, torso_bvh):
    s = Sub()
    path, nrm = [], []
    for i in range(36):
        t = 2 * PI * i / 36 + PI / 36
        p, n = belt_point(t)
        path.append(p)
        nrm.append(n)
    K.ribbon(s, path, nrm, 0.17, 0.035, I["belt"], I["leather_in"], closed_path=True)
    # buckle front centre, the tail through it hanging down on the right
    tf = 1.5 * PI
    fp, fn = belt_point(tf)
    bc = fp + fn * 0.035
    buckle(s, bc, fn, Z, 0.2, 0.205, I, r=0.019)
    K.tube(s, [bc + fn * 0.01 + Vector((0, 0, 0.1)), bc + fn * 0.01 - Vector((0, 0, 0.1))], 0.014, I["brass"], count=5,
           metal=True)
    tail = [bc + Vector((0.02, -0.012, 0.0)), bc + Vector((-0.09, -0.018, 0.0)), bc + Vector((-0.15, -0.02, -0.04)),
            bc + Vector((-0.165, -0.025, -0.13)), bc + Vector((-0.16, -0.03, -0.22))]
    K.ribbon(s, tail, [Vector((0, -1, 0))] * len(tail), 0.13, 0.02, I["belt"], I["leather_in"], rims=True)
    K.blob(s, tail[-1] + Vector((0, -0.012, -0.03)), (0.07, 0.022, 0.045), I["brass"], nu=8, nv=4, metal=True)
    # studs round the belt (not in front)
    for i in range(9):
        t = 2 * PI * i / 9 + 0.1
        p, n = belt_point(t)
        if p.y < -0.3:
            continue
        for dz in (0.045, -0.045):
            K.blob(s, p + n * 0.037 + Vector((0, 0, dz)), (0.022, 0.022, 0.012), I["brass"], axes=axes_n(n), nu=5, nv=3,
                   metal=True)
    # pouches
    if variant == "v1a":
        pouch(s, t_of_dir(0.55, 0.83), 0.28, 0.13, 0.27, I)
    pouch(s, t_of_dir(-0.52, -0.85), 0.20, 0.10, 0.20, I)
    keys(s, t_of_dir(0.47, -0.88), I)
    dagger(s, t_of_dir(-0.55, 0.84) if variant == "v1a" else t_of_dir(0.55, 0.84), I, mirror=(variant != "v1a"))
    if variant == "v1b":
        horn(s, I)
    return s


def axes_n(n):
    """Blob axes with z along n."""
    n = n.normalized()
    a = n.orthogonal().normalized()
    return (a, n.cross(a).normalized(), n)


def pouch(s, t, w, d, h, I):
    p, n = belt_point(t)
    F = Vector((n.x, n.y, 0)).normalized()
    R = Z.cross(F).normalized()
    top = p + F * 0.045 + Vector((0, 0, 0.02))
    rows = []
    prof = [(-h, 0.55), (-h + 0.025, 0.85), (-h + 0.06, 0.97), (-h * 0.5, 1.0), (-0.025, 1.0), (0.0, 0.94)]
    for zl, k in prof:
        c = top + F * (d / 2) + Z * zl
        rows.append(K.ring(c, R, F, w / 2 * k, d / 2 * (0.6 + 0.4 * k), 2.8, 10))
    idx, us, vs = s.grid(rows, I["pouch"])
    s.cap(idx[0], us, vs[0], top + F * (d / 2) - Z * (h + 0.01), I["pouch"], flip=True)
    s.cap(idx[-1], us, vs[-1], top + F * (d / 2) + Z * 0.005, I["pouch"])
    # flap: over the top from the back to the front and down, a rounded lower edge
    Kc = 5
    frow = []
    for j, (fy, fz) in enumerate(((0.0, 0.012), (d * 0.55, 0.02), (d + 0.016, 0.0), (d + 0.02, -h * 0.30),
                                  (d + 0.022, -h * 0.5))):
        row = []
        for k in range(Kc):
            x = (k / (Kc - 1) - 0.5) * (w + 0.02)
            zz = fz
            if j == 4:
                zz += h * 0.14 * (2 * (k / (Kc - 1) - 0.5)) ** 2
            row.append(top + R * x + F * fy + Z * zz)
        frow.append(row)
    K.shell(s, frow, 0.012, I["flap"], I["leather_in"], lambda q: (F + Z).normalized())
    K.blob(s, top + F * (d + 0.035) - Z * (h * 0.42), (0.026, 0.026, 0.018), I["brass"], axes=(R, Z, F), nu=6, nv=3,
           metal=True)
    # the belt loop (behind) and a thong
    K.ribbon(s, [p + F * 0.04 + Z * 0.1, p + F * 0.05 - Z * 0.03], [F, F], w * 0.45, 0.012, I["strap"], I["leather_in"])


def keys(s, t, I):
    p, n = belt_point(t)
    F = Vector((n.x, n.y, 0)).normalized()
    R = Z.cross(F).normalized()
    top = p + F * 0.04 - Z * 0.07
    K.ribbon(s, [top + Z * 0.08, top - Z * 0.04], [F, F], 0.045, 0.012, I["strap"], I["leather_in"])
    rc = top - Z * 0.10 + F * 0.012
    ring_pts = [rc + R * (0.065 * math.cos(2 * PI * i / 10)) + Z * (0.065 * math.sin(2 * PI * i / 10)) for i in range(10)]
    K.tube(s, ring_pts, 0.012, I["iron"], count=4, closed_path=True, up=F, metal=True)
    for ang, ln in ((-0.35, 0.15), (0.05, 0.18), (0.42, 0.13)):
        d = (-Z * math.cos(ang) + R * math.sin(ang)).normalized()
        start = rc + d * 0.06 + F * 0.01 * ang
        bow_c = start + d * 0.03
        side = F.cross(d).normalized()
        bow = [bow_c + d * (0.028 * math.cos(2 * PI * i / 10)) + side * (0.028 * math.sin(2 * PI * i / 10))
               for i in range(7)]
        K.tube(s, bow, 0.008, I["iron"], count=3, closed_path=True, up=F, metal=True)
        a0 = bow_c + d * 0.028
        K.tube(s, [a0, a0 + d * ln], 0.0095, I["iron"], count=4, metal=True)
        tip = a0 + d * ln
        K.blob(s, tip - d * 0.03 + side * 0.03, (0.03, 0.012, 0.022), I["iron"], axes=(side, F, d), nu=4, nv=3, metal=True)
        K.blob(s, tip - d * 0.065 + side * 0.022, (0.02, 0.012, 0.014), I["iron"], axes=(side, F, d), nu=4, nv=3,
               metal=True)


def dagger(s, t, I, mirror=False):
    p, n = belt_point(t)
    F = Vector((n.x, n.y, 0)).normalized()
    sx = 1 if mirror else -1
    D = Vector((0.30 * sx, 0.24, -0.92)).normalized()
    top = p + F * 0.06 - Z * 0.02
    Wd = D.cross(F).normalized()  # the blade's width direction
    path = [top + D * (0.46 * k / 5) for k in range(6)]
    rad = [(0.03, 0.058), (0.03, 0.056), (0.028, 0.05), (0.026, 0.044), (0.022, 0.036), (0.016, 0.024)]
    K.tube(s, path, rad, I["sheath"], count=8, up=F, n_exp=2.6)
    K.tube(s, [top - D * 0.005, top + D * 0.07], (0.036, 0.064), I["brass"], count=8, up=F, n_exp=2.6, metal=True)
    tip = path[-1]
    K.blob(s, tip + D * 0.01, (0.03, 0.02, 0.05), I["brass"], axes=(Wd, F, D), nu=6, nv=3, metal=True)
    # hilt: guard, grip, pommel
    g0 = top - D * 0.03
    K.tube(s, [g0 - Wd * 0.095, g0 + Wd * 0.095], 0.018, I["steel_s"], count=5, metal=True)
    for e in (-1, 1):
        K.blob(s, g0 + Wd * (0.105 * e), (0.026, 0.026, 0.026), I["brass"], nu=5, nv=3, metal=True)
    K.tube(s, [g0 - D * 0.01, g0 - D * 0.16], 0.029, I["grip"], count=6)
    K.blob(s, g0 - D * 0.19, (0.042, 0.042, 0.038), I["brass"], axes=(Wd, F, D), nu=7, nv=4, metal=True)
    # frog strap to the belt
    K.ribbon(s, [p + F * 0.04 + Z * 0.06, top + F * 0.035 + D * 0.03], [F, F], 0.05, 0.012, I["strap"], I["leather_in"])


def horn(s, I):
    a = Vector((0.12, 0.60, 0.16))
    b = Vector((-0.50, 0.66, 0.02))
    path, rad = [], []
    for k in range(9):
        f = k / 8
        q = a.lerp(b, f) + Vector((0, 0.05 * math.sin(PI * f), -0.09 * math.sin(PI * f)))
        path.append(q)
        rad.append(0.018 + 0.05 * f ** 1.8)
    rad[-1] = 0.082
    K.tube(s, path, rad, I["horn"], count=8, caps=False)
    T = (path[-1] - path[-2]).normalized()
    K.tube(s, [path[-1] - T * 0.01, path[-1] + T * 0.015], 0.088, I["brass"], count=10, caps=False, metal=True)
    K.tube(s, [path[0] - (path[1] - path[0]).normalized() * 0.05, path[0] + (path[1] - path[0]).normalized() * 0.03],
           0.022, I["brass"], count=8, metal=True)
    for k in (3, 6):
        T = (path[k + 1] - path[k - 1]).normalized()
        K.tube(s, [path[k] - T * 0.02, path[k] + T * 0.02], rad[k] + 0.008, I["brass"], count=8, caps=False,
               metal=True)
    # cords to the belt
    for k, bt in ((2, t_of_dir(0.0, 1.0)), (6, t_of_dir(-0.55, 0.83))):
        bp, bn = belt_point(bt)
        q = path[k] + Vector((0, 0, rad[k]))
        K.tube(s, [bp + bn * 0.04 - Z * 0.07, (bp + q) / 2 + bn * 0.03, q], 0.009, I["strap"], count=4)


def ray_surface(bvh, origin, d):
    hit = bvh.ray_cast(origin, d, 5.0)
    if hit[0] is None:
        return None, None
    loc, nrm = hit[0], hit[1]
    if nrm.dot(d) < 0:
        nrm = -nrm
    return loc, nrm


def build_baldric(I, bvh):
    s = Sub()
    A, B = Vector((0.58, 0.0, 1.86)), Vector((-0.73, 0.0, 0.29))
    ctr = (A + B) / 2
    e1 = (A - B).normalized()
    path, nrm = [], []
    for i in range(32):
        t = 2 * PI * i / 32
        d = (e1 * math.cos(t) + Y * math.sin(t)).normalized()
        loc, n = ray_surface(bvh, ctr, d)
        if loc is None:
            continue
        off = 0.03 if loc.z > 0.5 else 0.012
        path.append(loc + n * off)
        nrm.append(n)
    K.ribbon(s, path, nrm, 0.13, 0.025, I["baldric"], I["leather_in"], closed_path=True)
    # medallion on the chest
    best = min((i for i in range(len(path)) if path[i].y < 0), key=lambda i: abs(path[i].z - 1.30))
    mc = path[best] + nrm[best] * 0.03
    K.disc(s, mc, nrm[best], Z, 0.085, 0.02, I["medal"], I["brass"], count=16, rows=3, metal=True, dome=0.012)
    # brass ring fitting where it meets the belt (front)
    fi = min((i for i in range(len(path)) if path[i].y < 0), key=lambda i: abs(path[i].z - 0.55))
    fc = path[fi] + nrm[fi] * 0.02
    K.tube(s, [fc + Vector((0.06 * math.cos(2 * PI * k / 10), 0, 0.06 * math.sin(2 * PI * k / 10))) for k in range(10)],
           0.012, I["brass"], count=5, closed_path=True, up=-Y, metal=True)
    return s, path


def build_buttons(I, bvh, baldric_path):
    s = Sub()
    for z in (0.50, 0.68, 0.86, 1.04, 1.22, 1.40, 1.58):
        if any(abs(p.z - z) < 0.1 and abs(p.x) < 0.1 and p.y < 0 for p in baldric_path):
            continue
        loc, n = ray_surface(bvh, Vector((0, 0, z)), -Y)
        if loc is None:
            continue
        K.blob(s, loc + n * 0.012, (0.034, 0.034, 0.022), I["brass"], axes=axes_n(n), nu=6, nv=3, metal=True)
    return s


# -- pauldron ---------------------------------------------------------------------------------------------------
CP = Vector((1.0, 0.0, 1.50))
TILT = math.radians(30)
PA = Vector((math.sin(TILT), 0, math.cos(TILT)))
PE1 = Vector((math.cos(TILT), 0, -math.sin(TILT)))
R1, R2, PH = 0.60, 0.58, 0.44


def dome_pt(phi, th, grow=0.0):
    flare = 0.05 * smooth(math.radians(68), math.radians(100), phi)
    return (CP + PA * ((PH + grow) * math.cos(phi)) + PE1 * ((R1 + grow + flare) * math.sin(phi) * math.cos(th))
            + Y * ((R2 + grow + flare) * math.sin(phi) * math.sin(th)))


def dome_normal(p):
    d = p - CP
    g = PA * (d.dot(PA) / PH ** 2) + PE1 * (d.dot(PE1) / R1 ** 2) + Y * (d.dot(Y) / R2 ** 2)
    return g.normalized()


def to_dome(q, off):
    d = q - CP
    e = (d.dot(PA) / PH) ** 2 + (d.dot(PE1) / R1) ** 2 + (d.dot(Y) / R2) ** 2
    p = CP + d / math.sqrt(e)
    return p + dome_normal(p) * off


def build_pauldron(I):
    dome = Sub()
    nth, phmax = 18, math.radians(100)
    rows = []
    for j in range(1, 8):
        phi = phmax * j / 7
        rows.append([dome_pt(phi, 2 * PI * i / nth) for i in range(nth)])
    rows.reverse()
    io, us, vs, ii = K.shell(dome, rows, 0.03, I["paul"], I["steel_in"], lambda p: (p - CP), closed=True, metal=True)
    dome.cap(io[-1], us, vs[-1], dome_pt(0, 0), I["paul"], metal=True)
    inner_top = CP + PA * (PH - 0.03)
    dome.cap(ii[-1], us, vs[-1], inner_top, I["steel_in"], flip=True, metal=True)
    # planar UVs seen along the dome's axis: no pinch at the crown
    paul = I["paul"]
    for fi, (f, isl) in enumerate(zip(dome.faces, dome.isl)):
        if isl is paul:
            dome.uvs[fi] = [((dome.co[q] - CP).dot(PE1) + 0.7, (dome.co[q] - CP).dot(Y) + 0.7) for q in f]
    paul.lo, paul.hi = [0.0, 0.0], [1.4, 1.4]
    paul.gb = [0.0, 1.4, 0.0, 1.4]
    # rolled rim along the lower edge
    rim = [dome_pt(phmax, 2 * PI * i / nth, 0.01) for i in range(nth)]
    K.tube(dome, rim, 0.026, I["steel_s"], count=5, closed_path=True, metal=True)
    # rivets along the edge
    for k in range(-3, 4):
        th = k * 0.62
        p = dome_pt(math.radians(90), th)
        K.blob(dome, p + dome_normal(p) * 0.006, (0.024, 0.024, 0.016), I["brass"], axes=axes_n(dome_normal(p)), nu=5,
               nv=3, metal=True)
    # a raised ridge (comb) down the outer face
    ridge = [dome_pt(math.radians(a), 0.0, 0.012) for a in range(8, 100, 12)]
    K.tube(dome, ridge, (0.022, 0.016), I["steel_s"], count=5, up=PE1, metal=True)
    # the arms plate
    herb = Sub()
    hp = dome_pt(math.radians(56), math.radians(-58))
    hn = dome_normal(hp)
    upd = (PA - hn * PA.dot(hn)).normalized()
    ux = upd.cross(hn).normalized()
    w, h = 0.15, 0.175
    R, Cn = 7, 7
    grid = []
    for r in range(R):
        yy = h - 2 * h * r / (R - 1)
        tt = max(0.0, -yy / h)
        fw = w * (1 - tt ** 1.5) if yy < 0 else w
        fw = max(fw, 0.004)
        row = []
        for c in range(Cn):
            xx = fw * (2 * c / (Cn - 1) - 1)
            row.append((xx, yy))
        grid.append(row)
    rows3 = []
    for row in grid:
        rows3.append([to_dome(hp + ux * xx + upd * yy, 0.028) for xx, yy in row])
    sub = Sub()
    io, us, vs, ii = K.shell(sub, rows3, 0.02, I["herb"], I["steel_in"], lambda p: dome_normal(p), metal=True)
    # planar UVs for the face: replace the grid's UVs (the shell's first faces are the outer grid)
    nouter = (R - 1) * (Cn - 1)
    for fi in range(nouter):
        r, c = divmod(fi, Cn - 1)
        quad = [(r, c), (r, c + 1), (r + 1, c + 1), (r + 1, c)]
        sub.uvs[fi] = [(grid[a][b][0] + w, grid[a][b][1] + h) for a, b in quad]
    for fi in range(2 * nouter, len(sub.faces)):  # rims: the brass border colour
        sub.uvs[fi] = [(0.0, 0.0)] * len(sub.faces[fi])
    I["herb"].lo, I["herb"].hi = [-0.02, -0.02], [2 * w + 0.02, 2 * h + 0.02]
    I["herb"].gb = [0, 2 * w, 0, 2 * h]
    I["herb"].params.update(w=w, h=h)
    herb.extend(sub)
    outline = [rows3[r][0] for r in range(R)] + [rows3[R - 1][c] for c in range(1, Cn)] + \
              [rows3[r][Cn - 1] for r in range(R - 2, -1, -1)] + [rows3[0][c] for c in range(Cn - 2, 0, -1)]
    K.tube(herb, outline, 0.014, I["brass"], count=3, closed_path=True, up=hn, metal=True)
    for q in (rows3[0][0], rows3[0][Cn - 1], rows3[R - 1][Cn // 2]):
        K.blob(herb, q + hn * 0.008, (0.02, 0.02, 0.014), I["brass"], axes=axes_n(hn), nu=5, nv=3, metal=True)
    # lames, round the arm, each tucked under the one above
    lames = Sub()
    ac = Vector((1.0, 0.0, 0))
    for (z0, r0, z1, r1) in ((1.20, 0.455, 1.03, 0.445), (1.07, 0.432, 0.91, 0.422)):
        rr = []
        for k in range(3):
            f = k / 2
            z = z0 + (z1 - z0) * f
            r = r0 + (r1 - r0) * f + 0.012 * math.sin(PI * f)
            rr.append(K.ring(Vector((ac.x, 0, z)), X, Y, r, r * 0.98, 2.2, 13, t0=-1.95, t1=1.95))
        rr.reverse()
        K.shell(lames, rr, 0.025, I["lame"], I["steel_in"], lambda p: Vector((p.x - 1.0, p.y, 0)).normalized(), metal=True)
        edge = K.ring(Vector((ac.x, 0, z1 - 0.005)), X, Y, r1 + 0.008, (r1 + 0.008) * 0.98, 2.2, 13, t0=-1.95, t1=1.95)
        K.tube(lames, edge, 0.017, I["steel_s"], count=4, up=Z, metal=True)
        for t in (-1.6, 0.0, 1.6):
            x, y = K.se(t, r0 + 0.01, r0 * 0.98 + 0.01, 2.2)
            nn = Vector((x, y, 0)).normalized()
            K.blob(lames, Vector((ac.x + x, y, z0 - 0.04)), (0.02, 0.02, 0.014), I["brass"], axes=axes_n(nn), nu=5,
                   nv=3, metal=True)
    return dome, herb, lames


def build_bracer_left(I):
    s = Sub()
    c = Vector((1.0, 0.0, 0))
    prof = [(0.32, 0.300), (0.37, 0.292), (0.52, 0.298), (0.66, 0.314), (0.75, 0.338)]
    rows = [K.ring(Vector((c.x, 0, z)), X, Y, r, r + 0.01, 2.3, 11, t0=-2.1, t1=2.1) for z, r in prof]
    K.shell(s, rows, 0.026, I["bracer"], I["steel_in"], lambda p: Vector((p.x - 1.0, p.y, 0)).normalized(), metal=True)
    for z, r in ((0.75, 0.338),):
        edge = K.ring(Vector((c.x, 0, z)), X, Y, r + 0.004, r + 0.014, 2.3, 11, t0=-2.1, t1=2.1)
        K.tube(s, edge, 0.016, I["steel_s"], count=4, up=Z, metal=True)
    for z, r in ((0.355, 0.296), (0.715, 0.33)):
        for t in (-1.5, -0.5, 0.5, 1.5):
            x, y = K.se(t, r + 0.004, r + 0.014, 2.3)
            nn = Vector((x, y, 0)).normalized()
            K.blob(s, Vector((c.x + x, y, z)), (0.018, 0.018, 0.013), I["brass"], axes=axes_n(nn), nu=5, nv=3, metal=True)
    # two straps right round (over the plate outside, on the sleeve inside) with a buckle in front-inside
    for z in (0.45, 0.60):
        path, nrm = [], []
        for i in range(12):
            t = 2 * PI * i / 12 + 0.26
            inside = abs(math.atan2(math.sin(t), math.cos(t))) > 2.15
            r = (0.272 if z < 0.5 else 0.286) if inside else (0.322 if z < 0.5 else 0.336)
            x, y = K.se(t, r, r + 0.008, 2.2)
            path.append(Vector((c.x + x, y, z)))
            nrm.append(Vector((x, y, 0)).normalized())
        K.ribbon(s, path, nrm, 0.06, 0.012, I["strap"], I["leather_in"], closed_path=True)
        t = -2.45
        x, y = K.se(t, 0.29 if z < 0.5 else 0.305, 0.30 if z < 0.5 else 0.315, 2.2)
        nn = Vector((x, y, 0)).normalized()
        buckle(s, Vector((c.x + x, y, z)), nn, Z, 0.07, 0.075, I, r=0.009)
    return s


# -- scarf (v1a) ------------------------------------------------------------------------------------------------
def scarf_loop(t):
    x, y = K.se(t, 0.54, 0.41, 2.2)
    z = 1.80 + 0.045 * math.cos(t) ** 2 + 0.025 * math.sin(t)
    return Vector((x, y + 0.02, z))


def build_scarf(I, bvh):
    s = Sub()
    path = [scarf_loop(2 * PI * i / 28) for i in range(28)]
    rad = [(0.085 * (1 + 0.16 * math.sin(3 * 2 * PI * i / 28 + 0.4)), 0.13 * (1 + 0.16 * math.cos(2 * 2 * PI * i / 28 + 1.0)))
           for i in range(28)]
    path = [q + Vector((0, 0, 0.018 * math.sin(5 * 2 * PI * i / 28))) for i, q in enumerate(path)]
    K.tube(s, path, rad, I["scarf"], count=8, closed_path=True, up=Z, mod=lambda t: 1 + 0.11 * math.sin(3 * t + 0.5))
    # knot front right
    kt = -0.62 * PI
    kp = scarf_loop(kt)
    kc = kp + Vector((0, -0.09, -0.07))
    K.blob(s, kc, (0.125, 0.09, 0.10), I["scarf_s"], nu=9, nv=5,
           bump=lambda th, ph: 1 + 0.12 * math.sin(3 * th + 1) * math.cos(ph))
    K.blob(s, kc + Vector((0.06, -0.035, -0.08)), (0.085, 0.07, 0.085), I["scarf_s"], nu=8, nv=4)
    # two tails down the chest
    tails = []
    for x0, x1, z1, w0, w1 in ((kc.x - 0.05, kc.x - 0.13, 1.00, 0.17, 0.21), (kc.x + 0.12, kc.x + 0.19, 1.16, 0.15, 0.18)):
        path, nrm, wid = [], [], []
        for k in range(8):
            f = k / 7
            z = (kc.z - 0.06) + (z1 - (kc.z - 0.06)) * f
            x = x0 + (x1 - x0) * f + 0.02 * math.sin(PI * f * 1.5)
            loc, n = ray_surface(bvh, Vector((x, 0, z)), -Y)
            off = 0.055 if k else 0.09
            path.append(loc + n * off)
            nrm.append(n)
            wid.append(w0 + (w1 - w0) * f)
        K.ribbon(s, path, nrm, wid, 0.022, I["tail"], I["scarf_s"], K=3)
        tails.append((path, nrm, wid))
    # fringe
    for path, nrm, wid in tails:
        T = (path[-1] - path[-2]).normalized()
        _, N, B = K.frames(path, nrm)
        for k in range(6):
            q = path[-1] + B[-1] * (wid[-1] * (k / 5 - 0.5) * 0.9) - nrm[-1] * 0.011
            ln = 0.07 + 0.025 * ((k * 7) % 3) / 2
            K.tube(s, [q, q + T * ln * 0.5, q + T * ln + nrm[-1] * 0.01], [0.011, 0.009, 0.006], I["scarf_s"], count=4)
    return s


# -- cape and fur (v1b) -----------------------------------------------------------------------------------------
def build_cape(I):
    s = Sub()
    phis = [math.radians(a) for a in np.linspace(72, 218, 15)]
    nrows = 9
    rows = []
    for j in range(nrows):
        f = j / (nrows - 1)
        row = []
        for ph in phis:
            dx, dy = math.cos(ph), math.sin(ph)
            wr = max(0.0, -dx) ** 1.3  # weight towards the right side (-x)
            zb = 0.48 + 0.18 * wr + 0.4 * max(0.0, -math.sin(ph)) ** 1.2
            # profiles (radius, z) from the shoulder line down: back and over the arm
            back = [(0.47, 1.86), (0.58, 1.70), (0.62, 1.40), (0.66, 1.00), (0.72, 0.40)]
            arm = [(0.64, 1.88), (1.02, 1.90), (1.32, 1.74), (1.45, 1.45), (1.47, 1.05), (1.48, 0.60)]
            ztop = 1.87
            z = ztop + (zb - ztop) * f
            rb = np.interp(-z, [-q[1] for q in back], [q[0] for q in back])
            ra = np.interp(-z, [-q[1] for q in arm], [q[0] for q in arm])
            r = rb + (ra - rb) * wr
            # the cloth hangs a little away from the body lower down, with folds
            r *= 1 + 0.045 * f * math.sin(9 * ph + 0.5)
            r += 0.06 * f
            row.append(Vector((dx * r, dy * r * (0.95 if dy > 0 else 1.0), z)))
        rows.append(row)
    rows.reverse()
    K.shell(s, rows, 0.03, I["cape"], I["cape_in"], lambda p: Vector((p.x, p.y, 0.3)).normalized())
    return s, rows


def build_fur(I):
    s = Sub()
    path, rad = [], []
    for i in range(26):
        t = 2 * PI * i / 26
        x, y = K.se(t, 0.56, 0.43, 2.2)
        right = max(0.0, -math.cos(t))
        z = 1.82 + 0.03 * math.cos(t) ** 2 + 0.02 * math.sin(t)
        path.append(Vector((x, y + 0.02, z)))
        tuft = 1 + 0.10 * math.sin(7 * t) + 0.06 * math.sin(13 * t + 1)
        rad.append(((0.085 + 0.02 * right) * tuft, (0.13 + 0.06 * right) * tuft))
    start = len(s.co)
    K.tube(s, path, rad, I["fur"], count=8, closed_path=True, up=Z, mod=lambda t: 1 + 0.12 * abs(math.sin(2.5 * t)))
    rng = np.random.default_rng(5)
    for i in range(start, len(s.co)):
        p = s.co[i]
        d = Vector((p.x, p.y, (p.z - 1.83) * 1.5))
        if d.length > 1e-6:
            s.co[i] = p + d.normalized() * float(rng.uniform(-0.015, 0.045))
    return s


def build_brooch(I, cape_rows):
    s = Sub()
    top = cape_rows[-1]
    q = top[-1] + Vector((0.0, -0.08, -0.10))
    n = Vector((-0.45, -0.9, 0.1)).normalized()
    K.disc(s, q, n, Z, 0.075, 0.022, I["medal"], I["brass"], count=16, rows=3, metal=True, dome=0.02)
    K.blob(s, q + n * 0.035, (0.03, 0.03, 0.02), I["brass"], axes=axes_n(n), nu=8, nv=4, metal=True)
    # chain across the chest to the left collar
    e = Vector((0.36, -0.46, 1.62))
    pts = []
    for k in range(9):
        f = k / 8
        p = q.lerp(e, f) + Vector((0, -0.03 * math.sin(PI * f), -0.12 * math.sin(PI * f)))
        pts.append(p)
    for k in range(len(pts) - 1):
        K.tube(s, [pts[k], pts[k + 1]], 0.011, I["brass"], count=4, metal=True)
    K.disc(s, e + Vector((0, -0.01, 0)), Vector((0.2, -1, 0.15)), Z, 0.04, 0.015, I["brass"], I["brass"], count=10,
           rows=2, metal=True, dome=0.01)
    return s


# ---------------------------------------------------------------------------------------------------------------
# the outfit


def build_outfit(variant):
    K.reset_islands()
    I = islands(variant)
    P = {}
    torso = build_torso(I)
    bvh = BVHTree.FromPolygons([tuple(p) for p in torso.co], torso.faces)

    p = P["Koszula"] = Piece("Koszula")
    p.add(build_collar(I), rigid("UpperTorso"))
    both(p, build_cuff_left(I), rigid("LeftLowerArm"))

    p = P["Spodnie"] = Piece("Spodnie")
    seat, leg = build_trousers(I)
    p.add(seat, rigid("LowerTorso"))
    both(p, leg, leg_w("Left"))

    p = P["Przeszywanica"] = Piece("Przeszywanica")
    p.add(torso, torso_w)
    both(p, build_skirt_left(I), skirt_w("Left"))
    sl, _ = build_sleeve_left(I)
    both(p, sl, sleeve_w("Left"))
    both(p, build_elbow_left(I), sleeve_w("Left"))

    p = P["Buty"] = Piece("Buty")
    shaft, cuff, foot, sole, strap = build_boot_left(I)
    for sub in (shaft, cuff, strap):
        both(p, sub, boot_w("Left"))
    for sub in (foot, sole):
        both(p, sub, rigid("LeftFoot"))

    p = P["Pas"] = Piece("Pas")
    p.add(build_belt(I, variant, bvh), rigid("LowerTorso"))
    bald, bpath = build_baldric(I, bvh)
    p.add(bald, torso_w)
    p.add(build_buttons(I, bvh, bpath), torso_w)

    p = P["Naramiennik"] = Piece("Naramiennik")
    dome, herb, lames = build_pauldron(I)
    p.add(dome, pauldron_w)
    p.add(herb, pauldron_w)
    p.add(lames, rigid("LeftUpperArm"))

    p = P["Karwasze"] = Piece("Karwasze")
    both(p, build_bracer_left(I), rigid("LeftLowerArm"))

    if variant == "v1a":
        p = P["Szal"] = Piece("Szal")
        p.add(build_scarf(I, bvh), rigid("UpperTorso"))
    else:
        p = P["Peleryna"] = Piece("Peleryna")
        cape, rows = build_cape(I)
        p.add(cape, cape_w)
        p.add(build_fur(I), rigid("UpperTorso"))
        p.add(build_brooch(I, rows), rigid("UpperTorso"))
    return P, I


# ---------------------------------------------------------------------------------------------------------------
# painting


def edist(U, V, isl, flags):
    g = isl.gb or [isl.lo[0], isl.hi[0], isl.lo[1], isl.hi[1]]
    d = np.full(U.shape, 9.0)
    if "l" in flags:
        d = np.minimum(d, U - g[0])
    if "r" in flags:
        d = np.minimum(d, g[1] - U)
    if "b" in flags:
        d = np.minimum(d, V - g[2])
    if "t" in flags:
        d = np.minimum(d, g[3] - V)
    return d


def wrapd(U, u0, L):
    d = np.abs(U - u0)
    return np.minimum(d, np.minimum(np.abs(U - u0 - L), np.abs(U - u0 + L)))


def wear(col, U, V, isl, flags, width=0.08, tint="#9AA7AA", amount=0.55, seed=3):
    if not flags:
        return col
    d = edist(U, V, isl, flags)
    n = K.fbm(U, V, 14, 3, seed)
    m = K.sstep(width, 0.0, d) * K.sstep(0.35, 0.65, n + K.sstep(width, 0, d) * 0.3) * amount
    return K.lerp(col, C(tint) * (0.7 + 0.5 * n[..., None]), m)


def stitches(col, h, U, V, isl, flags, inset=0.022, color="#C9B68E", period=0.036):
    d = edist(U, V, isl, flags)
    g = isl.gb
    along = np.where(np.minimum(np.abs(U - g[0]), np.abs(g[1] - U)) < np.minimum(np.abs(V - g[2]), np.abs(g[3] - V)), V, U)
    m = (np.abs(d - inset) < 0.0055) & K.dash(along, period)
    col = np.where(m[..., None], C(color) * 0.92, col)
    hole = (np.abs(d - inset) < 0.009) & ~m
    col = np.where(hole[..., None], col * 0.82, col)
    h = np.where(m, h + 0.004, np.where(hole, h - 0.003, h))
    return col, h


def quilt(U, V, sp):
    a, b = (U + V) / sp, (U - V) / sp
    da = np.abs(a - np.round(a)) * sp / math.sqrt(2)
    db = np.abs(b - np.round(b)) * sp / math.sqrt(2)
    d = np.minimum(da, db)
    q = np.clip(d / (sp / (2 * math.sqrt(2))), 0, 1)
    return np.sin(q * PI / 2) ** 0.7, da, db


def st_gambeson(U, V, isl):
    p = isl.params
    base = C(p.get("base", STEELBLUE))
    sp = 0.25
    h, da, db = quilt(U, V, sp)
    hl, _, _ = quilt(U, V - 0.02, sp)
    tone = 0.66 + 0.40 * h + 0.22 * (h - hl)
    n = K.fbm(U, V, 5, 4, 1)
    fine = K.vnoise(U, V, 140, 2)
    col = base[None, None, :] * (tone * (0.9 + 0.2 * n) * (0.96 + 0.08 * fine))[..., None]
    # a warmer, faded tone on the tops of the puffs
    col = K.lerp(col, C("#56707A") * (0.85 + 0.3 * n[..., None]), (h ** 3) * 0.35)
    # grooves and thread stitches along the diamond lines
    groove = np.minimum(da, db) < 0.009
    col = np.where(groove[..., None], col * 0.55, col)
    th = C("#BDB49C")
    s1 = (da < 0.0045) & K.dash((U - V) / math.sqrt(2), 0.034)
    s2 = (db < 0.0045) & K.dash((U + V) / math.sqrt(2), 0.034)
    col = np.where((s1 | s2)[..., None], th * (0.75 + 0.2 * n[..., None]), col)
    hgt = 0.022 * h
    L = isl.gb[1] - isl.gb[0]
    if "front_u" in p:
        du = wrapd(U, p["front_u"], L)
        pl = du < 0.05
        col = np.where(pl[..., None], base * (0.80 + 0.12 * n[..., None]) * (0.97 + 0.06 * fine[..., None]), col)
        hgt = np.where(pl, 0.014 + 0.004 * np.cos(du / 0.05 * PI / 2), hgt)
        st = (np.abs(du - 0.04) < 0.005) & K.dash(V, 0.034)
        col = np.where(st[..., None], th * 0.85, col)
        edge = np.abs(du - 0.05) < 0.006
        col = np.where(edge[..., None], col * 0.6, col)
    for su in p.get("seams", []):
        du = wrapd(U, su, L)
        col = np.where((du < 0.008)[..., None], col * 0.5, col)
        hgt = np.where(du < 0.008, hgt * 0.2, hgt)
        st = (np.abs(du - 0.02) < 0.004) & K.dash(V, 0.03)
        col = np.where(st[..., None], th * 0.8, col)
    if p.get("collar"):
        cv = p["collar_v"]
        band = V > cv - 0.02
        col = np.where(band[..., None], C(LEATHER_D) * (0.85 + 0.3 * n[..., None]), col)
        hgt = np.where(band, 0.02, hgt)
    if p.get("hem"):
        # leather binding on the hem and the slits, dirt towards the hem
        d = edist(U, V, isl, "blr")
        col = col * (0.80 + 0.20 * K.sstep(0.0, 0.5, V - isl.gb[2]))[..., None]
        col = wear(col, U, V, isl, "blr", 0.12, "#7E9198", 0.5)
        band = d < 0.045
        lc = C(LEATHER_D) * (0.85 + 0.35 * K.fbm(U, V, 30, 3, 7)[..., None])
        lc = K.lerp(lc, C("#7A6650"), K.sstep(0.012, 0.0, d) * 0.7)
        col = np.where(band[..., None], lc, col)
        hgt = np.where(band, 0.024 + 0.006 * K.sstep(0.045, 0.02, d), hgt)
        st = (np.abs(d - 0.028) < 0.005) & K.dash(np.where(np.abs(V - isl.gb[2]) < 0.06, U, V), 0.032)
        col = np.where(st[..., None], C("#C9B68E"), col)
    return col, hgt


def st_sleeve(U, V, isl):
    p = isl.params
    base = C(p.get("base", STEELBLUE))
    sp = 0.15
    f = V / sp
    dv = np.abs(f - np.round(f)) * sp
    h = np.sin(np.clip(dv / (sp / 2), 0, 1) * PI / 2) ** 0.7
    fl = (V - 0.02) / sp
    hl = np.sin(np.clip(np.abs(fl - np.round(fl)) * sp / (sp / 2), 0, 1) * PI / 2) ** 0.7
    n = K.fbm(U, V, 5, 4, 4)
    fine = K.vnoise(U, V, 140, 5)
    tone = 0.66 + 0.40 * h + 0.2 * (h - hl)
    col = base[None, None, :] * (tone * (0.9 + 0.2 * n) * (0.96 + 0.08 * fine))[..., None]
    col = K.lerp(col, C("#56707A") * (0.85 + 0.3 * n[..., None]), (h ** 3) * 0.3)
    col = np.where((dv < 0.008)[..., None], col * 0.55, col)
    st = (dv < 0.0045) & K.dash(U, 0.034)
    col = np.where(st[..., None], C("#BDB49C") * 0.8, col)
    hgt = 0.02 * h
    L = isl.gb[1] - isl.gb[0]
    du = wrapd(U, p.get("seam_u", 0), L)
    col = np.where((du < 0.008)[..., None], col * 0.5, col)
    st = (np.abs(du - 0.02) < 0.004) & K.dash(V, 0.03)
    col = np.where(st[..., None], C("#BDB49C") * 0.8, col)
    # leather cuff binding at the wrist end
    ve = p.get("v_end", isl.gb[2] + 0.05)
    band = V < ve + 0.05
    col = np.where(band[..., None], C(LEATHER_D) * (0.85 + 0.35 * K.fbm(U, V, 30, 3, 8)[..., None]), col)
    hgt = np.where(band, 0.02, hgt)
    st = (np.abs(V - (ve + 0.025)) < 0.005) & K.dash(U, 0.03)
    col = np.where(st[..., None], C("#C9B68E"), col)
    col = wear(col, U, V, isl, "", 0.1)
    return col, hgt


def st_lining(U, V, isl):
    n = K.fbm(U, V, 8, 3, 9)
    h, da, db = quilt(U, V, 0.25)
    col = C("#8E8676")[None, None, :] * (0.75 + 0.25 * h + 0.1 * n)[..., None]
    return col, 0.008 * h


def st_linen(U, V, isl):
    p = isl.params
    base = C("#A9A293") if p.get("dark") else C(LINEN)
    n = K.fbm(U, V, 7, 4, 11)
    weave = 0.5 + 0.25 * (np.sin(2 * PI * U / 0.014) + np.sin(2 * PI * V / 0.014))
    col = base[None, None, :] * (0.86 + 0.14 * n + 0.05 * weave)[..., None]
    col = K.lerp(col, C("#8F8676"), K.sstep(0.55, 0.8, K.fbm(U, V, 4, 3, 12)) * 0.35)
    hgt = 0.002 * weave
    if p.get("frill"):
        fold = 0.5 + 0.5 * np.sin(U * 2 * PI / 0.24)
        col = col * (0.82 + 0.25 * fold)[..., None]
        hgt = hgt + 0.01 * fold
    if p.get("stitch"):
        col, hgt = stitches(col, hgt, U, V, isl, p["stitch"], 0.02, "#7C6E5C", 0.03)
    col = wear(col, U, V, isl, p.get("edges", ""), 0.05, "#E4DFD2", 0.4)
    return col, hgt


def st_wool(U, V, isl):
    p = isl.params
    base = C("#26324E")
    n = K.fbm(U, V, 5, 4, 13)
    tw = np.sin(2 * PI * (U + V) / 0.028)
    col = base[None, None, :] * (0.82 + 0.3 * n + 0.05 * tw)[..., None]
    col = K.lerp(col, C("#3B4766"), K.sstep(0.5, 0.75, K.fbm(U, V, 3, 3, 14)) * 0.4)
    hgt = 0.002 * tw
    L = isl.gb[1] - isl.gb[0]
    for su in (0.0, L * 0.5):
        du = wrapd(U, su, L)
        col = np.where((du < 0.007)[..., None], col * 0.55, col)
        st = (np.abs(du - 0.018) < 0.004) & K.dash(V, 0.03)
        col = np.where(st[..., None], C("#8D8A86"), col)
    if p.get("knee"):
        kv, fu = p["knee_v"], p["front_u"]
        du = wrapd(U, fu, L)
        g = np.exp(-((V - kv) / 0.16) ** 2 - (du / 0.22) ** 2)
        col = K.lerp(col, C("#56607A"), g * 0.45 * (0.6 + 0.6 * n))
        # a darned patch just above the knee, off centre
        pu, pv = fu + 0.10, kv + 0.17
        inside = (np.abs(U - pu) < 0.085) & (np.abs(V - pv) < 0.075)
        pc = C("#4A4D58") * (0.85 + 0.3 * K.fbm(U, V, 20, 3, 15)[..., None])
        col = np.where(inside[..., None], pc, col)
        dd = np.minimum(0.085 - np.abs(U - pu), 0.075 - np.abs(V - pv))
        st = inside & (np.abs(dd - 0.012) < 0.0045) & K.dash(U + V, 0.028)
        col = np.where(st[..., None], C("#B9AE92"), col)
        hgt = np.where(inside, hgt + 0.004, hgt)
    return col, hgt


def st_leather(U, V, isl):
    p = isl.params
    base, base2 = C(p.get("base", LEATHER_D)), C(p.get("base2", LEATHER_D))
    n = K.fbm(U, V, 7, 4, 21)
    grain = K.vnoise(U, V, 110, 22)
    col = K.lerp(base[None, None, :] * np.ones(U.shape + (3,)), base2, n * 0.9)
    col = col * (0.88 + 0.22 * n + 0.07 * grain)[..., None]
    hgt = 0.002 * grain
    sc = np.abs(K.fbm(U, V, 9, 2, 23) - 0.5) < 0.006
    col = np.where(sc[..., None], col * 1.35, col)
    if p.get("creases"):
        wv = np.sin(2 * PI * (V + 0.025 * np.sin(U * 17)) / 0.085)
        cm = (wv > 0.9) & (K.fbm(U, V, 4, 2, 24) > 0.45)
        col = np.where(cm[..., None], col * 0.62, col)
        hgt = np.where(cm, hgt - 0.006, hgt)
        hl = (wv > 0.55) & (wv < 0.8)
        col = np.where(hl[..., None], col * 1.12, col)
    if p.get("tool"):
        a, b = (U + V) / 0.09, (U - V) / 0.09
        d = np.minimum(np.abs(a - np.round(a)), np.abs(b - np.round(b))) * 0.09 / math.sqrt(2)
        m = d < 0.004
        col = np.where(m[..., None], col * 0.6, col)
        hgt = np.where(m, hgt - 0.004, hgt)
    if p.get("seam_back"):
        L = isl.gb[1] - isl.gb[0]
        du = wrapd(U, L * 0.25, L)
        col = np.where((du < 0.007)[..., None], col * 0.6, col)
        st = (np.abs(du - 0.017) < 0.004) & K.dash(V, 0.03)
        col = np.where(st[..., None], C("#B7A27A"), col)
    flags = p.get("edges", "")
    if flags:
        d = edist(U, V, isl, flags)
        col = K.lerp(col, col * 1.55 + 0.03, K.sstep(0.02, 0.0, d) * 0.8)
        hgt = hgt + 0.006 * K.sstep(0.0, 0.03, d)
    if p.get("stitch"):
        col, hgt = stitches(col, hgt, U, V, isl, p["stitch"], 0.022 if p.get("base") != LEATHER_L else 0.02)
    return np.clip(col, 0, 1), hgt


def st_suede(U, V, isl):
    p = isl.params
    n = K.fbm(U, V, 9, 4, 31)
    fine = K.vnoise(U, V, 160, 32)
    col = C("#6D5E4B")[None, None, :] * (0.8 + 0.3 * n + 0.1 * fine)[..., None]
    d = edist(U, V, isl, "b")
    col = K.lerp(col, C("#8A7A63"), K.sstep(0.03, 0.0, d) * 0.7)
    col, hgt = stitches(col, 0.002 * fine, U, V, isl, "b", 0.03, "#2F2219", 0.03)
    return col, hgt


def st_sole(U, V, isl):
    n = K.fbm(U, V, 9, 3, 41)
    col = C("#241A14")[None, None, :] * (0.85 + 0.35 * n)[..., None]
    return col, 0.0 * n


def st_metal(U, V, isl, base, hi, lo, dark=False):
    p = isl.params
    g = isl.gb or [isl.lo[0], isl.hi[0], isl.lo[1], isl.hi[1]]
    vn = (V - g[2]) / max(1e-3, g[3] - g[2])
    if p.get("up", 1) < 0:
        vn = 1 - vn
    if p.get("hammer"):
        streak = 0.5 + 0.5 * (K.fbm(U, V, 9, 2, 51) - 0.5) + 0.25 * (K.vnoise(U, V, 24, 55) - 0.5)
    else:
        streak = K.fbm(U * 1.0, V * 0.06, 30, 3, 51)
    n = K.fbm(U, V, 6, 4, 52)
    col = base[None, None, :] * (0.76 + 0.26 * streak + 0.12 * n)[..., None]
    # painted reflection band and a lighter top
    col = col * (0.9 + 0.22 * vn + 0.18 * np.exp(-((vn - 0.66) / 0.09) ** 2))[..., None]
    grime = K.sstep(0.55, 0.8, K.fbm(U, V, 4, 3, 53))
    col = K.lerp(col, lo, grime * 0.22)
    sc = np.abs(K.fbm(U, V, 12, 2, 54) - 0.5) < 0.0022
    col = np.where(sc[..., None], np.minimum(col * 1.18, 1), col)
    hgt = np.zeros(U.shape)
    if p.get("radial"):
        r = np.sqrt((U - p["radial"]) ** 2 + (V - p["radial"]) ** 2)
        col = col * (1.06 - 0.12 * K.sstep(0.2, 0.6, r))[..., None]
        col = K.lerp(col, hi, np.exp(-((r - 0.47) / 0.045) ** 2) * 0.35)
        col = K.lerp(col, lo, np.exp(-((r - 0.57) / 0.015) ** 2) * 0.5)
    flags = p.get("edges", "")
    if flags:
        d = edist(U, V, isl, flags)
        col = K.lerp(col, hi, K.sstep(0.022, 0.004, d) * 0.85)
        groove = (d > 0.03) & (d < 0.04)
        col = np.where(groove[..., None], col * 0.65, col)
        hgt = 0.006 * K.sstep(0.035, 0.022, d) - 0.003 * groove
    if dark:
        col = col * 0.45
    return np.clip(col, 0, 1), hgt


def st_steel(U, V, isl):
    return st_metal(U, V, isl, C("#7C838B"), C("#DCE0E5"), C("#3E4247"), isl.params.get("dark", False))


def st_brass(U, V, isl):
    return st_metal(U, V, isl, C(BRASS), C("#EBCB86"), C("#5E4622"))


def st_iron(U, V, isl):
    return st_metal(U, V, isl, C("#5E6268"), C("#A3A8AE"), C("#2C2E31"))


def st_grip(U, V, isl):
    wrap = np.sin(2 * PI * (V * 1.0 + U * 0.6) / 0.03)
    n = K.fbm(U, V, 10, 3, 61)
    col = C("#3A2A1E")[None, None, :] * (0.7 + 0.35 * (wrap > 0) + 0.2 * n)[..., None]
    return col, 0.004 * (wrap > 0)


def herb_inside(U, V, w, h):
    x, y = U - w, V - h
    t = np.clip(-y / h, 0, 1)
    fw = np.where(y < 0, w * (1 - t ** 1.5), w)
    return np.abs(x) < fw, np.minimum(fw - np.abs(x), h - y)


def st_herb(U, V, isl):
    p = isl.params
    w, h = p["w"], p["h"]
    inside, d = herb_inside(U, V, w, h)
    n = K.fbm(U, V, 12, 3, 71)
    col = C(NAVY)[None, None, :] * (0.85 + 0.35 * n)[..., None]
    # faint diaper pattern on the field
    a, b = (U + V) / 0.06, (U - V) / 0.06
    dd = np.minimum(np.abs(a - np.round(a)), np.abs(b - np.round(b)))
    col = np.where((dd < 0.06)[..., None], col * 1.25, col)
    border = d < 0.022
    bc, _ = st_metal(U, V, isl, C(BRASS), C("#EBCB86"), C("#5E4622"))
    col = np.where((border | ~inside)[..., None], bc, col)
    hgt = np.where(border | ~inside, 0.006, 0.0)
    return col, hgt


def st_medal(U, V, isl):
    bc, _ = st_metal(U, V, isl, C(BRASS), C("#EBCB86"), C("#5E4622"))
    r = np.sqrt((U - 0.085) ** 2 + (V - 0.085) ** 2)
    ring = (np.abs(r - 0.068) < 0.006)
    col = np.where(ring[..., None], bc * 0.6, bc)
    inner = r < 0.06
    col = np.where(inner[..., None], K.lerp(col, C(NAVY), 0.75), col)
    return col, 0.004 * (r < 0.074)


def st_scarf(U, V, isl):
    p = isl.params
    base = C(RED)
    n = K.fbm(U, V, 5, 4, 81)
    rib = np.sin(2 * PI * U / 0.024)
    knit = np.sin(2 * PI * (V / 0.02 + 0.25 * np.abs(np.sin(PI * U / 0.024))))
    col = base[None, None, :] * (0.80 + 0.28 * n + 0.03 * rib + 0.025 * knit)[..., None]
    folds = K.fbm(U * 0.4, V * 1.0, 4, 3, 82)
    wrapf = np.sin(2 * PI * (U * 0.9 + V) / 0.34 + 2.0 * folds)
    col = col * (0.80 + 0.22 * folds + 0.13 * wrapf)[..., None]
    hgt = 0.01 * wrapf
    col = K.lerp(col, C("#C0654B"), K.sstep(0.62, 0.85, n) * 0.3)
    hgt = hgt + 0.002 * rib + 0.002 * knit
    if p.get("stripes"):
        ve = isl.gb[3]
        for off, w, c in ((0.07, 0.022, LINEN), (0.11, 0.012, NAVY), (0.135, 0.012, LINEN)):
            m = np.abs(V - (ve - off)) < w / 2
            col = np.where(m[..., None], C(c) * (0.8 + 0.25 * n[..., None]), col)
        col = wear(col, U, V, isl, "lr", 0.03, "#C97A62", 0.5)
    return np.clip(col, 0, 1), hgt


def st_fur(U, V, isl):
    # strands run across the roll (along u), clumps along it
    s1 = K.vnoise(U * 0.10, V * 1.0, 95, 91)
    s2 = K.vnoise(U * 0.10, V * 1.0, 40, 92)
    cl = K.fbm(U, V, 6, 3, 93)
    t = np.clip(0.55 * s1 + 0.45 * s2 + 0.3 * (cl - 0.5), 0, 1)
    col = K.lerp(C("#2E241D"), C("#B8A386"), t ** 1.6)
    col = K.lerp(col, C("#6B6154"), K.sstep(0.5, 0.8, cl) * 0.35)
    return col, 0.02 * t


def st_cape(U, V, isl):
    n = K.fbm(U, V, 5, 4, 101)
    tw = np.sin(2 * PI * (U - V) / 0.03)
    col = C("#24314F")[None, None, :] * (0.8 + 0.3 * n + 0.05 * tw)[..., None]
    folds = 0.5 + 0.5 * np.sin(U * 2 * PI / 0.32)
    col = col * (0.85 + 0.2 * folds)[..., None]
    hgt = 0.002 * tw
    # embroidered border along the hem: red band, brass zigzag, dots
    d = edist(U, V, isl, "b")
    band = d < 0.11
    col = np.where(band[..., None], C("#7A2E22") * (0.85 + 0.3 * n[..., None]), col)
    zig = 0.055 + 0.028 * (4 * np.abs(np.mod(U / 0.11, 1) - 0.5) - 1)
    zm = band & (np.abs(d - zig) < 0.007)
    dot = band & ((np.mod(U, 0.11) / 0.11 - 0.5) ** 2 * 0.0121 + (d - 0.055) ** 2 < 0.012 ** 2)
    col = np.where((zm | dot)[..., None], C("#D8B25E"), col)
    for e in (0.012, 0.098):
        m = np.abs(d - e) < 0.004
        col = np.where(m[..., None], C("#D8B25E") * 0.85, col)
    hgt = np.where(zm | dot, hgt + 0.004, hgt)
    col = wear(col, U, V, isl, "b", 0.03, "#9A6C5A", 0.4)
    return col, hgt


def st_cape_in(U, V, isl):
    n = K.fbm(U, V, 6, 4, 111)
    col = C("#8E3B2A")[None, None, :] * (0.8 + 0.3 * n)[..., None]
    return col, 0.0 * n


def st_horn(U, V, isl):
    g = isl.gb
    vn = (V - g[2]) / max(1e-3, g[3] - g[2])
    n = K.fbm(U, V, 8, 4, 121)
    rings_ = np.sin(2 * PI * V / 0.025)
    col = K.lerp(C("#3E2C1F"), C("#DCCDAE"), K.sstep(0.05, 0.6, vn)[..., None] * np.ones(3))
    col = col * (0.85 + 0.25 * n + 0.05 * rings_)[..., None]
    return col, 0.002 * rings_


STYLES = {
    "gambeson": st_gambeson, "sleeve": st_sleeve, "lining": st_lining, "linen": st_linen, "wool": st_wool,
    "leather": st_leather, "suede": st_suede, "sole": st_sole, "steel": st_steel, "brass": st_brass,
    "iron": st_iron, "grip": st_grip, "herb": st_herb, "medal": st_medal, "scarf": st_scarf, "fur": st_fur,
    "cape": st_cape, "cape_in": st_cape_in, "horn": st_horn,
}


def paint(isls):
    col = np.ones((K.ATLAS, K.ATLAS, 3)) * np.array([0.35, 0.33, 0.31])
    hgt = np.zeros((K.ATLAS, K.ATLAS))
    nrm = np.zeros((K.ATLAS, K.ATLAS, 3))
    nrm[..., 2] = 1.0
    for isl in isls:
        if isl.rect is None:
            continue
        x0, y0, w, h = isl.rect
        s = isl.scale
        xs = (np.arange(w) + 0.5 - K.PAD) / s
        ys = (np.arange(h) + 0.5 - K.PAD) / s
        A, B = np.meshgrid(xs, ys)
        if isl.rot:
            U, V = B + isl.lo[0], A + isl.lo[1]
        else:
            U, V = A + isl.lo[0], B + isl.lo[1]
        c, hh = STYLES[isl.style](U, V, isl)
        c = np.broadcast_to(c, U.shape + (3,))
        col[y0:y0 + h, x0:x0 + w] = np.clip(c, 0, 1)
        hh = np.broadcast_to(hh, U.shape).astype(float)
        hgt[y0:y0 + h, x0:x0 + w] = hh
        gy, gx = np.gradient(hh)
        n = np.stack([-gx * s, -gy * s, np.ones_like(hh)], -1)
        n /= np.linalg.norm(n, axis=-1, keepdims=True)
        nrm[y0:y0 + h, x0:x0 + w] = n
    return col, nrm


def emblems(img, isls):
    """The lantern on the arms plate and the medallion, drawn over the painted atlas (PIL, image rows top-down)."""
    from PIL import ImageDraw, ImageFilter

    d = ImageDraw.Draw(img)

    def px(isl, u, v):
        x, y = K.atlas_px(isl, u, v)
        return (x, K.ATLAS - y)

    def lantern(isl, cx, cy, sz, body, glow, outline):
        def P(x, y):
            return px(isl, cx + x * sz, cy + y * sz)
        lw = max(1, int(sz * isl.scale * 0.06))
        # handle ring
        a, b = P(-0.22, 1.18), P(0.22, 0.80)
        d.ellipse([a[0], a[1], b[0], b[1]], outline=outline, width=lw + 1)
        # cap (roof)
        d.polygon([P(-0.42, 0.62), P(0.42, 0.62), P(0.22, 0.88), P(-0.22, 0.88)], fill=body, outline=outline)
        d.polygon([P(-0.48, 0.52), P(0.48, 0.52), P(0.42, 0.64), P(-0.42, 0.64)], fill=body, outline=outline)
        # glass body with the flame light
        d.polygon([P(-0.36, -0.42), P(0.36, -0.42), P(0.40, 0.52), P(-0.40, 0.52)], fill=glow, outline=outline)
        c0, c1 = P(-0.16, 0.25), P(0.16, -0.22)
        d.ellipse([c0[0], c0[1], c1[0], c1[1]], fill=(255, 236, 170))
        f0, f1 = P(-0.07, 0.14), P(0.07, -0.14)
        d.ellipse([f0[0], f0[1], f1[0], f1[1]], fill=(255, 250, 225))
        for x in (-0.14, 0.14):
            d.line([P(x, -0.42), P(x, 0.52)], fill=outline, width=lw)
        d.line([P(-0.38, 0.05), P(0.38, 0.05)], fill=outline, width=lw)
        # base
        d.polygon([P(-0.46, -0.42), P(0.46, -0.42), P(0.36, -0.58), P(-0.36, -0.58)], fill=body, outline=outline)
        d.polygon([P(-0.2, -0.58), P(0.2, -0.58), P(0.12, -0.72), P(-0.12, -0.72)], fill=body, outline=outline)

    herb = isls["herb"]
    w, h = herb.params["w"], herb.params["h"]
    lantern(herb, w, h * 1.02, h * 0.62, (196, 156, 82), (255, 179, 92), (58, 40, 18))
    # two small stars of the town either side (brass dots)
    for sx in (-1, 1):
        c = px(herb, w + sx * w * 0.62, h * 1.55)
        r = herb.scale * 0.017
        d.ellipse([c[0] - r, c[1] - r, c[0] + r, c[1] + r], fill=(214, 178, 94))
    medal = isls["medal"]
    lantern(medal, 0.085, 0.082, 0.05, (214, 178, 94), (255, 190, 110), (70, 50, 22))
    box = (herb.rect[0], K.ATLAS - herb.rect[1] - herb.rect[3], herb.rect[0] + herb.rect[2], K.ATLAS - herb.rect[1])
    img.paste(img.crop(box).filter(ImageFilter.GaussianBlur(0.6)), box[:2])
    return img


# ---------------------------------------------------------------------------------------------------------------
# build, bake, render


def skin_body(body):
    skin = bpy.data.materials.new("Skin")
    skin.use_nodes = True
    b = skin.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (*lclib.hex_rgb("#D9B596"), 1)
    b.inputs["Roughness"].default_value = 0.6
    for ob in body.parts.values():
        ob.data.materials.clear()
        ob.data.materials.append(skin)


def make(variant, templates, out):
    lclib.clear()
    body = cialo_b.build(templates)
    skin_body(body)
    P, I = build_outfit(variant)
    dens = K.pack(list(K.ISL.values()))
    print("%s: atlas density %.1f px/stud" % (variant, dens))
    placeholder = [bpy.data.materials.new("tmp0"), bpy.data.materials.new("tmp1")]
    objs = {name: K.to_object(pc, body.arm, placeholder) for name, pc in P.items()}
    tris = {name: sum(len(p.vertices) - 2 for p in ob.data.polygons) for name, ob in objs.items()}
    print("%s: triangles %d %s" % (variant, sum(tris.values()), tris))
    col, nrm = paint(K.ISL.values())
    ao = K.bake_ao(list(objs.values()), samples=24, distance=0.32)
    for isl in K.ISL.values():
        if isl.shared and isl.rect:
            x0, y0, w, h = isl.rect
            ao[y0:y0 + h, x0:x0 + w] = 1.0
    a = np.clip(ao, 0, 1) ** 0.9
    dirt = np.ones((K.ATLAS, K.ATLAS, 3)) * np.array([0.30, 0.25, 0.22])
    for isl in K.ISL.values():
        if isl.rect and isl.style in ("steel", "brass", "iron", "herb", "medal"):
            x0, y0, w, h = isl.rect
            dirt[y0:y0 + h, x0:x0 + w] = (0.24, 0.26, 0.29)
    col = col * (a[..., None] + (1 - a[..., None]) * dirt)
    from PIL import Image

    img = Image.fromarray((np.flipud(np.clip(col, 0, 1)) * 255).astype(np.uint8))
    img = emblems(img, K.ISL)
    cpath = os.path.join(out, "%s_atlas.png" % variant)
    npath = os.path.join(out, "%s_atlas_normal.png" % variant)
    img.save(cpath)
    Image.fromarray((np.flipud(nrm * 0.5 + 0.5) * 255).astype(np.uint8)).save(npath)
    mats = K.outfit_materials(cpath, npath, "SB_" + variant)
    for ob in objs.values():
        ob.data.materials.clear()
        for m in mats:
            ob.data.materials.append(m)
    return body, objs, tris


def sheet_render(body, out, variant, samples=24):
    from PIL import Image

    cam, key, warm = K.look_scene((300, 440), samples)
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = 6.4
    centre = Vector((0, 0, 0.55))
    rows = []
    for pose in ("rest", "walk"):
        body.pose(pose)
        row = []
        for view in ("front", "three", "side", "back"):
            yaw = math.radians(lclib.VIEWS[view][0])
            d = Vector((math.sin(yaw), -math.cos(yaw), 0.18)).normalized()
            K.aim(cam, centre, centre + d * 12)
            K.place_lights(key, warm, d, centre)
            row.append(K.shoot(os.path.join(out, "_t.png")))
        rows.append(row)
    body.pose("rest")
    w, h = rows[0][0].size
    im = Image.new("RGB", (w * 4, h * 2))
    for j, row in enumerate(rows):
        for i, t in enumerate(row):
            im.paste(t, (i * w, j * h))
    p = os.path.join(out, "%s_widoki.png" % variant)
    im.save(p)
    return p


def close_render(body, out, variant, samples=32):
    from PIL import Image

    cam, key, warm = K.look_scene((620, 760), samples)
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = 2.55
    centre = Vector((0.0, 0, 1.0))
    tiles = []
    for yaw in (36.0, -150.0):
        y = math.radians(yaw)
        d = Vector((math.sin(y), -math.cos(y), 0.22)).normalized()
        K.aim(cam, centre, centre + d * 12)
        K.place_lights(key, warm, d, centre)
        tiles.append(K.shoot(os.path.join(out, "_t.png")))
    im = Image.new("RGB", (tiles[0].width * 2, tiles[0].height))
    for i, t in enumerate(tiles):
        im.paste(t, (i * t.width, 0))
    p = os.path.join(out, "%s_zblizenie.png" % variant)
    im.save(p)
    return p


def player_render(body, out, variant, samples=24):
    from PIL import Image

    cam, key, warm = K.look_scene((800, 500), samples)
    cam.data.type = "PERSP"
    cam.data.sensor_fit = "VERTICAL"
    cam.data.angle = math.radians(70)
    # cobbled ground
    bpy.ops.mesh.primitive_plane_add(size=600, location=(0, 0, G - 0.01))
    gr = bpy.context.active_object
    m = bpy.data.materials.new("ground")
    m.use_nodes = True
    nt = m.node_tree
    bs = nt.nodes.get("Principled BSDF")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    nt.links.new(tc.outputs["Object"], vor.inputs["Vector"])
    vor.inputs["Scale"].default_value = 0.75
    vor.feature = "DISTANCE_TO_EDGE"
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.02
    ramp.color_ramp.elements[0].color = (0.03, 0.033, 0.036, 1)
    ramp.color_ramp.elements[1].position = 0.08
    ramp.color_ramp.elements[1].color = (0.10, 0.105, 0.11, 1)
    nt.links.new(vor.outputs["Distance"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bs.inputs["Base Color"])
    bs.inputs["Roughness"].default_value = 0.9
    gr.data.materials.append(m)
    body.pose("walk")
    tiles = []
    centre = Vector((0, 0, 0.3))
    for yaw in (180.0 - 25.0, 30.0):
        y = math.radians(yaw)
        el = math.radians(35)
        d = Vector((math.sin(y) * math.cos(el), -math.cos(y) * math.cos(el), math.sin(el)))
        K.aim(cam, centre, centre + d * 35)
        K.place_lights(key, warm, d, centre)
        # the warm light: a lantern a few studs off, its pool on the figure
        side = Vector((-d.y, d.x, 0)).normalized()
        K.aim(warm, centre, centre - side * 5 + Vector((0, 0, 6)))
        warm.data.energy = 1400
        warm.data.size = 4.0
        tiles.append(K.shoot(os.path.join(out, "_t.png")))
    body.pose("rest")
    W, H = tiles[0].size
    im = Image.new("RGB", (W * 2, H + 260), (30, 32, 36))
    for i, t in enumerate(tiles):
        im.paste(t, (i * W, 0))
        crop = t.crop((W // 2 - 65, H // 2 - 65, W // 2 + 65, H // 2 + 65)).resize((260, 260), Image.NEAREST)
        im.paste(crop, (i * W + W // 2 - 130, H))
    p = os.path.join(out, "%s_kamera_gracza.png" % variant)
    im.save(p)
    bpy.data.objects.remove(gr, do_unlink=True)
    return p


def export_glb(body, objs, path):
    bpy.ops.object.select_all(action="DESELECT")
    for ob in list(objs.values()) + [body.arm]:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = body.arm
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, export_animations=False)
    return os.path.getsize(path)


def main():
    import argparse

    ap = argparse.ArgumentParser()
    ap.add_argument("--templates", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--variant", default="v1a,v1b")
    ap.add_argument("--only", default="sheet,close,player,glb")
    ap.add_argument("--samples", type=int, default=24)
    args = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else None)
    os.makedirs(args.out, exist_ok=True)
    templates = args.templates.rstrip("/") + "/"
    only = set(args.only.split(","))
    for v in args.variant.split(","):
        body, objs, tris = make(v, templates, args.out)
        if "glb" in only:
            size = export_glb(body, objs, os.path.join(args.out, "%s_straznik_bramy.glb" % v))
            print("%s: GLB %.0f KB" % (v, size / 1024))
        if "sheet" in only:
            print(sheet_render(body, args.out, v, args.samples))
        if "close" in only:
            print(close_render(body, args.out, v, max(args.samples, 28)))
        if "player" in only:
            print(player_render(body, args.out, v, args.samples))


if __name__ == "__main__":
    main()
