"""Montage 1920x1080: approach (top left, 1280x720 crop), 3/4 game camera and player eye at the gate (right column,
640x400 each), a close-up of the hoard and a caption strip at the bottom.
    python3 montage.py [v01] [tris]"""
import os
import sys
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
VER = sys.argv[1] if len(sys.argv) > 1 else 'v01'
TRIS = sys.argv[2] if len(sys.argv) > 2 else ''
im = [Image.open(os.path.join(HERE, '%s_%d.png' % (VER, i))).convert('RGB') for i in (1, 2, 3)]
out = Image.new('RGB', (1920, 1080), (14, 18, 32))
out.paste(im[0].crop((0, 40, 1280, 760)), (0, 0))
out.paste(im[1].crop((0, 10, 1280, 790)).resize((640, 390), Image.LANCZOS), (1280, 0))
out.paste(im[2].crop((0, 10, 1280, 790)).resize((640, 390), Image.LANCZOS), (1280, 390))
# close-ups along the bottom: the hoard (from the 3/4 view) and the gate (from the approach)
zoom = [(im[1], (560, 270, 880, 470)), (im[0], (330, 330, 650, 530)), (im[1], (150, 400, 470, 600)),
        (im[0], (480, 600, 800, 800))]
for k, (src, box) in enumerate(zoom):
    out.paste(src.crop(box).resize((480, 300), Image.LANCZOS), (k * 480, 780))
d = ImageDraw.Draw(out)
try:
    f = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 18)
    f2 = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 16)
except OSError:
    f = f2 = ImageFont.load_default()
labels = (((12, 10), '1  Obóz Goblinów %s – podejście przez łąkę (pułapki przed palisadą)' % VER),
          ((1292, 10), '2  3/4 z góry (kamera gry)'), ((1292, 400), '3  z oczu gracza w bramie (postać 5 st.)'),
          ((12, 790), 'skarb herszta i tron'), ((492, 790), 'brama z koroną i grzechotkami'),
          ((972, 790), 'wnyki, dół z liśćmi, linka z puszkami'), ((1452, 790), 'kosz-pułapka z monetą'))
for (x, y), txt in labels:
    d.text((x + 1, y + 1), txt, font=f, fill=(0, 0, 0))
    d.text((x, y), txt, font=f, fill=(244, 220, 170))
d.rectangle((0, 720, 1280, 780), fill=(14, 18, 32))
cap = ('Chciwi złodzieje: krzywe chaty z desek i łat, niska palisada z kradzionymi gratami w dziurach,')
cap3 = 'kopiec złota z kielichami, świecznikami i koronami z blachy, tron herszta przed norą w skale.'
cap2 = '%s trójkątów · 62×68 st. · 10 obiektów + __ref' % TRIS
d.text((12, 728), cap, font=f2, fill=(230, 222, 200))
d.text((850, 728), cap2, font=f2, fill=(170, 180, 200))
d.text((12, 752), cap3, font=f2, fill=(230, 222, 200))
out.save(os.path.join(HERE, '%s_montaz.png' % VER))
print('ok')
