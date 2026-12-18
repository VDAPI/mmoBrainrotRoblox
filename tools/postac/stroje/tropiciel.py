"""Outfit "Tropiciel" (postac.tropiciel): the Vaelthorn tracker, the Hunter's (Łowca) starting outfit, on body B v3
(tools/postac/cialo_b.py: chest 1.65, shoulders 1.69, arm axis x 0.955, ankle -1.95, soles at -2.223).
Copied from straznik_lasu.py (R02: tunic, jerkin, boots, wraps, belt, cape and hood, pipeline; the poke-through
check and the metal from wydmowy_biegacz.py, R04), rebuilt for a plain frontier hunter: practical, many small details.

Signature (reads from the player camera, which looks from behind and above): a big tooled quiver slung diagonally on
the back (foot at the right hip, mouth over the left shoulder), a fan of arrows with long cream fletchings standing
above the left shoulder beside the head; a short olive hooded capelet with an uneven dagged edge on the shoulders.

Variants (v1):
  v1a  hooded capelet (the hood down as a soft cowl at the nape), a coiled rope slung across the body from the right
       shoulder to the left hip (it crosses the quiver on the back), no bow
  v1b  capelet without a hood (a buttoned standing collar and a knotted kerchief), a plain self bow slung across the
       back the other way (upper tip over the right shoulder), the rope coil hanging at the left back hip
v2 (chosen, from v1a): the hood and the big quiver stay; the rope is a coil at the left back hip (the bandolier crowded
       the capelet, the strap and the clasp), no back satchel, no bow (it crossed the quiver from behind); the feather
       charm hangs from the quiver strap; the jerkin sits closer over the hips and the belt between it and the
       hanging sleeves, the tabs tuck in under the belt; bracers open on the body side, laced on the front;
       uneven hand stitches and elbow creases; `settle` pushes every outer layer just outside what lies under it.
Both: olive linen tunic (sleeves gathered at the elbow, a split skirt), dark brown wool trousers, a cognac leather
jerkin (kubrak) laced over the chest with a flared skirt of tabs, a broad belt with a brass buckle, two pouches and a
skinning knife with an antler grip, an archer's bracer on the left forearm and a leather wrist cuff on the right,
tall boots with turned cuffs and cream calf wraps cross-gartered with leather thongs, the quiver's strap across the
chest with a brass buckle, feathers tucked at the quiver's mouth.

Layers (each its own object, skinned to body B's armature, so they can become Roblox layers):
  Koszula    linen collar and cuffs
  Spodnie    trousers (seat, legs)
  Kaftan     olive tunic: torso, sleeves, split skirt
  Kubrak     leather jerkin with lacing and skirt tabs
  Buty       tall boots, calf wraps, thongs, ankle straps
  Pas        belt, buckle, pouches, knife, feather charm, quiver strap
  Karwasze   archer's bracer (left), wrist cuff (right), sleeve ties
  Peleryna   the capelet (strips over the arms follow the arms), hood or collar and kerchief, clasp
  Kolczan    quiver, arrows, feathers; v1a the rope bandolier; v1b the bow and the hip rope coil

Texture: one 1024 atlas painted from each island's stud coordinates (tropiciel_kit), AO baked in Cycles (base
layers without the outer layers as occluders), a normal map from the same height functions, metalness and roughness
maps. Roblox layered clothing has colour, normal, metalness and roughness only: `roblox` renders with only those.

CLI: /tmp/bpyenv/bin/python -I tools/postac/stroje/tropiciel.py --templates DIR --out DIR [--variant v1a|v1b|v2]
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
from mathutils.kdtree import KDTree  # noqa: E402

import cialo_b  # noqa: E402
import lclib  # noqa: E402
import tropiciel_kit as K  # noqa: E402
from tropiciel_kit import X, Y, Z, C, Piece, Sub, island, rigid, smooth  # noqa: E402

PI = math.pi
G = cialo_b.GROUND
D2R = math.radians

# palette (3 colours + metal): warm cognac leather, muted olive linen, cream (shirt, wraps, fletchings, stitches);
# brass and iron. Set apart from the Forest Warden (dark moss, leafy cloak), the Night Hunter (navy, face scarf,
# crossbow) and the Dune Runner (sand, turban, sashes): a plain frontier hunter.
OLIVE, OLIVE_L, OLIVE_D = "#6F6C40", "#8E8A58", "#4A482A"  # the capelet
TUNIC, TUNIC_L = "#5A5A36", "#727248"  # the tunic, a shade darker than the capelet
JERK, JERK2 = "#77482A", "#875434"  # cognac jerkin
DARKL, DARKL2 = "#4A3022", "#5A3C2A"  # belt, straps
QUIV, QUIV2 = "#5E3220", "#70402A"  # the quiver: darker reddish leather (reads on the olive and on the cognac)
TROUSER = "#4A3E32"
LINEN, CUFF = "#D8CCAC", "#C6B996"
WRAP = "#CDC0A0"
BOOT, BOOT2 = "#3E2A1C", "#4C3424"
BRASS, BRASS_E = "#B08A4A", "#5A4424"
IRON, IRON_E = "#80848A", "#3C4044"
ANTLER, ANTLER_D = "#D2C3A2", "#7E6C52"
CREAM = "#E2D6B8"
RUST = "#8E4228"  # only fine stripes: fletching tips, the kerchief's border, a thread here and there

VARIANTS = {
    # hood: capelet with a hood down (v1a) or a standing collar and a kerchief (v1b); rope: bandolier / hip coil
    "v1a": dict(hood=True, rope="bandolier", bow=False, seed=5),
    "v1b": dict(hood=False, rope="hip", bow=True, seed=8),
    # v2 (from v1a): the hood and the big quiver stay; the rope is a coil at the back hip (the bandolier crowded the
    # capelet, the strap and the clasp and hid the strap's diagonal), no back satchel; no bow (it crossed the quiver)
    "v2": dict(hood=True, rope="hip", bow=False, seed=5),
    # v3 (from v2, critic R05 3.8): rust / dark barred fletchings in a higher, wider fan, longer dark pheasant
    # feathers, a darker quiver with broad brass bands; dark leather gaiters laced on the outside and plain boot shafts
    # (apart from the Forest Warden's cream cross-gartered wraps and turned cuffs); a cooler darker olive capelet with
    # a darker hem, worn shoulders and a hood with a seam, two folds and a darker rolled rim; a long smooth tooled bracer
    # (left) and a short plain cuff (right); base AO baked with the arms held out (no dark tear stains on the sides)
    "v3": dict(hood=True, rope="hip", bow=False, seed=5, v3=True),
}

V3 = False  # set by use_variant(); the painters read the palette and this flag


def use_variant(variant):
    """v3 palette: the capelet ~1.5 tones darker and cooler (still olive), cognac less orange, the quiver two tones
    darker than the capelet, dark gaiters instead of cream wraps."""
    global V3, OLIVE, OLIVE_L, OLIVE_D, TUNIC, TUNIC_L, JERK, JERK2, QUIV, QUIV2, WRAP
    V3 = bool(VARIANTS[variant].get("v3"))
    if V3:
        OLIVE, OLIVE_L, OLIVE_D = "#585E3C", "#727A52", "#3A3F27"
        TUNIC, TUNIC_L = "#52502F", "#6A6840"
        JERK, JERK2 = "#6C4A32", "#7C583E"
        QUIV, QUIV2 = "#40241A", "#4E2E20"
        WRAP = "#5F5242"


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
    I["torso"] = island("torso", "tunic", 0.55, collar=True)
    I["skirt"] = island("skirt", "tunic", 1.0, hem=True)
    I["sleeve"] = island("sleeve", "tunic", 1.0, sleeve=True)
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
    I["jerk"] = island("jerk", "jerkin", 1.25)
    I["tab"] = island("tab", "leather", 1.3, base=JERK, base2=JERK2, edges="lrb", stitch="lrb", scuff=True,
                      soft=True)
    I["lace"] = island("lace", "leather", 0.8, shared=True, base="#3A2A1E", base2="#4A3626", edges="")
    I["belt"] = island("belt", "leather", 1.3, base=DARKL, base2=DARKL2, edges="lr", stitch="lr", scuff=True)
    I["strap"] = island("strap", "leather", 1.1, shared=True, base=DARKL, base2=DARKL2, edges="lr", stitch="lr")
    I["qstrap"] = island("qstrap", "leather", 1.2, base=QUIV, base2=QUIV2, edges="lr", stitch="lr", scuff=True)
    I["pouch"] = island("pouch", "leather", 1.3, base="#6A4A30", base2="#7A5838", edges="", seam_back=True,
                        shared=True)
    I["flap"] = island("flap", "leather", 1.4, base=DARKL, base2=DARKL2, edges="lrt", stitch="lrt", shared=True,
                       scuff=True)
    I["sheath"] = island("sheath", "leather", 1.4, base="#3A281C", base2="#4A3424", edges="", tool=True)
    I["brass"] = island("brass", "brass", 1.2, shared=True)
    I["iron"] = island("iron", "iron", 1.0, shared=True)
    I["steel_s"] = I["iron"]
    I["bracer"] = island("bracer", "leather", 1.4, base=JERK, base2=JERK2, edges="tb", stitch="tb", tool=True,
                         soft=True)
    if cfg.get("v3"):
        # v3: a long smooth hard bracer with a tooled border and motif (no lattice); the right cuff plain and short
        for nm in ("bracer", "wrap", "bootcuff"):
            K.ISL.pop(nm, None)
        I["bracer"] = island("bracer", "leather", 1.5, base=JERK, base2=JERK2, edges="tb", stitch="tb", emboss=True,
                             hard=True)
        I["cuff_r"] = island("cuff_r", "leather", 1.2, base=DARKL2, base2=JERK, edges="tb", stitch="tb", soft=True)
        I["wrap"] = island("wrap", "gaiter", 1.1, edges="tb", stitch="tb")
        I["hoodrim"] = island("hoodrim", "cape", 1.1, roll=True, rim=True)
    I["cape"] = island("cape", "cape", 1.05)
    I["cape_in"] = island("cape_in", "cape_in", 0.5)
    if cfg["hood"]:
        I["hood"] = island("hood", "cape", 1.3, hood=True)
        I["roll"] = island("roll", "cape", 1.0, roll=True)
    else:
        I["roll"] = island("roll", "cape", 1.2, roll=True, collar=True)
        I["kerch"] = island("kerch", "kerchief", 1.4)
    I["antler"] = island("antler", "antler", 1.7, grain=True)
    I["cord"] = island("cord", "cord", 1.2, shared=True)
    I["quiver"] = island("quiver", "quiver", 1.35)
    I["qmouth"] = island("qmouth", "leather", 1.4, base=DARKL, base2=DARKL2, edges="tb", stitch="tb", soft=True)
    I["qpocket"] = island("qpocket", "leather", 1.5, base=JERK, base2=JERK2, edges="lrt", stitch="lrt", shared=True)
    I["qcap"] = island("qcap", "leather", 1.2, base=DARKL, base2=DARKL2, edges="", shared=True)
    I["shaft_w"] = island("shaft_w", "wood", 1.0, shared=True)
    for nm, kw in (("fletch", {}), ("fletch2", {"dark": True}), ("fletch3", {"tip": True})):
        I[nm] = island(nm, "feather", 2.2, shared=True, norot=True, **kw)
        I[nm].lo, I[nm].hi = [0.0, 0.0], [0.075, 0.26]
        I[nm].gb = [0.0, 0.075, 0.0, 0.26]
    I["plume"] = island("plume", "plume", 2.2, shared=True, norot=True)
    I["plume"].lo, I["plume"].hi = [0.0, 0.0], [0.10, 0.48]
    I["plume"].gb = [0.0, 0.10, 0.0, 0.48]
    I["rope"] = island("rope", "rope", 1.0)
    if cfg["bow"]:
        I["bow"] = island("bow", "bowwood", 1.3)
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

ANK = Vector(cialo_b.JOINTS["LeftAnkle"])
BOOT_UP = 0.14  # the boots' shafts and cuffs this much higher than the Forest Warden's (tall boots)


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


def build_boot_left(I, right=False):
    """Tall soft boots: the shaft to mid-calf with a turned-down suede cuff (a little lower and more ragged on the
    outside), an ankle strap with a brass buckle; the calf wraps tuck into the shaft."""
    a = ANK
    cx = a.x + 0.01
    foot = Sub()
    rings = []
    for y, zb, zs, zt, w in cialo_b.BOOT_SECTIONS:
        rings.append(cialo_b.boot_section(cx, a.y + y * 1.05 + (0.012 if y > 0 else -0.012), G + zb - 0.004,
                                          G + zs + 0.004, G + zt + 0.035, w + 0.032))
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
    up = BOOT_UP
    shaft = Sub()
    sc = Vector((a.x, a.y + 0.025, 0))
    prof = [(G + 0.20, 0.248, 0.265), (a.z + 0.05, 0.278, 0.288), (a.z + 0.14, 0.302, 0.309),
            (a.z + 0.27, 0.314, 0.320), (a.z + 0.33 + up * 0.5, 0.318, 0.324), (a.z + 0.33 + up, 0.316, 0.322)]
    rows = [K.ring(Vector((sc.x, sc.y, z)), X, Y, hx, hy, 2.1, 12,
                   mod=lambda t, z=z: 1 + 0.012 * math.sin(3 * t + z * 11)) for z, hx, hy in prof]
    shaft.grid(rows, I["shaft"])
    cuff = Sub()
    rows = []
    sg = -1.0 if right else 1.0
    for k in range(4):
        f = k / 3
        rows.append([])
        for i in range(12):
            t = 2 * PI * i / 12 + PI / 12
            r = 0.340 + 0.03 * f
            # the cuff hangs lower on the outside and its edge is uneven (no even teeth)
            outside = max(0.0, math.cos(t)) ** 2
            z = (a.z + 0.36 + up - (0.15 + 0.05 * outside) * f
                 + (0.022 * math.sin(2.3 * t * sg + 0.7) + 0.012 * math.sin(5.1 * t + 1.9)) * f ** 3)
            x, y = K.se(t, r, r + 0.008, 2.1)
            rows[-1].append(Vector((sc.x + x, sc.y + y, z)))
    rows.reverse()
    K.shell(cuff, rows, 0.018, I["bootcuff"], I["leather_in"], lambda p: Vector((p.x - sc.x, p.y - sc.y, 0)).normalized(),
            closed=True)
    if V3:
        # v3: no turned-down cuff (that was the Forest Warden's boot): a plain shaft with a stitched top edge and a
        # thin rolled welt, a pull-on tab at the back
        cuff = Sub()
        zt, hx, hy = prof[-1]
        welt = K.ring(Vector((sc.x, sc.y, zt - 0.012)), X, Y, hx + 0.008, hy + 0.008, 2.1, 12,
                      mod=lambda t, z=zt: 1 + 0.012 * math.sin(3 * t + z * 11))
        K.tube(cuff, welt, 0.016, I["strap"], count=4, closed_path=True, up=Z)
        tb = Vector((sc.x, sc.y + hy + 0.012, zt - 0.03))
        K.ribbon(cuff, [tb + Vector((0, 0.004, -0.04)), tb + Vector((0, 0.012, 0.03)), tb + Vector((0, 0.006, 0.075))],
                 [Vector((0, 1, 0))] * 3, 0.05, 0.012, I["strap"], I["leather_in"], inner=False)
    # an ankle strap round the boot with a small brass buckle on the outside
    tg = Sub()
    zs = a.z + 0.08
    path, nrm = [], []
    for i in range(10):
        t = 2 * PI * i / 10
        r = float(np.interp(zs, [q[0] for q in prof], [q[1] for q in prof])) + 0.012
        x, y = K.se(t, r, r + 0.01, 2.1)
        path.append(Vector((sc.x + x, sc.y + y, zs + 0.03 * math.cos(t))))
        nrm.append(Vector((x, y, 0)).normalized())
    K.ribbon(tg, path, nrm, 0.045, 0.012, I["strap"], I["leather_in"], closed_path=True, inner=False)
    bc = path[0] + nrm[0] * 0.01
    buckle(tg, bc, nrm[0], Z, 0.07, 0.065, I, r=0.009)
    tail = [bc + Vector((0.006, -0.05, 0.0)), bc + Vector((0.012, -0.09, -0.03)), bc + Vector((0.014, -0.10, -0.07))]
    K.ribbon(tg, tail, [Vector((1, 0, 0))] * 3, 0.04, 0.01, I["strap"], I["leather_in"])
    return shaft, cuff, foot, tg


WRAP_TOP = -1.10


def build_wraps_left(I):
    """Cream linen calf wraps from inside the boot's shaft to under the knee, cross-gartered by two thongs knotted at
    the top outside."""
    c = Vector((0.34, 0.016, 0))
    s = Sub()
    z0 = ANK.z + 0.42
    prof = [(z0, 0.276), (-1.40, 0.284), (-1.30, 0.292), (-1.20, 0.298), (-1.14, 0.298), (WRAP_TOP, 0.296)]
    rows = []
    for k, (z, r) in enumerate(prof):
        rows.append(K.ring(Vector((c.x, c.y, z)), X, Y, r, r + 0.006, 2.0, 12,
                           mod=lambda t, k=k: 1 + 0.025 * math.sin(3 * t + k * 1.3)))
    idx, us, vs = s.grid(rows, I["wrap"])
    top = K.ring(Vector((c.x, c.y, WRAP_TOP + 0.015)), X, Y, 0.284, 0.29, 2.0, 12)
    s.grid([rows[-1], top], I["wrap"], v0=vs[-1], gb=False)
    th = Sub()
    if V3:
        # v3: dark leather gaiters laced up the outside (a zigzag thong between two eyelet rows, uneven pull), a strap
        # with a small iron buckle under the knee, the knot's ends hanging; no cross-gartering
        def at(z, t, off=0.010):
            r = float(np.interp(z, [q[0] for q in prof], [q[1] for q in prof])) + off
            return Vector((c.x + math.cos(t) * r, c.y + math.sin(t) * (r + 0.006), z))
        zl = [z0 + 0.07 + (WRAP_TOP - 0.10 - z0 - 0.07) * k / 7 + 0.008 * ((k * 5) % 3 - 1) for k in range(8)]
        pts = [at(z, (0.16 if k % 2 == 0 else -0.16) + 0.03 * math.sin(2.7 * k), 0.012) for k, z in enumerate(zl)]
        K.tube(th, pts, 0.010, I["lace"], count=3)
        kp = at(WRAP_TOP - 0.085, 0.02, 0.022)
        K.blob(th, kp, (0.02, 0.022, 0.02), I["lace"], nu=6, nv=3)
        for dz, dy in ((-0.11, 0.02), (-0.15, -0.022)):
            K.tube(th, [kp, kp + Vector((0.012, dy * 0.5, dz * 0.5)), kp + Vector((0.008, dy, dz))],
                   [0.009, 0.008, 0.006], I["lace"], count=3, caps=False)
        zs = WRAP_TOP - 0.035
        path, nrm = [], []
        for i in range(12):
            t = 2 * PI * i / 12
            q = at(zs + 0.012 * math.sin(t + 0.6), t, 0.012)
            path.append(q)
            nrm.append(Vector((q.x - c.x, q.y - c.y, 0)).normalized())
        K.ribbon(th, path, nrm, 0.042, 0.010, I["strap"], I["leather_in"], closed_path=True, inner=False)
        bc = at(zs, -0.55, 0.026)
        nb = Vector((bc.x - c.x, bc.y - c.y, 0)).normalized()
        K.tube(th, [bc + Z * 0.026 + nb * 0.003, bc - Z * 0.026 + nb * 0.003], 0.008, I["iron"], count=3, metal=True)
        K.tube(th, [bc - nb.cross(Z) * 0.02 + Z * 0.024, bc - nb.cross(Z) * 0.02 - Z * 0.024], 0.007, I["iron"],
               count=3, metal=True)
        return s, th
    zb = ANK.z + 0.52
    for sgn in (1, -1):
        path, nrm = [], []
        for i in range(12):
            f = i / 11
            z = zb + (WRAP_TOP - 0.04 - zb) * f
            t = sgn * (2 * PI * 1.0 * f) + 0.2
            r = float(np.interp(z, [q[0] for q in prof], [q[1] for q in prof])) + 0.010
            x, y = math.cos(t) * r, math.sin(t) * (r + 0.006)
            path.append(Vector((c.x + x, c.y + y, z)))
            nrm.append(Vector((x, y, 0)).normalized())
        K.ribbon(th, path, nrm, 0.030, 0.008, I["lace"], I["leather_in"], inner=False)
    kp = Vector((c.x + 0.30, c.y - 0.02, WRAP_TOP - 0.03))
    K.blob(th, kp, (0.03, 0.035, 0.03), I["lace"], nu=6, nv=3)
    for dz, dy in ((-0.12, 0.02), (-0.16, -0.025)):
        K.tube(th, [kp, kp + Vector((0.012, dy * 0.5, dz * 0.5)), kp + Vector((0.006, dy, dz))], [0.011, 0.009, 0.006],
               I["lace"], count=3, caps=False)
    return s, th



# ---------------------------------------------------------------------------------------------------------------
# jerkin (Kubrak)

JERK_Z = [0.30, 0.42, 0.62, 0.95, 1.26, 1.47, 1.625, 1.745, 1.835]
JERK_OFF = 0.042
JERK_OFF_HIP = 0.028  # v2: closer over the hips, so the belt fits between the jerkin and the hanging sleeves


def jerk_gap(z):
    """Half-angle (superellipse parameter) of the front opening: a lacing gap below, a V at the neck."""
    return 0.10 + 0.46 * smooth(1.10, 1.835, z)


JERK_BULGE = [0.04]  # room behind the armholes (the arm's back no longer slips out there in a running swing)


def jerk_ring(z, n=25):
    a, b, cy = torso_dims(z)
    g = jerk_gap(z)
    k = 1.0 + 0.012 * math.sin(z * 7)
    off = JERK_OFF_HIP + (JERK_OFF - JERK_OFF_HIP) * smooth(0.48, 0.80, z)
    pts = K.ring(Vector((0, cy, z)), X, Y, (a + off) * k, (b + off) * k, EXP, n, t0=-PI / 2 + g,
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
    # the lacing: an X of thongs across the gap between the front edges, six pairs of eyelets
    lace = Sub()
    zs = [0.52 + (1.36 - 0.52) * k / 5 for k in range(6)]
    left = [jerk_ring(z, 25)[0] for z in zs]
    right = [jerk_ring(z, 25)[-1] for z in zs]
    I["jerk"].params["eyelets"] = zs
    for k in range(5):
        for a, b in ((left[k], right[k + 1]), (right[k], left[k + 1])):
            a2 = a + Vector((0, -0.012, 0))
            b2 = b + Vector((0, -0.012, 0))
            m = (a2 + b2) / 2 + Vector((0, -0.006, 0))
            K.tube(lace, [a2, m, b2], 0.011, I["lace"], count=3, caps=False)
    # a plain knot at the top, the two ends hanging unevenly
    top = (left[-1] + right[-1]) / 2 + Vector((0, -0.03, 0))
    K.blob(lace, top, (0.03, 0.022, 0.026), I["lace"], nu=6, nv=3)
    for e, ln in ((-1, 0.22), (1, 0.14)):
        K.tube(lace, [top, top + Vector((0.025 * e, -0.012, -ln * 0.5)), top + Vector((0.04 * e, -0.012, -ln))],
               [0.009, 0.008, 0.006], I["lace"], count=3, caps=False)
    return s, lace


# the skirt tabs, per side: (centre t, half width t, bottom z, roundness) - uneven widths and lengths, the right side
# cut differently from the left, the back ones longest (an A-line below the belt)
TABS_L = ((-1.24, 0.27, -0.12, 0.06), (-0.55, 0.36, -0.24, 0.08), (0.30, 0.38, -0.28, 0.05), (1.07, 0.40, -0.34, 0.09))
TABS_R = ((-1.20, 0.31, -0.16, 0.07), (-0.46, 0.38, -0.21, 0.05), (0.36, 0.33, -0.30, 0.08), (1.06, 0.42, -0.36, 0.06))


def build_tabs_left(I, tabs=TABS_L):
    """Leather tabs (lappets) on the left half under the belt, over the tunic's skirt: rounded bottoms, flaring out."""
    s = Sub()
    for tc, w, zb, rnd in tabs:
        rows = []
        zz_ = (0.42, 0.27, 0.05, zb)
        for j, z in enumerate(zz_):
            if j < 2:
                # v2: the tops tuck in under the belt and only flare out below its lower edge
                a, b = BELT_A - 0.034 + 0.006 * j, BELT_B - 0.034 + 0.006 * j
                off = 0.0
            else:
                a, b = skirt_dims(z)
                off = 0.038 + 0.014 * j + 0.012 * (j == 3)
            row = []
            for k in range(4):
                f = k / 3
                t = tc + (f - 0.5) * 2 * w
                x, y = K.se(t, a + off, b + off, EXP)
                if V3 and j == 1:
                    # v3: a little more room over the skirt at the back (it poked out there in a running stride)
                    k_ = 1 + 0.014 * smooth(0.32, 0.46, y) / max(0.3, math.hypot(x, y))
                    x, y = x * k_, y * k_
                zz = z
                if j == 3:
                    zz = z + rnd * (2 * f - 1) ** 2
                row.append(Vector((x, y, zz)))
            rows.append(row)
        rows.reverse()
        K.shell(s, rows, 0.02, I["tab"], I["leather_in"], lambda p: Vector((p.x, p.y, 0)).normalized())
    return s


