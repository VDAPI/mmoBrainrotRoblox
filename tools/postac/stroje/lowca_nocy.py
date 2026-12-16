"""Outfit "Łowca Nocy" (postac.lowca_nocy): the Vaelthorn night hunter, Hunter (Łowca) class outfit, on body B v3
(tools/postac/cialo_b.py: chest 1.65, shoulders 1.69, arm axis x 0.955, ankle -1.95, soles at -2.223).

Signature (reads from the player camera, which looks from behind and above): a dark scarf wound round the lower half
of the block head (the eyes stay free), knotted at the back of the head with two long loose ends blowing back and out,
and a slanting knife bandolier across the chest that goes on over the back, where it carries a crossbow.

Variants (v1):
  v1a  asymmetric half-cloak (dusk navy, rust lining) over the left shoulder: its front edge runs from the chest over
       the shoulder down the arm, the hem slants across the back from the left knee up to the right shoulder blade;
       a silver crescent clasp with a chain across the chest; the crossbow hangs diagonally on the back strap (prod
       over the right shoulder blade); the scarf's ends blow to the left
  v1b  a symmetric shoulder capelet to the elbows with a dagged hem and a stiff stand collar; the crossbow upright
       along the spine, its prod across the capelet
Both: grey linen cuffs, dusky plum wool tunic (sleeves, split skirt with a silver-thread hem band), dark leather
jerkin closed by three buckled straps over the front gap, two rows of riveted hip tabs, leather bracers with straps
and silver rivets, graphite trousers, tall boots with a turned cuff and two buckled straps, a belt with a steel buckle,
two pouches, three vials in a leather holder and a belt knife, the knife bandolier (five throwing knives with ring
pommels in loops) over the right shoulder.

Layers (each its own object, skinned to body B's armature + bone "Cape", so they can become Roblox layers):
  Koszula   linen cuffs
  Spodnie   graphite wool trousers (seat, legs)
  Kaftan    plum wool tunic: torso, sleeves with a set-in crown, split skirt
  Kubrak    leather jerkin: front gap with three buckled straps, two rows of hip tabs
  Buty      tall boots: shafts, turned cuffs, buckled straps, feet
  Pas       belt, buckle, pouches, vial holder and vials, belt knife, the bandolier with its knives
  Karwasze  leather bracers with straps and buckles
  Peleryna  half-cloak (v1a) / capelet and stand collar (v1b), clasp and chain
  Kusza     crossbow on the back (stock, steel prod, string, stirrup, lock)
  Chusta    the scarf: NOT layered clothing - a head accessory (weights: Head; v3: the loose ends on bones
            ScarfTailL/R), see WPISY.md

Texture: one 1024 atlas painted from each island's stud coordinates (lowca_nocy_kit), AO baked in Cycles (base
layers without the outer layers as occluders), a normal map from the same height functions, metalness and roughness
maps. Roblox layered clothing has colour, normal, metalness and roughness only: `roblox` renders with only those.

CLI: /tmp/bpyenv/bin/python -I tools/postac/stroje/lowca_nocy.py --templates DIR --out DIR [--variant v1a|v1b|v2|v3]
     [--only check,glb,sheet,close,player,roblox] [--report FILE]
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
import lowca_nocy_kit as K  # noqa: E402
from lowca_nocy_kit import X, Y, Z, C, Piece, Sub, island, rigid, smooth  # noqa: E402

PI = math.pi
G = cialo_b.GROUND
D2R = math.radians

# palette (KARTA.md, direction C "chłodny zmierzch"): graphite, dusk plum, muted navy, dark leather; silver and steel
# metal; one warm accent: rust (cloak lining, scarf stripes, piping)
LINEN, LINEN_D = "#7C776E", "#5E5A53"
PLUM, PLUM_L, PLUM_D = "#4E3A52", "#665070", "#34263A"
GRAPHITE = "#3F434A"
NAVY, NAVY_L, NAVY_D = "#2F3B55", "#4B5A78", "#1E2639"
NAVY2 = "#36445F"  # v2: a step lighter (the cloak read almost black in the Roblox maps)
JERK, JERK2 = "#3B2E27", "#47382F"
TAN, TAN2 = "#7A5A3E", "#8E6C4C"
TAN_V2, TAN2_V2 = "#9C714A", "#B4885C"  # the bandolier: lighter leather, the diagonal reads on the dark jerkin
LEATH_D, LEATH_D2 = "#30251E", "#3C2F26"
BOOT, BOOT2 = "#2C231E", "#3A2E27"
RUST, RUST_D, RUST_L = "#A2442F", "#7A3426", "#C0623F"
SILVER, STEEL, STEEL_D = "#C9CED6", "#8C9298", "#4A4F56"
SCARF, SCARF_L, SCARF_D = "#6A2E27", "#8A4434", "#43201B"  # oxblood-rust: the warm accent on the signature
WOOD, WOOD_L = "#5E4230", "#80603F"
THREAD = "#AEB4BE"  # silver-grey thread

VARIANTS = {
    "v1a": dict(cloak="half", bow="diag", tails="left", ncol=25, nrow=11, folds=5, fold=0.10, flare=0.16),
    "v1b": dict(cloak="capelet", bow="up", tails="both", ncol=27, nrow=7, folds=6, fold=0.07, flare=0.14),
}
# v2 (v1a chosen: the slanting half-cloak and the diagonal crossbow break the outline from behind, v1b's capelet reads
# as a generic shoulder cape): a compact scarf island (the roll and the knot apart: the band got 4x the pixels), a
# diagonal over-wrap round the head, fewer slanting turns painted on the band, a bigger knot, wider and longer loose
# ends that twist less (they read flat from behind), a lighter tan bandolier with dark loops (the knives read on it),
# a silver-thread crescent and stars on the cloak's left shoulder blade, the cloak a step lighter and denser in texels
VARIANTS["v2"] = dict(VARIANTS["v1a"], v2=True)
# v3 (critic 3.8): dark soles (the relabelled sole faces kept their boot UVs outside the sole island), the scarf's
# loose ends longer and skinned to two bones (rest skew ~8 deg, lifted ~15 deg walking, ~37 deg running), the cowl's
# top edge broken (higher on the nose bridge, lower at the sides) and two diagonal folds of unequal width instead of
# even horizontal turns, silver #C9CED6 with dark edges and real metalness (it rendered white), vials desaturated,
# a wider brown bandolier with steel-bladed knives (two on the back run), quilted sleeves with an elbow patch, the
# cloak darker towards #1E2A44
VARIANTS["v3"] = dict(VARIANTS["v2"], v3=True)
V3 = False  # set per build: painting helpers shared by all variants read it
NAVY3 = "#27334C"
BANDO3, BANDO3_2 = "#7A5A3C", "#87664A"
SOLE3 = "#2A211B"
SILVER_E = "#6E737A"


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


def sleeve_w3(side):
    """v3: the elbow's blend narrow in the crease (front) and wide at the elbow's point (puffed); the sleeve's inner crown
    under the jerkin's armhole (towards the body, below the shoulder) partly follows the chest, so it stays under the
    jerkin when the arm swings (v2: the tunic poked through the jerkin at the armpit when running)."""
    def f(p):
        fr = smooth(0.05, -0.12, p.y)  # the crease (front): narrow; the elbow's point (back): wide, with room
        lo = (1 - fr) * smooth(0.95, 0.67, p.z) + fr * smooth(0.85, 0.76, p.z)
        w = {side + "UpperArm": 1 - lo, side + "LowerArm": lo}
        kt = 0.8 * smooth(AX - 0.08, AX - 0.22, p.x) * smooth(0.98, 1.12, p.z) * smooth(1.34, 1.24, p.z)
        if kt > 0:
            w = {k: v * (1 - kt) for k, v in w.items()}
            w["UpperTorso"] = kt
        return w
    return f


def leg_w3(side):
    """v3: the trousers' knee: a narrow blend over the kneecap and a wide one in the crease (back), with room there."""
    kz = cialo_b.JOINTS["LeftKnee"][2]

    def f(p):
        up = smooth(-0.10, 0.12, p.z)
        fr = smooth(0.02, -0.15, p.y)  # the kneecap (front): narrow; the crease (back): wide
        lo = (1 - fr) * smooth(-0.86, -1.07, p.z) + fr * smooth(kz + 0.07, kz - 0.07, p.z)
        return {"LowerTorso": up, side + "UpperLeg": (1 - up) * (1 - lo), side + "LowerLeg": (1 - up) * lo}
    return f


def leg_w(side):
    def f(p):
        up = smooth(-0.10, 0.12, p.z)
        lo = smooth(-0.86, -1.14, p.z)
        return {"LowerTorso": up, side + "UpperLeg": (1 - up) * (1 - lo), side + "LowerLeg": (1 - up) * lo}
    return f


def boot_w(side):
    def f(p):
        k = smooth(-1.84, -1.96, p.z)
        return {side + "Foot": k, side + "LowerLeg": 1 - k}
    return f


def mirror_w(fn_left):
    def f(p):
        w = fn_left(Vector((-p.x, p.y, p.z)))
        return {("Right" + k[4:] if k.startswith("Left") else "Left" + k[5:] if k.startswith("Right") else k): v
                for k, v in w.items()}
    return f


def both(piece, sub, wl):
    piece.add(sub, wl)
    piece.add(sub.mirrored(), mirror_w(wl))



# ---------------------------------------------------------------------------------------------------------------
# islands


def islands(variant):
    cfg = VARIANTS[variant]
    I = {}
    I["torso"] = island("torso", "woolp", 0.55, collar=True)
    I["skirt"] = island("skirt", "woolp", 1.0, hem=True)
    I["sleeve"] = island("sleeve", "woolp", 1.0, sleeve=True)
    I["lining"] = island("lining", "lining", 0.3, shared=True)
    I["cuff"] = island("cuff", "linen", 1.1, edges="b", stitch="b", frill=True)
    I["linen_in"] = island("linen_in", "linen", 0.3, shared=True, dark=True)
    I["seat"] = island("seat", "wool", 0.4)
    I["leg"] = island("leg", "wool", 0.7)
    I["boot"] = island("boot", "leather", 0.9, base=BOOT, base2=BOOT2, creases=True, edges="", mud="foot")
    I["shaft"] = island("shaft", "leather", 1.0, base=BOOT, base2=BOOT2, creases=True, edges="t", mud="shaft",
                        seam_back=True, rim=True)
    I["bootcuff"] = island("bootcuff", "leather", 1.2, base="#3E3129", base2="#4A3A30", edges="b", stitch="b",
                           rivets="b", rim=True)
    I["sole"] = island("sole", "sole", 0.5)
    I["leather_in"] = island("leather_in", "leather", 0.25, shared=True, base="#251C16", base2="#2E231C", edges="")
    I["jerk"] = island("jerk", "jerkin", 1.25)
    I["tab"] = island("tab", "leather", 1.3, base=JERK, base2=JERK2, edges="lrb", stitch="lrb", rivets="b", rim=True)
    I["tab2"] = island("tab2", "leather", 1.3, base=LEATH_D, base2=LEATH_D2, edges="lrb", stitch="lrb", rim=True,
                       tool=True)
    I["belt"] = island("belt", "leather", 1.3, base="#2E241D", base2="#3B2E25", edges="lr", stitch="lr", studs=True)
    I["strap"] = island("strap", "leather", 1.1, shared=True, base="#3E3027", base2="#4C3B30", edges="lr", stitch="lr",
                        rim=True)
    I["band"] = island("band", "leather", 1.3, base="#33271F", base2="#3F3128", edges="lr", stitch="lr",
                       rivets="c", rim=True)
    v2 = cfg.get("v2", False)
    v3 = cfg.get("v3", False)
    bb, bb2 = (BANDO3, BANDO3_2) if v3 else ((TAN_V2, TAN2_V2) if v2 else (TAN, TAN2))
    I["bando"] = island("bando", "leather", 1.3, base=bb, base2=bb2, edges="lr", stitch="lr", rivets="lr", rim=True)
    I["loop"] = island("loop", "leather", 1.3, shared=True, base="#3A2A20" if v2 else "#5A4230",
                       base2="#46342A" if v2 else "#6A4E38", edges="lr", stitch="lr")
    I["pouch"] = island("pouch", "leather", 1.3, base="#4A3A2E", base2="#57463A", edges="", seam_back=True,
                        shared=True)
    I["flap"] = island("flap", "leather", 1.4, base="#30261F", base2="#3D3128", edges="lrt", stitch="lrt",
                       shared=True, rivets="lrt", rim=True)
    I["sheath"] = island("sheath", "leather", 1.4, base="#2A211B", base2="#382C24", edges="", tool=True, shared=True)
    I["grip"] = island("grip", "grip", 1.4, shared=True)
    I["silver"] = island("silver", "silver", 1.4, shared=True)
    I["steel_s"] = island("steel_s", "steel", 1.0, shared=True)
    I["steel_d"] = island("steel_d", "steeld", 1.2, shared=True)
    I["chain"] = island("chain", "chain", 1.6, shared=True)
    I["bracer"] = island("bracer", "leather", 1.4, base="#3A2C23", base2="#4A3A2E", edges="tb", stitch="tb",
                         rivets="tb", rim=True, tool=True)
    I["cloak"] = island("cloak", "cloak", 1.3 if v2 else 1.0, kind=cfg["cloak"], v2=v2, v3=v3)
    I["cloak_in"] = island("cloak_in", "cloak_in", 0.5)
    if cfg["cloak"] == "capelet":
        I["collar"] = island("collar", "cloak", 1.3, collar=True)
    I["scarf"] = island("scarf", "scarf", 1.5, band=True, v2=v2, v3=v3)
    I["scarf_k"] = island("scarf_k", "scarf", 1.4, knot=True) if v2 else I["scarf"]
    if v2:
        I["wrap"] = island("wrap", "scarf", 1.5, tail=True, wrap=True)
    if v3:
        I["wrap2"] = island("wrap2", "scarf", 1.4, knot=True, roll=True)
    I["bib"] = island("bib", "scarf", 1.5, bib=True)
    I["tail"] = island("tail", "scarf", 1.6, tail=True)
    I["scarf_in"] = island("scarf_in", "scarf_in", 0.5, shared=True)
    I["fringe"] = island("fringe", "cord", 1.2, shared=True, rust=True)
    I["wood"] = island("wood", "wood", 1.4, inlay=True)
    I["wood_s"] = island("wood_s", "wood", 1.0, shared=True)
    I["cord"] = island("cord", "cord", 1.2, shared=True)
    for k, c in (("glass_a", "#3E8C8A"), ("glass_b", "#7A4C9A"), ("glass_c", "#7FA35A")):
        I[k] = island(k, "glass", 1.6, shared=True, liquid=c)
    I["cork"] = island("cork", "wood", 1.0, shared=True, cork=True)
    return I


# ---------------------------------------------------------------------------------------------------------------
# helpers

def relabel(sub, f0, isl_a, isl_b, pred):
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


def axes_n(n):
    n = n.normalized()
    a = n.orthogonal().normalized()
    return (a, n.cross(a).normalized(), n)


def ray_out(bvh, origin, d, far=3.0):
    """The outermost surface along the ray origin + t*d (cast from far outside back in)."""
    d = d.normalized()
    hit = bvh.ray_cast(origin + d * far, -d, far)
    if hit[0] is None:
        return None, None
    n = hit[1]
    if n.dot(d) < 0:
        n = -n
    return hit[0], n


# ---------------------------------------------------------------------------------------------------------------
# tunic (Kaftan), cuffs (Koszula)

EXP = 2.5
TORSO = [  # (z, half width, half depth, centre y) of the wool tunic: body B v3 inside (chest 1.65 x 0.82)
    (0.20, 0.705, 0.430, 0.00), (0.40, 0.700, 0.428, 0.00), (0.62, 0.672, 0.418, 0.00),
    (0.95, 0.765, 0.445, -0.012), (1.26, 0.872, 0.458, -0.02), (1.47, 0.890, 0.440, -0.01),
    (1.625, 0.808, 0.398, 0.00), (1.745, 0.638, 0.342, 0.01), (1.84, 0.468, 0.300, 0.01),
    (1.90, 0.318, 0.270, 0.01), (1.945, 0.300, 0.258, 0.01), (1.93, 0.270, 0.235, 0.01),
]
SKIRT = [(-0.60, 0.905, 0.590), (-0.42, 0.858, 0.560), (-0.22, 0.808, 0.528), (0.0, 0.765, 0.500),
         (0.18, 0.735, 0.478), (0.36, 0.718, 0.465)]


def torso_dims(z):
    zs = [q[0] for q in TORSO[:-2]]
    return tuple(float(np.interp(z, zs, [q[k] for q in TORSO[:-2]])) for k in (1, 2, 3))


def skirt_dims(z):
    zs = [q[0] for q in SKIRT]
    return float(np.interp(z, zs, [q[1] for q in SKIRT])), float(np.interp(z, zs, [q[2] for q in SKIRT]))


def build_torso(I, dome=False):
    s = Sub()
    rings = [K.ring(Vector((0, cy, z)), X, Y, a, b, EXP, 16) for z, a, b, cy in TORSO]
    idx, us, vs = s.grid(rings, I["torso"])
    if dome:
        # v3: the hidden bottom cap domed up into the chest (the thighs' tops rise to z 0.26 in a stride)
        s.cap(idx[0], us, vs[0], Vector((0, 0, 0.46)), I["torso"])
    else:
        s.cap(idx[0], us, vs[0], Vector((0, 0, 0.16)), I["torso"], flip=True)
    I["torso"].params["collar_v"] = vs[-4]
    return s


def build_skirt_left(I):
    s = Sub()
    g = 0.03
    n = 15
    rows = []
    for k, (z, a, b) in enumerate(SKIRT):
        amp = 0.02 * (1 - k / (len(SKIRT) - 1))
        rows.append(K.ring(Vector((0, 0, z)), X, Y, a, b, EXP, n, t0=-PI / 2 + g, t1=PI / 2 - g,
                           mod=lambda t, amp=amp: 1 + amp * math.sin(6 * t + 0.6)))
    K.shell(s, rows, 0.03, I["skirt"], I["lining"], lambda p: Vector((p.x, p.y, 0)).normalized())
    return s


SH = Vector(cialo_b.JOINTS["LeftShoulder"])
EL = Vector(cialo_b.JOINTS["LeftElbow"])
WR = Vector(cialo_b.JOINTS["LeftWrist"])
AX = 0.955
SLEEVE_SHEAR = 0.70
SLEEVE = [(0.20, 0.182, 0.188), (0.36, 0.198, 0.204), (0.56, 0.214, 0.220), (0.78, 0.226, 0.232),
          (0.98, 0.236, 0.242), (1.18, 0.246, 0.252), (SH.z, 0.254, 0.260)]


def sleeve_r(z):
    zs = [q[0] for q in SLEEVE]
    return float(np.interp(z, zs, [q[1] for q in SLEEVE]))


