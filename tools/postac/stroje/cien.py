"""Outfit "Cien" (postac.cien): the shade, a skin for every class (the old outfit_lc_shade_night) on body B v3
(tools/postac/cialo_b.py).

Signature (read from the player's camera, behind and above): a deep pointed hood that breaks sharply over the nape and a
long torn plum scarf, wound twice round the neck, whose two ends hang from the knot down the back to the knees (swung).
No cape and no cloth over the face (that is Lowca Nocy): the figure is made of wraps.

Layers (one 1024 atlas):
  L1_Spodnia   soot trousers, tight dark collar
  L2_Kurta     the quilted blue-black jacket: body, short sleeves, torn slanted skirt; leather lames on the right shoulder
  L3_Kaptur    the hood (rigid, weights Head)
  L4_Szal      the scarf: two loops, the knot, the two ends (bones SzalL1..3, SzalR1..3)
  L5_Pasy      two crossed belts with throwing knives, a steel ring
  L6_Pas       sash, belt, pouch, dagger, rope with a grapple, smoke pellets, lock picks
  L7_Owijki    wraps on forearms and shins, fingerless gloves, soft boots, the steel splint

Versions:
  v1a  the hood drawn to a point, the ends hang from the nape in an open V
  v1b  a wide hood slumped to the left, the scarf thrown over the left shoulder, one end in front
  v2   v1a developed (accepted at 100)
  v3   (default) v2 polished for the game: the hood shows the brows, calmer outline, matt twill, folds under the point; darker plum,
       the crossed belts close on the back, both ends of the scarf fall on one side of a weapon on the back

The dye mask (vN_maska.png, white = dyed) is the plum cloth: scarf, wraps, sash, lining.

CLI: /tmp/bpyenv/bin/python -I tools/postac/stroje/cien.py --templates DIR --out DIR --variant v3
     [--shots front,back,...]  a few quick views only   [--fast] [--no-render] [--obok "label=file.png|glb,..."]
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
from mathutils.bvhtree import BVHTree  # noqa: E402

import numpy as np  # noqa: E402

from PIL import Image, ImageDraw  # noqa: E402

import cialo_b  # noqa: E402
import cien_kit as Q  # noqa: E402
import lclib  # noqa: E402
import uczen_akademii as U  # noqa: E402
import wedrowiec as W  # noqa: E402
import zelazny_lord_kit as ZK  # noqa: E402
from cien_kit import mix, noise, strip, stud, tube  # noqa: E402
from uczen_akademii import G, K, P, Piece, X, Y, Z, interp, lerp, ss, torso_w  # noqa: E402

ATLAS = K.ATLAS
VARIANT = "v3"

# --- palette: three blacks (graphite twill, blue-black quilting, warm black leather), plum cloth, matt steel ---------
PLUM, PLUM_D, PLUM_L = "#624C74", "#32273E", "#A08DB0"
PLUM_3 = "#54425F"  # v3: a sixth darker, towards the brief's #4A3A5A; the wraps a shade below the scarf
GRAPH, GRAPH_D, GRAPH_L = "#3B3943", "#1D1C22", "#83808E"
QUILT, QUILT_L = "#33363F", "#757A87"
SOOT, SOOT_L = "#514B4A", "#8A8280"
LEATHER, LEATHER_L = "#403631", "#857263"
STEEL, STEEL_D = "#8C9298", "#4A4F56"
ASH = "#A29DAB"
MUD = "#75695F"
main_override = None

for _s, _p in (("iron", (0.52, 0.65, 0.0, 0.0)),):
    if _s not in K.SLOTS:
        K.SLOTS.append(_s)
    K.SLOT_PROPS[_s] = _p
K.SLOT_PROPS["linen"] = (0.93, 0.0, 0.0, 0.0)
K.SLOT_PROPS["silk"] = (0.80, 0.0, 0.0, 0.0)
K.SLOT_PROPS["leather"] = (0.58, 0.0, 0.0, 0.0)
K.SLOT_PROPS["thread"] = (0.80, 0.0, 0.0, 0.0)

# the two ends of the scarf: a chain of three bones each
CHAINS = {"L": [("SzalL1", Vector((0.20, 0.72, 1.74)), Vector((0.30, 0.68, 0.98))),
                ("SzalL2", Vector((0.30, 0.68, 0.98)), Vector((0.36, 0.74, 0.16))),
                ("SzalL3", Vector((0.36, 0.74, 0.16)), Vector((0.44, 0.82, -1.00)))],
          "R": [("SzalR1", Vector((0.06, 0.72, 1.74)), Vector((-0.10, 0.68, 1.05))),
                ("SzalR2", Vector((-0.10, 0.68, 1.05)), Vector((-0.20, 0.74, 0.35))),
                ("SzalR3", Vector((-0.20, 0.74, 0.35)), Vector((-0.30, 0.80, -0.60)))]}
# pose -> bone -> (pitch back, roll to the wearer's left), degrees; in the run the ends stream in two different waves
SWING = {"rest": {}, "walk": {"SzalL1": (9, 3), "SzalL2": (11, 1), "SzalL3": (8, -3), "SzalR1": (6, -3), "SzalR2": (14, -3), "SzalR3": (12, 2)},
         "run": {"SzalL1": (30, 7), "SzalL2": (30, 4), "SzalL3": (-20, 5), "SzalR1": (22, -7), "SzalR2": (18, -6), "SzalR3": (34, -8)}}


# v3: both ends lean to the wearer's right and cross under a slung weapon high up, where they hardly swing
CHAINS_3 = {"L": [("SzalL1", Vector((0.16, 0.72, 1.74)), Vector((0.00, 0.66, 1.00))),
                  ("SzalL2", Vector((0.00, 0.66, 1.00)), Vector((0.02, 0.70, 0.16))),
                  ("SzalL3", Vector((0.02, 0.70, 0.16)), Vector((0.08, 0.76, -1.00)))],
            "R": [("SzalR1", Vector((0.06, 0.72, 1.74)), Vector((-0.26, 0.65, 1.05))),
                  ("SzalR2", Vector((-0.26, 0.65, 1.05)), Vector((-0.38, 0.69, 0.35))),
                  ("SzalR3", Vector((-0.38, 0.69, 0.35)), Vector((-0.46, 0.75, -0.60)))]}
SWING_3 = {"rest": {}, "walk": {"SzalL1": (7, 0), "SzalL2": (9, 0), "SzalL3": (8, -2), "SzalR1": (6, -2), "SzalR2": (12, -2), "SzalR3": (10, 0)},
           "run": {"SzalL1": (22, -2), "SzalL2": (24, -3), "SzalL3": (-16, -2), "SzalR1": (18, -4), "SzalR2": (16, -4), "SzalR3": (26, -5)}}


def is_3():
    return VARIANT == "v3"


def plum():
    return main_override or (PLUM_3 if is_3() else PLUM)


def pal():
    return {"main": GRAPH, "main_d": GRAPH_D, "main_l": GRAPH_L, "thread": ASH, "acc": plum(), "acc_d": PLUM_D, "acc_l": PLUM_L,
            "hat": GRAPH, "hat_d": GRAPH_D, "hat_l": GRAPH_L}


U.pal = W.pal = pal  # the shared painter layers take this outfit's colours


def is_b():
    return VARIANT == "v1b"


# ---------------------------------------------------------------------------------------------------------------
# geometry helpers


def pt_tube(path, radii, sides, up=None, flat=1.0):
    """Rings along a path without twist (parallel transport); point 0 of every ring looks along `up`."""
    m = len(path)
    tg = [(path[min(k + 1, m - 1)] - path[max(k - 1, 0)]).normalized() for k in range(m)]
    u = up if up is not None else (Z if abs(tg[0].z) < 0.9 else X)
    rows = []
    for k in range(m):
        u = (u - tg[k] * u.dot(tg[k])).normalized()
        v = tg[k].cross(u)
        r = radii[k]
        rows.append([path[k] + u * (math.cos(a) * r * flat) + v * (math.sin(a) * r)
                     for a in [2 * math.pi * i / sides for i in range(sides)]])
    return rows


def tatter(n, seed, seg=(3, 6), depth=(0.12, 0.40), wave=0.03, ends=True):
    """How far each point of a torn hem is pulled up: tongues of uneven width with a sharp slit between them."""
    r = random.Random(seed)
    dz = [r.uniform(-wave, wave) for _ in range(n)]
    i = r.randint(*seg) if ends else r.randint(1, seg[1] - 1)
    while i < n - 1:
        d = r.uniform(*depth)
        dz[i] = d
        k = r.choice((-1, 1))
        if 0 < i + k < n - 1:
            dz[i + k] = d * r.uniform(0.30, 0.55)
        i += r.randint(*seg)
    return dz


def radial(q):
    return Vector((q.x, q.y, 0)).normalized()


TP = [(0.30, 0.690, 0.462, 0.000, 2.40), (0.50, 0.668, 0.448, 0.000, 2.40), (0.72, 0.690, 0.450, 0.000, 2.40),
      (0.95, 0.780, 0.474, -0.010, 2.40), (1.18, 0.870, 0.488, -0.018, 2.45), (1.36, 0.908, 0.486, -0.015, 2.45),
      (1.52, 0.894, 0.464, -0.010, 2.45), (1.66, 0.802, 0.420, 0.000, 2.40), (1.76, 0.652, 0.368, 0.010, 2.30),
      (1.85, 0.500, 0.336, 0.010, 2.10)]


def on_torso(t, z, out=0.0):
    zs = [q[0] for q in TP]
    a, b, cy, n = (interp(z, zs, [q[k] for q in TP]) for k in (1, 2, 3, 4))
    x, y = G.se(math.radians(t), a + out, b + out, n)
    return Vector((x, y + cy, z))


SK_Z = [0.50, 0.24, -0.04, -0.34, -0.64, -0.94]
SK_A = [0.690, 0.715, 0.752, 0.822, 0.895, 0.960]
SK_B = [0.470, 0.512, 0.576, 0.640, 0.694, 0.740]
SK_CY = [0.0, 0.0, 0.010, 0.020, 0.030, 0.040]
SK_AMP = [0.0, 0.010, 0.024, 0.038, 0.050, 0.060]
SK_N = 2.3


def skirt_at(z):
    zs = SK_Z[::-1]
    return tuple(interp(z, zs, q[::-1]) for q in (SK_A, SK_B, SK_CY, SK_AMP))


def on_skirt(t, z, out=0.0):
    a, b, cy, amp = skirt_at(z)
    x, y = G.se(math.radians(t), a + amp + out, b + amp + out, SK_N)
    return Vector((x, y + cy, z))


skirt_w = U.skirt_like


# ---------------------------------------------------------------------------------------------------------------
# L1 under the jacket


def build_piece_flip(p, size, slot_index):
    v, f, uv, sl = _build(p, size, slot_index)
    if getattr(p, "flip", False):
        f, uv = [tuple(reversed(q)) for q in f], [list(reversed(u)) for u in uv]
    return v, f, uv, sl


_build = G.build_piece
G.build_piece = build_piece_flip


def under():
    L = "L1_Spodnia"
    pcs = [p for p in U.shirt() if p.name.startswith("trousers_")]
    for p in pcs:
        p.layer, p.style = L, "trousers"
    rows = [G.ring(Vector((0, 0.01, z)), a, b, 2.1, 14) for z, a, b in
            ((1.66, 0.620, 0.410), (1.78, 0.540, 0.380), (1.88, 0.470, 0.365), (1.96, 0.440, 0.355), (1.965, 0.400, 0.320))]
    pcs.append(Piece("collar", L, "linen", "collar", "UpperTorso", rows=rows, closed=True, inside=Vector((0, 0, 1.8))))
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# L2 the quilted jacket


def hem_dz(t):
    """The slanted hem: long over the right thigh and behind, high over the left."""
    c = math.cos(math.radians(t))
    return 0.20 + 0.20 * c - 0.05 * math.sin(math.radians(t))


def jacket():
    L = "L2_Kurta"
    pcs = []
    rows = [G.ring(Vector((0, cy, z)), a, b, n, 20) for z, a, b, cy, n in TP]
    pcs.append(Piece("jacket_torso", L, "linen", "jacket_torso", torso_w, rows=rows, closed=True, inside=Vector((0, 0, 1.0))))
    # the front laps over to the right, its bound edge runs from the throat to the right hip
    rows = []
    for z in (0.42, 0.66, 0.90, 1.12, 1.32, 1.50, 1.64, 1.73):
        t0 = interp(z, [0.42, 1.08, 1.73], [-128.0, -112.0, -84.0])
        rows.append([on_torso(lerp(t0, -30.0, (i / 6) ** 1.2), z, 0.026 * (1 - 0.8 * i / 6)) for i in range(7)])
    pcs.append(Piece("jacket_wrap", L, "linen", "jacket_wrap", torso_w, rows=rows, closed=False, inside=Vector((0, 0.1, 1.0)),
                     double={"thick": 0.024, "rim_only": True, "style": "jacket_wrap"}))
    C = 41
    rows, cents, amps = [], [], []
    for z in SK_Z[::-1]:
        a, b, cy, amp = skirt_at(z)
        g = interp(z, SK_Z[::-1], [17.0, 13.5, 10.0, 6.5, 3.5, 1.5])
        rows.append(G.ring(Vector((0, cy, z)), a, b, SK_N, C, -108 + g, 252 - g))
        cents.append(Vector((0, cy, z)))
        amps.append(amp)
    rows, F = K.fold_rows(rows, cents, amps, 9, phase=0.9, edge_fade=0.05, closed=False)
    tz = tatter(C, 17, (4, 7), (0.10, 0.26))
    for i in range(C):
        up = hem_dz(math.degrees(math.atan2(rows[0][i].y, rows[0][i].x))) + tz[i]
        col = [rows[j][i].copy() for j in range(len(rows))]
        zs = [q.z for q in col]
        for j in range(len(rows) - 2):  # the lower rows slide up the cone they lie on
            z = zs[j] + up * (1 - j / (len(rows) - 2))
            rows[j][i] = Vector([interp(z, zs, [q[k] for q in col]) for k in (0, 1)] + [z])
    pcs.append(Piece("jacket_skirt", L, "linen", "jacket_skirt", skirt_w, rows=rows, closed=False, fold=F, inside=Vector((0, 0, -0.2)),
                     double={"thick": 0.026, "style": "lining", "slot": "linen", "density": 0.45}))
    for side, sx in (("Left", 1.0), ("Right", -1.0)):
        wt = K.w_arm(side)
        rows, c = [], []
        for z, r in ((0.700, 0.262), (0.712, 0.284), (0.80, 0.280), (0.92, 0.272), (1.06, 0.280), (1.20, 0.282), (1.32, 0.274)):
            cc = Vector((sx * (0.955 - 0.05 * max(0.0, z - 1.0)), 0.0, z))
            rows.append(G.ring(cc, min(r, 0.268), r, 2.1, 14))
            c.append(cc)
        for z in (1.45, 1.55, 1.61, 1.650):
            e = math.sqrt(max(0.0, 1.0 - ((z - 1.36) / 0.33) ** 2))
            outer, inner = 0.875 + 0.30 * e, interp(z, [1.43, 1.53, 1.60, 1.650], [0.80, 0.79, 0.75, 0.71])
            cc = Vector((sx * (outer + inner) / 2, 0.0, z))
            rows.append(G.ring(cc, (outer - inner) / 2, 0.258 * e, 2.1, 14))
            c.append(cc)
        rows, F = K.fold_rows(rows, c, [0.004, 0.012, 0.018, 0.018, 0.014, 0.010, 0.005, 0, 0, 0, 0], 5, phase=1.0 * sx)
        pcs.append(Piece("sleeve_" + side, L, "linen", "sleeve", wt, rows=rows, closed=True, fold=F,
                         caps=(None, Vector((sx * 0.84, 0, 1.690)))))
    pcs += lames()
    return pcs


def lames():
    """Three leather lames on the right shoulder, laced one under another."""
    pcs = []
    c0, R = Vector((-0.93, 0.0, 1.34)), (0.330, 0.340, 0.385)

    def at(el, az, out):
        e, a = math.radians(el), math.radians(az)
        return c0 + Vector((-math.cos(e) * math.cos(a) * (R[0] + out), math.cos(e) * math.sin(a) * (R[1] + out), math.sin(e) * (R[2] + out)))

    def wt(p):
        k = lerp(0.88, 0.35, ss(1.36, 1.70, p.z))
        return {"RightUpperArm": k, "UpperTorso": 1 - k}
    for i, (e0, e1, half) in enumerate(((-26, 12, 78), (2, 42, 84), (31, 74, 88))):
        rows = []
        for k, el in enumerate((e0, lerp(e0, e1, 0.5), e1)):
            out = 0.012 + 0.016 * i + (0.034, 0.014, 0.0)[k]
            rows.append([at(el + (3.0 * abs(u) ** 2 * (k == 0)), half * u, out) for u in [-1 + 2 * m / 8 for m in range(9)]])
        pcs.append(Piece(f"lame_{i}", "L2_Kurta", "leather", "lame", wt, rows=rows, closed=False, inside=c0,
                         double={"thick": 0.022, "rim_only": True, "style": "lame"}, share="lame"))
        for m, az in enumerate((-58, 58)):
            q = at(e1 - 12, az, 0.020 + 0.016 * i)
            pcs.append(stud(q, (q - c0), 0.026, f"lame_stud_{i}{m}", "L2_Kurta", K.w_fixed(wt(q)), n=6))
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# L3 the hood

HC = Vector((0.0, 0.0, 2.54))  # the head's middle
# the line over the crown from the rim to the nape (y, z): it climbs to a point behind the head and breaks under it
# the line over the crown from the rim to the nape (y, z): the cloth sags behind the crown, climbs once more and falls
# in a point that breaks sharply over the nape
CREST = [(-0.815, 2.880), (-0.720, 3.035), (-0.520, 3.170), (-0.260, 3.245), (0.030, 3.265), (0.290, 3.215), (0.500, 3.120), (0.740, 3.125), (0.980, 3.080),
         (1.160, 2.900), (1.215, 2.620), (1.010, 2.700), (0.700, 2.700), (0.735, 2.470), (0.690, 2.260), (0.680, 2.000)]
CREST_B = [(-0.815, 2.880), (-0.720, 3.035), (-0.520, 3.180), (-0.260, 3.270), (0.030, 3.290), (0.300, 3.260), (0.520, 3.170), (0.690, 3.020), (0.780, 2.840),
           (0.820, 2.660), (0.850, 2.500), (0.780, 2.420), (0.720, 2.400), (0.790, 2.280), (0.700, 2.160), (0.680, 2.000)]
FOOT = [(0.615, -0.640), (0.665, -0.520), (0.690, -0.390), (0.700, -0.250), (0.705, -0.110), (0.705, 0.030), (0.705, 0.170), (0.700, 0.300), (0.680, 0.420),
        (0.640, 0.520), (0.585, 0.590), (0.510, 0.640), (0.420, 0.670), (0.320, 0.690), (0.210, 0.695), (0.090, 0.700)]
HOOD_C = 23


# v3: the rim higher over the brow; under the point the cloth falls in folds instead of a hollow
CREST_3 = [(-0.800, 3.010), (-0.715, 3.110), (-0.520, 3.205), (-0.260, 3.260), (0.030, 3.275), (0.290, 3.235), (0.500, 3.150), (0.740, 3.130), (0.980, 3.070),
           (1.150, 2.890), (1.200, 2.620), (1.000, 2.640), (0.860, 2.560), (0.820, 2.400), (0.760, 2.220), (0.690, 2.000)]


def hood_grid():
    crest = CREST_B if is_b() else CREST_3 if is_3() else CREST
    rows, half = [], HOOD_C // 2
    for k, ((yc, zc), (b, yb)) in enumerate(zip(crest, FOOT)):
        zb = 1.86 if k > 2 else 1.98 - 0.04 * k
        flap = 0.0 if is_b() else ss(6.0, 9.0, k) * ss(12.5, 10.5, k)  # the point: only its middle leaves the back of the head
        row = []
        for i in range(HOOD_C):
            s = -1.0 if i < half else 1.0
            e = 1 - abs(i - half) / half
            a = math.radians(90.0 * e)
            u = ss(35.0, 80.0, math.degrees(a))
            px = lerp(lerp(0.66, 1.12, u), 1.45, flap)
            cx, sz = max(0.0, math.cos(a)) ** px, max(0.0, math.sin(a)) ** lerp(0.74, 0.95, flap)
            yh = lerp(yb, min(yc, 0.700), sz ** 0.7)  # where the row would lie without the point
            y = lerp(yh, yc, sz ** lerp(1.0, 5.5, flap)) if yc > 0.700 else yh
            row.append(Vector((s * b * cx, y, lerp(zb, zc, sz))))
        rows.append(row)
    if not is_b():  # the point has slumped to the wearer's right
        for k, row in enumerate(rows):
            for q in row:
                q.x -= 0.20 * ss(0.60, 1.15, q.y) * ss(2.35, 2.75, q.z) + 0.05 * ss(-0.2, 0.6, q.y) * ss(2.9, 3.1, q.z)
    return rows


HOOD_FOLDS = ((-0.20, 0.11, 0.55), (0.12, 0.15, 0.85), (0.44, 0.17, 1.0), (0.78, 0.14, 0.8))  # angle round the point (0 level, 1 straight down), half width, height


def hood_fold(q, m, right):
    """The folds fan out from under the point towards the face and the jaw; the two sides differ."""
    d = q - Vector((0, 0.72, 2.90))
    ph = math.atan2(-d.z, max(1e-3, -d.y)) / (math.pi / 2) + (0.05 if right else -0.03)
    ph += 0.05 * math.sin(3.2 * d.length)
    v = -0.4
    for c, w, h in HOOD_FOLDS:
        x = (ph - c) / w
        v = max(v, h - (h + 0.4) * abs(x) ** 1.15 if abs(x) < 1 else -0.4)
    return v * ss(0.10, 0.50, d.length) * ss(0.06, 0.30, m)


def hood():
    L = "L3_Kaptur"
    pcs = []
    rows = hood_grid()
    half = HOOD_C // 2
    for row in rows:  # gathered at the neck, under the scarf
        for q in row:
            f = lerp(0.84, 1.0, ss(1.96, 2.34, q.z))
            q.x, q.y = q.x * f, q.y * f
    if is_3():  # an even outline: each point drawn towards its neighbours, the middle of the point stays
        for _ in range(2):
            o = [[q.copy() for q in row] for row in rows]
            for k in range(1, len(rows) - 1):
                for i in range(1, HOOD_C - 1):
                    if abs(i - half) > 1:
                        rows[k][i] = o[k][i] * 0.5 + (o[k - 1][i] + o[k + 1][i] + o[k][i - 1] + o[k][i + 1]) * 0.125
    gap = 0.100 if is_3() else 0.066
    fa = 0.55 if is_3() else 1.0  # how deep the folds go
    K.push_out_head(rows, HEAD["bvh"], gap, HC)
    F = []
    for k, row in enumerate(rows):
        f = []
        for i, q in enumerate(row):
            m = abs(i - half) / half
            v = hood_fold(q, m, i < half) * ss(-0.3, 2.0, k) * lerp(0.35, 1.0, ss(2.02, 2.32, q.z))
            # the crown: pleats that run together at the point, unlike on the two sides
            cw = ss(1.2, 4.5, k) * ss(10.5, 7.5, k) * ss(0.02, 0.12, m) * ss(0.62, 0.42, m) * (0 if is_b() else 1)
            v2 = cw * (math.cos(m * 21.0 - 2.6 + 0.10 * k) if i < half else math.cos(m * 17.0 - 1.4 - 0.12 * k))
            f.append(max(-1.0, min(1.0, v * 1.1 + 0.95 * v2)))
            out = Vector((q.x, q.y * 0.6, 0)).normalized() if q.z < 2.9 else (q - HC).normalized()
            row[i] = q + out * (fa * (0.115 * max(v, -0.10) + (0.026 + 0.036 * ss(3.5, 6.5, k)) * (v2 + 0.55 * cw)))
            if i == half and not is_b():  # the crest stands clear of the pleats beside it
                row[i] += Z * (0.050 * ss(0.5, 3.0, k) * ss(8.5, 5.5, k))
            if k > 11:  # the slack at the nape lies in level rolls
                row[i] += Y * ((0.045 if is_3() else 0.030) * math.sin(k * 2.6 + 3 * m) * ss(0.7, 0.2, m))
            if is_b():
                row[i] += X * (0.20 * ss(4, 8, k) * ss(14, 10, k) * ss(1.0, 0.2, m))
        F.append(f)
    K.push_out_head(rows, HEAD["bvh"], gap, HC)
    r = random.Random(5)
    for i, q in enumerate(rows[0]):  # the rim is not a clean arch: a dip over the brow, the sides belly forward unevenly
        m = abs(i - half) / half
        q.z -= (0.015 if is_3() else 0.040) * max(0.0, 1 - m / 0.20) + 0.012 * fa * r.uniform(-1, 1) * ss(0, 0.3, m)
        q.y -= (0.060 if i < half else 0.035) * math.sin(math.pi * min(1, m * 1.1)) ** 2 + 0.014 * fa * r.uniform(-1, 1)
        q.x *= 1 + 0.035 * ss(0.3, 0.7, m)
    pcs.append(Piece("hood", L, "linen", "hood", "Head", rows=rows, closed=False, fold=F, inside=HC))
    # its lining, only as deep as one can look past the face
    def to_head(q):
        h = HEAD["bvh"].find_nearest(q)[0]
        if is_3():  # the lining too stays 0.065 off the head
            d = (h - q).length
            return (h - q) * (max(0.0, min(0.060, d - 0.065)) / max(1e-3, d))
        return (h - q) * min(0.72, 0.060 / max(1e-3, (h - q).length))
    inner = [[q + (to_head(q) if k else Vector()) for q in row] for k, row in enumerate(rows[:5])]
    p = Piece("hood_in", L, "linen", "hood_in", "Head", rows=inner, closed=False, inside=HC)
    p.flip = True
    pcs.append(p)
    # the turned hem round the face
    path = [q + Y * 0.012 for q in rows[0]]
    pcs.append(Piece("hood_hem", L, "linen", "hood_hem", "Head", rows=pt_tube(path, [0.042 + 0.008 * math.sin(i * 1.7) for i in range(len(path))], 5, up=-Y),
                     closed=True, uvmode="norm", inside=HC, caps=(path[0], path[-1])))
    # the crest seam: a narrow strip of leather sewn over it from the rim to the point
    ks = range(3, 11)
    rr = []
    for k in ks:
        c, a, b = rows[k][half], rows[k][half - 1], rows[k][half + 1]
        tg = (rows[k + 1][half] - rows[k - 1][half]).normalized()
        up = (b - a).cross(tg).normalized()
        if up.dot(c - HC) < 0:
            up = -up
        h = 0.4 if is_3() and k == ks[0] else 1.0  # its front end lies down on the cloth
        rr.append([c + (a - c).normalized() * 0.050 + up * 0.008 * h, c + up * 0.022 * h, c + (b - c).normalized() * 0.050 + up * 0.008 * h])
    pcs.append(Piece("crest", L, "leather", "crest", "Head", rows=rr, closed=False, inside=HC,
                     double={"thick": 0.02, "rim_only": True, "style": "crest"}))
    # a steel weight on the point
    k = 8 if is_b() else 10
    t0, d = rows[k][half].copy(), (rows[k][half] - rows[k - 1][half]).normalized()
    pcs.append(Piece("tip", L, "iron", "iron", "Head", rows=G.lathe(t0 - d * 0.050, d, [(0.050, 0.0), (0.060, 0.030), (0.046, 0.085), (0.020, 0.150)], 7), closed=True,
                     uvmode="norm", inside=t0 + d * 0.03, caps=(None, t0 + d * 0.125)))
    # the drawstring: two eyelets at the jaw and cords falling on the scarf
    for i, s in ((2, 1), (HOOD_C - 3, -1)):
        q = rows[1][i]
        o = (q - HC).normalized()
        pcs.append(stud(q + o * 0.008, o, 0.034, f"eyelet_{i}", L, "Head", n=6))
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# L4 the scarf


def loop(name, at, ab, style, n=24, sides=8, seed=1, lobes=0.16):
    """A wound loop of crumpled cloth: at(t) = its middle at angle t, ab(t) = its half thickness and half height."""
    r = random.Random(seed)
    ph = [r.uniform(0, 6.28) for _ in range(3)]
    rows = []
    for i in range(n):
        t = 90.0 + 360.0 * i / n
        c, (a, b), o = at(t), ab(t), U.outward(t)
        row = []
        for k in range(sides):
            al = 2 * math.pi * k / sides
            q = 1 + lobes * math.sin(3 * al + ph[0] + math.radians(t) * 2) + 0.5 * lobes * math.sin(math.radians(t) * 5 + ph[1] + al)
            row.append(c + o * (a * q * math.cos(al)) + Z * (b * q * math.sin(al) + 0.02 * math.sin(math.radians(t) * 3 + ph[2])))
        rows.append(row)
    rows.append([q.copy() for q in rows[0]])
    return Piece(name, "L4_Szal", "linen", style, "UpperTorso", rows=rows, closed=True, uvmode="norm", inside=None)


def ell(t, a, b, cy=0.0):
    x, y = G.se(math.radians(t), a, b, 2.2)
    return Vector((x, y + cy, 0))


def tail_piece(side):
    """One end of the scarf: a ribbon pleated lengthwise, wavy down its length, torn at the end."""
    ch = CHAINS[side]
    s_ = 1 if side == "L" else -1
    z1 = -1.12 if side == "L" else -0.62
    R, C = 13, 5
    r = random.Random(31 if side == "L" else 37)
    knots = [ch[0][1]] + [b[2] for b in ch]
    zz = [q.z for q in knots][::-1]
    rows = []
    for j in range(R):
        t = 1 - j / (R - 1)
        z = lerp(1.80, z1, t)
        x = interp(z, zz, [q.x for q in knots][::-1]) + 0.035 * math.sin(t * 7 + s_)
        y = interp(z, zz, [q.y for q in knots][::-1]) + 0.045 * math.sin(t * 9.5 + (0.5 if s_ > 0 else 2.6)) * ss(0.12, 0.4, t)
        w = interp(t, [0, 0.10, 0.35, 0.75, 1.0], [0.15, 0.25, 0.37, 0.44, 0.47]) * (1.0 if s_ > 0 else 0.92)
        yaw = 0.30 * math.sin(t * 5 + 1.2 * s_)
        row = []
        for i in range(C):
            u = -1 + 2 * i / (C - 1)
            pl = 0.050 * math.cos(math.pi * u * 1.5 + 2.2 * t + s_) * ss(-0.1, 0.35, t)
            row.append(Vector((x + u * w / 2 * math.cos(yaw), y + u * w / 2 * math.sin(yaw) * 0.6 + pl, z + 0.025 * math.sin(3 * u + 6 * t))))
        rows.append(row)
    for i, d in enumerate((0.05, 0.24, -0.04, 0.34, 0.08) if s_ > 0 else (0.10, 0.02, 0.30, 0.06, 0.20)):
        rows[0][i].z += d
        rows[1][i].z += d * 0.35

    def wt(p):
        w = {}
        z = p.z
        a = ss(1.86, 1.55, z)
        b = ss(ch[1][1].z + 0.34, ch[1][1].z - 0.34, z)
        c = ss(ch[2][1].z + 0.36, ch[2][1].z - 0.36, z)
        for bn, v in (("UpperTorso", 1 - a), (ch[0][0], a * (1 - b)), (ch[1][0], b * (1 - c)), (ch[2][0], b * c)):
            if v > 1e-4:
                w[bn] = v
        return w
    F = [[math.cos(math.pi * (-1 + 2 * i / (C - 1)) * 1.5 + 2.2 * (1 - j / (R - 1)) + s_) for i in range(C)] for j in range(R)]
    return Piece("tail_" + side, "L4_Szal", "linen", "tail_" + side, wt, rows=rows, closed=False, fold=F, inside=Vector((0.1, -0.5, 0.3)),
                 double={"thick": 0.022, "style": "tail_in", "slot": "linen", "density": 0.6})


def scarf():
    pcs = [loop("scarf_low", lambda t: ell(t, 0.745, 0.625, 0.01) + Z * (1.855 - 0.20 * ss(0.1, 1.0, -math.sin(math.radians(t + 18))) + 0.03 * math.sin(math.radians(2 * t))),
                lambda t: (0.125, 0.165 + 0.030 * max(0.0, -math.sin(math.radians(t)))), "scarf", 26, 8, 3),
           loop("scarf_top", lambda t: ell(t, 0.690, 0.680, 0.01) + Z * (2.045 - 0.14 * ss(-0.1, 1.0, -math.sin(math.radians(t - 14))) - 0.03 * math.cos(math.radians(t))),
                lambda t: (0.115, 0.135), "scarf", 24, 7, 8)]
    # the knot at the nape
    c = Vector((0.55, 0.62, 1.84)) if is_b() else Vector((0.13, 0.83, 1.88))
    rows = pt_tube([c + X * d for d in (-0.150, -0.105, 0.0, 0.105, 0.150)], [0.075, 0.120, 0.138, 0.118, 0.072], 8, up=Y, flat=0.80)
    pcs.append(Piece("knot", "L4_Szal", "linen", "knot", "UpperTorso", rows=rows, closed=True, uvmode="norm", inside=c, caps=(c - X * 0.155, c + X * 0.155)))
    pcs += [tail_piece("L"), tail_piece("R")]
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# L5 the crossed belts and knives


def baldric(s_, out, n=30):
    """A belt over the shoulder s_ (+1 left) to the other hip: the torso cut by a plane."""
    pts, out0 = [], out
    for i in range(n):
        t = 90.0 + 360.0 * i / n
        lo, hi = 0.42, 1.84
        if is_3():  # drawn tight on the back
            out = out0 - 0.028 * ss(0.10, 0.60, math.sin(math.radians(t)))
        for _ in range(24):
            z = (lo + hi) / 2
            x = on_torso(t, z, out).x * s_
            if z < 1.00 + (1.18 if x > 0 else 0.66) * x:
                lo = z
            else:
                hi = z
        pts.append(on_torso(t, (lo + hi) / 2, out))
    return pts


def belt_strip(name, pts, width, style, layer="L5_Pasy"):
    m = len(pts)
    rows = [[], [], [], []]
    for k, q in enumerate(pts):
        tg = (pts[(k + 1) % m] - pts[k - 1]).normalized()
        o = (radial(q) + Z * 0.8 * ss(1.55, 1.80, q.z)).normalized()
        sd = tg.cross(o).normalized()
        if sd.z < 0:
            sd = -sd
        for j, (a, d) in enumerate(((-0.5, -0.026), (-0.46, 0.0), (0.46, 0.0), (0.5, -0.026))):
            rows[j].append(q + sd * (width * a) + o * d)
    return Piece(name, layer, "leather", style, torso_w, rows=rows, closed=True, inside=Vector((0, 0, 1.05)))


def knife(name, c, o, dn, wt, k=1.0, layer="L5_Pasy"):
    """A throwing knife: a leaf blade through a leather loop, a cord-wound grip, a ring."""
    o, dn = o.normalized(), (dn - o * dn.dot(o)).normalized()
    sd = o.cross(dn)
    pcs = []
    rows = []
    for d, w, h in ((-0.030, 0.026, 0.012), (0.055, 0.050, 0.016), (0.150, 0.046, 0.014)):
        p = c + dn * (d * k) + o * 0.022
        rows.append([p - sd * w * k, p + o * h, p + sd * w * k, p - o * h * 0.6])
    pcs.append(Piece(name + "_blade", layer, "iron", "blade", wt, rows=rows, closed=True, uvmode="norm", inside=c + dn * 0.06 + o * 0.022,
                     caps=(None, c + dn * (0.265 * k) + o * 0.022), share="blade"))
    g = [c - dn * (d * k) + o * 0.024 for d in (0.030, 0.095, 0.160)]
    pcs.append(Piece(name + "_grip", layer, "thread", "grip", wt, rows=pt_tube(g, [0.024, 0.021, 0.025], 5, up=o), closed=True, uvmode="norm", inside=g[1], share="grip"))
    rc = c - dn * (0.200 * k) + o * 0.024
    ring_ = [rc + dn * (0.040 * math.cos(a)) + sd * (0.040 * math.sin(a)) for a in [2 * math.pi * q / 6 for q in range(6)]]
    pcs.append(tube(ring_, 0.012, 3, name + "_ring", layer, "iron", "iron", wt, closed=True, share="kring", inside=rc))
    # the loop that holds it on the belt
    path = [c + sd * 0.064 - o * 0.010 + dn * 0.030, c + sd * 0.040 + o * 0.040 + dn * 0.030, c - sd * 0.040 + o * 0.040 + dn * 0.030, c - sd * 0.064 - o * 0.010 + dn * 0.030]
    pcs.append(strip(name + "_loop", layer, "leather", "kloop", wt, path, dn, 0.060, 0.010, c - o * 0.2, share="kloop"))
    return pcs


def belts():
    L = "L5_Pasy"
    a, b = baldric(1, 0.072), baldric(-1, 0.092)
    pcs = [belt_strip("baldric_a", a, 0.125, "baldric"), belt_strip("baldric_b", b, 0.125, "baldric")]

    def spot(pts, z, front=True):
        best = min((q for q in pts if (q.y < -0.2) == front), key=lambda q: abs(q.z - z))
        i = pts.index(best)
        p, q = pts[i - 1], pts[(i + 1) % len(pts)]
        c = best if abs(best.z - z) < 1e-3 else None
        for u, v in ((p, best), (best, q)):
            if (u.z - z) * (v.z - z) <= 0 and abs(u.z - v.z) > 1e-6:
                c = u + (v - u) * ((z - u.z) / (v.z - u.z))
        c = c or best
        tg = (q - p).normalized()
        o = radial(Vector((c.x * 0.5, c.y, 0)))
        dn = o.cross(tg)
        if dn.z > 0:
            dn = -dn
        return c, o, (dn * 0.45 - Z).normalized(), tg
    for i, z in enumerate((1.33, 1.16, 0.80, 0.64)):
        c, o, dn, _ = spot(a, z)
        pcs += knife(f"kn_a{i}", c + o * 0.004, o, dn, K.w_fixed(torso_w(c)))
    for i, z in enumerate((1.33, 1.16, 0.72)):
        c, o, dn, _ = spot(b, z)
        pcs += knife(f"kn_b{i}", c + o * 0.004, o, dn, K.w_fixed(torso_w(c)))
    # the steel ring where they cross, front and back
    for nm, y in (("front", -1), ("back", 1)):
        q = min(((p + r_) / 2 for p in a for r_ in b if p.y * y > 0.2 and (p - r_).length < 0.16 and abs(p.x) < 0.2), key=lambda p: abs(p.x), default=on_torso(-90 * -y, 1.0, 0.06))
        o = Y * y
        c = q + o * 0.030
        ring_ = [c + X * (0.092 * math.cos(t)) + Z * (0.092 * math.sin(t)) for t in [2 * math.pi * k / 10 for k in range(10)]]
        pcs.append(tube(ring_, 0.021, 4, "xring_" + nm, L, "iron", "iron", "UpperTorso", closed=True, share="xring", inside=c))
        pcs.append(stud(c - o * 0.008, o, 0.052, "xstud_" + nm, L, "UpperTorso", "leather_dark", "leather", 7, "xstud"))
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# L6 sash, belt and what hangs on it

BZ = 0.30


def belt_pt(t, out=0.0, z=0.0):
    p = on_torso(t, 0.34, 0.034 + out)
    p.z = BZ + z - 0.035 * math.cos(math.radians(t) - 0.5)
    return p


def hang_w(t, z=-0.05):
    return K.w_fixed(skirt_w(on_skirt(t, z)))


def cord(name, pts, wt, r=0.013, style="string", layer="L6_Pas", share=None):
    return Piece(name, layer, "thread", style, wt, rows=pt_tube(pts, [r] * len(pts), 3), closed=True, uvmode="norm",
                 inside=pts[len(pts) // 2], share=share or style + str(len(pts)))


def gear():
    L = "L6_Pas"
    pcs = []
    rows = []
    for k, (z, d) in enumerate(((-0.155, -0.020), (-0.140, 0.014), (-0.050, 0.004), (0.030, 0.018), (0.110, 0.006), (0.185, 0.014), (0.200, -0.020))):
        rows.append([belt_pt(90 + 360 * i / 26, d + 0.006 * math.sin(i * 1.9 + k * 2.1), z + 0.012 * math.sin(i * 0.9 + k)) for i in range(26)])
    pcs.append(Piece("sash", L, "linen", "sash", torso_w, rows=rows, closed=True, inside=Vector((0, 0, BZ))))
    rows = [[], [], [], []]
    for i in range(26):
        t = 90.0 + 360.0 * i / 26
        for k, (dr, dz) in enumerate(((0.006, -0.072), (0.034, -0.064), (0.034, 0.064), (0.006, 0.072))):
            rows[k].append(belt_pt(t, dr, dz))
    pcs.append(Piece("belt", L, "leather", "belt", torso_w, rows=rows, closed=True, inside=Vector((0, 0, BZ))))
    c = belt_pt(-84, 0.040)
    pcs += Q.buckle(c, U.outward(-84), 0.20, 0.19, "buckle", L, torso_w, 0.018)
    # the sash's knot and short torn ends at the left front
    t = -70.0
    o = U.outward(t)
    c = belt_pt(t, 0.050)
    for k, (dt, z1, w) in enumerate(((3.0, -0.52, 0.16), (-6.0, -0.36, 0.14))):
        wt = hang_w(t + dt, -0.2)
        rows = []
        for j, z in enumerate((z1, z1 + 0.10, (z1 + 0.2) / 2, 0.10, 0.24)):
            q = on_skirt(t + dt, z, 0.050 + 0.018 * (j % 2)) if z < 0.2 else belt_pt(t + dt, 0.045, -0.05)
            sd = Z.cross(o).normalized()
            h = w * (0.5 if j < 3 else 0.36 if j == 3 else 0.24)
            rows.append([q - sd * h + Z * (0.07 if j == 0 else 0), q + o * 0.022 + Z * (-0.03 if j == 0 else 0), q + sd * h + Z * (0.02 if j == 0 else 0)])
        pcs.append(Piece(f"sash_end_{k}", L, "linen", "sash_end", wt, rows=rows, closed=False, inside=Vector((0, 0, -0.2)),
                         double={"thick": 0.016, "rim_only": True, "style": "sash_end"}, share="sash_end"))
    # the pouch on the right front
    t = -132.0
    o, wt = U.outward(t), hang_w(-132.0, -0.12)
    c = on_skirt(t, -0.04, 0.135)
    sd = Z.cross(o).normalized()
    up = Z
    rows = []
    for z, w, d in ((-0.165, 0.100, 0.050), (-0.140, 0.140, 0.078), (0.0, 0.150, 0.088), (0.115, 0.138, 0.066), (0.150, 0.120, 0.045)):
        rows.append([c + up * z + sd * (math.copysign(abs(math.cos(a)) ** 0.6, math.cos(a)) * w) + o * (math.copysign(abs(math.sin(a)) ** 0.7, math.sin(a)) * d)
                     for a in [2 * math.pi * i / 10 for i in range(10)]])
    pcs.append(Piece("pouch", L, "leather", "pouch", wt, rows=rows, closed=True, inside=c, caps=(c - Z * 0.17, c + Z * 0.155)))
    fl = [[c + sd * (u * w) + o * d + Z * z for u in (-1, -0.35, 0.35, 1)] for z, w, d in ((-0.055, 0.070, 0.106), (0.03, 0.148, 0.102), (0.145, 0.150, 0.074), (0.175, 0.140, -0.020))]
    fl[0][1].z -= 0.03
    fl[0][2].z -= 0.03
    pcs.append(Piece("pouch_flap", L, "leather", "pouch_flap", wt, rows=fl, closed=False, inside=c, double={"thick": 0.014, "rim_only": True, "style": "pouch_flap"}))
    pcs.append(stud(c + o * 0.108 - Z * 0.055, o, 0.026, "pouch_stud", L, wt))
    for k in (-1, 1):
        pcs.append(strip(f"pouch_sling_{k}", L, "leather", "kloop", wt, [c + sd * (0.085 * k) + Z * 0.13 + o * 0.03, belt_pt(t + 7 * k, 0.070, -0.02), belt_pt(t + 7 * k, 0.050, 0.075)], sd, 0.05, 0.010,
                         c - o * 0.4, share="sling"))
    # the long dagger low across the left hip, its hilt forward
    t = -30.0
    wt = hang_w(-38.0, -0.14)
    a, b = on_skirt(-55, 0.10, 0.135), on_skirt(-16, -0.52, 0.125)
    d = (b - a).normalized()
    o = U.outward(-38)
    o = (o - d * o.dot(d)).normalized()
    sh = [a + d * x for x in (0.0, 0.03, 0.40, 0.54)]
    pcs.append(Piece("sheath", L, "leather", "sheath", wt, rows=pt_tube(sh, [0.054, 0.060, 0.050, 0.030], 6, up=o, flat=0.55), closed=True, uvmode="norm", inside=sh[1], caps=(a, sh[-1] + d * 0.04)))
    pcs.append(Piece("sheath_tip", L, "iron", "iron", wt, rows=pt_tube([sh[2] + d * 0.06, sh[3], sh[3] + d * 0.05], [0.055, 0.040, 0.016], 6, up=o, flat=0.60), closed=True, uvmode="norm", inside=sh[3], caps=(None, sh[3] + d * 0.06)))
    pcs.append(Piece("hilt", L, "thread", "grip_plum", wt, rows=pt_tube([a - d * 0.03, a - d * 0.13, a - d * 0.23], [0.034, 0.029, 0.036], 6, up=o), closed=True, uvmode="norm", inside=a - d * 0.1))
    pcs.append(Piece("guard", L, "iron", "iron", wt, rows=pt_tube([a - d * 0.035, a - d * 0.015, a + d * 0.005], [0.070, 0.078, 0.070], 6, up=o, flat=0.7), closed=True, uvmode="norm", inside=a - d * 0.015,
                     caps=(a - d * 0.035, a + d * 0.005)))
    pcs.append(Piece("pommel", L, "iron", "iron", wt, rows=G.lathe(a - d * 0.225, -d, [(0.034, 0.0), (0.050, 0.025), (0.030, 0.060)], 6), closed=True, uvmode="norm", inside=a - d * 0.25, caps=(None, a - d * 0.295)))
    for k, x in enumerate((0.08, 0.26)):
        q = a + d * x
        pcs.append(strip(f"sheath_sling_{k}", L, "leather", "kloop", wt, [q + o * 0.040, q + Z * 0.05 + o * 0.020, belt_pt(-50 + 20 * k, 0.064, 0.02)], d, 0.045, 0.010, q - o * 0.4, share="sling"))
    # the coil of rope and the grapple, behind the right hip
    t = 150.0
    o, wt = U.outward(t), hang_w(150.0, -0.12)
    c = on_skirt(t, -0.02, 0.110)
    sd = Z.cross(o).normalized()
    for k in range(3):
        path = [c + sd * (math.cos(a) * (0.150 + 0.012 * k)) + Z * (math.sin(a) * (0.195 - 0.01 * k)) + o * (0.030 * (k - 1) + 0.012 * math.sin(2 * a + k)) for a in [2 * math.pi * i / 12 for i in range(12)]]
        pcs.append(tube(path, 0.029, 4, f"rope_{k}", L, "thread", "rope", wt, closed=True, share="rope", inside=c))
    path = [c + Z * 0.21 + sd * math.cos(a) * 0.045 + o * math.sin(a) * 0.085 for a in [2 * math.pi * i / 6 for i in range(6)]]
    pcs.append(Piece("rope_tie", L, "leather", "kloop", wt, rows=[[q - Z * 0.055 for q in path], [q + (q - c).normalized() * 0.012 for q in path], [q + Z * 0.055 for q in path]], closed=True, inside=c + Z * 0.21))
    top = c + Z * 0.04 + o * 0.080 - sd * 0.02
    pcs.append(Piece("hook_stem", L, "iron", "iron", wt, rows=pt_tube([top + Z * 0.06, top - Z * 0.13, top - Z * 0.26], [0.018, 0.022, 0.026], 4), closed=True, uvmode="norm", inside=top - Z * 0.1,
                     caps=(top + Z * 0.07, None)))
    for k in range(3):
        a = math.radians(90 + 120 * k)
        e = sd * math.cos(a) + o * (math.sin(a) * 0.7 + 0.15)
        b0 = top - Z * 0.24
        p = [b0, b0 + e * 0.07 - Z * 0.045, b0 + e * 0.14 - Z * 0.010]
        pcs.append(Piece(f"hook_{k}", L, "iron", "iron", wt, rows=pt_tube(p, [0.024, 0.021, 0.016], 4), closed=True, uvmode="norm", inside=p[1], caps=(None, b0 + e * 0.155 + Z * 0.075), share="hook"))
    # clay smoke pellets on a cord, a ring of lock picks: right of the buckle
    t = -106.0
    wt = hang_w(t, -0.1)
    o = U.outward(t)
    pts = [belt_pt(t, 0.050, -0.03), on_skirt(t, 0.04, 0.075), on_skirt(t, -0.32, 0.075)]
    pcs.append(cord("pellet_cord", pts, wt, 0.013))
    for k, z in enumerate((-0.02, -0.15, -0.28)):
        q = on_skirt(t, z, 0.085)
        rr = 0.058 - 0.006 * (k == 1)
        pcs.append(Piece(f"pellet_{k}", L, "leather", "pellet", wt, rows=G.lathe(q, Z, [(rr * 0.6, -rr * 0.8), (rr, -rr * 0.15), (rr * 0.85, rr * 0.55)], 7), closed=True, uvmode="norm", inside=q,
                         caps=(q - Z * rr, q + Z * rr), share="pellet"))
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# L7 wraps, gloves, boots


def wrap_rows(cx, cy, prof, bands, n, sx, tilt=0.030, lift=0.022, phase=0.0):
    """A strip of cloth wound round a limb: every turn overlaps the next one, the turns run aslant."""
    zs = [q[0] for q in prof]
    z0, z1 = zs[0], zs[-1]
    rows = []
    h = (z1 - z0) / bands
    for b in range(bands):
        for f, dr in ((0.0, lift), (0.86, 0.002)):
            z = z0 + h * (b + f)
            a, c = interp(z, zs, [q[1] for q in prof]), interp(z, zs, [q[2] for q in prof])
            row = []
            for i in range(n):
                q = 2 * math.pi * i / n + math.pi / 2
                e = dr + 0.006 * math.sin(3 * q + b * 2.3 + phase)
                sl = tilt * math.sin(q * sx + phase + 0.7 * b) * (0.3 if b == 0 and f == 0 else 1.0)
                row.append(Vector((cx + math.cos(q) * (a + e), cy + math.sin(q) * (c + e), z + sl)))
            rows.append(row)
    a, c = prof[-1][1], prof[-1][2]
    rows.append([Vector((cx + math.cos(q) * (a - 0.02), cy + math.sin(q) * (c - 0.02), z1 + 0.02)) for q in [2 * math.pi * i / n + math.pi / 2 for i in range(n)]])
    return rows


def rag_end(name, q, o, d, ln, w, wt, layer="L7_Owijki", seed=1):
    """The loose torn end of a wrap."""
    o, d = o.normalized(), d.normalized()
    sd = d.cross(o).normalized()
    rows = []
    for t in (1.0, 0.55, 0.0):
        p = q + d * (ln * t) + o * (0.012 + 0.05 * math.sin(2.4 * t))
        k = w * (0.5 if t else 0.36)
        rows.append([p - sd * k - d * (0.05 * ln * (t == 1)), p + o * 0.012 + d * (0.10 * ln * (t == 1)), p + sd * k - d * (0.20 * ln * (t == 1))])
    return Piece(name, layer, "linen", "rag", wt, rows=rows, closed=False, inside=q - o * 0.3, double={"thick": 0.012, "rim_only": True, "style": "rag"}, share="rag")


def wraps_boots(body):
    L = "L7_Owijki"
    pcs = [p for p in U.boots() if p.name.startswith(("boot_Left", "boot_Right"))]
    a = cialo_b.J("LeftAnkle")
    for side, sx in (("Left", 1.0), ("Right", -1.0)):
        cx, cy = sx * a.x, a.y + 0.025
        # the soft shaft, tied over the ankle; above it the wrapped shin
        rows = [[Vector((cx + math.cos(q) * hx, cy + math.sin(q) * hx * 1.03, z + 0.018 * math.sin(2 * q + sx) * (k > 2))) for q in [2 * math.pi * i / 12 + math.pi / 2 for i in range(12)]]
                for k, (z, hx) in enumerate(((-1.975, 0.255), (-1.88, 0.268), (-1.80, 0.262), (-1.74, 0.296), (-1.66, 0.316), (-1.65, 0.290)))]
        pcs.append(Piece("boot_shaft_" + side, L, "leather", "boot_shaft", K.w_foot(side), rows=rows, closed=True, inside=Vector((cx, cy, -1.8))))
        rows = wrap_rows(cx, cy - 0.01, [(-1.70, 0.262, 0.272), (-1.40, 0.290, 0.300), (-1.05, 0.302, 0.306)], 5, 12, sx, 0.045, 0.026, 0.8 * sx)
        pcs.append(Piece("shin_" + side, L, "linen", "wrap", lambda p, s=side: K.w_leg(s)(p), rows=rows, closed=True, inside=Vector((cx, cy, -1.4))))
        # crossed leather laces over the shin wrap
        for k in (0, 1):
            path = []
            for i in range(9):
                u = i / 8
                q = math.radians(-90 + (1 if k else -1) * (-150 + 300 * u))
                z = lerp(-1.62, -1.12, u)
                rr = interp(z, [-1.70, -1.05], [0.300, 0.340])
                path.append(Vector((cx + math.cos(q) * rr, cy - 0.01 + math.sin(q) * rr * 1.02, z)))
            pcs.append(Piece(f"lace_{side}{k}", L, "leather", "lace", lambda p, s=side: K.w_leg(s)(p), rows=pt_tube(path, [0.015] * 9, 3), closed=True, uvmode="norm", inside=Vector((cx, cy, -1.4)), share="lace"))
        q = Vector((cx + sx * 0.30, cy + 0.08, -1.10))
        pcs.append(rag_end("shin_end_" + side, q, Vector((sx, 0.35, 0)), Vector((sx * 0.25, 0.5, -1)), 0.30 if sx > 0 else 0.22, 0.10, side + "LowerLeg"))
        # the forearm
        ax = sx * 0.957
        rows = wrap_rows(ax, -0.008, [(0.115, 0.205, 0.236), (0.40, 0.216, 0.238), (0.74, 0.232, 0.250)], 6, 12, sx, 0.035, 0.024, 1.3)
        pcs.append(Piece("fore_" + side, L, "linen", "wrap", K.w_arm(side), rows=rows, closed=True, inside=Vector((ax, 0, 0.4))))
        pcs.append(rag_end("fore_end_" + side, Vector((ax + sx * 0.12, 0.225, 0.60)), Vector((sx * 0.4, 1, 0)), Vector((0.1 * sx, 0.45, -1)), 0.30, 0.10, side + "LowerArm"))
        ob = body.parts[side + "Hand"]
        vs = [ob.matrix_world @ v.co for v in ob.data.vertices]

        def hand_ring(z, out, n=12):
            cc = Vector((sx * 0.948, -0.03, z))
            pts = [(q.x - cc.x, q.y - cc.y) for q in vs if abs(q.z - z) < 0.110]
            return [cc + Vector((math.cos(q), math.sin(q), 0)) * (max(K.hull_radius(pts, q + dq) for dq in (-0.2, 0.0, 0.2)) + out) for q in
                    [2 * math.pi * i / n for i in range(n)]]
        rows = [hand_ring(-0.170, 0.008), hand_ring(-0.165, 0.026), hand_ring(-0.08, 0.026), hand_ring(0.04, 0.026), hand_ring(0.15, 0.022)]
        pcs.append(Piece("glove_" + side, L, "leather", "glove", side + "Hand", rows=rows, closed=True, inside=Vector((sx * 0.948, -0.03, -0.05))))
    # the splint of matt steel on the left forearm, two straps round it
    rows = []
    for z, w, e in ((0.14, 32, 0.044), (0.18, 48, 0.040), (0.44, 56, 0.048), (0.66, 44, 0.050), (0.72, 24, 0.052)):
        aa, bb = interp(z, [0.115, 0.40, 0.74], [0.205, 0.216, 0.232]), interp(z, [0.115, 0.40, 0.74], [0.236, 0.238, 0.250])
        rows.append([Vector((0.957 + math.cos(math.radians(w * u + 6)) * (aa + e + 0.012 * (u == 0)), -0.008 + math.sin(math.radians(w * u + 6)) * (bb + e), z)) for u in (-1, -0.5, 0, 0.5, 1)])
    pcs.append(Piece("splint", L, "iron", "splint", "LeftLowerArm", rows=rows, closed=False, inside=Vector((0.957, 0, 0.4)), double={"thick": 0.020, "rim_only": True, "style": "splint"}))
    for k, z in enumerate((0.27, 0.56)):
        aa, bb = interp(z, [0.115, 0.74], [0.205, 0.232]) + 0.052, interp(z, [0.115, 0.74], [0.236, 0.250]) + 0.052
        rows = [[Vector((0.957 + math.cos(q) * (aa + d - 0.030 * (math.cos(q) < -0.3)), -0.008 + math.sin(q) * (bb + d), z + dz)) for q in [2 * math.pi * i / 12 for i in range(12)]] for dz, d in ((-0.032, -0.02), (-0.026, 0.008), (0.026, 0.008), (0.032, -0.02))]
        pcs.append(Piece(f"splint_strap_{k}", L, "leather", "kloop", "LeftLowerArm", rows=rows, closed=True, inside=Vector((0.957, 0, z)), share="sstrap"))
    for p in pcs:
        p.layer = L
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# painting


def lay_quilt(period=0.155, col="#8A93A6", dark=0.42):
    """Diamond quilting: padded cells, sunk seams with a pale running stitch, broken here and there."""
    def f(cv):
        n = noise(cv, 0.30, 4)
        a = (cv.su + cv.sv * 0.72) / period + 0.06 * n
        b = (cv.su - cv.sv * 0.72) / period - 0.06 * n
        da, db = np.abs((a % 1.0) - 0.5), np.abs((b % 1.0) - 0.5)
        d = np.minimum(0.5 - da, 0.5 - db) * period  # distance to the nearest seam
        cv.mul(1 - dark * np.exp(-(d / 0.013) ** 2))
        puff = np.clip(d / (0.22 * period), 0, 1)
        cv.mul(0.90 + 0.22 * puff)
        lit = np.clip(((a % 1.0) - 0.5) * 0.0 + ((cv.sv * 0.72 / period * 2) % 1.0 - 0.5), -0.5, 0.5)
        cv.mul(1 + 0.10 * lit)
        run = np.where(0.5 - da < 0.5 - db, cv.su - cv.sv, cv.su + cv.sv)
        s = (d < 0.0042) & (np.sin(run * 2 * math.pi / 0.040) > -0.1) & (noise(cv, 0.12, 8) < 0.55)
        mix(cv, s * 0.75, col, False)
        cv.hgt = cv.hgt + 0.55 * puff
    return f


def lay_channels(n=26, col="#8A93A6"):
    """Upright padded channels of the skirt, stitched between."""
    def f(cv):
        x = (cv.su / np.maximum(cv.half, 1e-3) * 0.5 + 0.5) * n + 0.10 * noise(cv, 0.35, 6)
        d = np.abs(x - np.round(x))
        cv.mul(1 - 0.45 * np.exp(-(d / 0.075) ** 2))
        cv.mul(0.92 + 0.20 * np.sin(np.clip((x % 1.0), 0, 1) * math.pi))
        s = (d < 0.035) & (np.sin(cv.sv * 2 * math.pi / 0.042) > 0) & (noise(cv, 0.12, 9) < 0.55)
        mix(cv, s * 0.7, col, False)
        cv.hgt = cv.hgt + 0.5 * np.sin((x % 1.0) * math.pi)
    return f


def lay_cord(turns=12, col=ASH):
    def f(cv):
        q = np.sin(2 * math.pi * (cv.U * 2 + cv.V * turns))
        cv.mul(0.90 + 0.26 * q)
        mix(cv, np.clip(q - 0.6, 0, 1) * 0.35, col, False)
        cv.hgt = 0.6 * q
    return f


def lay_homespun(seed=7, amount=0.16):
    def f(cv):
        r = np.random.default_rng(seed)
        a = np.interp(cv.sv, np.linspace(0, cv.H, max(8, int(cv.H / 0.018))), r.uniform(-1, 1, max(8, int(cv.H / 0.018))))
        b = np.interp(cv.su, np.linspace(-cv.W / 2, cv.W / 2, max(8, int(cv.W / 0.022))), r.uniform(-1, 1, max(8, int(cv.W / 0.022))))
        cv.mul(1 + amount * (0.6 * a + 0.4 * b) * (0.7 + 0.6 * noise(cv, 0.15, seed + 1)))
        cv.hgt = cv.hgt + 0.15 * a + 0.10 * b
    return f


def fade(seed=5, amount=0.42, col=GRAPH_L):
    """Sun-faded cloth: the ridges of the folds bleached."""
    def f(cv):
        lum = cv.img.mean(axis=2)
        r = lum / max(1e-3, float(lum.mean()))
        n = noise(cv, 0.4, seed) * 0.5 + noise(cv, 0.1, seed + 1) * 0.3
        mix(cv, np.clip((r - 1.0) * 2.2 + 0.25 * n, 0, 1) * amount, col, False)
    return f


def lay_wind(turns, col_d=PLUM_D, col_l=PLUM_L, seed=3, slant=0.10):
    """The turns of a wrap: a shadow under every edge, a pale worn selvedge, threads along the strip."""
    def f(cv):
        n = noise(cv, 0.12, seed)
        q = cv.V * turns + slant * np.sin(cv.U * 2 * math.pi) + 0.03 * n
        x = q % 1.0
        cv.mul(1 - 0.55 * np.exp(-(np.minimum(x, 1 - x) / 0.055) ** 2))
        mix(cv, np.exp(-((x - 0.13) / 0.045) ** 2) * np.clip(0.55 + 0.7 * n, 0, 1) * 0.65, col_l, False)
        cv.mul(1 + 0.10 * np.sin(x * 2 * math.pi * 6 + n))
        cv.mul(1 + 0.12 * np.sin(cv.U * 2 * math.pi * 5 + np.floor(q) * 2.1) * np.exp(-((x - 0.55) / 0.35) ** 2))
        cv.hgt = cv.hgt + 0.7 * np.exp(-((x - 0.20) / 0.22) ** 2)
    return f


def lay_stripes(svs, col=ASH, seed=11, k=0.80):
    """Woven stripes across the end of the scarf, worn through in places: (height, half width)."""
    def f(cv):
        n = noise(cv, 0.09, seed)
        for sv, h in svs:
            d = np.abs(cv.sv - sv - 0.012 * n) / h
            m = np.clip((1.0 - d) * 6, 0, 1) * np.clip(1.15 - np.clip(n - 0.2, 0, 1) * 1.6, 0, 1)
            mix(cv, m * k * (0.80 + 0.20 * np.sin(cv.su * 2 * math.pi / 0.022)), col, False)
    return f


def lay_hood_shape(cv):
    """The break over the nape: a shadow under it, a rubbed pale edge over it; darker toward the scarf."""
    v = HOOD_V
    t = v[10]
    n = noise(cv, 0.14, 12)
    mid = np.exp(-(cv.su / (0.32 * cv.W)) ** 2)
    if is_3():  # the gathers under the point: lit ridges that run out sideways from the middle
        g = np.clip((cv.V - v[11]) / (1 - v[11]), 0, 1)
        w = np.sin(2 * math.pi * (3.2 * g + 0.9 * np.abs(cv.su) / cv.W + 0.10 * n))
        on = np.clip(g * 12, 0, 1) * np.exp(-(cv.su / (0.30 * cv.W)) ** 2)
        cv.mul(1 + on * (0.45 + 0.34 * w))
        cv.hgt = cv.hgt + on * 0.7 * w
    cv.mul(1 - (0.12 if is_3() else 0.55) * np.exp(-((cv.V - v[12]) / 0.050) ** 2) * mid)
    mix(cv, np.exp(-((cv.V - v[9]) / 0.035) ** 2) * mid * np.clip(0.6 + 0.6 * n, 0, 1) * 0.60, GRAPH_L, False)
    cv.mul(1 - 0.20 * np.clip((cv.V - t) / (1 - t), 0, 1))
    # the cross crease where the point folds down behind the crown
    x = cv.V - v[6] + 0.018 * n - 0.10 * (cv.su / cv.W) ** 2
    side = np.exp(-(cv.su / (0.20 * cv.W)) ** 2)
    cv.mul(1 - 0.42 * np.exp(-(x / 0.012) ** 2) * side + 0.22 * np.exp(-((x - 0.030) / 0.018) ** 2) * side)
    cv.hgt = cv.hgt - 0.6 * np.exp(-(x / 0.014) ** 2) * side


HOOD_V, HEAD = [0.0] * 16, {}


def lay_panels(cv):
    """The middle gore is cut from a newer, bluer black than the washed-out sides."""
    m = np.clip((0.46 - np.abs(cv.su) / np.maximum(cv.half, 1e-3)) / 0.01, 0, 1)
    n = noise(cv, 0.25, 31)
    mix(cv, m * 0.70, "#312F38")
    mix(cv, (1 - m) * np.clip(0.30 + 0.35 * n, 0, 1), "#57535F")


def lay_gore(fracs, col=ASH):
    """The seams of the hood's gores with a coarse pale overcast stitch."""
    def f(cv):
        for fr in fracs:
            x = cv.su - fr * cv.half + 0.02 * np.sin(cv.sv * 5)
            cv.mul(1 - 0.50 * np.exp(-(x / 0.011) ** 2) + 0.18 * np.exp(-((x - 0.022) / 0.012) ** 2))
            y = cv.sv + x * 0.8
            s = (np.abs(x) < 0.034) & (np.abs((y / 0.075) % 1.0 - 0.5) < 0.085)
            mix(cv, s * 0.80, col, False)
            cv.hgt = cv.hgt - 0.5 * np.exp(-(x / 0.012) ** 2) + 0.4 * s
    return f


