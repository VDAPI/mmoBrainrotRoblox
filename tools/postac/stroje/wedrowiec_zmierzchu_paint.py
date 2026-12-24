"""Painter layers of the outfit "Wedrowiec zmierzchu" (postac.wedrowiec_zmierzchu): plaited straw, uneven indigo dye,
the wave pattern, white quilting stitches, cloth wraps. The texel -> point map, the noise and the sewn patch are copied
from gwiezdny_mag_haft.py: every texel of a grid piece knows its own point on the body (`pos_of`), so a pattern keeps its
size wherever the flat map is stretched.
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
    return d @ h, d @ v, d @ N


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


def rnd(a, b=0, c=0):
    """A fixed pseudo-random number 0..1 for integer arrays."""
    x = np.sin(np.asarray(a, np.float64) * 12.9898 + np.asarray(b, np.float64) * 78.233 + c * 37.719) * 43758.5453
    return (x - np.floor(x)).astype(np.float32)


# ---------------------------------------------------------------------------------------------------------------
# straw


def plait(cv, r, t, rowf, pal, tick=0.058, seed=1, wander=0.0):
    """Sewn straw braid: r = radius (studs), t = angle (radians), rowf = the row coordinate (one braid a unit).
    Every braid is a chain of slanted strands, light on its back and dark in the seams; strands differ in age."""
    rowf = rowf + wander
    k = np.floor(rowf)
    f = rowf - k
    rk = np.maximum(r, 0.05)
    n = np.maximum(3, np.round(2 * math.pi * np.round(rk / tick * 4) * tick / 4 / tick))
    lean = np.where(k % 2 == 0, 1.0, -1.0)
    x = (t / (2 * math.pi) % 1.0) * n + lean * (f - 0.5) * 0.95 + rnd(k, 3, seed)
    i = np.floor(x)
    q = x - i
    tone = rnd(i, k, seed)
    round_ = np.sin(np.pi * q) ** 0.6 * np.sin(np.pi * np.clip(f, 0.0, 1.0)) ** 0.5
    fib = 0.5 + 0.5 * np.sin((q * 2.6 + tone * 5 + 0.5 * np.sin(f * 5)) * 2 * math.pi)
    dark, mid, light, old = (P.hexf(c)[None, None, :] for c in pal)
    c = mid * (1 - tone[..., None] ** 2) + light * tone[..., None] ** 2
    a = (rnd(i, k, seed + 5) < 0.16)[..., None]
    c = np.where(a, old, c)
    c = c * (0.76 + 0.26 * fib)[..., None] * (0.92 + 0.16 * rnd(k, 1, seed + 2))[..., None]
    s = np.clip(round_, 0, 1)[..., None]
    img = dark * (1 - s) + c * s
    gone = rnd(i, k, seed + 9) < 0.018  # a strand worn out
    img = np.where(gone[..., None], dark * 0.8, img)
    hgt = 0.95 * round_ * (1 - 0.8 * gone) + 0.06 * fib
    return img.astype(np.float32), hgt.astype(np.float32), k, f


def lay_straw(local_of, name, pal, row, bands=(), dye=None, seams=(), seed=1, sewn=0.80):
    """The hat's plaited straw. local_of(pos) -> (r, t, s): radius, angle, height on the hat 0 (tip) .. 1 (rim).
    bands: (s, width, colour, amount) weathered or stained rings; dye: (s0, s1, colour) a ring of dyed braid."""
    def f(cv):
        pos = pos_of(name, cv)
        r, t, s = local_of(pos)
        big, mid = noise3(pos, 0.42, seed), noise3(pos, 0.13, seed + 1)
        img, hgt, k, fr = plait(cv, r, t, s / row, pal, seed=seed, wander=0.10 * big)
        cv.img, cv.hgt = img, hgt
        blend(cv, np.clip(big * 0.9 + 0.4 * mid - 0.12, 0, 1) * 0.55, P.hexf(pal[2]) * 1.05)
        cv.mul(1 + 0.20 * np.clip(-big - 0.1, -1, 0) + 0.10 * mid)
        for c, w, col, am in bands:  # tide marks of rain and sweat
            m = np.exp(-((s - c - 0.022 * big - 0.012 * mid) / w) ** 2) * (0.65 + 0.5 * mid)
            blend(cv, np.clip(m, 0, 1) * am, cv.img * (P.hexf(col) / max(1e-3, P.hexf(col).max()))[None, None, :] * 0.72)
        if dye:
            s0, s1, col = dye
            ks = (k + 0.5) * row
            m = ((ks > s0) & (ks < s1)) * (0.72 + 0.50 * mid + 0.28 * big)
            lum = cv.img.mean(axis=2, keepdims=True) / 0.42
            blend(cv, np.clip(m, 0, 0.92), P.hexf(col)[None, None, :] * lum)
        for sk in seams:  # every few braids a binding cord sewn over the seam
            d = (s - sk) / row
            m = np.exp(-(d / 0.20) ** 2)
            cv.mul(1 - 0.70 * m)
            n = np.maximum(8, np.round(2 * math.pi * sk * 1.45 / 0.125))
            st = (np.abs((t / (2 * math.pi) * n) % 1 - 0.5) < 0.13) & (np.abs(d) < 0.44)
            blend(cv, st * sewn, P.hexf(pal[1]) * 1.12, 1.0)
    return f


def lay_break(local_of, name, t0, s0, ln, wd, dark, seed=1):
    """A crack in the plait: strands sprung apart along a crooked radial line."""
    def f(cv):
        pos = pos_of(name, cv)
        r, t, s = local_of(pos)
        d = (np.angle(np.exp(1j * (t - math.radians(t0)))) * r + 0.030 * np.sin(s * 60 + seed) + 0.018 * np.sin(s * 143))
        env = np.clip((s - s0) / 0.05, 0, 1) * np.clip((s0 + ln - s) / 0.05, 0, 1)
        blend(cv, env * np.exp(-(d / wd) ** 2) * 0.92, dark, 0.0)
        cv.mul(1 + 0.25 * env * np.exp(-((d - 2.2 * wd) / wd) ** 2))
    return f


def lay_mended(local_of, name, t0, s0, w, h, pal, thread, seed=1):
    """A mended place: a square of coarse check weave in newer straw, darned on with thick thread."""
    def f(cv):
        pos = pos_of(name, cv)
        r, t, s = local_of(pos)
        a = np.angle(np.exp(1j * (t - math.radians(t0)))) * r
        b = (s - s0) * 1.55
        a, b = a * 0.98 - b * 0.17, b * 0.98 + a * 0.17
        n = noise(cv, 0.05, seed)
        d = np.minimum(w / 2 - np.abs(a), h / 2 - np.abs(b)) + 0.008 * n
        c = 0.058
        i, j = np.floor(a / c), np.floor(b / c)
        over = (i + j) % 2 == 0
        q = np.where(over, (b / c) % 1, (a / c) % 1)
        e = np.where(over, (a / c) % 1, (b / c) % 1)
        sh = np.sin(np.pi * q) ** 0.6 * (0.72 + 0.28 * np.sin(np.pi * e))
        tone = 0.80 + 0.35 * rnd(i, j, seed)
        img = P.hexf(pal[1])[None, None, :] * (sh * tone)[..., None] + P.hexf(pal[0])[None, None, :] * (1 - sh)[..., None]
        blend(cv, aa(d + 0.026, cv) * 0.85, pal[0], 0.0)
        blend(cv, aa(d, cv), img, 0.9)
        cv.hgt = cv.hgt * (1 - aa(d, cv)) + aa(d, cv) * (0.4 + 0.7 * sh)
        side = w / 2 - np.abs(a) < h / 2 - np.abs(b)
        run = np.where(side, b, a) / 0.085 + 0.2 * n
        st = (np.abs(run % 1 - 0.5) < 0.17) & (np.abs(d) < 0.040)
        blend(cv, st * 0.95, thread, 1.0)
    return f


def lay_mat(pal, cord, strand=0.045, warp=0.23):
    """Rush matting: rushes side by side along the roll, bound by a warp thread at even steps; faded, stained ends."""
    def f(cv):
        x = cv.su / strand + 0.25 * noise(cv, 0.3, 5)
        i = np.floor(x)
        q = x - i
        sh = np.sin(np.pi * q) ** 0.6
        seg = np.floor(cv.sv / warp + 0.5 * (i % 2))
        tone = 0.78 + 0.40 * rnd(i, seg, 3)
        cv.img = (P.hexf(pal[1])[None, None, :] * tone[..., None] * sh[..., None] + P.hexf(pal[0])[None, None, :] * (1 - sh)[..., None]).astype(np.float32)
        cv.hgt = (0.9 * sh).astype(np.float32)
        d = np.abs((cv.sv / warp) % 1 - 0.5) * warp
        cv.mul(1 - 0.45 * np.exp(-(d / 0.022) ** 2))
        blend(cv, (d < 0.011) * (np.abs(q - 0.5) < 0.40) * 0.95, cord, 0.8)
        n = noise(cv, 0.25, 7)
        blend(cv, np.clip(n * 0.9 - 0.25, 0, 1) * 0.5, P.hexf(pal[0]) * 1.3)
    return f


# ---------------------------------------------------------------------------------------------------------------
# indigo


def lay_dye(name, dark, light, seed=1, amount=1.0, wear=0.5):
    """Hand-dipped indigo: clouds of deeper and paler blue, a tide line where each dip stopped, thick and thin threads."""
    def f(cv):
        pos = pos_of(name, cv)
        big, mid, fine = noise3(pos, 0.46, seed), noise3(pos, 0.16, seed + 1), noise3(pos, 0.026, seed + 2)
        blend(cv, np.clip(big * 1.1 + 0.45 * mid - 0.10, 0, 1) * 0.62 * amount, light)
        blend(cv, np.clip(-big * 1.1 - 0.45 * mid - 0.12, 0, 1) * 0.75 * amount, dark)
        for lv in (-0.18, 0.22):
            cv.mul(1 - 0.17 * amount * np.exp(-((big + 0.3 * mid - lv) / 0.035) ** 2))
        cv.mul(1 + 0.10 * fine + 0.06 * mid)
        r = np.random.default_rng(seed)
        n, m = max(8, int(cv.H / 0.020)), max(8, int(cv.W / 0.020))
        a = np.interp(cv.sv, np.linspace(0, cv.H, n), r.uniform(-1, 1, n))
        b = np.interp(cv.su, np.linspace(-cv.W / 2, cv.W / 2, m), r.uniform(-1, 1, m))
        cv.mul(1 + 0.065 * (a + b))
        cv.hgt = cv.hgt + (0.15 * a + 0.15 * b + 0.18 * fine).astype(np.float32)
    return f


def waves(x, y, R):
    """Overlapping wave scales: (distance from the scale's own centre / R, its row). The lower scale lies on top."""
    h = R * 0.5
    j0 = np.floor(y / h)
    best = np.full(x.shape, 9.0, np.float32)
    row = np.zeros(x.shape, np.float32)
    done = np.zeros(x.shape, bool)
    for dj in (-2, -1, 0, 1):
        j = j0 + dj
        cx = np.where(j % 2 == 0, 0.0, R)
        dx = (x - cx + R) % (2 * R) - R
        d = np.hypot(dx, y - j * h) / R
        new = (d <= 1.0) & ~done
        best = np.where(new, d, best)
        row = np.where(new, j, row)
        done |= new
    return best, row


def lay_waves(hgt, R, white, seed=1, off=0.0, rows_fade=True, amount=0.9, top=False):
    """The wave band along a lower edge: resist-dyed white arcs, broken where the paste cracked, worn away upwards."""
    def f(cv):
        half = np.maximum(cv.half, 1e-3)
        h0 = cv.half_at(off + hgt * 0.4)
        n = max(2, round(h0 / R))  # whole waves along the edge
        x = cv.su / half * n * R
        y = (cv.H - cv.sv if top else cv.sv) - off
        d, row = waves(x, y, R)
        ln = 0.11
        m = np.maximum.reduce([np.clip((ln - np.abs(d - q)) / 0.05, 0, 1) for q in (0.88, 0.56)] + [np.clip((0.24 - d) / 0.06, 0, 1)])
        nz, nf = noise(cv, 0.16, seed), noise(cv, 0.030, seed + 1)
        edge = (row + 1.6) * R * 0.5
        lim = hgt * (1 + 0.10 * nz)
        k = (edge < lim) * (y > 0)
        fade = np.clip(1.25 - y / hgt * 0.75, 0, 1) if rows_fade else 1.0
        crack = 1 - 0.75 * np.clip((nf * 0.7 + nz * 0.6 - 0.42) * 4, 0, 1)
        blend(cv, m * k * fade * crack * amount, white, 0.25)
        cv.mul(1 - 0.16 * k * np.clip(1 - np.abs(d - 0.99) / 0.05, 0, 1))
    return f


def lay_sashiko(name, thread, step=0.150, zone=None, seed=1, kind="cross"):
    """White quilting stitches in the space of the garment. zone(pos) -> 0..1. kind "cross": rows of little crosses;
    "rows": plain running rows; "diamond": a stepped lozenge grid."""
    def f(cv):
        pos = pos_of(name, cv)
        n = noise(cv, 0.10, seed)
        x, y = cv.su + 0.006 * n, cv.sv + 0.006 * n
        z = 1.0 if zone is None else zone(pos)
        w = 0.0085
        if kind == "rows":
            q = (y / (step * 0.5)) % 1 - 0.5
            m = (np.abs(q) * step * 0.5 < w * 0.8) & (np.sin(x * 2 * math.pi / 0.066 + np.floor(y / (step * 0.5)) * 2.1) > -0.15)
        elif kind == "diamond":
            a, b = (x + y) / step, (x - y) / step
            m = np.zeros(cv.su.shape, bool)
            for q, r_ in ((a, b), (b, a)):
                m |= (np.abs(q % 1 - 0.5) * step * 0.707 < w) & (np.abs((r_ * 2.5) % 1 - 0.5) < 0.31)
        else:
            j = np.floor(y / step)
            fx, fy = ((x / step + 0.5 * (j % 2)) % 1 - 0.5) * step, (y / step % 1 - 0.5) * step
            a = 0.29 * step
            m = ((np.abs(fx) < w) & (np.abs(fy) < a)) | ((np.abs(fy) < w) & (np.abs(fx) < a))
        worn = np.clip((noise(cv, 0.20, seed + 1) - 0.50) * 4, 0, 1) * 0.8
        cv.mul(1 - 0.10 * z * (np.abs(n) < 0.0))
        blend(cv, m * z * (0.88 - 0.6 * worn), thread, 1.0)
    return f


def lay_piping(white, dark, width=0.05, seed=1, bottom=True, top=False, edges=True):
    """A white cotton band folded over the edge, greyed and here and there worn through, a dark seam beside it."""
    def f(cv):
        d = np.full(cv.sv.shape, 9.0, np.float32)
        if bottom:
            d = np.minimum(d, cv.sv)
        if top:
            d = np.minimum(d, cv.H - cv.sv)
        if edges and not cv.closed:
            d = np.minimum(d, np.clip(cv.edge, 0, None))
        n, nf = noise(cv, 0.14, seed), noise(cv, 0.035, seed + 1)
        w = width * (1 + 0.12 * n)
        cv.mul(1 - 0.45 * np.exp(-(np.clip(d - w, 0, None) / 0.018) ** 2) * (d > w))
        m = aa(w - d, cv)
        c = P.hexf(white)[None, None, :] * (0.93 + 0.10 * nf + 0.10 * n - 0.16 * np.exp(-(d / 0.010) ** 2))[..., None]
        blend(cv, m, c, 0.8)
        run = np.where(cv.sv < w * 1.02, cv.su, cv.sv) if bottom else cv.sv
        st = (np.abs(d - w * 0.80) < 0.006) & (np.sin(run * 2 * math.pi / 0.058) > -0.1)
        blend(cv, st * 0.7, dark, 0.3)
        blend(cv, m * np.clip((nf + n * 0.6 - 0.75) * 4, 0, 1) * 0.6, dark)
    return f


def lay_wraps(turns, slant, dark, seed=1, tie=None):
    """A strip of cloth wound round a limb: overlapping turns, each with a shadow under its edge and a frayed lip;
    tie: the colour of a cord crossed over the wraps."""
    def f(cv):
        n = noise(cv, 0.16, seed)
        q = cv.V * turns + slant * np.sin(cv.U * 2 * math.pi + 0.6) + 0.10 * n
        k = np.floor(q)
        fr = q - k
        cv.mul(0.90 + 0.17 * rnd(k, 2, seed))
        cv.mul(1 - 0.50 * np.exp(-(fr / 0.13)) + 0.13 * np.exp(-((fr - 0.90) / 0.08) ** 2))
        cv.hgt = cv.hgt + 0.9 * fr
        fz = noise(cv, 0.02, seed + 1)
        blend(cv, ((fr > 0.93 - 0.05 * fz) * 0.35), P.hexf(dark) * 2.4)
        blend(cv, np.clip(n - 0.25, 0, 1) * 0.5, dark)
        if tie:
            for s in (-1, 1):
                d = np.abs(((cv.U + s * cv.V * 1.0 + 0.5 * (s > 0)) * 2) % 1 - 0.5) * cv.W / 2
                cv.mul(1 - 0.35 * np.exp(-(d / 0.030) ** 2))
                blend(cv, (d < 0.014) * 0.95, tie, 1.0)
    return f


def lay_streaks(col_d, col_l, n=16, seed=1, amount=0.30):
    """Long soft folds running down a hanging strip, light beside dark."""
    def f(cv):
        r = random.Random(seed)
        for _ in range(n):
            u, w = r.uniform(-0.95, 0.95) * cv.W / 2, r.uniform(0.010, 0.030)
            v = cv.su - u - 0.03 * np.sin(cv.sv * r.uniform(1.5, 4) + r.uniform(0, 6))
            a, b = sorted((r.uniform(-0.2, 1.0) * cv.H, r.uniform(0.0, 1.2) * cv.H))
            env = np.clip((cv.sv - a) / 0.15, 0, 1) * np.clip((b - cv.sv) / 0.15, 0, 1)
            blend(cv, env * amount * np.exp(-(v / w) ** 2), col_d)
            blend(cv, env * amount * 0.7 * np.exp(-((v - 1.8 * w) / w) ** 2), col_l)
            cv.hgt = cv.hgt - 0.5 * env * np.exp(-(v / w) ** 2)
    return f
