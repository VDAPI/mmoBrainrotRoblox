"""Outfit "Adept" (postac.baza_mag): the Mage's free default outfit, on body B v3 (tools/postac/cialo_b.py).

Brief (docs/zespol/postac/BRIEFY-R10.md): a craftsman of magic, not a hero. The signature: a wine robe with a wide
standing collar and a long blue sash whose end, embroidered with runes, hangs down the back to the calves. Head bare.

Layers (one 1024 atlas; each a future layered accessory):
  L1_Spodnia   graphite tunic (body, front skirt), trousers, tight sleeves with linen cuffs stained with ink
  L2_Szata     the wine robe: V front with lapels, a skirt split in front (hem above the ankle), shoulder wings, bell
               sleeves from the elbow with a violet lining and a turned violet cuff
  L3_Kolnierz  the wide standing collar (violet inside): one funnel set into the robe, its back close to the neck
               (under long hair), rising in an arc to two wings with rounded corners; v1b round and taller
  L4_Szarfa    the blue sash: v1a/v4 over the left shoulder, across the chest to the right hip, down the back and from
               the belt to the calves; v1b wrapped round the waist, knotted behind, two ends
  L5_Pas       the belt, the book on a chain with a bookmark, two vials, the chalk in its loop, the adept's pin
  L6_Buty      laced boots

Versions: v1a, v1b (two directions), v4 (default; v1a refined, see WPISY.md in the delivery folder; v2 as it was is
commit f45cab7e2, v3 ab5f43248).

CLI: /tmp/bpyenv/bin/python -I tools/postac/stroje/baza_mag.py --templates DIR --out DIR
     [--variant v1a|v1b|v4|both] [--no-render] [--fast]
The generic painter layers, the geometry kit and the renders are the Uczeń Akademii ones, imported (not copied).
"""

import json
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import uczen_akademii as U  # noqa: E402,I001  (sets the paths of the other tools)
import bpy  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

import numpy as np  # noqa: E402

from PIL import Image  # noqa: E402

import cialo_b  # noqa: E402
import lclib  # noqa: E402

G, P, K = U.G, U.P, U.K
Piece, X, Y, Z, ss, interp, lerp = G.Piece, G.X, G.Y, G.Z, G.ss, G.interp, G.lerp
ATLAS = K.ATLAS
VARIANT = "v5"

WINE, WINE_D, WINE_L = "#562226", "#3A1417", "#5F272B"
WINE_FLOOR = WINE_D  # no fold, AO or shadow in the wine cloth goes under it (v2's hollows read as soot)
GRAPH, GRAPH_D, GRAPH_L = "#3A3D47", "#282A32", "#5C5F69"
BLUE, BLUE_D, BLUE_L = "#7189A7", "#495E78", "#9AB3CB"
VIOLET, VIOLET_D = "#544882", "#3A325E"
BRASS, BRASS_D, BRASS_L = "#B8A060", "#857240", "#D2BC7E"
SILK_WORN = "#B4BEC8"
THREAD = "#E4D6A6"
LINEN, LINEN_D = "#C9BFA6", "#9C917A"
LEATHER, LEATHER_L, LEATHER_D = "#3B2B22", "#5C4331", "#281C16"
INK = U.INK


def v5():
    return VARIANT == "v5"


def v1b():
    return VARIANT == "v1b"


# ---------------------------------------------------------------------------------------------------------------
# painter layers of this outfit

WINE_STYLES = ("robe_body", "robe_skirt", "sleeve", "bell", "wing", "collar", "lapel", "welt")


def lay_runes(items, col=THREAD, dark="#22344F", weight=1.0):
    """Embroidered runes: items (su, sv, r, k); a dark stitched shadow under a raised pale thread."""
    def f(cv):
        def dr(d, off, c, w):
            for su, sv, r, k in items:
                x, y = cv.px(su, sv)
                R = r * cv.ppu
                lw = max(2, int(R * 0.24 * weight * w))
                for x0, y0, x1, y1 in P.RUNES[k % len(P.RUNES)]:
                    a, b = (x + x0 * R * 0.7 + off, y + y0 * R + off), (x + x1 * R * 0.7 + off, y + y1 * R + off)
                    d.line((*a, *b), fill=c, width=lw)
                    for q in (a, b):
                        d.ellipse((q[0] - lw / 2, q[1] - lw / 2, q[0] + lw / 2, q[1] + lw / 2), fill=c)
        o = max(1, int(0.008 * cv.ppu))
        cv.overlay(lambda d: dr(d, o, P.rgb8(P.hexf(dark)), 1.35), relief=0.0)
        cv.overlay(lambda d: dr(d, 0, P.rgb8(P.hexf(col)), 1.0), relief=0.9)

        def stitches(d):  # the satin stitch: thin darker ticks across the thread
            for su, sv, r, k in items:
                x, y = cv.px(su, sv)
                R = r * cv.ppu
                for x0, y0, x1, y1 in P.RUNES[k % len(P.RUNES)]:
                    n = max(3, int(R * 0.35))
                    for q in range(n):
                        t = (q + 0.5) / n
                        px, py = x + lerp(x0, x1, t) * R * 0.7, y + lerp(y0, y1, t) * R
                        e = R * 0.10 * weight
                        d.line((px - e, py - e * 0.6, px + e, py + e * 0.6), fill=P.rgb8(P.hexf(col) * 0.72) + (150,),
                               width=1)
        cv.overlay(stitches, relief=0.0)
    return f


def lay_rows(svs, col=BRASS, width=0.014, dark=None):
    """Straight couched threads across a strip at heights svs."""
    def f(cv):
        def draw(d):
            for sv in svs:
                _, y = cv.px(0, sv)
                w = max(2, int(width * cv.ppu))
                if dark:
                    d.line((0, y + w, cv.w, y + w), fill=P.rgb8(P.hexf(dark)), width=w)
                d.line((0, y, cv.w, y), fill=P.rgb8(P.hexf(col)), width=w)
        cv.overlay(draw, relief=0.7)
    return f


def lay_silk_folds(n=5, amount=0.20, seed=1, wear=0.0):
    """Long folds down a strip (the sash is gathered): soft valleys and lit ridges along sv that wander a little.
    wear: how far the ridges are rubbed pale, in broken patches (on the folds, where a sash wears first)."""
    def f(cv):
        r = random.Random(seed)
        u = cv.su / np.maximum(cv.half, 1e-3)
        k = np.zeros_like(cv.V)
        for q in range(n):
            c = -0.85 + 1.7 * (q + r.uniform(0.25, 0.75)) / n
            c = c + 0.10 * np.sin(cv.sv * r.uniform(1.4, 2.6) + r.uniform(0, 6))
            w = r.uniform(0.06, 0.11)
            env = 0.55 + 0.45 * np.sin(cv.sv * r.uniform(0.9, 2.2) + r.uniform(0, 6))
            k -= np.exp(-((u - c) / w) ** 2) * env
            k += 0.7 * np.exp(-((u - c - 1.6 * w) / (w * 1.1)) ** 2) * env
        cv.mul(1 + amount * k)
        cv.hgt = np.maximum(cv.hgt, np.clip(k, 0, 1) * 0.25)
        if wear:
            big = P.value_noise(cv.h, cv.w, max(6, cv.ppu * 0.22), cv.rng)
            fine = P.value_noise(cv.h, cv.w, max(2, cv.ppu * 0.022), cv.rng)
            m = np.clip(k * 1.8 - 0.25, 0, 1) * np.clip(big * 1.6 + 0.35, 0, 1) * np.clip(0.65 + 0.7 * fine, 0, 1)
            m = (m * wear)[..., None]
            cv.img = cv.img * (1 - m) + P.hexf(SILK_WORN) * m
    return f


def lay_grade(col, sv0, sv1, a=1.0):
    """The cloth turns to col towards the bottom edge: full at sv0 and below, none from sv1 up (folds stay)."""
    def f(cv):
        k = np.clip((sv1 - cv.sv) / (sv1 - sv0), 0, 1)
        k = (k * k * (3 - 2 * k) * a)[..., None]
        cv.img = cv.img * (1 - k + k * P.hexf(col) / np.maximum(P.hexf(GRAPH), 1e-3))
    return f


def lay_gather(n, reach, amount, top=False):
    """Where the belt pulls the sash together: n folds running out of the strip's end, wide soft valleys that open and
    fade over `reach`, lit ridges between them, a shade right at the belt."""
    def f(cv):
        d = (cv.H - cv.sv) if top else cv.sv
        u = cv.su / np.maximum(cv.half, 1e-3) / 2
        env = np.clip(1 - d / reach, 0, 1) ** 1.2
        k = np.cos(u * 2 * math.pi * n) * env
        cv.mul(1 + amount * np.where(k > 0, -k ** 1.5, -0.35 * k))
        cv.mul(1 - 0.22 * np.exp(-(d / 0.10) ** 2))
        cv.hgt = np.minimum(cv.hgt, -0.3 * np.clip(k, 0, 1))
    return f


def lay_quilt(n=17, col=WINE_D):
    """The collar's stiffening: channels stitched from the base to the edge."""
    def f(cv):
        u = (cv.su / np.maximum(cv.half, 1e-3) + 1) / 2 * n
        t = np.abs(u - np.round(u))
        ln = np.exp(-(t / 0.055) ** 2)
        cv.mul((1 - 0.30 * ln) * (0.94 + 0.12 * np.clip(t * 2, 0, 1)))
        cv.hgt = np.minimum(cv.hgt, -0.25 * ln)
    return f


def lay_chalk(items, col="#CFCAC0"):
    """Chalk dust: soft smears (su, sv, r, strength)."""
    def f(cv):
        c = P.hexf(col)
        n = P.value_noise(cv.h, cv.w, max(3, cv.ppu * 0.04), cv.rng)
        for su, sv, r, a in items:
            k = np.exp(-(((cv.su - su) / r) ** 2 + ((cv.sv - sv) / (r * 1.5)) ** 2)) * a * (0.65 + 0.5 * n)
            k = np.clip(k, 0, 1)[..., None]
            cv.img = cv.img * (1 - k) + c * k
    return f


def lay_book_cover():
    """Tooled leather: a double frame, brass corners and a rune in a ring on each face of the cover."""
    def f(cv):
        def fn(d, x, y, r):
            b, g = P.rgb8(P.hexf(BRASS)), P.rgb8(P.hexf(LEATHER_D) * 0.7)
            hw, hh = r * 0.86, r * 1.10
            d.rectangle((x - hw, y - hh, x + hw, y + hh), outline=g, width=max(1, int(r * 0.07)))
            d.rectangle((x - hw * 0.84, y - hh * 0.86, x + hw * 0.84, y + hh * 0.86), outline=b,
                        width=max(1, int(r * 0.05)))
            d.ellipse((x - r * 0.42, y - r * 0.42, x + r * 0.42, y + r * 0.42), outline=b, width=max(1, int(r * 0.08)))
            P.rune(d, x, y, r * 0.28, b, 3)
        U.cells(fn)(cv)
    return f


def engrave_pin(cv):
    """The adept's pin: an enamelled blue disc with one brass rune."""
    m = (cv.V > 0.34)[..., None]  # the rows run from the rim (V = 0) to the middle
    cv.img = np.where(m, P.hexf(BLUE_D) * (0.85 + 0.3 * cv.V[..., None]), cv.img)


