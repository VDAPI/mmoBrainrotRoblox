"""Montage 1280x1080 for build.py renders (system python3 + PIL): 3/4 game camera on top, below the player's eye on
the approach road and the approach from the south; a light bloom on embers and flames.    python3 montage.py [v01]"""
import os
import sys
from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
VER = sys.argv[1] if len(sys.argv) > 1 else 'v01'
TRIS = '27 261'
FOOT = '146 × 154 st.'


def bloom(im):
    im = im.convert('RGB')
    gray = im.convert('L').point(lambda v: 255 if v > 205 else (0 if v < 150 else (v - 150) * 4))
    hot = Image.composite(im, Image.new('RGB', im.size), gray)
    out = ImageChops.add(im, ImageEnhance.Brightness(hot.filter(ImageFilter.GaussianBlur(5))).enhance(0.5))
    return ImageChops.add(out, ImageEnhance.Brightness(hot.filter(ImageFilter.GaussianBlur(18))).enhance(0.35))


def font(sz):
    for p in ('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', '/usr/share/fonts/dejavu/DejaVuSans-Bold.ttf'):
        if os.path.exists(p):
            return ImageFont.truetype(p, sz)
    return ImageFont.load_default()


def label(d, xy, t, sz, fill=(238, 222, 196)):
    f = font(sz)
    x, y = xy
    w = d.textlength(t, font=f)
    d.rectangle((x - 5, y - 4, x + w + 6, y + sz + 5), fill=(10, 12, 18))
    d.text((x, y), t, font=f, fill=fill)


im = {k: bloom(Image.open(os.path.join(HERE, '%s_%d.png' % (VER, k)))) for k in (1, 2, 4)}
M = Image.new('RGB', (1280, 1080), (14, 16, 24))
M.paste(im[1].crop((0, 60, 1280, 740)), (0, 0))                                         # 1280x680
M.paste(im[4].crop((0, 40, 1280, 800)).resize((638, 379), Image.LANCZOS), (0, 701))
M.paste(im[2].crop((0, 40, 1280, 800)).resize((638, 379), Image.LANCZOS), (642, 701))
d = ImageDraw.Draw(M)
label(d, (12, 10), 'swiat.grobowce-pustyni %s  ·  Grobowce Pustyni, Spalone Pustkowia (45–70)  ·  expowisko' % VER, 19)
label(d, (12, 650), '1  3/4 z góry (kamera gry)  ·  %s, %s trójkątów' % (FOOT, TRIS), 15)
label(d, (12, 710), '4  z oczu gracza na drodze (postać 5 st.)', 15)
label(d, (654, 710), '2  podejście od południa', 15)
M.save(os.path.join(HERE, '%s_montaz.png' % VER))
print('MONTAGE ok')
