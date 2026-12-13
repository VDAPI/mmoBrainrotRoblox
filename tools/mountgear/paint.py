"""Procedural material tiles for mount gear atlases: albedo (sRGB uint8), height (0..1), metal (0/1), rough (0..1)."""
import math, numpy as np
from PIL import Image, ImageDraw, ImageFilter

def hexc(h):
    h = h.lstrip('#'); return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], float) / 255.0

rng = np.random.default_rng(7)

def noise(n, scale, seed=0, octaves=4):
    """Tileable-ish value noise via upsampled random grids (n x n), 0..1."""
    r = np.random.default_rng(seed)
    out = np.zeros((n, n)); amp = 1.0; tot = 0
    for o in range(octaves):
        g = max(2, int(scale * (2 ** o)))
        a = r.random((g, g))
        im = Image.fromarray((a * 255).astype(np.uint8)).resize((n, n), Image.BICUBIC)
        out += amp * np.asarray(im, float) / 255.0; tot += amp; amp *= 0.5
    return out / tot

class Tile:
    def __init__(self, n):
        self.n = n
        self.col = np.zeros((n, n, 3)); self.h = np.full((n, n), 0.5); self.metal = np.zeros((n, n)); self.rough = np.full((n, n), 0.8)

def metal(n, color, rough=0.38, seed=1, worn=0.25, brushed=True, hammered=False):
    t = Tile(n); c = hexc(color)
    nz = noise(n, 6, seed)
    streak = np.zeros((n, n))
    if brushed:
        s = np.random.default_rng(seed).random((n, 1)); streak = np.repeat(s, n, 1)
        streak = np.asarray(Image.fromarray((streak * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.6)), float) / 255
    shade = 0.82 + 0.22 * nz + 0.06 * (streak - 0.5)
    if hammered:
        hm = noise(n, 18, seed + 5, 2); shade += 0.10 * (hm - 0.5)
    t.col = np.clip(c[None, None] * shade[..., None], 0, 1)
    # scratches
    r = np.random.default_rng(seed + 9); im = Image.new('L', (n, n), 0); dr = ImageDraw.Draw(im)
    for _ in range(int(40 * worn)):
        x, y = r.random(2) * n; a = r.random() * math.pi; L = r.random() * n * 0.25
        dr.line([(x, y), (x + math.cos(a) * L, y + math.sin(a) * L)], fill=int(120 + 100 * r.random()), width=1)
    sc = np.asarray(im, float) / 255
    t.col = np.clip(t.col + sc[..., None] * 0.18, 0, 1)
    t.h = 0.5 + 0.08 * (nz - 0.5) - 0.15 * sc + (0.12 * (noise(n, 18, seed + 5, 2) - 0.5) if hammered else 0)
    t.metal[:] = 1.0; t.rough = np.clip(rough + 0.15 * (nz - 0.5) - 0.1 * sc, 0.12, 1)
    return t

