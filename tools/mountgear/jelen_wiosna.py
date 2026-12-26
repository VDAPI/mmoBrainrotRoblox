"""Rzad Pierwszej Wiosny (postac.jelen_wiosna, mountskin_spring): the reward of the main story, the first spring after a long winter. Nothing here
was sewn, it grew. Signature: a broad cape of overlapping leaves over the croup, young green by the saddle, deep green below, the last frost on
its hem, blossom twigs trailing from it; apple blossom on twigs that wind up the antlers above the rider. Up close: a rear bow of woven willow in a
birch frame, dew where the frost has melted, a branch tooled on the flap that goes from bare to blossoming, small bronze bells.

  MG_LIBS=<scipy folder> LUNE=<lune> python -I jelen_wiosna.py --variant v2 --out DIR [--only sheet,close,...] [--fast]

v1a = blossom on the antlers in clusters; v1b = the same twigs meet in a bower over the rider (kept for comparison); v2 = the set. A flower is five petals
on a cupped rosette with its picture seen from above (kon_laki.disc_uv), never a ball. Leaves and flowers lie on the cloth: they take its finished
weights and its lift (`fitted`). Saddle, girth, stirrups and the leather over the old tack come from jelen_baza.py. The look keeps its `petals`
effect on Head_1; nothing glows."""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lux as L  # noqa: E402,I001
import numpy as np  # noqa: E402
from lux import V, unit, smooth  # noqa: E402
import jelen_baza as J  # noqa: E402
from jelen_baza import CX, K, P, lay_grain, lay_panel, lay_seat_rim, leather  # noqa: E402
import jelen_ksiezyc as M  # noqa: E402  (its coat rags, bridle skin, `put` and `flat`)
from jelen_ksiezyc import flat, noise, put, lay_coat, lay_silver_edge  # noqa: E402
import kon_laki as KL  # noqa: E402  (flowers seen from above, wicker)
from warg_cien import spline, lay_tint  # noqa: E402
from kon_baza import lay_light_rim, lay_pads, lay_quilt  # noqa: E402

MOSS, MOSS_D, MOSS_L = "#46502C", "#262E1B", "#717B48"
YOUNG, MID, DEEP, FROST = "#74854A", "#4C6334", "#2F482B", "#93A9A2"
CREAM, BLUSH, ROSE, HEART = "#EFE7DC", "#DDBFB9", "#B0727A", "#C9B45E"
BARK, BARK_D, WILLOW, WILLOW_L = "#D9D3C3", "#2B2622", "#6E5233", "#A98652"
HIDE, HIDE_D, HIDE_L, THREAD = "#4A3A27", "#2E2419", "#8C7550", "#B9A878"
BRONZE, BRONZE_L, BRONZE_D = "#8A6536", "#D8B676", "#3A2A18"


# ---------------------------------------------------------------------------------------------------------- painters
def lay_leaf(col, light, dark, seed=1, frost=0.0, teeth=9):
    """A real leaf: a pale midrib, veins that leave it at a slant, one half in light, a toothed darker rim; `frost`: rime on the rim and the veins."""
    def f(cv):
        x, y = (cv.U - 0.5) * 2, cv.V
        a = np.abs(x)
        n, q = noise(cv, 0.06, seed), noise(cv, 0.02, seed + 1)
        cv.img = np.broadcast_to(P.hexf(col), cv.img.shape).astype(np.float32).copy()
        cv.img = L.mix(cv.img, light, 0.38 * smooth(-0.15, 0.25, x) + 0.25 * smooth(-0.2, 0.9, n))
        cv.img = L.mix(cv.img, dark, 0.80 * smooth(0.42, 0.0, y) + 0.22 * smooth(0.0, 0.9, -n))
        v = np.abs(np.modf(y * 6.5 - a * 1.7 + 5)[0] - 0.5) * 2
        vein = smooth(0.24, 0.04, v) * smooth(0.03, 0.12, a) * smooth(1.0, 0.8, a)
        cv.img = L.mix(cv.img, light, 0.26 * vein)
        cv.img = L.mix(cv.img, dark, 0.16 * smooth(0.55, 0.30, np.abs(v - 0.42)) * smooth(0.1, 0.5, a) * (1 - vein))
        tooth = 0.90 + 0.07 * np.abs(np.modf(y * teeth + 0.3)[0] - 0.5) * 2
        rim = smooth(tooth - 0.05, tooth + 0.03, a)
        cv.img = L.mix(cv.img, dark, 0.65 * rim)
        rib = smooth(0.075, 0.03, a)
        cv.img = L.mix(cv.img, L.mix(P.hexf(light)[None, None], "#E8E2B8", 0.25)[0, 0], 0.70 * rib)
        cv.hgt = 0.8 * rib + 0.22 * vein - 0.3 * rim
        if frost:
            k = np.clip(smooth(0.55, 1.0, a + 0.25 * n) + 0.75 * smooth(0.62, 1.0, y + 0.15 * n) + 0.55 * vein, 0, 1) * frost
            k = k * (0.65 + 0.35 * smooth(-0.3, 0.5, q))
            cv.img = L.mix(cv.img, "#C9DCE0", k)
            cv.img = L.mix(cv.img, "#F2F8F8", 0.8 * k * smooth(0.45, 0.8, q + 0.3 * n))
            cv.hgt = cv.hgt + 0.4 * k * q
    return f


def lay_blossom(petal, blush, heart=HEART, seed=1, bud=0.0):
    """Five round petals with notches between them, a flush of colour toward the rim, fine veins, a green throat with a ring of stamens. The mesh has
    its notches at 36, 108 .. degrees."""
    def f(cv):
        x, y, rho, th = KL.disc_of(cv)
        n = noise(cv, 0.03, seed)
        a = (th / (2 * math.pi) * 5 + 50.0) % 1.0
        a = np.minimum(a, 1 - a) * 2  # 0 the middle of a petal .. 1 the notch
        cv.img = np.broadcast_to(P.hexf(petal), cv.img.shape).astype(np.float32).copy()
        cv.img = L.mix(cv.img, blush, np.clip((0.30 + bud) * smooth(0.45, 1.0, rho + 0.12 * n) + 0.25 * bud, 0, 1))
        cv.img = L.mix(cv.img, blush, 0.45 * smooth(0.42, 0.16, rho))
        vein = np.abs(np.modf(a * 2.6 + 0.15 * rho)[0] - 0.5) * 2
        cv.img = L.mix(cv.img, blush, 0.22 * smooth(0.25, 0.0, vein) * smooth(0.2, 0.5, rho))
        gap = smooth(0.80, 0.99, a) * smooth(0.10, 0.30, rho)  # the shadow between two petals, one lies over the next
        cv.img = L.mix(cv.img, L.mix(P.hexf(ROSE)[None, None], "#4A3030", 0.45)[0, 0], 0.62 * gap)
        cv.mul(0.90 + 0.13 * smooth(1.0, 0.1, a) + 0.03 * n)
        cv.img = L.mix(cv.img, "#6E7440", smooth(0.17, 0.09, rho))
        s = th / (2 * math.pi) * 15 + 50
        dot = np.hypot((np.modf(s)[0] - 0.5) * 2 * math.pi * rho / 15, rho - 0.255 - 0.035 * (np.floor(s).astype(int) % 2))
        ray = (np.abs(np.modf(s)[0] - 0.5) < 0.10) & (rho > 0.10) & (rho < 0.26)
        cv.img = L.mix(cv.img, "#E9DDB0", 0.7 * ray)
        cv.img = L.mix(cv.img, heart, smooth(0.046, 0.030, dot))
        cv.hgt = 0.6 * (1 - gap) + 0.6 * smooth(0.05, 0.02, dot) - 0.5 * smooth(0.2, 0.05, rho)
    return f