# ---------------------------------------------------------------------------------------------------------------
# belt (Pas)

BELT_A, BELT_B, BELT_Z = 0.758, 0.495, 0.40  # v2: on the closer jerkin, inside the sleeves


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


def build_belt(I, cfg):
    """A broad belt with a brass buckle and a long tongue tucked under itself, a pouch at the left front, the skinning
    knife at the right front, a thong with two feathers and a bead by the buckle, a big pouch (sakwa) at the left back
    hip (v1a)."""
    s = Sub()
    path, nrm = [], []
    for i in range(26):
        t = 2 * PI * i / 26 + PI / 26
        p, n = belt_point(t)
        path.append(p)
        nrm.append(n)
    K.ribbon(s, path, nrm, 0.16, 0.020, I["belt"], I["leather_in"], closed_path=True, inner=False)
    tf = 1.5 * PI
    fp, fn = belt_point(tf)
    bc = fp + fn * 0.033
    buckle(s, bc, fn, Z, 0.17, 0.19, I, r=0.018)
    K.tube(s, [bc + fn * 0.01 + Vector((0, 0, 0.09)), bc + fn * 0.01 - Vector((0, 0, 0.09))], 0.012, I["brass"],
           count=5, metal=True)
    # the tongue: through the buckle, over to the left, tucked down under the belt (its end hangs a little)
    tail = [bc + Vector((-0.02, -0.012, 0.0)), bc + Vector((0.08, -0.018, 0.0)), bc + Vector((0.15, -0.016, -0.03)),
            bc + Vector((0.17, -0.02, -0.11)), bc + Vector((0.165, -0.024, -0.17))]
    K.ribbon(s, tail, [Vector((0, -1, 0))] * len(tail), 0.12, 0.018, I["belt"], I["leather_in"], rims=True)
    K.blob(s, tail[-1] + Vector((0, -0.012, -0.025)), (0.06, 0.018, 0.03), I["brass"], nu=8, nv=4, metal=True)
    pouch(s, t_of_dir(0.66, -0.75), 0.20, 0.10, 0.20, I)
    knife(s, t_of_dir(-0.52, -0.85), I)
    if cfg["rope"] != "hip":
        sakwa(s, t_of_dir(0.42, 0.91), I)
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
    tc = top + F * (d + 0.035) - Z * (h * 0.42)
    antler_tine(s, [tc - R * 0.05 + Z * 0.01, tc, tc + R * 0.05 - Z * 0.012], 0.016, 0.011, I, count=4)
    K.ribbon(s, [p + F * 0.04 + Z * 0.1, p + F * 0.05 - Z * 0.03], [F, F], w * 0.45, 0.012, I["strap"], I["leather_in"])


def sakwa(s, t, I):
    """A bigger soft pouch at the back hip: a rounded bag hanging from two loops, a flap with a brass stud, a short
    leather fringe at the bottom (uneven lengths)."""
    p, n = belt_point(t)
    F = Vector((n.x, n.y, 0)).normalized()
    R = Z.cross(F).normalized()
    w, h, d = 0.28, 0.24, 0.11
    at = p + F * 0.045 + Z * 0.02
    rows = []
    for zl, k in ((-h, 0.64), (-h + 0.05, 0.94), (-h * 0.5, 1.0), (-0.02, 1.0), (0.0, 0.95)):
        c = at + F * (d / 2) + Z * zl
        rows.append(K.ring(c, R, F, w / 2 * k, d / 2 * (0.6 + 0.4 * k), 3.0, 10))
    idx, us, vs = s.grid(rows, I["pouch"])
    s.cap(idx[0], us, vs[0], at + F * (d / 2) - Z * (h + 0.01), I["pouch"], flip=True)
    s.cap(idx[-1], us, vs[-1], at + F * (d / 2) + Z * 0.005, I["pouch"])
    frow = []
    for j, (fy, fz) in enumerate(((0.0, 0.014), (d * 0.55, 0.022), (d + 0.018, 0.0), (d + 0.026, -h * 0.58))):
        row = []
        for k in range(5):
            x = (k / 4 - 0.5) * (w + 0.03)
            zz = fz
            if j == 3:
                zz += h * 0.2 * (2 * (k / 4 - 0.5)) ** 2
            row.append(at + R * x + F * fy + Z * zz)
        frow.append(row)
    K.shell(s, frow, 0.012, I["flap"], I["leather_in"], lambda q: (F + Z).normalized())
    K.blob(s, at + F * (d + 0.04) - Z * (h * 0.5), (0.024, 0.014, 0.024), I["brass"], axes=(R, F, Z), nu=7, nv=3,
           metal=True)
    for k, ln in enumerate((0.07, 0.11, 0.08, 0.12, 0.06, 0.10)):
        x = (k / 5 - 0.5) * (w - 0.04)
        q = at + R * x + F * (d + 0.01) - Z * (h - 0.01)
        K.tube(s, [q, q - Z * ln * 0.5 + F * 0.004, q - Z * ln], [0.010, 0.008, 0.006], I["strap"], count=3, caps=False)
    for e in (-1, 1):
        K.ribbon(s, [p + F * 0.04 + R * (0.08 * e) + Z * 0.09, at + F * 0.012 + R * (0.08 * e) - Z * 0.03], [F, F],
                 0.04, 0.012, I["strap"], I["leather_in"])


def knife(s, t, I):
    """A skinning knife in a plain sheath worn slanted on a frog strap: a broad short sheath with a welt seam, an iron
    bolster, an antler grip wrapped with a thong near the pommel."""
    p, n = belt_point(t)
    F = Vector((n.x, n.y, 0)).normalized()
    D = Vector((-0.78, 0.12, -0.60)).normalized()  # v2: slanting well back towards the right hip (clear of the thigh)
    top = p + F * 0.06 - Z * 0.03
    Wd = D.cross(F).normalized()
    path = [top + D * (0.30 * k / 5) for k in range(6)]
    rad = [(0.028, 0.064), (0.028, 0.066), (0.027, 0.062), (0.025, 0.052), (0.020, 0.038), (0.012, 0.020)]
    K.tube(s, path, rad, I["sheath"], count=8, up=F, n_exp=2.6)
    g0 = top - D * 0.02
    K.tube(s, [g0 + D * 0.03, g0 - D * 0.02], (0.034, 0.05), I["iron"], count=8, up=F, n_exp=2.4, metal=True)
    antler_tine(s, [g0 - D * 0.02, g0 - D * 0.10 + F * 0.004, g0 - D * 0.19 + Wd * 0.01], 0.031, 0.026, I, count=6)
    K.tube(s, [g0 - D * 0.13, g0 - D * 0.165], 0.034, I["lace"], count=6, caps=False)
    K.ribbon(s, [p + F * 0.04 + Z * 0.06, top + F * 0.032 + D * 0.04], [F, F], 0.05, 0.012, I["strap"], I["leather_in"])


def feather_charm(s, t, I):
    """A thong from the belt with a bone bead and two small feathers of different length (a hunter's charm)."""
    p, n = belt_point(t)
    F = Vector((n.x, n.y, 0)).normalized()
    R = Z.cross(F).normalized()
    top = p + F * 0.04 - Z * 0.07
    bead = top - Z * 0.09 + F * 0.01
    K.tube(s, [top, (top + bead) / 2 + F * 0.004, bead], 0.008, I["cord"], count=3, caps=False)
    K.blob(s, bead, (0.022, 0.022, 0.03), I["antler"], nu=6, nv=3)
    for e, ln, ang in ((-1, 0.20, 0.25), (1, 0.15, -0.18)):
        d = (-Z + R * (ang * e * 0.5) + F * 0.12).normalized()
        b0 = bead - Z * 0.02
        plume_card(s, b0, d, F, ln, ln * 0.24, I)


def plume_card(s, base, d, out, ln, wd, I):
    """A double-sided feather card (planar uv in the plume island: 0.10 wide x 0.48 long, the quill at u 0.05)."""
    d = d.normalized()
    side = d.cross(out).normalized()
    nn = side.cross(d).normalized()
    pts = [base, base + d * (ln * 0.12) + side * (wd * 0.35), base + d * (ln * 0.55) + side * (wd * 0.5),
           base + d * ln + nn * (ln * 0.04), base + d * (ln * 0.55) - side * (wd * 0.5),
           base + d * (ln * 0.12) - side * (wd * 0.35), base + d * (ln * 0.5) + nn * (wd * 0.12)]
    uv = [(0.05, 0.0), (0.085, 0.06), (0.10, 0.26), (0.05, 0.48), (0.0, 0.26), (0.015, 0.06), (0.05, 0.24)]
    tris = ((0, 6, 1), (1, 6, 2), (2, 6, 3), (3, 6, 4), (4, 6, 5), (5, 6, 0))
    f = s.verts(pts)
    b = s.verts([q - nn * 0.004 for q in pts])
    for tri in tris:
        s.face([f[k] for k in tri], [uv[k] for k in tri], I["plume"])
        s.face([b[k] for k in reversed(tri)], [uv[k] for k in reversed(tri)], I["plume"])


# ---------------------------------------------------------------------------------------------------------------
# bracers and sleeve ties (Karwasze)


def bracer_drop(y, z):
    """v3: how much the long bracer's upper part is lowered at the front (y < 0, the elbow's crease)."""
    return BRACER_CUT * smooth(0.60, 0.745, z) * smooth(0.0, -0.20, y) ** 1.2


BRACER_CUT = 0.16


