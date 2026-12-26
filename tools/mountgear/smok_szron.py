"""Szronowy Smok (postac.smok_szron, mountskin_s1_frost): the Frost Warden's mount from a frozen keep. Signature: one great caparison, navy so dark
that it is almost black, frozen stiff as it hung: a bell over both haunches that runs on as a train down the tail, one closed shape with a broad crust of
hoarfrost round its whole hem and thick icicles under it. Up close: frost ferns that grow in from the hem, a deep fur edge round the saddle, a near-black
steel chanfron chased with fir branches in silver, and over brow and nape a crest of clear ice blades that curls forward like a wave caught by the frost.

  MG_LIBS=<scipy folder> LUNE=<lune> python -I smok_szron.py --out DIR [--only raw,quick | measure | ...] [--fast]

The base is smok_baza.py; `low` / `girth_at` and the fit come from smok_obsydian.py. The caparison is one grid (`drape`): over the back it lies on the
hide, past the widest place of the body it falls plumb and flares, so the legs swing inside it. The crust and the icicles are pieces of their own that
follow the cloth point by point after the fit (`follow`). Nothing glows."""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lux as L  # noqa: E402,I001
import numpy as np  # noqa: E402
from lux import V, unit, smooth  # noqa: E402
import smok_baza as B  # noqa: E402
from smok_baza import CX, K, P, lay_grain, leather  # noqa: E402
from smok_obsydian import FLAP, ObsidianDrake, tag  # noqa: E402

NAVY, NAVY_L, NAVY_D = "#111A2E", "#293A5E", "#0A0F1B"
STEEL, STEEL_L, SILVER = "#191E27", "#465162", "#A9B7C4"
RIME = ("#6C879C", "#A3BCCD", "#BDCFDB", "#CFDDE6")  # shade .. crest of the hoarfrost (whiter burns out in the sun of the game)
ICE = ("#0D2331", "#2F566B", "#79A0B3", "#B0CAD6", "#D3E1E8")  # the core of a blade .. its edge
for _s, _p in (("frozen", (0.80, 0.0, 0.0, 0.0)), ("rime", (0.86, 0.0, 0.0, 0.0)), ("clear", (0.16, 0.0, 0.0, 0.0)), ("fur", (0.94, 0.0, 0.0, 0.0))):
    if _s not in K.SLOTS:
        K.SLOTS.append(_s)
    K.SLOT_PROPS[_s] = _p


# ---------------------------------------------------------------------------------------------------------- painters
def noise(cv, size, seed):
    return P.value_noise(cv.h, cv.w, max(3, cv.ppu * size), np.random.default_rng(seed))


def ramp(cv, t, cols):
    c = np.array([P.hexf(h) for h in cols])
    s = np.linspace(0, 1, len(cols))
    cv.img = np.stack([np.interp(t, s, c[:, j]) for j in range(3)], -1).astype(np.float32)


def sprig(d, p, a, ln, w, q, bend=0.0, n=9, twig=0.40, fill=255):
    """A fir branch drawn with PIL: a stem from p (studs) along the angle a, twigs at 50 degrees to both sides, shorter toward the tip. `q` = pixels a stud."""
    p = np.array(p, float)
    line = lambda a_, b_, w_: d.line([tuple(a_ * q), tuple(b_ * q)], fill=fill, width=max(1, int(round(w_ * q))))  # noqa: E731
    for i in range(n):
        e = p + V(math.cos(a), math.sin(a)) * ln / n
        line(p, e, w * (1.2 - 0.7 * i / n))
        t = ln * twig * (1 - 0.85 * i / n) * (0.6 if i == 0 else 1)
        for sd in (-1, 1):
            b = a + sd * 0.87
            line(p, p + V(math.cos(b), math.sin(b)) * t, w * (0.9 - 0.4 * i / n))
        p, a = e, a + bend / n


def canvas(cv, draw, zoom=2):
    """`draw(d, q)` on a mask in studs: x = su + W / 2, y = sv; back as 0..1 over the canvas."""
    from PIL import Image, ImageDraw
    q = cv.ppu * zoom
    im = Image.new("L", (int(cv.W * q) + 2, int(cv.H * q) + 2), 0)
    draw(ImageDraw.Draw(im), q)
    from scipy.ndimage import map_coordinates
    a = K.blur(np.asarray(im, np.float32) / 255, zoom * 0.45)
    return map_coordinates(a, [cv.sv * q, (cv.su + cv.W / 2) * q], order=1, mode="constant")


CLOTH = {}  # piece -> its grid as (su, sv, studs from the hem, fold, place along the hem), and the hem's points with the way in


def bough(d, p, a, ln, w, q, bend, n=8):
    """A large branch of frost made to be read from 35 studs: a thick stem, few long twigs, each with its own short needles."""
    p = np.array(p, float)
    for i in range(n):
        e = p + V(math.cos(a), math.sin(a)) * ln / n
        d.line([tuple(p * q), tuple(e * q)], fill=255, width=max(1, int(round(w * (1.25 - 0.85 * i / n) * q))))
        if i:
            t = ln * 0.36 * (1 - 0.80 * i / n)
            for sd in (-1, 1):
                sprig(d, p, a + sd * 0.80, t * (1.0 if (i + sd) % 3 else 0.72), w * 0.52 * (1.1 - 0.5 * i / n), q, -sd * 0.35, 5, 0.34)
        p, a = e, a + bend / n
    sprig(d, p, a, ln * 0.12, w * 0.4, q, 0, 4, 0.5)


# the three large branches of the caparison: station of the hem they start from (0 the tip .. 35 the front), side, turn from the way in, length, bend
BOUGHS = {"kapa": ((27, 0, 0.02, 2.05, 0.60), (18, 1, 0.50, 1.55, 0.50), (10, 0, 0.62, 1.20, 0.40))}


