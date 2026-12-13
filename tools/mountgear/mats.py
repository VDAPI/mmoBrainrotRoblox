import paint as T
def gold(seed=2): return (lambda n: T.metal(n, '#D4AF37', rough=0.3, seed=seed), 1, 1)
def silver(): return (lambda n: T.metal(n, '#DDE3EA', rough=0.25, seed=4), 1, 1)
def steel(): return (lambda n: T.metal(n, '#B9BEC6', rough=0.32, seed=3, hammered=True), 1, 1)
def dsteel(): return (lambda n: T.metal(n, '#3A3D44', rough=0.4, seed=5, hammered=True, worn=0.6), 1, 1)
def bronze(): return (lambda n: T.metal(n, '#B07A3A', rough=0.35, seed=6, hammered=True), 1, 1)
def copper(): return (lambda n: T.metal(n, '#C26B3C', rough=0.33, seed=7), 1, 1)
def blackgold(): return (lambda n: T.metal(n, '#1C1C22', rough=0.28, seed=8, worn=0.1), 1, 1)
def leather(c='#6A2A1E'): return (lambda n: T.leather(n, c), 1, 1)
def wood(c='#5A3A22'): return (lambda n: T.wood(n, c), 1, 1)
def bone(c='#E8DCC0'): return (lambda n: T.bone(n, c), 1, 1)
def plain(c, rough=0.7, metal=0.0): return (lambda n: T.plain(n, c, rough, metal), 1, 1)
def feather(c, tip=None): return (lambda n: T.feather(n, c, tip), 1, 1)
def crystal(c): return (lambda n: T.crystal(n, c), 1, 1)
def glow(c, core='#FFFFFF'): return (lambda n: T.glow(n, c, core), 1, 1)
def fur(c): return (lambda n: T.fur(n, c), 1, 1)
def cloth(c, c2=None, w=1, h=1, mode='param', **kw): return (lambda n: T.cloth(n, c, c2, **kw), w, h, mode)
def banner(c, emb, ec, w=1, h=2, **kw): return (lambda n: T.banner(n, c, emb, ec, **kw), w, h, 'param')
import numpy as np
def lava(base='#1A1414', glowc='#FF6A1A'):
    def mk(n):
        t = T.plain(n, base, 0.45, 0.2, seed=21, var=0.15)
        cr = T.noise(n, 7, 31, 3); cr2 = T.noise(n, 13, 32, 2)
        m = (np.abs(cr - 0.5) < 0.025) | (np.abs(cr2 - 0.5) < 0.015)
        c = T.hexc(glowc)
        t.col = np.where(m[..., None], c[None, None], t.col); t.h = t.h - 0.12 * m; t.rough = np.where(m, 0.3, t.rough)
        return t
    return (mk, 1, 1)
def runes(base, runec, metal=0.0, rough=0.5):
    def mk(n):
        t = T.plain(n, base, rough, metal, seed=41, var=0.1)
        from PIL import Image, ImageDraw
        im = Image.new('L', (n * 2, n * 2), 0); dr = ImageDraw.Draw(im)
        for i in range(4):
            for j in range(4):
                T.EMBLEMS['rune' if (i + j) % 2 else 'bolt'](dr, (i * n * 0.5 + n * 0.08, j * n * 0.5 + n * 0.08, n * 0.34))
        msk = np.asarray(im.resize((n, n)), float) / 255
        t.col = np.where(msk[..., None] > 0.5, T.hexc(runec)[None, None], t.col); t.h += 0.05 * msk
        return t
    return (mk, 1, 1)
def hide(c='#B08A5A', paint='#8C2F1E'):
    def mk(n):
        t = T.leather(n, c, stitches=False)
        yy, xx = np.mgrid[0:n, 0:n] / n
        zz = (np.abs(((xx * 6) % 1) - 0.5) * 2 > ((yy * 6) % 1)) & (np.floor(yy * 6) % 2 == 0)
        t.col = np.where(zz[..., None], T.hexc(paint)[None, None], t.col)
        return t
    return (mk, 1, 1, 'param')