# ---------------------------------------------------------------------------------------------------------------
# the robe's shape

SK_Z = [0.56, 0.20, -0.065, -0.40, -0.74, -1.08, -1.42, -1.74]
SK_A = [0.710, 0.752, 0.808, 0.892, 0.970, 1.045, 1.115, 1.180]
SK_B = [0.448, 0.486, 0.540, 0.612, 0.676, 0.732, 0.784, 0.832]
SK_CY = [0.0, 0.0, 0.01, 0.02, 0.03, 0.04, 0.05, 0.06]
SK_G = [4.0, 6.6, 9.6, 12.8, 16.0, 18.4, 20.8, 22.4]
SK_AMP = [0.0, 0.008, 0.018, 0.030, 0.042, 0.052, 0.060, 0.066]
SK_N = 2.3


def skirt_at(z):
    zs = SK_Z[::-1]
    return tuple(interp(z, zs, L[::-1]) for L in (SK_A, SK_B, SK_CY, SK_AMP))


def on_skirt(t_deg, z, out=0.0):
    a, b, cy, amp = skirt_at(z)
    x, y = G.se(math.radians(t_deg), a + amp + out, b + amp + out, SK_N)
    return Vector((x, y + cy, z))


skirt_w = U.skirt_like


# The sash's end hangs on two bones of its own under the belt and swings back, bending (in game: Logic/ClothSway, like
# the Pilgrim's hood tail): on the legs' weights the run folded it askew over the kicked-up leg and crushed the runes.
SASH_BONES = [("SashTail", (0.0, 0.50, 0.46), "LowerTorso", {"walk": 18.0, "run": 27.0}),
              ("SashEnd", (0.0, 0.66, -0.42), "SashTail", {"walk": 16.0, "run": 38.0})]


def sash_w(p):
    k = ss(0.15, -1.05, p.z)  # a long blend: the strip bends, it does not fold at the hinge
    return {"SashTail": 1 - k, "SashEnd": k}


def add_sash_bone(body):
    arm = body.arm
    bpy.context.view_layer.objects.active = arm
    arm.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    for name, head, parent, _ in SASH_BONES:
        eb = arm.data.edit_bones.new(name)
        eb.head, eb.tail = Vector(head), Vector(head) + Z * 0.3
        eb.align_roll(Vector((0, -1, 0)))
        eb.parent = arm.data.edit_bones[parent]
    bpy.ops.object.mode_set(mode="OBJECT")
    arm.select_set(False)
    plain = K.set_pose

    def posed(b_, pose):  # the kit's poses, with the sash's swing
        plain(b_, pose)
        for name, _, _, swing in SASH_BONES:
            ax = (arm.data.bones[name].matrix_local.to_3x3().inverted() @ X).normalized()
            arm.pose.bones[name].matrix_basis = Matrix.Rotation(math.radians(swing.get(pose, 0.0)), 4, ax)
        bpy.context.view_layer.update()
    if getattr(plain, "__name__", "") != "posed":
        K.set_pose = posed


def check_sash(body, objs):
    """Points of the sash's end with the robe or a leg outside them, per pose."""
    from mathutils.bvhtree import BVHTree
    out = {}
    for pose in ("rest", "walk", "run"):
        K.set_pose(body, pose)
        dg = bpy.context.evaluated_depsgraph_get()

        def tree(ob):
            ev = ob.evaluated_get(dg)
            me = ev.to_mesh()
            vs = [ev.matrix_world @ v.co for v in me.vertices]
            t = BVHTree.FromPolygons(vs, [tuple(q.vertices) for q in me.polygons])
            ev.to_mesh_clear()
            return t, vs
        sash = next(o for o in objs if o.name == "L4_Szarfa")
        g = sash.vertex_groups["SashEnd"].index
        idx = [v.index for v in sash.data.vertices if any(e.group == g and e.weight > 0.5 for e in v.groups)]
        pts = tree(sash)[1]
        a = math.radians(sum(q[3].get(pose, 0.0) for q in SASH_BONES) + 12)
        d = Vector((0, math.cos(a), math.sin(a)))
        for nm, ob in [("szata", next(o for o in objs if o.name == "L2_Szata"))] + [
                (n, o) for n, o in body.parts.items() if "Leg" in n or "Foot" in n]:
            t = tree(ob)[0]
            n = sum(1 for i in idx if t.ray_cast(pts[i] + d * 0.004, d, 3.0)[0] is not None)
            if n:
                out[f"{pose}:{nm}"] = n
    K.set_pose(body, "rest")
    print("  sash end covered by:", out or "nothing")
    return out


torso_w = U.torso_w


def radial(q):
    return Vector((q.x, q.y, 0)).normalized()


def strip(name, layer, slot, style, wt, rows, thick, inside, dstyle=None, dens=0.4):
    """A strip of cloth or leather; dstyle "": it lies flat on the cloth, so it gets rims but no inner faces (they are
    never seen, and skinned they flickered through the outer ones)."""
    if dstyle == "":
        return Piece(name, layer, slot, style, wt, rows=rows, closed=False, inside=inside,
                     double={"thick": thick, "rim_only": True, "style": style})
    return Piece(name, layer, slot, style, wt, rows=rows, closed=False,
                 double={"thick": thick, "style": dstyle or style, "slot": slot, "density": dens}, inside=inside)


# ---------------------------------------------------------------------------------------------------------------
# L1


TUNIC_BAND = 0.26
TUNIC_IN = 0.03  # how deep its front lies inside the robe


def tunic_w(p):
    """The tunic's front skirt follows the thighs, hardly the shins, with a narrow blend between: with the robe's
    weights the strip over the inner thigh lagged in the run and the trousers came through."""
    return U.w_trunk(p, TUNIC_BAND, 0.15)


def under():
    pcs = []
    prof = [(0.36, 0.690, 0.418, 0.0, 2.5), (0.62, 0.650, 0.402, 0.0, 2.45), (0.95, 0.742, 0.427, -0.012, 2.4),
            (1.26, 0.852, 0.444, -0.02, 2.4), (1.47, 0.872, 0.422, -0.01, 2.4), (1.625, 0.790, 0.382, 0.0, 2.35),
            (1.745, 0.620, 0.324, 0.01, 2.25), (1.84, 0.454, 0.284, 0.01, 2.1), (1.92, 0.330, 0.268, 0.01, 2.0)]
    rows = [G.ring(Vector((0, cy, z)), a, b, n, 16) for z, a, b, cy, n in prof]
    pcs.append(Piece("tunic_body", "L1_Spodnia", "linen", "tunic", torso_w, rows=rows, closed=True))
    # the tunic's front skirt, seen in the robe's split: to just below the knee
    rows = []
    for z in (-1.22, -0.92, -0.62, -0.32, -0.02, 0.30, 0.50):
        a, b, cy, _ = skirt_at(z)
        row = G.ring(Vector((0, cy, z)), a - 0.05, b - TUNIC_IN, SK_N, 19, -90 - 60, -90 + 60)
        for q in row:  # past the robe's front edges it lies deeper, so no fold of it stands through the robe
            q -= radial(q) * 0.055 * ss(20.0, 42.0, abs(math.degrees(math.atan2(q.x, -q.y)))) * ss(0.40, 0.10, z)
        rows.append(row)
    if v5():  # the hem's corners cut round: square ones swung out as a tooth in the run
        for row, k in ((rows[0], 1.0), (rows[1], 0.30)):
            for i, q in enumerate(row):
                q.z += 0.24 * k * max(0.0, 1.0 - min(i, len(row) - 1 - i) / 4.5) ** 2
    cents = [Vector((0, 0.02, r_[0].z)) for r_ in rows]
    rows, F = K.fold_rows(rows, cents, [0.022, 0.018, 0.014, 0.008, 0.004, 0.0, 0.0], 13, phase=0.9, closed=False)
    pcs.append(Piece("tunic_front", "L1_Spodnia", "linen", "tunic_front",
                     tunic_w, rows=rows, closed=False, fold=F,
                     inside=Vector((0, 0.3, -0.4))))
    for side, sx in (("Left", 1.0), ("Right", -1.0)):
        prof = [(-0.05, 0.196, 0.258), (-0.03, 0.202, 0.262), (0.10, 0.202, 0.258), (0.115, 0.182, 0.236),
                (0.24, 0.198, 0.234), (0.40, 0.208, 0.230), (0.56, 0.206, 0.220)]
        c = [Vector((sx * 0.96, -0.01, z)) for z, _, _ in prof]
        rows = [G.ring(cc, a, b, 2.2, 12) for cc, (z, a, b) in zip(c, prof)]
        pcs.append(Piece("sleeve_in_" + side, "L1_Spodnia", "linen", "sleeve_in", K.w_arm(side), rows=rows,
                         closed=True))
        prof = [(-1.66, 0.250, 0.258, 0.02), (-1.36, 0.282, 0.292, 0.02), (-1.02, 0.292, 0.292, 0.0),
                (-0.78, 0.306, 0.306, 0.0), (-0.52, 0.322, 0.322, 0.0), (-0.32, 0.330, 0.330, 0.0)]
        rows = [G.ring(Vector((sx * 0.34, cy, z)), a, b, 2.1, 10) for z, a, b, cy in prof]
        pcs.append(Piece("trousers_" + side, "L1_Spodnia", "linen", "trousers", K.w_leg(side), rows=rows,
                         closed=True))
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# L2 the robe

BELL = [(0.25, 0.335, 0.500, 1.110), (0.37, 0.312, 0.448, 1.085), (0.50, 0.285, 0.388, 1.050),
        (0.62, 0.260, 0.332, 1.012), (0.74, 0.242, 0.288, 0.977), (0.82, 0.234, 0.264, 0.960)]


def bell_row(sx, j, off=0.0, n=16):
    """Row j of the bell sleeve (0 = the mouth): the mouth cut on a slant, high in front, hanging at the back."""
    z, a, b, cx = [lerp(p, q, j % 1.0) for p, q in zip(BELL[int(j)], BELL[min(int(j) + 1, len(BELL) - 1)])]
    c = Vector((sx * cx, 0.0, z))
    row = G.ring(c, a + off, b + off, 2.1, n)
    k = (1 - j / (len(BELL) - 1)) ** 1.5
    for q in row:
        s_ = (q.y - c.y) / b
        q.z += k * (-0.25 * s_ if s_ > 0 else -0.12 * s_)
    return row, c


