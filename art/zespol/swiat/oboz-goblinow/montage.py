"""Montage 1920x1080 (v02): game camera (top left, 1280x720 crop), approach and player eye at the gate (right column),
four zone close-ups and a caption strip at the bottom.
    python3 montage.py [v02] [tris]"""
import os
import sys
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
VER = sys.argv[1] if len(sys.argv) > 1 else 'v02'
TRIS = sys.argv[2] if len(sys.argv) > 2 else ''
im = [Image.open(os.path.join(HERE, '%s_%d.png' % (VER, i))).convert('RGB') for i in (1, 2, 3)]
out = Image.new('RGB', (1920, 1080), (14, 18, 32))
if VER == 'v01':
    raise SystemExit('v01 montage layout: see git history (commit 042eab8)')
# v02: whole camp from the game camera big, approach and player eye on the right, zone close-ups along the bottom
out.paste(im[1].crop((0, 40, 1280, 760)), (0, 0))
out.paste(im[0].crop((0, 10, 1280, 790)).resize((640, 390), Image.LANCZOS), (1280, 0))
out.paste(im[2].crop((0, 10, 1280, 790)).resize((640, 390), Image.LANCZOS), (1280, 390))
zoom = [(im[2], (430, 250, 830, 500)), (im[1], (680, 430, 1000, 630)), (im[0], (100, 380, 620, 705)),
        (im[1], (620, 170, 940, 370))]
for k, (src, box) in enumerate(zoom):
    out.paste(src.crop(box).resize((480, 300), Image.LANCZOS), (k * 480, 780))
d = ImageDraw.Draw(out)
try:
    f = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 18)
    f2 = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 16)
except OSError:
    f = f2 = ImageFont.load_default()
labels = (((12, 10), '1  Obóz Goblinów %s – cały obóz z kamery gry (zielone figurki = gobliny ~2.9 st., tylko na renderze)' % VER),
          ((1292, 10), '2  podejście przez łąkę: pułapki przed bramą'), ((1292, 400), '3  z oczu gracza w bramie (postać 5 st.)'),
          ((12, 790), 'plac łupów: herszt na tronie, kopiec złota'), ((492, 790), 'ognisko: kocioł, rożen, ławy'),
          ((972, 790), 'brama, wnyki, dół, kosz-pułapka, czatownia'), ((1452, 790), 'skarpa Kopca: jaskinia i nory'))
for (x, y), txt in labels:
    d.text((x + 1, y + 1), txt, font=f, fill=(0, 0, 0))
    d.text((x, y), txt, font=f, fill=(244, 220, 170))
d.rectangle((0, 720, 1280, 780), fill=(14, 18, 32))
cap = 'Duży obóz złodziei złota: 10 chat wokół placu do walki, 2 czatownie,'
cap3 = 'ognisko, plac łupów z tronem herszta, jaskinia w Kopcu (v01: 62×68 st., 4 chaty).'
d.text((12, 728), cap, font=f2, fill=(230, 222, 200))
d.text((12, 752), cap3, font=f2, fill=(230, 222, 200))
d.text((900, 728), '%s trójkątów · obrys 123×118 st.' % TRIS, font=f2, fill=(170, 180, 200))
d.text((900, 752), 'palisada 120×89 · 10 obiektów + __ref', font=f2, fill=(170, 180, 200))
out.save(os.path.join(HERE, '%s_montaz.png' % VER))
print('ok')