def build_sleeve_left(I, elbow=False):
    s = Sub()
    prof = SLEEVE
    if elbow:
        # v3: two more rings round the elbow, so the crease can bend narrow
        prof = sorted(SLEEVE + [(z, sleeve_r(z) + 0.012, sleeve_r(z) + 0.02) for z in (0.68, 0.89)])
        prof = [(z, a + (0.01 if z == 0.78 else 0.0), b + (0.018 if z == 0.78 else 0.0)) for z, a, b in prof]
    if elbow:
        rings = [K.ring(Vector((AX, 0, z)), X, Y, a, b, 2.2, 12,
                        mod=lambda t, z=z: 1 + 0.16 * math.exp(-((z - EL.z) / 0.12) ** 2) * max(0.0, math.sin(t)) ** 2)
                 for z, a, b in prof]
    else:
        rings = [K.ring(Vector((AX, 0, z)), X, Y, a, b, 2.2, 12) for z, a, b in prof]
    for k in range(1, 4):
        th = PI / 2 * k / 4
        rings.append(K.ring(Vector((AX, 0, SH.z + 0.22 * math.sin(th))), X, Y, 0.254 * math.cos(th),
                            0.260 * math.cos(th), 2.2, 12))
    inner = [K.ring(Vector((AX, 0, 0.25)), X, Y, 0.168, 0.172, 2.2, 12)]
    idx, us, vs = s.grid(inner + rings, I["sleeve"])
    s.cap(idx[-1], us, vs[-1], Vector((AX, 0, SH.z + 0.22)), I["sleeve"])
    for i, p in enumerate(s.co):
        if p.z > SH.z:
            s.co[i] = Vector((p.x - SLEEVE_SHEAR * (p.z - SH.z), p.y, p.z))
    I["sleeve"].params["seam_u"] = us[-1] * 0.5
    I["sleeve"].params["v_end"] = vs[1]
    I["sleeve"].params["L"] = us[-1]
    return s


# ---------------------------------------------------------------------------------------------------------------
# shirt (Koszula), trousers (Spodnie)


def build_cuff_left(I):
    s = Sub()
    prof = [(0.235, 0.166), (0.175, 0.180), (0.115, 0.202)]
    rows = []
    for k, (z, r) in enumerate(prof):
        amp = 0.06 * (k / 2) ** 1.5
        rows.append(K.ring(Vector((AX, -0.005, z)), X, Y, r, r + 0.012, 2.0, 10,
                           mod=lambda t, amp=amp: 1 + amp * math.sin(7 * t)))
    rows.reverse()
    K.shell(s, rows, 0.014, I["cuff"], I["linen_in"], lambda p: Vector((p.x - AX, p.y, 0)).normalized(), closed=True)
    return s


def build_collar(I):
    s = Sub()
    prof = [(1.875, 0.322, 0.288), (1.925, 0.300, 0.268), (1.972, 0.306, 0.274)]
    rows = [K.ring(Vector((0, 0.01, z)), X, Y, a, b, 2.0, 16) for z, a, b in prof]
    K.shell(s, rows, 0.014, I["collar"], I["linen_in"], lambda p: Vector((p.x, p.y, 0)).normalized(), closed=True)
    return s


# ---------------------------------------------------------------------------------------------------------------
# trousers (Spodnie), buckle

def build_trousers(I, knee=False):
    seat = Sub()
    prof = [(-0.14, 0.53, 0.35), (0.06, 0.700, 0.420), (0.27, 0.708, 0.426), (0.48, 0.668, 0.405)]
    rows = [K.ring(Vector((0, 0, z)), X, Y, a, b, EXP, 18) for z, a, b in prof]
    idx, us, vs = seat.grid(rows, I["seat"])
    seat.cap(idx[0], us, vs[0], Vector((0, 0, -0.20)), I["seat"], flip=True)
    leg = Sub()
    kz = cialo_b.JOINTS["LeftKnee"][2]
    prof = [(-1.22, 0.281), (-1.10, 0.292), (kz, 0.300), (-0.80, 0.322), (-0.54, 0.338), (-0.26, 0.348),
            (-0.02, 0.352)]
    if knee:
        # v3: two more rings round the knee (a narrow crease at the back)
        prof = sorted(prof + [(kz - 0.06, 0.296), (kz + 0.07, 0.306)])
    rows = []
    for z, r in prof:
        amp = 0.03 * math.exp(-((z - kz) / 0.25) ** 2)
        # v3: room over the kneecap (the thigh's end and the shin's top both stick out there when the knee bends)
        wz = smooth(kz - 0.085, kz - 0.04, z)  # not inside the leg wraps' top
        bp = 0.08 * math.exp(-((z - kz) / 0.09) ** 2) * wz if knee else 0.0
        fp = 0.30 * math.exp(-((z - kz) / 0.11) ** 2) * wz if knee else 0.0
        rows.append(K.ring(Vector((0.34, 0.012, z)), X, Y, r, r, 2.0, 12,
                           mod=lambda t, amp=amp, bp=bp, fp=fp: 1 + amp * math.sin(5 * t + 1.0)
                           + bp * max(0.0, math.sin(t)) ** 2 + fp * max(0.0, -math.sin(t)) ** 0.7))
    _, us, vs = leg.grid(rows, I["leg"])
    return seat, leg


# ---------------------------------------------------------------------------------------------------------------
# boots and wraps (Buty)

ANK = Vector(cialo_b.JOINTS["LeftAnkle"])


def buckle(sub, c, fwd, up, w, h, I, r=0.011, isl="steel_s"):
    side = up.cross(fwd).normalized()
    pts = []
    for i in range(6):
        t = 2 * PI * i / 6
        x, y = K.se(t, w / 2, h / 2, 3.5)
        pts.append(c + fwd * 0.012 + side * x + up * y)
    K.tube(sub, pts, r, I[isl], count=3, closed_path=True, up=fwd, metal=True)
    K.tube(sub, [c + fwd * 0.02 - side * (w * 0.45), c + fwd * 0.03 + side * (w * 0.2)], r * 0.8, I[isl], count=3,
           metal=True)



# ---------------------------------------------------------------------------------------------------------------
# tall boots (Buty)


def build_boot_left(I):
    """A riding boot: the foot (body B's boot sections, a little bigger), a tall shaft to just under the knee, a turned
    cuff with a raised front point and riveted edge, two buckled straps round the shaft."""
    a = ANK
    cx = a.x + 0.01
    foot = Sub()
    rings = []
    for y, zb, zs, zt, w in cialo_b.BOOT_SECTIONS:
        # v3: the sole 0.02 under the body's (it was 0.004: the body's light sole showed through the outfit's in the
        # renders of the walk from behind), the heel a little wider (the body's heel corners touched it)
        db, dw = (0.02, 0.032 + (0.016 if y > 0.1 else 0.0)) if V3 else (0.004, 0.032)
        rings.append(cialo_b.boot_section(cx, a.y + y * 1.05 + (0.012 if y > 0 else -0.012), G + zb - db,
                                          G + zs + 0.004, G + zt + 0.035, w + dw))
    idx, us, vs = foot.grid(rings, I["boot"], closed=False)
    n = len(rings[0])
    for j in range(len(rings) - 1):
        foot.face((idx[j][n - 1], idx[j + 1][n - 1], idx[j + 1][0], idx[j][0]),
                  [(0, 0), (0, 0.05), (0.05, 0.05), (0.05, 0)], I["sole"])
    hc = Vector((cx, a.y + cialo_b.BOOT_SECTIONS[0][0] * 1.05 + 0.05, G + 0.14))
    tc = Vector((cx, a.y + cialo_b.BOOT_TIP[0] * 1.05 - 0.03, G + cialo_b.BOOT_TIP[1] + 0.01))
    for row, pole, flip in ((idx[0], hc, True), (idx[-1], tc, False)):
        k = foot.verts([pole])[0]
        for i in range(n):
            i2 = (i + 1) % n
            f = (row[i], row[i2], k) if not flip else (row[i2], row[i], k)
            foot.face(f, [(0.0, 0.0), (0.03, 0.0), (0.015, 0.03)], I["boot"])
    for fi in range(len(foot.faces)):
        if foot.isl[fi] is I["boot"]:
            c = sum((foot.co[q] for q in foot.faces[fi]), Vector()) / len(foot.faces[fi])
            if c.z < G + 0.075 + (0.06 if c.y - a.y > 0.0 else 0.0):
                foot.isl[fi] = I["sole"]
    relabel(foot, 0, I["boot"], I["boot"], lambda u, v: False)
    if V3:
        # v3: the faces moved to the sole kept their boot UVs: grow the sole island over them (they sampled whatever lay
        # past the island's rectangle: the light patch under the boot seen from behind when walking)
        relabel(foot, 0, I["sole"], I["sole"], lambda u, v: False)
    shaft = Sub()
    sc = Vector((a.x, a.y + 0.02, 0))
    prof = [(G + 0.20, 0.248, 0.265), (a.z + 0.05, 0.278, 0.288), (a.z + 0.15, 0.300, 0.308),
            (a.z + 0.32, 0.306, 0.312), (a.z + 0.50, 0.318, 0.322), (a.z + 0.68, 0.332, 0.336),
            (a.z + 0.80, 0.338, 0.342)]
    rows = [K.ring(Vector((sc.x, sc.y, z)), X, Y, hx, hy, 2.1, 12,
                   mod=lambda t, z=z: 1 + 0.012 * math.sin(4 * t + z * 9)) for z, hx, hy in prof]
    shaft.grid(rows, I["shaft"])
    # the turned cuff: from the top down 0.17, flaring, its top rising to a point over the shin (front = -y)
    cuff = Sub()
    rows = []
    for k in range(3):
        f = k / 2
        rows.append([])
        for i in range(12):
            t = 2 * PI * i / 12 + PI / 12
            r = 0.356 + 0.034 * f
            front = max(0.0, -math.sin(t)) ** 3
            z = a.z + 0.86 + 0.07 * front - (0.19 + 0.03 * front) * f
            x, y = K.se(t, r, r + 0.008, 2.1)
            rows[-1].append(Vector((sc.x + x, sc.y + y, z)))
    rows.reverse()
    K.shell(cuff, rows, 0.02, I["bootcuff"], I["leather_in"], lambda p: Vector((p.x - sc.x, p.y - sc.y, 0)).normalized(),
            closed=True)
    # two straps round the shaft, buckled on the outside
    st = Sub()
    for z, r in ((a.z + 0.27, 0.318), (a.z + 0.56, 0.334)):
        path, nrm = [], []
        for i in range(10):
            t = 2 * PI * i / 10
            x, y = K.se(t, r + 0.012, r + 0.02, 2.1)
            path.append(Vector((sc.x + x, sc.y + y, z - 0.03 * math.cos(t))))
            nrm.append(Vector((x, y, 0)).normalized())
        K.ribbon(st, path, nrm, 0.055, 0.012, I["strap"], I["leather_in"], closed_path=True, inner=False)
        bc = Vector((sc.x + r + 0.045, sc.y - 0.02, z - 0.03))
        buckle(st, bc, X, Z, 0.075, 0.075, I, r=0.010)
        K.ribbon(st, [bc + Vector((0.005, 0.0, 0.0)), bc + Vector((0.012, 0.07, -0.03)), bc + Vector((0.0, 0.11, -0.08))],
                 [X, X, X], 0.045, 0.01, I["strap"], I["leather_in"], inner=False)
    return shaft, cuff, foot, st


# ---------------------------------------------------------------------------------------------------------------
# jerkin (Kubrak)

JERK_Z = [0.30, 0.42, 0.62, 0.95, 1.26, 1.47, 1.625, 1.745, 1.835]
JERK_OFF = 0.042
JERK_BULGE = [0.04]


def jerk_gap(z):
    """Half-angle of the front opening: a narrow gap below (the tunic shows between the straps), a V at the neck."""
    return 0.085 + 0.40 * smooth(1.20, 1.835, z)


def jerk_ring(z, n=21):
    a, b, cy = torso_dims(z)
    g = jerk_gap(z)
    k = 1.0 + 0.012 * math.sin(z * 7)
    pts = K.ring(Vector((0, cy, z)), X, Y, (a + JERK_OFF) * k, (b + JERK_OFF) * k, EXP, n, t0=-PI / 2 + g,
                 t1=3 * PI / 2 - g)
    out = []
    for q in pts:
        e = JERK_BULGE[0] * smooth(0.66, 0.80, abs(q.x)) * smooth(0.0, 0.2, q.y) * math.exp(-((z - 1.22) / 0.14) ** 2)
        out.append(q + Vector((q.x, q.y, 0)).normalized() * e)
    return out


def build_jerkin(I):
    s = Sub()
    rows = [jerk_ring(z) for z in JERK_Z]
    io, us, vs, ii = K.shell(s, rows, 0.028, I["jerk"], I["leather_in"], lambda p: Vector((p.x, p.y, 0)).normalized())
    I["jerk"].params["L"] = us[-1]
    I["jerk"].params["vs"] = vs
    # three straps across the front gap, each with a steel buckle on the wearer's right edge and a riveted tip
    straps = Sub()
    for z in (0.66, 0.92, 1.18):
        ring = jerk_ring(z)
        left, right = ring[0], ring[-1]
        a, b, cy = torso_dims(z)
        path, nrm = [], []
        for k in range(7):
            t = -PI / 2 + (k / 6 - 0.5) * 2 * (jerk_gap(z) + 0.20)
            x, y = K.se(t, a + JERK_OFF + 0.03, b + JERK_OFF + 0.03, EXP)
            path.append(Vector((x, y + cy, z)))
            nrm.append(Vector((x / (a * a), y / (b * b), 0)).normalized())
        K.ribbon(straps, path, nrm, 0.075, 0.014, I["band"], I["leather_in"], inner=False)
        bc = path[1] + nrm[1] * 0.02
        buckle(straps, bc, nrm[1], Z, 0.085, 0.085, I, r=0.011, isl="steel_d")
        I["jerk"].params.setdefault("strap_z", []).append(z)
        del left, right
    return s, straps


def build_tabs_left(I):
    """Two rows of leather tabs under the belt: four long riveted tabs (outer row) over three shorter dark tabs
    set in the gaps (inner row) - layered leather."""
    s = Sub()
    for row, (tcs, w, zs, off0, isl) in enumerate((
            ((-1.18, -0.42, 0.34, 1.10), 0.33, (0.36, 0.18, -0.02, -0.20), 0.050, I["tab"]),
            ((-0.80, -0.04, 0.72), 0.30, (0.36, 0.14, -0.06), 0.036, I["tab2"]))):
        for tc in tcs:
            rows = []
            for j, z in enumerate(zs):
                a, b = skirt_dims(z)
                off = off0 + 0.012 * j
                rr = []
                for k in range(4):
                    f = k / 3
                    t = tc + (f - 0.5) * 2 * w
                    x, y = K.se(t, a + off, b + off, EXP)
                    zz = z
                    if j == len(zs) - 1:
                        zz = z + 0.06 * (2 * f - 1) ** 2
                    rr.append(Vector((x, y, zz)))
                rows.append(rr)
            rows.reverse()
            K.shell(s, rows, 0.018, isl, I["leather_in"], lambda p: Vector((p.x, p.y, 0)).normalized())
    return s


# ---------------------------------------------------------------------------------------------------------------
# belt (Pas): buckle, pouches, vials, knife

BELT_A, BELT_B, BELT_Z = 0.778, 0.505, 0.40


def belt_point(t, z0=BELT_Z):
    x, y = K.se(t, BELT_A, BELT_B, EXP)
    z = z0 + 0.025 * (y / BELT_B)
    n = Vector((x / (BELT_A ** 2), y / (BELT_B ** 2), 0)).normalized()
    return Vector((x, y, z)), n


def t_of_dir(dx, dy):
    best, bt = 9, 0
    for i in range(720):
        t = 2 * PI * i / 720
        p, _ = belt_point(t)
        d = Vector((p.x, p.y)).normalized()
        e = (d - Vector((dx, dy)).normalized()).length
        if e < best:
            best, bt = e, t
    return bt


def build_belt(I, variant):
    s = Sub()
    path, nrm = [], []
    nb = 20 if V3 else 26  # v3: fewer belt segments (triangles for the scarf's ends)
    for i in range(nb):
        t = 2 * PI * i / nb + PI / nb
        p, n = belt_point(t)
        path.append(p)
        nrm.append(n)
    K.ribbon(s, path, nrm, 0.15, 0.032, I["belt"], I["leather_in"], closed_path=True, inner=False)
    tf = 1.5 * PI
    fp, fn = belt_point(tf)
    bc = fp + fn * 0.033
    buckle(s, bc, fn, Z, 0.19, 0.17, I, r=0.019)
    K.tube(s, [bc + fn * 0.01 + Vector((0, 0, 0.08)), bc + fn * 0.01 - Vector((0, 0, 0.08))], 0.013, I["silver"],
           count=5, metal=True)
    tail = [bc + Vector((0.02, -0.012, 0.0)), bc + Vector((-0.08, -0.018, 0.0)), bc + Vector((-0.13, -0.02, -0.04)),
            bc + Vector((-0.145, -0.025, -0.12)), bc + Vector((-0.14, -0.03, -0.20))]
    K.ribbon(s, tail, [Vector((0, -1, 0))] * len(tail), 0.115, 0.018, I["belt"], I["leather_in"], rims=True)
    K.blob(s, tail[-1] + Vector((0, -0.012, -0.03)), (0.062, 0.02, 0.04), I["silver"], nu=8, nv=4, metal=True)
    pouch(s, t_of_dir(-0.97, -0.22), 0.20, 0.11, 0.20, I)
    pouch(s, t_of_dir(0.42, -0.91), 0.15, 0.09, 0.15, I)
    vials(s, t_of_dir(-0.52, -0.86), I)
    knife(s, t_of_dir(-0.66, 0.75), I)
    return s


def pouch(s, t, w, d, h, I):
    p, n = belt_point(t)
    F = Vector((n.x, n.y, 0)).normalized()
    R = Z.cross(F).normalized()
    top = p + F * 0.042 + Vector((0, 0, 0.02))
    rows = []
    prof = [(-h, 0.62), (-h + 0.045, 0.93), (-h * 0.5, 1.0), (-0.02, 1.0), (0.0, 0.94)]
    for zl, k in prof:
        c = top + F * (d / 2) + Z * zl
        rows.append(K.ring(c, R, F, w / 2 * k, d / 2 * (0.6 + 0.4 * k), 2.8, 6 if V3 else 8))
    idx, us, vs = s.grid(rows, I["pouch"])
    s.cap(idx[0], us, vs[0], top + F * (d / 2) - Z * (h + 0.01), I["pouch"], flip=True)
    s.cap(idx[-1], us, vs[-1], top + F * (d / 2) + Z * 0.005, I["pouch"])
    Kc = 4
    frow = []
    for j, (fy, fz) in enumerate(((0.0, 0.012), (d * 0.55, 0.02), (d + 0.016, 0.0), (d + 0.022, -h * 0.55))):
        row = []
        for k in range(Kc):
            x = (k / (Kc - 1) - 0.5) * (w + 0.02)
            zz = fz
            if j == 3:
                zz += h * 0.18 * (2 * (k / (Kc - 1) - 0.5)) ** 2
            row.append(top + R * x + F * fy + Z * zz)
        frow.append(row)
    K.shell(s, frow, 0.012, I["flap"], I["leather_in"], lambda q: (F + Z).normalized())
    # a silver stud and its strap loop
    tc = top + F * (d + 0.03) - Z * (h * 0.47)
    K.blob(s, tc, (0.026, 0.016, 0.026), I["silver"], axes=(R, F, Z), nu=8, nv=3, metal=True)
    K.ribbon(s, [p + F * 0.04 + Z * 0.1, p + F * 0.05 - Z * 0.03], [F, F], w * 0.45, 0.012, I["strap"], I["leather_in"])


