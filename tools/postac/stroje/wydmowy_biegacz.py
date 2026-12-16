"""Outfit "Wydmowy Biegacz" (postac.wydmowy_biegacz): the Vaelthorn dune runner, a Hunter (Łowca) class outfit, on
body B v3 (tools/postac/cialo_b.py: chest 1.65, shoulders 1.69, arm axis x 0.955, ankle -1.95, soles at -2.223).
Copied from lowca_nocy.py (R03) and rebuilt for a light, warm desert runner.

Signature (reads from the player camera, which looks from behind and above): a wide wound turban on the block head
(a rigid head accessory: a bulky cap with crossing wound bands, a bronze brooch and a short plume at the front) with
one long loose end hanging down the back on a bone, and layered waist sashes in three colours (indigo, rust, ochre)
knotted at the back-left hip, their long fringed ends hanging behind the thigh on bone "Cape", so they flare back
when running; a rust chest sash across the chest and the back carries the weapon.

Variants (v1):
  v1a  a strung reflex bow (dark horn, lacquered bands, bone tips) slung diagonally on the back along the chest sash,
       a tooled quiver with fletched arrows at the back-right hip, the turban tail on the left
  v1b  three javelins with bronze leaf heads in a bundle diagonally on the back, the turban with two tails (long left,
       short right), the sash knot at the back-right
Both: sun-bleached sand tunic (sleeves, a split skirt with a rust/indigo woven hem band), loose indigo trousers,
a light tan leather vest laced over the chest with bronze eyelets, soft low boots with cream shin wraps cross-
gartered with a rust cord, an archer's bracer on the left forearm (bronze plaque) and a cloth wrist wrap with two
bronze bangles on the right, bronze spiral armbands over both sleeves, a bronze necklace with coin pendants and a
patinated drop, a goatskin waterskin with a bronze stopper, a pouch and a curved dagger tucked into the sashes.

Layers (each its own object, skinned to body B's armature + bone "Cape", so they can become Roblox layers):
  Koszula    linen cuffs
  Spodnie    indigo cotton trousers (seat, legs)
  Kaftan     sand tunic: torso, sleeves with a set-in crown, split skirt
  Kamizelka  light leather vest with lacing and bronze eyelets
  Buty       soft low boots, shin wraps and cross-garter cords
  Pas        chest sash, necklace, pouch, dagger, waterskin
  Szarfy     three waist sashes (wound, layered), their knot and the fringed hanging ends (bone "Cape")
  Karwasze   archer's bracer, wrist wrap, bangles, armbands
  Luk        v1a: reflex bow (rigid UpperTorso) and quiver with arrows (LowerTorso); v1b: javelin bundle
  Zawoj      the turban: NOT layered clothing - a head accessory (weights: Head; the loose end(s) on bone(s)
             TurbanTail[L/R]), see WPISY.md

Texture: one 1024 atlas painted from each island's stud coordinates (wydmowy_biegacz_kit), AO baked in Cycles (base
layers without the outer layers as occluders), a normal map from the same height functions, metalness and roughness
maps. Roblox layered clothing has colour, normal, metalness and roughness only: `roblox` renders with only those.

CLI: /tmp/bpyenv/bin/python -I tools/postac/stroje/wydmowy_biegacz.py --templates DIR --out DIR [--variant v1a|v1b|v2]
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
import wydmowy_biegacz_kit as K  # noqa: E402
from wydmowy_biegacz_kit import X, Y, Z, C, Piece, Sub, island, rigid, smooth  # noqa: E402

PI = math.pi
G = cialo_b.GROUND
D2R = math.radians

# palette: a light, warm desert runner (sand and ochre, rust red, indigo as the contrast, bronze metal) - set apart
# from the Forest Warden (green, moss) and the Night Hunter (dark, face scarf)
LINEN, LINEN_D = "#D6CAB0", "#A69A82"
SAND, SAND_L, SAND_D = "#C7AB7B", "#DCC59A", "#977C55"
INDIGO, INDIGO_L, INDIGO_D = "#34426F", "#4E5E90", "#212A4A"
OCHRE, OCHRE_L, OCHRE_D = "#BC853C", "#D6A45E", "#875A2A"
RUST, RUST_D, RUST_L = "#A2442F", "#783223", "#C0623F"
CREAM = "#E0D2B2"
VEST, VEST2 = "#8C6644", "#A27852"
BOOT, BOOT2 = "#6B4D36", "#7E5C42"
WRAPC = "#CDBE9C"
BRONZE, BRONZE_E = "#B3874C", "#5C4024"
PATINA = "#5E8C7C"
HORN, HORN_L = "#3A2A20", "#5A4434"
BONE = "#D8C9A8"
SOLE3 = "#2E241C"
STEEL, STEEL_D = "#8C9298", "#4A4F56"
SILVER, SILVER_E = BRONZE, BRONZE_E  # the copied painting helpers (rivets, studs) paint bronze
THREAD = "#E6D6B0"

VARIANTS = {
    "v1a": dict(weapon="bow", tails="left", knot="left", plume=True),
    "v1b": dict(weapon="javelins", tails="both", knot="right", plume=False),
}
# v2 (v1a chosen: the bow and the quiver break the outline from the side, the single turban end is the brief's; v1b's
# javelins hide behind the head from the player camera): a taller domed turban crown gathered in radial folds (v1
# read as a flat coiled pie), the two crossing bands much steeper (a clear X over the brow), the bands' folds along
# their length (v1's diagonal creases read as rope), the sash ends flaring further out past the hips, a lacquered
# rust-red bow with ochre bands and cream sinew (v1's dark horn vanished on the vest), thicker limbs
VARIANTS["v2"] = dict(VARIANTS["v1a"], v2=True)
# v3 (critic 4.0 on v2: silhouette 3): a wider, lower turban (cap ~2.0 wide, top ~3.4) wound with four spiral strands
# crossing over the crown at different angles instead of the quilted dome, no light cream band at the bottom (a dark
# ochre roll hugging the head), irregular cloth folds; the loose end 2.2 long in three bent segments leaning ~20 deg
# towards the left shoulder; the bow tilted so its upper tip stands above the right shoulder; darker sleeves with a
# kilim band at the shoulder, a pleated, frayed back skirt panel, uneven dune waves on the vest's back, duller
# trousers; Koszula merged into Kaftan and Karwasze into Pas (7 layers)
VARIANTS["v3"] = dict(VARIANTS["v2"], v3=True)
V2 = False  # set per build
W3 = False  # v3 changes (set per build)
V3 = True  # the copied helpers' v3 paths (dark-edged metal, wider boot sole) are on for every variant



# ---------------------------------------------------------------------------------------------------------------
# weights

def torso_w(p):
    up = smooth(0.30, 0.60, p.z)
    return {"UpperTorso": up, "LowerTorso": 1 - up}


def skirt_w(side):
    def f(p):
        k = smooth(0.14, -0.36, p.z)  # the skirt's top under the waist sashes stays with the hips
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
        kt = 0.8 * smooth(AX - 0.08, AX - 0.22, p.x) * smooth(0.98, 1.12, p.z) * smooth(1.40, 1.28, p.z)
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


# ---------------------------------------------------------------------------------------------------------------
# islands


def islands(variant):
    cfg = VARIANTS[variant]
    I = {}
    I["torso"] = island("torso", "tunic", 0.6, collar=True)
    I["skirt"] = island("skirt", "tunic", 1.0, hem=True)
    I["sleeve"] = island("sleeve", "tunic", 1.0, sleeve=True)
    I["lining"] = island("lining", "lining", 0.3, shared=True)
    I["cuff"] = island("cuff", "linen", 1.1, edges="b", stitch="b", frill=True)
    I["linen_in"] = island("linen_in", "linen", 0.3, shared=True, dark=True)
    I["seat"] = island("seat", "trou", 0.4)
    I["leg"] = island("leg", "trou", 0.8)
    I["boot"] = island("boot", "leather", 0.9, base=BOOT, base2=BOOT2, creases=True, edges="", mud="foot")
    I["shaft"] = island("shaft", "leather", 1.0, base=BOOT, base2=BOOT2, creases=True, edges="t", seam_back=True,
                        rim=True)
    I["shin"] = island("shin", "shinwrap", 1.2)
    I["garter"] = island("garter", "cord", 1.3, shared=True, rust=True)
    I["sole"] = island("sole", "sole", 0.5)
    I["leather_in"] = island("leather_in", "leather", 0.25, shared=True, base="#3E2E22", base2="#4A372A", edges="")
    I["vest"] = island("vest", "vest", 1.3)
    I["lace"] = island("lace", "cord", 1.2, shared=True)
    I["sash_a"] = island("sash_a", "sash", 1.3, color=INDIGO, pat="diamond")
    I["sash_b"] = island("sash_b", "sash", 1.3, color=RUST, pat="zigzag")
    I["sash_c"] = island("sash_c", "sash", 1.3, color=OCHRE, pat="pin")
    I["end_a"] = island("end_a", "sash", 1.4, color=INDIGO, pat="diamond", end=True)
    I["end_b"] = island("end_b", "sash", 1.4, color=RUST, pat="zigzag", end=True)
    I["end_c"] = island("end_c", "sash", 1.4, color=OCHRE, pat="pin", end=True)
    I["knot"] = island("knot", "sash", 1.3, color=RUST, pat="none", knot=True)
    I["chest"] = island("chest", "sash", 1.4, color=RUST_D, pat="kilim")
    I["sash_in"] = island("sash_in", "sash_in", 0.4, shared=True)
    I["fringe"] = island("fringe", "cord", 1.2, shared=True, cream=True)
    I["strap"] = island("strap", "leather", 1.1, shared=True, base="#5E4430", base2="#6C503A", edges="lr", stitch="lr",
                        rim=True)
    I["pouch"] = island("pouch", "leather", 1.3, base="#7A5A3E", base2="#8A6A4A", edges="", seam_back=True,
                        shared=True)
    I["flap"] = island("flap", "leather", 1.4, base="#5A4230", base2="#684D38", edges="lrt", stitch="lrt",
                       shared=True, rivets="lrt", rim=True, tool=True)
    I["sheath"] = island("sheath", "leather", 1.4, base="#4A3526", base2="#5A4230", edges="", tool=True, shared=True)
    I["grip"] = island("grip", "grip", 1.4, shared=True)
    I["silver"] = island("silver", "bronze", 1.4, shared=True)  # the copied helpers' "silver" island is bronze here
    I["bronze"] = I["silver"]
    I["copper"] = island("copper", "copper", 1.2, shared=True)
    I["steel_s"] = island("steel_s", "steel", 1.0, shared=True)
    I["stone"] = island("stone", "stone", 1.4, shared=True)
    I["coin"] = island("coin", "coin", 1.6, shared=True)
    I["bracer"] = island("bracer", "leather", 1.4, base="#6E4E34", base2="#7E5C40", edges="tb", stitch="tb",
                         rivets="tb", rim=True, tool=True)
    I["wristwrap"] = island("wristwrap", "shinwrap", 1.2, wrist=True)
    I["skin"] = island("skin", "goatskin", 1.4)
    I["turban"] = island("turban", "turban", 1.2)
    I["tband_a"] = island("tband_a", "tband", 1.5, color=OCHRE_L)
    I["tband_b"] = island("tband_b", "tband", 1.5, color=RUST)
    if cfg.get("v3"):
        # v3: the bottom roll dark ochre with a rust pinstripe (v2's light cream band read as a gap under the turban)
        I["tband_c"] = island("tband_c", "tband", 1.3, color=OCHRE_D, stripe=RUST_D, roll=True)
        I["tband_e"] = island("tband_e", "tband", 1.5, color="#9A6A32", stripe=INDIGO)
    else:
        I["tband_c"] = island("tband_c", "tband", 1.5, color=CREAM, stripe=INDIGO)
    I["tband_d"] = island("tband_d", "tband", 1.5, color=OCHRE)
    I["ttail"] = island("ttail", "tband", 1.6, color=OCHRE, tail=True, stripe=INDIGO)
    I["turban_in"] = island("turban_in", "sash_in", 0.4, shared=True)
    I["feather"] = island("feather", "feather", 1.4, shared=True)
    if cfg["weapon"] == "bow":
        I["horn"] = island("horn", "horn", 1.5)
        I["bone"] = island("bone", "bonec", 1.2, shared=True)
        I["cord"] = island("cord", "cord", 1.2, shared=True)
        I["quiver"] = island("quiver", "leather", 1.4, base="#7A5236", base2="#8C6242", edges="", tool=True,
                             seam_back=True, quiver=True)
        I["shaftw"] = island("shaftw", "wood", 1.0, shared=True, cane=True)
        I["fletch"] = island("fletch", "feather", 1.4, shared=True, fletch=True)
    else:
        I["shaftw"] = island("shaftw", "wood", 1.1, cane=False)
        I["cord"] = island("cord", "cord", 1.2, shared=True)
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
    (0.20, 0.682, 0.425, 0.00), (0.40, 0.676, 0.418, 0.00), (0.62, 0.672, 0.418, 0.00),  # cinched under the sashes
    (0.95, 0.765, 0.445, -0.012), (1.26, 0.872, 0.458, -0.02), (1.47, 0.890, 0.440, -0.01),
    (1.625, 0.808, 0.398, 0.00), (1.745, 0.638, 0.342, 0.01), (1.84, 0.468, 0.300, 0.01),
    (1.90, 0.318, 0.270, 0.01), (1.945, 0.300, 0.258, 0.01), (1.93, 0.270, 0.235, 0.01),
]
SKIRT = [(-0.60, 0.905, 0.590), (-0.42, 0.858, 0.560), (-0.22, 0.808, 0.528), (0.0, 0.765, 0.500),
         (0.18, 0.730, 0.474), (0.30, 0.708, 0.458)]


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
    I["torso"].params["L"] = us[-1]
    return s


def build_skirt_left(I):
    s = Sub()
    g = 0.03
    n = 21 if W3 else 15
    rows = []
    for k, (z, a, b) in enumerate(SKIRT):
        amp = 0.02 * (1 - k / (len(SKIRT) - 1))
        if W3:
            # v3: the back panel hangs in uneven folds, deeper towards the hem
            bk = 0.034 * (1 - k / (len(SKIRT) - 1)) ** 1.3

            def mod(t, amp=amp, bk=bk):
                return (1 + amp * math.sin(6 * t + 0.6) + bk * smooth(0.25, 0.65, t) *
                        math.sin(9 * t + 0.5 + 0.6 * math.sin(4 * t)) * (0.7 + 0.3 * math.sin(3 * t + 1.1)))
        else:
            def mod(t, amp=amp):
                return 1 + amp * math.sin(6 * t + 0.6)
        rows.append(K.ring(Vector((0, 0, z)), X, Y, a, b, EXP, n, t0=-PI / 2 + g, t1=PI / 2 - g, mod=mod))
    io, us, vs, _ = K.shell(s, rows, 0.03, I["skirt"], I["lining"], lambda p: Vector((p.x, p.y, 0)).normalized())
    I["skirt"].params["L"] = us[-1]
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
    I["sleeve"].params["vz"] = ([0.25] + [q[0] for q in prof] + [SH.z + 0.22 * math.sin(PI / 2 * k / 4)
                                                                 for k in range(1, 4)], list(vs[:len(prof) + 4]))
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
    prof = [(-0.14, 0.53, 0.35), (0.06, 0.690, 0.412), (0.27, 0.662, 0.398), (0.48, 0.640, 0.390)]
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
# soft low boots, shin wraps and cross-garters (Buty)

WRAP_Z0, WRAP_Z1 = ANK.z + 0.10, ANK.z + 0.86
WRAP_PITCH = 0.088  # the wrapped strips climb this much per turn


def wrap_r(z):
    a = ANK.z
    prof = [(WRAP_Z0, 0.318), (a + 0.22, 0.316), (a + 0.36, 0.322), (a + 0.52, 0.332), (a + 0.70, 0.344),
            (WRAP_Z1, 0.350)]
    return float(np.interp(z, [q[0] for q in prof], [q[1] for q in prof]))


def build_boot_left(I):
    """A soft low boot (the body's foot sections a little bigger, a short shaft to over the ankle), cream linen strips
    wound up the shin to under the knee (a spiral ridge in the mesh, the strips' edges painted), crossed by two rust
    garter cords tied at the top outside with two hanging ends."""
    a = ANK
    cx = a.x + 0.01
    foot = Sub()
    rings = []
    for y, zb, zs, zt, w in cialo_b.BOOT_SECTIONS:
        db, dw = 0.02, 0.032 + (0.016 if y > 0.1 else 0.0)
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
    relabel(foot, 0, I["sole"], I["sole"], lambda u, v: False)
    shaft = Sub()
    sc = Vector((a.x, a.y + 0.02, 0))
    prof = [(G + 0.20, 0.250, 0.266), (a.z + 0.05, 0.280, 0.290), (a.z + 0.18, 0.300, 0.306)]
    rows = [K.ring(Vector((sc.x, sc.y, z)), X, Y, hx, hy, 2.1, 12,
                   mod=lambda t, z=z: 1 + 0.014 * math.sin(4 * t + z * 9)) for z, hx, hy in prof]
    shaft.grid(rows, I["shaft"])
    # the shin wraps: a spiral ridge (each strip's upper edge proud of the next)
    wrap = Sub()
    rows = []
    nz = 15
    for j in range(nz):
        z = WRAP_Z0 + (WRAP_Z1 - WRAP_Z0) * j / (nz - 1)
        r = wrap_r(z)

        def mod(t, z=z, j=j):
            ph = (z - WRAP_Z0) / WRAP_PITCH + t / (2 * PI)
            edge = 0.010 * math.sin(2 * PI * ph) + (0.012 if j in (0, nz - 1) else 0.0)
            return 1 + edge / 0.33
        rows.append(K.ring(Vector((sc.x, sc.y, z)), X, Y, r, r + 0.008, 2.1, 12, mod=mod))
    K.shell(wrap, rows, 0.016, I["shin"], I["leather_in"], lambda p: Vector((p.x - sc.x, p.y - sc.y, 0)).normalized(),
            closed=True, inner=False)
    # two garter cords crossing in an X up the shin (1.25 turns each, opposite ways), knotted at the top outside
    gar = Sub()
    for e in (1, -1):
        pts = []
        for k in range(14):
            f = k / 13
            z = WRAP_Z0 + 0.05 + (WRAP_Z1 - WRAP_Z0 - 0.10) * f
            t = -0.15 + e * 2 * PI * 1.25 * f
            r = wrap_r(z) + 0.034
            x, y = K.se(t, r, r + 0.008, 2.1)
            pts.append(Vector((sc.x + x, sc.y + y, z)))
        K.tube(gar, pts, 0.014, I["garter"], count=3, caps=False)
    kn = Vector((sc.x + wrap_r(WRAP_Z1) + 0.04, sc.y - 0.03, WRAP_Z1 - 0.06))
    K.blob(gar, kn, (0.03, 0.035, 0.03), I["garter"], nu=6, nv=3)
    for dz, dy in ((-0.17, -0.03), (-0.13, 0.04)):
        K.tube(gar, [kn, kn + Vector((0.02, dy * 0.5, dz * 0.5)), kn + Vector((0.015, dy, dz))], [0.011, 0.010, 0.008],
               I["garter"], count=3, caps=False)
    return shaft, wrap, foot, gar


# ---------------------------------------------------------------------------------------------------------------
# light leather vest (Kamizelka)

JERK_Z = [0.50, 0.62, 0.95, 1.26, 1.47, 1.625, 1.745, 1.835]  # the hem hidden under the sashes
JERK_OFF = 0.042


def jerk_gap(z):
    """Half-angle of the front opening: open over the tunic (the lacing crosses it), a deep V at the neck."""
    return 0.17 + 0.36 * smooth(1.10, 1.835, z)


def jerk_ring(z, n=21):
    a, b, cy = torso_dims(z)
    g = jerk_gap(z)
    k = 1.0 + 0.012 * math.sin(z * 7)
    pts = K.ring(Vector((0, cy, z)), X, Y, a * k, b * k, EXP, n, t0=-PI / 2 + g, t1=3 * PI / 2 - g)
    out = []
    for q in pts:
        d = Vector((q.x, q.y - cy, 0))
        cx = abs(d.x) / max(1e-6, d.length)
        side = cx ** 3 * smooth(0.98, 0.62, z)  # thin at the waist's sides (the arms)
        sh = 0.035 * cx ** 2 * math.exp(-((z - 1.45) / 0.16) ** 2)  # room over the shoulder joint (the sleeve crown)
        out.append(q + d.normalized() * (JERK_OFF - 0.022 * side + sh))
    return out


def vest_w(p):
    """The vest goes with the chest; under the arm and over the shoulder joint it partly follows the upper arm, so the
    sleeve's crown does not poke through the armhole when the arm swings."""
    w = torso_w(p)
    for side, sx in (("Left", 1.0), ("Right", -1.0)):
        k = 0.80 * smooth(0.62, 0.84, p.x * sx) * smooth(1.02, 1.18, p.z) * smooth(1.52, 1.38, p.z)
        if k > 0:
            w = {b: v * (1 - k) for b, v in w.items()}
            w[side + "UpperArm"] = k
    return w


def build_vest(I):
    s = Sub()
    rows = [jerk_ring(z) for z in JERK_Z]
    io, us, vs, ii = K.shell(s, rows, 0.022, I["vest"], I["leather_in"], lambda p: Vector((p.x, p.y, 0)).normalized())
    I["vest"].params["L"] = us[-1]
    I["vest"].params["vs"] = vs
    # cross lacing over the front gap: bronze eyelets on both edges, a cord zig-zagging between them (two runs: X's)
    lace = Sub()
    lz = [0.70, 0.82, 0.94, 1.06, 1.18, 1.30]
    ends = {}
    for z in lz:
        a, b, cy = torso_dims(z)
        g = jerk_gap(z) + 0.05
        for e in (-1, 1):
            t = -PI / 2 + e * g
            x, y = K.se(t, a + JERK_OFF + 0.026, b + JERK_OFF + 0.026, EXP)
            p = Vector((x, y + cy, z))
            ends[(z, e)] = p
            nrm = Vector((x, y, 0)).normalized()
            K.blob(lace, p + nrm * 0.004, (0.022, 0.022, 0.022), I["bronze"], axes=(X, Y, Z), nu=6, nv=2, metal=True)
    for start in (-1, 1):
        pts = []
        for k, z in enumerate(lz):
            e = start if k % 2 == 0 else -start
            p = ends[(z, e)]
            pts.append(p + Vector((p.x, p.y, 0)).normalized() * 0.012)
        K.tube(lace, pts, 0.0105, I["lace"], count=3, caps=False)
    # the tie at the top: a bow knot and two hanging ends
    top = (ends[(lz[-1], -1)] + ends[(lz[-1], 1)]) / 2 + Vector((0, -0.04, 0.0))
    K.blob(lace, top, (0.035, 0.022, 0.025), I["lace"], nu=6, nv=3)
    for dx in (-0.05, 0.05):
        K.tube(lace, [top, top + Vector((dx, 0.0, 0.05)), top + Vector((dx * 1.6, 0.01, 0.10))], 0.010, I["lace"],
               count=3, caps=False)
    return s, lace


# ---------------------------------------------------------------------------------------------------------------
# items on the sashes (Pas): pouch, dagger, waterskin

BELT_A, BELT_B, BELT_Z = 0.84, 0.57, 0.40


WAIST = []  # the waist sashes' BVH: items hang from their outer surface


def belt_point(t, z0=None):
    z0 = BELT_Z if z0 is None else z0
    if WAIST:
        d = Vector((math.cos(t), math.sin(t), 0))
        best = None
        for dz in (-0.05, 0.0, 0.05):
            loc, _ = ray_out(WAIST[0], Vector((0, 0, z0 + dz)), d)
            if loc is not None and (best is None or loc.xy.length > best.xy.length):
                best = loc
        if best is not None:
            return Vector((best.x, best.y, z0)), d
    x, y = K.se(t, BELT_A, BELT_B, EXP)
    z = z0 + 0.025 * (y / BELT_B)
    n = Vector((x / (BELT_A ** 2), y / (BELT_B ** 2), 0)).normalized()
    return Vector((x, y, z)), n


def t_of_dir(dx, dy):
    if WAIST:
        return math.atan2(dy, dx)
    best, bt = 9, 0
    for i in range(720):
        t = 2 * PI * i / 720
        p, _ = belt_point(t)
        d = Vector((p.x, p.y)).normalized()
        e = (d - Vector((dx, dy)).normalized()).length
        if e < best:
            best, bt = e, t
    return bt


def fit_belt(bvh):
    """The hanging items sit on the outermost waist sash: fit the superellipse to it (rays at the belt height)."""
    global BELT_A, BELT_B
    lx, _ = ray_out(bvh, Vector((0, 0, BELT_Z)), X)
    ly, _ = ray_out(bvh, Vector((0, 0, BELT_Z)), -Y)
    BELT_A = (lx.x if lx else 0.84) + 0.004
    BELT_B = (-ly.y if ly else 0.57) + 0.004


def pouch(s, t, w, d, h, I):
    p, n = belt_point(t)
    F = Vector((n.x, n.y, 0)).normalized()
    R = Z.cross(F).normalized()
    top = p + F * 0.10 + Vector((0, 0, 0.02))
    rows = []
    prof = [(-h, 0.62), (-h + 0.045, 0.93), (-h * 0.5, 1.0), (-0.02, 1.0), (0.0, 0.94)]
    for zl, k in prof:
        c = top + F * (d / 2) + Z * zl
        rows.append(K.ring(c, R, F, w / 2 * k, d / 2 * (0.6 + 0.4 * k), 2.8, 6))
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
    tc = top + F * (d + 0.03) - Z * (h * 0.47)
    K.blob(s, tc, (0.026, 0.016, 0.026), I["bronze"], axes=(R, F, Z), nu=8, nv=3, metal=True)
    K.ribbon(s, [p + F * 0.11 + Z * 0.09, p + F * 0.11 - Z * 0.03], [F, F], w * 0.45, 0.012, I["strap"], I["leather_in"])
    # two short fringes of cream cord under the pouch
    bot = top + F * (d / 2) - Z * (h + 0.005)
    for dx in (-0.03, 0.03):
        K.tube(s, [bot + R * dx, bot + R * (dx * 1.3) - Z * 0.07], [0.008, 0.006], I["fringe"], count=3, caps=False)


def dagger(s, bvh, I):
    """A curved desert dagger tucked slantwise into the sashes at the front right: tooled sheath with a bronze throat
    and an upturned bronze chape, a bronze guard, a cord-wrapped grip and a round pommel with a carnelian."""
    c0 = Vector((0.10, 0.0, 0.62))  # the hilt's end on the front (projected on the sash)
    c1 = Vector((-0.17, 0.0, 0.20))  # the tip (projected), down to the right
    path = []
    nrm = []
    for k in range(7):
        f = k / 6
        q = c0.lerp(c1, f) + Vector((0, 0, 0.06 * math.sin(PI * f) + 0.05 * f * f))
        loc, n = ray_out(bvh, Vector((q.x, 0.0, q.z)), -Y)
        n = Vector((n.x, min(n.y, -0.5), 0.0)).normalized()
        path.append(loc + n * (0.09 + 0.03 * f))
        nrm.append(n)
    D = (path[-1] - path[2]).normalized()
    F = (nrm[3] - D * nrm[3].dot(D)).normalized()
    sh = path[2:]
    rad = [(0.030, 0.050), (0.030, 0.050), (0.028, 0.046), (0.024, 0.040), (0.018, 0.030)]
    K.tube(s, sh, rad, I["sheath"], count=6, up=F, n_exp=2.6)
    K.tube(s, [sh[0] - D * 0.01, sh[0] + D * 0.06], (0.036, 0.058), I["bronze"], count=6, up=F, n_exp=2.6, metal=True)
    tip = sh[-1]
    K.tube(s, [tip - D * 0.05, tip + D * 0.02, tip + D * 0.05 + F * 0.03 + Z * 0.04], [(0.022, 0.034), (0.02, 0.028),
           (0.012, 0.012)], I["bronze"], count=5, up=F, metal=True)
    g0 = path[2] - D * 0.02
    Wd = D.cross(F).normalized()
    K.tube(s, [g0 - Wd * 0.075, g0 + Wd * 0.075], 0.017, I["bronze"], count=5, metal=True)
    gp = [g0 - D * 0.01, g0 - D * 0.08, g0 - D * 0.15 + Wd * 0.012]
    K.tube(s, gp, [0.026, 0.028, 0.026], I["grip"], count=6, caps=False)
    pm = g0 - D * 0.185 + Wd * 0.02
    K.blob(s, pm, (0.040, 0.034, 0.040), I["bronze"], axes=(Wd, F, D), nu=7, nv=3, metal=True)
    K.blob(s, pm + F * 0.028, (0.018, 0.012, 0.018), I["stone"], axes=(Wd, F, D), nu=6, nv=3)


def waterskin(s, t, I):
    """A goatskin waterskin hanging from the sash by a cord: a flattened bulging bag (stitched side seam), a leather
    neck bound with cord, a bronze stopper on a little chain."""
    p, n = belt_point(t, BELT_Z - 0.02)
    F = Vector((n.x, n.y, 0)).normalized()
    R = Z.cross(F).normalized()
    top = p + F * 0.19 + Z * 0.03
    rows = []
    prof = [(-0.24, 0.25), (-0.22, 0.70), (-0.165, 1.0), (-0.09, 0.95), (-0.03, 0.62), (0.0, 0.34)]
    for zl, k in prof:
        c = top + Z * zl + F * (0.012 * k)
        rows.append(K.ring(c, R, F, 0.135 * k, 0.085 * k + 0.01, 2.3, 8,
                           mod=lambda t, zl=zl: 1 + 0.05 * math.sin(3 * t + zl * 20)))
    idx, us, vs = s.grid(rows, I["skin"])
    s.cap(idx[0], us, vs[0], top + Z * (prof[0][0] - 0.015), I["skin"], flip=True)
    neck = [top + Z * 0.0, top + Z * 0.06 + R * 0.01, top + Z * 0.10 + R * 0.015]
    K.tube(s, neck, [0.038, 0.032, 0.033], I["sheath"], count=6, caps=False)
    K.tube(s, [top + Z * 0.035, top + Z * 0.06], 0.040, I["cord"] if "cord" in I else I["lace"], count=6, caps=False)
    st = top + Z * 0.10 + R * 0.015
    K.tube(s, [st - Z * 0.01, st + Z * 0.035], [0.036, 0.030], I["bronze"], count=6, metal=True)
    K.blob(s, st + Z * 0.05, (0.022, 0.022, 0.018), I["bronze"], nu=6, nv=3, metal=True)
    # the carrying cord from the neck up to the sash (two runs) and a loop
    a0 = top + Z * 0.05
    for e in (-1, 1):
        K.tube(s, [a0 + R * 0.03 * e, p + F * 0.05 + R * 0.06 * e + Z * 0.04], 0.010, I["lace"], count=3, caps=False)


# ---------------------------------------------------------------------------------------------------------------
# bracers, wrist wrap, bangles, armbands (Karwasze)


def build_bracer_left(I):
    """The archer's bracer on the left forearm: a long tooled leather shell, open on the inner side (towards the hip:
    the arm hangs close to the sashes there), laced across the opening; a bronze plaque on the outside, two straps with
    bronze buckles."""
    s = Sub()
    T0, T1 = -0.70 * PI, 0.70 * PI  # t = 0 is the outside (+x), the opening faces the body
    prof = [(0.25, 0.214), (0.29, 0.216), (0.40, 0.228), (0.51, 0.242), (0.60, 0.254)]
    rows = [K.ring(Vector((AX, 0, z)), X, Y, r, r + 0.01, 2.3, 13, t0=T0, t1=T1,
                   mod=lambda t, z=z: 1 + 0.012 * math.sin(5 * t + 11 * z)) for z, r in prof]
    K.shell(s, rows, 0.012, I["bracer"], I["leather_in"], lambda p: Vector((p.x - AX, p.y, 0)).normalized(), inner=False)
    for z, r in ((0.35, 0.232), (0.51, 0.252)):
        path, nrm = [], []
        for i in range(9):
            t = T0 + 0.06 + (T1 - T0 - 0.12) * i / 8
            x, y = K.se(t, r + 0.010, r + 0.020, 2.3)
            path.append(Vector((AX + x, y, z)))
            nrm.append(Vector((x, y, 0)).normalized())
        K.ribbon(s, path, nrm, 0.04, 0.010, I["strap"], I["leather_in"], inner=False)
        bc = Vector((AX + 0.05, -(r + 0.04), z))
        buckle(s, bc, -Y, Z, 0.06, 0.055, I, r=0.0085, isl="bronze")
    pc = Vector((AX + 0.246, 0.0, 0.43))
    K.disc(s, pc, X, Z, 0.080, 0.016, I["coin"], I["bronze"], count=10, rows=2, metal=True, dome=0.012)
    return s


def build_wristwrap_left(I):
    """(Mirrored to the right forearm.) Cream linen wound round the wrist and two open (penannular) bronze bangles with
    knobbed ends over it; the inner side towards the hip is left free."""
    s = Sub()
    T0, T1 = -0.78 * PI, 0.78 * PI
    rows = []
    for j in range(5):
        z = 0.26 + 0.045 * j
        r = sleeve_r(z) + 0.022 + 0.004 * j

        def mod(t, z=z, j=j):
            ph = (z - 0.26) / 0.06 + t / (2 * PI)
            return 1 + (0.012 * math.sin(2 * PI * ph) + (0.014 if j in (0, 4) else 0.0)) / 0.22
        rows.append(K.ring(Vector((AX, 0, z)), X, Y, r, r + 0.008, 2.2, 11, t0=T0, t1=T1, mod=mod))
    K.shell(s, rows, 0.016, I["wristwrap"], I["leather_in"], lambda p: Vector((p.x - AX, p.y, 0)).normalized(),
            inner=False)
    for z in (0.31, 0.37):
        r = sleeve_r(z) + 0.050
        pts = [Vector((AX, 0, z)) + X * (r * math.cos(t)) + Y * ((r + 0.008) * math.sin(t))
               for t in (T0 + (T1 - T0) * i / 8 for i in range(9))]
        K.tube(s, pts, 0.013, I["bronze"], count=3, up=Z, metal=True, caps=False)
        for q in (pts[0], pts[-1]):
            K.blob(s, q, (0.02, 0.02, 0.02), I["bronze"], nu=5, nv=2, metal=True)
    return s


def build_armband_left(I):
    """A bronze armband over the sleeve above the elbow: an open (penannular) band round the outside of the arm with a
    raised rib and coiled ends (the arm's inner side lies against the vest)."""
    s = Sub()
    z = 1.00
    r = sleeve_r(z) + 0.030
    T0, T1 = -0.62 * PI, 0.62 * PI
    path, nrm = [], []
    for i in range(10):
        t = T0 + (T1 - T0) * i / 9
        x, y = K.se(t, r, r + 0.006, 2.2)
        path.append(Vector((AX + x, y, z + 0.010 * math.sin(t))))
        nrm.append(Vector((x, y, 0)).normalized())
    K.ribbon(s, path, nrm, 0.075, 0.014, I["bronze"], I["bronze"], inner=False, metal=True)
    for q, nn in ((path[0], nrm[0]), (path[-1], nrm[-1])):
        K.blob(s, q + nn * 0.01, (0.032, 0.032, 0.032), I["bronze"], nu=6, nv=3, metal=True)
    K.tube(s, [p + n * 0.012 for p, n in zip(path, nrm)], 0.010, I["bronze"], count=3, metal=True, caps=False)
    return s


# ---------------------------------------------------------------------------------------------------------------
# hull, chest sash, waist sashes, necklace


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


MEAS = {}


def build_chest_sash(I, bvh, hip_front, hip_back, width=0.20):
    """A rust woven sash from the left hip in front up across the chest, over the right shoulder and down the back to
    the left hip behind (rays from far outside in, so it lies on the outermost surface of `bvh`). Returns the sub,
    the back path (shoulder -> hip) and its normals."""
    s = Sub()
    A = Vector((-0.58, 0.0, 1.84))

    def side_path(Bp, sgn):
        path, nrm = [], []
        nk = 24
        for k in range(nk):
            f = k / (nk - 1)
            q = A + (Bp - A) * f
            d = Vector((0.0, sgn, 0.25 * (1 - f)))
            loc, n = ray_out(bvh, Vector((q.x, 0.0, q.z)), d)
            if loc is None:
                continue
            dirv = (Bp - A).normalized()
            perp = Vector((-dirv.z, 0.0, dirv.x))
            lift = 0.0
            hw = width / 2 + 0.01
            for e in (-1, -0.66, -0.33, 0.0, 0.33, 0.66, 1):
                qe = q + perp * (hw * e)
                le, _ = ray_out(bvh, Vector((qe.x, 0.0, qe.z)), d)
                if le is not None:
                    lift = max(lift, (le - (loc + perp * (hw * e))).dot(n))
            path.append(loc + n * ((0.075 if sgn < 0 else 0.05) + lift))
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
            top.append((loc + n * 0.05, n))
    path = list(reversed(fp)) + [p for p, _ in top] + bp
    nrm = list(reversed(fn)) + [n for _, n in top] + bn
    # a cloth sash: three points across (the middle a little proud), soft folds along it
    T, N, B = K.frames(path, nrm)
    rows = []
    for i, p in enumerate(path):
        fold = 0.006 * math.sin(i * 1.7)
        rows.append([p - B[i] * (width / 2), p + N[i] * (0.012 + fold) + B[i] * (0.01 * math.sin(i * 0.9)),
                     p + B[i] * (width / 2)])
    K.shell(s, rows, 0.008, I["chest"], I["sash_in"], lambda q: N[0], inner=False)
    return s, bp, bn


def band_rows(bvh, zc, w, nt, bulge=0.018, lift=0.024, wave=0.010):
    """A wound sash band round the waist: for each angle the outermost hull radius over the band's height (so its
    edges never sink into folds), three points across (the middle proud), a soft wave in height and depth."""
    rows = []
    for i in range(nt):
        t = 2 * PI * i / nt + PI / nt
        z = zc(t)
        mg = 0.03 * (1 - abs(math.cos(t)) ** 8)  # room for the height wave (not at the very sides: the arms)
        rmax = max(hull_r1(bvh, t + dp, z + dz) for dp in (-0.12, -0.06, 0.0, 0.06, 0.12)
                   for dz in (-w / 2 - mg, -w / 4, 0.0, w / 4, w / 2 + mg))
        side = abs(math.cos(t)) ** 4  # thin at the sides: the hanging arms pass there
        r = rmax + lift * (1 - 0.5 * side) + 0.006 * (1 - side) * math.sin(9 * t + zc(0.0) * 30)
        zz = z + wave * math.sin(5 * t + 1.3)
        row = []
        for k, (dz, db) in enumerate(((-w / 2, 0.006), (0.0, bulge * (1 - 0.6 * side)), (w / 2, 0.006))):
            rr = r + db
            row.append(Vector((math.cos(t) * rr, math.sin(t) * rr, zz + dz)))
        rows.append(row)
    return rows


def build_waist_sashes(I, under, cfg):
    """Three sashes wound round the waist over the vest and the chest sash's ends, each lying on the ones before:
    a wide indigo one, a narrower rust one tilted up towards the knot, a thin ochre one tilted down; a knot at the back
    hip (v1a left, v1b right) with three fringed ends hanging behind the thigh."""
    s = Sub()
    kdir = 1.0 if cfg["knot"] == "left" else -1.0
    tk = math.atan2(0.80, 0.60 * kdir)  # the knot's angle (back hip)
    # at the sides the bands lie side by side (thin there: the arms hang close), at the front and the back the rust one
    # dips over the indigo one and the ochre one rises under it
    bands = (("sash_a", lambda t: 0.385 + 0.012 * math.cos(t - tk), 0.22, 0.020),
             ("sash_b", lambda t: 0.592 - 0.065 * math.sin(t) ** 2 + 0.02 * math.cos(t - tk), 0.15, 0.016),
             ("sash_c", lambda t: 0.245 + 0.035 * math.sin(t) ** 2 - 0.015 * math.cos(t - tk), 0.08, 0.012))
    subs = list(under)
    made = []
    for name, zc, w, bulge in bands:
        bs = Sub()
        rows = band_rows(bvh_of(*subs), zc, w, 26, bulge=bulge)
        K.shell(bs, rows, 0.005, I[name], I["sash_in"], lambda q: Vector((q.x, q.y, 0)).normalized(), closed=False,
                closed_v=True, inner=False)
        subs.append(bs)
        made.append(bs)
        s.extend(bs)
    hull = bvh_of(*subs)
    # the knot
    zk = 0.44
    rk = hull_r1(hull, tk, zk)
    nk = Vector((math.cos(tk), math.sin(tk), 0))
    kn = nk * (rk + 0.05) + Z * zk
    sd = Z.cross(nk).normalized()
    K.blob(s, kn, (0.13, 0.09, 0.11), I["knot"], axes=(sd, nk, Z), nu=8, nv=4,
           bump=lambda th, ph: 1 + 0.12 * math.sin(3 * th + 0.7))
    for e in (-1, 1):
        lp = [kn + sd * (0.05 * e) + Z * 0.04, kn + sd * (0.16 * e) + nk * 0.03 + Z * 0.10,
              kn + sd * (0.21 * e) + nk * 0.04 + Z * 0.01, kn + sd * (0.13 * e) + nk * 0.03 - Z * 0.06,
              kn + sd * (0.04 * e) - Z * 0.03]
        K.tube(s, lp, (0.045, 0.028), I["knot"], count=5, up=nk, caps=False)
    # the hanging ends: (island, length, width, offset along the hip, wave phase)
    ends = Sub()
    for isl, ln, w0, off, ph in (("end_b", 0.88, 0.23, -0.08, 0.0), ("end_a", 0.76, 0.25, 0.08, 1.4),
                                 ("end_c", 0.66, 0.17, 0.20, 2.6)):
        rows = []
        nr = 9
        rprev = 0.0
        for k in range(nr):
            f = k / (nr - 1)
            phi = tk + kdir * 0.0 + (off * kdir * (0.6 + 0.6 * f)) / max(rk, 0.5)
            z = zk - 0.02 - ln * f
            rprev = max(hull_r(hull, phi, z) + 0.07, rk + 0.05, rprev)  # below the hem: no closer than above it
            r = rprev + (0.11 if V2 else 0.05) * f * f + 0.012 * math.sin(2 * PI * 1.2 * f + ph)
            c = Vector((math.cos(phi) * r, math.sin(phi) * r, z))
            n = Vector((math.cos(phi), math.sin(phi), 0))
            sdk = Z.cross(n).normalized()
            tw = 0.25 * math.sin(2 * PI * 0.8 * f + ph)
            sdk = (sdk * math.cos(tw) + n * math.sin(tw)).normalized()
            w = w0 * (1 - 0.25 * f) if k < nr - 1 else w0 * 0.55
            curl = 0.02 * (1 - f)
            rows.append([c - sdk * (w / 2) - n * curl, c + n * 0.01, c + sdk * (w / 2) - n * curl])
        rows.reverse()
        K.shell(ends, rows, 0.012, I[isl], I["sash_in"], lambda q: Vector((q.x, q.y, 0)).normalized())
        endp = rows[0][1]
        for dx in (-0.04, -0.013, 0.013, 0.04):
            q = endp + (rows[0][2] - rows[0][0]).normalized() * dx * (w0 / 0.17)
            K.tube(ends, [q, q - Z * 0.09 + Vector((q.x, q.y, 0)).normalized() * 0.01], [0.009, 0.006], I["fringe"],
                   count=3, caps=False)
    MEAS["szarfy"] = {"wezel": [round(c, 3) for c in kn], "konce_najnizej_z": round(zk - 0.02 - 0.88 - 0.09, 3)}
    return s, ends, made


def sash_end_w(p):
    """The hanging ends follow bone "Cape" (the game's Logic/ClothSway pitches it with speed) below the hips."""
    c = smooth(0.30, 0.05, p.z)
    return {"Cape": c, "LowerTorso": 1 - c} if c > 0 else {"LowerTorso": 1.0}


def build_necklace(I, bvh):
    """A bronze chain round the neck on the vest's yoke, dipping to the chest: four bronze coins on short links and a
    patinated bronze drop with a carnelian in the middle."""
    s = Sub()
    pts = []
    nrm = []
    for i in range(24):
        t = 2 * PI * i / 24 + PI / 24
        z = (1.83 - 0.31 * max(0.0, -math.sin(t)) ** 1.6) if V2 else (1.76 - 0.24 * max(0.0, -math.sin(t)) ** 1.6)
        loc, n = ray_out(bvh, Vector((0, 0, z)), Vector((math.cos(t), math.sin(t), 0.0)))
        if loc is None:
            continue
        pts.append(loc + n * (0.028 if V2 else 0.045))
        nrm.append(n)
    K.tube(s, pts, 0.016 if V2 else 0.013, I["bronze"], count=3, closed_path=True, metal=True)
    for dt in (-0.66, -0.20, 0.20, 0.66):
        t = -PI / 2 + dt
        z = 1.76 - 0.24 * max(0.0, -math.sin(t)) ** 1.6 - 0.06
        loc, n = ray_out(bvh, Vector((0, 0, z)), Vector((math.cos(t), math.sin(t), 0.0)))
        if loc is None:
            continue
        c = loc + n * 0.03
        K.disc(s, c, n, Z, 0.055 if V2 else 0.045, 0.012, I["coin"], I["bronze"], count=8, rows=1, metal=True)
    loc, n = ray_out(bvh, Vector((0, 0, 1.40)), -Y)
    c = loc + n * 0.04
    K.tube(s, [c + Z * 0.10, c + Z * 0.06], 0.012, I["bronze"], count=3, metal=True)
    K.blob(s, c, (0.05, 0.03, 0.075), I["copper"], axes=(X, Y, Z), nu=8, nv=4,
           bump=lambda th, ph: 1 - 0.35 * max(0.0, math.sin(ph)))
    K.blob(s, c + n * 0.028 - Z * 0.01, (0.022, 0.012, 0.026), I["stone"], nu=6, nv=3)
    return s


# ---------------------------------------------------------------------------------------------------------------
# the turban (Zawoj): a rigid head accessory

HEAD_C = Vector((0.0, 0.0, 2.54))


def turban_zb(t):
    """The turban's bottom edge round the head (t: angle; the front is -y): over the brows at the front (2.80, the
    face decal's eyes at 2.62 stay free), lower at the back (2.62)."""
    return 2.71 - 0.09 * math.sin(t)


TURBAN_ROWS = [  # (kind, z or dz, a, b, n): rel rows follow the bottom edge, abs rows are level
    ("rel", 0.0, 0.660, 0.664, 5.0), ("rel", 0.08, 0.730, 0.736, 4.2), ("abs", 2.98, 0.800, 0.806, 3.4),
    ("abs", 3.10, 0.818, 0.824, 3.1), ("abs", 3.22, 0.785, 0.790, 2.9), ("abs", 3.33, 0.665, 0.670, 2.7),
    ("abs", 3.41, 0.470, 0.476, 2.5), ("abs", 3.455, 0.230, 0.234, 2.3)]
TURBAN_TOP = 3.475
TURBAN_ROWS_V2 = [
    ("rel", 0.0, 0.660, 0.664, 5.0), ("rel", 0.08, 0.735, 0.740, 4.2), ("abs", 2.98, 0.805, 0.810, 3.4),
    ("abs", 3.10, 0.825, 0.830, 3.0), ("abs", 3.23, 0.790, 0.795, 2.8), ("abs", 3.35, 0.690, 0.695, 2.5),
    ("abs", 3.45, 0.520, 0.525, 2.3), ("abs", 3.52, 0.280, 0.284, 2.1)]
TURBAN_TOP_V2 = 3.55


TURBAN_ROWS_V3 = [  # v3: wider (the strands add ~0.08 a side: ~2.0 in all) and lower (strands' top ~3.4)
    ("rel", 0.0, 0.652, 0.656, 5.0), ("rel", 0.07, 0.775, 0.779, 4.0), ("abs", 2.89, 0.885, 0.889, 3.0),
    ("abs", 2.98, 0.930, 0.934, 2.7), ("abs", 3.08, 0.915, 0.919, 2.5), ("abs", 3.17, 0.830, 0.833, 2.4),
    ("abs", 3.24, 0.640, 0.642, 2.2), ("abs", 3.285, 0.340, 0.341, 2.1)]
TURBAN_TOP_V3 = 3.30


def trows():
    return TURBAN_ROWS_V3 if W3 else TURBAN_ROWS_V2 if V2 else TURBAN_ROWS


def turban_top():
    return TURBAN_TOP_V3 if W3 else TURBAN_TOP_V2 if V2 else TURBAN_TOP


def turban_row_z(kind, z, t):
    return turban_zb(t) + z if kind == "rel" else max(z, turban_zb(t) + 0.16)


def se_r(t, a, b, n):
    c, s_ = abs(math.cos(t)), abs(math.sin(t))
    return 1.0 / ((c / a) ** n + (s_ / b) ** n) ** (1.0 / n)


def turban_r(t, z):
    zs = [turban_row_z(k, zz, t) for k, zz, _, _, _ in trows()]
    rs = [se_r(t, a, b, n) for _, _, a, b, n in trows()]
    return float(np.interp(z, zs, rs))


def turban_band(s, isl, zc, w, lift, nt=18, bulge=0.035):
    rows = []
    for i in range(nt):
        t = 2 * PI * i / nt + PI / nt
        z = zc(t)
        row = []
        for dz, db in ((-w / 2, 0.006), (0.0, bulge), (w / 2, 0.006)):
            r = max(turban_r(t, z + dz), turban_r(t, z)) + lift(t) + db
            row.append(Vector((math.cos(t) * r, math.sin(t) * r, z + dz)))
        rows.append(row)
    K.shell(s, rows, 0.02, isl, isl, lambda q: Vector((q.x, q.y, 0)).normalized(), closed=False, closed_v=True,
            inner=False)
    return rows


def turban_tail(s, p0, d, ln, w0, phase, I, n=9, isl="ttail"):
    """A loose end of the turban cloth: a ribbon from under the wound bands along d, its broad side facing back,
    waving a little and bowing away from the back, tapering to a cut end with a short fringe."""
    up = Y if abs(d.dot(Y)) < 0.95 else X
    side = d.cross(up).normalized()
    nrm0 = side.cross(d).normalized()
    if nrm0.y < 0:
        nrm0 = -nrm0
    rows = []
    for k in range(n):
        f = k / (n - 1)
        c = p0 + d * (ln * f) + nrm0 * (0.05 * math.sin(2 * PI * (1.3 * f) + phase) * f + 0.08 * f * f)
        tw = 0.22 * math.sin(2 * PI * 0.9 * f + phase)
        sd = (side * math.cos(tw) + nrm0 * math.sin(tw)).normalized()
        nn = sd.cross(d).normalized()
        w = w0 * (1 - 0.30 * f) if k < n - 1 else w0 * 0.45
        curl = 0.025 * (1 - f)
        rows.append([c - sd * (w / 2) - nn * curl, c + nn * 0.01, c + sd * (w / 2) - nn * curl])
    K.shell(s, rows, 0.014, I[isl], I["turban_in"], lambda q: nrm0)
    end = rows[-1][1]
    for dx in (-0.06, -0.02, 0.02, 0.06):
        sd = side * dx
        K.tube(s, [end + sd, end + sd + d * 0.08 - Z * 0.02], [0.010, 0.006], I["fringe"], count=3, caps=False)
    return end


def build_turban(I, cfg):
    """A wide wound turban: a bulky cap over the head from the brows (2.80 at the front, 2.62 at the back) to a
    flattened crown (3.43), four wound bands over it (an ochre and a rust one crossing over the forehead and at the
    back, a cream band with indigo stripes rolled along the bottom edge, an ochre one round the crown), a bronze brooch
    with a carnelian where the bands cross at the front (v1a: a short indigo plume behind it), one long loose end down
    the back (v1b: a long and a short one)."""
    s = Sub()
    rows = []
    nt = 20
    for kind, z, a, b, n in trows():
        row = []
        for i in range(nt):
            t = 2 * PI * i / nt + PI / nt
            r = se_r(t, a, b, n) * (1 + 0.010 * math.sin(5 * t + z * 13))
            row.append(Vector((math.cos(t) * r, math.sin(t) * r, turban_row_z(kind, z, t))))
        rows.append(row)
    io, us, vs, ii = K.shell(s, rows, 0.02, I["turban"], I["turban_in"], lambda p: Vector((p.x, p.y, 0.3)).normalized(),
                             closed=True, inner=False)
    s.cap(io[-1], us, vs[-1], Vector((0, 0, turban_top())), I["turban"])
    I["turban"].params["L"] = us[-1]
    if W3:
        return build_turban_v3(s, I, cfg, rows)

    def fr(t, c):
        return math.exp(-((math.atan2(math.sin(t - c), math.cos(t - c))) / 0.38) ** 2)

    turban_band(s, I["tband_c"], lambda t: turban_zb(t) + 0.06, 0.12, lambda t: 0.012, bulge=0.040)
    turban_band(s, I["tband_d"], lambda t: 3.25 + 0.07 * math.cos(t + 0.8), 0.13, lambda t: 0.012, bulge=0.040)
    tilt = 0.27 if V2 else 0.19
    turban_band(s, I["tband_a"], lambda t: 3.02 + tilt * math.cos(t), 0.18,
                lambda t: 0.022 + 0.050 * fr(t, PI / 2) + 0.02 * (1 - abs(math.sin(t))), bulge=0.055)
    turban_band(s, I["tband_b"], lambda t: 3.04 - tilt * math.cos(t), 0.16,
                lambda t: 0.022 + 0.060 * fr(t, -PI / 2) + 0.02 * (1 - abs(math.sin(t))), bulge=0.055)
    # the brooch where the bands cross over the forehead
    zf = 3.04
    rf = turban_r(-PI / 2, zf) + 0.022 + 0.060 + 0.055 + 0.03
    bc = Vector((0.0, -rf, zf))
    nb = Vector((0, -1, 0.18)).normalized()
    K.disc(s, bc, nb, Z, 0.088, 0.02, I["coin"], I["bronze"], count=10, rows=2, metal=True, dome=0.014)
    K.blob(s, bc + nb * 0.03, (0.036, 0.026, 0.04), I["stone"], axes=(X, nb, Z), nu=8, nv=4)
    for k in range(6):
        a = 2 * PI * k / 6 + PI / 6
        K.blob(s, bc + nb * 0.018 + X * (0.062 * math.cos(a)) + Z * (0.062 * math.sin(a)), (0.012, 0.012, 0.012),
               I["bronze"], nu=4, nv=2, metal=True)
    if cfg.get("plume"):
        base = bc + nb * 0.005 + Z * 0.05 + Y * 0.04
        pp, pw = [], []
        for k in range(7):
            f = k / 6
            pp.append(base + Z * (0.42 * f) + Y * (0.16 * f * f) + X * (0.06 * f))
            pw.append(0.022 + 0.085 * math.sin(PI * min(1.0, f * 1.05)) ** 0.7)
        K.ribbon(s, pp, [Vector((0, -1, 0.1)).normalized()] * len(pp), pw, 0.008, I["feather"], I["feather"])
        K.tube(s, [base - Z * 0.02, base + Z * 0.12], 0.012, I["bronze"], count=4, metal=True)
    # the loose end(s), each hanging from its own bone at the back of the turban
    tails = []
    ends = [("TurbanTailL", Vector((0.26, 0.0, 2.72)), Vector((0.16, 0.10, -1.0)), 1.60, 0.34, 0.0)]
    if cfg["tails"] == "both":
        ends.append(("TurbanTailR", Vector((-0.20, 0.0, 2.70)), Vector((-0.20, 0.12, -1.0)), 0.95, 0.24, 1.7))
    for bone, p0, d, ln, w0, ph in ends:
        t = math.atan2(0.7, p0.x)
        p0 = Vector((p0.x, turban_r(t, p0.z) * math.sin(t) + 0.04, p0.z))
        ts = Sub()
        d = d.normalized()
        end = turban_tail(ts, p0, d, ln, w0, ph, I)
        tails.append((ts, p0, d, ln, bone))
        ch = end - p0
        a0 = math.degrees(math.atan2(ch.y, -ch.z))
        sw = {k: tail_swing(bone, k) for k in TAIL_SWING}
        MEAS.setdefault("zawoj_konce_kat_od_plecow_st", {})[bone] = {
            "spoczynek": round(a0, 1), "chod": round(a0 + sw["walk"], 1), "bieg": round(a0 + sw["run"], 1),
            "w_bok": round(math.degrees(math.atan2(ch.x, -ch.z)), 1)}
    MEAS["zawoj"] = {"dol_przod_z": round(turban_zb(-PI / 2), 3), "dol_tyl_z": round(turban_zb(PI / 2), 3),
                     "gora_z": turban_top(), "oczy_z": 2.62, "szerokosc": round(2 * turban_r(0.0, 3.08) + 0.1, 3),
                     "konce": [round(e[3], 2) for e in ends]}
    return s, tails


TURBAN_C0 = Vector((0.0, 0.0, 2.92))  # v3: the strands' loops are planes through this point, tilted
# (island, azimuth of the tilt axis, tilt deg, lift over the cap, width, phase): four strands wound round the cap, each
# loop crossing the crown at its own angle (a spiral seen from above), stacked by their lift
TURBAN_STRANDS = [("tband_d", 0.35, 40.0, 0.010, 0.34, 0.0), ("tband_b", 2.05, 48.0, 0.028, 0.30, 1.3),
                  ("tband_a", 3.70, 34.0, 0.046, 0.36, 2.4), ("tband_e", 5.05, 54.0, 0.064, 0.28, 3.7)]
TAIL_SEGS_V3 = [(Vector((0.62, 0.14, -1.0)), 0.78), (Vector((0.36, -0.02, -1.0)), 0.80), (Vector((0.04, 0.10, -1.0)), 0.62)]


def strand_path(cap, az, tilt, n=22, zmin=0.075):
    """A strand's centre line round the cap: the cap cut by a plane through TURBAN_C0 tilted by `tilt` about the axis
    at azimuth `az`; where the cut would run below the bottom edge (zb + zmin) it follows the edge instead (tucked
    into the lower turns). Smoothed and cast back on the cap: [(point, outward normal)]."""
    e1 = Vector((math.cos(az), math.sin(az), 0.0))
    h = Vector((-math.sin(az), math.cos(az), 0.0))
    e2 = (h * math.cos(D2R(tilt)) + Z * math.sin(D2R(tilt))).normalized()
    pts = []
    for i in range(n):
        th = 2 * PI * i / n
        d = (e1 * math.cos(th) + e2 * math.sin(th)).normalized()
        loc = cap.ray_cast(TURBAN_C0, d, 3.0)[0]
        t = math.atan2(d.y, d.x)
        zl = turban_zb(t) + zmin
        if loc is None or loc.z < zl:
            r = turban_r(t, zl)
            loc = Vector((r * math.cos(t), r * math.sin(t), zl))
        pts.append(loc)
    for _ in range(2):
        pts = [(pts[i - 1] + pts[i] * 2 + pts[(i + 1) % n]) / 4 for i in range(n)]
    out = []
    for q in pts:
        d = (q - TURBAN_C0).normalized()
        loc, nrm, _, _ = cap.ray_cast(TURBAN_C0, d, 3.0)
        if loc is None:
            loc, nrm = q, d
        t = math.atan2(loc.y, loc.x)
        if loc.z < turban_zb(t) + zmin - 0.01:
            r = turban_r(t, turban_zb(t) + zmin)
            loc = Vector((r * math.cos(t), r * math.sin(t), turban_zb(t) + zmin))
            nrm = Vector((math.cos(t), math.sin(t), 0.25))
        nrm = nrm.normalized()
        if nrm.dot(loc - TURBAN_C0) < 0:
            nrm = -nrm
        out.append((loc, nrm))
    return out


def turban_strand(s, isl, path, lift, w, ph):
    """A wound strand: rows across it (4 points: the edges tucked down, an uneven doubled fold between them that
    drifts along the strand), its width breathing, lying `lift` over the cap; no lining or rims (it lies on the cap)."""
    n = len(path)
    rows = []
    for i, (q, nrm) in enumerate(path):
        tg = (path[(i + 1) % n][0] - path[i - 1][0]).normalized()
        sd = nrm.cross(tg).normalized()
        a = 2 * PI * i / n
        ww = w * (1 + 0.14 * math.sin(2 * a + ph) + 0.06 * math.sin(5 * a + 2 * ph))
        f1 = 0.052 * (1 + 0.35 * math.sin(3 * a + ph))
        f2 = 0.036 * (1 + 0.45 * math.sin(4 * a + 1.7 * ph + 1.0))
        sh = 0.10 * math.sin(2 * a + 0.5 * ph)  # the fold drifts across the strand
        c = q + nrm * lift
        rows.append([c - sd * (ww * 0.5) + nrm * 0.004, c + sd * (ww * (sh - 0.17)) + nrm * f1,
                     c + sd * (ww * (sh + 0.20)) + nrm * f2, c + sd * (ww * 0.5) + nrm * 0.004])
    K.shell(s, rows, 0.016, isl, isl, lambda q: Vector((q.x, q.y, q.z - TURBAN_C0.z)).normalized(), closed=False,
            closed_v=True, inner=False, rims=False)
    return rows


def turban_tail_v3(s, p0, segs, w0, phase, I, n=13, isl="ttail"):
    """v3: the loose end in three bent segments (out towards the left shoulder, down past it, flaring back at the
    end), its broad side facing back, a slight wave and twist, tapering to a cut end with a short fringe."""
    total = sum(ln for _, ln in segs)
    bounds = np.cumsum([0.0] + [ln for _, ln in segs])

    def dir_at(l):
        d = Vector()
        for k, (dk, _) in enumerate(segs):
            lo = bounds[k] - (0.18 if k else 9.0)
            hi = bounds[k + 1] + (0.18 if k < len(segs) - 1 else 9.0)
            wgt = smooth(lo, lo + 0.36, l) * (1 - smooth(hi - 0.36, hi, l)) if 0 < k < len(segs) - 1 else (
                (1 - smooth(hi - 0.36, hi, l)) if k == 0 else smooth(lo, lo + 0.36, l))
            d += dk.normalized() * wgt
        return d.normalized()

    cs = [p0.copy()]
    ds = [dir_at(0.0)]
    steps = 8
    for k in range(1, n):
        q = cs[-1].copy()
        for j in range(steps):
            l = total * ((k - 1) + (j + 0.5) / steps) / (n - 1)
            q = q + dir_at(l) * (total / (n - 1) / steps)
        cs.append(q)
        ds.append(dir_at(total * k / (n - 1)))
    rows = []
    for k in range(n):
        f = k / (n - 1)
        d = ds[k]
        side = d.cross(Y).normalized()
        nrm0 = side.cross(d).normalized()
        if nrm0.y < 0:
            nrm0 = -nrm0
        c = cs[k] + nrm0 * (0.035 * math.sin(2 * PI * 1.6 * f + phase) * f)
        tw = 0.20 * math.sin(2 * PI * 1.1 * f + phase)
        sd = (side * math.cos(tw) + nrm0 * math.sin(tw)).normalized()
        nn = sd.cross(d).normalized()
        if nn.y < 0:
            nn = -nn
        w = w0 * (1 - 0.32 * f) if k < n - 1 else w0 * 0.45
        curl = 0.03 * (1 - 0.6 * f)
        rows.append([c - sd * (w / 2) - nn * curl, c + nn * 0.012, c + sd * (w / 2) - nn * curl])
    K.shell(s, rows, 0.014, I[isl], I["turban_in"], lambda q: Y)
    end = rows[-1][1]
    side = ds[-1].cross(Y).normalized()
    for dx in (-0.065, -0.022, 0.022, 0.065):
        q = end + side * dx
        K.tube(s, [q, q + ds[-1] * 0.09 - Z * 0.02], [0.010, 0.006], I["fringe"], count=3, caps=False)
    return end, cs


def build_turban_v3(s, I, cfg, rows):
    """v3 turban on the wide low cap `s`: four strands spiralling over the crown at different angles (ochre, rust,
    light ochre, dark ochre with indigo pinstripes), a dark ochre roll hugging the head along the bottom edge (no light
    band, no gap), the bronze brooch where the strands lie at the front with a short indigo plume, one long loose end
    in three bent segments down the back, leaning out towards the left shoulder (bone TurbanTailL)."""
    # the cap's outer surface only (the shell's rims would catch the rays from inside)
    m, nt = len(rows), len(rows[0])
    pts = [tuple(q) for r in rows for q in r] + [(0.0, 0.0, turban_top())]
    polys = [(j * nt + i, j * nt + (i + 1) % nt, (j + 1) * nt + (i + 1) % nt, (j + 1) * nt + i)
             for j in range(m - 1) for i in range(nt)]
    polys += [((m - 1) * nt + i, (m - 1) * nt + (i + 1) % nt, m * nt) for i in range(nt)]
    cap = BVHTree.FromPolygons(pts, polys)
    turban_band(s, I["tband_c"], lambda t: turban_zb(t) + 0.045, 0.115, lambda t: 0.004, nt=18, bulge=0.034)
    for isl, az, tilt, lift, w, ph in TURBAN_STRANDS:
        turban_strand(s, I[isl], strand_path(cap, az, tilt), lift, w, ph)
    allb = BVHTree.FromPolygons([tuple(q) for q in s.co], s.faces)
    nb = Vector((0, -1, 0.15)).normalized()
    hit = allb.ray_cast(Vector((0.0, 0.0, 2.99)), nb, 3.0)[0]
    bc = hit + nb * 0.022
    K.disc(s, bc, nb, Z, 0.085, 0.02, I["coin"], I["bronze"], count=10, rows=2, metal=True, dome=0.014)
    K.blob(s, bc + nb * 0.03, (0.036, 0.026, 0.04), I["stone"], axes=(X, nb, Z), nu=8, nv=4)
    for k in range(6):
        a = 2 * PI * k / 6 + PI / 6
        K.blob(s, bc + nb * 0.018 + X * (0.060 * math.cos(a)) + Z * (0.060 * math.sin(a)), (0.012, 0.012, 0.012),
               I["bronze"], nu=4, nv=2, metal=True)
    ztop = max(q.z for q in s.co)
    if cfg.get("plume"):
        base = bc + nb * 0.005 + Z * 0.05 + Y * 0.04
        pp, pw = [], []
        for k in range(6):
            f = k / 5
            pp.append(base + Z * (0.30 * f) + Y * (0.14 * f * f) + X * (0.05 * f))
            pw.append(0.022 + 0.075 * math.sin(PI * min(1.0, f * 1.05)) ** 0.7)
        K.ribbon(s, pp, [Vector((0, -1, 0.1)).normalized()] * len(pp), pw, 0.008, I["feather"], I["feather"])
        K.tube(s, [base - Z * 0.02, base + Z * 0.10], 0.012, I["bronze"], count=4, metal=True)
    # the loose end: from under the bottom roll at the back-left
    t0 = 0.98
    z0 = 2.72
    r0 = turban_r(t0, z0) + 0.03
    p0 = Vector((r0 * math.cos(t0), r0 * math.sin(t0), z0))
    ts = Sub()
    end, cs = turban_tail_v3(ts, p0, TAIL_SEGS_V3, 0.34, 0.6, I)
    ln = sum(l for _, l in TAIL_SEGS_V3)
    ch = end - p0
    d = ch.normalized()
    bone = "TurbanTailL"
    sw = {k: tail_swing(bone, k) for k in TAIL_SWING}
    a0 = math.degrees(math.atan2(ch.y, -ch.z))
    MEAS.setdefault("zawoj_konce_kat_od_plecow_st", {})[bone] = {
        "spoczynek": round(a0, 1), "chod": round(a0 + sw["walk"], 1), "bieg": round(a0 + sw["run"], 1),
        "w_bok": round(math.degrees(math.atan2(ch.x, -ch.z)), 1),
        "segmenty_w_bok": [round(math.degrees(math.atan2(v.x, -v.z)), 1) for v, _ in TAIL_SEGS_V3]}
    zs = [q.z for q in s.co if q.z > 2.5]
    rs = [math.hypot(q.x, q.y) for q in s.co if q.z > 2.5]
    MEAS["zawoj"] = {"dol_przod_z": round(turban_zb(-PI / 2), 3), "dol_tyl_z": round(turban_zb(PI / 2), 3),
                     "gora_z_bez_piora": round(ztop, 3),
                     "gora_z_z_piorem": round(max(zs), 3), "oczy_z": 2.62,
                     "szerokosc_x": round(max(q.x for q in s.co) - min(q.x for q in s.co), 3),
                     "glebokosc_y": round(max(q.y for q in s.co) - min(q.y for q in s.co), 3),
                     "promien_max": round(max(rs), 3), "pasma": len(TURBAN_STRANDS),
                     "koniec_dlugosc": round(ln, 2), "koniec_punkty": [[round(c, 2) for c in q] for q in cs[::4]]}
    return s, [(ts, p0, d, ln, bone)]


# ---------------------------------------------------------------------------------------------------------------
# reflex bow and quiver (v1a), javelins (v1b) (Luk)

def back_y(bvh, x, z):
    loc, _ = ray_out(bvh, Vector((x, 0.0, z)), Y)
    return loc.y if loc else 0.5


def build_bow(I, bvh):
    """A strung reflex bow slung diagonally on the back (lower tip at the left hip, upper tip over the right shoulder):
    the curve lies in the back's plane, so the reflex outline reads from behind; dark horn limbs with lacquered bands
    (painted), a rust cord grip wrap, bone tips (siyahs) curling forward past the nocks, a string from nock to nock."""
    s = Sub()
    B, N = Vector((0.16, 0.0, 0.24)), Vector((-0.66, 0.0, 2.22))
    if W3:
        # v3: tilted further out, so the upper tip stands clear above the right shoulder in the player camera
        B, N = Vector((0.14, 0.0, 0.30)), Vector((-0.92, 0.0, 2.42))
    A = (N - B).normalized()
    L = (N - B).length
    W = Y.cross(A).normalized()
    if W.z < 0:
        W = -W
    brace, nock = 0.21, 0.86

    def o(u):
        au = abs(u)
        if au <= nock:
            return brace * (1 - (au / nock) ** 1.8)
        return -0.15 * ((au - nock) / (1 - nock)) ** 1.4

    pts, rad = [], []
    nk = 21
    for k in range(nk):
        u = 2 * k / (nk - 1) - 1
        q = B + A * (L * (u + 1) / 2) + W * o(u)
        y = max(back_y(bvh, q.x + dx, q.z + dz) for dx in (-0.06, 0.0, 0.06) for dz in (-0.06, 0.0, 0.06))
        pts.append(Vector((q.x, y + 0.095, q.z)))
        au = abs(u)
        r = (0.052 if V2 else 0.044) - 0.022 * smooth(0.05, 0.8, au) + 0.004 * smooth(0.85, 0.95, au)
        rad.append((r * 0.8, r * 1.15))
    K.tube(s, pts, rad, I["horn"], count=5, up=Y, n_exp=2.3)
    I["horn"].params["L"] = L
    for e in (0, -1):
        K.blob(s, pts[e] + (pts[e] - pts[e + (1 if e == 0 else -1)]).normalized() * 0.02, (0.03, 0.03, 0.045),
               I["bone"], nu=6, nv=3)
    # the string between the nocks
    i0 = int(round((1 - nock) / 2 * (nk - 1)))
    K.tube(s, [pts[i0] - W * 0.012, pts[nk - 1 - i0] - W * 0.012], 0.008, I["cord"], count=3, caps=False)
    # the grip wrap
    mid = nk // 2
    K.tube(s, [pts[mid - 1], pts[mid], pts[mid + 1]], [(0.036, 0.048)] * 3, I["cord"], count=6, up=Y, caps=False)
    MEAS["luk"] = {"dlugosc": round(L, 3), "wygiecie": brace, "odstep_od_plecow": 0.085,
                   "gorna_koncowka": [round(c, 3) for c in max(pts, key=lambda q: q.z)]}
    return s


def build_quiver(I, bvh):
    """A tooled leather quiver at the back-right hip, leaning out: bronze rings at the mouth and the foot, a cream cord
    fringe at the foot, five fletched arrows (cane shafts, barred feathers) sticking out of the mouth, a strap up to
    the sashes."""
    s = Sub()
    b0 = Vector((-0.26, 0.0, 0.24))
    t0 = Vector((-0.56, 0.0, 1.06))
    yb = max(back_y(bvh, b0.lerp(t0, f).x + dx, b0.lerp(t0, f).z) for f in np.linspace(0, 1, 21)
             for dx in (-0.1, 0.0, 0.1))
    Bq = Vector((b0.x, yb + 0.14, b0.z))
    Tq = Vector((t0.x, yb + 0.24, t0.z))
    A = (Tq - Bq).normalized()
    L = (Tq - Bq).length
    O = Y
    Wq = A.cross(O).normalized()
    rows = []
    prof = [(0.0, 0.088), (0.05, 0.096), (0.35, 0.100), (0.75, 0.106), (0.97, 0.114), (1.0, 0.116)]
    for f, r in prof:
        rows.append(K.ring(Bq + A * (L * f), Wq, Y, r, r * 0.86, 2.4, 8))
    idx, us, vs = s.grid(rows, I["quiver"])
    s.cap(idx[0], us, vs[0], Bq - A * 0.02, I["quiver"], flip=True)
    I["quiver"].params["L"] = us[-1]
    for f, r in ((0.03, 0.100), (0.985, 0.124)):
        c = Bq + A * (L * f)
        ring = [c + Wq * (r * math.cos(2 * PI * i / 8)) + Y * (r * 0.86 * math.sin(2 * PI * i / 8)) for i in range(8)]
        K.tube(s, ring, 0.013, I["bronze"], count=3, closed_path=True, up=A, metal=True)
    for dx in (-0.04, 0.0, 0.04):
        q = Bq + Wq * dx - A * 0.01
        K.tube(s, [q, q - Z * 0.10 + Wq * dx * 0.3], [0.009, 0.006], I["fringe"], count=3, caps=False)
    mouth = Bq + A * L
    for k, (dw, dy, ln) in enumerate(((-0.05, -0.02, 0.30), (0.0, 0.03, 0.34), (0.05, -0.01, 0.28), (-0.02, 0.05, 0.26),
                                      (0.035, 0.045, 0.31))):
        a0 = mouth + Wq * dw + Y * dy - A * 0.05
        a1 = a0 + (A + Wq * dw * 0.6).normalized() * ln
        K.tube(s, [a0, a1], 0.011, I["shaftw"], count=3, caps=False)
        ax = (a1 - a0).normalized()
        for fside in (Wq, Y):
            fs = (fside - ax * fside.dot(ax)).normalized()
            fp = [a1 - ax * 0.15, a1 - ax * 0.08, a1 - ax * 0.02]
            K.ribbon(s, fp, [fs.cross(ax).normalized()] * 3, [0.03, 0.05, 0.035], 0.004, I["fletch"], I["fletch"])
        K.blob(s, a1 + ax * 0.012, (0.014, 0.014, 0.016), I["bone"], nu=5, nv=2)
    MEAS["kolczan"] = {"dlugosc": round(L, 3), "strzaly": 5}
    return s


def build_javelins(I, bvh):
    """Three javelins in a bundle diagonally on the back (butts at the left hip, heads over the right shoulder):
    cane-wood shafts, bronze leaf heads with a socket, rust tassels under the heads, two cord bindings."""
    s = Sub()
    B, N = Vector((0.30, 0.0, 0.30)), Vector((-0.66, 0.0, 2.40))
    A = (N - B).normalized()
    L = (N - B).length
    W = Y.cross(A).normalized()
    ys = []
    for j in range(41):
        q = B + (N - B) * (j / 40)
        for dx in (-0.10, 0.0, 0.10):
            ys.append(back_y(bvh, q.x + W.x * dx, q.z + W.z * dx))
    y0 = max(ys) + 0.09
    for k, (dw, dy, dl) in enumerate(((-0.055, 0.0, 0.0), (0.0, 0.045, 0.14), (0.055, 0.0, 0.06))):
        b = Vector((B.x, y0 + dy, B.z)) + W * dw - A * 0.05 + A * dl * 0.3
        e = b + A * (L + dl)
        K.tube(s, [b, b.lerp(e, 0.5), e], 0.022, I["shaftw"], count=4, caps=True)
        K.tube(s, [b - A * 0.0, b - A * 0.07], [0.022, 0.008], I["bronze"], count=4, metal=True)
        K.tube(s, [e - A * 0.03, e + A * 0.06], [0.026, 0.022], I["bronze"], count=4, metal=True)
        hp = [e + A * (0.06 + 0.34 * f) for f in (0.0, 0.25, 0.55, 0.85, 1.0)]
        hr = [(0.020, 0.024), (0.016, 0.055), (0.013, 0.062), (0.009, 0.030), (0.003, 0.004)]
        K.tube(s, hp, hr, I["bronze"], count=4, up=Y, metal=True)
        tq = e - A * 0.06
        for t in (-0.02, 0.02):
            K.tube(s, [tq + W * t, tq + W * t * 1.8 - Z * 0.14 + Y * 0.01], [0.012, 0.008], I["fringe"], count=3,
                   caps=False)
    for f in (0.32, 0.70):
        c = Vector((B.x, y0 + 0.02, B.z)) + A * (L * f)
        ring = [c + W * (0.095 * math.cos(2 * PI * i / 8)) + Y * (0.055 * math.sin(2 * PI * i / 8)) for i in range(8)]
        K.tube(s, ring, 0.014, I["cord"], count=3, closed_path=True, up=A)
    MEAS["oszczepy"] = {"dlugosc": round(L + 0.4, 3), "ile": 3}
    return s


# ---------------------------------------------------------------------------------------------------------------
# the outfit

CAPE_HINGE = Vector((0.0, 0.55, 0.66))
CAPE_SWING = {"walk": 18.0, "run": 45.0}  # degrees back (in game: Logic/ClothSway's pitch grows with speed)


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


SCARF_TAILS = []  # (hinge, bone name) of the turban's loose ends
TAIL_SWING = {"walk": 7.0, "run": 29.0}  # degrees back on top of the rest skew


def tail_swing(bone, pose):
    return TAIL_SWING[pose] + (2.0 if bone.endswith("R") and pose == "run" else 0.0)


def tail_w(root, d, ln, bone):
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
    global V2, W3
    cfg = VARIANTS[variant]
    V2 = cfg.get("v2", False)
    W3 = cfg.get("v3", False)
    K.reset_islands()
    MEAS.clear()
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

    p = P["Kamizelka"] = Piece("Kamizelka")
    vest, lace = build_vest(I)
    p.add(vest, vest_w)
    p.add(lace, torso_w)

    p = P["Buty"] = Piece("Buty")
    shaft, wrap, foot, gar = build_boot_left(I)
    both(p, shaft, boot_w("Left"))
    both(p, wrap, rigid("LeftLowerLeg"))
    both(p, gar, rigid("LeftLowerLeg"))
    both(p, foot, rigid("LeftFoot"))

    p = P["Karwasze"] = Piece("Karwasze")
    p.add(build_bracer_left(I), rigid("LeftLowerArm"))
    ww = build_wristwrap_left(I)
    p.add(ww.mirrored(), mirror_w(rigid("LeftLowerArm")))
    both(p, build_armband_left(I), rigid("LeftUpperArm"))

    # the chest sash, over the vest and the lacing
    hip_f = Vector((0.52, -0.40, 0.46))
    hip_b = Vector((0.40, 0.50, 0.40))
    cs, bpath, bnrm = build_chest_sash(I, bvh_of(vest, lace, torso, sl.mirrored(own=False)), hip_f, hip_b)
    p = P["Pas"] = Piece("Pas")
    p.add(cs, torso_w)
    p.add(build_necklace(I, bvh_of(vest, lace, torso, cs)), rigid("UpperTorso"))

    # the waist sashes over the vest, the tunic and the chest sash's ends
    p = P["Szarfy"] = Piece("Szarfy")
    wraps, ends, bands = build_waist_sashes(I, [vest, lace, torso, skirt, skirt.mirrored(own=False), cs], cfg)
    p.add(wraps, torso_w)
    p.add(ends, sash_end_w)
    waist = bvh_of(*bands)
    fit_belt(waist)
    WAIST[:] = [waist]
    items = Sub()
    pouch(items, t_of_dir(0.60, -0.80), 0.19, 0.10, 0.19, I)
    waterskin(items, t_of_dir(-0.52, -0.85), I)
    dagger(items, bvh_of(*bands, vest, torso), I)
    P["Pas"].add(items, torso_w)

    p = P["Luk"] = Piece("Luk")
    backs = bvh_of(vest, lace, torso, cs, wraps, ends, sl, sl.mirrored(own=False))
    if cfg["weapon"] == "bow":
        p.add(build_bow(I, backs), rigid("UpperTorso"))
        p.add(build_quiver(I, backs), rigid("LowerTorso"))
    else:
        p.add(build_javelins(I, backs), rigid("UpperTorso"))

    p = P["Zawoj"] = Piece("Zawoj")
    tb, tails = build_turban(I, cfg)
    p.add(tb, rigid("Head"))
    for ts, root, d, ln, bone in tails:
        p.add(ts, tail_w(root, d, ln, bone))
    SCARF_TAILS[:] = [(root, bone) for _, root, _, _, bone in tails]
    if W3:
        # v3: 7 WrapLayers instead of 9 - the linen cuffs go with the tunic, the bracers and armbands with the chest
        # sash's layer
        for src, dst in (("Koszula", "Kaftan"), ("Karwasze", "Pas")):
            P[dst].sub.extend(P[src].sub)
            P[dst].w.extend(P[src].w)
            del P[src]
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
        mc = K.lerp(C("#9A8A6E"), C("#BCA986"), K.vnoise(U, V, 60, 28))  # sandy dust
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




def st_tunic(U, V, isl):
    """The tunic: sun-bleached sand cotton in a slubby plain weave, lighter on the shoulders, faded streaks; a woven
    strip down the front (rust and indigo diamonds, seen in the vest's gap); the collar an indigo band with a cream
    zig-zag; the sleeves with a seam, elbow creases and an indigo cuff band with rust stitches; the skirt's hem a woven
    indigo band (rust stepped diamonds, ochre zig-zags, a cream line), sandy dust at the hem."""
    p = isl.params
    g = isl.gb
    n = K.fbm(U, V, 5, 4, 131)
    slub = K.fbm(U * 0.3, V * 6.0, 8, 2, 139)
    weave = 0.5 + 0.25 * (np.sin(2 * PI * U / 0.016) + np.sin(2 * PI * V / 0.016))
    col = C(SAND)[None, None, :] * (0.88 + 0.22 * n + 0.05 * weave + 0.06 * (slub - 0.5))[..., None]
    col = K.lerp(col, C(SAND_L), K.sstep(0.55, 0.85, K.fbm(U, V, 3, 3, 132)) * 0.45)
    col = K.lerp(col, C(SAND_D), K.sstep(0.6, 0.85, K.fbm(U, V, 2, 3, 136)) * 0.30)
    hgt = 0.002 * weave
    vt = np.clip((V - g[2]) / max(1e-3, g[3] - g[2]), 0, 1)
    if p.get("collar"):
        L = p.get("L", g[1] - g[0])
        uf = L * (3 * PI / 2 - PI / 16) / (2 * PI)
        du = wrapd(U, uf, L)
        strip = du < 0.07
        sc = C(RUST_D) * (0.85 + 0.25 * n[..., None])
        dv = np.mod(V, 0.10) - 0.05
        dmd = (np.abs(du) / 0.05 + np.abs(dv) / 0.045) < 1.0
        dmd2 = (np.abs(du) / 0.025 + np.abs(dv) / 0.022) < 1.0
        sc = np.where(dmd[..., None], C(INDIGO), sc)
        sc = np.where(dmd2[..., None], C(CREAM), sc)
        edge = np.abs(du - 0.07) < 0.008
        col = np.where(strip[..., None], sc, col)
        col = np.where(edge[..., None], C(OCHRE_D), col)
        hgt = np.where(strip, hgt + 0.006, hgt)
        cv = p["collar_v"]
        band = V > cv - 0.02
        bc = C(INDIGO) * (0.85 + 0.25 * n[..., None])
        zz = np.abs(np.mod(U / 0.05, 1.0) - 0.5) * 2
        zig = np.abs((V - cv) - (0.015 + 0.03 * zz)) < 0.006
        bc = np.where(zig[..., None], C(CREAM), bc)
        col = np.where(band[..., None], bc, col)
        col = col * (0.92 + 0.12 * vt)[..., None]
    if p.get("sleeve"):
        ve = p.get("v_end", g[2] + 0.05)
        L = p.get("L", g[1] - g[0])
        if W3:
            # v3: the sleeves a shade darker and warmer (#B89E74): v2's pale sand read as bare arms from the camera
            col = col * (C("#B39870") / C(SAND))[None, None, :]
            col = K.lerp(col, C("#A88C62"), K.sstep(0.55, 0.8, K.fbm(U * 0.5, V * 2.5, 4, 3, 138)) * 0.35)
        du = wrapd(U, p["seam_u"], L)
        col = np.where((du < 0.007)[..., None], col * 0.6, col)
        st = (np.abs(du - 0.018) < 0.004) & K.dash(V, 0.03)
        col = np.where(st[..., None], C(RUST) * 0.9, col)
        vel = ve + (EL.z - 0.20)
        uf = L * (3 * PI / 2 - PI / 12) / (2 * PI)
        cu = wrapd(U, uf, L)
        for k, dv in enumerate((-0.06, -0.01, 0.045, 0.09)):
            arc = np.abs(V - vel - dv - 1.8 * cu * cu) < 0.007
            arc &= cu < 0.12 - 0.02 * abs(k - 1.5)
            col = np.where(arc[..., None], col * 0.68, col)
            hgt = np.where(arc, hgt - 0.006, hgt)
        ub = L * (PI / 2 - PI / 12) / (2 * PI)
        if V2:
            # v2: a woven strip down the outside of the sleeve (rust ground, indigo and cream diamonds, ochre edges)
            uo = L * 23 / 24
            du2 = wrapd(U, uo, L)
            strip = (du2 < 0.045) & (V > ve + 0.10)
            dv = np.mod(V, 0.09) - 0.045
            sc = C(RUST_D) * (0.85 + 0.25 * n[..., None])
            sc = np.where(((du2 / 0.035 + np.abs(dv) / 0.035) < 1.0)[..., None], C(INDIGO), sc)
            sc = np.where(((du2 / 0.016 + np.abs(dv) / 0.016) < 1.0)[..., None], C(CREAM), sc)
            col = np.where(strip[..., None], sc, col)
            col = np.where(((np.abs(du2 - 0.045) < 0.006) & (V > ve + 0.10))[..., None], C(OCHRE_D), col)
            hgt = np.where(strip, hgt + 0.005, hgt)
        r = np.sqrt((wrapd(U, ub, L) / 0.14) ** 2 + ((V - vel) / 0.12) ** 2)
        col = K.lerp(col, C(SAND_L) * 1.05, K.sstep(1.0, 0.3, r) * 0.35)
        band = V < ve + 0.07
        bc = C(INDIGO) * (0.8 + 0.3 * K.fbm(U, V, 30, 3, 133)[..., None])
        col = col * (0.80 + 0.20 * K.sstep(ve, ve + 0.30, V))[..., None]
        col = np.where(band[..., None], bc, col)
        st = (np.abs(V - (ve + 0.045)) < 0.006) & K.dash(U, 0.03)
        col = np.where(st[..., None], C(RUST_L), col)
        hgt = np.where(band, 0.014, hgt)
        col = col * (0.92 + (0.06 if W3 else 0.14) * K.sstep(0.4, 1.0, vt))[..., None]
        if W3 and "vz" in p:
            # v3: a kilim band round the upper arm above the armband (rust ground, stepped indigo diamonds with cream
            # hearts, ochre zig-zag edges, dark ochre rules), worn lighter on the outside
            zs, vz = p["vz"]
            v0, v1 = float(np.interp(1.105, zs, vz)), float(np.interp(1.275, zs, vz))
            kb = (V > v0) & (V < v1)
            kc = C(RUST_D) * (0.85 + 0.25 * n[..., None])
            cu = np.mod(U, 0.13) - 0.065
            cv = V - (v0 + v1) / 2
            st_ = np.round(np.abs(cu) / 0.018) + np.round(np.abs(cv) / 0.018)
            kc = np.where((st_ <= 3)[..., None], C(INDIGO), kc)
            kc = np.where((st_ <= 1)[..., None], C(CREAM), kc)
            zz = np.abs(np.mod(U / 0.04, 1.0) - 0.5) * 2
            for e, sg in ((v0, 1), (v1, -1)):
                zig = np.abs((V - e) * sg - (0.012 + 0.014 * zz)) < 0.005
                kc = np.where(zig[..., None], C(OCHRE_L), kc)
                kc = np.where((np.abs((V - e) * sg) < 0.006)[..., None], C(OCHRE_D) * 0.8, kc)
            uo = L * 23 / 24
            kc = K.lerp(kc, C(SAND_L), K.sstep(0.6, 0.85, K.fbm(U, V, 14, 3, 139)) * 0.35 *
                        K.sstep(0.25, 0.0, wrapd(U, uo, L)))
            col = np.where(kb[..., None], kc, col)
            hgt = np.where(kb, hgt + 0.008, hgt)
    if p.get("hem"):
        d = edist(U, V, isl, "blr")
        vb = V - g[2]
        HB = 0.17
        dust = K.sstep(0.5, 0.75, K.fbm(U, V, 9, 4, 137) + 0.4 * K.sstep(0.35, 0.0, vb)) * K.sstep(0.45, 0.05, vb)
        col = K.lerp(col, C("#D9C8A2") * (0.9 + 0.2 * n[..., None]), dust * 0.45)
        band = (vb < HB) | (d < 0.03)
        lc = C(INDIGO) * (0.8 + 0.25 * K.fbm(U, V, 30, 3, 134)[..., None])
        cu = np.mod(U, 0.16) - 0.08
        cv = vb - 0.085
        step = np.maximum(np.round(np.abs(cu) / 0.02), np.round(np.abs(cv) / 0.02))
        dmd = (np.round(np.abs(cu) / 0.02) + np.round(np.abs(cv) / 0.02)) <= 2
        lc = np.where((dmd & (vb < HB))[..., None], np.where((step % 2 == 0)[..., None], C(RUST_L), C(RUST_D)), lc)
        zz = np.abs(np.mod(U / 0.04, 1.0) - 0.5) * 2
        for v0 in (0.022, 0.148):
            zig = np.abs(vb - (v0 - 0.008 + 0.016 * zz)) < 0.005
            lc = np.where(zig[..., None], C(OCHRE_L), lc)
        col = np.where(band[..., None], lc, col)
        hgt = np.where(band, 0.012, hgt)
        pip = (np.abs(vb - HB - 0.008) < 0.008) & (d > 0.03)
        col = np.where(pip[..., None], C(CREAM) * (0.85 + 0.2 * n[..., None]), col)
        hgt = np.where(pip, 0.018, hgt)
        if W3 and "L" in p:
            # v3: the back panel (behind the hip seam) creased and frayed: soft vertical crease shadows, the hem band
            # rubbed through to faded cotton in patches, loose threads hanging off the hem
            back = K.sstep(0.48, 0.62, (U - g[0]) / max(1e-3, p["L"]))
            cr = np.sin(2 * PI * (U / 0.11 + 0.9 * K.fbm(U * 0.6, V * 0.15, 2, 2, 171)))
            cr2 = K.sstep(0.82, 1.0, np.abs(np.sin(2 * PI * (U / 0.23 + 1.3 * K.fbm(U, V * 0.2, 1.5, 2, 172)))))
            fade = K.sstep(0.0, 0.55, 1 - vb / 0.65)
            col = col * (1 - back[..., None] * fade[..., None] * (0.07 * (0.5 - 0.5 * cr) + 0.12 * cr2)[..., None])
            hgt = hgt - back * fade * (0.004 * (0.5 - 0.5 * cr) + 0.006 * cr2)
            worn = K.sstep(0.58, 0.72, K.fbm(U, V, 7, 4, 173)) * back * (vb < HB + 0.01)
            col = K.lerp(col, C("#B9A786") * (0.85 + 0.2 * n[..., None]), worn * 0.75)
            hgt = hgt - worn * 0.008
            th = np.mod(U, 0.017) < 0.006
            ln = 0.012 + 0.05 * K.fbm(np.floor(U / 0.017) * 0.017, U * 0 + 1.0, 40, 2, 174) ** 2
            fray = th & (vb < ln) & (back > 0.5) & (K.fbm(U, V, 9, 2, 175) > 0.45)
            col = np.where(fray[..., None], C("#D2C29E") * (0.8 + 0.3 * n[..., None]), col)
            notch = (vb < 0.012 + 0.012 * K.fbm(U, V, 25, 2, 176)) & (back > 0.5)
            col = np.where(notch[..., None], col * 0.6, col)
        col = wear(col, U, V, isl, "blr", 0.05, "#E2D4B4", 0.35)
        # side seams of the skirt panel
        col = col * (0.94 + 0.08 * K.sstep(0.0, 0.3, vb))[..., None]
    return np.clip(col, 0, 1), hgt


def st_trou(U, V, isl):
    """Loose indigo cotton trousers: uneven dye (lighter clouds, darker streaks), a fine twill, two seams down the leg,
    lighter rubbed knees, sandy dust low on the legs."""
    g = isl.gb
    n = K.fbm(U, V, 5, 4, 13)
    tw = np.sin(2 * PI * (U + V) / 0.026)
    ind, ind_l, ind_d = (("#2F3F66", "#4A5880", "#202A45") if W3 else (INDIGO, INDIGO_L, INDIGO_D))
    col = C(ind)[None, None, :] * (0.86 + 0.26 * n + 0.06 * tw)[..., None]
    col = K.lerp(col, C(ind_l), K.sstep(0.6, 0.85, K.fbm(U, V, 3, 3, 14)) * 0.45)
    col = K.lerp(col, C(ind_d), K.sstep(0.55, 0.8, K.fbm(U * 0.4, V * 3, 4, 3, 15)) * 0.35)
    hgt = 0.002 * tw
    L = g[1] - g[0]
    for su in (0.0, L * 0.5):
        du = wrapd(U, su, L)
        col = np.where((du < 0.007)[..., None], col * 0.6, col)
        st = (np.abs(du - 0.018) < 0.004) & K.dash(V, 0.03)
        col = np.where(st[..., None], C(OCHRE_L) * 0.85, col)
    vb = V - g[2]
    dust = K.sstep(0.5, 0.75, K.fbm(U, V, 8, 4, 16) + 0.3 * K.sstep(0.3, 0.0, vb)) * K.sstep(0.35, 0.0, vb)
    col = K.lerp(col, C("#B8A88A"), dust * 0.35)
    if isl.name.startswith("leg"):
        kv = 1.22 + cialo_b.JOINTS["LeftKnee"][2]
        uk = L * (3 * PI / 2 - PI / 12) / (2 * PI)
        r = np.sqrt((wrapd(U, uk, L) / 0.15) ** 2 + ((vb - kv) / 0.14) ** 2)
        col = K.lerp(col, C(ind_l) * 1.15, K.sstep(1.0, 0.2, r) * 0.4)
        for k, dv in enumerate((-0.05, 0.0, 0.05)):
            arc = np.abs(vb - kv - dv - 1.2 * wrapd(U, L * (PI / 2 - PI / 12) / (2 * PI), L) ** 2) < 0.006
            arc &= wrapd(U, L * (PI / 2 - PI / 12) / (2 * PI), L) < 0.10
            col = np.where(arc[..., None], col * 0.65, col)
    if W3:
        lum = (col * np.array([0.30, 0.59, 0.11])).sum(-1, keepdims=True)
        col = col * 0.85 + lum * 0.15
    return np.clip(col, 0, 1), hgt


def st_vest(U, V, isl):
    """The vest: light tan leather panels (side and back seams with cream stitches, a yoke over the shoulders), tooled
    dune waves on the back panel, a dark tooled border with cream stitches and bronze studs along the front edges and
    the hem, rubbed lighter on the chest and the shoulder blades."""
    p = isl.params
    sub = K.Island("tmp", "leather")
    sub.gb, sub.params = isl.gb, dict(base=VEST, base2=VEST2)
    col, hgt = st_leather(U, V, sub)
    g = isl.gb
    L = p["L"]
    n = K.fbm(U, V, 5, 4, 151)
    for su in (L * 0.25, L * 0.5, L * 0.75):
        du = np.abs(U - su)
        col = np.where((du < 0.008)[..., None], col * 0.55, col)
        hgt = np.where(du < 0.008, hgt - 0.006, hgt)
        for e in (-1, 1):
            st = (np.abs(U - su - e * 0.022) < 0.004) & K.dash(V, 0.032)
            col = np.where(st[..., None], C(THREAD) * 0.9, col)
    vs = p["vs"]
    yoke = vs[5] + 0.06
    dv = np.abs(V - yoke)
    col = np.where((dv < 0.008)[..., None], col * 0.55, col)
    st = (np.abs(dv - 0.022) < 0.004) & K.dash(U, 0.032)
    col = np.where(st[..., None], C(THREAD) * 0.9, col)
    col = np.where((V > yoke)[..., None], col * 0.92, col)
    back = (U > L * 0.30) & (U < L * 0.70) & (V < yoke - 0.05) & (V > g[2] + 0.30)
    if W3:
        # v3: hand-tooled dune lines - spacing +-30 %, own amplitude, wavelength and ends per line, three broken
        rng = np.random.default_rng(157)
        dune = np.zeros(U.shape, bool)
        v = g[2] + 0.31
        k = 0
        while v < yoke - 0.07:
            amp = rng.uniform(0.010, 0.034)
            lam = rng.uniform(0.26, 0.42)
            ph = rng.uniform(0, 2 * PI)
            wd = rng.uniform(0.0035, 0.0060)
            u0 = L * (0.30 + rng.uniform(0.0, 0.05))
            u1 = L * (0.70 - rng.uniform(0.0, 0.05))
            line = (np.abs(V - v - amp * np.sin(2 * PI * U / lam + ph) - 0.004 * np.sin(2 * PI * U / 0.13 + 2 * ph))
                    < wd) & (U > u0) & (U < u1)
            if k in (1, 4, 6):
                gc = L * rng.uniform(0.40, 0.60)
                gw = L * rng.uniform(0.025, 0.05)
                line &= np.abs(U - gc) > gw
            dune |= line
            v += 0.10 * rng.uniform(0.70, 1.30)
            k += 1
        dune &= back | ((U > L * 0.28) & (U < L * 0.72) & (V < yoke - 0.05) & (V > g[2] + 0.28))
    else:
        wv = V - g[2] + 0.04 * np.sin(2 * PI * U / 0.30)
        dune = back & (np.abs(np.mod(wv, 0.10) - 0.05) < 0.005)
    col = np.where(dune[..., None], col * 0.62, col)
    hgt = np.where(dune, hgt - 0.005, hgt)
    sc = K.sstep(0.6, 0.8, K.fbm(U, V, 6, 3, 152))
    col = K.lerp(col, C("#C29A6C"), sc * 0.30)
    d = edist(U, V, isl, "lrb")
    border = (d > 0.02) & (d < 0.08)
    col = np.where(border[..., None], col * 0.72, col)
    tri = border & (np.abs(np.mod(np.where(np.minimum(U - g[0], g[1] - U) < V - g[2], V, U), 0.06) - 0.03) <
                    (d - 0.02) * 0.5)
    col = np.where(tri[..., None], col * 1.25, col)
    col, hgt = stitches(col, hgt, U, V, isl, "lrb", 0.014, THREAD, 0.03)
    col, hgt = rivets(col, hgt, U, V, isl, "lrb", 0.05, 0.09, 0.012)
    col = K.lerp(col, col * 1.35 + 0.05, K.sstep(0.016, 0.0, d) * 0.8)
    col = col * (0.92 + 0.12 * n)[..., None]
    return np.clip(col, 0, 1), hgt


SASH_PAT = {"diamond": (CREAM, RUST_L), "zigzag": (OCHRE_L, CREAM), "pin": (INDIGO, CREAM), "kilim": (INDIGO, CREAM),
            "none": (CREAM, CREAM)}


def st_sash(U, V, isl):
    """A woven sash (u across, v along): the colour with a plain weave and slubs, thin lengthwise edge stripes, a woven
    motif down the middle (indigo: cream diamonds with rust hearts; rust: an ochre zig-zag; ochre: indigo pinstripes;
    the chest sash: a stepped kilim band), soft diagonal creases, darker rolled edges; the hanging ends with two cross
    bands near the cut; the knot twisted."""
    p = isl.params
    g = isl.gb or [isl.lo[0], isl.hi[0], isl.lo[1], isl.hi[1]]
    base = C(p["color"])
    n = K.fbm(U, V, 6, 4, 301)
    weave = 0.5 + 0.5 * np.sin(2 * PI * U / 0.012) * np.sin(2 * PI * V / 0.012)
    slub = K.fbm(U * 6.0, V * 0.4, 6, 2, 302)
    col = base[None, None, :] * (0.86 + 0.22 * n + 0.05 * weave + 0.07 * (slub - 0.5))[..., None]
    hgt = 0.002 * weave
    w = max(1e-3, g[1] - g[0])
    un = (U - g[0]) / w
    c1, c2 = SASH_PAT.get(p.get("pat", "none"), (CREAM, CREAM))
    pat = p.get("pat", "none")
    if pat != "none":
        for e in (0.10, 0.90):
            m = np.abs(un - e) < 0.025
            col = np.where(m[..., None], C(c2) * (0.85 + 0.2 * n[..., None]), col)
        for e in (0.04, 0.96):
            m = np.abs(un - e) < 0.012
            col = np.where(m[..., None], C(c1) * (0.85 + 0.2 * n[..., None]), col)
        du = np.abs(un - 0.5) * w
        if pat == "diamond":
            dv = np.mod(V, 0.12) - 0.06
            dm = (du / (0.22 * w) + np.abs(dv) / 0.05) < 1.0
            dm2 = (du / (0.10 * w) + np.abs(dv) / 0.022) < 1.0
            col = np.where(dm[..., None], C(c1) * (0.88 + 0.15 * n[..., None]), col)
            col = np.where(dm2[..., None], C(c2), col)
        elif pat == "zigzag":
            zz = np.abs(np.mod(V / 0.09, 1.0) - 0.5) * 2
            zig = np.abs(un - (0.30 + 0.40 * zz)) < 0.07
            col = np.where(zig[..., None], C(c1) * (0.88 + 0.15 * n[..., None]), col)
        elif pat == "pin":
            for e in (0.30, 0.42, 0.58, 0.70):
                m = np.abs(un - e) < 0.018
                col = np.where(m[..., None], C(c1) * (0.85 + 0.2 * n[..., None]), col)
        elif pat == "kilim":
            band = np.abs(un - 0.5) < 0.30
            col = np.where(band[..., None], C(INDIGO_D) * (0.9 + 0.2 * n[..., None]), col)
            cu = (un - 0.5) * w
            cv = np.mod(V, 0.16) - 0.08
            q = np.round(np.abs(cu) / 0.018) + np.round(np.abs(cv) / 0.018)
            col = np.where((band & (q <= 3))[..., None], C(OCHRE_L), col)
            col = np.where((band & (q <= 1))[..., None], C(CREAM), col)
            hk = band & (np.abs(np.abs(cv) - 0.065) < 0.008)
            col = np.where(hk[..., None], C(RUST_L), col)
            hgt = np.where(band, hgt + 0.004, hgt)
    if p.get("end"):
        vt = V - g[2]
        for v0, h0, cc in ((0.07, 0.018, c1), (0.115, 0.010, c2), (0.15, 0.018, c1)):
            m = np.abs(vt - v0) < h0
            col = np.where(m[..., None], C(cc) * (0.85 + 0.2 * n[..., None]), col)
        col = col * (0.88 + 0.12 * K.sstep(0.0, 0.05, vt))[..., None]
    if p.get("knot"):
        tw = np.sin(2 * PI * (U * 0.7 + V) / 0.07)
        col = col * (0.80 + 0.22 * tw)[..., None]
        hgt = hgt + 0.006 * tw
    else:
        cr = np.sin(2 * PI * (V + U * 1.4) / 0.21 + 2.5 * K.fbm(U, V, 2, 2, 303))
        col = col * (0.90 + 0.12 * cr)[..., None]
        hgt = hgt + 0.004 * cr
    d = edist(U, V, isl, "lr")
    col = col * (1 - 0.30 * K.sstep(0.03, 0.0, d))[..., None]
    col = wear(col, U, V, isl, "lr", 0.02, "#E8DCC0", 0.25)
    return np.clip(col, 0, 1), hgt


def st_sash_in(U, V, isl):
    n = K.fbm(U, V, 8, 3, 261)
    col = C("#5A3A2C")[None, None, :] * (0.85 + 0.3 * n)[..., None]
    return col, 0.0 * n


def st_shinwrap(U, V, isl):
    """Cream linen strips wound in a spiral (u round, v up): a shadow under each strip's edge and a lit lip on it,
    frayed threads, sandy dirt low down."""
    p = isl.params
    g = isl.gb
    L = max(1e-3, g[1] - g[0])
    pitch = 0.06 if p.get("wrist") else WRAP_PITCH
    n = K.fbm(U, V, 7, 4, 311)
    weave = 0.5 + 0.25 * (np.sin(2 * PI * U / 0.013) + np.sin(2 * PI * V / 0.013))
    col = C(WRAPC)[None, None, :] * (0.88 + 0.18 * n + 0.05 * weave)[..., None]
    ph = np.mod((V - g[2]) / pitch + (U - g[0]) / L, 1.0)
    col = col * (0.70 + 0.34 * K.sstep(0.0, 0.35, ph))[..., None]
    col = K.lerp(col, C("#EDE3CC"), K.sstep(0.86, 1.0, ph) * 0.5)
    fray = (np.abs(ph - 0.97) < 0.02) & (K.vnoise(U, V, 90, 312) > 0.6)
    col = np.where(fray[..., None], col * 0.8, col)
    hgt = 0.010 * K.sstep(0.0, 0.35, ph) + 0.002 * weave
    vb = (V - g[2]) / max(1e-3, g[3] - g[2])
    dirt = K.sstep(0.45, 0.75, K.fbm(U, V, 8, 4, 313) + 0.4 * K.sstep(0.4, 0.0, vb)) * K.sstep(0.5, 0.0, vb)
    col = K.lerp(col, C("#9C8462"), dirt * 0.45)
    return np.clip(col, 0, 1), hgt


def st_cord(U, V, isl):
    tw = np.sin(2 * PI * (V * 1.0 + U * 1.6) / 0.03)
    n = K.fbm(U, V, 20, 3, 221)
    p = isl.params
    if p.get("rust"):
        a, b = C(RUST_D), C(RUST_L)
    elif p.get("cream"):
        a, b = C("#B8A882"), C("#E6DAC0")
    else:
        a, b = C("#5A3E2A"), C("#8A6A4A")
    col = K.lerp(a, b, 0.5 + 0.5 * tw) * (0.85 + 0.25 * n)[..., None]
    return np.clip(col, 0, 1), 0.004 * tw


def st_goatskin(U, V, isl):
    """The waterskin: a piebald goatskin (dark brown and tan patches), short hair streaks, an oily sheen where it
    bulges, a cream-stitched seam down the side."""
    g = isl.gb
    n = K.fbm(U, V, 5, 4, 321)
    patch = K.sstep(0.48, 0.56, K.fbm(U, V, 3, 3, 322))
    col = K.lerp(C("#4A3424"), C("#9A7A54"), patch)
    hair = K.fbm(U * 3.0, V * 0.6, 30, 2, 323)
    col = col * (0.82 + 0.3 * hair + 0.1 * n)[..., None]
    L = max(1e-3, g[1] - g[0])
    du = wrapd(U, g[0] + L * 0.25, L)
    col = np.where((du < 0.008)[..., None], col * 0.6, col)
    st = (np.abs(du - 0.02) < 0.005) & K.dash(V, 0.03)
    col = np.where(st[..., None], C(THREAD), col)
    vt = np.clip((V - g[2]) / max(1e-3, g[3] - g[2]), 0, 1)
    col = col * (0.85 + 0.25 * np.exp(-((vt - 0.45) / 0.25) ** 2))[..., None]
    return np.clip(col, 0, 1), 0.003 * hair


def st_turban(U, V, isl):
    """The turban's cap: ochre cotton, fine weave, wound diagonal folds (shadow under each, lit lip), sun-bleached
    lighter on the crown, darker towards the brow."""
    g = isl.gb
    n = K.fbm(U, V, 5, 4, 331)
    weave = 0.5 + 0.25 * (np.sin(2 * PI * U / 0.013) + np.sin(2 * PI * V / 0.013))
    col = C(OCHRE)[None, None, :] * (0.86 + 0.24 * n + 0.05 * weave)[..., None]
    if W3:
        # v3: no wound pattern of its own (the strands carry it): loose, irregular cloth folds - crease lines
        # bending in a warped field, of uneven depth and length, gathered in soft billows, the crown sun-bleached
        vt = np.clip((V - g[2]) / max(1e-3, g[3] - g[2]), 0, 1)
        ang = 2 * PI * K.fbm(U * 0.7, V * 0.7, 1.1, 2, 335)
        wu, wv = U + 0.25 * K.fbm(U, V, 2.0, 2, 336), V + 0.25 * K.fbm(U, V, 2.0, 2, 337)
        ph = (wu * np.cos(ang) + wv * np.sin(ang)) / 0.16
        fold = np.abs(np.mod(ph, 1.0) - 0.5) * 2
        depth = K.sstep(0.35, 0.75, K.fbm(U, V, 3.5, 3, 338))
        crease = K.sstep(0.80, 1.0, fold) * depth
        bill = K.fbm(U, V, 2.2, 3, 339)
        col = col * (0.88 + 0.20 * bill)[..., None] * (1 - 0.30 * crease)[..., None]
        col = K.lerp(col, C(OCHRE_L) * 1.05, K.sstep(0.15, 0.0, fold) * depth * 0.25)
        col = K.lerp(col, C("#E2C08A"), K.sstep(0.6, 1.0, vt) * 0.30)
        hgt = 0.012 * bill - 0.008 * crease + 0.002 * weave
        return np.clip(col, 0, 1), hgt
    s_ = (V - g[2] + (U - g[0]) * 0.45) / 0.34 + 1.2 * K.fbm(U, V, 1.5, 2, 332)
    fr = np.mod(s_, 1.0)
    col = col * (0.80 + 0.24 * K.sstep(0.0, 0.5, fr))[..., None]
    col = K.lerp(col, C(OCHRE_L) * 1.06, K.sstep(0.88, 1.0, fr) * 0.35)
    cr = np.sin(2 * PI * (U * 0.8 - V) / 0.21 + 3.0 * K.fbm(U, V, 2, 2, 333))
    col = col * (0.95 + 0.06 * cr)[..., None]
    vt = np.clip((V - g[2]) / max(1e-3, g[3] - g[2]), 0, 1)
    col = K.lerp(col, C("#E2C08A"), K.sstep(0.55, 1.0, vt) * 0.35)
    hgt = 0.010 * K.sstep(0.0, 0.4, fr) + 0.002 * weave
    if V2:
        # v2: the crown gathered in radial folds towards the top (soft valleys and lit ridges, uneven)
        L = isl.params.get("L", g[1] - g[0])
        ph = 2 * PI * (U - g[0]) / L * 11 + 2.2 * K.fbm(U, V, 1.2, 2, 334)
        rad = np.sin(ph)
        up = K.sstep(0.55, 0.85, vt)
        col = col * (1 - up[..., None] * (0.16 * (0.5 - 0.5 * rad))[..., None])
        col = K.lerp(col, C(OCHRE_L) * 1.08, up * K.sstep(0.6, 1.0, rad) * 0.3)
        hgt = hgt + up * 0.012 * rad
    return np.clip(col, 0, 1), hgt


def st_tband(U, V, isl):
    """A wound turban band (u across, v along) or the loose end (v down its length): the colour, a fine weave, rolled
    darker edges with a lit middle, diagonal creases; indigo pinstripes where the cloth has them; the end with
    cross stripes near the cut."""
    p = isl.params
    g = isl.gb or [isl.lo[0], isl.hi[0], isl.lo[1], isl.hi[1]]
    n = K.fbm(U, V, 6, 4, 341)
    weave = 0.5 + 0.5 * np.sin(2 * PI * U / 0.012) * np.sin(2 * PI * V / 0.012)
    col = C(p["color"])[None, None, :] * (0.86 + 0.24 * n + 0.05 * weave)[..., None]
    w = max(1e-3, g[1] - g[0])
    un = (U - g[0]) / w
    col = col * (0.72 + 0.36 * np.sin(PI * np.clip(un, 0, 1)) ** 0.6)[..., None]
    if V2:
        # v2: folds along the band (pleats that drift across it), not diagonal creases (they read as rope)
        cr = np.sin(2 * PI * (un * 3.2 + 0.8 * K.fbm(U * 0.5, V * 0.25, 2, 2, 343)))
        col = col * (0.92 + 0.10 * cr)[..., None]
    else:
        cr = np.sin(2 * PI * (V + U * 1.6) / 0.27 + 3.0 * K.fbm(U, V, 1.5, 2, 342))
        col = col * (0.93 + 0.08 * cr)[..., None]
    hgt = 0.004 * cr + 0.012 * np.sin(PI * np.clip(un, 0, 1))
    if p.get("stripe"):
        for e in (0.2, 0.8):
            m = np.abs(un - e) < 0.04
            col = np.where(m[..., None], C(p["stripe"]) * (0.85 + 0.2 * n[..., None]), col)
    if p.get("tail"):
        vt = (V - g[2]) / max(1e-3, g[3] - g[2])
        for v0, h0 in ((0.80, 0.025), (0.87, 0.012), (0.92, 0.025)):
            m = np.abs(vt - v0) < h0
            col = np.where(m[..., None], C(p.get("stripe", INDIGO)) * (0.85 + 0.2 * n[..., None]), col)
        col = np.where((np.abs(vt - 0.835) < 0.012)[..., None], C(RUST_L), col)
    return np.clip(col, 0, 1), hgt


def st_feather(U, V, isl):
    """A barred feather: a light quill down the middle, barbs slanting off it; the plume indigo with cream bars and a
    pale tip; the fletching cream with brown bars."""
    p = isl.params
    g = isl.gb or [isl.lo[0], isl.hi[0], isl.lo[1], isl.hi[1]]
    w = max(1e-3, g[1] - g[0])
    un = (U - g[0]) / w
    vt = (V - g[2]) / max(1e-3, g[3] - g[2])
    barb = np.sin(2 * PI * (V + np.abs(un - 0.5) * w * 1.2) / 0.012)
    if p.get("fletch"):
        a, b = C("#E2D6BC"), C("#6A4A30")
        bars = np.mod(vt * 4, 1.0) < 0.3
    else:
        a, b = C(INDIGO_D), C(CREAM)
        bars = (np.mod(vt * 6, 1.0) < 0.22) & (vt < 0.85)
    col = np.where(bars[..., None], b, a) * (0.85 + 0.15 * barb)[..., None]
    if not p.get("fletch"):
        col = K.lerp(col, C(CREAM), K.sstep(0.85, 0.97, vt))
    q = np.abs(un - 0.5) < 0.06
    col = np.where(q[..., None], C("#EDE4D0"), col)
    return np.clip(col, 0, 1), 0.002 * barb


def st_horn(U, V, isl):
    """The bow's limbs: dark layered horn with lighter streaks along the length, lacquered bands (a rust grip band with
    ochre edges, thin ochre rings and dotted bands on the limbs), a sinew-cream back line."""
    g = isl.gb
    n = K.fbm(U, V, 6, 4, 351)
    streak = K.fbm(U * 4.0, V * 0.25, 12, 3, 352)
    col = K.lerp(C(HORN), C(HORN_L), streak) * (0.9 + 0.2 * n)[..., None]
    if V2:
        # v2: the limbs lacquered rust-red (they vanished on the brown vest), worn darker at the edges
        col = K.lerp(C("#8E3424"), C("#B4503A"), streak) * (0.88 + 0.2 * n)[..., None]
    vt = (V - g[2]) / max(1e-3, g[3] - g[2])
    L = max(1e-3, g[1] - g[0])
    uu = np.mod((U - g[0]) / L, 1.0)
    back = np.abs(uu - 0.5) < (0.18 if V2 else 0.12)
    col = np.where(back[..., None], K.lerp(C("#B8A27A"), C("#D8C8A0"), n) * 0.9, col)
    grip = np.abs(vt - 0.5) < 0.07
    col = np.where(grip[..., None], (C(HORN) if V2 else C(RUST)) * (0.85 + 0.2 * n[..., None]), col)
    for v0 in (0.425, 0.575):
        col = np.where((np.abs(vt - v0) < 0.007)[..., None], C(OCHRE_L), col)
    for v0 in (0.22, 0.78):
        m = np.abs(vt - v0) < 0.03
        dots = m & (np.abs(np.mod(U / 0.03, 1.0) - 0.5) < 0.22) & (np.abs(vt - v0) < 0.012)
        col = np.where((m & ~dots)[..., None], C(RUST_D) * 0.9, col)
        col = np.where(dots[..., None], C(OCHRE_L), col)
    return np.clip(col, 0, 1), 0.003 * streak


def st_bonec(U, V, isl):
    n = K.fbm(U, V, 12, 3, 361)
    col = K.lerp(C("#B8A684"), C(BONE), n)
    crack = np.abs(K.fbm(U, V, 20, 2, 362) - 0.5) < 0.006
    col = np.where(crack[..., None], col * 0.7, col)
    return np.clip(col, 0, 1), 0.002 * n


def st_wood(U, V, isl):
    """Light wood: cane with darker nodes (arrows) or ash with long grain (javelins)."""
    p = isl.params
    n = K.fbm(U * 4, V * 0.3, 20, 3, 231)
    if p.get("cane"):
        col = K.lerp(C("#B49660"), C("#D0B47E"), n)
        node = np.abs(np.mod(V, 0.22) - 0.11) < 0.008
        col = np.where(node[..., None], col * 0.65, col)
        return np.clip(col, 0, 1), -0.003 * node
    col = K.lerp(C("#9A7A52"), C("#BE9C6C"), n)
    gr = np.abs(np.sin(2 * PI * (U * 1.0 + 0.02 * np.sin(V * 20)) / 0.02)) < 0.15
    col = np.where(gr[..., None], col * 0.82, col)
    return np.clip(col, 0, 1), -0.002 * gr


def st_bronze(U, V, isl):
    """Bronze: the v3 dark-edged metal (never brighter than the base), with teal patina gathered in the hollows."""
    col, h = st_metal3(U, V, isl, C(BRONZE), C(BRONZE_E))
    if V2:
        col = np.minimum(col * 1.3, C(BRONZE) * 1.05)  # v2: warmer and lighter (v1 read as dull brown)
    pt = K.sstep(0.60, 0.78, K.fbm(U, V, 9, 3, 371)) * 0.55
    col = K.lerp(col, C(PATINA) * 0.8, pt)
    return np.clip(col, 0, 1), h


def st_copper(U, V, isl):
    col, h = st_metal3(U, V, isl, C("#B8714A"), C("#5A3020"))
    pt = K.sstep(0.45, 0.70, K.fbm(U, V, 7, 3, 372)) * 0.7
    col = K.lerp(col, C(PATINA) * 0.85, pt)
    return np.clip(col, 0, 1), h


def st_coin(U, V, isl):
    """A stamped bronze face (planar uv round the centre): a raised rim, a ring of dots, a wave (dune) across the middle,
    patina in the recesses."""
    g = isl.gb or [isl.lo[0], isl.hi[0], isl.lo[1], isl.hi[1]]
    r0 = (g[1] - g[0]) / 2
    cu, cv = U - (g[0] + r0), V - (g[2] + r0)
    r = np.sqrt(cu * cu + cv * cv) / max(1e-3, r0)
    col, _ = st_metal3(U, V, isl, C(BRONZE), C(BRONZE_E))
    rim = r > 0.82
    dots = (np.abs(r - 0.66) < 0.06) & (np.abs(np.mod(np.arctan2(cv, cu) / (2 * PI) * 12, 1.0) - 0.5) < 0.2)
    wave = np.abs(cv / max(1e-3, r0) - 0.18 * np.sin(cu / max(1e-3, r0) * 4.5)) < 0.09
    wave &= r < 0.55
    raised = rim | dots | wave
    col = np.where(raised[..., None], np.minimum(col * 1.35, C(BRONZE)), K.lerp(col * 0.75, C(PATINA) * 0.7, 0.35))
    return np.clip(col, 0, 1), 0.01 * raised


def st_stone(U, V, isl):
    g = isl.gb or [isl.lo[0], isl.hi[0], isl.lo[1], isl.hi[1]]
    vt = np.clip((V - g[2]) / max(1e-3, g[3] - g[2]), 0, 1)
    n = K.fbm(U, V, 30, 3, 381)
    col = K.lerp(C("#6A1E14"), C("#C0522E"), vt * 0.8 + 0.2 * n)
    col = K.lerp(col, C("#F0B080"), K.sstep(0.80, 0.92, vt) * 0.6)
    return np.clip(col, 0, 1), np.zeros(U.shape)


def st_lining(U, V, isl):
    n = K.fbm(U, V, 8, 3, 9)
    col = C("#8A7454")[None, None, :] * (0.8 + 0.3 * n)[..., None]
    return col, 0.0 * n


STYLES = {
    "tunic": st_tunic, "lining": st_lining, "linen": st_linen, "trou": st_trou, "leather": st_leather,
    "vest": st_vest, "sole": st_sole, "bronze": st_bronze, "copper": st_copper, "steel": st_steel, "coin": st_coin,
    "stone": st_stone, "shinwrap": st_shinwrap, "sash": st_sash, "sash_in": st_sash_in, "cord": st_cord,
    "goatskin": st_goatskin, "turban": st_turban, "tband": st_tband, "feather": st_feather, "horn": st_horn,
    "bonec": st_bonec, "wood": st_wood, "grip": st_grip,
}

# (metalness, roughness) per style: Roblox SurfaceAppearance MetalnessMap / RoughnessMap
MR = {"bronze": (1.0, 0.40), "copper": (1.0, 0.45), "coin": (1.0, 0.38), "steel": (1.0, 0.42),
      "leather": (0.0, 0.6), "vest": (0.0, 0.58), "grip": (0.0, 0.7), "sole": (0.0, 0.8), "wood": (0.0, 0.6),
      "stone": (0.0, 0.18), "horn": (0.0, 0.42), "bonec": (0.0, 0.5), "goatskin": (0.0, 0.55), "cord": (0.0, 0.85),
      "feather": (0.0, 0.8)}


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


BASE_LAYERS = ("Koszula", "Spodnie", "Kaftan", "Kamizelka", "Buty")
TITLES = {"v1a": "Wydmowy Biegacz v1a - zawoj z koncem na plecach, 3 szarfy z wezlem z lewej, luk refleksyjny i kolczan",
          "v3": "Wydmowy Biegacz v3 - szeroki zawoj ze spiralnymi pasmami, koniec ku lewemu barkowi, luk nad prawym barkiem",
          "v1b": "Wydmowy Biegacz v1b - zawoj z dwoma koncami, szarfy z wezlem z prawej, trzy oszczepy na plecach"}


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
        if k not in P:
            continue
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
    for nm, keep in (("sash_in", 0.5), ("turban", 0.45), ("tband_c", 0.5), ("chest", 0.5)):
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
    mats = K.outfit_materials(paths["color"], paths["normal"], "WB_" + variant,
                              metal=(0.38, 0.5, 1.0))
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

    if name not in ("run", "run2"):
        body.pose(name)
        if name in CAPE_SWING and "Cape" in arm.pose.bones:
            rot("Cape", CAPE_SWING[name])
        tails(name)
        bpy.context.view_layer.update()
        return
    body.pose("rest")
    a, b = ("Left", "Right") if name == "run" else ("Right", "Left")  # run2: the other half of the stride
    rot(a + "UpperLeg", -48)
    rot(a + "LowerLeg", 25)
    rot(b + "UpperLeg", 40)
    rot(b + "LowerLeg", 75)
    rot(a + "UpperArm", 45)
    rot(a + "LowerArm", -40)
    rot(b + "UpperArm", -45)
    rot(b + "LowerArm", -70)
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
    titled(im, TITLES.get(variant, "Wydmowy Biegacz " + variant)).save(p)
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
    ImageDraw.Draw(sheet).text((10, 9), "Wydmowy Biegacz %s - tylko mapy Roblox (kolor, normal, metal, szorstkosc); "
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
    titled(im, "Wydmowy Biegacz %s - atlas koloru 1024 (lewo) i normal (prawo)" % variant).save(p)
    return p



# ---------------------------------------------------------------------------------------------------------------
# poke-through check, report, export

LINING = ("lining", "linen_in", "leather_in", "sash_in", "turban_in")
LAYER = {"Spodnie": 1, "Koszula": 2, "Kaftan": 3, "Kamizelka": 4, "Buty": 4}
BASE_IN = ("Koszula", "Spodnie", "Kaftan", "Kamizelka", "Buty")
OUTER = ("Szarfy", "Pas", "Karwasze", "Luk", "Zawoj")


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


def clip_check(body, objs, P, poses=("walk", "run", "run2"), reach=0.30):
    """Poke-through count: (1) an inner surface's vertex (body without head and hands, the base layers) that a layer
    covered in the rest pose and that in the pose has the layer behind it instead; (2) intersecting triangles of every
    outer layer (sashes, chest sash and its items, bracers, bow/quiver or javelins, turban) against every other layer
    and the body (the turban also against the head), at rest and in the poses."""
    inner = {"body:" + k: (ob, None) for k, ob in body.parts.items() if k not in ("Head", "LeftHand", "RightHand")}
    for name in BASE_IN:
        if name in objs:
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
                if oname == iname or LAYER.get(oname, 9) <= LAYER.get(iname, 0) or oname == "Zawoj":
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
    body_parts = {"body:" + k: ob for k, ob in body.parts.items()}
    done = set()
    for pose in ("rest",) + tuple(poses):
        set_pose(body, pose)
        cur = {k: world_mesh(ob) for k, ob in objs.items()}
        cur.update({k: world_mesh(ob) for k, ob in body_parts.items()})
        trees = {k: BVHTree.FromPolygons(m[0], m[2]) for k, m in cur.items()}
        for who in OUTER:
            if who not in trees:
                continue
            for k, t2 in trees.items():
                if k == who or (pose, k, who) in report or (k == "body:Head" and who != "Zawoj"):
                    continue
                ov = trees[who].overlap(t2)
                if ov:
                    co, _, polys = cur[who]
                    qs = []
                    for a, _ in ov[::max(1, len(ov) // 6)][:6]:
                        qs.append(sum((co[v] for v in polys[a]), Vector()) / len(polys[a]))
                    report[(pose, who, k)] = (len(ov), 0.0, qs)
        done.add(pose)
    set_pose(body, "rest")
    for (pose, a, b), (c, mx, ps) in sorted(report.items()):
        print("clip %-5s %-22s through %-18s %4d, deepest %.3f  at %s" % (
            pose, a, b, c, mx, " ".join("(%.2f %.2f %.2f)" % tuple(q) for q in ps[:6])))
    print("clip total: %d" % sum(r[0] for r in report.values()))
    return report


def head_gap(body, objs):
    """The turban's smallest distance to the head (inner surface): must stay > 0."""
    co, _, polys = world_mesh(body.parts["Head"])
    hb = BVHTree.FromPolygons(co, polys)
    sc, _, _ = world_mesh(objs["Zawoj"])
    best = 9.0
    for q in sc:
        if q.z < 2.55:
            continue
        loc, n, _, dist = hb.find_nearest(q)
        if loc is None:
            continue
        sgn = 1.0 if (q - loc).dot(n) >= 0 else -1.0
        best = min(best, sgn * dist)
    return round(best, 4)


def tail_gap(body, objs):
    """The turban's loose ends' smallest distance to the vest, the chest sash and the weapon, per pose."""
    out = {}
    for pose in ("rest", "walk", "run"):
        set_pose(body, pose)
        sc = world_mesh(objs["Zawoj"])[0]
        tail = [q for q in sc if q.z < 2.45 and q.y > 0.4]
        best = 9.0
        for k in ("Kamizelka", "Pas", "Luk", "Szarfy"):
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
    """The outline from the back at rest: width in z bands (turban, shoulders and weapon, sashes, hanging ends)."""
    set_pose(body, "rest")
    co = []
    for k in ("Szarfy", "Luk", "Zawoj", "Pas", "Kaftan"):
        co += world_mesh(objs[k])[0]
    xs = np.array([[q.x, q.y, q.z] for q in co])
    out = {}
    for name, z0, z1 in (("zawoj_z2.7-3.4", 2.7, 3.45), ("barki_z1.35-1.60", 1.35, 1.60), ("pas_z0.3-0.6", 0.3, 0.6),
                         ("dol_z-0.4-0.0", -0.4, 0.0)):
        m = (xs[:, 2] > z0) & (xs[:, 2] < z1)
        out[name] = round(float(xs[m, 0].max() - xs[m, 0].min()), 3) if m.any() else 0.0
    out["najwyzej_z"] = round(float(xs[:, 2].max()), 3)
    return out


LAYERS_TXT = ["Kaftan (bawelna piaskowa, tkany brzeg indygo/rdza)", "Kamizelka (jasna skora, sznurowanie, braz)",
              "Szarfy x3 w pasie (indygo, rdza, ochra) + szarfa przez piers (rdza, kilim)",
              "Zawoj (ochra, 4 spiralne pasma przez wierzch, akcesorium glowy; koniec na kosci)"]
MATERIALS = ["bawelna (tunika piaskowa, spodnie indygo, szarfy, zawoj ochrowy)",
             "len (mankiety, owijacze lydek i nadgarstka)", "skora (kamizelka, buty, karwasz, sakwa, pochwa, kolczan)",
             "skora kozia (buklak)", "braz i miedz z patyna (opaski, bransolety, naszyjnik z monetami, brosza, "
             "okucia)", "rog i kosc (luk refleksyjny) / drewno jesionowe (oszczepy), karneol"]
ACCESSORIES = {
    "v1a": ["zawoj (akcesorium glowy): czapa z 4 owinietymi pasmami (ochra, rdza, kremowe z indygo), brosza z "
            "karneolem, indygo pioro, dlugi koniec na plecy (kosc TurbanTailL)",
            "trzy szarfy w pasie (indygo, rdza, ochra) z wezlem na lewym biodrze i trzema koncami z fredzlami (kosc Cape)",
            "szarfa przez piers i plecy (rdza z pasem kilim)",
            "luk refleksyjny na plecach (rog, lakierowane pasy, kosciane koncowki, cieciwa, owijka rekojesci)",
            "kolczan z 5 strzalami (lotki w paski) przy prawym biodrze, mosiezne obreczy, fredzle",
            "naszyjnik z brazu z 4 monetami i patynowana kropla z karneolem", "buklak z koziej skory z brazowym korkiem",
            "zakrzywiony sztylet za szarfa (brazowa rekojesc, karneol)", "sakwa z klapa i fredzlami",
            "karwasz luczniczy z brazowa plakietka (lewe przedramie)", "owijacz nadgarstka z 2 bransoletami (prawe)",
            "brazowe opaski na ramionach (x2)", "owijacze lydek z rdzawymi podwiazkami na krzyz (x2)",
            "kamizelka sznurowana z brazowymi oczkami"],
}
ACCESSORIES["v3"] = ["zawoj (akcesorium glowy): szeroka niska czapa (~2,0 x 0,7) z 4 spiralnymi pasmami przez wierzch "
                     "(ochra, rdza, jasna ochra, ciemna ochra z indygo), ciemny walek przy glowie, brosza z karneolem, "
                     "indygo pioro, koniec 2,2 w 3 zagietych segmentach ku lewemu barkowi (kosc TurbanTailL)"] + \
    ACCESSORIES["v1a"][1:]
ACCESSORIES["v3"][9] = "karwasz luczniczy z brazowa plakietka (lewe przedramie; warstwa Pas)"
ACCESSORIES["v3"].append("pas kilimu na rekawach przy barku (rdza, indygo, krem)")
ACCESSORIES["v1b"] = [a for a in ACCESSORIES["v1a"] if not a.startswith(("luk", "kolczan"))]
ACCESSORIES["v1b"][0] = ACCESSORIES["v1b"][0].replace("indygo pioro, dlugi koniec na plecy (kosc TurbanTailL)",
                                                      "dwa konce na plecy (kosci TurbanTailL/R)")
ACCESSORIES["v1b"].insert(3, "trzy oszczepy na plecach (brazowe groty-liscie, rdzawe chwosty, dwa wiazania)")


def write_report(path, variant, tris, rep, extra=None):
    import json

    nonhead = {k: v for k, v in tris.items() if k != "Zawoj"}
    out = {
        "rzecz": "postac.wydmowy_biegacz", "wersja": variant, "cialo": "cialo_b v3",
        "trojkaty": {"warstwy": tris, "razem": sum(tris.values()), "limit_razem": 11700, "limit_warstwa": 4000,
                     "max_warstwa": max(nonhead.values()), "zawoj_akcesorium_glowy": tris.get("Zawoj", 0),
                     "limit_ozdoba_glowy": 1500},
        "warstwy_ubioru": LAYERS_TXT,
        "materialy": MATERIALS,
        "akcesoria": ACCESSORIES.get(variant, ACCESSORIES["v1a"]),
        "atlas": {"rozmiar": K.ATLAS, "normal": True, "metal": True, "szorstkosc": True,
                  "wypelnienie_proc": round(100.0 * sum(i.rect[2] * i.rect[3] for i in K.ISL.values() if i.rect)
                                            / K.ATLAS ** 2, 1)},
        "przebicia": {
            "metoda": "clip_check: (1) wierzcholki warstw wewnetrznych (cialo bez glowy i dloni, %s) zakryte w "
                      "spoczynku i odsloniete w pozie; (2) przeciecia trojkatow kazdej warstwy zewnetrznej (%s) z kazda "
                      "inna warstwa i z cialem " % (", ".join(k for k in BASE_IN if k in tris),
                                                    ", ".join(k for k in OUTER if k in tris)) +
                      "(Zawoj takze z glowa) w spoczynku, chodzie i biegu",
            "pozy": {"walk": "lclib walk + Cape %g st., konce zawoju +%g st." % (CAPE_SWING["walk"], TAIL_SWING["walk"]),
                     "run": "krok biegu: nogi +-48, kolano 75, rece +-45, Cape %g st., konce zawoju +%g st." % (
                         CAPE_SWING["run"], TAIL_SWING["run"])},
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
            MEAS["zawoj_konce_odstep_od_plecow"] = tail_gap(body, objs)
            print("tails", MEAS["zawoj_konce_odstep_od_plecow"], MEAS.get("zawoj_konce_kat_od_plecow_st"))
            print("silhouette", sil, "turban-head gap", gap)
            write_report(args.report or os.path.join(args.out, "%s_pomiary.json" % v), v, tris, rep,
                         dict({"sylwetka_tyl": sil, "zawoj_odstep_od_glowy_min": gap}, **MEAS))
        if "glb" in only:
            size = export_glb(body, objs, os.path.join(args.out, "%s_wydmowy_biegacz.glb" % v))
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
