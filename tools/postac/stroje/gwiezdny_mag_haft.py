"""Embroidery and felt for the outfit "Gwiezdny mag" (postac.gwiezdny_mag), painted in the space of the garment.

The kit's painter works in the flat (su, sv) of a piece; on a cone (the hat) or a flaring skirt a star drawn there comes
out sheared. Here every texel of a grid piece knows its own point on the body (`pos_of`), so a star, a moon or a patch is
measured in studs on the cloth itself and keeps its shape wherever it is sewn.
"""

import math
import random

import numpy as np

import uczen_akademii as U
from uczen_akademii import P

REG = {}  # style name -> piece, filled before the atlas is painted
_cache = {}


def reset(pieces):
    REG.clear()
    _cache.clear()
    for p in pieces:
        if p.kind == "grid":
            REG.setdefault(p.style, p)


def pos_of(name, cv):
    """H x W x 3: the point of the piece under every texel (the inverse of the kit's grid UVs)."""
    key = (name, cv.w, cv.h)
    if key in _cache:
        return _cache[key]
    p = REG[name]
    A = np.array([[tuple(q) for q in row] for row in p.rows], np.float32)
    R, C = A.shape[:2]
    jf = np.clip(np.interp(cv.V, np.array(p.row_v, np.float32), np.arange(R, dtype=np.float32)), 0, R - 1)
    j0 = np.clip(np.floor(jf).astype(int), 0, R - 2)
    tj = (jf - j0)[..., None]
    segs = C if p.closed else C - 1
    cum = np.array(p.row_cum, np.float32)  # arc lengths: the UVs run at true length along each row
    out = np.zeros((cv.h, cv.w, 3), np.float32)
    lo = np.zeros_like(out)
    hi = np.zeros_like(out)
    u = cv.su
    for j in range(R):
        x = u + cum[j][-1] / 2
        ring = np.vstack([A[j], A[j][:1]]) if p.closed else A[j]
        for part, sel in ((lo, j0 == j), (hi, j0 + 1 == j)):
            if sel.any():
                q = np.clip(x[sel], 0, cum[j][-1])
                for k in range(3):
                    part[..., k][sel] = np.interp(q, cum[j][:segs + 1], ring[:segs + 1, k])
    out = lo * (1 - tj) + hi * tj
    _cache[key] = out
    return out


ROUND = False  # gwiezdny_mag v3


def local(pos, C, N, up, rot=0.0):
    """Texel coordinates (right, up, depth) in the frame of a motif at C with the cloth's normal N."""
    N = np.array(N, np.float32)
    N /= np.linalg.norm(N)
    v = np.array(up, np.float32)
    v = v - N * float(v @ N)
    v /= np.linalg.norm(v)
    h = np.cross(v, N)
    if rot:
        a = math.radians(rot)
        h, v = h * math.cos(a) + v * math.sin(a), v * math.cos(a) - h * math.sin(a)
    d = pos - np.array(C, np.float32)
    a, b = d @ h, d @ v
    if ROUND:  # by the distance in space, not in the projection: no rays drawn long where the cloth turns away
        k = np.linalg.norm(d, axis=2) / np.maximum(np.hypot(a, b), 1e-4)
        a, b = a * np.minimum(k, 3.0), b * np.minimum(k, 3.0)
    return a, b, d @ N


def noise(cv, cell, seed):
    return P.value_noise(cv.h, cv.w, max(2, cv.ppu * cell), np.random.default_rng(seed))


def noise3(pos, cell, seed):
    """Value noise in the space of the garment (-1..1): the same grain everywhere, also where the flat map is stretched."""
    n = 32
    lat = np.random.default_rng(seed).uniform(-1, 1, (n, n, n)).astype(np.float32)
    q = pos / cell + 0.37 * seed
    i = np.floor(q).astype(int)
    f = q - i
    f = f * f * (3 - 2 * f)
    out = 0.0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = (f[..., 0] if dx else 1 - f[..., 0]) * (f[..., 1] if dy else 1 - f[..., 1]) * (f[..., 2] if dz else 1 - f[..., 2])
                out = out + w * lat[(i[..., 0] + dx) % n, (i[..., 1] + dy) % n, (i[..., 2] + dz) % n]
    return out


def blend(cv, m, col, h=None):
    c = P.hexf(col) if isinstance(col, str) else col
    m = np.clip(m, 0, 1).astype(np.float32)
    cv.img = cv.img * (1 - m[..., None]) + (c * m[..., None] if c.ndim == 3 else c[None, None, :] * m[..., None])
    if h is not None:
        cv.hgt = cv.hgt * (1 - m) + h * m


def aa(d, cv):
    """Signed distance (studs, > 0 inside) to coverage."""
    return np.clip(d * cv.ppu + 0.5, 0, 1)


