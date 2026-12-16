"""Outfit "Strażnik Lasu" (postac.straznik_lasu): the Vaelthorn forest warden, Hunter (Łowca) outfit, on body B v3
(tools/postac/cialo_b.py: chest 1.65, shoulders 1.69, arm axis x 0.955, ankle -1.95, soles at -2.223).

Signature (reads from the player camera, which looks from behind and above): a moss-green wool cloak with the hood
down on the back, its hem dagged and fringed with leaves in several greens and browns, so the figure is a dark mossy
"bush" shape with a ragged leafy edge; under it a laced leather jerkin over a spruce-green wool tunic.

Variants (v1):
  v1a  long cloak to the knees (hem dagged, two rows of leaves), a rolled hood with a rounded drop on the shoulder
       blades, a leather quiver with arrows worn over the cloak (fletching over the right shoulder), its strap across
       the chest to the belt
  v1b  hip-length cloak with a leafy mantle (four rows of overlapping leaves over the shoulders, ghillie-like), a
       pointed hood with a liripipe tail ending in a leaf tassel, a hunting bag with a fringe at the left hip on a
       bandolier that runs under the cloak
  v2   (chosen: v1a won on silhouette and role; default) v1a + v1b's leafy mantle in three rows over the shoulders,
       the back's centre left free for the hood: the roll 20 % bigger with its brown lining turned out (rust stitch),
       the drop bigger, darker, puffed, with a brown lining band; ovate leaves (7 points, 12 triangles) in muted
       greens and a brown, a longer hem fringe; calmer moss (finer clumps, lighter to the shoulders, appliqué leaves
       only on the lower half); oak-bark bracers; a 30 % bigger quiver on the right shoulder blade with nine arrows
       and longer fletching; the antler clasp 1.5x and lower; the cloak's strips behind the arms follow the arms
       between the shoulders and the hands and leave room over the sleeves (no cloak clipping at rest or walking).
  v3   (default; critic 3.6 on v2) v2 + a real hood down on the back: a pointed bag of cloth from a gathered bulge
       at the nape (it rises over the cloak's top) to a point 0.55 below the collar, a rolled hem along its outline,
       ochre/rust leaves on its edges and a leaf tassel at the point, its dark lining showing at the nape; the quiver
       moved out to the right side (clear of the hood); the cloak flares to the hem (back outline 1.2x wider at the
       hem than at the shoulders), its hem in four uneven tongues with the back's centre lowest and the fringe
       gathered on the tongues; irregular leaves (size +-30 %, turned +-25 deg, tips bent: two segments) in three
       greens, ochre and rust; a dark green wool lining that reads; the antler clasp 1.5x with three tines and a
       painted grain, 1.5x acorns with dark cups; a calmer jerkin leather; poke-throughs 21 -> 0 (sleeve crown and
       elbow weights, a domed tunic cap, room behind the jerkin's armholes, the knees' blend and room).
v1a/v1b as rendered for R02 are in commit f1d0ca51 (the variants still build, with v2's shared fixes).
Both: linen shirt (collar, cuffs), spruce wool tunic (sleeves, split skirt with an embroidered hem band), brown
leather jerkin (front lacing, panel seams, tooled border, eight hip tabs), bark bracers laced on the inside, wool
trousers with linen leg wraps cross-gartered by two thongs, soft boots with a turned cuff and an antler toggle, a belt
with a brass buckle, a pouch and a hunting knife with an antler grip, an antler clasp at the throat with a cord that
ends in two acorns.

Layers (each its own object, skinned to body B's armature + bone "Cape", so they can become Roblox layers):
  Koszula   linen shirt: collar ring and frilled cuffs
  Spodnie   wool trousers (seat, legs)
  Kaftan    spruce wool tunic: low torso, sleeves with a set-in crown, split skirt
  Kubrak    leather jerkin: open front with lacing, hip tabs
  Buty      boots, leg wraps, cross-garter thongs, toggles
  Pas       belt, buckle, pouch, knife; v1a the quiver's strap; v1b bandolier and hunting bag
  Karwasze  bark bracers with lacing and a leather top band
  Peleryna  cloak (bone "Cape" for its lower part), hood, leaves, antler clasp, cord and acorns
  Kolczan   (v1a) quiver with arrows

Texture: one 1024 atlas painted from each island's stud coordinates (straznik_lasu_kit), AO baked in Cycles (base
layers without the outer layers as occluders), a normal map from the same height functions, metalness and roughness
maps. Roblox layered clothing has colour, normal, metalness and roughness only: `roblox` renders with only those.

CLI: /tmp/bpyenv/bin/python -I tools/postac/stroje/straznik_lasu.py --templates DIR --out DIR [--variant v3|v2|v1a|v1b]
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
import straznik_lasu_kit as K  # noqa: E402
from straznik_lasu_kit import X, Y, Z, C, Piece, Sub, island, rigid, smooth  # noqa: E402

PI = math.pi
G = cialo_b.GROUND
D2R = math.radians

# palette (KARTA.md, direction C "chłodny zmierzch"): greens and browns, muted and cool; brass + rust thread warm
LINEN, CUFF = "#CFC7B6", "#B5AD99"
KAFTAN = "#34453F"  # spruce-grey wool
HEMBAND = "#3B2A1F"
JERK, JERK2 = "#5C4733", "#6B563E"  # jerkin leather
TROUSER = "#4A4136"
WRAP = "#A0977F"
BOOT, BOOT2 = "#32241A", "#3F2E21"
BARK, BARK2, LICHEN = "#5A4E41", "#77695A", "#8A9470"
MOSS, MOSS_D, MOSS_L, OLIVE, EARTH = "#3E4C36", "#2A382C", "#5F6C46", "#585C3A", "#3B2E22"
RUST, BRASS, IRON = "#A2442F", "#B08A4A", "#5E6268"
ANTLER, ANTLER_D = "#CFC0A0", "#7E6C52"
LEAF_COLS = {"leaf_a": "#4C603A", "leaf_b": "#66683F", "leaf_c": "#3A4F33", "leaf_d": "#74543A"}  # v2: muted
# v3: three greens, ochre and a rusty brown (no salmon/pink: leaf_d of v2 read pink under the warm light)
LEAF_COLS3 = {"leaf_a": "#4C603A", "leaf_b": "#5A6638", "leaf_c": "#3A4F33", "leaf_d": "#8A6A2E", "leaf_e": "#6B4A2A"}
LEAF_PICK3 = (("leaf_a", 0.22), ("leaf_b", 0.18), ("leaf_c", 0.22), ("leaf_d", 0.20), ("leaf_e", 0.18))

VARIANTS = {
    # hem z at the back / at the sides by the arms, rows, columns, folds and their depth, hinge of bone "Cape"
    "v1a": dict(hem_back=-0.80, hem_side=-0.32, nrow=11, ncol=27, folds=5, fold=0.12, quiver=True, bag=False,
                hood="round", mantle=False),
    "v1b": dict(hem_back=-0.10, hem_side=0.28, nrow=8, ncol=25, folds=4, fold=0.09, quiver=False, bag=True,
                hood="point", mantle=True),
}
# v2 (chosen v1a + v1b's leafy mantle, three rows): long cloak and quiver, a hood that reads (brown lining on the
# roll, a bigger drop with a lining band), calmer moss, ovate leaves in muted tones, a bigger quiver and clasp
VARIANTS["v2"] = dict(VARIANTS["v1a"], ncol=25, mantle=3, fold=0.17, flare=0.20, roll=1.2, hood_w=40, hood_l=0.58, gap=42,
                     hood_puff=0.14, fringe=1.25, arm_room=0.05, flare_side=0.22, quiver_k=1.3, clasp_k=1.5, calm=True)
# v3 (critic 3.6 on v2): a real hood down on the back (a pointed drop to the shoulder blades, a gathered bulge at the
# nape that rises over the cloak's top, a leaf-trimmed edge), the quiver moved out to the right side, a cloak that
# flares to the hem (wider than the shoulders) with four ragged tongues and the back's centre lowest, irregular bent
# leaves in greens, ochre and rust, a wool lining that reads, the antler clasp 1.5x with three tines, 1.5x acorns with
# dark cups, a quieter jerkin, and the poke-throughs fixed
VARIANTS["v3"] = dict(VARIANTS["v2"], hood="v3", hood_w=46, hood_top=1.86, hood_l=0.66, hood_puff=0.22,
                     mantle_gap=(52, 48, 36), tongues=((0.16, 0.10, 0.17), (0.35, 0.11, 0.21), (0.54, 0.12, 0.21),
                                                     (0.79, 0.12, 0.19)),
                     back_dip=0.04, flare_side=0.68, flare=0.16, nrow=10, quiver_side=True, clasp_k=2.25, acorn_k=1.5,
                     leaves3=True, lining3=True, soft_jerkin=True, v3fix=True)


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


LW0, LL0 = 0.07, 0.24
LEAF_NV = 14  # vertices a leaf (front + back)  # a leaf's painted pattern space (studs): every leaf maps its own shape into it


def islands(variant):
    I = {}
    I["torso"] = island("torso", "woolg", 0.55, collar=True)
    I["skirt"] = island("skirt", "woolg", 1.0, hem=True)
    I["sleeve"] = island("sleeve", "woolg", 1.0, sleeve=True)
    I["lining"] = island("lining", "lining", 0.3, shared=True)
    I["collar"] = island("collar", "linen", 1.1, edges="t", stitch="t")
    I["cuff"] = island("cuff", "linen", 1.1, edges="b", stitch="b", frill=True, base=CUFF)
    I["linen_in"] = island("linen_in", "linen", 0.3, shared=True, dark=True)
    I["seat"] = island("seat", "wool", 0.4)
    I["leg"] = island("leg", "wool", 0.7)
    I["wrap"] = island("wrap", "wrap", 1.1)
    I["boot"] = island("boot", "leather", 0.9, base=BOOT, base2=BOOT2, creases=True, edges="", mud="foot")
    I["shaft"] = island("shaft", "leather", 0.9, base=BOOT, base2=BOOT2, creases=True, edges="t", mud="shaft",
                        seam_back=True)
    I["bootcuff"] = island("bootcuff", "suede", 1.1)
    I["sole"] = island("sole", "sole", 0.5)
    I["leather_in"] = island("leather_in", "leather", 0.25, shared=True, base="#2A1E16", base2="#33261C", edges="")
    I["jerk"] = island("jerk", "jerkin", 1.25, soft=VARIANTS[variant].get("soft_jerkin", False))
    I["tab"] = island("tab", "leather", 1.3, base=JERK, base2=JERK2, edges="lrb", stitch="lrb", leaf_tool=True)
    I["lace"] = island("lace", "leather", 0.8, shared=True, base="#3A2A1E", base2="#4A3626", edges="")
    I["belt"] = island("belt", "leather", 1.3, base="#3B2A1F", base2="#4B3626", edges="lr", stitch="lr", studs=True)
    I["strap"] = island("strap", "leather", 1.1, shared=True, base="#4A3A2B", base2="#5A4836", edges="lr", stitch="lr")
    I["pouch"] = island("pouch", "leather", 1.3, base="#5F5242", base2="#6A5B47", edges="", seam_back=True,
                        shared=True)
    I["flap"] = island("flap", "leather", 1.4, base="#3B2A1F", base2="#4B3626", edges="lrt", stitch="lrt",
                       shared=True, leaf_tool=True)
    I["sheath"] = island("sheath", "leather", 1.4, base="#2E2119", base2="#3E2D20", edges="", tool=True)
    I["brass"] = island("brass", "brass", 1.2, shared=True)
    I["iron"] = island("iron", "iron", 1.0, shared=True)
    I["steel_s"] = island("steel_s", "steel", 1.0, shared=True)
    I["bark"] = island("bark", "bark", 1.3)
    I["bark_in"] = island("bark_in", "leather", 0.25, shared=True, base="#3A2E24", base2="#45372A", edges="")
    calm = VARIANTS[variant].get("calm", False)
    v3 = VARIANTS[variant].get("lining3", False)
    I["cloak"] = island("cloak", "moss", 1.0, calm=calm)
    I["cloak_in"] = island("cloak_in", "cloak_in", 0.5 if v3 else 0.35, v3=v3)
    I["hood"] = island("hood", "moss", 1.3 if v3 else 1.15, hood=True, lined=calm, calm=calm, v3=v3)
    I["roll"] = island("roll", "moss", 1.0, roll=True, lined=calm, calm=calm)
    for k, c in (LEAF_COLS3 if VARIANTS[variant].get("leaves3") else LEAF_COLS).items():
        I[k] = island(k, "leaf", 2.0, shared=True, norot=True, base=c)
        I[k].lo, I[k].hi = [0.0, 0.0], [2 * LW0, LL0]
        I[k].gb = [0.0, 2 * LW0, 0.0, LL0]
    I["leaf_back"] = island("leaf_back", "leaf", 1.0, shared=True, norot=True,
                            base="#55593A" if VARIANTS[variant].get("leaves3") else "#6B6B4A", back=True)
    I["leaf_back"].lo, I["leaf_back"].hi = [0.0, 0.0], [2 * LW0, LL0]
    I["leaf_back"].gb = [0.0, 2 * LW0, 0.0, LL0]
    I["antler"] = island("antler", "antler", 1.9 if v3 else 1.6, grain=v3)
    I["acorn_cup"] = island("acorn_cup", "acorn", 1.5, shared=True, cup=True, v3=v3)
    I["acorn_nut"] = island("acorn_nut", "acorn", 1.5, shared=True, v3=v3)
    I["cord"] = island("cord", "cord", 1.2, shared=True)
    I["grip"] = island("grip", "antler", 1.2, shared=True, grip=True)
    if VARIANTS[variant]["quiver"]:
        I["quiver"] = island("quiver", "leather", 1.3, base="#4E3B2A", base2="#5E4A36", edges="", seam_back=True,
                             leaf_tool=True, tool=True)
        I["shaft_w"] = island("shaft_w", "wood", 1.0, shared=True)
        I["fletch"] = island("fletch", "feather", 2.0, shared=True, norot=True)
        I["fletch"].lo, I["fletch"].hi = [0.0, 0.0], [0.06, 0.16]
        I["fletch"].gb = [0.0, 0.06, 0.0, 0.16]
        I["fletch2"] = island("fletch2", "feather", 2.0, shared=True, norot=True, dark=True)
        I["fletch2"].lo, I["fletch2"].hi = [0.0, 0.0], [0.06, 0.16]
        I["fletch2"].gb = [0.0, 0.06, 0.0, 0.16]
    if VARIANTS[variant]["bag"]:
        I["bag"] = island("bag", "leather", 1.3, base="#5A4A38", base2="#6A5844", edges="", seam_back=True)
        I["bag_flap"] = island("bag_flap", "leather", 1.5, base="#3E2E21", base2="#4E3A2A", edges="lrb",
                               stitch="lrb", leaf_tool=True)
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


def leaf(sub, base, down, out, length, width, isl, back, curl=0.25, twist=0.0, ovate=True, spin=0.0, bend=0.0):
    """A double-sided leaf. ovate (v2): base, two points at 0.28 and two at 0.62 of the length (widest above the
    middle), the tip and a raised midrib point, fanned round the midrib (6 + 6 triangles); else the v1 diamond (4 + 4).
    `down` = the leaf's direction, `out` = its front's normal (roughly). v3: spin = a turn in the leaf's plane (round
    `out`), bend = the outer half folded round the midrib point (a card in two segments; > 0 curls the tip outwards)."""
    d = down.normalized()
    if spin:
        d = (Matrix.Rotation(spin, 3, out.normalized()) @ d).normalized()
    s = d.cross(out).normalized()
    if twist:
        s = (s * math.cos(twist) + out * math.sin(twist)).normalized()
    n = s.cross(d).normalized()
    if n.dot(out) < 0:
        n = -n
    t = 0.005
    if not ovate:
        mid = base + d * (length * 0.45)
        pl = mid + s * (width * 0.5) - n * (width * 0.12 * curl)
        pr = mid - s * (width * 0.5) - n * (width * 0.12 * curl)
        pc = mid + n * (width * 0.10 * curl)
        tip = base + d * length - n * (length * 0.06 * curl)
        pts = [base, pl, pr, pc, tip]
        uvs = {0: (LW0, 0.0), 1: (LW0 * 2, LL0 * 0.45), 2: (0.0, LL0 * 0.45), 3: (LW0, LL0 * 0.45), 4: (LW0, LL0)}
        tris = ((0, 3, 1), (0, 2, 3), (1, 3, 4), (3, 2, 4))
    else:
        def at(f, w):
            return base + d * (length * f) + s * (width * 0.5 * w) - n * (width * 0.14 * curl * abs(w))
        pts = [base, at(0.28, 0.78), at(0.62, 1.0), base + d * length - n * (length * 0.07 * curl), at(0.62, -1.0),
               at(0.28, -0.78), base + d * (length * 0.45) + n * (width * 0.10 * curl)]
        uvs = {0: (LW0, 0.0), 1: (LW0 * 1.78, LL0 * 0.28), 2: (LW0 * 2, LL0 * 0.62), 3: (LW0, LL0),
               4: (0.0, LL0 * 0.62), 5: (LW0 * 0.22, LL0 * 0.28), 6: (LW0, LL0 * 0.45)}
        tris = ((0, 6, 1), (1, 6, 2), (2, 6, 3), (3, 6, 4), (4, 6, 5), (5, 6, 0))
        if bend:
            hinge = base + d * (length * 0.45)
            R = Matrix.Rotation(bend, 3, s)
            for k in (2, 3, 4):
                pts[k] = hinge + R @ (pts[k] - hinge)
    f = sub.verts(pts)
    b = sub.verts([p - n * t for p in pts])
    for tri in tris:
        sub.face([f[k] for k in tri], [uvs[k] for k in tri], isl)
        sub.face([b[k] for k in reversed(tri)], [uvs[k] for k in reversed(tri)], back)
    return len(pts) * 2


# ---------------------------------------------------------------------------------------------------------------
# tunic (Kaftan)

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
    prof = [(0.235, 0.166), (0.19, 0.175), (0.15, 0.188), (0.115, 0.202)]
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
    prof = [(1.875, 0.322, 0.288), (1.925, 0.300, 0.268), (1.972, 0.306, 0.274)]
    rows = [K.ring(Vector((0, 0.01, z)), X, Y, a, b, 2.0, 16) for z, a, b in prof]
    K.shell(s, rows, 0.014, I["collar"], I["linen_in"], lambda p: Vector((p.x, p.y, 0)).normalized(), closed=True)
    return s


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


def buckle(sub, c, fwd, up, w, h, I, r=0.011):
    side = up.cross(fwd).normalized()
    pts = []
    for i in range(8):
        t = 2 * PI * i / 8 + PI / 8
        x, y = K.se(t, w / 2, h / 2, 3.5)
        pts.append(c + fwd * 0.012 + side * x + up * y)
    K.tube(sub, pts, r, I["brass"], count=3, closed_path=True, up=fwd, metal=True)
    K.tube(sub, [c + fwd * 0.02 - side * (w * 0.45), c + fwd * 0.03 + side * (w * 0.2)], r * 0.8, I["brass"], count=3,
           metal=True)


def antler_tine(sub, pts, r0, r1, I, count=5):
    n = len(pts)
    rad = [r0 + (r1 - r0) * (k / (n - 1)) ** 0.9 for k in range(n)]
    K.tube(sub, pts, rad, I["antler"], count=count)


def build_boot_left(I):
    a = ANK
    cx = a.x + 0.01
    foot = Sub()
    rings = []
    for y, zb, zs, zt, w in cialo_b.BOOT_SECTIONS:
        rings.append(cialo_b.boot_section(cx, a.y + y * 1.05 + (0.012 if y > 0 else -0.012), G + zb - 0.004,
                                          G + zs + 0.004, G + zt + 0.035, w + 0.032))
    idx, us, vs = foot.grid(rings, I["boot"], closed=False)
    # close the ring (the sections are open polylines from one sole lip round the top to the other): a bottom strip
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
    # the sole faces: from the cross-section's first three and last three points (the lip and the bottom)
    for fi in range(len(foot.faces)):
        if foot.isl[fi] is I["boot"]:
            c = sum((foot.co[q] for q in foot.faces[fi]), Vector()) / len(foot.faces[fi])
            if c.z < G + 0.075 + (0.06 if c.y - a.y > 0.0 else 0.0):
                foot.isl[fi] = I["sole"]
    relabel(foot, 0, I["boot"], I["boot"], lambda u, v: False)
    shaft = Sub()
    sc = Vector((a.x, a.y + 0.025, 0))
    prof = [(G + 0.20, 0.248, 0.265), (a.z + 0.05, 0.278, 0.288), (a.z + 0.14, 0.308, 0.315),
            (a.z + 0.25, 0.318, 0.324), (a.z + 0.33, 0.312, 0.318)]
    rows = [K.ring(Vector((sc.x, sc.y, z)), X, Y, hx, hy, 2.1, 12) for z, hx, hy in prof]
    shaft.grid(rows, I["shaft"])
    cuff = Sub()
    rows = []
    for k in range(4):
        f = k / 3
        rows.append([])
        for i in range(12):
            t = 2 * PI * i / 12 + PI / 12
            r = 0.338 + 0.026 * f
            z = a.z + 0.36 - 0.17 * f + (0.03 * abs(math.sin(3 * t)) * f ** 3)
            x, y = K.se(t, r, r + 0.008, 2.1)
            rows[-1].append(Vector((sc.x + x, sc.y + y, z)))
    rows.reverse()
    K.shell(cuff, rows, 0.018, I["bootcuff"], I["leather_in"], lambda p: Vector((p.x - sc.x, p.y - sc.y, 0)).normalized(),
            closed=True)
    # an antler toggle and its loop on the outside of the cuff
    tg = Sub()
    oc = Vector((sc.x + 0.37, sc.y - 0.04, a.z + 0.27))
    antler_tine(tg, [oc + Vector((0.0, 0.07, 0.025)), oc + Vector((0.012, 0.0, 0.0)), oc + Vector((0.0, -0.075, -0.02))],
                0.026, 0.016, I, count=5)
    K.tube(tg, [oc + Vector((-0.01, 0.0, 0.0)), oc + Vector((-0.005, 0.0, -0.09))], 0.010, I["cord"], count=3)
    return shaft, cuff, foot, tg


def build_wraps_left(I):
    c = Vector((0.34, 0.016, 0))
    s = Sub()
    prof = [(-1.67, 0.250), (-1.52, 0.264), (-1.38, 0.284), (-1.26, 0.294), (-1.16, 0.298), (-1.10, 0.296)]
    rows = []
    for k, (z, r) in enumerate(prof):
        rows.append(K.ring(Vector((c.x, c.y, z)), X, Y, r, r + 0.006, 2.0, 12,
                           mod=lambda t, k=k: 1 + 0.025 * math.sin(3 * t + k * 1.3)))
    idx, us, vs = s.grid(rows, I["wrap"])
    # the top edge rolls over (a small lip)
    top = K.ring(Vector((c.x, c.y, -1.085)), X, Y, 0.284, 0.29, 2.0, 12)
    rows2 = [rows[-1], top]
    s.grid(rows2, I["wrap"], v0=vs[-1], gb=False)
    # two thongs cross-gartering the wraps (helices both ways), a knot at the top outside
    th = Sub()
    for sgn in (1, -1):
        path, nrm = [], []
        for i in range(19):
            f = i / 18
            z = -1.60 + 0.46 * f
            t = sgn * (2 * PI * 1.25 * f) + 0.2
            r = float(np.interp(z, [q[0] for q in prof], [q[1] for q in prof])) + 0.010
            x, y = math.cos(t) * r, math.sin(t) * (r + 0.006)
            path.append(Vector((c.x + x, c.y + y, z)))
            nrm.append(Vector((x, y, 0)).normalized())
        K.ribbon(th, path, nrm, 0.032, 0.008, I["lace"], I["leather_in"], inner=False)
    kp = Vector((c.x + 0.30, c.y - 0.02, -1.13))
    K.blob(th, kp, (0.03, 0.035, 0.03), I["lace"], nu=6, nv=3)
    for dz, dy in ((-0.12, 0.02), (-0.15, -0.025)):
        K.tube(th, [kp, kp + Vector((0.012, dy * 0.5, dz * 0.5)), kp + Vector((0.006, dy, dz))], [0.011, 0.009, 0.006],
               I["lace"], count=3, caps=False)
    return s, th


# ---------------------------------------------------------------------------------------------------------------
# jerkin (Kubrak)

JERK_Z = [0.30, 0.42, 0.62, 0.95, 1.26, 1.47, 1.625, 1.745, 1.835]
JERK_OFF = 0.042


def jerk_gap(z):
    """Half-angle (superellipse parameter) of the front opening: a lacing gap below, a V at the neck."""
    return 0.10 + 0.46 * smooth(1.10, 1.835, z)


JERK_BULGE = [0.0]  # v3: set to the armhole bulge (studs) before building the jerkin


def jerk_ring(z, n=25):
    a, b, cy = torso_dims(z)
    g = jerk_gap(z)
    k = 1.0 + 0.012 * math.sin(z * 7)
    pts = K.ring(Vector((0, cy, z)), X, Y, (a + JERK_OFF) * k, (b + JERK_OFF) * k, EXP, n, t0=-PI / 2 + g,
                 t1=3 * PI / 2 - g)
    if JERK_BULGE[0]:
        # v3: a little more room behind the armholes (the arm's back no longer slips out there in a running swing)
        out = []
        for q in pts:
            e = JERK_BULGE[0] * smooth(0.66, 0.80, abs(q.x)) * smooth(0.0, 0.2, q.y) * math.exp(-((z - 1.22) / 0.14) ** 2)
            out.append(q + Vector((q.x, q.y, 0)).normalized() * e)
        pts = out
    return pts


def build_jerkin(I):
    s = Sub()
    rows = [jerk_ring(z) for z in JERK_Z]
    io, us, vs, ii = K.shell(s, rows, 0.028, I["jerk"], I["leather_in"], lambda p: Vector((p.x, p.y, 0)).normalized())
    I["jerk"].params["L"] = us[-1]
    I["jerk"].params["vs"] = vs
    # the lacing: an X of thongs across the gap between the front edges, seven pairs of eyelets
    lace = Sub()
    zs = [0.50 + (1.40 - 0.50) * k / 6 for k in range(7)]
    left = [jerk_ring(z, 25)[0] for z in zs]
    right = [jerk_ring(z, 25)[-1] for z in zs]
    I["jerk"].params["eyelets"] = zs
    for k in range(6):
        for a, b in ((left[k], right[k + 1]), (right[k], left[k + 1])):
            a2 = a + Vector((0, -0.012, 0))
            b2 = b + Vector((0, -0.012, 0))
            m = (a2 + b2) / 2 + Vector((0, -0.006, 0))
            K.tube(lace, [a2, m, b2], 0.011, I["lace"], count=3, caps=False)
    # the bow at the top: two loops and two ends hanging
    top = (left[-1] + right[-1]) / 2 + Vector((0, -0.03, 0))
    K.blob(lace, top, (0.03, 0.022, 0.026), I["lace"], nu=6, nv=3)
    for e in (-1, 1):
        K.tube(lace, [top, top + Vector((0.06 * e, -0.01, 0.03)), top + Vector((0.08 * e, -0.012, -0.02)), top],
               0.009, I["lace"], count=3, caps=False)
        K.tube(lace, [top, top + Vector((0.025 * e, -0.012, -0.10)), top + Vector((0.035 * e, -0.012, -0.19))],
               [0.009, 0.008, 0.006], I["lace"], count=3, caps=False)
    return s, lace


def build_tabs_left(I):
    """Four leather tabs (lappets) on the left half under the belt, over the tunic's skirt; rounded bottoms."""
    s = Sub()
    for tc in (-1.18, -0.42, 0.34, 1.10):
        w = 0.34
        rows = []
        for j, z in enumerate((0.36, 0.20, 0.03, -0.12)):
            a, b = skirt_dims(z)
            off = 0.038 + 0.012 * j
            row = []
            for k in range(4):
                f = k / 3
                t = tc + (f - 0.5) * 2 * w
                x, y = K.se(t, a + off, b + off, EXP)
                zz = z
                if j == 3:
                    zz = z + 0.07 * (2 * f - 1) ** 2
                row.append(Vector((x, y, zz)))
            rows.append(row)
        rows.reverse()
        K.shell(s, rows, 0.02, I["tab"], I["leather_in"], lambda p: Vector((p.x, p.y, 0)).normalized())
    return s


