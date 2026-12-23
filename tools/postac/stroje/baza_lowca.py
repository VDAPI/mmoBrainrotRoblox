"""Outfit "Gajowy" (postac.baza_lowca): the Hunter's (Łowca) free default outfit on body B v3 (docs/zespol/postac/
BRIEFY-R10.md). A village forester: plain cloth and leather, no gold, no glow, no trophies.

The pipeline (poses, settle, poke-through check, AO bake, renders, export) and the shared small parts are imported from
tropiciel.py / tropiciel_kit.py; this file has only what makes the Forester: the geometry here, the painted materials
in baza_lowca_paint.py.

Signature: a short green mantle, closed over the chest, with a row of big pointed dags edged in bright green; a low
quiver lying across the small of the back, its fletchings standing out past the right arm.
Apart from the Tracker (olive open capelet with a hood, big quiver up over the left shoulder, front-laced jerkin, green
sleeves, dark trousers) and the Forest Warden (long leafy cloak, upright quiver, cream cross-gartered calves).

Variants:
  v1a  mantle in two tiers of dags (a short dark one over a longer lighter one), a turned-down collar
  v1b  one tier, longer over the left (bow) arm and short over the right, a hood down on the back, the quiver steeper
  v2   chosen direction (from v1a, reasons in VARIANTS)
  v3   v2 with 8 big uneven dags, broad folds from the shoulders, real three-vaned arrows, no poke-through at the
       armpit and the arch (the arrows, folds and fixes are shared code: the old pictures of v1-v2 are in git history)

Layers: Koszula (linen shirt: body, sleeves, the tail under the coat), Spodnie (green wool), Kaftan (leather coat to
mid-thigh, laced down the left side), Buty (tall soft boots with linen bands), Pas (belt, pouch, knife, line), Karwasze
(bracer left, archer's glove right), Peleryna (mantle, collar / hood, brooch, bird call), Kolczan (quiver, arrows).

CLI: /tmp/bpyenv/bin/python -I tools/postac/stroje/baza_lowca.py --templates DIR --out DIR [--variant v3]
     [--only tris,check,glb,sheet,close,player,run2,back,beside,roblox] [--samples 24] [--threads 2]
     beside also needs --old PNG (a render of today's class outfit) and --other GLB,ATLAS,NORMAL (a finished outfit)
"""

import argparse
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import tropiciel as T  # noqa: E402,I001
import baza_lowca_paint as BP  # noqa: E402

import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Vector  # noqa: E402

K = T.K
X, Y, Z = K.X, K.Y, K.Z
Piece, Sub, island, rigid, smooth = K.Piece, K.Sub, K.island, K.rigid, K.smooth
PI, D2R, AX, EXP, G = T.PI, T.D2R, T.AX, T.EXP, T.G

VARIANTS = {
    "v1a": dict(tiers=2, hood=False, asym=0.0, tilt=0.05, seed=4, teeth=13, depth=1.0),
    "v1b": dict(tiers=1, hood=True, asym=0.16, tilt=0.24, seed=9, teeth=13, depth=1.0),
    # v2: v1a's collar and low quiver, but one tier with fewer, deeper dags (two tiers read as a frill), a little longer
    # over the bow arm (v1b); no hood and no steep quiver (both are the Tracker's)
    "v2": dict(tiers=1, hood=False, asym=0.05, tilt=0.09, seed=4, teeth=11, depth=1.3),
    # v3: fewer, bigger, uneven dags that still read from 35 studs
    "v3": dict(tiers=1, hood=False, asym=0.05, tilt=0.09, seed=4, teeth=8, depth=1.0,
               dags=((0.92, 0.31), (1.02, 0.36), (0.90, 0.26), (1.12, 0.39), (1.22, 0.37), (0.78, 0.24), (1.12, 0.38),
                     (0.90, 0.29))),
}
TITLES = {
    "v1a": "Gajowy v1a - pelerynka w dwoch pietrach zebow, niski kolczan w poprzek ledzwi, lotki przy prawym boku",
    "v1b": "Gajowy v1b - pelerynka dluzsza na lewym ramieniu, kaptur na plecach, kolczan stromiej",
    "v2": "Gajowy v2 - zielona pelerynka z glebokimi zebami i kolnierzem, niski kolczan, lotki za prawym bokiem",
    "v3": "Gajowy v3 - 8 duzych nierownych zebow, szerokie faldy od barkow, prawdziwe strzaly w niskim kolczanie",
}

# what the imported pipeline reads
T.V3 = True
T.OLIVE, T.OLIVE_L, T.OLIVE_D = BP.GREEN, BP.GREEN_L, BP.GREEN_D
T.STYLES.update(BP.STYLES)
T.MR.update(BP.MR)
T.TITLES = TITLES
T.BASE_LAYERS = T.BASE_IN = ("Koszula", "Spodnie", "Kaftan", "Buty")
T.LAYER = {"Spodnie": 1, "Koszula": 2, "Kaftan": 3, "Buty": 4}
# the shirt's sleeves: fuller above the bracer, close at the wrist
T.SLEEVE = [(0.20, 0.182, 0.188), (0.36, 0.200, 0.206), (0.56, 0.222, 0.228), (0.78, 0.244, 0.250),
            (0.98, 0.258, 0.264), (1.18, 0.256, 0.262), (T.SH.z, 0.254, 0.260)]
# only the bracer settles: the glove is an offset of the hand itself, its cuff is fitted by hand (against the coat)
T.SETTLE_ONLY = dict(T.SETTLE_ONLY, Karwasze=("bracer", "strap", "leather_in", "brass"))
# the coat's waist narrower than the Tracker's tunic: the sleeve's inner side hangs beside it, not in it, so nothing slides
# out of the coat's side under the armpit when the arm swings
T.TORSO = [(z, 0.722 if z == 0.95 else a, b, cy) for z, a, b, cy in T.TORSO]
MEAS = T.MEAS


# ---------------------------------------------------------------------------------------------------------------
# weights


def coat_w(p):
    """The coat's skirt is one cloth round both legs: its middle is shared, so it stretches in a stride (no slit)."""
    k = smooth(0.30, -0.36, p.z)
    s = smooth(-0.20, 0.20, p.x)
    up = smooth(0.30, 0.60, p.z)
    return {"UpperTorso": up, "LowerTorso": (1 - up) * (1 - k), "LeftUpperLeg": (1 - up) * k * s,
            "RightUpperLeg": (1 - up) * k * (1 - s)}


def belt_w(p):
    """What hangs from the belt goes with the coat's skirt below it."""
    w = coat_w(Vector((p.x, p.y, min(p.z, 0.30))))
    return {k: v for k, v in w.items() if k != "UpperTorso"}


# ---------------------------------------------------------------------------------------------------------------
# islands