def vials(s, t, I):
    """A leather holder on the belt with three glass vials (teal, violet, green) in loops, corked, with wax caps."""
    p, n = belt_point(t)
    F = Vector((n.x, n.y, 0)).normalized()
    R = Z.cross(F).normalized()
    top = p + F * 0.04
    # the holder: a short strap panel hanging from the belt
    panel = [[top + R * x + Z * z + F * (0.004 * (1 - abs(x) / 0.14)) for x in (-0.15, 0.0, 0.15)]
             for z in (0.06, -0.06, -0.18)]
    K.shell(s, panel, 0.012, I["strap"], I["leather_in"], lambda q: F)
    for k, (x, isl) in enumerate(((-0.095, "glass_a"), (0.0, "glass_b"), (0.095, "glass_c"))):
        c = top + R * x + F * 0.055
        h = 0.20 - 0.025 * abs(k - 1)
        prof = [(-0.10 - h * 0.5, 0.015), (-0.09 - h * 0.5, 0.034), (-0.04, 0.038), (h * 0.35, 0.038),
                (h * 0.35 + 0.025, 0.022), (h * 0.35 + 0.05, 0.020)]
        rows = [K.ring(c + Z * z, R, F, r, r, 2.0, 6 if V3 else 8) for z, r in prof]
        idx, us, vs = s.grid(rows, I[isl])
        s.cap(idx[0], us, vs[0], c + Z * (prof[0][0] - 0.01), I[isl], flip=True)
        ct = c + Z * (prof[-1][0])
        K.tube(s, [ct, ct + Z * 0.05], [0.024, 0.026], I["cork"], count=5 if V3 else 6)
    # the band holding the three vials
    bp = [top + R * x + F * (0.055 + 0.045 * math.cos(x / 0.095 * PI) ** 2) - Z * 0.03 for x in (-0.15, -0.095, -0.0475,
                                                                                           0.0, 0.0475, 0.095, 0.15)]
    K.ribbon(s, bp, [F] * len(bp), 0.05, 0.012, I["band"], I["leather_in"], inner=False)


def knife(s, t, I):
    """A belt knife in a tooled sheath on a frog strap: leather-wrapped grip, steel guard, silver pommel."""
    p, n = belt_point(t)
    F = Vector((n.x, n.y, 0)).normalized()
    D = Vector((-0.20, 0.18, -0.96)).normalized()
    top = p + F * 0.06 - Z * 0.02
    Wd = D.cross(F).normalized()
    path = [top + D * (0.42 * k / 5) for k in range(6)]
    rad = [(0.028, 0.055), (0.028, 0.053), (0.026, 0.048), (0.024, 0.042), (0.020, 0.034), (0.014, 0.022)]
    nk = 6 if V3 else 8
    K.tube(s, path, rad, I["sheath"], count=nk, up=F, n_exp=2.6)
    K.tube(s, [top - D * 0.005, top + D * 0.06], (0.034, 0.061), I["steel_s"], count=nk, up=F, n_exp=2.6, metal=True)
    K.blob(s, path[-1] + D * 0.01, (0.028, 0.019, 0.045), I["steel_s"], axes=(Wd, F, D), nu=6, nv=3, metal=True)
    g0 = top - D * 0.03
    K.tube(s, [g0 - Wd * 0.08, g0 + Wd * 0.08], 0.016, I["steel_s"], count=5, metal=True)
    K.tube(s, [g0 - D * 0.01, g0 - D * 0.08, g0 - D * 0.16], [0.026, 0.028, 0.026], I["grip"], count=6)
    K.blob(s, g0 - D * 0.185, (0.034, 0.034, 0.03), I["silver"], axes=(Wd, F, D), nu=7, nv=3, metal=True)
    K.ribbon(s, [p + F * 0.04 + Z * 0.06, top + F * 0.032 + D * 0.03], [F, F], 0.05, 0.012, I["strap"], I["leather_in"])


# ---------------------------------------------------------------------------------------------------------------
# bracers (Karwasze)


def build_bracer_left(I):
    """A leather bracer: a closed cone over the forearm, a riveted top and bottom band, three straps with steel
    buckles on the outside."""
    s = Sub()
    prof = [(0.25, 0.216), (0.30, 0.218), (0.44, 0.232), (0.57, 0.248), (0.645, 0.264)]
    rows = [K.ring(Vector((AX, 0, z)), X, Y, r, r + 0.01, 2.3, 12,
                   mod=lambda t, z=z: 1 + 0.012 * math.sin(5 * t + 11 * z)) for z, r in prof]
    K.shell(s, rows, 0.024, I["bracer"], I["leather_in"], lambda p: Vector((p.x - AX, p.y, 0)).normalized(), closed=True,
            inner=False)
    for z, r in ((0.37, 0.240), (0.53, 0.258)):
        path, nrm = [], []
        for i in range(10):
            t = 2 * PI * i / 10
            x, y = K.se(t, r + 0.01, r + 0.02, 2.3)
            path.append(Vector((AX + x, y, z)))
            nrm.append(Vector((x, y, 0)).normalized())
        K.ribbon(s, path, nrm, 0.04, 0.010, I["strap"], I["leather_in"], closed_path=True, inner=False)
        bc = Vector((AX + r + 0.035, -0.02, z))
        buckle(s, bc, X, Z, 0.06, 0.055, I, r=0.0085)
    return s


# ---------------------------------------------------------------------------------------------------------------
# cloak (Peleryna): v1a half-cloak over the left shoulder, v1b capelet with a stand collar

CAPE_HINGE = Vector((0.0, 0.55, 0.66))
CAPE_SWING = {"walk": 18.0, "run": 45.0}  # degrees back (in game: Logic/ClothSway's pitch grows with speed)

def hull_r1(bvh, phi, z):
    d = Vector((math.cos(phi), math.sin(phi), 0))
    hit = bvh.ray_cast(Vector((0, 0, z)) + d * 3.0, -d, 3.0)
    if hit[0] is None:
        a, b, _ = torso_dims(max(z, 0.62))
        c, sn = abs(math.cos(phi)), abs(math.sin(phi))
        return 1.0 / ((c / a) ** EXP + (sn / b) ** EXP) ** (1.0 / EXP)
    return Vector((hit[0].x, hit[0].y, 0)).length


def hull_r(bvh, phi, z):
    return max(hull_r1(bvh, phi + dp, z - dz) for dp in (-0.05, 0.0, 0.05) for dz in (0.0, 0.07, 0.14))


def front_k(phi):
    """0 at the back, 1 where the cloak's top comes round over the shoulders to the chest."""
    return max(smooth(D2R(25), D2R(-40), phi), smooth(D2R(155), D2R(220), phi))


def neck_line(bvh, phi):
    z = 1.77 - 0.10 * front_k(phi)
    return hull_r1(bvh, phi, z) + 0.035, z


def cloak_phi(f, u):
    ph0 = D2R(-38) + D2R(46) * smooth(0.08, 0.35, f) + D2R(12) * smooth(0.35, 1.0, f)
    ph1 = PI - ph0
    return ph0 + (ph1 - ph0) * u


MEAS = {}  # v3: measurements for the report (hood, hem)


def hem_tongue(cfg, u):
    """v3: the hem's big ragged tongues (dags) across the back: (centre u, half width, depth), pointed ends."""
    dz = 0.0
    for c, w, a in cfg.get("tongues", ()):
        dz = min(dz, -a * max(0.0, 1.0 - abs(u - c) / w) ** 1.3)
    return dz


MEAS = {}


def half_phi(f, u):
    """v1a: the half-cloak's column angle. Its front edge starts on the left chest at the neck (-64 deg) and runs over
    the shoulder down the outside of the arm (-4 deg at the hem); its back edge runs from behind the right side of the
    neck (152 deg) to the right shoulder blade (126 deg)."""
    ph0 = D2R(-64) + D2R(60) * smooth(0.0, 0.55, f)
    ph1 = D2R(152) - D2R(26) * f
    return ph0 + (ph1 - ph0) * u


def half_hem(u):
    """v1a: hem z across the cloak: by the arm 0.10, lowest behind the left thigh, rising across the back to the right
    shoulder blade (a slanting hem, the cloak's signature line from behind)."""
    return float(np.interp(u, [0.0, 0.12, 0.34, 0.56, 0.80, 1.0], [0.12, -0.10, -0.40, -0.24, 0.36, 0.86]))


def cape_phi(f, u):
    """v1b: the capelet goes all round but the chest: from the left of the chest over both shoulders."""
    ph0 = D2R(-46) + D2R(20) * smooth(0.1, 1.0, f)
    return ph0 + (PI - 2 * ph0) * u


def cape_hem(u):
    return 1.02 - 0.14 * math.sin(PI * u) ** 0.8


def build_cloak(I, hull, cfg):
    s = Sub()
    ncol, nrow = cfg["ncol"], cfg["nrow"]
    half = cfg["cloak"] == "half"
    phi_f = half_phi if half else cape_phi
    hem_f = half_hem if half else cape_hem
    rows = []
    prev = None
    for j in range(nrow):
        f = j / (nrow - 1)
        phs, zs, rs = [], [], []
        for i in range(ncol):
            u = i / (ncol - 1)
            ph = phi_f(f, u)
            rt, zt = neck_line(hull, ph)
            zb = hem_f(u)
            z = zt - 0.02 + (zb - (zt - 0.02)) * f
            phs.append(ph)
            zs.append(z)
            rs.append(hull_r(hull, ph, z) + 0.05 + 0.04 * abs(math.cos(ph)))
        rs = [max(rs[k] - 0.55 * abs(phs[i] - phs[k]) for k in range(ncol)) for i in range(ncol)]
        row, base = [], []
        for i in range(ncol):
            u = i / (ncol - 1)
            ph, z, r = phs[i], zs[i], rs[i]
            if prev is not None:
                r = max(r, prev[i][0] - 0.25 * (prev[i][1] - z))
            base.append((r, z))
            fold = math.cos(2 * PI * cfg["folds"] * (u - 0.5) + 0.6)
            ro = r + (cfg["flare"] + 0.10 * abs(math.cos(ph))) * f ** 1.2 + cfg["fold"] * (0.5 + 0.5 * fold) * f ** 1.1
            if j == 0:
                ro = max(neck_line(hull, ph)[0], rs[i])
            if j == nrow - 1:
                if half:
                    z = z - 0.035 * math.sin(13.7 * i + 0.4)  # a slightly ragged edge
                else:
                    z = z - (0.11 if i % 2 == 0 else -0.01)  # dagged: every other column a point
            row.append(Vector((math.cos(ph) * ro, math.sin(ph) * ro, z)))
        prev = base
        rows.append(row)
    rows.reverse()  # hem first: v grows upwards
    io, us, vs, ii = K.shell(s, rows, 0.022, I["cloak"], I["cloak_in"], lambda p: Vector((p.x, p.y, 0.2)).normalized())
    I["cloak"].params["nfaces"] = len(s.faces)
    I["cloak"].params["folds"] = cfg["folds"]
    I["cloak"].params["us"] = us
    I["cloak"].params["vs"] = vs
    rows.reverse()
    hem = rows[-1]
    MEAS["rabek"] = {"najnizej_z": round(min(q.z for q in hem), 3), "najwyzej_z": round(max(q.z for q in hem), 3)}
    return s, rows


def cape_w(p):
    """Above the waist the cloak goes with the chest; below, it hangs from bone "Cape" (a hinge across the back at
    the waist: the game's Logic/ClothSway pitches it); the parts over and behind the arms go with the upper arms."""
    ph = math.atan2(p.y, p.x)
    if ph < -PI / 2:
        ph += 2 * PI
    kz = smooth(1.46, 1.16, p.z) * smooth(-0.50, 0.02, p.z)
    kl = 0.95 * smooth(D2R(60), D2R(24), ph) * kz
    kr = 0.95 * smooth(D2R(120), D2R(156), ph) * kz
    c = smooth(0.30, -0.10, p.z)  # only below the hips: the strap and the crossbow lie on the cloak above
    rest = 1 - kl - kr
    w = {"Cape": c * rest, "UpperTorso": (1 - c) * rest}
    if kl > 0:
        w["LeftUpperArm"] = kl
    if kr > 0:
        w["RightUpperArm"] = kr
    return w


def build_stand_collar(I, hull):
    """v1b: a stiff stand collar round the back and sides of the neck, open at the front, flaring out at the top."""
    s = Sub()
    rows = []
    for k, (dz, dr) in enumerate(((0.0, 0.0), (0.12, 0.04), (0.24, 0.10))):
        row = []
        for i in range(17):
            ph = D2R(-60) + (D2R(240) - D2R(-60)) * i / 16
            r, z = neck_line(hull, ph)
            rr = max(r + 0.01 + dr, scarf_r(ph, z - 0.03 + dz) * 1.06 + 0.06 if z - 0.03 + dz > 1.84 else 0.0)
            row.append(Vector((math.cos(ph) * rr, math.sin(ph) * rr, z - 0.03 + dz)))
        rows.append(row)
    K.shell(s, rows, 0.03, I["collar"], I["cloak_in"], lambda p: Vector((p.x, p.y, 0)).normalized())
    return s


def crescent(s, c, nrm, up, r, I, th0=-2.2, th1=2.2, k=1.0):
    """A silver crescent moon brooch: a tapering tube along an arc in the plane facing nrm, a round stud at its
    middle back."""
    nrm = nrm.normalized()
    ux = up.cross(nrm).normalized()
    uy = nrm.cross(ux).normalized()
    pts, rad = [], []
    n = 9
    for i in range(n):
        th = th0 + (th1 - th0) * i / (n - 1)
        pts.append(c + ux * (r * math.sin(th)) + uy * (r * math.cos(th)) + nrm * (0.012 * math.cos(th)))
        rad.append((0.010 + 0.024 * math.cos(th * PI / (th1 - th0)) ** 1.2) * k)
    K.tube(s, pts, rad, I["silver"], count=6, metal=True)
    K.blob(s, c - uy * (r * 0.15) + nrm * 0.01, (0.028 * k, 0.028 * k, 0.018 * k), I["silver"], axes=(ux, uy, nrm), nu=8,
           nv=3, metal=True)


def build_clasp(I, rows, cfg):
    """v1a: the crescent brooch on the cloak's top front corner and a silver chain across the chest to a round stud
    under the right collarbone; v1b: a crescent at each front corner of the capelet joined by the chain."""
    s = Sub()
    a = rows[1][1]
    na = Vector((a.x, a.y, 0)).normalized()
    na = (na + Vector((0, -1.2, 0.2))).normalized()
    crescent(s, a + na * 0.03, na, Z, 0.095, I, k=1.4)
    if cfg["cloak"] == "half":
        bz = 1.64
        aa, bb, cy = torso_dims(bz)
        b = Vector((-0.30, cy - (bb + JERK_OFF) - 0.05, bz))
        K.blob(s, b, (0.04, 0.02, 0.04), I["silver"], axes=(X, Y, Z), nu=8, nv=3, metal=True)
    else:
        b0 = rows[1][-2]
        nb = Vector((b0.x, b0.y, 0)).normalized()
        nb = (nb + Vector((0, -1.2, 0.2))).normalized()
        b = b0 + nb * 0.03
        crescent(s, b, nb, Z, 0.075, I, k=1.15)
    p0, p2 = a + na * 0.03 + Vector((-0.04, -0.01, -0.03)), b + Vector((0.03, -0.01, -0.01))
    mid = (p0 + p2) / 2 + Vector((0, 0.01, -0.12))
    K.tube(s, [p0, p0.lerp(mid, 0.5) + Vector((0, -0.01, -0.02)), mid, mid.lerp(p2, 0.5) + Vector((0, -0.01, -0.02)), p2],
           0.016, I["chain"], count=4, caps=False)
    return s


# ---------------------------------------------------------------------------------------------------------------
# the scarf (Chusta): a rigid head accessory

HEAD_C = Vector((0.0, 0.0, 2.54))
SCARF_TOP_FRONT, SCARF_TOP_BACK = 2.40, 2.47  # eyes of the face decal at about z 2.6 stay free


SCARF_PROF = [(1.90, 0.790, 0.620, 2.6, 0.035), (1.97, 0.700, 0.655, 3.0, 0.014), (2.05, 0.635, 0.635, 4.0, 0.012),
              (2.16, 0.640, 0.640, 5.0, 0.010), (2.27, 0.644, 0.644, 5.0, 0.010)]


def scarf_r(ph, z):
    """The scarf cowl's radius in direction ph at height z (for fitting the stand collar round it)."""
    zs = [q[0] for q in SCARF_PROF]
    a, b, n = (float(np.interp(z, zs, [q[k] for q in SCARF_PROF])) for k in (1, 2, 3))
    c, s_ = abs(math.cos(ph)), abs(math.sin(ph))
    return 1.0 / ((c / a) ** n + (s_ / b) ** n) ** (1.0 / n)


def scarf_ring(z, a, b, n, count=24, fold=0.0, zfn=None, phase=None):
    pts = []
    for i in range(count):
        t = 2 * PI * i / count + (PI / count if phase is None else phase)
        x, y = K.se(t, a, b, n)
        k = 1 + fold * math.sin(7 * t + z * 23) + (fold * 0.6 * math.sin(4 * t + 1.3) if fold > 0.02 else 0.0)
        zz = z if zfn is None else zfn(t)
        pts.append(Vector((x * k, y * k, zz)))
    return pts