def robe():
    pcs = []
    prof = [(0.36, 0.738, 0.456, 0.00, 2.45, 5.0), (0.62, 0.694, 0.442, 0.00, 2.45, 5.0),
            (0.95, 0.786, 0.465, -0.012, 2.45, 8.0), (1.18, 0.874, 0.476, -0.02, 2.5, 12.0),
            (1.36, 0.908, 0.470, -0.015, 2.5, 17.0), (1.52, 0.894, 0.448, -0.01, 2.5, 24.0),
            (1.66, 0.802, 0.406, 0.00, 2.4, 32.0), (1.76, 0.648, 0.356, 0.01, 2.3, 39.0),
            (1.84, 0.490, 0.316, 0.01, 2.1, 46.0)]
    rows = [G.ring(Vector((0, cy, z)), a, b, n, 29, -90 + g, 270 - g) for z, a, b, cy, n, g in prof]
    pcs.append(Piece("robe_body", "L2_Szata", "linen", "robe_body", torso_w, rows=rows, closed=False,
                     inside=Vector((0, 0, 1.1))))
    zs = SK_Z[::-1]
    rows, cents, amps = [], [], []
    for z in zs:
        a, b, cy, amp = skirt_at(z)
        g = interp(z, zs, SK_G[::-1])
        rows.append(G.ring(Vector((0, cy, z)), a, b, SK_N, 45, -90 + g, 270 - g))
        cents.append(Vector((0, cy, z)))
        amps.append(amp)
    rows, F = K.fold_rows(rows, cents, amps, 11, phase=0.4, edge_fade=0.06, closed=False)
    n_ = len(rows[0])
    for i, p in enumerate(rows[0]):
        p.z += 0.03 * F[0][i] - 0.05 * ss(0.2, 0.8, p.y / max(1e-3, math.hypot(p.x, p.y)))
        e = min(i, n_ - 1 - i) / (n_ - 1)
        p.z += 0.16 * max(0.0, 1.0 - e / 0.09) ** 2
    pcs.append(Piece("robe_skirt", "L2_Szata", "linen", "robe_skirt", skirt_w, rows=rows, closed=False, fold=F,
                     double={"thick": 0.024, "style": "lining", "slot": "linen", "density": 0.45},
                     inside=Vector((0, 0, -0.3))))
    for side, sx in (("Left", 1.0), ("Right", -1.0)):
        wt = K.w_arm(side)
        # the upper sleeve (fitted) and the shoulder, down to the elbow
        rows, c = [], []
        for z, r in ((0.74, 0.250), (0.86, 0.258), (1.00, 0.272), (1.16, 0.276), (1.30, 0.272)):
            cc = Vector((sx * (0.955 - 0.05 * max(0.0, z - 1.0)), 0.0, z))
            rows.append(G.ring(cc, min(r, 0.262), r, 2.1, 14))
            c.append(cc)
        for z in (1.43, 1.53, 1.60, 1.645):
            e = math.sqrt(max(0.0, 1.0 - ((z - 1.36) / 0.33) ** 2))
            outer, inner = 0.87 + 0.30 * e, interp(z, [1.43, 1.53, 1.60, 1.645], [0.80, 0.79, 0.75, 0.71])
            cc = Vector((sx * (outer + inner) / 2, 0.0, z))
            rows.append(G.ring(cc, (outer - inner) / 2, 0.255 * e, 2.1, 14))
            c.append(cc)
        rows, F = K.fold_rows(rows, c, [0.0, 0.012, 0.014, 0.008, 0.004, 0, 0, 0, 0], 5, phase=1.0 * sx)
        pcs.append(Piece("sleeve_" + side, "L2_Szata", "linen", "sleeve", wt, rows=rows, closed=True, fold=F,
                         caps=(None, Vector((sx * 0.84, 0, 1.685)))))
        # the bell from the elbow, violet inside
        rb = [bell_row(sx, j) for j in range(len(BELL))]
        rows, F = K.fold_rows([r_ for r_, _ in rb], [c_ for _, c_ in rb], [0.022, 0.020, 0.016, 0.012, 0.004, 0.0], 6,
                              phase=0.6 * sx)
        pcs.append(Piece("bell_" + side, "L2_Szata", "linen", "bell", wt, rows=rows, closed=True, fold=F,
                         double={"thick": 0.020, "style": "bell_in", "slot": "silk", "density": 0.7},
                         inside=rb[2][1]))
        # the turned violet cuff round the mouth
        rows = []
        for j, off in ((0.0, 0.018), (0.02, 0.042), (0.75, 0.040), (0.95, 0.024)):
            r_, cc = bell_row(sx, j, off)
            rows.append(r_)
        rows, _ = K.fold_rows(rows, [bell_row(sx, j)[1] for j in (0, 0.02, 0.75, 0.95)], [0.022, 0.022, 0.018, 0.016], 6,
                              phase=0.6 * sx)
        for q in rows[0]:
            q.z -= 0.012
        pcs.append(Piece("cuff_" + side, "L3_Kolnierz", "linen", "cuff", wt, rows=rows, closed=True,
                         inside=bell_row(sx, 0.5)[1]))
        # a welt at the elbow
        rows = [G.ring(Vector((sx * 0.957, 0, z)), 0.262 + d, 0.275 + d, 2.1, 14)
                for z, d in ((0.745, -0.004), (0.755, 0.012), (0.815, 0.012), (0.825, -0.006))]
        pcs.append(Piece("welt_" + side, "L2_Szata", "linen", "welt", wt, rows=rows, closed=True,
                         inside=Vector((sx * 0.957, 0, 0.78))))
        # the shoulder wing: a short soft cap over the sleeve (outer half only): the hem hangs in a bow, rounded up at
        # both ends, with two soft folds
        rows, F, N = [], [], 17
        for j, (z, o, amp) in enumerate(((1.15, 0.082, 0.026), (1.23, 0.072, 0.022), (1.32, 0.060, 0.014),
                                         (1.42, 0.046, 0.006), (1.52, 0.034, 0.0), (1.60, 0.024, 0.0),
                                         (1.65, 0.016, 0.0))):
            if z < 1.45:
                cc, a, b = Vector((sx * lerp(0.93, 0.87, ss(1.30, 1.45, z)), 0, z)), 0.265, 0.270
            else:
                e = math.sqrt(max(0.0, 1.0 - ((z - 1.36) / 0.33) ** 2))
                a = 0.30 * e
                cc, b = Vector((sx * 0.87, 0, z)), 0.262 * e
            t0, t1 = (-100, 100) if sx > 0 else (80, 280)
            row, f_ = G.ring(cc, a + o, b + o, 2.1, N, t0, t1), []
            for i, q in enumerate(row):
                u = 2 * i / (N - 1) - 1
                f = math.cos(2 * math.pi * u) * ss(1.0, 0.8, abs(u))
                q += radial(q - cc) * amp * f
                q.z += (-0.05 * (1 - u * u) + 0.16 * abs(u) ** 3) * (1 - j / 3) ** 1.3 if j < 3 else 0.0
                f_.append(f * ss(4, 1, j))
            rows.append(row)
            F.append(f_)
        pcs.append(Piece("wing_" + side, "L3_Kolnierz", "linen", "wing", wt, rows=rows, closed=False, fold=F,
                         double={"thick": 0.022, "style": "bell_in", "slot": "silk", "density": 0.35},
                         inside=Vector((sx * 0.8, 0, 1.3))))
    return pcs


def lapels(body_piece):
    """Dark lapels along the robe's front edges, from the collar to the belt (they widen to the chest)."""
    pcs = []
    for side, idx in (("Left", (0, 1, 2)), ("Right", (-1, -2, -3))):
        rows = []
        for j in range(1, 9):
            r_ = body_piece.rows[j]
            z = r_[0].z
            w = interp(z, [0.6, 1.2, 1.6, 1.84], [0.07, 0.13, 0.17, 0.13])
            e = r_[idx[0]]
            path = [r_[i] for i in ((0, 1, 2, 3, 4) if side == "Left" else (-1, -2, -3, -4, -5))]
            row = []
            for d in (-0.012, w * 0.5, w):  # points at arc distance d from the edge
                left, q = max(d, 0.0), path[0].copy()
                for a, b in zip(path, path[1:]):
                    ln = (b - a).length
                    if left <= ln:
                        q = a.lerp(b, left / ln)
                        break
                    left -= ln
                if d < 0:
                    q = e + (path[0] - path[1]).normalized() * 0.012
                row.append(q + (radial(q) * 0.6 + Vector((0, -0.5, 0.15))).normalized() * 0.020)
            rows.append(row)
        pcs.append(strip("lapel_" + side, "L3_Kolnierz", "linen", "lapel", torso_w, rows, 0.016, Vector((0, 0.2, 1.2)),
                         ""))
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# L3 the collar


def collar_rows(cloth):
    """The funnel: its foot is set into the robe, the lapels and the sash (the sash goes in under it), level with the
    neck behind and running down to the opening in front; behind the head it stands close to the neck (the game's long
    hair hangs at y 0.54 - 0.60 and falls over it) and rises in one arc to the wings, 0.55 of their height."""
    bvh, C, rows = K.grid_bvh(cloth), 47, []
    prof = [(0.0, 0.0), (0.11, 0.10), (0.32, 0.36), (0.62, 0.73), (0.90, 0.97), (1.0, 0.99)]  # height, flare
    for hgt, fl in prof:
        row = []
        for i in range(C):
            q = i / (C - 1)
            q -= 0.45 * math.sin(4 * math.pi * q) / (4 * math.pi)  # closer columns at the front corners and behind
            g = lerp(32.0, 37.0, fl)
            t = -90 + g + (360 - 2 * g) * q
            off = abs(t - 90)  # 0 = behind, 90 = the side, 180 = the front
            back = ss(88.0, 40.0, off)
            z0 = lerp(1.765, 1.665, ss(70.0, 140.0, off))
            zt = lerp(2.015, 2.215, ss(6.0, 100.0, off)) - 0.05 * ss(105.0, 142.0, off)
            if v5():  # lower behind the head over the width of the hair, which falls over it (0.135 let light in
                zt -= 0.10 * ss(64.0, 36.0, off)  # under a bald head and squeezed the trim)
            e = max(0.0, 1.0 - (0.5 - abs(q - 0.5)) / 0.085)  # the rounded front corner
            zt -= 0.20 * (1 - math.sqrt(max(0.0, 1 - e * e)))
            x, y = G.se(math.radians(t), 1.0, 1.0, 2.3)
            d = Vector((x * 0.74, y * 0.38, 0)).normalized()
            h = bvh.ray_cast(d * 2.0 + Z * z0, -d, 2.0)
            foot = (h[0] if h[0] is not None else d * 0.4 + Z * z0) - d * 0.014
            x, y = G.se(math.radians(t), 1.02, lerp(0.79, 0.535, back), lerp(2.25, 1.8, back))
            lip = Vector((x, y + 0.05 * (1 - ss(120.0, 60.0, off)), zt - (0.012 if hgt == 1.0 else 0.0)))
            p = foot.lerp(lip, fl)
            p.z = lerp(foot.z, lip.z, hgt)
            row.append(p)
        rows.append(row)
    return rows


def collar(hb, cloth):
    pcs = []
    if v1b():
        C, g, rows = 41, 36.0, []
        for hgt, fl in ((0.0, 0.0), (0.17, 0.36), (0.36, 0.64), (0.66, 0.84), (0.93, 0.97), (1.0, 1.06)):
            row = []
            for i in range(C):
                t = math.radians(-90 + g + (360 - 2 * g) * i / (C - 1))
                back = max(math.sin(t), 0.0)
                x, y = G.se(t, lerp(0.560, 0.86, fl), lerp(0.390, 0.68, fl), 2.25)
                z = lerp(1.775 + 0.02 * back, 2.24 + 0.24 * back ** 1.5, hgt)
                row.append(Vector((x, y + 0.07 * fl, z - (0.012 if hgt == 1.0 else 0.0))))
            rows.append(row)
        K.push_out_head(rows, hb, 0.07)
    else:
        rows = collar_rows(cloth)
        K.push_out_head(rows, hb, 0.035)
    pcs.append(Piece("collar", "L3_Kolnierz", "linen", "collar", "UpperTorso", rows=rows, closed=False,
                     double={"thick": 0.030, "style": "collar_in", "slot": "silk", "density": 0.7},
                     inside=Vector((0, 0.03, 1.95))))
    # brass studs on the front corners, and behind where the back passes into the wings
    ends = [("a", (rows[4][1] * 2 + rows[3][1]) / 3), ("b", (rows[4][-2] * 2 + rows[3][-2]) / 3)]
    if not v1b():
        back = [min(rows[3], key=lambda q, s=s: (q - Vector((s * 0.80, 0.30, q.z))).length) for s in (-1, 1)]
        ends += [("c", back[0]), ("d", back[1])]
    for nm, c in ends:
        o = (radial(c) + Vector((0, 0, -0.4))).normalized()
        pcs.append(stud("collar_stud_" + nm, c + o * 0.010, o, 0.040, "L3_Kolnierz", "UpperTorso"))
    return pcs


