"""Hand-painted atlas for the "Rycerz Zmierzchu" outfit (from the Astrolog / Kapłan Świtu painter): every piece's
rectangle painted from its style. Added for the knight: brushed steel plates with gold filigree and rolled rims
(`steel`), riveted chainmail with a ring relief for the normal map (`mail`), quilting (`quilt`), the "scroll" and
"rivets" band motifs and the order's lantern emblem (`lantern`).

Painted at 2x (2048) and filtered down to 1024. Layers per grid piece, in the piece's own physical coordinates
(su across, sv up from the hem, studs): base colour with a weave and soft mottling, fold shading (valleys darker,
ridges lighter, from the piece's fold values), scattered embroidered stars and constellations, bands (hem, top, open
edges) with star motifs, seams with stitches, light edges. Metal: brass with patina in the low spots, engraved stars
and rings, bright rims. The baked AO is multiplied in afterwards (astrolog.py).
"""

import math
import random

import numpy as np
from PIL import Image, ImageDraw

S = 2  # supersampling


def hexf(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)], dtype=np.float32)


def rgb8(c):
    c = np.clip(np.asarray(c, dtype=np.float32), 0, 1)
    return tuple(int(round(x * 255)) for x in c)


def value_noise(h, w, cell, rng):
    """Smooth noise in [-1, 1] (bicubic upscaled random grid; cell in px)."""
    gh, gw = max(2, int(h / cell) + 2), max(2, int(w / cell) + 2)
    g = rng.random((gh, gw)).astype(np.float32)
    im = Image.fromarray((g * 255).astype(np.uint8), "L").resize((int(gw * cell), int(gh * cell)), Image.BICUBIC)
    a = np.asarray(im, dtype=np.float32)[:h, :w] / 255.0
    return a * 2 - 1


def star_pts(cx, cy, r, points=5, inner=0.42, rot=-90.0):
    out = []
    for k in range(points * 2):
        rr = r if k % 2 == 0 else r * inner
        a = math.radians(rot + 180.0 * k / points)
        out.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    return out