def lay_blade(cv):
    n = noise(cv, 0.02, 3)
    e = np.abs((cv.U * 4) % 1.0 - 0.5) * 2
    cv.mul(0.80 + 0.35 * (cv.U < 0.25) + 0.10 * n)
    mix(cv, np.clip(1 - e / 0.3, 0, 1) * 0.0, STEEL, False)


def lay_scratches(seed=5, n=30, col="#C4C9CE"):
    def f(cv):
        r = random.Random(seed)

        def draw(d):
            for _ in range(n):
                x, y = r.uniform(0, cv.w), r.uniform(0, cv.h)
                a, ln = r.uniform(-0.6, 0.6), r.uniform(0.03, 0.12) * cv.ppu
                c = P.rgb8(P.hexf(col if r.random() < 0.55 else STEEL_D)) + (150,)
                d.line((x, y, x + math.cos(a) * ln, y + math.sin(a) * ln), fill=c, width=1)
        cv.overlay(draw, relief=0.0)
        mix(cv, np.clip(noise(cv, 0.10, seed) * 0.9, 0, 1) * 0.35, STEEL_D, False)
    return f


def styles():
    cap = U.lay_highlight_cap(0.86)
    M = plum()
    ov = main_override is not None
    PL, PD = (M, M) if ov else ("#85749A", "#2B2136") if is_3() else (PLUM_L, PLUM_D)
    WK, FD = (0.84, 0.26) if is_3() else (0.90, 0.45)
    st = {}
    st["trousers"] = dict(col=SOOT, weave=0.09, weave_period=0.034, mottle=0.12, slub=0.06, relief=0.5, density=0.95, layers=[
        U.lay_linen_folds(0.2, 0.14), U.lay_creases(8, 0.5, 21, 0.24), fade(23, 0.35, SOOT_L), U.lay_sewn_seams((0.0, 0.5), 0.6, 1.2),
        U.lay_patch(0.35, 0.95, 0.24, 0.22, "#5E5752", 25, 6.0, ASH), cap])
    st["collar"] = dict(col="#2B2A31", weave=0.10, weave_period=0.05, mottle=0.1, density=0.5)
    quilt = dict(col=QUILT, weave=0.03, slub=0.04, mottle=0.12, relief=0.5)
    st["jacket_torso"] = dict(quilt, density=0.95, layers=[
        lay_quilt(), fade(35, 0.40, QUILT_L), U.lay_sewn_seams((-0.5, 0.5), 0.6, 1.25), U.lay_patch(-1.95, 0.95, 0.30, 0.26, "#4A4552", 37, -7.0, ASH),
        U.lay_scuffs(0.10, 36, QUILT_L), cap])
    st["jacket_wrap"] = dict(quilt, density=1.05, layers=[lay_quilt(), fade(38, 0.40, QUILT_L), Q.lay_edge("#4A3B36", 0.050, 0.95, bottom=False, stitch=ASH), cap])
    st["jacket_skirt"] = dict(quilt, fold_amount=0.42, ridge=1.0, density=1.05, layers=[
        lay_channels(), fade(39, 0.45, QUILT_L), U.lay_creases(11, 0.5, 40, 0.2), Q.lay_edge("#453833", 0.045, 0.85, stitch=ASH), W.lay_road_dust(0.40, 0.40, 45, MUD),
        U.lay_frayed(49, 0.06), cap])
    st["lining"] = dict(col=M, weave=0.04, slub=0.05, mottle=0.12, fold_amount=0.35, edge_light=0.0, gradient=(0.62, 0.40))
    st["sleeve"] = dict(quilt, fold_amount=0.35, ridge=0.8, density=0.95, layers=[
        lay_quilt(), fade(41, 0.40, QUILT_L), U.lay_sewn_seams((0.0,), 0.6, 1.25), Q.lay_edge("#4A3B36", 0.045, 0.95, stitch=ASH), cap])
    lea = dict(kind="leather", col=LEATHER)
    st["lame"] = dict(lea, col="#40332E", density=1.2, layers=[U.lay_scuffs(0.32, 31, LEATHER_L), Q.lay_stitches(ASH, 0.030), W.lay_edge_wear(LEATHER_L, 0.035, 0.8, 32)])
    # the hood
    blk = dict(col=GRAPH, weave=0.10, weave_period=0.032, diag=True, slub=0.05, mottle=0.14, relief=0.5)
    st["hood"] = dict(blk, fold_amount=0.74, ridge=1.0, density=1.35, layers=[
        U.lay_linen_folds(0.30, 0.06), fade(53, 0.50), lay_homespun(7, 0.07), lay_hood_shape, lay_panels, lay_gore((-0.46, 0.46)),
        U.lay_patch(0.92, 0.62, 0.24, 0.20, "#544A60", 67, 10.0, ASH), Q.lay_edge("#2A2831", 0.060, 0.6, edges=False, stitch=ASH), cap])
    if is_3():  # matt wool: no broad satin lights, a twill one can see
        st["hood"].update(fold_amount=0.36, weave=0.20, weave_period=0.040, ridge=0.7, layers=[
            U.lay_linen_folds(0.12, 0.06), fade(53, 0.16), lay_homespun(7, 0.15), lay_hood_shape, lay_panels, lay_gore((-0.46, 0.46)),
            U.lay_patch(0.92, 0.62, 0.24, 0.20, "#4A4056", 67, 10.0, ASH), Q.lay_edge("#2A2831", 0.060, 0.6, edges=False, stitch=ASH), cap])
    st["hood_in"] = dict(col="#241F2B", weave=0.05, mottle=0.12, fold_amount=0.3, edge_light=0.0, gradient=(1.15, 0.45))
    st["hood_hem"] = dict(blk, col="#4A4652", density=1.0, layers=[lay_cord(0, ASH) if False else W.lay_wrap_folds(((0.5, 0.2),), GRAPH_D), lay_hem_stitch(), cap])
    st["crest"] = dict(lea, col="#4E3F38", density=1.5, layers=[U.lay_scuffs(0.30, 71, LEATHER_L), Q.lay_stitches("#C0BAC8", 0.022, 0.060, top=False, bottom=False)])
    # the plum cloth
    pl = dict(col=M, weave=0.09, weave_period=0.034, slub=0.09, mottle=0.13, relief=0.5)
    st["scarf"] = dict(pl, density=1.0, layers=[W.lay_wrap_folds(((0.06, 0.55), (0.20, 0.35), (0.34, 0.55), (0.50, 0.30), (0.66, 0.5), (0.84, 0.35)), PD), lay_homespun(9, 0.18),
                                    fade(55, FD, PL), cap])
    st["knot"] = dict(pl, density=1.3, layers=[W.lay_wrap_folds(((0.1, 0.5), (0.35, 0.5), (0.6, 0.5), (0.85, 0.5)), PD), fade(57, FD, PL), cap])
    for s, k in (("L", 0), ("R", 1)):
        st["tail_" + s] = dict(pl, fold_amount=0.50, ridge=1.05, density=1.30, layers=[
            U.lay_linen_folds(0.15, 0.14), lay_homespun(13 + k, 0.18), fade(58 + k, FD, PL), lay_stripes(((0.36, 0.022), (0.44, 0.040), (0.52, 0.022), (0.80, 0.014)), ASH, 60 + k),
            U.lay_patch(0.02, 1.45 - 0.35 * k, 0.17, 0.15, "#4D4059", 61 + k, 9.0 - 16 * k, ASH) if not ov else (lambda cv: None),
            W.lay_edge_wear(PL, 0.028, 0.7, 62 + k), U.lay_frayed(63 + k, 0.13), cap])
    st["tail_in"] = dict(pl, fold_amount=0.4, ridge=0.8, layers=[lambda cv: cv.mul(np.full_like(cv.V, 0.72)), lay_stripes(((0.36, 0.022), (0.44, 0.040), (0.52, 0.022)), ASH, 60), U.lay_frayed(65, 0.12)])
    st["wrap"] = dict(pl, col=W.scale_hex(M, WK), density=1.05, layers=[lay_wind(9, PD, PL), lay_homespun(15, 0.16), Q.lay_grime("#4A3F40", 0.30, 0.25, 71), cap])
    st["rag"] = dict(pl, density=1.0, layers=[U.lay_linen_folds(0.08, 0.14), U.lay_frayed(66, 0.10), cap])
    st["sash"] = dict(pl, col=W.scale_hex(M, 0.72), density=0.85, layers=[lay_wind(3, PD, PL, 5, 0.0), U.lay_creases(16, 0.8, 47, 0.2), cap])
    st["sash_end"] = dict(pl, col=W.scale_hex(M, 0.78), density=1.0, layers=[U.lay_linen_folds(0.09, 0.16), lay_stripes(((0.13, 0.016),), ASH, 68), U.lay_frayed(69, 0.10), cap])
    # leather and steel
    st["baldric"] = dict(lea, col="#54423A", density=1.0, layers=[U.lay_scuffs(0.30, 33, LEATHER_L), Q.lay_stitches("#B3A48F", 0.020, 0.050), U.lay_creases(12, 0.3, 34, 0.14)])
    st["belt"] = dict(lea, col="#4C3B33", density=1.0, layers=[U.lay_scuffs(0.30, 35, LEATHER_L), Q.lay_stitches("#A39581", 0.020)])
    st["kloop"] = dict(lea, col="#3A2E29", density=0.9, layers=[U.lay_scuffs(0.25, 36, LEATHER_L)])
    st["leather_dark"] = dict(lea, col="#3A2E29", density=0.8)
    st["lace"] = dict(lea, col="#2E2523", density=0.8)
    st["pouch"] = dict(lea, col="#4F3E35", density=1.1, layers=[U.lay_scuffs(0.28, 37, LEATHER_L), U.lay_creases(8, 0.6, 38, 0.2)])
    st["pouch_flap"] = dict(lea, col="#443530", density=1.1, layers=[U.lay_scuffs(0.28, 39, LEATHER_L), Q.lay_stitches("#A39581", 0.022, top=False)])
    st["sheath"] = dict(lea, col="#352A28", density=1.0, layers=[U.lay_scuffs(0.25, 40, LEATHER_L)])
    st["pellet"] = dict(col="#7C6A5E", weave=0.0, mottle=0.22, density=1.2, layers=[lambda cv: cv.mul(1 - 0.5 * np.exp(-((cv.V - 0.52) / 0.05) ** 2))])
    st["iron"] = dict(kind="silver", col=STEEL, tarnish=0.55, density=1.1)
    st["blade"] = dict(col=STEEL, weave=0.0, mottle=0.10, density=1.6, edge_light=0.0, layers=[lay_blade])
    st["splint"] = dict(kind="silver", col="#7E848B", tarnish=0.5, density=1.1, layers=[lay_scratches()])
    st["grip"] = dict(col="#2C282E", weave=0.0, mottle=0.1, density=1.2, layers=[lay_cord(6, "#77707F")])
    st["grip_plum"] = dict(col=M, weave=0.0, mottle=0.1, density=1.2, layers=[lay_cord(7, PL)])
    st["string"] = dict(col="#8E8272", weave=0.0, mottle=0.12, density=0.8, layers=[lay_cord(16, "#C9B892")])
    st["rope"] = dict(col="#948468", weave=0.0, mottle=0.14, density=1.0, layers=[lay_cord(26, "#CDBE9C")])
    st["glove"] = dict(lea, col="#2F2A2E", density=1.0, layers=[U.lay_scuffs(0.26, 45, "#7A6E72"), U.lay_creases(8, 0.6, 46, 0.18), Q.lay_stitches("#8A7C80", 0.025, top=False)])
    st["boot"] = dict(lea, col="#3A302D", layers=[U.lay_scuffs(0.30, 65, LEATHER_L), W.lay_road_dust(0.45, 0.45, 81, MUD)])
    st["boot_shaft"] = dict(lea, col="#42362F", density=0.9, layers=[U.lay_scuffs(0.30, 67, LEATHER_L), U.lay_creases(9, 0.8, 68, 0.22)])
    for v in st.values():
        v.setdefault("layers", [])
    return st


