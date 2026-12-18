"""Montage card for miasto.nabrzeze: 1280 x 1080, big render 1 on top, renders 2 and 3 below.

    python3 art/zespol/miasto/nabrzeze/karta.py 1|2|3|4|5|6|7
"""
import os, sys
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
V = sys.argv[1] if len(sys.argv) > 1 else '1'
TITLE = {'1': 'miasto.nabrzeze v1  ·  drewniane nabrzeże: pomost na palach, schody, łódź, żuraw, słupki',
         '2': 'miasto.nabrzeze v2  ·  kamienne nabrzeże z murkiem: molo, schody wzdłuż muru, barka, żuraw deptakowy, pachoły',
         '3': 'miasto.nabrzeze v3  ·  pomost na palach, ciemniejsze schody, barka, żuraw deptakowy z wysięgnikiem, słupki',
         '4': 'miasto.nabrzeze v4  ·  latarnia na słupie, schody z dwóch tonów kamienia, żuraw z bloczkiem nad barką',
         '5': 'miasto.nabrzeze v5  ·  wolnostojący żuraw na krawędzi, schody w szarości nabrzeża, pomost z poręczą i kładką',
         '6': 'miasto.nabrzeze v6  ·  żuraw ze skrzynią na zawiesiu, pachoły-grzybki, jaśniejsza barka, pomost nad wodą',
         '7': 'miasto.nabrzeze v7  ·  żuraw z zawiesiem w V, ciągłe policzki schodów, spłowiały pokład pomostu'}[V]


def font(size):
    for f in ('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', '/usr/share/fonts/dejavu/DejaVuSans-Bold.ttf'):
        if os.path.exists(f):
            return ImageFont.truetype(f, size)
    return ImageFont.load_default()


card = Image.new('RGB', (1280, 1080), (22, 28, 42))
im1 = Image.open(os.path.join(HERE, 'v%s_1.png' % V)).convert('RGB')
card.paste(im1.crop((0, 60, 1280, 740)), (0, 0))
for i, s in enumerate(('2', '3')):
    im = Image.open(os.path.join(HERE, 'v%s_%s.png' % (V, s))).convert('RGB').resize((638, 398), Image.LANCZOS)
    card.paste(im, (i * 642, 682))
d = ImageDraw.Draw(card)
d.rectangle((0, 0, 1280, 36), fill=(18, 22, 34))
d.text((14, 7), TITLE, fill=(255, 196, 120), font=font(19))
out = os.path.join(HERE, 'v%s_karta.jpg' % V)
card.save(out, quality=90)
print(out)
