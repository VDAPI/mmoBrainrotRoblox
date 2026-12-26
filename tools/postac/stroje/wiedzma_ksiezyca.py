"""Outfit "Wiedzma Ksiezyca" (postac.wiedzma_ksiezyca): the Moon Witch, a woman's outfit for the Mage. A wise woman of the
marshes, herbalist and seer; modelled and skinned on body B v3 (cialo_b.py), judged and rendered on the woman's body
(cialo_k.Warp "k3").

Signature (read from the player's camera, behind and above): a wide soft hat whose long crown has slumped over to her
left, silver phases of the moon hanging from it on strings; under it a shawl cut like the spread wings of a great moth,
an eye on each shoulder blade.

Layers (one 1024 atlas; L7_Kapelusz is the only rigid part, weights Head; the rest is layered clothing):
  L1_Spodnia    linen shirt sleeves with buttoned cuffs, wool stockings
  L2_Suknia     the working dress: sage robe open in front, hitched up at her right hip, rolled sleeves, a linen apron,
                an ink underskirt, a faded lilac petticoat; every hem uneven
  L3_Szal       the moth shawl: fore wings over the arms, hind wings down the back, a fur ruff, a moon clasp
  L5_Pas        laced corset, wide belt with pockets, vials, sickle, scissors, firefly cage, herbs, notebook
  L6_Buty       proper laced boots
  L7_Kapelusz   the hat (rigid, Head)

Swinging piece (rigid, on a bone of its own; tools/postac/roblox_b.py `swing`): MoonChain on the Head
(the three moons under the crown's tip). The hind wings are cloth on the UpperTorso: layered cloth does not swing in the game.

v4: the petticoat is a flounce behind the underskirt's own points, the brim clear of a staff in the run, the lower moons
larger, a rounder bend of the crown. v3 (1e41698ce): the hat lower with an inner band, its brim cocked up over her weapon hand, three larger moons, the skirts skinned as
one cloth and settled in every pose, more flare, a calmer moth. v1a, v1b and v2: git history (e40ba99d9).

The dye mask (vN_maska.png, white = dyed) is the sage cloth: robe and hat.

CLI: /tmp/bpyenv/bin/python -I tools/postac/stroje/wiedzma_ksiezyca.py --templates DIR --out DIR --variant v3
     [--shots front,back,...]  a few quick views only   [--brief] [--no-render]        GLOWA_LIB = a folder with scipy
"""

import json
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import gwiezdny_mag as M  # noqa: E402,I001  (first: it sets the paths and the kit's slots)
import bpy  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402

import cialo_b  # noqa: E402
import lclib  # noqa: E402
import wiedzma_ksiezyca_kit as WK  # noqa: E402
from gwiezdny_mag import E, G, K, P, Piece, Q, U, W, X, Y, Z, interp, lerp, ss, torso_w  # noqa: E402
from gwiezdny_mag_kit import strip, stud, tube  # noqa: E402

ATLAS = K.ATLAS
VARIANT = "v4"

# --- palette: sage, ink, faded lilac; linen and brown leather; silver; one warm accent (ochre) -----------------------
SAGE, SAGE_D, SAGE_L = "#7C8674", "#505A4B", "#A5AD99"
FELT, FELT_D, FELT_L = "#666E5C", "#3A4135", "#929A86"
INK, INK_D, INK_L = "#363942", "#1C1F27", "#5B606C"
LILAC, LILAC_D, LILAC_L = "#9484A0", "#64586F", "#BDB0C4"
LINEN, LINEN_D = "#BDB296", "#8C8168"
CREAM = "#D3C8AC"
OCHRE, OCHRE_D = "#BC7C36", "#74451F"
LEATHER, LEATHER_L = "#54392A", "#7E5A3C"
SILVER, SILVER_D = "#A9B0B8", "#59626D"
MUD = "#6E6552"
WING, WING_D, WING_L = "#8B7A86", "#4E4350", "#CDBFC0"
dye = None  # a grey used in place of the sage when the dye mask is painted

for _s in ("silver", "fur", "glass", "straw"):
    if _s not in K.SLOTS:
        K.SLOTS.append(_s)
K.SLOT_PROPS["silver"] = (0.42, 0.55, 0.0, 0.0)
K.SLOT_PROPS["fur"] = (1.0, 0.0, 0.0, 0.0)
K.SLOT_PROPS["straw"] = (0.85, 0.0, 0.0, 0.0)
E.ROUND = True


def sage():
    return (dye, M._shade(0.62), M._shade(1.45)) if dye else (SAGE, SAGE_D, SAGE_L)


def felt():
    return (dye, M._shade(0.58), M._shade(1.55)) if dye else (FELT, FELT_D, FELT_L)


def pal():
    n, f = sage(), felt()
    return {"main": n[0], "main_d": n[1], "main_l": n[2], "thread": CREAM, "acc": OCHRE, "acc_d": OCHRE_D, "acc_l": OCHRE,
            "hat": f[0], "hat_d": f[1], "hat_l": f[2]}


U.pal = W.pal = pal


def out_of(t):
    return U.outward(t)


radial = M.radial


def cr(x, xs, pts):
    """Catmull-Rom through pts at xs (descending or ascending), for floats or Vectors."""
    if xs[0] > xs[-1]:
        xs, pts = xs[::-1], pts[::-1]
    x = max(xs[0], min(xs[-1], x))
    i = max(0, min(len(xs) - 2, next((k for k in range(len(xs) - 1) if x <= xs[k + 1]), len(xs) - 2)))
    t = (x - xs[i]) / (xs[i + 1] - xs[i])

    def tan(k):
        a, b = max(0, k - 1), min(len(xs) - 1, k + 1)
        return (pts[b] - pts[a]) * (1.0 / (xs[b] - xs[a]))
    h = xs[i + 1] - xs[i]
    return (pts[i] * (2 * t ** 3 - 3 * t * t + 1) + tan(i) * (h * (t ** 3 - 2 * t * t + t)) + pts[i + 1] * (3 * t * t - 2 * t ** 3)
            + tan(i + 1) * (h * (t ** 3 - t * t)))


# ---------------------------------------------------------------------------------------------------------------
# the dress

TORSO = [(0.36, 0.738, 0.456, 0.00, 2.45), (0.62, 0.694, 0.442, 0.00, 2.45), (0.95, 0.786, 0.465, -0.012, 2.45), (1.20, 0.878, 0.476, -0.02, 2.5),
         (1.42, 0.906, 0.464, -0.013, 2.5), (1.62, 0.835, 0.420, 0.00, 2.4), (1.76, 0.648, 0.356, 0.01, 2.3), (1.85, 0.480, 0.312, 0.01, 2.1)]
SK_Z = [0.56, 0.20, -0.065, -0.40, -0.74, -1.08, -1.42, -1.76]
SK_A = [0.712, 0.770, 0.838, 0.940, 1.050, 1.155, 1.255, 1.345]
SK_B = [0.450, 0.504, 0.576, 0.676, 0.776, 0.868, 0.955, 1.030]
SK_CY = [0.0, 0.0, 0.01, 0.02, 0.03, 0.04, 0.05, 0.06]
SK_AMP = [0.0, 0.010, 0.026, 0.042, 0.058, 0.072, 0.084, 0.092]


def on_torso(t, z, out=0.0):
    zs = [q[0] for q in TORSO]
    a, b, cy, n = (interp(z, zs, [q[k] for q in TORSO]) for k in (1, 2, 3, 4))
    x, y = G.se(math.radians(t), a + out, b + out, n)
    return Vector((x, y + cy, z))


def fold_at(t, z):
    """The folds of all the skirts at one place, so the layers lie in each other: -1 .. 1."""
    a = math.radians(t)
    f = 0.62 * math.sin(11 * a + 0.4 + 0.5 * math.sin(1.7 * z)) + 0.38 * math.sin(7 * a + 1.7)
    d = abs((t - 91.0 + 180) % 360 - 180)
    k = ss(50.0, 34.0, d) * ss(0.30, -0.75, z)
    return f * (1 - 0.7 * k) + 0.75 * k * math.cos(2 * math.pi * (t - 91.0) / 27.0 + 0.5 * math.sin(z * 1.7))


def on_skirt(t, z, out=0.0, folds=True, tuck=False):
    zs = SK_Z[::-1]
    a, b, cy, amp = (interp(z, zs, q[::-1]) for q in (SK_A, SK_B, SK_CY, SK_AMP))
    x, y = G.se(math.radians(t), a + out, b + out, 2.3)
    q = Vector((x, y + cy, z))
    if tuck:  # a layer underneath: behind the deepest fold near it, however few points it has
        amp *= min(fold_at(t + d, z) for d in (-8, -5, -2.5, 0, 2.5, 5, 8))
    elif folds:
        amp *= fold_at(t, z)
    q += radial(q) * amp
    lim = interp(z, [-0.52, -0.34, 0.25, 0.56], [1.05, 0.745, 0.715, 0.710]) + out  # room for the hands and the cuffs
    if abs(q.x) > lim:
        q.x = math.copysign(lerp(lim, abs(q.x), ss(0.20, 0.42, abs(q.y))), q.x)
    return q


def wander(t, seed, k=1.0):
    """An uneven hem: slow waves round the figure, never a regular tooth."""
    a = math.radians(t)
    r = random.Random(seed)
    p = [r.uniform(0, 6.28) for _ in range(4)]
    return k * (0.050 * math.sin(3 * a + p[0]) + 0.035 * math.sin(7 * a + p[1]) + 0.022 * math.sin(13 * a + p[2]))


BAND = (0.24, 0.50)  # how wide the cloth passes from one leg to the other: in front, behind
SHIN = (0.25, 0.63)  # how much of it follows the shins: in front, behind (a kicked back boot lifts the hem)
SOFT = 0.2  # the sides behind hang so much more from the hips


def skirt_w(p):
    """The skin of every skirt: the weights of one surface, taken where the ray from the axis meets it, so a layer under
    the robe moves exactly like the robe over it."""
    zs = SK_Z[::-1]
    a, b, cy = (interp(p.z, zs, q[::-1]) for q in (SK_A, SK_B, SK_CY))
    d = Vector((p.x, p.y - cy, 0)).normalized()
    r = (abs(d.x / a) ** 2.3 + abs(d.y / b) ** 2.3) ** (-1 / 2.3)
    q = Vector((d.x * r, d.y * r + cy, p.z))
    side, front = abs(d.x), ss(0.10, -0.35, d.y)
    k = SOFT * ss(0.3, 0.85, side) * (1 - front)
    w = K.w_trunk(q, lerp(BAND[1], BAND[0], front), lerp(SHIN[1], SHIN[0], front))  # in front no shin: its knee bends away
    out = {b: v * (1 - k) if "Leg" in b else v for b, v in w.items()}
    out["LowerTorso"] = out.get("LowerTorso", 0.0) + sum(v * k for b, v in w.items() if "Leg" in b)
    return out


UNDER, PETTI = 0.082, 0.128  # how far the underskirt and the petticoat lie under the robe (its cloth is 0.024 thick)
HITCH = 152.0  # her right hip, toward the back: the robe's side drawn up and tucked under a cord


def norm(t):
    return (t + 90.0) % 360.0 - 90.0  # -90 .. 270


def near(t, c, w):
    return ss(w, 0.0, abs((t - c + 180.0) % 360.0 - 180.0))


def robe_hem(t):
    t = norm(t)
    z = -1.30 - 0.12 * near(t, 90, 80) + 0.10 * near(t, 90, 52) + wander(t, 3) * (1 - 0.6 * near(t, 90, 50))  # no corner between the legs
    z += 0.68 * near(t, HITCH, 56) ** 0.8
    return z + 0.20 * max(near(t, -72, 26), near(t, 250, 26))


def under_hem(t):
    return -1.42 - 0.04 * near(t, 90, 90) + 0.14 * near(t, 90, 52) + wander(t, 8, 0.8) * (1 - 0.6 * near(t, 90, 50)) + 0.05 * near(t, -90, 60)


def petti_hem(t):
    return -1.52 + wander(t, 12, 0.30) + 0.05 * near(t, -90, 68) ** 0.7 + 0.13 * near(t, 90, 52)  # v4: a flounce, not a skirt hanging under a skirt


def sheet(ts, hem, top, vs, out, amp=1.0, flare=0.0, tuck=True):
    """Rows of a skirt between its hem(t) and top(t); flare: how far the hem stands out."""
    rows, F = [], []
    for v in vs:
        row, f2 = [], []
        for t in ts:
            z = lerp(hem(t), top(t) if callable(top) else top, v)
            q = on_skirt(t, z, out * lerp(1.0, 0.95, ss(0.05, 0.38, z)), tuck=tuck)
            q += radial(q) * flare * (1 - v) ** 6
            row.append(q)
            f2.append(fold_at(t, z) * ss(0.5, -0.4, z) * amp)
        rows.append(row)
        F.append(f2)
    return rows, F


def over(outer, inner, gap, cy=0.02):
    """Moves the points of a skirt out until they lie `gap` over the skirt under it, also between its points."""
    inner.measure()
    bvh, n = K.grid_bvh([inner]), 0
    for row in outer.rows:
        for k, q in enumerate(row):
            d = Vector((q.x, q.y - cy, 0))
            far = 0.0
            for da in (-5.0, -2.5, 0.0, 2.5, 5.0):
                u = Matrix.Rotation(math.radians(da), 3, "Z") @ d.normalized()
                for dz in (-0.05, 0.0, 0.05):
                    h = bvh.ray_cast(Vector((0, cy, q.z + dz)) + u * 2.5, -u, 2.45)
                    if h[0] is not None:
                        far = max(far, 2.5 - h[3])
            if far and d.length < far + gap:
                row[k] = q + d.normalized() * (far + gap - d.length)
                n += 1
    outer.measure()
    return n