def lay_hem_stitch(col=ASH):
    def f(cv):
        s = (np.abs(((cv.U + 0.5) % 1.0) - 0.62) < 0.035) & (np.sin(cv.sv * 2 * math.pi / 0.085) > 0.0)
        mix(cv, s * 0.8, col, False)
    return f


# ---------------------------------------------------------------------------------------------------------------
# outfit


def outfit(body):
    K.CFG["glow"], K.CFG["neon"] = [], []
    HEAD["bvh"] = K.head_bvh(body)
    base, jk = under(), jacket()
    wb = wraps_boots(body)
    al = {p.name: p for p in base + jk + wb}

    def fit(name, parts, out_dir, reach, tol, poses=("rest", "walk", "run")):
        p = al[name]
        wt = p.weights if callable(p.weights) else K.w_fixed({p.weights: 1.0})
        n = K.push_out_body(p.rows, K.pose_frames(body, parts, poses), wt, out_dir, reach=reach, tol=tol)
        p.measure()
        print(f"  {name}: points moved", n)
    leg = ("LowerTorso", "LeftUpperLeg", "RightUpperLeg", "LeftLowerLeg", "RightLowerLeg")
    for sd, sx in (("Left", 1.0), ("Right", -1.0)):
        fit("sleeve_" + sd, ("UpperTorso", sd + "UpperArm", sd + "LowerArm"), Vector((sx, 0, 0)), 0.2, 0.008)
        fit("fore_" + sd, (sd + "UpperArm", sd + "LowerArm", sd + "Hand"), lambda q, sx=sx: Vector((q.x - sx * 0.957, q.y, 0)).normalized(), 0.08, 0.008)
        fit("trousers_" + sd, ("LowerTorso", sd + "UpperLeg", sd + "LowerLeg"), lambda q, sx=sx: Vector((q.x - sx * 0.34, q.y, 0)).normalized(), 0.12, 0.01)
        fit("shin_" + sd, (sd + "UpperLeg", sd + "LowerLeg", sd + "Foot"), lambda q, sx=sx: Vector((q.x - sx * 0.34, q.y - 0.02, 0)).normalized(), 0.10, 0.008)
        fit("boot_shaft_" + sd, (sd + "Foot", sd + "LowerLeg"), lambda q, sx=sx: Vector((q.x - sx * 0.34, q.y - 0.02, 0)).normalized(), 0.10, 0.004)
    fit("jacket_torso", ("UpperTorso", "LeftUpperArm", "RightUpperArm"), lambda q: Vector((-math.copysign(1, q.x), 0, 0)), 0.16, 0.01)
    fit("collar", ("UpperTorso",), radial, 0.2, 0.0, ("rest",))
    sk = al["jacket_skirt"]
    sk.rows = [[q - radial(q) * 0.036 for q in row] for row in sk.rows]
    fit("jacket_skirt", leg, radial, 0.24, 0.004)
    sk.rows = [[q + radial(q) * 0.036 for q in row] for row in sk.rows]
    sk.measure()
    hd = hood()
    hd[0].measure()
    HOOD_V[:] = hd[0].row_v
    pcs = base + jk + hd + scarf() + belts() + gear() + wb
    for p in pcs:
        p.measure()
        if p.double and callable(p.weights) and not p.double.get("rim_only"):
            p.weights = Q.shell_weights(p)
    return pcs