def lay_bud(cv):
    """A closed bud: green sepals below, rose petals folded over each other above."""
    n = noise(cv, 0.02, 7)
    cv.img = L.mix(np.broadcast_to(P.hexf(BLUSH), cv.img.shape).astype(np.float32), ROSE, 0.75 * smooth(0.9, 0.4, cv.V + 0.1 * n))
    cv.img = L.mix(cv.img, MID, smooth(0.36, 0.28, cv.V + 0.12 * np.sin(cv.U * 6 * math.pi)))


def lay_birch(seed=1, marks=0.055):
    """Birch bark: chalk white with warm patches, dark lenticels across, a few black scars, peeling edges."""
    def f(cv):
        n, q = noise(cv, 0.10, seed), noise(cv, 0.02, seed + 1)
        cv.img = L.mix(np.broadcast_to(P.hexf(BARK), cv.img.shape).astype(np.float32), "#A99C86", 0.55 * smooth(0.0, 0.9, n))
        cv.img = L.mix(cv.img, "#8C7A62", 0.35 * smooth(0.0, 0.8, -n))
        y = cv.sv / marks + 60 + 0.35 * np.sin(cv.U * 2 * math.pi + seed)
        c = np.floor(y)
        h = np.modf(np.abs(np.sin(c * 91.7 + seed)) * 437.5)[0]
        at, wide = np.modf(h * 7.3)[0], 0.07 + 0.22 * h
        d = np.abs((cv.U - at + 0.5) % 1 - 0.5)
        k = smooth(wide, wide * 0.7, d) * smooth(0.12 + 0.14 * h, 0.04, np.abs(y - c - 0.5))
        cv.img = L.mix(cv.img, BARK_D, 0.88 * k)
        cv.mul(0.95 + 0.06 * q)
        cv.hgt = 0.35 * n - 0.6 * k + 0.1 * q
    return f


def lay_twig(col=WILLOW, light=WILLOW_L, seed=2):
    """Young bark: long grain, paler where it is worn, small buds as dark knots."""
    def f(cv):
        n, q = noise(cv, 0.05, seed), noise(cv, 0.015, seed + 1)
        g = np.sin(cv.U * 2 * math.pi * 3 + 2.0 * n)
        cv.img = L.mix(np.broadcast_to(P.hexf(col), cv.img.shape).astype(np.float32), light, np.clip(0.30 + 0.35 * g + 0.2 * q, 0, 1))
        k = np.exp(-(np.abs(np.modf(cv.sv / 0.16 + 9)[0] - 0.5) / 0.07) ** 2)
        cv.img = L.mix(cv.img, HIDE_D, 0.6 * k)
        cv.hgt = 0.4 * g + 0.5 * k
    return f


def lay_mosscloth(seed=3):
    """Moss-green wool of a plain, visible weave, moss that has begun to grow in it; the lower part gone pale with rime. U runs over the croup from hem to
    hem, V from the front edge to the rear."""
    def f(cv):
        n, m, q = noise(cv, 0.22, seed), noise(cv, 0.06, seed + 1), noise(cv, 0.014, seed + 2)
        d = np.abs(cv.U - 0.5) * 2
        cv.img = L.mix(np.broadcast_to(P.hexf(MOSS), cv.img.shape).astype(np.float32), MOSS_L, 0.50 * smooth(0.0, 0.8, n + 0.4 * m))
        cv.img = L.mix(cv.img, MOSS_D, 0.55 * smooth(0.0, 0.8, -n))
        w = 0.026
        a, b = np.sin(cv.su / w * math.pi), np.sin(cv.sv / w * math.pi)
        we = np.where((np.floor(cv.su / w) + np.floor(cv.sv / w)) % 2 == 0, np.abs(a), np.abs(b))
        cv.mul(0.80 + 0.26 * we + 0.05 * q)
        moss = smooth(0.25, 0.75, m + 0.5 * n)
        cv.img = L.mix(cv.img, "#6A7A3A", 0.55 * moss)
        cv.img = L.mix(cv.img, "#9DB3AE", 0.65 * smooth(0.80, 1.0, d + 0.06 * m))
        e = np.minimum(cv.sv, cv.H - cv.sv)
        put(cv, smooth(0.07, 0.06, e) * (0.75 + 0.25 * np.sin((cv.su + e) * 130)), "#8A7E4C", 0.7, 0.5)
        cv.hgt = cv.hgt + 0.5 * we + 0.8 * moss * m
    return f


def lay_lining():
    def f(cv):
        n = noise(cv, 0.12, 21)
        cv.img = L.mix(np.broadcast_to(P.hexf("#38402A"), cv.img.shape).astype(np.float32), "#59633E", 0.6 * smooth(-0.4, 0.8, n))
        w = 0.035
        cv.mul(0.86 + 0.18 * np.abs(np.sin(cv.su / w * math.pi) * np.sin(cv.sv / w * math.pi)))
    return f


def branch_lines(rng, x0, y0, x1, y1, n=11):
    """A bough between two points as polylines [(points, r0, r1)] and the places on it [(x, y, share along)]."""
    f = np.linspace(0, 1, 9)
    d = np.array([x1 - x0, y1 - y0])
    ln = np.hypot(*d)
    e = d / ln
    p = np.array([-e[1], e[0]])
    main = np.array([x0, y0]) + f[:, None] * d + (0.05 * ln * np.sin(f * 5.5 + 0.6))[:, None] * p
    out, at = [(main, 0.022, 0.008)], []
    for i, g in enumerate(np.linspace(0.14, 0.93, n)):
        o = np.array([np.interp(g, f, main[:, k]) for k in (0, 1)])
        up = math.radians(rng.uniform(32, 52)) * (1 if i % 2 else -1)
        b = ln * rng.uniform(0.13, 0.20) * (1.15 - 0.6 * g)
        t = np.linspace(0, 1, 5)[:, None]
        q = o + (e * math.cos(up) + p * math.sin(up)) * b * t + e * 0.25 * b * t ** 2
        out.append((q, 0.008, 0.004))
        at += [(*q[-1], g), (*q[2], g + 0.02)]
    return out, at


def lay_bough(front):
    """Tooled and stained on the flap: one branch from winter to spring, bare and rimed at its foot, then buds, leaves, open flowers toward the rider."""
    def f(cv):
        rng = np.random.default_rng(6)
        x, y = cv.su * front, cv.sv
        lines, at = branch_lines(rng, -0.43 * cv.W, 0.17 * cv.H, 0.15 * cv.W, 0.84 * cv.H)
        wood, share = np.zeros_like(x), np.zeros_like(x)
        for pl, wa, wb in lines:
            for i, (p0, p1) in enumerate(zip(pl, pl[1:])):
                d = p1 - p0
                t = np.clip(((x - p0[0]) * d[0] + (y - p0[1]) * d[1]) / (d @ d), 0, 1)
                g = np.hypot(x - p0[0] - t * d[0], y - p0[1] - t * d[1])
                r = wa + (wb - wa) * (i + t) / (len(pl) - 1)
                wood = np.maximum(wood, smooth(r + 0.005, r - 0.003, g))
        share = np.clip((x + 0.43 * cv.W) / (0.58 * cv.W), 0, 1)
        put(cv, wood, "#C2AE7E", 0.8, 0.5)
        cv.img = L.mix(cv.img, "#D3E0DE", 0.75 * wood * smooth(0.45, 0.10, share))
        for ax, ay, g in at:
            if g < 0.30:
                k = smooth(0.016, 0.010, np.hypot(x - ax, y - ay))
                put(cv, k, "#D5E2E2", 0.5, 0.2)
                continue
            an = rng.uniform(0, 6.28)
            if g < 0.62 or rng.uniform() < 0.35:
                s = 0.058 + 0.02 * g
                for tw in (0.0, 1.9):
                    c, sn = math.cos(an + tw), math.sin(an + tw)
                    u, v = (x - ax) * c + (y - ay) * sn, -(x - ax) * sn + (y - ay) * c
                    k = smooth(1.12, 0.85, np.abs(u - s * 0.8) / s + (v / (s * 0.45)) ** 2)
                    put(cv, k, "#8E9A50" if tw else "#6F8242", 0.7, 0.35)
                    cv.img = L.mix(cv.img, "#C3C98A", 0.6 * k * np.exp(-(v / 0.004) ** 2))
            else:
                r, th = np.hypot(x - ax, y - ay), np.arctan2(y - ay, x - ax) + an
                R = 0.062 + 0.020 * rng.uniform()
                k = smooth(R + 0.004, R - 0.004, r / (0.72 + 0.28 * np.abs(np.cos(th * 2.5)) ** 0.6))
                put(cv, k, CREAM if rng.uniform() < 0.6 else BLUSH, 0.9, 0.55)
                cv.img = L.mix(cv.img, ROSE, 0.6 * k * smooth(0.30, 0.0, np.abs(np.cos(th * 2.5))) * (r > R * 0.3))
                cv.img = L.mix(cv.img, HEART, smooth(0.014, 0.009, r))
    return f


