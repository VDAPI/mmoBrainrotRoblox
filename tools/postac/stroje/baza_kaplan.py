"""Outfit "Nowicjusz" (postac.baza_kaplan): the priest's default outfit on body B, worn by every new Kaplan.

Signature: a wide ochre stole over a cream wool robe. It lies in a V on the chest, goes over both shoulders, crosses
on the back under a plain brass sun disc and falls in two ends to the knees (v1a, v2); v1b wraps it round the waist
and lets the ends fall in front. A short shoulder cape with a darker trim, a flat hood thrown back, the head bare.

Layers (one mesh each, one 1024 atlas for all):
  L1_Tunika    grey-blue tunic: collar, narrow sleeves (the left forearm bandaged), under-skirt; leg wraps
  L2_Szata     cream wool robe: bodice, two skirt panels slit at the sides, three-quarter sleeves
  L3_Pelerynka the short cape and the flat hood on the back
  L4_Stula     the stole with fringed ends, the brass sun disc
  L5_Pas       a doubled rope with knots, the prayer bell, the cloth-bound book, three rolls of bandage
  L6_Sandaly   sandals over linen foot wraps

Geometry kit, painter and render rig are the ones of Pielgrzym v7 (pielgrzym_geo / _paint / _kit), and so are the
small painter layers and the fitting helpers of pielgrzym.py (imported as R).

v3 (the critic's list): one draped cowl instead of the roll and the bag, two brass brooches that pin its ends to the
stole, muted colours, embroidery instead of "rivets", a skirt that opens softly down the front, a bigger medalion.
v4 (the critic's list): the tunic stays under the robe in a stride (tuck_under), softer weights and one more edge
loop at the hem, rounder corners by the front opening, suns instead of "daisies" on the stole, its ends to the knees,
round shoulders on the cape, older brass, calmer foot wraps.
The geometry below is v4 for every variant; v1a, v1b and v2 as rendered are commit 30132d43f, v3 is 826337c5d.

CLI: /tmp/bpyenv/bin/python -I tools/postac/stroje/baza_kaplan.py --templates DIR --out DIR --variant v1a|v1b|v2|v3|v4
     [--no-render] [--fast] [--shots front,back,...]   quick views only
     [--obok label=png|glb,...]   also the comparison board (see beside)
"""

import argparse
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
for _p in (HERE, os.path.dirname(HERE), os.path.join(os.path.dirname(os.path.dirname(HERE)), "layered")):
    sys.path.insert(0, _p)

import bpy  # noqa: E402,I001
import bmesh  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402
from mathutils.kdtree import KDTree  # noqa: E402

import numpy as np  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402

import cialo_b  # noqa: E402
import lclib  # noqa: E402
import pielgrzym as R  # noqa: E402
import pielgrzym_geo as G  # noqa: E402
import pielgrzym_kit as K  # noqa: E402
import pielgrzym_paint as P  # noqa: E402
from pielgrzym_geo import Piece, X, Y, Z, interp, lerp, ss  # noqa: E402

ATLAS = K.ATLAS
K.SLOTS.append("brass")
K.SLOT_PROPS["brass"] = (0.42, 0.85, 0.0, 0.0)
R.VARIANT = "v7"  # the helpers of pielgrzym.py in their last form

CREAM, CREAM_L, CREAM_D = "#DBD0B6", "#E8E2D0", "#BDB08F"
SLATE, SLATE_L, SLATE_D = "#7E868E", "#9EA6AE", "#565F69"
OCHRE, OCHRE_L, OCHRE_D = "#B28944", "#CFAE6E", "#6F5026"
THREAD = "#E6D8B4"  # the stole's embroidery
TRIM, TRIM_L = "#7D6A4B", "#A8946E"
BRASS, BRASS_D = "#95753F", "#5E4522"
LINEN, LINEN_D = "#B9AB8A", "#978A6E"
LEATHER, LEATHER_D = "#5A3F2A", "#35261A"
ROPE, ROPE_D = "#A98F62", "#6F5B3A"
MUD = "#7E6D53"
PAGES = "#CFC2A0"

CFG = {
    "v1a": dict(stole="back", cape=CREAM, cape_l=CREAM_L, cape_d=CREAM_D, trim=TRIM, trim_l=TRIM_L,
                hood=CREAM, hood_d=CREAM_D, hood_trim=TRIM, hood_trim_l=TRIM_L),
    "v1b": dict(stole="front", cape=SLATE, cape_l=SLATE_L, cape_d=SLATE_D, trim=SLATE_D, trim_l=SLATE_L,
                hood="#5C6875", hood_d="#454F5A", hood_trim=SLATE_L, hood_trim_l="#4B5766"),
}
CFG["v2"] = dict(CFG["v1b"], stole="back")  # the stole of v1a on the slate cape of v1b
CFG["v3"] = dict(CFG["v2"], trim="#434A52", trim_l="#8A9199", hood="#7D858D", hood_d="#5E666F", hood_trim="#434A52",
                 hood_trim_l="#8A9199")
CFG["v4"] = dict(CFG["v3"])
CFG["v5"] = dict(CFG["v4"])
VARIANT = "v5"


def v5():
    return VARIANT == "v5"


def cfg():
    return CFG[VARIANT]


# the skirt's shape (R.skirt_at reads these): a little narrower than the pilgrim's habit, hem at mid-calf
BACK_LOWER = 0.70  # how much of the shin the back of the skirt follows
ROBE_HEM = -1.34
TUNIC_HEM = -1.56
R.SK_Z = [0.56, 0.20, -0.065, -0.40, -0.74, -1.02, -1.40]
R.SK_A = [0.690, 0.720, 0.758, 0.812, 0.856, 0.890, 0.920]
R.SK_B = [0.440, 0.460, 0.496, 0.542, 0.580, 0.610, 0.640]


# ---------------------------------------------------------------------------------------------------------------
# weights


def skirt_w(p, half=None):
    """The skirts, the stole's ends and the rope's: they follow the thighs fully, the sides give 20% of the leg to the
    LowerTorso. The front is cut down the middle. Under the belt both halves (half = 1 left, -1 right, default by x)
    share the same weights, so it stays one cloth; from mid-thigh down each passes slowly to its own leg alone, so a
    stride opens a soft V (v2 split at the hip: a step in the cloth and a hard wedge of shadow)."""
    front = ss(0.20, -0.40, p.y)
    # in front the hem hangs from the thigh (a bent knee must not suck the cloth in), behind it follows the shin; the
    # back turns slowly from one leg to the other
    band = lerp(0.42 + 0.20 * ss(-0.45, -1.15, p.z), 0.32, front)  # v4: a longer turn at the hem behind
    w = K.w_trunk(p, band, lerp(BACK_LOWER, 0.20, front))
    legs = sum(v for b, v in w.items() if "Leg" in b)
    if legs <= 0:
        return w
    if p.y < 0:
        sg = 1 if (half or p.x) > 0 else -1
        s = ss(-0.36, 0.36, p.x * sg)
        s += (1 - s) * ss(-0.45, -1.30, p.z)
        own, other = ("Left", "Right") if sg > 0 else ("Right", "Left")
        for part in ("UpperLeg", "LowerLeg"):
            v = w.pop(own + part, 0.0) + w.pop(other + part, 0.0)
            w[own + part] = v * s
            if s < 1:
                w[other + part] = v * (1 - s)
    k = 0.22 * ss(0.45, 1.0, abs(p.x) / (math.hypot(p.x, p.y) or 1.0))
    w = {b: v * (1 - k) if "Leg" in b else v for b, v in w.items()}
    w["LowerTorso"] = w.get("LowerTorso", 0.0) + legs * k
    return w


def hem_lift(row, front, back, k=1.0):
    """v4: the hem rises a little to the middle of the front and of the back. Those parts are nearly flat, and in a
    stride seen from the side they stand edge on: a level hem ends there in a sharp tooth."""
    for q in row:
        q.z += k * (front if q.y < 0 else back) * ss(0.28, 0.60, abs(q.y))


def round_corners(rows, ends, up=0.12, reach=0.30, steps=(1.0, 0.72, 0.26)):
    """The free corners of a skirt panel cut round: a square corner swings out as a tooth in the run. ends = which
    ends of the rows are free (0 first column, -1 last)."""
    for j, k in enumerate(steps):
        for e in ends:
            row = rows[j] if e == 0 else rows[j][::-1]
            d = 0.0
            for i, q in enumerate(row):
                d += (Vector((q.x, q.y)) - Vector((row[i - 1].x, row[i - 1].y))).length if i else 0.0
                if d >= reach:
                    break
                q.z += up * k * (1 - d / reach) ** 2


def like(rows, weights, given=None):
    """The weights of the nearest point of `rows` (given: those weights ready made): a lining and its cloth that move
    with exactly the same weights keep their order; weights from their own x made them cross between the legs."""
    pts = [q for row in rows for q in row]
    tree = KDTree(len(pts))
    for k, q in enumerate(pts):
        tree.insert(q, k)
    tree.balance()
    cache = given or [weights(q) for q in pts]
    return lambda p: cache[tree.find(p)[1]]


def tuck_under(rows, weights, over, over_w, body, clear=0.06, rounds=10):
    """v4: every point of a hidden cloth stays `clear` studs inside the cloth over it in the walk and the run (both
    strides), not only at rest: the point is posed, measured against the posed outer grid, and the push is turned back
    into the rest pose. rows / weights[j][i] = the inner grid; over = the outer pieces' grids, over_w their weights."""
    flip = {"Left": "Right", "Right": "Left"}

    def mirror(m):
        out = {}
        S = Matrix.Diagonal((-1, 1, 1, 1))
        for b, v in m.items():
            o = next((flip[k] + b[len(k):] for k in flip if b.startswith(k)), b)
            out[o] = S @ v @ S
        return out
    mats = [m for _, m in K.pose_frames(body, (), ("walk", "run"))]
    mats += [mirror(m) for m in mats]

    def blend(w, m):
        t = sum(w.values())
        return sum((m[b] * (v / t) for b, v in w.items()), Matrix.Diagonal((0, 0, 0, 0)))
    outer = [[q for g in over for q in g[j]] for j in range(len(over[0]))]
    ow = [[w for g in over_w for w in g[j]] for j in range(len(over[0]))]
    R_, C = len(outer), len(outer[0])
    posed = []
    for m in mats:
        ps = [[blend(ow[j][i], m) @ outer[j][i] for i in range(C)] for j in range(R_)]
        ns = []
        for j in range(R_):
            row = []
            for i in range(C):
                n = (ps[j][min(i + 1, C - 1)] - ps[j][max(i - 1, 0)]).cross(
                    ps[min(j + 1, R_ - 1)][i] - ps[max(j - 1, 0)][i])
                row.append(n.normalized())
            ns.append(row)
        posed.append((ps, ns))
    moved = 0.0
    for _ in range(rounds):
        for j in range(1, len(rows)):
            for i, q in enumerate(rows[j]):
                push = Vector()
                for m, (ps, ns) in zip(mats, posed):
                    M = blend(weights[j][i], m)
                    gap = (ps[j - 1][i] - M @ q).dot(ns[j - 1][i])
                    if gap < clear and q.z < 0.0:  # higher up the belt holds both cloths
                        e = M.to_3x3().inverted_safe() @ (-ns[j - 1][i] * (clear - gap))
                        e.z *= 0.3
                        if e.length > push.length:
                            push = e
                if push.length > 0:
                    push = push.normalized() * min(push.length, 0.05)
                    q += push
                    moved = max(moved, push.length)
        # one cloth: the pushes spread to the neighbours, inwards only
        for j in range(1, len(rows)):
            for i in range(1, len(rows[j]) - 1 if rows[j][0].z < 0 else 0):
                a = (rows[j][i - 1] + rows[j][i + 1]) / 2
                q = rows[j][i]
                if math.hypot(a.x, a.y) < math.hypot(q.x, q.y):
                    q.x, q.y = lerp(q.x, a.x, 0.35), lerp(q.y, a.y, 0.35)
    print("  tuck", round(moved, 3))


def clear_thighs(rows, weights, body, tol=0.004, reach=0.12, step=0.004):
    """v5: the points of a hidden skirt that sit in a thigh in any pose move straight out from its middle (`tuck_under`
    pressed a few in); weights[j][i] = the points' weights. Returns how many moved."""
    frames = K.pose_frames(body, ("LeftUpperLeg", "RightUpperLeg"))

    def cost(q, w):
        return max(K.depth_inside(b, K.deform(q, w, mats)) for bvhs, mats in frames for b in bvhs.values())
    moved = 0
    for row, ww in zip(rows, weights):
        for q, w in zip(row, ww):
            c0 = cost(q, w)
            if c0 <= tol:
                continue
            d = Vector((q.x - math.copysign(0.34, q.x), q.y, 0)).normalized()
            best, best_c = q.copy(), c0
            for k in range(1, int(reach / step) + 1):
                p = q + d * (k * step)
                c = cost(p, w)
                if c < best_c - 1e-4:
                    best, best_c = p, c
                if c <= tol:
                    break
            q.x, q.y = best.x, best.y
            moved += 1
    return moved


