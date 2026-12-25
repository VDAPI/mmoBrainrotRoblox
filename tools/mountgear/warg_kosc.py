"""Koscieny Warg (postac.warg_kosc, mountskin_warg_bone): the beast of a bone shaman. Signature: vertebrae of a giant beast lie along
the back behind the saddle and its ribs grow out of them on both sides of the rump, tied with sinew and leather: they stand
past the rider and any cape from the player's camera. The skull of a horned animal over the warg's brow, bone lamellae on the
shoulders, strings of teeth, carved tokens, dark waxed leather.

  MG_LIBS=<scipy folder> LUNE=<lune> python -I warg_kosc.py --variant v2 --out DIR [--only sheet,close,...] [--fast]

v2, v1a = a closed cage (ribs bulge out and hook down round the thighs); v1b = an open one (they sweep out low and rise beside
the rider). Saddle, girth, stirrups and the leather over the old red harness come from warg_baza.py."""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lux as L  # noqa: E402,I001
import numpy as np  # noqa: E402
from lux import V, unit, smooth  # noqa: E402
import warg_baza as B  # noqa: E402
from warg_baza import CX, K, P, lay_grain, lay_panel, lay_seat_rim, leather, tall_collar  # noqa: E402
from kon_baza import lay_light_rim, lay_pads, lay_quilt, lay_tooled  # noqa: E402

BONE, BONE_D, BONE_E, MARROW = "#D9CAA2", "#7A5C36", "#F1E8CF", "#3A2616"  # (#E8DCC0 of Data/Cosmetics, yellowed with age)
HIDE, HIDE_D, HIDE_L = "#4A3628", "#2A1D15", "#7A5A40"
SINEW = "#94714A"

for _s, _p in (("bone", (0.74, 0.0, 0.0, 0.0)), ("wax", (0.72, 0.0, 0.0, 0.0)), ("sinew", (0.62, 0.0, 0.0, 0.0)), ("horn", (0.46, 0.0, 0.0, 0.0))):
    if _s not in K.SLOTS:
        K.SLOTS.append(_s)
    K.SLOT_PROPS[_s] = _p


def disc_uv(p, j, i, size, rect, plain=L.G.grid_uv):
    """`G.grid_uv`, and for a piece with `disc` (x, y of every point, -1..1) the place on a square picture seen from above."""
    if not hasattr(p, "disc"):
        return plain(p, j, i, size, rect)
    x, y = p.disc[j][i % len(p.disc[j])]
    return L.G._uv(rect, 0.5 + x / 2, 0.5 + y / 2, size)


L.G.grid_uv = disc_uv


