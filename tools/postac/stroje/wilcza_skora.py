"""Outfit "Wilcza Skóra" (postac.wilcza_skora, was outfit_hunter_wolfpelt): a Hunter's cheaper outfit on body B v3.

Signature: a whole wolf hide thrown over the back: the dark stripe of the spine runs from the tail up between the
shoulders and bends to the wolf's head, which lies flat on the LEFT shoulder with its eyes closed; the front legs are
tied on the chest, the hind legs hang at the hips, the bushy tail swings behind down to the knees. A quiver lies
across the back under the hide (a ridge in it), its arrows stand over the right shoulder.

Layers (one 1024 atlas): L1_Spodnia (grey wool shirt, green-grey trousers), L2_Kamizela (leather vest), L3_Skora (the
hide), L4_Leb (its head, front and hind legs, the knot), L5_Ogon (the tail: rigid on its own bone Tail -> TailEnd,
swings like the Pilgrim's hood tail), L6_Kolczan (quiver, rigid on UpperTorso), L7_Pas (sash, belt, knife, snares,
pouch, necklace), L8_Rece (bracers, fur cuffs), L9_Buty (boots, fur tops).

Fur: strands painted along the lie of the hair (fur_paint) and tufts cut from the same texture: a tuft samples the
hide where it grows and takes the hide's own normals, so it breaks the outline without reading as a stuck-on petal.

Versions: v1a the hide straight over both shoulders, moss sash; v1b the hide on a slant over the left shoulder only,
rust sash; v2 the straight hide with
v1b's bent stripe; v3 a deeper wolf's head with a stop and cheek locks, a shorter tail and hind legs that keep
off the legs, a darker boot fur (v2 as it was: git 55a3b3fc8; accepted); v4 (default) v3 polished for the game: the head
flatter with a dark crown and pale cheeks, a mat nose, a thicker and longer tail with a pale root, the sash in the dye
mask, fewer triangles.

CLI: /tmp/bpyenv/bin/python -I tools/postac/stroje/wilcza_skora.py --templates DIR --out DIR [--variant V]
     [--no-render] [--quick] [--only sheet,close,...] [--old PNG --other GLB]
The kit (geometry, painter, renders, clipping) is uczen_akademii's, some helpers are zimowe_swieto's: imported.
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

import numpy as np  # noqa: E402
from PIL import Image, ImageDraw, ImageFilter  # noqa: E402

import cialo_b  # noqa: E402
import lclib  # noqa: E402
import uczen_akademii as U  # noqa: E402
import zimowe_swieto as ZS  # noqa: E402
from uczen_akademii import G, K, P, Piece, X, Y, Z, ss, interp, lerp  # noqa: E402

ATLAS = K.ATLAS
LAST = "v4"
VARIANT = LAST

GREY, SADDLE, CREAM, TAN = "#8E8A84", "#4E4A48", "#CDC3B0", "#9A8468"
WOOL, WOOL_D, WOOL_L = "#8B8882", "#585653", "#B3AFA5"
VEST, VEST_D, VEST_L = "#54402F", "#30231A", "#7E644C"
LEATHER, LEATHER_L = "#43301F", "#6B4C34"
TROUSER = "#434C46"
MOSS, MOSS_D, MOSS_L = "#5F6B3A", "#353B22", "#83836A"
EAR_IN = "#4E4A48"
RUST, RUST_D, RUST_L = "#9A4A2A", "#5E2A1A", "#C98A58"
BONE = "#D6C9A9"
BRASS = "#A8843C"


def slant():
    return VARIANT == "v1b"


def v4():
    return VARIANT == "v4"


def accent():
    return (RUST, RUST_D, RUST_L) if slant() else (MOSS, MOSS_D, MOSS_L)


# ---------------------------------------------------------------------------------------------------------------
# the fur painter


def fur_paint(cv, zone, flow, size=(0.10, 0.20), cover=5.0, fan=0.16, root=0.56, tip=1.20, seed=1, relief=1.0):
    """Strands of hair in small converging locks. zone(U, V) -> h x w x 3 colours, flow(u, v) -> the way the hair lies
    (dx across, dy down, in studs). Every strand dark at the root, its zone's colour in the middle, lighter at the
    tip; the locks up the hair are painted later (they lie over the roots below them)."""
    r = random.Random(seed)
    col = zone(cv.U, cv.V).astype(np.float32)
    n1 = P.value_noise(cv.h, cv.w, max(6, cv.ppu * 0.16), cv.rng)[..., None]
    col = np.clip(col * (1 + 0.10 * n1), 0, 1)
    lay = Image.fromarray((np.clip(col * root, 0, 1) * 255).astype(np.uint8), "RGB")
    hl = Image.new("L", (cv.w, cv.h), 40)
    d, dh = ImageDraw.Draw(lay), ImageDraw.Draw(hl)
    lm = (size[0] + size[1]) / 2 * cv.ppu
    per = 8
    sw = max(1.0, 0.0085 * cv.ppu)
    n = int(cover * cv.w * cv.h / (lm * 0.62 * per * sw * 1.3))
    pts = []
    for _ in range(n):
        u, v = r.uniform(-0.03, 1.03), r.uniform(-0.03, 1.06)
        fx, fy = flow(u, v)
        L = math.hypot(fx, fy) or 1.0
        pts.append((v + r.uniform(-0.01, 0.01), u, v, fx / L, fy / L))
    pts.sort(key=lambda q: q[0])  # from the hem up
    for _, u, v, fx, fy in pts:
        x, y = u * cv.w, (1 - v) * cv.h
        c = col[min(cv.h - 1, max(0, int(y + fy * lm * 0.35))), min(cv.w - 1, max(0, int(x + fx * lm * 0.35)))]
        a0 = math.atan2(fy, fx) + r.gauss(0, 0.20)
        L = r.uniform(*size) * cv.ppu
        wd = L * r.uniform(0.16, 0.30)
        tone = r.uniform(0.89, 1.10)
        curl = r.uniform(-0.28, 0.28)
        nx, ny = -math.sin(a0), math.cos(a0)
        tx, ty = x + math.cos(a0 + curl) * L, y + math.sin(a0 + curl) * L
        for k in range(per):
            f = (k + 0.5) / per * 2 - 1
            f2 = f * r.uniform(0.7, 1.0)
            bx, by = x + nx * f2 * wd * 0.5, y + ny * f2 * wd * 0.5
            e = r.uniform(0.70, 1.02) - 0.18 * abs(f)
            ex = lerp(bx, tx + nx * f * wd * 0.35 * fan / 0.16, e)
            ey = lerp(by, ty + ny * f * wd * 0.35 * fan / 0.16, e)
            mx = (bx + ex) / 2 + math.cos(a0) * L * 0.05 - nx * curl * L * 0.10
            my = (by + ey) / 2 + math.sin(a0) * L * 0.05 - ny * curl * L * 0.10
            t = tone * r.uniform(0.90, 1.10) * (1.05 - 0.13 * (f > 0.35) + 0.05 * (f < -0.3))
            q1 = (lerp(bx, mx, 0.7), lerp(by, my, 0.7))
            q2 = (lerp(mx, ex, 0.55), lerp(my, ey, 0.55))
            w = max(1, int(round(sw * r.uniform(0.8, 1.5))))
            d.line((bx, by, *q1), fill=P.rgb8(c * t * (root + 0.22)), width=w)
            d.line((*q1, *q2), fill=P.rgb8(c * t), width=w)
            d.line((*q2, ex, ey), fill=P.rgb8(np.clip(c * t * tip, 0, 0.93)), width=max(1, w - 1))
            h0 = int(120 * r.uniform(0.8, 1.2))
            dh.line((bx, by, *q1), fill=int(h0 * 0.55), width=w)
            dh.line((*q1, *q2), fill=int(h0 * 1.1), width=w)
            dh.line((*q2, ex, ey), fill=int(min(255, h0 * 1.45)), width=max(1, w - 1))
    cv.img = np.asarray(lay, np.float32) / 255.0
    h = np.asarray(hl.filter(ImageFilter.GaussianBlur(1.1)), np.float32) / 255.0
    cv.hgt = ((h - 0.45) * 0.75 * relief).astype(np.float32)


def mixc(a, b, k):
    return a * (1 - k[..., None]) + b * k[..., None]


def spine_u(v):
    """Where the spine runs on the hide's canvas: down the middle, bending to the left shoulder (u 0) near the top."""
    if slant():
        return 0.5 - 0.30 * ss(0.45, 1.0, v)
    if VARIANT == "v1a":
        return 0.5 - 0.20 * ss(0.66, 1.0, v)
    return 0.5 - 0.30 * ss(0.55, 0.97, v)


def hide_zone(U_, V_):
    """A real wolf's coat: a near-black saddle down the spine, ash-grey flanks, a tan flush, cream towards the belly
    (the hide's outer edges), a pale collar behind the neck. Every border broken by noise."""
    rng = np.random.default_rng(5)
    h, w = U_.shape
    n = P.value_noise(h, w, max(8, w * 0.07), rng) * 0.6 + P.value_noise(h, w, max(5, w * 0.03), rng) * 0.4
    sp = np.vectorize(spine_u)(V_[:, 0])[:, None]
    x = np.abs(U_ - sp) * 2 + n * 0.10
    grey, dark, cream, tan = (P.hexf(c) for c in (GREY, SADDLE, CREAM, TAN))
    col = np.broadcast_to(grey, (h, w, 3)).copy()
    # the saddle: wide over the shoulder blades and the loins, narrow between
    wd = 0.25 + 0.14 * np.exp(-((V_ - 0.62) / 0.13) ** 2) + 0.10 * np.exp(-((V_ - 0.22) / 0.13) ** 2)
    col = mixc(col, dark * 0.92, np.clip((wd - x) / 0.10, 0, 1))
    col = mixc(col, dark * 0.62, np.clip((0.15 - x) / 0.10, 0, 1) * 0.9)
    band = np.exp(-((x - wd - 0.20) / 0.13) ** 2)
    col = mixc(col, tan, band * (0.35 + 0.2 * n))
    e = np.minimum(U_, 1 - U_) * 2 + n * 0.07
    col = mixc(col, cream, np.clip((0.34 - e) / 0.20, 0, 1))
    # the haunches pale at the hem, the loins dark down to the tail (the light tail stands out on them)
    col = mixc(col, cream * 0.92, np.clip((0.075 + 0.03 * n - V_) / 0.07, 0, 1) * 0.6 * np.clip((x - 0.30) / 0.15, 0, 1))
    ruff = np.exp(-((V_ - 0.90 - 0.03 * n) / 0.055) ** 2)
    col = mixc(col, cream * 0.9, ruff * 0.55 * np.clip(x / 0.3, 0.25, 1))
    if not slant():  # the left shoulder darker round the wolf's head: its pale cheeks stand out on it
        col = mixc(col, dark * 1.12, np.exp(-((U_ - 0.09) / 0.17) ** 2) * np.clip((V_ - 0.60 + 0.05 * n) / 0.14, 0, 1) * 0.72)
    return col


def hide_flow(u, v):
    x = (u - spine_u(v)) * 2
    return 1.15 * x + (0.35 * ss(0.72, 1.0, v) if x > -0.2 else 0.0), 1.0


def lay_pelt_fur(seed=3):
    def f(cv):
        fur_paint(cv, hide_zone, hide_flow, (0.12, 0.24), 5.5, seed=seed)
        # the hollow along both sides of the spine, the raised spine
        sp = np.vectorize(spine_u)(cv.V[:, 0])[:, None]
        x = np.abs(cv.U - sp) * 2
        cv.mul(1 - 0.13 * np.exp(-((x - 0.27) / 0.10) ** 2) + 0.07 * np.exp(-(x / 0.10) ** 2))
    return f


def lay_leg_fur(paw=0.20, seed=5, dark=0.35):
    """A leg of the hide, V 1 at the shoulder, 0 at the claws: grey with a dark front line, a cream inside and paw."""
    def f(cv):
        def zone(U_, V_):
            rng = np.random.default_rng(seed)
            n = P.value_noise(*U_.shape, max(5, U_.shape[1] * 0.15), rng)
            g, d_, c = (P.hexf(q) for q in (GREY, SADDLE, CREAM))
            col = np.broadcast_to(g, U_.shape + (3,)).copy()
            a = np.abs(((U_ - 0.25 + 0.5) % 1.0) - 0.5) * 2 + 0.10 * n
            col = mixc(col, d_, np.clip((0.22 - a) / 0.16, 0, 1) * np.clip(V_ * 1.6, 0, 1) * dark * 2)
            col = mixc(col, c, np.clip((0.55 - V_ + 0.10 * n) / 0.35, 0, 1) * 0.8)
            return col
        fur_paint(cv, zone, lambda u, v: (0.0, 1.0), (0.09, 0.17), 5.5, root=0.64, tip=1.14, seed=seed)
    return f


def lay_paw():
    """The paw: cream fur, dark lines between the toes, dark claws at the tip (V 0)."""
    def f(cv):
        c = P.hexf(CREAM)
        fur_paint(cv, lambda U_, V_: np.broadcast_to(c, U_.shape + (3,)).copy(), lambda u, v: (0.0, 1.0),
                  (0.04, 0.08), 5.0, root=0.74, tip=1.08, seed=9)
        fu = (cv.U * 8) % 1.0  # 4 toes on each face
        gap = np.exp(-((np.minimum(fu, 1 - fu)) / 0.09) ** 2) * np.clip((0.52 - cv.V) / 0.15, 0, 1)
        cv.mul(1 - 0.62 * gap)
        claw = np.clip((0.16 - cv.V) / 0.04, 0, 1) * np.clip(1.3 - np.abs(fu - 0.5) * 4.2, 0, 1)
        cv.img = mixc(cv.img, P.hexf("#2A2320"), np.clip(claw * 1.4, 0, 1))
    return f


def lay_tail_fur():
    """The tail, V 1 at the root, 0 at the tip: dark along the outside, grey sides, a pale band, a black tip."""
    def f(cv):
        def zone(U_, V_):
            rng = np.random.default_rng(12)
            n = P.value_noise(*U_.shape, max(5, U_.shape[1] * 0.10), rng)
            g, d_, c, t = (P.hexf(q) for q in (GREY, SADDLE, CREAM, TAN))
            col = np.broadcast_to(g * 0.80 + c * 0.18, U_.shape + (3,)).copy()
            a = np.abs(U_ - 0.5) * 2 + 0.16 * n  # U 0.5 faces back
            col = mixc(col, d_, np.clip((0.34 - a) / 0.20, 0, 1) * np.clip((V_ - 0.50) / 0.15, 0, 1) * 0.9)
            root = d_ * 0.45 + g * 0.55 if v4() else d_
            col = mixc(col, root, np.clip((V_ - 0.72 + 0.05 * n) / 0.10, 0, 1))
            col = mixc(col, t, np.exp(-((V_ - 0.55) / 0.12) ** 2) * 0.25)
            col = mixc(col, c, np.exp(-((V_ - 0.41 + 0.04 * n) / 0.12) ** 2) * 1.0)
            col = mixc(col, P.hexf("#2A2625"), np.clip((0.26 + 0.05 * n - V_) / 0.05, 0, 1))
            return col
        fur_paint(cv, zone, lambda u, v: ((u - 0.5) * 0.7, 1.0), (0.12, 0.24), 5.5, seed=14)
    return f


