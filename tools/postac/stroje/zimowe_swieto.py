"""Outfit "Zimowe Święto" (postac.zimowe_swieto): the common winter-feast outfit (every class), on body B v3.

Signature: a wide wool cloak with a thick spruce garland worn on it on a slant, reaching past the outline (from the
left shoulder over the back, off the right edge above the hem), with cones, rowan berries, brass bells and a few warm
lights. A serious cool-dusk winter feast, not a Santa costume: no red + white fur.

Layers (one 1024 atlas): L1_Spodnia (shirt, trousers), L2_Kaftan (quilted coat), L3_Plaszcz (cloak, fur collar and
the WHOLE garland: it lies on the cloak, so it is in the cloak's layer and scales with it), L4_Pas (belt, bells, pouch,
wooden star), L5_Szal (knitted scarf, brooch), L6_Rekawice (mittens with fur cuffs), L7_Buty (felt boots).

Versions: v1a oat cloak, garland on a slant from the left shoulder to the right hem; v1b dusk-blue cloak, garland as a
swag over both shoulders with an end down the left edge; v2.. (default) see WPISY.md.

CLI: /tmp/bpyenv/bin/python -I tools/postac/stroje/zimowe_swieto.py --templates DIR --out DIR [--variant V]
     [--no-render] [--fast] [--dye owies|zmierzch|jarzebina|szron] [--dye-sheet]
The kit (geometry, painter, renders, clipping) is uczen_akademii's, imported.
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
from mathutils import Vector  # noqa: E402

import numpy as np  # noqa: E402
from PIL import Image, ImageDraw, ImageFilter  # noqa: E402

import cialo_b  # noqa: E402
import lclib  # noqa: E402
import uczen_akademii as U  # noqa: E402
import najemnik_polnocy_paint as NP  # noqa: E402
from uczen_akademii import G, K, P, Piece, X, Y, Z, ss, interp, lerp  # noqa: E402,F401

ATLAS = K.ATLAS
VARIANT = "v5"
LAST = "v5"
DYE = None

OAT, OAT_D, OAT_L = "#B9AA8C", "#8C7C60", "#D6CAAF"
PETROL, PETROL_D, PETROL_L = "#2F4652", "#1E2F38", "#47626F"
ROWAN = "#93382A"
OCHRE, OCHRE_D = "#B07A35", "#7F5424"
SPRUCE, SPRUCE_D, SPRUCE_L = "#34502F", "#18281A", "#6B8455"
LEATHER, LEATHER_L = "#3E2C20", "#5E4330"
BRASS, BRASS_L = "#B08A4A", "#C9A361"
# main, dark trim, light thread: the 4 dyes of the main colour (the cloak)
DYES = {"owies": (OAT, OAT_D, OAT_L), "zmierzch": ("#3A5262", "#22333F", "#9DB0B8"),
        "jarzebina": ("#6E3438", "#43202A", "#C9A08A"), "szron": ("#94979A", "#50565B", "#D6DADB")}


def early():
    return VARIANT in ("v1a", "v1b")


def swag():
    return VARIANT == "v1b"


def dye():
    return DYES[DYE or ("zmierzch" if swag() else "owies")]


# ---------------------------------------------------------------------------------------------------------------
# flat sprays with their own UVs (fir sprigs, fur locks): the kit's solids are box-projected

_box_solid = G.build_solid


def _build_solid(p, size, slot_index):
    uvs = getattr(p, "own_uv", None)
    if uvs is None:
        return _box_solid(p, size, slot_index)
    return (list(p.verts), list(p.faces), [[G._uv(p.rect, u, v, size) for u, v in f] for f in uvs],
            [slot_index[p.slot]] * len(p.faces))


G.build_solid = _build_solid


def spray(base, d, face, ln, wd, teeth, rnd, name, layer, style, wt, slot="linen", bend=0.0, tent=0.30):
    """A spruce twig along d (its face towards `face`): a tent-shaped spine and `teeth` narrow needle clusters each
    side, every one a thin triangle cut down to the twig, uneven in length and angle, and a pointed tip.
    One-sided: teeth * 2 + 1 triangles; wd is the half width over the needle tips."""
    d = d.normalized()
    side = d.cross(face).normalized()
    up = side.cross(d).normalized()
    if up.dot(face) < 0:
        up, side = -up, -side
    verts, uv = [], []

    def at(s, x, h):
        q = base + d * (ln * s) + side * x + up * (h + bend * ln * s * s)
        verts.append(q)
        uv.append((min(1, max(0, 0.5 + x / (2.3 * wd))), min(1, max(0, s / 1.12))))
        return len(verts) - 1
    faces, fuv = [], []

    def tri(*f):
        if G.face_normal(verts, f).dot(up) < 0:
            f = tuple(reversed(f))
        faces.append(f)
        fuv.append([uv[i] for i in f])
    step = 0.86 / teeth
    for sd in (1, -1):
        for k in range(teeth):
            s0 = step * (k + (0.0 if sd > 0 else 0.45))
            w = wd * (1.0 - 0.62 * (k / teeth) ** 1.5) * rnd.uniform(0.62, 1.12) * (0.8 if k == 0 else 1.0)
            h = tent * wd * (1 - 0.5 * s0)
            lo, hi = at(max(0, s0 - step * 0.4), -sd * 0.05 * wd, h), at(s0 + step * 1.15, -sd * 0.05 * wd, h)
            tri(lo, at(s0 + step * 0.6 + 1.0 * w / ln + rnd.uniform(0.0, 0.05), sd * w, h * 0.1), hi)
    tri(at(0.70, -0.20 * wd, tent * wd * 0.6), at(0.70, 0.20 * wd, tent * wd * 0.6), at(1.10, 0, 0))
    p = Piece(name, layer, slot, style, wt, verts=verts, faces=faces, share=style, inside=base)
    p.own_uv = fuv
    p.W, p.H = 0.28, 0.50
    return p


def wisp(base, d, face, ln, wd, name, layer, style, wt, curl=0.0):
    """A fine fur wisp: a narrow blade folded along its middle (2 triangles), the tip bent by curl along `face`."""
    d = d.normalized()
    side = d.cross(face).normalized()
    up = side.cross(d).normalized()
    if up.dot(face) < 0:
        up, side = -up, -side
    vs = [base + side * wd, base - side * wd, base + d * ln * 0.30 + up * wd * 0.8, base + d * ln + up * curl * ln]
    uv = [(1.0, 0.0), (0.0, 0.0), (0.5, 0.3), (0.5, 1.0)]
    fs, fu = [], []
    for f in ((0, 2, 3), (2, 1, 3)):
        if G.face_normal(vs, f).dot(up) < 0:
            f = tuple(reversed(f))
        fs.append(f)
        fu.append([uv[i] for i in f])
    p = Piece(name, layer, "fur", style, wt, verts=vs, faces=fs, share=style, inside=base)
    p.own_uv = fu
    p.W, p.H = 0.24, 0.36
    return p


def leaf(base, d, face, ln, wd, name, layer, style, wt):
    """A fur lock: a flat pointed leaf lying along d (4 triangles round a raised middle)."""
    d = d.normalized()
    side = d.cross(face).normalized()
    up = side.cross(d).normalized()
    if up.dot(face) < 0:
        up, side = -up, -side
    vs = [base - up * 0.02, base + d * ln * 0.45 + side * wd, base + d * ln, base + d * ln * 0.42 - side * wd,
          base + d * ln * 0.40 + up * wd * 0.35]
    uv = [(0.5, 0.0), (1.0, 0.45), (0.5, 1.0), (0.0, 0.42), (0.5, 0.40)]
    fs, fu = [], []
    for k in range(4):
        f = (k, (k + 1) % 4, 4)
        if G.face_normal(vs, f).dot(up) < 0:
            f = tuple(reversed(f))
        fs.append(f)
        fu.append([uv[i] for i in f])
    p = Piece(name, layer, "fur", style, wt, verts=vs, faces=fs, share=style, inside=base)
    p.own_uv = fu
    p.W, p.H = 0.24, 0.36
    return p


_build_piece = G.build_piece


def _lining_cut(p, size, slot_index):
    """The lining over the cloak's shoulders is never seen (it lies on the coat): left out, saves triangles."""
    v, f, uv, sl = _build_piece(p, size, slot_index)
    cut = getattr(p, "lining_to", None)
    if cut is not None:  # and one diagonal for the cloth and its lining: with two the lining came through the twist
        nv = len(p.rows) * len(p.rows[0])
        q = (len(p.rows) - 1) * (len(p.rows[0]) - 1)
        a = (cut * (len(p.rows[0]) - 1)) + q
        f, uv, sl = f[:a] + f[2 * q:], uv[:a] + uv[2 * q:], sl[:a] + sl[2 * q:]
        f2, uv2, sl2 = [], [], []
        for fc, u4, sl_ in zip(f, uv, sl):
            k = min(range(4), key=lambda i: fc[i] % nv)
            fc, u4 = fc[k:] + fc[:k], list(u4[k:]) + list(u4[:k])
            f2 += [(fc[0], fc[1], fc[2]), (fc[0], fc[2], fc[3])]
            uv2 += [u4[:3], [u4[0], u4[2], u4[3]]]
            sl2 += [sl_, sl_]
        f, uv, sl = f2, uv2, sl2
    hid = getattr(p, "hidden", None)  # hidden(row, column) -> True: a quad that lies against the cloth, left out
    if hid is not None:
        c = len(p.rows[0])
        q = (len(p.rows) - 1) * c
        keep = [i for i in range(len(f)) if i >= q or not hid(i // c, i % c)]
        f, uv, sl = [f[i] for i in keep], [uv[i] for i in keep], [sl[i] for i in keep]
    return v, f, uv, sl


G.build_piece = _lining_cut


# ---------------------------------------------------------------------------------------------------------------
# painter layers


SPRIG_GREENS = {"a": ("#345534", "#5C8A4C", "#94B774"), "b": ("#3C5429", "#759447", "#B2C278"),
                "c": ("#2F4E40", "#54805F", "#8FB295")}  # dark middle, needles, tips: plain, young, blue spruce


def lay_sprig(frost=0.35, seed=1, greens=SPRIG_GREENS["a"]):
    """Spruce needles: a brown twig in a dark middle, fine separate needles on both sides, lighter towards the tips."""
    def f(cv):
        r = random.Random(seed)
        dk, md, lt = (P.hexf(c) for c in greens)
        S = 3
        w, h = cv.w * S, cv.h * S
        lay = Image.new("RGBA", (w, h), P.rgb8(dk * 1.0) + (255,))
        d = ImageDraw.Draw(lay)
        for ps, (c0, c1, k0) in enumerate(((dk, md, 1.0), (md, lt, 0.94))):
            n = int(cv.h * (0.55 if ps == 0 else 0.45))
            for k in range(n):
                y = h * (1.05 - k / n) + r.uniform(-2, 2)
                for sd in (-1, 1):
                    ln = w * r.uniform(0.40, 0.56) * k0
                    rise = ln * r.uniform(0.55, 0.80)
                    m = r.uniform(0.82, 1.18)
                    xs = [w / 2 + sd * ln * q for q in (0, 0.42, 1.0)]
                    ys = [y - rise * q for q in (0, 0.38, 1.0)]
                    d.line((xs[0], ys[0], xs[1], ys[1]), fill=P.rgb8((c0 * 0.6 + c1 * 0.2) * m) + (255,), width=4)
                    tip = c1 * (1 - frost) + P.hexf("#C6D2CC") * frost
                    d.line((xs[1], ys[1], xs[2], ys[2]), fill=P.rgb8(np.clip((c0 * 0.35 + tip * 0.65) * m, 0, 1)) + (255,),
                           width=3)
        d.line((w / 2, h, w / 2, h * 0.12), fill=(74, 52, 36, 255), width=max(2, int(w * 0.045)))
        a = np.asarray(lay.resize((cv.w, cv.h), Image.LANCZOS), np.float32) / 255.0
        cv.img = a[..., :3].copy()
        mid = np.exp(-((cv.U - 0.5) / 0.17) ** 2)
        cv.img *= ((0.86 + 0.24 * cv.V) * (1 - 0.35 * mid))[..., None]
        cv.hgt = (cv.img.mean(axis=2) * 1.3 - 0.25).astype(np.float32)
    return f


def lay_needles(frost=0.22, seed=3):
    """The garland's core: a dense mat of dark needles in every direction."""
    def f(cv):
        r = random.Random(seed)
        lay = Image.new("RGBA", (cv.w, cv.h), P.rgb8(P.hexf(SPRUCE_D)) + (255,))
        d = ImageDraw.Draw(lay)
        cols = [P.hexf(c) for c in ("#243A22", "#34502F", "#3F6038", "#1E3220")]
        for _ in range(int(cv.w * cv.h / 9)):
            x, y = r.uniform(0, cv.w), r.uniform(0, cv.h)
            a = r.gauss(math.pi / 2, 0.9)
            ln = r.uniform(0.04, 0.09) * cv.ppu
            c = cols[r.randrange(4)] * r.uniform(0.8, 1.25)
            if r.random() < frost:
                c = c * 0.5 + P.hexf("#A9BBB2") * 0.5
            d.line((x, y, x + math.cos(a) * ln, y - math.sin(a) * ln), fill=P.rgb8(c) + (255,), width=2)
        a = np.asarray(lay, np.float32) / 255.0
        cv.img = a[..., :3].copy()
        cv.hgt = (cv.img.mean(axis=2) - 0.2).astype(np.float32)
    return f


def lay_cone():
    """A spruce cone: overlapping rows of scales with pale lips, dark between."""
    def f(cv):
        n = 7
        img = np.zeros_like(cv.img)
        row = cv.V * n
        j = np.floor(row)
        fv = row - j
        fu = (cv.U * 6 + 0.5 * (j % 2)) % 1.0
        dist = np.sqrt((2 * (fu - 0.5)) ** 2 + (fv - 1.0) ** 2)
        lit = np.clip(1.15 - np.abs(dist - 0.75) * 3, 0, 1)
        img = P.hexf("#3A2718") * (1 - lit[..., None]) + P.hexf("#A67C50") * lit[..., None]
        cv.img = img * (0.75 + 0.35 * fv[..., None])
        cv.hgt = (lit * 0.8).astype(np.float32)
    return f


def lay_bulb():
    """A small glass lamp (V 0 at the brass socket): deep amber glass, a pale flame-shaped core, a glint."""
    def f(cv):
        core = np.clip(1.15 - np.abs(cv.V - 0.42) * 2.3, 0, 1)[..., None]
        img = P.hexf("#E08A2E") * (1 - core) + P.hexf("#FFE9B0") * core
        lead = (np.abs((cv.U * 6) % 1 - 0.5) > 0.44)[..., None]  # thin leading between the panes
        cv.img = np.where(lead, img * 0.62, img).astype(np.float32)
    return f


def lay_quilt(cell=0.20, col=None, light=1.16):
    """Diamond quilting: every cell a soft pillow, stitched grooves."""
    def f(cv):
        a = (cv.su / cell + cv.sv / (cell * 1.35))
        b = (cv.su / cell - cv.sv / (cell * 1.35))
        da, db = np.abs((a % 1) - 0.5) * 2, np.abs((b % 1) - 0.5) * 2  # 1 on the seams
        g = np.maximum(da, db)
        seam = np.clip((g - 0.90) / 0.10, 0, 1)
        pil = 1 - g ** 2
        cv.img = cv.img * (0.90 + (light - 0.90) * pil - 0.32 * seam)[..., None]
        st = (seam > 0.55) & ((np.sin(cv.sv * 2 * math.pi / 0.035) > 0))
        if col:
            cv.img = np.where(st[..., None], cv.img * 0.55 + P.hexf(col) * 0.45, cv.img)
        cv.hgt = cv.hgt + (0.5 * pil - 0.6 * seam).astype(np.float32)
    return f


def lay_knit(stripes, cell=0.05):
    """Chunky knitting (rows of V stitches across U), with wide colour stripes along V [(v0, v1, colour)]."""
    def f(cv):
        for v0, v1, c in stripes:
            m = ((cv.V >= v0) & (cv.V < v1))[..., None]
            cv.img = np.where(m, P.hexf(c), cv.img)
        x = (cv.su / cell) % 1.0
        y = cv.sv / (cell * 0.8) + np.abs(x - 0.5) * 1.6
        v = 0.5 + 0.5 * np.cos(2 * math.pi * y)
        rib = np.clip(np.minimum(x, 1 - x) * 6, 0, 1)
        mid = np.clip(np.abs(x - 0.5) * 8, 0, 1)
        k = (0.62 + 0.46 * v) * (0.72 + 0.28 * rib) * (0.82 + 0.18 * mid)
        cv.img = cv.img * k[..., None]
        cv.hgt = ((k - 0.6) * 1.2).astype(np.float32)
    return f


def lay_firs(dark, light, sv0=0.20, n=13, seed=5, sizes=(0.22, 0.62), sparse=1.0):
    """Embroidery over the hem: a wood of stitched spruces of uneven height and spacing, rowan twigs between them,
    a few stitched frost stars above."""
    def f(cv):
        r = random.Random(seed)
        c, l_ = P.rgb8(P.hexf(dark)), P.rgb8(P.hexf(light))
        red = P.rgb8(P.hexf(ROWAN))

        def draw(d):
            su = -cv.W / 2 + r.uniform(0.05, 0.2)
            while su < cv.W / 2:
                h = r.uniform(*sizes)
                b = sv0 + r.uniform(-0.02, 0.05)
                x, y = cv.px(su, b)
                px = cv.ppu
                w_ = max(1, int(0.014 * px))
                d.line((x, y, x, y - h * px), fill=c + (255,), width=w_ + 1)
                m = max(4, int(h / 0.055))
                for k in range(m):
                    t = k / m
                    yy = y - (0.05 + t * (h - 0.05)) * px
                    ww = h * 0.36 * (1 - t) ** 0.85 * r.uniform(0.85, 1.12) * px
                    for s in (-1, 1):
                        d.line((x, yy - ww * 0.35, x + s * ww, yy + ww * 0.25), fill=(c if (k + s) % 3 else l_) + (255,),
                               width=w_)
                if r.random() < 0.45:
                    xx = x + r.uniform(0.10, 0.16) * px
                    d.line((xx, y, xx + 0.03 * px, y - 0.16 * px), fill=c + (255,), width=w_)
                    for q in range(4):
                        ex, ey = xx + r.uniform(-0.03, 0.06) * px, y - r.uniform(0.12, 0.21) * px
                        e = 0.016 * px
                        d.ellipse((ex - e, ey - e, ex + e, ey + e), fill=red + (255,))
                su += r.uniform(0.15, 0.40)
            for _ in range(int(16 * sparse)):
                su, sv = r.uniform(-0.45, 0.45) * cv.W, sv0 + r.uniform(sizes[1] + 0.05, max(1.0, cv.H * 0.72))
                if abs(su) > cv.half_at(sv) - 0.12:
                    continue
                x, y = cv.px(su, sv)
                q = r.uniform(0.025, 0.05) * cv.ppu
                for a in range(3):
                    t = math.pi * a / 3
                    d.line((x - math.cos(t) * q, y - math.sin(t) * q, x + math.cos(t) * q, y + math.sin(t) * q),
                           fill=l_ + (230,), width=max(1, int(0.010 * cv.ppu)))
        cv.overlay(draw, 0.6)
    return f


def lay_fur(root, mids, tip, along="v", size=(0.16, 0.30), flip=False):
    def f(cv):
        NP.fur_clumps(cv, root, mids, tip, along=along, size=size, coverage=2.0, flip=flip, contrast=0.8)
    return f


def lay_toggles(svs, col=BRASS_L, su=0.0):
    """Braided loops with horn-shaped toggles across the closed front (the piece's edges meet at the front)."""
    def f(cv):
        def draw(d):
            for fv in svs:
                sv = cv.H * fv
                h = cv.half_at(sv)
                for s in (-1, 1):
                    x0, y = cv.px(s * h, sv)
                    x1, _ = cv.px(s * (h - 0.20), sv)
                    w = max(2, int(0.026 * cv.ppu))
                    d.line((x0, y, x1, y), fill=P.rgb8(P.hexf(OCHRE_D)), width=w + 2)
                    d.line((x0, y, x1, y), fill=P.rgb8(P.hexf(OCHRE)), width=w)
                    e = 0.035 * cv.ppu
                    d.ellipse((x1 - e, y - e, x1 + e, y + e), outline=P.rgb8(P.hexf(OCHRE)), width=w)
                x0, y = cv.px(-h + 0.05, sv)
                e = 0.034 * cv.ppu
                d.ellipse((x0 - e, y - e, x0 + e, y + e), fill=P.rgb8(P.hexf(col)), outline=(60, 44, 24))
        cv.overlay(draw, 0.8)
    return f


# ---------------------------------------------------------------------------------------------------------------
# L1, L2


def shirt():
    return [p for p in U.shirt() if not p.name.startswith("shirt_sleeve")]


COAT_BACK = 0.50  # the coat is shorter under the cloak: its corner came through the cloak in the run


def coat():
    pcs = [p for p in U.tunic() if p.name in ("tunic_torso", "tunic_skirt")]
    for p in pcs:
        p.name = p.name.replace("tunic", "coat")
        p.layer = "L2_Kaftan"
        p.style = p.name
        if p.double:
            p.double = dict(p.double, style="lining_coat", density=0.35)
    for row in pcs[0].rows[:5]:  # buttoned to the chest: no strip of shirt between the edges
        for q, s_ in ((row[0], 0.004), (row[-1], -0.004)):
            q.x = s_
    sk = pcs[1]
    n = len(sk.rows[0])
    for j, row in enumerate(sk.rows):  # the front corners cut away in a curve, the back shorter
        k = 1 - j / (len(sk.rows) - 1)
        for i, q in enumerate(row):
            q.z += COAT_BACK * k * ss(0.0, 0.6, q.y)
            e = min(i, n - 1 - i) / (n - 1)
            q.z += 0.10 * k * max(0, 1 - e / 0.16) ** 2
    sk.measure()
    for side, sx in (("Left", 1.0), ("Right", -1.0)):
        # a full sleeve: narrow at the shoulder, wide and gathered over the elbow, drawn into the mitten's cuff
        prof = [(0.17, 0.205, 0.225), (0.24, 0.245, 0.262), (0.36, 0.268, 0.290), (0.52, 0.272, 0.300),
                (0.70, 0.262, 0.290), (0.90, 0.255, 0.278), (1.12, 0.262, 0.276), (1.30, 0.262, 0.270)]
        c = [Vector((sx * (0.955 - 0.55 * max(0, z - 1.37)), 0, z)) for z, _, _ in prof]
        rows = [G.ring(cc, a, b, 2.1, 14) for cc, (z, a, b) in zip(c, prof)]
        amps = [0.004, 0.016, 0.020, 0.014, 0.008, 0.012, 0.008, 0.004]
        for z, inner in ((1.43, 0.80), (1.53, 0.79), (1.60, 0.75), (1.645, 0.71)):
            e = math.sqrt(max(0.0, 1.0 - ((z - 1.36) / 0.33) ** 2))
            outer = 0.87 + 0.29 * e
            cc = Vector((sx * (outer + inner) / 2, 0.0, z))
            rows.append(G.ring(cc, (outer - inner) / 2, 0.255 * e, 2.1, 14))
            c.append(cc)
            amps.append(0.0)
        rows, F = U.fold_rows(rows, c, amps, 5, phase=sx)
        pcs.append(Piece("sleeve_" + side, "L2_Kaftan", "linen", "sleeve", K.w_arm(side), rows=rows, closed=True,
                         fold=F, caps=(None, Vector((sx * 0.84, 0, 1.685)))))
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# L3 the cloak, its fur collar and the garland (one layer)

CL_Z = [-1.75, -1.10, -0.60, 0.0, 0.50, 0.90, 1.16, 1.28, 1.42, 1.56, 1.68, 1.77, 1.84, 1.90]
CL_A = [1.50, 1.40, 1.30, 1.25, 1.33, 1.40, 1.375, 1.320, 1.262, 1.170, 1.040, 0.870, 0.690, 0.52]
CL_B = [1.086, 1.056, 1.009, 0.95, 0.76, 0.72, 0.700, 0.686, 0.668, 0.640, 0.598, 0.548, 0.488, 0.43]
CL_CY = 0.05


def cloak_pt(t, z, off=0.0):
    x, y = G.se(math.radians(t), interp(z, CL_Z, CL_A) + off, interp(z, CL_Z, CL_B) + off, 2.15)
    return Vector((x, y + CL_CY, z))


def cloak_n(t, z):
    a = cloak_pt(t + 2, z) - cloak_pt(t - 2, z)
    b = cloak_pt(t, z + 0.05) - cloak_pt(t, z - 0.05)
    return a.cross(b).normalized()


def edge_t(z):
    """The cloak's front edge (degrees; -90 = front): closed over the chest, then swept back behind the arms."""
    return interp(z, [-1.75, -1.1, -0.5, 0.0, 0.45, 0.72, 0.92, 1.12, 1.30, 1.9],
                  [38, 43, 50, 56, 50, 28, 2, -30, -50, -58])


EDGE_RISE = 0.08
LEG_SPLIT = 2.1
LEG_Z = [-1.1, -0.7, -0.35, -0.1, 0.0, 0.30]  # by height at rest: the legs' share of the weight, the shin's part of it
LEG_K = [0.831, 0.468, 0.416, 0.288, 0.237, 0.0]
SHIN_K = [0.312, 0.832, 0.338, 0.0, 0.0, 0.0]


def cloak_base(p):
    """UpperTorso, then LowerTorso, then a blend into the legs down to the hem. Left and right mix over more than the
    whole width, so the hem swings as one wave (v3 gave the thigh 0.96: half the hem went after the leg behind and
    folded up). The shares were searched for (v5) together with CL_B: the cloak hangs close to the back at rest and
    still crosses neither the legs nor the coat in the walk and the run."""
    up = ss(0.20, 0.70, p.z)
    k = interp(p.z, LEG_Z, LEG_K)
    lo = interp(p.z, LEG_Z, SHIN_K)
    left = ss(-LEG_SPLIT, LEG_SPLIT, p.x)
    w = {"UpperTorso": up * (1 - k), "LowerTorso": (1 - up) * (1 - k),
         "LeftUpperLeg": k * left * (1 - lo), "RightUpperLeg": k * (1 - left) * (1 - lo),
         "LeftLowerLeg": k * left * lo, "RightLowerLeg": k * (1 - left) * lo}
    return {b: v for b, v in w.items() if v > 0}


def cloak_w():
    top = K.w_shoulders(0.70, z0=1.80, z1=1.38, x0=0.68, x1=1.10, base=cloak_base)

    def f(p):  # the arms lift only the cape part over them, never the hem
        k = ss(0.55, 1.05, p.z)
        w = {b: v * (1 - k) for b, v in cloak_base(p).items()}
        for b, v in top(p).items():
            w[b] = w.get(b, 0.0) + v * k
        return w
    return f


ZS = [-0.82, -0.63, -0.47, -0.29, -0.12]  # the lower rows: above the boot swung back in the run


def _tri_faces(rows, closed):
    n = len(rows[0])
    out = []
    for j in range(len(rows) - 1):
        for i in range(n if closed else n - 1):
            a, b = j * n + i, j * n + (i + 1) % n
            out += [(a, b, b + n), (a, b + n, a + n)]
    return out


PUSH_MAX = 0.05  # at rest the cloak must still hang, not stand off the legs


def clear_under(rows, wt, body, under, margin=0.080, cap=0.45, passes=4):
    """The cloak clears what is worn under it in the walk and the run, and in both mirrored: seen from behind, a point
    that a garment of `under` covers (by less than `cap`; a boot swung out further has to pass below the hem) moves back
    in the rest pose, its neighbours with it."""
    from mathutils.bvhtree import BVHTree
    R, C = len(rows), len(rows[0])
    done = np.zeros((R, C))
    most = np.array([[PUSH_MAX + 0.30 * ss(-0.15, 0.20, q.z) for q in row] for row in rows])  # more at the elbows
    for _ in range(passes):
        push = np.zeros((R, C))
        for (_, mats) in K.pose_frames(body, ("LeftHand",), ("rest", "walk", "run")):
            vs, fs = [], []
            for p in under:
                b = len(vs)
                vs += [K.deform(q, p.weights(q) if callable(p.weights) else {p.weights: 1.0}, mats)
                       for row in p.rows for q in row]
                fs += [tuple(b + i for i in f) for f in _tri_faces(p.rows, p.closed)]
            bvh = BVHTree.FromPolygons(vs, fs)
            for j in range(R):
                for i in range(C):
                    if rows[j][i].z > 1.25 or rows[j][i].y < 0.2:  # only the back, not the cape over the arms
                        continue
                    q = K.deform(rows[j][i], wt(rows[j][i]), mats)
                    hit = bvh.ray_cast(Vector((q.x, 6.0, q.z)), Vector((0, -1, 0)))
                    if hit[0] is not None and 0 < hit[0].y + margin - q.y < cap:
                        push[j, i] = max(push[j, i], hit[0].y + margin - q.y)
        push = np.maximum(push, push[:, ::-1])
        if push.max() < 1e-3:
            break
        pad = np.pad(push, 1)
        soft = np.max([pad[1 + a:R + 1 + a, 1 + b:C + 1 + b] * k for a, b, k in (
            (0, 0, 1.0), (0, 1, 0.6), (0, -1, 0.6), (1, 0, 0.6), (-1, 0, 0.6))], axis=0)
        soft = np.minimum(soft, most - done)
        done += soft
        for j in range(R):
            for i in range(C):
                if rows[j][i].y >= 0.2:
                    rows[j][i].y += float(soft[j, i])


def cloak(body, under=()):
    C = 25
    zs = ZS + [0.20, 0.58, 0.92, 1.22, 1.50, 1.72, 1.89]
    rows = []
    for j, z in enumerate(zs):
        low = 1 - ss(0, 6, j)
        te = edge_t(z)
        row = []
        for i in range(C):
            f = i / (C - 1)
            e = abs(2 * f - 1)
            t = lerp(te, 180 - te, f)
            dz = low * (EDGE_RISE * e ** 2.2 + 0.10 * (f - 0.5) + 0.03 * math.sin(f * 17 + 1))
            row.append(cloak_pt(t, z + dz))
        rows.append(row)
    cents = [Vector((0, CL_CY, z)) for z in zs]
    amps = [0.085, 0.080, 0.072, 0.062, 0.050, 0.036, 0.022, 0.010, 0.004, 0, 0, 0]
    rows, F = U.fold_rows(rows, cents, amps, 8, phase=0.8, edge_fade=0.05, second=0.35, closed=False)
    wt = cloak_w()
    clear_under(rows, wt, body, under)
    p = Piece("cloak", "L3_Plaszcz", "linen", "cloak", wt, rows=rows, closed=False, fold=F,
              double={"thick": 0.028, "style": "lining_cloak", "slot": "linen", "density": 0.35},
              inside=Vector((0, 0.03, 0.8)))
    p.lining_to = 8
    flat = [q for row in rows for q in row]

    def lined(q):  # the lining takes its outer point's weights: with its own it came through the cloth in the walk
        return wt(min(flat, key=lambda o: (o - q).length_squared))
    p.weights = lined
    return p, wt


def smooth_path(keys, n):
    """Catmull-Rom through keys (tuples), n samples evenly spread over the parameter."""
    out = []
    m = len(keys) - 1
    for k in range(n):
        s = k * m / (n - 1)
        i = min(m - 1, int(s))
        f = s - i
        p0, p1, p2, p3 = keys[max(0, i - 1)], keys[i], keys[i + 1], keys[min(m, i + 2)]
        out.append(tuple(0.5 * (2 * b + (c - a) * f + (2 * a - 5 * b + 4 * c - d) * f * f
                                + (3 * b - a - 3 * c + d) * f ** 3) for a, b, c, d in zip(p0, p1, p2, p3)))
    return out


class Cloth:
    """The worn surface under the garland (cloak, coat front), cut into the cloak's own triangles: foot() lays a point
    on it, weights() gives the blend of the triangle under a point, so whatever lies on it moves exactly with it."""

    def __init__(self, pcs):
        from mathutils.bvhtree import BVHTree
        self.vs, self.fs, self.w = [], [], []
        for p in pcs:
            b = len(self.vs)
            pts = [q.copy() for row in p.rows for q in row]
            self.vs += pts
            self.w += [p.weights(q) if callable(p.weights) else {p.weights: 1.0} for q in pts]
            self.fs += [tuple(b + i for i in f) for f in _tri_faces(p.rows, p.closed)]
        self.bvh = BVHTree.FromPolygons(self.vs, self.fs)

    def weights(self, q):
        loc, _, i, _ = self.bvh.find_nearest(q)
        a, b, c = (self.vs[k] for k in self.fs[i])
        n = (b - a).cross(c - a)
        d = n.length_squared
        ks = ((c - b).cross(loc - b).dot(n) / d, (a - c).cross(loc - c).dot(n) / d, (b - a).cross(loc - a).dot(n) / d)
        out = {}
        for k, v in zip(ks, self.fs[i]):
            for bone, x in self.w[v].items():
                out[bone] = out.get(bone, 0.0) + max(0.0, k) * x
        top = sorted(out.items(), key=lambda e: -e[1])[:4]
        t = sum(v for _, v in top)
        return {k: v / t for k, v in top}

    def foot(self, q, n):
        """(the point of the cloth under q along n, on the cloth?); past an edge the point hangs lower."""
        hit = self.bvh.ray_cast(q + n * 0.45, -n, 1.0)
        if hit[0] is not None:
            return hit[0], True
        e = self.bvh.find_nearest(q)[0]
        out = q - e
        out -= n * out.dot(n)
        return e + out - Z * 0.35 * out.length, False


def garland(name, keys, cloth, seed, sprigs, cones, berries, bulbs, core_n=26, thick=lambda s: 1.0,
            short=lambda s: 1.0):
    """keys: (t_deg, z, radius) along the cloak. The flat core, the sprigs and their tips are laid on the cloth point by
    point (and weighted by the triangle under each point); cones, berries and bulbs are rigid with the weights of the
    cloth under them. thick(s): how many sprigs along the garland; short(s): their length and spread (both relative)."""
    r = random.Random(seed)
    pts = smooth_path(keys, core_n)
    nor = [cloak_n(t, z) for t, z, _ in pts]
    sur = [cloth.foot(cloak_pt(t, z), n)[0] for (t, z, _), n in zip(pts, nor)]
    m = len(pts)
    for _ in range(2):  # over the step from the coat to the cloak it bridges, it does not dip
        for k in range(1, m - 1):
            up = ((sur[k - 1] + sur[k + 1]) / 2 - sur[k]).dot(nor[k])
            sur[k] = sur[k] + nor[k] * min(0.10, max(0.0, up))
    tan = [(sur[min(k + 1, m - 1)] - sur[max(k - 1, 0)]).normalized() for k in range(m)]
    LOW = 0.36  # the core's height over its half width

    def lay(q, s, n):
        """q, built on the flat plane through s, moved onto the cloth, its height over the plane kept."""
        h = (q - s).dot(n)
        f, on = cloth.foot(q - n * h, n)
        gap = (f - s).dot(n)  # a fold's dip or a step under it is bridged
        return f + n * (h + max(0.0, -gap - 0.16)), on
    rows = []
    for k in range(m):
        u = tan[k].cross(nor[k]).normalized()
        end = min(1.0, 0.35 + min(k, m - 1 - k) * 0.4)
        hw = pts[k][2] * 0.62 * end
        row = []
        for i in range(5):
            a = 2 * math.pi * (i + 0.0) / 5
            j = r.uniform(0.80, 1.2)
            q = sur[k] + u * math.cos(a) * hw * j + nor[k] * (0.02 + LOW * hw * (1 + math.sin(a) * j))
            row.append(lay(q, sur[k], nor[k])[0])
        rows.append(row)
    pcs = [Piece(name + "_core", "L3_Plaszcz", "linen", "garland_core", cloth.weights, rows=rows, closed=True,
                 uvmode="norm", caps=(sum(rows[0], Vector()) / 5, sum(rows[-1], Vector()) / 5))]
    pcs[0].hidden = lambda j, i: i == 3 and 0.16 < j / (m - 1) < 0.70  # the side on the cloth

    def at(s):
        x = s * (m - 1)
        i = min(m - 2, int(x))
        f = x - i
        return (nor[i].lerp(nor[i + 1], f).normalized(), (sur[i + 1] - sur[i]).normalized(),
                lerp(pts[i][2], pts[i + 1][2], f), sur[i].lerp(sur[i + 1], f))
    # sprigs along the garland, fanned out by up to ~45 degrees and lying on the cloth: under the core's edge or over it
    cum = np.cumsum([p[2] ** 0.8 * thick(k / (m - 1)) * (sur[min(k + 1, m - 1)] - sur[max(k - 1, 0)]).length
                     for k, p in enumerate(pts)])
    q_ = 0

    def twig(b, d, up, ln, s, n, bend, tent=0.30, teeth=5):
        nonlocal q_
        p = spray(b, d, up, ln, ln * r.uniform(0.205, 0.255) * 5 / teeth, teeth, r, f"{name}_sprig_{q_}", "L3_Plaszcz",
                  "sprig_" + r.choice("aaabbccc"), cloth.weights, bend=bend, tent=tent)
        p.verts = [lay(v, s, n)[0] for v in p.verts]
        pcs.append(p)
        q_ += 1
    for k in range(sprigs):
        s = float(np.interp((k + r.random()) / sprigs * cum[-1], cum, np.linspace(0, 1, m)))
        n, t, rad, su = at(s)
        side = t.cross(n).normalized() * (1 if k % 2 else -1)
        sh = short(s)
        ln = rad * r.uniform(1.35, 2.35) * lerp(0.50, 1.0, sh)
        low = k % 5 < 2
        fan = math.radians(r.uniform(22, 50) if low else r.uniform(4, 34)) * lerp(0.45, 1.0, sh)
        run = 1 if s > 0.90 or (s > 0.06 and r.random() < 0.74) else -1
        d = t * run * math.cos(fan) + side * math.sin(fan)
        top = 0.02 + 2 * LOW * rad * 0.62
        h = 0.035 if low else top * r.uniform(0.75, 1.02)
        b = su + side * rad * (r.uniform(0.25, 0.5) if low else r.uniform(0.0, 0.3)) + n * h
        twig(b, d, (n + side * r.uniform(-0.25, 0.5)).normalized(), ln, su, n, 0.0 if low else -(h - 0.07) / ln,
             teeth=4 if sh < 0.6 else 5)
    # both ends: crossed twigs, three faces round one stem, so no end is a line edge-on
    for s, run, cnt in ((0.02, -1, 2), (0.97, 1, 3)):
        n, t, rad, su = at(s)
        side = t.cross(n).normalized()
        for k in range(cnt):
            fan = math.radians(lerp(-24, 24, k / (cnt - 1)) + r.uniform(-5, 5))
            d = t * run * math.cos(fan) + side * math.sin(fan)
            ln = r.uniform(0.30, 0.40)
            for a in (0, 120, 240):
                x = math.radians(a + 20 * k)
                sd = d.cross(n).normalized()
                twig(su + n * 0.07, d, n * math.cos(x) + sd * math.sin(x), ln, su, n, 0.0, 0.1)

    def spot(s, ang, k=1.0):
        """On top of the core, ang degrees off its middle: (point, outward direction, ...)."""
        n, t, rad, su = at(s)
        side = t.cross(n).normalized()
        a = math.radians(ang)
        hw = rad * 0.62
        b = lay(su + side * math.sin(a) * hw + n * (0.02 + LOW * hw * (1 + math.cos(a)) * k), su, n)[0]
        return b, (n * math.cos(a) + side * math.sin(a)).normalized(), n, t, side, su
    for k, (s, ang, ln) in enumerate(cones):
        b, o, n, t, side, su = spot(s, ang)
        d = -Z * 0.9 + t * r.uniform(-0.3, 0.3)
        d = (d - n * d.dot(n) + n * 0.10).normalized()  # along the cloth, not off it
        prof = [(ln * 0.13, 0), (ln * 0.29, ln * 0.28), (ln * 0.24, ln * 0.65)]
        pcs.append(Piece(f"{name}_cone_{k}", "L3_Plaszcz", "wood", "cone", K.w_fixed(cloth.weights(su)),
                         rows=G.lathe(b + n * 0.03, d, prof, 5), closed=True, uvmode="norm",
                         caps=(None, b + n * 0.03 + d * ln), share="cone", inside=b + d * ln * 0.4))
    for k, (s, ang) in enumerate(berries):
        b0, o, n, t, side, su = spot(s, ang)
        w = K.w_fixed(cloth.weights(su))
        for q in range(3):
            e = r.uniform(0.036, 0.052)
            b = b0 + n * 0.03 + side * r.uniform(-0.06, 0.06) + t * r.uniform(-0.07, 0.07)
            vs = [b + v * e for v in (X, -X, Y, -Y, Z, -Z)]
            fs = [(0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5)]
            pcs.append(Piece(f"{name}_berry_{k}_{q}", "L3_Plaszcz", "gem", "berry", w, verts=vs, faces=fs,
                             share="berry", inside=b))
    lights = []
    for k, (s, ang, sz) in enumerate(bulbs):  # glass drops of uneven size, each in a brass socket
        b, o, n, t, side, su = spot(s, ang, 0.9)
        d = (n * 0.75 + o * 0.25 - Z * r.uniform(0.35, 0.8) + t * r.uniform(-0.3, 0.3)).normalized()
        w0 = cloth.weights(su)
        w = K.w_fixed(w0)
        lights.append((b + d * 0.14 * sz, w0, sz, max(w0.values())))
        pcs.append(Piece(f"{name}_socket_{k}", "L3_Plaszcz", "metal", "socket", w, rows=G.lathe(
            b, d, [(0.040 * sz, 0.0), (0.062 * sz, 0.035 * sz), (0.056 * sz, 0.078 * sz)], 5), closed=True, uvmode="norm",
            share="socket", inside=b + d * 0.04 * sz))
        pcs.append(Piece(f"{name}_bulb_{k}", "L3_Plaszcz", "gem", "bulb", w, rows=G.lathe(
            b, d, [(0.048 * sz, 0.070 * sz), (0.076 * sz, 0.115 * sz), (0.052 * sz, 0.180 * sz)], 5), closed=True, uvmode="norm",
            caps=(None, b + d * 0.222 * sz), share="bulb", inside=b + d * 0.13 * sz))
    # at most NEON of them glow: the high ones that ride (nearly) on one bone, so a Neon bead stays on its lamp
    high = sorted((k for k in range(len(lights)) if lights[k][0].z > 0.6), key=lambda k: -lights[k][3])[:NEON]
    for p in pcs:
        if any(p.name == f"{name}_bulb_{k}" for k in high):
            p.slot, p.style, p.share = "crystal", "bulb_lit", "bulb_lit"
    return pcs, [lights[k][:3] for k in sorted(high)], at


NEON = 3


def fur_collar(hb, wt, seed=5):
    """A thick shawl of dark fur round the nape and over both cloak edges (thicker on the wearer's right, the garland
    is on the left), its outline broken by locks of uneven size."""
    n = 24
    path = []
    for k in range(n):
        t = lerp(-50, 230, k / (n - 1))
        b = math.sin(math.radians(t))
        z = 1.755 + 0.03 * max(b, 0) - 0.14 * max(-b, 0) ** 1.5
        path.append(cloak_pt(t, min(1.89, z), 0.03) + Z * 0.02)

    def rad(f):
        e = min(1, min(f, 1 - f) / 0.10)
        a = lerp(0.175, 0.250, ss(0.3, 0.75, f)) * (0.45 + 0.55 * e)
        return a, a * 0.80
    r = random.Random(seed + 1)
    rows = U.fur_tube(path, rad, 6, False, seed, 0.16)
    for k, row in enumerate(rows):  # the top edge broken: tufts of uneven height
        up = r.uniform(-0.05, 0.055)
        row[1] += Z * (up + r.uniform(-0.02, 0.02))
        row[2] += Z * (up + r.uniform(-0.03, 0.03))
    U.push_out_head(rows, hb, 0.03)
    p = Piece("fur_collar", "L3_Plaszcz", "fur", "fur_collar", "UpperTorso", rows=rows, closed=True,
              uvmode="norm", caps=(path[0], path[-1]))
    p.hidden = lambda j, i: i == 4
    pcs = [p]
    # wisps of uneven length: up over the top edge, over the roll, and hanging off it on the cloth
    fam = [(38, (0.55, 1.45), (0.07, 0.19), (0.20, 0.65)), (32, (-0.35, 0.60), (0.12, 0.24), (-0.9, -0.2)),
           (46, (-1.15, -0.45), (0.11, 0.36), (-1.3, -0.8))]
    q = 0
    for cnt, els, lns, zs in fam:
        for k in range(cnt):
            f = lerp(0.03, 0.97, (k + r.random()) / cnt)
            i = min(n - 2, int(f * (n - 1)))
            c = path[i].lerp(path[i + 1], f * (n - 1) - i)
            o = Vector((c.x, c.y - 0.03, 0)).normalized()
            a, b_ = rad(f)
            el = r.uniform(*els)
            dr = (o * math.cos(el) * a + Z * math.sin(el) * b_)
            tang = (path[i + 1] - path[i]).normalized()
            ln = lns[0] + (lns[1] - lns[0]) * r.random() ** 1.6
            d = (Z * r.uniform(*zs) + o * r.uniform(0.25, 0.7) + tang * r.uniform(-0.7, 0.7)).normalized()
            pcs.append(wisp(c + dr * 0.90, d, (dr.normalized() + o * 0.6).normalized(), ln, r.uniform(0.032, 0.056),
                            f"fur_lock_{q}", "L3_Plaszcz", "fur_lock", "UpperTorso", r.uniform(-0.15, 0.12)))
            q += 1
    return pcs


def bell(c, r, name, layer, wt, axis=None):
    """A brass sleigh bell: a squashed ball with a seam and a slot (painted), a small crown."""
    a = axis or Z
    prof = [(r * 0.55, -r * 0.80), (r, -r * 0.1), (r * 0.72, r * 0.68)]
    return Piece(name, layer, "metal", "bell", wt, rows=G.lathe(c, a, prof, 7), closed=True, uvmode="norm",
                 caps=(c - a * r * 1.05, c + a * r * 1.05), share="bell", inside=c)


def cord(pts, rad, name, layer, wt, style="cord", sides=3):
    return Piece(name, layer, "linen", style, wt, rows=G.tube_rows(pts, rad, sides, closed_path=False), closed=True,
                 uvmode="norm", inside=pts[len(pts) // 2], share=style)


def mantle_layer(hb, body, under=(), chest=()):
    """chest: the coat's front, on which the garland lies before it climbs onto the cloak."""
    p, wt = cloak(body, under)
    pcs = [p] + fur_collar(hb, wt)
    cloth = Cloth([p] + list(chest))
    lights = []
    if swag():
        k1 = [(196, 1.18, 0.10), (186, 1.52, 0.17), (150, 1.55, 0.15), (118, 1.22, 0.15), (88, 1.05, 0.16),
              (58, 1.20, 0.16), (28, 1.52, 0.19), (-8, 1.56, 0.21), (-38, 1.30, 0.12)]
        k2 = [(24, 1.45, 0.15), (36, 1.0, 0.16), (45, 0.5, 0.15), (50, 0.0, 0.14), (45, -0.5, 0.13), (40, -0.95, 0.10)]
        g1, l1, _ = garland("garland", k1, cloth, 11, 62, [(0.16, 20, 0.2), (0.5, 0, 0.23), (0.82, 30, 0.22)],
                            [(0.3, 10), (0.66, -20)], [(0.1, 30, 1), (0.38, 10, 1), (0.6, -10, 1), (0.76, 40, 1)], 24)
        g2, l2, _ = garland("tail", k2, cloth, 13, 38, [(0.45, 10, 0.2)], [(0.7, 0)], [(0.3, -20, 1), (0.62, 20, 1)], 16)
        pcs += g1 + g2
        lights = l1 + l2
    else:
        # from the chest under the clasp, over the left shoulder, down the back to the right edge, and down along it
        k1 = [(-73, 0.93, 0.10), (-68, 1.13, 0.155), (-57, 1.35, 0.18), (-32, 1.51, 0.20), (0, 1.54, 0.24),
              (30, 1.46, 0.28), (58, 1.13, 0.285), (82, 0.73, 0.28), (102, 0.32, 0.265), (117, -0.03, 0.245),
              (125, -0.34, 0.21), (129, -0.60, 0.16), (131, -0.80, 0.10)]
        pcs2, lights, at = garland(
            "garland", k1, cloth, 11, 113,
            [(0.12, 25, 0.19), (0.27, 30, 0.2), (0.385, -10, 0.25), (0.56, 25, 0.22), (0.71, -15, 0.24), (0.87, 10, 0.19)],
            [(0.15, -20), (0.33, 10), (0.46, -25), (0.63, 10), (0.80, 20)],
            [(0.075, 0, 0.85), (0.185, 20, 1.05), (0.30, 5, 0.9), (0.345, 40, 1.15), (0.435, 15, 0.8), (0.50, -25, 1.2),
             (0.60, 30, 0.75), (0.675, 5, 1.15), (0.835, -10, 1.0)], 26,
            thick=lambda s: 1.7 if s < 0.14 else 3.0 if s < 0.40 else 1.0,  # shorter twigs over the shoulder, so more of them
            short=lambda s: max(0.45 * (1 - ss(0.12, 0.22, s)), ss(0.34, 0.48, s)))
        pcs += pcs2
        for k, (s, drop) in enumerate(((0.92, 0.17), (0.985, 0.15))):  # bells on cords from the hanging end
            n, t, rad, su = at(s)
            w = K.w_fixed(cloth.weights(su))
            rr = 0.085 - 0.012 * k
            b = su + n * (0.05 + rad * 0.3)
            c = su + n * 0.11 - Z * (drop + rr)
            pcs.append(cord([b, (b + c) / 2 + n * 0.01, c + Z * rr], 0.012, f"garland_cord_{k}", "L3_Plaszcz", w))
            pcs.append(bell(c, rr, f"garland_bell_{k}", "L3_Plaszcz", w))
    return pcs, lights


# ---------------------------------------------------------------------------------------------------------------
# L4 belt and its trinkets, L5 scarf and brooch, L6 mittens, L7 boots


def belt():
    pcs = [p for p in U.belt()]
    wt = K.w_fixed(U.torso_w(Vector((0, 0, 0.48))))  # what the belt has at its middle: nothing leaves it in the walk
    r = random.Random(3)
    # three bells on cords of different length (the wearer's right hip)
    for k, (t, dz, rr) in enumerate(((-128, 0.24, 0.072), (-138, 0.36, 0.082), (-149, 0.19, 0.064))):
        top = U.waist_pt(t, 0.03, 0.44)
        q = U.on_skirt(t, 0.48 - dz - 0.05, rr + 0.02)
        pcs.append(cord([top, (top + q) / 2 + U.outward(t) * 0.02, q + Z * rr], 0.012, f"bell_cord_{k}", "L4_Pas", wt))
        pcs.append(bell(q, rr, f"belt_bell_{k}", "L4_Pas", wt, (Z + X * r.uniform(-0.25, 0.25)).normalized()))
    # a pouch on the left hip, a wooden star on a ribbon beside it
    t = -42
    c = U.waist_pt(t, 0.055, 0.35)
    v, f = G.rounded_box(c, (0.26, 0.12, 0.25), 0.04, G.mat_look(U.outward(t)))
    pcs.append(Piece("pouch", "L4_Pas", "leather", "pouch", wt, verts=v, faces=f, inside=c))
    c2 = c + Z * 0.05 + U.outward(t) * 0.02
    v, f = G.rounded_box(c2, (0.28, 0.125, 0.14), 0.03, G.mat_look(U.outward(t)))
    pcs.append(Piece("pouch_flap", "L4_Pas", "leather", "pouch_flap", wt, verts=v, faces=f, inside=c2))
    t = -63
    top, q = U.waist_pt(t, 0.03, 0.43), U.on_skirt(t, 0.12, 0.035)
    pcs.append(cord([top, q + Z * 0.10], 0.011, "star_cord", "L4_Pas", wt))
    v, f = G.prism(G.star_outline(5, 0.115, 0.05), 0.03, q, G.mat_look(U.outward(t)), dome=0.02)
    pcs.append(Piece("wood_star", "L4_Pas", "wood", "wood_star", wt, verts=v, faces=f, inside=q))
    return pcs


def scarf(hb):
    pcs = []
    UT = "UpperTorso"

    def loop(a, b, z, tilt, rad, name, seed, ph):
        r = random.Random(seed)
        path = []
        for k in range(18):
            t = 2 * math.pi * k / 18 + ph
            x, y = G.se(t, a, b, 2.2)
            y = min(y, 0.47)  # behind the neck it stays under the cloak's collar
            path.append(Vector((x, y + 0.02, z + tilt * math.sin(t + 0.5) - 0.05 * max(0, -math.sin(t)))))
        rows = []
        for k, q in enumerate(path + [path[0]]):
            o = Vector((q.x, q.y, 0)).normalized()
            rr = rad * (1 + 0.10 * math.sin(3.0 * (k % 18) / 18 * 2 * math.pi + seed))
            rows.append([q + o * math.cos(2 * math.pi * i / 6) * rr * 0.72 + Z * math.sin(2 * math.pi * i / 6) * rr
                         for i in range(6)])
        K.push_out_head(rows, hb, 0.02)
        return Piece(name, "L5_Szal", "linen", "scarf_loop", UT, rows=rows, closed=True, uvmode="norm")
    pcs.append(loop(0.59, 0.535, 1.87, 0.03, 0.125, "scarf_a", 1, 0.0))
    pcs.append(loop(0.735, 0.645, 1.75, -0.04, 0.125, "scarf_b", 2, 0.7))
    # the ends: one long over the left chest, one short beside it
    for nm, x0, x1, z1, w in (("long", 0.13, 0.25, 0.70, 0.155), ("short", -0.02, -0.10, 1.05, 0.145)):
        R = 8
        rows = []
        for j in range(R):
            s = j / (R - 1)
            z = lerp(z1, 1.72, s)
            x = lerp(x1, x0, s) + 0.015 * math.sin(s * 6)
            ww = w * lerp(1.0, 0.62, s ** 2)
            y = -interp(z, [0.36, 0.95, 1.36, 1.55, 1.75], [0.50, 0.52, 0.55, 0.57, 0.56]) - (0.015 if nm == "long" else 0)
            rows.append([Vector((x + ww * f, y + 0.02 * abs(f) - 0.012 * math.cos(f * 9 + s * 4), z)) for f in
                         (-1, -0.33, 0.33, 1)])
        r = random.Random(8)
        for q in rows[0]:
            q.z += r.uniform(-0.03, 0.03)
        pcs.append(Piece("scarf_end_" + nm, "L5_Szal", "linen", "scarf_end", U.torso_w, rows=rows, closed=False,
                         double={"thick": 0.03, "style": "scarf_back", "slot": "linen", "density": 0.4},
                         inside=Vector((0, 0, 1.2)), share=None))
        for k in range(5):  # the fringe: strands of uneven length
            f = lerp(-0.85, 0.85, k / 4)
            b = Vector((x1 + w * f, rows[0][1].y - 0.012, z1 + 0.02))
            ln = r.uniform(0.09, 0.17)
            pcs.append(cord([b, b - Z * ln + X * r.uniform(-0.02, 0.02)], 0.017, f"fringe_{nm}_{k}", "L5_Szal", U.torso_w,
                            "fringe"))
    # a spruce twig with rowan pinned where the ends cross
    r, w = random.Random(17), K.w_fixed({UT: 1.0})
    c = Vector((0.06, -0.70, 1.64))
    for k, (dx, dz, ln) in enumerate(((-0.8, 0.25, 0.24), (-0.55, -0.8, 0.27), (0.15, -1.0, 0.30), (0.8, -0.45, 0.22),
                                      (-1.0, -0.3, 0.26))):
        pcs.append(spray(c + Vector((0, 0.006 * k, 0)), Vector((dx, -0.18, dz)), -Y, ln, ln * 0.24, 6, r,
                         f"pin_sprig_{k}", "L5_Szal", "sprig_" + "abc"[k % 3], w, bend=-0.1))
    for k in range(4):
        b, e = c + Vector((r.uniform(-0.06, 0.06), -0.03, r.uniform(-0.05, 0.05))), r.uniform(0.034, 0.046)
        rows = G.lathe(b, -Y, [(e, -e * 0.3), (e * 0.8, e * 0.6)], 6)
        pcs.append(Piece(f"pin_berry_{k}", "L5_Szal", "gem", "berry", w, rows=rows, closed=True, uvmode="norm",
                         caps=(None, b - Y * e), share="berry", inside=b))
    return pcs


def brooch(cl):
    """The clasp that holds the cloak: two brass discs on the cloak's edges and a chain over the chest."""
    pcs = []
    j = 8
    a, b = cl.rows[j][0], cl.rows[j][-1]
    w = K.w_fixed({"UpperTorso": 1.0})
    ends = []
    for nm, q in (("L", a), ("R", b)):
        o = (Vector((q.x, q.y, 0)).normalized() * 0.4 - Y).normalized()
        c = q + o * 0.02 + X * (-0.03 if q.x < 0 else 0.03)
        rows = G.lathe(c, o, [(0.10, 0), (0.105, 0.02), (0.07, 0.035)], 10)
        pcs.append(Piece("brooch_" + nm, "L3_Plaszcz", "metal", "brooch", w, rows=rows, closed=True, uvmode="norm",
                         caps=(None, c + o * 0.06), share="brooch", inside=c))
        ends.append(c + o * 0.03)
    pcs += U.chain_tube(ends[0], ends[1], Vector((0, -0.22, -0.16)), "chain_cloak", layer="L3_Plaszcz", wire=0.015,
                        seg=10)
    return pcs


def mittens():
    pcs = []
    for side, sx in (("Left", 1.0), ("Right", -1.0)):
        w = K.w_fixed({side + "Hand": 1.0})
        cx = sx * 0.957
        prof = [(-0.365, 0.075, 0.10, -0.015), (-0.30, 0.130, 0.195, -0.015), (-0.17, 0.160, 0.248, -0.03),
                (-0.04, 0.165, 0.255, -0.03), (0.08, 0.155, 0.215, -0.01), (0.17, 0.150, 0.190, 0.0)]
        rows = [G.ring(Vector((cx, y, z)), a, b, 2.5, 12) for z, a, b, y in prof]
        pcs.append(Piece("mitten_" + side, "L6_Rekawice", "leather", "mitten", w, rows=rows, closed=True,
                         caps=(Vector((cx, -0.015, -0.38)), None), inside=Vector((cx, -0.02, -0.1))))
        th = Vector((cx - sx * 0.075, -0.222, 0.0))
        d = Vector((-sx * 0.10, -0.22, -0.95)).normalized()
        pcs.append(Piece("thumb_" + side, "L6_Rekawice", "leather", "mitten", w,
                         rows=G.lathe(th, d, [(0.066, -0.02), (0.078, 0.05), (0.064, 0.14)], 6), closed=True,
                         uvmode="norm", caps=(None, th + d * 0.19), inside=th + d * 0.05))
        path = []
        for k in range(12):
            t = 2 * math.pi * k / 12
            path.append(Vector((cx + math.cos(t) * 0.205, math.sin(t) * 0.225, 0.185 + 0.012 * math.sin(3 * t))))
        rows = U.fur_tube(path, lambda f: (0.055, 0.082), 5, True, 31 if sx > 0 else 33, 0.18)
        pcs.append(Piece("cuff_fur_" + side, "L6_Rekawice", "fur", "cuff_fur", side + "LowerArm", rows=rows, closed=True,
                         uvmode="norm"))
        r = random.Random(41 if sx > 0 else 43)
        for k in range(9):
            t = r.uniform(0, 2 * math.pi)
            o = Vector((math.cos(t), math.sin(t), 0))
            b = Vector((cx, 0, 0.17)) + Vector((o.x * 0.235, o.y * 0.255, 0))
            ln = r.uniform(0.09, 0.17)
            pcs.append(leaf(b, (-Z + o * 0.35).normalized(), o, ln, ln * 0.4, f"cuff_lock_{side}_{k}",
                            "L6_Rekawice", "fur_lock", side + "LowerArm"))
    return pcs


def boots():
    out = []
    for p in U.boots():
        if p.name.startswith("boot_cuff"):
            continue
        p.layer = "L7_Buty"
        if p.name.startswith("boot_shaft"):  # a little wider at the top: the trouser leg came through the back
            c = sum((q for row in p.rows for q in row), Vector()) / sum(len(row) for row in p.rows)
            for row in p.rows:
                for q in row:
                    k = 1.10
                    q.x, q.y = c.x + (q.x - c.x) * k, c.y + (q.y - c.y) * k
        out.append(p)
    a = cialo_b.J("LeftAnkle")
    for side, sx in (("Left", 1.0), ("Right", -1.0)):
        path = []
        for k in range(12):
            t = 2 * math.pi * k / 12
            path.append(Vector((sx * a.x + math.cos(t) * 0.335, a.y + 0.025 + math.sin(t) * 0.345,
                                -1.39 + 0.015 * math.sin(2 * t + sx))))
        rows = U.fur_tube(path, lambda f: (0.055, 0.095), 5, True, 51 if sx > 0 else 53, 0.18)
        out.append(Piece("boot_fur_" + side, "L7_Buty", "fur", "cuff_fur", side + "LowerLeg", rows=rows, closed=True,
                         uvmode="norm"))
        r = random.Random(61 if sx > 0 else 63)
        for k in range(10):
            t = r.uniform(0, 2 * math.pi)
            o = Vector((math.cos(t), math.sin(t), 0))
            b = Vector((sx * a.x, a.y + 0.025, -1.41)) + o * 0.365
            ln = r.uniform(0.12, 0.22)
            out.append(leaf(b, (-Z + o * 0.28).normalized(), o, ln, ln * 0.38, f"boot_lock_{side}_{k}", "L7_Buty",
                            "fur_lock", side + "LowerLeg"))
    return out


# ---------------------------------------------------------------------------------------------------------------
# styles

FUR_BROWN = ("#2E2119", (("#5B4432", 0.55), ("#6E543E", 0.3), ("#493627", 0.15)), "#A38B6C")
FUR_ASH = ("#3A3D40", (("#6E7072", 0.55), ("#84857F", 0.3), ("#595B5E", 0.15)), "#B9B6AA")


def styles():
    M, MD, ML = dye()
    coat_c, coat_d, coat_l = (OAT_D, "#5E5140", OAT_L) if swag() else (PETROL, PETROL_D, PETROL_L)
    sc, sc2, sc3 = (ROWAN, OAT, "#5E2219") if swag() else (OCHRE, PETROL, OCHRE_D)
    fr = FUR_ASH if swag() else FUR_BROWN
    TD, TL = ("#22333F", OAT_L) if swag() else ("#33505A", OAT_L)
    cap = U.lay_highlight_cap(0.90)
    wear = U.lay_ash_dust(0.10, 11, 0.3, coat_l)
    st = {}
    st["shirt"] = dict(col=OAT_L, weave=0.04, slub=0.06, mottle=0.06, density=0.35, layers=[U.lay_linen_folds(0.22, 0.07)])
    tr = [U.lay_sewn_seams((0.0,), 0.8, 1.08), U.lay_creases(4, 0.4, 25, 0.10), U.lay_hem_wear(0.4, 0.08, 29)]
    for s in ("Left", "Right"):
        st["trousers_" + s] = dict(col="#4A3E33", weave=0.05, weave_period=0.028, diag=True, mottle=0.07, density=0.7,
                                   layers=tr)
    st["coat_torso"] = dict(col=coat_c, weave=0.02, mottle=0.08, fold_amount=0.12, layers=[
        lay_quilt(0.19, coat_l), wear, U.lay_band("edges", 0.05, coat_d, OCHRE, motif="dots", motif_col=OCHRE,
                                                  spacing=0.07, motif_size=0.2, lines=1),
        lay_toggles((0.16, 0.34, 0.52, 0.70)), cap])
    st["coat_skirt"] = dict(col=coat_c, weave=0.02, mottle=0.08, fold_amount=0.28, ridge=0.5, layers=[
        lay_quilt(0.21, coat_l), wear, U.lay_side_fold((-0.6, 0.6), top_frac=0.0),
        U.lay_band("bottom", 0.13, coat_d, OCHRE, motif="diamonds", motif_col=OCHRE, spacing=0.15, offset=0.03,
                   motif_size=0.30),
        U.lay_band("edges", 0.06, coat_d, OCHRE, motif="dots", motif_col=OCHRE, spacing=0.08, motif_size=0.2, lines=1),
        U.lay_hem_wear(0.4, 0.10, 43), cap])
    st["lining_coat"] = dict(col=coat_l, weave=0.02, mottle=0.07, fold_amount=0.18, density=0.4, edge_light=0.0, layers=[])
    st["sleeve"] = dict(col=coat_c, weave=0.02, mottle=0.08, fold_amount=0.30, ridge=0.5, layers=[
        lay_quilt(0.17, coat_l), wear, U.lay_sewn_seams((0.0,), 0.76, 1.12), U.lay_creases(5, 0.35, 49, 0.12), cap])
    st["cloak"] = dict(col=M, weave=0.03, slub=0.05, mottle=0.08, fold_amount=0.26, relief=0.5, ridge=0.55, layers=[
        U.lay_linen_folds(0.42, 0.08), U.lay_ash_dust(0.10, 55, 0.3, ML), U.lay_creases(10, 0.6, 57, 0.14),
        U.lay_sewn_seams((-0.62, -0.2, 0.2, 0.62), 0.74, 1.12),
        lay_firs(TD, TL, 0.24, seed=5, sizes=(0.25, 0.85)),
        U.lay_band("bottom", 0.16, TD, TL, motif="diamonds", motif_col=TL, spacing=0.17, offset=0.04, motif_size=0.30),
        U.lay_band("bottom", 0.11, TD, TL, motif="diamonds", motif_col=TL, spacing=0.15, offset=2.50, motif_size=0.28),
        U.lay_band("bottom", 0.018, OCHRE, OCHRE, motif="dots", motif_col=OCHRE, lines=0, spacing=1, offset=2.46),
        U.lay_band("bottom", 0.018, OCHRE, OCHRE, motif="dots", motif_col=OCHRE, lines=0, spacing=1, offset=0.215),
        U.lay_band("edges", 0.085, TD, TL, motif="diamonds", motif_col=TL, spacing=0.12, motif_size=0.26, lines=2),
        U.lay_band("edges", 0.014, OCHRE, OCHRE, motif="dots", motif_col=OCHRE, lines=0, spacing=1, offset=0.095),
        U.lay_hem_wear(0.5, 0.12, 59), U.lay_band_shadows([(0.04, 0.20)], edges=0.10), cap])
    st["lining_cloak"] = dict(col=fr[1][0][0], weave=0.0, mottle=0.1, fold_amount=0.18, edge_light=0.0, layers=[
        lay_fur(fr[1][2][0], fr[1], fr[2], size=(0.25, 0.4)), lambda cv: cv.mul(np.full_like(cv.V, 1.2))])
    for k in "abc":
        st["sprig_" + k] = dict(col=SPRUCE, fold_amount=0, edge_light=0.0, density=2.2, layers=[
            lay_sprig(0.42 if swag() else 0.10, ord(k), SPRIG_GREENS[k])])
    st["garland_core"] = dict(col=SPRUCE_D, fold_amount=0, edge_light=0.0, density=1.6, layers=[
        lay_needles(), lambda cv: cv.mul(np.full_like(cv.V, 0.85))])
    st["cone"] = dict(col="#6B4A2E", fold_amount=0, edge_light=0.0, density=2.0, layers=[lay_cone()])
    st["berry"] = dict(col="#A83A22", weave=0, mottle=0.12, fold_amount=0, edge_light=0.4, density=1.5, layers=[])
    st["bulb"] = dict(col="#FFB35C", weave=0, fold_amount=0, edge_light=0.0, density=1.5, layers=[lay_bulb()])
    st["bulb_lit"] = dict(st["bulb"])
    st["socket"] = dict(kind="brass", col=BRASS, patina=0.2, density=1.5)
    st["fur_collar"] = dict(col=fr[0], fold_amount=0, edge_light=0.0, density=1.1, layers=[lay_fur(*fr, along="u")])
    st["fur_lock"] = dict(col=fr[0], fold_amount=0, edge_light=0.0, density=0.8, layers=[
        lay_fur(fr[1][2][0], fr[1], fr[2], size=(0.12, 0.26), flip=True), lambda cv: cv.mul(0.85 + 0.25 * cv.V)])
    st["cuff_fur"] = dict(col=fr[0], fold_amount=0, edge_light=0.0, density=1.0, layers=[lay_fur(*fr, along="u",
                                                                                              size=(0.10, 0.18))])
    st["belt"] = dict(kind="leather", col=LEATHER, layers=[U.lay_scuffs(0.10, 69)])
    st["pouch"] = dict(kind="leather", col=LEATHER_L, layers=[U.lay_scuffs(0.14, 75)])
    st["pouch_flap"] = dict(kind="leather", col=LEATHER, layers=[U.lay_scuffs(0.14, 77)])
    st["mitten"] = dict(kind="leather", col="#6A4A33", density=1.2, layers=[
        U.lay_scuffs(0.14, 78), U.lay_sewn_seams((-0.5, 0.0, 0.5), 0.7, 1.15)])
    st["boot"] = dict(kind="leather", col=LEATHER, layers=[U.lay_scuffs(0.14, 79)])
    st["boot_shaft"] = dict(col="#6B6152" if not swag() else "#54504A", weave=0.0, mottle=0.12, fold_amount=0, layers=[
        U.lay_scuffs(0.12, 81), U.lay_creases(4, 0.25, 83, 0.12), U.lay_lacing(0.04, 0.62, 0.10, OCHRE, n=6, eyelet=BRASS,
                                                                              cord=0.014),
        U.lay_sewn_seams((-0.35, 0.35), 0.72, 1.12)])
    for k, c in (("lace", OCHRE), ("cord", OCHRE_D), ("fringe", sc)):
        st[k] = dict(col=c, weave=0.0, mottle=0.08, fold_amount=0, layers=[])
    st["scarf_loop"] = dict(col=sc, weave=0, mottle=0.08, fold_amount=0, density=1.2, layers=[
        lay_knit([(0.12, 0.20, sc2), (0.45, 0.53, sc2), (0.78, 0.86, sc2)], 0.055)])
    st["scarf_end"] = dict(col=sc, weave=0, mottle=0.08, fold_amount=0, density=1.2, layers=[
        lay_knit([(0.05, 0.13, sc2), (0.17, 0.21, sc3), (0.25, 0.33, sc2)], 0.05)])
    st["scarf_back"] = dict(col=sc3, weave=0.04, mottle=0.08, fold_amount=0, density=0.4, layers=[])
    st["brass"] = dict(kind="brass", col=BRASS, patina=0.18)
    st["brooch"] = dict(kind="brass", col=BRASS, patina=0.35, density=1.6, layers=[
        lambda cv: cv.mul((0.78 + 0.32 * np.cos(cv.U * 2 * math.pi * 8) * np.clip(1.2 - np.abs(cv.V - 0.75) * 4, 0, 1)
                           - 0.35 * np.exp(-((cv.V - 0.45) / 0.05) ** 2)).astype(np.float32))])
    st["bell"] = dict(kind="brass", col="#C79A4B", patina=0.10, density=1.6, layers=[
        lambda cv: cv.mul((1 - 0.65 * np.exp(-((cv.V - 0.42) / 0.035) ** 2)
                           - 0.6 * ((np.abs((cv.U * 2) % 1 - 0.5) < 0.05) & (cv.V < 0.40))).astype(np.float32))])
    st["chainlinks"] = dict(kind="brass", col=BRASS, patina=0.08, engrave=U.engrave_links(), density=0.6)
    st["wood_star"] = dict(col="#9A6F43", weave=0, mottle=0.12, fold_amount=0, edge_light=0.35, density=1.6, layers=[
        U.lay_lines_v(0.02, "#6E4C2C", 0.004)])
    return st


# ---------------------------------------------------------------------------------------------------------------


def outfit(body):
    hb = K.head_bvh(body)
    pcs = shirt() + coat()
    fit_body(body, {p.name: p for p in pcs})
    bt, mt = boots(), mittens()
    under = [p for p in pcs + bt + mt if p.kind == "grid" and p.name.startswith(
        ("coat_skirt", "trousers", "sleeve", "boot", "mitten", "cuff"))]
    ml, lights = mantle_layer(hb, body, under, [p for p in pcs if p.name == "coat_torso"])
    pcs += ml + brooch(ml[0]) + belt() + scarf(hb) + mt + bt
    for p in pcs:
        if p.kind == "grid":
            p.measure()
    return pcs, lights


def fit_body(body, al):
    """Points that sit in the body in the rest, walk or run pose move out the shortest way (the kit's fit)."""
    fr = K.pose_frames(body, ("UpperTorso", "LeftUpperArm", "RightUpperArm"))
    for n in ("shirt_torso", "coat_torso"):
        K.push_out_body(al[n].rows, fr, al[n].weights, lambda q: Vector((-math.copysign(1, q.x), 0, 0)), reach=0.16,
                        tol=0.01)
    for sd, sx in (("Left", 1.0), ("Right", -1.0)):
        fr = K.pose_frames(body, ("UpperTorso", sd + "UpperArm"))
        p = al["sleeve_" + sd]
        K.push_out_body(p.rows, fr, p.weights, Vector((sx, 0, 0)))
        fr = K.pose_frames(body, ("LowerTorso", sd + "UpperLeg", sd + "LowerLeg"))
        p = al["trousers_" + sd]
        K.push_out_body(p.rows, fr, p.weights, lambda q, sx=sx: Vector((q.x - sx * 0.34, q.y, 0)).normalized(),
                        reach=0.12, tol=0.01)
    fr = K.pose_frames(body, ("LowerTorso", "LeftUpperLeg", "RightUpperLeg", "LeftLowerLeg", "RightLowerLeg"))
    p = al["coat_skirt"]
    K.push_out_body(p.rows, fr, p.weights, lambda q: Vector((q.x, q.y, 0)).normalized(), reach=0.2, tol=0.036)


def cull_backfaces(mats):
    """Roblox draws front faces only: the renders must too."""
    for m in mats.values():
        nt = m.node_tree
        out = nt.nodes["Material Output"]
        geo, mix, tr = (nt.nodes.new("ShaderNode" + n) for n in ("NewGeometry", "MixShader", "BsdfTransparent"))
        nt.links.new(geo.outputs["Backfacing"], mix.inputs[0])
        nt.links.new(nt.nodes["Principled BSDF"].outputs[0], mix.inputs[1])
        nt.links.new(tr.outputs[0], mix.inputs[2])
        nt.links.new(mix.outputs[0], out.inputs["Surface"])


TITLES = {
    "v1a": "Zimowe Swieto v1a - owsiana peleryna, girlanda na skos z lewego barku poza prawy brzeg, brazowe futro",
    "v3": "Zimowe Swieto v3 - owsiana peleryna, gruba girlanda swierkowa na skos poza obrys, swiatelka, szyszki, dzwonki",
    "v4": "Zimowe Swieto v4 - girlanda ze swierku od piersi przez lewy bark do prawego brzegu, lampki w oprawkach",
    "v5": "Zimowe Swieto v5 - girlanda lezy na piersi, barku i plaszczu, opada z jego brzegiem; peleryna blizej plecow",
    "v2": "Zimowe Swieto v2 - gruba girlanda swierkowa na skos, wycieta poza obrys, swiatelka, szyszki, jarzebina, dzwonki",
    "v1b": "Zimowe Swieto v1b - peleryna zmierzch, girlanda zwisajaca przez oba barki, koniec po lewym brzegu",
}


def build_variant(variant, templates, out, render=True, fast=False, check=True):
    global VARIANT
    VARIANT = variant
    U.VARIANT = "v2"
    G.ROW_UNIFORM = True
    lclib.clear()
    body = cialo_b.build(templates)
    pcs, lights = outfit(body)
    sty = styles()
    K.SLOT_PROPS["leather"] = (0.68, 0.0, 0.0, 0.0)
    K.SLOT_PROPS["silk"] = (0.8, 0.0, 0.0, 0.0)
    K.SLOT_PROPS["fur"] = (0.95, 0.0, 0.10, 0.0)
    K.CFG.update({"bg": dye()[1], "shadow_prefixes": ("chain_", "brooch", "belt_bell", "wood_star", "pouch", "scarf_end"),
                  "shadow_rims": (), "receivers": ("L1_Spodnia", "L2_Kaftan", "L3_Plaszcz", "L4_Pas"),
                  "glow": [], "glow_col": (1.0, 0.62, 0.30),
                  "title_roblox": f"Zimowe Swieto {variant} - tylko mapy Roblox (kolor, normal, MR): bez emisji i Neonow"})
    K.EMISSION = 1.6  # what the Neon beads over the painted drops give in the game; roblox_render turns it off
    for p in pcs:
        p.dens = sty[p.style].get("density", 1.0)
        if p.kind == "grid" and p.uvmode == "norm" and p.H > 4 * p.W:
            p.dens *= 0.4
    density = G.pack(pcs, ATLAS, mode="guillotine", pad=4, fill=0.03)
    albedo, height = K.paint_atlas(pcs, sty, density)
    mx = albedo.max(axis=2, keepdims=True)
    albedo = albedo * np.where(mx > 0.92, (0.92 + (mx - 0.92) * 0.3) / np.maximum(mx, 1e-4), 1.0)
    os.makedirs(out, exist_ok=True)
    atlas_img = K.to_image("zs_albedo", albedo)
    ao_img = bpy.data.images.new("zs_ao", ATLAS, ATLAS, alpha=False)
    ao_img.colorspace_settings.name = "Non-Color"
    layers = {}
    for p in pcs:
        layers.setdefault(p.layer, []).append(p)
    npath = os.path.join(out, f"{variant}_normal.png")
    Image.fromarray((np.clip(K.normal_map(height, 5.0), 0, 1) * 255).astype(np.uint8), "RGB").save(npath)
    nrm = bpy.data.images.load(npath)
    nrm.colorspace_settings.name = "Non-Color"
    mr_img = bpy.data.images.new("zs_mr", 8, 8)
    em_img = bpy.data.images.new("zs_em", 8, 8)
    mats = K.make_layer_materials(sorted(layers), atlas_img, mr_img, em_img, ao_img, nrm)
    objs, tris = [], {}
    for ln in sorted(layers):
        ob, t = G.make_object(ln, layers[ln], ATLAS, K.SLOTS, [mats[ln]], body.arm)
        objs.append(ob)
        tris[ln] = t
    total = sum(tris.values())
    print(f"[{variant}] triangles {tris} total {total}  density {density:.1f}")
    mr, em = K.property_maps(pcs, objs)
    mrpath, empath = os.path.join(out, f"{variant}_mr.png"), os.path.join(out, f"_em_{variant}.png")
    Image.fromarray((mr * 255).astype(np.uint8), "RGB").save(mrpath)
    Image.fromarray((em * 255).astype(np.uint8), "L").convert("RGB").save(empath)
    em_c = albedo * np.asarray(Image.open(empath).convert("L").resize((ATLAS, ATLAS)), np.float32)[..., None] / 255.0
    em_all = K.to_image("zs_emc", em_c)
    for m in mats.values():
        for n in m.node_tree.nodes:
            if n.type == "TEX_IMAGE" and n.image is mr_img:
                n.image = bpy.data.images.load(mrpath, check_existing=True)
                n.image.colorspace_settings.name = "Non-Color"
            elif n.type == "TEX_IMAGE" and n.image is em_img:
                n.image = em_all
    clip = K.check_clipping(body, objs) if check else {}
    K.bake_ao(objs, ao_img, 12 if fast else 32)
    ao = K.read_image(ao_img)[..., 0]
    aoa = np.where(ao < 0.999, ao, 1.0)
    shade = 0.58 + 0.42 * np.clip(K.blur(aoa, 1.2), 0, 1) ** 0.9
    for p in pcs:
        lite = p.slot in ("linen", "fur") and not p.name.startswith("garland")
        for rect, k in ((p.rect, lite), (p.rect_in, True)):
            if rect is not None and k:
                x, y, w, h = [int(v) for v in rect]
                sl = (slice(max(0, y - 4), y + h + 4), slice(max(0, x - 4), x + w + 4))
                shade[sl] = 0.74 + 0.26 * np.clip(K.blur(aoa[sl], 2.0), 0, 1) ** 0.8
        if p.style in ("cloak", "boot_shaft"):  # broad soft shade only: a full bake read as dirt under the garland and the arms
            x, y, w, h = [int(v) for v in p.rect]
            sl = (slice(max(0, y - 4), y + h + 4), slice(max(0, x - 4), x + w + 4))
            shade[sl] = 0.86 + 0.14 * np.clip(K.blur(aoa[sl], 5.0), 0, 1)
        if p.style in ("bulb", "bulb_lit", "socket", "sprig_a", "sprig_b", "sprig_c", "fur_lock", "berry", "cone"):  # shared texels: the bake would write one part's AO on all
            x, y, w, h = [int(v) for v in p.rect]
            shade[max(0, y - 4):y + h + 4, max(0, x - 4):x + w + 4] = 1.0
    final = albedo * shade[..., None] * (1 - K.contact_shadows(pcs, objs, density))[..., None]
    apath = os.path.join(out, f"{variant}_atlas.png")
    Image.fromarray((np.clip(final, 0, 1) * 255).astype(np.uint8), "RGB").save(apath)
    atlas2 = bpy.data.images.load(apath)
    for m in mats.values():
        for n in list(m.node_tree.nodes):
            if n.type == "TEX_IMAGE" and n.image is atlas_img:
                n.image = atlas2
            elif n.type == "TEX_IMAGE" and n.image is ao_img:
                m.node_tree.nodes.remove(n)
    # the dye mask: white = the cloak's cloth (its trim, embroidery and berries keep their colour: near the main hue)
    mask = np.zeros((ATLAS, ATLAS), np.float32)
    M, MD, ML = (P.hexf(c) for c in dye())
    for p in pcs:
        if p.style == "cloak":
            x, y, w, h = [int(v) for v in p.rect]
            a = albedo[y:y + h, x:x + w]
            chroma = a / np.maximum(a.sum(axis=2, keepdims=True), 1e-3)
            dist = np.min([np.abs(chroma - c / c.sum()).sum(axis=2) for c in (M,)], axis=0)
            mask[y:y + h, x:x + w] = np.clip(1.6 - dist / 0.07, 0, 1)
    Image.fromarray((mask * 255).astype(np.uint8), "L").save(os.path.join(out, f"{variant}_maska.png"))
    glb = os.path.join(out, f"{variant}_zimowe_swieto.glb")
    bpy.ops.object.select_all(action="DESELECT")
    for name, ob in body.parts.items():
        if name != "Head":
            ob.select_set(True)
    for ob in objs + [body.arm]:
        ob.select_set(True)
    ems = []  # no emission in the GLB (layered clothing has none): unlinked for the export only
    for m in mats.values():
        sock = m.node_tree.nodes["Principled BSDF"].inputs["Emission Color"]
        ems.append((m.node_tree, sock.links[0].from_socket, sock))
        m.node_tree.links.remove(sock.links[0])
        m.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 0.0
    bpy.ops.export_scene.gltf(filepath=glb, export_format="GLB", use_selection=True, export_animations=False)
    for nt, src, sock in ems:
        nt.links.new(src, sock)
        sock.node.inputs["Emission Strength"].default_value = K.EMISSION
    os.remove(empath)
    cull_backfaces(mats)
    res = {"tris": tris, "total": total, "density": density, "pieces": [p.name for p in pcs],
           "widths": K.silhouette_widths(objs), "widths_trunk": U.trunk_widths(objs),
           "lights": [{"poz": [round(c, 3) for c in q], "srednica": round(0.17 * sz, 3), "wagi": {b: round(v, 2) for b, v in w.items() if v > 0.02}}
                      for q, w, sz in lights],
           "clip": {pose: sum(v for k, v in clip.items() if k[0] == pose) for pose in ("rest", "walk", "run")},
           "clip_pieces": {f"{k[0]}:{k[1]}>{k[2]}": v for k, v in clip.items()}}
    if not render:
        return res
    K.sheet_render(body, out, f"{variant}_widoki.png", TITLES.get(variant, f"Zimowe Swieto {variant}"))
    K.closeup_render(out, f"{variant}_zblizenie_tyl.png", 160.0, Vector((0, 0.2, 0.75)), 9.0)
    if not os.environ.get("ZS_QUICK"):
        K.closeup_render(out, f"{variant}_zblizenie.png")
        K.closeup_render(out, f"{variant}_zblizenie_girlanda.png", 150.0, Vector((0, 0.4, 1.2)), 5.2)
    K.player_render(body, out, f"{variant}_kamera_gracza.png", 160.0, "kamera gracza: zza plecow, 35 st., 35 studow, chod")
    if os.environ.get("ZS_QUICK"):
        return res
    K.player_render(body, out, f"{variant}_kamera_przod.png", -30.0, "kamera gracza: z przodu, 35 st., 35 studow, chod")
    sliders_render(body, objs, out, f"{variant}_suwaki.png")
    K.roblox_render(body, out, mats, f"{variant}_roblox_mapy.png")
    return res


def sliders_render(body, objs, out, name):
    """Body sliders width 1.1 / depth 1.2: the layers follow the cage (all of them scaled the same way), so anything
    in the cloak's layer stays on the cloak; rows: 1.0/1.0 and 1.1/1.2, back, 3/4 back, side."""
    import mathutils
    sc = bpy.context.scene
    cam = K.setup_scene((340, 500), 28)
    root = bpy.data.objects.new("sliders", None)
    lclib.link(root)
    ob_all = [o for o in bpy.data.objects if o.type in ("MESH", "ARMATURE") and o.parent is None]
    for o in ob_all:
        o.parent = root
    tmp = os.path.join(out, "_t.png")
    ims = []
    for sx, sy, lab in ((1, 1, "1,0 / 1,0"), (1.1, 1.2, "szer. 1,1 / gl. 1,2")):
        root.scale = mathutils.Vector((sx, sy, 1))
        bpy.context.view_layer.update()
        for yaw, vn in ((180, "tyl"), (140, "3/4 tyl"), (90, "bok"), (-35, "3/4")):
            y = math.radians(yaw)
            d = Vector((math.sin(y), -math.cos(y), 0.18)).normalized()
            cam.location = Vector((0, 0, 0.65)) + d * 12
            cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
            ims.append(K.label(K.render_to(tmp), lab + " " + vn))
    root.scale = (1, 1, 1)
    for o in ob_all:
        o.parent = None
    bpy.data.objects.remove(root)
    sheet = Image.new("RGB", (340 * 4, 1000))
    for i, im in enumerate(ims):
        sheet.paste(im, (i % 4 * 340, i // 4 * 500))
    sheet.save(os.path.join(out, name))
    del sc


def measurements(v, r):
    def n(pre):
        return sum(1 for q in r["pieces"] if q.startswith(pre))
    return {"rzecz": "postac.zimowe_swieto", "wersja": v, "cialo": "postac.cialo_b v3", "trojkaty_warstwy": r["tris"],
            "trojkaty_razem": r["total"], "limity": {"stroj": 11700, "warstwa": 4000},
            "w_limicie": r["total"] <= 11700 and max(r["tris"].values()) <= 4000,
            "materialy": ["welna plaszcza", "pikowany kaftan", "futro", "skora", "mosiadz", "swierk", "dzianina szala"],
            "akcesoria": {"girlanda": 1, "galazki": sum("_sprig_" in q for q in r["pieces"]),
                          "szyszki": sum("_cone_" in q for q in r["pieces"]),
                          "jarzebina": sum("_berry_" in q for q in r["pieces"]),
                          "swiatelka": sum("_bulb_" in q for q in r["pieces"]), "dzwoneczki": sum("_bell_" in q for q in r["pieces"]),
                          "szal": 1, "rekawice": 2, "zapinka z lancuszkiem": 1, "pas z klamra": 1, "sakwa": n(("pouch",)) // 2,
                          "drewniana gwiazda": 1},
            "barwienia": {k: list(c) for k, c in DYES.items()}, "neon": r["lights"],
            "tekstury": {"atlas": 1024, "normal": 1024, "mr": 512, "maska": f"{v}_maska.png"},
            "szerokosci_studs": r["widths"], "szerokosci_bez_rak_studs": r["widths_trunk"],
            "gestosc_tekseli_px_na_stud": round(r["density"], 1),
            "przebicia": dict(r["clip"], elementy=r["clip_pieces"],
                              metoda="wierzcholki stroju w ciele glebiej niz 0.012 (rest, walk, run)")}


def dye_sheet(variant, templates, out):
    """All 4 dyes (the whole atlas painted again for each): 3/4 front and 3/4 back at rest, the back in the walk."""
    global DYE
    tmpd = os.path.join(out, "_dye")
    cells = []

    def shots(body, _out, _name, _title):
        cam = K.setup_scene((340, 500), 28)
        for pose, yaw in (("rest", -35), ("rest", 160), ("walk", 180)):
            K.set_pose(body, pose)
            y = math.radians(yaw)
            d = Vector((math.sin(y), -math.cos(y), 0.18)).normalized()
            cam.location = Vector((0, 0, 0.65)) + d * 12
            cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
            cells.append(K.label(K.render_to(os.path.join(tmpd, "_t.png")), f"{DYE} {dye()[0]}" if yaw == -35 else ""))
        K.set_pose(body, "rest")
        raise StopIteration
    keep, K.sheet_render = K.sheet_render, shots
    for DYE in DYES:
        try:
            build_variant(variant, templates, tmpd, True, True, False)
        except StopIteration:
            pass
    K.sheet_render, DYE = keep, None
    sheet = Image.new("RGB", (340 * 6, 1000))
    for i, im in enumerate(cells):
        sheet.paste(im, (i % 6 * 340, i // 6 * 500))
    sheet.save(os.path.join(out, f"{variant}_barwienia.png"))
    import shutil
    shutil.rmtree(tmpd)


def main():
    global DYE
    import argparse

    ap = argparse.ArgumentParser()
    ap.add_argument("--templates", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--variant", default=LAST)
    ap.add_argument("--dye", choices=sorted(DYES))
    ap.add_argument("--dye-sheet", action="store_true", help="only the 4 dyes: the outfit's front and back for each")
    ap.add_argument("--no-render", action="store_true")
    ap.add_argument("--fast", action="store_true")
    args = ap.parse_args()
    if args.dye_sheet:
        dye_sheet(args.variant, args.templates.rstrip("/") + "/", args.out)
        return
    DYE = args.dye
    r = build_variant(args.variant, args.templates.rstrip("/") + "/", args.out, not args.no_render, args.fast)
    print({k: r[k] for k in r if k not in ("pieces", "lights")})
    with open(os.path.join(args.out, f"{args.variant}_pomiary.json"), "w", encoding="utf-8") as fh:
        json.dump(measurements(args.variant, r), fh, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
