"""Hand-painted atlas for the outfits (copied for "Mag Szronu" from kaplan_switu_paint.py, origin astrolog): every
piece's rectangle painted from its style. Mag Szronu adds the motifs "flake" (six-armed snowflake), "icicle"
(icicles hanging from the band's top line), "rune" (angular frost runes) and the painters fur(), ice_crystal(),
vial() and silver().

Painted at 2x (2048) and filtered down to 1024. Layers per grid piece, in the piece's own physical coordinates
(su across, sv up from the hem, studs): base colour with a weave and soft mottling, fold shading (valleys darker,
ridges lighter, from the piece's fold values), scattered embroidered stars and constellations, bands (hem, top, open
edges) with star motifs, seams with stitches, light edges. Metal: brass with patina in the low spots, engraved stars
and rings, bright rims. The baked AO is multiplied in afterwards (astrolog.py).
"""

import math
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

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
    elif motif == "studs":
        d.ellipse((x - r * .5, y - r * .5, x + r * .5, y + r * .5), fill=c)
        d.ellipse((x - r * .2, y - r * .35, x + r * .05, y - r * .1), fill=rgb8(hexf("#F4E2B0")))
    elif motif == "flake":
        flake(d, x, y, r, c, k)
    elif motif == "icicle":
        # icicles hanging from the band's top line: long and short in turn, a light core line
        L = r * (1.9 if k % 2 == 0 else 1.25)
        w = r * 0.34
        top = y - r
        d.polygon([(x - w, top), (x + w, top), (x, top + L)], fill=c)
        d.line((x - w * 0.25, top + 1, x, top + L * 0.8), fill=rgb8(np.minimum(hexf(col) * 1.25, 1.0)),
               width=max(1, int(r * 0.08)))
    elif motif == "rune":
        rune(d, x, y, r, c, k)


def flake(d, x, y, r, c, k=0, width=None):
    """A six-armed snowflake: arms with two pairs of side barbs, a hexagon core (thread embroidery)."""
    w = width or max(1, int(r * 0.16))
    for a_i in range(6):
        a = math.pi / 3 * a_i + (math.pi / 6 if k % 3 == 1 else 0.0)
        ca, sa = math.cos(a), math.sin(a)
        d.line((x, y, x + ca * r, y + sa * r), fill=c, width=w)
        for t, bl in ((0.45, 0.32), (0.72, 0.22)):
            bx, by = x + ca * r * t, y + sa * r * t
            for sgn in (-1, 1):
                b = a + sgn * math.pi / 3
                d.line((bx, by, bx + math.cos(b) * r * bl, by + math.sin(b) * r * bl), fill=c, width=max(1, w - 1))
    e = r * 0.16
    d.polygon([(x + e * math.cos(math.pi / 3 * q), y + e * math.sin(math.pi / 3 * q)) for q in range(6)], fill=c)


RUNES = [[(0, -1, 0, 1), (0, -0.2, 0.6, -0.8)], [(0, -1, 0, 1), (0, 0, -0.6, 0.6), (0, 0, 0.6, 0.6)],
         [(-0.5, -1, 0.5, 1), (0.5, -1, -0.5, 1)], [(0, -1, 0, 1), (0, -1, 0.6, -0.4), (0.6, -0.4, 0, 0.2)],
         [(-0.5, -1, -0.5, 1), (0.5, -1, 0.5, 1), (-0.5, 0, 0.5, 0)], [(0, -1, 0.55, 0), (0.55, 0, 0, 1), (0, 1, -0.55, 0), (-0.55, 0, 0, -1)]]


def rune(d, x, y, r, c, k=0):
    w = max(1, int(r * 0.2))
    for x0, y0, x1, y1 in RUNES[k % len(RUNES)]:
        d.line((x + x0 * r * 0.7, y + y0 * r, x + x1 * r * 0.7, y + y1 * r), fill=c, width=w)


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