def lay_frozen(name, sprigs=0.62):
    """Heavy cloth soaked and frozen: almost black in the hollows of its folds, a cold light on their backs, a small woven fir over the field, and frost ferns
    that grow in from the hem as on a window."""
    def f(cv):
        from scipy.interpolate import griddata
        g, hem = CLOTH[name]
        dist, fold = (griddata((g[0], g[1]), k, (cv.su, cv.sv), method="linear", fill_value=v) for k, v in ((g[2], 0.0), (g[3], 0.0)))
        n, m = noise(cv, 0.22, 3), noise(cv, 0.03, 4)
        cv.img = np.broadcast_to(P.hexf(NAVY), cv.img.shape).astype(np.float32).copy()
        cv.img = L.mix(cv.img, NAVY_L, np.clip(0.16 + 1.3 * fold ** 3 + 0.40 * fold + 0.12 * n, 0, 1))
        cv.img = L.mix(cv.img, NAVY_D, np.clip(-1.5 * fold, 0, 0.9))

        def field(d, q):
            step = 0.34
            for j in range(int(cv.H / step) + 2):
                for i in range(int(cv.W / step) + 2):
                    sprig(d, ((i + 0.5 * (j % 2)) * step, j * step - 0.09), math.pi / 2, 0.19, 0.012, q, n=5, twig=0.42)
        w = canvas(cv, field)
        cv.img = L.mix(cv.img, "#33456A", w * 0.42 * smooth(0.25, 0.6, dist))
        r = np.random.default_rng(17)

        def ferns(d, q):
            for k, (x, y, dx, dy) in enumerate(hem):
                for _ in range(2):
                    a = math.atan2(dy, dx) + r.uniform(-0.45, 0.45)
                    o = r.uniform(-0.06, 0.06, 2)
                    sprig(d, (x + cv.W / 2 + o[0], y + o[1]), a, r.uniform(0.35, 1.0) * sprigs * (0.75 if k % 3 else 1.15), 0.017, q, r.uniform(-0.7, 0.7), 9, 0.36)
        fern = canvas(cv, ferns)
        cv.img = L.mix(cv.img, "#8FAABD", np.clip(fern, 0, 1) * np.clip(1.0 - dist / (sprigs * 1.5), 0.12, 0.85))
        big = 0.0
        if name in BOUGHS:
            def boughs(d, q):
                for j, sd, turn, ln, bend in BOUGHS[name]:
                    x, y, dx, dy = hem[2 * j + sd]
                    k = 1 if sd == 0 else -1  # (both turn up toward the saddle)
                    bough(d, (x + cv.W / 2, y), math.atan2(dy, dx) + k * turn, ln, 0.062, q, -k * bend)
            big = np.clip(canvas(cv, boughs), 0, 1)
            cv.img = L.mix(cv.img, RIME[0], np.clip(K.blur(big, cv.ppu * 0.07) * 1.1, 0, 1) * np.clip(0.42 + 0.25 * n, 0, 1))  # (a breath of hoar round them)
            cv.img = L.mix(cv.img, RIME[1], big * np.clip(0.86 + 0.14 * m, 0, 1))
        cv.img = L.mix(cv.img, RIME[1], smooth(0.42, 0.14, dist * 0.62 / sprigs + 0.10 * n + 0.06 * m) * 0.80)
        # past the crust the hoar breaks up into flecks, thinner and thinner
        c = noise(cv, 0.055, 14)
        cv.img = L.mix(cv.img, RIME[2], smooth(0.10, 0.45, 0.55 * c + 0.45 * n + 0.25 * m + 0.35 - (dist - 0.45 * sprigs) / (0.62 * sprigs)) * 0.85)
        cv.img = L.mix(cv.img, RIME[0], smooth(0.55, 1.0, m + 0.5 * n) * 0.18)  # (hoar dust on the nap)
        cv.hgt = 0.6 * fern + 0.06 * m + 0.12 * w + 0.7 * big
    return f


def lay_rime_dust():
    """The inner side of the cloth: plain dark felt with a breath of hoar."""
    def f(cv):
        cv.img = L.mix(cv.img, RIME[0], smooth(0.3, 1.0, noise(cv, 0.05, 6)) * 0.14)
    return f


def lay_rime(seed=1, scatter=False):
    """A crust of hoarfrost: grains and short needles, blue in its hollows, never pure white. V 0 the ragged upper edge .. 1 the lip underneath."""
    def f(cv):
        n, m, k = noise(cv, 0.10, seed), noise(cv, 0.030, seed + 1), noise(cv, 0.013, seed + 2)
        t = 0.62 + 0.13 * n + 0.10 * m + 0.10 * k + 0.22 * np.exp(-((cv.V - 0.40) / 0.22) ** 2) - 0.36 * smooth(0.62, 0.95, cv.V) - 0.10 * smooth(0.2, 0.0, cv.V)
        ramp(cv, np.clip(t, 0, 1), RIME)
        cv.hgt = 0.16 * n + 0.12 * m + 0.16 * k
        if scatter:  # its upper edge comes apart into flecks and the cloth shows between them
            c, big = noise(cv, 0.055, seed + 5), noise(cv, 0.16, seed + 6)
            bare = smooth(0.05, -0.07, cv.V - 0.07 + 0.10 * c + 0.12 * big)
            cv.img = L.mix(cv.img, "#5A7082", bare * 0.9)
            cv.hgt = cv.hgt * (1 - bare) + 0.5 * (1 - bare)
    return f


def lay_ice(seed=1, facets=6, foot=0.12, pale=0.0):
    """Clear ice: a dark core down the middle of every face, paler as it thins toward its edges and its tip, one or two flaws inside, a thin lit line on each bevel."""
    def f(cv):
        r = np.random.default_rng(seed + 70)
        x = cv.U * facets
        k = np.floor(x).astype(int) % facets
        u = np.abs(x - np.floor(x) - 0.5) * 2
        n, m = noise(cv, 0.09, seed), noise(cv, 0.025, seed + 1)
        tone = r.permutation(np.linspace(-1, 1, facets))[k]
        t = 0.04 + 0.42 * cv.V ** 1.5 + 0.34 * u ** 2.2 + 0.15 * tone + 0.06 * n + pale * (0.35 + 0.65 * smooth(0.2, 0.8, cv.V))
        for i in range(facets):
            for _ in range(2):
                a, c = r.uniform(-1.4, 1.4), r.uniform(0.15, 0.85)
                d = cv.V + a * (x - np.floor(x) - 0.5) * 0.25 - c
                t = t + (k == i) * 0.16 * np.where(d > 0, np.exp(-d / 0.14), 0) * r.choice((-1, 1)) + (k == i) * 0.22 * np.exp(-(d / 0.010) ** 2) * np.clip(0.5 + m, 0, 1)
        t = np.maximum(t, 0.80 * smooth(0.80, 0.97, u))
        ramp(cv, np.clip(t, 0, 1), ICE)
        cv.img = L.mix(cv.img, RIME[2], smooth(foot, foot * 0.3, cv.V + 0.05 * n + 0.04 * m) * 0.85)
        cv.hgt = 0.3 * m * smooth(foot, 0, cv.V)
        tag(cv, "clear", smooth(foot * 0.6, foot * 1.4, cv.V))
    return f


def lay_fur(seed=1, along="v"):
    """Deep winter fur: V 0 the skin .. 1 the tips; long strands in clumps, blue-grey underneath, only the tips pale."""
    def f(cv):
        n = noise(cv, 0.12, seed)
        a, b = (cv.U, cv.V) if along == "v" else (cv.V, cv.U)
        w = (cv.W if along == "v" else cv.H)
        s = np.zeros(cv.U.shape)
        r = np.random.default_rng(seed + 5)
        for per, k in ((0.085, 0.5), (0.034, 0.32), (0.016, 0.22)):
            ph = a * w / per + 0.5 * n + r.uniform(0, 9) + 0.5 * np.sin(b * 5 + 3 * n)
            c = np.floor(ph)
            h = np.modf(np.abs(np.sin(c * 91.7 + seed) * 4375.5))[0]
            s = s + k * (np.sin(np.pi * (ph - c)) ** 0.8 * (0.5 + 0.9 * h) - 0.55)
        t = np.clip(0.18 + 0.72 * b + 0.55 * s * (0.5 + 0.5 * b), 0, 1)
        ramp(cv, t, ("#33424F", "#64788A", "#A0B1BE", "#CDD9E1"))
        cv.hgt = 1.2 * s
    return f


def lay_steel(seed=1, ferns=(), line=0.055, rim=True):
    """Near-black steel, beaten and cold: a dull blue sheen, a pale worn edge, fir branches chased in silver (`ferns`: x, y in fractions, angle, length, bend)."""
    def f(cv):
        n, m = noise(cv, 0.14, seed), noise(cv, 0.035, seed + 1)
        cv.img = (np.broadcast_to(P.hexf(STEEL), cv.img.shape) * (1 + 0.25 * n + 0.12 * m)[..., None]).astype(np.float32)
        cv.img = L.mix(cv.img, STEEL_L, 0.45 * smooth(0.2, 0.9, n + 0.3 * m))
        d = np.minimum(cv.sv, cv.H - cv.sv) if cv.closed else np.minimum(np.minimum(cv.sv, cv.H - cv.sv), cv.edge)
        if rim:
            cv.img = L.mix(cv.img, SILVER, smooth(0.075, 0.050, d + 0.012 * m) * 0.78)
            cv.mul(1 - 0.75 * np.exp(-((d - 0.092) / 0.012) ** 2))
            tag(cv, "steel", 1.0)
        if ferns:
            w = canvas(cv, lambda dr, q: [sprig(dr, (x * cv.W, y * cv.H), a, ln, 0.017, q, bend, 10, 0.34) for x, y, a, ln, bend in ferns])
            near = np.clip(K.blur(w, cv.ppu * 0.012) * 2.0, 0, 1) * (1 - w)
            cv.mul(1 - 0.6 * near)
            cv.img = L.mix(cv.img, SILVER, w * 0.95)
            cv.hgt = cv.hgt + 0.8 * w
        cv.hgt = cv.hgt + 0.3 * n
        tag(cv, "steel", 1.0)
    return f