def build_scarf(I, cfg):
    """The scarf wound round the lower half of the head: a cowl from the shoulders (z 1.88) up round the head to under
    the eyes (z 2.40 at the front, 2.47 at the back), its top edge rolled; a triangle bib hanging over the chest; a knot
    at the back of the head with two loose ends blowing back and out (v1a: both to the left, the long one far out;
    v1b: one each side)."""
    s = Sub()

    v3 = cfg.get("v3", False)

    def top_z(t):
        # t: angle round the head; the front is -y (t = -pi/2)
        fr = max(0.0, -math.sin(t))
        if v3:
            # v3: a broken edge: 2.44 at the back, sagging to 2.37 at the sides, pulled up to 2.45 over the nose bridge
            dt = math.atan2(math.sin(t + PI / 2), math.cos(t + PI / 2))
            return (2.37 + 0.07 * max(0.0, math.sin(t)) ** 1.5 + 0.03 * fr ** 3 + 0.05 * math.exp(-(dt / 0.30) ** 2)
                    + 0.008 * math.sin(3 * t + 0.7))
        return SCARF_TOP_BACK - (SCARF_TOP_BACK - SCARF_TOP_FRONT) * fr ** 0.7 - 0.02 * math.exp(-((t + PI / 2) / 0.25) ** 2)

    prof = SCARF_PROF
    if v3:
        # v3: the rows start on the front centre line (a vertex on the nose bridge) and lean a little round the head
        # (the cloth pulled diagonally towards the knot), the folds less regular
        rows = [scarf_ring(z, a, b, n, 20, fd * 1.3, phase=0.0) for z, a, b, n, fd in prof]
        rows.append(scarf_ring(0.0, 0.642, 0.642, 5.0, 20, 0.004, zfn=top_z, phase=0.0))
    else:
        rows = [scarf_ring(z, a, b, n, 20, fd) for z, a, b, n, fd in prof]
        rows.append(scarf_ring(0.0, 0.642, 0.642, 5.0, 20, 0.004, zfn=top_z))
    io, us, vs, ii = K.shell(s, rows, 0.024, I["scarf"], I["scarf_in"], lambda p: Vector((p.x, p.y, 0)).normalized(),
                             closed=True, inner=False)
    I["scarf"].params["vs"] = vs
    I["scarf"].params["L"] = us[-1]
    # the rolled top edge (a soft tube along the top row)
    top = [Vector((q.x * 1.012, q.y * 1.012, q.z + 0.004)) for q in rows[-1]]
    if v3:
        # v3: the rolled edge thick at the back by the knot, thin over the nose
        rr = [(0.032 - 0.014 * max(0.0, -q.y / 0.64), 0.026 - 0.010 * max(0.0, -q.y / 0.64)) for q in rows[-1]]
        K.tube(s, top, rr, I["scarf_k"], count=4, closed_path=True, up=Z)
    else:
        K.tube(s, top, (0.026, 0.02), I["scarf_k"], count=4, closed_path=True, up=Z)
    if cfg.get("v2"):
        # v2: one turn of the scarf wound diagonally over the cowl, from the knot at the back (z 2.30) round by the
        # left cheek and the chin down to the nape (z 1.99), where it tucks under
        wp, wn = [], []
        for i in range(21):
            f = i / 20
            t = PI / 2 - 2 * PI * f  # back -> left -> front -> right -> back
            z = 2.30 - 0.31 * f - 0.04 * math.sin(2 * PI * f)
            if v3:
                # v3: a tilted turn: high on the left cheek (2.27), low under the right jaw (2.07), slanting across the
                # front
                z = 2.17 + 0.10 * math.cos(t)
            r = scarf_r(t, z) * (1 + 0.012 * math.sin(7 * t + z * 23)) + 0.026
            q = Vector((math.cos(t) * r, math.sin(t) * r, z))
            wp.append(q)
            wn.append(Vector((math.cos(t), math.sin(t), 0.0)))
        K.ribbon(s, wp, wn, [0.10 + 0.07 * math.sin(PI * min(1.0, i / 20 * 1.15)) for i in range(21)], 0.02, I["wrap"],
                 I["scarf_in"], inner=False, rims=False)
    if v3:
        # v3: a second, narrower and bulkier fold low on the cowl, tilted the same way (left 2.06, right 1.92), from the
        # nape on the right round the front to the back on the left: two slanting folds of unequal width
        wp, wr = [], []
        for i in range(15):
            f = i / 14
            t = PI / 2 + 0.5 + (1.5 * PI + 0.4) * f  # back-right -> right -> front -> left -> back-left
            z = 1.99 + 0.07 * math.cos(t)  # tilted like the first, lower: the two converge under the right jaw
            r = scarf_r(t, z) + 0.040
            wp.append(Vector((math.cos(t) * r, math.sin(t) * r, z)))
            th = math.sin(PI * min(1.0, f * 1.1))
            wr.append((0.012 + 0.024 * th, 0.022 + 0.026 * th))
        K.tube(s, wp, wr, I["wrap2"], count=5, up=Z, caps=False)
    # the bib: a triangle of cloth hanging from the cowl's front over the chest
    bib = Sub()
    brows = []
    for j in range(5):
        f = j / 4
        w = 0.40 * (1 - f) ** 1.1 + 0.02
        z = 1.92 - 0.44 * f
        rr = []
        for k in range(5):
            sx = 2 * k / 4 - 1
            x = sx * w
            y = -0.69 + 0.06 * f ** 1.5 - 0.03 * (1 - sx * sx) * (1 - f) + 0.02 * math.sin(3 * sx + f * 4)
            rr.append(Vector((x, y, z + 0.03 * sx * sx * (1 - f))))
        brows.append(rr)
    brows.reverse()
    K.shell(bib, brows, 0.02, I["bib"], I["scarf_in"], lambda p: Vector((0, -1, 0.1)), inner=False)
    tip = brows[0][2]
    for dx, ln in ((-0.025, 0.08), (0.0, 0.11), (0.025, 0.07)):
        K.tube(bib, [tip + Vector((dx, -0.01, 0.01)), tip + Vector((dx * 1.4, -0.016, -ln))], [0.012, 0.007], I["fringe"],
               count=4)
    s.extend(bib)
    # the knot at the back of the head
    kk = 1.35 if cfg.get("v2") else 1.0
    kn = Vector((0.06 if cfg["tails"] == "left" else 0.0, 0.70 + 0.03 * (kk - 1), 2.30))
    K.blob(s, kn, (0.11 * kk, 0.075 * kk, 0.085 * kk), I["scarf_k"], nu=8, nv=4,
           bump=lambda th, ph: 1 + 0.10 * math.sin(3 * th + 1.0))
    for e in (-1, 1):
        lp = [kn + Vector((0.04 * e, 0.0, 0.03)) * kk, kn + Vector((0.14 * e, 0.06, 0.10)) * kk,
              kn + Vector((0.20 * e, 0.07, 0.02)) * kk, kn + Vector((0.13 * e, 0.05, -0.05)) * kk,
              kn + Vector((0.04 * e, 0.0, -0.02)) * kk]
        K.tube(s, lp, (0.045 * kk, 0.026 * kk), I["scarf_k"], count=5, up=Y, caps=False)
    # the loose ends
    if cfg["tails"] == "left":
        ends = ((Vector((0.12, 0.0, -0.02)), Vector((0.70, 0.55, -0.72)), 1.40, 0.21, 0.0),
                (Vector((0.02, 0.0, -0.05)), Vector((0.30, 0.50, -0.62)), 1.02, 0.18, 1.7))
    else:
        ends = ((Vector((0.08, 0.0, -0.03)), Vector((0.46, 0.52, -0.74)), 1.25, 0.20, 0.0),
                (Vector((-0.08, 0.0, -0.03)), Vector((-0.42, 0.48, -0.70)), 1.1, 0.19, 1.9))
    if cfg.get("v2"):
        ends = ((Vector((0.14, 0.04, -0.03)), Vector((0.80, 0.42, -0.80)), 1.50, 0.27, 0.0),
                (Vector((0.04, 0.04, -0.06)), Vector((0.40, 0.48, -0.80)), 1.12, 0.23, 1.7))
    tails = []
    if v3:
        # v3: 0.3 longer, hanging at rest (skewed ~8 deg off the back, a little to the left), clear of the cloak; each
        # hangs from its own bone at the knot (ScarfTailL long, ScarfTailR short), which the game pitches back with
        # speed: ~15 deg walking, ~37 deg running (set_pose does the same)
        ends = ((Vector((0.15, 0.06, -0.04)), Vector((0.34, 0.075, -1.0)), 1.80, 0.27, 0.0, "ScarfTailL"),
                (Vector((0.07, 0.07, -0.07)), Vector((0.25, 0.09, -1.0)), 1.42, 0.23, 1.7, "ScarfTailR"))
        for off, d, ln, w0, ph, bone in ends:
            ts = Sub()
            end = scarf_tail(ts, kn + off, d.normalized(), ln, w0, ph, I, twist=0.22, face_back=True, bow=True)
            tails.append((ts, kn + off, d.normalized(), ln, bone))
            ch = end - (kn + off)
            a0 = math.degrees(math.atan2(ch.y, -ch.z))
            sw = {k: tail_swing(bone, k) for k in TAIL_SWING}
            MEAS.setdefault("chusta_konce_kat_od_plecow_st", {})[bone] = {
                "spoczynek": round(a0, 1), "chod": round(a0 + sw["walk"], 1), "bieg": round(a0 + sw["run"], 1),
                "w_bok": round(math.degrees(math.atan2(ch.x, -ch.z)), 1)}
        MEAS["chusta_wezel"] = [round(c, 3) for c in kn]
    else:
        for off, d, ln, w0, ph in ends:
            scarf_tail(s, kn + off, d.normalized(), ln, w0, ph, I, twist=0.28 if cfg.get("v2") else 0.55,
                       face_back=cfg.get("v2", False))
    MEAS["chusta"] = {"gora_przod_z": 2.45 if v3 else SCARF_TOP_FRONT, "gora_tyl_z": 2.44 if v3 else SCARF_TOP_BACK,
                      "oczy_z": 2.60, "konce": [round(e[2], 2) for e in ends]}
    if v3:
        MEAS["chusta"]["gora_boki_z"] = 2.37
    return s, tails


def scarf_tail(s, p0, d, ln, w0, phase, I, n=9, twist=0.55, face_back=False, bow=False):
    """A loose end of the scarf: a ribbon from the knot along d, waving (a sine across the ribbon and a twist) and
    curling a little, tapering to a cut point with a short rust fringe. face_back (v2): its broad side faces back
    (width in the x-z plane), so it reads full width from the player camera behind the figure."""
    up = (Y if face_back else Z) if abs(d.dot(Y if face_back else Z)) < 0.95 else X
    side = d.cross(up).normalized()
    nrm0 = side.cross(d).normalized()
    rows = []
    for k in range(n):
        f = k / (n - 1)
        if bow:
            # v3 (hanging): the wave is smaller and the end bows away from the back (no droop: it hangs already)
            c = p0 + d * (ln * f) + nrm0 * (0.05 * math.sin(2 * PI * (1.3 * f) + phase) * f + 0.08 * f * f)
        else:
            c = p0 + d * (ln * f) + nrm0 * (0.10 * math.sin(2 * PI * (1.3 * f) + phase) * f) - Z * (0.10 * f * f)
        tw = twist * math.sin(2 * PI * 0.9 * f + phase)
        sd = (side * math.cos(tw) + nrm0 * math.sin(tw)).normalized()
        nn = sd.cross(d).normalized()
        w = w0 * (1 - 0.35 * f) if k < n - 1 else 0.03
        curl = 0.025 * (1 - f)
        rows.append([c - sd * (w / 2) - nn * curl, c + nn * (0.01), c + sd * (w / 2) - nn * curl])
    out = nrm0
    K.shell(s, rows, 0.014, I["tail"], I["scarf_in"], lambda q: out)
    end = rows[-1][1]
    for dx in (-0.025, 0.0, 0.025):
        sd = side * dx
        K.tube(s, [end + sd, end + sd + d * 0.07 - Z * 0.02], [0.010, 0.006], I["fringe"], count=4)
    return end


# ---------------------------------------------------------------------------------------------------------------
# bandolier with knives (Pas), crossbow (Kusza)


def build_bandolier(I, bvh, hip_front, hip_back, width=0.13):
    """A strap from the left hip in front up across the chest, over the right shoulder and down the back to the left
    hip behind: rays from far outside in, so it lies on the outermost surface of `bvh`. Returns the sub, the front
    path (hip -> shoulder) and its normals, and the back path (shoulder -> hip) and its normals."""
    s = Sub()
    A = Vector((-0.52, 0.0, 1.86))

    def side_path(Bp, sgn):
        path, nrm = [], []
        nk = 18 if V3 else 24
        for k in range(nk):
            f = k / (nk - 1)
            q = A + (Bp - A) * f
            d = Vector((0.0, sgn, 0.25 * (1 - f)))
            loc, n = ray_out(bvh, Vector((q.x, 0.0, q.z)), d)
            if loc is None:
                continue
            # the strap's edges (0.07 either side across it) must stay out of folds under it too
            dirv = (Bp - A).normalized()
            perp = Vector((-dirv.z, 0.0, dirv.x))
            lift = 0.0
            hw = width / 2 + 0.01
            for e in ((-1, -0.5, 0.5, 1) if V3 else (-1, 1)):
                qe = q + perp * (hw * e)
                le, _ = ray_out(bvh, Vector((qe.x, 0.0, qe.z)), d)
                if le is not None:
                    lift = max(lift, (le - (loc + perp * (hw * e))).dot(n))
            path.append(loc + n * ((0.036 if V3 else 0.03) + lift))
            nrm.append(n)
        return path, nrm

    fp, fn = side_path(hip_front, -1.0)
    bp, bn = side_path(hip_back, 1.0)
    top = []
    for k in range(1, 8):
        ang = PI * k / 8
        d = Vector((0.0, -math.cos(ang), math.sin(ang)))
        loc, n = ray_out(bvh, Vector((A.x, 0.0, 1.55)), d)
        if loc is not None:
            top.append((loc + n * 0.03, n))
    path = list(reversed(fp)) + [p for p, _ in top] + bp
    nrm = list(reversed(fn)) + [n for _, n in top] + bn
    K.ribbon(s, path, nrm, width, 0.022, I["bando"], I["leather_in"], inner=False)
    return s, list(reversed(fp)), list(reversed(fn)), bp, bn


def along(path, fr):
    """Point and index at fraction fr of the path's length."""
    L = [0.0]
    for a, b in zip(path, path[1:]):
        L.append(L[-1] + (b - a).length)
    t = fr * L[-1]
    for i in range(len(path) - 1):
        if L[i + 1] >= t:
            f = (t - L[i]) / max(1e-6, L[i + 1] - L[i])
            return path[i].lerp(path[i + 1], f), i
    return path[-1], len(path) - 2


def throwing_knife(s, p, n, tang, I, bare=False, half=0.085):
    """A throwing knife sheathed point down in a loop on the strap: a leather loop across the strap, a sheath with a
    steel chape, a steel guard, a cord-wrapped grip and a silver knob pommel. bare (v3): no sheath, the flat steel
    blade shows (diamond section, a point), the loop holds it."""
    out = n.normalized()
    lp = [p + tang * (half * e) + out * 0.014 for e in (-1, 1)]
    K.ribbon(s, lp, [out, out], 0.06, 0.018, I["loop"], I["leather_in"], inner=False)
    c = p + out * 0.05
    down = (-Z + out * 0.05).normalized()
    side = out.cross(down).normalized()
    if bare:
        c = p + out * 0.045
        bl = [c + down * (0.075 * k) for k in range(-1, 4)]
        rad = [(0.010, 0.030), (0.010, 0.034), (0.009, 0.030), (0.006, 0.018), (0.003, 0.004)]
        K.tube(s, bl, rad, I["steel_s"], count=4, up=out, caps=False, metal=True)
        g0 = c - down * 0.065
        K.tube(s, [g0 - side * 0.05, g0 + side * 0.05], 0.011, I["steel_s"], count=4, metal=True, caps=False)
        gp = [g0 - down * 0.01, g0 - down * 0.08, g0 - down * 0.14]
        K.tube(s, gp, [0.017, 0.019, 0.016], I["grip"], count=5, caps=False)
        K.blob(s, g0 - down * 0.16, (0.026, 0.026, 0.026), I["silver"], axes=(out, side, down), nu=6, nv=2, metal=True)
        return
    sh = [c + down * (0.06 * k) for k in range(-1, 4)]
    rad = [(0.022, 0.042), (0.022, 0.042), (0.020, 0.038), (0.016, 0.029), (0.010, 0.015)]
    K.tube(s, sh, rad, I["sheath"], count=6, up=out, n_exp=2.4)
    K.blob(s, sh[-1] + down * 0.014, (0.013, 0.018, 0.026), I["steel_s"], axes=(out, side, down), nu=6, nv=2, metal=True)
    g0 = c - down * 0.065
    K.tube(s, [g0 - side * 0.055, g0 + side * 0.055], 0.012, I["steel_s"], count=4, metal=True)
    gp = [g0 - down * 0.01, g0 - down * 0.08, g0 - down * 0.15]
    K.tube(s, gp, [0.018, 0.020, 0.017], I["grip"], count=6, caps=False)
    K.blob(s, g0 - down * 0.17, (0.028, 0.028, 0.03), I["silver"], axes=(out, side, down), nu=7, nv=3, metal=True)


def build_crossbow(I, bvh, cfg):
    """A crossbow slung on the back: dark wooden stock with silver inlay, steel prod with silver tips, cord string,
    a stirrup at the nose, a lock and trigger lever. v1a lies along the back strap (butt at the left hip, prod over the
    right shoulder blade); v1b upright along the spine with the prod across the shoulders."""
    s = Sub()
    if cfg["bow"] == "diag":
        B, N = Vector((0.40, 0.0, 0.46)), Vector((-0.60, 0.0, 1.58))
    else:
        B, N = Vector((0.06, 0.0, 0.18)), Vector((-0.04, 0.0, 1.30))
    A = (N - B).normalized()
    L = (N - B).length
    # the back's outermost surface under the stock (rays from behind): the stock rides 0.10 off it
    ys = []
    for j in range(9):
        q = B + (N - B) * (j / 8)
        for dx in (-0.12, 0.0, 0.12):
            W0 = A.cross(Y).normalized()
            qq = q + W0 * dx
            loc, _ = ray_out(bvh, Vector((qq.x, 0.0, qq.z)), Y)
            ys.append(loc.y if loc else 0.5)
    y0 = max(ys) + (0.165 if cfg.get("v3") else 0.145)  # the stock's half height (0.13 at the butt) + room (v3: the
    # wider bandolier curls up at the hip under the butt)
    B, N = Vector((B.x, y0, B.z)), Vector((N.x, y0, N.z))
    O = Y  # the stock's top (groove) faces out, away from the back
    W = A.cross(O).normalized()  # across the stock, in the back's plane

    def P(t, w=0.0, o=0.0):
        return B + A * t + W * w + O * o

    prof = [(0.0, 0.11, 0.060), (0.06, 0.13, 0.064), (0.28, 0.105, 0.056), (0.44, 0.068, 0.046), (0.56, 0.075, 0.048),
            (0.86, 0.068, 0.046), (L - 0.05, 0.075, 0.052), (L, 0.07, 0.05)]
    path = [P(t, 0.0, -0.01 * (1 - t / L)) for t, _, _ in prof]
    K.tube(s, path, [(a, b) for _, a, b in prof], I["wood"], count=8, up=O, n_exp=3.0)
    I["wood"].params["L"] = L
    # steel ferrules and the butt plate
    for t, a, b in ((0.40, 0.064, 0.046), (L - 0.12, 0.068, 0.050)):
        ring = [P(t) + O * ((a + 0.006) * math.cos(2 * PI * i / 10)) + W * ((b + 0.006) * math.sin(2 * PI * i / 10))
                for i in range(10)]
        K.tube(s, ring, 0.011, I["steel_s"], count=3, closed_path=True, up=A, metal=True)
    K.blob(s, P(-0.006), (0.10, 0.052, 0.014), I["steel_d"], axes=(O, W, A), nu=8, nv=2, metal=True)
    # the lock (nut) on top and the trigger lever under the stock
    K.blob(s, P(0.62, 0.0, 0.07), (0.035, 0.03, 0.04), I["steel_s"], axes=(W, A, O), nu=8, nv=3, metal=True)
    K.tube(s, [P(0.56, 0.0, -0.05), P(0.50, 0.0, -0.13), P(0.40, 0.0, -0.16)], [0.012, 0.011, 0.009], I["steel_d"], count=4,
           metal=True)
    # the prod: a flat steel bow across the nose, tips swept back towards the butt, silver tip caps
    span = 0.70 if cfg["bow"] == "diag" else 0.72
    pts = []
    for k in range(9):
        sx = 2 * k / 8 - 1
        pts.append(P(L - 0.07 - 0.14 * sx * sx, span * sx, 0.02 + 0.03 * sx * sx))
    rad = [(0.028, 0.046 - 0.016 * abs(2 * k / 8 - 1)) for k in range(9)]
    K.tube(s, pts, rad, I["steel_d"], count=6, up=A, n_exp=2.6, metal=True)
    for e in (0, -1):
        K.blob(s, pts[e], (0.04, 0.04, 0.04), I["silver"], axes=(W, A, O), nu=6, nv=3, metal=True)
    # the string from tip to tip, resting just behind the prod
    K.tube(s, [pts[0], P(L - 0.30, 0.0, 0.05), pts[-1]], 0.008, I["cord"], count=3, caps=False)
    # wraps where the prod meets the stock
    K.tube(s, [P(L - 0.10, -0.08, 0.0), P(L - 0.10, 0.08, 0.0)], (0.075, 0.058), I["cord"], count=8, up=O)
    # the stirrup: a steel loop past the nose
    loop = []
    for i in range(9):
        th = PI * i / 8
        loop.append(P(L + 0.02 + 0.15 * math.sin(th), 0.085 * math.cos(th), 0.0))
    K.tube(s, loop, 0.013, I["steel_s"], count=4, metal=True)
    # a sling strap from the butt to the bandolier (short)
    MEAS["kusza"] = {"dlugosc": round(L, 3), "rozpietosc_luku": round(2 * span, 3), "odstep_od_plecow": 0.10}
    return s


# ---------------------------------------------------------------------------------------------------------------
# the outfit

def add_cape_bone(body):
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


def bvh_of(*subs):
    h = Sub()
    for sub in subs:
        h.extend(sub)
    return BVHTree.FromPolygons([tuple(q) for q in h.co], h.faces)


BACK_KNIVES = (0.36, 0.50)  # v3: fractions of the bandolier's back run (shoulder -> hip)
SCARF_TAILS = []  # v3: (hinge, bone name) of the scarf's loose ends
TAIL_SWING = {"walk": 7.0, "run": 29.0}  # degrees back on top of the ~8 deg rest skew: ~15 walking, ~37 running