def dress():
    L1, L, pcs = "L1_Spodnia", "L2_Suknia", []
    rows = [G.ring(Vector((0, cy, z)), a, b, n, 24) for z, a, b, cy, n in TORSO]
    pcs.append(Piece("robe_body", L, "linen", "robe_body", torso_w, rows=rows, closed=True, inside=Vector((0, 0, 1.1))))
    rows = [G.ring(Vector((0, 0.02, z)), a, b, 2.1, 16) for z, a, b in ((1.79, 0.545, 0.330), (1.88, 0.430, 0.300), (2.04, 0.400, 0.315), (2.055, 0.420, 0.335))]
    pcs.append(Piece("stand", L, "linen", "stand", "UpperTorso", rows=rows, closed=True, inside=Vector((0, 0.02, 1.9))))
    # the petticoat, the underskirt, the apron, the robe: one set of folds
    # (v3: the same columns and heights in all three, so posed they stay parallel however hard the stride shears them)
    n, front = 38, 5

    def z_robe(t0, v):
        return lerp(robe_hem(t0), 0.56, v)

    def col(i, z):
        """The angle of column i at height z: the robe's columns, then those across its opening."""
        g = interp(z, [-1.5, -0.8, -0.2, 0.3, 0.56], [36.0, 28.0, 20.0, 11.0, 8.0])
        if i < n:
            return -90 + g + (360 - 2 * g) * i / (n - 1)
        return -90 - g + 2 * g * (i - n + 1) / (front + 1)

    def levels(t):
        """The underskirt's rows: its hem and border, then the robe's own rows; evenly spread where the robe is hitched up."""
        h = under_hem(t)
        a, b, k = h + 0.17, z_robe(t, 0.90), near(t, HITCH, 60) ** 0.5
        fit = (max(robe_hem(t), h + 0.26), z_robe(t, 0.22), z_robe(t, 0.42), z_robe(t, 0.62), b)
        return (h, a, *(lerp(q, lerp(a, b, (j + 1) / 5), k) for j, q in enumerate(fit)))

    def under(heights, out, flare, bunch):
        """A skirt under the robe, a row at each of heights(t)."""
        rows, F = [], []
        for j in range(len(heights(0.0))):
            row, f2 = [], []
            for i in range(n + front):
                t0 = -90 + 11 + (360 - 22) * i / (n - 1) if i < n else -90 + 11 * (2 * (i - n + 1) / (front + 1) - 1)
                z = heights(t0)[j]
                t = col(i, z)
                q = on_skirt(t, z, out * lerp(1.0, 0.80, ss(0.05, 0.38, z)))
                row.append(q + radial(q) * (flare * (j == 0) + bunch * (j == 0) * math.sin(i * 2.6 + 0.8 * math.sin(i))))
                f2.append(fold_at(t, z) * ss(0.5, -0.4, z))
            rows.append(row)
            F.append(f2)
        return rows, F
    rows, F = under(lambda t: (petti_hem(t), *levels(t)[:4]), -PETTI, 0.040, 0.014)
    pcs.append(Piece("petticoat", L, "linen", "petticoat", skirt_w, rows=rows, closed=True, fold=F, inside=Vector((0, 0, -1.4)),
                     double={"thick": 0.018, "style": "petti_in", "slot": "linen", "density": 0.30}))
    rows, F = under(levels, -UNDER, 0.012, 0.0)
    pcs.append(Piece("underskirt", L, "linen", "underskirt", skirt_w, rows=rows, closed=True, fold=F, inside=Vector((0, 0, -0.6))))
    ts = [-90 + d for d in (-27, -21.5, -16, -11, -5.5, 0, 5.5, 11, 16, 21.5, 27)]

    def apron_hem(t):
        return -0.94 + 0.10 * (abs(t + 90) / 27) ** 3 + wander(t, 21, 0.6)
    rows, F = sheet(ts, apron_hem, 0.36, (0.0, 0.05, 0.28, 0.52, 0.77, 1.0), -0.050, 1.0, 0.0, False)
    pcs.append(Piece("apron", L, "linen", "apron", skirt_w, rows=rows, closed=False, fold=F, inside=Vector((0, 0.3, -0.3)),
                     double={"thick": 0.012, "rim_only": True, "style": "apron"}))
    ts = [-90 + 11 + (360 - 22) * i / (n - 1) for i in range(n)]
    rows, F = [], []
    for v in (0.0, 0.05, 0.22, 0.42, 0.62, 0.82, 1.0):
        row, f2 = [], []
        for i, t0 in enumerate(ts):
            z = z_robe(t0, v)
            t = col(i, z)
            q = on_skirt(t, z, 0.0)
            h = near(t, HITCH, 48) * (1 - v)
            q += radial(q) * (0.05 * h * (1 + 0.9 * math.sin(i * 2.4)))  # the drawn-up cloth bunches
            row.append(q)
            f2.append(fold_at(t, z) * ss(0.5, -0.4, z) * (1 - h) + 0.9 * h * math.sin(i * 2.4))
        rows.append(row)
        F.append(f2)
    pcs.append(Piece("robe_skirt", L, "linen", "robe_skirt", skirt_w, rows=rows, closed=False, fold=F, inside=Vector((0, 0, -0.3)),
                     double={"thick": 0.024, "style": "lining", "slot": "linen", "density": 0.40}))
    for side, sx in (("Left", 1.0), ("Right", -1.0)):
        wt = K.w_arm(side)
        rows, c = [], []
        for z, q in ((0.72, 0.262), (0.86, 0.264), (1.02, 0.274), (1.18, 0.278), (1.32, 0.276)):
            cc = Vector((sx * (0.955 - 0.05 * max(0.0, z - 1.0)), 0.0, z))
            rows.append(G.ring(cc, min(q, 0.264), q, 2.1, 12))
            c.append(cc)
        for z in (1.45, 1.56, 1.645):
            e = math.sqrt(max(0.0, 1.0 - ((z - 1.36) / 0.33) ** 2))
            outer, inner = 0.875 + 0.31 * e, interp(z, [1.43, 1.53, 1.60, 1.645], [0.80, 0.79, 0.75, 0.71])
            cc = Vector((sx * (outer + inner) / 2, 0.0, z))
            rows.append(G.ring(cc, (outer - inner) / 2, 0.262 * e, 2.1, 12))
            c.append(cc)
        rows, F = K.fold_rows(rows, c, [0.0, 0.016, 0.018, 0.012, 0.004, 0, 0, 0], 5, phase=1.0)
        pcs.append(Piece("sleeve_" + side, L, "linen", "sleeve", wt, rows=rows, closed=True, fold=F, caps=(None, Vector((sx * 0.84, 0, 1.69)))))
        # the sleeve rolled up over the elbow, its lilac lining turned out
        prof = [(0.60, 0.250), (0.575, 0.300), (0.66, 0.322), (0.77, 0.312), (0.82, 0.288), (0.825, 0.255)]
        rows = []
        for j, (z, q) in enumerate(prof):
            row = G.ring(Vector((sx * 0.957, 0, z)), min(q, 0.285 + 0.02 * (j in (1, 2))), q, 2.1, 12)
            for i, p in enumerate(row):
                p.z += 0.016 * math.sin(i * 1.9 + j * 0.7 + sx) - 0.03 * (p.y / 0.3)
            rows.append(row)
        pcs.append(Piece("roll_" + side, L, "linen", "roll", wt, rows=rows, closed=True, inside=Vector((sx * 0.957, 0, 0.70))))
        prof = [(-0.05, 0.200, 0.262), (0.03, 0.196, 0.256), (0.10, 0.190, 0.246), (0.125, 0.186, 0.238), (0.24, 0.206, 0.250), (0.42, 0.212, 0.248), (0.62, 0.204, 0.226)]
        c = [Vector((sx * 0.96, -0.01, z)) for z, _, _ in prof]
        rows, F = K.fold_rows([G.ring(cc, a, b, 2.2, 12) for cc, (z, a, b) in zip(c, prof)], c, [0, 0, 0, 0.004, 0.016, 0.018, 0.008], 6, phase=0.7 * sx)
        pcs.append(Piece("sleeve_in_" + side, L1, "linen", "sleeve_in", wt, rows=rows, closed=True, fold=F))
        prof = [(-1.66, 0.250, 0.258, 0.02), (-1.36, 0.282, 0.292, 0.02), (-1.02, 0.282, 0.282, 0.0), (-0.78, 0.288, 0.288, 0.0), (-0.40, 0.300, 0.300, 0.0)]
        rows = [G.ring(Vector((sx * 0.34, cy, z)), a, b, 2.1, 10) for z, a, b, cy in prof]
        pcs.append(Piece("trousers_" + side, L1, "linen", "stockings", K.w_leg(side), rows=rows, closed=True))
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# L3 the moth shawl. Written for her left (+X); the right is its mirror and shares its place in the atlas.
# A wing = columns from the spine (t 90) round to the front, rows from the hem to the neck; its hem is a line in space.

FORE_A = [(90, (0.00, 0.700, 1.00)), (74, (0.32, 0.720, 0.93)), (56, (0.68, 0.710, 0.89)), (40, (1.02, 0.640, 0.92)), (24, (1.38, 0.480, 1.03)),
          (12, (1.70, 0.300, 1.21)), (4, (1.80, 0.150, 1.36)), (-8, (1.55, -0.04, 1.36)), (-24, (1.27, -0.300, 1.25)), (-42, (0.93, -0.510, 1.16)),
          (-58, (0.58, -0.590, 1.16)), (-70, (0.30, -0.600, 1.30))]
HIND_A = [(90, (0.00, 0.690, 0.74)), (79, (0.18, 0.725, 0.50)), (68, (0.36, 0.785, 0.20)), (58, (0.55, 0.815, 0.10)), (49, (0.70, 0.795, 0.17)),
          (40, (0.76, 0.745, 0.30)), (31, (0.72, 0.670, 0.62)), (23, (0.62, 0.620, 0.95))]


def wing_pt(ctrl, t, v, off=0.0, top=1.95, t_top=0.975, power=1.7):
    hem = cr(t, [q[0] for q in ctrl], [Vector(q[1]) for q in ctrl])
    tt = lerp(t, 90 + (t - 90) * t_top, v)
    z0 = max(hem.z, 0.86)
    base = M.col_pt(tt, lerp(z0, top, v), off)
    return base + (hem - M.col_pt(t, z0)) * (1 - v) ** power


def mirror(p):
    """The same piece on her other side."""
    def fl(q):
        return Vector((-q.x, q.y, q.z)) if q is not None else None

    def wt(q):
        w = p.weights(fl(q)) if callable(p.weights) else {p.weights: 1.0}
        return {(b.replace("Left", "Right") if "Left" in b else b.replace("Right", "Left")): x for b, x in w.items()}
    if not p.share:
        p.share = p.name
    if p.kind == "grid":
        return Piece(p.name + "_R", p.layer, p.slot, p.style, wt, rows=[[fl(q) for q in row] for row in p.rows], closed=p.closed, double=p.double,
                     caps=tuple(fl(q) for q in p.caps), uvmode=p.uvmode, fold=p.fold, inside=fl(p.inside), share=p.share)
    return Piece(p.name + "_R", p.layer, p.slot, p.style, wt, verts=[fl(q) for q in p.verts], faces=p.faces, inside=fl(p.inside), share=p.share)


def strip_prism(ol, depth, c, rot):
    """A crescent plate: its faces are strips between the two arcs (a triangulated n-gon fills the hollow in)."""
    n = len(ol)
    m = n // 2
    v = [c + rot @ Vector((x, s * depth / 2, z)) for s in (-1, 1) for x, z in ol]
    f = []
    for s in (0, n):
        for k in range(m):
            q = (k, k + 1, (n - k - 1) % n, (n - k) % n)
            q = tuple(s + i for i in dict.fromkeys(q))
            f.append(q if s == 0 else tuple(reversed(q)))
    f += [((i + 1) % n, i, n + i, n + (i + 1) % n) for i in range(n)]
    return v, f


def crescent(shape, depth, c, rot):
    return strip_prism([(q[0], q[1]) for q in P.crescent_pts(0, 0, *shape)], depth, c, rot)


def wof(p, q):
    return p.weights(q) if callable(p.weights) else {p.weights: 1.0}


def clear(body, pcs, parts, d, rigid=False, reach=0.4, margin=0.034, pick=None):
    """Moves pieces along `d` until no pose drives an arm into them: grids point by point, rigid groups as a whole."""
    fr = K.pose_frames(body, parts, ALL)

    def hit(p, q, w):
        near_ = (Vector((0, 0, 0)), Vector((margin, 0, 0)), Vector((-margin, 0, 0)), Vector((0, margin, 0)), Vector((0, -margin, 0)))
        return any(K.depth_inside(b, K.deform(q + e, w, mats)) > 0.0 for bvhs, mats in fr for b in bvhs.values() for e in near_)
    if rigid:
        for k in range(int(reach / 0.02) + 1):
            o = d * (k * 0.02)
            if not any(hit(p, q + o, wof(p, q)) for p in pcs for q in ([v for r in p.rows for v in r] if p.kind == "grid" else p.verts)):
                break
        for p in pcs:
            if p.kind == "grid":
                p.rows = [[q + o for q in r] for r in p.rows]
            else:
                p.verts = [q + o for q in p.verts]
            w0 = p.weights
            p.weights = lambda q, w0=w0, o=o: w0(q - o)
            p.inside = p.inside + o if p.inside is not None else None
            p.caps = tuple(c + o if c is not None else None for c in p.caps) if p.caps else p.caps
        print("  clear", pcs[0].name, "moved", round(o.length, 3))
        return
    n = 0
    for p in pcs:
        for row in p.rows:
            for i, q in enumerate(row):
                if pick and not pick(q):
                    continue
                for k in range(int(reach / 0.01) + 1):
                    c = q + d * (k * 0.01)
                    if not hit(p, c, wof(p, c)):
                        break
                n += k > 0
                row[i] = c
    print("  clear", pcs[0].name, "points", n)


def shawl(hb, body):
    L, pcs, r = "L3_Szal", [], random.Random(31)
    wt = K.w_shoulders(0.60, 1.74, 1.34, 0.62, 1.10)

    def wing(name, ctrl, ts, vs, wts, off, top, style):
        rows, F = [], []
        ed = [r.uniform(-0.028, 0.030) + 0.016 * (-1) ** i for i in range(len(ts))]
        for j, v in enumerate(vs):
            row, f_ = [], []
            for i, t in enumerate(ts):
                q = wing_pt(ctrl, t, v, off, top)
                f = math.sin(math.radians(t * 7.0 + 30)) * 0.6 + math.sin(math.radians(t * 12.3)) * 0.4
                f *= ss(1.0, 0.45, v) * (0 if i in (0, len(ts) - 1) else 1)
                q += radial(q) * (0.024 * f)
                row.append(q)
                f_.append(f)
            rows.append(row)
            F.append(f_)
        for i in range(1, len(ts) - 1):  # the scalloped edge, cut by hand
            rows[0][i] += (rows[0][i] - rows[1][i]).normalized() * ed[i]
        K.push_out_arms(rows, 0.340, z1=1.26, x=0.955)
        return Piece(name, L, "silk", style, wts, rows=rows, closed=False, fold=F, inside=Vector((0, -0.2, 0.9)),
                     double={"thick": 0.024, "style": style + "_in", "slot": "linen", "density": 0.42})
    ts = [90, 82, 73, 64, 55, 46, 37, 29, 21, 14, 8, 3, -4, -14, -27, -42, -57, -70]
    fore = wing("wing_fore", FORE_A, ts, (0.0, 0.14, 0.32, 0.52, 0.74, 1.0), wt, 0.0, 1.93, "wing_fore")
    pcs += [fore, mirror(fore)]
    ts = [90, 83, 75, 67, 59, 52, 45, 38, 31, 23]
    hind = wing("wing_hind", HIND_A, ts, (0.0, 0.16, 0.38, 0.66, 1.0), "UpperTorso", -0.045, 1.42, "wing_hind")
    clear(body, [hind], ("LeftUpperArm", "LeftLowerArm", "LeftHand"), Vector((-0.8, 0.6, 0)), margin=0.12)
    pcs += [hind, mirror(hind)]
    # the moth's fur: a ruff round the neck, a tapering ridge down the spine
    path = [Vector((0.53 * math.cos(math.radians(t)), 0.03 + 0.425 * math.sin(math.radians(t)), 1.900 - 0.07 * ss(0.2, -1.0, math.sin(math.radians(t)))))
            for t in [-62 + 304.0 * i / 17 for i in range(18)]]
    rows = U.fur_tube(path, lambda k: (lerp(0.050, 0.120, math.sin(math.pi * k) ** 0.5), lerp(0.050, 0.095, math.sin(math.pi * k) ** 0.5)), 6, False, 5)
    K.push_out_head(rows, hb, 0.03)
    pcs.append(Piece("ruff", L, "fur", "ruff", "UpperTorso", rows=rows, closed=True, uvmode="norm", caps=(path[0], path[-1]), inside=path[9]))
    specs = []
    for t in (-50, -33, -12, 8, 25, 40, 54, 67, 80, 92, 105, 119, 133, 148, 165, 184, 205, 230):
        a = math.radians(t + r.uniform(-4, 4))
        specs.append((Vector((0.60 * math.cos(a), 0.03 + 0.49 * math.sin(a), 1.895 - 0.05 * ss(0.2, -1.0, math.sin(a)))), r.uniform(0.17, 0.30), r.uniform(0.10, 0.14), r.uniform(-1.6, 1.6)))
    pcs += U.fur_tufts(specs, "ruff_tuft", L, "UpperTorso", lambda p: Vector((p.x, p.y, 0)).normalized())
    rows = []
    zs = (0.92, 0.99, 1.12, 1.28, 1.46, 1.64, 1.80)
    for k, z in enumerate(zs):
        hw = (0.03, 0.075, 0.105, 0.115, 0.115, 0.105, 0.09)[k]
        v = (z - 1.0) / 0.93
        c = wing_pt(FORE_A, 90.0, max(0.0, v))
        rows.append([Vector((e * hw, c.y + 0.045 * (1 - e * e) - 0.006 + 0.008 * math.sin(k * 2.1 + e * 3), z)) for e in (-1, -0.45, 0.45, 1)])
    pcs.append(Piece("spine", L, "fur", "spine", "UpperTorso", rows=rows, closed=False, inside=Vector((0, 0, 1.3))))
    # the clasp: a silver crescent with an ochre drop, cords to both edges
    c = Vector((0.0, M.col_pt(-90, 1.50).y - 0.055, 1.44))
    o = Vector((0.0, -1.0, 0.18)).normalized()
    v, f = crescent((0.150, 90.0, 0.80, 0.42, 9), 0.036, c, G.mat_look(o))
    pcs.append(Piece("clasp_moon", L, "silver", "silver", "UpperTorso", verts=v, faces=f, inside=c - Z * 0.11))
    pcs.append(stud(c + Z * 0.03 + o * 0.01, o, 0.052, "clasp_drop", L, "UpperTorso", "amber", "glass", 7, share="drop"))
    for s in (1, -1):
        e = wing_pt(FORE_A, -69.0, 0.18, 0.02)
        e = Vector((s * e.x, e.y - 0.01, e.z))
        for k, dz in enumerate((0.0, 0.09)):
            a = Vector((e.x * 0.98, e.y, e.z + dz))
            pcs.append(tube([a, a.lerp(c, 0.5) + o * 0.02 - Z * 0.02, c + X * s * 0.12 + Z * (0.02 + dz * 0.4)], 0.013, 3, f"cord_clasp_{s}_{k}", L, "silk", "cord", "UpperTorso", share="cord"))
        pcs.append(stud(e + Z * 0.045, Vector((s * 0.3, -1, 0.1)), 0.044, f"clasp_stud_{s}", L, "UpperTorso", "silver", "silver", 7))
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# L5 the corset, the belt and the tools of the trade

