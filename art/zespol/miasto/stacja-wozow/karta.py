"""Montage card for miasto.stacja-wozow: shot 1 large on top, shots 2 and 3 below (1280 x 1080).

    python3 art/zespol/miasto/stacja-wozow/karta.py 1|2|3
"""
import os, sys
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
V = sys.argv[1] if len(sys.argv) > 1 else '1'
W, H, TOP = 1280, 1080, 700
card = Image.new('RGB', (W, H), (22, 28, 42))


def fit(im, w, h):
    iw, ih = im.size
    s = max(w / iw, h / ih)
    im = im.resize((round(iw * s), round(ih * s)), Image.LANCZOS)
    iw, ih = im.size
    return im.crop(((iw - w) // 2, (ih - h) // 2, (iw - w) // 2 + w, (ih - h) // 2 + h))


shots = [Image.open(os.path.join(HERE, 'v%s_%d.png' % (V, k))).convert('RGB') for k in (1, 2, 3)]
card.paste(fit(shots[0], W, TOP), (0, 0))
bw, bh = (W - 6) // 2, H - TOP - 4
card.paste(fit(shots[1], bw, bh), (0, TOP + 4))
card.paste(fit(shots[2], bw, bh), (bw + 6, TOP + 4))
out = os.path.join(HERE, 'v%s_karta.jpg' % V)
card.save(out, quality=90)
print(out)
