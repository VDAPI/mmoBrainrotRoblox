"""Outfit "Strażnik Bramy" (postac.straznik_bramy v3): the Vaelthorn gate guard, Warrior starter/mid outfit, on body
B v2 (cialo_b: chest 1.60, shoulders 1.67, longer legs and forearms, soles at -2.123).

Signature (reads from the player camera, which looks from behind): a dark red half-cape on the left shoulder with a
brass zigzag binding and a wolf-fur collar, ONE dark steel pauldron with the city's arms (a brass lantern on red),
a quilted gambeson in diamonds, a red wool scarf round the neck.

v3 (critic R01 on v2b, director: v2b is the base):
- fur: 40 % thicker roll, a ragged edge of 10 hanging tufts, dark roots (#3E3126) and painted strands that fall;
- cape: folds 0.16 deep (v2 0.085), the hem 0.7 longer at the back than by the arm, its own bone "Cape" (a hinge
  across the back at the shoulder blades) that swings the lower part back (walk 10 deg, run 16 deg); its top comes
  forward over the shoulder under the pauldron (the dome is lifted in one smooth lobe over the cloth, the cloth under
  it moves with the dome's weights), a front corner (flap with the brass binding) comes out from under the fur on the
  chest and reads from the front; a step darker red #8A3A28;
- steel: pauldron and lames #6E747B, a 1 px bright edge, crest twice as high, the dome 25 % darker towards its rim,
  a brass rolled rim (a warm glint against the grey cobbles); bracers #8C9298 a step dimmer, linen cuffs half as long
  in #B8AE98;
- gambeson: sleeves 10 % slimmer and channel-quilted (vertical tubes, not the body's diamonds), shoulders narrower
  where body B leaves room, a 0.15 dark brown band (#3B2A1F) with a red piping on the skirt's hem; trousers #5F5242;
- the AO of the separate layers (belt and baldric, scarf, cape, pauldron, bracers) is not baked into the base
  layers' islands (a layer taken off leaves no shadow);
- at the back: a canteen in a leather cover and a gate horn on the baldric at the right hip, clear of the cape.

Layers (each its own object, skinned to body B's armature, so they can be cut into Roblox layers later):
  Koszula      linen shirt: collar ring and short frilled cuffs
  Spodnie      warm brown wool trousers (seat + legs, a darned knee patch painted)
  Przeszywanica gambeson: body (front panel its own denser island), split skirt with front flaps (left/right halves
               follow their leg), channel-quilted sleeves with a set-in crown, leather elbow patches, brass buttons
  Buty         tall riding boots (cut lower behind the knee) with a turned-down cuff, sole and heel, ankle straps
  Pas          wide belt with brass buckle and tail, painted studs, baldric (left shoulder -> right hip), medallion,
               a pouch, a ring with two gate keys, dagger in a sheath, canteen, gate horn
  Naramiennik  pauldron: crested dome, three lames, rolled rims, rivets, the arms plate
  Karwasze     steel bracers with rolled rims, rivets, two leather straps with buckles each
  Szal         scarf roll, knot, two tails with stripes and fringe
  Peleryna     half-cape on the left shoulder (bone "Cape" for its lower part) and the fur collar with tufts

Texture: one 1024 atlas painted from each island's stud coordinates (straznik_bramy_kit), AO baked in Cycles (base
layers without the outer layers as occluders), a normal map from the same height functions. `--only check` prints
the poke-through test (walk and a running stride) and writes it to --report (JSON).

CLI: /tmp/bpyenv/bin/python -I tools/postac/stroje/straznik_bramy.py --templates DIR --out DIR [--variant v3]
     [--only check,glb,sheet,close,player] [--report FILE]   (the atlas PNGs are written by every baked run)
v1 / v2 (v2a scarf, v2b half-cape) are in the git history of this file.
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
from mathutils import Matrix, Vector  # noqa: E402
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
STEEL, BRASS, SILVER = "#8C9298", "#B08A4A", "#C9CED6"
BOOT, BOOT2 = "#2C2018", "#3A2A1E"  # boots a step darker than the trousers' brown
STEEL_D = "#6E747B"  # v3: the pauldron and its lames (darker than the bracers: reads against the grey cobbles)
TROUSER = "#5F5242"  # v3: warm brown wool, apart from the near-black boots and the dark belt
CAPE_RED = "#8A3A28"  # v3: the cape a step darker than the scarf's #A2442F
CUFF = "#B8AE98"  # v3: the shirt's cuffs, dimmed linen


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
        lo = smooth(0.95, 0.67, p.z)
        return {side + "UpperArm": 1 - lo, side + "LowerArm": lo}
    return f


def leg_w(side):
    def f(p):
        up = smooth(-0.10, 0.12, p.z)
        lo = smooth(-0.86, -1.14, p.z)
        return {"LowerTorso": up, side + "UpperLeg": (1 - up) * (1 - lo), side + "LowerLeg": (1 - up) * lo}
    return f


def boot_w(side):
    def f(p):
        k = smooth(-1.74, -1.88, p.z)
        return {side + "Foot": k, side + "LowerLeg": 1 - k}
    return f


def pauldron_w(p):
    k = 0.6 * smooth(0.95, 1.40, p.x)
    return {"UpperTorso": 1 - k, "LeftUpperArm": k}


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
    """Densities: what the player camera sees most (the gambeson's front, the pauldron, its arms plate) gets more
    texels per stud; hidden or tiny swatches less."""
    I = {}
    I["torso"] = island("torso", "gambeson", 1.0, base=STEELBLUE, collar=True)
    I["torso_f"] = island("torso_f", "gambeson", 1.45)
    I["torso_f"].params = I["torso"].params
    I["skirt"] = island("skirt", "gambeson", 1.1, base=STEELBLUE, edges="blr", hem=True)
    I["sleeve"] = island("sleeve", "gambeson", 1.0, base=STEELBLUE, edges="b", sleeve=True, channels=0.105)
    I["lining"] = island("lining", "lining", 0.3, shared=True)
    I["elbow"] = island("elbow", "leather", 1.5, base=LEATHER_L, base2="#4E4234", edges="lrbt", stitch="lrbt")
    I["collar"] = island("collar", "linen", 1.1, edges="t", stitch="t")
    I["cuff"] = island("cuff", "linen", 1.1, edges="b", stitch="b", frill=True, base=CUFF)
    I["linen_in"] = island("linen_in", "linen", 0.3, shared=True, dark=True)
    I["seat"] = island("seat", "wool", 0.4)
    I["leg"] = island("leg", "wool", 0.8, knee=True)
    I["boot"] = island("boot", "leather", 0.9, base=BOOT, base2=BOOT2, creases=True, edges="", seam_back=True,
                       mud="foot")
    I["shaft"] = island("shaft", "leather", 0.9, base=BOOT, base2=BOOT2, creases=True, edges="t",
                        seam_back=True, mud="shaft")
    I["bootcuff"] = island("bootcuff", "suede", 1.1, base=LEATHER_L, edges="b", stitch="b")
    I["sole"] = island("sole", "sole", 0.6)
    I["leather_in"] = island("leather_in", "leather", 0.25, shared=True, base="#2A1E16", base2="#33261C", edges="")
    I["belt"] = island("belt", "leather", 1.3, base=LEATHER_D, base2="#4B3626", edges="lr", stitch="lr", studs=True)
    I["baldric"] = island("baldric", "leather", 1.2, base=LEATHER_L, base2="#6E604D", edges="lr", stitch="lr")
    I["strap"] = island("strap", "leather", 1.1, shared=True, base="#4A3A2B", base2="#5A4836", edges="lr", stitch="lr")
    I["pouch"] = island("pouch", "leather", 1.3, base=LEATHER_L, base2="#6A5B47", edges="", seam_back=True,
                        shared=True)
    I["flap"] = island("flap", "leather", 1.4, base=LEATHER_D, base2="#4B3626", edges="lrt", stitch="lrt",
                       shared=True, tool=True)
    I["sheath"] = island("sheath", "leather", 1.4, base="#2E2119", base2="#3E2D20", edges="", tool=True)
    I["grip"] = island("grip", "grip", 1.0, shared=True)
    I["paul"] = island("paul", "steel", 1.7, up=1, hammer=True, radial=0.7, base=STEEL_D)
    I["lame"] = island("lame", "steel", 1.4, edges="tb", up=1, scratches=True, base=STEEL_D)
    I["steel_in"] = island("steel_in", "steel", 0.25, shared=True, dark=True)
    I["bracer"] = island("bracer", "steel", 1.3, edges="lrtb", up=1, scratches=True, dim=0.86)
    I["herb"] = island("herb", "herb", 3.4, norot=True)
    I["medal"] = island("medal", "medal", 2.6, norot=True)
    I["brass"] = island("brass", "brass", 1.2, shared=True)
    I["steel_s"] = island("steel_s", "steel", 1.0, shared=True, base="#767C83")
    I["iron"] = island("iron", "iron", 1.0, shared=True)
    I["scarf"] = island("scarf", "scarf", 1.2)
    I["tail"] = island("tail", "scarf", 1.5, stripes=True, edges="lr")
    I["scarf_s"] = island("scarf_s", "scarf", 0.8, shared=True)
    I["fur"] = island("fur", "fur", 1.0)
    I["tuft"] = island("tuft", "tuft", 1.3)
    I["cape"] = island("cape", "cape", 1.0, edges="blr")
    I["cape_in"] = island("cape_in", "cape_in", 0.4)
    I["cape_f"] = island("cape_f", "cape", 1.3, edges="blr")
    I["canteen"] = island("canteen", "leather", 1.2, base="#4A3A2B", base2="#5C4A37", edges="", seam_back=True)
    I["horn"] = island("horn", "horn", 1.4)
    return I


# ---------------------------------------------------------------------------------------------------------------
# geometry


TORSO = [  # (z, half width, half depth, centre y): body B v2 inside; chest 1.70, waist at the belt 1.50 (-12 %);
    # v3: the shoulder line 3-7 % narrower (body B's shoulders, 1.67, leave no more room)
    (0.20, 0.728, 0.452, 0.00), (0.40, 0.716, 0.445, 0.00), (0.58, 0.712, 0.442, -0.01),
    (0.82, 0.758, 0.476, -0.02), (1.06, 0.818, 0.515, -0.03), (1.28, 0.846, 0.522, -0.03),
    (1.46, 0.858, 0.492, -0.02), (1.58, 0.808, 0.450, -0.01), (1.69, 0.712, 0.398, 0.00),
    (1.77, 0.600, 0.350, 0.01), (1.835, 0.475, 0.305, 0.01), (1.885, 0.340, 0.276, 0.01),
    (1.925, 0.302, 0.255, 0.01), (1.91, 0.265, 0.228, 0.01),
]
# the skirt flares 15 % wider at the hem than v1 (A-line); each half's front is a flap 0.2 longer than the sides
SKIRT = [(-0.66, 0.990, 0.650), (-0.48, 0.935, 0.612), (-0.26, 0.865, 0.565), (0.0, 0.795, 0.522),
         (0.18, 0.752, 0.495), (0.36, 0.728, 0.474)]
FLAP = 0.20
EXP = 2.5


def relabel(sub, f0, isl_a, isl_b, pred):
    """Faces from f0 on in island isl_a whose mean pattern UV satisfies pred go to isl_b; both islands' bounds are
    recomputed from their faces (the texture stays continuous: both are painted from the same stud coordinates)."""
    for fi in range(f0, len(sub.faces)):
        if sub.isl[fi] is isl_a:
            uv = sub.uvs[fi]
            if pred(sum(x[0] for x in uv) / len(uv), sum(x[1] for x in uv) / len(uv)):
                sub.isl[fi] = isl_b
    for isl in (isl_a, isl_b):
        isl.lo, isl.hi = [1e9, 1e9], [-1e9, -1e9]
    for fi in range(len(sub.faces)):
        if sub.isl[fi] in (isl_a, isl_b):
            for x in sub.uvs[fi]:
                sub.isl[fi].grow(x)


def build_torso(I):
    s = Sub()
    rings = [K.ring(Vector((0, cy, z)), X, Y, a, b, EXP, 24) for z, a, b, cy in TORSO]
    idx, us, vs = s.grid(rings, I["torso"])
    s.cap(idx[0], us, vs[0], Vector((0, 0, 0.16)), I["torso"], flip=True)
    L = us[-1]
    for isl in (I["torso"], I["torso_f"]):
        isl.params["front_u"] = L * 0.75
        isl.params["seams"] = [0.0, L * 0.5]
        isl.params["collar_v"] = vs[-4]
        isl.params["L"] = L
        isl.gb = [0.0, L, vs[0], vs[-1]]
    # the front panel (between the side seams) gets its own, denser island: it is what the camera sees most
    relabel(s, 0, I["torso"], I["torso_f"], lambda u, v: L * 0.5 < u < L)
    return s


def build_skirt_left(I):
    s = Sub()
    g = 0.025
    n = 17
    rows = []
    for k, (z, a, b) in enumerate(SKIRT):
        amp = 0.018 * (1 - k / (len(SKIRT) - 1))
        rows.append(K.ring(Vector((0, 0, z)), X, Y, a, b, EXP, n, t0=-PI / 2 + g, t1=PI / 2 - g,
                           mod=lambda t, amp=amp: 1 + amp * math.sin(7 * t + 0.6)))
    # front flap: the hem dips by FLAP towards the front slit (rounded corner), the next row by half of it
    for k, fade in ((0, 1.0), (1, 0.45)):
        for i in range(n):
            t = -PI / 2 + g + (PI - 2 * g) * i / (n - 1)
            f = smooth(-0.15, -1.15, t)
            corner = 1 - 0.35 * smooth(-1.40, -1.55, t)  # round the corner at the slit a little
            rows[k][i] = rows[k][i] + Vector((0, -0.02 * f * fade, -FLAP * f * corner * fade))

    def out(p):
        return Vector((p.x, p.y, 0)).normalized()

    K.shell(s, rows, 0.035, I["skirt"], I["lining"], out)
    I["skirt"].params["flap"] = FLAP
    return s


SH = Vector(cialo_b.JOINTS["LeftShoulder"])
EL = Vector(cialo_b.JOINTS["LeftElbow"])
WR = Vector(cialo_b.JOINTS["LeftWrist"])
AX = 0.985  # the arm's axis (x) in the rest pose
SLEEVE_SHEAR = 0.70  # the sleeve's crown leans in towards the neck like body B's (a set-in sleeve, no ball)
SLV = 0.90  # v3: the sleeve's radii against v2's


def build_sleeve_left(I):
    s = Sub()
    # v3: 10 % slimmer than v2 (the gambeson was one block of blue on ~60 % of the figure)
    prof = [(z, a * SLV, b * SLV) for z, a, b in (
        (0.20, 0.200, 0.206), (0.36, 0.216, 0.222), (0.56, 0.234, 0.240), (0.78, 0.252, 0.258),
        (0.98, 0.272, 0.280), (1.18, 0.290, 0.298), (SH.z, 0.302, 0.310))]
    rings = [K.ring(Vector((AX, 0, z)), X, Y, a, b, 2.2, 14) for z, a, b in prof]
    # the crown over the shoulder pivot, sheared in
    for k in range(1, 4):
        th = PI / 2 * k / 4
        rings.append(K.ring(Vector((AX, 0, SH.z + 0.29 * math.sin(th))), X, Y, 0.302 * SLV * math.cos(th),
                            0.310 * SLV * math.cos(th), 2.2, 14))
    inner = [K.ring(Vector((AX, 0, 0.25)), X, Y, 0.185 * SLV, 0.19 * SLV, 2.2, 14)]
    idx, us, vs = s.grid(inner + rings, I["sleeve"])
    s.cap(idx[-1], us, vs[-1], Vector((AX, 0, SH.z + 0.29)), I["sleeve"])
    for i, p in enumerate(s.co):
        if p.z > SH.z:
            s.co[i] = Vector((p.x - SLEEVE_SHEAR * (p.z - SH.z), p.y, p.z))
    I["sleeve"].params["seam_u"] = us[-1] * 0.5
    I["sleeve"].params["v_end"] = vs[1]
    I["sleeve"].params["L"] = us[-1]
    return s, prof


def on_tube(c, a, b, t, z, off, n=2.2):
    x, y = K.se(t, a + off, b + off, n)
    return Vector((c.x + x, c.y + y, z))


def build_elbow_left(I):
    s = Sub()
    rows = []
    for k in range(5):
        z = 0.68 + 0.24 * k / 4
        a = (0.247 + (0.268 - 0.247) * k / 4) * SLV
        rows.append([on_tube(Vector((AX + 0.004, 0, 0)), a, a + 0.006,
                             PI / 2 + (j / 4 - 0.5) * 1.15 * (1 - 0.25 * abs(k - 2) / 2), z, 0.014) for j in range(5)])
    K.shell(s, rows, 0.012, I["elbow"], I["leather_in"], lambda p: Vector((p.x - AX, p.y, 0)).normalized())
    return s


def build_cuff_left(I):
    s = Sub()
    # v3: half as long as v2 (0.25 -> 0.125 below the sleeve's turn): no white bands at the wrists
    prof = [(0.25, 0.176), (0.205, 0.184), (0.165, 0.196), (0.125, 0.212)]
    rows = []
    for k, (z, r) in enumerate(prof):
        amp = 0.06 * (k / 3) ** 1.5
        rows.append(K.ring(Vector((AX, -0.005, z)), X, Y, r, r + 0.012, 2.0, 12,
                           mod=lambda t, amp=amp: 1 + amp * math.sin(7 * t)))
    rows.reverse()
    K.shell(s, rows, 0.014, I["cuff"], I["linen_in"], lambda p: Vector((p.x - AX, p.y, 0)).normalized(), closed=True)
    return s


def build_collar(I):
    s = Sub()
    prof = [(1.86, 0.305, 0.272), (1.915, 0.285, 0.256), (1.965, 0.292, 0.262)]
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
    kz = cialo_b.JOINTS["LeftKnee"][2]
    prof = [(-1.44, 0.262), (-1.26, 0.286), (-1.10, 0.300), (kz, 0.308), (-0.80, 0.326), (-0.54, 0.344), (-0.26, 0.356),
            (-0.02, 0.36)]
    rows = []
    for z, r in prof:
        amp = 0.03 * math.exp(-((z - kz) / 0.25) ** 2)
        rows.append(K.ring(Vector((0.34, 0.012, z)), X, Y, r, r, 2.0, 12,
                           mod=lambda t, amp=amp: 1 + amp * math.sin(5 * t + 1.0)))
    _, us, vs = leg.grid(rows, I["leg"])
    I["leg"].params["knee_v"] = vs[3]
    I["leg"].params["front_u"] = us[-1] * 0.75
    return seat, leg


BOOT_DZ = G - (-2.003)  # body B v2 stands 0.12 lower than v1: the boot shaft, cuff and strap move with the sole


def build_boot_left(I):
    c = Vector((0.34, 0.01, 0))
    dz = BOOT_DZ
    shaft = Sub()
    prof = [(-1.74, 0.262, 0.262), (-1.58, 0.276, 0.282), (-1.40, 0.296, 0.306), (-1.22, 0.316, 0.326),
            (-1.05, 0.332, 0.342), (-1.02, 0.336, 0.346)]
    rows = [K.ring(Vector((c.x, c.y, z + dz)), X, Y, a, b, 2.1, 12) for z, a, b in prof]
    rows.append(K.ring(Vector((c.x, c.y, -1.03 + dz)), X, Y, 0.31, 0.32, 2.1, 12))  # the lip turning in

    def back_dip(q, k=1.0):
        # the top is cut lower behind the knee (a riding boot): the bent knee does not push the shaft into the thigh
        return Vector((q.x, q.y, q.z - 0.13 * k * smooth(0.05, 0.30, q.y - c.y)))

    rows = [[back_dip(q, (0, 0, 0, 0.45, 1, 1, 1)[j]) for q in r] for j, r in enumerate(rows)]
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
            z = -1.0 - 0.25 * f + (0.035 * abs(math.sin(2 * t)) * f ** 3) + dz
            x, y = K.se(t, r, r + 0.01, 2.1)
            rows[-1].append(back_dip(Vector((c.x + x, c.y + y, z))))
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
        path.append(Vector((c.x + x, c.y + y, -1.46 + dz)))
        nrm.append(Vector((x, y, 0)).normalized())
    K.ribbon(strap, path, nrm, 0.07, 0.016, I["strap"], I["leather_in"], closed_path=True, inner=False)
    bc = Vector((c.x + 0.318, c.y - 0.02, -1.46 + dz))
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
    K.tube(sub, pts, r, I["brass"], count=3, closed_path=True, up=fwd, metal=True)
    K.tube(sub, [c + fwd * 0.02 - side * (w * 0.45), c + fwd * 0.03 + side * (w * 0.2)], r * 0.8, I["brass"], count=3,
           metal=True)


def belt_point(t, z0=0.31):
    a, b = 0.748, 0.488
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
    for i in range(28):
        t = 2 * PI * i / 28 + PI / 28
        p, n = belt_point(t)
        path.append(p)
        nrm.append(n)
    K.ribbon(s, path, nrm, 0.17, 0.035, I["belt"], I["leather_in"], closed_path=True, inner=False)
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
    # the studs round the belt are painted (st_leather "studs"): 240 triangles saved
    # a pouch front right, the keys front left, the dagger on the right side; v3 at the back right (clear of the cape
    # on the left back): a canteen in a leather cover and a gate horn
    pouch(s, t_of_dir(-0.52, -0.85), 0.20, 0.10, 0.20, I)
    keys(s, t_of_dir(0.47, -0.88), I)
    dagger(s, t_of_dir(-0.99, 0.12), I)
    canteen(s, t_of_dir(-0.83, 0.56), I)
    horn(s, t_of_dir(-0.97, -0.26), I)
    return s


def canteen(s, t, I):
    """A flat round canteen in a stitched leather cover, a brass neck and stopper, hanging from a strap."""
    p, n = belt_point(t)
    F = Vector((n.x, n.y, 0)).normalized()
    R = Z.cross(F).normalized()
    c = p + F * 0.10 - Z * 0.24
    K.blob(s, c, (0.135, 0.065, 0.155), I["canteen"], axes=(R, F, Z), nu=10, nv=5,
           bump=lambda th, ph: 1 + 0.05 * math.cos(ph) ** 8)
    neck = c + Z * 0.15
    K.tube(s, [neck - Z * 0.02, neck + Z * 0.05], 0.028, I["brass"], count=6, metal=True)
    K.blob(s, neck + Z * 0.075, (0.034, 0.034, 0.028), I["brass"], nu=6, nv=3, metal=True)
    # the carrying strap: from the belt down round both sides of the cover to two brass loops
    for e in (-1, 1):
        a = c + R * (0.13 * e) + Z * 0.04
        K.ribbon(s, [p + F * 0.045 + R * (0.06 * e) + Z * 0.05, p + F * 0.07 + R * (0.11 * e) - Z * 0.08, a],
                 [F, F, (F + R * e).normalized()], 0.04, 0.01, I["strap"], I["leather_in"])
        K.blob(s, a + R * (0.012 * e), (0.022, 0.022, 0.03), I["brass"], axes=(F, R, Z), nu=5, nv=2, metal=True)


def horn(s, t, I):
    """A gate horn (signal horn) on a thong from the belt: mouthpiece forward, a curve, the bell back."""
    p, n = belt_point(t)
    F = Vector((n.x, n.y, 0)).normalized()
    R = F.cross(Z).normalized()  # along the belt, towards the back on the right side
    top = p + F * 0.07 - Z * 0.10
    path, rad = [], []
    for k in range(7):
        f = k / 6
        a = -0.9 + 2.0 * f  # an arc, hanging belly down
        q = top - R * 0.20 + R * (0.42 * f) - Z * (0.12 * math.cos(a * 0.9) - 0.02) + F * (0.03 * f)
        path.append(q)
        rad.append(0.020 + 0.055 * f ** 1.8)
    K.tube(s, path, rad, I["horn"], count=6, up=F)
    bell = path[-1]
    tb = (path[-1] - path[-2]).normalized()
    side = tb.cross(F).normalized()
    ring_pts = [bell + F * (0.078 * math.cos(2 * PI * i / 9)) + side * (0.078 * math.sin(2 * PI * i / 9))
                for i in range(9)]
    K.tube(s, ring_pts, 0.013, I["brass"], count=3, closed_path=True, up=tb, metal=True)
    K.blob(s, path[0] - (path[1] - path[0]).normalized() * 0.02, (0.028, 0.028, 0.03), I["brass"], nu=6, nv=3,
           metal=True)
    for k in (1, 4):  # two brass bands with the thong
        K.tube(s, [path[k] + F * (rad[k] + 0.006) * math.cos(2 * PI * i / 7) + Z * (rad[k] + 0.006) * math.sin(
            2 * PI * i / 7) for i in range(7)], 0.009, I["brass"], count=3, closed_path=True, up=R, metal=True)
    K.ribbon(s, [p + F * 0.045 + Z * 0.05, path[1] + Z * (rad[1] + 0.01), path[4] + Z * (rad[4] + 0.01)],
             [F, F, F], 0.03, 0.008, I["strap"], I["leather_in"])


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
    prof = [(-h, 0.62), (-h + 0.045, 0.93), (-h * 0.5, 1.0), (-0.02, 1.0), (0.0, 0.94)]
    for zl, k in prof:
        c = top + F * (d / 2) + Z * zl
        rows.append(K.ring(c, R, F, w / 2 * k, d / 2 * (0.6 + 0.4 * k), 2.8, 8))
    idx, us, vs = s.grid(rows, I["pouch"])
    s.cap(idx[0], us, vs[0], top + F * (d / 2) - Z * (h + 0.01), I["pouch"], flip=True)
    s.cap(idx[-1], us, vs[-1], top + F * (d / 2) + Z * 0.005, I["pouch"])
    # flap: over the top from the back to the front and down, a rounded lower edge
    Kc = 4
    frow = []
    for j, (fy, fz) in enumerate(((0.0, 0.012), (d * 0.55, 0.02), (d + 0.016, 0.0), (d + 0.022, -h * 0.5))):
        row = []
        for k in range(Kc):
            x = (k / (Kc - 1) - 0.5) * (w + 0.02)
            zz = fz
            if j == 3:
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
    ring_pts = [rc + R * (0.065 * math.cos(2 * PI * i / 9)) + Z * (0.065 * math.sin(2 * PI * i / 9)) for i in range(9)]
    K.tube(s, ring_pts, 0.012, I["iron"], count=3, closed_path=True, up=F, metal=True)
    for ang, ln in ((-0.30, 0.16), (0.32, 0.19)):  # two big gate keys (v1 three)
        d = (-Z * math.cos(ang) + R * math.sin(ang)).normalized()
        start = rc + d * 0.06 + F * 0.01 * ang
        bow_c = start + d * 0.034
        side = F.cross(d).normalized()
        bow = [bow_c + d * (0.032 * math.cos(2 * PI * i / 7)) + side * (0.032 * math.sin(2 * PI * i / 7))
               for i in range(7)]
        K.tube(s, bow, 0.009, I["iron"], count=3, closed_path=True, up=F, metal=True)
        a0 = bow_c + d * 0.032
        K.tube(s, [a0, a0 + d * ln], 0.011, I["iron"], count=4, metal=True)
        tip = a0 + d * ln
        K.blob(s, tip - d * 0.035 + side * 0.032, (0.036, 0.013, 0.03), I["iron"], axes=(side, F, d), nu=4, nv=3,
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
        K.blob(s, g0 + Wd * (0.105 * e), (0.026, 0.026, 0.026), I["brass"], nu=5, nv=2, metal=True)
    K.tube(s, [g0 - D * 0.01, g0 - D * 0.16], 0.029, I["grip"], count=6)
    K.blob(s, g0 - D * 0.19, (0.042, 0.042, 0.038), I["brass"], axes=(Wd, F, D), nu=7, nv=4, metal=True)
    # frog strap to the belt
    K.ribbon(s, [p + F * 0.04 + Z * 0.06, top + F * 0.035 + D * 0.03], [F, F], 0.05, 0.012, I["strap"], I["leather_in"])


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
    for i in range(24):
        t = 2 * PI * i / 24
        d = (e1 * math.cos(t) + Y * math.sin(t)).normalized()
        loc, n = ray_surface(bvh, ctr, d)
        if loc is None:
            continue
        off = 0.03 if loc.z > 0.5 else 0.012
        path.append(loc + n * off)
        nrm.append(n)
    K.ribbon(s, path, nrm, 0.13, 0.025, I["baldric"], I["leather_in"], closed_path=True, inner=False)
    # medallion on the chest
    best = min((i for i in range(len(path)) if path[i].y < 0), key=lambda i: abs(path[i].z - 1.30))
    mc = path[best] + nrm[best] * 0.03
    K.disc(s, mc, nrm[best], Z, 0.085, 0.02, I["medal"], I["brass"], count=12, rows=2, metal=True, dome=0.012)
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
        K.blob(s, loc + n * 0.012, (0.034, 0.034, 0.022), I["brass"], axes=axes_n(n), nu=6, nv=2, metal=True)
    return s


# -- pauldron ---------------------------------------------------------------------------------------------------
CP = Vector((SH.x + 0.01, 0.0, SH.z + 0.05))
TILT = math.radians(30)
PA = Vector((math.sin(TILT), 0, math.cos(TILT)))
PE1 = Vector((math.cos(TILT), 0, -math.sin(TILT)))
R1, R2, PH = 0.60, 0.58, 0.374  # v2: 15 % lower crown (v1 0.44)
CREST = 0.15  # v3: twice v2's; the raised ridge over the crown, from the neck side to the outer rim (th = 0 and pi)
PHMAX = math.radians(100)


def crest(th):
    d = min(abs(math.atan2(math.sin(th), math.cos(th))), abs(math.atan2(math.sin(th - PI), math.cos(th - PI))))
    return CREST * max(0.0, 1 - d / 0.30) ** 1.6  # a sharp crest with straight flanks


CAPE_UNDER = None  # BVH of the cape (outer side) once it is built: the dome rides over it
DOME_LIFT = None  # (phi, th) -> studs: the dome lifted over the cape, a smooth flare (fitted in build_pauldron)


def dome_pt(phi, th, grow=0.0, ridge=True):
    flare = 0.05 * smooth(math.radians(68), math.radians(100), phi)
    p = (CP + PA * ((PH + grow) * math.cos(phi)) + PE1 * ((R1 + grow + flare) * math.sin(phi) * math.cos(th))
         + Y * ((R2 + grow + flare) * math.sin(phi) * math.sin(th)))
    if ridge:
        p = p + dome_normal(p) * (crest(th) * smooth(0.0, 0.35, phi) * (1 - 0.6 * smooth(1.35, 1.75, phi)))
    if DOME_LIFT is not None:
        p = CP + (p - CP).normalized() * ((p - CP).length + DOME_LIFT(phi, th))
    return p


def rim_pt(th):
    """The rolled rim's centre line, on the dome's (lifted) edge."""
    return dome_pt(PHMAX, th, 0.01)


def cape_need(p, margin):
    """How far a dome point must move out (along the ray from the dome's centre) to clear the cloth under it by
    `margin`: the cloth's outermost point in a narrow cone round the ray (the faces between samples stay clear)."""
    d = (p - CP).normalized()
    e1 = d.orthogonal().normalized()
    e2 = d.cross(e1)
    far, t = 1.3, None
    for a1, a2 in ((0, 0), (0.07, 0), (-0.07, 0), (0, 0.07), (0, -0.07)):
        dd = (d + e1 * a1 + e2 * a2).normalized()
        hit = CAPE_UNDER.ray_cast(CP + dd * far, -dd, far)
        if hit[0] is not None:
            t = max(t or 0.0, far - hit[3])
    return 0.0 if t is None else max(0.0, t + margin - (p - CP).length)


def dome_normal(p):
    d = p - CP
    g = PA * (d.dot(PA) / PH ** 2) + PE1 * (d.dot(PE1) / R1 ** 2) + Y * (d.dot(Y) / R2 ** 2)
    return g.normalized()


def to_dome(q, off):
    d = q - CP
    e = (d.dot(PA) / PH) ** 2 + (d.dot(PE1) / R1) ** 2 + (d.dot(Y) / R2) ** 2
    p = CP + d / math.sqrt(e)
    return p + dome_normal(p) * off


def dome_uv(p):
    d = p - CP
    return (d.dot(PE1) + 0.72, d.dot(Y) + 0.72)


def dome_ths():
    """Angles round the dome: 16 even steps plus two either side of the ridge lines (a sharp crest)."""
    ths = [2 * PI * i / 16 for i in range(16)]
    for c in (0.0, PI):
        ths += [c - 0.12, c + 0.12, c - 0.28, c + 0.28]
    return sorted(math.atan2(math.sin(t), math.cos(t)) % (2 * PI) for t in ths)


def build_pauldron(I):
    dome = Sub()
    ths = dome_ths()
    global DOME_LIFT
    DOME_LIFT = None
    if CAPE_UNDER is not None:
        # v3: the half-cape comes out from under the pauldron, so the steel sits on the cloth: the dome is lifted in
        # two broad smooth lobes (over the cape at the back, over its flap at the front), sized to clear the cloth
        # (the dome keeps its clean shape, the rim flares a little over the cloth)
        need = {}
        for j in range(3, 9):
            phi = min(PHMAX * j / 7, PHMAX + math.radians(6))
            for k in range(72):
                th = 2 * PI * k / 72
                need[(phi, th)] = cape_need(dome_pt(phi, th), 0.065)
        lobes = []
        for lo, hi in ((math.radians(20), math.radians(180)), (math.radians(180), math.radians(300))):
            cand = [(phi, th, v) for (phi, th), v in need.items() if lo <= th < hi and v > 0]
            if not cand:
                continue
            # the lobe spans the needing directions (plus a soft shoulder) and is tall enough for each of them
            t0, t1 = min(c[1] for c in cand), max(c[1] for c in cand)
            th0, w = (t0 + t1) / 2, (t1 - t0) / 2 + math.radians(40)
            a = 0.0
            for phi, th, v in cand:
                g = math.cos(PI / 2 * abs(th - th0) / w) ** 2 * smooth(math.radians(25), math.radians(92), phi)
                a = max(a, v / max(g, 0.2))
            lobes.append((min(a, 0.45), th0, w))

        def lift(phi, th, lobes=lobes):
            s_ = smooth(math.radians(25), math.radians(92), phi)
            out = 0.0
            for a, th0, w in lobes:
                d = abs(math.atan2(math.sin(th - th0), math.cos(th - th0)))
                if d < w:
                    out = max(out, a * math.cos(PI / 2 * d / w) ** 2)
            return out * s_

        DOME_LIFT = lift
        if os.environ.get("SB_DEBUG"):
            for k in range(0, 72, 2):
                th = 2 * PI * k / 72
                print("need %3d" % round(math.degrees(th)), " ".join("%.2f" % need[(min(PHMAX * j / 7, PHMAX + math.radians(6)), th)] for j in range(3, 9)))
            print("lobes", [(round(a, 3), round(math.degrees(t)), round(math.degrees(w))) for a, t, w in lobes])
    lift_fn, DOME_LIFT = DOME_LIFT, None
    raw = [[dome_pt(PHMAX * j / 7, th) for th in ths] for j in range(1, 8)]  # (the painted layout's positions)
    DOME_LIFT = lift_fn
    rows = [[dome_pt(PHMAX * j / 7, th) for th in ths] for j in range(1, 8)]
    raw.reverse()
    rows.reverse()
    io, us, vs, ii = K.shell(dome, rows, 0.03, I["paul"], I["steel_in"], lambda p: (p - CP), closed=True, metal=True)
    dome.cap(io[-1], us, vs[-1], dome_pt(0, 0) + PA * 0.012, I["paul"], metal=True)
    inner_top = CP + PA * (PH - 0.03)
    dome.cap(ii[-1], us, vs[-1], inner_top, I["steel_in"], flip=True, metal=True)
    # planar UVs seen along the dome's axis: no pinch at the crown
    paul = I["paul"]
    # (from the unlifted positions: the lifted lobes keep the painted layout and nothing overlaps)
    at = {io[j][i]: raw[j][i] for j in range(len(raw)) for i in range(len(ths))}
    for fi, (f, isl) in enumerate(zip(dome.faces, dome.isl)):
        if isl is paul:
            dome.uvs[fi] = [dome_uv(at.get(q, dome.co[q])) for q in f]
    paul.lo, paul.hi = [0.04, 0.04], [1.40, 1.40]
    paul.gb = [0.04, 1.40, 0.04, 1.40]
    paul.params["ridge_v"] = 0.72
    # rolled rim along the lower edge, in brass (v3: a warm glint that keeps the dark steel off the grey cobbles)
    rim = [rim_pt(th) for th in ths]
    K.tube(dome, rim, 0.026, I["brass"], count=4, closed_path=True, metal=True)
    # rivets along the edge (their shadow is painted on the dome)
    riv = []
    for k in range(-3, 4):
        th = k * 0.62
        p = dome_pt(math.radians(88), th)
        n = dome_normal(p)
        K.blob(dome, p + n * 0.006, (0.026, 0.026, 0.017), I["brass"], axes=axes_n(n), nu=5, nv=2, metal=True)
        DOME_LIFT = None
        riv.append(dome_uv(dome_pt(math.radians(88), th)))  # (the painted layout: unlifted)
        DOME_LIFT = lift_fn
    paul.params["rivets"] = riv
    # the arms plate: ~40 % of the dome's front face
    herb = Sub()
    hp = dome_pt(math.radians(54), math.radians(-60), ridge=False)
    hn = dome_normal(hp)
    upd = (PA - hn * PA.dot(hn)).normalized()
    ux = upd.cross(hn).normalized()
    w, h = 0.215, 0.25
    R, Cn = 8, 8
    grid = []
    for r in range(R):
        yy = h - 2 * h * r / (R - 1)
        tt = max(0.0, -yy / h)
        fw = w * (1 - tt ** 1.5) if yy < 0 else w
        fw = max(fw, 0.004)
        grid.append([(fw * (2 * c / (Cn - 1) - 1), yy) for c in range(Cn)])
    rows3 = [[to_dome(hp + ux * xx + upd * yy, 0.026) for xx, yy in row] for row in grid]
    sub = Sub()
    io, us, vs, ii = K.shell(sub, rows3, 0.02, I["herb"], I["steel_in"], lambda p: dome_normal(p), metal=True,
                             inner=False)
    nouter = (R - 1) * (Cn - 1)
    for fi in range(nouter):
        r, c = divmod(fi, Cn - 1)
        quad = [(r, c), (r, c + 1), (r + 1, c + 1), (r + 1, c)]
        sub.uvs[fi] = [(grid[a][b][0] + w, grid[a][b][1] + h) for a, b in quad]
    for fi in range(nouter, len(sub.faces)):  # rims (no inner grid: the plate lies on the dome): the brass border colour
        sub.uvs[fi] = [(0.0, 0.0)] * len(sub.faces[fi])
    I["herb"].lo, I["herb"].hi = [-0.02, -0.02], [2 * w + 0.02, 2 * h + 0.02]
    I["herb"].gb = [0, 2 * w, 0, 2 * h]
    I["herb"].params.update(w=w, h=h)
    herb.extend(sub)
    outline = [rows3[r][0] for r in range(R)] + [rows3[R - 1][c] for c in range(1, Cn)] + \
              [rows3[r][Cn - 1] for r in range(R - 2, -1, -1)] + [rows3[0][c] for c in range(Cn - 2, 0, -1)]
    K.tube(herb, outline, 0.016, I["brass"], count=3, closed_path=True, up=hn, metal=True)
    for q in (rows3[0][0], rows3[0][Cn - 1], rows3[R - 1][Cn // 2]):
        K.blob(herb, q + hn * 0.008, (0.022, 0.022, 0.015), I["brass"], axes=axes_n(hn), nu=5, nv=2, metal=True)
    # three lames round the arm, each tucked under the one above
    lames = Sub()
    for (z0, r0, z1, r1) in ((1.13, 0.398, 0.99, 0.388), (1.03, 0.383, 0.89, 0.375), (0.93, 0.371, 0.80, 0.363)):
        rr = []
        for k in range(3):
            f = k / 2
            z = z0 + (z1 - z0) * f
            r = r0 + (r1 - r0) * f + 0.012 * math.sin(PI * f)
            rr.append(K.ring(Vector((AX, 0, z)), X, Y, r, r * 0.98, 2.2, 13, t0=-1.95, t1=1.95))
        rr.reverse()
        K.shell(lames, rr, 0.022, I["lame"], I["steel_in"], lambda p: Vector((p.x - AX, p.y, 0)).normalized(), metal=True,
                inner=False)
        edge = K.ring(Vector((AX, 0, z1 - 0.005)), X, Y, r1 + 0.008, (r1 + 0.008) * 0.98, 2.2, 13, t0=-1.95, t1=1.95)
        K.tube(lames, edge, 0.016, I["steel_s"], count=3, up=Z, metal=True)
        for t in (-1.6, 0.0, 1.6):
            x, y = K.se(t, r0 + 0.01, r0 * 0.98 + 0.01, 2.2)
            nn = Vector((x, y, 0)).normalized()
            K.blob(lames, Vector((AX + x, y, z0 - 0.035)), (0.019, 0.019, 0.013), I["brass"], axes=axes_n(nn), nu=5,
                   nv=3, metal=True)
    return dome, herb, lames


def build_bracer_left(I):
    s = Sub()
    c = Vector((AX, 0.0, 0))
    prof = [(0.24, 0.228), (0.29, 0.222), (0.44, 0.228), (0.58, 0.244), (0.67, 0.268)]  # v3: on the slimmer sleeve
    rows = [K.ring(Vector((c.x, 0, z)), X, Y, r, r + 0.01, 2.3, 11, t0=-2.1, t1=2.1) for z, r in prof]
    K.shell(s, rows, 0.024, I["bracer"], I["steel_in"], lambda p: Vector((p.x - AX, p.y, 0)).normalized(), metal=True)
    edge = K.ring(Vector((c.x, 0, 0.67)), X, Y, 0.272, 0.282, 2.3, 11, t0=-2.1, t1=2.1)
    K.tube(s, edge, 0.015, I["steel_s"], count=4, up=Z, metal=True)
    for z, r in ((0.265, 0.226), (0.635, 0.260)):
        for t in (-0.9, 0.9):
            x, y = K.se(t, r + 0.004, r + 0.014, 2.3)
            nn = Vector((x, y, 0)).normalized()
            K.blob(s, Vector((c.x + x, y, z)), (0.017, 0.017, 0.012), I["brass"], axes=axes_n(nn), nu=5, nv=2, metal=True)
    # two straps right round (over the plate outside, on the sleeve inside) with a buckle in front-inside
    for z in (0.37, 0.52):
        path, nrm = [], []
        for i in range(12):
            t = 2 * PI * i / 12 + 0.26
            inside = abs(math.atan2(math.sin(t), math.cos(t))) > 2.15
            r = (0.204 if z < 0.45 else 0.218) if inside else (0.246 if z < 0.45 else 0.258)
            x, y = K.se(t, r, r + 0.008, 2.2)
            path.append(Vector((c.x + x, y, z)))
            nrm.append(Vector((x, y, 0)).normalized())
        K.ribbon(s, path, nrm, 0.055, 0.011, I["strap"], I["leather_in"], closed_path=True, inner=False)
        t = -2.45
        x, y = K.se(t, 0.222 if z < 0.45 else 0.236, 0.232 if z < 0.45 else 0.246, 2.2)
        nn = Vector((x, y, 0)).normalized()
        buckle(s, Vector((c.x + x, y, z)), nn, Z, 0.064, 0.07, I, r=0.0085)
    return s


# -- scarf (v1a) ------------------------------------------------------------------------------------------------
def scarf_loop(t):
    x, y = K.se(t, 0.54, 0.41, 2.2)
    z = 1.80 + 0.045 * math.cos(t) ** 2 + 0.025 * math.sin(t)
    return Vector((x, y + 0.02, z))


def build_scarf(I, bvh):
    s = Sub()
    n = 24
    path = [scarf_loop(2 * PI * i / n) for i in range(n)]
    rad = [(0.085 * (1 + 0.16 * math.sin(3 * 2 * PI * i / n + 0.4)), 0.13 * (1 + 0.16 * math.cos(2 * 2 * PI * i / n + 1.0)))
           for i in range(n)]
    path = [q + Vector((0, 0, 0.018 * math.sin(5 * 2 * PI * i / n))) for i, q in enumerate(path)]
    K.tube(s, path, rad, I["scarf"], count=7, closed_path=True, up=Z, mod=lambda t: 1 + 0.11 * math.sin(3 * t + 0.5))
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
        for k in range(5):
            q = path[-1] + B[-1] * (wid[-1] * (k / 4 - 0.5) * 0.9) - nrm[-1] * 0.011
            ln = 0.07 + 0.025 * ((k * 7) % 3) / 2
            K.tube(s, [q, q + T * ln * 0.5, q + T * ln + nrm[-1] * 0.01], [0.013, 0.01, 0.007], I["scarf_s"], count=3)
    return s


# -- half-cape on the left shoulder, fur collar ------------------------------------------------------------------
# v3: the top corner comes forward over the shoulder (v2 started at 24 deg, behind it): out from under the pauldron
# and ~0.2 in sight from the front; below the pauldron it sweeps back behind the arm
CAPE_PH0, CAPE_PH1 = math.radians(-22), math.radians(122)
CAPE_FOLDS, CAPE_FOLD = 4, 0.16  # folds across the cape, their depth at the hem (v2 0.085)
CAPE_SLANT = 0.70  # the back hangs this much lower than the side by the arm (v2 0.40)
CAPE_HINGE = Vector((0.30, 0.50, 1.30))  # bone "Cape": the lower part swings back about x through this point
CAPE_SWING = {"walk": 10.0, "run": 16.0}  # degrees back in the poses (in game: Logic/ClothSway's pitch)


def torso_r(phi, z):
    """The gambeson's radius in direction phi (0 = +x, the left side; 90 deg = the back) at height z."""
    zs = [q[0] for q in TORSO[:-1]]
    a = float(np.interp(z, zs, [q[1] for q in TORSO[:-1]]))
    b = float(np.interp(z, zs, [q[2] for q in TORSO[:-1]]))
    c, sn = abs(math.cos(phi)), abs(math.sin(phi))
    return 1.0 / ((c / a) ** EXP + (sn / b) ** EXP) ** (1.0 / EXP)


def hull_r1(bvh, phi, z):
    d = Vector((math.cos(phi), math.sin(phi), 0))
    hit = bvh.ray_cast(Vector((0, 0, z)) + d * 3.0, -d, 3.0)
    if hit[0] is None:
        return torso_r(phi, max(z, 0.58))
    return Vector((hit[0].x, hit[0].y, 0)).length


def hull_r(bvh, phi, z):
    """The outermost surface of the layers under the cape (torso, left sleeve and lames, belt, skirt) round
    direction phi at height z and a little below it (cloth drapes down over a bump: the face down to the next row
    must clear the bump's top too): rays from outside in."""
    return max(hull_r1(bvh, phi + dp, z - dz) for dp in (-0.05, 0.0, 0.05) for dz in (0.0, 0.07, 0.14))


def fur_line(phi):
    """The fur collar's centre line round the back of the neck and the left shoulder blade."""
    z = 1.74 - 0.05 * smooth(math.radians(40), math.radians(10), phi)
    return torso_r(phi, z) + 0.08, z


def build_cape(I, hull):
    s = Sub()
    ncol, nrow = 19, 9
    rows = []
    prev = None  # the previous row's base radius and height per column (no flare, no folds)
    for j in range(nrow):
        f = j / (nrow - 1)  # 0 at the top (under the fur), 1 at the hem
        # the front edge: over the shoulder at the top (under the pauldron), then back behind the arm's swing
        ph0 = CAPE_PH0 + math.radians(50) * smooth(0.10, 0.36, f) + math.radians(14) * smooth(0.36, 1.0, f)
        phs, zs, rs = [], [], []
        for i in range(ncol):
            u = i / (ncol - 1)
            ph = ph0 + (CAPE_PH1 - ph0) * u
            rt, zt = fur_line(ph)
            zb = 0.55 - CAPE_SLANT * smooth(0.0, 0.85, u)
            z = zt - 0.03 + (zb - (zt - 0.03)) * f
            phs.append(ph)
            zs.append(z)
            r = hull_r(hull, ph, z) + 0.045
            # under the pauldron a little more room over the sleeve's crown (the dome rides over the cloth anyway)
            e, phi = dome_param(Vector((math.cos(ph) * r, math.sin(ph) * r, z)))
            rs.append(r + 0.022 * smooth(1.25, 1.0, e) * smooth(PHMAX + math.radians(15), PHMAX, phi))
        # an envelope: the cloth bridges from a bump (the sleeve's crown) down to the back in a slope, not a step
        rs = [max(rs[k] - 0.55 * abs(phs[i] - phs[k]) for k in range(ncol)) for i in range(ncol)]
        row, base = [], []
        for i in range(ncol):
            u = i / (ncol - 1)
            ph, z, r = phs[i], zs[i], rs[i]
            if prev is not None:
                # cloth hangs: below a bump it comes back in only slowly; read per column, so the cloth that crossed
                # the sleeve's crown near the front edge stays out behind the arm as the edge sweeps back (room for
                # the arm's swing)
                r = max(r, prev[i][0] - 0.25 * (prev[i][1] - z))
            base.append((r, z))
            # a gentle flare, four folds deeper towards the hem, the outer edge by the arm swinging out a little
            fold = math.cos(2 * PI * CAPE_FOLDS * (u - 0.06))
            ro = r + 0.10 * f ** 1.2 + CAPE_FOLD * (0.5 + 0.5 * fold) * f ** 1.1 + 0.05 * smooth(0.30, 0.0, u) * f
            if j == 0:
                ro = max(fur_line(ph)[0] - 0.04, rs[i])
            row.append(Vector((math.cos(ph) * ro, math.sin(ph) * ro, z)))
        prev = base
        rows.append(row)
    rows.reverse()  # the hem first: v grows upwards, the hem is the island's bottom edge
    K.shell(s, rows, 0.02, I["cape"], I["cape_in"], lambda p: Vector((p.x, p.y, 0.2)).normalized())
    I["cape"].params["nfaces"] = len(s.faces)
    return s, rows


def build_cape_flap(I, hull):
    """The cape's front corner: out from under the fur collar beside the neck, down on to the chest inside the
    pauldron's inner rim, ending in a point with the brass binding (the red reads from the front too)."""
    s = Sub()
    ncol, nrow = 7, 5
    phs = [math.radians(-76) + (math.radians(-44) - math.radians(-76)) * i / (ncol - 1) for i in range(ncol)]
    rows = []
    for j in range(nrow):
        f = j / (nrow - 1)
        zs, rs = [], []
        for i, ph in enumerate(phs):
            u = i / (ncol - 1)
            zt = fur_line(ph)[1] - 0.03
            zb = 1.36 - 0.10 * (1 - abs(u - 0.45) / 0.55)  # a point, a little off centre
            z = zt + (zb - zt) * f
            zs.append(z)
            rs.append(hull_r(hull, ph, z) + 0.028)
        rs = [max(rs[k] - 0.55 * abs(phs[i] - phs[k]) for k in range(ncol)) for i in range(ncol)]
        row = []
        for i, ph in enumerate(phs):
            r = rs[i] + 0.012 * f
            if j == 0:
                r = max(fur_line(ph)[0] - 0.04, rs[i])
            row.append(Vector((math.cos(ph) * r, math.sin(ph) * r, zs[i])))
        rows.append(row)
    rows.reverse()
    K.shell(s, rows, 0.016, I["cape_f"], I["cape_in"], lambda p: Vector((p.x, p.y, 0.3)).normalized(), inner=False)
    return s


def flap_w(p):
    w = {"UpperTorso": 1.0}
    e, phi = dome_param(p)
    t = smooth(1.30, 1.05, e) * smooth(PHMAX + math.radians(18), PHMAX + math.radians(4), phi)
    pw = pauldron_w(p)
    return {b: (1 - t) * w.get(b, 0.0) + t * pw.get(b, 0.0) for b in set(w) | set(pw)}


FUR_PH0, FUR_PH1 = math.radians(-50), math.radians(164)


def fur_point(ph):
    r, z = fur_line(ph)
    return Vector((math.cos(ph) * r, math.sin(ph) * r, z))


def fur_k(ph):
    """The roll's thickness along it: full over the left shoulder blade, thinner under the pauldron and to the right."""
    return (1 - 0.50 * smooth(math.radians(85), math.radians(164), ph)) * (0.72 + 0.28 * smooth(0.0, 0.5, ph)) \
        * (0.55 + 0.45 * smooth(math.radians(-50), math.radians(-12), ph))  # tapering out on the chest


def build_fur(I):
    """v3: the roll 40 % thicker (0.175 x 0.21), lumpy round and along, and ten tufts hanging from its lower edge on
    to the cape (a ragged edge instead of a rope)."""
    s = Sub()
    path, rad = [], []
    n = 16
    for i in range(n):
        ph = FUR_PH0 + (FUR_PH1 - FUR_PH0) * i / (n - 1)
        path.append(fur_point(ph))
        k = fur_k(ph)
        tuft = 1 + 0.14 * math.sin(5.3 * i) + 0.08 * math.sin(11.7 * i + 1)
        rad.append((0.175 * k * tuft, 0.21 * k * tuft))
    start = len(s.co)
    K.tube(s, path, rad, I["fur"], count=8, up=Z,
           mod=lambda t: 1 + 0.16 * abs(math.sin(2.5 * t)) + 0.06 * math.sin(7 * t + 1))
    rng = np.random.default_rng(5)
    for i in range(start, len(s.co)):
        s.co[i] = s.co[i] + Vector((float(rng.uniform(-0.018, 0.018)), float(rng.uniform(-0.018, 0.018)),
                                    float(rng.uniform(-0.012, 0.025))))
    # tufts: flat tongues of fur from inside the roll's lower side, lying down over the cape, uneven in width,
    # length and lean, overlapping (a ragged edge, not a row of spikes)
    TUFTS = ((0.02, 0.15, 1.0, -0.6), (0.10, 0.11, 0.8, 0.5), (0.19, 0.17, 1.2, -0.2), (0.27, 0.12, 0.9, 0.8),
             (0.36, 0.16, 1.1, -0.7), (0.45, 0.13, 1.0, 0.3), (0.54, 0.18, 1.25, -0.4), (0.63, 0.11, 0.85, 0.6),
             (0.72, 0.15, 1.05, -0.3), (0.81, 0.12, 0.9, 0.7), (0.90, 0.14, 1.0, -0.5))
    for uf, ln0, wk, lean in TUFTS:
        ph = math.radians(2) + (math.radians(150) - math.radians(2)) * uf
        c = fur_point(ph)
        fk = fur_k(ph)
        out = Vector((math.cos(ph), math.sin(ph), 0))
        side = Z.cross(out)
        ln = ln0 * (0.55 + 0.20 * fk)
        p0 = c + out * (0.10 * fk) - Z * (0.10 * fk)
        d = (-Z * 0.80 + out * 0.55 + side * (0.22 * lean)).normalized()
        p1 = p0 + d * (ln * 0.55) + out * 0.02
        p2 = p0 + d * ln + out * 0.03
        r0 = 0.12 * fk * wk
        # (a along `out`: thin, b along the roll: wide)
        K.tube(s, [p0, p1, p2], [(r0 * 0.34, r0), (r0 * 0.26, r0 * 0.78), (0.02, r0 * 0.5)], I["tuft"], count=4,
               up=out)
    return s


def dome_param(p):
    """(e, phi) of a point against the pauldron's dome: e < 1 inside the ellipsoid, phi from its axis."""
    d = p - CP
    a, b, c = d.dot(PA) / PH, d.dot(PE1) / R1, d.dot(Y) / R2
    e = math.sqrt(a * a + b * b + c * c)
    return e, math.acos(max(-1.0, min(1.0, a / max(e, 1e-6))))


def cape_w(p):
    """The top moves exactly as the pauldron over it (the same weights, so steel and cloth never slide through each
    other); the lower part hangs from the bone "Cape"; the strip by the arm below the pauldron goes with the arm
    (the arm and its lames swinging back carry the cloth instead of cutting it)."""
    ph = math.atan2(p.y, p.x)
    k = 0.85 * smooth(math.radians(62), math.radians(22), ph) * smooth(1.15, 0.95, p.z) \
        * (0.6 + 0.4 * smooth(0.5, 1.1, p.z))
    c = smooth(1.40, 0.80, p.z)
    pw = pauldron_w(p)
    w = {"Cape": c * (1 - k)}
    for b, v in pw.items():
        w[b] = w.get(b, 0.0) + (1 - c) * (1 - k) * v
    w["LeftUpperArm"] = w.get("LeftUpperArm", 0.0) + k
    return w


def add_cape_bone(body):
    """Bone "Cape" (child of UpperTorso) at the cape's hinge across the back: the lower part swings back on it."""
    arm = body.arm
    bpy.context.view_layer.objects.active = arm
    arm.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm.data.edit_bones.new("Cape")
    eb.head = CAPE_HINGE
    eb.tail = CAPE_HINGE + Vector((0, 0, 0.3))
    eb.align_roll(Vector((0, -1, 0)))
    eb.parent = arm.data.edit_bones["UpperTorso"]
    bpy.ops.object.mode_set(mode="OBJECT")
    arm.select_set(False)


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
    skirt = build_skirt_left(I)
    both(p, skirt, skirt_w("Left"))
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
    belt = build_belt(I, variant, bvh)
    p.add(belt, rigid("LowerTorso"))
    bald, bpath = build_baldric(I, bvh)
    p.add(bald, torso_w)
    p.add(build_buttons(I, bvh, bpath), torso_w)

    P["Naramiennik"] = Piece("Naramiennik")  # filled after the cape (the dome rides over it)
    global CAPE_UNDER
    CAPE_UNDER = None
    _, _, lames = build_pauldron(I)

    p = P["Karwasze"] = Piece("Karwasze")
    both(p, build_bracer_left(I), rigid("LeftLowerArm"))

    p = P["Szal"] = Piece("Szal")
    p.add(build_scarf(I, bvh), rigid("UpperTorso"))

    # the cape drapes over what lies under it (rest pose): torso, left sleeve and lames, belt with its baldric, skirt
    hull = Sub()
    for sub in (torso, sl, lames, belt, bald, skirt, skirt.mirrored(own=False)):
        hull.extend(sub)
    hbvh = BVHTree.FromPolygons([tuple(q) for q in hull.co], hull.faces)
    p = P["Peleryna"] = Piece("Peleryna")
    cape, rows = build_cape(I, hbvh)
    p.add(cape, cape_w)
    flap = build_cape_flap(I, hbvh)
    p.add(flap, flap_w)
    K.ISL["cape"].params["nfaces"] = len(cape.faces) + len(flap.faces)  # the poke-through test: cape and flap
    p.add(build_fur(I), rigid("UpperTorso"))
    # the dome rides over the hanging cape (the flap on the chest comes out from under the fur, inside the dome's
    # inner rim)
    CAPE_UNDER = BVHTree.FromPolygons([tuple(q) for q in cape.co], cape.faces)
    p = P["Naramiennik"]
    dome, herb, lames = build_pauldron(I)
    CAPE_UNDER = None
    p.add(dome, pauldron_w)
    p.add(herb, pauldron_w)
    p.add(lames, rigid("LeftUpperArm"))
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


def channels(U, V, sp):
    """Channel quilting: tubes along v (down the arm), `sp` apart; the same (height, da, db) as quilt()."""
    a = U / sp
    da = np.abs(a - np.round(a)) * sp
    q = np.clip(da / (sp / 2), 0, 1)
    return np.sin(q * PI / 2) ** 0.7, da, np.full(U.shape, 9.0)


def st_gambeson(U, V, isl):
    """Quilted diamonds on the torso and skirt; v3: the sleeves channel-quilted (tubes down the arm), a step darker."""
    p = isl.params
    base = C(p.get("base", STEELBLUE))
    sp = p.get("sp", 0.25)
    if "channels" in p:
        sp = p["channels"]
        h, da, db = channels(U, V, sp)
        hl, _, _ = channels(U - 0.012, V, sp)
        base = base * 0.88
    else:
        h, da, db = quilt(U, V, sp)
        hl, _, _ = quilt(U, V - 0.02, sp)
    tone = 0.66 + 0.40 * h + 0.22 * (h - hl)
    n = K.fbm(U, V, 5, 4, 1)
    fine = K.vnoise(U, V, 140, 2)
    col = base[None, None, :] * (tone * (0.9 + 0.2 * n) * (0.96 + 0.08 * fine))[..., None]
    # a warmer, faded tone on the tops of the puffs
    col = K.lerp(col, C("#56707A") * (0.85 + 0.3 * n[..., None]), (h ** 3) * 0.35)
    # grooves and thread stitches along the diamond lines
    gw = 0.009 * sp / 0.25 + 0.002
    groove = np.minimum(da, db) < gw
    col = np.where(groove[..., None], col * 0.55, col)
    th = C("#BDB49C")
    if "channels" in p:
        s1 = (da < 0.0045) & K.dash(V, 0.034)
        s2 = np.zeros(U.shape, bool)
    else:
        s1 = (da < 0.0045) & K.dash((U - V) / math.sqrt(2), 0.034)
        s2 = (db < 0.0045) & K.dash((U + V) / math.sqrt(2), 0.034)
    col = np.where((s1 | s2)[..., None], th * (0.75 + 0.2 * n[..., None]), col)
    hgt = 0.022 * h * (sp / 0.25) ** 0.5
    L = p.get("L", isl.gb[1] - isl.gb[0])
    if "front_u" in p:
        du = wrapd(U, p["front_u"], L)
        pl = du < 0.05
        col = np.where(pl[..., None], base * (0.80 + 0.12 * n[..., None]) * (0.97 + 0.06 * fine[..., None]), col)
        hgt = np.where(pl, 0.014 + 0.004 * np.cos(du / 0.05 * PI / 2), hgt)
        st = (np.abs(du - 0.04) < 0.005) & K.dash(V, 0.034)
        col = np.where(st[..., None], th * 0.85, col)
        edge = np.abs(du - 0.05) < 0.006
        col = np.where(edge[..., None], col * 0.6, col)
    seams = list(p.get("seams", []))
    if "seam_u" in p:
        seams.append(p["seam_u"])
    for su in seams:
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
    if p.get("sleeve"):
        # leather binding at the wrist end, worn lighter at the edge; grime towards the cuff
        ve = p.get("v_end", isl.gb[2] + 0.05)
        band = V < ve + 0.05
        lc = C(LEATHER_D) * (0.85 + 0.35 * K.fbm(U, V, 30, 3, 8)[..., None])
        lc = K.lerp(lc, C("#7A6650"), K.sstep(ve + 0.012, ve, V) * 0.6)
        col = col * (0.84 + 0.16 * K.sstep(ve, ve + 0.35, V))[..., None]
        col = np.where(band[..., None], lc, col)
        hgt = np.where(band, 0.02, hgt)
        st = (np.abs(V - (ve + 0.028)) < 0.005) & K.dash(U, 0.03)
        col = np.where(st[..., None], C("#C9B68E"), col)
    if p.get("hem"):
        # leather binding on the slits; v3: a 0.15 wide dark brown hem band (#3B2A1F) with a red piping above it;
        # the lowest 0.3 studs a fifth darker (dust, mud splashes)
        d = edist(U, V, isl, "blr")
        vb = V - isl.gb[2]
        col = col * (1 - 0.20 * K.sstep(0.32, 0.22, vb))[..., None]
        mud = K.sstep(0.55, 0.75, K.fbm(U, V, 9, 4, 17) + 0.35 * K.sstep(0.3, 0.0, vb)) * K.sstep(0.3, 0.05, vb)
        col = K.lerp(col, C("#3A2E24") * (0.8 + 0.3 * n[..., None]), mud * 0.55)
        col = wear(col, U, V, isl, "blr", 0.12, "#7E9198", 0.5)
        HB = 0.15
        hem_d = np.minimum(vb, 9.0)
        band = (d < 0.045) | (hem_d < HB)
        lc = C(LEATHER_D) * (0.85 + 0.35 * K.fbm(U, V, 30, 3, 7)[..., None])
        lc = K.lerp(lc, C("#7A6650"), K.sstep(0.012, 0.0, d) * 0.7)
        # the hem band's own pattern: a running zigzag stitch in faded thread
        zig = 0.075 + 0.03 * (4 * np.abs(np.mod(U / 0.11, 1) - 0.5) - 1)
        zs = (hem_d < HB) & (np.abs(hem_d - zig) < 0.006) & (d > 0.045)
        lc = np.where(zs[..., None], C("#9C8A6A") * (0.85 + 0.2 * n[..., None]), lc)
        col = np.where(band[..., None], lc, col)
        hgt = np.where(band, 0.024 + 0.006 * K.sstep(0.045, 0.02, d), hgt)
        # red piping along the band's top edge
        pip = (np.abs(hem_d - HB - 0.008) < 0.009) & (d > 0.04)
        col = np.where(pip[..., None], C(RED) * (0.8 + 0.3 * n[..., None]), col)
        hgt = np.where(pip, 0.03, hgt)
        st = (np.abs(d - 0.028) < 0.005) & K.dash(np.where(np.abs(V - isl.gb[2]) < 0.06, U, V), 0.032)
        st = st | ((np.abs(hem_d - (HB - 0.02)) < 0.0045) & K.dash(U, 0.032) & (d > 0.045))
        col = np.where(st[..., None], C("#C9B68E"), col)
    return col, hgt


def st_lining(U, V, isl):
    n = K.fbm(U, V, 8, 3, 9)
    h, da, db = quilt(U, V, 0.25)
    col = C("#8E8676")[None, None, :] * (0.75 + 0.25 * h + 0.1 * n)[..., None]
    return col, 0.008 * h


def st_linen(U, V, isl):
    p = isl.params
    base = C("#A9A293") if p.get("dark") else C(p.get("base", LINEN))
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
    col = wear(col, U, V, isl, p.get("edges", ""), 0.05, "#CFC6B2" if p.get("base") else "#E4DFD2", 0.4)
    return col, hgt


def st_wool(U, V, isl):
    p = isl.params
    base = C(TROUSER)  # v3: #5F5242 warm brown wool, apart from the near-black boots and the dark belt
    n = K.fbm(U, V, 5, 4, 13)
    tw = np.sin(2 * PI * (U + V) / 0.028)
    col = base[None, None, :] * (0.84 + 0.3 * n + 0.07 * tw)[..., None]
    col = K.lerp(col, C("#4A3F33"), K.sstep(0.5, 0.75, K.fbm(U, V, 3, 3, 14)) * 0.4)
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
        col = K.lerp(col, C("#7A6A55"), g * 0.40 * (0.6 + 0.6 * n))
        # a darned patch just above the knee, off centre
        pu, pv = fu + 0.10, kv + 0.17
        inside = (np.abs(U - pu) < 0.085) & (np.abs(V - pv) < 0.075)
        pc = C("#3E3427") * (0.85 + 0.3 * K.fbm(U, V, 20, 3, 15)[..., None])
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
    if p.get("studs"):
        # brass studs in pairs along the belt (painted with their height: the geometry ones cost 240 triangles);
        # the belt's pattern u runs across it, v along it (the buckle at 3/4 of the way round)
        g = isl.gb
        L = g[3] - g[2]
        um = (g[0] + g[1]) / 2
        per = L / 24
        cv = (np.round((V - g[2]) / per - 0.5) + 0.5) * per + g[2]
        front = wrapd(cv, g[2] + L * 0.75, L) < L * 0.09  # none by the buckle
        for du in (-0.045, 0.045):
            r = np.sqrt((V - cv) ** 2 + (U - um - du) ** 2)
            m = (r < 0.022) & ~front
            sh = np.clip(1 - r / 0.022, 0, 1)
            bc = C(BRASS) * (0.65 + 0.6 * sh ** 0.7)[..., None]
            bc = K.lerp(bc, C("#F1D79A"), np.exp(-(((V - cv + 0.007) ** 2 + (U - um - du - 0.007) ** 2) / 0.00004)) * 0.8)
            ring = (r >= 0.022) & (r < 0.03) & ~front
            col = np.where(ring[..., None], col * 0.55, col)
            col = np.where(m[..., None], bc, col)
            hgt = np.where(m, hgt + 0.012 * sh ** 0.5, hgt)
    if p.get("mud"):
        # dried mud: up the shaft from below, thick round the sole and the toe
        g = isl.gb
        vb = (V - g[2]) / max(1e-3, g[3] - g[2])
        n2 = K.fbm(U, V, 7, 4, 27)
        if p["mud"] == "shaft":
            reach = 0.42 + 0.25 * n2
            m = K.sstep(reach, reach - 0.18, vb) * K.sstep(0.35, 0.6, n2 + 0.3 * (1 - vb))
        else:  # the foot: rings round the foot (bottom at u = 3/4 of the ring), heel to toe along v
            L = g[1] - g[0]
            low = K.sstep(0.36, 0.12, wrapd(U, g[0] + 0.75 * L, L) / L)
            m = K.sstep(0.3, 0.55, n2 * 0.6 + low * 0.7) * (0.5 + 0.5 * low)
        mc = K.lerp(C("#5A4A38"), C("#7A6A55"), K.vnoise(U, V, 60, 28))
        col = K.lerp(col, mc, m * 0.75)
        hgt = hgt + 0.004 * m
    return np.clip(col, 0, 1), hgt


def st_suede(U, V, isl):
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


def seg_dist(U, V, a, b):
    ax, ay = a
    bx, by = b
    dx, dy = bx - ax, by - ay
    t = np.clip(((U - ax) * dx + (V - ay) * dy) / (dx * dx + dy * dy), 0, 1)
    return np.sqrt((U - ax - t * dx) ** 2 + (V - ay - t * dy) ** 2), t


def scratches(col, hgt, U, V, segs, hi, width=0.0035):
    """Bright scratches with a dark lower lip (a groove catching light on one side)."""
    for a, b in segs:
        d, t = seg_dist(U, V, a, b)
        taper = np.sin(np.clip(t, 0, 1) * PI) ** 0.5
        m = d < width * taper
        lip = (d >= width * taper) & (d < 2.2 * width * taper) & (V < a[1] + (b[1] - a[1]) * t)
        col = np.where(lip[..., None], col * 0.6, col)
        col = np.where(m[..., None], K.lerp(col, hi, 0.85), col)
        hgt = np.where(m, hgt - 0.003, hgt)
    return col, hgt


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
    col = base[None, None, :] * (0.80 + 0.26 * streak + 0.12 * n)[..., None]
    px = 1.0 / (isl.scale or 100.0)  # one atlas pixel in studs (v3: bright edges are one pixel wide)
    if not p.get("radial"):
        # painted reflection band and a lighter top (the dome gets its own radial shading below)
        col = col * (0.84 + 0.22 * vn + 0.16 * np.exp(-((vn - 0.66) / 0.09) ** 2))[..., None]
    grime = K.sstep(0.55, 0.8, K.fbm(U, V, 4, 3, 53))
    col = K.lerp(col, lo, grime * 0.22)
    sc = np.abs(K.fbm(U, V, 12, 2, 54) - 0.5) < 0.0022
    col = np.where(sc[..., None], np.minimum(col * 1.18, 1), col)
    hgt = np.zeros(U.shape)
    if p.get("hammer"):
        # hammer dents: small facets the normal map turns into glints
        dent = K.vnoise(U, V, 22, 56)
        hgt = hgt + 0.006 * dent
        col = col * (0.94 + 0.12 * dent)[..., None]
    if p.get("radial"):
        c0 = p["radial"]
        r = np.sqrt((U - c0) ** 2 + (V - c0) ** 2)
        # v3: a soft sheen on the crown, 25 % darker towards the rim
        col = col * (1.06 - 0.31 * K.sstep(0.06, 0.62, r))[..., None]
        # the dark step before the rim and a one-pixel bright edge
        col = K.lerp(col, lo, np.exp(-((r - 0.585) / 0.016) ** 2) * 0.65)
        col = K.lerp(col, hi, (np.abs(r - 0.612) < px * 0.6) * 0.8)
        if "ridge_v" in p:
            # the crest: a one-pixel bright line on its top, shadowed flanks either side (a bevel)
            dv = V - p["ridge_v"]
            col = K.lerp(col, lo, (np.exp(-((dv - 0.07) / 0.03) ** 2) + np.exp(-((dv + 0.07) / 0.03) ** 2)) * 0.5)
            col = K.lerp(col, col * 1.25, np.exp(-(dv / 0.03) ** 2) * 0.6)
            col = K.lerp(col, hi, (np.abs(dv) < px * 0.6) * 0.85)
            hgt = hgt + 0.016 * np.exp(-(dv / 0.04) ** 2)
        for ru, rv in p.get("rivets", []):
            rr = np.sqrt((U - ru) ** 2 + (V - rv) ** 2)
            col = col * (1 - 0.30 * K.sstep(0.055, 0.02, rr))[..., None]  # AO round the rivet
        col, hgt = scratches(col, hgt, U, V, [((0.45, 0.95), (0.62, 1.05)), ((0.88, 0.40), (1.02, 0.52)),
                                              ((0.30, 0.55), (0.36, 0.38)), ((0.98, 0.98), (1.12, 0.86))], hi)
    if p.get("scratches"):
        w, hh = g[1] - g[0], g[3] - g[2]
        segs = [((g[0] + w * a, g[2] + hh * b), (g[0] + w * c, g[2] + hh * d))
                for a, b, c, d in ((0.18, 0.35, 0.27, 0.62), (0.55, 0.70, 0.66, 0.45), (0.78, 0.30, 0.84, 0.55))]
        col, hgt = scratches(col, hgt, U, V, segs, hi)
    flags = p.get("edges", "")
    if flags:
        d = edist(U, V, isl, flags)
        col = K.lerp(col, hi, K.sstep(1.6 * px, 0.6 * px, d) * 0.8)  # v3: a one-pixel bright edge
        col = K.lerp(col, lo, K.sstep(0.022, 0.006, d) * K.sstep(0.0, 1.6 * px, d) * 0.25)
        groove = (d > 0.03) & (d < 0.04)
        col = np.where(groove[..., None], col * 0.65, col)
        hgt = hgt + 0.006 * K.sstep(0.035, 0.022, d) - 0.003 * groove
    if p.get("bright"):
        col = K.lerp(col, hi, 0.3)
    if p.get("dim"):
        col = col * p["dim"]
    if dark:
        col = col * 0.45
    return np.clip(col, 0, 1), hgt


def st_steel(U, V, isl):
    return st_metal(U, V, isl, C(isl.params.get("base", STEEL)), C(SILVER), C("#33373B"),
                    isl.params.get("dark", False))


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
    # the city's red (enamel) with a faint diaper pattern, darker towards the border
    col = C(RED)[None, None, :] * (0.85 + 0.3 * n)[..., None]
    a, b = (U + V) / 0.07, (U - V) / 0.07
    dd = np.minimum(np.abs(a - np.round(a)), np.abs(b - np.round(b)))
    col = np.where((dd < 0.05)[..., None], col * 0.84, col)
    col = col * (0.78 + 0.22 * K.sstep(0.0, 0.08, d))[..., None]
    border = d < 0.026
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
    """v3: a grizzled wolf-fur roll: dark roots (#3E3126) underneath and towards the neck, grey-buff tips on the top
    and outside, uneven clumps along the roll, fine strands painted round it (on its outer face they fall down)."""
    g = isl.gb
    L = g[1] - g[0]
    t = 2 * PI * (U - g[0]) / max(1e-3, L)  # 0 top, pi/2 outside, pi under, 3pi/2 towards the neck
    lit = 0.5 + 0.5 * np.cos(t - PI / 4)
    clump = K.fbm(U * 0.5, V, 7, 3, 94)  # irregular clumps along the roll
    wob = 0.06 * np.sin(2 * PI * V / 0.13 + 6 * clump)  # strands bend with the clump
    strand = K.vnoise(U * 0.07 + wob, V, 150, 91)
    strand2 = K.vnoise(U * 0.07 + wob, V, 60, 92)
    tone = np.clip(0.05 + 0.62 * lit ** 1.3 + 0.45 * (clump - 0.5) + 0.40 * (strand - 0.5) + 0.22 * (strand2 - 0.5),
                   0, 1)
    col = K.lerp(C("#3E3126"), C("#7A6B58"), np.clip(tone * 1.6, 0, 1))
    col = K.lerp(col, C("#BFB197"), np.clip(tone * 1.6 - 0.75, 0, 1))  # only the outermost tips pale
    col = K.lerp(col, C("#5C5148"), K.sstep(0.62, 0.85, K.fbm(U, V, 4, 3, 93)) * 0.35)  # grey patches
    return col, 0.025 * tone


def st_tuft(U, V, isl):
    """A tuft: the root (v = 0) dark, strands along it to grey-buff tips."""
    g = isl.gb
    vn = np.clip((V - g[2]) / max(1e-3, g[3] - g[2]), 0, 1)
    strand = K.vnoise(U, V * 0.08, 140, 95)
    tone = np.clip(0.30 + 0.55 * vn ** 0.9 + 0.40 * (strand - 0.5), 0, 1)
    col = K.lerp(C("#3E3126"), C("#A89A80"), tone)
    return col, 0.015 * strand


def st_horn(U, V, isl):
    """Ox horn: dark, translucent-looking near the mouthpiece, pale cream towards the bell, growth rings."""
    g = isl.gb
    vn = np.clip((V - g[2]) / max(1e-3, g[3] - g[2]), 0, 1)
    n = K.fbm(U, V, 9, 4, 121)
    col = K.lerp(C("#3A2B20"), C("#D8C8A2"), np.clip(vn ** 0.8 + 0.25 * (n - 0.5), 0, 1))
    rings = np.sin(2 * PI * V / 0.035 + 3 * n)
    col = col * (0.92 + 0.08 * rings)[..., None]
    streak = K.vnoise(U * 2.0, V * 0.1, 40, 122)
    col = col * (0.9 + 0.15 * streak)[..., None]
    return np.clip(col, 0, 1), 0.003 * rings


def st_cape(U, V, isl):
    """The city's red wool, a brass-thread binding (lamowka) on the hem and both edges, an inner band of a darker red
    with a brass running pattern, dust towards the hem."""
    n = K.fbm(U, V, 5, 4, 101)
    tw = np.sin(2 * PI * (U - V) / 0.028)
    col = C(CAPE_RED)[None, None, :] * (0.80 + 0.28 * n + 0.05 * tw)[..., None]
    col = K.lerp(col, C("#A8553F"), K.sstep(0.62, 0.85, K.fbm(U, V, 7, 3, 102)) * 0.22)
    hgt = 0.002 * tw
    g = isl.gb
    un = (U - g[0]) / max(1e-3, g[1] - g[0])
    fdown = np.clip(1 - (V - g[2]) / max(1e-3, g[3] - g[2]), 0, 1)
    fold = np.cos(2 * PI * CAPE_FOLDS * (un - 0.06))
    col = col * (0.84 + 0.22 * (0.5 + 0.5 * fold) * fdown ** 0.8 + 0.08 * (1 - fdown))[..., None]  # painted folds
    d = edist(U, V, isl, "blr")
    db = edist(U, V, isl, "b")
    vb = V - isl.gb[2]
    col = col * (1 - 0.18 * K.sstep(0.30, 0.0, vb))[..., None]
    band = (d > 0.032) & (d < 0.10)
    col = np.where(band[..., None], C("#62261B") * (0.85 + 0.3 * n[..., None]), col)
    along = np.where(db <= d + 1e-6, U, V)
    zig = 0.066 + 0.022 * (4 * np.abs(np.mod(along / 0.09, 1) - 0.5) - 1)
    zm = band & (np.abs(d - zig) < 0.0065)
    col = np.where(zm[..., None], C("#D2AA5A") * (0.85 + 0.25 * n[..., None]), col)
    trim = d < 0.032
    bc = C(BRASS) * (0.75 + 0.45 * K.vnoise(U, V, 90, 103)[..., None])
    bc = K.lerp(bc, C("#EBCB86"), K.sstep(0.018, 0.008, np.abs(d - 0.016)) * 0.5)
    col = np.where(trim[..., None], bc, col)
    hgt = np.where(trim, hgt + 0.008, np.where(zm, hgt + 0.003, hgt))
    col = wear(col, U, V, isl, "b", 0.05, "#9A5E4A", 0.35)
    return np.clip(col, 0, 1), hgt


def st_cape_in(U, V, isl):
    n = K.fbm(U, V, 6, 4, 111)
    col = C(NAVY)[None, None, :] * (0.85 + 0.3 * n)[..., None]
    return col, 0.0 * n


STYLES = {
    "gambeson": st_gambeson, "lining": st_lining, "linen": st_linen, "wool": st_wool,
    "leather": st_leather, "suede": st_suede, "sole": st_sole, "steel": st_steel, "brass": st_brass,
    "iron": st_iron, "grip": st_grip, "herb": st_herb, "medal": st_medal, "scarf": st_scarf, "fur": st_fur,
    "cape": st_cape, "cape_in": st_cape_in, "tuft": st_tuft, "horn": st_horn,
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
    lantern(herb, w, h * 0.98, h * 0.70, (214, 176, 96), (255, 226, 150), (52, 30, 14))
    # two stars of the town either side of the lantern's handle (brass)
    for sx in (-1, 1):
        c = px(herb, w + sx * w * 0.66, h * 1.56)
        r = herb.scale * 0.024
        d.polygon([(c[0] + r * math.cos(a) * (1 if k % 2 == 0 else 0.45), c[1] + r * math.sin(a) * (1 if k % 2 == 0 else 0.45))
                   for k, a in enumerate(-PI / 2 + PI * i / 4 for i in range(8))], fill=(222, 186, 104))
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


BASE_LAYERS = ("Koszula", "Spodnie", "Przeszywanica", "Buty")


def bake_split_ao(objs, P):
    """v3: the base layers' AO is baked with the outer layers (belt and baldric, pauldron, bracers, scarf, cape) out of
    the render, so a layer taken off leaves no shadow on the gambeson; the outer layers' AO sees everything."""
    outer = [ob for k, ob in objs.items() if k not in BASE_LAYERS]
    base = [ob for k, ob in objs.items() if k in BASE_LAYERS]
    for ob in outer:
        ob.hide_render = True
    ao_base = K.bake_ao(base, samples=24, distance=0.32)
    for ob in outer:
        ob.hide_render = False
    ao = K.bake_ao(outer, samples=24, distance=0.32)
    for k in BASE_LAYERS:
        for isl in set(P[k].sub.isl):
            if isl.rect and not isl.shared:
                x0, y0, w, h = isl.rect
                ao[y0:y0 + h, x0:x0 + w] = ao_base[y0:y0 + h, x0:x0 + w]
    return ao


def make(variant, templates, out, bake=True):
    lclib.clear()
    body = cialo_b.build(templates)
    add_cape_bone(body)
    skin_body(body)
    P, I = build_outfit(variant)
    dens = K.pack(list(K.ISL.values()))
    print("%s: atlas density %.1f px/stud" % (variant, dens))
    placeholder = [bpy.data.materials.new("tmp0"), bpy.data.materials.new("tmp1")]
    objs = {name: K.to_object(pc, body.arm, placeholder) for name, pc in P.items()}
    tris = {name: sum(len(p.vertices) - 2 for p in ob.data.polygons) for name, ob in objs.items()}
    print("%s: triangles %d %s" % (variant, sum(tris.values()), tris))
    used = sum(i.rect[2] * i.rect[3] for i in K.ISL.values() if i.rect)
    print("%s: atlas fill %.1f %%" % (variant, 100.0 * used / K.ATLAS ** 2))
    if not bake:
        return body, objs, tris, P
    col, nrm = paint(K.ISL.values())
    ao = bake_split_ao(objs, P)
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
    return body, objs, tris, P


def sheet_render(body, out, variant, samples=24):
    from PIL import Image

    cam, key, warm = K.look_scene((300, 440), samples)
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = 6.4
    centre = Vector((0, 0, 0.55))
    rows = []
    for pose in ("rest", "walk"):
        set_pose(body, pose)
        row = []
        for view in ("front", "three", "side", "back"):
            yaw = math.radians(lclib.VIEWS[view][0])
            d = Vector((math.sin(yaw), -math.cos(yaw), 0.18)).normalized()
            K.aim(cam, centre, centre + d * 12)
            K.place_lights(key, warm, d, centre)
            row.append(K.shoot(os.path.join(out, "_t.png")))
        rows.append(row)
    set_pose(body, "rest")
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


def player_render(body, out, variant, samples=24, views=(("kamera_gracza", 172.0), ("kamera_przod", 12.0))):
    """The game's camera: 35 studs off, 35 deg from above, 70 deg vertical field of view, over grey cobbles; one
    file per view (behind the back = the usual player view, and from the front), the full frame and a 3x crop."""
    from PIL import Image

    cam, key, warm = K.look_scene((960, 600), samples)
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
    set_pose(body, "walk")
    centre = Vector((0, 0, 0.3))
    paths = []
    for name, yaw in views:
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
        t = K.shoot(os.path.join(out, "_t.png"))
        W, H = t.size
        im = Image.new("RGB", (W + H, H), (30, 32, 36))
        im.paste(t, (0, 0))
        c = H // 6
        crop = t.crop((W // 2 - c, H // 2 - c - 6, W // 2 + c, H // 2 + c - 6)).resize((H, H), Image.NEAREST)
        im.paste(crop, (W, 0))
        pth = os.path.join(out, "%s_%s.png" % (variant, name))
        im.save(pth)
        paths.append(pth)
    set_pose(body, "rest")
    bpy.data.objects.remove(gr, do_unlink=True)
    return paths


def set_pose(body, name):
    """lclib's rest / walk, plus "run": a long running stride (legs +-48, the back knee 75, arms +-45, elbows 70);
    the bone "Cape" swings the cape's lower part back by CAPE_SWING (the game drives it from Logic/ClothSway)."""
    arm = body.arm

    def rot(bone, deg):
        b = arm.data.bones[bone]
        ax = (b.matrix_local.to_3x3().inverted() @ X).normalized()
        arm.pose.bones[bone].matrix_basis = Matrix.Rotation(math.radians(deg), 4, ax)

    if name != "run":
        body.pose(name)
        if name in CAPE_SWING and "Cape" in arm.pose.bones:
            rot("Cape", CAPE_SWING[name])
            bpy.context.view_layer.update()
        return
    body.pose("rest")

    rot("LeftUpperLeg", -48)
    rot("LeftLowerLeg", 25)
    rot("RightUpperLeg", 40)
    rot("RightLowerLeg", 75)
    rot("LeftUpperArm", 45)
    rot("LeftLowerArm", -40)
    rot("RightUpperArm", -45)
    rot("RightLowerArm", -70)
    if "Cape" in arm.pose.bones:
        rot("Cape", CAPE_SWING["run"])
    bpy.context.view_layer.update()


LINING = ("lining", "linen_in", "leather_in", "steel_in", "cape_in")
LAYER = {"Spodnie": 1, "Koszula": 2, "Przeszywanica": 3, "Buty": 4}  # the rest (straps, plates, scarf, cape): 9


def world_mesh(ob):
    dg = bpy.context.evaluated_depsgraph_get()
    eo = ob.evaluated_get(dg)
    me = eo.to_mesh()
    mw = eo.matrix_world
    m3 = mw.to_3x3()
    co = [mw @ v.co for v in me.vertices]
    nr = [(m3 @ v.normal).normalized() for v in me.vertices]
    polys = [tuple(p.vertices) for p in me.polygons]
    eo.to_mesh_clear()
    return co, nr, polys


def outer_verts(piece):
    """Vertex indices on a piece's outside faces (not linings)."""
    out = set()
    for f, isl in zip(piece.sub.faces, piece.sub.isl):
        if not isl.name.split("_R")[0] in LINING:
            out.update(f)
    return out


def clip_check(body, objs, P, poses=("walk", "run"), reach=0.30):
    """Poke-through count: an inner surface's vertex that a layer covered in the rest pose (a ray out along its
    normal hits that layer within `reach`) and in the pose has the layer behind it instead (no hit ahead, a hit
    behind). Inner surfaces: the body (not the head and hands) and the cloth layers under the others."""
    inner = {"body:" + k: (ob, None) for k, ob in body.parts.items() if k not in ("Head", "LeftHand", "RightHand")}
    for name in ("Koszula", "Spodnie", "Przeszywanica", "Buty"):
        inner[name] = (objs[name], outer_verts(P[name]))
    set_pose(body, "rest")
    rest = {k: world_mesh(ob) for k, ob in objs.items()}
    bv = {k: BVHTree.FromPolygons(m[0], m[2]) for k, m in rest.items()}
    cover = {}
    for iname, (ob, vsel) in inner.items():
        co, nr, _ = world_mesh(ob)
        for vi in (vsel if vsel is not None else range(len(co))):
            best = None
            for oname, t in bv.items():
                if oname == iname or LAYER.get(oname, 9) <= LAYER.get(iname, 0):
                    continue
                hit = t.ray_cast(co[vi] + nr[vi] * 0.004, nr[vi], reach)
                if hit[0] is not None and (best is None or hit[3] < best[1]):
                    best = (oname, hit[3])
            if best:
                cover.setdefault(iname, []).append((vi, best[0]))
    report = {}
    for pose in poses:
        set_pose(body, pose)
        cur = {k: world_mesh(ob) for k, ob in objs.items()}
        bt = {k: BVHTree.FromPolygons(m[0], m[2]) for k, m in cur.items()}
        for iname, lst in cover.items():
            co, nr, _ = world_mesh(inner[iname][0])
            for vi, oname in lst:
                p, n = co[vi], nr[vi]
                if any(t.ray_cast(p + n * 0.004, n, 0.6)[0] is not None for k, t in bt.items() if k != iname):
                    continue  # something still covers it: not visible
                back = bt[oname].ray_cast(p, -n, reach)
                if back[0] is not None and back[3] > 0.006:
                    key = (pose, iname, oname)
                    c, mx, ps = report.get(key, (0, 0.0, []))
                    ps.append(p)
                    report[key] = (c + 1, max(mx, back[3]), ps)
    # the cape (v2b) against every other layer: intersecting faces in each pose (the fur roll is excluded: it is
    # meant to sit into the collar, the scarf and the baldric)
    if "Peleryna" in objs:
        nf = K.ISL["cape"].params["nfaces"]
        set_pose(body, "rest")
        co, _, polys = world_mesh(objs["Peleryna"])
        # the top band tucks under the fur on purpose: only the hanging part counts
        hang = [i for i in range(nf) if sum(co[v].z for v in polys[i]) / len(polys[i]) < 1.55]
        for pose in ("rest",) + tuple(poses):
            set_pose(body, pose)
            cur = {k: world_mesh(ob) for k, ob in objs.items()}
            co, _, polys = cur["Peleryna"]
            polys = [polys[i] for i in hang]
            cb = BVHTree.FromPolygons(co, polys)
            for k, (c2, _, p2) in cur.items():
                if k == "Peleryna":
                    continue
                ov = cb.overlap(BVHTree.FromPolygons(c2, p2))
                if ov:
                    q = sum((co[v] for v in polys[ov[0][0]]), Vector()) / len(polys[ov[0][0]])
                    report[(pose, "Peleryna", k)] = (len(ov), 0.0, [q])
    set_pose(body, "rest")
    for (pose, a, b), (c, mx, ps) in sorted(report.items()):
        print("clip %-5s %-22s through %-14s %4d verts, deepest %.3f  at %s" % (
            pose, a, b, c, mx, " ".join("(%.2f %.2f %.2f)" % tuple(q) for q in ps[:4])))
    print("clip total: %d" % sum(r[0] for r in report.values()))
    return report


def write_report(path, variant, tris, rep):
    import json

    out = {
        "rzecz": "postac.straznik_bramy", "wersja": variant,
        "trojkaty": {"warstwy": tris, "razem": sum(tris.values()), "limit_razem": 12000, "limit_warstwa": 4000,
                     "max_warstwa": max(tris.values())},
        "atlas": {"rozmiar": K.ATLAS, "normal": True,
                  "wypelnienie_proc": round(100.0 * sum(i.rect[2] * i.rect[3] for i in K.ISL.values() if i.rect)
                                            / K.ATLAS ** 2, 1)},
        "przebicia": {
            "metoda": "clip_check: wierzcholki warstw wewnetrznych (cialo bez glowy i dloni, Koszula, Spodnie, "
                      "Przeszywanica, Buty) zakryte w spoczynku i odsloniete w pozie; Peleryna (czesc wiszaca) "
                      "przeciecia trojkatow z kazda warstwa",
            "pozy": {"walk": "lclib walk + Cape 10 st.", "run": "krok biegu: nogi +-48, kolano 75, rece +-45, Cape 16 st."},
            "razem": sum(r[0] for r in rep.values()),
            "uwagi": [
                "warstwy wewnetrzne: liczba wierzcholkow odslonietych w pozie, glebokosc w studach",
                "Peleryna: liczba par przecinajacych sie trojkatow (glebokosc niemierzona, 0.0)",
                "wpisy Peleryna/Przeszywanica w rest i walk lezą pod czasza naramiennika (niewidoczne z zewnatrz)",
            ],
            "lista": [{"poza": k[0], "co": k[1], "przez": k[2], "wierzcholki": r[0], "glebokosc": round(r[1], 3),
                       "gdzie": [[round(c, 2) for c in q] for q in r[2][:3]]} for k, r in sorted(rep.items())],
        },
    }
    for pose in ("walk", "run"):
        out["przebicia"][pose] = sum(r[0] for k, r in rep.items() if k[0] == pose)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print("report", path)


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
    ap.add_argument("--variant", default="v3")
    ap.add_argument("--report", default="")
    ap.add_argument("--only", default="sheet,close,player,glb")
    ap.add_argument("--samples", type=int, default=24)
    args = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else None)
    os.makedirs(args.out, exist_ok=True)
    templates = args.templates.rstrip("/") + "/"
    only = set(args.only.split(","))
    for v in args.variant.split(","):
        body, objs, tris, P = make(v, templates, args.out, bake="check" not in only or len(only) > 1)
        if "check" in only:
            rep = clip_check(body, objs, P)
            if args.report:
                write_report(args.report, v, tris, rep)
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