def tail_swing(bone, pose):
    """Degrees the bone pitches back in a pose (the short end a little more when running: they part)."""
    return TAIL_SWING[pose] + (2.0 if bone.endswith("R") and pose == "run" else 0.0)


def tail_w(root, d, ln, bone):
    """A loose end follows its bone from the knot out, fully from a quarter of its length."""
    def w(p):
        f = (p - root).dot(d) / ln
        k = smooth(0.0, 0.25, f)
        return {bone: k, "Head": 1 - k} if k < 1 else {bone: 1.0}
    return w


def add_tail_bones(body):
    arm = body.arm
    bpy.context.view_layer.objects.active = arm
    arm.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    for root, bone in SCARF_TAILS:
        eb = arm.data.edit_bones.new(bone)
        eb.head = root
        eb.tail = root + Vector((0, 0, -0.3))
        eb.align_roll(Vector((0, -1, 0)))
        eb.parent = arm.data.edit_bones["Head"]
    bpy.ops.object.mode_set(mode="OBJECT")
    arm.select_set(False)


def build_outfit(variant):
    global V3
    cfg = VARIANTS[variant]
    V3 = cfg.get("v3", False)
    K.reset_islands()
    I = islands(variant)
    P = {}
    torso = build_torso(I, dome=True)

    p = P["Koszula"] = Piece("Koszula")
    both(p, build_cuff_left(I), rigid("LeftLowerArm"))

    p = P["Spodnie"] = Piece("Spodnie")
    seat, leg = build_trousers(I, knee=True)
    p.add(seat, rigid("LowerTorso"))
    both(p, leg, leg_w3("Left"))

    p = P["Kaftan"] = Piece("Kaftan")
    p.add(torso, torso_w)
    skirt = build_skirt_left(I)
    both(p, skirt, skirt_w("Left"))
    sl = build_sleeve_left(I, elbow=True)
    both(p, sl, sleeve_w3("Left"))

    p = P["Kubrak"] = Piece("Kubrak")
    jerk, straps = build_jerkin(I)
    p.add(jerk, torso_w)
    p.add(straps, torso_w)
    tabs = build_tabs_left(I)
    both(p, tabs, skirt_w("Left"))

    p = P["Buty"] = Piece("Buty")
    shaft, cuff, foot, bst = build_boot_left(I)
    both(p, shaft, boot_w("Left"))
    both(p, cuff, rigid("LeftLowerLeg"))
    both(p, bst, rigid("LeftLowerLeg"))
    both(p, foot, rigid("LeftFoot"))

    p = P["Pas"] = Piece("Pas")
    belt = build_belt(I, variant)
    p.add(belt, rigid("LowerTorso"))

    p = P["Karwasze"] = Piece("Karwasze")
    both(p, build_bracer_left(I), rigid("LeftLowerArm"))

    under = [jerk, straps, sl, sl.mirrored(own=False), belt, skirt, skirt.mirrored(own=False), tabs,
             tabs.mirrored(own=False)]
    hull = bvh_of(*under)
    p = P["Peleryna"] = Piece("Peleryna")
    cloak, rows = build_cloak(I, hull, cfg)
    p.add(cloak, cape_w)
    extra = [cloak]
    if cfg["cloak"] == "capelet":
        col = build_stand_collar(I, hull)
        p.add(col, rigid("UpperTorso"))
        extra.append(col)
    p.add(build_clasp(I, rows, cfg), rigid("UpperTorso"))

    # the bandolier: over everything but the scarf (it lies on the cloak where they cross)
    hip_f = belt_point(t_of_dir(0.66, -0.75))[0] + Vector((0, -0.03, 0.05))
    hip_b = belt_point(t_of_dir(0.45, 0.89))[0] + Vector((0, 0.03, 0.08))
    bvh_band = bvh_of(jerk, straps, belt, sl.mirrored(own=False), cloak)
    v3 = cfg.get("v3", False)
    band, fpath, fnrm, bpath, bnrm = build_bandolier(I, bvh_band, hip_f, hip_b, width=0.17 if v3 else 0.13)
    knives = Sub()
    for fr in (0.17, 0.29, 0.41, 0.53, 0.65):
        q, i = along(fpath, fr)
        tang = (fpath[i + 1] - fpath[i]).normalized()
        throwing_knife(knives, q, fnrm[i].lerp(fnrm[i + 1], 0.5), tang, I, bare=v3, half=0.105 if v3 else 0.085)
    if v3:
        # v3: two more on the back run, high on the shoulder blade where the crossbow's stock leaves the strap free
        for fr in BACK_KNIVES:
            q, i = along(bpath, fr)
            tang = (bpath[i + 1] - bpath[i]).normalized()
            throwing_knife(knives, q, bnrm[i].lerp(bnrm[i + 1], 0.5), tang, I, bare=True, half=0.105)
    fb = fpath[0]
    buckle(band, fb + fnrm[0] * 0.014 + Vector((0, 0, 0.06)), fnrm[0], Z, 0.10, 0.10, I, r=0.012)
    P["Pas"].add(band, torso_w)
    P["Pas"].add(knives, torso_w)

    p = P["Kusza"] = Piece("Kusza")
    p.add(build_crossbow(I, bvh_of(band, knives, *extra) if v3 else bvh_of(band, *extra), cfg), rigid("UpperTorso"))

    p = P["Chusta"] = Piece("Chusta")
    scarf, tails = build_scarf(I, cfg)
    p.add(scarf, rigid("Head"))
    for ts, root, d, ln, bone in tails:
        p.add(ts, tail_w(root, d, ln, bone))
    SCARF_TAILS[:] = [(root, bone) for _, root, _, _, bone in tails]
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


def rivets(col, h, U, V, isl, flags, inset=0.03, period=0.07, r=0.0105, color=SILVER):
    """Silver dome rivets in a row along the given edges (flags l r t b), or along the middle line (c)."""
    g = isl.gb or [isl.lo[0], isl.hi[0], isl.lo[1], isl.hi[1]]
    best = np.full(U.shape, 9.0)
    for fl in flags:
        if fl == "c":
            vm = (g[2] + g[3]) / 2
            cu = (np.round((U - g[0]) / period - 0.5) + 0.5) * period + g[0]
            best = np.minimum(best, np.sqrt((U - cu) ** 2 + (V - vm) ** 2))
            continue
        if fl in "lr":
            u0 = g[0] + inset if fl == "l" else g[1] - inset
            cv = (np.round((V - g[2]) / period - 0.5) + 0.5) * period + g[2]
            best = np.minimum(best, np.sqrt((U - u0) ** 2 + (V - cv) ** 2))
        else:
            v0 = g[2] + inset if fl == "b" else g[3] - inset
            cu = (np.round((U - g[0]) / period - 0.5) + 0.5) * period + g[0]
            best = np.minimum(best, np.sqrt((U - cu) ** 2 + (V - v0) ** 2))
    m = best < r
    sh = np.clip(1 - best / r, 0, 1)
    rc = C(color) * (0.45 + 0.75 * sh ** 0.6)[..., None]
    hl = (best < r * 0.45)
    rc = np.where(hl[..., None], np.minimum(rc * 1.25 + 0.06, 1), rc)
    if V3:
        # v3: painted on cloth (no metalness there): grey silver with a dark rim, no white
        rc = K.lerp(C(SILVER_E), C(color) * 0.78, sh ** 0.6)
    ring = (best >= r) & (best < r * 1.45)
    col = np.where(ring[..., None], col * 0.5, col)
    col = np.where(m[..., None], rc, col)
    h = np.where(m, h + 0.012 * sh ** 0.5, h)
    return col, h


def rim_light(col, U, V, isl, flags, width=0.03, amount=0.45, tint=None):
    """A painted light rim on the edges (the warm/cool edge light that makes dark layers read from the camera)."""
    if not flags:
        return col
    d = edist(U, V, isl, flags)
    k = K.sstep(width, 0.0, d) * amount
    t = C(tint) if tint else None
    return K.lerp(col, (col * 1.7 + 0.05) if t is None else t, k)


def crescent_mask(U, V, cu, cv, r, rot=0.0):
    """A crescent moon (disc minus an offset disc) centred at (cu, cv), radius r."""
    du, dv = U - cu, V - cv
    ca, sa = math.cos(rot), math.sin(rot)
    x, y = du * ca - dv * sa, du * sa + dv * ca
    a = x * x + y * y < r * r
    b = (x - r * 0.45) ** 2 + (y + r * 0.1) ** 2 < (r * 0.85) ** 2
    return a & ~b


def st_woolp(U, V, isl):
    """The tunic: dusky plum wool in a herringbone weave, mottled and faded; the skirt's hem a dark band with a silver-
    grey thread zigzag and little crescents, a rust piping; the sleeve a dark cuff band with a rust stitch."""
    p = isl.params
    n = K.fbm(U, V, 5, 4, 131)
    hb = np.sin(2 * PI * (U + np.abs(np.mod(V, 0.06) - 0.03) * 1.0) / 0.02)
    col = C(PLUM)[None, None, :] * (0.84 + 0.30 * n + 0.06 * hb)[..., None]
    col = K.lerp(col, C(PLUM_L), K.sstep(0.6, 0.85, K.fbm(U, V, 3, 3, 132)) * 0.35)
    col = K.lerp(col, C(PLUM_D), K.sstep(0.55, 0.8, K.fbm(U, V, 2, 3, 136)) * 0.3)
    hgt = 0.002 * hb
    g = isl.gb
    if p.get("collar"):
        cv = p["collar_v"]
        band = V > cv - 0.02
        col = np.where(band[..., None], C(LEATH_D) * (0.85 + 0.3 * n[..., None]), col)
    if p.get("sleeve"):
        ve = p.get("v_end", g[2] + 0.05)
        L = p.get("L", g[1] - g[0])
        du = wrapd(U, p["seam_u"], L)
        col = np.where((du < 0.007)[..., None], col * 0.55, col)
        st = (np.abs(du - 0.018) < 0.004) & K.dash(V, 0.03)
        col = np.where(st[..., None], C(THREAD) * 0.8, col)
        band = V < ve + 0.06
        col = col * (0.85 + 0.15 * K.sstep(ve, ve + 0.4, V))[..., None]
        col = np.where(band[..., None], C(PLUM_D) * (0.8 + 0.3 * K.fbm(U, V, 30, 3, 133)[..., None]), col)
        st = (np.abs(V - (ve + 0.04)) < 0.005) & K.dash(U, 0.03)
        col = np.where(st[..., None], C(RUST), col)
        hgt = np.where(band, 0.014, hgt)
        if V3:
            col, hgt = sleeve_detail(col, hgt, U, V, n, ve, L)
        # a light on the top of the arm (rim from above)
        col = col * (0.92 + 0.14 * K.sstep(0.4, 1.0, (V - g[2]) / max(1e-3, g[3] - g[2])))[..., None]
    if p.get("hem"):
        d = edist(U, V, isl, "blr")
        vb = V - g[2]
        col = col * (1 - 0.18 * K.sstep(0.32, 0.18, vb))[..., None]
        mud = K.sstep(0.55, 0.75, K.fbm(U, V, 9, 4, 137) + 0.35 * K.sstep(0.3, 0.0, vb)) * K.sstep(0.3, 0.05, vb)
        col = K.lerp(col, C("#2E2A2C") * (0.8 + 0.3 * n[..., None]), mud * 0.5)
        HB = 0.14
        band = (vb < HB) | (d < 0.03)
        lc = C(PLUM_D) * (0.75 + 0.3 * K.fbm(U, V, 30, 3, 134)[..., None])
        zz = np.abs(np.mod(U / 0.06, 1.0) - 0.5) * 2
        zig = (vb < HB) & (np.abs(vb - (0.035 + 0.05 * zz)) < 0.005)
        cres = (vb < HB) & crescent_mask(np.mod(U, 0.24), vb, 0.12, 0.10, 0.022)
        lc = np.where((zig | cres)[..., None], C(THREAD) * (0.8 + 0.2 * n[..., None]), lc)
        col = np.where(band[..., None], lc, col)
        hgt = np.where(band, 0.012 + 0.004 * (zig | cres), hgt)
        pip = (np.abs(vb - HB - 0.008) < 0.008) & (d > 0.03)
        col = np.where(pip[..., None], C(RUST) * (0.8 + 0.3 * n[..., None]), col)
        hgt = np.where(pip, 0.02, hgt)
        col = wear(col, U, V, isl, "blr", 0.06, "#8A7E86", 0.35)
    return np.clip(col, 0, 1), hgt


def sleeve_detail(col, hgt, U, V, n, ve, L):
    """v3: the plain plum sleeve gets a tailor's work: diamond quilting on the upper arm, a front seam, an oval elbow
    patch of darker plum stitched in silver-grey thread with a worn, lighter rubbed rim, creases in the elbow's crook,
    and a shadow above the cuff band (the bracer and the cuff overhang it)."""
    vel = ve + (EL.z - 0.20)  # the elbow's v (rows run up the arm from the cuff ring)
    ub = L * (PI / 2 - PI / 12) / (2 * PI)  # u of the back of the arm (t = pi/2: the elbow's point)
    uf = L * (3 * PI / 2 - PI / 12) / (2 * PI)  # the crook (front)
    # diamond quilting above the elbow: two families of slanted stitched lines, puffed between
    up = K.sstep(vel + 0.10, vel + 0.20, V)
    a, b = (U + V * 0.9) / 0.085, (U - V * 0.9) / 0.085
    da = np.abs(a - np.round(a))
    db = np.abs(b - np.round(b))
    q = np.minimum(da, db)
    puff = np.clip(q / 0.5, 0, 1)
    col = col * (1 - up[..., None] * (0.16 * (1 - puff) - 0.05 * puff)[..., None])
    stl = (q < 0.045) & K.dash(U + V, 0.022) & (up > 0.5)
    col = np.where(stl[..., None], C(PLUM_L) * 1.15, col)
    hgt = hgt + up * 0.01 * puff
    # a seam down the front of the arm
    du = wrapd(U, uf, L)
    col = np.where((du < 0.006)[..., None], col * 0.6, col)
    st = (np.abs(du - 0.016) < 0.0035) & K.dash(V, 0.028) & (V > ve + 0.08)
    col = np.where(st[..., None], C(THREAD) * 0.7, col)
    # the elbow patch: an oval on the back of the elbow
    eu, ev = wrapd(U, ub, L) / 0.13, (V - vel) / 0.11
    r = np.sqrt(eu * eu + ev * ev)
    patch = r < 1.0
    pc = C(PLUM_D) * (0.78 + 0.32 * K.fbm(U, V, 18, 3, 141)[..., None])
    rub = K.sstep(0.55, 0.95, r) * K.sstep(0.45, 0.7, K.fbm(U, V, 22, 3, 142))
    pc = K.lerp(pc, C("#8A7590"), rub * 0.45)
    col = np.where(patch[..., None], pc, col)
    edge = (np.abs(r - 0.86) < 0.035) & K.dash(np.arctan2(ev, eu) * 0.13, 0.02)
    col = np.where(edge[..., None], C(THREAD) * 0.85, col)
    col = np.where(((r >= 1.0) & (r < 1.08))[..., None], col * 0.62, col)
    hgt = np.where(patch, hgt + 0.008, hgt)
    # worn fibres round the patch
    worn = K.sstep(1.6, 1.0, r) * K.sstep(0.55, 0.75, K.fbm(U, V, 16, 3, 143)) * (r >= 1.08)
    col = K.lerp(col, C("#7A6680"), worn * 0.4)
    # creases in the crook: three short dark arcs
    cu = wrapd(U, uf, L)
    for k, dv in enumerate((-0.05, 0.0, 0.055)):
        arc = np.abs(V - vel - dv - 1.6 * cu * cu) < 0.006
        arc &= cu < 0.10 - 0.02 * abs(k - 1)
        col = np.where(arc[..., None], col * 0.58, col)
        hgt = np.where(arc, hgt - 0.006, hgt)
    # a shadow above the cuff band
    col = col * (0.62 + 0.38 * K.sstep(ve + 0.06, ve + 0.26, V))[..., None]
    return col, hgt


def st_lining(U, V, isl):
    n = K.fbm(U, V, 8, 3, 9)
    col = C("#3A2E34")[None, None, :] * (0.8 + 0.3 * n)[..., None]
    return col, 0.0 * n


def st_linen(U, V, isl):
    p = isl.params
    base = C(LINEN_D) if p.get("dark") else C(LINEN)
    n = K.fbm(U, V, 7, 4, 11)
    weave = 0.5 + 0.25 * (np.sin(2 * PI * U / 0.014) + np.sin(2 * PI * V / 0.014))
    col = base[None, None, :] * (0.86 + 0.14 * n + 0.05 * weave)[..., None]
    hgt = 0.002 * weave
    if p.get("frill"):
        fold = 0.5 + 0.5 * np.sin(U * 2 * PI / 0.24)
        col = col * (0.82 + 0.25 * fold)[..., None]
        hgt = hgt + 0.01 * fold
    if p.get("stitch"):
        col, hgt = stitches(col, hgt, U, V, isl, p["stitch"], 0.02, "#3E3A36", 0.03)
    col = wear(col, U, V, isl, p.get("edges", ""), 0.05, "#A8A296", 0.4)
    return col, hgt


def st_wool(U, V, isl):
    base = C(GRAPHITE)
    n = K.fbm(U, V, 5, 4, 13)
    tw = np.sin(2 * PI * (U + V) / 0.028)
    col = base[None, None, :] * (0.84 + 0.3 * n + 0.07 * tw)[..., None]
    col = K.lerp(col, C("#2E3036"), K.sstep(0.5, 0.75, K.fbm(U, V, 3, 3, 14)) * 0.4)
    col = K.lerp(col, C("#5A5E66"), K.sstep(0.65, 0.85, K.fbm(U, V, 4, 3, 15)) * 0.25)  # worn lighter at the knees
    hgt = 0.002 * tw
    L = isl.gb[1] - isl.gb[0]
    for su in (0.0, L * 0.5):
        du = wrapd(U, su, L)
        col = np.where((du < 0.007)[..., None], col * 0.55, col)
        st = (np.abs(du - 0.018) < 0.004) & K.dash(V, 0.03)
        col = np.where(st[..., None], C("#7D8088"), col)
    return col, hgt