# ---------------------------------------------------------------------------------------------------------------
# belt (Pas)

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
    for i in range(26):
        t = 2 * PI * i / 26 + PI / 26
        p, n = belt_point(t)
        path.append(p)
        nrm.append(n)
    K.ribbon(s, path, nrm, 0.15, 0.032, I["belt"], I["leather_in"], closed_path=True, inner=False)
    tf = 1.5 * PI
    fp, fn = belt_point(tf)
    bc = fp + fn * 0.033
    buckle(s, bc, fn, Z, 0.19, 0.19, I, r=0.019)
    K.tube(s, [bc + fn * 0.01 + Vector((0, 0, 0.09)), bc + fn * 0.01 - Vector((0, 0, 0.09))], 0.013, I["brass"],
           count=5, metal=True)
    tail = [bc + Vector((0.02, -0.012, 0.0)), bc + Vector((-0.08, -0.018, 0.0)), bc + Vector((-0.13, -0.02, -0.04)),
            bc + Vector((-0.145, -0.025, -0.12)), bc + Vector((-0.14, -0.03, -0.20))]
    K.ribbon(s, tail, [Vector((0, -1, 0))] * len(tail), 0.115, 0.018, I["belt"], I["leather_in"], rims=True)
    K.blob(s, tail[-1] + Vector((0, -0.012, -0.03)), (0.062, 0.02, 0.04), I["brass"], nu=8, nv=4, metal=True)
    pouch(s, t_of_dir(-0.62, -0.78), 0.19, 0.10, 0.19, I)
    if VARIANTS[variant]["bag"]:
        knife(s, t_of_dir(-0.99, 0.12), I)
    else:
        knife(s, t_of_dir(0.50, -0.86), I, mirror=True)
    # a string of three acorns tied to the belt by the knife (v1b) / by the pouch (v1a)
    tk = t_of_dir(-0.30, -0.95)
    p, n = belt_point(tk)
    F = Vector((n.x, n.y, 0)).normalized()
    top = p + F * 0.04 - Z * 0.06
    for k, (dx, ln) in enumerate(((-0.03, 0.12), (0.02, 0.19), (0.05, 0.10))):
        end = top + Vector((dx, 0, -ln)) + F * 0.012
        K.tube(s, [top, (top + end) / 2 + F * 0.006, end], 0.008, I["cord"], count=3, caps=False)
        acorn(s, end - Z * 0.035 + F * 0.004, -Z, 0.75, I)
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
        rows.append(K.ring(c, R, F, w / 2 * k, d / 2 * (0.6 + 0.4 * k), 2.8, 8))
    idx, us, vs = s.grid(rows, I["pouch"])
    s.cap(idx[0], us, vs[0], top + F * (d / 2) - Z * (h + 0.01), I["pouch"], flip=True)
    s.cap(idx[-1], us, vs[-1], top + F * (d / 2) + Z * 0.005, I["pouch"])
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
    # an antler toggle through a loop instead of a button
    tc = top + F * (d + 0.035) - Z * (h * 0.42)
    antler_tine(s, [tc - R * 0.05 + Z * 0.01, tc, tc + R * 0.05 - Z * 0.012], 0.016, 0.011, I, count=4)
    K.ribbon(s, [p + F * 0.04 + Z * 0.1, p + F * 0.05 - Z * 0.03], [F, F], w * 0.45, 0.012, I["strap"], I["leather_in"])


