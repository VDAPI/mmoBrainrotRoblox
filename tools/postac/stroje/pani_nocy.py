"""Outfit "Pani Nocy" (postac.pani_nocy): the lady of an old castle by night, a woman's skin for every class, the pair of
"Wladca Nocy" (wladca_nocy.py: the same black cloth, the same carmine and garnet; her metal is silver, his gold). Modelled and
skinned on body B v3 (tools/postac/cialo_b.py), seen and judged on the woman's figure (cialo_k.Warp "k3").

Signature (from the player's camera, behind and above): a cloak cut like two folded bat's wings. Out of a silver rose window
between the shoulder blades the wing's ribs run down like the stonework of a gothic window, and between them stand tall lancets of
carmine glass; the hem ends in silver points, short in the middle and long at the sides. His collar is a wide V over the
shoulders; her outline is the other way round: narrow above, wide below.

Layers (one 1024 atlas):
  L1_Spod      dark hose, the lace yoke
  L2_Gorset    the fitted brocade bodice with silver boning, the laced carmine stomacher, the sleeves (lace below the elbow), the bells
  L3_Spodnica  a carmine underskirt with a lace flounce, over it a black skirt with an arcade on the hem, both open in front
  L4_Plaszcz   the cloak, its silver points, the rose window
  L5_Kolnierz  the low lace collar with its silver bones (UpperTorso only: rigid)
  L6_Buty      laced boots, lace gloves
  L7_Ozdoby    choker with a garnet, silver roses and their chain, the chain belt, his old gold keys, the hand mirror

Cloth does not swing in the game: there are no cape bones. The skirts are two halves that go with the thighs (drop_w). The cloak
is a board with the torso in its upper 60 % and takes half a thigh's swing below, one wing sewn to the other (cloak_w); its hem
is short behind the legs, so a kicked heel passes under it, and long beside them, where no leg comes.

Versions: v3, the present one. v1a (two wings), v1b (one cloth, a single great window), v2 (v1a developed): commit 87c21220f.

CLI: GLOWA_LIB=<scipy> /tmp/bpyenv/bin/python -I tools/postac/stroje/pani_nocy.py --templates DIR --out DIR --variant v3
     [--shots front,back,...] [--cam] [--layers] [--only widoki,...] [--no-render] [--lord v3_wladca_nocy.glb]
"""

import json
import math
import os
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
import pani_nocy_kit as KP  # noqa: E402
import pani_nocy_paint as T  # noqa: E402
import uczen_akademii as U  # noqa: E402
import wedrowiec as W  # noqa: E402
import wladca_nocy as M  # noqa: E402
import wladca_nocy_kit as Q  # noqa: E402
from uczen_akademii import G, K, Piece, X, Y, Z, interp, lerp, ss, torso_w  # noqa: E402
from wladca_nocy import mirror  # noqa: E402
from wladca_nocy_kit import stud, tube  # noqa: E402

ATLAS = K.ATLAS
VARIANT = "v3"
for _s, _q in (("silver", (0.40, 0.72, 0.0, 0.0)), ("gold", (0.46, 0.66, 0.0, 0.0)), ("mirror", (0.12, 0.85, 0.0, 0.0)), ("velvetc", (0.88, 0.0, 0.0, 0.0)),
               ("leather", (0.50, 0.0, 0.0, 0.0)), ("glass", (0.30, 0.0, 0.0, 0.0)), ("silk", (0.62, 0.0, 0.0, 0.0)), ("linen", (0.90, 0.0, 0.0, 0.0))):
    if _s not in K.SLOTS:
        K.SLOTS.append(_s)
    K.SLOT_PROPS[_s] = _q


def pal():
    return {"main": T.black(), "main_d": T.BLACK_D, "main_l": T.BLACK_L, "thread": T.SILVER, "acc": T.RED, "acc_d": T.RED_D, "acc_l": T.RED_L}


U.pal = W.pal = pal
FIX = U.w_fixed
CHEST = FIX({"UpperTorso": 1.0})

# points: how low every rib ends, from the middle to the free edge; arch: how high the cloth between two is cut; tops: where the windows end; hc: the collar
CFG = dict(points=[-0.80, -0.90, -1.86, -1.64], arch=[0.16, 0.50, 0.28], ribs=[0.0, 0.33, 0.69, 1.0], tops=[0.80, 0.74, 0.46],
           hc=([0, 0.44, 0.52, 0.70, 0.84, 1.0], [0.085, 0.085, 0.34, 0.72, 0.60, 0.24]))


def cfg():
    return CFG


def rad(q):
    return Vector((q.x, q.y, 0)).normalized()


def fit(body, p, parts, out_dir, reach, tol, poses=KP.POSES):
    wt = p.weights if callable(p.weights) else FIX({p.weights: 1.0})
    n = K.push_out_body(p.rows, K.pose_frames(body, parts, poses), wt, out_dir, reach=reach, tol=tol)
    p.measure()
    if n:
        print(f"  {p.name}: points moved", n)


# ---------------------------------------------------------------------------------------------------------------
# the weights of everything that hangs


FAR = -0.86
LO = 0.30  # how much of the calf's turn the cloth takes: the thigh already lifts what hangs behind it


def drop_w(p):
    """The torso, from the hips down the thigh of the side it hangs on, from the knee the calf: the cloth is lifted by the
    heel instead of being run through by it."""
    z = p.z
    up = ss(0.32, 0.64, z)
    far = ss(0.10, 0.60, p.y)  # what hangs farther behind the hip swings up more: a longer way from the hips to the thigh, no fold
    leg = (1 - up) * ss(lerp(0.02, 0.26, far), lerp(-0.52, FAR, far), z)
    lo = LO * ss(-0.60, -1.60, z)
    w = {"UpperTorso": up, "LowerTorso": 1 - up - leg}
    s = "Left" if p.x >= 0 else "Right"
    w[s + "UpperLeg"], w[s + "LowerLeg"] = leg * (1 - lo), leg * lo
    return {b: v for b, v in w.items() if v > 1e-4}


def left_w(p):
    """drop_w for the left half: the seam in the middle belongs to it."""
    return drop_w(Vector((max(p.x, 0.0), p.y, p.z)))


LIFT = 0.55  # how much of a thigh's swing the cloak takes behind the leg
SIDE = 0.12  # and beside it, where no leg comes: the long points hang from the torso
SX = (0.56, 0.90)
TOP = 0.05
MID = 0.10  # half the strip in the middle where the cloth goes over from one thigh to the other: the halves stay closed there


def cloak_w(p):
    """The cloak: a board with the torso for the upper 60 %, below it half of what a thigh swings."""
    up = ss(0.32, 0.64, p.z)
    side = ss(SX[0], SX[1], abs(p.x))
    leg = lerp(LIFT, SIDE, side) * ss(lerp(TOP, -0.40, side), -0.80, p.z)
    k = ss(-MID, MID, p.x)
    w = {"UpperTorso": up, "LowerTorso": 1 - up - leg, "LeftUpperLeg": leg * k, "RightUpperLeg": leg * (1 - k)}
    return {b: v for b, v in w.items() if v > 1e-4}