def star_sd(a, b, R, n, inner, rot=0.0):
    """Signed distance to an n-pointed star and the side of the ray (+1 / -1) for its two facets."""
    th = np.arctan2(b, a) - math.radians(90 + rot)
    w = 2 * math.pi / n
    s = (th + w / 2) % w - w / 2
    r = np.hypot(a, b)
    x, y = r * np.cos(np.abs(s)), r * np.sin(np.abs(s))
    ix, iy = R * inner * math.cos(w / 2), R * inner * math.sin(w / 2)
    ex, ey = ix - R, iy
    ln = math.hypot(ex, ey)
    return (ey * (R - x) + ex * y) / ln, np.sign(s), r


def star(cv, pos, C, N, r, col, dark, rays=8, rot=0.0, up=(0, 0, 1), wear=0.0, seed=1, inner=None):
    """A star in couched and satin thread: rays with a lit and a shaded half, thread ticks across them, a dark stitched
    outline, a knot in the middle. 8 rays: four long ones over four short."""
    a, b, dep = local(pos, C, N, up)
    near = np.abs(dep) < r * 0.9 + 0.10
    old = cv.img.copy()
    parts = [(4, r * 0.66, 0.42, rot + 45), (4, r, 0.27, rot)] if rays == 8 else [(rays, r, inner or 0.42, rot)]
    o = 0.010 + 0.03 * r
    line = np.maximum.reduce([aa(star_sd(a - o * 0.3, b + o * 0.6, R + o * 1.6, n, i, q)[0] + o * 0.55, cv) for n, R, i, q in parts]) * near
    blend(cv, line * 0.82, dark, 0.0)
    base = P.hexf(col)
    for n, R, i, q in parts:
        d, side, rad = star_sd(a, b, R, n, i, q)
        tick = np.sin((a * math.cos(0.7) + b * math.sin(0.7)) * 2 * math.pi / 0.020)
        k = (1.0 + 0.17 * side + 0.10 * tick) * (0.90 + 0.22 * np.clip(rad / R, 0, 1))
        blend(cv, aa(d, cv) * near, base[None, None, :] * k[..., None], 0.9)
    knot = aa(r * 0.10 - np.hypot(a, b), cv) * near
    blend(cv, knot, base * 1.18, 1.0)
    rub(cv, old, (np.hypot(a, b) < r * 1.2) & near, wear, seed)


def rub(cv, old, zone, wear, seed):
    if wear:
        n = noise(cv, 0.05, seed) * 0.6 + noise(cv, 0.016, seed + 1) * 0.5
        k = np.clip((n - (0.55 - wear)) * 3, 0, 1)[..., None] * zone[..., None] * 0.8
        cv.img = cv.img * (1 - k) + old * k


def moon(cv, pos, C, N, r, col, dark, rot=20.0, wear=0.0, seed=1, off=0.40, inner=0.80):
    """A crescent in satin thread with an inner line of darker stitches."""
    a, b, dep = local(pos, C, N, (0, 0, 1), rot)
    near = np.abs(dep) < r * 0.9 + 0.10
    old = cv.img.copy()

    def sd(a, b, g=0.0):
        return np.minimum(r + g - np.hypot(a, b), np.hypot(a - off * r, b) - inner * r + g)
    o = 0.010 + 0.03 * r
    blend(cv, aa(sd(a - o * 0.3, b + o * 0.6, o), cv) * near * 0.82, dark, 0.0)
    ang = np.arctan2(b, a)
    k = 1.0 + 0.11 * np.sin(ang * r * 2 * math.pi / 0.020) + 0.14 * np.clip((np.hypot(a, b) / r - 0.8) * 5, -1, 1)
    blend(cv, aa(sd(a, b), cv) * near, P.hexf(col)[None, None, :] * k[..., None], 0.9)
    s = np.exp(-((np.hypot(a, b) - r * 0.86) / (0.05 * r)) ** 2) * (np.sin(ang * r * 2 * math.pi / 0.06) > -0.2)
    blend(cv, s * aa(sd(a, b, -0.02 * r), cv) * near * 0.55, dark)
    rub(cv, old, (np.hypot(a, b) < r * 1.2) & near, wear, seed)


def thread_line(cv, pos, pts, N, col, width=0.012, dash=0.05):
    """A running stitch from point to point (a constellation's lines)."""
    m = np.zeros(cv.su.shape, np.float32)
    for A, B in zip(pts, pts[1:]):
        A, B = np.array(A, np.float32), np.array(B, np.float32)
        ln = float(np.linalg.norm(B - A))
        t = np.clip(((pos - A) @ (B - A)) / ln ** 2, 0, 1)
        d = np.linalg.norm(pos - (A + t[..., None] * (B - A)), axis=2)
        m = np.maximum(m, aa(width / 2 - d, cv) * (np.sin(t * ln * 2 * math.pi / dash) > -0.45))
    blend(cv, m * 0.9, col, 0.6)


