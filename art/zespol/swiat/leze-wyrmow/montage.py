# Montaż 1280x1080 z trzech renderów (karta odbioru): python3 montage.py [v01]
import os
import sys
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
V = sys.argv[1] if len(sys.argv) > 1 else 'v01'
TRIS = int(open(os.path.join(HERE, 'stats.txt')).read().split('tris=')[1].split()[0])
im = {i: Image.open(os.path.join(HERE, f'{V}_{i}.png')).convert('RGB') for i in (1, 2, 3)}
M = Image.new('RGB', (1280, 1080), (16, 20, 34))
M.paste(im[1].crop((0, 70, 1280, 710)), (0, 40))
M.paste(im[2].resize((640, 400), Image.LANCZOS), (0, 680))
M.paste(im[3].resize((640, 400), Image.LANCZOS), (640, 680))
d = ImageDraw.Draw(M)
fb = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 20)
fs = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 15)
d.text((14, 9), f'Leże Lodowych Wyrmów  {V}', font=fb, fill=(230, 236, 250))
d.text((378, 12), f'Lodowe Szczyty, poziomy 94–100 · 267 × 258 st., do 156 wys. · {TRIS // 1000} {TRIS % 1000:03d} tri', font=fs, fill=(170, 182, 210))
for x, y, t in ((10, 50, '1  od strony drogi: postać gracza (czerwona) ma 5 studów'), (10, 690, '2  z placu: czaszka na półce, niebieskie bryły = wyrmy (skala)'),
                (650, 1054, '3  z góry: brama z żeber, dwa place, taras smoczych')):
    w = d.textlength(t, font=fs)
    d.rectangle((x - 4, y - 3, x + w + 6, y + 19), fill=(16, 20, 34))
    d.text((x, y), t, font=fs, fill=(230, 236, 250))
d.line((640, 680, 640, 1080), fill=(16, 20, 34), width=3)
M.save(os.path.join(HERE, f'{V}_montaz.png'))
print('ok')