def st_leather(U, V, isl):
    p = isl.params
    base, base2 = C(p.get("base", "#3B2A1F")), C(p.get("base2", "#3B2A1F"))
    n = K.fbm(U, V, 7, 4, 21)
    grain = K.vnoise(U, V, 110, 22)
    col = K.lerp(base[None, None, :] * np.ones(U.shape + (3,)), base2, n * 0.9)
    col = col * (0.88 + 0.22 * n + 0.07 * grain)[..., None]
    hgt = 0.002 * grain
    sc = np.abs(K.fbm(U, V, 16, 2, 23) - 0.5) < 0.0045
    col = np.where(sc[..., None], col * 1.22, col)
    # rubbed lighter patches (worn leather), darker oiled patches
    col = K.lerp(col, col * 1.35 + 0.02, K.sstep(0.62, 0.82, K.fbm(U, V, 5, 3, 25)) * 0.35)
    if p.get("creases"):
        wv = np.sin(2 * PI * (V + 0.025 * np.sin(U * 17)) / 0.085)
        cm = (wv > 0.9) & (K.fbm(U, V, 4, 2, 24) > 0.45)
        col = np.where(cm[..., None], col * 0.62, col)
        hgt = np.where(cm, hgt - 0.006, hgt)
        hl = (wv > 0.55) & (wv < 0.8)
        col = np.where(hl[..., None], col * 1.15, col)
    if p.get("tool"):
        a, b = (U + V) / 0.09, (U - V) / 0.09
        d = np.minimum(np.abs(a - np.round(a)), np.abs(b - np.round(b))) * 0.09 / math.sqrt(2)
        m = d < 0.0035
        col = np.where(m[..., None], col * 0.62, col)
        hgt = np.where(m, hgt - 0.004, hgt)
    if p.get("seam_back"):
        L = isl.gb[1] - isl.gb[0]
        du = wrapd(U, L * 0.25, L)
        col = np.where((du < 0.007)[..., None], col * 0.6, col)
        st = (np.abs(du - 0.017) < 0.004) & K.dash(V, 0.03)
        col = np.where(st[..., None], C("#9A8E7E"), col)
    flags = p.get("edges", "")
    if flags:
        d = edist(U, V, isl, flags)
        col = K.lerp(col, col * 1.6 + 0.04, K.sstep(0.02, 0.0, d) * 0.85)
        hgt = hgt + 0.006 * K.sstep(0.0, 0.03, d)
    if p.get("stitch"):
        col, hgt = stitches(col, hgt, U, V, isl, p["stitch"], 0.02, "#A49A8A")
    if p.get("rivets"):
        col, hgt = rivets(col, hgt, U, V, isl, p["rivets"], 0.045 if p["rivets"] != "c" else 0.0, 0.075)
    if p.get("studs"):
        g = isl.gb
        L = g[3] - g[2]
        um = (g[0] + g[1]) / 2
        per = L / 22
        cv = (np.round((V - g[2]) / per - 0.5) + 0.5) * per + g[2]
        front = wrapd(cv, g[2] + L * 0.75, L) < L * 0.09
        r = np.sqrt((V - cv) ** 2 + (U - um) ** 2)
        m = (r < 0.022) & ~front
        sh = np.clip(1 - r / 0.022, 0, 1)
        bc = C(SILVER) * (0.5 + 0.7 * sh ** 0.7)[..., None]
        if V3:
            bc = K.lerp(C(SILVER_E), C(SILVER) * 0.78, sh ** 0.7)
        ring = (r >= 0.022) & (r < 0.030) & ~front
        col = np.where(ring[..., None], col * 0.55, col)
        col = np.where(m[..., None], bc, col)
        hgt = np.where(m, hgt + 0.012 * sh ** 0.5, hgt)
    if p.get("mud"):
        g = isl.gb
        vb = (V - g[2]) / max(1e-3, g[3] - g[2])
        n2 = K.fbm(U, V, 7, 4, 27)
        if p["mud"] == "shaft":
            reach = 0.30 + 0.2 * n2
            m = K.sstep(reach, reach - 0.15, vb) * K.sstep(0.35, 0.6, n2 + 0.3 * (1 - vb))
        else:
            m = K.sstep(0.45, 0.7, n2 + 0.25 * K.sstep(0.6, 0.0, np.abs((U - g[0]) / max(1e-3, g[1] - g[0]) - 0.5)))
        mc = K.lerp(C("#3E3A36"), C("#5A564E"), K.vnoise(U, V, 60, 28))
        col = K.lerp(col, mc, m * 0.6)
        hgt = hgt + 0.004 * m
    if p.get("rim"):
        g = isl.gb
        vt = np.clip((V - g[2]) / max(1e-3, g[3] - g[2]), 0, 1)
        col = col * (0.92 + 0.16 * vt)[..., None]
    return np.clip(col, 0, 1), hgt


def st_grip(U, V, isl):
    """A leather grip wrapped in a spiral cord."""
    n = K.fbm(U, V, 30, 3, 241)
    wrap = np.sin(2 * PI * (V + U * 0.6) / 0.03)
    col = K.lerp(C("#2A201A"), C("#5A4636"), 0.5 + 0.5 * wrap) * (0.85 + 0.25 * n)[..., None]
    return np.clip(col, 0, 1), 0.004 * wrap


def st_jerkin(U, V, isl):
    """The jerkin: dark brown leather panels (side and back seams with stitches, a yoke over the shoulders), a row of
    silver rivets along the front edges and the hem, a light rim on the edges, scuffed lighter on the chest and the
    shoulder blades, a tooled band along the front edges."""
    p = isl.params
    sub = K.Island("tmp", "leather")
    sub.gb, sub.params = isl.gb, dict(base=JERK, base2=JERK2)
    col, hgt = st_leather(U, V, sub)
    g = isl.gb
    L = p["L"]
    n = K.fbm(U, V, 5, 4, 151)
    for su in (L * 0.25, L * 0.5, L * 0.75):
        du = np.abs(U - su)
        col = np.where((du < 0.008)[..., None], col * 0.5, col)
        hgt = np.where(du < 0.008, hgt - 0.006, hgt)
        for e in (-1, 1):
            st = (np.abs(U - su - e * 0.022) < 0.004) & K.dash(V, 0.032)
            col = np.where(st[..., None], C("#A49A8A") * 0.9, col)
    vs = p["vs"]
    yoke = vs[5] + 0.06
    dv = np.abs(V - yoke)
    col = np.where((dv < 0.008)[..., None], col * 0.5, col)
    st = (np.abs(dv - 0.022) < 0.004) & K.dash(U, 0.032)
    col = np.where(st[..., None], C("#A49A8A") * 0.9, col)
    col = np.where((V > yoke)[..., None], col * 0.88, col)
    # quilted diamond panels on the back's middle (between the side seams)
    back = (U > L * 0.33) & (U < L * 0.67) & (V < yoke - 0.04) & (V > g[2] + 0.12)
    a, b = (U + V) / 0.11, (U - V) / 0.11
    dq = np.minimum(np.abs(a - np.round(a)), np.abs(b - np.round(b))) * 0.11 / math.sqrt(2)
    q = back & (dq < 0.004)
    col = np.where(q[..., None], col * 0.6, col)
    hgt = np.where(back, hgt + 0.006 * K.sstep(0.0, 0.02, dq), hgt)
    sc = K.sstep(0.62, 0.8, K.fbm(U, V, 6, 3, 152))
    col = K.lerp(col, C("#7A6450"), sc * 0.25)
    d = edist(U, V, isl, "lrb")
    border = (d > 0.025) & (d < 0.085)
    col = np.where(border[..., None], col * 0.8, col)
    col, hgt = stitches(col, hgt, U, V, isl, "lrb", 0.016, "#A49A8A", 0.03)
    col, hgt = rivets(col, hgt, U, V, isl, "lrb", 0.055, 0.07, 0.012)
    col = K.lerp(col, col * 1.6 + 0.04, K.sstep(0.018, 0.0, d) * 0.85)
    col = col * (0.92 + 0.12 * n)[..., None]
    return np.clip(col, 0, 1), hgt


def st_sole(U, V, isl):
    n = K.fbm(U, V, 9, 3, 41)
    col = C(SOLE3 if V3 else "#1E1814")[None, None, :] * ((0.92 + 0.14 * n) if V3 else (0.85 + 0.35 * n))[..., None]
    return col, 0.0 * n


def st_metal(U, V, isl, base, hi, lo, dark=False):
    g = isl.gb or [isl.lo[0], isl.hi[0], isl.lo[1], isl.hi[1]]
    vn = (V - g[2]) / max(1e-3, g[3] - g[2])
    streak = K.fbm(U * 1.0, V * 0.06, 30, 3, 51)
    n = K.fbm(U, V, 6, 4, 52)
    col = base[None, None, :] * (0.80 + 0.26 * streak + 0.12 * n)[..., None]
    col = col * (0.84 + 0.22 * vn + 0.16 * np.exp(-((vn - 0.66) / 0.09) ** 2))[..., None]
    grime = K.sstep(0.55, 0.8, K.fbm(U, V, 4, 3, 53))
    col = K.lerp(col, lo, grime * 0.25)
    sc = np.abs(K.fbm(U, V, 12, 2, 54) - 0.5) < 0.0022
    col = np.where(sc[..., None], np.minimum(col * 1.18, 1), col)
    if dark:
        col = col * 0.55
    return np.clip(col, 0, 1), np.zeros(U.shape)


def st_metal3(U, V, isl, base, edge):
    """v3 metal: never brighter than the base colour (it rendered white): the base in the middle of each part, darker
    towards its edges, brushed streaks and a little grime; the shine comes from metalness 1, roughness 0.35."""
    g = isl.gb or [isl.lo[0], isl.hi[0], isl.lo[1], isl.hi[1]]
    vn = np.clip((V - g[2]) / max(1e-3, g[3] - g[2]), 0, 1)
    un = np.clip((U - g[0]) / max(1e-3, g[1] - g[0]), 0, 1)
    e = np.minimum(np.minimum(vn, 1 - vn), np.minimum(un, 1 - un) * 0.6 + 0.2) * 2
    streak = K.fbm(U * 1.0, V * 0.06, 30, 3, 51)
    n = K.fbm(U, V, 6, 4, 52)
    # metal 1 reflects the whole sky: the albedo sits well under the base, which only a thin polished band reaches
    col = K.lerp(edge, base * 0.56, K.sstep(0.0, 0.6, e) * 0.8 + 0.1)
    col = K.lerp(col, base, np.exp(-((vn - 0.62) / 0.05) ** 2) * 0.7)
    col = col * (0.88 + 0.08 * streak + 0.06 * n)[..., None]
    col = K.lerp(col, edge * 0.8, K.sstep(0.6, 0.85, K.fbm(U, V, 4, 3, 53)) * 0.3)
    return np.clip(np.minimum(col, base * 1.02), 0, 1), np.zeros(U.shape)


def st_silver(U, V, isl):
    if V3:
        return st_metal3(U, V, isl, C(SILVER), C(SILVER_E))
    return st_metal(U, V, isl, C(SILVER), C("#F0F3F7"), C("#5A6068"))


def st_steel(U, V, isl):
    if V3:
        return st_metal3(U, V, isl, C(STEEL), C(STEEL_D))
    return st_metal(U, V, isl, C(STEEL), C("#C9CED6"), C("#33373B"))


def st_steeld(U, V, isl):
    """Blued dark steel (the prod, the butt plate): dark blue-grey with lighter polished edges."""
    if V3:
        return st_metal3(U, V, isl, C("#4E5664"), C("#22262C"))
    col, h = st_metal(U, V, isl, C("#4E5664"), C("#9AA4B4"), C("#22262C"))
    return col, h


def st_chain(U, V, isl):
    """A silver chain painted on a tube: links along V alternating face-on and edge-on."""
    k = np.mod(V / 0.05, 1.0)
    link = np.floor(V / 0.05)
    g = isl.gb or [isl.lo[0], isl.hi[0], isl.lo[1], isl.hi[1]]
    L = max(1e-3, g[1] - g[0])
    uu = np.mod((U - g[0]) / L, 1.0)
    face = np.mod(link, 2) == 0
    ringd = np.abs(np.sqrt(((k - 0.5) / 0.5) ** 2 + ((uu - 0.5) / 0.32) ** 2) - 0.75)
    m = np.where(face, ringd < 0.22, np.abs(uu - 0.5) < 0.12)
    base, _ = st_metal(U, V, isl, C(SILVER), C("#F0F3F7"), C("#5A6068"))
    col = np.where(m[..., None], base, base * 0.25)
    return np.clip(col, 0, 1), 0.006 * m


def st_cloak(U, V, isl):
    """The cloak: dusk-navy felted wool in a twill, cloudy darker and lighter patches, painted folds from the geometry,
    panel seams with silver-grey stitches, a light rim along the edges; the hem a dark band embroidered in silver-grey
    (a vine of thorns and crescent moons) above a rust piping; the front edge a rust facing (the lining turned out);
    dust and fraying at the hem. The collar (v1b) is stiff: quilted lines and a silver-thread edge."""
    p = isl.params
    g = isl.gb
    n = K.fbm(U, V, 3, 4, 171)
    n2 = K.fbm(U, V, 7, 4, 172)
    tw = np.sin(2 * PI * (U + V) / 0.022)
    nb = NAVY3 if p.get("v3") else (NAVY2 if p.get("v2") else NAVY)
    col = K.lerp(C(nb), C(NAVY_D), K.sstep(0.35, 0.68, n) * (0.8 if p.get("v2") else 1.0))
    col = K.lerp(col, C(NAVY_L), K.sstep(0.62, 0.85, n2) * (0.3 if p.get("v3") else 0.45))
    fine = K.vnoise(U, V, 140, 174)
    col = col * (0.90 + 0.06 * tw + 0.08 * fine)[..., None]
    hgt = 0.002 * tw + 0.002 * fine
    vt = np.clip((V - g[2]) / max(1e-3, g[3] - g[2]), 0, 1)
    if p.get("collar"):
        q = np.abs(np.mod(V / 0.05, 1.0) - 0.5) < 0.07
        col = np.where(q[..., None], col * 0.6, col)
        hgt = np.where(q, hgt - 0.004, hgt)
        d = edist(U, V, isl, "lrt")
        st = (np.abs(d - 0.025) < 0.006) & K.dash(np.where(np.minimum(U - g[0], g[1] - U) < g[3] - V, V, U), 0.03)
        col = np.where(st[..., None], C(THREAD), col)
        col = K.lerp(col, col * 1.7 + 0.05, K.sstep(0.018, 0.0, d) * 0.8)
        return np.clip(col, 0, 1), hgt
    # painted folds from the geometry (darker in the valleys, a sheen on the ridges)
    un = (U - g[0]) / max(1e-3, g[1] - g[0])
    fold = np.cos(2 * PI * p.get("folds", 5) * (un - 0.5) + 0.6)
    fdown = 1.0 - vt
    col = col * (0.82 + 0.26 * (0.5 + 0.5 * fold) * fdown ** 0.8 + 0.08 * (1 - fdown))[..., None]
    ridge = K.sstep(0.75, 1.0, fold) * fdown ** 0.8
    col = K.lerp(col, C("#5A6884" if p.get("v3") else "#6E7C9A"), ridge * 0.22)
    # panel seams
    L = g[1] - g[0]
    for su in (L / 3, 2 * L / 3):
        du = np.abs(U - g[0] - su)
        col = np.where((du < 0.008)[..., None], col * 0.55, col)
        st = (np.abs(du - 0.02) < 0.0045) & K.dash(V, 0.034)
        col = np.where(st[..., None], C(THREAD) * 0.75, col)
    if p.get("v2") and p.get("kind") == "half":
        # v2: a crescent moon and three stars embroidered in silver-grey thread on the left shoulder blade (free of the
        # crossbow), with a thin rust outline stitch: the night hunter's mark, readable from the player camera
        cu, cv, R = g[0] + 0.47 * L, g[2] + 0.66 * (g[3] - g[2]), 0.19
        m = crescent_mask(U, V, cu, cv, R, -0.5)
        edge = m & ~crescent_mask(U, V, cu, cv, R * 0.93, -0.5)
        col = np.where(m[..., None], C(THREAD) * (0.78 + 0.25 * n2[..., None]) * (0.92 + 0.08 * tw[..., None]), col)
        col = np.where(edge[..., None], C(RUST) * 0.9, col)
        hgt = np.where(m, hgt + 0.01, hgt)
        for su, sv, sr in ((0.22, 0.17, 0.045), (0.30, 0.02, 0.032), (0.16, -0.12, 0.026)):
            du, dv = U - (cu + su), V - (cv + sv)
            star = (np.abs(du) * np.abs(dv) < sr * sr * 0.05) & (np.abs(du) + np.abs(dv) < sr)
            star |= (du * du + dv * dv) < (sr * 0.22) ** 2
            col = np.where(star[..., None], C("#E2E6EC"), col)
            hgt = np.where(star, hgt + 0.008, hgt)
    # the hem band: thorny vine and crescents in silver-grey thread, rust piping above
    vb = V - g[2]
    HB = 0.17
    hemv = vb < HB
    hc = C(NAVY_D) * (0.75 + 0.3 * K.fbm(U, V, 30, 3, 178)[..., None])
    wave = 0.075 + 0.03 * np.sin(2 * PI * U / 0.22)
    vine = hemv & (np.abs(vb - wave) < 0.0055)
    thorn = hemv & (np.abs(np.mod(U, 0.055) - 0.0275 - (vb - wave) * 0.6) < 0.004) & (np.abs(vb - wave) < 0.02)
    cres = hemv & crescent_mask(np.mod(U, 0.22), vb, 0.165, 0.085, 0.028, 0.5)
    hc = np.where((vine | thorn | cres)[..., None], C(THREAD) * (0.75 + 0.25 * n2[..., None]), hc)
    col = np.where(hemv[..., None], hc, col)
    hgt = np.where(hemv, 0.010 + 0.005 * (vine | thorn | cres), hgt)
    pip = np.abs(vb - HB - 0.008) < 0.008
    col = np.where(pip[..., None], C(RUST) * (0.8 + 0.3 * n2[..., None]), col)
    hgt = np.where(pip, 0.018, hgt)
    # the front edge (u = 0): the rust lining turned out as a facing, its edge stitched
    if p.get("kind") == "half":
        du0 = U - g[0]
        fac = du0 < 0.06
        col = np.where(fac[..., None], C(RUST_D) * (0.8 + 0.3 * n2[..., None]), col)
        st = (np.abs(du0 - 0.06) < 0.005) & K.dash(V, 0.035)
        col = np.where(st[..., None], C(THREAD), col)
        hgt = np.where(fac, hgt + 0.008, hgt)
    # dust and fraying at the hem
    col = col * (1 - 0.18 * K.sstep(0.35, 0.0, vb))[..., None]
    mud = K.sstep(0.58, 0.78, K.fbm(U, V, 8, 4, 176) + 0.3 * K.sstep(0.3, 0.0, vb)) * K.sstep(0.35, 0.03, vb)
    col = K.lerp(col, C("#4A4A52") * (0.8 + 0.3 * n2[..., None]), mud * 0.45)
    # light rim along the edges and on the top (the shoulder catches light)
    d = edist(U, V, isl, "lrb")
    col = K.lerp(col, C("#6A7692" if p.get("v3") else "#7D89A6"), K.sstep(0.025, 0.0, d) * 0.55)
    col = col * (0.95 + 0.12 * K.sstep(0.7, 1.0, vt))[..., None]
    return np.clip(col, 0, 1), hgt


def st_cloak_in(U, V, isl):
    """The lining: muted rust wool in a visible twill, darker up under the shoulders, a seam or two."""
    g = isl.gb or [isl.lo[0], isl.hi[0], isl.lo[1], isl.hi[1]]
    n = K.fbm(U, V, 6, 4, 181)
    tw = np.sin(2 * PI * (U - V) / 0.026)
    col = C("#7A3A2A")[None, None, :] * (0.88 + 0.28 * n + 0.07 * tw)[..., None]
    col = K.lerp(col, C("#5E2C22"), K.sstep(0.5, 0.75, K.fbm(U, V, 2, 3, 183)) * 0.5)
    vt = np.clip((V - g[2]) / max(1e-3, g[3] - g[2]), 0, 1)
    col = col * (1.0 - 0.3 * K.sstep(0.6, 1.0, vt))[..., None]
    L = g[1] - g[0]
    for su in (L / 3, 2 * L / 3):
        du = np.abs(U - g[0] - su)
        col = np.where((du < 0.007)[..., None], col * 0.6, col)
    return np.clip(col, 0, 1), 0.002 * tw