def cloth(n, color, color2=None, weave=True, seed=2, pattern=None, border=None, border2=None, motif=None, motif_color=None, rows=3, hem_frac=0.11, nap=0.9):
    """Cloth panel; v (row index) top -> bottom = image y. border: band near the bottom (hem) and along the top edge."""
    t = Tile(n); c = hexc(color)
    nz = noise(n, 5, seed)
    yy, xx = np.mgrid[0:n, 0:n] / n
    base = c[None, None] * (0.86 + 0.18 * nz[..., None])
    if pattern == 'stripes' and color2:
        m = (np.floor(xx * 8) % 2 == 0)
        base = np.where(m[..., None], base, hexc(color2)[None, None] * (0.86 + 0.18 * nz[..., None]))
    if pattern == 'quarter' and color2:
        m = ((xx < 0.5) ^ (yy < 0.5))
        base = np.where(m[..., None], base, hexc(color2)[None, None] * (0.86 + 0.18 * nz[..., None]))
    if pattern == 'diamonds' and color2:
        d = (np.abs(((xx * 6) % 1) - 0.5) + np.abs(((yy * 4) % 1) - 0.5)) < 0.32
        base = np.where(d[..., None], hexc(color2)[None, None] * (0.86 + 0.18 * nz[..., None]), base)
    if pattern == 'rug' and color2:
        band = (np.floor(yy * 10) % 3 == 0)
        d = (np.abs(((xx * 10) % 1) - 0.5) + np.abs(((yy * 10) % 1) - 0.5)) < 0.28
        base = np.where((band & d)[..., None], hexc(color2)[None, None], base)
        z2 = (np.abs(((xx * 5 + 0.5) % 1) - 0.5) * 2 > (yy * 10 % 1)) & (np.floor(yy * 10) % 3 == 1)
        base = np.where(z2[..., None], hexc(border2 or color2)[None, None] * 0.9, base)
    t.col = base
    if motif is not None:
        mc = hexc(motif_color or color2 or '#D4AF37')
        m = motif_mask(motif, n, rows)
        t.col = np.where(m[..., None] > 0.5, mc[None, None] * (0.9 + 0.1 * nz[..., None]), t.col)
        t.h += 0.06 * m
    if border:
        bc = hexc(border)
        hem = (yy > 1 - hem_frac)
        line = (yy > 1 - hem_frac - 0.025) & (yy < 1 - hem_frac - 0.01)
        top = yy < 0.05
        b2 = hexc(border2 or border)
        t.col = np.where(hem[..., None], bc[None, None] * (0.9 + 0.12 * nz[..., None]), t.col)
        # hem pattern: small triangles
        tri = hem & (((xx * 16) % 1) < 0.5 * (1 - (yy - (1 - hem_frac)) / hem_frac) + 0.25) & (yy > 1 - hem_frac * 0.7)
        t.col = np.where(tri[..., None], b2[None, None], t.col)
        t.col = np.where((line | top)[..., None], b2[None, None], t.col)
        t.h += 0.05 * hem
    if weave:
        w = (np.sin(xx * n * math.pi / 2) * np.sin(yy * n * math.pi / 2))
        t.col *= (0.94 + 0.06 * w)[..., None]
        t.h += 0.03 * w
    t.rough[:] = nap; t.metal[:] = 0
    return t

def leather(n, color, seed=3, stitches=True):
    t = Tile(n); c = hexc(color); nz = noise(n, 10, seed); gr = noise(n, 40, seed + 1, 2)
    t.col = c[None, None] * (0.8 + 0.25 * nz[..., None] - 0.08 * gr[..., None])
    t.h = 0.5 + 0.1 * (nz - 0.5) - 0.06 * gr
    if stitches:
        yy, xx = np.mgrid[0:n, 0:n] / n
        s = ((np.abs(yy - 0.06) < 0.008) | (np.abs(yy - 0.94) < 0.008)) & (((xx * 24) % 1) < 0.55)
        t.col = np.where(s[..., None], np.clip(c * 1.7, 0, 1)[None, None], t.col)
    t.rough[:] = 0.65; return t

def plain(n, color, rough=0.7, metalv=0.0, seed=4, var=0.12, scale=6):
    t = Tile(n); c = hexc(color); nz = noise(n, scale, seed)
    t.col = np.clip(c[None, None] * (1 - var + 2 * var * nz[..., None]), 0, 1); t.h = 0.5 + 0.1 * (nz - 0.5)
    t.rough[:] = rough; t.metal[:] = metalv; return t

def bone(n, color='#E8DCC0', seed=5):
    t = plain(n, color, 0.55, 0, seed, 0.1, 8)
    cr = noise(n, 30, seed + 3, 3); crack = (np.abs(cr - 0.5) < 0.012)
    t.col = np.where(crack[..., None], t.col * 0.6, t.col); t.h -= 0.1 * crack; return t

def wood(n, color='#6A4428', seed=6):
    t = Tile(n); c = hexc(color); yy, xx = np.mgrid[0:n, 0:n] / n
    nz = noise(n, 4, seed); g = np.sin((xx * 30 + nz * 6) * math.pi)
    t.col = c[None, None] * (0.85 + 0.12 * g[..., None]); t.h = 0.5 + 0.05 * g; t.rough[:] = 0.75; return t