def lay_leaftool(seed=4, step=0.30):
    """Pairs of leaves pressed into the hide, faint."""
    def f(cv):
        r = np.random.default_rng(seed)
        for a in np.arange(-cv.W / 2 + 0.15, cv.W / 2 - 0.1, step):
            for i, b in enumerate(np.arange(0.18, cv.H - 0.10, step)):
                px, py, t = a + r.uniform(-0.04, 0.04) + (i % 2) * step / 2, b + r.uniform(-0.04, 0.04), r.uniform(0, 6.28)
                x, y = (cv.su - px) * math.cos(t) + (cv.sv - py) * math.sin(t), -(cv.su - px) * math.sin(t) + (cv.sv - py) * math.cos(t)
                k = smooth(1.12, 0.85, np.abs(x) / 0.075 + (y / 0.030) ** 2)
                put(cv, 0.7 * k, "#6E7444", 0.5, 0.4)
                cv.img = L.mix(cv.img, "#A8A76C", 0.5 * k * np.exp(-(y / 0.004) ** 2))
    return f


def lay_bronze(seed=1, dark=0.35):
    """Old bronze: brown in the hollows, a green bloom in places, bright where hands rub."""
    def f(cv):
        n, q = noise(cv, 0.06, seed), noise(cv, 0.02, seed + 1)
        cv.img = L.mix(cv.img, BRONZE_D, dark * smooth(0.0, 0.9, n))
        cv.img = L.mix(cv.img, "#5F7A60", 0.45 * smooth(0.45, 0.9, -n + 0.3 * q))
        cv.img = L.mix(cv.img, BRONZE_L, 0.45 * smooth(0.35, 0.9, q + 0.5 * n))
    return f


def bronze(seed=1, layers=(), dens=1.0, dark=0.35):
    return dict(kind="cloth", col=BRONZE, weave=0.0, mottle=0.0, fold_amount=0.0, edge_light=0.0, density=dens, layers=[lay_bronze(seed, dark), *layers])


def lay_bell(cv):
    cv.img = L.mix(cv.img, BRONZE_D, 0.85 * (np.abs(cv.V - 0.22) < 0.05))
    cv.img = L.mix(cv.img, "#F0D59A", 0.7 * np.exp(-((cv.V - 0.55) / 0.09) ** 2))


def lay_dew(cv):
    """A drop of melted frost: clear grey-blue, a white glint, a dark foot."""
    cv.img = L.mix(np.broadcast_to(P.hexf("#9FBCC4"), cv.img.shape).astype(np.float32), "#5E7F88", 0.8 * smooth(0.55, 0.0, cv.V))
    cv.img = L.mix(cv.img, "#FFFFFF", 0.9 * np.exp(-((cv.V - 0.66) / 0.10) ** 2) * (np.abs(cv.U - 0.4) < 0.2))


def lay_willow(rows=0.050, stake=0.21):
    """Woven willow, greener and darker than a basket: some withies still have their bark."""
    w = KL.lay_wicker(rows, stake, 5)

    def f(cv):
        w(cv)
        cv.img = np.clip(cv.img * [0.80, 0.84, 0.72], 0, 1).astype(np.float32)
        i = np.floor(cv.sv / rows).astype(int)
        h = np.modf(np.abs(np.sin(i * 57.3)) * 311.7)[0]
        cv.img = L.mix(cv.img, "#5C6434", 0.45 * (h > 0.62))
    return f


def lay_braid(cv):
    """Three withies plaited along the strap."""
    y = cv.V * cv.H / 0.10
    for i in range(3):
        c = 0.5 + 0.30 * np.sin(y * 2 * math.pi / 1.5 + i * 2.094)
        d = np.abs(cv.U - c) / 0.17
        up = np.cos(y * 2 * math.pi / 1.5 * 1.0 + i * 2.094) > -0.5
        k = smooth(1.05, 0.85, d) * np.where(up, 1.0, 0.75)
        cv.img = cv.img * (1 - k[..., None]) + P.hexf(("#8E7A48", "#6F7A42", "#A98E5A")[i]) * (0.55 + 0.6 * np.sqrt(np.clip(1 - d * d, 0, 1)))[..., None] * k[..., None]
        cv.hgt = np.maximum(cv.hgt, k * (1 - d * d))


def lay_growthrings(cv):
    """The front knob: a birch burl cut across; bark on its side, rings and a dark heart on its crown."""
    lay_birch(8, 0.07)(cv)
    k = smooth(0.80, 0.84, cv.V)
    r = 1 - (cv.V - 0.80) / 0.20
    c = L.mix(np.broadcast_to(P.hexf("#B99A66"), cv.img.shape).astype(np.float32), "#7A5A34", 0.7 * smooth(0.2, 0.9, np.sin(r * 34 + 0.8 * np.sin(cv.U * 6.28 * 2))))
    c = L.mix(c, "#4A331D", smooth(0.25, 0.05, r))
    cv.img = L.mix(cv.img, "#FFFFFF", 0 * k)
    cv.img = cv.img * (1 - k[..., None]) + c * k[..., None]


