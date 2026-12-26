"""Barwy herolda (postac.kon_herold, mountskin_herald): the parade horse of a royal herald.
Signature: a full crimson brocade caparison that wraps the haunches to the hocks (deep folds, a dagged hem with gold fringe) with a great
embroidered sun on the croup, whose rays run down over the whole cloth, so a rider's cape hides the sun but never its rays; over his
shoulder stands a tall ostrich plume. A herald's trumpet with its banner on the right, a proclamation in a leather tube on the left.

  MG_LIBS=<scipy folder> LUNE=<lune> python -I kon_herold.py --variant v3 --out DIR [--only sheet,close,...] [--fast]

Saddle, girth, stirrups: kon_baza.py; the cloth over the old stirrup: kon_kupiec.Merchant.skirt; the border that cannot stretch:
kon_laki.ClothMap + lay_border (with this set's own tile). The haunch cloth is `hind`: vertical planes fan out from the spine, in each the
widest profile of the horse from the top down, so the cloth hangs from the widest place and never goes in under the thigh. The embroidery is
drawn in the cloth's own place on the horse (`Drape.X/Y/Z`), not in the atlas: rays run across both halves and stay plumb."""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lux as L  # noqa: E402,I001
import numpy as np  # noqa: E402
from lux import V, unit, smooth  # noqa: E402
from kon_baza import P, ZL, base_styles, lay_light_rim, lay_tooled, leather, run, steel  # noqa: E402
import kon_laki as KL  # noqa: E402
from kon_kupiec import Merchant, cloth, lay_bell, lay_road_dust, noise  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402

CR, CR_D, CR_L = "#84161F", "#43090F", "#A32C31"
IV, IV_D = "#D9CCAC", "#A8966E"
GOLD, GOLD_L, GOLD_D = "#C4953A", "#EBCB7C", "#6A4717"
BAND_G = "#D2C08F"  # the ground of the hem's border
OX = "#4E2119"  # the oxblood leather
VARIANT = "v1"


# ---------------------------------------------------------------------------------------------------------- pictures
def px(col):
    return tuple(int(255 * c) for c in P.hexf(col)) + (255,)


# a trumpet's outline (place along it, half width / the bell's): a cup to blow in, a thin pipe with a knob, a bell that opens late and wide
HORN = ((0.0, 0.25), (0.045, 0.25), (0.085, 0.075), (0.36, 0.085), (0.37, 0.20), (0.43, 0.20), (0.44, 0.095), (0.68, 0.13), (0.80, 0.25), (0.90, 0.52),
        (0.96, 0.82), (1.0, 1.0))


def trumpet(d, p, q, w, gold=GOLD, dark=GOLD_D):
    """A straight herald's trumpet from the mouthpiece p to the bell q, `w` its bell's half width (px)."""
    p, q = np.array(p, float), np.array(q, float)
    u = unit(q - p)
    n = np.array([-u[1], u[0]])
    ln = np.linalg.norm(q - p)
    for grow, col in ((w * 0.22, dark), (0, gold)):
        g = np.array(HORN)
        a = [p + u * (t * ln + (grow if t == 1 else -grow if t == 0 else 0)) + n * (r * w + grow) for t, r in g]
        b = [p + u * (t * ln + (grow if t == 1 else -grow if t == 0 else 0)) - n * (r * w + grow) for t, r in g]
        d.polygon([tuple(x) for x in a + b[::-1]], fill=px(col))


def crest_tile(size=640):
    """The herald's sign: a sun of eight straight and eight wavy rays round a crimson field with two crossed trumpets."""
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c = size / 2

    def ray(a, r0, r1, half, wave, col, grow=0):
        t = np.linspace(0, 1, 14)
        r = r0 + (r1 + grow * 1.6 - r0) * t
        off = np.sin(t * 2.2 * math.pi) * 0.055 * size * wave * (0.3 + 0.7 * t)
        h = (half * (1 - t) ** 0.8 + grow) * np.where(t > 0.999, 0, 1)
        u, n = np.array([math.cos(a), math.sin(a)]), np.array([-math.sin(a), math.cos(a)])
        A = [c + u * q + n * (o + k) for q, o, k in zip(r, off, h)]
        B = [c + u * q + n * (o - k) for q, o, k in zip(r, off, h)]
        d.polygon([tuple(x) for x in A + B[::-1]], fill=px(col))
    for grow, on in ((0.011 * size, 0), (0, 1)):
        for k in range(16):
            ray(math.pi * k / 8 + math.pi / 2, 0.24 * size, (0.485 if k % 2 == 0 else 0.44) * size, (0.050 if k % 2 == 0 else 0.034) * size, k % 2,
                (GOLD if k % 2 == 0 else GOLD_L) if on else CR_D, grow)
    for r, col in ((0.285, CR_D), (0.275, GOLD), (0.262, GOLD_L), (0.240, GOLD_D), (0.232, CR)):
        d.ellipse((c - r * size, c - r * size, c + r * size, c + r * size), fill=px(col))
    s = 0.180 * size
    p, q = np.array([c - s, c + s * 0.62]), np.array([c + s * 0.92, c - s * 0.72])
    u = unit(q - p)
    A, B = p + u * 0.70 * s, p + u * 1.55 * s  # its banner hangs from the pipe
    for g, col in ((0.010 * size, CR_D), (0, IV)):
        dn = np.array([0, 0.98 * s])
        d.polygon([tuple(A - [g, g]), tuple(B + [g, -g]), tuple(B + dn + [g, g]), tuple((A + B) / 2 + dn * 0.72 + [0, g]), tuple(A + dn + [-g, g])], fill=px(col))
    trumpet(d, p, q, 0.125 * size, GOLD_L, CR_D)
    return np.asarray(im, np.float32) / 255


