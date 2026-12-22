"""Montage card for miasto.furtka (Furtka Krolicza): one big render on top, two smaller below (1280 x 1080).

    python3 art/zespol/miasto/furtka/karta.py 1|2|3
"""
import os, sys
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
V = sys.argv[1] if len(sys.argv) > 1 else '1'
TITLE = {'1': 'miasto.furtka v1  ·  Baszta z gankiem: kamienna furtka, poroże, zające, wieżyczka z gankiem',
         '2': 'miasto.furtka v2  ·  Łowiecka chata nad bramą: szczyt z porożem, czworoboczna wieża z gankiem',
         '3': 'miasto.furtka v3  ·  v2 + wrota w przejeździe, zające w płycinach, cokół i zacieki, sklepienie z klińców'}[V]
LABELS = ['Od wzgórza łowców (oczy gracza, wieczór)', 'Od strony miasta',
          'Detal: zające w płycinach przy łuku' if V == '3' else 'Detal: poroże i zające']
W, H, TOP = 1280, 1080, 44
BIG_H = 640
SMALL_H = H - TOP - BIG_H


def font(size):
    for f in ('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', '/usr/share/fonts/dejavu/DejaVuSans-Bold.ttf'):
        if os.path.exists(f):
            return ImageFont.truetype(f, size)
    return ImageFont.load_default()


def fit(im, w, h):
    iw, ih = im.size
    if iw / ih > w / h:
        tw = int(ih * w / h)
        im = im.crop(((iw - tw) // 2, 0, (iw - tw) // 2 + tw, ih))
    else:
        th = int(iw * h / w)
        im = im.crop((0, (ih - th) // 2, iw, (ih - th) // 2 + th))
    return im.resize((w, h), Image.LANCZOS)


card = Image.new('RGB', (W, H), (22, 28, 42))
d = ImageDraw.Draw(card)
d.text((16, 10), TITLE, fill=(230, 214, 180), font=font(22))
ims = [Image.open(os.path.join(HERE, 'v%s_%d.png' % (V, k))).convert('RGB') for k in (1, 2, 3)]
cells = [(0, TOP, W, BIG_H), (0, TOP + BIG_H, W // 2, SMALL_H), (W // 2, TOP + BIG_H, W // 2, SMALL_H)]
for im, (x, y, w, h), lab in zip(ims, cells, LABELS):
    card.paste(fit(im, w - 4, h - 4), (x + 2, y + 2))
    tw = d.textlength(lab, font=font(18))
    d.rectangle((x + 2, y + h - 34, x + 22 + tw, y + h - 2), fill=(18, 22, 34))
    d.text((x + 12, y + h - 30), lab, fill=(255, 196, 120), font=font(18))
out = os.path.join(HERE, 'v%s_karta.jpg' % V)
card.save(out, quality=90)
print(out)
