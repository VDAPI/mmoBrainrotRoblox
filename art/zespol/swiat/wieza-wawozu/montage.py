"""Montage 1280x1080 of v03: the road view on top, the yard, the stairs to the crown and the view from above below.
    python3 montage.py"""
import os
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
im = [Image.open(os.path.join(HERE, 'v03_%d.png' % i)).convert('RGB') for i in (1, 2, 4, 3)]
out = Image.new('RGB', (1280, 1080), (14, 18, 32))
out.paste(im[0].crop((0, 40, 1280, 760)), (0, 0))
for k, src in enumerate(im[1:]):
    s = src.resize((573, 358), Image.LANCZOS).crop((73, 0, 498, 358))
    out.paste(s, (k * 428, 722))
d = ImageDraw.Draw(out)
f = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 17)
for (x, y), txt in (((12, 10), '1  Wieża straży Wilczego Wąwozu v03 – droga od miasta (postać 5 st.)'), ((10, 730), '2  posterunek u stóp'),
                    ((438, 730), '3  schodami na szczyt'), ((866, 730), '4  z góry')):
    d.text((x + 1, y + 1), txt, font=f, fill=(0, 0, 0))
    d.text((x, y), txt, font=f, fill=(244, 220, 170))
out.save(os.path.join(HERE, 'v03_montaz.png'))
