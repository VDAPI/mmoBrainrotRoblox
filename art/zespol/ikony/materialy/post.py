# Raw render -> finished 512 px icon: contrast, local contrast, painted rim, bloom, dark outline.
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter as G, distance_transform_edt as D


def blur(a, s):
    return G(a, (s, s, 0)) if a.ndim == 3 else G(a, s)


def finish(im, sat=1.18, gamma=1., contrast=1.12, local=.5, rim=.28, bloom=0., bloom_t=.72, glow=None, fill=.9,
           size=512, outline=1.):
    im = im.convert('RGBA')
    a = np.asarray(im, float) / 255
    box = Image.fromarray(np.uint8((a[..., 3] > .06) * 255)).getbbox()
    side = max(box[2] - box[0], box[3] - box[1])
    s = size * fill / side
    c = im.convert('RGBa').crop(box).resize((max(1, round((box[2] - box[0]) * s)), max(1, round((box[3] - box[1]) * s))),
                                            Image.LANCZOS).convert('RGBA')
    o = Image.new('RGBA', (size, size))
    o.paste(c, ((size - c.width) // 2, (size - c.height) // 2))
    a = np.asarray(o, float) / 255
    rgb, al = a[..., :3], a[..., 3]
    # colour bled under the transparent pixels so that blurs do not darken the edge
    wa = blur(al, 10) + 1e-4
    ext = blur(rgb * al[..., None], 10) / wa[..., None]
    rgb = rgb * al[..., None] + ext * (1 - al[..., None])
    rgb = np.clip(rgb, 0, 1) ** gamma
    L = rgb @ [.3, .59, .11]
    low = blur(L, 14)
    det = (L - low) * local + (L - blur(L, 2.2)) * .7 * local * 1.6
    L2 = np.clip(L + det, 0, 1)
    L2 = np.clip(.5 + (L2 - .5) * contrast + (.03 * np.sin(np.pi * 2 * (L2 - .5))), 0, 1)
    rgb = rgb * (L2 / np.maximum(L, 1e-3))[..., None] if False else rgb + (L2 - L)[..., None]
    g = (rgb @ [.3, .59, .11])[..., None]
    rgb = np.clip(g + (rgb - g) * sat, 0, 1)
    d = D(al > .5)
    gy, gx = np.gradient(G(al, 3))
    lit = np.clip((gx * .7 + gy * .7) * 9, 0, 1) * np.exp(-((d - 5) / 3.) ** 2)  # light from the upper left
    dark = np.clip((-gx * .7 - gy * .7) * 9, 0, 1) * np.exp(-(d / 7.))
    hi = np.clip(ext * 1.5 + .25, 0, 1)
    rgb = rgb + (hi - rgb) * (lit * rim)[..., None]
    rgb = rgb * (1 - .45 * dark * (d > 0))[..., None]
    # outline
    ol = np.clip(G(np.clip(1 - D(al < .5) / 5., 0, 1), 1.2) * 1.5, 0, 1) * .92 * outline
    soft = np.clip(G(al, 9) * .8, 0, 1) * .5 * outline
    under = np.maximum(ol, soft)
    oc = np.array([.055, .04, .04])
    ra = al + under * (1 - al)
    out = (rgb * al[..., None] + oc * (under * (1 - al))[..., None]) / np.maximum(ra, 1e-4)[..., None]
    if bloom or glow is not None:
        if glow is None:
            m = np.clip((rgb.max(-1) - bloom_t) / (1 - bloom_t), 0, 1) * al * np.clip((rgb.max(-1) - rgb.min(-1)) * 2, .15, 1)
            src = rgb * m[..., None]
        else:
            src = np.array([int(glow[i:i + 2], 16) / 255 for i in (1, 3, 5)]) * al[..., None] * .55
        b = (blur(src, 7) * .7 + blur(src, 20) * .9) * (bloom or .6)
        ba = np.clip(b.max(-1), 0, 1)
        pm = out * ra[..., None]
        # an aura (glow colour) stays behind the item, a bloom lies over it
        bb = b if glow is None else b * (1 - al[..., None] * .93)
        pm = 1 - (1 - np.clip(pm, 0, 1)) * (1 - np.clip(bb, 0, 1))
        ra = 1 - (1 - ra) * (1 - ba * .8)
        out = pm / np.maximum(ra, 1e-4)[..., None]
        # keep the aura inside the picture
        yy, xx = np.mgrid[0:size, 0:size]
        e = np.minimum.reduce([xx, yy, size - 1 - xx, size - 1 - yy]) / 14.
        ra = ra * np.clip(e, 0, 1)
    r = np.dstack([np.clip(out, 0, 1), np.clip(ra, 0, 1)])
    r[ra < .01] = 0
    return Image.fromarray(np.uint8(np.round(r * 255)))