def lay_trim_fur(base=CREAM, dark=GREY, along="v", seed=21, size=(0.09, 0.17)):
    """Cuffs and boot tops: hair hanging down, grey over cream."""
    def f(cv):
        def zone(U_, V_):
            rng = np.random.default_rng(seed)
            n = P.value_noise(*U_.shape, max(5, U_.shape[0] * 0.3), rng)
            return mixc(np.broadcast_to(P.hexf(base), U_.shape + (3,)).copy(), P.hexf(dark), np.clip(0.5 + 0.9 * n, 0, 1))
        fur_paint(cv, zone, (lambda u, v: (0.0, 1.0)) if along == "v" else (lambda u, v: (1.0, 0.25)), size, 5.0,
                  seed=seed)
    return f


FACE = {"v": None}  # V of every ring of the head (nape first), set by wolf_head


def lay_face():
    """The wolf's face in ring coordinates k (0 the nape, 4 the brow, 5 the foot of the stop, 8 the nose) and a (0 the
    bridge, 1 the jaw): dark crown and bridge, pale brows, cheeks and lips, a closed eye (one dark slit in the shadow
    of its socket), the nose, a soft lip line."""
    def f(cv):
        vk = FACE["v"]
        KK = np.interp(cv.V, vk[::-1], np.arange(len(vk))[::-1].astype(float))
        a = np.abs(cv.U - 0.5) * 2

        def zone(U_, V_):
            rng = np.random.default_rng(31)
            n = P.value_noise(*U_.shape, max(5, U_.shape[1] * 0.08), rng)
            g, d_, c, t = (P.hexf(q) for q in (GREY, SADDLE, CREAM, TAN))
            col = np.broadcast_to(g, U_.shape + (3,)).copy()
            col = mixc(col, d_ * (0.44 if v4() else 0.70), np.clip((0.62 - a + 0.10 * n) / 0.12, 0, 1) * np.clip((4.5 - KK) / 0.5, 0, 1))
            col = mixc(col, t, np.exp(-((KK - 5.2) / 0.7) ** 2) * np.clip(1 - a / 0.4, 0, 1) * 0.5)
            col = mixc(col, d_ * (0.80 if v4() else 1.0), np.clip((0.26 - a + 0.05 * n) / 0.10, 0, 1) * np.clip((KK - 4.0) / 0.5, 0, 1) * 0.95)
            edge = np.interp(KK, [2.0, 4.0, 5.0, 8.0], [0.66, 0.62, 0.42, 0.34])
            col = mixc(col, np.minimum(c * (1.17 if v4() else 1.05), 0.95), np.clip((a - edge + 0.08 * n) / (0.08 if v4() else 0.12), 0, 1) * np.clip((KK - 0.7) / 0.6, 0, 1))
            col = mixc(col, c, np.exp(-((a - 0.34) / 0.11) ** 2) * np.exp(-((KK - 3.85) / 0.30) ** 2) * 0.9)
            col = mixc(col, d_ * 0.92, np.clip((1.7 - KK + 0.4 * n) / 0.8, 0, 1))  # the nape runs into the stripe of the hide
            return col
        fur_paint(cv, zone, lambda u, v: ((u - 0.5) * 1.6, -1.0), (0.04, 0.09), 5.0, root=0.68, tip=1.12, seed=33, relief=0.6)
        W, H = cv.w, cv.h

        def at(sd, a_, k_):
            return (0.5 + sd * a_ / 2) * W, (1 - float(np.interp(k_, np.arange(len(vk)), vk))) * H

        def painted(shapes, blur):
            m = Image.new("L", (W * 3, H * 3), 0)
            d = ImageDraw.Draw(m)
            for pts, wd in shapes:
                for q in range(len(pts) - 1):
                    for e in range(12):
                        r = lerp(wd[q], wd[q + 1], e / 12) * cv.ppu * 1.5
                        x, y = lerp(pts[q][0], pts[q + 1][0], e / 12) * 3, lerp(pts[q][1], pts[q + 1][1], e / 12) * 3
                        d.ellipse((x - r, y - r, x + r, y + r), fill=255)
            return np.asarray(m.resize((W, H), Image.LANCZOS).filter(ImageFilter.GaussianBlur(blur * cv.ppu)), np.float32) / 255
        slit, sock, lip = [], [], []
        for sd in (-1, 1):
            arc = [at(sd, 0.32 + 0.32 * q + 0.03 * math.sin(math.pi * q), 5.06 - 0.66 * q + 0.09 * math.sin(math.pi * q)) for q in [k / 8 for k in range(9)]]
            slit.append((arc, [0.007 + 0.017 * math.sin(math.pi * min(1, 0.12 + k / 9)) for k in range(9)]))
            sock.append((arc, [0.030 + 0.045 * math.sin(math.pi * k / 8) for k in range(9)]))
            lip.append(([at(sd, *q) for q in ((0.03, 7.95), (0.42, 7.85), (0.70, 7.3), (0.80, 6.5), (0.84, 5.8))], [0.012, 0.011, 0.010, 0.009, 0.004]))
        dk = P.hexf("#1F1917")
        cv.img = mixc(cv.img, P.hexf("#3A3331"), painted(sock, 0.028) * 0.50)
        m = painted(slit, 0.003)
        cv.img = mixc(cv.img, dk, m)
        cv.hgt = np.minimum(cv.hgt, 1 - m * 1.4).astype(np.float32)
        cv.img = mixc(cv.img, P.hexf("#5A4A42"), painted(lip, 0.007) * 0.80)
        nose = np.clip((0.46 - a) / 0.06, 0, 1) * np.clip((KK - 7.45) / 0.15, 0, 1)
        cv.img = mixc(cv.img, P.hexf("#231C1B"), nose)
    return f


def lay_ear():
    """An ear: pale fur outside with a black tip (it stands out on the dark crown from afar), the dark inside on the face turned out (U 0.25)."""
    def f(cv):
        def zone(U_, V_):
            col = np.broadcast_to(P.hexf("#A79F94"), U_.shape + (3,)).copy()
            col = mixc(col, P.hexf("#2C2826"), np.clip((V_ - 0.60) / 0.12, 0, 1) * 0.92)
            inn = np.clip((0.19 - np.abs(U_ - 0.25)) / 0.03, 0, 1) * np.clip((0.88 - V_) / 0.10, 0, 1)
            col = mixc(col, P.hexf(CREAM) * 0.95, np.exp(-((np.abs(U_ - 0.25) - 0.21) / 0.035) ** 2) * 0.8)
            return mixc(col, P.hexf(EAR_IN) * 1.08, inn)
        fur_paint(cv, zone, lambda u, v: (0.0, -1.0), (0.05, 0.10), 5.0, root=0.74, seed=41, relief=0.6)
    return f


def lay_herring(col, cell=0.075):
    """Coarse wool in a herringbone."""
    def f(cv):
        x = cv.su / cell
        z = np.abs((x % 2.0) - 1.0)
        s = np.sin(2 * math.pi * (cv.sv / 0.030 + z * 1.3))
        cv.mul(1 + 0.10 * s)
        cv.img = mixc(cv.img, P.hexf(col), np.clip(s - 0.55, 0, 1) * 0.35)
        cv.hgt = cv.hgt + (0.16 * s).astype(np.float32)
    return f


def lay_zigzag(where_sv, col, amp=0.028, period=0.09, width=0.012, edges=False, inset=0.05):
    """A running zigzag in thick thread at heights where_sv (and along the open edges)."""
    def f(cv):
        def draw(d):
            c, w = P.rgb8(P.hexf(col)), max(2, int(width * cv.ppu))
            for sv in where_sv:
                n = int(cv.W / period * 2)
                d.line([cv.px(-cv.W / 2 + k * period / 2, sv + amp * (1 if k % 2 else -1)) for k in range(n + 2)], fill=c,
                       width=w)
            if edges:
                for s in (-1, 1):
                    n = int(cv.H / period * 2)
                    pts = []
                    for k in range(n + 1):
                        sv = cv.H * k / n
                        pts.append(cv.px(s * (cv.half_at(sv) - inset - amp * (1 if k % 2 else -1)), sv))
                    d.line(pts, fill=c, width=w)
        cv.overlay(draw, 0.6)
    return f


def lay_whip(su, sv0, sv1, col, n=8, w=0.05):
    """A whip-stitched seam: the seam line and slanted thong stitches across it (fractions of the half width)."""
    def f(cv):
        def draw(d):
            a, b = [cv.px(su * cv.half_at(v * cv.H), v * cv.H) for v in (sv0, sv1)]
            d.line((*a, *b), fill=(36, 25, 18, 255), width=max(2, int(0.014 * cv.ppu)))
            for k in range(n):
                v = lerp(sv0, sv1, (k + 0.5) / n) * cv.H
                x, y = cv.px(su * cv.half_at(v), v)
                e = w / 2 * cv.ppu
                d.line((x - e, y + e * 0.45, x + e, y - e * 0.45), fill=P.rgb8(P.hexf(col)), width=max(2, int(0.013 * cv.ppu)))
                for s in (-1, 1):
                    q = 0.008 * cv.ppu
                    d.ellipse((x + s * e - q, y - s * e * 0.45 - q, x + s * e + q, y - s * e * 0.45 + q), fill=(28, 20, 15, 255))
        cv.overlay(draw, 0.6)
    return f


def lay_stripes_v(bands):
    """Woven stripes along V: (v0, v1, colour)."""
    def f(cv):
        for v0, v1, c in bands:
            m = np.clip(np.minimum(cv.V - v0, v1 - cv.V) / 0.012, 0, 1)
            cv.img = mixc(cv.img, P.hexf(c) * (0.9 + 0.1 * np.sin(cv.su * 2 * math.pi / 0.03))[..., None], m)
    return f


def lay_bone(streak=0.35):
    def f(cv):
        n = P._stretched(cv, "v", 1, 10)
        cv.mul(1 - streak * np.clip(n - 0.5, 0, 1))
        cv.img = mixc(cv.img, P.hexf("#8A7450"), np.clip(1.1 - cv.V * 5, 0, 1) * 0.6)
    return f


# ---------------------------------------------------------------------------------------------------------------
# surfaces and tufts