belt_pt = M.belt_pt


def hang_w(t, z):
    return U.w_fixed(skirt_w(on_skirt(t, z)))


def corset(body):
    L, C = "L5_Pas", 26
    rows = []
    for v in (0.0, 0.32, 0.62, 0.90, 1.0):
        row = []
        for i in range(C):
            t = 90.0 + 360.0 * i / C
            f = math.cos(math.radians(t + 90))
            top = 1.14 + 0.07 * ss(0.9, 0.5, f) * ss(-0.2, 0.4, f) - 0.02 * ss(-0.4, -1, f)
            row.append(on_torso(t, lerp(0.40, top, v), 0.036 - 0.014 * (v == 1.0)))
        rows.append(row)
    pcs = [Piece("corset", L, "linen", "corset", torso_w, rows=rows, closed=True, inside=Vector((0, 0, 0.8)), double={"thick": 0.026, "rim_only": True, "style": "corset"})]
    for sx, sd in ((1, "Left"), (-1, "Right")):
        clear(body, pcs, (sd + "UpperArm",), Vector((-sx * 0.7, 0, -0.7)), margin=0.014, reach=0.25, pick=lambda q, sx=sx: q.x * sx > 0.3)
    zs = [0.60, 0.71, 0.82, 0.93, 1.04]
    for k, (z0, z1) in enumerate(zip(zs, zs[1:])):
        for s in (-1, 1):
            a, b = on_torso(-90 + s * 7.5, z0, 0.052), on_torso(-90 - s * 7.5, z1, 0.052)
            pcs.append(tube([a, b], 0.014, 3, f"lace_{k}{s}", L, "silk", "cord", torso_w, share="lace", ends=False, inside=(a + b) / 2 + Y * 0.1 * 0))
    return pcs


def hanger(name, t, top, wt, wd=0.05, L="L5_Pas", style="strap"):
    """A strap from the belt down to `top`."""
    b = belt_pt(t, 0.075, 0.40)
    return strip(name, L, "leather", style, lambda p: wt(p) if p.z < 0.25 else torso_w(p), [top, top.lerp(b, 0.5) + out_of(t) * 0.02, b, b + Z * 0.13 - out_of(t) * 0.006],
                 Z.cross(out_of(t)).normalized(), wd, 0.012, top - out_of(t) * 0.4, share="hang")


def belt():
    L, pcs, n = "L5_Pas", [], 26
    rows = [[belt_pt(90 + 360.0 * i / n, o, 0.425) + Z * dz for i in range(n)] for dz, o in ((-0.128, 0.022), (-0.120, 0.052), (0.0, 0.062), (0.120, 0.052), (0.128, 0.022))]
    pcs.append(Piece("belt", L, "leather", "belt", torso_w, rows=rows, closed=True, inside=Vector((0, 0, 0.42))))
    c = belt_pt(-90, 0.080, 0.425)
    path = [c + X * a * 0.135 + Z * b * 0.125 for a, b in ((-1, -0.7), (-0.7, -1), (0.7, -1), (1, -0.7), (1, 0.7), (0.7, 1), (-0.7, 1), (-1, 0.7))]
    pcs.append(tube(path, 0.021, 4, "buckle", L, "silver", "silver", torso_w, closed=True, inside=c))
    pcs.append(tube([c - X * 0.13 - Y * 0.012, c + X * 0.13 - Y * 0.016], 0.015, 4, "buckle_pin", L, "silver", "silver", torso_w, inside=c, share="pin"))
    # two pockets with flaps, riding on the belt
    for k, t in enumerate((-58.0, -123.0)):
        o = out_of(t * 1.0)
        c = belt_pt(t, 0.115, 0.27)
        w2 = torso_w(Vector((0, 0, 0.20)))
        rot = G.mat_look(o)
        v, f = G.rounded_box(c, (0.30, 0.13, 0.30), 0.04, rot, 1)
        pcs.append(Piece(f"pocket_{k}", L, "leather", "pocket", U.w_fixed(w2), verts=v, faces=f, inside=c, share="pocket"))
        u = Z.cross(o).normalized()
        b = c + o * 0.072
        rows = [[b + u * (e * 0.165 * wd) + Z * (dz + 0.05 * e * e * (j < 2)) + o * d for e in (-1, -0.5, 0, 0.5, 1)] for j, (dz, d, wd) in
                enumerate(((-0.075, 0.016, 0.80), (0.0, 0.020, 0.98), (0.150, 0.010, 1.0), (0.172, -0.10, 1.0)))]
        pcs.append(Piece(f"pocket_flap_{k}", L, "leather", "flap", U.w_fixed(w2), rows=rows, closed=False, inside=c - o * 0.2, share="flap", double={"thick": 0.016, "rim_only": True, "style": "flap"}))
        pcs.append(stud(b + o * 0.022 - Z * 0.03, o, 0.030, f"pocket_stud_{k}", L, U.w_fixed(w2), "silver", "silver"))
    # three stoppered vials in loops at her right side
    for k, (t, st) in enumerate(((-146.0, "vial_g"), (-157.0, "vial_a"), (-168.0, "vial_l"))):
        o = out_of(t * 1.0)
        c = belt_pt(t, 0.115, 0.36)
        prof = [(0.040, -0.120), (0.056, -0.09), (0.056, 0.05), (0.026, 0.095), (0.030, 0.118)]
        w2 = U.w_fixed(torso_w(c))
        ax = (Z + o * 0.10 + Z.cross(o) * (0.10 * (k - 1))).normalized()
        pcs.append(Piece(f"vial_{k}", L, "glass", st, w2, rows=G.lathe(c, ax, prof, 7), closed=True, uvmode="norm", caps=(c - ax * 0.125, None), inside=c))
        pcs.append(Piece(f"cork_{k}", L, "wood", "cork", w2, rows=G.lathe(c, ax, [(0.026, 0.105), (0.030, 0.165)], 5), closed=True, uvmode="norm", caps=(None, c + ax * 0.168), inside=c + ax * 0.13, share="cork"))
        rr = [[c + ax * dz + (o * math.cos(a) + Z.cross(o) * math.sin(a)) * 0.063 for a in (-2.0, -1.0, 0.0, 1.0, 2.0)] for dz in (-0.045, 0.025)]
        pcs.append(Piece(f"loop_{k}", L, "leather", "strap", w2, rows=rr, closed=False, inside=c, share="loop"))
    return pcs


def tools(skirt, body):
    L, pcs = "L5_Pas", []
    # the herb sickle on her right hip, behind the arm: a silver crescent on a wooden handle
    t = 120.0
    o = (out_of(t) + Z * 0.05).normalized()
    wt = hang_w(t, -0.40)
    c = on_skirt(t, -0.17, 0.10, False)
    R = G.mat_look(o)
    u = R @ X
    top = c + Z * 0.30
    v, f = crescent((0.265, 25.0, 0.93, 0.27, 9), 0.022, c - Z * 0.14 - u * 0.02, R)
    pcs.append(Piece("sickle_blade", L, "silver", "blade", wt, verts=v, faces=f, inside=c - Z * 0.35))
    h0 = c - Z * 0.14 - u * 0.02 + R @ Vector((0.250 * math.cos(math.radians(106)), 0, 0.250 * math.sin(math.radians(106))))
    pcs.append(tube([h0 - Z * 0.03, h0 + Z * 0.10 + u * 0.02, h0 + Z * 0.25 + u * 0.01], lambda q: 0.026 + 0.012 * q, 6, "sickle_grip", L, "wood", "wood", wt, inside=h0 + Z * 0.1))
    g = [hanger("chain_sickle", t, h0 + Z * 0.16 + o * 0.035, wt, 0.06)]
    del top
    pcs = M.stand_off(pcs + g, skirt, o, 0.075)
    # scissors on a ribbon in front, by the pocket
    t = -80.0
    o = (out_of(-84) + Z * 0.03).normalized()
    c = on_skirt(t, -0.02, 0.06, False)
    wt = hang_w(t, 0.0)
    R, q2 = G.mat_look(o), []
    for s in (-1, 1):
        cc = c + R @ Vector((s * 0.046, 0, 0.075))
        q2.append(tube([cc + R @ Vector((0.040 * math.cos(a), 0, 0.048 * math.sin(a))) for a in [2 * math.pi * k / 7 for k in range(7)]], 0.012, 3, f"scissor_ring_{s}", L, "silver", "silver", wt, closed=True, inside=cc, share="sring"))
        v, f = G.prism([(s * 0.016 + 0.012, 0.035), (s * 0.016 - 0.012, 0.035), (-s * 0.022 - 0.004, -0.17), (-s * 0.022 + 0.004, -0.17)], 0.014, c - o * 0.006 * s, R)
        q2.append(Piece(f"scissor_blade_{s}", L, "silver", "silver", wt, verts=v, faces=f, inside=c - Z * 0.06, share="sblade"))
    q2.append(tube([c + Z * 0.10, c + Z * 0.22, belt_pt(t, 0.070, 0.34)], 0.013, 3, "chain_ribbon", L, "silk", "cord", lambda p, w=wt: w(p) if p.z < 0.2 else torso_w(p), share="cord", inside=c + Z * 0.2 - o * 0.1))
    pcs += M.stand_off(q2, skirt, o, 0.05) if False else q2
    # the firefly cage at her left front: a wicker lid and floor, bars, two sleeping beetles; no light
    t = -40.0
    o = out_of(-50)
    c = on_skirt(t, -0.16, 0.20, False)
    wt = hang_w(t, -0.28)
    q2 = [Piece("cage_floor", L, "straw", "wicker", wt, rows=G.lathe(c, Z, [(0.088, -0.185), (0.108, -0.165), (0.104, -0.135)], 8), closed=True, uvmode="norm", caps=(c - Z * 0.19, c - Z * 0.135), inside=c - Z * 0.16),
          Piece("cage_lid", L, "straw", "wicker", wt, rows=G.lathe(c, Z, [(0.112, 0.085), (0.112, 0.112), (0.062, 0.165), (0.024, 0.185)], 8), closed=True, uvmode="norm", caps=(c + Z * 0.085, c + Z * 0.19), inside=c + Z * 0.12)]
    for k in range(8):
        a = 2 * math.pi * k / 8
        d = Vector((math.cos(a), math.sin(a), 0))
        q2.append(tube([c + d * 0.096 - Z * 0.14, c + d * 0.128 - Z * 0.02, c + d * 0.102 + Z * 0.09], 0.0095, 3, f"cage_bar_{k}", L, "straw", "twig", wt, share="bar", ends=False, inside=c + d * 0.115))
    for k, d in enumerate((Vector((0.04, -0.03, -0.09)), Vector((-0.045, 0.02, 0.0)), Vector((0.02, 0.05, 0.05)))):
        q2.append(Piece(f"firefly_{k}", L, "wood", "firefly", wt, rows=G.lathe(c + d - Z * 0.02, Z + X * 0.4 * (k - 1), [(0.022, 0.0), (0.026, 0.03)], 5), closed=True, uvmode="norm", caps=(c + d - Z * 0.03, c + d + Z * 0.035), inside=c + d, share="firefly"))
    ring = [c + Z * 0.215 + Vector((math.cos(a) * o.y, -math.cos(a) * o.x, math.sin(a))) * 0.036 for a in [2 * math.pi * k / 6 for k in range(6)]]
    q2.append(tube(ring, 0.010, 3, "cage_ring", L, "silver", "silver", wt, closed=True, inside=c + Z * 0.215))
    q2.append(hanger("chain_cage", t, c + Z * 0.24, wt, 0.045))
    pcs += M.stand_off(q2, skirt, o, 0.07)
    # herbs drying head down at her left back: lavender and sage, tied with cord
    r = random.Random(9)
    for m, (t, ln, st, hd) in enumerate(((57.0, 0.52, "lavender", 7), (46.0, 0.42, "leafy", 5))):
        o = (out_of(t) + Z * 0.08).normalized()
        c = on_skirt(t, -0.01, 0.10, False)
        wt = hang_w(t, -0.22)
        q2 = [Piece(f"herb_tie_{m}", L, "straw", "stems", wt, rows=G.lathe(c, -Z, [(0.050, -0.10), (0.030, 0.0), (0.066, 0.17)], 7), closed=True, uvmode="norm", caps=(c + Z * 0.10, None), inside=c, share="stems")]
        u = Z.cross(o).normalized()
        for k in range(hd):
            a = 2 * math.pi * k / hd + r.uniform(-0.3, 0.3)
            d = (-Z + u * 0.34 * math.cos(a) + o * 0.26 * math.sin(a)).normalized()
            p0 = c - Z * r.uniform(0.07, 0.13) + d * 0.03
            e = ln * r.uniform(0.62, 0.95)
            path = [p0, p0 + d * e * 0.35, p0 + d * e * 0.72 - Z * 0.02, p0 + d * e - Z * 0.05]
            rad = (0.016, 0.040, 0.036, 0.010) if st == "lavender" else (0.018, 0.062, 0.050, 0.008)
            rows = G.tube_rows(path, 1.0, 4, False)
            rows = [[q + (p - q) * rad[j] for p in row] for j, (q, row) in enumerate(zip(path, rows))]
            q2.append(Piece(f"herb_{m}_{k}", L, "straw", st, wt, rows=rows, closed=True, uvmode="norm", caps=(None, path[-1] - Z * 0.01), inside=path[1], share=st))
        q2.append(tube([c + Z * 0.09, belt_pt(t, 0.066, 0.36)], 0.014, 3, f"chain_herb_{m}", L, "silk", "cord", lambda p, w=wt: w(p) if p.z < 0.2 else torso_w(p), share="cord", inside=c + Z * 0.2 - o * 0.1))
        pcs += M.stand_off(q2, skirt, o, 0.045)
    # the notebook on the small of the back, a strap round it
    t = 90.0
    o = (out_of(90) + Z * 0.02).normalized()
    c = belt_pt(t, 0.135, 0.20)
    w2 = U.w_fixed(torso_w(Vector((0, 0, 0.2))))
    rot = G.mat_look(o) @ Matrix.Rotation(math.radians(5), 3, "Y")
    v, f = G.rounded_box(c, (0.34, 0.12, 0.42), 0.018, rot, 1)
    pcs.append(Piece("book", L, "leather", "book", w2, verts=v, faces=f, inside=c))
    q = c + o * 0.066
    v, f = crescent((0.085, 20.0, 0.80, 0.42, 6), 0.018, q + rot @ Vector((0.02, 0, 0.03)), rot)
    pcs.append(Piece("book_moon", L, "silver", "silver", w2, verts=v, faces=f, inside=q - (rot @ X) * 0.05))
    for k, e in enumerate((-0.105, 0.105)):
        a = c + rot @ Vector((e, 0, 0))
        pcs.append(strip(f"book_sling_{k}", L, "leather", "strap", w2, [a + Z * 0.33 - o * 0.05, a + Z * 0.222 + o * 0.03, a + o * 0.072 + Z * 0.15, a + o * 0.072 - Z * 0.15, a - Z * 0.224 + o * 0.02],
                         rot @ X, 0.055, 0.010, c, share="bsling"))
    # the cord that holds the robe's side up
    t = HITCH
    a = belt_pt(t, 0.070, 0.34)
    z = robe_hem(t)
    b = on_skirt(t, z + 0.30, 0.10, False)
    e = on_skirt(t, z + 0.10, 0.02, False)
    wt = hang_w(t, z + 0.2)
    w3 = lambda p: wt(p) if p.z < -0.1 else {**{}, **skirt_w(p)}  # noqa: E731
    for k, s in enumerate((-1, 1)):
        u = Z.cross(out_of(t)) * s * 0.035
        pcs.append(tube([a + u, on_skirt(t, 0.05, 0.115, False) + u, b + u * 0.4, e], 0.016, 3, f"hitch_cord_{k}", L, "silk", "cord", w3, share="cord", inside=b - out_of(t) * 0.3))
    pcs.append(stud(b + out_of(t) * 0.02, out_of(t), 0.060, "hitch_knot", L, wt, "silver", "silver", 8, share="knot"))
    clear(body, pcs[-3:], ("RightHand", "RightLowerArm"), Vector((0.5, 0.5, 0)), True, margin=0.05)
    return pcs


