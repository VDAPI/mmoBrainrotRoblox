"""Post for build.py renders (system python3 + PIL): bloom on embers/lanterns, labels, 1280x1080 montage.
    python3 post.py [v01]"""
import os
import sys
from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
VER = sys.argv[1] if len(sys.argv) > 1 else 'v01'


def bloom(im):
    im = im.convert('RGB')
    r, g, b = im.split()
    warm = ImageChops.subtract(r, b).point(lambda v: 255 if v > 70 else (0 if v < 30 else (v - 30) * 6))
    gray = ImageChops.multiply(im.convert('L').point(lambda v: 255 if v > 200 else (0 if v < 140 else (v - 140) * 4)), warm)
    hot = Image.composite(im, Image.new('RGB', im.size), gray)
    out = ImageChops.add(im, ImageEnhance.Brightness(hot.filter(ImageFilter.GaussianBlur(5))).enhance(0.5))
    return ImageChops.add(out, ImageEnhance.Brightness(hot.filter(ImageFilter.GaussianBlur(20))).enhance(0.4))


def font(sz):
    for p in ('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', '/usr/share/fonts/dejavu/DejaVuSans-Bold.ttf'):
        if os.path.exists(p):
            return ImageFont.truetype(p, sz)
    return ImageFont.load_default()


ims = []
for k in (1, 2, 3):
    im = bloom(Image.open(os.path.join(HERE, '%s_raw_%d.png' % (VER, k))))
    im.save(os.path.join(HERE, '%s_%d.png' % (VER, k)))
    ims.append(im)
M = Image.new('RGB', (1280, 1080), (14, 16, 24))
M.paste(ims[0].crop((0, 30, 1280, 710)), (0, 0))                     # 1280x680
M.paste(ims[1].crop((0, 40, 1280, 800)).resize((638, 379), Image.LANCZOS), (0, 701))
M.paste(ims[2].crop((0, 20, 1280, 780)).resize((638, 379), Image.LANCZOS), (642, 701))
d = ImageDraw.Draw(M)
LAB = {'v01': ('2  3/4 z góry (kamera gry)', '3  przy kuźni z oczu gracza (postać 5 st.)', '1  podejście drogą do bramy', None),
       'v02': ('2  3/4 z góry (kamera gry)', '3  plac w środku z oczu gracza (postać 5 st.)', '1  podejście drogą do bramy',
               'obrys: palisada 108×96 st., całość 127×112 st. (v01: 66×56)')}
l2, l3, l1, foot = LAB.get(VER, LAB['v02'])
items = [((12, 10), 'swiat.oboz-orkow %s  ·  Obóz Popielnych Orków, Spalone Pustkowia (50–60)' % VER, 19),
         ((12, 710), l2, 15), ((654, 710), l3, 15), ((12, 650), l1, 15)]
if foot:
    items.append(((12, 40), foot, 16))
for (x, y), t, sz in items:
    f = font(sz)
    w = d.textlength(t, font=f)
    d.rectangle((x - 5, y - 4, x + w + 6, y + sz + 5), fill=(10, 12, 18))
    d.text((x, y), t, font=f, fill=(238, 222, 196))
M.save(os.path.join(HERE, '%s_montaz.png' % VER))
print('MONTAGE ok')
