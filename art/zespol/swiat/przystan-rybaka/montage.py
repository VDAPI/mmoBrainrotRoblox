# Montaż 1280x1080 z czterech renderów (karta odbioru): python3 montage.py v02 "31 780"
import os
import sys
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
V = sys.argv[1] if len(sys.argv) > 1 else 'v02'
TRIS = sys.argv[2] if len(sys.argv) > 2 else '?'
im = [Image.open(os.path.join(HERE, f'{V}_{i}.png')).convert('RGB') for i in (1, 2, 3, 4)]
M = Image.new('RGB', (1280, 1080), (16, 20, 34))
M.paste(im[0].crop((0, 30, 1280, 780)), (0, 40))
for k in (1, 2, 3):
    M.paste(im[k].resize((464, 290), Image.LANCZOS).crop((19, 0, 445, 290)), ((k - 1) * 427, 790))
d = ImageDraw.Draw(M)
fb = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 20)
fs = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 15)
d.text((14, 9), f'Przystań Rybaka  {V}', font=fb, fill=(230, 236, 250))
d.text((270, 12), f'Szepczące Łąki, Żabi Staw · chata pod kadłubem, latarnia, pomost · 112 × 100 st., wys. 32 · {TRIS} tri',
       font=fs, fill=(170, 182, 210))
for x, y, t in ((10, 50, '1  od drogi (postać 5 st.)'), (10, 798, '2  chata rybaka i latarnia'), (437, 798, '3  z pomostu na ląd'), (864, 798, '4  z góry')):
    w = d.textlength(t, font=fs)
    d.rectangle((x - 4, y - 3, x + w + 6, y + 19), fill=(16, 20, 34))
    d.text((x, y), t, font=fs, fill=(230, 236, 250))
M.save(os.path.join(HERE, f'{V}_montaz.png'))
print('ok')