def patch(cv, pos, C, N, w, h, col, thread, dark, rot=8.0, seed=1, pattern=None, col2=None):
    """A patch sewn on by hand: cut crooked, its own weave, a turned edge, coarse whip stitches of uneven length."""
    a, b, dep = local(pos, C, N, (0, 0, 1), rot)
    near = np.abs(dep) < max(w, h) * 0.6 + 0.05
    r = random.Random(seed)
    sk, tp, bow = r.uniform(-0.14, 0.14), r.uniform(-0.10, 0.10), r.uniform(-0.05, 0.05)
    a2 = a - sk * b
    ha, hb = w / 2 * (1 + tp * b / h) + bow * (b / h) ** 2, h / 2 * (1 - tp * a / w)
    n = noise(cv, 0.05, seed)
    da, db = ha - np.abs(a2), hb - np.abs(b)
    d = np.minimum(da, db) + 0.004 * n
    blend(cv, aa(d + 0.020, cv) * near * 0.75, dark, 0.0)
    c = P.hexf(col)[None, None, :] * (1 + 0.09 * np.sin(a * 2 * math.pi / 0.030) * np.sin(b * 2 * math.pi / 0.030)
                                      + 0.10 * noise(cv, 0.09, seed + 1) + 0.10 * np.exp(-(d / 0.02) ** 2))[..., None]
    if pattern == "stripes":
        s = (np.sin(a2 * 2 * math.pi / 0.085) > 0.55).astype(np.float32)[..., None]
        c = c * (1 - s) + P.hexf(col2)[None, None, :] * s
    elif pattern == "dots":
        q = np.hypot((a2 / 0.075) % 1 - 0.5, (b / 0.075) % 1 - 0.5)
        s = np.clip((0.24 - q) * 8, 0, 1)[..., None]
        c = c * (1 - s) + P.hexf(col2)[None, None, :] * s
    blend(cv, aa(d, cv) * near, c, 0.55)
    side = da < db
    run = np.where(side, b, a2) / 0.047 + 0.18 * n
    st = (np.abs(run % 1 - 0.5) < 0.15) & (d > -0.014 - 0.006 * (np.floor(run) % 2)) & (d < 0.018 + 0.008 * (np.floor(run) % 3))
    blend(cv, st * near * 0.9, thread, 1.0)


def lattice(cv, x, y, hgt, n, ground, ink, gold, pale, seed=1):
    """The embroidered lozenge band. x: 0..n along the band, y: 0..1 across it (one lozenge per unit)."""
    grain = 1 + 0.07 * np.sin(cv.su * 2 * math.pi / 0.020) * np.sin(cv.sv * 2 * math.pi / 0.020) + 0.08 * noise(cv, 0.10, seed)
    inb = ((y > 0) & (y < 1)).astype(np.float32)
    blend(cv, inb, P.hexf(ground)[None, None, :] * grain[..., None], 0.35)
    fx, k = x % 1 - 0.5, np.floor(x)
    wob = 0.03 * np.sin(k * 2.4 + seed)
    q = np.abs(fx) / 0.40 + np.abs(y - 0.5 - wob) / 0.33
    e = 1.0 / max(6.0, cv.ppu * hgt * 0.33)

    def cov(v):
        return np.clip(v / e + 0.5, 0, 1)
    tick = 1 + 0.10 * np.sin((cv.su + cv.sv) * 2 * math.pi / 0.020)
    lit = 1 + 0.14 * np.sign(fx)
    blend(cv, cov(1.0 - q) * inb, P.hexf(ink)[None, None, :] * tick[..., None], 0.75)
    blend(cv, cov(0.16 - np.abs(q - 0.74)) * inb, P.hexf(gold)[None, None, :] * (tick * lit)[..., None], 0.95)
    blend(cv, cov(0.27 - q) * inb, P.hexf(pale)[None, None, :] * tick[..., None], 1.0)
    gx = np.abs((x + 0.5) % 1 - 0.5)
    for yy in (0.24, 0.76):  # a small cross stitch in every gap
        p = np.minimum(np.abs(gx * 1.15 + (y - yy)), np.abs(gx * 1.15 - (y - yy)))
        blend(cv, (p < 0.030) * (gx < 0.075) * inb, ink, 0.8)
    for yy, w, c in ((0.055, 0.050, ink), (0.945, 0.050, ink), (0.115, 0.020, gold), (0.885, 0.020, gold)):
        blend(cv, (np.abs(y - yy) < w / 2) * inb * 0.95, P.hexf(c)[None, None, :] * tick[..., None], 0.85)
    cv.mul(1 - 0.30 * np.exp(-np.clip(y - 1.0, 0, 9) / 0.10) * (y >= 1.0) - 0.22 * np.exp(-np.clip(-y, 0, 9) / 0.08) * (y <= 0))