def islands(cfg):
    I = {}
    leather = dict(style="leather")
    I["torso"] = island("torso", "shirt", 0.40)
    I["tail"] = island("tail", "shirt", 0.85, hem=True)
    I["sleeve"] = island("sleeve", "shirt", 1.0, sleeve=True)
    I["lining"] = island("lining", "lining", 0.3, shared=True)
    I["linen_in"] = island("linen_in", "linen", 0.3, shared=True, dark=True)
    I["collar"] = island("collar", "linen", 1.0, edges="t", stitch="t")
    I["cuff"] = island("cuff", "linen", 1.0, edges="b", stitch="b", frill=True, base="#CFC2A0")
    I["seat"] = island("seat", "trouser", 0.35)
    I["leg"] = island("leg", "trouser", 0.8, leg=True)
    I["coat"] = island("coat", "coat", 1.15)
    I["leather_in"] = island("leather_in", density=0.25, shared=True, base="#2A1E16", base2="#33261C", edges="", **leather)
    I["lace"] = island("lace", density=0.8, shared=True, base="#C9B98F", base2="#D8CBA6", edges="", **leather)
    boot = dict(base="#4A3222", base2="#5C402B")
    I["boot"] = island("boot", density=0.9, creases=True, edges="", mud="foot", **boot, **leather)
    I["upper"] = island("upper", density=0.95, creases=True, edges="t", stitch="t", mud="shaft", seam_back=True, soft=True,
                        **boot, **leather)
    I["shaft"], I["bootcuff"] = K.Island("shaft", "leather"), K.Island("bootcuff", "leather")  # not used (T.build_boot)
    I["sole"] = island("sole", "sole", 0.5)
    I["band"] = island("band", "band", 1.1)
    I["belt"] = island("belt", density=1.3, base="#4A3022", base2="#5A3C2A", edges="lr", stitch="lr", scuff=True, **leather)
    I["strap"] = island("strap", density=1.1, shared=True, base="#3E2A1E", base2="#4E3626", edges="lr", stitch="lr",
                        **leather)
    I["pouch"] = island("pouch", density=1.3, shared=True, base="#6A4A30", base2="#7A5838", edges="", seam_back=True,
                        **leather)
    I["flap"] = island("flap", density=1.4, shared=True, base="#5A3C28", base2="#6A4A32", edges="lrt", stitch="lrt",
                       scuff=True, **leather)
    I["sheath"] = island("sheath", density=1.4, base="#3A281C", base2="#4A3424", edges="", tool=True, **leather)
    I["bracer"] = island("bracer", density=1.4, base="#5A3F2A", base2="#6B4C34", edges="tb", stitch="tb", hard=True,
                         scuff=True, **leather)
    I["glove"] = island("glove", "glove", 1.3)
    I["gauntlet"] = island("gauntlet", density=1.3, base="#8A6440", base2="#9A7450", edges="tb", stitch="tb", soft=True,
                           scuff=True, **leather)
    I["brass"] = island("brass", "brass", 1.2, shared=True)
    I["iron"] = island("iron", "iron", 1.0, shared=True)
    I["antler"] = island("antler", "antler", 1.4, grain=True)
    I["cord"] = island("cord", "cord", 1.2, shared=True)
    I["rope"] = island("rope", "rope", 1.1, shared=True)
    I["cape"] = island("cape", "mantle", 1.1, lower=cfg["tiers"] == 2)
    if cfg["tiers"] == 2:
        I["cape2"] = island("cape2", "mantle", 1.15, upper=True)
    I["cape_in"] = island("cape_in", "mantle_in", 0.45)
    if cfg["hood"]:
        I["hood"] = island("hood", "cape", 1.2, hood=True)
        I["roll"] = island("roll", "cape", 1.0, roll=True)
        I["hoodrim"] = island("hoodrim", "cape", 1.1, roll=True, rim=True)
    else:
        I["fold"] = island("fold", "mantle", 1.2, fold=True)
    I["brooch"] = island("brooch", "brooch", 2.4)
    I["quiver"] = island("quiver", "lowquiver", 1.45)
    I["qmouth"] = island("qmouth", density=1.4, base="#4A3022", base2="#5A3C2A", edges="tb", stitch="tb", soft=True, **leather)
    I["shaft_w"] = island("shaft_w", "wood", 1.0, shared=True)
    for nm, kw in (("fletch", {}), ("fletch2", {"pale": True})):
        I[nm] = island(nm, "vane", 1.6, shared=True, norot=True, **kw)
        I[nm].lo, I[nm].hi = [0.0, 0.0], [0.075, 0.26]
        I[nm].gb = [0.0, 0.075, 0.0, 0.26]
    I["plume"] = island("plume", "quill", 1.8, shared=True, norot=True)
    I["plume"].lo, I["plume"].hi = [0.0, 0.0], [0.10, 0.48]
    I["plume"].gb = [0.0, 0.10, 0.0, 0.48]
    return I


# ---------------------------------------------------------------------------------------------------------------
# shirt


def build_shirt_body(I):
    s = Sub()
    rings = [K.ring(Vector((0, cy, z)), X, Y, a, b, EXP, 16) for z, a, b, cy in T.TORSO if z != 0.40]
    idx, us, vs = s.grid(rings, I["torso"])
    s.cap(idx[0], us, vs[0], Vector((0, 0, 0.46)), I["torso"])
    return s


def build_sleeve(I):
    """The Tracker's sleeve, flat on its inner side from the elbow to the armpit (beside the coat, see T.TORSO above)."""
    s = T.build_sleeve_left(I, elbow=True)
    s.co = [Vector((max(q.x, 0.774 - 0.040 * smooth(0.98, 1.16, q.z)), q.y, q.z)) if 0.50 < q.z < 1.20 else q
            for q in s.co]
    return s


def build_shirt_tail(I):
    """The shirt's tail showing as a pale band under the coat."""
    s = Sub()
    rows = []
    for z, off in ((-0.485, 0.012), (-0.34, 0.012), (-0.12, 0.004), (0.12, 0.0)):
        a, b = T.skirt_dims(z)
        a = min(a, 0.765 + 0.10 * smooth(-0.30, -0.48, z))
        amp = 0.022 * smooth(0.15, -0.45, z)
        rows.append(K.ring(Vector((0, 0, z)), X, Y, a + off, b + off, EXP, 26,
                           mod=lambda t, amp=amp: 1 + amp * math.sin(9 * t + 0.8 * math.sin(2 * t))))
    rows[0] = [q + Z * (0.022 * math.sin(3 * i * 0.24 + 0.5) + 0.012 * math.sin(i * 1.9)) for i, q in enumerate(rows[0])]
    K.shell(s, rows, 0.018, I["tail"], I["linen_in"], lambda p: Vector((p.x, p.y, 0)).normalized(), closed=True)
    return s


# ---------------------------------------------------------------------------------------------------------------
# coat (Kaftan)

COAT_Z = [-0.31, -0.12, 0.08, 0.27, 0.42, 0.62, 0.95, 1.26, 1.47, 1.625, 1.745, 1.835]
COAT_N = 31


def coat_open(z):
    """The opening: its middle angle (front = -pi/2, the wearer's left is +) and half width. It runs aslant from the
    neck to the left hip; laced above the belt, open below it."""
    mid = -PI / 2 + 0.30 + 0.36 * smooth(1.80, 0.42, z)
    half = 0.065 + 0.20 * smooth(1.45, 1.835, z) + 0.09 * smooth(0.36, -0.31, z)
    return mid, half


def coat_ring(z):
    if z < 0.35:
        a, b = T.skirt_dims(z)
        a = min(a, 0.768)  # close at the sides: the hands hang there
        cy, off = 0.0, 0.036 + 0.012 * smooth(0.0, -0.3, z)
    else:
        a, b, cy = T.torso_dims(z)
        off = T.JERK_OFF_HIP + (T.JERK_OFF - T.JERK_OFF_HIP) * smooth(0.48, 0.80, z)
    mid, half = coat_open(z)
    amp = 0.020 * smooth(0.25, -0.30, z)
    pts = K.ring(Vector((0, cy, z)), X, Y, a + off, b + off, EXP, COAT_N, t0=mid + half, t1=mid + 2 * PI - half,
                 mod=lambda t: 1 + 0.008 * math.sin(z * 7) + amp * math.sin(7 * t + 0.4))
    out = []
    for q in pts:
        # room behind the armholes, like the Tracker's jerkin (the arm swings back into it)
        e = T.JERK_BULGE[0] * smooth(0.66, 0.80, abs(q.x)) * smooth(0.0, 0.2, q.y) * math.exp(-((z - 1.22) / 0.14) ** 2)
        out.append(q + Vector((q.x, q.y, 0)).normalized() * e)
    if z == COAT_Z[0]:
        out = [q + Z * (0.016 * math.sin(i * 0.8 + 0.4)) for i, q in enumerate(out)]
    return out


def build_coat(I):
    s = Sub()
    rows = [coat_ring(z) for z in COAT_Z]
    _, us, vs, _ = K.shell(s, rows, 0.026, I["coat"], I["leather_in"], lambda p: Vector((p.x, p.y, 0)).normalized())
    # the coat's inside is never seen above the belt: drop those faces
    keep = [i for i, f in enumerate(s.faces)
            if not (s.isl[i] is I["leather_in"] and sum(s.co[v].z for v in f) / len(f) > 0.45)]
    for nm in ("faces", "uvs", "isl", "metal"):
        arr = getattr(s, nm)
        setattr(s, nm, [arr[i] for i in keep])
    p = I["coat"].params
    p["us"], p["vs"], p["zs"] = us, vs, COAT_Z
    lace = Sub()
    zs = [0.56 + 0.62 * k / 4 for k in range(5)]
    p["eyelets"] = zs
    left, right = [], []
    for z in zs:
        r = coat_ring(z)
        for lst, q, q2 in ((left, r[0], r[1]), (right, r[-1], r[-2])):
            d = (q2 - q).normalized()
            n = Vector((q.x, q.y, 0)).normalized()
            lst.append(q + d * 0.035 + n * 0.010)
    for k in range(4):
        for a, b in ((left[k], right[k + 1]), (right[k], left[k + 1])):
            n = Vector((a.x + b.x, a.y + b.y, 0)).normalized()
            K.tube(lace, [a, (a + b) / 2 + n * 0.012, b], 0.014, I["lace"], count=3, caps=False)
    n = Vector((left[0].x, left[0].y, 0)).normalized()
    knot = (left[0] + right[0]) / 2 + n * 0.02
    K.blob(lace, knot, (0.03, 0.022, 0.024), I["lace"], nu=6, nv=3)
    return s, lace