def feather(n, color, tip=None, seed=7):
    t = Tile(n); yy, xx = np.mgrid[0:n, 0:n] / n
    c1 = hexc(color); c2 = hexc(tip or color)
    k = np.clip(yy, 0, 1)[..., None]
    t.col = c1[None, None] * (1 - k) + c2[None, None] * k
    barb = np.sin((xx * 40 + yy * 18) * math.pi) * 0.5 + 0.5
    t.col *= (0.88 + 0.12 * barb)[..., None]
    shaft = np.abs(xx - 0.5) < 0.012
    t.col = np.where(shaft[..., None], np.clip(c1 * 1.25, 0, 1)[None, None], t.col)
    t.rough[:] = 0.8; t.h = 0.5 + 0.03 * barb; return t

def crystal(n, color, seed=8):
    t = Tile(n); yy, xx = np.mgrid[0:n, 0:n] / n; c = hexc(color)
    nz = noise(n, 3, seed); facet = noise(n, 8, seed + 1, 1)
    t.col = np.clip(c[None, None] * (0.75 + 0.5 * facet[..., None]) + 0.15 * (yy[..., None] < 0.3), 0, 1)
    t.rough[:] = 0.12; t.metal[:] = 0.3; t.h = 0.5 + 0.1 * facet; return t

def glow(n, color, core='#FFFFFF'):
    t = Tile(n); yy, xx = np.mgrid[0:n, 0:n] / n; c = hexc(color); k = hexc(core)
    m = np.clip(1 - np.abs(yy - 0.5) * 2, 0, 1)[..., None]
    t.col = np.clip(c[None, None] * (0.8 + 0.2 * m) + k[None, None] * 0.35 * m ** 3, 0, 1); t.rough[:] = 0.3; return t

def fur(n, color, seed=9):
    t = Tile(n); c = hexc(color); yy, xx = np.mgrid[0:n, 0:n] / n
    s = noise(n, 50, seed, 2); st = np.sin((xx * 60 + noise(n, 4, seed + 1) * 8) * math.pi) * 0.5 + 0.5
    t.col = c[None, None] * (0.75 + 0.2 * st[..., None] + 0.15 * s[..., None]); t.h = 0.5 + 0.08 * st; t.rough[:] = 0.95; return t

# ------------------------------------------------------------------------------------------------ emblems
def _poly(dr, pts, n, fill, box):
    x0, y0, w = box
    dr.polygon([(x0 + px * w, y0 + py * w) for px, py in pts], fill=fill)

EMBLEMS = {}
def emblem(name):
    def deco(f): EMBLEMS[name] = f; return f
    return deco

@emblem('sun')
def _sun(dr, box):
    x0, y0, w = box; cx, cy = x0 + w / 2, y0 + w / 2
    for i in range(16):
        a = i / 16 * 2 * math.pi; a2 = a + math.pi / 16
        r1 = w * (0.46 if i % 2 == 0 else 0.36)
        dr.polygon([(cx + math.cos(a - 0.12) * w * 0.2, cy + math.sin(a - 0.12) * w * 0.2), (cx + math.cos(a) * r1, cy + math.sin(a) * r1), (cx + math.cos(a + 0.12) * w * 0.2, cy + math.sin(a + 0.12) * w * 0.2)], fill=255)
    dr.ellipse([cx - w * 0.22, cy - w * 0.22, cx + w * 0.22, cy + w * 0.22], fill=255)

@emblem('moon')
def _moon(dr, box):
    x0, y0, w = box; cx, cy = x0 + w / 2, y0 + w / 2
    dr.ellipse([cx - w * 0.38, cy - w * 0.38, cx + w * 0.38, cy + w * 0.38], fill=255)
    dr.ellipse([cx - w * 0.22, cy - w * 0.44, cx + w * 0.46, cy + w * 0.3], fill=0)
    for (sx, sy, r) in [(0.72, 0.62, 0.06), (0.62, 0.8, 0.04), (0.82, 0.42, 0.035)]:
        _star(dr, (x0 + sx * w - r * w, y0 + sy * w - r * w, 2 * r * w))