# ---------------------------------------------------------------------------------------------------------- painters
def fibres(cv, seed, across=0.022, along=0.45):
    """Noise drawn out along the piece (V): the grain of bone, never regular lines."""
    r = np.random.default_rng(seed)
    k = max(1, int(cv.ppu * along / 6))
    n = P.value_noise(max(8, cv.h // k + 2), cv.w, max(2, cv.ppu * across), r)
    y = np.linspace(0, n.shape[0] - 1.001, cv.h)
    i = y.astype(int)
    t = (y - i)[:, None]
    return n[i] * (1 - t) + n[i + 1] * t


def lay_bone(seed=1, root=0.30, tip=0.0, pores=(0.16, 0.0), cracks=4, stain=0.42, dark=0.85):
    """Old bone. root / tip: how far (of the length, V 0 = the root) it goes brown at each end; pores = how far the spongy
    ends reach; cracks run along it, wander and fork, a pale lip on one side."""
    def f(cv):
        r = np.random.default_rng(seed + 40)
        n = P.value_noise(cv.h, cv.w, max(6, cv.ppu * 0.20), r)
        q = P.value_noise(cv.h, cv.w, max(2, cv.ppu * 0.035), r)
        fb = fibres(cv, seed)
        c = np.broadcast_to(P.hexf(BONE), cv.img.shape) * (1 + 0.07 * fb + 0.05 * q)[..., None]
        cv.img = c.astype(np.float32)
        cv.img = L.mix(cv.img, "#B08C54", stain * smooth(0.0, 0.8, n + 0.35 * fb))  # yellowed in clouds
        cv.img = L.mix(cv.img, BONE_E, 0.45 * smooth(0.05, -0.7, n))
        v = cv.V + 0.06 * n + 0.03 * fb
        for d, w in ((v, root), (1 - v, tip)):
            if w:
                cv.img = L.mix(cv.img, BONE_D, dark * smooth(w, w * 0.12, d))
                cv.img = L.mix(cv.img, MARROW, 0.55 * dark * smooth(w * 0.35, 0.0, d))
        cv.hgt = 0.10 * fb + 0.05 * q
        for d, w in ((cv.V, pores[0]), (1 - cv.V, pores[1])):  # pits, thick at the end, thinning out
            if not w:
                continue
            for _ in range(int(min(700, cv.W * cv.H * w * 700))):
                u, t = r.uniform(0, 1), r.uniform(0, 1) ** 1.7 * w
                t = t if d is cv.V else 1 - t
                a, b = r.uniform(0.005, 0.012), r.uniform(0.007, 0.018)
                x, y = int(u * cv.w), int(cv.h * (1 - t))
                rx, ry = int(cv.ppu * a * 2) + 2, int(cv.ppu * b * 2) + 2
                sl = np.s_[max(0, y - ry):y + ry, max(0, x - rx):x + rx]
                g = np.exp(-(((cv.U[sl] - u) * cv.W / a) ** 2 + ((cv.V[sl] - t) * cv.H / b) ** 2))
                cv.img[sl] = L.mix(cv.img[sl], MARROW, g * 0.5)
                cv.hgt[sl] -= 0.9 * g
        for i in range(cracks):
            u0, v0, ln = r.uniform(0.08, 0.92), r.uniform(0.05, 0.75), r.uniform(0.16, 0.42)
            for fork in (0, 1) if r.uniform() < 0.6 else (0,):
                t = (cv.V - v0) / ln
                way = u0 * cv.W + 0.006 * np.sin(cv.sv * 5 + i * 7) + 0.004 * np.sin(cv.sv * 37 + i) + 0.10 * (cv.V - v0) * (r.uniform(-1, 1) if not fork else 0) + fork * np.clip(t - 0.4, 0, 1) * 0.07
                d = cv.U * cv.W - way
                on = smooth(0.0, 0.08, t) * smooth(1.0, 0.7, t) * (1 if not fork else (t > 0.4))
                w = 0.0055 * (1 - 0.6 * np.clip(t, 0, 1))
                k = np.exp(-(d / w) ** 2) * on
                cv.img = L.mix(cv.img, MARROW, k * 0.62)
                cv.img = L.mix(cv.img, BONE_E, np.exp(-((d - 0.016) / 0.008) ** 2) * on * 0.5)
                cv.hgt = cv.hgt - 1.2 * k
    return f


def bone(seed, layers=(), dens=1.0, **kw):
    return dict(kind="cloth", col=BONE, weave=0.0, mottle=0.0, fold_amount=0.0, edge_light=0.0, density=dens, layers=[lay_bone(seed, **kw)] + list(layers))


def lay_marrow(seed=3):
    """The broken end of a rib: a dense pale rim, inside it spongy bone round a dark hollow."""
    def f(cv):
        r = np.random.default_rng(seed)
        d = np.hypot(cv.U - 0.5, cv.V - 0.5) * 2
        q = P.value_noise(cv.h, cv.w, max(2, cv.ppu * 0.028), r)
        cv.img = L.mix(np.broadcast_to(P.hexf(BONE), cv.img.shape).astype(np.float32), "#8A6236", smooth(0.80, 0.62, d) * 0.8)
        cv.img = L.mix(cv.img, MARROW, smooth(0.78, 0.66, d) * smooth(0.05, 0.35, q) * 0.95)
        cv.img = L.mix(cv.img, "#1E130A", smooth(0.42, 0.22, d + 0.15 * q) * 0.9)
        cv.hgt = 0.8 * smooth(0.62, 0.80, d) - 0.8 * smooth(0.05, 0.35, q) * smooth(0.78, 0.66, d)
    return f


def lay_edge_worn(w=0.016, k=0.7):
    def f(cv):
        n = P.value_noise(cv.h, cv.w, max(3, cv.ppu * 0.05), np.random.default_rng(3))
        d = np.minimum(np.minimum(cv.sv, cv.H - cv.sv), cv.edge if not cv.closed else 9.0)
        cv.img = L.mix(cv.img, BONE_E, smooth(w, w * 0.3, d) * np.clip(0.6 + 0.5 * n, 0.1, 1) * k)
    return f


def lay_coils(n=5, col=None):
    """A thong wound round and round: V along it."""
    def f(cv):
        y = cv.V * n + cv.U
        b = np.abs(np.sin(y * math.pi)) ** 0.6
        q = P.value_noise(cv.h, cv.w, max(2, cv.ppu * 0.03), np.random.default_rng(5))
        cv.mul(0.74 + 0.28 * b + 0.12 * q)
        cv.hgt = cv.hgt + 1.5 * b
    return f


def lay_carved(lines, w=0.014):
    """Lines cut into bone and rubbed with soot: [polyline in studs from the middle]."""
    def f(cv):
        x, y = cv.su, cv.sv - cv.H / 2
        d = np.full(cv.img.shape[:2], 9.0)
        for pl in lines:
            for (ax, ay), (bx, by) in zip(pl, pl[1:]):
                l2 = (bx - ax) ** 2 + (by - ay) ** 2 + 1e-9
                t = np.clip(((x - ax) * (bx - ax) + (y - ay) * (by - ay)) / l2, 0, 1)
                d = np.minimum(d, np.hypot(x - ax - t * (bx - ax), y - ay - t * (by - ay)))
        k = smooth(w, w * 0.55, d)
        cv.img = L.mix(cv.img, "#24170D", k * 0.92)
        cv.img = L.mix(cv.img, BONE_E, np.exp(-((d - w * 1.5) / (w * 0.4)) ** 2) * 0.45)
        cv.hgt = cv.hgt - 1.4 * k
    return f


def spiral(r, turns=2.2, n=40, at=(0, 0), start=0.0, inner=0.12):
    t = np.linspace(0, 1, n)
    a = start + t * turns * 2 * math.pi
    return [(at[0] + math.cos(k) * r * (inner + (1 - inner) * q), at[1] + math.sin(k) * r * (inner + (1 - inner) * q)) for k, q in zip(a, t)]


def beast_skull(d, at):
    """Tooled into the flap: the skull of a horned beast from the front, one bold picture."""
    half = [(0.50, 0.02), (0.60, 0.05), (0.62, 0.24), (0.68, 0.42), (0.74, 0.56), (0.66, 0.70), (0.72, 0.76), (0.86, 0.80), (0.97, 0.98), (0.99, 0.78), (0.88, 0.62), (0.76, 0.60)]
    del half[-1]
    horn = [(0.62, 0.74), (0.74, 0.86), (0.90, 1.0), (1.0, 0.96), (0.90, 0.86), (0.80, 0.70), (0.70, 0.62)]
    head = [(0.50, 0.0), (0.60, 0.04), (0.62, 0.24), (0.70, 0.42), (0.73, 0.58), (0.66, 0.74), (0.50, 0.80)]
    for pl in (horn, head):
        for s in (1, -1):
            d.polygon([at(0.5 + s * (x - 0.5), y) for x, y in pl], fill=255)


def beast_cut(d, at):
    for s in (1, -1):
        d.polygon([at(0.5 + s * x, y) for x, y in ((0.05, 0.50), (0.17, 0.58), (0.17, 0.48), (0.09, 0.43))], fill=255)
        d.polygon([at(0.5 + s * x, y) for x, y in ((0.015, 0.14), (0.06, 0.10), (0.05, 0.24))], fill=255)
    d.line([at(0.5, 0.40), at(0.5, 0.76)], fill=255, width=int(0.014 * at.s))


def styles():
    st = B.base_styles()
    for k in range(4):
        st["rib%d" % k] = bone(10 + k, root=0.26, tip=0.10, pores=(0.10, 0.07), cracks=3, dens=1.1)
    st["vert"] = bone(20, [lay_edge_worn(0.02)], root=0.35, tip=0.0, pores=(0.30, 0.10), cracks=2)
    st["marrow"] = bone(21, [lay_marrow()], cracks=0, pores=(0, 0))
    for k in range(4):
        st["lame%d" % k] = bone(30 + k, [lay_lace()], root=0.18, tip=0.12, pores=(0.0, 0.06), cracks=1 + k % 2, stain=0.36, dark=0.6)
    st["skull"] = bone(40, [lay_skull()], root=0.10, tip=0.22, pores=(0.10, 0.05), cracks=6)
    st["socket"] = bone(41, root=0.0, tip=0.0, cracks=0, pores=(0, 0), stain=0.6)
    st["horn"] = dict(kind="cloth", col="#6A5238", weave=0.0, mottle=0.08, fold_amount=0.0, edge_light=0.0, layers=[
        L.lay_grad([(0, "#4A3420"), (0.35, "#8A6C48"), (0.75, "#C4AE84"), (1, "#3A2A1C")]), L.lay_ridges(14, 4, 0.40, 5)])
    st["tooth"] = bone(42, [L.lay_grad([(0, "#7C5A34"), (0.25, "#CDB98A"), (0.8, "#EDE3C8"), (1, "#EDE3C8")])], root=0.2, cracks=1, pores=(0, 0))
    st["claw"] = bone(45, root=0.0, cracks=1, pores=(0, 0), stain=0.8)
    st["token"] = bone(43, [lay_carved([[(0, -0.065), (0, 0.065)], [(-0.045, 0.02), (0, 0.055), (0.045, 0.02)], [(-0.045, -0.025), (0, 0.01), (0.045, -0.025)]], 0.010), lay_edge_worn(0.02)], root=0.0, cracks=1, pores=(0, 0))
    st["disc"] = bone(44, [lay_carved([spiral(0.15, 2.4)] + [[(math.cos(a) * 0.19, math.sin(a) * 0.19), (math.cos(a) * 0.235, math.sin(a) * 0.235)] for a in np.linspace(0, 2 * math.pi, 13)[:-1]]), lay_edge_worn(0.03)],
                      root=0.0, cracks=4, pores=(0, 0), stain=0.6)
    none = dict(kind="cloth", weave=0.0, fold_amount=0.0, edge_light=0.0, mottle=0.10)
    st["wrap"] = dict(none, col=SINEW, layers=[lay_coils(6)])
    st["wrapd"] = dict(none, col="#5A4030", layers=[lay_coils(5)])
    st["cord"] = dict(none, col=SINEW, layers=[lay_coils(14)])
    st["thong"] = leather("#3A2A1F", 50, layers=[lay_light_rim(0.03, "#7E6044"), L.lay_stitches((0.05,), ends=False, col="#C2A878", seed=5)], stitch=False, rub=0.3)
    st["zad"] = leather("#46332A", 51, layers=[lay_grain(0.042, 1), lay_light_rim(0.045, "#8A6A4A"), L.lay_stitches((0.11,), col="#B89A6A", seed=6)], stitch=False, rub=0.30, rub_col="#8A6A4A")
    st["collar"] = leather("#38281E", 52, layers=[lay_grain(0.042, 2, tall=tall_collar), L.lay_stitches((0.075,), col="#B89A6A", seed=7)], stitch=False, rub=0.35, rub_col="#7E6044")
    st["apron"] = leather("#38281E", 53, layers=[lay_grain(seed=3), L.lay_stitches((0.085,), col="#B89A6A", seed=8)], stitch=False, rub=0.35, rub_col="#7E6044")
    for sd in (-1, 1):
        st["flap%d" % sd] = leather("#543C2B", 3, layers=[lay_grain(seed=4), L.lay_stitches((0.15,), seed=4, col="#B89A6A"), lay_panel(-sd),
                                    lay_tooled(-sd, beast_skull, beast_cut, box=(-0.250, 0.180, 0.26, 0.90), ground="#1E140D", raised="#A88660"), lay_light_rim(col="#8E6C4A")], stitch=False, rub=0.25)
    st["seat"] = leather("#3E2C20", 1, layers=[lay_pads()], rub=0.40, rub_col="#8A6A4A")
    st["padded"] = leather("#3E2C20", 2, layers=[lay_quilt()], rub_col="#8A6A4A")
    st["cantle"] = bone(60, [lay_carved([spiral(0.13, 2.2, at=(0, 0.02)), [(-0.40, -0.09), (-0.24, 0.02), (-0.16, 0.0)], [(0.40, -0.09), (0.24, 0.02), (0.16, 0.0)]]), lay_edge_worn(0.03)],
                        root=0.30, tip=0.0, pores=(0.2, 0.1), cracks=6)
    st["pommel"] = bone(61, root=0.35, tip=0.0, pores=(0.2, 0.30), cracks=2)
    st["stirrup"] = dict(kind="cloth", col="#4C3A2A", weave=0.0, mottle=0.10, fold_amount=0.0, edge_light=0.0, layers=[lay_horn_bow()])
    st["seatrim"] = leather("#33241A", 6, layers=[lay_seat_rim()], stitch=False, rub=0.0)
    st["tread"] = leather("#5A4030", 63, layers=[lay_coils(9)], stitch=False, rub=0.0)
    for k in range(2):
        st["stump%d" % k] = bone(70 + k, [lay_lace()], root=0.42, tip=0.12, pores=(0.34, 0.0), cracks=3, stain=0.5, dark=1.0)
    return st


def lay_horn_bow():
    """The stirrup bent from one dark horn: long grain, growth rings, the outer side of the bow polished by the boot."""
    def f(cv):
        fb = fibres(cv, 62, 0.012, 0.6)
        n = P.value_noise(cv.h, cv.w, max(4, cv.ppu * 0.10), np.random.default_rng(62))
        cv.mul(0.92 + 0.16 * fb)
        up = np.exp(-(np.sin((cv.U - 0.75) * math.pi) / 0.42) ** 2) + 0.55 * np.exp(-(np.sin((cv.U - 0.25) * math.pi) / 0.35) ** 2)
        cv.img = L.mix(cv.img, "#A2835A", up * np.clip(0.62 + 0.35 * n + 0.2 * fb, 0.1, 0.9))
        ring = np.exp(-((np.modf(cv.V * 17 + 0.35 * n + 5)[0] - 0.5) / 0.10) ** 2)
        cv.mul(1 - 0.30 * ring)
        cv.img = L.mix(cv.img, "#1E140C", smooth(0.10, 0.02, np.minimum(cv.V, 1 - cv.V)) * 0.7)
        cv.hgt = cv.hgt + 0.2 * fb - 0.6 * ring
    return f


def lay_lace():
    """The two holes at the top of a lamella with a sinew cross through them."""
    def f(cv):
        x, y = cv.su + 0.10 * cv.W, cv.H - cv.sv - 0.12
        for s in (1, -1):
            d = np.abs(x * 0.7 + s * y * 0.7)
            k = smooth(0.016, 0.010, d) * (np.hypot(x, y) < 0.055)
            cv.img = L.mix(cv.img, "#2A1A0E", np.exp(-((d - 0.018) / 0.008) ** 2) * (np.hypot(x, y) < 0.06) * 0.6)
            cv.img = L.mix(cv.img, SINEW, k)
            cv.hgt = cv.hgt + 1.0 * k
    return f


def lay_skull():
    """The seams and hollows of an animal's skull. V 0 = the nose .. 1 = the nape, U across."""
    def f(cv):
        a = (cv.U - 0.5) * 2
        q = P.value_noise(cv.h, cv.w, max(3, cv.ppu * 0.04), np.random.default_rng(9))
        z = 0.018 * np.sign(np.sin(cv.sv * 75)) * (0.6 + q)  # the zigzag seam down the middle
        k = np.exp(-((a * cv.W / 2 - z * smooth(0.40, 0.55, cv.V)) / 0.008) ** 2) * smooth(0.05, 0.12, cv.V)
        w = np.exp(-((cv.sv - 0.62 * cv.H - 0.02 * np.sign(np.sin(cv.su * 70))) / 0.008) ** 2)
        for x in (k, w):
            cv.img = L.mix(cv.img, "#4A331D", x * 0.75)
            cv.hgt = cv.hgt - 0.8 * x
        # the hollow in front of the eyes and the temples lie in shade
        for v0, a0, rv, ra, m in ((0.30, 0.55, 0.10, 0.22, 0.55), (0.72, 0.80, 0.13, 0.22, 0.60)):
            g = np.exp(-((cv.V - v0) / rv) ** 2 - ((np.abs(a) - a0) / ra) ** 2)
            cv.img = L.mix(cv.img, "#6E4E2C", g * m)
        n = np.exp(-(cv.V / 0.10) ** 2 - ((np.abs(a) - 0.26) / 0.20) ** 2)  # the nose opening
        cv.img = L.mix(cv.img, "#1A100A", smooth(0.35, 0.6, n) * 0.95)
        cv.hgt = cv.hgt - 1.2 * smooth(0.35, 0.6, n)
        s = np.hypot((cv.V - 0.475) / 0.095, (np.abs(a) - 0.70) / 0.23)  # the eye sockets
        cv.img = L.mix(cv.img, "#140C07", smooth(1.0, 0.80, s) * 0.97)
        cv.img = L.mix(cv.img, BONE_E, np.exp(-((s - 1.16) / 0.10) ** 2) * 0.6)
        cv.hgt = cv.hgt - 1.5 * smooth(1.0, 0.8, s)
    return f


# ---------------------------------------------------------------------------------------------------------- the set
def spline(pts, n):
    """n points at even steps along a Catmull-Rom curve through `pts`."""
    p = np.asarray(pts, float)
    p = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    out = []
    for i in range(1, len(p) - 2):
        for t in np.linspace(0, 1, 16, endpoint=False):
            out.append(0.5 * ((2 * p[i]) + (-p[i - 1] + p[i + 1]) * t + (2 * p[i - 1] - 5 * p[i] + 4 * p[i + 1] - p[i + 2]) * t ** 2 + (-p[i - 1] + 3 * p[i] - 3 * p[i + 1] + p[i + 2]) * t ** 3))
    out = np.array(out + [p[-2]])
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(out, axis=0), axis=1))])
    return np.stack([np.interp(np.linspace(0, s[-1], n), s, out[:, k]) for k in range(3)], -1)


