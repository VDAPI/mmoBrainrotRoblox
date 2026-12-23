"""Karta odbioru 1280 x 1440: python3 montage.py v2"""
import os
import re
import sys
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
V = sys.argv[1] if len(sys.argv) > 1 else 'v2'
F = '/usr/share/fonts/truetype/dejavu/DejaVuSans%s.ttf'
im = {k: Image.open(os.path.join(HERE, '%s_%d.png' % (V, k))).convert('RGB') for k in (1, 2, 3, 4, 5)}
M = Image.new('RGB', (1280, 1440))
M.paste(im[1], (0, 0))
for k, p in ((2, (0, 720)), (3, (640, 720)), (4, (0, 1080)), (5, (640, 1080))):
    M.paste(im[k].resize((640, 360), Image.LANCZOS), p)
d = ImageDraw.Draw(M)


def label(x, y, t, size=16, bold=False):
    f = ImageFont.truetype(F % ('-Bold' if bold else ''), size)
    w = d.textlength(t, font=f)
    d.rectangle((x - 6, y - 4, x + w + 6, y + size + 6), fill=(14, 13, 18))
    d.text((x, y), t, font=f, fill=(240, 226, 206))


st = re.search(r'siatki=(\d+) tris=(\d+) wstawione=(\d+) czesci_unikalne=\d+ czesci_scena=(\d+)', open(os.path.join(HERE, 'stats.txt')).read())
label(14, 12, 'Komnata Grimroka  ' + V, 22, True)
label(14, 46, '1  z oczu gracza przy wejściu (niebieskie sylwetki = gracze 5,5 studa)')
sp = lambda n: f'{int(n):,}'.replace(',', ' ')
label(14, 690, 'w scenie %s trójkątów, %s części · do importu %s trójkątów w %s siatkach' % (sp(st[3]), st[4], sp(st[2]), st[1]))
label(10, 730, '2  kamera walki, boss na środku')
label(650, 730, '3  z góry (sufit i belki stropu zdjęte)')
label(10, 1090, '4  Tron-Bestia')
label(650, 1090, '5  galeria bębnów wojennych i pomosty')
d.line((640, 720, 640, 1440), fill=(14, 13, 18), width=4)
for y in (720, 1080):
    d.line((0, y, 1280, y), fill=(14, 13, 18), width=4)
M.save(os.path.join(HERE, V + '_karta.jpg'), quality=90)