def boots():
    pcs = [p for p in U.boots() if not p.name.startswith("lace_")]
    a = cialo_b.J("LeftAnkle")
    for side, sx in (("Left", 1.0), ("Right", -1.0)):
        cc = Vector((sx * a.x, a.y + 0.025, -1.70))
        rows = [[cc + Vector((math.cos(q) * (0.302 + dr), math.sin(q) * (0.314 + dr), dz)) for q in [2 * math.pi * i / 12 for i in range(12)]]
                for dz, dr in ((-0.036, 0.0), (0.0, 0.018), (0.036, 0.0))]
        pcs.append(Piece("boot_strap_" + side, "L6_Buty", "leather", "strap", side + "LowerLeg", rows=rows, closed=True, inside=cc, share="bstrap"))
        o = Vector((sx * 0.55, -0.84, 0)).normalized()
        c = cc + Vector((o.x * 0.316, o.y * 0.328, 0))
        pcs.append(stud(c, o, 0.050, "boot_stud_" + side, "L6_Buty", side + "LowerLeg", "silver", "silver", 7))
    for p in pcs:
        p.layer = "L6_Buty"
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# L7 the hat (rigid, Head)

HAT_O = Vector((0.0, 0.02, 2.69))
SEAM = 40.0
CROWN_N = 16
SPINE = ([((0, 0, 0.0), 0.690, 2.7), ((0, 0, 0.20), 0.664, 2.6), ((0.0, 0.02, 0.36), 0.605, 2.4), ((0.0, 0.05, 0.50), 0.605, 2.3), ((0.0, 0.07, 0.59), 0.500, 2.2),
          ((0.02, 0.09, 0.77), 0.515, 2.1), ((0.07, 0.11, 0.97), 0.420, 2.1), ((0.18, 0.14, 1.14), 0.400, 2.0), ((0.42, 0.17, 1.28), 0.315, 2.0), ((0.72, 0.20, 1.35), 0.290, 2.0),
          ((1.03, 0.22, 1.28), 0.225, 2.0), ((1.32, 0.24, 1.11), 0.185, 2.0), ((1.57, 0.25, 0.86), 0.125, 2.0), ((1.80, 0.25, 0.60), 0.070, 2.0)], (1.90, 0.25, 0.45))


def spine():
    return SPINE


def hat_rot():
    return Matrix.Rotation(math.radians(2.5), 3, "Y") @ Matrix.Rotation(math.radians(-5.0), 3, "X")


def hat_w(p):
    return HAT_O + hat_rot() @ p


def cock(t):
    """1 where the brim is turned up against the crown: from her brow round to behind her right ear, over the weapon hand."""
    return ss(88.0, 50.0, abs((t + 146.0 + 180.0) % 360.0 - 180.0))


def brim_local(t, s):
    """The brim at angle t (-90 the face, 0 her left, 90 the back), s 0 at the crown .. 1 at the edge: wide, soft, low at
    the sides, lifted a little behind (a staff on the back, the hair) and over the brow; cocked on her right, clear of a staff."""
    a, b = math.cos(math.radians(t)), math.sin(math.radians(t))
    x0, y0 = G.se(math.radians(t), 0.680, 0.695, 2.7)
    r0 = math.hypot(x0, y0)
    wav = math.sin(math.radians(5 * t + 100)) * 0.6 + math.sin(math.radians(8 * t - 20)) * 0.4
    up = near(t, 92, 85)
    R = 1.50 + 0.04 * wav - 0.10 * near(t, -90, 60)
    R = lerp(R, 1.20 + 0.03 * wav, up)
    z = 0.03 * s + 0.060 * wav * s ** 1.5
    z += 0.27 * up * s ** 1.6
    z -= (0.23 * near(t, 176, 58) + 0.15 * near(t, 6, 50)) * s ** 1.6
    z += 0.06 * s ** 2 * near(t, -100, 44) - 0.09 * s * near(t, -48, 26) - 0.07 * s * near(t, 142, 20)
    r = lerp(r0, R, s)
    k = cock(t)
    r = lerp(r, r0 + interp(s, [0, 0.28, 0.66, 1.0], [0, 0.034, 0.014, -0.060]) * (s <= 1) - (s > 1) * 0.060, k)
    z = lerp(z, interp(s, [0, 0.28, 0.66, 1.0], [0, 0.030, 0.250, 0.470]) + 0.035 * wav * s + max(0.0, s - 1) * 0.5, k)
    return Vector((a * r, b * r, z))


def crown_ring(k, off=0.0):
    sp, _ = spine()
    cs = [Vector(q[0]) for q in sp]
    j = min(int(k), len(sp) - 2)
    f = k - j
    ks = list(range(len(sp)))
    c, r = (cr(k, ks, cs), cr(k, ks, [q[1] for q in sp])) if k > 5 else (cs[j].lerp(cs[j + 1], f), lerp(sp[j][1], sp[j + 1][1], f))
    r, n = r + off, lerp(sp[j][2], sp[j + 1][2], f)
    T = [(cs[min(i + 1, len(cs) - 1)] - cs[max(i - 1, 0)]).normalized() for i in range(len(cs))]
    T[0] = T[1] = Z.copy()
    rot = Z.rotation_difference(T[j].lerp(T[j + 1], f).normalized()).to_matrix()
    row, soft = [], ss(1.6, 3.2, k)
    for i in range(CROWN_N):
        an = SEAM + 360.0 * i / CROWN_N
        x, y = G.se(math.radians(an), r, r * 1.02 if k < 2 else r, n)
        q = 1 + soft * (0.060 * math.sin(math.radians(2 * an) + 1.9 * k) + 0.045 * math.sin(math.radians(3 * an) - 2.7 * k + 1.0))
        q -= 0.15 * ss(1.8, 2.6, k) * ss(4.4, 3.4, k) * near(an, 120, 42)
        dz = soft * ss(9.5, 8.0, k) * (0.070 * math.sin(math.radians(an) + 1.7 * k) + 0.018 * math.sin(math.radians(3 * an) + k))
        row.append(c + rot @ Vector((x * q, y * q, dz)))
    return row


def crown_ks():
    return [0.85, 2, 3, 4, 5, 6, 6.5, 7, 7.5, 8, 8.5, 9, 9.5, 10, 10.5, 11, 12, 13]