# ---------------------------------------------------------------------------------------------------------------
# L1, L2


NECK = 1.50  # the bodice's edge; lace over it


def under():
    pcs = M.legs()
    for p in pcs:
        p.layer, p.style = "L1_Spod", "trousers_seat" if p.name.endswith("seat") else "trousers"
        p.name = p.name.replace("trousers", "hose")
        p.share = p.name
        p.slot = "linen"
    rows = []
    for z, out in ((NECK - 0.06, 0.012), (NECK + 0.06, 0.014), (1.64, 0.012), (1.74, 0.010), (1.82, 0.004), (1.875, -0.03)):
        rows.append([M.on_torso(90 + 360 * i / 20, z, out) for i in range(20)])
    pcs.append(Piece("yoke", "L1_Spod", "linen", "yoke", "UpperTorso", rows=rows, closed=True, inside=Vector((0, 0, 1.6))))
    return pcs


BZ = [0.32, 0.42, 0.54, 0.68, 0.84, 1.02, 1.20, 1.36, NECK]
BA = [0.705, 0.678, 0.660, 0.668, 0.720, 0.800, 0.868, 0.905, 0.912]
BB = [0.470, 0.448, 0.430, 0.428, 0.446, 0.476, 0.494, 0.494, 0.484]


def bodice_pt(t, z, out=0.0):
    zz = max(0.32, min(NECK, z))
    a, b = interp(zz, BZ, BA), interp(zz, BZ, BB)
    x, y = G.se(math.radians(t), a + out, b + out, 2.4)
    return Vector((x, y - 0.012 * ss(0.7, 1.1, z), z))


def basque(t):
    """The bodice's lower edge: a long point in front, a small one behind."""
    s = -math.sin(math.radians(t))
    return 0.300 - 0.30 * max(0.0, s) ** 7 - 0.10 * max(0.0, -s) ** 9


def bodice(body):
    L, C = "L2_Gorset", 28
    rows = []
    for j, v in enumerate((0.0, 0.07, 0.17, 0.30, 0.44, 0.58, 0.72, 0.86, 1.0)):
        row = []
        for i in range(C):
            t = 90 + 360 * i / C
            low, top = basque(t), NECK + 0.035 * abs(math.cos(math.radians(t))) - 0.050 * max(0.0, -math.sin(math.radians(t))) ** 8
            z = lerp(low, top, v)
            row.append(bodice_pt(t, z, 0.022 + 0.050 * ss(0.36, 0.05, z)))
        rows.append(row)
    pcs = [Piece("bodice", L, "velvetc", "bodice", torso_w, rows=rows, closed=True, inside=Vector((0, 0, 0.9)))]
    rows = []
    for z, w in ((0.035, 0.020), (0.16, 0.080), (0.36, 0.105), (0.60, 0.115), (0.86, 0.145), (1.12, 0.190), (1.34, 0.225), (1.445, 0.225)):
        rows.append([bodice_pt(-90 + s * math.degrees(math.asin(min(1.0, w / 0.68))) * (1 + 0.12 * abs(s)), z - 0.05 * (z > 1.4) * (1 - abs(s)), 0.045 + 0.050 * ss(0.36, 0.05, z) + 0.004 * abs(s)) for s in (-1, -0.5, 0, 0.5, 1)])
    pcs.append(Piece("stomacher", L, "silk", "stomacher", torso_w, rows=rows, closed=False, inside=Vector((0, 0.2, 0.9)), double={"thick": 0.026, "rim_only": True, "style": "stomacher"}))
    return pcs


SLEEVE = [(0.115, 0.196), (0.30, 0.206), (0.48, 0.220), (0.62, 0.236), (0.74, 0.250), (0.87, 0.250), (1.04, 0.262), (1.20, 0.280), (1.32, 0.292)]


def sleeves():
    L = "L2_Gorset"
    c = [U.sleeve_centre(1.0, z) for z, _ in SLEEVE]
    amps = [0.0, 0.004, 0.006, 0.010, 0.012, 0.010, 0.010, 0.012, 0.014]
    rows = [G.ring(cc, min(q, 0.226 + 0.056 * ss(0.8, 1.05, z)), q, 2.1, 12) for cc, (z, q) in zip(c, SLEEVE)]
    for z in (1.45, 1.57, 1.66, 1.715):  # gathered a little over the shoulder
        e = math.sqrt(max(0.0, 1.0 - ((z - 1.36) / 0.40) ** 2))
        outer, inner = 0.875 + 0.300 * e, interp(z, [1.45, 1.57, 1.66, 1.715], [0.80, 0.785, 0.745, 0.70])
        cc = Vector(((outer + inner) / 2, 0.0, z))
        rows.append(G.ring(cc, (outer - inner) / 2, 0.285 * e, 2.1, 12))
        c.append(cc)
        amps.append(0.014 if z < 1.68 else 0.0)
    rows, F = K.fold_rows(rows, c, amps, 6, phase=1.0)
    p = Piece("sleeve_Left", L, "velvetc", "sleeve", K.w_arm("Left"), rows=rows, closed=True, fold=F, caps=(None, Vector((0.81, 0, 1.74))))
    return [p, mirror(p)]


def bells():
    """Long bells from the elbow: narrow in front of the wrist, falling to the middle of the thigh behind it; flat towards the hip."""
    C, rows, F = 16, [], []
    c0 = U.sleeve_centre(1.0, 0.5)
    for v in (0.0, 0.10, 0.28, 0.50, 0.72, 0.90, 1.0):
        row, f2 = [], []
        for i in range(C):
            t = 2 * math.pi * i / C
            back = 0.5 + 0.5 * math.sin(t)
            low = lerp(0.265, -0.26, back ** 1.5) + 0.16 * max(0.0, -math.cos(t)) ** 2
            z = lerp(low, 0.90, v)
            open_ = (1 - v) ** 1.25
            f = math.cos(5 * t + 0.6) * (0.35 + 0.65 * back)
            a = lerp(0.258, 0.330, open_) + 0.020 * open_ * f
            b = lerp(0.266, 0.290 + 0.075 * back, open_) + 0.020 * open_ * f
            x, y = G.se(t, a, b, 2.1)
            q = Vector((c0.x + x + 0.030 * open_, y + 0.05 * open_, z))
            q.x = max(q.x, 0.752)
            row.append(q)
            f2.append(f * open_)
        rows.append(row)
        F.append(f2)
    p = Piece("bell_Left", "L2_Gorset", "velvetc", "bell", FIX({"LeftLowerArm": 1.0}), rows=rows, closed=True, fold=F, inside=Vector((c0.x, 0, 0.4)),
              double={"thick": 0.020, "style": "bell_lining", "slot": "silk", "density": 0.5})
    p.weights = lambda q: (lambda k: {"LeftUpperArm": k, "LeftLowerArm": 1 - k})(ss(0.62, 0.98, q.z))
    rows = [G.ring(U.sleeve_centre(1.0, z), 0.262 + d, 0.272 + d, 2.1, 12) for z, d in ((0.870, 0.0), (0.880, 0.024), (0.935, 0.026), (0.945, 0.002))]
    for row in rows:
        for q in row:
            q.x = max(q.x, 0.752)
    b = Piece("band_Left", "L2_Gorset", "silver", "silver", p.weights, rows=rows, closed=True, inside=U.sleeve_centre(1.0, 0.90))
    return [p, mirror(p), b, mirror(b)]