class Canvas:
    """One piece's rectangle: float RGB array + PIL overlay for shapes; physical <-> pixel mapping."""

    def __init__(self, w, h, W, H, row_v=None, row_len=None, closed=True, seed=1):
        self.w, self.h, self.W, self.H = w, h, W, H
        self.rng = np.random.default_rng(seed)
        self.rand = random.Random(seed)
        self.closed = closed
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        self.U = (xx + 0.5) / w
        self.V = 1.0 - (yy + 0.5) / h
        self.su = (self.U - 0.5) * W
        self.sv = self.V * H
        if row_v is not None and row_len is not None:
            half = np.interp(self.V, np.array(row_v), np.array(row_len) / 2.0).astype(np.float32)
        else:
            half = np.full_like(self.V, W / 2.0)
        self.half = half
        self.edge = half - np.abs(self.su)  # distance to the open edge (studs)
        self.inside = self.edge > -0.02
        self.img = np.zeros((h, w, 3), np.float32)
        self.hgt = np.zeros((h, w), np.float32)  # v3: embroidery relief (0..1), turned into a normal map
        self.relief = 0.0  # v3: default relief of overlays (0 = flat print), from the style
        self.ppu = w / W  # px per stud

    def px(self, su, sv):
        return ((su / self.W + 0.5) * self.w, (1.0 - sv / self.H) * self.h)

    def half_at(self, sv):
        v = sv / self.H
        return float(np.interp(v, self.V[::-1, 0], self.half[::-1, 0]))

    def overlay(self, draw_fn, relief=None):
        """draw_fn(ImageDraw) on a transparent layer, composited over the image. relief (v3): the shapes are raised
        thread (height = relief) or, negative, engraved; None = the canvas default (cv.relief)."""
        lay = Image.new("RGBA", (self.w, self.h), (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        draw_fn(d)
        a = np.asarray(lay, dtype=np.float32) / 255.0
        al = a[..., 3:4]
        self.img = self.img * (1 - al) + a[..., :3] * al
        r = self.relief if relief is None else relief
        if r > 0:
            self.hgt = np.maximum(self.hgt, al[..., 0] * r)
        elif r < 0:
            self.hgt = np.minimum(self.hgt, al[..., 0] * r)

    def mul(self, m):
        self.img *= m[..., None] if m.ndim == 2 else m


# ---------------------------------------------------------------------------------------------------------------
# layers


def slub_noise(cv, amount):
    """Linen slubs: thin uneven threads along and across (stretched noise), no regular checker."""
    out = np.zeros((cv.h, cv.w), np.float32)
    for horiz in (True, False):
        if horiz:
            small = cv.rng.random((max(2, cv.h // 2), max(2, cv.w // 24))).astype(np.float32)
        else:
            small = cv.rng.random((max(2, cv.h // 24), max(2, cv.w // 2))).astype(np.float32)
        im = Image.fromarray((small * 255).astype(np.uint8), "L").resize((cv.w, cv.h), Image.BICUBIC)
        a = np.asarray(im, dtype=np.float32) / 255.0 * 2 - 1
        out += np.sign(a) * np.abs(a) ** 1.6
    return out * 0.5 * amount


def base(cv, col, weave=0.05, mottle=0.07, weave_period=0.035, diag=False, slub=0.0):
    c = hexf(col)
    n1 = value_noise(cv.h, cv.w, max(6, cv.ppu * 0.35), cv.rng)
    n2 = value_noise(cv.h, cv.w, max(3, cv.ppu * 0.08), cv.rng)
    k = 1 + mottle * n1 + mottle * 0.4 * n2
    if slub > 0:
        k = k + slub_noise(cv, slub)
    if weave > 0:
        p = weave_period
        if diag:
            wv = np.sin(2 * math.pi * (cv.su + cv.sv) / p) * np.sin(2 * math.pi * (cv.su - cv.sv) / (p * 1.7))
        else:
            wv = 0.6 * np.sin(2 * math.pi * cv.su / p) + 0.6 * np.sin(2 * math.pi * cv.sv / p)
            wv = np.sign(wv) * np.abs(wv) ** 0.5 * 0.7
        k = k + weave * wv
    cv.img[:] = c[None, None, :] * k[..., None]


def fold_shade(cv, fold, amount=0.22, row_v=None, ridge=0.8):
    """fold: R x C values (-1 valley .. 1 ridge); mapped along each row by its own length. ridge: how much a ridge
    lightens (kaplan v3: 0.25 on white linen, or the ridges burn out to pure white)."""
    if fold is None:
        return
    F = np.asarray(fold, dtype=np.float32)
    R, C = F.shape
    rv = np.array(row_v if row_v is not None else np.linspace(0, 1, R), dtype=np.float32)
    jf = np.interp(cv.V, rv, np.arange(R, dtype=np.float32))
    frac = np.clip((cv.su + cv.half) / np.maximum(1e-4, 2 * cv.half), 0, 1)
    segs = C if cv.closed else C - 1
    fi = frac * segs
    j0 = np.clip(np.floor(jf).astype(int), 0, R - 1)
    j1 = np.clip(j0 + 1, 0, R - 1)
    tj = jf - np.floor(jf)
    i0 = np.floor(fi).astype(int)
    ti = fi - i0
    i1 = i0 + 1
    if cv.closed:
        i0, i1 = i0 % C, i1 % C
    else:
        i0, i1 = np.clip(i0, 0, C - 1), np.clip(i1, 0, C - 1)
    f = (F[j0, i0] * (1 - ti) * (1 - tj) + F[j0, i1] * ti * (1 - tj) + F[j1, i0] * (1 - ti) * tj
         + F[j1, i1] * ti * tj)
    cv.mul(1 + amount * np.where(f < 0, f * 1.25, f * ridge))


def stars(cv, density, cols, size=(0.025, 0.06), hem_boost=0.0, hem_h=0.6, avoid_bottom=0.0, avoid_top=0.0,
          edge_margin=0.0, eight=0.25, glow=None):
    """Scattered embroidered stars: 4-, 5- and 8-point, in thread colours `cols`."""
    area = cv.W * cv.H
    n = int(area * density * (1 + hem_boost * 0.5))
    rnd = cv.rand
    pts = []
    tries = 0
    while len(pts) < n and tries < n * 30:
        tries += 1
        sv = rnd.uniform(avoid_bottom, cv.H - avoid_top)
        if hem_boost > 0 and sv > hem_h and rnd.random() < hem_boost * 0.6:
            continue
        half = cv.half_at(sv)
        su = rnd.uniform(-half + edge_margin, half - edge_margin)
        r = rnd.uniform(*size)
        if any((su - a) ** 2 + (sv - b) ** 2 < (r + c + 0.02) ** 2 for a, b, c in pts):
            continue
        pts.append((su, sv, r))

    def draw(d):
        for su, sv, r in pts:
            x, y = cv.px(su, sv)
            rp = r * cv.ppu
            col = rgb8(hexf(rnd.choice(cols)))
            kind = rnd.random()
            if kind < eight:
                d.polygon(star_pts(x, y, rp, 8, 0.38, rnd.uniform(0, 45)), fill=col)
            elif kind < 0.6:
                d.polygon(star_pts(x, y, rp, 4, 0.3, -90 + rnd.uniform(-10, 10)), fill=col)
            else:
                d.polygon(star_pts(x, y, rp * 0.85, 5, 0.45, -90 + rnd.uniform(-20, 20)), fill=col)
            d.ellipse((x - rp * 0.18, y - rp * 0.18, x + rp * 0.18, y + rp * 0.18), fill=rgb8(hexf("#FFF1CF")))
    cv.overlay(draw)
    return pts


def constellations(cv, count, col, dot="#E9E2CF", avoid_bottom=0.0, avoid_top=0.0, scale=1.0):
    """Small constellations: 3-6 dots joined by a thin thread line (dashed), a bigger star at one end."""
    rnd = cv.rand

    def draw(d):
        for _ in range(count):
            sv = rnd.uniform(avoid_bottom + 0.1, max(avoid_bottom + 0.11, cv.H - avoid_top - 0.1))
            half = cv.half_at(sv)
            if half < 0.2:
                continue
            su = rnd.uniform(-half + 0.12, half - 0.12)
            k = rnd.randint(3, 6)
            pts = [(su, sv)]
            ang = rnd.uniform(0, 2 * math.pi)
            for _ in range(k - 1):
                ang += rnd.uniform(-1.1, 1.1)
                step = rnd.uniform(0.07, 0.15) * scale
                pts.append((pts[-1][0] + math.cos(ang) * step, pts[-1][1] + math.sin(ang) * step))
            pp = [cv.px(a, b) for a, b in pts]
            lw = max(1, int(0.006 * cv.ppu))
            for (x0, y0), (x1, y1) in zip(pp, pp[1:]):
                # dashed thread line
                L = math.hypot(x1 - x0, y1 - y0)
                nd = max(2, int(L / (0.018 * cv.ppu)))
                for s in range(0, nd, 2):
                    t0, t1 = s / nd, min(1, (s + 1) / nd)
                    d.line((x0 + (x1 - x0) * t0, y0 + (y1 - y0) * t0, x0 + (x1 - x0) * t1, y0 + (y1 - y0) * t1),
                           fill=rgb8(hexf(col)), width=lw)
            for m, (x, y) in enumerate(pp):
                r = (0.014 if m else 0.03) * cv.ppu * scale
                if m == 0:
                    d.polygon(star_pts(x, y, r * 1.4, 4, 0.3), fill=rgb8(hexf("#F2D79A")))
                d.ellipse((x - r * 0.6, y - r * 0.6, x + r * 0.6, y + r * 0.6), fill=rgb8(hexf(dot)))
    cv.overlay(draw)


def band(cv, where, width, ground, line, motif="stars", motif_col=None, spacing=0.16, offset=0.0, lines=2,
         motif_size=0.42):
    """A trim band: where = "bottom" (along the hem), "top", or "edges" (both open edges, along sv).
    Ground fill, `lines` thin gold lines at its borders, a motif repeated along it."""
    g, lc = hexf(ground), hexf(line)
    if where == "bottom":
        m = (cv.sv >= offset) & (cv.sv < offset + width)
    elif where == "top":
        m = (cv.sv > cv.H - offset - width) & (cv.sv <= cv.H - offset)
    else:
        m = (cv.edge >= offset - 0.02) & (cv.edge < offset + width) & cv.inside
    # ground: keep a bit of the cloth's own grain
    grain = cv.img.mean(axis=2, keepdims=True) / max(1e-3, float(cv.img.mean()))
    fill = g[None, None, :] * (0.85 + 0.15 * grain)
    cv.img = np.where(m[..., None], fill, cv.img)
    lw = max(1.0, 0.012 * cv.ppu)
    mc = motif_col or line
    rnd = cv.rand

    def draw(d):
        if where in ("bottom", "top"):
            for k in range(lines):
                s = (offset + (0.015 if k == 0 else width - 0.015)) if where == "bottom" else \
                    (cv.H - offset - (0.015 if k == 0 else width - 0.015))
                _, y = cv.px(0, s)
                d.line((0, y, cv.w, y), fill=rgb8(lc), width=int(lw))
            sv = (offset + width / 2) if where == "bottom" else (cv.H - offset - width / 2)
            half = cv.half_at(sv)
            n = max(1, int(2 * half / spacing))
            for k in range(n + 1):
                su = -half + (k + 0.5) * (2 * half / (n + 1))
                x, y = cv.px(su, sv)
                r = width * motif_size * cv.ppu
                motif_draw(d, motif, x, y, r, k, mc, rnd)
        else:
            for side in (-1, 1):
                pts_in, pts_out = [], []
                for yy in range(0, cv.h, 2):
                    sv = (1.0 - (yy + 0.5) / cv.h) * cv.H
                    half = cv.half_at(sv)
                    for k, store in ((0.015, pts_out), (width - 0.015, pts_in)):
                        su = side * (half - offset - k)
                        store.append(cv.px(su, sv))
                for pl in (pts_out, pts_in)[:lines]:
                    d.line(pl, fill=rgb8(lc), width=int(lw))
                n = max(1, int(cv.H / spacing))
                for k in range(n):
                    sv = (k + 0.5) * cv.H / n
                    half = cv.half_at(sv)
                    su = side * (half - offset - width / 2)
                    x, y = cv.px(su, sv)
                    motif_draw(d, motif, x, y, width * motif_size * cv.ppu, k, mc, rnd)
    cv.overlay(draw)


def motif_draw(d, motif, x, y, r, k, col, rnd):
    c = rgb8(hexf(col))
    if motif == "stars":
        if k % 2 == 0:
            d.polygon(star_pts(x, y, r, 8, 0.4, 0), fill=c)
            d.ellipse((x - r * .2, y - r * .2, x + r * .2, y + r * .2), fill=rgb8(hexf("#FFE7B0")))
        else:
            d.ellipse((x - r * .28, y - r * .28, x + r * .28, y + r * .28), fill=c)
            d.polygon(star_pts(x, y, r * 0.6, 4, 0.25, -90), fill=c)
    elif motif == "diamonds":
        d.polygon([(x, y - r), (x + r * .7, y), (x, y + r), (x - r * .7, y)], outline=c, width=max(1, int(r * .18)))
        d.ellipse((x - r * .22, y - r * .22, x + r * .22, y + r * .22), fill=c)
    elif motif == "moons":
        moon(d, x, y, r, (k % 8) / 8.0, c)
    elif motif == "moonstar":
        # v4: the cuff's embroidery: crescents and eight-point stars in turn
        if k % 2 == 0:
            d.polygon(crescent_pts(x, y, r, -30), fill=c)
        else:
            d.polygon(star_pts(x, y, r * 0.95, 8, 0.42, 0), fill=c)
            d.ellipse((x - r * .18, y - r * .18, x + r * .18, y + r * .18), fill=rgb8(hexf("#FFE7B0")))
    elif motif == "dots":
        d.ellipse((x - r * .3, y - r * .3, x + r * .3, y + r * .3), fill=c)
    elif motif == "sun":
        # Kaplan Swiatu: a small sun: eight long and eight short rays round a disc with a light core
        sun_pts(d, x, y, r, 16, c)
    elif motif == "rays":
        # a half sun rising from the band's lower line: a half disc and seven rays fanning up
        if k % 2 == 0:
            for a in range(-75, 76, 25):
                ca, sa = math.sin(math.radians(a)), -math.cos(math.radians(a))
                L = r * (1.25 if a % 50 == 0 else 0.95)
                w = r * 0.13
                d.polygon([(x + ca * r * 0.5 - sa * w, y + r * 0.45 + sa * r * 0.5 + ca * w * 0),
                           (x + ca * L, y + r * 0.45 + sa * L),
                           (x + ca * r * 0.5 + sa * w, y + r * 0.45 + sa * r * 0.5)], fill=c)
            d.pieslice((x - r * 0.48, y - r * 0.03, x + r * 0.48, y + r * 0.93), 180, 360, fill=c)
        else:
            d.polygon([(x, y - r * 0.4), (x + r * 0.22, y), (x, y + r * 0.4), (x - r * 0.22, y)], fill=c)
    elif motif == "lace":
        # painted openwork lace: scallops along the lower edge, holes (dark) in two rows
        sh = rgb8(hexf(col) * 0.45)
        d.pieslice((x - r, y - r * 0.2, x + r, y + r * 1.8), 0, 180, outline=c, width=max(1, int(r * 0.12)))
        for dx, dy, rr in ((0, -r * 0.55, 0.22), (-r * 0.55, r * 0.1, 0.16), (r * 0.55, r * 0.1, 0.16),
                           (0, r * 0.45, 0.2)):
            e = r * rr
            d.ellipse((x + dx - e, y + dy - e, x + dx + e, y + dy + e), fill=sh)
    elif motif == "scroll":
        # gold filigree: an S scroll (two opposed curls joined by a stem) with a small leaf, alternate ones mirrored
        sgn = 1 if k % 2 == 0 else -1
        lw = max(1, int(r * 0.16))
        rc = r * 0.42
        for side in (-1, 1):
            cx_, cy_ = x + side * r * 0.5, y - side * sgn * r * 0.12
            st0 = 180 if side * sgn > 0 else 0
            d.arc((cx_ - rc, cy_ - rc, cx_ + rc, cy_ + rc), st0, st0 + 270, fill=c, width=lw)
            e = r * 0.11
            d.ellipse((cx_ - e, cy_ - e, cx_ + e, cy_ + e), fill=c)
        d.line((x - r * 0.5, y + sgn * r * 0.30, x + r * 0.5, y - sgn * r * 0.30), fill=c, width=lw)
        d.polygon([(x, y - r * 0.40), (x + r * 0.15, y), (x, y + r * 0.40), (x - r * 0.15, y)], fill=c)
    elif motif == "rivets":
        d.ellipse((x - r * .32, y - r * .32, x + r * .32, y + r * .32), fill=rgb8(hexf(col) * 0.45))
        d.ellipse((x - r * .26, y - r * .30, x + r * .22, y + r * .18), fill=c)
        d.ellipse((x - r * .16, y - r * .22, x - r * .02, y - r * .08), fill=rgb8(np.clip(hexf(col) * 1.5, 0, 1)))
    elif motif == "studs":
        d.ellipse((x - r * .5, y - r * .5, x + r * .5, y + r * .5), fill=c)
        d.ellipse((x - r * .2, y - r * .35, x + r * .05, y - r * .1), fill=rgb8(hexf("#F4E2B0")))


def sun_pts(d, x, y, r, rays, col, core="#FFE9B8", ring=None):
    """A sun: `rays` alternately long and short pointed rays round a disc, a light core (drawn with ImageDraw)."""
    for k in range(rays):
        a = 2 * math.pi * k / rays - math.pi / 2
        L = r * (1.0 if k % 2 == 0 else 0.72)
        w = math.pi / rays * 0.55
        p0 = (x + math.cos(a - w) * r * 0.46, y + math.sin(a - w) * r * 0.46)
        p1 = (x + math.cos(a) * L, y + math.sin(a) * L)
        p2 = (x + math.cos(a + w) * r * 0.46, y + math.sin(a + w) * r * 0.46)
        d.polygon([p0, p1, p2], fill=col)
    e = r * 0.5
    d.ellipse((x - e, y - e, x + e, y + e), fill=col)
    if ring is not None:
        e2 = r * 0.4
        d.ellipse((x - e2, y - e2, x + e2, y + e2), outline=ring, width=max(1, int(r * 0.06)))
    if core:
        e3 = r * 0.22
        d.ellipse((x - e3, y - e3, x + e3, y + e3), fill=rgb8(hexf(core)))


def crescent_pts(x, y, r, rot=-30.0, inner=0.78, off=0.42, count=20):
    """A sharp crescent: the outer circle's arc minus an offset inner circle (pointed horns), as a polygon."""
    pts = []
    ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    # horns where the two circles cross: solve |p| = r and |p - (off r, 0)| = inner r
    cx = (1 + off * off - inner * inner) / (2 * off)
    cx = max(-0.999, min(0.999, cx))
    a0 = math.acos(cx)
    for k in range(count + 1):  # the outer arc, away from the inner circle
        a = a0 + (2 * math.pi - 2 * a0) * k / count
        pts.append((r * math.cos(a), r * math.sin(a)))
    ia = math.atan2(r * math.sin(a0), r * math.cos(a0) - off * r)
    for k in range(1, count):  # back along the inner circle's far side (through 180 degrees)
        a = -ia - (2 * math.pi - 2 * ia) * k / count
        pts.append((off * r + inner * r * math.cos(a), inner * r * math.sin(a)))
    return [(x + px * ca - py * sa, y + px * sa + py * ca) for px, py in pts]


def moon(d, x, y, r, phase, col, dark=(40, 34, 52)):
    """A moon phase disc: phase 0 new .. 0.5 full .. 1 new."""
    d.ellipse((x - r, y - r, x + r, y + r), outline=col, width=max(1, int(r * 0.12)))
    if abs(phase - 0.5) < 0.07:
        d.ellipse((x - r, y - r, x + r, y + r), fill=col)
        return
    if phase < 0.06 or phase > 0.94:
        return
    d.ellipse((x - r, y - r, x + r, y + r), fill=col)
    off = (phase - 0.5) * 4 * r if phase < 0.5 else (phase - 0.5) * 4 * r
    sx = -off if phase < 0.5 else off
    d.ellipse((x - r + sx * 0.9, y - r, x + r + sx * 0.9, y + r), fill=dark)
    d.ellipse((x - r, y - r, x + r, y + r), outline=col, width=max(1, int(r * 0.12)))


def seams(cv, at_su, col, stitch=True):
    """Vertical seams at given su positions (fractions of the half length, -1..1): a darker line with stitches."""
    rnd = cv.rand

    def draw(d):
        for f in at_su:
            pts = []
            for yy in range(0, cv.h, 2):
                sv = (1.0 - (yy + 0.5) / cv.h) * cv.H
                pts.append(cv.px(f * cv.half_at(sv), sv))
            d.line(pts, fill=rgb8(hexf(col) * 0.55), width=max(1, int(0.008 * cv.ppu)))
            if stitch:
                step = max(3, int(0.03 * cv.ppu))
                for k in range(0, len(pts) - 1, max(1, step // 2)):
                    x, y = pts[k]
                    d.line((x + 0.01 * cv.ppu, y, x + 0.01 * cv.ppu, y + step * 0.5),
                           fill=rgb8(hexf(col) * 1.25), width=1)
    cv.overlay(draw)


def rows_lines(cv, svs, col, width=0.01):
    def draw(d):
        for s in svs:
            _, y = cv.px(0, s)
            d.line((0, y, cv.w, y), fill=rgb8(hexf(col)), width=max(1, int(width * cv.ppu)))
    cv.overlay(draw)


def edge_light(cv, amount=0.18, width=0.03, top=True, bottom=True, edges=True):
    k = np.zeros_like(cv.V)
    if bottom:
        k = np.maximum(k, 1 - np.clip(cv.sv / width, 0, 1))
    if top:
        k = np.maximum(k, 1 - np.clip((cv.H - cv.sv) / width, 0, 1))
    if edges and not cv.closed:
        k = np.maximum(k, 1 - np.clip(cv.edge / width, 0, 1))
    cv.mul(1 + amount * k)


def brass(cv, col="#B08A4A", patina=0.55, engrave=None, rims=True):
    base(cv, col, weave=0.0, mottle=0.10)
    n = value_noise(cv.h, cv.w, max(4, cv.ppu * 0.06), cv.rng)
    n2 = value_noise(cv.h, cv.w, max(3, cv.ppu * 0.02), cv.rng)
    pat = np.clip((n * 0.7 + n2 * 0.5 - 0.25) * 1.6, 0, 1) * patina
    green = hexf("#4D5A44")
    cv.img = cv.img * (1 - pat[..., None] * 0.65) + green[None, None, :] * pat[..., None] * 0.45
    # brushed streaks
    st = value_noise(cv.h, max(4, cv.w // 8), 2, cv.rng)
    st = np.asarray(Image.fromarray(((st + 1) * 127).astype(np.uint8)).resize((cv.w, cv.h), Image.BILINEAR),
                    dtype=np.float32) / 127 - 1
    cv.mul(1 + 0.05 * st)
    if rims:
        edge_light(cv, 0.35, 0.025, edges=True)
    if engrave:
        engrave(cv)


def leather(cv, col="#3B2A1F", stitch_edges=True, stitch_rows=None):
    base(cv, col, weave=0.0, mottle=0.12)
    n = value_noise(cv.h, cv.w, max(2, cv.ppu * 0.012), cv.rng)
    cv.mul(1 + 0.06 * n)
    sc = rgb8(hexf(col) * 1.9)

    def draw(d):
        step = max(4, int(0.035 * cv.ppu))
        for s in (stitch_rows or []):
            _, y = cv.px(0, s)
            for x in range(0, cv.w, step):
                d.line((x, y, x + step * 0.55, y), fill=sc, width=max(1, int(0.007 * cv.ppu)))
    cv.overlay(draw)
    edge_light(cv, 0.25, 0.02, edges=stitch_edges)


def crystal_painted(cv, foot=0.22, facets=8):
    """v4: a crystal that reads without emission (Roblox layered clothing has no emissive map): a brass cup at the
    foot (V < foot), then amber #FFB35C deepening to a warm orange low on each facet and lightening to a pale
    gold core at the tip; alternate facets lighter / darker, a white glint on two facets (lit from the upper left)."""
    t = np.clip((cv.V - foot) / max(1e-3, 1 - foot), 0, 1)
    brass_c, deep, amber, pale, core = (hexf(h) for h in ("#B08A4A", "#C8601C", "#FFB35C", "#FFD596", "#FFEFCC"))
    stops = [(0.0, deep), (0.45, amber), (0.82, pale), (1.0, core)]
    col = np.zeros((cv.h, cv.w, 3), np.float32)
    for (t0, c0), (t1, c1) in zip(stops[:-1], stops[1:]):
        m = (t >= t0) & (t <= t1)
        k = ((t - t0) / (t1 - t0))[..., None]
        col = np.where(m[..., None], c0 * (1 - k) + c1 * k, col)
    sector = np.floor(cv.U * facets).astype(int)
    fu = cv.U * facets - sector
    shade = np.where(sector % 2 == 0, 1.06, 0.88)
    # the facet edges: a thin light line (a cut edge catching the light)
    edge = np.exp(-((np.minimum(fu, 1 - fu)) / 0.06) ** 2) * 0.25 * (t > 0)
    col = col * shade[..., None] * (1 + edge[..., None])
    glint = np.exp(-(((fu - 0.45) / 0.12) ** 2 + ((t - 0.66) / 0.08) ** 2)) * (sector == 3)
    col = col * (1 - glint[..., None] * 0.75) + glint[..., None] * 0.75
    # the brass cup
    cup = cv.V < foot
    cv.img = np.where(cup[..., None], brass_c[None, None, :] * (0.9 + 0.25 * np.sin(cv.V / foot * math.pi))[..., None],
                      col)
    lip = np.exp(-((cv.V - foot) / 0.03) ** 2)
    cv.mul(1 - 0.35 * lip)


def steel(cv, col="#8C9298", rims=True, rim_col="#C9A24E", rim_w=0.035, lames=None, bright=0.0, grime=0.25,
          recess=1.0):
    """Brushed steel (painted for a game without reflections): a cool base with long brushing streaks along v, a
    soft vertical gradient (lighter top: sky), grime darker in the low half, lames as engraved lines with a lit
    ridge, a rolled gold (or steel) rim at the open edges and the top / bottom. recess > 1 darkens the grooves, the
    lame shadows and the line under the rim (rycerz v3: ~1 tone darker)."""
    base(cv, col, weave=0.0, mottle=0.06)
    st = value_noise(max(4, cv.h // 10), cv.w, 2, cv.rng)
    st = np.asarray(Image.fromarray(((st + 1) * 127).astype(np.uint8)).resize((cv.w, cv.h), Image.BILINEAR),
                    dtype=np.float32) / 127 - 1
    cv.mul(1 + 0.07 * st)
    cv.mul(0.86 + 0.24 * np.clip(cv.V, 0, 1) + bright)
    g = value_noise(cv.h, cv.w, max(4, cv.ppu * 0.12), cv.rng)
    dirt = np.clip(1 - cv.V * 1.6, 0, 1) * (0.5 + 0.5 * g) * grime
    cv.img = cv.img * (1 - dirt[..., None] * 0.35) + hexf("#3A3630")[None, None, :] * (dirt[..., None] * 0.2)
    if lames:
        for lv in lames:  # v fractions: a groove (dark, engraved) with a lit ridge above it
            dv = cv.V - lv
            groove = np.exp(-(dv / 0.012) ** 2)
            ridge = np.exp(-((dv - 0.03) / 0.02) ** 2)
            shadow = np.where(dv < 0, np.exp(dv / 0.05), 0.0)
            cv.mul(1 - min(0.8, 0.45 * recess) * groove + 0.22 * ridge - 0.12 * recess * shadow)
            cv.hgt = np.minimum(cv.hgt, -0.6 * groove)
    if rims:
        rc = hexf(rim_col)
        k = np.zeros_like(cv.V, dtype=bool)
        k |= cv.sv < rim_w
        k |= (cv.H - cv.sv) < rim_w
        if not cv.closed:
            k |= cv.edge < rim_w
        # the rolled rim: gold, lit in the middle, a dark line where it meets the plate
        dist = np.minimum(cv.sv, cv.H - cv.sv)
        if not cv.closed:
            dist = np.minimum(dist, cv.edge)
        t = np.clip(dist / rim_w, 0, 1)
        roll = 0.75 + 0.55 * np.sin(np.pi * t)
        fill = rc[None, None, :] * roll[..., None]
        cv.img = np.where(k[..., None], fill, cv.img)
        line = np.exp(-((dist - rim_w) / 0.006) ** 2)
        cv.mul(1 - min(0.85, 0.5 * recess) * line)
        if recess > 1.0:  # a soft dark band inside the rim (the plate dips before the roll)
            cv.mul(1 - 0.10 * (recess - 1.0) * 2.5 * np.exp(-((dist - rim_w - 0.02) / 0.02) ** 2))
        cv.hgt = np.maximum(cv.hgt, np.where(k, 0.7 * np.sin(np.pi * t), 0.0))


def mail(cv, col="#7B8189", ring=0.034, dark="#3A4048"):
    """Riveted chainmail: rows of rings (every other row shifted half a ring), each ring a lit upper arc and a dark
    lower arc, dark gaps between; the ring relief goes into the height (normal map)."""
    s = ring
    rv = cv.sv / (s * 0.62)
    row = np.floor(rv)
    fu = cv.su / s + 0.5 * (row % 2)
    cu = fu - np.round(fu)
    cvv = rv - row - 0.5
    rr = np.sqrt(cu ** 2 + (cvv * 0.62 / 0.62) ** 2)
    ringm = np.exp(-((rr - 0.34) / 0.15) ** 2)
    lit = np.clip(-cvv * 2.2 + 0.3, 0, 1)
    c = hexf(col)
    dk = hexf(dark)
    n = value_noise(cv.h, cv.w, max(4, cv.ppu * 0.2), cv.rng)
    metal = c[None, None, :] * (0.75 + 0.55 * lit[..., None]) * (1 + 0.08 * n[..., None])
    a = ringm[..., None]
    cv.img = dk[None, None, :] * (1 - a) + metal * a
    cv.hgt = np.maximum(cv.hgt, ringm * 0.8 - 0.3)
    cv.mul(0.85 + 0.25 * np.clip(cv.V, 0, 1))


def quilt(cv, col, spacing=0.12, diag=True, line_dark=0.62):
    """Quilted padding (gambeson): diamond stitch lines, the padding puffed between them (lighter middle)."""
    base(cv, col, weave=0.04, mottle=0.06)
    if diag:
        a = (cv.su + cv.sv) / spacing
        b = (cv.su - cv.sv) / spacing
    else:
        a, b = cv.su / spacing, cv.sv / spacing
    da, db = np.abs(a - np.round(a)), np.abs(b - np.round(b))
    m = np.minimum(da, db)
    puff = np.clip(m / 0.5, 0, 1) ** 0.6
    line = np.exp(-(m / 0.05) ** 2)
    cv.mul((0.80 + 0.3 * puff) * (1 - (1 - line_dark) * line))
    cv.hgt = np.minimum(cv.hgt, -0.5 * line)


def lantern(d, x, y, h, gold, flame=(255, 179, 92), core=(255, 236, 196), dark=(16, 22, 38), shadow=None,
            rays=True, field=(27, 38, 62)):
    """The order's lantern (emblem), centred at x, y, h = the emblem's full height in px. With rays: a gold ring
    with sixteen rays round a dark field, the lantern inside it. The lantern: a ring handle, a pointed roof with an
    eave, a narrow glass body (four bars) with a warm glow and a flame, a base and a drop finial; every gold shape
    has a dark outline so it reads from far away."""
    lw = max(1, int(h * 0.022))
    ol = max(1, int(h * 0.016))
    if rays:
        R = h * 0.5
        if shadow is not None:
            o = max(2, h * 0.015)
            d.ellipse((x - R * 0.72 + o, y - R * 0.72 + o, x + R * 0.72 + o, y + R * 0.72 + o), fill=shadow)
        for k in range(16):
            a = 2 * math.pi * k / 16 - math.pi / 2
            L = R * (1.0 if k % 2 == 0 else 0.86)
            ww = math.pi / 16 * 0.38
            p0 = (x + math.cos(a - ww) * R * 0.7, y + math.sin(a - ww) * R * 0.7)
            p1 = (x + math.cos(a) * L, y + math.sin(a) * L)
            p2 = (x + math.cos(a + ww) * R * 0.7, y + math.sin(a + ww) * R * 0.7)
            d.polygon([p0, p1, p2], fill=gold, outline=dark)
        d.ellipse((x - R * 0.74, y - R * 0.74, x + R * 0.74, y + R * 0.74), fill=gold, outline=dark)
        d.ellipse((x - R * 0.66, y - R * 0.66, x + R * 0.66, y + R * 0.66), fill=field, outline=dark)
        h = h * 0.62
    elif shadow is not None:
        o = max(2, h * 0.02)
        lantern(d, x + o, y + o, h, shadow, flame=shadow, core=shadow, dark=shadow, rays=False, field=shadow)
    w = h * 0.40
    top = y - h * 0.5
    e = h * 0.075
    d.ellipse((x - e, top, x + e, top + 2 * e), outline=gold, width=max(1, int(h * 0.04)))
    rt, rb = top + h * 0.14, top + h * 0.31
    d.polygon([(x, rt), (x + w * 0.58, rb), (x - w * 0.58, rb)], fill=gold, outline=dark)
    d.rectangle((x - w * 0.66, rb, x + w * 0.66, rb + h * 0.045), fill=gold, outline=dark)
    gt, gb = rb + h * 0.045, top + h * 0.78
    d.polygon([(x - w * 0.44, gt), (x + w * 0.44, gt), (x + w * 0.36, gb), (x - w * 0.36, gb)], fill=flame,
              outline=dark)
    mid = tuple(int((a_ + b_) / 2) for a_, b_ in zip(flame, core))
    d.ellipse((x - w * 0.26, gt + h * 0.06, x + w * 0.26, gb - h * 0.05), fill=mid)
    fx, fy = x, (gt + gb) / 2 + h * 0.04
    d.polygon([(fx, fy - h * 0.16), (fx + w * 0.15, fy - h * 0.01), (fx, fy + h * 0.07),
               (fx - w * 0.15, fy - h * 0.01)], fill=core)
    for k in (-1, 1):
        d.line((x + k * w * 0.16, gt, x + k * w * 0.13, gb), fill=dark, width=ol)
    d.line((x - w * 0.44, gt, x - w * 0.36, gb), fill=gold, width=lw)
    d.line((x + w * 0.44, gt, x + w * 0.36, gb), fill=gold, width=lw)
    d.rectangle((x - w * 0.54, gb, x + w * 0.54, gb + h * 0.06), fill=gold, outline=dark)
    d.polygon([(x - w * 0.34, gb + h * 0.06), (x + w * 0.34, gb + h * 0.06), (x, top + h * 0.98)], fill=gold,
              outline=dark)


def paint_piece(cv, st, fold=None, row_v=None):
    """Applies a style dict (see astrolog.py STYLES)."""
    kind = st.get("kind", "cloth")
    cv.relief = st.get("relief", 0.0)
    if kind == "brass":
        brass(cv, st.get("col", "#B08A4A"), st.get("patina", 0.55), st.get("engrave"))
    elif kind == "leather":
        leather(cv, st.get("col", "#3B2A1F"), stitch_rows=st.get("stitch_rows"))
    elif kind == "crystal":
        c0, c1 = hexf("#FFB35C"), hexf("#FFF0C8")
        r = np.clip(np.abs(cv.U - 0.5) * 2, 0, 1)
        t = (1 - r) ** 1.5
        cv.img = c0[None, None, :] * (1 - t[..., None]) + c1[None, None, :] * t[..., None]
        cv.mul(1 + 0.15 * value_noise(cv.h, cv.w, max(3, cv.ppu * 0.05), cv.rng))
    elif kind == "crystal4":
        crystal_painted(cv, st.get("foot", 0.22))
    elif kind == "steel":
        steel(cv, st.get("col", "#8C9298"), st.get("rims", True), st.get("rim_col", "#C9A24E"),
              st.get("rim_w", 0.035), st.get("lames"), st.get("bright", 0.0), st.get("grime", 0.25),
              st.get("recess", 1.0))
    elif kind == "mail":
        mail(cv, st.get("col", "#7B8189"), st.get("ring", 0.034))
        if fold is not None and st.get("fold_amount", 0.0):
            fold_shade(cv, fold, st.get("fold_amount"), row_v, st.get("ridge", 0.5))
    elif kind == "quilt":
        quilt(cv, st["col"], st.get("spacing", 0.12), st.get("diag", True))
        if fold is not None and st.get("fold_amount", 0.0):
            fold_shade(cv, fold, st.get("fold_amount"), row_v, st.get("ridge", 0.6))
    else:
        base(cv, st["col"], weave=st.get("weave", 0.05), mottle=st.get("mottle", 0.07),
             weave_period=st.get("weave_period", 0.035), diag=st.get("diag", False), slub=st.get("slub", 0.0))
        if st.get("fold_amount", 0.24) and fold is not None:
            fold_shade(cv, fold, st.get("fold_amount", 0.24), row_v, st.get("ridge", 0.8))
        if st.get("gradient"):
            g0, g1 = st["gradient"]
            cv.mul(g0 + (g1 - g0) * np.clip(cv.V, 0, 1))
    for layer in st.get("layers", []):
        layer(cv)
    if kind == "cloth":
        edge_light(cv, st.get("edge_light", 0.14), 0.03)


# ---------------------------------------------------------------------------------------------------------------
# v2: stars in zones (hem, open edges, top) instead of an even scatter, and big gold-thread constellations

# 5-7 star figures (x right, y up, about -1..1); the first star is the brightest
CONSTELLATIONS = {
    "wielki_woz": [(-1.0, 0.05), (-0.62, 0.18), (-0.25, 0.12), (0.08, -0.02), (0.22, -0.42), (0.78, -0.5),
                   (0.9, -0.08)],
    "kasjopeja": [(-1.0, 0.3), (-0.55, -0.25), (-0.05, 0.12), (0.45, -0.35), (0.95, 0.25)],
    "orion": [(-0.45, 0.95), (0.5, 0.85), (-0.12, 0.05), (0.02, 0.0), (0.16, -0.05), (-0.5, -0.9), (0.55, -0.85)],
    "labedz": [(0.0, 1.0), (0.0, 0.35), (0.0, -0.3), (0.0, -0.95), (-0.75, 0.3), (0.75, 0.42)],
    "lira": [(0.0, 0.95), (-0.18, 0.35), (0.25, 0.3), (-0.05, -0.55), (0.42, -0.6)],
}
CONST_EDGES = {
    "wielki_woz": [(0, 1), (1, 2), (2, 3), (3, 4), (4, 5), (5, 6), (6, 3)],
    "kasjopeja": [(0, 1), (1, 2), (2, 3), (3, 4)],
    "orion": [(0, 2), (1, 4), (2, 3), (3, 4), (2, 5), (4, 6)],
    "labedz": [(0, 1), (1, 2), (2, 3), (4, 1), (1, 5)],
    "lira": [(0, 1), (0, 2), (1, 2), (1, 3), (2, 4), (3, 4)],
}


def big_constellation(cv, name, su, sv, size, col="#D9B45E", rot=0.0, star_col="#F2DDA0", thread=1.0):
    """A large embroidered constellation: a solid couched gold thread joining 5-7 eight-point stars."""
    pts0 = CONSTELLATIONS[name]
    ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    pts = [(su + size * (x * ca - y * sa), sv + size * (x * sa + y * ca)) for x, y in pts0]

    pp = [cv.px(a, b) for a, b in pts]
    lw = max(2, int(0.013 * cv.ppu * thread))
    o = max(1, S)  # 1 px of the final 1024 atlas
    shade = rgb8(hexf(col) * 0.32)
    light = rgb8(np.minimum(hexf(col) * 1.45, 1.0))

    def shadow(d):
        for i, j in CONST_EDGES[name]:
            (x0, y0), (x1, y1) = pp[i], pp[j]
            d.line((x0 + o, y0 + o, x1 + o, y1 + o), fill=shade, width=lw + o)
        for m, (x, y) in enumerate(pp):
            r = (0.05 if m == 0 else 0.032) * cv.ppu * max(0.6, size / 0.35)
            d.polygon(star_pts(x + o, y + o, r * 1.08, 8, 0.36, 0), fill=shade)

    def draw(d):
        for i, j in CONST_EDGES[name]:
            (x0, y0), (x1, y1) = pp[i], pp[j]
            d.line((x0, y0, x1, y1), fill=rgb8(hexf(col)), width=lw)
            # the light edge of the couched thread (upper left)
            d.line((x0 - o * 0.5, y0 - o * 0.5, x1 - o * 0.5, y1 - o * 0.5), fill=light, width=max(1, lw // 3))
        for m, (x, y) in enumerate(pp):
            r = (0.05 if m == 0 else 0.032) * cv.ppu * max(0.6, size / 0.35)
            d.polygon(star_pts(x, y, r, 8, 0.36, 0), fill=rgb8(hexf(col)))
            d.polygon(star_pts(x - o * 0.5, y - o * 0.5, r * 0.62, 8, 0.36, 0), fill=light)
            d.polygon(star_pts(x, y, r * 0.55, 4, 0.3, -45), fill=rgb8(hexf(star_col)))
            d.ellipse((x - r * 0.16, y - r * 0.16, x + r * 0.16, y + r * 0.16), fill=rgb8(hexf("#FFF1CF")))
    cv.overlay(shadow, relief=0.0)
    cv.overlay(draw, relief=1.0)


def stars_zones(cv, density, cols, size=(0.02, 0.045), bottom=0.0, top=0.0, edges=0.0, sparse=0.0, seed_avoid=()):
    """Stars only in zones: a band of height `bottom` above the hem (densest at the hem), `top` under the top edge,
    `edges` along the open edges; `sparse` = density of a light scatter over the rest (the plain field)."""
    rnd = cv.rand
    pts = []

    def ok(su, sv, r):
        if any((su - a) ** 2 + (sv - b) ** 2 < (r + c + 0.025) ** 2 for a, b, c in pts):
            return False
        return not any((su - a) ** 2 + (sv - b) ** 2 < rr ** 2 for a, b, rr in seed_avoid)

    def scatter(n, pick):
        tries = 0
        while n > 0 and tries < 4000:
            tries += 1
            q = pick()
            if q is None:
                continue
            su, sv = q
            r = rnd.uniform(*size)
            if ok(su, sv, r):
                pts.append((su, sv, r))
                n -= 1

    if bottom > 0:
        def pb():
            sv = bottom * (rnd.random() ** 1.6)
            h = cv.half_at(sv)
            return (rnd.uniform(-h + 0.03, h - 0.03), sv)
        scatter(int(density * cv.W * bottom), pb)
    if top > 0:
        def pt():
            sv = cv.H - top * (rnd.random() ** 1.4)
            h = cv.half_at(sv)
            return (rnd.uniform(-h + 0.03, h - 0.03), sv)
        scatter(int(density * cv.W * top), pt)
    if edges > 0 and not cv.closed:
        def pe():
            sv = rnd.uniform(0.0, cv.H)
            h = cv.half_at(sv)
            e = edges * (rnd.random() ** 1.5)
            return (rnd.choice((-1, 1)) * (h - e), sv)
        scatter(int(density * cv.H * edges * 2), pe)
    if sparse > 0:
        def ps():
            sv = rnd.uniform(0, cv.H)
            h = cv.half_at(sv)
            return (rnd.uniform(-h, h), sv)
        scatter(int(sparse * cv.W * cv.H), ps)

    def draw(d):
        for su, sv, r in pts:
            x, y = cv.px(su, sv)
            rp = r * cv.ppu
            col = rgb8(hexf(rnd.choice(cols)))
            kind = rnd.random()
            if kind < 0.3:
                d.polygon(star_pts(x, y, rp, 8, 0.38, rnd.uniform(0, 45)), fill=col)
            elif kind < 0.7:
                d.polygon(star_pts(x, y, rp, 4, 0.3, -90 + rnd.uniform(-10, 10)), fill=col)
            else:
                d.ellipse((x - rp * 0.3, y - rp * 0.3, x + rp * 0.3, y + rp * 0.3), fill=col)
            d.ellipse((x - rp * 0.16, y - rp * 0.16, x + rp * 0.16, y + rp * 0.16), fill=rgb8(hexf("#FFF1CF")))
    cv.overlay(draw)