def head_room(body, pcs):
    """The nearest the hood (its lining) and the scarf come to the head, and how far back they reach."""
    c, bvh = HC, HEAD["bvh"]
    low, front, back = (9.0, ""), 9.0, (0.0, "")
    for p in pcs:
        if p.layer not in ("L3_Kaptur", "L4_Szal") or p.kind != "grid":
            continue
        t = 0.024 if p.name == "hood" else 0.0
        for j, row in enumerate(p.rows):
            for q in row:
                h, n, _, d = bvh.find_nearest(q)
                d = (d if (q - h).dot(n) > 0 else -d) - t
                if p.layer == "L3_Kaptur":
                    low = min(low, (round(d, 3), p.name))
                    if p.name == "hood" and j == 0:
                        front = min(front, d)
                back = max(back, (round(q.y, 3), p.name))
    print("  HEAD nearest", low, "front rim", round(front, 3), "furthest back", back)
    return {"kaptur_do_glowy": low[0], "krawedz_do_twarzy": round(front, 3), "najdalej_w_tyl_y": back}


TITLES = {"v1a": "Cien v1a - spiczasty kaptur zalamany nad karkiem, dwa konce szala z wezla na karku",
          "v1b": "Cien v1b - szeroki kaptur opadajacy na bok, szal nizej",
          "v2": "Cien v2 - spiczasty kaptur zalamany nad karkiem, sliwkowy szal z dwoma postrzepionymi koncami, owijki",
          "v3": "Cien v3 - kaptur odslania brwi, matowa welna, faldy pod szpicem, ciemniejsza sliwka"}