def st_scarf(U, V, isl):
    """The scarf: graphite wool woven in a small diamond twill, wound round in overlapping turns (a shadowed lower
    edge under each turn, a lighter rolled top edge), two thin rust stripes along its edges; the bib with a rust
    border and a stitched point; the loose ends striped rust near the cut."""
    p = isl.params
    g = isl.gb or [isl.lo[0], isl.hi[0], isl.lo[1], isl.hi[1]]
    n = K.fbm(U, V, 6, 4, 251)
    a, b = (U + V) / 0.035, (U - V) / 0.035
    dm = np.minimum(np.abs(a - np.round(a)), np.abs(b - np.round(b)))
    weave = 0.5 + 0.5 * np.sin(2 * PI * U / 0.012) * np.sin(2 * PI * V / 0.012)
    col = C(SCARF)[None, None, :] * (0.86 + 0.26 * n + 0.05 * weave)[..., None]
    col = np.where((dm < 0.08)[..., None], col * 1.18 + 0.01, col)
    col = K.lerp(col, C(SCARF_L), K.sstep(0.62, 0.85, K.fbm(U, V, 3, 3, 252)) * 0.35)
    hgt = 0.002 * weave + 0.002 * (dm < 0.08)
    if p.get("band") and p.get("v3"):
        # v3: no even turns: two diagonal folds of unequal width (planes cut slantwise through the cowl, so each runs
        # low on one side and high on the other), a deep soft shadow under the wide one, a thin crisp one under the
        # narrow one, light on their upper lips; fine creases fanning from the knot at the back
        L = p.get("L", g[1] - g[0])
        H = g[3] - g[2]
        un = (U - g[0]) / max(1e-3, L)
        vr = (V - g[2]) / max(1e-3, H)
        sh = np.ones(U.shape)
        lit = np.zeros(U.shape)
        for c0, amp, ph, wdt, depth in ((0.415, 0.213, PI / 2, 0.16, 0.30), (0.106, 0.149, PI / 2, 0.07, 0.24)):
            c = c0 + amp * np.sin(2 * PI * un + ph)
            dv = vr - c
            sh = sh * (1 - depth * K.sstep(0.0, -0.02, dv) * K.sstep(-wdt, -0.01, dv))
            lit = np.maximum(lit, K.sstep(0.0, 0.03, dv) * K.sstep(0.09, 0.03, dv))
            hgt = hgt + 0.012 * K.sstep(-wdt, 0.0, dv) * (dv < 0.0)
        col = col * sh[..., None]
        col = K.lerp(col, C(SCARF_L) * 1.12, lit * 0.4)
        ku = np.abs(un - 0.25)  # the back (knot) at t = pi/2
        fan = np.sin((un - 0.25) * 60 / (0.3 + vr)) * K.sstep(0.22, 0.02, ku)
        col = col * (1 - 0.10 * K.sstep(0.6, 1.0, fan))[..., None]
        col = col * (0.94 + 0.06 * np.sin(2 * PI * un * 3 + 2.4 * K.fbm(U, V, 2, 2, 254)))[..., None]
        col = col * (0.82 + 0.18 * K.sstep(0.0, 0.18, vr))[..., None]  # darker low, where it meets the cloak
    elif p.get("band") and p.get("v2"):
        # v2: three slanting turns round the head (pitch 0.21, slope 0.22), a soft shadow under each turn's edge, its
        # upper edge catching light; soft creases between
        s_ = (V - g[2] + (U - g[0]) * 0.22) / 0.21
        fr = np.mod(s_, 1.0)
        col = col * (0.72 + 0.32 * K.sstep(0.0, 0.30, fr))[..., None]
        col = K.lerp(col, C(SCARF_L) * 1.15, K.sstep(0.86, 1.0, fr) * 0.45)
        cr = np.sin(2 * PI * (U - g[0]) / 0.31 + 3.0 * K.fbm(U, V, 2, 2, 254))
        col = col * (0.93 + 0.08 * cr)[..., None]
        hgt = hgt + 0.008 * K.sstep(0.0, 0.30, fr)
    elif p.get("band"):
        # turns of cloth round the head: diagonal bands (pitch 0.12) with a shadow under each turn's edge
        s_ = (V - g[2] + (U - g[0]) * 0.10) / 0.12
        fr = np.mod(s_, 1.0)
        col = col * (0.66 + 0.40 * K.sstep(0.0, 0.25, fr))[..., None]
        col = K.lerp(col, C("#6C7080"), K.sstep(0.88, 1.0, fr) * 0.45)
        hgt = hgt + 0.012 * K.sstep(0.0, 0.25, fr)
        vt = V - g[2]
        top = g[3] - V
        stripe = C("#2A2A30") if p.get("v2") else C(RUST)
        for v0 in (0.05,):
            col = np.where((np.abs(top - v0) < 0.007)[..., None], stripe * (0.85 + 0.2 * n[..., None]), col)
            col = np.where((np.abs(vt - v0) < 0.009)[..., None], stripe * (0.8 + 0.2 * n[..., None]), col)
        col = K.lerp(col, C("#7A7E8C") if not p.get("v2") else C("#B0705A"), K.sstep(0.025, 0.0, top) * 0.5)
    if p.get("knot"):
        tw = np.sin(2 * PI * (U * 0.7 + V) / 0.07)
        col = col * (0.82 + 0.2 * tw)[..., None]
        hgt = hgt + 0.006 * tw
    if p.get("bib"):
        d = edist(U, V, isl, "lrb")
        col = np.where(((d > 0.025) & (d < 0.042))[..., None], C(RUST) * (0.85 + 0.2 * n[..., None]), col)
        col, hgt = stitches(col, hgt, U, V, isl, "lrb", 0.012, "#8E92A0", 0.025)
        fold = np.sin(2 * PI * (U - g[0]) / 0.16)
        col = col * (0.9 + 0.1 * fold)[..., None]
    if p.get("tail"):
        vt = (V - g[2]) / max(1e-3, g[3] - g[2])
        if p.get("wrap"):
            vt = vt * 0.0 + 0.5  # the over-wrap: no end stripes, just the edges
        for v0 in (0.80, 0.86):
            col = np.where((np.abs(vt - v0) < 0.012)[..., None], C("#2A2A30") * (0.85 + 0.2 * n[..., None]), col)
        d = edist(U, V, isl, "lr")
        col = K.lerp(col, C("#767A88"), K.sstep(0.02, 0.0, d) * 0.6)
        ripple = np.sin(2 * PI * (V - g[2]) / 0.12)
        col = col * (0.88 + 0.14 * ripple)[..., None]
    return np.clip(col, 0, 1), hgt


def st_scarf_in(U, V, isl):
    n = K.fbm(U, V, 8, 3, 261)
    col = C("#2C2D33")[None, None, :] * (0.85 + 0.3 * n)[..., None]
    return col, 0.0 * n


def st_cord(U, V, isl):
    tw = np.sin(2 * PI * (V * 1.0 + U * 1.6) / 0.03)
    n = K.fbm(U, V, 20, 3, 221)
    if isl.params.get("rust"):
        col = K.lerp(C(RUST_D), C(RUST_L), 0.5 + 0.5 * tw) * (0.85 + 0.25 * n)[..., None]
    else:
        col = K.lerp(C("#3A3630"), C("#6E665A"), 0.5 + 0.5 * tw) * (0.85 + 0.25 * n)[..., None]
    return np.clip(col, 0, 1), 0.004 * tw


def st_wood(U, V, isl):
    """Dark walnut: long grain, darker knots; the stock with silver inlay lines and diamond studs along its sides; the
    cork lighter and pitted."""
    p = isl.params
    if p.get("cork"):
        n = K.fbm(U, V, 40, 3, 233)
        col = K.lerp(C("#8A6E4E"), C("#B09070"), n)
        return np.clip(col, 0, 1), 0.003 * n
    n = K.fbm(U * 4, V * 0.3, 20, 3, 231)
    knot = K.sstep(0.7, 0.85, K.fbm(U, V, 6, 3, 232))
    col = K.lerp(C(WOOD), C(WOOD_L), n) * (1 - 0.35 * knot)[..., None]
    gr = np.abs(np.sin(2 * PI * (U * 1.0 + 0.02 * np.sin(V * 20)) / 0.02)) < 0.15
    col = np.where(gr[..., None], col * 0.78, col)
    hgt = -0.002 * gr
    if p.get("inlay") and isl.gb:
        g = isl.gb
        Lu = g[1] - g[0]
        uu = np.mod((U - g[0]) / max(1e-3, Lu), 1.0)
        for c0 in (0.25, 0.75):
            line = (np.abs(uu - c0) < 0.012) & (V > g[2] + 0.12) & (V < g[3] - 0.08)
            col = np.where(line[..., None], C(SILVER) * 0.85, col)
            hgt = np.where(line, hgt + 0.004, hgt)
            cv = (np.round((V - g[2]) / 0.16 - 0.5) + 0.5) * 0.16 + g[2]
            dmd = (np.abs(V - cv) / 0.03 + np.abs(uu - c0) * Lu / 0.03) < 1.0
            dmd &= (V > g[2] + 0.12) & (V < g[3] - 0.08)
            col = np.where(dmd[..., None], C(SILVER), col)
            hgt = np.where(dmd, hgt + 0.006, hgt)
    return np.clip(col, 0, 1), hgt


def st_glass(U, V, isl):
    """A painted vial (no transparency in Roblox layered clothing): coloured liquid in the lower 2/3 with a lit
    meniscus, darker empty glass above, a vertical highlight streak and a rim of light at the sides."""
    p = isl.params
    g = isl.gb or [isl.lo[0], isl.hi[0], isl.lo[1], isl.hi[1]]
    vt = (V - g[2]) / max(1e-3, g[3] - g[2])
    L = max(1e-3, g[1] - g[0])
    uu = np.mod((U - g[0]) / L, 1.0)
    liq = C(p["liquid"])
    if V3:
        liq = liq * 0.7 + float(liq @ np.array([0.3, 0.59, 0.11])) * 0.3  # v3: about 30 % less saturated
    body = K.lerp(liq * 0.55, liq * 1.25, K.sstep(0.0, 0.6, vt))
    col = np.where((vt < 0.62)[..., None], body, C("#3A4048") * (0.8 + 0.4 * vt[..., None]))
    men = np.abs(vt - 0.62) < 0.025
    col = np.where(men[..., None], np.minimum(liq * 1.6 + 0.1, 1), col)
    streak = (np.abs(uu - 0.30) < 0.04) | (np.abs(uu - 0.38) < 0.012)
    col = np.where(streak[..., None], np.minimum((col * 0.5 + 0.38) if V3 else (col * 0.4 + 0.65), 1), col)
    side = np.minimum(np.abs(uu - 0.05), np.abs(uu - 0.55))
    col = K.lerp(col, col * 0.6, K.sstep(0.06, 0.0, side) * 0.5)
    return np.clip(col, 0, 1), np.zeros(U.shape)


STYLES = {
    "woolp": st_woolp, "lining": st_lining, "linen": st_linen, "wool": st_wool, "leather": st_leather,
    "jerkin": st_jerkin, "sole": st_sole, "silver": st_silver, "steel": st_steel, "steeld": st_steeld,
    "chain": st_chain, "cloak": st_cloak, "cloak_in": st_cloak_in, "scarf": st_scarf, "scarf_in": st_scarf_in,
    "cord": st_cord, "wood": st_wood, "glass": st_glass, "grip": st_grip,
}

# (metalness, roughness) per style: Roblox SurfaceAppearance MetalnessMap / RoughnessMap
MR = {"silver": (1.0, 0.32), "steel": (1.0, 0.42), "steeld": (1.0, 0.38), "chain": (1.0, 0.35),
      "leather": (0.0, 0.6), "jerkin": (0.0, 0.58), "grip": (0.0, 0.7), "sole": (0.0, 0.8), "wood": (0.0, 0.55),
      "glass": (0.0, 0.08), "cord": (0.0, 0.85), "scarf": (0.0, 0.92), "scarf_in": (0.0, 0.92)}

def paint(isls):
    col = np.ones((K.ATLAS, K.ATLAS, 3)) * np.array([0.30, 0.30, 0.26])
    nrm = np.zeros((K.ATLAS, K.ATLAS, 3))
    nrm[..., 2] = 1.0
    met = np.zeros((K.ATLAS, K.ATLAS))
    rough = np.full((K.ATLAS, K.ATLAS), 0.9)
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
        gy, gx = np.gradient(hh)
        if isl.rot:
            gx, gy = gy, gx
        n = np.stack([-gx * s, -gy * s, np.ones_like(hh)], -1)
        n /= np.linalg.norm(n, axis=-1, keepdims=True)
        nrm[y0:y0 + h, x0:x0 + w] = n
        m, r = MR.get(isl.style, (0.0, 0.9))
        if V3 and isl.style == "silver":
            r = 0.35
        met[y0:y0 + h, x0:x0 + w] = m
        rough[y0:y0 + h, x0:x0 + w] = r - 0.08 * np.clip(hh * 20, 0, 1) if r < 0.9 else r
    return col, nrm, met, rough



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


BASE_LAYERS = ("Koszula", "Spodnie", "Kaftan", "Kubrak", "Buty")
TITLES = {"v1a": "Lowca Nocy v1a - polplaszcz na lewym ramieniu, kusza ukosem na plecach",
          "v1b": "Lowca Nocy v1b - pelerynka z kolnierzem, kusza pionowo na plecach",
          "v3": "Lowca Nocy v3 - konce chusty na kosciach (spoczynek ~8, chod ~15, bieg ~38 st.), ciemne podeszwy"}


def bake_split_ao(objs, P):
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
    if SCARF_TAILS:
        add_tail_bones(body)
    dens = K.pack(list(K.ISL.values()))
    print("%s: atlas density %.1f px/stud" % (variant, dens))
    placeholder = [bpy.data.materials.new("tmp0"), bpy.data.materials.new("tmp1")]
    objs = {name: K.to_object(pc, body.arm, placeholder) for name, pc in P.items()}
    tris = {name: sum(len(p.vertices) - 2 for p in ob.data.polygons) for name, ob in objs.items()}
    print("%s: triangles %d %s" % (variant, sum(tris.values()), tris))
    used = sum(i.rect[2] * i.rect[3] for i in K.ISL.values() if i.rect)
    print("%s: atlas fill %.1f %%" % (variant, 100.0 * used / K.ATLAS ** 2))
    if not bake:
        return body, objs, tris, P, None
    col, nrm, met, rough = paint(K.ISL.values())
    ao = bake_split_ao(objs, P)
    for isl in K.ISL.values():
        if isl.shared and isl.rect:
            x0, y0, w, h = isl.rect
            ao[y0:y0 + h, x0:x0 + w] = 1.0
    for nm, keep in (("cloak_in", 0.5), ("scarf", 0.5), ("bando", 0.7 if VARIANTS[variant].get("v2") else 0.0)):
        isl = K.ISL.get(nm)
        if isl is not None and isl.rect and keep:
            # the lining faces the body and the scarf's turns face the head: the bake turns them too dark; v2: the
            # bandolier under the knives too (it lost its tan under their shadow)
            x0, y0, w, h = isl.rect
            ao[y0:y0 + h, x0:x0 + w] = keep + (1 - keep) * ao[y0:y0 + h, x0:x0 + w]
    a = np.clip(ao, 0, 1) ** 0.9
    dirt = np.ones((K.ATLAS, K.ATLAS, 3)) * np.array([0.22, 0.22, 0.26])
    col = col * (a[..., None] + (1 - a[..., None]) * dirt)
    from PIL import Image

    img = Image.fromarray((np.flipud(np.clip(col, 0, 1)) * 255).astype(np.uint8))
    paths = {"color": os.path.join(out, "%s_atlas.png" % variant), "normal": os.path.join(out, "%s_atlas_normal.png" % variant),
             "metal": os.path.join(out, "%s_metal.png" % variant), "rough": os.path.join(out, "%s_rough.png" % variant)}
    img.save(paths["color"])
    Image.fromarray((np.flipud(nrm * 0.5 + 0.5) * 255).astype(np.uint8)).save(paths["normal"])
    Image.fromarray((np.flipud(met) * 255).astype(np.uint8)).save(paths["metal"])
    Image.fromarray((np.flipud(np.clip(rough, 0, 1)) * 255).astype(np.uint8)).save(paths["rough"])
    mats = K.outfit_materials(paths["color"], paths["normal"], "LN_" + variant,
                              metal=(0.35, 0.5, 1.0) if VARIANTS[variant].get("v3") else None)
    for ob in objs.values():
        ob.data.materials.clear()
        for m in mats:
            ob.data.materials.append(m)
    return body, objs, tris, P, paths


def add_face_preview():
    """Render only (not exported, not part of the outfit): the face decal's eyes on the block head, so the renders
    show that the scarf leaves them free. Two dark ovals with a light glint at z 2.62."""
    m = bpy.data.materials.new("eyes")
    m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (0.02, 0.02, 0.025, 1)
    b.inputs["Roughness"].default_value = 0.3
    w = bpy.data.materials.new("glint")
    w.use_nodes = True
    w.node_tree.nodes.get("Principled BSDF").inputs["Base Color"].default_value = (0.9, 0.9, 0.9, 1)
    obs = []
    for e in (-1, 1):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, radius=1.0, location=(0.19 * e, -0.598, 2.62))
        ob = bpy.context.active_object
        ob.scale = (0.055, 0.012, 0.078)
        ob.data.materials.append(m)
        obs.append(ob)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=8, ring_count=4, radius=1.0, location=(0.19 * e + 0.018, -0.610, 2.65))
        g2 = bpy.context.active_object
        g2.scale = (0.016, 0.004, 0.02)
        g2.data.materials.append(w)
        obs.append(g2)
    return obs


def set_pose(body, name):
    arm = body.arm

    def rot(bone, deg):
        b = arm.data.bones[bone]
        ax = (b.matrix_local.to_3x3().inverted() @ X).normalized()
        arm.pose.bones[bone].matrix_basis = Matrix.Rotation(math.radians(deg), 4, ax)

    def tails(pose):
        if pose in TAIL_SWING:
            for _, bone in SCARF_TAILS:
                if bone in arm.pose.bones:
                    rot(bone, tail_swing(bone, pose))

    if name != "run":
        body.pose(name)
        if name in CAPE_SWING and "Cape" in arm.pose.bones:
            rot("Cape", CAPE_SWING[name])
        tails(name)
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
    tails("run")
    bpy.context.view_layer.update()


def label(im, text):
    from PIL import ImageDraw

    ImageDraw.Draw(im).text((8, 6), text, fill=(20, 22, 26))
    return im


def titled(im, text):
    from PIL import Image, ImageDraw

    out = Image.new("RGB", (im.width, im.height + 30), (34, 38, 48))
    out.paste(im, (0, 30))
    ImageDraw.Draw(out).text((10, 9), text, fill=(230, 226, 214))
    return out


def sheet_render(body, out, variant, samples=24):
    from PIL import Image

    cam, key, warm = K.look_scene((300, 440), samples)
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = 6.6
    centre = Vector((0, 0, 0.45))
    rows = []
    names = {"rest": "spoczynek", "walk": "chod", "run": "bieg"}
    vn = {"front": "przod", "three": "3/4", "side": "bok", "back": "tyl"}
    for pose in ("rest", "walk", "run"):
        set_pose(body, pose)
        row = []
        for view in ("front", "three", "side", "back"):
            yaw = math.radians(lclib.VIEWS[view][0])
            d = Vector((math.sin(yaw), -math.cos(yaw), 0.18)).normalized()
            K.aim(cam, centre, centre + d * 12)
            K.place_lights(key, warm, d, centre)
            row.append(label(K.shoot(os.path.join(out, "_t.png")), "%s %s" % (names[pose], vn[view])))
        rows.append(row)
    set_pose(body, "rest")
    w, h = rows[0][0].size
    im = Image.new("RGB", (w * 4, h * len(rows)))
    for j, row in enumerate(rows):
        for i, t in enumerate(row):
            im.paste(t, (i * w, j * h))
    p = os.path.join(out, "%s_widoki.png" % variant)
    titled(im, TITLES.get(variant, "Lowca Nocy " + variant)).save(p)
    return p


def close_render(body, out, variant, samples=32):
    from PIL import Image

    cam, key, warm = K.look_scene((620, 760), samples)
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = 2.9
    tiles = []
    for yaw, cz in ((28.0, 1.25), (-150.0, 1.3)):
        centre = Vector((0.0, 0, cz))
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