def lay_hoar(width=0.10, sides="b", seed=9, k=0.9):
    """Rime that creeps in from the edges of a cold plate."""
    def f(cv):
        n, m = noise(cv, 0.07, seed), noise(cv, 0.018, seed + 1)
        d = np.min([x for s, x in (("b", cv.sv), ("t", cv.H - cv.sv), ("l", cv.edge)) if s in sides], axis=0)
        x = d / (width * (1 + 0.55 * n)) + 0.35 * m
        on = smooth(1.15, 0.55, x)
        cv.img = L.mix(cv.img, RIME[1], smooth(2.2, 0.9, x) * 0.30 * k)
        cv.img = L.mix(cv.img, RIME[2], on * k)
        cv.hgt = cv.hgt + 0.9 * on * (0.7 + 0.5 * m)
        tag(cv, "hoar", on * k)
    return f


def plain(col, layers, **kw):
    return dict(kind="cloth", col=col, weave=0.0, mottle=0.0, fold_amount=0.0, edge_light=0.0, layers=list(layers), **kw)


def metal(seed, col=STEEL_L, **kw):
    """Plain cold steel of the fittings, a shade lighter than the plates."""
    def f(cv):
        n = noise(cv, 0.06, seed)
        cv.img = (np.broadcast_to(P.hexf(col), cv.img.shape) * (0.95 + 0.25 * n)[..., None]).astype(np.float32)
        cv.img = L.mix(cv.img, SILVER, np.exp(-((cv.V - 0.60) / 0.14) ** 2) * np.clip(0.45 + 0.4 * n, 0, 0.8))
        tag(cv, "steel", 1.0)
    return plain(col, [f])


def lay_flap(sd):
    """Tooled into the flap: one long fir branch, lying level as the world sees it, let in with silver."""
    def f(cv):
        from PIL import Image, ImageDraw
        from scipy.interpolate import griddata
        from scipy.ndimage import map_coordinates
        su, sv, z, y = FLAP[sd]
        zz, yy = (griddata((su, sv), k, (cv.su, cv.sv), method="linear", fill_value=-9.0) for k in (z, y))
        q = 500
        im = Image.new("L", (q, q), 0)
        d = ImageDraw.Draw(im)
        for x, y0, a, ln, b in ((0.08, 0.52, 0.10, 0.80, -0.30), (0.20, 0.46, -0.55, 0.36, 0.3), (0.24, 0.60, 0.62, 0.40, -0.4)):
            sprig(d, (x, y0), a, ln, 0.020, q, b, 11, 0.24)
        w = map_coordinates(K.blur(np.asarray(im, np.float32) / 255, 1.2), [(3.50 - yy) / 0.62 * q, (zz + 0.02) / 0.62 * q], order=1, mode="constant")
        near = np.clip(K.blur(w, cv.ppu * 0.012) * 2, 0, 1) * (1 - w)
        cv.mul(1 - 0.6 * near)
        cv.img = L.mix(cv.img, SILVER, w * 0.85)
        cv.hgt = cv.hgt + 0.8 * w
        tag(cv, "steel", w * 0.7)
    return f


def styles():
    st = B.base_styles(hide="#1C1F27", hide_d="#12141A", hide_l="#282D38", rub="#5A6472", metal="#39424F", stitch="#7F8D9C")
    for k in ("stirrup", "nail"):
        st[k] = metal(30 + len(k), "#465060")
    st["tread"] = metal(42, "#2B323C")
    up = math.pi / 2
    st["cantle"] = plain(STEEL, [lay_steel(5, ((0.5, 0.10, up, 0.44, 0), (0.47, 0.12, up + 0.75, 0.46, -0.5), (0.53, 0.12, up - 0.75, 0.46, 0.5), (0.40, 0.14, math.pi - 0.25, 0.55, -0.5), (0.60, 0.14, 0.25, 0.55, 0.5))), lay_hoar(0.09, "t")])
    st["pommel"] = plain(STEEL, [lay_steel(6), lay_hoar(0.06, "t")])
    st["bowrim"] = plain("#8093A2", [lay_rime(12)])
    st["seatrim"] = leather("#39414E", 6, layers=[], stitch=False, rub=0.55, rub_col="#7F8D9C")
    for sd in (-1, 1):
        st["flap%d" % sd] = leather("#1D212A", 3, layers=[lay_grain(k=0.16, col="#5A6472"), lay_flap(sd), L.lay_stitches((0.075,), seed=4, col="#7F8D9C")], stitch=False, rub=0.30, rub_col="#5A6472")
    st["kapa"] = plain(NAVY, [lay_frozen("kapa")])
    st["lining"] = plain("#0A0F1B", [lay_rime_dust()])
    st["peytral"] = plain(NAVY, [lay_frozen("peytral", 0.36)])
    st["rim"] = plain(RIME[2], [lay_rime(21, True)])
    st["rimp"] = plain(RIME[2], [lay_rime(24, True)])
    for k in range(3):
        st["icicle%d" % k] = plain(ICE[2], [lay_ice(40 + k, 5, 0.20, 0.18)])
        st["blade%d" % k] = plain(ICE[2], [lay_ice(50 + k, 6, 0.10, 0.16)])
        st["lock%d" % k] = plain("#C8D4DC", [lay_fur(60 + k)])
    st["fur"] = plain("#C8D4DC", [lay_fur(66)])
    st["furside"] = plain("#C8D4DC", [lay_fur(67)])
    st["front"] = plain(STEEL, [lay_steel(7, ((0.5, 0.06, up, 0.62, 0), (0.45, 0.42, up + 0.62, 0.40, -0.5), (0.55, 0.42, up - 0.62, 0.40, 0.5))), lay_hoar(0.07, "t", 8)])
    st["nape"] = plain(STEEL, [lay_steel(8, ((0.40, 0.45, math.pi, 0.34, 0.3), (0.60, 0.45, 0.0, 0.34, -0.3)))])
    for k in range(2):
        st["lame%d" % k] = plain(STEEL, [lay_steel(9 + k, ((0.5, 0.16, up, 0.46, 0), (0.5, 0.20, up + 0.85, 0.40, -0.4), (0.5, 0.20, up - 0.85, 0.40, 0.4))), lay_hoar(0.08, "b", 10 + k)])
    st["cuff"] = plain(STEEL, [lay_steel(11), lay_hoar(0.07, "t", 13)])
    st["hornring"] = metal(47, "#465060")
    return st