def silver(cv, col="#C9CED6", tarnish=0.35, engrave=None, rims=True):
    """Mag Szronu: silver: a cool brushed metal, dark grey tarnish in the low spots (no green patina), bright rims."""
    base(cv, col, weave=0.0, mottle=0.08)
    n = value_noise(cv.h, cv.w, max(4, cv.ppu * 0.06), cv.rng)
    n2 = value_noise(cv.h, cv.w, max(3, cv.ppu * 0.02), cv.rng)
    tar = np.clip((n * 0.7 + n2 * 0.5 - 0.2) * 1.5, 0, 1) * tarnish
    dark = hexf("#3C4250")
    cv.img = cv.img * (1 - tar[..., None] * 0.55) + dark[None, None, :] * tar[..., None] * 0.4
    st = value_noise(cv.h, max(4, cv.w // 8), 2, cv.rng)
    st = np.asarray(Image.fromarray(((st + 1) * 127).astype(np.uint8)).resize((cv.w, cv.h), Image.BILINEAR),
                    dtype=np.float32) / 127 - 1
    cv.mul(1 + 0.06 * st)
    if rims:
        edge_light(cv, 0.30, 0.025, edges=True)
    if engrave:
        engrave(cv)


def _stretched(cv, along, fine=1, long_=14):
    """Noise stretched along U ("u") or V ("v"): fur strands."""
    if along == "u":
        small = cv.rng.random((max(2, cv.h // fine), max(2, cv.w // long_))).astype(np.float32)
    else:
        small = cv.rng.random((max(2, cv.h // long_), max(2, cv.w // fine))).astype(np.float32)
    im = Image.fromarray((small * 255).astype(np.uint8), "L").resize((cv.w, cv.h), Image.BICUBIC)
    return np.asarray(im, dtype=np.float32) / 255.0


def fur(cv, root="#6E7F92", mid="#C4CED6", tip="#EEF2F4", along="u", ermine=0.0, root_side=None):
    """Mag Szronu: snow fur: clumps (value noise), fine strands stretched along the hair direction (U = round the
    roll, V = down a tuft), blue-grey roots between the clumps, pale tips; optional ermine tails (small dark
    teardrops). The strands go into the height map (a fur normal), the colour keeps a soft knee (no burnt white)."""
    clump = value_noise(cv.h, cv.w, max(5, cv.ppu * 0.07), cv.rng)
    clump2 = value_noise(cv.h, cv.w, max(4, cv.ppu * 0.025), cv.rng)
    s1 = _stretched(cv, along, 1, 10)
    s2 = _stretched(cv, along, 2, 22)
    tone = np.clip(0.52 + 0.30 * clump + 0.14 * clump2 + 0.34 * (s1 - 0.5) + 0.22 * (s2 - 0.5), 0, 1)
    if root_side is not None:
        tone = np.clip(tone - root_side(cv), 0, 1)
    r_, m_, t_ = hexf(root), hexf(mid), hexf(tip)
    a = np.clip(tone * 1.6, 0, 1)[..., None]
    b = np.clip(tone * 1.6 - 0.75, 0, 1)[..., None]
    col = r_ * (1 - a) + m_ * a
    col = col * (1 - b) + t_ * b
    cv.img = col.astype(np.float32)
    cv.hgt = (0.55 * (s1 - 0.5) + 0.35 * (clump - 0.0) * 0.5 + 0.25 * (s2 - 0.5)).astype(np.float32)
    if ermine > 0:
        r = cv.rand
        lay = Image.new("RGBA", (cv.w, cv.h), (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        n = int(cv.W * cv.H * ermine)
        for _ in range(n):
            x, y = r.uniform(0, cv.w), r.uniform(0, cv.h)
            e = r.uniform(0.012, 0.02) * cv.ppu
            L = e * r.uniform(2.2, 3.0)
            if along == "u":
                d.polygon([(x - L * 0.2, y - e), (x + L, y), (x - L * 0.2, y + e)], fill=(30, 26, 30, 235))
            else:
                d.polygon([(x - e, y - L * 0.2), (x, y + L), (x + e, y - L * 0.2)], fill=(30, 26, 30, 235))
        al = np.asarray(lay, np.float32) / 255.0
        cv.img = cv.img * (1 - al[..., 3:4]) + al[..., :3] * al[..., 3:4]


def fur_locks(cv, root="#7D8FA3", mid="#D2DBE1", tip="#F4F7F8", along="u", ermine=0.0, density=380.0,
              size=(0.09, 0.17)):
    """Mag Szronu v2: stylised snow fur: a shaded blue-grey under-coat, then many overlapping locks (tapered leaf
    shapes along the hair direction: U round a roll, V down a tuft), each from a darker root to a pale tip with a
    lit spine, dark gaps between them; the locks are raised in the height map (a fur normal)."""
    base(cv, root, weave=0.0, mottle=0.10)
    r = cv.rand
    lay = Image.new("RGBA", (cv.w, cv.h), (0, 0, 0, 0))
    hl = Image.new("L", (cv.w, cv.h), 0)
    d, dh = ImageDraw.Draw(lay), ImageDraw.Draw(hl)
    rc, mc, tc = hexf(root), hexf(mid), hexf(tip)
    n = int(cv.W * cv.H * density)
    for _ in range(n):
        x, y = r.uniform(-0.05, 1.05) * cv.w, r.uniform(-0.05, 1.05) * cv.h
        L = r.uniform(*size) * cv.ppu
        W = L * r.uniform(0.22, 0.34)
        a = r.uniform(-0.35, 0.35) + (0.0 if along == "u" else math.pi / 2)
        if r.random() < 0.5 and along == "u":
            a += math.pi
        ca, sa = math.cos(a), math.sin(a)

        def leaf(scale, off):
            pts = []
            for k in range(9):
                t = k / 8
                w = W * scale * math.sin(math.pi * min(1.0, t * 1.15)) * (1 - 0.3 * t)
                px = (t * L * scale + off * L)
                pts.append((x + ca * px - sa * w, y + sa * px + ca * w))
            for k in range(8, -1, -1):
                t = k / 8
                w = W * scale * math.sin(math.pi * min(1.0, t * 1.15)) * (1 - 0.3 * t)
                px = (t * L * scale + off * L)
                pts.append((x + ca * px + sa * w, y + sa * px - ca * w))
            return pts
        tone = r.uniform(0.0, 1.0)
        c_dark = rc * 0.75 + mc * 0.25
        c_mid = mc * (0.92 + 0.12 * tone)
        c_tip = tc * (0.96 + 0.04 * tone)
        d.polygon(leaf(1.08, -0.02), fill=rgb8(c_dark * 0.8) + (200,))
        d.polygon(leaf(1.0, 0.0), fill=rgb8(c_mid) + (255,))
        d.polygon(leaf(0.62, 0.38), fill=rgb8(c_tip) + (255,))
        d.line((x + ca * L * 0.15, y + sa * L * 0.15, x + ca * L * 0.85, y + sa * L * 0.85),
               fill=rgb8(np.minimum(c_tip * 1.05, 1.0)) + (180,), width=max(1, int(W * 0.18)))
        dh.polygon(leaf(1.0, 0.0), fill=int(120 + 100 * tone))
    a_ = np.asarray(lay, np.float32) / 255.0
    al = a_[..., 3:4]
    cv.img = cv.img * (1 - al) + a_[..., :3] * al
    h = np.asarray(hl.filter(ImageFilter.GaussianBlur(1.2)), np.float32) / 255.0
    cv.hgt = (h * 0.8 - 0.3).astype(np.float32)
    if ermine > 0:
        lay = Image.new("RGBA", (cv.w, cv.h), (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        m = int(cv.W * cv.H * ermine)
        for _ in range(m):
            x, y = r.uniform(0, cv.w), r.uniform(0, cv.h)
            e = r.uniform(0.012, 0.018) * cv.ppu
            L = e * r.uniform(2.4, 3.2)
            if along == "u":
                d.polygon([(x - L * 0.2, y - e), (x + L, y), (x - L * 0.2, y + e)], fill=(32, 28, 34, 240))
            else:
                d.polygon([(x - e, y - L * 0.2), (x, y + L), (x + e, y - L * 0.2)], fill=(32, 28, 34, 240))
        al = np.asarray(lay, np.float32) / 255.0
        cv.img = cv.img * (1 - al[..., 3:4]) + al[..., :3] * al[..., 3:4]


def ice_crystal(cv, facets=6, root="#1D3A63", mid="#4F8DBE", light="#A9D8EE", tip="#EAF7FD", foot=0.0):
    """Mag Szronu: an ice crystal painted to read without transparency or emission (Roblox layered clothing): V
    from the root (deep twilight blue, as if seen through the ice) through ice blue to a white tip; alternate facets
    lighter / darker, a bright line on every cut edge, faint inner cracks (pale diagonal streaks) and a glint."""
    t = np.clip((cv.V - foot) / max(1e-3, 1 - foot), 0, 1)
    stops = [(0.0, hexf(root)), (0.35, hexf(mid)), (0.72, hexf(light)), (1.0, hexf(tip))]
    col = np.zeros((cv.h, cv.w, 3), np.float32)
    for (t0, c0), (t1, c1) in zip(stops[:-1], stops[1:]):
        m = (t >= t0) & (t <= t1)
        k = ((t - t0) / (t1 - t0))[..., None]
        col = np.where(m[..., None], c0 * (1 - k) + c1 * k, col)
    sector = np.floor(cv.U * facets).astype(int)
    fu = cv.U * facets - sector
    shade = np.choose(sector % 3, [1.12, 0.78, 0.95])
    edge = np.exp(-((np.minimum(fu, 1 - fu)) / 0.07) ** 2) * 0.35
    col = col * shade[..., None] * (1 + edge[..., None])
    # inner cracks: thin pale streaks across the facets
    lay = Image.new("L", (cv.w, cv.h), 0)
    d = ImageDraw.Draw(lay)
    r = cv.rand
    for _ in range(4):
        x0, y0 = r.uniform(0, cv.w), r.uniform(cv.h * 0.2, cv.h)
        x1, y1 = x0 + r.uniform(-0.4, 0.4) * cv.w, y0 - r.uniform(0.15, 0.4) * cv.h
        d.line((x0, y0, x1, y1), fill=int(r.uniform(90, 170)), width=max(1, int(0.006 * cv.ppu)))
    cr = np.asarray(lay, np.float32) / 255.0
    col = col * (1 - 0.35 * cr[..., None]) + 0.35 * cr[..., None] * hexf("#F2FBFF")
    glint = np.exp(-(((fu - 0.4) / 0.14) ** 2 + ((t - 0.62) / 0.10) ** 2)) * (sector % facets == 1)
    col = col * (1 - glint[..., None] * 0.7) + glint[..., None] * 0.7
    cv.img = col
    cv.hgt = (0.4 * edge - 0.2 * cr).astype(np.float32)


def vial(cv, liquid="#57B2DC", glass="#9DB4C2", cap="#B0643A", fill=0.66, neck=0.80):
    """Mag Szronu: a glass vial (V up the bottle): pale ice liquid lit in its middle column with small bubbles,
    the empty glass above it, a copper cap (the warm accent) over the neck, a light stripe down the front."""
    V, U = cv.V, cv.U
    liq = hexf(liquid) * (0.75 + 0.5 * np.exp(-((U - 0.5) / 0.18) ** 2))[..., None]
    liq = np.minimum(liq, 1.0)
    gl = hexf(glass) * (0.85 + 0.2 * np.exp(-((U - 0.3) / 0.08) ** 2))[..., None]
    cp = hexf(cap) * (0.8 + 0.35 * np.sin(np.clip((V - neck) / (1 - neck), 0, 1) * math.pi))[..., None]
    col = np.where((V < fill)[..., None], liq, gl)
    col = np.where((V > neck)[..., None], cp, col)
    meniscus = np.exp(-((V - fill) / 0.02) ** 2)
    col = col * (1 + 0.4 * meniscus[..., None])
    stripe = np.exp(-((U - 0.32) / 0.03) ** 2) * (V < neck)
    col = col * (1 - 0.5 * stripe[..., None]) + 0.5 * stripe[..., None]
    lay = Image.new("RGBA", (cv.w, cv.h), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    r = cv.rand
    for _ in range(6):
        x, y = r.uniform(0.3, 0.7) * cv.w, (1 - r.uniform(0.08, fill - 0.05)) * cv.h
        e = r.uniform(0.006, 0.012) * cv.ppu
        d.ellipse((x - e, y - e, x + e, y + e), outline=(230, 248, 255, 200), width=1)
    al = np.asarray(lay, np.float32) / 255.0
    cv.img = (col * (1 - al[..., 3:4]) + al[..., :3] * al[..., 3:4]).astype(np.float32)



# ---------------------------------------------------------------------------------------------------------------
# Najemnik Polnocy painters: wolf fur, bone, wood, iron


def fur_wolf(cv, under="#3A3129", fams=(("#3E3329", "#7E6E5C", "#C9BCA2"), ("#33291F", "#5E4C3C", "#9E8A6C"),
                                         ("#46423C", "#8E887E", "#D0C9BB")), weights=(0.45, 0.30, 0.25),
             along="v", density=420.0, size=(0.10, 0.20), stripes=0.5, band=0.55, flip=False):
    """Wolf fur (grey-brown, never one colour): a mid-dark under-coat with broad darker / lighter stripes across
    the hair direction, then clumps of long thin tapered strands (each clump in one of three colour families, the
    darker families in the dark stripes); every strand dark at the root, its colour in the middle, a darker agouti
    band and a lighter tip; random length, width and turn (no rows of teeth). Clumps raised in the height map.
    density: clumps per square stud x 10 (the v1 leaf density scale), size: clump length range (studs)."""
    base(cv, under, weave=0.0, mottle=0.10)
    st = _stretched(cv, "u" if along == "v" else "v", 2, 46)
    big = value_noise(cv.h, cv.w, max(6, cv.ppu * 0.25), cv.rng)
    cv.mul(1 + stripes * 0.30 * (st - 0.5) + 0.10 * big)
    r = cv.rand
    lay = Image.new("RGBA", (cv.w, cv.h), (0, 0, 0, 0))
    hl = Image.new("L", (cv.w, cv.h), 0)
    d, dh = ImageDraw.Draw(lay), ImageDraw.Draw(hl)
    n = int(cv.W * cv.H * density * 0.65)
    cum = np.cumsum(weights) / np.sum(weights)
    base_a = (math.pi / 2 if along == "v" else 0.0) + (math.pi if (along == "v" and flip) else 0.0)
    clumps = []
    for _ in range(n):
        clumps.append((r.uniform(-0.05, 1.05) * cv.w, r.uniform(-0.08, 1.02) * cv.h, r.random()))
    clumps.sort(key=lambda c: c[1])  # paint from the top down: lower clumps lie over the roots below them

    def strand(x, y, ca, sa, L, w, t0, t1, col, alpha):
        """A lens-shaped strand from t0 to t1 of its length: narrow root, widest at a third, a fine point."""
        tm = t0 + (t1 - t0) * 0.32
        p0 = (x + ca * L * t0, y + sa * L * t0)
        pm = (x + ca * L * tm, y + sa * L * tm)
        p1 = (x + ca * L * t1, y + sa * L * t1)
        w0 = w * 0.35
        d.polygon([(p0[0] - sa * w0, p0[1] + ca * w0), (pm[0] - sa * w, pm[1] + ca * w), p1,
                   (pm[0] + sa * w, pm[1] - ca * w), (p0[0] + sa * w0, p0[1] - ca * w0)], fill=col + (alpha,))
    for x, y, q0 in clumps:
        sx_ = min(cv.w - 1, max(0, int(x)))
        sy_ = min(cv.h - 1, max(0, int(y)))
        s_here = float(st[sy_, sx_]) + 0.25 * float(big[sy_, sx_])
        q = q0 * 0.75 + 0.25 * (1 - s_here)
        fam = fams[int(np.searchsorted(cum, min(0.999, q)))]
        rc, mc, tc = hexf(fam[0]), hexf(fam[1]), hexf(fam[2])
        L = r.uniform(*size) * cv.ppu
        CW = L * r.uniform(0.20, 0.30)
        a0 = base_a + r.uniform(-0.35, 0.35)
        if along == "u" and r.random() < 0.5:
            a0 += math.pi
        tone = r.uniform(0.88, 1.10)
        ca0, sa0 = math.cos(a0), math.sin(a0)
        # the clump's shadow (a soft lens under the strands) and its height
        shadow = []
        for k in range(9):
            t = k / 8
            ww = CW * 0.7 * math.sin(math.pi * min(1.0, 0.15 + t)) * (1 - 0.5 * t)
            shadow.append((x + ca0 * L * (t * 1.05 - 0.15) - sa0 * ww, y + sa0 * L * (t * 1.05 - 0.15) + ca0 * ww))
        for k in range(8, -1, -1):
            t = k / 8
            ww = CW * 0.7 * math.sin(math.pi * min(1.0, 0.15 + t)) * (1 - 0.5 * t)
            shadow.append((x + ca0 * L * (t * 1.05 - 0.15) + sa0 * ww, y + sa0 * L * (t * 1.05 - 0.15) - ca0 * ww))
        d.polygon(shadow, fill=rgb8(rc * 0.7) + (110,))
        dh.polygon(shadow, fill=int(100 + 130 * r.random()))
        ns = r.randint(9, 15)
        for k in range(ns):
            off = (k / max(1, ns - 1) - 0.5) * CW * (1 - 0.35 * abs(k / max(1, ns - 1) - 0.5) * 2)
            a = a0 + r.uniform(-0.10, 0.10) + off / max(1.0, L) * 0.9 + 0.12 * math.sin(k * 1.7)
            ca, sa = math.cos(a), math.sin(a)
            back = r.uniform(0.0, 0.30) + 0.25 * abs(k / max(1, ns - 1) - 0.5) * 2  # roots staggered (no flat top)
            xs, ys = x - sa0 * off - ca0 * L * back * 0.5, y + ca0 * off - sa0 * L * back * 0.5
            Ls = L * r.uniform(0.6, 1.0)
            w = max(1.0, CW / ns * r.uniform(1.0, 1.8))
            strand(xs, ys, ca, sa, Ls, w, 0.0, 1.0, rgb8(rc * 0.9), 200)
            strand(xs, ys, ca, sa, Ls, w * 0.85, 0.10, 0.94, rgb8(np.minimum(mc * tone * r.uniform(0.92, 1.08), 1)),
                   255)
            strand(xs, ys, ca, sa, Ls, w * 0.55, band, band + 0.12, rgb8(rc * 1.05), 140)
            strand(xs, ys, ca, sa, Ls, w * 0.5, band + 0.12, 1.0, rgb8(np.minimum(tc * tone, 1)), 230)
    a_ = np.asarray(lay, np.float32) / 255.0
    al = a_[..., 3:4]
    cv.img = cv.img * (1 - al) + a_[..., :3] * al
    h = np.asarray(hl.filter(ImageFilter.GaussianBlur(1.5)), np.float32) / 255.0
    cv.hgt = (h * 0.7 - 0.25).astype(np.float32)


def fur_clumps(cv, root="#3E3328", mids=(("#6C5844", 0.60), ("#7A6450", 0.25), ("#5C4A3A", 0.15)),
               tip="#9C958A", along="v", size=(0.30, 0.52), coverage=1.6, tip_share=0.55, tip_len=0.30,
               turn=0.45, flip=False, seed_flow=0, relief=1.0, fan=0.0, contrast=1.0):
    """v3 wolf fur as big painted clumps (the critic's R04 note: 8-12 big locks per shoulder, not a noise of thin
    strands). Each clump is a bundle of 3-5 tapered sub-locks of different length fanning a little (a ragged,
    forked end, not a feather), in one warm mid (#6C5844 dominant, two neighbours); dark roots (#3E3328 under-coat
    shows only in the gaps), light tips (#9C958A) on about half the clumps over the last ~30% (well under 20% of the
    surface); random size, turn and bend; a soft shadow on the clump below; painted bottom-up so the upper clumps'
    tips lie over the lower clumps' roots. Raised in the height map (a lump per clump: the normal map's relief).
    v6: fan (radians) turns the clumps away from the middle of the piece (U 0.5: the spine) towards its sides, more
    near the top (V 1: the nape); contrast < 1 scales every per-stroke deviation (root under-coat, tone, shading,
    grooves, shadows) towards the mid colour (the critic: a stamp-like pattern of sharp single strokes)."""
    if contrast < 1.0:
        m0 = hexf(mids[0][0])
        root = "#%02X%02X%02X" % tuple(int(round(c * 255)) for c in np.clip(m0 + (hexf(root) - m0) * contrast, 0, 1))
    base(cv, root, weave=0.0, mottle=0.08 * contrast)
    r = cv.rand
    big = value_noise(cv.h, cv.w, max(6, cv.ppu * 0.6), cv.rng)  # a slow flow field: neighbours turn alike
    lay = Image.new("RGBA", (cv.w, cv.h), (0, 0, 0, 0))
    hl = Image.new("L", (cv.w, cv.h), 0)
    d, dh = ImageDraw.Draw(lay), ImageDraw.Draw(hl)
    lm = (size[0] + size[1]) / 2
    n = max(3, int(coverage * cv.W * cv.H / (0.55 * 0.48 * lm * lm)))
    weights = np.array([m[1] for m in mids], np.float32)
    cum = np.cumsum(weights) / weights.sum()
    base_a = (math.pi / 2 if along == "v" else 0.0) + (math.pi if (along == "v" and flip) else 0.0)
    rc, tc = hexf(root), hexf(tip)
    clumps = [(r.uniform(-0.08, 1.08) * cv.w, r.uniform(-0.18, 1.04) * cv.h) for _ in range(n)]
    clumps.sort(key=lambda c: -c[1])  # bottom first: the upper clumps are painted over the lower ones' roots
    S = 7
    ts = [k / (S - 1) for k in range(S)]
    for x, y in clumps:
        sx_ = min(cv.w - 1, max(0, int(x)))
        sy_ = min(cv.h - 1, max(0, int(y)))
        flow = float(big[sy_, sx_]) * 0.5  # value_noise is -1..1
        L = r.uniform(*size) * cv.ppu
        CW = L * r.uniform(0.40, 0.56)
        a0 = base_a + flow * 2.0 * turn + r.uniform(-turn, turn) * 0.6
        if fan:  # v6: from the nape down and out to the sides (no single direction: no herringbone)
            u_, v_ = x / cv.w, 1.0 - y / cv.h
            a0 += fan * math.sin(2 * math.pi * (0.5 - u_)) * (0.45 + 0.55 * min(1.0, max(0.0, v_)))
        if along == "u" and r.random() < 0.5:
            a0 += math.pi
        bend = r.uniform(-0.18, 0.18)
        mc = hexf(mids[int(np.searchsorted(cum, r.random() * 0.999))][0]) * (1 + (r.uniform(0.94, 1.10) - 1) * contrast)
        has_tip = r.random() < tip_share
        ns = r.randint(3, 5)
        subs = []
        for k in range(ns):
            f = (k / (ns - 1) - 0.5) * 2 if ns > 1 else 0.0
            subs.append((f, L * r.uniform(0.62, 1.0) * (1 - 0.18 * abs(f)), CW / ns * r.uniform(1.25, 1.6),
                         a0 + f * r.uniform(0.06, 0.16), 1 + (r.uniform(0.9, 1.06) - 1) * contrast,
                         r.uniform(0.0, 0.12)))
        subs.sort(key=lambda q: q[4])  # the darker sub-locks first (under), the lighter on top

        def P_(f, Ls, Ws, a, t, side, back):
            ca, sa = math.cos(a), math.sin(a)
            ox, oy = x - math.sin(a0) * (f * CW * 0.42), y + math.cos(a0) * (f * CW * 0.42)
            ox -= math.cos(a0) * L * back
            oy -= math.sin(a0) * L * back
            w = Ws * 0.5 * math.sin(math.pi * min(1.0, 0.18 + t * 0.86)) ** 0.6 * (1.0 - 0.75 * t ** 1.4)
            lat = bend * Ls * t * t + side * w
            return (ox + ca * Ls * t - sa * lat, oy + sa * Ls * t + ca * lat)
        # the bundle's shadow on what lies below (down the hair and a little to one side)
        sh = (math.cos(a0) * L * 0.07 - math.sin(a0) * CW * 0.10, math.sin(a0) * L * 0.07 + math.cos(a0) * CW * 0.10)
        for f, Ls, Ws, a, tone, back in subs:
            outline = [P_(f, Ls, Ws, a, t, -1, back) for t in ts] + [P_(f, Ls, Ws, a, t, 1, back) for t in ts[::-1]]
            d.polygon([(px + sh[0], py + sh[1]) for px, py in outline], fill=rgb8(rc * 0.7) + (int(70 * contrast),))
        for f, Ls, Ws, a, tone, back in subs:
            tl = tip_len * r.uniform(0.7, 1.2)
            for k in range(S - 1):
                t0, t1 = ts[k], ts[k + 1]
                tm = (t0 + t1) / 2
                if tm < 0.14:
                    c = rc + (mc - rc) * (0.35 + 0.65 * tm / 0.14)
                elif has_tip and tm > 1 - tl:
                    c = mc + (tc - mc) * min(1.0, (tm - (1 - tl)) / (tl * 0.7))
                else:
                    c = mc * (1.0 + 0.08 * (tm - 0.14))
                c = c * tone
                for s0, s1, shade in ((-1.0, 0.0, 1 - (0.10 if relief >= 1.0 else 0.05) * contrast),
                                      (0.0, 1.0, 1 + (0.04 if relief >= 1.0 else 0.02) * contrast)):
                    poly = [P_(f, Ls, Ws, a, t0, s0, back), P_(f, Ls, Ws, a, t1, s0, back),
                            P_(f, Ls, Ws, a, t1, s1, back), P_(f, Ls, Ws, a, t0, s1, back)]
                    d.polygon(poly, fill=rgb8(np.minimum(c * shade, 1)) + (255,))
                hv = int(80 + 160 * math.sin(math.pi * min(1.0, tm * 1.05)) * (0.8 + 0.2 * tone))
                dh.polygon([P_(f, Ls, Ws, a, t0, -1, back), P_(f, Ls, Ws, a, t1, -1, back),
                            P_(f, Ls, Ws, a, t1, 1, back), P_(f, Ls, Ws, a, t0, 1, back)], fill=hv)
            # one fine groove down the sub-lock
            line = [P_(f, Ls, Ws, a, t, -0.25, back) for t in np.linspace(0.15, 0.8, 5)]
            d.line(line, fill=rgb8(mc * 0.7) + (int(110 * contrast),), width=max(1, int(Ws * 0.08)))
    if relief < 1.0:  # v4: a slightly softened paint layer (no paper-sharp facets between the sub-locks)
        lay = lay.filter(ImageFilter.GaussianBlur(0.9))
    a_ = np.asarray(lay, np.float32) / 255.0
    al = a_[..., 3:4]
    cv.img = cv.img * (1 - al) + a_[..., :3] * al
    if relief < 1.0:  # v4: a softer, smoother relief (v3's sharp clump edges lit like crumpled paper)
        h = np.asarray(hl.filter(ImageFilter.GaussianBlur(4.0)), np.float32) / 255.0
        cv.hgt = ((h * 0.8 - 0.3) * relief).astype(np.float32)
        return
    h = np.asarray(hl.filter(ImageFilter.GaussianBlur(2.0)), np.float32) / 255.0
    cv.hgt = (h * 0.8 - 0.3).astype(np.float32)


def fur_lock(cv, root="#3E3328", mid="#6C5844", tip="#9C958A", tip_from=0.62):
    """v3: a single hanging lock / tuft (sv 0 = its root, sv H = its tip): dark root, warm mid, a light tip, a few
    strand grooves along it."""
    t = np.clip(cv.sv / max(1e-3, cv.H), 0, 1)
    rc, mc, tc = hexf(root), hexf(mid), hexf(tip)
    k1 = np.clip(t / 0.3, 0, 1)[..., None]
    k2 = np.clip((t - tip_from) / (1 - tip_from), 0, 1)[..., None]
    img = rc[None, None, :] * (1 - k1) + mc[None, None, :] * k1
    cv.img = img * (1 - k2) + tc[None, None, :] * k2
    g = 0.5 + 0.5 * np.sin(cv.U * math.pi * 2 * 5 + 0.8 * np.sin(cv.sv * 9.0))
    cv.mul(1 - 0.22 * (g > 0.82) + 0.06 * (g < 0.3))
    cv.hgt = (0.4 * np.sin(math.pi * t) * (1 - 0.5 * (g > 0.82))).astype(np.float32)


def bone(cv, col="#D3C5A4", grime="#6E5E44", grime_k=0.45, cracks=0.45):
    """Old bone: ivory with a yellowed mottle, darker grime in long streaks (pores and cracks), thin dark cracks,
    lighter worn ridges; never white (the soft knee keeps it under ~0.86)."""
    base(cv, col, weave=0.0, mottle=0.10)
    n = value_noise(cv.h, cv.w, max(3, cv.ppu * 0.03), cv.rng)
    st = _stretched(cv, "u", 2, 18)
    g = hexf(grime)
    k = np.clip((n * 0.6 + (st - 0.5) * 0.8 - 0.15), 0, 1)[..., None] * grime_k
    cv.img = cv.img * (1 - k) + g[None, None, :] * k
    lay = Image.new("L", (cv.w, cv.h), 0)
    dd = ImageDraw.Draw(lay)
    r = cv.rand
    for _ in range(max(3, int(cv.W * cv.H * 40 * (cracks / 0.45) ** 0.5))):
        x0, y0 = r.uniform(0, cv.w), r.uniform(0, cv.h)
        pts = [(x0, y0)]
        for _ in range(4):
            x0 += r.uniform(-0.04, 0.04) * cv.ppu
            y0 += r.uniform(0.01, 0.05) * cv.ppu
            pts.append((x0, y0))
        dd.line(pts, fill=int(r.uniform(120, 220)), width=1)
    cr = np.asarray(lay, np.float32) / 255.0
    cv.img = cv.img * (1 - cracks * cr[..., None])
    cv.hgt = (-0.3 * cr + 0.1 * n).astype(np.float32)
    edge_light(cv, 0.12, 0.03, edges=True)


def wood(cv, col="#6B4A2E", along="v"):
    """Ash / oak haft: long grain streaks along the haft, a few knots, oiled darker towards the grip."""
    base(cv, col, weave=0.0, mottle=0.06)
    st = _stretched(cv, "v" if along == "v" else "u", 1, 30)
    st2 = _stretched(cv, "v" if along == "v" else "u", 3, 60)
    cv.mul(1 + 0.22 * (st - 0.5) + 0.12 * (st2 - 0.5))
    r = cv.rand

    def draw(d):
        for _ in range(max(1, int(cv.H * 3))):
            x, y = r.uniform(0, cv.w), r.uniform(0, cv.h)
            e = r.uniform(0.01, 0.02) * cv.ppu
            d.ellipse((x - e, y - e * 2.2, x + e, y + e * 2.2), outline=(52, 34, 20, 200), width=1)
    cv.overlay(draw)
    edge_light(cv, 0.15, 0.02, edges=True)


def iron(cv, col="#767A80", tarnish=0.45, rust=0.25, engrave=None):
    """Forged iron: a dark grey, hammer mottle, black tarnish in the low spots, a few rust-brown specks, lighter
    worn rims (never white: the base sits ~0.47)."""
    silver(cv, col, tarnish, engrave=None, rims=True)
    n = value_noise(cv.h, cv.w, max(2, cv.ppu * 0.02), cv.rng)
    hm = value_noise(cv.h, cv.w, max(3, cv.ppu * 0.035), cv.rng)
    cv.mul(1 + 0.08 * hm)
    rs = np.clip((n - 0.45) * 3.0, 0, 1) * rust
    rc = hexf("#6E3F24")
    cv.img = cv.img * (1 - rs[..., None]) + rc[None, None, :] * rs[..., None]
    if engrave:
        engrave(cv)


def iron4(cv, col="#767A80", tarnish=0.45, rust=0.25, engrave=None, edge=0.28):
    """v4 forged iron without the light blotches (v3's coarse tarnish noise left big untarnished islands that read
    as pale hand prints on small plates): an even dark grey, a fine hammer mottle (small cells in studs, low
    amplitude), a fine dark tarnish grain, rust specks only near the rims, lighter worn rims."""
    base(cv, col, weave=0.0, mottle=0.0)
    cell = max(2.0, cv.ppu * 0.012)
    hm = value_noise(cv.h, cv.w, cell, cv.rng)
    gr = value_noise(cv.h, cv.w, max(1.5, cv.ppu * 0.006), cv.rng)
    cv.mul(1 + 0.06 * hm + 0.04 * gr)
    cv.mul(1 - 0.10 * tarnish * np.clip(gr * 2.0, 0, 1))
    rim = np.clip(1 - np.minimum(np.minimum(cv.sv, cv.H - cv.sv), np.minimum(cv.su + cv.W / 2, cv.W / 2 - cv.su))
                  / 0.03, 0, 1)
    rs = np.clip((value_noise(cv.h, cv.w, max(1.5, cv.ppu * 0.008), cv.rng) - 0.55) * 4.0, 0, 1) * rust * rim
    rc = hexf("#6E3F24")
    cv.img = cv.img * (1 - rs[..., None]) + rc[None, None, :] * rs[..., None]
    edge_light(cv, edge, 0.022, edges=True)
    if engrave:
        engrave(cv)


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
    elif kind == "amber":  # Mag Szronu v4: a saturated amber cabochon (#FFB35C), deep rim, warm core, one glint
        c_rim, c_mid, c_core = hexf("#C8641A"), hexf("#FFB35C"), hexf("#FFD9A0")
        r = np.clip(np.abs(cv.U - 0.5) * 2, 0, 1)
        t = np.clip(1 - r, 0, 1)
        img = c_rim[None, None, :] * (1 - np.clip(t * 2.5, 0, 1)[..., None]) \
            + c_mid[None, None, :] * np.clip(t * 2.5, 0, 1)[..., None]
        core = np.clip((t - 0.6) / 0.4, 0, 1) ** 1.5
        cv.img = img * (1 - core[..., None]) + c_core[None, None, :] * core[..., None]
        cv.mul(1 + 0.08 * value_noise(cv.h, cv.w, max(3, cv.ppu * 0.05), cv.rng))
    elif kind == "crystal4":
        crystal_painted(cv, st.get("foot", 0.22))
    elif kind == "silver":
        silver(cv, st.get("col", "#C9CED6"), st.get("tarnish", 0.35), st.get("engrave"))
    elif kind == "fur":
        fur(cv, st.get("root", "#6E7F92"), st.get("mid", "#C4CED6"), st.get("tip", "#EEF2F4"), st.get("along", "u"),
            st.get("ermine", 0.0))
    elif kind == "fur_locks":
        fur_locks(cv, st.get("root", "#7D8FA3"), st.get("mid", "#D2DBE1"), st.get("tip", "#F4F7F8"),
                  st.get("along", "u"), st.get("ermine", 0.0), st.get("lock_density", 380.0),
                  st.get("lock_size", (0.09, 0.17)))
    elif kind == "ice":
        ice_crystal(cv, st.get("facets", 6), st.get("root", "#1D3A63"), st.get("mid", "#4F8DBE"),
                    st.get("light", "#A9D8EE"), st.get("tip", "#EAF7FD"), st.get("foot", 0.0))
    elif kind == "fur_wolf":
        fur_wolf(cv, st.get("under", "#3A3129"), st.get("fams", fur_wolf.__defaults__[1]),
                 st.get("weights", (0.45, 0.30, 0.25)), st.get("along", "v"), st.get("lock_density", 420.0),
                 st.get("lock_size", (0.10, 0.20)), st.get("stripes", 0.5), st.get("band", 0.55),
                 st.get("flip", False))
    elif kind == "fur_clumps":
        fur_clumps(cv, st.get("root", "#3E3328"), st.get("mids", fur_clumps.__defaults__[1]),
                   st.get("tip", "#9C958A"), st.get("along", "v"), st.get("size", (0.30, 0.52)),
                   st.get("coverage", 1.6), st.get("tip_share", 0.55), st.get("tip_len", 0.30),
                   st.get("turn", 0.45), st.get("flip", False), relief=st.get("relief_fur", 1.0),
                   fan=st.get("fan", 0.0), contrast=st.get("contrast", 1.0))
    elif kind == "fur_lock":
        fur_lock(cv, st.get("root", "#3E3328"), st.get("mid", "#6C5844"), st.get("tip", "#9C958A"),
                 st.get("tip_from", 0.62))
    elif kind == "bone":
        bone(cv, st.get("col", "#D3C5A4"), st.get("grime", "#6E5E44"), st.get("grime_k", 0.45),
             st.get("cracks", 0.45))
    elif kind == "wood":
        wood(cv, st.get("col", "#6B4A2E"), st.get("along", "v"))
    elif kind == "iron":
        iron(cv, st.get("col", "#767A80"), st.get("tarnish", 0.45), st.get("rust", 0.25), st.get("engrave"))
    elif kind == "iron4":
        iron4(cv, st.get("col", "#767A80"), st.get("tarnish", 0.45), st.get("rust", 0.25), st.get("engrave"),
              st.get("edge", 0.28))
    elif kind == "flat":
        base(cv, st["col"], weave=0.0, mottle=st.get("mottle", 0.05))
    elif kind == "vial":
        vial(cv, st.get("liquid", "#57B2DC"), st.get("glass", "#9DB4C2"), st.get("cap", "#B0643A"))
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