@emblem('star')
def _star(dr, box):
    x0, y0, w = box; cx, cy = x0 + w / 2, y0 + w / 2; pts = []
    for i in range(10):
        a = -math.pi / 2 + i * math.pi / 5; r = w * (0.48 if i % 2 == 0 else 0.2)
        pts.append((cx + math.cos(a) * r, cy + math.sin(a) * r))
    dr.polygon(pts, fill=255)

@emblem('crown')
def _crown(dr, box):
    _poly(dr, [(0.12, 0.72), (0.12, 0.3), (0.3, 0.5), (0.5, 0.18), (0.7, 0.5), (0.88, 0.3), (0.88, 0.72)], 0, 255, box)
    _poly(dr, [(0.1, 0.76), (0.9, 0.76), (0.9, 0.86), (0.1, 0.86)], 0, 255, box)
    x0, y0, w = box
    for px in (0.12, 0.5, 0.88):
        dr.ellipse([x0 + (px - 0.05) * w, y0 + 0.1 * w + (0.12 if px == 0.5 else 0.16) * w - 0.05 * w, x0 + (px + 0.05) * w, y0 + 0.1 * w + (0.12 if px == 0.5 else 0.16) * w + 0.05 * w], fill=255)

@emblem('fleur')
def _fleur(dr, box):
    _poly(dr, [(0.5, 0.08), (0.62, 0.3), (0.58, 0.55), (0.5, 0.62), (0.42, 0.55), (0.38, 0.3)], 0, 255, box)
    _poly(dr, [(0.44, 0.58), (0.2, 0.3), (0.08, 0.38), (0.16, 0.56), (0.36, 0.66)], 0, 255, box)
    _poly(dr, [(0.56, 0.58), (0.8, 0.3), (0.92, 0.38), (0.84, 0.56), (0.64, 0.66)], 0, 255, box)
    _poly(dr, [(0.25, 0.64), (0.75, 0.64), (0.75, 0.72), (0.25, 0.72)], 0, 255, box)
    _poly(dr, [(0.44, 0.72), (0.56, 0.72), (0.6, 0.92), (0.5, 0.86), (0.4, 0.92)], 0, 255, box)

@emblem('lion')
def _lion(dr, box):
    # a rampant beast silhouette, stylised
    _poly(dr, [(0.36, 0.14), (0.52, 0.08), (0.62, 0.16), (0.58, 0.26), (0.66, 0.3), (0.62, 0.36), (0.54, 0.34), (0.6, 0.5), (0.72, 0.46), (0.82, 0.36), (0.8, 0.48), (0.68, 0.6), (0.7, 0.78), (0.78, 0.9), (0.62, 0.9), (0.56, 0.74), (0.44, 0.78), (0.4, 0.9), (0.26, 0.9), (0.34, 0.74), (0.3, 0.56), (0.2, 0.62), (0.12, 0.5), (0.24, 0.48), (0.34, 0.4), (0.3, 0.26)], 0, 255, box)
    _poly(dr, [(0.7, 0.78), (0.84, 0.7), (0.92, 0.5), (0.9, 0.72), (0.76, 0.84)], 0, 255, box)

@emblem('dragon')
def _dragon(dr, box):
    _poly(dr, [(0.5, 0.2), (0.62, 0.12), (0.7, 0.18), (0.62, 0.24), (0.58, 0.34), (0.86, 0.2), (0.94, 0.44), (0.7, 0.44), (0.62, 0.56), (0.7, 0.76), (0.6, 0.9), (0.56, 0.76), (0.46, 0.7), (0.36, 0.84), (0.2, 0.86), (0.32, 0.74), (0.4, 0.56), (0.3, 0.44), (0.06, 0.44), (0.14, 0.2), (0.42, 0.34)], 0, 255, box)