class Surf:
    """A finished grid piece as a surface: point, normal, weights and the texture coordinates at (row, column)."""

    def __init__(self, p):
        p.measure()
        self.p = p
        self.R, self.C = len(p.rows), len(p.rows[0])
        self.nor = []
        for j in range(self.R):
            row = []
            for i in range(self.C):
                a = self._q(j, i + 1) - self._q(j, i - 1)
                b = self._q(min(j + 1, self.R - 1), i) - self._q(max(j - 1, 0), i)
                n = a.cross(b)
                row.append(n.normalized() if n.length > 1e-9 else Vector((0, 0, 1)))
            self.nor.append(row)
        c = p.inside or Vector((0, 0, 0))
        mid = self.nor[self.R // 2]
        s = sum(n.dot(q - c) for n, q in zip(mid, p.rows[self.R // 2]))
        if s < 0:
            self.nor = [[-n for n in row] for row in self.nor]

    def _q(self, j, i):
        i = i % self.C if self.p.closed else min(self.C - 1, max(0, i))
        return self.p.rows[j][i]

    def _bl(self, fn, j, i):
        j = min(self.R - 1.0001, max(0.0, j))
        i = i % self.C if self.p.closed else min(self.C - 1.0001, max(0.0, i))
        j0, i0 = int(j), int(i)
        fj, fi = j - j0, i - i0
        i1 = (i0 + 1) % self.C if self.p.closed else i0 + 1
        return (fn(j0, i0) * (1 - fj) * (1 - fi) + fn(j0, i1) * (1 - fj) * fi + fn(j0 + 1, i0) * fj * (1 - fi)
                + fn(j0 + 1, i1) * fj * fi)

    def pt(self, j, i):
        return self._bl(lambda a, b: self.p.rows[a][b], j, i)

    def n(self, j, i):
        return self._bl(lambda a, b: self.nor[a][b], j, i).normalized()

    def uv(self, j, i):
        p = self.p
        j = min(self.R - 1.0, max(0.0, j))
        j0 = min(self.R - 2, int(j))
        f = j - j0
        if p.uvmode == "trap":
            def u_at(jj):
                cum = p.row_cum[jj]
                k = min(len(cum) - 1.0001, max(0.0, i))
                return 0.5 + (lerp(cum[int(k)], cum[int(k) + 1], k - int(k)) - p.row_len[jj] / 2) / p.W
            return lerp(u_at(j0), u_at(j0 + 1), f), lerp(p.row_v[j0], p.row_v[j0 + 1], f)
        cc = p.col_cum[int(i) % self.C]
        v = lerp(cc[j0], cc[j0 + 1], f) / max(cc[-1], 1e-6)
        return i / (self.C if p.closed else self.C - 1), v

    def w(self, q):
        return self.p.weights(q) if callable(self.p.weights) else {self.p.weights: 1.0}


class Tufts:
    """Locks of hair on one surface, gathered into one piece: each is cut from the surface's own texture where it
    grows and shaded with the surface's normal (vnor)."""

    def __init__(self, surf, name, seed):
        self.s, self.name, self.r = surf, name, random.Random(seed)
        self.vs, self.fs, self.uv, self.nr, self.ws = [], [], [], [], {}

    def add(self, j, i, d, ln, wd, lift=0.10, curl=0.0, sink=0.02, uv_shift=(0.0, 0.0), own=0.25, normal=None):
        s, p = self.s, self.s.p
        base, n = s.pt(j, i), normal or s.n(j, i)
        d = (d - n * d.dot(n)).normalized() if normal is None else d.normalized()
        side = n.cross(d).normalized()
        wt = s.w(base)
        u0, v0 = s.uv(j, i)
        u0, v0 = u0 + uv_shift[0], v0 + uv_shift[1]
        b0 = base - n * sink
        shape = ((0.0, 1.0, 0.0, 0.0), (0.50, 0.66, 0.75, 0.35), (1.0, 0.0, 1.0, 1.0))
        k0 = len(self.vs)
        for t, w, up, cu in shape:
            c = b0 + d * (ln * t) + n * (sink * min(1, t * 3) + lift * ln * up) + side * (curl * ln * cu)
            for sg in ((-1, 1) if w else (0,)):
                q = c + side * (sg * w * wd)
                self.vs.append(q)
                self.nr.append((n + side * (sg * own) + d * (0.15 * t)).normalized())
                self.ws[id(q)] = wt
                uu = min(0.995, max(0.005, u0 + (sg * w * wd + curl * ln * cu) / p.W))
                vv = min(0.995, max(0.005, v0 - ln * t * 0.55 / p.H))
                self.uv.append((uu, vv))
        for f in ((k0, k0 + 1, k0 + 3, k0 + 2), (k0 + 2, k0 + 3, k0 + 4)):
            if G.face_normal(self.vs, f).dot(n) < 0:
                f = tuple(reversed(f))
            self.fs.append(f)

    def piece(self, layer, inside):
        sp = self.s.p
        sp.share = sp.share or "tex_" + sp.name
        p = Piece(self.name, layer, "fur", sp.style, lambda q: self.ws[id(q)], verts=self.vs, faces=self.fs,
                  share=sp.share, inside=inside)
        p.own_uv = [[self.uv[k] for k in f] for f in self.fs]
        p.vnor = self.nr
        p.W, p.H = sp.W, sp.H
        return p


def ray_front(bvh, x, z, lift, y0=-3.0, default=-0.5):
    h = bvh.ray_cast(Vector((x, y0, z)), Y)
    return Vector((x, (h[0].y if h[0] is not None else default) - lift, z))


# ---------------------------------------------------------------------------------------------------------------
# L1, L2


def underwear():
    pcs = [p for p in U.shirt() if not p.name.startswith("shirt_sleeve")]
    pcs[0].rows = pcs[0].rows[2:]  # under the vest and the sash: never seen
    for side, sx in (("Left", 1.0), ("Right", -1.0)):
        # the wool sleeve: loose, gathered into the bracer, sagging over the elbow
        prof = [(0.44, 0.215, 0.235), (0.54, 0.255, 0.280), (0.66, 0.272, 0.302), (0.82, 0.262, 0.288),
                (1.00, 0.262, 0.280), (1.18, 0.264, 0.276), (1.32, 0.264, 0.268)]
        c = [Vector((sx * (0.955 - 0.55 * max(0, z - 1.37)), 0, z)) for z, _, _ in prof]
        rows = [G.ring(cc, a, b, 2.1, 14) for cc, (z, a, b) in zip(c, prof)]
        amps = [0.008, 0.022, 0.024, 0.014, 0.012, 0.012, 0.006]
        for z, inner in ((1.43, 0.80), (1.53, 0.79), (1.60, 0.75), (1.645, 0.71)):
            e = math.sqrt(max(0.0, 1.0 - ((z - 1.36) / 0.33) ** 2))
            outer = 0.87 + 0.29 * e
            cc = Vector((sx * (outer + inner) / 2, 0.0, z))
            rows.append(G.ring(cc, (outer - inner) / 2, 0.255 * e, 2.1, 14))
            c.append(cc)
            amps.append(0.0)
        rows, F = U.fold_rows(rows, c, amps, 5, phase=sx * 1.3)
        pcs.append(Piece("sleeve_" + side, "L1_Spodnia", "linen", "sleeve", K.w_arm(side), rows=rows, closed=True,
                         fold=F, caps=(None, Vector((sx * 0.84, 0, 1.685)))))
    return pcs


def skirt(name, layer, zs, out, style, lining, C=33, seed=3, n_fold=9, amp=1.0, ragged=0.0):
    rows, cents, amps = [], [], []
    for z in zs:
        a, b, cy, am = U.skirt_at(z)
        g = interp(z, U.SK_Z[::-1], U.SK_G[::-1]) + 1.0
        rows.append(G.ring(Vector((0, cy, z)), a + out, b + out, U.SK_N, C, -90 + g, 270 - g))
        cents.append(Vector((0, cy, z)))
        amps.append(am * amp)
    rows, F = U.fold_rows(rows, cents, amps, n_fold, phase=seed, edge_fade=0.06, closed=False)
    r = random.Random(seed)
    for i, q in enumerate(rows[0]):
        e = min(i, C - 1 - i) / (C - 1)
        q.z += 0.03 * F[0][i] + 0.09 * max(0.0, 1.0 - e / 0.08) ** 2 + r.uniform(-ragged, ragged)
    return Piece(name, layer, "linen", style, U.skirt_w, rows=rows, closed=False, fold=F,
                 double={"thick": 0.022, "style": lining, "slot": "linen", "density": 0.35},
                 inside=Vector((0, 0, -0.1)))


def vest():
    pcs = [p for p in U.tunic() if p.name == "tunic_torso"]
    p = pcs[0]
    p.name, p.layer, p.style, p.slot = "vest_torso", "L2_Kamizela", "vest_torso", "leather"
    for q, s_ in [(row[0], 0.012) for row in p.rows[:3]] + [(row[-1], -0.012) for row in p.rows[:3]]:
        q.x = s_
    tail = skirt("shirt_tail", "L1_Spodnia", [-0.60, -0.36, -0.10, 0.20], -0.022, "shirt_tail", "lining_wool", 19 if v4() else 23, 5, 9, 0.8, 0.02)
    sk = skirt("vest_skirt", "L2_Kamizela", [-0.36, -0.10, 0.18, 0.56], 0.006, "vest_skirt", "lining_vest", 21 if v4() else 25, 3, 7, 0.9, 0.0)
    sk.slot = "leather"
    return pcs + [sk, tail]


# ---------------------------------------------------------------------------------------------------------------
# L6 the quiver, across the back under the hide

Q0, Q1 = Vector((0.06, 0.46, 0.80)), Vector((-0.68, 0.585, 1.72))  # its foot at the left hip, its mouth at the right shoulder
Q_R = 0.148


def quiver():
    UT = "UpperTorso"
    d = (Q1 - Q0).normalized()
    L = (Q1 - Q0).length
    pcs = []
    prof = [(0.105, 0.0), (0.128, 0.03), (0.128, 0.16), (0.120, 0.18), (0.134, L * 0.5), (Q_R, L - 0.17), (Q_R + 0.016, L - 0.15),
            (Q_R + 0.020, L - 0.01), (Q_R - 0.012, L)]
    rows = G.lathe(Q0, d, prof, 12, squash=0.92)
    pcs.append(Piece("quiver", "L6_Kolczan", "leather", "quiver", UT, rows=rows, closed=True, uvmode="norm",
                     caps=(Q0 - d * 0.02, Q1 - d * 0.10), inside=(Q0 + Q1) / 2))
    r = random.Random(7)
    u, v = G.frame(d)
    for k in range(7):
        a = 2 * math.pi * k / 6
        rr = 0.075 if k < 6 else 0.0
        b = Q1 + u * (math.cos(a) * rr) + v * (math.sin(a) * rr) - d * 0.12
        dd = (d + u * math.cos(a) * 0.07 * (rr > 0) + v * math.sin(a) * 0.05 * (rr > 0) + Vector((r.uniform(-.03, .03), 0, 0))).normalized()
        ln = r.uniform(0.62, 0.86)
        e = b + dd * ln
        pcs.append(Piece(f"arrow_{k}", "L6_Kolczan", "wood", "shaft", UT, rows=G.tube_rows([b, e], 0.014, 3, False), closed=True,
                         uvmode="norm", caps=(None, e + dd * 0.012), share="shaft", inside=(b + e) / 2))
        fu, fv = G.frame(dd)
        ph = r.uniform(0, math.pi)
        for m in range(3):
            a2 = ph + m * 2 * math.pi / 3
            o = fu * math.cos(a2) + fv * math.sin(a2)
            f0, f1 = e - dd * 0.30, e - dd * 0.05
            vs = [f0, f0 + dd * 0.07 + o * 0.078, f1 + dd * 0.035 + o * 0.070, f1]
            nn = dd.cross(o)
            vs2 = [q + nn * 0.003 for q in vs] + [q - nn * 0.003 for q in vs]
            fs = [(0, 1, 2, 3), (7, 6, 5, 4)]
            if G.face_normal(vs2, fs[0]).dot(nn) < 0:
                fs = [tuple(reversed(f)) for f in fs]
            st = "vane_a" if k % 3 else "vane_b"
            p = Piece(f"vane_{k}_{m}", "L6_Kolczan", "linen", st, UT, verts=vs2, faces=fs, share=st, inside=f0 - o)
            uv = [(0.0, 0.0), (1.0, 0.25), (1.0, 1.0), (0.0, 0.85)] * 2
            p.own_uv = [[uv[i] for i in f] for f in fs]
            p.no_orient = True
            p.W, p.H = 0.10, 0.28
            pcs.append(p)
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# L3 the hide

PL_Z = [-1.0, -0.6, -0.25, 0.10, 0.48, 0.80, 1.05, 1.25, 1.42, 1.56, 1.68, 1.77, 1.84, 1.90]
PL_A = [1.10, 1.04, 0.97, 0.90, 0.92, 1.06, 1.24, 1.300, 1.255, 1.165, 1.035, 0.760, 0.560, 0.43]
PL_B = [0.90, 0.80, 0.69, 0.60, 0.56, 0.58, 0.61, 0.630, 0.630, 0.600, 0.560, 0.480, 0.390, 0.34]
P_CY = 0.05


def edge_l(z):
    return interp(z, [-0.9, -0.55, -0.25, 0.10, 0.45, 0.75, 1.00, 1.20, 1.40, 1.60, 1.9],
                  [46, 42, 44, 58, 60, 50, 34, 6, -22, -40, -52])


def edge_r(z):
    if slant():
        return interp(z, [-0.9, -0.55, -0.25, 0.10, 0.45, 0.75, 1.00, 1.20, 1.40, 1.60, 1.9],
                      [30, 24, 22, 20, 22, 30, 42, 56, 66, 74, 80])
    return interp(z, [-0.9, -0.55, -0.25, 0.10, 0.45, 0.75, 1.00, 1.20, 1.40, 1.60, 1.9],
                  [46, 42, 40, 48, 52, 46, 34, 6, -22, -38, -50])


def pelt_base(p):
    """UpperTorso, LowerTorso, then each half with its own leg (they swing apart in the run), the shin only low."""
    up = ss(0.15, 0.70, p.z)
    k = interp(p.z, [-1.2, -0.7, -0.35, -0.1, 0.05, 0.30], [0.70, 0.66, 0.55, 0.37, 0.22, 0.0])
    lo = interp(p.z, [-1.2, -0.9, -0.6], [0.35, 0.15, 0.0])
    left = ss(-0.95, 0.95, p.x)
    w = {"UpperTorso": up * (1 - k), "LowerTorso": (1 - up) * (1 - k),
         "LeftUpperLeg": k * left * (1 - lo), "RightUpperLeg": k * (1 - left) * (1 - lo),
         "LeftLowerLeg": k * left * lo, "RightLowerLeg": k * (1 - left) * lo}
    return {b: v for b, v in w.items() if v > 1e-4}


def pelt_w():
    top = K.w_shoulders(0.66, z0=1.78, z1=1.36, x0=0.70, x1=1.10, base=pelt_base)

    def f(p):
        k = ss(0.55, 1.05, p.z)
        w = {b: v * (1 - k) for b, v in pelt_base(p).items()}
        for b, v in top(p).items():
            w[b] = w.get(b, 0.0) + v * k
        return w
    return f


HEM = [(0.0, 0.16), (0.07, 0.07), (0.15, -0.03), (0.24, 0.0), (0.35, 0.05), (0.44, 0.15), (0.5, 0.20), (0.56, 0.15), (0.65, 0.04),
       (0.76, 0.0), (0.85, -0.04), (0.93, 0.07), (1.0, 0.16)]  # two lobes (the haunches), set wide, and the loins between them


def worn_frames(body, names, pcs, poses=("rest", "walk", "run")):
    """K.pose_frames of body parts plus garments, deformed like the armature does it."""
    frames = K.pose_frames(body, names, poses)
    for bvhs, mats in frames:
        for p in pcs:
            vs = [K.deform(q, p.weights(q) if callable(p.weights) else {p.weights: 1.0}, mats) for row in p.rows for q in row]
            n = len(p.rows[0])
            fs = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(len(p.rows) - 1)
                  for i in range(n if p.closed else n - 1)]
            bvhs[p.name] = K.BVHTree.FromPolygons(vs, fs)
    return frames


def edge_clear(rows, wt, body, sleeves):
    """The hide's edges keep behind the arms when these swing back (either arm: the shift is mirrored)."""
    R, C = len(rows), len(rows[0])
    old = [[q.copy() for q in row] for row in rows]
    fr = worn_frames(body, ("LeftUpperArm", "LeftLowerArm"), [p for p in sleeves if p.name.endswith("Left")])
    js = [j for j in range(R) if -0.45 < rows[j][0].z < 1.18]
    part = [rows[j][:7] for j in js]
    K.push_out_body(part, fr, wt, lambda q: Vector((-0.75, 0.65, 0)), tol=0.004, reach=0.30, step=0.012)
    mv = np.zeros((R, C, 3))
    for j, row in zip(js, part):
        for i, q in enumerate(row):
            mv[j, i] = (q - old[j][i]) * ss(1.20, 0.92, old[j][i].z)
    n = np.linalg.norm(mv, axis=2)
    for _ in range(2):  # the neighbours follow, no kinks
        for dj, di, k in ((1, 0, 0.6), (-1, 0, 0.6), (0, 1, 0.7), (0, -1, 0.7)):
            sh = np.roll(mv, (dj, di), (0, 1)) * k
            sn = np.linalg.norm(sh, axis=2)
            take = sn > n
            mv[take], n[take] = sh[take], sn[take]
    for j in range(R):
        for i in range(C):
            m = Vector(mv[j, min(i, C - 1 - i)])
            rows[j][i] = old[j][i] + (m if i < C / 2 else Vector((-m.x, m.y, 0)))
    print("  hide edges moved by up to", round(float(n.max()), 3), flush=True)


def prune(T_, frames, tol=0.015):
    """Drops the locks whose tip (or middle) runs into the body, a sleeve or a boot in any pose; T_ a Tufts or its Piece-to-be."""
    n = len(T_.vs) // 5
    good = []
    for k in range(n):
        vs = T_.vs[k * 5 + 2:k * 5 + 5]
        ws = [T_.ws[id(q)] for q in vs]
        if all(K.depth_inside(b, K.deform(q, w, mats)) <= tol for bvhs, mats in frames for b in bvhs.values() for q, w in zip(vs, ws)):
            good.append(k)
    vs, fs, uv, nr = [], [], [], []
    for m, k in enumerate(good):
        vs += T_.vs[k * 5:k * 5 + 5]
        uv += T_.uv[k * 5:k * 5 + 5]
        nr += T_.nr[k * 5:k * 5 + 5]
        fs += [tuple(i - k * 5 + m * 5 for i in f) for f in T_.fs[k * 2:k * 2 + 2]]
    print(f"  {T_.name}: {n - len(good)} of {n} locks dropped", flush=True)
    T_.vs, T_.fs, T_.uv, T_.nr = vs, fs, uv, nr
    return T_


def pelt(body, under, inside_pcs, quiver_p, sleeves):
    C = 27
    zs = [-0.62, -0.46, -0.28, -0.08, 0.14, 0.38, 0.62, 0.86, 1.08, 1.28, 1.46, 1.62, 1.74, 1.835]
    bvh, bare = K.grid_bvh(inside_pcs + [quiver_p]), K.grid_bvh(inside_pcs)
    rows = []
    R_ = np.zeros((len(zs), C))
    dirs, zz = {}, {}
    for j, z in enumerate(zs):
        el, er = edge_l(z), 180 - edge_r(z)
        for i in range(C):
            f = i / (C - 1)
            t = lerp(el, er, f)
            q = z + interp(f, [a for a, _ in HEM], [b for _, b in HEM]) * (1 - ss(0, 4.5, j))
            if not slant():  # the top edge dips behind the right shoulder: the arrows come out over it
                q -= 0.24 * math.exp(-((f - 0.685) / 0.070) ** 2) * ss(9.5, 13, j)
            x, y = G.se(math.radians(t), interp(q, PL_Z, PL_A), interp(q, PL_Z, PL_B), 2.15)
            v = Vector((x, y, 0))
            o = v.normalized()
            h = (bvh if q < 1.60 else bare).ray_cast(Vector((0, P_CY, q)) + o * 3.0, -o, 3.0)
            r = v.length
            if h[0] is not None:
                r = max(r, 3.0 - h[3] + 0.055)
            R_[j, i] = r
            dirs[j, i], zz[j, i] = o, q
    # the hide spans the hollows beside the quiver: a soft envelope, never under what it lies on
    lo = R_.copy()
    for _ in range(3):
        pad = np.pad(R_, 1, mode="edge")
        avg = (pad[:-2, 1:-1] + pad[2:, 1:-1] + pad[1:-1, :-2] + pad[1:-1, 2:] + 2 * R_) / 6
        R_[:11] = np.maximum(lo, avg)[:11]
    for j in range(len(zs)):
        rows.append([Vector((0, P_CY, zz[j, i])) + dirs[j, i] * R_[j, i] for i in range(C)])
    cents = [Vector((0, P_CY, z)) for z in zs]
    amps = [0.050, 0.048, 0.044, 0.036, 0.028, 0.020, 0.012, 0.008, 0.004, 0, 0, 0, 0, 0]
    rows, F = U.fold_rows(rows, cents, amps, 7, phase=0.9, edge_fade=0.05, second=0.45, closed=False)
    wt = pelt_w()
    ZS.PUSH_MAX = 0.10
    ZS.clear_under(rows, wt, body, under, margin=0.05, cap=0.35, passes=4)
    edge_clear(rows, wt, body, sleeves)
    r = random.Random(4)
    for row in rows[:1]:
        for i, q in enumerate(row):
            q.z += r.uniform(-0.035, 0.035)
    for row in rows:  # the side edges never run dead straight
        for i in (0, -1):
            o = Vector((row[i].x, row[i].y, 0)).normalized()
            row[i] += Vector((-o.y, o.x, 0)) * r.uniform(-0.035, 0.035)
    p = Piece("pelt", "L3_Skora", "fur", "pelt", wt, rows=rows, closed=False,
              double={"thick": 0.035, "style": "hide_in", "slot": "leather", "density": 0.35}, inside=Vector((0, 0.05, 0.7)))
    p.lining_to = 7
    flat = [q for row in rows for q in row]
    p.weights = lambda q: wt(min(flat, key=lambda o: (o - q).length_squared))
    return p, wt


def pelt_tufts(p, frames, seed=8):
    s = Surf(p)
    s.w = p.weights
    r = random.Random(seed)
    T_ = Tufts(s, "pelt_tufts", seed)
    R, C = s.R, s.C
    down = -Z

    def flow(j, i):
        q = s.pt(j, i)
        o = Vector((q.x, q.y, 0)).normalized()
        side = Vector((-o.y, o.x, 0))  # towards the right side (u 1)
        u, v = s.uv(j, i)
        fx, fy = hide_flow(u, v)
        return (side * fx + down * fy).normalized()
    few = 0.73 if v4() else 1.0
    # shaggy rows over the whole hide, denser over the neck and shoulders (a wolf's mane)
    for j0, n, ln, lift in ((12.4, 24, (0.16, 0.27), 0.30), (11.3, 24, (0.18, 0.30), 0.24), (10.1, 24, (0.16, 0.30), 0.18),
                            (8.8, 21, (0.15, 0.27), 0.14), (7.4, 17, (0.14, 0.25), 0.12), (6.0, 15, (0.14, 0.24), 0.12),
                            (4.6, 15, (0.14, 0.24), 0.12), (3.2, 15, (0.14, 0.25), 0.12), (1.9, 16, (0.14, 0.26), 0.14)):
        n = round(n * few)
        for k in range(n):
            i = (k + r.random()) / n * (C - 1)
            j = j0 + r.uniform(-0.55, 0.55)
            d = (flow(j, i) + s.n(j, i).cross(down) * r.uniform(-0.35, 0.35)).normalized()
            L = lerp(*ln, r.random() ** 1.5)
            for m in range(2 if r.random() < 0.45 else 1):  # some locks fork
                T_.add(j, i + m * 0.18, (d + s.n(j, i).cross(d) * (m * 0.35)).normalized(), L * (1 - 0.3 * m), r.uniform(0.022, 0.040),
                       lift * r.uniform(0.6, 1.2), r.uniform(-0.16, 0.16))
    for k in range(22):  # the hair of the rump falls over the root of the tail
        i = (C - 1) / 2 + r.uniform(-2.0, 2.0)
        T_.add(r.uniform(1.5, 2.6), i, (down + X * r.uniform(-0.3, 0.3)).normalized(), r.uniform(0.20, 0.34), r.uniform(0.026, 0.042), 0.42, r.uniform(-0.15, 0.15))
    # the outline: uneven locks along both sides and the hem
    n_side = 40 if v4() else 50
    for sd in (0, 1):
        for k in range(n_side):
            j = (k + r.random()) / n_side * (R - 1)
            i = (C - 1 - 0.12) if sd else 0.12
            q, o = s.pt(j, i), None
            o = Vector((q.x, q.y, 0)).normalized()
            out = Vector((-o.y, o.x, 0)) * (1 if sd else -1)
            d = (down * r.uniform(0.5, 1.0) + out * r.uniform(0.35, 0.95)).normalized()
            L = lerp(0.10, 0.25, r.random() ** 1.4)
            T_.add(j, i, d, L, r.uniform(0.020, 0.038), 0.05, r.uniform(-0.18, 0.18), 0.01, (0.02 * (-1 if sd else 1), 0.01))
    n_h = 43 if v4() else 52
    for k in range(n_h):
        i = (k + r.random()) / n_h * (C - 1)
        L = lerp(0.12, 0.30, r.random() ** 1.4)
        d = (down + Vector((r.uniform(-0.35, 0.35), 0.06, 0))).normalized()
        T_.add(0.10, i, d, L, r.uniform(0.022, 0.040), 0.04, r.uniform(-0.16, 0.16), 0.012, (0.0, 0.05))
    return prune(T_, frames).piece("L3_Skora", Vector((0, 0.05, 0.7)))


# ---------------------------------------------------------------------------------------------------------------
# L4 the head, the legs, the knot


def strap_leg(name, path, nor, half, thick, wt, seed, style="leg", frames=None):
    """A leg of the hide: a flat, soft tube along path (root first), uneven, with a paw (4 toes, claws) at its end."""
    r = random.Random(seed)
    N = 8
    rows, m = [], len(path)
    for k in range(m - 1, -1, -1):
        t = (path[min(k + 1, m - 1)] - path[max(k - 1, 0)]).normalized()
        n = (nor[k] - t * nor[k].dot(t)).normalized()
        sd = t.cross(n).normalized()
        a, b = half[k] * r.uniform(0.94, 1.08), thick
        rows.append([path[k] + sd * (math.cos(2 * math.pi * i / N) * a) + n * (math.sin(2 * math.pi * i / N) * b) for i in range(N)])
    p = Piece(name, "L4_Leb", "fur", style, wt, rows=rows, closed=True, uvmode="norm", caps=(None, path[0]),
              inside=path[m // 2], share="leg")
    # the hair along both sides
    s = Surf(p)
    s.nor = [[(q - path[m - 1 - j]).normalized() for q in row] for j, row in enumerate(rows)]
    T_ = Tufts(s, name + "_tufts", seed)
    for k in range(9 + 3 * m):
        j = r.uniform(0.3, m - 1.3)
        i = r.choice((0.0, 4.0)) + r.uniform(-0.8, 0.9) if r.random() < 0.7 else r.uniform(0.8, 3.2)
        jj = min(m - 2, int(j))
        ax = (path[m - 1 - jj] - path[m - 2 - jj]).normalized()
        T_.add(j, i % N, (ax + s.n(j, i % N) * 0.35 + s.n(j, (i + 2) % N) * r.uniform(-0.3, 0.3)).normalized(), r.uniform(0.09, 0.17), r.uniform(0.022, 0.036),
               0.18, r.uniform(-0.2, 0.2), 0.012)
    if frames:
        prune(T_, frames)
    # the paw
    e, t = path[-1], (path[-1] - path[-2]).normalized()
    n = (nor[-1] - t * nor[-1].dot(t)).normalized()
    sd = t.cross(n).normalized()
    a = half[-1]
    prof = [(1.40, 0.60, 0.245), (1.66, 1.10, 0.195), (1.62, 1.35, 0.110), (1.26, 1.25, 0.02), (0.90, 1.0, -0.05)]
    pr = []
    for w, h, dl in prof:
        row = []
        for i in range(12):
            an = 2 * math.pi * i / 12
            lobes = 1.0 + (0.05 if i % 2 else -0.05) * (dl > 0.05)
            fwd = (0.022 if i % 2 else -0.024) * (dl > 0.15)
            row.append(e + t * (dl + fwd) + sd * (math.cos(an) * a * w * lobes) + n * (math.sin(an) * thick * h * 1.25))
        pr.append(row)
    paw = Piece(name + "_paw", "L4_Leb", "fur", "paw", wt, rows=pr, closed=True, uvmode="norm", caps=(e + t * 0.215, None),
                share="paw", inside=e + t * 0.1)
    claws = []
    for q in range(4):
        x = (q - 1.5) / 1.5
        c0 = e + t * 0.215 + sd * (x * a * 1.05) + n * thick * 0.35
        c1 = c0 + t * 0.075 - n * 0.018
        rows_ = G.tube_rows([c0 - t * 0.03, c0 + t * 0.03], 0.021, 3, False)
        claws.append(Piece(f"{name}_claw_{q}", "L4_Leb", "bone", "claw", wt, rows=rows_, closed=True, uvmode="norm", caps=(None, c1), share="claw", inside=c0))
    return [p, T_.piece("L4_Leb", path[m // 2]), paw] + claws


def front_legs(bvh):
    """Both front legs over the shoulders, tied on the breastbone, the paws hanging crossed."""
    pcs = []
    wt = U.torso_w

    def path(keys, lift):
        pts, ns = [], []
        for x, z, l_ in keys:
            q = ray_front(bvh, x, z, lift + l_)
            pts.append(q)
            ns.append((Vector((q.x * 0.55, -0.75, 0.10 if z < 1.4 else 0.75))).normalized())
        return pts, ns
    if slant():
        a, na = path([(0.72, 1.62, 0.02), (0.60, 1.46, 0.02), (0.44, 1.28, 0.02), (0.26, 1.12, 0.03), (0.10, 0.96, 0.05), (0.02, 0.80, 0.03), (0.0, 0.66, 0.02)], 0.045)
        pcs += strap_leg("fleg_L", a, na, [0.17, 0.15, 0.13, 0.105, 0.085, 0.09, 0.085], 0.048, wt, 3)
        b, nb = path([(-0.80, 0.80, -0.02), (-0.62, 0.84, 0.02), (-0.40, 0.92, 0.02), (-0.12, 1.02, 0.03), (0.16, 1.02, 0.09), (0.32, 0.88, 0.05), (0.38, 0.74, 0.02)], 0.045)
        pcs += strap_leg("fleg_R", b, nb, [0.14, 0.13, 0.12, 0.10, 0.085, 0.09, 0.085], 0.048, wt, 4)
        k = Vector((0.13, b[4].y + 0.02, 1.02))
    else:
        a, na = path([(0.74, 1.60, 0.02), (0.60, 1.45, 0.02), (0.42, 1.30, 0.02), (0.20, 1.17, 0.03), (0.0, 1.06, 0.04), (-0.13, 0.92, 0.03), (-0.19, 0.78, 0.02)], 0.045)
        pcs += strap_leg("fleg_L", a, na, [0.17, 0.15, 0.13, 0.105, 0.085, 0.09, 0.085], 0.048, wt, 3)
        b, nb = path([(-0.74, 1.60, 0.02), (-0.60, 1.45, 0.02), (-0.42, 1.30, 0.02), (-0.20, 1.17, 0.04), (0.0, 1.06, 0.11), (0.14, 0.88, 0.06), (0.20, 0.70, 0.02)], 0.045)
        pcs += strap_leg("fleg_R", b, nb, [0.17, 0.15, 0.13, 0.105, 0.085, 0.09, 0.085], 0.048, wt, 4)
        k = Vector((0.0, b[4].y + 0.035, 1.065))
    # the thong round the crossing: three turns, a knot, two ends with a bone bead
    w = K.w_fixed(U.torso_w(k))
    for m, dz in enumerate((-0.040, 0.0, 0.040)):
        ring = [k + Vector((math.cos(2 * math.pi * q / 9) * 0.118, math.sin(2 * math.pi * q / 9) * 0.100, dz + 0.018 * math.sin(2 * math.pi * q / 9 + m))) for q in range(9)]
        pcs.append(Piece(f"knot_turn_{m}", "L4_Leb", "leather", "thong", w, rows=G.tube_rows(ring, 0.021, 3), closed=True, uvmode="norm", inside=k, share="thong"))
    f = k + Vector((0.0, -0.115, 0.0))
    v, fc = G.rounded_box(f, (0.10, 0.07, 0.085), 0.025, None)
    pcs.append(Piece("knot", "L4_Leb", "leather", "thong_knot", w, verts=v, faces=fc, inside=f))
    for m, (dx, ln) in enumerate(((-0.06, 0.24), (0.05, 0.31))):
        e = f + Vector((dx, -0.035, -ln))
        pcs.append(ZS.cord([f, (f + e) / 2 + Vector((dx * 0.4, -0.02, 0.0)), e], 0.014, f"knot_end_{m}", "L4_Leb", w, "thong"))
        pcs.append(bead(e, 0.028, f"knot_bead_{m}", "L4_Leb", w))
    return pcs


def bead(c, r, name, layer, w, style="bone"):
    return Piece(name, layer, "bone", style, w, rows=G.lathe(c, Z, [(r * 0.8, -r * 0.7), (r, 0), (r * 0.8, r * 0.7)], 6), closed=True, uvmode="norm",
                 caps=(c - Z * r * 0.75, c + Z * r * 0.75), share="bead", inside=c)


def hind_legs(p, frames):
    """The hind legs hang from the two lobes of the hem, out to the sides, their paws at the knees. Below the hem they go
    with the wearer's leg (thigh, then shin), so the raised heel of a run never strikes through them."""
    s = Surf(p)
    pcs = []
    for nm, f in (("L", 0.15), ("R", 0.85)):
        i = f * (s.C - 1)
        sx = 1 if nm == "L" else -1
        q0, q1 = s.pt(1.8, i), s.pt(0.3, i)
        o = Vector((q1.x, q1.y, 0)).normalized()
        ln = LEG_LN[nm]
        path = [q0 - o * 0.070, q1 - o * 0.015]
        for k in (0.4, 0.75, 1.0):
            path.append(q1 + o * (0.015 + 0.03 * k) + Vector((LEG_OUT * sx * k, 0.0, -ln * k)))
        wt = p.weights
        top = wt(q1)
        side = "Left" if sx > 0 else "Right"

        def w(q, wt=wt, top=top, side=side, z1=q1.z):
            if q.z > z1 + 0.02:
                return wt(q)
            e = ss(0.0, 0.40, z1 - q.z)
            goal = {"UpperTorso": 0.0, "LowerTorso": 0.12, side + "UpperLeg": 0.60, side + "LowerLeg": 0.28}
            r = {b: v * (1 - e) for b, v in top.items()}
            for b, v in goal.items():
                r[b] = r.get(b, 0.0) + v * e
            return {b: v for b, v in r.items() if v > 1e-4}
        pcs += strap_leg("hleg_" + nm, path, [o] * 5, [0.20, 0.17, 0.125, 0.095, 0.090], 0.050, w, 11 if sx > 0 else 12, frames=frames)
    return pcs


LEG_LN, LEG_OUT = {"L": 0.28, "R": 0.23}, 0.10

# the head's rings, nape to nose: centre, half width, height over the centre, depth under it, how far round it goes (x pi)
H_RINGS = [((0.42, 0.40, 1.700), 0.31, 0.100, 0.10, 0.54), ((0.61, 0.30, 1.742), 0.37, 0.175, 0.17, 0.54),
           ((0.80, 0.18, 1.750), 0.40, 0.240, 0.23, 0.54), ((0.95, 0.10, 1.735), 0.375, 0.275, 0.26, 0.54),
           ((1.055, 0.045, 1.705), 0.310, 0.255, 0.24, 0.55), ((1.130, 0.005, 1.672), 0.225, 0.165, 0.10, 0.62),
           ((1.240, -0.045, 1.620), 0.190, 0.165, 0.095, 0.66), ((1.350, -0.095, 1.560), 0.172, 0.158, 0.090, 0.66),
           ((1.425, -0.130, 1.512), 0.132, 0.125, 0.065, 0.66)]
EAR_LN = 0.34


def head_rings():
    """v4: the head flatter on the shoulder: the skull 0.03 lower, the muzzle 22 degrees down (v3: 28)."""
    if not v4():
        return H_RINGS
    z = {2: 1.722, 3: 1.703, 4: 1.676, 5: 1.646, 6: 1.602, 7: 1.557, 8: 1.526}
    return [((c[0], c[1], z.get(k, c[2] - 0.015)), *q) for k, (c, *q) in enumerate(H_RINGS)]


def head_w(p):
    k = 0.32 * ss(0.62, 1.20, p.x)
    return {"UpperTorso": 1 - k, "LeftUpperArm": k}


def wolf_head(hb, frames):
    """The wolf's head flat on the left shoulder: broad cheeks with long locks, a brow and a clear stop, a deep blunt
    muzzle with side walls reaching over the arm, the ears laid back."""
    rings = head_rings()
    pts = [Vector(q[0]) for q in rings]
    n_ = len(pts)
    C = 13
    rows = []
    fr = []
    for k in range(n_):
        _, W, H, D, A = rings[k]
        t = (pts[min(k + 1, n_ - 1)] - pts[max(k - 1, 0)]).normalized()
        up = Vector((0.42, -0.10, 1.0)).normalized() if k > 3 else Vector((0.12, 0.05, 1.0)).normalized()
        nn = (up - t * up.dot(t)).normalized()
        sd = t.cross(nn).normalized()
        fr.append((t, nn, sd))
        row = []
        box = 0.80 if k >= 5 else 1.0  # the muzzle squarer than the skull
        for i in range(C):
            f = i / (C - 1) * 2 - 1  # -1 .. 1 across
            an = f * math.pi * A
            s_, c_ = math.sin(an), math.cos(an)
            x = math.copysign(abs(s_) ** box, s_) * W
            h = c_ ** box * H if c_ > 0 else -abs(c_) * D
            if 2 <= k <= 4:  # brows either side of a shallow groove
                h += 0.034 * math.exp(-((abs(f) - 0.36) / 0.16) ** 2) - 0.020 * math.exp(-(f / 0.12) ** 2)
            if k == 5:  # the hollows of the eyes under them
                h -= 0.035 * math.exp(-((abs(f) - 0.52) / 0.18) ** 2)
            row.append(pts[k] + sd * x + nn * h)
        rows.append(row)
    rows = rows[::-1]  # V 0 at the nose
    e, (t, nn, sd) = pts[-1], fr[-1]
    K.push_out_head(rows, hb, 0.09)
    tip = e + t * 0.050 + nn * 0.030
    p = Piece("wolf_head", "L4_Leb", "fur", "face", head_w, rows=rows, closed=False, uvmode="norm", caps=(tip, None),
              inside=pts[4] - fr[4][1] * 0.3)
    cum = np.mean([[c / col[-1] for c in col] for col in p.col_cum], axis=0)
    FACE["v"] = np.array(cum[::-1])
    pcs = [p]
    c = e + t * 0.030 + nn * 0.080
    v, f = G.rounded_box(c, (0.175, 0.095, 0.110), 0.036, Matrix((sd, -t, nn)).transposed())
    pcs.append(Piece("wolf_nose", "L4_Leb", "fur" if v4() else "gem", "nose", head_w, verts=v, faces=f, inside=c))
    s = Surf(p)
    T_ = Tufts(s, "head_tufts", 17)
    r = T_.r
    back = {k: -fr[n_ - 1 - k][0] for k in range(n_)}

    def out_of(j, i):
        return (s.pt(j, i) - pts[n_ - 1 - int(j)]).normalized()
    for k in range(40):  # the hair of the crown and the nape, swept back from the face
        j, i = (r.uniform(4.2, 7.9), r.choice((r.uniform(1.4, 3.4), r.uniform(C - 4.4, C - 2.4)))) if k < 24 else (r.uniform(5.6, 7.95), r.uniform(2.5, C - 3.5))
        d = (back[int(j)] * 0.8 + out_of(j, i) * 0.5 - Z * 0.15).normalized()
        T_.add(j, i, d, r.uniform(0.08, 0.145), r.uniform(0.022, 0.036), 0.12, r.uniform(-0.2, 0.2), 0.012, own=0.2)
    for sg in (0, 1):  # the cheeks: three rows of long pale locks fanning out and back from the jaw
        for m, (j0, n, ln) in enumerate(((3.6, 7, (0.13, 0.19)), (4.5, 9, (0.19, 0.28)), (5.5, 8, (0.20, 0.30)))):
            for k in range(n):
                i = lerp(0.15, 2.7, (k + r.random()) / n)
                i = C - 1 - i if sg else i
                j = j0 + r.uniform(-0.35, 0.35)
                o = s.n(j, i)
                d = (back[int(j)] * r.uniform(0.75, 1.0) + out_of(j, i) * 0.45 - Z * 0.30).normalized()
                T_.add(j, i, d, r.uniform(*ln), r.uniform(0.030, 0.046), 0.42, r.uniform(-0.15, 0.15), 0.012, own=0.25)
                del o
    for k in range(12):  # over the seam between the head's back edge and the hide
        i = r.uniform(0.05, 0.5) if k % 2 else r.uniform(C - 1.5, C - 1.05)
        j = r.uniform(5.6, 7.9)
        d = (back[int(j)] * 0.7 + out_of(j, i) * 0.6 - Z * 0.5).normalized()
        T_.add(j, i, d, r.uniform(0.12, 0.22), r.uniform(0.024, 0.040), 0.10, r.uniform(-0.2, 0.2), 0.0, own=0.2)
    pcs.append(prune(T_, frames).piece("L4_Leb", p.inside))
    # the ears: a folded leaf each, laid back by 45 degrees and out
    t, nn, sd = fr[2]
    gap = 9.0
    for sg, nm in ((-1, "a"), (1, "b")):
        root = pts[2] + t * (0.20 if sg > 0 else 0.13) + sd * (sg * 0.255) + nn * 0.170
        # 45 degrees back; the front one leans off the wearer's head
        up = (nn * 0.62 - t * 0.68 + (Vector((0.24, -0.30, 0.0)) if sg > 0 else sd * -0.30)).normalized()
        if v4():  # 30 degrees back from upright
            up = (nn * 0.64 - t * 0.70 + (Vector((0.10, -0.30, 0.0)) if sg > 0 else sd * -0.30)).normalized()
        face = (sd * (sg * 0.62) + nn * 0.45 + t * 0.45)
        face = (face - up * face.dot(up)).normalized()
        ac = up.cross(face).normalized()
        rows_ = []
        for u_, a, b in ((0.0, 0.150, 0.060), (0.35, 0.150, 0.050), (0.72, 0.092, 0.032), (1.0, 0.014, 0.012)):
            c = root + up * ((EAR_LN - 0.03) * u_)
            rw = []
            for i in range(8):
                an = 2 * math.pi * i / 8
                y_ = math.sin(an)
                rw.append(c + ac * (math.cos(an) * a) + face * (y_ * b - (0.055 * (1 - u_ * 0.8) if y_ > 0.9 else 0.0)))
            rows_.append(rw)
        pcs.append(Piece("wolf_ear_" + nm, "L4_Leb", "fur", "ear", head_w, rows=rows_, closed=True, uvmode="norm", caps=(None, root + up * EAR_LN),
                         share="ear", inside=root + up * 0.12))
        near = min((hb.find_nearest(q)[3], tuple(round(x, 2) for x in q)) for q in [q for rw in rows_[1:] for q in rw] + [root + up * EAR_LN])
        print("  ear", nm, "to the wearer's head", near, flush=True)
        gap = min(gap, near[0])
    GAPS["ucho"] = round(gap, 3)
    GAPS["leb"] = round(min(hb.find_nearest(q)[3] for row in rows for q in row), 3)
    return pcs


GAPS = {}


# ---------------------------------------------------------------------------------------------------------------
# L5 the tail

TAIL = {"root": None}
TAIL_LN = 1.11  # v4: the tip 0.2-0.3 under the hind paws
TAIL_SW = {"rest": (0, 0, 0), "walk": (15.0, 10.0, -9.0), "run": (27.0, 10.0, -18.0)}


def tail_root(p):
    s = Surf(p)
    q = s.pt(1.3, (s.C - 1) / 2)
    TAIL["root"] = Vector((0.0, q.y - 0.05, q.z + 0.03))


def tail(frames):
    base = TAIL["root"]
    L = [0.0, 0.10, 0.23, 0.40, 0.58, 0.75, 0.90, 1.01]
    a = [0.10, 0.135, 0.180, 0.215, 0.220, 0.190, 0.130, 0.050]
    if v4():
        L = [l_ * TAIL_LN for l_ in L]
        a = [0.150, 0.200, 0.235, 0.245, 0.235, 0.200, 0.135, 0.050]
    path = [base + Vector((0.035 * math.sin(l_ * 3.2), 0.13 * ss(0, 0.3, l_) + 0.075 * l_ * l_, 0.05 - l_)) for l_ in L]
    N = 10
    rows = []
    for k in range(len(L) - 1, -1, -1):
        # U 0.5 faces back: start at the front (-y)
        rows.append([path[k] + Vector((-math.sin(2 * math.pi * i / N) * a[k], -math.cos(2 * math.pi * i / N) * a[k] * 0.80, 0)) for i in range(N)])

    def wt(q_):
        e = ss(0.30, 0.55, base.z - q_.z)
        return {"Tail": 1 - e, "TailEnd": e} if e > 0 else {"Tail": 1.0}
    t = Piece("tail", "L5_Ogon", "fur", "tail", wt, rows=rows, closed=True, uvmode="norm", caps=(path[-1] - Z * 0.06, path[0] + Z * 0.02), inside=path[3])
    st = Surf(t)
    st.nor = [[(q_ - path[len(L) - 1 - j]).normalized() for q_ in row] for j, row in enumerate(rows)]
    T_ = Tufts(st, "tail_tufts", 23)
    r = T_.r
    for k in range(86 if v4() else 104):
        j = r.uniform(0.2, 6.6)
        i = r.uniform(0, N)
        n = st.n(j, i)
        d = (-Z + n * r.uniform(0.18, 0.42) + X * r.uniform(-0.2, 0.2)).normalized()
        T_.add(j, i, d, lerp(0.12, 0.23, r.random() ** 1.3), r.uniform(0.022, 0.038), 0.16, r.uniform(-0.18, 0.18), 0.015)
    return [t, prune(T_, frames).piece("L5_Ogon", path[3])]


def add_tail_bones(body):
    arm, b = body.arm, TAIL["root"]
    bpy.context.view_layer.objects.active = arm
    arm.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    for bn, h, par in (("Tail", b, "LowerTorso"), ("TailEnd", b + Vector((0, 0.10, -0.38)), "Tail")):
        eb = arm.data.edit_bones.new(bn)
        eb.head, eb.tail = h, h + Vector((0, 0, 0.3))
        eb.align_roll(Vector((0, -1, 0)))
        eb.parent = arm.data.edit_bones[par]
    bpy.ops.object.mode_set(mode="OBJECT")
    arm.select_set(False)


_kit_pose = K.set_pose


def set_pose(body, name):
    """The kit's poses; the tail swings back with the stride and a little to the side."""
    _kit_pose(body, name)
    arm = body.arm
    if "Tail" not in arm.pose.bones:
        return
    a, e, side = TAIL_SW.get(name, (0, 0, 0))
    for bn, deg, sd in (("Tail", a, side), ("TailEnd", e, side * 1.3)):
        m = arm.data.bones[bn].matrix_local.to_3x3().inverted()
        arm.pose.bones[bn].matrix_basis = (Matrix.Rotation(math.radians(deg), 4, (m @ X).normalized())
                                           @ Matrix.Rotation(math.radians(sd), 4, (m @ Y).normalized()))
    bpy.context.view_layer.update()


K.set_pose = set_pose


# ---------------------------------------------------------------------------------------------------------------
# L7 sash, belt, knife, snares, pouch, necklace


def waist_ring(prof, C=26, tilt=0.02):
    return [[U.waist_pt(90 + 360 * i / C, dr, 0.48 + dz + tilt * math.sin(math.radians(90 + 360 * i / C) + 0.4)) for i in range(C)] for dr, dz in prof]


def waist():
    pcs = []
    tw = U.torso_w
    rows = waist_ring([(-0.016, -0.150), (0.016, -0.135), (0.030, -0.070), (0.034, 0.030), (0.020, 0.075), (0.026, 0.105), (-0.010, 0.135)], 18 if v4() else 22)
    pcs.append(Piece("sash", "L7_Pas", "linen", "sash", tw, rows=rows, closed=True, inside=Vector((0, 0, 0.48))))
    rows = waist_ring([(0.030, -0.052), (0.050, -0.045), (0.050, 0.030), (0.030, 0.038)], 18 if v4() else 20, 0.045)
    pcs.append(Piece("belt", "L7_Pas", "leather", "belt", tw, rows=rows, closed=True, inside=Vector((0, 0, 0.48))))
    # a bone toggle through a loop closes the belt
    c = U.waist_pt(-90, 0.085, 0.45)
    pcs.append(Piece("toggle", "L7_Pas", "bone", "bone", tw, rows=G.lathe(c, (X + Z * 0.25).normalized(), [(0.022, -0.10), (0.038, -0.05), (0.032, 0.0), (0.038, 0.05), (0.022, 0.10)], 6),
                     closed=True, uvmode="norm", caps=(c - (X + Z * 0.25).normalized() * 0.112, c + (X + Z * 0.25).normalized() * 0.112), inside=c))
    ring = [c + Vector((math.cos(q * math.pi / 4) * 0.045, 0.012, math.sin(q * math.pi / 4) * 0.055)) for q in range(8)]
    pcs.append(Piece("toggle_loop", "L7_Pas", "leather", "thong", tw, rows=G.tube_rows(ring, 0.014, 4), closed=True, uvmode="norm", share="thong", inside=c))
    # the sash's knot over the left front hip and two ends of uneven length
    t0 = -57
    c = U.waist_pt(t0, 0.075, 0.47)
    v, f = G.rounded_box(c, (0.17, 0.12, 0.19), 0.045, G.mat_look(U.outward(t0)))
    pcs.append(Piece("sash_knot", "L7_Pas", "linen", "sash_knot", tw, verts=v, faces=f, inside=c))
    r = random.Random(5)
    for nm, dt, z1, w in (("a", 4.0, -0.40, 0.125), ("b", -8.0, -0.16, 0.115)):
        rows = []
        for j in range(7):
            q = j / 6
            z = lerp(z1, 0.42, q)
            t = t0 + dt * (1.6 - q)
            o = U.outward(t)
            sd = Vector((-o.y, o.x, 0))
            cc = (U.on_skirt(t, min(z, 0.40), 0.055 + (0.025 if nm == "b" else 0.0)) if z < 0.36 else U.waist_pt(t, 0.085, z))
            ww = w * lerp(1.0, 0.50, q ** 1.6)
            rows.append([cc + sd * (ww * g) + o * (0.022 * math.cos(g * 7 + j * 0.7)) for g in (-1, -0.35, 0.35, 1)])
        pcs.append(Piece("sash_end_" + nm, "L7_Pas", "linen", "sash_end", U.skirt_w, rows=rows, closed=False,
                         double={"thick": 0.018, "style": "sash_end", "slot": "linen", "density": 0.6}, inside=Vector((0, 0, 0))))
        for k in range(5):
            b = rows[0][0].lerp(rows[0][3], (k + 0.5) / 5)
            pcs.append(ZS.cord([b + Z * 0.02, b - Z * r.uniform(0.07, 0.13) + X * r.uniform(-0.015, 0.015)], 0.016, f"fringe_{nm}_{k}", "L7_Pas", U.skirt_w, "fringe"))
    # the bone knife, slanted at the right front hip
    t = -128
    o = U.outward(t)
    top = U.waist_pt(t, 0.085, 0.50)
    low = U.on_skirt(t - 9, 0.02, 0.055)
    d = (top - low).normalized()
    w = K.w_fixed(U.skirt_w(low.lerp(top, 0.6)))
    sd = d.cross(o).normalized()

    def flat(c, a, b, n=8):
        return [c + sd * (math.cos(2 * math.pi * i / n) * a) + o * (math.sin(2 * math.pi * i / n) * b) for i in range(n)]
    rows = [flat(low, 0.022, 0.016), flat(low + d * 0.06, 0.055, 0.026), flat(low + d * 0.30, 0.070, 0.032), flat(low + d * 0.42, 0.078, 0.040), flat(low + d * 0.43, 0.050, 0.02)]
    pcs.append(Piece("sheath", "L7_Pas", "leather", "sheath", w, rows=rows, closed=True, uvmode="norm", caps=(low - d * 0.015, None), inside=low + d * 0.2))
    h0 = low + d * 0.41
    rows = [flat(h0, 0.036, 0.024, 6), flat(h0 + d * 0.10, 0.030, 0.024, 6), flat(h0 + d * 0.20, 0.036, 0.028, 6), flat(h0 + d * 0.245, 0.064, 0.036, 6), flat(h0 + d * 0.285, 0.055, 0.030, 6)]
    pcs.append(Piece("knife_grip", "L7_Pas", "bone", "bone", w, rows=rows, closed=True, uvmode="norm", caps=(None, h0 + d * 0.278), inside=h0 + d * 0.1))
    for k in range(3):
        ring = flat(h0 + d * (0.045 + 0.028 * k), 0.040, 0.032, 6)
        pcs.append(Piece(f"grip_wrap_{k}", "L7_Pas", "leather", "thong", w, rows=G.tube_rows(ring, 0.011, 3), closed=True, uvmode="norm", share="thong", inside=h0))
    # snares: two wire loops and a peg on a thong at the left hip
    t = -33
    o = U.outward(t)
    c = U.on_skirt(t, 0.10, 0.075)
    w = K.w_fixed(U.skirt_w(c))
    sd = Vector((-o.y, o.x, 0))
    pcs.append(ZS.cord([U.waist_pt(t, 0.05, 0.45), c + Z * 0.15 + o * 0.01], 0.016, "snare_cord", "L7_Pas", w, "thong"))
    m_ = 11 if v4() else 14
    for k, (rr, dx, dz) in enumerate(((0.155, 0.02, 0.0), (0.125, -0.05, -0.05))):
        ring = [c + sd * (dx + math.cos(2 * math.pi * q / m_) * rr) + Z * (dz + math.sin(2 * math.pi * q / m_) * rr * 1.1) + o * (0.025 * k + 0.012 * math.sin(4 * math.pi * q / m_)) for q in range(m_)]
        pcs.append(Piece(f"snare_{k}", "L7_Pas", "metal", "wire", w, rows=G.tube_rows(ring, 0.012, 3), closed=True, uvmode="norm", share="wire", inside=c))
    q = c + Z * 0.02 + o * 0.045
    ax = (Z + sd * 0.35).normalized()
    pcs.append(Piece("snare_peg", "L7_Pas", "wood", "peg", w, rows=G.lathe(q, ax, [(0.012, -0.17), (0.030, -0.10), (0.030, 0.13), (0.034, 0.14)], 6), closed=True, uvmode="norm",
                     caps=(q - ax * 0.19, q + ax * 0.142), inside=q))
    # a pouch at the right side, its flap laced
    t = -151
    c = U.waist_pt(t, 0.065, 0.29)
    v, f = G.rounded_box(c, (0.23, 0.11, 0.26), 0.045, G.mat_look(U.outward(t)))
    pcs.append(Piece("pouch", "L7_Pas", "leather", "pouch", tw, verts=v, faces=f, inside=c))
    c2 = c + Z * 0.06 + U.outward(t) * 0.018
    v, f = G.rounded_box(c2, (0.25, 0.115, 0.15), 0.03, G.mat_look(U.outward(t)))
    pcs.append(Piece("pouch_flap", "L7_Pas", "leather", "pouch_flap", tw, verts=v, faces=f, inside=c2))
    pcs.append(bead(c + U.outward(t) * 0.09 - Z * 0.02, 0.03, "pouch_bead", "L7_Pas", K.w_fixed(tw(c))))
    return pcs


def necklace(bvh):
    """Wolf fangs of uneven length on a cord, a bone disc in the middle."""
    pcs = []
    n = 21
    pts = []
    for k in range(n):
        f = k / (n - 1) * 2 - 1
        x = 0.36 * math.sin(f * math.pi / 2)
        z = 1.80 - 0.42 * math.cos(f * math.pi / 2) ** 0.8
        q = ray_front(bvh, x, z, 0.030)
        pts.append(q)
    ys = [q.y for q in pts]
    for k, q in enumerate(pts):
        q.y = min(ys[max(0, k - 1):k + 2])
    w = K.w_fixed({"UpperTorso": 1.0})
    pcs.append(ZS.cord(pts, 0.014, "neck_cord", "L7_Pas", w, "thong", 3))
    for m, (k, ln) in enumerate(((4, 0.10), (6, 0.13), (8, 0.17), (12, 0.18), (14, 0.13), (16, 0.10))):
        b = pts[k]
        sx = 1 if b.x > 0 else -1
        r0 = 0.018 + ln * 0.10
        rows, c = [], b - Y * 0.012 + Z * 0.012
        for q, rr in ((0, 0.8), (0.3, 1.0), (0.68, 0.62)):
            cc = c + Vector((sx * -0.05 * q * q, -0.012 * q, -ln * q))
            rows.append([cc + Vector((math.cos(a) * r0 * rr, math.sin(a) * r0 * rr, 0)) for a in [2 * math.pi * i / 6 for i in range(6)]])
        rows = rows[::-1]
        pcs.append(Piece(f"fang_{m}", "L7_Pas", "bone", "fang", w, rows=rows, closed=True, uvmode="norm",
                         caps=(c + Vector((sx * -0.05, -0.012, -ln)), None), share="fang", inside=c - Z * ln * 0.4))
    b = pts[10] - Y * 0.012 - Z * 0.05
    pcs.append(Piece("neck_disc", "L7_Pas", "bone", "disc", w, rows=G.lathe(b, -Y, [(0.066, -0.012), (0.070, 0.004), (0.055, 0.018)], 10), closed=True, uvmode="norm",
                     caps=(None, b - Y * 0.014), inside=b))
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# L8 bracers and fur cuffs, L9 boots


def fur_ring(name, layer, c, prof, wt, style, seed, n_t, ln, N=14, wob=0.018):
    """A hanging fur cuff: rings (z, a, b) top to bottom about c, a ragged lower edge and tufts all round."""
    r = random.Random(seed)
    rows = []
    for k, (z, a, b) in enumerate(prof):
        rows.append([Vector((c.x + math.cos(2 * math.pi * i / N) * (a + r.uniform(-wob, wob)), c.y + math.sin(2 * math.pi * i / N) * (b + r.uniform(-wob, wob)),
                             z + (r.uniform(-0.03, 0.03) if k in (1, 2) else 0))) for i in range(N)])
    p = Piece(name, layer, "fur", style, wt, rows=rows, closed=True, uvmode="norm", share=style, inside=Vector((c.x, c.y, (prof[0][0] + prof[-1][0]) / 2)))
    s = Surf(p)
    s.nor = [[Vector((q.x - c.x, q.y - c.y, 0.12)).normalized() for q in row] for row in rows]
    T_ = Tufts(s, name + "_tufts", seed)
    R = len(prof)
    for k in range(n_t):
        low = k < n_t * 0.55
        j = r.uniform(1.6, 2.1) if low else r.uniform(2.2, R - 1.05)
        i = (k * 0.618 % 1) * N
        nn = s.n(j, i)
        T_.add(j, i, (-Z + nn * r.uniform(0.10, 0.35) + nn.cross(Z) * r.uniform(-0.35, 0.35)).normalized(), r.uniform(*ln), r.uniform(0.018, 0.033), 0.12,
               r.uniform(-0.2, 0.2), 0.012)
    return [p, T_.piece(layer, p.inside)]


def arms():
    pcs = []
    for side, sx in (("Left", 1.0), ("Right", -1.0)):
        LA = side + "LowerArm"
        c = Vector((sx * 0.958, -0.005, 0))
        prof = [(0.20, 0.205, 0.225), (0.30, 0.215, 0.236), (0.44, 0.228, 0.250), (0.55, 0.242, 0.266), (0.575, 0.226, 0.250)]
        rows = [G.ring(Vector((c.x, c.y, z)), a, b, 2.1, 14) for z, a, b in prof]
        pcs.append(Piece("bracer_" + side, "L8_Rece", "leather", "bracer", LA, rows=rows, closed=True, uvmode="norm", share="bracer", inside=c + Z * 0.4))
        for k, z in enumerate((0.36, 0.50)):
            m = 9 if v4() else 12
            ring = [Vector((c.x + math.cos(2 * math.pi * q / m) * (0.238 + 0.012 * k), c.y + math.sin(2 * math.pi * q / m) * (0.260 + 0.012 * k), z + 0.010 * math.sin(4 * math.pi * q / m))) for q in range(m)]
            pcs.append(Piece(f"bracer_strap_{side}_{k}", "L8_Rece", "leather", "thong", LA, rows=G.tube_rows(ring, 0.021, 3), closed=True, uvmode="norm", share="thong", inside=c + Z * z))
        pcs += fur_ring("cuff_" + side, "L8_Rece", c, [(0.075, 0.178, 0.205), (0.02, 0.232, 0.255), (0.07, 0.262, 0.285), (0.17, 0.268, 0.290), (0.255, 0.238, 0.260), (0.27, 0.205, 0.225)], LA, "cuff",
                        31 if sx > 0 else 32, 21 if v4() else 26, (0.08, 0.16), 12, 0.012)
    return pcs


def boots():
    out = []
    for p in U.boots():
        if p.name.startswith(("boot_cuff", "lace")):
            continue
        p.layer = "L9_Buty"
        if p.name.startswith("boot_shaft"):
            c = sum((q for row in p.rows for q in row), Vector()) / sum(len(row) for row in p.rows)
            for row in p.rows:
                for q in row:
                    q.x, q.y = c.x + (q.x - c.x) * 1.10, c.y + (q.y - c.y) * 1.10
        out.append(p)
    a = cialo_b.J("LeftAnkle")
    for side, sx in (("Left", 1.0), ("Right", -1.0)):
        c = Vector((sx * a.x, a.y + 0.025, 0))
        LL = side + "LowerLeg"
        out += fur_ring("bootfur_" + side, "L9_Buty", c, [(-1.53, 0.30, 0.31), (-1.60, 0.372, 0.385), (-1.52, 0.405, 0.418), (-1.36, 0.398, 0.412), (-1.22, 0.376, 0.390), (-1.14, 0.345, 0.355), (-1.12, 0.300, 0.305)],
                        LL, "bootfur", 51 if sx > 0 else 52, 27 if v4() else 40, (0.10, 0.19), 14, 0.016)
        # a thong wound twice round the fur and tied outside
        for k, (z, dz) in enumerate(((-1.44, 0.045), (-1.29, -0.045))):
            m = 9 if v4() else 11
            ring = [Vector((c.x + math.cos(2 * math.pi * q / m) * 0.404, c.y + math.sin(2 * math.pi * q / m) * 0.418, z + dz * math.sin(2 * math.pi * q / m + sx))) for q in range(m)]
            out.append(Piece(f"boot_thong_{side}_{k}", "L9_Buty", "leather", "thong", LL, rows=G.tube_rows(ring, 0.022, 3), closed=True, uvmode="norm", share="thong", inside=c + Z * z))
        f = c + Vector((sx * 0.30, -0.31, -1.365))
        for k, (dx, ln) in enumerate(((-0.04, 0.17), (0.04, 0.21))):
            out.append(ZS.cord([f + Z * 0.02, f + Vector((dx * 0.6, -0.035, -ln * 0.5)), f + Vector((dx, -0.030, -ln))], 0.016, f"boot_tie_{side}_{k}", "L9_Buty", LL, "thong"))
        out.append(bead(f, 0.036, f"boot_bead_{side}", "L9_Buty", K.w_fixed({LL: 1.0})))
    return out


# ---------------------------------------------------------------------------------------------------------------
# styles


def styles():
    A, AD, AL = accent()
    cap = U.lay_highlight_cap(0.90)
    st = {}
    wool = dict(col=WOOL, weave=0.0, slub=0.08, mottle=0.08)
    st["shirt"] = dict(wool, density=0.6, layers=[lay_herring(WOOL_L), U.lay_lacing(1.18, 1.62, 0.09, VEST_L, n=4, eyelet=BONE, su0=-0.75, cord=0.014)])
    st["sleeve"] = dict(wool, fold_amount=0.34, ridge=0.6, density=0.9, layers=[
        lay_herring(WOOL_L), U.lay_ash_dust(0.10, 11, 0.4, WOOL_L), U.lay_sewn_seams((0.0,), 0.74, 1.12), U.lay_creases(6, 0.35, 49, 0.14),
        U.lay_patch(0.38, 0.40, 0.24, 0.26, VEST_L, seed=4, rot=5.0, thread=BONE), cap])
    st["shirt_tail"] = dict(wool, fold_amount=0.32, density=0.8, layers=[lay_herring(WOOL_L), U.lay_band("bottom", 0.05, WOOL_D, AL, motif="dots", motif_col=AL, spacing=0.07, lines=1, offset=0.03),
                                                                       U.lay_frayed(3, 0.05), U.lay_hem_wear(0.3, 0.12, 5)])
    st["lining_wool"] = dict(col=WOOL_D, weave=0.04, mottle=0.08, fold_amount=0.1, density=0.3, edge_light=0.0, layers=[])
    st["lining_vest"] = dict(col=VEST_D, weave=0.0, mottle=0.1, fold_amount=0.1, density=0.3, edge_light=0.0, layers=[])
    st["hide_in"] = dict(col="#A08A6E", weave=0.0, mottle=0.12, fold_amount=0.0, density=0.35, edge_light=0.0, layers=[U.lay_scuffs(0.15, 91, "#C2AE90")])
    for s_ in ("Left", "Right"):
        st["trousers_" + s_] = dict(col=TROUSER, weave=0.06, weave_period=0.028, diag=True, mottle=0.08, density=0.7, layers=[
            U.lay_sewn_seams((0.0, 0.5), 0.76, 1.10), U.lay_creases(5, 0.4, 25, 0.14), U.lay_ash_dust(0.10, 27, 0.4, "#6E776F"),
            U.lay_patch(-0.45, 0.62, 0.26, 0.24, "#5F5A48", seed=6, rot=-7.0, thread="#A9A184"), U.lay_hem_wear(0.4, 0.08, 29)])
    lea = [U.lay_scuffs(0.20, 71, VEST_L), U.lay_ash_dust(0.12, 73, 0.5, "#8D6D52")]
    st["vest_torso"] = dict(kind="leather", col=VEST, layers=lea + [
        lay_whip(-0.52, 0.02, 0.80, "#A98D68", 9, 0.07), lay_whip(0.52, 0.02, 0.80, "#A98D68", 9, 0.07), lay_whip(0.0, 0.05, 0.9, "#A98D68", 9, 0.06),
        lay_zigzag((), AL, 0.022, 0.085, 0.012, True, 0.055), ZS.lay_toggles((0.24, 0.40), BONE), U.lay_band("edges", 0.022, VEST_D, VEST_D, motif="dots", motif_col=VEST_D, lines=0, spacing=1), cap])
    st["vest_skirt"] = dict(kind="leather", col=VEST, layers=lea + [
        U.lay_sewn_seams((-0.75, -0.38, 0.38, 0.75), 0.70, 1.15), U.lay_band("bottom", 0.105, VEST_D, VEST_L, motif="dots", motif_col=VEST_D, lines=2, spacing=1, offset=0.03),
        lay_zigzag((0.083,), AL, 0.026, 0.10, 0.014), U.lay_creases(8, 0.4, 53, 0.16), cap])
    st["pelt"] = dict(col=GREY, fold_amount=0, edge_light=0.0, density=1.5, layers=[lay_pelt_fur()])
    st["leg"] = dict(col=GREY, fold_amount=0, edge_light=0.0, density=2.4, layers=[lay_leg_fur()])
    st["paw"] = dict(col=CREAM, fold_amount=0, edge_light=0.0, density=1.5, layers=[lay_paw()])
    st["face"] = dict(col=GREY, fold_amount=0, edge_light=0.0, density=2.0, layers=[lay_face()])
    st["ear"] = dict(col=SADDLE, fold_amount=0, edge_light=0.0, density=1.4, layers=[lay_ear()])
    st["tail"] = dict(col=GREY, fold_amount=0, edge_light=0.0, density=1.35, layers=[lay_tail_fur()])
    st["cuff"] = dict(col=CREAM, fold_amount=0, edge_light=0.0, density=1.2, layers=[lay_trim_fur()])
    st["bootfur"] = dict(col=CREAM, fold_amount=0, edge_light=0.0, density=1.1, layers=[lay_trim_fur("#66615B", "#332F2D", seed=22, size=(0.12, 0.22))])
    st["nose"] = dict(col="#28201F", weave=0, mottle=0.1, fold_amount=0, edge_light=0.15 if v4() else 0.5, density=1.2, layers=[])
    st["claw"] = dict(col="#3A302A", weave=0, mottle=0.1, fold_amount=0, edge_light=0.2, density=1.0, layers=[])
    st["bone"] = dict(col=BONE, weave=0, mottle=0.08, fold_amount=0, edge_light=0.1, density=1.3, layers=[lay_bone()])
    st["fang"] = dict(col="#E2D8BC", weave=0, mottle=0.05, fold_amount=0, edge_light=0.0, density=1.5, layers=[
        lambda cv: cv.__setattr__("img", mixc(cv.img, P.hexf("#8A6B42"), np.clip((cv.V - 0.62) / 0.3, 0, 1)))])
    st["disc"] = dict(col=BONE, weave=0, mottle=0.08, fold_amount=0, edge_light=0.1, density=1.6, layers=[
        lambda cv: cv.mul((1 - 0.6 * np.exp(-((cv.V - 0.42) / 0.05) ** 2) - 0.45 * ((np.abs((cv.U * 6) % 1 - 0.5) < 0.10) & (cv.V > 0.5))).astype(np.float32))])
    st["thong"] = dict(kind="leather", col="#3B2A1E", density=0.8, layers=[lambda cv: cv.mul((1 + 0.25 * np.sin(2 * math.pi * (cv.U + cv.sv / 0.05))).astype(np.float32))])
    st["thong_knot"] = dict(kind="leather", col="#463223", density=1.0, layers=[U.lay_cord_twist(0.05)])
    st["quiver"] = dict(kind="leather", col="#6A472E", density=1.0, layers=[U.lay_scuffs(0.2, 61, "#93694A"), lay_whip(0.0, 0.10, 0.86, "#B0946C", 12, 0.07), lay_zigzag((1.16, 1.28), AL, 0.03, 0.11, 0.014),
                                                                            U.lay_band("bottom", 0.02, VEST_D, VEST_D, motif="dots", lines=0, spacing=1, offset=0.17)])
    st["shaft"] = dict(col="#8C6A44", weave=0, mottle=0.12, fold_amount=0, density=0.4, layers=[])
    for k, c0, c1 in (("vane_a", "#D9D0BB", "#6A625A"), ("vane_b", A, AD)):
        def vane(cv, c0=c0, c1=c1):
            s = 0.5 + 0.5 * np.sin((cv.su * 0.9 + cv.sv) * 2 * math.pi / 0.022)
            cv.img = mixc(np.broadcast_to(P.hexf(c0), cv.img.shape) * (0.86 + 0.18 * s)[..., None], P.hexf(c1), np.clip(np.sin(cv.V * 9.5) * 2.2 - 1.0, 0, 1) * 0.8)
        st[k] = dict(col=c0, weave=0, fold_amount=0, edge_light=0.0, density=1.6, layers=[vane])
    st["sash"] = dict(col=A, weave=0.06, slub=0.08, mottle=0.10, density=1.0, layers=[
        lay_stripes_v([(0.16, 0.22, AD), (0.78, 0.84, AD), (0.24, 0.27, AL)]), lay_herring(AL, 0.05), U.lay_creases(14, 0.9, 87, 0.22), cap])
    st["sash_knot"] = dict(col=A, weave=0.06, mottle=0.10, density=1.2, layers=[U.lay_creases(5, 0.9, 88, 0.3)])
    st["sash_end"] = dict(col=A, weave=0.06, slub=0.08, mottle=0.10, fold_amount=0, density=1.1, layers=[
        lay_stripes_v([(0.04, 0.09, AD), (0.11, 0.14, AL), (0.16, 0.24, AD), (0.26, 0.29, AL)]), lay_herring(AL, 0.05), U.lay_creases(3, 0.9, 89, 0.16)])
    st["fringe"] = dict(col=A, weave=0.0, mottle=0.1, fold_amount=0, density=0.6, layers=[
        lambda cv: cv.__setattr__("img", mixc(cv.img, P.hexf(AD) * 0.72, np.clip((cv.V - 0.25) / 0.45, 0, 1)))])
    st["belt"] = dict(kind="leather", col=LEATHER, density=0.9, layers=[U.lay_scuffs(0.16, 69)])
    st["sheath"] = dict(kind="leather", col=LEATHER_L, density=1.3, layers=[U.lay_scuffs(0.14, 65), lay_whip(-0.5, 0.05, 0.95, "#B0946C", 8, 0.05), lay_zigzag((0.36,), AL, 0.016, 0.06, 0.012)])
    st["wire"] = dict(kind="silver", col="#8C9298", tarnish=0.5, density=0.6)
    st["peg"] = dict(col="#8A6844", weave=0, mottle=0.14, fold_amount=0, edge_light=0.3, density=1.2, layers=[U.lay_lines_v(0.03, "#5E4228", 0.006)])
    st["pouch"] = dict(kind="leather", col=LEATHER_L, density=1.0, layers=[U.lay_scuffs(0.16, 75)])
    st["pouch_flap"] = dict(kind="leather", col=VEST, density=1.0, layers=[U.lay_scuffs(0.16, 77)])
    st["bracer"] = dict(kind="leather", col=LEATHER_L, density=1.0, layers=[U.lay_scuffs(0.18, 78, "#93694A"), lay_whip(-0.5, 0.10, 0.95, "#B0946C", 6, 0.06), lay_whip(0.5, 0.10, 0.95, "#B0946C", 6, 0.06)])
    st["boot"] = dict(kind="leather", col="#4A3627", layers=[U.lay_scuffs(0.20, 79, "#7A5C44")])
    st["boot_shaft"] = dict(kind="leather", col="#58402D", layers=[U.lay_scuffs(0.18, 81, "#7A5C44"), U.lay_creases(4, 0.25, 83, 0.14), U.lay_lacing(0.04, 0.62, 0.10, "#B0946C", n=6, eyelet=BONE, cord=0.014)])
    return st


# ---------------------------------------------------------------------------------------------------------------


def outfit(body):
    hb = K.head_bvh(body)
    pcs = underwear() + vest()
    fit_body(body, {p.name: p for p in pcs})
    wa, qv = waist(), quiver()
    bt = boots()
    sash = [p for p in wa if p.name in ("sash", "belt")]
    under = [p for p in pcs + bt + sash if p.kind == "grid" and p.name.startswith(("vest", "shirt_tail", "trousers", "sleeve", "boot_shaft", "bootfur", "sash", "belt"))]
    ar = arms()
    pl, _ = pelt(body, [p for p in under if not p.name.startswith("sleeve")], under, qv[0],
                 [p for p in pcs + ar if p.name.startswith(("sleeve", "bracer_L", "bracer_R", "cuff")) and p.kind == "grid"])
    limbs = [sd + n for sd in ("Left", "Right") for n in ("UpperArm", "LowerArm", "UpperLeg", "LowerLeg", "Foot")]
    chest = K.grid_bvh([p for p in pcs if p.name in ("vest_torso", "shirt_torso")] + sash)
    tail_root(pl)
    add_tail_bones(body)
    fr = worn_frames(body, limbs, [p for p in under if p.name.startswith(("sleeve", "bootfur", "boot_shaft"))])
    pcs += [pl, pelt_tufts(pl, fr)] + wolf_head(hb, K.pose_frames(body, ("UpperTorso",), ("rest",))) + front_legs(chest) + hind_legs(pl, fr) + tail(fr) + qv + wa + necklace(chest) + ar + bt
    for p in pcs:
        if p.kind == "grid":
            p.measure()
    return pcs


def fit_body(body, al):
    """Points that sit in the body in the rest, walk or run pose move out the shortest way (the kit's fit)."""
    fr = K.pose_frames(body, ("UpperTorso", "LeftUpperArm", "RightUpperArm"))
    for n in ("shirt_torso", "vest_torso"):
        K.push_out_body(al[n].rows, fr, al[n].weights, lambda q: Vector((-math.copysign(1, q.x), 0, 0)), reach=0.16, tol=0.01)
    for sd, sx in (("Left", 1.0), ("Right", -1.0)):
        fr = K.pose_frames(body, ("UpperTorso", sd + "UpperArm"))
        p = al["sleeve_" + sd]
        K.push_out_body(p.rows, fr, p.weights, Vector((sx, 0, 0)))
        fr = K.pose_frames(body, ("LowerTorso", sd + "UpperLeg", sd + "LowerLeg"))
        p = al["trousers_" + sd]
        K.push_out_body(p.rows, fr, p.weights, lambda q, sx=sx: Vector((q.x - sx * 0.34, q.y, 0)).normalized(), reach=0.12, tol=0.01)
    fr = K.pose_frames(body, ("LowerTorso", "LeftUpperLeg", "RightUpperLeg"))
    for n, tol in (("shirt_tail", 0.0), ("vest_skirt", -0.022)):
        p = al[n]
        K.push_out_body(p.rows, fr, p.weights, lambda q: Vector((q.x, q.y, 0)).normalized(), reach=0.2, tol=tol + 0.012)


def soft_normals(ob, pcs):
    """The tufts take the normals of the fur they grow from (custom normals; everything else keeps its own)."""
    me = ob.data
    ns = [Vector((0, 0, 0))] * len(me.vertices)
    rng = {n: (int(a), int(b)) for n, a, b in (q.split(",") for q in ob["piece_ranges"].split(";"))}
    hit = False
    for p in pcs:
        if getattr(p, "vnor", None):
            a, _ = rng[p.name]
            for k, n in enumerate(p.vnor):
                ns[a + k] = n
            hit = True
    if hit:
        me.normals_split_custom_set_from_vertices(ns)


TITLES = {
    "v1a": "Wilcza Skora v1a - skora prosto przez oba barki, leb na lewym, oliwkowa szarfa",
    "v1b": "Wilcza Skora v1b - skora na skos przez lewy bark, rdzawa szarfa",
    "v4": "Wilcza Skora v4 - jak v3: leb plasko, ciemny czubek i jasne policzki, grubszy ogon z jasna nasada",
    "v3": "Wilcza Skora v3 - cala skora wilka na plecach, leb na lewym barku, lapy zwiazane na piersi, puszysty ogon",
}
FUR = ("pelt", "leg", "paw", "face", "ear", "tail", "cuff", "bootfur")


def build_variant(variant, templates, out, opt):
    global VARIANT
    VARIANT = variant
    ZS.VARIANT = "v5"
    U.VARIANT = "v2"
    G.ROW_UNIFORM = True
    lclib.clear()
    body = cialo_b.build(templates)
    pcs = outfit(body)
    sty = styles()
    K.SLOT_PROPS.update({"leather": (0.70, 0.0, 0.0, 0.0), "fur": (0.95, 0.0, 0.10, 0.0), "gem": (0.35, 0.0, 0.0, 0.0),
                         "metal": (0.48, 0.80, 0.0, 0.0)})
    K.CFG.update({"bg": SADDLE, "shadow_prefixes": ("fang", "neck_", "knot", "toggle", "sheath", "snare", "pouch"), "shadow_rims": (),
                  "receivers": ("L1_Spodnia", "L2_Kamizela", "L7_Pas"), "glow": [],
                  "title_roblox": f"Wilcza Skora {variant} - tylko mapy Roblox (kolor, normal, MR)"})
    K.EMISSION = 0.0
    for p in pcs:
        p.dens = sty[p.style].get("density", 1.0)
        if p.kind == "grid" and p.uvmode == "norm" and p.H > 4 * p.W:
            p.dens *= 0.4 if p.slot != "fur" else 0.75
    # a shared texture belongs to the grid piece that carries it, so that one is packed and painted first
    order = sorted(pcs, key=lambda p: getattr(p, "vnor", None) is not None)
    density = G.pack(order, ATLAS, mode="guillotine", pad=4, fill=0.03)
    albedo, height = K.paint_atlas(order, sty, density)
    os.makedirs(out, exist_ok=True)
    atlas_img = K.to_image("ws_albedo", albedo)
    ao_img = bpy.data.images.new("ws_ao", ATLAS, ATLAS, alpha=False)
    ao_img.colorspace_settings.name = "Non-Color"
    layers = {}
    for p in pcs:
        layers.setdefault(p.layer, []).append(p)
    npath = os.path.join(out, f"{variant}_normal.png")
    Image.fromarray((np.clip(K.normal_map(height, 5.0), 0, 1) * 255).astype(np.uint8), "RGB").save(npath)
    nrm = bpy.data.images.load(npath)
    nrm.colorspace_settings.name = "Non-Color"
    mr_img, em_img = bpy.data.images.new("ws_mr", 8, 8), bpy.data.images.new("ws_em", 8, 8)
    mats = K.make_layer_materials(sorted(layers), atlas_img, mr_img, em_img, ao_img, nrm)
    objs, tris = [], {}
    for ln in sorted(layers):
        ob, t = G.make_object(ln, layers[ln], ATLAS, K.SLOTS, [mats[ln]], body.arm)
        soft_normals(ob, layers[ln])
        objs.append(ob)
        tris[ln] = t
    total = sum(tris.values())
    print(f"[{variant}] triangles {tris} total {total}  density {density:.1f}", flush=True)
    mr, em = K.property_maps(pcs, objs)
    mrpath = os.path.join(out, f"{variant}_mr.png")
    Image.fromarray((mr * 255).astype(np.uint8), "RGB").save(mrpath)
    black = K.to_image("ws_emc", np.zeros((8, 8, 3), np.float32))
    for m in mats.values():
        for n in m.node_tree.nodes:
            if n.type == "TEX_IMAGE" and n.image is mr_img:
                n.image = bpy.data.images.load(mrpath, check_existing=True)
                n.image.colorspace_settings.name = "Non-Color"
            elif n.type == "TEX_IMAGE" and n.image is em_img:
                n.image = black
    clip = {} if opt.quick else K.check_clipping(body, objs)
    K.bake_ao(objs, ao_img, 12 if opt.quick else 32)
    ao = K.read_image(ao_img)[..., 0]
    aoa = np.where(ao < 0.999, ao, 1.0)
    shade = 0.58 + 0.42 * np.clip(K.blur(aoa, 1.2), 0, 1) ** 0.9
    for p in pcs:
        for rect, k in ((p.rect, p.slot == "linen"), (p.rect_in, True)):
            if rect is not None and k:
                x, y, w, h = [int(v) for v in rect]
                sl = (slice(max(0, y - 4), y + h + 4), slice(max(0, x - 4), x + w + 4))
                shade[sl] = 0.70 + 0.30 * np.clip(K.blur(aoa[sl], 2.0), 0, 1) ** 0.8
        if p.style in FUR or p.share:  # shared texels: the bake would write one part's shade on all (fur: painted roots)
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
    # the dye mask: the wool shirt, from v4 on the sash too (white = dye); the hide keeps its coat
    mask = np.zeros((ATLAS, ATLAS), np.float32)
    cols = {"sleeve": WOOL, "shirt": WOOL, "shirt_tail": WOOL}
    if v4():
        cols.update({n: accent()[0] for n in ("sash", "sash_knot", "sash_end", "fringe")})
    for p in pcs:
        if p.style in cols:
            x, y, w, h = [int(v) for v in p.rect]
            a = albedo[y:y + h, x:x + w]
            c = P.hexf(cols[p.style])
            chroma = a / np.maximum(a.sum(axis=2, keepdims=True), 1e-3)
            mask[y:y + h, x:x + w] = np.clip(1.6 - np.abs(chroma - c / c.sum()).sum(axis=2) / 0.06, 0, 1)
    Image.fromarray((mask * 255).astype(np.uint8), "L").save(os.path.join(out, f"{variant}_maska.png"))
    glb = os.path.join(out, f"{variant}_wilcza_skora.glb")
    bpy.ops.object.select_all(action="DESELECT")
    for ob in [o for n, o in body.parts.items() if n != "Head"] + objs + [body.arm]:
        ob.select_set(True)
    ems = []
    for m in mats.values():
        sock = m.node_tree.nodes["Principled BSDF"].inputs["Emission Color"]
        m.node_tree.links.remove(sock.links[0])
        m.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 0.0
        ems.append(sock)
    bpy.ops.export_scene.gltf(filepath=glb, export_format="GLB", use_selection=True, export_animations=False)
    ZS.cull_backfaces(mats)
    r = {"tris": tris, "total": total, "density": density, "pieces": [p.name for p in pcs], "widths": K.silhouette_widths(objs), "clip": clip}
    want = opt.only.split(",") if opt.only else (["sheet", "back", "player"] if opt.quick else
                                                 ["sheet", "close", "head", "back", "player", "front", "beside", "hair", "roblox"])
    if opt.no_render:
        return r
    if "sheet" in want:
        K.sheet_render(body, out, f"{variant}_widoki.png", TITLES.get(variant, f"Wilcza Skora {variant}"))
    else:
        K.setup_scene((340, 500), 28)
    if "close" in want:
        K.closeup_render(out, f"{variant}_zblizenie.png", -28.0, Vector((0.05, -0.2, 1.05)), 7.0)
    if "head" in want:
        head_render(body, out, f"{variant}_zblizenie_leb.png")
    if "back" in want:
        K.closeup_render(out, f"{variant}_zblizenie_tyl.png", 156.0, Vector((0.05, 0.2, 0.75)), 9.0)
    if "player" in want:
        K.player_render(body, out, f"{variant}_kamera_gracza.png", 160.0, "kamera gracza: zza plecow, 35 st., 35 studow, chod")
    if "front" in want:
        K.player_render(body, out, f"{variant}_kamera_przod.png", -30.0, "kamera gracza: z przodu, 35 st., 35 studow, chod")
    if "beside" in want and opt.other:
        beside_render(body, objs, out, f"{variant}_obok.png", opt.old.split(","), opt.other)
    if "hair" in want:
        hair_render(body, out, f"{variant}_wlosy_bron.png")
    if "roblox" in want:
        K.roblox_render(body, out, mats, f"{variant}_roblox_mapy.png")
    return r


def ortho(cam, yaw, centre, up=0.18):
    y = math.radians(yaw)
    d = Vector((math.sin(y), -math.cos(y), up)).normalized()
    cam.data.type = "ORTHO"
    cam.location = centre + d * 14
    cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()


def head_render(body, out, name):
    """The wolf's head: its profile (the wearer from the front), its face, and from behind as the player sees it."""
    tiles = []
    for lab, yaw, dist in (("leb z boku (postac od przodu)", 8.0, 3.3), ("leb od przodu (postac z boku)", 82.0, 3.3), ("leb zza plecow", 158.0, 3.9)):
        n = f"_{name}_{len(tiles)}.png"
        K.closeup_render(out, n, yaw, Vector((0.95, 0.0, 1.62)), dist)
        tiles.append(K.label(Image.open(os.path.join(out, n)).convert("RGB").resize((720, 800), Image.LANCZOS), lab))
        os.remove(os.path.join(out, n))
    sheet = Image.new("RGB", (720 * 3, 800))
    for i, im in enumerate(tiles):
        sheet.paste(im, (i * 720, 0))
    sheet.save(os.path.join(out, name))


def beside_render(body, objs, out, name, old, other):
    """The old outfit (its catalogue pictures), this one, and one outfit of the R01-R06 rounds: front and back."""
    set_pose(body, "rest")
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=other)
    new = [o for o in bpy.data.objects if o not in before]
    for o in new:
        if o.parent is None:
            o.location.x += 40.0
    bpy.context.view_layer.update()
    cam = K.setup_scene((420, 620), 24)
    cam.data.ortho_scale = 6.4
    tmp = os.path.join(out, "_t.png")
    tiles = []
    for k, y in enumerate((-20, 180)):
        im = Image.open(old[k]).convert("RGBA")
        bg = Image.new("RGBA", im.size, (150, 157, 166, 255))
        bg.alpha_composite(im)
        t = Image.new("RGB", (420, 620), (150, 157, 166))
        im = bg.convert("RGB").resize((420, int(420 * im.height / im.width)))
        t.paste(im, (0, (620 - im.height) // 2))
        tiles.append(K.label(t, "stary stroj " + ("przod" if k == 0 else "tyl")))
        for x, lab in ((0.0, "nowy"), (40.0, "R05/R06")):
            ortho(cam, y, Vector((x, 0, 0.55)))
            tiles.append(K.label(K.render_to(tmp), lab + (" przod" if k == 0 else " tyl")))
    sheet = Image.new("RGB", (420 * 6, 620))
    for i, im in enumerate(tiles):
        sheet.paste(im, (i * 420, 0))
    sheet.save(os.path.join(out, name))
    for o in new:
        bpy.data.objects.remove(o, do_unlink=True)


def block(size, loc, rot, color):
    me = bpy.data.meshes.new("box")
    a, b, c = (q / 2 for q in size)
    me.from_pydata([(x, y, z) for x in (-a, a) for y in (-b, b) for z in (-c, c)], [],
                   [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
    ob = lclib.link(bpy.data.objects.new("box", me))
    m = bpy.data.materials.new("box")
    m.use_nodes = True
    m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*(float(q) ** 2.2 for q in P.hexf(color)), 1)
    m.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.8
    me.materials.append(m)
    bv = ob.modifiers.new("b", "BEVEL")
    bv.width, bv.segments = min(size) * 0.25, 2
    ob.matrix_world = Matrix.Translation(loc) @ rot.to_4x4()
    return ob


BACK_Y = {"luk": 1.10, "kusza": 1.22}  # how far behind the middle a weapon worn on the back clears the hide


def hair_render(body, out, name):
    """Room for long hair, a bow and a crossbow on the back, a bow in the hand (plain blocks, sizes of WeaponLooks)."""
    set_pose(body, "rest")
    one = Matrix.Identity(3)
    R = Matrix.Rotation
    hair = [block((1.34, 0.42, 1.50), Vector((0, 0.60, 2.20)), one, "#5A3A22"), block((1.34, 1.30, 0.42), Vector((0, 0.06, 3.02)), one, "#5A3A22"),
            block((0.18, 0.72, 0.95), Vector((0.62, 0.22, 2.62)), one, "#5A3A22"), block((0.18, 0.72, 0.95), Vector((-0.62, 0.22, 2.62)), one, "#5A3A22")]
    bow = (((0.16, 1.7, 0.22), (0, 1.15, 0.12), 12, "#7A5A38"), ((0.16, 1.7, 0.22), (0, -1.15, 0.12), -12, "#7A5A38"),
           ((0.22, 0.7, 0.26), (0, 0, 0), 0, "#4A3222"), ((0.04, 3.9, 0.04), (0, 0, 0.4), 0, "#D8CBA6"))
    xbow = (((0.3, 0.3, 2.2), (0, 0, -0.6), 0, "#4A3222"), ((2.2, 0.18, 0.22), (0, 0, -1.55), 0, "#7A5A38"), ((2.0, 0.04, 0.04), (0, 0, -1.25), 0, "#D8CBA6"))
    sets = {"luk": [], "kusza": [], "dlon": []}
    m = R(math.radians(38), 3, "Y")
    for size, pos, deg, col in bow:
        b = R(math.radians(deg), 3, "Y")
        sets["luk"].append(block((size[2], size[0], size[1]), Vector((0.02, BACK_Y["luk"], 1.10)) + m @ Vector((pos[2], pos[0], pos[1])), m @ b, col))
        h = R(math.radians(90), 3, "Z")
        sets["dlon"].append(block((size[2], size[0], size[1]), Vector((0.96, -0.22, -0.05)) + h @ Vector((pos[2], pos[0], pos[1])), h @ b, col))
    m = R(math.radians(24), 3, "Y")
    for size, pos, _, col in xbow:
        sets["kusza"].append(block(size, Vector((0.05, BACK_Y["kusza"], 1.10)) + m @ Vector((pos[0], pos[1], -pos[2] - 0.6)), m, col))
    cam = K.setup_scene((340, 500), 24)
    cam.data.ortho_scale = 6.9
    tmp, tiles = os.path.join(out, "_t.png"), []
    for lab, yaw, on, hr in (("dlugie wlosy, tyl", 180, "", 1), ("dlugie wlosy, lewy bok", 90, "", 1), ("dlugie wlosy, przod", 0, "", 1), ("wlosy i luk, tyl", 180, "luk", 1),
                             ("luk, bok", 90, "luk", 0), ("kusza, tyl", 180, "kusza", 0), ("luk w dloni, 3/4", -35, "dlon", 0)):
        for o in hair:
            o.hide_render = not hr
        for k, obs in sets.items():
            for o in obs:
                o.hide_render = k != on
        ortho(cam, yaw, Vector((0, 0.1, 0.65)))
        tiles.append(K.label(K.render_to(tmp), lab))
    sheet = Image.new("RGB", (340 * len(tiles), 500))
    for i, im in enumerate(tiles):
        sheet.paste(im, (i * 340, 0))
    sheet.save(os.path.join(out, name))
    for o in hair + [q for s in sets.values() for q in s]:
        bpy.data.objects.remove(o, do_unlink=True)


def measurements(v, r):
    clip = r["clip"]
    return {"rzecz": "postac.wilcza_skora", "wersja": v, "cialo": "postac.cialo_b v3", "trojkaty_warstwy": r["tris"], "trojkaty_razem": r["total"],
            "limity": {"stroj": 12000, "warstwa": 4000}, "w_limicie": r["total"] <= 12000 and max(r["tris"].values()) <= 4000,
            "materialy": ["futro wilka", "garbowana skora", "welna w jodelke", "tkana szarfa", "kosc", "drewno", "drut"],
            "akcesoria": ["skora wilka: leb, 4 lapy z pazurami, ogon", "kolczan z 7 strzalami pod skora", "naszyjnik z 6 klow i koscianym krazkiem",
                          "noz z kosci w pochwie", "sidla: 2 petle z drutu i kolek", "sakwa", "szarfa z dwoma koncami i fredzlami", "pas na kosciany kolek",
                          "karwasze z futrzanymi mankietami", "futrzane cholewy z rzemieniem"],
            "kosci": {"ogon": ["Tail (rodzic LowerTorso)", "TailEnd"], "zawias": [round(c, 3) for c in TAIL["root"]], "wychylenie_stopnie": TAIL_SW},
            "tekstury": {"atlas": 1024, "normal": 1024, "mr": 512, "maska": f"{v}_maska.png"}, "szerokosci_studs": r["widths"],
            "gestosc_tekseli_px_na_stud": round(r["density"], 1), "bron_na_plecach_y": BACK_Y, "odstep_od_glowy_studs": GAPS,
            "przebicia": dict({pose: sum(n for k, n in clip.items() if k[0] == pose) for pose in ("rest", "walk", "run")},
                              elementy={f"{k[0]}:{k[1]}>{k[2]}": n for k, n in clip.items()},
                              metoda="wierzcholki stroju w ciele glebiej niz 0.012 (rest, walk, run)")}


def main():
    import argparse

    ap = argparse.ArgumentParser()
    ap.add_argument("--templates", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--variant", default=LAST)
    ap.add_argument("--no-render", action="store_true")
    ap.add_argument("--quick", action="store_true")
    ap.add_argument("--only", default="")
    ap.add_argument("--old", default="", help="front,back pictures of the old outfit")
    ap.add_argument("--other", default="", help="GLB of an accepted outfit for the comparison")
    args = ap.parse_args()
    r = build_variant(args.variant, args.templates.rstrip("/") + "/", args.out, args)
    print({k: r[k] for k in r if k != "pieces"})
    with open(os.path.join(args.out, f"{args.variant}_pomiary.json"), "w", encoding="utf-8") as fh:
        json.dump(measurements(args.variant, r), fh, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