def herald_border(ppu=420):
    """One repeat of the hem's border (row 0 = the free edge): a running gold scroll that carries small suns and lilies, between cords."""
    w, h = int(KL.TILE * ppu), int(KL.BAND * ppu)
    im = Image.new("RGBA", (w * 3, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    at = lambda x, y: (x * w, y * h)  # noqa: E731
    for k in range(3):
        xs = np.linspace(k, k + 1, 80)
        d.line([at(x, 0.52 + 0.17 * math.sin(x * 4 * math.pi)) for x in xs], fill=px(CR), width=int(0.055 * h))
        for i in range(4):  # a curl with a leaf in every bend
            x, up = k + 0.125 + 0.25 * i, 1 if i % 2 == 0 else -1
            y = 0.52 - 0.05 * up
            r = 0.060
            d.arc((*at(x - r, y - r * w / h), *at(x + r, y + r * w / h)), 20 if up > 0 else 200, 330 if up > 0 else 510, fill=px(CR), width=int(0.05 * h))
            if i % 2 == 0:  # a small sun under the wave
                cx, cy = at(x, 0.40)
                for q in range(8):
                    a = q * math.pi / 4
                    R = 0.235 * h
                    p = [(cx + R * math.cos(a), cy + R * math.sin(a))] + [(cx + 0.09 * h * math.cos(a + s), cy + 0.09 * h * math.sin(a + s)) for s in (0.7, -0.7)]
                    d.polygon(p, fill=px("#B07A22"))
                d.ellipse((cx - 0.10 * h, cy - 0.10 * h, cx + 0.10 * h, cy + 0.10 * h), fill=px(CR))
            else:  # a lily over it
                cx, cy = at(x, 0.58)
                for s in (-1, 0, 1):
                    q = [(0, -0.20), (0.075, 0.02), (0, 0.24), (-0.075, 0.02)]
                    a = s * 0.75
                    d.polygon([(cx + (m * math.cos(a) + n * math.sin(a)) * h, cy + (-m * math.sin(a) + n * math.cos(a)) * h) for m, n in q],
                              fill=px(CR if s == 0 else "#B07A22"))
    return np.asarray(im.crop((w, 0, 2 * w, h)), np.float32) / 255


def damask_tile(n=256):
    """The brocade's figure: a pomegranate in an ogee of leaves; one repeat is 0.44 x 0.62 studs, the next column half a repeat lower."""
    im = Image.new("L", (n * 3, n * 3), 0)
    d = ImageDraw.Draw(im)

    def leaf(x, y, a, ln, w):
        u, v = np.array([math.sin(a), math.cos(a)]), np.array([math.cos(a), -math.sin(a)])
        p = np.array([x, y])
        d.polygon([tuple(q * n) for q in (p, p + u * ln * 0.45 + v * w, p + u * ln, p + u * ln * 0.45 - v * w)], fill=255)
    for i in range(-1, 8):
        for j in range(-1, 5):
            x, y = 0.5 * i, j + 0.5 * (i % 2)
            leaf(x, y - 0.02, 0, 0.36, 0.085)
            for s in (-1, 1):
                leaf(x, y, s * 0.55, 0.30, 0.060)
                leaf(x, y - 0.02, s * 1.35, 0.20, 0.050)
                leaf(x, y - 0.10, s * 2.5, 0.20, 0.045)
                d.line([((x + s * 0.02) * n, (y - 0.42) * n), ((x + s * 0.19) * n, (y - 0.16) * n), ((x + s * 0.23) * n, (y + 0.06) * n),
                        ((x + s * 0.06) * n, (y + 0.45) * n)], fill=210, width=int(0.030 * n), joint="curve")
    return np.asarray(im.crop((n, n, 2 * n, 2 * n)), np.float32) / 255


PIC = {}


def pic(name, make):
    if name not in PIC:
        PIC[name] = make()
    return PIC[name]


def sample(T, x, y, wrap=False):
    """T (row 0 = the top) at x, y in 0..1 (y up), read between its pixels."""
    h, w = T.shape[:2]
    if wrap:
        x, y = np.modf(x + 50)[0], np.modf(y + 50)[0]
    fx, fy = x * w - 0.5, (1 - y) * h - 0.5
    i, j = np.floor(fy).astype(int), np.floor(fx).astype(int)
    a, b = fy - i, fx - j
    if T.ndim == 3:
        a, b = a[..., None], b[..., None]

    def at(q, r):
        if wrap:
            return T[q % h, r % w]
        on = (q >= 0) & (q < h) & (r >= 0) & (r < w)
        return T[np.clip(q, 0, h - 1), np.clip(r, 0, w - 1)] * (on[..., None] if T.ndim == 3 else on)
    return (at(i, j) * (1 - b) + at(i, j + 1) * b) * (1 - a) + (at(i + 1, j) * (1 - b) + at(i + 1, j + 1) * b) * a


# ---------------------------------------------------------------------------------------------------------- painter layers
MAPS = {}


class Drape(KL.ClothMap):
    """`ClothMap` and the place of every point on the horse (X, Y, Z), readable at every pixel."""

    def __init__(self, p, level=False):
        super().__init__(p, level)
        A = np.array([[L.br(np.array(tuple(q))[None])[0] for q in row] for row in p.rows])
        self.X, self.Y, self.Z = A[..., 0], A[..., 1], A[..., 2]
        self.along = np.repeat(self.left[:1], self.R, 0)


def lay_brocade(cv, x, y, ground=CR, light=CR_L, dark=CR_D, seed=1):
    """Silk brocade: the figure woven matt and paler into a satin ground, uneven dye, a sheen on the threads. x, y in studs."""
    T = pic("damask", damask_tile)
    f = sample(T, x / 0.44, y / 0.62, wrap=True)
    n, m = noise(cv, 0.30, seed), noise(cv, 0.012, seed + 1)
    cv.img = L.mix(cv.img, dark, np.clip(0.18 - 0.25 * n, 0, 0.35))
    cv.img = L.mix(cv.img, light, f * (0.62 + 0.18 * n))
    e = np.clip(L.K.blur(f.astype(np.float32), cv.ppu * 0.010) * 2, 0, 1) * (1 - f)
    cv.mul((1 - 0.20 * e) * (0.98 + 0.07 * m) * (1 + 0.035 * np.sin((x + y) / 0.012 * math.pi)))
    cv.hgt = cv.hgt + 0.30 * f + 0.05 * m


def silk_tile(n=256):
    """Threads laid side by side: fine streaks along y (one repeat 1 stud across, 1.2 along), of uneven length and tone; -1..1."""
    r = np.random.default_rng(12)
    a = sum(k * np.stack(
        [np.convolve(np.tile(c, 3), np.hanning(m) / np.hanning(m).sum(), "same")[n:2 * n] for c in r.normal(size=(n, n))], 1) * m ** 0.5
        for k, m in ((0.5, 40), (0.5, 90)))
    return np.clip(a / (2.2 * a.std()), -1, 1).astype(np.float32)


def stitched(cv, rgb, a, along, across, up=1.0):
    """Lays embroidery: colour `rgb` where `a`, padded satin stitch, its fine low threads running the way `along` grows, a shadow at its foot."""
    sh = np.clip(L.K.blur(a.astype(np.float32), cv.ppu * 0.016) * 1.7, 0, 1) * (1 - a)
    cv.mul(1 - 0.45 * sh)
    n = noise(cv, 0.05, 71)
    th = sample(pic("silk", silk_tile), across + 0.0 * along, along / 1.2, wrap=True)
    st = 0.93 + 0.065 * th + 0.06 * n
    cv.img = cv.img * (1 - a[..., None]) + np.clip(rgb * st[..., None], 0, 1) * a[..., None]
    soft = L.K.blur(a.astype(np.float32), cv.ppu * 0.014)
    cv.hgt = cv.hgt * (1 - 0.7 * a) + up * 1.2 * soft + 0.10 * a * th


SUN, DISC = 1.12, 1.26  # the place of the sun's middle along the horse (low: a cape ends over it), its size
RAYS = 6  # rays a side: straight gold ones, in turn long and short, wavy ivory flames between


def flame(p, r, ends, half, r0=0.42):
    """Pointed rays: `p` counts the rays, `r` = the way from the sun's middle, `ends` = where the rays end, in turn; 0..1."""
    i = np.round(p).astype(int)
    q = np.clip((r - r0) / (np.array(ends)[i % len(ends)] - r0), 0, 1.2)
    w = half * np.clip(1 - q, 0, 1) ** 0.75 * (0.80 + 0.5 * np.exp(-((q - 0.25) / 0.25) ** 2))
    return (1 - smooth(w - 0.035, w + 0.035, np.abs(p - i))) * smooth(1.0, 0.985, q)


def sun_rays(X, Y, Z):
    """The great sun's rays at a place on the haunches: (gold, ivory)."""
    p = (np.arctan2(Z - SUN, np.abs(X)) / math.pi + 0.5) * RAYS  # 0 straight ahead .. RAYS straight back
    r = np.hypot(X, Z - SUN) * 0.75 + 0.95 * np.clip(3.45 - Y, 0, 9)
    return (p, flame(p - 0.5, r, (2.25, 1.72), 0.31), flame(p + 0.17 * np.sin(np.clip(r - 0.4, 0, 9) * 6.0) * smooth(0.4, 0.9, r), r, (1.45, 1.85), 0.18), r)


def lay_hind(sd):
    def f(cv):
        M = MAPS["hind", sd]
        up, X, Y, Z, s = M.read(cv, M.up), M.read(cv, M.X), M.read(cv, M.Y), M.read(cv, M.Z), M.read(cv, M.S)
        R = M.read(cv, M.top)
        # near the top the columns run together at the spine: the figure is laid by place there, by the hem's length below
        k = smooth(0.65, 1.15, np.abs(X) + np.clip(Z - 1.45, 0, 9))
        bx, by = X * 1.0 + 0.0 * s, Z * 1.0
        light = quarter(sd, Z) and VARIANT == "v1b"
        g = (IV, "#EADFC4", "#B7A680") if light else (CR, CR_L, CR_D)
        cv.img = L.mix(cv.img, g[0], np.ones_like(up))
        img, hgt = cv.img.copy(), cv.hgt.copy()
        lay_brocade(cv, bx, by, *g, seed=5)
        i1, h1 = cv.img, cv.hgt
        cv.img, cv.hgt = img, hgt
        lay_brocade(cv, s, up, *g, seed=5)
        cv.img = i1 * (1 - k)[..., None] + cv.img * k[..., None]
        cv.hgt = h1 * (1 - k) + cv.hgt * k
        fo = M.read(cv, M.fold)
        
        top = np.hypot(X, Z - SUN)
        if VARIANT != "v1b":
            p, a, b, R = sun_rays(X, Y, Z)
            on = smooth(0.40, 0.44, top / DISC * 0.98)
            n = noise(cv, 0.10, 9)
            gold = np.broadcast_to(P.hexf(GOLD), cv.img.shape) * (0.94 + 0.16 * n)[..., None]
            pale = np.broadcast_to(P.hexf(IV), cv.img.shape) * (0.92 + 0.12 * n)[..., None]
            arc = p * math.pi / RAYS * 1.25  # the way across the rays, in studs at the middle of their length
            stitched(cv, pale, b * on, R, arc, 0.7)
            # a gold ray is two rows of stitches that meet on its ridge, as on a coat of arms: one side catches the light
            t = p - 0.5 - np.round(p - 0.5)
            stitched(cv, gold * (1 + 0.13 * np.tanh(t / 0.02) * np.sign(X + 1e-6))[..., None], a * on, R, arc, 1.0)
            cv.mul(1 - 0.22 * np.exp(-(t / 0.022) ** 2) * a * on)
        else:  # the sign on both haunches
            T = pic("crest", crest_tile)
            q = sample(T, (s - M.crest[0]) / 1.16 * sd + 0.5, (Y - M.crest[1]) / 1.16 + 0.5)
            stitched(cv, q[..., :3] / np.maximum(q[..., 3:], 1e-3), q[..., 3], s + Y, s)
        # the sun itself, across the spine
        T = pic("crest", crest_tile)
        q = sample(T, X / DISC + 0.5, (SUN - Z) / DISC + 0.5) * (np.maximum(np.abs(X), np.abs(Z - SUN)) < DISC / 2)[..., None]
        stitched(cv, q[..., :3] / np.maximum(q[..., 3:], 1e-3), q[..., 3], X + Z, X)
        KL.lay_border(cv, up, s, dark=BAND_G)
        # the folds: dark in the valleys, a sheen on the crests, over cloth and embroidery alike
        cv.mul(1 - 0.50 * smooth(0.50, 0.0, fo) * smooth(1.45, 0.45, up) + 0.20 * smooth(0.55, 1.0, fo))
        e = np.exp(-((up - KL.BAND - 0.045) / 0.012) ** 2)
        cv.img = L.mix(cv.img, GOLD_L, e * 0.8)
        cv.hgt = cv.hgt + 0.8 * e
        fr = M.read(cv, M.S) if sd else 0
        for d in (fr, M.S.max() - fr):  # a gold cord down both free edges
            e = np.exp(-((d - 0.035) / 0.016) ** 2)
            cv.img = L.mix(cv.img, GOLD, e * 0.95)
            cv.hgt = cv.hgt + e
    return f


def seme(cv, x, y, low, step=0.52, M=None):
    """The field sown with small gold suns, every other row half a step on; none cut by the border. With `M` (the cloth's map) each is drawn by
    its distance on the horse from its own middle, so it stays round where the cloth swells over the stirrup."""
    T = pic("sun", small_sun)
    if M is None:
        j = np.floor((y - low) / (step * 0.86))
        v = y - low - (j + 0.5) * step * 0.86
        u = x / step + 0.5 * (j % 2)
        u = (u - np.floor(u) - 0.5) * step
        q = sample(T, u / 0.23 + 0.5, v / 0.23 + 0.5) * (j >= 0)[..., None]
    else:
        A = np.stack([M.read(cv, k) for k in (M.X, M.Y, M.Z)], -1)
        q = np.zeros((*x.shape, 4))
        for j in range(6):
            for i in range(int(x.max() / step) + 2):
                cy, cx = low + (j + 0.5) * step * 0.86, (i + 0.5 - 0.5 * (j % 2)) * step
                k = np.unravel_index(np.argmin((x - cx) ** 2 + (y - cy) ** 2), x.shape)
                if np.hypot(x[k] - cx, y[k] - cy) > 0.03 or min(k[1], x.shape[1] - 1 - k[1]) < cv.ppu * 0.10:
                    continue
                o = A - A[k]
                w = np.exp(-(np.linalg.norm(o, axis=-1) / 0.10) ** 2)[..., None]  # the cloth's own plane there
                n = np.linalg.eigh((o * w).reshape(-1, 3).T @ (o * w).reshape(-1, 3))[1][:, 0]
                t = unit(np.cross(V(0, 1, 0), n))
                b = np.cross(n, t)
                b = b * np.sign(b[1])
                r, th = np.linalg.norm(o, axis=-1), np.arctan2(o @ b, o @ t)
                z = sample(T, r * np.cos(th) / 0.23 + 0.5, r * np.sin(th) / 0.23 + 0.5) * (r < 0.12)[..., None]
                q = np.where(z[..., 3:] > q[..., 3:], z, q)
    stitched(cv, q[..., :3] / np.maximum(q[..., 3:], 1e-3), q[..., 3], x + y, x)


def small_sun(size=160):
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c = size / 2
    for k in range(8):
        a = k * math.pi / 4 + math.pi / 2
        R = size * (0.49 if k % 2 == 0 else 0.36)
        d.polygon([(c + R * math.cos(a), c + R * math.sin(a))] + [(c + 0.2 * size * math.cos(a + z), c + 0.2 * size * math.sin(a + z)) for z in (0.5, -0.5)], fill=px(GOLD))
    d.ellipse((c * 0.62, c * 0.62, c * 1.38, c * 1.38), fill=px(GOLD_L))
    return np.asarray(im, np.float32) / 255


def quarter(sd, z):
    return sd < 0


def lay_front(sd):
    def f(cv):
        M = MAPS.get(("rug", sd))
        if M is None or cv.H < 0.9:
            cv.mul(np.full(cv.U.shape, 0.55))
            return
        d, s, z = M.read(cv, M.up), M.read(cv, M.along), M.read(cv, M.Z)
        light = VARIANT == "v1b" and sd > 0
        lay_brocade(cv, s, d, *((IV, "#EADFC4", "#B7A680") if light else (CR, CR_L, CR_D)), seed=15)
        seme(cv, s, d, KL.BAND + 0.12, M=M)
        KL.lay_border(cv, d, s, dark=BAND_G)
        e = np.exp(-((d - KL.BAND - 0.045) / 0.012) ** 2)
        cv.img = L.mix(cv.img, GOLD_L, e * 0.8)
        cv.mul(1 - 0.35 * smooth(0.75, 1.15, d) * smooth(-1.1, -0.8, z))
    return f


def lay_panel(key, border=0.0, rays=None, ivory=False):
    """Brocade for the chest and the neck: a narrow gold edge along its lower rim, cords, rays fanned from the middle of the top."""
    def f(cv):
        M = MAPS[key]
        up, s = M.read(cv, M.up), M.read(cv, M.along)
        lay_brocade(cv, s, up, *((IV, "#EADFC4", "#B7A680") if ivory else (CR, CR_L, CR_D)), seed=25)
        if rays:
            W, H = M.along.max(), float(np.median(M.up[-1]))
            x = (s / W - 0.5) * W
            p = np.arctan2(x, H * 1.6 - up) / rays
            q = np.hypot(x, H * 1.6 - up)
            on = smooth(border + 0.03, border + 0.05, up)
            stitched(cv, np.broadcast_to(P.hexf(IV), cv.img.shape), flame(p + 0.5 + 0.15 * np.sin(q * 9), q - H * 0.6, (0.62,), 0.16, 0.0) * on, q, s, 0.7)
            stitched(cv, np.broadcast_to(P.hexf(GOLD), cv.img.shape), flame(p + 50, q - H * 0.6, (0.74, 0.66), 0.27, 0.0) * on, q, s)
        elif ivory is None:
            seme(cv, s, up, border + 0.08)
        if border:
            KL.lay_border(cv, up, s, band=border, dark=BAND_G)
        for o in (border + 0.03,):
            e = np.exp(-((up - o) / 0.012) ** 2)
            cv.img = L.mix(cv.img, GOLD_L, e * 0.8)
            cv.hgt = cv.hgt + e
    return f


def lay_dag(field, mark):
    """A dag of the hem: cloth inside a gold braid that follows its round end, a small mark, gold fringe below. (V 0 = the fringe's ends.)"""
    def f(cv):
        r = np.random.default_rng(3)
        x = np.abs(cv.U - 0.5) * 2
        v = cv.V
        rim = smooth(0.70, 0.80, np.maximum(x * 0.98, (1 - (v - 0.30) / 0.42) * (1 + 0.0 * x)))
        cv.img = L.mix(cv.img, field, np.ones_like(v))
        cv.mul(0.92 + 0.16 * noise(cv, 0.02, 4))
        cv.img = L.mix(cv.img, GOLD, rim)
        tw = np.sin((cv.sv + cv.su) / 0.020 * math.pi)
        cv.mul(1 + rim * 0.18 * tw)
        a, b = (cv.U - 0.5) * cv.W, (v - 0.68) * cv.H
        rr, th = np.hypot(a, b), np.arctan2(a, b)
        k = 1 - smooth(-0.006, 0.006, rr - 0.034 - 0.036 * np.abs(np.cos(th * 4)) ** 3)
        cv.img = L.mix(cv.img, mark, k)
        n = 13
        t = r.uniform(0.70, 1.15, n)[np.clip((cv.U * n).astype(int), 0, n - 1)] * (0.62 + 0.48 * np.abs(np.sin(cv.U * n * math.pi)))
        fr = 1 - smooth(0.27, 0.31, v)
        col = np.broadcast_to(P.hexf(GOLD_L), cv.img.shape) * (t * (0.62 + 0.55 * v / 0.3).clip(0, 1.05))[..., None]
        cv.img = cv.img * (1 - fr[..., None]) + col * fr[..., None]
        cv.mul(1 - 0.5 * np.exp(-((v - 0.31) / 0.02) ** 2))
        cv.hgt = cv.hgt + 0.9 * rim + 0.8 * k + 0.7 * t * fr
    return f


def lay_feather(tip):
    """An ostrich feather: a pale quill, fine barbs that curl away from it, denser and shaded inside. (U round it, V along it, 1 = the tip.)"""
    def f(cv):
        r = np.random.default_rng(8)
        d = np.abs(np.modf(cv.U * 2 + 0.5)[0] - 0.5) * 2  # 0 = the quill, on both faces
        n, g = noise(cv, 0.16, 3), noise(cv, 0.05, 4)
        a = cv.sv / 0.026 - d * 7.0 * (0.8 + 0.4 * d) + 0.5 * n  # barbs lean up and out
        b = 0.5 + 0.5 * np.sin(a * math.pi)
        lock = np.sin(a * math.pi / 5.3 + 2.0 * g)  # and cling together in locks
        cv.mul((0.90 + 0.10 * b) * (0.94 + 0.09 * lock * d) * (0.80 + 0.24 * smooth(0.0, 0.8, d)) * (0.80 + 0.22 * smooth(0.0, 0.35, cv.V)))
        cv.img = L.mix(cv.img, tip, smooth(0.60, 0.95, cv.V + 0.10 * d + 0.06 * n) * 0.92)
        cv.img = L.mix(cv.img, "#F3E9CF", np.exp(-(d / 0.07) ** 2) * (1 - 0.6 * cv.V))
        cv.hgt = cv.hgt + 0.30 * b + 0.5 * lock * d + 1.0 * np.exp(-(d / 0.08) ** 2)
    return f


def lay_enamel(col, mark="sun"):
    """A boss: a gilt rim, a champleve field of enamel, a small gilt sun in it. (Its picture is a square seen from above.)"""
    def f(cv):
        x, y = (cv.U - 0.5) * 2 * KL.DISC, (cv.V - 0.5) * 2 * KL.DISC
        rho, th = np.hypot(x, y), np.arctan2(y, x)
        n = noise(cv, 0.02, 5)
        k = 1 - smooth(0.70, 0.74, rho)
        cv.img = cv.img * (1 - k[..., None]) + (np.broadcast_to(P.hexf(col), cv.img.shape) * (0.92 + 0.12 * n + 0.22 * (y - x))[..., None]) * k[..., None]
        s = 0.24 + 0.24 * np.abs(np.cos(th * 4)) ** 3
        g = 1 - smooth(s - 0.03, s + 0.03, rho)
        cv.img = L.mix(cv.img, GOLD_L, g)
        cv.img = L.mix(cv.img, GOLD_D, np.exp(-((rho - s - 0.03) / 0.03) ** 2) * k * 0.7)
        cv.mul(1 - 0.45 * np.exp(-((rho - 0.73) / 0.03) ** 2))
        cv.hgt = cv.hgt + 0.8 * g - 0.7 * k
        cv.img = L.mix(cv.img, "#FFF6E0", np.exp(-(np.hypot(x + 0.30, y - 0.34) / 0.10) ** 2) * k * 0.55)
    return f


def lay_gilt(seed=1, bands=()):
    """Gilt brass: worn to the red on its edges, dark in the grooves (`bands` = places along V)."""
    def f(cv):
        n = noise(cv, 0.06, seed)
        cv.mul(0.94 + 0.12 * n)
        cv.img = L.mix(cv.img, GOLD_L, smooth(0.35, 0.8, n) * 0.35)
        for b in bands:
            e = np.exp(-((cv.V - b) / 0.018) ** 2)
            cv.mul(1 - 0.55 * e)
            cv.hgt = cv.hgt - 0.8 * e
    return f


def lay_chamfron(cv):
    """The gilt chamfron: a fluted ridge, engraved scroll along both edges, a crimson leather lining at the rim."""
    n = noise(cv, 0.05, 2)
    d = np.minimum(np.minimum(cv.sv, cv.H - cv.sv), cv.edge)
    cv.mul(0.96 + 0.10 * n)
    x = np.abs(cv.su)
    cv.mul(1 + 0.22 * np.exp(-(x / 0.018) ** 2) - 0.30 * np.exp(-((x - 0.045) / 0.012) ** 2))
    cv.hgt = cv.hgt + np.exp(-(x / 0.025) ** 2)
    y = (d - 0.115) / 0.050
    along = np.where(cv.edge < np.minimum(cv.sv, cv.H - cv.sv), cv.sv, cv.su) / 0.12
    w = np.exp(-((y - 0.70 * np.sin(along * 1.3 * math.pi)) / 0.24) ** 2) * (np.abs(y) < 1.5)
    cv.img = L.mix(cv.img, GOLD_D, w * 0.45)
    cv.hgt = cv.hgt - 0.6 * w
    for o in (0.058, 0.175):
        e = np.exp(-((d - o) / 0.007) ** 2)
        cv.img = L.mix(cv.img, GOLD_D, e * 0.85)
        cv.hgt = cv.hgt - 0.5 * e


def lay_banner(cv):
    """The trumpet's banner: ivory silk quartered with crimson, the sun in the middle, a gold border. (V 0 = the lower edge.)"""
    x, y = cv.U - 0.5, cv.V - 0.5
    q = (x * y) > 0
    cv.img = np.where(q[..., None], P.hexf(CR), P.hexf(IV)) * (0.95 + 0.10 * noise(cv, 0.08, 4))[..., None]
    d = np.minimum(np.minimum(cv.U, 1 - cv.U) * cv.W, np.minimum(cv.V, 1 - cv.V) * cv.H)
    r = min(cv.W, cv.H) * 0.90
    T = pic("crest", crest_tile)
    s = sample(T, x * cv.W / r + 0.5, y * cv.H / r + 0.5)
    stitched(cv, s[..., :3] / np.maximum(s[..., 3:], 1e-3), s[..., 3], cv.su + cv.sv, cv.su)
    e = np.exp(-((d - 0.022) / 0.014) ** 2)
    cv.img = L.mix(cv.img, GOLD, e)
    cv.hgt = cv.hgt + e


def lay_shield(cv):
    """The enamelled shield on the flank: parted crimson and ivory, the sun across the line, a gilt rim with rivets."""
    d = np.minimum(np.minimum(cv.sv, cv.H - cv.sv), cv.edge)
    k = smooth(0.050, 0.058, d)
    fld = np.where((cv.su > 0)[..., None], P.hexf("#9A1B24"), P.hexf("#E2D6B8")) * (0.94 + 0.10 * noise(cv, 0.05, 6) + 0.10 * (cv.V - 0.5))[..., None]
    cv.img = cv.img * (1 - k[..., None]) + fld * k[..., None]
    r = cv.W * 0.86
    s = sample(pic("crest", crest_tile), cv.su / r + 0.5, (cv.sv - cv.H * 0.56) / r + 0.5)
    stitched(cv, s[..., :3] / np.maximum(s[..., 3:], 1e-3), s[..., 3] * k, cv.su * 0, cv.sv * 0)
    cv.mul(1 - 0.5 * np.exp(-((d - 0.055) / 0.008) ** 2))
    cv.hgt = cv.hgt + 0.9 * (1 - k)


def lay_scrolltube(cv):
    """The proclamation's tube: tooled oxblood leather, gilt bands, a seam. (U round it, V along it.)"""
    n = noise(cv, 0.05, 3)
    cv.mul(0.92 + 0.14 * n)
    y = cv.sv / 0.13
    a, b = cv.U * 6 + y, cv.U * 6 - y
    m = np.minimum(np.abs(a - np.round(a)), np.abs(b - np.round(b)))
    e = np.exp(-(m / 0.06) ** 2)
    cv.mul(1 - 0.45 * e)
    q = np.hypot(np.abs(a - np.floor(a) - 0.5), np.abs(b - np.floor(b) - 0.5))
    cv.img = L.mix(cv.img, GOLD, 1 - smooth(0.12, 0.17, q))
    cv.hgt = cv.hgt - 0.5 * e + (q < 0.15) * 0.8


def lay_paper(cv):
    n = noise(cv, 0.04, 3)
    cv.mul(0.93 + 0.10 * n)
    cv.img = L.mix(cv.img, "#A78C5A", smooth(0.80, 1.0, np.abs(cv.V - 0.5) * 2) * 0.5)
    cv.hgt = cv.hgt + 0.3 * n


# the sign tooled and gilt on the flaps (x 0..1 toward the head, y 0..1 up)
def sunsign(d, at):
    c, asp = (0.5, 0.50), 0.62

    def pt(r, a):
        return at(c[0] + r * math.cos(a), c[1] + r * math.sin(a) / asp * 0.72)
    for k in range(16):
        a = k * math.pi / 8
        d.polygon([pt(0.30, a - 0.13), pt(0.50 if k % 2 == 0 else 0.44, a), pt(0.30, a + 0.13)], fill=255)
    d.polygon([pt(0.285, t) for t in np.linspace(0, 2 * math.pi, 40)], fill=255)


def sunsign_cut(d, at):
    c, asp = (0.5, 0.50), 0.62

    def pt(r, a):
        return at(c[0] + r * math.cos(a), c[1] + r * math.sin(a) / asp * 0.72)
    d.line([pt(0.255, t) for t in np.linspace(0, 2 * math.pi, 40)], fill=255, width=int(0.014 * at.s))
    p, q = np.array(pt(0.225, math.radians(217))), np.array(pt(0.205, math.radians(37)))
    u = unit(q - p)
    n, ln, w = np.array([-u[1], u[0]]), np.linalg.norm(q - p), 0.125 * at.s
    d.polygon([tuple(p + u * t * ln + n * r * w) for t, r in HORN] + [tuple(p + u * t * ln - n * r * w) for t, r in HORN[::-1]], fill=255)


def styles():
    st = base_styles(CR, CR_D, motif=lambda front: lay_tooled(front, sunsign, sunsign_cut, box=(-0.29, 0.13, 0.10, 0.80), raised="#C9A04C", ground="#260E0A"))
    for k in ("flap-1", "flap1", "flap", "knee", "leathers", "hanger"):
        st[k]["col"] = OX
    st["seat"]["col"], st["padded"]["col"] = "#6E1C20", "#64181D"
    for k in ("cantle", "pommel"):
        st[k] = leather("#6A1A1F", 31, layers=([lay_tooled(1, sunsign, sunsign_cut, box=(-0.19, 0.19, 0.10, 0.88), raised="#CDA552", ground="#2C0B0D")] if k == "cantle" else [])
                        + [lay_light_rim(0.055, GOLD)], stitch=False, rub=0.12)
    st["stirrup"] = dict(kind="brass", col="#B48A3C", patina=0.45)
    st["nail"] = dict(kind="brass", col=GOLD, patina=0.35)
    plain = dict(weave=0.0, fold_amount=0.0, mottle=0.0, slub=0.0)
    for sd in (-1, 1):
        st[f"rug{sd}"] = cloth(IV if VARIANT == "v1b" and sd > 0 else CR, [lay_front(sd), ZL.lay_wear(0.10, 0.10)], **dict(plain, fold_amount=0.42))
        st[f"hind{sd}"] = cloth(CR, [lay_hind(sd), lay_road_dust(0.12), ZL.lay_wear(0.10, 0.10)], **plain)
    st["rug"] = cloth("#4A1015", [], **plain)
    st["lining"] = cloth("#8C7A52", [], weave=0.10, fold_amount=0.0)
    st["chest"] = cloth(CR, [lay_panel("chest", 0.17, 0.19)], **plain)
    st["neck"] = cloth(CR, [lay_panel("neck", 0.15, None, None)], **plain)
    st["dag0"] = cloth(CR, [lay_dag(CR, GOLD_L)], **plain)
    st["dag1"] = cloth(IV, [lay_dag("#CDBE99", "#A8741F")], **plain)
    st["feather"] = cloth("#EDE4CE", [lay_feather("#F0D48C")], **plain)
    st["feather2"] = cloth("#A01F29", [lay_feather("#D0484A")], **plain)
    st["gilt"] = dict(kind="brass", col=GOLD, patina=0.30, layers=[lay_gilt(1)])
    st["tube"] = dict(kind="brass", col="#D1A349", patina=0.22, layers=[lay_gilt(2)])
    st["bellin"] = dict(kind="brass", col="#B98A35", patina=0.25, layers=[lambda cv: cv.mul(0.25 + 0.85 * cv.V ** 1.3)])
    st["bell"] = dict(kind="brass", col="#CDA04A", patina=0.30, layers=[lay_bell()])
    st["chamfron"] = dict(kind="brass", col=GOLD, patina=0.30, layers=[lay_chamfron])
    st["enamel"] = dict(kind="brass", col="#D0A44C", patina=0.25, layers=[lay_enamel("#A01A26")])
    st["enamel2"] = dict(kind="brass", col="#D0A44C", patina=0.25, layers=[lay_enamel("#22386E")])
    st["shield"] = dict(kind="brass", col="#CDA04A", patina=0.30, layers=[lay_shield])
    st["banner"] = cloth(IV, [lay_banner], **plain)
    st["scroll"] = leather(OX, 5, layers=[lay_scrolltube], stitch=False, rub=0.2)
    st["paper"] = cloth("#E3D5AE", [lay_paper], **plain)
    st["seal"] = cloth("#7A121B", [], **plain)
    st["ribbon"] = cloth(CR, [KL.lay_ribbon(GOLD)], **plain)
    st["ribbonk"] = st["ribbon"]
    st["ribbon2"] = cloth("#D8C08A", [KL.lay_ribbon("#A6751F")], **plain)
    st["breast"] = leather(OX, 12, layers=[lay_light_rim(0.030, GOLD), L.lay_stitches((0.048,), seed=3)], stitch=False, rub=0.15)
    st["cord"] = cloth(GOLD, [lay_cord], **plain)
    return st


def lay_cord(cv):
    """Twisted gold cord. (U round it, V along it.)"""
    a = np.modf(cv.sv / 0.055 + cv.U + 50)[0]
    b = np.sin(math.pi * a) ** 0.6
    cv.mul(0.45 + 0.70 * b)
    cv.img = L.mix(cv.img, GOLD_L, np.clip(b - 0.7, 0, 1) * 1.5)
    cv.hgt = cv.hgt + 1.4 * b


class Herald(Merchant):
    CANTLE, POMMEL, BOW_SLOT = (3.94, 0.60, 9), (3.94, 0.42, 10), "hide"
    HEM_FRONT = 1.74, 2.30

    def rug_low(self, z):
        a, b = self.HEM_FRONT
        return a + (b - a) * smooth(-1.0, -0.25, z) + 0.16 * smooth(-1.42, -1.82, z)

    def skirt(self):
        """The parent's blanket; its front edge ends inside the elbow, not on the leg's far side (from ahead its corner stuck out there)."""
        super().skirt()
        for p in self.st.pieces:
            if p.name in ("rug1", "rug-1"):
                i = 0 if p.name == "rug1" else -1
                for row in p.rows:  # (Blender's axes: z is up)
                    q = row[i]
                    if q.z < 2.6:
                        q.x = math.copysign(max(abs(q.x), 0.62), row[5].x)

    # ------------------------------------------------------------------------------------------------ the haunches
    # the cloth's lower edge from above, front to tail (+X side), and its height
    HEM = np.array([(0.96, 0.36), (1.07, 0.62), (1.15, 0.95), (1.14, 1.28), (1.05, 1.60), (0.86, 1.84), (0.60, 1.97), (0.30, 1.98)])
    HEM_Y = (1.86, 1.70, 1.58, 1.52, 1.52, 1.56, 1.62, 1.68)
    WAVE = 0.40  # studs from fold to fold
    DEEP = 0.175  # how deep a fold is at the hem

    def hind_rows(self):
        """The haunch cloth on the +X side: points (rows from the hem up, columns front to tail), outward normals, folds 0..1."""
        from scipy.ndimage import gaussian_filter1d, maximum_filter1d
        m = self.st.m
        bv = L.BVHTree.FromPolygons([L.Vector(q) for q in m.pos.tolist()], L.face_mask(m, self.coat).tolist())
        q = np.linspace(0, 1, len(self.HEM))
        from scipy.interpolate import CubicSpline
        cs, t = CubicSpline(q, self.HEM), np.linspace(0, 1, 400)
        fine = cs(t)
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(fine, axis=0), axis=1))])
        n = 4 * int(round(s[-1] / self.WAVE)) + 1
        S = np.linspace(0, s[-1], n)
        H = np.stack([np.interp(S, s, fine[:, k]) for k in range(2)], 1)
        c = S / S[-1]
        hemy = np.interp(np.interp(S, s, t), q, self.HEM_Y)
        A = np.interp(c, (0, 0.12, 0.62, 1), (0.33, 0.45, 1.25, 1.47))
        ys = np.arange(3.72, 1.40, -0.03)
        E = np.zeros((len(ys), n))
        top = np.zeros(n)
        D = unit(H - np.stack([0 * A, A], 1))
        for i in range(n):
            d = V(D[i, 0], 0, D[i, 1])
            top[i] = bv.ray_cast(L.Vector((0.02, 6, A[i])), L.Vector((0, -1, 0)), 6)[0][1]
            for j, y in enumerate(ys):
                if y > top[i]:
                    continue
                far = 3.0
                hit = bv.ray_cast(L.Vector((d * far + V(0, y, A[i])).tolist()), L.Vector((-d).tolist()), far)
                E[j, i] = far - hit[3] if hit[0] else 0
        E = np.maximum.accumulate(E, 0)
        E = np.maximum(E, gaussian_filter1d(maximum_filter1d(E, 3, axis=1), 1.2, axis=1))
        E = np.maximum(E, gaussian_filter1d(E, 2.0, axis=0) * (E > 0))
        reach = np.linalg.norm(H - np.stack([0 * A, A], 1), axis=1)
        nr = 11
        P0, F, U = np.zeros((nr, n, 3)), np.zeros((nr, n)), np.zeros((nr, n, 3))
        ph = S / self.WAVE * 2 * math.pi + 0.55 * np.sin(S * 2.3)
        wave = 0.5 - 0.5 * np.cos(ph)
        big = 0.80 + 0.20 * np.sin(S * 3.1 + 1)
        for i in range(n):
            on = E[:, i] > 0
            y, e = ys[on], E[on, i] + 0.012 + 0.023 * smooth(0.60, 0.78, A[i] + D[i, 1] * E[on, i])  # (it lies under the saddle's pad)
            low = 2.75 - y
            e = np.maximum(e, e.max() * 0 + e + (reach[i] - e) * smooth(0.0, 1.15, low))
            e = np.maximum.accumulate(e)
            y, e = np.concatenate([[top[i] + 0.012 + 0.023 * float(smooth(0.60, 0.78, A[i]))], y]), np.concatenate([[0.0], e])
            keep = y >= hemy[i] - 0.02
            y, e = y[keep], e[keep]
            y[-1] = hemy[i]
            ln = np.concatenate([[0], np.cumsum(np.hypot(np.diff(y), np.diff(e)))])
            v = np.linspace(0, 1, nr) ** 0.92
            yy, ee = np.interp(v * ln[-1], ln, y), np.interp(v * ln[-1], ln, e)
            k = smooth(2.95, hemy[i], yy) ** 0.8
            F[:, i] = wave[i] * k
            U[:, i] = np.stack([D[i, 0] * ee, yy, A[i] + D[i, 1] * ee], -1)
            ee = ee + self.DEEP * wave[i] * big[i] * k
            P0[:, i] = np.stack([D[i, 0] * ee, yy, A[i] + D[i, 1] * ee], -1)
        P0, F, U = P0[::-1], F[::-1], U[::-1]
        # the inner edge lies in under the tail, clear of its root
        P0[:, :, 0] = np.maximum(P0[:, :, 0], np.where(np.arange(n) > n - 4, 0.14, 0)[None] * smooth(3.45, 3.2, P0[:, :, 1]))
        N = L.grid_normals(P0, V(1, 0.2, 0.6))
        return P0, N, F, S, U

    def hind_bind(self, sd):
        """The top goes with the croup's skin; below, the flank half with the spine and the rear half with the thigh (its hem a little with
        the shin): the cloth goes to and fro with the leg and never crosses it."""
        b = self.st.m.em_bones
        side = "Right" if sd > 0 else "Left"
        hip, shin, sp = (b.index("tripo::" + n) for n in (f"1_{side}_Limb_0", f"1_{side}_Limb_1", "Spine_0"))
        sp1 = b.index("tripo::Spine_1")
        own = np.sign(self.st.m.pos[:, 0]) == sd
        near = L.surface_bind(self.st, self.croup_skin & (own | (np.abs(self.st.m.pos[:, 0]) < 0.12)), 16)
        ridge = L.surface_bind(self.st, self.spine_skin, 16)

        def skin(pos):  # on the spine both halves take the same weights: the sun's two halves never part
            j = smooth(0.30, 0.06, np.abs(pos[:, 0]))[:, None]
            return near(pos) * (1 - j) + ridge(pos * [0, 1, 1]) * j

        def f(pos):
            k = smooth(3.15, 2.45, pos[:, 1])
            r = smooth(0.35, 1.55, pos[:, 2])
            w = np.zeros((len(pos), len(b)))
            low = 0.80 * smooth(2.35, 1.65, pos[:, 1]) * smooth(1.15, 1.65, pos[:, 2])
            hipw = 0.18 + 0.82 * r
            w[:, hip] = hipw * (1 - low)
            w[:, shin] = hipw * low
            w[:, sp1] = (1 - hipw) * smooth(0.9, 0.3, pos[:, 2])
            w[:, sp] = 1 - w.sum(1)
            return skin(pos) * (1 - k)[:, None] + w * k[:, None]
        f.keep = self.croup_skin
        return f

    def hind(self):
        st = self.st
        P0, N, F, S, U = self.hind_rows()
        self.hind_pts = P0
        self.spine_skin = self.croup_skin & (np.abs(self.st.m.pos[:, 0]) < 0.30)
        # what lies under the leather behind the saddle is pressed down there, so no tip of it comes through; the halves lap on the spine
        z1, end = 0.62, float(self.br(0.60, 78)[0][1])
        sunk = smooth(z1 + 0.06, z1 - 0.06, P0[..., 2]) * smooth(end - 0.05, end + 0.12, P0[..., 1])
        P0 = P0 - N * (0.055 * sunk)[..., None]
        # by the tail's root it lies close (a long cape rests there); on the spine it stands a little prouder, so no pose bares the coat
        z, x = P0[..., 2], P0[..., 0]
        P0 = P0 - N * (0.034 * smooth(1.44, 1.54, z) * smooth(0.30, 0.16, x) * smooth(3.10, 3.25, P0[..., 1]))[..., None]
        P0[..., 1] += 0.018 * smooth(0.16, 0.0, x) * smooth(1.40, 1.25, z) * smooth(0.55, 0.68, z)
        P0[-1, :, 0] = -0.022
        for sd in (-1, 1):
            m, b = V(sd, 1, 1), self.hind_bind(sd)
            g = (P0 * m)[:, ::sd]
            p = st.grid(f"hind{sd}", g, "felt", f"hind{sd}", b, "Kapa", inside=V(0, 2.6, 0.9), uv="norm", dens=1.12)
            p.soft = True
            p.extra = (F[:, ::sd], S[::sd])
            t = np.zeros(g.shape[:2], bool)
            t[0] = True
            t |= sunk[:, ::sd] > 0.4
            p.turned = t.ravel()
            # the lining: what a low camera sees of the inside
            q = np.concatenate([U[:1] - V(0, 0.10, 0), U[1:7:2]])  # (it hangs straight, behind the folds)
            out = unit(np.median(N[1:7], 0) * V(1, 0, 1))
            q = q - out[None] * 0.045
            back = st.grid(f"hindin{sd}", (q * m)[:, ::2][:, ::sd], "felt", "lining", b, "Kapa", inside=V(sd * 8, 2.6, 5), uv="norm", dens=0.35, share="hindin")
            back.turned = np.ones(len(back.rows) * len(back.rows[0]), bool)
            self.dags(f"hd{sd}", (P0 * m)[0], (N * m)[0], b, "Kapa", seed=sd + 3)
        # a gold cord on the rear edge of that leather, where the cloth comes out from under it: it ends at the sun's upper edge
        c, n = self.br(0.612, np.linspace(-78, 78, 13), 0.085)
        st.tube("padcord", c, 0.034, "felt", "cord", self.b_saddle, "Siodlo", sides=4, share="cord", dens=1.5)

    def dags(self, name, path, nrm, bind, part, seed=0, step=0.285, ln=0.30, out=None):
        """The hem cut into round-ended dags, crimson and ivory in turn, each with a gold braid and fringe."""
        r = np.random.default_rng(60 + seed)
        path, nrm = np.asarray(path), np.asarray(nrm)
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
        k = max(2, int(round(s[-1] / step)))
        w = s[-1] / k
        at = lambda x, A: np.array([np.interp(x, s, A[:, j]) for j in range(3)])  # noqa: E731
        for i in range(k):
            x = (i + 0.5) * w
            p, n = at(x, path), unit(at(x, nrm))
            t = unit(at(x + w * 0.45, path) - at(x - w * 0.45, path))
            d = np.cross(t, n)
            d = d * np.sign(-d[1] if out is None else d @ np.array(out))
            d = unit(d + V(0, -0.5, 0) if out is None else d)
            h = ln * r.uniform(0.92, 1.08)
            o = 0.010 + 0.014 * (i % 2)
            rows = [[p + n * (o + b * 0.030 + 0.03 * v) + d * h * v + t * w * 0.55 * q * u for u, b in ((-1, 0), (0, 1), (1, 0))]
                    for v, q in ((1.0, 0.30), (0.74, 0.78), (0.36, 1.0), (-0.10, 1.0))]
            b = bind(p[None])
            self.st.grid(f"{name}{i}", np.array(rows), "felt", f"dag{(i + seed) % 2}", lambda pos, b=b: np.repeat(b, len(pos), 0), part, uv="norm",
                         inside=p - n * 3, share=f"dag{(i + seed) % 2}", dens=2.0)
            self.st.pieces[-1].turned = np.ones(12, bool)
            self.st.pieces[-1].soft = True

    def tassels(self, name, path, nrm, bind, part, step, ln=0.17, seed=0, out=None):
        self.dags(name, path, nrm, bind, part, seed=seed + 1, out=out)

    # ------------------------------------------------------------------------------------------------ the flank's shield
    def bag(self, sd, bind):
        """An enamelled shield hung over the place where the cloth swells over the old stirrup."""
        st, m = self.st, V(sd, 1, 1)
        zz = -1.215
        x = float(self.out(zz)) + 0.045
        keep = lambda pos: bind(np.repeat(np.array([[x * sd, 2.45, zz]]), len(pos), 0))  # noqa: E731
        rows = []
        for y, w, o in ((2.05, 0.02, 0.02), (2.13, 0.105, 0.045), (2.26, 0.185, 0.065), (2.42, 0.215, 0.070), (2.57, 0.215, 0.060)):
            rows.append([V(x + o - 0.045 * abs(u) ** 2, y + 0.025 * abs(u) * (y > 2.5), zz + w * u) for u in (-1, -0.5, 0, 0.5, 1)])
        P0 = np.array(rows)
        N = L.grid_normals(P0, V(1, 0, 0))
        st.plate(f"shield{sd}", (P0 * m)[:, ::sd], "nail", "shield", keep, "Ozdoby", (N * m)[:, ::sd], thick=0.05, dens=2.0, uv="norm", share=f"shield{sd}")
        st.pieces[-1].turned[:] = True
        self.boss(f"shieldn{sd}", (V(x + 0.045, 2.64, zz)) * m, V(sd, 0, 0), 0.060, keep, "Ozdoby", "gilt")

    def boss(self, name, p, n, r, bind, part, style="enamel", m=10):
        """A round boss, its picture seen from above."""
        n = unit(n)
        a = unit(np.cross(V(0, 1, 0) if abs(n[1]) < 0.9 else V(0, 0, 1), n))
        b = np.cross(n, a)
        rows, disc = [], []
        for h, q in ((-0.10, 1.05), (0.20, 1.0), (0.36, 0.74), (0.30, 0.68), (0.46, 0.02)):
            t = np.linspace(0, 2 * math.pi, m + 1)[:-1]
            rows.append([p + n * h * r + (a * math.cos(z) + b * math.sin(z)) * q * r for z in t])
            disc.append([(q * math.cos(z), q * math.sin(z)) for z in t])
        g = self.st.grid(name, np.array(rows), "nail", style, bind, part, closed=True, uv="norm", inside=p - n * 4 * r, share="boss" + style, dens=2.0)
        if style.startswith("enamel"):
            g.disc, g.W, g.H = disc, 0.30, 0.30
        g.turned = np.ones(len(rows) * m, bool)

    # ------------------------------------------------------------------------------------------------ chest and neck
    def chest_cloth(self):
        """The front of the caparison: brocade across the breast with a dagged hem, a gilt-edged strap with enamel bosses and bells over it."""
        st = self.st
        a = np.linspace(-58, 58, 25)
        f = np.abs(a) / 80
        hem, top = 2.46 + 0.42 * f ** 1.5, 3.20 + 0.66 * f ** 1.6
        wave = 0.5 - 0.5 * np.cos(np.arange(25) * math.pi / 2)
        rows, nn = [], []
        for q in np.linspace(0, 1, 6):
            p, n = self.ch(hem + (top - hem) * q, a, 0.040 + 0.055 * wave * (1 - q) ** 1.2)
            rows.append(p)
            nn.append(n)
        q = st.grid("chest", np.array(rows), "felt", "chest", self.b_chest, "Napiersnik", uv="norm", inside=V(0, 3, -0.8), fold=np.outer((1 - np.linspace(0, 1, 6)), wave) - 0.4)
        q.soft = True
        self.dags("cd", rows[0], nn[0], self.b_chest, "Napiersnik", seed=8, step=0.25, ln=0.25)
        a = np.linspace(-62, 62, 17)
        f = np.abs(a) / 80
        y = 3.16 + 0.68 * f ** 1.6
        rows, nn = zip(*[self.ch(y + d, a, o) for d, o in ((-0.070, 0.075), (0, 0.095), (0.070, 0.075))])
        st.plate("breast", np.array(rows), "hide", "breast", self.b_chest, "Napiersnik", np.array(nn), thick=0.05, dens=1.2)
        for i, q in enumerate((-50, -34, -17, 0, 17, 34, 50)):
            p, n = self.ch(3.16 + 0.68 * (abs(q) / 80) ** 1.6, q, 0.100)
            bb = self.rigid(p, self.chest_skin)
            self.boss(f"boss{i}", p, n, 0.155 if q == 0 else 0.095, bb, "Napiersnik", "enamel2" if i % 2 else "enamel", m=12 if q == 0 else 8)
        for i, q in enumerate((-42, -25.5, -8.5, 8.5, 25.5, 42)):
            p, n = self.ch(3.16 + 0.68 * (abs(q) / 80) ** 1.6 - 0.075, q, 0.10)
            bb = self.rigid(p, self.chest_skin)
            k = 1.15
            self.lathe(f"bell{i}", p - V(0, 0.075 * k, 0) + n * 0.02, [(yy * k, rr * k) for yy, rr in ((-0.055, 0.04), (-0.02, 0.066), (0.02, 0.066),
                       (0.05, 0.045), (0.075, 0.018))], "nail", "bell", bb, "Dzwonki", 7, caps=(-0.066 * k, None), share="bell", dens=2.0)

    def neck_cloth(self):
        """The neck's housing: brocade over the crest and the mane, a cord along the crest, its lower edge dagged."""
        st = self.st
        s = np.linspace(0.345, 0.97, 9)
        t = np.linspace(-0.96, 0.96, 13)
        wave = 0.5 - 0.5 * np.cos(np.arange(9) * math.pi / 2)
        off = 0.045 + 0.05 * wave[:, None] * np.abs(t)[None] ** 2
        P0, N = self.nk(s[:, None], t[None], off)
        g = np.concatenate([P0[:, ::-1][:, :0], P0], 1)
        b = L.surface_bind(st, self.neck_skin, 14)
        for sd in (-1, 1):
            h = g[:, 6:] if sd > 0 else g[:, 6::-1]
            nn = N[:, 6:] if sd > 0 else N[:, 6::-1]
            rows, nr = h.transpose(1, 0, 2)[::-1], nn.transpose(1, 0, 2)[::-1]  # from the hem up to the crest
            q = st.grid(f"neck{sd}", rows if sd > 0 else rows[:, ::-1], "felt", "neck", b, "Szyja", uv="norm", inside=V(0, 4.2, -1.7), share="neck")
            q.soft = True
            self.dags(f"nd{sd}", rows[0], nr[0], b, "Szyja", seed=30 + sd, step=0.22, ln=0.20)
        st.tube("crest", P0[:, 6] + N[:, 6] * 0.02, 0.030, "felt", "cord", b, "Szyja", sides=4, share="cord", dens=1.5)

    # ------------------------------------------------------------------------------------------------ the head
    def chamfron(self):
        st, b = self.st, self.b_head
        ss_ = np.array([0.10, 0.20, 0.34, 0.48, 0.60, 0.72, 0.84, 0.95])
        hw = np.array([0.10, 0.24, 0.32, 0.33, 0.33, 0.40, 0.48, 0.42])
        ts = np.linspace(-1, 1, 9)
        P0, N = self.fc(ss_[:, None], hw[:, None] * ts[None], 0.05)
        P0 = P0 + N * (0.030 * np.exp(-(ts / 0.25) ** 2))[None, :, None]
        st.plate("chamfron", P0, "plate", "chamfron", b, "Naczolek", N, thick=0.045, roll=0.012, dens=1.5)
        p, n = self.fc(0.70, 0.0, 0.085)
        self.boss("brow", p, n, 0.150, b, "Naczolek", "enamel", m=12)
        for sd in (-1, 1):
            p, n = self.fc(0.86, 0.36 * sd, 0.065)
            self.boss(f"temple{sd}", p, n, 0.070, b, "Naczolek", "enamel2", m=8)
        self.plume()

    def feather(self, i, root, d0, side, ln, wide, curl, style, bind, m=8):
        """One ostrich feather: a flat tapering body that rises along d0 and curls over at its tip, its rim ragged."""
        r = np.random.default_rng(100 + i)
        nr = 13
        pts, d, p = [], unit(d0), np.array(root, float)
        back = unit(V(side * 0.75, 0, 0.62))
        for k in range(nr):
            q = k / (nr - 1)
            pts.append(p.copy())
            a = curl * (0.25 * q + 0.75 * q ** 3.2) * 1.25
            d = unit(unit(d0) * math.cos(a) + back * math.sin(a))
            p = p + d * ln / (nr - 1)
        pts = np.array(pts)
        T = unit(np.gradient(pts, axis=0))
        prof = np.interp(np.linspace(0, 1, nr), (0, 0.10, 0.30, 0.62, 0.86, 1), (0.10, 0.45, 0.88, 1.16, 1.10, 0.02))
        rows = []
        for k, (c, t) in enumerate(zip(pts, T)):
            f = unit(np.cross(t, unit(np.cross(back, t))))  # its face
            x = np.cross(t, f)
            w = wide * prof[k]
            ring = []
            for z in np.linspace(0, 2 * math.pi, m + 1)[:-1]:
                rag = 1 + (r.uniform(0.05, 0.16) if k % 2 else r.uniform(-0.10, 0.0)) * abs(math.cos(z)) ** 3
                ring.append(c + (x * math.cos(z) * rag + f * math.sin(z) * 0.34) * w - t * 0.045 * (k % 2) * abs(math.cos(z)) * (0 < k < nr - 1))
            rows.append(ring)
        g = self.st.grid(f"feather{i}", np.array(rows), "felt", style, bind, "Pioropusz", closed=True, uv="norm", share=style, dens=1.4, inside=pts[4])
        g.tube_path = [L.vec(q) for q in pts]
        g.soft = True

    def plume(self):
        """Five feathers in a gilt socket on the poll: three tall ivory ones, two crimson ones low at the sides."""
        b = self.b_head
        p, n = self.fc(0.93, 0.0, 0.05)
        up = unit(V(0, 1, 0.10))
        self.lathe("socket", p, ((-0.05, 0.13), (0.02, 0.15), (0.06, 0.10), (0.17, 0.085), (0.21, 0.13), (0.25, 0.125)), "nail", "gilt", b, "Naczolek", 8,
                   axis=up, caps=(None, 0.22), dens=1.3, share="gilt1")
        r = p + up * 0.20
        for i, (dx, dz, side, ln, w, curl, sty) in enumerate(((0.0, 0.02, 0.0, 1.95, 0.27, 1.75, "feather"), (0.74, 0.10, 1.0, 1.95, 0.26, 1.6, "feather"),
                                                          (-0.74, 0.10, -1.0, 1.95, 0.26, 1.6, "feather"), (1.62, 0.02, 1.0, 1.60, 0.23, 1.5, "feather2"),
                                                          (-1.62, 0.02, -1.0, 1.60, 0.23, 1.5, "feather2"))):
            self.feather(i, r + V(dx * 0.10, 0, 0.03 * i), V(dx, 1, dz), side, ln, w, curl, sty, b)

    # ------------------------------------------------------------------------------------------------ the herald's things
    def trumpet3(self):
        """The trumpet, slung along the right haunch with its bell to the rear, and the banner under it."""
        st, b = self.st, self.b_load
        a, e = V(1.10, 3.36, 0.20), V(1.30, 2.98, 1.86)
        u = unit(e - a)
        ln = np.linalg.norm(e - a)
        prof = ((0.0, 0.050), (0.02, 0.055), (0.05, 0.026), (0.26, 0.028), (0.27, 0.058), (0.31, 0.058), (0.32, 0.030), (0.60, 0.034), (0.61, 0.066),
                (0.66, 0.066), (0.67, 0.042), (0.82, 0.070), (0.94, 0.130), (1.0, 0.215))
        self.lathe("trumpet", a, [(t * ln, r) for t, r in prof], "nail", "tube", b, "Traba", 10, axis=u, caps=(-0.01, None), inside=(a + e) / 2, dens=1.2)
        st.pieces[-1].tube_path = [L.vec(a + u * ln * t) for t in np.linspace(0, 0.97, 12)]
        self.lathe("bellin", a, [(t * ln, r) for t, r in ((0.80, 0.045), (0.93, 0.110), (0.985, 0.170), (1.004, 0.219))], "nail", "bellin", b, "Traba", 10, axis=u,
                   caps=(0.79 * ln, None), inside=e + u * 6, dens=1.4)
        # the banner
        t0, t1 = 0.30, 0.63
        cols = np.linspace(0, 1, 9)
        w = np.sin(cols * 2.0 * 2 * math.pi)
        top = np.array([a + u * ln * (t0 + (t1 - t0) * c) for c in cols])
        side = unit(np.cross(u, V(0, 1, 0))) * -1
        side = side * np.sign(side[0])
        rows = [top + V(0, 0.02 - 0.72 * q, 0) + side * (0.040 + (0.055 * w * q + 0.05 * q))[:, None] + V(0, 0, 0.10 * q) for q in (1, 0.66, 0.33, 0)]
        for nm, o, s in (("banner", 0.006, 1), ("bannerin", -0.006, -1)):
            q = st.grid(nm, np.array(rows) + side * o, "felt", "banner", b, "Traba", uv="norm", inside=top.mean(0) - V(0, 0.3, 0) - side * 6 * s, share="banner", dens=1.5)
            q.soft = q.two_sided = True
        self.dags("bd", rows[0], np.repeat(side[None], 9, 0), b, "Traba", seed=50, step=0.18, ln=0.17)
        # its slings: two straps from the saddle's pad
        self.slings("ts", 1, (a + u * ln * 0.12, a + u * ln * 0.75), 0.055, b)

    def slings(self, name, sd, at, r, b):
        for i, p in enumerate(at):
            t = np.linspace(0, 2 * math.pi, 9)[:-1]
            rows = [[p + V(math.cos(z) * (r + 0.012), math.sin(z) * (r + 0.012), o) for z in t] for o in (-0.035, 0.035)]
            self.st.grid(f"{name}{i}", np.array(rows), "hide", "strap", b, "Traba", closed=True, uv="norm", inside=p, share="slingr")
            vv = np.linspace(0, 1, 60)
            g, gn = self.cr(vv[:, None], np.array([0.30, 0.42, 0.54])[None] * sd, 0.085)
            k = np.abs(g[..., 2] - p[2]).argmin(0)  # (the shell's rays lean back: the row that really stands at this place)
            q, n = g[k, range(3)].copy(), gn[k, range(3)]
            q[:, 2] = p[2]
            path = np.concatenate([q, [p + V(sd * 0.0, r, 0)]])
            nn = np.concatenate([n, n[-1:]])
            st = self.st.plate(f"{name}s{i}", np.array([path - [0, 0, 0.045], path + [0, 0, 0.045]])[:, ::sd], "hide", "breast", b, "Traba", np.array([nn, nn])[:, ::sd],
                               thick=0.025, sides="tb", share="slings", dens=1.0)
            st.turned[:] = True
            self.boss(f"{name}b{i}", q[0] + n[0] * 0.03, n[0], 0.075, b, "Traba", m=7)

    def scroll3(self):
        """The proclamation: a parchment roll in an open leather tube on the left, a crimson ribbon and a wax seal on its end."""
        b = self.b_load
        a, e = V(-1.13, 3.26, 0.30), V(-1.26, 3.00, 1.32)
        u = unit(e - a)
        ln = np.linalg.norm(e - a)
        self.lathe("tube", a, ((0.0, 0.135), (ln, 0.135)), "hide", "scroll", b, "Traba", 10, axis=u, inside=(a + e) / 2, dens=1.2)
        for k, y in enumerate((0.0, 0.36, ln - 0.02)):
            self.lathe(f"tubeb{k}", a, ((y - 0.035, 0.12), (y - 0.03, 0.155), (y + 0.03, 0.155), (y + 0.035, 0.12)), "nail", "gilt", b, "Traba", 10, axis=u,
                       caps=(y - 0.05, None) if k == 0 else (None, None), share="gilt2")
        self.lathe("paper", a, ((ln - 0.05, 0.100), (ln + 0.36, 0.104), (ln + 0.35, 0.070), (ln + 0.30, 0.040)), "felt", "paper", b, "Traba", 9, axis=u,
                   caps=(None, ln + 0.33), inside=a + u * (ln + 0.1), dens=1.5)
        self.lathe("tie", a, ((ln + 0.13, 0.108), (ln + 0.14, 0.120), (ln + 0.21, 0.120), (ln + 0.22, 0.108)), "felt", "seal", b, "Traba", 9, axis=u, share="seal")
        c = a + u * (ln + 0.175)
        out = V(-1, 0, 0)
        for i, dz in enumerate((-0.05, 0.06)):
            path = [c + out * 0.10, c + out * 0.14 + V(0, -0.12, dz * 0.6), c + out * 0.13 + V(0, -0.30 - 0.05 * i, dz)]
            self.strip(path, [out] * 3, 0.036, b)
        self.boss("seal", c + out * 0.16 + V(0, -0.27, 0), out, 0.085, b, "Traba", "seal", m=9)
        self.slings("ss", -1, (a + u * ln * 0.16, a + u * ln * 0.74), 0.150, b)

    strip, bow = KL.Meadow.strip, KL.Meadow.bow

    def tail_ribbon(self):
        """The tail bound with an ivory and gold ribbon, a crimson bow under the dock: seen from behind it is in the middle of everything."""
        st, m = self.st, self.st.m
        tail = m.vgroup == "tail"
        tb = L.BVHTree.FromPolygons([L.Vector(q) for q in m.pos.tolist()], L.face_mask(m, tail).tolist())
        ys = np.linspace(3.0, 1.0, 11)
        mid = np.array([(lambda q: [(q[:, 0].min() + q[:, 0].max()) / 2, y, (q[:, 2].min() + q[:, 2].max()) / 2])(m.pos[tail & (np.abs(m.pos[:, 1] - y) < 0.14)])
                        for y in ys])  # (the middle line of the hair itself, not of the bones)
        tbind = L.surface_bind(st, tail, 12)

        def at(y, ang, off):
            c = np.array([np.interp(-y, -ys, mid[:, k]) for k in range(3)])
            d = V(math.sin(ang), 0, math.cos(ang))
            hit = tb.ray_cast(L.Vector((c + d * 1.2).tolist()), L.Vector((-d).tolist()), 1.2)
            r = (np.array(hit[0]) - c) @ d if hit[0] else 0.12
            return c + d * (min(max(r, 0.08), 0.34) + off), d
        for turn in (1, -1):  # two ribbons cross on the way down
            q = np.linspace(0, 1, 25)
            pts, nn = zip(*[at(2.66 - 1.20 * k, turn * (k * 3.0 * math.pi) + math.pi * 0.0, 0.050 + 0.010 * turn) for k in q])
            pts = np.array(pts)
            pts[1:-1] = pts[1:-1] * 0.5 + (pts[:-2] + pts[2:]) * 0.25 + np.array(nn)[1:-1] * 0.012
            self.strip(pts, nn, 0.040, tbind, "ribbon2")
        p, n = at(2.72, 0.0, 0.05)

        def loose(k, side):
            return at(2.72 - k * 0.62, side * (0.25 + 0.50 * k), 0.075)
        loose.bind = tbind
        self.bow(p, n, V(0, 1, 0), 0.36, L.point_bind(st, p, tail, 10), loose, "ribbon")
        self.boss("tailb", p + n * 0.13, n, 0.075, L.point_bind(st, p, tail, 10), "Wstazki", "enamel", m=8)

    def signature(self):
        self.rg = np.random.default_rng(14)
        p = self.st.m.pos
        KL.TILES["t"] = herald_border()
        KL.STRAW = GOLD_L
        self.b_load = L.point_bind(self.st, V(0, 3.6, 0.95), self.croup_skin & (np.abs(p[:, 0]) < 0.45), 60)
        self.hind()
        self.chest_cloth()
        self.neck_cloth()
        self.chamfron()
        self.trumpet3()
        self.scroll3()
        self.tail_ribbon()

    def build(self):
        self.signature()
        self.saddle()
        for q in self.st.pieces:
            if q.name in ("rug-1", "rug1"):
                sd = int(q.name[3:])
                q.style, q.soft = f"rug{sd}", True
                MAPS["rug", sd] = Drape(q, level=True)
            elif q.name.startswith("hind") and "in" not in q.name[4:]:
                sd = int(q.name[4:])
                M = MAPS["hind", sd] = Drape(q)
                F, S = q.extra
                M.fold, M.S = F, np.repeat(S[None], M.R, 0)
                M.crest = 1.72, 2.52
            elif q.name in ("chest", "neck-1", "neck1"):
                MAPS[q.name.rstrip("-1")] = Drape(q)
        if os.environ.get("MG_GREY"):  # the boards on the white coat of Data/Cosmetics (the game shows the bay one: WPISY.md)
            d = self.st.m.d
            t = np.asarray(d["tex"], float) / 255
            lum, hide = t[..., :3].mean(-1), t[..., 0] > t[..., 2] + 0.05
            new = np.where(hide[..., None], P.hexf("#E8E4DA") * (0.60 + 1.05 * lum)[..., None], P.hexf("#B9B6AE") * (0.42 + 2.2 * lum)[..., None])
            d["tex"] = np.concatenate([(np.clip(new, 0, 0.93) * 255).astype(np.uint8), np.asarray(d["tex"])[..., 3:]], -1)
        return self.st