def styles():
    st = J.base_styles()
    st["mantle"] = flat(MOSS, [lay_mosscloth()])
    st["lining"] = flat(MOSS_D, [lay_lining()], density=0.5)
    st["lf_young"] = flat(YOUNG, [lay_leaf(YOUNG, "#9DAA66", "#3D5024", 1)])
    st["lf_mid"] = flat(MID, [lay_leaf(MID, "#758C50", "#24381C", 3)])
    st["lf_deep"] = flat(DEEP, [lay_leaf(DEEP, "#547046", "#13231A", 5)])
    st["lf_frost"] = flat(DEEP, [lay_leaf("#46604A", "#7C9A84", "#25392D", 7, frost=0.95)])
    st["bl_cream"] = flat(CREAM, [lay_blossom(CREAM, BLUSH, seed=1)])
    st["bl_blush"] = flat(BLUSH, [lay_blossom("#E9D3CB", "#C48E90", seed=3, bud=0.15)])
    st["bl_rose"] = flat(ROSE, [lay_blossom("#CDA09F", ROSE, seed=5, bud=0.3)])
    st["bud"] = flat(BLUSH, [lay_bud])
    st["birch"] = flat(BARK, [lay_birch(1)])
    st["twig"] = flat(WILLOW, [lay_twig()])
    st["withy"] = flat(WILLOW, [lay_twig("#66683A", "#A3A268", 5)])
    st["dew"] = flat("#9FBCC4", [lay_dew])
    st["coat"] = flat(M.COAT, [lay_coat()], density=0.4)
    st["bell"] = bronze(9, [lay_bell], dark=0.3)
    st["buckle"], st["nail"] = bronze(14), bronze(15, dark=0.6)
    lea = lambda c, s, lay=(), rub=0.35, **kw: leather(c, s, layers=list(lay), rub=rub, rub_col=HIDE_L, stitch=False, **kw)  # noqa: E731
    grain = dict(col=HIDE_L)
    edge = lambda at, w, **k: lay_silver_edge(at, w, col="#A2935E", **k)  # noqa: E731
    st["strap"] = lea(HIDE_D, 4, [L.lay_stitches((0.02,), ends=False, col=THREAD, seed=9)])
    st["rein"] = lea("#4A4128", 5, [lay_braid])
    st["collar"] = lea("#4B4A2B", 52, [lay_grain(0.042, 2, **grain), edge(0.055, 0.018, top=True)])
    st["apron"] = lea(HIDE, 53, [lay_grain(seed=3, **grain), lay_leaftool(), edge(0.08, 0.014)])
    for sd in (-1, 1):
        st["flap%d" % sd] = lea("#54422B", 3, [lay_grain(seed=4, **grain), lay_bough(-sd), lay_panel(-sd, box=(0.215, 0.425, 0.13, 0.76), col="#33291B", rub="#8C7550"), edge(0.055, 0.016)], 0.25)
    st["seat"] = lea("#454A2A", 1, [lay_pads(), lay_grain(0.03, 8, 0.25, col=MOSS_L)])
    st["padded"] = lea("#454A2A", 2, [lay_quilt()])
    st["seatrim"] = leather(HIDE_D, 6, layers=[lay_seat_rim("#9C8A58")], stitch=False, rub=0.0)
    st["girth"] = lea("#3A2F20", 14, [J.B.lay_band(), lay_tint("#A2935E")], 0.25)
    st["stirrupstrap"] = lea("#5A452C", 15, [L.lay_stitches((0.026,), ends=False, col=THREAD, seed=8), J.B.lay_holes()], 0.45)
    st["fender"] = lea("#4B3B27", 16, [edge(0.05, 0.014)])
    st["bowrim"] = flat(BARK, [lay_birch(4, 0.075)], density=1.3)
    st["cantle"] = flat(WILLOW, [lay_willow()], density=1.4)
    st["pommel"] = flat(BARK, [lay_growthrings])
    st["stirrup"] = bronze(12, [lambda cv: cv.mul(np.full_like(cv.V, 0.85))], dark=0.5)
    st["tread"] = bronze(13, [lambda cv: cv.mul(np.full_like(cv.V, 0.5))], dark=0.6)
    return st