def knife(s, t, I, mirror=False):
    """A hunting knife in a tooled sheath on a frog strap: antler grip, brass guard and pommel."""
    p, n = belt_point(t)
    F = Vector((n.x, n.y, 0)).normalized()
    sx = 1 if mirror else -1
    D = Vector((0.28 * sx, 0.20, -0.94)).normalized()
    top = p + F * 0.06 - Z * 0.02
    Wd = D.cross(F).normalized()
    path = [top + D * (0.40 * k / 5) for k in range(6)]
    rad = [(0.028, 0.055), (0.028, 0.053), (0.026, 0.048), (0.024, 0.042), (0.020, 0.034), (0.014, 0.022)]
    K.tube(s, path, rad, I["sheath"], count=8, up=F, n_exp=2.6)
    K.tube(s, [top - D * 0.005, top + D * 0.06], (0.034, 0.061), I["brass"], count=8, up=F, n_exp=2.6, metal=True)
    tip = path[-1]
    K.blob(s, tip + D * 0.01, (0.028, 0.019, 0.045), I["brass"], axes=(Wd, F, D), nu=6, nv=3, metal=True)
    g0 = top - D * 0.03
    K.tube(s, [g0 - Wd * 0.07, g0 + Wd * 0.07], 0.016, I["brass"], count=5, metal=True)
    antler_tine(s, [g0 - D * 0.01, g0 - D * 0.08 + F * 0.004, g0 - D * 0.16], 0.030, 0.027, I, count=6)
    K.blob(s, g0 - D * 0.185, (0.036, 0.036, 0.03), I["brass"], axes=(Wd, F, D), nu=7, nv=3, metal=True)
    K.ribbon(s, [p + F * 0.04 + Z * 0.06, top + F * 0.032 + D * 0.03], [F, F], 0.05, 0.012, I["strap"], I["leather_in"])


def acorn(s, c, down, k, I):
    """An acorn hanging along `down` from c: a scaly cup and the nut with a point."""
    ax = axes_n(down)
    K.blob(s, c, (0.034 * k, 0.034 * k, 0.026 * k), I["acorn_cup"], axes=ax, nu=7, nv=3,
           bump=lambda th, ph: 1 + 0.08 * math.sin(5 * th) * math.cos(ph))
    K.blob(s, c + down * (0.03 * k), (0.028 * k, 0.028 * k, 0.04 * k), I["acorn_nut"], axes=ax, nu=7, nv=4)
    K.tube(s, [c - down * (0.02 * k), c - down * (0.045 * k)], 0.006 * k, I["cord"], count=3)


# ---------------------------------------------------------------------------------------------------------------
# bracers of bark (Karwasze)


def build_bracer_left(I):
    s = Sub()
    prof = [(0.25, 0.214), (0.30, 0.216), (0.44, 0.230), (0.57, 0.246), (0.645, 0.262)]
    T0 = 2.30
    rows = [K.ring(Vector((AX, 0, z)), X, Y, r, r + 0.01, 2.3, 11, t0=-T0, t1=T0,
                   mod=lambda t: 1 + 0.035 * abs(math.sin(3.4 * t + 0.4))) for z, r in prof]
    K.shell(s, rows, 0.026, I["bark"], I["bark_in"], lambda p: Vector((p.x - AX, p.y, 0)).normalized())
    # a leather band round the top and the bottom
    for z, r in ((0.655, 0.272), (0.255, 0.226)):
        path, nrm = [], []
        for i in range(12):
            t = 2 * PI * i / 12
            x, y = K.se(t, r, r + 0.01, 2.2)
            path.append(Vector((AX + x, y, z)))
            nrm.append(Vector((x, y, 0)).normalized())
        K.ribbon(s, path, nrm, 0.04, 0.012, I["strap"], I["leather_in"], closed_path=True, inner=False)
    # lacing across the open inner side: a zigzag thong
    zs = [0.30 + 0.07 * k for k in range(6)]
    pts = []
    for k, z in enumerate(zs):
        r = float(np.interp(z, [q[0] for q in prof], [q[1] for q in prof])) + 0.012
        t = T0 if k % 2 == 0 else -T0
        x, y = K.se(t, r, r + 0.01, 2.3)
        pts.append(Vector((AX + x, y, z)))
    K.tube(s, pts, 0.010, I["lace"], count=3)
    return s


# ---------------------------------------------------------------------------------------------------------------
# cloak, hood, leaves, clasp (Peleryna)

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


def build_cloak(I, hull, cfg):
    s = Sub()
    ncol, nrow = cfg["ncol"], cfg["nrow"]
    rows = []
    prev = None
    for j in range(nrow):
        f = j / (nrow - 1)
        phs, zs, rs = [], [], []
        for i in range(ncol):
            u = i / (ncol - 1)
            ph = cloak_phi(f, u)
            rt, zt = neck_line(hull, ph)
            zb = cfg["hem_side"] + (cfg["hem_back"] - cfg["hem_side"]) * math.sin(PI * u) ** 0.6
            zb -= cfg.get("back_dip", 0.0) * math.exp(-((u - 0.5) / 0.2) ** 2)
            z = zt - 0.02 + (zb - (zt - 0.02)) * f
            z += hem_tongue(cfg, u) * f ** 5
            phs.append(ph)
            zs.append(z)
            rs.append(hull_r(hull, ph, z) + 0.05 + cfg.get("arm_room", 0.0) * abs(math.cos(ph)))
        rs = [max(rs[k] - 0.55 * abs(phs[i] - phs[k]) for k in range(ncol)) for i in range(ncol)]
        row, base = [], []
        for i in range(ncol):
            u = i / (ncol - 1)
            ph, z, r = phs[i], zs[i], rs[i]
            if prev is not None:
                r = max(r, prev[i][0] - 0.25 * (prev[i][1] - z))
            base.append((r, z))
            fold = math.cos(2 * PI * cfg["folds"] * (u - 0.5))
            ro = r + (cfg.get("flare", 0.10) + cfg.get("flare_side", 0.0) * abs(math.cos(ph))) * f ** 1.2 + cfg["fold"] * (0.5 + 0.5 * fold) * f ** 1.1
            if j == 0:
                ro = max(neck_line(hull, ph)[0], rs[i])
            if j == nrow - 1 and "tongues" in cfg:
                z = z - 0.03 * math.sin(13.7 * i + 0.4) * math.sin(PI * u)  # v3: a ragged edge, no even teeth
            elif j == nrow - 1:
                # dagged hem: every other column a leaf-shaped point
                z = z - (0.10 if i % 2 == 0 else -0.015) * (0.6 + 0.4 * math.sin(PI * u))
            row.append(Vector((math.cos(ph) * ro, math.sin(ph) * ro, z)))
        prev = base
        rows.append(row)
    rows.reverse()  # hem first: v grows upwards
    if "tongues" in cfg:
        hem = rows[0]  # (reversed: hem first)
        n = len(hem)
        zc = min(hem[i].z for i in range(n) if abs(i / (n - 1) - 0.5) < 0.06)
        zs = [hem[i].z for i in range(n) if 0.30 <= abs(i / (n - 1) - 0.5) <= 0.42]  # the back's outer edges
        MEAS["rabek"] = {"srodek_tylu_z": round(zc, 3), "boki_tylu_z_srednio": round(sum(zs) / len(zs), 3),
                         "srodek_nizej_o": round(sum(zs) / len(zs) - zc, 3), "jezyki": len(cfg["tongues"])}
    io, us, vs, ii = K.shell(s, rows, 0.02, I["cloak"], I["cloak_in"], lambda p: Vector((p.x, p.y, 0.2)).normalized())
    I["cloak"].params["nfaces"] = len(s.faces)
    I["cloak"].params["folds"] = cfg["folds"]
    I["cloak"].params["us"] = us
    rows.reverse()
    return s, rows


def cape_w(p):
    """Above the waist the cloak goes with the chest; below, it hangs from bone "Cape" (a hinge across the back at
    the waist: the game's Logic/ClothSway pitches it); the strips behind the arms go with the arms."""
    ph = math.atan2(p.y, p.x)
    if ph < -PI / 2:
        ph += 2 * PI
    kz = smooth(1.42, 1.18, p.z) * smooth(-0.40, 0.02, p.z)
    kl = 0.95 * smooth(D2R(58), D2R(22), ph) * kz
    kr = 0.95 * smooth(D2R(122), D2R(158), ph) * kz
    c = smooth(0.82, 0.40, p.z)
    rest = 1 - kl - kr
    w = {"Cape": c * rest, "UpperTorso": (1 - c) * rest}
    if kl > 0:
        w["LeftUpperArm"] = kl
    if kr > 0:
        w["RightUpperArm"] = kr
    return w


def surface_pt(bvh, ph, z, off):
    d = Vector((math.cos(ph), math.sin(ph), 0))
    loc, n = ray_out(bvh, Vector((0, 0, z)), d)
    if loc is None:
        return None, None
    return loc + n * off, n


def leaf_isl(I, k):
    return I[("leaf_a", "leaf_b", "leaf_c", "leaf_d", "leaf_a", "leaf_c", "leaf_b")[k % 7]]


def build_leaves_hem(I, rows, cfg, rng):
    """Two rows of leaves along the dagged hem: a fringe hanging past the hem and a staggered row above it."""
    s = Sub()
    nrow = len(rows)
    hem, up = rows[-1], rows[-2]
    up2 = rows[max(0, nrow - 4)]
    n = len(hem)
    k = 0
    for i in range(n):
        a, b = up[i], hem[i]
        d = (b - a)
        base = a + d * 0.55
        out = Vector((base.x, base.y, 0)).normalized()
        L = (0.22 + 0.06 * rng.random()) * cfg.get("fringe", 1.0)
        wd = (0.12 + 0.04 * rng.random()) * (1 + 0.5 * (cfg.get("fringe", 1.0) - 1))
        dd = (d.normalized() + out * 0.15 + Vector((0, 0, -0.3))).normalized()
        leaf(s, base + out * 0.03, dd, out, L, wd, leaf_isl(I, k), I["leaf_back"], twist=float(rng.uniform(-0.3, 0.3)))
        k += 1
    for i in range(n - 1):
        a = (up2[i] + up2[i + 1]) / 2
        b = (up[i] + up[i + 1]) / 2
        base = a + (b - a) * 0.7
        out = Vector((base.x, base.y, 0)).normalized()
        L = 0.19 + 0.05 * rng.random()
        wd = 0.11 + 0.03 * rng.random()
        dd = ((b - a).normalized() + out * 0.10).normalized()
        leaf(s, base + out * 0.035, dd, out, L, wd, leaf_isl(I, k + 3), I["leaf_back"],
             twist=float(rng.uniform(-0.35, 0.35)))
        k += 1
    return s


class LeafPick:
    """v3: leaf colours drawn by weight (greens, ochre, rust), never the same colour twice in a row."""

    def __init__(self, I, rng, table=None):
        table = table or LEAF_PICK3
        self.I, self.rng, self.last = I, rng, None
        self.names = [k for k, _ in table]
        w = np.array([q for _, q in table])
        self.w = w / w.sum()

    def __call__(self):
        while True:
            k = self.names[int(self.rng.choice(len(self.names), p=self.w))]
            if k != self.last:
                self.last = k
                return self.I[k]


def leaf3(s, rng, pick, I, base, dd, out, L, wd, bend=(0.25, 0.65)):
    """v3: one irregular leaf: size +-30 %, turned +-25 deg in its plane, rolled a little, its tip bent."""
    k = float(rng.uniform(0.7, 1.3))
    leaf(s, base, dd, out, L * k, wd * (0.85 + 0.3 * k), pick(), I["leaf_back"], twist=float(rng.uniform(-0.3, 0.3)),
         spin=D2R(float(rng.uniform(-25, 25))), bend=float(rng.uniform(*bend)))


def build_leaves_hem3(I, rows, cfg, rng):
    """v3: the hem's leaves in two staggered, irregular rows (positions jittered along and across the edge), plus a
    third short row at each tongue's point; sizes, turns, bends and colours vary leaf by leaf."""
    s = Sub()
    pick = LeafPick(I, rng)
    nrow = len(rows)
    hem, up, up2 = rows[-1], rows[-2], rows[max(0, nrow - 4)]
    n = len(hem)
    fr = cfg.get("fringe", 1.0)
    for i in range(n):
        u = i / (n - 1)
        # the fringe gathers on the tongues and thins out in the notches between them, so the tongues read
        tg = -hem_tongue(cfg, u) / 0.2
        if 0.12 < u < 0.88 and tg < 0.3 and rng.random() < 0.6:
            continue
        j = min(n - 1, i + 1) if rng.random() < 0.5 else max(0, i - 1)
        t = float(rng.uniform(0.0, 0.45))
        a = up[i].lerp(up[j], t)
        b = hem[i].lerp(hem[j], t)
        d = b - a
        base = a + d * float(rng.uniform(0.45, 0.70))
        out = Vector((base.x, base.y, 0)).normalized()
        dd = (d.normalized() + out * 0.15 + Vector((0, 0, -0.3))).normalized()
        leaf3(s, rng, pick, I, base + out * 0.03, dd, out, 0.24 * fr, 0.14 * fr, (0.30, 0.75))
    for i in range(n - 1):
        if i % 6 == 3:
            continue  # a gap now and then (no even row)
        t = float(rng.uniform(0.25, 0.75))
        a = up2[i].lerp(up2[i + 1], t)
        b = up[i].lerp(up[i + 1], t)
        base = a + (b - a) * float(rng.uniform(0.45, 0.85))
        out = Vector((base.x, base.y, 0)).normalized()
        dd = ((b - a).normalized() + out * 0.10).normalized()
        leaf3(s, rng, pick, I, base + out * 0.035, dd, out, 0.21, 0.125)
    # the tongues' points: the lowest hem column of each tongue gets one more, longer leaf
    for c, _w, _a in cfg.get("tongues", ()):
        i = int(round(c * (n - 1)))
        a, b = up[i], hem[i]
        base = b + (b - a).normalized() * 0.02
        out = Vector((base.x, base.y, 0)).normalized()
        dd = ((b - a).normalized() + Vector((0, 0, -0.5))).normalized()
        leaf3(s, rng, pick, I, base + out * 0.02, dd, out, 0.27 * fr, 0.15 * fr, (0.2, 0.5))
    return s