def stud(name, c, o, r, layer, wt):
    rows = G.lathe(c, o, [(r, 0.0), (r * 1.02, r * 0.22), (r * 0.62, r * 0.55)], 8)
    return Piece(name, layer, "metal", "brass_plain", wt, rows=rows, closed=True, uvmode="norm",
                 caps=(None, c + o * r * 0.68), share="stud", inside=c)


# ---------------------------------------------------------------------------------------------------------------
# L4 the sash


def drape(bvh, centre, widths, cols, lift, level=None, gather=None, smooth=1):
    """Lays a strip on the cloth. centre: [(x, z, phi)]: phi 0 = cast from the front, 180 = from behind, between = over
    the shoulder (z = the pivot's height). Columns are offset across the path in its own plane; every point goes
    onto the outermost cloth (+ lift), plus a small gather wave. level: per row, how far its line is turned level (1 at
    the belt, so the end goes under it straight); gather: per row, the depth of the two folds the belt pulls in."""
    R = len(centre)
    level, gather = level or [0.0] * R, gather or [0.0] * R
    hits = []
    for x, z, ph in centre:
        hits.append(_cast(bvh, x, z, ph, lift))
    rows = []
    for k in range(R):
        x, z, ph = centre[k]
        a, b = hits[max(0, k - 1)], hits[min(R - 1, k + 1)]
        tg = (b - a).normalized()
        nrm = Vector((0, -math.cos(math.radians(ph)), math.sin(math.radians(ph))))
        sd = tg.cross(nrm).normalized()
        if level[k] > 0:
            sd = sd.lerp(X, level[k]).normalized()
        row = []
        for i in range(cols):
            u = i / (cols - 1) - 0.5
            w = widths[k] * u
            q = _cast(bvh, x + sd.x * w, z + (sd.z * w if ph in (0.0, 180.0) else 0.0), ph, lift,
                      0.0 if ph in (0.0, 180.0) else sd.y * w)
            g_ = 0.024 * math.sin(u * 15.0 + 0.9 * math.sin(k * 0.45)) if 0 < i < cols - 1 else -0.006
            g_ = lerp(g_, 0.0, min(1.0, gather[k] / 0.03)) + gather[k] * math.cos(u * 4 * math.pi + math.pi)
            row.append(q + nrm * g_)
        rows.append(row)
    for _ in range(smooth):
        rows = [[(rows[max(0, k - 1)][i] + rows[k][i] * 2 + rows[min(R - 1, k + 1)][i]) / 4 if 0 < k < R - 1
                 else rows[k][i] for i in range(cols)] for k in range(R)]
    # the strip is stiff between its rows: where the middle of a quad's side sinks into the cloth, push its ends out
    dirs = [Vector((0, -math.cos(math.radians(c[2])), math.sin(math.radians(c[2])))) for c in centre]

    def deficit(p, d):
        h = bvh.ray_cast(p + d * 0.6, -d, 0.75)
        return (h[0] - p).dot(d) + 0.020 if h[0] is not None else 0.0
    for _ in range(6):
        for k in range(R - 1):
            d = (dirs[k] + dirs[k + 1]).normalized()
            for i in range(cols):
                for t in (0.25, 0.5, 0.75):
                    x = deficit(rows[k][i].lerp(rows[k + 1][i], t), d)
                    if x > 0:
                        rows[k][i] = rows[k][i] + dirs[k] * x * (1 - t) * 1.2
                        rows[k + 1][i] = rows[k + 1][i] + dirs[k + 1] * x * t * 1.2
                if i < cols - 1:
                    x = max(deficit((rows[k][i] + rows[k][i + 1]) / 2, dirs[k]),
                            deficit((rows[k][i] + rows[k][i + 1] + rows[k + 1][i] + rows[k + 1][i + 1]) / 4, d))
                    if x > 0:
                        for a, b in ((k, i), (k, i + 1), (k + 1, i), (k + 1, i + 1)):
                            rows[a][b] = rows[a][b] + dirs[a] * x * 0.5
    return rows


def _cast(bvh, x, z, ph, lift, dy=0.0):
    d = Vector((0, -math.cos(math.radians(ph)), math.sin(math.radians(ph))))
    for _ in range(40):
        o = Vector((x, dy, z))
        h = bvh.ray_cast(o + d * 2.5, -d, 2.6)
        if h[0] is not None:
            return h[0] + d * lift
        x *= 0.97
    return o + d * 0.4


def tail_rows(t0, z0, z1, w0, w1, n=11, cols=7, out=0.045, sway=0.03, seed=0.0):
    """A sash end hanging on the skirt from the belt: straight down round angle t0, widening, with a soft wave."""
    rows = []
    for k in range(n):
        s_ = k / (n - 1)
        z = lerp(z0, z1, s_)
        c = on_skirt(t0, z)
        w = lerp(w0, w1, ss(0, 0.8, s_))
        row = []
        for i in range(cols):
            u = i / (cols - 1) - 0.5
            x = c.x + u * w * (1 if c.y > 0 else -1) + sway * math.sin(s_ * 5 + seed)
            a, b, cy, amp = skirt_at(z)
            aa, bb = a + amp + out, b + amp + out
            y = cy + math.copysign(bb * max(0.0, 1 - min(0.98, abs(x) / aa) ** SK_N) ** (1 / SK_N), c.y)
            wave = 0.028 * math.sin(u * 13 + 1.1 + s_ * 1.5 + seed) * (0.5 + 0.5 * ss(0, 0.3, s_))
            row.append(Vector((x, y + math.copysign(wave + 0.02 * s_, c.y), z)))
        rows.append(row)
    return rows[::-1]  # rows[0] = the hem


def on_skirt_grid(skirt, col, js, half, cols, out=0.040, wave=0.022, seed=0.0, pleat=0.0):
    """A sash end that lies on the robe's own grid: its points are the skirt's (rows js, columns col +- half) lifted
    along the skirt's normal, with the skirt's weights, so in no pose can the skirt come through. Returns (rows from
    the hem up, weight function)."""
    S = skirt.rows
    C = len(S[0])

    def at(j, c):
        j0, c0 = min(int(j), len(S) - 2), min(int(c), C - 2)
        fj, fc = j - j0, c - c0
        q, w = Vector(), {}
        for jj, cc, k in ((j0, c0, (1 - fj) * (1 - fc)), (j0, c0 + 1, (1 - fj) * fc), (j0 + 1, c0, fj * (1 - fc)),
                          (j0 + 1, c0 + 1, fj * fc)):
            q += S[jj][cc] * k
            for b, v in skirt.weights(S[jj][cc]).items():
                w[b] = w.get(b, 0.0) + v * k
        return q, w
    rows, pts, wts = [], [], []
    for n, j in enumerate(js):
        row = []
        h = half(1 - n / (len(js) - 1))
        for i in range(cols):
            u = i / (cols - 1) - 0.5
            c = col + 2 * u * h
            q, w = at(j, c)
            du, dv = at(j, c + 0.2)[0] - at(j, c - 0.2)[0], at(min(j + 0.2, len(S) - 1), c)[0] - at(j - 0.2, c)[0]
            nm = du.cross(dv).normalized()
            nm = nm if nm.dot(radial(q)) > 0 else -nm
            k = ss(6.7, 5.6, j)  # flat under the belt
            q = q + nm * (lerp(0.018, out, k) + 0.030 * (1 - n / (len(js) - 1))
                          + (0.25 + 0.75 * k) * wave * math.sin(u * 14 + 0.9 * math.sin(n * 0.7 + seed)))
            q = q + nm * (pleat * ss(4.6, 6.0, j) * (0.4 + 0.6 * k) * math.cos(u * 4 * math.pi + math.pi))
            row.append(q)
            pts.append(q)
            wts.append(w)
        rows.append(row)

    def wt(p):
        return wts[min(range(len(pts)), key=lambda k: (pts[k] - p).length_squared)]
    return rows, wt


def fringe(rows, name, layer, wt, count=9, ln=0.15, share="fringe"):
    """Tassels along a sash end (rows[0] = the hem): three-sided strands."""
    row = rows[0]
    pcs = []
    for k in range(count):
        s_ = (k + 0.5) / count * (len(row) - 1)
        i = min(int(s_), len(row) - 2)
        q = row[i].lerp(row[i + 1], s_ - i)
        L = ln * (0.88 + 0.24 * ((k * 5) % 7) / 6)
        path = [q + Z * 0.015, q - Z * L * 0.35, q - Z * L]
        r = lambda t: 0.015 + 0.010 * t  # noqa: E731
        pcs.append(Piece(f"{name}_{k}", layer, "thread", "fringe", K.w_fixed(wt(q)),
                         rows=G.tube_rows(path, r, 4, closed_path=False), closed=True, uvmode="norm",
                         caps=(None, path[-1] - Z * 0.008), inside=path[1], share=share))
    return pcs


