# Montaż 1280x1480 z sześciu renderów (karta odbioru): python3 montage.py v02
import os
import sys
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
V = sys.argv[1] if len(sys.argv) > 1 else 'v02'
INFO = 'Krwawe Urwiska (38–45) · nietoperze, wiedźmy z moczarów · 142 × 133 st., wys. 73 · ok. 29 900 tri'
im = {i: Image.open(os.path.join(HERE, f'{V}_{i}.png')).convert('RGB') for i in (1, 2, 3, 4, 5, 6)}
M = Image.new('RGB', (1280, 1480), (16, 20, 34))
M.paste(im[4].crop((0, 80, 1280, 720)), (0, 40))
spots = {3: (0, 680), 6: (640, 680), 5: (0, 1080), 2: (640, 1080)}
for i, at in spots.items():
    M.paste(im[i].resize((640, 400), Image.LANCZOS), at)
d = ImageDraw.Draw(M)
fb = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 20)
fs = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 15)
d.text((14, 9), f'Klify Nietoperzy  {V}', font=fb, fill=(230, 236, 250))
d.text((290, 12), INFO, font=fs, fill=(170, 182, 210))
for x, y, t in ((10, 50, '1  z oczu gracza na drodze: skalny łuk'), (10, 690, '2  z placu: Wielkie Gniazdo, miejsce Elity przed nim'),
                (650, 690, '3  w wejściu Gniazda'), (10, 1090, '4  półka wiedźmy'), (650, 1090, '5  z góry')):
    w = d.textlength(t, font=fs)
    d.rectangle((x - 4, y - 3, x + w + 6, y + 19), fill=(16, 20, 34))
    d.text((x, y), t, font=fs, fill=(230, 236, 250))
M.save(os.path.join(HERE, f'{V}_montaz.png'))
print('ok')