CLOSE = [("szew za siodlem", 105, 30, (0.6, 3.5, 0.5), 1.8),
         ("slonce i promienie na zadzie", 172, 42, (0, 3.2, 1.0), 3.6),
         ("traba z choragiewka", 112, 16, (1.2, 2.9, 1.0), 2.9),
         ("obwieszczenie w skorzanej tubie", 238, 16, (-1.1, 3.0, 0.9), 2.6),
         ("naczolek i pioropusz", 32, 8, (0, 5.7, -2.5), 3.6),
         ("napiersnik: emalia i dzwonki", 14, 6, (0, 3.2, -2.0), 2.6),
         ("strzemie i tarcza", 66, 12, (0.9, 2.65, -1.1), 2.6),
         ("siodlo i tybinka", 80, 18, (0.3, 3.6, -0.4), 2.9),
         ("brzeg kapy: haft, zeby, fredzla", 140, 10, (0.8, 1.95, 1.4), 2.0)]
CFG = dict(riders=("zelazny_lord", "straznik_lasu", "wladca_nocy"), hangs=("Traba",), close=CLOSE, mid=(0, 3.6, -0.35), big=1.32, icon=((0, 2.98, -0.35), 7.15))

if __name__ == "__main__":
    import lux_board as B
    B.NOT_WORN = (*B.NOT_WORN, "Traba", "Pioropusz", "Dzwonki", "Ozdoby", "Wstazki")
    if "--variant" in sys.argv:
        VARIANT = sys.argv[sys.argv.index("--variant") + 1]
    run(Herald, styles, "gear_mountskin_herald", "Barwy herolda", "art/mounts/gear/gear_mountskin_herald.glb", "v3", **CFG)