def sash_shoulder(under_, skirt):
    """v1a/v4: from the right hip across the chest, over the left shoulder, down the back to the belt; the end below
    the belt to the calves; the short starting end at the right hip."""
    bvh = K.grid_bvh(under_)
    pcs = []
    back = on_skirt_grid(skirt, 22.0, (1.05, 1.5, 2, 2.5, 3, 4, 5, 6, 6.8), lambda s_: lerp(3.3, 2.2, s_ ** 1.5),
                         12, 0.048)
    front = on_skirt_grid(skirt, 39.6, (4.0, 4.5, 5, 6, 6.8), lambda s_: lerp(2.3, 2.0, s_), 9, 0.036, 0.018, 1.4,
                          0.020)

    def under_belt(rows):  # the middle and the width of an end where it leaves the belt
        xs = [q.x for q in rows[-1]]
        return (min(xs) + max(xs)) / 2, max(xs) - min(xs)
    (fx, fw), (bx, bw) = under_belt(front[0]), under_belt(back[0])
    cen, wid = [(fx, 0.43, 0.0), (fx, 0.50, 0.0)], [fw, fw]
    level, gather = [1.0, 1.0], [0.006, 0.010]
    for k in range(9):  # front: from under the belt at the right hip to the left shoulder
        t = (k + 1) / 9
        cen.append((lerp(fx, 0.48, t ** 1.12), lerp(0.50, 1.46, t), 0.0))
        wid.append(interp(t, [0, 0.12, 0.5, 1], [fw, fw * 1.02, 0.45, 0.37]))
        level.append(ss(0.60, 0.05, t))
        gather.append(0.050 * ss(0.60, 0.08, t))
    for ph in (22.0, 44.0, 67.0, 90.0, 113.0, 136.0, 158.0):  # over the shoulder
        cen.append((0.53, 1.40, ph))
        wid.append(0.35)
    for k in range(9):  # back: left shoulder -> the middle of the belt
        t = k / 8
        cen.append((lerp(0.48, bx, t), lerp(1.46, 0.45, t), 180.0))
        wid.append(interp(t, [0, 0.45, 1], [0.38, 0.52, bw]))
    level += [0.0] * 7 + [ss(0.6, 0.95, k / 8) for k in range(9)]
    gather += [0.0] * 7 + [0.026 * ss(0.45, 0.8, k / 8) * (1.0 if k < 8 else 0.3) for k in range(9)]
    rows = drape(bvh, cen, wid, 11, 0.032, level, gather)

    def wt(p):
        w = torso_w(p)
        k = ss(0.62, 0.95, p.x) * ss(1.2, 1.5, p.z) * 0.35
        w = {b: v * (1 - k) for b, v in w.items()}
        w["LeftUpperArm"] = k
        return w
    pcs.append(strip("sash_main", "L4_Szarfa", "silk", "sash", wt, rows, 0.028, Vector((0, 0, 1.0)), ""))
    rows, tw = back[0], (skirt_w if v1b() else sash_w)
    pcs.append(strip("sash_tail", "L4_Szarfa", "silk", "sash_tail", tw, rows, 0.045, Vector((0, 0, -0.4)),
                     ""))
    pcs += fringe(rows, "fringe_a", "L4_Szarfa", tw, 12)
    rows, tw = front
    pcs.append(strip("sash_short", "L4_Szarfa", "silk", "sash_short", tw, rows, 0.016, Vector((0, 0, 0.0)),
                     ""))
    pcs += fringe(rows, "fringe_b", "L4_Szarfa", tw, 8, 0.12)
    # the adept's pin on the chest where the sash meets the left shoulder
    m = pcs[0].rows[9][5] + Vector((0, -0.02, 0))
    o = Vector((0.15, -1.0, 0.25)).normalized()
    c = m + o * 0.012
    prof = [(0.105, 0.0), (0.108, 0.016), (0.090, 0.030), (0.078, 0.024), (0.040, 0.030)]
    pcs.append(Piece("pin", "L5_Pas", "metal", "pin", "UpperTorso", rows=G.lathe(c, o, prof, 14), closed=True,
                     uvmode="norm", caps=(None, c + o * 0.034), inside=c))
    # its rune: a raised brass bar and two branches
    sd = Z.cross(o).normalized()
    up = o.cross(sd).normalized()
    for k, (a, b) in enumerate((((0, -0.055), (0, 0.055)), ((0, 0.005), (0.036, 0.040)), ((0, 0.005), (-0.036, 0.040)))):
        p0, p1 = (c + o * 0.036 + sd * q[0] + up * q[1] for q in (a, b))
        pcs.append(Piece(f"pin_rune_{k}", "L5_Pas", "metal", "brass_plain", "UpperTorso",
                         rows=G.tube_rows([p0, p1], 0.010, 4, closed_path=False), closed=True, uvmode="norm",
                         caps=(p0, p1), inside=(p0 + p1) / 2, share="pin_rune"))
    return pcs


def sash_waist():
    """v1b: wound twice round the waist, a knot at the back, two ends of unequal length to the calves."""
    pcs = []
    rows = []
    for z, d in ((0.24, 0.020), (0.27, 0.050), (0.40, 0.062), (0.47, 0.046), (0.55, 0.066), (0.70, 0.052),
                 (0.73, 0.020)):
        row = []
        for i in range(32):
            t = 90 + 360 * i / 32
            a = interp(z, [0.24, 0.48, 0.73], [0.755, 0.738, 0.735])
            b = interp(z, [0.24, 0.48, 0.73], [0.490, 0.470, 0.468])
            x, y = G.se(math.radians(t), a + d, b + d, 2.4)
            row.append(Vector((x, y, z + 0.03 * math.sin(math.radians(t) + 0.6))))
        rows.append(row)
    pcs.append(Piece("sash_wrap", "L4_Szarfa", "silk", "sash_wrap", torso_w, rows=rows, closed=True,
                     inside=Vector((0, 0, 0.48))))
    for nm, t0, z1, w, sd in (("a", 80.0, -1.42, 0.50, 0.0), ("b", 103.0, -0.95, 0.44, 2.0)):
        rows = tail_rows(t0, 0.46, z1, 0.30, w, 10, 6, 0.045 if nm == "a" else 0.085, 0.03, sd)
        pcs.append(strip("sash_tail" if nm == "a" else "sash_tail_b", "L4_Szarfa", "silk",
                         "sash_tail" if nm == "a" else "sash_short", skirt_w, rows, 0.018, Vector((0, 0, -0.4)),
                         ""))
        pcs += fringe(rows, "fringe_" + nm, "L4_Szarfa", skirt_w, 7)
    k = Vector((0, 0.60, 0.48))
    rows = G.lathe(k - X * 0.13, X, [(0.05, 0.0), (0.105, 0.05), (0.12, 0.13), (0.105, 0.21), (0.05, 0.26)], 10)
    pcs.append(Piece("sash_knot", "L4_Szarfa", "silk", "sash_knot", torso_w, rows=rows, closed=True, uvmode="norm",
                     caps=(k - X * 0.135, k + X * 0.135), inside=k))
    for s in (-1, 1):
        path = [k + Vector((s * x, 0.03 + y, z)) for x, y, z in
                ((0.06, 0, 0.0), (0.20, 0.03, 0.08), (0.36, 0.0, 0.05), (0.40, -0.03, -0.05), (0.24, 0.0, -0.09),
                 (0.08, 0, -0.03))]
        rows = G.tube_rows(path, lambda t: 0.035 + 0.045 * math.sin(math.pi * t), 6, closed_path=False)
        pcs.append(Piece(f"sash_loop_{s}", "L4_Szarfa", "silk", "sash_knot", torso_w, rows=rows, closed=True,
                         uvmode="norm", inside=k + X * s * 0.24, share="loop"))
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# L5 the belt and what hangs on it


def belt_pt(t, out=0.0, z=0.48):
    e = 0.055 if v1b() else 0.0
    x, y = G.se(math.radians(t), 0.785 + e + out, 0.512 + e + out, 2.4)
    return Vector((x, y, z))


def belt():
    pcs, C = [], 30
    h = 0.040 if v1b() else 0.066
    rows = [[], [], [], []]
    for i in range(C):
        t = 90.0 + 360.0 * i / C
        for k, (dr, dz) in enumerate(((-0.018, -h + 0.004), (0.0, -h), (0.0, h), (-0.018, h - 0.004))):
            rows[k].append(belt_pt(t, dr, 0.48 + dz + 0.02 * math.sin(math.radians(t) + 0.4)))
    # the sash's folds stay under the belt; the belt bulges over them
    for r_ in rows:
        for i, q in enumerate(r_):
            if not v1b():
                q += radial(q) * 0.020 * max(ss(0.5, 0.2, abs(q.x - 0.06)) if q.y > 0 else 0.0,
                                             ss(0.30, 0.1, abs(q.x + 0.5)) if q.y < 0 else 0.0)
    pcs.append(Piece("belt", "L5_Pas", "leather", "belt", torso_w, rows=rows, closed=True, inside=Vector((0, 0, 0.48))))
    t = -90.0
    o = Vector((0, -1, 0))
    c = belt_pt(t, 0.018)
    ring = [c + X * x + Z * z for x, z in ((-0.085, -0.085), (0.085, -0.085), (0.10, 0.0), (0.085, 0.085),
                                          (-0.085, 0.085), (-0.10, 0.0))]
    pcs.append(Piece("buckle", "L5_Pas", "metal", "brass_plain", torso_w, rows=G.tube_rows(ring, 0.020, 5),
                     closed=True, uvmode="norm", inside=c))
    pcs.append(Piece("buckle_pin", "L5_Pas", "metal", "brass_plain", torso_w,
                     rows=G.tube_rows([c - X * 0.10 + o * 0.012, c + X * 0.09 + o * 0.020], 0.011, 4,
                                      closed_path=False), closed=True, uvmode="norm", inside=c))
    # the tongue past the buckle, hanging
    pts = [belt_pt(t_, 0.022, z) for t_, z in ((-88, 0.48), (-80, 0.47), (-74, 0.41), (-71, 0.29), (-70, 0.17))]
    rows = [[q - d * 0.040, q + d * 0.040] for q, d in zip(pts, (Z, Z, (Z + X * 0.8).normalized(), X, X))]
    rows[-1] = [pts[-1] - X * 0.022 - Z * 0.02, pts[-1] + X * 0.022 - Z * 0.02]
    for r_ in rows[3:]:
        for q in r_:
            q.y -= 0.02
    pcs.append(strip("belt_tongue", "L5_Pas", "leather", "strap", torso_w, rows, 0.012, Vector((0, 0, 0.4))))
    return pcs


BOOK_T = -47.0


def book():
    """The notebook on its chain at the left front hip: two tooled covers with brass corners, a page block, a spine, a
    strap with a clasp, a violet bookmark hanging out."""
    top = belt_pt(BOOK_T, 0.02, 0.44)
    o = U.outward(-58.0)
    c = on_skirt(BOOK_T, 0.02, 0.115) - Z * 0.06
    wt = K.w_fixed(skirt_w(c))
    rot = G.mat_look(o) @ Matrix.Rotation(math.radians(7.0), 3, "Y")
    W, D, H = 0.31, 0.125, 0.40
    pcs = []

    def at(x, y, z):
        return c + rot @ Vector((x, y, z))
    for nm, y in (("f", -D / 2), ("b", D / 2)):
        v, f = G.rounded_box(at(0, y, 0), (W, 0.026, H), 0.008, rot, 1)
        pcs.append(Piece("book_cover_" + nm, "L5_Pas", "leather", "book_cover", wt, verts=v, faces=f, inside=at(0, y, 0),
                         share="book_cover"))
    v, f = G.prism([(-W / 2 + 0.01, -H / 2 + 0.018), (W / 2 - 0.022, -H / 2 + 0.018), (W / 2 - 0.022, H / 2 - 0.018),
                    (-W / 2 + 0.01, H / 2 - 0.018)], D - 0.02, c, rot)
    pcs.append(Piece("book_pages", "L5_Pas", "paper", "pages", wt, verts=v, faces=f, inside=c))
    rows = []
    for z in (-H / 2, H / 2):
        rows.append([at(-W / 2 + 0.004 - 0.030 * math.sin(math.pi * k / 4), lerp(-D / 2 - 0.013, D / 2 + 0.013, k / 4), z)
                     for k in range(5)])
    pcs.append(Piece("book_spine", "L5_Pas", "leather", "book_spine", wt, rows=rows, closed=False, inside=c))
    q = -D / 2 - 0.016
    for k, (sx, sz) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1))):  # brass corners on the front cover
        a = [(sx * (W / 2 + 0.004), sz * (H / 2 + 0.004)), (sx * (W / 2 - 0.085), sz * (H / 2 + 0.004)),
             (sx * (W / 2 + 0.004), sz * (H / 2 - 0.085))]
        v = [at(x, y, z) for y in (q - 0.006, q + 0.012) for x, z in a]
        f = [(0, 1, 2), (5, 4, 3), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)]
        pcs.append(Piece(f"book_corner_{k}", "L5_Pas", "metal", "brass_plain", wt, verts=v, faces=f,
                         inside=sum(v, Vector()) / 6, share="book_corner"))
    # the clasp strap round the fore edge
    rows = [[at(x, y, z) for z in (-0.028, 0.028)] for x, y in
            ((0.03, q - 0.006), (W / 2 + 0.008, q - 0.006), (W / 2 + 0.010, D / 2 + 0.02), (0.03, D / 2 + 0.022))]
    pcs.append(strip("book_strap", "L5_Pas", "leather", "strap", wt, rows, 0.008, c))
    pcs.append(stud("book_stud", at(0.045, q - 0.012, 0), rot @ Vector((0, -1, 0)), 0.030, "L5_Pas", wt))
    # the bookmark
    rows = [[at(x + dx, -0.01 - 0.012 * abs(dx) / 0.034, z) for dx in (-0.034, 0.0, 0.034)] for x, z in
            ((0.036, -H / 2 - 0.155), (0.042, -H / 2 - 0.07), (0.035, -H / 2 + 0.03))]
    rows[0][1].z += 0.055  # a swallowtail
    pcs.append(strip("bookmark", "L5_Pas", "silk", "bookmark", wt, rows, 0.008, c + o * -0.3))
    # the chain from the belt to the book's upper corners
    ring = [top + rot @ Vector((math.cos(a) * 0.045, -0.02, math.sin(a) * 0.045)) for a in
            [2 * math.pi * k / 8 for k in range(8)]]
    pcs.append(Piece("book_ring", "L5_Pas", "metal", "brass_plain", torso_w, rows=G.tube_rows(ring, 0.013, 4),
                     closed=True, uvmode="norm", inside=top))
    e = at(0.0, -0.01, H / 2 + 0.01)
    s0 = top + rot @ Vector((0, -0.03, -0.05))
    pcs += K.chain_links(s0, e, o * 0.05 + X * 0.03, 0.075, "chain", "L5_Pas", wt, 0.012)
    return pcs