class BoneWarg(B.WargSet):
    def __init__(self, variant):
        super().__init__()
        self.variant = variant

    # ------------------------------------------------------------------------------------------------ small parts
    def bar(self, name, path, wide, thick, slot, style, bind, part, broad, sides=8, share=None, dens=1.0, caps=True, flat=0.0):
        """A solid bar of oval section along a path: `broad` = the direction of its width, wide / thick = half sizes per point."""
        path = np.asarray(path, float)
        n = len(path)
        wide, thick = np.broadcast_to(wide, n), np.broadcast_to(thick, n)
        d = unit(np.gradient(path, axis=0))
        rows = []
        for i in range(n):
            x = unit(np.asarray(broad) - d[i] * (np.asarray(broad) @ d[i]))
            y = np.cross(d[i], x)
            t = np.linspace(0, 2 * math.pi, sides + 1)[:-1]
            rows.append([path[i] + x * math.cos(k) * wide[i] + y * math.sin(k) * thick[i] for k in t])
        p = self.st.grid(name, np.array(rows), slot, style, bind, part, closed=True, uv="norm", share=share, dens=dens,
                         caps=(path[0] - d[0] * thick[0] * 0.4, path[-1] + d[-1] * thick[-1] * 0.6) if caps is True else caps or (None, None))
        p.tube_path = [L.vec(q) for q in path]
        return p

    def tooth(self, name, p, dn, out, ln, bind, part, r=0.030):
        """A tooth on a string: three faces, a little hooked."""
        dn, out = unit(dn), unit(out)
        s = np.cross(dn, out)
        path = [p, p + dn * ln * 0.45 + out * 0.012]
        t = np.linspace(0, 2 * math.pi, 5)[:-1]
        rows = [[q + s * math.cos(a) * r * k + out * math.sin(a) * r * 0.8 * k for a in t] for q, k in zip(path, (0.85, 1.0))]
        tip = p + dn * ln + out * 0.03
        self.st.grid(name, np.array(rows), "bone", "tooth", bind, part, closed=True, uv="norm", share="tooth", inside=p + dn * ln * 0.4, caps=(None, tip), dens=1.8)

    def string(self, name, path, n, bind, part, out, ln=(0.13, 0.20), seed=1, token=()):
        """A sinew cord with teeth (and carved tokens at the places `token`) hanging from it. out(p) = away from the body."""
        r = np.random.default_rng(seed)
        path = np.asarray(path, float)
        self.st.tube(name + "_c", path, 0.020, "sinew", "cord", bind, part, sides=4, share="cord", dens=0.9)
        s = np.linspace(0, len(path) - 1, n + 2)[1:-1]
        for i, k in enumerate(s):
            p = np.array([np.interp(k, np.arange(len(path)), path[:, j]) for j in range(3)])
            o = unit(out(p))
            if i in token:
                self.token(f"token{name}{i}", p + V(0, -0.115, 0) + o * 0.022, o, 0.105, bind, part)
            else:
                self.tooth(f"tooth{name}{i}", p, V(0, -1, 0) + V(r.uniform(-.12, .12), 0, r.uniform(-.12, .12)), o, r.uniform(*ln), bind, part, 0.026 + 0.010 * r.uniform())

    def token(self, name, p, n, r, bind, part):
        """A carved round of bone: a domed face and a cut edge."""
        n = unit(n)
        u = unit(V(0, 1, 0) - n * n[1])
        x = np.cross(u, n)
        t = np.linspace(0, 2 * math.pi, 9)[:-1]
        S = ((1.0, -0.014), (1.0, 0.004), (0.86, 0.020))
        rows = np.array([[p + (x * math.sin(a) + u * math.cos(a)) * r * k + n * o for a in t] for k, o in S])
        q = self.st.grid(name, rows, "bone", "token", bind, part, closed=True, uv="norm", inside=p, share="token", dens=1.6, caps=(p - n * 0.014, p + n * 0.026))
        q.disc = [[(math.sin(a) * k, math.cos(a) * k) for a in t] for k in (1.0, 0.95, 0.80)]
        q.W = q.H = 2 * r

    # ------------------------------------------------------------------------------------------------ the cage
    #  v of the vertebra, how far out, thickness, style
    RIBS = ((0.06, 0.96, 1.22, 0), (0.25, 1.00, 1.06, 1), (0.43, 0.96, 0.98, 2), (0.61, 0.85, 0.88, 3), (0.80, 0.70, 0.76, 0))
    # at their widest they stand further apart than at the spine (their place along the body: air between them). The crown of each arc
    # (height at |x| 1.1) stays under the lowest of three long capes there
    # below its widest place each rib hooks back in under the haunch by TUCK: straight tips made a fan or a wing of them, not a cage
    TUCK = 0.20
    OUT_Z, CROWN = (1.06, 1.38, 1.70, 2.02, 2.34), (3.24, 3.00, 2.70, 2.72, 2.50)

    def rib_path(self, sd, v, k):
        on = lambda t, off, dv=0.0: self.cr(v + dv, t * sd, off)[0]  # noqa: E731
        root = on(0.07, 0.12)
        z = root[2]
        if self.variant.startswith("v1b") is False:
            i = min(range(5), key=lambda q: abs(self.RIBS[q][0] - v))
            z2, top, R = self.OUT_Z[i], self.CROWN[i], 0.80 + 1.16 * k
            mid = 2.10 - 0.10 * (1 - k)  # where it is widest; from there it hooks in to the thigh
            pts = [root, on(0.30, 0.13)] + [V(sd * (1.0 + (R - 1.0) * math.cos(a) - self.TUCK * min(0.0, math.sin(a) / 0.88) ** 2), mid + (top - mid if a > 0 else 0.62 + 0.28 * k) * math.sin(a), z + (z2 - z) * (0.3 + 0.7 * math.cos(a) ** 0.5 if a > 0 else 1.0))
                                            for a in np.radians((86, 60, 34, 8, -18, -42, -62))]
        else:
            pts = [root, on(0.30, 0.16), V(sd * 1.00, 2.92, z + 0.05), V(sd * (0.55 + 1.05 * k), 2.66, z + 0.12), V(sd * (0.70 + 1.38 * k), 2.98 - 0.2 * (1 - k), z + 0.22),
                   V(sd * (0.62 + 1.62 * k), 2.45 + 1.25 * k, z + 0.36), V(sd * (0.60 + 1.46 * k), 1.95 + 2.45 * k, z + 0.56)]
        pts = np.array(pts)
        pts[:, 0] += CX
        return pts

    def cage(self):
        from scipy.ndimage import gaussian_filter1d
        st, b = self.st, self.b_cage
        paths = {}
        for i, (v, k, w, sty) in enumerate(self.RIBS):
            c, n = self.cr(v, 0.0, 0.07)
            # the vertebra: a waisted body across the back, a spine that lies back, low (capes rest on it)
            for part, path, wd, th, broad in (("vert", [c + V(-0.15, -0.05, 0), c + V(-0.10, 0.0, 0), c, c + V(0.10, 0.0, 0), c + V(0.15, -0.05, 0)], np.array([0.085, 0.075, 0.085, 0.075, 0.085]) * w, np.array([0.06, 0.05, 0.075, 0.05, 0.06]) * w, V(0, 0, 1)),
                                              ("vertspine", [c + n * 0.02, c + n * 0.06 + V(0, 0, 0.06), c + n * 0.075 + V(0, 0, 0.14)], np.array([0.085, 0.060, 0.030]) * w, np.array([0.035, 0.03, 0.02]) * w, V(0, 0, 1))):
                if part == "vertspine" and i in (0, len(self.RIBS) - 1):
                    continue  # (the saddle and the tail are there)
                self.bar(f"{part}{i}", path, wd, th, "bone", "vert", b, "Kregi", broad, sides=6, share=part)
            for sd in (-1, 1):
                broken = sd == -1 and i == 1
                n_ = 14
                path = spline(self.rib_path(sd, v, k), 40)
                ends = path[[0, -1]].copy()
                path = gaussian_filter1d(path, 2.6, axis=0, mode="nearest")  # (no kinks: a rib is one curve)
                path[[0, -1]] = ends
                if broken:
                    path = path[:31]
                paths[sd, i] = path
                path = path[np.linspace(0, len(path) - 1, n_).round().astype(int)]
                t = np.linspace(0, 1, n_)
                wide = 0.092 * w * np.interp(t, (0, 0.08, 0.2, 0.6, 0.93, 1.0), (1.05, 0.75, 0.80, 1.0, 0.72 if not broken else 0.95, 0.42 if not broken else 0.92))
                thick = 0.072 * w * np.interp(t, (0, 0.08, 0.6, 0.93, 1.0), (1.35, 1.0, 1.0, 0.75, 0.5 if not broken else 0.9))
                self.bar(f"rib{sd}{i}", path, wide, thick, "bone", "rib%d" % sty, b, "Zebra", V(0, -0.25, 1), sides=7,
                         share="rib%d" % sty if not broken else None, dens=1.0, caps=True if not broken else (path[0], path[-1]))
                if broken:
                    d = unit(path[-1] - path[-2])
                    self.disc("marrow", path[-1] - d * 0.01, d, 0.085, "marrow", b, "Zebra", up=V(0, 0, 1), dome=0.0, th=0.02)
                    st.pieces[-1].slot = "bone"
                # bound to the back: sinew wound over root and hide
                q = paths[sd, i]
                self.bar(f"wrap{sd}{i}", q[[4, 6, 8]], 0.092 * w * 0.80 + 0.030, 0.072 * w + 0.034, "sinew", "wrap", b, "Wiazania", V(0, -0.25, 1), sides=6, share="wrap", caps=False)
        for sd in (-1, 1):  # two cords run through all ribs, wound round each; they sag between them
            for j, f in enumerate((17, 29) if self.variant.startswith("v1b") is False else (20, 28)):
                pts = []
                for i in range(len(self.RIBS)):
                    q = paths[sd, i][min(f, len(paths[sd, i]) - 1)]
                    pts += [q, q + V(0, -0.05, 0)] if False else [q]
                full = []
                for a, c in zip(pts, pts[1:]):
                    full += [a, (a + c) / 2 + V(0, -0.05, 0)]
                full.append(pts[-1])
                self.st.tube(f"cord{sd}{j}", np.array(full), 0.026, "sinew", "cord", b, "Wiazania", sides=4, share="cordage", dens=0.8)
                for i in range(len(self.RIBS)):
                    q = paths[sd, i]
                    if f + 1 < len(q):
                        w = self.RIBS[i][2]
                        self.bar(f"wrapd{sd}{j}{i}", q[[f - 1, f + 1]], 0.092 * w + 0.022, 0.072 * w + 0.028, "wax", "wrapd", b, "Wiazania", V(0, -0.25, 1), sides=6, share="wrapd", caps=False)
        for sd in (-1, 1):  # tokens and teeth hang from the lower cord between the ribs
            for i in range(len(self.RIBS) - 1):
                a, c = (paths[sd, k][min(29, len(paths[sd, k]) - 1)] for k in (i, i + 1))
                for f, big in ((0.36, False), (0.62, True)) if i % 2 == 0 else ((0.5, False),):
                    p, o = a * (1 - f) + c * f + V(0, -0.055, 0), V(sd, 0, 0.15)
                    if big:
                        self.token(f"tokenc{sd}{i}", p + V(0, -0.125, 0), o, 0.115, b, "Zeby")
                    else:
                        self.tooth(f"toothc{sd}{i}", p, V(0, -1, 0), o, 0.24, b, "Zeby", 0.040)

    # ------------------------------------------------------------------------------------------------ croup
    def crupper(self):
        """A dark waxed hide over the rump and the red plates, cut round the tail, its hem torn; the cage stands on it."""
        nv, r = 13, np.random.default_rng(11)
        v = np.linspace(-0.10, 0.90, nv)
        for sd in (-1, 1):
            rag = 0.05 * r.uniform(-1, 1, nv) + 0.05 * (np.arange(nv) % 2)
            rows = []
            for h, o in ((1.0, 0.060), (0.84, 0.050), (0.62, 0.042), (0.40, 0.040), (0.20, 0.040), (0.0, 0.040)):
                hem = np.interp(v, (-0.1, 0.2, 0.5, 0.75, 0.9), (0.90, 0.94, 0.86, 0.62, 0.36)) + rag * (h == 1.0)
                rows.append(self.cr(np.clip(v, 0, 1), h * hem * sd, o + 0.02 * np.sin(np.arange(nv) * 1.9) * (h > 0.8))[0] + V(0, 0, 1) * (np.minimum(v, 0) * 1.0)[:, None])
            P0 = np.array(rows)
            N = L.grid_normals(P0, V(sd, 0.6, 0.3))
            self.st.plate(f"hide{sd}", P0[:, ::sd], "wax", "zad", self.b_croup, "Zad", N[:, ::sd], thick=0.035, sides="blr", share="zad", dens=1.0)

    # ------------------------------------------------------------------------------------------------ shoulders
    LAMES = ((3.62, 0.50, -1.76, -1.23, 5), (3.24, 0.50, -1.92, -1.22, 6), (2.86, 0.50, -1.98, -1.24, 6))  # top, length, z from .. to, how many
    GONE = ((1, 2, 1), (-1, 2, 3))  # torn off: (side, row, place from the front)
    STUMP = ((1, 0, 3), (1, 1, 1), (-1, 0, 1), (-1, 1, 4))  # broken short

    def sway(self, sd, q, k):
        """How the shoulder carries a plate: q -1 the front one .. 1 the rear one, k = row. The front goes half with the leg, the rear mostly with the
        body, so the rows open like a hand instead of turning as one board, and the rear never reaches the stirrup."""
        w = self.rigid(V(sd, 2.4, -1.3), self.shoulder_skin, 60)(np.zeros((1, 3)))[0]
        leg = np.zeros_like(w)
        leg[w.argmax()] = 1
        body = self.rigid(V(sd, 3.6, -1.3), self.shoulder_skin, 60)(np.zeros((1, 3)))[0] * (1 - leg)
        a = np.clip(0.33 - 0.13 * np.asarray(q, float) + 0.03 * k, 0, 1)[..., None]
        return body / body.sum() * (1 - a) + leg * a

    def lamellae(self):
        """Three rows of flat bones a shoulder, each a bone of its own, laced to a strap that follows the shoulder's round, the upper row over the
        lower one. No two of one length; one is gone and two are broken a side."""
        st = self.st
        r = np.random.default_rng(8)
        for sd in (-1, 1):
            for k, (top, ln, z0, z1, n) in enumerate(self.LAMES):
                q = np.linspace(-1, 1, n)
                zz = np.linspace(z0, z1, n)
                yy = top - 0.085 * q ** 2 + 0.035 * q  # the strap falls to the chest and a little to the saddle
                w = (z1 - z0) / (n - 1) * 0.60
                a, _ = self.sh(sd, yy, zz, 0.080 + 0.040 * (k == 2))  # (the lowest row stands off: the leg rises under it in galop3, 4 and 9)
                m, _ = self.sh(sd, yy - ln * 0.5, zz, 0.110 + (0.0, 0.015, 0.030)[k])
                e, _ = self.sh(sd, yy - ln, zz, 0.150 + (0.0, 0.065, 0.040)[k])

                def sm(A):  # one even row, whatever the body does
                    x = np.polyval(np.polyfit(q, A[:, 0] * sd, 2), q)
                    return sd * (x + 0.8 * max(0, (A[:, 0] * sd - x).max()))
                xa, xm, xe = sm(a), sm(m), sm(e)
                xe = sd * np.maximum(xe * sd, xm * sd + 0.01)
                for i in range(n):
                    d = ln * (0.05 + 0.10 * r.uniform()) * (1 if (i + k) % 2 else -1)
                    if (sd, k, i) in self.GONE:
                        continue
                    stump = (sd, k, i) in self.STUMP
                    if stump:
                        d = -ln * 0.40
                    lean = 0.05 * min(q[i], 0.0) + r.uniform(-0.010, 0.010)  # the front ones hang a little forward
                    y, end = yy[i], ln + d
                    at = lambda t: np.interp(t, (0, ln * 0.5, ln), (xa[i], xm[i], xe[i]))  # noqa: E731,B023
                    c = [V(at(t), y - t, zz[i] + lean * t / ln) for t in (0.0, end * 0.5, end * 0.93, end)]
                    c[3][0] -= sd * 0.01
                    out = V(sd, 0.1, 0)
                    tilt = sd * 0.022 * (1 if i % 2 else -1)  # neighbours lap
                    rows = []
                    for p, g, h in zip(c, (0.90, 0.76, 1.0 if not stump else 0.82, 0.62 if not stump else 0.74), (0.034, 0.036, 0.050 if not stump else 0.036, 0.030)):  # knuckled at both ends, like a split long bone
                        s = V(0, 0, 1) * w * g
                        rows.append([p - s + V(tilt, 0, 0), p - s * 0.55 + out * h, p + s * 0.55 + out * h, p + s - V(tilt, 0, 0), p - out * 0.018])
                    if stump:  # snapped: a splinter stands down on one side
                        rows[3] = [p + V(0, u, 0) for p, u in zip(rows[3], (-0.10, -0.03, 0.05, -0.02, 0.0))]
                    rows = np.array(rows)[::-1]
                    wt = self.sway(sd, q[i], k)
                    b = lambda pos, wt=wt: np.repeat(wt[None], len(pos), 0)  # noqa: E731
                    b.keep = self.shoulder_skin
                    style = "stump%d" % (i % 2) if stump else "lame%d" % ((i * 3 + k) % 4)
                    st.grid(f"lame{sd}{k}{i}", rows if sd > 0 else rows[:, [3, 2, 1, 0, 4]], "bone", style, b, "Naramienniki", closed=True, uv="norm",
                            share=style, inside=rows[1:3].mean((0, 1)), caps=(rows[0].mean(0), None), dens=1.15)
                    st.pieces[-1].turned = np.array([[c == 4 or j == 0 for c in range(5)] for j in range(4)]).ravel()  # (the fur beside a foot is no clash)
                    st.pieces[-1].soft = True
                # the strap they are laced to: round with the shoulder, both ends go in under the leather
                t = np.array([*((-1.12, -1.03, -0.92) if k == 0 else (-1.22, -1.10, -0.94)), -0.5, 0.0, 0.5, 0.94, 1.08, 1.20])
                zt = (z0 + z1) / 2 + t * (z1 - z0) / 2
                yt = top - 0.085 * t ** 2 + 0.035 * t
                skin, _ = self.sh(sd, yt, zt, 0.0)
                over = np.interp(t, q, xa) * sd + (0.036, 0.016, 0.004)[k]
                k_ = np.clip((np.abs(t) - np.abs(t[2])) / 0.22, 0, 1)  # 1 = gone under the leather, behind the last bone
                xt = over * (1 - k_) + (skin[:, 0] * sd - 0.08) * k_
                rows = np.array([[V(x * sd, y + h - 0.02, z) for x, y, z in zip(xt, yt, zt)] for h in (0.0, 0.085)])

                def bind(pos, k=k, mid=(z0 + z1) / 2, half=(z1 - z0) / 2, sd=sd):
                    return self.sway(sd, np.clip((pos[:, 2] - mid) / half, -1, 1), k)
                bind.keep = self.shoulder_skin
                st.plate(f"strip{sd}{k}", rows[:, ::-sd], "wax", "thong", bind, "Naramienniki", V(sd, 0.1, 0), thick=0.05, sides="tb", share="thong", dens=1.1)
                st.pieces[-1].turned = np.ones(st.pieces[-1].turned.shape, bool)  # (it lies on the leather and its ends go through it on purpose)

    # ------------------------------------------------------------------------------------------------ chest and head
    def breast(self):
        """A carved disc on the old collar's place and two strings of teeth that hang from shoulder to shoulder."""
        b = self.rigid(self.yk(0.05, 180)[0], self.yoke_skin, 60)
        p, n = self.yk(0.10, 180.0, 0.05)
        self.disc("disc", p, n, 0.27, "disc", b, "Napiersnik", dome=0.05, th=0.05, dens=1.4)
        self.st.pieces[-1].slot = "bone"
        for j, (s0, sag, m) in enumerate(((0.12, 0.0, 15), (-0.06, 0.10, 12))):
            f = np.linspace(119 + 6 * j, 241 - 6 * j, 15)
            g = np.where(f > 180, f - 360, f)
            q = np.abs(np.linspace(-1, 1, 15))
            path, _ = self.yk(s0 - 0.0 * q, g, 0.115 + 0.035 * j)
            path = path + V(0, -1, 0) * (sag * (1 - q ** 2))[:, None]
            self.string(f"br{j}", path, m, L.surface_bind(self.st, self.yoke_skin, 60), "Zeby", lambda p: V(p[0] * 0.8, 0.05, -1), (0.15, 0.24), seed=j + 2, token=(3, 11) if j == 0 else (2, 9))

    def skull(self):
        """The skull of a horned beast worn over the brow: its nose lies on the warg's own, above the eyes; ears and eyes stay free."""
        b = self.b_head
        a, e = V(CX, 4.14, -3.38), V(CX, 4.54, -2.20)
        d = unit(e - a)
        up = unit(V(0, 1, 0) - d * d[1])
        ln = np.linalg.norm(e - a)
        S = ((0.00, 0.080, 0.075, 0.04), (0.07, 0.115, 0.125, 0.06), (0.20, 0.125, 0.150, 0.09), (0.33, 0.165, 0.175, 0.12), (0.41, 0.265, 0.215, 0.16), (0.475, 0.285, 0.240, 0.17),
             (0.55, 0.330, 0.265, 0.15), (0.66, 0.290, 0.300, 0.12), (0.80, 0.275, 0.300, 0.12), (0.93, 0.225, 0.240, 0.10), (1.0, 0.13, 0.13, 0.06))
        th = np.radians(np.linspace(-90, 90, 13))
        rows = []
        for s, w, h, low in S:
            c = a + d * ln * s
            row = []
            for t in th:
                x, y = math.copysign(abs(math.sin(t)) ** 0.85, t) * w, math.cos(t) ** 0.8 * h if abs(t) < 1.57 else 0.0
                k = abs(math.degrees(t))
                if 0.40 < s < 0.56 and 45 < k < 80:  # the sockets are pressed in
                    x, y = x * 0.80, y * 0.72
                if k > 88:
                    y = -low
                    x *= 0.90
                row.append(c + V(1, 0, 0) * x + up * y)
            rows.append(row)
        # the nape: closed, going down into the fur
        c = a + d * ln * 1.03 - up * 0.10
        rows.append([c + V(1, 0, 0) * math.sin(t) * 0.10 + up * (math.cos(t) * 0.10 if abs(t) < 1.57 else -0.08) for t in th])
        rows.append([c - up * 0.10 + V(1, 0, 0) * math.sin(t) * 0.03 for t in th])
        rows = np.array(rows)
        N = L.grid_normals(rows, V(0, 1, 0))
        self.st.plate("skull", rows, "bone", "skull", b, "Czaszka", N, thick=0.06, sides="blr", dens=1.7)
        for sd in (-1, 1):
            # brow ridges: the upper rim of each socket, thick and lit
            c = a + d * ln * 0.475
            path = [c + d * ln * x + V(sd * w, 0, 0) + up * y for x, w, y in ((-0.105, 0.17, 0.115), (-0.05, 0.205, 0.195), (0.03, 0.235, 0.215), (0.09, 0.305, 0.14), (0.10, 0.325, 0.02))]
            self.bar(f"skullbrow{sd}", path, 0.036, 0.034, "bone", "socket", b, "Czaszka", V(0, 1, 0), sides=5, share="brow", caps=True)
            # cheek teeth along the edge of the upper jaw, a fang in front
            for i, s in enumerate((0.05, 0.14, 0.20, 0.26, 0.32, 0.38)):
                w = np.interp(s, [q[0] for q in S], [q[1] for q in S])
                lo = np.interp(s, [q[0] for q in S], [q[3] for q in S])
                p = a + d * ln * s + V(sd * w * 0.90, 0, 0) - up * (lo - 0.02)
                self.tooth(f"toothsk{sd}{i}", p, -up + V(sd * 0.1, 0, 0), V(sd, 0, -0.2), 0.24 if i == 0 else 0.10, b, "Czaszka", 0.040 if i == 0 else 0.030)
            # horns: out, back and up
            c = a + d * ln * 0.74
            pts = [c + V(sd * 0.20, 0, 0) + up * 0.17, c + V(sd * 0.42, 0.24, 0.06), c + V(sd * 0.66, 0.36, 0.26), c + V(sd * 0.76, 0.56, 0.52), c + V(sd * 0.70, 0.84, 0.70)]
            q = spline(pts, 8)
            self.bar(f"horn{sd}", q, 0.092 * np.linspace(1, 0.16, 8) ** 0.8, 0.078 * np.linspace(1, 0.16, 8) ** 0.8, "bone", "horn", b, "Czaszka", V(0, 0, 1), sides=7, share="horn", dens=1.2)
            self.bar(f"hornring{sd}", q[[0, 1]] * 1.0, 0.105, 0.092, "sinew", "wrap", b, "Czaszka", V(0, 0, 1), sides=7, share="hornring", caps=False)

    def claws(self):
        """The warg's own grey spikes that stand up through the leather of the withers are cased in thin bone, on their own shape."""
        m, lab = self.st.m, self.lab
        for k in np.unique(lab[self.spike]):
            on = lab == k
            q = m.pos[on]
            if not (-1.25 < q[:, 2].min() and q[:, 2].max() < -0.5 and q[:, 1].min() > 3.4):
                continue
            P0, F, b = self.skin_of(on, 0.014)
            p = self.st.solid(f"claw{k}", P0, F, "bone", "claw", b, "Pazury", dens=0.8)
            p.two_sided = False

    def fitted(self, baked, frames):
        """The fit moved single lamellae (one went under its neighbours): a row moves outward as one, no row past the one above it."""
        names = [p.name for p in self.st.pieces]
        for sd in (-1, 1):
            most = 0.09
            for k in range(len(self.LAMES)):
                on = [baked.piece == i for i, n in enumerate(names) if n.startswith((f"lame{sd}{k}", f"strip{sd}{k}")) and len(n) <= len(f"strip{sd}{k}")]
                out = max(((baked.rest[q] - self.start[q]).mean(0)[0] * sd for q in on), default=0)
                most = float(np.clip(out, 0, most))
                for q in on:
                    baked.rest[q] = self.start[q] + V(sd * most, 0, 0)
                print("row", sd, k, "pieces", len(on), "out", round(out, 3), "->", round(most, 3))
        L.set_points(baked.ob, baked.rest)
        baked.sharpen(baked.ob.data)

    def signature(self):
        self.cage()
        self.crupper()
        if self.variant in ("v1a", "v1b"):
            return
        self.lamellae()
        self.breast()
        self.skull()
        self.claws()

    def build(self):
        st = super().build()
        for p in st.pieces:
            if p.style in ("cantle", "pommel"):
                p.slot = "bone"
            elif p.slot == "hide":
                p.slot = "wax"
            elif p.style == "tread":
                p.slot = "wax"
            elif p.style == "stirrup":
                p.slot = "horn"
        return st


NOT_WORN = ("Zebra", "Wiazania", "Zeby", "Strzemiona", "Czaszka", "Kregi", "Pazury")
CLOSE = [("klatka z zeber", 150, 28, (0, 3.0, 1.5), 4.0), ("czaszka na czole", 32, 14, (0, 4.3, -2.8), 2.6), ("luski z kosci na barku", 75, 8, (0.9, 2.95, -1.5), 2.2),
         ("siodlo i strzemie", 90, 14, (0.6, 3.1, 0.1), 2.6), ("strzemie od przodu", 40, 14, (0.9, 2.8, -0.5), 2.0), ("piers, zeby i tarcza", 8, 4, (0, 2.6, -2.3), 2.2),
         ("nasada zeber, kregi", 185, 48, (0, 3.3, 1.4), 2.4), ("ulamane zebro", 235, 14, (-1.2, 2.8, 1.5), 2.0)]

if __name__ == "__main__":
    B.run(BoneWarg, styles, "gear_mountskin_warg_bone", "Koscieny Warg", "art/mounts/gear/gear_mountskin_warg_bone.glb", "v2", close=CLOSE, not_worn=NOT_WORN, beside="przy zebrach")