LAYER_NAMES = {
    "L1_Spodnia": "spodnie w kolorze sadzy, stojka",
    "L2_Kurta": "pikowana granatowoczarna kurta z zakladanym przodem i skosnym, postrzepionym dolem; skorzane folgi na prawym barku",
    "L3_Kaptur": "grafitowy kaptur ze szpicem, szwami, skorzanym grzbietem i stalowym okuciem (sztywny, Head)",
    "L4_Szal": "sliwkowy szal: dwa zwoje, wezel na karku, dwa konce do kolan (kosci SzalL1-3, SzalR1-3)",
    "L5_Pasy": "dwa skrzyzowane pasy, 7 nozy do rzucania, stalowe kolko",
    "L6_Pas": "szarfa i pas, sakiewka, sztylet, zwoj liny z kotwiczka, kulki dymne",
    "L7_Owijki": "owijki na przedramionach i lydkach z rzemieniami, rekawice bez palcow, miekkie buty, stalowa szyna"}


# ---------------------------------------------------------------------------------------------------------------
# build
SHOTS = {  # pose, yaw, centre z, ortho scale, pitch (z of the view direction)
    "front": ("rest", 0, 0.65, 6.2, 0.18), "three": ("rest", -35, 0.65, 6.2, 0.18), "three2": ("rest", 35, 0.65, 6.2, 0.18),
    "side": ("rest", -90, 0.65, 6.2, 0.18), "side2": ("rest", 90, 0.65, 6.2, 0.18),
    "back": ("rest", 180, 0.65, 6.2, 0.18), "back3": ("rest", 145, 0.65, 6.2, 0.18), "back4": ("rest", 215, 0.65, 6.2, 0.18),
    "runf": ("run", -30, 0.65, 6.2, 0.18), "runs": ("run", -90, 0.65, 6.2, 0.18), "runb": ("run", 160, 0.65, 6.2, 0.18),
    "runs2": ("run", 90, 0.65, 6.2, 0.18), "runb2": ("run", 205, 0.65, 6.2, 0.18), "walkb": ("walk", 180, 0.65, 6.2, 0.18),
    "r2b": ("run2", 180, 0.65, 6.2, 0.18), "r2s": ("run2", 90, 0.65, 6.2, 0.18), "r2s2": ("run2", -90, 0.65, 6.2, 0.18), "r2f": ("run2", 0, 0.65, 6.2, 0.18),
    "pcam": ("walk", 165, 0.65, 6.2, 0.70), "zneck": ("rest", 0, 1.9, 2.8, 0.05), "zneckb": ("rest", 180, 1.9, 2.8, 0.3),
    "zchest": ("rest", 25, 1.3, 2.6, 0.12), "zbelt": ("rest", 35, 0.0, 2.4, 0.2), "zbelt2": ("rest", -45, 0.0, 2.4, 0.2),
    "zmant": ("rest", 130, 1.4, 2.6, 0.2), "zmantr": ("run", 90, 1.4, 2.6, 0.2), "zmantf": ("rest", 60, 1.4, 2.6, 0.15), "ztop": ("rest", 180, 1.6, 3.6, 1.6),
    "zhem": ("rest", 180, -1.0, 2.8, 0.2), "zrr": ("run", -90, 1.0, 3.0, 0.15), "zrr2": ("run2", -90, 1.0, 3.0, 0.15), "zrb": ("run", 200, 1.0, 3.2, 0.15), "zrl": ("run", 60, 0.9, 3.2, 0.15), "zrl2": ("run2", 60, 0.9, 3.2, 0.15),
    "zhood": ("rest", -30, 2.55, 2.4, 0.18), "zhoodb": ("rest", 160, 2.55, 2.4, 0.45), "zhoods": ("rest", -90, 2.55, 2.4, 0.1), "zscarf": ("rest", 180, 0.9, 3.4, 0.2),
    "wside": ("walk", 90, 0.65, 6.2, 0.18), "zhand": ("rest", -80, 0.1, 1.6, 0.1),
}