def vials():
    pcs = []
    for k, (t, sty, h) in enumerate(((-106.0, "vial_a", 0.0), (-116.0, "vial_b", -0.02))):
        o = U.outward(t)
        base = on_skirt(t, 0.22, 0.075) + Z * h - Z * 0.09
        wt = K.w_fixed(skirt_w(base + Z * 0.1))
        prof = [(0.036, 0.0), (0.054, 0.018), (0.056, 0.13), (0.030, 0.165), (0.030, 0.185), (0.040, 0.190),
                (0.040, 0.225)]
        pcs.append(Piece(f"vial_{k}", "L5_Pas", "glass", sty, wt, rows=G.lathe(base, Z, prof, 8), closed=True,
                         uvmode="norm", caps=(base - Z * 0.004, base + Z * 0.232), inside=base + Z * 0.1))
        rows = G.lathe(base + Z * 0.075, Z, [(0.060, 0.0), (0.066, 0.006), (0.066, 0.044), (0.060, 0.050)], 8)
        pcs.append(Piece(f"vial_band_{k}", "L5_Pas", "leather", "strap", wt, rows=rows, closed=True, uvmode="norm",
                         inside=base + Z * 0.1, share="vial_band"))
        b = belt_pt(t, 0.012, 0.50)
        s = Z.cross(o).normalized() * 0.022
        lo = base + Z * 0.10 - o * 0.058
        rows = [[lo - s, lo + s], [lo.lerp(b, 0.5) + o * 0.02 - s, lo.lerp(b, 0.5) + o * 0.02 + s], [b - s, b + s]]
        pcs.append(strip(f"vial_strap_{k}", "L5_Pas", "leather", "strap", wt, rows, 0.008, Vector((0, 0, 0.3))))
    return pcs


def chalk():
    """A stick of chalk in a leather loop at the belt, left of the buckle."""
    t = -65.0
    o = U.outward(t)
    c = belt_pt(t, 0.045, 0.47)
    d = (Z + Z.cross(o) * -0.25).normalized()
    p0 = c - d * 0.13
    rows = G.lathe(p0, d, [(0.022, 0.0), (0.028, 0.01), (0.028, 0.23), (0.018, 0.245)], 7)
    pcs = [Piece("chalk", "L5_Pas", "paper", "chalk", torso_w, rows=rows, closed=True, uvmode="norm",
                 caps=(p0, p0 + d * 0.25), inside=c)]
    rows = G.lathe(c - d * 0.035, d, [(0.034, 0.0), (0.040, 0.006), (0.040, 0.062), (0.034, 0.068)], 7)
    pcs.append(Piece("chalk_loop", "L5_Pas", "leather", "strap", torso_w, rows=rows, closed=True, uvmode="norm",
                     inside=c))
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# styles


def styles():
    th = BRASS
    cap = U.lay_highlight_cap(0.90)
    st = {}
    cloth = dict(weave=0.04, slub=0.05, mottle=0.08, relief=0.5, ridge=0.5)
    dust = U.lay_ash_dust(0.12, 11, 0.12, "#6A3A36")
    # graphite
    st["tunic"] = dict(cloth, col=GRAPH, density=0.7, layers=[
        U.lay_linen_folds(0.26, 0.08), U.lay_band("top", 0.05, LINEN, LINEN_D, motif="dots", motif_col=LINEN_D,
                                                  lines=1, spacing=1, offset=0.03),
        U.lay_lacing(0.78, 1.38, 0.08, LINEN_D, n=6, cord=0.012, eyelet=BRASS), cap])
    st["tunic_front"] = dict(cloth, col=GRAPH, fold_amount=0.4, layers=[
        lay_grade(GRAPH_L, 0.25, 1.25), U.lay_linen_folds(0.22, 0.09), U.lay_sewn_seams((0.0,), 0.72, 1.16),
        U.lay_creases(5, 0.4, 13, 0.12),
        U.lay_band("bottom", 0.16, GRAPH_D, th, motif="diamonds", motif_col=th, spacing=0.17, offset=0.035,
                   motif_size=0.30, lines=2),
        lay_chalk([(-0.16, 1.18, 0.05, 0.35), (0.10, 0.95, 0.04, 0.25)]), U.lay_hem_wear(0.4, 0.10, 15), cap])
    st["trousers"] = dict(cloth, col=GRAPH_D, diag=True, density=0.7, layers=[
        U.lay_sewn_seams((0.0,), 0.75, 1.15), U.lay_creases(4, 0.4, 17, 0.12)])
    st["sleeve_in"] = dict(cloth, col=GRAPH, density=1.0, layers=[
        U.lay_linen_folds(0.10, 0.08), U.lay_creases(6, 0.5, 19, 0.14),
        U.lay_band("bottom", 0.17, LINEN, LINEN_D, motif="dots", motif_col=LINEN_D, lines=1, spacing=1),
        U.lay_ink(6, 0.15, 21, (0.018, 0.045), alpha=(190, 235)), cap])
    # wine
    edge = [U.lay_band("edges", 0.062, WINE_D, th, motif="dots", motif_col=th, spacing=0.09, motif_size=0.20, lines=2)]
    if v5():  # the split's piping reads from the player's camera
        edge = [U.lay_band("edges", 0.066, "#6E2A2C", "#D9C48A", motif="dots", motif_col="#D9C48A", spacing=0.09,
                           motif_size=0.24, lines=2)]
    st["robe_body"] = dict(cloth, col=WINE, fold_amount=0.2, layers=[
        U.lay_linen_folds(0.34, 0.06), dust, U.lay_sewn_seams((-0.48, 0.0, 0.48), 0.72, 1.16),
        lay_yoke(), U.lay_side_fold((-0.48, 0.48), top_frac=0.24), U.lay_creases(6, 0.3, 23, 0.14),
        U.lay_band_shadows([], edges=0.06), cap])
    st["robe_skirt"] = dict(cloth, col=WINE, fold_amount=0.32, layers=[
        U.lay_linen_folds(0.36, 0.08), dust, U.lay_sewn_seams((-0.66, -0.36, 0.36, 0.66), 0.74, 1.14),
        U.lay_creases(10, 0.5, 25, 0.16),
        U.lay_band("bottom", 0.13, WINE_D, th, motif="dots", motif_col=WINE_D, spacing=0.5, offset=0.03,
                   motif_size=0.05),
        lay_hem_marks(0.095, 0.21),
        U.lay_patch(-1.05, 0.52, 0.20, 0.17, "#6B3A34", 27, 8.0, LINEN),
        lay_chalk([(1.55, 1.70, 0.07, 0.30), (1.62, 1.55, 0.05, 0.22)]),
        U.lay_hem_wear(0.5, 0.13, 29), U.lay_frayed(31, 0.03)] + edge + [
        U.lay_band_shadows([(0.03, 0.16)], edges=0.06), cap])
    st["lining"] = dict(col=WINE_D, weave=0.03, slub=0.0, mottle=0.08, fold_amount=0.2, edge_light=0.0, layers=[])
    st["sleeve"] = dict(cloth, col=WINE, fold_amount=0.26, density=0.85, layers=[
        U.lay_linen_folds(0.24, 0.08), dust, U.lay_sewn_seams((0.0,), 0.74, 1.14), U.lay_creases(6, 0.4, 33, 0.14),
        cap])
    st["bell"] = dict(cloth, col=WINE, fold_amount=0.32, layers=[
        U.lay_linen_folds(0.24, 0.08), dust, U.lay_sewn_seams((0.0,), 0.74, 1.14), U.lay_creases(5, 0.5, 35, 0.14),
        cap])
    st["bell_in"] = dict(col=VIOLET, weave=0.03, slub=0.0, mottle=0.07, fold_amount=0.3, edge_light=0.0, layers=[
        U.lay_linen_folds(0.2, 0.08)])
    st["cuff"] = dict(cloth, col="#4C4176", fold_amount=0.3, layers=[
        lay_rows([0.030], th, 0.012, VIOLET_D), U.lay_band("top", 0.016, th, th, motif="dots", motif_col=th, lines=0,
                                                           spacing=1),
        lay_hem_marks(0.075, 0.16, BRASS_L, 0.026), U.lay_ink(8, 0.13, 37, (0.016, 0.045), alpha=(200, 240)), cap])
    st["welt"] = dict(cloth, col=WINE_D, layers=[lay_rows([0.022, 0.088], th, 0.010)])
    st["wing"] = dict(cloth, col=WINE_L, fold_amount=0.26, layers=[
        U.lay_linen_folds(0.20, 0.08), U.lay_creases(6, 0.4, 39, 0.12), U.lay_sewn_seams((-0.5, 0.0, 0.5), 0.72, 1.16),
        U.lay_band("bottom", 0.07, WINE_D, th, motif="dots", motif_col=th, spacing=0.07, offset=0.012, motif_size=0.20,
                   lines=2), U.lay_hem_wear(0.2, 0.08, 41), cap])
    st["lapel"] = dict(cloth, col=WINE_D, layers=[
        U.lay_ash_dust(0.10, 43, 0.2, WINE), U.lay_band("edges", 0.007, BRASS_D, BRASS_D, motif="dots",
                                                        motif_col=BRASS_D, lines=0, spacing=1, offset=0.024),
        U.lay_sewn_seams((0.0,), 0.86, 1.1), cap])
    st["collar"] = dict(cloth, col=WINE_L, density=1.1, layers=[
        lay_quilt(16), U.lay_ash_dust(0.12, 45, 0.2, "#8A4440"),
        U.lay_band("top", 0.060, WINE_D, th, motif="dots", motif_col=th, spacing=0.085, motif_size=0.20, lines=2),
        U.lay_band("edges", 0.050, WINE_D, th, motif="dots", motif_col=th, spacing=0.085, motif_size=0.20, lines=1),
        U.lay_band_shadows([], edges=0.05), cap])
    st["collar_in"] = dict(cloth, col=VIOLET, edge_light=0.1, layers=[
        lay_quilt(16), U.lay_band("top", 0.018, th, th, motif="dots", motif_col=th, lines=0, spacing=1, offset=0.03)])
    # blue
    silk = dict(weave=0.025, slub=0.03, mottle=0.06, relief=0.5, ridge=0.5, fold_amount=0.0)
    hem = [U.lay_band("edges", 0.030, BLUE_D, THREAD, motif="dots", motif_col=BLUE_D, lines=1, spacing=1)]
    st["sash"] = dict(silk, col=BLUE, density=1.1, layers=[
        lay_silk_folds(5, 0.26, 47, 0.80), lay_gather(2, 0.75, 0.80), lay_gather(2, 0.50, 0.60, True),
        U.lay_creases(9, 0.5, 48, 0.10)] + hem + [cap])
    end = 0.80
    st["sash_tail"] = dict(silk, col=BLUE, density=1.15, layers=[
        lay_silk_folds(4, 0.20, 49, 0.75), lay_gather(3, 0.50, 0.50, True), U.lay_creases(5, 0.3, 50, 0.08)] + hem + [
        lay_field(0.03, end, BLUE_D, 0.62), lay_rows([0.05, 0.09, end - 0.06, end - 0.02], THREAD, 0.014, "#22344F"),
        lay_runes([(0.0, 0.42, 0.235, 5), (0.0, 0.42, 0.075, 2), (-0.265, 0.42, 0.115, 1), (0.265, 0.42, 0.115, 3)]),
        lay_runes([(0.0, 1.02, 0.125, 0), (0.0, 1.32, 0.095, 4), (0.0, 1.55, 0.07, 1)]),
        U.lay_hem_wear(0.25, 0.07, 51), cap])
    st["sash_short"] = dict(silk, col=BLUE, density=1.1, layers=[
        lay_silk_folds(3, 0.16, 53, 0.70), lay_gather(2, 0.52, 0.80, True)] + hem + [
        lay_rows([0.05, 0.27], THREAD, 0.013, "#22344F"),
        lay_runes([(-0.11, 0.16, 0.066, 1), (0.0, 0.16, 0.066, 0), (0.11, 0.16, 0.066, 4)]), cap])
    st["sash_wrap"] = dict(silk, col=BLUE, layers=[lay_wrap_folds(55), U.lay_creases(12, 0.6, 56, 0.12), cap])
    st["sash_knot"] = dict(silk, col=BLUE, layers=[U.lay_linen_folds(0.07, 0.16)])
    st["fringe"] = dict(col=THREAD, weave=0.0, slub=0.0, mottle=0.08, layers=[U.lay_lines_v(0.02, BRASS_D, 0.005)])
    st["bookmark"] = dict(silk, col="#75689F", density=1.6, layers=[
        U.lay_band("edges", 0.008, THREAD, THREAD, motif="dots", motif_col=THREAD, lines=0, spacing=1)])
    # leather, metal, small things
    st["cord"] = dict(kind="brass", col=BRASS_L, patina=0.05)
    st["brass"] = dict(kind="brass", col=BRASS, patina=0.18)
    st["brass_plain"] = dict(kind="brass", col=BRASS_L, patina=0.12)
    st["pin"] = dict(kind="brass", col=BRASS, patina=0.12, density=1.6, engrave=engrave_pin)
    st["belt"] = dict(kind="leather", col=LEATHER_L, stitch_rows=(0.03, 0.115), layers=[U.lay_scuffs(0.12, 57)])
    st["strap"] = dict(kind="leather", col=LEATHER, stitch_rows=None, layers=[U.lay_scuffs(0.10, 59)])
    st["book_cover"] = dict(kind="leather", col="#4A3550", stitch_rows=None, density=1.7, layers=[
        U.lay_scuffs(0.14, 61, "#7A6680"), lay_book_cover()])
    st["book_spine"] = dict(kind="leather", col="#4A3550", stitch_rows=None, layers=[
        lay_rows([0.08, 0.20, 0.32], BRASS, 0.016)])
    st["pages"] = dict(col="#D8CCA8", weave=0.0, slub=0.0, mottle=0.06, layers=[lay_pages()])
    st["vial_a"] = dict(kind="vial", liquid="#4E8FC4", glass="#A9BCC4", cap="#7A5636", density=1.5)
    st["vial_b"] = dict(kind="vial", liquid="#8A6BB8", glass="#B4AFC4", cap="#7A5636", density=1.5)
    st["chalk"] = dict(col="#DDD8CC", weave=0.0, slub=0.0, mottle=0.06, density=1.2, layers=[U.lay_highlight_cap(0.88)])
    st["boot"] = dict(kind="leather", col=LEATHER, stitch_rows=None, layers=[U.lay_scuffs(0.14, 79)])
    st["boot_shaft"] = dict(col=LEATHER, weave=0.0, slub=0.0, mottle=0.10, relief=0.4, layers=[
        U.lay_scuffs(0.12, 81), U.lay_creases(4, 0.25, 83, 0.12),
        U.lay_lacing(0.04, 0.62, 0.10, LINEN_D, n=6, eyelet=BRASS, cord=0.012), U.lay_sewn_seams((-0.35, 0.35), 0.72, 1.12)])
    st["boot_cuff"] = dict(kind="leather", col=LEATHER_L, stitch_rows=None, layers=[U.lay_scuffs(0.12, 85)])
    st["lace"] = dict(col=LINEN_D, weave=0.0, slub=0.0, mottle=0.05, layers=[])
    return st