# ---------------------------------------------------------------------------------------------------------------
# L3 the skirts

SZ = [-1.60, -1.20, -0.85, -0.50, -0.20, 0.05, 0.25, 0.42]
SA = [1.060, 0.985, 0.905, 0.810, 0.740, 0.706, 0.694, 0.668]
SB = [0.900, 0.850, 0.785, 0.700, 0.610, 0.540, 0.490, 0.440]


SF = [0.80, 0.80, 0.82, 0.88, 0.94, 1.0, 1.0, 1.0]  # behind


UP = (0.42, 0.42)  # how much shorter behind, from where round her


def skirt_fold(u, z):
    ph = 2 * math.pi * 4.0 * (u + 0.045 * math.sin(u * 8.0)) + 0.4 * z + 0.5
    return 0.82 * math.cos(ph) + 0.18 * math.cos(2.1 * ph + 0.8)


def skirt_pt(u, z, out, front):
    t = lerp(front, 90.0, u)
    a, b = interp(z, SZ, SA), interp(z, SZ, SB)
    k = 0.052 * ss(0.20, -0.9, z) * skirt_fold(u, z) * ss(1.0, 0.86, u)
    x, y = G.se(math.radians(t), a + k + out, b + k + out, 2.3)
    if y > 0:  # flatter behind: there it goes up with a thigh under a cloak that does not
        y *= interp(z, SZ, SF)
    lim = 0.648 + out * 0.6  # the hands hang here
    h = ss(0.66, 0.40, abs(y)) * ss(-0.66, -0.40, z)
    if x > lim:
        x -= (x - lim) * h
    return Vector((max(x, 0.020), y, z))


def skirts():
    pcs = []
    for name, hem, out, zf, style, slot in (("under_Left", lambda u: -1.12 - 0.20 * ss(0.0, 0.55, u) + UP[0] * ss(UP[1], 0.95, u), 0.0, ((-1.4, -74.0), (0.3, -88.0)), "under", "silk"),
                                            ("skirt_Left", lambda u: -0.84 - 0.32 * ss(0.0, 0.6, u) + (UP[0] + 0.04) * ss(UP[1], 0.95, u), 0.046, ((-1.4, -44.0), (0.3, -88.0)), "skirt", "velvetc")):
        C, rows, F = 15, [], []
        for v in (0.0, 0.14, 0.30, 0.48, 0.66, 0.83, 1.0):
            row, f2 = [], []
            for i in range(C):
                u = i / (C - 1)
                z = lerp(hem(u), 0.34, v)
                fr = lerp(zf[1][1], zf[0][1], ss(0.36, -1.35, z) ** 0.9)
                row.append(skirt_pt(u, z, out, fr))
                f2.append(skirt_fold(u, z) * ss(0.3, -0.5, z))
            rows.append(row)
            F.append(f2)
        dbl = {"thick": 0.018, "style": "skirt_lining", "slot": "silk", "density": 0.35} if style == "skirt" else {"thick": 0.012, "style": "under", "slot": "silk", "rim_only": True}
        pcs.append(Piece(name, "L3_Spodnica", slot, style, left_w, rows=rows, closed=False, fold=F, inside=Vector((0.2, 0, -0.4)), double=dbl))
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# L4 the cloak: two folded wings (drawn in the woman's space)

CV = [0.0, 0.035, 0.09, 0.17, 0.26, 0.35, 0.44, 0.53, 0.62, 0.71, 0.80, 0.88, 0.95, 1.0]
SEG = 7
CZ = [-1.95, -1.50, -1.05, -0.60, -0.25, 0.10, 0.45, 0.80, 1.15, 1.40, 1.58, 1.70, 1.79]
CW = [1.450, 1.350, 1.120, 0.820, 0.640, 0.600, 0.590, 0.620, 0.720, 0.800, 0.780, 0.700, 0.580]
CYM = [1.180, 1.080, 0.950, 0.820, 0.690, 0.610, 0.565, 0.580, 0.600, 0.590, 0.550, 0.500, 0.440]  # y in the middle
CYE = [0.700, 0.660, 0.620, 0.570, 0.520, 0.480, 0.440, 0.420, 0.400, 0.330, 0.220, 0.120, 0.060]  # y at the free edge


def soft(z, ys):
    return sum(interp(z + d, CZ, ys) for d in (-0.10, -0.05, 0.0, 0.05, 0.10)) / 5