def cape_w(p):
    return K.w_shoulders(0.7, z0=1.72, z1=1.30, x0=0.62, x1=1.05)(p)


def stole_w(p):
    return cape_w(p) if p.z > 1.0 else skirt_w(p)


# ---------------------------------------------------------------------------------------------------------------
# painter layers


def lay_uneven(col, amount=0.35, cell=0.5):
    """Slow uneven dye: large soft clouds of a second tone."""
    def f(cv):
        n = P.value_noise(cv.h, cv.w, max(8, cv.ppu * cell), cv.rng)
        k = np.clip(0.5 + 0.7 * n, 0, 1) * amount
        cv.img = cv.img * (1 - k[..., None]) + P.hexf(col)[None, None, :] * k[..., None]
    return f


def lay_hem_blue(col, amount):
    """v5: the lowest hand's breadth of the cloth drawn to `col` (the folds' light and dark kept)."""
    def f(cv):
        k = (np.clip(1 - (cv.sv - 0.18) / 0.22, 0, 1) * amount)[..., None]
        lum = cv.img.mean(axis=2, keepdims=True)
        c = P.hexf(col)[None, None, :]
        cv.img = cv.img * (1 - k) + c * (0.35 + 0.65 * lum / max(1e-3, float(lum.mean()))) * k
    return f


def lay_mud(height, amount, seed=5):
    """A dirtied hem: a ragged, darker, warm band that climbs higher in places."""
    def f(cv):
        rng = np.random.default_rng(seed)
        n = P.value_noise(cv.h, cv.w, max(6, cv.ppu * 0.16), rng)
        n2 = P.value_noise(cv.h, cv.w, max(3, cv.ppu * 0.04), rng)
        reach = height * (0.62 + 0.42 * n + 0.10 * n2)
        k = np.clip(1 - cv.sv / np.maximum(reach, 0.02), 0, 1) ** 0.75 * amount
        cv.img = cv.img * (1 - k[..., None]) + P.hexf(MUD)[None, None, :] * k[..., None]
    return f


SANDAL_STRAPS = ((0.50, 0.080, 0.0), (0.80, 0.070, 0.0))  # v4: two broad straps (the thin crossed ones: a zebra)
STOLE_SUNS = (1.02, 1.92, 2.60, 4.72, 5.32)  # studs from the hem of the strip


def lay_stole(ends, h):
    """The stole: dark woven borders with a light thread, a few suns in cream thread down the middle; at each end
    two bands and a bigger sun of the same kind. ends = which ends (0 = bottom of the strip, 1 = its top) carry the embroidery."""
    def f(cv):
        half = cv.half
        for d0, d1, col in ((0.0, 0.030, OCHRE_D), (0.040, 0.052, "#D8C79A")):
            m = (cv.edge >= d0 - 0.02) & (cv.edge < d1)
            grain = cv.img.mean(axis=2, keepdims=True) / max(1e-3, float(cv.img.mean()))
            cv.img = np.where(m[..., None], P.hexf(col)[None, None, :] * (0.8 + 0.2 * grain), cv.img)
        # rubbed edges: the weave shows paler where the hand and the rope wear it
        n = P.value_noise(cv.h, cv.w, max(4, cv.ppu * 0.12), cv.rng) + 0.5 * P.value_noise(cv.h, cv.w,
                                                                                            max(2, cv.ppu * 0.03), cv.rng)
        k = np.clip(1 - cv.edge / 0.10, 0, 1) * np.clip((n - 0.15) * 2.0, 0, 1) * 0.55
        cv.img = cv.img * (1 - k[..., None]) + P.hexf("#C9B184")[None, None, :] * k[..., None]
        del half

        def draw(d):
            for e in ends:
                def s(v, e=e):
                    return v if e == 0 else cv.H - v
                for a, b, col in ((0.03, 0.075, SLATE_D), (0.09, 0.105, "#D8C79A"), (0.50, 0.515, "#D8C79A"),
                                  (0.53, 0.56, SLATE_D)):
                    hw = cv.half_at(s(a)) - 0.055
                    x0, y0 = cv.px(-hw, s(max(a, b)) if e == 0 else s(min(a, b)))
                    x1, y1 = cv.px(hw, s(min(a, b)) if e == 0 else s(max(a, b)))
                    d.rectangle((x0, min(y0, y1), x1, max(y0, y1)), fill=P.rgb8(P.hexf(col)))
                x, y = cv.px(0, s(0.30))
                P.sun_pts(d, x, y, 0.125 * cv.ppu, 16, P.rgb8(P.hexf(THREAD)), core="#93703A",
                          ring=P.rgb8(P.hexf(OCHRE_D)))
            for sv in STOLE_SUNS:  # v4: the same sun as at the ends, few of them
                x, y = cv.px(0, sv)
                P.sun_pts(d, x, y, 0.092 * cv.ppu, 12, P.rgb8(P.hexf(THREAD)), core="#93703A",
                          ring=P.rgb8(P.hexf(OCHRE_D)))
        cv.overlay(draw, relief=0.12)
    return f


def lay_sun_disc():
    """The brass disc seen face on (a lathe: V runs from the rim to the middle): twelve plain rays engraved between a
    ring and the boss."""
    def f(cv):
        fr = np.abs(((cv.U * 12.0) % 1.0) - 0.5) * 2  # 0 in the middle of a ray
        v = np.clip((cv.V - 0.34) / 0.38, 0, 1)
        ray = (fr < 0.72 * v + 0.06) & (cv.V > 0.34) & (cv.V < 0.74)
        field = (cv.V > 0.32) & (cv.V < 0.76)
        dark = P.hexf(BRASS_D)[None, None, :]
        cv.img = np.where((field & ~ray)[..., None], cv.img * 0.35 + dark * 0.65, cv.img)
        cv.img = np.where(ray[..., None], np.minimum(cv.img * 1.18, 0.95), cv.img)
        cv.hgt = np.where(field & ~ray, -0.6, cv.hgt)
    return f


def lay_patina(amount):
    """v4: brass worn for years: brown-green in the hollows and along the rims, the raised middle rubbed clean."""
    def f(cv):
        n = P.value_noise(cv.h, cv.w, max(3, cv.ppu * 0.045), np.random.default_rng(31))
        rim = 0.55 * np.exp(-((cv.V - 0.30) / 0.10) ** 2) + 0.45 * np.exp(-(cv.V / 0.10) ** 2)
        k = np.clip(np.clip((n + 0.10) * 1.3, 0, 1) * 0.75 + rim, 0, 1) * amount
        cv.img = cv.img * (1 - k[..., None]) + P.hexf("#4E4A34")[None, None, :] * k[..., None]
    return f


def lay_sandal():
    """Foot wraps in linen under leather straps; the sole and its lip along the bottom of the section."""
    def f(cv):
        fr = (cv.su + cv.half) / np.maximum(2 * cv.half, 1e-3)
        t = cv.V
        ph = ((cv.sv * 1.0 + 0.25 * np.abs(cv.su)) / 0.105) % 1.0
        cv.mul(0.94 + 0.08 * ph - 0.15 * np.exp(-(ph / 0.10) ** 2))
        cv.hgt = np.maximum(cv.hgt, 0.35 * ph)
        lc = P.hexf("#66492F")[None, None, :]
        mid = 0.36
        strap = np.zeros_like(t, dtype=bool)
        for c, w, sl in SANDAL_STRAPS:
            strap |= np.abs(t - c - sl * (fr - mid)) < w
        rim = np.zeros_like(strap)
        for c, w, sl in SANDAL_STRAPS:
            q = np.abs(t - c - sl * (fr - mid))
            rim |= (q >= w) & (q < w + 0.018)
        cv.img = np.where(rim[..., None], cv.img * 0.62, cv.img)
        cv.img = np.where(strap[..., None], lc * (1 + 0.10 * P.value_noise(cv.h, cv.w, 6, cv.rng))[..., None], cv.img)
        cv.hgt = np.where(strap, 0.8, cv.hgt)
        sole = (fr < 0.075) | (fr > 0.635)
        cv.img = np.where(sole[..., None], P.hexf(LEATHER_D)[None, None, :] * 1.15, cv.img)
        lip = ((fr >= 0.075) & (fr < 0.095)) | ((fr <= 0.635) & (fr > 0.615))
        cv.img = np.where(lip[..., None], P.hexf("#8A6A48")[None, None, :], cv.img)
    return f


def lay_wraps(sv0, sv1, pitch, col, turns):
    """R.lay_wraps with a whole number of turns round the piece (no step at the seam)."""
    def f(cv):
        R.lay_wraps(sv0, sv1, pitch, col, turns * pitch / cv.W)(cv)
        m = ((cv.sv >= sv0) & (cv.sv <= sv1))[..., None]  # v4: the stripes half as strong
        flat = P.hexf(col or LINEN)[None, None, :] * 0.93
        cv.img = np.where(m, cv.img * 0.36 + flat * 0.64, cv.img)
    return f


def lay_crossed_thong(sv0, sv1, turns=2.0):
    """A leather thong criss-crossed over the leg wraps (painted: two opposite spirals)."""
    def f(cv):
        t = (cv.sv - sv0) / max(1e-3, sv1 - sv0)
        on = (t > 0) & (t < 1)
        lc = P.hexf(LEATHER)[None, None, :]
        for sg in (1.0, -1.0):
            ph = (cv.U + sg * t * turns + (0.0 if sg > 0 else 0.5)) % 1.0
            d = np.minimum(ph, 1 - ph) * cv.W
            cv.img = np.where((on & (d < 0.050) & (d >= 0.034))[..., None], cv.img * 0.66, cv.img)
            cv.img = np.where((on & (d < 0.034))[..., None], lc, cv.img)
            cv.hgt = np.where(on & (d < 0.034), 0.8, cv.hgt)
    return f


