"""Montage 1280x1080 of the four v02 renders: the road view large, then hall, Elite's place, from above
(system python3 + PIL). The v01 montage was made by the older version of this file (see git).
    python3 montage.py [v02] [tris]"""
import os
import sys
from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
VER = sys.argv[1] if len(sys.argv) > 1 else 'v02'
TRIS = sys.argv[2] if len(sys.argv) > 2 else '?'
FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'


def font(sz):
    return ImageFont.truetype(FONT, sz) if os.path.exists(FONT) else ImageFont.load_default()


def bloom(im):
    """A soft glow round the bright cold lights only."""
    im = im.convert('RGB')
    r, g, _ = im.split()
    cold = ImageChops.subtract(g, r).point(lambda v: 255 if v > 40 else (0 if v < 12 else (v - 12) * 9))
    bright = im.convert('L').point(lambda v: 255 if v > 170 else (0 if v < 120 else (v - 120) * 5))
    hot = Image.composite(im, Image.new('RGB', im.size), ImageChops.multiply(bright, cold))
    return ImageChops.add(im, ImageEnhance.Brightness(hot.filter(ImageFilter.GaussianBlur(6))).enhance(0.45))


M = Image.new('RGB', (1280, 1080), (14, 16, 24))
d = ImageDraw.Draw(M)


def put(k, box, text, sz):
    x, y, w, h = box
    M.paste(bloom(Image.open(os.path.join(HERE, '%s_%d.png' % (VER, k)))).resize((w, h), Image.LANCZOS), (x, y))
    f = font(sz)
    d.rectangle((x, y, x + d.textlength(text, font=f) + 14, y + sz + 10), fill=(10, 12, 18))
    d.text((x + 7, y + 4), text, font=f, fill=(226, 236, 232))


put(1, (0, 0, 1280, 772), 'Nawiedzone Ruiny %s  ·  od drogi (czerwona postać: gracz 5 st.)  ·  %s trójkątów' % (VER, TRIS), 17)
w = 424
h = round(w * 534 / 854)
for i, (k, t) in enumerate(((2, 'wielka sala'), (3, 'miejsce Elity: posadzka taneczna'), (4, 'z góry'))):
    put(k, (i * 428, 776, w, h), t, 13)
d.text((10, 1049), 'Dwór rodu Vael: widma dawnej służby wciąż nakrywają do stołu i czekają na dzwonki. Bez krzyży, run, krwi i czaszek.',
       font=font(14), fill=(200, 212, 212))
M.save(os.path.join(HERE, '%s_montaz.png' % VER))
print('MONTAGE ok', M.size)