def cloak(body, sk):
    c = cfg()
    ribs, n = c["ribs"], len(c["ribs"]) - 1
    seg = SEG
    N, rows, F = n * seg + 1, [], []
    tree = K.grid_bvh(sk)
    for v in CV:
        row, f2 = [], []
        for i in range(N):
            k = min(i // seg, n - 1)
            s = (i - k * seg) / seg
            u = lerp(ribs[k], ribs[k + 1], s)
            z = lerp(lerp(c["points"][k], c["points"][k + 1], s) + c["arch"][k] * (1 - abs(2 * s - 1) ** 2.2), 1.79 - 0.03 * u * u, v)
            low = ss(1.3, -0.6, z)
            f = math.cos(2 * math.pi * s)  # the ribs stand out, the cloth between them hangs in
            tip = 0.06 * ss(0.10, 0.0, v) * max(0.0, f) ** 2
            x = u * soft(z, CW)
            y = lerp(soft(z, CYM), soft(z, CYE), u ** 2.3) + (0.014 + 0.062 * low) * f + tip * 0.6
            x += tip * u
            p = Vector((x, y, z))
            q = p
            q.x = max(q.x, 0.0)
            h = tree.ray_cast(Vector((q.x, 3.0, z)), -Y, 3.0)
            if h[0] is not None and h[0].y > 0:
                q.y = max(q.y, h[0].y + 0.050)
            row.append(q)
            f2.append(f * (0.25 + 0.75 * low))
        rows.append(row)
        F.append(f2)
    p = Piece("cloak_Left", "L4_Plaszcz", "velvetc", "cloak", cloak_w, rows=rows, closed=False, fold=F, inside=Vector((0.3, 0, 0.6)),
              double={"thick": 0.024, "style": "cloak_lining", "slot": "silk", "density": 0.60})
    p.seg = seg
    return p


RIBS, MIDS = [], []


def mark(p):
    """The ribs and the middles between them as the painter's (su, sv) lines."""
    p.measure()

    def line(i):
        return [(p.row_cum[j][i] - p.row_len[j] / 2, p.row_v[j] * p.H) for j in range(len(p.rows))]
    N = len(p.rows[0])
    RIBS[:] = [line(i) for i in range(0, N, p.seg)]
    T.WING.update(su=np.array([[p.row_cum[j][i] - p.row_len[j] / 2 for i in range(N)] for j in range(len(p.rows))]), sv=np.array([v * p.H for v in p.row_v]),
                  x=np.array([[q.x for q in row] for row in p.rows]), z=np.array([[q.z for q in row] for row in p.rows]), ribs=list(range(0, N, p.seg)))
    MIDS[:] = [line(i + p.seg // 2) for i in range(0, N - 1, p.seg)]


def cloak_points(p):
    """A silver ferrule on every point of the wing."""
    pcs = []
    for k, i in enumerate(range(0, len(p.rows[0]), p.seg)):
        a, b = p.rows[2][i], p.rows[0][i]
        d = (b - a).normalized()
        c = b - rad(b) * 0.012 - d * 0.02
        if i == 0:  # the two middle points meet at the seam
            continue
        pcs.append(Piece(f"point_Left_{k}", p.layer, "silver", "silver", FIX(p.weights(b)), rows=G.lathe(c, d, [(0.032, -0.10), (0.036, -0.02), (0.020, 0.060)], 6),
                         closed=True, uvmode="norm", caps=(None, c + d * 0.15), inside=c, share="ferrule"))
    return pcs + [mirror(q) for q in pcs]


def rosette(p, z=1.13, r=0.507):
    """The rose window: a silver disc that lies on both wings between the shoulder blades."""
    tree = K.grid_bvh([p])
    ys = [tree.ray_cast(Vector((abs(math.cos(a)) * r * q, 3, z + math.sin(a) * r * q)), -Y, 3.0)[0] for a in [math.pi * k / 8 for k in range(16)] for q in (0.3, 0.7, 1.0)]
    c = Vector((0, max(h.y for h in ys if h is not None) - 0.012, z))
    o = Vector((0, 1, 0.02)).normalized()
    rows = G.lathe(c, o, [(r, -0.030), (r, 0.030), (r * 0.92, 0.040), (r * 0.70, 0.022), (r * 0.22, 0.026), (r * 0.16, 0.050)], 24)
    return Piece("rosette", p.layer, "silver", "rosette", CHEST, rows=rows, closed=True, uvmode="norm", caps=(None, c + o * 0.062), inside=c - o * 0.05)


# ---------------------------------------------------------------------------------------------------------------
# L5 the collar


def collar_pt(e, h, H):
    """e: -1 .. 1 over the back; h: 0 the seam .. 1 the rim, H high. Behind it stands close to the neck, under long hair; the
    wings begin beside it and lean out at once, past the hair that falls over the shoulders."""
    t = math.radians(90 + e * 132)
    k = abs(e)
    o = 0.33 * ss(0.40, 0.66, k) * (1 - 0.18 * ss(0.8, 1.0, k)) * (0.35 * h + 0.65 * h ** 0.75)
    x, y = G.se(t, 0.575 + o, 0.500 + o * 0.85, 2.2)
    return Vector((x, y + 0.015, 1.800 + 0.030 * ss(0.38, 0.56, k) * (1 - ss(0.78, 0.96, k)) - 0.075 * ss(0.72, 1.0, k) + H * h))


CRIBS = [-1.0, -0.84, -0.70, -0.57, -0.45, 0.0, 0.45, 0.57, 0.70, 0.84, 1.0]


def collar():
    pcs, es, Hs, fo = [], [], [], []
    for k, (a, b) in enumerate(zip(CRIBS, CRIBS[1:])):
        seg = 5 if a * b == 0 else 3
        for i in range(seg):
            s = i / seg
            e = lerp(a, b, s)
            es.append(e)
            wing = ss(0.43, 0.56, abs(e))
            Hs.append(interp(abs(e), *cfg()["hc"]) - 0.085 * wing * (1 - abs(2 * s - 1) ** 2))
            fo.append(math.cos(2 * math.pi * s) * wing)
    es, Hs, fo = es + [1.0], Hs + [interp(1.0, *cfg()["hc"])], fo + [1.0]
    rows = []
    for h in (0.0, 0.25, 0.55, 0.82, 1.0):
        rows.append([])
        for e, H, f in zip(es, Hs, fo):
            q = collar_pt(e, h, H)
            rows[-1].append(KP.inv(q + rad(q) * 0.014 * f * h, {"UpperTorso": 1.0}))
    p = Piece("collar", "L5_Kolnierz", "linen", "collar", "UpperTorso", rows=rows, closed=False, inside=Vector((0, 0.02, 1.9)), fold=[[f * min(1.0, j / 2) for f in fo] for j in range(5)],
              double={"thick": 0.018, "style": "collar_lining", "slot": "silk", "density": 1.2})
    p.measure()
    T.COLLAR_RIBS[:] = [[(p.row_cum[j][i] - p.row_len[j] / 2, p.row_v[j] * p.H) for j in range(5)] for i, e in enumerate(es) if min(abs(e - c) for c in CRIBS[1:-1]) < 1e-6]
    pcs.append(p)
    band = []
    for up, o in ((-0.050, 0.010), (-0.042, 0.034), (0.022, 0.038), (0.034, 0.012)):
        band.append([])
        for i in range(23):
            q = collar_pt(2 * i / 22 - 1, 0.0, 0.5)
            band[-1].append(KP.inv(q + rad(q) * o + Z * up, {"UpperTorso": 1.0}))
    pcs.append(Piece("collar_band", "L5_Kolnierz", "silver", "frame", "UpperTorso", rows=band, closed=False, inside=Vector((0, 0.02, 1.8))))
    for i, e in enumerate(es):  # a silver drop on every bone of the wings
        if min(abs(abs(e) - c) for c in (0.57, 0.70, 0.84)) < 1e-6:
            a, b = rows[-2][i], rows[-1][i]
            d = (b - a).normalized()
            pcs.append(Piece(f"collar_tip_{i}", "L5_Kolnierz", "silver", "silver", "UpperTorso", rows=G.lathe(b, d, [(0.024, -0.05), (0.030, 0.0), (0.016, 0.040)], 5), closed=True,
                             uvmode="norm", caps=(None, b + d * 0.10), inside=b, share="ferrule"))
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# L6, L7


def boots(body):
    pcs = []
    for p in M.boots_gloves(body):
        if p.name.startswith("tassel") or p.name.startswith("ring"):
            continue
        p.layer = "L6_Buty"
        if p.name.startswith("glove"):
            p.style, p.slot, p.share = "glove", "linen", "glove"
        elif p.name.startswith("boot_shaft"):
            p.share = "boot_shaft"
        pcs.append(p)
    return pcs


def rose(c, o, r, name, layer, wt):
    """A cast rose: three rings of petals, every one turned against the last."""
    o = o.normalized()
    u, v = G.frame(o)
    rows = []
    for rr, d, ph, am in ((1.0, -0.10, 0.0, 0.10), (1.02, 0.22, 0.0, 0.14), (0.70, 0.30, 0.0, 0.10), (0.66, 0.52, 0.6, 0.14), (0.36, 0.56, 0.6, 0.12), (0.30, 0.76, 0.0, 0.10)):
        row = []
        for i in range(20):
            t = 2 * math.pi * i / 20
            k = r * rr * (1 + am * (abs(math.cos(2.5 * (t + ph))) * 2 - 1.3))
            row.append(c + (u * math.cos(t) + v * math.sin(t)) * k + o * (d * r))
        rows.append(row)
    return Piece(name, layer, "silver", "rose", wt, rows=rows, closed=True, uvmode="norm", caps=(None, c + o * r * 0.70), inside=c, share="rose")


def belt_pt(t, out=0.0):
    """The chain belt: on the hips, lower in front on her left."""
    z = 0.225 - 0.050 * math.cos(math.radians(t)) + 0.040 * math.sin(math.radians(t))
    q = bodice_pt(t, max(z, 0.32), 0.0)
    a = skirt_pt((min(abs((t + 90) % 360), abs(360 - (t + 90) % 360))) / 180.0, z, 0.062, -90.0)
    k = max(1.0, (Vector((a.x, a.y, 0)).length + 0.030) / Vector((q.x, q.y, 0)).length)
    x = math.copysign(min(abs(q.x * k), 0.702), q.x)
    return Vector((x, q.y * k, z)) + rad(q) * out * (1 - 0.8 * ss(0.60, 0.72, abs(x)))


def off_skirt(tree, c, o, wide, high, more):
    """c moved along o until a plate of that size hangs clear of the skirt."""
    u, far = Z.cross(o), []
    for a in (-1, -0.5, 0, 0.5, 1):
        for b in (-1, -0.5, 0, 0.5, 1):
            q = c + u * a * wide + Z * b * high
            h = tree.ray_cast(q + o * 1.0, -o, 1.5)[0]
            if h is not None:
                far.append((h - c).dot(o))
    return c + o * max(0.0, max(far, default=0.0) + more)


def ornaments(front, skirt):
    tree = K.grid_bvh(skirt)
    L, pcs = "L7_Ozdoby", []
    rows = [G.ring(Vector((0, 0.005, z)), a, b, 2.1, 18) for z, a, b in ((1.835, 0.485, 0.350), (1.845, 0.500, 0.365), (1.925, 0.480, 0.364), (1.935, 0.464, 0.350))]
    pcs.append(Piece("choker", L, "velvetc", "choker", "UpperTorso", rows=rows, closed=True, inside=Vector((0, 0, 1.88))))
    tree = K.grid_bvh(front)

    def on(x, z, out):
        h = tree.ray_cast(Vector((x, -3, z)), Y, 3.0)
        return Vector((x, (h[0].y if h[0] is not None else -0.40) - out, z))
    # the garnet of the choker in a silver setting, a drop under it
    c = Vector((0, -0.372, 1.880))
    pcs.append(Piece("choker_gem", L, "glass", "gem", "UpperTorso", rows=G.lathe(c, -Y, [(0.060, -0.01), (0.064, 0.018), (0.046, 0.034)], 9), closed=True, uvmode="norm", caps=(None, c - Y * 0.046), inside=c, share="gem"))
    c = on(0, 1.755, 0.022)
    pcs.append(Piece("choker_drop", L, "glass", "gem", "UpperTorso", rows=G.lathe(c + Z * 0.05, -Z, [(0.012, 0.0), (0.030, 0.045), (0.034, 0.075), (0.018, 0.105)], 6), closed=True, uvmode="norm",
                     caps=(c + Z * 0.075, c - Z * 0.070), inside=c, share="gem"))
    # silver roses that hold the cloak, a double chain between them over the lace
    e = KP.inv(collar_pt(1.0, 0.0, 0.5) + Vector((0.03, -0.055, -0.03)), {"UpperTorso": 1.0})
    for s in (1, -1):
        c = Vector((s * e.x, e.y, e.z))
        pcs.append(rose(c, Vector((s * 0.35, -1, 0.18)), 0.128, f"clasp_{s}", L, "UpperTorso"))
    for k, dip in enumerate((0.16, 0.27)):
        path = []
        for i in range(9):
            s = 2 * i / 8 - 1
            q = on(s * (e.x - 0.03), e.z - 0.02 - dip * (1 - s * s) ** 0.9, 0.022)
            if abs(s) == 1:
                q.y = min(q.y, e.y + 0.02)
            path.append(q)
        pcs.append(tube(path, 0.0135, 3, f"clasp_chain_{k}", L, "silver", "links", "UpperTorso", share="clasp_chain"))
    # the belt and what hangs from it
    path = [belt_pt(-90 + 360 * i / 26, 0.012) for i in range(26)]
    pcs.append(tube(path, 0.026, 4, "belt", L, "silver", "links", drop_w, closed=True, inside=Vector((0, 0, 0.2))))
    pcs[-1].weights = lambda q: U.torso_w(q)
    c = belt_pt(-90, 0.030)
    pcs.append(rose(c, -Y, 0.088, "belt_rose", L, U.torso_w))
    # his keys, old gold, on her right hip
    t = -128.0
    top, o = belt_pt(t, 0.035), rad(belt_pt(t))
    u = Z.cross(o)
    wt = FIX(drop_w(Vector((top.x, top.y, -0.42))))
    rc = off_skirt(tree, top - Z * 0.125 + o * 0.020, o, 0.10, 0.12, 0.085)
    low = off_skirt(tree, rc - Z * 0.30, o, 0.12, 0.16, 0.085)
    pcs.append(tube([rc + u * math.cos(a) * 0.092 + Z * math.sin(a) * 0.092 for a in [2 * math.pi * i / 8 for i in range(8)]], 0.015, 3, "key_ring", L, "gold", "key", wt, closed=True, inside=rc))
    for k, (a, ln, r_, tn) in enumerate(((-126, 0.24, 0.056, -0.20), (-90, 0.32, 0.066, 0.02), (-54, 0.20, 0.050, 0.24))):
        a = math.radians(a)
        pcs += KP.key(rc + u * math.cos(a) * 0.088 + Z * (math.sin(a) * 0.088 + 0.015) + o * (0.026 * (k - 1) + 0.6 * (low - rc).dot(o)), o, u, ln, r_, f"key_{k}", L, wt, tn, "gold", "key")
    # the hand mirror on two chains, on her left
    t = -52.0
    top, o = belt_pt(t, 0.030), rad(belt_pt(t))
    u = Z.cross(o)
    wt = FIX(drop_w(Vector((top.x, top.y, -0.42))))
    mc = off_skirt(tree, top - Z * 0.40, o, 0.12, 0.26, 0.125)
    for s in (-1, 1):
        pcs.append(tube([top + u * (0.05 * s), mc + Z * 0.16 + u * (0.05 * s) + o * 0.010], 0.011, 3, f"mirror_chain_{s}", L, "silver", "links", wt, share="mirror_chain"))
    rows = [[mc + (u * math.cos(a) * 0.105 + Z * math.sin(a) * 0.140) * k + o * d for a in [2 * math.pi * i / 14 for i in range(14)]] for k, d in ((0.92, -0.022), (1.10, 0.004), (1.04, 0.026), (0.86, 0.026), (0.82, 0.012))]
    pcs.append(Piece("mirror_frame", L, "silver", "frame", wt, rows=rows, closed=True, uvmode="norm", caps=(mc - o * 0.022, None), inside=mc))
    rows = [[mc + (u * math.cos(a) * 0.105 + Z * math.sin(a) * 0.140) * k + o * 0.013 for a in [2 * math.pi * i / 14 for i in range(14)]] for k in (0.84, 0.40)]
    pcs.append(Piece("mirror_glass", L, "mirror", "mirror", wt, rows=rows, closed=True, uvmode="norm", caps=(None, mc + o * 0.013), inside=mc - o * 0.1))
    pcs.append(tube([mc - Z * 0.140 + o * 0.004, mc - Z * 0.215 + o * 0.004, mc - Z * 0.330 + o * 0.004], lambda v: 0.030 - 0.012 * math.sin(v * math.pi), 5, "mirror_handle", L, "silver", "frame", wt))
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# outfit


def outfit(body):
    K.CFG["glow"], K.CFG["neon"] = [], []
    un, bo, sl, be, sk = under(), bodice(body), sleeves(), bells(), skirts()
    al = {p.name: p for p in un + bo + sl + be + sk}
    fit(body, al["hose_Left"], ("LowerTorso", "LeftUpperLeg", "LeftLowerLeg"), lambda q: Vector((q.x - 0.34, q.y, 0)).normalized(), 0.12, 0.006)
    for q in al["hose_Left"].rows[-1]:  # the woman's hips are fuller there than body B's
        q.y += math.copysign(0.030, q.y) * ss(0.12, 0.28, abs(q.y))
    un.append(mirror(al["hose_Left"]))
    fit(body, al["hose_seat"], ("LowerTorso",) + KP.LEGS, rad, 0.12, 0.002)
    for q in (q for row in al["hose_seat"].rows for q in row):
        q.xy = q.xy + rad(q).xy * 0.012
    fit(body, al["yoke"], ("UpperTorso",), rad, 0.2, 0.006, ("rest",))
    fit(body, al["bodice"], ("UpperTorso", "LeftUpperArm", "RightUpperArm"), lambda q: Vector((-math.copysign(1, q.x), 0, 0)), 0.14, 0.004, KP.POSES + ("walk2",))
    fit(body, al["bodice"], ("UpperTorso", "LowerTorso"), rad, 0.10, 0.004, ("rest",))
    for sd, sx in (("Left", 1.0), ("Right", -1.0)):
        fit(body, al["bell_" + sd], (sd + "UpperArm", sd + "LowerArm"), lambda q, sx=sx: Vector((q.x - sx * 0.96, q.y, 0)).normalized(), 0.14, 0.012)
        fit(body, al["sleeve_" + sd], ("UpperTorso", sd + "UpperArm", sd + "LowerArm"), X * sx, 0.24, 0.008)
    bt = boots(body)
    for p in bt:
        if p.name.startswith("boot_shaft"):
            sd, sx = p.name.split("_")[-1], 1.0 if p.name.endswith("Left") else -1.0
            fit(body, p, (sd + "Foot", sd + "LowerLeg"), lambda q, sx=sx: Vector((q.x - sx * 0.34, q.y, 0)).normalized(), 0.10, 0.006)
    left = [p for p in bt if p.name.startswith("boot") and p.name.endswith("Left")] + [al["hose_Left"]]
    frames = K.pose_frames(body, (), KP.POSES)
    us, os_ = al["under_Left"], al["skirt_Left"]
    print("  underskirt off the legs", KP.clear_of(us, frames, left, 0.030, rad, 0.45))
    print("  skirt off the underskirt", KP.clear_of(os_, frames[:1], [us], 0.034, rad, 0.35))
    # the cloak is cut and kept off everything on her figure, then taken back to body B
    hers = KP.her_frames(body)
    legs_, skirts_ = [KP.Hers(p) for p in left], [KP.Hers(us), KP.Hers(os_)]
    cl = cloak(body, skirts_)
    back = lambda q: Vector((q.x * 0.3, 1.0, 0)).normalized()  # noqa: E731
    print("  cloak off the legs", KP.clear_of(cl, hers, legs_, 0.085, back, 0.45, 5.0, 3.0))
    print("  cloak off the skirt", KP.clear_of(cl, hers, skirts_, 0.080, back, 0.35, 5.0, 3.0))
    print("  cloak off the sleeves", KP.clear_of(cl, hers, [KP.Hers(al[k]) for k in ("bell_Left", "sleeve_Left", "band_Left")], 0.045, back, 0.60, 5.0, 6.5, local=True))
    print("  cloak off the gloves", KP.clear_of(cl, hers, [KP.Hers(p) for p in bt if p.name == "glove_Left"], 0.075, back, 0.60, 5.0, 6.5, local=True))
    ws = [[cl.weights(q) for q in row] for row in cl.rows]
    cl.rows = [[KP.inv(q, w) for q, w in zip(row, wr)] for row, wr in zip(cl.rows, ws)]
    for row in cl.rows:
        row[0].x = 0.0  # sewn to the other wing
    cl.weights = KP.kept_weights(cl.rows, ws)
    mark(cl)
    T.SEAM_SIDE[0] = 1.0
    bvh_front = [al["yoke"], al["bodice"], al["stomacher"]]
    pcs = un + bo + sl + be + sk + [mirror(us), mirror(os_)] + [cl, mirror(cl)] + cloak_points(cl) + [rosette(cl)] + collar() + bt + ornaments(bvh_front, [os_, mirror(os_)])
    for p in pcs:
        p.measure()
        if p.double and callable(p.weights) and not p.double.get("rim_only"):
            p.weights = Q.shell_weights(p)
    return pcs


TITLES = {"v3": "Pani Nocy v3 - plaszcz z dwoch skrzydel nietoperza, gotyckie okna miedzy zebrami, srebrna rozeta (sylwetka kobiety k3)"}  # v1a - v2: commit 87c21220f
LAYER_NAMES = {
    "L1_Spod": "ciemne nogawice, koronkowy karczek pod szyje",
    "L2_Gorset": "dopasowany gorset z brokatu ze srebrnymi fiszbinami, karminowy przod ze sznurowaniem, rekawy (koronka od lokcia), dlugie rekawy-dzwony",
    "L3_Spodnica": "karminowa spodnica z koronkowa falbana, na niej czarna z arkada okien na rabku; obie rozciete z przodu, po polowie na noge",
    "L4_Plaszcz": "plaszcz z dwoch skrzydel nietoperza, srebrne ostrza, rozeta na plecach (bez kosci Cape)",
    "L5_Kolnierz": "niski koronkowy kolnierz na srebrnych fiszbinach (SZTYWNY, UpperTorso)",
    "L6_Buty": "sznurowane buty ze srebrnym brzegiem, koronkowe rekawiczki",
    "L7_Ozdoby": "aksamitka z granatem, dwie srebrne roze z lancuchem, pas z ogniw, klucze ze starego zlota, reczne lusterko"}

SEWN = [set(q.split("+")) for q in (
    "yoke+bodice yoke+sleeve bodice+sleeve bodice+stomacher bodice+skirt bodice+under bodice+hose under+skirt bodice+belt skirt+belt stomacher+belt stomacher+skirt stomacher+under hose+under "
    "sleeve+bell sleeve+band bell+band hose+boot sleeve+glove cloak+point cloak+rosette cloak+collar collar+clasp cloak+clasp yoke+choker yoke+clasp yoke+collar hose+skirt cloak+yoke stomacher+yoke bodice+clasp stomacher+clasp").split()]
SKIP = ("key", "mirror", "belt_rose", "choker_")


# ---------------------------------------------------------------------------------------------------------------
# build

SHOTS = dict(M.SHOTS)
SHOTS.update({"walkb3": ("walk", 150, 0.65, 6.2, 0.18), "r1b": ("run", 180, 0.65, 6.2, 0.18), "r1b3": ("run", 145, 0.65, 6.2, 0.18), "r2b3": ("run2", 145, 0.65, 6.2, 0.18), "sitb": ("sit", 160, 0.65, 6.2, 0.25), "sits": ("sit", 90, 0.65, 6.2, 0.18),
              "pc": ("walk", 165, 0.4, 6.4, 0.70), "zb": ("rest", 180, 0.9, 3.4, 0.25), "zf": ("rest", 0, 1.1, 3.4, 0.08), "zlow": ("rest", 180, -0.9, 3.6, 0.25), "zfl": ("rest", 20, -0.4, 3.4, 0.12), "zc": ("rest", 25, 1.9, 2.4, 0.1), "zcb": ("rest", 150, 1.7, 2.6, 0.3)})


def paint(pcs, density, mask=True):
    v = {"tops": cfg()["tops"]}

    def st():
        return T.styles(RIBS, MIDS, v)
    albedo, height = K.paint_atlas(pcs, st(), density)
    if not mask:
        return albedo, height, None
    res = []
    for c in ("#3A3A3A", "#666666"):
        T.override = c
        res.append(K.paint_atlas(pcs, st(), density)[0].mean(axis=2))
    T.override = None
    return albedo, height, np.clip((res[1] / np.maximum(res[0], 0.02) - 1.0) / (0x66 / 0x3A - 1.0), 0, 1)


def quick_shots(body, path, names, res=(440, 600)):
    cam = K.setup_scene(res, 12)
    ims = []
    for nm in names:
        pose, yaw, cz, scale, pitch = SHOTS[nm]
        K.set_pose(body, pose)
        KP.aim(cam, yaw, pitch, (0, 0, cz), scale)
        ims.append(K.label(K.render_to(path + ".t.png"), nm))
    K.set_pose(body, "rest")
    n = min(4, len(ims))
    sheet = Image.new("RGB", (res[0] * n, res[1] * math.ceil(len(ims) / n)))
    for i, im in enumerate(ims):
        sheet.paste(im, (res[0] * (i % n), res[1] * (i // n)))
    sheet.save(path)


def build(variant, templates, out, a):
    global VARIANT
    VARIANT = variant
    G.ROW_UNIFORM = True
    lclib.clear()
    os.makedirs(out, exist_ok=True)
    body = cialo_b.build(templates)
    K.set_pose = KP.set_pose
    pcs = outfit(body)
    K.CFG.update({"bg": "#15131A", "shadow_prefixes": ("clasp", "key", "mirror", "belt", "rosette", "choker"), "shadow_rims": (),
                  "receivers": ("L2_Gorset", "L3_Spodnica", "L4_Plaszcz"), "title_roblox": f"Pani Nocy {variant} - tylko mapy Roblox (kolor, normal, MR)"})
    sty = T.styles(RIBS, MIDS, {"tops": cfg()["tops"]})
    for p in pcs:
        p.dens = sty[p.style].get("density", 1.0)
        if p.kind == "grid" and p.uvmode == "norm" and p.H > 4 * p.W:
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
    atlas_img = K.to_image("pn_albedo", albedo)
    ao_img = bpy.data.images.new("pn_ao", ATLAS, ATLAS, alpha=False, float_buffer=False)
    ao_img.colorspace_settings.name = "Non-Color"
    layers = {}
    for p in pcs:
        layers.setdefault(p.layer, []).append(p)
    nrm_img = bpy.data.images.load(save(K.normal_map(height), "normal.png"))
    nrm_img.colorspace_settings.name = "Non-Color"
    em_img = bpy.data.images.new("pn_em", 8, 8, alpha=False)
    mr_img = bpy.data.images.new("pn_mr", K.PROP_SIZE, K.PROP_SIZE, alpha=False)
    mats = K.make_layer_materials(sorted(layers), atlas_img, mr_img, em_img, ao_img, nrm_img)
    objs, tris = [], {}
    for lname in sorted(layers):
        mats[lname].name = "PaniNocy_" + lname
        ob, t = G.make_object(lname, layers[lname], ATLAS, K.SLOTS, [mats[lname]], body.arm)
        objs.append(ob)
        tris[lname] = t
    total = sum(tris.values())
    print(f"[{variant}] triangles {tris}  total {total}")
    ix, fam = {s: k for k, s in enumerate(K.SLOTS)}, {}
    for p in pcs:
        k = p.name.replace("_Left", "").replace("_Right", "").rstrip("0123456789-_")
        fam[k] = fam.get(k, 0) + sum(len(f) - 2 for f in G.build_piece(p, ATLAS, ix)[1])
    print("   families", sorted(fam.items(), key=lambda q: -q[1]))
    mr, _ = K.property_maps(pcs, objs)
    mr2 = bpy.data.images.load(save(mr, "mr.png"))
    mr2.colorspace_settings.name = "Non-Color"
    check = not quick or a.layers
    clip = K.check_clipping(body, objs, KP.POSES) if check else {}
    K.bake_ao(objs, ao_img, 4 if quick else 32)
    ao = K.read_image(ao_img)[..., 0]
    aoa = np.where(ao < 0.999, ao, 1.0)
    shade = 0.50 + 0.50 * np.clip(aoa, 0, 1) ** 0.9
    sb = np.clip(K.blur(aoa, 2.0), 0, 1)
    for p in pcs:
        for rect, slot in ((p.rect, p.slot), (p.rect_in, (p.double or {}).get("slot"))):
            if rect is None:
                continue
            x, y, w, h = [int(v) for v in rect]
            sl = (slice(max(0, y - 4), y + h + 4), slice(max(0, x - 4), x + w + 4))
            if slot in ("linen", "silk", "velvetc"):
                shade[sl] = 0.72 + 0.28 * sb[sl] ** 0.8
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
    if not quick:
        bpy.ops.object.select_all(action="DESELECT")
        for name, ob in body.parts.items():
            ob.select_set(name != "Head")  # the repo is public: no Roblox template mesh
        for ob in objs + [body.arm]:
            ob.select_set(True)
        bpy.ops.export_scene.gltf(filepath=os.path.join(out, f"{variant}_pani_nocy.glb"), export_format="GLB", use_selection=True, export_animations=False)
    # everything from here on is seen on the woman's figure
    KP.to_woman(body, objs)
    clip_k = K.check_clipping(body, objs, KP.POSES) if check else {}
    cuts = KP.crossings(body, objs, SEWN, SKIP) if check else {}
    show = lambda c: {f"{k[0]}:{k[1]}>{k[2]}": v for k, v in sorted(c.items(), key=lambda q: -q[1])}  # noqa: E731
    print("  CLIP B", show(clip), "\n  CLIP K", show(clip_k))
    rects = {r_ for p in pcs for r_ in (p.rect, p.rect_in if p.double else None) if r_ is not None}
    result = {"tris": tris, "total": total, "density": density, "clip": show(clip), "clip_k": show(clip_k), "cuts": cuts, "widths": K.silhouette_widths(objs),
              "use": round(sum(r_[2] * r_[3] for r_ in rects) / float(ATLAS * ATLAS), 3)}

    def dump(**more):
        result.update(more)
        with open(os.path.join(out, f"{variant}_pomiary.json"), "w", encoding="utf-8") as fh:
            json.dump(measurements(variant, result), fh, ensure_ascii=False, indent=2)
    if not quick:
        dump()
    if a.no_render:
        return
    who = KP.head(body, hair=a.hair)
    if quick:
        quick_shots(body, os.path.join(out, f"{variant}_shots.png"), a.shots.split(","))
        if a.cam:
            Q.strip_lights()
            K.setup_scene((440, 600), 12)
            K.player_render(body, out, f"{variant}_kamera_gracza.png", 165.0, "kamera gracza")
        return
    want = set(a.only.split(",")) if a.only else None

    def on(k):
        return want is None or k in want
    if on("widoki"):
        K.sheet_render(body, out, f"{variant}_widoki.png", TITLES[variant])
    K.setup_scene((340, 500), 28)
    if on("zblizenie"):
        ims = []
        for yaw, tgt in ((28.0, Vector((0.0, -0.1, 1.25))), (155.0, Vector((0.0, 0.2, 0.90)))):
            K.closeup_render(out, "_c.png", yaw, tgt, 8.2)
            ims.append(Image.open(os.path.join(out, "_c.png")).convert("RGB"))
            os.remove(os.path.join(out, "_c.png"))
        sheet = Image.new("RGB", (1800, 1000))
        for i, im in enumerate(ims):
            sheet.paste(im, (900 * i, 0))
        sheet.save(os.path.join(out, f"{variant}_zblizenie.png"))
    if on("kamera"):
        K.player_render(body, out, f"{variant}_kamera_gracza.png", 165.0, "kamera gracza: zza plecow, 35 st., 35 studow, chod")
    if a.brief:
        return
    if on("kamera"):
        K.player_render(body, out, f"{variant}_kamera_przod.png", -30.0, "kamera gracza: z przodu, 35 st., 35 studow, chod")
    if on("suwaki"):
        Q.strip_lights()
        Q.sliders_render(body, objs, out, f"{variant}_suwaki.png")
    if on("wlosy"):
        Q.strip_lights()
        dump(hair=KP.hair_board(body, objs, who, os.path.join(out, f"{variant}_wlosy.png"), "Pani Nocy: 12 fryzur kobiecych z gry (tył, bok, przód)"))
    if on("bron"):
        Q.strip_lights()
        dump(weapons=KP.weapon_board(body, objs, os.path.join(out, f"{variant}_bron.png"), "Pani Nocy: broń czterech klas na plecach (spoczynek, bieg) i siodło"))
    if a.lord and on("para"):
        Q.strip_lights()
        KP.pair(body, a.lord, os.path.join(out, f"{variant}_para.png"))
    if on("mapy"):
        Q.strip_lights()
        K.roblox_render(body, out, mats, f"{variant}_roblox_mapy.png")


def measurements(variant, r):
    def by(c):
        return {pose: sum(v for k, v in c.items() if k.startswith(pose + ":")) for pose in ("rest", "walk", "walk2", "run", "run2")}
    return {
        "rzecz": "postac.pani_nocy", "wersja": variant, "cialo": "modelowane na postac.cialo_b v3, ogladane na cialo_k (k3)",
        "trojkaty_warstwy": r["tris"], "trojkaty_razem": r["total"], "limity": {"stroj": 11700, "warstwa": 4000},
        "w_limicie": r["total"] <= 11700 and max(r["tris"].values()) <= 4000, "warstwy": LAYER_NAMES, "sztywne": ["L5_Kolnierz"],
        "materialy": {"czarny aksamit (barwiony)": T.BLACK, "karminowy jedwab i szklo": T.RED, "srebro": T.SILVER, "koronka na szarym jedwabiu": T.SMOKE, "skora": "#332D31", "stare zloto (klucze)": T.GOLD},
        "akcesoria": ["rozeta na plecach", "aksamitka z granatem", "dwie srebrne roze", "podwojny lancuch", "pas z ogniw z roza", "pek trzech kluczy", "reczne lusterko", "srebrne ostrza plaszcza"],
        "neon": "brak", "pointlight": "brak", "kosci_peleryny": [],
        "tekstury": {"atlas": 1024, "normal": 1024, "mr": 512, "maska": 1024, "wykorzystanie_atlasu": r["use"]},
        "gestosc_px_na_stud": round(r["density"], 1), "szerokosci_studs_kobieta": r["widths"],
        "przebicia": {"metoda": "wierzcholki stroju w ciele glebiej niz 0.012; spoczynek, chod, oba kroki biegu", "cialo_b": {**by(r["clip"]), "elementy": r["clip"]}, "kobieta_k3": {**by(r["clip_k"]), "elementy": r["clip_k"]}},
        "przeciecia": {"metoda": "pary przecinajacych sie trojkatow roznych czesci (bez zszytych) i duzych tkanin z cialem, na kobiecie, oba kroki", **by(r["cuts"]), "pary": r["cuts"]},
        "wlosy": r.get("hair"), "bron": r.get("weapons")}


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--templates", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--variant", default=VARIANT, choices=(VARIANT,))
    ap.add_argument("--shots", default="", help="names from SHOTS: quick views, no checks")
    ap.add_argument("--cam", action="store_true")
    ap.add_argument("--layers", action="store_true", help="with --shots: also the checks")
    ap.add_argument("--brief", action="store_true", help="the sheet, the close-ups and the player's camera only")
    ap.add_argument("--only", default="", help="widoki,zblizenie,kamera,suwaki,wlosy,bron,para,mapy")
    ap.add_argument("--no-render", action="store_true")
    ap.add_argument("--hair", default="hair_k_crown")
    ap.add_argument("--lord", default="", help="v3_wladca_nocy.glb")
    a = ap.parse_args()
    build(a.variant, a.templates.rstrip("/") + "/", a.out, a)


_ = (BVHTree, stud)
if __name__ == "__main__":
    main()