# ---------------------------------------------------------------------------------------------------------------
# boots

BOOT_TOP = -1.15


def build_boot(I, right=False):
    """Tall soft boots to just under the knee (a dip at the front, slouching folds), linen bands wound round the ankle
    and the calf over them, tied off with a thong on the outside."""
    _, _, foot, _ = T.build_boot_left(I, right=right)
    a = T.ANK
    # the sole's faces still have the upper's coordinates: lay them out flat in their own island
    I["sole"].lo, I["sole"].hi = [1e9, 1e9], [-1e9, -1e9]
    for fi, f in enumerate(foot.faces):
        if foot.isl[fi] is I["sole"]:
            foot.uvs[fi] = [(foot.co[v].x + foot.co[v].z, foot.co[v].y) for v in f]
            for q in foot.uvs[fi]:
                I["sole"].grow(q)
    # the arch a little lower than the body's own boot (its sole showed through there)
    foot.co = [Vector((q.x, q.y, min(q.z, max(G - 0.008, q.z - 0.035)))) if q.z < G + 0.10 and -0.32 < q.y - a.y < 0.22
               else q for q in foot.co]
    # and its sides a little wider low down: the body's sole stood out of the instep there
    foot.co = [Vector((a.x + 0.01 + (q.x - a.x - 0.01) * 1.07, q.y, q.z)) if q.z < G + 0.12 else q for q in foot.co]
    sc = Vector((a.x, a.y + 0.025, 0))
    up = Sub()
    prof = [(G + 0.20, 0.248, 0.265, 0.02), (a.z + 0.05, 0.276, 0.286, 0.025), (a.z + 0.16, 0.306, 0.314, 0.02),
            (a.z + 0.36, 0.308, 0.316, 0.012), (a.z + 0.52, 0.308, 0.314, 0.006), (a.z + 0.62, 0.332, 0.336, -0.004),
            (a.z + 0.72, 0.324, 0.330, -0.006), (BOOT_TOP, 0.346, 0.352, -0.008)]
    rows = []
    for j, (z, hx, hy, dy) in enumerate(prof):
        r = K.ring(Vector((sc.x, sc.y + dy, z)), X, Y, hx, hy, 2.1, 14,
                   mod=lambda t, z=z: 1 + 0.018 * math.sin(3 * t + z * 13))
        if j == len(prof) - 1:
            r = [q - Z * (0.10 * smooth(-0.10, -0.32, q.y - sc.y) + 0.012 * math.sin(i * 2.1)) for i, q in enumerate(r)]
        rows.append(r)
    K.shell(up, rows[-2:], 0.022, I["upper"], I["leather_in"], lambda p: Vector((p.x - sc.x, p.y - sc.y, 0)).normalized(),
            closed=True)
    I["upper"].gb = None
    up2 = Sub()
    _, us, vs = up2.grid(rows, I["upper"])
    # the top band's outer faces share the shaft's texture run
    dv = vs[-2]
    for fi, isl in enumerate(up.isl):
        if isl is I["upper"]:
            up.uvs[fi] = [(u, v + dv) for u, v in up.uvs[fi]]
    up2.faces = up2.faces[:-14]
    up2.uvs, up2.isl, up2.metal = up2.uvs[:-14], up2.isl[:-14], up2.metal[:-14]
    up2.extend(up)
    lo, hi = [1e9, 1e9], [-1e9, -1e9]
    for uv, isl in zip(up2.uvs, up2.isl):
        if isl is I["upper"]:
            for u, v in uv:
                lo, hi = [min(lo[0], u), min(lo[1], v)], [max(hi[0], u), max(hi[1], v)]
    I["upper"].lo, I["upper"].hi = lo, hi
    # the bands: one strip wound three times, each turn lying over the last
    bd = Sub()
    path, nrm = [], []
    nt = 30
    sg = -1.0 if right else 1.0
    zc = [q[0] for q in prof]
    for i in range(nt):
        f = i / (nt - 1)
        t = PI + sg * 2 * PI * 3.0 * f
        z = a.z + 0.115 + 0.395 * f
        r = float(np.interp(z, zc, [q[1] for q in prof])) + 0.026 + 0.010 * math.sin(i * 1.7)
        path.append(Vector((sc.x + r * math.cos(t), sc.y + float(np.interp(z, zc, [q[3] for q in prof])) + (r + 0.008) * math.sin(t), z)))
        nrm.append(Vector((math.cos(t), math.sin(t), 0.12)).normalized())
    K.ribbon(bd, path, nrm, 0.145, 0.022, I["band"], I["leather_in"], inner=False)
    zt = a.z + 0.47
    th = [Vector((sc.x + 0.345 * math.cos(2 * PI * i / 10), sc.y + 0.352 * math.sin(2 * PI * i / 10),
                  zt + 0.02 * math.sin(2 * PI * i / 10 + 1))) for i in range(10)]
    K.tube(bd, th, 0.014, I["lace"], count=3, closed_path=True, up=Z)
    kn = Vector((sc.x + 0.365, sc.y - 0.03, zt))
    K.blob(bd, kn, (0.026, 0.032, 0.026), I["lace"], nu=6, nv=3)
    for dz, dy in ((-0.13, 0.03), (-0.17, -0.03)):
        K.tube(bd, [kn, kn + Vector((0.014, dy * 0.5, dz * 0.5)), kn + Vector((0.006, dy, dz))], [0.011, 0.009, 0.007],
               I["lace"], count=3, caps=False)
    return up2, foot, bd


# ---------------------------------------------------------------------------------------------------------------
# belt


def build_belt(I):
    """A plain belt with an old brass buckle; a pouch right of it, a knife at the right hip, a small coil of line at the
    left hip."""
    s = Sub()
    path, nrm = [], []
    for i in range(26):
        p, n = T.belt_point(2 * PI * i / 26 + PI / 26)
        path.append(p)
        nrm.append(n)
    K.ribbon(s, path, nrm, 0.15, 0.022, I["belt"], I["leather_in"], closed_path=True, inner=False)
    fp, fn = T.belt_point(1.5 * PI)
    bc = fp + fn * 0.033
    T.buckle(s, bc, fn, Z, 0.15, 0.18, I, r=0.017)
    tail = [bc + Vector((-0.02, -0.012, 0.0)), bc + Vector((0.08, -0.018, 0.0)), bc + Vector((0.14, -0.016, -0.04)),
            bc + Vector((0.15, -0.02, -0.13)), bc + Vector((0.14, -0.026, -0.26))]
    K.ribbon(s, tail, [Vector((0, -1, 0))] * len(tail), 0.11, 0.018, I["belt"], I["leather_in"])
    T.pouch(s, T.t_of_dir(-0.36, -0.93), 0.21, 0.10, 0.22, I)
    T.knife(s, T.t_of_dir(-0.74, -0.67), I)
    # the coil: three small loops whipped at the top, hung from the belt by a tab
    p, n = T.belt_point(T.t_of_dir(0.66, -0.75))
    F = Vector((n.x, n.y, 0)).normalized()
    R = Z.cross(F).normalized()
    c = p + F * 0.075 - Z * 0.17
    for k, (rr, ph) in enumerate(((0.105, 0.0), (0.092, 1.1), (0.112, 2.3))):
        loop = []
        for q in range(9):
            a = 2 * PI * q / 9
            r = rr * (1 + 0.05 * math.sin(3 * a + ph))
            loop.append(c + F * (0.034 * k) + R * (r * 0.8 * math.cos(a) + 0.012 * (k - 1)) + Z * (r * 1.25 * math.sin(a)))
        K.tube(s, loop, 0.020, I["rope"], count=4, closed_path=True, up=F)
    K.ribbon(s, [p + F * 0.03 + Z * 0.05, p + F * 0.115 - Z * 0.02, p + F * 0.135 - Z * 0.09], [F, F, F], 0.06, 0.014,
             I["strap"], I["leather_in"])
    return s


# ---------------------------------------------------------------------------------------------------------------
# bracer (left), glove (right)