def build_mantle_leaves(I, cbvh, rng, nrows=4, gap=0.0, v3=False):
    """v1b: four rows (v2: three, over the shoulders and the top of the back) of overlapping leaves over the shoulders and the upper back (a leafy mantle, ghillie-like)."""
    s = Sub()
    k = 0
    pick = LeafPick(I, rng) if v3 else None
    for j, (z, ph0, ph1, n, L) in enumerate(((1.70, -30, 210, 15, 0.30), (1.56, -18, 198, 17, 0.30),
                                               (1.40, -4, 184, 18, 0.28), (1.24, 8, 172, 17, 0.26))[:nrows]):
        if v3:
            ph0, ph1 = ph0 + 8, ph1 - 8  # v3: the shoulders' ends trimmed (a narrower top: the cloak flares down)
        for i in range(n):
            u = (i + 0.5 * (j % 2)) / (n - 1 + 0.5 * (j % 2))
            ph = D2R(ph0 + (ph1 - ph0) * u)
            g = gap[j] if isinstance(gap, (tuple, list)) else gap
            if abs(ph - PI / 2) < D2R(g):
                continue  # v2: the back's centre stays free for the hood's drop
            if pick is not None:
                ph += D2R(float(rng.uniform(-3.0, 3.0)))
            p, nn = surface_pt(cbvh, ph, z + (float(rng.uniform(-0.03, 0.03)) if pick else 0.0), 0.03 + 0.012 * j)
            if p is None:
                continue
            down = (-Z + nn * 0.25).normalized()
            down = (down - nn * down.dot(nn)).normalized()
            if pick is not None:
                leaf3(s, rng, pick, I, p, down, nn, L * 0.95, 0.16, (-0.2, 0.15))
            else:
                leaf(s, p, down, nn, L * (0.85 + 0.3 * rng.random()), 0.15 + 0.04 * rng.random(), leaf_isl(I, k),
                     I["leaf_back"], twist=float(rng.uniform(-0.35, 0.35)))
            k += 1
    return s


def build_hood(I, hull, cbvh, cfg, rng):
    """The hood down: a soft roll round the back of the neck over the cloak's top and a drop of cloth on the back
    (v1a rounded to the shoulder blades, v1b a point with a liripipe tail ending in a leaf tassel)."""
    s = Sub()
    path, rad = [], []
    n = 17
    for i in range(n):
        ph = D2R(-46) + (D2R(226) - D2R(-46)) * i / (n - 1)
        r, z = neck_line(hull, ph)
        back = math.sin(max(0.0, min(PI, ph)))
        path.append(Vector((math.cos(ph) * (r + 0.05 + 0.03 * back), math.sin(ph) * (r + 0.05 + 0.03 * back),
                            z + 0.005 - 0.035 * back)))
        k = 0.65 + 0.35 * back
        big = cfg.get("roll", 1.0)
        rad.append((0.085 * k * big, 0.115 * k * big))
    K.tube(s, path, rad, I["roll"], count=6 if cfg["hood"] == "v3" else 7, up=Z,
           mod=lambda t: 1 + 0.10 * math.sin(3 * t + 0.7))
    drop = Sub()
    if cfg["hood"] == "v3":
        build_hood3(I, cbvh, cfg, rng, drop)
    elif cfg["hood"] == "round":
        rows = []
        hw, hl, puff = cfg.get("hood_w", 36), cfg.get("hood_l", 0.42), cfg.get("hood_puff", 0.06)
        for j in range(5):
            f = j / 4
            row = []
            for k in range(7):
                sx = 2 * k / 6 - 1
                w = D2R(hw) * (1 - 0.45 * f ** 2.2)
                ph = PI / 2 + sx * w
                z = 1.70 - hl * f * (1 - 0.30 * sx * sx)
                p, nn = surface_pt(cbvh, ph, z, 0.025 + puff * math.sin(PI * min(1, f * 1.2)) * math.cos(sx * PI / 2))
                row.append(p)
            rows.append(row)
        rows.reverse()
        K.shell(drop, rows, 0.018, I["hood"], I["cloak_in"], lambda p: Vector((p.x, p.y, 0)).normalized())
        edge = rows[0]
        for k in range(1, 6):
            out = Vector((edge[k].x, edge[k].y, 0)).normalized()
            leaf(drop, edge[k] + out * 0.02 + Z * 0.05, (-Z + out * 0.2).normalized(), out, 0.15, 0.09,
                 leaf_isl(I, k), I["leaf_back"], twist=float(rng.uniform(-0.3, 0.3)))
    else:
        rows = []
        for j in range(6):
            f = j / 5
            row = []
            for k in range(5):
                sx = 2 * k / 4 - 1
                w = D2R(40) * (1 - f) ** 0.85 + D2R(2)
                ph = PI / 2 + sx * w
                z = 1.70 - 0.72 * f
                p, nn = surface_pt(cbvh, ph, z, 0.03 + 0.07 * math.sin(PI * min(1, f * 1.3)) * math.cos(sx * PI / 2))
                row.append(p)
            rows.append(row)
        rows.reverse()
        K.shell(drop, rows, 0.018, I["hood"], I["cloak_in"], lambda p: Vector((p.x, p.y, 0)).normalized())
        tip = (rows[0][1] + rows[0][2] * 2 + rows[0][3]) / 4
        tail = [tip]
        for j in range(1, 6):
            z = tip.z - 0.09 * j
            p, nn = surface_pt(cbvh, PI / 2 + 0.03 * math.sin(j), z, 0.05)
            tail.append(p)
        K.tube(drop, tail, [(0.05 * (1 - 0.12 * j), 0.035 * (1 - 0.12 * j)) for j in range(6)], I["hood"], count=6,
               up=Vector((0, 1, 0)))
        end = tail[-1]
        out = Vector((0, 1, 0))
        for k, sx in enumerate((-0.5, 0.0, 0.5)):
            leaf(drop, end + Vector((0, 0.01, 0.01)), (-Z + X * sx * 0.6 + out * 0.2).normalized(), out, 0.17, 0.10,
                 leaf_isl(I, k + 1), I["leaf_back"])
        K.blob(drop, end, (0.035, 0.03, 0.035), I["cord"], nu=6, nv=3)
    return s, drop


def hood3_point(cbvh, ph, z, off, zcap=1.70):
    """A point `off` out from the cloak at (ph, z); above zcap (the cloak's top at the back) the point rises from the
    cloak's surface at zcap and leans back with the gathered cloth."""
    zq = min(z, zcap)
    p, n = surface_pt(cbvh, ph, zq, 0.0)
    rise = max(0.0, z - zcap)
    return p + n * off + Z * rise + Vector((math.cos(ph), math.sin(ph), 0)) * (0.35 * rise), n