def add_scarf_bones(body):
    arm = body.arm
    bpy.context.view_layer.objects.active = arm
    arm.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    for ch in CHAINS.values():
        parent = arm.data.edit_bones["UpperTorso"]
        for name, head, tail in ch:
            eb = arm.data.edit_bones.new(name)
            eb.head, eb.tail = head, tail
            eb.align_roll(Vector((0, -1, 0)))
            eb.parent = parent
            parent = eb
    bpy.ops.object.mode_set(mode="OBJECT")
    arm.select_set(False)


def swing_scarf(arm, name):
    for ch in CHAINS.values():
        for bn, _, _ in ch:
            pitch, roll = SWING.get(name, {}).get(bn, (0.0, 0.0))
            inv = arm.data.bones[bn].matrix_local.to_3x3().inverted()
            m = Matrix.Rotation(math.radians(pitch), 4, (inv @ X).normalized()) @ Matrix.Rotation(math.radians(-roll), 4, (inv @ Y).normalized())
            arm.pose.bones[bn].matrix_basis = m
    bpy.context.view_layer.update()


def set_pose(body, name):
    """The kit's poses + "run2": the other half of the stride (every limb mirrored); the scarf's ends swing."""
    ZK.set_pose(body, "run" if name == "run2" else name)
    if name == "run2":
        pb = body.arm.pose.bones
        for limb in ("UpperLeg", "LowerLeg", "UpperArm", "LowerArm"):
            a, b = pb["Left" + limb], pb["Right" + limb]
            a.matrix_basis, b.matrix_basis = b.matrix_basis.copy(), a.matrix_basis.copy()
    swing_scarf(body.arm, "run" if name == "run2" else name)