@emblem('skull')
def _skull(dr, box):
    x0, y0, w = box
    dr.ellipse([x0 + 0.2 * w, y0 + 0.12 * w, x0 + 0.8 * w, y0 + 0.66 * w], fill=255)
    _poly(dr, [(0.32, 0.56), (0.68, 0.56), (0.64, 0.84), (0.36, 0.84)], 0, 255, box)
    dr.ellipse([x0 + 0.3 * w, y0 + 0.36 * w, x0 + 0.46 * w, y0 + 0.52 * w], fill=0)
    dr.ellipse([x0 + 0.54 * w, y0 + 0.36 * w, x0 + 0.7 * w, y0 + 0.52 * w], fill=0)
    _poly(dr, [(0.5, 0.54), (0.46, 0.62), (0.54, 0.62)], 0, 0, box)
    for i in range(4):
        dr.line([(x0 + (0.4 + i * 0.066) * w, y0 + 0.72 * w), (x0 + (0.4 + i * 0.066) * w, y0 + 0.84 * w)], fill=0, width=max(1, int(w * 0.02)))

@emblem('snow')
def _snow(dr, box):
    x0, y0, w = box; cx, cy = x0 + w / 2, y0 + w / 2; lw = max(2, int(w * 0.06))
    for i in range(6):
        a = i * math.pi / 3; ex, ey = cx + math.cos(a) * w * 0.44, cy + math.sin(a) * w * 0.44
        dr.line([(cx, cy), (ex, ey)], fill=255, width=lw)
        for t in (0.55, 0.78):
            bx, by = cx + math.cos(a) * w * 0.44 * t, cy + math.sin(a) * w * 0.44 * t
            for s in (-1, 1):
                b = a + s * 0.7
                dr.line([(bx, by), (bx + math.cos(b) * w * 0.12, by + math.sin(b) * w * 0.12)], fill=255, width=lw)
    dr.ellipse([cx - w * 0.07, cy - w * 0.07, cx + w * 0.07, cy + w * 0.07], fill=255)

@emblem('flame')
def _flame(dr, box):
    _poly(dr, [(0.5, 0.06), (0.62, 0.3), (0.74, 0.22), (0.8, 0.5), (0.76, 0.72), (0.62, 0.9), (0.38, 0.9), (0.24, 0.72), (0.2, 0.5), (0.3, 0.3), (0.38, 0.42)], 0, 255, box)
    _poly(dr, [(0.5, 0.42), (0.6, 0.62), (0.58, 0.8), (0.42, 0.8), (0.4, 0.62)], 0, 0, box)

@emblem('bolt')
def _bolt(dr, box):
    _poly(dr, [(0.58, 0.06), (0.26, 0.52), (0.46, 0.52), (0.36, 0.94), (0.76, 0.4), (0.54, 0.4), (0.7, 0.06)], 0, 255, box)

@emblem('leaf')
def _leaf(dr, box):
    x0, y0, w = box; cx, cy = x0 + w / 2, y0 + w / 2
    for i in range(5):
        a = -math.pi / 2 + i * 2 * math.pi / 5
        px, py = cx + math.cos(a) * w * 0.22, cy + math.sin(a) * w * 0.22
        dr.ellipse([px - w * 0.17, py - w * 0.17, px + w * 0.17, py + w * 0.17], fill=255)
    dr.ellipse([cx - w * 0.1, cy - w * 0.1, cx + w * 0.1, cy + w * 0.1], fill=0)
    dr.ellipse([cx - w * 0.06, cy - w * 0.06, cx + w * 0.06, cy + w * 0.06], fill=255)

@emblem('raven')
def _raven(dr, box):
    _poly(dr, [(0.5, 0.3), (0.58, 0.22), (0.66, 0.24), (0.6, 0.3), (0.62, 0.4), (0.96, 0.24), (0.84, 0.44), (0.66, 0.54), (0.6, 0.66), (0.66, 0.9), (0.5, 0.76), (0.34, 0.9), (0.4, 0.66), (0.34, 0.54), (0.16, 0.44), (0.04, 0.24), (0.38, 0.4)], 0, 255, box)