# ---------------------------------------------------------------------------------------------------------- the set
class SpringStag(J.StagSet):
    CARRIED = ("Liscie", "Kwiaty", "Galazki", "Wieniec")
    PATCHES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "jelen_wiosna_laty.json")
    bridle = M.MoonStag.bridle
    gem = M.MoonStag.gem

    def __init__(self, variant):
        super().__init__()
        self.variant = variant
        self.rg = np.random.default_rng(21)
        self.k = 0

    # ------------------------------------------------------------------------------------------------ what grows
    def whole(self, bind, at):
        """The bind of a small thing that moves in one piece with the place `at`."""
        def f(pos):
            return np.repeat(bind(np.asarray([at], float)), len(pos), 0)
        f.keep = getattr(bind, "keep", None)
        return f

    def note(self, p, host, at=None):
        """`host`: the piece whose finished weights and lift this one takes; `at`: one place for all of it (else point by point)."""
        p.host, p.at = host, None if at is None else np.asarray(at, float)
        return p

    def leaf(self, rows, style, bind, part, n, host=None):
        """A leaf from its points [stalk .. tip, 3 across], face toward `n`."""
        self.k += 1
        c = rows.reshape(-1, 3).mean(0)
        p = self.st.grid(f"leaf{self.k}", rows, "leafy", style, bind, part, uv="norm", inside=c - unit(n) * 4, share=style, dens=1.0)
        p.W, p.H, p.soft = 0.26, 0.44, True
        return self.note(p, host)

    PROF = ((0.0, 0.16), (0.34, 1.0), (0.72, 0.62), (1.0, 0.0))
    SHORT = ((0.0, 0.30), (0.40, 1.0), (1.0, 0.0))  # 6 triangles: for what is half covered or small

    def leaf_at(self, p, d, n, ln, style, bind, part, host=None, at=None, wide=0.27, bend=0.12, prof=None):
        """A free leaf at p along d, face toward n; it bends back at its tip."""
        d = unit(d)
        n = unit(n - d * (n @ d))
        x = np.cross(n, d)
        rows = np.array([[p + d * ln * t + x * ln * wide * k * e + n * ln * (bend * (t - 1.5 * t * t) + (0.0 if e else -0.05) * k) for e in (-1, 0, 1)] for t, k in prof or self.SHORT])
        q = self.leaf(rows, style, bind, part, n, host)
        q.at = None if at is None else np.asarray(at, float)
        return q

    def bloom(self, p, n, r, style, bind, part, host=None, at=None):
        """One flower: a cupped rosette of 15 points, notches between five round petals; 10-20 triangles."""
        self.k += 1
        n, a, b = KL.Meadow.frame(self, n, self.rg.uniform(0, 6.28))
        rows, disc = [[], []], [[], []]
        lift = self.rg.uniform(0.18, 0.40)
        #  a big one has round petals of three points, a middle one of two, a small one of a single point
        petal = (((0.62, 0.10, 0), (0.95, lift, 17), (1.06, lift + 0.08, 36), (0.95, lift, 55)) if r > 0.155 else ((0.66, 0.10, 0), (1.0, lift, 21), (1.0, lift + 0.06, 51)) if r > 0.112
                 else ((0.62, 0.10, 0), (1.08, lift, 36)))
        for i in range(5 * len(petal)):
            q, h, turn = petal[i % len(petal)]
            t = math.radians(36 + 72 * (i // len(petal)) + turn)
            e = V(math.cos(t), math.sin(t), 0)
            rows[0].append(p + (a * e[0] + b * e[1]) * q * r + n * h * r)
            disc[0].append((q * e[0], q * e[1]))
            rows[1].append(p)
            disc[1].append((0.0, 0.0))
        q = self.st.grid(f"bloom{self.k}", np.array(rows), "petal", style, bind, part, closed=True, uv="norm", inside=p - n * 5 * r, share=style, dens=1.6)
        q.soft, q.disc, q.W, q.H = True, disc, 0.36, 0.36
        return self.note(q, host, at)

    def budling(self, p, d, r, bind, part, host=None, at=None):
        self.k += 1
        d, a, b = KL.Meadow.frame(self, d, 0.4)
        rows = [[p + d * r * h + (a * math.cos(t) + b * math.sin(t)) * r * q for t in (0, 2.094, 4.189)] for h, q in ((0.0, 0.0), (1.1, 0.72))]
        q = self.st.grid(f"bud{self.k}", np.array(rows), "petal", "bud", bind, part, closed=True, uv="norm", inside=p + d * r, share="bud", caps=(None, p + d * r * 2.3), dens=1.6)
        q.soft = True
        return self.note(q, host, at)

    def cluster(self, p, n, s, bind, part, host=None, big=1, mid=2, small=2, leaves=2, buds=1, style=("bl_cream", "bl_blush", "bl_rose"), rest=None, spread=1.0):
        """Blossom as it grows: one or two open flowers, smaller ones round them, a bud, young leaves behind. All of it moves whole."""
        rg = self.rg
        n, a, b = KL.Meadow.frame(self, n, rg.uniform(0, 6.28))
        bind = self.whole(bind, p)
        turn = rg.uniform(0, 6.28)
        for i in range(leaves):
            t = turn + 2.4 * i + 0.8
            o = a * math.cos(t) + b * math.sin(t)
            self.leaf_at(p + o * 0.05 * s, o + n * 0.15, n, 0.36 * s * rg.uniform(0.85, 1.15), "lf_young" if i % 2 == 0 else "lf_mid", bind, part, host, p)
        spots = []
        for i in range(big + mid + small):
            r = s * (0.200 if i < big else 0.145 if i < big + mid else 0.100) * rg.uniform(0.92, 1.08)
            for q in range(60):
                t, k = rg.uniform(0, 6.28), rg.uniform(0.0, 0.30) * s * spread * (0.25 if i == 0 else 1)
                o = V(k * math.cos(t), k * math.sin(t), 0)
                if all(np.linalg.norm(o - c) > 0.72 * (r + e) for c, e in spots) or q == 59:
                    break
            spots.append((o, r))
            k = np.linalg.norm(o) / (0.30 * s * spread)
            face = unit(n + (a * o[0] + b * o[1]) / (0.30 * s) * 0.75)
            c = style[0] if i < big else style[1] if i % 2 else style[min(2, len(style) - 1)]
            self.bloom(p + a * o[0] + b * o[1] + n * s * (0.09 - 0.05 * k + 0.012 * i), face, r, c, bind, part, host, p)
        for i in range(buds):
            t = turn + 1.3 + 2.9 * i
            o = a * math.cos(t) + b * math.sin(t)
            self.budling(p + o * 0.27 * s, o + n * 0.5, 0.055 * s + 0.01, bind, part, host, p)

    def twig(self, name, path, r0, r1, style, bind, part, host=None, sides=4, at=None, dens=0.8):
        n = len(path)
        path = np.asarray(path, float)
        t = self.st.tube(name, path, lambda i, n=n: r0 + (r1 - r0) * i / (n - 1), "bark", style, bind, part, sides=sides, share=style + str(sides), dens=dens)
        t.soft = True
        return self.note(t, host, at)

    # ------------------------------------------------------------------------------------------------ the cape of leaves
    #  half of it: angle down from the spine (upper part) or height (lower part), z of its front and rear edge
    CUT = ((0.00, 0, 0.78, 1.84), (0.10, 17, 0.77, 1.95), (0.20, 34, 0.74, 2.12), (0.31, 51, 0.72, 2.26), (0.42, 68, 0.74, 2.32), (0.53, 2.78, 0.80, 2.32), (0.64, 2.46, 0.94, 2.30),
           (0.75, 2.15, 1.12, 2.36), (0.86, 1.86, 1.34, 2.42), (0.94, 1.62, 1.56, 2.46), (1.00, 1.42, 1.78, 2.48))
    NQ = 7

    def half(self, sd):
        """One half as points [q front .. rear, s spine .. hem]."""
        q = np.linspace(0, 1, self.NQ)
        cols = []
        for s, a, z0, z1 in self.CUT:
            z = z0 + (z1 - z0) * q
            if a >= 3 or s == 0:
                lift = np.interp(a, (0, 40, 70), (0.014, 0.022, 0.050)) + 0.05 * smooth(0.4, 0, q) * smooth(25, 60, a) + 0.085 * smooth(0.22, 0, q) * smooth(60, 40, a)
                p = self.rp(z, a * sd, lift)[0]
                p[:, 0] += sd * smooth(45, 70, a) * 0.05
            else:
                body = np.array([M.MoonStag.flank(self, max(a, 2.05), c, sd) for c in z]) + 0.085
                k = smooth(2.75, 1.42, a)
                low = 0.92 - 0.24 * q * smooth(2.25, 2.80, a)  # its rear edge follows the rump in, further down it clears the thigh
                x = np.maximum(body, low + (0.90 - 0.52 * q) * k)
                p = np.stack([CX + sd * x, a + 0.05 * (q - 0.5), z], -1)
            cols.append(p)
        P0 = np.stack(cols, 1)
        P0[:, 4:-1] = (P0[:, 3:-2] + 2 * P0[:, 4:-1] + P0[:, 5:]) / 4
        return P0

    def mantle(self):
        from scipy.interpolate import RectBivariateSpline
        st = self.st
        L_, R_ = self.half(-1), self.half(1)
        n = L_.shape[1]
        rows = np.concatenate([L_[:, ::-1], R_[:, 1:]], 1)  # [front .. rear, left hem .. right hem]
        mid = rows[:, n - 1:n].copy()
        self.sheet = {}
        low = L.surface_bind(st, self.croup_skin & (st.m.pos[:, 1] > 2.7) & (np.abs(st.m.pos[:, 0] - CX) > 0.4), 60)
        surf = self.b_croup

        def bind(pos):
            k = smooth(3.2, 2.7, pos[:, 1])[:, None]
            q = pos.copy()
            q[:, 1] = np.maximum(q[:, 1], 2.95)
            return surf(pos) * (1 - k) + low(q) * k
        bind.keep = self.croup_skin
        self.b_mantle = bind
        N = L.grid_normals(rows, rows - V(CX, 2.4, 1.2))
        N = np.where(((rows - V(CX, 2.4, 1.2)) * N).sum(-1, keepdims=True) < 0, -N, N)
        a = st.grid("mantle", rows, "mossy", "mantle", bind, "Kapa", uv="norm", inside=V(CX, 2.4, 1.2), dens=0.95)
        e = np.ones(rows.shape[:2])
        e[0] = e[-1] = e[:, 0] = e[:, -1] = 0
        inn = rows - N * (0.016 + 0.020 * e)[..., None]
        for sd, sl in ((-1, np.s_[:, :n - 3]), (1, np.s_[:, n + 2:])):
            g = inn[sl]
            b = st.grid(f"mantlein{sd}", g, "mossy", "lining", bind, "Kapa", uv="norm", inside=g.reshape(-1, 3).mean(0) + V(sd * 5, 2, 0), share="lining", dens=0.45)
            b.turned = np.ones(g.shape[0] * g.shape[1], bool)
            b.two_sided = False
        del mid, a
        #  the surface for all that grows on it: s 0 the spine .. 1 the hem (further on: straight past it), q 0 front .. 1 rear
        for sd, P0 in ((-1, L_), (1, R_)):
            s = [c[0] for c in self.CUT]
            sp = [RectBivariateSpline(np.linspace(0, 1, self.NQ), s, P0[..., k], kx=1, ky=2) for k in range(3)]
            self.sheet[sd] = sp

    def on(self, sd, s, q, off=0.0):
        """A point over the cape and its normal; past its edges it goes on straight."""
        def at(s, q):
            s0, q0 = np.clip(s, 0, 1), np.clip(q, 0, 1)
            f = lambda a, b: np.array([float(k(b, a)[0, 0]) for k in self.sheet[sd]])  # noqa: E731
            p = f(s0, q0)
            if s != s0:
                p = p + (p - f(s0 - 0.08 * np.sign(s - s0), q0)) / 0.08 * abs(s - s0)
            if q != q0:
                p = p + (f(s0, q0) - f(s0, q0 - 0.1 * np.sign(q - q0))) / 0.1 * abs(q - q0)
            return p
        p = at(s, q)
        e = 0.03
        n = unit(np.cross(at(s + e, q) - at(s - e, q), at(s, q + e) - at(s, q - e)))
        n = n * (np.sign(n @ (p - V(CX, 2.4, 1.2))) or 1)
        return p + n * off, n

    def foliage(self):
        """Leaves like tiles, each over the root of the one below it: their size, turn and tone wander, no row is straight."""
        rg = self.rg
        S = 2.75  # studs from the spine to the hem
        for sd in (-1, 1):
            leaves = []
            for i, s in enumerate(np.linspace(0.985, 0.15, 11)):
                w = np.linalg.norm(self.on(sd, s, 1)[0] - self.on(sd, s, 0)[0])
                n = max(4, int(round(w / 0.255)))
                for j in range(n + 1):
                    q = (j + (0.5 if i % 2 else 0.0)) / n + rg.uniform(-0.025, 0.025)
                    if q > 1.06:
                        continue
                    ss = s + rg.uniform(-0.018, 0.018)
                    if ss < 0.27 and q > 0.72:
                        continue  # (Wladca Nocy's cape touches the back there)
                    if q < (0.17 if ss < 0.62 else 0.11):
                        continue  # (under the rear bow and the flap; lower down the branch has the edge, a leaf there flew off on its own)
                    leaves.append((ss, q))
            for s, q in leaves:
                ln = rg.uniform(0.46, 0.60) * np.interp(s, (0.1, 0.3, 0.6, 1.0), (0.76, 0.9, 1.0, 1.0))
                wd = ln * rg.uniform(0.28, 0.36)
                w = np.linalg.norm(self.on(sd, s, 1)[0] - self.on(sd, s, 0)[0])
                turn = rg.uniform(-0.28, 0.28) + 0.55 * smooth(0.80, 1.05, q) - 0.45 * smooth(0.18, -0.05, q)  # (at the edges they lean out over them)
                tone = s + rg.uniform(-0.24, 0.24)
                style = "lf_young" if tone < 0.36 else "lf_mid" if tone < 0.64 else "lf_deep" if tone < 0.86 else "lf_frost"
                rows = []
                base = rg.uniform(0.012, 0.030)
                for t, k in self.PROF if s > 0.84 or q > 0.95 else self.SHORT:
                    row = []
                    for e in (-1, 0, 1):
                        ds, dq = ln * t * math.cos(turn) - wd * k * e * math.sin(turn), ln * t * math.sin(turn) + wd * k * e * math.cos(turn)
                        lift = base + (0.035 + 0.045 * smooth(0.25, 0.6, s)) * min(t * 1.6, 1) + (0.022 if e == 0 and 0 < k else 0) - 0.02 * (t == 1)
                        row.append(self.on(sd, s + ds / S, q + dq / w, lift)[0])
                    rows.append(row)
                rows = np.array(rows)
                self.leaf(rows, style, self.b_mantle, "Liscie", self.on(sd, min(s, 1), min(max(q, 0), 1))[1], "mantle")

    def hem(self):
        """A branch along the hem and up the rear edge, blossom on it, twigs that trail from it with frost, dew and bells."""
        rg = self.rg
        for sd in (-1, 1):
            #  the rear branch: from beside the tail down to the corner
            pts = [self.on(sd, s, 1.0 + 0.02 * math.sin(9 * s), 0.055)[0] for s in np.linspace(0.32, 1.03, 10)]
            self.twig(f"rearbranch{sd}", spline(pts, 10), 0.022, 0.042, "birch", self.b_mantle, "Galazki", "mantle", sides=3)
            low = [self.on(sd, s, q, 0.060)[0] for s, q in ((0.62, 0.02), (0.72, 0.0), (0.83, 0.02), (0.93, 0.03), (1.00, 0.12), (1.03, 0.36), (1.02, 0.64), (1.03, 0.92), (1.05, 1.06))]
            self.twig(f"hembranch{sd}", spline(low, 9), 0.026, 0.040, "birch", self.b_mantle, "Galazki", "mantle", sides=3)
            for s, q, k, big, mid, small in ((0.44, 1.0, 0.76, 0, 1, 0), (0.72, 1.0, 0.90, 1, 1, 0), (0.97, 0.98, 1.20, 1, 2, 1), (1.00, 0.45, 1.05, 1, 1, 1), (0.93, 0.03, 0.90, 1, 0, 1)):
                p, n = self.on(sd, s, q, 0.10)
                self.cluster(p, n + V(0, 0.25, 0.25), k, self.b_mantle, "Kwiaty", "mantle", big, mid, small, leaves=1)
            #  what trails: twigs with small flowers, a leaf in frost, a drop of dew at the end
            for i, (s, q, ln) in enumerate(((1.02, 1.04, 0.62), (1.02, 0.78, 0.50), (1.02, 0.52, 0.66), (1.0, 0.22, 0.44))):
                p, n = self.on(sd, s, q, 0.05)
                out = unit(V(sd * 0.30, 0, 0.22))
                path = [p + V(0, -ln * t, 0) + out * 0.13 * math.sin(t * 2.6) + V(0, 0, 0.05 * math.sin(4 * t + i)) for t in np.linspace(0, 1, 4)]
                b = self.whole(self.b_mantle, p)
                self.twig(f"trail{sd}{i}", path, 0.017, 0.009, "twig", b, "Galazki", "mantle", sides=3, at=p)
                for t, sg in ((0.38, 1), (0.72, -1)):
                    c = np.array([np.interp(t, np.linspace(0, 1, 4), np.array(path)[:, k]) for k in range(3)])
                    self.bloom(c + n * 0.03, n + V(0.3 * sg, 0.2, 0.6), (0.115, 0.095)[sg < 0], ("bl_blush", "bl_cream")[(i + (sg > 0)) % 2], b, "Kwiaty", "mantle", p)
                    self.leaf_at(c, V(sd * 0.25, -0.8, 0.3 * sg), n * 0.4 + V(0, 0, 0.8 * sg), 0.26, "lf_frost", b, "Liscie", "mantle", p)
                self.dew(path[-1] + V(0, 0.01, 0), 0.030 + 0.008 * (i % 2), b, p)
            for i, (s, q) in enumerate(((1.02, 0.34), (1.03, 0.80))):
                p, _ = self.on(sd, s, q, 0.05)
                self.bell(f"bell{sd}{i}", p + V(0, -0.03, 0), V(0, -1, 0.05), 0.050 + 0.008 * (i % 2), self.whole(self.b_mantle, p), "Dzwonki")
                self.note(self.st.pieces[-1], "mantle", p)

    def dew(self, p, r, bind, at, host="mantle", part="Rosa"):
        self.k += 1
        rows = [[p + V(r * q * math.cos(t), -r * h, r * q * math.sin(t)) for t in (0.3, 2.394, 4.489)] for h, q in ((1.0, 0.62), (2.3, 1.0))]
        q = self.st.grid(f"dew{self.k}", np.array(rows), "dew", "dew", bind, part, closed=True, uv="norm", share="dew", inside=p - V(0, 1.5 * r, 0), caps=(p, p - V(0, 3.2 * r, 0)), dens=1.6)
        q.soft = True
        return self.note(q, host, at)

    # ------------------------------------------------------------------------------------------------ antlers
    def skeleton(self, sd):
        """Middle lines of one antler: the main beam from the brow to its farthest tip and the tines that leave it, [(points, radii)]."""
        from scipy.sparse import coo_matrix
        from scipy.sparse.csgraph import connected_components, dijkstra
        m, on = self.st.m, self.antlers & ((self.st.m.pos[:, 0] - CX) * sd > 0.05)
        key, first, inv = np.unique(np.round(m.pos[on] * 200).astype(int), axis=0, return_index=True, return_inverse=True)
        q = m.pos[on][first]
        idx = np.full(len(m.pos), -1)
        idx[np.nonzero(on)[0]] = inv.ravel()
        F = idx[m.faces]
        F = F[(F >= 0).all(1)]
        e = np.vstack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]])
        from scipy.spatial import cKDTree
        e = np.vstack([e, cKDTree(q).query_pairs(0.05, output_type="ndarray")])
        g = coo_matrix((np.linalg.norm(q[e[:, 0]] - q[e[:, 1]], axis=1) + 1e-6, (e[:, 0], e[:, 1])), shape=(len(q),) * 2).tocsr()
        root = np.argmin(np.abs(q[:, 0] - CX - sd * 0.22) + np.abs(q[:, 1] - 5.0) + np.abs(q[:, 2] + 2.5))
        d = dijkstra(g, directed=False, indices=root)
        step = 0.17
        lev = np.where(np.isfinite(d), d / step, -1).astype(int)
        nodes, tag = [], np.full(len(q), -1)
        for k in range(lev.max() + 1):
            at = np.nonzero(lev == k)[0]
            if not len(at):
                continue
            _, c = connected_components(g[at][:, at], directed=False)
            for u in np.unique(c):
                w = at[c == u]
                if len(w) < 3:
                    continue
                tag[w] = len(nodes)
                mid = (q[w].min(0) + q[w].max(0)) / 2
                nodes.append([mid, float(np.median(np.linalg.norm(q[w] - mid, axis=1))), k, -1])
        E = np.stack([tag[e[:, 0]], tag[e[:, 1]]], 1)
        for a, b in E[(E >= 0).all(1)]:
            if nodes[a][2] > nodes[b][2]:
                a, b = b, a
            if nodes[b][2] == nodes[a][2] + 1:
                nodes[b][3] = a
        kids = {n[3] for n in nodes}
        chains = []
        for t in range(len(nodes)):
            if t in kids:
                continue
            c = [t]
            while nodes[c[-1]][3] >= 0:
                c.append(nodes[c[-1]][3])
            chains.append(c[::-1])
        chains.sort(key=len, reverse=True)
        used, out = set(), []
        for c in chains:
            own = [i for i in c if i not in used]
            if len(own) < 3:
                continue
            c = c[max(0, len(c) - len(own) - 1):]
            used |= set(own)
            out.append((np.array([nodes[i][0] for i in c]), np.array([nodes[i][1] for i in c])))
        return out

    def blossom_antlers(self):
        rg, b = self.rg, self.b_antler
        for sd in (-1, 1):
            sk = self.skeleton(sd)
            beam, rad = sk[0]
            beam = spline(beam, 40)
            rad = np.interp(np.linspace(0, 1, 40), np.linspace(0, 1, len(rad)), rad)
            d = unit(np.gradient(beam, axis=0))
            x = unit(np.cross(d, V(0, 0.2, 1)))
            y = np.cross(d, x)
            def wind(u, turn, off):  # noqa: E306
                i = u * 39
                at = lambda a: np.array([np.interp(i, np.arange(40), a[:, k]) for k in range(3)])  # noqa: E731
                r = float(np.interp(i, np.arange(40), rad)) * 0.85 + off
                return at(beam) + (at(x) * math.cos(turn) + at(y) * math.sin(turn)) * r
            for i, (turns, ph, u0, u1) in enumerate(((2.6, 0.4, 0.02, 0.97), (1.2, 3.4, 0.40, 0.85))):
                path = [wind(u, ph + turns * 2 * math.pi * (u - u0), 0.035) for u in np.linspace(u0, u1, (18, 9)[i])]
                self.twig(f"vine{sd}{i}", path, 0.036, 0.016, ("twig", "withy")[i], b, "Porozem", sides=3)
            self.beams = getattr(self, "beams", {})
            self.beams[sd] = (beam, rad, sk)
            up = V(0, 0.8, 0.45)  # toward the rider's camera and the sky
            for u, s, big in ((0.24, 0.85, 0), (0.50, 1.10, 1), (0.74, 1.35, 1)):
                i = int(u * 39)
                n = unit(up + V(sd * 0.25, 0, 0) - d[i] * (up @ d[i]) * 0.6)
                self.cluster(beam[i] + n * (rad[i] * 0.8 + 0.03), n, s, b, "Porozem", None, big, 2, 2 - (s < 1), leaves=2 + big)
                if u > 0.4:  # and one that looks forward and down, for whoever meets the rider
                    n = unit(V(sd * 0.3, 0.1, -0.9))
                    self.cluster(beam[i + 2] + n * (rad[i] * 0.8 + 0.03), n, s * 0.85, b, "Porozem", None, 1, 1, 0, leaves=1, buds=0)
            for j, (c, r) in enumerate(sk[1:5]):  # the tines: a small spray toward each tip
                k = max(1, int(len(c) * 0.55))
                dd = unit(c[-1] - c[0])
                n = unit(V(sd * 0.2, 0.5, 0.75 if j % 2 == 0 else -0.75) - dd * 0.2)  # (a flower has no back: every other spray looks forward)
                self.cluster(c[k] + n * r[k] * 0.7, n, 0.80 if j % 2 else 0.95, b, "Porozem", None, 1, 0, 1, leaves=1, buds=j % 2)

    def sprays(self):
        """Hanging twigs of blossom from the outer beams, past the rider's shoulders."""
        b = self.b_antler
        for sd in (-1, 1):
            beam, rad, _ = self.beams[sd]
            for i, (u, ln) in enumerate(((0.58, 0.60), (0.76, 0.88))):
                k = int(u * 39)
                p = beam[k] - V(0, rad[k] * 0.7, 0)
                path = np.array([p + V(sd * 0.10 * math.sin(2 * t), -ln * t, 0.10 * math.sin(3 * t + i)) for t in np.linspace(0, 1, 5)])
                self.twig(f"spray{sd}{i}", path, 0.018, 0.009, "withy", b, "Porozem", sides=3)
                for j, t in enumerate((0.30, 0.55, 0.80, 1.0)):
                    c = np.array([np.interp(t, np.linspace(0, 1, 5), path[:, q]) for q in range(3)])
                    sg = 1 if j % 2 else -1
                    if j < 3:
                        self.leaf_at(c, V(0.7 * sg, -0.7, 0.1), V(0, 0.2, sg), 0.30, ("lf_young", "lf_mid")[j % 2], b, "Porozem", wide=0.22)
                    self.bloom(c + V(-0.05 * sg, 0, 0.03), V(-0.3 * sg, 0.1, -1 if j == 2 else 1), (0.135, 0.120, 0.110, 0.085)[j], ("bl_cream", "bl_blush")[(i + j) % 2], b, "Porozem")

    def bower(self):
        """v1b: two boughs that leave the antlers and meet over the rider."""
        b = self.b_antler
        A, B_ = self.beams[-1][0][-4], self.beams[1][0][-4]
        path = spline([A, (A * 3 + B_) / 4 + V(0, 0.45, 0.1), (A + B_) / 2 + V(0, 0.62, 0.1), (A + 3 * B_) / 4 + V(0, 0.45, 0.1), B_], 22)
        self.twig("bower", path, 0.035, 0.035, "birch", b, "Porozem", sides=4)
        for i in range(2, 20, 2):
            self.cluster(path[i], V(0, 0.4 if i % 4 else -0.3, 0.9), 0.95, b, "Porozem", None, 1, 1, 1, leaves=2)

    # ------------------------------------------------------------------------------------------------ front, saddle
    def wreath(self):
        """A garland on the breast collar: willow leaves along it to both sides, blossom at the middle and on the shoulders, bells below."""
        deg = 57.3 / np.linalg.norm(self.yk(0.0, 80)[0] - self.YOKE[0])
        rg = self.rg
        for sd in (-1, 1):
            for i, f0 in enumerate(np.linspace(56, 165, 11)):
                a = math.radians(rg.uniform(26, 42)) * (1 if i % 2 else -1)
                s0 = np.interp(f0, (50, 100, 140, 180), (-0.02, 0.02, 0.10, 0.15)) + rg.uniform(-0.015, 0.015)
                ln = rg.uniform(0.36, 0.44)
                rows = []
                for t, k, lift in ((0, 0.25, 0.0), (0.42, 1.0, 0.030), (1.0, 0.0, 0.012)):
                    rows.append([self.yk(s0 + ln * t * math.sin(a) + ln * 0.25 * k * e * math.cos(a), (f0 + deg * (ln * t * math.cos(a) - ln * 0.25 * k * e * math.sin(a))) * sd,
                                         0.075 + 0.028 * (i % 2) + 0.03 * (f0 > 140) + lift + (0.022 if e == 0 and k > 0.2 else 0))[0] for e in (-1, 0, 1)])
                rows = np.array(rows)
                self.leaf(rows, ("lf_mid", "lf_young", "lf_deep")[i % 3], self.b_yoke, "Wieniec", rows.reshape(-1, 3).mean(0) - self.YOKE[0], "collar")
            for f0, k, big in ((74, 1.0, 1), (124, 0.8, 0)):
                p, n = self.yk(np.interp(f0, (50, 100, 140, 180), (0.0, 0.03, 0.10, 0.14)), f0 * sd, 0.12)
                self.cluster(p, n, k, self.b_yoke, "Wieniec", "collar", big, 1, 1, leaves=0, buds=1)
            for i, f in enumerate((160, 136)):
                q, _ = self.yk(np.interp(f, (114, 125, 150, 180), (-0.30, -0.27, -0.13, -0.07)), f * sd, 0.055)
                self.bell(f"bbell{sd}{i}", q, V(0, -1, 0), (0.058, 0.050, 0.055)[i], self.b_yoke, "Dzwonki")
                self.note(self.st.pieces[-1], "collar", q)
        #  the hide's two ends meet in the middle of the breast: a plait of withies over the seam, the blossom sits on it
        P0, N = self.yk(np.array([-0.06, 0.05, 0.16, 0.28, 0.40])[:, None], np.array([171.5, 180, 188.5])[None], 0.062)
        self.note(self.st.plate("keeper", P0, "hide", "rein", self.b_yoke, "Wieniec", N, thick=0.05, sides="tblr", dens=1.4), "collar")
        p = V(CX, 2.93, -2.720)
        self.cluster(p, V(0, -0.10, -1), 1.05, self.b_yoke, "Wieniec", "collar", 1, 2, 1, leaves=3, buds=1, spread=0.85)

    def brow(self):
        """A circlet of birch twig over the brow with a spray of blossom."""
        s = np.linspace(-62, 62, 9)
        path = [self.fc(0.86 - 0.10 * abs(f / 62) ** 2, f, 0.045)[0] for f in s]
        self.twig("circlet", path, 0.026, 0.026, "birch", self.b_head, "Czolo", sides=4)
        for f, v in ((-46, 1), (-24, -1), (24, 1), (46, -1)):
            p, n = self.fc(0.83, f, 0.05)
            self.leaf_at(p, V(np.sign(f) * 0.5, -0.5 * v, -0.5) + 0.1 * n, n, 0.26, ("lf_young", "lf_mid")[v > 0], self.b_head, "Czolo")
        p, n = self.fc(0.84, 0, 0.07)
        self.cluster(p, n, 0.85, self.b_head, "Czolo", None, 1, 1, 1, leaves=1, buds=1)

    def saddle_growth(self):
        """The saddle's frame is alive: twigs leave the birch of the rear bow, leaves and a flower at its feet; nothing on its crown, where capes hang."""
        b = self.b_saddle
        for sd in (-1, 1):
            i = -1 if sd > 0 else 0
            foot, top = self.cantle_base[i], self.cantle_top[i]
            p = foot * 0.45 + top * 0.55 + V(sd * 0.05, 0, 0)
            self.leaf_at(p, V(sd * 0.7, 0.35, -0.55), V(sd * 0.6, 0.6, 0.5), 0.26, "lf_young", b, "Siodlo")
            self.leaf_at(p, V(sd * 0.7, -0.45, -0.35), V(sd * 0.7, 0.4, 0.5), 0.24, "lf_mid", b, "Siodlo")
            self.bloom(p + V(sd * 0.05, 0.02, 0.03), V(sd * 0.8, 0.4, 0.5), 0.115, "bl_cream", b, "Siodlo")
            self.budling(p + V(sd * 0.03, 0.06, 0.02), V(sd * 0.4, 0.8, 0.2), 0.045, b, "Siodlo")

    def reins(self):
        for sd in (-1, 1):
            path = spline([V(CX + sd * 0.27, 4.36, -2.74), V(CX + sd * 0.50, 4.22, -2.52), V(CX + sd * 0.74, 4.02, -2.12), V(CX + sd * 0.74, 3.98, -1.80), V(CX + sd * 0.62, 4.10, -1.45), V(CX + sd * 0.48, 4.28, -1.16), V(CX + sd * 0.30, 4.40, -0.98)], 12)
            s = np.linspace(0, 1, 12)

            def bind(pos, path=path, s=s):
                k = s[np.argmin(((pos[:, None] - path[None]) ** 2).sum(2), 1)][:, None]
                k = smooth(0.05, 0.85, k)
                return self.b_head(pos) * (1 - k) + self.b_saddle(pos) * k
            bind.keep = self.croup_top
            self.st.tube(f"rein{sd}", path, 0.036, "wood", "rein", bind, "Wodze", sides=4, share="rein", dens=0.9)

    # ------------------------------------------------------------------------------------------------ fit
    def fitted(self, baked, frames):
        """Leaves go with the cloth under them point by point, flowers, twigs' ends and bells whole: each takes the host's finished weights and lift."""
        names = [p.name for p in self.st.pieces]
        start = self.start
        for i, p in enumerate(self.st.pieces):
            host = getattr(p, "host", None)
            if not host:
                continue
            col = np.nonzero(baked.piece == names.index(host))[0]
            own = np.nonzero(baked.piece == i)[0]
            at = start[own] if p.at is None else np.repeat(p.at[None], len(own), 0)
            d = np.linalg.norm(at[:, None] - start[col][None], axis=2)
            near = np.argsort(d, 1)[:, :6]
            k = 1 / np.maximum(np.take_along_axis(d, near, 1), 0.02) ** 2
            k = (k / k.sum(1, keepdims=True))[..., None]
            w = (baked.W[col][near] * k).sum(1)
            np.put_along_axis(w, np.argsort(-w, 1)[:, 4:], 0, 1)
            baked.W[own] = w / w.sum(1, keepdims=True)
            baked.rest[own] = start[own] + ((baked.rest[col] - start[col])[near] * k).sum(1)
        L.set_points(baked.ob, baked.rest)

    def signature(self):
        self.mantle()
        self.foliage()
        self.hem()
        self.blossom_antlers()
        self.bower() if self.variant == "v1b" else self.sprays()
        self.wreath()
        self.brow()
        self.bridle()
        self.reins()

    def build(self):
        st = super().build()
        self.saddle_growth()
        for p in st.pieces:
            if p.style in ("stirrup", "tread", "nail", "bell", "buckle"):
                p.slot = "bronze"
            elif p.style in ("cantle", "pommel", "bowrim"):
                p.slot = "wood"
            elif p.slot in ("hide", "night"):
                p.slot = "tack"
        return st