def ground_plane():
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
    return gr


def player_render(body, out, variant, samples=24, views=(("kamera_gracza", 172.0), ("kamera_przod", 12.0))):
    """The game's camera: 35 studs off, 35 deg from above, 70 deg vertical field of view, over grey cobbles; the full
    frame and a 3x crop."""
    from PIL import Image

    cam, key, warm = K.look_scene((960, 600), samples)
    cam.data.type = "PERSP"
    cam.data.sensor_fit = "VERTICAL"
    cam.data.angle = math.radians(70)
    gr = ground_plane()
    set_pose(body, "walk")
    centre = Vector((0, 0, 0.3))
    paths = []
    for name, yaw in views:
        y = math.radians(yaw)
        el = math.radians(35)
        d = Vector((math.sin(y) * math.cos(el), -math.cos(y) * math.cos(el), math.sin(el)))
        K.aim(cam, centre, centre + d * 35)
        K.place_lights(key, warm, d, centre)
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


def roblox_render(body, objs, out, variant, paths, samples=24):
    """Only what a Roblox SurfaceAppearance has: colour, normal, metalness, roughness maps (no sheen, no emission,
    no AO beyond what the colour map carries); a plain sun and sky; front, 3/4, back at rest and back walking."""
    from PIL import Image, ImageDraw

    col = bpy.data.images.load(paths["color"], check_existing=True)
    nor = bpy.data.images.load(paths["normal"], check_existing=True)
    met = bpy.data.images.load(paths["metal"], check_existing=True)
    rou = bpy.data.images.load(paths["rough"], check_existing=True)
    for im in (nor, met, rou):
        im.colorspace_settings.name = "Non-Color"
    mat = bpy.data.materials.new("roblox_" + variant)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")

    def tex(img):
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = img
        return t

    nt.links.new(tex(col).outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(tex(met).outputs["Color"], bsdf.inputs["Metallic"])
    nt.links.new(tex(rou).outputs["Color"], bsdf.inputs["Roughness"])
    nm = nt.nodes.new("ShaderNodeNormalMap")
    nm.uv_map = "UVMap"
    nt.links.new(tex(nor).outputs["Color"], nm.inputs["Color"])
    nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
    if "Sheen Weight" in bsdf.inputs:
        bsdf.inputs["Sheen Weight"].default_value = 0.0
    saved = {k: list(ob.data.materials) for k, ob in objs.items()}
    for ob in objs.values():
        ob.data.materials.clear()
        ob.data.materials.append(mat)
        for p in ob.data.polygons:
            p.material_index = 0
    for ob in list(bpy.data.objects):
        if ob.type in ("LIGHT", "CAMERA"):
            bpy.data.objects.remove(ob, do_unlink=True)
    sc = bpy.context.scene
    cam, key, warm = K.look_scene((320, 470), samples)
    warm.data.energy = 0.0
    key.data.color = (1, 1, 1)
    key.data.energy = 3.0
    sc.world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.6, 0.63, 0.68, 1)
    sc.world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.8
    try:
        sc.view_settings.look = "None"
    except TypeError:
        pass
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = 6.6
    centre = Vector((0, 0, 0.45))
    shots = []
    for pose, view, lab in (("rest", "front", "spoczynek przod"), ("rest", "three", "spoczynek 3/4"),
                            ("rest", "back", "spoczynek tyl"), ("walk", "back", "chod tyl")):
        set_pose(body, pose)
        yaw = math.radians(lclib.VIEWS[view][0])
        d = Vector((math.sin(yaw), -math.cos(yaw), 0.18)).normalized()
        K.aim(cam, centre, centre + d * 12)
        kd = Vector((0.4, -0.5, 1.0)).normalized()
        key.rotation_euler = (-kd).to_track_quat("-Z", "Y").to_euler()
        t = K.shoot(os.path.join(out, "_t.png"))
        ImageDraw.Draw(t).text((8, 8), lab, fill=(20, 22, 26))
        shots.append(t)
    set_pose(body, "rest")
    w, h = shots[0].size
    sheet = Image.new("RGB", (w * 4, h + 30), (34, 38, 48))
    for i, im in enumerate(shots):
        sheet.paste(im, (i * w, 30))
    ImageDraw.Draw(sheet).text((10, 9), "Lowca Nocy %s - tylko mapy Roblox (kolor, normal, metal, szorstkosc); "
                               "bez sheen, bez emisji" % variant, fill=(230, 226, 214))
    p = os.path.join(out, "%s_roblox_mapy.png" % variant)
    sheet.save(p)
    for k, ob in objs.items():
        ob.data.materials.clear()
        for m in saved[k]:
            ob.data.materials.append(m)
    return p


def atlas_sheet(out, variant, paths):
    """The colour atlas next to the normal map (one image for the report)."""
    from PIL import Image

    a = Image.open(paths["color"]).convert("RGB").resize((768, 768))
    n = Image.open(paths["normal"]).convert("RGB").resize((768, 768))
    im = Image.new("RGB", (1536, 768))
    im.paste(a, (0, 0))
    im.paste(n, (768, 0))
    p = os.path.join(out, "%s_atlas_plansza.png" % variant)
    titled(im, "Lowca Nocy %s - atlas koloru 1024 (lewo) i normal (prawo)" % variant).save(p)
    return p


# ---------------------------------------------------------------------------------------------------------------
# poke-through check, report, export

LINING = ("lining", "linen_in", "leather_in", "cloak_in", "scarf_in")
LAYER = {"Spodnie": 1, "Koszula": 2, "Kaftan": 3, "Kubrak": 4, "Buty": 4}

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
    out = set()
    for f, isl in zip(piece.sub.faces, piece.sub.isl):
        if not isl.name.split("_R")[0] in LINING:
            out.update(f)
    return out


def clip_check(body, objs, P, poses=("walk", "run"), reach=0.30):
    """Poke-through count: (1) an inner surface's vertex that a layer covered in the rest pose and that in the pose has
    the layer behind it instead; (2) intersecting triangles of the cloak's hanging part (z < 1.4), the crossbow and the
    scarf (incl. the head) against every other layer and the body, at rest and in the poses."""
    inner = {"body:" + k: (ob, None) for k, ob in body.parts.items() if k not in ("Head", "LeftHand", "RightHand")}
    for name in ("Koszula", "Spodnie", "Kaftan", "Kubrak", "Buty"):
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
                if oname == iname or LAYER.get(oname, 9) <= LAYER.get(iname, 0) or oname == "Chusta":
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
                    continue
                back = bt[oname].ray_cast(p, -n, reach)
                if back[0] is not None and back[3] > 0.006:
                    key = (pose, iname, oname)
                    c, mx, ps = report.get(key, (0, 0.0, []))
                    ps.append(p)
                    report[key] = (c + 1, max(mx, back[3]), ps)
    nf = K.ISL["cloak"].params["nfaces"]
    set_pose(body, "rest")
    co, _, polys = world_mesh(objs["Peleryna"])
    hang = [i for i in range(nf) if sum(co[v].z for v in polys[i]) / len(polys[i]) < 1.40]
    body_parts = {"body:" + k: ob for k, ob in body.parts.items()}
    for pose in ("rest",) + tuple(poses):
        set_pose(body, pose)
        cur = {k: world_mesh(ob) for k, ob in objs.items()}
        cur.update({k: world_mesh(ob) for k, ob in body_parts.items()})
        for who, sel in (("Peleryna", hang), ("Kusza", None), ("Chusta", None)):
            co, _, polys = cur[who]
            if sel is not None:
                polys = [polys[i] for i in sel]
            cb = BVHTree.FromPolygons(co, polys)
            for k, (c2, _, p2) in cur.items():
                if k == who or (who == "Peleryna" and k == "body:Head") or (who != "Chusta" and k == "Chusta" and
                                                                             who == "Kusza" and False):
                    continue
                if who == "Kusza" and k == "Peleryna" and (pose, "Peleryna", "Kusza") in report:
                    continue
                ov = cb.overlap(BVHTree.FromPolygons(c2, p2))
                if ov:
                    q = sum((co[v] for v in polys[ov[0][0]]), Vector()) / len(polys[ov[0][0]])
                    report[(pose, who, k)] = (len(ov), 0.0, [q])
    set_pose(body, "rest")
    for (pose, a, b), (c, mx, ps) in sorted(report.items()):
        print("clip %-5s %-22s through %-18s %4d, deepest %.3f  at %s" % (
            pose, a, b, c, mx, " ".join("(%.2f %.2f %.2f)" % tuple(q) for q in ps[:4])))
    print("clip total: %d" % sum(r[0] for r in report.values()))
    return report


def head_gap(body, objs):
    """The scarf's smallest distance to the head (inner surface): must stay > 0 (no poke-through of the head)."""
    co, _, polys = world_mesh(body.parts["Head"])
    hb = BVHTree.FromPolygons(co, polys)
    sc, _, _ = world_mesh(objs["Chusta"])
    best = 9.0
    for q in sc:
        if q.z < 1.93:
            continue
        loc, n, _, dist = hb.find_nearest(q)
        if loc is None:
            continue
        sgn = 1.0 if (q - loc).dot(n) >= 0 else -1.0
        best = min(best, sgn * dist)
    return round(best, 4)


def tail_gap(body, objs):
    """v3: the scarf's loose ends' smallest distance to the cloak, the crossbow and the bandolier, per pose."""
    out = {}
    for pose in ("rest", "walk", "run"):
        set_pose(body, pose)
        sc = world_mesh(objs["Chusta"])[0]
        tail = [q for q in sc if q.z < 2.05 and q.y > 0.55]
        best = 9.0
        for k in ("Peleryna", "Kusza", "Pas"):
            co, _, polys = world_mesh(objs[k])
            t = BVHTree.FromPolygons(co, polys)
            for q in tail:
                loc = t.find_nearest(q)[0]
                if loc is not None:
                    best = min(best, (q - loc).length)
        out[pose] = round(best, 3)
    set_pose(body, "rest")
    return out


def silhouette(body, objs):
    """The outline from the back at rest (cloak, crossbow, scarf): width in z bands."""
    set_pose(body, "rest")
    co = []
    for k in ("Peleryna", "Kusza", "Chusta", "Pas"):
        co += world_mesh(objs[k])[0]
    xs = np.array([[q.x, q.y, q.z] for q in co])
    out = {}
    for name, z0, z1 in (("glowa_z2.0-2.5", 2.0, 2.5), ("barki_z1.35-1.60", 1.35, 1.60), ("pas_z0.3-0.6", 0.3, 0.6),
                         ("dol_z-0.4-0.0", -0.4, 0.0)):
        m = (xs[:, 2] > z0) & (xs[:, 2] < z1)
        out[name] = round(float(xs[m, 0].max() - xs[m, 0].min()), 3) if m.any() else 0.0
    sc = np.array([[q.x, q.y, q.z] for q in world_mesh(objs["Chusta"])[0]])
    out["konce_chusty_max_y_za_glowa"] = round(float(sc[:, 1].max() - 0.6), 3)
    out["konce_chusty_max_x"] = round(float(np.abs(sc[:, 0]).max()), 3)
    return out


ACCESSORIES = {
    "v1a": ["chusta na dolna polowe glowy (sztywne akcesorium glowy): kaptur-kolnierz, trojkat na piersi z fredzlem, "
            "wezel z tylu i dwa luzne konce z rdzawymi paskami",
            "bandolier przez piers i plecy z 5 nozami do rzucania (pierscienie glowic ze srebra) i stalowa klamra",
            "kusza na plecach (orzech z srebrna inkrustacja, stalowy luk, cieciwa, strzemie, zamek)",
            "srebrna zapinka-polksiezyc na polplaszczu i lancuszek przez piers",
            "pas z klamra i srebrnymi nitami", "dwie sakwy ze srebrnymi guzami",
            "trzy fiolki (morska, fioletowa, zielona) w skorzanym uchwycie", "noz u pasa w pochwie",
            "karwasze skorzane z trzema paskami i klamrami (x2)", "wysokie buty z wywinieta cholewa i dwoma paskami (x2)",
            "kubrak spiety trzema paskami z klamrami"],
}
ACCESSORIES["v1b"] = [a.replace("na polplaszczu i lancuszek", "x2 na pelerynce i lancuszek") for a in ACCESSORIES["v1a"]]
LAYERS_TXT = {"v1a": ["Kaftan (welna sliwkowa)", "Kubrak (skora, paski)", "Polplaszcz (welna granatowa, podszewka rdzawa)",
                      "Chusta (welna grafitowa, sztywne akcesorium glowy)"],
              "v1b": ["Kaftan (welna sliwkowa)", "Kubrak (skora, paski)",
                      "Pelerynka z kolnierzem (welna granatowa, podszewka rdzawa)",
                      "Chusta (welna grafitowa, sztywne akcesorium glowy)"],
              "v3": ["Kaftan (welna sliwkowa, rekawy pikowane z lata na lokciu)", "Kubrak (skora, paski)",
                     "Polplaszcz (welna ciemnogranatowa, podszewka rdzawa)",
                     "Chusta (welna rdzawa/wisniowa, akcesorium glowy; konce na 2 kosciach)"]}
ACCESSORIES["v3"] = [
    "chusta na dolna polowe glowy (akcesorium glowy): kaptur-kolnierz z lamanym gornym brzegiem i dwiema skosnymi "
    "faldami, trojkat na piersi z fredzlem, wezel z tylu i dwa luzne konce (1.8 i 1.4) na kosciach ScarfTailL/R",
    "szeroki bandolier z brazowej skory przez piers i plecy z 7 nozami do rzucania (stalowe ostrza, srebrne glowice; "
    "2 na plecach) i stalowa klamra",
    "kusza na plecach (orzech ze srebrna inkrustacja, stalowy luk, cieciwa, strzemie, zamek)",
    "srebrna zapinka-polksiezyc na polplaszczu i lancuszek przez piers", "pas z klamra i srebrnymi nitami",
    "dwie sakwy ze srebrnymi guzami", "trzy fiolki (morska, fioletowa, zielona, przygaszone) w skorzanym uchwycie",
    "noz u pasa w pochwie", "karwasze skorzane z trzema paskami i klamrami (x2)",
    "wysokie buty z wywinieta cholewa, dwoma paskami i ciemna podeszwa (x2)", "kubrak spiety trzema paskami z klamrami",
    "laty na lokciach rekawow (x2)"]


def write_report(path, variant, tris, rep, extra=None):
    import json

    nonhead = {k: v for k, v in tris.items() if k != "Chusta"}
    out = {
        "rzecz": "postac.lowca_nocy", "wersja": variant, "cialo": "cialo_b v3",
        "trojkaty": {"warstwy": tris, "razem": sum(tris.values()), "limit_razem": 11700, "limit_warstwa": 4000,
                     "max_warstwa": max(nonhead.values()), "chusta_akcesorium_glowy": tris.get("Chusta", 0),
                     "limit_ozdoba_glowy": 1500},
        "warstwy_ubioru": LAYERS_TXT.get(variant, LAYERS_TXT["v1a"]),
        "materialy": [("welna (kaftan sliwkowy, spodnie grafitowe, plaszcz ciemnogranatowy, chusta rdzawa)"
                       if variant == "v3" else
                       "welna (kaftan sliwkowy, spodnie grafitowe, plaszcz granatowy, chusta grafitowa)"),
                      "skora (kubrak, paski, pas, sakwy, buty, karwasze, pochwy)", "len (mankiety)",
                      "metal: srebro (nity, zapinka, lancuszek, pierscienie) i stal (klamry, luk kuszy, ostrza)",
                      "drewno orzechowe (lozysko kuszy)", "szklo (fiolki)"],
        "akcesoria": ACCESSORIES.get(variant, ACCESSORIES["v1a"]),
        "atlas": {"rozmiar": K.ATLAS, "normal": True, "metal": True, "szorstkosc": True,
                  "wypelnienie_proc": round(100.0 * sum(i.rect[2] * i.rect[3] for i in K.ISL.values() if i.rect)
                                            / K.ATLAS ** 2, 1)},
        "przebicia": {
            "metoda": "clip_check: (1) wierzcholki warstw wewnetrznych (cialo bez glowy i dloni, Koszula, Spodnie, "
                      "Kaftan, Kubrak, Buty) zakryte w spoczynku i odsloniete w pozie; (2) przeciecia trojkatow: "
                      "Peleryna (czesc wiszaca, z<1.4), Kusza i Chusta z kazda warstwa i z cialem (Chusta takze z "
                      "glowa) w spoczynku, chodzie i biegu",
            "pozy": {"walk": "lclib walk + Cape %g st." % CAPE_SWING["walk"] + (
                         ", konce chusty +%g st." % TAIL_SWING["walk"] if SCARF_TAILS else ""),
                     "run": "krok biegu: nogi +-48, kolano 75, rece +-45, Cape %g st." % CAPE_SWING["run"] + (
                         ", konce chusty +%g/+%g st." % (TAIL_SWING["run"], TAIL_SWING["run"] + 2) if SCARF_TAILS
                         else "")},
            "razem": sum(r[0] for r in rep.values()),
            "lista": [{"poza": k[0], "co": k[1], "przez": k[2], "ile": r[0], "glebokosc": round(r[1], 3),
                       "gdzie": [[round(c, 2) for c in q] for q in r[2][:3]]} for k, r in sorted(rep.items())],
        },
    }
    for pose in ("rest", "walk", "run"):
        out["przebicia"][pose] = sum(r[0] for k, r in rep.items() if k[0] == pose)
    if extra:
        out.update(extra)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print("report", path)


def export_glb(body, objs, path):
    """The outfit and the armature only (no body, no template head)."""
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
    ap.add_argument("--variant", default="v1a")
    ap.add_argument("--report", default="")
    ap.add_argument("--only", default="check,sheet,close,player,roblox,glb")
    ap.add_argument("--samples", type=int, default=24)
    args = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else None)
    os.makedirs(args.out, exist_ok=True)
    templates = args.templates.rstrip("/") + "/"
    only = set(args.only.split(","))
    for v in args.variant.split(","):
        body, objs, tris, P, paths = make(v, templates, args.out, bake=only - {"check", "tris"} != set())
        if "tris" in only:
            continue
        if "check" in only:
            rep = clip_check(body, objs, P)
            sil = silhouette(body, objs)
            gap = head_gap(body, objs)
            if SCARF_TAILS:
                MEAS["chusta_konce_odstep_od_plaszcza_kuszy_pasa"] = tail_gap(body, objs)
                print("tails", MEAS["chusta_konce_odstep_od_plaszcza_kuszy_pasa"], MEAS["chusta_konce_kat_od_plecow_st"])
            print("silhouette", sil, "scarf-head gap", gap)
            write_report(args.report or os.path.join(args.out, "%s_pomiary.json" % v), v, tris, rep,
                         dict({"sylwetka_tyl": sil, "chusta_odstep_od_glowy_min": gap}, **MEAS))
        if "glb" in only:
            size = export_glb(body, objs, os.path.join(args.out, "%s_lowca_nocy.glb" % v))
            print("%s: GLB %.0f KB" % (v, size / 1024))
        if paths:
            print(atlas_sheet(args.out, v, paths))
        face = add_face_preview() if only & {"sheet", "close", "player", "roblox"} else []
        if "sheet" in only:
            print(sheet_render(body, args.out, v, args.samples))
        if "close" in only:
            print(close_render(body, args.out, v, max(args.samples, 28)))
        if "player" in only:
            print(player_render(body, args.out, v, args.samples))
        if "roblox" in only and paths:
            print(roblox_render(body, objs, args.out, v, paths, args.samples))
        for ob in face:
            bpy.data.objects.remove(ob, do_unlink=True)


if __name__ == "__main__":
    main()