# ---------------------------------------------------------------------------------------------------------- the set
class FrostDrake(ObsidianDrake):
    FIRM = ("inner", "rim", "ici", "blade", "lock")

    def __init__(self, variant):
        super().__init__(variant)
        self.variant, self.count, self.led = variant, 0, []

    # ------------------------------------------------------------------------------------------------ the caparison
    # along the spine (s): half its width at the hem, the height of the hem. It is a bell over the haunches, draws in behind them and runs on as a train
    WIDE = (-0.12, 0.3, 0.7, 1.0, 1.35, 1.7, 2.2, 2.8, 3.15, 3.42), (1.20, 1.36, 1.42, 1.34, 1.17, 0.99, 0.80, 0.63, 0.43, 0.12)
    HEM = (-0.12, 0.3, 0.7, 1.0, 1.35, 1.7, 2.2, 2.8, 3.15, 3.42), (2.30, 2.12, 2.04, 2.05, 2.12, 2.12, 1.90, 1.44, 1.10, 0.88)
    END = 3.42
    ROWS, SIDE = 36, 8
    FOLDS = 6.0

    @staticmethod
    def under_cape(s, x):
        """1 where Wladca Nocy's cape lies on the very hide: only thin cloth has room there."""
        return smooth(0.70, 0.88, s) * smooth(1.74, 1.56, s) * smooth(0.55, 0.32, np.abs(x))

    def drape(self):
        """The cloth as a grid (stations along the spine, places across): the points, how far each hangs free (0 on the back .. 1 the hem), its fold."""
        from scipy.ndimage import gaussian_filter1d
        S = np.linspace(-0.12, self.END, self.ROWS)
        F = np.linspace(0, 125, 51)
        hull = {}
        for sd in (-1, 1):
            hull[sd] = []
            for s in S:
                c = max(s, 0.0)
                off = 0.105 - 0.105 * smooth(0.62, 0.40, s) * smooth(66, 40, F) - 0.050 * self.under_cape(s, 0.3) * smooth(70, 30, F)
                q = self.tl(c, F * sd, off - self.low(np.full(51, c), F * sd) * smooth(80, 45, F) * smooth(-0.05, 0.1, s))[0]
                q[:, 2] += min(s, 0)
                q[:, 0] = (q[:, 0] - CX) * sd
                hull[sd].append(q)
            hull[sd] = np.array(hull[sd])
        both = np.maximum(hull[-1][..., 0], hull[1][..., 0])  # (the drake stands in a stride: the bell hangs alike on both sides)
        na, nb, lines = self.SIDE // 2, self.SIDE - self.SIDE // 2, {}
        part = lambda pts, k: np.stack([np.interp(np.linspace(0, 1, k + 1), np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]) / np.linalg.norm(np.diff(pts, axis=0), axis=1).sum(), pts[:, j]) for j in range(3)], 1)  # noqa: E731
        leave = np.interp(S, (0, 0.9, 1.5, 2.2), (84, 80, 62, 56))  # the angle at which it leaves the body and falls free
        mean = gaussian_filter1d((hull[-1] + hull[1]) / 2, 1.6, axis=0, mode="nearest")
        for sd in (-1, 1):
            g = []
            for k, s in enumerate(S):
                n = int(np.searchsorted(F, leave[k]))
                top = np.vstack([hull[sd][k][:n], [[np.interp(leave[k], F, mean[k][:, c]) for c in range(3)]]])
                top[-1, 0] = max(top[-1, 0], np.interp(leave[k], F, both[k]) - 0.02)
                t = np.linspace(0, 1, 24)
                y0, x0, hem = top[-1, 1], top[-1, 0], np.interp(s, *self.HEM)
                y = y0 + (hem - y0) * t
                body = np.interp(-y, -np.minimum.accumulate(mean[k][:, 1]), gaussian_filter1d(both, 1.0, axis=0)[k])
                x = np.maximum(x0 + (np.interp(s, *self.WIDE) - x0) * (1 - (1 - t) ** 1.8), np.minimum(body + 0.02, x0 + 0.12))
                g.append(np.vstack([part(top, na), part(np.stack([x, y, np.full(24, top[-1, 2])], 1), nb)[1:]]))
            g = np.array(g)
            soft = gaussian_filter1d(g, 1.6, axis=0, mode="nearest")
            g[:, na:] = soft[:, na:]
            lines[sd] = g
        hang = np.concatenate([np.zeros(na + 1), np.linspace(0, 1, nb + 1)[1:]])[None]
        q = np.arange(self.ROWS)
        u = q / (self.ROWS - 1)
        fold = np.cos((u + 0.055 * np.sin(u * 9.5 + 0.6)) * self.FOLDS * 2 * math.pi) * (0.80 + 0.35 * np.sin(u * 23))  # (no two folds of one width)
        fold = np.sign(fold) * np.abs(fold) ** 0.8
        deep = np.interp(S, (-0.12, 0.2, 1.3, 1.9, 3.0, 3.42), (0.04, 0.085, 0.085, 0.07, 0.04, 0.0))
        for sd in (-1, 1):
            g = lines[sd].copy()
            way = unit(np.gradient(g[:, -1], axis=0))
            out = unit(np.stack([np.abs(way[:, 2]), 0 * S, -way[:, 0]], 1) + V(0.25, 0, 0))  # across the hem, level
            k = hang ** 1.3 * (fold * deep)[:, None]
            g += out[:, None] * k[..., None]
            g[..., 1] -= hang ** 2 * (0.045 * fold * smooth(3.4, 2.6, S))[:, None]
            g[..., 0] = CX * smooth(2.6, 1.2, S)[:, None] + g[..., 0] * sd
            lines[sd] = g
        sect = np.concatenate([lines[-1][:, :0:-1], (lines[-1][:, :1] + lines[1][:, :1]) / 2, lines[1][:, 1:]], 1)
        H = np.concatenate([hang[:, :0:-1], hang], 1)
        return S, sect, np.repeat(H, self.ROWS, 0), fold[:, None] * (0.50 + 0.50 * H)

    def held(self, pts, weights):
        """A binding by the nearest of `pts`."""
        from scipy.spatial import cKDTree
        t = cKDTree(pts.reshape(-1, 3))
        w = weights.reshape(-1, weights.shape[-1])

        def f(pos):
            d, i = t.query(np.asarray(pos, float), 3)
            k = 1 / (d + 1e-3) ** 2
            q = (w[i] * k[..., None]).sum(1) / k.sum(1, keepdims=True)
            low = np.argsort(-q, 1)[:, 4:]
            np.put_along_axis(q, low, 0, 1)
            return q / q.sum(1, keepdims=True)
        return f

    LEG = 0.80  # how much of a haunch's swing the hem beside it takes

    def caparison(self):
        st = self.st
        S, G0, H, fold = self.drape()
        if self.variant == "v1b":  # the bell alone, the tail bare
            k = S < 1.75
            S, G0, H, fold = S[k], G0[k], H[k], fold[k]
        N = L.grid_normals(G0, V(0, 1, 0))
        mid = np.stack([np.full(len(S), CX), G0[:, self.SIDE, 1] - 0.7, G0[:, self.SIDE, 2] - 0.3], 1)
        N = N * np.sign((N * (G0 - mid[:, None])).sum(-1, keepdims=True))
        back = L.surface_bind(st, self.back | self.croup_skin, 120)
        skin = L.surface_bind(st, self.croup_skin, 50)
        tail = L.surface_bind(st, self.back, 60)
        flat = G0.reshape(-1, 3)
        R, C = G0.shape[:2]
        w0, w1 = back(flat).reshape(R, C, -1), skin(flat).reshape(R, C, -1)
        w2 = np.repeat(tail(G0[:, self.SIDE]).reshape(R, 1, -1), C, 1)
        t = smooth(1.15, 1.7, S)[:, None, None]
        k = (H ** 0.8 * self.LEG)[..., None]
        W = (w0 * (1 - k) + w1 * k) * (1 - t) + w2 * t
        order = slice(None, None, -1)  # row 0 = the tip of the train
        P0, N, W, H1 = G0[order], N[order], W[order], H[order]
        b = self.held(P0, W)
        p = st.plate("kapa", P0, "frozen", "kapa", b, "Kapa", N, thick=0.03, sides="blr", dens=0.92)
        p.tube_path = [L.vec(q) for q in mid]
        p.soft = True
        wide = self.drift(2 * R, 5)  # along the crust: the front of one side .. the tip .. the front of the other
        self.hemmed(p, "kapa", P0, N, fold[order], (1, 1), b, 0.32 * (1 - np.stack([wide[R - 1::-1], wide[R:]], 1)))
        # its inner side where it hangs free: the game draws one side of a mesh, and a low camera looks in under the hem
        for sd in (-1, 1):
            edge = P0[:, :5] if sd < 0 else P0[:, :-6:-1]
            n = N[:, :5] if sd < 0 else N[:, :-6:-1]
            q = self.st.grid(f"inner{sd}", edge - n * 0.008, "frozen", "lining", b, "Podszewka", uv="norm", share="lining", dens=0.35)
            q.tube_path = [L.vec(e + o * 4) for e, o in zip(edge[:, 1], n[:, 1])]
            q.turned = np.ones(R * 5, bool)
            self.led.append((f"inner{sd}", "kapa"))
        # the crust: from the front of one side round the tip to the front of the other
        E, U, O = [], [], []  # the hem, the first places of each station in from it, outward
        for sd, rows in ((0, range(R - 1, -1, -1)), (-1, range(R))):
            for i in rows:
                a = P0[i, sd]
                E.append(a), U.append(P0[i, :4] if sd == 0 else P0[i, :-5:-1]), O.append(N[i, sd] * [1, 0.2, 1])
        self.crust("rim", np.array(E), np.array(U), unit(np.array(O)), "rim", "Szron", b, "kapa", 0.32, wide)
        self.fringe("ici", np.array(E), unit(np.array(O)), 15, b, "kapa", self.LONG)

    @staticmethod
    def drift(n, seed):
        """How wide the hoarfrost lies along a hem, 0.6 .. 1.5 of its mean: blown thick in some places, thin in others, never a border of one width."""
        r = np.random.default_rng(seed)
        at, k, hi = [0.0], [1.0], True
        while at[-1] < n:
            at.append(at[-1] + r.uniform(2.6, 5.0))
            k.append(r.uniform(1.25, 1.5) if hi else r.uniform(0.6, 0.78))
            hi = not hi
        return np.clip(np.interp(np.arange(n), at, k) + r.uniform(-0.09, 0.09, n), 0.6, 1.5)

    def hemmed(self, p, name, P0, N, fold, edge, b, shift=None):
        """Remembers how far every place of a cloth lies from its hem, for the painter. `shift` (rows, 2 sides): studs added where the crust is narrower."""
        rows = np.array([[tuple(L.br(np.array([tuple(q)]))[0]) for q in r] for r in p.rows])
        g = []
        R0, C0 = P0.shape[:2]
        off = (rows.shape[0] - R0, (rows.shape[1] - C0) // 2)
        arc = np.concatenate([np.zeros((R0, 1)), np.cumsum(np.linalg.norm(np.diff(P0, axis=1), axis=2), 1)], 1)
        dist = np.minimum(arc, arc[:, -1:] - arc)
        if shift is not None:
            dist = dist + np.where(np.arange(C0) < C0 // 2, shift[:, :1], shift[:, 1:]) * smooth(1.0, 0.4, dist) * smooth(0.0, 0.2, dist)
        d0 = np.linalg.norm(P0 - P0[:1, C0 // 2][None], axis=2)
        dist = np.minimum(dist, np.maximum(d0 * 1.5 - 0.05, 0))
        if edge != "all":  # (a thin line of frost on its front edge)
            dist = np.minimum(dist, 0.24 + np.linalg.norm(P0 - P0[-1:], axis=2))
        if edge == "all":
            dist = np.minimum(dist, np.concatenate([np.zeros((1, C0)), np.cumsum(np.linalg.norm(np.diff(P0, axis=0), axis=2), 0)], 0))
        for j in range(rows.shape[0]):
            for i in range(rows.shape[1]):
                a, c = max(0, j - off[0]), min(max(0, i - off[1]), C0 - 1)
                g.append((p.row_cum[j][i] - p.row_len[j] / 2, L.G.grid_v(p, j, i) * p.H, dist[a, c], fold[a, c]))
        g = np.array(g)
        q = g.reshape(rows.shape[0], rows.shape[1], 4)
        hem = []
        for j in range(off[0], rows.shape[0]):
            for i, k in ((off[1], off[1] + 2), (rows.shape[1] - 1 - off[1], rows.shape[1] - 3 - off[1])):
                hem.append((*q[j, i, :2], *(q[j, k, :2] - q[j, i, :2])))
        if edge == "all":
            hem = [(*q[1, i, :2], *(q[3, i, :2] - q[1, i, :2])) for i in range(1, rows.shape[1] - 1)]
        CLOTH[name] = g.T, hem

    def crust(self, name, E, U, O, style, part, b, on, up=0.24, wide=None):
        """Hoarfrost thick as a hand along a hem: E its points, U the cloth's own points in from each of them, O outward; its upper edge is ragged."""
        n = len(E)
        k = self.drift(n, 8) if wide is None else wide
        arc = np.concatenate([np.zeros((n, 1)), np.cumsum(np.linalg.norm(np.diff(U, axis=1), axis=2), 1)], 1)
        h = np.minimum(up * k * 1.12, 0.85 * arc[:, -1])  # (its upper fifth is flecks)
        thick = (0.55 + 0.45 * k)[:, None]
        on_cloth = lambda a: np.array([[np.interp(h[i] * a, arc[i], U[i, :, k]) for k in range(3)] for i in range(n)])  # noqa: E731  (along the chord it stood off in the folds)
        rows = np.array([on_cloth(a) + V(0, 1, 0) * c + O * o * (thick if o > 0.01 else 1) for a, c, o in ((1.0, 0, 0.004), (0.72, 0, 0.040), (0.30, 0, 0.066), (0, -0.045, 0.050), (0, -0.055, -0.035), (0.25, 0, -0.045))])
        p = self.st.grid(name, rows, "rime", style, b, part, uv="norm", dens=0.62)
        p.tube_path = [L.vec(e - o * 0.35 + V(0, 0.10, 0)) for e, o in zip(E, O)]
        p.soft = True
        p.turned = np.ones(rows.shape[0] * n, bool)
        self.led.append((name, on))

    # the long ones, by place along the hem (0 the front of one side .. 0.5 the tip of the train .. 1): they are what is counted from 35 studs
    LONG = (0.055, 0.50), (0.105, 0.66), (0.165, 0.82), (0.215, 0.60), (0.262, 0.74), (0.315, 0.50), (0.365, 0.44), (0.42, 0.36), (0.47, 0.30)

    def icicle(self, name, p, ln, r, bind, out):
        g = np.random.default_rng(900 + self.count)
        self.count += 1
        t = np.linspace(0, 2 * math.pi, 6)[:-1] + g.uniform(0, 6)
        dn = unit(V(g.uniform(-0.05, 0.05), -1, g.uniform(-0.05, 0.05)) + out * 0.30)  # (the bell was swinging when it froze: they stand out from it a little)
        big = ln > 0.40
        cuts = ((-0.05, 1.0), (0.22, 0.80), (0.55, 0.46), (1.0, 0.0)) if big else ((-0.05, 1.0), (0.42, 0.62), (1.0, 0.0))
        rows = [[p + dn * ln * a + V(math.cos(k), 0, math.sin(k)) * r * b * (1 + 0.10 * math.sin(7 * a + k)) for k in t] for a, b in cuts]
        style = "icicle%d" % (self.count % 3)
        q = self.st.grid(name, np.array(rows), "clear", style, bind, "Sople", closed=True, uv="norm", inside=p + dn * ln * 0.3, share=style, dens=1.1)
        q.tube_path = [L.vec(p + dn * ln * a) for a in np.linspace(0, 0.9, 8)]
        q.turned = np.ones(len(rows) * 5, bool)

    def fringe(self, name, E, O, few, b, on, long):
        """Icicles under a hem, in clumps: a long one with two or three short ones beside it, never a comb."""
        d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(E, axis=0), axis=1))])
        r = np.random.default_rng(77)
        put = []
        for sd in (0, 1):
            for u, ln in long:
                u = u + r.uniform(-0.008, 0.008)
                put.append((1 - u if sd else u, ln * r.uniform(0.88, 1.12), 1.0))
                put.append(((1 - u if sd else u) + r.uniform(0.012, 0.018) * r.choice((-1, 1)), ln * r.uniform(0.35, 0.55), 0.8))
        for u in (np.arange(few) + 0.5) / few + r.uniform(-0.012, 0.012, few):
            put.append((u, r.uniform(0.13, 0.26), 0.8))
        for i, (u, ln, k) in enumerate(put):
            at = u * d[-1]
            p, o = (np.array([np.interp(at, d, a[:, j]) for j in range(3)]) for a in (E, O))
            nm = f"{name}{i}"
            self.icicle(nm, p + o * 0.012 + V(0, -0.02, 0), ln, (0.055 + 0.115 * ln) * k, b, o)
            self.led.append((nm, on))

    # ------------------------------------------------------------------------------------------------ fur
    def lock(self, name, p, d, n, ln, w, bind, lift=0.30):
        """One lock: it leaves the skin along d, bows out along n and curls in."""
        d, n = unit(d), unit(n)
        n = unit(n - d * (n @ d))
        s = np.cross(d, n)
        self.count += 1
        rows = []
        for t, k, up in ((0, 0.85, -0.02), (0.40, 1.0, 0.60), (0.75, 0.55, 0.66), (1.0, 0.0, 0.25)):
            c = p + d * ln * t + n * ln * lift * up
            rows.append([c - s * w * k - n * w * 0.35 * k, c + n * w * 0.55 * k, c + s * w * k - n * w * 0.35 * k])
        style = "lock%d" % (self.count % 3)
        q = self.st.grid(name, np.array(rows), "fur", style, bind, "Futro", uv="norm", inside=p + d * ln * 0.5 - n * 3, share=style, dens=1.2)
        q.soft = True

    def fur(self):
        """The fleece the saddle lies on shows all round it: a thick roll behind the cantle, its ends run forward under the edge of both flaps."""
        st = self.st
        r = np.random.default_rng(5)
        b = L.surface_bind(st, self.back | self.croup_skin | self.hidden, 120)
        q = np.linspace(-1, 1, 25)[None]
        f = np.array([0, 0.22, 0.55, 0.85, 1.0])[:, None]
        # from under the cantle back over the croup
        # (its middle lies 0.1 lower and ends a little sooner: Straznik Lasu's cape rests on the back just there)
        low = lambda u: smooth(0.62, 0.34, np.abs(u))  # noqa: E731
        far = 0.36 + 0.05 * np.sin(q * 23) + r.uniform(-0.03, 0.03, (1, 25)) - 0.09 * low(q)
        s = -0.16 + (far + 0.16) * f
        x = q * (1.13 + 0.03 * f)
        a = np.degrees(x / self.girth_at(np.clip(s, 0, None)))
        P0, N = self.tl(np.clip(s, 0, None), a, np.array([0.06, 0.15, 0.185, 0.15, 0.085])[:, None] - np.array([0.01, 0.07, 0.10, 0.09, 0.05])[:, None] * low(q) + 0.035 * f * smooth(0.24, 0.08, np.abs(q)))
        P0[..., 2] += np.minimum(s, 0)
        st.plate("fur", P0, "fur", "fur", b, "Futro", N, thick=0.07, sides="tlr", uv="norm", dens=0.9)
        for i, u in enumerate(np.linspace(-0.97, 0.97, 27)):
            u = u + r.uniform(-0.015, 0.015)
            c = r.uniform(0.20, 0.32) - 0.10 * low(u) - 0.05 * smooth(0.24, 0.08, abs(u))
            p, n = self.tl(c, np.degrees(u * 1.15 / self.girth_at(c)), 0.125 - 0.10 * low(u) + 0.022 * smooth(0.24, 0.08, abs(u)))
            e = self.tl(c + 0.12, np.degrees(u * 1.17 / self.girth_at(c + 0.12)), 0.10 - 0.075 * low(u) + 0.022 * smooth(0.24, 0.08, abs(u)))[0]
            self.lock(f"lock{i}", p, unit(e - p) + V(0.25 * u + r.uniform(-0.2, 0.2), -0.25 * abs(u), 0), n, r.uniform(0.19, 0.30) * (1 - 0.25 * low(u)), r.uniform(0.060, 0.085), b, 0.18 - 0.08 * low(u))
        for sd in (-1, 1):  # under the flap, as far as the boot
            z = np.linspace(0.74, 0.08, 11)
            low = self.flap_low(z)
            rows, nn = [], []
            for dy, o in ((0.10, 0.045), (-0.03, 0.110), (-0.13, 0.10), (-0.21, 0.050)):
                y = low + dy + (0.035 * (np.arange(11) % 2) - 0.02 if dy < -0.2 else 0)
                p = self.at_y(z, y, sd, o)
                rows.append(p), nn.append(unit(np.stack([np.full(11, sd * 1.0), np.full(11, 0.1), 0 * z], 1)))
            rows, nn = np.array(rows), np.array(nn)
            hang = np.interp(z, (-0.06, 0.05, 0.3, 0.74), (0.88, 0.93, 1.00, 1.05))
            xx = (rows[..., 0] - CX) * sd
            rows[..., 0] = CX + sd * np.maximum(xx, (hang + 0.02)[None] - np.array([0.03, 0, 0, 0.02])[:, None])
            st.plate(f"furside{sd}", rows[:, ::-sd], "fur", "furside", self.b_flap, "Futro", nn[:, ::-sd], thick=0.05, sides="tlr", uv="norm", share="furside", dens=0.9)

    # ------------------------------------------------------------------------------------------------ the wave of ice
    def ice(self, name, root, up, fwd, ln, w, th, curl, bind, k=0, yaw=0.0):
        """A blade of clear ice: broad at its foot, bent over toward `fwd` like the lip of a wave, bevelled on both sides, two sharp edges."""
        up, fwd = unit(up), unit(fwd - unit(up) * (np.asarray(fwd) @ unit(up)))
        side = np.cross(up, fwd)
        fwd = unit(fwd * math.cos(yaw) + side * math.sin(yaw))
        side = np.cross(up, fwd)
        r = np.random.default_rng(300 + k)
        rows, c, a = [], np.array(root, float) - up * 0.05, 0.0
        cuts = ((0.0, 0.92, 0.95), (0.25, 1.0, 1.0), (0.50, 0.80, 0.85), (0.74, 0.50, 0.60), (0.92, 0.20, 0.28))
        last = 0.0
        for t, kw, kt in cuts:
            a = curl * t ** 1.5
            d = up * math.cos(a) + fwd * math.sin(a)
            c = c + d * ln * (t - last)
            last = t
            x = fwd * math.cos(a) - up * math.sin(a)
            j = r.uniform(-0.03, 0.03, 6) * ln * (t > 0)
            pts = ((-1.0, 0), (-0.42, 1), (0.40, 0.85), (0.92, 0), (0.40, -0.85), (-0.42, -1))
            rows.append([c + x * w * kw * u + side * th * kt * v + d * q for (u, v), q in zip(pts, j)])
        a = curl
        tip = c + (up * math.cos(a) + fwd * math.sin(a)) * ln * 0.10
        style = "blade%d" % (k % 3)
        p = self.st.grid(name, np.array(rows), "clear", style, bind, "Grzebien", closed=True, uv="norm", share=style, inside=np.mean(rows[1], 0), caps=(None, tip), dens=1.25)
        p.tube_path = [L.vec(np.mean(q, 0)) for q in rows] + [L.vec(np.mean(rows[-1], 0) * 0.5 + tip * 0.5)]
        p.flat = True

    # on the brow (place on the face, length, half width), then down the nape: it swells to the poll and runs out on the withers
    BROW = (0.56, 0.24, 0.100), (0.42, 0.38, 0.130), (0.27, 0.54, 0.160), (0.11, 0.72, 0.190), (-0.04, 0.86, 0.215)
    NAPE_ICE = (0.90, 0.80, 0.215), (0.77, 0.70, 0.200), (0.64, 0.60, 0.180), (0.51, 0.49, 0.160), (0.39, 0.38, 0.135), (0.28, 0.27, 0.110)

    def wave(self):
        for k, (s, ln, w) in enumerate(self.BROW):
            p, n = self.fc(max(s, 0.0), 0.0, 0.05)
            f = self.fc(max(s, 0) + 0.1, 0.0, 0.05)[0] - p
            p = p + f * min(s, 0) * 10  # (behind the poll the face ends)
            self.ice(f"bladeb{k}", p, n + V(0, 0.35, 0.2), f, ln, w, 0.050 + 0.045 * ln, 0.95, self.b_head, k, (0.22, -0.2)[k % 2])
        # over the poll, where neither the face nor the neck has a surface of its own: from the last blade of the one to the first of the other
        a, f = self.fc(0.0, 0.0, 0.05)[0], self.fc(0.1, 0.0, 0.05)[0]
        a, c = a - (f - a) * 0.4, self.nk(self.NAPE_ICE[0][0], 0.0, 0.04)[0]
        for k, t in enumerate((0.36, 0.70)):
            p = a + (c - a) * t + V(0, 0.10 * math.sin(math.pi * t), 0)
            self.ice(f"bladep{k}", p, V(0, 1, 0.25 + 0.35 * t), f - self.fc(0.0, 0.0, 0.05)[0], (0.90, 0.88)[k], 0.225, 0.095, 0.95, self.b_head, 11 + k, (-0.24, 0.2)[k])
        for k, (s, ln, w) in enumerate(self.NAPE_ICE):
            p, n = self.nk(s, 0.0, 0.04)
            f = self.nk(min(s + 0.1, 1.0), 0.0, 0.04)[0] - self.nk(min(s + 0.1, 1.0) - 0.1, 0.0, 0.04)[0]
            b = self.b_head if s > 0.9 else L.point_bind(self.st, p, self.neck_skin, 60)
            self.ice(f"bladen{k}", p, n * [0.3, 1, 1] + V(0, 0.25, 0), f, ln, w, 0.050 + 0.050 * ln, 0.95, b, 4 + k, (0.25, -0.22)[k % 2])

    # ------------------------------------------------------------------------------------------------ steel
    NAPE = (0.98, 0.70, 26), (0.78, 0.49, 34), (0.57, 0.29, 42), (0.37, 0.14, 48)

    def nape(self):
        """Four lames of black steel down the nape, pointed like the backs of a pike; the wave grows out of them."""
        q = np.linspace(-1, 1, 9)[None]
        f = np.array([0, 0.3, 1.0])[:, None]
        for k, (s0, s1, w) in enumerate(self.NAPE):
            edge = s1 + 0.12 * np.abs(q) ** 1.3
            s = edge + (s0 - edge) * f
            P0, N = self.nk(s, q * w * (1 - 0.05 * f), 0.090 - 0.07 * f)
            self.st.plate(f"nape{k}", P0, "goldp", "nape", self.b_neck, "Kark", N, thick=0.06, sides="tblr", uv="norm", share="nape", dens=1.0)

    def chamfron(self):
        """One plate of black steel from the poll to the nose, flared over the eyes."""
        s = np.linspace(0.90, 0.04, 9)[:, None]
        wide = np.interp(s, (0.04, 0.2, 0.34, 0.5, 0.7, 0.90), (34, 48, 50, 32, 34, 14))
        q = np.linspace(-1, 1, 9)[None]
        P0, N = self.fc(s, q * wide, 0.070 + 0.030 * (1 - np.abs(q)))
        self.st.plate("front", P0, "goldp", "front", self.b_head, "Naczolek", N, thick=0.06, uv="norm", dens=1.4)

    def horns(self):
        super().horns()
        self.st.pieces[:] = [p for p in self.st.pieces if not p.name.startswith("hornringcap")]

    def breast(self):
        """The caparison goes on over the breast, with the same crust and icicles."""
        st = self.st
        q = np.linspace(-1, 1, 21)
        f = np.array([0, 0.12, 0.35, 0.65, 1.0])[:, None]
        fold = np.cos(np.arange(21) / 20 * 5 * 2 * math.pi)
        lo = 2.24 + 0.24 * np.abs(q) ** 2 - 0.05 * fold
        y = lo + (3.46 - 0.24 * (1 - q ** 2) - lo) * f
        P0, N = self.ch(y, q[None] * 54, 0.105 - 0.035 * f + 0.045 * fold[None] * (1 - f) ** 1.2)
        p = st.plate("peytral", P0, "frozen", "peytral", self.b_chest, "Napiersnik", N, thick=0.03, sides="tblr", dens=0.95)
        self.hemmed(p, "peytral", P0, N, np.repeat(fold[None], 5, 0) * (1 - f) ** 0.7, "all", self.b_chest)
        E, O = P0[0], unit(N[0] * [1, 0.1, 1])
        self.crust("rimp", E, P0[:4].transpose(1, 0, 2), O, "rimp", "Szron", self.b_chest, "peytral", 0.20)
        self.fringe("icip", E, O, 7, self.b_chest, "peytral", ((0.12, 0.26), (0.24, 0.36), (0.36, 0.46), (0.46, 0.58)))

    def shoulders(self):
        """Two lames of black steel a shoulder, clear of the boots; half with the leg, half with the body."""
        st = self.st
        q = np.linspace(-1, 1, 9)[None]
        f = np.array([0, 0.3, 0.7, 1.0])[:, None]
        for sd in (-1, 1):
            for k, (y1, y0, z0, z1) in enumerate(((3.42, 2.74, -1.98, -1.12), (2.90, 2.26, -1.90, -1.16))):
                edge = y0 + 0.26 * np.abs(q) ** 1.5
                y = edge + (y1 - 0.12 * q ** 2 - edge) * f
                z = (z0 + z1) / 2 + q * (z1 - z0) / 2 * (0.95 + 0.05 * f)
                P0, N = self.sh(sd, y, z, 0.110 - 0.055 * f - 0.030 * k + 0.03 * (1 - np.abs(q)))
                leg, body = self.rigid(P0[2, 4], self.shoulder_skin, 80), self.b_chest(P0[3, 2:7]).mean(0)
                mix = 0.55 - 0.15 * k

                def b(pos, leg=leg, body=body, mix=mix):
                    return leg(pos) * (1 - mix) + body * mix
                st.plate(f"lame{k}{sd}", P0[:, ::-sd], "goldp", "lame%d" % k, b, "Naramienniki", N[:, ::-sd], thick=0.055, sides="tblr", uv="norm", share="lame%d" % k, dens=1.15)

    def greaves(self):
        """A cuff of black steel on each shin, rimed along its upper edge."""
        for sd in (-1, 1):
            for front in (True, False):
                sh, skin = self.limb(sd, front)
                u = np.linspace(0, 1, 13)[:-1]
                pt = np.clip(np.cos(u * 2 * math.pi), 0, 1) ** 2
                rows = np.array([sh.at(h + k * pt, u, o) for h, o, k in ((0.24, 0.0, -0.04), (0.25, 0.055, -0.04), (0.46, 0.062, 0.05), (0.66, 0.070, 0.12), (0.67, 0.0, 0.12))])
                c = rows.reshape(-1, 3).mean(0)
                self.st.grid(f"greave{sd}{front}", rows, "goldp", "cuff", self.rigid(c + V(0, 0, 0.12), skin, 60), "Nagolenniki", closed=True, uv="norm", share="cuff", inside=c, dens=0.9)

    def crest(self):
        """(No crown on the cantle.)"""

    def signature(self):
        self.caparison()
        self.fur()
        self.nape()
        self.chamfron()
        self.wave()
        self.breast()
        self.shoulders()
        self.horns()
        self.greaves()

    # ------------------------------------------------------------------------------------------------ after the fit
    def clear_torc(self, baked, frames, sides=7, most=0.17):
        """(No torc here.)"""

    @staticmethod
    def same_split(baked, over):
        """Splits the quads of a lining along the same diagonals as the cloth over it (`over`: point -> point of the cloth): where a gallop folds the cloth, a quad
        split the other way comes out through it."""
        me = baked.ob.data
        me.calc_loop_triangles()
        edges = {frozenset((a, b)) for t in me.loop_triangles for a, b in zip(t.vertices, (*t.vertices[1:], t.vertices[0]))}
        uv = me.uv_layers[0].data
        for f in me.polygons:
            v = list(f.vertices)
            if len(v) == 4 and v[0] in over and frozenset((over[v[0]], over[v[2]])) not in edges:
                q = list(f.loop_indices)
                at = [tuple(uv[k].uv) for k in q]
                for k, a, b in zip(q, v[1:] + v[:1], at[1:] + at[:1]):
                    me.loops[k].vertex_index = a
                    uv[k].uv = b
        me.update(calc_edges=True)

    def follow(self, baked):
        """The crust and the icicles go where the fit has moved their hem, with its weights: the crust point by point, an icicle whole."""
        names = np.array([p.name for p in self.st.pieces])[baked.piece]
        for nm, on in self.led:
            i, j = np.nonzero(names == nm)[0], np.nonzero(names == on)[0]
            d = np.linalg.norm(self.start[i][:, None] - self.start[j][None], axis=2)
            if nm.startswith("ici"):
                root = np.argsort(d[:5].mean(0))[:3]
                k = 1 / (d[:5].mean(0)[root] + 1e-2) ** 2
                k = k / k.sum()
                baked.rest[i] = self.start[i] + (k[:, None] * (baked.rest[j[root]] - self.start[j[root]])).sum(0)
                w = (k[:, None] * baked.W[j[root]]).sum(0)[None]
            elif nm.startswith("inner"):  # (each point with the one point of the cloth it lies under, or it comes through the cloth in a gallop)
                root = (d + 9.0 * baked.turned[j]).argmin(1)
                self.same_split(baked, dict(zip(i.tolist(), j[root].tolist())))
                baked.rest[i] = self.start[i] + baked.rest[j[root]] - self.start[j[root]]
                w = baked.W[j[root]].copy()
            else:
                near = np.argsort(d, 1)[:, :3]
                k = 1 / (np.take_along_axis(d, near, 1) + 1e-2) ** 2
                k = k / k.sum(1, keepdims=True)
                baked.rest[i] = self.start[i] + (k[..., None] * (baked.rest[j[near]] - self.start[j[near]])).sum(1)
                w = (k[..., None] * baked.W[j[near]]).sum(1)
            low = np.argsort(-w, 1)[:, 4:]
            np.put_along_axis(w, low, 0, 1)
            baked.W[i] = w / w.sum(1, keepdims=True)
        L.set_points(baked.ob, baked.rest)

    def fitted(self, baked, frames):
        super().fitted(baked, frames)
        self.follow(baked)

    def finish(self, paths):
        """Steel is metal, ice is smooth, what the rime covers is neither."""
        from PIL import Image
        sty, m, done = styles(), {}, set()
        for k, p in enumerate(self.st.pieces):
            if p.kind != "grid" or p.rect in done:
                continue
            done.add(p.rect)
            x, y, w, h = [int(q) for q in p.rect]
            cv = P.Canvas(w, h, p.W, p.H, row_v=p.row_v if p.uvmode == "trap" else None, row_len=p.row_len if p.uvmode == "trap" else None, closed=p.closed, seed=k * 7 + 1)
            P.paint_piece(cv, sty[p.style], p.fold, p.row_v)
            for key in ("steel", "clear", "hoar"):
                if key in cv.__dict__:
                    y0, x0 = max(0, y - 3), max(0, x - 3)
                    a = np.pad(cv.__dict__[key], 3, mode="edge")[y0 - y + 3:, x0 - x + 3:]
                    s = m.setdefault(key, np.zeros((L.ATLAS, L.ATLAS), np.float32))[y0:y0 + a.shape[0], x0:x0 + a.shape[1]]
                    s[:] = a[:s.shape[0], :s.shape[1]]
        mr = np.asarray(Image.open(paths[2]).convert("RGB"), np.float32) / 255
        put = lambda a, k, rough, met: a * (1 - k[..., None]) + np.array([0, rough, met], np.float32) * k[..., None]  # noqa: E731
        mr = put(mr, m["steel"], 0.44, 0.70)
        mr = put(mr, m["clear"], 0.20, 0.0)
        mr = put(mr, m["hoar"], 0.88, 0.0)
        Image.fromarray((np.clip(mr, 0, 1) * 255 + 0.5).astype(np.uint8), "RGB").save(paths[2])


