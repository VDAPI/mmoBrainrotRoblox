"""Montage 1280x1080: the way in from the coast road (large), under it the camp in the bow's hold, the Elite's place, from above;
the hidden dock, the captain's cabin and the drake on the stem. Red figures (5 studs) are render-only.
    python3 montage.py [v02] [tri count]"""
import os
import sys
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
VER = sys.argv[1] if len(sys.argv) > 1 else 'v02'
TRIS = sys.argv[2] if len(sys.argv) > 2 else '?'
out = Image.new('RGB', (1280, 1080), (14, 18, 32))
d = ImageDraw.Draw(out)
F = '/usr/share/fonts/truetype/dejavu/DejaVuSans%s.ttf'
f, fs = ImageFont.truetype(F % '-Bold', 19), ImageFont.truetype(F % '-Bold', 13)


def put(shot, x, y, w, h, label, font=fs):
    im = Image.open(os.path.join(HERE, '%s_%d.png' % (VER, shot))).convert('RGB')
    k = max(w / im.width, h / im.height)
    im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)
    a, b = (im.width - w) // 2, (im.height - h) // 2
    out.paste(im.crop((a, b, a + w, b + h)), (x, y))
    d.text((x + 9, y + 7), label, font=font, fill=(0, 0, 0))
    d.text((x + 8, y + 6), label, font=font, fill=(244, 220, 170))


put(1, 0, 0, 1280, 540, 'Wrak Przemytników %s: od nadmorskiej drogi (%s trójkątów)' % (VER, TRIS), f)
for k, (shot, label) in enumerate(((3, 'obóz w rozdartej ładowni dziobu'), (4, 'miejsce Elity: rozłupana ładownia'), (5, 'z góry'),
                                   (6, 'ukryta przystań w jaskini'), (7, 'kajuta kapitana'), (8, 'rzeźbiony smok i oparty maszt'))):
    put(shot, (k % 3) * 427, 543 + (k // 3) * 270, 425 if k % 3 < 2 else 426, 267, label)
out.save(os.path.join(HERE, '%s_montaz.png' % VER))
print('ok')
