"""Montage 1280x1080 of the four renders: the way in (large), the yard, the Elite's place, from above.
    python3 montage.py [v04] [tris]"""
import os
import sys
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
VER = sys.argv[1] if len(sys.argv) > 1 else 'v04'
TRIS = sys.argv[2] if len(sys.argv) > 2 else '?'
F = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'


def font(sz):
    return ImageFont.truetype(F, sz) if os.path.exists(F) else ImageFont.load_default()


im = [Image.open(os.path.join(HERE, '%s_%d.png' % (VER, k))).convert('RGB') for k in (1, 2, 3, 4)]
M = Image.new('RGB', (1280, 1080), (14, 16, 24))
d = ImageDraw.Draw(M)


def label(x, y, t, sz=15):
    w = d.textlength(t, font=font(sz))
    d.rectangle((x - 5, y - 4, x + w + 6, y + sz + 5), fill=(10, 12, 18))
    d.text((x, y), t, font=font(sz), fill=(238, 222, 196))


M.paste(im[0], (0, 0))
for k, (t, i) in enumerate((('2  dziedziniec', 1), ('3  miejsce Elity', 2), ('4  z góry', 3))):
    w, h = 424, 318
    a = im[i]
    c = round(a.height * w / h)
    a = a.crop(((a.width - c) // 2, 0, (a.width + c) // 2, a.height)).resize((w, h), Image.LANCZOS)
    M.paste(a, (k * 428, 724))
    label(k * 428 + 10, 732, t, 14)
label(12, 10, 'swiat.osada-kultystow %s  ·  Osada Kultystów pod Wieżą Oka, Mroczny Bór' % VER, 19)
label(12, 690, '1  wejście; czerwona postać = gracz 5 st.', 15)
d.text((12, 1052), '%s trójkątów  ·  w grze 217 × 187 × 65 st. (skala 1.58)  ·  znaki kultu wymyślone' % TRIS, font=font(16), fill=(200, 215, 230))
M.save(os.path.join(HERE, '%s_montaz.png' % VER))
print('MONTAGE ok')