def make(variant):
    return FrostDrake(variant)


NOT_WORN = ("Podszewka", "Strzemiona", "Naczolek", "Nagolenniki", "Wodze", "Kark", "Szron", "Sople", "Grzebien")
GAPS = tuple((f"{lab}", y, p, t, o) for lab, y, p, t, o in (("bok", 90, 4, (0, 2.8, 0.9), 3.2), ("drugi bok", 270, 4, (0, 2.8, 0.9), 3.2), ("grzebien", 200, 35, (-0.1, 4.2, -1.5), 2.6), ("kapa z tylu", 160, 25, (0, 2.4, 1.6), 4.4)))
CLOSE = [("zamarznieta kapa i sople", 160, 26, (0, 2.3, 1.6), 3.8), ("brzeg szronu i paprocie", 110, 10, (1.2, 2.3, 1.2), 2.2), ("naczolek", 32, 18, (-0.05, 5.0, -2.4), 2.2),
         ("grzebien jak fala", 90, 10, (0, 4.7, -1.8), 2.8), ("siodlo i futro", 80, 14, (0.6, 3.1, 0.1), 2.8), ("futro za siodlem", 160, 40, (0, 3.5, 0.8), 2.6),
         ("piers", 12, 4, (0, 2.8, -1.9), 2.8), ("naramiennik", 70, 8, (0.9, 2.9, -1.4), 2.2)]
QUICK = ((90, 5, (0, 3.2, 0.3), 7.4, None), (150, 24, (0, 2.6, 1.4), 5.0, None), (180, 35, (0, 2.6, 1.5), 5.0, None), (35, 12, (0, 3.4, -0.6), 6.4, None), (100, 14, (0, 4.8, -1.8), 3.0, None),
         (180, 35, (0, 3.2, 1.0), 6.0, "tropiciel"))

if __name__ == "__main__":
    B.run(make, styles, "gear_mountskin_s1_frost", "Szronowy Smok", "art/mounts/gear/gear_mountskin_s1_frost.glb", "v3", gaps=GAPS, quick=QUICK, close=CLOSE, not_worn=NOT_WORN, beside="nad zamarznieta kapa")
