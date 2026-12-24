"""Montage 1280x1080 of the four renders: the gate (large), the yard and the inn, the wagons and the store, from above.
    python3 montage.py [v03] [tris]"""
import os
import sys
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
VER = sys.argv[1] if len(sys.argv) > 1 else 'v03'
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
for k, (t, i) in enumerate((('2  plac i karczma z oczu gracza', 1), ('3  plac: wozy i skład', 2), ('4  z góry', 3))):
    w, h = 424, 318
    a = im[i]
    c = round(a.height * w / h)
    a = a.crop(((a.width - c) // 2, 0, (a.width + c) // 2, a.height)).resize((w, h), Image.LANCZOS)
    M.paste(a, (k * 428, 724))
    label(k * 428 + 10, 732, t, 14)
label(12, 10, 'swiat.woz-kupiecki %s  ·  Postój Kupców, Szepczące Łąki' % VER, 19)
label(12, 690, '1  brama od traktu; czerwona postać = gracz 5 st.', 15)
d.text((12, 1052), '%s trójkątów  ·  w grze 129 × 111 × 39 st. (skala 1)' % TRIS, font=font(16), fill=(200, 215, 230))
M.save(os.path.join(HERE, '%s_montaz.png' % VER))
print('MONTAGE ok')
