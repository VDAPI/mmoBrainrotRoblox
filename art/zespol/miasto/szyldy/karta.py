"""Montage card for miasto.szyldy: big render on top, two smaller below (1280 x 1080).

    python3 art/zespol/miasto/szyldy/karta.py 1|2|3
"""
import os, sys
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
V = sys.argv[1] if len(sys.argv) > 1 else '1'
TITLE = {'1': 'v1: rzeźbione figury na kozłach z zastrzałami',
         '2': 'v2: malowane tablice-wycinanki w kutej ramie',
         '3': 'v3: worek, ryba w ramie, duże nożyce'}[V]
W, H, TOP_H = 1280, 1080, 680


def font(size):
    for f in ('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', '/usr/share/fonts/dejavu/DejaVuSans-Bold.ttf'):
        if os.path.exists(f):
            return ImageFont.truetype(f, size)
    return ImageFont.load_default()


card = Image.new('RGB', (W, H), (22, 28, 42))
big = Image.open(os.path.join(HERE, 'v%s_1.png' % V)).convert('RGB')
big = big.crop((0, 60, 1280, 60 + TOP_H))
card.paste(big, (0, 0))
for k, n in enumerate((2, 3)):
    im = Image.open(os.path.join(HERE, 'v%s_%d.png' % (V, n))).convert('RGB').resize((637, 398), Image.LANCZOS)
    card.paste(im, (k * 643, TOP_H + 2))
d = ImageDraw.Draw(card)
d.rectangle((0, 0, W, 40), fill=(18, 22, 34))
d.text((14, 8), 'miasto.szyldy  ·  %s  ·  4 szyldy, każdy osobny GLB' % TITLE, fill=(255, 196, 120), font=font(22))
out = os.path.join(HERE, 'v%s_karta.jpg' % V)
card.save(out, quality=90)
print(out)