def moon(kind, r, c, o, name, L):
    """A silver moon, both faces swelling a little from a dark rim: "full", "half", "crescent" (the last two waning)."""
    R, pcs = G.mat_look(o), []
    for s in (-1, 1):
        def at(x, z, d, s=s):
            return c + R @ Vector((x, s * d, z))
        if kind == "crescent":
            n, arcs = 9, []
            pts = [Vector((q[0], q[1])) for q in P.crescent_pts(-0.36 * r, 0, r, 0.0, 0.70, 0.46, n)]
            a, b = pts[:n + 1], [pts[0]] + pts[n + 1:][::-1] + [pts[n]]
            for k, d in ((0.0, 0.0), (0.45, 0.045), (1.0, 0.0)):
                arcs.append([at(p.x + (q.x - p.x) * k, p.y + (q.y - p.y) * k, d) for p, q in zip(a, b)])
            rows, closed, ins = arcs, False, c + R @ Vector(((a[n // 2].x + b[n // 2].x) / 2, -s * 0.5, 0))
        else:
            if kind == "full":
                ol = [(r * math.cos(2 * math.pi * k / 28), r * math.sin(2 * math.pi * k / 28)) for k in range(28)]
            else:
                ol = [(-r * (math.cos(a) - 0.40), r * math.sin(a)) for a in [math.radians(-90 + 180 * k / 9) for k in range(10)]]
                ol += [(0.40 * r, r * (1 - 2 * k / 4)) for k in (1, 2, 3)]
            rows = [[at(x * k, z * k, d) for x, z in ol] for k, d in ((1.0, 0.0), (0.76, 0.034), (0.004, 0.052))]
            closed, ins = True, c - (R @ Y) * s * 0.5
        pcs.append(Piece(f"{name}_{s}", L, "bone", "moon_" + kind, "MoonChain", rows=rows, closed=closed, uvmode="norm", inside=ins, share="moon_" + kind))
    return pcs


def hat():
    L, pcs, r = "L7_Kapelusz", [], random.Random(17)
    half = {"back": [8.0 + 172.0 * i / 20 for i in range(21)], "front": [180.0 + 188.0 * i / 19 for i in range(20)]}
    for nm, an in half.items():
        rows = []
        for s in (1.0, 0.66, 0.28, 0.0):
            rows.append([hat_w(brim_local(norm(t), s + (r.uniform(-0.016, 0.010) if s == 1.0 and 0 < i < len(an) - 1 else 0.0))) for i, t in enumerate(an)])
        pcs.append(Piece("brim_" + nm, L, "felt", "brim_" + nm, "Head", rows=rows, closed=False, inside=HAT_O - Z * 3,
                         double={"thick": 0.028, "style": "brim_under", "slot": "felt", "density": 0.55}))
    rows = [[hat_w(q) for q in crown_ring(k)] for k in crown_ks()]
    pole = hat_w(Vector(spine()[1]))
    pcs.append(Piece("crown", L, "felt", "crown", "Head", rows=rows, closed=True, caps=(None, pole), inside=HAT_O + Z * 0.2))
    # the band inside: it covers the hair's cut edge (and any skin over it) all round
    rows = []
    for z, o in ((-0.105, -0.004), (-0.055, 0.010), (0.045, -0.012)):
        rows.append([hat_w(Vector((*G.se(math.radians(SEAM + 22.5 * i), 0.690 + o, 0.705 + o, 2.7), z + 0.055 * (z < 0) * near(SEAM + 22.5 * i, -90, 75)))) for i in range(16)])
    pcs.append(Piece("hat_sweat", L, "felt", "hat_sweat", "Head", rows=rows, closed=True, inside=HAT_O))
    # a faded lilac scarf wound round the crown, knotted at the back right, one tail over the brim
    def thin(an):  # wound flatter under the turned-up brim
        return 1 - 0.45 * near(an, -138, 60)
    rows = []
    for z, o in ((0.0, 0.040), (0.10, 0.062), (0.225, 0.040), (0.24, 0.0)):
        row = []
        for i in range(18):
            an = SEAM + 360.0 * i / 18
            x, y = G.se(math.radians(an), 0.686 - 0.09 * z + o * thin(an), 0.700 - 0.09 * z + o * thin(an), 2.65)
            row.append(hat_w(Vector((x, y, z + (0.030 * math.sin(math.radians(an - 60)) + 0.014 * math.sin(math.radians(4 * an))) * (z > 0)))))
        rows.append(row)
    pcs.append(Piece("hat_band", L, "silk", "hat_band", "Head", rows=rows, closed=True, inside=HAT_O))
    R = hat_rot()

    def at(t, z, off):
        x, y = G.se(math.radians(t), 0.686 - 0.09 * z + off, 0.700 - 0.09 * z + off, 2.65)
        return hat_w(Vector((x, y, z)))

    def o_at(t, up=0.06):
        return (R @ Vector((math.cos(math.radians(t)), math.sin(math.radians(t)), up))).normalized()
    tk = 128.0
    kc = at(tk, 0.12, 0.080)
    v, f = G.rounded_box(kc, (0.19, 0.13, 0.21), 0.05, R @ Matrix.Rotation(math.radians(tk - 90), 3, "Z") @ Matrix.Rotation(0.25, 3, "Y"), 1)
    pcs.append(Piece("hat_knot", L, "silk", "hat_knot", "Head", verts=v, faces=f, inside=kc))
    cs = [hat_w(brim_local(tk + 6 * s, s) + Z * lf) for s, lf in ((0.10, 0.12), (0.45, 0.050), (0.80, 0.045), (1.03, 0.045))]
    out = o_at(tk + 6, 0.0)
    cs += [cs[-1] + out * 0.06 - Z * 0.22, cs[-1] + out * 0.02 - Z * 0.46]
    sd = Z.cross(out).normalized()
    rows = [[c - sd * (0.075 + 0.012 * k) + Z * 0.02 * math.sin(k * 1.4), c + Z * 0.014 + out * 0.004, c + sd * (0.075 + 0.012 * k) - Z * 0.02 * math.sin(k * 1.4)] for k, c in enumerate(cs)]
    rows[-1][0].z -= 0.08
    pcs.append(Piece("hat_tail", L, "silk", "hat_tail", "Head", rows=rows[::-1], closed=False, inside=HAT_O - Z * 0.6, double={"thick": 0.012, "style": "hat_tail", "slot": "silk", "density": 0.5}))
    # dried herbs tucked behind the scarf at her right side (v4: out of the way of a staff in the hand), held by a crescent pin
    t0 = -172.0
    for k, (dt, ln, lean, st) in enumerate(((-10, 0.50, -0.35, "lavender"), (-2, 0.56, -0.24, "lavender"), (6, 0.44, 0.10, "leafy"), (13, 0.50, -0.12, "lavender"))):
        o = o_at(t0 + dt, 0.0)
        b = at(t0 + dt, 0.14, 0.020)
        u = Z.cross(o).normalized()
        d = ((R @ Z) + u * lean - o * 0.10).normalized()
        path = [b, b + d * ln * 0.45, b + d * ln * 0.75, b + d * ln]
        rad = (0.014, 0.036, 0.042, 0.010) if st == "lavender" else (0.018, 0.068, 0.054, 0.010)
        rows = [[q + (p - q) * rad[j] for p in row] for j, (q, row) in enumerate(zip(path, G.tube_rows(path, 1.0, 4, False)))]
        pcs.append(Piece(f"hat_herb_{k}", L, "straw", st, "Head", rows=rows, closed=True, uvmode="norm", caps=(None, path[-1] + d * 0.01), inside=path[1], share=st))
    c, o = hat_w(brim_local(-176.0, 0.62)), o_at(-176.0, 0.12)  # on the turned-up brim: it holds it there
    c = c + o * 0.038
    v, f = crescent((0.150, 60.0, 0.78, 0.42, 6), 0.026, c, G.mat_look(o))
    pcs.append(Piece("hat_pin", L, "silver", "silver", "Head", verts=v, faces=f, inside=c - (Z.cross(o) * 0.05 + Z * 0.08)))
    pcs += mobile(L)
    return pcs


MOONS = {"full": 0.320, "half": 0.310, "crescent": 0.2825}  # v4: the lower two a quarter larger


def mobile(L):
    """The phases of the moon on strings under the crown's tip: one rigid piece on the bone MoonChain."""
    pcs, face, a = [], Vector((0.22, 1.0, 0.10)).normalized(), HINGES["MoonChain"][1]
    top = a.z + 0.03
    for k, (kind, r, gap) in enumerate((("full", MOONS["full"], 0.10), ("half", MOONS["half"], 0.125), ("crescent", MOONS["crescent"], 0.125))):
        z = (a.z if k == 0 else top) - gap - r
        pcs += moon(kind, r, Vector((a.x, a.y, z)), face, f"phase_{k}", L)
        pcs.append(tube([Vector((a.x, a.y, top)), Vector((a.x, a.y, z + r * 0.93))], 0.013, 3, f"string_{k}", L, "silk", "string", "MoonChain", share="string", ends=False))
        top = z - r * 0.93
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# painter layers

M.crown_spine, M.crown_ks, M.felt = spine, crown_ks, felt


def lay_soft_folds():
    """The folds of the crown in soft felt: wide shallow valleys where a ring is pinched, a rubbed lip over them, few creases."""
    def f(cv):
        p, rad = E.REG["crown"], [q[1] for q in spine()[0]]
        rv = np.interp(range(len(rad)), crown_ks(), p.row_v)
        wob = E.noise(cv, 0.35, 41) * 0.045 + E.noise(cv, 0.10, 42) * 0.010
        d_, l_ = felt()[1], felt()[2]
        for k in range(2, len(rad) - 1):
            pinch = (rad[k - 1] + rad[k + 1]) / 2 - rad[k]
            sv = rv[k] * p.H
            if pinch > 0.004:
                w = 0.058 + 0.016 * E.noise(cv, 0.2, 60 + k)
                E.blend(cv, np.exp(-((cv.sv - sv + wob) / w) ** 2) * 0.55, d_)
                E.crease(cv, cv.sv - sv + wob, w * 0.55, 0.14, 0.12)
            elif pinch < -0.012:
                m = np.exp(-((cv.sv - sv + wob) / 0.060) ** 2) * (0.55 + 0.6 * E.noise(cv, 0.08, 70 + k))
                E.blend(cv, np.clip(m, 0, 1) * 0.40, l_)
        r = random.Random(43)
        for _ in range(15):
            sv = r.uniform(0.18, 0.90) * p.H
            su = r.uniform(-0.92, 0.92) * cv.half_at(sv)
            a, ln = r.uniform(-0.5, 0.5), r.uniform(0.12, 0.28)
            u = (cv.su - su) * math.cos(a) + (cv.sv - sv) * math.sin(a)
            v = -(cv.su - su) * math.sin(a) + (cv.sv - sv) * math.cos(a) + 0.35 * u * u / ln * r.choice((-1, 1))
            env = np.clip(1 - (u / ln) ** 2, 0, 1)
            cv.mul(1 - env * 0.17 * np.exp(-(v / 0.026) ** 2) + env * 0.11 * np.exp(-((v - 0.042) / 0.024) ** 2))
            cv.hgt = cv.hgt - 0.4 * env * np.exp(-(v / 0.026) ** 2)
        E.blend(cv, np.clip(1 - cv.sv / 0.16, 0, 1) ** 1.3 * 0.55, d_)
        E.blend(cv, np.clip((cv.V - 0.86) / 0.14, 0, 1) * 0.35 * (0.8 + 0.5 * E.noise(cv, 0.05, 44)), l_)
    return f


def lay_moon(kind):
    """Beaten silver: grey seas, lit from the upper left, a dark ink rim that holds the shape against the sky."""
    def f(cv):
        U_, V_ = np.broadcast_arrays(cv.U, cv.V)
        if kind == "crescent":  # V runs from the outer arc to the inner one, U from horn to horn
            w = 0.76 * MOONS["crescent"] * np.sin(np.clip(U_, 0, 1) * math.pi) ** 0.8 + 1e-3
            edge = np.minimum(np.minimum(V_, 1 - V_) * w, np.minimum(U_, 1 - U_) * 0.8)
            shade, sea = 1.08 - 0.20 * V_, np.clip(E.noise(cv, 0.05, 5) * 1.6 - 0.5, 0, 0.6)
        else:
            r = MOONS[kind]
            rho = 1 - 0.97 * V_
            a = 2 * math.pi * U_
            x, y = rho * np.cos(a), rho * np.sin(a)
            edge = (1 - rho) * r * (1.0 if kind == "full" else 0.8)
            if kind == "full":
                shade = 1.0 + 0.16 * y - 0.20 * x * 0 - 0.22 * rho ** 3
                sea = np.zeros_like(rho)
                for q, w, s in ((-0.25, 0.25, 0.34), (0.30, 0.34, 0.20), (0.36, -0.22, 0.27), (-0.34, -0.34, 0.20), (0.02, -0.56, 0.14), (-0.62, 0.02, 0.13)):
                    d = np.hypot(x - q, y - w) / s
                    sea = np.maximum(sea, np.clip((1 - d) * 5, 0, 1))
                    cv.mul(1 + 0.14 * np.exp(-((d - 1.12) / 0.10) ** 2))
            else:
                shade, sea = 1.02 - 0.20 * rho ** 3, np.clip(E.noise(cv, 0.09, 6) * 2 - 0.7, 0, 1)
        rim = 0.032 if kind == "full" else 0.023
        E.blend(cv, np.clip(sea, 0, 1) * (0.55 if kind == "full" else 0.35), "#8E97A6")
        cv.mul(shade)
        E.blend(cv, np.clip((rim - edge) / 0.009 + 0.5, 0, 1), INK_D, 0.4)
        cv.hgt = cv.hgt - 0.5 * np.clip(sea, 0, 1) - 0.6 * np.clip((rim - edge) / 0.009 + 0.5, 0, 1)
    return f


def lay_moth(name, hind, eye, seed):
    """A moth's wing in dyed and embroidered cloth: a dark furred root, two wavering lines across, a pale scalloped margin,
    veins running from the root, dust of scales; one eye. eye: (x, z, r) on the back."""
    def f(cv):
        pc, pos = E.REG[name], E.pos_of(name, cv)
        u, v = cv.su / np.maximum(cv.half, 1e-3), cv.V
        big, mid, fine = E.noise(cv, 0.30, seed), E.noise(cv, 0.09, seed + 1), E.noise(cv, 0.018, seed + 2)
        E.blend(cv, np.clip((v - 0.52) / 0.36 + 0.25 * mid, 0, 1) * 0.80, WING_D)
        E.blend(cv, np.exp(-((v - 0.44 - 0.02 * big) / 0.10) ** 2) * 0.55, WING_L)
        E.blend(cv, np.exp(-((v - 0.19 - 0.02 * mid) / 0.075) ** 2) * 0.62, "#6A5054")
        nv = 9 if hind else 13
        ph = (u * 0.5 + 0.5) * nv
        cell = np.abs(ph % 1 - 0.5) * 2  # 0 between two veins, 1 on a vein
        # lines across: the inner one jagged, the outer one in arcs hung from vein to vein
        for c, w, col, a in ((0.625, 0.016, INK, 0.56), (0.600, 0.012, CREAM, 0.52), (0.655, 0.010, OCHRE, 0.30)):
            y = c + 0.030 * (cell - 0.5) + 0.018 * big
            E.blend(cv, np.exp(-((v - y) / w) ** 2) * a, col, 0.5)
        for c, w, col, a in ((0.295, 0.013, INK, 0.56), (0.272, 0.012, CREAM, 0.55)):
            y = c + 0.034 * cell ** 2 + 0.012 * big
            E.blend(cv, np.exp(-((v - y) / w) ** 2) * a, col, 0.5)
        # the margin: pale, a dark half moon in every cell
        m = np.clip((0.105 + 0.030 * cell ** 2 - v) / 0.012, 0, 1)
        E.blend(cv, m * 0.62, WING_L)
        q = np.hypot((ph % 1 - 0.5) * 0.17, (v - 0.075) * 1.0)
        E.blend(cv, np.clip((0.040 - q) / 0.006, 0, 1) * (np.hypot((ph % 1 - 0.5) * 0.17, v - 0.105) > 0.040) * 0.9, INK, 0.4)
        E.blend(cv, np.clip((0.050 + 0.012 * mid - v) / 0.014, 0, 1) * 0.88, "#2C2630")  # the wing's dark edge: it reads at 35 studs
        vein = np.exp(-((1 - cell) * cv.half / nv / 0.012) ** 2) * np.clip(1.1 - v, 0, 1)
        cv.mul(1 - 0.23 * vein + 0.08 * np.exp(-(((1 - cell) * cv.half / nv - 0.026) / 0.012) ** 2))
        cv.hgt = cv.hgt + 0.7 * vein
        cv.mul(1 + 0.16 * fine + 0.10 * mid)
        E.blend(cv, np.clip(fine * 1.6 + big * 0.5 - 0.9, 0, 1) * 0.5, LILAC_L)
        cv.hgt = cv.hgt + 0.25 * fine
        x, z, r = eye
        hit = K.grid_bvh([pc]).ray_cast(Vector((x, 4, z)), -Y, 8)
        n = hit[1] if hit[1].y > 0 else -hit[1]
        lay_eye(cv, pos, tuple(hit[0]), tuple(n), r, seed)
    return f


def lay_eye(cv, pos, C, N, r, seed):
    """The wing's eye: a ring of ink, a cream crescent, ochre, lilac, and in the black pupil a thin moon."""
    a, b, dep = E.local(pos, C, N, (0, 0, 1))
    near_ = (np.abs(dep) < r * 1.5).astype(np.float32)
    rho = np.hypot(a, b) / r * (1 + 0.035 * E.noise(cv, 0.03, seed + 9))
    e = 1.0 / max(4.0, cv.ppu * r)

    def disc(k):
        return np.clip((k - rho) / e + 0.5, 0, 1) * near_
    E.blend(cv, np.clip(1.55 - rho, 0, 1) * near_ * 0.55, "#8A5534")
    E.blend(cv, disc(1.06), INK_D, 0.3)
    ang = np.arctan2(b, a)
    tick = (1 + 0.12 * np.sin(ang * r * 0.8 * 2 * math.pi / 0.026))[..., None]
    E.blend(cv, disc(0.93), P.hexf(CREAM)[None, None, :] * tick, 0.7)
    E.blend(cv, disc(0.93) * np.clip((np.hypot(a, b + 0.16 * r) / r - 0.80) * 0 + (-b / r - 0.05) * 6, 0, 1), P.hexf(LILAC)[None, None, :] * tick, 0.7)
    E.blend(cv, disc(0.74), INK_D, 0.4)
    E.blend(cv, disc(0.68), P.hexf(OCHRE)[None, None, :] * (tick * (1.18 - 0.35 * rho)[..., None]), 0.8)
    E.blend(cv, disc(0.42), "#14151C", 0.2)
    q = disc(0.33) * (np.hypot(a - 0.13 * r, b - 0.05 * r) / r > 0.27)
    E.blend(cv, q * 0.95, "#C9CFD6", 0.9)


def lay_fur(cols, seed, length=0.11, n=900, along_u=True, lean=0.5):
    """Tufted moth fur: many short tapering strokes, light over dark."""
    def f(cv):
        r = random.Random(seed)

        def draw(d):
            for k in range(int(n * cv.W * cv.H)):
                x, y = r.uniform(-0.1, 1.1) * cv.w, r.uniform(-0.1, 1.1) * cv.h
                ln = length * r.uniform(0.5, 1.2) * cv.ppu
                an = r.gauss(0, lean) + (0 if along_u else math.pi / 2)
                dx, dy = math.cos(an) * ln, math.sin(an) * ln
                w = max(1.0, 0.010 * cv.ppu)
                c = P.rgb8(P.hexf(cols[min(len(cols) - 1, int(k / (n * cv.W * cv.H) * len(cols) * r.uniform(0.7, 1.1)))]))
                d.polygon([(x - dy / ln * w, y + dx / ln * w), (x + dy / ln * w, y - dx / ln * w), (x + dx, y + dy)], fill=c + (215,))
        cv.overlay(draw, relief=0.4)
    return f


def lay_phase_row(off, r, step, col, dark, sprig=None, relief=0.8):
    """The phases of the moon embroidered in a row over the hem, a herb sprig after every full round."""
    def f(cv):
        w = 2 * cv.half_at(off)
        n = max(5, int(round(w / step)))
        kinds = ("c", "h", "f", "h2", "c2", "s")

        def draw(d):
            for k in range(n):
                su = -w / 2 + w * (k + 0.5) / n
                x, y = cv.px(su, off)
                rr, kd = r * cv.ppu, kinds[k % 6]
                c, dk = P.rgb8(P.hexf(col)), P.rgb8(P.hexf(dark))
                if kd == "s":
                    sc = P.rgb8(P.hexf(sprig or col))
                    lw = max(1, int(0.010 * cv.ppu))
                    d.line((x, y + rr * 1.4, x, y - rr * 1.5), fill=sc, width=lw)
                    for i, q in enumerate((0.8, 0.2, -0.4, -1.0)):
                        for s in (-1, 1):
                            a, b = x + s * rr * 0.42, y + q * rr - rr * 0.35
                            d.ellipse((a - rr * 0.32, b - rr * 0.20, a + rr * 0.32, b + rr * 0.20), fill=sc)
                    continue
                o = rr * 0.24
                pts = lambda q: ([(x + q * math.cos(t), y + q * math.sin(t)) for t in [2 * math.pi * i / 20 for i in range(20)]] if kd == "f" else  # noqa: E731
                                 [(x + (1 if kd == "h" else -1) * (q * math.cos(t) - 0.3 * q), y + q * math.sin(t)) for t in [math.radians(-90 + 180 * i / 14) for i in range(15)]] if kd[0] == "h" else
                                 P.crescent_pts(x + (0.35 if kd == "c" else -0.35) * rr, y, q, 180.0 if kd == "c" else 0.0, 0.80, 0.42, 14))
                d.polygon(pts(rr + o), fill=dk + (200,))
                d.polygon(pts(rr), fill=c)
                if kd == "f":
                    for a, b, q in ((-0.3, -0.25, 0.22), (0.35, 0.1, 0.16), (-0.1, 0.42, 0.13)):
                        d.ellipse((x + (a - q) * rr, y + (b - q) * rr, x + (a + q) * rr, y + (b + q) * rr), fill=P.rgb8(P.hexf(col) * 0.78))
        cv.overlay(draw, relief=relief)
        E.blend(cv, (np.abs(cv.sv - off + r * 2.0) < 0.007) * (np.sin(cv.su * 2 * math.pi / 0.06) > -0.4) * 0.8, col, 0.6)
        E.blend(cv, (np.abs(cv.sv - off - r * 2.0) < 0.007) * (np.sin(cv.su * 2 * math.pi / 0.06) > -0.4) * 0.8, col, 0.6)
    return f


def lay_sprigs(n, col, seed, size=0.10, lo=0.25, amount=200):
    """Little herb sprigs woven into the cloth, tone on tone."""
    def f(cv):
        r = random.Random(seed)

        def draw(d):
            for _ in range(n):
                sv = r.uniform(lo, cv.H * 0.96)
                su = r.uniform(-0.94, 0.94) * cv.half_at(sv)
                x, y = cv.px(su, sv)
                a, q = r.uniform(-0.6, 0.6), size * r.uniform(0.7, 1.2) * cv.ppu
                c = P.rgb8(P.hexf(col)) + (amount,)
                ux, uy = math.sin(a), -math.cos(a)
                d.line((x, y, x + ux * q, y + uy * q), fill=c, width=max(1, int(0.008 * cv.ppu)))
                for k in (0.35, 0.6, 0.85):
                    for s in (-1, 1):
                        bx, by = x + ux * q * k - uy * s * q * 0.16, y + uy * q * k + ux * s * q * 0.16
                        d.ellipse((bx - q * .10, by - q * .10, bx + q * .10, by + q * .10), fill=c)
        cv.overlay(draw, relief=0.35)
    return f


def lay_front_lacing(half=0.075):
    """The corset's front: the dark chemise showing in the gap, silver eyelets beside it."""
    def f(cv):
        d = np.abs(cv.su)
        w = half * (0.72 + 0.5 * cv.V)
        m = np.clip((w - d) * cv.ppu + 0.5, 0, 1)
        E.blend(cv, m, INK, -0.3)
        cv.mul(1 - 0.35 * np.exp(-((d - w) / 0.014) ** 2) * (d < w))
        E.blend(cv, np.exp(-((d - w - 0.020) / 0.014) ** 2) * 0.85, LILAC_L, 0.6)

        def draw(dr):
            for z in (0.60, 0.71, 0.82, 0.93, 1.04):
                for s in (-1, 1):
                    x, y = cv.px(s * 0.118, (z - 0.40) / 0.76 * cv.H)
                    q = 0.019 * cv.ppu
                    dr.ellipse((x - q, y - q, x + q, y + q), fill=P.rgb8(P.hexf(SILVER)))
                    dr.ellipse((x - q * .45, y - q * .45, x + q * .45, y + q * .45), fill=(24, 24, 28))
        cv.overlay(draw, relief=0.6)
    return f


def lay_channels(fracs):
    """Bone channels of the corset: a ridge between two rows of stitches."""
    def f(cv):
        for fr in fracs:
            d = np.abs(cv.su - fr * cv.half)
            cv.mul(1 + 0.15 * np.exp(-(d / 0.016) ** 2) - 0.32 * np.exp(-((d - 0.034) / 0.008) ** 2))
            E.blend(cv, (np.abs(d - 0.026) < 0.004) * (np.sin(cv.sv * 2 * math.pi / 0.036) > 0) * 0.55, LILAC_L)
            cv.hgt = cv.hgt + 0.55 * np.exp(-(d / 0.017) ** 2) - 0.30 * np.exp(-((d - 0.034) / 0.008) ** 2)
    return f


def lay_glass(level, cork=0.9):
    """A stoppered vial: the liquid's dark meniscus, a pale rim of empty glass, one long highlight."""
    def f(cv):
        E.blend(cv, np.clip((cv.V - level) * 30, 0, 1) * 0.75, "#8FA09A")
        cv.mul(1 - 0.4 * np.exp(-((cv.V - level) / 0.03) ** 2))
        E.blend(cv, np.exp(-(((cv.U * 2) % 1 - 0.3) / 0.05) ** 2) * (cv.V > 0.12) * 0.7, "#E4ECE6")
        cv.mul(1 - 0.4 * np.clip(1 - cv.V / 0.2, 0, 1))
    return f


def lay_wicker(step=0.040):
    def f(cv):
        a = np.sin(cv.su * 2 * math.pi / step + math.pi * np.floor(cv.sv / 0.026))
        b = np.abs((cv.sv / 0.026) % 1 - 0.5) * 2
        cv.mul(1 + 0.28 * a - 0.35 * b ** 3)
        cv.hgt = cv.hgt + 0.4 * a - 0.4 * b ** 3
    return f


def lay_tips(cols, seed, dots=60):
    """Dried flower heads: small beads of bloom over the stalk."""
    def f(cv):
        r = random.Random(seed)

        def draw(d):
            for _ in range(dots):
                x, y = r.uniform(0, 1) * cv.w, (1 - r.uniform(0.18, 1.0)) * cv.h
                q = r.uniform(0.010, 0.020) * cv.ppu
                d.ellipse((x - q, y - q * 0.8, x + q, y + q * 0.8), fill=P.rgb8(P.hexf(r.choice(cols))))
        cv.overlay(draw, relief=0.6)
        cv.mul(0.75 + 0.35 * cv.V)
    return f


def styles():
    cap = U.lay_highlight_cap(0.90)
    N, ND, NL = sage()
    F, FD, FL = felt()
    st = {}
    lin = dict(weave=0.05, slub=0.05, mottle=0.08, relief=0.5, ridge=0.5)
    wool = dict(weave=0.075, weave_period=0.030, diag=True, slub=0.05, mottle=0.12, relief=0.5, ridge=0.7, col=N)
    tone = ("#6B7563", "#98A28C") if not dye else (M._shade(0.86), M._shade(1.22))
    fade = [U.lay_ash_dust(0.24, 11, 0.25, NL), U.lay_ash_dust(0.16, 13, 0.0, ND), E.lay_nap(15)]
    st["robe_body"] = dict(wool, layers=[U.lay_linen_folds(0.26, 0.11)] + fade + [U.lay_sewn_seams((-0.5, 0.5), 0.62, 1.2), U.lay_creases(8, 0.4, 23, 0.18), cap])
    st["robe_skirt"] = dict(wool, fold_amount=0.50, density=1.05, layers=[U.lay_linen_folds(0.36, 0.10)] + fade + [
        lay_sprigs(70, tone[1], 6, 0.12, 0.42, 150), lay_sprigs(30, tone[0], 7, 0.12, 0.42, 170),
        U.lay_gores(ND, (-0.72, -0.28, 0.28, 0.72), 0.15), U.lay_sewn_seams((-0.72, -0.28, 0.28, 0.72), 0.62, 1.22), U.lay_creases(13, 0.55, 25, 0.22),
        W.lay_road_dust(0.6, 0.30, 27, MUD), Q.lay_edge(INK, 0.050, 0.85, stitch=CREAM), lay_phase_row(0.200, 0.052, 0.215, CREAM, ND, LILAC_L),
        Q.lay_grime(MUD, 0.45, 0.14, 29), W.lay_edge_wear("#8A846E", 0.020, 0.6, 31, edges=False), U.lay_frayed(33, 0.03), cap])
    st["lining"] = dict(col=LILAC, weave=0.05, slub=0.05, mottle=0.10, fold_amount=0.3, edge_light=0.0, layers=[W.lay_road_dust(0.4, 0.35, 35, MUD)])
    st["stand"] = dict(lin, col=LINEN, density=0.8, layers=[U.lay_linen_folds(0.09, 0.14), Q.lay_edge(LILAC, 0.03, 0.8, bottom=False, top=True), cap])
    st["petticoat"] = dict(lin, col=LILAC, fold_amount=0.45, density=0.85, layers=[
        U.lay_linen_folds(0.16, 0.13), U.lay_ash_dust(0.3, 41, 0.4, LILAC_L), lay_sprigs(40, LILAC_L, 42, 0.07, 0.10, 150),
        Q.lay_edge(LINEN, 0.035, 0.85, stitch=None), Q.lay_grime(MUD, 0.6, 0.20, 43), U.lay_frayed(44, 0.04), cap])
    st["petti_in"] = dict(col=LILAC_D, weave=0.05, mottle=0.1, edge_light=0.0)
    st["underskirt"] = dict(lin, col=INK, fold_amount=0.45, density=0.90, layers=[
        U.lay_linen_folds(0.30, 0.13), E.lay_nap(51, 0.10), U.lay_ash_dust(0.24, 52, 0.3, INK_L), lay_sprigs(110, "#57606C", 53, 0.09, 0.30, 190), U.lay_creases(10, 0.5, 54, 0.18),
        W.lay_bars([(0.105, 0.014, LILAC), (0.135, 0.006, CREAM), (0.080, 0.006, CREAM)]), U.lay_patch(-0.95, 0.42, 0.24, 0.20, LILAC_D, 55, 8.0, CREAM),
        W.lay_road_dust(0.45, 0.35, 56, MUD), U.lay_frayed(57, 0.03), cap])
    st["apron"] = dict(lin, col=LINEN, fold_amount=0.30, density=1.1, layers=[
        U.lay_linen_folds(0.22, 0.12), U.lay_creases(9, 0.6, 61, 0.18), lay_phase_row(0.150, 0.046, 0.150, INK, LINEN_D, "#5C6B50"), Q.lay_edge(LILAC, 0.030, 0.8, stitch=INK),
        U.lay_ink(6, 0.75, 62, (0.018, 0.045)), Q.lay_grime("#5E6B45", 0.42, 0.45, 63), U.lay_patch(0.18, 0.66, 0.17, 0.19, SAGE, 64, -7.0, INK), W.lay_edge_wear("#7A7058", 0.02, 0.5, 65), cap])
    st["sleeve"] = dict(wool, fold_amount=0.34, density=0.85, layers=[U.lay_linen_folds(0.22, 0.11)] + fade + [U.lay_sewn_seams((0.0,), 0.62, 1.2), U.lay_creases(8, 0.6, 37, 0.20), cap])
    st["roll"] = dict(lin, col=LILAC, density=1.0, layers=[W.lay_wrap_folds(((0.25, 0.30), (0.60, 0.40)), LILAC_D), lay_sprigs(26, LILAC_L, 38, 0.07, 0.04, 170), U.lay_linen_folds(0.12, 0.12), cap])
    st["sleeve_in"] = dict(lin, col=LINEN, density=0.95, fold_amount=0.35, layers=[
        U.lay_linen_folds(0.10, 0.14), U.lay_creases(9, 0.6, 19, 0.18), Q.lay_edge(LILAC, 0.028, 0.85, stitch=None), Q.lay_grime("#5E6B45", 0.35, 0.16, 20),
        U.lay_buttons(SILVER, 3, 0.30, 0.06), cap])
    st["stockings"] = dict(lin, col="#4C4650", diag=True, density=0.5, layers=[U.lay_creases(4, 0.4, 17, 0.14)])
    # the shawl
    wg = dict(col=WING, weave=0.045, slub=0.04, mottle=0.07, density=1.35, fold_amount=0.20, relief=0.5, edge_light=0.0)
    e1, e2 = (0.885, 1.265, 0.293), (0.52, 0.40, 0.180)
    st["wing_fore"] = dict(wg, layers=[U.lay_linen_folds(0.20, 0.06), lay_moth("wing_fore", False, e1, 71), cap])
    st["wing_hind"] = dict(wg, layers=[U.lay_linen_folds(0.16, 0.06), lay_moth("wing_hind", True, e2, 72), cap])
    wi = dict(col="#7C7078", weave=0.05, slub=0.05, mottle=0.10, edge_light=0.0, fold_amount=0.2, layers=[U.lay_sewn_seams((-0.6, -0.2, 0.2, 0.6), 0.7, 1.15), Q.lay_edge(OCHRE_D, 0.05, 0.6, stitch=None)])
    st["wing_fore_in"], st["wing_hind_in"] = wi, wi
    fur = ("#7A6A68", "#A0908A", "#C2B3A6", "#D6C9B8", "#E2D8C6")
    st["ruff"] = dict(col="#8E7E7A", weave=0, slub=0, mottle=0.2, density=1.0, layers=[lay_fur(fur, 81, 0.12, 1100)])
    st["fur_tuft"] = dict(col="#C2B4A8", weave=0, slub=0, mottle=0.2, density=1.0, layers=[lay_fur(fur[1:], 82, 0.12, 1400, False, 0.25), lambda cv: cv.mul(0.72 + 0.4 * cv.V)])
    st["spine"] = dict(col="#6E5E62", weave=0, slub=0, mottle=0.2, density=1.3, layers=[lay_fur(fur, 83, 0.10, 1000, False, 0.4), lambda cv: cv.mul(1 - 0.30 * np.clip(np.sin(cv.sv * 2 * math.pi / 0.17), 0, 1) ** 2)])
    # metal, glass, leather, plants
    met = dict(kind="brass", col=SILVER, patina=0.22)
    st["silver"] = dict(met)
    st["blade"] = dict(met, density=1.3, patina=0.30)
    # polished moon silver: painted light and not metallic in the MR map, or the sky turns the phases blue-grey at 35 studs
    for kind in ("full", "half", "crescent"):
        st["moon_" + kind] = dict(col="#DADFE6", weave=0, slub=0, mottle=0.06, edge_light=0.0, density=1.3, layers=[lay_moon(kind)])
    st["hat_sweat"] = dict(col="#3B3340", weave=0.05, slub=0.05, mottle=0.12, density=0.5, edge_light=0.0)
    st["amber"] = dict(col=OCHRE, weave=0, slub=0, mottle=0.2, layers=[lambda cv: cv.mul(0.7 + 0.7 * cv.V)])
    st["cord"] = dict(col=OCHRE, weave=0, slub=0, mottle=0.1, layers=[U.lay_cord_twist(0.05, OCHRE)])
    st["string"] = dict(col="#C4BBA6", weave=0, slub=0, mottle=0.1)
    st["corset"] = dict(lin, col=LILAC, density=1.15, layers=[
        U.lay_ash_dust(0.25, 91, 0.0, LILAC_L), E.lay_nap(92, 0.08), lay_sprigs(60, LILAC_L, 93, 0.08, 0.02, 140), lay_channels((-0.86, -0.70, -0.53, -0.36, -0.20, 0.20, 0.36, 0.53, 0.70, 0.86)),
        Q.lay_edge(INK, 0.032, 0.9, bottom=False, top=True, stitch=CREAM), lay_front_lacing(), U.lay_creases(9, 0.6, 94, 0.14), cap])
    lea = dict(kind="leather", col=LEATHER)
    st["belt"] = dict(kind="leather", col=LEATHER_L, density=1.0, layers=[U.lay_scuffs(0.24, 33), Q.lay_stitches(CREAM, 0.030), U.lay_creases(12, 0.4, 34, 0.12)])
    st["strap"] = dict(lea, density=0.9, layers=[U.lay_scuffs(0.20, 35), Q.lay_stitches(LINEN_D, 0.012)])
    st["pocket"] = dict(kind="leather", col="#6E4E36", density=0.8, layers=[U.lay_scuffs(0.26, 37)])
    st["flap"] = dict(kind="leather", col=LEATHER_L, density=1.0, layers=[U.lay_scuffs(0.26, 38), Q.lay_stitches(CREAM, 0.024)])
    st["book"] = dict(kind="leather", col="#5A3F4E", density=0.9, layers=[U.lay_scuffs(0.25, 39), Q.lay_stitches(LILAC_L, 0.05)])
    for nm, c, lv in (("vial_g", "#54784A", 0.62), ("vial_a", "#B06E28", 0.50), ("vial_l", "#75608E", 0.70)):
        st[nm] = dict(col=c, weave=0, slub=0, mottle=0.15, density=1.1, layers=[lay_glass(lv)])
    st["cork"] = dict(col="#A98A5E", weave=0, slub=0, mottle=0.3)
    st["wood"] = dict(col="#7A5638", weave=0, slub=0.10, mottle=0.2, layers=[U.lay_cord_twist(0.09, "#6A4A30")])
    st["wicker"] = dict(col="#A88A58", weave=0, slub=0, mottle=0.15, density=1.2, layers=[lay_wicker()])
    st["twig"] = dict(col="#8C6E44", weave=0, slub=0, mottle=0.2)
    st["firefly"] = dict(col="#B8A25A", weave=0, slub=0, mottle=0.2, layers=[lambda cv: E.blend(cv, (cv.V > 0.45) * 0.9, "#2A2420")])
    st["stems"] = dict(col="#7F865A", weave=0, slub=0, mottle=0.2, layers=[
        lambda cv: cv.mul(1 + 0.30 * np.sin(cv.U * 2 * math.pi * 13)), lambda cv: E.blend(cv, (np.abs(cv.V - 0.40) < 0.10) * 0.95, OCHRE)])
    st["lavender"] = dict(col="#6E7A50", weave=0, slub=0, mottle=0.2, density=1.1, layers=[lay_tips(("#8C76A6", "#A48FBC", "#6B5686", "#B8A6CC"), 95, 90)])
    st["leafy"] = dict(col="#76875C", weave=0, slub=0, mottle=0.2, density=1.1, layers=[lay_tips(("#8FA07A", "#64754E", "#A9B48C"), 96, 50)])
    st["boot"] = dict(lea, layers=[U.lay_scuffs(0.24, 65, "#80664E"), W.lay_road_dust(0.40, 0.45, 81, MUD)])
    st["boot_shaft"] = dict(lea, layers=[U.lay_scuffs(0.22, 67, "#80664E"), U.lay_creases(9, 0.6, 68, 0.2), U.lay_lacing(0.06, 0.50, 0.10, LINEN_D, n=5, eyelet=SILVER, cord=0.013)])
    st["boot_cuff"] = dict(kind="leather", col=LEATHER_L, layers=[U.lay_scuffs(0.18, 70), Q.lay_stitches(LINEN_D, 0.03)])
    # the hat
    fb = dict(col=F, weave=0.0, slub=0.0, mottle=0.08, fold_amount=0, relief=0.4, edge_light=0.0)
    hem = [E.lay_whip(LILAC, CREAM, 0.055, 0.095, 55)]
    st["crown"] = dict(fb, density=1.30, layers=[E.lay_felt("crown", FD, FL, 71), lay_soft_folds(), M.lay_seam(), cap])
    st["brim_back"] = dict(fb, density=1.20, layers=[E.lay_felt("brim_back", FD, FL, 73), M.lay_brim(True, 74), M.lay_tear(0.55, 0.24)] + hem + [cap])
    st["brim_front"] = dict(fb, density=1.05, layers=[E.lay_felt("brim_front", FD, FL, 75), M.lay_brim(False, 76), lambda cv: E.blend(cv, np.clip(1 - cv.V / 0.55, 0, 1) * 0.30, FL), M.lay_tear(-0.70, 0.28, 4)] + hem + [cap])
    st["brim_under"] = dict(col="#76688A" if False else "#7B6E84", weave=0.05, slub=0.05, mottle=0.12, density=0.5, edge_light=0.0, layers=[
        U.lay_sewn_seams(tuple(-0.92 + 0.23 * k for k in range(9)), 0.62, 1.15), Q.lay_grime("#3E3646", 0.55, 0.3, 77, 0.8), E.lay_whip(LILAC, CREAM, 0.05, 0.095, 57)])
    silk = dict(lin, col=LILAC)
    st["hat_band"] = dict(silk, density=1.2, layers=[W.lay_wrap_folds(((0.3, 0.35), (0.7, 0.35)), LILAC_D), U.lay_linen_folds(0.20, 0.10), U.lay_creases(14, 0.8, 58, 0.22), lay_sprigs(40, LILAC_L, 59, 0.08, 0.02, 170), cap])
    st["hat_knot"] = dict(silk, density=1.0, layers=[U.lay_linen_folds(0.07, 0.22)])
    st["hat_tail"] = dict(silk, density=1.1, layers=[U.lay_linen_folds(0.09, 0.14), W.lay_bars([(0.08, 0.03, INK), (0.13, 0.012, CREAM)]), lay_sprigs(16, LILAC_L, 60, 0.08, 0.12, 170), cap])
    for v in st.values():
        v.setdefault("layers", [])
    return st


# ---------------------------------------------------------------------------------------------------------------
# outfit

ALL = ("rest", "walk", "run", "run2")


LIFT = 0.050  # room behind the underskirt
ROOM = {"au": 0.020, "ru": 0.044, "ra": 0.034}  # the gaps kept: apron over underskirt, robe over underskirt, robe over apron

_build_piece = G.build_piece


def build_piece(p, size, slot_index):
    """The underskirt's quads split along the same diagonal as the petticoat's behind it (the kit splits only pieces with
    a lining), so the two sheets stay parallel however a stride twists them."""
    v, f, uv, sl = _build_piece(p, size, slot_index)
    if p.name != "underskirt":
        return v, f, uv, sl
    f2, uv2, sl2 = [], [], []
    for q, w, s in zip(f, uv, sl):
        k = q.index(min(q))
        for t in ((k, (k + 1) % 4, (k + 2) % 4), (k, (k + 2) % 4, (k + 3) % 4)):
            f2.append(tuple(q[i] for i in t))
            uv2.append([w[i] for i in t])
            sl2.append(s)
    return v, f2, uv2, sl2


G.build_piece = build_piece

SPAN = 3.2  # and how much further where the cloth spans the legs
FLOUNCE = 0.030  # how far the petticoat lies behind the underskirt


def line(al, frames):
    """v4: the petticoat hangs from the back of the settled underskirt: its rows are the underskirt's own points a little
    further in, so posed they turn with it and cannot come through; only its hem is a row of its own."""
    u, p = al["underskirt"], al["petticoat"]
    C = len(u.rows[0])

    def deep(q, w):
        """In a leg in some pose, with room to spare: on the woman the legs stand elsewhere than on body B."""
        return max(K.depth_inside(b, K.deform(q + e, w, mats)) for e in (radial(q) * -0.02, X * 0.065, X * -0.065) for bvhs, mats in frames for b in bvhs.values())
    n = 0
    for row in u.rows[:-2]:
        for i, q in enumerate(row):
            ways = sorted(((a, b) for a in range(5) for b in range(5)), key=sum)  # out, and to the middle between the legs
            cs = [q + radial(q) * (0.01 * a) - X * math.copysign(0.01 * b, q.x) for a, b in ways]
            row[i] = next((c for c in cs if deep(c, wof(u, c)) <= 0.004), cs[10])
            n += row[i] is not cs[0]

    def inward(q):
        """Straight back (or forward) where the cloth spans from one leg to the other: in a stride it stands there almost
        edge on, and the least step sideways would take the inner sheet through the outer one."""
        d = radial(q)
        band = lerp(BAND[1], BAND[0], ss(0.10, -0.35, d.y))
        k = ss(band, band + 0.25, abs(q.x))
        return Vector((-d.x * k, -d.y, 0)).normalized() * lerp(FLOUNCE * SPAN, FLOUNCE, k)
    rows = [[q + inward(q) for q in row] for row in u.rows[:len(p.rows) - 1]]
    hem = []
    for i in range(C):
        q, up = u.rows[0][i], u.rows[1][i]
        d = (q - up) * (1 / max(0.05, up.z - q.z))
        t = math.degrees(math.atan2(q.y, q.x))
        front = near(norm(t), -90, 60)
        z = min(petti_hem(norm(t)), q.z - 0.06)
        w = rows[0][i] + d * (rows[0][i].z - z)
        hem.append(w - inward(w).normalized() * (0.012 * (1 - front) + 0.012 * math.sin(i * 2.6 + 0.8 * math.sin(i)) * (1 - 0.6 * front)) * ss(0.15, 0.5, abs(w.x)) + radial(w) * (0.025 * front ** 0.5 * ss(0.08, 0.2, abs(w.x))))
    for j, row in enumerate(rows):  # a thigh lifts the front: there the lining lies closer to the underskirt
        for i, q in enumerate(row):
            o = u.rows[j][i]
            for k in (0.8, 0.6):
                if deep(row[i], wof(u, o)) <= 0.004:
                    break
                row[i], n = o.lerp(q, k), n + 1
    print("  underskirt and petticoat: steps back from the legs", n)
    p.rows = [hem] + rows
    at, wt = [q.copy() for row in p.rows for q in row], [wof(u, q) for q in [*u.rows[0], *(q for row in u.rows[:len(rows)] for q in row)]]
    p.weights = lambda q: wt[min(range(len(at)), key=lambda k: (at[k] - q).length_squared)]
    p.measure()


def settle(body, al, rounds=30, cap=0.15):
    """The skirts laid in each other in every pose: posed as the armature poses them, sampled over every quad, a layer that
    comes nearer than its gap to the one under it is moved apart (the upper out, the lower in)."""
    frames = [m for _, m in K.pose_frames(body, [], ALL)]
    pairs = [("apron", "underskirt", ROOM["au"]), ("robe_skirt", "underskirt", ROOM["ru"]), ("robe_skirt", "apron", ROOM["ra"])]
    G_ = {}
    for n in {n for a, b, _ in pairs for n in (a, b)}:
        p = al[n]
        R, C = len(p.rows), len(p.rows[0])
        v = np.array([tuple(q) for r in p.rows for q in r])
        out = np.array([tuple(radial(q)) for r in p.rows for q in r])
        quads = [(j * C + i, j * C + (i + 1) % C, (j + 1) * C + (i + 1) % C, (j + 1) * C + i) for j in range(R - 1) for i in range(C if p.closed else C - 1)]
        mats = []
        for m in frames:
            ms = []
            for q in v:
                w = wof(p, Vector(q))
                t = sum(w.values())
                ms.append(sum(np.array(m[b]) * (x / t) for b, x in w.items()))
            mats.append(np.array(ms)[:, :3, :])
        c = sum((Vector(q) for q in v), Vector()) / len(v)  # which way the quads wind
        sg = 0.0
        for q in quads:
            a, b, d = (Vector(v[q[k]]) for k in (0, 1, 3))
            sg += (b - a).cross(d - a).dot(Vector((a.x - c.x, a.y - c.y, 0)))
        sm = [[(q[0], 1.0)] for q in quads] + [[(q[0], .5), (q[1], .5)] for q in quads] + [[(q[0], .5), (q[3], .5)] for q in quads] + [[(k, .25) for k in q] for q in quads]
        sm += [[(q[0], .5), (q[2], .5)] for q in quads] + [[(q[3], 1.0)] for q in quads[-C:]]
        G_[n] = {"v": v, "v0": v.copy(), "out": out, "quads": quads, "mats": mats, "sign": 1.0 if sg > 0 else -1.0, "samples": sm}

    def posed(g, k):
        return np.einsum("nij,nj->ni", g["mats"][k], np.hstack([g["v"], np.ones((len(g["v"]), 1))]))
    for it in range(rounds):
        push_, bad, worst = {n: np.zeros(len(g["v"])) for n, g in G_.items()}, 0, 0.0
        pull = {n: np.zeros(len(g["v"])) for n, g in G_.items()}
        for k in range(len(ALL)):
            pv = {n: posed(g, k) for n, g in G_.items()}
            tr = {n: K.BVHTree.FromPolygons([Vector(q) for q in pv[n]], g["quads"]) for n, g in G_.items()}
            for a, b, gap in pairs:
                for up, lo in ((a, b), (b, a)):  # points of `up` against the surface of `lo`
                    g, h = G_[up], G_[lo]
                    for s_ in g["samples"]:
                        q = Vector(sum(pv[up][i] * w for i, w in s_))
                        loc, nor, fi, far = tr[lo].find_nearest(q, 0.30)
                        if loc is None:
                            continue
                        d = q - loc
                        nor = nor * h["sign"]
                        x = d.dot(nor)
                        if (d - nor * x).length > 0.5 * d.length + 0.004:  # past the other's edge
                            continue
                        lack = gap - x if up == a else gap + x
                        if lack <= 0.002:
                            continue
                        bad, worst = bad + 1, max(worst, lack)
                        lack = min(lack, 0.05)
                        for i, w in s_:
                            T = push_ if up == a else pull
                            T[up][i] = max(T[up][i], lack)
                        for i in h["quads"][fi]:
                            T = pull if up == a else push_
                            T[lo][i] = max(T[lo][i], lack)
        if it in (0, rounds - 1):
            print(f"  settle {it}: short of the gap {bad}, at most {worst:.3f}")
        if not bad:
            break
        for n, g in G_.items():
            g["v"] = g["v"] + g["out"] * (0.45 * push_[n] * (g["v"][:, 2] < 0.22) - 0.30 * pull[n] * (g["v"][:, 2] < -0.25))[:, None]
            g["v"] = g["v0"] + g["out"] * np.clip(((g["v"] - g["v0"]) * g["out"]).sum(1), -cap, cap)[:, None]
    for n, g in G_.items():
        p = al[n]
        C = len(p.rows[0])
        p.rows = [[Vector(g["v"][j * C + i]) for i in range(C)] for j in range(len(p.rows))]
        p.measure()


HINGES = {}  # bone -> (the R15 part it hangs on, its hinge); body B's space
SWAY = {"walk": 14.0, "run": 24.0, "run2": 24.0}  # degrees the moons trail back


def add_bones(body):
    """The bone of the one swinging piece: the moons under the crown's tip."""
    HINGES["MoonChain"] = ("Head", hat_w(Vector(spine()[1])))
    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = body.arm
    body.arm.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    inv = body.arm.matrix_world.inverted()
    for name, (part, at) in HINGES.items():
        eb = body.arm.data.edit_bones.new(name)
        eb.head, eb.tail = inv @ at, inv @ (at + Z * 0.3)
        eb.parent = body.arm.data.edit_bones[part]
    bpy.ops.object.mode_set(mode="OBJECT")


def set_pose(body, name):
    """The kit's poses with the moons trailing as the game's `swing` lets them; the cloth follows the body's bones only."""
    M.set_pose(body, name)
    b = body.arm.data.bones["MoonChain"]
    ax = (b.matrix_local.to_3x3().inverted() @ X).normalized()
    body.arm.pose.bones["MoonChain"].matrix_basis = Matrix.Rotation(math.radians(SWAY.get(name, 0.0)), 4, ax)
    bpy.context.view_layer.update()


def outfit(body):
    K.CFG["glow"], K.CFG["neon"] = [], []
    base = dress()
    al = {p.name: p for p in base}

    def push(name, parts, d, lift=0.0, **kw):
        p = al[name]
        if lift:
            p.rows = [[q - radial(q) * lift for q in row] for row in p.rows]
        n = K.push_out_body(p.rows, K.pose_frames(body, parts, ALL), p.weights, d, **kw)
        if lift:
            p.rows = [[q + radial(q) * lift for q in row] for row in p.rows]
        p.measure()
        print(f"  {name}: points moved {n}")
    for sd, sx in (("Left", 1.0), ("Right", -1.0)):
        push("sleeve_" + sd, ("UpperTorso", sd + "UpperArm"), Vector((sx, 0, 0)))
        push("sleeve_in_" + sd, (sd + "UpperArm", sd + "LowerArm", sd + "Hand"), lambda q, sx=sx: Vector((q.x - sx * 0.96, q.y + 0.01, 0)).normalized(), reach=0.08, tol=0.01)
        push("trousers_" + sd, ("LowerTorso", sd + "UpperLeg", sd + "LowerLeg"), lambda q, sx=sx: Vector((q.x - sx * 0.34, q.y, 0)).normalized(), reach=0.12, tol=0.01)
    push("robe_body", ("UpperTorso", "LeftUpperArm", "RightUpperArm"), lambda q: Vector((-math.copysign(1, q.x), 0, 0)), reach=0.24, tol=0.0)
    for sx, sd in ((1, "Left"), (-1, "Right")):
        clear(body, [al["robe_body"]], (sd + "UpperArm",), Vector((-sx, 0, 0)), margin=0.008, reach=0.14, pick=lambda q, sx=sx: q.x * sx > 0.3)
    legs = ("LowerTorso", "LeftUpperLeg", "RightUpperLeg", "LeftLowerLeg", "RightLowerLeg")
    push("underskirt", legs, radial, LIFT, reach=0.2, tol=0.006)  # with room for the petticoat behind it
    push("apron", legs, radial, 0.018, reach=0.2, tol=0.004)
    push("robe_skirt", legs, radial, 0.034, reach=0.2, tol=0.004)
    settle(body, al)
    line(al, K.pose_frames(body, legs, ALL))
    hb = K.head_bvh(body)
    pcs = base + shawl(hb, body) + corset(body) + belt() + tools(al["robe_skirt"], body) + boots() + hat()
    for p in pcs:
        for sd in ("_Left", "_Right"):
            if p.name.endswith(sd) and not p.share:
                p.share = p.name[:-len(sd)]
        p.measure()
        if p.double and callable(p.weights) and p.kind == "grid" and p.name.startswith(("wing_", "robe_skirt", "petticoat")):
            p.weights = Q.shell_weights(p)
    return pcs


TITLES = {"v4": "Wiedzma Ksiezyca v4 - kapelusz z fazami ksiezyca, szal z cmy, szalwiowa suknia robocza (sylwetka kobieca k3)"}
LAYER_NAMES = {
    "L1_Spodnia": "lniane rekawy z mankietem na guziki, ponczochy",
    "L2_Suknia": "szalwiowa suknia rozcieta z przodu i podpieta na prawym biodrze, podwiniete rekawy, fartuch, atramentowa spodnica, liliowa halka",
    "L3_Szal": "szal z cmy: przednie i tylne skrzydla z oczami, futrzany kolnierz i grzbiet, zapinka-ksiezyc",
    "L5_Pas": "sznurowany gorset, szeroki pas z kieszeniami, fiolki, sierp, nozyczki, klatka na swietliki, ziola, zeszyt",
    "L6_Buty": "sznurowane buty z cholewa",
    "L7_Kapelusz": "kapelusz z chusta, ziolami i fazami ksiezyca (sztywna ozdoba glowy, wagi Head)"}

SHOTS = dict(M.SHOTS)
SHOTS.update({"zwing": ("rest", 180, 1.0, 3.6, 0.35), "zwingr": ("run", 170, 1.0, 3.8, 0.35), "zhat": ("rest", 165, 3.2, 4.2, 0.35), "zhatf": ("rest", -25, 3.2, 4.2, 0.10),
              "zbelt": ("rest", 35, 0.1, 2.4, 0.2), "zbeltr": ("rest", -45, 0.1, 2.4, 0.2), "zbeltb": ("rest", 180, 0.0, 2.6, 0.2), "zbbl": ("rest", 140, 0.0, 2.6, 0.2),
              "zbbr": ("rest", 215, 0.0, 2.6, 0.2), "zchest": ("rest", -12, 1.2, 2.7, 0.12)})


def quick_shots(body, path, names):
    cam = K.setup_scene((440, 560), 14)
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
    sheet = Image.new("RGB", (440 * n, 560 * math.ceil(len(ims) / n)))
    for i, im in enumerate(ims):
        sheet.paste(im, (440 * (i % n), 560 * (i // n)))
    sheet.save(path)


def paint(pcs, density, mask=True):
    global dye
    E.reset(pcs)
    albedo, height = K.paint_atlas(pcs, styles(), density)
    if not mask:
        return albedo, height, None
    res = []
    for c in ("#4A4A4A", "#747474"):
        dye = M.dye = c
        res.append(K.paint_atlas(pcs, styles(), density)[0].mean(axis=2))
    dye = M.dye = None
    return albedo, height, np.clip((res[1] / np.maximum(res[0], 0.02) - 1.0) / (0x74 / 0x4A - 1.0), 0, 1)


SEWN = [("robe_body", "robe_skirt"), ("robe_body", "sleeve_"), ("robe_body", "stand"), ("sleeve_", "roll_"), ("sleeve_", "sleeve_"), ("corset", "robe_"), ("belt", "robe_"),
        ("belt", "corset"), ("belt", "apron"), ("belt", "underskirt"), ("corset", "apron"), ("corset", "underskirt"), ("robe_body", "apron"), ("robe_body", "underskirt"),
        ("wing_", "wing_"), ("wing_", "ruff"), ("wing_", "spine"), ("ruff", "spine"), ("ruff", "stand"), ("ruff", "robe_body"), ("brim_", "crown"), ("hat_tail", "crown"),
        ("hat_tail", "brim_"), ("brim_", "brim_"), ("boot_", "boot_"), ("trousers_", "boot_"), ("pocket", "belt"), ("book", "belt"), ("cage", "cage"), ("pocket", "pocket"),
        ("wing_", "robe_body"), ("wing_", "sleeve_")]
BIG = ("robe_", "sleeve_", "roll_", "stand", "apron", "underskirt", "petticoat", "trousers_", "corset", "belt", "wing_", "ruff", "spine", "brim_", "crown", "hat_tail", "boot_shaft",
       "boot_cuff", "book", "pocket_0", "pocket_1", "cage_floor", "cage_lid", "sickle_blade", "herb_0_0", "herb_0_3", "phase_")


def check_layers(body, objs):
    out = {}
    for pose in ALL:
        K.set_pose(body, pose)
        dg = bpy.context.evaluated_depsgraph_get()
        trees = {}
        for ob in objs:
            ev = ob.evaluated_get(dg)
            me = ev.to_mesh()
            vs = [ev.matrix_world @ v.co for v in me.vertices]
            polys = [tuple(p.vertices) for p in me.polygons]
            for name, a, b in (r.split(",") for r in ob["piece_ranges"].split(";")):
                if name.startswith(BIG):
                    trees[name] = K.BVHTree.FromPolygons(vs, [f for f in polys if int(a) <= f[0] < int(b)])
            ev.to_mesh_clear()
        names = sorted(trees)
        for i, a in enumerate(names):
            for b in names[i + 1:]:
                if not any((a.startswith(p) and b.startswith(q)) or (a.startswith(q) and b.startswith(p)) for p, q in SEWN):
                    n = len(trees[a].overlap(trees[b]))
                    if n:
                        out[f"{pose}:{a}x{b}"] = n
    K.set_pose(body, "rest")
    print("  LAYERS", sum(out.values()), dict(sorted(out.items(), key=lambda kv: -kv[1])[:40]))
    return out


def build(variant, templates, out, a):
    global VARIANT
    VARIANT = variant
    G.ROW_UNIFORM = True
    lclib.clear()
    os.makedirs(out, exist_ok=True)
    body = cialo_b.build(templates)
    K.set_pose = set_pose
    add_bones(body)
    pcs = outfit(body)
    K.CFG.update({"bg": SAGE_D, "shadow_prefixes": ("chain_", "clasp", "cord_", "buckle", "pocket", "vial", "sickle", "scissor", "cage_", "herb", "book", "hat_herb", "hat_pin", "hat_knot"),
                  "shadow_rims": (), "receivers": ("L2_Suknia", "L3_Szal", "L5_Pas", "L7_Kapelusz"), "title_roblox": f"Wiedzma Ksiezyca {variant} - tylko mapy Roblox (kolor, normal, MR)"})
    sty = styles()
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
    atlas_img = K.to_image("wk_albedo", albedo)
    ao_img = bpy.data.images.new("wk_ao", ATLAS, ATLAS, alpha=False, float_buffer=False)
    ao_img.colorspace_settings.name = "Non-Color"
    layers = {}
    for p in pcs:
        layers.setdefault(p.layer, []).append(p)
    nrm_img = bpy.data.images.load(save(K.normal_map(height), "normal.png"))
    nrm_img.colorspace_settings.name = "Non-Color"
    em_img = bpy.data.images.new("wk_em", 8, 8, alpha=False)
    mr_img = bpy.data.images.new("wk_mr", K.PROP_SIZE, K.PROP_SIZE, alpha=False)
    mats = K.make_layer_materials(sorted(layers), atlas_img, mr_img, em_img, ao_img, nrm_img)
    objs, tris = [], {}
    for lname in sorted(layers):
        mats[lname].name = "WiedzmaKsiezyca_" + lname
        ob, t = G.make_object(lname, layers[lname], ATLAS, K.SLOTS, [mats[lname]], body.arm)
        objs.append(ob)
        tris[lname] = t
    total = sum(tris.values())
    print(f"[{variant}] triangles {tris}  total {total}")
    ix, fam = {s: k for k, s in enumerate(K.SLOTS)}, {}
    for p in pcs:
        k = p.layer[:2] + " " + p.name.rstrip("0123456789-").rstrip("_")
        fam[k] = fam.get(k, 0) + sum(len(f) - 2 for f in G.build_piece(p, ATLAS, ix)[1])
    print("   biggest", sorted(((n, k) for k, n in fam.items()), reverse=True)[:44])
    mr, _ = K.property_maps(pcs, objs)
    mr2 = bpy.data.images.load(save(mr, "mr.png"))
    mr2.colorspace_settings.name = "Non-Color"
    clip_b = {} if quick else K.check_clipping(body, objs, ALL)
    K.bake_ao(objs, ao_img, 4 if quick else 32)
    ao = K.read_image(ao_img)[..., 0]
    aoa = np.where(ao < 0.999, ao, 1.0)
    shade = 0.45 + 0.55 * np.clip(aoa, 0, 1) ** 0.9
    sb = np.clip(K.blur(aoa, 2.0), 0, 1)
    for p in pcs:  # cloth, felt and fur: a soft AO (a full one reads as dirt)
        for rect, slot in ((p.rect, p.slot), (p.rect_in, (p.double or {}).get("slot"))):
            if rect is not None and slot in ("linen", "silk", "felt", "fur"):
                x, y, w, h = [int(v) for v in rect]
                sl = (slice(max(0, y - 4), y + h + 4), slice(max(0, x - 4), x + w + 4))
                shade[sl] = 0.64 + 0.36 * sb[sl] ** 0.8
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
        bpy.ops.export_scene.gltf(filepath=os.path.join(out, f"{variant}_wiedzma_ksiezyca.glb"), export_format="GLB", use_selection=True, export_animations=False)
    WK.to_woman(body, objs)
    clip = {} if quick else K.check_clipping(body, objs, ALL)
    cuts = check_layers(body, objs) if a.layers or not quick else {}
    if a.no_render:
        return
    WK.face(body)
    hair = WK.hair(a.hair)
    if quick:
        quick_shots(body, os.path.join(out, f"{variant}_shots.png"), a.shots.split(","))
        return
    rects = {r_ for p in pcs for r_ in (p.rect, p.rect_in if p.double else None) if r_ is not None}
    result = {"tris": tris, "total": total, "density": density, "clip_b": clip_b, "clip": clip, "cuts": cuts, "widths": K.silhouette_widths(objs),
              "use": round(sum(r_[2] * r_[3] for r_ in rects) / float(ATLAS * ATLAS), 3)}

    def measure():
        with open(os.path.join(out, f"{variant}_pomiary.json"), "w", encoding="utf-8") as fh:
            json.dump(measurements(variant, result), fh, ensure_ascii=False, indent=2)
    measure()
    shoot = K.shoot

    def tall(cam, view, tmp, centre=None):  # the hat needs a taller frame
        cam.data.ortho_scale = 7.2
        return shoot(cam, view, tmp, Vector((0.12, 0, 1.03)))
    K.shoot = tall
    K.sheet_render(body, out, f"{variant}_widoki.png", TITLES[variant])
    ims = []
    for yaw, tgt, dist in ((-24.0, Vector((0, -0.1, 1.45)), 8.6), (160.0, Vector((0.05, 0.2, 1.35)), 8.6), (168.0, Vector((0.25, 0.1, 3.05)), 6.2)):
        K.closeup_render(out, "_c.png", yaw, tgt, dist)
        ims.append(Image.open(os.path.join(out, "_c.png")).convert("RGB"))
        os.remove(os.path.join(out, "_c.png"))
    sheet = Image.new("RGB", (2700, 1000))
    for i, im in enumerate(ims):
        sheet.paste(im, (900 * i, 0))
    sheet.save(os.path.join(out, f"{variant}_zblizenie.png"))
    K.player_render(body, out, f"{variant}_kamera_gracza.png", 165.0, "kamera gracza: zza plecow, 35 st., 35 studow, chod")
    if a.brief:
        return
    K.player_render(body, out, f"{variant}_kamera_przod.png", -30.0, "kamera gracza: z przodu, 35 st., 35 studow, chod")
    Q.strip_lights()
    Q.sliders_render(body, objs, out, f"{variant}_suwaki.png")
    Q.strip_lights()
    result["bron"] = WK.weapon_check(K, Q, body, objs, out, f"{variant}_bron.png")
    Q.strip_lights()
    result["kostur"] = WK.staff_check(K, Q, body, objs, out, f"{variant}_kostur.png")
    Q.strip_lights()
    K.roblox_render(body, out, mats, f"{variant}_roblox_mapy.png")
    Q.strip_lights()
    for ob in hair:
        bpy.data.objects.remove(ob, do_unlink=True)
    result["wlosy"] = WK.hair_check(K, objs, out, f"{variant}_wlosy.png")
    measure()


def measurements(variant, r):
    def by(c):
        return {pose: sum(v for k, v in c.items() if k[0] == pose) for pose in ALL}

    def items(c):
        return {f"{k[0]}:{k[1]}>{k[2]}": v for k, v in sorted(c.items(), key=lambda q: -q[1])}
    return {
        "rzecz": "postac.wiedzma_ksiezyca", "wersja": variant, "cialo": "postac.cialo_b v3; ocena i rendery: cialo_k k3",
        "trojkaty_warstwy": r["tris"], "trojkaty_razem": r["total"], "limity": {"stroj": 11700, "warstwa": 4000},
        "w_limicie": r["total"] <= 11700 and max(r["tris"].values()) <= 4000, "warstwy": LAYER_NAMES,
        "materialy": {"welna szalwiowa (barwiona)": SAGE, "filc kapelusza (barwiony)": FELT, "atrament": INK, "wyblakly liliowy": LILAC, "len": LINEN, "tkanina cmy": [WING, WING_L, WING_D],
                      "skora": [LEATHER, LEATHER_L], "srebro": SILVER, "ochra": OCHRE},
        "akcesoria": ["3 srebrne ksiezyce na sznurkach (kolysza sie)", "chusta z wezlem na kapeluszu", "ziola i szpilka-ksiezyc na kapeluszu", "zapinka-ksiezyc", "futrzany kolnierz cmy", "2 kieszenie",
                      "3 fiolki", "sierp", "nozyczki", "klatka na swietliki", "2 peki ziol", "zeszyt z ksiezycem", "sznur podpinajacy suknie"],
        "neon": "brak", "pointlight": "brak", "kosci_dodatkowe": {n: [p, [round(c, 3) for c in at]] for n, (p, at) in HINGES.items()},
        "tekstury": {"atlas": 1024, "normal": 1024, "mr": 512, "maska": 1024, "wykorzystanie_atlasu": r["use"]}, "gestosc_px_na_stud": round(r["density"], 1), "szerokosci_studs": r["widths"],
        "przebicia": {"metoda": "wierzcholki stroju w ciele glebiej niz 0.012; spoczynek, chod, bieg i drugi krok biegu", "kobieta_k3": by(r["clip"]), "cialo_b": by(r["clip_b"]),
                      "elementy_k3": items(r["clip"]), "elementy_b": items(r["clip_b"])},
        "warstwa_w_warstwie_k3": {"metoda": "pary przecinajacych sie trojkatow roznych czesci (bez zszytych i przypietych)",
                                  **{pose: sum(v for k, v in r["cuts"].items() if k.startswith(pose + ":")) for pose in ALL}, "pary": r["cuts"]},
        "bron_na_plecach_y": r.get("bron", "-"), "kostur_w_dloni": r.get("kostur", "-"), "wlosy_przeciecia": r.get("wlosy", "-")}


def main():
    import argparse

    ap = argparse.ArgumentParser()
    ap.add_argument("--templates", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--variant", default=VARIANT)
    ap.add_argument("--hair", default="hair_k_bob")
    ap.add_argument("--shots", default="", help="names from SHOTS: quick views, no checks")
    ap.add_argument("--layers", action="store_true", help="with --shots: also the layer check")
    ap.add_argument("--brief", action="store_true", help="the sheet, the close-ups and the player's camera only")
    ap.add_argument("--no-render", action="store_true")
    a = ap.parse_args()
    build(a.variant, a.templates.rstrip("/") + "/", a.out, a)


if __name__ == "__main__":
    main()