def build_bracer_left(I, short=False):
    """The archer's bracer (left forearm): a long tooled cognac shell open on the inside, laced across the opening,
    leather bands top and bottom; short (right wrist): a cuff to mid forearm."""
    s = Sub()
    prof = [(0.25, 0.214), (0.30, 0.216), (0.43, 0.230), (0.54, 0.244), (0.605, 0.256)]
    if short:
        prof = [(0.25, 0.214), (0.31, 0.218), (0.38, 0.224), (0.44, 0.232)]
    isl = I["bracer"]
    if V3:
        # v3: the bracer ~70 % of the forearm (wrist 0.08 .. elbow 0.80), flaring to the elbow, hard and smooth; the
        # right cuff short and plain (its own island, no lattice)
        prof = [(0.25, 0.216), (0.33, 0.221), (0.45, 0.234), (0.57, 0.249), (0.67, 0.262), (0.745, 0.272)]
        if short:
            prof = [(0.25, 0.214), (0.30, 0.217), (0.355, 0.222)]
            isl = I["cuff_r"]
    T0 = 2.02  # v2: wider opening on the body side (the forearm rests on the belt there)
    rows = [K.ring(Vector((AX, 0, z)), X, Y, r + 0.004, r + 0.014, 2.3, 11, t0=-T0, t1=T0,
                   mod=lambda t, z=z: 1 + 0.012 * math.sin(4 * t + 9 * z)) for z, r in prof]
    if V3 and not short:
        # the top edge cut lower over the elbow's crease (front) than at its point (back): room for a bent elbow
        rows = [[Vector((q.x, q.y, q.z - bracer_drop(q.y, q.z))) for q in row] for row in rows]
    K.shell(s, rows, 0.024 if not V3 else 0.028, isl, I["leather_in"], lambda p: Vector((p.x - AX, p.y, 0)).normalized())
    if V3 and short:
        path, nrm = [], []
        z, r = prof[-1][0] + 0.008, prof[-1][1] + 0.016
        for i in range(9):
            t = -1.96 + 3.92 * i / 8
            x, y = K.se(t, r, r + 0.01, 2.2)
            path.append(Vector((AX + x, y, z + 0.005 * math.sin(2 * t))))
            nrm.append(Vector((x, y, 0)).normalized())
        K.ribbon(s, path, nrm, 0.032, 0.010, I["strap"], I["leather_in"], inner=False)
        return s
    if V3:
        # a curved brass plate on the outside where the string slaps, two iron rivets
        pr = [K.ring(Vector((AX, 0, z)), X, Y, rr + 0.022, rr + 0.032, 2.3, 5, t0=-0.46, t1=0.46)
              for z, rr in ((0.41, 0.236), (0.49, 0.244), (0.575, 0.252))]
        K.shell(s, pr, 0.008, I["brass"], I["brass"], lambda p: Vector((p.x - AX, p.y, 0)).normalized(), metal=True)
        for z, rr in ((0.425, 0.238), (0.56, 0.250)):
            K.blob(s, Vector((AX + rr + 0.032, -0.0, z)), (0.012, 0.016, 0.016), I["iron"], nu=5, nv=2, metal=True)
    ztop = prof[-1][0] + 0.01
    for z, r, ph in ((ztop, prof[-1][1] + 0.012, 0.0), (0.255, 0.228, 0.6)):
        # v2: the bands are open on the body side like the shell (the forearm rests against the hip there)
        path, nrm = [], []
        for i in range(9):
            t = -1.96 + 3.92 * i / 8
            x, y = K.se(t, r, r + 0.01, 2.2)
            zz = z + 0.006 * math.sin(2 * t + ph)
            if V3:
                zz -= bracer_drop(y, zz)
            path.append(Vector((AX + x, y, zz)))
            nrm.append(Vector((x, y, 0)).normalized())
        K.ribbon(s, path, nrm, 0.04, 0.012, I["strap"], I["leather_in"], inner=False)
    # v2: the lacing is a laced seam on the front of the forearm (zigzag between two eyelet rows, uneven pull)
    n = (6 if not V3 else 8) if not short else 3
    zs = [0.31 + ((prof[-1][0] - 0.36) if not V3 else 0.29) * k / (n - 1) + (0.008 * ((k * 7) % 3 - 1)) for k in range(n)]
    pts = []
    for k, z in enumerate(zs):
        r = float(np.interp(z, [q[0] for q in prof], [q[1] for q in prof])) + 0.020
        t = (-1.28 if k % 2 == 0 else -1.86) + 0.05 * math.sin(3.1 * k)
        x, y = K.se(t, r, r + 0.01, 2.3)
        pts.append(Vector((AX + x, y, z)))
    K.tube(s, pts, 0.010, I["lace"], count=3)
    if not short and not V3:
        # a brass stud plate on the outside (where the string slaps)
        pc = Vector((AX + 0.255, 0.0, 0.46))
        K.disc(s, pc, X, Z, 0.055, 0.012, I["brass"], I["brass"], count=10, rows=2, metal=True, dome=0.01)
    return s


def build_sleeve_tie_left(I):
    """A thong tied round the sleeve above the elbow (gathers the loose linen: the sleeve puffs above it)."""
    s = Sub()
    z = 0.98
    r = sleeve_r(z) + 0.024
    T0, T1 = -0.62 * PI, 0.62 * PI
    path = []
    for i in range(10):
        t = T0 + (T1 - T0) * i / 9
        x, y = K.se(t, r, r + 0.006, 2.2)
        path.append(Vector((AX + x, y, z + 0.012 * math.sin(t))))
    K.tube(s, path, 0.014, I["lace"], count=3, caps=False)
    kn = path[0] + Vector((0.0, 0.0, 0.0))
    K.blob(s, path[5] + Vector((0.018, -0.01, 0)), (0.024, 0.02, 0.024), I["lace"], nu=6, nv=3)
    q = path[5] + Vector((0.03, -0.012, 0))
    for dz, dy in ((-0.11, -0.01), (-0.08, 0.02)):
        K.tube(s, [q, q + Vector((0.008, dy * 0.5, dz * 0.5)), q + Vector((0.006, dy, dz))], [0.009, 0.008, 0.006],
               I["lace"], count=3, caps=False)
    return s



# ---------------------------------------------------------------------------------------------------------------
# capelet, hood / collar and kerchief, clasp (Peleryna)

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
    """0 at the back, 1 where the capelet's top comes round over the shoulders to the chest."""
    return max(smooth(D2R(25), D2R(-40), phi), smooth(D2R(155), D2R(220), phi))


def neck_line(bvh, phi):
    z = 1.77 - 0.10 * front_k(phi)
    return hull_r1(bvh, phi, z) + 0.035, z


MEAS = {}

CAPE = dict(ncol=33, nrow=6, folds=6, fold=0.035, flare=0.11, flare_side=0.16, arm_room=0.045,
            z_front=1.30, z_side=1.06, z_back=0.96)


def cape_phi(f, u):
    """The capelet's angle across (u 0 = the left front edge, 0.5 = the back's centre, 1 = the right front edge):
    nearly closed at the throat (the clasp bridges the gap), opening a little towards the hem."""
    ph0 = D2R(-64) + D2R(12) * smooth(0.0, 1.0, f)
    return ph0 + (PI - 2 * ph0) * u


def cape_dags(seed):
    """Uneven dagged tongues along the hem: (centre u, half width, depth, pointedness) - each its own size."""
    rng = np.random.default_rng(seed)
    out = []
    u = 0.02
    while u < 0.98:
        w = float(rng.uniform(0.028, 0.06))
        c = u + w
        if c > 0.97:
            break
        out.append((c, w, float(rng.uniform(0.07, 0.16)) * (0.6 if abs(c - 0.5) > 0.42 else 1.0),
                    float(rng.uniform(0.9, 1.8))))
        u = c + w + float(rng.uniform(0.0, 0.02))
    return out


def dag_dz(dags, u):
    dz = 0.0
    for c, w, a, pt in dags:
        dz = min(dz, -a * max(0.0, 1.0 - abs(u - c) / w) ** pt)
    return dz


def cape_hem_z(ph):
    """The hem's height by the angle: highest at the front edges, over the arms a little lower, lowest at the back."""
    phn = ph if ph <= PI / 2 else PI - ph  # fold the right half onto the left
    back = smooth(D2R(10), D2R(85), phn)
    front = smooth(D2R(-20), D2R(-60), phn)
    return CAPE["z_side"] + (CAPE["z_back"] - CAPE["z_side"]) * back + (CAPE["z_front"] - CAPE["z_side"]) * front