@emblem('wolf')
def _wolf(dr, box):
    _poly(dr, [(0.5, 0.92), (0.32, 0.66), (0.22, 0.34), (0.22, 0.08), (0.38, 0.28), (0.5, 0.26), (0.62, 0.28), (0.78, 0.08), (0.78, 0.34), (0.68, 0.66)], 0, 255, box)
    x0, y0, w = box
    _poly(dr, [(0.34, 0.44), (0.44, 0.5), (0.34, 0.5)], 0, 0, box); _poly(dr, [(0.66, 0.44), (0.56, 0.5), (0.66, 0.5)], 0, 0, box)

@emblem('eagle')
def _eagle(dr, box):
    _poly(dr, [(0.5, 0.12), (0.58, 0.18), (0.56, 0.3), (0.9, 0.18), (0.82, 0.36), (0.94, 0.38), (0.78, 0.5), (0.62, 0.52), (0.62, 0.7), (0.74, 0.9), (0.5, 0.8), (0.26, 0.9), (0.38, 0.7), (0.38, 0.52), (0.22, 0.5), (0.06, 0.38), (0.18, 0.36), (0.1, 0.18), (0.44, 0.3), (0.42, 0.18)], 0, 255, box)

@emblem('tree')
def _tree(dr, box):
    x0, y0, w = box
    dr.ellipse([x0 + 0.18 * w, y0 + 0.08 * w, x0 + 0.82 * w, y0 + 0.62 * w], fill=255)
    _poly(dr, [(0.45, 0.55), (0.55, 0.55), (0.6, 0.86), (0.4, 0.86)], 0, 255, box)
    _poly(dr, [(0.3, 0.86), (0.7, 0.86), (0.66, 0.92), (0.34, 0.92)], 0, 255, box)

@emblem('chevron')
def _chev(dr, box):
    _poly(dr, [(0.1, 0.7), (0.5, 0.3), (0.9, 0.7), (0.9, 0.86), (0.5, 0.46), (0.1, 0.86)], 0, 255, box)

@emblem('rune')
def _rune(dr, box):
    x0, y0, w = box; lw = max(2, int(w * 0.07))
    dr.line([(x0 + 0.5 * w, y0 + 0.1 * w), (x0 + 0.5 * w, y0 + 0.9 * w)], fill=255, width=lw)
    dr.line([(x0 + 0.5 * w, y0 + 0.3 * w), (x0 + 0.78 * w, y0 + 0.12 * w)], fill=255, width=lw)
    dr.line([(x0 + 0.5 * w, y0 + 0.3 * w), (x0 + 0.22 * w, y0 + 0.12 * w)], fill=255, width=lw)
    dr.line([(x0 + 0.5 * w, y0 + 0.62 * w), (x0 + 0.78 * w, y0 + 0.8 * w)], fill=255, width=lw)
    dr.line([(x0 + 0.5 * w, y0 + 0.62 * w), (x0 + 0.22 * w, y0 + 0.8 * w)], fill=255, width=lw)

def motif_mask(name, n, rows=3):
    """Repeating emblem grid (rows x rows*?) in the upper part, used on caparisons."""
    im = Image.new('L', (n * 2, n * 2), 0); dr = ImageDraw.Draw(im)
    N = n * 2; cell = N / (rows * 1.6)
    k = 0
    for ry in range(rows):
        for rx in range(int(rows * 1.6) + 1):
            cx = (rx + (0.5 if ry % 2 else 0)) * cell * 1.0
            cy = cell * 0.25 + ry * cell * 0.95
            if cy > N * 0.78: continue
            EMBLEMS[name](dr, (cx - cell * 0.3, cy, cell * 0.6))
    im = im.resize((n, n), Image.LANCZOS)
    return np.asarray(im, float) / 255.0