def lay_lattice(hgt, step, ground, ink, gold, pale, off=0.0, top=False, seed=1):
    """The lozenge band along a piece's lower (or upper) edge, following its rows."""
    def f(cv):
        half = np.maximum(cv.half, 1e-3)
        n = max(3, round(2 * cv.half_at(cv.H - off if top else off) / step))
        x = (cv.su + half) / (2 * half) * n
        y = ((cv.H - cv.sv if top else cv.sv) - off) / hgt
        lattice(cv, x, y, hgt, n, ground, ink, gold, pale, seed)
    return f


def lay_lattice_edges(wd, step, ground, ink, gold, pale, seed=1):
    """The same band up the open edges."""
    def f(cv):
        n = max(2, round(cv.H / step))
        lattice(cv, cv.sv / cv.H * n, cv.edge / wd, wd, n, ground, ink, gold, pale, seed)
    return f


def lay_felt(name, col_d, col_l, seed=1, amount=1.0):
    """Beaten wool felt: no weave, matted fibres (they break the highlight up in the normal map), pilling, worn pale
    patches and tide marks of dried rain."""
    def f(cv):
        pos = pos_of(name, cv)
        big, mid = noise3(pos, 0.27, seed), noise3(pos, 0.095, seed + 1)
        pill, fine = noise3(pos, 0.036, seed + 2), noise3(pos, 0.016, seed + 3)
        cv.mul(1 + amount * (0.15 * big + 0.15 * mid + 0.13 * pill + 0.12 * fine))
        cv.hgt = cv.hgt + 0.22 * fine + 0.26 * pill + 0.18 * mid
        blend(cv, np.clip(mid * 0.8 + big * 0.8 + 0.3 * pill - 0.42, 0, 1) * 0.70, col_l)
        blend(cv, np.clip(-big * 0.9 - mid * 0.6 - 0.35, 0, 1) * 0.65, col_d)
        tide = np.exp(-((big + 0.25 * mid - 0.30) / 0.030) ** 2)
        blend(cv, tide * 0.22, P.hexf(col_l) * 1.15)
    return f


def lay_nap(seed=1, amount=0.13):
    """Coarse homespun: thick and thin threads both ways, pills of matted wool; rough also in the normal map."""
    def f(cv):
        r = np.random.default_rng(seed)
        n, m = max(8, int(cv.H / 0.019)), max(8, int(cv.W / 0.019))
        a = np.interp(cv.sv, np.linspace(0, cv.H, n), r.uniform(-1, 1, n))
        b = np.interp(cv.su, np.linspace(-cv.W / 2, cv.W / 2, m), r.uniform(-1, 1, m))
        pill, mid = noise(cv, 0.022, seed + 1), noise(cv, 0.11, seed + 2)
        cv.mul(1 + amount * (0.5 * a + 0.5 * b + 0.7 * pill + 0.6 * mid))
        cv.hgt = cv.hgt + (0.16 * a + 0.16 * b + 0.26 * pill).astype(np.float32)
    return f


def crease(cv, dist, width, dark=0.42, light=0.20, off=1.6):
    """One soft crease: dist = signed distance (studs) from its line; a dark valley, a rubbed lip on the + side."""
    v = np.exp(-(dist / width) ** 2)
    lip = np.exp(-((dist - off * width) / (width * 0.9)) ** 2)
    cv.mul(1 - dark * v + light * lip)
    cv.hgt = cv.hgt - 0.9 * v + 0.5 * lip


def lay_whip(edge_col, thread, width=0.055, step=0.075, seed=1, bottom=True, edges=False):
    """A strip of ribbon folded over the edge and whipped on with coarse, uneven stitches; here and there worn through."""
    def f(cv):
        d = cv.sv if bottom else cv.edge
        run = (cv.su if bottom else cv.sv) / step
        n, n2 = noise(cv, 0.12, seed), noise(cv, 0.03, seed + 1)
        w = width * (1 + 0.22 * n)
        m = aa(w - d, cv) * (1 - 0.75 * np.clip((n2 * 0.6 + noise(cv, 0.2, seed + 2) - 0.62) * 5, 0, 1))
        blend(cv, aa(w + 0.012 - d, cv) * 0.55, P.hexf(edge_col) * 0.25)
        blend(cv, m, P.hexf(edge_col)[None, None, :] * (1 + 0.10 * n2 + 0.10 * np.sin(run * step * 2 * math.pi / 0.02))[..., None], 0.7)
        q = run + 0.35 * d / width + 0.12 * n
        k = np.floor(q)
        st = (np.abs(q % 1 - 0.5) < 0.12) & (d < w + 0.016 + 0.016 * np.sin(k * 2.3)) & (d > 0.006)
        blend(cv, st * 0.95, thread, 1.0)
    return f