def build_capelet(I, hull, cfg):
    s = Sub()
    ncol, nrow = CAPE["ncol"], CAPE["nrow"]
    dags = cape_dags(cfg["seed"])
    rows = []
    prev = None
    for j in range(nrow):
        f = j / (nrow - 1)
        phs, zs, rs = [], [], []
        for i in range(ncol):
            u = i / (ncol - 1)
            ph = cape_phi(f, u)
            rt, zt = neck_line(hull, ph)
            zb = cape_hem_z(ph)
            z = zt - 0.02 + (zb - (zt - 0.02)) * f
            phs.append(ph)
            zs.append(z)
            rs.append(hull_r(hull, ph, z) + 0.05 + CAPE["arm_room"] * abs(math.cos(ph)))
        rs = [max(rs[k] - 0.55 * abs(phs[i] - phs[k]) for k in range(ncol)) for i in range(ncol)]
        row, base = [], []
        for i in range(ncol):
            u = i / (ncol - 1)
            ph, z, r = phs[i], zs[i], rs[i]
            if prev is not None:
                r = max(r, prev[i][0] - 0.25 * (prev[i][1] - z))
            base.append((r, z))
            # soft folds of uneven depth (no even pleats)
            fold = math.cos(2 * PI * CAPE["folds"] * (u - 0.5) + 0.8 * math.sin(7.3 * u))
            dep = CAPE["fold"] * (0.6 + 0.4 * math.sin(11.1 * u + 0.5))
            ro = r + (CAPE["flare"] + CAPE["flare_side"] * abs(math.cos(ph))) * f ** 1.2 + dep * (0.5 + 0.5 * fold) * f
            if j == 0:
                ro = max(neck_line(hull, ph)[0], rs[i])
            if j == nrow - 1:
                z = z + dag_dz(dags, u) - 0.012 * math.sin(13.7 * i + 0.4)
            elif j == nrow - 2:
                z = z + 0.25 * dag_dz(dags, u)
            row.append(Vector((math.cos(ph) * ro, math.sin(ph) * ro, z)))
        prev = base
        rows.append(row)
    rows.reverse()  # hem first: v grows upwards
    hem = rows[0]
    n = len(hem)
    MEAS["peleryna"] = {"rabek_tyl_z": round(min(hem[i].z for i in range(n) if abs(i / (n - 1) - 0.5) < 0.08), 3),
                        "rabek_bok_z": round(hem[n // 6].z, 3), "jezyki": len(dags)}
    io, us, vs, ii = K.shell(s, rows, 0.02, I["cape"], I["cape_in"], lambda p: Vector((p.x, p.y, 0.2)).normalized())
    I["cape"].params["us"] = us
    I["cape"].params["vs"] = vs
    rows.reverse()
    return s, rows


def cape_w(p):
    """The capelet goes with the chest; the strips over the arms go with the arms (below the shoulder line)."""
    ph = math.atan2(p.y, p.x)
    if ph < -PI / 2:
        ph += 2 * PI
    kz = smooth(1.42, 1.18, p.z)
    kl = 0.95 * smooth(D2R(58), D2R(22), ph) * kz * smooth(D2R(-75), D2R(-40), ph)
    kr = 0.95 * smooth(D2R(122), D2R(158), ph) * kz * smooth(D2R(255), D2R(220), ph)
    rest = 1 - kl - kr
    w = {"UpperTorso": rest}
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


def build_roll(I, hull, big=1.0, collar=False):
    """The hood's soft roll round the back of the neck (v1a) / a standing collar band (v1b)."""
    s = Sub()
    path, rad = [], []
    n = 17
    for i in range(n):
        ph = D2R(-58) + (D2R(238) - D2R(-58)) * i / (n - 1)
        r, z = neck_line(hull, ph)
        back = math.sin(max(0.0, min(PI, ph)))
        if collar:
            path.append(Vector((math.cos(ph) * (r + 0.03), math.sin(ph) * (r + 0.03), z + 0.07)))
            rad.append((0.035, 0.085))
        else:
            path.append(Vector((math.cos(ph) * (r + 0.05 + 0.03 * back), math.sin(ph) * (r + 0.05 + 0.03 * back),
                                z + 0.005 - 0.035 * back)))
            k = 0.62 + 0.38 * back
            rad.append((0.08 * k * big, 0.11 * k * big))
    K.tube(s, path, rad, I["roll"], count=6, up=Z, mod=lambda t: 1 + 0.10 * math.sin(3 * t + 0.7))
    return s, path


def hood_point(cbvh, ph, z, off, zcap=1.70):
    zq = min(z, zcap)
    p, n = surface_pt(cbvh, ph, zq, 0.0)
    rise = max(0.0, z - zcap)
    return p + n * off + Z * rise + Vector((math.cos(ph), math.sin(ph), 0)) * (0.35 * rise), n


HOOD = dict(w=44, top=1.86, l=0.50, puff=0.17)


def build_hood(I, cbvh, drop):
    """The hood down on the back: a soft bag of cloth from a gathered bulge at the nape (it rises over the roll) to a
    blunt, slightly crooked point on the shoulder blades; a rolled hem along its outline."""
    nj, nk = 7, 9
    hw, top, hl, puff = D2R(HOOD["w"]), HOOD["top"], HOOD["l"], HOOD["puff"]
    if V3:
        # v3: flatter cloth (less of a lump), a little longer, two folds pressed in at sx -0.45 / +0.40
        hl, puff = hl + 0.06, puff * 0.62
        nk = 11
    rows = []
    for j in range(nj):
        f = j / (nj - 1)
        w = hw * (1 - 0.8 * f ** 1.5) * (0.9 + 0.3 * math.sin(PI * f)) + D2R(3)
        row = []
        for k in range(nk):
            sx = 2 * k / (nk - 1) - 1
            ph = PI / 2 + sx * w + D2R(5) * f * f  # the point leans a little to the right
            z = top - hl * f - 0.05 * (1 - sx * sx) * f * (1 - f) * 4 + 0.03 * sx * f
            env = 0.14 + puff * math.exp(-((f - 0.18) / 0.28) ** 2)
            off = 0.035 + env * max(0.0, math.cos(sx * PI / 2)) ** 0.75
            if V3:
                fo = math.exp(-((sx + 0.45) / 0.13) ** 2) + 0.8 * math.exp(-((sx - 0.40) / 0.12) ** 2)
                off = max(0.03, off - 0.045 * fo * math.sin(PI * min(1.0, f * 1.3 + 0.1)))
            row.append(hood_point(cbvh, ph, z, off)[0])
        rows.append(row)
    rows.reverse()
    K.shell(drop, rows, 0.022, I["hood"], I["cape_in"], lambda p: Vector((p.x, p.y, 0.3)).normalized())
    MEAS["kaptur"] = {"gora_z": round(max(q.z for q in rows[-1]), 3), "czubek_z": round(rows[0][nk // 2].z, 3)}
    rows.reverse()
    edge = [rows[j][0] for j in range(nj)] + [rows[j][nk - 1] for j in reversed(range(nj - 1))]
    rim = [q + Vector((q.x, q.y, 0)).normalized() * 0.012 for q in edge]
    if V3:
        K.tube(drop, rim, (0.034, 0.024), I["hoodrim"], count=4, up=Z, caps=False)
    else:
        K.tube(drop, rim, (0.028, 0.02), I["roll"], count=4, up=Z, caps=False)
    return rows


def build_kerchief(I, cbvh, roll_path):
    """v1b: a cream kerchief knotted at the throat, its triangle lying over the capelet on the back (point between the
    shoulder blades), a rust border stripe painted; two short knot ends at the front."""
    s = Sub()
    nj, nk = 6, 9
    rows = []
    for j in range(nj):
        f = j / (nj - 1)
        w = D2R(52) * (1 - f) ** 1.1 + D2R(2)
        row = []
        for k in range(nk):
            sx = 2 * k / (nk - 1) - 1
            ph = PI / 2 + sx * w + D2R(4) * f
            z = 1.73 - 0.47 * f - 0.04 * (1 - sx * sx) * f
            p, _ = surface_pt(cbvh, ph, z, 0.03 + 0.02 * math.sin(PI * f))
            row.append(p)
        rows.append(row)
    rows.reverse()
    K.shell(s, rows, 0.012, I["kerch"], I["cape_in"], lambda p: Vector((p.x, p.y, 0.2)).normalized())
    a, b, cy = torso_dims(1.66)
    kn = Vector((0.0, cy - b - 0.14, 1.66))
    K.blob(s, kn, (0.07, 0.05, 0.055), I["kerch"], nu=7, nv=3, bump=lambda th, ph: 1 + 0.15 * math.sin(3 * th))
    for e, ln in ((-1, 0.16), (1, 0.12)):
        q0 = kn + Vector((0.03 * e, -0.02, -0.02))
        pts = [q0, q0 + Vector((0.03 * e, -0.03, -ln * 0.5)), q0 + Vector((0.05 * e, -0.03, -ln))]
        K.tube(s, pts, [(0.03, 0.012), (0.035, 0.01), (0.04, 0.008)], I["kerch"], count=4, up=Vector((0, -1, 0)),
               caps=False)
    return s


def build_clasp(I, cape_rows):
    """A brass ring brooch (penannular, with two knobbed ends and a pin across) at the throat, a cord from it to each
    front corner of the capelet."""
    s = Sub()
    top = cape_rows[0]
    lc, rc = top[0], top[-1]
    a, b, cy = torso_dims(1.55)
    c = Vector((0.0, cy - b - JERK_OFF - 0.085, 1.55))
    fwd = Vector((0, -1, 0.15)).normalized()
    ux = X
    uy = fwd.cross(ux).normalized()
    if uy.z < 0:
        uy = -uy
    r = 0.085
    pts = [c + ux * (r * math.cos(t)) + uy * (r * math.sin(t)) for t in
           (D2R(-60) + D2R(300) * i / 13 for i in range(14))]
    K.tube(s, pts, 0.017, I["brass"], count=5, up=fwd, metal=True, caps=False)
    for q in (pts[0], pts[-1]):
        K.blob(s, q, (0.026, 0.026, 0.026), I["brass"], nu=6, nv=3, metal=True)
    K.tube(s, [c - uy * 0.02 + ux * 0.11 + fwd * 0.012, c + uy * 0.03 - ux * 0.11 + fwd * 0.012], 0.010, I["iron"],
           count=4, metal=True)
    for e, corner in ((1, lc), (-1, rc)):
        q = c + Vector((0.08 * e, 0.01, 0.0))
        mid = (q + corner) / 2 + Vector((0, -0.04, -0.02))
        K.tube(s, [q, mid, corner + Vector((0, -0.01, -0.02))], 0.012, I["cord"], count=4, caps=False)
    return s



# ---------------------------------------------------------------------------------------------------------------
# quiver, straps, rope, bow (Kolczan)


def sling_path(bvh, x_sh, front_end, back_end, lift_f=0.016, lift_b=0.016, width=0.10, nk=18):
    """A strap / rope path from `front_end` up across the chest, over the shoulder at x `x_sh` and down the back to
    `back_end` (None: front and shoulder only), lying on the outermost surface of `bvh` (rays from far outside in,
    lifted over everything under its width). Returns points and normals from the front end to the back end."""
    A = Vector((x_sh, 0.0, 1.84))

    def side_path(Bp, sgn, lift0):
        path, nrm = [], []
        dirv = (Bp - A).normalized()
        perp = Vector((-dirv.z, 0.0, dirv.x))
        for k in range(nk):
            f = k / (nk - 1)
            q = A + (Bp - A) * f
            d = Vector((0.0, sgn, 0.25 * (1 - f)))
            loc, n = ray_out(bvh, Vector((q.x, 0.0, q.z)), d)
            if loc is None:
                continue
            lift = 0.0
            hw = width / 2 + 0.01
            for e in (-1, -0.5, 0.0, 0.5, 1):
                qe = q + perp * (hw * e)
                le, _ = ray_out(bvh, Vector((qe.x, 0.0, qe.z)), d)
                if le is not None:
                    lift = max(lift, (le - (loc + perp * (hw * e))).dot(n))
            path.append(loc + n * (lift0 + lift))
            nrm.append(n)
        return path, nrm

    fp, fn = side_path(front_end, -1.0, lift_f)
    fp = bridge(fp, fn)
    top = []
    angs = [PI * k / 8 for k in range(1, 8)] if back_end is not None else [PI / 2 * k / 4 for k in range(1, 5)]
    for ang in angs:
        d = Vector((0.0, -math.cos(ang), math.sin(ang)))
        loc, n = ray_out(bvh, Vector((A.x, 0.0, 1.55)), d)
        if loc is not None:
            # v2: lifted over everything under its width here too (the hood roll at the neck)
            lift = 0.0
            hw = width / 2 + 0.01
            for e in (-1, -0.5, 0.5, 1):
                le, _ = ray_out(bvh, Vector((A.x + hw * e, 0.0, 1.55)), d)
                if le is not None:
                    lift = max(lift, (le - (loc + X * (hw * e))).dot(n))
            top.append((loc + n * (max(lift_f, lift_b) + lift), n))
    # v2: no folding back: up the front the strap only climbs, and over the shoulder it only moves backwards
    up, upn = [], []
    for p_, n_ in zip(reversed(fp), reversed(fn)):
        if not up or p_.z > up[-1].z + 0.005:
            up.append(p_)
            upn.append(n_)
    top = [(p_, n_) for p_, n_ in top if p_.y > up[-1].y + 0.02]
    path = up + [p for p, _ in top]
    nrm = upn + [n for _, n in top]
    if back_end is not None:
        bp, bn = side_path(back_end, 1.0, lift_b)
        bp = bridge(bp, bn)
        path += bp
        nrm += bn
    return path, nrm


def bridge(path, nrm, drop=0.035):
    """v2: where the surface falls away under a strap (off the capelet's hem onto the jerkin) the strap does not dive
    after it: no point lies more than `drop` further in than its neighbours (it spans the step like real leather)."""
    path = [Vector(p) for p in path]
    for _ in range(4):
        for i in range(len(path)):
            r = Vector((path[i].x, path[i].y)).length
            need = 0.0
            for j in (i - 1, i + 1):
                if 0 <= j < len(path):
                    need = max(need, Vector((path[j].x, path[j].y)).length - drop - r)
            if need > 0:
                rad = Vector((path[i].x, path[i].y, 0.0)).normalized()
                path[i] = path[i] + rad * min(need, 0.06)
    return path


def build_rope_bandolier(I, bvh):
    """v1a: a coil of hemp rope slung from the right shoulder across the chest and the back to the left hip: three
    loose strands side by side (each wandering a little), whipped together with cord in three places, the ends tucked
    under the belt."""
    s = Sub()
    fe = belt_point(t_of_dir(0.72, -0.69))[0] + Vector((0.0, -0.02, 0.12))
    be = belt_point(t_of_dir(0.66, 0.75))[0] + Vector((0.0, 0.02, 0.12))
    path, nrm = sling_path(bvh, -0.60, fe, be, lift_f=0.055, lift_b=0.055, width=0.16, nk=10)
    T, N, B = K.frames(path, nrm)
    for kk, (ob, ph) in enumerate(((-0.055, 0.0), (0.0, 2.1), (0.055, 4.2))):
        pts = []
        for i, p in enumerate(path):
            w = ph + i * 0.7
            pts.append(p + B[i] * (ob + 0.012 * math.sin(w)) + N[i] * (0.012 * math.cos(w) + (0.014 if kk == 1 else 0)))
        K.tube(s, pts, 0.030, I["rope"], count=4, up=list(N), caps=True)
    for i in (2, len(path) // 2 - 1, len(path) - 4):
        for dd in (-0.025, 0.025):
            c = path[i] + T[i] * dd + N[i] * 0.01
            ring = [c + B[i] * (0.105 * math.cos(2 * PI * q / 8)) + N[i] * (0.055 * math.sin(2 * PI * q / 8))
                    for q in range(8)]
            K.tube(s, ring, 0.012, I["cord"], count=3, closed_path=True, up=T[i])
    MEAS["lina"] = {"punkty": len(path), "pasma": 3}
    return s


def build_rope_coil(I, t):
    """v1b: a coil of rope hanging at the back hip from a thong: four loops of slightly different size, whipped at
    the top and the bottom."""
    s = Sub()
    p, n = belt_point(t)
    F = Vector((n.x, n.y, 0)).normalized()
    R = Z.cross(F).normalized()
    c = p + F * 0.22 - Z * 0.08  # v2: higher and further out (the tabs swing back into it in a running stride)
    for k, (rr, df, ph) in enumerate(((0.145, 0.0, 0.0), (0.128, 0.04, 0.9), (0.155, 0.075, 1.7), (0.136, 0.11, 2.6))):
        ring = []
        for q in range(12):
            a = 2 * PI * q / 12
            r = rr * (1 + 0.04 * math.sin(3 * a + ph))
            ring.append(c + R * (0.022 * k - 0.033) - Z * (0.012 * k) + F * (df + 0.01 * math.sin(2 * a + ph)) + R * (r * math.cos(a)) + Z * (r * 1.1 * math.sin(a)))
        K.tube(s, ring, 0.026, I["rope"], count=5, closed_path=True, up=F)
    for zz in (0.16, -0.16):
        cc = c + F * 0.045 + Z * zz
        ring = [cc + F * (0.085 * math.cos(2 * PI * q / 8)) + R * (0.05 * math.sin(2 * PI * q / 8)) for q in range(8)]
        K.tube(s, ring, 0.012, I["cord"], count=3, closed_path=True, up=Z)
    K.ribbon(s, [p + F * 0.04 + Z * 0.06, c + F * 0.02 + Z * 0.17], [F, F], 0.05, 0.012, I["strap"], I["leather_in"])
    return s


def back_y(bvh, x, z):
    loc, _ = ray_out(bvh, Vector((x, 0.0, z)), Y)
    return loc.y if loc else 0.5


QUIVER_B, QUIVER_T = Vector((-0.38, 0.0, 0.36)), Vector((0.56, 0.0, 1.64))
QUIVER_RA, QUIVER_RB = 0.13, 0.19  # depth (off the back) and width across the back
FAN_OUT = Vector((0.0, 0.03, 0.19))  # v3: the arrows' fan leans out over the left shoulder, away from the head


def quiver_frame(bvh):
    """The quiver's straight axis riding over the back: its foot and mouth offsets from the farthest surface under each
    half (plus the radius), so it leans on the back along its length."""
    ax = (QUIVER_T - QUIVER_B).normalized()
    W = Y.cross(ax).normalized()
    lo, hi = [], []
    for j in range(13):
        f = j / 12
        q = QUIVER_B + (QUIVER_T - QUIVER_B) * f
        for dw in (-0.13, 0.0, 0.13):
            y = back_y(bvh, q.x + W.x * dw, q.z + W.z * dw)
            (lo if f < 0.5 else hi).append((f, y))
    # the lowest straight line clear of every sample (the quiver leans on the highest points under it)
    sm = lo + hi
    c = QUIVER_RA + 0.015
    best = None
    ys = [y for _, y in sm]
    for k in range(121):
        yt = min(ys) + c + 0.006 * k
        yb = max((y + c - yt * f) / (1 - f) for f, y in sm if f < 0.999)
        yb = max(yb, max(y + c for f, y in sm if f >= 0.999) if any(f >= 0.999 for f, _ in sm) else yb)
        cost = yb + 1.4 * yt
        if best is None or cost < best[0]:
            best = (cost, yb, yt)
    _, yb, yt = best
    Bq = Vector((QUIVER_B.x, yb, QUIVER_B.z))
    Tq = Vector((QUIVER_T.x, yt, QUIVER_T.z))
    return Bq, Tq


def build_quiver(I, bvh, rng):
    """The signature: a big quiver slung diagonally on the back (foot at the right hip, mouth over the left shoulder),
    oval (wider across the back), tooled reddish leather with a laced seam, a dark stiffened mouth collar, two brass
    bands, a hardened leather foot cap with a short fringe, a small pocket with a flap on its outside, two strap
    loops; eleven arrows fanned out of the mouth with long cream / barred / grey fletchings of different length and
    turn, two long barred feathers tucked at the mouth."""
    s = Sub()
    Bq, Tq = quiver_frame(bvh)
    ax = (Tq - Bq).normalized()
    L = (Tq - Bq).length
    up = Vector((0.0, 1.0, 0.0))
    prof = [(0.0, 0.86), (0.04, 0.95), (0.25, 1.0), (0.55, 1.02), (0.80, 1.03), (0.93, 1.06)]
    path = [Bq + ax * (L * f) for f, _ in prof]
    rad = [(QUIVER_RA * k, QUIVER_RB * k) for _, k in prof]
    K.tube(s, path, rad, I["quiver"], count=12, up=up, n_exp=2.3, caps=False)
    T_, N_, B_ = K.frames(path, up)
    I["quiver"].params["L"] = L
    # the mouth collar (dark, stiffened, a little wider) and its rim
    m0, m1 = Bq + ax * (L * 0.92), Bq + ax * L
    K.tube(s, [m0, m1], [(QUIVER_RA * 1.10, QUIVER_RB * 1.10), (QUIVER_RA * 1.16, QUIVER_RB * 1.16)], I["qmouth"],
           count=12, up=up, n_exp=2.3, caps=False)
    # the foot cap
    K.blob(s, Bq - ax * 0.015, (QUIVER_RA * 0.92, QUIVER_RB * 0.92, 0.06), I["qcap"],
           axes=(N_[0], B_[0], ax), nu=12, nv=3)
    # brass bands
    for f, k in ((0.09, 0.97), (0.86, 1.06)):
        c = Bq + ax * (L * f)
        if V3:
            # v3: broad flat bands (twice the v2 tube's width) that read from the game camera
            pts, nrm = [], []
            for i in range(14):
                a = 2 * PI * i / 14
                pts.append(c + N_[0] * ((QUIVER_RA * k + 0.008) * math.cos(a)) + B_[0] * ((QUIVER_RB * k + 0.008) * math.sin(a)))
                nrm.append(N_[0] * math.cos(a) + B_[0] * math.sin(a))
            K.ribbon(s, pts, nrm, 0.046, 0.010, I["brass"], I["brass"], closed_path=True, metal=True, inner=False)
            continue
        ring = [c + N_[0] * ((QUIVER_RA * k + 0.01) * math.cos(2 * PI * i / 14)) +
                B_[0] * ((QUIVER_RB * k + 0.01) * math.sin(2 * PI * i / 14)) for i in range(14)]
        K.tube(s, ring, 0.011, I["brass"], count=3, closed_path=True, up=ax, metal=True)
    # strap loops (dark leather) round the quiver at 0.22 and 0.72
    for f in (0.24, 0.70):
        c = Bq + ax * (L * f)
        pts, nrm = [], []
        for i in range(14):
            a = 2 * PI * i / 14
            d = N_[0] * ((QUIVER_RA + 0.014) * math.cos(a)) + B_[0] * ((QUIVER_RB + 0.014) * math.sin(a))
            pts.append(c + d)
            nrm.append(N_[0] * math.cos(a) + B_[0] * math.sin(a))
        K.ribbon(s, pts, nrm, 0.055, 0.012, I["strap"], I["leather_in"], closed_path=True, inner=False)
    # the pocket on the outside (facing away from the back), lower third, with a flap and a brass stud
    pc = Bq + ax * (L * 0.40)
    o = N_[0]
    w, h, d = 0.17, 0.22, 0.05
    base = pc + o * (QUIVER_RA - 0.01)
    rows = []
    for k, zl in enumerate((-h / 2, -h / 4, h / 4, h / 2)):
        kk = 0.85 if k in (0, 3) else 1.0
        rows.append([base + ax * zl + B_[0] * (w / 2 * kk * sx) + o * (d * kk * (1 - abs(sx) ** 2) + 0.02)
                     for sx in (-1.0, -0.4, 0.4, 1.0)])
    K.shell(s, rows, 0.012, I["qpocket"], I["leather_in"], lambda q: o)
    fl = [[base + ax * (h / 2 + 0.01) + B_[0] * (w / 2 * sx) + o * (d + 0.035),
           base + ax * (h / 2 - 0.06) + B_[0] * (w / 2 * sx) + o * (d + 0.045 - 0.01 * abs(sx)),
           base + ax * (h / 2 - 0.12 - 0.02 * (1 - sx * sx)) + B_[0] * (w / 2 * sx * 0.96) + o * (d + 0.04)]
          for sx in (-1.0, -0.33, 0.33, 1.0)]
    fl = [list(r) for r in zip(*fl)]
    K.shell(s, fl, 0.01, I["flap"], I["leather_in"], lambda q: o)
    K.blob(s, base + ax * (h / 2 - 0.13) + o * (d + 0.055), (0.02, 0.02, 0.014), I["brass"], axes=(B_[0], ax, o),
           nu=6, nv=3, metal=True)
    # a short fringe under the foot cap (uneven)
    for k, (dw, ln) in enumerate(((-0.07, 0.10), (-0.025, 0.15), (0.02, 0.09), (0.065, 0.13))):
        q = Bq - ax * 0.05 + B_[0] * dw + N_[0] * 0.03
        K.tube(s, [q, q - ax * (ln * 0.5) - Z * 0.02, q - ax * ln - Z * 0.05], [0.010, 0.008, 0.006], I["strap"],
               count=3, caps=False)
    # arrows: shafts from inside past the mouth, three vanes (double-sided cards), nocks; a fan, no two alike
    mouth = Bq + ax * L
    arrows = []
    for k in range(11):
        a = 2 * PI * (k * 0.618 % 1.0)
        rr = 0.75 * math.sqrt((k + 0.5) / 11)
        arrows.append((rr * math.cos(a), rr * math.sin(a)))
    isls = ("fletch", "fletch", "fletch3", "fletch", "fletch2", "fletch", "fletch", "fletch3", "fletch", "fletch2",
            "fletch")
    for kk, (a, b) in enumerate(arrows):
        q0 = mouth + N_[-1] * (a * QUIVER_RA) + B_[-1] * (b * QUIVER_RB) - ax * 0.12
        spread = 0.30 + 0.14 * rng.random()
        d = (ax + N_[-1] * (a * spread) + B_[-1] * (b * spread * 1.2)).normalized()
        ln = 0.80 + 0.20 * rng.random()
        if V3:
            # v3: a higher, wider fan (longer arrows, the spread pushed away from the head)
            spread = 0.44 + 0.16 * rng.random()
            d = (ax + N_[-1] * (a * spread) + B_[-1] * (b * spread * 1.3) + FAN_OUT).normalized()
            ln = 1.02 + 0.24 * rng.random()
        p1 = q0 + d * ln
        K.tube(s, [q0, p1], 0.012, I["shaft_w"], count=3, caps=False)
        fl_ = 0.28 + 0.06 * rng.random()
        fw = 0.085 + 0.03 * rng.random()
        if V3:
            fl_, fw = fl_ * 1.15, fw * 1.2
        rot0 = rng.random() * 2 * PI
        for rr_ in range(3):
            ang = rot0 + rr_ * 2 * PI / 3
            side = (N_[-1] * math.cos(ang) + B_[-1] * math.sin(ang))
            side = (side - d * side.dot(d)).normalized()
            q_a, q_b = p1 - d * fl_, p1 - d * 0.035
            vane = [q_a, q_b, q_b + side * (fw * 0.55), q_a + side * fw + d * 0.03]
            nv = d.cross(side).normalized()
            vb = [v - nv * 0.003 for v in vane]
            f = s.verts(vane + vb)
            uv = [(0.0, 0.0), (0.0, 0.26), (0.045, 0.245), (0.075, 0.03)]
            s.face([f[0], f[1], f[2], f[3]], uv, I[isls[kk]])
            s.face([f[7], f[6], f[5], f[4]], list(reversed(uv)), I[isls[kk]])
    # two long barred feathers tucked at the mouth's outer side, leaning out
    for e, ln, tw in ((1, 0.46, 0.10), (-1, 0.38, -0.06)):
        b0 = mouth + N_[-1] * (QUIVER_RA * 1.15) + B_[-1] * (0.05 * e) - ax * 0.10
        dd = (ax + N_[-1] * 0.45 + B_[-1] * (0.30 * e + tw)).normalized()
        if V3:
            # v3: ~50 % longer, dark and barred, leaning out past the fan
            ln = ln * 1.5
            dd = (ax + N_[-1] * 0.40 + B_[-1] * (0.30 * e + tw) + FAN_OUT * 0.8).normalized()
        plume_card(s, b0, dd, N_[-1], ln, 0.09 if not V3 else 0.11, I)
    MEAS["kolczan"] = {"dlugosc": round(L, 3), "strzaly": len(arrows), "stopa": [round(c, 3) for c in Bq],
                       "wylot": [round(c, 3) for c in Tq],
                       "lotki_najwyzej_z": round(max(q.z for q in s.co), 3),
                       "lotki_najdalej_x": round(max(q.x for q in s.co), 3)}
    loop_top = Bq + ax * (L * 0.70) - B_[0] * (QUIVER_RB + 0.01)
    return s, loop_top


def build_strap(I, bvh, front_end, x_sh=0.50):
    """The quiver's strap: from its buckle at the right hip in front up across the chest, over the left shoulder;
    a brass buckle on the chest, small holes painted."""
    s = Sub()
    path, nrm = sling_path(bvh, x_sh, front_end, None, lift_f=0.045, width=0.14, nk=20)
    K.ribbon(s, path, nrm, 0.10, 0.02, I["qstrap"], I["leather_in"], inner=False)
    k = int(len(path) * 0.55)
    buckle(s, path[k] + nrm[k] * 0.012, nrm[k], (path[k + 1] - path[k - 1]).normalized(), 0.12, 0.10, I, r=0.012)
    # v2: the feather charm hangs from the strap under the buckle (on the belt it hit the thigh in a running stride)
    j = k - 3
    strap_charm(s, path[j] + nrm[j] * 0.02, nrm[j], I)
    return s, path, nrm


def strap_charm(s, top, n, I):
    """A thong with a bone bead and two small feathers of different length (a hunter's charm), lying on the chest."""
    F = Vector((n.x, n.y, 0)).normalized()
    R = Z.cross(F).normalized()
    bead = top - Z * 0.08 + F * 0.012
    K.tube(s, [top, (top + bead) / 2 + F * 0.006, bead], 0.008, I["cord"], count=3, caps=False)
    K.blob(s, bead, (0.022, 0.022, 0.03), I["antler"], nu=6, nv=3)
    for e, ln, ang in ((-1, 0.19, 0.30), (1, 0.14, -0.22)):
        d = (-Z + R * (ang * e * 0.5) + F * 0.10).normalized()
        plume_card(s, bead - Z * 0.02 + F * 0.01, d, F, ln, ln * 0.24, I)


def build_strap_back(I, bvh, shoulder_top, loop):
    """From the top of the left shoulder down the shoulder blade to the quiver's upper loop."""
    s = Sub()
    path, nrm = [], []
    for k in range(7):
        f = 0.40 * k / 6  # v2: ends where it goes in under the quiver's mouth (it ran through the quiver)
        q = shoulder_top.lerp(loop, f)
        d = Vector((0.0, 1.0, 0.25 * (1 - f) + 0.4 * (1 - f) ** 3))
        loc, n = ray_out(bvh, Vector((q.x, 0.0, q.z)), d)
        if loc is None:
            continue
        lift = 0.0
        for e in (-1, -0.5, 0.5, 1):
            le, _ = ray_out(bvh, Vector((q.x + 0.06 * e, 0.0, q.z)), d)
            if le is not None:
                lift = max(lift, (le - (loc + X * (0.06 * e))).dot(n))
        path.append(loc + n * (0.045 + lift))
        nrm.append(n)
    K.ribbon(s, path, nrm, 0.10, 0.02, I["qstrap"], I["leather_in"], inner=False)
    return s


def build_bow(I, bvh):
    """v1b: a plain self bow (yew: pale sapwood back, darker heartwood belly, painted), strung, slung diagonally on the
    back the other way from the quiver (lower tip at the left hip, upper tip over the right shoulder); a thong grip
    wrap, horn nocks."""
    s = Sub()
    B, N = Vector((0.36, 0.0, 0.16)), Vector((-0.96, 0.0, 2.36))
    A = (N - B).normalized()
    L = (N - B).length
    W = Y.cross(A).normalized()
    if W.z < 0:
        W = -W
    brace = 0.16
    pts, rad = [], []
    nk = 19
    for k in range(nk):
        u = 2 * k / (nk - 1) - 1
        q = B + A * (L * (u + 1) / 2) + W * (brace * (1 - u * u))
        y = max(back_y(bvh, q.x + dx, q.z + dz) for dx in (-0.06, 0.0, 0.06) for dz in (-0.06, 0.0, 0.06))
        pts.append(Vector((q.x, y + 0.085, q.z)))
        au = abs(u)
        r = 0.040 - 0.020 * smooth(0.1, 0.95, au)
        rad.append((r * 0.8, r * 1.2))
    K.tube(s, pts, rad, I["bow"], count=5, up=Y, n_exp=2.2)
    for e in (0, -1):
        K.blob(s, pts[e], (0.022, 0.022, 0.04), I["antler"], nu=6, nv=3)
    K.tube(s, [pts[1] - W * 0.01, pts[-2] - W * 0.01], 0.007, I["cord"], count=3, caps=False)
    mid = nk // 2
    K.tube(s, [pts[mid - 1], pts[mid], pts[mid + 1]], [(0.036, 0.05)] * 3, I["lace"], count=6, up=Y, caps=False)
    MEAS["luk"] = {"dlugosc": round(L, 3), "gorna_koncowka": [round(c, 3) for c in max(pts, key=lambda q: q.z)]}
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
    use_variant(variant)
    K.reset_islands()
    MEAS.clear()
    I = islands(variant)
    rng = np.random.default_rng(cfg["seed"])
    P = {}
    torso = build_torso(I, dome=True)

    p = P["Koszula"] = Piece("Koszula")
    p.add(build_collar(I), rigid("UpperTorso"))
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
    jerk, lace = build_jerkin(I)
    p.add(jerk, torso_w)
    p.add(lace, torso_w)
    tabs = build_tabs_left(I, TABS_L)
    tabs_r = build_tabs_left(I, TABS_R).mirrored()
    p.add(tabs, skirt_w("Left"))
    p.add(tabs_r, mirror_w(skirt_w("Left")))

    p = P["Buty"] = Piece("Buty")
    for right in (False, True):
        shaft, cuff, foot, tg = build_boot_left(I, right=right)
        if right:
            shaft, cuff, foot, tg = (q.mirrored() for q in (shaft, cuff, foot, tg))
        bw = mirror_w(boot_w("Left")) if right else boot_w("Left")
        for sub in (shaft, cuff, tg):
            p.add(sub, bw)
        p.add(foot, mirror_w(rigid("LeftFoot")) if right else rigid("LeftFoot"))
    wraps, thongs = build_wraps_left(I)
    both(p, wraps, rigid("LeftLowerLeg"))
    both(p, thongs, rigid("LeftLowerLeg"))

    p = P["Pas"] = Piece("Pas")
    belt = build_belt(I, cfg)
    p.add(belt, rigid("LowerTorso"))

    p = P["Karwasze"] = Piece("Karwasze")
    p.add(build_bracer_left(I), rigid("LeftLowerArm"))
    p.add(build_bracer_left(I, short=True).mirrored(), mirror_w(rigid("LeftLowerArm")))
    both(p, build_sleeve_tie_left(I), rigid("LeftUpperArm"))

    under = [jerk, lace, sl, sl.mirrored(own=False), belt, skirt, skirt.mirrored(own=False), tabs, tabs_r]
    hull = bvh_of(*under)
    p = P["Peleryna"] = Piece("Peleryna")
    cape, rows = build_capelet(I, hull, cfg)
    p.add(cape, cape_w)
    cbvh = bvh_of(cape)
    roll, roll_path = build_roll(I, hull, collar=not cfg["hood"])
    p.add(roll, rigid("UpperTorso"))
    extra = Sub()
    if cfg["hood"]:
        build_hood(I, cbvh, extra)
    else:
        extra = build_kerchief(I, cbvh, roll_path)
    p.add(extra, rigid("UpperTorso"))
    clasp = build_clasp(I, rows)
    p.add(clasp, rigid("UpperTorso"))

    # the quiver's strap (front part) over the capelet, then the rope over it, then the quiver over everything
    back_all = [cape, roll, extra, clasp, torso] + under  # v2: + the tunic (rays through the jerkin's V missed)
    sf_end = belt_point(t_of_dir(-0.74, -0.67))[0] + Vector((0.0, -0.03, 0.10))
    strap, spath, snrm = build_strap(I, bvh_of(*back_all), sf_end)
    P["Pas"].add(strap, torso_w)
    over = back_all + [strap]
    if os.environ.get("TR_TRIS"):
        for nm, pc in P.items():
            print("  part", nm, pc.tris())
    p = P["Kolczan"] = Piece("Kolczan")
    if cfg["rope"] == "bandolier":
        rope = build_rope_bandolier(I, bvh_of(*over))
        p.add(rope, torso_w)
        over.append(rope)
    else:
        p.add(build_rope_coil(I, t_of_dir(0.36, 0.93)), rigid("LowerTorso"))
    if cfg["bow"]:
        bow = build_bow(I, bvh_of(*over))
        p.add(bow, rigid("UpperTorso"))
        over.append(bow)
    qv, loop = build_quiver(I, bvh_of(*over), rng)
    p.add(qv, rigid("UpperTorso"))
    sb = build_strap_back(I, bvh_of(*back_all), spath[-1], loop)
    P["Pas"].add(sb, torso_w)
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


def leaf_shape(x, y):
    """Signed distance-ish of a leaf outline in a unit cell: x across (-1..1), y along (0 base, 1 tip)."""
    wy = np.clip(np.sin(PI * np.clip(y, 0, 1)) ** 0.8 * (1 - 0.25 * y), 0, 1)
    return wy - np.abs(x), wy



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


def st_gaiter(U, V, isl):
    """v3: dark grey-brown leather gaiters (u round from the outside, v up): oiled grain, soft vertical creases at the
    ankle, the lacing slit on the outside with two rows of iron eyelets, stitched top and bottom edges, mud from below
    and rubbed lighter on the shin's front."""
    g = isl.gb
    sub = K.Island("tmp", "leather")
    sub.gb, sub.params = g, dict(base=WRAP, base2="#6E604C", vein_f=12, vein_w=0.004, vein_c=1.15, edges="tb",
                                 stitch="tb", soft=True)
    col, hgt = st_leather(U, V, sub)
    L = g[1] - g[0]
    vb = np.clip((V - g[2]) / max(1e-3, g[3] - g[2]), 0, 1)
    n = K.fbm(U, V, 6, 4, 143)
    cr = np.sin(2 * PI * (U / 0.055 + 0.4 * n))
    cm = K.sstep(0.45, 0.0, vb) * K.sstep(0.6, 1.0, cr)
    col = col * (1 - 0.22 * cm)[..., None]
    hgt = hgt - 0.004 * cm
    u0 = g[0] + L - 0.075
    du = U - u0
    du = np.where(du > L / 2, du - L, np.where(du < -L / 2, du + L, du))
    col = np.where((np.abs(du) < 0.010)[..., None], C("#241C16"), col)
    hgt = np.where(np.abs(du) < 0.010, hgt - 0.006, hgt)
    for e in (-1, 1):
        per = 0.072
        cv = (np.round((V - g[2]) / per - 0.5) + 0.5) * per + g[2]
        r = np.sqrt((V - cv) ** 2 + (du - e * 0.042) ** 2)
        ring = (r > 0.006) & (r < 0.013)
        col = np.where(ring[..., None], C(IRON) * (0.7 + 0.3 * n[..., None]), col)
        col = np.where((r <= 0.006)[..., None], C("#16110D"), col)
        hgt = np.where(ring, hgt + 0.005, hgt)
    front = wrapd(U, g[0] + L * 0.5 - 0.075, L)
    col = K.lerp(col, col * 1.3 + 0.03, K.sstep(0.10, 0.0, front) * K.sstep(0.55, 0.75, n + 0.2) * 0.5)
    mud = K.sstep(0.35, 0.0, vb) * K.sstep(0.4, 0.65, K.fbm(U, V, 7, 4, 144) + 0.3 * (1 - vb))
    col = K.lerp(col, C("#3E3428"), mud * 0.6)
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
    if p.get("emboss") and isl.gb:
        # v3: the bracer's tooling: a double border line, a sinuous vine with alternate leaves along the outside's
        # middle (u centre), punched dots in the gaps; smooth hardened leather polished lighter on the high points
        g = isl.gb
        d = edist(U, V, isl, "lrtb")
        bl = (np.abs(d - 0.032) < 0.0035) | (np.abs(d - 0.046) < 0.0025)
        col = np.where(bl[..., None], col * 0.55, col)
        hgt = np.where(bl, hgt - 0.005, hgt)
        cu = (g[0] + g[1]) / 2
        x = U - cu - 0.022 * np.sin((V - g[2]) * 2 * PI / 0.16)
        vine = (np.abs(x) < 0.0045) & (d > 0.06)
        ph = np.mod((V - g[2]) / 0.08, 1.0)
        side = np.where(np.mod(np.floor((V - g[2]) / 0.08), 2) == 0, 1.0, -1.0)
        lx, ly = (x - side * 0.03) / 0.022, (ph - 0.5) / 0.42
        leaf = (lx ** 2 + ly ** 2 < 1.0) & (lx ** 2 + ly ** 2 > 0.55) & (d > 0.06)
        tool = vine | leaf
        col = np.where(tool[..., None], col * 0.55, col)
        hgt = np.where(tool, hgt - 0.005, hgt)
        dots = (d > 0.06) & ~tool & (np.abs(x) > 0.065) & (K.vnoise(U, V, 60, 29) > 0.84)
        col = np.where(dots[..., None], col * 0.65, col)
    if p.get("hard"):
        hl = K.sstep(0.45, 0.85, K.fbm(U, V, 3, 3, 30))
        col = K.lerp(col, col * 1.25 + 0.02, hl * 0.4)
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
    if p.get("scuff"):
        # v2: pale scratches and rubbed patches (worn straps, tabs, the quiver's parts)
        col, hgt = scratches(col, hgt, U, V, 300 + len(isl.name) * 7, 0.22)
    if p.get("soft"):
        # v2: soft, supple leather: broad low wrinkles
        wr = K.fbm(U * 0.6, V * 1.4, 6, 3, 310)
        col = col * (0.94 + 0.10 * wr)[..., None]
        hgt = hgt + 0.003 * (wr - 0.5)
    return np.clip(col, 0, 1), hgt



def st_sole(U, V, isl):
    n = K.fbm(U, V, 9, 3, 41)
    col = C("#241A14")[None, None, :] * (0.85 + 0.35 * n)[..., None]
    return col, 0.0 * n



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



def st_cord(U, V, isl):
    tw = np.sin(2 * PI * (V * 1.0 + U * 1.6) / 0.03)
    n = K.fbm(U, V, 20, 3, 221)
    col = K.lerp(C("#5E4A32"), C("#8C7653"), 0.5 + 0.5 * tw) * (0.85 + 0.25 * n)[..., None]
    return np.clip(col, 0, 1), 0.004 * tw



def st_wood(U, V, isl):
    n = K.fbm(U * 4, V * 0.3, 20, 3, 231)
    col = C("#9A7E58")[None, None, :] * (0.8 + 0.35 * n)[..., None]
    return np.clip(col, 0, 1), 0.0 * n



def scratches(col, hgt, U, V, seed, amount=0.5, f=9.0):
    """Thin pale scratches and scuffs (worn leather): short broken lines in random directions."""
    a = K.fbm(U, V, f, 2, seed)
    b = K.fbm(U * 1.3 + 2.1, V * 0.7, f * 0.8, 2, seed + 1)
    sc = (np.abs(a - 0.5) < 0.0035) & (b > 0.55)
    col = np.where(sc[..., None], np.minimum(col * 1.45 + 0.04, 1), col)
    rub = K.sstep(0.64, 0.82, K.fbm(U, V, 4, 3, seed + 2)) * amount
    col = K.lerp(col, col * 1.28 + 0.03, rub)
    return col, hgt - 0.002 * sc


def st_tunic(U, V, isl):
    """The olive linen tunic: a coarse plain weave with slubs, sun-faded lighter patches and darker damp stains; the
    collar a darker band with a cream running stitch; the sleeves with a seam, elbow creases, a darker wrist band and
    (left sleeve only) a mended elbow patch; the skirt's hem a turned band with a cream zig-zag stitch, frayed and
    muddy at the bottom."""
    p = isl.params
    g = isl.gb
    n = K.fbm(U, V, 5, 4, 131)
    slub = K.fbm(U * 0.3, V * 6.0, 8, 2, 139)
    weave = 0.5 + 0.25 * (np.sin(2 * PI * U / 0.016) + np.sin(2 * PI * V / 0.016))
    col = C(TUNIC)[None, None, :] * (0.86 + 0.24 * n + 0.05 * weave + 0.07 * (slub - 0.5))[..., None]
    col = K.lerp(col, C(TUNIC_L), K.sstep(0.55, 0.85, K.fbm(U, V, 3, 3, 132)) * 0.45)
    col = K.lerp(col, C("#3E3E26"), K.sstep(0.62, 0.85, K.fbm(U, V, 2.5, 3, 136)) * 0.30)
    hgt = 0.002 * weave
    vt = np.clip((V - g[2]) / max(1e-3, g[3] - g[2]), 0, 1)
    if p.get("collar"):
        cv = p["collar_v"]
        band = V > cv - 0.02
        col = np.where(band[..., None], C("#3E3E26") * (0.85 + 0.3 * n[..., None]), col)
        st = (np.abs(V - cv - 0.01) < 0.005) & K.dash(U, 0.03)
        col = np.where(st[..., None], C(CREAM) * 0.9, col)
    if p.get("sleeve"):
        ve = p.get("v_end", g[2] + 0.05)
        L = p.get("L", g[1] - g[0])
        du = wrapd(U, p["seam_u"], L)
        col = np.where((du < 0.007)[..., None], col * 0.55, col)
        st = (np.abs(du - 0.018) < 0.004) & K.dash(V, 0.03)
        col = np.where(st[..., None], C("#A89C78"), col)
        # elbow creases (crook side) and a lighter worn elbow
        vel = ve + (EL.z - 0.20)
        uf = L * (3 * PI / 2 - PI / 12) / (2 * PI)
        cu = wrapd(U, uf, L)
        brk = K.fbm(U, V, 5, 2, 141)
        for k, (dv, wd, bend, ln) in enumerate(((-0.075, 0.006, 1.3, 0.09), (-0.018, 0.009, 1.9, 0.12),
                                                 (0.028, 0.005, 1.1, 0.07), (0.094, 0.007, 2.3, 0.10))):
            # v2: uneven creases (own width, bend and length, broken here and there), not a row of equal lines
            arc = np.abs(V - vel - dv - bend * cu * cu - 0.012 * np.sin(U * 31 + k)) < wd
            arc &= (cu < ln) & (brk > 0.30 + 0.06 * k)
            col = np.where(arc[..., None], col * (0.62 + 0.06 * k), col)
            hgt = np.where(arc, hgt - 0.006, hgt)
        # the loose linen above the tie gathers in soft vertical folds
        vtie = ve + (0.98 - 0.20)
        gath = np.sin(2 * PI * (U / 0.07 + 0.3 * K.fbm(U, V, 3, 2, 140)))
        near = K.sstep(0.22, 0.0, np.abs(V - vtie - 0.06))
        col = col * (1 - 0.12 * near * (0.5 - 0.5 * gath))[..., None]
        hgt = hgt + 0.008 * near * gath
        if not isl.name.endswith("_R"):
            ub = L * (PI / 2 - PI / 12) / (2 * PI)
            pu, pv = wrapd(U, ub, L), np.abs(V - vel)
            patch = (pu < 0.085) & (pv < 0.075)
            col = np.where(patch[..., None], C("#4A4A2E") * (0.85 + 0.3 * n[..., None]), col)
            pe = patch & ((np.abs(pu - 0.07) < 0.006) | (np.abs(pv - 0.06) < 0.006)) & K.dash(U + V, 0.028)
            col = np.where(pe[..., None], C(CREAM) * 0.85, col)
            hgt = np.where(patch, hgt + 0.004, hgt)
        band = V < ve + 0.06
        col = col * (0.85 + 0.15 * K.sstep(ve, ve + 0.4, V))[..., None]
        col = np.where(band[..., None], C("#3E3E26") * (0.85 + 0.3 * K.fbm(U, V, 30, 3, 133)[..., None]), col)
        st = (np.abs(V - (ve + 0.04)) < 0.005) & K.dash(U, 0.03)
        col = np.where(st[..., None], C(CREAM) * 0.85, col)
        hgt = np.where(band, 0.014, hgt)
    if p.get("hem"):
        d = edist(U, V, isl, "blr")
        vb = V - g[2]
        HB = 0.10
        band = (vb < HB) | (d < 0.025)
        lc = C("#45452A") * (0.85 + 0.3 * K.fbm(U, V, 30, 3, 134)[..., None])
        zz = np.abs(np.mod(U / 0.05, 1.0) - 0.5) * 2
        zig = (np.abs(vb - (0.03 + 0.04 * zz)) < 0.006) & (vb < HB)
        lc = np.where(zig[..., None], C(CREAM) * 0.9, lc)
        col = np.where(band[..., None], lc, col)
        hgt = np.where(band, 0.010, hgt)
        mud = K.sstep(0.55, 0.75, K.fbm(U, V, 9, 4, 137) + 0.35 * K.sstep(0.3, 0.0, vb)) * K.sstep(0.3, 0.05, vb)
        col = K.lerp(col, C("#3A2E24") * (0.8 + 0.3 * n[..., None]), mud * 0.45)
        th = np.mod(U, 0.019) < 0.006
        ln = 0.008 + 0.03 * K.fbm(np.floor(U / 0.019) * 0.019, U * 0 + 1.0, 40, 2, 174) ** 2
        fray = th & (vb < ln) & (K.fbm(U, V, 9, 2, 175) > 0.5)
        col = np.where(fray[..., None], C("#8A8660"), col)
        col = wear(col, U, V, isl, "blr", 0.05, "#8C8862", 0.4)
    return np.clip(col, 0, 1), hgt


def st_cape(U, V, isl):
    """The capelet (and the hood): a felted olive wool-linen in a twill, mottled in three tones, sun-faded lighter on
    the shoulders, darker and earthier towards the hem; panel seams at uneven spacing, a cream running stitch along
    the dagged hem, frayed lighter edges; a darned patch on the back; the hood with gather creases from the nape; the
    roll twisted; the collar (v1b) a band with a stitch and wear."""
    p = isl.params
    g = isl.gb or [isl.lo[0], isl.hi[0], isl.lo[1], isl.hi[1]]
    n = K.fbm(U, V, 5, 4, 171)
    n2 = K.fbm(U, V, 2.2, 3, 172)
    tw = np.sin(2 * PI * (U + V) / 0.024)
    col = C(OLIVE)[None, None, :] * (0.86 + 0.22 * n + 0.05 * tw)[..., None]
    col = K.lerp(col, C(OLIVE_L), K.sstep(0.55, 0.8, n2) * 0.45)
    col = K.lerp(col, C(OLIVE_D), K.sstep(0.6, 0.85, K.fbm(U, V, 3.5, 3, 173)) * 0.40)
    hgt = 0.002 * tw
    vt = np.clip((V - g[2]) / max(1e-3, g[3] - g[2]), 0, 1)
    L = g[1] - g[0]
    if p.get("roll"):
        tws = np.sin(2 * PI * (V * 1.0 + U * 2.2) / 0.11 + 2.0 * n)
        col = col * (0.84 + 0.18 * tws)[..., None]
        hgt = hgt + 0.008 * tws
        if p.get("collar"):
            st = (np.abs(np.mod(V - g[2], 0.10) - 0.05) < 0.005) & K.dash(U, 0.03)
            col = np.where(st[..., None], C(CREAM) * 0.85, col)
        if p.get("rim"):
            # v3: the hood's turned-back rim, darker than the hood (the edge reads as cloth, not a lump)
            col = K.lerp(col, C(OLIVE_D) * (0.8 + 0.3 * n[..., None]), 0.55) * 0.85
        return np.clip(col, 0, 1), hgt
    if p.get("hood"):
        # gather creases fanning down from the nape (top), uneven
        cr = np.sin(2 * PI * ((U - (g[0] + g[1]) / 2) / (0.06 + 0.10 * (1 - vt)) + 0.6 * n))
        cm = K.sstep(0.4, 1.0, vt) * K.sstep(0.7, 1.0, cr)
        col = col * (1 - 0.22 * cm)[..., None]
        hgt = hgt - 0.006 * cm
        col = K.lerp(col, C(OLIVE_L) * 1.05, K.sstep(0.6, 1.0, vt) * 0.25)
        col = wear(col, U, V, isl, "lr", 0.05, "#A09C70", 0.45)
        if V3:
            # v3: a centre seam with an irregular pale stitch each side, the two pressed folds shaded, darker point
            cu = (g[0] + g[1]) / 2
            du = np.abs(U - cu - 0.006 * np.sin(V * 23))
            col = np.where((du < 0.006)[..., None], col * 0.55, col)
            hgt = np.where(du < 0.006, hgt - 0.005, hgt)
            stc = (np.abs(du - 0.017) < 0.0035) & K.dash(V, 0.034)
            col = np.where(stc[..., None], K.lerp(col, C("#CFC7B6"), 0.6), col)
            Lh = g[1] - g[0]
            for fu, k in ((0.5 - 0.45 * 0.5, 1.0), (0.5 + 0.40 * 0.5, 0.8)):
                df = (U - g[0] - Lh * fu) / (Lh * 0.05)
                sh = np.exp(-df ** 2) * k
                col = col * (1 - 0.28 * sh)[..., None]
                col = K.lerp(col, col * 1.18, np.exp(-((df + 1.6) ** 2)) * 0.5 * k)
                hgt = hgt - 0.006 * sh
            col = col * (0.80 + 0.20 * K.sstep(0.0, 0.35, vt))[..., None]
        return np.clip(col, 0, 1), hgt
    # light from above: faded shoulders, a darker hem
    col = col * (0.84 + 0.24 * K.sstep(0.0, 1.0, vt))[..., None]
    col = K.lerp(col, C("#A29E6E"), K.sstep(0.65, 1.0, vt) * K.sstep(0.5, 0.75, n2 + 0.2) * 0.35)
    # vertical fold shading (uneven)
    fold = np.sin(2 * PI * (U / 0.33 + 0.5 * K.fbm(U * 0.4, V * 0.2, 2, 2, 174)))
    col = col * (0.95 + 0.07 * fold * K.sstep(1.0, 0.2, vt))[..., None]
    if V3:
        # v3: the hem and the lowest ~20 % two tones darker (damp, earth), the shoulders rubbed and faded where the
        # strap and the quiver ride, with pale broken fibres
        col = col * (1 - 0.30 * K.sstep(0.24, 0.04, vt))[..., None]
        uf = (U - g[0]) / max(1e-3, L)
        sh = (np.exp(-((uf - 0.21) / 0.075) ** 2) + 0.8 * np.exp(-((uf - 0.79) / 0.07) ** 2)) * K.sstep(0.5, 0.95, vt)
        rub = sh * K.sstep(0.35, 0.65, K.fbm(U, V, 9, 4, 177) + 0.15)
        col = K.lerp(col, C("#8E9070") * (0.85 + 0.3 * n[..., None]), rub * 0.55)
        fib = (np.abs(K.fbm(U, V, 14, 2, 178) - 0.5) < 0.004) & (sh > 0.3)
        col = np.where(fib[..., None], K.lerp(col, C("#C8C4AA"), 0.6), col)
    stc = C("#CFC7B6")
    # panel seams at uneven spacing
    for su in (0.23, 0.5, 0.74):
        du = np.abs(U - g[0] - L * su)
        col = np.where((du < 0.007)[..., None], col * 0.6, col)
        hgt = np.where(du < 0.007, hgt - 0.005, hgt)
        st = (np.abs(du - 0.018) < 0.004) & K.dash(V, 0.034)
        col = np.where(st[..., None], K.lerp(col, stc, 0.6) if V3 else C("#A89C78"), col)
    # the hem: a cream running stitch above the dags, earth and wear
    vb = V - g[2]
    st = (np.abs(vb - 0.065 - 0.008 * np.sin(U * 9)) < 0.005) & K.dash(U, 0.04, 0.6)
    col = np.where(st[..., None], K.lerp(col, stc, 0.6) if V3 else C(CREAM) * 0.9, col)
    hgt = np.where(st, hgt + 0.003, hgt)
    mud = K.sstep(0.55, 0.78, K.fbm(U, V, 8, 4, 176) + 0.3 * K.sstep(0.12, 0.0, vb)) * K.sstep(0.14, 0.0, vb)
    col = K.lerp(col, C("#3E3424"), mud * 0.4)
    col = wear(col, U, V, isl, "blr", 0.05, "#A49E72", 0.5)
    d = edist(U, V, isl, "lr")
    col = np.where((d < 0.012)[..., None], col * 0.7, col)
    # a darned patch on the back, left of the centre, under the shoulder blade
    pu, pv = U - (g[0] + L * 0.43), V - (g[2] + (g[3] - g[2]) * 0.42)
    patch = (np.abs(pu) < 0.075) & (np.abs(pv) < 0.06)
    col = np.where(patch[..., None], C("#5A5634") * (0.85 + 0.3 * n[..., None]), col)
    ed = patch & ((np.abs(np.abs(pu) - 0.065) < 0.006) | (np.abs(np.abs(pv) - 0.05) < 0.006)) & K.dash(U + V, 0.026)
    col = np.where(ed[..., None], C(CREAM) * 0.8, col)
    hgt = np.where(patch, hgt + 0.003, hgt)
    return np.clip(col, 0, 1), hgt


def st_cape_in(U, V, isl):
    """The lining: a darker brown-olive cloth with a twill, a facing strip turned in along the edges with a running
    stitch, lighter towards the edges (reads from the front instead of a black hole)."""
    g = isl.gb or [isl.lo[0], isl.hi[0], isl.lo[1], isl.hi[1]]
    n = K.fbm(U, V, 6, 4, 181)
    tw = np.sin(2 * PI * (U - V) / 0.026)
    col = C("#4A4030")[None, None, :] * (0.9 + 0.28 * n + 0.06 * tw)[..., None]
    d = edist(U, V, isl, "lrb")
    col = col * (0.85 + 0.3 * K.sstep(0.25, 0.0, d))[..., None]
    band = d < 0.06
    col = np.where(band[..., None], C(OLIVE_D) * (0.85 + 0.3 * n[..., None]), col)
    st = (np.abs(d - 0.06) < 0.005) & K.dash(np.where(np.minimum(U - g[0], g[1] - U) < V - g[2], V, U), 0.04, 0.6)
    col = np.where(st[..., None], C("#A89C78"), col)
    return np.clip(col, 0, 1), 0.002 * tw


def st_jerkin(U, V, isl):
    """The cognac jerkin: leather panels (side and back seams with stitches, a yoke), a tooled double line along the
    front edges and the hem with small stamps at uneven spacing, brass-ringed eyelets, scuffs and scratches, rubbed
    lighter on the chest and the shoulder blades, a sewn-on patch at the back's lower left, darker in the hollows."""
    p = isl.params
    sub = K.Island("tmp", "leather")
    sub.gb, sub.params = isl.gb, dict(base=JERK, base2=JERK2, vein_f=18, vein_w=0.004, vein_c=1.12)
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
            col = np.where(st[..., None], C(CREAM) * 0.85, col)
    vs = p["vs"]
    yoke = vs[5] + 0.06
    dv = np.abs(V - yoke)
    col = np.where((dv < 0.008)[..., None], col * 0.5, col)
    st = (np.abs(dv - 0.022) < 0.004) & K.dash(U, 0.032)
    col = np.where(st[..., None], C(CREAM) * 0.85, col)
    col = np.where((V > yoke)[..., None], col * 0.9, col)
    col, hgt = scratches(col, hgt, U, V, 155, 0.30)
    # front edges and hem: a tooled double line, small stamps (a four-point star) at uneven spacing
    d = edist(U, V, isl, "lrb")
    col = np.where(((np.abs(d - 0.035) < 0.003) | (np.abs(d - 0.075) < 0.003))[..., None], col * 0.55, col)
    along = np.where(np.minimum(U - g[0], g[1] - U) < V - g[2], V, U)
    jit = 0.012 * np.sin(along * 37.0)
    ph = np.mod((along + jit) / 0.085, 1.0) - 0.5
    sx, sy = ph * 0.085, d - 0.055
    star = (np.abs(sx) * np.abs(sy) < 0.00009) & (np.abs(sx) < 0.016) & (np.abs(sy) < 0.016)
    col = np.where(star[..., None], col * 0.55, col)
    hgt = np.where(star, hgt - 0.004, hgt)
    col = K.lerp(col, col * 1.45 + 0.03, K.sstep(0.018, 0.0, d) * 0.75)
    col, hgt = stitches(col, hgt, U, V, isl, "lrb", 0.016, CREAM, 0.03)
    # the patch: a darker square on the back's lower left with big cream stitches, slightly crooked
    pu, pv = U - L * 0.40, V - (g[2] + 0.42)
    ca, sa = math.cos(0.08), math.sin(0.08)
    xr, yr = pu * ca - pv * sa, pu * sa + pv * ca
    patch = (np.abs(xr) < 0.10) & (np.abs(yr) < 0.085)
    col = np.where(patch[..., None], C("#6A4024") * (0.85 + 0.3 * n[..., None]), col)
    ped = patch & ((np.abs(np.abs(xr) - 0.085) < 0.006) | (np.abs(np.abs(yr) - 0.07) < 0.006)) & K.dash(xr + yr, 0.03)
    col = np.where(ped[..., None], C(CREAM) * 0.9, col)
    hgt = np.where(patch, hgt + 0.006, hgt)
    zs = p.get("eyelets", [])
    vz = np.interp(zs, JERK_Z, vs) if zs else []
    for v0 in vz:
        for u0 in (g[0] + 0.035, g[1] - 0.035):
            r = np.sqrt((U - u0) ** 2 + (V - v0) ** 2)
            ringm = (r > 0.008) & (r < 0.017)
            hole = r <= 0.008
            col = np.where(ringm[..., None], C(BRASS) * (0.65 + 0.3 * (1 - r[..., None] / 0.017)), col)
            col = np.where(hole[..., None], C("#1A1410"), col)
            hgt = np.where(ringm, hgt + 0.006, np.where(hole, hgt - 0.006, hgt))
    col = col * (0.92 + 0.12 * n)[..., None]
    return np.clip(col, 0, 1), hgt


def st_quiver(U, V, isl):
    """The quiver: oiled reddish leather (u round, v along from the foot), a laced seam down one side (cream thong in
    X-stitches), a tooled panel on the outside: a frame, a long arrow with chevron fletching and a leaf head, small
    punched dots between; rubbed lighter round the mouth and on the foot, scratches."""
    g = isl.gb
    sub = K.Island("tmp", "leather")
    sub.gb, sub.params = g, dict(base=QUIV, base2=QUIV2, vein_f=14, vein_w=0.004, vein_c=1.2)
    col, hgt = st_leather(U, V, sub)
    n = K.fbm(U, V, 5, 4, 241)
    Lr = g[1] - g[0]
    Lv = g[3] - g[2]
    vt = np.clip((V - g[2]) / max(1e-3, Lv), 0, 1)
    col, hgt = scratches(col, hgt, U, V, 245, 0.25)
    # laced seam on the side (u = a quarter round)
    us = g[0] + Lr * 0.25
    du = U - us
    col = np.where((np.abs(du) < 0.006)[..., None], col * 0.45, col)
    cv = np.mod(V, 0.06) / 0.06
    x1 = np.abs(du - (cv - 0.5) * 0.05) < 0.007
    x2 = np.abs(du + (cv - 0.5) * 0.05) < 0.007
    lace = (x1 | x2) & (np.abs(du) < 0.026)
    col = np.where(lace[..., None], C("#CDBE98") * (0.8 + 0.3 * n[..., None]), col)
    hgt = np.where(lace, hgt + 0.006, hgt)
    # tooled panel on the outside (u round 0 / Lr)
    uc = wrapd(U, g[0], Lr)
    v0, v1 = g[2] + Lv * 0.16, g[2] + Lv * 0.84
    fw = 0.11
    inpanel = (uc < fw) & (V > v0) & (V < v1)
    frame = inpanel & ((np.abs(uc - fw + 0.012) < 0.005) | (np.abs(V - v0 - 0.012) < 0.005) |
                       (np.abs(V - v1 + 0.012) < 0.005))
    col = np.where(inpanel[..., None], col * 0.92, col)
    col = np.where(frame[..., None], col * 0.5, col)
    hgt = np.where(frame, hgt - 0.005, hgt)
    # the arrow: shaft, chevrons, leaf head (tooled: dark grooves with a lit lip)
    uS = np.where(U - g[0] > Lr / 2, U - g[1], U - g[0])
    shaft = inpanel & (np.abs(uS) < 0.005) & (V > v0 + 0.10) & (V < v1 - 0.16)
    hv = V - (v1 - 0.16)
    head = inpanel & (hv > 0) & (np.abs(uS) < 0.045 * np.sin(PI * np.clip(hv / 0.11, 0, 1)) ** 0.8) & (hv < 0.11)
    headl = head & (np.abs(uS) > 0.045 * np.sin(PI * np.clip(hv / 0.11, 0, 1)) ** 0.8 - 0.008)
    chev = np.zeros(U.shape, bool)
    for k in range(4):
        vc = v0 + 0.12 + k * 0.045
        chev |= inpanel & (np.abs((V - vc) - np.abs(uS) * 0.9) < 0.005) & (np.abs(uS) < 0.05)
    tool = shaft | headl | chev
    col = np.where(tool[..., None], col * 0.5, col)
    col = np.where(head[..., None] & ~headl[..., None], col * 1.15, col)
    hgt = np.where(tool, hgt - 0.005, hgt)
    dots = inpanel & ~tool & (K.vnoise(U, V, 55, 247) > 0.82) & (np.abs(uS) > 0.06)
    col = np.where(dots[..., None], col * 0.6, col)
    # rubbed lighter at the mouth and the foot, darker oily middle
    col = K.lerp(col, col * 1.35 + 0.04, (K.sstep(0.8, 1.0, vt) + K.sstep(0.12, 0.0, vt)) * 0.35)
    col = col * (0.92 + 0.12 * n)[..., None]
    return np.clip(col, 0, 1), hgt


def st_rope(U, V, isl):
    """Hemp rope: three plies twisting (diagonal bands, a shadow between), stray fibres, a little grime."""
    n = K.fbm(U, V, 20, 3, 251)
    tw = np.mod((V + U * 1.8) / 0.045, 1.0)
    ply = np.sin(PI * tw)
    col = K.lerp(C("#6E5A3C"), C("#BFA678"), np.clip(ply ** 0.6, 0, 1)) * (0.85 + 0.25 * n)[..., None]
    fib = (K.vnoise(U * 3.0, V * 0.6, 60, 252) > 0.82)
    col = np.where(fib[..., None], C("#D2BC8E"), col)
    col = K.lerp(col, C("#4E4030"), K.sstep(0.6, 0.85, K.fbm(U, V, 3, 3, 253)) * 0.3)
    return np.clip(col, 0, 1), 0.006 * ply


def st_plume(U, V, isl):
    """A long barred feather (pheasant-like): warm cream-brown vane with dark chevron bars, a pale quill, a darker
    tip, the barbs slanting off the quill."""
    x = (U - 0.05) / 0.05
    y = V / 0.48
    barb = np.sin(2 * PI * (y * 34 - np.abs(x) * 5)) > 0.1
    base = K.lerp(C("#A88456"), C("#D8C49A"), K.sstep(0.0, 0.6, y))
    if V3:
        # v3: dark pheasant-brown with pale bars
        barb = np.sin(2 * PI * (y * 34 - np.abs(x) * 5)) > 0.1
        col = K.lerp(C("#3A281C"), C("#5A3E2A"), K.sstep(0.0, 0.7, y)) * (0.85 + 0.15 * barb)[..., None]
        bars = np.abs(np.mod(y * 8 + np.abs(x) * 0.7, 1.0) - 0.5) < 0.12
        col = np.where((bars & (y > 0.08) & (y < 0.92))[..., None], C("#C2A676") * (0.88 + 0.18 * barb[..., None]), col)
        col = np.where((y > 0.92)[..., None], col * 0.6, col)
        col = np.where((np.abs(x) < 0.07)[..., None], C("#D8CCB0"), col)
        return np.clip(col, 0, 1), 0.002 * barb
    col = base[None, None, :] * (0.85 + 0.12 * barb)[..., None] if base.ndim == 1 else base * (0.85 + 0.12 * barb)[..., None]
    bars = np.abs(np.mod(y * 7 + np.abs(x) * 0.6, 1.0) - 0.5) < 0.13
    col = np.where((bars & (y > 0.1))[..., None], C("#3E2A1C") * (0.9 + 0.2 * barb[..., None]), col)
    col = np.where((y > 0.9)[..., None], col * 0.55, col)
    col = np.where((np.abs(x) < 0.08)[..., None], C("#EDE2C8"), col)
    return np.clip(col, 0, 1), 0.002 * barb


def st_feather(U, V, isl):
    """Fletching (0.075 x 0.26: u across from the shaft, v along): cream with brown bars, grey-brown, or cream with a
    rust tip band."""
    p = isl.params
    x = U / 0.075
    y = V / 0.26
    barb = np.sin(2 * PI * (y * 26 - x * 6)) > 0.2
    if V3:
        # v3: rust (#A2442F) with dark bars, or dark brown with pale bars / a rust band: no cream (reads at 1x)
        if p.get("dark") or p.get("tip"):
            col = C("#3A3029")[None, None, :] * (0.84 + 0.16 * barb)[..., None]
            if p.get("tip"):
                col = np.where(((y > 0.45) & (y < 0.75))[..., None], C("#A2442F") * (0.9 + 0.12 * barb[..., None]), col)
            else:
                band = np.abs(np.mod(y * 4.0 + x * 0.4, 1.0) - 0.5) < 0.12
                col = np.where(band[..., None], C("#B8A27E") * (0.9 + 0.12 * barb[..., None]), col)
        else:
            col = C("#A2442F")[None, None, :] * (0.84 + 0.18 * barb)[..., None]
            band = np.abs(np.mod(y * 3.2 + x * 0.4, 1.0) - 0.5) < 0.12
            col = np.where(band[..., None], C("#2E1E16") * (0.9 + 0.15 * barb[..., None]), col)
        col = np.where((x < 0.08)[..., None], C("#D8CCB0"), col)
        return np.clip(col, 0, 1), 0.002 * barb
    base = C("#5A5248") if p.get("dark") else C(CREAM)
    col = base[None, None, :] * (0.84 + 0.16 * barb)[..., None]
    if p.get("dark"):
        band = np.abs(np.mod(y * 4.0, 1.0) - 0.5) < 0.12
        col = np.where(band[..., None], col * 1.55, col)
    elif p.get("tip"):
        col = np.where(((y > 0.72) & (y < 0.86))[..., None], C(RUST) * 0.95, col)
    else:
        band = np.abs(np.mod(y * 3.2 + x * 0.4, 1.0) - 0.5) < 0.11
        col = np.where(band[..., None], C("#6A4A30") * (0.9 + 0.15 * barb[..., None]), col)
    col = np.where((x < 0.08)[..., None], C("#EFE6D2"), col)
    return np.clip(col, 0, 1), 0.002 * barb


def st_bowwood(U, V, isl):
    """Yew: the pale sapwood back (a cream stripe along the outside) and the orange-brown heartwood belly, long grain
    lines, a few pins (knots)."""
    g = isl.gb
    n = K.fbm(U * 4, V * 0.25, 20, 3, 261)
    L = max(1e-3, g[1] - g[0])
    uu = np.mod((U - g[0]) / L, 1.0)
    col = K.lerp(C("#8A4A26"), C("#B26A38"), n)
    back = np.abs(uu - 0.5) < 0.16
    col = np.where(back[..., None], K.lerp(C("#C8A878"), C("#E0C89A"), n), col)
    gr = np.abs(np.sin(2 * PI * (U + 0.03 * np.sin(V * 9)) / 0.02)) < 0.12
    col = np.where(gr[..., None], col * 0.85, col)
    knot = K.vnoise(U, V, 18, 262) > 0.9
    col = np.where(knot[..., None], col * 0.6, col)
    return np.clip(col, 0, 1), -0.002 * gr


def st_kerchief(U, V, isl):
    """v1b: cream linen with a double rust border stripe, faded, soft creases."""
    n = K.fbm(U, V, 6, 4, 271)
    weave = 0.5 + 0.25 * (np.sin(2 * PI * U / 0.014) + np.sin(2 * PI * V / 0.014))
    col = C(LINEN)[None, None, :] * (0.86 + 0.18 * n + 0.05 * weave)[..., None]
    d = edist(U, V, isl, "lrb")
    for d0, w in ((0.03, 0.012), (0.06, 0.006)):
        col = np.where((np.abs(d - d0) < w)[..., None], C(RUST) * (0.85 + 0.25 * n[..., None]), col)
    cr = np.sin(2 * PI * (U * 0.8 + V) / 0.12 + 2.0 * n)
    col = col * (0.93 + 0.07 * cr)[..., None]
    return np.clip(col, 0, 1), 0.003 * cr


def st_metal3(U, V, isl, base, edge):
    """Metal that never renders white: the base in the middle of each part, darker towards its edges, brushed streaks
    and grime; the shine comes from metalness 1, roughness ~0.4."""
    g = isl.gb or [isl.lo[0], isl.hi[0], isl.lo[1], isl.hi[1]]
    vn = np.clip((V - g[2]) / max(1e-3, g[3] - g[2]), 0, 1)
    un = np.clip((U - g[0]) / max(1e-3, g[1] - g[0]), 0, 1)
    e = np.minimum(np.minimum(vn, 1 - vn), np.minimum(un, 1 - un) * 0.6 + 0.2) * 2
    streak = K.fbm(U * 1.0, V * 0.06, 30, 3, 51)
    n = K.fbm(U, V, 6, 4, 52)
    col = K.lerp(edge, base * 0.60, K.sstep(0.0, 0.6, e) * 0.8 + 0.1)
    col = K.lerp(col, base, np.exp(-((vn - 0.62) / 0.05) ** 2) * 0.7)
    col = col * (0.88 + 0.08 * streak + 0.06 * n)[..., None]
    col = K.lerp(col, edge * 0.8, K.sstep(0.6, 0.85, K.fbm(U, V, 4, 3, 53)) * 0.3)
    return np.clip(np.minimum(col, base * 1.02), 0, 1), np.zeros(U.shape)


def st_brass(U, V, isl):
    return st_metal3(U, V, isl, C(BRASS), C(BRASS_E))


def st_iron(U, V, isl):
    return st_metal3(U, V, isl, C(IRON), C(IRON_E))


def st_suede(U, V, isl):
    """The boots' turned cuffs: a lighter cognac suede (napped), a lighter worn edge with a dark stitch."""
    n = K.fbm(U, V, 9, 4, 31)
    fine = K.vnoise(U, V, 160, 32)
    col = C("#7A4E30")[None, None, :] * (0.8 + 0.3 * n + 0.1 * fine)[..., None]
    d = edist(U, V, isl, "b")
    col = K.lerp(col, C("#9A6E4A"), K.sstep(0.03, 0.0, d) * 0.7)
    col, hgt = stitches(col, 0.002 * fine, U, V, isl, "b", 0.03, "#2F2219", 0.03)
    return col, hgt


STYLES = {
    "tunic": st_tunic, "lining": st_lining, "linen": st_linen, "wool": st_wool, "wrap": st_wrap,
    "leather": st_leather, "gaiter": st_gaiter, "jerkin": st_jerkin, "suede": st_suede, "sole": st_sole, "brass": st_brass,
    "iron": st_iron, "cape": st_cape, "cape_in": st_cape_in, "antler": st_antler, "cord": st_cord,
    "feather": st_feather, "plume": st_plume, "wood": st_wood, "quiver": st_quiver, "rope": st_rope,
    "bowwood": st_bowwood, "kerchief": st_kerchief,
}

# (metalness, roughness) per style: Roblox SurfaceAppearance MetalnessMap / RoughnessMap
MR = {"brass": (1.0, 0.40), "iron": (1.0, 0.48), "leather": (0.0, 0.62), "gaiter": (0.0, 0.66), "jerkin": (0.0, 0.58), "quiver": (0.0, 0.55),
      "suede": (0.0, 0.85), "sole": (0.0, 0.8), "antler": (0.0, 0.45), "wood": (0.0, 0.7), "bowwood": (0.0, 0.55),
      "rope": (0.0, 0.88), "feather": (0.0, 0.8), "plume": (0.0, 0.8)}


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
        if isl.params.get("hard"):
            r = 0.46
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


def arms_out(body, deg):
    """Hold both arms out sideways (deg 0 = back to rest): v3 bakes the base layers' AO like this, so the hanging
    arms and sleeves leave no dark tear stains on the tunic's and the jerkin's sides."""
    arm = body.arm
    for side, sg in (("Left", 1.0), ("Right", -1.0)):
        for bn in (side + "UpperArm",):
            b = arm.data.bones[bn]
            ax = (b.matrix_local.to_3x3().inverted() @ Y).normalized()
            pb = arm.pose.bones[bn]
            best = None
            for sgn in (1.0, -1.0):
                pb.matrix_basis = Matrix.Rotation(math.radians(deg * sgn), 4, ax)
                bpy.context.view_layer.update()
                ob = body.parts[side + "LowerArm"]
                e = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
                m = e.to_mesh()
                reach = max((ob.matrix_world @ v.co).x * sg for v in m.vertices)
                e.to_mesh_clear()
                if best is None or reach > best[0]:
                    best = (reach, sgn)
            pb.matrix_basis = Matrix.Rotation(math.radians(deg * best[1]), 4, ax)
            bpy.context.view_layer.update()


def bake_split_ao(objs, P, body=None):
    outer = [ob for k, ob in objs.items() if k not in BASE_LAYERS]
    base = [ob for k, ob in objs.items() if k in BASE_LAYERS]
    for ob in outer:
        ob.hide_render = True
    if V3 and body is not None:
        arms_out(body, 70.0)
    ao_base = K.bake_ao(base, samples=24, distance=0.32)
    if V3 and body is not None:
        body.pose("rest")
        bpy.context.view_layer.update()
    for ob in outer:
        ob.hide_render = False
    ao = K.bake_ao(outer, samples=24, distance=0.32)
    for k in BASE_LAYERS:
        for isl in set(P[k].sub.isl):
            if isl.rect and not isl.shared:
                x0, y0, w, h = isl.rect
                ao[y0:y0 + h, x0:x0 + w] = ao_base[y0:y0 + h, x0:x0 + w]
    return ao


SETTLE_GAP = 0.010
# outer layers in settling order and what each must stay outside of ("body" = the rest-pose body without the head)
SETTLE = (
    ("Pas", ("body", "Koszula", "Spodnie", "Kaftan", "Kubrak", "Buty")),
    ("Karwasze", ("body", "Koszula", "Kaftan")),
    ("Peleryna", ("body", "Koszula", "Kaftan", "Kubrak", "Karwasze")),
    ("Pas", ("body", "Koszula", "Kaftan", "Kubrak", "Peleryna")),
    ("Kolczan", ("body", "Koszula", "Kaftan", "Kubrak", "Karwasze", "Peleryna", "Pas")),
)

# what a layer does not settle against: the belt meets the hanging arms only in the rest pose (they swing clear)
SETTLE_SKIP = {"Pas": ("arms", "sleeve", "sleeve_R")}
# the quiver and its load are fitted to the back by quiver_frame: only the rope and the bow settle
SETTLE_ONLY = {"Kolczan": ("rope", "cord", "strap", "leather_in", "bow")}


def comp_set(comp, _cache={}):
    key = id(comp)
    if key not in _cache:
        _cache.clear()
        _cache[key] = set(comp)
    return _cache[key]


def components(sub):
    """Connected vertex groups of a sub-mesh (union-find over faces)."""
    par = list(range(len(sub.co)))

    def find(a):
        while par[a] != a:
            par[a] = par[par[a]]
            a = par[a]
        return a

    for f in sub.faces:
        r = find(f[0])
        for v in f[1:]:
            q = find(v)
            if q != r:
                par[q] = r
    groups = {}
    for v in range(len(sub.co)):
        groups.setdefault(find(v), []).append(v)
    return list(groups.values())


def settle(P, body, rounds=8):
    """v2: push every outer layer just outside what lies under it in the rest pose (the belt off the jerkin and tabs,
    the bracers off the sleeves, the strap and rope off the capelet...). Small parts (buckles, pouches, beads, arrows)
    move as a whole by their largest push; ribbons and sheets bend per vertex with smoothed pushes."""
    set_pose(body, "rest")
    bodym = Sub()
    for k, ob in body.parts.items():
        if k == "Head":
            continue
        co, _, polys = world_mesh(ob)
        b = len(bodym.co)
        bodym.co.extend(co)
        bodym.faces.extend(tuple(b + i for i in f) for f in polys)
    bodyarms = Sub()
    for k, ob in body.parts.items():
        if k == "Head" or "Arm" in k or "Hand" in k:
            continue
        co, _, polys = world_mesh(ob)
        b = len(bodyarms.co)
        bodyarms.co.extend(co)
        bodyarms.faces.extend(tuple(b + i for i in f) for f in polys)
    moved = {}
    for who, below in SETTLE:
        if who not in P or who in os.environ.get("TR_NOSETTLE", ""):
            continue
        skip = SETTLE_SKIP.get(who, ())
        subs = [(bodyarms if "arms" in skip else bodym) if k == "body" else P[k].sub
                for k in below if k == "body" or k in P]
        h = Sub()
        for s_ in subs:
            b = len(h.co)
            h.co.extend(s_.co)
            for fi, f in enumerate(s_.faces):
                if s_.isl and (s_.isl[fi].name in LINING or s_.isl[fi].name in skip):
                    continue  # linings face the body: their normals would push inwards
                h.faces.append(tuple(b + i for i in f))
        tree = BVHTree.FromPolygons([tuple(q) for q in h.co], h.faces)
        sub = P[who].sub
        radial = who != "Karwasze"
        comps = components(sub)
        only = SETTLE_ONLY.get(who)
        if only:
            fisl = {}
            for fi, f in enumerate(sub.faces):
                for v in f:
                    fisl.setdefault(v, set()).add(sub.isl[fi].name)
            comps = [c for c in comps if all(fisl.get(v, set()) <= set(only) for v in c)]
        nb = [[] for _ in sub.co]
        for f in sub.faces:
            for i, a in enumerate(f):
                nb[a].append(f[i - 1])
                nb[a].append(f[(i + 1) % len(f)])
        for _ in range(rounds):
            disp = [Vector() for _ in sub.co]
            def need(p):
                loc, n, _, dist = tree.find_nearest(p, 0.08)
                if loc is None:
                    return None
                if radial:
                    out = (p - Vector((0.0, 0.0, min(p.z, 1.30)))).normalized()
                    if n.dot(out) < 0:
                        n = -n
                    d = (p - loc).dot(n)
                    if d < -0.04:
                        return None  # deep under: tucked in on purpose (strap ends, the tongue) or a far face
                    # pushed straight outwards (a push along a slanted face slid buckles sideways round by round)
                    return out * min((SETTLE_GAP - d) / max(n.dot(out), 0.5), 0.03) if d < SETTLE_GAP else None
                d = (p - loc).dot(n)
                return n * (SETTLE_GAP - d) if d < SETTLE_GAP else None

            for vi, p in enumerate(sub.co):
                q = need(p)
                if q is not None:
                    disp[vi] = q
            for f in sub.faces:
                pts = [sub.co[v] for v in f]
                c = sum(pts, Vector()) / len(pts)
                for sp in ([c] + [(pts[i] + pts[i - 1]) * 0.5 for i in range(len(pts))]
                           + [(pts[i] + c) * 0.5 for i in range(len(pts))]):
                    q = need(sp)
                    if q is not None:
                        for v in f:
                            if q.length > disp[v].length:
                                disp[v] = q
            total = 0
            for comp in comps:
                big = max((disp[v] for v in comp), key=lambda q: q.length)
                if big.length < 1e-6:
                    continue
                total += 1
                cs = [sub.co[v] for v in comp]
                ext = (Vector((max(q.x for q in cs), max(q.y for q in cs), max(q.z for q in cs)))
                       - Vector((min(q.x for q in cs), min(q.y for q in cs), min(q.z for q in cs)))).length
                isl0 = next((sub.isl[fi].name for fi, f in enumerate(sub.faces) if f[0] in comp_set(comp)), "")
                if ext < 0.40 and isl0 not in ("qstrap", "rope"):
                    for v in comp:
                        sub.co[v] = sub.co[v] + big
                else:
                    # ribbons, tubes, sheets: each vertex takes the largest push within a small radius, so the
                    # inner and the outer face of a strap (and a tube's whole cross-section) move together
                    kd = KDTree(len(comp))
                    for v in comp:
                        kd.insert(sub.co[v], v)
                    kd.balance()
                    sm = {}
                    for v in comp:
                        best = disp[v]
                        for _, q, _ in kd.find_range(sub.co[v], 0.05):
                            if disp[q].length > best.length:
                                best = disp[q]
                        sm[v] = best
                    for v in comp:
                        sub.co[v] = sub.co[v] + sm[v]
            moved[who] = moved.get(who, 0) + total
            if os.environ.get("TR_SETTLE_DBG"):
                print("  settle", who, "parts", total,
                      "max push %.3f" % max((q.length for q in disp), default=0.0))
                for comp in comps:
                    mx = max(disp[v].length for v in comp)
                    if mx > 0.004:
                        c = sum((sub.co[v] for v in comp), Vector()) / len(comp)
                        print("     ", sub.isl[[fi for fi, f in enumerate(sub.faces) if f[0] == comp[0]][0]].name
                              if any(f[0] == comp[0] for f in sub.faces) else "?", len(comp), "%.3f" % mx,
                              "(%.2f %.2f %.2f)" % tuple(c))
            if total == 0:
                break
    print("settle: parts moved", moved)


def make(variant, templates, out, bake=True):
    lclib.clear()
    body = cialo_b.build(templates)
    add_cape_bone(body)
    skin_body(body)
    P, I = build_outfit(variant)
    settle(P, body)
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
    ao = bake_split_ao(objs, P, body)
    for isl in K.ISL.values():
        if isl.shared and isl.rect:
            x0, y0, w, h = isl.rect
            ao[y0:y0 + h, x0:x0 + w] = 1.0
    cin = K.ISL.get("cape_in")
    if cin is not None and cin.rect:
        # v3: the lining faces the body, so the bake turns it black; keep half of it (the painted gradient does the rest)
        x0, y0, w, h = cin.rect
        ao[y0:y0 + h, x0:x0 + w] = 0.45 + 0.55 * ao[y0:y0 + h, x0:x0 + w]
    if V3:
        # v3: the jerkin's AO without the round dark spots where the sleeves come out of its armholes: per height
        # (v) at least the 75th percentile round the body (the belt's and the tabs' shadows come from other rows)
        isl = K.ISL.get("jerk")
        if isl is not None and isl.rect:
            x0, y0, w, h = isl.rect
            blk = ao[y0:y0 + h, x0:x0 + w]
            ax_ = 0 if isl.rot else 1
            pct = np.percentile(blk, 75, axis=ax_, keepdims=True)
            ao[y0:y0 + h, x0:x0 + w] = np.maximum(blk, pct)
        # v3: deeper contact shadow on the capelet and the hood (under the hood, the strap and the quiver)
        for nm in ("cape", "hood"):
            isl = K.ISL.get(nm)
            if isl is not None and isl.rect:
                x0, y0, w, h = isl.rect
                ao[y0:y0 + h, x0:x0 + w] = np.clip(ao[y0:y0 + h, x0:x0 + w], 0, 1) ** 1.8
    a = np.clip(ao, 0, 1) ** 0.9
    dirt = np.ones((K.ATLAS, K.ATLAS, 3)) * np.array([0.24, 0.24, 0.20])
    col = col * (a[..., None] + (1 - a[..., None]) * dirt)
    from PIL import Image

    img = Image.fromarray((np.flipud(np.clip(col, 0, 1)) * 255).astype(np.uint8))
    paths = {"color": os.path.join(out, "%s_atlas.png" % variant), "normal": os.path.join(out, "%s_atlas_normal.png" % variant),
             "metal": os.path.join(out, "%s_metal.png" % variant), "rough": os.path.join(out, "%s_rough.png" % variant)}
    img.save(paths["color"])
    Image.fromarray((np.flipud(nrm * 0.5 + 0.5) * 255).astype(np.uint8)).save(paths["normal"])
    mi = Image.fromarray((np.flipud(met) * 255).astype(np.uint8))
    ri = Image.fromarray((np.flipud(np.clip(rough, 0, 1)) * 255).astype(np.uint8))
    if V3:
        # v3: metalness and roughness maps at 512 (the brief allows MR 512)
        mi, ri = mi.resize((512, 512), Image.BILINEAR), ri.resize((512, 512), Image.BILINEAR)
    mi.save(paths["metal"])
    ri.save(paths["rough"])
    mats = K.outfit_materials(paths["color"], paths["normal"], "TR_" + variant)
    for ob in objs.values():
        ob.data.materials.clear()
        for m in mats:
            ob.data.materials.append(m)
    return body, objs, tris, P, paths


TITLES = {"v1a": "Tropiciel v1a - duzy kolczan na skos plecow (lotki nad lewym barkiem), pelerynka z kapturem, lina przez bark",
          "v1b": "Tropiciel v1b - kolczan na skos, luk cisowy w druga strone, pelerynka z kolnierzem i chusta, lina przy biodrze",
          "v2": "Tropiciel v2 - duzy kolczan na skos (lotki nad lewym barkiem), pelerynka z kapturem, zwoj liny przy biodrze",
          "v3": "Tropiciel v3 - rdzawe lotki wysokim wachlarzem nad lewym barkiem, ciemny kolczan z szerokimi obreczami, "
                "sztylpy sznurowane z boku, dlugi karwasz"}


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

    if name not in ("run", "run2"):
        body.pose(name)
        if name in CAPE_SWING and "Cape" in arm.pose.bones:
            rot("Cape", CAPE_SWING[name])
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
    titled(im, TITLES.get(variant, "Tropiciel " + variant)).save(p)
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
    ImageDraw.Draw(sheet).text((10, 9), "Tropiciel %s - tylko mapy Roblox (kolor, normal, metal, szorstkosc); "
                               "bez sheen, bez emisji" % variant, fill=(230, 226, 214))
    p = os.path.join(out, "%s_roblox_mapy.png" % variant)
    sheet.save(p)
    for k, ob in objs.items():
        ob.data.materials.clear()
        for m in saved[k]:
            ob.data.materials.append(m)
    return p


# ---------------------------------------------------------------------------------------------------------------


def atlas_sheet(out, variant, paths):
    """The colour atlas next to the normal map (one image for the report)."""
    from PIL import Image

    a = Image.open(paths["color"]).convert("RGB").resize((768, 768))
    n = Image.open(paths["normal"]).convert("RGB").resize((768, 768))
    im = Image.new("RGB", (1536, 768))
    im.paste(a, (0, 0))
    im.paste(n, (768, 0))
    p = os.path.join(out, "%s_atlas_plansza.png" % variant)
    titled(im, "Tropiciel %s - atlas koloru 1024 (lewo) i normal (prawo)" % variant).save(p)
    return p



# ---------------------------------------------------------------------------------------------------------------
# poke-through check, report, export

LINING = ("lining", "linen_in", "leather_in", "cape_in")
LAYER = {"Spodnie": 1, "Koszula": 2, "Kaftan": 3, "Kubrak": 4, "Buty": 4}
BASE_IN = ("Koszula", "Spodnie", "Kaftan", "Kubrak", "Buty")
OUTER = ("Pas", "Karwasze", "Peleryna", "Kolczan")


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
    outer layer (belt and items, straps, bracers, capelet with hood/kerchief, quiver, rope, bow) against every other
    layer and the body (not the head), at rest and in the poses."""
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
                if k == who or (pose, k, who) in report or k == "body:Head":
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


def head_check(body, objs, poses=("rest", "walk", "run", "run2")):
    """v3: the arrows' fan and the feathers against the block head (clip_check leaves the head out): intersecting
    triangle pairs and the nearest gap of the quiver's load to the head per pose."""
    out = {}
    for pose in poses:
        set_pose(body, pose)
        hm = world_mesh(body.parts["Head"])
        ht = BVHTree.FromPolygons(hm[0], hm[2])
        res = {}
        for k in ("Kolczan", "Peleryna"):
            m = world_mesh(objs[k])
            res[k] = len(BVHTree.FromPolygons(m[0], m[2]).overlap(ht))
        m = world_mesh(objs["Kolczan"])
        gap = min((ht.find_nearest(q)[3] for q in m[0] if q.z > 1.9), default=9.0)
        res["odstep_kolczan_glowa"] = round(gap, 3)
        out[pose] = res
    set_pose(body, "rest")
    print("head", out)
    return out


def silhouette(body, objs):
    """The outline from the back at rest: width in z bands (head level: the fletchings; shoulders; waist; tabs) and the
    highest point of the quiver's load."""
    set_pose(body, "rest")
    co = []
    for k in ("Peleryna", "Kolczan", "Pas", "Kaftan", "Kubrak"):
        co += world_mesh(objs[k])[0]
    xs = np.array([[q.x, q.y, q.z] for q in co])
    out = {}
    for name, z0, z1 in (("glowa_z1.95-2.5", 1.95, 2.5), ("barki_z1.35-1.60", 1.35, 1.60), ("pas_z0.3-0.6", 0.3, 0.6),
                         ("dol_z-0.4-0.0", -0.4, 0.0)):
        m = (xs[:, 2] > z0) & (xs[:, 2] < z1)
        out[name] = [round(float(xs[m, 0].min()), 3), round(float(xs[m, 0].max()), 3)] if m.any() else []
    out["najwyzej_z"] = round(float(xs[:, 2].max()), 3)
    return out


LAYERS_TXT = ["Koszula (len kremowy: kolnierz, mankiety)", "Kaftan (len oliwkowy, rozciety dol)",
              "Kubrak (skora koniakowa, sznurowanie, patki)", "Peleryna-pelerynka (welna oliwkowa, postrzepiony brzeg)"]
MATERIALS = ["len (koszula, kaftan, owijacze; chusta tylko v1b)", "welna (pelerynka, spodnie)",
             "skora (kubrak, pas, buty, karwasze, kolczan, sakwy, pochwa)", "konopie (lina), pierze (lotki, piora)",
             "poroze (rekojesc, kolki, koralik), drewno (strzaly; luk cisowy tylko v1b)",
             "mosiadz i zelazo (klamry, obrecze, zapinka)"]
ACCESSORIES = {
    "v1a": ["duzy kolczan na skos plecow (stopa przy prawym biodrze, wylot nad lewym barkiem): wytloczona strzala, "
            "sznurowany szew, 2 mosiezne obrecze, kieszonka z klapka, fredzle przy stopie",
            "11 strzal wachlarzem nad lewym barkiem (lotki kremowe w paski, szare, z rdzawym paskiem)",
            "2 dlugie piora bazancie przy wylocie kolczana", "pas kolczana przez piers z mosiezna klamra",
            "zwoj liny konopnej przez prawy bark do lewego biodra (3 pasma, 3 owijki)",
            "kaptur opuszczony na plecach (wywiniety brzeg)", "mosiezna zapinka-pierscien z zelazna szpila na sznurach",
            "noz do skorowania w pochwie (rekojesc z poroza, zelazny bolster)", "sakwa z klapka i kolkiem z poroza",
            "duza sakwa na plecach przy lewym biodrze (fredzle)", "rzemyk z koralikiem i 2 piorkami przy pasie",
            "pas z mosiezna klamra i dlugim jezykiem", "karwasz luczniczy (lewe przedramie, mosiezna plytka)",
            "mankiet skorzany (prawy nadgarstek)", "rzemyki sciagajace rekawy nad lokciem (x2)",
            "owijacze lydek z rzemieniami na krzyz (x2)", "wysokie buty z wywinietymi cholewami i paskiem z klamra (x2)"],
}
ACCESSORIES["v1b"] = [a for a in ACCESSORIES["v1a"] if not a.startswith(("zwoj liny", "kaptur", "duza sakwa"))] + [
    "luk cisowy na plecach (gorny koniec nad prawym barkiem, owijka, nasadki z rogu)",
    "zwoj liny przy lewym biodrze z tylu (4 petle, 2 owijki)", "chusta zawiazana pod szyja, trojkat na plecach",
    "stojacy kolnierz pelerynki"]
ACCESSORIES["v2"] = [a for a in ACCESSORIES["v1a"] if not a.startswith(("zwoj liny", "duza sakwa", "rzemyk z koralikiem",
                                                                         "karwasz"))] + [
    "zwoj liny konopnej przy lewym biodrze z tylu (4 petle, 2 owijki, rzemien do pasa)",
    "rzemyk z koralikiem z poroza i 2 piorkami pod klamra pasa kolczana",
    "karwasz luczniczy (lewe przedramie, otwarty od strony ciala, sznurowany z przodu, mosiezna plytka)"]

ACCESSORIES["v3"] = [a for a in ACCESSORIES["v2"] if not a.startswith(
    ("duzy kolczan", "11 strzal", "2 dlugie piora", "kaptur", "mankiet", "owijacze", "wysokie buty", "karwasz"))] + [
    "duzy kolczan na skos plecow (ciemna skora, 2 tony ciemniej od pelerynki): wytloczona strzala, sznurowany szew, "
    "2 szerokie mosiezne obrecze (pas 0,046), kieszonka z klapka, fredzle przy stopie",
    "11 strzal wysokim wachlarzem nad lewym barkiem (lotki rdzawe w ciemne paski, ciemne w jasne paski, ciemne z "
    "rdzawym pasem)",
    "2 dlugie ciemne piora bazancie w jasne paski przy wylocie kolczana (0,69 i 0,57)",
    "kaptur opuszczony na plecach (szew srodkowy, 2 falty, ciemniejszy wywiniety brzeg)",
    "karwasz luczniczy (lewe przedramie, ~70%: twarda gladka skora z tloczonym pnaczem, mosiezna wygieta plytka z "
    "2 nitami od zewnatrz, sznurowany z przodu)",
    "krotki gladki mankiet (prawy nadgarstek, z paskiem)",
    "skorzane sztylpy sznurowane z boku (x2): zelazne oczka, pasek z zelazna klamra pod kolanem, konce rzemienia",
    "wysokie buty z gladka cholewa bez wywiniecia (rolowany brzeg, uszko z tylu, pasek z klamra) (x2)"]
LAYERS_V3 = ["Koszula (len kremowy: kolnierz, mankiety)", "Kaftan (len oliwkowy ciemny, rozciety dol)",
             "Kubrak (skora koniakowa przygaszona, sznurowanie, patki)",
             "Peleryna-pelerynka (welna oliwkowa chlodna, ciemny rabek, przetarte barki)"]
MATERIALS_V3 = ["len (koszula, kaftan)", "welna (pelerynka, spodnie)",
                "skora (kubrak, pas, buty, sztylpy, karwasz twardy, kolczan, sakwy, pochwa)",
                "konopie (lina), pierze (lotki, piora)", "poroze (rekojesc, kolki, koralik), drewno (strzaly)",
                "mosiadz i zelazo (klamry, obrecze, zapinka, plytka karwasza, oczka sztylp)"]


def write_report(path, variant, tris, rep, extra=None):
    import json

    nonhead = tris
    out = {
        "rzecz": "postac.tropiciel", "wersja": variant, "cialo": "cialo_b v3",
        "trojkaty": {"warstwy": tris, "razem": sum(tris.values()), "limit_razem": 11700, "limit_warstwa": 4000,
                     "max_warstwa": max(nonhead.values())},
        "warstwy_ubioru": LAYERS_V3 if variant == "v3" else LAYERS_TXT,
        "materialy": MATERIALS_V3 if variant == "v3" else MATERIALS,
        "akcesoria": ACCESSORIES.get(variant, ACCESSORIES["v1a"]),
        "atlas": {"rozmiar": K.ATLAS, "normal": True, "metal": True, "szorstkosc": True,
                  "mr_rozmiar": 512 if variant == "v3" else K.ATLAS,
                  "wypelnienie_proc": round(100.0 * sum(i.rect[2] * i.rect[3] for i in K.ISL.values() if i.rect)
                                            / K.ATLAS ** 2, 1)},
        "przebicia": {
            "metoda": "clip_check: (1) wierzcholki warstw wewnetrznych (cialo bez glowy i dloni, %s) zakryte w "
                      "spoczynku i odsloniete w pozie; (2) przeciecia trojkatow kazdej warstwy zewnetrznej (%s) z kazda "
                      "inna warstwa i z cialem " % (", ".join(k for k in BASE_IN if k in tris),
                                                    ", ".join(k for k in OUTER if k in tris)) +
                      "w spoczynku, chodzie i biegu (oba kroki)",
            "pozy": {"walk": "lclib walk", "run": "krok biegu: nogi +-48, kolano 75, rece +-45 (run i run2: oba kroki)"},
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
            MEAS["glowa"] = head_check(body, objs)
            print("silhouette", sil)
            print("meas", MEAS)
            write_report(args.report or os.path.join(args.out, "%s_pomiary.json" % v), v, tris, rep,
                         dict({"sylwetka_tyl": sil}, **MEAS))
        if "glb" in only:
            size = export_glb(body, objs, os.path.join(args.out, "%s_tropiciel.glb" % v))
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