def quick_shots(body, path, names):
    cam = K.setup_scene((440, 600), 12)
    ims = []
    for nm in names:
        pose, yaw, cz, scale, pitch = SHOTS[nm]
        K.set_pose(body, pose)
        cam.data.ortho_scale = scale
        y = math.radians(yaw)
        d = Vector((math.sin(y), -math.cos(y), pitch)).normalized()
        cam.location = Vector((0, 0, cz)) + d * 12
        cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
        ims.append(K.label(K.render_to(path + ".t.png"), nm))
    K.set_pose(body, "rest")
    n = min(4, len(ims))
    sheet = Image.new("RGB", (440 * n, 600 * math.ceil(len(ims) / n)))
    for i, im in enumerate(ims):
        sheet.paste(im, (440 * (i % n), 600 * (i // n)))
    sheet.save(path)


def paint(pcs, density, mask=True):
    """(albedo, height, dye mask): the mask from painting again with two greys as the plum: where only the plum moved,
    the pixel is dyed."""
    global main_override
    albedo, height = K.paint_atlas(pcs, styles(), density)
    if not mask:
        return albedo, height, None
    res = []
    for c in ("#5A5A5A", "#8E8E8E"):
        main_override = c
        res.append(K.paint_atlas(pcs, styles(), density)[0].mean(axis=2))
    main_override = None
    return albedo, height, np.clip((res[1] / np.maximum(res[0], 0.02) - 1.0) / (0x8E / 0x5A - 1.0), 0, 1)


BIG = ("jacket_", "sleeve_", "lame_", "hood", "scarf_", "tail_", "baldric", "sash", "belt", "pouch", "sheath", "hilt", "rope_", "trousers_", "shin_", "fore_", "boot_",
       "glove_", "splint", "hook")


def check_layers(body, objs):
    """Cloth through cloth: pairs of pieces whose triangles cut each other in the rest, the walk and the run (pieces
    sewn, tied or pinned together on purpose are left out)."""
    def fam(n):
        return n.split("_")[0].rstrip("0123")

    def joined(a, b):
        if fam(a) == fam(b):
            return True
        x = {fam(a), fam(b)}
        return x in ({"jacket", "sash"}, {"jacket", "belt"}, {"sash", "belt"}, {"sleeve", "jacket"}, {"lame", "sleeve"}, {"hood", "scarf"}, {"tail", "scarf"},
                     {"scarf", "jacket"}, {"scarf", "baldric"}, {"baldric", "sash"}, {"baldric", "belt"}, {"fore", "sleeve"}, {"fore", "glove"}, {"fore", "splint"},
                     {"shin", "boot"}, {"trousers", "shin"}, {"trousers", "boot"}, {"rope", "hook"}, {"sheath", "hilt"}, {"pouch", "belt"}, {"sheath", "belt"},
                     {"rope", "belt"}, {"scarf", "sleeve"}, {"lame", "scarf"})
    out = {}
    for pose in ("rest", "walk", "run", "run2"):
        K.set_pose(body, pose)
        dg = bpy.context.evaluated_depsgraph_get()
        trees = {}
        for ob in objs:
            ev = ob.evaluated_get(dg)
            me = ev.to_mesh()
            vs = [ev.matrix_world @ v.co for v in me.vertices]
            polys = [tuple(p.vertices) for p in me.polygons]
            for name, a, b in (r.split(",") for r in ob["piece_ranges"].split(";")):
                if name.startswith(BIG) and "cord" not in name and "tassel" not in name:
                    trees[name] = BVHTree.FromPolygons(vs, [f for f in polys if int(a) <= f[0] < int(b)])
            ev.to_mesh_clear()
        names = sorted(trees)
        for i, a in enumerate(names):
            for b in names[i + 1:]:
                if not joined(a, b):
                    n = len(trees[a].overlap(trees[b]))
                    if n:
                        k = f"{pose}:{a}x{b}"
                        out[k] = out.get(k, 0) + n
    K.set_pose(body, "rest")
    print("  LAYERS", sum(out.values()), dict(sorted(out.items(), key=lambda kv: -kv[1])[:40]))
    return out


def build(variant, templates, out, a):
    global VARIANT
    VARIANT = variant
    if is_3():
        CHAINS.update(CHAINS_3)
        SWING.update(SWING_3)
    G.ROW_UNIFORM = True
    lclib.clear()
    os.makedirs(out, exist_ok=True)
    body = cialo_b.build(templates)
    if is_b():  # tied on the left shoulder instead of the nape
        for ch in CHAINS.values():
            ch[:] = [(n, h + X * 0.34, t + X * (0.34 if i < 2 else 0.26)) for i, (n, h, t) in enumerate(ch)]
    add_scarf_bones(body)
    K.set_pose = set_pose
    shoot = K.shoot
    K.shoot = lambda cam, view, tmp, centre=Vector((0, 0.35, 0.65)): shoot(cam, view, tmp, centre)  # room for the ends in the run
    pcs = outfit(body)
    room = head_room(body, pcs)
    K.CFG.update({"bg": PLUM_D, "shadow_prefixes": ("kn_", "buckle", "xring", "pouch_stud", "hilt", "hook", "pellet", "lame_stud"), "shadow_rims": (),
                  "receivers": ("L2_Kurta", "L6_Pas"),
                  "title_roblox": f"Cien {variant} - tylko mapy Roblox (kolor, normal, MR)"})
    sty = styles()
    for p in pcs:
        p.dens = sty[p.style].get("density", 1.0)
        if p.kind == "grid" and p.uvmode == "norm" and p.H > 4 * p.W and p.slot not in ("linen",):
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
    atlas_img = K.to_image("cn_albedo", albedo)
    ao_img = bpy.data.images.new("cn_ao", ATLAS, ATLAS, alpha=False, float_buffer=False)
    ao_img.colorspace_settings.name = "Non-Color"
    layers = {}
    for p in pcs:
        layers.setdefault(p.layer, []).append(p)
    nrm_img = bpy.data.images.load(save(K.normal_map(height), "normal.png"))
    nrm_img.colorspace_settings.name = "Non-Color"
    em_img = bpy.data.images.new("cn_em", 8, 8, alpha=False)
    mr_img = bpy.data.images.new("cn_mr", K.PROP_SIZE, K.PROP_SIZE, alpha=False)
    mats = K.make_layer_materials(sorted(layers), atlas_img, mr_img, em_img, ao_img, nrm_img)
    objs, tris = [], {}
    for lname in sorted(layers):
        mats[lname].name = "Cien_" + lname
        ob, t = G.make_object(lname, layers[lname], ATLAS, K.SLOTS, [mats[lname]], body.arm)
        objs.append(ob)
        tris[lname] = t
    total = sum(tris.values())
    print(f"[{variant}] triangles {tris}  total {total}")
    ix = {s: k for k, s in enumerate(K.SLOTS)}
    print("   biggest", sorted(((sum(len(f) - 2 for f in G.build_piece(p, ATLAS, ix)[1]), p.name) for p in pcs), reverse=True)[:14])
    mr, _ = K.property_maps(pcs, objs)
    mr2 = bpy.data.images.load(save(mr, "mr.png"))
    mr2.colorspace_settings.name = "Non-Color"
    clip = {} if quick else K.check_clipping(body, objs)
    cuts = check_layers(body, objs) if a.layers or not quick else {}
    K.bake_ao(objs, ao_img, 4 if quick else 12 if a.fast else 32)
    ao = K.read_image(ao_img)[..., 0]
    aoa = np.where(ao < 0.999, ao, 1.0)
    shade = 0.50 + 0.50 * np.clip(aoa, 0, 1) ** 0.9
    sb = np.clip(K.blur(aoa, 2.0), 0, 1)
    for p in pcs:  # cloth: a soft AO (a full one reads as dirt, and dark cloth goes dead); shared pieces keep their paint
        for rect, slot in ((p.rect, p.slot), (p.rect_in, (p.double or {}).get("slot"))):
            if rect is None:
                continue
            x, y, w, h = [int(v) for v in rect]
            sl = (slice(max(0, y - 4), y + h + 4), slice(max(0, x - 4), x + w + 4))
            if slot in ("linen", "silk"):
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
    if quick:
        quick_shots(body, os.path.join(out, f"{variant}_shots.png"), a.shots.split(","))
        if a.cam:
            Q.strip_lights()
            K.setup_scene((440, 600), 12)
            K.player_render(body, out, f"{variant}_kamera_gracza.png", 165.0, "kamera gracza")
        return
    bpy.ops.object.select_all(action="DESELECT")
    for name, ob in body.parts.items():
        ob.select_set(name != "Head")  # the repo is public: no Roblox template mesh
    for ob in objs + [body.arm]:
        ob.select_set(True)
    bpy.ops.export_scene.gltf(filepath=os.path.join(out, f"{variant}_cien.glb"), export_format="GLB", use_selection=True,
                              export_animations=False)
    rects = {r_ for p in pcs for r_ in (p.rect, p.rect_in if p.double else None) if r_ is not None}
    result = {"tris": tris, "total": total, "density": density, "clip": clip, "cuts": cuts, "widths": K.silhouette_widths(objs), "room": room,
              "trunk": U.trunk_widths(objs), "use": round(sum(r_[2] * r_[3] for r_ in rects) / float(ATLAS * ATLAS), 3),}
    with open(os.path.join(out, f"{variant}_pomiary.json"), "w", encoding="utf-8") as fh:
        json.dump(measurements(variant, result), fh, ensure_ascii=False, indent=2)
    print("  CLIP", {f"{k[0]}:{k[1]}>{k[2]}": v for k, v in sorted(clip.items(), key=lambda q: -q[1])})
    if a.no_render:
        return
    K.sheet_render(body, out, f"{variant}_widoki.png", TITLES[variant])
    ims = []
    for yaw, tgt in ((28.0, Vector((0.1, -0.1, 1.45))), (155.0, Vector((0.1, 0.2, 1.40)))):
        K.closeup_render(out, "_c.png", yaw, tgt, 7.9)
        ims.append(Image.open(os.path.join(out, "_c.png")).convert("RGB"))
        os.remove(os.path.join(out, "_c.png"))
    sheet = Image.new("RGB", (1800, 1000))
    for i, im in enumerate(ims):
        sheet.paste(im, (900 * i, 0))
    sheet.save(os.path.join(out, f"{variant}_zblizenie.png"))
    K.player_render(body, out, f"{variant}_kamera_gracza.png", 165.0, "kamera gracza: zza plecow, 35 st., 35 studow, chod")
    if a.brief:
        return
    K.player_render(body, out, f"{variant}_kamera_przod.png", -30.0, "kamera gracza: z przodu, 35 st., 35 studow, chod")
    Q.strip_lights()
    Q.sliders_render(body, objs, out, f"{variant}_suwaki.png")
    if a.obok:
        Q.strip_lights()
        Q.beside(body, objs, a.obok.split(","), os.path.join(out, f"{variant}_obok.png"))
    Q.strip_lights()
    K.roblox_render(body, out, mats, f"{variant}_roblox_mapy.png")


def measurements(variant, r):
    by = {pose: sum(v for k, v in r["clip"].items() if k[0] == pose) for pose in ("rest", "walk", "run")}
    lay = {pose: sum(v for k, v in r["cuts"].items() if k.startswith(pose)) for pose in ("rest", "walk", "run")}
    return {
        "rzecz": "postac.cien", "wersja": variant, "cialo": "postac.cialo_b v3",
        "trojkaty_warstwy": r["tris"], "trojkaty_razem": r["total"], "limity": {"stroj": 12000, "cel": "9000-11000", "warstwa": 4000},
        "w_limicie": r["total"] <= 12000 and max(r["tris"].values()) <= 4000,
        "warstwy": LAYER_NAMES,
        "materialy": {"sliwkowa welna (barwiona)": PLUM, "grafitowa welna": GRAPH, "pikowana granatowoczarna tkanina": QUILT, "plotno w kolorze sadzy": SOOT,
                      "czarnobrazowa skora": LEATHER, "matowa stal": STEEL, "lina konopna": "#948468"},
        "akcesoria": ["7 nozy do rzucania", "sztylet w pochwie", "zwoj liny z kotwiczka", "sakiewka", "kulki dymne na sznurku", "stalowa szyna na przedramieniu",
                      "skorzane folgi na prawym barku", "rekawice bez palcow", "stalowe okucie kaptura"],
        "miejsce_na_glowe": r["room"],
        "neon": "brak", "pointlight": "brak", "kosci_szala": [b[0] for ch in CHAINS.values() for b in ch],
        "tekstury": {"atlas": 1024, "normal": 1024, "mr": 512, "maska": 1024, "wykorzystanie_atlasu": r["use"]},
        "gestosc_px_na_stud": round(r["density"], 1), "szerokosci_studs": r["widths"], "szerokosci_bez_rak_studs": r["trunk"],
        "przebicia": {"metoda": "wierzcholki stroju w ciele glebiej niz 0.012; spoczynek, chod, bieg", **by,
                      "elementy": {f"{k[0]}:{k[1]}>{k[2]}": v for k, v in sorted(r["clip"].items(), key=lambda q: -q[1])}},
        "warstwa_w_warstwe": {"metoda": "pary przecinajacych sie trojkatow roznych czesci (bez zszytych i przypietych)", **lay, "pary": r["cuts"]}}


def main():
    import argparse

    ap = argparse.ArgumentParser()
    ap.add_argument("--templates", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--variant", default=VARIANT)
    ap.add_argument("--shots", default="", help="names from SHOTS: quick views, no checks")
    ap.add_argument("--cam", action="store_true", help="with --shots: also the player's camera")
    ap.add_argument("--layers", action="store_true", help="with --shots: also the layer check")
    ap.add_argument("--fast", action="store_true")
    ap.add_argument("--brief", action="store_true", help="the sheet, the close-ups and the player's camera only")
    ap.add_argument("--no-render", action="store_true")
    ap.add_argument("--obok", default="", help="label=file.png with {v} | file.glb, comma separated")
    a = ap.parse_args()
    build(a.variant, a.templates.rstrip("/") + "/", a.out, a)


if __name__ == "__main__":
    main()