def banner(n, color, emblem_name, ecolor, border='#D4AF37', color2=None, split=None, seed=11):
    """A flag (u across, v from the pole top down): field, optional split colour, a border and a big emblem."""
    t = cloth(n, color, weave=True, seed=seed)
    yy, xx = np.mgrid[0:n, 0:n] / n
    if split == 'vertical' and color2:
        t.col = np.where((xx > 0.5)[..., None], hexc(color2)[None, None] * (0.9 + 0.1 * noise(n, 5, seed)[..., None]), t.col)
    if split == 'chevron' and color2:
        m = yy > 0.55 + 0.25 * np.abs(xx - 0.5) * 2 - 0.25
        t.col = np.where(m[..., None], hexc(color2)[None, None], t.col)
    b = hexc(border)
    edge = (xx < 0.05) | (xx > 0.95) | (yy < 0.04) | (yy > 0.96)
    t.col = np.where(edge[..., None], b[None, None], t.col)
    im = Image.new('L', (n * 2, n * 2), 0); dr = ImageDraw.Draw(im)
    EMBLEMS[emblem_name](dr, (n * 0.3, n * 0.36, n * 1.4))
    m = np.asarray(im.resize((n, n), Image.LANCZOS), float) / 255
    t.col = np.where(m[..., None] > 0.5, hexc(ecolor)[None, None], t.col)
    t.h += 0.05 * m
    return t

# ------------------------------------------------------------------------------------------------ atlas
class Atlas:
    """4 x 4 cells of 256 (1024 px). place(tile, cell(ix, iy), span) returns the uv rect (u0, v0, u1, v1) in glTF uv
    (v down from the top of the image)."""
    def __init__(self, size=1024, grid=4):
        self.size = size; self.grid = grid; self.cs = size // grid
        self.col = np.zeros((size, size, 3)); self.h = np.full((size, size), 0.5); self.metal = np.zeros((size, size)); self.rough = np.ones((size, size))
        self.used = np.zeros((grid, grid), bool)

    def alloc(self, w=1, h=1):
        for iy in range(self.grid - h + 1):
            for ix in range(self.grid - w + 1):
                if not self.used[iy:iy + h, ix:ix + w].any():
                    self.used[iy:iy + h, ix:ix + w] = True; return ix, iy
        raise RuntimeError('atlas full')

    def place(self, make, w=1, h=1):
        ix, iy = self.alloc(w, h); cs = self.cs
        if w != h:
            t = make(cs * max(w, h)); arr = [t.col, t.h, t.metal, t.rough]
            res = [np.asarray(Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).resize((cs * w, cs * h), Image.LANCZOS), float) / 255 for a in arr]
            col, hh, me, ro = res
        else:
            t = make(cs * w); col, hh, me, ro = t.col, t.h, t.metal, t.rough
        y0, x0 = iy * cs, ix * cs
        self.col[y0:y0 + cs * h, x0:x0 + cs * w] = col; self.h[y0:y0 + cs * h, x0:x0 + cs * w] = hh
        self.metal[y0:y0 + cs * h, x0:x0 + cs * w] = me; self.rough[y0:y0 + cs * h, x0:x0 + cs * w] = ro
        pad = 4 / self.size
        return (ix / self.grid + pad, iy / self.grid + pad, (ix + w) / self.grid - pad, (iy + h) / self.grid - pad)

    def save(self, base):
        Image.fromarray((np.clip(self.col, 0, 1) * 255).astype(np.uint8)).save(base + '_color.png', optimize=True)
        gy, gx = np.gradient(self.h * 6.0)
        nrm = np.stack([-gx, gy, np.ones_like(gx)], -1); nrm /= np.linalg.norm(nrm, axis=-1, keepdims=True)
        Image.fromarray(((nrm * 0.5 + 0.5) * 255).astype(np.uint8)).save(base + '_normal.png', optimize=True)
        mr = np.stack([np.zeros_like(self.rough), self.rough, self.metal], -1)
        Image.fromarray((np.clip(mr, 0, 1) * 255).astype(np.uint8)).save(base + '_mr.png', optimize=True)
        return base + '_color.png', base + '_normal.png', base + '_mr.png'