def lay_yoke():
    """The back yoke: a curved piped seam under the shoulders, small pleats released below it."""
    def f(cv):
        def curve(su):
            return cv.H * 0.60 - 0.10 * np.cos(np.clip(su / 0.85, -1, 1) * math.pi / 2)
        d = cv.sv - curve(cv.su)
        m = np.abs(cv.su) < 0.95
        cv.mul(np.where(m & (d > 0), 0.90, 1.0) * (1 - 0.35 * m * np.exp(-(d / 0.020) ** 2)))
        below = np.clip(-d / 0.55, 0, 1)
        pl = np.exp(-(((cv.su * 5.0 + 0.5) % 1.0 - 0.5) / 0.10) ** 2) * (1 - below) * (d < 0) * m
        cv.mul(1 - 0.22 * pl)

        def draw(dr):
            pts = [cv.px(x, float(curve(x)) + 0.012) for x in np.linspace(-0.95, 0.95, 60)]
            dr.line(pts, fill=P.rgb8(P.hexf(BRASS_D)), width=max(2, int(0.012 * cv.ppu)))
        cv.overlay(draw, relief=0.6)
    return f


def lay_field(sv0, sv1, col, a):
    """A darker embroidery ground on a strip between two heights."""
    def f(cv):
        k = ((cv.sv > sv0) & (cv.sv < sv1)).astype(np.float32) * a
        cv.img = cv.img * (1 - k[..., None]) + P.hexf(col) * (0.9 + 0.1 * cv.img / np.maximum(P.hexf(BLUE), 1e-3)) \
            * k[..., None]
    return f


def lay_hem_marks(sv, spacing, col=BRASS, r=0.030):
    """A humble hem embroidery: small runes and crosses in turn, by hand (uneven)."""
    def f(cv):
        rnd = random.Random(5)
        half = cv.half_at(sv)
        n = int(2 * half / spacing)
        c = P.rgb8(P.hexf(col))

        def draw(d):
            for k in range(n):
                x, y = cv.px(-half + (k + 0.5) * 2 * half / n, sv + rnd.uniform(-0.004, 0.004))
                P.rune(d, x, y, r * cv.ppu, c, (k * 7 + 3) % 6)
        cv.overlay(draw, relief=0.6)
    return f


def lay_wrap_folds(seed):
    """Folds round the wrapped sash: long shallow diagonal valleys."""
    def f(cv):
        r = random.Random(seed)
        k = np.zeros_like(cv.V)
        for q in range(9):
            c = r.uniform(0, 1) + 0.10 * np.sin(cv.su * 2 * math.pi / cv.W * r.choice((1, 2)) + r.uniform(0, 6))
            k -= np.exp(-((cv.V - c) / 0.035) ** 2)
            k += 0.7 * np.exp(-((cv.V - c - 0.06) / 0.04) ** 2)
        cv.mul(1 + 0.20 * k)
        P.edge_light(cv, 0.1, 0.03)
    return f


def lay_pages():
    def f(cv):
        cv.mul(1 + 0.10 * np.sin(cv.su * 2 * math.pi / 0.012) * (np.abs(cv.U - 0.17) < 0.5))
    return f


# ---------------------------------------------------------------------------------------------------------------
# assembly


def fit(body, pcs):
    """Pushes the garments out of the body in the rest, walk and run poses."""
    al = {p.name: p for p in pcs}

    def push(name, parts, d, **kw):
        fr = K.pose_frames(body, parts)
        n = K.push_out_body(al[name].rows, fr, al[name].weights, d, **kw)
        al[name].measure()
        print(f"  {name}: points moved {n}")
    for sd, sx in (("Left", 1.0), ("Right", -1.0)):
        push("sleeve_" + sd, ("UpperTorso", sd + "UpperArm"), Vector((sx, 0, 0)))
        push("sleeve_in_" + sd, (sd + "UpperArm", sd + "LowerArm", sd + "Hand"),
             lambda q, sx=sx: Vector((q.x - sx * 0.96, q.y + 0.01, 0)).normalized(), reach=0.08, tol=0.01)
        push("trousers_" + sd, ("LowerTorso", sd + "UpperLeg", sd + "LowerLeg"),
             lambda q, sx=sx: Vector((q.x - sx * 0.34, q.y, 0)).normalized(), reach=0.12, tol=0.01)
    for n in ("tunic_body", "robe_body"):
        push(n, ("UpperTorso", "LeftUpperArm", "RightUpperArm"),
             lambda q: Vector((-math.copysign(1, q.x), 0, 0)), reach=0.16, tol=0.01)
    legs = ("LowerTorso", "LeftUpperLeg", "RightUpperLeg", "LeftLowerLeg", "RightLowerLeg")
    push("tunic_front", legs, radial, reach=0.2, tol=0.008)
    sk = al["robe_skirt"]  # its lining (0.024 inside) has to clear the legs too
    sk.rows = [[q - radial(q) * 0.034 for q in row] for row in sk.rows]
    push("robe_skirt", legs, radial, reach=0.2, tol=0.004)
    sk.rows = [[q + radial(q) * 0.034 for q in row] for row in sk.rows]
    sk.measure()


