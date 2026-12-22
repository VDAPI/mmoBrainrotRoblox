"""Review card for miasto.meble-ulic (1280 x 1080): big street render on top, two smaller below, model names.

    python3 art/zespol/miasto/meble-ulic/karta.py 1|2
"""
import os, sys
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
V = sys.argv[1] if len(sys.argv) > 1 else '1'
TITLE = {
    '1': 'miasto.meble-ulic v1  ·  rzemieślniczy: ciemne drewno, czerwona dachówka, łamany kamień',
    '2': 'miasto.meble-ulic v2  ·  patrycjuszowski: ciosany kamień, kute żelazo, łupek, granatowa farba',
    '3': 'miasto.meble-ulic v3  ·  v1 + poprawki: daszek beczek, płótno i latarnia wózka, brudny kamień',
}[V]
NAMES = {
    '1': 'drogowskaz z latarnią · studnia z daszkiem · poidło z pompą · ławka przy murku · słup ogłoszeniowy · '
         'beczki pod daszkiem · wózek handlarza',
    '2': 'drogowskaz kamienny · studnia ośmioboczna · kamienne poidło · ławka z oparciem · słup pod łupkiem · '
         'beczki na cokole · kram na kołach',
    '3': 'drogowskaz z latarnią · studnia z daszkiem · poidło z pompą · ławka przy murku · słup ogłoszeniowy · '
         'beczki pod dwuspadem · wózek handlarza',
}[V]
W, H, TOP, BIG_H = 1280, 1080, 44, 640
SMALL_H = H - TOP - BIG_H


def font(size, bold=True):
    for f in ('/usr/share/fonts/truetype/dejavu/DejaVuSans%s.ttf' % ('-Bold' if bold else ''),):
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
d.text((16, 10), TITLE, fill=(230, 214, 180), font=font(21))
big = Image.open(os.path.join(HERE, 'v%s_1.png' % V)).convert('RGB')
card.paste(fit(big, W, BIG_H), (0, TOP))
for i in (0, 1):
    im = Image.open(os.path.join(HERE, 'v%s_%d.png' % (V, i + 2))).convert('RGB')
    card.paste(fit(im, W // 2 - 2, SMALL_H - 2), (i * (W // 2) + (2 if i else 0), TOP + BIG_H + 2))
d.rectangle((0, TOP + BIG_H - 30, W, TOP + BIG_H), fill=(18, 22, 34))
d.text((12, TOP + BIG_H - 26), NAMES, fill=(255, 196, 120), font=font(16, False))
out = os.path.join(HERE, 'v%s_karta.jpg' % V)
card.save(out, quality=90)
print(out)