def lay_box_cells(fn):
    """Paints the six cells of a box-projected solid: fn(draw, cell index, x0, y0, w, h) in pixels."""
    def f(cv):
        cw, ch = cv.w / 3.0, cv.h / 2.0

        def draw(d):
            for c in range(6):
                fn(d, c, (c % 3) * cw, (c // 3) * ch, cw, ch)
        cv.overlay(draw, relief=0.4)
    return f


def pages_lines(d, c, x, y, w, h):
    for k in range(9):
        q = 0.08 + 0.84 * k / 8
        if c in (0, 1, 2, 3):
            d.line((x + q * w, y, x + q * w, y + h), fill=P.rgb8(P.hexf("#9C8C68")), width=1)
        else:
            d.line((x, y + q * h, x + w, y + q * h), fill=P.rgb8(P.hexf("#9C8C68")), width=1)


def lay_roll_end():
    """A rolled bandage: layers wound round it (thin rings on the ends, a loose edge down the side)."""
    def f(cv):
        ring = np.sin(2 * math.pi * cv.V * cv.H / 0.022)
        ends = (cv.V < 0.22) | (cv.V > 0.78)
        cv.mul(np.where(ends, 1 - 0.18 * (ring > 0.2), 1.0))
        flap = np.exp(-((cv.U - 0.42) / 0.012) ** 2) * (~ends)
        cv.mul(1 - 0.45 * flap)
    return f


# ---------------------------------------------------------------------------------------------------------------
# garments


TORSO = [(0.36, 0.724, 0.450, 0.00, 2.45, 0.0), (0.62, 0.684, 0.438, 0.00, 2.45, 0.0),
         (0.95, 0.780, 0.462, -0.012, 2.45, 0.0), (1.26, 0.890, 0.476, -0.02, 2.5, 0.0),
         (1.47, 0.910, 0.456, -0.01, 2.5, 7.0), (1.625, 0.826, 0.414, 0.00, 2.45, 16.0),
         (1.745, 0.656, 0.356, 0.01, 2.3, 25.0), (1.84, 0.486, 0.312, 0.01, 2.1, 32.0)]


def tunic():
    pcs = []
    prof = [(1.20, 0.852, 0.440, -0.02, 2.4), (1.47, 0.878, 0.424, -0.01, 2.4), (1.625, 0.794, 0.384, 0.0, 2.35),
            (1.745, 0.624, 0.326, 0.01, 2.25), (1.84, 0.454, 0.284, 0.01, 2.1), (1.90, 0.322, 0.272, 0.01, 2.0),
            (1.985, 0.318, 0.272, 0.01, 2.0), (2.02, 0.284, 0.250, 0.01, 2.0)]
    rows = [G.ring(Vector((0, cy, z)), a, b, n, 16) for z, a, b, cy, n in prof]
    pcs.append(Piece("tunic_torso", "L1_Tunika", "linen", "tunic", R.torso_w, rows=rows, closed=True))
    for side, sx in (("Left", 1.0), ("Right", -1.0)):
        prof = [(0.045, 0.196), (0.07, 0.222), (0.13, 0.224), (0.15, 0.212), (0.34, 0.224), (0.62, 0.232),
                (0.80, 0.236)]
        rows = [G.ring(Vector((sx * (0.955 + 0.05 * ss(0.8, 0.15, z)), 0, z)), r * 0.98, r, 2.1, 10) for z, r in prof]
        st = "bandaged" if side == "Left" else "tunic_sleeve"
        pcs.append(Piece("tunic_sleeve_" + side, "L1_Tunika", "linen", st, K.w_arm(side), rows=rows, closed=True,
                         uvmode="norm", inside=Vector((sx * 0.98, 0, 0.4))))
        prof = [(-1.655, 0.256, 0.264, 0.022)] + R.TROUSER_PROF[1:]
        prof = [(z, a * (1 - 0.06 * ss(-0.7, -0.4, z)), b * (1 - 0.06 * ss(-0.7, -0.4, z)), cy) for z, a, b, cy in prof]
        rows = [G.ring(Vector((sx * 0.34, cy, z)), a, b, 2.1, 10) for z, a, b, cy in prof]
        pcs.append(Piece("trousers_" + side, "L1_Tunika", "linen", "trousers", K.w_leg(side), rows=rows,
                         closed=True, uvmode="norm"))
    return pcs


def tunic_skirt(left, back, right, body):
    """The tunic's skirt: the robe's own rings drawn in (open at the middle of the front like the robe), one more row
    under its hem. In the middle a point only moves back in y, never in x: then the twist of a stride cannot turn the
    two cloths over each other. The robe's weights."""
    ref, rows, F = [], [], []
    for j in range(len(back.rows) - 1):  # hidden above the belt
        ref.append([q.copy() for q in left.rows[j] + back.rows[j] + right.rows[j]])
        F.append(list(left.fold[j]) + list(back.fold[j]) + list(right.fold[j]))
        d, row = (0.060 if j else 0.045), []
        for q in ref[-1]:
            n = Vector((q.x * ss(0.40, 0.70, abs(q.x)), q.y - 0.03, 0)).normalized()
            row.append(q - n * (d + (0.022 * ss(0.45, 0.20, abs(q.x)) if q.y < 0 and q.z < 0 else 0.0)))
        rows.append(row)
    if v5():  # at rest one even band, 0.15 under the robe's hem all round (hem_lift: the robe's own rise)
        low = [Vector((q.x, q.y * 1.02, ROBE_HEM - 0.15 + 0.016 * F[0][i])) for i, q in enumerate(rows[0])]
        hem_lift(low, 0.09, 0.03)
    else:
        low = [Vector((q.x, q.y * 1.02, TUNIC_HEM + 0.016 * F[0][i])) for i, q in enumerate(rows[0])]
        hem_lift(low, 0.12, 0.13)
        for q in low:  # behind the legs: the lowest point of the far leg's cloth in a stride
            if q.y > 0:
                q.z += 0.07 * ss(0.92, 0.56, abs(q.x)) * ss(-0.20, 0.45, abs(q.x))
    rows, F = [low] + rows, [list(F[0])] + F
    ref = [[Vector((q.x, q.y, TUNIC_HEM)) for q in ref[0]]] + ref
    nl, nr = len(left.rows[0]), len(right.rows[0])
    C = len(rows[0])
    W = [[skirt_w(p, 1 if i < nl else (-1 if i >= C - nr else None)) for i, p in enumerate(rr)] for rr in ref]
    flat = [q.copy() for q in rows[1]]
    over = [left, back, right]
    tuck_under(rows, W, [p.rows for p in over], [[[p.weights(q) for q in row] for row in p.rows] for p in over], body)
    for i, q in enumerate(rows[0]):  # the row under the hem moves with the one above it
        q += rows[1][i] - flat[i]
    if v5():
        round_corners(rows, (0, -1), 0.19, 0.44, (1.0, 0.4))
        print("  tunic skirt out of the thighs:", clear_thighs(rows, W, body))
    else:
        round_corners(rows, (0, -1), 0.24, 0.52, (1.0, 0.15))
    for row in rows:  # the two front edges must stay apart: their weights are looked up by position
        row[0].x = max(row[0].x + 0.022, 0.035)
        row[-1].x = min(row[-1].x - 0.022, -0.035)
    cache = {}
    for row, ww in zip(rows, W):
        for q, w in zip(row, ww):
            cache[tuple(q)] = w
    keys = list(cache)
    return Piece("tunic_skirt", "L1_Tunika", "linen", "tunic_skirt",
                 like([[Vector(k) for k in keys]], None, [cache[k] for k in keys]), rows=rows, closed=False, fold=F,
                 double={"thick": 0.016, "style": "lining_tunic", "slot": "linen", "density": 0.35},
                 inside=Vector((0, 0, -0.7)))


def sleeve(side, sx):
    """Three-quarter sleeves: a rounded shoulder, a soft elbow, open at the mid forearm; the grid turns in at the
    mouth and runs up inside to the tunic's sleeve (the lining, no black gap round the forearm)."""
    prof = [(0.40, 0.318), (0.56, 0.300), (0.72, 0.276), (0.86, 0.258), (1.00, 0.284), (1.16, 0.286), (1.30, 0.278)]
    amps = [0.022, 0.026, 0.022, 0.024, 0.016, 0.008, 0.0]
    xa, xb = 0.250, 0.022
    rows, c = [], []
    for z, r in prof:
        k = ss(0.90, 0.40, z)
        a = min(r, xa + xb * ss(0.85, 1.1, z)) + 0.055 * k
        cc = Vector((sx * (0.955 - 0.55 * max(0.0, z - 1.37) + 0.02 * ss(0.8, 0.15, z) + 0.052 * k), 0, z))
        rows.append(G.ring(cc, a, r * 0.98 + 0.02 * k, 2.1, 16))
        c.append(cc)
    for z in (1.43, 1.53, 1.60, 1.645):
        e = math.sqrt(max(0.0, 1.0 - ((z - 1.36) / 0.33) ** 2))
        outer = 0.87 + 0.30 * e
        inner = interp(z, [1.43, 1.53, 1.60, 1.645], [0.80, 0.79, 0.75, 0.71])
        cc = Vector((sx * (outer + inner) / 2, 0.0, z))
        rows.append(G.ring(cc, (outer - inner) / 2, 0.255 * e, 2.1, 16))
        c.append(cc)
        amps.append(0.0)
    m = c[0]
    inn = [G.ring(m + Vector((-sx * 0.035, 0, 0.17)), 0.232, 0.236, 2.1, 16),
           G.ring(m + Vector((-sx * 0.004, 0, 0.012)), 0.276, 0.288, 2.1, 16)]
    rows, F = K.fold_rows(inn + rows, [m, m] + c, [0.0, 0.010] + amps, 5, phase=1.0 * sx)
    return Piece("sleeve_" + side, "L2_Szata", "wool", "sleeve", K.w_arm(side), rows=rows, closed=True, fold=F,
                 caps=(None, Vector((sx * 0.84, 0, 1.685))), inside=Vector((sx * 0.95, 0, 0.95)))


def robe():
    rows = [G.ring(Vector((0, cy, z)), a, b, n, 25, -90 + g, 270 - g) for z, a, b, cy, n, g in TORSO]
    pcs = [Piece("robe_torso", "L2_Szata", "wool", "robe_torso", R.torso_w, rows=rows, closed=False,
                 inside=Vector((0, 0, 1.1)))]
    zs = [ROBE_HEM, -1.235, -1.10, -0.86, -0.56, -0.22, 0.10, 0.36, 0.56]
    # the front in two halves that meet edge to edge in the middle (a lap cut through itself in the stride)
    for name, t0, t1, cols, half in (("front_L", -90.0, 0.0, 11, 1), ("back", 0.0, 180.0, 19, None),
                                     ("front_R", 180.0, 270.0, 11, -1)):
        rows, cents, amps = [], [], []
        for z in zs:
            a, b, cy, amp = R.skirt_at(z)
            g = 5.0 * ss(-0.22, -1.30, z)
            a0, a1 = t0 + (g if half != 1 else 0.0), t1 - (g if half != -1 else 0.0)
            rows.append(G.ring(Vector((0, cy, z)), a, b, R.SK_N, cols, a0, a1))
            if half:  # room for the thigh where the cloth passes from one leg to the other
                for p in rows[-1]:
                    p.y -= 0.050 * ss(0.0, 0.12, abs(p.x)) * ss(0.42, 0.25, abs(p.x)) * ss(0.10, -0.20, z) \
                        * ss(-1.0, -0.6, z)
            cents.append(Vector((0, cy, z)))
            amps.append(amp)
        rows, F = K.fold_rows(rows, cents, amps, 11, phase=0.4, edge_fade=0.12, closed=False)
        for i, p in enumerate(rows[0]):
            p.z += 0.020 * F[0][i]
        for j, k in enumerate((1.0, 0.7, 0.25)):
            hem_lift(rows[j], 0.09, 0.03, k)
        # v4: the corners by the middle of the front hang from a swinging thigh: cut rounder than the side slits'
        for e in ((0, -1) if half is None else ((-1,) if half == 1 else (0,))):
            round_corners(rows, (e,), 0.16, 0.36)
        if half:
            round_corners(rows, ((0,) if half == 1 else (-1,)), 0.19, 0.44)
        pcs.append(Piece("robe_" + name, "L2_Szata", "wool", "robe_" + name,
                         like(rows, lambda p, half=half: skirt_w(p, half)), rows=rows, closed=False,
                         fold=F, double={"thick": 0.020, "style": "lining_robe", "slot": "wool", "density": 0.4},
                         inside=Vector((0, 0, -0.4))))
    pcs += [sleeve("Left", 1.0), sleeve("Right", -1.0)]
    return pcs


def capelet(under, shoulders):
    """The short cape: from the collar over the shoulders, open a hand's width at the chest, dipping at the back."""
    bvh, bvs = K.grid_bvh(under), K.grid_bvh(under + shoulders)
    C = 41
    spec = [(1.90, 128.0), (1.83, 132.0), (1.765, 136.0), (1.695, 140.0), (1.61, 144.5), (1.52, 149.0), (1.39, 153.0), (None, 156.0)]
    o = Vector((0, 0.02, 0))
    rows = []
    for j, (z0, span) in enumerate(spec):
        f = j / (len(spec) - 1)
        row = []
        for i in range(C):
            u = 2 * i / (C - 1) - 1
            u -= math.copysign(0.052 * math.sin(math.pi * min(1.0, abs(u) / 0.60) * 2) if abs(u) < 0.60 else 0.0, u)
            t = math.radians(90 - span * u)
            back = max(0.0, math.sin(t))
            z = z0 if z0 is not None else lerp(1.235, 1.13, back ** 1.4) - 0.010 * math.sin(0.9 * i)
            d = Vector((math.cos(t), math.sin(t), 0))
            best = 0.0
            for dz in (-0.05, 0.0, 0.05):
                h = R.ray_out(bvs if z > 1.18 else bvh, o + Z * (z + dz), d)
                if h[0] is not None:
                    best = max(best, Vector((h[0].x, h[0].y - 0.02, 0)).length)
            row.append(o + Z * z + d * ((best or 0.6) + 0.038 + (0.075 - 0.030 * back) * f ** 1.4))
        if rows:  # it falls: the radius does not shrink going down
            for i in range(C):
                ra = Vector((rows[-1][i].x, rows[-1][i].y - 0.02, 0)).length
                p = row[i]
                e = Vector((p.x, p.y - 0.02, 0))
                if e.length < ra - 0.015:
                    row[i] = o + Z * p.z + e.normalized() * (ra - 0.015)
        rows.append(row)
    rows = rows[::-1]
    cents = [o + Z * (sum(q.z for q in r) / len(r)) for r in rows]
    for _ in range(5):  # v4: the corner over the shoulder drawn round, in plan and in profile
        new = [[q.copy() for q in row] for row in rows]
        for j in range(len(rows)):
            for i in range(1, C - 1):
                k = 0.60 * ss(0.62, 0.86, abs(rows[j][i].x))
                a = (rows[j][i - 1] + rows[j][i + 1]) / 2
                if 0 < j < len(rows) - 1:
                    a = (a + (rows[j - 1][i] + rows[j + 1][i]) / 2) / 2
                new[j][i] = rows[j][i].lerp(Vector((a.x, a.y, lerp(rows[j][i].z, a.z, 0.5 if j else 0.0))), k)
        rows = new
    rows, F = K.fold_rows(rows, cents, [0.030, 0.024, 0.016, 0.008, 0.004, 0.0, 0.0, 0.0], 13, phase=0.9, edge_fade=0.06,
                          closed=False)
    for k in range(4):  # v4: clear of the sleeve's cap, the marks of the push smoothed out over the shoulders
        R.push_out_bvh(rows, bvs, 0.068, lambda z: Vector((0, 0.02, z)), z_max=1.95, spread=(-7.0, 0.0, 7.0))
        if k < 3:
            new = [[q.copy() for q in row] for row in rows]
            for j in range(1, len(rows) - 1):
                for i in range(1, C - 1):
                    a = (rows[j][i - 1] + rows[j][i + 1] + rows[j - 1][i] + rows[j + 1][i]) / 4
                    new[j][i] = rows[j][i].lerp(a, 0.40 * ss(0.45, 0.70, abs(rows[j][i].x)))
            rows = new
    # the lining only by the hem (faces turned inward after the build: flip_liners); a full one crossed out through
    # the flat top of the shoulders
    low = []
    for j, row in enumerate(rows[:3]):
        k = 0.004 if j == 0 else 0.022
        low.append([q - Vector((q.x, q.y - 0.02, 0)).normalized() * k + Z * (0.004 if j == 0 else 0.0) for q in row])
    return [Piece("cape", "L3_Pelerynka", "wool", "cape", cape_w, rows=rows, closed=False, fold=F,
                  inside=Vector((0, 0, 1.5))),
            Piece("liner_cape", "L3_Pelerynka", "wool", "cape_lining", cape_w, rows=low, closed=False,
                  inside=Vector((0, 0, 1.5)))]


def project(bvh, p, n, reach=1.2):
    """The outermost surface point under p seen along -n."""
    h = bvh.ray_cast(p + n * reach, -n, reach * 2)
    return h[0]


def stole_path(kind, sx, bvh):
    """The middle line of one half of the stole, front to back. Keys: f/b = seen from the front / back at (x, z),
    t = over the shoulder at x (angle in the y-z plane round z 1.40), a = round the waist at (angle, z)."""
    keys = [("f", 0.13, 0.38), ("f", 0.19, 0.62), ("f", 0.31, 1.05), ("f", 0.42, 1.45), ("t", 0.45, 45.0),
            ("t", 0.45, 90.0), ("t", 0.44, 135.0), ("b", 0.37, 1.50), ("b", 0.0, 0.98), ("b", -0.27, 0.52)]
    if kind == "back":
        keys += [("b", -0.31, 0.20), ("b", -0.345, -0.30), ("b", -0.390, -1.18)]
    else:
        keys = [("f", 0.25, 0.44)] + keys[1:9] + [("b", -0.34, 0.60), ("a", 160.0, 0.50), ("a", 200.0, 0.46),
                                                 ("a", 232.0, 0.42), ("f", -0.36, 0.10), ("f", -0.38, -0.30),
                                                 ("f", -0.40, -0.92)]
    ends = []
    for m, a, b in keys:
        if m == "f":
            ends.append((Vector((sx * a, 0, b)), Vector((0, -1, 0))))
        elif m == "b":
            ends.append((Vector((sx * a, 0, b)), Vector((0, 1, 0))))
        elif m == "t":
            r = math.radians(b)
            ends.append((Vector((sx * a, 0, 1.40)), Vector((0, -math.cos(r), math.sin(r)))))
        else:
            r = math.radians(a)
            ends.append((Vector((0, 0.02, b)), Vector((sx * math.cos(r), math.sin(r), 0))))
    cs, ns = [], []
    for k in range(len(ends) - 1):
        (p0, n0), (p1, n1) = ends[k], ends[k + 1]
        for q in range(8):
            t = q / 8
            p, n = p0.lerp(p1, t), n0.lerp(n1, t).normalized()
            h = project(bvh, p, n, 2.0)
            if h is not None:
                cs.append(h)
                ns.append(n)
    h = project(bvh, *ends[-1], 2.0)
    cs.append(h)
    ns.append(ends[-1][1])
    return cs, ns


def resample2(cs, ns, n):
    cum = [0.0]
    for k in range(len(cs) - 1):
        cum.append(cum[-1] + (cs[k + 1] - cs[k]).length)
    a, b = [], []
    for m in range(n):
        s = cum[-1] * m / (n - 1)
        k = max(0, min(len(cs) - 2, int(np.searchsorted(cum, s)) - 1))
        t = max(0.0, min(1.0, (s - cum[k]) / max(1e-6, cum[k + 1] - cum[k])))
        a.append(cs[k].lerp(cs[k + 1], t))
        b.append(ns[k].lerp(ns[k + 1], t).normalized())
    return a, b


def smooth(v, times):
    for _ in range(times):
        v = [v[0]] + [(v[k - 1] + 2 * v[k] + v[k + 1]) / 4 for k in range(1, len(v) - 1)] + [v[-1]]
    return v


def stole(under, kind):
    """Two ribbons laid on the clothes: every point across is cast onto the surface under it, then lifted so the
    cloth bridges hollows (the cape's hem step, the waist)."""
    pcs = []
    n_rows, width = (43 if kind == "back" else 46), 0.365
    across_s = (-1.0, -0.93, -0.35, 0.35, 0.93, 1.0)
    base = K.grid_bvh(under)
    for m, (side, sx) in enumerate((("Left", 1.0), ("Right", -1.0))):
        cs, ns = stole_path(kind, sx, base)
        cs, ns = resample2(cs, ns, n_rows)
        cs, ns = smooth(cs, 2), [q.normalized() for q in smooth(ns, 2)]
        grid, ths = [], []
        for k, (c, n) in enumerate(zip(cs, ns)):
            tg = (cs[min(k + 1, n_rows - 1)] - cs[max(k - 1, 0)]).normalized()
            n = (n - tg * n.dot(tg)).normalized()
            ac = tg.cross(n).normalized()
            w = width * (1.0 + 0.16 * ss(0.3, 1.0, (k / (n_rows - 1) - 0.55) / 0.45))
            w *= 1 - 0.10 * math.exp(-((c.z - 0.46) / 0.12) ** 2)  # gathered under the rope
            pts, hs = [], []
            for s in across_s:
                p = c + ac * (s * w / 2)
                best = 0.0
                for dt, ds in ((0, 0), (-0.06, 0), (0.06, 0), (-0.03, 0), (0.03, 0), (0, -0.05), (0, 0.05), (0, -0.10),
                               (0, 0.10)):  # a hem's corner between rows
                    h = project(base, p + tg * dt + ac * ds, n, 0.35)
                    if h is not None and abs((h - p).dot(n)) < 0.25:
                        best = max(best, (h - p).dot(n)) if hs or best else (h - p).dot(n)
                pts.append(p)
                hs.append(best)
            hs = [max(v, max(hs) - 0.05) for v in hs]  # it bridges, never dives
            grid.append((pts, n))
            ths.append(hs)
        for _ in range(3):  # along the strip: a taut cloth never sinks below the line between its neighbours
            new = [list(h) for h in ths]
            for k in range(1, n_rows - 1):
                for i in range(len(across_s)):
                    new[k][i] = max(ths[k][i], (ths[k - 1][i] + ths[k + 1][i]) / 2)
            ths = new
        rows, F = [], []
        for (pts, n), hs in zip(grid, ths):
            over = max(0.055 * ss(0.62, 0.50, abs(c.z - 0.98)) * ss(-0.2, 0.2, n.y), 0.024 * ss(0.0, -0.5, n.y)) \
                if m == 1 else 0.0  # the right half lies over the left where they cross
            lift = [0.012, 0.038, 0.042, 0.042, 0.038, 0.012]
            rows.append([p + n * (h + lf + over) for p, h, lf in zip(pts, hs, lift)])
            F.append([-0.2, 0.0, 0.25, 0.25, 0.0, -0.2])
        rows, F = rows[::-1], F[::-1]
        pcs.append(Piece("stole_" + side, "L4_Stula", "wool", "stole", stole_w, rows=rows, closed=False, fold=F,
                         inside=Vector((0, 0, 0.9))))
        e = rows[0]
        n = grid[-1][1]
        cut = [q.copy() for q in (e[0], e[2], e[3], e[5])]
        fr = [[q + Vector((0, 0, -0.10)) + n * 0.012 for q in cut], [q + n * 0.004 for q in cut]]
        pcs.append(Piece("fringe_" + side, "L4_Stula", "thread", "fringe", stole_w, rows=fr, closed=False,
                         double={"thick": 0.012, "style": "fringe", "slot": "thread", "density": 0.5},
                         inside=cut[1] - n * 0.3, share="fringe"))
    return pcs


def sun_disc(under):
    """The plain brass sun on the crossing: a disc with a raised rim and a boss."""
    bvh = K.grid_bvh(under)
    p = max((project(bvh, Vector((dx, 0, 1.0 + dz)), Vector((0, 1, 0)), 2.0) or Vector()
             for dx in (-0.12, 0.0, 0.12) for dz in (-0.12, 0.0, 0.12)), key=lambda q: q.y)
    p = Vector((0, p.y, 1.0))
    n = Vector((0, 1, 0.03)).normalized()
    c = p + n * 0.004
    r = 0.218
    prof = [(r * 0.97, -0.03), (r, 0.018), (r * 0.90, 0.034), (r * 0.84, 0.020), (r * 0.42, 0.026), (r * 0.36, 0.048),
            (r * 0.20, 0.060)]
    rows = G.lathe(c, n, prof, 20)
    return [Piece("sun_disc", "L4_Stula", "brass", "sun_disc", "UpperTorso", rows=rows, closed=True, uvmode="norm",
                  caps=(None, c + n * 0.063), inside=c - n * 0.1)]


COWL_END = -42.0  # the azimuth of the cowl's front ends (the brooches sit there)


def hood(under, hb):
    """The hood down (v3): one draped cloth. It lies round the neck on the cape and the stole, falls into a rounded
    point on the back and has three soft folds that die out towards the shoulders; its ends narrow to two straps
    pinned on the stole by the brooches. Every point is cast on the clothes under it, then lifted."""
    bvh = K.grid_bvh(under)
    o = Vector((0, 0.02, 1.40))
    N, M = 33, 14
    ts = [math.radians(lerp(COWL_END, 180.0 - COWL_END, k / (N - 1))) for k in range(N)]

    def shape(t):
        """hem and top elevations (degrees seen from o), how far round the back (0..1), how near an end (0..1)."""
        back = max(0.0, math.sin(t)) ** 1.6
        side = math.degrees(min(t, math.pi - t))
        e = ss(22.0, COWL_END, side)
        return lerp(lerp(28.0, 5.0, back), 25.0, e), lerp(lerp(48.0, 56.0, back), 36.0, e), back, e

    def dirn(t, ph):
        ph = math.radians(ph)
        return Vector((math.cos(t) * math.cos(ph), math.sin(t) * math.cos(ph), math.sin(ph)))
    rad = []
    for j in range(M):
        s = j / (M - 1)
        row = []
        for t in ts:
            a, b, _, _ = shape(t)
            best = 0.0
            for dt, dp in ((0, 0), (-0.06, 0), (0.06, 0), (0, -3), (0, 3), (-0.05, -3), (0.05, 3), (-0.05, 3), (0.05, -3)):
                d = dirn(t + dt, lerp(a, b, s) + dp)
                h = bvh.ray_cast(o + d * 3.0, -d, 3.0)
                if h[0] is not None:
                    best = max(best, (h[0] - o).length)
            row.append(best or 0.5)
        rad.append(row)
    for _ in range(3):  # it bridges the steps of the stole's edges
        rad = [[max(r, (rad[j][max(0, i - 1)] + rad[j][min(N - 1, i + 1)] + rad[max(0, j - 1)][i]
                        + rad[min(M - 1, j + 1)][i]) / 4) for i, r in enumerate(row)] for j, row in enumerate(rad)]
    rows, F = [], []
    for j in range(M):
        s = j / (M - 1)
        row, fr = [], []
        for i, t in enumerate(ts):
            a, b, back, e = shape(t)
            th = 2 * math.pi * (2.6 * s ** 0.92 + 0.07 * math.sin(3 * t + 0.6) - 0.10)
            ridge = 0.5 - 0.5 * math.cos(th + 0.65 * math.sin(th))
            env = ss(0.0, 0.12, s)
            lift = 0.016 + env * (0.012 + lerp(0.030, 0.058, back) * (1 - 0.75 * e) * ridge
                                  + 0.045 * (1 - e) * ss(0.55, 0.95, s))
            row.append(o + dirn(t, lerp(a, b, s)) * (rad[j][i] + lift))
            fr.append((2 * ridge - 1) * env * (1 - 0.6 * e))
        rows.append(row)
        F.append(fr)
    # over the lip and down inside to the neck
    lip, inn = [], []
    for i, t in enumerate(ts):
        _, _, _, e = shape(t)
        q = rows[-1][i]
        c = Vector((-math.cos(t), -math.sin(t), 0))
        lip.append(q + c * lerp(0.055, 0.012, e) + Z * lerp(0.010, 0.004, e))
        inn.append(q + c * lerp(0.100, 0.018, e) - Z * lerp(0.075, 0.030, e))
    rows += [lip, inn]
    F += [[0.1] * N, [-0.9] * N]
    n = len(rows)
    for _ in range(10):  # the top line runs in one curve from the nape to the brooches
        for j in range(n - 6, n):
            k = 0.5 * min(1.0, (j - (n - 7)) / 3)
            row = rows[j]
            rows[j] = [row[0]] + [row[i].lerp((row[i - 1] + row[i + 1]) / 2, k) for i in range(1, N - 1)] + [row[-1]]
    K.push_out_head(rows, hb, 0.035, R.HEAD_C)
    # the hem turned under: the edge has a thickness and never shows a gap
    rows.insert(0, [q.lerp(o, 0.018) for q in rows[0]])
    F.insert(0, [-0.6] * N)
    return [Piece("hood_cowl", "L3_Pelerynka", "wool", "hood_cowl", cape_w, rows=rows, closed=False, fold=F,
                  inside=o)]


def clasp(under, cowl):
    """The cape's closing: two round brass brooches pin the ends of the cowl to the stole, a cord hangs between them."""
    bvh = K.grid_bvh(under + [cowl])
    pcs, ends = [], []
    mid = (len(cowl.rows) - 3) // 2
    for k, i in enumerate((0, -1)):
        q = cowl.rows[mid][i]
        n = Vector((q.x * 0.55, -0.85, 0.42)).normalized()
        p = project(bvh, q + X * math.copysign(0.012, q.x), n, 0.5) or q
        c = p + n * 0.004
        r = 0.088
        rows = G.lathe(c, n, [(r * 0.96, -0.03), (r, 0.016), (r * 0.80, 0.030), (r * 0.66, 0.016), (r * 0.40, 0.034)], 12)
        pcs.append(Piece(f"clasp_brooch_{k}", "L3_Pelerynka", "brass", "brooch", "UpperTorso", rows=rows, closed=True,
                         uvmode="norm", caps=(None, c + n * 0.042), share="brooch", inside=c - n * 0.05))
        ends.append(c + n * 0.012 + Vector((-math.copysign(r * 0.75, q.x), 0, -0.03)))
    pts = []
    for t in (0.0, 0.17, 0.34, 0.5, 0.66, 0.83, 1.0):
        q = ends[0].lerp(ends[1], t) - Z * 0.13 * (1 - (2 * t - 1) ** 2)
        h = project(bvh, q, Vector((0, -1, 0)), 1.5)
        if h is not None and 0 < t < 1:
            q.y = min(h.y - 0.026, lerp(ends[0].y, ends[1].y, t))
        pts.append(q)
    pcs.append(Piece("clasp_cord", "L3_Pelerynka", "thread", "rope", "UpperTorso", closed=True, uvmode="norm",
                     rows=G.tube_rows(pts, 0.020, 5, closed_path=False), caps=(pts[0], pts[-1]), share="cord"))
    return pcs


def around(bvh, t_deg, z, out):
    d = Vector((math.cos(math.radians(t_deg)), math.sin(math.radians(t_deg)), 0))
    h = R.ray_out(bvh, Vector((0, 0.02, z)), d)
    return (h[0] if h[0] is not None else d * 0.7 + Z * z) + d * out, d


def belt(under):
    """The novice's rope: two turns round the waist, a knot at the front left, two knotted ends."""
    bvh = K.grid_bvh(under)
    pcs, paths = [], []
    for m, (z, dz) in enumerate(((0.405, 0.012), (0.475, -0.012))):
        path = []
        for i in range(24):
            t = 90 + 360 * i / 24
            zz = z - 0.035 * max(0.0, -math.sin(math.radians(t))) + dz * math.sin(math.radians(2 * t))
            p, _ = around(bvh, t, zz, 0.022)
            path.append(p)
        rad = [Vector((p.x, p.y, 0)).length for p in path]  # taut: it bridges the hollows
        for _ in range(4):
            rad = [max(rad[i], (rad[i - 1] + rad[(i + 1) % 24]) / 2) for i in range(24)]
        for p, r in zip(path, rad):
            k = r / max(1e-6, Vector((p.x, p.y, 0)).length)
            p.x, p.y = math.copysign(min(abs(p.x * k), 0.765), p.x), p.y * k
        paths.append(path)
        pcs.append(Piece(f"rope_{m}", "L5_Pas", "thread", "rope", R.torso_w, closed=True, uvmode="norm",
                         rows=G.tube_rows(path, 0.037, 5, True), inside=Vector((0, 0, z)), share="rope"))
    path = paths[0]
    tk = -62.0
    o = R.outward(tk)
    kc = R.rope_at(path, tk) + o * 0.045 + Z * 0.03
    rows = G.lathe(kc, o, [(0.06, -0.035), (0.092, 0.0), (0.088, 0.035), (0.05, 0.062)], 8, squash=0.85)
    pcs.append(Piece("rope_knot", "L5_Pas", "thread", "rope_knot", "LowerTorso", rows=rows, closed=True,
                     caps=(kc - o * 0.04, kc + o * 0.07), uvmode="norm"))
    for m, (dt, z_end, knots) in enumerate(((-5.0, -0.72, (-0.12, -0.36, -0.60)), (7.0, -0.46, (-0.06, -0.32)))):
        pts = [kc + Vector((0, 0, -0.04))]
        for z in (0.18, 0.0, -0.2, -0.4, z_end):
            if z >= z_end:
                pts.append(R.on_skirt(tk + dt, z, 0.045 + 0.012 * m))
        pts, _ = R.resample(pts, 17 if m == 0 else 14)
        pts = pts[::-1]

        def rad(f, pts=pts, knots=knots):
            z = lerp(pts[0].z, pts[-1].z, f)
            return 0.026 + 0.028 * max(math.exp(-((z - kz) / 0.035) ** 2) for kz in knots)
        pcs.append(Piece(f"rope_end_{m}", "L5_Pas", "thread", "rope", skirt_w, closed=True, uvmode="norm",
                         rows=G.tube_rows(pts, rad, 5, closed_path=False), caps=(None, pts[-1]), share="rope_end"))
        t = R.tassel(pts[0] + Vector((0, 0, 0.01)), f"rope_tassel_{m}", "L5_Pas", skirt_w, 0.11, 0.040, 5)
        t.style = "frayed"
        t.share = "frayed"
        pcs.append(t)
    return pcs, path


def boxed(name, c, size, rot, slot, style, wt, bevel=0.0):
    v, f = G.rounded_box(c, size, max(bevel, 1e-3), rot, 1)
    return Piece(name, "L5_Pas", slot, style, wt, verts=v, faces=f, inside=c)


def belt_things(path, under):
    pcs = []
    bvh = K.grid_bvh(under)
    # the prayer bell on a thong, at the left of the back
    tb = 28.0
    wt = K.w_fixed({"LowerTorso": 0.80, "LeftUpperLeg": 0.20})
    top = R.rope_at(path, tb) + R.outward(tb) * 0.03
    bc, _ = around(bvh, tb, 0.13, 0.125)
    pcs.append(Piece("bell_thong", "L5_Pas", "leather", "thong", wt, closed=True, uvmode="norm", share="thong",
                     rows=G.tube_rows([top, (top + bc) / 2 + R.outward(tb) * 0.03, bc + Z * 0.11], 0.014, 4,
                                      closed_path=False)))
    prof = [(0.128, -0.12), (0.130, -0.10), (0.098, -0.045), (0.086, 0.02), (0.072, 0.065), (0.034, 0.090),
            (0.022, 0.115)]
    pcs.append(Piece("bell", "L5_Pas", "brass", "bell", wt, rows=G.lathe(bc, Z, prof, 10), closed=True,
                     uvmode="norm", caps=(bc - Z * 0.07, bc + Z * 0.12), inside=bc))
    b = R.bead(bc - Z * 0.125, 0.036, "bell_clapper", "L5_Pas", wt, share="buttons", style="brass")
    b.slot = "brass"
    pcs.append(b)
    # the small cloth-bound book on a strap, at the right of the back
    tb = 147.0
    wt = K.w_fixed({"LowerTorso": 0.85, "RightUpperLeg": 0.15})
    d = R.outward(tb)
    side = Vector((-d.y, d.x, 0))
    rot = Matrix((side, d, Z)).transposed() @ Matrix.Rotation(math.radians(-5), 3, Y)
    c, _ = around(bvh, tb, 0.12, 0.105)
    w, h, dep = 0.29, 0.37, 0.115
    pcs.append(boxed("book_pages", c + rot @ Vector((0.012, 0, 0)), (w - 0.02, dep - 0.03, h - 0.035), rot, "linen",
                     "pages", wt))
    for k, s in enumerate((-1, 1)):
        pcs.append(boxed(f"book_cover_{k}", c + rot @ Vector((0, s * (dep / 2 - 0.008), 0)), (w, 0.022, h), rot,
                         "linen", "book", wt, 0.006))
    pcs.append(boxed("book_spine", c + rot @ Vector((-w / 2 + 0.006, 0, 0)), (0.03, dep, h), rot, "linen", "book", wt,
                     0.009))
    pcs.append(boxed("book_clasp", c + rot @ Vector((w / 2, 0.0, 0.0)), (0.022, dep + 0.022, 0.05), rot, "brass",
                     "brass_box", wt, 0.004))
    top = R.rope_at(path, tb) + d * 0.035
    for k, s in enumerate((-0.075, 0.075)):
        a = c + rot @ Vector((s, dep / 2 + 0.012, -0.05))
        strap = [a, c + rot @ Vector((s, dep / 2 + 0.014, h / 2)), top + side * s + Z * 0.02, top + side * s - d * 0.05]
        rows = [[q - side * 0.02, q + side * 0.02] for q in strap]
        pcs.append(Piece(f"book_strap_{k}", "L5_Pas", "leather", "strap", wt, rows=rows, closed=False,
                         double={"thick": 0.012, "style": "strap", "slot": "leather", "density": 0.5},
                         inside=c - d * 0.3, share="strap"))
    # three rolls of clean bandage in a leather loop, front right
    wt = K.w_fixed({"LowerTorso": 0.80, "RightUpperLeg": 0.20})
    tops = []
    for k, tb in enumerate((-139.0, -128.0, -117.0)):
        c, d = around(bvh, tb, 0.20 - 0.012 * (k % 2), 0.075)
        r, hl = 0.068, 0.115
        rows = G.lathe(c, Z, [(r * 0.35, -hl), (r, -hl + 0.004), (r, hl - 0.004), (r * 0.35, hl)], 8)
        pcs.append(Piece(f"bandage_{k}", "L5_Pas", "linen", "bandage", wt, rows=rows, closed=True, uvmode="norm",
                         caps=(c - Z * (hl - 0.01), c + Z * (hl - 0.01)), share="bandage"))
        tops.append((c, d))
    band = []
    c0, d0 = tops[0]
    c1, d1 = tops[2]
    s0 = Vector((d0.y, -d0.x, 0))
    s1 = Vector((d1.y, -d1.x, 0))
    line = [c0 - d0 * 0.05 + s0 * 0.095, c0 + d0 * 0.055 + s0 * 0.055]
    line += [c + d * 0.080 for c, d in tops]
    line += [c1 + d1 * 0.055 - s1 * 0.055, c1 - d1 * 0.05 - s1 * 0.095]
    if (line[0] - c1).length < (line[-1] - c1).length:
        line[0], line[1] = c0 - d0 * 0.05 - s0 * 0.095, c0 + d0 * 0.055 - s0 * 0.055
        line[-2], line[-1] = c1 + d1 * 0.055 + s1 * 0.055, c1 - d1 * 0.05 + s1 * 0.095
    for z in (-0.032, 0.032):
        band.append([Vector((q.x, q.y, 0.20 + z)) for q in line])
    pcs.append(Piece("bandage_loop", "L5_Pas", "leather", "strap", wt, rows=band, closed=False,
                     double={"thick": 0.012, "style": "strap", "slot": "leather", "density": 0.5},
                     inside=Vector((0, 0, 0.2))))
    for k in (0, 2):  # hangers from the loop to the rope
        c, d = tops[k]
        p = R.rope_at(path, (-139.0, -128.0, -117.0)[k]) + d * 0.04
        s = Vector((-d.y, d.x, 0)) * 0.02
        strap = [c + d * 0.088 - Z * 0.03, c + d * 0.090 + Z * 0.10, p + Z * 0.02, p - d * 0.05 + Z * 0.02]
        pcs.append(Piece(f"bandage_hanger_{k}", "L5_Pas", "leather", "strap", wt, rows=[[q - s, q + s] for q in strap],
                         closed=False, double={"thick": 0.012, "style": "strap", "slot": "leather", "density": 0.5},
                         inside=c - d * 0.3, share="strap"))
    return pcs


def sandals():
    pcs = R.shoes()
    for p in pcs:
        p.layer = "L6_Sandaly"
        if p.name.startswith("shoe_button"):
            p.slot, p.style, p.share = "brass", "brass", "buttons"
        elif p.name.startswith("shoe_wrap"):
            p.slot, p.style, p.uvmode = "linen", "ankle_wrap", "norm"
            p.measure()
        elif p.name.startswith("shoe_strap"):
            p.style = "strap"
        else:
            p.slot, p.style = "linen", "sandal"
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# styles


def styles():
    c = cfg()
    wool = dict(weave=0.035, weave_period=0.028, diag=True, slub=0.05, mottle=0.05, relief=0.6, ridge=0.22,
                edge_light=0.03)
    linen = dict(weave=0.0, slub=0.07, mottle=0.06, relief=0.4, ridge=0.35, edge_light=0.05)
    cap = R.lay_highlight_cap(0.86)
    st = {}

    def panel(name, seams, patch, mud, knees=False):
        ly = [lay_uneven(CREAM_D, 0.22, 0.6), R.lay_linen_folds(0.36, 0.09), R.lay_sewn_seams(seams, 0.72, 1.04),
              R.lay_creases(9 if name == "back" else 5, 0.42, 3, 0.16),
              R.lay_band("bottom", 0.075, c["trim"], c["trim_l"], motif="dots", motif_col=c["trim_l"], spacing=0.05,
                         offset=0.05, lines=1, motif_size=0.16),
              R.lay_band("edges", 0.035, CREAM_D, CREAM_D, motif="dots", motif_col=TRIM, spacing=0.045, lines=0,
                         motif_size=0.2)]
        if knees:  # rubbed grey: a novice kneels a lot
            ly.append(R.lay_wear_spots([(-0.05, 0.36, 0.27)], 0.45, 23))
        if patch:
            ly.append(R.lay_patches([patch], seed=7))
        ly += [lay_mud(0.60, 0.72, mud), R.lay_hem_wear(0.5, 0.10, 7), R.lay_frayed_hem(0.035, MUD),
               R.lay_band_shadows([(0.05, 0.125)], edges=0.035), cap]
        st["robe_" + name] = dict(wool, col=CREAM, fold_amount=0.52, layers=ly)
    panel("front_L", (0.35,), None, 5, True)
    panel("front_R", (-0.35,), (-0.10, 0.74, 0.22, 0.26, -9.0, "#A89A7A"), 4, True)
    panel("back", (0.0,), (0.70, 0.46, 0.26, 0.22, 12.0, "#A89A7A"), 6)
    st["lining_robe"] = dict(col="#A99E84", weave=0.0, mottle=0.08, fold_amount=0.2, edge_light=0.0)
    st["robe_torso"] = dict(wool, col=CREAM, fold_amount=0.22, layers=[
        lay_uneven(CREAM_D, 0.2, 0.5), R.lay_linen_folds(0.30, 0.07), R.lay_sewn_seams((0.0,), 0.74, 1.04),
        R.lay_band("edges", 0.045, c["trim"], c["trim_l"], motif="dots", motif_col=c["trim_l"], spacing=0.05, lines=0,
                   motif_size=0.18), R.lay_band_shadows([], edges=0.045), cap])
    # sleeve rows: the first ~0.17 studs run inside the mouth (lining), then the trimmed edge
    st["sleeve"] = dict(wool, col=CREAM, fold_amount=0.34, layers=[
        lay_uneven(CREAM_D, 0.22, 0.5), R.lay_linen_folds(0.26, 0.08), R.lay_sewn_seams((0.0,), 0.74, 1.04),
        R.lay_creases(6, 0.3, 11, 0.14), R.lay_wear_spots([(0.0, 0.72, 0.22)], 0.25),
        R.lay_band("bottom", 0.165, SLATE, SLATE_D, motif="dots", motif_col=SLATE, lines=0, spacing=1.0),
        R.lay_band("bottom", 0.080, c["trim"], c["trim_l"], motif="dots", motif_col=c["trim_l"], spacing=0.05,
                   offset=0.175, lines=1, motif_size=0.16),
        R.lay_band_shadows([(0.175, 0.255)]), cap])
    st["cape"] = dict(wool, col=c["cape"], fold_amount=0.32, layers=[
        lay_uneven(c["cape_d"], 0.22, 0.5), R.lay_linen_folds(0.30, 0.07), R.lay_sewn_seams((-0.45, 0.45), 0.74, 1.04),
        R.lay_creases(10, 0.55, 21, 0.13), R.lay_wear_spots([(0.5, 0.55, 0.25), (-0.5, 0.55, 0.25)], 0.16),
        R.lay_band("bottom", 0.095, c["trim"], c["trim_l"], motif="dots", motif_col=c["trim_l"], spacing=0.055,
                   lines=1, motif_size=0.18),
        R.lay_band("edges", 0.055, c["trim"], c["trim_l"], motif="dots", motif_col=c["trim_l"], spacing=0.05, lines=0,
                   motif_size=0.18),
        R.lay_band_shadows([(0.0, 0.095)], edges=0.055), cap])
    st["cape_lining"] = dict(col=SLATE_D, weave=0.03, mottle=0.08, fold_amount=0.2, edge_light=0.0)
    st["hood_cowl"] = dict(wool, col=c["hood"], fold_amount=0.50, layers=[
        lay_uneven(c["hood_d"], 0.22, 0.4), R.lay_linen_folds(0.30, 0.05), R.lay_sewn_seams((0.0,), 0.62, 1.10),
        R.lay_band("top", 0.13, SLATE_D, SLATE_D, motif="dots", motif_col=SLATE_D, lines=0, spacing=1.0),
        R.lay_band("bottom", 0.075, c["hood_trim"], c["hood_trim_l"], motif="dots", motif_col=c["hood_trim_l"],
                   spacing=0.05, offset=0.02, lines=1, motif_size=0.18),
        R.lay_band_shadows([(0.02, 0.095)]), cap])
    st["stole"] = dict(wool, col=OCHRE, mottle=0.08, ridge=0.35, fold_amount=0.10, layers=[
        lay_uneven("#97743C", 0.35, 0.4), R.lay_wear_spots([(0.0, 1.45, 0.3), (0.0, -0.9, 0.3), (0.2, 0.4, 0.2)], 0.12),
        lay_stole((0,), 0), R.lay_dust(0.30, 0.16, 29)])
    st["fringe"] = dict(col=OCHRE_L, weave=0.0, mottle=0.1, edge_light=0.0, layers=[
        R.lay_lines_v(0.022, OCHRE_D, 0.009)])
    st["sun_disc"] = dict(kind="brass", col="#C49C52", patina=0.15, layers=[lay_sun_disc()], density=1.6)
    old = lay_patina(0.50)
    st["brooch"] = dict(kind="brass", col="#9A7A42", patina=0.35, layers=[old])
    st["brass"] = dict(kind="brass", col=BRASS, patina=0.35, layers=[old])
    st["brass_box"] = dict(kind="brass", col=BRASS, patina=0.35, layers=[old])
    st["bell"] = dict(kind="brass", col="#9A7A42", patina=0.35, layers=[old, R.lay_band(
        "bottom", 0.03, BRASS_D, BRASS_D, motif="dots", motif_col=BRASS_D, lines=0, spacing=1, offset=0.05)])
    st["tunic"] = dict(linen, col=SLATE, layers=[lay_uneven(SLATE_D, 0.25, 0.4), R.lay_linen_folds(0.2, 0.08),
                                                 R.lay_band("top", 0.03, SLATE_D, SLATE_L, motif="dots",
                                                            motif_col=SLATE_L, spacing=0.03, lines=0)])
    st["tunic_skirt"] = dict(linen, col=SLATE, fold_amount=0.34, layers=[
        lay_uneven(SLATE_D, 0.28, 0.5), R.lay_linen_folds(0.24, 0.10),
        R.lay_band("bottom", 0.03, SLATE_D, SLATE_L, motif="dots", motif_col=SLATE_L, spacing=0.04, offset=0.05, lines=0,
                   motif_size=0.22), lay_mud(0.26, 0.55, 8), R.lay_hem_wear(0.3, 0.12, 9),
        R.lay_frayed_hem(0.03, SLATE_D)])
    if v5():  # the band under the robe reads blue: less mud, the tunic's own colour at the hem
        st["tunic_skirt"]["layers"][3] = lay_mud(0.10, 0.30, 8)
        st["tunic_skirt"]["layers"].insert(3, lay_hem_blue("#6E7F92", 0.55))
    st["lining_tunic"] = dict(col="#566473", weave=0.0, mottle=0.08, fold_amount=0.2, edge_light=0.0)
    st["tunic_sleeve"] = dict(linen, col=SLATE, layers=[
        lay_uneven(SLATE_D, 0.28, 0.3), R.lay_linen_folds(0.16, 0.08),
        R.lay_band("bottom", 0.085, SLATE_D, SLATE_L, motif="dots", motif_col=SLATE_L, spacing=0.05, offset=0.03, lines=1,
                   motif_size=0.2), R.lay_sewn_seams((0.1,), 0.75, 1.05)])
    st["bandaged"] = dict(linen, col=SLATE, layers=[R.lay_linen_folds(0.16, 0.08),
                                                    lay_wraps(0.0, 0.62, 0.085, "#CBBF9F", 3), cap])
    st["trousers"] = dict(linen, col=SLATE_D, layers=[lay_wraps(0.0, 0.86, 0.14, LINEN, 4),
                                                      lay_crossed_thong(0.02, 0.72, 1.0), R.lay_dust(0.4, 0.3, 41)])
    st["ankle_wrap"] = dict(linen, col=LINEN, layers=[lay_wraps(0.0, 1.0, 0.13, LINEN, 3),
                                                      R.lay_dust(0.3, 0.3, 43)])
    st["sandal"] = dict(linen, col=LINEN, edge_light=0.0, layers=[lay_sandal()])
    st["strap"] = dict(kind="leather", col="#4C3524")
    st["thong"] = dict(kind="leather", col=LEATHER)
    st["rope"] = dict(col=ROPE, weave=0.0, mottle=0.08, layers=[R.lay_rope(0.075)])
    st["rope_knot"] = dict(col=ROPE, weave=0.0, mottle=0.12, layers=[R.lay_rope(0.05)])
    st["frayed"] = dict(col=ROPE, weave=0.0, mottle=0.14, layers=[R.lay_lines_v(0.015, ROPE_D, 0.006)])
    st["tassel"] = st["frayed"]
    st["pages"] = dict(col=PAGES, weave=0.0, mottle=0.05, layers=[lay_box_cells(pages_lines)])
    st["book"] = dict(linen, col="#4F5F72", slub=0.10, edge_light=0.0, layers=[lay_uneven(SLATE_D, 0.3, 0.1)])
    st["bandage"] = dict(linen, col="#DCD3BB", layers=[lay_roll_end(), cap])
    return st


# ---------------------------------------------------------------------------------------------------------------
# assembly


LAYER_NAMES = {
    "L1_Tunika": "szaroblekitna tunika (kolnierz, waskie rekawy, spod spodnicy), bandaz na lewym przedramieniu, "
                 "owijki na lydkach",
    "L2_Szata": "kremowa welniana szata z rozcieciami po bokach i rekawami 3/4",
    "L3_Pelerynka": "krotka pelerynka z ciemniejsza lamowka, kaptur udrapowany na plecach, dwie mosiezne zapinki ze sznurkiem",
    "L4_Stula": "zloto-ochrowa stula skrzyzowana na plecach, fredzle, mosiezny medalion slonca",
    "L5_Pas": "podwojny sznur z wezlami, dzwonek modlitewny, ksiega w plotnie, trzy rolki bandazy",
    "L6_Sandaly": "sandaly na owijkach, rzemienie, mosiezne guziki",
}
TITLES = {
    "v1a": "Nowicjusz v1a - stula: V z przodu, krzyz na plecach, konce do kolan z tylu; pelerynka kremowa",
    "v1b": "Nowicjusz v1b - stula: krzyz na plecach, owinieta w pasie, konce z przodu; pelerynka szaroblekitna",
    "v5": "Nowicjusz v5 - rowny blekitny rabek tuniki pod szata",
    "v4": "Nowicjusz v4 - miekki rabek w biegu, slonca na stule, konce do kolan, stary mosiadz",
    "v3": "Nowicjusz v3 - upiety kaptur, przygaszona stula z haftem, miekko rozchylony przod szaty",
    "v2": "Nowicjusz v2 - stula z v1a (konce do kolan z tylu) na szaroblekitnej pelerynce z v1b",
}


def outfit(body):
    hb = K.head_bvh(body)
    tn, rb = tunic(), robe()
    tn.append(tunic_skirt(rb[1], rb[2], rb[3], body))
    T, RB = {p.name: p for p in tn}, {p.name: p for p in rb}
    for sd, sx in (("Left", 1.0), ("Right", -1.0)):
        fr = K.pose_frames(body, ("UpperTorso", sd + "UpperArm"))
        p = RB["sleeve_" + sd]
        print("  moved", p.name, K.push_out_body(p.rows, fr, p.weights, Vector((sx, 0, 0))))
        p = T["trousers_" + sd]
        fr = K.pose_frames(body, ("LowerTorso", sd + "UpperLeg", sd + "LowerLeg"))
        print("  moved", p.name, K.push_out_body(
            p.rows, fr, p.weights, lambda q, sx=sx: Vector((q.x - sx * 0.34, q.y, 0)).normalized(), reach=0.06,
            tol=0.01))
    fr = K.pose_frames(body, ("UpperTorso", "LeftUpperArm", "RightUpperArm"))
    for p in (T["tunic_torso"], RB["robe_torso"]):
        print("  moved", p.name, K.push_out_body(p.rows, fr, p.weights,
                                                 lambda q: Vector((-math.copysign(1, q.x), 0, 0)), reach=0.08,
                                                 tol=0.01))
    torso = [T["tunic_torso"], RB["robe_torso"]]
    skirt = [RB["robe_front_L"], RB["robe_back"], RB["robe_front_R"]]
    cape = capelet(torso, [RB["sleeve_Left"], RB["sleeve_Right"]])
    cape, cape_lining = cape
    stl = stole(torso + skirt + [cape], cfg()["stole"])
    strips = [p for p in stl if p.name.startswith("stole_")]
    dressed = torso + skirt + [cape] + strips
    hd = hood([cape, T["tunic_torso"]] + strips, hb)
    rope, path = belt(torso + skirt + strips)
    pcs = tn + rb + [cape, cape_lining] + hd + clasp(dressed, hd[0]) + stl + sun_disc(strips) + rope
    pcs += belt_things(path, skirt + torso + strips) + sandals()
    return pcs


def split_quads(ob, prefixes):
    """Cuts the quads of the skirts along the same diagonal on the cloth, its lining and the tunic under it. Between
    the legs those quads twist in a stride, and with opposite diagonals the layers cut through each other."""
    cols = {p[0]: p[1] for p in prefixes}
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bm.verts.ensure_lookup_table()
    todo = []
    for name, a, b in (r.split(",") for r in ob["piece_ranges"].split(";")):
        if name in cols:
            a, b, (R_, C_) = int(a), int(b), cols[name]
            for f in bm.faces:
                if len(f.verts) == 4 and a <= f.verts[0].index < b:
                    at = {divmod((v.index - a) % (R_ * C_), C_): v for v in f.verts}
                    if len(at) == 4:
                        todo.append((f, at))
    for f, at in todo:
        js, cs = sorted({j for j, _ in at}), sorted({i for _, i in at})
        if len(cs) == 2 and cs[1] - cs[0] > 1:  # the seam of a closed ring
            cs.reverse()
        if len(js) == 2 and len(cs) == 2:
            bmesh.utils.face_split(f, at[(js[0], cs[0])], at[(js[1], cs[1])])
    bm.to_mesh(ob.data)
    bm.free()


def shaded(pcs, albedo, ao):
    """The baked AO multiplied into the colour: full on wool, soft on light linen and linings, none on small shared
    parts (their neighbours' AO would blacken them)."""
    aoa = np.where(ao < 0.999, ao, 1.0)
    near, far = np.clip(K.blur(aoa, 2.0), 0, 1), np.clip(K.blur(aoa, 3.0), 0, 1)
    out = 0.55 + 0.45 * near ** 0.9

    def cut(rect, g=4):
        x, y, w, h = [int(v) for v in rect]
        return slice(max(0, y - g), y + h + g), slice(max(0, x - g), x + w + g)
    for p in pcs:
        if p.rect_in is not None and p.double:
            out[cut(p.rect_in)] = 0.78 + 0.22 * far[cut(p.rect_in)]
        if p.share or p.name.startswith(("sun_disc", "liner_")):
            out[cut(p.rect)] = 1.0
        elif p.slot == "linen":
            out[cut(p.rect)] = 0.66 + 0.34 * far[cut(p.rect)] ** 0.8
    # AO tints warm on cream (a brown shadow, not a grey one)
    warm = np.stack([out ** 0.88, out ** 1.0, out ** 1.12], axis=-1)
    return albedo * warm


def build(variant, templates, out, args):
    global VARIANT
    VARIANT = variant
    lclib.clear()
    K.CAPE_CHAIN[:] = []
    K.CAPE_SWING.clear()
    body = cialo_b.build(templates)
    pcs = outfit(body)
    sty = styles()
    K.CFG.update({"bg": CREAM_D, "glow": [], "close_tgt": Vector((0, -0.1, 1.15)), "close_dist": 8.0,
                  "shadow_prefixes": ("rope_end", "clasp_", "bandage_", "bell"), "shadow_rims": (),
                  "receivers": ("L1_Tunika", "L2_Szata", "L3_Pelerynka"),
                  "title_roblox": f"Nowicjusz {variant} - tylko mapy Roblox (kolor, normal, MR)"})
    for p in pcs:
        p.dens = sty[p.style].get("density", 1.0)
        if p.kind == "grid" and p.uvmode == "norm" and p.H > 4 * p.W:
            p.dens *= 0.3
    for nm in ("tunic_torso", "trousers_Left", "trousers_Right"):
        next(p for p in pcs if p.name == nm).dens = 0.7
    density = G.pack(pcs, ATLAS, mode="guillotine")
    linings = {p.share: p.rect_in for p in pcs if p.share and p.rect_in is not None}
    for p in pcs:  # the pieces that share a rectangle share its lining too
        if p.share and p.double and p.rect_in is None:
            p.rect_in = linings[p.share]
    albedo, height = K.paint_atlas(pcs, sty, density)
    layers = {}
    for p in pcs:
        layers.setdefault(p.layer, []).append(p)
    os.makedirs(out, exist_ok=True)

    def path(s):
        return os.path.join(out, f"{variant}_{s}")
    Image.fromarray((np.clip(K.normal_map(height), 0, 1) * 255).astype(np.uint8), "RGB").save(path("normal.png"))
    nrm = bpy.data.images.load(path("normal.png"))
    nrm.colorspace_settings.name = "Non-Color"
    atlas = K.to_image(f"bk_{variant}_albedo", albedo)
    ao_img = bpy.data.images.new("bk_ao", ATLAS, ATLAS, alpha=False)
    ao_img.colorspace_settings.name = "Non-Color"
    mr_img = bpy.data.images.new("bk_mr", K.PROP_SIZE, K.PROP_SIZE, alpha=False)
    em_img = bpy.data.images.new("bk_em", K.PROP_SIZE, K.PROP_SIZE, alpha=False)
    mats = K.make_layer_materials(sorted(layers), atlas, mr_img, em_img, ao_img, nrm)
    objs, tris = [], {}
    for lname in sorted(layers):
        mats[lname].name = "Nowicjusz_" + lname
        ob, t = G.make_object(lname, layers[lname], ATLAS, K.SLOTS, [mats[lname]], body.arm)
        split_quads(ob, [(p.name, (len(p.rows), len(p.rows[0]))) for p in layers[lname]
                         if p.name in ("robe_front_L", "robe_front_R", "robe_back", "tunic_skirt")])
        objs.append(ob)
        tris[lname] = t
    R.flip_liners(objs, "liner_")
    total = sum(tris.values())
    print(f"[{variant}] triangles {tris} total {total}, density {density:.1f} px/stud")
    mr, _ = K.property_maps(pcs, objs)
    Image.fromarray((mr * 255).astype(np.uint8), "RGB").save(path("mr.png"))
    mr2 = bpy.data.images.load(path("mr.png"))
    mr2.colorspace_settings.name = "Non-Color"
    clip = K.check_clipping(body, objs)
    cuts = check_layers(body, objs)
    K.bake_ao(objs, ao_img, 10 if args.fast else 32)
    final = shaded(pcs, albedo, K.read_image(ao_img)[..., 0])
    final = final * (1 - K.contact_shadows(pcs, objs, density))[..., None]
    Image.fromarray((np.clip(final, 0, 1) * 255).astype(np.uint8), "RGB").save(path("atlas.png"))
    atlas2 = bpy.data.images.load(path("atlas.png"))
    for m in mats.values():
        nt = m.node_tree
        for n in list(nt.nodes):
            if n.type != "TEX_IMAGE":
                continue
            if n.image is atlas:
                n.image = atlas2
            elif n.image is mr_img:
                n.image = mr2
            elif n.image in (ao_img, em_img):
                nt.nodes.remove(n)
        nt.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 0.0
    glb = path("baza_kaplan.glb")
    bpy.ops.object.select_all(action="DESELECT")
    for ob in [o for n, o in body.parts.items() if n != "Head"] + objs + [body.arm]:
        ob.select_set(True)  # without the template head: the repo is public
    bpy.ops.export_scene.gltf(filepath=glb, export_format="GLB", use_selection=True, export_animations=False)
    rects = {r for p in pcs for r in (p.rect, p.rect_in if p.double else None) if r is not None}
    res = {
        "rzecz": "postac.baza_kaplan", "wersja": variant, "cialo": "postac.cialo_b v3",
        "trojkaty_warstwy": tris, "trojkaty_razem": total, "limity": {"stroj": 12000, "warstwa": 4000},
        "w_limicie": total <= 12000 and max(tris.values()) <= 4000, "warstwy": LAYER_NAMES,
        "tekstury": {"atlas": 1024, "normal": 1024, "mr": K.PROP_SIZE, "emisja": "brak",
                     "wykorzystanie_atlasu": round(sum(r[2] * r[3] for r in rects) / ATLAS ** 2, 3)},
        "gestosc_tekseli_px_na_stud": round(density, 1),
        "szerokosci_studs": K.silhouette_widths(objs), "szerokosci_bez_rak_studs": R.trunk_widths(objs),
        "przebicia": {
            "metoda": "wierzcholki stroju w czesci ciala glebiej niz 0.012 studa; spoczynek, chod, bieg",
            **{q: sum(v for k, v in clip.items() if k[0] == q) for q in ("rest", "walk", "run")},
            "elementy": {f"{a}:{b}>{c}": v for (a, b, c), v in sorted(clip.items(), key=lambda kv: -kv[1])}},
        "warstwa_w_warstwe": {
            "metoda": "pary przecinajacych sie trojkatow roznych czesci stroju (bez zszytych i przypietych)",
            **{q: sum(v for k, v in cuts.items() if k.startswith(q)) for q in ("rest", "walk", "run")},
            "pary": cuts},
    }
    with open(path("pomiary.json"), "w", encoding="utf-8") as fh:
        json.dump(res, fh, ensure_ascii=False, indent=2)
    print({k: res[k] for k in ("w_limicie", "szerokosci_bez_rak_studs", "tekstury")})
    if args.shots:
        if args.hair:
            hair_weapon(body, objs, path("wlosy_bron.png"))
        shots(body, path("dbg.png"), args.shots.split(","))
        return res
    if args.hair or not args.no_render:
        hair_weapon(body, objs, path("wlosy_bron.png"))
    if args.obok:
        beside(body, objs, args.obok.split(","), path("obok.png"))
        for ob in [q for q in bpy.data.objects if q.type in ("LIGHT", "CAMERA")]:
            bpy.data.objects.remove(ob, do_unlink=True)
    if not args.no_render:
        K.sheet_render(body, out, f"{variant}_widoki.png", TITLES[variant])
        K.closeup_render(out, f"{variant}_zblizenie.png")
        closeup_back(out, path("zblizenie.png"))
        K.player_render(body, out, f"{variant}_kamera_gracza.png", 160.0, "kamera gracza: zza plecow, 35 st., 35 studow")
        K.player_render(body, out, f"{variant}_kamera_przod.png", -30.0, "kamera gracza: z przodu, 35 st., 35 studow")
        K.roblox_render(body, out, mats, f"{variant}_roblox_mapy.png")
    return res


def check_layers(body, objs):
    """Cloth through cloth: pairs of pieces whose triangles cut each other in the rest, the walk and the run (pieces
    sewn or pinned together on purpose are left out)."""
    big = ("tunic_torso", "tunic_skirt", "robe_torso", "robe_front_L", "robe_front_R", "robe_back", "sleeve_", "cape",
           "hood_cowl", "stole_", "sun_disc", "trousers_", "tunic_sleeve_")
    sewn = ({"robe_front_L", "robe_front_R"}, {"robe_torso", "robe_back"}, {"robe_torso", "robe_front_L"},
            {"robe_torso", "robe_front_R"}, {"stole_Left", "sun_disc"}, {"stole_Right", "sun_disc"},
            {"robe_torso", "sleeve_Left"}, {"robe_torso", "sleeve_Right"})
    out = {}
    for pose in ("rest", "walk", "run"):
        K.set_pose(body, pose)
        dg = bpy.context.evaluated_depsgraph_get()
        trees, centre = {}, {}
        for ob in objs:
            ev = ob.evaluated_get(dg)
            me = ev.to_mesh()
            vs = [ev.matrix_world @ v.co for v in me.vertices]
            polys = [tuple(p.vertices) for p in me.polygons]
            for name, a, b in (r.split(",") for r in ob["piece_ranges"].split(";")):
                if name.startswith(big):
                    fs = [f for f in polys if int(a) <= f[0] < int(b)]
                    trees[name] = K.BVHTree.FromPolygons(vs, fs)
                    centre[name] = [sum((vs[k] for k in f), Vector()) / len(f) for f in fs]
            ev.to_mesh_clear()
        names = sorted(trees)
        for i, a in enumerate(names):
            for b in names[i + 1:]:
                if {a, b} not in sewn:
                    hits = trees[a].overlap(trees[b])
                    n = len(hits)
                    if os.environ.get("BK_CUTS") and pose == "rest" and n:
                        print("    ", a, b, sorted({tuple(round(q, 2) for q in centre[a][f]) for f, _ in hits}))
                    if n:
                        out[f"{pose}:{a}x{b}"] = n
    K.set_pose(body, "rest")
    print("  LAYERS", sum(out.values()), dict(sorted(out.items(), key=lambda kv: -kv[1])))
    return out


SHOTS = {  # pose, yaw, centre z, ortho scale, pitch (z of the view direction)
    "front": ("rest", 0, 0.45, 5.8, 0.18), "three": ("rest", -35, 0.45, 5.8, 0.18), "side": ("rest", -90, 0.45, 5.8, 0.18),
    "back": ("rest", 180, 0.45, 5.8, 0.18), "back3": ("rest", 150, 0.45, 5.8, 0.18), "back4": ("rest", 210, 0.45, 5.8, 0.18),
    "runf": ("run", -30, 0.45, 5.8, 0.18), "runs": ("run", -90, 0.45, 5.8, 0.18), "runb": ("run", 160, 0.45, 5.8, 0.18),
    "runb2": ("run", 200, 0.45, 5.8, 0.18), "walkb": ("walk", 160, 0.45, 5.8, 0.18),
    "zback": ("rest", 165, 1.2, 2.9, 0.25), "zfront": ("rest", -20, 1.2, 2.9, 0.2), "zbelt": ("rest", 25, 0.1, 2.6, 0.2),
    "zbeltb": ("rest", 155, 0.1, 2.6, 0.2), "zbeltb2": ("rest", 215, 0.1, 2.6, 0.2), "zfeet": ("rest", -35, -1.6, 1.9, 0.3),
    "run1": ("run", 0, -0.55, 3.0, 0.18), "run2": ("run", -90, -0.55, 3.0, 0.18), "run3": ("run", 90, -0.55, 3.0, 0.18),
    "walk0": ("walk", 0, -0.35, 1.3, 0.18), "run0": ("run", -60, -0.35, 1.6, 0.18),
    "zsh": ("rest", 150, 1.45, 1.9, 0.45), "zsh2": ("rest", -35, 1.45, 1.9, 0.35),
    "zhem": ("rest", 0, -1.2, 1.8, 0.18), "zhemb": ("rest", 180, -1.2, 1.8, 0.18),
    "run4": ("run", -90, -1.3, 1.9, 0.18), "run5": ("run", -50, -1.3, 1.9, 0.18),
    "zwalkb": ("walk", 180, -0.3, 2.2, 0.18), "zrunb": ("run", 180, -0.3, 2.2, 0.18),
    "walk1": ("walk", 0, -0.55, 3.0, 0.18), "zneck": ("rest", 0, 1.5, 2.0, 0.18), "zneck2": ("rest", -50, 1.6, 2.0, 0.35),
    "zhood": ("rest", 180, 1.45, 2.2, 0.35), "zhood2": ("rest", 130, 1.45, 2.2, 0.35),
    "pcam": ("walk", 160, 0.45, 5.8, 0.70),
}


def shots(body, path, names):
    cam = K.setup_scene((480, 580), 20)
    ims = []
    for nm in names:
        pose, yaw, cz, osc, pitch = SHOTS[nm]
        K.set_pose(body, pose)
        cam.data.ortho_scale = osc
        y = math.radians(yaw)
        d = Vector((math.sin(y), -math.cos(y), pitch)).normalized()
        cam.location = Vector((0, 0, cz)) + d * 12
        cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
        ims.append(K.label(K.render_to(path + ".t.png"), nm))
    K.set_pose(body, "rest")
    w, h = ims[0].size
    sheet = Image.new("RGB", (w * min(4, len(ims)), h * ((len(ims) + 3) // 4)))
    for i, im in enumerate(ims):
        sheet.paste(im, ((i % 4) * w, (i // 4) * h))
    sheet.save(path)


def closeup_back(out, path):
    """The close-up gets its second half: the back, where the outfit's signature is."""
    front = Image.open(path).convert("RGB")
    cam = bpy.context.scene.camera
    tgt = Vector((0, 0.1, 1.05))
    y = math.radians(157.0)
    d = Vector((math.sin(y), -math.cos(y), 0.22)).normalized()
    cam.location = tgt + d * 8.0
    cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    back = K.render_to(path + ".t.png")
    sheet = Image.new("RGB", (front.width * 2, front.height))
    sheet.paste(front, (0, 0))
    sheet.paste(back, (front.width, 0))
    sheet.save(path)


def beside(body, objs, others, path):
    """The comparison board: today's kit (label=png with {v} for przod / tyl, from tools/icons/outfit_icons.py), this
    outfit, another outfit of the class (label=GLB on the same body), from the front and from the back."""
    cam = K.setup_scene((520, 640), 28)
    cam.data.ortho_scale = 6.3
    head = body.parts["Head"]

    def views():
        out = []
        for yaw in (-30.0, 150.0):
            y = math.radians(yaw)
            d = Vector((math.sin(y), -math.cos(y), 0.18)).normalized()
            cam.location = Vector((0, 0, 0.65)) + d * 12
            cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
            out.append(K.render_to(path + ".t.png"))
        return out
    cols = [("Nowicjusz (nowy)", views())]
    for item in others:
        name, src = item.split("=", 1)
        if src.endswith(".png"):
            ims = []
            for v, ref in zip(("przod", "tyl"), cols[0][1]):
                im = Image.open(src.replace("{v}", v)).convert("RGBA")
                im = im.crop(im.getbbox())
                k = 0.80 * ref.height / im.height
                im = im.resize((int(im.width * k), int(im.height * k)), Image.LANCZOS)
                bg = Image.new("RGB", ref.size, ref.getpixel((5, 5)))
                bg.paste(im, ((bg.width - im.width) // 2, int(0.90 * bg.height) - im.height), im)
                ims.append(bg)
        else:
            shown = [ob for ob in list(body.parts.values()) + objs if ob is not head]
            for ob in shown:
                ob.hide_render = True
            had = set(bpy.data.objects)
            bpy.ops.import_scene.gltf(filepath=src)
            new = [ob for ob in bpy.data.objects if ob not in had]
            for ob in new:
                if ob.type == "MESH" and ob.name.startswith("Icosphere"):
                    ob.hide_render = True
            ims = views()
            for ob in new:
                bpy.data.objects.remove(ob, do_unlink=True)
            for ob in shown:
                ob.hide_render = False
        cols.append((name, ims))
    cols.insert(0, cols.pop(1))
    w, h = cols[0][1][0].size
    sheet = Image.new("RGB", (w * len(cols), h * 2 + 34), (34, 38, 48))
    for i, (name, ims) in enumerate(cols):
        ImageDraw.Draw(sheet).text((i * w + 10, 10), name, fill=(230, 226, 214))
        for j, im in enumerate(ims):
            sheet.paste(im, (i * w, 34 + j * h))
    sheet.save(path)


def hair_weapon(body, objs, path):
    """Room for long hair and a weapon: plain solids of the game's sizes (Data/WeaponLooks: mace 2.65, staff 5.8 studs)
    behind the outfit, seen from the back and the side; returns how many triangles of each layer they cut."""
    dg = bpy.context.evaluated_depsgraph_get()
    trees = {}
    for ob in objs:
        me = ob.evaluated_get(dg).to_mesh()
        trees[ob.name] = K.BVHTree.FromPolygons([ob.matrix_world @ v.co for v in me.vertices],
                                                [tuple(p.vertices) for p in me.polygons])
        ob.evaluated_get(dg).to_mesh_clear()

    def back(x, z, r=0.10):
        """How far back the clothes reach round (x, z)."""
        ys = [h[0].y for t in trees.values() for dx in (-r, 0, r) for dz in (-r, 0, r)
              for h in [t.ray_cast(Vector((x + dx, 3, z + dz)), Vector((0, -1, 0)), 3.0)] if h[0] is not None]
        return max(ys, default=0.45)

    def solid(name, v, f, col, rough=0.7, metal=0.0):
        me = bpy.data.meshes.new(name)
        me.from_pydata([tuple(q) for q in v], [], f)
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(me)
        bm.free()
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        b = m.node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = (*[c ** 2.2 for c in P.hexf(col)], 1)
        b.inputs["Roughness"].default_value, b.inputs["Metallic"].default_value = rough, metal
        me.materials.append(m)
        ob = bpy.data.objects.new(name, me)
        for q in me.polygons:
            q.use_smooth = True
        me.set_sharp_from_angle(angle=math.radians(40))
        bpy.context.scene.collection.objects.link(ob)
        return ob

    def grid(rows, closed=True):
        C = len(rows[0])
        f = [(j * C + i, j * C + (i + 1) % C, (j + 1) * C + (i + 1) % C, (j + 1) * C + i)
             for j in range(len(rows) - 1) for i in range(C)]
        return [q for r in rows for q in r], f + [tuple(range(C)), tuple(range((len(rows) - 1) * C, len(rows) * C))]
    head = body.parts["Head"]
    pts = [head.matrix_world @ v.co for v in head.data.vertices]
    top, wx, wy = max(q.z for q in pts), max(q.x for q in pts), max(q.y for q in pts)
    hair = []
    cap = [G.ring(Vector((0, 0.10, z)), wx * k + 0.07, wy * k + 0.03, 4.0, 24)
           for z, k in ((top - 0.42, 1.0), (top - 0.18, 1.0), (top + 0.02, 0.92), (top + 0.09, 0.70))]
    hair.append(solid("hair_cap", *grid(cap), "#5B3B26"))
    tail = []
    for z in (0.98, 1.10, 1.30, 1.50, 1.70, 1.90, 2.15, 2.45, top - 0.10):
        half = interp(z, [0.98, 1.10, 1.6, 2.1, top], [0.20, 0.34, 0.46, wx + 0.02, wx + 0.04])
        y0 = max([back(x, z) for x in (-half * 0.7, 0.0, half * 0.7)] + [wy - 0.02 if z > 1.95 else 0.0]) + 0.015
        th = 0.13 if z > 1.05 else 0.06
        tail.append(G.ring(Vector((0, y0 + th, z)), half, th, 3.0, 20))
    hair.append(solid("hair_long", *grid(tail), "#5B3B26"))

    def weapon(name, length, tilt, zc, parts):
        """parts = (from, to along the shaft, radius, sides, colour, metal); lies on whatever is the farthest back."""
        d = Vector((math.sin(math.radians(tilt)), 0, math.cos(math.radians(tilt))))
        y, big = 0.0, max(p[2] for p in parts)
        for k in range(25):
            q = Vector((0, 0, zc)) + d * (k / 24 - 0.5) * length
            y = max(y, back(q.x, q.z, 0.06) if q.z < 1.95 else 0.0)
            if (k / 24) * length > parts[-1][0] - 0.65:
                y = max(y, (back(q.x, q.z, big) if q.z < 1.95 else 0.0) + big - 0.06)
        c = Vector((0, y + 0.075, zc)) - d * length / 2
        return [solid(f"{name}_{k}", *grid(G.lathe(c, d, [(r * 0.8, a), (r, a + 0.03), (r, b - 0.03), (r * 0.8, b)], n)),
                      col, 0.4 if metal else 0.7, metal) for k, (a, b, r, n, col, metal) in enumerate(parts)]
    mace = weapon("mace", 2.65, 38.0, 0.62, [(0.0, 2.1, 0.055, 8, "#5A3F2A", 0.0), (0.0, 0.10, 0.085, 8, "#8C9298", 1.0),
                                             (1.95, 2.55, 0.20, 6, "#8C9298", 1.0), (2.50, 2.65, 0.09, 6, "#8C9298", 1.0)])
    staff = weapon("staff", 5.8, 28.0, 0.75, [(0.0, 5.45, 0.06, 8, "#6B4A2C", 0.0), (5.30, 5.80, 0.16, 8, "#B08A4A", 1.0)])
    cuts = {}
    for ob in hair + mace + staff:
        t = K.BVHTree.FromPolygons([v.co for v in ob.data.vertices], [tuple(p.vertices) for p in ob.data.polygons])
        for nm, tr in trees.items():
            n = len(t.overlap(tr))
            if n:
                cuts[f"{ob.name}x{nm}"] = n
    print("  HAIR/WEAPON", cuts)
    cam = K.setup_scene((420, 620), 28)
    cam.data.ortho_scale = 6.9
    ims = []
    for text, shown, hidden in (("buzdygan 2,65 + dlugie wlosy", mace, staff), ("kostur 5,8 + dlugie wlosy", staff, mace)):
        for ob in shown + hidden:
            ob.hide_render = ob in hidden
        for name, yaw in (("tyl", 180.0), ("bok", 90.0)):
            y = math.radians(yaw)
            d = Vector((math.sin(y), -math.cos(y), 0.18)).normalized()
            cam.location = Vector((0, 0, 0.65)) + d * 12
            cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
            ims.append(K.label(K.render_to(path + ".t.png"), f"{name}: {text}"))
    w, h = ims[0].size
    sheet = Image.new("RGB", (w * 4, h))
    for i, im in enumerate(ims):
        sheet.paste(im, (i * w, 0))
    sheet.save(path)
    for ob in hair + mace + staff + [q for q in bpy.data.objects if q.type in ("LIGHT", "CAMERA")]:
        bpy.data.objects.remove(ob, do_unlink=True)
    return cuts


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--templates", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--variant", default="v5", choices=sorted(CFG))
    ap.add_argument("--no-render", action="store_true")
    ap.add_argument("--fast", action="store_true")
    ap.add_argument("--shots")
    ap.add_argument("--obok")
    ap.add_argument("--hair", action="store_true")
    args = ap.parse_args()
    build(args.variant, args.templates.rstrip("/") + "/", args.out, args)


if __name__ == "__main__":
    main()