def build_hood3(I, cbvh, cfg, rng, drop):
    """v3: the hood down on the back. A pointed bag of cloth: a gathered bulge at the nape (it stands 0.2+ off the
    cloak and rises over the roll, so its top breaks the cloak's outline from behind), tapering to a point on the
    shoulder blades about 0.6 below the collar; leaves along both edges and a three-leaf tassel at the point."""
    nj, nk = 8, 9
    hw, top, hl, puff = D2R(cfg["hood_w"]), cfg["hood_top"], cfg["hood_l"], cfg["hood_puff"]
    rows = []
    for j in range(nj):
        f = j / (nj - 1)
        w = hw * (1 - f ** 1.6) * (0.9 + 0.3 * math.sin(PI * f)) + D2R(1.5)
        row = []
        for k in range(nk):
            sx = 2 * k / (nk - 1) - 1
            ph = PI / 2 + sx * w
            z = top - hl * f - 0.05 * (1 - sx * sx) * f * (1 - f) * 4  # the middle sags a little (the cloth's weight)
            env = 0.16 + puff * math.exp(-((f - 0.16) / 0.26) ** 2)
            off = 0.035 + env * max(0.0, math.cos(sx * PI / 2)) ** 0.75
            row.append(hood3_point(cbvh, ph, z, off)[0])
        rows.append(row)
    rows.reverse()  # tip first: v grows upwards
    K.shell(drop, rows, 0.022, I["hood"], I["cloak_in"], lambda p: Vector((p.x, p.y, 0.3)).normalized())
    MEAS["kaptur"] = {"gora_z": round(max(q.z for q in rows[-1]), 3), "czubek_z": round(rows[0][nk // 2].z, 3),
                      "kolnierz_z": 1.77, "czubek_pod_kolnierzem": round(1.77 - rows[0][nk // 2].z, 3),
                      "odstep_od_peleryny_max": round(0.035 + 0.16 + puff, 3)}
    pick = LeafPick(I, rng, (("leaf_a", 0.15), ("leaf_b", 0.15), ("leaf_d", 0.4), ("leaf_e", 0.3)))
    rows.reverse()
    # a rolled hem along the hood's outline (it catches the light: the hood's shape reads on the cloak)
    edge = [rows[j][0] for j in range(nj)] + [rows[j][nk - 1] for j in reversed(range(nj - 1))]
    rim = []
    for q in edge:
        o = Vector((q.x, q.y, 0)).normalized()
        rim.append(q + o * 0.012)
    K.tube(drop, rim, (0.03, 0.022), I["roll"], count=4, up=Z, caps=False)
    # leaves along both edges, pointing out and down (a ragged leafy outline), every row but the top
    for j in range(1, nj - 1):
        for e, kk in ((-1, 0), (1, nk - 1)):
            p = rows[j][kk]
            inn = rows[j][kk - e * 2]
            side = (p - inn)
            side.z = 0
            side.normalize()
            out = Vector((p.x, p.y, 0)).normalized()
            dd = (side * 0.8 - Z * 0.7).normalized()
            leaf3(drop, rng, pick, I, p + out * 0.02, dd, (out + side * 0.3).normalized(), 0.24, 0.15, (0.2, 0.5))
    # the tassel at the point
    tip = rows[-1][nk // 2]
    out = Vector((tip.x, tip.y, 0)).normalized()
    side = out.cross(Z).normalized()
    for sx in (-0.55, 0.0, 0.55):
        leaf3(drop, rng, pick, I, tip + out * 0.02, (-Z + side * sx).normalized(), out, 0.26, 0.15, (0.2, 0.45))
    K.blob(drop, tip + out * 0.02, (0.04, 0.035, 0.04), I["cord"], nu=6, nv=3)


def build_clasp(I, cloak_rows, k=1.0, ak=1.0):
    """The antler clasp at the throat: a curved antler toggle with a short tine, cords to both cloak corners, and a
    cord hanging from it down the lacing with two acorns. v3 (k > 2): the bar a little shorter for its thickness,
    three tines (a forked one up to the right, one up to the left), acorns `ak` bigger."""
    s = Sub()
    top = cloak_rows[0]
    lc, rc = top[0], top[-1]
    a, b, cy = torso_dims(1.60)
    zc = 1.60 if k <= 1.0 else 1.52 if k < 2.0 else 1.46
    a, b, cy = torso_dims(zc)
    y0 = cy - (b + JERK_OFF) - 0.065 * min(k, 1.6)
    c = Vector((0.0, y0, zc))
    kb = k * (0.82 if k >= 2.0 else 1.0)  # the bar's length
    yy = 0.012 * k  # v3: depth curve scaled by the thickness only

    def P(x, y, z, kk=kb):
        return c + Vector((x * kk, y * (k if k < 2.0 else 1.0), z * kk))

    pts = [P(-0.17, 0.02, 0.025), P(-0.08, -0.005, 0.0), P(0.0, -0.012, -0.01), P(0.08, -0.005, 0.0),
           P(0.16, 0.025, 0.035)]
    antler_tine(s, pts, 0.034 * k, 0.018 * k, I, count=6)
    if k < 2.0:
        antler_tine(s, [c + Vector((0.05, -0.008, 0.0)) * k, c + Vector((0.09, -0.03, 0.06)) * k,
                        c + Vector((0.10, -0.04, 0.12)) * k], 0.018 * k, 0.009 * k, I, count=4)
    else:
        f = Vector((0, -1, 0))
        # tine 1 up to the right of centre, forking near its end; tine 2 up to the left, shorter and curved
        t1 = [P(0.05, 0, 0) + f * yy, P(0.075, 0, 0.065) + f * (yy * 2.2), P(0.085, 0, 0.13) + f * (yy * 3)]
        antler_tine(s, t1, 0.021 * k, 0.011 * k, I, count=5)
        fk = t1[1].lerp(t1[2], 0.4)
        antler_tine(s, [fk, fk + Vector((0.045, -0.01, 0.035)) * kb, fk + Vector((0.075, -0.016, 0.05)) * kb],
                    0.012 * k, 0.006 * k, I, count=4)
        antler_tine(s, [P(-0.09, 0, 0.005) + f * yy, P(-0.115, 0, 0.06) + f * (yy * 2), P(-0.10, 0, 0.10) + f * (yy * 2.6)],
                    0.017 * k, 0.008 * k, I, count=4)
    K.blob(s, pts[0] + Vector((-0.012, 0, -0.005)) * kb, (0.038 * k, 0.032 * k, 0.036 * k), I["antler"], nu=6, nv=3,
           bump=lambda th, ph: 1 + 0.15 * math.sin(4 * th))
    for e, corner in ((1, lc), (-1, rc)):
        q = c + Vector((0.11 * e, 0.005, 0.0))
        mid = (q + corner) / 2 + Vector((0, -0.04, -0.02))
        K.tube(s, [q, mid, corner + Vector((0, -0.01, -0.02))], 0.013, I["cord"], count=4, caps=False)
    hang = c + Vector((0.0, -0.01, -0.03))
    for dx, ln in ((-0.035, 0.30), (0.04, 0.40)):
        if ak > 1.0:
            dx, ln = dx * 1.6, ln * 0.9
        pts = [hang, hang + Vector((dx * 0.5, -0.025, -ln * 0.5)), hang + Vector((dx, -0.02, -ln))]
        K.tube(s, pts, 0.010, I["cord"], count=3, caps=False)
        acorn(s, pts[-1] - Z * (0.04 * ak), -Z, ak, I)
    return s


# ---------------------------------------------------------------------------------------------------------------
# quiver (Kolczan, v1a), bag and bandolier (v1b)


def build_quiver(I, bvh, k=1.0, side=False):
    """v2 (k 1.3): 30 % thicker, longer, nine arrows with longer pale fletching. v3 (side): steeper and out on the
    right shoulder blade, clear of the hood (the fletching over the right shoulder)."""
    s = Sub()
    B, T = Vector((0.24, 0.0, 0.88)), Vector((-0.52, 0.0, 1.70))
    if k > 1.0:
        B, T = Vector((-0.12, 0.0, 0.86)), Vector((-0.62, 0.0, 1.76))
    if side:
        B, T = Vector((-0.44, 0.0, 0.84)), Vector((-0.80, 0.0, 1.78))
    ax = (T - B).normalized()
    # the axis rides over the back (cloak, hood): the farthest surface under it plus the radius
    pts = []
    for j in range(6):
        q = B + (T - B) * (j / 5)
        loc, n = ray_out(bvh, Vector((q.x, 0.0, q.z)), Y)
        pts.append(loc.y if loc else 0.6)
    yb = max(pts) + 0.11 * k
    path = [Vector((B.x + (T.x - B.x) * j / 5, yb + 0.02 * math.sin(PI * j / 5), B.z + (T.z - B.z) * j / 5))
            for j in range(6)]
    rad = [(a * k, b * k) for a, b in ((0.085, 0.12), (0.10, 0.135), (0.104, 0.138), (0.104, 0.138), (0.102, 0.135),
                                       (0.10, 0.132))]
    up = Vector((0, 1, 0))
    K.tube(s, path, rad, I["quiver"], count=10, up=up, n_exp=2.3, caps=False)
    # bottom: a wooden (bark) cap; top: a brass band and a leather rim
    bot = path[0] - ax * 0.03
    K.blob(s, bot, (0.09 * k, 0.125 * k, 0.06), I["bark"], axes=(up, ax.cross(up).normalized(), ax), nu=10, nv=3)
    for kr, r in ((5, 0.012), (1, 0.010)):
        T_, N_, B_ = K.frames(path, up)
        a0, b0 = rad[kr]
        ring = [path[kr] + N_[kr] * ((a0 + 0.008) * math.cos(2 * PI * i / 12)) + B_[kr] * ((b0 + 0.008) * math.sin(
            2 * PI * i / 12)) for i in range(12)]
        K.tube(s, ring, r, I["brass"], count=3, closed_path=True, up=ax, metal=True)
    # arrows: shafts from inside the quiver past its mouth, fletching (two crossed double-sided vanes), nocks
    T_, N_, B_ = K.frames(path, up)
    mouth = path[-1]
    rng = np.random.default_rng(9)
    arrows = ((-0.05, -0.06), (0.03, -0.07), (0.06, 0.02), (-0.02, 0.05), (-0.065, 0.0), (0.02, 0.0), (0.045, 0.07))
    if k > 1.0:
        arrows = arrows + ((-0.04, 0.09), (0.075, -0.04))
    fl = 1.25 if k > 1.0 else 1.0
    for kk, (a, b) in enumerate(arrows):
        a, b = a * k, b * k
        d = (ax + N_[-1] * (a * 0.5) + B_[-1] * (b * 0.5)).normalized()
        p0 = mouth + N_[-1] * a + B_[-1] * b - ax * 0.10
        ln = (0.36 + 0.04 * rng.random()) * (1.12 if k > 1.0 else 1.0)
        p1 = p0 + d * ln
        K.tube(s, [p0, p1], 0.011, I["shaft_w"], count=3, caps=False)
        isl = I["fletch"] if kk % 3 else I["fletch2"]
        for rot in (0.0, PI / 2):
            side = (N_[-1] * math.cos(rot + 0.4 * kk) + B_[-1] * math.sin(rot + 0.4 * kk)).normalized()
            side = (side - d * side.dot(d)).normalized()
            q0, q1 = p1 - d * (0.20 * fl), p1 - d * 0.03
            vane = [q0, q1, q1 + side * (0.035 * fl), q0 + side * (0.055 * fl) - d * 0.0]
            nv = d.cross(side).normalized()
            vb = [v - nv * 0.003 for v in vane]
            f = s.verts(vane + vb)
            uv = [(0.0, 0.0), (0.0, 0.16), (0.04, 0.15), (0.06, 0.02)]
            s.face([f[0], f[1], f[2], f[3]], uv, isl)
            s.face([f[7], f[6], f[5], f[4]], list(reversed(uv)), isl)
        K.blob(s, p1 + d * 0.012, (0.016, 0.016, 0.016), I["shaft_w"], axes=axes_n(d), nu=4, nv=2)
    return s, path, rad


def build_bandolier(I, bvh, end_left_hip):
    """A strap from over the right shoulder across the chest to the left hip: rays from far outside in, so it lies
    on the outermost surface of `bvh`; returns the sub and its path."""
    s = Sub()
    A = Vector((-0.52, 0.05, 1.86))
    Bp = end_left_hip
    path, nrm = [], []
    for k in range(16):
        f = k / 15
        q = A + (Bp - A) * f
        d = Vector((0.0, -1.0, 0.25 * (1 - f)))
        loc, n = ray_out(bvh, Vector((q.x, 0.0, q.z)), d)
        if loc is None:
            continue
        path.append(loc + n * 0.016)
        nrm.append(n)
    # over the shoulder: from the front top point back over the trapezius
    top = []
    for k in range(1, 4):
        ang = PI / 2 * k / 3
        d = Vector((0.0, -math.cos(ang), math.sin(ang)))
        loc, n = ray_out(bvh, Vector((A.x, 0.0, 1.55)), d)
        if loc is not None:
            top.append((loc + n * 0.016, n))
    path = [p for p, _ in reversed(top)] + path
    nrm = [n for _, n in reversed(top)] + nrm
    K.ribbon(s, path, nrm, 0.10, 0.02, I["strap"], I["leather_in"], inner=False)
    return s, path, nrm


def build_bag(I, at, F):
    """A hunting bag: a soft leather body, a flap with a tooled leaf and a leather fringe, an antler toggle."""
    s = Sub()
    R = Z.cross(F).normalized()
    w, h, d = 0.34, 0.30, 0.10
    rows = []
    for zl, k in ((-h, 0.70), (-h + 0.05, 0.95), (-h * 0.5, 1.0), (-0.02, 1.0), (0.0, 0.95)):
        c = at + F * (d / 2) + Z * zl
        rows.append(K.ring(c, R, F, w / 2 * k, d / 2 * (0.6 + 0.4 * k), 3.0, 10))
    idx, us, vs = s.grid(rows, I["bag"])
    s.cap(idx[0], us, vs[0], at + F * (d / 2) - Z * (h + 0.01), I["bag"], flip=True)
    s.cap(idx[-1], us, vs[-1], at + F * (d / 2) + Z * 0.005, I["bag"])
    frow = []
    for j, (fy, fz) in enumerate(((0.0, 0.014), (d * 0.55, 0.022), (d + 0.018, 0.0), (d + 0.026, -h * 0.62))):
        row = []
        for k in range(5):
            x = (k / 4 - 0.5) * (w + 0.03)
            zz = fz
            if j == 3:
                zz += h * 0.22 * (2 * (k / 4 - 0.5)) ** 2
            row.append(at + R * x + F * fy + Z * zz)
        frow.append(row)
    K.shell(s, frow, 0.012, I["bag_flap"], I["leather_in"], lambda q: (F + Z).normalized())
    for k in range(9):
        x = (k / 8 - 0.5) * (w - 0.02)
        q = at + R * x + F * (d + 0.012) - Z * (h - 0.01)
        ln = 0.09 + 0.03 * ((k * 5) % 3) / 2
        K.tube(s, [q, q - Z * ln * 0.5 + F * 0.004, q - Z * ln], [0.010, 0.008, 0.006], I["strap"], count=3,
               caps=False)
    tc = at + F * (d + 0.04) - Z * (h * 0.52)
    antler_tine(s, [tc - R * 0.06 + Z * 0.012, tc, tc + R * 0.06 - Z * 0.01], 0.019, 0.012, I, count=4)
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


def build_outfit(variant):
    cfg = VARIANTS[variant]
    K.reset_islands()
    I = islands(variant)
    rng = np.random.default_rng(4)
    fix = cfg.get("v3fix", False)
    P = {}
    torso = build_torso(I, dome=fix)

    p = P["Koszula"] = Piece("Koszula")
    p.add(build_collar(I), rigid("UpperTorso"))
    both(p, build_cuff_left(I), rigid("LeftLowerArm"))

    p = P["Spodnie"] = Piece("Spodnie")
    seat, leg = build_trousers(I, knee=fix)
    p.add(seat, rigid("LowerTorso"))
    both(p, leg, (leg_w3 if fix else leg_w)("Left"))

    p = P["Kaftan"] = Piece("Kaftan")
    p.add(torso, torso_w)
    skirt = build_skirt_left(I)
    both(p, skirt, skirt_w("Left"))
    sl = build_sleeve_left(I, elbow=fix)
    both(p, sl, (sleeve_w3 if fix else sleeve_w)("Left"))

    p = P["Kubrak"] = Piece("Kubrak")
    JERK_BULGE[0] = 0.04 if fix else 0.0
    jerk, lace = build_jerkin(I)
    p.add(jerk, torso_w)
    p.add(lace, torso_w)
    tabs = build_tabs_left(I)
    both(p, tabs, skirt_w("Left"))

    p = P["Buty"] = Piece("Buty")
    shaft, cuff, foot, tg = build_boot_left(I)
    for sub in (shaft, cuff, tg):
        both(p, sub, boot_w("Left"))
    both(p, foot, rigid("LeftFoot"))
    wraps, thongs = build_wraps_left(I)
    both(p, wraps, rigid("LeftLowerLeg"))
    both(p, thongs, rigid("LeftLowerLeg"))

    p = P["Pas"] = Piece("Pas")
    belt = build_belt(I, variant)
    p.add(belt, rigid("LowerTorso"))

    p = P["Karwasze"] = Piece("Karwasze")
    both(p, build_bracer_left(I), rigid("LeftLowerArm"))

    under = [jerk, sl, sl.mirrored(own=False), belt, skirt, skirt.mirrored(own=False), tabs, tabs.mirrored(own=False)]
    band = None
    if cfg["bag"]:
        # the bandolier runs under the cloak (over the jerkin) to the bag at the left hip
        hip = belt_point(t_of_dir(0.70, -0.72))[0]
        band, bpath, _ = build_bandolier(I, bvh_of(jerk, sl.mirrored(own=False), belt), hip + Vector((0, -0.02, -0.02)))
        bag = build_bag(I, bpath[-1] + Vector((0.0, -0.035, -0.02)), Vector((0.62, -0.78, 0)).normalized())
        P["Pas"].add(band, torso_w)
        P["Pas"].add(bag, rigid("LowerTorso"))
        under.append(band)
    hull = bvh_of(*under)
    p = P["Peleryna"] = Piece("Peleryna")
    cloak, rows = build_cloak(I, hull, cfg)
    p.add(cloak, cape_w)
    cbvh = bvh_of(cloak)
    leaves = (build_leaves_hem3 if cfg.get("leaves3") else build_leaves_hem)(I, rows, cfg, rng)
    # each leaf moves with the cloak under its base (its first vertex)
    _add_leaves(p, leaves)
    mantle = None
    if cfg["mantle"]:
        mantle = build_mantle_leaves(I, cbvh, rng, 4 if cfg["mantle"] is True else cfg["mantle"],
                                     cfg.get("mantle_gap", cfg.get("gap", 0.0)), cfg.get("leaves3", False))
        _add_leaves(p, mantle)
    roll, drop = build_hood(I, hull, cbvh, cfg, rng)
    p.add(roll, rigid("UpperTorso"))
    _add_leaves(p, drop, per_leaf=False)
    p.add(build_clasp(I, rows, cfg.get("clasp_k", 1.0), cfg.get("acorn_k", 1.0)), rigid("UpperTorso"))
    if os.environ.get("SL_TRIS"):
        print("cloak parts:", {k: v.tris() for k, v in (("cloak", cloak), ("hem", leaves), ("mantle", mantle or Sub()),
                                                        ("roll", roll), ("drop", drop))})
    if cfg["quiver"]:
        p = P["Kolczan"] = Piece("Kolczan")
        qv, qpath, qrad = build_quiver(I, bvh_of(*([cloak, drop, roll] + ([mantle] if mantle else []))),
                                       cfg.get("quiver_k", 1.0), cfg.get("quiver_side", False))
        p.add(qv, rigid("UpperTorso"))
        # its strap: over the right shoulder (on the cloak), across the chest, to the belt at the left hip
        hip = belt_point(t_of_dir(0.62, -0.78))[0]
        st, spath, snrm = build_bandolier(I, bvh_of(jerk, belt, cloak, roll, sl.mirrored(own=False)),
                                          hip + Vector((0, -0.03, 0.06)))
        P["Pas"].add(st, torso_w)
        bc = spath[-1]
        buckle(P["Pas"].sub, bc + snrm[-1] * 0.012, snrm[-1], Z, 0.09, 0.09, I, r=0.011)
        P["Pas"].w.extend(torso_w(q) for q in P["Pas"].sub.co[len(P["Pas"].w):])
    return P, I


def _add_leaves(piece, sub, per_leaf=True):
    """Weights per leaf from cape_w at its base (LEAF_NV vertices a leaf, base first); other parts by position."""
    if not per_leaf:
        piece.add(sub, cape_w)
        return
    piece.sub.extend(sub)
    for i in range(0, len(sub.co), LEAF_NV):
        w = cape_w(sub.co[i])
        piece.w.extend([w] * min(LEAF_NV, len(sub.co) - i))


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


def leaf_shape(x, y):
    """Signed distance-ish of a leaf outline in a unit cell: x across (-1..1), y along (0 base, 1 tip)."""
    wy = np.clip(np.sin(PI * np.clip(y, 0, 1)) ** 0.8 * (1 - 0.25 * y), 0, 1)
    return wy - np.abs(x), wy


def leaf_scatter(U, V, cell, seed, density=1.0):
    """Painted leaf appliqués scattered in cells: (mask, edge, vein, cell id noise)."""
    cu, cv = np.floor(U / cell), np.floor(V / cell)
    r1 = K.vnoise(cu * 7.13, cv * 3.71, 1.0, seed)
    r2 = K.vnoise(cu * 2.37, cv * 5.19, 1.0, seed + 1)
    r3 = K.vnoise(cu * 4.11, cv * 1.93, 1.0, seed + 2)
    lu = (U / cell - cu) - 0.5 - (r2 - 0.5) * 0.3
    lv = (V / cell - cv) - 0.5 - (r3 - 0.5) * 0.3
    a = (r1 - 0.5) * 2.4 + PI  # pointing down mostly
    ca, sa = np.cos(a), np.sin(a)
    x = (lu * ca - lv * sa) / 0.22
    y = (lu * sa + lv * ca) / 0.78 + 0.5
    sd, wy = leaf_shape(x, y)
    on = (sd > 0) & (r1 * 0.9 + r2 * 0.1 < 0.55 * density + 0.2)
    edge = on & (sd < 0.12)
    vein = on & ((np.abs(x) < 0.07) | (np.abs(np.mod(y - 1.2 * np.abs(x), 0.22) - 0.11) < 0.018) & (np.abs(x) < wy * 0.8))
    return on, edge, vein, r2


def st_woolg(U, V, isl):
    """The tunic: spruce-grey twill wool, faded patches; the skirt's hem a dark band with a leaf-vine embroidery in
    ochre thread and a rust piping; the sleeve a cuff band at the wrist."""
    p = isl.params
    base = C(KAFTAN)
    n = K.fbm(U, V, 5, 4, 131)
    tw = np.sin(2 * PI * (U + V) / 0.022)
    col = base[None, None, :] * (0.84 + 0.28 * n + 0.05 * tw)[..., None]
    col = K.lerp(col, C("#4C5E52"), K.sstep(0.6, 0.85, K.fbm(U, V, 3, 3, 132)) * 0.35)
    hgt = 0.002 * tw
    g = isl.gb
    if p.get("collar"):
        cv = p["collar_v"]
        band = V > cv - 0.02
        col = np.where(band[..., None], C(HEMBAND) * (0.85 + 0.3 * n[..., None]), col)
    if p.get("sleeve"):
        ve = p.get("v_end", g[2] + 0.05)
        L = p.get("L", g[1] - g[0])
        du = wrapd(U, p["seam_u"], L)
        col = np.where((du < 0.007)[..., None], col * 0.55, col)
        st = (np.abs(du - 0.018) < 0.004) & K.dash(V, 0.03)
        col = np.where(st[..., None], C("#9C9480"), col)
        band = V < ve + 0.06
        col = col * (0.85 + 0.15 * K.sstep(ve, ve + 0.4, V))[..., None]
        col = np.where(band[..., None], C(HEMBAND) * (0.85 + 0.3 * K.fbm(U, V, 30, 3, 133)[..., None]), col)
        st = (np.abs(V - (ve + 0.04)) < 0.005) & K.dash(U, 0.03)
        col = np.where(st[..., None], C(RUST), col)
        hgt = np.where(band, 0.014, hgt)
    if p.get("hem"):
        d = edist(U, V, isl, "blr")
        vb = V - g[2]
        col = col * (1 - 0.18 * K.sstep(0.32, 0.18, vb))[..., None]
        mud = K.sstep(0.55, 0.75, K.fbm(U, V, 9, 4, 137) + 0.35 * K.sstep(0.3, 0.0, vb)) * K.sstep(0.3, 0.05, vb)
        col = K.lerp(col, C("#3A2E24") * (0.8 + 0.3 * n[..., None]), mud * 0.5)
        HB = 0.13
        band = (vb < HB) | (d < 0.03)
        lc = C(HEMBAND) * (0.85 + 0.3 * K.fbm(U, V, 30, 3, 134)[..., None])
        # the vine: a wave with little leaves either side, in faded ochre thread
        wave = 0.065 + 0.025 * np.sin(2 * PI * U / 0.16)
        vine = (vb < HB) & (np.abs(vb - wave) < 0.006)
        ph = np.mod(U / 0.08, 1.0)
        lx = (ph - 0.5) / 0.22
        ly = (vb - wave - np.where(np.mod(np.floor(U / 0.08), 2) == 0, 0.012, -0.034)) / 0.024
        sd, _ = leaf_shape(lx, ly)
        lf = (vb < HB) & (sd > 0)
        thread = C("#B49A62")
        lc = np.where((vine | lf)[..., None], thread * (0.85 + 0.2 * n[..., None]), lc)
        col = np.where(band[..., None], lc, col)
        hgt = np.where(band, 0.012 + 0.004 * (vine | lf), hgt)
        pip = (np.abs(vb - HB - 0.008) < 0.008) & (d > 0.03)
        col = np.where(pip[..., None], C(RUST) * (0.8 + 0.3 * n[..., None]), col)
        hgt = np.where(pip, 0.02, hgt)
        col = wear(col, U, V, isl, "blr", 0.06, "#7A7058", 0.4)
    return np.clip(col, 0, 1), hgt


def st_lining(U, V, isl):
    n = K.fbm(U, V, 8, 3, 9)
    col = C("#4A4034")[None, None, :] * (0.8 + 0.3 * n)[..., None]
    return col, 0.0 * n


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
    col = wear(col, U, V, isl, p.get("edges", ""), 0.05, "#CFC6B2", 0.4)
    return col, hgt


def st_wool(U, V, isl):
    base = C(TROUSER)
    n = K.fbm(U, V, 5, 4, 13)
    tw = np.sin(2 * PI * (U + V) / 0.028)
    col = base[None, None, :] * (0.84 + 0.3 * n + 0.07 * tw)[..., None]
    col = K.lerp(col, C("#3C342B"), K.sstep(0.5, 0.75, K.fbm(U, V, 3, 3, 14)) * 0.4)
    hgt = 0.002 * tw
    L = isl.gb[1] - isl.gb[0]
    for su in (0.0, L * 0.5):
        du = wrapd(U, su, L)
        col = np.where((du < 0.007)[..., None], col * 0.55, col)
        st = (np.abs(du - 0.018) < 0.004) & K.dash(V, 0.03)
        col = np.where(st[..., None], C("#8D8A86"), col)
    return col, hgt


def st_wrap(U, V, isl):
    """Linen leg wraps: strips wound diagonally up the shin, each overlapping the one below (a shadowed lower edge),
    weave, grime from below."""
    n = K.fbm(U, V, 6, 4, 141)
    pitch = 0.085
    s_ = (V + U * 0.28) / pitch
    fr = np.mod(s_, 1.0)
    band = np.floor(s_)
    tone = K.vnoise(band * 3.1, band * 1.7, 1.0, 142)
    weave = 0.5 + 0.25 * (np.sin(2 * PI * U / 0.013) + np.sin(2 * PI * V / 0.013))
    col = C(WRAP)[None, None, :] * (0.80 + 0.18 * tone + 0.12 * n + 0.05 * weave)[..., None]
    col = col * (0.62 + 0.38 * K.sstep(0.0, 0.22, fr))[..., None]  # shadow under the strip above's edge
    col = K.lerp(col, C("#D8D0BC"), K.sstep(0.9, 1.0, fr) * 0.5)  # the strip's rolled top edge catches light
    g = isl.gb
    vb = (V - g[2]) / max(1e-3, g[3] - g[2])
    col = K.lerp(col, C("#5E5040"), K.sstep(0.45, 0.0, vb) * K.sstep(0.3, 0.7, n + 0.2) * 0.6)
    hgt = 0.012 * K.sstep(0.0, 0.25, fr) + 0.0015 * weave
    return np.clip(col, 0, 1), hgt


def st_leather(U, V, isl):
    p = isl.params
    base, base2 = C(p.get("base", "#3B2A1F")), C(p.get("base2", "#3B2A1F"))
    n = K.fbm(U, V, 7, 4, 21)
    grain = K.vnoise(U, V, 110, 22)
    col = K.lerp(base[None, None, :] * np.ones(U.shape + (3,)), base2, n * 0.9)
    col = col * (0.88 + 0.22 * n + 0.07 * grain)[..., None]
    hgt = 0.002 * grain
    sc = np.abs(K.fbm(U, V, p.get("vein_f", 9), 2, 23) - 0.5) < p.get("vein_w", 0.006)
    col = np.where(sc[..., None], col * p.get("vein_c", 1.35), col)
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
    if p.get("leaf_tool") and isl.gb:
        g = isl.gb
        cu, cv = (g[0] + g[1]) / 2, (g[2] + g[3]) / 2
        sz = min(g[1] - g[0], g[3] - g[2]) * 0.36
        sd, wy = leaf_shape((U - cu) / (sz * 0.38), (V - (cv - sz * 0.5)) / sz)
        m = (np.abs(sd) < 0.07) | ((sd > 0) & (np.abs(U - cu) < sz * 0.025))
        col = np.where(m[..., None], col * 0.55, col)
        hgt = np.where(m, hgt - 0.005, hgt + 0.002 * (sd > 0))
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
        col, hgt = stitches(col, hgt, U, V, isl, p["stitch"], 0.02)
    if p.get("studs"):
        g = isl.gb
        L = g[3] - g[2]
        um = (g[0] + g[1]) / 2
        per = L / 20
        cv = (np.round((V - g[2]) / per - 0.5) + 0.5) * per + g[2]
        front = wrapd(cv, g[2] + L * 0.75, L) < L * 0.09
        r = np.sqrt((V - cv) ** 2 + (U - um) ** 2)
        m = (r < 0.024) & ~front
        sh = np.clip(1 - r / 0.024, 0, 1)
        bc = C(BRASS) * (0.65 + 0.6 * sh ** 0.7)[..., None]
        ring = (r >= 0.024) & (r < 0.032) & ~front
        col = np.where(ring[..., None], col * 0.55, col)
        col = np.where(m[..., None], bc, col)
        hgt = np.where(m, hgt + 0.012 * sh ** 0.5, hgt)
    if p.get("mud"):
        g = isl.gb
        vb = (V - g[2]) / max(1e-3, g[3] - g[2])
        n2 = K.fbm(U, V, 7, 4, 27)
        if p["mud"] == "shaft":
            reach = 0.42 + 0.25 * n2
            m = K.sstep(reach, reach - 0.18, vb) * K.sstep(0.35, 0.6, n2 + 0.3 * (1 - vb))
        else:
            m = K.sstep(0.45, 0.7, n2 + 0.25 * K.sstep(0.6, 0.0, np.abs((U - g[0]) / max(1e-3, g[1] - g[0]) - 0.5)))
        mc = K.lerp(C("#4A3E30"), C("#6B5D49"), K.vnoise(U, V, 60, 28))
        col = K.lerp(col, mc, m * 0.7)
        hgt = hgt + 0.004 * m
    return np.clip(col, 0, 1), hgt


def st_jerkin(U, V, isl):
    """The jerkin: brown leather panels (side and back seams with stitches), brass-ringed eyelets along both front
    edges, a tooled leaf border along the front edges and the hem, scuffed lighter where it rubs, darker in the
    hollows."""
    p = isl.params
    q = dict(base=JERK, base2=JERK2)
    soft = p.get("soft", False)
    if soft:
        q.update(vein_f=18, vein_w=0.004, vein_c=1.12)  # v3: the leather's pale veins half the size, two tones calmer
    sub = K.Island("tmp", "leather")
    sub.gb, sub.params = isl.gb, q
    col, hgt = st_leather(U, V, sub)
    g = isl.gb
    L = p["L"]
    n = K.fbm(U, V, 5, 4, 151)
    # panel seams: the sides (under the arms) and the back's centre, a yoke seam across the shoulders
    for su in (L * 0.25, L * 0.5, L * 0.75):
        du = np.abs(U - su)
        col = np.where((du < 0.008)[..., None], col * 0.5, col)
        hgt = np.where(du < 0.008, hgt - 0.006, hgt)
        for e in (-1, 1):
            st = (np.abs(U - su - e * 0.022) < 0.004) & K.dash(V, 0.032)
            col = np.where(st[..., None], C("#B7A27A") * 0.9, col)
    vs = p["vs"]
    yoke = vs[5] + 0.06
    dv = np.abs(V - yoke)
    col = np.where((dv < 0.008)[..., None], col * 0.5, col)
    st = (np.abs(dv - 0.022) < 0.004) & K.dash(U, 0.032)
    col = np.where(st[..., None], C("#B7A27A") * 0.9, col)
    col = np.where((V > yoke)[..., None], col * 0.9, col)
    # scuffs (rubbed lighter) on the chest and the shoulder blades
    sc = K.sstep(0.62, 0.8, K.fbm(U, V, 6, 3, 152))
    col = K.lerp(col, C("#8A7358"), sc * (0.18 if soft else 0.35))
    # front edges: a tooled leaf border, stitches, eyelets
    d = edist(U, V, isl, "lrb")
    border = (d > 0.025) & (d < 0.075)
    along = np.where(np.minimum(U - g[0], g[1] - U) < V - g[2], V, U)
    ph = np.mod(along / 0.07, 1.0)
    sd, _ = leaf_shape((d - 0.05) / 0.016, ph)
    tool = border & ((np.abs(sd) < 0.12) | (np.abs(d - 0.05) < 0.003))
    col = np.where(border[..., None], col * 0.86, col)
    col = np.where(tool[..., None], col * 0.55, col)
    hgt = np.where(tool, hgt - 0.004, hgt)
    col = K.lerp(col, col * 1.5 + 0.03, K.sstep(0.018, 0.0, d) * 0.8)
    col, hgt = stitches(col, hgt, U, V, isl, "lrb", 0.016, "#B7A27A", 0.03)
    # eyelets along the lacing edges at the lacing heights (pattern v at those heights ~ interpolated)
    zs = p.get("eyelets", [])
    vz = np.interp(zs, JERK_Z, vs) if zs else []
    for v0 in vz:
        for u0 in (g[0] + 0.035, g[1] - 0.035):
            r = np.sqrt((U - u0) ** 2 + (V - v0) ** 2)
            ringm = (r > 0.008) & (r < 0.017)
            hole = r <= 0.008
            col = np.where(ringm[..., None], C(BRASS) * (0.75 + 0.4 * (1 - r[..., None] / 0.017)), col)
            col = np.where(hole[..., None], C("#1A1410"), col)
            hgt = np.where(ringm, hgt + 0.006, np.where(hole, hgt - 0.006, hgt))
    col = col * (0.92 + 0.12 * n)[..., None]
    return np.clip(col, 0, 1), hgt


def st_suede(U, V, isl):
    n = K.fbm(U, V, 9, 4, 31)
    fine = K.vnoise(U, V, 160, 32)
    col = C("#5E4E3C")[None, None, :] * (0.8 + 0.3 * n + 0.1 * fine)[..., None]
    d = edist(U, V, isl, "b")
    col = K.lerp(col, C("#7E6C55"), K.sstep(0.03, 0.0, d) * 0.7)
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
    streak = K.fbm(U * 1.0, V * 0.06, 30, 3, 51)
    n = K.fbm(U, V, 6, 4, 52)
    col = base[None, None, :] * (0.80 + 0.26 * streak + 0.12 * n)[..., None]
    col = col * (0.84 + 0.22 * vn + 0.16 * np.exp(-((vn - 0.66) / 0.09) ** 2))[..., None]
    grime = K.sstep(0.55, 0.8, K.fbm(U, V, 4, 3, 53))
    col = K.lerp(col, lo, grime * 0.25)
    sc = np.abs(K.fbm(U, V, 12, 2, 54) - 0.5) < 0.0022
    col = np.where(sc[..., None], np.minimum(col * 1.18, 1), col)
    if dark:
        col = col * 0.45
    return np.clip(col, 0, 1), np.zeros(U.shape)


def st_brass(U, V, isl):
    return st_metal(U, V, isl, C(BRASS), C("#EBCB86"), C("#5E4622"))


def st_iron(U, V, isl):
    return st_metal(U, V, isl, C(IRON), C("#A3A8AE"), C("#2C2E31"))


def st_steel(U, V, isl):
    return st_metal(U, V, isl, C("#8C9298"), C("#C9CED6"), C("#33373B"))


def st_bark(U, V, isl):
    """Oak bark plates (v2): long vertical ridges of uneven width split by deep dark fissures that meander and fork,
    grey-brown with lighter worn ridge tops, sparse lichen in grey-green, a few horizontal breaks."""
    n = K.fbm(U, V, 6, 4, 161)
    # ridges: a cellular-ish pattern stretched along v (the forearm)
    w1 = K.fbm(U * 1.0, V * 0.18, 16, 3, 162)
    w2 = K.fbm(U * 1.0 + 3.1, V * 0.25, 9, 3, 163)
    ridge = np.abs(np.sin(2 * PI * (U / 0.075 + 1.6 * w1)))
    fis = K.sstep(0.22, 0.04, ridge) * K.sstep(0.25, 0.5, w2 + 0.2)
    top = K.sstep(0.5, 1.0, ridge)
    col = K.lerp(C(BARK), C(BARK2), np.clip(0.35 + 0.65 * top + 0.35 * (n - 0.5), 0, 1))
    col = col * (0.92 + 0.14 * K.vnoise(U * 0.5, V * 0.08, 70, 164))[..., None]
    col = K.lerp(col, C("#231C16"), fis * 0.8)
    brk = (np.abs(np.mod(V + 0.4 * w2, 0.16) - 0.08) < 0.004) & (top > 0.3) & (K.vnoise(U, V, 10, 166) > 0.6)
    col = np.where(brk[..., None], col * 0.5, col)
    lich = K.sstep(0.70, 0.78, K.fbm(U, V, 10, 3, 167)) * (1 - fis)
    col = K.lerp(col, C(LICHEN) * (0.85 + 0.3 * K.vnoise(U, V, 90, 168)[..., None]), lich * 0.7)
    hgt = 0.016 * top - 0.012 * fis - 0.004 * brk + 0.003 * lich
    return np.clip(col, 0, 1), hgt


def st_moss(U, V, isl):
    """The cloak: felted wool in moss greens (three tones by patches), tufted moss clumps lighter on top, painted leaf
    appliqués getting denser and browner towards the hem, seams with stitches, a rust running stitch along the
    edges, earth and wear at the hem."""
    p = isl.params
    g = isl.gb
    n = K.fbm(U, V, 3, 4, 171)
    n2 = K.fbm(U, V, 7, 4, 172)
    col = K.lerp(C(MOSS), C(MOSS_D), K.sstep(0.35, 0.65, n))
    col = K.lerp(col, C(OLIVE), K.sstep(0.55, 0.78, n2) * 0.6)
    # moss clumps: bumpy cells, lighter tips, dark gaps
    calm = p.get("calm", False)
    cl = K.fbm(U, V, 22, 3, 173)
    tuft = K.sstep(0.42, 0.70, cl)
    if calm:
        # v2: softer moss (finer clumps, less contrast), lighter towards the shoulders, browner to the hem
        cl = K.fbm(U, V, 34, 3, 173)
        tuft = K.sstep(0.40, 0.72, cl)
        col = col * (0.84 + 0.24 * tuft)[..., None]
        col = K.lerp(col, C(MOSS_L), K.sstep(0.70, 0.86, cl) * 0.35)
        vt = np.clip((V - g[2]) / max(1e-3, g[3] - g[2]), 0, 1)
        col = col * (0.88 + 0.20 * vt)[..., None]
        big = K.fbm(U, V, 1.6, 3, 177)
        col = K.lerp(col, C("#4A4A33"), K.sstep(0.55, 0.75, big) * 0.35)
    else:
        col = col * (0.72 + 0.42 * tuft)[..., None]
        col = K.lerp(col, C(MOSS_L), K.sstep(0.68, 0.85, cl) * 0.55)
    fine = K.vnoise(U, V, 140, 174)
    col = col * (0.94 + 0.10 * fine)[..., None]
    hgt = 0.016 * tuft + 0.003 * fine
    fdown = 1.0 - np.clip((V - g[2]) / max(1e-3, g[3] - g[2]), 0, 1)
    if p.get("roll"):
        L = g[1] - g[0]
        t = 2 * PI * (U - g[0]) / max(1e-3, L)
        col = col * (0.70 + 0.35 * (0.5 + 0.5 * np.cos(t - PI / 4)))[..., None]
        tw = np.sin(2 * PI * (U * 0.5 + V) / 0.30)
        col = col * (0.88 + 0.14 * tw)[..., None]
        if p.get("lined"):
            # the hood's edge turned back: its brown lining shows on the roll's inner top, a rust stitch at the fold
            lin = np.cos(t - 1.75 * PI)
            lc = C("#5A4232") * (0.75 + 0.3 * n2[..., None]) * (0.8 + 0.25 * (0.5 + 0.5 * tw[..., None]))
            col = np.where((lin > 0.15)[..., None], lc, col)
            st = (np.abs(lin - 0.15) < 0.05) & K.dash(V, 0.045, 0.6)
            col = np.where(st[..., None], C(RUST), col)
        return np.clip(col, 0, 1), hgt + 0.01 * tw
    if not p.get("hood"):
        # painted folds from the geometry
        us = p.get("us")
        un = (U - g[0]) / max(1e-3, g[1] - g[0])
        fold = np.cos(2 * PI * p.get("folds", 5) * (un - 0.5))
        col = col * (0.86 + 0.20 * (0.5 + 0.5 * fold) * fdown ** 0.8 + 0.06 * (1 - fdown))[..., None]
        # panel seams
        L = g[1] - g[0]
        for su in (L / 4, L / 2, 3 * L / 4):
            du = np.abs(U - g[0] - su)
            col = np.where((du < 0.008)[..., None], col * 0.55, col)
            st = (np.abs(du - 0.02) < 0.0045) & K.dash(V, 0.034)
            col = np.where(st[..., None], C("#8E8A6A"), col)
    # leaf appliqués (denser and browner to the hem)
    if calm:
        on, edge, vein, r2 = leaf_scatter(U, V, 0.17, 175, density=-0.6 + 1.6 * K.sstep(0.35, 0.9, fdown))
    else:
        on, edge, vein, r2 = leaf_scatter(U, V, 0.20, 175, density=0.35 + 0.85 * fdown)
    lc = K.lerp(C("#4F663A"), C("#6E6A3E"), r2)
    lc = K.lerp(lc, C("#76583A"), K.sstep(0.55, 0.9, fdown) * (r2 > 0.55))
    lc = np.where(vein[..., None], lc * 1.25, lc)
    lc = np.where(edge[..., None], lc * 0.6, lc)
    col = np.where(on[..., None], lc * (0.85 + 0.25 * n2[..., None]), col)
    hgt = np.where(on, 0.012 + 0.004 * vein, hgt)
    # earth and wear towards the hem
    vb = V - g[2]
    col = col * (1 - 0.22 * K.sstep(0.35, 0.0, vb))[..., None]
    mud = K.sstep(0.55, 0.75, K.fbm(U, V, 8, 4, 176) + 0.3 * K.sstep(0.35, 0.0, vb)) * K.sstep(0.4, 0.05, vb)
    col = K.lerp(col, C(EARTH) * (0.8 + 0.3 * n2[..., None]), mud * 0.6)
    # a rust running stitch along both front edges and the hem (the warm accent)
    d = edist(U, V, isl, "lrb")
    if p.get("hood") and p.get("v3"):
        # v3: the hood a step lighter and yellower than the cloak, a brown lining turned out along its edges (rust
        # stitch), and at the nape the hood's opening: its dark lining seen from behind and above (a crescent)
        col = K.lerp(col, C("#6E7546"), 0.45) * 1.08
        band = d < 0.055
        col = np.where(band[..., None], C("#6A4C34") * (0.8 + 0.3 * n2[..., None]), col)
        hgt = np.where(band, 0.012, hgt)
        um, hl_ = (g[0] + g[1]) / 2, max(1e-3, (g[1] - g[0]) / 2)
        cres = g[3] - 0.20 * np.clip(1 - ((U - um) / hl_) ** 2, 0, 1) - 0.02
        inside = V > cres
        depth = np.clip((V - cres) / 0.2, 0, 1)
        lc = C("#4A3626") * (0.55 + 0.45 * (1 - depth) + 0.2 * n2)[..., None]
        col = np.where(inside[..., None], lc, col)
        st = (np.abs(V - cres) < 0.006) & K.dash(U, 0.04, 0.6)
        col = np.where(st[..., None], C(RUST), col)
        hgt = np.where(inside, hgt - 0.01, hgt)
    elif p.get("hood") and p.get("lined"):
        col = K.lerp(col * 0.82, C(MOSS_D), 0.25)  # a step darker than the cloak: the drop reads on the back
        band = d < 0.06
        col = np.where(band[..., None], C("#5A4232") * (0.75 + 0.3 * n2[..., None]), col)
        hgt = np.where(band, 0.01, hgt)
    along = np.where(np.minimum(U - g[0], g[1] - U) < vb, V, U)
    st = (np.abs(d - 0.035) < 0.006) & K.dash(along, 0.045, 0.6)
    col = np.where(st[..., None], C(RUST) * (0.85 + 0.25 * n2[..., None]), col)
    hgt = np.where(st, hgt + 0.004, hgt)
    col = K.lerp(col, C("#6E6F52"), K.sstep(0.02, 0.0, d) * 0.5)
    return np.clip(col, 0, 1), hgt


def st_cloak_in(U, V, isl):
    if isl.params.get("v3"):
        return st_cloak_in3(U, V, isl)
    n = K.fbm(U, V, 6, 4, 181)
    tw = np.sin(2 * PI * (U - V) / 0.03)
    col = C("#3A2C22")[None, None, :] * (0.82 + 0.3 * n + 0.04 * tw)[..., None]
    return col, 0.0 * n


def st_cloak_in3(U, V, isl):
    """v3 lining: dark green wool (#2A3326) in a visible twill, a painted AO gradient (darker up under the shoulders,
    lighter towards the edges and the hem), a moss-green facing strip turned in along the edges with an ochre running
    stitch, a seam with stitches, and a few painted leaves; it reads from the front and in 3/4 instead of a black hole."""
    g = isl.gb or [isl.lo[0], isl.hi[0], isl.lo[1], isl.hi[1]]
    n = K.fbm(U, V, 6, 4, 181)
    n2 = K.fbm(U, V, 2, 3, 183)
    tw = np.sin(2 * PI * (U - V) / 0.026)
    col = C("#2A3326")[None, None, :] * (0.92 + 0.28 * n + 0.07 * tw)[..., None]
    col = K.lerp(col, C("#35402F"), K.sstep(0.5, 0.75, n2) * 0.5)
    vt = np.clip((V - g[2]) / max(1e-3, g[3] - g[2]), 0, 1)
    d = edist(U, V, isl, "lrb")
    lift = 0.85 + 0.35 * K.sstep(0.35, 0.0, vt) + 0.25 * K.sstep(0.25, 0.0, d)
    col = col * (lift * (1.0 - 0.25 * K.sstep(0.6, 1.0, vt)))[..., None]
    hgt = 0.002 * tw
    # seams with stitches (where the outer panels' seams are)
    L = g[1] - g[0]
    for su in (L / 4, L / 2, 3 * L / 4):
        du = np.abs(U - g[0] - su)
        col = np.where((du < 0.007)[..., None], col * 0.6, col)
        st = (np.abs(du - 0.018) < 0.004) & K.dash(V, 0.034)
        col = np.where(st[..., None], C("#7E7A5A"), col)
    # painted leaves, sparse and muted (ochre, olive)
    on, edge, vein, r2 = leaf_scatter(U, V, 0.22, 185, density=0.25)
    lc = K.lerp(C("#5C5A30"), C("#6E5A2E"), r2)
    lc = np.where(vein[..., None], lc * 1.2, lc)
    lc = np.where(edge[..., None], lc * 0.65, lc)
    col = np.where(on[..., None], lc * (0.8 + 0.3 * n[..., None]), col)
    hgt = np.where(on, 0.004, hgt)
    # the facing strip along the edges, with an ochre running stitch
    band = d < 0.07
    col = np.where(band[..., None], C(MOSS) * (0.8 + 0.3 * n[..., None]), col)
    hgt = np.where(band, 0.006, hgt)
    st = (np.abs(d - 0.07) < 0.005) & K.dash(np.where(np.minimum(U - g[0], g[1] - U) < V - g[2], V, U), 0.04, 0.6)
    col = np.where(st[..., None], C("#A88A4E"), col)
    return np.clip(col, 0, 1), hgt


def st_leaf(U, V, isl):
    """A leaf in the leaf space (u across 0..2*LW0, v along 0..LL0 from the stalk): base colour darker at the stalk,
    a pale midrib, side veins, a darker rim, dry brown spots; the back paler."""
    p = isl.params
    x = (U - LW0) / LW0
    y = V / LL0
    n = K.fbm(U, V, 30, 3, 191)
    base = C(p.get("base", "#4F663A"))
    col = base[None, None, :] * (0.72 + 0.26 * K.sstep(0.0, 0.5, y) + 0.14 * (n - 0.5))[..., None]
    sd, wy = leaf_shape(x, np.clip(y, 0.02, 0.98))
    mid = np.abs(x) < 0.07
    side = (np.abs(np.mod(y - 0.9 * np.abs(x), 0.16) - 0.08) < 0.012) & (np.abs(x) > 0.07)
    col = np.where(mid[..., None], col * 1.35 + 0.03, col)
    col = np.where(side[..., None], col * 1.18, col)
    col = col * (0.72 + 0.28 * K.sstep(0.0, 0.35, 1 - np.abs(x)))[..., None]
    spot = K.sstep(0.70, 0.78, K.fbm(U, V, 40, 3, 192))
    col = K.lerp(col, C("#6A4A2C"), spot * 0.7)
    if p.get("back"):
        col = K.lerp(col, C("#8A8C6A"), 0.45)
    hgt = 0.004 * mid + 0.002 * side - 0.003 * (1 - np.abs(x)) ** 0
    return np.clip(col, 0, 1), hgt


def st_antler(U, V, isl):
    """Antler: pale bone with long grooves and pearled darker brown towards the base, polished tips."""
    p = isl.params
    g = isl.gb or [isl.lo[0], isl.hi[0], isl.lo[1], isl.hi[1]]
    n = K.fbm(U, V, 12, 4, 201)
    gr = np.abs(np.sin(2 * PI * (U + 0.02 * np.sin(V * 30)) / 0.03))
    pearl = K.vnoise(U, V, 70, 202)
    col = K.lerp(C(ANTLER_D), C(ANTLER), np.clip(0.55 + 0.45 * (n - 0.5) * 2 + 0.2 * gr, 0, 1))
    col = col * (0.85 + 0.2 * pearl)[..., None]
    col = np.where((gr < 0.18)[..., None], col * 0.72, col)
    if p.get("grip"):
        wrap = np.sin(2 * PI * (V + U * 0.5) / 0.035) > 0.6
        col = np.where(wrap[..., None], C("#3A2A1E"), col)
    hgt = 0.004 * gr + 0.003 * pearl
    if p.get("grain"):
        # v3: painted grain - wavy lengthwise streaks in brown, rings of growth across, darker pearled base, pale
        # polished tips (tubes run base -> tip along V)
        vloc = np.mod(V, 0.16) / 0.16
        streak = np.sin(2 * PI * (U * 1.0 + 0.012 * np.sin(V * 60)) / 0.016 + 3.0 * n)
        col = np.where((streak > 0.75)[..., None], col * 0.72, col)
        col = np.where((streak < -0.85)[..., None], K.lerp(col, C("#E8DDC4"), 0.5), col)
        ring = np.abs(np.sin(2 * PI * V / 0.045 + 2.0 * n)) < 0.12
        col = np.where(ring[..., None], col * 0.8, col)
        col = K.lerp(col, C("#5E4A34"), K.sstep(0.35, 0.0, vloc) * 0.45 * (pearl > 0.4))
        col = K.lerp(col, C("#EFE6D2"), K.sstep(0.8, 1.0, vloc) * 0.45)
        hgt = hgt + 0.004 * (streak > 0.75) - 0.002 * ring
    return np.clip(col, 0, 1), hgt


def st_acorn(U, V, isl):
    n = K.fbm(U, V, 30, 3, 211)
    v3 = isl.params.get("v3", False)
    if isl.params.get("cup"):
        a, b = (U + V) / 0.012, (U - V) / 0.012
        d = np.minimum(np.abs(a - np.round(a)), np.abs(b - np.round(b)))
        cup = C("#33241A") if v3 else C("#6A5236")  # v3: a dark cap against the pale nut
        col = cup[None, None, :] * (0.75 + 0.3 * n + 0.35 * (d > 0.15))[..., None]
        return np.clip(col, 0, 1), 0.003 * (d > 0.15)
    g = isl.gb or [isl.lo[0], isl.hi[0], isl.lo[1], isl.hi[1]]
    vn = (V - g[2]) / max(1e-3, g[3] - g[2])
    if v3:
        col = K.lerp(C("#B08A4E"), C("#7A5630"), K.sstep(0.55, 1.0, vn))
    else:
        col = K.lerp(C("#8A6A3E"), C("#5E4428"), K.sstep(0.6, 1.0, vn))
    st = np.sin(2 * PI * U / 0.02) > 0.7
    col = np.where(st[..., None], col * 0.88, col) * (0.9 + 0.2 * n)[..., None]
    return np.clip(col, 0, 1), 0.0 * n


def st_cord(U, V, isl):
    tw = np.sin(2 * PI * (V * 1.0 + U * 1.6) / 0.03)
    n = K.fbm(U, V, 20, 3, 221)
    col = K.lerp(C("#5E4A32"), C("#8C7653"), 0.5 + 0.5 * tw) * (0.85 + 0.25 * n)[..., None]
    return np.clip(col, 0, 1), 0.004 * tw


def st_feather(U, V, isl):
    p = isl.params
    x = U / 0.06
    y = V / 0.16
    barb = np.sin(2 * PI * (y * 22 - x * 6)) > 0.2
    base = C("#5E584E") if p.get("dark") else C("#C8C0AE")
    col = base[None, None, :] * (0.85 + 0.15 * barb)[..., None]
    band = np.abs(np.mod(y * 3.5, 1.0) - 0.5) < 0.12
    col = np.where(band[..., None], col * (0.55 if not p.get("dark") else 1.5), col)
    col = np.where((x < 0.08)[..., None], C("#E2DACA"), col)
    if not p.get("dark"):
        col = np.where((y > 0.82)[..., None], C(RUST) * 0.9, col)
    return np.clip(col, 0, 1), 0.002 * barb


def st_wood(U, V, isl):
    n = K.fbm(U * 4, V * 0.3, 20, 3, 231)
    col = C("#9A7E58")[None, None, :] * (0.8 + 0.35 * n)[..., None]
    return np.clip(col, 0, 1), 0.0 * n


STYLES = {
    "woolg": st_woolg, "lining": st_lining, "linen": st_linen, "wool": st_wool, "wrap": st_wrap,
    "leather": st_leather, "jerkin": st_jerkin, "suede": st_suede, "sole": st_sole, "brass": st_brass,
    "iron": st_iron, "steel": st_steel, "bark": st_bark, "moss": st_moss, "cloak_in": st_cloak_in, "leaf": st_leaf,
    "antler": st_antler, "acorn": st_acorn, "cord": st_cord, "feather": st_feather, "wood": st_wood,
}

# (metalness, roughness) per style: Roblox SurfaceAppearance MetalnessMap / RoughnessMap
MR = {"brass": (1.0, 0.38), "iron": (1.0, 0.5), "steel": (1.0, 0.42), "leather": (0.0, 0.62), "jerkin": (0.0, 0.6),
      "suede": (0.0, 0.85), "sole": (0.0, 0.8), "antler": (0.0, 0.45), "acorn": (0.0, 0.5), "leaf": (0.0, 0.7),
      "bark": (0.0, 0.92), "wood": (0.0, 0.7)}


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
    cin = K.ISL.get("cloak_in")
    if cin is not None and cin.params.get("v3") and cin.rect:
        # v3: the lining faces the body, so the bake turns it black; keep half of it (the painted gradient does the rest)
        x0, y0, w, h = cin.rect
        ao[y0:y0 + h, x0:x0 + w] = 0.45 + 0.55 * ao[y0:y0 + h, x0:x0 + w]
    a = np.clip(ao, 0, 1) ** 0.9
    dirt = np.ones((K.ATLAS, K.ATLAS, 3)) * np.array([0.24, 0.24, 0.20])
    col = col * (a[..., None] + (1 - a[..., None]) * dirt)
    from PIL import Image

    img = Image.fromarray((np.flipud(np.clip(col, 0, 1)) * 255).astype(np.uint8))
    paths = {"color": os.path.join(out, "%s_atlas.png" % variant), "normal": os.path.join(out, "%s_atlas_normal.png" % variant),
             "metal": os.path.join(out, "%s_metal.png" % variant), "rough": os.path.join(out, "%s_rough.png" % variant)}
    img.save(paths["color"])
    Image.fromarray((np.flipud(nrm * 0.5 + 0.5) * 255).astype(np.uint8)).save(paths["normal"])
    Image.fromarray((np.flipud(met) * 255).astype(np.uint8)).save(paths["metal"])
    Image.fromarray((np.flipud(np.clip(rough, 0, 1)) * 255).astype(np.uint8)).save(paths["rough"])
    mats = K.outfit_materials(paths["color"], paths["normal"], "SL_" + variant)
    for ob in objs.values():
        ob.data.materials.clear()
        for m in mats:
            ob.data.materials.append(m)
    return body, objs, tris, P, paths


def set_pose(body, name):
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


def sheet_render(body, out, variant, samples=24):
    from PIL import Image

    cam, key, warm = K.look_scene((300, 440), samples)
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = 6.6
    centre = Vector((0, 0, 0.45))
    rows = []
    for pose in ("rest", "walk", "run"):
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
    im = Image.new("RGB", (w * 4, h * len(rows)))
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
    cam.data.ortho_scale = 2.7
    tiles = []
    for yaw, cz in ((30.0, 0.95), (-150.0, 1.0)):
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
    ImageDraw.Draw(sheet).text((10, 9), "Straznik Lasu %s - tylko mapy Roblox (kolor, normal, metal, szorstkosc); "
                               "bez sheen, bez emisji" % variant, fill=(230, 226, 214))
    p = os.path.join(out, "%s_roblox_mapy.png" % variant)
    sheet.save(p)
    for k, ob in objs.items():
        ob.data.materials.clear()
        for m in saved[k]:
            ob.data.materials.append(m)
    return p


# ---------------------------------------------------------------------------------------------------------------
# poke-through check, report, export

LINING = ("lining", "linen_in", "leather_in", "cloak_in", "bark_in", "leaf_back")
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
    """Poke-through count: an inner surface's vertex that a layer covered in the rest pose and that in the pose has
    the layer behind it instead; and the cloak's hanging part against every other layer (intersecting faces)."""
    inner = {"body:" + k: (ob, None) for k, ob in body.parts.items() if k not in ("Head", "LeftHand", "RightHand")}
    for name in ("Koszula", "Spodnie", "Kaftan", "Kubrak", "Buty"):
        inner[name] = (objs[name], outer_verts(P[name]))
    set_pose(body, "rest")
    rest = {k: world_mesh(ob) for k, ob in objs.items()}
    bv = {k: BVHTree.FromPolygons(m[0], m[2]) for k, m in rest.items()}
    cover = {}
    rest_co = {}
    for iname, (ob, vsel) in inner.items():
        co, nr, _ = world_mesh(ob)
        rest_co[iname] = co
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
                    continue
                back = bt[oname].ray_cast(p, -n, reach)
                if back[0] is not None and back[3] > 0.006:
                    key = (pose, iname, oname)
                    if os.environ.get("SL_DBG"):
                        print("  dbg", pose, iname, oname, "rest", tuple(round(c, 2) for c in rest_co[iname][vi]),
                              "n", tuple(round(c, 2) for c in n), "depth %.3f" % back[3])
                    c, mx, ps = report.get(key, (0, 0.0, []))
                    ps.append(p)
                    report[key] = (c + 1, max(mx, back[3]), ps)
    nf = K.ISL["cloak"].params["nfaces"]
    set_pose(body, "rest")
    co, _, polys = world_mesh(objs["Peleryna"])
    hang = [i for i in range(nf) if sum(co[v].z for v in polys[i]) / len(polys[i]) < 1.40]
    body_parts = {"body:" + k: ob for k, ob in body.parts.items() if k != "Head"}
    for pose in ("rest",) + tuple(poses):
        set_pose(body, pose)
        cur = {k: world_mesh(ob) for k, ob in objs.items()}
        cur.update({k: world_mesh(ob) for k, ob in body_parts.items()})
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
        print("clip %-5s %-22s through %-18s %4d, deepest %.3f  at %s" % (
            pose, a, b, c, mx, " ".join("(%.2f %.2f %.2f)" % tuple(q) for q in ps[:4])))
    print("clip total: %d" % sum(r[0] for r in report.values()))
    return report


def silhouette(body, objs):
    """The cloak's outline from the back at rest (cloak, hood, leaves, quiver): width in z bands, the hem's lowest point
    at the back's centre and at the back's sides, the hood's top and point."""
    set_pose(body, "rest")
    co = world_mesh(objs["Peleryna"])[0] + (world_mesh(objs["Kolczan"])[0] if "Kolczan" in objs else [])
    xs = np.array([[q.x, q.y, q.z] for q in co])
    out = {}
    for name, z0, z1 in (("barki_z1.35-1.60", 1.35, 1.60), ("pas_z0.3-0.6", 0.3, 0.6), ("dol_z-0.9--0.6", -0.9, -0.6)):
        m = (xs[:, 2] > z0) & (xs[:, 2] < z1) & (xs[:, 1] > -0.2)
        out[name] = round(float(xs[m, 0].max() - xs[m, 0].min()), 3) if m.any() else 0.0
    if os.environ.get("SL_SIL"):
        for nm, ob in objs.items():
            c2 = np.array([[q.x, q.y, q.z] for q in world_mesh(ob)[0]])
            m = (c2[:, 2] > 1.35) & (c2[:, 2] < 1.6)
            if m.any():
                print("  sil", nm, round(float(c2[m, 0].min()), 3), round(float(c2[m, 0].max()), 3))
    out["dol_do_barkow"] = round(out["dol_z-0.9--0.6"] / max(1e-3, out["barki_z1.35-1.60"]), 3)
    return out


ACCESSORIES = {
    "v1a": ["zapinka z poroza (toggle z odnoga) na sznurach", "sznur z dwoma zoledziami", "karwasze z kory (x2, sznurowane)",
            "kolczan ze strzalami (7, lotki) na pasie przez piers", "pas z mosiezna klamra", "sakwa z kolkiem z poroza",
            "noz mysliwski w pochwie (rekojesc z poroza)", "sznurek z trzema zoledziami przy pasie",
            "owijacze z rzemieniami na krzyz", "kolki z poroza przy cholewach"],
    "v1b": ["zapinka z poroza (toggle z odnoga) na sznurach", "sznur z dwoma zoledziami", "karwasze z kory (x2, sznurowane)",
            "torba mysliwska z fredzlami na bandolierze", "pas z mosiezna klamra", "sakwa z kolkiem z poroza",
            "noz mysliwski w pochwie (rekojesc z poroza)", "sznurek z trzema zoledziami przy pasie",
            "owijacze z rzemieniami na krzyz", "kolki z poroza przy cholewach", "fredzel z lisci na koncu kaptura"],
}
ACCESSORIES["v2"] = ACCESSORIES["v1a"]
ACCESSORIES["v3"] = ["zapinka z poroza 1.5x (drazek, trzy odnogi, malowana sloistosc) na sznurach",
                     "sznur z dwoma zoledziami 1.5x (ciemne czapeczki)", "karwasze z kory (x2, sznurowane)",
                     "kolczan ze strzalami (9, lotki) na prawym boku plecow, pas przez piers",
                     "kaptur opuszczony: szpic na lopatki, wywiniety brzeg, fredzel z lisci na czubku",
                     "pas z mosiezna klamra", "sakwa z kolkiem z poroza", "noz mysliwski w pochwie (rekojesc z poroza)",
                     "sznurek z trzema zoledziami przy pasie", "owijacze z rzemieniami na krzyz",
                     "kolki z poroza przy cholewach"]


def write_report(path, variant, tris, rep, extra=None):
    import json

    out = {
        "rzecz": "postac.straznik_lasu", "wersja": variant, "cialo": "cialo_b v3",
        "trojkaty": {"warstwy": tris, "razem": sum(tris.values()), "limit_razem": 12000, "limit_warstwa": 4000,
                     "max_warstwa": max(tris.values())},
        "warstwy_ubioru": ["Koszula (len)", "Kaftan (welna)", "Kubrak (skora)", "Peleryna z kapturem (welna-mech, liscie)"],
        "materialy": ["len (koszula, owijacze)", "welna (kaftan, spodnie, peleryna-mech)", "skora (kubrak, pas, buty, kolczan/torba)",
                      "kora (karwasze)", "rog/poroze (zapinka, kolki, rekojesc)", "liscie (fredzle, strzepy)",
                      "mosiadz (klamra, okucia)"],
        "akcesoria": ACCESSORIES.get(variant, []),
        "atlas": {"rozmiar": K.ATLAS, "normal": True, "metal": True, "szorstkosc": True,
                  "wypelnienie_proc": round(100.0 * sum(i.rect[2] * i.rect[3] for i in K.ISL.values() if i.rect)
                                            / K.ATLAS ** 2, 1)},
        "przebicia": {
            "metoda": "clip_check: wierzcholki warstw wewnetrznych (cialo bez glowy i dloni, Koszula, Spodnie, Kaftan, "
                      "Kubrak, Buty) zakryte w spoczynku i odsloniete w pozie; Peleryna (czesc wiszaca, z<1.4) "
                      "przeciecia trojkatow z kazda warstwa i z cialem",
            "pozy": {"walk": "lclib walk + Cape %g st." % CAPE_SWING["walk"],
                     "run": "krok biegu: nogi +-48, kolano 75, rece +-45, Cape %g st." % CAPE_SWING["run"]},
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
    ap.add_argument("--variant", default="v3")
    ap.add_argument("--report", default="")
    ap.add_argument("--only", default="check,sheet,close,player,roblox,glb")
    ap.add_argument("--samples", type=int, default=24)
    args = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else None)
    os.makedirs(args.out, exist_ok=True)
    templates = args.templates.rstrip("/") + "/"
    only = set(args.only.split(","))
    for v in args.variant.split(","):
        body, objs, tris, P, paths = make(v, templates, args.out, bake=only != {"check"} and only != {"tris"})
        if "tris" in only:
            continue
        if "check" in only:
            rep = clip_check(body, objs, P)
            sil = silhouette(body, objs)
            print("silhouette", sil)
            write_report(args.report or os.path.join(args.out, "%s_pomiary.json" % v), v, tris, rep,
                         dict({"sylwetka_tyl": sil}, **MEAS))
        if "glb" in only:
            size = export_glb(body, objs, os.path.join(args.out, "%s_straznik_lasu.glb" % v))
            print("%s: GLB %.0f KB" % (v, size / 1024))
        if "sheet" in only:
            print(sheet_render(body, args.out, v, args.samples))
        if "close" in only:
            print(close_render(body, args.out, v, max(args.samples, 28)))
        if "player" in only:
            print(player_render(body, args.out, v, args.samples))
        if "roblox" in only and paths:
            print(roblox_render(body, objs, args.out, v, paths, args.samples))


if __name__ == "__main__":
    main()