def build_bracer(I):
    """A plain hard bracer strapped with two belts (apart from the Tracker's long laced one with a brass plate)."""
    s = Sub()
    prof = [(0.24, 0.220), (0.36, 0.232), (0.50, 0.250), (0.62, 0.268)]
    rows = [K.ring(Vector((AX, 0, z)), X, Y, r + 0.004, r + 0.014, 2.3, 11, t0=-2.05, t1=2.05) for z, r in prof]
    rows[-1] = [q - Z * (0.07 * smooth(0.05, -0.2, q.y)) for q in rows[-1]]
    K.shell(s, rows, 0.028, I["bracer"], I["leather_in"], lambda p: Vector((p.x - AX, p.y, 0)).normalized())
    for z, r in ((0.305, 0.243), (0.49, 0.266)):
        path, nrm = [], []
        for i in range(10):
            t = -2.05 + 4.1 * i / 9
            x, y = K.se(t, r, r + 0.01, 2.3)
            path.append(Vector((AX + x, y, z)))
            nrm.append(Vector((x, y, 0)).normalized())
        K.ribbon(s, path, nrm, 0.048, 0.012, I["strap"], I["leather_in"], inner=False)
        x, y = K.se(-0.75, r + 0.014, r + 0.024, 2.3)
        n = Vector((x, y, 0)).normalized()
        T.buckle(s, Vector((AX + x, y, z)), n, Z, 0.06, 0.066, I, r=0.009)
    return s


def build_glove(I, body):
    """The archer's glove on the right hand: the body's own mitten a little larger, and a short flared cuff."""
    co, nr, polys = T.world_mesh(body.parts["RightHand"])
    s = Sub()
    s.verts([p + n * 0.016 for p, n in zip(co, nr)])
    c = Vector((-T.WR.x, -0.01, 0))
    for f in polys:
        if sum(co[v].z for v in f) / len(f) > 0.10:
            continue  # inside the cuff
        a = [math.atan2(co[v].y - c.y, co[v].x - c.x) for v in f]
        a = [q + 2 * PI if q < 0 and max(a) - min(a) > PI else q for q in a]
        s.face(f, [(q * 0.15, co[v].z) for q, v in zip(a, f)], I["glove"])
    I["glove"].gb = [I["glove"].lo[0], I["glove"].hi[0], I["glove"].lo[1], I["glove"].hi[1]]
    used = sorted({v for f in s.faces for v in f})
    m = {v: i for i, v in enumerate(used)}
    s.co = [s.co[v] for v in used]
    s.faces = [tuple(m[v] for v in f) for f in s.faces]
    cf = Sub()
    rows = [K.ring(Vector((-AX, 0, z)), X, Y, a, b, 2.2, 12, mod=lambda t, z=z: 1 + 0.015 * math.sin(3 * t + 9 * z))
            for z, a, b in ((0.015, 0.160, 0.208), (0.10, 0.190, 0.208), (0.20, 0.222, 0.230), (0.31, 0.250, 0.256))]
    # flatter towards the hip, where the hand hangs against the coat
    rows = [[Vector((-AX + (q.x + AX) * (0.90 if q.x > -AX else 1.0), q.y, q.z)) for q in row] for row in rows]
    K.shell(cf, rows, 0.020, I["gauntlet"], I["leather_in"], lambda p: Vector((p.x + AX, p.y, 0)).normalized(), closed=True)
    s.extend(cf)
    return s


# ---------------------------------------------------------------------------------------------------------------
# mantle (Peleryna)

PH0, PH1 = D2R(-111), D2R(242)  # from right of the chest's middle round the left, the back and the right shoulder


def dag(fr, e=0.72):
    """A dag's outline across one tooth: 0 in the notch, 1 at the tip, convex sides (e = 1: straight)."""
    return max(0.0, 1.0 - abs(2 * fr - 1)) ** e


# the broad folds: (u at the shoulder, u at the hem, half width, depth), u along the mantle from its right front edge.
# They start on the two shoulders and fan out over the back and the chest.
FOLDS = ((0.255, 0.155, 0.026, 0.8), (0.375, 0.430, 0.026, 1.0), (0.455, 0.555, 0.030, 0.85), (0.745, 0.680, 0.028, 1.0),
         (0.885, 0.930, 0.022, 0.7))


def mantle_fold(u, f):
    """0 on the cloth's face, 1 at the bottom of a fold; f = 0 at the neck, 1 at the hem. Works on arrays too."""
    np_f = np.clip((np.asarray(f) - 0.10) / 0.35, 0, 1)
    out = 0.0
    for a, b, w, d in FOLDS:
        c = a + (b - a) * np.asarray(f) ** 0.9
        out = np.maximum(out, d * np.exp(-((np.asarray(u) - c) / (w * (0.7 + 0.5 * np.asarray(f)))) ** 2))
    return out * np_f


def mantle_hem(ph, cfg, upper):
    """The notches' height by the angle; the dags hang below it."""
    c, sn = math.cos(ph), math.sin(ph)
    z = 1.10 + 0.10 * smooth(0.1, -0.9, sn) * (1 - abs(c)) + 0.02 * smooth(0.3, 1.0, sn)
    z -= cfg["asym"] * smooth(-0.3, 0.9, c) - 0.5 * cfg["asym"] * smooth(0.3, 0.9, -c)
    z += 0.09 * smooth(0.25, 0.6, abs(c)) * smooth(0.1, -0.35, sn)  # shorter where the forearms come up in a run
    if cfg.get("dags"):
        z += 0.05  # higher notches: more of the brown coat between the dags
    if upper:
        z += 0.29 - 0.03 * abs(c)
    return z


