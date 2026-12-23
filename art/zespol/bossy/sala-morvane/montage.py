# Karta 1280 x 1440: python3 montage.py [folder z renderami]
import os
import sys
from PIL import Image, ImageDraw, ImageFont

H = os.path.dirname(os.path.abspath(__file__))
S = sys.argv[1] if len(sys.argv) > 1 else H
V = 'v2'
BG = (13, 13, 18)
st = open(os.path.join(H, 'stats.txt')).read()
tri, scn = int(st.split('UNIKALNE')[1].split()[0]), int(st.split('W SCENIE')[1].split()[0])
prt = int(st.split('CZESCI W SCENIE')[1].split()[0])


def im(k, w, h, cx=.5, cy=.5):
    i = Image.open(os.path.join(S, f'{V}_{k}.png')).convert('RGB')
    s = max(w / i.width, h / i.height)
    i = i.resize((round(i.width * s), round(i.height * s)), Image.LANCZOS)
    x, y = round((i.width - w) * cx), round((i.height - h) * cy)
    return i.crop((x, y, x + w, y + h))


M = Image.new('RGB', (1280, 1440), BG)
d = ImageDraw.Draw(M)
F = '/usr/share/fonts/truetype/dejavu/DejaVuSans%s.ttf'
fb, fs = ImageFont.truetype(F % '-Bold', 20), ImageFont.truetype(F % '', 14)
d.text((14, 8), f'Grobowiec Morvane  {V}', font=fb, fill=(236, 230, 220))
d.text((330, 12), f'sala bossa, lvl 45 · w scenie {scn:,} trójkątów i {prt} części · do importu {tri:,}'.replace(',', ' '), font=fs, fill=(170, 172, 186))
for k, x, y, w, h, cx, cy, t in (
        ('1', 0, 40, 1280, 712, .5, .5, 'z oczu gracza przy wejściu (gra: 0, 14, 62)'),
        ('2', 0, 756, 638, 340, .5, .6, 'kamera walki'),
        ('3', 642, 756, 638, 340, .5, .5, 'półlot z góry'),
        ('4', 0, 1100, 638, 340, .5, .3, 'absyda: pęknięty sarkofag i posąg'),
        ('5', 642, 1100, 317, 340, .56, .5, 'pęknięta twarz'),
        ('6', 963, 1100, 317, 340, .45, .5, 'sarkofag Strażnika')):
    M.paste(im(k, w, h, cx, cy), (x, y))
    L = d.textlength(t, font=fs)
    d.rectangle((x + 6, y + 6, x + 16 + L, y + 27), fill=BG)
    d.text((x + 11, y + 8), t, font=fs, fill=(226, 222, 214))
M.save(os.path.join(H, V + '_karta.jpg'), quality=91)