def outfit(body):
    K.CFG["glow"], K.CFG["neon"] = [], []
    hb = K.head_bvh(body)
    un, ro = under(), robe()
    fit(body, un + ro)
    al = {p.name: p for p in un + ro}
    la = lapels(al["robe_body"])
    # nothing of the tunic may stand out of the robe's body
    cloth = [al["robe_body"], al["tunic_body"], al["wing_Left"], al["wing_Right"], al["robe_skirt"]] + la
    sash = sash_waist() if v1b() else sash_shoulder(cloth, al["robe_skirt"])
    under_collar = [al["robe_body"]] + la + [p for p in sash if p.name == "sash_main"]
    pcs = un + ro + la + collar(hb, under_collar) + sash
    pcs += belt() + book() + vials() + chalk()
    pcs += [p for p in U.boots() if not p.name.startswith("lace_")]
    return pcs


TITLES = {"v1a": "Adept v1a - szarfa przez lewy bark i plecy do lydek, kolnierz z wcieciem z tylu",
          "v1b": "Adept v1b - szarfa owinieta w pasie, wezel i dwa konce z tylu, kolnierz pelny",
          "v5": "Adept v5 - nizszy tyl kolnierza pod wlosy, zaokraglone rogi tuniki, jasniejsza lamowka rozciecia",
          "v4": "Adept v4 - kolnierz jednym lukiem wpuszczony w szate, wezsze rozciecie, szarfa ugieta w biegu"}


def build_variant(variant, templates, out, render=True, fast=False, check=True):
    """U.build_variant's pipeline (atlas, layers, AO, GLB, clipping check, renders) for this outfit."""
    global VARIANT
    VARIANT = variant
    G.ROW_UNIFORM = True
    lclib.clear()
    body = cialo_b.build(templates)
    pcs = outfit(body)
    if not v1b():
        add_sash_bone(body)
    sty = styles()
    K.SLOT_PROPS["silk"] = (0.62, 0.0, 0.0, 0.0)
    K.SLOT_PROPS["thread"] = (0.6, 0.15, 0.0, 0.0)
    K.CFG.update({"bg": WINE_D, "shadow_prefixes": ("chain_", "pin", "collar_stud", "book_c", "vial_", "chalk", "buckle"),
                  "shadow_rims": (), "receivers": ("L1_Spodnia", "L2_Szata", "L4_Szarfa"),
                  "title_roblox": f"Adept {variant} - tylko mapy Roblox (kolor, normal, MR): bez emisji, bez sheen"})
    for p in pcs:
        p.dens = sty[p.style].get("density", 1.0)
        if p.kind == "grid" and p.uvmode == "norm" and p.H > 4 * p.W:
            p.dens *= 0.4
    density = G.pack(pcs, ATLAS, mode="guillotine", pad=4, fill=0.05)
    print(f"[{variant}] pieces {len(pcs)}  texel density {density:.1f} px/stud")
    albedo, height = K.paint_atlas(pcs, sty, density)
    mx = albedo.max(axis=2, keepdims=True)
    albedo = albedo * np.where(mx > 0.92, (0.92 + (mx - 0.92) * 0.3) / np.maximum(mx, 1e-4), 1.0)
    atlas_img = K.to_image(f"bm_{variant}_albedo", albedo)
    ao_img = bpy.data.images.new(f"bm_{variant}_ao", ATLAS, ATLAS, alpha=False, float_buffer=False)
    ao_img.colorspace_settings.name = "Non-Color"
    layers = {}
    for p in pcs:
        layers.setdefault(p.layer, []).append(p)
    mr_img = bpy.data.images.new("bm_mrtmp", K.PROP_SIZE, K.PROP_SIZE, alpha=False)
    em_img = bpy.data.images.new("bm_emtmp", K.PROP_SIZE, K.PROP_SIZE, alpha=False)  # black: no emission
    os.makedirs(out, exist_ok=True)
    npath = os.path.join(out, f"{variant}_normal.png")
    Image.fromarray((np.clip(K.normal_map(height), 0, 1) * 255).astype(np.uint8), "RGB").save(npath)
    nrm_img = bpy.data.images.load(npath)
    nrm_img.colorspace_settings.name = "Non-Color"
    mats = K.make_layer_materials(sorted(layers), atlas_img, mr_img, em_img, ao_img, nrm_img)
    objs, tris = [], {}
    for lname in sorted(layers):
        ob, t = G.make_object(lname, layers[lname], ATLAS, K.SLOTS, [mats[lname]], body.arm)
        objs.append(ob)
        tris[lname] = t
    total = sum(tris.values())
    print(f"[{variant}] triangles per layer {tris}  total {total}")
    mr, _ = K.property_maps(pcs, objs)
    mrpath = os.path.join(out, f"{variant}_mr.png")
    Image.fromarray((mr * 255).astype(np.uint8), "RGB").save(mrpath)
    for m in mats.values():
        for n in m.node_tree.nodes:
            if n.type == "TEX_IMAGE" and n.image is mr_img:
                n.image = bpy.data.images.load(mrpath)
                n.image.colorspace_settings.name = "Non-Color"
    clip = K.check_clipping(body, objs) if check else {}
    sash_over = check_sash(body, objs) if check and not v1b() else {}
    K.bake_ao(objs, ao_img, 12 if fast else 32)
    ao = np.clip(K.read_image(ao_img)[..., 0], 0, 1)
    shade = 0.62 + 0.38 * K.blur(ao, 1.6) ** 0.9
    soft = K.blur(ao, 6.0)
    for p in pcs:  # the violet lining is meant to be seen: a lighter AO
        if p.style in WINE_STYLES:  # wool scatters: shallow, wide AO (no black smears in the folds)
            x, y, w, h = [int(v) for v in p.rect]
            sl = (slice(max(0, y - 4), y + h + 4), slice(max(0, x - 4), x + w + 4))
            shade[sl] = 0.80 + 0.20 * soft[sl]
        if p.double and p.double.get("style") in ("bell_in", "collar_in") and p.rect_in is not None:
            x, y, w, h = [int(v) for v in p.rect_in]
            sl = (slice(max(0, y - 4), y + h + 4), slice(max(0, x - 4), x + w + 4))
            shade[sl] = 0.76 + 0.24 * K.blur(ao, 3.0)[sl]
    final = albedo * shade[..., None]
    final = final * (1 - K.contact_shadows(pcs, objs, density))[..., None]
    floor = P.hexf(WINE_FLOOR)
    for p in pcs:  # the wine cloth's soft floor
        if p.style in WINE_STYLES:
            x, y, w, h = [int(v) for v in p.rect]
            sl = (slice(max(0, y - 4), y + h + 4), slice(max(0, x - 4), x + w + 4))
            lum, f0 = final[sl].mean(axis=2, keepdims=True), floor.mean()
            up = (np.maximum(lum, 1e-3) ** 6 + f0 ** 6) ** (1 / 6)
            final[sl] = final[sl] + floor * (up - lum) / f0
    apath = os.path.join(out, f"{variant}_atlas.png")
    Image.fromarray((np.clip(final, 0, 1) * 255).astype(np.uint8), "RGB").save(apath)
    atlas = bpy.data.images.load(apath)
    for m in mats.values():
        for n in list(m.node_tree.nodes):
            if n.type == "TEX_IMAGE" and n.image is atlas_img:
                n.image = atlas
            elif n.type == "TEX_IMAGE" and n.image is ao_img:
                m.node_tree.nodes.remove(n)
    glb = os.path.join(out, f"{variant}_baza_mag.glb")  # without the template head (the repo is public)
    bpy.ops.object.select_all(action="DESELECT")
    for ob in [o_ for n, o_ in body.parts.items() if n != "Head"] + objs + [body.arm]:
        ob.select_set(True)
    bpy.ops.export_scene.gltf(filepath=glb, export_format="GLB", use_selection=True, export_animations=False)
    rects = {r_ for p in pcs for r_ in (p.rect, p.rect_in if p.double else None) if r_ is not None}
    r = {"tris": tris, "total": total, "density": density, "pieces": [p.name for p in pcs],
         "atlas_use": round(sum(q[2] * q[3] for q in rects) / float(ATLAS * ATLAS), 3),
         "widths": K.silhouette_widths(objs), "widths_trunk": U.trunk_widths(objs), "clip": clip, "sash": sash_over}
    if render:
        K.sheet_render(body, out, f"{variant}_widoki.png", TITLES[variant])
        if os.environ.get("MS_SHEET_ONLY"):  # a quick look while iterating
            return r
        K.closeup_render(out, f"{variant}_zblizenie.png")
        K.closeup_render(out, f"{variant}_zblizenie_tyl.png", 155.0, Vector((0, 0.2, 0.55)), 9.0)
        K.player_render(body, out, f"{variant}_kamera_gracza.png", 180.0 - 12.0,
                        "kamera gracza: zza plecow, 35 st., 35 studow, chod")
        K.player_render(body, out, f"{variant}_kamera_przod.png", -30.0,
                        "kamera gracza: z przodu, 35 st., 35 studow, chod")
        K.roblox_render(body, out, mats, f"{variant}_roblox_mapy.png")
    return r


def measurements(variant, r):
    by = {pose: sum(v for k, v in r["clip"].items() if k[0] == pose) for pose in ("rest", "walk", "run")}
    return {
        "rzecz": "postac.baza_mag", "wersja": variant, "cialo": "postac.cialo_b v3",
        "trojkaty_warstwy": r["tris"], "trojkaty_razem": r["total"], "limity": {"stroj": 12000, "warstwa": 4000},
        "w_limicie": r["total"] <= 12000 and max(r["tris"].values()) <= 4000,
        "materialy": {"welna winna": [WINE, WINE_D, WINE_L], "welna grafitowa": [GRAPH, GRAPH_D],
                      "jedwab blekitny (szarfa)": [BLUE, BLUE_D], "podszewka fioletowa": VIOLET, "mosiadz": BRASS,
                      "skora": [LEATHER, LEATHER_L], "len (mankiety)": LINEN},
        "akcesoria": ["ksiega na lancuszku", "zakladka", "fiolka x2", "kreda w petelce", "przypinka adepta",
                      "pas z klamra i jezykiem", "fredzle szarfy", "guzy kolnierza", "lata", "plamy atramentu"],
        "neon": "brak", "pointlight": "brak",
        "tekstury": {"atlas": 1024, "normal": 1024, "mr": 512, "wykorzystanie_atlasu": r["atlas_use"]},
        "szerokosci_studs": r["widths"], "szerokosci_bez_rak_studs": r["widths_trunk"],
        "gestosc_tekseli_px_na_stud": round(r["density"], 1),
        "przebicia_wierzcholki": {**by, "elementy": {":".join(k): v for k, v in
                                                     sorted(r["clip"].items(), key=lambda kv: -kv[1])}},
        "szarfa_koniec": {"kosci": [{"nazwa": n, "zawias": h, "rodzic": q, "wychylenie_st": w}
                                    for n, h, q, w in SASH_BONES], "zakryte_punkty": r["sash"]}}


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--templates", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--variant", default="v5")
    ap.add_argument("--no-render", action="store_true")
    ap.add_argument("--no-check", action="store_true")
    ap.add_argument("--fast", action="store_true")
    a = ap.parse_args()
    for v in ("v1a", "v1b") if a.variant == "both" else (a.variant,):
        r = build_variant(v, a.templates.rstrip("/") + "/", a.out, not a.no_render, a.fast, not a.no_check)
        with open(os.path.join(a.out, f"{v}_pomiary.json"), "w", encoding="utf-8") as fh:
            json.dump(measurements(v, r), fh, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