for _s, _p in (("mossy", (0.93, 0.0, 0.0, 0.0)), ("leafy", (0.62, 0.0, 0.0, 0.0)), ("petal", (0.74, 0.0, 0.0, 0.0)), ("bark", (0.82, 0.0, 0.0, 0.0)), ("wood", (0.72, 0.0, 0.0, 0.0)),
               ("tack", (0.64, 0.0, 0.0, 0.0)), ("dew", (0.12, 0.0, 0.0, 0.0)), ("bronze", (0.42, 0.80, 0.0, 0.0))):
    if _s not in K.SLOTS:
        K.SLOTS.append(_s)
    K.SLOT_PROPS[_s] = _p

NOT_WORN = ("Porozem", "Dzwonki", "Rosa", "Strzemiona", "Czolo", "Wodze", "Galazki", "Kwiaty", "Liscie", "Wieniec")
CLOSE = [("kwitnace poroze", 170, 18, (0.14, 5.9, -1.5), 4.6), ("plaszcz z lisci", 148, 24, (0.3, 2.8, 1.5), 3.6), ("galaz na tybince: od zimy do wiosny", 90, 6, (1.0, 3.1, 0.0), 2.2),
         ("rabek: szron, rosa, dzwonki", 112, 6, (1.2, 1.7, 1.9), 2.0), ("wieniec na piersi", 8, 4, (0.14, 3.0, -2.4), 2.4), ("czolo", 28, 14, (0.14, 5.0, -2.8), 2.2),
         ("tylny lek: wiklina w brzozie", 172, 34, (0.14, 3.9, 1.0), 2.2), ("jablon na porozu z przodu", 20, 6, (1.4, 5.9, -1.7), 2.4)]

if __name__ == "__main__":
    J.run(SpringStag, styles, "gear_mountskin_spring", "Rzad Pierwszej Wiosny", "art/mounts/gear/gear_mountskin_spring.glb", "v2", close=CLOSE, not_worn=NOT_WORN,
          hangs=("Porozem", "Wodze"), beside="przy plaszczu z lisci")