def build_mantle(I, hull, cfg, upper=False):
    rng = np.random.default_rng(cfg["seed"] + (50 if upper else 0))
    teeth, per = cfg["teeth"], 2 if upper else 6 if cfg.get("dags") else 4
    ncol = teeth * per + 1
    nrow = 6 if not upper else 4
    # uneven teeth: own width and depth, one torn short
    w = rng.uniform(0.86, 1.14, teeth)
    if cfg.get("dags"):
        w = np.array([q[0] for q in cfg["dags"]])
    edge = np.concatenate([[0.0], np.cumsum(w) / w.sum()])
    depth = rng.uniform(0.155, 0.205, teeth) * (0.62 if upper else cfg["depth"])
    if cfg.get("dags"):
        depth = np.array([q[1] for q in cfg["dags"]])
    elif not upper:
        depth[teeth // 2 + 2] *= 0.55
    us = [edge[k // per] + (edge[min(teeth, k // per + 1)] - edge[k // per]) * (k % per) / per for k in range(ncol)]
    dz = [depth[min(teeth - 1, k // per)] * dag((k % per) / per, 0.86 if cfg.get("dags") else 0.72) for k in range(ncol)]
    s = Sub()
    rows, prev = [], None
    for j in range(nrow):
        f = j / (nrow - 1)
        phs, zs, rs = [], [], []
        for u in us:
            ph = PH0 + 0.03 * f + (PH1 - PH0 - 0.06 * f) * u
            zt = T.neck_line(hull, ph)[1] - 0.02
            z = zt + (mantle_hem(ph, cfg, upper) - zt) * f
            phs.append(ph)
            zs.append(z)
            rs.append(T.hull_r(hull, ph, z) + (0.045 + 0.02 * abs(math.cos(ph)) if not upper else 0.034))
        rs = [max(rs[k] - 0.55 * abs(phs[i] - phs[k]) for k in range(ncol)) for i in range(ncol)]
        row, base = [], []
        for i, u in enumerate(us):
            ph, z, r = phs[i], zs[i], rs[i]
            if prev is not None:
                r = max(r, prev[i][0] - 0.25 * (prev[i][1] - z))
            base.append((r, z))
            fold = 1.0 - 1.35 * float(mantle_fold(u, f))
            flare = (0.09 + 0.05 * abs(math.cos(ph))) * f ** 1.3 if not upper else 0.05 * f
            ro = r + flare + 0.055 * fold * f * (0.5 if upper else 1.0)
            if j == 0:
                ro = max(T.neck_line(hull, ph)[0], rs[i])
            # the dags start one row above the hem, so the trim keeps its width round them
            zz = z - dz[i] * (1.0 if j == nrow - 1 else 0.55 if j == nrow - 2 else 0.12 if j == nrow - 3 else 0.0)
            ro += dz[i] * 0.12 * (j == nrow - 1)
            row.append(Vector((math.cos(ph) * ro, math.sin(ph) * ro, zz)))
        prev = base
        rows.append(row)
    rows.reverse()
    isl = I["cape2" if upper else "cape"]
    _, gu, gv, _ = K.shell(s, rows, 0.022, isl, I["cape_in"], lambda p: Vector((p.x, p.y, 0.2)).normalized(),
                           inner=not upper)
    # the lining high up is never seen, and it came through the cloth where a swung arm pleats it
    keep = [i for i, f in enumerate(s.faces)
            if not (s.isl[i] is I["cape_in"] and sum(s.co[v].z for v in f) / len(f) > 1.16)]
    for nm in ("faces", "uvs", "isl", "metal"):
        setattr(s, nm, [getattr(s, nm)[i] for i in keep])
    isl.params["us"], isl.params["vs"], isl.params["teeth"] = gu, gv, [gu[k * per] for k in range(teeth + 1)]
    isl.params["uu"], isl.params["fold_fn"] = us, mantle_fold
    MEAS["peleryna_gorna" if upper else "peleryna"] = {
        "zeby": teeth, "dol_z": round(min(q.z for q in rows[0]), 3), "szer_x": [round(min(q.x for q in rows[0]), 3),
                                                                               round(max(q.x for q in rows[0]), 3)]}
    rows.reverse()
    return s, rows


def build_collar_fold(I, cbvh):
    """The mantle's turned-down collar: its outer edge lies on the mantle's shoulders, it rises to the neck and turns
    in under itself (so nothing dark shows between the mantle, the collar and the coat). Open where the mantle opens."""
    s = Sub()
    n = 25
    outer, mid, top, inner = [], [], [], []
    for i in range(n):
        ph = PH0 + 0.02 + (PH1 - PH0 - 0.04) * i / (n - 1)
        d = Vector((math.cos(ph), math.sin(ph), 0))
        front = smooth(0.2, -0.9, math.sin(ph))
        tip = 0.09 * abs(2 * i / (n - 1) - 1) ** 9  # the two front points hang lower
        z = 1.70 - 0.12 * front - tip + 0.008 * math.sin(i * 1.3)
        loc = T.ray_out(cbvh, Vector((0, 0, z - 0.02)), d)[0]
        e = Vector((*K.se(ph, 0.425, 0.375, 2.1), 0)) + Vector((0, 0.01, 0))
        out = Vector((loc.x, loc.y, z)) + d * 0.030 if loc else e + d * 0.20 + Z * z
        outer.append(out)
        top.append(e + Z * (1.865 - 0.05 * front))
        mid.append((out + top[-1]) / 2 + d * 0.030 + Z * 0.035)
        inner.append(e - d * 0.045 + Z * (1.76 - 0.05 * front))
    K.shell(s, [outer, mid, top, inner], 0.022, I["fold"], I["cape_in"], lambda p: Vector((p.x, p.y, 0.3)).normalized())
    return s


def build_brooch(I, rows, cbvh):
    """A round old-brass brooch holding the mantle's edges below the right collarbone, a feather tucked under it."""
    s = Sub()
    r = rows[2]
    c = (r[0] + r[-1]) / 2
    n = Vector((c.x, c.y, 0.45 * math.hypot(c.x, c.y))).normalized()
    loc, _ = T.ray_out(cbvh, Vector((0, 0, c.z)), Vector((c.x, c.y, 0)))
    c = max((c, loc or c), key=lambda q: Vector((q.x, q.y)).length) + n * 0.05
    K.disc(s, c, n, Z, 0.088, 0.024, I["brooch"], I["brass"], count=12, rows=2, metal=True, dome=0.022)
    for e, q in ((1, r[0]), (-1, r[-1])):
        K.tube(s, [c - n * 0.02, (c + q) / 2 + n * 0.012, q + n * 0.03], 0.020, I["cord"], count=4, caps=False)
    d = Vector((-0.78, -0.12, 0.52)).normalized()
    T.plume_card(s, c - n * 0.028 - d * 0.10, d, n, 0.54, 0.13, I)
    T.plume_card(s, c - n * 0.020 - d * 0.06, (d + Vector((0.0, 0, -0.42))).normalized(), n, 0.34, 0.09, I)
    MEAS["zapinka"] = [round(q, 3) for q in c]
    return s


def build_call(I, bvh):
    """The bird call: a little turned wooden whistle on a cord round the neck, lying on the mantle's chest."""
    s = Sub()
    pts = []
    for x, z, off in ((-0.14, 1.66, -0.05), (-0.09, 1.56, 0.016), (0.05, 1.42, 0.016), (0.18, 1.55, 0.016),
                      (0.23, 1.66, -0.05)):  # the ends go in under the collar
        loc, n = T.ray_out(bvh, Vector((x, 0, z)), Vector((0, -1, 0.0)))
        pts.append(loc + n * off)
    K.tube(s, pts, 0.011, I["cord"], count=3, caps=False)
    loc, n = T.ray_out(bvh, Vector((0.055, 0, 1.33)), Vector((0, -1, 0.0)))
    top = pts[2] + n * 0.02
    d = (loc + n * 0.035 - top).normalized()
    path = [top + d * q for q in (0.0, 0.035, 0.05, 0.12, 0.16)]
    K.tube(s, path, [0.020, 0.026, 0.034, 0.038, 0.030], I["antler"], count=7, up=n)
    return s


# ---------------------------------------------------------------------------------------------------------------
# quiver (Kolczan)


def build_quiver(I, bvh, cfg, rng):
    """A short low quiver across the small of the back: the foot at the left hip, the mouth past the right one, a
    turned-out dagged mouth, a canvas cover (pale against the coat), nine arrows whose fletchings stand out past the right arm."""
    t = cfg["tilt"]
    T.QUIVER_B, T.QUIVER_T = Vector((0.50, 0, 0.50 - t)), Vector((-0.62, 0, 0.50 + t))
    T.QUIVER_RA, T.QUIVER_RB = 0.130, 0.195
    # level with the back, the mouth a little further off it (the right arm swings back in front of the arrows)
    yb = max(T.back_y(bvh, x, 0.55 + dz) for x in (-0.4, -0.2, 0, 0.2, 0.4) for dz in (-0.2, 0.0, 0.2))
    B, M = T.QUIVER_B + Y * (yb + 0.145), T.QUIVER_T + Y * (yb + 0.36)
    s = Sub()
    ax = (M - B).normalized()
    L = (M - B).length
    prof = [(0.0, 0.80), (0.05, 0.92), (0.30, 1.0), (0.65, 1.04), (1.0, 1.12)]
    path = [B + ax * (L * f) for f, _ in prof]
    K.tube(s, path, [(T.QUIVER_RA * k, T.QUIVER_RB * k) for _, k in prof], I["quiver"], count=12, up=Y, n_exp=2.3,
                   caps=False)
    _, N_, B_ = K.frames(path, Y)
    N, W = N_[0], B_[0]
    if W.z < 0:
        W = -W
    K.blob(s, B - ax * 0.015, (T.QUIVER_RA * 0.86, T.QUIVER_RB * 0.86, 0.06), I["strap"], axes=(N, W, ax), nu=12, nv=3)
    # the mouth: the leather turned out in points
    lip = []
    for j, (da, k) in enumerate(((-0.02, 1.20), (0.035, 1.26))):
        lip.append([M + ax * da + N * (T.QUIVER_RA * k * math.cos(2 * PI * i / 16)) +
                    W * (T.QUIVER_RB * k * math.sin(2 * PI * i / 16)) for i in range(16)])
    down = [M - ax * (0.17 if i % 2 else 0.085) + N * (T.QUIVER_RA * 1.24 * math.cos(2 * PI * i / 16)) +
            W * (T.QUIVER_RB * 1.24 * math.sin(2 * PI * i / 16)) for i in range(16)]
    K.shell(s, [down] + lip, 0.016, I["qmouth"], I["leather_in"], lambda p: (p - M - ax * (p - M).dot(ax)).normalized(),
            closed=True)
    dark = M - ax * 0.06
    s.cap(s.verts(K.ring(dark, N, W, T.QUIVER_RA * 1.08, T.QUIVER_RB * 1.08, 2.3, 10)), [0.02 * i for i in range(11)], 0.0,
          dark - ax * 0.02, I["leather_in"])
    # a brass band near the foot, two straps round the quiver that hang from the belt
    for f, wd, th, isl, metal in ((0.10, 0.050, 0.010, "brass", True), (0.30, 0.060, 0.014, "strap", False),
                                  (0.70, 0.060, 0.014, "strap", False)):
        k = float(np.interp(f, [q[0] for q in prof], [q[1] for q in prof]))
        pts, nrm = [], []
        for i in range(12):
            a = 2 * PI * i / 12
            nrm.append((N * math.cos(a) + W * math.sin(a)).normalized())
            x, y = K.se(a, T.QUIVER_RA * k + 0.013, T.QUIVER_RB * k + 0.013, 2.3)
            pts.append(B + ax * (L * f) + N * x + W * y)
        K.ribbon(s, pts, nrm, wd, th, I[isl], I["leather_in"], closed_path=True, metal=metal, inner=False)
        if not metal:
            T.buckle(s, pts[0] + nrm[0] * 0.012, nrm[0], W, 0.085, 0.085, I, r=0.011)
    # arrows: a straight shaft, three straight vanes along its radius 120 degrees apart (two hen vanes, one cock vane), a
    # nock behind them; a tight fan, so the vanes make one pale bunch
    fan = Vector((0.0, 0.21, 0.02))
    far, count, green = 0.0, 9, 0
    for k in range(count):
        a = 2 * PI * (k * 0.618 % 1.0)
        rr = 0.80 * math.sqrt((k + 0.5) / count)
        u, v = rr * math.cos(a), rr * math.sin(a)
        q0 = M + N * (u * T.QUIVER_RA) + W * (v * T.QUIVER_RB) - ax * 0.08
        d = (ax + N * (u * 0.107) + W * (v * 0.307) + fan).normalized()
        ln = 0.98 + 0.24 * rng.random()
        p1 = q0 + d * ln
        far = min(far, p1.x)
        K.tube(s, [q0, p1 - d * 0.045], 0.016, I["shaft_w"], count=4, caps=False)
        K.tube(s, [p1 - d * 0.050, p1], 0.021, I["lace"], count=4)
        fl, fw = 0.36 + 0.03 * rng.random(), 0.070 + 0.008 * rng.random()
        rot0 = rng.random() * 2 * PI
        for e in range(3):
            ang = rot0 + e * 2 * PI / 3
            side = N * math.cos(ang) + W * math.sin(ang)
            side = (side - d * side.dot(d)).normalized()
            qa, qb = p1 - d * (fl + 0.06), p1 - d * 0.06
            vane = [qa, qb, qb - d * 0.012 + side * (fw * 0.92), qb - d * (fl * 0.42) + side * fw,
                    qb - d * (fl * 0.80) + side * (fw * 0.52)]
            nv = d.cross(side).normalized()
            cock = e == 0 and k != 4
            green += cock
            nm = "fletch" if cock else "fletch2"
            i = s.verts([q + nv * 0.002 for q in vane] + [q - nv * 0.002 for q in vane])
            uv = [(0.0, 0.0), (0.0, 0.26), (0.069, 0.25), (0.075, 0.151), (0.039, 0.052)]
            s.face(i[:5], uv, I[nm])
            s.face(i[:4:-1], list(reversed(uv)), I[nm])
    MEAS["lotki"] = {"kremowe": 3 * count - green, "zielone": green, "szerokosc": 0.074, "bylo_v2": 0.125}
    MEAS["kolczan"] = {"dlugosc": round(L, 3), "strzaly": count, "stopa": [round(q, 3) for q in B],
                       "wylot": [round(q, 3) for q in M], "lotki_najdalej_x": round(far, 3),
                       "gora_z": round(max(q.z for q in s.co), 3)}
    return s


# ---------------------------------------------------------------------------------------------------------------


def build_outfit(cfg, body):
    K.reset_islands()
    MEAS.clear()
    I = islands(cfg)
    rng = np.random.default_rng(cfg["seed"])
    P = {}
    shirt = build_shirt_body(I)

    p = P["Koszula"] = Piece("Koszula")
    p.add(shirt, T.torso_w)
    p.add(T.build_collar(I), rigid("UpperTorso"))
    tail = build_shirt_tail(I)
    p.add(tail, coat_w)
    sl = build_sleeve(I)
    T.both(p, sl, T.sleeve_w3("Left"))
    p.add(T.build_cuff_left(I), rigid("LeftLowerArm"))  # the right wrist is in the glove

    p = P["Spodnie"] = Piece("Spodnie")
    seat, leg = T.build_trousers(I, knee=True)
    p.add(seat, rigid("LowerTorso"))
    T.both(p, leg, T.leg_w3("Left"))

    p = P["Kaftan"] = Piece("Kaftan")
    coat, lace = build_coat(I)
    p.add(coat, coat_w)
    p.add(lace, T.torso_w)

    p = P["Buty"] = Piece("Buty")
    for right in (False, True):
        up, foot, bd = build_boot(I, right)
        bw, fw, lw = T.boot_w("Left"), rigid("LeftFoot"), rigid("LeftLowerLeg")
        if right:
            up, foot, bd = (q.mirrored() for q in (up, foot, bd))
            bw, fw, lw = T.mirror_w(bw), T.mirror_w(fw), T.mirror_w(lw)
        p.add(up, bw)
        p.add(foot, fw)
        p.add(bd, lw)

    belt = build_belt(I)
    P["Pas"] = Piece("Pas")
    P["Pas"].add(belt, belt_w)

    p = P["Karwasze"] = Piece("Karwasze")
    p.add(build_bracer(I), rigid("LeftLowerArm"))
    gl = build_glove(I, body)
    p.add(gl, lambda q: {"RightHand": 1.0} if q.z < 0.015 else {"RightLowerArm": 1.0})

    p = P["Peleryna"] = Piece("Peleryna")
    under = [coat, lace, shirt, sl, sl.mirrored(own=False)]
    cape, rows = build_mantle(I, T.bvh_of(*under), cfg)
    p.add(cape, T.cape_w)
    parts = [cape]
    if cfg["tiers"] == 2:
        cape2, rows = build_mantle(I, T.bvh_of(cape, *under), cfg, upper=True)
        p.add(cape2, T.cape_w)
        parts.append(cape2)
    if cfg["hood"]:
        roll, _ = T.build_roll(I, T.bvh_of(*under))
        hood = Sub()
        T.build_hood(I, T.bvh_of(cape), hood)
        extra = [roll, hood]
    else:
        extra = [build_collar_fold(I, T.bvh_of(*parts))]
    for q in extra:
        p.add(q, rigid("UpperTorso"))
    parts += extra
    p.add(build_brooch(I, rows, T.bvh_of(*parts)), rigid("UpperTorso"))
    p.add(build_call(I, T.bvh_of(*parts, *under)), rigid("UpperTorso"))

    p = P["Kolczan"] = Piece("Kolczan")
    p.add(build_quiver(I, T.bvh_of(coat, belt), cfg, rng), rigid("LowerTorso"))
    return P, I


def make(variant, templates, out, bake=True):
    """tropiciel.make for this outfit: build, settle, pack, paint, bake AO, materials."""
    from PIL import Image

    T.lclib.clear()
    body = T.cialo_b.build(templates)
    T.skin_body(body)
    P, _ = build_outfit(VARIANTS[variant], body)
    T.settle(P, body)
    dens = K.pack(list(K.ISL.values()))
    placeholder = [bpy.data.materials.new("tmp0"), bpy.data.materials.new("tmp1")]
    objs = {name: K.to_object(pc, body.arm, placeholder) for name, pc in P.items()}
    tris = {name: sum(len(p.vertices) - 2 for p in ob.data.polygons) for name, ob in objs.items()}
    fill = 100.0 * sum(i.rect[2] * i.rect[3] for i in K.ISL.values() if i.rect) / K.ATLAS ** 2
    print("%s: triangles %d %s; atlas %.1f px/stud, %.1f %% full" % (variant, sum(tris.values()), tris, dens, fill))
    MEAS["gestosc_px_na_stud"] = round(dens, 1)
    if not bake:
        return body, objs, tris, P, None
    col, nrm, met, rough = T.paint(K.ISL.values())
    ao = T.bake_split_ao(objs, P, body)

    def block(name, fn):
        isl = K.ISL.get(name)
        if isl is not None and isl.rect:
            x0, y0, w, h = isl.rect
            ao[y0:y0 + h, x0:x0 + w] = fn(ao[y0:y0 + h, x0:x0 + w], isl)

    for isl in K.ISL.values():
        if isl.shared:
            block(isl.name, lambda a, _: np.ones_like(a))
    block("cape_in", lambda a, _: 0.45 + 0.55 * a)
    # no round dark spots at the armholes; deeper contact shadow on the mantle
    block("coat", lambda a, i: np.maximum(a, np.percentile(a, 70, axis=0 if i.rot else 1, keepdims=True)))
    for nm in ("cape", "cape2", "fold", "hood"):
        block(nm, lambda a, _: np.clip(a, 0, 1) ** 1.6)
    a = np.clip(ao, 0, 1) ** 0.9
    col = col * (a[..., None] + (1 - a[..., None]) * np.array([0.26, 0.24, 0.20]))
    paths = {k: os.path.join(out, "%s_%s.png" % (variant, n)) for k, n in
             (("color", "atlas"), ("normal", "atlas_normal"), ("metal", "metal"), ("rough", "rough"))}

    def save(arr, path, size=None):
        im = Image.fromarray((np.flipud(np.clip(arr, 0, 1)) * 255).astype(np.uint8))
        (im.resize((size, size), Image.BILINEAR) if size else im).save(path)

    save(col, paths["color"])
    save(nrm * 0.5 + 0.5, paths["normal"])
    save(met, paths["metal"], 512)
    save(rough, paths["rough"], 512)
    mats = K.outfit_materials(paths["color"], paths["normal"], "BL_" + variant)
    for ob in objs.values():
        ob.data.materials.clear()
        for m in mats:
            ob.data.materials.append(m)
    return body, objs, tris, P, paths


def retitle(path, text):
    """tropiciel's render helpers write its own name in the 30 px title bar."""
    from PIL import Image, ImageDraw

    im = Image.open(path).convert("RGB")
    dr = ImageDraw.Draw(im)
    dr.rectangle((0, 0, im.width, 29), fill=(34, 38, 48))
    dr.text((10, 9), text, fill=(230, 226, 214))
    im.save(path)


def beside_render(body, objs, out, variant, old, other, samples):
    """This outfit between today's class outfit (a finished picture) and another outfit's GLB, front and back; and the
    two new ones from the game camera at 1:1 and 3x."""
    from PIL import Image, ImageDraw

    glb, atlas, normal = other.split(",")
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=glb)
    new = [o for o in bpy.data.objects if o not in before]
    mats = K.outfit_materials(atlas, normal, "other")
    for o in new:
        if o.type == "MESH":
            o.data.materials.clear()
            for m in mats:
                o.data.materials.append(m)
    skin = [o for o in body.parts.values()]
    copies = []
    for o in skin:
        c = o.copy()
        c.data = o.data
        for m in list(c.modifiers):
            c.modifiers.remove(m)
        c.parent = None
        c.matrix_world = o.matrix_world.copy()
        bpy.context.scene.collection.objects.link(c)
        copies.append(c)

    def shift(dx):
        for o in new:
            if o.parent is None:
                o.location.x += dx
        for o in copies:
            o.location.x += dx

    T.set_pose(body, "rest")
    tiles = []
    cam, key, warm = K.look_scene((760, 640), samples)
    cam.data.type, cam.data.ortho_scale = "ORTHO", 7.6
    names = ("Gajowy (nowy)", "Tropiciel (sklep)")
    for yaw, dx in ((0.0, 3.3), (180.0, -3.3)):
        shift(dx)
        cen = Vector((dx / 2, 0, 0.45))
        y = math.radians(yaw)
        d = Vector((math.sin(y), -math.cos(y), 0.18)).normalized()
        K.aim(cam, cen, cen + d * 12)
        K.place_lights(key, warm, d, cen)
        t = K.shoot(os.path.join(out, "_t.png"))
        for i, nm in enumerate(names):
            ImageDraw.Draw(t).text((120 + 380 * i, 8), nm, fill=(20, 22, 26))
        tiles.append(t)
        shift(-dx)
    im0 = Image.open(old).convert("RGB")
    if im0.width == 1200:  # a four-view sheet: its front and back at rest, one over the other
        sheet, im0 = im0, Image.new("RGB", (300, 880))
        for i, x0 in enumerate((0, 900)):
            im0.paste(sheet.crop((x0, 0, x0 + 300, 440)), (0, 440 * i))
    im0 = im0.resize((int(im0.width * 640 / im0.height), 640))
    ImageDraw.Draw(im0).text((8, 8), "dzisiejszy stroj klasy", fill=(230, 226, 214))
    W = max(im0.width + sum(t.width for t in tiles), 960 + 600 + 600)
    im = Image.new("RGB", (W, 670 + 600), (34, 38, 48))
    x = 0
    for t in [im0] + tiles:
        im.paste(t, (x, 30))
        x += t.width
    # the game camera
    cam, key, warm = K.look_scene((960, 600), samples)
    cam.data.type, cam.data.sensor_fit, cam.data.angle = "PERSP", "VERTICAL", math.radians(70)
    gr = T.ground_plane()
    shift(-3.0)
    cen = Vector((-1.5, 0, 0.3))
    y, el = math.radians(172), math.radians(35)
    d = Vector((math.sin(y) * math.cos(el), -math.cos(y) * math.cos(el), math.sin(el)))
    K.aim(cam, cen, cen + d * 35)
    K.place_lights(key, warm, d, cen)
    t = K.shoot(os.path.join(out, "_t.png"))
    im.paste(t, (0, 670))
    im.paste(t.crop((380, 200, 580, 400)).resize((600, 600), Image.NEAREST), (960, 670))
    g = t.crop((380, 200, 580, 400)).resize((600, 600), Image.NEAREST).convert("L").convert("RGB")
    im.paste(g, (1560, 670))
    ImageDraw.Draw(im).text((10, 9), "Gajowy %s obok dzisiejszego stroju klasy i Tropiciela; nizej kamera gracza 35 studow "
                            "(1:1, 3x, 3x w szarosci)" % variant, fill=(230, 226, 214))
    p = os.path.join(out, "%s_obok.png" % variant)
    im.save(p)
    bpy.data.objects.remove(gr, do_unlink=True)
    for o in new + copies:
        bpy.data.objects.remove(o, do_unlink=True)
    return p


def views(body, out, path, title, tiles, size, scale, samples):
    """A row of orthographic pictures: tiles = (label, yaw, height of the view, centre, before())."""
    from PIL import Image

    cam, key, warm = K.look_scene(size, samples)
    cam.data.type, cam.data.ortho_scale = "ORTHO", scale
    im = Image.new("RGB", (size[0] * len(tiles), size[1]))
    for i, (text, yaw, up, cen, before) in enumerate(tiles):
        if before:
            before()
        y = math.radians(yaw)
        d = Vector((math.sin(y), -math.cos(y), up)).normalized()
        K.aim(cam, cen, cen + d * 12)
        K.place_lights(key, warm, d, cen)
        im.paste(T.label(K.shoot(os.path.join(out, "_t.png")), text), (size[0] * i, 0))
    T.titled(im, title).save(path)
    return path


def run2_render(body, out, variant, samples):
    """The half of the stride with the right arm swung back: is the hand clear of the arrows?"""
    T.set_pose(body, "run2")
    c, near = Vector((-0.1, 0.1, 0.45)), Vector((-0.75, 0.55, 0.75))
    views(body, out, os.path.join(out, "%s_run2.png" % variant),
          "Gajowy %s - bieg, prawa reka z tylu: czy dlon omija strzaly" % variant,
          [("run2 tyl", 180, 0.18, c, None), ("run2 prawy bok", -90, 0.18, c, None),
           ("run2 tyl, zblizenie", 180, 0.18, near, lambda: setattr(bpy.context.scene.camera.data, "ortho_scale", 2.6)),
           ("run2 prawy bok, zblizenie", -90, 0.18, near, None), ("run2 z gory", -170, 3.0, near, None)],
          (420, 560), 6.6, samples)
    T.set_pose(body, "rest")


def box(size, loc, rot, color, parent=None):
    """A plain coloured block (rot: a 3x3 matrix)."""
    me = bpy.data.meshes.new("box")
    a, b, c = (q / 2 for q in size)
    me.from_pydata([(x, y, z) for x in (-a, a) for y in (-b, b) for z in (-c, c)], [],
                   [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
    ob = bpy.data.objects.new("box", me)
    m = bpy.data.materials.new("box")
    m.use_nodes = True
    h = [int(color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*(q ** 2.2 for q in h), 1)
    m.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.8
    me.materials.append(m)
    bv = ob.modifiers.new("b", "BEVEL")
    bv.width, bv.segments = min(size) * 0.25, 2
    ob.matrix_world = K.Matrix.Translation(loc) @ rot.to_4x4()
    bpy.context.scene.collection.objects.link(ob)
    return ob


# the class's weapons as plain blocks: Data/WeaponLooks.luau (bow, crossbow), game axes -> x, y (up), z (back)
WEAPONS = {
    "luk": [((0.16, 1.7, 0.22), (0, 1.15, 0.12), 12, "#7A5A38"), ((0.16, 1.7, 0.22), (0, -1.15, 0.12), -12, "#7A5A38"),
            ((0.22, 0.7, 0.26), (0, 0, 0), 0, "#4A3222"), ((0.04, 3.9, 0.04), (0, 0, 0.4), 0, "#D8CBA6")],
    "kusza": [((0.3, 0.3, 2.2), (0, 0, -0.6), 0, "#4A3222"), ((2.2, 0.18, 0.22), (0, 0, -1.55), 0, "#7A5A38"),
              ((2.0, 0.04, 0.04), (0, 0, -1.25), 0, "#D8CBA6")],
}


def back_render(body, objs, out, variant, samples):
    """Room on the back: long hair to the shoulder blades, and a bow or a crossbow slung over it (true sizes)."""
    import mathutils

    R = mathutils.Matrix.Rotation
    one = mathutils.Matrix.Identity(3)
    hair = [box((1.34, 0.42, 1.90), Vector((0, 0.52, 1.95)), one, "#5A3A22"),
            box((1.34, 1.30, 0.42), Vector((0, 0.06, 3.02)), one, "#5A3A22"),
            box((0.20, 0.72, 1.35), Vector((0.62, 0.22, 2.42)), one, "#5A3A22"),
            box((0.20, 0.72, 1.35), Vector((-0.62, 0.22, 2.42)), one, "#5A3A22")]
    MEAS["wlosy"] = {"dol_z": 1.0, "tyl_y": 0.73}
    sets = {}
    for name, tilt, c, flat in (("luk", 38.0, Vector((-0.02, 0.98, 1.42)), 90.0), ("kusza", 24.0, Vector((0.05, 1.12, 1.40)), 0.0)):
        sets[name] = []
        for size, pos, deg, color in WEAPONS[name]:
            if name == "luk":  # the bow lies flat on the back: its depth (game z) along x, its length along z
                m = R(math.radians(-tilt), 3, "Y")
                base = R(math.radians(deg), 3, "Y")
                sz, ps = (size[2], size[0], size[1]), Vector((pos[2], pos[0], pos[1]))
            else:  # the crossbow head up: its length (game -z) along z, the bow's arms across the back
                m = R(math.radians(-tilt), 3, "Y")
                base = one
                sz, ps = (size[0], size[1], size[2]), Vector((pos[0], pos[1], -pos[2] - 0.6))
            sets[name].append(box(sz, c + m @ ps, m @ base, color))
    kv = T.world_mesh(objs["Kolczan"])
    qt = T.BVHTree.FromPolygons(kv[0], kv[2])
    MEAS["bron_na_plecach"] = {}
    bpy.context.view_layer.update()
    for name, obs in list(sets.items()) + [("wlosy_bryla", hair)]:
        hit = 0
        for o in obs:
            m = T.world_mesh(o)
            hit += len(T.BVHTree.FromPolygons(m[0], m[2]).overlap(qt))
        MEAS["bron_na_plecach"][name + "_przeciecia_z_kolczanem"] = hit
    print("back", MEAS["bron_na_plecach"])

    def show(name):
        def f():
            for k, obs in sets.items():
                for o in obs:
                    o.hide_render = k != name
        return f

    c = Vector((0, 0.2, 0.55))
    views(body, out, os.path.join(out, "%s_wlosy_bron.png" % variant),
          "Gajowy %s - dlugie wlosy i bron na plecach (proste bryly, wymiary z WeaponLooks)" % variant,
          [("dlugie wlosy, tyl", 180, 0.18, c, show("")), ("dlugie wlosy, prawy bok", -90, 0.18, c, None),
           ("wlosy i luk, tyl", 180, 0.18, c, show("luk")), ("wlosy i luk, bok", -90, 0.18, c, None),
           ("wlosy i kusza, tyl", 180, 0.18, c, show("kusza")), ("wlosy i kusza, bok", -90, 0.18, c, None)],
          (360, 480), 6.6, samples)
    for o in hair + [q for obs in sets.values() for q in obs]:
        bpy.data.objects.remove(o, do_unlink=True)


def swing_check(body, objs):
    """The right arm swung further back than any stride (upper arm 45-75 deg): the nearest gap to the quiver's load."""
    out = {}
    q = T.world_mesh(objs["Kolczan"])
    qt = T.BVHTree.FromPolygons(q[0], q[2])
    for deg in (45, 60, 75):
        T.set_pose(body, "run2")
        arm = body.arm
        b = arm.data.bones["RightUpperArm"]
        ax = (b.matrix_local.to_3x3().inverted() @ X).normalized()
        arm.pose.bones["RightUpperArm"].matrix_basis = K.Matrix.Rotation(math.radians(deg), 4, ax)
        bpy.context.view_layer.update()
        q = T.world_mesh(objs["Kolczan"])
        qt = T.BVHTree.FromPolygons(q[0], q[2])
        gap, hit = 9.0, 0
        for ob in (objs["Karwasze"], body.parts["RightHand"], body.parts["RightLowerArm"]):
            m = T.world_mesh(ob)
            hit += len(T.BVHTree.FromPolygons(m[0], m[2]).overlap(qt))
            gap = min(gap, min(qt.find_nearest(p)[3] for p in m[0] if p.x < 0))
        out[str(deg)] = {"odstep": round(gap, 3), "przeciecia": hit}
    T.set_pose(body, "rest")
    print("swing", out)
    return out


ACCESSORIES = [
    "niski kolczan w poprzek ledzwi, plocienny pokrowiec miedzy skorzanymi koncami (stopa przy lewym biodrze, wylot za prawym): wywiniety zabkowany brzeg, 2 paski z "
    "klamrami, mosiezna obrecz",
    "9 strzal po 3 proste piora (19 kremowych, 8 zielonych), wystaja za prawe ramie",
    "mosiezna okragla zapinka z 2 piorkami pod prawym obojczykiem", "wabik na ptaki na sznurku na piersi",
    "pas z mosiezna klamra i dlugim jezykiem", "sakwa z klapka i kolkiem", "noz w pochwie przy prawym biodrze",
    "maly zwoj linki przy lewym biodrze", "karwasz na 2 paski (lewe przedramie)", "rekawica lucznika (prawa dlon)",
    "sznurowanie kaftana na lewym boku", "owijacze na wysokich butach, rzemien z wezlem (x2)"]


def report(path, variant, tris, rep, extra):
    import json

    out = {
        "rzecz": "postac.baza_lowca", "wersja": variant, "cialo": "cialo_b v3",
        "trojkaty": {"warstwy": tris, "razem": sum(tris.values()), "limit_razem": 12000, "limit_warstwa": 4000,
                     "max_warstwa": max(tris.values())},
        "akcesoria": ACCESSORIES,
        "atlas": {"rozmiar": K.ATLAS, "normal": True, "metal_szorstkosc_rozmiar": 512},
        "przebicia": {"razem": sum(r[0] for r in rep.values()),
                      "lista": [{"poza": k[0], "co": k[1], "przez": k[2], "ile": r[0], "glebokosc": round(r[1], 3),
                                 "gdzie": [[round(c, 2) for c in q] for q in r[2][:3]]} for k, r in sorted(rep.items())]},
    }
    out.update(extra)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--templates", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--variant", default="v3")
    ap.add_argument("--only", default="check,sheet,close,player,run2,back,roblox,glb")
    ap.add_argument("--samples", type=int, default=24)
    ap.add_argument("--threads", type=int, default=2)
    ap.add_argument("--old", default="")
    ap.add_argument("--other", default="")
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    only = set(args.only.split(","))
    for v in args.variant.split(","):
        bpy.context.scene.render.threads_mode = "FIXED"
        bpy.context.scene.render.threads = args.threads
        body, objs, tris, P, paths = make(v, args.templates.rstrip("/") + "/", args.out, bake=bool(only - {"check", "tris"}))
        bpy.context.scene.render.threads_mode = "FIXED"
        bpy.context.scene.render.threads = args.threads
        if "check" in only:
            rep = T.clip_check(body, objs, P)
            MEAS["glowa"] = T.head_check(body, objs)
            MEAS["zamach_prawej_reki_do_tylu"] = swing_check(body, objs)
            print("meas", MEAS)
            report(os.path.join(args.out, "%s_pomiary.json" % v), v, tris, rep, dict(MEAS))
        if "glb" in only:
            print("GLB %.0f KB" % (T.export_glb(body, objs, os.path.join(args.out, "%s_baza_lowca.glb" % v)) / 1024))
        if paths:
            T.add_face_preview()
            if "sheet" in only:
                T.sheet_render(body, args.out, v, args.samples)
            if "close" in only:
                T.close_render(body, args.out, v, max(args.samples, 28))
            if "player" in only:
                T.player_render(body, args.out, v, args.samples)
            if "run2" in only:
                run2_render(body, args.out, v, args.samples)
            if "back" in only:
                back_render(body, objs, args.out, v, args.samples)
            if "beside" in only:
                beside_render(body, objs, args.out, v, args.old, args.other, args.samples)
            if "roblox" in only:
                retitle(T.roblox_render(body, objs, args.out, v, paths, args.samples),
                        "Gajowy %s - tylko mapy Roblox (kolor, normal, metal, szorstkosc)" % v)
        tmp = os.path.join(args.out, "_t.png")
        if os.path.exists(tmp):
            os.remove(tmp)


if __name__ == "__main__":
    main()
